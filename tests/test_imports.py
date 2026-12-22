# SPDX-License-Identifier: MIT
"""The functions the exe imports (sdkgen/imports.py, roadmap 3.11 step 6): read by the names their slots
hold, with the parameters Microsoft documents, which every call site of both exes is held to."""

import collections
import struct
import types

import pytest
from capstone.x86 import X86_OP_IMM

from sdkgen import imports
from sdkgen.insns import Decoder

SLOTS = {0x2000: "Sleep", 0x2008: "__stdio_common_vsnprintf_s", 0x2010: "powf", 0x2018: "NotDocumentedHere",
         0x2020: "has space", 0x2028: ""}
NAMES = 0x3000


def _pe():
    """Slots holding the address of a hint and a name; 0x2030 a pointer once loaded, 0x2038 nothing."""
    text = {NAMES + 0x40 * k: n for k, n in enumerate(SLOTS.values())}
    held = dict(zip(SLOTS, text)) | {0x2030: 0x7FF612340000, 0x2038: 0}
    return types.SimpleNamespace(u64=held.get, cstr=lambda at, cap=128: text.get(at - 2) or None)


def _insn(code):
    return next(Decoder().disasm(bytes.fromhex(code), 0x140001000))


def test_a_slot_names_its_import():
    pe = _pe()
    assert [imports.name_of(pe, s) for s in (0x2000, 0x2008, 0x2018)] == ["Sleep", "__stdio_common_vsnprintf_s",
                                                                         "NotDocumentedHere"]
    assert [imports.name_of(pe, s) for s in (0x2020, 0x2028, 0x2030, 0x2038, 0x2040, None)] == [None] * 6


def test_a_call_through_a_slot():
    """call [rip + d] and jmp [rip + d] name the slot; no other call does."""
    call, jmp = _insn("ff15fa0f0000"), _insn("ff25fa0f0000")
    assert (imports.slot_of(call, 0x1000), imports.slot_of(jmp, 0x1000)) == (0x2000, 0x2000)
    for other in ("e800000000", "ffd0", "ff5010", "ff14c500000000", "c3"):
        assert imports.slot_of(_insn(other), 0x1000) is None
    assert imports.documented(_pe(), call, 0x1000) == ("Sleep", frozenset({"rcx"}), False)


def test_the_registers_a_documented_import_reads():
    """By position: a float's is the xmm register of its place; past four, the stack too."""
    pe = _pe()

    def of(slot):
        return imports.documented(pe, _insn("ff15" + struct.pack("<i", slot - 0x1006).hex()), 0x1000)
    assert of(0x2008) == ("__stdio_common_vsnprintf_s", frozenset({"rcx", "rdx", "r8", "r9"}), True)
    assert of(0x2010) == ("powf", frozenset({"xmm0", "xmm1"}), False)
    assert (of(0x2018), of(0x2038)) == (None, None)
    assert {k for v in imports.PROTOTYPES.values() for k in v} == {"i", "f"}


def _sites(pe):
    """{import's name: the calls and jumps through its slots}, wherever the bytes of one lie in the code."""
    out = collections.defaultdict(list)
    for s in pe.sections:
        if not s.executable or not s.raw_size:
            continue
        raw = pe.section_raw(s)
        for op in (b"\xff\x15", b"\xff\x25"):
            i = raw.find(op)
            while i != -1 and i + 6 <= len(raw):
                name = imports.name_of(pe, s.rva + i + 6 + struct.unpack_from("<i", raw, i + 2)[0])
                if name in imports.PROTOTYPES:
                    out[name].append(s.rva + i)
                i = raw.find(op, i + 1)
    return out


def _stale(sp, fg, site):
    """The positions (2 to 4) whose two registers both hold, at the site, what an earlier call of the same
    straight code left in them; None where no decoding of a function reaches the site."""
    from sdkgen.slotparams import FLOAT_PARAMS, INT_PARAMS, VOLATILE, effects
    from sdkgen.vtables import mnemonic
    fn = fg.primary(site)
    for pos, block in fg.reach(fn, fn) if fn is not None else ():
        if not block or not pos <= site <= block[-1].address - sp.base:
            continue
        left = set()
        for i in block:
            if i.address - sp.base == site:
                return {n for n, (x, y) in enumerate(zip(INT_PARAMS, FLOAT_PARAMS), 2) if x in left and y in left}
            m, ops = mnemonic(i), i.operands
            if m == "call":
                t = ops[0].imm - sp.base if ops[0].type == X86_OP_IMM else None
                left |= VOLATILE if t is None else sp.seen_writes(t)
            else:
                left -= effects(i, m, ops)[1]
    return None


# (exe tests: tests/exe_tests.txt)
@pytest.mark.parametrize("build", ["steam-1.21", "gog-1.21"])
def test_the_call_sites_agree_with_the_documentation(build):
    """Every documented import is in both exes, and no call site leaves one of its parameters to what an
    earlier call left in the registers. The control: sites do leave the position after the last so, of
    the same 10 imports on both builds, so a parameter too many would show."""
    from sdkgen.bindings import BindingReader
    from sdkgen.classdefs import ClassTable
    from sdkgen.flowgraph import FlowGraph
    from sdkgen.pe import PEImage
    from sdkgen.slotparams import SlotParams
    from tests.conftest import _exe
    pe = PEImage(_exe(build))
    reader = BindingReader(ClassTable(pe).scan())
    fg = FlowGraph(reader)
    sp = SlotParams(reader, fg)
    sites = _sites(pe)
    assert set(sites) == set(imports.PROTOTYPES)
    wrong, ends, read = [], set(), 0
    for name, at in sites.items():
        count = len(imports.PROTOTYPES[name])
        for a in at:
            stale = _stale(sp, fg, a)
            read += stale is not None
            wrong += [f"{name} at {a:#x}: position {n}" for n in stale or () if n <= count]
            if count + 1 in (stale or ()):
                ends.add(name)
    assert (wrong, read) == ([], {"steam-1.21": 2033, "gog-1.21": 1920}[build])
    assert sorted(ends) == ["EnterCriticalSection", "GetLogicalProcessorInformation",
                            "InitializeCriticalSectionAndSpinCount", "LeaveCriticalSection", "QueryPerformanceCounter",
                            "ResetEvent", "SetEvent", "Sleep", "WaitForSingleObject", "_stricmp"]
