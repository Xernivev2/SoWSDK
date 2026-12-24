# SPDX-License-Identifier: MIT
"""Where every Lua argument goes (sdkgen/argflow.py, arguments.py, flowgraph.py, globalobj.py).

Without an exe: the rules that need no image (what a branch chose, stack moves, the controls, the
merge of a call site's paths) and, on hand-assembled code checked against capstone first, control
flow and the constant propagation behind a global's stores. Against the Steam exe: one binding
per method, values measured 2026-12-15; GOG must read every binding the same way.
"""

import collections
import types

import pytest

from sdkgen import luastack
from sdkgen.argflow import ArgFlow
from sdkgen.argvalues import TMP
from sdkgen.arguments import compare_arguments, control, read_arguments, to_json
from sdkgen.bindings import BindingReader
from sdkgen.derive import thin_virtuals
from sdkgen.flowgraph import FlowGraph, null_store
from sdkgen.globalobj import GlobalObjects
from sdkgen.insns import Decoder
from sdkgen.vtables import BLOCK_CAP

BASE = 0x140000000
H = bytes.fromhex


def rel(op, at, target, n=4):
    return op + (target - (at + len(op) + n)).to_bytes(n, "little", signed=True)


# -- without an exe: hand-assembled code --------------------------------------------------------
G = 0x5000                                     # a global pointer, past the code
TEARDOWN, LOOPED, SETTER, ALLOC, CTOR, JUMPS, PART, MEET, LONG = (0x1000, 0x1100, 0x1200, 0x1300, 0x1310, 0x1400,
                                                                  0x1500, 0x1600, 0x2000)
CTOR2 = 0x1320
FWD, HANDS = 0x1800, 0x1810                     # a callee that hands its parameters to a pointer
DIAMONDS = 0x1900                               # eight branches in a row, then a read: 256 combinations


def _diamonds():
    """test r10d, r10d; je over one write: eight times, each writing another parameter register (edx,
    r8d, r9d, ecx, xmm0-3); then eighty nops, mov eax, edx; ret. rdx is read unwritten on the paths
    that jumped over its write."""
    writes = ["ba01000000", "41b801000000", "41b901000000", "b901000000", "0f57c0", "0f57c9", "0f57d2", "0f57db"]
    code = b"".join(H("4585d2") + bytes([0x74, len(H(w))]) + H(w) for w in writes)
    return code + H("90" * 80 + "89d0" + "c3")
# one global per way globalobj refuses to name what a global holds
UNCONF, LEA, INC, ZERO, TWO_A, TWO_B, ONE, PTRFN = 0x1700, 0x1720, 0x1730, 0x1740, 0x1760, 0x1780, 0x17A0, 0x17C0
G_UNC, G_LEA, G_INC, G_ZERO, G_TWO, G_ONE, G_DATA, G_PTR = (0x5100, 0x5108, 0x5110, 0x5118, 0x5120, 0x5128,
                                                            0x5130, 0x5138)


# globals a record, or an object that stores itself, fills (limit B)
REC, REC2_A, REC2_B, RECB, SELF, NEVER, CLEAR = 0x1A00, 0x1A30, 0x1A60, 0x1A90, 0x1AC0, 0x1AD0, 0x1AF0
KEY, LOOKUP, FATAL = 0x1B00, 0x1B10, 0x1B20
LEAF = 0x1B21                                   # right after FATAL's ret: no padding, no .pdata row
G_LEAF = 0x5168
SW, SW2, SW3 = 0x1C00, 0x1C40, 0x1C80           # switches (MSVC's jump tables): direct, two-level, refused
G_SW, G_SW2, G_SW3 = 0x5170, 0x5178, 0x5180
ORD, G_ORD = 0x1D00, 0x5188                     # nop; mov rax, [rip + G_ORD]; ret, and a call's target at +3
PACK, G_PACK = 0x1B29, 0x5190                   # packed right after LEAF's ret: nothing points at it
MEMB, G_MEMB = 0x1D10, 0x5198                   # stores a member of the object it is called on
# after a function that ends in ud2 (no padding, no ret or jmp before them): reached only by a jump
# from a function after it, or only through a pointer stored in data
UD, COLD, UD2F, LEAF2, JMPR = 0x1D30, 0x1D32, 0x1D50, 0x1D52, 0x1E00
G_COLD, G_LEAF2 = 0x51A0, 0x51A8
UD3, UD4, HOME = 0x1D60, 0x1D70, 0x1D80        # after ud2: a store, a load no decoding reaches; a frame
G_UNW, G_RDONLY, G_HOME = 0x51B0, 0x51B8, 0x51C0
FCALL, G_FC = 0x1DB0, 0x51C8                    # this saved where the callee's home space is, then a call
OUTP, G_OUT = 0x1DD0, 0x51D0                    # this saved in a frame slot whose address a call is given
OUTP2, G_OUT2 = 0x1E10, 0x51D8                  # this saved 8 bytes above the frame address a call is given
# parameter registers saved in the home slots: a variadic report that crashes, its caller, a slot
# read back, an address in the home area (va_start), a frame register, a tail jump
REPORT, ASSERTS, KEEPS, VARARGS, FRAMED, TAILS, TAILED = 0x1E40, 0x1E60, 0x1E80, 0x1EA0, 0x1EC0, 0x1EE0, 0x1F00
FRAMED2 = 0x1F10
NOROW, NOROW2, NOROW3 = 0x1F30, 0x1F40, 0x1F48   # no .pdata row: calls, moves the stack, tail-jumps
TEXT_SIZE = 0x48


def _switch(at, g, entries, case1="488b05"):
    """cmp ecx, 2; ja dflt; lea rdx, [rip - x] (the image base); mov eax, [rdx + rcx*4 + table];
    add rax, rdx; jmp rax; case 0: ret; case 1: mov rax, [rip + g] (or a store); ret; case 2: ret;
    dflt: ret; the table (its entries' RVAs) at +0x28"""
    return (H("83f902" "771d") + rel(H("488d15"), at + 5, 0) + H("8b848a") + (at + 0x28).to_bytes(4, "little")
            + H("4801d0" "ffe0" "c3") + rel(H(case1), at + 0x19, g) + H("c3c3c3") + H("cc" * 5)
            + b"".join(e.to_bytes(4, "little") for e in entries))


def _switch2(at, g):
    """cmp ecx, 3; ja dflt; lea rdx, [rip - x]; movzx eax, byte [rdx + rcx + bytes];
    mov ecx, [rdx + rax*4 + table]; add rcx, rdx; jmp rcx; case A: ret; case B: mov rax, [rip + g];
    ret; dflt: ret; the byte table (0, 1, 1, 0) at +0x2C, the table at +0x30"""
    return (H("83f903" "7724") + rel(H("488d15"), at + 5, 0) + H("0fb6840a") + (at + 0x2C).to_bytes(4, "little")
            + H("8b8c82") + (at + 0x30).to_bytes(4, "little") + H("4801d1" "ffe1" "c3")
            + rel(H("488b05"), at + 0x21, g) + H("c3c3") + H("cc" * 2) + bytes([0, 1, 1, 0])
            + (at + 0x20).to_bytes(4, "little") + (at + 0x21).to_bytes(4, "little"))
G_REC, G_REC2, G_RECB, G_SELF, G_AV = 0x5140, 0x5148, 0x5150, 0x5158, 0x5160
NAMES = 0x6000                                  # data: "Quest/Quests", "Faction/Definition", bytes no text
TEXT = {NAMES: b"Quest/Quests\0", NAMES + 0x10: b"Faction/Definition\0", NAMES + 0x30: b"\x01\x02\0",
        NAMES + 0x38: (BASE + LEAF).to_bytes(8, "little"),           # a table's slot: LEAF's address
        NAMES + 0x40: (BASE + LEAF2).to_bytes(8, "little")}


def _record(at, g, name):
    """mov r11, [rbx + 0x18]; lea rdx, [rip + name]; lea rcx, [rbp + 0xb0]; call KEY; mov rdx, rax;
    mov rcx, r11; call LOOKUP; mov [rip + g], rax; ret (Steam's record caches, 0x1B0B417 on)"""
    return (H("4c8b5b18") + rel(H("488d15"), at + 4, name) + H("488d8db0000000") + rel(H("e8"), at + 18, KEY)
            + H("4889c2" "4c89d9") + rel(H("e8"), at + 29, LOOKUP) + rel(H("488905"), at + 34, g) + H("c3"))


def _setter(at, ctor, g):
    """mov ecx, 0x18; call ALLOC; mov rcx, rax; call ctor; mov [rip + g], rax; ret"""
    return (H("b918000000") + rel(H("e8"), at + 5, ALLOC) + H("4889c1") + rel(H("e8"), at + 0xD, ctor)
            + rel(H("488905"), at + 0x12, g) + H("c3"))


