# SPDX-License-Identifier: MIT
"""The non-virtual methods Lua reaches (sdkgen/functions.py, roadmap 1.7), on made-up handler rows
(no exe needed): the rule that names a function, and the signature it proves."""

import collections
import json
import os

from sdkgen.functions import functions_json, proposal, signature

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def row(cls, member, *, calls=(), args=None, results=0, returns=()):
    """A handler row as arguments.json has it: `calls` (function, rcx, [(position, arg, c_type,
    width, via)], and what else the call leaves written: `live`) and `returns` (function, c_type,
    pushed)."""
    flows = [{"site": "0x1", "target": {"kind": "call", "function": fn}, "rcx": rcx,
              "params": [{"position": pos, "arg": arg, "via": via, "c_type": t, "width": w, "conv": [],
                          "through": [], "set": True, "read": True} for pos, arg, t, w, via in params],
              "live": list(live[0]) if live else []}
             for fn, rcx, params, *live in calls]
    rets = [{"call": {"kind": "call", "function": fn}, "register": "rax", "width": 1, "conv": [],
             "uses": [{"pushed": "boolean"}] if pushed else [{"condition": True}], "c_type": t}
            for fn, t, pushed in returns]
    return {"class": cls, "member": member, "lua_args": 1 + len(args or {}), "lua_results": results,
            "args": {"1": {"status": "self"}, **{str(k): {"status": v} for k, v in (args or {}).items()}},
            "flows": flows, "returns": rets}


TAG = ("0x10", "self", [(2, 2, "const char*", 8, "rdx")])
HAS_TAG = row("Obj", "HasTag", calls=[TAG], args={2: "flows"}, results=1, returns=[("0x10", "bool", True)])


def test_a_handler_names_the_one_function_it_calls_on_self():
    """Obj:HasTag calls 0x10 on self with its string and pushes its bool: Obj::HasTag."""
    p, why = proposal(HAS_TAG, "Obj")
    assert why is None and (p["function"], p["class"], p["method"]) == ("0x10", "Obj", "HasTag")
    assert proposal(HAS_TAG, None) == (None, None)                                  # no self: not this rule
    assert proposal(row("Obj", "Inline", args={}), "Obj") == (None, None)          # nothing called: inlined


def test_what_names_no_function():
    two = row("Obj", "Both", calls=[TAG, ("0x20", "self", [])], args={2: "flows"})
    away = row("Obj", "Away", calls=[("0x10", "self", [])], args={2: "condition"})
    unpushed = row("Obj", "Unpushed", calls=[TAG], args={2: "flows"}, results=1, returns=[("0x10", "bool", False)])
    assert [proposal(r, "Obj")[1] for r in (two, away, unpushed)] == [
        "Obj:Both: it calls 2 functions on self", "Obj:Away: Lua argument 2 goes elsewhere",
        "Obj:Unpushed: no result of it is pushed"]


R8 = {"via": "r8", "position": 3, "width": 4, "value": {"from": "constant", "value": 0}}
STK = {"via": "[rsp+0x20]", "position": 5, "width": 8, "value": {"from": "unknown"}}


