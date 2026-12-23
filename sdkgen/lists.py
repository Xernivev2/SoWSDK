# SPDX-License-Identifier: MIT
"""The lists the engine's objects grow, in the headers (roadmap 3.18, step 3): `DynArray<T> m_aUnk0120` in place of the four fields one was
read as. growing.py finds them, and which are of one type.

What T is, is said of a type, by all that is known of any list of it:
- what its elements hold: the fields the code uses of the first (fields.decide, both builds together), the references among them
  (references.py), and the lists;
- one field as wide as the element is that field's type: a pointer (to an object of a class where functions of that class are handed it), a
  number, a `Reference<T>`, a list;
- several are a struct as long as the element: nested where one list holds such, else shared, in sow/views/, named after the first, a class's
  before one's behind a pointer (`CPlayerObjUnk2FC0Unk0498Entry`);
- a pointer to a record is a `db::Record*`: the engine has one type for all of them, so what is said of a type says no more. Of which type
  a list's records are its own elements say, handed to getters of that type's settings on every build (recordtypes.py);
- an element of 1, 2, 4 or 8 bytes nothing is known of is a number of its size, any other `Bytes<N>`; one whose size is not known, `void`.
"""

from __future__ import annotations

import re
from types import MappingProxyType
from typing import Dict, List, NamedTuple, Optional, Set, Tuple

from . import pointed, recordtypes, references
from .facts import Member
from .growing import SIZE, List as Grown

Place = Tuple[str, int]                 # (a class, or an object behind pointers, and an offset in it)


class Element(NamedTuple):
    name: str                           # its struct's, should it need one
    nested: bool                        # whether that is declared in the one class that has such a list
    size: int
    object: Optional[str]               # what the lists' pointers lead to, by pointers.json
    members: List[Member]
    views: Dict[int, Dict]
    moved: Dict[int, str]


def _scope(t: Place) -> str:
    """What an element of the type's lists is called until a list of the type has a name."""
    return f"[{t[0]}+{t[1]:#x}]"


def pointers_in(lists: Dict[Place, Grown], objects: Dict[str, Dict]) -> Set[Place]:
    """The places, in the objects behind lists' pointers, of the elements that are a pointer each."""
    of = {at: name for name, o in objects.items() for at in o["pointers"]}
    return {(of[at], 0) for at, found in lists.items() if found.size == 8 and at in of}


def elements(lists: Dict[Place, Grown], objects: Dict[str, Dict]) -> Dict[Place, Element]:
    """{a type of list: what its elements hold}; `objects`: pointed.together's."""
    of = {at: name for name, o in objects.items() for at in o["pointers"]}
    places: Dict[Place, List[Place]] = {}
    for at, found in sorted(lists.items(), key=lambda kv: ("+" in kv[0][0], kv[0])):        # those in classes first: they have the names
        places.setdefault(found.type, []).append(at)
    out = {}
    for t, ats in places.items():
        (cls, off), found = ats[0], lists[ats[0]]
        name, obj = f"Unk{off:04X}Entry", next((of[a] for a in ats if a in of), None)
        nested = len(ats) == 1
        first = re.sub(r"\+0x(\w+)", lambda x: f"Unk{int(x[1], 16):04X}", cls)            # a class, or what a pointer of one leads to
        scope = f"{first}::{name}" if nested else f"{first}{name}"
        o = objects[obj] if obj is not None else {"fields": {}, "moved": {}}
        members = pointed._view_fields(scope, (), {x: r for x, r in o["fields"].items() if 0 <= x and x + r["width"] <= found.size})
        for m in members:
            if m.type == "ptr" and (c := found.leads.get(m.offset)) is not None:
                m.type, m.cpp_type, m.points_to = f"ptr:{c}", f"{c}*", c
                m.evidence += f"; functions of a {c}'s own are handed it"
        out[t] = Element(name if nested else scope, nested, found.size, obj, members, {}, {x: s for x, s in o["moved"].items() if 0 <= x < found.size})
    return out


