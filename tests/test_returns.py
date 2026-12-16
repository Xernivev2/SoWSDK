# SPDX-License-Identifier: MIT
"""Return flow (roadmap 1.4): what every handler's Lua results are, and what each call's result
becomes (sdkgen/argflow.py, sdkgen/returns.py).

Without an exe: each rule a call's result follows, run on instructions capstone decodes, the C
type rules, the merge of a call site's paths, and the results control. Against the Steam exe: one
handler per rule, values measured 2026-12-15; the build comparison (tests/test_argflow.py) holds
GOG's results, returns and fields to Steam's.
"""

import collections
import types

import pytest
from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen import returns
from sdkgen.argflow import ArgFlow, Res
from sdkgen.argvalues import SELF, VOLATILE, converted, narrow, reg_size
from sdkgen.bindings import L_STATE, BindingReader
from sdkgen.derive import thin_virtuals

BASE = 0x140000000
H = bytes.fromhex
MD = Cs(CS_ARCH_X86, CS_MODE_64)
MD.detail = True
RET = ("ret", ("call", "0x10"), "rax", (), 8)          # what a call at 0x10 returned in rax


def insn(hexbytes, text):
    """One instruction, checked against the text capstone gives it."""
    i = next(MD.disasm(H(hexbytes), BASE + 0x1000))
    assert f"{i.mnemonic} {i.op_str}".strip() == text
    return i


def af():
    a = ArgFlow.__new__(ArgFlow)                       # the value rules read no image
    a.base, a.pushes = BASE, []
    return a


def run(a, st, *code):
    res = Res()
    for hexbytes, text in code:
        i = insn(hexbytes, text)
        a.step(i, i.mnemonic, i.operands, st, res)
    return res


# -- without an exe: what a call's result goes through -------------------------------------------
def test_widths_and_conversions():
    assert [reg_size(n) for n in ("al", "ax", "eax", "rax", "r9b", "r9d", "sil", "xmm0")] == [1, 2, 4, 8, 1, 4, 1, 16]
    assert narrow(RET, 1) == ("ret", ("call", "0x10"), "rax", (), 1) and narrow(RET, 0) == RET
    assert converted(RET, "setne") == ("ret", ("call", "0x10"), "rax", ("setne",), 8)
    # after a setcc or a conversion the register holds a new value: the result's width stays
    assert narrow(converted(RET, "setne"), 1) == converted(RET, "setne")
    assert narrow(converted(RET, "f2i"), 4) == converted(RET, "f2i")


def test_a_result_through_registers_and_the_frame():
    a = af()
    st = {"rax": RET, "_rsp": 0}
    run(a, st, ("8844 2420", "mov byte ptr [rsp + 0x20], al"), ("488b4c2420", "mov rcx, qword ptr [rsp + 0x20]"),
        ("88c2", "mov dl, al"))
    assert st["rcx"] == narrow(RET, 1)                 # stored one byte wide, then read back
    assert st["rdx"] == narrow(RET, 1)                 # mov dl, al reads one byte of it
    st = {"rax": RET, "_rsp": 0}
    run(a, st, ("48894424 20", "mov qword ptr [rsp + 0x20], rax"), ("0fb74c2420", "movzx ecx, word ptr [rsp + 0x20]"),
        ("480fbec0", "movsx rax, al"))
    assert st["rcx"] == converted(narrow(RET, 2), "zext")   # a word of it read back, widened unsigned
    assert st["rax"] == converted(narrow(RET, 1), "sext")   # a byte of it, widened signed


def test_a_result_converted_tested_and_masked():
    a = af()
    st = {"rax": ("ret", ("call", "0x10"), "rax", (), 4), "xmm1": ("imm", 0)}
    run(a, st, ("660f6ec0", "movd xmm0, eax"), ("0f5bc0", "cvtdq2ps xmm0, xmm0"))
    assert st["xmm0"] == ("ret", ("call", "0x10"), "rax", ("i2f",), 4)          # a signed int as a float
    st = {"rax": RET}
    run(a, st, ("f30f2ac0", "cvtsi2ss xmm0, eax"))
    assert st["xmm0"] == ("ret", ("call", "0x10"), "rax", ("i2f",), 4)          # it reads eax: four bytes
    # what a call computed from an argument is its result: as wide as the conversion reads it
    derived, plain = ("arg", 2, None, (), 16, (("call", "0x10"),)), ("arg", 2, None, (), 16, ())
    for v, width in ((derived, 4), (plain, 16)):
        st = {"xmm0": v}
        run(a, st, ("0f5bc0", "cvtdq2ps xmm0, xmm0"))
        assert st["xmm0"] == v[:3] + (("i2f",), width) + v[5:]
    st = {"rax": RET, "rcx": ("imm", 0)}
    run(a, st, ("84c0", "test al, al"), ("0f95c1", "setne cl"))
    assert st["rcx"] == ("ret", ("call", "0x10"), "rax", ("setne",), 1)          # a bool of it
    st = {"rax": RET}
    run(a, st, ("83e001", "and eax, 1"))
    assert st["rax"] == ("ret", ("call", "0x10"), "rax", ("and 0x1",), 4)
    st = {"rax": ("imm", 1), "r9": RET}
    run(a, st, ("f6d8", "neg al"), ("4d19c0", "sbb r8, r8"), ("4d21c8", "and r8, r9"))
    assert st["r8"] == converted(RET, "or null")                                 # the object, or null


