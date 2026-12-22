# SPDX-License-Identifier: MIT
"""What the code proves of the slots nothing names (sdkgen/slotproof.py, roadmap 3.11 step 4): each rule
on made-up classes and records, then the committed data of both builds, and the method held blind to the
slots whose signatures the Lua bindings prove. No exe needed."""

import copy

import pytest

from sdkgen import derive
from sdkgen import signatures as bound
from sdkgen import slotproof as sp

BUILDS = ("steam-1.21", "gog-1.21")


def _classes(**tables):
    """name=(parent, slots): a C++ line of classes with resolved tables."""
    out = {}
    for n, (parent, slots) in tables.items():
        out[n] = {"name": n, "parent": parent, "children": [], "classdef_children": [],
                  "vtable": {"status": "resolved", "slots": slots, "slot_count": len(slots)}}
    for n, c in out.items():
        if c["parent"]:
            out[c["parent"]]["children"].append(n)
    return out


def _ret(kind, *values, complete=True, **params):
    return {"kind": kind, "values": [list(v) for v in values], "complete": complete, "why": "", "params": params}


VOID, UNKNOWN = _ret("void"), _ret("unknown", complete=False)
TRUTH, ZERO = _ret("value", ("rax", "truth", 1)), _ret("value", ("rax", "const:0", 1))


def _read(definite=(), possible=None, calls=()):
    return {"definite": {n: {"at": "0x0"} for n in definite}, "possible": list(definite if possible is None else possible),
            "this_calls": list(calls), "pointer": [], "truncated": False}


def test_the_return_one_implementation_proves():
    """void by one that returns nothing; float, double and a pointer by one that returns it, whatever
    those that cannot be read do: the overrides of a slot share its return type."""
    assert sp.return_type([VOID, UNKNOWN], {})[0] == "void"
    assert sp.return_type([_ret("value", ("xmm0", "float", 4)), UNKNOWN, None], {})[0] == "float"
    assert sp.return_type([_ret("value", ("xmm0", "double", 8))], {})[0] == "double"
    for kind, where in (("member", "its object"), ("static", "the image")):
        got = sp.return_type([_ret("value", ("rax", kind, 8)), _ret("value", ("rax", "const:0", 4)), UNKNOWN], {})
        assert got == ("void*", f"an implementation returns the address of a place in {where}")
    both = [_ret("value", ("rax", "static", 8)), _ret("value", ("rax", "member", 8))]
    assert sp.return_type(both, {}) == ("void*", "an implementation returns the address of a place in the image or its object")
    assert sp.return_type([_ret("value", ("rax", "addr", 8))], {})[0] is None      # arithmetic, for all it says
    assert sp.return_type([_ret("unknown", ("rax", "member", 8))], {})[0] is None  # it may return nothing


def test_a_bool_needs_every_implementation():
    """0 or 1 on every path of every implementation, one of them in al alone: `mov eax, 1` everywhere may
    be an int, and one that cannot be read may return 2."""
    assert sp.return_type([TRUTH, ZERO], {}) == ("bool", "every implementation (2) returns 0 or 1, in al")
    wide = _ret("value", ("rax", "const:1", 4))
    assert sp.return_type([TRUTH, wide], {})[0] == "bool"
    assert sp.return_type([wide, _ret("value", ("rax", "const:0", 4))], {})[0] is None
    assert sp.return_type([TRUTH, UNKNOWN], {})[0] is None
    assert sp.return_type([TRUTH, None], {})[0] is None
    assert sp.return_type([TRUTH, _ret("value", ("rax", "const:2", 1))], {})[0] is None
    assert sp.return_type([TRUTH, _ret("value", ("rax", "load", 1))], {})[0] is None
    assert sp.return_type([], {})[0] is None


COND = [["condition", 1, []]]
DEREF = [["dereferenced", 8, []]]


def test_the_return_the_callers_prove():
    """A caller's use types the result where no implementation does, and agrees with the one that does;
    one that only hands the value on uses nothing."""
    assert sp.return_type([UNKNOWN], {"rax": [DEREF, DEREF]}) == ("void*", "2 callers' uses")
    assert sp.return_type([UNKNOWN], {"rax": [COND]}) == ("bool", "a caller's use")
    assert sp.return_type([TRUTH], {"rax": [COND]}) == \
        ("bool", "every implementation (1) returns 0 or 1, in al; a caller's use")
    handed = {"rax": [[["passed", 8, []], ["returned", 8, []]]]}
    assert sp.used_type(handed) == (None, 0) and sp.return_type([VOID], handed)[0] == "void"
    # one caller tests a byte, another reads four: the type holds what the widest reads
    assert sp.used_type({"rax": [COND, [["compared signed", 4, []]]]}) == ("int32", 2)


