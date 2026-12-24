# SPDX-License-Identifier: MIT
"""Which type of record a pointer leads to (sdkgen/recordtypes.py, roadmap 3.15 step 3): what the walk says of a pointer
handed to a getter, the rule on made-up places, the declarations, and the committed data and headers."""

import collections
import json
import os
import re

import pytest

from made_records import RECORD
from sdkgen import arrays, categories, emit_cpp, fields, pointed, recordtypes, setnames
from sdkgen.cppcheck import compile_check, find_vcvars
from sdkgen.facts import Member, parse_type
from sdkgen.flowgraph import FlowGraph
from sdkgen.getters import record_types
from sdkgen.recordtypes import ANY, Types, annotate, leads, mark, report, said, shown, stored, structs
from sdkgen.setnames import declared
from tests.test_objwalk import DIES, HANDS, ISKIND, PASS, SHIFTS, TAKES, _class, _reader
from tests.test_objwalk import walks  # noqa: F401  (a fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]


# -- what the walk says ------------------------------------------------------------------------
def test_a_pointer_handed_to_a_getter(walks, monkeypatch):  # noqa: F811
    """The value of a field, or of a field of what one points to, handed on as the record: the place says which type the
    getter reads. Handed as another parameter, or to another function, it says nothing."""
    monkeypatch.setattr(fields, "own_blocks", lambda _r: walks._block)
    r = _reader()
    classes = [{**_class("Low", None, 0x100, [PASS, SHIFTS, HANDS], 0x9100), "ctor_rva": None, "dtor_rva": None}]

    def read(records):
        got = fields.places_of(r, FlowGraph(r), lambda t: t == DIES, classes, [], lambda _t: [], {}, records)
        return {p: {k: v for k, v in uses.items() if k[0].startswith("record ")} for p, uses in got["places"]["Low"].items()}
    got = read({ISKIND: "A.B/B", TAKES: "A.C/C"})
    assert {p: u for p, u in got.items() if u} == {(16,): {("record A.B/B", 8): (ISKIND, ISKIND)}, (8, 112): {("record A.B/B", 8): (ISKIND, ISKIND)}}
    assert not any(read({}).values())


def test_such_a_use_proves_nothing_of_the_place():
    uses = {8: {("load", 4): (1, 2), ("record A.B/B", 8): (3, 3)}}
    assert fields.decide(uses)[8] == {"width": 4, "kind": None, "signed": None}
    assert ["record A.B/B", 8, "0x3", "0x3"] in fields.to_json(uses)[0]["uses"]


def test_which_getters_read_which_type():
    """Those of a whole setting, and those that pick one of its values."""
    assert record_types([{"path": "A.B", "name": "C", "settings": [{"name": "X", "getters": ["0x10", "0x20"], "element_getters": ["0x30"]}, {"name": "Y"}]}]) == {
        0x10: "A.B/C", 0x20: "A.B/C", 0x30: "A.B/C"}


# -- the rule ----------------------------------------------------------------------------------
def kind(path, parent=None, settings=(), name=None):
    return {"path": path, "name": name or path.split(".")[-1], "parent": parent, "struct": False, "settings": list(settings)}


LINKS = [{"name": "Hit", "type": "record", "to": "combat.HIT"}, {"name": "Any", "type": "record", "to": "Combat.Base"}, {"name": "Lost", "type": "record", "to": "No.Such"},
         {"name": "Text", "type": "string", "to": "Alone"}, {"name": "Free", "type": "record"}]
SCHEMA = {"types": [kind("Combat.Base"), kind("Combat.Hit", "Combat.Base/Base"), kind("Combat.Low", "Combat.Hit/Hit"), kind("Combat.Side", "Combat.Base/Base"), kind("Combat.Hit", name="Blow"), kind("Alone"),
                    kind("Setup", settings=LINKS)]}
TYPES = Types(SCHEMA["types"])
SETTINGS = {**declared({"steam-1.21": SCHEMA, "gog-1.21": SCHEMA}),
            **categories.as_settings(["All/Lows", "All/Hits", "All/Blows", "All/Else"], {"All/Lows": {"type": "Combat.Low/Low"}, "All/Hits": {"type": "Combat.Hit/Hit"}, "All/Blows": {"type": "Combat.Hit/Blow"}})}


def place(off, *uses):
    return {"offset": f"{off:#x}", "uses": [[u, *(w or [8]), "0x1", at] for u, at, *w in uses]}


SEARCH = {"steam-1.21": "0x25", "gog-1.21": "0x10"}
POINTER = {"offset": "0x8", "uses": [["pointer", 8, "0x1", "0x2"]]}


