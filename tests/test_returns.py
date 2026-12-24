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

from sdkgen import returns
from sdkgen.argflow import ArgFlow, Res
from sdkgen.argvalues import SELF, VOLATILE, converted, narrow, reg_size
from sdkgen.bindings import L_STATE, BindingReader
from sdkgen.derive import thin_virtuals
from sdkgen.insns import Decoder

BASE = 0x140000000
H = bytes.fromhex
MD = Decoder()
RET = ("ret", ("call", "0x10"), "rax", (), 8)          # what a call at 0x10 returned in rax


def insn(hexbytes, text):
    """One instruction, checked against the text capstone gives it."""
    i = next(MD.disasm(H(hexbytes), BASE + 0x1000))
    assert f"{i.mnemonic} {i.op_str}".strip() == text
    return i


def af():
    a = ArgFlow.__new__(ArgFlow)                       # the value rules read no image
    a.base, a.pushes = BASE, []
    a.r = types.SimpleNamespace(_block=lambda rva: [])  # nothing after a compare: no branch to read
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


def _walker(code, st0=None, setup=None):
    """A walk over `code`, one function at 0x1000, with its real control flow (flowgraph): blocks
    end at a jump or a ret, and calls go through self's table (`st0`: self in rcx, by default;
    `setup` may stand in for what a direct call asks). The walk's stacks at its returns are kept
    in the result's `finals`."""
    from sdkgen.flowgraph import FlowGraph
    ins = list(MD.disasm(code, BASE + 0x1000))
    end = 0x1000 + len(code)

    def block(start):
        out = []
        for i in ins:
            if i.address - BASE >= start:
                out.append(i)
                if i.mnemonic == "ret" or i.mnemonic.startswith("j"):
                    break
        return out
    reader = types.SimpleNamespace(_block=block, entries={0x1000}, pe=types.SimpleNamespace(
        image_base=BASE, function_of=lambda rva: (0x1000, end) if 0x1000 <= rva < end else None))
    a = ArgFlow.__new__(ArgFlow)
    a.base, a.pushes, a.H, a._clobbers, a._wrapped = BASE, [], {}, {}, {}
    a.r = reader
    a.fg = FlowGraph(reader)
    a.se = types.SimpleNamespace(raises=lambda t: False, thunk=lambda t: None)
    a.classes = {}
    a.import_call = lambda site: False
    a.param_reads = lambda f, depth=2: frozenset()
    a.clobbers = lambda t, depth=3: frozenset()
    a.keeps_xmm0 = lambda t: True
    if setup is not None:
        setup(a)
    res = Res()
    res.finals = a.walk(types.SimpleNamespace(handler=0x1000, site=0, self_class=None), 0x1000,
                        dict(st0 or {"rcx": SELF, "_stk": ()}), None, 0, res)
    return ins, res


# mov rdi, rcx; xor esi, esi; mov rax, [rdi]; call [rax + 8]; mov ebx, eax; test ebx, ebx; je end;
# loop: mov edx, esi; mov rcx, rdi; mov rax, [rdi]; call [rax + 0x10]; inc esi; cmp esi, ebx; jb loop;
# end: ret (System:ClearCustomGPSPath's loop: a count, then each element by its index)
COUNTED = "488bf9" "31f6" "488b07" "ff5008" "8bd8" "85db" "7411" \
          "8bd6" "488bcf" "488b07" "ff5010" "ffc6" "3bf3" "72ef" "c3"
# mov rdi, rcx; mov r12d, 3; xor esi, esi; loop: inc esi; cmp esi, 4; jb loop; mov edx, r12d;
# mov r8d, esi; mov rcx, rdi; mov rax, [rdi]; call [rax + 0x18]; ret
BOUNDED = "488bf9" "41bc03000000" "31f6" "ffc6" "83fe04" "72f9" \
          "418bd4" "448bc6" "488bcf" "488b07" "ff5018" "c3"
# mov rdi, rcx; mov rax, [rdi]; call [rax + 8]; test eax, eax; jne b; mov r12d, 1; jmp loop;
# b: mov r12d, 2; mov rax, [rdi]; call [rax + 0x20]; mov r13, rax; test eax, eax; je end;
# loop: mov edx, r12d; mov rcx, rdi; mov rax, [rdi]; call [rax + 0x10]; mov r12d, 1; test eax, eax;
# jne loop; end: ret
RESET = "488bf9" "488b07" "ff5008" "85c0" "7508" "41bc01000000" "eb13" \
        "41bc02000000" "488b07" "ff5020" "4c8be8" "85c0" "7416" \
        "418bd4" "488bcf" "488b07" "ff5010" "41bc01000000" "85c0" "75ea" "c3"