def test_the_signature_of_a_function():
    """The Lua arguments at their positions with their fetches' C types; the return type by its use
    or, unused, void when the function's code returns nothing. A location the call site also leaves
    written (item 1.5's rule) that the function's code reads, or may read where it cannot be read,
    makes it unproven; one the call leaves unwritten carries nothing, whatever the code reads."""
    p, _ = proposal(HAS_TAG, "Obj")
    assert signature(p, ["rcx", "rdx"], None) == {
        "ret": "bool", "params": [("const char*", "pszTag")], "status": "proven", "reasons": [],
        "ret_proof": "its use by the Lua method", "proofs": []}
    assert signature(p, ["rcx", "rdx", "r8"], None)["status"] == "proven"       # the call leaves r8 unwritten
    assert signature(p, None, None)["status"] == "proven"
    both = row("Obj", "HasTag", calls=[TAG + ([R8, STK],)], args={2: "flows"}, results=1,
               returns=[("0x10", "bool", True)])
    q, _ = proposal(both, "Obj")
    assert q["live"] == [R8, STK]
    assert signature(q, ["rcx", "rdx"], None)["status"] == "proven"             # written, but read by no code
    assert signature(q, ["rcx", "rdx", "r8", 5], None)["reasons"] == [
        "the call also passes the constant 0 in r8, which its code reads",
        "the call also passes a value (unknown) in [rsp+0x20], which its code reads",
        "the parameters it is passed leave a position out"]                       # 5, but no 4
    assert signature(q, None, None)["reasons"] == [
        "the call also passes the constant 0 in r8, which its code, which cannot be read whole, may read",
        "the call also passes a value (unknown) in [rsp+0x20], which its code, which cannot be read whole, "
        "may read", "the parameters it is passed leave a position out"]
    s, _ = proposal(row("Obj", "Stop", calls=[("0x30", "self", [])], args={}), "Obj")
    assert (signature(s, ["rcx"], {"kind": "void"})["ret"], signature(s, ["rcx"], {"kind": "void"})["status"]) == \
        ("void", "proven")
    assert signature(s, ["rcx"], {"kind": "value"})["status"] == "result"


def test_a_location_the_function_reads_is_typed_by_its_code():
    """A location the call site leaves written that the function reads is a parameter of the C
    type the function's own code uses it as (ForceScenarioShutdown tests the byte in dl, which its
    handler passes as 0: bool), at a width that type takes, a bool's constant 0 or 1."""
    one = row("Obj", "Stop", calls=[("0x30", "self", [], [R8])], args={})
    p, _ = proposal(one, "Obj")
    got = signature(p, ["rcx", "r8"], {"kind": "void"}, {"r8": "bool"})
    assert (got["params"], got["status"], got["reasons"], got["proofs"]) == (
        [("bool", "bArg1")], "unproven", ["the parameters it is passed leave a position out"],
        ["parameter 2 (r8, the constant 0): its code uses it as bool"])
    two = row("Obj", "Stop", calls=[("0x30", "self", [], [dict(R8, via="rdx", position=2)])], args={})
    p, _ = proposal(two, "Obj")
    got = signature(p, ["rcx", "rdx"], {"kind": "void"}, {"rdx": "bool"})
    assert (got["ret"], got["params"], got["status"], got["proofs"]) == (
        "void", [("bool", "bArg1")], "proven", ["parameter 1 (rdx, the constant 0): its code uses it as bool"])
    assert signature(p, ["rcx", "rdx"], None, {"rdx": "int32"})["params"] == [("int32", "nArg1")]
    # a verb + subject names its one parameter only when the Lua argument fills it
    clear = row("Obj", "ClearFollow", calls=[("0x30", "self", [], [dict(R8, via="rdx", position=2)])], args={})
    pf, _ = proposal(clear, "Obj")
    assert signature(pf, ["rcx", "rdx"], None, {"rdx": "bool"})["params"] == [("bool", "bArg1")]
    assert signature(p, ["rcx", "rdx"], None, {"rdx": "void*"})["status"] == "unproven"     # 4 bytes, no pointer
    two_wide = row("Obj", "Stop", calls=[("0x30", "self", [], [dict(R8, via="rdx", position=2, width=8)])],
                   args={})
    p8, _ = proposal(two_wide, "Obj")
    assert signature(p8, ["rcx", "rdx"], None, {"rdx": "bool"})["reasons"] == [
        "the call also passes the constant 0 in rdx, which its code reads"]                 # bool: 1 or 4 bytes
    two_c = row("Obj", "Stop", calls=[("0x30", "self", [], [dict(R8, via="rdx", position=2,
                                                                  value={"from": "constant", "value": 2})])], args={})
    pc, _ = proposal(two_c, "Obj")
    assert signature(pc, ["rcx", "rdx"], None, {"rdx": "bool"})["status"] == "unproven"     # 2 is no bool
    assert signature(p, ["rcx", "rdx"], None)["status"] == "unproven"                      # no use types it


