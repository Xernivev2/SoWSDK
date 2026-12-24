# SPDX-License-Identifier: MIT
"""The engine's interfaces (roadmap 3.19): the one object that leads to the renderer, the sound, the resources and the rest, what it
is made of, and who calls which of their functions.

The game reaches its engine through one global, whose object has a virtual function for each part of the engine that returns it
(`mov rcx, [rip + g]; mov rax, [rcx]; call [rax + 8k]`, then a call through the table of what that returned). None of these
classes is in the ClassDef list, but each object is made once, by the constructor of the one that holds it.

- THE ROOT is what the global holds: every store into it is one new object's (objwalk.Walk.news), or 0.
- A PART is what a constructor stores in its own object where that is one new object (births.py), its length what is asked for and
  its table the last one its constructor stores; so on down.
- THE GLOBALS that a constructor copies its parts into lead to them (`mov rax, [this + 0x28]; mov [rip + g], rax`), some to the
  second base of one (`add rax, 8`): every store into such a global is that object's, or 0.
- A CALL of a virtual function that returns a part, on every path that returns any, has that part as its result; so has a call of a
  function that returns what a global leads to. So a caller is followed from the global to the function it calls in the end (`Walks`).
- AN OBJECT A FUNCTION MAKES: a virtual function that returns a new object, or leaves one where a parameter points (a smart pointer), at each call makes
  one of one class, and is followed at each call of it: into the smart pointers the caller moves it to (objwalk.ObjWalks.moves), and back from a function
  that hands on what it was so given. Its length, constructor and tables are found as a part's are.
- NAMES come from the exe's own texts. "... passed to IEngineAnimation.CreateTracker" names the interface and the function that says it;
  "BeginRenderTarget() -- ...", "... passed to SetControllerPort" and "CPhysicsMgr.RegisterThread called twice ..." the function; "Could not
  initialize IEngineInput!", said where a call of one's function answers 0, the interface. A function is one slot's: it is in the table, or is
  called by nothing but the function that is. A name that the functions of two slots say, or one that others call too, is no slot's.
  "CMaterialOverrideHandle::AddRef() is being called ..." names the class of the table too, but only its own function's: one it calls is another class's.
PREMISE: nothing stores another object in a place a constructor filled with a new one.
"""

from __future__ import annotations

import collections
import re
from types import MappingProxyType
from typing import Callable, Collection, Dict, Iterable, List, Mapping, NamedTuple, Optional, Set, Tuple

from capstone import CS_AC_WRITE
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from . import births
from .globalobj import READ_MODIFY_WRITE
from .inner import unknown
from .objwalk import NONE, PARAMS, Maker, ObjWalks, Reach, Walk, num, of_object
from .vtables import mnemonic

DEEP = 4                            # calls a constructor's own work is followed through
At = Tuple[int, int]                # (an object's number, an offset in it)
Entry = Tuple[int, int, int]        # (an object's number, the offset of a table in it, a slot)
Call = Tuple[int, int, int, int, bool]      # (function, slot, address, size, whether a tail jump), as slotcalls.read takes it
WORDS = rb"(?:[A-Z][a-z0-9]+){2,}"                  # a function's name as the exe's texts write them
SAYS = re.compile(rb"(?<=\0)(?:[\x20-\x7e]*?\bI[A-Z]\w+\.[A-Z]\w+\b[\x20-\x7e]*|C[A-Z]\w+(?:\.|::)[A-Z]\w+\b[\x20-\x7e]*|" + WORDS + rb"(?:\(\)|: )[\x20-\x7e]+|[\x20-\x7e]* passed to " + WORDS + rb")(?=\0)")
WHOSE = (re.compile(r"\b(I[A-Z]\w+)\.([A-Z]\w+)\b"), re.compile(r"^()C[A-Z]\w+\.([A-Z]\w+)\b"), re.compile(r"()\bpassed to (\w+)$"), re.compile(r"^()(\w+)\(\)"))
SPEAKS = re.compile(r"^([A-Z][a-z0-9]+)\w*(?=: )")     # a function, or a class: ResourceHandle
OWN = re.compile(r"^(C[A-Z]\w+)::([A-Z]\w+)\b")       # a function's own class and name
FAILED = re.compile(rb"(?<=\0)[\x20-\x7e]*\bCould not initialize I[A-Z]\w+!(?=\0)")


