# SPDX-License-Identifier: MIT
"""The class census (sdkgen/census.py): the tables code stores at [x + 0], our own class identity
(roadmap 3.4). Without an exe: a fake image; against both exes: every ClassDef table found."""

import json
import struct
import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.census import Census

BASE = 0x140000000
H = bytes.fromhex
CODE, NOFN, DATA = 0x1000, 0x2000, 0x3000         # a code section with functions, one with none, data
F1, F2, F3, F4, F5, F7 = 0x1000, 0x1010, 0x1030, 0x1050, 0x1060, 0x1080
F6 = 0x2000
T1, T2, T3, T4, T5, T6, T7 = 0x3010, 0x3030, 0x3050, 0x3070, 0x3090, 0x30B0, 0x30D0
COL, COL0, TD = 0x3100, 0x3120, 0x3200
JUMPS = 0x11C0                                      # a jump table's entry in code: no class's table


def lea_rax(at, t):
    """lea rax, [rip + t] at `at`."""
    return H("488d05") + (t - (at + 7)).to_bytes(4, "little", signed=True)


CODE_PARTS = {
    F1: lea_rax(F1, T1) + H("488901" "c3"),                 # mov [rcx], rax
    F2: lea_rax(F2, T2) + H("488bd1" "488902" "c3"),         # mov rdx, rcx; mov [rdx], rax
    F3: lea_rax(F3, T3) + H("488bc2" "488901" "c3"),         # mov rax, rdx first: no store of T3
    F4: lea_rax(F4, T4) + H("48894108" "c3"),                # mov [rcx + 8], rax: not offset 0
    F5: lea_rax(F5, T5) + H("e8") + (F1 - (F5 + 12)).to_bytes(4, "little", signed=True) + H("488901" "c3"),
    F7: lea_rax(F7, T7) + H("488901" "c3"),                  # a leaf: no .pdata row, in code with functions
}


class _PE:
    image_base = BASE

    def __init__(self):
        self.code = bytearray(b"\xcc" * 0x200)
        for at, b in CODE_PARTS.items():
            self.code[at - CODE:at - CODE + len(b)] = b
        self.code[JUMPS - CODE:JUMPS - CODE + 8] = (BASE + F1).to_bytes(8, "little")   # a code address in code
        self.nofn = bytearray(b"\xcc" * 0x100)
        b = lea_rax(F6, T6) + H("488901" "c3")
        self.nofn[:len(b)] = b
        self.data = bytearray(0x400)
        for t in (T1, T2, T3, T4, T5, T6, T7):                # each table: one slot, then a zero
            self.data[t - DATA:t - DATA + 8] = (BASE + F1).to_bytes(8, "little")
        self.data[T1 - DATA + 8:T1 - DATA + 16] = (BASE + F2).to_bytes(8, "little")   # T1: two slots
        self.data[T1 - DATA - 8:T1 - DATA] = (BASE + COL).to_bytes(8, "little")      # T1's locator
        self.data[T7 - DATA - 8:T7 - DATA] = (BASE + COL0).to_bytes(8, "little")     # T7's: signature 0
        self.data[COL - DATA:COL - DATA + 24] = struct.pack("<IIIIII", 1, 0, 0, TD, 0, COL)
        self.data[COL0 - DATA:COL0 - DATA + 24] = struct.pack("<IIIIII", 0, 0, 0, TD, 0, COL0)
        self.data[TD - DATA + 16:TD - DATA + 26] = b".?AVFoo@@\0"
        S = types.SimpleNamespace
        self.sections = [S(rva=CODE, vsize=0x200, raw_size=0x200, executable=True),
                         S(rva=NOFN, vsize=0x100, raw_size=0x100, executable=True),
                         S(rva=DATA, vsize=0x400, raw_size=0x400, executable=False)]

    def _raw(self, sec):
        return {CODE: self.code, NOFN: self.nofn, DATA: self.data}[sec.rva]

    def section_raw(self, sec):
        return bytes(self._raw(sec))

    def section_of(self, rva):
        return next((s for s in self.sections if s.rva <= rva < s.rva + s.vsize), None)

    def is_exec(self, rva):
        s = self.section_of(rva) if rva is not None else None
        return bool(s and s.executable)

    def read(self, rva, n):
        s = self.section_of(rva)
        return bytes(self._raw(s)[rva - s.rva:rva - s.rva + n]) if s else b""

    def u64(self, rva):
        b = self.read(rva, 8)
        return int.from_bytes(b, "little") if len(b) == 8 else None

    def ptr_rva(self, rva):
        v = self.u64(rva)
        return v - BASE if v and v >= BASE else None

    def cstr(self, rva, cap=128):
        raw = self.read(rva, cap).split(b"\0")[0]
        return raw.decode("ascii") if raw else None

    def function_entries(self):
        return [F1, F2, F3, F4, F5]                         # F7 is a leaf with no row; F6's section has none


def test_the_tables_code_stores():
    """A table stored at [x + 0] after its lea, through a copy of the object too, is a class's: in
    a leaf with no .pdata row as well. Not one whose register is rewritten first, stored at another
    offset, past a call, or in a section that holds no function. ClassDef's tables are named so; a
    locator before a table names its class when its signature is 1."""
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    pe = _PE()
    assert [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(CODE_PARTS[F2], BASE + F2)] == \
        [f"lea rax, [rip + {T2 - F2 - 7:#x}]", "mov rdx, rcx", "mov qword ptr [rdx], rax", "ret"]
    got = Census(pe, classdef_tables=[T2]).tables
    assert {t: (v["kind"], v["rtti"], v["stores"]) for t, v in got.items()} == {
        T1: ("rtti", ".?AVFoo@@", [F1]), T2: ("classdef", None, [F2]), T7: ("unnamed", None, [F7])}
    assert got[T1]["slots"] == [F1, F2]
    assert Census(pe, classdef_tables=[T2]).counts() == {"classdef": 1, "rtti": 1, "unnamed": 1}


def test_how_many_functions_a_table_holds():
    """slot_count: a table in data holds its code addresses up to the next one code loads (T4,
    stored only at an offset, is a second table: no code stores it at [x + 0]); code holds none,
    even where its bytes read as a code address (a jump table's entry), and nor does an address
    outside the image."""
    c = Census(_PE())
    assert (c.slot_count(T1), c.slot_count(T4), c.slot_count(JUMPS), c.slot_count(0x9000)) == (2, 1, 0, 0)


def _census(build):
    from sdkgen.builds import find_exe
    from sdkgen.pe import PEImage
    pe = PEImage(find_exe(build)[0])
    classes = json.load(open(f"data/{build}/classes.json", encoding="utf-8"))["classes"]
    cd = [int(c["vtable"]["rva"], 16) for c in classes if (c.get("vtable") or {}).get("rva")]
    return Census(pe, cd), cd


def test_the_census_of_both_exes(gog_table, steam_table):
    """Measured 2026-12-16: every ClassDef table is one the code stores, on both builds; the rest
    differ where the builds' code does (Steam's online layer and the functions its DRM wrapper
    moved; GOG's crash and assert managers). 436 ClassDef tables since item 3.2 read the last two."""
    steam, cd_s = _census("steam-1.21")
    gog, cd_g = _census("gog-1.21")
    assert set(cd_s) <= set(steam.tables) and set(cd_g) <= set(gog.tables)
    assert steam.counts() == {"classdef": 436, "rtti": 1186, "unnamed": 3891}
    assert gog.counts() == {"classdef": 436, "rtti": 1105, "unnamed": 3730}
