# SPDX-License-Identifier: MIT
"""What a function returns, as a path of loads from `this` (sdkgen/retpaths.py, roadmap 3.6), on
hand-assembled functions checked against capstone first (no exe needed)."""

import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.flowgraph import FlowGraph
from sdkgen.retpaths import ReturnPaths, path_of

BASE = 0x140000000
H = bytes.fromhex
FLOAT, TRUTH, INVERT, NULLCHK, CALLER, TWO, FIVE, ZERO = (0x1000, 0x1100, 0x1200, 0x1300, 0x1400, 0x1500,
                                                          0x1600, 0x1700)
INNER = 0x1800                                     # an object inside this: the offsets add up
FLEE, SETTER = 0x1900, 0x1A00                      # NPC::IsFleeing's shape, a setter's
NULLJE, NULLJNE, CHANGED, HALF, FLAGGED = 0x1B00, 0x1B40, 0x1B80, 0x1BC0, 0x1C00   # null checks
DEAD, ALIVE, BOTH, ALWAYS, CLOBBER, FLAG = 0x1C40, 0x1C80, 0x1CC0, 0x1D00, 0x1D40, 0x1D80   # truths by branches
WIDE, EITHER, AND_MERGE, MANY = 0x1DC0, 0x1E00, 0x1E40, 0x1E80
CALLAND, GREATER, ONLYONE = 0x1EC0, 0x1F00, 0x1F40          # branches it does not read; no 0
NOTFLAG = 0x1F80                                             # 1 where the byte is zero
STALE, WIDENED = 0x1FC0, 0x2000                              # a byte tested in a wider register
STALEFLAGS = 0x2040                                          # flags another instruction wrote since
RKEEP, RLEAF, RKEEPW, RLEAFW = 0x2080, 0x20C0, 0x2100, 0x2140   # a register a callee leaves
# a cmov's choice between a field and a constant (GameBase::GetName)
CHOSEN, CHOSENREG, KEPTREG, INVERTED, OTHERFIELD, NOCONST, HALFCHOSEN, LATEFLAGS, NULLNAME, IMAGE = (
    0x2180, 0x21C0, 0x2200, 0x2240, 0x2280, 0x22C0, 0x2300, 0x2340, 0x2380, 0x23C0)
ZEROS = 0x3000                                     # 16 zero bytes in the image: a constant 0.0


def rel(op, at, target, n=4):
    return op + (target - (at + len(op) + n)).to_bytes(n, "little", signed=True)


