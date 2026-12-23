# SPDX-License-Identifier: MIT
"""Arrays in place, by the functions that index them and those that build them (roadmap 3.16).

The game's arrays of a fixed length are indexed through a small function of their own, handed the array's address and an index: it
returns the address of that element, and for an index past the last it stops the game first (a store to address 0) or returns null. So
it says what no other code says at once: how many elements there are, and how wide one is. Each is proven by running it (emulate.Program) on a made-up
address: every index below the first it refuses returns the one address, a step further each time.

    cmp rdx, 7                      Steam 0xEA3530: the quests by what activates them, 7 elements of 0x50 bytes
    jb  ok
    mov dword ptr [0], 0
ok: lea rax, [rdx + rdx*4]
    shl rax, 4
    add rax, rcx
    ret

And MSVC builds an array of objects through a function of its own (`eh vector constructor iterator`), handed the array's address, the
size of an element, how many there are and the element's constructor; another destroys them (Steam 0x204E80 and 0x1C7AE0). Either is proven
by running it on a made-up array: it calls what it is handed in r9 with the address of every element, and of nothing else.
"""

from __future__ import annotations

from typing import Dict, List, NamedTuple, Optional

from capstone.x86 import X86_OP_IMM

from .emulate import EmuError, Program
from .insns import Decoder
from .vtables import mnemonic

MADE = 0x5_2000_0000            # where the made-up array lies
NULL = 0x10000                  # a store below this stops the game
SHORT = 0x40                    # bytes of the longest such function (the longest seen has 0x36)
MOST = 256                      # elements asked for
CALLED = 0x5_3000_0000          # a made-up function's address
EACH, SIZE = 5, 0x28            # the made-up array handed to one that builds
STEPS = 40                      # instructions of one run


class Indexer(NamedTuple):
    offset: int                 # where the array begins, from the address it is handed
    count: int
    stride: int


class Indexers:
    """Which functions index an array in place, and what each says of it."""

    def __init__(self, pe):
        self.pe, self.md = pe, Decoder()
        self.known: Dict[int, Optional[Indexer]] = {}

    def __call__(self, fn: int) -> Optional[Indexer]:
        if fn not in self.known:
            self.known[fn] = self._read(fn) if self.pe.is_exec(fn) and self._may(fn) else None
        return self.known[fn]

    def _may(self, fn: int) -> bool:
        """It returns within SHORT bytes, calls nothing, and compares with a constant."""
        compares = False
        for insn in self.md.disasm(self.pe.read(fn, SHORT), fn):
            m = mnemonic(insn)
            if m == "ret":
                return compares
            if m in ("call", "int3") or m == "jmp" and insn.operands[0].type != X86_OP_IMM:
                return False
            compares = compares or m == "cmp" and insn.operands[1].type == X86_OP_IMM
        return False

    def _read(self, fn: int) -> Optional[Indexer]:
        insns: Dict = {}
        each = []
        while len(each) <= MOST:
            at = self._asked(insns, fn, len(each))
            if at is None:
                break
            each.append(at - MADE)
        else:
            return None                                 # it refuses none
        if len(each) < 2 or each[0] < 0 or each[1] <= each[0]:
            return None
        stride = each[1] - each[0]
        return Indexer(each[0], len(each), stride) if each == [each[0] + i * stride for i in range(len(each))] else None

    def _asked(self, insns: Dict, fn: int, i: int) -> Optional[int]:
        """The address fn returns for an index; None where that is null, where it stops the game, and where it does not run."""
        p = Program(self.pe, None, insns)
        p.reg.update(rcx=MADE, rdx=i)
        try:
            p.call(fn, STEPS)
        except EmuError:
            return None
        return None if any(a < NULL for a in p.mem) else p.reg["rax"] or None


class _Built(Program):
    """A run that only notes what CALLED is called with."""

    def __init__(self, pe):
        super().__init__(pe)
        self.with_: List[int] = []

    def _target(self, insn) -> Optional[int]:
        to = super()._target(insn)
        if to != CALLED - self.base:
            return to
        self.with_.append(self.reg["rcx"])
        return None


class Builders:
    """Which functions build or destroy an array in place, element by element."""

    def __init__(self, pe):
        self.pe = pe
        self.known: Dict[int, bool] = {}

    def __call__(self, fn: int) -> bool:
        if fn not in self.known:
            p = _Built(self.pe)
            p.reg.update(rcx=MADE, rdx=SIZE, r8=EACH, r9=CALLED)
            try:
                p.call(fn, STEPS * EACH)
            except EmuError:
                p.with_ = []
            self.known[fn] = sorted(p.with_) == [MADE + i * SIZE for i in range(EACH)]
        return self.known[fn]
