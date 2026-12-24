# SPDX-License-Identifier: MIT
"""Which parameters and results are records of the database (sdkgen/recordparams.py, roadmap 3.21): what the walk says of a parameter handed to a
getter, on small hand-assembled functions; the rules on made-up functions; the declarations; the committed data and headers."""

import glob
import json
import os
import re
import types

import pytest

from sdkgen import emit_cpp, recordparams
from sdkgen.categories import as_settings
from sdkgen.cppcheck import compile_check, find_vcvars
from sdkgen.facts import Member, parse_type
from sdkgen.flowgraph import FlowGraph
from sdkgen.objwalk import ObjWalks
from sdkgen.recordparams import Records, Shown, by_type, compare, compare_line, held, looked_up, members, note, read, report, returned, rows, tells, types_in
from test_recordtypes import SETTINGS, TYPES
from test_setnames import made
from test_startup import RET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]
STEAM, GOG = BUILDS
HIT, LOW, BASE, SIDE, BLOW = "Combat.Hit/Hit", "Combat.Low/Low", "Combat.Base/Base", "Combat.Side/Side", "Combat.Hit/Blow"

# -- what a function does with its parameters ----------------------------------------------------------
IN, OUT = ["53", "4883EC20", "488BD9"], ["4883C420", "5B", RET]         # rbx = the first parameter
CODE = {
    "hit": ["8B01", RET], "low": ["8B4104", RET], "search": ["0FB601", RET],    # two getters, and the search for a setting
    "one": [("E9", "hit")], "second": ["488BCA", ("E9", "hit")], "fourth": ["498BC9", ("E9", "low")],
    "deep": ["4883EC28", ("E8", "second"), "4883C428", RET],            # hands its second on to what hands it to the getter
    "beside": ["488BD1", "33C9", ("E9", "hit")],                        # ... its first, but not as the record
    "inside": ["4883C108", ("E9", "hit")], "member": ["488B4908", ("E9", "hit")],       # the address of a place in it; what a place holds
    "asks": [("E9", "search")],
    "both": [*IN, ("E8", "hit"), "488BCB", ("E8", "low"), "488BCB", ("E8", "search"), *OUT],
    "none": ["33C0", RET],
}


def test_what_a_function_hands_its_parameters_to():
    """A getter says the type, the search none; by its own calls and those of what it hands one on to; only the parameter itself, as the record."""
    reader, sym = made(CODE, const=bytes(0x10), data=bytes(0x10))
    walks, takes = ObjWalks(reader, FlowGraph(reader)), {sym["hit"]: HIT, sym["low"]: LOW}
    got = read(walks, [sym[n] for n in CODE if n not in ("hit", "low", "search")], takes, sym["search"])
    hit, low, search = {HIT: sym["hit"]}, {LOW: sym["low"]}, {"": sym["search"]}
    names = {a: n for n, a in sym.items()}
    assert {names[f]: of for f, of in got.items()} == {"one": {0: hit}, "second": {1: hit}, "deep": {1: hit}, "fourth": {3: low}, "asks": {0: search}, "both": {0: {**hit, **low, **search}}}
    assert read(walks, [sym["asks"]], takes, None) == {}
    doc = rows({0x20: {1: {LOW: 0x9, "": 0x7}, 0: {HIT: 0x10}}}, {0x30: ("[Quest/Quests]", "rax", 8), 0x10: ("Setup.Hit", "rax", 8)})
    assert doc == {"params": {"0x20": {"0": {HIT: "0x10"}, "1": {"": "0x7", LOW: "0x9"}}}, "returns": {"0x10": "Setup.Hit", "0x30": "[Quest/Quests]"}}
    assert json.dumps(doc) == json.dumps(json.loads(json.dumps(doc)))


# -- what Lua looks up ---------------------------------------------------------------------------------
def param(position, arg, **more):
    return {"position": position, "arg": arg, "width": 8, "conv": [], **more}


def lua(cls, name, *flows, fetch=None, **more):
    """A Lua method: `fetch`: {an argument: the category it is looked up in}, and an argument 9 that is no record."""
    args = {"1": {"status": "self"}, "9": {"fetch": {"by": "0x1"}}, "8": {"fetch": None}, **{str(k): {"fetch": {"category": c}} for k, c in (fetch or {}).items()}}
    return {"class": cls, "member": name, "args": args, "flows": list(flows), **more}


