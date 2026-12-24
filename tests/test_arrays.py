# SPDX-License-Identifier: MIT
"""The arrays in place in the engine's objects (sdkgen/arrays.py, roadmap 3.18 step 2): each rule on made-up places and functions, then what
is committed."""

import collections
import json
import os
import re

import pytest

from sdkgen import arrays, catalog, emit_cpp, fields, pointed, references, savedptrs, savedwork
from sdkgen.arrays import Row
from sdkgen.cppcheck import compile_check, find_vcvars
from sdkgen.facts import Member
from sdkgen.flowgraph import FlowGraph
from sdkgen.hierarchy import view
from sdkgen.inplace import Builders, Indexers
from sdkgen.objwalk import ObjWalks, Reach
from test_inplace import EACH, ENTER, LEAVE, STOP
from test_setnames import made
from test_startup import RET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]
AT = {"steam-1.21": "0x1", "gog-1.21": "0x2"}


# -- what the walk notes -------------------------------------------------------------------------------
NTH = ["4883FA06", *STOP, "48C1E204", "488D440A08", RET]                 # 6 elements of 0x10 bytes, the first 8 past what it is handed
FNS = {"nth": NTH, "build": [*ENTER, *EACH, *LEAVE], "stops": ["C7410C01000000", RET], "each": ["C7410800000000", RET]}


def read(*body, **more):
    """What a function does with its first parameter's object: {path: {(use, width)}}."""
    reader, sym = made({**FNS, "main": ["53", "4883EC28", "488BD9", *body, "4883C428", "5B", RET], **more})
    w = ObjWalks(reader, FlowGraph(reader), indexed=Indexers(reader.pe), built=Builders(reader.pe))
    got = Reach(w, lambda c, _g: c).read(sym["main"], "C", lambda _c: 0x400)
    return {p: {(u, n) for u, n in uses if not u.startswith("set")} for (_c, p), uses in got.places.items()}


def test_an_index_is_the_first_element_s():
    """What is done to the element an indexer returns is done to the first, whatever the index, and the place it begins at has the length
    and the width the indexer says."""
    got = read("488D4B40", "8B5310", ("E8", "nth"), "8B480C", "C7400800000000")          # nth(&this->[0x40], this->[0x10])
    assert got[(0x48,)] == {("array 6", 0x10)} and (0x54,) in got and (0x50,) in got and (0x10,) in got
    assert not any(p[0] > 0x54 for p in got)


def test_an_array_behind_a_pointer():
    got = read("488B4B20", ("E8", "nth"), "8B480C")
    assert got[(0x20, 0x8)] == {("array 6", 0x10)} and (0x20, 0x14) in got


BUILT = ["488D8B00010000", "BA20000000", "41B803000000"]                 # (&this->[0x100], 0x20 bytes, 3 of them


def test_an_array_is_built():
    """The function MSVC builds one through, and the constructor it calls for each, which is handed the first."""
    got = read(*BUILT, ("4C8D0D", "each"), ("E8", "build"))
    assert got[(0x100,)] == {("array 3", 0x20)} and got[(0x108,)] and not any(p[0] > 0x108 for p in got)
    assert (0x100,) not in read(*BUILT, ("4C8D0D", "each"), ("E8", "each")), "a function that builds none"


@pytest.mark.parametrize("body", [
    ["488D8B00010000", "8B5310", "41B803000000"],                        # how wide an element is comes from the object
    ["488D8B00010000", "BA20000000", "448B4310"],                        # so does how many there are
    ["488D8B00010000", "BA20000000", "8B4310", "448D4003"],              # and 3 more than what it holds is no 3
    ["488D8B00010000", "BA20000000", "4533C0"]])                         # none
def test_an_array_of_a_length_not_known(body):
    assert not any(u.startswith("array") for uses in read(*body, ("4C8D0D", "each"), ("E8", "build")).values() for u, _w in uses)


