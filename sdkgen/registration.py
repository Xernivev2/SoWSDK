# SPDX-License-Identifier: MIT
"""The engine's class list (roadmap 3.7): which ClassDef records the class setup registers.

The game registers its classes by storing each ClassDef record's address into one global array:
`lea r, [rip + record]` then, a few instructions on, `mov qword ptr [rip + slot], r` (measured
2026-12-18: 435 such stores, one per record, into 435 consecutive slots, `0x2A61A30` on Steam and
`0x2A82D60` on GOG, in the same order). The list is the longest run of consecutive slots such
stores fill; a record's index is its slot's position in it.

A record not in the list is checked for any other reference: an instruction that reaches it
rip-relative (lea or mov) or an 8-byte pointer to it anywhere in the image. On both builds the 8
records left out have none (StreamingRegion, StreamingBrush, five debug visualizations and
HostEffectPreviewer): compiled in, never registered, so the class system cannot make their objects.
"""

from __future__ import annotations

import struct
from typing import Dict, List, Optional, Tuple

from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from capstone.x86 import X86_OP_MEM, X86_OP_REG

from .vtables import _norm

STORE_WINDOW = 6        # instructions from the lea in which the store must come


def rip_references(pe, targets) -> Dict[int, List[Tuple[int, str]]]:
    """{target: [(site, "lea" or "mov")]}: every REX.W lea or mov in executable code whose
    rip-relative operand is one of `targets`."""
    want = set(targets)
    out: Dict[int, List[Tuple[int, str]]] = {}
    for sec in pe.sections:
        if not sec.executable or not sec.raw_size:
            continue
        raw = pe.section_raw(sec)
        for i in range(len(raw) - 7):
            if raw[i] in (0x48, 0x4C) and raw[i + 1] in (0x8D, 0x8B) and (raw[i + 2] & 0xC7) == 0x05:
                t = sec.rva + i + 7 + struct.unpack_from("<i", raw, i + 3)[0]
                if t in want:
                    out.setdefault(t, []).append((sec.rva + i, "lea" if raw[i + 1] == 0x8D else "mov"))
    return out


def pointed_at(pe, targets) -> Dict[int, List[int]]:
    """{target: [places]}: every 8-byte pointer (the target's virtual address) in the image."""
    vas = {struct.pack("<Q", pe.image_base + t): t for t in targets}
    out: Dict[int, List[int]] = {}
    for sec in pe.sections:
        if not sec.raw_size:
            continue
        raw = pe.section_raw(sec)
        for va, t in vas.items():
            i = raw.find(va)
            while i != -1:
                out.setdefault(t, []).append(sec.rva + i)
                i = raw.find(va, i + 1)
    return out


def stored_into(pe, site: int, md) -> Optional[int]:
    """The global a `lea r, [rip + x]` at `site` is stored into within STORE_WINDOW instructions:
    `mov qword ptr [rip + slot], r` with r unchanged in between."""
    ins = list(md.disasm(pe.read(site, 15 * STORE_WINDOW), pe.image_base + site, count=STORE_WINDOW))
    if not ins or ins[0].mnemonic != "lea":
        return None
    reg = ins[0].operands[0].reg
    name = _norm(ins[0].reg_name(reg))
    for i in ins[1:]:
        ops = i.operands
        if i.mnemonic == "mov" and len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].size == 8 \
                and ops[1].type == X86_OP_REG and _norm(i.reg_name(ops[1].reg)) == name:
            m = ops[0].mem
            if m.base and i.reg_name(m.base) == "rip" and not m.index:
                return i.address - pe.image_base + i.size + m.disp
            return None
        try:
            _r, written = i.regs_access()
        except Exception:  # noqa: BLE001 - capstone raises on some encodings
            written = ()
        if name in {_norm(i.reg_name(w)) for w in written} or i.mnemonic in ("call", "ret") \
                or i.mnemonic.startswith("j"):
            return None                                 # the register changed, or control left
    return None


def class_list(pe, records: Dict[int, str]) -> Dict:
    """The class list: its RVA, its entries, each registered record's index (`index`: name ->
    position), and the records left out, with whether anything refers to them."""
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    refs = rip_references(pe, records)
    slots: Dict[int, int] = {}                           # slot -> record
    for rec, sites in refs.items():
        for site, kind in sites:
            if kind == "lea":
                slot = stored_into(pe, site, md)
                if slot is not None:
                    slots[slot] = rec
    run: List[int] = []
    best: List[int] = []
    for s in sorted(slots):
        run = run + [s] if run and s - run[-1] == 8 else [s]
        if len(run) > len(best):
            best = run
    index = {records[slots[s]]: k for k, s in enumerate(best)}
    out_of = sorted(set(records) - {slots[s] for s in best})
    ptrs = pointed_at(pe, out_of)
    return {"rva": f"{best[0]:#x}" if best else None, "entries": len(best), "index": index,
            "left_out": [{"name": records[r], "referenced": bool(refs.get(r) or ptrs.get(r))} for r in out_of]}
