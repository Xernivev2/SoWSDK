# SPDX-License-Identifier: MIT
"""Slot 0 as the class's destructor (roadmap 1.5).

MSVC puts a polymorphic class's virtual destructor in its table as the scalar deleting destructor:
it takes `this` in rcx and flags in edx, destroys the object, and when bit 0 of the flags is set
frees it with `operator delete(this, sizeof(Class))`. The engine's ClassDef destructor calls slot 0
with flags 0 (GameBase's, 0x7D4AC8: `mov rax, [rcx]; xor edx, edx; jmp [rax]`), so the engine
destroys an object in place and keeps its memory.

The rule, on the slot's code: the flags reach a register that a `test ..., 1` reads, and on the
side of that test where bit 0 is set the function calls a function with `this` in rcx and the
class's exact size in edx. The size is what ties the destructor to its class: a function of
another class, or a shared one, would free another size.
"""

from __future__ import annotations

from typing import Dict, Optional

from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from capstone.x86 import X86_OP_IMM, X86_OP_REG

from .vtables import _norm, mnemonic

LIMIT = 400                    # instructions walked in one function, over all its paths
AFTER_TEST = 16                # instructions walked from the bit-set side to the delete call
VOLATILE = ("rax", "rcx", "rdx", "r8", "r9", "r10", "r11")


class DestructorReader:
    """Reads slot 0 of a class's table; `pe` is the exe's PEImage."""

    def __init__(self, pe):
        self.pe = pe
        self.md = Cs(CS_ARCH_X86, CS_MODE_64)
        self.md.detail = True
        self.base = pe.image_base

    def _insn(self, a: int):
        return next(self.md.disasm(self.pe.read(a, 16), self.base + a), None)

    @staticmethod
    def _step(insn, held: Dict[str, str]) -> None:
        """What each register holds ("this", "flags"): copies keep it, any other write drops it."""
        ops = insn.operands
        m = mnemonic(insn)
        if m == "mov" and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG \
                and ops[0].size == ops[1].size and ops[0].size >= 4:
            v = held.get(_norm(insn.reg_name(ops[1].reg)))
            d = _norm(insn.reg_name(ops[0].reg))
            if v is not None:
                held[d] = v
            else:
                held.pop(d, None)
            return
        try:
            _rd, wr = insn.regs_access()
        except Exception:  # noqa: BLE001
            wr = ()
        for w in wr:
            held.pop(_norm(insn.reg_name(w)), None)

    def _frees(self, start: int, held: Dict[str, str]) -> Optional[Dict]:
        """On the bit-set side: `mov edx, size` then a call with this in rcx."""
        a, size, n = start, None, 0
        held = dict(held)
        while n < AFTER_TEST:
            insn = self._insn(a)
            if insn is None:
                return None
            n += 1
            m, ops = mnemonic(insn), insn.operands
            if m == "jmp" and ops and ops[0].type == X86_OP_IMM:
                a = ops[0].imm - self.base
                continue
            if m == "call":
                if size is None or held.get("rcx") != "this":
                    return None
                t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
                return {"frees": size, "delete": t}
            if m in ("ret", "int3") or m.startswith("j"):
                return None
            if m == "mov" and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_IMM \
                    and insn.reg_name(ops[0].reg) == "edx":
                size = ops[1].imm
            self._step(insn, held)
            a += insn.size
        return None

    def read(self, fn: int) -> Optional[Dict]:
        """{"frees": size, "delete": the function called} when slot 0's code is a deleting
        destructor (on any path), else None."""
        work = [(fn, {"rcx": "this", "rdx": "flags"})]
        seen, n = set(), 0
        while work and n < LIMIT:
            a, held = work.pop()
            while n < LIMIT:
                if a in seen:
                    break
                seen.add(a)
                insn = self._insn(a)
                if insn is None:
                    break
                n += 1
                m, ops = mnemonic(insn), insn.operands
                if m in ("ret", "int3"):
                    break
                if m == "test" and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_IMM \
                        and ops[1].imm == 1 and held.get(_norm(insn.reg_name(ops[0].reg))) == "flags":
                    jcc = self._insn(a + insn.size)
                    if jcc is None or mnemonic(jcc) not in ("je", "jne") or jcc.operands[0].type != X86_OP_IMM:
                        break
                    taken, fall = jcc.operands[0].imm - self.base, jcc.address - self.base + jcc.size
                    got = self._frees(taken if mnemonic(jcc) == "jne" else fall, held)
                    if got is not None:
                        return got
                    break
                if m == "call":
                    for r in VOLATILE:
                        held.pop(r, None)
                    a += insn.size
                    continue
                if m.startswith("j"):
                    if ops and ops[0].type == X86_OP_IMM:
                        work.append((ops[0].imm - self.base, dict(held)))
                    if m == "jmp":
                        break
                    a += insn.size
                    continue
                self._step(insn, held)
                a += insn.size
        return None

    def destructor_of(self, fn: int, size: int) -> Optional[Dict]:
        """Slot 0's reading when it frees exactly `size` bytes (the class's), else None."""
        got = self.read(fn)
        return got if got is not None and got["frees"] == size else None