def calls(f, *params):
    return {"target": {"kind": "call", "function": f}, "params": list(params)}


def test_what_the_lua_methods_look_up():
    """By the function called or the slot; a category not known is one too; an argument converted, passed by reference or that is no record says nothing,
    nor does what a call made of it (System:CacheLoadWorldVideo hands on the movie of the loading screen it looks up)."""
    slot, field = {"target": {"kind": "slot", "slot": 5}, "params": [param(2, 2)]}, {"target": {"kind": "field", "offset": "0x8", "owner": "self"}, "params": [param(1, 2)]}
    got = looked_up([lua("C", "A", calls("0x10", param(1, 1), param(2, 2), param(3, 3), param(4, 9), param(5, 8)), slot, field, fetch={2: "Hits", 3: None}),
                     lua("C", "B", calls("0x10", param(2, 2)), fetch={2: "Lows"}),
                     lua("C", "D", calls("0x11", param(2, 2, conv=["cvtsi2ss"]), param(3, 2, by_reference=True), param(4, 2, through=["0x12"])), fetch={2: "Hits"}), {"class": "C", "member": "E", "args": {}}])
    assert got == {("0x10", None): {1: {"Hits", "Lows"}, 2: {None}}, ("C:A", 5): {1: {"Hits"}}}


def test_what_lua_hands_a_functions_parameters():
    """A record of one category, by the function called, or by every one a slot's call may reach; none where two methods look in two categories, where one's
    is not known, or behind no class. The rows name a category by its global, or by its name once `categories.name` has been run."""
    def cls(name, parent, children, *slots):
        return {"name": name, "parent": parent, "children": children, "vtable": {"status": "resolved", "slots": list(slots)}}
    classes = [cls("A", None, ["B"], "0x1", "0x10"), cls("B", "A", [], "0x1", "0x11"), cls("C", None, [], "0x1", "0x12")]
    slot = {"target": {"kind": "slot", "slot": 1}, "params": [param(2, 2)]}
    rows = [lua("A", "Set", slot, fetch={2: "0x70"}), lua("B", "Go", calls("0x20", param(2, 2), param(3, 3)), fetch={2: "0x70", 3: "0x78"}),
            lua("B", "On", calls("0x20", param(2, 2), param(3, 3)), fetch={2: "Hits", 3: "0x70"}), lua("B", "No", calls("0x21", param(2, 2)), fetch={2: "0x79"}),
            lua("Free", "Do", slot, fetch={2: "0x70"})]
    held, selves = {"Hits": "0x70", "Lows": "0x78"}, [{"class": r["class"], "member": r["member"], "self_class": r["class"] if r["class"] != "Free" else None} for r in rows]
    hit = (None, ("setting", "[Hits]", 8), None, None, None, None, None, None)
    assert tells(rows, selves, classes, held) == {0x10: hit, 0x11: hit, 0x20: hit, 0x21: (None,) * 8}


# -- the rules -----------------------------------------------------------------------------------------
KINDS = {"Hits": {"type": HIT}, "Lows": {"type": LOW}, "Sides": {"type": SIDE}, "Blows": {"type": BLOW}}        # "Else": a category of no known type


def known(params=None, returns=None, bindings=(), gog=None):
    """Records of two builds that say the same, but for what `gog` replaces of the second's functions ({"params", "returns"})."""
    said = {"params": params or {}, "returns": returns or {}}
    docs = {STEAM: {"records": said, "bindings": list(bindings)}, GOG: {"records": {**said, **(gog or {})}, "bindings": list(bindings)}}
    return Records(docs, KINDS, TYPES, {**SETTINGS, **as_settings(["Hits", "Lows", "Sides", "Blows", "Else"], KINDS)})


AT = {STEAM: ["0x10"], GOG: ["0x10"]}
CALLS = {b: [("0x10", None)] for b in BUILDS}


def of_reads(*steam, gog=None, bindings=()):
    """What is known of parameter 1 of 0x10 (and of 0x11, 0x12, ...: others the call may reach), of what each hands it to."""
    def doc(those):
        return {f"{0x10 + i:#x}": {"1": {t: g for t, g in by}} for i, by in enumerate(those)}
    fs = {b: [f"{0x10 + i:#x}" for i in range(max(len(steam), 1))] for b in BUILDS}
    return known(doc(steam), None, bindings, None if gog is None else {"params": doc(gog)}).parameter(fs, CALLS, 1)


