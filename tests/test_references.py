# SPDX-License-Identifier: MIT
"""The references to objects that may go in the engine's classes (sdkgen/references.py, roadmap 3.18 step 1)."""

import collections
import itertools
import json
import os
import re
import types

import pytest

from sdkgen import emit_cpp, pointed, references, savedptrs, savedwork
from sdkgen.builds import find_exe
from sdkgen.cppcheck import compile_check, find_vcvars
from sdkgen.facts import Member
from sdkgen.hierarchy import view
from sdkgen.pe import PEImage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]
BASE, KIND, OWN, OTHER, WHOLE = 0x10, 0x20, 0x30, 0x40, 0x50
SLOTS = {BASE: [1], KIND: [2, 100], OWN: [3, 100], OTHER: [4, 200], WHOLE: [5, 300, 301, 302]}
SIZE = {"Prop": 0x100, "Npc": 0x200}
S, G = {"steam": "0x64", "gog": "0x65"}, {"steam": None, "gog": None}


def slots(t):
    return SLOTS.get(t, [])


def owner(cls, off):
    return "Prop" if off < 0x100 else cls


def committed(build, name):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


def header(name):
    with open(os.path.join(ROOT, "include", "sow", *name.split("/")), encoding="utf-8") as f:
        return f.read()


def member(off, name, typ="ptr", cpp="void*", size=8, **more):
    return Member(cls="Prop", offset=off, name=name, type=typ, cpp_type=cpp, count=None, size=size, align=size,
                  **{"status": "MEASURED", "evidence": f"said of +{off:#x}", "source": "fields", **more})


def five(off, to="void*", name=None, **more):
    """What a reference is read as: a table, two links, its own address and the object's."""
    return [member(off, f"m_pTable{off:04X}", source="tables"), *(member(off + d, f"m_pUnk{off + d:04X}") for d in (8, 0x10, 0x18)),
            member(off + 0x20, name or f"m_pUnk{off + 0x20:04X}", cpp=to, **more)]


# -- one build -----------------------------------------------------------------------------------------
@pytest.mark.parametrize("tables, fn", [([BASE, KIND, OWN], 100), ([KIND], 100), ([BASE], None), ([], None), ([BASE, OWN, OTHER], None), ([0x999, OTHER], 200)])
def test_the_function_of_a_type(tables, fn):
    """The second of the tables that have one; none where only the common table lies there, or tables of two types."""
    assert references.typed(tables, slots) == fn


def test_the_tables_that_lie_in_references():
    assert references.tables_in([{"at": "A+0x0", "tables": ["0x10", "0x20"]}, {"at": "A+0x30"}, {"at": "B+0x0", "tables": ["0x10"]}]) == {0x10, 0x20}


def test_the_tables_of_a_known_type():
    """A table that has the function of a type which one beside a known table has is of a reference too, wherever it lies alone; not one of a type
    that no such place shows, or that two of one place leave open, nor one with no such function."""
    def kin(*stored, of=(BASE,)):
        return references.with_kin(frozenset(of), stored, slots)
    assert kin({BASE, KIND}, {OWN}) == {BASE, KIND, OWN} and kin({OWN}, {KIND}, of=(KIND,)) == {KIND, OWN}
    assert kin({KIND}, {OWN}) == kin({BASE, KIND, OTHER}, {OWN}, {OTHER}) == kin({BASE}, {0x999}) == kin() == {BASE}
    assert kin({BASE, KIND}, {OTHER}, {WHOLE}, {0x999}) == {BASE, KIND}


def test_the_places_in_the_classes():
    """One of whose tables lies in a reference, in the class whose part it is, with every table that functions of that class or those below
    store; one that lies past the end of the class its function runs on is not that class's."""
    held = {("Npc", 0x40): {BASE, OWN}, ("Prop", 0x40): {KIND}, ("Npc", 0x120): {OTHER, BASE}, ("Npc", 0x180): {WHOLE}, ("Npc", 0x1B0): {BASE},
            ("Prop", 0xD8): {BASE, KIND}, ("Prop", 0xE0): {BASE, KIND}, ("Npc", 0x1D8): {BASE, OWN, OTHER}}
    got = references.places(held, frozenset({BASE, KIND}), slots, owner, SIZE)
    assert got == [{"at": "Npc+0x120", "type": "0xc8", "tables": ["0x10", "0x40"]}, {"at": "Npc+0x1b0", "type": None, "tables": ["0x10"]},
                   {"at": "Npc+0x1d8", "type": None, "tables": ["0x10", "0x30", "0x40"]},
                   {"at": "Prop+0x40", "type": "0x64", "tables": ["0x10", "0x20", "0x30"]}, {"at": "Prop+0xd8", "type": "0x64", "tables": ["0x10", "0x20"]}]
    assert references.by_type(got) == {0x64: {("Prop", 0x60), ("Prop", 0xF8)}, 0xC8: {("Npc", 0x140)}} and [*references.by_type(got)] == [0x64, 0xC8]


