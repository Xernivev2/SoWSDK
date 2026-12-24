# SPDX-License-Identifier: MIT
"""What the classes' pointers point to (sdkgen/pointed.py, sdkgen/inner.py, roadmap 3.14): the objects in place read
through their own tables, which pointers lead to one kind of object, the class such an object is shown to be of, the
views the headers declare of the others, and the committed data of both builds. The walk: test_objwalk.py."""

import collections
import glob
import json
import os
import re
import types

import pytest

from sdkgen import emit_cpp, fields, pointed
from sdkgen.births import Made
from sdkgen.facts import Member
from sdkgen.growing import Found
from sdkgen.flowgraph import FlowGraph
from sdkgen.inner import Inner, tables_of
from sdkgen.objclass import ObjectClasses
from sdkgen.objwalk import IS, SAYS, Reach
from tests.test_objwalk import (CAST, DEEPER, DIES, FIVE, HANDS, HELPER, KEEPS, KEPT, LEADS, NEXT, OTHER, ROW, SECOND, STARTS, STORES, TAKES,
                                THIN, THIS, USESIS, _class, _reader)
from tests.test_objwalk import walks  # noqa: F401  (a fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = 0x3100                    # the address KEEPS stores at its object's +8


# -- what the walk says of an object and its fields -----------------------------------------------------
def test_what_a_fields_value_is_handed_to(walks):  # noqa: F811
    """A field's value handed on as it came, whole, names the function and the parameter; an address in the object, four
    bytes of it, or the object itself does not."""
    got = Reach(walks, lambda c, _g: c).read(HANDS, "C", lambda _c: 0x100)
    assert got.handed == {("C", (0x10,)): {(TAKES, 2)}}
    got = Reach(walks, lambda c, _g: c).read(LEADS, "C", lambda _c: 0x100)
    assert got.handed == {("C", (0x8, 0x10)): {(TAKES, 2)}}, "a pointer's own fields too, no further"


def test_how_far_a_function_uses_what_it_is_given(walks):  # noqa: F811
    """The last offset a function itself uses of the object it is given whole, by its parameter and the object's class;
    one it is given moved, or a part of it past the end, says nothing."""
    got = Reach(walks, lambda c, _g: c).read(THIS, "C", lambda _c: 0x220)
    assert got.whole[THIS, 0, "C"] == 0x210 and got.whole[HELPER, 0, "C"] == 0x80 and (0x1700, 0, "C") not in got.whole
    got = Reach(walks, lambda c, _g: c).read(HANDS, "C", lambda _c: 0x100)
    assert {k: v for k, v in got.whole.items()} == {(HANDS, 0, "C"): 0x18, (TAKES, 1, "C"): 0x20}
    for size, last in ((0x40, {(CAST, 0, "C"): 0x38}), (0x42, {(CAST, 0, "C"): 0x38}), (0x38, {})):
        assert Reach(walks, lambda c, _g: c).read(CAST, "C", lambda _c: size).whole == last, "DEEPER writes 4 bytes at +0x40"


def test_the_addresses_an_object_holds(walks):  # noqa: F811
    """An address in the image stored in the object, where it lies in it; one of the frame, or of the object, is none."""
    assert Reach(walks, lambda c, _g: c).read(KEEPS, "C", lambda _c: 0x100).images == {("C", (0x8,)): {TABLE}}
    assert Reach(walks, lambda c, _g: c).read(KEPT, "C", lambda _c: 0x100).images == {("C", (0x88,)): {TABLE}}


# -- the objects in place -------------------------------------------------------------------------------
def test_an_object_in_place_is_read_through_its_table(walks):  # noqa: F811
    """What the functions of a table do with their `this` is done to the object it is stored in: the union of theirs. Of an
    object whose class is not known nothing is taken from under a guard, but for one that says what it is not."""
    inner = Inner(walks, lambda t: {TABLE: [DEEPER, HELPER, DEEPER], 0x9000: [USESIS]}.get(t, []))
    got = inner.read(TABLE)
    assert {p: set(u) for p, u in got["places"].items()} == {
        (0xC,): {("load", 4)}, (0x40,): {("store", 4), ("set", 4)}, (0x80,): {("load", 4)}} and inner.read(TABLE) is got
    assert {p for p in inner.read(0x9000)["places"]} >= {(0x34,), (0x28,)} and (0x30,) not in inner.read(0x9000)["places"]
    from sdkgen.inner import unknown
    say, isa = (SAYS, (0, (), 0), 8, frozenset({5})), (IS, (0, (), 0), 0x9000)
    assert (unknown("C", []), unknown("C", [say + (False,)]), unknown("C", [say + (True,)]), unknown("C", [say + (False,), isa])) == \
        ("C", "C", None, None)


def test_the_tables_of_the_objects_in_place(walks):  # noqa: F811
    """A table stored past the object's start is an object's in place, and so is one that object's functions store in
    themselves; an address no table begins at is none. Two tables at one place are a class's and its base's where one is
    stored wherever the other is and code ties them; two that are not are a variant's storage, and neither is read. A place
    of one table alone, whose destructor no one saw, says nothing against its bases."""
    inner = Inner(walks, lambda t: {0xA0: [KEEPS, OTHER], 0xB0: [HELPER, OTHER], 0xC0: [HELPER], 0xD0: [KEEPS], 0xE0: [HELPER],
                                    TABLE: [DEEPER]}.get(t, []))
    assert inner.held({("C", (0x20,)): {0xA0, 0x7777}, ("C", (0,)): {0xB0}, ("C", (0x30, 0x8)): {0xB0}}) == \
        {("C", 0x20): {0xA0}, ("C", 0x28): {TABLE}}
    base = {("C", (0x20,)): {0xA0, 0xB0}, ("D", (0x40,)): {0xB0}}
    assert inner.held(base)["C", 0x20] == {0xA0, 0xB0}
    assert inner.held({**base, ("D", (0x60,)): {0xA0}})["C", 0x20] == {0xA0, 0xB0}
    apart = {**base, ("D", (0x60,)): {0xA0, 0xD0}}
    assert ("C", 0x20) in inner.held(apart) and ("C", 0x20) not in inner.held({**apart, ("D", (0x70,)): {0xB0, 0xE0}})
    assert inner.held({("C", (0x20,)): {0xA0, 0xC0}, ("D", (0x40,)): {0xC0}}) == {("C", 0x28): {TABLE}, ("D", 0x40): {0xC0}}
    assert inner.tables == {("C", 0x20), ("C", 0x28), ("D", 0x40)}, "a table's place, read or not"


def test_what_ties_two_tables(walks):  # noqa: F811
    """One's functions store the other where theirs lies, or both hold one function at one index; of the table of a
    second base (its entry goes back to the object's start and on), the function that gets the whole object does. Each is
    tied to one of the others, not to all."""
    inner = Inner(walks, lambda t: {0xA0: [STARTS], 0xB0: [SECOND], 0xC0: [HELPER, DEEPER], 0xD0: [OTHER, HELPER], 0xE0: [KEEPS],
                                    TABLE: [CAST, HELPER], 0x9000: [CAST], 0x9100: [STARTS]}.get(t, []))
    assert [inner.over(t) for t in (0xA0, 0xB0, 0xE0, 0xC0)] == [{TABLE}, {TABLE}, set(), set()]
    assert all(map(inner.one_line, ([0xA0, TABLE], [0xB0, TABLE], [0xD0, TABLE], [0xC0], [TABLE, 0x9100], [0xB0, TABLE, 0x9000], [0xA0, 0xB0, 0xD0, TABLE])))
    assert not any(map(inner.one_line, ([0xE0, TABLE], [0xC0, TABLE], [0xC0, 0xD0], [0xA0, 0xC0, TABLE], [0xA0, 0xB0])))