def looks(*categories):
    return [lua("C", f"M{i}", calls("0x10", param(2, 2)), fetch={2: c}) for i, c in enumerate(categories)]


def test_a_parameter_read_as_a_record():
    """The lowest type of all its getters', any implementation's and both builds'; the one they derive from where they lie on several lines; none where they share none."""
    got = of_reads([(HIT, "0x900"), (BASE, "0x1000")], [("", "0x5")])
    assert got == Shown(HIT, "getters of its settings are handed it (steam 0x900, gog 0x900)")
    assert of_reads([(HIT, "0x9")], [(LOW, "0x8")]).type == of_reads([(HIT, "0x9")], gog=[[(LOW, "0x9")]]).type == LOW
    assert of_reads([(LOW, "0x9"), (SIDE, "0x8")]).type == BASE and of_reads([(HIT, "0x9"), (BLOW, "0x8")]).type is None
    assert of_reads([("", "0x5")]) == Shown(None, "the game's search for a setting is handed it")
    assert of_reads([(HIT, "0x9")], gog=[[("", "0x5")]]).type is None, "one build alone shows the type"
    assert of_reads([(HIT, "0x9")], gog=[]) is None is of_reads(), "one build alone shows a record; neither does"


def test_a_parameter_that_lua_looks_up():
    """The type all its categories' records are or derive from, where each one's is known; what the function reads it as goes first."""
    text = "Lua looks it up in a category of the database"
    assert of_reads(bindings=looks("Lows")) == Shown(LOW, text, ("Lows",)) and of_reads(bindings=looks("Lows", "Hits", "Hits")) == Shown(HIT, text, ("Hits", "Lows"))
    assert of_reads(bindings=looks("Hits", "Blows")) == Shown(None, text, ("Blows", "Hits"))
    assert of_reads(bindings=looks("Hits", "Else")) == Shown(None, "Lua looks it up in the database", ("Else", "Hits"))
    assert of_reads(bindings=looks(None, "Hits")) == Shown(None, "Lua looks it up in the database", ("Hits",))
    assert of_reads([(BASE, "0x9")], bindings=looks("Lows")) == Shown(BASE, "getters of its settings are handed it (steam 0x9, gog 0x9)", ("Lows",)), "it needs no more"
    assert of_reads([(HIT, "0x9")], gog=[[("", "0x5")]], bindings=looks("Lows")).type == LOW
    k = known(bindings=looks("Hits"))
    assert k.parameter(AT, CALLS, 2) is None and k.parameter(AT, {STEAM: CALLS[STEAM]}, 1) is None and k.parameter(AT, {}, 1) is None


def test_what_a_function_returns():
    """A record of one category, or what a setting leads to, by every function the call may reach on both builds."""
    both = {b: ["0x10", "0x11"] for b in BUILDS}
    assert known(returns={"0x10": "[Hits]"}).result(AT) == Shown(HIT, "it returns those of the category Hits", ("Hits",))
    assert known(returns={"0x10": "Setup.Hit"}).result(AT) == Shown(HIT, "it returns that of the setting Setup.Hit")
    k = known(returns={"0x10": "[Lows]", "0x11": "[Hits]"})
    assert k.result(both) == Shown(HIT, "it returns those of the category Hits or those of the category Lows", ("Hits", "Lows"))
    assert known(returns={"0x10": "[Lows]", "0x11": "[Else]"}).result(both).type is None and known(returns={"0x10": "[Else]"}).result(AT).categories == ("Else",)
    assert known(returns={"0x10": "[Hits]"}).result(both) is None and known(returns={"0x10": "[Hits]"}, gog={"returns": {}}).result(AT) is None
    assert known().result({}) is None


SIG = {"params": [("void*", "pA"), ("uint64", "nA2"), ("float", "fB"), ("CCharacter*", "pC")], "ret": "void*", "void_if_unused": False}