def test_those_in_what_the_pointers_lead_to():
    """By the class whose part has the pointer, with every table stored there: at most one pointer away, at or past the object's beginning; nothing
    of a pointer that lies past its class's end, nor of what is no class."""
    images = {("Npc", (0x40, 8)): {BASE, KIND}, ("Prop", (0x40, 8)): {OWN, BASE}, ("Npc", (0x120, 0)): {OTHER, BASE}, ("Npc", (0x120, 0x28)): {BASE},
              ("Npc", (0x120, 0x60)): {WHOLE}, ("Npc", (0x120, -8)): {BASE}, ("Npc", (0x120,)): {BASE}, ("Npc", (0x120, 8, 8)): {BASE},
              ("Npc", (0x200, 8)): {BASE}, ("Npc", (-8, 8)): {BASE}, ("Gone", (8, 8)): {BASE}}
    got = {"known": types.SimpleNamespace(owner=owner, size=SIZE), "images": images}
    assert references.deeper(got, frozenset({BASE, KIND}), slots) == {
        ("Prop", (0x40, 8)): (100, {BASE, KIND, OWN}), ("Npc", (0x120, 0)): (200, {OTHER, BASE}), ("Npc", (0x120, 0x28)): (None, {BASE})}


def test_the_objects_they_lie_in():
    """Each is told once, in the object the pointers are known to lead to, by its type where every pointer says one; those in an element of a list
    are told there, and those of an object nothing is known of nowhere."""
    deep = {("Prop", (0x40, 8)): (100, {BASE, KIND}), ("Npc", (0x120, 8)): (100, {OWN}), ("Prop", (0x50, 8)): (200, {OTHER}), ("Npc", (0x130, 8)): (100, {KIND}),
            ("Prop", (0x60, 0)): (100, {KIND}), ("Prop", (0x70, 0)): (100, {KIND}), ("Prop", (0x80, 0x10)): (300, {BASE}), ("Prop", (0x80, 0x40)): (None, {BASE})}
    named = {("Prop", 0x40): "Prop+0x40", ("Npc", 0x120): "Prop+0x40", ("Prop", 0x50): "Prop+0x50", ("Npc", 0x130): "Prop+0x50", ("Prop", 0x60): "Prop+0x60",
             ("Prop", 0x80): "Npc"}
    got = references.behind(deep, lambda cls, p: (named[cls, p[0]], p[1]) if (cls, p[0]) in named else None, [{"at": "Prop+0x60"}, {"at": "Prop+0x40+0x8"}], {100: "Npc"})
    assert got == [{"at": "Npc+0x10", "type": "0x12c", "tables": ["0x10"]}, {"at": "Npc+0x40", "type": None, "tables": ["0x10"]},
                   {"at": "Prop+0x40+0x8", "type": "0x64", "tables": ["0x10", "0x20", "0x30"], "leads": "Npc"},
                   {"at": "Prop+0x50+0x8", "type": None, "tables": ["0x20", "0x40"]}]


# -- every build ---------------------------------------------------------------------------------------
def rows(**at):
    return [{"at": k.replace("_", "+0x"), "type": t, "tables": []} for k, t in at.items()]


def test_what_the_builds_agree_on():
    """A place that is one on both, of one type with the same places; its type may be unknown on both."""
    steam = rows(A_10="0x1", A_40="0x1", B_10="0x2", C_10=None, D_10="0x3", D_40=None, E_10="0x4")
    gog = rows(A_10="0x9", A_40="0x9", B_10="0x8", C_10=None, D_10="0x7", D_40="0x7", F_10="0x6")
    docs = {"steam": steam, "gog": gog}
    assert references.differ(docs) == ["D+0x10", "D+0x40", "E+0x10", "F+0x10"] and references.differ({}) == []
    assert references.agreed(docs) == {("A", 0x10): {"steam": "0x1", "gog": "0x9"}, ("A", 0x40): {"steam": "0x1", "gog": "0x9"},
                                       ("B", 0x10): {"steam": "0x2", "gog": "0x8"}, ("C", 0x10): {"steam": None, "gog": None}}


def test_a_reference_s_own_pointers_lead_to_no_object():
    """Those of its list and to itself; an object that something else leads to too stays, with that alone."""
    at = {("Prop", 0x10): S}
    objects = {"a": {"pointers": [("Prop", 0x18), ("Prop", 0x20)], "is": None}, "b": {"pointers": [("Prop", 0x28), ("Npc", 0x28)], "is": None},
               "c": {"pointers": [("Prop", 0x30)], "is": "Npc"}, "d": {"pointers": [("Prop", 0x38), ("Prop", 0x10)], "is": None}}
    assert references.led_to(objects, at) == {"b": {"pointers": [("Npc", 0x28)], "is": None}, "c": objects["c"], "d": {"pointers": [("Prop", 0x38)], "is": None}}