def count(at, f, width=1):
    """The place of an object that a function reads its count of settings from."""
    return {"offset": f"{at:#x}", "uses": [["load", width, f, "0x99"]]}


def marked(steam, gog, objects=None, barred=(), kinds=("pointer",) * 9, behind=None, listed=frozenset()):
    """mark's result for places of a class C and of an object C+0x8 behind a pointer, `steam` and `gog` {(name, offset): uses}.
    `objects`: {an object: the pointers to it}; `behind`: {build: {an object: its places}}; `listed`: elements of lists."""
    docs = {b: {**{k: [place(off, *u) for (n, off), u in d.items() if n == k] for k in ("C", "D", "C+0x8")}, **(behind or {}).get(b, {})}
            for b, d in zip(BUILDS, (steam, gog))}
    rows = {}
    for i, (n, off) in enumerate(sorted(set(steam) | set(gog))):
        rows.setdefault(n, {})[off] = {"kind": kinds[i], "width": 8}
    got, refused, both = mark(rows, docs, objects or {}, set(barred), SETTINGS, TYPES, SEARCH, listed)
    assert {(n, off): r["record"] for n, fs in rows.items() for off, r in fs.items() if "record" in r} == got
    return got, refused, both


HIT, LOW, BASE, FILL = "record Combat.Hit/Hit", "record Combat.Low/Low", "record Combat.Base/Base", "set Setup.Hit"


def test_the_types_and_their_lines():
    assert TYPES.line("Combat.Low/Low") == ["Combat.Low/Low", "Combat.Hit/Hit", "Combat.Base/Base"]
    assert TYPES.lowest(["Combat.Base/Base", "Combat.Low/Low", "Combat.Hit/Hit"]) == "Combat.Low/Low"
    assert TYPES.lowest(["Combat.Low/Low", "Combat.Hit/Blow"]) is None and TYPES.lowest(["Alone/Alone"]) == "Alone/Alone"
    assert TYPES.struct["Combat.Hit/Blow"] == "Combat_Blow" and TYPES.of_path["combat.hit"] == "Combat.Hit/Hit"


def test_what_a_places_uses_show():
    """Read: a getter of the type, the lowest address of several; filled: by a setting that declares a type the exe has, or a record of a category
    of a known type. One whose type is not known is a record all the same; a text that names one is none, and like any other store says that more is stored
    there than records."""
    uses = [[u, 8, "0x1", at] for u, at in ((HIT, "0x900"), (HIT, "0x1000"), (HIT, "0xa00"), (FILL, "0x7"), ("load", "0x9"), ("null", "0x9"))]
    read, filled = {"Combat.Hit/Hit": "0x900"}, {"Combat.Hit/Hit": ("Setup.Hit", "0x7")}
    assert shown(uses, SETTINGS, TYPES) == (read, filled, False, {"Setup.Hit": "0x7"}, False)
    for more in ("set", "set Setup.Text", "set Not.Declared", "set [Not/Declared]"):
        assert shown(uses + [[more, 8, "0x1", "0x8"]], SETTINGS, TYPES) == (read, filled, True, {"Setup.Hit": "0x7"}, True), more
    for more in ("Setup.Lost", "Setup.Free", "[All/Else]"):
        assert shown(uses + [["set " + more, 8, "0x1", "0x8"]], SETTINGS, TYPES) == (read, filled, True, {"Setup.Hit": "0x7", more: "0x8"}, False), more
    got = shown([["set [All/Lows]", 8, "0x1", "0x8"]], SETTINGS, TYPES)
    assert got == ({}, {"Combat.Low/Low": ("[All/Lows]", "0x8")}, False, {"[All/Lows]": "0x8"}, False)


def test_what_a_setting_or_a_category_leads_to():
    assert {k: leads(SETTINGS[k], TYPES) for k in ("Setup.Hit", "Setup.Lost", "Setup.Text", "Setup.Free", "[All/Lows]", "[All/Else]")} == {
        "Setup.Hit": "Combat.Hit/Hit", "Setup.Lost": None, "Setup.Text": None, "Setup.Free": None, "[All/Lows]": "Combat.Low/Low", "[All/Else]": None}
    assert leads({}, TYPES) is None and stored("[All/Lows]") == "those of the category All/Lows" and stored("Setup.Hit") == "that of the setting Setup.Hit"


