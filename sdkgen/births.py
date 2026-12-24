# SPDX-License-Identifier: MIT
"""What builds the objects the classes' pointers lead to (roadmap 3.18).

A function that asks `operator new` for memory, builds an object there and stores its address in a member says what the member
leads to: how long the object is, to the byte, and through its constructor and the functions of its table all it holds, what
nothing else ever touches too.

- A NEW OBJECT is what `operator new` returns (objwalk.Walk.news), followed as a parameter is: through the constructor, which hands
  back the `this` it was given, through a function of its own that makes one and returns it, or leaves its address where a parameter
  points (`make(&p)`), and into a setter that stores it.
- A MEMBER LEADS TO IT where its address is stored there whole. Where several functions store new objects in one member, all
  of one length and one constructor say what it leads to; others (a base's pointer to objects of several classes) say nothing.
- ONE TYPE: members whose objects one constructor builds, to the end of each (its last 8 bytes: more is asked for than the last field
  takes), with the same tables at their start. A constructor is one class's, and one that leaves nothing over is no part's or base's.
- WHAT IS DONE TO IT, by the function that makes it, by all it is handed to and by the functions of the tables it stores at its
  start (where those are one class's and its bases': inner.py), is done to what the member leads to, at the same offsets.
CONTROL: the length asked for, which no other rule reads, holds every field any code uses through these members, and is what the constructors
fill: each one reaches the last 8 bytes.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Callable, Dict, FrozenSet, Iterable, List, Mapping, NamedTuple, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM

from .inner import ANY, Inner, unknown
from .objwalk import PARAMS, Maker, ObjWalks, Reach, Walk
from .vtables import mnemonic

KINDS = ("handed", "given", "images", "asked")
NONE: Mapping[int, Tuple[Optional[int], int]] = MappingProxyType({})


class Made(NamedTuple):
    """What a member leads to: `size` bytes, or None; `by`: the first function handed its address as `this`, its constructor where it has
    one of its own, or None; `where`: {(the function that makes it, the address where it asks for the memory)}."""
    size: Optional[int]
    by: Optional[int]
    where: Tuple[Tuple[int, int], ...]


def allocators(filled: Iterable[Dict], pe, block) -> FrozenSet[int]:
    """`operator new`: the one function that gives the memory of every object the classes' constructors fill a member with (fills.py), and the one
    it is a jump to."""
    those = {int(r["allocator"], 16) for r in filled}
    if len(those) != 1:
        return frozenset()
    first = (block(min(those)) or [None])[0]
    if first is not None and mnemonic(first) == "jmp" and first.operands[0].type == X86_OP_IMM:
        those.add(first.operands[0].imm - pe.image_base)
    return frozenset(those)


def makers(news: Iterable[int], callers: Callable[[int], Iterable[int]], walks: Callable[[Mapping], ObjWalks]) -> Dict[int, Maker]:
    """{a function that makes an object and returns it, or leaves its address where a parameter points}: those that call `operator new`,
    those that call one of these, and so on. callers(function): the functions with a call of it."""
    found: Dict[int, Maker] = {}
    new = set(news)
    while new:
        walk = walks(MappingProxyType(dict(found)))
        new = {f: one for f in sorted({c for t in new for c in callers(t)} - set(found) - set(news)) if (one := walk.makes(f)) is not None}
        found.update(new)
    return found


def what(walk: Callable[[int], Walk], fn: int, at: int) -> Tuple[Optional[int], Optional[int]]:
    """(the length, the constructor) of the object fn makes at `at`: the function that makes it for fn says them where one does."""
    k, (size, _at, by) = _news(walk, fn, at)
    if by is not None:
        size, built = what(walk, *by)
        if built is not None:
            return size, built
    return size, min(((a, f) for f, a in walk(fn).built.get(len(PARAMS) + k, ())), default=(0, None))[1]


def _news(walk: Callable[[int], Walk], fn: int, at: int) -> Tuple[int, Tuple]:
    return next((k, n) for k, n in enumerate(walk(fn).news) if n[1] == at)


def made(born: Dict[Tuple[str, Tuple], Set[Tuple[int, int]]], walk: Callable[[int], Walk]) -> Dict[Tuple[str, Tuple], Optional[Made]]:
    """{(class, path): what is stored there}, None where the new objects stored there are of several kinds."""
    out = {}
    for place, those in born.items():
        kinds = {what(walk, f, at) for f, at in those}
        out[place] = Made(*kinds.pop(), tuple(sorted(those))) if len(kinds) == 1 else None
    return out


def one_kind(those: Iterable[Optional[Made]]) -> Optional[Made]:
    """What several members of one type lead to, each to one of these: None where they do not lead to one kind."""
    rows = list(those)
    return rows[0] if rows and None not in rows and len({r[:2] for r in rows}) == 1 else None


class Births:
    """What is done to new objects (inner: the tables' functions, inner.py)."""

    def __init__(self, inner: Inner):
        self.inner, self.reach = inner, Reach(inner.reach.walks, unknown)

    def _whole(self, fn: int, at: int) -> List[Tuple[int, int]]:
        """(a function, the object's root there) for fn, and for what makes it for fn."""
        k, (_size, _at, by) = _news(self.reach.walks.walk, fn, at)
        return [(fn, len(PARAMS) + k)] + (self._whole(*by) if by is not None else [])

    def whole(self, one: Made) -> bool:
        """Its constructor writes or hands on a place in the last 8 bytes of the object: it is the object's own."""
        if one.size is None or one.by is None or not self.reach.walks.itself(one.by):
            return False
        got = self.reach.read(one.by, "new", lambda _c: one.size)
        return one.size - 8 < max((p[0] + min(w or 1 for _u, w in uses) for (_c, p), uses in got.places.items() if len(p) == 1), default=0)

    def read(self, one: Made) -> Dict[str, Dict]:
        """{"places", "handed", "given", "images", "asked"} of the object, by path; "past": the offsets used past its end."""
        out: Dict[str, Dict] = {"places": {}, "past": {}, **{n: {} for n in KINDS}}
        size = one.size or ANY

        def put(got: Dict[str, Dict], of: Callable):
            for key, uses in got["places"].items():
                p = of(key)
                if p[0] + min(w or 1 for _u, w in uses) > size:
                    out["past"].setdefault(p[0], uses)
                    continue
                have = out["places"].setdefault(p, {})
                for use, where in uses.items():
                    have[use] = min(where, have.get(use, where))
            for n in KINDS:
                for key, those in got[n].items():
                    if of(key)[0] < size:
                        out[n].setdefault(of(key), set()).update(those)
        for f, root in sorted({x for f, at in one.where for x in self._whole(f, at)}):
            got = self.reach.read(f, "new", lambda _c: size, (None,) * root + (((), 0, 8),))
            put({"places": got.places, **{n: getattr(got, n) for n in KINDS}}, lambda key: key[1])
            for (_f, _c), offs in got.past.items():
                for o in offs:
                    out["past"].setdefault(o, {})
        tables = {t for t in out["images"].get((0,), ()) if self.inner.slots(t)}
        if tables and self.inner.one_line(tables):
            for t in sorted(tables):
                put(self.inner.read(t), lambda key: key)
        return out


def read(inner: Inner, born: Dict[Tuple[str, Tuple], Set[Tuple[int, int]]], into: Dict[str, Dict], add: Callable[[str, Tuple, Dict], None],
         owner: Callable[[str, int], str]) -> Tuple[Dict[Tuple[str, int], Optional[Made]], Dict[Tuple[str, int], List[int]], List[Set[Tuple[str, int]]]]:
    """({(class, offset): what a member of the class's own part leads to}, where new objects are stored there (`born`: objwalk.Reached's), None where
    of several kinds; {such a member: the offsets its object is used at past its end}; [the members of one type]);
    what is done to that object is given to the member: its places through add(class, path, uses), the rest to `into`, by name."""
    births, out, beyond, same = Births(inner), {}, {}, {}
    for (cls, p), one in sorted(made(born, inner.reach.walks.walk).items(), key=lambda x: x[0]):
        if len(p) > 1:
            continue                                    # what lies there would be a step further than the walk keeps
        out[owner(cls, p[0]), p[0]] = one
        if one is None:
            continue
        what_ = births.read(one)
        if what_["past"]:
            beyond[owner(cls, p[0]), p[0]] = sorted(what_["past"])
        if births.whole(one):
            same.setdefault((one.by, one.size, frozenset(what_["images"].get((0,), ()))), set()).add((owner(cls, p[0]), p[0]))
        for q, uses in what_["places"].items():
            if len(q) == 1:
                add(cls, p + q, uses)
        for n in KINDS:
            for q, those in what_[n].items():
                if len(q) == 1:
                    into[n].setdefault((cls, p + q), set()).update(those)
    return out, beyond, [those for _kind, those in sorted(same.items(), key=lambda x: min(x[1])) if len(those) > 1]