FUNCS = {
    FLOAT: H("f30f104120" "c3"),                                       # movss xmm0, [rcx+0x20]; ret
    TRUTH: H("31c0" "3881" "6c010000" "0f95c0" "c3"),                  # xor eax,eax; cmp [rcx+0x16c],al; setne al
    INVERT: H("31c0" "3881" "6c010000" "0f94c0" "c3"),                 # ... sete al: the opposite
    # mov rax, [rcx+0x26a8]; test rax, rax; je null; movss xmm0, [rax+0x42c]; ret;
    # null: movss xmm0, [rip + ZEROS]; ret
    NULLCHK: H("488b81a8260000" "4885c0" "7409" "f30f10802c040000" "c3")
    + rel(H("f30f1005"), NULLCHK + 0x15, ZEROS) + H("c3"),
    # sub rsp, 0x28; call NULLCHK; cvttss2si eax, xmm0; add rsp, 0x28; ret
    CALLER: H("4883ec28") + rel(H("e8"), CALLER + 4, NULLCHK) + H("f30f2cc0" "4883c428" "c3"),
    # test edx, edx; je other; mov eax, [rcx+0x10]; ret; other: mov eax, [rcx+0x14]; ret
    TWO: H("85d2" "7404" "8b4110" "c3" "8b4114" "c3"),
    # test rcx, rcx; je other; mov eax, [rcx+0x10]; ret; other: mov eax, 5; ret
    FIVE: H("4885c9" "7404" "8b4110" "c3" "b805000000" "c3"),
    # test rcx, rcx; je other; mov eax, [rcx+0x10]; ret; other: xor eax, eax; ret
    ZERO: H("4885c9" "7404" "8b4110" "c3" "31c0" "c3"),
    INNER: H("488d4110" "8b4004" "c3"),                                # lea rax, [rcx+0x10]; mov eax, [rax+4]
    # mov rax, [rcx+0x2d08]; movss xmm0, [rax+0x18]; ucomiss xmm0, [rip + ZEROS]; jp no; je yes;
    # no: xor eax, eax; ret; yes: mov eax, 1; ret
    FLEE: H("488b81082d0000" "f30f104018") + rel(H("0f2e05"), FLEE + 0xC, ZEROS)
    + H("7a02" "7403" "31c0" "c3" "b801000000" "c3"),
    SETTER: H("488b81a8260000" "8890a6040000" "c3"),                   # mov rax, [rcx+0x26a8]; mov [rax+0x4a6], dl
    # CCharacter::GetXPLevel's shape: mov rax, [rcx+0x26a8]; test rax, rax; je null;
    # mov eax, [rax+0x568]; ret; null: ret (the member itself, zero there)
    NULLJE: H("488b81a8260000" "4885c0" "7407" "8b8068050000" "c3" "c3"),
    # the same with jne: mov rax, [rcx+0x26a8]; test rax, rax; jne go; ret; go: mov eax, [rax+0x568]; ret
    NULLJNE: H("488b81a8260000" "4885c0" "7501" "c3" "8b8068050000" "c3"),
    # rax written after the test: mov rax, [rcx+0x26a8]; test rax, rax; mov rax, [rcx+8]; je ...
    CHANGED: H("488b81a8260000" "4885c0" "488b4108" "7407" "8b8068050000" "c3" "c3"),
    # half the register tested: mov rax, [rcx+0x26a8]; test eax, eax; je ...
    HALF: H("488b81a8260000" "85c0" "7407" "8b8068050000" "c3" "c3"),
    # the flags written after the test: mov rax, [rcx+0x26a8]; test rax, rax; add rcx, 8; je ...
    FLAGGED: H("488b81a8260000" "4885c0" "4883c108" "7407" "8b8068050000" "c3" "c3"),
    # CCharacter::IsDead's shape: mov rdx, [rcx+0x26a8]; xor eax, eax; test rdx, rdx; je out;
    # cmp byte [rdx+0x4a0], al; jne one; out: ret; one: mov eax, 1; ret
    DEAD: H("488b91a8260000" "31c0" "4885d2" "7408" "3882a0040000" "7501" "c3" "b801000000" "c3"),
    # IsAlive's, the opposite: ... je one; cmp byte [rdx+0x4a0], al; jne out; one: mov eax, 1; out: ret
    ALIVE: H("488b91a8260000" "31c0" "4885d2" "7408" "3882a0040000" "7505" "b801000000" "c3"),
    # two fields: cmp byte [rcx+0x10], 0; je no; cmp byte [rcx+0x11], 0; je no; mov eax, 1; ret; no: xor; ret
    BOTH: H("80791000" "740c" "80791100" "7406" "b801000000" "c3" "31c0" "c3"),
    # 1 on both branches: cmp byte [rcx+0x10], 0; jne one; mov eax, 1; ret; one: mov eax, 1; ret
    ALWAYS: H("80791000" "7506" "b801000000" "c3" "b801000000" "c3"),
    # the flags written after the compare: cmp byte [rcx+0x10], 0; add rcx, 8; jne one; xor; ret; one: ...
    CLOBBER: H("80791000" "4883c108" "7503" "31c0" "c3" "b801000000" "c3"),
    # a flag byte by branches: cmp byte [rcx+0x10], 0; jne one; xor eax, eax; ret; one: mov eax, 1; ret
    FLAG: H("80791000" "7503" "31c0" "c3" "b801000000" "c3"),
    # half a field tested: mov rax, [rcx+0x10]; test eax, eax; jne one; xor eax, eax; ret; one: mov eax, 1; ret
    WIDE: H("488b4110" "85c0" "7503" "31c0" "c3" "b801000000" "c3"),
    # b || a, a merge between them: mov rdx, [rcx+0x20]; test rdx, rdx; je l; cmp byte [rdx+0x30], 0;
    # jne one_b; jmp m; l: jmp m; m: cmp byte [rcx+0x10], 0; jne one_a; xor eax, eax; ret;
    # one_b: mov eax, 1; ret; one_a: mov eax, 1; ret
    EITHER: H("488b5120" "4885d2" "7408" "807a3000" "750d" "eb02" "eb00" "80791000" "7509" "31c0" "c3"
              "b801000000" "c3" "b801000000" "c3"),
    # a && b, a merge between them (the jump back is read first, so b is read once every path into
    # m met): cmp byte [rcx+0x10], 0; je zero; cmp byte [rcx+0x12], 0; jne k; m: cmp byte [rcx+0x11], 0;
    # jne one; zero: xor eax, eax; ret; one: mov eax, 1; ret; k: jmp m
    AND_MERGE: H("80791000" "740c" "80791200" "750f" "80791100" "7503" "31c0" "c3" "b801000000" "c3" "ebef"),
    # five fields in a row, then 1: cmp byte [rcx+0x10..0x13], 0 each with je zero;
    # cmp byte [rcx+0x14], 0; jne one; zero: xor eax, eax; ret; one: mov eax, 1; ret
    MANY: H("80791000" "7418" "80791100" "7412" "80791200" "740c" "80791300" "7406" "80791400" "7503"
            "31c0" "c3" "b801000000" "c3"),
    # flag && Check(): cmp byte [rcx+0x10], 0; je zero; call FLOAT; test al, al; je zero; mov eax, 1;
    # ret; zero: xor eax, eax; ret
    CALLAND: H("80791000" "740f") + rel(H("e8"), CALLAND + 6, FLOAT) + H("84c0" "7406" "b801000000" "c3" "31c0" "c3"),
    # flag && x > 5: cmp byte [rcx+0x10], 0; je zero; cmp dword [rcx+0x14], 5; jle zero; mov eax, 1;
    # ret; zero: xor eax, eax; ret
    GREATER: H("80791000" "740c" "83791405" "7e06" "b801000000" "c3" "31c0" "c3"),
    # 1 or nothing: cmp byte [rcx+0x10], 0; je out; mov eax, 1; ret; out: ud2
    ONLYONE: H("80791000" "7406" "b801000000" "c3" "0f0b"),
    # the byte's opposite: cmp byte [rcx+0x10], 0; jne zero; mov eax, 1; ret; zero: xor eax, eax; ret
    NOTFLAG: H("80791000" "7506" "b801000000" "c3" "31c0" "c3"),
    # mov al, [rcx+0x10]; test eax, eax; jne one; xor eax, eax; ret; one: mov eax, 1; ret
    STALE: H("8a4110" "85c0" "7503" "31c0" "c3" "b801000000" "c3"),
    # movzx eax, byte [rcx+0x10]; test eax, eax; jne one; xor eax, eax; ret; one: mov eax, 1; ret
    WIDENED: H("0fb64110" "85c0" "7503" "31c0" "c3" "b801000000" "c3"),
    # cmp byte [rcx+0x16c], 0; add rcx, 8; setne al; ret: the setne reads the add's flags
    STALEFLAGS: H("80b96c01000000" "4883c108" "0f95c0" "c3"),
    # mov r10, rcx; call RLEAF; mov eax, [r10+0x10]; ret: this kept in r10 across a call that leaves it
    RKEEP: H("4989ca") + rel(H("e8"), RKEEP + 3, RLEAF) + H("418b4210" "c3"),
    RLEAF: H("c3"),
    RKEEPW: H("4989ca") + rel(H("e8"), RKEEPW + 3, RLEAFW) + H("418b4210" "c3"),
    # cmp qword [rcx+0x40], 0; lea rax, [rip+ZEROS]; cmovne rax, [rcx+0x40]; ret: the field, or the
    # address of an empty string in the image where it is null
    CHOSEN: H("4883794000") + rel(H("488d05"), CHOSEN + 5, ZEROS) + H("480f454140" "c3"),
    # mov rdx, [rcx+0x40]; test rdx, rdx; lea rax, [rip+ZEROS]; cmovne rax, rdx; ret
    CHOSENREG: H("488b5140" "4885d2") + rel(H("488d05"), CHOSENREG + 7, ZEROS) + H("480f45c2" "c3"),
    # mov rax, [rcx+0x40]; test rax, rax; lea rdx, [rip+ZEROS]; cmove rax, rdx; ret
    KEPTREG: H("488b4140" "4885c0") + rel(H("488d15"), KEPTREG + 7, ZEROS) + H("480f44c2" "c3"),
    # CHOSEN with cmove: the constant wherever the field is not null
    INVERTED: H("4883794000") + rel(H("488d05"), INVERTED + 5, ZEROS) + H("480f444140" "c3"),
    # CHOSEN with cmovne rax, [rcx+0x48]: another field than the one tested
    OTHERFIELD: H("4883794000") + rel(H("488d05"), OTHERFIELD + 5, ZEROS) + H("480f454148" "c3"),
    # cmp qword [rcx+0x40], 0; mov rax, rdx; cmovne rax, [rcx+0x40]; ret: the other value is a parameter
    NOCONST: H("4883794000" "4889d0" "480f454140" "c3"),
    # cmp dword [rcx+0x40], 0; lea rax, [rip+ZEROS]; cmovne rax, [rcx+0x40]; ret: half the field tested
    HALFCHOSEN: H("83794000") + rel(H("488d05"), HALFCHOSEN + 4, ZEROS) + H("480f454140" "c3"),
    # cmp qword [rcx+0x40], 0; lea rax, [rip+ZEROS]; add rcx, 8; cmovne rax, [rcx+0x38]; ret: the add's flags
    LATEFLAGS: H("4883794000") + rel(H("488d05"), LATEFLAGS + 5, ZEROS) + H("4883c108" "480f454138" "c3"),
    # CHOSEN by a branch: cmp qword [rcx+0x40], 0; je n; mov rax, [rcx+0x40]; ret; n: lea rax, [rip+ZEROS]; ret
    NULLNAME: H("4883794000" "7405" "488b4140" "c3") + rel(H("488d05"), NULLNAME + 12, ZEROS) + H("c3"),
    IMAGE: rel(H("488d05"), IMAGE, ZEROS) + H("c3"),                   # lea rax, [rip+ZEROS]; ret
    RLEAFW: H("4531d2" "c3"),                                         # xor r10d, r10d; ret
}


