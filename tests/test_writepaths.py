# SPDX-License-Identifier: MIT
"""What a method writes of its `this`, and what each written value is made from
(sdkgen/writepaths.py, roadmap 3.6), on hand-assembled functions checked against capstone first
(no exe needed)."""

import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.flowgraph import FlowGraph
from sdkgen.writepaths import WritePaths, one_field

BASE = 0x140000000
H = bytes.fromhex
(ONE, CONST, TWO, DERIVED, FLAG, BRANCH, UNKNOWN, INDEXED) = (0x1000, 0x1040, 0x1080, 0x10C0, 0x1100, 0x1140,
                                                               0x1180, 0x11C0)
(MEMBER, GLOBAL, ZERO, STACKP, HANDED, CALLEE, HELPER, CALLRES) = (0x1200, 0x1240, 0x1280, 0x12C0, 0x1300, 0x1340,
                                                                   0x1380, 0x13C0)
DIRTY, FLOAT, STRING, MEET = 0x1400, 0x1440, 0x1480, 0x14C0
LEAF, LEAFW, KEEPS, KEEPW = 0x1500, 0x1540, 0x1580, 0x15C0
BIT, SUM, THROUGH, PASSED, NEAR, GIVEN = 0x1600, 0x1640, 0x1680, 0x16C0, 0x1700, 0x1740


def rel(op, at, target, n=4):
    return op + (target - (at + len(op) + n)).to_bytes(n, "little", signed=True)


FUNCS = {
    ONE: H("895130" "c3"),                                             # mov [rcx+0x30], edx
    CONST: H("c6413001" "c3"),                                         # mov byte [rcx+0x30], 1
    TWO: H("895130" "c6414001" "c3"),                                  # ... and mov byte [rcx+0x40], 1
    DERIVED: H("8d4201" "894130" "c3"),                                # lea eax, [rdx+1]; mov [rcx+0x30], eax
    FLAG: H("84d2" "0f954130" "c3"),                                   # test dl, dl; setne byte [rcx+0x30]
    BRANCH: H("84d2" "7404" "c6413001" "c3"),                          # test dl, dl; je l; mov byte [..], 1; l: ret
    UNKNOWN: H("4c89d0" "895010" "c3"),                                # mov rax, r10; mov [rax+0x10], edx
    INDEXED: H("895cc110" "c3"),                                       # mov [rcx+rax*8+0x10], ebx
    MEMBER: H("488b4120" "895008" "c3"),                               # mov rax, [rcx+0x20]; mov [rax+8], edx
    GLOBAL: H("891500010000" "895130" "c3"),                           # mov [rip+0x100], edx; mov [rcx+0x30], edx
    ZERO: H("31d2" "895130" "c3"),                                     # xor edx, edx; mov [rcx+0x30], edx
    # sub rsp, 0x38; mov [rsp+0x20], rcx; call ONE; add rsp, 0x38; ret: this as a stack parameter
    STACKP: H("4883ec38" "48894c2420") + rel(H("e8"), STACKP + 9, ONE) + H("4883c438" "c3"),
    HANDED: H("488d5140") + rel(H("e9"), HANDED + 4, ONE),             # lea rdx, [rcx+0x40]; jmp ONE
    CALLEE: H("4883c140") + rel(H("e9"), CALLEE + 4, ONE),             # add rcx, 0x40; jmp ONE
    HELPER: H("89c8" "c3"),                                            # mov eax, ecx; ret
    # push rbx; sub rsp, 0x20; mov rbx, rcx; mov rcx, rdx; call HELPER; mov [rbx+0x30], eax;
    # add rsp, 0x20; pop rbx; ret
    CALLRES: H("53" "4883ec20" "4889cb" "4889d1") + rel(H("e8"), CALLRES + 11, HELPER)
    + H("894330" "4883c420" "5b" "c3"),
    # the same with rcx zeroed for the callee, the argument still in rdx: its result is made from
    # nothing (HELPER reads rcx only)
    DIRTY: H("53" "4883ec20" "4889cb" "31c9") + rel(H("e8"), DIRTY + 10, HELPER) + H("894330" "4883c420" "5b" "c3"),
    FLOAT: H("f30f114930" "c3"),                                       # movss [rcx+0x30], xmm1
    # lea rdi, [rcx+0x10]; xor eax, eax; mov ecx, 4; rep stosq; ret
    STRING: H("488d7910" "31c0" "b904000000" "f348ab" "c3"),
    # test r8, r8; je l; mov eax, edx; jmp m; l: xor eax, eax; jmp m; m: mov [rcx+0x30], eax; ret
    MEET: H("4d85c0" "7404" "89d0" "eb04" "31c0" "eb00" "894130" "c3"),
    # and dword [rcx+0x30], ~8; neg dl; sbb eax, eax; and eax, 8; or [rcx+0x30], eax; ret: one bit of
    # a flags word (GameBase::SetGore)
    BIT: H("836130f7" "f6da" "1bc0" "83e008" "094130" "c3"),
    SUM: H("015130" "c3"),                                             # add [rcx+0x30], edx
    # mov eax, [rcx+0x30]; and eax, ~8; or eax, edx; mov [rcx+0x30], eax: the same through a register
    THROUGH: H("8b4130" "83e0f7" "09d0" "894130" "c3"),
    # add edx, [rcx+0x70]; add rcx, 0x40; jmp ONE: what +0x70 held, stored back there by the callee
    PASSED: H("035170" "4883c140") + rel(H("e9"), PASSED + 7, ONE),
    NEAR: H("034134" "01d0" "894130" "c3"),                            # add eax, [rcx+0x34]; add eax, edx; mov [rcx+0x30], eax
    GIVEN: H("4883c140") + rel(H("e9"), GIVEN + 4, SUM),               # add rcx, 0x40; jmp SUM
    LEAF: H("c3"),                                                     # ret: leaves every register
    LEAFW: H("4531d2" "c3"),                                           # xor r10d, r10d; ret
    # mov r10, rcx; call LEAF; mov [r10+0x30], edx; ret: this kept in r10 across a call that leaves it
    # (Steam's Quest::SetCanAwardItems), and the same across one that writes r10
    KEEPS: H("4989ca") + rel(H("e8"), KEEPS + 3, LEAF) + H("41895230" "c3"),
    KEEPW: H("4989ca") + rel(H("e8"), KEEPW + 3, LEAFW) + H("41895230" "c3"),
}