def beside(views: Dict[str, Dict[int, Dict]], shared: List[Dict]) -> List[Tuple[str, Dict]]:
    """[(what a view is called, the view)] of what the pointers lead to, each once."""
    return [(v["name"], v) for v in shared] + [(f"{cls}::{v['name']}", v) for cls, mine in sorted(views.items()) for _off, v in sorted(mine.items())
                                               if not v.get("shared")]


def with_references(members: Dict[str, List[Member]], views: Dict[str, Dict[int, Dict]], shared: List[Dict], refs: Dict[Place, Dict],
                    lists: Dict[Place, Grown], made: Dict[Place, Element], leads: Dict[Tuple, str] = MappingProxyType({})) -> Tuple[List[str], List[str]]:
    """references.declare's for the classes, the views of what their pointers lead to and the lists' elements at once: a reference in one leads where
    those of its type in the others do. `refs`: by class, or by object behind pointers, and offset. Its lines, but for the elements' references."""
    scopes = {_scope(t): (e.members, e.views) for t, e in made.items()}
    here = {at: by for at, by in refs.items() if "+" not in at[0]}
    here.update({(_scope(t), x): by for t in made for x, by in lists[t].references.items()})
    for name, v in beside(views, shared):
        mine = {(name, off): by for (of, off), by in refs.items() if of == v.get("object") and off >= (v.get("from") or 0)}
        if mine:
            scopes[name] = v["fields"], v.setdefault("views", {})
            here.update(mine)
    for s, (have, theirs) in scopes.items():
        members[s], views[s] = have, theirs
    told, refused = references.declare(members, views, shared, here, leads)
    for s in scopes:
        del members[s], views[s]
    return [x for x in told if x[0] != "["], refused


def _shown(found: Grown) -> str:
    """What shows that a list is one, on each build."""
    told = []
    for how, builds in (("what adds to one or frees it is handed this", set(found.shown) - found.here), ("code frees it where it lies", found.here)):
        if builds:
            told.append(", ".join([how, *(f"{'GOG' if b.startswith('gog') else b.split('-')[0].capitalize()} {found.shown[b]}" for b in sorted(builds, reverse=True))]))
    return "; ".join(told)


