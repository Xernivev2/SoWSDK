# SPDX-License-Identifier: MIT
"""The engine's lists in the headers (sdkgen/lists.py, roadmap 3.18 step 3)."""

import json
import os
import re

import pytest

from sdkgen import emit_cpp, growing, lists
from sdkgen.cppcheck import compile_check, find_vcvars
from sdkgen.facts import Member
from sdkgen.growing import List

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]
BY = {"steam-1.21": "0x1", "gog-1.21": "0x2"}


def member(off, name, typ="uint32", size=4, cpp=None, cls="Prop", **more):
    return Member(cls=cls, offset=off, name=name, type=typ, cpp_type=cpp or typ, count=None, size=size, align=size,
                  **{"status": "MEASURED", "evidence": f"said of +{off:#x}", "source": "fields", **more})


def ptr(off, cpp="void*", **more):
    return member(off, f"m_pUnk{off:04X}", "ptr", 8, cpp, **more)


def four(off, **more):
    """What a list is read as: two pointers, how much room, whose it is."""
    return [ptr(off, **more), ptr(off + 8, **more), member(off + 0x10, f"m_nUnk{off + 0x10:04X}", **more), member(off + 0x14, f"m_bUnk{off + 0x14:04X}", "uint8", 1, **more)]


def field(kind="float", width=4, **more):
    """A field that every build proves (fields.agreed's)."""
    return {"width": width, "kind": kind, "signed": None, "uses": {b: (kind, at) for b, at in BY.items()}, **more}


def grown(at, size, leads=(), refs=(), **read):
    return List(at, size, dict(leads), dict(refs), BY, read)


def obj(*pointers, moved=None, **at):
    return {"pointers": list(pointers), "is": None, "fields": {int(k[1:], 16): v for k, v in at.items()}, "moved": moved or {}}


def says(members):
    return [(m.offset, m.cpp_type, m.name, m.size) for m in members]


def all_of(members, found, objects=None, views=None, shared=None, refs=None, types=None):
    """(the lines, those refused, the views, those shared) of the lists of `found`: {place: List}."""
    views, shared, objects = views if views is not None else {}, shared if shared is not None else [], objects or {}
    made = lists.elements(found, objects)
    lists.with_references(members, views, shared, refs or {}, found, made)
    return *lists.declare(members, views, shared, found, made, types), views, shared


# -- what a list holds ---------------------------------------------------------------------------------
def test_a_list_takes_the_place_of_its_parts():
    """One member for the four, with the evidence; what lies before and after stays. Of elements nothing is known of, a number as wide, or
    so many bytes."""
    have = [ptr(0x18), *four(0x20), member(0x38, "m_nUnk0038"), *four(0x40)[:2], *four(0x60), *four(0x80)]
    lengths = {0x20: 4, 0x40: 0xC, 0x60: 0, 0x80: 3}
    out, refused, views, _shared = all_of({"Prop": have}, {("Prop", x): grown(("Prop", x), n) for x, n in lengths.items()},
                                          views={"Prop": {x: {"name": f"Unk{x:04X}View", "fields": []} for x in (0x18, 0x28, 0x38)}})
    assert says(have) == [(0x18, "void*", "m_pUnk0018", 8), (0x20, "DynArray<uint32>", "m_aUnk0020", 0x18), (0x38, "uint32", "m_nUnk0038", 4),
                          (0x40, "DynArray<Bytes<0xC>>", "m_aUnk0040", 0x18), (0x60, "DynArray<void>", "m_aUnk0060", 0x18), (0x80, "DynArray<Bytes<0x3>>", "m_aUnk0080", 0x18)]
    assert have[1].evidence == "a list that grows: what adds to one or frees it is handed this, Steam 0x1, GOG 0x2"
    assert lists._shown(grown(("Prop", 0), 4)._replace(here=frozenset({"gog-1.21"}))) == "what adds to one or frees it is handed this, Steam 0x1; code frees it where it lies, GOG 0x2"
    assert lists._shown(grown(("Prop", 0), 4)._replace(here=frozenset(BY))) == "code frees it where it lies, Steam 0x1, GOG 0x2"
    assert have[4].evidence.endswith("GOG 0x2; nothing shows how long an element is") and set(views["Prop"]) == {0x18, 0x38} and refused == []
    assert (have[1].type, have[1].align, have[1].status, have[1].source) == ("list", 8, "MEASURED", "fields")
    assert out == ["Prop.m_aUnk0020 +0x20: DynArray<uint32>", "Prop.m_aUnk0040 +0x40: DynArray<Bytes<0xC>>", "Prop.m_aUnk0060 +0x60: DynArray<void>",
                   "Prop.m_aUnk0080 +0x80: DynArray<Bytes<0x3>>"]


