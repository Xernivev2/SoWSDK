# SPDX-License-Identifier: MIT
"""The non-virtual methods Lua reaches (sdkgen/functions.py, roadmap 1.7), on made-up handler rows
(no exe needed): the rule that names a function, and the signature it proves."""

import collections
import json
import os
import re

from sdkgen.functions import functions_json, held_back, proposal, signature, unused_type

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
    r9; xmm1 to xmm3), and kept, by the Lua argument, where the method stores it at one field of
    each object and nowhere it cannot be followed to; functions_json gives each the register its
    handlers pass it in (a constant the handler adds is no Lua argument's) and says which are
    bools."""
    from sdkgen.arguments import stored_paths

    class Fake:
        def stores(self, f):
            return {"rdx": {((0x150,), "i8")}, "r8": {((0x30,), "i8"), ((0x31,), "i8")}, "r9": None,
                    "xmm1": {((0x26A8, 0x42C), "f32")}, "xmm2": set(), "xmm3": set()}
    assert stored_paths(Fake(), 0x10, {2: "rdx", 3: "r8", 4: "r9"}) == {"2": [{"offsets": ["0x150"], "kind": "i8"}]}
    assert stored_paths(Fake(), 0x10, {2: "xmm1"}) == {"2": [{"offsets": ["0x26a8", "0x42c"], "kind": "f32"}]}
    assert stored_paths(Fake(), 0x10, {3: "rdx"}) == {"3": [{"offsets": ["0x150"], "kind": "i8"}]}
    asked = []
    pair = row("Obj", "SetPair", calls=[("0x60", "self", [(3, 2, "bool", 1, "r8")])], args={2: "flows"})
    looked = row("Obj", "SetLooked", calls=[("0x70", "self", [(2, 2, "void*", 8, "rdx")])], args={2: "flows"})
    looked["flows"][0]["params"][0]["conv"] = ["lookup"]           # the record a name gives, not the name
    got = functions_json([HAS_TAG, pair, looked], {"Obj:HasTag": "Obj", "Obj:SetPair": "Obj", "Obj:SetLooked": "Obj"},
                         lambda f: ["rcx", "rdx", "r8"], lambda f: None,
                         stored=lambda f, regs, bools: asked.append((f, regs, bools)) or
                         {"2": [{"offsets": ["0x20"], "kind": "i64"}]})
    # SetPair's Lua argument in r8, a bool; HasTag's a string
    assert sorted(asked, key=lambda x: x[0]) == [(0x10, {2: "rdx"}, set()), (0x60, {2: "r8"}, {2})]
    assert got["functions"][0]["stored"] == {"2": [{"offsets": ["0x20"], "kind": "i64"}]}


def test_a_bools_truth_and_one_field_in_each_object():
    """Roadmap 3.6: a method may store its argument in this and in an object a member points to,
    one field in each (WorldCameraController::SetEnabled: its bool at +0x138, and its truth at
    +0x2A of what +0x120 holds); a bool's stores are read with truths (storepaths: its truth is the
    bool), any other argument's without; two fields of one object name neither."""
    from sdkgen.arguments import stored_paths

    class Fake:
        def __init__(self, truths):
            self.truths = truths

        def stores(self, f):
            truth = {((0x120, 0x2A), "i8")} if self.truths else set()
            return {"rdx": {((0x138,), "i8")} | truth,
                    "r8": {((0x30,), "i8"), ((0x120, 0x2A), "i8"), ((0x120, 0x2B), "i8")}}
    raw, truths = Fake(False), Fake(True)
    assert stored_paths(raw, 0x10, {2: "rdx"}, {2}, truths) == {
        "2": [{"offsets": ["0x120", "0x2a"], "kind": "i8"}, {"offsets": ["0x138"], "kind": "i8"}]}
    assert stored_paths(raw, 0x10, {2: "rdx"}, set(), truths) == {"2": [{"offsets": ["0x138"], "kind": "i8"}]}
    assert stored_paths(raw, 0x10, {3: "r8"}, {3}, truths) is None        # two fields of what +0x120 holds


def _static(member, calls=(), returns=(), args=None, results=0, pushed_by=None, through=()):
    """A static handler row: Lua argument 1 the receiver (the class table), the others as given;
    `pushed_by` the call that pushes the first returned function's result, `through` the calls
    each parameter of the calls comes through (a fetch into a frame area)."""
    r = row("System", member, calls=[(fn, None, params) for fn, params in calls], args=args or {}, results=results)
    r["args"]["1"] = {"status": "receiver"}
    r["returns"] = [{"call": {"kind": "call", "function": fn}, "register": "rax", "width": 8, "conv": [],
                     "uses": uses, "c_type": t} for fn, t, uses in returns]
    if pushed_by:
        r["results"] = [{"position": 1, "pushes": [{"by": pushed_by, "value": {
            "from": "call", "call": {"kind": "call", "function": returns[0][0]}, "register": "rax"}}]}]
    for f in r["flows"]:
        for q in f["params"]:
            q["through"] = list(through)
    return r


PUSH = {"passed": {"kind": "call", "function": "0x4fd368"}, "position": 3}


