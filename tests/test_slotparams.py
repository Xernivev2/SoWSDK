# SPDX-License-Identifier: MIT
"""What each function of the classes' tables reads of its parameters (sdkgen/slotparams.py, roadmap
3.11 step 2): the walk's rules on hand-assembled functions checked against capstone first (no exe
needed), the resolution per holder class and the build comparison on data, and the Steam exe."""

import types


from sdkgen.flowgraph import FlowGraph
from sdkgen.insns import Decoder
from sdkgen.slotparams import ANY_STACK, PARAMS, SlotParams, Takes, compare, could_take, resolve, stack_type, to_json, within
from sdkgen.slotproof import callers, holders, reads, settled

BASE = 0x140000000
(LEAF, LEAF_W, OPAQUE, SINK, BRANCH_W, BRANCH_R, LOGGER, LOGGED, RELOAD, LOCAL, LEA_STACK, KEPT, KEPT_W, KEPT_MIX,
 DEEP, DEEP1, DEEP2, DEEP3, KEPT_DEEP, KEPT_DEEP9, STACK_R, STACK_BYTE, TAIL_S, CALL_S, STACK_OPS, CALL_S5, ZEROS,
 VZERO, MERGE, STORE_F, HIGH, CMOV, STRUCT, THUNK, THUNK_3, SETTER, CALLS_SLOT, VIA_REG, KEPT_SLOT, THIS_THEN,
 CALLS_THUNK, TAILS_THUNK, POINTER, PUSHED, LOST, CHK, CHKSTK, SWITCH, AFTER_SW, CHAIN, CHAIN1, CHAIN2, CALLW2,
 SPLIT, SPLIT_TAIL, NOCODE, FAST, NULLST, NORET, DEAD_AFTER, READS_AFTER_DEAD, EVID, EVID_KEPT, POPPED, PUSH_S,
 FRAME_LEA, THUNK_COPY, IMP_CALL, IMP_NONE, IMP_LONG, IMP_FLOAT, IMP_KEPT, IMP_PATH, IMP_CALL_LONG, ON_OTHER,
 JUMPS_OTHER, CALLS_ON, TAILS_ON, KEEPS_ON, CALLS_JUMP) = range(0x1000, 0x1000 + 80 * 0x40, 0x40)
DATA = 0x2F00                                           # a pointer slot, then a switch's table
IMPORTS = {0x2F20: "SleepEx", 0x2F28: "rand", 0x2F30: "powf", 0x2F38: "__stdio_common_vsnprintf_s"}
(SLEEPEX, RAND, POWF, VSNPRINTF) = IMPORTS              # import slots, each holding its name's address
NOWHERE = 0x3100                                        # no code there
ALL = ["rdx", "r8", "r9", "xmm1", "xmm2", "xmm3"]


def asm(at: int, *parts) -> bytes:
    """Hex text, or (opcode hex, target) for a rel32 (call, jmp, rip-relative) ending the instruction."""
    out = bytearray()
    for p in parts:
        if isinstance(p, tuple):
            op = bytes.fromhex(p[0])
            out += op + (p[1] - (at + len(out) + len(op) + 4)).to_bytes(4, "little", signed=True)
        else:
            out += bytes.fromhex(p)
    return bytes(out)


def _framed(at: int, callee: int, *after) -> bytes:
    """sub rsp, 0x28; call callee; <after>; add rsp, 0x28; ret."""
    return asm(at, "4883ec28", ("e8", callee), *after, "4883c428" "c3")


