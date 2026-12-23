# SPDX-License-Identifier: MIT
"""The references the engine's classes hold, and what their pointers lead to (roadmap 3.18, steps 1 and 4): `CombatProp`'s to a quest trigger is a
`Reference<QuestTrigger>`.

A reference is how the game refers to an object that may go: 0x28 bytes, a table, a place in the list the object keeps of the references to
it, its own address, and the object's (+0x20), which the game clears when the object goes. savedwork.py proves the layout in the objects the
game saves, by the code that stores a reference's own address in it, and which tables lie there. This module finds the others:

- A PLACE of a class that an object in place lies at (inner.py: the tables its functions store there) and one of whose tables lies in a proven
  reference is a reference. Every kind has the tables of what it derives from beside its own, so the common one is among them wherever the code that
  destroys one is seen; where only its constructor is, its own table says it by its type's function (`with_kin`).
- ITS TYPE is a function. What it refers to is a template's parameter, and MSVC makes the template's functions once for each: the second
  entry of every table of a kind but the common one, which has a destructor alone, is its type's own (it returns 0, and the linker folds no
  functions: 79 of them lie at 79 addresses). References with one function lead to objects of one class, whatever tables they have.
  Where the tables of a place have two such functions, its type is not known.
- WHAT IT LEADS TO is what any reference of its type is shown to lead to: a class (pointed.py, over all their pointers together), an object
  the game saves (savedptrs.py), or a view of what is done with it.

- BEHIND A POINTER of a class one is found the same way (`deeper`): by the tables stored at a place of the object, whatever class's code stores them. It is
  told in the object, or in the class's part where the object is of a class (`behind`); one in an element of a list is the list's (growing.py). What code
  does with the object of one is said of its type, so a reference in a class is shown what it leads to by those of its type anywhere, and they by it.

In the headers a reference is one member in place of the five that were read there: a table, two links, two pointers. Where its pointer has a
name (`m_pCombat`) that stays a pointer, and what is before it is one member, a `ReferenceLink`.
CONTROLS: no reference lies across two classes' parts, and nothing else that is read of its place contradicts it; the 96 whose own pointers show a
class (22 types, to 12 classes, before those of one type are put together) show one a type, where each of 1,000 other deals of the types has 5 to 17
that show two (measured 2026-12-22); those of a type the saved objects' own references have lead where those do; the builds agree on every place and
which are of one type. Of the 288 behind pointers (2026-12-23) no two lie over each other and none is contradicted; the 6 types that both the classes' own and
these, or those in lists' elements, show a class of are shown one line of classes by both."""

from __future__ import annotations

import collections
import re
from types import MappingProxyType
from typing import Callable, Dict, FrozenSet, Iterable, List, Optional, Set, Tuple

from .facts import Member

At = Tuple[str, int]                            # (a class, an offset)
LINK, ITSELF, TARGET, SIZE = 8, 0x18, 0x20, 0x28        # where a reference has its place in the object's list, its own address and the object's, and its size


def _place(text: str) -> At:
    cls, _plus, off = text.rpartition("+")
    return cls, int(off, 16)


# -- one build ---------------------------------------------------------------------------------------------------------
def typed(tables: Iterable[int], slots: Callable[[int], List[int]]) -> Optional[int]:
    """The function of the type of the reference these tables are stored in, None where they say none or two."""
    fns = {fs[1] for t in tables if len(fs := slots(t)) > 1}
    return fns.pop() if len(fns) == 1 else None


def tables_in(rows: Iterable[Dict]) -> FrozenSet[int]:
    """The tables stored where the saved objects' references lie (savedwork.json's rows)."""
    return frozenset(int(t, 16) for r in rows for t in r.get("tables", ()))


def with_kin(of_refs: FrozenSet[int], stored: Iterable[Set[int]], slots: Callable[[int], List[int]]) -> FrozenSet[int]:
    """The tables that lie in references, of those stored together at each place: `of_refs`, and every one with a type's function that a table stored
    beside one of these has: the engine makes that function for the references of one type alone."""
    stored = list(stored)
    fns = {fn for ts in stored if ts & of_refs and (fn := typed(ts, slots)) is not None}
    return of_refs | {t for ts in stored for t in ts if typed((t,), slots) in fns}


