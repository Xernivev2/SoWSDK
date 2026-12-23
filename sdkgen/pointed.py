# SPDX-License-Identifier: MIT
"""What the classes' pointers point to (roadmap 3.14): which of them lead to objects of one class, which of those
is a ClassDef class, and what lies in the others.

The walk of the fields (objwalk.py) goes one step further than they do: it says what is done at every offset of what a
field points to, which functions its value is handed to, and whether the object there is asked for its class.

- ONE MEMBER, ONE TYPE. Two objects in place with the same table are of one class, so the pointers at one offset of theirs
  have one type (a handle's: CCharacter's m_pCombat lies in one, and 13 other classes hold the same). A place's class
  is that of its own table: of those stored there, the one stored at the fewest places (its bases' are stored wherever it is).
  References of one type have several tables, and are found to be of one by a function (references.py); the pointers that objects of one constructor
  are stored in lead to one class (births.py).
- A CLASS (`is`) is proven by any of these, for one of the pointers of that type; two that do not lie on one class's line
  prove none, and nor does one whose own fields the pointers' uses speak against:
  - its METHOD is called on the pointer: a function only that class and those below it have (their tables and constructors),
    handed the pointer as its first parameter; one only Lua names, under a class its base may own the function of, where
    it reaches that class's own part;
  - a function USES the class's own part of what it is given there: elsewhere it is handed an object known to be of a
    class, itself, and reaches an offset past the end of that class's base (a parameter has one type). One handed an object
    too small for what it reaches takes objects of several classes, and shows none;
  - it is ASKED for its class: the pointed object's ClassDef chain is compared with a record, which only an object of
    a ClassDef class has: BaseClass, where every record asked for has it above it.
  BaseClass, BaseLayerClass and BrushBase are one C++ base with a destructor each (one constructor builds all 0xE8 bytes),
  and that base has one of its own, a table and a list at +8, which other classes may share. So a function shows BaseClass
  only where it reaches the ClassDef pointer (+0x78) or past it.
- WHAT LIES THERE. The uses at each offset of what the pointers of one type lead to, decided as a class's fields are
  (fields.py), both builds together. The place a table is stored at leads to the table, no object. A function that reaches
  below the address it is handed reads a block's header (the allocator's free) or an object that one lies in: it says nothing
  of the pointer's (objwalk.Reach). What the classes' own code reads below a pointer is an array's last element, or an
  object that one lies in: listed, and no field.
- WHAT IS DONE THROUGH A POINTER to a class is done to that class: its uses there are the class's too (fields.json), so
  CPlayerObj has fields that only CCharacter's pointer to the player shows. What lies past the class's end belongs to a class
  below it that nothing names: a view derived from the class has it.
PREMISES: a table is one class's, and a member at one offset of it of one type (a `void*` two owners fill with their own
objects is not told apart); a function handed an object may take any of its paths on it (what decides a branch there is not
followed into it, but for the object's class); what lies past a known class's end is of one class below it.
CONTROL: what the uses through a pointer say of a field its class has, against what the class's own functions say of it,
before the two are put together (`alike`).
"""

from __future__ import annotations

import collections
import re
from types import MappingProxyType
from typing import Dict, FrozenSet, Iterable, List, Optional, Set, Tuple

from . import arrays, births, fields, growing, references
from .facts import Member, parse_type
from .objwalk import CLASS_INFO
from .pointees import view_name

At = Tuple[str, int]              # (a class, an offset of its own part): a member
METHOD, USES, ASKED = "method", "uses", "asked"


def key(at: At) -> str:
    return f"{at[0]}+{at[1]:#x}"


def table_of(held: Dict[At, Set[int]]) -> Dict[At, int]:
    """{a place an object lies in: its own table}, the one of those stored there that is stored at the fewest places."""
    places = collections.Counter(t for ts in held.values() for t in ts)
    return {at: min(ts, key=lambda t: (places[t], t)) for at, ts in held.items()}