CODE = {
    LEAF: asm(LEAF, "c3"),                                                  # ret: writes nothing
    LEAF_W: asm(LEAF_W, "4531c0" "c3"),                                     # xor r8d, r8d
    OPAQUE: asm(OPAQUE, ("ff25", DATA)),                                    # jmp [rip + DATA]
    SINK: asm(SINK, "498b00" "c3"),                                         # mov rax, [r8]: a va_list's reader
    # test ecx, ecx; je l; xor edx, edx; l: mov [rcx+0x10], rdx: written on one path
    BRANCH_W: asm(BRANCH_W, "85c9" "7402" "31d2" "48895110" "c3"),
    # test ecx, ecx; je l; mov [rcx], rdx; l: ret: read on one path, written on none
    BRANCH_R: asm(BRANCH_R, "85c9" "7403" "488911" "c3"),
    # mov rax, rsp; mov [rax+0x10], rdx; mov [rax+0x18], r8; mov [rax+0x20], r9; sub rsp, 0x28;
    # lea r8, [rax+0x18]; call SINK; add rsp, 0x28; ret: GOG's logger, va_start at its third
    LOGGER: asm(LOGGER, "4889e0" "48895010" "4c894018" "4c894820" "4883ec28" "4c8d4018", ("e8", SINK),
                "4883c428" "c3"),
    LOGGED: _framed(LOGGED, LOGGER),                                        # a call of it
    # mov [rsp+0x10], rdx; sub rsp, 0x28; call LEAF_W; mov rax, [rsp+0x38]; mov eax, [rax]: rdx saved
    # in its home slot, read back after a call
    RELOAD: asm(RELOAD, "4889542410" "4883ec28", ("e8", LEAF_W), "488b442438" "8b00" "4883c428" "c3"),
    # sub rsp, 0x28; lea r8, [rsp+0x30]; call SINK: a local in rcx's home slot handed on
    LOCAL: asm(LOCAL, "4883ec28" "4c8d442430", ("e8", SINK), "4883c428" "c3"),
    LEA_STACK: asm(LEA_STACK, "488d542430", ("e9", SINK)),                 # lea rdx, [rsp+0x30]; jmp SINK
    KEPT: _framed(KEPT, LEAF, "41c60000"),                                  # call LEAF; mov byte [r8], 0
    KEPT_W: _framed(KEPT_W, LEAF_W, "41c60000"),                            # call LEAF_W; mov byte [r8], 0
    # sub rsp, 0x28; test ecx, ecx; je l; call LEAF; l: mov byte [r8], 0
    KEPT_MIX: asm(KEPT_MIX, "4883ec28" "85c9" "7405", ("e8", LEAF), "41c60000" "4883c428" "c3"),
    # DEEP calls DEEP1 calls DEEP2 calls DEEP3, which calls LEAF_W: may_write reads three calls down,
    # so DEEP's writes are not known whole, and registers.clobbers sees none of them
    DEEP: _framed(DEEP, DEEP1),
    DEEP1: _framed(DEEP1, DEEP2),
    DEEP2: _framed(DEEP2, DEEP3),
    DEEP3: _framed(DEEP3, LEAF_W),
    KEPT_DEEP: _framed(KEPT_DEEP, DEEP, "41c60000"),                        # call DEEP; mov byte [r8], 0
    KEPT_DEEP9: _framed(KEPT_DEEP9, DEEP, "41c60100"),                      # call DEEP; mov byte [r9], 0
    STACK_R: asm(STACK_R, "8b442428" "c3"),                                # mov eax, [rsp+0x28]: position 5
    STACK_BYTE: asm(STACK_BYTE, "0fb644242c" "c3"),                        # movzx eax, byte [rsp+0x2c]
    TAIL_S: asm(TAIL_S, ("e9", STACK_R)),                                  # jmp STACK_R
    CALL_S: _framed(CALL_S, STACK_R),                                       # its own outgoing area
    # cmp dword [rsp+0x28], 0; add dword [rsp+0x30], 1; mov dword [rsp+0x38], 0; mov eax, [rsp+0x38];
    # pextrd [rsp+0x40], xmm0, 1; ret
    STACK_OPS: asm(STACK_OPS, "837c242800" "8344243001" "c744243800000000" "8b442438" "660f3a1644244001" "c3"),
    # sub rsp, 0x28; call [rsp+0x50]: a pointer in position 5
    CALL_S5: asm(CALL_S5, "4883ec28" "ff542450" "4883c428" "c3"),
    # xor edx, edx; sbb r8, r8; or r9, -1; xorps xmm1, xmm1; pcmpeqd xmm2, xmm2; each stored
    ZEROS: asm(ZEROS, "31d2" "4d19c0" "4983c9ff" "0f57c9" "660f76d2" "488911" "4c894108" "4c894910" "0f114920"
               "0f115130" "c3"),
    # vxorps xmm3, xmm3, xmm3; and edx, 0; movups [rcx], xmm3; mov [rcx+0x10], edx
    VZERO: asm(VZERO, "c5e057db" "83e200" "0f1119" "895110" "c3"),
    MERGE: asm(MERGE, "f30f10c8" "f30f1109" "c3"),                         # movss xmm1, xmm0; movss [rcx], xmm1
    STORE_F: asm(STORE_F, "f30f1109" "c3"),                                # movss [rcx], xmm1
    HIGH: asm(HIGH, "0f1609" "0f114910" "c3"),                             # movhps xmm1, [rcx]; movups [rcx+0x10], xmm1
    CMOV: asm(CMOV, "85c9" "0f45d0" "8911" "c3"),                  # test ecx, ecx; cmovne edx, eax; mov [rcx], edx
    STRUCT: asm(STRUCT, "c64203ff" "4889d0" "c3"),                         # mov byte [rdx+3], 0xff; mov rax, rdx
    THUNK: asm(THUNK, "488b01" "ff6010"),                                  # mov rax, [rcx]; jmp [rax+0x10]: slot 2
    THUNK_3: asm(THUNK_3, "488b01" "ff6018"),                              # mov rax, [rcx]; jmp [rax+0x18]: slot 3
    SETTER: asm(SETTER, "48895108" "c3"),                                  # mov [rcx+8], rdx
    # push rbx; sub rsp, 0x20; mov rax, [rcx]; xor r8d, r8d; call [rax+0x10]; add rsp, 0x20; pop rbx; ret
    CALLS_SLOT: asm(CALLS_SLOT, "53" "4883ec20" "488b01" "4531c0" "ff5010" "4883c420" "5b" "c3"),
    VIA_REG: asm(VIA_REG, "488b01" "4c8b5010" "41ffe2"),           # mov rax, [rcx]; mov r10, [rax+0x10]; jmp r10
    # sub rsp, 0x28; call LEAF; mov rax, [rcx]; call [rax+0x10]: every register kept across LEAF
    KEPT_SLOT: asm(KEPT_SLOT, "4883ec28", ("e8", LEAF), "488b01" "ff5010" "4883c428" "c3"),
    # sub rsp, 0x28; mov rax, [rcx]; call [rax+0x10]; mov [rcx], r8: r8 after a call through the table
    THIS_THEN: asm(THIS_THEN, "4883ec28" "488b01" "ff5010" "4c8901" "4883c428" "c3"),
    CALLS_THUNK: _framed(CALLS_THUNK, THUNK),
    TAILS_THUNK: asm(TAILS_THUNK, ("e9", THUNK)),
    # sub rsp, 0x28; xor r9d, r9d; call [rip + DATA]; mov [rcx], r8: a call through a pointer
    POINTER: asm(POINTER, "4883ec28" "4531c9", ("ff15", DATA), "4c8901" "4883c428" "c3"),
    PUSHED: asm(PUSHED, "52" "5a" "c3"),                                   # push rdx; pop rdx
    # push rbp; mov rbp, rsp; and rsp, -16; mov eax, [rsp+0x40]; mov ecx, [rbp+0x30]; leave;
    # mov edx, [rsp+0x30]; ret
    LOST: asm(LOST, "55" "4889e5" "4883e4f0" "8b442440" "8b4d30" "c9" "8b542430" "c3"),
    CHK: asm(CHK, "4989c2" "4531db" "c3"),                                 # __chkstk: mov r10, rax; xor r11d, r11d
    # mov eax, 0x1000; call CHK; sub rsp, rax; mov ecx, [rsp+0x1028]; add rsp, 0x1000; ret
    CHKSTK: asm(CHKSTK, "b800100000", ("e8", CHK), "4829c4" "8b8c2428100000" "4881c400100000" "c3"),
    # cmp ecx, 1; ja d; lea r10, [rip - image base]; mov eax, [r10 + rcx*4 + table]; add rax, r10;
    # jmp rax; c0: xor r9d, r9d; c1: mov [rcx], r9; ret; d: ret
    SWITCH: asm(SWITCH, "83f901" "771b", ("4c8d15", 0), "418b848a" + (DATA + 8).to_bytes(4, "little").hex(),
                "4c01d0" "ffe0" "4531c9" "4c8909" "c3" "c3"),
    AFTER_SW: _framed(AFTER_SW, SWITCH, "41c60000"),                        # call SWITCH; mov byte [r8], 0
    # CHAIN calls CHAIN1 calls CHAIN2, which reads r9: a read two calls down
    CHAIN: _framed(CHAIN, CHAIN1),
    CHAIN1: _framed(CHAIN1, CHAIN2),
    CHAIN2: asm(CHAIN2, "4d8b01" "c3"),                                    # mov r8, [r9]
    # sub rsp, 0x28; test ecx, ecx; je l; xor edx, edx; l: call SETTER: rdx its entry value on one path
    CALLW2: asm(CALLW2, "4883ec28" "85c9" "7402" "31d2", ("e8", SETTER), "4883c428" "c3"),
    # test ecx, ecx; je l; jmp STACK_R; l: ret
    SPLIT: asm(SPLIT, "85c9" "7405", ("e9", STACK_R), "c3"),
    SPLIT_TAIL: asm(SPLIT_TAIL, "85c9", ("0f84", STACK_R), "c3"),          # test ecx, ecx; je STACK_R; ret
    NOCODE: asm(NOCODE, "85c9", ("0f84", NOWHERE), "c3"),                  # test ecx, ecx; je nowhere; ret
    FAST: asm(FAST, "cd29" "488911" "c3"),                                 # int 0x29 (__fastfail); mov [rcx], rdx
    NULLST: asm(NULLST, "c7042500000000" "00000000" "488911" "c3"),         # mov dword [0], 0; mov [rcx], rdx
    NORET: asm(NORET, "4531c0" "0f0b"),                                    # xor r8d, r8d; ud2: it never returns
    DEAD_AFTER: _framed(DEAD_AFTER, NORET, "4531c0"),                       # call NORET; xor r8d, r8d (dead)
    READS_AFTER_DEAD: _framed(READS_AFTER_DEAD, DEAD_AFTER, "4c8901"),      # call DEAD_AFTER; mov [rcx], r8
    EVID: asm(EVID, "488911" "48895108" "c3"),                             # mov [rcx], rdx; mov [rcx+8], rdx
    # sub rsp, 0x28; test ecx, ecx; je l; call LEAF; mov [rcx], r8; jmp e; l: mov [rcx+8], r8; e: ...
    EVID_KEPT: asm(EVID_KEPT, "4883ec28" "85c9" "740a", ("e8", LEAF), "4c8901" "eb04" "4c894108" "4883c428" "c3"),
    POPPED: asm(POPPED, "50" "5a" "488911" "c3"),                          # push rax; pop rdx; mov [rcx], rdx
    PUSH_S: asm(PUSH_S, "ff742428" "58" "c3"),                             # push [rsp+0x28]; pop rax
    # lea r11, [rsp]; mov [r11+0x10], rdx; mov rax, [r11+0x10]; mov eax, [rax]: a frame built by lea
    FRAME_LEA: asm(FRAME_LEA, "4c8d1c24" "49895310" "498b4310" "8b00" "c3"),
    THUNK_COPY: asm(THUNK_COPY, "4989cb" "498b03" "ff6010"),       # mov r11, rcx; mov rax, [r11]; jmp [rax+0x10]
    IMP_CALL: asm(IMP_CALL, "4883ec28", ("ff15", SLEEPEX), "4c8901" "4883c428" "c3"),   # call [SleepEx]; mov [rcx], r8
    IMP_NONE: asm(IMP_NONE, ("ff25", RAND)),                               # jmp [rand]
    IMP_LONG: asm(IMP_LONG, ("ff25", VSNPRINTF)),                          # jmp [__stdio_common_vsnprintf_s]
    IMP_CALL_LONG: asm(IMP_CALL_LONG, "4883ec48", ("ff15", VSNPRINTF), "4883c448" "c3"),
    IMP_FLOAT: asm(IMP_FLOAT, ("ff25", POWF)),                             # jmp [powf]
    IMP_KEPT: asm(IMP_KEPT, "4883ec28", ("e8", LEAF), ("ff15", SLEEPEX), "4883c428" "c3"),
    # sub rsp, 0x28; test ecx, ecx; je l; xor edx, edx; l: call [SleepEx]; ..
    IMP_PATH: asm(IMP_PATH, "4883ec28" "85c9" "7402" "31d2", ("ff15", SLEEPEX), "4883c428" "c3"),
    # sub rsp, 0x28; mov rcx, [rcx+8]; mov rax, [rcx]; call [rax+0x10]: slot 2 of what a member points to
    ON_OTHER: asm(ON_OTHER, "4883ec28" "488b4908" "488b01" "ff5010" "4883c428" "c3"),
    JUMPS_OTHER: asm(JUMPS_OTHER, "488b4908" "488b01" "ff6010"),            # mov rcx, [rcx+8]; mov rax, [rcx]; jmp [rax+0x10]
    CALLS_ON: asm(CALLS_ON, "4883ec28" "4531c0", ("e8", ON_OTHER), "4883c428" "c3"),        # r8 zeroed first
    # mov dword [rsp+0x28], 0; test ecx, ecx; je l; xor r9d, r9d; l: jmp JUMPS_OTHER
    TAILS_ON: asm(TAILS_ON, "c744242800000000" "85c9" "7403" "4531c9", ("e9", JUMPS_OTHER)),
    KEEPS_ON: _framed(KEEPS_ON, LEAF, ("e8", ON_OTHER)),                    # call LEAF; call ON_OTHER
    CALLS_JUMP: _framed(CALLS_JUMP, JUMPS_OTHER),                           # call JUMPS_OTHER
}
PART = 0x2B00                                           # code a test puts there
ON_AT, JUMP_AT = ON_OTHER + 0xB, JUMPS_OTHER + 7        # the calls through the other object's table
CASES = (SWITCH + 0x19, SWITCH + 0x1C)