def test_a_static_function_names_its_one_engine_call():
    """Roadmap 3.10: a static script function whose one engine call (besides the Lua bookkeeping,
    the push of its result and the fetches an argument comes through) gets every Lua argument and
    gives the result it pushes names that function: System:GetPlayer pushes what 0x2F9F90 returns
    (a CPlayerObj) through 0x4FD368; Math:GetRandomInt hands both its arguments to 0x164918 in rcx
    and rdx and pushes its result; QuestSystem:MarkQuestComplete fetches its quest's ID through
    0x4092D4 and hands 0x103EF50 the record a search finds by it. Its parameters start at rcx."""
    from sdkgen.functions import static_proposal
    player = _static("GetPlayer", returns=[("0x2f9f90", "BaseClass*", [PUSH, {"pushed": "userdata"}])], results=1,
                     pushed_by="0x4fd368")
    rand = _static("GetRandomInt", calls=[("0x164918", [(1, 2, "int32", 4, "rcx"), (2, 3, "int32", 4, "rdx")])],
                   returns=[("0x164918", "int32", [{"pushed": "number"}])], args={2: "flows", 3: "flows"}, results=1)
    quest = _static("MarkQuestComplete", calls=[("0x103ef50", [(1, 2, None, 8, "rcx")])], args={2: "flows"},
                    through=["0x4092d4", "search of [*0x26ffee0 + 0x38]"])
    p, why = static_proposal(player, ["0x2f9f90", "0x4fd368"])
    assert why is None and (p["function"], p["method"], p["static"], p["params"]) == ("0x2f9f90", "GetPlayer", True, {})
    p, why = static_proposal(quest, ["0x103ef50", "0x4092d4"])
    assert why is None and p["function"] == "0x103ef50"
    got = functions_json([player, rand], {}, lambda f: [] if f == 0x2F9F90 else ["rcx", "rdx"], lambda f: None,
                         engine={"System:GetPlayer": ["0x2f9f90", "0x4fd368"], "System:GetRandomInt": ["0x164918"]})
    assert [(f["name"], f["ret"], f["params"], f["status"]) for f in got["statics"]] == [
        ("System::GetPlayer", "BaseClass*", [], "proven"),
        ("System::GetRandomInt", "int32", [("int32", "nArg1"), ("int32", "nArg2")], "proven")]
    assert got["functions"] == [] and got["statics_refused"] == []


def test_what_names_no_static_function():
    """A static function that also calls another engine function (one that builds a list it
    calls the function for each element of: Faction:SetAllCurrentWorldAreasPlayerOwned), one its
    result is handed to besides the call that pushes it, or one through a pointer, that calls the
    function only inside another, at two places, or on an object a global leads to (Faction:
    SetAreaPlayerOwned's 0x1B5ECA8: a method), hands its arguments to two functions, pushes no
    result of it, calls through a table, stores or pushes a Lua argument itself, or hands one
    elsewhere names nothing, nor does one whose handler cannot be read whole; one that calls no
    engine function says so, and one that calls several, none given an argument or pushed; Create
    and Serialize are no free functions. A handler given nothing that calls one function (System:
    BenchmarkBegin) names it."""
    from sdkgen.functions import static_proposal
    two = _static("Both", calls=[("0x10", [(1, 2, "void*", 8, "rcx")])], args={2: "flows"})
    table = _static("Table", args={})
    table["flows"] = [{"site": "0x1", "target": {"kind": "table", "slot": 13}, "rcx": None, "params": []}]
    floor = _static("Floor", args={2: "flows"})
    floor["flows"] = [{"site": "0x1", "target": {"kind": "result"}, "rcx": None, "params": []},
                      {"site": "0x2", "target": {"kind": "global", "address": "0x10"}, "rcx": None, "params": []}]
    away = _static("Away", calls=[("0x10", [])], args={2: "condition"})
    create = _static("Create", calls=[("0x20", [(1, 2, "void*", 8, "rcx")])], args={2: "flows"})
    handed = _static("Handed", returns=[("0x2f9f90", "BaseClass*", [PUSH, {"pushed": "userdata"}])], results=1,
                     pushed_by="0x500000")
    each = _static("SetAll", calls=[("0x1b5eca8", [(3, 2, "bool", 1, "r8")])], args={2: "flows"})
    held = _static("SetArea", calls=[("0x1b5eca8", [(2, 2, "void*", 8, "rdx"), (3, 3, "bool", 1, "r8")])],
                   args={2: "flows", 3: "flows"})
    held["handed"] = [{"site": "0x1", "function": "0x1b5eca8", "global": "0x26ffaa8", "path": ["0x6c68"],
                       "inner": "0x0"}]
    pair = _static("Pair", calls=[("0x10", [(1, 2, "void*", 8, "rcx")]), ("0x20", [(1, 3, "void*", 8, "rcx")])],
                   args={2: "flows", 3: "flows"})
    twice = _static("Twice", calls=[("0x10", [(1, 2, "void*", 8, "rcx")]), ("0x10", [(1, 3, "void*", 8, "rcx")])],
                    args={2: "flows", 3: "flows"})
    twice["flows"][1]["site"] = "0x2"
    tested = _static("Tested", calls=[("0x10", [(1, 2, "void*", 8, "rcx")])], args={2: "flows"}, results=1,
                     returns=[("0x10", "bool", [{"condition": True}])])
    bench = _static("BenchmarkBegin", args={})
    assert [static_proposal(r, e) for r, e in (
            (two, ["0x10", "0x30"]), (two, ["0x10", "qword ptr [rax + 0x18]"]), (two, []), (two, None),
            (table, []), (floor, []),
            (away, ["0x10"]), (create, ["0x20"]), (handed, ["0x2f9f90", "0x4fd368", "0x500000"]),
            (each, ["0x169cc0", "0x1a03e88", "0x1b5eca8"]), (held, ["0x1b5eca8"]), (pair, ["0x10", "0x20"]),
            (twice, ["0x10"]), (tested, ["0x10"]), (bench, []), (bench, ["0x80", "0x90"]),
            (bench, ["qword ptr [rax]"]))] == [
        (None, "System:Both: it also calls 0x30"), (None, "System:Both: it also calls qword ptr [rax + 0x18]"),
        (None, "System:Both: 0x10 is called inside another function, not by the handler"),
        (None, "System:Both: its handler cannot be read whole, so what else it calls is not known"),
        (None, "System:Table: it calls through a table"),
        (None, "System:Floor: it stores a Lua argument in a global and pushes a value it makes of a Lua argument itself"),
        (None, "System:Away: Lua argument 2 goes elsewhere"),
        (None, None), (None, "System:Handed: it also calls 0x4fd368"),
        (None, "System:SetAll: it also calls 0x169cc0, 0x1a03e88"),
        (None, "System:SetArea: it calls 0x1b5eca8 on an object the global 0x26ffaa8 leads to: a method of that "
               "object's class, not a free function"),
        (None, "System:Pair: it calls 2 functions with its arguments or for its results"),
        (None, "System:Twice: it calls 0x10 at 2 places"), (None, "System:Tested: no result of it is pushed"),
        (None, "System:BenchmarkBegin: it calls no engine function"),
        (None, "System:BenchmarkBegin: it calls 0x80, 0x90, none given a Lua argument or pushed"),
        (None, "System:BenchmarkBegin: it calls qword ptr [rax], none given a Lua argument or pushed")]
    p, why = static_proposal(bench, ["0x80"])
    assert why is None and (p["function"], p["params"], p["live"]) == ("0x80", {}, None)