def test_constants_and_computed_values():
    a = af()
    st = {"xmm0": RET, "rax": ("imm", 0)}
    run(a, st, ("0f57c0", "xorps xmm0, xmm0"), ("660f6ec8", "movd xmm1, eax"), ("0f5bc9", "cvtdq2ps xmm1, xmm1"))
    assert st["xmm0"] == ("imm", 0) and st["xmm1"] == ("imm", 0)                 # 0 converted is 0.0
    st = {"rax": RET, "rcx": ("arg", 2, None, (), 8, ())}
    run(a, st, ("0fafc1", "imul eax, ecx"), ("660f6ec0", "movd xmm0, eax"), ("0f5bc0", "cvtdq2ps xmm0, xmm0"))
    assert st["rax"] == st["xmm0"] == ("computed", frozenset({("call", "0x10"), ("arg", 2)}))   # converted: the same
    # a test of a constant decides setcc, where the rest of the register is clear
    st = {"rax": ("imm", 0), "rbx": ("imm", 0), "rdx": RET}
    run(a, st, ("84c0", "test al, al"), ("0f95c3", "setne bl"), ("0f94c2", "sete dl"))
    assert st["rbx"] == ("imm", 0) and "rdx" not in st          # rdx's upper bytes are not known


def test_a_member_read_is_a_value():
    a = af()
    st = {"rcx": SELF, "rdx": ("f", 0x26A8)}
    run(a, st, ("f30f108194050000", "movss xmm0, dword ptr [rcx + 0x594]"),
        ("0fb68a2c040000", "movzx ecx, byte ptr [rdx + 0x42c]"))
    assert st["xmm0"] == ("ret", ("field", "self", 0x594), "xmm", (), 4)        # read into xmm: a float
    assert st["rcx"] == ("ret", ("path", "self", 0x26A8, 0x42C), "mem", ("zext",), 1)   # the byte, widened unsigned
    # a member compared with zero where it lies, then setcc: a bool of the member
    st = {"rcx": SELF, "rdx": ("imm", 0)}
    run(a, st, ("385148", "cmp byte ptr [rcx + 0x48], dl"), ("0f95c0", "setne al"))
    assert st["rax"] == ("ret", ("field", "self", 0x48), "mem", ("setne",), 1)


def test_a_use_after_setcc_keeps_the_results_width():
    """`test rax, rax; setne cl; or byte ptr [rdx], cl`: the use reads one byte of the bool, not of
    the pointer the call returned, so the width it records is the pointer's."""
    st = {"rax": RET, "rdx": ("imm", 0)}
    res = run(af(), st, ("4885c0", "test rax, rax"), ("0f95c1", "setne cl"), ("080a", "or byte ptr [rdx], cl"))
    assert res.ret_uses[(("call", "0x10"), "rax")] == {("condition", 8, ()), ("stored", 8, ("setne",))}


def test_an_inlined_push_is_recorded():
    """mov dword [top], 3; movss [top + 8], xmm0; add [L + 0x48], 0x10: a number, xmm0's value."""
    a = af()
    st = {"rcx": ("topv", 0), "xmm0": RET, "rbx": L_STATE, "rdi": ("imm", 1), "_stk": ()}
    for hexbytes, text in (("c70103000000", "mov dword ptr [rcx], 3"),
                           ("f30f114108", "movss dword ptr [rcx + 8], xmm0")):
        i = insn(hexbytes, text)
        a.slot_store(i, i.mnemonic, i.operands, st)
    top = insn("4883434810", "add qword ptr [rbx + 0x48], 0x10")
    a.top_move(top, top.mnemonic, top.operands, st, st["_stk"], 0x1000, Res())
    assert st["_stk"] == (("t", 0),) and a.pushes == [{"by": "inline", "tag": 3, "value": narrow(RET, 4), "width": 4}]
    st = {"rdx": ("topv", 0), "rdi": ("imm", 1)}
    for hexbytes, text in (("893a", "mov dword ptr [rdx], edi"), ("832200", "and dword ptr [rdx], 0")):
        i = insn(hexbytes, text)
        a.slot_store(i, i.mnemonic, i.operands, st)
        assert st["_slot"]["tag"] == (1 if "edi" in text else 0)               # a constant's tag; nil's
    i = insn("83620800", "and dword ptr [rdx + 8], 0")
    a.slot_store(i, i.mnemonic, i.operands, st)
    assert (st["_slot"]["value"], st["_slot"]["width"]) == (("imm", 0), 4)    # the value 0 (false)


