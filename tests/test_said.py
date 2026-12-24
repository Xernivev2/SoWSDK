# SPDX-License-Identifier: MIT
"""Functions the exe's own texts name (sdkgen/said.py, roadmap 3.20): which function a text names, whose method it is, its signature, on small
hand-assembled images (no exe needed); both builds together, the IDs and the headers; the committed data; both exes."""

import json
import os

import pytest

from sdkgen import addresses, emit_saved, said
from sdkgen.arguments import Owned, read_said
from sdkgen.catalog import compare as compare_builds, compare_md
from sdkgen.diagnostics import Diagnostics
from sdkgen.pe import PEImage
from sdkgen.savedwork import tail_jumps
from tests.test_diagnostics import CALL, JMP, RET, diag

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ("steam-1.21", "gog-1.21")


# -- what a text names -------------------------------------------------------------------------------
@pytest.mark.parametrize("text, names", [
    ("CUIMgr::Render", ["CUIMgr::Render"]), ("CUIMgr::Render() - no screen", ["CUIMgr::Render"]), ("  no screen in CUIMgr::Render\n", ["CUIMgr::Render"]),
    ("a::b::CUIMgr::Render: %s", ["CUIMgr::Render"]), ("called by CUIMgr::Render", []), ("CUIMgr::Render::Inner", ["Render::Inner"]), ("CUIMgr::R", []),
    ("A::Go in B::Stop", ["A::Go", "B::Stop"])])
def test_the_name_a_text_says(text, names):
    """The name of the function that says it stands first, or after "in"; the class is the innermost."""
    assert said.names_in(text) == names
    assert bool(said.SAYS.search(b"\0" + text.encode() + b"\0")) == bool(names)


def test_a_name_is_one_functions():
    """All the texts that begin with it lie in one function that says no other name; a constructor's is not read here, but it is another name."""
    loads = {"A::Go": [(1, 0x10)], "A::Go() failed": [(2, 0x10), (3, 0x10)], "A::Two": [(4, 0x20)], "A::Two again": [(5, 0x30)], "A::Lost": [(6, 0x40), (7, None)],
             "A::One in B::Both": [(8, 0x50)], "Con::Con": [(9, 0x60)], "Con::~Con": [(10, 0x70)], "Con::Init": [(11, 0x60)], "V::operator +": [(12, 0x80)]}
    found, refused = said.functions(loads)
    assert found == {"A::Go": 0x10}
    assert refused == {"A::Two": "2 functions say it", "A::Lost": "a load of it lies where no function's flow reaches", "A::One": "its function says another name too",
                       "B::Both": "its function says another name too", "Con::Init": "its function says another name too"}


# -- whose method it is ------------------------------------------------------------------------------
def test_the_class_must_be_shown():
    tables = {1: {"rtti": ".?AVA@inner@@"}, 2: {"rtti": None}, 3: {"rtti": ".?AV?$T@H@@"}, 4: {"rtti": ".?AUB@@"}, 5: {"rtti": None}}
    classes = said.class_names(tables, {4: "Known", 5: "NPC"})
    assert classes == {1: "A", 4: "Known", 5: "NPC"}
    found = {"A::Go": 10, "A::In": 11, "A::Far": 12, "A::None": 13, "Known::Up": 14, "A::Unnamed": 15}
    own, refused = said.owned(found, {10: {1, 5}, 11: {5}, 12: {5, 4}, 14: {4}, 15: {2}}, classes)
    assert own == {"A::Go", "Known::Up"}
    assert refused == {"A::In": "its function is a method of NPC", "A::Far": "its function is a method of Known and 1 more"}


# -- on an image -------------------------------------------------------------------------------------
# Go(this, edx): mov eax, [rcx + 8]; add edx, eax; lea r9, "A::Go"; mov [rcx + 8], edx; ret
GO = ["8b4108", "03d0", ("4c8d0d", "A::Go"), "895108", *RET]
CALLS = ["4883ec28", "ba07000000", (CALL, "Go"), "4883c428", *RET]                       # sub rsp, 28h; mov edx, 7; call Go; add rsp, 28h; ret
JUMPS = ["ba09000000", (JMP, "Go")]                                                     # mov edx, 9; jmp Go


def test_a_functions_callers_are_read():
    """The calls of it and the jumps to it that a function ends with; bytes inside another instruction (mov rax, an address with E9 in it) are none."""
    d, sym = diag({"Go": GO, "Calls": CALLS, "Jumps": JUMPS, "Junk": [("48b8e9", "Go"), "000000", *RET]}, ["A::Go"])
    calls = said.CallSites(d.r, d.fg)
    at = sym["Calls"] + 9, sym["Jumps"] + 5
    assert said.callers(d, calls, tail_jumps(d.pe), sym["Go"]) == {(sym["Calls"], 0, at[0], 5, False), (sym["Jumps"], 0, at[1], 5, True)}