def test_a_signature_takes_the_types():
    """A pointer or eight bytes of no type; its name keeps its words, another's prefix goes; a parameter with a type of its own keeps it."""
    of = {"0x10": {str(i): {HIT: "0x9"} for i in range(5)}}
    k = known(of, {"0x10": "[Lows]"})
    got = k.signature(SIG, AT, CALLS, 1)
    assert got["params"] == [("db::Combat_Hit*", "pA"), ("db::Combat_Hit*", "pA2"), ("float", "fB"), ("CCharacter*", "pC")] and got["ret"] == "db::Combat_Low*"
    assert got["void_if_unused"] is False and [n for n, _s in got["records"]] == ["pA", "pA2", "result"] and SIG["params"][0] == ("void*", "pA")
    assert k.signature({**SIG, "ret": "void"}, AT, CALLS, 1)["ret"] == "void" and k.signature({**SIG, "ret": None}, AT, CALLS, 1)["ret"] is None
    member = {"type": BASE, "how": "a getter of its settings is handed it"}                                     # what a member holds that the function returns
    assert k.signature(SIG, AT, CALLS, 1, member)["ret"] == "db::Combat_Base*" and k.signature(SIG, AT, CALLS, 1, {**member, "type": None})["ret"] == "db::Record*"
    one = known({"0x10": {"0": {HIT: "0x9"}, "2": {"": "0x5"}}})                                                # a function without an object: its first in rcx
    assert [t for t, _n in one.signature(SIG, AT, CALLS, 0)["params"]] == ["db::Combat_Hit*", "uint64", "float", "CCharacter*"]
    assert [t for t, _n in one.signature(SIG, AT, CALLS, 1)["params"]] == ["void*", "db::Record*", "float", "CCharacter*"]
    part = {**SIG, "reads": [("rdx", None, True), ("r8", "void*", False), ("xmm3", "float", False)], "params": [("uint64", "n1"), ("void*", "p2"), ("float", "f3")]}   # what a comment says of an open list
    assert k.signature(part, AT, CALLS, 1)["reads"] == [("rdx", "db::Combat_Hit*", True), ("r8", "db::Combat_Hit*", False), ("xmm3", "float", False)] and part["reads"][0][1] is None
    assert "reads" not in got and known().signature(part, AT, CALLS, 1) == part
    assert "records" not in known().signature(SIG, AT, CALLS, 1) and known().signature(SIG, AT, CALLS, 1) == SIG


def test_a_parameter_nothing_names_is_called_by_its_type():
    """By the exe's own name of it (`Hit` of Combat.Hit/Hit), in its comment too; where two would have one name, a Lua method's among them, none does; a
    record of no known type and what is no record keep theirs."""
    def named(*names, reads=((HIT, 1), (LOW, 2), (BLOW, 3))):
        got = known({"0x10": {str(i): {t: "0x9"} for t, i in reads}}).signature({**SIG, "params": [("void*", n) for n in names]}, AT, CALLS, 1)
        assert [n for n, _s in got["records"] if n != "result"] == [n for (t, n) in got["params"] if t.startswith("db::")]
        return [n for _t, n in got["params"]]
    assert named("pArg1", "pArg2", "pArg3", "pArg4") == ["pHit", "pLow", "pBlow", "pArg4"] and named("pTarget", "pArg2") == ["pTarget", "pLow"]
    assert named("pArg1", "pArg2", "pArg3", reads=((HIT, 1), (HIT, 2), (LOW, 3))) == ["pArg1", "pArg2", "pLow"]
    assert by_type([("db::A_B_C*", "pArg1")], [("pArg1", Shown("A.B/B_C 2", "why"))]) == ([("db::A_B_C*", "pBC2")], [("pBC2", Shown("A.B/B_C 2", "why"))])
    assert named("pArg1", "pHit", reads=((HIT, 1),)) == ["pArg1", "pHit"] and named("pArg1", "pHitArg2", reads=(("", 1), (LOW, 2))) == ["pArg1", "pHitArg2"]