def test_a_value_is_no_array():
    """Only an address in an object is one's start: not a number that an object holds, nor one that lies in the frame."""
    assert read("8B4B20", ("E8", "nth"), "8B480C") == {(0x20,): {("load", 4)}}
    assert read("488D4C2420", ("E8", "nth"), "8B480C") == {}


def test_a_length_is_no_use_in_doubt():
    """A place compared with a constant puts its neighbors' uses in doubt (a union's parts), but not how many elements an array has."""
    got = read("837B4405", "750C", "488D4B40", ("E8", "nth"), "8B480C")
    assert got[(0x48,)] == {("array 6", 0x10)} and got[(0x54,)] == {("load?", 4)}


# -- the arrays of one object ----------------------------------------------------------------------------
def says(**at):
    """{offset: uses}: `x40=(6, 0x10)` an array at +0x40, `x8=None` some other use of +8."""
    return {int(k[1:], 16): {("load", 4)} if v is None else {("array " + str(v[0]), v[1]), ("load", 4)} for k, v in at.items()}


def test_what_an_object_s_uses_say():
    assert arrays.said(says(x40=(6, 0x10), x8=None)) == [Row(0x40, 6, 0x10)] and arrays.said({}) == []
    assert Row(0x40, 6, 0x10).end == 0xA0 and [Row(0x40, 6, 0x10).first(o) for o in (0x3F, 0x40, 0x54, 0x9F, 0xA0)] == [0x3F, 0x40, 0x44, 0x4F, 0xA0]
    two = says(x40=(6, 0x10))
    two[0x40].add(("array 5", 0x10))
    assert arrays.said(two) == [], "of two lengths"
    two[0x40] = {("array 6", 0x10), ("array 6", 8)}
    assert arrays.said(two) == [], "of two widths"


def test_an_array_in_another():
    """One that lies in an element of another is in each: it is said of the first, once. One that lies across elements, or that begins in
    another and ends past it, is none, and neither is the other."""
    outer, inner = Row(0x40, 4, 0x30), Row(0x50, 2, 8)
    assert arrays.said(says(x40=(4, 0x30), x50=(2, 8))) == [outer, inner] == arrays.said(says(x40=(4, 0x30), x80=(2, 8), xB0=(2, 8)))
    assert arrays.within([outer, inner], 0x40 + 2 * 0x30 + 0x18) == 0x50 and arrays.within([outer, inner], 0x100) == 0x100
    assert arrays.said(says(x40=(4, 0x30), x60=(3, 8), x200=(2, 4))) == [Row(0x200, 2, 4)]
    assert arrays.said(says(x40=(4, 0x30), xF0=(4, 8))) == []
    assert arrays.said(says(x40=(4, 0x30), x30=(3, 8))) == [], "it begins before the other"


def test_places_are_the_first_element_s():
    """Of every class's and of what its pointers lead to: a pointer in any element is the first's, and an array behind it is found there. A
    place belongs to the class whose own part holds it, and so does its array."""
    w = {("load", 4): (9, 9)}
    row = {("array 4", 0x10): (5, 5)}
    got = {"places": {"Base": {(0x20,): dict(row), (0x38,): {("load", 4): (3, 4)}, (0x28,): dict(w), (0x34, 0x8): dict(row), (0x24, 0x1C): dict(w),
                              (0x34, 0x2C): {("load", 4): (2, 2)}}, "Child": {(0x80,): dict(w)}},
           "asked": {("Child", (0x38,)): {1}, ("Base", (0x28,)): {2}}, "handed": {("Base", (0x48, 0x18)): {(7, 0)}}, "through": {},
           "given": {("Child", (0x48,)): {(8, 0)}}, "images": {("Child", (0x48, 0x18)): {0xD}},
           "held": {("Base", 0x30): {0xA}, ("Base", 0x20): {0xB}, ("Child", 0x90): {0xC}}, "tables": {("Base", 0x50), ("Child", 0x90)}}
    arrays.fold(got, lambda cls, off: "Base" if off < 0x80 else cls)
    assert got["places"]["Base"] == {(0x20,): row, (0x28,): {("load", 4): (3, 4)}, (0x24, 0x8): row, (0x24, 0xC): {("load", 4): (2, 2)}} and got["places"]["Child"] == {(0x80,): w}
    assert got["asked"] == {("Child", (0x28,)): {1}, ("Base", (0x28,)): {2}} and got["handed"] == {("Base", (0x28, 0x18)): {(7, 0)}}
    assert got["given"] == {("Child", (0x28,)): {(8, 0)}} and got["images"] == {("Child", (0x28, 0x18)): {0xD}}
    assert got["held"] == {("Base", 0x20): {0xA, 0xB}, ("Child", 0x90): {0xC}} and got["tables"] == {("Base", 0x20), ("Child", 0x90)}


