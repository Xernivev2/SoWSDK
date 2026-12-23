# SPDX-License-Identifier: MIT
"""The lists the engine's objects grow (roadmap 3.18, step 3), found by the functions that work on them.

THE LIST: 0x18 bytes, `{T* first; T* last (one past the last); uint32 room; bool owned}`. The room is in elements; owned says whether the list
frees them. A `std::vector` has the address where its room ends in place of the last two.

THE PROOF is a run (emulate.Program) of a function on a made-up list, handed its address first:
- one that ADDS moves `last` on by an element, at 0, 1 and 5 elements with room for one more, changes nothing else of the list, and does
  something else where there is no room (it moves the elements first): a vector's function sees room for more, or never any. How far it
  moved is how long an element is.
- one that FREES the list hands the elements' address to one more function where the list owns them than where it does not. It counts the
  elements before (to destroy each): how many it finds in 1 << 24 bytes says how long one is, held against its counts of 3 and 5.

A place of an object whose address the code hands to such a function holds a list. Two lists that one function works on are of one type: the
linker folds no functions, so each type of list has its own. What is found of one list's elements is so of all of its type's (`one_type`:
their first elements are one object to pointed.py, which reads what lies there). What the code does with any element is the first's, by the
place's distance from the first or from the last modulo an element (`folding`).

WHAT IS ADDED. In the same run the function makes the new element. Where it makes a reference in it, all of one is there to be read (references.py):
a table, the two links that lead to themselves, its own address (`Growers.makes`). So the table says which type of reference, whatever else the
code does with the list.

IN PLACE. Where the compiler wrote the freeing out in a function's own code (`freed`), that asks the byte that says whether the list owns its elements,
hands their address on, and puts 0 in all four parts. No other type of list can be told from it: each is of its own, but for the lists one address frees.

HOW LONG AN ELEMENT IS where no function says it: a loop that goes over a list moves its pointer by an element each time (objwalk's use `steps`), and what
asks how many there are divides how far its end is from its start by an element (`counts`; `divisor`).

CONTROLS (tests): where two sources say how long an element is they agree; the fields the code uses at a list's +0x10 and +0x14, which the
proof does not look at, are a 4-byte number and a byte; the lists of the saved objects that the save code's own loops show (savedwork.py)
are the ones found here, with elements as long.
PREMISE: a function that does all this to a made-up list is one of the engine's list.

COPIES. A list's elements are copied (into more room, from another list) by a function that writes a whole one from the same places of
another (`whole`). Such a store is no other source of what a setting fills (setnames.py).
"""

from __future__ import annotations

import collections
from typing import Callable, Dict, FrozenSet, Hashable, Iterable, List, NamedTuple, Optional, Set, Tuple

from . import arrays, references
from .emulate import _STACK, EmuError, Program
from .vtables import mnemonic

Path = Tuple[int, ...]
At = Tuple[str, Path]           # (a class, a path in its object): where a list lies
READ = "record "                # the use `record Combat.Hit/Hit` (recordtypes.READ_AS)
LIST, STEPS = "list", "steps"   # uses of a place: a function that adds to a list or frees it is handed its address (their width: an element's,
FREES, COUNTS = "frees", "counts"           # 0 where nothing shows it), a loop moves the pointer there on by their width each time, code frees one there
USES = frozenset({LIST, STEPS, FREES, COUNTS})      # (`freed`), and code divides how far its end is from its start by their width
COPY = "set copy "              # objwalk's use `set` by a function that stores nothing but constants and the same places of another object
FIRST, LAST, ROOM, OWNED, SIZE = 0, 8, 0x10, 0x14, 0x18     # where a list has its parts, and its size
MADE = 0x5_4000_0000            # where the made-up list lies,
ELEMENTS = 0x5_5000_0000        # ... its elements,
VALUE = 0x5_6000_0000           # ... and what is added to it
MOST = 0x400                    # bytes of the longest element
MANY = 1 << 24                  # bytes of elements, more than MOST squared: how many there are says how long one is
LIMIT = 3000                    # instructions of one run


