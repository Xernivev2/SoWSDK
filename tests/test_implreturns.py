# SPDX-License-Identifier: MIT
"""What a function returns, read from its own code (sdkgen/implreturns.py).

Without an exe: each rule on hand-assembled functions, checked against capstone first.
"""

import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.implreturns import Returns

BASE = 0x140000000
MD = Cs(CS_ARCH_X86, CS_MODE_64)
MD.detail = True
H = bytes.fromhex
(SETTER, SETNE, LOAD, FLOAT, TAIL, CALL_CONST, KEPT, PASSED, USED, BRANCHES, CRASH, TWO, VTAIL, VCALL, ZREAD,
 CALLED, XZERO, AH, NOTHING, ORNEG, VLOOP, LOOP, PASSF, INSIDE, COPIED, IMAGE, ITSELF, ARITH, FRAME, GONE,
 LEA32) = (0x1000, 0x1100, 0x1200, 0x1300, 0x1400, 0x1500,
                                                          0x1600, 0x1700, 0x1800, 0x1900, 0x1A00, 0x1B00,
                                                          0x1C00, 0x1D00, 0x1E00, 0x1F00, 0x2000, 0x2100,
                                                          0x2200, 0x2300, 0x2400, 0x2500, 0x2600,
                                                          0x2700, 0x2800, 0x2900, 0x2A00, 0x2B00, 0x2C00,
                                                          0x2D00, 0x2E00)


def rel(op, at, target):
    return op + (target - (at + len(op) + 4)).to_bytes(4, "little", signed=True)


FUNCS = {
    SETTER: H("885110" "c3"),                                   # mov [rcx + 0x10], dl; ret
    SETNE: H("83791000" "0f95c0" "c3"),                         # cmp dword [rcx + 0x10], 0; setne al; ret
    LOAD: H("8b4110" "c3"),                                     # mov eax, [rcx + 0x10]; ret
    FLOAT: H("f30f104110" "c3"),                                # movss xmm0, [rcx + 0x10]; ret
    TAIL: rel(H("e9"), TAIL, SETTER),                           # jmp SETTER
    # sub rsp, 0x28; call SETTER; mov al, 1; add rsp, 0x28; ret
    CALL_CONST: H("4883ec28") + rel(H("e8"), CALL_CONST + 4, SETTER) + H("b001" "4883c428" "c3"),
    # mov eax, 1; call SETTER (it writes neither register); ret
    KEPT: H("b801000000") + rel(H("e8"), KEPT + 5, SETTER) + H("c3"),
    PASSED: rel(H("e8"), PASSED, LOAD) + H("c3"),               # call LOAD; ret
    USED: H("8b01" "85c0" "c3"),                                # mov eax, [rcx]; test eax, eax; ret
    # test ecx, ecx; je +3; mov al, 1; ret; xor eax, eax; ret
    BRANCHES: H("85c9" "7403" "b001" "c3" "31c0" "c3"),
    CRASH: H("c7042500000000" "00000000"),                      # mov dword [0], 0 (no return)
    TWO: H("8b4110" "f30f104110" "c3"),                         # rax and xmm0 both written
    VTAIL: H("488b01" "ff6010"),                                # mov rax, [rcx]; jmp [rax + 0x10]: slot 2
    # mov rbx, rcx; mov rax, [rbx]; call [rax + 0x18] (slot 3); ret
    VCALL: H("4889cb" "488b03" "ff5018" "c3"),
    # xor eax, eax; cmp byte [rcx + 0x10], al; jne +1; ret; mov eax, 1; ret (the zero is read, and returned)
    ZREAD: H("31c0" "384110" "7501" "c3" "b801000000" "c3"),
    # call ZREAD; test al, al; je +1; ret; sete al; ret
    CALLED: rel(H("e8"), 0x1F00, 0x1E00) + H("84c0" "7401" "c3" "0f94c0" "c3"),
    # xor eax, eax; cmp dword [rcx + 0x10], 1; sete al; ret: a truth value as wide as the zero below it
    XZERO: H("31c0" "83791001" "0f94c0" "c3"),
    AH: H("b401" "c3"),                                         # mov ah, 1; ret: nothing in al
    # test ecx, ecx; je +6; mov eax, 1; ret; ret: one path returns 1, the other nothing
    NOTHING: H("85c9" "7406" "b801000000" "c3" "c3"),
    ORNEG: H("83c8ff" "c3"),                                    # or eax, -1; ret
    # mov eax, 1; L: call SETTER; dec ecx; jne L; ret: SETTER writes neither register, on every pass
    VLOOP: H("b801000000") + rel(H("e8"), VLOOP + 5, SETTER) + H("ffc9" "75f7" "c3"),
    # mov eax, 1; L: call LOAD; dec ecx; jne L; ret: each pass a call that returns a value
    LOOP: H("b801000000") + rel(H("e8"), LOOP + 5, LOAD) + H("ffc9" "75f7" "c3"),
    PASSF: rel(H("e8"), PASSF, FLOAT) + H("c3"),                # call FLOAT; ret
    INSIDE: H("488d4140" "c3"),                                 # lea rax, [rcx + 0x40]; ret: a place in its object
    COPIED: H("4989c8" "498d4008" "c3"),                        # mov r8, rcx; lea rax, [r8 + 8]; ret
    IMAGE: H("488d0500100000" "c3"),                            # lea rax, [rip + 0x1000]; ret: a place in the image
    ITSELF: H("488d01" "c3"),                                   # lea rax, [rcx]; ret
    ARITH: H("488d4491 40" "c3"),                               # lea rax, [rcx + rdx*4 + 0x40]; ret
    FRAME: H("488d442408" "c3"),                                # lea rax, [rsp + 8]; ret
    GONE: H("488b4908" "488d4110" "c3"),                        # mov rcx, [rcx + 8]; lea rax, [rcx + 0x10]; ret
    LEA32: H("8d4140" "c3"),                                    # lea eax, [rcx + 0x40]; ret: a number
}
ENDS = {SETTER: 4, SETNE: 8, LOAD: 4, FLOAT: 6, TAIL: 5, CALL_CONST: 0x13, KEPT: 0xB, PASSED: 6, USED: 5,
        BRANCHES: 0xA, CRASH: 0xB, TWO: 9, VTAIL: 6, VCALL: 0xA, ZREAD: 0xE, CALLED: 0xF, XZERO: 0xA, AH: 3,
        NOTHING: 0xB, ORNEG: 4, VLOOP: 0xF, LOOP: 0xF, PASSF: 6, INSIDE: 5, COPIED: 8, IMAGE: 8, ITSELF: 4,
        ARITH: 6, FRAME: 6, GONE: 9, LEA32: 4}