def test_what_contradicts_a_return():
    """Evidence against a type leaves the slot undecided: nothing and a value, nothing and a caller's
    use, two types, a value the type does not hold."""
    assert sp.return_type([VOID, TRUTH], {}) == (None, "one implementation returns nothing and another a value")
    assert sp.return_type([VOID], {"rax": [COND]}) == \
        (None, "one implementation returns nothing and a caller uses the result")
    member = _ret("value", ("rax", "member", 8))
    assert sp.return_type([member], {"rax": [COND]}) == (None, "they prove different types: bool, void*")
    assert sp.return_type([member, _ret("value", ("rax", "truth", 1))], {}) == \
        (None, "proven void*, but an implementation returns truth in rax (1 bytes)")
    assert sp.return_type([member, _ret("value", ("rax", "load", 2))], {})[0] is None
    assert sp.return_type([member, _ret("value", ("rax", "load", 8), ("rax", "const:0", 4))], {})[0] == "void*"
    floats = _ret("value", ("xmm0", "float", 4))
    assert sp.return_type([floats, _ret("value", ("xmm0", "zero", 16))], {})[0] == "float"
    assert sp.return_type([floats, _ret("value", ("xmm0", "double", 8))], {})[0] is None
    assert sp.return_type([floats, _ret("value", ("rax", "load", 4))], {})[0] is None
    assert sp.return_type([_ret("value", ("xmm0", "xmm", 16))], {"rax": [COND]})[0] is None


def _params(records, own, *calls, **tables):
    """The parameters of slot 0 of the first class, called by `calls`: (reads, why)."""
    classes = _classes(**tables)
    held = sp.holders(classes, next(iter(classes)), 0)
    names, whole = sp.reads(sp.resolve(records, list(classes.values())), held, 0)
    return sp.param_list(names, whole, own, held, sp.passed([dict({"slot": 0}, **c) for c in calls]))


def test_when_a_parameter_list_is_whole():
    """Every position some implementation surely reads, none that one may read beside them, no gap, one
    register class for each."""
    one = dict(A=(None, ["0x1"]), B=("A", ["0x2"]))
    own = {"0x1": _ret("void", rdx="void*"), "0x2": _ret("void", rdx="void*")}
    assert _params({"0x1": _read(["rdx"]), "0x2": _read()}, own, **one) == ([("rdx", "void*", 8)], [])
    assert _params({"0x1": _read(), "0x2": _read()}, own, **one) == ([], [])
    assert _params({"0x1": _read(["rdx"]), "0x2": _read([], ["r8"])}, own, **one)[1] == ["an implementation may read more"]
    unread = dict(_read(), possible=None)
    assert _params({"0x1": _read(["rdx"]), "0x2": unread}, own, **one)[1] == ["an implementation may read more"]
    assert _params({"0x1": _read(["r8"]), "0x2": _read()}, own, **one)[1] == ["a position between is read by none"]
    both = {"0x1": _ret("void", rdx="void*"), "0x2": _ret("void", xmm1="float")}
    assert _params({"0x1": _read(["rdx"]), "0x2": _read(["xmm1"])}, both, **one)[1] == \
        ["a position is taken in an integer register and in xmm"]


def test_what_the_calls_say_of_a_parameter_list():
    """A call that leaves the next position unset closes a list no implementation closes; one that
    passes a register proves a parameter none reads; one that leaves a position the list holds unset
    contradicts it."""
    one = {"0x1": _read(["rdx"], ["rdx", "r8"])}
    own, table = {"0x1": _ret("void", rdx="void*")}, dict(A=(None, ["0x1"]))
    more = ["an implementation may read more"]
    assert _params(one, own, **table)[1] == _params(one, own, {}, **table)[1] == _params(one, own, {"stale": 4}, **table)[1] == more
    assert _params(one, own, {"stale": 3}, {"stale": 4}, **table) == ([("rdx", "void*", 8)], [])
    assert _params(one, own, {"stale": 2}, **table)[1] == ["a call leaves position 2 unset"]
    assert _params({"0x1": _read()}, own, {"stale": 2}, **table) == ([], [])
    unread = {"0x1": dict(_read(), possible=None)}
    assert _params(unread, own, {"stale": 2}, **table) == ([], [])
    given = _params(unread, {}, {"passes": {"rdx": 4}}, {"passes": {"rdx": 1}, "stale": 3}, **table)
    assert given == ([("rdx", None, 1)], [])                    # a byte written alone: the whole parameter
    assert _params(unread, {}, {"passes": {"rdx": 8}, "stale": 3}, **table) == ([("rdx", None, 8)], [])
    assert _params({"0x1": _read()}, {}, {"passes": {"rdx": 8}}, **table) == ([("rdx", None, 8)], [])
    assert _params(unread, {}, {"passes": {"r8": 8}, "stale": 4}, **table)[1] == ["a position between is read by none"]