def places(held: Dict[At, Set[int]], of_refs: FrozenSet[int], slots: Callable[[int], List[int]], owner, size: Dict[str, int]) -> List[Dict]:
    """[{"at": a place of a class that holds a reference, "type": its type's function or None, "tables": those stored there}], each in the
    class whose own part has it. `held`: inner.Inner.held's; owner(class, offset): the class whose own part holds it; `size`: every class's.
    One past the end of the class its function runs on is of a class below that one, and is read there."""
    found: Dict[At, Set[int]] = collections.defaultdict(set)
    for (cls, off), tables in held.items():
        if of_refs & tables and off + SIZE <= size[cls]:
            found[owner(cls, off), off] |= tables
    return [{"at": f"{c}+{off:#x}", "type": f"{fn:#x}" if (fn := typed(ts, slots)) is not None else None, "tables": [f"{t:#x}" for t in sorted(ts)]}
            for (c, off), ts in sorted(found.items())]


def deeper(got: Dict, of_refs: FrozenSet[int], slots: Callable[[int], List[int]]) -> Dict[Tuple[str, Tuple[int, int]], Tuple[Optional[int], Set[int]]]:
    """{(class, (the offset of its pointer, or of its list; the place there)): (its type's function or None, the tables)} of the references in what
    the classes' pointers lead to, of fields.places_of's result: by the class whose own part has the pointer."""
    owner, size = got["known"].owner, got["known"].size
    out: Dict[Tuple[str, Tuple[int, int]], Set[int]] = collections.defaultdict(set)
    for (cls, p), tables in got["images"].items():
        if len(p) == 2 and p[1] >= 0 and of_refs & tables and cls in size and 0 <= p[0] < size[cls]:
            out[owner(cls, p[0]), p] |= tables
    return {k: (typed(ts, slots), ts) for k, ts in sorted(out.items())}


def behind(deep: Dict, where: Callable[[str, Tuple[int, int]], Optional[At]], lists: Iterable[Dict], leads: Dict[int, str]) -> List[Dict]:
    """places' rows of `deeper`'s that lie in an object behind pointers, each where `where` says (None: nothing is known of the object); those in
    an element of one of `lists` are told there (growing.rows). "leads": the class a pointer of the type is shown to lead to (`leads`), where one is."""
    found: Dict[At, Set[int]] = collections.defaultdict(set)
    of: Dict[At, Set[Optional[int]]] = collections.defaultdict(set)
    listed = {_place(r["at"]) for r in lists}
    for (cls, p), (fn, tables) in deep.items():
        if (cls, p[0]) not in listed and (at := where(cls, p)) is not None:
            found[at] |= tables
            of[at].add(fn)
    out = []
    for (name, off), tables in sorted(found.items()):
        fn = next(iter(of[name, off])) if len(of[name, off]) == 1 else None
        out.append({"at": f"{name}+{off:#x}", "type": f"{fn:#x}" if fn is not None else None, "tables": [f"{t:#x}" for t in sorted(tables)],
                    **({"leads": leads[fn]} if fn in leads else {})})
    return out


def by_type(rows: Iterable[Dict]) -> Dict[int, Set[At]]:
    """{a type's function: the places of the pointers to the object, of `places`' rows}."""
    out: Dict[int, Set[At]] = collections.defaultdict(set)
    for r in rows:
        if r["type"] is not None:
            cls, off = _place(r["at"])
            out[int(r["type"], 16)].add((cls, off + TARGET))
    return dict(sorted(out.items()))


# -- every build -------------------------------------------------------------------------------------------------------
def _groups(rows: Iterable[Dict]) -> Dict[str, FrozenSet[str]]:
    """{a place: all of its type, itself alone where that is not known}."""
    of: Dict[Optional[str], Set[str]] = collections.defaultdict(set)
    rows = list(rows)
    for r in rows:
        of[r["type"]].add(r["at"])
    return {r["at"]: frozenset(of[r["type"]] if r["type"] is not None else ()) for r in rows}


def differ(docs: Dict[str, List[Dict]]) -> List[str]:
    """The places that are a reference on one build only, or of one type with other places."""
    each = [_groups(rows) for rows in docs.values()]
    return sorted(at for at in set().union(*each) if len({g.get(at) for g in each}) > 1) if each else []


def agreed(docs: Dict[str, List[Dict]]) -> Dict[At, Dict[str, Optional[str]]]:
    """{a place that is a reference on every build, of one type with the same places: {build: its type's function}}."""
    bad = set(differ(docs))
    return {_place(r["at"]): {b: next(x["type"] for x in rows if x["at"] == r["at"]) for b, rows in docs.items()}
            for r in next(iter(docs.values()), []) if r["at"] not in bad}


def _type(by: Dict[str, Optional[str]]) -> Optional[Tuple]:
    """One type of `agreed`'s references, None where it is not known."""
    return tuple(sorted(by.items())) if any(by.values()) else None