def test_a_result_a_test_of_a_call_chose():
    """1 on one side of `test al, al`, 0 on the other: the register holds that bool."""
    a, work = af(), []
    one = {"rdx": ("imm", 1), "_hist": ((0x20, 0, RET),)}
    zero = {"rdx": ("imm", 0), "_hist": ((0x20, 1, RET),)}
    assert a.join(one, zero, 0x30, work)
    assert work[0][1]["rdx"] == converted(RET, "chosen by a test")
    work.clear()                                        # an argument's test takes precedence
    assert a.join(dict(one, _hist=((0x20, 0, RET), (0x24, 0, 2))), dict(zero, _hist=((0x20, 1, RET), (0x24, 1, 2))),
                  0x30, work)
    assert work[0][1]["rdx"][:2] == ("arg", 2)


def test_paths_that_push_differently_leave_one_slot():
    a = af()
    s1, s2 = a.pushed({"by": "inline", "tag": 3}), a.pushed({"by": "0x1159618", "tag": 1})
    one = a.one_stack({(1, s1), (1, s2)})
    assert one[0] == 1 and a.records(one[1]) == [{"by": "inline", "tag": 3}, {"by": "0x1159618", "tag": 1}]
    assert a.one_stack({(1, s1), (s1,)}) is None and a.one_stack({(1,), None}) is None
    got = a.results({(s1,), (s2,)}, 1)
    assert len(got) == 1 and sorted(got[0], key=repr) == [{"by": "0x1159618", "tag": 1}, {"by": "inline", "tag": 3}]
    assert a.results({(s1,)}, 2) is None


def _code(*funcs):
    """Blocks for synthetic functions: (offset, [(hex, text) ...]); a call's rel32 is filled in."""
    blocks = {}
    for at, body in funcs:
        raw = b""
        for hexbytes, _text in body:
            if hexbytes.startswith("e8 "):              # call to an offset
                raw += b"\xe8" + (int(hexbytes[3:], 16) - (at + len(raw) + 5)).to_bytes(4, "little", signed=True)
            else:
                raw += H(hexbytes)
        ins = list(MD.disasm(raw, BASE + at))
        assert [f"{i.mnemonic} {i.op_str}".strip() for i in ins] == [t for _h, t in body]
        blocks[at] = ins
    return blocks


def test_what_a_call_may_change():
    """MSVC keeps a volatile register across a call only when the callee leaves it: a register is
    dropped when the callee is seen to write it on a path that returns, or calls through a pointer;
    what cannot be read (too deep, a switch) proves nothing, so the register is kept."""
    blocks = _code(
        (0x1000, [("4889ca", "mov rdx, rcx"), ("c3", "ret")]),
        (0x1100, [("4153", "push r11"), ("4989c3", "mov r11, rax"), ("415b", "pop r11"), ("c3", "ret")]),
        (0x1200, [("ff5008", "call qword ptr [rax + 8]"), ("c3", "ret")]),
        (0x1300, [("4989c9", "mov r9, rcx"), ("e8 5000", f"call {BASE + 0x5000:#x}"), ("c3", "ret")]),
        (0x1400, [("e8 1000", f"call {BASE + 0x1000:#x}"), ("c3", "ret")]),
        (0x1500, [("4d31c0", "xor r8, r8"), ("ffe0", "jmp rax")]))
    a = af()
    a.r = types.SimpleNamespace(_block=lambda at: blocks.get(at, []))
    a.se = types.SimpleNamespace(raises=lambda t: t == 0x5000)
    a.fg = types.SimpleNamespace(local=lambda t, p: False, primary=lambda f: f)
    a._clobbers = {}
    assert a.clobbers(0x1000) == {"rdx"}               # written, then returned
    assert a.clobbers(0x1100) == set()                 # pushed and popped: its own to restore
    assert a.clobbers(0x1200) == VOLATILE              # a call through a pointer: the ABI's rule
    assert a.clobbers(0x1300) == set()                 # the path ends in a call that raises
    assert a.clobbers(0x1400) == {"rdx"} and a.clobbers(0x1400, 0) == set()   # too deep: nothing proven
    assert a.clobbers(0x1500) == set() and a.clobbers(0x9000) == set()       # a switch; nothing to read


