# SPDX-License-Identifier: MIT
"""The objects classes hold in place, read through their own tables (roadmap 3.14).

A function that runs on an object of class C and stores a table at the object's +o (objwalk's `images`) builds or
unbuilds an object of that table's class T there: a member, or C's own second base. T's functions, those its table
holds, run on such an object, so what they do at their `this + d` is done to C's +o + d: they show fields of C that no
function of C's own touches, and settle kinds C's own leave open.

- THE CLASS is the one the function runs on, not the one whose part holds the offset: CPlayerObj stores a table of its own
  at +0x120, where CCharacter's second base lies, and what that table's functions reach lies past CCharacter's end.
- A table at +0 is the object's own (classdefs, vtables.py), no object in place.
- Of an object in place no class is known, so nothing is taken from under a guard on it but one that says what it is
  not (objwalk's rule for every object whose class is not known).
- T's functions store tables too (a member's member): those lie in C's object as well.
- ONE OBJECT A PLACE. A constructor stores its own table alone (the compiler drops the stores of its bases'), and the
  destructor its bases' on the way down, so several tables at one place are one class's and its bases': of the places
  several are stored at, each is stored at every one the one below it is, and code ties them (one_line). Where two are not
  so nested or tied (a variant's storage), none is read. A place of one table alone says nothing of its bases: an array's
  elements are built through their constructor, and MSVC may write out the loop that destroys them. PREMISE: two tables tied so are a class's and its base's, not two of one base's.
CONTROL: every place found so lies inside the class's exact size, which no part of the walk knows.
"""

from __future__ import annotations

import itertools
from typing import Callable, Dict, Iterable, List, Set, Tuple

from .objwalk import SAYS, Reach

ANY = 1 << 31                     # an object's size where none is known

At = Tuple[str, int]              # (a class, an offset in its object)


def unknown(cls, guards: Iterable[Tuple]):
    """What guards leave of an object whose class is not known: itself where all say only what it is not."""
    return cls if all(g[0] == SAYS and not g[4] for g in guards) else None


class Inner:
    """The tables stored in objects and what their functions do (slots(address): the functions of the table there,
    none where no table begins)."""

    def __init__(self, walks, slots: Callable[[int], List[int]]):
        self.reach, self.slots = Reach(walks, unknown), slots
        self.tables: Set[At] = set()                    # every place held() found a table stored at
        self._read: Dict[int, Dict] = {}

    def read(self, table: int) -> Dict:
        """{"places", "handed", "given", "images", "asked", "born"} of an object of the table's class, by path, as its functions show them."""
        if table not in self._read:
            out = self._read[table] = {"places": {}, "handed": {}, "given": {}, "images": {}, "asked": {}, "born": {}}
            for f in sorted(set(self.slots(table))):
                got = self.reach.read(f, table, lambda _c: ANY)
                for (_c, p), uses in got.places.items():
                    have = out["places"].setdefault(p, {})
                    for use, where in uses.items():
                        have[use] = min(where, have.get(use, where))
                for name in ("handed", "given", "images", "asked", "born"):
                    for (_c, p), those in getattr(got, name).items():
                        out[name].setdefault(p, set()).update(those)
        return self._read[table]

    def held(self, images: Dict[Tuple[str, Tuple], Set[int]]) -> Dict[At, Set[int]]:
        """{(class, offset): the tables stored there}, those an object in place stores in itself with it."""
        out: Dict[At, Set[int]] = {}
        work = sorted((c, p[0], t) for (c, p), ts in images.items() if len(p) == 1 and p[0] > 0 for t in ts)
        while work:
            c, o, t = work.pop()
            if t in out.get((c, o), ()) or not self.slots(t):
                continue
            out.setdefault((c, o), set()).add(t)
            work.extend((c, o + p[0], t2) for p, ts in self.read(t)["images"].items() if len(p) == 1 and p[0] > 0 for t2 in ts)
        self.tables = set(out)
        at: Dict[int, Set[At]] = {}
        for k, ts in out.items():
            for t in ts if len(ts) > 1 else ():
                at.setdefault(t, set()).add(k)
        return {k: ts for k, ts in out.items()
                if self.one_line(ts) and all(at[a] <= at[b] or at[b] <= at[a] for a, b in itertools.combinations(ts, 2))}

    def over(self, table: int) -> Set[int]:
        """The tables its functions store where it lies: at the object's start, or, of the table of a second base, where
        the function its entry hands the whole object to does (`sub rcx, 8; jmp f`)."""
        out = set(self.read(table)["images"].get((0,), ()))
        for f in set(self.slots(table)):
            for t, given, _guards, _told in self.reach.walks.walk(f).calls:
                if given[0] is not None and given[0][:2] == (0, ()) and given[0][2] < 0:
                    out |= self.reach.read(t, table, lambda _c: ANY).images.get((table, (-given[0][2],)), set())
        return out

    def one_line(self, tables: Iterable[int]) -> bool:
        """Whether code ties the tables together, each to another: one's functions store the other in their object
        (a destructor its base's), or both hold one function at one index (inherited)."""
        def tied(a: int, b: int) -> bool:
            return any(x == y for x, y in zip(self.slots(a), self.slots(b))) or b in self.over(a) or a in self.over(b)
        left = sorted(tables)
        found = [left.pop()]
        for t in found:
            found += [u for u in left if tied(t, u)]
            left = [u for u in left if u not in found]
        return not left


def tables_of(census) -> Callable[[int], List[int]]:
    """slots(address) over a census (census.py): a class's table, or one only ever stored at an offset."""
    return lambda t: census.tables[t]["slots"] if t in census.tables else census.slots(t)