def test_the_functions_of_a_class():
    """By name on each build, whatever its address; what returns a member of its object that leads to a record returns that."""
    said = {STEAM: ({"0x10": {"1": {HIT: "0x9"}}}, {}), GOG: ({"0x70": {"1": {HIT: "0x8"}}}, {})}
    k = Records({b: {"records": {"params": p, "returns": r}, "bindings": []} for b, (p, r) in said.items()}, KINDS, TYPES, SETTINGS)
    f = {"class": "C", "name": "C::Set", "params": [("void*", "pA")], "ret": "void*", "evidence": ["C:Set"], "path": {"offsets": ["0x18"]}}
    at, record = {STEAM: {"C::Set": "0x10"}, GOG: {"C::Set": "0x70"}}, {"C::Set": {"type": LOW, "how": "why"}}
    got = k.functions({"C": [f]}, at, 1, record)["C"][0]
    assert (got["params"], got["ret"], got["name"]) == ([("db::Combat_Hit*", "pA")], "db::Combat_Low*", "C::Set")
    assert k.functions({"C": [f]}, at, 1)["C"][0]["ret"] == "void*" and k.functions({"C": [f]}, {**at, GOG: {"C::Set": "0x71"}}, 1)["C"][0] == f
    assert k.functions({"C": [f]}, at, 1, {"C::Get": record["C::Set"]})["C"][0]["ret"] == "void*", "another's"
    assert k.method({**f, "at": {STEAM: "0x10", GOG: "0x70"}})["params"] == [("db::Combat_Hit*", "pA")]


def test_what_a_getter_returns():
    """The record a member of its object leads to, a base's too, or one of what a member leads on to: an object of a class, by that class's own members and by what is
    known through this pointer alone, or one of none, by its places."""
    objects = {"Low+0x20": {"is": "Quest", "pointers": [("Low", 0x20)]}, "Base+0x8": {"is": None, "pointers": [("Base", 8)]}}
    parts = {"Base": (0, 0x10), "Low": (0x10, 0x30), "Quest": (0, 0x40)}

    def owner(cls, off):
        return next((c for c in {"Low": ("Low", "Base")}.get(cls, (cls,)) if parts[c][0] <= off < parts[c][1]), None)
    held = {("Base", 0): "a", ("Low", 0x18): "b", ("Quest", 8): "c", ("Base+0x8", 0x70): "d", ("Low+0x20", 0x50): "e"}
    ways = {"base": [0], "own": [0x18], "on": [0x20, 8], "of_no_class": [8, 0x70], "past": [0x20, 0x50], "no_record": [0x20], "nowhere": [0x18, 8], "too_far": [0x20, 8, 8], "else": [0x20, 0x10]}
    rows = {"Low": [{"class": "Low", "name": n, "path": {"offsets": [hex(x) for x in way]}} for n, way in ways.items()] + [{"class": "Low", "name": "none", "path": None}, {"class": "Low", "name": "no"}]}
    assert returned(rows, held, objects, owner) == {"base": "a", "own": "b", "on": "c", "of_no_class": "d", "past": "e"}


def test_the_functions_of_a_slot():
    """Every class's that a call may reach, those of the declarations judged together too; the Lua methods that call it say what they look up."""
    def cls(parent, children, *slots):
        return {"name": "", "parent": parent, "children": children, "vtable": {"status": "resolved", "slots": list(slots)}}
    classes = {"B": cls(None, ["C"], "0x1", "0x10"), "C": cls("B", [], "0x2", "0x11"), "D": cls(None, [], "0x3", "0x12")}
    same = {"params": [("void*", "p1")], "ret": None, "evidence": []}
    reads = {f"{f:#x}": {"1": {t: "0x9"}} for f, t in ((0x10, BASE), (0x11, LOW), (0x12, HIT))}
    k, plan = known(reads, bindings=[lua("C", "Do", {"target": {"kind": "slot", "slot": 1}, "params": [param(2, 2)]}, fetch={2: "Hits"})]), {b: classes for b in BUILDS}
    got = k.slots({("B", 1): same, ("C", 1): same, ("D", 0): same, ("C", 0): {**same, "evidence": ["C:Do"]}, ("D", 1): {**same, "same_as": [("B", 1)]}}, plan)
    assert {key: g["params"][0][0] for key, g in got.items()} == {**dict.fromkeys((("B", 1), ("C", 1), ("D", 1)), "db::Combat_Low*"), ("D", 0): "void*", ("C", 0): "void*"}
    k = known({}, bindings=[lua("C", "Do", {"target": {"kind": "slot", "slot": 1}, "params": [param(2, 2)]}, fetch={2: "Hits"})])
    assert k.slots({("B", 1): {**same, "evidence": ["C:Do"]}}, plan)["B", 1]["params"] == [("db::Combat_Hit*", "p1")] and k.slots({("B", 1): same}, plan)["B", 1] == same


