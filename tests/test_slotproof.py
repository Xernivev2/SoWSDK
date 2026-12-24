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


def _read(definite=(), possible=None, calls=(), others=()):
    return {"definite": {n: {"at": "0x0"} for n in definite}, "possible": list(definite if possible is None else possible),
            "this_calls": list(calls), "object_calls": list(others), "pointer": [], "truncated": False}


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
    sites = [dict({"slot": 0}, **c) for c in calls]
    names, shown = sp.reads(sp.resolve(records, list(classes.values())), held, 0, sites)
    return sp.param_list(names, shown.whole, own, held, sp.passed(sites))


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
    assert _params({"0x1": _read()}, {}, {"passes": {"r8": 8}, "stale": 4}, **table)[1] == ["a position between is read by none"]


def test_what_may_be_a_parameter_no_more():
    """A position taken in one kind of register, read by an implementation or passed by a call, is in no other, whatever
    an implementation may read there; nor is a position from the first a call leaves unset on, the stack's included."""
    table, own = dict(A=(None, ["0x1"]), B=("A", ["0x2"])), {"0x1": _ret("void", rdx="void*"), "0x2": _ret("void")}
    more = ["an implementation may read more"]
    assert _params({"0x1": _read(["rdx"]), "0x2": _read([], ["xmm1"])}, own, **table) == ([("rdx", "void*", 8)], [])
    assert _params({"0x1": _read(["rdx"]), "0x2": _read([], ["xmm2"])}, own, **table)[1] == more
    given = {"passes": {"rdx": 8}}
    assert _params({"0x1": _read(), "0x2": _read([], ["rdx", "xmm1"])}, own, given, **table) == ([("rdx", "void*", 8)], [])
    assert _params({"0x1": _read(), "0x2": _read([], ["rdx", "xmm1"])}, own, **table)[1] == more
    late = {"0x1": _read(), "0x2": _read([], ["xmm2", "r9", "s5", "s*"])}
    assert _params(late, own, {"stale": 3}, **table) == ([], []) and _params(late, own, {"stale": 4}, **table)[1] == more
    stack = {"0x1": _read(), "0x2": _read([], ["s5"])}
    assert _params(stack, own, **table)[1] == more and _params(stack, own, {"stale": 4}, **table) == ([], [])
    five = {"0x1": _read(["rdx", "r8", "r9", "s5"]), "0x2": _read([], ["s5", "s6"])}
    assert _params(five, own, **table)[1] == more and _params(dict(five, **{"0x2": _read([], ["s5"])}), own, **table)[1] == []


def test_a_gap_on_the_stack():
    """A parameter before one read from the stack lies there though nothing reads it; one in a register may be of either
    kind, and leaves the list open."""
    def of(*names):
        return _params({"0x1": _read(names)}, {"0x1": _ret("void", rdx="void*", s7="int32")}, A=(None, ["0x1"]))
    assert of("rdx", "r8", "r9", "s7") == ([("rdx", "void*", 8), ("r8", None, 8), ("r9", None, 8), ("s5", None, 8), ("s6", None, 8), ("s7", "int32", 8)], [])
    assert of("rdx", "r9")[1] == of("rdx", "r9", "s5")[1] == ["a position between is read by none"]


def test_the_stacks_positions():
    """What the calls store there and the types of the loads that read it, as of a register; a position before the last on the stack leaves none
    open, and one a call leaves unset ends the list past the fifth too."""
    full, table = ["rdx", "r8", "r9"], dict(A=(None, ["0x1"]))
    own = sp.with_stack({"0x1": _ret("void", rdx="void*", r8="void*", r9="void*")}, {"0x1": {"stack": {"s5": ["float", 4], "s6": [None, 2]}}})
    assert own == {"0x1": {"params": {"rdx": "void*", "r8": "void*", "r9": "void*", "s5": "float", "s6": None}, "widths": {"s5": 4, "s6": 2}}}
    three = [(r, "void*", 8) for r in full]
    assert _params({"0x1": _read([*full, "s5", "s6"])}, own, **table) == ([*three, ("s5", "float", 8), ("s6", None, 2)], [])
    given = {"passes": {"s7": 4, "s5": 4}}
    assert _params({"0x1": _read([*full, "s5"])}, own, given, **table) == ([*three, ("s5", "float", 8), ("s6", None, 2), ("s7", None, 4)], []), "a call's too"
    more = ["an implementation may read more"]
    assert _params({"0x1": _read(full, [*full, "s*"])}, own, **table)[1] == more and _params({"0x1": _read(full, [*full, "s*"])}, own, {"stale": 5}, **table) == (three, [])
    late = {"0x1": _read([*full, "s6"], [*full, "s5", "s6", "s*"])}
    assert _params(late, own, **table)[1] == more and _params(late, own, {"stale": 7}, **table) == ([*three, ("s5", "float", 8), ("s6", None, 2)], []), "s5 lies before s6"
    assert _params(late, own, {"stale": 8}, **table)[1] == more and _params(late, own, {"stale": 6}, **table)[1] == ["a call leaves position 6 unset"]


