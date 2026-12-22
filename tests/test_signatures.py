# SPDX-License-Identifier: MIT
"""Overrides, the destructor and the signatures of the named slots (roadmap 1.5): sdkgen/destructor.py,
sdkgen/signatures.py and the call-site liveness in sdkgen/argflow.py.

Without an exe: each rule on synthetic code or data, and the signatures both builds' committed
data prove. Against the Steam exe: slot 0 of every table, and what the naming calls pass besides
their arguments (measured 2026-12-15).
"""

import collections
import json
import os
import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen import signatures
from sdkgen.argflow import ArgFlow, Res
from sdkgen.argvalues import SELF, VT
from sdkgen.destructor import DestructorReader

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x140000000
MD = Cs(CS_ARCH_X86, CS_MODE_64)
MD.detail = True


def _code(at, parts):
    """Bytes for (hex) parts and ("call", target) / ("j", mnemonic byte, target) parts at `at`."""
    out = b""
    for p in parts:
        if isinstance(p, str):
            out += bytes.fromhex(p)
        elif p[0] == "call":
            out += b"\xe8" + (p[1] - (at + len(out) + 5)).to_bytes(4, "little", signed=True)
        else:                                           # a short jump: opcode, target
            out += bytes([p[1]]) + (p[2] - (at + len(out) + 2)).to_bytes(1, "little", signed=True)
    return out


class _PE:
    """Code at offsets, read as the exe's image is."""

    image_base = BASE

    def __init__(self, blobs):
        self.blobs = blobs

    def read(self, rva, n):
        for at, b in self.blobs.items():
            if at <= rva < at + len(b):
                return b[rva - at:rva - at + n] + b"\xcc" * n
        return b"\xcc" * n


def _deleting(size_hex="bae8000000", this="488bcf", flags="8bda", test="f6c301", jump=0x74):
    """mov [rsp+8], rbx; push rdi; sub rsp, 0x20; <flags>; mov rdi, rcx; call 0x2000; <test>;
    je/jne done; mov edx, size; mov rcx, rdi; call 0x3000; done: mov rax, rdi; ret"""
    parts = ["48895c2408", "57", "4883ec20", flags, "488bf9", ("call", 0x2000), test]
    head = len(_code(0x1000, parts)) + 2
    body = _code(0x1000 + head, [size_hex, this, ("call", 0x3000)])
    done = 0x1000 + head + len(body)
    if jump == 0x74:                                    # je done: the delete is the fall-through
        return _code(0x1000, parts + [("j", 0x74, done), size_hex, this, ("call", 0x3000), "488bc7", "c3"])
    # jne free: done first, the delete after it
    free = 0x1000 + head + 4
    return _code(0x1000, parts + [("j", 0x75, free), "488bc7", "c3", size_hex, this, ("call", 0x3000),
                                  ("j", 0xEB, free - 4)])


# -- the destructor ------------------------------------------------------------------------------
def test_slot_0_is_a_deleting_destructor():
    """MSVC's scalar deleting destructor: flags in edx, bit 0 tested, `operator delete(this, size)`
    when it is set; on either side of the test (je or jne)."""
    for jump in (0x74, 0x75):
        code = _deleting(jump=jump)
        assert [f"{i.mnemonic} {i.op_str}" for i in MD.disasm(code, BASE + 0x1000)][3:7] == \
            ["mov ebx, edx", "mov rdi, rcx", f"call {BASE + 0x2000:#x}", "test bl, 1"]
        dr = DestructorReader(_PE({0x1000: code}))
        assert dr.read(0x1000) == {"frees": 0xE8, "delete": 0x3000}
        assert dr.destructor_of(0x1000, 0xE8) is not None and dr.destructor_of(0x1000, 0xF0) is None


def test_what_is_no_deleting_destructor():
    for kw in ({"this": "488bcb"},                      # rcx is rbx, not this
               {"flags": "31db"},                       # xor ebx, ebx: the flags are gone
               {"test": "f6c302"},                      # bit 1, not bit 0
               {"size_hex": "b9e8000000"},              # the size in ecx, not edx
               {"flags": "9090", "test": "f6c201"}):    # test dl, 1 after a call that may change edx
        assert DestructorReader(_PE({0x1000: _deleting(**kw)})).read(0x1000) is None, kw