def test_names_two_methods_dispute_stay_unnamed():
    """A function two names reach, and a name two functions take, name nothing."""
    other = row("Obj", "Contains", calls=[TAG], args={2: "flows"}, results=1, returns=[("0x10", "bool", True)])
    twin = row("Obj2", "HasTag", calls=[("0x40", "self", [])], args={})
    selfs = {"Obj:HasTag": "Obj", "Obj:Contains": "Obj", "Obj2:HasTag": "Obj"}
    got = functions_json([HAS_TAG, other, twin], selfs, lambda f: ["rcx", "rdx"], lambda f: None)
    assert got["functions"] == [] and got["refused"] == [
        "0x10: 2 methods name it (Obj::Contains, Obj::HasTag)", "Obj::HasTag: 2 functions take the name"]
    alone = functions_json([HAS_TAG], {"Obj:HasTag": "Obj"}, lambda f: ["rcx", "rdx"], lambda f: None)
    assert [(f["name"], f["function"], f["status"], f["evidence"]) for f in alone["functions"]] == [
        ("Obj::HasTag", "0x10", "proven", ["Obj:HasTag"])]
    # an address no function starts at (functions.starts_function) names nothing
    inside = functions_json([HAS_TAG], {"Obj:HasTag": "Obj"}, lambda f: ["rcx", "rdx"], lambda f: None,
                            start=lambda f: "it lies inside the function at 0x8")
    assert inside == {"functions": [], "refused": ["0x10: it lies inside the function at 0x8"]}


def test_methods_of_one_name_must_pass_the_same():
    """Two script classes' methods of one name reaching one function must pass it the same
    parameters; where they differ, its signature is unproven."""
    a = row("Obj", "Use", calls=[("0x50", "self", [(2, 2, "float", 4, "xmm1")])], args={2: "flows"})
    b = row("Sub", "Use", calls=[("0x50", "self", [(2, 2, "bool", 1, "rdx")])], args={2: "flows"})
    got = functions_json([a, b], {"Obj:Use": "Obj", "Sub:Use": "Obj"}, lambda f: ["rcx"],
                         lambda f: {"kind": "void"})
    (f,) = got["functions"]
    assert (f["name"], f["status"], f["reasons"], f["evidence"]) == (
        "Obj::Use", "unproven", ["its methods pass different parameters"], ["Obj:Use", "Sub:Use"])



def _data_functions(build):
    with open(os.path.join(ROOT, "data", build, "arguments.json"), encoding="utf-8") as f:
        return json.load(f)["functions"]


def test_the_data_names_and_types_the_functions():
    """arguments.json's functions, measured 2026-12-17: 720 named on both builds, alike in name,
    signature and status; 140 handlers refused (121 hand a Lua argument to another call, 2 two
    arguments, 17 push no result of the one call). The 9 locations the handlers' calls also leave
    written are read and typed by the functions' own code (8 bools, 1 pointer); the 5 unproven
    pass an int32 Lua argument one byte wide; the 505 with an unproven return type are the
    functions whose result nothing uses and whose code may return one."""
    steam, gog = _data_functions("steam-1.21"), _data_functions("gog-1.21")
    for got in (steam, gog):
        st = collections.Counter(f["status"] for f in got["functions"])
        assert (len(got["functions"]), st["proven"], st["result"], st["unproven"], len(got["refused"])) == \
            (720, 210, 505, 5, 140)
        assert sum(1 for f in got["functions"] if f["proofs"]) == 9
    def neutral(got):
        return {f["name"]: (f["ret"], [tuple(p) for p in f["params"]], f["status"], f["reasons"], f["proofs"])
                for f in got["functions"]}
    assert neutral(steam) == neutral(gog)
    assert [x.split(": ", 1)[1] for x in steam["refused"]] == [x.split(": ", 1)[1] for x in gog["refused"]]
    by = {b: {f["name"]: f for f in got["functions"]} for b, got in (("steam", steam), ("gog", gog))}
    assert (by["steam"]["GameBase::HasScriptTag"]["function"], by["gog"]["GameBase::HasScriptTag"]["function"]) == \
        ("0x50035c", "0x21f384")
    assert by["steam"]["NPC::ClearFollow"]["params"] == [["bool", "bArg1"]]       # the handler's own flag