def test_the_type_a_call_passes():
    """In xmm a call's float or double types a parameter no implementation types; calls that differ, or
    write neither, type none."""
    unread, table = {"0x1": dict(_read(), possible=None)}, dict(A=(None, ["0x1"]))

    def of(*writes):
        return _params(unread, {}, *({"passes": {"xmm1": w}, "stale": 3} for w in writes), **table)
    assert of(4) == of(4, 4) == ([("xmm1", "float", 8)], [])
    assert of(8) == ([("xmm1", "double", 8)], [])
    assert of(16)[1] == of(4, 8)[1] == ["position 2 (xmm1) has no proven type"]


def test_the_type_of_a_position():
    """The type one implementation's uses prove, unless another's prove a different one or read more
    bytes than it has; with none, the width read, in an integer register only."""
    one = dict(A=(None, ["0x1"]), B=("A", ["0x2"]))
    reads = {"0x1": _read(["rdx"]), "0x2": _read(["rdx"])}

    def of(a, b):
        return _params(reads, {"0x1": a, "0x2": b}, **one)[0][0][1:]
    typed = _ret("void", rdx="bool")
    assert of(typed, _ret("void")) == ("bool", 8)                          # the other only hands it on
    assert of(typed, dict(_ret("void", rdx=None), widths={"rdx": 1})) == ("bool", 1)
    assert of(typed, dict(_ret("void", rdx=None), widths={"rdx": 4})) == (None, 8)
    assert of(typed, _ret("void", rdx="int32")) == (None, 8)
    assert of(dict(_ret("void", rdx=None), widths={"rdx": 1}), dict(_ret("void", rdx=None), widths={"rdx": 4})) == (None, 4)
    assert of(_ret("void"), _ret("void")) == (None, 8)
    xmm = {"0x1": _read(["xmm1"])}
    assert _params(xmm, {"0x1": _ret("void")}, A=(None, ["0x1"]))[1] == ["position 2 (xmm1) has no proven type"]
    assert _params(xmm, {"0x1": _ret("void", xmm1="float")}, A=(None, ["0x1"])) == ([("xmm1", "float", 8)], [])
    stack = {"0x1": _read(["rdx", "r8", "r9", "s5"])}
    assert _params(stack, {"0x1": _ret("void")}, A=(None, ["0x1"]))[1] == ["position 5 (s5) has no proven type"]


def _site(slot, **uses):
    return dict({"slot": slot, "tail": False}, **uses)


def test_which_slot_a_call_is_of():
    """A site belongs to the class on its object's line that declares the slot, where all the classes
    the object may be of agree; each site counts once however many functions reach it."""
    classes = _classes(A=(None, ["0x1", "0x2"]), B=("A", ["0x1", "0x3", "0x4"]), C=(None, ["0x1", "0x5"]))
    plan = {"A": range(0, 2), "B": range(2, 3), "C": range(0, 2)}
    args = {"slot_calls": {"functions": {"0x2": ["0x10"], "0x3": ["0x10", "0x20"], "0x1": ["0x30"], "0x9": ["0x40"]},
                           "sites": {"0x10": _site(1, rax=COND), "0x20": _site(2, rax=DEREF), "0x30": _site(1, rax=COND),
                                     "0x40": _site(0, xmm0=[["converted", 4, ["f2d"]]])}},
            "functions": {"functions": [{"function": "0x9", "class": "B"}]}}
    got = sp.callers(classes, plan, args)
    assert {k: sp.caller_uses(v) for k, v in got.items()} == \
        {("A", 1): {"rax": [COND]}, ("B", 2): {"rax": [DEREF]}, ("A", 0): {"xmm0": [[["converted", 4, ["f2d"]]]]}}