# mov rdi, rcx; mov rax, [rdi]; call [rax + 8]; xor ebx, ebx; test eax, eax; jne tail;
# push: movzx edx, bl; mov rcx, rdi; mov rax, [rdi]; call [rax + 0x10]; ret;
# tail: mov bl, 1; jmp push (Faction:DoJobsOverlap's flag: the tail laid out after the ret)
TAIL = "488bf9" "488b07" "ff5008" "31db" "85c0" "750d" \
       "0fb6d3" "488bcf" "488b07" "ff5010" "c3" "b301" "ebef"
# the same, its tail branching back: tail: mov bl, 1; cmp bl, 1; je push; ret
TAIL_BRANCH = TAIL[:-8] + "b301" "80fb01" "74ec" "c3"


# rcx: L, rdi: self, arguments 1 and 2 on the stack. mov rax, [rcx + 0x48]; add rax, -0x10;
# mov eax, [rax]; and eax, 0xf; cmp eax, 1; jne zero; mov edx, 1; jmp go; zero: xor edx, edx;
# go: mov rcx, rdi; mov rax, [rdi]; call [rax + 8]; ret (an inlined test of argument 2's type)
TAG_TEST = "488b4148" "4883c0f0" "8b00" "83e00f" "83f801" "7507" "ba01000000" "eb02" "31d2" \
           "488bcf" "488b07" "ff5008" "c3"


# mov rdi, rcx; mov rax, [rdi]; call [rax + 8]; mov ecx, [rax + 0x10]; ret
READ_THROUGH = "488bf9" "488b07" "ff5008" "8b4810" "c3"
# mov rdi, rcx; mov rax, [rdi]; call [rax + 8]; test eax, eax; jne q; xor esi, esi; xor eax, eax;
# xorps xmm0, xmm0; jmp m; q: mov rax, [rdi]; call [rax + 0x10]; test eax, eax; je end; mov esi, 1;
# xor eax, eax; xorps xmm0, xmm0; m: test esi, esi; je end; mov rcx, rdi; mov rax, [rdi];
# call [rax + 0x18]; end: ret (no call's result is left in rax or xmm0 where the paths meet)
APART = "488bf9" "488b07" "ff5008" "85c0" "7509" "31f6" "31c0" "0f57c0" "eb14" \
        "488b07" "ff5010" "85c0" "7417" "be01000000" "31c0" "0f57c0" \
        "85f6" "7409" "488bcf" "488b07" "ff5018" "c3"


# rcx: L, argument 1 on the stack. mov rbx, rcx; call 0x2000; ret
SHAPES = "488bd9" "e8" + (0x2000 - 0x1008).to_bytes(4, "little", signed=True).hex() + "c3"


def _passed(res, slot, via="rdx"):
    """What the calls through slot `slot` were passed in `via`, on any pass."""
    return sorted({repr(x["value"]) for f in res.flows if f["target"] == ("slot", slot)
                   for x in f.get("live", []) if x["via"] == via})


def test_a_loops_counter_is_no_result_a_test_chose():
    """The counter comes back over the loop's backward jump one up, past a compare with the count
    (a call's result): a constant other than the one the loop's head held before, so the loop's
    counter, at every count from there (argvalues.counters). No test chose it: the count is
    compared and tested, and the call in the loop is passed the counter (0, then every count),
    never the count."""
    ins, res = _walker(H(COUNTED))
    assert [f"{i.mnemonic} {i.op_str}".strip() for i in ins][6:] == [
        f"je {BASE + 0x1022:#x}", "mov edx, esi", "mov rcx, rdi", "mov rax, qword ptr [rdi]",
        "call qword ptr [rax + 0x10]", "inc esi", "cmp esi, ebx", f"jb {BASE + 0x1011:#x}", "ret"]
    uses = {u for (u, _w, _c) in res.ret_uses[(("slot", 1), "rax")]}
    assert uses == {"condition", "compared unsigned"}, uses
    assert _passed(res, 2) == ["('imm', 0)", "None"]


def test_a_loop_with_a_constant_bound_ends():
    """for (i = 0; i < 4; i++) with no call in the loop: the compare of the counter with 4 decides
    every pass the counter is a constant in, and nothing else differs when it comes back, so only
    the loop walked once more with its counter at every count reaches the call after it. There the
    counter is every count (not 1, nor any other single one); r12, the same constant on every pass,
    stays one."""
    ins, res = _walker(H(BOUNDED))
    assert [f"{i.mnemonic} {i.op_str}".strip() for i in ins][3:] == [
        "inc esi", "cmp esi, 4", f"jb {BASE + 0x100B:#x}", "mov edx, r12d", "mov r8d, esi", "mov rcx, rdi",
        "mov rax, qword ptr [rdi]", "call qword ptr [rax + 0x18]", "ret"]
    assert [f["site"] for f in res.flows if f["target"] == ("slot", 3)] == ["0x101e"]
    assert _passed(res, 3) == ["('imm', 3)"] and _passed(res, 3, "r8") == ["None"]