def test_the_type_a_call_stores_on_the_stack():
    """As wide as the narrowest store; a float or a double where each comes from an xmm register."""
    assert sp._passed_as("s5", [4, 8], 8) == (None, 4) and sp._passed_as("s5", [8], 4) == (None, 4) and sp._passed_as("s5", [4], 8, True) == ("float", 4)
    assert sp._passed_as("s6", [8], 8, True) == ("double", 8) and sp._passed_as("s6", [2], 8, True) == (None, 2)
    classes, plan = _classes(A=(None, ["0x1"])), {"A": range(0, 1)}
    site = _site(0, passes={"s5": 4, "s6": 4}, floats=["s5"], stale=7)
    args = {"slot_params": {"functions": {"0x1": _read(["rdx", "r8", "r9"])}}, "slot_returns": {"0x1": _ret("void", rdx="void*", r8="void*", r9="void*")},
            "slot_calls": {"classes": {"A": ["0x10"]}, "objects": {}, "sites": {"0x10": site}}}
    got = sp.signatures(classes, plan, {}, args)["A", 0]
    assert [t for t, _n in got["params"]] == ["void*", "void*", "void*", "float", "uint32"] and got["status"] == "proven"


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
    bytes than it has; with none, the width read, but in xmm, where only its type says how it is passed."""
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
    assert _params(stack, {"0x1": dict(_ret("void", s5=None), widths={"s5": 4})}, A=(None, ["0x1"])) == (
        [("rdx", None, 8), ("r8", None, 8), ("r9", None, 8), ("s5", None, 4)], [])


def _site(slot, **uses):
    return dict({"slot": slot, "tail": False}, **uses)


def test_which_slot_a_call_is_of():
    """A site belongs to the class on its object's line that declares the slot, where all the classes
    the object may be of agree (0x30's do not), or hold one function there (0x50's); each site counts once however
    many classes have it. A class whose line has no such slot says nothing (A at 0x20)."""
    classes = _classes(A=(None, ["0x1", "0x2"]), B=("A", ["0x1", "0x3", "0x4"]), C=(None, ["0x1", "0x5"]))
    plan = {"A": range(0, 2), "B": range(2, 3), "C": range(0, 2)}
    args = {"slot_calls": {"classes": {"A": ["0x10", "0x20", "0x30", "0x50"], "B": ["0x10", "0x20", "0x40"], "C": ["0x30", "0x50"]},
                           "objects": {},
                           "sites": {"0x10": _site(1, rax=COND), "0x20": _site(2, rax=DEREF), "0x30": _site(1, rax=COND),
                                     "0x40": _site(0, xmm0=[["converted", 4, ["f2d"]]]), "0x50": _site(0, rax=COND)}}}
    assert sp.declared(classes, plan, args) == {"0x10": {"A": ["A", "B"]}, "0x20": {"B": ["B"]},
                                                "0x30": {"A": ["A"], "C": ["C"]}, "0x40": {"A": ["B"]}, "0x50": {"A": ["A"], "C": ["C"]}}
    got = sp.callers(classes, plan, args)
    assert {k: sp.caller_uses(v) for k, v in got.items()} == \
        {("A", 1): {"rax": [COND]}, ("B", 2): {"rax": [DEREF]}, ("A", 0): {"xmm0": [[["converted", 4, ["f2d"]]]], "rax": [COND]}}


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
    called = dict(args, slot_calls={"classes": {"A": ["0x10"]}, "objects": {},
                                    "sites": {"0x10": {"slot": 2, "tail": False, "stale": 3}}})
    closed = sp.signatures(classes, plan, {}, called)[("A", 2)]
    assert (closed["status"], closed["params"], closed["params_proof"]) == \
        ("proven", [("uint64", "nArg1")], "a call leaves position 3 unset")
    assert sp.signatures(classes, plan, {}, {}) == sp.signatures(classes, plan, {}, None) == {}
    assert sp.signatures(classes, plan, {}, {"slot_returns": {}}) == {}


def _hands(at, *regs, **more):
    """A call at `at` in some function, which may hand these on."""
    return dict({"at": at, "definite": list(regs), "possible": list(regs), "kept": []}, **more)


def _settled(classes, plan, functions, on, objects=(), **sites):
    args = {"slot_params": {"functions": functions},
            "slot_calls": {"classes": on, "objects": dict(objects), "sites": {k.replace("at", "0x"): v for k, v in sites.items()}}}
    return sp.settled(classes, plan, args, sp.callers(classes, plan, args))


def test_a_known_list_closes_the_functions_that_call_it():
    """A's slot 0 hands rdx and r8 to slot 1 of a B, whose function may read anything: a call that passes it rdx
    and leaves the next position unset closes B's list, and so A's slot 0; its slot 1, which hands its registers
    to slot 0 of an A, is closed by that in turn."""
    classes = _classes(A=(None, ["0x1", "0x2"]), B=(None, ["0x3", "0x4"]))
    plan = {"A": range(0, 2), "B": range(0, 2)}
    fns = {"0x1": _read(others=[_hands("0x10", "rdx", "r8")]), "0x2": _read(others=[_hands("0x20", "rdx", "r8", "r9")]),
           "0x3": _read(), "0x4": _read([], ["rdx", "r8", "r9"])}
    on, sites = {"A": ["0x20"], "B": ["0x10", "0x30"]}, dict(at10=_site(1), at20=_site(0))
    got = _settled(classes, plan, fns, on, **sites, at30=_site(1))
    assert (got[("A", 0)]["possible"], got[("A", 1)]["possible"]) == ({"rdx", "r8"}, {"rdx", "r8"})
    got = _settled(classes, plan, fns, on, **sites, at30=_site(1, passes={"rdx": 8}, stale=3))
    for i in (0, 1):
        assert (got[("A", i)]["definite"], got[("A", i)]["possible"]) == ({"rdx": False}, {"rdx"}), i
    # A's slot 0 may read xmm1 itself: a call of it leaves position 3 unset, which closes its list once B's shows it takes rdx
    fns.update({"0x1": _read([], ["xmm1"], others=[_hands("0x10", "rdx")]), "0x2": _read(others=[_hands("0x20", "rdx", "xmm1")])})
    got = _settled(classes, plan, fns, on, at10=_site(1), at20=_site(0, stale=3), at30=_site(1, passes={"rdx": 8}, stale=3))
    assert (got[("A", 1)]["definite"], got[("A", 1)]["possible"]) == ({"rdx": False}, {"rdx"})


def test_a_known_list_holds_for_every_slot_of_the_function():
    """B2 holds B's function at the same index: one virtual function (shared), so what a call of B's shows closes
    a call of B2's. A call that may be of two classes is held to neither's list alone."""
    classes = _classes(A=(None, ["0x1"]), B=(None, ["0x3", "0x4"]), B2=(None, ["0x5", "0x4"]), C=(None, ["0x6", "0x7"]))
    plan = {"A": range(0, 1), "B": range(0, 2), "B2": range(0, 2), "C": range(0, 2)}
    fns = {"0x1": _read(others=[_hands("0x10", "rdx", "r8")]), "0x4": _read([], ["rdx", "r8"]), "0x7": _read([], ["r8"]),
           **{f: _read() for f in ("0x3", "0x5", "0x6")}}
    sites = dict(at10=_site(1), at30=_site(1, passes={"rdx": 8}, stale=3))
    got = _settled(classes, plan, fns, {"B2": ["0x10"], "B": ["0x30"]}, **sites)
    assert (got[("A", 0)]["definite"], got[("A", 0)]["possible"]) == ({"rdx": False}, {"rdx"})
    got = _settled(classes, plan, fns, {"B2": ["0x10"], "B": ["0x30"], "C": ["0x10"]}, **sites)
    assert got[("A", 0)]["possible"] == {"rdx", "r8"}


def test_the_calls_of_an_object_of_no_class():
    """An object pointers.json gives no class is still of one: what all the calls of one slot of it pass and leave
    unset holds at each. 0x10 hands r8 on where 0x20, the same slot of the same object, leaves it unset; 0x11 calls
    another slot. An object with a class at the call is held to that class's functions instead."""
    classes = _classes(A=(None, ["0x1", "0x2"]), B=(None, ["0x3", "0x4", "0x5"]))
    plan = {"A": range(0, 2), "B": range(0, 3)}
    fns = {"0x1": _read(others=[_hands("0x10", "rdx", "r8")]), "0x2": _read(others=[_hands("0x11", "rdx", "r8")]),
           "0x3": _read(), "0x4": _read(), "0x5": _read([], ["r8"])}
    sites = dict(at10=_site(2), at11=_site(1), at20=_site(2, passes={"rdx": 8}, stale=3))
    got = _settled(classes, plan, fns, {}, {"o": ["0x10", "0x11", "0x20"]}, **sites)
    assert (got[("A", 0)]["definite"], got[("A", 0)]["possible"]) == ({"rdx": False}, {"rdx"})
    assert got[("A", 1)]["possible"] == {"rdx", "r8"}
    got = _settled(classes, plan, fns, {"B": ["0x10"]}, {"o": ["0x10", "0x11", "0x20"]}, **sites)
    assert (got[("A", 0)]["definite"], got[("A", 0)]["possible"]) == ({}, {"r8"})


