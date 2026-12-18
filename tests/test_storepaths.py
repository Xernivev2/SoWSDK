# SPDX-License-Identifier: MIT
"""Where a method stores its arguments, as paths from `this` (sdkgen/storepaths.py, roadmap 3.6),
on hand-assembled functions checked against capstone first (no exe needed)."""

import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.flowgraph import FlowGraph
from sdkgen.storepaths import StorePaths

BASE = 0x140000000
H = bytes.fromhex
(SETFLAG, SETSELF, SETFLOAT, SPILL, TWOFIELDS, ELSEWHERE, CALLER, INNER, INDIRECT, FIRSTARG,
 FRAMEP) = (0x1000, 0x1040, 0x1080, 0x10C0, 0x1100, 0x1140, 0x1180, 0x11C0, 0x1200, 0x1240, 0x1280)
RELOAD, TESTED, WIDEN, VIRTUAL, STACKPARAM = 0x12C0, 0x1300, 0x1340, 0x1380, 0x13C0
BYTECOPY, VECTOR, MEETS, CONVERTED, LEACOPY = 0x1400, 0x1440, 0x1480, 0x14C0, 0x1500


def rel(op, at, target, n=4):
    return op + (target - (at + len(op) + n)).to_bytes(n, "little", signed=True)


FUNCS = {
    # CCharacter::SetCanGainMenaceXP's shape: mov rax, [rcx+0x26a8]; test rax, rax; je out;
    # mov byte [rax+0x4a6], dl; out: ret
    SETFLAG: H("488b81a8260000" "4885c0" "7406" "8890a6040000" "c3"),
    SETSELF: H("889150010000" "c3"),                                   # mov byte [rcx+0x150], dl; ret
    SETFLOAT: H("f30f114920" "c3"),                                    # movss [rcx+0x20], xmm1; ret
    SPILL: H("4889542408" "48895130" "c3"),                            # mov [rsp+8], rdx; mov [rcx+0x30], rdx
    TWOFIELDS: H("885130" "885131" "c3"),                              # mov [rcx+0x30], dl; mov [rcx+0x31], dl
    ELSEWHERE: H("498b00" "48895008" "c3"),                            # mov rax, [r8]; mov [rax+8], rdx
    # mov rcx, [rcx+0x26a8]; jmp SETSELF: the callee's this is the member
    CALLER: H("488b89a8260000") + rel(H("e9"), CALLER + 7, SETSELF),
    INNER: H("4883c140") + rel(H("e9"), INNER + 4, SETSELF),           # add rcx, 0x40; jmp SETSELF
    INDIRECT: H("488b01" "ff5008" "c3"),                               # mov rax, [rcx]; call [rax+8]
    FIRSTARG: H("488bca" "31d2") + rel(H("e9"), FIRSTARG + 5, SETSELF),   # mov rcx, rdx; xor edx, edx; jmp
    # push rbp; mov rbp, rsp; mov [rbp+0x10], rdx; mov [rcx+0x40], dl; pop rbp; ret
    FRAMEP: H("55" "4889e5" "48895510" "885140" "5d" "c3"),
    # spilled, reloaded, stored: mov [rsp+0x10], rdx; xor edx, edx; mov rax, [rsp+0x10]; mov [rcx+0x40], rax
    RELOAD: H("4889542410" "31d2" "488b442410" "48894140" "c3"),
    # tested for zero, stored on both branches: mov [rcx+0x160], rdx; test rdx, rdx; je l; jmp l;
    # l: mov [rcx+0x168], rdx; ret
    TESTED: H("48899160010000" "4885d2" "7402" "eb00" "48899168010000" "c3"),
    WIDEN: H("0fb6c2" "884148" "c3"),                                  # movzx eax, dl; mov [rcx+0x48], al
    # handed to a virtual tail jump: mov [rcx+0x30], rdx; mov rcx, [rcx+0x40]; mov rax, [rcx];
    # jmp [rax+0x18]
    VIRTUAL: H("48895130" "488b4940" "488b01" "ff6018"),
    # a stack parameter: sub rsp, 0x38; mov [rsp+0x20], rdx; xor edx, edx; call SETSELF; add rsp, 0x38
    STACKPARAM: H("4883ec38" "4889542420" "31d2") + rel(H("e8"), STACKPARAM + 11, SETSELF) + H("4883c438" "c3"),
    BYTECOPY: H("88d0" "884130" "c3"),                                 # mov al, dl; mov [rcx+0x30], al
    # movd xmm0, edx; movd [rcx+0x40], xmm0; mov [rcx+0x30], edx: a copy it does not follow
    VECTOR: H("660f6ec2" "660f7e4140" "895130" "c3"),
    # held in rbx on one path only: test r8, r8; je l; mov rbx, rdx; jmp m; l: xor ebx, ebx; jmp m;
    # m: mov [rcx+0x30], rbx; ret
    MEETS: H("4d85c0" "7405" "488bda" "eb04" "31db" "eb00" "48895930" "c3"),
    CONVERTED: H("f30f2ac2" "f30f114130" "c3"),                        # cvtsi2ss xmm0, edx; movss [rcx+0x30], xmm0
    LEACOPY: H("488d02" "48894130" "c3"),                              # lea rax, [rdx]; mov [rcx+0x30], rax
}