def _returns(this_impls=None):
    ins = {}
    for at, code in FUNCS.items():
        for i in MD.disasm(code, BASE + at):
            ins[i.address - BASE] = i

    def block(start):
        out, a = [], start
        while a in ins:
            out.append(ins[a])
            if ins[a].mnemonic == "ret" or ins[a].mnemonic.startswith("j"):
                break
            a += ins[a].size
        return out

    def primary(fn):
        return max(f for f in FUNCS if f <= fn)
    pe = types.SimpleNamespace(image_base=BASE, is_exec=lambda rva: 0x1000 <= rva < 0x2F00)
    reader = types.SimpleNamespace(_block=block, pe=pe)
    fg = types.SimpleNamespace(primary=primary, local=lambda t, p: p <= t < p + ENDS[p])
    return Returns(reader, fg, this_impls), ins


def test_the_hand_assembled_code():
    _r, ins = _returns()
    text = {a - 0: f"{i.mnemonic} {i.op_str}".strip() for a, i in ins.items()}
    assert [text[a] for a in (SETNE, SETNE + 4, SETNE + 7)] == ["cmp dword ptr [rcx + 0x10], 0", "setne al", "ret"]
    assert text[FLOAT] == "movss xmm0, dword ptr [rcx + 0x10]" and text[TAIL] == f"jmp {BASE + SETTER:#x}"
    assert [text[a] for a in (BRANCHES, BRANCHES + 2, BRANCHES + 4, BRANCHES + 7)] == \
        ["test ecx, ecx", f"je {BASE + BRANCHES + 7:#x}", "mov al, 1", "xor eax, eax"]
    assert text[CRASH] == "mov dword ptr [0], 0"
    assert [text[a] for a in (XZERO, XZERO + 2, XZERO + 6, AH)] == \
        ["xor eax, eax", "cmp dword ptr [rcx + 0x10], 1", "sete al", "mov ah, 1"]
    assert [text[a] for a in (ORNEG, LOOP + 5, LOOP + 0xA, LOOP + 0xC)] == \
        ["or eax, 0xffffffff", f"call {BASE + LOAD:#x}", "dec ecx", f"jne {BASE + LOOP + 5:#x}"]


def test_what_each_function_returns():
    r, _ins = _returns()
    assert r.of(SETTER)["kind"] == "void" and r.of(TAIL)["kind"] == "void"
    assert (r.of(SETNE)["kind"], r.of(SETNE)["values"]) == ("value", [("rax", "truth", 1)])
    assert r.of(LOAD)["values"] == [("rax", "load", 4)] and r.of(FLOAT)["values"] == [("xmm0", "float", 4)]
    assert r.of(CALL_CONST)["values"] == [("rax", "const:1", 1)]
    assert r.of(KEPT)["values"] == [("rax", "const:1", 4)]          # SETTER writes neither register
    assert r.of(BRANCHES)["values"] == [("rax", "const:0", 4), ("rax", "const:1", 1)]
    assert r.of(XZERO)["values"] == [("rax", "truth", 4)] and r.of(AH)["values"] == [("rax", "computed", 2)]
    assert all(r.of(f)["complete"] for f in (SETNE, LOAD, BRANCHES, XZERO, SETTER))
    assert r.of(ORNEG)["values"] == [("rax", "const:-1", 4)]
    assert (r.of(VLOOP)["kind"], r.of(VLOOP)["values"]) == ("value", [("rax", "const:1", 4)])