# -- overrides -----------------------------------------------------------------------------------
def _classes():
    def c(name, parent, children, slots, status="resolved"):
        return {"name": name, "parent": parent, "children": children, "size": 0x20, "abstract": status != "resolved",
                "vtable": {"status": status, "slots": slots}}
    return {"Root": c("Root", None, ["Mid", "Abs"], ["0x10", "0x11", "0x12"]),
            "Mid": c("Mid", "Root", [], ["0x20", "0x11", "0x22", "0x23"]),
            "Abs": c("Abs", "Root", ["Leaf"], [], "abstract"),
            "Leaf": c("Leaf", "Abs", [], ["0x30", "0x31", "0x12", "0x33", "0x34"])}


def test_the_implementations_of_a_slot():
    """The functions in the slot in the class's own table and in every table below it (inheritance:
    tests/test_inheritance.py)."""
    cl = _classes()
    assert signatures.implementations(cl, "Root", 1) == ["0x11", "0x31"]
    assert signatures.implementations(cl, "Mid", 3) == ["0x23"]
    # Leaf is built on Mid in C++ but is Abs's in the ClassDef table (hierarchy.view keeps both):
    # a declaration on Mid covers it, and a Lua call on an Abs object reaches it
    from sdkgen import hierarchy
    cl["Leaf"]["cpp_base"] = {"name": "Mid", "tables": []}
    tree = hierarchy.view(cl)
    assert signatures.implementations(tree, "Mid", 3) == ["0x23", "0x33"]
    assert signatures.implementations(tree, "Abs", 1) == ["0x31"]


def test_a_function_that_cannot_be_read():
    """The reads of a slot's functions (arguments.reads_of): a function param_reads cannot read keeps
    null, which a signature takes as maybe reading anything; it is not reading nothing."""
    from sdkgen.arguments import reads_of
    af = types.SimpleNamespace(param_reads=lambda f: None if f == 0x31 else frozenset({"rcx", "rdx", 5}))
    assert reads_of(af, list(_classes().values()), [1]) == {"0x11": [5, "rcx", "rdx"], "0x31": None}


def test_what_a_call_through_this_reaches():
    """Inside a function, `this` is an object whose table holds it, or one of a C++ class below
    such a class (an override calling it by name): a call through this's table reaches that slot of
    those tables (arguments.this_impls). A class below only on the ClassDef line, built on another
    C++ base, never runs it as its own."""
    from sdkgen.arguments import this_impls
    cl = _classes()
    impls = this_impls(list(cl.values()))
    assert impls(0x11, 2) == {0x12, 0x22}          # held by Root and Mid: Root, Mid and Leaf below
    assert impls(0x31, 4) == {0x34} and impls(0x10, 3) == {0x23, 0x33}   # Root has no slot 3
    assert impls(0x99, 1) is None and impls(0x31, 9) is None
    cl["Leaf"]["cpp_base"] = {"name": "Other", "tables": []}               # Leaf: Abs's in ClassDef only
    cl["Other"] = {"name": "Other", "parent": None, "children": [], "size": 0x20, "abstract": False,
                   "vtable": {"status": "resolved", "slots": ["0x40", "0x41", "0x42", "0x43"]}}
    impls = this_impls(list(cl.values()))
    assert impls(0x10, 3) == {0x23} and impls(0x40, 3) == {0x43, 0x33}
    assert impls(0x31, 1) == {0x31}                # Leaf's own function: Leaf's table


# -- signatures ----------------------------------------------------------------------------------
def test_parameter_names():
    assert signatures.words("ShowHUD") == ["Show", "HUD"]
    assert signatures.words("SetDepthOfFieldToDefaults") == ["Set", "Depth", "Of", "Field", "To", "Defaults"]
    assert signatures.param_names("SetVisible", ["bool"]) == ["bVisible"]
    assert signatures.param_names("HasTag", ["const char*"]) == ["pszTag"]
    assert signatures.param_names("SetMotionBlurToDefaults", ["float"]) == ["fArg1"]   # "To": the value
    assert signatures.param_names("TeleportToPoint", ["float", "float", "float"]) == ["fArg1", "fArg2", "fArg3"]
    assert signatures.param_names("DebugEnter", ["GameBase*"]) == ["pArg1"]            # no verb first
    assert [signatures.prefix(t) for t in ("bool", "float", "double", "int32", "void*", "uint8")] == \
        ["b", "f", "d", "n", "p", "n"]