def test_which_functions_a_table_holds():
    """A class's table as the census read it; one only ever stored at an offset, walked from its address."""
    census = types.SimpleNamespace(tables={0x10: {"slots": [1, 2]}}, slots=lambda t: [3] if t == 0x20 else [])
    assert [tables_of(census)(t) for t in (0x10, 0x20, 0x30)] == [[1, 2], [3], []]


def test_what_lies_in_an_object_in_place_is_the_classs(walks, monkeypatch):  # noqa: F811
    """The table KEEPS stores at +8 holds DEEPER, which reads +0xC and writes +0x40 of its object: +0x14 and +0x48 of this
    one, of the class whose own part they lie in. What would lie past the class's end is told, and left out."""
    monkeypatch.setattr(fields, "own_blocks", lambda _r: walks._block)
    r = _reader()

    def read(size, slots):
        classes = [{**_class("Root", None, 0x40, (), 0x9100), "ctor_rva": None, "dtor_rva": None},
                   {**_class("Low", "Root", size, [KEEPS], 0x9200), "ctor_rva": None, "dtor_rva": None}]
        got = fields.places_of(r, FlowGraph(r), lambda t: t == DIES, classes, [], lambda t: slots if t == TABLE else [])
        return got, fields.read(got, classes, {})
    got, doc = read(0x80, [DEEPER])
    at = {c: {f["offset"] for f in fs} for c, fs in doc["classes"].items()}
    assert "0x14" in at["Root"] and "0x48" in at["Low"] and got["held"] == {("Low", 8): {TABLE}}
    assert (doc["in_place"], doc["spilled"]) == (1, [])
    assert "0x14" not in {f["offset"] for f in read(0x80, [])[1]["classes"]["Root"]}
    got, doc = read(0x80, [HELPER])
    assert doc["spilled"] == ["Low+0x8"] and got["spilled"] == [("Low", 8, (0x80,))]


def test_what_a_function_only_lua_names_uses(walks, monkeypatch):  # noqa: F811
    """The classes whose own part a function known by its Lua name alone uses, itself and through what it calls; of a class
    with no base, only from its ClassDef pointer on. A function of a table needs none."""
    monkeypatch.setattr(fields, "own_blocks", lambda _r: walks._block)
    classes = [{**_class(n, parent, size, slots, 0x9100 + size), "ctor_rva": None, "dtor_rva": None} for n, parent, size, slots in
               (("Root", None, 0x40, ()), ("Low", "Root", 0x100, [KEEPS]), ("Big", None, 0x120, [FIVE]))]
    methods = [{"name": n, "function": hex(f)} for n, f in (("Low::Far", HELPER), ("Low::Deep", CAST), ("Low::Near", NEXT), ("Big::Far", OTHER),
                                                            ("Big::Near", THIN), ("Low::Keeps", KEEPS))]
    r = _reader()
    got = fields.places_of(r, FlowGraph(r), lambda t: t == DIES, classes, methods, lambda t: [DEEPER] if t == TABLE else [])
    assert got["lua"] == {HELPER: {"Low"}, CAST: {"Root", "Low"}, NEXT: {"Root"}, OTHER: {"Big"}, THIN: set()}
    assert got["tables"] == {("Low", 8)}


# -- one member, one type --------------------------------------------------------------------------------
def _known():
    """Root (0xE8) > Mid (0x120) > Left, Right (0x200); Other (0x100)."""
    rows = [_class("Root", None, 0xE8, (), 0x9100), _class("Mid", "Root", 0x120, (), 0x9200), _class("Left", "Mid", 0x200, (FIVE,), 0x9300),
            _class("Right", "Mid", 0x200, (FIVE,), 0x9400), _class("Other", None, 0x100, (FIVE,), 0x9500)]
    return ObjectClasses(rows, {c["name"]: c["parent"] for c in rows}.get, None)


def test_which_members_are_one_member():
    """Objects in place with the same table are of one class, so what lies at one offset of theirs is one member, whoever
    holds them; the table is the one stored at the fewest places, a base's being stored wherever its class's is."""
    known, base, own = _known(), 0x50, 0x60
    held = {("Left", 0x130): {own, base}, ("Right", 0x140): {own, base}, ("Other", 0x10): {own, base}, ("Other", 0x60): {base},
            ("Left", 0x30): {own, base}, ("Other", 0xF0): {own, base}}
    assert pointed.table_of(held) == {at: base if at == ("Other", 0x60) else own for at in held}
    got = pointed.alike(held, lambda t: {own: {0x20}, base: {0x8}}[t], known.owner, known.size)
    twenty = {("Left", 0x150), ("Right", 0x160), ("Other", 0x30), ("Root", 0x50)}
    eight = {("Left", 0x138), ("Right", 0x148), ("Other", 0x18), ("Root", 0x38), ("Other", 0xF8)}
    groups = collections.defaultdict(set)
    for at, first in got.items():
        groups[first].add(at)
    assert sorted(groups.values(), key=len) == [{("Other", 0x68)}, twenty, eight], "+0x110 lies past Other's end"
    assert all(first == min(those) for first, those in groups.items())
    assert pointed.key(("Left", 0x150)) == "Left+0x150"
    more = pointed.alike(held, lambda t: {own: {0x20}, base: {0x8}}[t], known.owner, known.size, [{("Mid", 0x100), ("Other", 0x68)}, {("Left", 0x138), ("Left", 0x150)}])
    assert more == {**{at: ("Left", 0x138) for at in twenty | eight}, ("Mid", 0x100): ("Mid", 0x100), ("Other", 0x68): ("Mid", 0x100)}, "another rule's join them"


SLOTS = {0x70: [1], 0x71: [2, 0x500], 0x72: [3, 0x500], 0x73: [4, 0x501], 0x74: [5, 0x502], 0x75: [6, 0x503]}       # tables of references, by their functions: the common one's alone


def _uses(text):
    return {(u.split()[0], int(u.split()[1])): (0x1, 0x2) for u in text.split(", ")}


def _got(places, handed=None, asked=None, needs=None, held=None, inner=None, tables=(), lua=None, past=(), lists=None, images=None, made=None, one_type=()):
    """fields.places_of's result: places {"Left+130>10": "float 4"}, handed and asked by member."""
    out = {"places": collections.defaultdict(dict), "handed": {}, "asked": {}, "needs": needs or {}, "held": held or {}, "known": _known(), "made": made or {}, "one_type": list(one_type),
           "tables": set(tables), "lists": lists or {}, "images": images or {}, "lua": lua or {}, "past": {f: {} for f in past},
           "inner": types.SimpleNamespace(read=lambda t: {"places": {(o,): {} for o in (inner or {}).get(t, ())}}, slots=lambda t: SLOTS.get(t, []))}
    for at, text in places.items():
        cls, _plus, path = at.partition("+")
        out["places"][cls][tuple(int(x, 16) for x in path.split(">"))] = _uses(text)
    for name, those in (("handed", handed), ("asked", asked)):
        for at, what in (those or {}).items():
            cls, _plus, path = at.partition("+")
            out[name][cls, tuple(int(x, 16) for x in path.split(">"))] = what
    return out


METHODS = {0x10: {"Left", "Right"}, 0x11: {"Right"}, 0x12: {"Left"}, 0x13: {"Root", "Other"}, 0x14: {"Root"}}