def _image():
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    code = bytearray(0x2000)
    for at, body in FUNCS.items():
        code[at - 0x1000:at - 0x1000 + len(body)] = body

    def read(rva, n):
        return bytes(code[rva - 0x1000:rva - 0x1000 + n]) if 0x1000 <= rva < 0x3000 else b""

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
    return StorePaths(reader, FlowGraph(reader)), md, read


def test_the_hand_assembled_code():
    _sp, md, read = _image()

    def text(at, n):
        return [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(read(at, n), BASE + at)]
    assert text(SETFLAG, 0x13) == ["mov rax, qword ptr [rcx + 0x26a8]", "test rax, rax",
                                   f"je {BASE + SETFLAG + 0x12:#x}", "mov byte ptr [rax + 0x4a6], dl", "ret"]
    assert text(SETSELF, 7) == ["mov byte ptr [rcx + 0x150], dl", "ret"]
    assert text(SETFLOAT, 6) == ["movss dword ptr [rcx + 0x20], xmm1", "ret"]
    assert text(SPILL, 10) == ["mov qword ptr [rsp + 8], rdx", "mov qword ptr [rcx + 0x30], rdx", "ret"]
    assert text(ELSEWHERE, 8) == ["mov rax, qword ptr [r8]", "mov qword ptr [rax + 8], rdx", "ret"]
    assert text(CALLER, 12) == ["mov rcx, qword ptr [rcx + 0x26a8]", f"jmp {BASE + SETSELF:#x}"]
    assert text(INNER, 9) == ["add rcx, 0x40", f"jmp {BASE + SETSELF:#x}"]
    assert text(INDIRECT, 7) == ["mov rax, qword ptr [rcx]", "call qword ptr [rax + 8]", "ret"]
    assert text(FIRSTARG, 10) == ["mov rcx, rdx", "xor edx, edx", f"jmp {BASE + SETSELF:#x}"]
    assert text(FRAMEP, 14) == ["push rbp", "mov rbp, rsp", "mov qword ptr [rbp + 0x10], rdx",
                                "mov byte ptr [rcx + 0x40], dl", "pop rbp", "ret"]
    assert text(RELOAD, 18) == ["mov qword ptr [rsp + 0x10], rdx", "xor edx, edx", "mov rax, qword ptr [rsp + 0x10]",
                                "mov qword ptr [rcx + 0x40], rax", "ret"]
    assert text(TESTED, 0x16) == ["mov qword ptr [rcx + 0x160], rdx", "test rdx, rdx", f"je {BASE + TESTED + 0xE:#x}",
                                  f"jmp {BASE + TESTED + 0xE:#x}", "mov qword ptr [rcx + 0x168], rdx", "ret"]
    assert text(WIDEN, 7) == ["movzx eax, dl", "mov byte ptr [rcx + 0x48], al", "ret"]
    assert text(VIRTUAL, 14) == ["mov qword ptr [rcx + 0x30], rdx", "mov rcx, qword ptr [rcx + 0x40]",
                                 "mov rax, qword ptr [rcx]", "jmp qword ptr [rax + 0x18]"]
    assert text(STACKPARAM, 21) == ["sub rsp, 0x38", "mov qword ptr [rsp + 0x20], rdx", "xor edx, edx",
                                    f"call {BASE + SETSELF:#x}", "add rsp, 0x38", "ret"]
    assert text(BYTECOPY, 6) == ["mov al, dl", "mov byte ptr [rcx + 0x30], al", "ret"]
    assert text(VECTOR, 13) == ["movd xmm0, edx", "movd dword ptr [rcx + 0x40], xmm0", "mov dword ptr [rcx + 0x30], edx",
                                "ret"]
    assert text(MEETS, 0x13) == ["test r8, r8", f"je {BASE + MEETS + 0xA:#x}", "mov rbx, rdx",
                                 f"jmp {BASE + MEETS + 0xE:#x}", "xor ebx, ebx", f"jmp {BASE + MEETS + 0xE:#x}",
                                 "mov qword ptr [rcx + 0x30], rbx", "ret"]
    assert text(CONVERTED, 10) == ["cvtsi2ss xmm0, edx", "movss dword ptr [rcx + 0x30], xmm0", "ret"]
    assert text(LEACOPY, 8) == ["lea rax, [rdx]", "mov qword ptr [rcx + 0x30], rax", "ret"]