# -- against the Steam exe ---------------------------------------------------------------------
def test_functions_of_the_steam_exe(steam_flow, steam_table, steam_vtables):
    """GameBase:HasScriptTag (Nightswitch's reading, 2026-12-17): the handler casts self, fetches
    the tag string and calls 0x50035C with both, pushing its byte as a boolean. The function reads
    rcx and rdx only: the fatal-error report it calls on a cold path saves rdx, r8 and r9 in its
    home slots and reads none of them (argcallees.HOME_SLOTS); the call leaves nothing else
    written. AISpawnerAmbientSet:ForceScenarioShutdown calls 0x5EB3FC on self with edx zeroed
    (`xor edx, edx`), which the function keeps in dil and tests for zero: a bool, passed false."""
    from conftest import argflow_classes
    from sdkgen.arguments import read_functions
    names = ["GameBase:HasScriptTag", "AISpawnerAmbientSet:ForceScenarioShutdown"]
    got = read_functions(steam_flow.af, [steam_flow.by[n] for n in names], [steam_flow.flow(n) for n in names],
                         argflow_classes(steam_table, steam_vtables), steam_flow.side)
    assert [steam_flow.flow(n)["flows"][0].get("live") for n in names] == [
        [], [{"via": "rdx", "position": 2, "width": 4, "value": {"from": "constant", "value": 0}}]]
    assert got == {"functions": [{
        "name": "AISpawnerAmbientSet::ForceScenarioShutdown", "class": "AISpawnerAmbientSet",
        "method": "ForceScenarioShutdown", "function": "0x5eb3fc", "ret": None, "params": [("bool", "bArg1")],
        "status": "result", "reasons": ["nothing uses its result, and its code may return one"], "ret_proof": None,
        "proofs": ["parameter 1 (rdx, the constant 0): its code uses it as bool"], "evidence": [names[1]]}, {
        "name": "GameBase::HasScriptTag", "class": "GameBase", "method": "HasScriptTag", "function": "0x50035c",
        "ret": "bool", "params": [("const char*", "pszScriptTag")], "status": "proven", "reasons": [],
        "ret_proof": "its use by the Lua method", "proofs": [], "evidence": [names[0]]}], "refused": []}


def _starts_in_data(build, table):
    """How many of the build's functions the data names, how many lie in no .pdata row (leaves),
    and those no function starts at (functions.starts_function)."""
    from sdkgen.bindings import BindingReader
    from sdkgen.functions import starts_function
    r = BindingReader(table)
    pe = table.pe
    fs = _data_functions(build)["functions"]
    rows = set(pe.function_entries())
    bad = [f["name"] for f in fs if starts_function(int(f["function"], 16), pe.function_of, r._block, pe.image_base)]
    return len(fs), sum(1 for f in fs if int(f["function"], 16) not in rows), bad


def test_every_steam_function_starts_one(steam_table):
    """Each address the data gives starts a function (item 2.1's check): 470 a .pdata row's
    primary entry, 250 leaves no row holds (they call nothing and move no stack)."""
    assert _starts_in_data("steam-1.21", steam_table) == (720, 250, [])


def test_every_gog_function_starts_one(gog_table):
    assert _starts_in_data("gog-1.21", gog_table) == (720, 250, [])