def test_an_object_is_led_to_by_every_reference_of_a_type():
    """Those no code of their class reads, too; of no known type, or with none that leads there, none."""
    refs = {("Prop", 0): S, ("Npc", 0x40): S, ("Prop", 0x40): S, ("Prop", 0x80): G, ("Prop", 0xC0): G, ("Npc", 0x90): {"steam": "0x9", "gog": "0xa"}}
    objects = {"a": {"pointers": [("Prop", 0x60)], "is": "Quest"}, "b": {"pointers": [("Prop", 0xA0)], "is": None}, "c": {"pointers": [("Zone", 8)], "is": None}}
    assert references.led_to(objects, refs) == {**objects, "a": {"pointers": [("Npc", 0x60), ("Prop", 0x20), ("Prop", 0x60)], "is": "Quest"}}


def test_the_objects_something_else_leads_to_as_well():
    """A reference in another object, or in an element of a list, of a type that a class's own is of; one of no known type says nothing."""
    own = {("Prop", 0): S, ("Prop", 0x40): G, ("Prop", 0x80): {"steam": "0x9", "gog": "0xa"}}
    objects = {"a": {"pointers": [("Npc", 8), ("Prop", 0x20)]}, "b": {"pointers": [("Prop", 0x60)]}, "c": {"pointers": [("Prop", 0xA0)]}, "d": {"pointers": [("Npc", 0x20)]}}
    assert references.led_elsewhere(objects, own, [dict(S), G]) == {"a"} and references.led_elsewhere(objects, own, []) == frozenset()


def test_the_class_the_others_are_shown_to_lead_to():
    """Of a type, where every build's references of it that lie behind pointers say one; of those a build says nothing of, or another class, none.
    A class's own reference says nothing here, and what no build says of takes nothing from what the others do."""
    def of(**at):
        return [{"at": k.replace("_", "+0x"), "type": t, "tables": [], **({"leads": c} if c else {})} for k, (t, c) in at.items()]
    steam = of(A_10=("0x1", "Npc"), A_40=("0x1", None), B_10=("0x2", "Npc"), B_40=("0x3", "Npc"), B_80=("0x4", None), C_10=(None, "Npc"), C_40=("0x5", "Npc"))
    gog = of(A_10=("0x9", "Npc"), A_40=("0x9", None), B_10=("0x8", "Quest"), B_40=("0x7", None), B_80=("0x6", None), C_10=(None, "Npc"))
    assert references.shown_to({"steam": steam, "gog": gog}) == {(("gog", "0x9"), ("steam", "0x1")): "Npc"}


# -- the headers ---------------------------------------------------------------------------------------
def test_the_class_a_type_leads_to():
    """By the object the classes' own references of it lead to, and by those behind pointers, on each build; where these say two, or an object is
    of no known class, none does. A pointer that is no reference's says nothing, nor does a reference of no known type."""
    own = {("Prop", 0): S, ("Prop", 0x40): {"steam": "0x9", "gog": "0xa"}, ("Prop", 0x80): G, ("Npc", 0): {"steam": "0xb", "gog": "0xc"}}
    objects = {"a": {"pointers": [("Npc", 0x90), ("Prop", 0x20)], "is": "Quest"}, "b": {"pointers": [("Prop", 0x60)], "is": None},
               "c": {"pointers": [("Prop", 0xA0)], "is": "Den"}, "d": {"pointers": [("Npc", 0x20)], "is": "Npc"}}
    shown = {(("gog", "0xc"), ("steam", "0xb")): "Den", (("gog", "0xe"), ("steam", "0xd")): "Orc", (("gog", None), ("steam", "0xf")): "Orc"}
    assert references.classes_of(objects, own, shown) == {("gog", "0x65"): "Quest", ("steam", "0x64"): "Quest", ("gog", "0xe"): "Orc", ("steam", "0xd"): "Orc",
                                                          ("steam", "0xf"): "Orc"}