def test_what_is_read_of_a_named_function():
    """Its address, whether it is known to be the class's, and its signature; one that is another class's is refused."""
    d, sym = diag({"Go": GO, "Calls": CALLS, "Jumps": JUMPS}, ["A::Go"], {"T": ["Go"]})
    got = said.read(d, {}, {}, tail_jumps(d.pe))
    row, = got["functions"]
    assert (row["name"], row["function"], row["own"], row["calls"], got["refused"]) == ("A::Go", f"{sym['Go']:#x}", False, 2, {})
    assert (row["status"], row["params"]) == ("result", [["rdx", None, 4]]) and set(row) == {"name", "function", "own", "calls", *said.SIGNATURE}
    mine = said.read(d, {sym["Go"]: {sym["T"]}}, {sym["T"]: "A"}, tail_jumps(d.pe))
    assert mine["functions"][0]["own"]
    other = said.read(d, {sym["Go"]: {sym["T"]}}, {sym["T"]: "B"}, tail_jumps(d.pe))
    assert other == {"functions": [], "refused": {"A::Go": "its function is a method of B"}}


def test_the_classes_the_scan_knows():
    """A table is its ClassDef class's, or the class's whose constructor's text names it; nothing is said without the class tables."""
    d, sym = diag({"Go": GO}, ["A::Go"], {"T": ["Go"], "U": ["Go"]})
    census = type("Census", (), {"tables": {sym[t]: {"rtti": None} for t in "TU"}})()
    own = Owned({sym["U"]: "NPC"}, census, None, {sym["Go"]: {sym["T"]}})
    named = [{"class": "A", "table": f"{sym['T']:#x}"}, {"class": "CMgr", "table": None}]
    assert read_said(d, named, own)["functions"][0]["own"] and not read_said(d, [], own)["functions"][0]["own"]
    assert read_said(d, named, own._replace(owners={sym["Go"]: {sym["U"]}}))["refused"] == {"A::Go": "its function is a method of NPC"}
    assert read_said(d, named, None) == {"functions": [], "refused": {}}


# -- the builds together -----------------------------------------------------------------------------
def row(name, at, own=False, status="result", params=(("rdx", "void*", None),), ret=None, calls=1):
    return {"name": name, "function": f"{at:#x}", "own": own, "calls": calls, "status": status, "ret": ret, "ret_proof": "", "params": [list(p) for p in params],
            "params_proof": "", "why": [] if status != "partial" else ["an implementation may read more"]}


def cat(rows, refused=(), workers=None, engine=()):
    slots = [{"function": f"{f:#x}", **({"name": n} if n else {})} for f, n in engine]
    objects = [{"at": "Engine", "tables": [{"offset": "0x0", "slots": slots}]}] if engine else []
    return {"arguments": {"said": {"functions": list(rows), "refused": {n: "2 functions say it" for n in refused}}}, "classes": [],
            "savedwork": {"workers": workers or {}}, "engine": {"objects": objects}}


def test_both_builds_must_name_it():
    a = cat([row("A::Go", 0x10, own=True), row("A::Lead", 0x20), row("A::Half", 0x30, own=True), row("Mgr::Save", 0x40), row("Mgr::Other", 0x50), row("A::Only", 0x60)],
            workers={"0x40": {"0": "Mgr"}, "0x50": {"0": "Faction", "1": "Mgr"}})
    b = cat([row("A::Go", 0x11, own=True, calls=4), row("A::Lead", 0x21), row("A::Half", 0x31), row("Mgr::Save", 0x41), row("Mgr::Other", 0x51), row("A::More", 0x61)],
            refused=["A::Only"], workers={"0x41": {"0": "Mgr"}, "0x51": {"0": "Mgr"}})
    those, against = said.together({"s": a, "g": b})
    assert {n: r["how"] for n, r in those.items()} == {"A::Go": "own", "A::Lead": None, "A::Half": None, "Mgr::Save": "saved", "Mgr::Other": None} and against == []
    assert those["A::Go"]["at"] == {"s": "0x10", "g": "0x11"} and those["A::Go"]["calls"] == 4
    assert said.ids({"s": a, "g": b}) == {"s": {"A::Go": "0x10", "Mgr::Save": "0x40"}, "g": {"A::Go": "0x11", "Mgr::Save": "0x41"}}
    assert said.alone({"s": a, "g": b}) == {"A::More": ("g", "0x61")}, "one the other build has a text of, but refuses, is no one build's"
    assert said.alone({"s": a}) == {} and said.together({}) == ({}, [])