def _image():
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    code = bytearray(0x1000)
    for at, body in FUNCS.items():
        code[at - 0x1000:at - 0x1000 + len(body)] = body

    def read(rva, n):
        return bytes(code[rva - 0x1000:rva - 0x1000 + n]) if 0x1000 <= rva < 0x2000 else b""

    def block(start):
        out = []
        for i in md.disasm(read(start, 0x60), BASE + start):
            out.append(i)
            if i.mnemonic in ("ret", "int3", "ud2") or i.mnemonic.startswith("j"):
                break
        return out

    ends = {f: f + len(b) for f, b in FUNCS.items()}

    def function_of(rva):
        f = max((f for f in FUNCS if f <= rva), default=None)
        return (f, ends[f]) if f is not None and rva < ends[f] else None
    pe = types.SimpleNamespace(image_base=BASE, read=read, function_of=function_of)
    reader = types.SimpleNamespace(pe=pe, _block=block, entries=set(FUNCS), sites={})
    reads = {HELPER: ["rcx"]}                           # what each callee reads (argcallees' param_reads)
    return WritePaths(reader, FlowGraph(reader), reads.get), md, read


def test_the_hand_assembled_code():
    _wp, md, read = _image()

    def text(at, n):
        return [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(read(at, n), BASE + at)]
    assert text(ONE, 4) == ["mov dword ptr [rcx + 0x30], edx", "ret"]
    assert text(TWO, 8) == ["mov dword ptr [rcx + 0x30], edx", "mov byte ptr [rcx + 0x40], 1", "ret"]
    assert text(DERIVED, 7) == ["lea eax, [rdx + 1]", "mov dword ptr [rcx + 0x30], eax", "ret"]
    assert text(FLAG, 7) == ["test dl, dl", "setne byte ptr [rcx + 0x30]", "ret"]
    assert text(BRANCH, 9) == ["test dl, dl", f"je {BASE + BRANCH + 8:#x}", "mov byte ptr [rcx + 0x30], 1", "ret"]
    assert text(UNKNOWN, 7) == ["mov rax, r10", "mov dword ptr [rax + 0x10], edx", "ret"]
    assert text(INDEXED, 5) == ["mov dword ptr [rcx + rax*8 + 0x10], ebx", "ret"]
    assert text(MEMBER, 8) == ["mov rax, qword ptr [rcx + 0x20]", "mov dword ptr [rax + 8], edx", "ret"]
    assert text(GLOBAL, 10) == ["mov dword ptr [rip + 0x100], edx", "mov dword ptr [rcx + 0x30], edx", "ret"]
    assert text(ZERO, 6) == ["xor edx, edx", "mov dword ptr [rcx + 0x30], edx", "ret"]
    assert text(STACKP, 19) == ["sub rsp, 0x38", "mov qword ptr [rsp + 0x20], rcx", f"call {BASE + ONE:#x}",
                                "add rsp, 0x38", "ret"]
    assert text(HANDED, 9) == ["lea rdx, [rcx + 0x40]", f"jmp {BASE + ONE:#x}"]
    assert text(CALLEE, 9) == ["add rcx, 0x40", f"jmp {BASE + ONE:#x}"]
    assert text(CALLRES, 25) == ["push rbx", "sub rsp, 0x20", "mov rbx, rcx", "mov rcx, rdx", f"call {BASE + HELPER:#x}",
                                 "mov dword ptr [rbx + 0x30], eax", "add rsp, 0x20", "pop rbx", "ret"]
    assert text(DIRTY, 24) == ["push rbx", "sub rsp, 0x20", "mov rbx, rcx", "xor ecx, ecx", f"call {BASE + HELPER:#x}",
                               "mov dword ptr [rbx + 0x30], eax", "add rsp, 0x20", "pop rbx", "ret"]
    assert text(FLOAT, 6) == ["movss dword ptr [rcx + 0x30], xmm1", "ret"]
    assert text(STRING, 15) == ["lea rdi, [rcx + 0x10]", "xor eax, eax", "mov ecx, 4", "rep stosq qword ptr [rdi], rax",
                                "ret"]
    assert text(MEET, 17) == ["test r8, r8", f"je {BASE + MEET + 9:#x}", "mov eax, edx", f"jmp {BASE + MEET + 13:#x}",
                              "xor eax, eax", f"jmp {BASE + MEET + 13:#x}", "mov dword ptr [rcx + 0x30], eax", "ret"]
    assert text(KEEPS, 13) == ["mov r10, rcx", f"call {BASE + LEAF:#x}", "mov dword ptr [r10 + 0x30], edx", "ret"]
    assert text(LEAFW, 4) == ["xor r10d, r10d", "ret"]
    assert text(BIT, 15) == ["and dword ptr [rcx + 0x30], 0xfffffff7", "neg dl", "sbb eax, eax", "and eax, 8",
                             "or dword ptr [rcx + 0x30], eax", "ret"]
    assert text(SUM, 4) == ["add dword ptr [rcx + 0x30], edx", "ret"]
    assert text(THROUGH, 12) == ["mov eax, dword ptr [rcx + 0x30]", "and eax, 0xfffffff7", "or eax, edx",
                                 "mov dword ptr [rcx + 0x30], eax", "ret"]
    assert text(PASSED, 12) == ["add edx, dword ptr [rcx + 0x70]", "add rcx, 0x40", f"jmp {BASE + ONE:#x}"]
    assert text(NEAR, 9) == ["add eax, dword ptr [rcx + 0x34]", "add eax, edx", "mov dword ptr [rcx + 0x30], eax", "ret"]
    assert text(GIVEN, 9) == ["add rcx, 0x40", f"jmp {BASE + SUM:#x}"]