def test_a_jump_back_that_closes_no_loop():
    """The tail that sets the flag lies after the ret and jumps back into the main line: no loop
    (flowgraph.closes_loop), so the paths meet going forward and the flag is what the test of the
    call's result chose, handed to slot 2; it is no loop's counter."""
    for code, back in ((TAIL, [f"jmp {BASE + 0x100F:#x}"]), (TAIL_BRANCH, ["cmp bl, 1", f"je {BASE + 0x100F:#x}", "ret"])):
        ins, res = _walker(H(code))
        assert [f"{i.mnemonic} {i.op_str}".strip() for i in ins][11:] == ["mov bl, 1"] + back
        assert _passed(res, 2) == ["('imm', 0)", "('ret', ('slot', 1), 'rax', ('chosen by a test', 'zext'), 1)"]


def test_a_tag_test_of_an_argument_chooses_it():
    """The dword at argument 2's slot is its tag ("tagof"): masked and compared with 1 (boolean), it
    tests argument 2, so the 1 and the 0 the two sides leave in edx are what that test chose, and
    slot 1 is passed argument 2 as a bool. Read as nothing, the paths could not be joined, and the
    second would be cut where they meet."""
    ins, res = _walker(H(TAG_TEST), {"rcx": L_STATE, "rdi": SELF, "_stk": (1, 2)})
    assert [f"{i.mnemonic} {i.op_str}" for i in ins][1:5] == [
        "add rax, -0x10", "mov eax, dword ptr [rax]", "and eax, 0xf", "cmp eax, 1"]
    got = [(p["reg"], p["arg"], p["c_type"], p["conv"]) for f in res.flows if f["target"] == ("slot", 1)
           for p in f["params"].values()]
    assert got == [("rdx", 2, "bool", ["chosen by a test"])], got
    assert res.uses[2][0] == "read inline"


def test_a_result_read_through_is_an_address():
    """A call's result whose register is the base of a memory read is read through: an address
    (argvalues.address_use), 8 bytes wide whatever the read's width."""
    ins, res = _walker(H(READ_THROUGH))
    assert f"{ins[3].mnemonic} {ins[3].op_str}" == "mov ecx, dword ptr [rax + 0x10]"
    assert res.ret_uses[(("slot", 1), "rax")] == {("dereferenced", 8, ())}


def test_a_constant_the_next_compare_reads_keeps_paths_apart():
    """esi is 0 on one path and 1 on another, which tests of two calls' results separate (no one
    test chose it), and nothing else they hold differs. Where they meet, the first compare reads
    esi: the path with 1 goes where the other does not, so it is walked too, and slot 3 is called."""
    ins, res = _walker(H(APART))
    assert [f"{i.mnemonic} {i.op_str}" for i in ins][-6:-1] == [
        "test esi, esi", f"je {BASE + 0x1037:#x}", "mov rcx, rdi", "mov rax, qword ptr [rdi]",
        "call qword ptr [rax + 0x18]"]
    assert [f["site"] for f in res.flows if f["target"] == ("slot", 3)] == ["0x1034"]


def test_a_callees_stack_shapes_are_each_gone_on_from():
    """A callee given the Lua state that luastack cannot measure is walked (argflow.descend_all),
    and may leave the stack in a few shapes (the userdata maker pushes its object, or nothing where
    the allocation fails): the walk goes on from each, so the returns see both."""
    def setup(a):
        a.se.is_api = lambda t: False
        a.uses_l = lambda t, lr: True
        a.kind = lambda t: None
        a.effect = lambda t, lr: None                   # luastack cannot say
        a.descend_all = lambda b, t, st, stk, depth: [stk + (("t", 0),), stk]
        a.start_walk()
    ins, res = _walker(H(SHAPES), {"rcx": L_STATE, "_stk": (1,)}, setup)
    assert f"{ins[1].mnemonic} {ins[1].op_str}" == f"call {BASE + 0x2000:#x}"
    assert res.finals == {(1,), (1, ("t", 0))} and not res.lost


def test_the_stack_shapes_a_callee_leaves():
    """The stacks a walked callee returns with, one per shape (its length and the arguments in it),
    in a fixed order; none to go on from where there are more than MAX_FORKS shapes, or where one
    has lost an argument the caller holds (the callee took it: no shape of the caller's stack)."""
    from sdkgen.argslots import MAX_FORKS
    a = ArgFlow.__new__(ArgFlow)
    a.max_depth, a.pushes = 3, []
    a.se = types.SimpleNamespace(thunk=lambda t: None)
    b = types.SimpleNamespace()

    def leaves(*finals):
        a.walk = lambda *args: set(finals)
        return a.descend_all(b, 0x10, {}, (1, 2), 0)
    assert leaves((1, 2), (1, 2, ("t", 0))) == [(1, 2), (1, 2, ("t", 0))]
    assert leaves(*[(1, 2) + tuple(("t", j) for j in range(i)) for i in range(MAX_FORKS)]) is not None
    assert leaves(*[(1, 2) + tuple(("t", j) for j in range(i)) for i in range(MAX_FORKS + 1)]) is None
    assert leaves((1, 2), (1,)) is None                                # argument 2 is gone on one
    assert a.descend_all(b, 0x10, {}, (1, 2), 3) is None               # past the depth


