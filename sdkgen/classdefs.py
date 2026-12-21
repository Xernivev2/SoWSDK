# SPDX-License-Identifier: MIT
"""The engine's class descriptor table (LithTech's ClassDef), read from the exe.

Each game-object class has one static 0x38-byte record:

    +0x00  const char*  m_ClassName
    +0x08  ClassDef*    m_ParentClass       (null on a root)
    +0x10  u32          m_ClassFlags        (bit 0 = CF_HIDDEN)
    +0x14  u32          (padding)
    +0x18  fn*          m_ConstructFn       null on an abstract class
    +0x20  fn*          m_DestructFn        null on an abstract class
    +0x28  u8           m_bCreateHook       1 where the creation routine calls slot 0xD after the
                                        engine set the object up (cmp byte [ClassDef + 0x28], 1:
                                        Steam 0x1CD57F / GOG 0x371763); 0 on 426 records, 1 on 17
    +0x29  u8[3]        (padding: 0 on every record, read as one u32 with the byte)
    +0x2C  i32          m_ClassObjectSize   the exact instance size
    +0x30  u64          m_Unknown30         8 on concrete records; 4 on the abstract ones read so far

Discovery runs in two passes:

1. SHAPE: every 8-aligned slot in a non-executable section whose name pointer
   reaches an identifier, whose constructor and destructor both point into
   executable sections and whose size and +0x30 are sane.
2. PARENT CLOSURE: every parent pointer that pass 1 did not already find is
   decoded with the constructor and destructor allowed to be null.

Pass 2 exists because abstract classes have no constructor, so a shape scan
that requires one never sees them; on Steam 1.21 that hides 8 classes,
CCharacter (the base of the player and every NPC) among them.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .pe import PEImage

RECORD_SIZE = 0x38
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_:]{1,63}$")
_SANE_UNK30 = (1, 2, 4, 8, 16, 32)


@dataclass
class ClassDef:
    name: str
    record_rva: int
    parent_rva: Optional[int]
    flags: int
    ctor_rva: Optional[int]
    dtor_rva: Optional[int]
    create_hook: int
    size: int
    unknown30: int
    found_by: str
    parent: Optional[str] = None
    children: List[str] = field(default_factory=list)

    @property
    def abstract(self) -> bool:
        return self.ctor_rva is None


def _decode(pe: PEImage, rva: int, strict: bool) -> Optional[ClassDef]:
    raw = pe.read(rva, RECORD_SIZE)
    if len(raw) != RECORD_SIZE:
        return None
    (name_p, parent_p, flags, _pad, ctor_p, dtor_p,
     create_hook, size, unk30) = struct.unpack("<QQIIQQIiQ", raw)

    name_rva = pe.va_to_rva(name_p)
    if name_rva is None:
        return None
    name = pe.cstr(name_rva, 64)
    if not name or not _IDENT.match(name):
        return None
    parent_rva = pe.va_to_rva(parent_p) if parent_p else None
    if parent_p and parent_rva is None:
        return None
    if not (0x8 <= size <= 0x100000):
        return None

    ctor = pe.va_to_rva(ctor_p) if ctor_p else None
    dtor = pe.va_to_rva(dtor_p) if dtor_p else None
    if strict:
        if not (pe.is_exec(ctor) and pe.is_exec(dtor)):
            return None
        if unk30 not in _SANE_UNK30:
            return None
    else:
        if ctor_p and not pe.is_exec(ctor):
            return None
        if dtor_p and not pe.is_exec(dtor):
            return None

    return ClassDef(name=name, record_rva=rva, parent_rva=parent_rva, flags=flags,
                    ctor_rva=ctor, dtor_rva=dtor, create_hook=create_hook, size=size,
                    unknown30=unk30, found_by="shape" if strict else "parent-closure")


class ClassTable:
    """All ClassDef records of one exe, linked into a hierarchy."""

    def __init__(self, pe: PEImage):
        self.pe = pe
        self.by_rva: Dict[int, ClassDef] = {}
        self.by_name: Dict[str, ClassDef] = {}
        self.duplicates: List[str] = []
        self.unresolved_parents: List[str] = []
        self.size_violations: List[str] = []

    # -- discovery ------------------------------------------------------
    def scan(self) -> "ClassTable":
        pe = self.pe
        lo, hi = pe.image_base, pe.image_base + pe.size_of_image
        for s in pe.sections:
            if s.executable or not s.raw_size:
                continue
            raw = pe.section_raw(s)
            n = len(raw) // 8
            qs = memoryview(raw[:n * 8]).cast("Q")
            for i in range(max(0, n - RECORD_SIZE // 8 + 1)):
                if not (lo <= qs[i] < hi):
                    continue
                if not (lo <= qs[i + 3] < hi and lo <= qs[i + 4] < hi):
                    continue
                rec = _decode(pe, s.rva + 8 * i, strict=True)
                if rec:
                    self.by_rva[rec.record_rva] = rec

        grew = True
        while grew:
            grew = False
            for rec in list(self.by_rva.values()):
                p = rec.parent_rva
                if p is not None and p not in self.by_rva:
                    found = _decode(pe, p, strict=False)
                    if found:
                        self.by_rva[p] = found
                        grew = True
        self._link()
        return self

    def _link(self) -> None:
        self.by_name.clear()
        for rec in sorted(self.by_rva.values(), key=lambda r: r.record_rva):
            if rec.name in self.by_name:
                self.duplicates.append(rec.name)
                continue
            self.by_name[rec.name] = rec
        for rec in self.by_rva.values():
            if rec.parent_rva is None:
                continue
            parent = self.by_rva.get(rec.parent_rva)
            if parent is None:
                self.unresolved_parents.append(rec.name)
                continue
            rec.parent = parent.name
            parent.children.append(rec.name)
            if rec.size < parent.size:
                self.size_violations.append(
                    f"{rec.name} {rec.size:#x} < parent {parent.name} {parent.size:#x}")
        for rec in self.by_rva.values():
            rec.children.sort()

    # -- queries --------------------------------------------------------
    def __getitem__(self, name: str) -> ClassDef:
        return self.by_name[name]

    def __contains__(self, name: str) -> bool:
        return name in self.by_name

    def __len__(self) -> int:
        return len(self.by_name)

    def roots(self) -> List[ClassDef]:
        return sorted((r for r in self.by_name.values() if r.parent is None),
                      key=lambda r: r.name)

    def ancestors(self, name: str) -> List[ClassDef]:
        """Parent first, root last."""
        out, cur = [], self.by_name[name]
        while cur.parent is not None:
            cur = self.by_name[cur.parent]
            out.append(cur)
            if len(out) > 64:
                raise ValueError(f"parent chain of {name} does not end (cycle?)")
        return out

    def subtree(self, name: str) -> List[ClassDef]:
        out, stack = [], [name]
        while stack:
            n = stack.pop()
            out.append(self.by_name[n])
            stack.extend(self.by_name[n].children)
        return out

    def topo(self) -> List[ClassDef]:
        """Every class after its parent, roots alphabetical, children alphabetical."""
        out: List[ClassDef] = []
        for root in self.roots():
            stack = [root.name]
            while stack:
                n = stack.pop()
                out.append(self.by_name[n])
                stack.extend(reversed(self.by_name[n].children))
        return out