@pytest.mark.parametrize("wrong", [member(0x24, "m_nUnk0024", "uint16", 2, status="LEAD"), member(0x34, "m_nUnk0034", "uint64", 8), member(0x1C, "m_nUnk001C", "uint64", 8),
                                   member(0x30, "m_nGold", source="lua")])
def test_what_lies_across_a_list(wrong):
    """The list is not declared, and is told; what is there stays."""
    view = {"name": "Unk0020View", "fields": []}
    have, views = sorted([ptr(0x20), wrong], key=lambda m: m.offset), {"Prop": {0x20: view}}
    was = says(have)
    out, refused, views, _shared = all_of({"Prop": have}, {("Prop", 0x20): grown(("Prop", 0x20), 4)}, views=views)
    assert out == [] and says(have) == was and refused == [f"Prop+0x20, a list: {wrong.name} lies there"] and views["Prop"] == {0x20: view}


def test_an_element_of_one_field():
    """The list holds that; where the element is wider it is a struct. A pointer leads to the class whose functions are handed it."""
    found = {("Prop", 0x20): grown(("Prop", 0x20), 4), ("Prop", 0x40): grown(("Prop", 0x40), 8), ("Prop", 0x60): grown(("Prop", 0x60), 8, {0: "Quest"})}
    objects = {"Prop+0x20": obj(("Prop", 0x20), x0=field()), "Prop+0x40": obj(("Prop", 0x40), x0=field()), "Prop+0x60": obj(("Prop", 0x60), x0=field("pointer", 8))}
    have = [*four(0x20), *four(0x40), *four(0x60)]
    _out, _refused, views, _shared = all_of({"Prop": have}, found, objects)
    assert [m.cpp_type for m in have] == ["DynArray<float>", "DynArray<Unk0040Entry>", "DynArray<Quest*>"] and [m.points_to for m in have] == [None, None, "Quest"]
    v = views["Prop"][0x40]
    assert (v["name"], v["entry"], says(v["fields"])) == ("Unk0040Entry", 8, [(0, "float", "m_fUnk0000", 4)]) and set(views["Prop"]) == {0x40}


def test_an_element_of_several():
    """A struct as long as the element, with nothing of what lies past it or before it; nested in the one class that has such a list."""
    found = {("Prop", 0x20): grown(("Prop", 0x20), 0x18, {0: "Npc", 8: "Quest"})}
    objects = {"Prop+0x20": obj(("Prop", 0x20), x0=field(), x8=field("pointer", 8), x14=field("integer", 8), x18=field(), moved={4: "moved", 0x18: "past it"},
                                **{"x-8": field()})}
    have = four(0x20)
    out, _refused, views, shared = all_of({"Prop": have}, found, objects)
    v = views["Prop"][0x20]
    assert out == ["Prop.m_aUnk0020 +0x20: DynArray<Unk0020Entry>"] and shared == [] and (v["entry"], v["moved"]) == (0x18, {4: "moved"})
    assert says(v["fields"]) == [(0, "float", "m_fUnk0000", 4), (8, "Quest*", "m_pUnk0008", 8)] and v["fields"][1].cls == "Prop::Unk0020Entry"
    assert v["fields"][1].type == "ptr:Quest" and v["fields"][1].evidence.endswith("; functions of a Quest's own are handed it")