class Part(NamedTuple):
    """One object: `holder`: the object that holds it and where, None for a root; `size`; `by`: its constructor; `made`: (the function
    that makes it, the address where it asks for the memory); `tables`: {offset: the table its constructor leaves there}; `given`: the slot whose
    function makes one at each call, None for one that is made once."""
    holder: Optional[At]
    size: int
    by: int
    made: Tuple[int, int]
    tables: Dict[int, int]
    given: Optional[Entry] = None


def last_tables(walk: Callable[[int], Walk], fn: int, slots, root: int = 0) -> Dict[int, int]:
    """{offset: the table a constructor leaves there}: a class's own comes after its bases', whose constructors it calls first. walk(function):
    its objwalk.Walk; slots(address): the functions of the table there, none where none is."""
    out: Dict[int, int] = {}
    w = walk(fn)
    for (t, given, _guards, _told), _at in sorted(w.calls.items(), key=lambda x: x[1]):
        v = given[0]
        if v is not None and v[0] == root and not v[1] and v[3] == 8 and t != fn:
            for off, table in last_tables(walk, t, slots).items() if len(out) < 64 else ():
                out[v[2] + off] = table
    own: Dict[int, Set[int]] = {}
    for (r, place, _guards), tables in w.images.items():
        if r == root and len(place) == 1:
            own.setdefault(place[0], set()).update(t for t in tables if slots(t))
    out.update({off: min(tables) for off, tables in own.items() if len(tables) == 1})
    return out


def tree(walks: ObjWalks, slots, made: Tuple[int, int]) -> List[Part]:
    """The object made at `made` and all its constructor builds into it, and so on, each after the one that holds it. An object of a kind
    met before (one constructor's) is listed, and not what it is made of."""
    reach = Reach(walks, unknown, DEEP)
    out: List[Part] = []
    todo: List[Tuple[Optional[At], Tuple[int, int]]] = [(None, made)]
    kinds: Set[int] = set()
    while todo:
        holder, where = todo.pop(0)
        size, by = births.what(walks.walk, *where)
        if size is None or by is None:
            continue
        k = len(out)
        out.append(Part(holder, size, by, where, last_tables(walks.walk, by, slots)))
        if by in kinds:
            continue
        kinds.add(by)
        got = reach.read(by, "new", lambda _c, n=size: n)
        for (_c, p), one in sorted(births.made({q: s for q, s in got.born.items() if len(q[1]) == 1}, walks.walk).items()):
            if one is not None and one.size is not None and one.by is not None:
                todo.append(((k, p[0]), one.where[0]))
    return out


class KnownWalk(Walk):
    """A walk that meets known objects: known: {its root here: the object's number}; anew: the roots of those a call made; puts: {a global: {a store
    into it: what it stores}}."""
    __slots__ = ("known", "anew", "puts")

    def __init__(self):
        super().__init__()
        self.known: Dict[int, int] = {}
        self.anew: Set[int] = set()
        self.puts: Dict[int, Dict[int, Optional[Tuple]]] = {}