def test_a_value_the_loop_sets_again_is_no_choice():
    """r12 reaches the loop as 1 on one path and 2 on another (separated by tests of two results:
    no choice of one), and the loop sets it to 1 again before its test of the call's result. Coming
    back from the pass that brought 2, r12 holds 1: the first arrival's constant, but not every
    one the place held, so the loop's value, not what the loop's test chose; the call is passed
    1, 2 and every value, never the result."""
    ins, res = _walker(H(RESET))
    assert [f"{i.mnemonic} {i.op_str}".strip() for i in ins][13:] == [
        "mov edx, r12d", "mov rcx, rdi", "mov rax, qword ptr [rdi]", "call qword ptr [rax + 0x10]",
        "mov r12d, 1", "test eax, eax", f"jne {BASE + 0x1028:#x}", "ret"]
    assert {u for (u, _w, _c) in res.ret_uses[(("slot", 2), "rax")]} == {"condition"}
    assert _passed(res, 2) == ["('imm', 1)", "('imm', 2)", "None"]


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


def test_a_push_a_guard_drops_is_still_a_use():
    """The 125 Serialize handlers push the object a name names, then their guard keeps only their
    argument: the push is no result, but what it pushed is a BaseClass* all the same."""
    call = ("table", ("global", 0x26FF058, ()), 13, 0x2F9FB4, False)
    rec = {"by": "0x4079fc", "tag": 7, "value": ("ret", call, "rax", (), 8), "c_type": "BaseClass*", "form": "object"}
    names = {7: "userdata"}
    ret_uses = {(call, "rax"): {(("passed", ("call", "0x4079fc"), 3, False), 8, ())}}
    got = returns.returns_json([[{"by": "argument", "value": ("arg", 2, None, (), 8, ())}]], ret_uses, names,
                               pushed=[rec])
    assert [(e["uses"][-1], e["c_type"]) for e in got] == [({"pushed": "userdata"}, "BaseClass*")]
    alone = returns.returns_json([[{"by": "argument", "value": ("arg", 2, None, (), 8, ())}]], ret_uses, names)
    assert [e["c_type"] for e in alone] == [None]                     # passed on only: no type