def alike(held: Dict[At, Set[int]], offsets, owner, size: Dict[str, int], more: Iterable[Set[At]] = ()) -> Dict[At, At]:
    """{a member: the first of those that are one member of one class in place}; offsets(table): the members its class's
    functions touch; owner(class, offset): the class whose own part holds it; `more`: members of one type, by another rule."""
    same: Dict[At, At] = {}

    def first(a: At) -> At:
        while same.get(a, a) != a:
            a = same[a]
        return a

    def join(those: List[At]):
        for a in those[1:]:
            x, y = sorted((first(those[0]), first(a)))
            same[y] = x
        for a in those:
            same.setdefault(a, a)
    of: Dict[int, List[At]] = collections.defaultdict(list)
    for at, t in table_of(held).items():
        of[t].append(at)
    for t, places in sorted(of.items()):
        for d in sorted(set().union(*(offsets(u) for at in places for u in held[at]))):
            join(sorted({(owner(c, o + d), o + d) for c, o in places if 0 <= o + d < size[c]}))
    for those in more:
        join(sorted(those))
    return {a: first(a) for a in same}


def shown(at: Tuple, got: Dict, functions: Dict[int, Set[str]]) -> Dict[str, Set[Tuple[str, int, int]]]:
    """class -> {(how, function, parameter)}: what the uses of the pointer in a member show its object to be, or of one in an element of a
    list: (class, the list's offset, the offset in the element)."""
    known, out = got["known"], collections.defaultdict(set)
    for f, i in got["handed"].get((at[0], at[1:]), ()):
        needs = got["needs"].get((f, i), {})
        own = {c for c, last in needs.items() if last >= (known.size[known.base(c)] if known.base(c) else CLASS_INFO)}
        if own and len(needs) == 1 and f not in got["past"]:
            out[next(iter(own))].add((USES, f, i))
        cls = known.common(functions[f]) if i == 0 and f in functions else None
        if cls is not None and cls in got["lua"].get(f, {cls}):
            out[cls].add((METHOD, f, 0))
    asked = {known.records.get(r) for r in got["asked"].get((at[0], at[1:]), ())}
    if asked and None not in asked and len(top := {known.line(c)[-1] for c in asked}) == 1:
        out[top.pop()].add((ASKED, 0, 0))
    return out


def nearest(classes: Iterable[str], line) -> Optional[str]:
    """The class below all the others, None where they do not lie on one line."""
    low = max(sorted(classes), key=lambda c: len(line(c)), default=None)
    return low if low is not None and set(classes) <= set(line(low)) else None


def against(rows: Dict[int, Dict], own: Dict[int, Dict]) -> List[int]:
    """The offsets where what a pointer's uses prove (rows) is not what the class's own functions prove (own)."""
    out = []
    for off, r in rows.items():
        o = own.get(off)
        if o is None:
            continue
        kinds = {r["kind"], o["kind"]} - {None, "flag"}
        if r["width"] != o["width"] or len(kinds) > 1 or {r["signed"], o["signed"]} >= {True, False}:
            out.append(off)
    return sorted(out)