def _image():
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    code = bytearray(0x3000 - 0x1000)
    for at, body in FUNCS.items():
        code[at - 0x1000:at - 0x1000 + len(body)] = body
    data = bytearray(0x10)

    def read(rva, n):
        if 0x1000 <= rva < 0x3000:
            return bytes(code[rva - 0x1000:rva - 0x1000 + n])
        if ZEROS <= rva < ZEROS + 0x10:
            return bytes(data[rva - ZEROS:rva - ZEROS + n])
        return b""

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
    fg = FlowGraph(reader)
    return ReturnPaths(reader, fg), md, read


def test_the_hand_assembled_code():
    _rp, md, read = _image()

    def text(at, n):
        return [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(read(at, n), BASE + at)]
    assert text(FLOAT, 6) == ["movss xmm0, dword ptr [rcx + 0x20]", "ret"]
    assert text(TRUTH, 12) == ["xor eax, eax", "cmp byte ptr [rcx + 0x16c], al", "setne al", "ret"]
    assert text(INVERT, 12)[2] == "sete al"
    assert text(NULLCHK, 0x1E) == ["mov rax, qword ptr [rcx + 0x26a8]", "test rax, rax", f"je {BASE + NULLCHK + 0x15:#x}",
                                   "movss xmm0, dword ptr [rax + 0x42c]", "ret",
                                   f"movss xmm0, dword ptr [rip + {ZEROS - (NULLCHK + 0x1D):#x}]", "ret"]
    assert text(CALLER, 0x12) == ["sub rsp, 0x28", f"call {BASE + NULLCHK:#x}", "cvttss2si eax, xmm0",
                                  "add rsp, 0x28", "ret"]
    assert text(FIVE, 0x10)[-2:] == ["mov eax, 5", "ret"]
    assert text(INNER, 8) == ["lea rax, [rcx + 0x10]", "mov eax, dword ptr [rax + 4]", "ret"]
    assert text(FLEE, 0x20) == ["mov rax, qword ptr [rcx + 0x2d08]", "movss xmm0, dword ptr [rax + 0x18]",
                                f"ucomiss xmm0, dword ptr [rip + {ZEROS - (FLEE + 0x13):#x}]",
                                f"jp {BASE + FLEE + 0x17:#x}", f"je {BASE + FLEE + 0x1A:#x}",
                                "xor eax, eax", "ret", "mov eax, 1", "ret"]
    assert text(SETTER, 14) == ["mov rax, qword ptr [rcx + 0x26a8]", "mov byte ptr [rax + 0x4a6], dl", "ret"]
    assert text(NULLJE, 0x14) == ["mov rax, qword ptr [rcx + 0x26a8]", "test rax, rax", f"je {BASE + NULLJE + 0x13:#x}",
                                  "mov eax, dword ptr [rax + 0x568]", "ret", "ret"]
    assert text(NULLJNE, 0x14) == ["mov rax, qword ptr [rcx + 0x26a8]", "test rax, rax",
                                   f"jne {BASE + NULLJNE + 0xD:#x}", "ret", "mov eax, dword ptr [rax + 0x568]", "ret"]
    assert text(CHANGED, 0x18)[2:4] == ["mov rax, qword ptr [rcx + 8]", f"je {BASE + CHANGED + 0x17:#x}"]
    assert text(HALF, 0x13)[1:3] == ["test eax, eax", f"je {BASE + HALF + 0x12:#x}"]
    assert text(FLAGGED, 0x18)[2:4] == ["add rcx, 8", f"je {BASE + FLAGGED + 0x17:#x}"]
    assert text(DEAD, 0x1D) == ["mov rdx, qword ptr [rcx + 0x26a8]", "xor eax, eax", "test rdx, rdx",
                                f"je {BASE + DEAD + 0x16:#x}", "cmp byte ptr [rdx + 0x4a0], al",
                                f"jne {BASE + DEAD + 0x17:#x}", "ret", "mov eax, 1", "ret"]
    assert text(ALIVE, 0x1C)[3:] == [f"je {BASE + ALIVE + 0x16:#x}", "cmp byte ptr [rdx + 0x4a0], al",
                                     f"jne {BASE + ALIVE + 0x1B:#x}", "mov eax, 1", "ret"]
    assert text(BOTH, 0x15) == ["cmp byte ptr [rcx + 0x10], 0", f"je {BASE + BOTH + 0x12:#x}",
                                "cmp byte ptr [rcx + 0x11], 0", f"je {BASE + BOTH + 0x12:#x}", "mov eax, 1",
                                "ret", "xor eax, eax", "ret"]
    assert text(ALWAYS, 0x12)[1] == f"jne {BASE + ALWAYS + 0xC:#x}"
    assert text(CLOBBER, 0x13)[1:3] == ["add rcx, 8", f"jne {BASE + CLOBBER + 0xD:#x}"]
    assert text(FLAG, 0xF) == ["cmp byte ptr [rcx + 0x10], 0", f"jne {BASE + FLAG + 9:#x}", "xor eax, eax", "ret",
                               "mov eax, 1", "ret"]
    assert text(WIDE, 0x12)[:3] == ["mov rax, qword ptr [rcx + 0x10]", "test eax, eax", f"jne {BASE + WIDE + 0xB:#x}"]
    assert text(EITHER, 0x28) == [
        "mov rdx, qword ptr [rcx + 0x20]", "test rdx, rdx", f"je {BASE + EITHER + 0x11:#x}",
        "cmp byte ptr [rdx + 0x30], 0", f"jne {BASE + EITHER + 0x1C:#x}", f"jmp {BASE + EITHER + 0x13:#x}",
        f"jmp {BASE + EITHER + 0x13:#x}", "cmp byte ptr [rcx + 0x10], 0", f"jne {BASE + EITHER + 0x22:#x}",
        "xor eax, eax", "ret", "mov eax, 1", "ret", "mov eax, 1", "ret"]
    assert text(AND_MERGE, 0x1D) == [
        "cmp byte ptr [rcx + 0x10], 0", f"je {BASE + AND_MERGE + 0x12:#x}", "cmp byte ptr [rcx + 0x12], 0",
        f"jne {BASE + AND_MERGE + 0x1B:#x}", "cmp byte ptr [rcx + 0x11], 0", f"jne {BASE + AND_MERGE + 0x15:#x}",
        "xor eax, eax", "ret", "mov eax, 1", "ret", f"jmp {BASE + AND_MERGE + 0xC:#x}"]
    assert [x for x in text(MANY, 0x27) if x.startswith("j")] == \
        [f"je {BASE + MANY + 0x1E:#x}"] * 4 + [f"jne {BASE + MANY + 0x21:#x}"]
    assert text(CALLAND, 0x18) == ["cmp byte ptr [rcx + 0x10], 0", f"je {BASE + CALLAND + 0x15:#x}",
                                   f"call {BASE + FLOAT:#x}", "test al, al", f"je {BASE + CALLAND + 0x15:#x}",
                                   "mov eax, 1", "ret", "xor eax, eax", "ret"]
    assert text(GREATER, 0x15) == ["cmp byte ptr [rcx + 0x10], 0", f"je {BASE + GREATER + 0x12:#x}",
                                   "cmp dword ptr [rcx + 0x14], 5", f"jle {BASE + GREATER + 0x12:#x}",
                                   "mov eax, 1", "ret", "xor eax, eax", "ret"]
    assert text(ONLYONE, 0xE) == ["cmp byte ptr [rcx + 0x10], 0", f"je {BASE + ONLYONE + 0xC:#x}", "mov eax, 1",
                                  "ret", "ud2"]
    assert text(NOTFLAG, 0xF) == ["cmp byte ptr [rcx + 0x10], 0", f"jne {BASE + NOTFLAG + 0xC:#x}", "mov eax, 1",
                                  "ret", "xor eax, eax", "ret"]
    assert text(STALE, 0x10)[:3] == ["mov al, byte ptr [rcx + 0x10]", "test eax, eax", f"jne {BASE + STALE + 0xA:#x}"]
    assert text(WIDENED, 0x11)[:3] == ["movzx eax, byte ptr [rcx + 0x10]", "test eax, eax",
                                       f"jne {BASE + WIDENED + 0xB:#x}"]
    assert text(STALEFLAGS, 15) == ["cmp byte ptr [rcx + 0x16c], 0", "add rcx, 8", "setne al", "ret"]
    empty = f"lea rax, [rip + {ZEROS - CHOSEN - 12:#x}]"
    assert text(CHOSEN, 18) == ["cmp qword ptr [rcx + 0x40], 0", empty, "cmovne rax, qword ptr [rcx + 0x40]", "ret"]
    assert text(CHOSENREG, 19) == ["mov rdx, qword ptr [rcx + 0x40]", "test rdx, rdx",
                                   f"lea rax, [rip + {ZEROS - CHOSENREG - 14:#x}]", "cmovne rax, rdx", "ret"]
    assert text(KEPTREG, 19) == ["mov rax, qword ptr [rcx + 0x40]", "test rax, rax",
                                 f"lea rdx, [rip + {ZEROS - KEPTREG - 14:#x}]", "cmove rax, rdx", "ret"]
    assert text(INVERTED, 18)[2] == "cmove rax, qword ptr [rcx + 0x40]"
    assert text(OTHERFIELD, 18)[2] == "cmovne rax, qword ptr [rcx + 0x48]"
    assert text(NOCONST, 14) == ["cmp qword ptr [rcx + 0x40], 0", "mov rax, rdx", "cmovne rax, qword ptr [rcx + 0x40]", "ret"]
    assert text(HALFCHOSEN, 17)[0] == "cmp dword ptr [rcx + 0x40], 0"
    assert text(LATEFLAGS, 22)[2:] == ["add rcx, 8", "cmovne rax, qword ptr [rcx + 0x38]", "ret"]
    assert text(NULLNAME, 20) == ["cmp qword ptr [rcx + 0x40], 0", f"je {BASE + NULLNAME + 12:#x}",
                                  "mov rax, qword ptr [rcx + 0x40]", "ret", f"lea rax, [rip + {ZEROS - NULLNAME - 19:#x}]", "ret"]
    assert text(RKEEP, 13) == ["mov r10, rcx", f"call {BASE + RLEAF:#x}", "mov eax, dword ptr [r10 + 0x10]", "ret"]