def test_a_value_passed_to_a_call_takes_its_parameters_type():
    """A result the handler only hands to a direct call takes the type the callee's own uses of that
    parameter prove (callsites.param_uses), where the callee reads it as wide as it is handed;
    handed to a call through a pointer, or read narrower, it proves nothing."""
    call = ("call", "0x10")
    deref = [("dereferenced", 8, (), None)]
    extra = types.SimpleNamespace(param=lambda f, reg: {(0x20, "rdx"): deref, (0x30, "rcx"): [("compared signed", 4, (), None)]}
                                  .get((f, reg), []), sites=lambda t, r: ([], 0, None), callee=lambda t: [])
    def got(uses):
        e = returns.returns_json([], {(call, "rax"): uses}, {}, extra=extra)[0]
        return e["c_type"], e.get("proof")
    assert got({(("passed", ("call", "0x20"), 2, False), 8, ())}) == \
        ("void*", "its uses here, and what 0x20's parameter 2 is used as")
    assert got({(("passed", ("call", "0x20"), 2, True), 8, ())}) == (None, None)        # forwarded
    assert got({(("passed", ("call", "0x30"), 1, False), 8, ())}) == (None, None)       # read 4 of 8 bytes
    assert got({(("passed", ("call", "0x40"), 1, False), 8, ())}) == (None, None)       # its parameter unread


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
    ("rax", 8, [], [], [{"form": "record"}], "db::Record*"),
    ("rax", 8, [], [], [{"form": "list"}], "void*"), ("rax", 8, [], [], [{"form": "record"}, {"form": "list"}], "void*"),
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
    ("rax", 4, [], ["compared signed"], [], "int32"),            # cmp eax, 5; jl
    ("rax", 4, [], ["condition signed"], [], "int32"),           # test eax, eax; js
    ("rax", 8, [], ["compared unsigned"], [], "uint64"),         # cmp rax, rdx; jb
    ("rax", 4, [], ["compared signed", "compared unsigned"], [], None),     # read both ways: no sign
    ("rax", 1, [], ["condition signed"], [], "int8"),            # test al, al; js: the sign of a byte
    ("rax", 1, [], ["compared unsigned"], [], "uint8"),          # cmp al, 5; jb
    ("rax", 2, [], ["compared signed"], [], "int16"),
    ("rax", 1, [], ["compared"], [], None),                      # cmp r8b, 0xff; je: a value, no bool
    ("rax", 1, [], ["condition", "compared"], [], None),         # tested, but compared as well
    ("rax", 1, ["sete"], ["compared"], [], None),                # cmp al, 3; sete cl: no truth value
    ("rax", 1, [], ["compared"], [{"lua_type": "boolean"}], None),
    ("rax", 1, [], ["condition"], [], "bool"),                   # test al, al; je
    ("rax", 4, [], ["compared"], [], None),                      # cmp eax, 5; je: no sign
    ("rax", 1, ["zext"], ["compared signed"], [], "uint8"),      # movzx eax, al; cmp eax, ecx; jl: promoted
    ("rax", 1, ["zext"], ["compared"], [], "uint8"),             # movzx eax, al; cmp eax, 0xff; je
    ("rax", 2, ["sext"], ["compared unsigned"], [], "int16"),    # movsx eax, ax; cmp eax, ecx; jb
    ("rax", 1, ["zext"], ["condition"], [], "bool"),             # movzx eax, al; test eax, eax: a truth value
    ("rax", 4, ["sext"], ["passed"], [], "int32"),               # movsxd rdx, eax; call f
    ("rax", 1, ["sext"], ["stored"], [], "int8"),
    ("rax", 8, ["sext"], ["stored"], [], None),
    ("rax", 4, ["zext"], ["stored"], [], None),                  # with zeros: as any move of its half is
    ("rax", 4, ["sext"], ["compared unsigned"], [], "int32"),    # movsxd rcx, eax; cmp rcx, 5; ja: a range check
    ("rax", 4, ["zext", "i2f"], [], [], "uint32"),               # mov eax, eax; cvtsi2ss xmm0, rax
    ("rax", 8, [], ["dereferenced"], [], "void*"),               # mov ecx, [rax + 0x10]
    ("rax", 4, [], ["dereferenced"], [], None),
    ("rax", 8, [], ["compared unsigned", "dereferenced"], [], "void*"),     # cmp rdi, rax; jb: two addresses
    ("rax", 8, [], ["compared signed", "dereferenced"], [], None),          # a sign: no address, no number
])
def test_c_types(reg, width, conv, uses, pushes, want):
    evidence = [(u, width, tuple(conv), None) for u in uses] + \
        [({"pushed": p.get("lua_type")}, width, tuple(conv), p) for p in pushes]
    evidence = evidence or [("stored", width, tuple(conv), None)]
    assert returns.c_type(reg, evidence) == want


def test_a_sign_a_use_shows():
    """Widened by its sign it is signed, whatever a range check beside it asks, unless it is widened with zeros too; and converted both ways it is neither."""
    signed, plain, zeros = ("computed", 4, ("sext",), None), ("compared unsigned", 4, (), None), ("computed", 4, ("zext",), None)
    assert returns.c_type("rax", [signed, plain]) == "int32" and returns.c_type("rax", [plain]) == "uint32"
    assert returns.c_type("rax", [signed, zeros]) is None and returns.c_type("rax", [signed, zeros, plain]) == "uint32"
    whole, half = ("converted", 4, ("i2f",), None), ("converted", 4, ("zext", "i2f"), None)
    assert returns.c_type("rax", [whole]) == "int32" and returns.c_type("rax", [half]) == "uint32" and returns.c_type("rax", [whole, half]) is None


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


class Side:
    """A stand-in for arguments.CallerAndCallee: other sites' evidence and the callee's values."""

    def __init__(self, sites=(), n=0, values=(), widest=None):
        self.ev, self.n, self.values, self.widest, self.asked = list(sites), n, list(values), widest, []

    def sites(self, target, reg):
        self.asked.append(("sites", target, reg))
        return self.ev, self.n, self.widest

    def callee(self, target):
        self.asked.append(("callee", target))
        return self.values


