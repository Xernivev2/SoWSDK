# SPDX-License-Identifier: MIT
"""Who works on the objects the game saves, and what that code says of them (roadmap 3.16 step 3).

`saved` names the places the save file has; the rest of a captain has no name there. The code that works on it does say what lies
where, as the classes' own code does of theirs (fields.py), once it is known which functions work on one. `Work` finds them from the
ways in:

- a global leads to an object, and the pointers and lists `saved` knows lead on from it (`Shapes`): a value the walk reads there is
  that object from there on, wherever it is held;
- a function handed one works on it, and so does what it hands it on to, or a place in it;
- a small function that returns one value on every path, null aside, hands its caller what that leads to: a GETTER. Its callers
  work on what it returns.

A function is walked once (`WorkWalks`, savefile.py's walk with this), whoever calls it: what a parameter of it is comes from `Work`, which goes
on until no function is handed anything new.

- USES of a place are fields.py's, decided by its rules, both builds together. What a place is saved or loaded as is left out of
  them. CONTROL: what the rest proves of the places that have names, against what they are saved as (`control`).
- A LINK: a pointer the save code does not follow leads to an object where the address of one is stored there, and of no other; or where
  a function takes it as its first parameter that is otherwise handed that one object alone, and that reads one of its named places past
  its start (any object has a start).
- A pointer to an object of a CLASS is shown as pointed.py shows one: by what a function it is handed to uses of the class's own part, or by
  a class check. One of a class's own pointers leads to an object here by the second rule of a link.
- AN ARRAY IN PLACE is one whose address is handed to a function that indexes it, or builds it element by element (inplace.py): how long
  it is and how wide an element. What the code does with any element is filed under the first.
- A LIST THAT GROWS (roadmap 3.18, step 5) is one whose address is handed to a function that adds an element to such a list or frees it (growing.py): the
  function says how wide an element is, and which references it makes in each; or one that code frees in place. One build shows it for both, whose lists lie alike: the
  other's compiler may have written the function out in place. A step that the element's length is a multiple of goes over an array in it.
- A REFERENCE leads where its target is shown to; where nothing shows that, where the classes' references of its type do (`lead`).
- An object's SIZE is what the game's free is handed with its address (`operator delete(p, size)`, which the classes' destructors call).
- A function that reaches below the address it is handed reads a block's header (the allocator's free): it is left out, as in fields.py.
- THE LOOKUP: a captain is found by a KEY, its faction's record and its number in that faction's list. The function is one of two
  parameters that returns a FactionMember of the FactionMgr it is given; where its key has the two, running it on made-up factions
  shows (`Factions`). Every place whose address it is handed holds a KEY: a character's own, that of a captain's boss.
PREMISE: a register a callee does not read is no parameter: what a caller happens to leave there proves nothing, for nothing uses it."""

from __future__ import annotations

import bisect
import collections
import json
import re
from types import MappingProxyType
from typing import Callable, Dict, FrozenSet, Iterable, List, NamedTuple, Optional, Set, Tuple

from capstone.x86 import X86_OP_MEM, X86_OP_REG

from . import fields, growing, pointed, recordtypes, setnames
from .callsites import CallSites
from .database import CATEGORY, RECORD as RECORD_AT
from .emulate import EmuError, Program
from .flowgraph import FlowGraph
from .globalobj import PlacesByTarget
from .growing import Growers
from .inplace import MOST, Builders, Indexers
from .insns import Decoder
from .luahelpers import HelperReader
from .objclass import ObjectClasses
from .objwalk import BESIDE, DEEP, FAR, IMAGE, NONE, NUM, OWN, PARAMS, SET, in_doubt, of_object, step
from .picks import Picks
from .recordtypes import READ_AS
from .references import ITSELF, SIZE as REFERENCE, TARGET, typed
from .savefile import ANSWER, FLOAT, INT, RECORD, SAVED, TEXT, TIMES, UINT, SaveWalk, SaveWalks, form, is_a, named_calls
from .rooms import THERE, Rooms
from .slotparams import SlotParams
from .telemetry import Names, Tell, Telling, find, one_name
from .vtables import mnemonic, own_blocks

OBJECT = 1 << 40                  # the roots that are an object of saved.json however it was reached: OBJECT + its number
GETTER = 0x200                    # bytes of the longest function read for what it returns: the longest that returns an object has 446
NESTED = 40                       # getters asked in one another
LIST = 16                         # bytes of a list: its first pointer, and its last or its count
LEAF = 0x100                      # and of the longest function .pdata does not list
MADE, APART, STEPS = 0x5_0000_0000, 0x10000, 2000       # where the made-up factions lie, how far apart, and the instructions a run may take
FACTIONS, MEMBERS, NOBODY = 3, 4, 0xFFFFFFFF            # how many of each; the number no captain has
Path = Tuple[int, ...]
Where = Tuple[str, Path]          # a place: the object it lies in, the way to the list's element it lies in, and its offset there


class Place(NamedTuple):
    """Where a value leads: the last object on its way, the path left from there, and a constant added to the last pointer.
    `known`: saved.json has all that the path leads through."""
    object: str
    path: Path = ()
    moved: int = 0
    known: bool = True