# -- the members ---------------------------------------------------------------------------------------
def member(name, off, typ, *proof):
    cpp, n, size, align, _t = parse_type(typ, ("C",))
    return Member(cls="C", offset=off, name=name, type=typ, cpp_type=cpp, count=n, size=size, align=align, status="MEASURED", evidence="Why.", derived=True, proof=list(proof))


def field(off, *params, owner="self"):
    return {"target": {"kind": "field", "offset": f"{off:#x}", "owner": owner}, "params": list(params)}


def pushes(form="record", **value):
    return {"results": [{"pushes": [{"form": form, "value": value}]}]}


def test_where_a_lua_method_keeps_a_record():
    """Stored there by itself, whole and in its own object, or by the method it calls; or pushed as a record from there, by itself or by what that returns."""
    assert held(lua("C", "Set", field(0x18, param(1, 2)), field(0x20, param(1, 3)), fetch={2: "Hits", 3: None}), None) == {0x18: ["Hits"], 0x20: [""]}
    for f in (field(0x18, param(1, 9)), field(0x18, param(1, 2), owner="other"), field(0x18, param(1, 2, conv=["cvtsi2ss"])), field(0x18, param(1, 2, width=4)), field(0x18, param(1, 2, through=["0x12"])), calls("0x10", param(2, 2))):
        assert held(lua("C", "Set", f, fetch={2: "Hits"}), None) == {}, f
    stores = {"function": "0x10", "stored": {"2": [{"offsets": ["0x28"]}, {"offsets": ["0x30", "0x8"]}], "3": [{"offsets": ["0x38"]}]}, "path": {"offsets": ["0x40"]}}
    assert held(lua("C", "Set", fetch={2: "Hits"}), stores) == {0x28: ["Hits"]}
    here = {"kind": "field", "owner": "self", "offset": "0x18"}
    assert held(lua("C", "Get", **pushes(**{"from": "field", "field": here, "conv": []})), None) == {0x18: []}
    assert held(lua("C", "Get", **pushes(**{"from": "call", "call": {"function": "0x10"}})), stores) == {0x40: []}
    for no in (pushes("number", **{"from": "field", "field": here, "conv": []}), pushes(**{"from": "field", "field": {**here, "owner": "x"}, "conv": []}), pushes(**{"from": "field", "field": here, "conv": ["setne"]}),
               pushes(**{"from": "call", "call": {"function": "0x11"}}), pushes(), {"results": [{"pushes": [{}]}]}):
        assert held(lua("C", "Get", **no), stores) == {}, no
    assert held(lua("C", "Get", **pushes(**{"from": "call", "call": {"function": "0x10"}})), {**stores, "path": {"offsets": ["0x40", "0x8"]}}) == {}


def test_a_member_that_holds_a_record_is_a_pointer_to_one():
    """Named by an accessor that keeps a record there, or by a property that is one: a number becomes a pointer with the pointer's name; every other keeps its type."""
    ms = [member("m_nBuff", 0x18, "uint64", "lua:C.Set"), member("m_pBuff", 0x20, "ptr", "lua:C.Other"), member("m_nCount", 0x28, "uint32", "lua:C.Set"), member("m_nElse", 0x30, "uint64", "lua:C.Set"),
          member("m_nJob", 0x38, "uint64", "prop:C.Job"), member("m_nText", 0x40, "uint64", "prop:C.Text"), member("m_nMoved", 0x48, "uint64", "prop:C.Job")]
    bindings = [lua("C", "Set", field(0x18, param(1, 2)), field(0x28, param(1, 2)), fetch={2: "Hits"}), lua("C", "Other", fetch={2: "Lows"}, evidence=[])]
    functions = [{"function": "0x10", "evidence": ["C:Other"], "stored": {"2": [{"offsets": ["0x20"]}]}, "path": None}]
    props = [{"class": "C", "property": "Job", "offset": "0x38", "type": "record"}, {"class": "C", "property": "Text", "offset": "0x40", "type": "string"}]
    assert members({"C": ms}, bindings, functions, props) == 3
    assert [(m.name, m.cpp_type) for m in ms] == [("m_pBuff", "db::Record*"), ("m_pBuff", "db::Record*"), ("m_nCount", "uint32"), ("m_nElse", "uint64"), ("m_pJob", "db::Record*"), ("m_nText", "uint64"), ("m_nMoved", "uint64")]
    assert ms[0].type == "record:Record" and ms[0].evidence == "Why. It leads to a record, which Lua looks up in Hits." and ms[4].evidence == "Why. It leads to a record." and ms[3].evidence == "Why."