def test_the_other_side_of_a_call():
    """A direct call whose type the handler's own uses leave open takes its other call sites' uses
    (a compare branched on signed: an int32), then what the callee returns (only 0 and 1)."""
    ret_uses = {(("call", "0x10"), "rax"): {("condition", 4, ())}}
    side = Side([("compared signed", 4, (), None)], 3, widest=4)
    got, = returns.returns_json([], ret_uses, {}, extra=side)
    assert (got["c_type"], got["proof"]) == ("int32", "its uses here and at its 3 call sites in the exe")
    assert side.asked == [("sites", ("call", "0x10"), "rax")]         # an int32 asks nothing of the callee
    # read as wide as the widest reading site: other sites test one byte, the handler four (as
    # IsDayTime tests 0x43CE3C's eax), so no bool
    got, = returns.returns_json([], ret_uses, {}, extra=Side([("condition", 1, (), None)], 2, widest=1))
    assert got["c_type"] is None and "proof" not in got
    side = Side([("condition", 4, (), None)], 2, [("rax", "const:0", 4), ("rax", "const:1", 4)])
    got, = returns.returns_json([], ret_uses, {}, extra=side)
    assert (got["c_type"], got["proof"]) == ("int32", "its uses here, and the callee returns only 0 and 1")
    got, = returns.returns_json([], ret_uses, {})
    assert got["c_type"] is None and "proof" not in got
    slot = {(("slot", 3), "rax"): {("condition", 4, ())}}          # through a table: no other side
    side = Side([("compared signed", 4, (), None)], 3)
    got, = returns.returns_json([], slot, {}, extra=side)
    assert got["c_type"] is None and side.asked == []


def test_where_an_addr_value_lies():
    """A frame area's value keeps where it lies (from rsp at entry), so a push of the area can be
    tied to the call handed its address (roadmap 1.7: a list the function fills)."""
    assert returns.value_json(("addr", -0x48)) == {"from": "addr", "frame": "-0x48"}
    assert returns.value_json(("addr", 0x20)) == {"from": "addr", "frame": "0x20"}


def test_a_result_its_caller_does_not_use():
    """returns.unused_result (roadmap 1.7): a result the handler ignores takes the type its other
    call sites' uses prove (a compare branched on signed: an int32), with what the function
    returns where they read one byte (only 0 and 1: a bool); a site reading it wider than the
    byte proves no bool, and nothing to go on proves nothing."""
    t = ("call", "0x10")
    assert returns.unused_result(t, "rax", Side([("compared signed", 4, (), None)], 3, widest=4)) == \
        ("int32", "its uses at its 3 call sites in the exe")
    truth = [("rax", "truth", 1)]
    assert returns.unused_result(t, "rax", Side([("condition", 1, (), None)], 2, truth, widest=1)) == \
        ("bool", "its uses at its 2 call sites in the exe, and it returns only 0 and 1")
    assert returns.unused_result(t, "rax", Side([("passed", 1, (), None)], 2, truth, widest=1)) == \
        ("bool", "its 2 call sites in the exe read 1 byte of it, and it returns only 0 and 1")
    assert returns.unused_result(t, "rax", Side([], 4, truth)) == (None, "none of its 4 call sites in the exe reads it")
    assert returns.unused_result(t, "rax", Side([("condition", 1, (), None)], 2, [("rax", "const:2", 1)], widest=1)) \
        == (None, "its uses at its 2 call sites in the exe prove no type")                # 2 is no bool


def test_each_callee_is_read_once():
    """arguments.CallerAndCallee: a callee's other call sites and its returns, each read once; the
    values only when known on every path (all the callee returns)."""
    import types
    from sdkgen.arguments import CallerAndCallee
    asked = []
    calls = types.SimpleNamespace(evidence=lambda f, reg: asked.append(("sites", f, reg))
                                  or ([("stored", 4, (), None)], 2, 4))
    rets = types.SimpleNamespace(of=lambda f: asked.append(("returns", f)) or
                                 {"values": [("rax", "truth", 1)], "complete": f != 0x20})
    side = CallerAndCallee(calls, rets)
    for _ in range(2):
        assert side.sites(("call", "0x10"), "rax") == ([("stored", 4, (), None)], 2, 4)
        assert side.callee(("call", "0x10")) == [("rax", "truth", 1)]
        assert side.callee(("call", "0x20")) == []                  # not known on every path
    assert asked == [("sites", 0x10, "rax"), ("returns", 0x10), ("returns", 0x20)]


def test_a_bool_by_its_callee():
    """A byte the handler tests is a bool by its uses; the callee returning only 0 and 1 proves it
    one, and returning another constant in that byte proves it none (roadmap 1.4's limit)."""
    ret_uses = {(("call", "0x10"), "rax"): {("condition", 1, ())}}
    got, = returns.returns_json([], ret_uses, {}, extra=Side(values=[("rax", "truth", 1), ("rax", "const:0", 4)]))
    assert (got["c_type"], got["proof"]) == ("bool", "its uses, and the callee returns only 0 and 1")
    got, = returns.returns_json([], ret_uses, {}, extra=Side(values=[("rax", "const:0", 4), ("rax", "const:2", 4)]))
    assert got["c_type"] is None and got["not_bool"] == "the callee returns 2 in that byte" and "proof" not in got
    got, = returns.returns_json([], ret_uses, {}, extra=Side(values=[("rax", "const:256", 4), ("rax", "truth", 1)]))
    assert (got["c_type"], got["proof"]) == ("bool", "its uses, and the callee returns only 0 and 1")   # al is 0
    got, = returns.returns_json([], ret_uses, {}, extra=Side(values=[("rax", "const:-1", 4)]))
    assert got["c_type"] is None and got["not_bool"] == "the callee returns -1 in that byte"
    got, = returns.returns_json([], ret_uses, {}, extra=Side(values=[("rax", "load", 1)]))   # a member byte
    assert got["c_type"] == "bool" and "proof" not in got and "not_bool" not in got
    got, = returns.returns_json([], ret_uses, {}, extra=Side())    # not known on every path
    assert got["c_type"] == "bool" and "proof" not in got
    # another call site reads four bytes of it: no bool, whatever the callee returns
    got, = returns.returns_json([], ret_uses, {}, extra=Side(widest=4, values=[("rax", "truth", 4)]))
    assert got["c_type"] is None and got["not_bool"] == "its other call sites read 4 bytes of it"