def test_one_member_in_place_of_five():
    """What the pointer was declared to lead to is what the reference does; one no code reads leads where the others of its type do."""
    members = {"Prop": [member(0, "m_nUnk0000"), *five(8, "NPC*"), *five(0x30, "saved::Bag*"), *five(0x58)[:-1], *five(0x80, "NPC*")[:1],
                        *five(0xA8), member(0xD0, "m_nUnk00D0")]}
    refs = {("Prop", 8): S, ("Prop", 0x30): {"steam": "0x1", "gog": "0x2"}, ("Prop", 0x58): S, ("Prop", 0x80): G, ("Prop", 0xA8): {"steam": "0x3", "gog": "0x4"}}
    out, refused = references.declare(members, {}, [], refs)
    assert out == ["Prop.m_refUnk0008 +0x8: Reference<NPC>", "Prop.m_refUnk0030 +0x30: Reference<saved::Bag>", "Prop.m_refUnk0058 +0x58: Reference<NPC>",
                   "Prop.m_refUnk0080 +0x80: Reference<void>", "Prop.m_refUnk00A8 +0xA8: Reference<void>"] and refused == []
    ms = members["Prop"]
    assert [m.offset for m in ms] == [0, 8, 0x30, 0x58, 0x80, 0xA8, 0xD0] and {(m.size, m.align) for m in ms[1:-1]} == {(0x28, 8)}
    assert [m.type for m in ms[1:-1]] == ["ref:NPC", "ref:saved::Bag", "ref:NPC", "ref:void", "ref:void"]
    assert [m.points_to for m in ms] == [None, "NPC", None, "NPC", None, None, None]
    assert ms[1].evidence == "a reference: the table of one lies in it, its type's function Steam 0x64, GOG 0x65; what it leads to, at its +0x20: said of +0x28"
    assert ms[4].evidence == "a reference: the table of one lies in it"
    assert savedptrs.structs(ms) == ["namespace saved {", "struct Bag;", "}  // namespace saved", ""]


def test_two_of_one_type_that_lead_to_two_things():
    """What a third leads to is not known then."""
    members = {"Prop": [*five(0, "NPC*"), *five(0x28, "Quest*")]}
    refs = {("Prop", at): S for at in (0, 0x28, 0x50)}
    assert references.declare(members, {}, [], refs)[0][2] == "Prop.m_refUnk0050 +0x50: Reference<void>"


def test_what_the_others_of_a_type_say():
    """Of one whose own pointer is read and shows no object, what they lead to; nothing where the type is not known, nor of a record's; and a
    view declared in a class is of one member's."""
    ninth = {"steam": "0x9", "gog": "0xa"}
    members = {"Prop": [*five(0, "NPC*"), *five(0x28), *five(0x50, "NPC*"), *five(0x78)[:-1], *five(0xA0), *five(0xC8)[:-1], *five(0x100, "db::Record*")]}
    refs = {("Prop", 0): S, ("Prop", 0x28): S, ("Prop", 0x50): G, ("Prop", 0x78): G, ("Prop", 0xA0): ninth, ("Prop", 0xC8): ninth, ("Prop", 0x100): S}
    out, _refused = references.declare(members, {"Prop": {0xC0: {"name": "Unk00C0View"}}}, [], refs)
    assert [x.split(": ")[1] for x in out] == [f"Reference<{to}>" for to in ("NPC", "NPC", "NPC", "void", "Unk00C0View", "void", "void")]


def test_what_one_somewhere_else_is_shown_to_lead_to():
    """Those of the type lead there too where their own pointers show nothing; where one shows something else, which it is is not known. Of a type
    no reference here is of it says nothing."""
    members = {"Prop": [*five(0), *five(0x28)[:-1], *five(0x50, "NPC*"), *five(0x78)]}
    refs = {("Prop", 0): S, ("Prop", 0x28): S, ("Prop", 0x50): G, ("Prop", 0x78): G}
    leads = {tuple(sorted(S.items())): "Quest", tuple(sorted(G.items())): "Zone", (("gog", "0x1"), ("steam", "0x2")): "Prop"}
    out, _refused = references.declare(members, {}, [], refs, leads)
    assert [x.split(": ")[1] for x in out] == ["Reference<Quest>", "Reference<Quest>", "Reference<NPC>", "Reference<void>"]
    assert [m.points_to for m in members["Prop"]] == ["Quest", "Quest", "NPC", None]


def test_a_view_a_pointer_has_is_kept():
    members, views = {"Prop": [*five(0), *five(0x28, "NPC*")]}, {"Prop": {0x20: {"name": "Unk0020View"}}}
    assert references.declare(members, views, [], {("Prop", 0): S, ("Prop", 0x28): S})[0] == [
        "Prop.m_refUnk0000 +0x0: Reference<Unk0020View>", "Prop.m_refUnk0028 +0x28: Reference<NPC>"]


