# SPDX-License-Identifier: MIT
"""What a call changes of the volatile registers (sdkgen/registers.py), and the value walk that
reads it (globalobj.GlobalObjects.values_before, roadmap 3.4), on hand-assembled functions checked
against capstone first (no exe needed): a constructor keeps using rcx after calling its base's
(CinemaPlayer's 0x19CD998 on Steam), so the walk keeps a register a callee is not seen to change."""

import types

from sdkgen.bindings import BindingReader
from sdkgen.flowgraph import FlowGraph
from sdkgen.globalobj import GlobalObjects
from sdkgen.registers import clobbers

BASE = 0x140000000
KB, KW, KC, KD, KI, KP = 0x1000, 0x1010, 0x1020, 0x1060, 0x10A0, 0x10E0
TABLE, SLOT = 0x3000, 0x3100
HX = bytes.fromhex


def rel(op, at, target, n=4):
    return op + (target - (at + len(op) + n)).to_bytes(n, "little", signed=True)


def _code():
    return {
        KB: HX("c3"),                                                   # a base constructor: ret
        KW: HX("31c9" "c3"),                                            # one that writes rcx: xor ecx, ecx
        # push rbx; mov rbx, rcx; call KB; lea rax, [rip + TABLE]; mov [rcx], rax; pop rbx; ret
        KC: HX("53" "4889cb") + rel(HX("e8"), KC + 4, KB) + rel(HX("488d05"), KC + 9, TABLE) + HX("488901" "5b" "c3"),
        # call KW; lea rax, [rip + TABLE]; mov [rcx], rax; ret
        KD: rel(HX("e8"), KD, KW) + rel(HX("488d05"), KD + 5, TABLE) + HX("488901" "c3"),
        # call [rip + SLOT]; lea rax, [rip + TABLE]; mov [rcx], rax; ret: through a pointer
        KI: rel(HX("ff15"), KI, SLOT) + rel(HX("488d05"), KI + 6, TABLE) + HX("488901" "c3"),
        # push rcx; xor ecx, ecx; pop rcx; ret: it pushes rcx and restores it
        KP: HX("51" "31c9" "59" "c3"),
    }


class _PE:
    image_base = BASE
    ROWS = [(f, f + len(b), f) for f, b in _code().items()]

    def __init__(self):
        self.code = bytearray(b"\xcc" * 0x200)
        for at, body in _code().items():
            self.code[at - 0x1000:at - 0x1000 + len(body)] = body
        self.sections = [types.SimpleNamespace(rva=0x1000, vsize=len(self.code), raw_size=len(self.code),
                                               executable=True)]
        self.data = bytes(self.code)

    def section_raw(self, section):
        return bytes(self.code)

    def is_exec(self, rva):
        return 0x1000 <= rva < 0x1000 + len(self.code)

    def read(self, rva, n):
        lo = rva - 0x1000
        return bytes(self.code[lo:lo + n]) if 0 <= lo < len(self.code) else b""

    def function_of(self, rva):
        for begin, end, primary in self.ROWS:
            if begin <= rva < end:
                return primary, end
        return None

    def function_entries(self):
        return [r[0] for r in self.ROWS]


def _reader():
    return BindingReader(types.SimpleNamespace(pe=_PE()))


def test_the_hand_assembled_code():
    reader = _reader()

    def text(at, n):
        return [f"{i.mnemonic} {i.op_str}".strip() for i in reader.md.disasm(_PE().read(at, n), BASE + at)]
    assert text(KC, 0x15) == ["push rbx", "mov rbx, rcx", f"call {BASE + KB:#x}",
                              f"lea rax, [rip + {TABLE - (KC + 0x10):#x}]", "mov qword ptr [rcx], rax", "pop rbx", "ret"]
    assert text(KD, 0x10) == [f"call {BASE + KW:#x}", f"lea rax, [rip + {TABLE - (KD + 0xC):#x}]",
                              "mov qword ptr [rcx], rax", "ret"]
    assert text(KI, 0x11) == [f"call qword ptr [rip + {SLOT - (KI + 6):#x}]", f"lea rax, [rip + {TABLE - (KI + 0xD):#x}]",
                              "mov qword ptr [rcx], rax", "ret"]
    assert text(KP, 5) == ["push rcx", "xor ecx, ecx", "pop rcx", "ret"]


def test_what_a_call_changes():
    """A callee changes a register it writes on a path that returns, unless it pushed it first; one
    that writes nothing changes nothing."""
    reader = _reader()
    fg = FlowGraph(reader)

    def changed(f):
        return clobbers(reader, BASE, fg, lambda t: False, {}, f)
    assert (changed(KB), changed(KW), changed(KP)) == (frozenset(), frozenset({"rcx"}), frozenset())


def test_the_value_walk_keeps_what_a_call_leaves():
    """KC stores its table through rcx after calling KB, which leaves rcx: the store is at KC's this,
    so KC is seen to build its class. After KW, which writes rcx, or a call through a pointer, rcx is
    not known."""
    go = GlobalObjects(_reader())

    def rcx_at_store(f, at):
        return go.values_before(f, [at]).get(at, {}).get("rcx")
    assert rcx_at_store(KC, KC + 0x10) == ("this", KC)
    assert rcx_at_store(KD, KD + 0xC) is None
    assert rcx_at_store(KI, KI + 0xD) is None