class Lists:
    """Declares every list, each type's element once."""

    def __init__(self, shared: List[Dict], lists: Dict[Place, Grown], made: Dict[Place, Element], types: Optional[recordtypes.Types]):
        self.shared, self.lists, self.made, self.types = shared, lists, made, types
        self.by: Dict[str, Dict[int, Grown]] = {}
        for (name, off), found in lists.items():
            self.by.setdefault(name, {})[off] = found
        self.known: Dict[Place, Tuple[str, Optional[str], Optional[Dict]]] = {}
        self.first: Dict[str, str] = {}                 # {an element's _scope: `Class::m_aUnk0120[i]`, of the first list of its type}
        self.told: List[str] = []
        self.refused: List[str] = []

    def element(self, t: Place) -> Tuple[str, Optional[str], Optional[Dict]]:
        """(what a list of the type holds, the class that points to, the view to put beside the list)."""
        if t not in self.known:
            e = self.made[t]
            self.known[t] = "void", None, None          # an element that holds a list of such elements
            self.put(e.name, e.members, e.views, e.object, end=e.size)
            self.known[t] = self._element(e)
        return self.known[t]

    def _element(self, e: Element) -> Tuple[str, Optional[str], Optional[Dict]]:
        one = e.members[0] if len(e.members) == 1 else None
        if one is not None and one.size == e.size and not one.count:
            return one.cpp_type, one.points_to, e.views.get(0)
        if not e.members:
            return "void" if not e.size else f"uint{8 * e.size}" if e.size in (1, 2, 4, 8) else f"Bytes<0x{e.size:X}>", None, None
        v = {"name": e.name, "member": "", "entry": e.size, "object": e.object, "fields": e.members, "views": e.views, "touched": {}, "moved": e.moved}
        if e.nested:
            return e.name, None, v
        self.shared.append({**v, "pointers": []})
        return e.name, None, {"name": e.name, "member": "", "shared": True, "fields": [], "touched": {}, "alias": None}

    def put(self, scope: str, have: List[Member], views: Dict[int, Dict], name: Optional[str], since: int = 0, end: Optional[int] = None) -> None:
        """Put one member in place of those each list of `name` (a class, or an object behind pointers) was read as, in `have`, the members of
        what `scope` declares, and beside it what it holds, in `views`; those before `since` its base declares, none lies past its `end`."""
        for off, found in sorted(self.by.get(name, {}).items()):
            if off < since:
                continue
            if end is not None and off + SIZE > end:
                self.refused.append(f"{scope}+0x{off:X}, a list: the element ends at +0x{end:X}")
                continue
            within = [m for m in have if m.offset < off + SIZE and off < m.end]
            bad = [m for m in within if m.offset < off or m.end > off + SIZE or not m.published or references._named(m)]
            if bad:
                self.refused.append(f"{scope}+0x{off:X}, a list: {', '.join(m.name for m in bad)} lies there")
                continue
            holds, points_to, view = self.element(found.type)
            for k in [k for k in views if off <= k < off + SIZE]:
                del views[k]
            if view is not None:
                views[off] = view
            why = "" if found.size else "; nothing shows how long an element is"
            if holds == f"db::{recordtypes.ANY}*" and found.read and all(found.read.values()):
                r = recordtypes.shown_by({b: (read, {}) for b, read in found.read.items()}, self.types)
                holds, why = f"db::{r['struct']}*", f"; of an element, {recordtypes.said(r)}"
            m = Member(cls=scope, offset=off, name=f"m_aUnk{off:04X}", type="list", cpp_type=f"DynArray<{holds}>", count=None, size=SIZE, align=8,
                       status="MEASURED", evidence=f"a list that grows: {_shown(found)}{why}",
                       derived=True, points_to=points_to, source="fields")
            have[:] = sorted([x for x in have if x not in within] + [m], key=lambda x: x.offset)
            self.told.append(f"{scope}.{m.name} +0x{off:X}: {m.cpp_type}")
            one = self.made[found.type].members
            self.first.setdefault(_scope(found.type), f"{scope}::{m.name}[i]" + ("" if len(one) == 1 and one[0].cpp_type == holds else "."))
            for v in self.shared:
                if view is not None and view.get("shared") and v["name"] == view["name"] and "entry" in v:
                    v["pointers"].append(f"{scope}::{m.name}")


def declare(members: Dict[str, List[Member]], views: Dict[str, Dict[int, Dict]], shared: List[Dict], lists: Dict[Place, Grown],
            made: Dict[Place, Element], types: Optional[recordtypes.Types] = None) -> Tuple[List[str], List[str]]:
    """Declare every list, in the classes and in the views of what their pointers lead to. ([a line of each], [those refused])."""
    all_ = Lists(shared, lists, made, types)
    for scope, v in beside(views, shared):
        all_.put(scope, v["fields"], v.setdefault("views", {}), v.get("object"), v.get("from") or 0)
    for cls in sorted(n for n in all_.by if n in members):
        all_.put(cls, members[cls], views.setdefault(cls, {}), cls)
    for v in shared:
        split = [p.partition("]::") for p in v["pointers"]]
        v["pointers"] = sorted(a if not sep else (at := all_.first[a + "]"]) + (name if at.endswith(".") else "") for a, sep, name in split)
    return sorted(all_.told), all_.refused


def report(declared: List[str]) -> List[str]:
    """derived.md's section."""
    if not declared:
        return []
    known = [x for x in declared if not re.search(r"DynArray<(void|void\*|uint\d+|Bytes<\w+>)>$", x)]
    return ["", f"## Lists that grow ({len(declared)})", "",
            "Each is handed to functions that, run on a made-up list, add an element to it or free it, or is freed by code where it lies, on every build "
            "(roadmap 3.18, sdkgen/growing.py). "
            f"Of {len(known)} what they hold is known.", ""] + [f"- {x}" for x in declared]