def test_a_view_that_several_share():
    """Each place of the type leads to it, one not read and one read as a number too, and the view names them as they are declared now."""
    members = {"Prop": [*five(0), *five(0x28)[:-1], *five(0x50, "uint64", "m_nRelativeObject", typ="uint64", source="")], "Npc": [member(0x120, "m_pUnk0120")]}
    v = {"name": "PropUnk0020View", "shared": True, "fields": [], "touched": {}}
    views = {"Prop": {0x20: {**v, "member": "m_pUnk0020", "alias": None}}, "Npc": {0x120: {**v, "member": "m_pUnk0120", "alias": None}}}
    shared = [{**v, "pointers": ["Npc::m_pUnk0120", "Prop::m_pUnk0020"]}, {**v, "name": "Other", "pointers": ["Npc::m_pUnk0010"]}]
    out, _refused = references.declare(members, views, shared, {("Prop", at): S for at in (0, 0x28, 0x50)})
    assert out == ["Prop.m_refUnk0000 +0x0: Reference<PropUnk0020View>", "Prop.m_refUnk0028 +0x28: Reference<PropUnk0020View>",
                   "Prop.m_pRelativeObject +0x70: PropUnk0020View*, in a reference"]
    assert {at: (x["name"], x["member"], x["shared"]) for at, x in views["Prop"].items()} == {
        at: ("PropUnk0020View", name, True) for at, name in ((0, "m_refUnk0000"), (0x28, "m_refUnk0028"), (0x70, "m_pRelativeObject"))}
    assert [m.points_to for m in members["Prop"]] == [None] * 4
    assert [x["pointers"] for x in shared] == [["Npc::m_pUnk0120", "Prop::m_pRelativeObject", "Prop::m_refUnk0000", "Prop::m_refUnk0028"], ["Npc::m_pUnk0010"]]


def test_an_object_of_a_class_and_one_of_a_class_below_it():
    """Two of one type say the same then: both lead to what is of the class below, which has a view of its own. A view of an object of no
    known class, or of another, is something else."""
    def said(base):
        members = {"Prop": [*five(0, "BaseClass*", points_to="BaseClass"), *five(0x28), *five(0x50)[:-1]]}
        views = {"Prop": {0x48: {"name": "PropUnk0048View", "shared": True, "member": "m_pUnk0048", "fields": [], "touched": {}, "alias": None}}}
        shared = [{"name": "PropUnk0048View", "base": base, "fields": [], "pointers": ["Prop::m_pUnk0048"]}]
        out, _refused = references.declare(members, views, shared, {("Prop", at): S for at in (0, 0x28, 0x50)})
        return [x.split(": ")[1] for x in out], shared[0]["pointers"], members["Prop"][0].points_to
    assert said("BaseClass") == (["Reference<PropUnk0048View>"] * 3, ["Prop::m_refUnk0000", "Prop::m_refUnk0028", "Prop::m_refUnk0050"], None)
    for other in (None, "Quest"):
        assert said(other) == (["Reference<BaseClass>", "Reference<PropUnk0048View>", "Reference<void>"], ["Prop::m_refUnk0028"], "BaseClass")


def test_a_class_is_more_than_a_view_of_it():
    """Accessors that reach an object's fields through the pointer name a view of it (pointees.py); where its class is known, that is what it leads to."""
    members, views = {"Prop": five(0x10, "Quest*", typ="ptr:Quest")}, {"Prop": {0x30: {"name": "Unk0030View"}}}
    assert references.declare(members, views, [], {("Prop", 0x10): S})[0] == ["Prop.m_refUnk0010 +0x10: Reference<Quest>"] and views == {"Prop": {}}


def test_a_view_goes_with_it():
    """The view of the object lies at the reference's own offset now; those of its list and itself go; another's stays."""
    members = {"Prop": [*five(0x10), *five(0x38), member(0x60, "m_pUnk0060")]}
    views = {"Prop": {at: {"name": f"Unk{at:04X}View"} for at in (0x10, 0x18, 0x20, 0x28, 0x30, 0x60)}}
    out, _refused = references.declare(members, views, [], {("Prop", 0x10): S, ("Prop", 0x38): S})
    assert out == ["Prop.m_refUnk0010 +0x10: Reference<Unk0030View>", "Prop.m_refUnk0038 +0x38: Reference<void>"], "a view of one member's is no other's"
    assert views == {"Prop": {0x10: {"name": "Unk0030View"}, 0x60: {"name": "Unk0060View"}}} and members["Prop"][0].points_to is None


@pytest.mark.parametrize("name, typ, cpp, said, to", [
    ("m_pTargetObject", "ptr", "BaseClass*", "m_pTargetObject", "BaseClass*"), ("m_nRelativeObject", "uint64", "uint64", "m_pRelativeObject", "void*"),
    ("m_pRow", "record:Record", "db::Record*", "m_pRow", "db::Record*"), ("m_pUnkind", "ptr", "NPC*", "m_pUnkind", "NPC*")])