def _row(params=(), live=(), ret=None, slot=1):
    flow = {"site": "0x10", "target": {"kind": "slot", "slot": slot}, "rcx": "self", "live": list(live),
            "params": [dict({"position": 2, "arg": 2, "via": "rdx", "c_type": "bool", "width": 1, "conv": [],
                             "through": [], "set": True, "read": True}, **p) for p in params]}
    rets = [{"call": {"kind": "slot", "slot": slot}, "c_type": ret}] if ret != "none" and ret is not None else []
    return {"flows": [flow], "returns": rets}


def _sig(row, reads=None, name="SetVisible", own=None):
    cl = _classes()
    reads = {"0x11": ["rcx", "rdx"], "0x31": ["rcx", "rdx"]} if reads is None else reads
    return signatures.signature(cl, "Root", 1, name, ["Root:" + name], {"Root:" + name: row}, reads, own)


def test_a_signature_from_its_binding():
    g = _sig(_row([{}]))
    assert (g["status"], g["ret"], g["params"], g["reasons"]) == \
        ("result", None, [("bool", "bVisible")], ["no binding uses the result"])
    g = _sig(_row([], ret="bool"), name="GetVisible")
    assert (g["status"], g["ret"], g["params"]) == ("proven", "bool", [])
    assert _sig(_row([], ret="none")).get("status") == "result"


def test_what_the_call_also_passes():
    """r8 written by the call site and read by an implementation: a parameter whose type is not
    proven; read by none: not a parameter; read maybe by one that cannot be read: unproven."""
    const = {"via": "r8", "position": 3, "width": 1, "value": {"from": "constant", "value": 1}}
    g = _sig(_row([{}], live=[const]), reads={"0x11": ["rcx", "rdx", "r8"], "0x31": ["rcx", "rdx"]})
    assert g["status"] == "unproven" and g["params"] == [("bool", "bArg1"), ("uint8", "nArg2")]
    assert "the constant 1 in r8" in g["reasons"][0]
    assert _sig(_row([{}], live=[const]))["status"] == "result"                 # no implementation reads r8
    g = _sig(_row([{}], live=[const]), reads={"0x11": None, "0x31": ["rcx", "rdx"]})
    assert g["status"] == "unproven" and "cannot be read" in g["reasons"][0]
    stack = {"via": "[rsp+0x28]", "position": 6, "width": 4, "value": {"from": "unknown"}}
    assert _sig(_row([{}], live=[stack]), reads={"0x11": ["rcx", "rdx", 6], "0x31": []})["status"] == "unproven"
    assert _sig(_row([{}], live=[stack]), reads={"0x11": ["rcx", "rdx", "r9"], "0x31": []})["status"] == "result"


def test_what_proves_no_parameter():
    for p, why in (({"c_type": None}, "no C type"), ({"conv": ["f2i"]}, "converted"),
                   ({"width": 8}, "8 bytes wide"), ({"by_reference": True}, "frame area"),
                   ({"position": 3}, "leave a position out")):
        g = _sig(_row([p]))
        assert g["status"] == "unproven" and any(why in r for r in g["reasons"]), (p, g["reasons"])
    two = {"flows": _row()["flows"] * 2, "returns": []}
    assert "2 sites" in _sig(two)["reasons"][0]
    rows = {"Root:A": _row([{}]), "Root:B": _row([{"c_type": "int32", "width": 4}])}   # two names' evidence
    g = signatures.signature(_classes(), "Root", 1, "A", ["Root:A", "Root:B"], rows, {"0x11": [], "0x31": []})
    assert g["status"] == "unproven" and "the bindings pass different parameters" in g["reasons"]


def _own(kind="void", values=(), complete=True, params=None):
    """One function's slot_returns entry (arguments.json): what it returns and how it uses its
    parameter registers."""
    return {"kind": kind, "values": [list(v) for v in values], "complete": complete, "why": "",
            "params": params or {}}