def test_the_class_an_object_is_shown_to_be():
    """A method called on the pointer, not one it is only given to; a function that uses a class's own part of what it is
    given there, one class's alone; for a class with no base one that reaches its ClassDef pointer; the classes it is asked
    for, whose lines end in one class. A method only Lua names shows its class where it uses that class's own part (its
    base may own it), and a function handed an object too small for it none."""
    def shown(handed=(), asked=(), lua=None, past=(), **needs):
        got = _got({}, {"Left+130": set(handed)}, {"Left+130": set(asked)}, {(0x20, 1): needs} if needs else {}, lua=lua, past=past)
        return dict(pointed.shown(("Left", 0x130), got, METHODS))
    assert shown([(0x10, 0)]) == {"Mid": {("method", 0x10, 0)}} and shown([(0x10, 1)]) == {} and shown([(0x13, 0)]) == {}
    assert shown([(0x11, 0), (0x10, 0)]) == {"Mid": {("method", 0x10, 0)}, "Right": {("method", 0x11, 0)}}
    assert shown([(0x20, 1)], Mid=0x100) == {"Mid": {("uses", 0x20, 1)}} and shown([(0x20, 0)], Mid=0x100) == {}
    assert shown([(0x20, 1)], Mid=0x100, Other=0x90) == {}, "given objects of two classes"
    assert shown([(0x20, 1)], past=[0x20], Mid=0x100) == {} and shown([(0x20, 1)], past=[0x21], Mid=0x100) != {}
    assert shown([(0x12, 0)], lua={0x12: {"Mid", "Root"}}) == {} and shown([(0x12, 0)], lua={0x12: {"Mid", "Left"}}) == {"Left": {("method", 0x12, 0)}}
    assert shown([(0x20, 1)], Root=0x78) == {"Root": {("uses", 0x20, 1)}} and shown([(0x20, 1)], Root=0x77) == {}
    assert shown(asked=[0x9300, 0x9200]) == {"Root": {("asked", 0, 0)}} == shown(asked=[0x9100])
    assert shown(asked=[0x9300, 0x9500]) == {} == shown(asked=[0x9300, 0x7777]) == shown()


def test_the_proofs_lie_on_one_line():
    """The class below all the others is the object's; two of which neither is above the other prove none."""
    line = _known().line
    assert (pointed.nearest(["Root", "Right", "Mid"], line), pointed.nearest(["Mid"], line)) == ("Right", "Mid")
    assert pointed.nearest(["Left", "Right"], line) is pointed.nearest(["Left", "Other"], line) is pointed.nearest([], line) is None


def test_what_speaks_against_a_class():
    """Another width, another kind or the other sign than the class's own functions show; a kind only one shows does not,
    nor does a byte only ever 0 or 1 used as a number."""
    def row(width, kind=None, signed=None):
        return {"width": width, "kind": kind, "signed": signed}
    own = {0: row(8, "pointer"), 8: row(4, "float"), 0xC: row(4, "integer", True), 0x10: row(1, "flag"), 0x14: row(4)}
    assert pointed.against({0: row(8, "pointer"), 8: row(4), 0xC: row(4, "integer"), 0x10: row(1, "integer"), 0x14: row(4, "float"),
                            0x18: row(4)}, own) == []
    assert pointed.against({0x14: row(8), 8: row(4, "integer"), 0xC: row(4, "integer", False), 0: row(8, "pointer")}, own) == [0x8, 0xC, 0x14]


def test_what_the_pointers_point_to():
    """The pointers of one type are one kind of object, named by the first of them: what is done with it through any of them,
    and the class any proves it to be. What is done with an object of a class is done to the class, in the part of it that
    holds the offset; what lies before it or past its end is not. Where a table lies, no pointer to an object does."""
    held = {("Left", 0x130): {0x60}, ("Other", 0x10): {0x60}}
    got = _got({"Left+150": "load 8", "Left+150>100": "float 4", "Other+30>100": "store 4", "Other+30>104": "signed 4", "Other+30>20": "load 8",
                "Other+30>200": "load 4", "Left+150>-8": "load 8", "Mid+100": "float 4", "Right+180>8": "load 4", "Mid+11c": "load 4",
                "Other+30>11c": "load 8"},
               {"Other+30": {(0x10, 0)}, "Right+190": {(0x30, 2)}}, held=held, inner={0x60: {0x20}}, tables=[("Right", 0x1A0)])
    got["places"]["Right"].update({(0x1A0, 8): _uses("load 8"), (0, 8): _uses("load 8")})
    doc, also = pointed.read(got, METHODS)
    assert doc["objects"] == {
        "Left+0x150": {"pointers": ["Left+0x150", "Other+0x30"], "is": "Mid", "by": [["method", "0x10", 0]], "alike": 1},
        "Right+0x180": {"pointers": ["Right+0x180"], "is": None, "by": []}}, "one only handed on is no object"
    assert {r["offset"]: r.get("kind") for r in doc["classes"]["Left+0x150"] if "why" not in r} == {
        "0x100": "float", "0x104": "integer", "0x200": None}
    assert {c: {hex(o): sorted(u) for o, u in v.items()} for c, v in also.items()} == {
        "Mid": {"0x100": [("float", 4), ("store", 4)], "0x104": [("signed", 4)]}, "Root": {"0x20": [("load", 8)]}}
    assert fields.read({**got, "past": {}, "walks": {}, "spilled": []}, [{"name": "Mid"}], also)["classes"]["Mid"][0]["uses"] == \
        [["float", 4, "0x1", "0x2"], ["store", 4, "0x1", "0x2"]]


def test_references_of_one_type_lead_to_one_object():
    """Whatever tables they have (references.py), the common one or not: one's class is the other's, and what is done through both is one object's."""
    held = {("Left", 0x130): {0x70, 0x71}, ("Other", 0x10): {0x72}, ("Right", 0x150): {0x70, 0x73}}
    uses = {"Left+150>8": "float 4", "Other+30>10": "load 4", "Right+170>8": "load 4"}
    doc, _also = pointed.read(_got(uses, {"Other+30": {(0x10, 0)}}, held=held, inner=dict.fromkeys(SLOTS, ())), METHODS, frozenset({0x70}))
    assert {n: (o["pointers"], o["is"]) for n, o in doc["objects"].items()} == {
        "Left+0x150": (["Left+0x150", "Other+0x30"], "Mid"), "Right+0x170": (["Right+0x170"], None)}
    assert doc["references"] == [{"at": "Left+0x130", "type": "0x500", "tables": ["0x70", "0x71"]}, {"at": "Other+0x10", "type": "0x500", "tables": ["0x72"]},
                                 {"at": "Right+0x150", "type": "0x501", "tables": ["0x70", "0x73"]}]
    assert pointed.read(_got(uses, held=held, inner=dict.fromkeys(SLOTS, ())), METHODS)[0]["references"] == []