def test_what_free_function_takes_no_name():
    """Of the functions static script functions name, none is named that two script functions
    reach (System:ChangeWeather and ChangeForecast's 0x1D86BCC), that a named method is or whose
    name a method has, that starts no function, or that is shaped as a method: its Lua arguments
    begin after position 1 (rcx, xmm0), or none fills position 1 and its code reads it, or its code
    cannot be read whole. Its address would be renamed once its class is known."""
    s = _static("SetMode", calls=[("0x40", [(2, 2, "int32", 4, "rdx")])], args={2: "flows"})
    q = _static("GetActiveQuest", returns=[("0x43d984", "BaseClass*", [{"pushed": "userdata"}])], results=1)
    u = _static("Unread", calls=[("0x45", [])], args={})
    a = _static("ChangeWeather", calls=[("0x50", [(1, 2, "void*", 8, "rcx")])], args={2: "flows"})
    b = _static("ChangeForecast", calls=[("0x50", [(1, 2, "void*", 8, "rcx")])], args={2: "flows"})
    nowhere = _static("Nowhere", calls=[("0x55", [(1, 2, "void*", 8, "rcx")])], args={2: "flows"})
    # FortAssaultMgr:GetJobGroupActive's arguments in rdx and r8, its function reading no rcx
    job = _static("GetJobGroupActive", calls=[("0x46", [(2, 2, "void*", 8, "rdx"), (3, 3, "void*", 8, "r8")])],
                  args={2: "flows", 3: "flows"})
    reads = {0x40: ["rcx", "rdx"], 0x43d984: ["rcx"], 0x45: None, 0x46: ["r8", "rdx"], 0x50: ["rcx"], 0x55: ["rcx"]}
    got = functions_json([s, q, u, job, a, b, nowhere], {}, lambda f: reads[f], lambda f: None,
                         start=lambda f: "no function starts there" if f == 0x55 else None,
                         engine={"System:SetMode": ["0x40"], "System:GetActiveQuest": ["0x43d984"],
                                 "System:Unread": ["0x45"], "System:GetJobGroupActive": ["0x46"],
                                 "System:ChangeWeather": ["0x50"],
                                 "System:ChangeForecast": ["0x50"], "System:Nowhere": ["0x55"]})
    shape = ": position 1 may be a method's this or a parameter the walk does not follow"
    assert (got["statics"], got["statics_refused"]) == ([], sorted([
        "0x50: 2 script functions name it (System::ChangeForecast, System::ChangeWeather)",
        "0x55: no function starts there",
        "System::SetMode: its Lua arguments begin at position 2" + shape,
        "System::GetJobGroupActive: its Lua arguments begin at position 2" + shape,
        "System::GetActiveQuest: its code reads rcx, which no Lua argument fills" + shape,
        "System::Unread: its code cannot be read whole" + shape]))
    # a static whose name a named method has (Sub:Ping's self is an Obj: Obj::Ping), or whose
    # function one is (Obj:Pong's 0x60), names nothing
    method = row("Sub", "Ping", calls=[("0x60", "self", [])], args={})
    static = row("Obj", "Ping", calls=[("0x70", None, [])], args={})
    static["args"]["1"] = {"status": "receiver"}
    pong = row("Obj", "Pong", calls=[("0x60", None, [])], args={})
    pong["args"]["1"] = {"status": "receiver"}
    got = functions_json([method, static, pong], {"Sub:Ping": "Obj"}, lambda f: ["rcx"], lambda f: {"kind": "void"},
                         engine={"Obj:Ping": ["0x70"], "Obj:Pong": ["0x60"]})
    assert ([f["name"] for f in got["functions"]], got["statics"], got["statics_refused"]) == (
        ["Obj::Ping"], [], ["Obj::Ping: the name is a named method's too", "Obj::Pong: 0x60 is a named method's too"])


