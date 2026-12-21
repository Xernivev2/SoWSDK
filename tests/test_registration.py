# SPDX-License-Identifier: MIT
"""The engine's class list (sdkgen/registration.py, roadmap 3.7): on hand-assembled code, the run
of slots the ClassDef records are stored into, and what refers to the records left out; on each
exe, the list and the 8 records nothing refers to."""

import struct
import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.registration import class_list

BASE = 0x140000000
CODE, DATA = 0x1000, 0x5000
R = {0x5000: "R0", 0x5040: "R1", 0x5080: "R2", 0x50C0: "R3", 0x5100: "R4", 0x5140: "R5"}
SLOTS = (0x6000, 0x6008, 0x6010)


def rip(op, at, target):
    return op + struct.pack("<i", target - (at + len(op) + 4))


def _code():
    out, at = b"", CODE
    def add(b):
        nonlocal out, at
        out += b
        at += len(b)
    for rec, slot in zip((0x5000, 0x5040, 0x5080), SLOTS):        # lea rax, [rip+R]; mov [rip+slot], rax
        add(rip(bytes.fromhex("488d05"), at, rec))
        add(rip(bytes.fromhex("488905"), at, slot))
    add(rip(bytes.fromhex("488d05"), at, 0x50C0))                 # R3: stored on its own, far away
    add(rip(bytes.fromhex("488905"), at, 0x6100))
    add(rip(bytes.fromhex("488d0d"), at, 0x5000))                 # lea rcx, [rip+R0]; xor ecx, ecx;
    add(bytes.fromhex("31c9"))                                     # mov [rip+0x6018], rcx: rcx changed
    add(rip(bytes.fromhex("48890d"), at, 0x6018))
    add(bytes.fromhex("c3"))
    return out


class _PE:
    image_base = BASE

    def __init__(self):
        self.code = _code()
        self.data = bytearray(0x2000)
        struct.pack_into("<Q", self.data, 0x1800, BASE + 0x5100)    # R4: only a pointer in data
        self.sections = [types.SimpleNamespace(rva=CODE, raw_size=len(self.code), executable=True),
                         types.SimpleNamespace(rva=DATA, raw_size=len(self.data), executable=False)]

    def section_raw(self, s):
        return self.code if s.executable else bytes(self.data)

    def read(self, rva, n):
        if CODE <= rva < CODE + len(self.code):
            return self.code[rva - CODE:rva - CODE + n]
        return bytes(self.data[rva - DATA:rva - DATA + n])


def test_the_hand_assembled_code():
    """Each lea and mov reaches the record or slot it was built for (rip-relative)."""
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    got = []
    for i in md.disasm(_PE().code, BASE + CODE):
        ops = i.operands
        mem = next((o for o in ops if o.type == 3), None)
        got.append((i.mnemonic, i.address + i.size + mem.mem.disp - BASE if mem is not None else None))
    assert got == [("lea", 0x5000), ("mov", 0x6000), ("lea", 0x5040), ("mov", 0x6008), ("lea", 0x5080),
                   ("mov", 0x6010), ("lea", 0x50C0), ("mov", 0x6100), ("lea", 0x5000), ("xor", None),
                   ("mov", 0x6018), ("ret", None)]


def test_the_class_list():
    """The longest run of consecutive slots records are stored into is the list; a record stored
    elsewhere, or only pointed at, is left out but referenced; a register changed between the lea
    and the store stores no record; a record nothing refers to is left out, unreferenced."""
    got = class_list(_PE(), R)
    assert (got["rva"], got["entries"], got["index"]) == ("0x6000", 3, {"R0": 0, "R1": 1, "R2": 2})
    assert got["left_out"] == [{"name": "R3", "referenced": True}, {"name": "R4", "referenced": True},
                               {"name": "R5", "referenced": False}]


# -- against each exe --------------------------------------------------------------------------
NEVER = ["CBehaviorVisualization", "CCharacterVisualization", "CComplexAnimVisualization", "CGridVisualization",
         "CParameterVisualization", "HostEffectPreviewer", "StreamingBrush", "StreamingRegion"]


def _list(table):
    return class_list(table.pe, {rec.record_rva: rec.name for rec in table.topo() if rec.record_rva})


def test_the_steam_class_list(steam_table):
    """Measured 2026-12-18: 435 records in the list at 0x2A61A30 (BrushBase first, UIEffectPreviewer
    last); 8 left out, nothing in the exe referring to them."""
    got = _list(steam_table)
    assert (got["rva"], got["entries"]) == ("0x2a61a30", 435)
    order = sorted(got["index"], key=got["index"].get)
    assert (order[0], order[-1]) == ("BrushBase", "UIEffectPreviewer")
    assert sorted(x["name"] for x in got["left_out"]) == NEVER
    assert not any(x["referenced"] for x in got["left_out"])


def test_the_gog_class_list(gog_table):
    """GOG: the list at 0x2A82D60, the same 435 in the same order (the data compares each class's
    entry across the builds), the same 8 left out."""
    got = _list(gog_table)
    assert (got["rva"], got["entries"]) == ("0x2a82d60", 435)
    order = sorted(got["index"], key=got["index"].get)
    assert (order[0], order[-1]) == ("BrushBase", "UIEffectPreviewer")
    assert sorted(x["name"] for x in got["left_out"]) == NEVER
    assert not any(x["referenced"] for x in got["left_out"])


def test_the_header_says_whether_a_class_is_registered():
    """A class's header says its entry in the class list, or that it is never registered."""
    from sdkgen.emit_cpp import class_header

    def header(registered):
        c = {"name": "A", "size": 16, "abstract": False, "flags": 0, "create_hook": 0, "unknown30": 8, "parent": None,
             "vtable": {"status": "resolved", "slot_count": 0}, "registered": registered}
        return class_header(c, None, range(0), None, [], {}, {}, {}, {}, [], None, [], [], [], {})
    assert "//   registered: entry 5 of the engine's class list" in header(5)
    never = header(None)
    assert "//   never registered: the class setup leaves its ClassDef record out, and nothing in the exe" in never
    assert "registered: entry" not in never