def test_references_in_what_the_pointers_lead_to():
    """What code does with the object of one is said of its type, so of the classes' references of the type, and theirs of it; each is told in the
    object it lies in, in the part of its class where it is of one. What a class's own functions show there is told once."""
    held = {("Left", 0x130): {0x70, 0x71}, ("Right", 0x150): {0x70, 0x73}, ("Mid", 0xF0): {0x70}}
    images = {("Other", (0x30, 0x40)): {0x70, 0x71}, ("Other", (0x40, 0x80)): {0x70, 0x73}, ("Other", (0x40, 0xF0)): {0x72}, ("Other", (0x50, 8)): {0x70, 0x71},
              ("Other", (0x30, 0x80)): {0x74}, ("Other", (0x50, 0x30)): {0x70, 0x74}, ("Other", (0x30, 0xB0)): {0x70, 0x75}, ("Other", (0x30, 0xE0)): {0x70}}
    uses = {"Left+150>8": "float 4", "Other+30>8": "load 4", "Right+170>8": "load 4"}
    handed = {"Other+30>60": {(0x11, 0)}, "Other+40": {(0x10, 0)}, "Right+170": {(0x13, 0), (0x14, 0)}, "Other+30>a0": {(0x12, 0)}, "Other+30>d0": {(0x11, 0), (0x12, 0)},
              "Other+30>100": {(0x11, 0)}}

    def read(**more):
        return pointed.read(_got(uses, {**handed, **more.get("handed", {})}, held=held, inner=dict.fromkeys(SLOTS, ()), images=images), METHODS, frozenset({0x70}))[0]
    doc = read()
    assert {n: o["is"] for n, o in doc["objects"].items()} == {"Left+0x150": "Right", "Right+0x170": "Root", "Other+0x30": None, "Other+0x40": "Mid"}
    assert [(r["at"], r["type"], r.get("leads")) for r in doc["references"]] == [
        ("Left+0x130", "0x500", None), ("Mid+0xf0", None, None), ("Right+0x150", "0x501", None), ("Other+0x30+0x40", "0x500", "Right"),
        ("Other+0x30+0x80", "0x502", "Left"), ("Other+0x30+0xb0", "0x503", None), ("Other+0x30+0xe0", None, None), ("Root+0x80", "0x501", "Root")]
    doc = read(handed={"Left+150": {(0x12, 0)}})
    assert (doc["objects"]["Left+0x150"]["is"], doc["objects"]["Left+0x150"]["refused"]) == (None, "shown to be of classes on no one line: Left, Right")
    assert [r["at"] for r in doc["references"] if "leads" in r] == ["Other+0x30+0x80", "Root+0x80"], "what the classes' own contradict is not said"


def test_what_the_lists_hold():
    """The first elements of lists of one type are one object's, and what their pointers are shown to lead to is said of the type; a list
    in an object of a class, reached through a pointer, lies in the class."""
    lists = {("Left", (0x130,)): Found(1, 16, 1), ("Other", (0x10,)): Found(1, 16, 1), ("Other", (0x40, 0x100)): Found(1, 16, 1), ("Other", (0x40, 0x130)): Found(2, 8, 2),
             ("Other", (0x50, 8)): Found(3, 8, 3), ("Other", (0x58, 8)): Found(3, 8, 3), ("Other", (0x50, 8, 0x10)): Found(3, 8, 3)}
    got = _got({"Left+130>8": "float 4", "Other+10>0": "load 8", "Other+50>20": "float 4", "Other+30>8": "load 4"}, {"Other+10>0": {(0x11, 0)}, "Other+40": {(0x10, 0)}}, lists=lists)
    doc, _also = pointed.read(got, METHODS)
    assert {n: o["pointers"] for n, o in doc["objects"].items()} == {
        "Left+0x130": ["Left+0x130", "Other+0x10"], "Other+0x30": ["Other+0x30"], "Other+0x40": ["Other+0x40"], "Other+0x50": ["Other+0x50"]}
    assert [(r["at"], r["size"], r["leads"]) for r in doc["lists"]] == [
        ("Left+0x130", 16, {"0x0": "Right"}), ("Mid+0x100", 16, {"0x0": "Right"}), ("Other+0x10", 16, {"0x0": "Right"}), ("Other+0x40+0x130", 8, {}),
        ("Other+0x50+0x8", 8, {})], "one past the class's end is of the object's own, and one behind a pointer nothing is known of is left out"
    assert "| Lists that grow (roadmap 3.18) | 5, of 3 types |" in pointed.report_lines(doc)


def test_a_class_the_uses_speak_against():
    """Proofs of two classes on no one line, and one whose own fields are not what the pointers' uses say, prove none, and
    the document says why; what is done through such a pointer is done to no class."""
    doc, also = pointed.read(_got({"Other+30>8": "load 4"}, {"Other+30": {(0x11, 0), (0x12, 0)}}), METHODS)
    assert doc["objects"]["Other+0x30"] == {"pointers": ["Other+0x30"], "is": None, "by": [],
                                            "refused": "shown to be of classes on no one line: Left, Right"} and also == {}
    doc, also = pointed.read(_got({"Other+30>100": "signed 4", "Mid+100": "float 4"}, {"Other+30": {(0x10, 0)}}), METHODS)
    assert doc["objects"]["Other+0x30"] == {"pointers": ["Other+0x30"], "is": None, "by": [],
                                            "refused": "shown to be a Mid, whose fields are others at 0x100"} and also == {}


# -- what every build proves ----------------------------------------------------------------------------
def _doc(is_="Mid", by=(("method", "0x10", 0),), pointers=("Left+0x150",), use="float", **more):
    rows = [{"offset": "0x8", "width": 4, "kind": use, "signed": None, "uses": [[use, 4, "0x1", "0x2"]]},
            {"offset": "0x10", "why": "", "uses": [["load", 8, "0x1", "0x3"]]}]
    return {"references": [], "lists": [], "objects": {pointers[0]: {"pointers": list(pointers), "is": is_, "by": [list(x) for x in by], "alike": 1}, **more},
            "classes": {pointers[0]: rows}}


def test_what_the_builds_say_of_an_object():
    """A class only where every build proves it, by the strongest proof any has and each build's function of that kind; an
    object of other pointers on another build is left out; its fields as a class's (fields.agreed, fields.leads)."""
    both = _doc(by=(("uses", "0x5", 1), ("method", "0x10", 0)))
    got = pointed.together({"gog-1": _doc(by=(("uses", "0x6", 1),)), "steam-1": both})["Left+0x150"]
    assert (got["pointers"], got["is"], got["by"]) == ([("Left", 0x150)], "Mid", ("method", {"steam-1": "0x10", "gog-1": None}))
    assert got["fields"][8]["kind"] == "float" and got["moved"] == {
        0x10: "8 bytes moved at once, one field or several: read, Steam 0x3, GOG 0x3"}
    assert pointed.why_is(got) == "a Mid: its method is called on it, Steam 0x10"
    assert pointed.why_is({"is": "Other", "by": ("uses", {"steam-1": "0x5", "gog-1": "0x6"})}) == \
        "an Other: a function it is handed to uses that class's own part, Steam 0x5, GOG 0x6"
    assert pointed.why_is({"is": "Root", "by": ("asked", {"steam-1": "0x0", "gog-1": "0x0"})}) == "a Root: code asks the object for its class"
    got = pointed.together({"steam-1": both, "gog-1": _doc(is_=None, by=())})["Left+0x150"]
    assert (got["is"], got["by"], got["fields"][8]["kind"]) == (None, None, "float")
    assert pointed.together({"steam-1": both, "gog-1": _doc(pointers=("Left+0x150", "Other+0x30"))}) == {}


def test_pointers_to_one_constructors_objects():
    """They are of one type (births.py), whoever holds them."""
    def read(*one_type):
        return {n: o["pointers"] for n, o in pointed.read(_got({"Left+150>8": "float 4", "Other+30>10": "float 4"}, one_type=one_type), METHODS)[0]["objects"].items()}
    assert read() == {"Left+0x150": ["Left+0x150"], "Other+0x30": ["Other+0x30"]}
    assert read({("Left", 0x150), ("Other", 0x30)}) == {"Left+0x150": ["Left+0x150", "Other+0x30"]}