def test_what_a_method_writes_of_its_this():
    """Each write at a path from this, as wide as it is, with the parameters its value is made
    from: the argument itself, a value computed from it (lea), its truth (setne), a call's result
    given it; a constant, a zeroed register or a constant stored on a branch it chooses is made
    from nothing; a write into a member's object keeps its path, one into a global is none; a
    callee handed this + 0x40 in rcx writes there; a call's result is made from what the callee
    reads (HELPER reads rcx: nothing of the argument still in rdx where rcx is zeroed); a float
    stored with movss is f32."""
    wp, _md, _read = _image()
    rdx = frozenset({"rdx"})
    assert wp.writes(ONE) == [((0x30,), "i32", rdx)]
    assert wp.writes(CONST) == [((0x30,), "i8", frozenset())]
    assert wp.writes(TWO) == [((0x30,), "i32", rdx), ((0x40,), "i8", frozenset())]
    assert wp.writes(DERIVED) == [((0x30,), "i32", rdx)]
    assert wp.writes(FLAG) == [((0x30,), "i8", rdx)]
    assert wp.writes(BRANCH) == [((0x30,), "i8", frozenset())]
    assert wp.writes(MEMBER) == [((0x20, 8), "i32", rdx)]
    assert wp.writes(GLOBAL) == [((0x30,), "i32", rdx)]
    assert wp.writes(ZERO) == [((0x30,), "i32", frozenset())]
    assert wp.writes(CALLEE) == [((0x70,), "i32", rdx)]
    assert wp.writes(CALLRES) == [((0x30,), "i32", rdx)]
    assert wp.writes(DIRTY) == [((0x30,), "i32", frozenset())]
    assert wp.writes(FLOAT) == [((0x30,), "f32", frozenset({"xmm1"}))]
    # made from the argument on one path into the store, from nothing on the other: made from it
    assert wp.writes(MEET) == [((0x30,), "i32", rdx)]
    # this and the argument kept in r10 and rdx across a call that leaves them (registers.clobbers)
    assert wp.writes(KEEPS) == [((0x30,), "i32", rdx)]