def test_what_the_implementations_return():
    """No binding uses the result and every implementation returns nothing: void, proven (roadmap
    1.5's limit); one returning nothing and none a value decides it too, the others not read or
    unknown (a value is written on every path that returns, and overrides share the type). One
    returning nothing beside one returning a value decides nothing. A bool its uses prove is also
    proven by every implementation returning 0 or 1 in al on every path (1.4's limit): a uint8 used
    only as a truth value reads the same."""
    void = _own()
    truth = _own("value", [("rax", "truth", 1), ("rax", "const:0", 4)])
    g = _sig(_row([{}]), own={"0x11": void, "0x31": void})
    assert (g["status"], g["ret"], g["ret_proof"], g["reasons"]) == \
        ("proven", "void", "every implementation (2) returns nothing", [])
    g = _sig(_row([{}]), own={"0x11": void, "0x31": truth})
    assert (g["status"], g["ret"], g["ret_proof"]) == ("result", None, None)
    assert g["reasons"] == ["no binding uses the result", "1 of 2 implementations return nothing"]
    one = "1 of its 2 implementations return nothing and none a value, which its overrides would share"
    g = _sig(_row([{}]), own={"0x11": void})                            # one not read: the void one decides
    assert (g["status"], g["ret"], g["ret_proof"], g["reasons"]) == ("proven", "void", one, [])
    g = _sig(_row([{}]), own={"0x11": void, "0x31": _own("unknown", [("rax", "load", 8)], complete=False)})
    assert (g["status"], g["ret"], g["ret_proof"]) == ("proven", "void", one)
    used = _row([{}]) | {"returns": [{"call": {"kind": "slot", "slot": 1}, "c_type": None}]}
    assert _sig(used, own={"0x11": void, "0x31": void})["ret"] is None   # a binding uses it: its uses decide
    g = _sig(_row([], ret="bool"), name="GetVisible", own={"0x11": truth, "0x31": truth})
    assert (g["status"], g["ret"], g["ret_proof"]) == \
        ("proven", "bool", "its uses, and every implementation (2) returns 0 or 1")
    for other in (_own("value", [("rax", "load", 1)]), _own("unknown", [("rax", "truth", 1)], complete=False),
                  _own("value", [("rax", "const:2", 4)]), void):
        g = _sig(_row([], ret="bool"), name="GetVisible", own={"0x11": truth, "0x31": other})
        assert (g["ret"], g["ret_proof"]) == ("bool", "its uses"), other
    assert _sig(_row([], ret="bool"), name="GetVisible")["ret_proof"] == "its uses"


def test_a_parameter_its_readers_type():
    """A register the call site leaves written, which implementations read: a parameter of the C
    type every implementation that reads it uses it as (its own uses: test r8b, r8b is a bool), when
    the call passes it at a width the type takes, and a constant a bool can hold (roadmap 1.5's
    limit, NPC's SetSpawnArea)."""
    const = {"via": "r8", "position": 3, "width": 1, "value": {"from": "constant", "value": 1}}
    reads = {"0x11": ["rcx", "rdx", "r8"], "0x31": ["rcx", "rdx"]}
    tested, other = _own("unknown", complete=False, params={"r8": "bool"}), _own()
    g = _sig(_row([{}], live=[const]), reads=reads, own={"0x11": tested, "0x31": other})
    assert (g["status"], g["params"]) == ("proven", [("bool", "bArg1"), ("bool", "bArg2")])   # 0x31 returns nothing
    assert g["proofs"] == ["parameter 2 (r8, the constant 1 at Root:SetVisible): every implementation that "
                           "reads it (1) uses it as bool"]
    for live, own in (
            (dict(const, value={"from": "constant", "value": 2}), {"0x11": tested, "0x31": other}),  # no bool
            (dict(const, width=8), {"0x11": tested, "0x31": other}),            # not a width a bool is passed at
            (const, {"0x11": _own(params={"r8": None}), "0x31": other}),         # its uses prove nothing
            (const, {"0x31": other})):                                         # the reader's side not read
        g = _sig(_row([{}], live=[live]), reads=reads, own=own)
        assert g["status"] == "unproven" and g["proofs"] == [], (live, own)
    both = {"0x11": ["rcx", "rdx", "r8"], "0x31": ["rcx", "rdx", "r8"]}
    for live in (const, dict(const, width=4)):                         # 4 bytes: a bool and an int32 both fit
        g = _sig(_row([{}], live=[live]), reads=both, own={"0x11": tested, "0x31": _own(params={"r8": "int32"})})
        assert g["status"] == "unproven" and g["proofs"] == []          # two readers, two types
    assert _sig(_row([{}], live=[const]), reads=both, own={"0x11": tested, "0x31": tested})["status"] == "result"
    assert _sig(_row([{}], live=[const]), reads=both, own={"0x31": tested})["status"] == "unproven"   # one unread
    g = _sig(_row([{}], live=[const]), reads={"0x11": None, "0x31": ["rcx", "rdx"]}, own={"0x11": tested})
    assert g["status"] == "unproven" and "cannot be read" in g["reasons"][0]   # its reads not known


def test_a_used_result_without_a_type():
    g = _sig(_row([], ret="none") | {"returns": [{"call": {"kind": "slot", "slot": 1}, "c_type": None}]})
    assert (g["status"], g["reasons"]) == ("result", ["the result is used, but no use proves its type"])