def test_a_pointer_with_a_name_stays_one(name, typ, cpp, said, to):
    """What uses it goes on doing so; its proof and its status are its own, and what is before it is one member."""
    members = {"Prop": five(0x10, cpp, name, typ=typ, source="", proof=("lua:Prop.Get",), status="IN-GAME CONFIRMED")}
    (line,), _refused = references.declare(members, {}, [], {("Prop", 0x10): S})
    assert line == f"Prop.{said} +0x30: {to}, in a reference"
    link, one = members["Prop"]
    assert (link.offset, link.name, link.cpp_type, link.size, link.align, link.points_to) == (0x10, "m_refUnk0010", "ReferenceLink", 0x20, 8, None)
    assert link.evidence.endswith(f"; its pointer is {said}, which the game clears when the object goes") and link.derived and link.source == "fields"
    assert (one.offset, one.name, one.cpp_type, one.size) == (0x30, said, to, 8) and one.type == ("ptr" if typ == "uint64" else typ)
    assert one.proof == ("lua:Prop.Get",) and not one.derived and one.source == "" and one.status == "IN-GAME CONFIRMED"


@pytest.mark.parametrize("name, typ, cpp, to", [("m_Unk0030", "uint64", "uint64", "void"), ("m_pUnk0030", "ptr", "NPC*", "NPC")])
def test_one_named_by_its_offset_is_the_reference(name, typ, cpp, to):
    members = {"Prop": five(0x10, cpp, name, typ=typ)}
    assert references.declare(members, {}, [], {("Prop", 0x10): S})[0] == [f"Prop.m_refUnk0010 +0x10: Reference<{to}>"] and len(members["Prop"]) == 1


@pytest.mark.parametrize("other, typ, cpp, to", [("NPC*", "ptr", "NPC*", "NPC"), ("saved::Bag*", "saved:Bag", "saved::Bag*", None)])
def test_a_number_that_is_a_pointer(other, typ, cpp, to):
    """A script hands the pointer on as a number: it leads where the others of its type do."""
    members = {"Prop": [*five(0x10, "uint64", "m_nRelativeObject", typ="uint64", source=""), *five(0x38, other)]}
    out, _refused = references.declare(members, {}, [], {("Prop", 0x10): S, ("Prop", 0x38): S})
    one = members["Prop"][1]
    assert out[0] == f"Prop.m_pRelativeObject +0x30: {cpp}, in a reference" and (one.name, one.type, one.cpp_type, one.points_to) == ("m_pRelativeObject", typ, cpp, to)


def test_a_pointer_with_a_name_keeps_its_view():
    members, views = {"Prop": five(0x10, "void*", "m_pRow", source="")}, {"Prop": {0x18: {"name": "Unk0018View"}, 0x30: {"name": "Unk0030View"}}}
    assert references.declare(members, views, [], {("Prop", 0x10): S})[0] == ["Prop.m_pRow +0x30: Unk0030View*, in a reference"]
    assert views == {"Prop": {0x30: {"name": "Unk0030View"}}}


@pytest.mark.parametrize("wrong", [member(0xC, "m_nUnk000C"), member(0x34, "m_nUnk0034"), member(0x18, "m_fSpeed", "float", "float", 4),
                                   member(0x30, "m_nUnk0030", "uint32", "uint32", 4), member(0x18, "m_Unk0018", status="LEAD")])
def test_a_place_that_holds_something_else_is_none(wrong):
    """A member across its end, one with a name of its own, a pointer of four bytes."""
    have = [m for m in five(0x10) if m.end <= wrong.offset or wrong.end <= m.offset]
    members = {"Prop": sorted([*have, wrong], key=lambda m: m.offset)}
    before = list(members["Prop"])
    assert references.declare(members, {}, [], {("Prop", 0x10): S}) == ([], [f"Prop+0x10, a reference: {wrong.name} lies there"]) and members["Prop"] == before


def test_what_the_report_says():
    said = references.report(["Prop.m_refUnk0010 +0x10: Reference<NPC>", "Prop.m_pRow +0x80: NPC*, in a reference", "Prop.m_pRider +0xA8: void*, in a reference",
                              "Prop.m_refUnk0038 +0x38: Reference<void>"], {("Prop", 0x10): S, ("Prop", 0x38): G, ("Prop", 0x60): dict(S)})
    assert said[1] == "## References to objects that may go (4, of 1 types)" and " 2 say what that is." in said[3] and said[-1].startswith("- Prop.m_refUnk0038")
    assert references.report([], {}) == []


