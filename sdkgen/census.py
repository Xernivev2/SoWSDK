# SPDX-License-Identifier: MIT
"""The class census (roadmap 3.4): every class table the code stores, our own class identity where
the exe carries no RTTI.

A C++ object's class is the table at its offset 0, which its constructors and destructors store:

- STORE: `lea r, [rip + T]` with T in a section that is no code, then, within WINDOW instructions
  of straight code (no jump, call or ret) that leave r unchanged, `mov qword ptr [x], r` (a
  register base, no index, displacement 0), in a code section that holds functions (.pdata
  rows), leaf code with no row of its own included (a small constructor needs none): a section
  that holds no function is no game code.
- TABLE: T holds at least one code address (vtables.VTableReader.walk, which ends a table where
  another loaded address begins).
- KIND: a ClassDef class's table ("classdef"); one with an RTTI Complete Object Locator before it
  ("rtti": x64, signature 1 and its own RVA at +20, the type descriptor's name at +16 starting
  ".?A"); otherwise "unnamed", known by its address.

The builds differ where their code does (Steam's online layer `hydra`, and functions its DRM
wrapper moved into .bss; GOG's crash and assert managers): what both must share is every ClassDef
class's table.
"""

from __future__ import annotations

import bisect
import re
import struct
from typing import Dict, Iterable, List, Optional

from capstone.x86 import X86_OP_MEM, X86_OP_REG

from .insns import Decoder
from .vtables import VTableReader, mnemonic

WINDOW = 8              # instructions after the lea in which the store must come
_LEA = re.compile(rb"[\x48\x4C]\x8D[\x05\x0D\x15\x1D\x25\x2D\x35\x3D]", re.DOTALL)


def rtti_names(pe) -> Dict[int, str]:
    """{Complete Object Locator RVA: its type descriptor's name} for every locator in the image."""
    out: Dict[int, str] = {}
    for sec in pe.sections:
        if sec.executable or not sec.raw_size:
            continue
        raw = pe.section_raw(sec)
        for off in range(0, len(raw) - 24, 4):
            sig, _o, _cd, td, _chd, own = struct.unpack_from("<IIIIII", raw, off)
            if sig == 1 and own == sec.rva + off:
                name = pe.cstr(td + 16, 256)
                if name and name.startswith(".?A"):
                    out[sec.rva + off] = name
    return out


def stored_tables(pe, targets: Iterable[int]) -> Dict[int, List[int]]:
    """{table: [the lea sites of its stores at [x + 0]]} (see STORE), among `targets`."""
    md = Decoder()
    wanted = set(targets)
    base = pe.image_base
    entries = sorted(pe.function_entries())
    out: Dict[int, List[int]] = {}
    for sec in pe.sections:
        if not sec.executable or not sec.raw_size or \
                bisect.bisect_left(entries, sec.rva) == bisect.bisect_left(entries, sec.rva + sec.vsize):
            continue                                    # a section that holds no function
        raw = pe.section_raw(sec)
        for m in _LEA.finditer(raw):
            p = m.start()
            if p + 7 > len(raw):
                break
            t = sec.rva + p + 7 + struct.unpack_from("<i", raw, p + 3)[0]
            if t not in wanted:
                continue
            ins = list(md.disasm(raw[p:p + 16 * (WINDOW + 1)], base + sec.rva + p, WINDOW + 1))
            if not ins or mnemonic(ins[0]) != "lea":
                continue
            r = ins[0].operands[0].reg
            for i in ins[1:]:
                ops = i.operands
                if (mnemonic(i) == "mov" and len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].size == 8
                        and ops[0].mem.base and not ops[0].mem.index and ops[0].mem.disp == 0
                        and ops[1].type == X86_OP_REG and ops[1].reg == r):
                    out.setdefault(t, []).append(sec.rva + p)
                    break
                try:
                    _rd, wr = i.regs_access()
                except Exception:  # noqa: BLE001 - capstone raises on some encodings
                    break
                m2 = mnemonic(i)
                if r in wr or m2 in ("call", "ret") or m2.startswith("j"):
                    break
    return out


class Census:
    """The class tables of one image: read once (`tables`)."""

    def __init__(self, pe, classdef_tables: Iterable[int] = ()):
        self.pe = pe
        self.classdef = set(classdef_tables)
        self._tables: Optional[Dict[int, Dict]] = None
        self._vt: Optional[VTableReader] = None
        self._lea = None

    def _reader(self):
        if self._vt is None:
            self._vt = VTableReader(self.pe)
            self._lea = self._vt.lea_targets()
        return self._vt, self._lea

    def slot_count(self, addr: int) -> int:
        """How many code addresses a table at `addr` holds (slots)."""
        return len(self.slots(addr))

    def slots(self, addr: int) -> List[int]:
        """The code addresses a table at `addr` holds (TABLE's walk): none where `addr` is code or
        outside the image. A table no code stores at [x + 0] is one a class only stores at an
        offset: its second table (multiple inheritance, roadmap 3.1)."""
        sec = self.pe.section_of(addr)
        if sec is None or sec.executable:
            return []
        vt, lea = self._reader()
        return vt.walk(addr, lea)[0]

    def rtti(self, table: int, names: Dict[int, str]) -> Optional[str]:
        """The RTTI name of the class whose table this is: the locator the qword before it points at."""
        v = self.pe.u64(table - 8)
        return names.get(v - self.pe.image_base) if v else None

    @property
    def tables(self) -> Dict[int, Dict]:
        """{table: {"slots": [functions], "stores": [lea sites], "kind": ..., "rtti": name or None}}."""
        if self._tables is None:
            vt, lea = self._reader()
            names = rtti_names(self.pe)
            out: Dict[int, Dict] = {}
            for t, sites in stored_tables(self.pe, lea).items():
                slots, _end = vt.walk(t, lea)
                if not slots:
                    continue
                name = self.rtti(t, names)
                kind = "classdef" if t in self.classdef else "rtti" if name else "unnamed"
                out[t] = {"slots": slots, "stores": sorted(sites), "kind": kind, "rtti": name}
            self._tables = out
        return self._tables

    def counts(self) -> Dict[str, int]:
        return self.counts_of(self.tables)

    @staticmethod
    def counts_of(tables: Dict[int, Dict]) -> Dict[str, int]:
        got: Dict[str, int] = {"classdef": 0, "rtti": 0, "unnamed": 0}
        for v in tables.values():
            got[v["kind"]] += 1
        return got