class Walks(ObjWalks):
    """The walks of functions that reach known objects: a load of a global that holds one, of a member of one that holds another, a call of a
    function that returns one, virtual or not, lead to it, and it is followed from there as an object the function made. globals_:
    {address: the object, and where in it}; members: {(number, offset): number}; answers: {a slot: what it returns}; direct: {a function: what it returns};
    made: {a slot whose function makes an object: that function}; kinds: {such a function: the object's number}, each one of `makers` too."""

    def __init__(self, *args, globals_: Mapping[int, At] = MappingProxyType({}), members: Mapping[At, int] = MappingProxyType({}),
                 answers: Mapping[Entry, At] = MappingProxyType({}), direct: Mapping[int, At] = MappingProxyType({}),
                 made: Mapping[Entry, int] = MappingProxyType({}), kinds: Mapping[int, int] = MappingProxyType({}), **more):
        super().__init__(*args, **more)
        self.globals_, self.members, self.answers, self.direct, self.made, self.kinds = globals_, members, answers, direct, made, kinds
        self._rec: Optional[KnownWalk] = None

    def record(self) -> KnownWalk:
        self._rec = KnownWalk()
        return self._rec

    def _walk(self, fn: int) -> Walk:
        outer = self._rec                               # a walk of a function called runs within its caller's
        try:
            return super()._walk(fn)
        finally:
            self._rec = outer

    def _object(self, to: At, at: int) -> Tuple:
        """The known object's value: one root for each object, made by the instruction that met it first."""
        rec = self._rec
        root = next((r for r, k in rec.known.items() if k == to[0]), None)
        if root is None:
            root = len(PARAMS) + len(rec.news)
            rec.news.append((None, at, None))
            rec.known[root] = to[0]
        return root, (), to[1], 8, NONE

    def makes(self, fn: int):
        """A function that hands out a known object makes none, but where it had it made."""
        got, w = super().makes(fn), self.walk(fn)
        return None if got is not None and got.at in {w.news[r - len(PARAMS)][1] for r in w.known.keys() - w.anew} else got

    def kind(self, fn: int) -> Optional[int]:
        """The number of the object fn hands its caller, where it has another function make it."""
        got, w = self.makes(fn), self.walk(fn)
        return next((w.known[r] for r in w.anew if w.news[r - len(PARAMS)][1] == got.at), None) if got is not None else None

    def number(self, fn: int, at: int) -> Optional[int]:
        """The number of the known object that fn has made, or met first, at `at`."""
        w = self.walk(fn)
        return next((k for r, k in w.known.items() if w.news[r - len(PARAMS)][1] == at), None)

    def _slot(self, insn, ops, vals, rec) -> Optional[Entry]:
        """The slot of a known object's table a call goes through."""
        slot = called(self, insn, ops[0], vals)
        return (rec.known[slot[0]],) + slot[1:] if slot is not None and slot[0] in rec.known else None

    def _left(self, insn, ops, t, vals, guards, rec):
        left = super()._left(insn, ops, t if t is not None else self.made.get(self._slot(insn, ops, vals, rec)), vals, guards, rec)
        for r, (_size, _at, by) in enumerate(rec.news, len(PARAMS)):
            if by is not None and by[0] in self.kinds and r not in rec.known:
                rec.known[r] = self.kinds[by[0]]
                rec.anew.add(r)
        return left

    def _value(self, insn, m, ops, vals):
        src = ops[1] if len(ops) == 2 else None
        if m == "mov" and src is not None and src.type == X86_OP_MEM and src.size == 8 and src.mem.base and not src.mem.index:
            at, to = insn.address - self.base, None
            if src.mem.base == X86_REG_RIP:
                to = self.globals_.get(at + insn.size + src.mem.disp)
            else:
                v = vals.get(self._reg(insn, src.mem.base))
                if of_object(v) and v[0] in self._rec.known and not v[1]:
                    k = self.members.get((self._rec.known[v[0]], v[2] + src.mem.disp))
                    to = None if k is None else (k, 0)
            if to is not None:
                return self._object(to, at)
        return super()._value(insn, m, ops, vals)

    def _answer(self, insn, ops, t, vals, rec):
        at = insn.address - self.base
        if t is not None:
            to = self.direct.get(t)
        else:
            to = self.answers.get(self._slot(insn, ops, vals, rec))
        return self._object(to, at) if to is not None else super()._answer(insn, ops, t, vals, rec)

    def _uses(self, insn, m, ops, at, after, vals, guards, rec):
        if len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].mem.base == X86_REG_RIP and ops[0].size == 8 and ops[0].access & CS_AC_WRITE:
            zero = m in ("mov", "and") and ops[1].type == X86_OP_IMM and not ops[1].imm
            v = num(0) if zero else vals.get(self._reg(insn, ops[1].reg)) if m == "mov" and ops[1].type == X86_OP_REG else None
            rec.puts.setdefault(at + insn.size + ops[0].mem.disp, {})[at] = v
        super()._uses(insn, m, ops, at, after, vals, guards, rec)