def test_an_element_that_is_four_floats():
    """It is a struct, for a list of floats is one of others."""
    have = four(0x20)
    _out, _refused, views, _shared = all_of({"Prop": have}, {("Prop", 0x20): grown(("Prop", 0x20), 16)}, {"Prop+0x20": obj(("Prop", 0x20), x0=field("floats", 16))})
    assert have[0].cpp_type == "DynArray<Unk0020Entry>" and [(m.cpp_type, m.count, m.size) for m in views["Prop"][0x20]["fields"]] == [("float", 4, 16)]


def test_an_element_of_many_lists():
    """A struct of its own, named after the first list in a class, that says which lists hold it, each once declared."""
    t = ("Npc+0x10", 0x20)
    found = {("Npc+0x10", 0x20): grown(t, 8), ("Prop", 0x20): grown(t, 8), ("Npc", 0x240): grown(t, 8), ("Zoo", 0x10): grown(t, 8)}
    objects = {"Npc+0x240": obj(("Npc", 0x240), ("Prop", 0x20), x0=field(), x4=field())}
    behind = {"name": "Unk0010View", "object": "Npc+0x10", "from": 0, "fields": four(0x20), "touched": {}}
    members = {"Prop": four(0x20), "Npc": [ptr(0x10, cls="Npc"), *four(0x240, cls="Npc")]}
    out, refused, views, shared = all_of(members, found, objects, views={"Npc": {0x10: behind}})
    assert out == [f"{at}: DynArray<NpcUnk0240Entry>" for at in ("Npc.m_aUnk0240 +0x240", "Npc::Unk0010View.m_aUnk0020 +0x20", "Prop.m_aUnk0020 +0x20")] and refused == []
    entry, = shared
    assert (entry["name"], entry["entry"], entry["pointers"]) == ("NpcUnk0240Entry", 8, ["Npc::Unk0010View::m_aUnk0020", "Npc::m_aUnk0240", "Prop::m_aUnk0020"])
    assert views["Prop"][0x20]["shared"] and views["Npc"][0x240]["name"] == "NpcUnk0240Entry" and behind["views"][0x20]["shared"] and "Zoo" not in views


def test_an_element_of_many_lists_behind_pointers():
    """Its struct's name has the place of the pointer that leads to the first of them."""
    t = ("Npc+0x10", 0x20)
    behind = {"name": "Unk0010View", "object": "Npc+0x10", "from": 0, "fields": [*four(0x20), *four(0x40)], "touched": {}}
    out, refused, _views, shared = all_of({"Npc": [ptr(0x10, cls="Npc")]}, {("Npc+0x10", x): grown(t, 8) for x in (0x20, 0x40)},
                                          {"Npc+0x10+0x20": obj(("Npc+0x10", 0x20), ("Npc+0x10", 0x40), x0=field(), x4=field())}, views={"Npc": {0x10: behind}})
    assert out == [f"Npc::Unk0010View.m_aUnk{x:04X} +{x:#x}: DynArray<NpcUnk0010Unk0020Entry>" for x in (0x20, 0x40)] and refused == []
    assert [(v["name"], v["pointers"]) for v in shared] == [("NpcUnk0010Unk0020Entry", ["Npc::Unk0010View::m_aUnk0020", "Npc::Unk0010View::m_aUnk0040"])]


def test_a_view_that_derives_from_a_class():
    """It declares its own lists, those of its base the class does."""
    behind = {"name": "Unk0010View", "object": "Npc+0x10", "from": 0x100, "fields": four(0x120), "touched": {}}
    out, refused, _views, _shared = all_of({"Npc": [ptr(0x10, cls="Npc")]}, {("Npc+0x10", x): grown(("Npc+0x10", x), 4) for x in (0x20, 0x120)}, views={"Npc": {0x10: behind}})
    assert out == ["Npc::Unk0010View.m_aUnk0120 +0x120: DynArray<uint32>"] and refused == [] and len(behind["fields"]) == 1