def test_a_thunk_and_a_wrapper_inherit_a_helper():
    """0x1159380 is `jmp lua_remove`; the list push 0x115D200 swaps rcx and rdx into 0x406AEC."""
    code = {0x1000: H("4889d0" "4889ca" "4889c1") + b"\xe9" + (0x2000 - 0x100E).to_bytes(4, "little", signed=True),
            0x1100: b"\xe9" + (0x3000 - 0x1105).to_bytes(4, "little", signed=True)}
    blocks = {at: list(MD.disasm(body, BASE + at)) for at, body in code.items()}
    assert [f"{i.mnemonic} {i.op_str}" for i in blocks[0x1000]] == ["mov rax, rdx", "mov rdx, rcx", "mov rcx, rax",
                                                                    f"jmp {BASE + 0x2000:#x}"]
    a = af()
    a.r = types.SimpleNamespace(_block=lambda at: blocks.get(at, []))
    a.se = types.SimpleNamespace(thunk=lambda t: 0x3000 if t == 0x1100 else None)
    a.H = {0x1000: {"kind": "push", "register": "rdx", "form": "list", "lua_type": "table or struct"},
           0x3000: {"kind": "stack"}}
    assert a.helper(0x1100) == {"kind": "stack"}
    got = a.helper(0x2000)
    assert (got["register"], got["register_width"], got["form"]) == ("rcx", 8, "list")


# -- without an exe: the C type a call's result is proven to have ---------------------------------
@pytest.mark.parametrize("reg, width, conv, uses, pushes, want", [
    ("rax", 1, [], ["condition"], [], "bool"),
    ("rax", 1, [], [], [{"lua_type": "boolean"}], "bool"),
    ("rax", 8, [], ["condition"], [], None),                      # a pointer tested for null: not a bool
    ("rax", 4, ["i2f"], [], [], "int32"),
    ("xmm0", 4, [], [], [], "float"),
    ("xmm", 8, [], [], [], "double"),
    ("xmm0", None, ["d2f"], [], [], "double"),
    ("xmm", 4, ["i2f"], [], [], "int32"),                         # movd, then cvtdq2ps: an integer
    ("xmm0", 4, ["f2i", "i2f"], [], [], "float"),                 # rounded through an int (Math:Ceiling)
    ("xmm0", None, ["f2d", "d2f"], [], [], "float"),              # widened first: it was a float
    ("rax", 8, [], [], [{"form": "object", "c_type": "BaseClass*", "class": "NPC"}], "BaseClass*"),
    ("rax", 8, [], [], [{"form": "record"}], "void*"),
    ("rax", 8, [], [], [{"lua_type": "string"}], "const char*"),
    ("rax", 4, [], ["stored"], [], None),
    ("mem", 4, ["shr 0x1b", "and 0x1"], [], [{"lua_type": "boolean"}], None),   # a bit of a word: no type
    ("rax", 1, ["setne"], ["condition"], [], "bool"),
    ("rax", 4, ["i2f", "mulss 0.00100000005"], [], [], "int32"),  # scaled after the conversion
    ("rax", 4, ["inc", "i2f"], [], [], None),                     # computed with before it
    ("rax", 4, ["and 0x1", "i2f"], [], [], None),
    ("rax", 2, ["zext", "i2f"], [], [], "uint16"),
    ("rax", 1, ["sext", "i2f"], [], [], "int8"),
    ("rax", 1, ["zext", "i2f"], ["condition"], [], "uint8"),      # pushed as a number: not a bool
    ("rax", 2, ["i2f"], [], [], None),                            # a word without its sign
    ("rax", 1, ["zext"], [], [{"lua_type": "boolean"}], "bool"),
])
def test_c_types(reg, width, conv, uses, pushes, want):
    evidence = [(u, width, tuple(conv), None) for u in uses] + \
        [({"pushed": p.get("lua_type")}, width, tuple(conv), p) for p in pushes]
    evidence = evidence or [("stored", width, tuple(conv), None)]
    assert returns.c_type(reg, evidence) == want


def test_each_use_proves_its_own():
    """A use that transforms the value proves nothing; the others still do; a member's width is the
    width it is read from memory at."""
    raw, bit = ("stored", 4, (), None), ({"pushed": "boolean"}, 1, ("shr 0x1b", "and 0x1"), {"lua_type": "boolean"})
    assert returns.c_type("mem", [raw, bit], read=4) is None
    assert returns.c_type("mem", [("stored", 4, ("i2f",), None), bit], read=4) == "int32"
    assert returns.c_type("mem", [({"pushed": "number"}, 4, ("zext", "i2f"), None)], read=2) == "uint16"
    convs = [(), ("or null",), ("setne", "inc"), ("inc", "setne"), ("zext", "i2f", "shl 0x2")]
    assert [returns.proves(c) for c in convs] == [True, True, True, False, True]