def _functions():
    return {
        # r15 is zeroed first and written again only after the store: the store stores zero
        TEARDOWN: H("4531ff" "85c9" "7407") + rel(H("4c893d"), TEARDOWN + 7, G) + H("4c8dbf70030000") + H("c3"),
        # the same store, but a back edge brings it another r15: nothing is known
        LOOPED: H("4531ff") + rel(H("4c893d"), LOOPED + 3, G) + H("4c8dbf70030000" "85c9" "75ee") + H("c3"),
        # an object made on fresh memory, then stored
        SETTER: H("b918000000") + rel(H("e8"), SETTER + 5, ALLOC) + H("4889c1") + rel(H("e8"), SETTER + 0xD, CTOR)
        + rel(H("488905"), SETTER + 0x12, G) + H("c3"),
        ALLOC: H("c3"), CTOR: H("c3"),
        # a branch; a jump inside the function; a jump to a part of the same function
        JUMPS: H("85c9" "7402" "eb0a") + rel(H("e9"), JUMPS + 6, PART) + H("cc" * 5) + rel(H("e9"), JUMPS + 0x10, CTOR),
        PART: H("c3"),
        # two paths reach the store, one with r15 zero, one with r15 unknown (walked first)
        MEET: H("85c9" "7405" "4531ff" "eb03" "4c8bf8") + rel(H("4c893d"), MEET + 0xC, G) + H("c3"),
        LONG: H("90" * (2 * BLOCK_CAP)) + H("c3"),
        CTOR2: H("c3"),
        # a place no decoding reaches: the jmp skips the bytes that read like [rip + disp32]
        UNCONF: H("eb05" "05") + (G_UNC - (UNCONF + 7)).to_bytes(4, "little", signed=True) + H("c3"),
        LEA: rel(H("488d05"), LEA, G_LEA) + H("c3"),
        INC: rel(H("48ff05"), INC, G_INC) + H("c3"),
        ZERO: H("31c0") + rel(H("488905"), ZERO + 2, G_ZERO) + H("c3"),
        TWO_A: _setter(TWO_A, CTOR, G_TWO), TWO_B: _setter(TWO_B, CTOR2, G_TWO),
        ONE: _setter(ONE, CTOR, G_ONE),
        # reached only through a pointer: no call or jump names it; int3 padding comes before it
        PTRFN: rel(H("488905"), PTRFN, G_PTR) + H("c3"),
        # reads [rcx], then calls through the table it found: every other register is handed on
        FWD: H("488b01" "ff5008" "c3"),
        # writes edx, then jumps to FWD: hands on what FWD does, but rdx is its own
        HANDS: H("ba01000000") + rel(H("e9"), HANDS + 5, FWD),
        DIAMONDS: _diamonds(),
        REC: _record(REC, G_REC, NAMES), REC2_A: _record(REC2_A, G_REC2, NAMES),
        REC2_B: _record(REC2_B, G_REC2, NAMES + 0x10), RECB: _record(RECB, G_RECB, NAMES + 0x30),
        # stores the object it is called on (a singleton that registers itself)
        SELF: rel(H("48890d"), SELF, G_SELF) + H("c3"),
        # mov rax, rcx; test edx, edx; jne bad; ok: mov [rip + G_AV], rax; ret; bad: call FATAL; jmp ok
        # (CAvianMgr's: the report of a second instance, laid out after the ret)
        NEVER: H("4889c8" "85d2" "7508") + rel(H("488905"), NEVER + 7, G_AV) + H("c3")
        + rel(H("e8"), NEVER + 15, FATAL) + H("ebf1"),
        KEY: H("c3"), LOOKUP: H("c3"), FATAL: H("c3"),
        # reached only through the pointer stored at NAMES + 0x38: mov rax, [rip + G_LEAF]; ret
        LEAF: rel(H("488b05"), LEAF, G_LEAF) + H("c3"),
        SW: _switch(SW, G_SW, (SW + 0x18, SW + 0x19, SW + 0x21)), SW2: _switch2(SW2, G_SW2),
        SW3: _switch(SW3, G_SW3, (SW3 + 0x18, NAMES, SW3 + 0x21), "488905"),   # an entry outside code
        ORD: H("90") + rel(H("488905"), ORD + 1, G_ORD) + H("c3"),
        PACK: rel(H("488905"), PACK, G_PACK) + H("c3"),
        # mov rax, [rcx + 0x60]; mov [rip + G_MEMB], rax; ret
        MEMB: H("488b4160") + rel(H("488905"), MEMB + 4, G_MEMB) + H("c3"),
        UD: H("0f0b"), COLD: rel(H("488905"), COLD, G_COLD) + H("c3"),
        UD2F: H("0f0b"), LEAF2: rel(H("488905"), LEAF2, G_LEAF2) + H("c3"),
        JMPR: rel(H("e9"), JMPR, COLD),
        UD3: H("0f0b") + rel(H("488905"), UD3 + 2, G_UNW) + H("c3"),         # mov [rip + G_UNW], rax
        UD4: H("0f0b") + rel(H("488b05"), UD4 + 2, G_RDONLY) + H("c3"),      # mov rax, [rip + G_RDONLY]
        # mov [rsp + 8], rcx; push rbp; push rsi; mov rbp, rsp; sub rsp, 0x20; call KEY;
        # mov rcx, [rbp + 0x18] (this, from its home slot); mov [rip + G_HOME], rcx; add rsp, 0x20;
        # pop rsi; pop rbp; ret
        HOME: H("48894c2408" "55" "56" "488bec" "4883ec20") + rel(H("e8"), HOME + 0xE, KEY) + H("488b4d18")
        + rel(H("48890d"), HOME + 0x17, G_HOME) + H("4883c420" "5e" "5d" "c3"),
        # sub rsp, 0x28; mov [rsp + 8], rcx; call KEY; mov rax, [rsp + 8]; mov [rip + G_FC], rax;
        # add rsp, 0x28; ret
        FCALL: H("4883ec28" "48894c2408") + rel(H("e8"), FCALL + 9, KEY) + H("488b442408")
        + rel(H("488905"), FCALL + 0x13, G_FC) + H("4883c428" "c3"),
        # sub rsp, 0x38; mov [rsp + 0x20], rcx; lea rcx, [rsp + 0x20]; call KEY; mov rax, [rsp + 0x20];
        # mov [rip + G_OUT], rax; add rsp, 0x38; ret
        OUTP: H("4883ec38" "48894c2420" "488d4c2420") + rel(H("e8"), OUTP + 0xE, KEY) + H("488b442420")
        + rel(H("488905"), OUTP + 0x18, G_OUT) + H("4883c438" "c3"),
        # sub rsp, 0x38; mov [rsp + 0x28], rcx; lea rcx, [rsp + 0x20]; call KEY; mov rax, [rsp + 0x28];
        # mov [rip + G_OUT2], rax; add rsp, 0x38; ret
        OUTP2: H("4883ec38" "48894c2428" "488d4c2420") + rel(H("e8"), OUTP2 + 0xE, KEY) + H("488b442428")
        + rel(H("488905"), OUTP2 + 0x18, G_OUT2) + H("4883c438" "c3"),
        # mov [rsp + 0x10], rdx; mov [rsp + 0x18], r8; mov [rsp + 0x20], r9; mov dword ptr [0], 0; ret
        REPORT: H("4889542410" "4c89442418" "4c894c2420" "c704250000000000000000" "c3"),
        ASSERTS: H("31c9") + rel(H("e8"), ASSERTS + 2, REPORT) + H("c3"),     # xor ecx, ecx; call REPORT
        # mov [rsp + 0x18], r8d; push rbx; sub rsp, 0x20; mov eax, [rsp + 0x40]; add rsp, 0x20; pop rbx
        KEEPS: H("4489442418" "53" "4883ec20" "8b442440" "4883c420" "5b" "c3"),
        # the report's three saves; lea rax, [rsp + 0x18]; ret
        VARARGS: H("4889542410" "4c89442418" "4c894c2420" "488d442418" "c3"),
        # mov [rsp + 0x20], r9; push rbp; mov rbp, rsp; mov eax, [rbp + 0x28]; pop rbp; ret
        FRAMED: H("4c894c2420" "55" "4889e5" "8b4528" "5d" "c3"),
        # mov [rsp + 0x20], r9; push rbp; lea rbp, [rsp - 0x10]; mov eax, [rbp + 0x38]; pop rbp; ret
        FRAMED2: H("4c894c2420" "55" "488d6c24f0" "8b4538" "5d" "c3"),
        NOROW: rel(H("e8"), NOROW, KEY) + H("c3"),                         # call KEY; ret
        NOROW2: H("53" "5b" "c3"),                                         # push rbx; pop rbx; ret
        NOROW3: H("85c9") + rel(H("0f85"), NOROW3 + 2, SETTER) + H("c3"),  # test ecx, ecx; jne SETTER; ret
        TAILS: H("4c894c2420") + rel(H("e9"), TAILS + 5, TAILED),          # mov [rsp + 0x20], r9; jmp TAILED
        TAILED: H("8b442420" "c3"),                                       # mov eax, [rsp + 0x20]; ret
        # and qword ptr [rip + G_SELF], 0; ret (the singleton's destructor empties the global)
        CLEAR: H("488325") + (G_SELF - (CLEAR + 8)).to_bytes(4, "little", signed=True)
        + H("00" "c3"),
    }


class _PE:
    image_base = BASE
    # (begin, end, primary): PART is cold code chained to JUMPS
    ROWS = [(TEARDOWN, 0x1016, TEARDOWN), (LOOPED, 0x1116, LOOPED), (SETTER, 0x121A, SETTER),
            (ALLOC, 0x1301, ALLOC), (CTOR, 0x1311, CTOR), (JUMPS, 0x1420, JUMPS), (PART, 0x1501, JUMPS),
            (MEET, 0x1614, MEET), (CTOR2, 0x1321, CTOR2), (UNCONF, 0x1709, UNCONF), (LEA, 0x1728, LEA),
            (INC, 0x1738, INC), (ZERO, 0x174A, ZERO), (TWO_A, 0x177A, TWO_A), (TWO_B, 0x179A, TWO_B),
            (ONE, 0x17BA, ONE), (FWD, 0x1807, FWD), (HANDS, 0x181A, HANDS),
            (DIAMONDS, DIAMONDS + len(_diamonds()), DIAMONDS),
            (REC, REC + 0x2A, REC), (REC2_A, REC2_A + 0x2A, REC2_A), (REC2_B, REC2_B + 0x2A, REC2_B),
            (RECB, RECB + 0x2A, RECB), (SELF, SELF + 8, SELF), (NEVER, NEVER + 0x16, NEVER),
            (KEY, KEY + 1, KEY), (LOOKUP, LOOKUP + 1, LOOKUP), (FATAL, FATAL + 1, FATAL), (CLEAR, CLEAR + 9, CLEAR),
            (SW, SW + 0x34, SW), (SW2, SW2 + 0x38, SW2), (SW3, SW3 + 0x34, SW3), (ORD, ORD + 9, ORD),
            (MEMB, MEMB + 0xC, MEMB), (UD, UD + 2, UD), (UD2F, UD2F + 2, UD2F), (JMPR, JMPR + 5, JMPR),
            (UD3, UD3 + 2, UD3), (UD4, UD4 + 2, UD4), (HOME, HOME + 0x25, HOME), (FCALL, FCALL + 0x1F, FCALL), (OUTP, OUTP + 0x24, OUTP), (OUTP2, OUTP2 + 0x24, OUTP2),
            (REPORT, REPORT + 0x1B, REPORT), (ASSERTS, ASSERTS + 8, ASSERTS), (KEEPS, KEEPS + 0x14, KEEPS),
            (VARARGS, VARARGS + 0x15, VARARGS), (FRAMED, FRAMED + 0xE, FRAMED), (TAILS, TAILS + 0xA, TAILS),
            (TAILED, TAILED + 5, TAILED), (FRAMED2, FRAMED2 + 0x10, FRAMED2),
            (LONG, LONG + 2 * BLOCK_CAP + 1, LONG)]

    def __init__(self, funcs):
        self.code = bytearray(b"\xcc" * (LONG - 0x1000 + 2 * BLOCK_CAP + 0x10))
        for at, body in funcs.items():
            self.code[at - 0x1000:at - 0x1000 + len(body)] = body
        self.sections = [types.SimpleNamespace(rva=0x1000, vsize=len(self.code), raw_size=len(self.code),
                                               executable=True),
                         types.SimpleNamespace(rva=NAMES, vsize=TEXT_SIZE, raw_size=TEXT_SIZE, executable=False)]
        self.text = bytearray(TEXT_SIZE)
        for at, b in TEXT.items():
            self.text[at - NAMES:at - NAMES + len(b)] = b
        # the file: the code, then data that holds G_DATA's address
        self.data = bytes(self.code) + (BASE + G_DATA).to_bytes(8, "little")

    def section_raw(self, section):
        return bytes(self.code) if section.executable else bytes(self.text)

    def is_exec(self, rva):
        return 0x1000 <= rva < 0x1000 + len(self.code)

    def section_of(self, rva):
        return self.sections[0] if self.is_exec(rva) else self.sections[1] if NAMES <= rva < NAMES + TEXT_SIZE else None

    def read(self, rva, n):
        if NAMES <= rva < NAMES + TEXT_SIZE:
            return bytes(self.text[rva - NAMES:rva - NAMES + n])
        lo = rva - 0x1000
        return bytes(self.code[lo:lo + n]) if 0 <= lo < len(self.code) else b""

    def cstr(self, rva, cap=128):
        raw = self.read(rva, cap).split(b"\0")[0]
        return raw.decode("ascii") if raw else None

    def function_of(self, rva):
        for begin, end, primary in self.ROWS:
            if begin <= rva < end:
                return primary, end
        return None

    def function_entries(self):
        return [r[0] for r in self.ROWS]