def _image():
    md = Decoder()
    mem = bytearray(b"\xcc" * 0x2000)
    for at, body in CODE.items():
        assert len(body) <= 0x40, f"{at:#x} is {len(body)} bytes"
        mem[at - 0x1000:at - 0x1000 + len(body)] = body
    mem[DATA - 0x1000:DATA - 0x1000 + 8] = bytes(8)                         # the pointer slot
    mem[DATA + 8 - 0x1000:DATA + 16 - 0x1000] = b"".join(c.to_bytes(4, "little") for c in CASES)
    for k, (slot, name) in enumerate(IMPORTS.items()):
        at = 0x2F40 + 0x20 * k                                              # a hint, then the name
        mem[slot - 0x1000:slot - 0x1000 + 8] = at.to_bytes(8, "little")
        mem[at + 2 - 0x1000:at + 2 - 0x1000 + len(name) + 1] = name.encode() + bytes(1)

    def read(rva, n):
        return bytes(mem[rva - 0x1000:rva - 0x1000 + n]) if 0x1000 <= rva < 0x3000 else b""

    def block(start):
        out = []
        for i in md.disasm(read(start, 0x80), BASE + start):
            out.append(i)
            if i.mnemonic in ("ret", "int3", "ud2") or i.mnemonic.startswith("j"):
                break
        return out

    def function_of(rva):
        f = max((f for f in CODE if f <= rva), default=None)
        return (f, f + len(CODE[f])) if f is not None and rva < f + len(CODE[f]) else None

    def is_exec(rva):
        return 0x1000 <= rva < DATA

    pe = types.SimpleNamespace(image_base=BASE, read=read, function_of=function_of, is_exec=is_exec,
                               u64=lambda t: int.from_bytes(read(t, 8), "little"),
                               cstr=lambda t, cap=128: read(t, cap).split(bytes(1))[0].decode("latin-1"),
                               section_of=lambda t: types.SimpleNamespace(executable=True) if is_exec(t) else None)
    return types.SimpleNamespace(pe=pe, _block=block, entries=set(CODE), sites={}), md


def _params(known=(), passes=lambda _fn: {}):
    reader, _md = _image()
    return SlotParams(reader, FlowGraph(reader), None, known, passes)


def _rec(sp, fn, depth=None):
    return to_json(sp.walk(fn, depth))


def _reads(sp, fn):
    r = _rec(sp, fn)
    return r["definite"], r["possible"]


def _at(at, via=None, kept=False):
    out = {"at": f"{at:#x}"}
    if via is not None:
        out["via"] = f"{via:#x}"
    if kept:
        out["kept"] = True
    return out


def test_the_hand_assembled_code():
    _reader, md = _image()

    def text(at):
        return [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(CODE[at], BASE + at)]
    assert text(BRANCH_W) == ["test ecx, ecx", f"je {BASE + BRANCH_W + 6:#x}", "xor edx, edx",
                              "mov qword ptr [rcx + 0x10], rdx", "ret"]
    assert text(LOGGER) == ["mov rax, rsp", "mov qword ptr [rax + 0x10], rdx", "mov qword ptr [rax + 0x18], r8",
                            "mov qword ptr [rax + 0x20], r9", "sub rsp, 0x28", "lea r8, [rax + 0x18]",
                            f"call {BASE + SINK:#x}", "add rsp, 0x28", "ret"]
    assert text(RELOAD) == ["mov qword ptr [rsp + 0x10], rdx", "sub rsp, 0x28", f"call {BASE + LEAF_W:#x}",
                            "mov rax, qword ptr [rsp + 0x38]", "mov eax, dword ptr [rax]", "add rsp, 0x28", "ret"]
    assert text(LOCAL)[:3] == ["sub rsp, 0x28", "lea r8, [rsp + 0x30]", f"call {BASE + SINK:#x}"]
    assert text(KEPT_MIX) == ["sub rsp, 0x28", "test ecx, ecx", f"je {BASE + KEPT_MIX + 0xD:#x}",
                              f"call {BASE + LEAF:#x}", "mov byte ptr [r8], 0", "add rsp, 0x28", "ret"]
    assert text(STACK_OPS) == ["cmp dword ptr [rsp + 0x28], 0", "add dword ptr [rsp + 0x30], 1",
                               "mov dword ptr [rsp + 0x38], 0", "mov eax, dword ptr [rsp + 0x38]",
                               "pextrd dword ptr [rsp + 0x40], xmm0, 1", "ret"]
    assert text(CALL_S5) == ["sub rsp, 0x28", "call qword ptr [rsp + 0x50]", "add rsp, 0x28", "ret"]
    assert text(ZEROS) == ["xor edx, edx", "sbb r8, r8", "or r9, 0xffffffffffffffff", "xorps xmm1, xmm1",
                           "pcmpeqd xmm2, xmm2", "mov qword ptr [rcx], rdx", "mov qword ptr [rcx + 8], r8",
                           "mov qword ptr [rcx + 0x10], r9", "movups xmmword ptr [rcx + 0x20], xmm1",
                           "movups xmmword ptr [rcx + 0x30], xmm2", "ret"]
    assert text(VZERO) == ["vxorps xmm3, xmm3, xmm3", "and edx, 0", "movups xmmword ptr [rcx], xmm3",
                           "mov dword ptr [rcx + 0x10], edx", "ret"]
    assert text(MERGE) == ["movss xmm1, xmm0", "movss dword ptr [rcx], xmm1", "ret"]
    assert text(HIGH) == ["movhps xmm1, qword ptr [rcx]", "movups xmmword ptr [rcx + 0x10], xmm1", "ret"]
    assert text(CMOV) == ["test ecx, ecx", "cmovne edx, eax", "mov dword ptr [rcx], edx", "ret"]
    assert text(STRUCT) == ["mov byte ptr [rdx + 3], 0xff", "mov rax, rdx", "ret"]
    assert text(THUNK) == ["mov rax, qword ptr [rcx]", "jmp qword ptr [rax + 0x10]"]
    assert text(CALLS_SLOT) == ["push rbx", "sub rsp, 0x20", "mov rax, qword ptr [rcx]", "xor r8d, r8d",
                                "call qword ptr [rax + 0x10]", "add rsp, 0x20", "pop rbx", "ret"]
    assert text(VIA_REG) == ["mov rax, qword ptr [rcx]", "mov r10, qword ptr [rax + 0x10]", "jmp r10"]
    assert text(POINTER)[1:4] == ["xor r9d, r9d", f"call qword ptr [rip + {DATA - (POINTER + 0xD):#x}]",
                                  "mov qword ptr [rcx], r8"]
    assert text(LOST) == ["push rbp", "mov rbp, rsp", "and rsp, 0xfffffffffffffff0", "mov eax, dword ptr [rsp + 0x40]",
                          "mov ecx, dword ptr [rbp + 0x30]", "leave", "mov edx, dword ptr [rsp + 0x30]", "ret"]
    assert text(CHKSTK) == ["mov eax, 0x1000", f"call {BASE + CHK:#x}", "sub rsp, rax",
                            "mov ecx, dword ptr [rsp + 0x1028]", "add rsp, 0x1000", "ret"]
    assert text(SWITCH) == ["cmp ecx, 1", f"ja {BASE + SWITCH + 0x20:#x}", f"lea r10, [rip - {SWITCH + 0xC:#x}]",
                            f"mov eax, dword ptr [r10 + rcx*4 + {DATA + 8:#x}]", "add rax, r10", "jmp rax",
                            "xor r9d, r9d", "mov qword ptr [rcx], r9", "ret", "ret"]
    assert text(CALLW2)[1:4] == ["test ecx, ecx", f"je {BASE + CALLW2 + 0xA:#x}", "xor edx, edx"]
    assert text(SPLIT_TAIL) == ["test ecx, ecx", f"je {BASE + STACK_R:#x}", "ret"]
    assert text(FAST) == ["int 0x29", "mov qword ptr [rcx], rdx", "ret"]
    assert text(NULLST) == ["mov dword ptr [0], 0", "mov qword ptr [rcx], rdx", "ret"]
    assert text(POPPED) == ["push rax", "pop rdx", "mov qword ptr [rcx], rdx", "ret"]
    assert text(PUSH_S) == ["push qword ptr [rsp + 0x28]", "pop rax", "ret"]
    assert text(FRAME_LEA) == ["lea r11, [rsp]", "mov qword ptr [r11 + 0x10], rdx", "mov rax, qword ptr [r11 + 0x10]",
                               "mov eax, dword ptr [rax]", "ret"]
    assert text(THUNK_COPY) == ["mov r11, rcx", "mov rax, qword ptr [r11]", "jmp qword ptr [rax + 0x10]"]
    assert text(EVID_KEPT) == ["sub rsp, 0x28", "test ecx, ecx", f"je {BASE + EVID_KEPT + 0x12:#x}",
                               f"call {BASE + LEAF:#x}", "mov qword ptr [rcx], r8",
                               f"jmp {BASE + EVID_KEPT + 0x16:#x}", "mov qword ptr [rcx + 8], r8", "add rsp, 0x28",
                               "ret"]
    assert text(ON_OTHER) == ["sub rsp, 0x28", "mov rcx, qword ptr [rcx + 8]", "mov rax, qword ptr [rcx]",
                              "call qword ptr [rax + 0x10]", "add rsp, 0x28", "ret"]
    assert text(JUMPS_OTHER) == ["mov rcx, qword ptr [rcx + 8]", "mov rax, qword ptr [rcx]", "jmp qword ptr [rax + 0x10]"]
    assert text(CALLS_ON)[1:3] == ["xor r8d, r8d", f"call {BASE + ON_OTHER:#x}"]
    assert text(TAILS_ON) == ["mov dword ptr [rsp + 0x28], 0", "test ecx, ecx", f"je {BASE + TAILS_ON + 0xF:#x}",
                              "xor r9d, r9d", f"jmp {BASE + JUMPS_OTHER:#x}"]