def test_the_places_of_one_object():
    where = {("load", 4): (9, 9)}
    assert arrays.onto_first({0x20: {("array 4", 0x10): (5, 5)}, 0x38: {("load", 4): (3, 4)}, 0x28: dict(where), 0x60: dict(where)}) == \
        {0x20: {("array 4", 0x10): (5, 5)}, 0x28: {("load", 4): (3, 4)}, 0x60: where}


def test_what_an_element_s_uses_prove():
    """How many there are says nothing of an element's own first field: neither its width nor its kind."""
    row = fields.decide({0x20: {("array 4", 0x10): (5, 5)}, 0x40: {("array 4", 4): (5, 5), ("float", 4): (6, 6)}})
    assert "why" in row[0x20] and (row[0x40]["width"], row[0x40]["kind"]) == (4, "float")


# -- every build -----------------------------------------------------------------------------------------
def doc(**classes):
    return {"classes": {name: [{"offset": f"{off:#x}", "why": "", "uses": [[f"array {n}", w, "0x1", at]]} for off, (n, w, at) in rows.items()] for name, rows in classes.items()}}


def test_what_the_builds_agree_on():
    a = doc(Prop={0x20: (4, 8, "0xA"), 0x80: (2, 4, "0xB")}, Npc={0x10: (3, 4, "0xC")})
    b = doc(Prop={0x20: (4, 8, "0xD"), 0x80: (3, 4, "0xE")})
    assert arrays.agreed({"steam-1.21": a, "gog-1.21": b}) == {"Prop": {Row(0x20, 4, 8): {"steam-1.21": "0xA", "gog-1.21": "0xD"}}} and arrays.agreed({}) == {}
    assert arrays.differ({"steam-1.21": a, "gog-1.21": b}) == ["Npc+0x10", "Prop+0x80"] == arrays.differ({"steam-1.21": b, "gog-1.21": a}) and arrays.differ({"a": a, "b": a}) == []


def test_two_builds_that_differ_do_not_agree():
    def cat(name, rows=(), behind=()):
        none = {"references": [], "lists": [], "objects": {}}
        return {"build": {"name": name}, "classes": [], "stats": {}, "fields": doc(A=dict(rows)), "pointers": {**none, **doc(**{"A+0x8": dict(behind)})}}
    row, other = {0x20: (4, 8, "0x1")}, {0x20: (5, 8, "0x1")}
    assert catalog.compare(cat("x", row, row), cat("y", row, row))["agree"]
    r = catalog.compare(cat("x", row), cat("y", other))
    assert not r["agree"] and r["arrays"] == ["A+0x20"] and "(roadmap 3.18) | 1 A+0x20 |" in catalog.compare_md(r)
    r = catalog.compare(cat("x", row, row), cat("y", row))
    assert not r["agree"] and r["arrays"] == ["A+0x8+0x20"]


# -- the headers -----------------------------------------------------------------------------------------
def member(off, name, typ="uint32", size=4, cpp=None, **more):
    return Member(cls="Prop", offset=off, name=name, type=typ, cpp_type=cpp or typ, count=None, size=size, align=size,
                  **{"status": "MEASURED", "evidence": f"said of +{off:#x}", "source": "fields", **more})