def test_what_calls_show_a_slot_takes():
    """What is written for a call alone is taken; nothing in the other register of that position, nor past the first
    one a call leaves unset, the stack included. So with what its implementations surely read."""
    assert sp.taken([]) == sp.Takes(frozenset(), sp.could_take({}, None) | {"s*"})
    assert sp.taken([_site(1, passes={"rdx": 8})]) == sp.Takes(frozenset({"rdx"}), frozenset({"rdx", "r8", "r9", "xmm2", "xmm3", "s*"}))
    assert sp.taken([_site(1, passes={"rdx": 8}), _site(1, stale=3)]) == sp.Takes(frozenset({"rdx"}), frozenset({"rdx"}))
    assert sp.taken([_site(1, stale=4)], ["xmm1"]) == sp.Takes(frozenset({"xmm1"}), frozenset({"xmm1", "r8", "xmm2"}))


def _build(build):
    """(classes on the C++ line, slot plan, named slots, arguments.json) of a build, from data/."""
    from sdkgen.__main__ import _catalogs, slot_plan
    cats = _catalogs()
    classes, _topo, _totals, _floors, plan, binds = slot_plan(cats, build)
    return classes, plan, derive.slot_names(classes, plan, binds)[0], cats[build]["arguments"]


def test_the_unnamed_slots_of_both_builds():
    """The 327 unnamed slots, measured 2026-12-23, on both builds alike: 116 proven whole, 114 with their
    parameters, 97 with neither. 60 of the 230 lists hold parameters. (With the calls on `this` alone,
    2026-12-21: 88, 99 and 159 of 346; 19 were declared by several children of one abstract class, now by it:
    NPC's and CPlayerObj's, CClientCinematicEffect's and EffectSeq's, AtmosphereController's three's.)"""
    from collections import Counter
    from sdkgen.__main__ import _catalogs, unnamed_differ
    assert unnamed_differ(_catalogs(), "gog-1.21", "steam-1.21") == {"compared": 327, "differ": []}
    got = sp.signatures(*_build("steam-1.21"))
    assert Counter(g["status"] for g in got.values()) == {"proven": 116, "result": 114, "partial": 97}
    assert Counter(g["ret"] for g in got.values()) == {None: 171, "void": 93, "void*": 28, "bool": 27, "float": 6, "uint32": 1, "uint8": 1}
    lists = [g["params"] for g in got.values() if g["status"] != "partial"]
    assert (sum(1 for p in lists if p), sum(len(p) for p in lists)) == (60, 105)

    def of(c, s):
        g = got[(c, s)]
        return g["status"], g["ret"], [t for t, _n in g["params"]]
    assert of("PhysicsTestRay", 0x25) == ("proven", "void", ["uint8"])          # stores dl at +0x1A9
    assert of("CCharacter", 0x71) == ("proven", "bool", ["uint32"])
    assert of("AINodeAbstract", 0x3E) == ("proven", "void*", ["void*"])
    assert of("AINodeAbstract", 0x3D) == ("result", None, ["void*", "void*", "bool"])
    assert of("BaseClass", 0x3) == ("proven", "void*", [])
    assert got[("BaseClass", 0x3)]["same_as"] == [("BaseLayerClass", 0x3), ("BrushBase", 0x3)]
    assert of("BaseClass", 0x4) == ("proven", "bool", ["void*"])                # closed by its calls on known objects
    assert of("AINodeAbstract", 0x38) == ("proven", "uint32", [])               # 7 callers' uses
    assert of("CCharacter", 0x37) == ("proven", "void", ["void*"] * 3 + ["uint8", "uint8", "uint32"])     # three on the stack, handed on
    assert of("CCharacter", 0x4B) == ("proven", "void", [])
    # two of its three children hold a stub that reads nothing there, the third's override reads rdx
    assert of("AtmosphereController", 0x29) == ("result", None, ["uint64"])
    assert [got[("CCharacter", s)]["params_proof"] for s in (0x37, 0x4B)] == ["no implementation may read another",
                                                                              "no implementation may read another before position 3, which a call leaves unset"]
    assert got[("CCharacter", 0x83)]["params_proof"] == "a call leaves position 3 unset"
    assert of("AINodeUsableAbstract", 0x52)[:2] == ("partial", "float")         # its result, not its parameters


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
    assert whole == 52
