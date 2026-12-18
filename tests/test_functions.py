# SPDX-License-Identifier: MIT
"""The non-virtual methods Lua reaches (sdkgen/functions.py, roadmap 1.7), on made-up handler rows
(no exe needed): the rule that names a function, and the signature it proves."""

import collections
import json
import os
import re

from sdkgen.functions import functions_json, proposal, signature, unused_type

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
    # a Lua argument the handler discards unread reaches nothing (NPC:TeleportToNode's second)
    drops = row("Obj", "Teleport", calls=[TAG], args={2: "flows", 3: "discarded"})
    p, why = proposal(drops, "Obj")
    assert why is None and sorted(p["params"]) == [2]


def test_a_returned_path_is_read_in_the_register_its_handlers_read():
    """Roadmap 3.6: functions_json asks for each method's returned path in the register its
    handlers read its result from: rax for Obj::HasTag, xmm0 for a float, none for a method whose
    result no handler uses (a value it leaves in rax is no result)."""
    asked = []
    pct = row("Obj", "GetPct", calls=[("0x40", "self", [])], args={}, results=1, returns=[("0x40", "float", True)])
    pct["returns"][0]["register"] = "xmm0"
    stop = row("Obj", "Stop", calls=[("0x30", "self", [])], args={})
    functions_json([HAS_TAG, pct, stop], {"Obj:HasTag": "Obj", "Obj:GetPct": "Obj", "Obj:Stop": "Obj"},
                   lambda f: ["rcx"], lambda f: None, path=lambda f, read: asked.append((f, read)))
    assert sorted(asked, key=lambda x: x[0]) == [(0x10, {"rax"}), (0x30, set()), (0x40, {"xmm0"})]


def test_where_a_method_stores_its_parameters():
    """Roadmap 3.6: each Lua argument is read in the register its call sites hand it in (rdx, r8,
    r9; xmm1 to xmm3), and kept, by the Lua argument, where the method stores it at exactly one
    field and nowhere it cannot be followed to; functions_json gives each the register its handlers
    pass it in (a constant the handler adds is no Lua argument's)."""
    from sdkgen.arguments import stored_paths

    class Fake:
        def stores(self, f):
            return {"rdx": {((0x150,), "i8")}, "r8": {((0x30,), "i8"), ((0x31,), "i8")}, "r9": None,
                    "xmm1": {((0x26A8, 0x42C), "f32")}, "xmm2": set(), "xmm3": set()}
    assert stored_paths(Fake(), 0x10, {2: "rdx", 3: "r8", 4: "r9"}) == {"2": {"offsets": ["0x150"], "kind": "i8"}}
    assert stored_paths(Fake(), 0x10, {2: "xmm1"}) == {"2": {"offsets": ["0x26a8", "0x42c"], "kind": "f32"}}
    assert stored_paths(Fake(), 0x10, {3: "rdx"}) == {"3": {"offsets": ["0x150"], "kind": "i8"}}
    asked = []
    pair = row("Obj", "SetPair", calls=[("0x60", "self", [(3, 2, "bool", 1, "r8")])], args={2: "flows"})
    looked = row("Obj", "SetLooked", calls=[("0x70", "self", [(2, 2, "void*", 8, "rdx")])], args={2: "flows"})
    looked["flows"][0]["params"][0]["conv"] = ["lookup"]           # the record a name gives, not the name
    got = functions_json([HAS_TAG, pair, looked], {"Obj:HasTag": "Obj", "Obj:SetPair": "Obj", "Obj:SetLooked": "Obj"},
                         lambda f: ["rcx", "rdx", "r8"], lambda f: None,
                         stored=lambda f, regs: asked.append((f, regs)) or {"2": {"offsets": ["0x20"], "kind": "i64"}})
    assert sorted(asked, key=lambda x: x[0]) == [(0x10, {2: "rdx"}), (0x60, {2: "r8"})]   # its Lua argument in r8
    assert got["functions"][0]["stored"] == {"2": {"offsets": ["0x20"], "kind": "i64"}}