def called(walks: ObjWalks, insn, op, vals: Dict) -> Optional[Entry]:
    """(the object's root, where in it its table lies, the slot) of a call through the table of an object in rcx, or of a base in it."""
    if op.type == X86_OP_MEM:
        v = vals.get(walks._reg(insn, op.mem.base)) if op.mem.base and not op.mem.index else None
        path = v[1] + (v[2] + op.mem.disp,) if of_object(v) and v[3] == 8 else ()
    else:
        v = vals.get(walks._reg(insn, op.reg)) if op.type == X86_OP_REG else None
        path = v[1] if of_object(v) and not v[2] and v[3] == 8 else ()
    this = vals.get("rcx")
    if len(path) != 2 or this is None or this[:4] != (v[0], (), path[0], 8) or path[1] < 0 or path[1] % 8:
        return None
    return v[0], path[0], path[1] // 8


def reached(w: KnownWalk, v: Optional[Tuple], members: Mapping[At, int], this: Optional[At]) -> Optional[At]:
    """The known object a value of a function's walk is the address of, and where in it, one made by a call aside; `this`: what the function runs on, where
    that is known."""
    on = None if not of_object(v) or v[3] != 8 or v[0] in w.anew else this if not v[0] else (w.known[v[0]], 0) if v[0] in w.known else None
    if on is None or not v[1]:
        return None if on is None else (on[0], on[1] + v[2])
    to = members.get((on[0], on[1] + v[1][0])) if len(v[1]) == 1 else None
    return None if to is None else (to, v[2])


def returned(w: KnownWalk, members: Mapping[At, int], this: Optional[At] = None) -> Optional[At]:
    """The known object a function returns, on every path that returns any: one a member of its own holds, one a global does, or another base of
    its own. What it runs on itself is no news to its caller."""
    found = {None if v is not None and v[:3] == (0, (), 0) else reached(w, v, members, this)
             for v, _guards in w.returns if v is None or v[:3] != num(0)[:3]}
    return found.pop() if len(found) == 1 else None


class Known(NamedTuple):
    """The known objects, and what leads to them, as Walks takes it; `walks`: the walks that know them all."""
    parts: List[Part]
    globals_: Dict[int, At]
    members: Dict[At, int]
    answers: Dict[Entry, At]
    direct: Dict[int, At]
    walks: Walks
    makers: Mapping[int, Maker] = MappingProxyType({})      # the functions that have such an object made, a slot's own among them


def stores(go, walks: Walks, g: int) -> Optional[List[Tuple[int, Optional[Tuple]]]]:
    """[(a function, a value it stores in the global)], those that are not 0; a store the walk does not reach stores None. None where not every
    store is seen (its address is taken, or a reference is not decoded)."""
    refs, unconfirmed = go.references(g)
    out = []
    for at, insn in refs.items():
        m = mnemonic(insn)
        if m == "lea":
            return None
        if m in READ_MODIFY_WRITE or any(o.type == X86_OP_MEM and o.mem.base == X86_REG_RIP and o.access & CS_AC_WRITE for o in insn.operands):
            f = go.holder(at)
            v = walks.walk(f).puts.get(g, {}).get(at) if f is not None else None
            if v is None or v[:3] != num(0)[:3]:
                out.append((f, v))
    return None if unconfirmed else out


def root_of(go, walks: Walks, g: int) -> Optional[Tuple[int, int]]:
    """(the function that makes it, the address there) of the one new object a global holds: every store into it is that one's address, or 0."""
    found = set()
    for f, v in stores(go, walks, g) or ():
        if not of_object(v) or v[0] < len(PARAMS) or v[1:4] != ((), 0, 8):
            return None
        found.add((f, walks.walk(f).news[v[0] - len(PARAMS)][1]))
    return found.pop() if len(found) == 1 else None


def globals_of(go, walks: Walks, parts: List[Part], members: Mapping[At, int], known: Mapping[int, At], also: Iterable[int] = ()) -> Dict[int, At]:
    """The other globals that lead to known objects: those their constructors, and the functions `also`, store one in, where every store into one
    is that object's address, or 0."""
    many = collections.Counter(p.by for p in parts)
    this = {p.by: (k, 0) for k, p in enumerate(parts) if many[p.by] == 1}

    def of(f: int, v: Optional[Tuple]) -> Optional[At]:
        return reached(walks.walk(f), v, members, this.get(f)) if v is not None else None
    out: Dict[int, At] = {}
    for g in sorted({g for f in {*this, *also} for g, vs in walks.walk(f).puts.items() if any(of(f, v) for v in vs.values())} - set(known)):
        found = {of(f, v) for f, v in stores(go, walks, g) or ()}
        if len(found) == 1 and None not in found:
            out[g] = found.pop()
    return out