def test_slots_that_are_one_function():
    """Two declarations whose tables hold one function at one index are one virtual: what either's
    implementations prove holds for both, through a third as well; at another index they are not."""
    classes = _classes(A=(None, ["0x1", "0x2"]), A2=("A", ["0x1", "0x3"]), B=(None, ["0x1", "0x3"]),
                       C=(None, ["0x9", "0x1"]))
    keys = [("A", 0), ("A", 1), ("B", 0), ("B", 1), ("C", 0), ("C", 1)]
    got = sp.shared(classes, keys)
    assert got[("A", 0)] == got[("B", 0)] == [("A", 0), ("B", 0)]
    assert got[("A", 1)] == got[("B", 1)] == [("A", 1), ("B", 1)]
    assert got[("C", 0)] == [("C", 0)] and got[("C", 1)] == [("C", 1)]
    args = {"slot_params": {"functions": {"0x1": _read(), "0x2": _read(["rdx"]), "0x3": _read(), "0x9": _read()}},
            "slot_returns": {"0x1": TRUTH, "0x2": _ret("void", rdx="void*"), "0x3": UNKNOWN, "0x9": UNKNOWN}}
    plan = {"A": range(0, 2), "A2": range(2, 2), "B": range(0, 2), "C": range(0, 2)}
    sigs = sp.signatures(classes, plan, {}, args)
    b = sigs[("B", 1)]                             # B's own function reads nothing; A's override of it does
    assert (b["ret"], b["params"], b["status"], b["same_as"]) == ("void", [("void*", "pArg1")], "proven", [("A", 1)])
    assert b["implementations"] == 2 and b["params_proof"] == "no implementation may read another"


def test_the_status_of_a_slot():
    """proven: both; result: the parameters alone; partial: neither whole. A named slot and a root's
    destructor are none of its business, and without slot_params it says nothing."""
    classes = _classes(A=(None, ["0x1", "0x2", "0x3", "0x4"]))
    classes["A"]["vtable"]["destructor"] = {"frees": "0x8"}
    args = {"slot_params": {"functions": {"0x1": _read(), "0x2": _read(), "0x3": _read(["rdx"], ["rdx", "r8"]), "0x4": _read()}},
            "slot_returns": {"0x1": VOID, "0x2": TRUTH, "0x3": VOID, "0x4": UNKNOWN}}
    plan = {"A": range(0, 4)}
    got = sp.signatures(classes, plan, {("A", 3): {}}, args)
    assert {k: v["status"] for k, v in got.items()} == {("A", 1): "proven", ("A", 2): "partial"}
    assert got[("A", 2)]["ret"] == "void" and got[("A", 2)]["why"] == ["an implementation may read more"]
    assert sp.signatures(classes, plan, {}, args)[("A", 3)]["status"] == "result"
    assert got[("A", 2)]["params_proof"] is None
    called = dict(args, slot_calls={"functions": {"0x2": ["0x10"]}, "sites": {"0x10": {"slot": 2, "tail": False, "stale": 3}}})
    closed = sp.signatures(classes, plan, {}, called)[("A", 2)]
    assert (closed["status"], closed["params"], closed["params_proof"]) == \
        ("proven", [("uint64", "nArg1")], "a call leaves position 3 unset")
    assert sp.signatures(classes, plan, {}, {}) == sp.signatures(classes, plan, {}, None) == {}
    assert sp.signatures(classes, plan, {}, {"slot_returns": {}}) == {}


def _build(build):
    """(classes on the C++ line, slot plan, named slots, arguments.json) of a build, from data/."""
    from sdkgen.__main__ import _catalogs, slot_plan
    cats = _catalogs()
    classes, _topo, _totals, _floors, plan, binds = slot_plan(cats, build)
    return classes, plan, derive.slot_names(classes, plan, binds)[0], cats[build]["arguments"]