def test_what_names_no_function():
    two = row("Obj", "Both", calls=[TAG, ("0x20", "self", [])], args={2: "flows"})
    away = row("Obj", "Away", calls=[("0x10", "self", [])], args={2: "condition"})
    unpushed = row("Obj", "Unpushed", calls=[TAG], args={2: "flows"}, results=1, returns=[("0x10", "bool", False)])
    cast = row("Obj", "Cast", calls=[("0x20", "self", [])], args={1: "receiver"}, results=1)
    cast["args"] = {"1": {"status": "receiver"}, "2": {"status": "self"}}     # Obj:Cast(obj): obj is self
    assert [proposal(r, "Obj")[1] for r in (two, away, unpushed, cast)] == [
        "Obj:Both: it calls 2 functions on self", "Obj:Away: Lua argument 2 goes elsewhere",
        "Obj:Unpushed: no result of it is pushed",
        "Obj:Cast: Lua argument 1 is the receiver (the class table a colon call passes), unused"]


R8 = {"via": "r8", "position": 3, "width": 4, "value": {"from": "constant", "value": 0}}
STK = {"via": "[rsp+0x20]", "position": 5, "width": 8, "value": {"from": "unknown"}}


def _lister(frame_pushed, frame_handed):
    """Obj:GetUsers: the handler hands 0x60 the address of a frame area in rdx and pushes the area
    as a list (NPC:GetFollowers' shape)."""
    area = {"via": "rdx", "position": 2, "width": 8, "value": {"from": "addr", "frame": frame_handed}}
    r = row("Obj", "GetUsers", calls=[("0x60", "self", [], [area])], args={}, results=1)
    r["results"] = [{"position": 1, "pushes": [{"by": "0x115d200", "lua_type": "table or struct", "form": "list",
                                                 "value": {"from": "addr", "frame": frame_pushed}}]}]
    return r, area


def test_a_list_the_function_fills():
    """A method whose result is a frame area the handler pushes as a list names the one function it
    hands the area's address: the area is its parameter (typed by the function's own uses)."""
    r, area = _lister("-0x48", "-0x48")
    p, why = proposal(r, "Obj")
    assert why is None and p["out"] == area
    got = signature(p, ["rcx", "rdx"], {"kind": "void"}, {"rdx": "void*"})
    assert (got["ret"], got["params"], got["status"], got["proofs"]) == (
        "void", [("void*", "pArg1")], "proven",
        ["parameter 1 (rdx, the address of the list the Lua method pushes): its code uses it as void*"])
    assert signature(p, ["rcx"], {"kind": "void"}, {})["reasons"] == [
        "its code does not read rdx, the address of what the Lua method pushes"]
    # its code hands the address on (no type of its own): the call site's value makes it a pointer
    got = signature(p, ["rcx", "rdx"], {"kind": "void"}, {})
    assert (got["params"], got["status"], got["proofs"]) == (
        [("void*", "pArg1")], "proven", ["parameter 1 (rdx): the call site passes the address of the list the Lua "
                                         "method pushes"])
    other = dict(area, value={"from": "addr", "frame": "-0x80"})                # another frame area
    p2 = dict(p, live=[other], out=None)
    assert signature(p2, ["rcx", "rdx"], {"kind": "void"}, {})["proofs"] == [
        "parameter 1 (rdx): the call site passes the address of a frame area"]
    narrow = dict(other, width=4)                                             # four bytes of an address: no pointer
    assert signature(dict(p, live=[narrow], out=None), ["rcx", "rdx"], {"kind": "void"}, {})["status"] == "unproven"
    r2, _ = _lister("-0x48", "-0x50")                                     # another area: not what it fills
    assert proposal(r2, "Obj") == (None, "Obj:GetUsers: no result of it is pushed")
    r3, _ = _lister("-0x48", "-0x48")
    r3["results"][0]["pushes"].append({"by": "0x1", "lua_type": "nil", "value": {"from": "constant", "value": 0}})
    assert proposal(r3, "Obj")[1] == "Obj:GetUsers: no result of it is pushed"   # a path pushes another value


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
    # nothing uses it here: its other call sites type it (returns.unused_result)
    got = signature(s, ["rcx"], {"kind": "value"}, None, ("int32", "its uses at its 3 call sites in the exe"))
    assert (got["ret"], got["status"], got["ret_proof"]) == ("int32", "proven", "its uses at its 3 call sites in the exe")
    # where the handler uses the result, its use decides, not the other sites
    p, _ = proposal(HAS_TAG, "Obj")
    assert signature(p, ["rcx", "rdx"], None, None, ("int32", "x"))["ret"] == "bool"
    asked = []
    got = functions_json([row("Obj", "Stop", calls=[("0x30", "self", [])], args={})], {"Obj:Stop": "Obj"},
                         lambda f: ["rcx"], lambda f: {"kind": "value"},
                         unused=lambda f: asked.append(f) or ("int32", "its uses at its 3 call sites in the exe"))
    assert (got["functions"][0]["ret"], asked) == ("int32", [0x30])
    asked.clear()
    functions_json([HAS_TAG], {"Obj:HasTag": "Obj"}, lambda f: ["rcx", "rdx"], lambda f: None,
                   unused=lambda f: asked.append(f) or (None, None))
    assert asked == []                                                       # its result is used
    why = signature(s, ["rcx"], {"kind": "value"}, None, (None, "none of its 4 call sites in the exe reads it"))
    assert why["reasons"] == ["nothing uses its result, and its code may return one; none of its 4 call sites "
                              "in the exe reads it"]