def test_what_each_call_returns_is_gathered():
    """A call's result pushed and tested; a result that carries an argument through a slot is the
    slot's; a member read 2 bytes wide, then converted unsigned; a tag's Lua type from its name."""
    call, field = ("call", "0x10"), ("field", "self", 0x244)
    results = [[{"by": "inline", "tag": 3, "value": ("ret", call, "rax", ("i2f",), 4)},
                {"by": "0x1", "tag": 1, "value": ("arg", 2, None, (), 8, (("slot", 7),))}]]
    ret_uses = {(call, "rax"): {("condition", 4, ())},
                (field, "mem"): {("read", 2, ()), ("stored", 4, ("zext", "i2f"))}}
    names = {1: "boolean", 3: "number"}
    assert returns.returns_json(results, ret_uses, names) == [
        {"call": {"kind": "call", "function": "0x10"}, "register": "rax", "width": 4, "conv": ["i2f"],
         "uses": ["condition", {"pushed": "number"}], "c_type": "int32"},
        {"call": {"kind": "slot", "slot": 7}, "register": "rax", "width": 8, "conv": [],
         "uses": [{"pushed": "boolean"}], "c_type": None}]
    assert returns.returns_json(results, ret_uses, names, fields=True) == [
        {"field": {"kind": "field", "owner": "self", "offset": "0x244"}, "register": "mem", "width": 2,
         "conv": ["i2f", "zext"], "uses": ["stored"], "c_type": "uint16"}]
    got = returns.results_json(results, names)
    assert [(p["by"], p["lua_type"], p["value"]["from"]) for p in got[0]["pushes"]] == \
        [("0x1", "boolean", "argument"), ("inline", "number", "call")]


def test_the_builds_compare_results_without_addresses():
    """A helper's address differs between builds; a Lua type, a value or a lost stack does not."""
    def row(by="0x1159618", lua_type="boolean", results=True):
        push = {"by": by, "tag": 1, "lua_type": lua_type, "value": {"from": "constant", "value": 0}}
        return {"results": [{"position": 1, "pushes": [push]}] if results else None, "returns": [], "fields": []}
    assert returns.neutral(row()) == returns.neutral(row(by="0x1159700"))
    assert returns.neutral(row()) != returns.neutral(row(lua_type="number"))
    assert returns.neutral(row()) != returns.neutral(row(results=False))
    ret = {"call": {"kind": "call", "function": "0x10"}, "register": "rax", "width": 1, "conv": [], "uses": [],
           "c_type": "bool"}
    assert returns.neutral(dict(row(), returns=[ret])) != returns.neutral(dict(row(), returns=[dict(ret, c_type=None)]))
    # a use the callee only hands on, and where in a frame area a call left a value, are compared
    passed = {"passed": {"kind": "call", "function": "0x20"}, "position": 1}
    assert returns.neutral(dict(row(), returns=[dict(ret, uses=[passed])])) != \
        returns.neutral(dict(row(), returns=[dict(ret, uses=[dict(passed, forwarded=True)])]))
    out = {"kind": "output", "call": {"kind": "call", "function": "0x30"}, "via": "rcx", "offset": "0x2c"}
    assert returns.neutral(dict(row(), returns=[dict(ret, call=out)])) == \
        returns.neutral(dict(row(), returns=[dict(ret, call=dict(out, call={"kind": "call", "function": "0x31"}))]))
    assert returns.neutral(dict(row(), returns=[dict(ret, call=out)])) != \
        returns.neutral(dict(row(), returns=[dict(ret, call=dict(out, offset="0x28"))]))


def test_the_results_control():
    rows = [{"class": "A", "member": "Typed", "lua_results": 1,
             "results": [{"pushes": [{"by": "0x1", "lua_type": "boolean", "value": {"from": "constant"}}]}]},
            {"class": "A", "member": "Dynamic", "lua_results": 1,
             "results": [{"pushes": [{"by": "table read", "lua_type": None, "value": None}]}]},
            {"class": "A", "member": "Lost", "lua_results": 1, "results": None},
            {"class": "A", "member": "None", "lua_results": 0, "results": []},
            {"class": "A", "member": "Nil", "lua_results": 1,                   # nil: its tag is its value
             "results": [{"pushes": [{"by": "inline", "lua_type": "nil", "value": None}]}]}]
    assert returns.control(rows) == {"handlers": 4, "results": 3, "typed": 2, "dynamic": 1, "valued": 2,
                                     "unknown": ["A:Lost"]}


# -- against the Steam exe ------------------------------------------------------------------------
def _pushes(row, position=1):
    """(by, Lua type, value) of each way a result is pushed."""
    out = []
    for p in row["results"][position - 1]["pushes"]:
        v = p.get("value") or {}
        src = next((v[k] for k in ("call", "field", "value", "arg", "of") if k in v), None)
        out.append((p["by"], p["lua_type"], v.get("from"), src, v.get("width"), tuple(v.get("conv", ()))))
    return sorted(out, key=repr)


def _returns(row, key="returns"):
    return [((e.get("call") or e.get("field")), e["register"], e["width"], e["conv"], e["c_type"])
            for e in row[key]]


