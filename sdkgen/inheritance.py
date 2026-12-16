# SPDX-License-Identifier: MIT
"""What each class's table holds against its ancestors': overrides, and the floors of abstract
classes without a table (roadmap 1.5 and 3.3), from data/<build>/ alone.

A class with a table (its own, or an abstract class's table recovered by abstract.py) holds its
entries. An abstract class without one holds, at a slot, the function every one of its nearest
descendants with a table holds there, when there are at least two of them and they agree (one
descendant alone cannot tell its own functions from its parent's). Otherwise an abstract class
keeps its parent's function when one of those descendants still holds that function: had it
overridden the slot, the descendant would hold the override. Otherwise what it holds is not
known.

A class overrides a slot declared above it when what it holds differs from what its parent holds,
both known. Where either is not known the slot is undecided: no constructor or destructor stores
a table for the abstract class between, and no table below tells its function from its children's.
A class whose chains store a table of a C++ base no ClassDef record names, which may lie between
it and its parent (hierarchy.unlisted), has none of its overrides decided: they may be that base's.
The parent is the C++ base (hierarchy.view). Slot 0, the
destructor, is the destructor rule's (destructor.py).

The functions two classes share may also be two identical overrides the linker folded into one
(/OPT:ICF): either way every class below holds that function, so it is declared once, on the
highest class that holds it.

FLOORS. An abstract class without a table has at least as many slots as the last slot its nearest
descendants with a table share beyond its nearest ancestor's table, plus one: a class's slots are
contiguous, so a shared slot is one of its own or an ancestor's.
"""

from __future__ import annotations

import collections
from typing import Dict, List, Optional

from .abstract import has_table, nearest


def nearest_table(classes: Dict[str, Dict], name: str) -> Optional[str]:
    """The nearest ancestor of `name` whose table is read (its own or a recovered one)."""
    return nearest(classes, name)


def _entries(c: Dict) -> Optional[List[int]]:
    return [int(s, 16) for s in c["vtable"]["slots"]] if has_table(c) else None


def frontier(classes: Dict[str, Dict], name: str) -> List[str]:
    """The nearest descendants of `name` with a table (only classes without one between)."""
    out, todo = [], list(classes[name]["children"])
    while todo:
        c = todo.pop()
        if has_table(classes[c]):
            out.append(c)
        else:
            todo.extend(classes[c]["children"])
    return sorted(out)


def direct(classes: Dict[str, Dict]) -> Dict[str, List[int]]:
    """class -> the slots its table holds a different function in from its nearest ancestor's table
    (the measured differences, before any inference: what the builds are compared by)."""
    out: Dict[str, List[int]] = {}
    for n, c in classes.items():
        mine = _entries(c)
        a = nearest(classes, n) if mine is not None else None
        if a is None:
            continue
        theirs = _entries(classes[a])
        out[n] = [i for i in range(min(len(theirs), len(mine))) if mine[i] != theirs[i]]
    return out


def _shared(classes: Dict[str, Dict]) -> Dict[str, Dict[int, int]]:
    """abstract class without a table -> {slot: the function all its nearest tables share there}."""
    out: Dict[str, Dict[int, int]] = {}
    for n, c in classes.items():
        if has_table(c):
            continue
        tabs = [_entries(classes[f]) for f in frontier(classes, n)]
        if len(tabs) < 2:
            continue
        span = min(len(t) for t in tabs)
        out[n] = {i: tabs[0][i] for i in range(1, span) if len({t[i] for t in tabs}) == 1}
    return out


def floors(classes: Dict[str, Dict]) -> Dict[str, int]:
    """abstract class without a table -> 1 + the last slot its nearest tables share beyond its
    nearest ancestor's table (only where one is shared)."""
    out: Dict[str, int] = {}
    for n, shared in _shared(classes).items():
        a = nearest(classes, n)
        start = len(classes[a]["vtable"]["slots"]) if a is not None else 0
        beyond = [i for i in shared if i >= start]
        if beyond:
            out[n] = max(beyond) + 1
    return out


def analyse(classes: Dict[str, Dict], plan: Dict[str, range]) -> Dict[str, Dict[str, List[int]]]:
    """{"overrides": class -> slots, "undecided": class -> slots}, for every slot declared above
    each class (`plan`: the slots each class declares first), slot 0 aside."""
    shared = _shared(classes)
    upto: Dict[str, int] = {}
    for n, c in classes.items():                        # classes come in topological order
        above = upto[c["parent"]] if c["parent"] else 0
        upto[n] = max(above, plan[n].stop if len(plan.get(n, range(0))) else 0)
    memo: Dict = {}

    def value(n: str, i: int) -> Optional[int]:
        """What n's line holds at slot i, or None."""
        mine = _entries(classes[n])
        if mine is not None:
            return mine[i] if i < len(mine) else None
        if (n, i) in memo:
            return memo[(n, i)]
        memo[(n, i)] = None                             # recursion guard
        if i in shared.get(n, {}):
            v: Optional[int] = shared[n][i]
        else:
            p = classes[n]["parent"]
            up = value(p, i) if p is not None and i < upto[p] else None
            kept = up is not None and any(i < len(_entries(classes[f])) and _entries(classes[f])[i] == up
                                          for f in frontier(classes, n))
            v = up if kept else None
        memo[(n, i)] = v
        return v

    over: Dict[str, List[int]] = collections.defaultdict(list)
    undecided: Dict[str, List[int]] = collections.defaultdict(list)
    for n, c in classes.items():
        p = c["parent"]
        if p is None:
            continue
        for i in range(1, upto[p]):
            mine = value(n, i)
            if mine is None:
                continue                                # an abstract class's: told at its tables below
            above = value(p, i)
            if above is None:
                undecided[n].append(i)
            elif mine != above:
                over[n].append(i)
    # a C++ base no ClassDef record names may lie between a class and its base (hierarchy.unlisted):
    # what the class's table holds against its base's may be that base's functions
    for n, c in classes.items():
        if c.get("unlisted_bases") and n in over:
            undecided[n] = sorted(set(undecided.get(n, [])) | set(over.pop(n)))
    return {"overrides": dict(over), "undecided": dict(undecided)}