def read(got: Dict, functions: Dict[int, Set[str]], of_refs: FrozenSet[int] = frozenset()) -> Tuple[Dict, Dict[str, Dict[int, Dict]]]:
    """(pointers.json, {class: {offset: the uses of it through the pointers to its objects}}), from fields.places_of's
    result; `of_refs`: the tables that lie in references (references.tables_in). The document: {"references": references.places',
    "lists": growing.rows', "objects": {name: {"pointers": the members of one type, "is": the class of what they lead to or
    None, "size": how long they are, "built": the constructor, or the function that makes them (births.py), "by": [how, function, parameter] of each proof of that class, "alike": how many of the class's fields the
    pointers' uses show as its own functions do, "refused": why the proofs show none}}, "classes": {name: what lies
    there (fields.to_json)}}, each object named by its first pointer."""
    known = got["known"]
    lead: Dict[At, Dict[int, Dict]] = collections.defaultdict(dict)
    for cls, places in got["places"].items():
        for p, uses in places.items():
            if len(p) == 2:
                lead[cls, p[0]][p[1]] = uses
    inner, tables = got["inner"], got["tables"]
    of_refs = references.with_kin(of_refs | growing.tables_in(got), [*got["held"].values(), *got["images"].values()], inner.slots)

    refs, deep = references.places(got["held"], of_refs, inner.slots, known.owner, known.size), references.deeper(got, of_refs, inner.slots)
    of_type = {at: fn for fn, ats in references.by_type(refs).items() for at in ats}
    behind: Dict[int, Dict[str, Set]] = collections.defaultdict(lambda: collections.defaultdict(set))
    for (cls, (at, off)), (fn, _tables) in deep.items():        # what the references of a type that lie in such an object are shown to lead to
        for c, how in shown((cls, at, off + references.TARGET), got, functions).items() if fn is not None else ():
            behind[fn][c] |= how
    first = alike(got["held"], lambda t: {p[0] for p in inner.read(t)["places"]}, known.owner, known.size,
                  list(references.by_type(refs).values()) + growing.one_type(got["lists"]) + got["one_type"])
    groups: Dict[At, Set[At]] = collections.defaultdict(set)
    for at in set(lead) | {(c, p[0]) for name in ("handed", "asked") for c, p in got[name] if len(p) == 1}:
        if at[1] and at not in tables:                  # a table's place leads to no object
            groups[first.get(at, at)].add(at)
    own = {c["name"]: fields.decide({p[0]: u for p, u in got["places"].get(c["name"], {}).items() if len(p) == 1})
           for c in known.by.values()}
    objects, classes = {}, {}
    also: Dict[str, Dict[int, Dict]] = collections.defaultdict(dict)
    for _first, those in sorted(groups.items()):
        name = key(min(those))
        proofs: Dict[str, Set] = collections.defaultdict(set)
        places: Dict[int, Dict] = {}
        for how_shown in [shown(at, got, functions) for at in sorted(those)] + [behind[fn] for fn in sorted({of_type[at] for at in those if at in of_type})]:
            for cls, how in how_shown.items():
                proofs[cls] |= how
        for at in sorted(those):
            for off, uses in lead.get(at, {}).items():
                have = places.setdefault(off, {})
                for use, where in uses.items():
                    have[use] = min(where, have.get(use, where))
        places = arrays.onto_first(places)
        cls = nearest(proofs, known.line)
        refused = "shown to be of classes on no one line: " + ", ".join(sorted(proofs)) if proofs and cls is None else None
        alike_ = 0
        if cls is not None:
            mine = {o: r for o, r in fields.decide(places).items() if "why" not in r and 0 <= o and o + r["width"] <= known.size[cls]}
            theirs = {o: r for o in mine if "why" not in (r := own[known.owner(cls, o)].get(o, {"why": ""}))}
            bad = against(mine, theirs)
            if bad:
                refused, cls = f"shown to be a {cls}, whose fields are others at " + ", ".join(f"{o:#x}" for o in bad), None
            else:
                alike_ = len(theirs)
                for off, uses in places.items():
                    if 0 <= off and off + max(growing.widths(uses)) <= known.size[cls]:
                        have = also[known.owner(cls, off)].setdefault(off, {})
                        for use, where in uses.items():
                            have[use] = min(where, have.get(use, where))
        if not places and cls is None and refused is None:
            continue                                    # handed on, and nothing is known of it
        new = births.one_kind(got["made"][at] for at in sorted(those) if at in got["made"])
        objects[name] = {"pointers": [key(a) for a in sorted(those)], "is": cls,
                         **({"size": f"{new.size:#x}", "built": f"{new.by or new.where[0][0]:#x}"} if new is not None and new.size else {}),
                         "by": [[how, f"{f:#x}", i] for how, f, i in sorted(proofs[cls])] if cls else [],
                         **({"alike": alike_} if cls else {}), **({"refused": refused} if refused else {})}
        classes[name] = fields.to_json(places)
    named = {at: key(min(those)) for those in groups.values() for at in those}

    def where(cls: str, p: Tuple) -> Optional[At]:
        """The class, or the object behind a pointer, whose own part holds the place."""
        if len(p) == 1:
            return cls, p[0]
        name = named.get((cls, p[0])) if len(p) == 2 else None
        of = objects.get(name, {}).get("is")
        return None if name is None else (known.owner(of, p[1]), p[1]) if of is not None and p[1] < known.size[of] else (name, p[1])
    lists = growing.rows(got, where, lambda at: shown(at, got, functions), lambda cs: nearest(cs, known.line), of_refs, inner.slots)
    leads = {fn: nearest(cs, known.line) for fn, cs in behind.items()}
    leads.update({fn: objects[named[at]]["is"] for at, fn in of_type.items() if named.get(at) in objects})      # one group has all that any code uses
    have = {r["at"] for r in refs}                      # an object of a class has its own functions' above
    refs += [r for r in references.behind(deep, where, lists, {fn: cls for fn, cls in leads.items() if cls is not None}) if r["at"] not in have]
    return {"references": refs, "lists": lists, "objects": objects, "classes": classes}, also