def test_the_register_a_result_is_read_in():
    """functions.unused_type: the call sites are read in the one register the function's code
    returns in, else in rax and xmm0 both; a type read in one is the result's, two are none."""
    def reader(types):
        asked = []
        def read(reg):
            asked.append(reg)
            return (types[reg], f"its uses at its 2 call sites in the exe") if types.get(reg) else \
                (None, f"none of its 2 call sites in the exe reads it ({reg})")
        return read, asked
    read, asked = reader({"xmm0": "float"})
    assert (unused_type({"xmm0"}, read), asked) == (("float", "its uses at its 2 call sites in the exe"), ["xmm0"])
    read, asked = reader({"xmm0": "float"})
    assert (unused_type(set(), read), asked) == (("float", "its uses at its 2 call sites in the exe"), ["rax", "xmm0"])
    read, asked = reader({})
    assert unused_type({"rax", "xmm0"}, read) == (None, "none of its 2 call sites in the exe reads it (rax)")
    read, asked = reader({"rax": "int32", "xmm0": "float"})
    assert unused_type(set(), read) == (None, "its call sites read it as float and as int32")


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
    """arguments.json's functions, measured 2026-12-18: 744 named on both builds, alike in name,
    signature and status; 116 handlers refused (114 whose first Lua argument is the colon call's
    receiver, the classes' Cast functions among them, and 2 that hand a Lua argument to another
    call). 27 have a parameter beyond the Lua arguments, typed: 18 the address of the list the
    Lua method pushes (a pointer by the call site's value), 8 bools and 1 pointer by the
    functions' own code; 7 are unproven (5 pass an int32 Lua argument one byte wide). Of the 526
    whose result nothing uses, the other call sites in the exe type one (AttachCinemaArmor: a
    bool by its 9 sites); at 452 on Steam (453 on GOG) none of them reads it."""
    steam, gog = _data_functions("steam-1.21"), _data_functions("gog-1.21")
    for got in (steam, gog):
        st = collections.Counter(f["status"] for f in got["functions"])
        assert (len(got["functions"]), st["proven"], st["result"], st["unproven"], len(got["refused"])) == \
            (744, 211, 526, 7, 116)
        assert sum(1 for f in got["functions"] if f["proofs"]) == 27
        assert sum(1 for f in got["functions"] for p in f["proofs"] if p.endswith("the list the Lua method pushes")) == 18
        assert [f["name"] for f in got["functions"] if (f["ret_proof"] or "").endswith("call sites in the exe")] == \
            ["CClientCinematicModel::AttachCinemaArmor"]
    unread = [sum(1 for f in got["functions"] for w in f["reasons"] if "none of its" in w) for got in (steam, gog)]
    assert unread == [452, 453]
    # roadmap 3.6: the methods whose returned value is a field of this (47), one through a member (12)
    # or one further in (4), read in the register their handlers read, null checks and truths by
    # branches read (every branch on the way to a 1 read); none whose result no handler uses has
    # one. 41 store a Lua argument at one field and nowhere they cannot follow it (the first: 27 of
    # this, 10 through a member, 2 further in)
    for got in (steam, gog):
        depths = collections.Counter(len(f["path"]["offsets"]) for f in got["functions"] if f.get("path"))
        assert dict(depths) == {1: 47, 2: 12, 3: 4}
        assert [f["name"] for f in got["functions"] if f.get("path") and len(f["path"]["offsets"]) == 2] == [
            "CCharacter::GetHealth", "CCharacter::GetHealthMax", "CCharacter::GetHealthPct", "CCharacter::GetXPLevel",
            "CCharacter::IsDead", "DynamicObjectGroup::GetStateRecord", "NPC::IsDispatched", "Quest::GetSimEventRecord",
            "Quest::GetSimEventUnlockSubjectTrait", "QuestRelay::GetAreaRecord", "QuestRelay::GetQuestOverride",
            "QuestRelay::GetQuestRecord"]
        kept = collections.Counter(len(f["stored"]["2"]["offsets"]) for f in got["functions"]
                                   if (f.get("stored") or {}).get("2"))
        assert (dict(kept), sum(1 for f in got["functions"] if f.get("stored"))) == ({1: 27, 2: 10, 3: 2}, 41)
        assert [f["name"] for f in got["functions"] if f.get("path") and f["ret"] is None] == []
    paths = [{f["name"]: f.get("path") for f in got["functions"]} for got in (steam, gog)]
    assert paths[0] == paths[1]
    def neutral(got):
        # what the call sites in the exe show differs between the builds, not what it proves: the
        # Steam exe's protected code copies some callers (Quest::GetIsActive has 25 call sites on
        # Steam, 21 on GOG), and Steam's 0x49FB80 calls CCharacter::Die in a loop GOG's code lacks
        return {f["name"]: (f["ret"], [tuple(p) for p in f["params"]], f["status"],
                            [re.sub(r"; (none of|its uses at) its \d+ call sites.*", "", w) for w in f["reasons"]],
                            f["proofs"]) for f in got["functions"]}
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
        "status": "result", "ret_proof": None,
        "reasons": ["nothing uses its result, and its code may return one; its uses at its 5 call sites in the exe "
                    "prove no type"],
        "proofs": ["parameter 1 (rdx, the constant 0): its code uses it as bool"], "evidence": [names[1]]}, {
        "name": "GameBase::HasScriptTag", "class": "GameBase", "method": "HasScriptTag", "function": "0x50035c",
        "ret": "bool", "params": [("const char*", "pszScriptTag")], "status": "proven", "reasons": [],
        "ret_proof": "its use by the Lua method", "proofs": [], "evidence": [names[0]]}], "refused": []}