@pytest.fixture(scope="module")
def synthetic():
    funcs = _functions()
    pe = _PE(funcs)
    md = Decoder()

    def text(at, n):
        return [f"{i.address - BASE:#x} {i.mnemonic} {i.op_str}".strip() for i in md.disasm(pe.read(at, n), BASE + at)]
    assert text(TEARDOWN, 0x16) == ["0x1000 xor r15d, r15d", "0x1003 test ecx, ecx", f"0x1005 je {BASE + 0x100E:#x}",
                                    "0x1007 mov qword ptr [rip + 0x3ff2], r15", "0x100e lea r15, [rdi + 0x370]",
                                    "0x1015 ret"]
    assert text(LOOPED, 0x16) == ["0x1100 xor r15d, r15d", "0x1103 mov qword ptr [rip + 0x3ef6], r15",
                                  "0x110a lea r15, [rdi + 0x370]", "0x1111 test ecx, ecx",
                                  f"0x1113 jne {BASE + 0x1103:#x}", "0x1115 ret"]
    assert text(SETTER, 0x1A) == ["0x1200 mov ecx, 0x18", f"0x1205 call {BASE + ALLOC:#x}", "0x120a mov rcx, rax",
                                  f"0x120d call {BASE + CTOR:#x}", "0x1212 mov qword ptr [rip + 0x3de7], rax",
                                  "0x1219 ret"]
    assert text(JUMPS, 0xB) == ["0x1400 test ecx, ecx", f"0x1402 je {BASE + 0x1406:#x}", f"0x1404 jmp {BASE + 0x1410:#x}",
                                f"0x1406 jmp {BASE + PART:#x}"]
    assert text(JUMPS + 0x10, 5) == [f"0x1410 jmp {BASE + CTOR:#x}"]
    assert text(MEET, 0x14) == ["0x1600 test ecx, ecx", f"0x1602 je {BASE + 0x1609:#x}", "0x1604 xor r15d, r15d",
                                f"0x1607 jmp {BASE + 0x160C:#x}", "0x1609 mov r15, rax",
                                "0x160c mov qword ptr [rip + 0x39ed], r15", "0x1613 ret"]
    # decoded from 0x1702, the bytes read `add eax, imm32`: the disp32 the scan sees is in no instruction
    assert text(UNCONF, 2) == [f"0x1700 jmp {BASE + 0x1707:#x}"] and text(UNCONF + 2, 5) == ["0x1702 add eax, 0x39f9"]
    assert [x.split(" ", 1)[1] for x in text(LEA, 7) + text(INC, 7) + text(ZERO, 9) + text(PTRFN, 7)] == \
        ["lea rax, [rip + 0x39e1]", "inc qword ptr [rip + 0x39d9]", "xor eax, eax",
         "mov qword ptr [rip + 0x39cf], rax", "mov qword ptr [rip + 0x3971], rax"]
    assert text(TWO_B, 0x1A)[3] == f"0x178d call {BASE + CTOR2:#x}"
    assert text(FWD, 7) == ["0x1800 mov rax, qword ptr [rcx]", "0x1803 call qword ptr [rax + 8]", "0x1806 ret"]
    assert text(HANDS, 10) == ["0x1810 mov edx, 1", f"0x1815 jmp {BASE + FWD:#x}"]
    assert text(DIAMONDS, 0x10) == ["0x1900 test r10d, r10d", f"0x1903 je {BASE + 0x190A:#x}", "0x1905 mov edx, 1",
                                    "0x190a test r10d, r10d", f"0x190d je {BASE + 0x1915:#x}"]
    assert text(DIAMONDS + len(_diamonds()) - 3, 3) == ["0x199a mov eax, edx", "0x199c ret"]
    assert [x.split(" ", 1)[1] for x in text(REC, 0x2A)] == [
        "mov r11, qword ptr [rbx + 0x18]", "lea rdx, [rip + 0x45f5]", "lea rcx, [rbp + 0xb0]",
        f"call {BASE + KEY:#x}", "mov rdx, rax", "mov rcx, r11", f"call {BASE + LOOKUP:#x}",
        "mov qword ptr [rip + 0x3717], rax", "ret"]
    assert [x.split(" ", 1)[1] for x in text(NEVER, 0x16)] == [
        "mov rax, rcx", "test edx, edx", f"jne {BASE + NEVER + 15:#x}", "mov qword ptr [rip + 0x3682], rax",
        "ret", f"call {BASE + FATAL:#x}", f"jmp {BASE + NEVER + 7:#x}"]
    assert text(CLEAR, 9) == ["0x1af0 and qword ptr [rip + 0x3660], 0", "0x1af8 ret"]
    assert text(FATAL, 9) == ["0x1b20 ret", "0x1b21 mov rax, qword ptr [rip + 0x3640]", "0x1b28 ret"]
    assert [x.split(" ", 1)[1] for x in text(SW, 0x23)] == [
        "cmp ecx, 2", f"ja {BASE + SW + 0x22:#x}", "lea rdx, [rip - 0x1c0c]", "mov eax, dword ptr [rdx + rcx*4 + 0x1c28]",
        "add rax, rdx", "jmp rax", "ret", "mov rax, qword ptr [rip + 0x3550]", "ret", "ret", "ret"]
    assert [x.split(" ", 1)[1] for x in text(SW2, 0x2A)] == [
        "cmp ecx, 3", f"ja {BASE + SW2 + 0x29:#x}", "lea rdx, [rip - 0x1c4c]", "movzx eax, byte ptr [rdx + rcx + 0x1c6c]",
        "mov ecx, dword ptr [rdx + rax*4 + 0x1c70]", "add rcx, rdx", "jmp rcx", "ret",
        "mov rax, qword ptr [rip + 0x3510]", "ret", "ret"]
    assert [x.split(" ", 1)[1] for x in text(ORD + 3, 5)] == ["add eax, 0x3480"]     # from inside the mov
    assert text(PACK, 8) == ["0x1b29 mov qword ptr [rip + 0x3660], rax", "0x1b30 ret"]
    assert text(UD, 0xA) == ["0x1d30 ud2", "0x1d32 mov qword ptr [rip + 0x3467], rax", "0x1d39 ret"]
    assert text(JMPR, 5) == [f"0x1e00 jmp {BASE + COLD:#x}"]
    assert [x.split(" ", 1)[1] for x in text(OUTP, 0x24)] == [
        "sub rsp, 0x38", "mov qword ptr [rsp + 0x20], rcx", "lea rcx, [rsp + 0x20]", f"call {BASE + KEY:#x}",
        "mov rax, qword ptr [rsp + 0x20]", "mov qword ptr [rip + 0x33e1], rax", "add rsp, 0x38", "ret"]
    assert [x.split(" ", 1)[1] for x in text(HOME, 0x25)] == [
        "mov qword ptr [rsp + 8], rcx", "push rbp", "push rsi", "mov rbp, rsp", "sub rsp, 0x20",
        f"call {BASE + KEY:#x}", "mov rcx, qword ptr [rbp + 0x18]", "mov qword ptr [rip + 0x3422], rcx",
        "add rsp, 0x20", "pop rsi", "pop rbp", "ret"]
    ns = types.SimpleNamespace(pe=pe, md=md, _blocks={}, entries=set(funcs) - {PTRFN, LEAF, PACK, COLD, LEAF2} | {ORD + 3})
    ns._block = types.MethodType(BindingReader._block, ns)
    return ns


def test_successors_follow_the_function(synthetic):
    fg = FlowGraph(synthetic)
    blk = synthetic._block
    assert fg.successors(blk(JUMPS), JUMPS) == [0x1404, 0x1406]        # a branch: both sides
    assert fg.successors(blk(0x1404), JUMPS) == [0x1410]                # a jump inside the function
    assert fg.successors(blk(0x1410), JUMPS) == []                      # a jump to another function's entry
    assert fg.successors(blk(0x1410), JUMPS, follow_tail=True) == [CTOR]
    assert fg.successors(blk(0x1406), JUMPS) == [PART]                  # PART is chained to JUMPS: a jump
    assert fg.successors(blk(0x1406), None) == []                       # seen from no function: a tail call
    assert fg.targets(JUMPS) == frozenset({0x1406, 0x1410, PART})      # the tail call's target is none