def led_to(objects: Dict[str, Dict], refs: Dict[At, Dict[str, Optional[str]]]) -> Dict[str, Dict]:
    """pointed.together's objects without the pointers a reference has for itself, those of its place in a list and its own address, and with
    those of every reference of a type one leads there of: some no code of their class reads."""
    links = {(cls, off + d) for cls, off in refs for d in range(0, TARGET, 8)}
    typed = {(cls, off + TARGET): _type(by) for (cls, off), by in refs.items()}
    of: Dict[Optional[Tuple], Set[At]] = collections.defaultdict(set)
    for at, t in typed.items():
        of[t].add(at)
    out = {}
    for n, o in objects.items():
        ats = {at for at in o["pointers"] if at not in links}
        for t in {typed.get(at) for at in ats} - {None}:
            ats |= of[t]
        if ats:
            out[n] = {**o, "pointers": sorted(ats)}
    return out


def led_elsewhere(objects: Dict[str, Dict], own: Dict[At, Dict], others: Iterable[Dict[str, Optional[str]]]) -> FrozenSet[str]:
    """The `objects` that references of the types `others` lead to beside the classes' `own`."""
    kinds = {_type(by) for by in others} - {None}
    return frozenset(n for n, o in objects.items() if any((c, off - TARGET) in own and _type(own[c, off - TARGET]) in kinds for c, off in o["pointers"]))


def shown_to(docs: Dict[str, List[Dict]]) -> Dict[Tuple, str]:
    """{a type: the class every build's references of it that lie behind pointers are shown to lead to}."""
    each = [{_place(r["at"]): r.get("leads") for r in rows} for rows in docs.values()]
    out: Dict[Tuple, Set[Optional[str]]] = collections.defaultdict(set)
    for at, by in agreed(docs).items():
        if _type(by) is not None and (said := {e[at] for e in each}) != {None}:         # a class's own says nothing here: pointed.py does
            out[_type(by)] |= said
    return {t: next(iter(cs)) for t, cs in out.items() if len(cs) == 1 and None not in cs}


def classes_of(objects: Dict[str, Dict], own: Dict[At, Dict[str, Optional[str]]], shown: Dict[Tuple, str]) -> Dict[Tuple[str, str], str]:
    """{(a build, a type): the class its references lead to}: what the pointers of the classes' `own` show of one of `objects` (led_to's), and what
    those that lie elsewhere do (shown_to's), where they say one."""
    out: Dict[Tuple[str, str], Set[str]] = collections.defaultdict(set)
    for o in objects.values():
        for cls, off in o["pointers"] if o["is"] is not None else ():
            for b, t in own.get((cls, off - TARGET), {}).items():
                out[b, t].add(o["is"])
    for types, cls in shown.items():
        for by in types:
            out[by].add(cls)
    return {(b, t): next(iter(cs)) for (b, t), cs in sorted(out.items(), key=str) if t is not None and len(cs) == 1}


# -- the headers -------------------------------------------------------------------------------------------------------
def _said(by: Dict[str, Optional[str]]) -> str:
    """`Steam 0x12, GOG 0x34`."""
    return ", ".join(f"{'GOG' if b.startswith('gog') else b.split('-')[0].capitalize()} {at}" for b, at in sorted(by.items(), reverse=True) if at)


def _named(m: Optional[Member]) -> Optional[str]:
    """What a pointer's name says, None of one named by its offset."""
    said = re.sub("^m_[a-z]*", "", m.name) if m is not None else ""
    return said if said and not re.fullmatch("Unk[0-9A-F]+", said) else None


def _leads_to(members: List[Member], views: Dict[int, Dict], off: int) -> Tuple[Optional[Member], str]:
    """(the pointer of the reference at off, what it was declared to lead to: a class, an object of the saves, a view or void)."""
    m = next((m for m in members if m.offset == off + TARGET), None)
    if m is None or m.type != "ptr":                        # its class says more than what accessors reach through it
        views.pop(off + TARGET, None)
    if off + TARGET in views:
        return m, views[off + TARGET]["name"]
    return m, m.cpp_type[:-1] if m is not None and re.fullmatch(r"(saved::)?\w+\*", m.cpp_type) else "void"