def test_what_a_function_returns_from_this():
    """A float field; a flag byte's truth (setne after a compare with zero); a field through a
    member behind a null check whose default is a constant in the image; a caller converting its
    callee's float (cvttss2si); a field beside a constant default (5, or 0); and nothing for an
    inverted truth (sete) or two fields."""
    rp, _md, _read = _image()
    assert path_of(rp.of(FLOAT, "xmm0")) == ((0x20,), "f32", False, None)
    assert path_of(rp.of(TRUTH)) == ((0x16C,), "i8", True, None)
    assert rp.of(INVERT) is None
    assert path_of(rp.of(NULLCHK, "xmm0")) == ((0x26A8, 0x42C), "f32", False, None)
    assert path_of(rp.of(CALLER)) == ((0x26A8, 0x42C), "f32", False, "cvttss2si")
    assert rp.of(TWO) is None
    assert path_of(rp.of(FIVE)) == ((0x10,), "i32", False, None)
    assert path_of(rp.of(ZERO)) == ((0x10,), "i32", False, None)
    assert path_of(rp.of(INNER)) == ((0x14,), "i32", False, None)


def test_a_field_or_a_constant_chosen_by_a_cmov():
    """GameBase::GetName returns its member, or the address of an empty string where that is null: the
    field with a constant default, whichever way the cmov is written; nothing where it is chosen the other
    way round, by a test of another field, of half of it or of flags written since, or against a value
    that is no constant. A branch's address in the image is such a default too."""
    rp, _md, _read = _image()
    name = ((0x40,), "i64", False, None)
    assert [path_of(rp.of(f)) for f in (CHOSEN, CHOSENREG, KEPTREG, NULLNAME)] == [name] * 4
    assert [rp.of(f) for f in (INVERTED, OTHERFIELD, NOCONST, HALFCHOSEN, LATEFLAGS, IMAGE)] == [None] * 6