def widths(uses: Iterable[Tuple[str, int]]) -> List[int]:
    """How wide a place's uses are, of {(use, width)}: an element's length is no width of the pointer to it."""
    return [w for u, w in uses if u not in USES] or [1]


class _Run(Program):
    """A run on the made-up list that follows nothing called with its elements' address, and keeps what else each such call is handed."""

    def __init__(self, pe, insns: Dict):
        super().__init__(pe, None, insns)
        self.with_: List[int] = []

    def _target(self, insn) -> Optional[int]:
        to = super()._target(insn)
        if to is None or self.reg.get("rcx") != ELEMENTS or mnemonic(insn) == "jmp" and (self.pe.function_of(to) or (0,))[0] != to:
            return to
        self.with_.append(self.reg.get("rdx"))
        self.reg["rax"] = 0
        return None


class Growers:
    """Which functions work on a list the game grows, handed its address: how wide an element is for one that adds one or frees the list, 0
    where one that frees it does not say, None for any other."""

    def __init__(self, pe):
        self.pe, self.known, self.insns = pe, {}, {}
        self.made: Dict[int, Dict[int, int]] = {}

    def __call__(self, fn: int) -> Optional[int]:
        if fn not in self.known:
            self.known[fn] = self._read(fn)
        return self.known[fn]

    def _run(self, fn: int, used: int, room: int, owned: int) -> Tuple[Optional[Tuple[int, ...]], int, Set[int]]:
        """(the list's parts after fn, handed it with `used` bytes of elements and room for `room`, None where the run ends otherwise,
        how many calls had its elements' address, the numbers those were handed with it, or that it left in its caller's part of the frame)."""
        parts, p = self._ran(fn, used, room, owned)
        return parts, len(p.with_), {*p.with_} | {int.from_bytes(bytes(p.mem.get(_STACK + 8 * i + k) or 0 for k in range(8)), "little") for i in range(1, 5)}

    def _ran(self, fn: int, used: int, room: int, owned: int) -> Tuple[Optional[Tuple[int, ...]], _Run]:
        p = _Run(self.pe, self.insns)
        for off, size, v in ((FIRST, 8, ELEMENTS), (LAST, 8, ELEMENTS + used), (ROOM, 4, room), (OWNED, 1, owned)):
            p.give(MADE + off, size, v)
        for at in (ELEMENTS + used, VALUE):
            p.mem.update((at + i, 0) for i in range(MOST))
        p.reg.update(rcx=MADE, rdx=VALUE, r8=VALUE, r9=0)
        parts = None
        try:
            p.call(fn, LIMIT)
            parts = tuple(p.load(MADE + off, size) for off, size in ((FIRST, 8), (LAST, 8), (ROOM, 4), (OWNED, 1)))
        except EmuError:
            pass
        return parts, p

    def makes(self, fn: int) -> Dict[int, int]:
        """{a place of the element that fn adds: the table of the reference it makes there}, {} of one that adds none."""
        if fn not in self.made:
            out, wide = {}, self(fn) or 0
            mem = self._ran(fn, wide, 9, 0)[1].mem if wide >= references.SIZE else {}
            for x in range(0, wide - references.SIZE + 1, 8):
                at = ELEMENTS + wide + x                # the element after the one that is there
                table, after, before, itself = (int.from_bytes(bytes(mem.get(at + off + k) or 0 for k in range(8)), "little")
                                                for off in (0, references.LINK, references.LINK + 8, references.ITSELF))
                if after == before == at + references.LINK and itself == at and (t := self.pe.va_to_rva(table)) is not None:
                    out[x] = t
            self.made[fn] = out
        return self.made[fn]

    def _read(self, fn: int) -> Optional[int]:
        kept, calls, _left = self._run(fn, 0, 9, 0)
        if self._run(fn, 0, 9, 1)[1] > calls:           # it frees what the list owns, having counted its elements
            sizes = {MANY // n for n in self._run(fn, MANY, 9, 0)[2] if n is not None and MANY // MOST <= n <= MANY}
            return next((s for s in sorted(sizes) if all(n in self._run(fn, n * s, 9, 0)[2] for n in (3, 5))), 0)
        wide = kept[1] - ELEMENTS if kept else 0
        if wide and wide <= MOST and all(self._run(fn, n * wide, room, 0)[0] == (ELEMENTS, ELEMENTS + (n + 1) * wide, room, 0) for n, room in ((0, 1), (1, 2), (5, 6))) \
                and not any(self._run(fn, n * wide, n, 0)[0] == (ELEMENTS, ELEMENTS + (n + 1) * wide, n, 0) for n in (1, 5)):
            return wide
        return None


def divisor(by: int, shift: int) -> Optional[int]:
    """What it divides a number by to shift it right, or, where `by` is not 0, the high half of its product with `by`: MSVC divides by n so, with the
    least number above 2 ** (64 + shift) / n."""
    if not by:
        return 1 << shift
    n = (1 << 64 + shift) // (by - 1) if by > 1 else 0
    return n if n and (1 << 64 + shift) // n + 1 == by else None


def freed(uses: Dict[Tuple, Dict[Tuple[str, int], int]], calls: Iterable[Tuple]) -> Dict[Tuple, int]:
    """The lists a function frees by code of its own, of its walk (objwalk.Walk.uses, calls): {(root, the path to one, guards): the address where it
    asks whether the list owns its elements}. It asks the byte that says so, hands their address on, and puts 0 in all four parts, that byte's too."""
    out = {}
    for (root, path, guards), those in uses.items():
        if path and ("zero", 1) in those and ("clear", 1) in those:
            at = path[-1] - OWNED
            if all(("clear", w) in uses.get((root, path[:-1] + (at + off,), guards), ()) for off, w in ((FIRST, 8), (LAST, 8), (ROOM, 4))) \
                    and any(v is not None and v[:4] == (root, path[:-1] + (at,), 0, 8) for _t, given, _g, _says in calls for v in given):
                out[root, path[:-1] + (at,), guards] = those["zero", 1]
    return out


# -- one build ---------------------------------------------------------------------------------------------------------
class Found(NamedTuple):
    type: int                   # the first of the functions that lists of its type share, or the address where code frees this one in place
    size: int                   # an element's, 0 where nothing shows it
    by: int                     # one that is handed this list, or frees it in place
    here: Optional[int] = None  # the address where code frees it in place, which no function is handed


def one_of(same: Iterable[Iterable]) -> Dict:
    """{each: the least of those that are one with it}, of sets of things that are one."""
    first: Dict = {}

    def of(x):
        while first.setdefault(x, x) != x:
            x = first[x]
        return x
    for those in same:
        those = list(those)
        for x in those:
            a, b = sorted((of(those[0]), of(x)))
            first[b] = a
    return {x: of(x) for x in list(first)}


def find(got: Dict, growers: Callable[[int], Optional[int]]) -> Dict[At, Found]:
    """The lists among fields.places_of's places: each whose address a function that works on one is handed, or that code frees in place."""
    fns: Dict[At, Set[int]] = {}
    for at, those in got["given"].items():
        if mine := {f for f, i in those if i == 0 and growers(f) is not None}:
            fns[at] = mine
    first = one_of(fns.values())
    types = {at: (first[min(mine)], min(mine), None) for at, mine in fns.items()}
    types.update({(cls, p): (at, f, at) for cls, ps in got["places"].items() for p, uses in ps.items() if (cls, p) not in fns
                  for (u, _w), (f, at) in uses.items() if u == FREES})
    sizes: Dict[int, Set[int]] = collections.defaultdict(set)
    for (cls, p), (t, _by, _here) in types.items():
        sizes[t] |= {n for f in fns.get((cls, p), ()) if (n := growers(f))}
        sizes[t] |= {n for u, n in got["places"].get(cls, {}).get(p, ()) if u in (STEPS, COUNTS)}
    return {at: Found(t, next(iter(sizes[t])) if len(sizes[t]) == 1 else 0, by, here) for at, (t, by, here) in types.items()}


def folding(lists: Dict[At, Found], owner: Callable[[str, int], str]) -> Callable[[str, Path], Path]:
    """fold(class, path): the same place of a list's first element, whether the code reached it from the first or from the end.
    owner(class, offset): the class whose own part holds it, which has the list."""
    def at(cls: str, p: Path) -> Path:
        out = p[:1]
        cls = owner(cls, p[0]) if p else cls
        for off in p[1:]:
            for begins in (out, out[:-1] + (out[-1] - LAST,)):
                if (found := lists.get((cls, begins))) is not None and found.size:
                    out, off = begins, off % found.size
                    break
            out += (off,)
        return out
    return at


def whole(copied: Dict[Tuple[int, int], bool], size: int) -> bool:
    """Whether these stores of a function (objwalk.Walk.copied) write an object of `size` bytes from its first to its last, but for what
    aligns the next one, and none puts there what is neither a constant nor the same place of the other object: it copies one."""
    end = 0
    for off, width in sorted(copied):
        if off < 0 or off - end >= max(width, 1) or off + width > size:
            return False
        end = max(end, off + width)
    return all(copied.values()) and size - end < 8


def read(got: Dict, growers: Callable[[int], Optional[int]], owner: Callable[[str, int], str], makes: Callable[[int], Dict[int, int]] = lambda _f: {}) -> None:
    """Put what is done to any element of a list on its first, in fields.places_of's result, and the lists into it ("lists"), with the references
    that what adds to one makes in an element (`makes`: Growers.makes; "makes": {a list's type: {a place of its element: the tables}}). What a
    function that copies a whole element stores there says nothing (COPY): it is what lay there in another; elsewhere it is `set`."""
    arrays.move(got, folding(find(got, growers), owner))
    arrays.fold(got, owner)                             # an element may hold arrays
    got["lists"] = find(got, growers)
    got["makes"] = {}
    for (cls, p), found in got["lists"].items():
        got["places"][cls].setdefault(p, {})[LIST, found.size] = (found.by, found.by)
        for x, t in [made for f, i in got["given"].get((cls, p), ()) if not i for made in makes(f).items()]:
            got["makes"].setdefault(found.type, {}).setdefault(x, set()).add(t)
    for cls, ps in got["places"].items():
        for p, uses in ps.items():
            for u, w in [k for k in uses if k[0].startswith(COPY)]:
                where, found = uses.pop((u, w)), got["lists"].get((cls, p[:-1]))
                if found is None or not found.size or not whole(got["walks"][int(u[len(COPY):], 16)].copied, found.size):
                    k = u.split(" ")[0], w
                    uses[k] = min(where, uses.get(k, where))


def tables_in(got: Dict) -> FrozenSet[int]:
    """The tables of the references that what adds to a list makes in an element, of read's result."""
    return frozenset(t for by in got.get("makes", {}).values() for ts in by.values() for t in ts)


def one_type(lists: Dict[At, Found]) -> List[Set[Tuple[str, int]]]:
    """The places of the pointers to the first element, those of the classes' lists of one type together: they lead to objects of one class."""
    out: Dict[int, Set[Tuple[str, int]]] = collections.defaultdict(set)
    for (cls, p), found in lists.items():
        if len(p) == 1:
            out[found.type].add((cls, p[0]))
    return [out[t] for t in sorted(out)]


def at_places(found: Dict[Hashable, List[Found]]) -> Dict[Hashable, Found]:
    """The list at each place, of what every path that leads there says (its class's own functions, a pointer to such an object): one, so what they are of
    is one type, a function's where any is, as long as the type is said to be; it is freed in place where no path has it handed to a function."""
    first = one_of(((f.here is not None, f.type) for f in those) for those in found.values())
    sizes: Dict[Tuple, Set[int]] = collections.defaultdict(set)
    for those in found.values():
        for f in those:
            sizes[first[f.here is not None, f.type]] |= {f.size} - {0}
    out = {}
    for at, those in found.items():
        best = min(those, key=lambda f: (f.here is not None, f))
        t = first[best.here is not None, best.type]
        out[at] = best._replace(type=t[1], size=next(iter(sizes[t])) if len(sizes[t]) == 1 else 0)
    return out


def rows(got: Dict, where: Callable[[str, Path], Optional[Tuple[str, int]]], shown: Callable[[Tuple], Dict[str, Set]],
         nearest: Callable[[Iterable[str]], Optional[str]], of_refs: FrozenSet[int], slots: Callable[[int], List[int]]) -> List[Dict]:
    """[{"at": a class or an object behind pointers and a place of it that a list lies at (`where`: of a path, None of one too far), "type": one of
    the functions its type's lists share, "in_place": the address where code frees it, of one no function is handed, "size": an element's or 0, "leads": {a place of an element whose pointer leads to an object of a
    class: that class}, "references": {a place of an element that holds a reference: its type's function or None}}], of got["lists"]. What
    lies in an element is said of a type by its lists in classes, all together; "read": {a type of record: an instruction} by this list's own
    elements alone, those a pointer each: the engine has one type for a pointer to a record, whatever the record's (recordtypes.py)."""
    owner, size = got["known"].owner, got["known"].size
    each: Dict[Tuple[str, int], List[Found]] = collections.defaultdict(list)
    for k, f in got["lists"].items():
        if (to := where(*k)) is not None:
            each[to].append(f)
    found = at_places(each)
    types = {f.type: found[to].type for to, those in each.items() for f in those}       # each path's type, as that of all

    def within(f: Found, x: int) -> int:
        """The same place of the first element (found by where a pointer leads, read's fold did not know the class's list)."""
        return x % f.size if f.size else x
    leads: Dict[int, Dict[int, Dict[str, Set]]] = collections.defaultdict(lambda: collections.defaultdict(dict))
    tables: Dict[int, Dict[int, Set[int]]] = collections.defaultdict(lambda: collections.defaultdict(set))
    for cls, p in {k for name in ("handed", "asked") for k in got[name]}:
        if len(p) == 2 and (f := found.get((cls, p[0]))) is not None:
            for c, how in shown((cls, *p)).items():
                leads[f.type][within(f, p[1])].setdefault(c, set()).update(how)
    for (cls, p), ts in got["images"].items():          # by the class whose function stores them, which may be below the one that has the list
        if len(p) == 2 and cls in size and 0 <= p[0] < size[cls] and (f := found.get((owner(cls, p[0]), p[0]))) is not None:
            tables[f.type][within(f, p[1])] |= ts
    for t, by in got.get("makes", {}).items():
        for x, ts in by.items():
            tables[types.get(t, t)][x] |= ts
    out = []
    for (name, off), f in sorted(found.items()):
        own = got["places"].get(name, {}).get((off, 0), {}) if f.size == 8 else {}
        held = {x: ts for x, ts in sorted(tables[f.type].items()) if of_refs & ts}
        out.append({"at": f"{name}+{off:#x}", "type": f"{f.type:#x}", **({"in_place": f"{f.here:#x}"} if f.here is not None else {}), "size": f.size,
                    "leads": {f"{x:#x}": c for x, by in sorted(leads[f.type].items()) if (c := nearest(by)) is not None},
                    "references": {f"{x:#x}": f"{fn:#x}" if (fn := references.typed(ts, slots)) is not None else None for x, ts in held.items()},
                    "read": {u[len(READ):]: f"{ea:#x}" for (u, _w), (_f, ea) in sorted(own.items()) if u.startswith(READ)}})
    return out


# -- every build -------------------------------------------------------------------------------------------------------
class List(NamedTuple):
    type: Tuple[str, int]                       # the first place of those that hold lists of its type
    size: int                                   # an element's, 0 where not known
    leads: Dict[int, str]                       # {a place of an element whose pointer leads to an object of a class: that class}
    references: Dict[int, Dict[str, Optional[str]]]     # {a place of an element that holds a reference: {build: its type's function}}
    shown: Dict[str, str]                       # {build: the function that lists of its type share there, or where code frees this one in place}
    read: Dict[str, Dict[str, str]]             # {build: {a type of record this list's own elements are read as: an instruction}}
    here: FrozenSet[str] = frozenset()          # the builds where it is code that frees it in place


def _place(text: str) -> Tuple[str, int]:
    name, _plus, off = text.rpartition("+")
    return name, int(off, 16)


def agreed(docs: Dict[str, List[Dict]]) -> Tuple[Dict[Tuple[str, int], List], List[str]]:
    """({a place that holds a list on every build: the List there}, the places where the builds do not agree). Lists of one type on one build
    are of one type, and what one build shows of a type's size holds on every build; what an element leads to is known where every
    build shows it."""
    each = {b: {_place(r["at"]): r for r in rows} for b, rows in docs.items()}
    every = set.intersection(*(set(e) for e in each.values())) if each else set()
    differ = [f"{n}+{off:#x}: a list on one build only" for n, off in set().union(*each.values()) - every]
    alike: Dict[Tuple[str, str], List[Tuple[str, int]]] = collections.defaultdict(list)
    for b, e in each.items():
        for at in every:
            alike[b, e[at]["type"]].append(at)
    first = one_of(alike.values())
    kinds: Dict[Tuple[str, int], List[Tuple[str, int]]] = collections.defaultdict(list)
    for at in sorted(every):
        kinds[first[at]].append(at)
    out = {}
    for t, ats in kinds.items():
        sizes = {e[at]["size"] for e in each.values() for at in ats} - {0}
        if len(sizes) > 1:
            differ += [f"{n}+{off:#x}: elements of {' and '.join(map(hex, sorted(sizes)))} bytes" for n, off in ats]
            continue
        leads, refs = [{} for _e in each], {}
        for of_build, (b, e) in zip(leads, each.items()):
            for at in ats:
                of_build.update({int(x, 16): c for x, c in e[at]["leads"].items()})
                for x, fn in e[at]["references"].items():
                    refs.setdefault(int(x, 16), {})[b] = fn
        said = {x: c for x, c in leads[0].items() if all(o.get(x) == c for o in leads)}
        found = List(t, sizes.pop() if sizes else 0, said, {x: by for x, by in sorted(refs.items()) if len(by) == len(each)}, {}, {})
        out.update({at: found._replace(shown={b: e[at].get("in_place", e[at]["type"]) for b, e in each.items()}, read={b: e[at]["read"] for b, e in each.items()},
                                       here=frozenset(b for b, e in each.items() if "in_place" in e[at])) for at in ats})
    return out, sorted(differ)


def differ(docs: Dict[str, List[Dict]]) -> List[str]:
    """What the builds say otherwise of one place: a list on one only, elements of another length, a reference elsewhere in one, or a pointer
    that leads to an object of another class. What one build alone shows of an element is no disagreement (its compiler wrote a function
    out in place)."""
    _all, out = agreed(docs)
    each = [{r["at"]: r for r in rows} for rows in docs.values()]
    for at in set.intersection(*map(set, each)) if each else ():
        here = [e[at] for e in each]
        out += [f"{at}: a reference at {x} of an element on one build only" for x in sorted(set().union(*(r["references"] for r in here)))
                if any(x not in r["references"] for r in here)]
        out += [f"{at}: a pointer at {x} of an element leads to {' and '.join(sorted(cs))}" for x in sorted(set().union(*(r["leads"] for r in here)))
                if len(cs := {r["leads"][x] for r in here if x in r["leads"]}) > 1]
    return sorted(out)