def test_an_address_a_function_returns():
    """An address in its own object (through a copy of `this` too) or in the image is told from any other
    `lea`: its object's own, one with an index, the frame's, one in what a member points to, a number."""
    r, ins = _returns()
    text = {a: f"{i.mnemonic} {i.op_str}" for a, i in ins.items()}
    assert (text[INSIDE], text[COPIED + 3], text[IMAGE]) == \
        ("lea rax, [rcx + 0x40]", "lea rax, [r8 + 8]", "lea rax, [rip + 0x1000]")
    assert (text[ITSELF], text[ARITH], text[FRAME], text[GONE + 4], text[LEA32]) == \
        ("lea rax, [rcx]", "lea rax, [rcx + rdx*4 + 0x40]", "lea rax, [rsp + 8]", "lea rax, [rcx + 0x10]",
         "lea eax, [rcx + 0x40]")
    assert r.of(INSIDE)["values"] == r.of(COPIED)["values"] == [("rax", "member", 8)]
    assert r.of(IMAGE)["values"] == [("rax", "static", 8)]
    for f in (ITSELF, ARITH, FRAME, GONE):
        assert r.of(f)["values"] == [("rax", "addr", 8)], f"{f:#x}"
    assert r.of(LEA32)["values"] == [("rax", "addr", 4)]


def test_a_loop_of_calls_ends():
    """A loop whose every pass calls a function that returns a value: the definitions behind a
    register's last one are cut after CHAIN calls, so the walk ends within its budget (the value
    is the callee's: no path writes one only for the return)."""
    r, _ins = _returns()
    got = r.of(LOOP)
    assert (got["kind"], got["values"]) == ("unknown", [("rax", "load", 4)])
    assert "no path writes a value only for the return" in got["why"]


def test_a_call_through_this_table():
    """A jump or a call through `this`'s own table reaches that slot's functions in the tables that
    hold the function read: what they return, all of them."""
    impls = {VTAIL: {2: {SETTER}}, VCALL: {3: {SETTER}}}
    r, ins = _returns(lambda fn, slot: impls.get(fn, {}).get(slot))
    assert [f"{ins[a].mnemonic} {ins[a].op_str}" for a in (VTAIL + 3, VCALL + 6)] == \
        ["jmp qword ptr [rax + 0x10]", "call qword ptr [rax + 0x18]"]
    assert r.of(VTAIL)["kind"] == "void" and r.of(VCALL)["kind"] == "void"
    impls[VTAIL] = {2: {SETTER, LOAD}}                          # one of them returns a value
    r, _ins = _returns(lambda fn, slot: impls.get(fn, {}).get(slot))
    assert r.of(VTAIL)["kind"] == "unknown"
    r, _ins = _returns()                                         # no table read: not known
    assert r.of(VTAIL)["kind"] == "unknown" and "slot 0x2 of this" in r.of(VTAIL)["why"]


def test_a_value_read_before_its_return():
    """MSVC zeroes eax, compares with al and returns it: a constant read is still the constant; one
    path's own write shows the function returns a value. A callee's value, tested, is returned as
    the callee's."""
    r, ins = _returns()
    assert [f"{ins[a].mnemonic} {ins[a].op_str}" for a in (ZREAD + 2, ZREAD + 5, CALLED + 7)] == \
        ["cmp byte ptr [rcx + 0x10], al", f"jne {BASE + ZREAD + 8:#x}", f"je {BASE + CALLED + 0xA:#x}"]
    assert (r.of(ZREAD)["kind"], r.of(ZREAD)["values"]) == ("value", [("rax", "const:0", 4), ("rax", "const:1", 4)])
    assert r.of(CALLED)["values"] == [("rax", "const:0", 4), ("rax", "const:1", 4), ("rax", "truth", 1)]


def test_what_a_function_does_not_tell():
    r, _ins = _returns()
    assert r.of(PASSED)["kind"] == "unknown" and "void function that ends in a call" in r.of(PASSED)["why"]
    # a callee that returns in xmm0 leaves rax as it was (and one that returns in rax leaves xmm0)
    got = r.of(PASSF)
    assert (got["values"], got["complete"]) == ([("xmm0", "float", 4)], True)
    assert "void function that ends in a call" in got["why"] and r.of(PASSED)["values"] == [("rax", "load", 4)]
    assert r.of(USED)["kind"] == "unknown" and "read before the return" in r.of(USED)["why"]
    assert r.of(CRASH)["kind"] == "unknown" and "never returns" in r.of(CRASH)["why"]
    assert r.of(TWO)["kind"] == "unknown" and "both hold a value" in r.of(TWO)["why"]
    # values beside a path that returns nothing: not all the function returns
    got = r.of(NOTHING)
    assert (got["kind"], got["values"], got["complete"]) == ("unknown", [("rax", "const:1", 4)], False)
    assert "returns nothing beside values" in got["why"]
    assert r.of(PASSED)["complete"] and not r.of(USED)["complete"] and not r.of(CRASH)["complete"]