def test_unused_results_of_the_steam_exe(steam_flow, steam_table, steam_vtables):
    """A result the handler leaves unused (step 2, measured 2026-12-17): CClientCinematicModel:
    AttachCinemaArmor's 0x1D63DA4 is a bool by its uses at its 9 call sites in the exe (each tests
    al); none of the one call site of AINodeAttackFixedTarget:AddTarget's 0x1ACF128 reads it."""
    from conftest import argflow_classes
    from sdkgen.arguments import read_functions
    names = ["CClientCinematicModel:AttachCinemaArmor", "AINodeAttackFixedTarget:AddTarget"]
    got = read_functions(steam_flow.af, [steam_flow.by[n] for n in names], [steam_flow.flow(n) for n in names],
                         argflow_classes(steam_table, steam_vtables), steam_flow.side)
    assert [(f["name"], f["function"], f["ret"], f["status"], f["ret_proof"], f["reasons"]) for f in got["functions"]] == [
        ("AINodeAttackFixedTarget::AddTarget", "0x1acf128", None, "result", None,
         ["nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it"]),
        ("CClientCinematicModel::AttachCinemaArmor", "0x1d63da4", "bool", "proven",
         "its uses at its 9 call sites in the exe", [])]


def test_lists_of_the_steam_exe(steam_flow, steam_table, steam_vtables):
    """A list the function fills (step 3, measured 2026-12-18): AINodeAttract:GetUsers hands
    0x1ACEC0C the address of a frame area in rdx and pushes the area as a list; NPC:GetFollowers
    hands 0x1A8C900 the same, with its Lua argument in r8. The area's address is a pointer
    parameter by the call site's own value; nothing reads either result."""
    from conftest import argflow_classes
    from sdkgen.arguments import read_functions
    names = ["AINodeAttract:GetUsers", "NPC:GetFollowers"]
    got = read_functions(steam_flow.af, [steam_flow.by[n] for n in names], [steam_flow.flow(n) for n in names],
                         argflow_classes(steam_table, steam_vtables), steam_flow.side)
    filled = "parameter 1 (rdx): the call site passes the address of the list the Lua method pushes"
    assert [(f["name"], f["function"], f["params"], f["status"], f["proofs"]) for f in got["functions"]] == [
        ("AINodeAttract::GetUsers", "0x1acec0c", [("void*", "pArg1")], "result", [filled]),
        ("NPC::GetFollowers", "0x1a8c900", [("void*", "pArg1"), ("void*", "pArg2")], "result", [filled])]