def test_a_switch_goes_to_its_cases(synthetic):
    """MSVC's jump table after `cmp i, n; ja default`: the n + 1 entries are where the bound check's
    block goes too (flowgraph.cases), directly or through a byte table of indices; a table with an
    entry outside code is no table. A switch's case is reached, so its reference is confirmed."""
    fg, blk = FlowGraph(synthetic), synthetic._block
    assert fg.successors(blk(SW), SW) == [SW + 5, SW + 0x22, SW + 0x18, SW + 0x19, SW + 0x21]
    assert fg.successors(blk(SW2), SW2) == [SW2 + 5, SW2 + 0x29, SW2 + 0x20, SW2 + 0x21]
    assert fg.successors(blk(SW3), SW3) == [SW3 + 5, SW3 + 0x22]
    assert GlobalObjects(synthetic).resolve(G_SW)["reason"] == "0 constructors store into it"   # a load, confirmed
    assert GlobalObjects(synthetic).resolve(G_SW2)["reason"] == "0 constructors store into it"
    assert GlobalObjects(synthetic).resolve(G_SW3)["reason"] == \
        f"a reference at {SW3 + 0x1B:#x} no decoded instruction confirms"


def test_a_block_cut_for_length_goes_on(synthetic):
    """No real block is longer than BLOCK_CAP; one that is is cut (the reader checks the cap per
    chunk it decodes, so a little past it), and must not end its path there."""
    blk = synthetic._block(LONG)
    assert BLOCK_CAP <= len(blk) < 2 * BLOCK_CAP and blk[-1].mnemonic == "nop"
    assert FlowGraph(synthetic).successors(blk, LONG) == [LONG + len(blk)]


def test_a_store_to_the_null_page_ends_a_path(synthetic):
    md = synthetic.md
    crash, field, far = (next(md.disasm(H(h), BASE)) for h in
                         ("c70425000000000000000000", "c70000000000", "c704250000020000000000"))
    assert null_store(crash) and not null_store(field) and not null_store(far)
    assert luastack._ends_path(crash) and not luastack._ends_path(field)


@pytest.mark.parametrize("g, reason", [
    (G_UNC, "0 constructors store into it"),               # its place reads as no reference to it
    (G_UNW, f"a reference at {UD3 + 4:#x} no decoded instruction confirms"),   # its bytes read as a store
    (G_RDONLY, "0 constructors store into it"),            # its bytes read only as a load
    (G_FC, f"the store at {FCALL + 0x13:#x} stores a value the walk cannot name"),   # the callee's to write
    (G_OUT, f"the store at {OUTP + 0x18:#x} stores what the call {KEY:#x} left in a frame area it was given "
            "(its type is item 3.4's)"),                   # not the this stored there before the call
    (G_OUT2, f"the store at {OUTP2 + 0x18:#x} stores a value the walk cannot name"),   # the callee may write there
    (G_LEA, "its address is taken at 0x1720"),
    (G_DATA, "its address is stored as data"),
    (G_INC, "a store at 0x1730 (inc) does not say what it stores"),
    (G_ZERO, "0 constructors store into it"),
    (G_TWO, "2 constructors store into it"),
    (G_REC2, "it holds 2 records"),
    (G_RECB, f"the store at {RECB + 34:#x} stores a value the walk cannot name"),   # its key is no text
    (G, "the store at 0x1103 stores a value the walk cannot name"),
    (G_PTR, f"the store at {PTRFN:#x} stores a value the walk cannot name"),   # after int3 padding: confirmed
    (G_LEAF, "0 constructors store into it"),              # right after FATAL's ret, and pointed at
    (G_COLD, f"the store at {COLD:#x} stores a value the walk cannot name"),   # reached only by JMPR's jump (cold code)
    (G_LEAF2, f"the store at {LEAF2:#x} stores a value the walk cannot name"),   # reached only through the pointer to it
    (G_ORD, f"the store at {ORD + 1:#x} stores a value the walk cannot name"),   # decoded by its function, not from inside
    (G_PACK, f"the store at {PACK:#x} stores a value the walk cannot name"),   # decoded from where LEAF ends
    (G_MEMB, f"the store at {MEMB + 4:#x} stores the member at +0x60 of the object {MEMB:#x} is called on "
             "(its type is item 3.4's)"),
])
def test_what_a_global_cannot_be_said_to_hold(synthetic, g, reason):
    got = GlobalObjects(synthetic).resolve(g)
    assert (got["status"], got["reason"]) == ("unresolved", reason)


def test_the_function_an_instruction_is_part_of(synthetic):
    """The one .pdata says, a chained part's too; for a leaf's (no row), the start whose control flow reaches it: after padding, where cold code
    is jumped into, at a stored pointer, packed after another's end; no function's where no decoding reaches it."""
    of = GlobalObjects(synthetic).holder
    assert [of(at) for at in (TEARDOWN + 7, PART, PTRFN, PTRFN + 7, COLD, LEAF2, PACK, PACK + 7)] == \
        [TEARDOWN, JUMPS, PTRFN, PTRFN, JMPR, LEAF2, PACK, PACK]
    assert of(PTRFN + 3) is None and of(UD3 + 2) is None and of(TEARDOWN + 8) == TEARDOWN, "a row's, whatever its flow reaches"


def test_a_global_that_caches_a_record(synthetic):
    """A store of what a call returned, given in rdx the key a call made from a constant string, is
    the record that string names (Steam: 0x45A0E0(db, 0x115B52C(buf, "Quest/Quests")) into
    0x26FFEE0); one that holds two records, or a key made from bytes that are no text, is not."""
    got = GlobalObjects(synthetic).resolve(G_REC)
    assert (got["status"], got["name"], got["lookup"], got["key"]) == ("record", "Quest/Quests", LOOKUP, KEY)
    assert got["stores"] == [(REC + 34, "the record Quest/Quests")]


def test_an_object_that_stores_itself(synthetic):
    """A singleton that registers itself: the function that stores the object it is called on
    builds it (no table here: an object its constructor names). Where the other path first calls a
    function that never returns (the fatal-error report: luastack.raises), that path stores
    nothing; known to return, it leaves its result, and the paths meet on no one value. A
    constructor given fresh memory that stores no table makes an object too."""
    got = GlobalObjects(synthetic).resolve(G_SELF)
    assert (got["status"], got["constructor"]) == ("object", SELF)
    assert got["stores"] == [(SELF, f"the object {SELF:#x} is called on"), (CLEAR, "empties it")]   # and [g], 0
    got = GlobalObjects(synthetic, ends=lambda t: t == FATAL).resolve(G_AV)
    assert (got["status"], got["constructor"]) == ("object", NEVER)
    assert GlobalObjects(synthetic).resolve(G_AV)["reason"] == \
        f"the store at {NEVER + 7:#x} stores a value the walk cannot name"
    one = GlobalObjects(synthetic).resolve(G_ONE)
    assert (one["status"], one["constructor"], one["size"]) == ("object", CTOR, 0x18)
    # this, saved in its home slot at entry, loaded through rbp after two pushes and a call
    home = GlobalObjects(synthetic).resolve(G_HOME)
    assert (home["status"], home["constructor"]) == ("object", HOME)


def test_what_a_store_stores(synthetic):
    go = GlobalObjects(synthetic)
    assert go.values_before(TEARDOWN, [0x1007])[0x1007]["r15"] == ("imm", 0)
    # the store is in two decoded blocks (the entry's and the back edge's): their meet knows nothing
    assert "r15" not in go.values_before(LOOPED, [0x1103])[0x1103]
    assert go.values_before(SETTER, [0x1212])[0x1212]["rax"] == ("ret", CTOR, ("ret", ALLOC, ("imm", 0x18), None), None)
    # one path stores an unknown r15: the store stores no known value, whichever path is walked first
    assert "r15" not in go.values_before(MEET, [0x160C])[0x160C]


def test_branches_in_a_row_are_read_once(synthetic):
    """Eight branches in a row, each writing another parameter register or not, make 256 sets of
    registers written by the end: param_reads walks each block with what every path into it has
    written, so it reads the function whole (rdx is read unwritten on some path) in under 1,000
    instructions. One walk per set would read 256 times the 82-instruction tail, past the
    20,000-instruction budget (the walk gave up at 3,000 before, on three SetVisible's)."""
    af = ArgFlow.__new__(ArgFlow)
    af.r, af.base, af.fg, af._reads, af._fwd = synthetic, BASE, FlowGraph(synthetic), {}, {}
    assert af.param_reads(DIAMONDS) == frozenset({"rdx"})
    assert af.forwarded(DIAMONDS) == frozenset()


def test_what_a_callee_only_hands_on(synthetic):
    """A call through a pointer may read any register its caller has not written, so param_reads
    counts them; forwarded() keeps apart those the function never reads itself."""
    af = ArgFlow.__new__(ArgFlow)
    af.r, af.base, af.fg, af._reads, af._fwd = synthetic, BASE, FlowGraph(synthetic), {}, {}
    every = {"rcx", "rdx", "r8", "r9", "xmm0", "xmm1", "xmm2", "xmm3"}
    assert af.param_reads(FWD) == frozenset(every)
    assert af.forwarded(FWD) == frozenset(every - {"rcx"})              # rcx: read by the load
    assert af.param_reads(HANDS) == frozenset(every - {"rdx"})          # rdx: written first
    assert af.forwarded(HANDS) == frozenset(every - {"rcx", "rdx"})


def test_a_register_loaded_with_a_constant_in_place(synthetic):
    """`or r8d, -1` and `and r8d, 0` load a constant, as `xor r8d, r8d` does: none of what the register held is read. Another mask reads it."""
    def reads(code):
        af = ArgFlow.__new__(ArgFlow)
        af.r = types.SimpleNamespace(pe=synthetic.pe, _block=lambda at: list(Decoder().disasm(H(code), BASE + at)) if at == LEAF else None)
        af.base, af.fg, af._reads, af._fwd = BASE, FlowGraph(synthetic), {}, {}
        return af.param_reads(LEAF)
    assert reads("4183c8ff c3") == reads("4183e000 c3") == reads("4533c0 c3") == reads("4983c8ff c3") == frozenset()
    assert reads("4183c801 c3") == reads("4183e001 c3") == reads("4183f0ff c3") == reads("4533c1 c3") - {"r9"} == {"r8"}, "or 1, and 1, xor -1, xor r8d, r9d"
    assert reads("6683caff c3") == frozenset() and reads("81ca ffff0000 c3") == {"rdx"}, "or dx, -1; or edx, 0xffff"