def test_the_signature_of_a_static_function():
    """A free function's parameters start at rcx (position 1). A position a Lua argument fills is
    that argument; another location its code reads is a parameter only where the call site leaves
    it written (argflow's live, positions 2 on), as a method's, and typed by its code: a function
    that hands r8 and r9 unwritten to a call through a pointer (Math:GetRandomInt's 0x164918 calls
    an import so) has only its Lua arguments where the call site writes neither. Position 1 is no
    location the walk follows, and with no call given a Lua argument no location is: a read there
    is unproven."""
    from sdkgen.functions import signature, static_proposal
    regs = ["rcx", "rdx", "r8", "r9", "xmm0", "xmm1", "xmm2", "xmm3"]
    rand = _static("GetRandomInt", calls=[("0x164918", [(1, 2, "int32", 4, "rcx"), (2, 3, "int32", 4, "rdx")])],
                   returns=[("0x164918", "int32", [{"pushed": "number"}])], args={2: "flows", 3: "flows"}, results=1)
    p, _why = static_proposal(rand, ["0x164918"])
    assert p["live"] == []
    sig = signature(p, regs, None)
    assert (sig["params"], sig["status"], sig["reasons"]) == ([("int32", "nArg1"), ("int32", "nArg2")], "proven", [])
    three = {"via": "r8", "position": 3, "width": 4, "value": {"from": "constant", "value": 3}}
    sig = signature(dict(p, live=[three]), regs, None)
    assert (sig["status"], sig["reasons"]) == ("unproven", ["the call also passes the constant 3 in r8, which its code reads"])
    assert signature(dict(p, live=[three]), ["rcx", "rdx"], None)["status"] == "proven"     # it does not read r8
    # the live locations of every call of the function are collected, and typed by its own code
    flag = {"via": "r8", "position": 3, "width": 1, "value": {"from": "constant", "value": 1}}
    rand["flows"][0]["live"] = [flag]
    p, _why = static_proposal(rand, ["0x164918"])
    assert p["live"] == [flag]
    got = functions_json([rand], {}, lambda f: ["rcx", "rdx", "r8"], lambda f: None, uses=lambda f: {"r8": "bool"},
                         engine={"System:GetRandomInt": ["0x164918"]})
    (f,) = got["statics"]
    assert (f["params"], f["status"], f["proofs"]) == (
        [("int32", "nArg1"), ("int32", "nArg2"), ("bool", "bArg3")], "proven",
        ["parameter 3 (r8, the constant 1): its code uses it as bool"])
    # the Lua argument in rdx (position 2): rcx and xmm0 are not followed, whatever live holds
    mode = _static("SetMode", calls=[("0x40", [(2, 2, "int32", 4, "rdx")])], args={2: "flows"})
    p, _why = static_proposal(mode, ["0x40"])
    assert "its code reads xmm0, which its call site may set and the walk does not follow" in \
        signature(p, ["rdx", "xmm0"], {"kind": "void"})["reasons"]
    # no call given a Lua argument (System:GetPlayer): nothing the call site leaves is known
    player = _static("GetPlayer", returns=[("0x2f9f90", "BaseClass*", [PUSH, {"pushed": "userdata"}])], results=1,
                     pushed_by="0x4fd368")
    p, _why = static_proposal(player, ["0x2f9f90", "0x4fd368"])
    assert p["live"] is None and signature(p, [], None)["status"] == "proven"
    assert signature(p, ["r8"], None)["reasons"] == ["its code reads r8, which its call site may set and the walk "
                                                     "does not follow"]


def test_the_calls_a_static_handler_makes():
    """Roadmap 3.10: what a static handler calls besides keeping the Lua stack is every call its
    code makes but a Lua helper (0x10), the guard frame's constructor (0x20, and 0x60, a thunk of
    one) and destructor (0x30), the stack cookie's check (0x40) and a call that does not return
    (0x50); a call through a pointer counts by its operand. A function a handler calls with the Lua
    state left in rcx is classified too, "unclassified" where it never moves the stack (0x70:
    System:GetPlayer's 0x2F9F90): an engine call. A handler the walk would stop in at its limit of
    blocks has none known."""
    from types import SimpleNamespace as NS
    from sdkgen.arguments import engine_calls
    from sdkgen.flowgraph import MAX_BLOCKS
    calls = {"0x10", "0x20", "0x30", "0x40", "0x50", "0x60", "0x70", "qword ptr [rax + 0x18]"}
    af = NS(fg=NS(calls_from=lambda h, ends: set(calls) if h == 0x1000 else set(), primary=lambda h: h,
                  reach=lambda h, primary: iter(range(3 if h == 0x1000 else MAX_BLOCKS))),
            kind=lambda t: "fetch" if t == 0x10 else "unclassified" if t == 0x70 else "unlisted",
            through_thunks=lambda t: 0x21 if t == 0x60 else t,
            se=NS(is_guard_ctor=lambda t: t in (0x20, 0x21), is_guard_dtor=lambda t: t == 0x30),
            hr=NS(cookie_check=lambda t: t == 0x40), ends=lambda t: t == 0x50)
    assert engine_calls(af, 0x1000) == ["0x70", "qword ptr [rax + 0x18]"]
    assert engine_calls(af, 0x2000) is None