def test_what_every_path_writes():
    """Definite: read where no path into the read has written it (the union); possible: where some
    path has not (the intersection). BRANCH_W zeroes rdx on one path before the store both reach:
    possibly the parameter, not surely. BRANCH_R reads rdx on one path and writes it on none. The
    path that falls into a place a jump lands meets the jump's there."""
    sp = _params()
    assert _reads(sp, BRANCH_W) == ({}, ["rdx"])
    assert _reads(sp, BRANCH_R) == ({"rdx": _at(BRANCH_R + 4)}, ["rdx"])


def test_a_home_slot_written_through_a_copy_of_rsp():
    """GOG's variadic logger (0x19EBAC4) saves rdx, r8 and r9 in their home slots through rax = rsp,
    whatever it is passed: no read. Its va_start (lea r8, [rax+0x18]) hands on the slots from r8's
    up and every stack position: possible reads, and its callers' (LOGGED), never a definite one.
    A slot read back is the register's read (RELOAD, after a call that writes r8; FRAME_LEA, through
    r11 = lea [rsp])."""
    sp = _params()
    assert _reads(sp, LOGGER) == ({}, ["r8", "r9", "s*"])
    assert _reads(sp, LOGGED) == ({}, ["r8", "r9"])
    assert _reads(sp, RELOAD) == ({"rdx": _at(RELOAD + 0xE)}, ["rdx"])
    assert _reads(sp, FRAME_LEA) == ({"rdx": _at(FRAME_LEA + 8)}, ["rdx"])


def test_a_part_of_a_register_saved_is_a_parameter(monkeypatch):
    """A variadic function saves its registers whole: `mov dword ptr [rsp + 0x10], edx`, `mov byte ptr [rsp + 0x18], r8b` and `movss [rsp + 0x20], xmm3`
    save parameters the function declares, and an address of such a slot handed on reaches that one alone. All 8 bytes saved beside them prove none."""
    at = PART

    def reads(code):
        monkeypatch.setitem(CODE, at, asm(at, code, ("e8", SINK), "4883c428" "c3"))
        return _reads(_params(), at)
    whole, part = "4889542410" "4c89442418", "89542410" "4488442418"                            # rdx, r8; edx, r8b
    handed = "4883ec28" "4533c0" "488d4c2440"                                                   # sub rsp, 0x28; xor r8d, r8d; lea rcx, [rsp + 0x40]
    assert reads(whole + handed) == ({}, ["r8", "s*"])
    assert reads(part + handed) == ({"rdx": _at(at), "r8": _at(at + 4)}, ["rdx", "r8"])
    assert reads("f30f115c2420" "4883ec28" "4533c0" "488d4c2448") == ({"xmm3": _at(at)}, ["xmm3"])
    # the slot of edx given another value before anything reads it: the callers need not set edx
    five, half, back = "c744241005000000", "66c74424100500", "8b442410"                        # mov dword or word ptr [rsp + 0x10], 5; mov eax, [rsp + 0x10]
    assert reads("89542410" + five + handed) == ({}, [])
    assert reads("89542410" + half + handed) == reads("89542410" + back + five + handed) == ({"rdx": _at(at)}, ["rdx"]), "half of it stays; read before"
    assert reads("89542410" "33d2" + handed) == ({"rdx": _at(at)}, ["rdx"]), "what was saved is read, whatever edx holds since"
    monkeypatch.setitem(CODE, at, asm(at, "89542410" "4883ec28" "4533c0", ("e8", LEAF_W), "c744243805000000" "4883c428" "c3"))
    assert _reads(_params(), at) == ({"rdx": _at(at)}, ["rdx"]), "a function called before may read it"


def test_what_a_function_surely_does_not_read():
    """Every register but those it possibly reads, or hands to a function it reaches through a pointer or its object's table; none is sure of
    code that is not read whole."""
    sp = _params()
    every = {"rdx", "r8", "r9", "xmm1", "xmm2", "xmm3"}
    assert sp.unread(SINK) == every - {"r8"} and sp.unread(LOCAL) == every and sp.unread(BRANCH_W) == every - {"rdx"}
    assert _rec(sp, THUNK)["possible"] == [] and not sp.unread(THUNK) and not sp.unread(DATA), "mov rax, [rcx]; jmp [rax + 8k]; no code"


def test_an_address_in_the_parameter_area():
    """The address of position 6 handed on reaches every stack position (LEA_STACK); that of a home
    slot holding no saved parameter is a local's (MSVC keeps locals there: LOCAL hands rcx's slot to
    SINK) and reaches none."""
    sp = _params()
    assert _reads(sp, LEA_STACK) == ({"r8": _at(LEA_STACK + 5, SINK)}, ["r8", "s*"])
    assert _reads(sp, LOCAL) == ({}, [])


def test_a_register_a_callee_keeps():
    """r8 read after a call: definite where the callee, read whole, never writes it (KEPT, `kept`:
    whole-program optimization lets the caller rely on it), not where it does (KEPT_W, LEAF_W writes
    r8). KEPT_MIX reaches the read on a path with no call too: not kept. DEEP's writes are not known
    whole (DEEP3 writes r8 through LEAF_W, past may_write's depth): the definite side counts r8
    written, while registers.clobbers, which reads three calls down, sees nothing written, so r8
    stays possible."""
    sp = _params()
    assert _reads(sp, KEPT) == ({"r8": _at(KEPT + 9, kept=True)}, ["r8"])
    assert _reads(sp, KEPT_W) == ({}, [])
    assert _rec(sp, KEPT_MIX)["definite"] == {"r8": _at(KEPT_MIX + 0xD)}
    assert _reads(sp, KEPT_DEEP) == ({}, ["r8"])


def test_stack_positions_through_rsp_and_a_tail_jump():
    """Position 5 is [entry rsp + 0x28], read at any width (STACK_BYTE: a byte at +0x2C). A tail jump
    at the entry rsp passes the callee's stack reads on (TAIL_S; SPLIT's on one branch), a call
    does not: the callee's stack is the caller's outgoing area (CALL_S). A conditional jump into
    another function is walked as this one's code (SPLIT_TAIL)."""
    sp = _params()
    assert _rec(sp, STACK_R)["definite"] == {"s5": _at(STACK_R)}
    assert _rec(sp, STACK_BYTE)["definite"] == {"s5": _at(STACK_BYTE)}
    assert _rec(sp, TAIL_S)["definite"] == {"s5": _at(TAIL_S, STACK_R)}
    assert _reads(sp, CALL_S) == ({}, [])
    assert _rec(sp, SPLIT)["definite"] == {"s5": _at(SPLIT + 4, STACK_R)}
    assert _rec(sp, SPLIT_TAIL)["definite"] == {"s5": _at(STACK_R)}


def test_the_types_of_the_stack_positions():
    """The uses of what each sure read loads, its own and those of a function it jumps to at the end; a position's width is its widest load's."""
    sp = _params()
    asked = []

    def loaded(at):
        asked.append(at)
        return "xmm", [("computed", 4, (), None)], 4
    assert sp.record(TAIL_S, loaded)["stack"] == sp.record(STACK_R, loaded)["stack"] == {"s5": ["float", 4]} and set(asked) == {STACK_R}
    assert list(sp.record(STACK_OPS, loaded)["stack"]) == ["s5", "s6"] and set(asked[2:]) == {STACK_OPS, STACK_OPS + 5}
    assert "stack" not in sp.record(LEAF, loaded) and "stack" not in sp.record(STACK_R), "none it reads; no one to ask"
    code = dict(CODE)
    try:
        CODE[STACK_R] = asm(STACK_R, "8b442428" "8b4c2428" "8902" "c3")        # eax = [rsp+0x28]; ecx = [rsp+0x28]; [rdx] = eax
        twice = _params()
        assert twice.reads_of(TAIL_S, "s5") == {STACK_R, STACK_R + 4} and twice.reads_of(TAIL_S, "s6") == set() and list(twice.record(STACK_R, loaded)["stack"]) == ["s5"]
    finally:
        CODE.clear()
        CODE.update(code)