def test_where_a_function_starts(synthetic):
    """functions.starts_function (item 2.1's check on item 1.7's addresses): a .pdata row's primary
    entry starts a function; a chained part (PART, JUMPS's cold code) or an address inside a function
    does not; where no row holds an address, a leaf starts there (LEAF), and code that calls or
    moves the stack does not; a leaf's jump into a row's code (NOROW3 into SETTER, which calls) is a
    tail jump, not its own code."""
    from sdkgen.functions import starts_function
    def start(rva):
        return starts_function(rva, synthetic.pe.function_of, synthetic._block, BASE)
    assert [start(x) for x in (TEARDOWN, SETTER, LEAF, NOROW3)] == [None] * 4
    assert start(PART) == f"it lies inside the function at {JUMPS:#x}"
    assert start(TEARDOWN + 3) == f"it lies inside the function at {TEARDOWN:#x}"
    assert start(NOROW) == f"no .pdata row holds it, yet it calls ({NOROW:#x})"
    assert start(NOROW2) == f"no .pdata row holds it, yet it moves the stack ({NOROW2:#x})"


def test_a_register_saved_in_its_home_slot(synthetic):
    """A parameter register stored in a home slot is read only where the slot is: the variadic
    fatal-error report saves rdx, r8 and r9 and reads none (so a function that calls it on a cold
    path reads none of them: GameBase::HasScriptTag); a slot read back through rsp, an address in
    the home area (the slots at and above it), a frame register, or a tail jump reads them."""
    af = ArgFlow.__new__(ArgFlow)
    af.r, af.base, af.fg, af._reads, af._fwd = synthetic, BASE, FlowGraph(synthetic), {}, {}
    assert af.param_reads(REPORT) == frozenset()
    assert af.param_reads(ASSERTS) == frozenset()
    assert af.param_reads(KEEPS) == frozenset({"r8"})
    assert af.param_reads(VARARGS) == frozenset({"r8", "r9"})            # rdx: below the address
    assert af.param_reads(FRAMED) == frozenset({"r9"})
    assert af.param_reads(FRAMED2) == frozenset({"r9"})
    assert af.param_reads(TAILED) == frozenset()
    assert af.param_reads(TAILS) == frozenset({"r9"})


# -- without an exe: the rules on states -------------------------------------------------------
def _af():
    return ArgFlow.__new__(ArgFlow)          # join, moved, place and describe read no image


def test_a_thunk_is_walked_as_its_target():
    """A body walked for its stack effect or its stores is walked from where its thunks (`jmp f`
    first) lead: a jump is no call level of its own, so a chain of thunks costs no depth."""
    af = ArgFlow.__new__(ArgFlow)
    chain = {0x10: 0x20, 0x20: 0x30}
    af.se = types.SimpleNamespace(thunk=lambda t: chain.get(t))
    assert af.through_thunks(0x10) == 0x30 and af.through_thunks(0x30) == 0x30
    af.se = types.SimpleNamespace(thunk=lambda t: t)                    # a jump to itself ends it
    assert af.through_thunks(0x40) == 0x40


def test_a_loops_cursor_is_every_element():
    """A loop's cursor (roadmap 1.3's limit): the one register holding the same global path at a
    place's first arrival and at a later one that came back over a backward jump, moved by a
    constant, stands for every element: "8i" (from displacement 0, 8 bytes a pass), "0x10+8i"
    from 0x10. Two branches meeting (no backward jump), two such registers, a register that holds
    another path, or one that holds no path decide nothing."""
    at = ("gp", 0x26FFA98, (0xA60, 0, 0), 0)
    first, again = {"rbx": at, "rsi": ("arg", 2)}, {"rbx": at[:3] + (8,), "rsi": ("arg", 2)}
    assert ArgFlow.stride(first, again, True) == {"rbx": at[:3] + ("8i",), "rsi": ("arg", 2)}
    assert ArgFlow.stride(first, again, False) is None                                # an if and an else meeting
    assert ArgFlow.stride({"rbx": at[:3] + (0x10,)}, {"rbx": at[:3] + (0x18,)}, True)["rbx"][3] == "0x10+8i"
    assert ArgFlow.stride({"rbx": at[:3] + (0x18,)}, {"rbx": at[:3] + (0x10,)}, True)["rbx"][3] == "0x18-8i"
    assert ArgFlow.stride(dict(first, rdi=at), dict(again, rdi=at[:3] + (4,)), True) is None   # two cursors
    assert ArgFlow.stride(first, {"rbx": ("gp", 0x26FFA98, (0xA60, 8), 0)}, True) is None    # another path
    assert ArgFlow.stride(first, {"rbx": ("imm", 8)}, True) is None and ArgFlow.stride(first, first, True) is None


def test_every_element_covers_the_first():
    """The flow through every element of a loop's array (an element index in its owner's path)
    covers the flow its first pass reads at the same site, whose parameters join it; another
    site's, a call outside a loop and another slot are kept."""
    from sdkgen.arguments import every_element

    def flow(site, path, slot=4, in_loop=True, params=()):
        return {"site": site, "params": list(params), "rcx": None,
                "target": {"kind": "table", "owner": {"of": "global", "global": "0x26ffa98", "path": path},
                           "slot": slot, "function": None, "in_loop": in_loop}}
    p1, p2 = {"position": 2, "arg": 1}, {"position": 3, "arg": 2}
    general = flow("0x10", ["0xa60", "0x0", "0x0", "8i"], params=[p1])
    first = flow("0x10", ["0xa60", "0x0", "0x0", "0x0"], params=[p1, p2])
    got = every_element([first, general])
    assert got == [general] and general["params"] == [p1, p2]
    for other in (flow("0x20", ["0xa60", "0x0", "0x0", "0x0"]), flow("0x10", ["0xa60", "0x0", "0x0", "0x8"]),
                  flow("0x10", ["0xa60", "0x0", "0x0", "0x0"], slot=5),
                  flow("0x10", ["0xa60", "0x0", "0x0", "0x0"], in_loop=False)):
        assert other in every_element([other, flow("0x10", ["0xa60", "0x0", "0x0", "8i"])]), other
    for base, index in (("0x10", "0x10+8i"), ("0x18", "0x18-8i"), ("0x0", "-8i")):
        assert every_element([flow("0x10", ["0xa60", base]), flow("0x10", ["0xa60", index])]) == \
            [flow("0x10", ["0xa60", index])], index
    assert len(every_element([flow("0x10", ["0xa60", "0x8"]), flow("0x10", ["0xa60", "0x10+8i"])])) == 2


def test_a_call_given_the_lua_state():
    """Neither build passes the Lua state to a call through self's table, nor to an import from a
    callee: every such call 1.3 met was a register a callee had written (see 1.4's correction).
    The rules stand for code that does: a call through self's table moves the stack as every
    implementation in the class's tables does; an import never touches the Lua stack."""
    from sdkgen.argflow import Res
    from sdkgen.argvalues import SELF, VT
    from sdkgen.bindings import L_STATE
    md = Decoder()
    insn = next(md.disasm(H("ff5020"), BASE + 0x1000))
    assert f"{insn.mnemonic} {insn.op_str}" == "call qword ptr [rax + 0x20]"
    a = _af()
    a.base, a.pushes, a.H, a._clobbers = BASE, [], {}, {}
    a.classes = {"C": {"vtable": {"status": "resolved", "slots": ["0x5000"] * 8}, "children": []}}
    a.import_call = lambda site: False
    a.effect = lambda f, lr="rcx": [1] if f == 0x5000 else None          # the implementation pushes one
    a.param_reads = lambda f, depth=2: frozenset({"rcx", "rdx"})
    a._fwd = {}                                                         # it hands nothing on
    b = types.SimpleNamespace(self_class="C", handler=0x100, site=0)
    st = {"rax": VT, "rcx": SELF, "rdx": L_STATE, "_stk": (1,)}
    a.call(b, 0x100, insn, 0x1000, None, False, st, st["_stk"], None, 0, Res())
    assert st["_stk"] == (1, TMP)
    # inside a callee walk: the Lua state handed to an import moves nothing; to a pointer, it may
    calls = {0x6000: [(0x2000, None, False, {"rdx": L_STATE})], 0x7000: [(0x3000, None, False, {"rdx": L_STATE})]}
    a._uses_l = {}
    a.hr = types.SimpleNamespace(walk=lambda t, d, lreg: types.SimpleNamespace(tops=[], truncated=False,
                                                                                calls=calls[t]))
    a.import_call = lambda site: site == 0x2000
    assert a.uses_l(0x6000, "rdx") is False and a.uses_l(0x7000, "rdx") is True


def test_what_a_call_left_in_a_frame_area():
    """A call given rsp + 0x40 owns what lies from there to the next frame address taken (here
    0x60), until the handler stores there itself; where two calls' areas meet, the later one."""
    af = _af()
    call_a, call_b = ("call", "0xa"), ("call", "0xb")
    st = {("out", 0x40): (call_a, "rcx", 0x60, 3), ("wrote", 0x48): 2, ("wrote", 0x50): 3}
    assert af.output_of(("stk", 0x44), st) == ("output", call_a, "rcx", 4)
    assert af.output_of(("stk", 0x48), st) == ("output", call_a, "rcx", 8)      # stored before the call
    assert af.output_of(("stk", 0x50), st) is None                               # stored after it
    assert af.output_of(("stk", 0x60), st) is None and af.output_of(("stk", 0x3c), st) is None
    st[("out", 0x44)] = (call_b, "rdx", 0x60, 5)
    assert af.output_of(("stk", 0x48), st) == ("output", call_b, "rdx", 4)