def test_what_a_callee_returns_proves():
    """Only 0 and 1 in the bytes the callers read, each value written at least that wide."""
    truth = [("rax", "truth", 1), ("rax", "const:0", 4)]
    assert returns.callee_type("rax", 1, truth) == "bool"
    assert returns.callee_type("rax", 4, truth) is None                     # setne al: eax's other bytes
    assert returns.callee_type("rax", 4, [("rax", "truth", 4), ("rax", "const:1", 4)]) == "int32"   # over a zero
    assert returns.callee_type("rax", 1, [("rax", "const:256", 4)]) == "bool"                       # al is 0
    assert returns.callee_type("rax", 4, [("rax", "const:256", 4)]) is None
    assert returns.callee_type("rax", 8, truth) is None
    assert returns.callee_type("rax", 4, truth + [("rax", "load", 4)]) is None     # a value read from memory
    assert returns.callee_type("rax", 4, [("rax", "const:2", 4)]) is None
    assert returns.callee_type("xmm0", 4, truth) is None and returns.callee_type("rax", 4, []) is None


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
    # read through argument 1's table on the path that names it (a result carrying the argument),
    # and read through as an address (argvalues.address_use)
    assert [e["uses"] for e in row["returns"]] == [
        ["condition", "stored", {"pushed": "boolean"}],
        ["condition", "dereferenced", {"passed": {"kind": "call", "function": "0xe7c5c0"}, "position": 1}],
        ["condition", {"passed": {"kind": "call", "function": "0xe7c5c0"}, "position": 1}]]
    assert row["returns"][2]["call"] == {"kind": "table", "owner": {"of": "arg", "arg": 1}, "slot": 1,
                                         "function": None, "in_loop": False}


def test_the_singletons_object_slots(steam_flow):
    """Slot 13 of 0x26FF058 returns the object a name names (or null after the cast); the Create
    body makes its object with slot 14. A null object is pushed as AINavMeshObstacle's where the
    body is given the class's name (0x5013FD, with the caller's constants), and with no class where
    a callee is given the name slot 14's call left in a frame area (0x501BEC in 0x501B64)."""
    got = _returns(steam_flow.flow("System:DEBUG_GetNPC"))
    assert [(c["slot"], c["function"], conv, ct) for c, _r, _w, conv, ct in got] == \
        [(13, "0x2f9fb4", ["or null"], "BaseClass*")]
    row = steam_flow.flow("AINavMeshObstacle:Create")
    pushes = _pushes(row)
    assert [(by, lt, f, src["slot"] if isinstance(src, dict) else src) for by, lt, f, src, _w, _c in pushes] == \
        [("0x4079fc", "userdata", "call", 14), ("0x4079fc", "userdata", "constant", 0),
         ("0x4079fc", "userdata", "constant", 0)]
    assert sorted((p["value"]["from"], p.get("class") or "") for p in row["results"][0]["pushes"]) == \
        [("call", ""), ("constant", ""), ("constant", "AINavMeshObstacle")]
    # the function in slot 14 is named on every path, though the call passes no Lua argument
    assert [src["function"] for _by, _lt, f, src, _w, _c in pushes if f == "call"] == ["0x502034"]
    # 0x188C80 computes from argument 2 (a call's result that carries it) and its byte is tested
    assert ({"kind": "call", "function": "0x188c80"}, "rax", 1, [], "bool") in \
        _returns(steam_flow.flow("AINavMeshObstacle:Create"))