def test_the_unnamed_slots_of_both_builds():
    """The 346 unnamed slots, measured 2026-12-21, on both builds alike: 87 proven whole, 90 with their
    parameters, 169 with neither. 28 of the 177 lists hold parameters."""
    from collections import Counter
    from sdkgen.__main__ import _catalogs, unnamed_differ
    assert unnamed_differ(_catalogs(), "gog-1.21", "steam-1.21") == {"compared": 346, "differ": []}
    got = sp.signatures(*_build("steam-1.21"))
    assert Counter(g["status"] for g in got.values()) == {"proven": 87, "result": 90, "partial": 169}
    assert Counter(g["ret"] for g in got.values()) == {None: 192, "void": 94, "bool": 28, "void*": 26, "float": 6}
    lists = [g["params"] for g in got.values() if g["status"] != "partial"]
    assert (sum(1 for p in lists if p), sum(len(p) for p in lists)) == (28, 34)

    def of(c, s):
        g = got[(c, s)]
        return g["status"], g["ret"], [t for t, _n in g["params"]]
    assert of("PhysicsTestRay", 0x25) == ("proven", "void", ["uint8"])          # stores dl at +0x1A9
    assert of("CCharacter", 0x71) == ("proven", "bool", ["uint32"])
    assert of("AINodeAbstract", 0x3E) == ("proven", "void*", ["void*"])
    assert of("AINodeAbstract", 0x3D) == ("result", None, ["void*", "void*", "bool"])
    assert of("BaseClass", 0x3) == ("proven", "void*", [])
    assert got[("BaseClass", 0x3)]["same_as"] == [("BaseLayerClass", 0x3), ("BrushBase", 0x3)]
    assert of("BaseClass", 0x4)[:2] == ("partial", "bool")                      # its result, not its parameters


def test_a_changed_reading_shows_in_the_comparison():
    """One build's implementation returning something else, a caller using the result otherwise or a
    parameter read on one build alone makes the builds differ, on every slot that is the same function."""
    from sdkgen.__main__ import _catalogs, unnamed_differ
    cats = _catalogs()

    def differ(change):
        gog = copy.deepcopy(cats["gog-1.21"])
        slots = {c["name"]: (c.get("vtable") or {}).get("slots") for c in gog["classes"]}
        change(gog["arguments"], slots)
        return unnamed_differ(dict(cats, **{"gog-1.21": gog}), "gog-1.21", "steam-1.21")["differ"]

    def returns_a_value(args, slots):
        args["slot_returns"][slots["PhysicsTestRay"][0x25]].update(kind="value", values=[["rax", "load", 4]])

    def reads_r8(args, slots):
        args["slot_params"]["functions"][slots["PhysicsTestRay"][0x25]]["possible"].append("r8")

    def used_as_an_int(args, _slots):
        for site in args["slot_calls"]["sites"].values():
            if site["slot"] == 0x3 and "rax" in site:
                site["rax"] = [["compared signed", 4, []]]
    assert differ(returns_a_value) == differ(reads_r8) == ["PhysicsTestRay slot 0x25"]
    assert differ(used_as_an_int) == ["BaseClass slot 0x3", "BaseLayerClass slot 0x3", "BrushBase slot 0x3"]


@pytest.mark.parametrize("build", BUILDS)
def test_held_blind_to_the_named_slots(build):
    """The method applied to the 64 slots whose signatures the Lua bindings prove, without them: no
    return type differs, and no whole list has a parameter of another kind or one too many. Three
    lists come out short: a parameter no implementation reads leaves no trace (their
    implementations are bare rets; the headers say so), which is why a whole list never claims to be
    the source's."""
    classes, plan, named, args = _build(build)
    mine = sp.signatures(classes, plan, {}, args)
    theirs = bound.signatures(classes, named, args)
    assert len(named) == 64 and set(named) <= set(mine)
    same = [k for k in named if theirs[k]["ret"] and mine[k]["ret"] == theirs[k]["ret"]]
    other = [k for k in named if theirs[k]["ret"] and mine[k]["ret"] not in (None, theirs[k]["ret"])]
    none = [k for k in named if not theirs[k]["ret"] and mine[k]["ret"]]
    assert (len(same), other, none) == (42, [], [])
    short, unlike, whole = [], [], 0
    for k in named:
        if mine[k]["why"]:
            continue
        whole += 1
        a, b = [t for t, _n in mine[k]["params"]], [t for t, _n in theirs[k]["params"]]
        proven = [t for _r, t, _k in mine[k]["reads"]]
        if len(a) < len(b):
            short.append(named[k]["name"])
        elif len(a) > len(b) or any(p not in (None, q) and not (p == "void*" and q.endswith("*"))
                                    for p, q in zip(proven, b)):
            unlike.append(named[k]["name"])
    assert (sorted(short), unlike) == (["DebugEnter", "DebugExit", "SetDepthOfFieldToDefaults"], [])
    assert whole == {"steam-1.21": 38, "gog-1.21": 36}[build]