def test_a_store_ends_what_a_call_left():
    """Read from a frame area a call was given, a dword is what the call left there, until the
    handler stores something of its own there."""
    from sdkgen.argflow import Res
    from sdkgen.vtables import mnemonic
    md = Decoder()
    read = next(md.disasm(H("8b442450"), BASE + 0x1000))
    store = next(md.disasm(H("894c2450"), BASE + 0x1004))
    assert (f"{read.mnemonic} {read.op_str}", f"{store.mnemonic} {store.op_str}") == \
        ("mov eax, dword ptr [rsp + 0x50]", "mov dword ptr [rsp + 0x50], ecx")
    af = _af()
    af.base = BASE
    st = {("out", 0x40): (("call", "0xa"), "rcx", 0x80, 1), "_gen": 1}
    af.step(read, mnemonic(read), read.operands, st, Res())
    assert st["rax"] == ("ret", ("output", ("call", "0xa"), "rcx", 0x10), "mem", (), 4)
    af.step(store, mnemonic(store), store.operands, st, Res())
    af.step(read, mnemonic(read), read.operands, st, Res())
    assert st.get("rax") is None                        # what the handler stored is not known


def test_a_push_helper_with_a_tag_is_its_own_push():
    """A push helper whose tag is known but that pushes no value register (nil, say) is one push of
    its own: its record is its tag, and it is not walked inside. (GameBase:GetName's
    lua_pushlstring was one until its value register was read.)"""
    from sdkgen.argflow import Res
    from sdkgen.bindings import L_STATE
    md = Decoder()
    insn = next(md.disasm(rel(H("e8"), 0x1000, 0x5000), BASE + 0x1000))
    assert f"{insn.mnemonic} {insn.op_str}" == f"call {BASE + 0x5000:#x}"
    a = _af()
    a.base, a.pushes, a._clobbers, a._fwd, a.classes = BASE, [], {}, {}, {}
    a.H = {0x5000: {"kind": "push", "tag": 0, "lua_type": "nil", "register": None}}
    a.se = types.SimpleNamespace(thunk=lambda t: None, is_api=lambda t: False)
    a.effect = lambda f, lr="rcx": [1] if f == 0x5000 else None
    a.uses_l = lambda t, lr: True
    a.import_call = lambda site: False
    a.param_reads = lambda f, depth=2: frozenset({"rcx"})
    a.keeps_xmm0 = lambda f: True
    a.clobbers = lambda f: frozenset({"rax", "rcx", "rdx", "r8", "r9", "r10", "r11"})
    walked = []
    a.pushes_inside = lambda *args: walked.append(args)
    b = types.SimpleNamespace(self_class=None, handler=0x100, site=0)
    st = {"rcx": L_STATE, "_stk": (1,)}
    a.call(b, 0x100, insn, 0x1000, 0x5000, False, st, st["_stk"], None, 0, Res())
    assert walked == [] and st["_stk"] == (1, ("t", 0))
    assert (a.pushes[0]["by"], a.pushes[0]["tag"], a.pushes[0]["lua_type"]) == ("0x5000", 0, "nil")


def test_a_record_is_looked_up_in_a_category():
    """A pop by a helper that is given a category (luaforms.record_fetch) notes the global whose value that is; any other value, a place
    behind the global too, is not known, and two of them leave none."""
    from sdkgen.argflow import Res
    from sdkgen.bindings import L_STATE
    insn = next(Decoder().disasm(rel(H("e8"), 0x1000, 0x5000), BASE + 0x1000))

    def fetched(category, helper="rdx"):
        a = _af()
        a.base, a.pushes, a._clobbers, a._fwd, a.classes, a.max_depth = BASE, [], {}, {}, {}, 0
        a.H = {0x5000: {"kind": "fetch", "tag": 5, "lua_type": "table", "c_type": "db::Record*", "register": "rax", **({"category": helper} if helper else {})}}
        a.se = types.SimpleNamespace(thunk=lambda t: None, is_api=lambda t: False)
        a.effect, a.uses_l, a.import_call = lambda f, lr="rcx": [-1], lambda t, lr: True, lambda site: False
        a.param_reads, a.keeps_xmm0, a.clobbers = lambda f, depth=2: frozenset({"rcx", "rdx"}), lambda f: True, lambda f: frozenset({"rax", "rcx", "rdx"})
        b, res = types.SimpleNamespace(self_class=None, handler=0x100, site=0), Res()
        st = {"rcx": L_STATE, "rdx": category, "_stk": (1, 2)}
        a.call(b, 0x100, insn, 0x1000, 0x5000, False, st, st["_stk"], None, 0, res)
        assert st["_stk"] == (1,) and res.fetch == {2: ("0x5000", "fetch", "db::Record*")}
        return res.categories
    assert fetched(("gp", 0x26FF000, (), 0)) == {2: {"0x26ff000"}} and fetched(("gp", 0x26FF000, (), 0), None) == {}
    for other in (("gp", 0x26FF000, (8,), 0), ("gp", 0x26FF000, (), 8), ("imm", 5), None):
        assert fetched(other) == {2: {None}}, other
    assert ArgFlow.one_of({"0x26ff000"}) == "0x26ff000" and ArgFlow.one_of({"0x26ff000", None}) is ArgFlow.one_of({"0x1", "0x2"}) is ArgFlow.one_of({None}) is None


def test_a_branch_chooses_the_argument_it_tests():
    """An inlined lua_toboolean: rsi is 1 on one side of a test of argument 4's tag, 0 on the other."""
    af, work = _af(), []
    one = {"rsi": ("imm", 1), "_gen": 3, "_hist": ((0x10, 0, None), (0x20, 0, 4))}
    zero = {"rsi": ("imm", 0), "_gen": 3, "_hist": ((0x10, 0, None), (0x20, 1, 4), (0x30, 1, 4))}
    assert af.join(one, zero, 0x40, work)
    (at, st), = work
    assert at == 0x40 and st["rsi"] == ("arg", 4, "bool", ("chosen by a test",), None, (), (1, 0))
    # the same constants after tests of two arguments, or of none: nothing is chosen
    work.clear()
    two = dict(zero, _hist=((0x10, 1, 3), (0x20, 1, 4)))
    assert not af.join(one, two, 0x40, work) and not work
    plain = dict(zero, _hist=((0x10, 1, None),))
    assert not af.join(dict(one, _hist=((0x10, 0, None),)), plain, 0x40, work) and not work


def test_stack_moves_never_take_an_argument_unseen():
    assert ArgFlow.moved((1, 2), 1) == (1, 2, TMP)
    assert ArgFlow.moved((1, TMP), -1) == (1,)
    assert ArgFlow.moved((1, 2), -1) is None                  # it would take argument 2
    assert ArgFlow.moved((TMP,), -2) is None and ArgFlow.moved(None, 0) is None


def test_names_of_places():
    assert ArgFlow.place(("gp", 0x26FF058, (0x38,), 0)) == "[*0x26ff058 + 0x38]"
    assert ArgFlow.place(("gp", 0x26FFA98, (0xA60, 0, 0), 0)) == "[[[*0x26ffa98 + 0xa60] + 0x0] + 0x0]"
    assert ArgFlow.describe(("table", ("global", 0x10, ()), 13, 0x2F9FB4, False)) == \
        "a global's object slot 0xd (0x2f9fb4)"
    assert ArgFlow.describe(("slot", 0x18)) == "self slot 0x18" and ArgFlow.describe(("call", "0x10")) == "0x10"


def _row(name, lua_args, results, self_arg, flows, moved):
    cls, member = name.split(":")
    return {"class": cls, "member": member, "lua_args": lua_args, "lua_results": results, "self_arg": self_arg,
            "args": {}, "flows": flows, "moved": moved, "moved_unknown": [] if moved is not None else ["why"],
            "premise": [], "lost": []}


def _call(site, *args):
    return {"site": site, "target": {"kind": "call", "function": "0x10"}, "rcx": None,
            "params": [{"position": i + 1, "arg": a} for i, a in enumerate(args)]}


def test_the_controls():
    rows = [_row("A:Ok", 3, 1, 1, [_call("0x1", 2, 3)], [-2]),
            _row("A:Over", 2, 0, 1, [_call("0x2", 2, 2), _call("0x3", 2, 1)], [-2]),
            _row("A:NoSelf", 2, 0, None, [_call("0x4", 1, 2)], [-2]),
            _row("A:Moves", 2, 1, None, [], [-2]),
            _row("A:Crash", 2, 0, None, [], []),
            _row("A:Unknown", 2, 0, None, [], None)]
    got = control(rows)
    assert got["calls_checked"] == 4 and got["calls_over_bound"] == []   # self is not counted
    rows.append(_row("A:Three", 2, 0, None, [_call("0x5", 1, 2, 3)], [-2]))
    got = control(rows)
    assert got["calls_over_bound"] == ["A:Three 0x5"]
    m = got["returns"]
    assert (m["checked"], m["mismatched"], m["never_return"], m["unknown"]) == \
        (5, ["A:Moves moves [-2], declares -1"], ["A:Crash"], ["A:Unknown (why)"])


def test_the_builds_compare_what_a_parameter_is():
    """Whether a callee reads a parameter or only hands it on is compared between builds."""
    def cat(**extra):
        param = {"position": 2, "arg": 2, "via": "rdx", "c_type": "bool", "width": 1, "conv": [],
                 "through": [], "set": True, "read": True, **extra}
        row = {"class": "C", "member": "M", "lua_args": 2, "self_arg": 1, "premise": [], "lost": [],
               "args": {"2": {"status": "call parameter", "fetch": {"kind": "fetch", "c_type": "bool"}}},
               "results": [], "returns": [], "fields": [],
               "flows": [{"site": "0x1", "rcx": "self", "params": [param],
                          "target": {"kind": "call", "function": "0x10"}}]}
        return {"arguments": {"bindings": [row], "globals": []}}
    assert compare_arguments(cat(), cat())["differ"] == []
    assert compare_arguments(cat(), cat(forwarded=True))["differ"] == ["C:M"]


def test_a_call_site_passes_what_any_path_passes():
    b = types.SimpleNamespace(cls="A", member="B", results=0)
    p2 = {"via": "rdx", "reg": "rdx", "param": 2, "arg": 2, "c_type": None, "conv": [], "width": 8, "through": [],
          "set": True, "read": True}
    p3 = dict(p2, via="r8", reg="r8", param=3, arg=3)
    flows = [{"site": "0x10", "target": ("call", "0x20"), "rcx": None, "params": {"rdx": p2}},
             {"site": "0x10", "target": ("call", "0x20"), "rcx": None, "params": {"rdx": p2, "r8": p3}}]
    row = to_json(b, {"lua_args": 3, "self_arg": None, "args": {}, "flows": flows, "moved": [-3]})
    assert len(row["flows"]) == 1 and [p["arg"] for p in row["flows"][0]["params"]] == [2, 3]