def test_get_health_returns_an_int_pushed_as_a_number(steam_flow):
    """The roadmap's check: 0x17DC5E8 returns eax, converted as a signed int (cvtdq2ps); 0 for no self."""
    row = steam_flow.flow("CCharacter:GetHealth")
    assert _pushes(row) == [("inline", "number", "call", {"kind": "call", "function": "0x17dc5e8"}, 4, ("i2f",)),
                            ("inline", "number", "constant", 0, None, ())]
    assert _returns(row) == [({"kind": "call", "function": "0x17dc5e8"}, "rax", 4, ["i2f"], "int32")]


def test_a_slot_returns_a_bool(steam_flow):
    row = steam_flow.flow("GameBase:GetVisible")
    assert _pushes(row) == [("0x1159618", "boolean", "call", {"kind": "slot", "slot": 0x19}, 1, ()),
                            ("0x1159618", "boolean", "constant", 0, None, ())]
    assert _returns(row) == [({"kind": "slot", "slot": 0x19}, "rax", 1, [], "bool")]
    # its uses: handed to the boolean push 0x1159618 in rdx, and pushed
    assert row["returns"][0]["uses"] == [{"passed": {"kind": "call", "function": "0x1159618"}, "position": 2},
                                         {"pushed": "boolean"}]
    # a slot given an argument: its result is still the slot's (HasTag passes the tag)
    assert _returns(steam_flow.flow("CCharacter:HasTag")) == [({"kind": "slot", "slot": 0x3B}, "rax", 1, [], "bool")]


def test_a_tested_result(steam_flow):
    """AttachCombatProp pushes `setne` of 0xE7C5C0's al: a bool."""
    row = steam_flow.flow("CCharacter:AttachCombatProp")
    got = [r for r in _returns(row) if r[0]["kind"] == "call"]
    assert got == [({"kind": "call", "function": "0xe7c5c0"}, "rax", 1, ["setne"], "bool")]
    # tested and stored; the inline fetch's object (slot 1 of the userdata's table) is its `this`,
    # read through argument 1's table on the path that names it (a result carrying the argument)
    assert [e["uses"] for e in row["returns"]] == [
        ["condition", "stored", {"pushed": "boolean"}],
        ["computed", "condition", {"passed": {"kind": "call", "function": "0xe7c5c0"}, "position": 1}],
        ["condition", {"passed": {"kind": "call", "function": "0xe7c5c0"}, "position": 1}]]
    assert row["returns"][2]["call"] == {"kind": "table", "owner": {"of": "arg", "arg": 1}, "slot": 1,
                                         "function": None, "in_loop": False}


def test_the_singletons_object_slots(steam_flow):
    """Slot 13 of 0x26FF058 returns the object a name names (or null after the cast); the Create
    body makes its object with slot 14."""
    got = _returns(steam_flow.flow("System:DEBUG_GetNPC"))
    assert [(c["slot"], c["function"], conv, ct) for c, _r, _w, conv, ct in got] == \
        [(13, "0x2f9fb4", ["or null"], "BaseClass*")]
    pushes = _pushes(steam_flow.flow("AINavMeshObstacle:Create"))
    assert [(by, lt, f, src["slot"] if isinstance(src, dict) else src) for by, lt, f, src, _w, _c in pushes] == \
        [("0x4079fc", "userdata", "call", 14), ("0x4079fc", "userdata", "constant", 0)]
    # the function in slot 14 is named on every path, though the call passes no Lua argument
    assert [src["function"] for _by, _lt, f, src, _w, _c in pushes if f == "call"] == ["0x502034"]
    # 0x188C80 computes from argument 2 (a call's result that carries it) and its byte is tested
    assert ({"kind": "call", "function": "0x188c80"}, "rax", 1, [], "bool") in \
        _returns(steam_flow.flow("AINavMeshObstacle:Create"))


def test_a_cast_pushes_self_or_the_class_none(steam_flow):
    row = steam_flow.flow("AINavMeshObstacle:Cast")
    pushes = row["results"][0]["pushes"]
    assert sorted(p["by"] for p in pushes) == ["0x4fdf5c", "table read"]
    obj = next(p for p in pushes if p["by"] == "0x4fdf5c")
    assert (obj["class"], obj["value"]) == ("AINavMeshObstacle", {"from": "self"})
    read = next(p for p in pushes if p["by"] == "table read")
    assert [k.get("names") for k in read["key"]] == [["None"]]