def test_the_type_loads_prove_together():
    """Loads into xmm registers and into others are uses of their own: a float copied as an integer shows no other type."""
    f, i, p = ("computed", 4, (), None), ("compared signed", 4, (), None), ("dereferenced", 8, (), None)
    assert stack_type([("xmm", [f], 4)]) == ["float", 4] and stack_type([("mem", [i], 4)]) == ["int32", 4] and stack_type([("mem", [p], 8)]) == ["void*", 8]
    assert stack_type([("mem", [("stored", 4, (), None)], 4), ("xmm", [f], 4)]) == ["float", 4], "one copies it, one computes with it"
    assert stack_type([("mem", [i], 4), ("xmm", [f], 4)]) == [None, 4] and stack_type([("mem", [("stored", 1, (), None)], 1), ("mem", [("stored", 4, (), None)], 4)]) == [None, 4]


def test_how_memory_operands_are_read():
    """A compare reads its memory operand (position 5), arithmetic reads and writes it (6), a move
    only writes it (7, so the load after it reads no parameter), and an instruction of no known kind
    possibly reads it (8: pextrd). A call through a pointer in a stack position reads it (CALL_S5)."""
    sp = _params()
    assert _reads(sp, STACK_OPS) == ({"s5": _at(STACK_OPS), "s6": _at(STACK_OPS + 5)}, ["s5", "s6", "s8"])
    assert _reads(sp, CALL_S5) == ({"s5": _at(CALL_S5 + 4)}, ALL + ["s5"])
    assert _reads(sp, PUSH_S) == ({"s5": _at(PUSH_S)}, ["s5"])


def test_what_reads_nothing():
    """Zeroing idioms (xor, sbb and xorps of a register with itself, pcmpeqd, the three-operand
    vxorps), or r, -1 and and r, 0 make a value whatever the register held; movss xmm1, xmm0 keeps
    xmm1's upper lanes, no part of a float, so the store after it reads xmm0's value (MERGE), while a
    float stored from xmm1 is read (STORE_F). movhps keeps xmm1's low 64 bits, a double's whole value:
    a possible read only (HIGH)."""
    sp = _params()
    for f in (ZEROS, VZERO, MERGE):
        assert _reads(sp, f) == ({}, []), hex(f)
    assert _rec(sp, STORE_F)["definite"] == {"xmm1": _at(STORE_F)}
    assert _reads(sp, HIGH) == ({}, ["xmm1"])


def test_cmov_reads_its_destination():
    """cmovne edx, eax keeps edx where the condition fails: a read capstone does not report."""
    assert _rec(_params(), CMOV)["definite"] == {"rdx": _at(CMOV + 2)}


def test_a_struct_returned_through_rdx():
    """A member function returning a structure takes the buffer after this, in rdx (AINodeAbstract
    0x3E): position 2, read at its first store through it, and nothing else."""
    assert _reads(_params(), STRUCT) == ({"rdx": _at(STRUCT)}, ["rdx"])


def test_calls_through_a_pointer_and_pushes():
    """A call through a pointer may read every parameter register some path has not written
    (`pointer`), and leaves none (POINTER's r8 after it); a tail jump every stack position too
    (OPAQUE). A push is a possible read only (PUSHED); a pop writes its register (POPPED)."""
    sp = _params()
    r = _rec(sp, POINTER)
    assert (r["definite"], r["possible"], r["pointer"]) == ({}, ["rdx", "r8", "xmm1", "xmm2", "xmm3"],
                                                            ["rdx", "r8", "xmm1", "xmm2", "xmm3"])
    assert _rec(sp, OPAQUE)["possible"] == ALL + ["s*"]
    assert _reads(sp, PUSHED) == ({}, ["rdx"])
    assert _reads(sp, POPPED) == ({}, [])


def test_an_import_reads_its_documented_parameters():
    """A call or tail jump through an import's slot reads the registers its documentation gives, surely
    where they hold their entry value on every path (IMP_PATH: on one), and no other: SleepEx's two, none
    of rand's, powf's second in xmm1; past four, the stack's where the jump leaves it as the caller did
    (IMP_LONG, not IMP_CALL_LONG). The call changes every volatile register (IMP_CALL's r8 after it)."""
    sp = _params()
    assert _reads(sp, IMP_CALL) == ({"rdx": _at(IMP_CALL + 4)}, ["rdx"])
    assert _rec(sp, IMP_CALL)["pointer"] == []
    assert _reads(sp, IMP_NONE) == ({}, [])
    assert _reads(sp, IMP_LONG) == (dict.fromkeys(["rdx", "r8", "r9"], _at(IMP_LONG)), ["rdx", "r8", "r9", "s*"])
    assert _reads(sp, IMP_CALL_LONG) == (dict.fromkeys(["rdx", "r8", "r9"], _at(IMP_CALL_LONG + 4)), ["rdx", "r8", "r9"])
    assert _reads(sp, IMP_FLOAT) == ({"xmm1": _at(IMP_FLOAT)}, ["xmm1"])
    assert _reads(sp, IMP_KEPT) == ({"rdx": _at(IMP_KEPT + 9, kept=True)}, ["rdx"])
    assert _reads(sp, IMP_PATH) == ({}, ["rdx"])


def _site(at, definite, possible, kept=(), **more):
    return dict({"at": f"{at:#x}", "definite": list(definite), "possible": list(possible), "kept": list(kept)}, **more)


def test_a_call_on_another_object():
    """A call through the table of an object known to be of a class (slotcalls.py) is recorded with what it may
    pass on, and is no pointer's (`object_calls`); of an object not known, it is. A tail jump keeps the stack."""
    known = _params({ON_AT, JUMP_AT})
    r = _rec(known, ON_OTHER)
    assert (r["definite"], r["possible"], r["pointer"]) == ({}, [], [])
    assert (r["object_calls"], r["this_calls"]) == ([_site(ON_AT, ALL, ALL)], [])
    assert _rec(known, JUMPS_OTHER)["object_calls"] == [_site(JUMP_AT, ALL, ALL, stack_written=[], stack_written_every=[])]
    r = _rec(_params(), ON_OTHER)
    assert (r["possible"], r["pointer"], "object_calls" in r) == (ALL, ALL, False)
    assert _rec(_params(), JUMPS_OTHER)["possible"] == ALL + ["s*"]


def test_a_callees_call_on_another_object():
    """A caller hands such a call what it still holds of its own parameters: not r8, zeroed (CALLS_ON), r9 on one
    path (TAILS_ON), each kept across a call that writes none (KEEPS_ON); and no more, whatever the callee's own
    code may read. The stack passes on through a tail jump alone, less what is written on it."""
    sp = _params({ON_AT, JUMP_AT})
    less = [r for r in ALL if r != "r8"]
    r = _rec(sp, CALLS_ON)
    assert (r["object_calls"], r["possible"], r["pointer"]) == ([_site(ON_AT, less, less)], [], [])
    assert _rec(sp, KEEPS_ON)["object_calls"] == [_site(ON_AT, ALL, ALL, ALL)]
    r = _rec(sp, TAILS_ON)
    assert r["object_calls"] == [_site(JUMP_AT, [x for x in ALL if x != "r9"], ALL, stack_written=["s5"],
                                       stack_written_every=["s5"])]
    assert r["possible"] == []
    assert _rec(sp, CALLS_JUMP)["object_calls"] == [_site(JUMP_AT, ALL, ALL)]


def test_what_a_call_shows_it_does_not_take():
    """A call written rdx for it alone takes nothing in xmm1, and none past a position it leaves unset: no more
    is a possible read of its caller's, whatever object it is on (SlotCalls.passes)."""
    assert could_take({}, None) == PARAMS
    assert could_take({"rdx": 8}, None) == PARAMS - {"xmm1"}
    assert could_take({"xmm2": 4}, 4) == {"rdx", "xmm1", "xmm2"}
    assert could_take({}, 2) == frozenset()
    assert could_take({}, 5) == PARAMS and could_take({}, 7) == PARAMS | {"s5", "s6"}, "the stack's, up to the one it leaves unset"
    given = {ON_OTHER: {ON_AT: ({"r8": 8}, 4)}}
    r = _rec(_params((), lambda fn: given.get(fn, {})), ON_OTHER)
    assert (r["possible"], r["pointer"]) == (["rdx", "r8", "xmm1"], ["rdx", "r8", "xmm1"])
    r = _rec(_params({ON_AT}, lambda fn: given.get(fn, {})), ON_OTHER)
    assert r["object_calls"] == [_site(ON_AT, ["rdx", "r8", "xmm1"], ["rdx", "r8", "xmm1"])]


def test_a_jump_that_leaves_a_register_unset_takes_no_stack():
    """The list of the function it goes on to ends before that position, and the stack's lie after it; one that leaves none unset may take all."""
    def jump(unset):
        return _rec(_params((), lambda fn: {JUMP_AT: ({}, unset)} if fn == JUMPS_OTHER else {}), JUMPS_OTHER)["possible"]
    assert jump(4) == ["rdx", "r8", "xmm1", "xmm2"] and jump(2) == [] and jump(None) == ALL + ["s*"]
    assert jump(5) == ALL and jump(7) == ALL + ["s*"], "the fifth unset: none there; the seventh: the fifth and the sixth may be"
    code = dict(CODE)
    try:                                                                        # edx, r8d, r9d, xmm1, xmm2, xmm3 = 0 first
        CODE[JUMPS_OTHER] = asm(JUMPS_OTHER, "33d2" "4533c0" "4533c9" "0f57c9" "0f57d2" "0f57db" "488b4908" "488b01" "ff6010")

        def after(unset):
            return _rec(_params((), lambda fn: {JUMPS_OTHER + 24: ({}, unset)} if fn == JUMPS_OTHER else {}), JUMPS_OTHER)["possible"]
        assert after(None) == ["s*"] and after(5) == [], "its registers are its own, the stack is its caller's"
    finally:
        CODE.clear()
        CODE.update(code)