def test_a_cast_pushes_self_or_the_class_none(steam_flow):
    """A cast pushes self as the class's object, or the None of the metatable the registry holds
    under the class's name, or GameBase's where the reader falls back to it (registry.py types
    them: tests/test_registry.py)."""
    row = steam_flow.flow("AINavMeshObstacle:Cast")
    pushes = row["results"][0]["pushes"]
    assert sorted(p["by"] for p in pushes) == ["0x4fdf5c", "table read", "table read"]
    obj = next(p for p in pushes if p["by"] == "0x4fdf5c")
    assert (obj["class"], obj["value"]) == ("AINavMeshObstacle", {"from": "self"})
    reads = [p for p in pushes if p["by"] == "table read"]
    assert [[k.get("names") for k in r["key"]] for r in reads] == [[["None"]], [["None"]]]
    assert sorted((t["table"][0]["by"], t["key"][0]["names"][0]) for r in reads for t in r["table"]) == \
        [("registry", "AINavMeshObstacle"), ("registry", "GameBase")]


def test_what_a_compare_and_an_address_prove(steam_flow):
    """On the handler's side, what each compare asks (argvalues.compare_use) and an address read
    through: lua_type's result tested and branched on its sign is an int32 (WBEventSystem:Add); a
    result compared and branched on unsigned a uint32 (System:ClearCustomGPSPath); a result read
    through an address a void* (ParticleSurface:Create's 0x1034540); a byte widened with movzx and
    compared with other values a uint8, no bool (CPlayerObj:OnNPCReleasedFromCage)."""
    def call(name, fn):
        e, = [e for e in steam_flow.flow(name)["returns"] if e["call"] == {"kind": "call", "function": fn}]
        return e["uses"], e["width"], e["c_type"]
    assert call("WBEventSystem:Add", "0x115f8bc") == (["condition signed"], 4, "int32")
    assert call("System:ClearCustomGPSPath", "0x182e80c") == (["compared unsigned", "condition"], 4, "uint32")
    assert call("ParticleSurface:Create", "0x1034540") == (["dereferenced"], 8, "void*")
    assert _returns(steam_flow.flow("CPlayerObj:OnNPCReleasedFromCage"), "fields") == \
        [({"kind": "field", "owner": "arg1", "offset": "0x3880"}, "mem", 1, ["zext"], "uint8")]
    assert steam_flow.flow("CPlayerObj:OnNPCReleasedFromCage")["fields"][0]["uses"] == ["compared signed", "compared"]


def test_the_other_side_in_the_exe(steam_flow):
    """A direct call's other side on the Steam exe (arguments.CallerAndCallee): Lua's type test
    (lua_type through its thunk 0x115F8BC) is an int32 by the compares at its 7 call sites; the
    table-or-struct predicate 0x564C90 returns only 0 and 1 in eax, an int32 its callers test at
    four bytes; CCharacter:IsDead's 0x190F1C returns only 0 and 1 in al, a bool by its uses that the
    callee proves one."""
    def got(name, fn):
        e, = [e for e in steam_flow.flow(name)["returns"] if e["call"] == {"kind": "call", "function": fn}]
        return e["c_type"], e.get("proof")
    assert got("AINavMeshObstacle:Serialize", "0x115f8bc") == ("int32", "its uses here and at its 7 call sites in the exe")
    assert got("AINavMeshObstacle:Create", "0x564c90") == ("int32", "its uses here, and the callee returns only 0 and 1")
    assert got("CCharacter:IsDead", "0x190f1c") == ("bool", "its uses, and the callee returns only 0 and 1")
    assert {v[1] for v in steam_flow.side.callee(("call", "0x564c90"))} <= {"truth", "const:0", "const:1"}


def test_strings_lists_and_members(steam_flow):
    """GameBase:GetName pushes 0x1152388's name, or a constant string for no self, through
    lua_pushstring (nil for a null pointer) into lua_pushlstring: the text in rdx is the value. A
    string handed to a registry lookup is the key, not a result."""
    row = steam_flow.flow("GameBase:GetName")
    assert [(by, lt, f, src) for by, lt, f, src, _w, _c in _pushes(row)] == \
        [("0x408300", "string", "call", {"kind": "call", "function": "0x1152388"}),
         ("0x408300", "string", "image", None), ("inline", "nil", None, None)]
    assert _returns(row) == [({"kind": "call", "function": "0x1152388"}, "rax", 8, [], "const char*")]
    # ParticleSurface's Cast (through 0xF76BC0) and Serialize hand the string "ParticleSurface" to an
    # inlined registry lookup, which leaves the class's metatable where the string was (argslots):
    # what they push is that metatable's None, never the string
    for member in ("Serialize", "Cast"):
        pushes = steam_flow.flow(f"ParticleSurface:{member}")["results"][0]["pushes"]
        assert not [p for p in pushes if p["by"] == "0x408300"]
        reads = [p for p in pushes if p["by"] == "table read"]
        assert reads and {n for p in reads for k in p["key"] for n in k["names"]} == {"None"}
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
    # the 116 results read from a class's None are typed by its registrations (registry.py)
    assert (c["handlers"], c["results"], c["typed"], c["dynamic"], c["valued"]) == (730, 730, 730, 0, 614)
    assert c["unknown"] == []