class Shapes:
    """What a path from an object leads through, by saved.json's rows and the links found so far."""

    def __init__(self, doc: Dict):
        self.fields = {o["name"]: o["fields"] for o in doc["objects"]}
        self.names = sorted(self.fields)
        self.ways = {(int(w["global"], 16), tuple(w["path"])): o["name"] for o in doc["objects"] for w in o["ways"]}
        self.links: Dict[Where, str] = {}               # {a pointer's place: the object it leads to}
        self.lists: Dict[Where, Dict] = {}              # {the place of a list's first pointer: its "how", "end" and "stride"}
        self.arrays: Dict[Where, Dict] = {}             # {the place of an array's first element: its "count" and "stride"}
        self.through: Set[str] = set()                  # the objects the paths asked about lead through, until it is emptied

    def root(self, name: str) -> int:
        return OBJECT + self.names.index(name)

    def name(self, root) -> Optional[str]:
        return self.names[root - OBJECT] if isinstance(root, int) and root >= OBJECT else None

    @staticmethod
    def field(fields: List[Dict], off: int) -> Tuple[Optional[Dict], int]:
        """The last field that begins at or before an offset, and how far on that is."""
        f = max((f for f in fields if f["at"] <= off), key=lambda f: f["at"], default=None)
        return f, off - f["at"] if f else off

    def size(self, f: Dict) -> int:
        """The bytes of a named field."""
        return {"object": lambda: self.least(f["object"]), "row": lambda: f["stride"] * f["count"], "list": lambda: LIST, "pointer": lambda: 8,
                "union": lambda: max(x["width"] for x in f["of"])}.get(f["is"], lambda: f["width"])()

    def least(self, name: str) -> int:
        """Where an object's last named field ends."""
        return max((f["at"] + self.size(f) for f in self.fields[name]), default=0)

    def inside(self, name: str, off: int) -> Tuple[str, int]:
        """The object in place that an offset of an object lies in, as far as its named fields go, and where in it; in a row of
        elements, the first one's."""
        while True:
            off = self.folded(name, (), off)
            f, d = self.field(self.fields[name], off)
            if f is not None and f["is"] == "row" and d < f["stride"] * f["count"]:
                d %= f["stride"]
                if f["of"]["is"] != "object":
                    return name, f["at"] + d
                name, off = f["of"]["object"], d
            elif f is not None and f["is"] == "object" and d < self.least(f["object"]):
                name, off = f["object"], d
            else:
                return name, off

    def folded(self, name: str, left: Path, off: int) -> int:
        """An offset in an array in place as that in its first element."""
        for (n, path), row in self.arrays.items():
            if n == name and path[:-1] == left and 0 <= off - path[-1] < row["stride"] * row["count"]:
                off = path[-1] + (off - path[-1]) % row["stride"]
        return off

    def first(self, name: str, path: Path) -> Where:
        """A place, with that in the first element of each array on the way."""
        out: Path = ()
        for off in path:
            out += (self.folded(name, out, off),)
        return name, out

    def _within(self, of: Dict, off: int) -> Optional[Tuple[str, int]]:
        """The object that an offset of a list's element, or of what a pointer leads to, lies in, and where in it."""
        if of["is"] == "object":
            return self.inside(of["object"], off)
        f, d = self.field(of["fields"], off) if of["is"] == "struct" else (None, 0)
        return self.inside(f["object"], d) if f is not None and f["is"] == "object" and d < self.least(f["object"]) else None

    @staticmethod
    def _leads(f: Optional[Dict], d: int) -> Optional[Dict]:
        """What the 8 bytes lead to that lie `d` bytes on in a field: {"is": "object", "object"}, {"is": "struct", "fields"}, or a list's
        element with its "stride", from its first pointer and, "back" bytes before it, from its last."""
        if f is not None and f["is"] == "row":
            f, d = f["of"], d % f["stride"]
            if f["is"] == "struct":
                return Shapes._leads(*Shapes.field(f["fields"], d))
        if f is not None and f["is"] == "list" and (not d or f["how"] == "range" and d == f["end"]):
            return {**f["of"], "stride": f["stride"], "back": d}
        if f is None or d or f["is"] != "pointer" or not f["to"]:
            return None
        return {"is": "object", "object": f["to"]["object"]} if "object" in f["to"] else {"is": "struct", "fields": f["to"]["fields"]}

    @staticmethod
    def _rows(at: Dict) -> List[Dict]:
        """The rows of a list's element, or of what a pointer leads to."""
        return at["fields"] if at["is"] == "struct" else [{**at, "at": 0}]

    def _follow(self, name: str, left: Path, off: int, rows: List[Dict]) -> Optional[Dict]:
        """What the 8 bytes at a place lead to, by what was found of it or by the rows there."""
        if (name, left + (off,)) in self.links:
            return {"is": "object", "object": self.links[name, left + (off,)]}
        for back in (0, LIST // 2):
            row = self.lists.get((name, left + (off - back,)))
            if row is not None and (not back or row["how"] == "range"):
                return {"is": "struct", "fields": [], "stride": row["stride"], "back": back}
        return self._leads(*self.field(rows, off))

    def rows(self, name: str, left: Path) -> List[Dict]:
        """The rows saved.json has of an object, or of what a path of its pointers leads to."""
        rows = self.fields[name]
        for i, off in enumerate(left):
            got = self._follow(name, left[:i], off, rows)
            rows = self._rows(got) if got is not None and got["is"] != "object" else []
        return rows

    def slot(self, name: str, path: Path) -> Tuple[Optional[Dict], int]:
        """The row saved.json has of a place, or the last before it, and how far on the place is."""
        return self.field(self.rows(name, path[:-1]), path[-1])

    def is_one(self, name: str, path: Path) -> bool:
        """A path that all is known of but its end, and that is no other place's."""
        got = self.place(name, path)
        return got.known and (got.object, got.path + (got.moved,)) == (name, path)

    def lead(self, name: str, path: Path, moved: int = 0) -> Place:
        """Where a path from an object leads; an offset in a list is that in its element."""
        left: Path = ()
        at: Optional[Dict] = {"is": "object", "object": name}
        for i, off in enumerate(path):
            off = off % at["stride"] if at.get("stride") else off
            self.through.add(name)
            held = self._within(at, off)
            if held is not None:
                (name, off), left = held, ()
            else:
                off = self.folded(name, left, off)
            got = self._follow(name, left, off, self._rows(at) if held is None else self.fields[name])
            left += (off - (got or {}).get("back", 0),)
            if got is None:
                return Place(name, left + path[i + 1:], moved, False)
            at = got
            if at["is"] == "object" and "stride" not in at:
                name, left = at["object"], ()
        if "stride" in at:
            moved = moved % at["stride"] if at["stride"] else moved
        self.through.add(name)
        held = self._within(at, moved) if moved or at["is"] != "object" or "stride" in at else (name, 0)
        return Place(held[0], (), held[1]) if held is not None else Place(name, left, self.folded(name, left, moved))

    def place(self, name: str, path: Path) -> Place:
        """The place at the end of a path: its object, the way to the list's element or the struct it lies in where that is no object, and its
        offset there."""
        got = self.lead(name, path[:-1], path[-1])
        return got if got.path or not got.known else Place(*self._at(got))

    def _at(self, got: Place) -> Tuple[str, Path, int]:
        name, off = self.inside(got.object, got.moved)
        return name, (), off


class WorkWalk(SaveWalk):
    """A walk that also says which addresses are stored: puts {(root, path): {(root, path, moved)}}, and which arrays in place are indexed or
    built: indexed {(root, path, moved): {(how many elements, how wide)}}, and what is freed: freed {(root, path, moved): {how many bytes}}; told:
    {what a report tells (telemetry.Tell): address}; rooms {(root, path, moved): {how many bytes the text there has}}."""
    __slots__ = ("puts", "indexed", "freed", "told", "rooms")

    def __init__(self):
        super().__init__()
        self.puts: Dict[Tuple, Set[Tuple]] = collections.defaultdict(set)
        self.indexed: Dict[Tuple, Set[Tuple[int, int]]] = collections.defaultdict(set)
        self.freed: Dict[Tuple, Set[int]] = collections.defaultdict(set)
        self.told: Dict[Tell, int] = {}
        self.rooms: Dict[Tuple, Set[int]] = collections.defaultdict(set)


class WorkWalks(Telling, SaveWalks):
    """The save code's walk with every value that leads to an object of `shapes` as that object's own root, and what small functions
    return followed into their callers."""
    record = WorkWalk

    def __init__(self, reader, fg, ends, block, form, categories, picks, shapes: Shapes, settings=None):
        super().__init__(reader, fg, ends, block, form, categories, True, picks)
        self.shapes = shapes
        self.settings = settings or self.settings
        self.gets: Dict[int, Optional[Tuple]] = {}      # {a small function: the one value it returns, of any width}
        self.askers: Dict[int, Set[int]] = collections.defaultdict(set)            # who asked for that
        self.met: Dict[Where, Set[int]] = collections.defaultdict(set)             # {a pointer that leads to nothing known: who reads past it}
        self.went: Dict[str, Set[int]] = collections.defaultdict(set)              # {an object: who follows a value through it}
        self.indexers, self.builders, self.rooms, self.growers = Indexers(self.pe), Builders(self.pe), Rooms(self.pe), Growers(self.pe)
        self.free: Optional[int] = None                 # the game's `operator delete(p, size)`
        self.params = SlotParams(reader, fg, block)     # which parameters a function reads
        self.fn, self.nested, self.deepest = 0, 0, 0

    def _walk(self, fn: int):
        before, self.fn = self.fn, fn
        try:
            return super()._walk(fn)
        finally:
            self.fn = before

    def reads_second(self, fn: int) -> bool:
        return "rdx" in self.params.record(fn)["definite"]

    def returned(self, fn: int, narrow: bool = False) -> Optional[Tuple]:
        """The one value fn returns wherever it does not return 0, from its own parameters, a global or an object. `narrow`: one of less than
        8 bytes too, which leads nowhere."""
        self.askers[fn].add(self.fn)
        if fn not in self.gets:
            self.gets[fn] = None                        # one that calls itself returns nothing known
            f = self.pe.function_of(fn)
            size = f[1] - f[0] if f and f[0] == fn else 0
            if self.pe.is_exec(fn) and size <= GETTER and self.nested < NESTED:
                self.nested += 1
                self.deepest = max(self.deepest, self.nested)
                values = [v for v, _g in self.walk(fn).returns if v is None or v[:3] != (NUM, (), 0)]
                self.nested -= 1
                if values and all(of_object(v) and v[:4] == values[0][:4] for v in values):
                    self.gets[fn] = values[0][:4] + (NONE,)
        got = self.gets[fn]
        return got if got is None or narrow and got[1] or got[3] == 8 else None

    def typed(self, v: Optional[Tuple]) -> Optional[Tuple]:
        """A value as one from the last object its path leads through."""
        if not of_object(v) or v[3] != 8 or v[0] < len(PARAMS):
            return v
        root, path, moved, width, guards = v
        if root < OBJECT:
            name, path = next(((n, path[len(way):]) for (g, way), n in self.shapes.ways.items() if g == root and path[:len(way)] == way), (None, path))
        else:
            name = self.shapes.name(root)
        if name is None or not path and root >= OBJECT:
            return v
        self.shapes.through.clear()
        at = self.shapes.lead(name, path, moved)
        for n in self.shapes.through:
            self.went[n].add(self.fn)
        if not at.known:
            for n in range(len(at.path)):
                self.met[at.object, at.path[:n + 1]].add(self.fn)
        return self.shapes.root(at.object), at.path, at.moved, width, guards

    def composed(self, got: Tuple, vals: Dict) -> Optional[Tuple]:
        """A callee's value as its caller's."""
        root, path, moved, width = got[:4]
        if root >= len(PARAMS):
            return got
        if width != 8:                                  # it lies where its place is, whose address is as wide as any
            at = self.composed((root, path[:-1], path[-1], 8, NONE), vals)
            return step(at, 0, width) if at is not None else None
        v = vals.get(PARAMS[root])
        if not of_object(v) or v[3] != 8:
            return None
        if path:
            path, moved = v[1] + (v[2] + path[0],) + path[1:], moved
        else:
            path, moved = v[1], v[2] + moved
        return self.typed((v[0], path, moved, 8, NONE)) if len(path) <= FAR + DEEP else None

    def _roomy(self, insn, t: Optional[int], vals: Dict, rec: WorkWalk):
        """The room of a text whose address a function is handed (rooms.py)."""
        given = [vals.get(r) for r in PARAMS]
        for i, v in enumerate(given):
            if of_object(v) and v[3] == 8:
                handed = tuple(THERE if j == i else x[2] if x is not None and x[0] == NUM else None for j, x in enumerate(given))
                room = self.rooms(t, handed) if t is not None else self.rooms.copied(insn, insn.address - self.base, handed)
                if room is not None:
                    rec.rooms[v[:3]].add(room)

    def _left(self, insn, ops, t, vals, guards, rec):
        self._roomy(insn, t, vals, rec)
        got = super()._left(insn, ops, t, vals, guards, rec)
        if t is None or got and not is_a(got.get("rax"), ANSWER) or t in self.form.writers or t in self.form.readers:
            return got
        first = self._indexed(t, vals, rec)
        if first is not None:
            return {"rax": first}
        this = vals.get("rcx")
        if of_object(this) and this[3] == 8:
            wide, count, each = (vals.get(r) for r in ("rdx", "r8", "r9"))
            if all(v is not None and v[0] == NUM for v in (wide, count)) and each is not None and each[0] == IMAGE and 1 < count[2] <= MOST and \
                    wide[2] > 0 and self.pe.is_exec(each[2]) and self.builders(t):
                rec.indexed[this[:3]].add((count[2], wide[2]))
                k = each[2], (this[:4] + (NONE,), None, None, None), NONE, ()      # what builds an element is handed the first
                rec.calls[k] = min(insn.address - self.base, rec.calls.get(k, insn.address))
        ask = got.get("rax") if self.telling else None  # a place picked is told as such (telemetry.py)
        value = self.returned(t, is_a(ask, ANSWER) and self.picks(t, ask[0][3]) is None)
        value = self.composed(value, vals) if value is not None else None
        return got if value is None else {"rax": value}

    def _indexed(self, t: int, vals: Dict, rec: WorkWalk) -> Optional[Tuple]:
        """The address of an element that t is asked for: the first's stands for every one. What t frees is noted."""
        this, size = vals.get("rcx"), vals.get("rdx")
        if t == self.free and of_object(this) and this[3] == 8 and size is not None and size[0] == NUM:
            rec.freed[this[:3]].add(size[2])
        one = self.indexers(t) if of_object(this) and this[3] == 8 else None
        if one is None:
            return None
        first = self.typed(this[:2] + (this[2] + one.offset, 8, this[4]))
        rec.indexed[first[:3]].add((one.count, one.stride))
        return first

    def _uses(self, insn, m, ops, at, after, vals, guards, rec):
        super()._uses(insn, m, ops, at, after, vals, guards, rec)
        if m == "mov" and ops[0].type == X86_OP_MEM and ops[0].size == 8 and ops[0].mem.base and not ops[0].mem.index and ops[1].type == X86_OP_REG:
            into, what = vals.get(self._reg(insn, ops[0].mem.base)), vals.get(self._reg(insn, ops[1].reg))
            if of_object(into) and into[3] == 8 and of_object(what) and what[3] == 8:
                rec.puts[step(into, ops[0].mem.disp, 8)[:2]].add(what[:3])
        if m == "jmp" and (t := self._target(insn)) is not None and not self.fg.local(t, self.fg.primary(self.fn)):
            self._roomy(insn, t, vals, rec)
            value = self._indexed(t, vals, rec)         # a tail jump returns what it returns
            if value is None and (got := self.returned(t)) is not None:
                value = self.composed(got, vals)
            rec.returns.append((value, guards))

    def _value(self, insn, m, ops, vals):
        v = super()._value(insn, m, ops, vals)
        if v is None and len(ops) == 2 and ops[0].type == X86_OP_REG:
            src = ops[1]
            if m == "mov" and src.type == X86_OP_MEM and src.mem.base and src.mem.index:       # an element of a list
                p = vals.get(self._reg(insn, src.mem.base))
                if of_object(p) and p[1] and not p[2] and p[3] == 8 and len(p[1]) < FAR:
                    v = step(p, src.mem.disp, src.size)
            elif m == "add" and src.type == X86_OP_REG:     # an index times the element's size, onto a place in an element
                a, b = (vals.get(self._reg(insn, op.reg)) for op in ops)
                v = next((p for n, p in ((a, b), (b, a)) if is_a(n, TIMES) and n[0][1] is None and of_object(p) and p[1] and p[2] and p[3] == 8), None)
        return self.typed(v)


Given = Tuple[Place, FrozenSet[Place]]    # what a parameter is, and the places beside which it is in doubt


class Work:
    """The functions that work on the objects. `sites(fn)`: its call sites; `jumps`: PlacesByTarget of the code's tail jumps; `called`: every
    address that is called."""

    def __init__(self, walks: WorkWalks, sites, jumps: PlacesByTarget, start: Dict[int, Optional[str]], called: Iterable[int] = ()):
        """`start`: {a function that has a way in: None, or a save function: the object its first parameter is}."""
        self.walks, self.shapes, self.sites, self.jumps = walks, walks.shapes, sites, jumps
        self.pe, self.fg = walks.pe, walks.fg
        self.given: Dict[Tuple[int, int], Set[Given]] = collections.defaultdict(set)
        self.handed: Dict[Tuple[str, Path], Set[Tuple[int, int]]] = collections.defaultdict(set)
        self.done: Set[int] = set()
        self._targets = sorted(called)                  # where a function that .pdata does not list may begin
        self._low: Dict[int, FrozenSet[int]] = {}
        self._on: Dict[Tuple[int, int], Set[Tuple[int, int]]] = {}
        self._called: Set[int] = set()                  # getters whose callers have been read
        for fn, name in start.items():
            if name is not None:
                self.given[fn, 0].add((Place(name), NONE))
        self.why: Dict[Where, int] = {}                 # {a link, a list or an array: the function that shows it}
        self._spread(set(start))
        while (arrays := self._arrays()) or (more := self._links()) or (lists := self._lists()):
            if arrays:
                self._spread(self._again(self._one_for_all(arrays)))
            elif more:
                self.why.update({at: fn for at, (_name, fn) in more.items()})
                self.shapes.links.update({at: name for at, (name, _fn) in more.items()})
                self._spread(self._again(self._past(more)))
            else:
                self.why.update({at: row.pop("by") for at, row in lists.items()})
                self.shapes.lists.update(lists)
                self._spread(self._again(self._past([*lists, *((name, path[:-1] + (path[-1] + row["end"],)) for (name, path), row in lists.items())])))

    # -- who works on them -------------------------------------------------------------------------------------
    def resolve(self, fn: int, v: Optional[Tuple]) -> List[Given]:
        """What a value in fn is: from an object, or for each thing its parameter is."""
        if not of_object(v):
            return []
        root, path, moved = v[:3]
        if root >= OBJECT:
            return [(self.shapes.lead(self.shapes.name(root), path, moved), NONE)]
        out = []
        for at, doubt in self.given.get((fn, root), ()) if root not in self.low(fn) else ():
            full = at.path + (at.moved + path[0],) + path[1:] if path else at.path
            out.append((self.shapes.lead(at.object, full, moved if path else at.moved + moved), doubt))
        return out

    def low(self, fn: int) -> FrozenSet[int]:
        """The parameters fn reads below: addresses of blocks, whose headers lie there."""
        if fn not in self._low:
            self._low[fn] = frozenset(root for root, path, _g in self.walks.walk(fn).uses if root < len(PARAMS) and path and path[0] < 0)
        return self._low[fn]

    def holder(self, at: int) -> Optional[int]:
        """The function an address lies in: .pdata's, or the call target before it (a leaf)."""
        f = self.pe.function_of(at)
        if f:
            return self.fg.primary(f[0])
        i = bisect.bisect_right(self._targets, at)
        return self._targets[i - 1] if i and at - self._targets[i - 1] < LEAF else None

    def callers(self, fn: int) -> List[int]:
        """The functions that call fn or jump to it at their end."""
        return sorted({f for at in self.sites(fn) + self.jumps.between(fn, fn) if (f := self.holder(at)) is not None})

    def _spread(self, todo: Set[int]):
        while todo:
            more: Set[int] = set()
            for fn in sorted(todo):
                if not self.pe.is_exec(fn):
                    continue
                self.done.add(fn)
                more |= self._read(fn)
            todo = more

    def _read(self, fn: int) -> Set[int]:
        """The functions fn hands something new, and the callers of what returns an object."""
        more = set()
        form = self.walks.form
        for t, given, guards, _says in self.walks.walk(fn).calls:
            if t in form.writers or t in form.readers or t in (form.maker, form.finder):
                continue
            for j, v in enumerate(given):
                for at, doubt in self.resolve(fn, v):
                    if not at.known:
                        if not at.moved:
                            self.handed[at.object, at.path].add((t, j))
                    elif len(at.path) < DEEP:
                        what = at, doubt | self.compared(fn, guards)
                        if what not in self.given[t, j]:
                            self.given[t, j].add(what)
                            more.add(t)
        got = self.walks.returned(fn)
        if got is not None and got[0] >= OBJECT and fn not in self._called:
            self._called.add(fn)
            more |= set(self.callers(fn)) - self.done
        return more

    def compared(self, fn: int, guards: Iterable[Tuple]) -> FrozenSet[Place]:
        """The places compared with a constant wherever the guards hold."""
        out = set()
        for g in guards:
            if g[0] == BESIDE:
                root, path, moved = g[1]
                out |= {at for at, _d in self._places(fn, root, path + (moved + g[2],))}
        return frozenset(out)

    def _places(self, fn: int, root: int, path: Path) -> List[Given]:
        """The places a path of fn's leads to, where all on the way there is known."""
        out = []
        for at, doubt in [(Place(self.shapes.name(root)), NONE)] if root >= OBJECT else \
                self.given.get((fn, root), ()) if root not in self.low(fn) else ():
            got = self.shapes.place(at.object, at.path + (at.moved + path[0],) + path[1:])
            if got.known:
                out.append((got, doubt))
        return out

    # -- what a pointer leads to ---------------------------------------------------------------------------------
    def _links(self) -> Dict[Where, Tuple[str, int]]:
        """{a pointer's place: (the object it leads to, the function that shows it)}, of those not known yet."""
        out = {at: next(iter(said.items())) for at, said in self._stored().items() if len(said) == 1 and None not in said and not self._known(*at)}
        for at, to in sorted(self.handed.items()):
            if at not in out and self.shapes.is_one(*at) and not self._known(*at):
                said = {self.only(t): t for t, j in sorted(to, reverse=True) if j == 0 and self.only(t)}
                if len(said) == 1:
                    out[at] = next(iter(said.items()))
        return out

    def _lists(self) -> Dict[Where, Dict]:
        """{the place of a list's first pointer: {"how", "end", "stride", "by": a function that adds to it, or walks it}}, of those not known yet:
        one whose end every function that walks it reads at one place, and whose elements all find equally wide, what adds to it included. A
        step an element is a multiple of, by what adds one, goes over an array in it."""
        ends: Dict[Where, Set[Tuple[str, int]]] = collections.defaultdict(set)
        steps: Dict[Where, Set[int]] = collections.defaultdict(set)
        by: Dict[Where, int] = {}
        for fn in sorted(self.done, reverse=True):
            w = self.walks.walk(fn)
            for how, rows in (("array", w.arrays), ("range", w.ranges)):
                for (root, path), got in rows.items():
                    for at, _doubt in self._places(fn, root, path):
                        k = at.object, at.path + (at.moved,)
                        ends[k] |= {(how, end[-1] - path[-1]) for end, _size in got}
                        steps[k] |= {size for _end, size in got} - {None}
                        by[k] = fn
            for (root, path), wide in w.strides.items():
                for at, _doubt in self._places(fn, root, path):
                    steps[at.object, at.path + (at.moved,)] |= wide
        for k, fns in self.grown().items():
            if wide := set(fns.values()) - {0}:
                ends[k].add(("range", LIST // 2))
                steps[k] = wide | {n for n in steps[k] if any(w % n for w in wide)}
                by[k] = min(fn for fn, n in fns.items() if n)
        return {k: {"how": min(e)[0], "end": min(e)[1], "stride": min(steps[k]), "by": by[k]} for k, e in sorted(ends.items())
                if len(e) == 1 and len(steps[k]) == 1 and not self._known(*k)}

    def grown(self) -> Dict[Where, Dict[int, int]]:
        """{the place of a list the game grows: {a function that adds to it or frees it: how wide it finds an element, 0 where it does not say}}: one
        whose address such a function is handed, or that code of a function's own frees where it lies (growing.freed)."""
        out: Dict[Where, Dict[int, int]] = collections.defaultdict(dict)
        for (fn, j), given in self.given.items():
            if not j and given and (wide := self.walks.growers(fn)) is not None:
                for at, _doubt in given:
                    out[at.object, at.path + (at.moved,)][fn] = wide
        for fn in self.done:
            for (root, path, _guards), uses in self.walks.walk(fn).uses.items():
                for at, _doubt in self._places(fn, root, path) if (growing.FREES, 0) in uses else ():
                    out[at.object, at.path + (at.moved,)].setdefault(fn, 0)
        return out

    def makes(self) -> List[Tuple[Where, int, int]]:
        """[(a place of a list's elements, a function that adds one, the table of the reference it makes there)]."""
        return [((name, path + (x,)), fn, table) for (name, path), fns in sorted(self.grown().items()) for fn in sorted(fns, reverse=True)
                for x, table in sorted(self.walks.growers.makes(fn).items())]

    def _arrays(self) -> Dict[Where, Dict]:
        """{the place of an array's first element: {"count", "stride", "by": a function that has it indexed or built}}, of those not known yet: one no
        field that has a name lies in, and all who index it agree on; one in an element of another lies in it whole."""
        said: Dict[Where, Set[Tuple[int, int]]] = collections.defaultdict(set)
        by: Dict[Where, int] = {}
        for fn in sorted(self.done, reverse=True):
            for v, sizes in self.walks.walk(fn).indexed.items():
                for at, _doubt in self.resolve(fn, v + (8,)):
                    if at.known:
                        k = at.object, at.path + (at.moved,)
                        said[k] |= sizes
                        by[k] = fn
        out: Dict[Where, Dict] = {}
        for (name, path), sizes in sorted(said.items(), key=lambda x: (-max(n * s for n, s in x[1]), x[0])):
            count, stride = min(sizes)
            lo, hi = path[-1], path[-1] + count * stride
            others = [(p[-1], r["stride"], r["count"]) for (n, p), r in {**self.shapes.arrays, **out}.items() if (n, p[:-1]) == (name, path[:-1])]
            if len(sizes) == 1 and (name, path) not in self.shapes.arrays and not self._named(name, path, hi - lo) and \
                    not any(lo < a + s * n and a < hi and not a <= lo < hi <= a + s for a, s, n in others):
                out[name, path] = {"count": count, "stride": stride, "by": by[name, path]}
        return out

    def _named(self, name: str, path: Path, size: int) -> bool:
        """A field that has a name lies in the `size` bytes from a place."""
        rows = self.shapes.rows(name, path[:-1])
        f, d = self.shapes.field(rows, path[-1])
        return any(path[-1] <= r["at"] < path[-1] + size for r in rows) or f is not None and d < self.shapes.size(f)

    def _one_for_all(self, arrays: Dict[Where, Dict]) -> Set[int]:
        """Take these arrays: what was found of another element is forgotten, to be found of the first. The functions to read again."""
        self.why.update({at: row.pop("by") for at, row in arrays.items()})
        self.shapes.arrays.update(arrays)
        for known in (self.shapes.links, self.shapes.lists):
            for at in [at for at in known if self.shapes.first(*at) != at]:
                del known[at], self.why[at]
        for k, given in self.given.items():
            self.given[k] = {(self._first(at), frozenset(self._first(p) for p in doubt)) for at, doubt in given}
        for at in [at for at in self.handed if self.shapes.first(*at) != at]:
            self.handed[self.shapes.first(*at)] |= self.handed.pop(at)
        return {fn for name, _path in arrays for fn in self.walks.went[name]}

    def _first(self, at: Place) -> Place:
        name, path = self.shapes.first(at.object, at.path + (at.moved,))
        return Place(name, path[:-1], path[-1], at.known)

    def _known(self, name: str, path: Path) -> bool:
        """What lies there is known to lead to an object, or is a list's."""
        f, d = self.shapes.slot(name, path)
        before = name, path[:-1] + (path[-1] - LIST // 2,)
        return (name, path) in self.shapes.links or (name, path) in self.shapes.lists or before in self.shapes.lists or \
            f is not None and f["is"] == "list" and d < LIST

    def _stored(self) -> Dict[Where, Dict[Optional[str], int]]:
        """{a place: {the object whose address is stored there, None for another address: a function that does}}. What lies in the same object is a
        list's head or a reference, which leads to itself: it says nothing of what else may be stored there."""
        out: Dict[Where, Dict[Optional[str], int]] = collections.defaultdict(dict)
        for fn in sorted(self.done, reverse=True):
            for (root, path), values in self.walks.walk(fn).puts.items():
                what = {(at.object if not at.path and not at.moved else None) for v in values if v[:2] != (root, path[:-1])
                        for at, _doubt in self.resolve(fn, v) if at.known}
                for at, _doubt in self._places(fn, root, path) if what else ():
                    out[at.object, at.path + (at.moved,)].update({name: fn for name in what})
        return out

    def own(self, off: int) -> Dict[Where, int]:
        """{a place whose address is stored `off` bytes on: a function that does}. In what a parameter leads to, which is one thing all along:
        what is read out of an object may be another of its kind."""
        out: Dict[Where, int] = {}
        for fn in sorted(self.done, reverse=True):
            for (root, path), values in self.walks.walk(fn).puts.items():
                if root < len(PARAMS) and (root, path[:-1], path[-1] - off) in values:
                    out.update({(at.object, at.path + (at.moved - off,)): fn for at, _doubt in self._places(fn, root, path)})
        return out

    def sizes(self) -> Dict[str, Tuple[int, int]]:
        """{an object: (its bytes, a function that frees one)}, of those always freed with one size, which its named fields fit in."""
        said: Dict[str, Dict[int, int]] = collections.defaultdict(dict)
        for fn in sorted(self.done, reverse=True):
            for v, sizes in self.walks.walk(fn).freed.items():
                for at, _doubt in self.resolve(fn, v + (8,)):
                    if at.known and not at.path and not at.moved:
                        said[at.object].update({n: fn for n in sizes})
        return {name: next(iter(by.items())) for name, by in sorted(said.items()) if len(by) == 1 and min(by) >= self.shapes.least(name)}

    def rooms(self) -> Dict[Where, Dict[int, int]]:
        """{a text's place: {how many bytes it has: a function that says so}}."""
        out: Dict[Where, Dict[int, int]] = collections.defaultdict(dict)
        for fn in sorted(self.done, reverse=True):
            for v, sizes in self.walks.walk(fn).rooms.items():
                for at, _doubt in self.resolve(fn, v + (8,)):
                    if at.known:
                        out[at.object, at.path + (at.moved,)].update({n: fn for n in sizes})
        return out

    def told(self) -> Tuple[Dict[Where, Dict], Dict[Tuple[str, int, Optional[int]], Dict]]:
        """What the game's reports tell of the objects (telemetry.py): ({a place: a row}, {(an object, a function that answers for it, the number it
        is handed): a row}), a row {"names": {a name: the functions that report it so}, "said": {(a name, as the report has it): one that does},
        "kinds", "widths", "given": the places an answer's second parameter is read from, "beside": the constants handed on after it}."""
        out: Tuple[Dict, Dict] = {}, {}
        for fn in sorted(self.done, reverse=True):
            for t in self.walks.walk(fn).told:
                root, path = t.object
                if t.place is not None:
                    keys = [(at.object, at.path + (at.moved,)) for at, _doubt in self._places(fn, root, path + (t.place,))]
                else:
                    asked, second = t.asked
                    keys = [(at.object, asked, second if "rdx" in self.reads(asked) else None)
                            for at, _doubt in self.resolve(fn, (root, path, 0)) if at.known and not at.path and not at.moved]
                for k in keys:
                    row = out[t.place is None].setdefault(k, {"names": collections.defaultdict(set), "said": {}, "kinds": set(), "widths": set(),
                                                              "given": set(), "beside": set()})
                    row["names"][t.name].add(fn)
                    row["said"][t.name, t.said] = fn
                    row["beside"].add(t.beside)
                    row["kinds"].add(t.kind)
                    row["widths"].add(t.width)
                    row["given"] |= {placed(at.object, at.path + (at.moved,)) for at, _doubt in self._places(fn, *t.given[:2])} \
                        if t.given and t.given[1] and not t.given[2] else {None}
        return out

    def reads(self, fn: int) -> List[str]:
        """The parameters fn reads on every way into the place that does, its first aside (slotparams.py)."""
        return sorted(self.walks.params.record(fn)["definite"])

    def tables(self) -> Dict[Where, Dict[int, int]]:
        """{a place: {an address in the image that is stored there: a function that does}}, tables of functions among them, those of what it adds
        to a list included."""
        out: Dict[Where, Dict[int, int]] = collections.defaultdict(dict)
        for at, fn, table in self.makes():
            out[at][table] = fn
        for fn in sorted(self.done, reverse=True):
            for (root, path, _g), addresses in self.walks.walk(fn).images.items():
                for at, _doubt in self._places(fn, root, path) if path else ():
                    out[at.object, at.path + (at.moved,)].update({a: fn for a in addresses})
        return out

    def references(self, tables: Optional[Dict[Where, Dict[int, int]]] = None) -> Dict[Where, int]:
        """{the place of a reference: a function that shows it}: it holds its own address, or a table that one of those does, or a function
        that takes one reads the same of it, or what adds to a list makes one in each element. `tables`: self.tables()."""
        tables = self.tables() if tables is None else tables
        out, more = {}, {**{at: fn for at, fn, _table in self.makes()}, **self.own(ITSELF)}
        while more:
            out.update(more)
            theirs = {a for at in out for a in tables.get(at, ())}
            more = {at: min(fn for a, fn in held.items() if a in theirs) for at, held in tables.items() if at not in out and theirs & set(held)}
            for fn in sorted(self.done, reverse=True):
                for root, path in {(root, path) for root, path, _g in self.walks.walk(fn).uses if root < len(PARAMS) and path}:
                    places = [at for at, _doubt in self._places(fn, root, path)]
                    for off in (ITSELF, TARGET) if len(places) > 1 else ():
                        those = {(at.object, at.path + (at.moved - off,)) for at in places}
                        if not those.isdisjoint(out):
                            more.update({at: fn for at in those - set(out)})
        return out

    @staticmethod
    def targets(references: Iterable[Where], tables: Dict[Where, Dict[int, int]], leads: Dict[Where, str]) -> Dict[Where, str]:
        """{a reference: what it leads to}. Each kind of reference has a table of its own, beside those of what it derives from: where the
        ones that hold a table and are shown to lead somewhere all lead to one class, all that hold it do. `leads`: {a pointer: its class}."""
        shown = {at: leads.get((at[0], at[1][:-1] + (at[1][-1] + TARGET,))) for at in references}
        said: Dict[int, Set[str]] = collections.defaultdict(set)
        for at, to in shown.items():
            for a in tables.get(at, ()) if to is not None else ():
                said[a].add(to)
        out = {}
        for at, to in shown.items():
            by = {min(said[a]) for a in tables.get(at, ()) if len(said.get(a, ())) == 1}
            if to is not None or len(by) == 1:
                out[at] = to if to is not None else by.pop()
        return out

    def heads(self) -> Dict[Where, int]:
        """{the place of a linked list's head, or of a node of one: a function that makes it lead to itself, both ways}."""
        after, before = self.own(0), self.own(LIST // 2)
        return {at: fn for at, fn in after.items() if at in before}

    def only(self, fn: int, j: int = 0) -> Optional[str]:
        """The one object a function's parameter is, where it reads a place of it that has a name, past its start."""
        given = {at for at, _doubt in self.given.get((fn, j), ())}
        if len(given) != 1 or j in self.low(fn) or (at := given.pop()).path or at.moved:
            return None
        named = {f["at"] for f in self.shapes.fields[at.object]} - {0}
        return at.object if any(root == j and path and path[0] in named for root, path, _g in self.walks.walk(fn).uses) else None

    def _past(self, more: Iterable[Where]) -> Set[int]:
        """The functions whose values go through a pointer now known to lead to an object."""
        return {fn for at in more for fn in self.walks.met.pop(at, ())}

    def _again(self, todo: Set[int]) -> Set[int]:
        """Of functions that now read otherwise: their walks are forgotten, and those of the callers of a getter that returns something else."""
        out: Set[int] = set()
        while todo:
            out |= todo
            asked = {fn: self.walks.gets.pop(fn) for fn in todo if fn in self.walks.gets}
            for fn in todo:
                self.walks.walks.pop(fn, None)
            for fn in sorted(asked):
                self.walks.returned(fn)
            changed = {fn for fn, before in asked.items() if self.walks.gets[fn] != before}
            todo = {a for fn in changed for a in self.walks.askers[fn]} - out
        self._called -= out
        return out & self.done

    # -- what they do with a place ---------------------------------------------------------------------------------
    def uses(self, records: Dict[int, str] = MappingProxyType({})) -> Dict[str, Dict[Path, Dict[Tuple[str, int], Tuple[int, int]]]]:
        """{an object: {(the way to a list's element, if it lies in one, its offset): fields.py's uses}}. `records`: getters.record_types'."""
        out: Dict[str, Dict[Path, Dict]] = collections.defaultdict(lambda: collections.defaultdict(dict))
        for fn in sorted(self.done):
            for (root, path, guards), uses in self.walks.walk(fn).uses.items():
                if not path:
                    continue
                beside = self.compared(fn, guards)
                for at, doubt in self._places(fn, root, path):
                    near = in_doubt(at.path + (at.moved,), {t.path + (t.moved,) for t in beside | doubt if t.object == at.object})
                    have = out[at.object][at.path + (at.moved,)]
                    for (use, width), where in uses.items():
                        use = self._told(fn, use)
                        if use is not None:
                            k = use + ("?" if near and not use.startswith(SET) else ""), width
                            have[k] = min((fn, where), have.get(k, (fn, where)))
        for (name, path), to in self.handed.items() if records else ():
            for f in sorted(f for f, j in self.passed(to) if j == 0 and f in records):
                for k in ((f"{READ_AS} {records[f]}", 8), ("pointer", 8)):         # it reads the record through it
                    out[name][path][k] = min((f, f), out[name][path].get(k, (f, f)))
        return self._tails(out)

    def passed(self, to: Iterable[Tuple[int, int]]) -> Set[Tuple[int, int]]:
        """The functions, each with a parameter, that a value handed to these is handed on to as it came, these included."""
        out, todo = set(to), sorted(to)
        while todo:
            f, j = todo.pop()
            if (f, j) not in self._on:
                calls = self.walks.walk(f).calls if self.pe.is_exec(f) else ()
                self._on[f, j] = {(t, k) for t, given, _guards, _says in calls for k, v in enumerate(given) if of_object(v) and v[:3] == (j, (), 0)}
            more = self._on[f, j] - out
            out |= more
            todo += sorted(more)
        return out

    def _told(self, fn: int, use: str) -> Optional[str]:
        """A use as fields.py reads it: a parameter stored is an address where it is an object; None: what the save code does."""
        if use.startswith(OWN):
            return "address" if self.resolve(fn, (int(use[len(OWN):]), (), 0)) else "store"
        said = use[len(SET) + 1:] if use.startswith(SET + " ") else ""
        return None if use.startswith(SAVED + " ") or said.startswith(SAVED + " ") else SET if said.isdigit() else use

    def _tails(self, uses: Dict) -> Dict:
        """An object that lies in another ends where its own functions stop: what its holder's do past its last named field, up to there, is
        its own."""
        for name in sorted(uses):
            for f in self.shapes.fields[name]:
                if f["is"] != "object" or f["object"] not in uses:
                    continue
                last = max((p[0] for p in uses[f["object"]] if len(p) == 1), default=0)
                for p in [p for p in uses[name] if len(p) == 1 and f["at"] < p[0] <= f["at"] + last]:
                    if self.shapes.field(self.shapes.fields[name], p[0])[0] is f:
                        have = uses[f["object"]][p[0] - f["at"],]
                        for k, where in uses[name].pop(p).items():
                            have[k] = min(where, have.get(k, where))
        return uses

    def workers(self) -> Dict[int, Dict[int, str]]:
        """{a function: {its parameter: the one object that is}}, of the parameters it reads."""
        out: Dict[int, Dict[int, str]] = collections.defaultdict(dict)
        for (fn, j), given in sorted(self.given.items()):
            every = {at for at, _doubt in given}
            if fn in self.done and len(every) == 1 and j not in self.low(fn) and not (at := every.pop()).path and not at.moved and \
                    any(root == j for root, _path, _g in self.walks.walk(fn).uses):
                out[fn][j] = at.object
        return dict(out)

    def getters(self) -> Dict[int, str]:
        """{a function: the object it returns}, but for one that returns what it is handed."""
        out = {}
        for fn in sorted(self.done):
            got = self.walks.returned(fn)
            if got is None or got[0] < len(PARAMS) and not got[1] and not got[2]:
                continue
            at = {a for a, _doubt in self.resolve(fn, got)}
            if len(at) == 1 and (one := at.pop()).known and not one.path and not one.moved:
                out[fn] = one.object
        return out


# -- a captain by its key ----------------------------------------------------------------------------------------
class Factions:
    """A made-up FactionMgr: a list of factions, each a record and a pointer to a pool, which has a list of pointers to captains."""

    def __init__(self, shapes: Shapes, of: str, path: Path):
        first, in_element, second, _last = path
        factions, d = shapes.field(shapes.fields[of], first)
        pools, e = shapes.field(shapes.fields[shapes.lead(of, path[:2]).object], second)
        record = next(f["at"] for f in factions["of"]["fields"] if f["is"] == "value" and f["kind"] == RECORD)
        if d or e or factions["how"] != "array" or pools["how"] != "range" or pools["of"]["is"] != "pointer":
            raise ValueError("no list of factions that each lead to a list of captains")
        self.manager, self.category, records, elements, lists = (MADE + i * APART for i in range(5))
        self.mem: List[Tuple[int, int, int]] = [(self.manager + first, 8, elements), (self.manager + first + factions["end"], 4, FACTIONS),
                                                (self.manager + first + LIST, 8, self.category),
                                                (self.category + CATEGORY["first_record"], 8, records)]
        self.records = [records + i * RECORD_AT["size"] for i in range(FACTIONS + 1)]       # the last is no faction's
        for at in self.records:
            self.mem += [(at + RECORD_AT["flags"], 1, 2), (at + RECORD_AT["category"], 8, self.category)]
        self.captains: Dict[Tuple[int, int], int] = {}
        for i in range(FACTIONS):
            pool, row = MADE + (8 + i) * APART, lists + i * 0x100
            at = elements + i * factions["stride"]
            self.mem += [(at + record, 8, self.records[i]), (at + in_element, 8, pool), (pool + second, 8, row),
                         (pool + second + pools["end"], 8, row + 8 * MEMBERS)]
            for k in range(MEMBERS):
                self.captains[i, k] = MADE + (0x100 + i * MEMBERS + k) * APART
                self.mem.append((row + 8 * k, 8, self.captains[i, k]))

    def asked(self, pe, insns: Dict, fn: int, manager: int, key: int, places: Tuple[int, int], faction: int, number: int) -> Optional[int]:
        """What fn returns for a key with the record of a faction at one place and a number at the other; None: it did not run."""
        p, at = Program(pe, None, insns), MADE + 6 * APART
        for a, size, value in self.mem + [(at + places[0], 8, self.records[faction]), (at + places[1], 4, number)]:
            p.give(a, size, value)
        p.reg.update({PARAMS[manager]: self.manager, PARAMS[key]: at})
        try:
            p.call(fn, STEPS)
        except EmuError:
            return None
        return p.reg["rax"]

    def finds(self, pe, fn: int, manager: int, key: int, places: Tuple[int, int]) -> bool:
        """fn returns each captain for its own key, and none for a number or a faction there is not."""
        insns: Dict = {}
        return all(self.asked(pe, insns, fn, manager, key, places, i, k) == self.captains.get((i, k), 0)
                   for i in range(FACTIONS + 1) for k in (*range(MEMBERS + 1), NOBODY))


def lookup(work: Work) -> Optional[Dict]:
    """The function that finds an object by a key: its address, the parameter the key is, where the key has the record and the number, and
    the way from the object that holds them all; None where there is none, or two."""
    out = []
    for fn in sorted(work.done):
        got = work.walks.returned(fn)
        if got is None or got[0] >= len(PARAMS) or len(got[1]) != 4:
            continue
        given = {at for at, _doubt in work.given.get((fn, got[0]), ())}
        if len(given) != 1 or (of := given.pop()).path or of.moved or not (to := work.shapes.lead(of.object, got[1], got[2])).known:
            continue
        for j in range(len(PARAMS)):
            read = {(path[0], w) for (root, path, _g), uses in work.walks.walk(fn).uses.items() if root == j and len(path) == 1 for _u, w in uses}
            pairs = [(a, b) for a, w in sorted(read) if w == 8 for b, x in sorted(read) if x == 4] if j != got[0] else []
            if pairs:
                made = Factions(work.shapes, of.object, got[1])
                out += [{"function": f"0x{fn:x}", "of": of.object, "to": to.object, "path": list(got[1]), "key": j, "record": a, "number": b}
                        for a, b in pairs if made.finds(work.pe, fn, got[0], j, (a, b))]
    return out[0] if len(out) == 1 else None


def keys(work: Work, fn: int, j: int, known: ObjectClasses, functions: Dict[int, Set[str]]) -> List[Dict]:
    """Every place whose address is handed on to the lookup as the key: in an object here, or in one of a class its caller is a function of."""
    out: Dict[Tuple[str, str, int], int] = {}
    seen, todo = {(fn, j)}, [(fn, j)]
    while todo:
        t, k = todo.pop()
        for f in work.callers(t):
            for to, given, _guards, _says in work.walks.walk(f).calls:
                v = given[k] if to == t else None
                if v is None:
                    continue
                if v[0] < len(PARAMS) and not v[1]:
                    if not v[2] and (f, v[0]) not in seen:          # it was itself handed the key
                        seen.add((f, v[0]))
                        todo.append((f, v[0]))
                    top = known.common(functions[f]) if v[2] and v[0] == 0 and f in functions else None
                    if top is not None:
                        at = "class", known.owner(top, v[2]), v[2]
                        out[at] = min(f, out.get(at, f))
                for place, _doubt in work.resolve(f, v):
                    if place.known and (place.moved or place.path):
                        at = "object", spelled(place.object, place.path), place.moved
                        out[at] = min(f, out.get(at, f))
    return [{"in": name, "is": kind, "at": f"0x{off:x}", "by": f"0x{f:x}"} for (kind, name, off), f in sorted(out.items())]


# -- one build -------------------------------------------------------------------------------------------------------
def spelled(name: str, path: Path) -> str:
    """What the places of a list's elements are filed under: `FactionMgr[0x98]`."""
    return name + "".join(f"[0x{x:x}]" for x in path)


def placed(name: str, path: Path) -> str:
    """A place: `FactionMgr[0x98]+0x8`."""
    return pointed.key((spelled(name, path[:-1]), path[-1]))


def bit_of(pick) -> Optional[List[int]]:
    """[a place, a bit of it] where that is what a function answers (picks.py)."""
    return [pick.at, pick.bit] if pick is not None and pick.how == "bit" else None


def said_so(said: Dict[Tuple[str, str], int], name: str) -> Dict[str, str]:
    """{"said": how a report has the name, itself where one does, "by": a function that says so}. `said`: Work.told's."""
    each = {as_: fn for (n, as_), fn in said.items() if n == name}
    as_ = min(each, key=lambda s: (len(s), s))          # a role only makes it longer
    return {"said": as_, "by": f"0x{each[as_]:x}"}


def besides(reads: Iterable[str], handed: Set[Tuple]) -> Dict[str, int]:
    """{a parameter after the second that a function reads: the constant every report hands it}."""
    return {r: values.pop() for i, r in enumerate(("r8", "r9")) if r in reads and len(values := {b[i] for b in handed}) == 1 and None not in values}


def tail_jumps(pe) -> PlacesByTarget:
    """Every `jmp rel32` of the code that may be one, by where it goes."""
    def pairs():
        for s in pe.sections:
            if s.executable and s.raw_size:
                raw = bytes(pe.section_raw(s))
                for m in re.finditer(rb"(?=\xe9(....))", raw, re.S):
                    t = s.rva + m.start() + 5 + int.from_bytes(m.group(1), "little", signed=True)
                    if pe.is_exec(t):
                        yield s.rva + m.start(), t
    return PlacesByTarget(pairs())


def loads(pe, globals_: Iterable[int]) -> Set[int]:
    """The functions in whose code a `mov r64, [rip + d]` of one of the globals may lie."""
    want, out = set(globals_), set()
    for s in pe.sections:
        if s.executable and s.raw_size:
            for m in re.finditer(rb"(?=[\x48\x4c]\x8b[\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....))", bytes(pe.section_raw(s)), re.S):
                at = s.rva + m.start()
                if at + 7 + int.from_bytes(m.group(1), "little", signed=True) in want and (f := pe.function_of(at)):
                    out.add(f[0])
    return out


def behind(work: Work, got: Dict, functions: Dict[int, Set[str]]) -> List[Dict]:
    """The objects' pointers that lead to an object of a class (pointed.shown). `got`: fields.places_of's, `functions`: fields.functions_of's."""
    asked: Dict[Tuple[str, Tuple[Path]], Set[int]] = collections.defaultdict(set)       # as pointed.shown reads them, a path for an offset
    for fn in work.done:
        for (root, path, moved), records in work.walks.walk(fn).checks.items():
            for at, _doubt in work._places(fn, root, path) if path and not moved else ():
                asked[at.object, (at.path + (at.moved,),)] |= records
    out, handed = [], {(name, (path,)): to for (name, path), to in work.handed.items()}
    for name, (path,) in sorted(set(handed) | set(asked)):
        f, d = work.shapes.slot(name, path)
        if not work.shapes.is_one(name, path) or work._known(name, path) or f is not None and not d and f["is"] != "pointer":
            continue
        proofs = pointed.shown((name, path), {**got, "handed": handed, "asked": asked}, functions)
        cls = pointed.nearest(proofs, got["known"].line)
        if cls is not None:
            out.append({"at": placed(name, path), "is": cls, "by": [[how, f"0x{f:x}", i] for how, f, i in sorted(proofs[cls])]})
    return out


def held(work: Work, got: Dict) -> List[Dict]:
    """The classes' own pointers that lead to an object here."""
    out = []
    for (cls, path), to in sorted(got["handed"].items()):
        said = {work.only(f): f for f, j in sorted(to, reverse=True) if j == 0 and work.only(f)} if len(path) == 1 else {}
        if len(said) == 1:
            (name, fn), = said.items()
            out.append({"at": pointed.key((cls, path[0])), "to": name, "by": f"0x{fn:x}"})
    return out


def free_of(classes: Iterable[Dict]) -> Optional[int]:
    """The function the classes' destructors free an object with (classes.json's rows), where all call one."""
    of = {d["delete"] for c in classes if (d := c["vtable"].get("destructor"))}
    return int(of.pop(), 16) if len(of) == 1 else None


def worked(reader, doc: Dict, categories: Dict[str, str], enums: Iterable[Dict], settings=None, free: Optional[int] = None) -> Work:
    """Work of one exe. `doc`: its saved.json; `categories`: database.json's; `enums`: schemas.json's; `settings`: getters.returns'; `free`:
    free_of's."""
    return worked_on(reader, HelperReader(reader).stack.raises, own_blocks(reader), doc, categories, enums, settings, free)


def worked_on(reader, ends, blocks, doc: Dict, categories: Dict[str, str], enums: Iterable[Dict], settings=None, free: Optional[int] = None) -> Work:
    """`ends(t)`: a call to t does not return; `blocks`: a decoder of the reader's code, with a cache."""
    pe, fg, decoder, shapes = reader.pe, FlowGraph(reader), Decoder(), Shapes(doc)
    walks = WorkWalks(reader, fg, ends, blocks, form(pe, decoder, named_calls(pe, decoder)),
                      {int(g, 16): path for path, g in categories.items()}, Picks(pe, enums), shapes, settings)
    walks.free = free
    walks.report, walks.names = find(pe, decoder), Names(pe)
    sites = CallSites(reader, fg, blocks)
    start: Dict[int, Optional[str]] = {fg.primary(fn): None for fn in loads(pe, {g for g, _path in shapes.ways})}
    start.update({int(fn, 16): o["name"] for o in doc["objects"] for fn in o["functions"]})
    return Work(walks, sites.sites, tail_jumps(pe), start, reader.sites)


def document(work: Work, got: Dict, functions: Dict[int, Set[str]], records: Dict[int, str] = MappingProxyType({}),
             slots: Callable[[int], List[int]] = lambda _t: []) -> Dict:
    """savedwork.json (slots(t): the functions of the table at t): {"functions": how many were read, "links", "sizes", "references", each with
    the tables stored in it and its type's function (references.py), "heads", "lists", "arrays", "behind", "held",
    "lookup", "keys", "rooms": the bytes of a text, "told" and "answers": what the game's reports tell of a place, and of an object by a function that answers for it,
    "getters": {a function: the object it returns},
    "workers": {a function: {its parameter: the object that is}}, "classes": {an object, or a list's elements: fields.to_json's rows}}."""
    places: Dict[str, Dict[int, Dict]] = collections.defaultdict(dict)
    for name, by in work.uses(records).items():
        for path, uses in by.items():
            if uses:
                places[spelled(name, path[:-1])][path[-1]] = uses
    find, classes, tables = lookup(work), behind(work, got, functions), work.tables()
    refs, ways = work.references(tables), {placed(*at): at for at in work.handed}
    to = work.targets(refs, tables, {**work.shapes.links, **{ways[r["at"]]: r["is"] for r in classes if r["at"] in ways}})
    told, answers = ([(k, {"name": name, "kind": min(r["kinds"]), **said_so(r["said"], name)}, r) for k, r in sorted(rows.items(), key=str)
                      if (name := one_name(r["names"])) and len(r["kinds"] - {None}) == len(r["kinds"]) == len(r["widths"]) == 1] for rows in work.told())
    return {"functions": len(work.done),
            "links": [{"at": placed(*at), "to": name, "by": f"0x{work.why[at]:x}"} for at, name in sorted(work.shapes.links.items())],
            "sizes": [{"at": name, "size": n, "by": f"0x{fn:x}"} for name, (n, fn) in work.sizes().items()],
            "references": [{"at": placed(*at), **({"to": to[at]} if at in to else {}), "by": f"0x{fn:x}",
                            **({"tables": [f"0x{t:x}" for t in ts]} if (ts := sorted(t for t in tables.get(at, ()) if slots(t))) else {}),
                            **({"type": f"0x{of:x}"} if (of := typed(tables.get(at, ()), slots)) is not None else {})} for at, fn in sorted(refs.items())],
            "heads": [{"at": placed(*at), "by": f"0x{fn:x}"} for at, fn in sorted(work.heads().items())],
            "lists": [{"at": placed(*at), **row, "by": f"0x{work.why[at]:x}"} for at, row in sorted(work.shapes.lists.items())],
            "grown": [{"at": placed(*at), "size": max(fns.values()), "by": f"0x{min(fns):x}"} for at, fns in sorted(work.grown().items())],
            "arrays": [{"at": placed(*at), **row, "by": f"0x{work.why[at]:x}"} for at, row in sorted(work.shapes.arrays.items())],
            "behind": classes, "held": held(work, got), "lookup": find,
            "keys": keys(work, int(find["function"], 16), find["key"], got["known"], functions) if find else [],
            "rooms": [{"at": placed(*at), "size": n, "by": f"0x{fn:x}"} for at, said in sorted(work.rooms().items()) if len(said) == 1 for n, fn in said.items()],
            "told": [{"at": placed(*at), "width": min(r["widths"]), **row} for at, row, r in told],
            "answers": [{"in": name, "function": f"0x{fn:x}", "given": given if given is not None or len(r["given"]) > 1 else min(r["given"]),
                         "reads": work.reads(fn), "beside": besides(work.reads(fn), r["beside"]), "bit": bit_of(work.walks.picks(fn, given)), **row}
                        for (name, fn, given), row, r in answers],
            "getters": {f"0x{fn:x}": name for fn, name in work.getters().items()},
            "workers": {f"0x{fn:x}": {str(j): name for j, name in by.items()} for fn, by in work.workers().items()},
            "classes": {name: fields.to_json(places[name]) for name in sorted(places)}}


# -- both builds -----------------------------------------------------------------------------------------------------
def named(doc: Dict) -> Dict[str, Dict[int, Dict]]:
    """{an object, or a list's elements: {offset: saved.json's row of a value there}}."""
    out: Dict[str, Dict[int, Dict]] = {}

    def add(name: str, rows: List[Dict]):
        out[name] = {f["at"]: f for f in rows if f["is"] in ("value", "flags")}
        for f in rows:
            if f["is"] == "list" and f["of"]["is"] == "struct":
                add(f"{name}[0x{f['at']:x}]", f["of"]["fields"])
            elif f["is"] == "list" and f["of"]["is"] == "value":
                out[f"{name}[0x{f['at']:x}]"] = {0: f["of"]}
    for o in doc["objects"]:
        add(o["name"], o["fields"])
    return out


def proven(docs: Dict[str, Dict], schemas: Dict[str, Dict], search: Dict[str, str]) -> Dict:
    """What the header takes (emit_saved.py): `agreed` and {"rows": {an object, or a list's elements: fields.agreed's rows}, "records": {(such
    a name, an offset): recordtypes.mark's row}, of the values that have a name too}. `schemas`: each build's schemas.json; `search`:
    recordtypes.mark's."""
    out, rows = agreed(docs), fields.agreed(docs)
    setnames.mark(rows, docs, schemas)
    for r in out["told"]:
        name, _plus, at = r["at"].rpartition("+")
        if int(at, 16) in rows.get(name, {}):
            rows[name][int(at, 16)]["told"] = r
    leading = {name: {off: r for off, r in fs.items() if r["kind"] == "pointer"} for name, fs in rows.items()}
    objects = {(at["at"].partition("+")[0], int(at["at"].partition("+")[2], 16)) for at in out["links"] + out["behind"]}
    marked, _refused, _both = recordtypes.mark(leading, {b: d["classes"] for b, d in docs.items()}, {}, objects, setnames.declared(schemas),
                                               recordtypes.Types(next(iter(schemas.values()))["types"]), search)
    return {**out, "rows": rows, "records": marked}


def control(saved: Dict, rows: Dict[str, Dict[int, Dict]]) -> Tuple[int, List[str]]:
    """(how many places that have a name the uses decide too, those they decide otherwise). `rows`: fields.agreed's."""
    n, bad = 0, []
    for name, values in sorted(named(saved).items()):
        for at, f in sorted(values.items()):
            r = rows.get(name, {}).get(at)
            if r is None:
                continue
            n += 1
            kind = f.get("kind")
            want = {RECORD: "pointer", FLOAT: "float", TEXT: r["kind"]}.get(kind, "integer")
            signed = bool(f.get("signed")) if kind in (INT, UINT) and f["width"] == 4 else r["signed"]
            if r["width"] != f["width"] or r["kind"] not in (None, "flag", want) or r["signed"] not in (None, signed):
                bad.append(f"{name}+0x{at:x} {f.get('name', 'flags')}")
    return n, bad


def agreed(docs: Dict[str, Dict]) -> Dict:
    """What every build shows of the links, the lists, the pointers to and from classes, the lookup and the keys: a row of each, with "by"
    the function of each build; "differ": what one shows and another does not; "one": a class of what a pointer leads to that one build
    shows, by a method called on it, where the other shows none (its compiler wrote the method out in place), a list that grows, a reference or
    a head. A list grows, and its elements are references, where one build shows it: it lies at one place on both, and is as wide."""
    out: Dict = {"differ": [], "one": []}
    for kind, names in (("links", ("to",)), ("lists", ("how", "end", "stride")), ("arrays", ("count", "stride")), ("sizes", ("size",)), ("rooms", ("size",)),
                        ("behind", ("is",)), ("held", ("to",)), ("keys", ("is",))):
        rows = {b: {(r.get("in"), r["at"], *(r[n] for n in names)): r for r in d[kind]} for b, d in docs.items()}
        every = set().union(*rows.values()) if rows else set()
        both = {k for k in every if all(k in r for r in rows.values())}
        out[kind] = [{**next(iter(rows.values()))[k], "by": {b: r[k]["by"] for b, r in rows.items()}} for k in sorted(both, key=str)]
        for k in sorted(every - both, key=str):
            alone = kind == "behind" and sum(k[:2] in {x[:2] for x in r} for r in rows.values()) == 1
            out["one" if alone else "differ"].append(f"{kind} {' '.join(str(x) for x in k if x)}")
    wide = {f"{name}[{at}]+0x0" for r in out["lists"] if r["stride"] == REFERENCE for name, _plus, at in (r["at"].rpartition("+"),)}
    for kind in ("references", "heads"):
        rows = {b: {r["at"]: r for r in d[kind]} for b, d in docs.items()}
        out[kind] = []
        for at in sorted(set().union(*rows.values())):
            by = {b: r[at]["by"] for b, r in rows.items() if at in r}
            to = {r[at]["to"] for r in rows.values() if "to" in r.get(at, ())}
            if len(to) > 1:
                out["differ"].append(f"{kind} {at} {' '.join(sorted(to))}")
            if len(by) == len(docs) or kind == "references" and at in wide:
                types = {b: t for b, r in rows.items() if (t := r.get(at, {}).get("type")) is not None}
                out[kind].append({"at": at, **({"to": to.pop()} if len(to) == 1 else {}), **({"types": types} if types else {}), "by": by})
            else:
                out["one"].append(f"{kind} {at}")
    rows = {b: {r["at"]: r for r in d["grown"]} for b, d in docs.items()}
    out["grown"] = [{"at": at, "by": {b: r[at]["by"] for b, r in rows.items() if at in r}} for at in sorted(set().union(*rows.values()))]
    out["one"] += [f"grown {r['at']}" for r in out["grown"] if len(r["by"]) < len(docs)]
    finds = {b: d["lookup"] for b, d in docs.items()}
    alike = {json.dumps({k: v for k, v in (f or {}).items() if k != "function"}, sort_keys=True) for f in finds.values()}
    out["told"], out["answers"] = _told_alike(docs)
    out["lookup"] = {**next(iter(finds.values())), "function": {b: f["function"] for b, f in finds.items()}} if len(alike) == 1 and all(finds.values()) else None
    if out["lookup"] is None and any(finds.values()):
        out["differ"].append("lookup")
    return out


def lead(references: List[Dict], classes: Dict[Tuple[str, str], str]) -> None:
    """Say of `agreed`'s references that nothing says it of what they lead to: where those of their types in the engine's classes do
    (`classes`: references.classes_of's)."""
    for r in references:
        to = {classes.get(t) for t in r.get("types", {}).items()} if "to" not in r else set()
        if len(to) == 1 and None not in to:
            r.update({"to": to.pop(), "alike": True})


def _told_alike(docs: Dict[str, Dict]) -> Tuple[List[Dict], List[Dict]]:
    """What the reports of every build tell: of a place the same name, and by one function each the same answer about an object."""
    out = []
    for kind, key, more in (("told", ("at", "name", "said", "kind", "width"), ()),
                            ("answers", ("in", "name", "said", "given", "kind", "reads", "beside", "bit"), ("function",))):
        rows = {b: collections.defaultdict(list) for b in docs}
        for b, d in docs.items():
            for r in d[kind]:
                rows[b][tuple(tuple(sorted(v.items())) if isinstance(v := r[n], dict) else tuple(v) if isinstance(v, list) else v for n in key)].append(r)
        both = sorted(set.intersection(*(set(r) for r in rows.values())) if rows else (), key=str)
        out.append([{**dict(zip(key, k)), **{n: {b: r[k][0][n] for b, r in rows.items()} for n in (*more, "by")}} for k in both
                    if all(len(r[k]) == 1 for r in rows.values())])
    return out[0], out[1]


def compare(a: Dict, b: Dict) -> Dict:
    """fields.compare's of the places, with what one build shows and the other does not of the rest among "differ"."""
    got, places = agreed({"a": a, "b": b}), fields.compare(a, b)
    return {**places, "ways": sum(len(got[k]) for k in ("links", "behind", "held", "keys")),
            **{k: len(got[k]) for k in ("lists", "grown", "arrays", "sizes", "rooms", "references", "heads", "told", "answers")},
            "differ": got["differ"] + places["differ"], "one": got["one"] + places["one"]}


def compare_line(c: Dict) -> str:
    n = c["alike"] + len(c["fuller"])
    return (f"| What the code that works on the saved objects shows (roadmap 3.16) | {n} places alike, {len(c['one'])} on one build only, {c['ways']} "
            f"pointers and keys, {c['lists']} lists, {c['grown']} that grow, {c['arrays']} arrays in place, {c['sizes']} sizes, {c['rooms']} rooms of texts, {c['references']} references and "
            f"{c['heads']} heads of linked lists alike, {c['told']} places and {c['answers']} functions the reports name, {len(c['differ'])} differ{': ' if c['differ'] else ''}{', '.join(c['differ'][:8])} |")


def report_lines(doc: Dict) -> List[str]:
    """report.md's section on one build."""
    rows = [r for rs in doc["classes"].values() for r in rs]
    find = doc["lookup"]
    lines = ["", "## The code that works on the saved objects (roadmap 3.16)", "",
             f"{doc['functions']} functions work on one, {len(doc['getters'])} of them return one. {len(rows)} places touched, "
             f"{sum('why' not in r for r in rows)} with a proven width. {len(doc['lists'])} lists are walked that the save code does not name, "
             f"{len(doc['arrays'])} arrays in place indexed; "
             f"{len(doc['references'])} references to objects and {len(doc['heads'])} heads or nodes of linked lists.", "",
             f"- a {find['to']} is looked up by its key by {find['function']}: a {find['of']} in, a record at +0x{find['record']:x} of the key and a "
             f"number at +0x{find['number']:x}" if find else "- no lookup by key"]
    lines += [f"- key: {k['in']}+{k['at']}" for k in doc["keys"]]
    lines += [f"- {r['at']}: an array of {r['count']}, 0x{r['stride']:x} bytes each" for r in doc["arrays"]]
    lines += [f"- {r['at']}: 0x{r['size']:x} bytes, freed so by {r['by']}" for r in doc["sizes"]]
    lines += [f"- {r['at']} leads to {r.get('to') or r['is']}" for kind in ("links", "behind", "held") for r in doc[kind]]
    lines += [f"- {r['at']} is reported as {r['name']} ({r['kind']})" for r in doc["told"]]
    lines += [f"- {r['in']}: {r['function']} answers {r['name']} ({r['kind']})" for r in doc["answers"]]
    return lines


def dump(doc: Dict, head: Dict) -> str:
    return fields.dump(doc, head)