def test_a_pointer_takes_the_lowest_type():
    """Of all that both builds show, by its getters or by the settings stored there."""
    got, refused, both = marked({("C", 8): [(HIT, "0x10"), (BASE, "0x5")], ("C+0x8", 0x10): [(FILL, "0x7")], ("D", 0): [(LOW, "0x9"), ("set Setup.Any", "0x3")]},
                                {("C", 8): [(LOW, "0x20")], ("C+0x8", 0x10): [(FILL, "0x8")], ("D", 0): [(LOW, "0xa"), ("set Setup.Any", "0x4")]})
    getter = "a getter of its settings is handed it"
    assert got == {("C", 8): {"type": "Combat.Low/Low", "struct": "Combat_Low", "how": getter, "at": {"gog-1.21": "0x20"}, "setting": None},
                   ("C+0x8", 0x10): {"type": "Combat.Hit/Hit", "struct": "Combat_Hit", "how": "the setting Setup.Hit is stored in it",
                                     "at": {"steam-1.21": "0x7", "gog-1.21": "0x8"}, "setting": "Setup.Hit"},
                   ("D", 0): {"type": "Combat.Low/Low", "struct": "Combat_Low", "how": getter, "at": {"steam-1.21": "0x9", "gog-1.21": "0xa"}, "setting": None}}
    assert (refused, both) == ([], 1)


def test_a_setting_shows_a_type_where_nothing_else_is_stored():
    """Another store may put any record there: on either build it leaves what getters read, which here is a higher type,
    or nothing."""
    alone, more = [(FILL, "0x7")], [(FILL, "0x7"), ("set", "0x9")]
    why = ["C+0x8: a setting leads to a record, but not all that is stored there is known"]
    for steam, gog in ((alone, more), (more, alone), (more, more)):
        assert marked({("C", 8): steam}, {("C", 8): gog}) == ({}, why, 0)
    got, refused, both = marked({("C", 8): [(BASE, "0x1"), *more]}, {("C", 8): [(BASE, "0x2"), *alone]})
    assert (got["C", 8]["type"], refused, both) == ("Combat.Base/Base", [], 0)
    assert marked({("C", 8): [(BASE, "0x1"), *alone]}, {("C", 8): [(BASE, "0x2"), *alone]})[0]["C", 8]["type"] == "Combat.Hit/Hit"
    same = {"C+0x8": [("C", 8), ("D", 0x10)]}                                                    # what is stored in one of them counts for all
    assert marked({("C", 8): alone, ("D", 0x10): [("set", "0x9")]}, {("C", 8): alone, ("D", 0x10): alone}, same)[0] == {}
    assert marked({("C", 8): [("set", "0x1")]}, {("C", 8): [("set", "0x1")]}) == ({}, [], 0)     # no setting: nothing to refuse
    ways = {b: {"C+0x8": [POINTER, count(0, f)]} for b, f in SEARCH.items()}                     # a record all the same: the search is handed it
    got, refused, _both = marked({("C", 8): more}, {("C", 8): more}, {"C+0x8": [("C", 8)]}, behind=ways)
    assert (got["C", 8]["type"], refused) == (None, [])


def test_records_of_a_category_say_their_type():
    """As a setting's does: the lowest type of the two where they lie on one line, the category named as what shows it."""
    lows, hits = ("set [All/Lows]", "0x7"), ("set [All/Hits]", "0x9")
    got = marked({("C", 8): [lows, hits]}, {("C", 8): [hits, lows]})[0]["C", 8]
    assert got == {"type": "Combat.Low/Low", "struct": "Combat_Low", "how": "a record of the category All/Lows is stored in it", "at": dict.fromkeys(BUILDS, "0x7"), "setting": "[All/Lows]"}


def test_where_only_records_are_stored_it_leads_to_one():
    """Of no type where one's is not known; on both builds, with nothing else stored there, over any of its bytes. One that is no pointer stays what it is."""
    alone, more = [("set [All/Else]", "0x7"), (FILL, "0x5")], [("set [All/Else]", "0x7"), ("set", "0x9")]
    got, refused, both = marked({("C", 8): alone}, {("C", 8): alone})
    assert got == {("C", 8): {"type": None, "struct": "Record", "how": "only records are stored in it, that of the setting Setup.Hit and those of the category All/Else",
                              "at": dict.fromkeys(BUILDS, "0x5"), "setting": None}} and (refused, both) == ([], 0)
    for steam, gog in ((alone, more), (more, alone), (alone, [("load", "0x1")])):
        assert marked({("C", 8): steam}, {("C", 8): gog})[0] == {}
    copy = {("C", 8): alone, ("C", 0): [("set", "0x9", 16)]}
    assert marked(copy, copy, kinds=(None, "pointer"))[0] == {} and marked({("C", 8): alone}, {("C", 8): alone}, kinds=["integer"])[0] == {}
    assert marked({("C", 8): [*alone, (LOW, "0x1")]}, {("C", 8): [*alone, (LOW, "0x1")]})[0]["C", 8]["type"] == "Combat.Low/Low", "a getter says more"
    assert marked({("C", 8): alone}, {("C", 8): alone}, barred=[("C", 8)]) == ({}, ["C+0x8: it leads to an object"], 0)