def test_how_long_an_object_is():
    """As long as what the game builds for its pointers (births.py), where every build says one length; and what builds it on each."""
    held = {("Left", 0x130): {0x60}, ("Other", 0x10): {0x60}}
    a, b = Made(0x40, 0x7, ((0x5, 0x6),)), Made(0x48, 0x7, ((0x5, 0x6),))

    def read(**made):
        got = _got({"Left+150>8": "float 4", "Other+30>8": "float 4"}, held=held, inner={0x60: {0x20}}, made={(k, {"Left": 0x150, "Other": 0x30}[k]): v for k, v in made.items()})
        o = pointed.read(got, METHODS)[0]["objects"]["Left+0x150"]
        return o.get("size"), o.get("built")
    assert read(Left=a) == read(Other=a) == read(Left=a, Other=a) == ("0x40", "0x7") and read(Other=a._replace(by=None)) == ("0x40", "0x5")
    assert read() == read(Left=a, Other=b) == read(Left=None) == read(Left=a._replace(size=None)) == (None, None)

    def doc(size=None, by="0x7"):
        d = _doc()
        d["objects"]["Left+0x150"].update({"size": size, "built": by} if size else {})
        return d
    one = pointed.together({"steam-1": doc("0x40"), "gog-1": doc("0x40", "0x9")})["Left+0x150"]
    assert one["whole"] == (0x40, {"steam-1": "0x7", "gog-1": "0x9"})
    assert [pointed.together({"steam-1": doc("0x40"), "gog-1": x})["Left+0x150"]["whole"] for x in (doc(), doc("0x48"))] == [None, None]
    assert pointed.compare(doc("0x40"), doc("0x48"))["objects"] == ["Left+0x150"] and pointed.compare(doc("0x40"), doc())["objects"] == []


def test_what_a_pointer_leads_to():
    """The class of what a member points to, and the object of pointers.json it is, asked by the class whose bytes hold
    the member or one below it; an object of no known class by its name alone, and nothing where none is known."""
    doc = {"objects": {"Left+0x8": {"is": "Mid", "pointers": ["Left+0x8", "Right+0x10"]}, "Left+0x20": {"is": None, "pointers": ["Left+0x20"]}}}
    leads = pointed.leads_of(doc, lambda cls, _off: {"Below": "Left"}.get(cls, cls))
    assert leads("Left", 8) == leads("Below", 8) == leads("Right", 0x10) == ("Mid", "Left+0x8")
    assert (leads("Left", 0x20), leads("Left", 0x10)) == ((None, "Left+0x20"), (None, None))


def test_two_builds_pointers_compared():
    a = _doc()
    assert pointed.compare(a, a)["objects"] == [] == pointed.compare(a, a)["differ"] and pointed.compare(a, a)["alike"] == 1
    for b in (_doc(is_=None, by=()), _doc(pointers=("Left+0x150", "Other+0x30"))):
        assert pointed.compare(a, b)["objects"] == ["Left+0x150"]
    def one(**o):
        b = _doc(**{"Other+0x30": {"pointers": ["Other+0x30"], "is": None, **o}})
        return pointed.compare(a, b)["objects"], pointed.compare(b, a)["objects"]
    assert one() == ([], []), "one build alone shows something of it"
    assert one(**{"is": "Mid"}) == one(pointers=["Other+0x30", "Left+0x150"]) == (["Other+0x30"], ["Other+0x30"])
    assert pointed.compare(a, _doc(use="integer"))["differ"] == ["Left+0x150+0x8"]
    refs = [{"at": "Left+0x130", "type": "0x500", "tables": ["0x71"]}]
    assert pointed.compare(a, a)["references"] == [] and pointed.compare(a, {**a, "references": refs})["references"] == ["Left+0x130"]
    one = [{"at": "Left+0x130", "type": "0x1", "size": 8, "leads": {}, "references": {}}]
    assert pointed.compare(a, a)["lists"] == [] and pointed.compare(a, {**a, "lists": one})["lists"] == ["Left+0x130: a list on one build only"]


# -- the members and the views ----------------------------------------------------------------------------
SIZE = {"Root": 0xE8, "Mid": 0x120, "Left": 0x200, "Right": 0x200, "Other": 0x100}


def _member(cls, off, name, typ="ptr", size=8, source="fields", **kw):
    return Member(cls=cls, offset=off, name=name, type=typ, cpp_type="void*" if typ == "ptr" else typ, count=None, size=size, align=size,
                  status="MEASURED", evidence="why", derived=True, source=source, **kw)


def _object(*pointers, is_=None, at=(), moved=None, whole=None):
    """together()'s row: 4-byte floats at the offsets `at`."""
    return {"pointers": list(pointers), "is": is_, "by": ("method", {"steam-1": "0x10", "gog-1": "0x11"}) if is_ else None, "moved": moved or {}, "whole": whole,
            "fields": {o: {"width": 4, "kind": "float", "signed": None, "uses": {"steam-1": ("float", "0x5"), "gog-1": ("float", "0x6")}} for o in at}}


def test_a_pointer_to_a_class_is_declared_so():
    """Its member points to the class, and says why; one whose object is used past the class's end keeps its type, for its
    object is of a class below that; one a person or another rule typed is left alone."""
    ms = {"Left": [_member("Left", 0x130, "m_pUnk0130"), _member("Left", 0x138, "m_pMount", source=""), _member("Left", 0x140, "m_pUnk0140"),
                   _member("Left", 0x148, "m_nTicks", "uint64")]}
    objects = {k: _object(("Left", o), is_="Mid", at=at) for k, o, at in
               (("a", 0x130, [0x8]), ("b", 0x138, []), ("c", 0x140, [0x8, 0x120]), ("d", 0x148, []), ("e", 0x150, []))}
    objects["f"] = _object(("Left", 0x130))
    assert pointed.give_classes(objects, ms, SIZE) == ["Left.m_pMount +0x138: Mid*", "Left.m_pUnk0130 +0x130: Mid*",
                                                       "Left.m_pUnk0140 +0x140: of a class below Mid"]
    a, b, c, d = ms["Left"]
    assert (a.type, a.cpp_type, a.points_to, a.evidence) == ("ptr:Mid", "Mid*", "Mid", "why; a Mid: its method is called on it, Steam 0x10, GOG 0x11")
    assert (b.cpp_type, b.evidence) == ("Mid*", "why It points to a Mid: its method is called on it, Steam 0x10, GOG 0x11.")
    assert (c.type, c.points_to, d.type) == ("ptr", None, "uint64")