# -- against the Steam exe ------------------------------------------------------------------------
def _params(row, site):
    f, = [f for f in row["flows"] if f["site"] == site]
    return [(p["position"], p["arg"], p["via"], p["c_type"], p["conv"]) for p in f["params"]]


def _status(row):
    return {k: v["status"] for k, v in row["args"].items()}


def test_set_visible_passes_its_bool_to_slot_0x18(steam_flow):
    row = steam_flow.flow("GameBase:SetVisible")
    f, = row["flows"]
    assert (f["target"], f["rcx"]) == ({"kind": "slot", "slot": 0x18}, "self")
    assert [(p["position"], p["arg"], p["via"], p["c_type"], p["read"]) for p in f["params"]] == \
        [(2, 2, "rdx", "bool", True)]


def test_floats_go_by_position(steam_flow):
    """The j-th pop takes the top: arguments 2, 3, 4 land in xmm1, xmm2, xmm3 (a control with floats)."""
    assert _params(steam_flow.flow("CCharacter:TeleportToPoint"), "0x1bb1996") == \
        [(2, 2, "xmm1", "float", []), (3, 3, "xmm2", "float", []), (4, 4, "xmm3", "float", [])]
    got = _params(steam_flow.flow("CCharacter:SetDepthOfField"), "0x1ba9b4b")
    assert got[:3] == [(2, 2, "xmm1", "float", []), (3, 3, "r8", "bool", []), (4, 4, "xmm3", "float", [])]
    assert [(p, a, v) for p, a, v, _c, _k in got[3:]] == [(n, n, f"[rsp+{0x20 + 8 * (n - 5):#x}]") for n in range(5, 10)]


def test_a_parameter_handed_on(steam_flow):
    """CCharacter:Hide's bool goes in dl to 0x19B65A0, which only hands rdx to a call through a
    pointer: read (the call may take it), and forwarded. ceilf is an import thunk (a jump through
    a pointer): Math:Ceiling's argument is forwarded to it the same way."""
    f, = [f for f in steam_flow.flow("CCharacter:Hide")["flows"] if f["site"] == "0x1b8b3ce"]
    assert [(p["via"], p["read"], p.get("forwarded")) for p in f["params"]] == [("rdx", True, True)]
    f, = [f for f in steam_flow.flow("Math:Ceiling")["flows"] if f["target"].get("function") == "0x1040272"]
    assert [(p["via"], p["read"], p.get("forwarded")) for p in f["params"]] == [("xmm0", True, True)]


def test_xmm0_survives_lua_remove(steam_flow):
    """lua_remove(L, 1) runs between the fetch and the call, and leaves xmm0 alone."""
    row = steam_flow.flow("Math:GetRandomFloat")
    assert _params(row, "0x56bf68") == [(1, 2, "xmm0", "float", []), (2, 3, "xmm1", "float", [])]


def test_arguments_passed_by_reference(steam_flow):
    f, = steam_flow.flow("System:EnableAlarm")["flows"]
    assert [(p["position"], p["arg"], p["offset"], p["by_reference"]) for p in f["params"]] == [(2, 2, "0x8", True)]
    flows = steam_flow.flow("ScriptAudioManager:KillConversation")["flows"]
    assert [(p["position"], p["offset"]) for f in flows for p in f["params"] if p.get("by_reference")] == \
        [(2, "0x80"), (1, "0x80")]


def test_an_inlined_fetch_hands_on_its_object(steam_flow):
    """The userdata's object (slot 1 of its table) is argument 1: it is `this` of the implementation."""
    row = steam_flow.flow("CCharacter:AttachCombatProp")
    assert row["flows"][0]["target"] == {"kind": "table", "owner": {"of": "arg", "arg": 1}, "slot": 1,
                                         "function": None, "in_loop": False}
    assert _params(row, "0xf7867e") == [(1, 1, "rcx", None, []), (2, 2, "rdx", "CombatProp*", []),
                                        (3, 3, "r8", "void*", [])]


def test_the_category_an_argument_is_looked_up_in(steam_flow, steam_rows):
    """Every record a Lua method takes, 455, is looked up in the category one global holds: CCharacter:ApplyBuff's in Combat/Buffs (database.json)."""
    import json
    import os
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "steam-1.21", "database.json"), encoding="utf-8") as f:
        held = json.load(f)["categories"]
    args = steam_flow.flow("CCharacter:ApplyBuff")["args"]
    assert args["2"]["fetch"] == {"by": "0x407bac", "kind": "fetch", "c_type": "db::Record*", "category": held["Combat/Buffs"]} and "fetch" not in args["1"]
    looked = [a["fetch"]["category"] for r in steam_rows for a in r["args"].values() if "category" in a.get("fetch", {})]
    assert len(looked) == 455 and set(looked) <= set(held.values())


def test_a_singleton_is_read_through_its_constructor(steam_flow):
    got = steam_flow.af.go.resolve(0x26FF058)
    assert (got["status"], got["constructor"], got["table"], len(got["slots"]), got["size"]) == \
        ("resolved", 0x1198158, 0x22C0B28, 17, 0x18)
    assert got["stores"] == [(0x117C62F, "empties it"), (0x117CFF3, "an object 0x1198158 builds")]
    row = steam_flow.flow("AINodeAbstract:Serialize")
    t = [f["target"] for f in row["flows"] if f["target"]["kind"] == "table"]
    assert t == [{"kind": "table", "owner": {"of": "global", "global": "0x26ff058", "path": []}, "slot": 13,
                  "function": "0x2f9fb4", "in_loop": False}]
    # slot 13's implementation is read: it takes the name in rdx
    f, = [f for f in row["flows"] if f["target"]["kind"] == "table"]
    assert [(p["position"], p["arg"], p["via"], p["read"]) for p in f["params"]] == [(2, 2, "rdx", True)]
    # what slot 13 returns for the name is pushed as an object
    assert _params(row, "0x1c66285") == [(3, 2, "r8", None, [])]


def test_the_globals_the_bindings_read(steam_flow, steam_rows):
    """What each global a binding reads holds on Steam (globalobj): the database records cached by
    name, the objects a constructor builds (with a table, read as a class's, or with none: CAvianMgr's
    0x2A86878, which reports a second instance), 0x26FFA98's among them (a singleton that stores the
    this it saved in its home slot; its one place in the DRM wrapper's .bss only reads it), and
    0x26FFB08's (another, which stores that this after two calls to a leaf that writes only through
    rcx: the value walk keeps a register a call leaves, measured 2026-12-19), and the four that hold
    a member of another object or what a call left in a frame area: item 3.4's. Six are named only
    by the objects handlers call methods on (roadmap 3.4, step 3: `handed`)."""
    from sdkgen.arguments import read_globals
    got = {g["global"]: g for g in read_globals(steam_flow.af, steam_rows)}
    assert {g: x["name"] for g, x in got.items() if x["status"] == "record"} == {
        "0x26ffee0": "Quest/Quests", "0x2700640": "Presentation/Relays", "0x27008f8": "Combat/Attack",
        "0x2701a38": "Faction/LocationLists", "0x2701a98": "Faction/CountFilters", "0x2701ad8": "Faction/Definition",
        "0x2701bc8": "Client/PlayerMovement", "0x2702280": "AI/SpawnAmbient/SpawnScenarioOverrideList"}
    assert {g: (x["constructor"], x["slot_count"], x["size"]) for g, x in got.items() if x["status"] == "resolved"} == {
        "0x26ff058": ("0x1198158", 17, 0x18), "0x26ffa98": ("0x176de80", 40, None),
        "0x26ffab0": ("0x178608c", 30, None), "0x26ffb08": ("0x1889674", 3, 0x860),
        "0x26ffc18": ("0x1aa0bec", 2, None), "0x2702590": ("0x176e878", 1, 0x10)}
    assert {g: x["constructor"] for g, x in got.items() if x["status"] == "object"} == {
        "0x26ffb70": "0x19dcd68", "0x26ffbe8": "0x1a902c8",
        "0x26ffc08": "0x1a9e680", "0x26ffc98": "0x1ad4c50", "0x2a86878": "0x19c7d8c"}
    assert {g: x["reason"] for g, x in got.items() if x["status"] == "unresolved"} == {
        "0x26fefd0": "the store at 0x1178e5f stores what the call 0x1178778 left in a frame area it was given "
                     "(its type is item 3.4's)",
        "0x26fefe8": "the store at 0x117faa9 stores the member at +0x60 of the object 0x117f8b0 is called on "
                     "(its type is item 3.4's)",
        "0x26ffaa8": "the store at 0x1783afa stores the member at +0x40 of the object 0x1783a88 is called on "
                     "(its type is item 3.4's)",
        "0x26ffbf0": "the store at 0x1a93c3c stores the member at +0x20 of the object 0x1a93ae4 is called on "
                     "(its type is item 3.4's)",
        "0x2728ed0": "its address is taken at 0xf1188", "0x2a34c68": "its address is taken at 0x6d19c6"}


def test_a_function_reached_through_a_pointer(steam_flow):
    """0x5D53D8 reads 0x26FFA98; no call or jump names its function, int3 padding comes before it."""
    insn = steam_flow.af.go._decoded_at(0x5D53DB)
    assert (insn.address - BASE, insn.mnemonic, insn.op_str) == (0x5D53D8, "mov", "rcx, qword ptr [rip + 0x212a6b9]")


def test_an_array_of_objects(steam_flow):
    """Slot 4 of each element (roadmap 1.3's limit): the loop's cursor (rbx, [[[*0x26FFA98 + 0xA60]
    + 0] + 0], the array's first element) comes back 8 bytes on, so the walk takes the loop once
    more with it at every element: [cursor + 8i], which covers the first pass's [cursor + 0]."""
    row = steam_flow.flow("System:AdvanceDemoSequence")
    owners = [f["target"]["owner"]["path"] for f in row["flows"]]
    assert owners == [["0xa60", "0x0", "0x0", "8i"]]
    assert all(f["target"]["in_loop"] and f["target"]["slot"] == 4 for f in row["flows"])


def test_a_search_hands_on_what_it_found(steam_flow):
    assert _params(steam_flow.flow("AISpawnManager:AddScenarioOverrideRecordPersistent"), "0xf77882") == \
        [(2, 2, "rdx", None, ["lookup"])]
    assert _params(steam_flow.flow("QuestSystem:MarkQuestComplete"), "0xf79d2f") == [(1, 2, "rcx", None, ["lookup"])]