def test_a_list_in_an_element():
    """It is one of the element's members; an element that is a list, or holds one of its own kind, has it as that."""
    found = {("Prop", 0x20): grown(("Prop", 0x20), 0x28), ("Prop+0x20", 8): grown(("Prop+0x20", 8), 4), ("Prop", 0x40): grown(("Prop", 0x40), 0x18),
             ("Prop+0x40", 0): grown(("Prop+0x40", 0), 2), ("Prop", 0x60): grown(("Prop", 0x60), 0x18), ("Prop+0x60", 0): grown(("Prop", 0x60), 0x18)}
    parts = {"x0": field("pointer", 8), "x8": field("pointer", 8)}
    objects = {"Prop+0x20": obj(("Prop", 0x20), x0=field(), x8=field("pointer", 8), x10=field("pointer", 8)), "Prop+0x40": obj(("Prop", 0x40), **parts),
               "Prop+0x60": obj(("Prop", 0x60), **parts)}
    have = [*four(0x20), *four(0x40), *four(0x60)]
    out, refused, views, _shared = all_of({"Prop": have}, found, objects)
    assert [m.cpp_type for m in have] == ["DynArray<Unk0020Entry>", "DynArray<DynArray<uint16>>", "DynArray<DynArray<void>>"] and refused == []
    assert says(views["Prop"][0x20]["fields"]) == [(0, "float", "m_fUnk0000", 4), (8, "DynArray<uint32>", "m_aUnk0008", 0x18)] and set(views["Prop"]) == {0x20}
    assert "Unk0020Entry.m_aUnk0008 +0x8: DynArray<uint32>" in out


def test_references_in_elements():
    """One in an element leads where those of its type do in the classes, and they where it does; a list of them alone holds just them."""
    refs = {("Prop", 0x80): {"steam-1.21": "0x5", "gog-1.21": "0x6"}, ("Prop", 0xB0): {"steam-1.21": "0x7", "gog-1.21": "0x8"}}
    found = {("Prop", 0x20): grown(("Prop", 0x20), 0x28, {}, {0: refs["Prop", 0x80]}), ("Prop", 0x40): grown(("Prop", 0x40), 0x30, {0x28: "Quest"}, {8: refs["Prop", 0xB0]})}
    objects = {"Prop+0x20": obj(("Prop", 0x20), x0=field("pointer", 8), x8=field("pointer", 8)), "Prop+0x40": obj(("Prop", 0x40), x0=field(), x28=field("pointer", 8))}
    have = [*four(0x20), *four(0x40), *(ptr(0x80 + d) for d in (0, 8, 0x10, 0x18)), ptr(0xA0, "Npc*", points_to="Npc"), *(ptr(0xB0 + d) for d in (0, 8, 0x10, 0x18, 0x20))]
    _out, refused, views, _shared = all_of({"Prop": have}, found, objects, refs=refs)
    assert says(have) == [(0x20, "DynArray<Reference<Npc>>", "m_aUnk0020", 0x18), (0x40, "DynArray<Unk0040Entry>", "m_aUnk0040", 0x18),
                          (0x80, "Reference<Npc>", "m_refUnk0080", 0x28), (0xB0, "Reference<Quest>", "m_refUnk00B0", 0x28)] and refused == []
    assert says(views["Prop"][0x40]["fields"]) == [(0, "float", "m_fUnk0000", 4), (8, "Reference<Quest>", "m_refUnk0008", 0x28)] and have[0].points_to == "Npc"
    members, views = {"Prop": [ptr(0x80 + d) for d in (0, 8, 0x10, 0x18, 0x20)]}, {}
    told, refused = lists.with_references(members, views, [], {("Prop", 0x80): refs["Prop", 0x80]}, found, lists.elements(found, objects))
    assert told == ["Prop.m_refUnk0080 +0x80: Reference<void>"] and refused == [] and set(members) == {"Prop"} and set(views) <= {"Prop"}, "the classes' own alone"