def test_a_script_header_no_class_needs_is_removed(tmp_path):
    """Writing the headers removes sow/script/<class>.hpp of a class none of whose static functions
    names a free function any more: a stale header would declare what is no longer proven."""
    from sdkgen.emit_cpp import emit
    classes = {"Root": {"name": "Root", "parent": None, "children": [], "size": 0x20, "flags": 1,
                        "abstract": False, "unknown30": 8}}
    f = {"name": "System::GetPlayer", "class": "System", "method": "GetPlayer", "function": "0x10",
         "ret": "BaseClass*", "params": [], "status": "proven", "evidence": ["System:GetPlayer"],
         "at": [("steam-1.21", "0x10")], "everywhere": True}
    inc = str(tmp_path / "include")
    emit(inc, classes, ["Root"], {"Root": 3}, {}, statics={"System": [f]})
    assert os.listdir(os.path.join(inc, "sow", "script")) == ["System.hpp"]
    emit(inc, classes, ["Root"], {"Root": 3}, {}, statics={"Math": [dict(f, name="Math::GetPlayer", **{"class": "Math"})]})
    assert os.listdir(os.path.join(inc, "sow", "script")) == ["Math.hpp"]
    with open(os.path.join(inc, "sow", "sow.hpp"), encoding="utf-8") as fh:
        assert '#include "sow/script/Math.hpp"' in fh.read()


def test_what_another_build_holds_back():
    """A signature is as proven as every build's code leaves it: the reasons are those of the build that holds it back."""
    from sdkgen.__main__ import functions_by_class, functions_of
    may = "its code reads r9, which its call site may set and the walk does not follow"

    def fn(name, status, *reasons):
        return {"name": f"Math::{name}", "class": "Math", "method": name, "function": "0x10", "status": status, "reasons": list(reasons)}
    mine = [fn("A", "result", "nothing uses it"), fn("B", "proven"), fn("C", "proven"), fn("D", "unproven", "mine")]
    theirs = [fn("A", "unproven", may), fn("B", "unproven", may, "argument 2 has no C type"), fn("C", "result", may), fn("D", "unproven", may)]
    want = [("A", "unproven", [may]), ("B", "proven", []), ("C", "proven", []), ("D", "unproven", ["mine"])]
    show = [(f["method"], f["status"], f["reasons"]) for f in held_back(mine, theirs)]
    assert show == want and mine[0]["status"] == "result", "the build's own data stays"
    assert held_back(mine, []) == mine
    cats = {b: {"arguments": {"functions": {"functions": [], "statics": fs, "refused": ["x"]}}} for b, fs in (("steam-1.21", mine), ("gog-1.21", theirs))}
    assert [(f["method"], f["status"], f["reasons"]) for f in functions_by_class(cats, "steam-1.21", "statics")["Math"]] == want
    doc = functions_of(cats, "steam-1.21")
    assert ([(f["method"], f["status"], f["reasons"]) for f in doc["statics"]], doc["functions"], doc["refused"]) == (want, [], ["x"]) and functions_of({}, "steam-1.21") == {}


def test_the_builds_agree_on_the_static_functions():
    """The build comparison (sdkgen compare) holds the free functions to agree too: by name,
    signature and status, never by address."""
    from sdkgen.arguments import compare_arguments

    def cat(status, at, reasons=("argument 2 has no C type",)):
        return {"arguments": {"bindings": [], "globals": [], "functions": {"functions": [], "statics": [
            {"name": "System::GetPlayer", "function": at, "ret": "BaseClass*", "params": [], "status": status, "reasons": list(reasons)}]}}}
    assert compare_arguments(cat("proven", "0x10"), cat("proven", "0x20"))["functions_agree"]
    assert not compare_arguments(cat("proven", "0x10"), cat("unproven", "0x10"))["functions_agree"]
    # one the other build's code may read more of (a log call this build lacks) is unproven on both; any other reason is a disagreement
    may = ("its code reads r9, which its call site may set and the walk does not follow",)
    assert all(compare_arguments(x, y)["functions_agree"] for x, y in ((cat("result", "0x10"), cat("unproven", "0x10", may)), (cat("unproven", "0x10", may), cat("result", "0x10"))))
    assert not compare_arguments(cat("result", "0x10"), cat("unproven", "0x10", may + ("argument 2 has no C type",)))["functions_agree"]
    # a method on one build, a free function on the other: no agreement
    method = cat("proven", "0x10")
    fs = method["arguments"]["functions"]
    fs["functions"], fs["statics"] = fs["statics"], []
    assert not compare_arguments(method, cat("proven", "0x10"))["functions_agree"]