# -- the declarations ----------------------------------------------------------------------------------
def test_what_a_comment_says():
    """The categories a mod finds such a record in, three at most."""
    many = tuple("ABCDE")
    assert note({"records": [("pA", Shown(HIT, "why", ("Hits",))), ("pB", Shown(None, "why")), ("result", Shown(None, "why", many))]}) == "; pA: of Hits; result: of A, B, C and 2 more"
    assert note({"records": [("pA", Shown(None, "why", many[:3]))]}) == "; pA: of A, B, C" and note({}) == ""
    assert types_in([{"ret": None, "params": [("db::A*", "p"), ("float", "f")]}, {"ret": "db::B*", "params": []}]) == ["", "db::A*", "float", "db::B*"]


def test_the_builds_together():
    """A function by its name, a slot by its class's; an argument by its Lua method; a function one build alone names is not compared."""
    def cat(params, category="Hits", name="C::Set", f="0x10"):
        return {"arguments": {"records": {"params": params, "returns": {}}, "functions": {"functions": [{"name": name, "function": f}], "statics": [{"name": "S::Go", "function": "0x90"}]},
                              "bindings": [lua("C", "Set", fetch={2: category})]},
                "classes": [{"name": "C", "vtable": {"status": "resolved", "slots": ["0x1", "0x20"]}}, {"name": "D", "vtable": {"status": "abstract", "slots": ["0x90"]}}]}
    one = cat({"0x10": {"1": {HIT: "0x9", "": "0x8"}}, "0x20": {"2": {"": "0x8"}}, "0x90": {"0": {LOW: "0x9"}}, "0x99": {"0": {LOW: "0x9"}}})
    two = cat({"0x70": {"1": {HIT: "0x1"}}, "0x20": {"2": {"": "0x8"}}, "0x90": {"0": {LOW: "0x9"}}}, f="0x70")
    assert compare(one, two) == {"parameters": 3, "typed": 2, "looked": 1, "differ": []} and compare_line(compare(one, two)).endswith("| 3 read alike, 2 of them by getters of a type; "
                                                                                                                                      "1 arguments of the Lua methods looked up in one category; 0 differ  |")
    assert compare(one, cat({"0x70": {"1": {LOW: "0x1"}}, "0x20": {}}, f="0x70"))["differ"] == ["C slot 0x1 2", "C::Set 1", "S::Go 0"]
    assert compare(one, cat({"0x20": {"2": {"": "0x8"}}, "0x90": {"0": {LOW: "0x9"}}}, name="C::Else"))["differ"] == []
    assert compare(one, cat({**two["arguments"]["records"]["params"]}, "Lows", f="0x70"))["differ"] == ["Lua C:Set 2"]
    assert compare(two, one)["differ"] == []


def test_the_report():
    sigs = [("C::B", {"records": [("pA", Shown(HIT, "why", ("Hits", "Lows"))), ("result", Shown(None, "so"))]}), ("C slot 0x1", {"records": [("p1", Shown(LOW, "that"))]}), ("D", {})]
    text = "\n".join(report(sigs, KINDS, 9, ["Odd: A, B"]))
    assert "## Parameters and results that are records of the database (3, 2 of them of a known type)" in text and "of 4 of the 9 categories are of a known type" in text
    assert f"| C slot 0x1 | p1 | {LOW} | that |  |\n| C::B | pA | {HIT} | why | Hits, Lows |\n| C::B | result | not known | so |  |\n" in text
    assert text.endswith("Categories whose name and getters say two types: Odd: A, B.") and report(sigs, {}, 9, [])[-1].endswith(": none.") and report([("D", {})], KINDS, 9, []) == []