def names(members):
    return [(m.offset, m.cpp_type, m.name, m.count, m.size) for m in members]


def test_an_element_of_one_field():
    """A C++ array of it, one that says so; of nothing known, a number as wide."""
    have = [member(8, "m_nUnk0008"), member(0x20, "m_fUnk0020", "float"), member(0x24, "m_fUnk0024", "float"), member(0x30, "m_nUnk0030")]
    out, refused, renamed = arrays.declare("Prop", have, {}, {Row(0x20, 4, 4): AT, Row(0x40, 3, 8): AT})
    assert names(have) == [(8, "uint32", "m_nUnk0008", None, 4), (0x20, "float", "m_aUnk0020", 4, 0x10), (0x30, "uint32", "m_nUnk0030", None, 4),
                           (0x40, "uint64", "m_aUnk0040", 3, 0x18)]
    assert have[1].evidence == "4 of them: the code has them indexed or built, as at Steam 0x1, GOG 0x2; each: said of +0x20" and have[1].align == 4
    assert have[3].evidence.endswith("; each: nothing shows its kind") and have[3].align == 8 and refused == []
    assert out == ["Prop.m_aUnk0020 +0x20: float[4], 0x4 bytes each", "Prop.m_aUnk0040 +0x40: uint64[3], 0x8 bytes each"]
    assert renamed == {"Prop::m_fUnk0020": "Prop::m_aUnk0020"}


def test_an_element_of_several():
    """A struct of its own, as long as the element, each field at its place in it. What the other elements were read as goes, a table of one
    of them too; what lies before and after stays."""
    have = [member(0x1C, "m_nUnk001C"), member(0x20, "m_nUnk0020"), member(0x28, "m_fSpeed", "float", source=""), member(0x34, "m_nUnk0034"),
            member(0x40, "m_pTable0040", "ptr", 8, "void*", source="tables"), member(0x50, "m_nUnk0050")]
    views = {}
    out, refused, renamed = arrays.declare("Prop", have, views, {Row(0x20, 3, 0x10): AT}, {0x2C: "moved at once", 0x3C: "of another", 0x50: "past it"})
    assert names(have) == [(0x1C, "uint32", "m_nUnk001C", None, 4), (0x20, "Unk0020Entry", "m_aUnk0020", 3, 0x30), (0x50, "uint32", "m_nUnk0050", None, 4)]
    v = views[0x20]
    assert (v["name"], v["entry"], v["moved"]) == ("Unk0020Entry", 0x10, {0xC: "moved at once"}) and [m.cls for m in v["fields"]] == ["Prop::Unk0020Entry"] * 2
    assert names(v["fields"]) == [(0, "uint32", "m_nUnk0000", None, 4), (8, "float", "m_fSpeed", None, 4)] and have[1].type == "entry" and have[1].align == 4
    assert out == ["Prop.m_aUnk0020 +0x20: Unk0020Entry[3], 0x10 bytes each"] and refused == []
    assert renamed == {"Prop::m_nUnk0020": "Prop::Unk0020Entry::m_nUnk0000", "Prop::m_fSpeed": "Prop::Unk0020Entry::m_fSpeed"}


def test_one_field_of_a_wider_element():
    """It is no array of that field: the element has room for more. Nor is an element that is an array itself."""
    for m, stride in ((member(0x20, "m_nUnk0020"), 8), (Member(**{**vars(member(0x20, "m_nUnk0020")), "count": 2, "size": 8}), 8)):
        have, views = [m], {}
        arrays.declare("Prop", have, views, {Row(0x20, 3, stride): AT})
        assert have[0].cpp_type == "Unk0020Entry" and views[0x20]["entry"] == 8