def leads_of(doc: Dict, owner):
    """leads(class, offset): (the class of what the pointer there leads to, its object), None where not known (doc:
    read's)."""
    of = {at: (o["is"], name) for name, o in doc["objects"].items() for at in o["pointers"]}
    return lambda cls, off: of.get(key((owner(cls, off), off)), (None, None))


# -- what every build proves --------------------------------------------------------------------------
RANK = {METHOD: 0, USES: 1, ASKED: 2}


def together(docs: Dict[str, Dict]) -> Dict[str, Dict]:
    """object -> {"pointers": [(class, offset)], "is": its class or None, "whole": (its length, {build: what builds it}) or None, "by": (how, {build: the function that shows
    it}), "fields": {offset: what every build's uses prove together (fields.agreed)}, "moved": {offset: the comment on a
    place only moved}}, of the objects every build has with the same pointers; a class only where every build proves it."""
    first, *others = sorted(docs, key=lambda b: (b.split("-")[0] != "steam", b))
    rows, moved, out = fields.agreed(docs), fields.leads(docs), {}
    for name, o in docs[first]["objects"].items():
        each = {b: docs[b]["objects"].get(name) for b in [first] + others}
        if any(x is None or x["pointers"] != o["pointers"] for x in each.values()):
            continue
        cls = o["is"] if all(x["is"] == o["is"] for x in each.values()) else None
        by = None
        if cls is not None:
            how = min({p[0] for x in each.values() for p in x["by"]}, key=RANK.get)
            by = how, {b: next((f for h, f, _i in x["by"] if h == how), None) for b, x in each.items()}
        at = [(c, int(off, 16)) for c, _plus, off in (p.partition("+") for p in o["pointers"])]
        sizes = {x.get("size") for x in each.values()}
        whole = (int(sizes.pop(), 16), {b: x["built"] for b, x in each.items()}) if len(sizes) == 1 and None not in sizes else None
        out[name] = {"pointers": at, "whole": whole, "is": cls, "by": by, "fields": rows.get(name, {}), "moved": moved.get(name, {})}
    return out


def compare(a: Dict, b: Dict) -> Dict:
    """Two builds' pointers: fields.compare's result for what they lead to, and "objects": those whose pointers or class
    differ. One only one build shows anything of is no disagreement (the other compiler left the use in a function
    handed the pointer through memory), unless it is of a class, or its pointers lead to another object there."""
    x, y = a["objects"], b["objects"]

    def alone(o: Dict, other: Dict[str, Dict]) -> bool:
        return o["is"] is not None or any(p in q["pointers"] for q in other.values() for p in o["pointers"])
    return {**fields.compare(a, b), "references": references.differ({"a": a["references"], "b": b["references"]}),
            "lists": growing.differ({"a": a["lists"], "b": b["lists"]}), "objects": sorted(
        n for n in set(x) | set(y)
        if (alone(x[n], y) if n not in y else alone(y[n], x) if n not in x else
            (x[n]["pointers"], x[n]["is"]) != (y[n]["pointers"], y[n]["is"]) or len({o["size"] for o in (x[n], y[n]) if "size" in o}) > 1))}