def test_a_header_declares_what_its_functions_take():
    ms = {"name": "S", "f": [{"name": "S::Go", "params": [("db::Combat_Hit*", "pHit"), ("CCharacter*", "pWho")], "ret": "db::Record*", "evidence": ["S:Go"], "at": [("Steam", "0x1")],
                              "status": "proven", "method": "Go", "records": [("pHit", Shown(HIT, "why", ("Hits",)))]}]}
    text = emit_cpp.script_header(ms["name"], ms["f"])
    assert "namespace sow {\nnamespace db {\nstruct Combat_Hit;\nstruct Record;\n}  // namespace db\nclass CCharacter;\n}" in text and "// Lua S:Go; Steam 0x1; pHit: of Hits\n" in text


# -- the committed data and headers --------------------------------------------------------------------
def committed(build, name):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def cats():
    return {b: {"arguments": committed(b, "arguments"), "classes": committed(b, "classes")["classes"], "database": committed(b, "database")} for b in BUILDS}


def headers():
    out = {}
    for path in glob.glob(os.path.join(ROOT, "include", "sow", "**", "*.hpp"), recursive=True):
        with open(path, encoding="utf-8") as f:
            out[os.path.relpath(path, os.path.join(ROOT, "include", "sow")).replace(os.sep, "/")] = f.read()
    return out


def test_the_builds_agree(cats):
    """On every parameter that is a record, the type it is read as, and the category of every argument looked up; so on how many functions return one of which."""
    assert compare(*cats.values()) == {"parameters": 148, "typed": 89, "looked": 455, "differ": []}
    given = [sorted(c["arguments"]["records"]["returns"].values()) for c in cats.values()]
    assert given[0] == given[1] and len(given[0]) == 467


def test_the_declarations_in_the_headers():
    """A parameter by what Lua looks it up in, one of a slot, one of a saved object's, a result; each header declares the structs its own code names."""
    text = headers()
    character = text["classes/CCharacter.hpp"]
    assert re.search(r"    // Lua CCharacter:ApplyBuff; Steam 0x\w+, Gog 0x\w+; pBuff: of Combat/Buffs\n    SOW_UNPROVEN_RESULT void ApplyBuff\(db::Combat_Buff\* pBuff\) \{", character)
    assert re.search(r"virtual void ClearMount\(db::Combat_MountData\* pMount\);  // slot 0x4F, Lua CCharacter:ClearMount; pMount: of Combat/MountData\n", character)
    assert re.search(r"    // Steam 0x\w+, GOG 0x\w+; pFortUpgradeDefinition: of Faction/FortUpgrade/Definitions\n    SOW_UNPROVEN_RESULT void EquipFortUpgrade\(void\* pArg1, db::Faction_FortUpgradeDefinition\* pFortUpgradeDefinition\) \{", text["saved.hpp"])
    relay = text["classes/QuestRelay.hpp"]
    assert "    db::Quest_Quest* GetQuestRecord() {\n" in relay and "    db::AI_SpawnAmbientArea* GetAreaRecord() {\n" in relay  # members of what the relay leads to
    code = {n: re.sub(r"//.*", "", t) for n, t in text.items() if n.startswith(("classes/", "script/", "views/"))}
    for n, t in code.items():
        head = re.search(r"^namespace db \{\n((?:struct \w+;\n)+)\} *$", t, re.M)
        assert set(re.findall(r"\bdb::(\w+)", t)) == set(re.findall(r"struct (\w+);", head[1]) if head else ()), n
    assert "slot 0x39, 2 implementations; takes at least rdx (db::Client_VisionMode*); " in character
    takes = [x for t in code.values() for x in re.findall(r"\bdb::(\w+)\* p\w+[,)]", t)]
    assert (len(takes), takes.count("Record")) == (262, 24)


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
@pytest.mark.parametrize("name, compiles", [("Combat_Buff", True), ("Quest_Quest", False)])
def test_a_mod_hands_on_a_record_it_finds(name, compiles):
    ok, out = compile_check(os.path.join(ROOT, "include"), f"""#include "sow/sow.hpp"
#include "sow/db/Combat.hpp"
#include "sow/db/Quest.hpp"
#pragma warning(disable : 4996)  // its result is not proven
void Strengthen(sow::CCharacter* who) {{ who->ApplyBuff(sow::db::Find<sow::db::{name}>("Some")); }}
""")
    assert ok == compiles, out[-2000:]