def test_names_carried_to_the_class_a_pointer_leads_to():
    """An accessor that reaches a field through a pointer to a class names the class's field where no one did; where the
    class's own accessors named it by its width alone, the name is one and the type is the one proven. Another name, another
    width, or a name the class has already is refused."""
    def view(*fs):
        return {"Left": {0x130: {"member": "m_pUnk0130", "fields": list(fs), "touched": {}}}}

    def seen(off, name, typ="ptr", size=8):
        return _member("Left::Unk0130View", off, name, typ, size, source="pointees", proof=("lua:Left.Get",))
    owner = _known().owner
    objects = {"a": _object(("Left", 0x130), is_="Mid"), "b": _object(("Left", 0x140))}
    ms = {"Mid": [_member("Mid", 0x100, "m_pUnk0100"), _member("Mid", 0x108, "m_nArea", "uint64", source="", proof=("lua:Mid.GetArea",)),
                  _member("Mid", 0x110, "m_nState", "uint32", 4, source=""), _member("Mid", 0x114, "m_nCount", "uint32", 4),
                  _member("Mid", 0x118, "m_nGoal", "uint64", source="")],
          "Root": [_member("Root", 0x10, "m_fUnk0010", "float", 4)]}
    out, refused = pointed.carry_names(objects, ms, view(
        seen(0x100, "m_pTarget"), seen(0x108, "m_pArea"), seen(0x110, "m_bOther", "uint32", 4), seen(0x114, "m_nTotal", "uint8", 1),
        seen(0x10, "m_fSpeed", "float", 4), seen(0x118, "m_nGoal", "uint64")), owner)
    assert out == ["Mid.m_pUnk0100 +0x100: m_pTarget, by lua:Left.Get", "Mid.m_nArea +0x108: m_pArea, by lua:Left.Get",
                   "Root.m_fUnk0010 +0x10: m_fSpeed, by lua:Left.Get"]
    assert refused == ["Mid.m_nState +0x110: Left's accessors name it m_bOther through m_pUnk0130",
                       "Mid.m_nCount +0x114: Left's accessors name it m_nTotal through m_pUnk0130"]
    target, area = ms["Mid"][:2]
    assert (target.name, target.source, target.proof, target.evidence) == ("m_pTarget", "pointees", ("lua:Left.Get",),
                                                                           "why Left::m_pUnk0130 leads to it. why.")
    assert (area.name, area.type, area.cpp_type, area.proof) == ("m_pArea", "ptr", "void*", ["lua:Left.Get", "lua:Mid.GetArea"])
    assert area.evidence == "why Left::m_pUnk0130 leads to it, and there: why"
    twice = {"Mid": [_member("Mid", 0x100, "m_pUnk0100"), _member("Mid", 0x108, "m_pTarget")]}
    assert pointed.carry_names(objects, twice, view(seen(0x100, "m_pTarget")), owner)[0] == []


def test_a_name_that_holds_the_pointers_is_not_carried():
    """GetMountHealth names the health of the object m_pMount leads to for what the object is to the one that rides it."""
    def carried(member, name):
        f = _member("Left::View", 0x100, name, "float", 4, source="pointees", proof=("lua:Left.Get",))
        ms = {"Mid": [_member("Mid", 0x100, "m_fUnk0100", "float", 4)]}
        out = pointed.carry_names({"a": _object(("Left", 0x130), is_="Mid")}, ms, {"Left": {0x130: {"member": member, "fields": [f], "touched": {}}}},
                                  _known().owner)
        return ms["Mid"][0].name, out[1]
    assert carried("m_pMount", "m_fMountHealth") == ("m_fUnk0100", [
        "Mid.m_fUnk0100 +0x100: Left's accessors name it m_fMountHealth for what m_pMount is to Left"])
    assert carried("m_pMount", "m_fHealth") == ("m_fHealth", []) == carried("m_p", "m_fHealth")


def test_the_views_of_what_pointers_point_to():
    """One pointer's view is nested in its class; the view several share is declared once, under the class and the member an
    accessor names it through, or the first, and the class that names it keeps its short name; an object of a class below a
    known one has a view derived from that, of what lies past its end. An object of a known class, one of which only
    its table is known, and a member that is no pointer, have none."""
    ms = {"Left": [_member("Left", 0x130, "m_pUnk0130"), _member("Left", 0x138, "m_pCombat", source=""), _member("Left", 0x140, "m_pUnk0140"),
                   _member("Left", 0x148, "m_nTicks", "uint64"), _member("Left", 0x150, "m_pUnk0150"), _member("Left", 0x158, "m_pUnk0158")],
          "Other": [_member("Other", 0x10, "m_pUnk0010"), _member("Other", 0x18, "m_pUnk0018")]}
    health = _member("Left::CombatView", 0x42C, "m_fHealth", "float", 4, source="pointees")
    named = {"Left": {0x138: {"name": "CombatView", "member": "m_pCombat", "fields": [health], "touched": {0x42C: ["Left:GetHealth"], 0x50: ["Left:X"]}}}}
    objects = {"Left+0x130": _object(("Left", 0x130), at=[0, 8, 0x10], moved={0x18: "8 bytes moved", -8: "x"}),
               "Left+0x138": _object(("Left", 0x138), ("Other", 0x10), at=[-0x10, 0x20, 0x42C]),
               "Left+0x140": _object(("Left", 0x140), is_="Mid", at=[0x8, 0x120], moved={0x18: "y", 0x130: "z"}),
               "Left+0x148": _object(("Left", 0x148), at=[8]), "Left+0x150": _object(("Left", 0x150), is_="Mid", at=[0x8]),
               "Left+0x158": _object(("Left", 0x158), at=[0]), "Other+0x18": _object(("Other", 0x18), ("Other", 0x20), at=[8])}
    got, shared = pointed.views(objects, ms, named, SIZE)
    text = {c: {o: (v["name"], v.get("base"), [f.name for f in v["fields"]], v.get("below"), v.get("moved")) for o, v in vs.items() if not v.get("shared")}
            for c, vs in got.items()}
    assert text == {"Left": {0x130: ("Unk0130View", None, ["m_fUnk0000", "m_fUnk0008", "m_fUnk0010"], [-8], {0x18: "8 bytes moved"}),
                             0x140: ("Unk0140View", "Mid", ["m_fUnk0120"], [], {0x130: "z"})}, "Other": {}}
    assert got["Left"][0x140]["from"] == 0x120 and got["Left"][0x130]["from"] == 0
    assert [(v["name"], v["pointers"], [f.name for f in v["fields"]], v["below"], v["touched"]) for v in shared] == [
        ("LeftCombatView", ["Left::m_pCombat", "Other::m_pUnk0010"], ["m_fUnk0020", "m_fHealth"], [-0x10], {0x42C: ["Left:GetHealth"], 0x50: ["Left:X"]}),
        ("OtherUnk0018View", ["Other::m_pUnk0018"], ["m_fUnk0008"], [], {})]
    assert (got["Left"][0x138]["alias"], got["Other"][0x10]["alias"], got["Other"][0x18]["alias"]) == ("CombatView", None, None)
    field = got["Left"][0x130]["fields"][1]
    assert (field.cls, field.type, field.evidence) == ("Left::Unk0130View", "float", "a float instruction uses it, Steam 0x5, GOG 0x6")
    assert named["Left"][0x138]["fields"] == [health] and len(named["Left"]) == 1, "what it is given stays"


def test_which_pointer_names_a_shared_view():
    """The one an accessor names its fields through; else one with a name; else the first."""
    ms = {"Left": [_member("Left", 0x130, "m_pUnk0130"), _member("Left", 0x138, "m_pUnk0138"), _member("Left", 0x140, "m_pMount", source="")]}
    objects = {"Left+0x130": _object(("Left", 0x130), ("Left", 0x138), ("Left", 0x140), at=[8])}
    named = {"Left": {0x138: {"name": "Unk0138View", "member": "m_pUnk0138", "fields": [], "touched": {}}}}

    def name(objects, named):
        return [v["name"] for v in pointed.views(objects, ms, named, SIZE)[1]]
    assert name(objects, named) == ["LeftUnk0138View"] and name(objects, {}) == ["LeftMountView"]
    assert name({"Left+0x130": _object(("Left", 0x130), ("Left", 0x138), at=[8])}, {}) == ["LeftUnk0130View"]