def test_a_copy_of_several_fields_is_another_store():
    """16 bytes stored at once hold a value of each place they reach, wherever they begin and on whichever build; a move that reads them stores none."""
    at = {("C", 0x18): [(FILL, "0x7")]}
    for begins, over in ((0x8, False), (0x9, True), (0x10, True), (0x1f, True), (0x20, False)):
        kinds = (None, "pointer") if begins < 0x18 else ("pointer", None)
        for use in ("set", "set copy 0x30", "block"):
            copy = {**at, ("C", begins): [(use, "0x9", 16)]}
            for steam, gog in ((copy, at), (at, copy)):
                got, refused, _both = marked(steam, gog, kinds=kinds)
                assert (got == {}, len(refused)) == ((True, 1) if over and use != "block" else (False, 0)), (begins, use)


def test_a_place_of_several_types_takes_the_one_they_derive_from():
    """The lowest of those; a record of no known type where they share none."""
    got = marked({("C", 8): [(LOW, "0x900"), ("record Combat.Side/Side", "0x1000")]}, {("C", 8): [(LOW, "0x2"), (FILL, "0x1")]})[0]["C", 8]
    assert got == {"type": "Combat.Base/Base", "struct": "Combat_Base", "at": {"steam-1.21": "0x900", "gog-1.21": "0x1"}, "setting": None,
                   "how": "records of 3 types are read or stored there (Combat.Hit/Hit, Combat.Low/Low, Combat.Side/Side)"}
    got = marked({("C", 8): [(HIT, "0x1")]}, {("C", 8): [("record Combat.Hit/Blow", "0x2")]})[0]["C", 8]
    assert (got["type"], got["struct"]) == (None, "Record") and "of 2 types" in got["how"]
    assert TYPES.shared(["Combat.Low/Low", "Combat.Hit/Hit"]) == "Combat.Hit/Hit"


def test_a_lists_records_are_of_any_type():
    """What one list's are read as says nothing of another's: the element of all those of its type leads to a record. One of no type, or
    that is none, stays what it is."""
    uses = {("C+0x8", 0): [(HIT, "0x9")], ("C", 8): [(HIT, "0x9")], ("D", 0): [("load", "0x9")]}
    got, refused, _both = marked(uses, uses, listed={("C+0x8", 0), ("D", 0)})
    assert got["C+0x8", 0] == {"type": None, "struct": "Record", "how": "getters of a record's settings are handed those of one list or more",
                               "at": {"steam-1.21": "0x9", "gog-1.21": "0x9"}, "setting": None}
    assert got["C", 8]["type"] == "Combat.Hit/Hit" and set(got) == {("C+0x8", 0), ("C", 8)} and refused == []
    ways = {b: {"C+0x8": [POINTER, count(0, f)]} for b, f in SEARCH.items()}                     # one the search alone shows says so
    got, _refused, _both = marked({("C", 8): [("load", "0x1")]}, {("C", 8): [("load", "0x2")]}, {"C+0x8": [("C", 8)]}, behind=ways, listed={("C", 8)})
    assert got["C", 8]["how"] == "the game's search for a setting is handed it" and got["C", 8]["at"] == SEARCH


def test_the_games_search_shows_a_record_of_no_type():
    """It reads one byte at the start of what it is handed, on both builds."""
    load = {("C", 8): [("load", "0x2")]}
    ways = {b: {"C+0x8": [POINTER, count(0, f)]} for b, f in SEARCH.items()}
    got, refused, both = marked(load, load, {"C+0x8": [("C", 8)]}, behind=ways)
    assert got == {("C", 8): {"type": None, "struct": "Record", "how": "the game's search for a setting is handed it", "at": SEARCH, "setting": None}}
    assert (refused, both) == ([], 0)
    for places in ([count(0, "0x26")], [count(0, "0x10", 4)], [count(1, "0x10")], []):         # another function, width or place; no object
        assert marked(load, load, {"C+0x8": [("C", 8)]}, behind={**ways, "gog-1.21": {"C+0x8": places}}) == ({}, [], 0)
    assert marked(load, load, behind=ways) == ({}, [], 0)                                        # an object no pointer leads to
    assert marked(load, load, {"C+0x8": [("C", 8)]}, [("C", 8)], behind=ways) == ({}, ["C+0x8: it leads to an object"], 0)
    typed = {("C", 8): [(HIT, "0x1")]}                                                           # a type one build shows is not enough
    assert marked(typed, load, {"C+0x8": [("C", 8)]}, behind=ways)[0]["C", 8]["type"] is None
    assert marked(typed, typed, {"C+0x8": [("C", 8)]}, behind=ways)[0]["C", 8]["type"] == "Combat.Hit/Hit"


