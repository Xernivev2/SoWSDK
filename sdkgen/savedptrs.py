# SPDX-License-Identifier: MIT
"""The engine's classes and the objects the game saves (roadmap 3.16, step 5): `CombatProp`'s pointer to an inventory is a
`saved::Inventory*`, through which a mod reads what the save code names.

savedwork.py says which pointers of the classes lead to a saved object (`held`: what one points to is handed, alone, to a function that
works on objects of one kind) and which places of the classes hold a captain's key (`keys`). Two things follow:

- DECLARED: such a pointer has the object's type, and no view is made of what it points to: the struct of sow/saved.hpp is that. A key's two
  places are the faction's record and the captain's number in the faction's pool.
- POOLED: what the classes' code does through the pointer is done with an object of that kind. pointed.py files it under the object behind
  the pointer; it joins what savedwork.py files under the saved object, build by build, before the fields are decided (fields.py).

A pointer keeps the name of its offset where nothing else names it: its type says what it leads to, not what for.
CONTROLS (tests): each place that is used both through such a pointer and by the saved objects' own code is of one width and one kind by either
alone; with the pointer of another object it is not so. Quest's accessors name two places of a `SimEvent`, both as the save code does."""

from __future__ import annotations

import re
from typing import Dict, Iterable, List, Set, Tuple

from .facts import Member, parse_type
from .pointed import key

At = Tuple[str, int]                            # (a class, an offset)


def _said(by: Dict[str, str]) -> str:
    """`Steam 0x12, GOG 0x34`."""
    return ", ".join(f"{'GOG' if b.startswith('gog') else b.split('-')[0].capitalize()} {at}" for b, at in sorted(by.items(), reverse=True))


def held(together: Dict) -> Dict[At, Dict]:
    """{a class's pointer: {"to": the saved object it leads to, "by": {build: the function that shows it}}} of savedwork.agreed's."""
    out = {}
    for r in together["held"]:
        cls, _plus, at = r["at"].partition("+")
        out[cls, int(at, 16)] = {"to": r["to"], "by": r["by"]}
    return out


def behind(objects: Dict[str, Dict], leads: Dict[At, Dict]) -> Dict[str, str]:
    """{an object behind pointers: the saved object it is} of pointed.together's, where every pointer to it leads to that one."""
    out = {}
    for name, o in objects.items():
        to = {leads[at]["to"] if at in leads else None for at in o["pointers"]}
        if len(to) == 1 and None not in to and o["is"] is None:
            out[name] = to.pop()
    return out


def pooled(docs: Dict[str, Dict], pointers: Dict[str, Dict], same: Dict[str, str]) -> Dict[str, Dict]:
    """savedwork's documents, each saved object's places with what is done through the classes' pointers to it. `pointers`: each build's
    pointers.json; `same`: behind's. What lies before the object is a block's header, and is left out."""
    out = {}
    for build, doc in docs.items():
        places: Dict[str, Dict[int, Dict]] = {n: {int(r["offset"], 16): r for r in rows} for n, rows in doc["classes"].items()}
        for name, to in sorted(same.items()):
            mine = places.setdefault(to, {})
            for r in pointers[build]["classes"].get(name, []):
                at = int(r["offset"], 16)
                if at < 0:
                    continue
                have = mine.get(at, {"offset": r["offset"], "uses": []})
                known = {(u[0], u[1]) for u in have["uses"]}
                mine[at] = {**have, "uses": have["uses"] + [u for u in r["uses"] if (u[0], u[1]) not in known]}
        out[build] = {**doc, "classes": {n: [rows[at] for at in sorted(rows)] for n, rows in places.items()}}
    return out


def declare(members: Dict[str, List[Member]], leads: Dict[At, Dict]) -> List[str]:
    """Give each such pointer the saved object's type, and say why. Returns a line of each; a pointer that no member declares, or
    declares as something else, is a fault."""
    out = []
    for (cls, off), r in sorted(leads.items()):
        m = next((m for m in members.get(cls, []) if m.offset == off and m.type == "ptr"), None)
        if m is None:
            raise ValueError(f"{key((cls, off))} leads to a saved {r['to']}, and no pointer is declared there")
        m.type, m.cpp_type, m.points_to = f"saved:{r['to']}", f"saved::{r['to']}*", None
        why = m.evidence.rstrip(".").replace("the fields of its view", "its fields")
        m.evidence = f"{why}. It leads to a {r['to']}, which the game saves (sow/saved.hpp): it is handed to a function of those, {_said(r['by'])}."
        out.append(f"{cls}.{m.name} +0x{off:X}: saved::{r['to']}*")
    return out


def give_keys(members: Dict[str, List[Member]], keys: Iterable[Dict], lookup: Dict, record: str) -> List[str]:
    """Type the two places of each key a class holds, and declare one that is not declared. `record`: the struct of a faction's record.
    Returns a line of each."""
    out = []
    for k in sorted((k for k in keys if k["is"] == "class"), key=lambda k: (k["in"], int(k["at"], 16))):
        cls, at = k["in"], int(k["at"], 16)
        for part, typ, other, letter, what in (("record", f"record:{record}", "number", "p", "a captain's faction"),
                                               ("number", "uint32", "record", "n", "a captain's number in its faction's pool")):
            off = at + lookup[part]
            cpp, _n, size, align, _to = parse_type(typ, ())
            why = f"{what}: with +0x{at + lookup[other]:X} the key the game finds the captain by, {_said(k['by'])}"
            have = members.setdefault(cls, [])
            m = next((m for m in have if m.offset < off + size and off < m.end), None)
            if m is None:
                have.append(Member(cls=cls, offset=off, name=f"m_{letter}Unk{off:04X}", type=typ, cpp_type=cpp, count=None, size=size, align=align,
                                   status="MEASURED", evidence=why, derived=True, source="fields"))
                have.sort(key=lambda m: m.offset)
            elif (m.offset, m.size) != (off, size) or part == "record" and m.type not in ("ptr", "record:Record", typ):
                raise ValueError(f"{cls}.{m.name} +0x{m.offset:X}: {what} lies at +0x{off:X}")
            else:
                m.type, m.cpp_type = typ, cpp
                m.evidence = f"{why}; {m.evidence}" if m.source == "fields" else f"{m.evidence.rstrip()} {why[0].upper()}{why[1:]}."
        out.append(f"{cls} +0x{at:X}")
    return out


def structs(members: Iterable[Member]) -> List[str]:
    """The declarations a header needs of the saved objects its members lead to."""
    names = sorted({n for m in members for n in re.findall(r"\bsaved::(\w+)", m.cpp_type)})
    return ["namespace saved {"] + [f"struct {n};" for n in names] + ["}  // namespace saved", ""] if names else []


def report(declared: List[str], keyed: List[str], pooled_from: Dict[str, str]) -> List[str]:
    """derived.md's section."""
    if not declared and not keyed:
        return []
    into: Set[str] = set(pooled_from.values())
    return ["", f"## The objects the game saves, from the classes ({len(declared)} pointers, {len(keyed)} keys)", "",
            "Each pointer leads to an object of `include/sow/saved.hpp`: a function that works on objects of that kind alone is handed what it "
            "points to, on every build (roadmap 3.16, sdkgen/savedptrs.py). What the classes do through it joins what the saved objects' own code "
            f"does with {', '.join(sorted(into)) or 'none'}.", ""] + [f"- {x}" for x in declared] + [f"- {x}: a captain's key" for x in keyed]