def test_a_static_function_has_an_address_id():
    """Item 2.1's IDs take the free functions too, by name: System::GetPlayer."""
    from sdkgen.addresses import method_ids
    assert method_ids({"functions": [], "statics": [{"name": "System::GetPlayer", "function": "0x10",
                                                     "evidence": ["System:GetPlayer"]}]}) == \
        {"System::GetPlayer": ("0x10", ("System:GetPlayer",))}


def test_a_static_function_is_declared_in_its_script_namespace():
    """Roadmap 3.10: sow/script/<class>.hpp declares each proven free function as a call through the
    running build's address of it, in sow::script::<class>; an unproven one, or one not every build
    has, is listed only."""
    from sdkgen.emit_cpp import script_header
    at = [("Steam", "0x2f9f90"), ("Gog", "0x123")]
    player = {"name": "System::GetPlayer", "class": "System", "method": "GetPlayer", "function": "0x2f9f90",
              "ret": "BaseClass*", "params": [], "status": "proven", "evidence": ["System:GetPlayer"], "at": at,
              "everywhere": True}
    rand = dict(player, name="System::GetRandomInt", method="GetRandomInt", ret="int32",
                params=[("int32", "nArg1"), ("int32", "nArg2")], evidence=["Math:GetRandomInt"])
    mode = dict(player, name="System::SetMode", method="SetMode", ret=None, status="unproven", params=[("int32", "nMode")])
    alarm = dict(player, name="System::DisableAlarm", method="DisableAlarm", ret=None, status="result",
                 params=[("void*", "pAlarm")])
    text = script_header("System", [player, rand, mode, alarm])
    # a return type not proven: declared void, the marker before every specifier (standard C++)
    assert "SOW_UNPROVEN_RESULT inline void DisableAlarm(void* pAlarm) {" in text
    assert "namespace sow {\nclass BaseClass;\n}" in text and "namespace sow::script::System {" in text
    body = text[text.index("inline sow::BaseClass* GetPlayer() {"):text.index("inline int32 GetRandomInt")]
    assert [x.strip() for x in body.splitlines() if x.strip()][1:] == [
        "void* at = sow::Address(sow::ids::System::GetPlayer);", "if (at == nullptr) {",
        "sow::detail::Unavailable(sow::ids::System::GetPlayer);", "}",
        "return reinterpret_cast<sow::BaseClass* (*)()>(at)();", "}", "// Lua Math:GetRandomInt; Steam 0x2f9f90, Gog 0x123"]
    assert "return reinterpret_cast<int32 (*)(int32, int32)>(at)(nArg1, nArg2);" in text
    assert "//   void SetMode(int32 nMode); (unproven)" in text and "inline void SetMode" not in text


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
    Lua method pushes (17 used as a pointer by the function's own code, 1 a pointer by the call
    site's value), 8 bools and 1 pointer by the functions' own code; 7 are unproven (5 pass an int32 Lua argument one byte wide). Of the 526
    whose result nothing uses, the other call sites in the exe type one (AttachCinemaArmor: a
    bool by its 9 sites); at 452 on Steam (453 on GOG) none of them reads it."""
    steam, gog = _data_functions("steam-1.21"), _data_functions("gog-1.21")
    for got in (steam, gog):
        st = collections.Counter(f["status"] for f in got["functions"])
        assert (len(got["functions"]), st["proven"], st["result"], st["unproven"], len(got["refused"])) == \
            (744, 211, 526, 7, 116)
        assert sum(1 for f in got["functions"] if f["proofs"]) == 27
        lists = [p for f in got["functions"] for p in f["proofs"] if "the address of the list the Lua method pushes" in p]
        assert (len(lists), sum(1 for p in lists if p.endswith("its code uses it as void*"))) == (18, 17)
        assert [f["name"] for f in got["functions"] if (f["ret_proof"] or "").endswith("call sites in the exe")] == \
            ["CClientCinematicModel::AttachCinemaArmor"]
    unread = [sum(1 for f in got["functions"] for w in f["reasons"] if "none of its" in w) for got in (steam, gog)]
    assert unread == [452, 453]
    # roadmap 3.6: the methods whose returned value is a field of this (48), one through a member (12)
    # or one further in (4), read in the register their handlers read, null checks and truths by
    # branches read (every branch on the way to a 1 read); none whose result no handler uses has
    # one. 58 store a Lua argument at one field of each object it reaches and nowhere they cannot
    # follow it (measured 2026-12-19: 34 fields of this, 23 through a member, 2 further in), a
    # bool's truth being the bool and a register a callee leaves kept across its call; 3 store it
    # in two objects. 25 write one field of their object, of a value made from a Lua argument
    # (writepaths), alike on both builds
    for got in (steam, gog):
        depths = collections.Counter(len(f["path"]["offsets"]) for f in got["functions"] if f.get("path"))
        assert dict(depths) == {1: 48, 2: 13, 3: 4}
        assert [f["name"] for f in got["functions"] if f.get("path") and len(f["path"]["offsets"]) == 2] == [
            "CCharacter::GetHealth", "CCharacter::GetHealthMax", "CCharacter::GetHealthPct", "CCharacter::GetXPLevel",
            "CCharacter::IsDead", "DynamicObjectGroup::GetStateRecord", "NPC::IsDispatched", "NPC::IsInfighting",
            "Quest::GetSimEventRecord",
            "Quest::GetSimEventUnlockSubjectTrait", "QuestRelay::GetAreaRecord", "QuestRelay::GetQuestOverride",
            "QuestRelay::GetQuestRecord"]
        kept = collections.Counter(len(p["offsets"]) for f in got["functions"]
                                   for p in (f.get("stored") or {}).get("2") or [])
        assert (dict(kept), sum(1 for f in got["functions"] if f.get("stored"))) == ({1: 34, 2: 23, 3: 2}, 58)
        assert sum(1 for f in got["functions"] if f.get("written")) == 25
        assert [f["name"] for f in got["functions"] if len((f.get("stored") or {}).get("2") or []) > 1] == [
            "NavMarker::SetQuestRecord", "WorldCameraController::SetAllowHints", "WorldCameraController::SetEnabled"]
        assert [f["name"] for f in got["functions"] if f.get("path") and f["ret"] is None] == []
    paths = [{f["name"]: f.get("path") for f in got["functions"]} for got in (steam, gog)]
    assert paths[0] == paths[1]
    stored = [{f["name"]: (f.get("stored"), f.get("written")) for f in got["functions"]} for got in (steam, gog)]
    assert stored[0] == stored[1]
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


def test_the_data_names_the_free_functions():
    """arguments.json's free functions (roadmap 3.10), measured 2026-12-18: 23 on both builds, alike
    in name, signature, status and handler: 7 proven whole, 8 with proven parameters, 8 unproven.
    211 refusals, each with why, account for the other 214 of the 237 static handlers besides
    Create and Serialize: 47 call their function on an object a global leads to (a method of its
    class: step 2), 8 shaped as a method, 48 call no engine function, 8 another too, and 3
    functions are reached by two script functions each. Steam and GOG refuse the same, at their
    own addresses. Faction::ForceRepickBundles takes nothing on Steam; GOG's code calls a variadic logger
    once more with two arguments, which may read r9 and xmm1-3, so it is held back on both."""
    steam, gog = _data_functions("steam-1.21"), _data_functions("gog-1.21")
    assert [f["reasons"] for d in (steam, gog) for f in d["statics"] if f["name"] == "Faction::ForceRepickBundles"] == [
        ["nothing uses its result, and its code may return one; none of its 1 call sites in the exe reads it"],
        ["its code reads r9, xmm1, xmm2, xmm3, which its call site may set and the walk does not follow"]]
    steam, gog = ({**x, "statics": held_back(x["statics"], y["statics"])} for x, y in ((steam, gog), (gog, steam)))
    for got in (steam, gog):
        st = collections.Counter(f["status"] for f in got["statics"])
        assert (len(got["statics"]), st["proven"], st["result"], st["unproven"], len(got["statics_refused"])) == \
            (23, 7, 8, 8, 211)
        why = [w.split(": ", 1)[1] for w in got["statics_refused"]]
        assert (sum(1 for w in why if w.endswith("a method of that object's class, not a free function")),
                sum(1 for w in why if "position 1 may be a method's this" in w),
                sum(1 for w in why if w == "it calls no engine function"),
                sum(1 for w in why if w.startswith("it also calls ")),
                sum(1 for w in why if "script functions name it" in w)) == (47, 8, 48, 8, 3)

    def neutral(got):
        return [(f["name"], f["ret"], [tuple(p) for p in f["params"]], f["status"], f["evidence"],
                 [re.sub(r"its code reads .*?, which", "its code reads, which", w) for w in f["reasons"]])
                for f in got["statics"]]
    assert neutral(steam) == neutral(gog)
    # an entry may begin with the function's address, which orders it on each build its own way
    assert sorted(re.sub(r"0x[0-9a-f]+", "", w) for w in steam["statics_refused"]) == \
        sorted(re.sub(r"0x[0-9a-f]+", "", w) for w in gog["statics_refused"])
    assert [f["name"] for f in steam["statics"] if f["status"] == "proven"] == [
        "CombatManager::DoesAttackUseCategory", "Engine::GetActivePlayer", "Faction::IsEventOnEventList",
        "Faction::IsTraitOnTraitList", "Math::GetRandomFloat", "Math::GetRandomInt", "System::GetPlayer"]
    by = {b: {f["name"]: f for f in got["statics"]} for b, got in (("steam", steam), ("gog", gog))}
    assert by["steam"]["System::GetPlayer"]["function"] == "0x2f9f90"
    assert by["steam"]["System::GetPlayer"]["function"] != by["gog"]["System::GetPlayer"]["function"]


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
        "ret_proof": "its use by the Lua method", "proofs": [], "evidence": [names[0]]}], "refused": [],
        "statics": [], "statics_refused": []}                  # two methods' handlers: no static one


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
    parameter by the call site's own value; nothing reads either result. The Lua argument is a record of the database (3.21)."""
    from conftest import argflow_classes
    from sdkgen.arguments import read_functions
    names = ["AINodeAttract:GetUsers", "NPC:GetFollowers"]
    got = read_functions(steam_flow.af, [steam_flow.by[n] for n in names], [steam_flow.flow(n) for n in names],
                         argflow_classes(steam_table, steam_vtables), steam_flow.side)
    filled = "parameter 1 (rdx, the address of the list the Lua method pushes): its code uses it as void*"
    assert [(f["name"], f["function"], f["params"], f["status"], f["proofs"]) for f in got["functions"]] == [
        ("AINodeAttract::GetUsers", "0x1acec0c", [("void*", "pArg1")], "result", [filled]),
        ("NPC::GetFollowers", "0x1a8c900", [("void*", "pArg1"), ("db::Record*", "pArg2")], "result", [filled])]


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
        ("CCharacter::SetCanGainMenaceXP", {"2": [{"offsets": ["0x26a8", "0x4a6"], "kind": "i8"}]})]