def test_a_walk_joins_what_each_path_writes():
    """test r9d, r9d; jne W; L: mov rax, [rcx]; call [rax + 8]; ret; W: mov r8d, 5; jmp L. The path
    that falls through reaches the call first without r8 written; the one through W writes it and
    is walked too, so the call's flows hold r8."""
    at = 0x1000
    code = _code(at, ["4585c9", ("j", 0x75, 0x100C), "488b01", "ff5008", "c3", "41b805000000", ("j", 0xEB, 0x1005)])
    ins = list(MD.disasm(code, BASE + at))
    assert [f"{i.mnemonic} {i.op_str}".strip() for i in ins] == [
        "test r9d, r9d", f"jne {BASE + 0x100C:#x}", "mov rax, qword ptr [rcx]", "call qword ptr [rax + 8]",
        "ret", "mov r8d, 5", f"jmp {BASE + 0x1005:#x}"]

    def block(start):
        out = []
        for i in ins:
            if i.address - BASE >= start:
                out.append(i)
                if i.mnemonic in ("ret", "call") or i.mnemonic.startswith("j"):
                    if i.mnemonic != "call":
                        break
        return out
    a = ArgFlow.__new__(ArgFlow)
    a.base, a.pushes, a.H, a._clobbers = BASE, [], {}, {}
    a.r = types.SimpleNamespace(_block=block)
    a.fg = types.SimpleNamespace(targets=lambda fn: {0x1005, 0x100C}, primary=lambda fn: fn,
                                 local=lambda t, p: True, in_loop=lambda x: False,
                                 closes_loop=lambda site, t: False)   # W's jmp back reaches a ret
    a.se = types.SimpleNamespace(raises=lambda t: False)
    a.classes = {}
    a.import_call = lambda site: False
    res = Res()
    a.walk(types.SimpleNamespace(handler=at, site=0, self_class=None), at, {"rcx": SELF, "_stk": ()}, None, 0, res)
    lives = [f["live"] for f in res.flows if f["target"] == ("slot", 1)]
    assert sorted(x["via"] for live in lives for x in live) == ["r8"]
    assert [x["value"] for live in lives for x in live] == [("imm", 5)]


def test_live_stack_slots():
    """A frame slot written since the last call is a stack parameter's place: [rsp + 0x28] is 6."""
    insn = next(MD.disasm(bytes.fromhex("ff5008"), BASE))
    st = {"rax": VT, "_rsp": -0x48, ("live", ("stk", -0x20)): 4, ("stk", -0x20): ("imm", 3), ("live", "r9"): 4}
    a = ArgFlow.__new__(ArgFlow)
    assert a.live_at(insn, st, {}) == [{"via": "r9", "position": 4, "width": 4, "value": None},
                                       {"via": "[rsp+0x28]", "position": 6, "width": 4, "value": ("imm", 3)}]
    assert a.live_at(insn, st, {6: {"reg": None}, "r9": {"reg": "r9"}}) == []   # the arguments themselves
    through = next(MD.disasm(bytes.fromhex("41ff9000010000"), BASE))           # call qword ptr [r8 + 0x100]
    assert a.live_at(through, {("live", "r8"): 8, "r8": VT}, {}) == []          # the table it calls through
    write = next(MD.disasm(bytes.fromhex("c744242803000000"), BASE))           # mov dword ptr [rsp+0x28], 3
    st2 = {"_rsp": -0x48}
    a.mark_written(write, st2)
    assert st2 == {"_rsp": -0x48, ("live", ("stk", -0x20)): 4}


def test_a_call_ends_what_was_written_for_another():
    """mov dword ptr [rsp + 0x28], 3; call 0x2000; mov rax, [rcx]; call [rax + 8]: the first call
    owns that stack slot, so the second is passed nothing there."""
    at = 0x1000
    code = _code(at, ["c744242803000000", ("call", 0x2000), "488b01", "ff5008", "c3"])
    ins = list(MD.disasm(code, BASE + at))
    a = ArgFlow.__new__(ArgFlow)
    a.base, a.pushes, a.H, a._clobbers, a._wrapped = BASE, [], {}, {}, {}
    a.r = types.SimpleNamespace(_block=lambda start: [i for i in ins if i.address - BASE >= start])
    a.fg = types.SimpleNamespace(targets=lambda fn: set(), primary=lambda fn: fn, local=lambda t, p: False,
                                 in_loop=lambda x: False)
    a.se = types.SimpleNamespace(raises=lambda t: False, thunk=lambda t: None)
    a.classes = {}
    a.import_call = lambda site: False
    a.param_reads = lambda f, depth=2: frozenset()
    a.clobbers = lambda t, depth=3: frozenset()        # rcx (self) is kept across the call
    a.keeps_xmm0 = lambda t: True
    res = Res()
    a.walk(types.SimpleNamespace(handler=at, site=0, self_class=None), at, {"rcx": SELF, "_stk": ()}, None, 0, res)
    assert [f["live"] for f in res.flows if f["target"] == ("slot", 1)] == [[]]