def test_the_register_its_handlers_read_decides():
    """What a method returns is read in the register its Lua handlers read its result from
    (arguments.returned_path, measured 2026-12-18): NPC::IsFleeing's shape returns 0 or 1 in eax
    from a compare of the float it loads, which it leaves in xmm0, no result; a setter leaves the
    pointer it wrote through in rax, which no handler reads; a caller's float converted into eax
    is read in rax; and a register implreturns names that the handlers do not read decides
    nothing."""
    from sdkgen.arguments import returned_path
    rp, _md, _read = _image()
    assert path_of(rp.of(FLEE, "xmm0")) == ((0x2D08, 0x18), "f32", False, None)     # left there, not returned
    assert rp.of(FLEE) is None                                                        # 0 or 1
    assert returned_path(rp, FLEE, set(), {"rax"}) is None
    assert path_of(rp.of(SETTER)) == ((0x26A8,), "i64", False, None)
    assert returned_path(rp, SETTER, set(), set()) is None
    assert returned_path(rp, CALLER, set(), {"rax"}) == {"offsets": ["0x26a8", "0x42c"], "kind": "f32",
                                                         "truth": False, "conv": "cvttss2si"}
    assert returned_path(rp, CALLER, {"xmm0"}, {"rax"}) is None
    assert returned_path(rp, FLOAT, {"xmm0"}, {"xmm0"}) == {"offsets": ["0x20"], "kind": "f32", "truth": False,
                                                             "conv": None}