def test_what_shows_no_type():
    """One build alone; no pointer; the pointer to an object of a class."""
    assert marked({("C", 8): [(HIT, "0x1")]}, {("C", 8): [("load", "0x2")]}) == ({}, [], 0) == marked({("C", 8): [("load", "0x1")]}, {("C", 8): [("load", "0x2")]})
    assert marked({("C", 8): [(HIT, "0x1")]}, {("C", 8): [(HIT, "0x2")]}, kinds=["integer"]) == ({}, [], 0)
    assert marked({("C", 8): [(HIT, "0x1")]}, {("C", 8): [(HIT, "0x2")]}, barred=[("C", 8)]) == ({}, ["C+0x8: it leads to an object"], 0)


def test_the_pointers_of_one_type_share_what_is_shown():
    one = {("C", 8): [(HIT, "0x1")], ("D", 0x10): [("load", "0x2")]}
    same = {"C+0x8": [("C", 8), ("D", 0x10)]}
    assert {at: r["type"] for at, r in marked(one, one, same)[0].items()} == {("C", 8): "Combat.Hit/Hit", ("D", 0x10): "Combat.Hit/Hit"}
    assert list(marked(one, one)[0]) == [("C", 8)]
    assert marked(one, one, same, barred=[("D", 0x10)])[0] == {}


# -- the declarations --------------------------------------------------------------------------
READ = {"type": "Combat.Hit/Hit", "struct": "Combat_Hit", "how": "a getter of its settings is handed it",
        "at": {"steam-1.21": "0x12", "gog-1.21": "0x34"}, "setting": None}
FILLED = {**READ, "type": "Combat.Hit/Blow", "struct": "Combat_Blow", "how": "the setting Setup.Hit is stored in it", "at": {"steam-1.21": "0x5"}, "setting": "Setup.Hit"}
ASKED = {"type": None, "struct": "Record", "how": "the game's search for a setting is handed it", "at": {"steam-1.21": "0x25"}, "setting": None}


def test_what_is_said_of_it():
    assert said(READ) == "it leads to a Combat.Hit record: a getter of its settings is handed it, Steam 0x12, GOG 0x34"
    assert said(FILLED) == "it leads to a Combat.Hit (Blow) record: the setting Setup.Hit is stored in it, Steam 0x5"
    assert said(ASKED) == "it leads to a record: the game's search for a setting is handed it, Steam 0x25"
    assert said({**READ, "type": "AI.Actions/Actions"}).startswith("it leads to an AI.Actions record: ")


def test_a_field_is_declared_so():
    """One no rule names, and one the setting that fills it names; a text's keeps its type."""
    row = {"width": 8, "kind": "pointer", "signed": None, "uses": {"steam-1.21": ("pointer", "0x9")}, "record": READ}
    assert fields.declare(0x10, row, set()) == ("record:Combat_Hit", "m_pUnk0010", f"{said(READ)}; memory is reached through it, Steam 0x9")
    filled = {"settings": ["Setup.Hit"], "name": "Hit", "type": "record", "to": "combat.hit", "width": 8, "at": {"steam-1.21": "0x5"}, "member": ("ptr", "m_pHit")}
    typ, name, why = fields.declare(0x10, {**row, "filled": filled}, set())
    text = "the setting Setup.Hit fills it, a record of type combat.hit, Steam 0x5"
    memory = "memory is reached through it, Steam 0x9"
    assert (typ, name, why) == ("record:Combat_Hit", "m_pHit", f"{text}; {said(READ)}; {memory}")
    # what the setting's own text says is not said again, but another setting's is
    by_it = {**row, "record": {**FILLED, "struct": "Combat_Hit"}, "filled": filled}
    assert fields.declare(0x10, by_it, set())[2] == f"{text}; {memory}" and fields.declare(0x10, by_it, {"m_pHit"})[2] == f"{memory}; {text}"
    other = {**by_it, "filled": {**filled, "settings": ["Setup.Other"]}}
    assert f"; {said(by_it['record'])}; {memory}" in fields.declare(0x10, other, set())[2]
    assert fields.declare(0x10, {**row, "filled": {**filled, "member": ("text", "m_szHit")}}, set())[:2] == ("text", "m_szHit")
    assert parse_type("record:Combat_Hit", ()) == ("db::Combat_Hit*", None, 8, 8, None)
    with pytest.raises(ValueError, match="of which type"):
        parse_type("record", ())


