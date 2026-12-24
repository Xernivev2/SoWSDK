# SPDX-License-Identifier: MIT
"""The classes' members that lead to an object of the engine's (roadmap 3.20): the material override `CCharacter` keeps is a
`engine::CMaterialOverrideHandle*`, through which a mod calls its functions.

A member leads to one where every new object the class's own code is seen to store there is of that one kind (enginedoc.members_of): one a
function of the engine's interfaces makes at each call (engine.py), left in a smart pointer or returned, or a part of the engine itself. Both
builds have to show it of the same member.

- DECLARED: the member has the object's type (sow/engine/), and no view is made of what it leads to: the class there is that.
- COUNTED: the calls through the member's table are calls of that object's functions, and say what they take (enginedoc.read).

A member keeps the name of its offset where nothing else names it: its type says what it leads to, not what for."""

from __future__ import annotations

import re
from typing import Dict, Iterable, List, Mapping, Tuple

from .facts import Member

At = Tuple[str, int]                            # (a class, an offset)


def held(docs: Dict[str, Dict]) -> Dict[At, str]:
    """{a class's member: the engine's object it leads to} of every build's engine.json, where all say the same."""
    first, *rest = [d.get("members", {}) for d in docs.values()] or [{}]
    out = {}
    for at, to in first.items():
        if all(d.get(at) == to for d in rest):
            cls, _plus, off = at.partition("+")
            out[cls, int(off, 16)] = to
    return out


def behind(objects: Dict[str, Dict], leads: Mapping[At, str]) -> Dict[str, str]:
    """{an object behind pointers: the engine's object it is} of pointed.together's, where every pointer to it leads to that one."""
    out = {}
    for name, o in objects.items():
        to = {leads.get(at) for at in o["pointers"]}
        if len(to) == 1 and None not in to and o["is"] is None:
            out[name] = to.pop()
    return out


def declare(members: Dict[str, List[Member]], leads: Mapping[At, str], names: Mapping[str, str]) -> Tuple[List[str], List[str]]:
    """Give each such member the type of the engine's object (names: emit_engine.names_of), and say why. (A line of each; those no pointer is
    declared for, a list's or an array's place, say)."""
    out, refused = [], []
    for (cls, off), to in sorted(leads.items()):
        m = next((m for m in members.get(cls, []) if m.offset == off and m.type == "ptr"), None)
        if m is None or to not in names:
            refused.append(f"{cls} +0x{off:X}: leads to the engine's {to}, and is declared as no pointer to it")
            continue
        m.type, m.cpp_type, m.points_to = f"engine:{names[to]}", f"engine::{names[to]}*", None
        made = "makes at each call" if "." in to else "has"
        m.evidence = f"{m.evidence.rstrip('.')}. It leads to a{'n' if names[to][0] in 'AEIO' else ''} {names[to]}, which the engine {made} (sow/engine/): the class's code stores one there."
        out.append(f"{cls}.{m.name} +0x{off:X}: engine::{names[to]}*")
    return out, refused


def structs(members: Iterable[Member]) -> List[str]:
    """The declarations a header needs of the engine's objects its members lead to."""
    names = sorted({n for m in members for n in re.findall(r"\bengine::(\w+)", m.cpp_type)})
    return ["namespace engine {"] + [f"class {n};" for n in names] + ["}  // namespace engine", ""] if names else []


def report(declared: List[str]) -> List[str]:
    """derived.md's section."""
    if not declared:
        return []
    return ["", f"## The engine's objects the classes hold ({len(declared)} members)", "",
            "Each member leads to an object of `include/sow/engine/`: every new object the class's own code stores there is one the engine makes, on every "
            "build (roadmap 3.20, sdkgen/engineptrs.py).", ""] + [f"- {x}" for x in declared]
