# SPDX-License-Identifier: MIT
"""The C++ base of each class, where the binary proves one other than its ClassDef parent
(roadmap 3.9), and the view of the classes the headers are written from.

A constructor builds its C++ bases first, each storing its table into `[this]` before the next,
and a destructor stores them again on the way out (abstract.py reads these chains): a table a
class's chains store is its own or a C++ base's, though the compiler may drop a store the next
one overwrites at once, so a missing store proves nothing.

THE CLASSDEF PARENT is the engine's own record, and the engine's class checks (the Lua casts)
walk it. It is the C++ base too, unless the chains disprove it: they store the table of a class
that is neither the ClassDef parent nor one of its C++ bases. Then the C++ base is the most
derived of the classes whose tables the chains store: the only one of them that has all the
others among its C++ bases, and it must be no larger than the class, in bytes and in slots.
Otherwise the ClassDef parent stays and the class is listed as refused.

A TABLE NO CLASS OWNS that a class's chains store is the table of a C++ base no ClassDef record
names. When nothing shows that base above the class's C++ base, it may lie between the two, and
the functions the class's table holds against its base's may then be that unlisted base's: the
class's overrides are not decided. It is shown above when the chains of one of the class's C++
ancestors store the table too, or when every class with a table at or below the class's C++ base
stores it.

Measured 2026-12-16 (Steam; GOG the same): 8 classes have a C++ base other than their ClassDef
parent. SkyCamera (ClassDef parent BaseClass) builds a GameBase; WorldModelDetail (a ClassDef
root) a BaseClass; WorldUIMapPointOfInterest, WorldUIMapZoneInfoNode and WorldUIRegionPoint
(ClassDef parent GameBase) a WorldMapNavMarker, and WorldUIFort a WorldUIInteractable;
CinematicFireStream (ClassDef parent CinematicObject) a CClientCinematicMovementBase.
WorldModelDetailNoSave's chains store BaseClass's table, which its ClassDef parent, WorldModelDetail,
is now built on. CinematicMaterialController's chains store the 0x140-byte table no class owns, and
neither its C++ ancestors' chains nor CinematicEditorBase's other descendants store it.
"""

from __future__ import annotations

from typing import Dict, FrozenSet, List, Optional, Set


def _has_table(c: Dict) -> bool:
    return (c.get("vtable") or {}).get("status") in ("resolved", "recovered")


def owners(classes: Dict[str, Dict]) -> Dict[int, str]:
    """table address -> its class, for every table read (a class's own, or a recovered one)."""
    return {int(c["vtable"]["rva"], 16): n for n, c in classes.items() if _has_table(c) and c["vtable"].get("rva")}


def find_bases(classes: Dict[str, Dict], chains: Dict[str, FrozenSet[int]]) -> Dict:
    """{"bases": class -> {"name": its C++ base, "tables": the stored tables that are not its
    ClassDef line's}, for each class whose C++ base is not its ClassDef parent; "refused": class
    -> why, where the chains disprove the ClassDef parent but name no base}. `chains`: each class
    with a table -> the tables its constructor's and destructor's chains store."""
    owner = owners(classes)
    memo: Dict[str, Optional[str]] = {}
    out: Dict[str, Dict] = {}
    refused: Dict[str, str] = {}

    def line(n: Optional[str]) -> List[str]:
        """n and its C++ ancestors, nearest first."""
        seen: List[str] = []
        while n is not None and n not in seen:
            seen.append(n)
            n = base(n)
        return seen

    def base(n: str) -> Optional[str]:
        if n in memo:
            return memo[n]
        p = classes[n]["parent"]
        memo[n] = p                                     # provisional: a cycle keeps the ClassDef parent
        stored = {owner[t] for t in chains.get(n, ()) if t in owner} - {n}
        expected = set(line(p))
        if stored <= expected:
            return p                                    # nothing disproves the ClassDef parent
        best = [b for b in sorted(stored) if stored - {b} <= set(line(b)[1:])]
        if len(best) != 1:
            refused[n] = f"the tables its chains store name no one most derived class ({', '.join(sorted(stored))})"
            return p
        b = best[0]
        mine, theirs = classes[n]["vtable"].get("slot_count") or 0, classes[b]["vtable"].get("slot_count") or 0
        if classes[b]["size"] > classes[n]["size"] or theirs > mine:
            refused[n] = f"{b}, whose table its chains store, is larger than it"
            return p
        memo[n] = b
        out[n] = {"name": b, "tables": sorted(f"{t:#x}" for t in chains[n]
                                              if t in owner and owner[t] in stored - expected)}
        return b

    for n in classes:
        base(n)
    return {"bases": out, "refused": refused}


def view(classes: Dict[str, Dict]) -> Dict[str, Dict]:
    """The classes as C++ lays them out, from classes whose `cpp_base` (find_bases) is recorded:
    each one's `parent` its C++ base and `children` recomputed, the ClassDef ones kept as
    `classdef_parent` and `classdef_children`, in an order that puts every class after its parent
    (the input's order, where it already does). The entries are new dicts; what they hold
    besides is shared with the input."""
    parent = {n: (c["cpp_base"]["name"] if c.get("cpp_base") else c["parent"]) for n, c in classes.items()}
    order: List[str] = []
    placed: Set[str] = set()
    todo = list(classes)
    while todo:
        rest = []
        for n in todo:
            if parent[n] is None or parent[n] in placed:
                order.append(n)
                placed.add(n)
            else:
                rest.append(n)
        if len(rest) == len(todo):
            raise ValueError(f"C++ bases form a cycle: {', '.join(rest)}")
        todo = rest
    out: Dict[str, Dict] = {}
    for n in order:
        c = classes[n]
        kids = [k for k in c.get("children", []) if parent[k] == n]
        kids += sorted(k for k in classes if parent[k] == n and k not in kids)
        out[n] = {**c, "parent": parent[n], "classdef_parent": c["parent"], "children": kids,
                  "classdef_children": c.get("children", [])}
    return out


def unlisted(tree: Dict[str, Dict], chains: Dict[str, FrozenSet[int]]) -> Dict[str, List[str]]:
    """class -> the tables no class owns that its chains store and that nothing shows above its C++
    base (`tree`: view(), with every table read, recovered ones included)."""
    owner = owners(tree)
    out: Dict[str, List[str]] = {}
    for n, stored in chains.items():
        b = tree[n]["parent"]
        ancestors, p = [], b
        while p is not None:
            ancestors.append(p)
            p = tree[p]["parent"]
        below: List[str] = []
        if b is not None:
            todo = [b]
            while todo:
                x = todo.pop()
                if _has_table(tree[x]):
                    below.append(x)
                todo.extend(tree[x]["children"])
        left = []
        for t in sorted(stored):
            if t in owner:
                continue
            if any(t in chains.get(a, ()) for a in ancestors):
                continue                                # stored by an ancestor's own chains: above it
            if below and all(t in chains.get(x, ()) for x in below):
                continue                                # every class at or below the base stores it
            left.append(f"{t:#x}")
        if left and b is not None:
            out[n] = left
    return out