def member(name, off, typ="ptr", status="MEASURED", **more):
    cpp, n, size, align, _t = parse_type(typ, ("C",))
    return Member(cls="C", offset=off, name=name, type=typ, cpp_type=cpp, count=n, size=size, align=align, status=status, evidence="Why.", derived=True, **more)


def test_a_member_another_rule_names_takes_the_type():
    ms = [member("m_pHit", 8), member("m_nHit", 8, "uint64"), member("m_pElse", 0x10), member("m_pLead", 8, status="LEAD"), member("m_pAny", 8, "record:Record"),
          member("m_pLow", 8, "record:Combat_Low")]
    assert annotate({("C", 8): READ, ("D", 0x10): READ}, {"C": ms}) == 2
    assert [(m.type, m.cpp_type) for m in ms] == [("record:Combat_Hit", "db::Combat_Hit*"), ("uint64", "uint64"), ("ptr", "void*"), ("ptr", "void*"),
                                                  ("record:Combat_Hit", "db::Combat_Hit*"), ("record:Combat_Low", "db::Combat_Low*")]
    assert ms[0].evidence == f"Why. I{said(READ)[1:]}." and ms[1].evidence == "Why."
    known, looked = member("m_pA", 8, f"record:{ANY}"), member("m_pB", 8, f"record:{ANY}")
    known.evidence, looked.evidence = "Why. It leads to a record.", "Why. It leads to a record, which Lua looks up in Hits."
    assert annotate({("C", 8): READ}, {"C": [known, looked]}) == 2 and known.evidence == ms[0].evidence, "said once"
    assert looked.evidence == f"Why. It leads to a record, which Lua looks up in Hits. I{said(READ)[1:]}."


def test_a_field_an_accessor_names_behind_a_pointer_takes_the_type():
    """In each view of the object, whichever of the pointers to it the view hangs from."""
    a, b = member("m_pConfig", 0x18), member("m_pConfig", 0x18)
    objects = {"C+0x8": {"pointers": [("C", 8), ("D", 0x10)]}, "E+0x0": {"pointers": [("E", 0)]}}
    behind = pointed.named_behind(objects, {"C": {8: {"fields": [a]}, 0x40: {"fields": [member("m_pElse", 0x18)]}}, "D": {0x10: {"fields": [b]}}})
    assert behind == {"C+0x8": [a, b]}
    assert annotate({("C+0x8", 0x18): READ}, behind) == 2 and a.cpp_type == b.cpp_type == "db::Combat_Hit*"


def test_the_header_declares_the_records_it_leads_to():
    ms = [member("m_pB", 8, "record:Combat_Hit"), member("m_pA", 0x10, "record:Alone"), member("m_pC", 0x18, "record:Alone"), member("m_p", 0x20)]
    assert structs(ms) == ["namespace db {", "struct Alone;", "struct Combat_Hit;", "}  // namespace db", ""] and structs(ms[3:]) == []
    assert structs(ms[:1], ["db::Alone*", "float", "db::Combat_Hit*"]) == structs((), ["db::Combat_Hit*", "db::Alone*"]) == structs(ms)
    one = member("m_aB", 8, "record:Alone")
    one.type, one.cpp_type = "list", "DynArray<db::Record*>"
    assert structs([one]) == ["namespace db {", "struct Record;", "}  // namespace db", ""]
    text = emit_cpp.view_header({"name": "V", "fields": ms, "pointers": ["C::m_p"], "moved": {}, "below": [], "base": None, "member": "m_p", "touched": {}, "from": 0})
    assert "namespace sow {\n\nnamespace db {\nstruct Alone;\nstruct Combat_Hit;\n}  // namespace db\n\n" in text and "db::Combat_Hit* m_pB;" in text


def test_the_report():
    text = "\n".join(report({("C", 8): READ, ("D", 0x10): FILLED, ("E", 0x18): ASKED}, ["F+0x1: why"], 5))
    assert "## Pointers to records of the database (3: 2 to 2 types, 1 to a type not known)" in text and "at 5 a getter and a setting both show" in text
    assert "| C | 0x8 | Combat.Hit/Hit | a getter of its settings is handed it |\n| D | 0x10 | Combat.Hit/Blow | the setting Setup.Hit is stored in it |\n" \
           "| E | 0x18 | not known | the game's search for a setting is handed it |\n\nNot typed (1):\n\n- F+0x1: why" in text
    assert report({}, [], 0) == []


# -- the committed data ------------------------------------------------------------------------
def read_data(name):
    out = {}
    for b in BUILDS:
        with open(os.path.join(ROOT, "data", b, f"{name}.json"), encoding="utf-8") as f:
            out[b] = json.load(f)
    return out