def test_references_in_views():
    """One in what a pointer leads to is a member of the view of it, at the object's own offset, past what a class it is of has, and leads where those
    of its type do; the views and the classes get back what is theirs, and a view that holds none is left as it was."""
    s, g = {"steam-1.21": "0x5", "gog-1.21": "0x6"}, {"steam-1.21": "0x7", "gog-1.21": "0x8"}

    def five(off, cpp="void*", **more):
        return [*(ptr(off + d) for d in (0, 8, 0x10, 0x18)), ptr(off + 0x20, cpp, **more)]
    nested = {"name": "Unk0010View", "object": "Prop+0x10", "from": 0, "fields": [member(0, "m_fUnk0000", "float"), *five(8)]}
    below = {"name": "PropUnk0018View", "object": "Prop+0x18", "from": 0x40, "fields": [*five(0x40, "Npc*", points_to="Npc"), *five(0x80)],
             "views": {0xA0: {"name": "Unk00A0View"}}, "pointers": []}
    alone = {"name": "Unk0020View", "object": "Prop+0x20", "fields": [ptr(0)]}
    views = {"Prop": {0x10: nested, 0x18: {"name": "PropUnk0018View", "shared": True}, 0x20: alone}}
    members = {"Prop": [ptr(0x10), ptr(0x18), ptr(0x20), *five(0x80)]}
    refs = {("Prop", 0x80): s, ("Prop+0x10", 8): s, ("Prop+0x18", 0x40): s, ("Prop+0x18", 0x80): g, ("Prop+0x18", 8): s, ("Prop+0x30", 8): s}
    assert [name for name, _v in lists.beside(views, [below])] == ["PropUnk0018View", "Prop::Unk0010View", "Prop::Unk0020View"]
    told, refused = lists.with_references(members, views, [below], refs, {}, {})
    assert told == ["Prop.m_refUnk0080 +0x80: Reference<Npc>", "Prop::Unk0010View.m_refUnk0008 +0x8: Reference<Npc>",
                    "PropUnk0018View.m_refUnk0040 +0x40: Reference<Npc>", "PropUnk0018View.m_refUnk0080 +0x80: Reference<Unk00A0View>"] and refused == []
    assert says(nested["fields"]) == [(0, "float", "m_fUnk0000", 4), (8, "Reference<Npc>", "m_refUnk0008", 0x28)] and nested["fields"][1].cls == "Prop::Unk0010View"
    assert [m.offset for m in below["fields"]] == [0x40, 0x80] and below["views"] == {0x80: {"name": "Unk00A0View"}} and nested["views"] == {}
    assert set(members) == {"Prop"} == set(views) and says(members["Prop"])[3:] == [(0x80, "Reference<Npc>", "m_refUnk0080", 0x28)] and "views" not in alone
    nested["fields"] = five(8)
    told, _refused = lists.with_references({}, {"Prop": {0x10: nested}}, [], {("Prop+0x10", 8): g}, {}, {}, {tuple(sorted(g.items())): "Quest"})
    assert told == ["Prop::Unk0010View.m_refUnk0008 +0x8: Reference<Quest>"], "shown to be so on every build"


def test_a_shared_view_names_an_element():
    """`Prop::m_aUnk0020[i]`, or a member of it, in the list of what leads to the view."""
    refs = {"steam-1.21": "0x5", "gog-1.21": "0x6"}
    found = {("Prop", 0x20): grown(("Prop", 0x20), 0x28, {}, {0: refs}), ("Prop", 0x40): grown(("Prop", 0x40), 0x30, {}, {8: refs})}
    objects = {"Prop+0x20": obj(("Prop", 0x20)), "Prop+0x40": obj(("Prop", 0x40), x0=field())}
    common = {"name": "NpcUnk0010View", "pointers": ["Npc::m_pUnk0010"], "fields": [], "views": {}}
    members, views = {"Prop": [*four(0x20), *four(0x40)], "Npc": [ptr(0x10, cls="Npc"), *(ptr(x, cls="Npc") for x in (0x30, 0x38, 0x40, 0x48, 0x50))]}, {
        "Npc": {0x50: {"name": "NpcUnk0010View", "member": "", "shared": True, "fields": [], "touched": {}, "alias": None}}}
    all_of(members, found, objects, views=views, shared=[common], refs={("Npc", 0x30): refs})
    assert members["Prop"][0].cpp_type == "DynArray<Reference<NpcUnk0010View>>"
    assert common["pointers"] == ["Npc::m_pUnk0010", "Npc::m_refUnk0030", "Prop::m_aUnk0020[i]", "Prop::m_aUnk0040[i].m_refUnk0008"]