@pytest.mark.parametrize("wrong, name", [
    (member(0x2E, "m_nUnk002E"), "m_nUnk002E"),                          # over an element's end
    (member(0x1E, "m_nUnk001E"), "m_nUnk001E"), (member(0x4E, "m_nUnk004E"), "m_nUnk004E"),
    (member(0x34, "m_fSpeed", "float", source=""), "m_fSpeed"),          # one with a name, in the second
    (member(0x24, "m_nUnk0024", status="LEAD"), "m_nUnk0024")])          # not declared, a comment
def test_what_lies_across_an_array(wrong, name):
    """The array is not declared, and is told; what is there stays as it was."""
    have = sorted([member(0x20, "m_nUnk0020", "uint16", 2), wrong], key=lambda m: m.offset)
    was, views = names(have), {0x20: {"name": "Unk0020View"}}
    out, refused, renamed = arrays.declare("Prop", have, views, {Row(0x20, 3, 0x10): AT})
    assert (out, renamed, names(have), views) == ([], {}, was, {0x20: {"name": "Unk0020View"}})
    assert refused == [f"Prop+0x20, 3 elements of 0x10 bytes: {name} lies across them"]


def test_what_an_element_s_pointers_lead_to():
    """Its view moves with a pointer into the struct, a reference's type with it, both named by their place there; that of another element's
    goes. A view several members share keeps its name."""
    have = [member(0x20, "m_pUnk0020", "ptr", 8, "void*"), member(0x28, "m_refUnk0028", "ref:Unk0048View", 0x28, "Reference<Unk0048View>"),
            member(0x50, "m_pUnk0050", "ptr", 8, "void*"), member(0x60, "m_pUnk0060", "ptr", 8, "void*")]
    here = {"name": "Unk0020View", "member": "m_pUnk0020", "fields": [], "touched": {}}
    ref, shared = {"name": "Unk0048View", "member": "m_refUnk0028", "fields": [], "touched": {}}, {"name": "NpcUnk0010View", "shared": True}
    views = {0x20: here, 0x28: ref, 0x50: shared, 0x60: dict(here), 0x100: dict(here)}
    arrays.declare("Prop", have, views, {Row(0x20, 2, 0x38): AT})
    v = views[0x20]
    assert set(views) == {0x20, 0x100} and [(off, x["name"], x.get("member")) for off, x in v["views"].items()] == \
        [(0, "Unk0000View", "m_pUnk0000"), (8, "Unk0028View", "m_refUnk0008"), (0x30, "NpcUnk0010View", None)]
    assert [(m.name, m.type, m.cpp_type) for m in v["fields"]] == [("m_pUnk0000", "ptr", "void*"), ("m_refUnk0008", "ref:Unk0028View", "Reference<Unk0028View>"),
                                                                 ("m_pUnk0030", "ptr", "void*")]
    assert here["name"] == "Unk0020View", "the caller's stays"


def test_an_array_of_pointers():
    """The first one's view stays, for each of them."""
    have, views = [member(0x20, "m_pUnk0020", "ptr", 8, "void*")], {0x20: {"name": "Unk0020View", "member": "m_pUnk0020", "fields": [], "touched": {}}, 0x28: {"name": "Unk0028View"}}
    arrays.declare("Prop", have, views, {Row(0x20, 4, 8): AT})
    assert names(have) == [(0x20, "void*", "m_aUnk0020", 4, 0x20)] and set(views) == {0x20} and (views[0x20]["name"], views[0x20]["member"]) == ("Unk0020View", "m_aUnk0020")


def test_an_array_in_an_element():
    """It is a member of the element's struct, and its own struct is nested in that, both named by their place there."""
    have, views = [member(0x28, "m_nUnk0028", "uint16", 2), member(0x2A, "m_nUnk002A", "uint16", 2)], {}
    arrays.declare("Prop", have, views, {Row(0x20, 2, 0x20): AT, Row(0x28, 3, 6): AT})
    assert names(have) == [(0x20, "Unk0020Entry", "m_aUnk0020", 2, 0x40)] and names(views[0x20]["fields"]) == [(8, "Unk0008Entry", "m_aUnk0008", 3, 18)]
    inner = views[0x20]["views"][8]
    assert inner["name"] == "Unk0008Entry" and names(inner["fields"]) == [(0, "uint16", "m_nUnk0000", None, 2), (2, "uint16", "m_nUnk0002", None, 2)]
    assert [m.name for m in arrays.every_field(have, views)] == ["m_aUnk0020", "m_aUnk0008", "m_nUnk0000", "m_nUnk0002"]
    assert [(m.name, len(vs)) for m, vs in arrays.in_place(have, views)] == [("m_aUnk0020", 1), ("m_aUnk0008", 1), ("m_nUnk0000", 0), ("m_nUnk0002", 0)]