def test_a_view_something_else_leads_to_as_well():
    """What a reference in another object leads to too is declared once, where all can name it."""
    ms = {"Left": [_member("Left", 0x130, "m_pUnk0130"), _member("Left", 0x138, "m_pUnk0138")]}
    objects = {f"Left+{o:#x}": _object(("Left", o), at=[8]) for o in (0x130, 0x138)}
    got, shared = pointed.views(objects, ms, {}, SIZE, elsewhere=frozenset({"Left+0x138"}))
    assert {o: (v["name"], v.get("shared")) for o, v in got["Left"].items()} == {0x130: ("Unk0130View", None), 0x138: ("LeftUnk0138View", True)}
    assert [(v["name"], v["pointers"]) for v in shared] == [("LeftUnk0138View", ["Left::m_pUnk0138"])]


def test_a_shared_view_no_class_is_named_like():
    """A view is not declared under a class's name."""
    ms = {"Left": [_member("Left", 0x130, "m_pUnk0130"), _member("Left", 0x138, "m_pUnk0138")]}
    objects = {"Left+0x130": _object(("Left", 0x130), ("Left", 0x138), at=[8])}
    assert [v["name"] for v in pointed.views(objects, ms, {}, SIZE)[1]] == ["LeftUnk0130View"]
    assert pointed.views(objects, ms, {}, {**SIZE, "LeftUnk0130View": 8}) == ({}, [])


# -- the headers -----------------------------------------------------------------------------------------
def test_a_view_in_a_header():
    """A field no one named is one line, its offset asserted; a place only moved a comment, what is reached before the object
    one too. The view of an object below a known class derives from it, and is padded from that class's end."""
    ms = {"Left": [_member("Left", 0x130, "m_pUnk0130"), _member("Left", 0x140, "m_pUnk0140")]}
    objects = {"Left+0x130": _object(("Left", 0x130), at=[-8, 8, 0x10], moved={0x18: "8 bytes moved at once"}),
               "Left+0x140": _object(("Left", 0x140), is_="Mid", at=[0x128])}
    got, _shared = pointed.views(objects, ms, {}, SIZE)
    a, b = got["Left"][0x130], got["Left"][0x140]
    assert [x.strip() for x in emit_cpp.view_lines(a)] == [
        "struct Unk0130View : ObjectView {", "// code reads below this address too (it lies in an object, or past an array's last element): -0x8", "uint8 _pad_0000[0x8];",
        "float m_fUnk0008;                        // +0x8  a float instruction uses it, Steam 0x5, GOG 0x6", "uint8 _pad_000C[0x4];",
        "float m_fUnk0010;                        // +0x10  a float instruction uses it, Steam 0x5, GOG 0x6",
        "// +0x18: 8 bytes moved at once", "};"]
    assert [x.strip() for x in emit_cpp.view_lines(b)][:4] == [
        "struct Unk0140View : Mid {", "// of a class below Mid that nothing names, or of several: what lies past its end", "uint8 _pad_0120[0x8];",
        "float m_fUnk0128;                        // +0x128  a float instruction uses it, Steam 0x5, GOG 0x6"]
    assert emit_cpp.view_asserts("Left::", b) == ['static_assert(offsetof(Left::Unk0140View, m_fUnk0128) == 0x128, "Left::Unk0140View::m_fUnk0128");']


def test_a_view_as_long_as_its_object():
    """Padded to its end, which the compiler checks, and says what builds one; one whose last field ends there has no padding."""
    ms, built = {"Left": [_member("Left", 0x130, "m_pUnk0130")]}, {"steam-1": "0x7", "gog-1": "0x9"}

    def lines(n):
        got, _shared = pointed.views({"Left+0x130": _object(("Left", 0x130), at=[8], whole=(n, built))}, ms, {}, SIZE)
        return [x.strip() for x in emit_cpp.view_lines(got["Left"][0x130])], emit_cpp.view_asserts("Left::", got["Left"][0x130])[0]
    text, size = lines(0x40)
    assert text[:2] == ["struct Unk0130View : ObjectView {", "// 0x40 bytes, as built by Steam 0x7, GOG 0x9"] and text[-2:] == ["uint8 _pad_000C[0x34];", "};"]
    assert size == 'static_assert(sizeof(Left::Unk0130View) == 0x40, "Left::Unk0130View size");' and lines(0xC)[0][-2].startswith("float m_fUnk0008;")


def test_a_shared_views_header():
    """A header of its own, which includes the class it derives from, names the members that lead there and asserts its
    offsets; the classes that hold them include it, and the one an accessor names it through has its short name."""
    ms = {"Left": [_member("Left", 0x138, "m_pCombat", source="")], "Other": [_member("Other", 0x10 * i, f"m_pUnk{0x10 * i:04X}") for i in range(1, 6)]}
    objects = {"Left+0x138": _object(("Left", 0x138), *(("Other", 0x10 * i) for i in range(1, 6)), at=[8])}
    named = {"Left": {0x138: {"name": "CombatView", "member": "m_pCombat", "fields": [], "touched": {}}}}
    got, (view,) = pointed.views(objects, ms, named, SIZE)
    text = emit_cpp.view_header(view)
    assert '#include "sow/core.hpp"' in text and "#pragma once" in text and "\nstruct LeftCombatView : ObjectView {\n    uint8 _pad_0000[0x8];" in text
    assert ("// What 6 members point to (roadmap 3.14):\n//   Left::m_pCombat, Other::m_pUnk0010, Other::m_pUnk0020, Other::m_pUnk0030,\n"
            "//   Other::m_pUnk0040, Other::m_pUnk0050\nstruct") in text
    assert 'static_assert(offsetof(LeftCombatView, m_fUnk0008) == 0x8, "LeftCombatView::m_fUnk0008");' in text
    assert '#include "sow/classes/Mid.hpp"' in emit_cpp.view_header({**view, "base": "Mid"})

    def header(cls, parent=None):
        c = {"name": cls, "parent": parent and parent["name"], "size": SIZE[cls], "flags": 1, "unknown30": 8, "record_rva": "0x1", "abstract": False, "vtable": {}, "ctor_rva": None, "dtor_rva": None}
        return emit_cpp.class_header(c, parent, range(0), None, ms[cls], {}, {}, {}, views=got[cls])
    left, other = header("Left"), header("Other")
    assert left.count('#include "sow/views/LeftCombatView.hpp"\n') == 1 == other.count('#include "sow/views/LeftCombatView.hpp"\n')
    assert "    using CombatView = LeftCombatView;\n    LeftCombatView* m_pCombat;" in left and "using" not in other and "struct LeftCombatView" not in left
    assert "    LeftCombatView* m_pUnk0010;" in other


def test_a_shared_view_no_member_needs_is_removed(tmp_path):
    """Writing the headers removes sow/views/<view>.hpp of a view several members no longer share: it would declare what is
    no longer proven."""
    classes = {"Left": {"name": "Left", "parent": None, "children": [], "size": 0x200, "flags": 1, "abstract": False, "unknown30": 8}}
    ms = {"Left": [_member("Left", 0x130, "m_pUnk0130"), _member("Left", 0x138, "m_pUnk0138"), _member("Left", 0x140, "m_pUnk0140")]}
    inc = str(tmp_path / "include")
    for first in (0x130, 0x138):
        got, shared = pointed.views({"a": _object(("Left", first), ("Left", 0x140), at=[8, 0x10])}, ms, {}, SIZE)
        n = emit_cpp.emit(inc, classes, ["Left"], {"Left": 3}, ms, views=got, shared=shared)
        assert os.listdir(os.path.join(inc, "sow", "views")) == [f"LeftUnk{first:04X}View.hpp"]
        assert (n["views"], n["views_shared"], n["view_pointers"], n["view_fields"], n["view_fields_named"]) == (1, 1, 2, 2, 0)