@pytest.fixture(scope="module")
def found():
    """(the objects behind the pointers, each build's places, the types, the settings, mark's result) of the committed data."""
    schemas, behind = read_data("schemas"), read_data("pointers")
    docs = {b: {**d["classes"], **behind[b]["classes"]} for b, d in read_data("fields").items()}
    objects = pointed.together(behind)
    size = {c["name"]: c["size"] for c in read_data("classes")[BUILDS[0]]["classes"]}
    rows = {**fields.agreed(read_data("fields")), **{n: pointed.past(o, size) for n, o in objects.items()}}
    types, bases = Types(schemas[BUILDS[0]]["types"]), read_data("database")
    names = sorted(bases[BUILDS[0]]["categories"])
    settings = {**declared(schemas), **categories.as_settings(names, categories.types_of(names, {b: d["read_as"] for b, d in bases.items()}, types)[0])}
    search = {b: d["properties"]["machinery"]["lookup"] for b, d in read_data("arguments").items()}
    assert search == {"steam-1.21": "0x25180c", "gog-1.21": "0x10d754"}
    of_class = {at for o in objects.values() if o["is"] for at in o["pointers"]}
    return objects, docs, types, settings, mark(rows, docs, {n: o["pointers"] for n, o in objects.items()}, of_class, settings, types, search)


def test_the_builds_show_the_same_types(found):
    """At every place, both what it is read as and what is stored there."""
    _objects, docs, types, settings, _marks = found
    each = []
    for b in BUILDS:
        got = {(k, r["offset"]): shown(r["uses"], settings, types) for k, rs in docs[b].items() for r in rs}
        each.append({at: (sorted(s.read), sorted((t, k) for t, (k, _at) in s.filled.items()), s.other, sorted(s.records), s.more) for at, s in got.items() if s.read or s.records})
    assert each[0] == each[1] and len(each[0]) == 554


def test_the_pointers_to_records(found):
    """525; sixteen that settings or categories fill may hold something else too; CONTROL: at 132 a getter and a setting both show a type, and
    their types share a line."""
    _objects, _docs, types, _settings, (got, refused, both) = found
    assert (len(got), both) == (525, 132)
    assert [r.partition(": a setting leads to a record, but")[0] for r in refused] == [
        "AnimatedCameraAnchor+0x1f0+0x8", "CCharacter+0x2138", "CCharacter+0x2B28", "CWorldUICharacter+0x740+0x518", "DynamicObjectGroup+0x160", "DynamicObjectGroupBrush+0x1C8",
        "NPC+0x2EC0", "NPC+0x2EC8", "NPC+0x2EE8", "NPC+0x2EF0", "NPC+0x2ce8+0xCD8", "NPC+0x2ce8+0xCE0", "NPC+0x2ce8+0xD50", "NPC+0x2cf0+0xA8", "NPC+0x2d18+0x6E8", "Quest+0x318"]
    kinds = collections.Counter(re.match("records|only records|a record of the category|.*?(?= setting)", r["how"])[0] for r in got.values())
    assert kinds == {"a getter of its": 252, "the": 131, "a record of the category": 107, "only records": 21, "the game's search for a": 13, "records": 1}
    several = [at for at, r in got.items() if r["how"].startswith("records")]
    assert several == [("CinematicDemoUI+0x128", 8)] and got[several[0]]["type"] == "Interface.Movies.Events/MovieBaseEvent"
    assert got["BaseClass", 0x50]["struct"] == "Record" and got["CombatProjectile", 0x318]["type"] == "Inventory.RangedWeaponData/RangedWeaponData"
    assert {r["struct"] for r in got.values()} <= set(types.struct.values()) | {"Record"}


def test_control_an_object_so_typed_is_laid_out_as_a_record(found):
    """What the game does with it, wherever it does, touches a record's own fields and nothing past its 0x28 bytes."""
    objects, _docs, _types, _settings, (got, _refused, _both) = found
    width = {"settings": 1, "flags": 1, "hash": 4, **{k: 8 for k in ("descriptors", "values", "category", "name")}}
    layout = {(RECORD[k], w) for k, w in width.items()}
    behind = [o for o in objects.values() if any(at in got for at in o["pointers"])]
    assert all({(off, r["width"]) for off, r in o["fields"].items()} <= layout and all(at in got for at in o["pointers"]) for o in behind)
    assert len(behind) == 165
    assert sum({(off, r["width"]) for off, r in o["fields"].items()} <= layout for o in objects.values()) < len(objects) / 2, "a layout of anything"