# -- the headers --------------------------------------------------------------------------------------
def _at(members: Dict[str, List[Member]], at: At) -> Optional[Member]:
    """The published pointer declared at a member's place, of no class yet."""
    return next((m for m in members.get(at[0], []) if m.offset == at[1] and m.type == "ptr" and m.published), None)


def why_is(o: Dict) -> str:
    """The evidence for the class of what a pointer leads to: `a CCharacter: its method is called on it, Steam 0x1, GOG 0x2`."""
    how, at = o["by"]
    where = ", ".join(f"{'GOG' if b.startswith('gog') else b.split('-')[0].capitalize()} {f}" for b, f in at.items() if f)
    a = f"a{'n' if o['is'][0] in 'AEIOU' else ''} {o['is']}"
    if how == ASKED:
        return f"{a}: code asks the object for its class"
    return f"{a}: " + ("its method is called on it" if how == METHOD else
                       "a function it is handed to uses that class's own part") + f", {where}"


def past(o: Dict, size: Dict[str, int]) -> Dict[int, Dict]:
    """The fields of an object that lie past the end of the class it is known to be of (all, of one not known)."""
    end = size[o["is"]] if o["is"] else 0
    return {off: r for off, r in o["fields"].items() if off >= end}


def named_behind(objects: Dict[str, Dict], named: Dict[str, Dict[int, Dict]]) -> Dict[str, List[Member]]:
    """{an object: the fields the accessors name behind the pointers to it}, of the views they name (pointees.views)."""
    out: Dict[str, List[Member]] = collections.defaultdict(list)
    for name, o in objects.items():
        for cls, off in o["pointers"]:
            out[name] += named.get(cls, {}).get(off, {"fields": []})["fields"]
    return {k: ms for k, ms in out.items() if ms}


def give_classes(objects: Dict[str, Dict], members: Dict[str, List[Member]], size: Dict[str, int]) -> List[str]:
    """Declare each pointer to an object of a class as one to it (`CCharacter* m_pMount`), and say why; one whose object is
    of a class below it that nothing names keeps its type, for a view (views). Returns the pointers and their classes."""
    out = []
    for o in objects.values():
        for at in o["pointers"] if o["is"] else ():
            m = _at(members, at)
            if m is None:
                continue
            m.evidence += f"; {why_is(o)}" if m.source == "fields" else f" It points to {why_is(o)}."
            if not past(o, size):
                m.type, m.cpp_type, m.points_to = f"ptr:{o['is']}", f"{o['is']}*", o["is"]
            out.append(f"{at[0]}.{m.name} +0x{at[1]:X}: " + (f"{o['is']}*" if m.points_to else f"of a class below {o['is']}"))
    return sorted(out)


def carry_names(objects: Dict[str, Dict], members: Dict[str, List[Member]], named: Dict[str, Dict[int, Dict]],
                owner) -> Tuple[List[str], List[str]]:
    """Give the fields accessors name through a pointer (pointees.views) to the class it leads to, where the class has
    a field there no one named: QuestRelay's accessors name Quest's. One the class's own accessors give the same name by its
    width alone takes the type the others' prove (`m_nAreaRecord` is `m_pAreaRecord`). A name that holds the pointer's own
    (`m_fMountHealth` through `m_pMount`) says what the object is to the class pointing to it, and is no name of the
    object's field. owner(class, offset): the class whose own part holds it. (what was named, what was refused)."""
    out, refused = [], []
    for o in objects.values():
        for c, off in o["pointers"] if o["is"] else ():
            v = named.get(c, {}).get(off) or {"fields": [], "member": ""}
            whose = re.sub("^m_[a-z]+", "", v["member"])
            for f in v["fields"]:
                cls = owner(o["is"], f.offset)
                m = next((m for m in members.get(cls, []) if m.offset < f.end and f.offset < m.end), None) if cls else None
                if m is None or m.name == f.name and m.offset == f.offset:
                    continue
                at = f"{cls}.{m.name} +0x{m.offset:X}"
                if whose and whose in f.name:
                    refused.append(f"{at}: {c}'s accessors name it {f.name} for what {v['member']} is to {c}")
                    continue
                if m.source != "fields" and m.name[:3] == "m_n" and m.name[3:] == f.name[3:] and (m.offset, m.size) == (f.offset, f.size):
                    m.name, m.type, m.cpp_type, m.proof = f.name, f.type, f.cpp_type, sorted({*m.proof, *f.proof})
                    m.evidence += f" {c}::{v['member']} leads to it, and there: {f.evidence}"
                    out.append(f"{at}: {f.name}, by {', '.join(f.proof)}")
                    continue
                if m.source != "fields" or (m.offset, m.size) != (f.offset, f.size) or any(x.name == f.name for x in members[cls]):
                    refused.append(f"{at}: {c}'s accessors name it {f.name} through {v['member']}")
                    continue
                m.name, m.type, m.cpp_type, m.proof = f.name, f.type, f.cpp_type, f.proof
                m.source, m.evidence = "pointees", f"{f.evidence} {c}::{v['member']} leads to it. {m.evidence}."
                out.append(f"{at}: {f.name}, by {', '.join(f.proof)}")
    return out, refused