def test_what_the_pointers_lead_to_has_arrays_too():
    """Each view's own, by the object it is of, but not what lies in the class it derives from; a shared view names its members as they are
    declared now."""
    members = {"Prop": [member(0x20, "m_pUnk0020", "ptr", 8, "void*"), member(0x40, "m_pUnk0040", "ptr", 8, "void*")]}
    own = {"name": "Unk0040View", "object": "Prop+0x40", "from": 0x10, "fields": [member(0x10, "m_fUnk0010", "float")], "touched": {}, "moved": {0x24: "only moved"}}
    common = {"name": "PropUnk0020View", "object": "Prop+0x20", "from": 0, "fields": [member(8, "m_nUnk0008", "uint16", 2)], "touched": {}, "pointers": ["Prop::m_pUnk0020", "Prop::m_pUnk0050"]}
    views = {"Prop": {0x40: own, 0x20: {"name": "PropUnk0020View", "shared": True}}}
    objects = {"Prop+0x40": {Row(0x10, 2, 4): AT, Row(8, 2, 4): AT, Row(0x20, 2, 8): AT}, "Prop+0x20": {Row(8, 4, 2): AT}, "Npc+0x8": {Row(0, 4, 2): AT}}
    out, refused = arrays.declare_all(members, views, [common], {"Prop": {Row(0x20, 2, 0x10): AT}, "Other": {Row(0, 2, 1): AT}}, objects, {"Prop": {0x28: "said"}})
    assert names(own["fields"]) == [(0x10, "float", "m_aUnk0010", 2, 8), (0x20, "uint64", "m_aUnk0020", 2, 0x10)] and names(common["fields"]) == [(8, "uint16", "m_aUnk0008", 4, 8)]
    assert common["pointers"] == ["Prop::Unk0020Entry::m_pUnk0000", "Prop::m_pUnk0050"] and views["Prop"][0x20]["moved"] == {8: "said"}
    assert [x.partition(":")[0] for x in out] == ["PropUnk0020View.m_aUnk0008 +0x8", "Prop", "Prop", "Other.m_aUnk0000 +0x0", "Prop.m_aUnk0020 +0x20"] and refused == []
    assert out[1:3] == ["Prop::Unk0040View.m_aUnk0010 +0x10: float[2], 0x4 bytes each", "Prop::Unk0040View.m_aUnk0020 +0x20: uint64[2], 0x8 bytes each"]
    here = {"name": "Unk0060View", "object": "Prop+0x60", "fields": [member(8, "m_refUnk0008", "ref:PropUnk0020View", 0x28, "Reference<PropUnk0020View>")], "touched": {}}
    common["pointers"] = ["Prop::Unk0060View::m_refUnk0008", "PropUnk0020View::m_pUnk0010"]
    common["fields"] = [member(0x10, "m_pUnk0010", "ptr", 8, "void*")]
    arrays.declare_all({}, {"Prop": {0x60: here}}, [common], {}, {"Prop+0x60": {Row(8, 2, 0x30): AT}, "Prop+0x20": {Row(0x10, 2, 8): AT}}, {})
    assert common["pointers"] == ["Prop::Unk0060View::Unk0008Entry::m_refUnk0000", "PropUnk0020View::m_aUnk0010"], "those of a view, too"
    assert "## Arrays in place (5)" in arrays.report(out) and arrays.report(out)[-1] == f"- {out[-1]}"