def test_strings_lists_and_members(steam_flow):
    """GameBase:GetName pushes 0x1152388's name, or a constant string for no self, through
    lua_pushstring (nil for a null pointer) into lua_pushlstring: the text in rdx is the value."""
    row = steam_flow.flow("GameBase:GetName")
    assert [(by, lt, f, src) for by, lt, f, src, _w, _c in _pushes(row)] == \
        [("0x408300", "string", "call", {"kind": "call", "function": "0x1152388"}),
         ("0x408300", "string", "image", None), ("inline", "nil", None, None)]
    assert _returns(row) == [({"kind": "call", "function": "0x1152388"}, "rax", 8, [], "const char*")]
    serialize = steam_flow.flow("ParticleSurface:Serialize")["results"][0]["pushes"]
    assert [(p["value"], p["names"]) for p in serialize if p["by"] == "0x408300"] == \
        [({"from": "image", "at": "0x1fa9608"}, ["ParticleSurface"])]
    # Cast's callee 0xF76BC0 (walked for its stack) pushes the string the handler gives it in rdx
    cast = steam_flow.flow("ParticleSurface:Cast")["results"][0]["pushes"]
    assert [(p["value"], p["names"]) for p in cast if p["by"] == "0x408300"] == \
        [({"from": "image", "at": "0x1fa9608"}, ["ParticleSurface"])]
    assert [(by, lt) for by, lt, *_ in _pushes(steam_flow.flow("FortAssaultMgr:GetJobGroupGangMembers"))] == \
        [("0x406aec", "table or struct")]
    assert _returns(steam_flow.flow("AINodeBattle:GetCaptureAmount"), "fields") == \
        [({"kind": "field", "owner": "self", "offset": "0x594"}, "xmm", 4, [], "float")]
    assert _returns(steam_flow.flow("AtmosphereController:GetEnabled"), "fields") == \
        [({"kind": "field", "owner": "self", "offset": "0x120"}, "mem", 1, [], "bool")]
    # a bit of a dword: bit 27 of [argument 2 + 0x508]
    got = _returns(steam_flow.flow("Faction:GetFactionPlayerOwned"), "fields")
    bit = ({"kind": "field", "owner": "arg2", "offset": "0x508"}, "mem", 4, ["and 0x1", "shr 0x1b", "zext"], None)
    assert bit in got
    # a word read with movzx and converted: uint16; an int32 member scaled after its conversion: int32
    assert _returns(steam_flow.flow("AISpawnerAmbientSet:GetCount"), "fields") == \
        [({"kind": "field", "owner": "self", "offset": "0x244"}, "mem", 2, ["i2f", "zext"], "uint16")]
    assert _returns(steam_flow.flow("ScriptTimer:GetTickLength"), "fields") == \
        [({"kind": "field", "owner": "self", "offset": "0x140"}, "mem", 4, ["i2f", "mulss 0.00100000005"], "int32")]


def test_constants_tags_and_computed_results(steam_flow):
    assert _pushes(steam_flow.flow("AISpawnerAmbientSet:GetMaxDistance")) == \
        [("inline", "number", "call", {"kind": "call", "function": "0x1abc3a0"}, 4, ()),
         ("inline", "number", "constant", 0, None, ())]
    row = steam_flow.flow("System:IsAnyFullScreenVideoPlaying")        # the tag comes from edi = 1
    assert [(by, lt, f) for by, lt, f, *_ in _pushes(row)] == [("inline", "boolean", "call")]
    pushes = _pushes(steam_flow.flow("Faction:IsPlayerFollower"))
    assert [(f, src) for _by, _lt, f, src, _w, _c in pushes] == \
        [("call", {"kind": "call", "function": "0x16e128"}), ("computed", [{"kind": "call", "function": "0x16e128"}])]


def test_what_a_float_function_and_a_compare_give(steam_flow):
    """0x1ABE5B0 computes a float from argument 2: xmm0 carries the argument on to the result, as
    rax does, and is the call's float result too (stored four bytes wide); IsDayTime pushes whether
    0x43CE3C's int is 0 (`test eax, eax; sete`): no bool; GetEnabled compares a global's byte with
    zero where it lies; GetHierarchyTutorialViewed always pushes false (`and dword ptr [top + 8],
    0`)."""
    row = steam_flow.flow("AISpawnerAmbientSet:GetRestockWaitTime")
    assert _returns(row) == [({"kind": "call", "function": "0x1abe5b0"}, "xmm0", 4, [], "float")]
    assert _pushes(row) == [("inline", "number", "argument", 2, None, ()), ("inline", "number", "constant", 0, None, ())]
    assert row["results"][0]["pushes"][0]["value"]["through"] == ["0x1abe5b0 (xmm0)"]
    # Math:Ceiling pushes ceilf's float, the argument rounded (through an int and back)
    row = steam_flow.flow("Math:Ceiling")
    assert _pushes(row) == [("inline", "number", "argument", 2, None, ("f2i", "i2f"))]
    assert _returns(row) == [({"kind": "call", "function": "0x1040272"}, "xmm0", 4, ["f2i", "i2f"], "float")]
    # 0x1ACE228's int, computed from argument 2, converted (cvtdq2ps reads dwords) and pushed
    assert _returns(steam_flow.flow("AINodeBattle:GetReachedCount")) == \
        [({"kind": "call", "function": "0x1ace228"}, "rax", 4, ["i2f"], "int32")]
    assert _returns(steam_flow.flow("System:IsDayTime")) == \
        [({"kind": "call", "function": "0x43ce3c"}, "rax", 4, ["sete", "zext"], None)]
    assert _returns(steam_flow.flow("FortAssaultMgr:GetEnabled"), "fields") == \
        [({"kind": "global", "global": "0x26ffc08", "offsets": ["0x48"]}, "mem", 1, ["setne"], "bool")]
    assert _pushes(steam_flow.flow("System:GetHierarchyTutorialViewed")) == \
        [("inline", "boolean", "constant", 0, None, ())]