def test_returned_paths_of_the_steam_exe(steam_flow, steam_table, steam_vtables):
    """What a named method's returned value is, as loads from this (roadmap 3.6, measured
    2026-12-18): CCharacter::GetHealth (0x17DC5E8) converts the float 0x72DD30 reads at
    [[this + 0x26A8] + 0x42C] (1.0 when the pointer is null); AINodeAbstract::GetEnabled returns the
    truth of the byte at +0x16C. NPC::IsFleeing (0x2FC030) returns 0 or 1 in eax from a compare of
    the float at [[this + 0x2D08] + 0x18], which it leaves in xmm0, and CCharacter::SetCanGainMenaceXP
    returns nothing its handler reads (it leaves the member it writes through in rax): neither
    returns a path; that setter stores its argument through the member. GetXPLevel returns the
    member itself where it is null (zero there), IsDead the truth of the byte at +0x4A0 by branches."""
    from conftest import argflow_classes
    from sdkgen.arguments import read_functions
    names = ["CCharacter:GetHealth", "AINodeAbstract:GetEnabled", "NPC:IsFleeing", "CCharacter:SetCanGainMenaceXP",
             "CCharacter:IsDead", "CCharacter:GetXPLevel"]
    got = read_functions(steam_flow.af, [steam_flow.by[n] for n in names], [steam_flow.flow(n) for n in names],
                         argflow_classes(steam_table, steam_vtables), steam_flow.side)
    assert [(f["name"], f.get("path")) for f in got["functions"]] == [
        ("AINodeAbstract::GetEnabled", {"offsets": ["0x16c"], "kind": "i8", "truth": True, "conv": None}),
        ("CCharacter::GetHealth", {"offsets": ["0x26a8", "0x42c"], "kind": "f32", "truth": False,
                                   "conv": "cvttss2si"}),
        ("CCharacter::GetXPLevel", {"offsets": ["0x26a8", "0x568"], "kind": "i32", "truth": False, "conv": None}),
        ("CCharacter::IsDead", {"offsets": ["0x26a8", "0x4a0"], "kind": "i8", "truth": True, "conv": None}),
        ("CCharacter::SetCanGainMenaceXP", None), ("NPC::IsFleeing", None)]
    # 0x19B7190 stores its bool, behind a null check of the member, at [[this + 0x26A8] + 0x4A6]
    assert [(f["name"], f.get("stored")) for f in got["functions"] if f.get("stored")] == [
        ("CCharacter::SetCanGainMenaceXP", {"2": {"offsets": ["0x26a8", "0x4a6"], "kind": "i8"}})]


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
    """Each address the data gives starts a function (item 2.1's check): 488 a .pdata row's
    primary entry, 256 leaves no row holds (they call nothing and move no stack)."""
    assert _starts_in_data("steam-1.21", steam_table) == (744, 256, [])


def test_every_gog_function_starts_one(gog_table):
    assert _starts_in_data("gog-1.21", gog_table) == (744, 256, [])