def test_static_functions_of_the_steam_exe(steam_flow, steam_table, steam_vtables):
    """Roadmap 3.10 (measured 2026-12-18). System:GetPlayer's handler calls 0x2F9F90 (the Lua state
    left in rcx, which the function does not read) and pushes its result through 0x4FD368, besides
    keeping the Lua stack: BaseClass* System::GetPlayer(), proven. Math:GetRandomInt hands its two
    integers to 0x164918 in ecx and edx; the function hands r8 and r9 on unwritten to an import,
    and the handler leaves neither written: int32 GetRandomInt(int32, int32), proven. Math:
    GetRandomFloat hands 0x114A314 the float its last fetch leaves in xmm0 and a copy of the other
    in xmm1: float GetRandomFloat(float, float), proven (a fetch's value is as wide as the register
    it returns in, all of xmm0). QuestSystem:MarkQuestComplete hands 0x103EF50 the record a search
    finds by its ID: unproven (argument 2 has no C type, a search's result standing for it, and the
    call site leaves r9 written, which the function may read; `or edx, -1` reads none of rdx). Faction:SetAreaPlayerOwned calls 0x1B5ECA8 on the
    object at [global 0x26FFAA8] + 0x6C68, and Faction:SetAllCurrentWorldAreasPlayerOwned calls it
    so with its bool for each entry of a list 0x1A03E88 fills and 0x169CC0 frees: a method of that
    object's class. Faction:AddFactionSimEventPicker hands its picker to 0x1C1B200 called on what
    0x18DE04 returns: it also calls 0x18DE04. None of the three names a free function."""
    from conftest import argflow_classes
    from sdkgen.arguments import read_functions
    names = ["System:GetPlayer", "Math:GetRandomInt", "Math:GetRandomFloat", "QuestSystem:MarkQuestComplete",
             "Faction:SetAllCurrentWorldAreasPlayerOwned", "Faction:SetAreaPlayerOwned",
             "Faction:AddFactionSimEventPicker"]
    got = read_functions(steam_flow.af, [steam_flow.by[n] for n in names], [steam_flow.flow(n) for n in names],
                         argflow_classes(steam_table, steam_vtables), steam_flow.side)
    assert [(f["name"], f["function"], f["ret"], f["params"], f["status"]) for f in got["statics"]] == [
        ("Math::GetRandomFloat", "0x114a314", "float", [("float", "fArg1"), ("float", "fArg2")], "proven"),
        ("Math::GetRandomInt", "0x164918", "int32", [("int32", "nArg1"), ("int32", "nArg2")], "proven"),
        ("QuestSystem::MarkQuestComplete", "0x103ef50", None,
         [("uint64", "nArg1"), ("uint64", "nArg2")], "unproven"),
        ("System::GetPlayer", "0x2f9f90", "BaseClass*", [], "proven")]
    (quest,) = [f for f in got["statics"] if f["method"] == "MarkQuestComplete"]
    assert quest["reasons"] == ["argument 2 has no C type", "the call also passes a value (field) in r9, which its "
                                "code reads",
                                "the parameters it is passed leave a position out"]
    method = "it calls 0x1b5eca8 on an object the global 0x26ffaa8 leads to: a method of that object's class, " \
             "not a free function"
    assert got["statics_refused"] == [
        "Faction:AddFactionSimEventPicker: it also calls 0x18de04",
        f"Faction:SetAllCurrentWorldAreasPlayerOwned: {method}", f"Faction:SetAreaPlayerOwned: {method}"]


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