def test_rsp_through_a_frame_and_a_probe():
    """rsp lost (`and rsp, -16`) makes a read through it any position's, while rbp, copied from rsp
    before, still finds position 5, and `leave` sets rsp from it again (position 6, LOST). A size
    in rax survives a stack probe that never writes rax (`mov eax, 0x1000; call __chkstk; sub rsp,
    rax`): the frame stays known (CHKSTK)."""
    sp = _params()
    assert _reads(sp, LOST) == ({"s5": _at(LOST + 0xC), "s6": _at(LOST + 0x10)}, ["s5", "s6", "s*"])
    assert _reads(sp, CHKSTK) == ({"s5": _at(CHKSTK + 0xD)}, ["s5"])


def test_a_switch_jumps_into_its_cases():
    """A switch's `jmp rax` lands in the cases its bound check's table lists (flowgraph.cases), which
    the walk follows, each case a place paths meet: no call through a pointer, and r9, zeroed by
    case 0 falling into case 1, only possibly read. A call of it writes only what its code does
    (AFTER_SW keeps r8)."""
    sp = _params()
    r = _rec(sp, SWITCH)
    assert (r["definite"], r["possible"], r["pointer"]) == ({}, ["r9"], [])
    assert _reads(sp, AFTER_SW) == ({"r8": _at(AFTER_SW + 9, kept=True)}, ["r8", "r9"])


def test_a_callee_past_the_depth():
    """CHAIN reads r9 through two calls. Walked one call down, CHAIN1's call is cut: nothing definite,
    every register it could still pass possible, and the walk truncated."""
    sp = _params()
    r6, r1 = _rec(sp, CHAIN), _rec(sp, CHAIN, 1)
    assert (r6["definite"], r6["possible"], r6["truncated"]) == ({"r9": _at(CHAIN + 4, CHAIN1)}, ["r9"], False)
    assert (r1["definite"], r1["possible"], r1["truncated"]) == ({}, ALL, True)


def test_what_a_callee_reads_is_passed_on_where_it_holds_its_entry_value():
    """SETTER reads rdx; CALLW2 calls it with rdx its entry value on one path only: possible, not
    definite. A callee's calls through its own object's table, and their stack at a tail jump, are
    possible reads of its caller (CALLS_THUNK, TAILS_THUNK)."""
    sp = _params()
    assert _reads(sp, CALLW2) == ({}, ["rdx"])
    assert _reads(sp, CALLS_THUNK) == ({}, ALL)
    assert _reads(sp, TAILS_THUNK) == ({}, ALL + ["s*"])


def test_paths_that_end():
    """__fastfail (int 0x29) and a store to the null page end a path (FAST, NULLST). Every call is
    taken to return: what DEAD_AFTER writes after NORET, which never returns, is written as its
    compiler sees it, so r8 is no parameter after a call of it."""
    assert _reads(_params(), FAST) == ({}, [])
    assert _reads(_params(), NULLST) == ({}, [])
    assert _reads(_params(), READS_AFTER_DEAD) == ({}, [])


def test_the_order_of_the_walks_changes_nothing():
    """A walk depends on its function and depth alone: CHAIN1 walked one call down is cut whether or
    not it was read whole at a greater depth first; what DEEP may write is not known whole three calls
    down, whether or not DEEP2 was read whole at a greater depth first."""
    a, b = _params(), _params()
    first = [_rec(a, CHAIN, 6), _rec(a, CHAIN1, 0), _rec(a, CHAIN, 1)]
    second = [_rec(b, CHAIN, 1), _rec(b, CHAIN1, 0), _rec(b, CHAIN, 6)]
    assert first == [second[2], second[1], second[0]]
    assert first[1]["truncated"] and first[2]["truncated"] and not first[0]["truncated"]
    c, d = _params(), _params()
    _rec(c, DEEP1)
    assert _reads(c, KEPT_DEEP9) == _reads(d, KEPT_DEEP9) == ({}, ["r9"])


def test_code_no_compiler_wrote():
    """A function that saves the flags first is the exe's protection's: what it saves of the registers is no read of a parameter."""
    code = dict(CODE)
    try:
        CODE[STACK_R] = asm(STACK_R, "9c" "8b442430" "9d" "c3")                # pushfq; mov eax, [rsp+0x30]; popfq; ret
        r = _rec(_params(), STACK_R)
        assert (r["definite"], r["possible"], r["truncated"]) == ({}, None, False) and _rec(_params(), TAIL_S)["definite"] == {}
        CODE[STACK_R] = asm(STACK_R, "8b442428" "9c" "9d" "c3")
        assert _rec(_params(), STACK_R)["definite"] == {}, "wherever in its first block"
    finally:
        CODE.clear()
        CODE.update(code)


def test_a_walk_cut_short(monkeypatch):
    """A walk past its budget, one meeting code it cannot read, or one with more blocks than a jump
    target search visits is not read whole: nothing definite (a block's last walk may not have met
    every path), nothing possible, and why."""
    from sdkgen import slotparams
    assert (_rec(_params(), NOCODE)["possible"], _rec(_params(), NOCODE)["cut"]) == (None, f"no code at {NOWHERE:#x}")
    monkeypatch.setattr(slotparams, "BUDGET", 3)
    r = _rec(_params(), RELOAD)
    assert (r["definite"], r["possible"], r["cut"]) == ({}, None, "longer than 3 instructions")
    monkeypatch.setattr(slotparams, "BUDGET", 60000)
    monkeypatch.setattr(slotparams, "MAX_BLOCKS", 1)
    r = _rec(_params(), BRANCH_R)
    assert (r["definite"], r["possible"], r["cut"]) == ({}, None, "more than 1 blocks")


def test_the_evidence_kept_for_a_read():
    """Each name's evidence is the read resting on no kept register (EVID_KEPT's at +0x12, though
    its read at +0xD comes first), then the lowest address (EVID's first store)."""
    sp = _params()
    assert _rec(sp, EVID)["definite"] == {"rdx": _at(EVID)}
    assert _rec(sp, EVID_KEPT)["definite"] == {"r8": _at(EVID_KEPT + 0x12)}


def _functions(sp, fns):
    return {f"{f:#x}": to_json(sp.walk(f)) for f in fns}


def _classes(tables):
    return [{"name": n, "vtable": {"status": "resolved", "slots": [f"{f:#x}" for f in slots]}}
            for n, slots in tables.items()]


TABLES = {"Base": [LEAF, THUNK, SETTER, VIA_REG, CALLS_SLOT, KEPT_SLOT, THIS_THEN, THUNK_COPY],
          "Other": [LEAF, THUNK, LEAF, VIA_REG, CALLS_SLOT, KEPT_SLOT, THIS_THEN, THUNK_COPY],
          "Sunk": [LEAF, THUNK, SINK, VIA_REG, CALLS_SLOT],
          "Short": [LEAF, THUNK],
          "Stacked": [LEAF, THUNK, STACK_R],
          "Chained": [LEAF, THUNK_3, SETTER, THUNK]}


def test_a_call_through_this_table_is_resolved_per_class():
    """THUNK (`mov rax, [rcx]; jmp [rax+0x10]`, AINodeConfinement's IsUsable) reads nothing itself: run
    on a Base, it reaches Base's slot 2 (SETTER, which stores rdx), on an Other, Other's (LEAF), never
    both. So do VIA_REG (the slot loaded into r10 first), THUNK_COPY (through a copy of this) and
    CALLS_SLOT (a call with r8 zeroed first: a Sunk's slot 2 reads r8, which it does not pass). A class
    whose table has no slot 2 leaves the call a pointer's (Short). A tail jump passes
    the stack positions on (Stacked); a thunk to a thunk is followed to the end (Chained). KEPT_SLOT
    calls the slot across a call that keeps every register: its read is kept. THIS_THEN reads r8
    after the call through the table: no parameter (the call may write it)."""
    sp = _params()
    got = resolve(_functions(sp, {f for t in TABLES.values() for f in t}), _classes(TABLES))
    for i in (1, 3, 4, 7):
        assert (got[("Base", i)]["definite"], got[("Base", i)]["possible"]) == ({"rdx": False}, {"rdx"}), i
        assert (got[("Other", i)]["definite"], got[("Other", i)]["possible"]) == ({}, set()), i
    assert (got[("Sunk", 4)]["definite"], got[("Sunk", 4)]["possible"]) == ({}, set())
    assert (got[("Base", 5)]["definite"], got[("Other", 5)]["definite"]) == ({"rdx": True}, {})
    assert (got[("Base", 6)]["possible"], got[("Other", 6)]["possible"]) == ({"rdx"}, set())
    assert (got[("Short", 1)]["definite"], got[("Short", 1)]["possible"]) == ({}, set(ALL) | {"s*"})
    assert (got[("Stacked", 1)]["definite"], got[("Stacked", 1)]["possible"]) == ({"s5": False}, {"s5"})
    assert (got[("Chained", 1)]["definite"], got[("Chained", 1)]["possible"]) == ({"rdx": False}, {"rdx"})
    assert _rec(sp, CALLS_SLOT)["this_calls"] == [
        {"at": f"{CALLS_SLOT + 0xB:#x}", "slot": 2, "tail": False, "kept": [],
         "definite": ["rdx", "r9", "xmm1", "xmm2", "xmm3"], "possible": ["rdx", "r9", "xmm1", "xmm2", "xmm3"]}]