def test_a_view_shared_is_named_after_a_member_of_its_own():
    """Not after one in an array's element, where another leads there too."""
    objects = {"Ant+0x28": {"pointers": [("Ant", 0x28), ("Bee", 0x40)], "is": None, "fields": {}, "moved": {}, "whole": None}}
    ptr = {c: [Member(**{**vars(member(off, f"m_pUnk{off:04X}", "ptr", 8, "void*")), "cls": c})] for c, off in (("Ant", 0x28), ("Bee", 0x40))}
    named = {"Ant": {0x28: {"name": "Unk0028View", "member": "m_pUnk0028", "fields": [member(8, "m_nGold", source="")], "touched": {}}},
             "Bee": {0x40: {"name": "Unk0040View", "member": "m_pUnk0040", "fields": [member(8, "m_nGold", source="")], "touched": {}}}}
    assert pointed.views(objects, ptr, named, {})[1][0]["name"] == "AntUnk0028View"
    assert pointed.views(objects, ptr, named, {}, {"Ant": [Row(0x20, 2, 0x10)]})[1][0]["name"] == "BeeUnk0040View"
    assert pointed.views(objects, ptr, named, {}, {"Ant": [Row(0x30, 2, 0x10)]})[1][0]["name"] == "AntUnk0028View"


def test_a_class_s_header_declares_them():
    """An element's struct stands before its array, without a base, padded to its size; the compiler checks both. One nothing is known of
    says so."""
    c = {"name": "Prop", "size": 0xA0, "parent": None, "abstract": False, "flags": 0}
    have = [member(0x24, "m_fUnk0024", "float"), member(0x28, "m_pUnk0028", "ptr", 8, "void*")]
    views = {0x28: {"name": "Unk0028View", "member": "m_pUnk0028", "fields": [member(4, "m_eKind", "enum:EKind", 4, "EKind")], "touched": {}}}
    arrays.declare("Prop", have, views, {Row(0x20, 2, 0x18): AT, Row(0x60, 2, 0x10): AT, Row(0x80, 4, 4): AT}, {0x2C: "said"})
    text = emit_cpp.class_header(c, None, range(0), None, have, {}, {}, {}, views=views, moved={0x3C: "in the second", 0x90: "moved too"})
    assert "    struct Unk0020Entry {\n        uint8 _pad_0000[0x4];\n        float m_fUnk0004; " in text and "        struct Unk0008View : ObjectView {\n" in text
    assert "        Unk0008View* m_pUnk0008; " in text and "        uint8 _pad_0010[0x8];\n    };\n    Unk0020Entry m_aUnk0020[2]; " in text
    assert re.search(r"    struct Unk0060Entry \{\n        uint8 _pad_0000\[0x10\]; +// nothing shows what lies in it\n    \};", text) and "    uint32 m_aUnk0080[4]; " in text
    for check in ('sizeof(Prop::Unk0020Entry) == 0x18', 'offsetof(Prop::Unk0020Entry, m_pUnk0008) == 0x8', 'offsetof(Prop::Unk0020Entry::Unk0008View, m_eKind) == 0x4',
                  'offsetof(Prop, m_aUnk0020) == 0x20', 'sizeof(Prop::Unk0060Entry) == 0x10'):
        assert f"static_assert({check}, " in text, check
    assert "in the second" not in text and "moved too" in text and "enums.hpp" in text


# -- what is committed ------------------------------------------------------------------------------------
def committed(build, name):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def data():
    """{fields.json, pointers.json: {build: it}}."""
    return {n: {b: committed(b, n) for b in BUILDS} for n in ("fields", "pointers")}


def test_the_arrays_of_both_builds(data):
    """All alike."""
    got = {n: arrays.agreed(docs) for n, docs in data.items()}
    assert {n: arrays.differ(docs) for n, docs in data.items()} == {"fields": [], "pointers": []}
    assert {n: (sum(map(len, rows.values())), len(rows)) for n, rows in got.items()} == {"fields": (47, 32), "pointers": (52, 23)}
    assert {Row(0x120, 30, 0x18)} == set(got["fields"]["CombatListener"]) and {Row(0x2F50, 22, 0x18)} == set(got["fields"]["NPC"])