def test_the_one_field_a_method_writes():
    """Roadmap 3.6: functions_json records, by Lua argument, the one field of its object a method
    writes of a value made from it (writepaths, read in the register its call sites hand it in);
    written_field reads it from the walk: one field written, made from that argument's register."""
    from sdkgen.arguments import written_field

    class Fake:
        def writes(self, f):
            return {0x10: [((0x30,), "i32", frozenset({"rdx"})), ((0x40, 8), "i8", frozenset())],
                    0x20: [((0x30,), "i32", frozenset({"rdx"})), ((0x34,), "i8", frozenset())],
                    0x30: None}[f]
    assert written_field(Fake(), 0x10, {2: "rdx", 3: "r8"}) == {"2": {"offsets": ["0x30"], "kind": "i32"}}
    assert [written_field(Fake(), f, {2: "rdx"}) for f in (0x20, 0x30)] == [None, None]
    asked = []
    pair = row("Obj", "SetPair", calls=[("0x60", "self", [(3, 2, "bool", 1, "r8")])], args={2: "flows"})
    got = functions_json([pair], {"Obj:SetPair": "Obj"}, lambda f: ["rcx", "rdx", "r8"], lambda f: None,
                         written=lambda f, regs: asked.append((f, regs)) or {"2": {"offsets": ["0x30"], "kind": "i8"}})
    assert asked == [(0x60, {2: "r8"})]
    assert got["functions"][0]["written"] == {"2": {"offsets": ["0x30"], "kind": "i8"}}