def test_what_a_branch_chose(steam_flow):
    row = steam_flow.flow("WorldActiveTagMgr:HasTag")
    assert row["flows"] == [{"site": "0x1b8b250", "target": {"kind": "result"}, "rcx": None,
                             "params": [{"position": 0, "arg": 2, "via": "mov", "c_type": "bool",
                                         "width": 4, "conv": ["chosen by a test"], "through": []}]}]
    assert _params(steam_flow.flow("ParticleSurface:Create"), "0xf79379") == \
        [(2, 2, "rdx", "void*", []), (6, 4, "[rsp+0x28]", "bool", ["chosen by a test"])]


def test_a_type_check_flag_is_no_argument(steam_flow):
    """r8d is 1 when argument 1's tag is 7 or 2; the test after it knows 1 again on the side that goes on."""
    row = steam_flow.flow("CCharacter:TriggerBehaviorStateDispatchEvents")
    assert _params(row, "0xf7c710") == [(1, 1, "rcx", None, ["slot value", "add 0x20"])]
    assert row["flows"][1]["target"] == {"kind": "path", "owner": "arg1", "member": "0x26a8", "offset": "0x694"}


def test_arithmetic_keeps_the_argument(steam_flow):
    row = steam_flow.flow("AISpawnerAmbientSet:SetOptionalDistance")
    assert [(f["target"]["offset"], f["params"][0]["arg"], f["params"][0]["conv"]) for f in row["flows"]] == \
        [("0x150", 2, ["mulss itself"]), ("0x154", 3, ["mulss itself"])]


def test_a_set_after_a_test_carries_the_argument(steam_flow):
    """HasFortUpgrade asks 0x7d67bc about argument 2, tests the answer and pushes setne's byte."""
    row = steam_flow.flow("Faction:HasFortUpgrade")
    assert [(f["site"], f["target"]["kind"]) for f in row["flows"]] == [("0x7d67bc", "call"), ("0x7d67cc", "result")]
    assert _params(row, "0x7d67cc") == [(0, 2, "mov", "bool", ["setne"])]


def test_a_condition_selects_calls(steam_flow):
    a = steam_flow.flow("System:EnableCombatWidget")["args"]["2"]
    assert (a["status"], a["selects"]) == ("condition", {"jump": "0x1b8216b je", "taken": ["0x188bfa4"],
                                                         "not_taken": ["0x437a9c"]})
    # a search whose result nothing uses decides nothing
    a = steam_flow.flow("NPC:DEBUG_AnimateRecoil")["args"]["2"]
    assert (a["status"], a["selects"]["taken"], a["selects"]["not_taken"]) == ("condition", [], [])


def test_a_deliberate_crash_never_returns(steam_flow):
    assert steam_flow.af.se.raises(0x819104)
    row = steam_flow.flow("System:ForceAISpawnWithName")
    assert row["moved"] == [] and _status(row) == {"1": "receiver", "2": "discarded"}


def test_registers_are_read_by_name(steam_flow):
    """The guard's destructor reads rcx, not xmm0: a float left in xmm0 is not its parameter 1."""
    row = steam_flow.flow("Faction:GetOutpostCount_PlayerFollowerOrEmpty")
    assert [f["target"] for f in row["flows"]] == [{"kind": "call", "function": "0xf647f0"}, {"kind": "result"}]
    assert _status(steam_flow.flow("Faction:DEBUG_AddZonePower"))["2"] == "discarded"
    # the object push takes no r9: argument 1 left there is not passed
    assert [f["site"] for f in steam_flow.flow("AINavMeshObstacle:Create")["flows"]] == ["0x501407", "0x501429"]


def test_a_compare_is_no_store(steam_flow):
    flows = steam_flow.flow("System:SetAICount")["flows"]
    assert [(f["target"]["kind"], f["params"][0]["via"]) for f in flows] == [("call", "rcx"), ("global", "mov")]


def test_premise_sites(steam_flow):
    """The VM's table access (0x40A524: a frame buffer in rcx, the Lua state in rdx) at each site. The
    third is on a path walked since paths that write other parameter registers are walked apart. The
    fourth is the store where the inlined copy of that access leaves the value it read (argslots)."""
    assert steam_flow.flow("ParticleSurface:Serialize")["premise"] == ["0xf7bd7e", "0xf7c0fe", "0xf7c384", "0xf7c3b0"]


def test_a_jump_into_a_part_of_the_same_function(steam_flow):
    """NPC:QueuePresentation jumps to cold code .pdata chains to its handler: a jump, not a tail call."""
    fg = steam_flow.af.fg
    assert 0xF7A4D3 in fg.entries and fg.local(0xF7A4D3, fg.primary(0xF7A313))
    assert not fg.local(0x407F68, fg.primary(0xF7A313))


def test_the_longest_block_is_read_whole(steam_flow):
    blk = steam_flow.reader._block(0x505627)
    assert len(blk) == 1083 and blk[-1].mnemonic in ("ret", "jmp")


def test_every_slot_a_binding_names_receives_every_argument(steam_flow):
    thin = thin_virtuals([BindingReader.to_json(b) for b in steam_flow.raw])
    assert len(thin) == 57
    for t in thin:
        row = steam_flow.flow(f"{t['class']}:{t['member']}")
        need = {int(k) for k, v in row["args"].items() if v["status"] not in ("self", "receiver")}
        got = {p["arg"] for f in row["flows"] if f["target"] == {"kind": "slot", "slot": t["vslots"][0]}
               for p in f["params"]}
        assert need <= got, (t["member"], need - got)


def test_every_argument_is_accounted_for(steam_rows):
    import collections
    assert sum(1 for r in steam_rows if r["lost"]) == 0
    counts = collections.Counter(a["status"] for r in steam_rows for a in r["args"].values())
    assert dict(counts) == {"self": 1085, "flows": 1447, "receiver": 493, "discarded": 220, "condition": 5,
                            "computed": 2, "read inline": 2}
    c = control(steam_rows)
    assert c["calls_over_bound"] == [] and c["calls_checked"] == 1689       # 1,691 before the home slots
    m = c["returns"]
    assert (m["checked"], m["mismatched"], m["never_return"], m["unknown"]) == \
        (1572, [], ["System:ForceAISpawnWithName"], [])


def test_a_handler_hands_an_object_along_a_global_on(steam_flow):
    """Faction's handlers call methods of what the global 0x26FFAA8 holds (roadmap 3.4): the walk
    records the object each call is handed, along the global's path, and how far inside it the
    address points (DEBUG_ClearBundlePredicates hands on objects 0x98 and 0x20 bytes in). An address
    before the object (FortDefenseEliminateFactionMember's -0x2640: a containing object), a call on
    self (GetHealth's 0x17DC5E8) and the Lua state's are no global's."""
    names = ("Faction:CanSpawnLocation", "Faction:GetMonumentIsAlive", "Faction:DEBUG_ClearBundlePredicates",
             "System:FortDefenseEliminateFactionMember", "CCharacter:GetHealth")
    got = {name: [(h["function"], h["global"], h["path"], h["inner"]) for h in steam_flow.flow(name)["handed"]]
           for name in names}
    assert got == {"Faction:CanSpawnLocation": [("0x1b5c340", "0x26ffaa8", ["0x6c68"], "0x0")],
                   "Faction:GetMonumentIsAlive": [("0x78f7c8", "0x26ffaa8", ["0x6c68", "0x48"], "0x0")],
                   "Faction:DEBUG_ClearBundlePredicates": [("0x18de04", "0x26ffaa8", ["0x6c68"], "0x98"),
                                                           ("0x191830", "0x26ffaa8", ["0x6c68", "0x0"], "0x20"),
                                                           ("0x4b1410", "0x26ffaa8", ["0x6c68", "0x0"], "0x0")],
                   "System:FortDefenseEliminateFactionMember": [], "CCharacter:GetHealth": []}


def test_steam_and_gog_agree(gog_table, steam_flow, steam_rows, steam_registry):
    """Every binding's arguments go the same places on GOG, at its own addresses, the global both
    call through resolves alike, and the script classes' None reads the same (registry.py). GOG's
    members and inner objects (methods.py, roadmap 3.4 step 2) and the fields properties name
    (propnames.py, roadmap 3.6), read over the classes as the catalog gives them (classes.json: each table's
    address, the three recovered ones included, each class's size and C++ base), are those its data
    records, and read as Steam's data does (slot_calls and slot_params: tests/test_fields.py)."""
    import json
    import os
    from sdkgen.arguments import read_globals
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data = {b: json.load(open(os.path.join(root, "data", b, "arguments.json"), encoding="utf-8"))
            for b in ("steam-1.21", "gog-1.21")}
    classes = json.load(open(os.path.join(root, "data", "gog-1.21", "classes.json"), encoding="utf-8"))["classes"]
    reader = BindingReader(gog_table)
    raw, _ = reader.read()
    gog = read_arguments(reader, raw, classes)
    steam = {"bindings": steam_rows, "globals": read_globals(steam_flow.af, steam_rows), "registry": steam_registry}
    got = compare_arguments({"arguments": steam}, {"arguments": gog})
    assert (got["bindings"], got["differ"], got["globals_agree"], got["registry_agree"]) == (1573, [], True, True)
    assert collections.Counter(g["status"] for g in gog["globals"]) == \
        {"record": 8, "resolved": 6, "object": 5, "unresolved": 6}
    assert sorted((g["slot_count"], g["size"]) for g in gog["globals"] if g["status"] == "resolved") == \
        [(1, 0x10), (2, None), (3, 0x860), (17, 0x18), (30, None), (40, None)]
    assert gog["members"] == data["gog-1.21"]["members"]
    assert gog["properties"]["rows"] == data["gog-1.21"]["properties"]["rows"]
    with open(os.path.join(root, "data", "steam-1.21", "classes.json"), encoding="utf-8") as f:
        steam_classes = json.load(f)["classes"]
    both = compare_arguments({"arguments": data["steam-1.21"], "classes": steam_classes},
                             {"arguments": gog, "classes": classes})
    assert both["members_agree"] and both["properties_agree"] and both["accessors_agree"]
    assert gog["slot_accessors"] == data["gog-1.21"]["slot_accessors"]