def test_a_class_a_view_derives_from_is_included():
    """A nested view's class is whole before it: its header is included, but for the class's own base, which is already."""
    ms = {"Left": [_member("Left", 0x130, "m_pUnk0130")]}
    for base, line in (("Other", '#include "sow/classes/Other.hpp"\n'), ("Mid", '#include "sow/classes/Mid.hpp"\n')):
        got, _shared = pointed.views({"a": _object(("Left", 0x130), is_=base, at=[0x120])}, ms, {}, SIZE)
        c = {"name": "Left", "parent": "Mid", "size": 0x200, "flags": 1, "unknown30": 8, "record_rva": "0x1", "abstract": False, "vtable": {}, "ctor_rva": None, "dtor_rva": None}
        text = emit_cpp.class_header(c, {"name": "Mid", "size": 0x120, "parent": None}, range(0), None, ms["Left"], {}, {}, {}, views=got["Left"])
        assert text.count(line) == 1 and f"struct Unk0130View : {base} {{" in text


def test_the_fields_the_reports_count():
    """What lies before the address a pointer holds is listed, and counted as no field of what it leads to."""
    rows = [{"offset": o, "width": 4} for o in ("-0x8", "0x8")] + [{"offset": "0x10", "why": ""}]
    refs = [{"at": "A+0x8", "type": "0x1", "tables": []}, {"at": "A+0x40", "type": "0x1", "tables": []}, {"at": "B+0x8", "type": None, "tables": []}]
    text = pointed.report_lines({"references": refs, "lists": [], "objects": {"a": {"pointers": ["a"], "is": None}}, "classes": {"a": rows}})
    assert "| References to objects that may go (roadmap 3.18) | 3, of 1 types |" in text
    assert "| Places used of what they lead to | 2 |" in text and "| ... whose width is proven | 1 |" in text
    assert pointed.derived_lines({"a": _object(("Left", 0x130), at=[-8, 0, 8])}, [], [], {}, [])[1] == \
        "## What the pointers point to (2 fields of 1 kinds of object)"


# -- the committed data ------------------------------------------------------------------------------------
def _committed(build):
    with open(os.path.join(ROOT, "data", build, "pointers.json"), encoding="utf-8") as f:
        return json.load(f)


KINDS = {"BaseClass": 12, "CPlayerObj": 4, "CWorldUICharacter": 3, "CCharacter": 2, "QuestTrigger": 2, "WorldCamera": 2, **dict.fromkeys(
    ("AINodePatrol", "CWorldUICollectible", "CombatProp", "DynamicObjectGroup", "DynamicOffMeshLink", "InventoryItem", "LightBase", "NPC", "NavMarker", "Prop", "Quest",
     "SeeingStone", "StreamingStamp", "VegetationPlacementOverridable", "WorldCameraController", "WorldFocusPuzzle", "WorldPerspectivePuzzle",
     "WorldPuzzleDoor", "WorldUIFactionHierarchy", "WorldUIInteractable"), 1)}


def test_the_pointers_of_both_builds():
    """Measured 2026-12-24: 2,424 pointers lead to 1,309 kinds of object, the same on both builds, 45 of them of a ClassDef
    class (135 pointers) and none refused; 11,729 fields in 1,056 of them (38 more places lie before the address the
    pointer holds), none decided two ways and three on one build alone, one of an object the GOG build shows nothing else of.
    The control: the 826 fields those 45 show that the class's own functions show too are the same."""
    docs = {b: _committed(b) for b in ("steam-1.21", "gog-1.21")}
    r = pointed.compare(docs["steam-1.21"], docs["gog-1.21"])
    assert (r["objects"], r["differ"], len(r["fuller"])) == ([], [], 11)
    assert (r["alike"], r["one"]) == (11754, ["AINodeUsableAbstract+0x1f0+0x0", "UISceneCamera+0x190+0x78", "WorldUIMenuManager+0x3f0+0xd8"])
    assert set(docs["steam-1.21"]["objects"]) - set(docs["gog-1.21"]["objects"]) == {"AINodeUsableAbstract+0x1f0"}
    for d, only in zip(docs.values(), (1, 0)):
        objs = d["objects"].values()
        assert (len(objs), sum(len(o["pointers"]) for o in objs)) == (1309 + only, 2424 + only) and not [o for o in objs if "refused" in o]
        known = [o for o in objs if o["is"]]
        assert (len(known), sum(len(o["pointers"]) for o in known), sum(o["alike"] for o in known)) == (45, 135, 826)
        assert collections.Counter(o["is"] for o in known) == KINDS
        with open(os.path.join(ROOT, "data", d["build"]["name"], "report.md"), encoding="utf-8") as f:
            text = f.read()
        assert f"| Pointers followed | {2424 + only}, to {1309 + only} kinds of object |\n| ... to an object of a ClassDef class | 135 |" in text
        assert "| Proofs of a class that do not agree | 0 |" in text
    got = pointed.together(docs)
    at = [[off for off in o["fields"] if off >= 0] for o in got.values()]
    assert (sum(map(len, at)), sum(map(bool, at)), sum(len(o["fields"]) for o in got.values())) == (11729, 1056, 11767)
    assert collections.Counter(o["by"][0] for o in got.values() if o["by"]) == {"uses": 33, "method": 12}


def test_the_pointers_in_the_headers():
    """CCharacter's mount and rider are characters, a relay's quest a Quest; the names accessors give through a pointer to
    a Quest are the Quest's own members; every view header is included by the classes that use it, and names their members."""
    def read(name):
        with open(os.path.join(ROOT, "include", "sow", name), encoding="utf-8") as f:
            return f.read()
    character, quest = read("classes/CCharacter.hpp"), read("classes/Quest.hpp")
    assert "    CCharacter* m_pMount; " in character and "    CCharacter* m_pRider; " in character
    assert "    BaseClass* m_pTargetObject; " in read("classes/NavMarker.hpp")
    assert re.search(r"^    uint8 m_bClearSimEventOnCleanup; +// \+0x[0-9A-F]+  derived\n    //     Lua Quest:.* QuestRelay::m_pUnk0140 leads to it, and there: Lua QuestRelay:", quest, re.M)
    for name, record in {"m_pAreaRecord": "AI_SpawnAmbientArea", **dict.fromkeys(("m_pFailureReason", "m_pDistanceFailureReason", "m_pPlayerDeathFailureReason"), "Quest_FailureReason")}.items():
        assert re.search(rf"^    db::{record}\* {name}; +// \+0x[0-9A-F]+  derived\n    //     Lua Quest:.* It leads to an? {record.replace('_', '.')} record: ", quest, re.M), name
    assert "    CPlayerObj* m_pUnk2680; " in character
    views = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ROOT, "include", "sow", "views", "*.hpp"))}
    used = set()
    for p in glob.glob(os.path.join(ROOT, "include", "sow", "classes", "*.hpp")):
        with open(p, encoding="utf-8") as f:
            used |= set(re.findall(r'#include "sow/views/(\w+)\.hpp"', f.read()))
    assert used == views and len(views) == 63 and sum(v.endswith("Entry") for v in views) == 8
    for v in sorted(views):
        n, those = re.search(r"^// What (\d+) (?:members point to \(roadmap 3.14|lists hold \(roadmap 3.18)\):\n((?://   .*\n)+)", read(f"views/{v}.hpp"), re.M).groups()
        members = re.findall(r"(\w+)::(?:\w+(?:Entry|View)::)*(\w+)", those)
        assert len(members) == int(n) and all(re.search(rf" {m}(?:\[\d+\])?; ", read(f"{'views' if c in views else 'classes'}/{c}.hpp")) for c, m in members), v