def _entries(parts: List[Part], slots) -> Dict[Entry, int]:
    """{a slot of an object's table: its function}."""
    return {(k, off, i): f for k, p in enumerate(parts) for off, t in p.tables.items() for i, f in enumerate(slots(t))}


def known_of(go, fresh: Callable[..., Walks], slots, roots: Iterable[int], users: Callable[[Iterable[int]], Iterable[int]],
             callers: Callable[[int], Iterable[int]]) -> Known:
    """The objects of the `roots` (globals), and all that leads to them, round by round until nothing more does. fresh(globals_=, ...): the
    walks that know those; users(globals): the functions that load one of them; callers(function): those that call it."""
    parts: List[Part] = []
    members: Dict[At, int] = {}
    leads: Dict[int, At] = {}
    walks = fresh()
    for g in roots:
        made, n = root_of(go, walks, g), len(parts)
        for p in tree(walks, slots, made) if made is not None else ():
            if p.holder is not None:
                p = p._replace(holder=(p.holder[0] + n, p.holder[1]))
                members[p.holder] = len(parts)
            parts.append(p)
        if len(parts) > n:
            leads[g] = (n, 0)
    entries = _entries(parts, slots)
    answers: Dict[Entry, At] = {}
    direct: Dict[int, At] = {}
    kinds: Dict[int, int] = {}                          # a function that makes an object: the object's number
    makers: Dict[int, Maker] = {}
    while True:
        made = {e: f for e, f in entries.items() if f in kinds}
        walks = fresh(globals_=leads, members=members, answers=answers, direct=direct, made=made, kinds=kinds, makers=makers)
        at_hand = set(users(leads)) | {c for f in (*direct, *kinds) for c in callers(f)}
        more = globals_of(go, walks, parts, members, leads, at_hand)
        told = {e: to for e, f in entries.items() if e not in answers and (to := returned(walks.walk(f), members, e[:2])) is not None}
        plain = {f: to for f in sorted(at_hand - set(entries.values()) - set(direct)) if (to := returned(walks.walk(f), members)) is not None}
        leads, answers, direct = {**leads, **more}, {**answers, **told}, {**direct, **plain}
        if more or told or plain:
            continue
        new = {f: k for f in sorted((at_hand | set(entries.values())) - set(kinds)) if (k := walks.kind(f)) is not None}
        for e, f in sorted(entries.items()) if not new else ():
            one = walks.makes(f) if f not in kinds and f not in new else None
            size, by = births.what(walks.walk, f, one.at) if one is not None else (None, None)
            if size is None or by is None or not last_tables(walks.walk, by, slots):
                continue                                # no object with functions of its own
            new[f] = next((k for k, p in enumerate(parts) if p.by == by), len(parts))
            for p in tree(walks, slots, (f, one.at)) if new[f] == len(parts) else ():
                n = new[f]
                p = p._replace(holder=(p.holder[0] + n, p.holder[1])) if p.holder is not None else p._replace(given=e)
                if p.holder is not None:
                    members[p.holder] = len(parts)
                parts.append(p)
        if not new:
            return Known(parts, leads, members, answers, direct, walks, makers)
        makers.update({f: walks.makes(f) for f in new})
        kinds.update(new)
        entries = _entries(parts, slots)


def calls_of(walks: Walks, functions: Iterable[int], members: Mapping[At, int] = MappingProxyType({}),
             held: Mapping[int, Iterable[At]] = MappingProxyType({})) -> Dict[At, Set[Call]]:
    """{(an object's number, a table's offset): the calls through that table} in the functions that reach the known objects, and in the tables'
    own (`held`: {a function: the tables that hold it}), which run on them: on themselves, and on the parts their members lead to."""
    out: Dict[At, Set[Call]] = {}
    for f in {*functions, *held}:
        w = walks.walk(f)
        for (root, path, _guards), those in w.through.items():
            on = [(w.known[root], path[0])] if root in w.known and len(path) == 1 else []
            for n, off in held.get(f, ()) if root == 0 else ():
                part = members.get((n, off + path[0])) if len(path) == 2 else None
                on += [(n, off + path[0])] if len(path) == 1 else [(part, path[1])] if part is not None else []
            for at in on:
                out.setdefault(at, set()).update((f,) + c for c in those)
    return out