def declare(members: Dict[str, List[Member]], views: Dict[str, Dict[int, Dict]], shared: List[Dict],
            refs: Dict[At, Dict[str, Optional[str]]], leads: Dict[Tuple, str] = MappingProxyType({})) -> Tuple[List[str], List[str]]:
    """Put one member, a `Reference<T>`, in place of those a reference was read as. T is what its pointer was declared to lead to: a class, an
    object of the saves, a view (moved to the reference's own offset in `views`), or void; one whose pointer shows nothing, or is not
    declared, leads where the others of its type do, and so does one shown to lead to an object of a class where another's is of a class below
    it. A pointer with a name stays one, behind a `ReferenceLink`. `shared`: the views several members share (pointed.views), which name them;
    `leads`: shown_to's.
    ([a line of each], [those refused]): one whose place another member lies across, or that holds another one with a name, is left as it was."""
    found = {(cls, off): _leads_to(members.get(cls, []), views.get(cls, {}), off) for cls, off in refs}
    of_type: Dict[Optional[Tuple], Set[str]] = collections.defaultdict(set)
    common, whose = {v["name"]: v for v in shared}, collections.defaultdict(set)
    for (cls, off), (_m, to) in found.items():
        v = views.get(cls, {}).get(off + TARGET)
        if v is None or v.get("shared"):                    # a view of one member's is declared in its class
            of_type[_type(refs[cls, off])].add(to)
    for t in set(leads) & set(of_type):
        of_type[t].add(leads[t])
    for those in of_type.values():                          # an object of a class, and one of a class below it (a view of such): that one
        those -= {common[to].get("base") for to in those if to in common}
    out, refused = [], []
    for (cls, off), types in sorted(refs.items()):
        have, mine, (target, to) = members.setdefault(cls, []), views.setdefault(cls, {}), found[cls, off]
        within = [m for m in have if m.offset < off + SIZE and off < m.end]
        bad = [m for m in within if m.offset < off or m.end > off + SIZE or not m.published or m.size != 8 and m is target or
               m is not target and _named(m) and m.source != "tables"]
        if bad:
            refused.append(f"{cls}+0x{off:X}, a reference: {', '.join(m.name for m in bad)} lies there")
            continue
        for d in range(0, TARGET, 8):
            mine.pop(off + d, None)
        others = of_type[_type(types)] - {"void"} if _type(types) else set()
        one = next(iter(others)) if len(others) == 1 else None
        if one is not None and off + TARGET not in mine and (target is None or target.cpp_type == "void*" or not target.cpp_type.endswith("*") or
                                                             common.get(one, {}).get("base") == to):
            to = one
            if to in common:
                mine[off + TARGET] = {"name": to, "member": "", "shared": True, "fields": [], "touched": {}, "alias": None}
        said, view = _named(target), off + TARGET in mine
        a_class = to if re.fullmatch(r"\w+", to) and to != "void" and not view else None
        name, cpp, size = f"m_refUnk{off:04X}", f"Reference<{to}>", SIZE
        why = "a reference: the table of one lies in it" + (f", its type's function {_said(types)}" if any(types.values()) else "")
        if said:
            if not target.cpp_type.endswith("*") or target.cpp_type == "void*" and not view:       # a script may hand the pointer on as a number
                target.name, target.type, target.cpp_type, target.points_to = f"m_p{said}", f"saved:{to[7:]}" if to.startswith("saved::") else "ptr", f"{to}*", a_class
            cpp, size, a_class = "ReferenceLink", TARGET, None
            why += f"; its pointer is {target.name}, which the game clears when the object goes"
        elif target is not None:
            why += f"; what it leads to, at its +0x{TARGET:X}: {target.evidence}"
        if view and to in common:
            whose[to] |= {(cls, off + TARGET, f"{cls}::{target.name}" if said else f"{cls}::{name}")}
            mine[off + TARGET]["member"] = target.name if said else name
        if view and not said:
            mine[off] = mine.pop(off + TARGET)
        have[:] = sorted([m for m in have if m not in within or said and m is target] + [
            Member(cls=cls, offset=off, name=name, type=f"ref:{to}", cpp_type=cpp, count=None, size=size, align=8, status="MEASURED", evidence=why, derived=True,
                   points_to=a_class, source="fields")], key=lambda m: m.offset)
        out.append(f"{cls}.{target.name if said else name} +0x{off + TARGET if said else off:X}: {f'{f"{to}*" if view else target.cpp_type}, in a reference' if said else cpp}")
    for to, ats in whose.items():
        was = {f"{cls}::m_pUnk{at:04X}" for cls, at, _said in ats}
        common[to]["pointers"] = sorted({x for x in common[to]["pointers"] if x not in was} | {said for _cls, _at, said in ats})
    return out, refused


def report(declared: List[str], refs: Dict[At, Dict[str, Optional[str]]]) -> List[str]:
    """derived.md's section."""
    if not declared:
        return []
    kinds = {tuple(sorted(t.items())) for t in refs.values() if any(t.values())}
    known = [x for x in declared if not re.search(r"<void>$|: void\*, in a reference$", x)]
    return ["", f"## References to objects that may go ({len(declared)}, of {len(kinds)} types)", "",
            "Each is one object in place, by its tables, and leads to what every reference of its type is shown to lead to (roadmap 3.18, "
            f"sdkgen/references.py). {len(known)} say what that is.", ""] + [f"- {x}" for x in declared]