def _view_fields(view: str, named: Iterable[Member], rows: Dict[int, Dict]) -> List[Member]:
    """The fields an accessor names, and those the code proves where no accessor does."""
    out = list(named)
    for off, r in sorted(rows.items()):
        if any(x.offset < off + r["width"] and off < x.end for x in out):
            continue
        typ, name, why = fields.declare(off, r, {x.name for x in out})
        cpp, n, size, align, _target = parse_type(typ, ())
        out.append(Member(cls=view, offset=off, name=name, type=typ, cpp_type=cpp, count=n, size=size,
                          align=align, status="MEASURED", evidence=why, derived=True, source="fields"))
    return sorted(out, key=lambda m: m.offset)


def views(objects: Dict[str, Dict], members: Dict[str, List[Member]], named: Dict[str, Dict[int, Dict]], size: Dict[str, int],
          in_place: Dict[str, Iterable[arrays.Row]] = MappingProxyType({}), elsewhere: FrozenSet[str] = frozenset()) -> Tuple[Dict[str, Dict[int, Dict]], List[Dict]]:
    """({class: {member offset: a view}}, the shared views) of what the pointers lead to where no declared class says it;
    `named`: the views the accessors name fields of (pointees.views), whose fields keep their names; `size`: every class's; `in_place`:
    the classes' arrays, a member of whose elements names a view only where no other does; `elsewhere`: the objects that a reference in another
    object or in a list's element leads to too.
    A view of an object of a class below a known one derives from that ("base"). A view is a struct nested in
    the class of its one pointer; the view of what several members point to is declared once, named after the
    class and the member an accessor names it through, or else the first (`CCharacterCombatView`), and the class
    that names it has its short name too. One with no field but the first eight bytes, its object's table, is not declared."""
    out: Dict[str, Dict[int, Dict]] = {c: dict(vs) for c, vs in named.items()}
    shared, taken = [], set(size)
    for obj, o in sorted(objects.items()):                # "object": which of them a view is of
        ats = [(at, m) for at in o["pointers"] if (m := _at(members, at)) is not None and view_name(m.name)]
        have = [(at, m, named[at[0]][at[1]]) for at, m in ats if at[1] in named.get(at[0], {})]
        rows, end = past(o, size), size[o["is"]] if o["is"] else 0
        if not ats or not have and not any(off > 0 for off in rows):
            continue
        (cls, off), m = min(ats, key=lambda x: (all(x[0] != h[0] for h in have), "Unk" in x[1].name,
                                                any(r.at <= x[0][1] < r.end for r in in_place.get(x[0][0], ())), x[0]))
        mine = view_name(m.name)
        once = len(o["pointers"]) == 1 and obj not in elsewhere
        name = mine if once else f"{cls}{mine}"
        if name in taken:
            continue
        fs: List[Member] = []
        for _a, _m, v in have:
            fs += [f for f in v["fields"] if f.offset >= end and not any(x.offset < f.end and f.offset < x.end for x in fs)]
        touched: Dict[int, Set[str]] = collections.defaultdict(set)
        for _a, _m, v in have:
            for k, users in v["touched"].items():
                touched[k] |= set(users) if k >= end else set()
        view = {"name": name, "object": obj, "member": m.name, "touched": {k: sorted(u) for k, u in touched.items() if u}, "base": o["is"],
                "from": end, "fields": _view_fields(name if not once else f"{cls}::{mine}", fs, rows),
                "moved": {k: t for k, t in o["moved"].items() if k >= end}, "whole": o["whole"],
                "below": sorted(k for k in {**o["fields"], **o["moved"]} if k < 0)}
        if once:
            out.setdefault(cls, {})[off] = view
            continue
        taken.add(name)
        shared.append({**view, "pointers": [f"{a[0]}::{x.name}" for a, x in ats]})
        for a, x in ats:
            out.setdefault(a[0], {})[a[1]] = {"name": name, "member": x.name, "shared": True, "fields": [], "touched": {},
                                              "alias": mine if a == (cls, off) and have else None}
    return out, shared


