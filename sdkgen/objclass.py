# SPDX-License-Identifier: MIT
"""Which classes an object can be where the code has asked it (objwalk.py's guards): the ClassDef line for a walk
up the chain of ClassDef records, and for a virtual function's number the constant each class's own table answers."""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_REG

from .objwalk import HOLDS, IS
from .vtables import _norm, mnemonic


class ObjectClasses:
    """classes: classes.json's rows; base(name): the C++ base (hierarchy.py); block(rva): a decoded block."""

    def __init__(self, classes: List[Dict], base, block):
        self.by = {c["name"]: c for c in classes}
        self.base, self._block = base, block
        self.records = {int(c["record_rva"], 16): c["name"] for c in classes if c.get("record_rva")}
        self.size = {n: c["size"] for n, c in self.by.items()}
        self._line: Dict[str, List[str]] = {}
        self._defs: Dict[str, List[str]] = {}
        self._below: Dict[str, List[str]] = {}
        self._says: Dict[Tuple[str, int], Optional[int]] = {}
        self._narrow: Dict = {}
        for n, c in self.by.items():
            if not c.get("abstract"):
                for up in self.line(n):
                    self._below.setdefault(up, []).append(n)

    def line(self, name: str) -> List[str]:
        """The class and its C++ bases, nearest first."""
        if name not in self._line:
            out: List[str] = []
            n: Optional[str] = name
            while n is not None and n not in out:
                out.append(n)
                n = self.base(n)
            self._line[name] = out
        return self._line[name]

    def defs(self, name: str) -> List[str]:
        """The class and its ClassDef parents, the chain the engine's checks walk."""
        if name not in self._defs:
            out: List[str] = []
            n: Optional[str] = name
            while n is not None and n not in out:
                out.append(n)
                n = (self.by.get(n) or {}).get("parent")
            self._defs[name] = out
        return self._defs[name]

    def owner(self, name: str, off: int) -> str:
        """The class of name's line whose own part holds the offset."""
        return next(n for n in self.line(name) if self.base(n) is None or off >= self.size[self.base(n)])

    def common(self, names: Iterable[str]) -> Optional[str]:
        """The nearest class of every name's C++ line."""
        lines = [self.line(n) for n in sorted(names)]
        return next((n for n in lines[0] if all(n in x for x in lines[1:])), None)

    def says(self, name: str, slot: int) -> Optional[int]:
        """The constant the class's own table answers in a slot (`mov eax, k; ret`, a bool's `mov al, 1; ret`), or None; one
        byte's as the number its sign makes it, as a compare of one byte is read."""
        if (name, slot) not in self._says:
            t = self.by[name].get("vtable") or {}
            at = t["slots"][slot] if t.get("status") == "resolved" and slot < len(t["slots"]) else None
            self._says[(name, slot)] = self._constant(int(at, 16)) if at else None
        return self._says[(name, slot)]

    def _constant(self, fn: int) -> Optional[int]:
        blk = self._block(fn) or []
        if len(blk) != 2 or mnemonic(blk[1]) != "ret" or len(blk[0].operands) != 2 or blk[0].operands[0].type != X86_OP_REG:
            return None
        insn, (dst, src) = blk[0], blk[0].operands
        if insn.reg_name(dst.reg) not in ("al", "eax", "rax"):
            return None
        if mnemonic(insn) == "mov" and src.type == X86_OP_IMM:
            return (src.imm if dst.size > 1 else (src.imm & 0xFF ^ 0x80) - 0x80) & 0xFFFFFFFF
        if mnemonic(insn) == "or" and src.type == X86_OP_IMM and src.imm & 0xFFFFFFFF == 0xFFFFFFFF:
            return 0xFFFFFFFF                           # -1, in fewer bytes than a mov
        return 0 if mnemonic(insn) == "xor" and src.type == X86_OP_REG and src.reg == dst.reg else None

    def _meets(self, name: str, guard: Tuple) -> bool:
        """An object of exactly this class can stand where the guard holds."""
        if guard[0] == IS:
            return self.records.get(guard[2]) in self.defs(name)
        if guard[0] == HOLDS:
            t = self.by[name].get("vtable") or {}
            if t.get("status") != "resolved":
                return True
            if guard[2] is None:
                return int(t["rva"], 16) == guard[3]
            return guard[2] // 8 < len(t["slots"]) and int(t["slots"][guard[2] // 8], 16) == guard[3]
        said = self.says(name, guard[2] // 8)
        return said is None or (said in guard[3]) == guard[4]

    def narrow(self, name: str, guards: Iterable[Tuple]) -> Optional[str]:
        """The class of an object of class `name` or one below it where every guard holds: the nearest one above
        all the concrete classes that meet them, None where none does."""
        key = (name, frozenset((g[0],) + g[2:] for g in guards))
        if key not in self._narrow:
            all_ = self._below.get(name, [])
            left = [n for n in all_ if all(self._meets(n, g) for g in guards)]
            self._narrow[key] = name if len(left) == len(all_) else self.common(left) if left else None
        return self._narrow[key]