def test_where_a_method_stores_its_argument():
    """A byte stored through a member behind a null check (SetCanGainMenaceXP), a field of this, a
    float, a spill to the frame beside the field (by rsp, or by rbp once it is the frame pointer),
    two fields; through a callee its tail jump hands a member or an object inside this."""
    sp, _md, _read = _image()
    assert sp.stores(SETFLAG)["rdx"] == {((0x26A8, 0x4A6), "i8")}
    assert sp.stores(SETSELF)["rdx"] == {((0x150,), "i8")} and sp.stores(SETSELF)["r8"] == set()
    assert sp.stores(SETFLOAT)["xmm1"] == {((0x20,), "f32")}
    assert sp.stores(SPILL)["rdx"] == {((0x30,), "i64")}
    assert sp.stores(FRAMEP)["rdx"] == {((0x40,), "i8")}
    assert sp.stores(TWOFIELDS)["rdx"] == {((0x30,), "i8"), ((0x31,), "i8")}
    assert sp.stores(CALLER)["rdx"] == {((0x26A8, 0x150), "i8")}
    assert sp.stores(INNER)["rdx"] == {((0x190,), "i8")}
    # reloaded from where it was spilled; tested for zero (still itself on both branches); widened
    assert sp.stores(RELOAD)["rdx"] == {((0x40,), "i64")}
    assert sp.stores(TESTED)["rdx"] == {((0x160,), "i64"), ((0x168,), "i64")}
    assert sp.stores(WIDEN)["rdx"] == {((0x48,), "i8")}
    assert sp.stores(BYTECOPY)["rdx"] == {((0x30,), "i8")}                 # a copy of its low byte
    assert sp.stores(LEACOPY)["rdx"] == {((0x30,), "i64")}                 # lea r, [the argument]


def test_where_an_argument_goes_is_not_always_known():
    """Stored through a pointer no path from this explains, handed to a call through a pointer, or
    handed as a call's first parameter: where the argument goes is not known."""
    sp, _md, _read = _image()
    assert [sp.stores(f)["rdx"] for f in (ELSEWHERE, INDIRECT, FIRSTARG)] == [None, None, None]
    # handed to a virtual function by a tail jump, or as a call's stack parameter
    assert [sp.stores(f)["rdx"] for f in (VIRTUAL, STACKPARAM)] == [None, None]
    # read as a value by an instruction it does not follow (movd, a conversion), or held by one path
    # into a block and not another
    assert [sp.stores(f)["rdx"] for f in (VECTOR, CONVERTED, MEETS)] == [None, None, None]