def test_a_register_a_call_changes_is_not_kept(steam_flow, steam_rows):
    """GetDesiredGangSize sets rdx to the Lua state, then calls two functions that write rdx: the
    call after them is not given the Lua state, so its stack is known and so is the result. The
    eight handlers 1.3 could not decide this way are all decided now."""
    row = steam_flow.flow("AISpawnerAmbientBase:GetDesiredGangSize")
    assert row["moved"] == [0] and _pushes(row)[0][:4] == \
        ("inline", "number", "call", {"kind": "call", "function": "0x1ac7b98"})
    assert all(r["moved"] is not None for r in steam_rows if r["lua_results"] is not None)
    # self in r11 across 0x565800 and 0x1E6474, which leave it (whole-program optimization): kept
    assert [f["site"] for f in steam_flow.flow("System:FortDefenseEliminateFactionMember")["flows"]
            if f["rcx"] == "self"] == ["0x1b83587", "0x1b83594"]
    # self in rcx, then 0x274A58 writes rcx: 0x2F7CE8 is not called on self
    assert [f["site"] for f in steam_flow.flow("System:SetCinematicReference")["flows"]] == ["0x1ba9229", "0x1ba9244"]
    # argument 3 in r9, then 0x565800 writes r9: 0x1A917C4 receives it in r8 only (or null)
    f, = [f for f in steam_flow.flow("AISpawnManager:ForceAISpawnerSet")["flows"] if f["site"] == "0x1b83119"]
    assert [(p["arg"], p["via"], p["conv"]) for p in f["params"]] == [(2, "rdx", []), (3, "r8", ["or null"])]


def test_what_a_call_leaves_in_a_frame_area(steam_flow):
    """DEBUG_GetFactionBundleCountX gives 0x4B3B24 a frame area at rsp + 0x40 and pushes the dword
    it then finds at +0x2C (movd, cvtdq2ps): what the call left there, an int32. Y reads it into a
    general register (mov, cvtsi2ss), the same type."""
    out = {"kind": "output", "call": {"kind": "call", "function": "0x4b3b24"}, "via": "rcx", "offset": "0x2c"}
    row = steam_flow.flow("Faction:DEBUG_GetFactionBundleCountX")
    assert _pushes(row) == [("inline", "number", "call", out, 4, ("i2f",))]
    assert _returns(row) == [(out, "xmm", 4, ["i2f"], "int32")]
    got = _returns(steam_flow.flow("Faction:DEBUG_GetFactionBundleCountY"))
    assert ({**out, "call": {"kind": "call", "function": "0x4b3a24"}}, "mem", 4, ["i2f"], "int32") in got


def test_a_result_handed_on(steam_flow):
    """A call's result that carries an argument is a use of that result wherever it goes (passed to
    0x4FAE70); 0x115035C only hands xmm0, 0x2CEEF0's, to a call through a pointer: forwarded."""
    got = steam_flow.flow("FortAssaultMgr:ActivateJobGroup")["returns"]
    assert {"passed": {"kind": "call", "function": "0x4fae70"}, "position": 1} in \
        next(e["uses"] for e in got if e["call"] == {"kind": "call", "function": "0x167f0c"})
    got = steam_flow.flow("ScriptAudioManager:KillConversation")["returns"]
    assert {"passed": {"kind": "call", "function": "0x115035c"}, "position": 1, "forwarded": True} in \
        next(e["uses"] for e in got if e["call"] == {"kind": "call", "function": "0x2ceef0"})


def test_every_named_slots_result(steam_flow):
    """Each slot a binding names: its result is used with a proven C type, or not used at all."""
    got = collections.Counter()
    for t in thin_virtuals([BindingReader.to_json(b) for b in steam_flow.raw]):
        row = steam_flow.flow(f"{t['class']}:{t['member']}")
        used = [e for e in row["returns"] if e["call"] == {"kind": "slot", "slot": t["vslots"][0]}]
        assert len(used) <= 1
        got[used[0]["c_type"] if used else ("not used" if row["lua_results"] == 0 else "?")] += 1
    assert got == {"not used": 44, "bool": 9, "BaseClass*": 4}


def test_every_result_is_read(steam_rows):
    c = returns.control(steam_rows)
    assert (c["handlers"], c["results"], c["typed"], c["dynamic"], c["valued"]) == (730, 730, 614, 116, 614)
    assert c["unknown"] == []