def test_the_engines_functions_are_declared_there():
    those, _against = said.together({"s": cat([row("H::Set", 0x10), row("H::Get", 0x20)], engine=[(0x10, "Set"), (0x20, None)]), "g": cat([row("H::Set", 0x11), row("H::Get", 0x21)])})
    assert list(those) == ["H::Get"]


def test_the_builds_signatures_are_one():
    s, g = cat([row("A::Go", 0x10, status="partial", params=[("rdx", None, 4)])]), cat([row("A::Go", 0x11, params=[("rdx", "int32", 4)], ret="bool", status="proven")])
    got = said.together({"s": s, "g": g})[0]["A::Go"]
    assert (got["status"], got["ret"], got["params"]) == ("proven", "bool", [["rdx", "int32", 4]])
    bad = cat([row("A::Go", 0x11, params=[("rdx", "int32", 4)], ret="float", status="proven")])
    assert said.compare(g, bad)["differ"] == ["A::Go: it returns bool or float"]
    r = compare_builds(dict(_whole(g)), dict(_whole(bad)))
    assert not r["agree"] and "1 signatures differ A::Go: it returns bool or float |" in compare_md(r)
    r = compare_builds(dict(_whole(s)), dict(_whole(g)))
    assert r["said"]["differ"] == [] and "| Functions the exe's own texts name (roadmap 3.20) | 1 alike, 0 of them shown" in compare_md(r)


def _whole(c):
    """A catalog compare() takes: no class, no binding."""
    from tests.test_diagnostics import cat as catalog, data
    out = catalog("x", data())
    return {**out, "arguments": {**out["arguments"], "said": c["arguments"]["said"]}}


def test_the_ids_are_the_confirmed_functions():
    cats = {"s": cat([row("A::Go", 0x10, own=True), row("A::Lead", 0x20)]), "g": cat([row("A::Go", 0x11, own=True), row("A::Lead", 0x21)])}
    assert addresses.of_builds(cats) == {"s": {"A::Go": "0x10"}, "g": {"A::Go": "0x11"}}
    assert addresses.pair_ids(*cats.values())["both"] == 1
    got = addresses.addresses_json(dict(cats["s"], build={}), {"A::Go": "0x10"}, "sdkgen")
    assert got["ids"] == {"A::Go": "0x10"} and got["counts"]["methods"] == 1
    lua = dict(cats["s"], arguments=dict(cats["s"]["arguments"], functions={"functions": [{"name": "A::Go", "function": "0x99", "evidence": ["A:Go"]}]}))
    assert addresses.of_builds({"s": lua, "g": cats["g"]})["s"]["A::Go"] == "0x99", "a function Lua names keeps its own"


# -- the headers and the reports ---------------------------------------------------------------------
def test_a_saved_objects_functions_are_declared():
    """In its struct: the confirmed ones whose parameters are known to the last."""
    those = {"Mgr::Equip": {"at": {"steam-1.21": "0x10", "gog-1.21": "0x20"}, "how": "saved", **row("", 0, params=[("rdx", "void*", None), ("r8", None, 4)])},
             "Mgr::Part": {"at": {}, "how": "saved", **row("", 0, status="partial")}, "Mgr::Lead": {"at": {}, "how": None, **row("", 0)},
             "Other::Go": {"at": {}, "how": "saved", **row("", 0)}, "Mgr::Table": {"at": {}, "how": "own", **row("", 0)}}
    f, = said.methods_of(those, "Mgr")
    assert (f["method"], f["status"], f["ret"], f["params"]) == ("Equip", "result", None, [("void*", "pArg1"), ("uint32", "nArg2")])
    doc = {"objects": [{"name": "Mgr", "functions": ["0x1"], "asks": [], "ways": [], "fields": [
        {"at": 0, "is": "value", "name": "Turn", "kind": "uint", "width": 4, "by": {"save": "0x5"}}]}]}
    text = emit_saved.saved_hpp({b: json.loads(json.dumps(doc)) for b in BUILDS}, "// banner\n", None, those)[0]
    assert ("\n\n    // Functions that name themselves in the exe's own texts (roadmap 3.20); call sow::Init first.\n    // Steam 0x10, GOG 0x20\n"
            "    SOW_UNPROVEN_RESULT void Equip(void* pArg1, uint32 nArg2) {\n        void* at = sow::Address(sow::ids::Mgr::Equip);\n"
            "        if (at == nullptr) {\n            sow::detail::Unavailable(sow::ids::Mgr::Equip);\n        }\n"
            "        return reinterpret_cast<void (*)(Mgr*, void*, uint32)>(at)(this, pArg1, nArg2);\n    }\n};\n") in text
    assert "Part" not in text and "Lead" not in text and "Table" not in text
    assert "name themselves" not in emit_saved.saved_hpp({b: json.loads(json.dumps(doc)) for b in BUILDS}, "// banner\n")[0]