def test_a_class_s_header_declares_it():
    """Its view is declared before it, and the compiler's check of the view's fields after; what is only moved inside it is not told."""
    c = {"name": "Prop", "size": 0x40, "parent": None, "abstract": False, "flags": 0}
    ms = {"Prop": five(0x10)}
    views = {"Prop": {0x30: {"name": "Unk0030View", "member": "m_pUnk0030", "fields": [member(8, "m_fUnk0008", "float", "float", 4)], "touched": {}}}}
    references.declare(ms, views, [], {("Prop", 0x10): S})
    text = emit_cpp.class_header(c, None, range(0), None, ms["Prop"], {}, {}, {}, views=views["Prop"], moved={0x18: "only moved", 0x3C: "moved too"})
    assert text.index("struct Unk0030View : ObjectView {") < text.index("    Reference<Unk0030View> m_refUnk0010; ") < text.index("moved too")
    assert 'static_assert(offsetof(Prop::Unk0030View, m_fUnk0008) == 0x8' in text and 'static_assert(offsetof(Prop, m_refUnk0010) == 0x10' in text
    assert "only moved" not in text and "m_pUnk" not in text and "_pad_0038[0x8]" in text


# -- what is committed ---------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def data():
    """{build: pointers.json}."""
    return {b: committed(b, "pointers") for b in BUILDS}


def _of(doc):
    """{a pointer: the object it leads to} of a pointers.json."""
    return {at: o for o in doc["objects"].values() for at in o["pointers"]}


def test_the_classes_references(data):
    refs = references.agreed({b: d["references"] for b, d in data.items()})
    assert references.differ({b: d["references"] for b, d in data.items()}) == [] and len(refs) == 642
    for b, d in data.items():
        kinds = collections.Counter(r["type"] for r in d["references"])
        assert len(kinds) == 111 and [r["at"] for r in d["references"] if r["type"] is None] == ["CBehaviorVisualization+0x878", "LookAtTrigger+0x150"]
        assert sorted(kinds.values())[-3:] == [60, 63, 117]
        deep = [r for r in d["references"] if r["at"].count("+") > 1]
        assert (len(deep), len({r["at"].rpartition("+")[0] for r in deep}), sum("leads" in r for r in deep)) == (337, 83, 144), "those behind pointers"


def test_each_lies_in_one_class_s_part(data):
    """CONTROL: whole in the part its class adds, and no two over each other, there or in an object behind pointers: nothing in the search asks for
    either."""
    for b, d in data.items():
        classes = view({c["name"]: c for c in committed(b, "classes")["classes"]})
        where = collections.defaultdict(list)
        for r in d["references"]:
            cls, _plus, off = r["at"].rpartition("+")
            if cls in classes:
                lo, hi = classes[classes[cls]["parent"]]["size"] if classes[cls]["parent"] else 0, classes[cls]["size"]
                assert lo <= int(off, 16) and int(off, 16) + references.SIZE <= hi, r["at"]
            where[cls].append(int(off, 16))
        assert all(b - a >= references.SIZE for at in where.values() for a, b in itertools.pairwise(sorted(at)))


def test_a_type_leads_to_one_class(data):
    """The pointers of one type's references, whatever tables these have, lead to one object, and no proofs of its class disagree: those of
    references behind pointers are proofs of it too, and 16 types have such."""
    for d in data.values():
        of, objects = _of(d), collections.defaultdict(set)
        for r in d["references"]:
            cls, _plus, off = r["at"].rpartition("+")
            got = of.get(f"{cls}+{int(off, 16) + references.TARGET:#x}")
            if r["type"] and got is not None:
                objects[r["type"]].add(got["pointers"][0])
                assert "refused" not in got, r["at"]
        assert {len(v) for v in objects.values()} == {1}
        assert sum(o["is"] is not None and o["pointers"][0] in set().union(*objects.values()) for o in d["objects"].values()) >= 12


def test_control_the_saved_objects_references_lead_where_theirs_do():
    """FactionMemberProp's reference is of the type that a saved object's to a FactionMember is, and what it leads to is handed to the code of
    those; so Quest's to a SimEvent, and the classes' to a CCharacter and a Quest."""
    for b in BUILDS:
        saved = {r["type"]: r["to"] for r in committed(b, "savedwork")["references"] if "type" in r and "to" in r}
        pointers = committed(b, "pointers")
        held, of = {r["at"]: r["to"] for r in committed(b, "savedwork")["held"]}, _of(pointers)
        got = {}
        for r in pointers["references"]:
            cls, _plus, off = r["at"].rpartition("+")
            at = f"{cls}+{int(off, 16) + references.TARGET:#x}"
            if r["type"] in saved:
                got[r["at"]] = (saved[r["type"]], held.get(at) or (of.get(at) or {}).get("is") or r.get("leads"))
        assert collections.Counter(a for a, _b in got.values()) == {"CCharacter": 29, "Quest": 8, "FactionMember": 3, "SimEvent": 1}
        assert got["FactionMemberProp+0x380"] == ("FactionMember",) * 2 and got["Quest+0x1f0"] == ("SimEvent",) * 2 and got["CCharacter+0x2558"] == ("CCharacter",) * 2
        assert {k: v for k, v in got.items() if v[0] != v[1] and v[1] is not None} == {} and sum(b is None for _a, b in got.values()) == 10, "what no code reads"