def _record(definite=(), possible=(), truncated=False, calls=()):
    """A function's slot_params record, as to_json writes it."""
    out = {"definite": {n: {"at": "0x10"} for n in definite}, "possible": None if possible is None else list(possible),
           "this_calls": list(calls), "pointer": [], "truncated": truncated}
    if possible is None:
        out["cut"] = "longer than 60000 instructions"
    return out


def test_resolving_carries_what_is_not_known():
    """A slot function not read whole may read whatever a call of it passes on, and no more: the function
    calling it through this's table is still read whole itself. Truncated, it leaves each such one so."""
    call = {"at": "0x11", "slot": 2, "tail": True, "definite": ["rdx"], "possible": ["rdx"], "kept": []}
    classes = _classes({"A": [0x10, 0x20, 0x30], "B": [0x10, 0x20, 0x40]})
    got = resolve({"0x10": _record(), "0x20": _record(calls=[call]), "0x30": _record(possible=None),
                   "0x40": _record(["rdx"], ["rdx"], truncated=True)}, classes)
    assert (got[("A", 2)]["possible"], got[("A", 2)]["truncated"]) == (None, True)
    assert (got[("A", 1)]["definite"], got[("A", 1)]["possible"], got[("A", 1)]["truncated"]) == ({}, {"rdx"}, True)
    assert (got[("B", 1)]["definite"], got[("B", 1)]["possible"], got[("B", 1)]["truncated"]) == \
        ({"rdx": False}, {"rdx"}, True)


def _on(**more):
    return dict({"at": "0x11", "definite": ["rdx"], "possible": ["rdx", "r8"], "kept": []}, **more)


def test_a_call_on_another_object_reaches_its_classes():
    """0x20 hands rdx, and r8 on some path, to slot 1 of an object that is an A or a B: it reads what either's
    function there reads surely, and possibly what either may. Of no class, what the calls of that slot show
    holds: a register written for it is one, a position left unset none. With neither, the call is a pointer's."""
    def record(*calls):
        return dict(_record(), object_calls=list(calls))
    fns = {"0x20": record(_on()), "0x30": _record(["rdx"], ["rdx"]), "0x31": _record([], ["r8", "r9"])}
    classes = _classes({"A": [0x20, 0x30], "B": [0x20, 0x31]})

    def of(targets, lists={}, **changed):
        got = resolve(dict(fns, **changed), classes, targets, lists)[("A", 0)]
        return got["definite"], got["possible"], got["truncated"]
    both = {"0x11": ([("A", 1), ("B", 1)], Takes())}
    assert of({}) == ({}, {"rdx", "r8"}, False)
    assert of(both) == ({"rdx": False}, {"rdx", "r8"}, False)
    assert of({"0x11": ([("A", 1)], Takes())}) == ({"rdx": False}, {"rdx"}, False)
    assert of({"0x11": ([("Gone", 1)], Takes())}) == of({})             # no such slot: a pointer's
    assert of({"0x11": ([], Takes(frozenset({"r8"}), frozenset({"r8"})))}) == ({}, {"r8"}, False)
    assert of({"0x11": ([], Takes(frozenset({"rdx"}), frozenset({"rdx"})))}) == ({"rdx": False}, {"rdx"}, False)
    kept = dict(_on(), kept=["rdx"])
    assert of(both, **{"0x20": record(kept)})[0] == {"rdx": True}
    # what is known of an entry's slot bounds what its function may seem to read, and is read for it
    whole = {("B", 1): Takes(frozenset({"rdx"}), PARAMS, True)}
    assert of(both, whole) == ({"rdx": False}, {"rdx"}, False)
    assert of({"0x11": ([("B", 1)], Takes())}, whole) == ({"rdx": False}, {"rdx"}, False)
    unread = {"0x31": _record((), None, truncated=True)}
    assert of(both, **unread) == ({"rdx": False}, {"rdx", "r8"}, True)
    assert of(both, whole, **unread) == ({"rdx": False}, {"rdx"}, False)
    may = {("B", 1): Takes(frozenset(), frozenset({"rdx"}))}
    assert of(both, may, **unread) == ({"rdx": False}, {"rdx"}, True)


def test_a_jump_on_another_object_passes_the_stack():
    """A tail jump at the entry rsp hands its own stack positions on, less those written; a call none."""
    fns = {"0x20": dict(_record(), object_calls=[_on(stack_written=["s6"], stack_written_every=["s6"])]),
           "0x21": dict(_record(), object_calls=[_on(at="0x12")]), "0x30": _record(["s5", "s6"], ["s5", "s6", "s7"])}
    classes = _classes({"A": [0x20, 0x21, 0x30]})
    on = ([("A", 2)], Takes())
    got = resolve(fns, classes, {"0x11": on, "0x12": on})
    assert (got[("A", 0)]["definite"], got[("A", 0)]["possible"]) == ({"s5": False}, {"s5", "s7"})
    assert (got[("A", 1)]["definite"], got[("A", 1)]["possible"]) == ({}, set())
    any_of = {"0x11": ([], Takes(frozenset(), frozenset({"rdx", ANY_STACK})))}
    assert resolve(fns, classes, any_of)[("A", 0)]["possible"] == {"rdx", ANY_STACK}
    none = {"0x11": ([("A", 2)], Takes(frozenset(), PARAMS))}       # the calls of the slot leave a position unset
    assert resolve(fns, classes, none)[("A", 0)]["possible"] == set()


def test_the_names_a_slot_can_take():
    """Any on the stack stands for each one a slot can take there."""
    assert within(["rdx", "xmm1", "s5", "s7"], frozenset({"rdx", "s5", "s6"})) == {"rdx", "s5"}
    assert within(["r8", "s5"], frozenset({"rdx", "s*"})) == {"s5"} and within(["s*"], frozenset({"rdx", "s5", "s6"})) == {"s5", "s6"}
    assert within(["s*"], frozenset({"rdx"})) == set() and within(["s*"], frozenset({"s*"})) == {"s*"}


def test_what_the_builds_must_agree_on():
    """Resolved per class and slot, with no addresses: the names each function reads definitely. What
    it may read is an upper bound of each build's own code (GOG's logger calls, its register
    allocation, the helpers it calls where Steam inlines them): no matter."""
    classes = _classes({"A": [0x10, 0x20, 0x30]})
    a = {"functions": {"0x10": _record(["rdx"], ["rdx"]), "0x20": _record([], []), "0x30": _record([], ["r8"])}}
    same = {"functions": {"0x10": _record(["rdx"], ["rdx"]), "0x20": _record([], []), "0x30": _record([], ["r8"])}}
    assert compare(a, classes, same, classes) == []
    fewer = {"functions": dict(same["functions"], **{"0x10": _record([], ["rdx"])})}
    assert compare(a, classes, fewer, classes) == ["A slot 0x0: reads rdx / nothing"]
    other = {"functions": dict(same["functions"], **{"0x20": _record([], ["xmm1"]),
                                                      "0x30": _record([], None)})}
    assert compare(a, classes, other, classes) == []
    assert compare(a, classes, {"functions": dict(same["functions"])}, _classes({"B": [0x10]})) == [
        "A slot 0x0: in one build only", "A slot 0x1: in one build only", "A slot 0x2: in one build only",
        "B slot 0x0: in one build only"]



def test_the_build_comparison_holds_the_slot_params():
    """The build comparison (sdkgen compare) holds each class's table functions to read the same
    definitely, never by address; without the classes it has nothing to resolve them by."""
    from sdkgen.arguments import compare_arguments

    def cat(function, definite):
        return {"arguments": {"bindings": [], "globals": [],
                              "slot_params": {"depth": 10, "functions": {function: _record(definite, definite)}}},
                "classes": [{"name": "A", "vtable": {"status": "resolved", "slots": [function]}}]}
    got = compare_arguments(cat("0x10", ["rdx"]), cat("0x20", ["rdx"]))
    assert (got["slot_params_agree"], got["slot_params_differ"]) == (True, [])
    got = compare_arguments(cat("0x10", ["rdx"]), cat("0x20", []))
    assert (got["slot_params_agree"], got["slot_params_differ"]) == (False, ["A slot 0x0: reads rdx / nothing"])
    nothing = {"arguments": cat("0x20", [])["arguments"]}
    assert compare_arguments(cat("0x10", ["rdx"]), nothing)["slot_params_agree"]