def test_writes_not_known():
    """A write through a pointer the walk does not know, an indexed one or a string store through
    this, and this handed as a stack parameter or in another register than rcx: any field could be
    written."""
    wp, _md, _read = _image()
    assert [wp.writes(f) for f in (UNKNOWN, INDEXED, STRING, STACKP, HANDED)] == [None] * 5
    assert wp.writes(KEEPW) is None                     # r10 written by the callee: not this any more


def test_the_one_field_a_setter_writes():
    """The one field of this a method writes, one of its writes storing a value made from the
    parameter asked for; a constant only, two fields, or a member's object's field names none."""
    wp, _md, _read = _image()
    assert [one_field(wp.writes(f), "rdx") for f in (ONE, DERIVED, FLAG, CALLRES, CALLEE)] == \
        [(0x30, "i32"), (0x30, "i32"), (0x30, "i8"), (0x30, "i32"), (0x70, "i32")]
    assert [one_field(wp.writes(f), "rdx") for f in (CONST, TWO, MEMBER, BRANCH, ZERO, UNKNOWN, DIRTY)] == [None] * 7
    # one bit of a word, or a sum, is not the field's value; what another field held is (NEAR)
    assert [one_field(wp.writes(f), "rdx") for f in (BIT, SUM, THROUGH, PASSED, GIVEN)] == [None] * 5
    assert one_field(wp.writes(NEAR), "rdx") == (0x30, "i32")
    assert wp.writes(BIT) == [((0x30,), "i32", frozenset({"old"})), ((0x30,), "i32", frozenset({"old", "rdx"}))]
    assert wp.writes(THROUGH) == [((0x30,), "i32", frozenset({"old", "rdx"}))]
    assert wp.writes(PASSED) == wp.writes(GIVEN) == [((0x70,), "i32", frozenset({"old", "rdx"}))]
    assert wp.writes(NEAR) == [((0x30,), "i32", frozenset({"rdx"}))]
    assert one_field(wp.writes(ONE), "r8") is None and one_field(wp.writes(FLOAT), "xmm1") == (0x30, "f32")
