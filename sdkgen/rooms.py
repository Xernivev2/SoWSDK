# SPDX-License-Identifier: MIT
"""How many bytes a text that lies in an object has (roadmap 3.17).

Where the next field lies says no more than a bound: nothing need use what is between. The C runtime's copying functions are told:
`strncpy_s(to, room, from, most)` writes no more than `room` bytes and ends the program where the text needs more, so a call with the text's
address and a constant says the room. The game calls it through functions of its own, `Copy(to, from, room)` or a text class's
`Assign(to, from)`, whose code hands the parameters on; they are followed. A function whose code goes back (a loop) says nothing."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .imports import name_of, slot_of
from .insns import Decoder
from .vtables import _norm, mnemonic

COPIES = {"strncpy_s": (0, 1), "strncat_s": (0, 1)}     # Microsoft's documentation: which parameters are the text's place and its room
PARAMS = ("rcx", "rdx", "r8", "r9")
KEPT = frozenset({"rbx", "rsi", "rdi", "rbp", "r12", "r13", "r14", "r15"})      # what a call leaves alone
SHORT = 0x80                                    # bytes of the longest function followed
THERE = "there"                                 # the text's address
Handed = Tuple                                  # a value for each of PARAMS: THERE, a constant, or None for another


class Rooms:
    """The room of a text, by the function that is handed its address."""

    def __init__(self, pe):
        self.pe, self.decoder = pe, Decoder()
        self.known: Dict[Tuple[int, Handed], Optional[int]] = {}

    def __call__(self, fn: int, handed: Handed) -> Optional[int]:
        """The one room fn, or what it calls, tells such a function, where it is handed this; None where it tells none, or two."""
        if THERE not in handed:
            return None
        if (fn, handed) not in self.known:
            self.known[fn, handed] = None               # one that calls itself says nothing more
            f = self.pe.function_of(fn)
            if f and f[0] == fn and f[1] - fn <= SHORT:
                self.known[fn, handed] = self._read(list(self.decoder.disasm(self.pe.read(fn, f[1] - fn), fn)), f[1], handed)
        return self.known[fn, handed]

    def copied(self, insn, at: int, handed: Handed) -> Optional[int]:
        """The room a call or jump at `at` tells a function of the C runtime."""
        text, room = (handed[i] for i in COPIES.get(name_of(self.pe, slot_of(insn, at)), (0, 0)))
        return room if text == THERE and isinstance(room, int) and room > 0 else None

    def _read(self, code: List, end: int, handed: Handed) -> Optional[int]:
        said, comes, regs = set(), {}, {r: v for r, v in zip(PARAMS, handed) if v is not None}
        for insn in code:
            m, ops, at = mnemonic(insn), insn.operands, insn.address
            for other in comes.pop(at, ()):             # what every way here leaves in a register
                regs = other if regs is None else {r: v for r, v in regs.items() if other.get(r) == v}
            if regs is None:
                continue
            if m == "call" or m == "jmp" and (ops[0].type != X86_OP_IMM or not code[0].address <= ops[0].imm < end):
                given = tuple(regs.get(r) for r in PARAMS)
                said.add(self(ops[0].imm, given) if ops[0].type == X86_OP_IMM else self.copied(insn, at, given))
                regs = {r: v for r, v in regs.items() if r in KEPT} if m == "call" else None
            elif m == "ret":
                regs = None
            elif m.startswith("j"):
                if ops[0].imm <= at:
                    return None
                comes.setdefault(ops[0].imm, []).append(dict(regs))
                regs = None if m == "jmp" else regs
            elif len(ops) == 2 and ops[0].type == X86_OP_REG and m not in ("cmp", "test"):
                to, what = _norm(insn.reg_name(ops[0].reg)), None
                if m == "mov" and ops[1].type == X86_OP_IMM:
                    what = ops[1].imm
                elif m == "mov" and ops[1].type == X86_OP_REG:
                    what = regs.get(_norm(insn.reg_name(ops[1].reg)))
                    what = what if ops[0].size == 8 or ops[0].size == 4 and what != THERE else None
                regs = {**{r: v for r, v in regs.items() if r != to}, **({to: what} if what is not None else {})}
        said.discard(None)
        return said.pop() if len(said) == 1 else None