def test_a_handler_starts_with_every_parameter_register_written():
    from sdkgen.argflow import entry_state
    from sdkgen.bindings import L_STATE
    st = entry_state(2)
    assert (st["rcx"], st["_stk"]) == (L_STATE, (1, 2))
    assert sorted(k[1] for k in st if isinstance(k, tuple) and k[0] == "live") == \
        ["r8", "r9", "rdx", "xmm1", "xmm2", "xmm3"]


def test_the_builds_compare_what_a_call_also_passes():
    from sdkgen.arguments import neutral
    def row(value):
        return {"lua_args": 1, "self_arg": 1, "args": {}, "premise": [], "lost": [], "results": [], "returns": [],
                "fields": [], "flows": [{"site": "0x10", "target": {"kind": "slot", "slot": 1}, "rcx": "self",
                                         "params": [], "live": [{"via": "r8", "position": 3, "width": 1,
                                                                 "value": {"from": "constant", "value": value}}]}]}
    assert neutral(row(1)) == neutral(row(1)) and neutral(row(1)) != neutral(row(0))


# -- the signatures both builds' committed data prove ---------------------------------------------
def _data_signatures(build):
    from sdkgen import derive
    from sdkgen.__main__ import _catalogs, slot_plan
    cats = _catalogs()
    classes, _, _, _, plan, binds = slot_plan(cats, build)
    named, _ = derive.slot_names(classes, plan, binds)
    return signatures.signatures(classes, named, cats[build]["arguments"])


def test_the_named_slots_signatures():
    sigs = _data_signatures("steam-1.21")
    by = {(c, g["name"]): g for (c, _s), g in sigs.items()}
    assert collections.Counter(g["status"] for g in sigs.values()) == {"proven": 51, "result": 13}
    # BaseLayerClass's and BrushBase's 0x18 to 0x1B hold BaseClass's functions: its signatures
    g = by[("BaseLayerClass", "Remove")]
    assert (g["status"], g["ret"], g["proofs"][-1]) == ("proven", "void", "the same function as BaseClass's slot "
                                                       "0x1A, whose signature this is")
    assert [by[("BrushBase", n)]["status"] for n in ("SetVisible", "GetVisible", "Remove", "RemoveFromWorld")] == \
        ["proven", "proven", "proven", "result"]
    show = {k: (g["status"], g["ret"], g["params"]) for k, g in by.items()}
    assert show[("BaseClass", "SetVisible")] == ("proven", "void", [("bool", "bVisible")])
    assert show[("BaseClass", "GetVisible")] == ("proven", "bool", [])
    assert show[("CCharacter", "HasTag")] == ("proven", "bool", [("const char*", "pszTag")])
    assert show[("WorldModel", "AttachObject")] == ("proven", "bool", [("GameBase*", "pObject")])
    assert show[("TriggerSpatialBase", "GetTriggeringObject")] == ("proven", "BaseClass*", [])   # r8 = 0: read by none
    assert show[("CCharacter", "SetMotionBlur")][2] == [("float", "fArg1"), ("bool", "bArg2"), ("int32", "nArg3"),
                                                       ("float", "fArg4"), ("float", "fArg5"), ("float", "fArg6")]
    # roadmap 1.5's limits, closed by the implementations' own code: the spawn areas' r8 is a bool
    # (NPC's implementation tests r8b); three slots return nothing; seven bools return only 0 or 1
    g = by[("CCharacter", "SetSpawnArea")]
    assert (g["status"], g["params"]) == ("proven", [("void*", "pArg1"), ("bool", "bArg2")])
    assert g["proofs"] == ["parameter 2 (r8, the constant 1 at CCharacter:SetSpawnArea): every implementation "
                           "that reads it (1) uses it as bool"]
    assert (g["ret"], g["reasons"]) == ("void", [])
    void = sorted(k[1] for k, g in by.items() if g["ret_proof"] and "returns nothing" in g["ret_proof"])
    assert void == ["DebugEnter", "DebugExit", "SetDepthOfFieldToDefaults"]
    # one implementation returning nothing, none a value (measured 2026-12-20, alike on GOG): 29
    one = sorted(k[1] for k, g in by.items() if g["ret_proof"] and "none a value" in g["ret_proof"]
                 and k[0] not in ("BaseLayerClass", "BrushBase"))      # BaseClass's functions: theirs
    assert len(one) == 29 and {"SetVisible", "Remove", "SetHidden", "ShowHUD", "SetMotionBlur"} <= set(one)
    assert show[("TriggerSpatialBase", "DebugEnter")] == ("proven", "void", [("GameBase*", "pArg1")])
    bools = {k: g["ret_proof"] for k, g in by.items() if g["ret"] == "bool"}
    assert sum(1 for p in bools.values() if p.endswith("returns 0 or 1")) == 9    # 7, and two roots' GetVisible
    assert sorted(k[1] for k, p in bools.items() if p == "its uses") == ["AttachObject", "HasTag"]
    with open(os.path.join(ROOT, "data", "steam-1.21", "derived.md"), encoding="utf-8") as f:
        rows = f.read().splitlines()
    assert "| BaseClass | 0x19 | `bool GetVisible()` | proven | result: its uses, and every implementation (4) " \
           "returns 0 or 1 | - |" in rows
    assert "| TriggerSpatialBase | 0x27 | `void DebugEnter(GameBase* pArg1)` | proven | result: every " \
           "implementation (1) returns nothing | - |" in rows