def test_a_register_tested_for_zero_is_zero_on_that_branch():
    """A register a 64-bit test finds zero is the constant 0 on the branch that says so, so the
    member a getter returns where it is null is a default (CCharacter::GetXPLevel, with je or jne):
    the field through it is what the function returns. Not where the register was written after
    the test, where only its low half was tested, or where something wrote the flags since."""
    rp, _md, _read = _image()
    for f in (NULLJE, NULLJNE):
        assert path_of(rp.of(f)) == ((0x26A8, 0x568), "i32", False, None), hex(f)
    assert [rp.of(f) for f in (CHANGED, HALF, FLAGGED)] == [None, None, None]


def test_a_fields_truth_returned_by_branches():
    """A function returning 1 only where the field it tested is nonzero, beside a null check of the
    pointer it is read through, and 0 everywhere else returns that field's truth (IsDead's byte;
    a flag byte with no null check); not the opposite (IsAlive), not two fields at once, not 1 on
    both branches, and not where the flags were written between the compare and the branch."""
    rp, _md, _read = _image()
    assert path_of(rp.of(DEAD)) == ((0x26A8, 0x4A0), "i8", True, None)
    assert path_of(rp.of(FLAG)) == ((0x10,), "i8", True, None)
    assert [rp.of(f) for f in (ALIVE, BOTH, ALWAYS, CLOBBER)] == [None, None, None, None]
    # nor half a field (test eax, eax of a qword), nor either of two fields across a merge (b || a),
    # nor the last of two (a && b) whose first a merge comes after (paths that meet keep the
    # conditions they all have), nor the last of more conditions than are kept
    assert [rp.of(f) for f in (WIDE, EITHER, AND_MERGE, MANY)] == [None, None, None, None]
    # nor a 1 past a branch it does not read (a call's result, a compare with 5: flag && Check(),
    # flag && x > 5), nor a function that never returns 0
    assert [rp.of(f) for f in (CALLAND, GREATER, ONLYONE)] == [None, None, None]
    # nor the opposite of a flag with nothing between (1 where the byte is zero, 0 where it is not)
    assert rp.of(NOTFLAG) is None
    # a byte tested in eax: the truth of the byte where movzx widened it, nothing where `mov al`
    # left the rest of eax as it was
    assert (path_of(rp.of(WIDENED)), rp.of(STALE)) == (((0x10,), "z8", True, None), None)


def test_flags_another_instruction_wrote():
    """A setne reads the flags the last instruction to write them left: after `add rcx, 8` (which
    retpaths reads as an address and returns from early) they are the add's, so no truth of the
    field compared before it."""
    rp, _md, _read = _image()
    assert rp.of(STALEFLAGS) is None


def test_a_register_a_callee_leaves():
    """MSVC keeps a volatile register across a call the callee leaves, and the caller may rely on
    it (registers.clobbers): this kept in r10 across a call of a function that writes nothing is
    still this, so the field read through it is returned; across one that writes r10 it is not."""
    rp, _md, _read = _image()
    assert path_of(rp.of(RKEEP)) == ((0x10,), "i32", False, None)
    assert rp.of(RKEEPW) is None