# -- the reports --------------------------------------------------------------------------------------
def report_lines(doc: Dict) -> List[str]:
    """report.md's section on one build's pointers."""
    objs = doc["objects"].values()
    rows = [r for rs in doc["classes"].values() for r in rs if not r["offset"].startswith("-")]
    refused = [f"{n}: {o['refused']}" for n, o in doc["objects"].items() if "refused" in o]
    return ["", "## What the classes' pointers point to", "", "| What | Count |", "| --- | --- |",
            f"| Pointers followed | {sum(len(o['pointers']) for o in objs)}, to {len(objs)} kinds of object |",
            f"| ... to an object of a ClassDef class | {sum(len(o['pointers']) for o in objs if o['is'])} |",
            f"| References to objects that may go (roadmap 3.18) | {len(doc['references'])}, of {len({r['type'] for r in doc['references']} - {None})} types |",
            f"| Lists that grow (roadmap 3.18) | {len(doc['lists'])}, of {len({r['type'] for r in doc['lists']})} types |",
            f"| Places used of what they lead to | {len(rows)} |",
            f"| ... whose width is proven | {sum(1 for r in rows if 'why' not in r)} |",
            f"| Proofs of a class that do not agree | {len(refused)}{': ' if refused else ''}{'; '.join(refused)} |"]


def derived_lines(objects: Dict[str, Dict], of_class: List[str], carried: List[str], views: Dict[str, Dict[int, Dict]],
                  shared: List[Dict]) -> List[str]:
    """derived.md's section on what the pointers point to."""
    if not objects:
        return []
    n = sum(1 for o in objects.values() for off in o["fields"] if off >= 0)
    own = [(c, v) for c, vs in sorted(views.items()) for _off, v in sorted(vs.items()) if not v.get("shared")]
    lines = ["", f"## What the pointers point to ({n} fields of {len(objects)} kinds of object)", "",
             "What the classes' functions, and all they call, do with what a pointer of a class leads to (roadmap 3.14, "
             "sdkgen/pointed.py), alike on every build. `pointers.json` lists it all, with every use.", "",
             f"Pointers to an object of a ClassDef class ({len(of_class)}):", ""] + [f"- {x}" for x in of_class]
    lines += ["", f"Fields of a class named by accessors that reach them through such a pointer ({len(carried)}):", ""] + \
        [f"- {x}" for x in carried]
    lines += ["", f"Views several members share ({len(shared)}, in `include/sow/views/`):", "",
              "| View | Fields | Members |", "| --- | --- | --- |"]
    lines += [f"| {v['name']} | {len(v['fields'])} | {', '.join(v['pointers'])} |" for v in shared]
    count = collections.Counter(c for c, _v in own)
    size = collections.Counter()
    for c, v in own:
        size[c] += len(v["fields"])
    return lines + ["", f"Views of one member's object ({len(own)}), nested in its class:", "", "| Class | Views | Fields |",
                    "| --- | --- | --- |"] + [f"| {c} | {k} | {size[c]} |" for c, k in sorted(count.items(), key=lambda e: (-e[1], e[0]))]