def test_the_catalog_comparison_holds_the_slot_params():
    """The builds agree only where their table functions read the same definitely; the report says
    which class slots differ."""
    from sdkgen.catalog import compare as compare_builds, compare_md

    def cat(name, definite):
        return {"build": {"name": name}, "bindings": [],
                "classes": [{"name": "A", "parent": None, "children": [],
                             "vtable": {"status": "resolved", "slots": ["0x10"], "slot_count": 1}}],
                "arguments": {"bindings": [], "globals": [],
                              "slot_params": {"depth": 10, "functions": {"0x10": _record(definite, definite)}}}}
    assert compare_builds(cat("a", ["rdx"]), cat("b", ["rdx"]))["agree"]
    other = compare_builds(cat("a", ["rdx"]), cat("b", []))
    assert not other["agree"]
    assert ("| What each class's table functions read of their parameters, alike per class and slot (roadmap 3.11) | "
            "no; A slot 0x0: reads rdx / nothing |") in compare_md(other).splitlines()


# -- the Steam exe ----------------------------------------------------------------------------------------

def _catalog(build):
    """The build's classes as classes.json has them, the slot plan's view of them (C++ and ClassDef
    children), the plan, the bindings and arguments.json."""
    from sdkgen.__main__ import _catalogs, slot_plan
    cats = _catalogs()
    view, _topo, _totals, _floors, plan, binds = slot_plan(cats, build)
    return cats[build]["classes"], view, plan, binds, cats[build]["arguments"]


def _slot(resolved, view, decl, slot, sites=()):
    """A declared slot's parameters as its implementations read them, and whether that and what its calls
    (`sites`) leave unset is the whole list (slotproof.reads)."""
    names, shown = reads(resolved, holders(view, decl, slot), slot, list(sites))
    return names, shown.whole


def _steam_params(steam_flow):
    """slot_params as the scan reads them from the Steam exe (arguments.read_slots), read once, with the committed
    calls on known objects (tests/test_fields.py holds those to the exe)."""
    from sdkgen import slotcalls, slotparams
    from sdkgen.callsites import CallSites
    if not hasattr(steam_flow, "slot_params"):
        af = steam_flow.af
        classes, view, plan, binds, args = _catalog("steam-1.21")
        sc = slotcalls.SlotCalls(af.r, af.fg, CallSites(af.r, af.fg))
        got = slotparams.read(af.r, af.fg, classes, [int(at, 16) for at in args["slot_calls"]["sites"]], sc.passes)
        args = dict(args, slot_params=got)
        steam_flow.slot_params = (got, view, plan, binds, args, settled(view, plan, args, callers(view, plan, args)))
    return steam_flow.slot_params


def test_the_slot_params_of_the_steam_exe(steam_flow):
    """Read from the exe as the scan reads them (2026-12-20, report F's section 6): PhysicsTestRay
    0x25 stores dl (`void Unk_025(uint8)`); NPC's CCharacter 0x37 reads rdx, r8, r9 and positions 5 to
    7, CPlayerObj's is a bare ret; AINodeConfinement's AINodeAbstract 0x27 jumps through its own slot
    0x2F, which reads nothing, the others' read rdx; AISpawnerAmbientBase 0x26's implementations read
    rdx and r8 surely, r9 only possibly (GOG's logger made it look surely read: report F 7.1); NPC
    0x85 writes through r8 after `call 0x1FDED4`, which never writes it (kept), and reads no rdx;
    CCharacter 0x7E is read whole, though its tail jumps run deeper than six."""
    got, view, _plan, _binds, _args, resolved = _steam_params(steam_flow)
    fs = got["functions"]
    assert fs["0x7f5d90"]["definite"] == {"rdx": {"at": "0x7f5d90"}}
    assert _slot(resolved, view, "PhysicsTestRay", 0x25) == ({"rdx": False}, True)
    assert fs["0x161508"]["definite"] == {"rdx": {"at": "0x161511"}, "r8": {"at": "0x161533"},
                                          "r9": {"at": "0x16158e"}, "s5": {"at": "0x161522"},
                                          "s6": {"at": "0x161607"}, "s7": {"at": "0x161601"}}
    assert (fs["0x7f5220"]["definite"], fs["0x7f5220"]["possible"]) == ({}, [])
    assert _slot(resolved, view, "CCharacter", 0x37) == (dict.fromkeys(["rdx", "r8", "r9", "s5", "s6", "s7"], False),
                                                          True)
    assert [c["slot"] for c in fs["0x1ac9b14"]["this_calls"]] == [0x2F]
    assert (resolved[("AINodeConfinement", 0x27)]["definite"], resolved[("AINodeConfinement", 0x27)]["possible"]) \
        == ({}, set())
    assert fs["0x1acd044"]["definite"]["rdx"] == {"at": "0x1acd059"}
    assert _slot(resolved, view, "AINodeAbstract", 0x27) == ({"rdx": False}, True)
    names, whole = _slot(resolved, view, "AISpawnerAmbientBase", 0x26)
    assert (sorted(names), whole) == (["r8", "rdx"], False)
    assert fs["0x2dcaa0"]["definite"] == {"r8": {"at": "0x2dcad3", "kept": True}}
    assert _slot(resolved, view, "CCharacter", 0x7E) == ({}, True)


def test_the_named_slots_of_the_steam_exe(steam_flow):
    """Calibrated on the 56 slots the Lua bindings name, whose calls pass their parameters (a Lua
    argument, or a value the call site leaves written: SetSpawnArea's r8 = 1): every position an
    implementation surely reads is one a binding passes, in the same register class, and they find
    50 of them. The rest are read through pointers a tail callee hands on (SetMotionBlur's floats 5
    to 7), or by no implementation at all (each a bare ret: SetDepthOfFieldToDefaults, DebugEnter,
    DebugExit; GetTriggeringObject and GetTriggeringCharacter's r8 is scratch)."""
    from sdkgen import derive
    from sdkgen.slotparams import POSITION
    _got, view, plan, binds, args, resolved = _steam_params(steam_flow)
    named, _conflicts = derive.slot_names(view, plan, binds)
    named = {k: v for k, v in named.items() if not v.get("same_as")}   # item 1.6's 8 hold these slots' functions
    rows = {f"{r['class']}:{r['member']}": r for r in args["bindings"]}

    def kind(via):
        return "stack" if via.startswith(("[", "s")) else "float" if via.startswith("xmm") else "int"
    extra, found, missed = [], 0, []
    for (decl, slot), v in sorted(named.items()):
        passed = {(p["position"], kind(p["via"])) for ev in v["evidence"] for f in rows[ev]["flows"]
                  if f["target"] == {"kind": "slot", "slot": slot} for p in f["params"] + f.get("live", [])
                  if p["position"] >= 2}
        names, _whole = _slot(resolved, view, decl, slot)
        read = {(POSITION.get(n) or int(n[1:]), kind(n)) for n in names}
        extra += [f"{v['name']} {x}" for x in sorted(read - passed)]
        found += len(read & passed)
        missed += [v["name"] for _x in passed - read]
    assert (len(named), extra, found) == (56, [], 50)
    assert sorted(missed) == ["DebugEnter", "DebugExit", "GetTriggeringCharacter", "GetTriggeringCharacter",
                              "GetTriggeringObject", "GetTriggeringObject", "SetDepthOfFieldToDefaults",
                              "SetMotionBlur", "SetMotionBlur", "SetMotionBlur"]


def _verdicts(build):
    """Every unnamed declared slot's list as the committed slot_params and calls prove it: (the positions
    surely read, by name, whether the list is whole)."""
    from sdkgen import derive
    classes, view, plan, binds, args = _catalog(build)
    calls = callers(view, plan, args)
    resolved = settled(view, plan, args, calls)
    named, _conflicts = derive.slot_names(view, plan, binds)
    out = {}
    for decl, slots in plan.items():
        for slot in slots:
            dtor = slot == 0 and view[decl]["parent"] is None and (view[decl].get("vtable") or {}).get("destructor")
            if (decl, slot) not in named and not dtor:
                names, whole = _slot(resolved, view, decl, slot, calls.get((decl, slot), ()))
                out[(decl, slot)] = (tuple(sorted(names)), whole)
    return out, classes, args["slot_params"]


def test_the_committed_slot_params():
    """arguments.json's slot_params on both builds (2026-12-22): the builds read the same surely in
    every class's every slot, and prove the same list for each of the 327 unnamed slots: 257 complete
    (187 of them `()`), 42 with a lower bound, 28 with nothing, 173 positions in all. Before the calls on
    known objects were held to what the slots called take (slotproof.settled) and what a call leaves unset
    ended a list, 191 of 346 were complete."""
    from sdkgen.slotparams import POSITION
    steam, steam_classes, steam_params = _verdicts("steam-1.21")
    gog, gog_classes, gog_params = _verdicts("gog-1.21")
    assert compare(steam_params, steam_classes, gog_params, gog_classes) == []
    assert steam == gog and len(steam) == 327
    whole = [names for names, w in steam.values() if w]
    assert (len(whole), sum(1 for n in whole if not n)) == (257, 187)
    assert sum(len({POSITION.get(n) or int(n[1:]) for n in names}) for names, _w in steam.values()) == 173