def test_control_each_lies_in_one_class_s_part(data):
    """Nothing in the search asks for it: whole in the part its class adds."""
    classes = view({c["name"]: c for c in committed(BUILDS[0], "classes")["classes"]})
    for cls, rows in arrays.agreed(data["fields"]).items():
        for r in rows:
            assert (classes[classes[cls]["parent"]]["size"] if classes[cls]["parent"] else 0) <= r.at and r.end <= classes[cls]["size"], cls


def test_control_the_saved_objects_have_the_same(data):
    """What the classes' pointers to an Inventory and an SMCStorage show is what the code of the saved objects does (savedwork.py), and the two
    more of an Inventory are the lists of equipment its save code names, as many."""
    docs = data["pointers"]
    work = {b: committed(b, "savedwork") for b in BUILDS}
    objects = references.led_to(pointed.together(docs), references.agreed({b: d["references"] for b, d in docs.items()}))
    same, rows = savedptrs.behind(objects, savedptrs.held(savedwork.agreed(work))), arrays.agreed(docs)
    found = {to: {r for n, t in same.items() if t == to for r in rows.get(n, ())} for to in ("Inventory", "SMCStorage")}
    theirs = collections.defaultdict(set)
    for r in work[BUILDS[0]]["arrays"]:
        cls, _plus, off = r["at"].partition("+")
        theirs[cls].add(Row(int(off, 16), r["count"], r["stride"]))
    assert found["Inventory"] - theirs["Inventory"] == {Row(0x4D0, 10, 0x18), Row(0x5C0, 15, 0x18)} and theirs["Inventory"] < found["Inventory"]
    assert found["SMCStorage"] - theirs["SMCStorage"] == {Row(0x28, 23, 8), Row(0x178, 17, 4)} and theirs["SMCStorage"] < found["SMCStorage"]
    with open(os.path.join(ROOT, "include", "sow", "saved.hpp"), encoding="utf-8") as f:
        text = f.read()
    assert "    EquipmentEntry m_aEquipment04D0[10];  // +0x4D0\n    EquipmentEntry m_aEquipment05C0[15];  // +0x5C0\n" in text


def test_the_headers_declare_them():
    def header(name):
        with open(os.path.join(ROOT, "include", "sow", "classes", f"{name}.hpp"), encoding="utf-8") as f:
            return f.read()
    listener, light = header("CombatListener"), header("LightController")
    assert "    DynArray<db::Record*> m_aUnk0120[30]; " in listener, "an array of lists that grow"
    assert "        Reference<LightBase> m_refUnk0000; " in light and "    Unk0120Entry m_aUnk0120[4]; " in light
    with open(os.path.join(ROOT, "data", BUILDS[0], "derived.md"), encoding="utf-8") as f:
        text = f.read()
    assert "## Arrays in place (76)" in text and "- NPC.m_aUnk2F50 +0x2F50: DynArray<Reference<AINodeSmartObjectUnk0278View>>[22], 0x18 bytes each\n" in text and "elements of 0x" not in text


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
@pytest.mark.parametrize("at, compiles", [("sow::LightBase*", True), ("sow::CCharacter*", False)])
def test_a_mod_walks_one(at, compiles):
    ok, out = compile_check(os.path.join(ROOT, "include"), f"""#include "sow/sow.hpp"
int Lit(const sow::LightController* lights) {{
    int n = 0;
    for (const sow::LightController::Unk0120Entry& Entry : lights->m_aUnk0120) {{ {at} light = Entry.m_refUnk0000; n += light != nullptr; }}
    return n;
}}
int main() {{ return 0; }}
""")
    assert ok == compiles and (compiles or "C2440" in out), out[-2000:]