def test_both_builds_prove_the_same_signatures():
    def neutral(sigs):
        return {k: (g["name"], g["ret"], g["params"], g["status"]) for k, g in sigs.items()}
    assert neutral(_data_signatures("steam-1.21")) == neutral(_data_signatures("gog-1.21"))


def test_the_data_records_destructors_and_overrides():
    for build in ("steam-1.21", "gog-1.21"):
        with open(os.path.join(ROOT, "data", build, "classes.json"), encoding="utf-8") as f:
            classes = {c["name"]: c for c in json.load(f)["classes"]}
        tables = [c for c in classes.values() if c["vtable"]["status"] == "resolved"]
        assert sum(1 for c in tables if c["vtable"]["destructor"]) == len(tables) == 433
        from sdkgen import hierarchy, inheritance
        ovr = inheritance.direct(hierarchy.view(classes))   # the recovered tables included, on the C++ line
        assert (len(ovr), sum(len(v) for v in ovr.values())) == (433, 1568)
        assert ovr["GameBase"] == [0, 2, 3, 4, 0xD, 0xE, 0xF, 0x10, 0x13, 0x18, 0x19]   # Nightswitch's list


# -- against the Steam exe -----------------------------------------------------------------------
def test_slot_0_of_every_table(steam_table, steam_vtables):
    dr = DestructorReader(steam_table.pe)
    got = collections.Counter()
    for rec in steam_table.topo():
        v = steam_vtables[rec.name]
        if v.status == "resolved":
            d = dr.destructor_of(v.slots[0], rec.size)
            got[d["delete"] if d else None] += 1
            assert dr.destructor_of(v.slots[1], rec.size) is None          # no other slot passes
    assert got == {0x8C4370: 433}                       # one operator delete, every table


def test_what_the_naming_calls_also_pass(steam_flow):
    def live(name):
        return [f["live"] for f in steam_flow.flow(name)["flows"] if "live" in f]
    assert live("GameBase:SetVisible") == [[]]          # rdx (the argument) and nothing else written
    assert live("CCharacter:SetSpawnArea") == [[{"via": "r8", "position": 3, "width": 1,
                                                 "value": {"from": "constant", "value": 1}}]]
    assert live("TriggerSpatialBase:GetTriggeringObject") == [[{"via": "r8", "position": 3, "width": 4,
                                                               "value": {"from": "constant", "value": 0}}]]