def test_the_records_a_list_holds():
    """Of any type, where nothing says more; of the type its own elements are read as on every build."""
    t = ("Prop", 0x20)
    record = field("pointer", 8, record={"type": None, "struct": "Record", "how": "getters are handed it", "at": BY, "setting": None})
    objects = {"Prop+0x20": obj(("Prop", 0x20), ("Prop", 0x40), ("Prop", 0x60), x0=record)}
    read = {"steam-1.21": {"A.B/B": "0x11"}, "gog-1.21": {"A.B/B": "0x12"}}
    found = {("Prop", 0x20): grown(t, 8), ("Prop", 0x40): grown(t, 8, **read), ("Prop", 0x60): grown(t, 8, **{**read, "gog-1.21": {}})}
    have = [*four(0x20), *four(0x40), *four(0x60)]
    all_of({"Prop": have}, found, objects, types=TYPED)
    assert [m.cpp_type for m in have] == ["DynArray<db::Record*>", "DynArray<db::A_B*>", "DynArray<db::Record*>"]
    assert have[1].evidence.endswith("; of an element, it leads to an A.B record: a getter of its settings is handed it, Steam 0x11, GOG 0x12")


class TYPED:
    struct = {"A.B/B": "A_B", "Quest/Quests": "Quest_Quests"}
    lowest = staticmethod(lambda keys: next(iter(keys)) if len(keys) == 1 else None)
    shared = staticmethod(lambda keys: None)


def test_which_pointers_are_elements():
    """recordtypes.mark types no record by another list's."""
    found = {("Prop", 0x20): grown(("Prop", 0x20), 8), ("Prop", 0x40): grown(("Prop", 0x40), 16), ("Prop", 0x60): grown(("Prop", 0x20), 8), ("Npc+0x8", 8): grown(("Npc+0x8", 8), 8)}
    objects = {"Prop+0x20": obj(("Prop", 0x20), ("Prop", 0x60)), "Prop+0x40": obj(("Prop", 0x40))}
    assert lists.pointers_in(found, objects) == {("Prop+0x20", 0)}