def test_the_reports_say_what_is_proven():
    cats = {"s": cat([row("A::Go", 0x10, own=True, ret="bool", status="proven"), row("A::Lead", 0x20, status="partial", params=[("rdx", None, 1)]), row("A::Only", 0x30)], ["B::Two"]),
            "g": cat([row("A::Go", 0x11, own=True, ret="bool", status="proven"), row("A::Lead", 0x21, status="partial", params=[("rdx", None, 1)])], ["B::Two"])}
    text = "\n".join(said.derived_lines(cats))
    assert "## Functions the exe's own texts name (1 confirmed, 1 leads)" in text and "| Function | s | g | Status | Result and parameters |\n| --- | --- | --- | --- | --- |" in text
    assert "| A::Go | 0x10 | 0x11 | MEASURED | bool (void*) |" in text and "| A::Lead | 0x20 | 0x21 | LEAD | not proven (uint8, ...) |" in text
    assert "only (1), LEADS all:" in text and "- A::Only: s 0x30" in text
    assert said.derived_lines({"s": cat([]), "g": cat([])}) == []
    line, = said.report_lines(cats["s"]["arguments"]["said"])
    assert "| 3: 1 known to be the class's; signatures partial 1, proven 1, result 1; refused 1: functions say it |" in line and said.report_lines(None) == []


# -- the committed data, and the exes ----------------------------------------------------------------
def _cats():
    out = {}
    for b in BUILDS:
        out[b] = {"classes": []}
        for part in ("arguments", "savedwork", "engine"):
            with open(os.path.join(ROOT, "data", b, f"{part}.json"), encoding="utf-8") as f:
                out[b][part] = json.load(f)
    return out


def test_the_data_names():
    """What the texts of both exes name (measured 2026-12-23)."""
    cats = _cats()
    those, against = said.together(cats)
    assert against == [] and len(those) == NAMED
    sure = {n: r["how"] for n, r in those.items() if r["how"]}
    assert len(sure) == CONFIRMED_ and {n for n, how in sure.items() if how == "saved"} == {
        "FactionMgr::EquipFortUpgrade", "FactionMgr::RemoveFortUpgrade", "FactionMgr::RemoveNonPlayerPurchasedFortUpgrade", "FactionMgr::UnequipFortUpgrade"}
    assert those["FactionMgr::EquipFortUpgrade"]["at"] == {"steam-1.21": "0x746138", "gog-1.21": "0x73f588"}
    assert those["PlayerCombat::InternalExitCombat"]["params"] == [["rdx", "bool", 1]] and those["CUIMgr::Render"]["how"] is None
    for c in cats.values():
        assert "NPC" in c["arguments"]["said"]["refused"]["CAICommandMgr::HandlePieceMsg"], "written out in place in a function of NPC's table"
    assert sorted(said.alone(cats)) == ["CInventory::IUpdatePersistentInventory", "CheatMgr::InitCheats", "FactionMgr::DEBUG_SetFortToUpgradeGroup",
                                        "FactionMgr::ResetFaction", "FactionMgr::UpdateBundleVolumes"]


NAMED, CONFIRMED_ = 161, 66


def test_the_headers_have_the_named_functions():
    with open(os.path.join(ROOT, "include", "sow", "saved.hpp"), encoding="utf-8") as f:
        assert "    SOW_UNPROVEN_RESULT void EquipFortUpgrade(void* pArg1, db::Faction_FortUpgradeDefinition* pFortUpgradeDefinition) {\n        void* at = sow::Address(sow::ids::FactionMgr::EquipFortUpgrade);\n" in f.read()
    with open(os.path.join(ROOT, "data", BUILDS[0], "derived.md"), encoding="utf-8") as f:
        derived = f.read()
    assert "## Functions the exe's own texts name (66 confirmed, 95 leads)\n" in derived
    assert "\n| AK::BankManager | 0x1312008 | 0x133d39c | LEAD | not proven () |\n" in derived



@pytest.mark.parametrize("build", BUILDS)
def test_the_exes_named_functions(build):
    """Read again from each exe: the names, whose they are and their signatures are the data's."""
    from sdkgen.argflow import ArgFlow
    from sdkgen.arguments import read_owners
    from sdkgen.bindings import BindingReader
    from sdkgen.classdefs import ClassTable
    from tests.conftest import _exe
    with open(os.path.join(ROOT, "data", build, "classes.json"), encoding="utf-8") as f:
        classes = json.load(f)["classes"]
    data = _cats()[build]["arguments"]
    reader = BindingReader(ClassTable(PEImage(_exe(build))).scan())
    af = ArgFlow(reader, [], classes)
    assert read_said(Diagnostics(reader, af.fg, af.go), data["diagnostics"]["classes"], read_owners(af, classes)) == data["said"]