def test_what_the_slot_functions_return(steam_flow):
    """Each slot function's own code (implreturns.py, callsites.py): SetDepthOfFieldToDefaults',
    DebugEnter's and DebugExit's only implementations write neither rax nor xmm0; GetVisible's
    four return 0 or 1 (sete al over xor eax, eax, or the constant 0 in al); NPC's SetSpawnArea
    tests r8b, which its callers pass as the constant 1 (roadmap 1.5's limits)."""
    from sdkgen.arguments import this_impls
    from sdkgen.callsites import CallSites
    from sdkgen.implreturns import Returns
    with open(os.path.join(ROOT, "data", "steam-1.21", "classes.json"), encoding="utf-8") as f:
        classes = json.load(f)["classes"]
    r = Returns(steam_flow.reader, steam_flow.af.fg, this_impls(classes))
    assert [r.of(f)["kind"] for f in (0x7F5290, 0x7F5D50, 0x7F5D60)] == ["void"] * 3
    assert [(r.of(f)["values"], r.of(f)["complete"]) for f in (0x1154B8C, 0x1A5AE8, 0x4DF13C, 0x7F21C0)] == \
        [([("rax", "truth", 4)], True)] * 3 + [([("rax", "const:0", 1)], True)]
    uses = CallSites(steam_flow.reader, steam_flow.af.fg).param_uses(0x35DC78, "r8")
    assert {(u, w) for u, w, _c, _p in uses} == {("condition", 1), ("passed", 8)}   # and still in r8 at a call


def test_the_slot_returns_of_the_steam_exe(steam_flow):
    """arguments.json's slot_returns is what the Steam exe gives: each slot function's own returns
    and the C types its own uses prove of its parameter registers. 0x1AC9B14's return is decided
    through this's table: it jumps to slot 0x2F of this, whose functions return only 0 or 1."""
    from sdkgen.arguments import slot_returns
    with open(os.path.join(ROOT, "data", "steam-1.21", "classes.json"), encoding="utf-8") as f:
        classes = json.load(f)["classes"]
    with open(os.path.join(ROOT, "data", "steam-1.21", "arguments.json"), encoding="utf-8") as f:
        data = json.load(f)["slot_returns"]
    got = slot_returns(steam_flow.af, steam_flow.raw, classes, steam_flow.side)
    assert got == data
    # every table function since item 3.11's step 4 (the 450 of slots a binding calls before it)
    assert collections.Counter(v["kind"] for v in got.values()) == {"unknown": 1580, "value": 289, "void": 132}
    assert (got["0x1ac9b14"]["values"], got["0x1ac9b14"]["complete"]) == \
        ([["rax", "const:0", 4], ["rax", "const:1", 4]], True)
    assert got["0x35dc78"]["params"] == {"rdx": None, "r8": "bool"} and got["0x35dc78"]["widths"] == {"rdx": 8}


def test_what_each_slot_function_reads(steam_flow):
    from conftest import argflow_classes
    from sdkgen.arguments import slot_reads
    from sdkgen.vtables import read_vtables
    classes = argflow_classes(steam_flow.reader.table, read_vtables(steam_flow.reader.table))
    got = slot_reads(steam_flow.af, steam_flow.raw, classes)
    fn = got["functions"]
    assert (len(got["slots"]), len(fn), sum(1 for v in fn.values() if v is None)) == (42, 450, 0)
    # the three SetVisible implementations the walk once gave up on (3,000 instructions, one walk
    # per set of written registers), read whole: they hand most registers to calls through pointers
    assert fn["0x10af28"] == ["r9", "rcx", "rdx", "xmm0", "xmm1", "xmm2", "xmm3"]          # NPC's
    assert fn["0x19bffac"] == ["r8", "r9", "rcx", "rdx", "xmm0", "xmm1", "xmm2", "xmm3"]   # CPlayerObj's
    assert fn["0x629200"] == ["r8", "r9", "rcx", "rdx", "xmm1", "xmm2", "xmm3"]           # the CWorldUI classes'
    npc = {c["name"]: c for c in classes}["NPC"]["vtable"]["slots"]
    assert fn[npc[0x6A]] == ["r8", "rcx", "rdx"]        # NPC's SetSpawnArea tests r8b


def test_the_roots_holding_base_class_functions_say_so():
    """BaseLayerClass's header declares BaseClass's functions at 0x18 to 0x1B by their names, saying
    whose function each is (derive.slot_names' same_as), with BaseClass's signatures."""
    with open(os.path.join(ROOT, "include", "sow", "classes", "BaseLayerClass.hpp"), encoding="utf-8") as f:
        text = f.read()
    assert "    virtual void SetVisible(bool bVisible);  // slot 0x18, BaseClass's function, Lua GameBase:SetVisible" in text
    assert "    virtual void Remove();  // slot 0x1A, BaseClass's function, Lua CCharacter:Remove, GameStartPoint:Remove" \
        in text