def test_a_header_declares_them():
    """An element's struct before its list, with its size; a shared one has a header that says which lists hold it, and names every struct it
    leads to; the class's header has all it needs."""
    refs = {"steam-1.21": "0x5", "gog-1.21": "0x6"}
    t, u = ("Prop", 0x20), ("Prop", 0x40)
    found = {t: grown(t, 0x40, {0x38: "Quest"}, {8: refs}), ("Npc", 0x10): grown(t, 0x40, {0x38: "Quest"}, {8: refs}), u: grown(u, 0x10), ("Prop+0x40", 8): grown(("Prop+0x40", 8), 8)}
    record = field("pointer", 8, record={"type": "A.B/B", "struct": "A_B", "how": "why", "at": BY, "setting": None})
    objects = {"Prop+0x20": obj(("Prop", 0x20), x0=field(), x30=record, x38=field("pointer", 8)), "Prop+0x40": obj(u, x0=field())}
    v = {"name": "PropUnk0060View", "shared": True, "fields": [], "touched": {}, "member": "m_pUnk0060", "alias": None}
    common = {**v, "pointers": ["Prop::m_pUnk0060"], "moved": {}, "views": {}, "object": "Prop+0x60"}
    members = {"Prop": [*four(0x20), *four(0x40), ptr(0x60), *(ptr(0x80 + d) for d in (0, 8, 0x10, 0x18, 0x20))], "Npc": four(0x10, cls="Npc")}
    views = {"Prop": {0x60: dict(v), 0xA0: {**v, "member": "m_pUnk00A0"}}}
    shared = [common]
    _out, refused, _views, _shared = all_of(members, found, objects, views=views, shared=shared, refs={("Prop", 0x80): refs})
    assert refused == ["Unk0040Entry+0x8, a list: the element ends at +0x10"]
    entry = emit_cpp.view_header(shared[1])
    assert "// What 2 lists hold (roadmap 3.18):\n//   Npc::m_aUnk0010, Prop::m_aUnk0020\nstruct NpcUnk0010Entry {\n" in entry
    assert "namespace db {\nstruct A_B;\n}" in entry and "\nclass Quest;\n" in entry and "\nstruct PropUnk0060View;\n" in entry
    assert "    Reference<PropUnk0060View> m_refUnk0008; " in entry and 'static_assert(sizeof(NpcUnk0010Entry) == 0x40, "NpcUnk0010Entry size");' in entry
    c = {"name": "Prop", "size": 0xB0, "parent": None, "abstract": False, "flags": 0}
    text = emit_cpp.class_header(c, None, range(0), None, members["Prop"], {}, {}, {}, views=views["Prop"], moved={0x34: "in the list", 0x5C: "moved"})
    assert '#include "sow/views/NpcUnk0010Entry.hpp"\n#include "sow/views/PropUnk0060View.hpp"\n' in text and "    DynArray<NpcUnk0010Entry> m_aUnk0020; " in text
    assert re.search(r"    struct Unk0040Entry \{\n        float m_fUnk0000;.*\n        uint8 _pad_0004\[0xC\];\n    \};\n    DynArray<Unk0040Entry> m_aUnk0040; ", text)
    assert "static_assert(sizeof(Prop::Unk0040Entry) == 0x10" in text and "static_assert(offsetof(Prop, m_aUnk0020) == 0x20" in text
    assert "in the list" not in text and "moved" in text


def test_a_header_has_what_an_element_leads_to():
    """A class of which nothing but a list's elements leads to a shared view."""
    refs, at = {"steam-1.21": "0x5", "gog-1.21": "0x6"}, ("Npc", 0x10)
    v = {"name": "PropUnk00A0View", "shared": True, "fields": [], "touched": {}, "member": "m_pUnk00A0", "alias": None}
    members = {"Prop": [ptr(0x80 + d) for d in (0, 8, 0x10, 0x18, 0x20)], "Npc": four(0x10, cls="Npc")}
    shared = [{**v, "pointers": ["Prop::m_pUnk00A0"], "moved": {}, "views": {}, "object": "Prop+0xa0"}]
    _out, refused, views, _shared = all_of(members, {at: grown(at, 0x30, (), {0: refs})}, {"Npc+0x10": obj(at, x28=field())}, views={"Prop": {0xA0: v}}, shared=shared,
                                           refs={("Prop", 0x80): refs})
    c = {"name": "Npc", "size": 0x30, "parent": None, "abstract": False, "flags": 0}
    text = emit_cpp.class_header(c, None, range(0), None, members["Npc"], {}, {}, {}, views=views["Npc"], moved={})
    assert refused == [] and '#include "sow/views/PropUnk00A0View.hpp"\n' in text and "        Reference<PropUnk00A0View> m_refUnk0000; " in text


def test_the_report():
    out = ["Prop.m_aUnk0020 +0x20: DynArray<uint32>", "Prop.m_aUnk0040 +0x40: DynArray<Quest*>", "Prop.m_aUnk0060 +0x60: DynArray<Bytes<0xC>>"]
    text = lists.report(out)
    assert "## Lists that grow (3)" in text and any("Of 1 what they hold is known." in x for x in text) and text[-3:] == [f"- {x}" for x in out] and lists.report([]) == []