def _headers():
    for folder in ("classes", "views"):
        for n in sorted(os.listdir(os.path.join(ROOT, "include", "sow", folder))):
            with open(os.path.join(ROOT, "include", "sow", folder, n), encoding="utf-8") as f:
                yield n, f.read()


def test_the_members_in_the_headers(found):
    """Each pointer is declared as one to its record's struct, which its header declares, one in an array's element there, one that is an array's or a list's element in its type."""
    text, rows = dict(_headers()), arrays.agreed(read_data("fields"))
    for n, s in text.items():
        used = set(re.findall(r"^ +(?:DynArray<)?db::(\w+)\*>? m_\w+(?:\[\d+\])?;", s, re.M))
        head = re.search(r"^namespace db \{\n((?:struct \w+;\n)+)\}  // namespace db$", s, re.M)
        assert used <= set(re.findall(r"struct (\w+);", head[1]) if head else ()), n        # its functions' are test_recordparams.py's
    assert sum(len(re.findall(r"^ +db::\w+\* m_\w+;", s, re.M)) for s in text.values()) == 528
    assert re.search(r"^    db::Record\* m_pUnk0050; +// \+0x50  it leads to a record: the game's search for a setting is handed it, "
                     r"Steam 0x25180c, GOG 0x10d754;", text["BaseClass.hpp"], re.M)
    for (cls, off), r in found[4][0].items():
        if "+" not in cls:
            struct = "Faction_Definition" if (cls, off) == ("CCharacter", 0x2708) else r["struct"]      # half of a captain's key (savedptrs.py)
            where, row = text[f"{cls}.hpp"], next((r for r in rows.get(cls, ()) if r.at <= off < r.end), None)
            if row is not None and row.stride == 8:
                assert re.search(rf"^    db::{struct}\* m_aUnk{row.at:04X}\[{row.count}\]; +// \+0x{row.at:X}  ", where, re.M), (cls, off)
                continue
            if row is not None:
                where, off = where.split(f"    struct Unk{row.at:04X}Entry {{\n")[1].split("\n    };\n")[0].replace("\n    ", "\n"), off - row.at
            assert re.search(rf"^    db::{struct}\* m_\w+; +// \+0x{off:X}  ", where, re.M), (cls, off)


NAMED = {                                           # by the game's Lua names and its editor's properties
    ("AISpawnerAmbientNemesis", "m_pFaction"): "Faction_Definition", ("AISpawnerAmbientQuestJob", "m_pJob"): "Quest_Job",
    ("AISpawnerAmbientSet", "m_pAreaRecord"): "AI_SpawnAmbientAlarmArea", ("AISpawnerAmbientSet", "m_pScenarioSetup"): "AI_SpawnScenarioSetup",
    ("AISpawnerVignetteSet", "m_pGatherParams"): "AI_GatherParams", ("AlarmAreaListener", "m_pAlarmAreaRecord"): "AI_SpawnAmbientAlarmArea",
    ("CCharacter", "m_pSpawnAlarmArea"): "AI_SpawnAmbientAlarmArea", ("CombatProp", "m_pDefaultState"): "Combat_AppliedState",
    ("InventoryItemUISpawner", "m_pItem"): "Inventory_Item", ("NPC", "m_pDisptachConfig"): "AI_DispatchConfig", ("Quest", "m_pQuestRecord"): "Quest_Quest",
    ("Quest", "m_pQuestOverride"): "Quest_Quest",
    ("WeatherAtmosphereController", "m_pForecast"): "Weather_Forecast", ("WorldUIRegionPoint", "m_pRegion"): "Region_Region"}


def test_control_the_names_other_rules_give_say_the_same():
    """What names these members has nothing to do with what types them."""
    text = dict(_headers())
    assert {k: re.search(rf"^ +db::(\w+)\* {k[1]}; +// \+0x\w+  derived$", text[f"{k[0]}.hpp"], re.M)[1] for k in NAMED} == NAMED


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_a_member_is_read_through_to_its_record():
    """With the header of the records its type is in; without it the struct is only named."""
    code = """#include "sow/sow.hpp"
{include}
float TurnSpeed(const sow::CombatProjectile& p) {{ return p.m_pRangedWeaponData->GetMaxTurnSpeed(); }}
"""
    ok, out = compile_check(os.path.join(ROOT, "include"), code.format(include='#include "sow/db/Inventory.hpp"\nconst char* NameOf(const sow::NPC& n) { return n.m_pUnk0050->RecordName(); }'))
    assert ok, out[-2000:]
    ok, out = compile_check(os.path.join(ROOT, "include"), code.format(include=""))
    assert not ok and "sow::db::Inventory_RangedWeaponData" in out