@pytest.mark.parametrize("build", BUILDS)
def test_a_type_s_function_returns_0(build):
    """`xor eax, eax; ret`, 110 times: were the linker to fold functions, one would do for all."""
    exe, _why = find_exe(build)
    if exe is None:
        pytest.skip(f"needs {build}, which is not here")
    pe = PEImage(exe)
    types = {int(r["type"], 16) for r in committed(build, "pointers")["references"] if r["type"]}
    assert len(types) == 110 and {bytes(pe.read(t, 3)) for t in types} == {b"\x33\xC0\xC3"}


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
@pytest.mark.parametrize("to, compiles", [("sow::QuestTrigger*", True), ("sow::Quest*", False)])
def test_a_mod_follows_them(to, compiles):
    """CONTROL: a prop's reference is to a quest trigger, and to nothing else."""
    ok, out = compile_check(os.path.join(ROOT, "include"), f"""#include "sow/sow.hpp"
{to} Trigger(const sow::CombatProp* prop) {{ return prop->m_refUnk04B8; }}
sow::saved::SimEvent* Event(const sow::Quest* quest) {{ return quest->m_refUnk01F0.get(); }}
bool Noted(const sow::WorldNote* note, const sow::BaseClass* object) {{ return note->m_pTargetObject == object; }}
bool Carries(const sow::InventoryItem* item) {{ return item->m_refUnk0160 && item->m_refUnk0160->m_pUnk0010 != nullptr; }}
float Health(const sow::CCharacter* character) {{ return character->m_pCombat != nullptr ? character->m_pCombat->m_fHealth : 0.0f; }}
float FoeHealth(const sow::CPlayerObj* player) {{ return player->m_pUnk2FA0->m_refUnk01C8 ? player->m_pUnk2FA0->m_refUnk01C8->m_fHealth : 0.0f; }}
sow::saved::FactionMember* Who(const sow::CharacterSeverModel* model) {{ return model->m_pUnk0140->m_refUnk0050.get(); }}
int main() {{ return 0; }}
""")
    assert ok == compiles and (compiles or "C2440" in out), out[-2000:]


def test_the_headers_say_so():
    prop, note, saved = header("classes/CombatProp.hpp"), header("classes/WorldNote.hpp"), header("saved.hpp")
    assert re.search(r"^    Reference<QuestTrigger> m_refUnk04B8; +// \+0x4B8  a reference: the table of one lies in it", prop, re.M) and "class QuestTrigger;" in prop
    assert re.search(r"^    ReferenceLink m_refUnk0120; +// \+0x120  .*; its pointer is m_pTargetObject, .*\n    BaseClass\* m_pTargetObject; +// \+0x140  derived\n",
                     note, re.M)
    assert "struct Reference {" not in saved and "    Reference<FactionMember> m_refFactionMember;" in saved and "struct Reference {" in header("core.hpp")
    assert re.search(r"^    DynArray<Reference<StreamingStamp>> m_aUnk0258; .*; each: a reference to a StreamingStamp, as those of its type in the classes are; ", saved, re.M)
    assert re.search(r"^    DynArray<Reference<NPC>> m_aUnk0210; .* as those of its type", saved, re.M) and "class StreamingStamp;" in saved
    with open(os.path.join(ROOT, "data", BUILDS[0], "derived.md"), encoding="utf-8") as f:
        derived = f.read()
    assert "## References to objects that may go (639, of 110 types)" in derived and "- CCharacter.m_pCombat +0x26A8: CCharacterCombatView*, in a reference\n" in derived and "- Quest.m_refUnk01F0 +0x1F0: Reference<saved::SimEvent>\n" in derived
    assert "- CharacterSeverModel::Unk0140View.m_refUnk0050 +0x50: Reference<saved::FactionMember>\n" in derived, "in what a pointer leads to"
    assert "- NPC::Unk2CE8View.m_refUnk0540 +0x540: Reference<AINodePatrol>\n" in derived, "no class's own is of this type"
    assert "    DynArray<Reference<WorldUIFactionHierarchyUnk01E8View>> m_aUnk01F8; " in header("classes/WorldMap.hpp"), "what an element leads to as well"
    assert re.search(r"^        Reference<saved::FactionMember> m_refUnk0050; +// \+0x50  a reference: ", header("classes/CharacterSeverModel.hpp"), re.M)