def name_in(text: str, verbs: Collection[str] = ()) -> Optional[Tuple[Optional[str], str]]:
    """(the interface or None, the function) a text names. What only speaks (`BeginRenderTarget: ...`) is a function where its first word is one
    of the `verbs`, those other texts' functions begin with."""
    for pattern in WHOSE:
        m = pattern.search(text)
        if m is not None:
            return m[1] or None, m[2]
    m = SPEAKS.search(text)
    return (None, m[0]) if m is not None and m[1] in verbs else None


def names_of(d, known: Known, entries: Mapping[Entry, int], callers: Callable[[int], Iterable[int]]) -> Tuple[Dict[At, str], Dict[Entry, str], Dict[str, List[Entry]]]:
    """({a table's place: its interface's name}, {a slot: its function's name}, {a name: the slots without one whose functions say it}).
    A name is a slot's where no other slot's function says it, of the same class or interface or of none: two classes may each have a `Release`.
    d: a diagnostics.Diagnostics."""
    of: Dict[int, List[Entry]] = {}
    for e, f in entries.items():
        of.setdefault(f, []).append(e)
    said: Dict[str, Dict[str, Set[Entry]]] = {}         # a name: {whose the text says it is, or "": the slots}
    shared: Set[str] = set()                            # what a function says that not one slot's function alone calls
    texts: Dict[Entry, Set[str]] = {}
    on: Dict[str, Set[At]] = {}
    texts_ = d.holders(SAYS)
    verbs = {re.match(r"[A-Z][a-z0-9]*", n[1])[0] for n in map(name_in, texts_) if n is not None}
    for text, sites in texts_.items():
        mine = OWN.match(text)
        for e in [e for _at, f in sites if mine is not None for e in of.get(f, ())]:
            said.setdefault(mine[2], {}).setdefault(mine[1], set()).add(e)
            texts.setdefault(e, set()).add(mine[2])
            on.setdefault(mine[1], set()).add(e[:2])
        named = name_in(text, verbs) if mine is None else None
        for _at, f in sites if named is not None else ():
            above = {f} if f is None or f in of else set(callers(f))
            for e in [e for a in above for e in of.get(a, ())]:
                said.setdefault(named[1], {}).setdefault(named[0] or "", set()).add(e)
                texts.setdefault(e, set()).add(named[1])
                if len(above) > 1:
                    shared.add(named[1])
                elif named[0]:
                    on.setdefault(named[0], set()).add(e[:2])
    for text, sites in d.holders(FAILED).items():
        name = re.search(r"\bI[A-Z]\w+(?=!)", text)[0]
        for at, f in sites:
            asked = _asked_before(d, known, f, at) if f is not None else None
            if asked is not None:
                on.setdefault(name, set()).add(asked)
    slots: Dict[Entry, str] = {}
    for n, by in said.items():
        for whose, es in by.items():
            e, *others = es | (by.get("", set()) if whose else set().union(*by.values()))
            if not others and n not in shared and len(texts[e]) == 1:
                slots[e] = n
    alone = collections.Counter(at for ats in on.values() for at in ats)
    named = {next(iter(ats)): n for n, ats in on.items() if len(ats) == 1 and alone[next(iter(ats))] == 1}
    left = {n: sorted(e for e in set().union(*by.values()) if slots.get(e) != n) for n, by in sorted(said.items())}
    return named, slots, {n: es for n, es in left.items() if es}


def _asked_before(d, known: Known, f: int, site: int) -> Optional[At]:
    """The table of the known object whose function's answer decides that `site` is reached: the last call before the branch that goes there."""
    w, blocks = known.walks.walk(f), d.flow(f) or {}
    decides = next((blk for blk, to in d.gates(f, site) or () if any(i.address - d.base == site for i in blocks.get(to, ()))), ())
    last = next((i.address - d.base for i in reversed(decides) if mnemonic(i) == "call"), None)
    return next(((w.known[root], path[0]) for (root, path, _g), calls in w.through.items()
                 if root in w.known and len(path) == 1 and any(at == last for _slot, at, _size, _tail in calls)), None)
