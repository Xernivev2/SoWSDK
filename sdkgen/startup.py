# SPDX-License-Identifier: MIT
"""What the exe's memory holds once its C++ static initializers have run.

Before the game's own code begins, the C runtime calls a table of functions (`_initterm(first, last)`), one
or more for each global object that a constructor builds. What they build from constants (the game database's
record types and enums, `schemas`) is therefore settled by the exe alone, and running them says what it is:
each initializer is run by itself on `emulate.Program`, as the first of the process.

What a run left is believed only where nothing in it depends on what ran before:

- the run ended: every instruction, call and import it met is one the emulator knows;
- of the image's writable memory it read, before writing it, only what `_settled` accepts: the exe's TLS
  index, and the marks with which MSVC guards a function's static object ("once"): the run finds a guard
  empty, builds the object and leaves an epoch number in it. Had another initializer built the same object
  before, the guard would be set and the object there, which `Memory` checks: every run that writes a byte
  must leave the same value, else the byte is unknown.

PREMISE: what a run that is not believed would have gone on to write, past the place it stopped at, is
nothing a believed one built. Of what `schemas` reads this is measured: each of the instructions that write
there by address, on both exes, is one a believed run executed (Steam's packed section, no code on disk,
aside), or a copy MSVC inlined of the code that builds an enum's values once, writing the same values.
PREMISE: `_Init_thread_notify` (known by shape), which wakes threads waiting for such an object through a
pointer the C runtime keeps encoded, changes nothing an initializer reads: no other thread runs yet.
"""

from __future__ import annotations

import re
import struct
from typing import Dict, FrozenSet, List, NamedTuple, Optional, Tuple

from . import imports
from .emulate import EmuError, Program
from .insns import Insn

STEPS = 1 << 18                         # instructions a run may take: the longest that ends takes some 97,000
EPOCH, EPOCHS = 0x80000000, 0x1000      # _Init_global_epoch's first value, and how far it may count
PAGE = 0x1000
LIMIT = 0x21000                         # where `After` keeps the stack's lowest address, for a function that asks

# lea rdx, [last]; lea rcx, [first]; call _initterm
_INITTERM = re.compile(rb"\x48\x8D\x15(....)\x48\x8D\x0D(....)\xE8(....)", re.S)
# mov rcx, [event]; test rcx, rcx; jne; mov rbx, [encoded]; mov ecx, ebx; xor rbx, [cookie]; and ecx, 0x3F; ror rbx, cl
_NOTIFY = re.compile(rb"\x48\x8B\x0D....\x48\x85\xC9\x75.\x48\x8B\x1D....\x8B\xCB\x48\x33\x1D....\x83\xE1\x3F\x48\xD3\xCB", re.S)


class StartupError(Exception):
    """The exe's start is not laid out as this module reads it."""


def initializers(pe) -> Tuple[int, List[int]]:
    """(where the table of the C++ static initializers begins, its functions in order)."""
    tables = set()
    for s in pe.sections:
        if not s.executable or not s.raw_size:
            continue
        for m in _INITTERM.finditer(pe.section_raw(s)):
            at = s.rva + m.start()
            last, first, thunk = (at + end + struct.unpack("<i", d)[0] for end, d in zip((7, 14, 19), m.groups()))
            if pe.read(thunk, 2) == b"\xFF\x25":            # jmp [rip + slot]: an import's thunk
                slot = thunk + 6 + struct.unpack("<i", pe.read(thunk + 2, 4))[0]
                if imports.name_of(pe, slot) == "_initterm" and first < last and not (last - first) % 8:
                    tables.add((first, last))
    if len(tables) != 1:
        raise StartupError(f"{len(tables)} tables of static initializers")
    (first, last), = tables
    return first, [f for f in (pe.ptr_rva(first + 8 * i) for i in range((last - first) // 8)) if f is not None]


def notifiers(pe) -> FrozenSet[int]:
    """_Init_thread_notify: the one function shaped so, on each build."""
    return frozenset(f[0] for s in pe.sections if s.executable and s.raw_size
                     for m in _NOTIFY.finditer(pe.section_raw(s)) if (f := pe.function_of(s.rva + m.start())) is not None)


class Memory:
    """The bytes the initializers left, by rva: a byte two runs leave with two values is unknown."""

    def __init__(self):
        self._pages: Dict[int, Tuple[bytearray, bytearray]] = {}      # the values, and 1 known, 2 unknown

    def put(self, rva: int, value: Optional[int]) -> None:
        page = self._pages.get(rva // PAGE)
        if page is None:
            page = self._pages[rva // PAGE] = (bytearray(PAGE), bytearray(PAGE))
        values, known = page
        i = rva % PAGE
        if known[i] and (value is None or values[i] != value) or value is None:
            known[i] = 2
        elif not known[i]:
            values[i], known[i] = value, 1

    def get(self, rva: int) -> Optional[int]:
        page = self._pages.get(rva // PAGE)
        return page[0][rva % PAGE] if page is not None and page[1][rva % PAGE] == 1 else None

    def read(self, rva: int, n: int) -> Optional[bytes]:
        """`n` bytes, None unless all are known."""
        got = [self.get(rva + i) for i in range(n)]
        return None if None in got else bytes(got)

    def u32(self, rva: int) -> Optional[int]:
        b = self.read(rva, 4)
        return None if b is None else struct.unpack("<I", b)[0]

    def u64(self, rva: int) -> Optional[int]:
        b = self.read(rva, 8)
        return None if b is None else struct.unpack("<Q", b)[0]


class After(Program):
    """A function run in the memory the static initializers left (`startup`)."""

    def __init__(self, pe, memory: Memory, quiet: FrozenSet[int], insns: Dict[int, Insn]):
        super().__init__(pe, None, insns, True, quiet)
        self.memory = memory

    def _bytes(self, addr: int, size: int) -> List[Optional[int]]:
        got = super()._bytes(addr, size)
        for i in range(size):
            if addr + i not in self.mem:
                left = self.memory.get(addr + i - self.base)
                if left is not None:
                    got[i] = left
        return got

    def _addr(self, insn, op) -> int:
        """The stack's lowest page, which a function with a large frame asks the thread for: the stack here has none."""
        if op.mem.segment and insn.reg_name(op.mem.segment) == "gs" and op.mem.disp == 0x10 and not op.mem.base \
                and not op.mem.index:
            self.give(LIMIT, 8, 0)
            return LIMIT
        return super()._addr(insn, op)

    def text(self, addr: int) -> str:
        out = b""
        while (ch := self.load(addr + len(out), 1)):
            out += bytes((ch,))
        return out.decode("latin-1")

    def _target(self, insn) -> Optional[int]:
        """The names of types and modules are compared without their case, by an import."""
        if imports.name_of(self.pe, imports.slot_of(insn, insn.address - self.base)) != "_stricmp":
            return super()._target(insn)
        a, b = (self.text(self.reg[r]).lower() for r in ("rcx", "rdx"))
        self.reg["rax"] = 0 if a == b else 1 if a > b else 0xFFFFFFFF
        return None

    def put_bytes(self, addr: int, data: bytes) -> None:
        self.mem.update((addr + i, ch) for i, ch in enumerate(data))


class Started(NamedTuple):
    table: int                          # the initializers' table
    count: int                          # its functions
    ended: int                          # those whose run is believed
    refused: Dict[str, int]             # why the others are not -> how many
    memory: Memory


def _settled(run: Program, index: Optional[int]) -> bool:
    """Is everything the run read before writing it the TLS index, or a mark it left an epoch in?"""
    for d in {a & ~3 for a in run.assumed}:
        if d == index:
            continue
        at = run.base + d
        if not all(at + i in run.written for i in range(4)) or not EPOCH <= run.load(at, 4) < EPOCH + EPOCHS:
            return False
    return True


def run(pe, functions: Optional[List[int]] = None) -> Started:
    """Run the static initializers (or `functions` alone), each by itself."""
    table, every = initializers(pe)
    quiet, index = notifiers(pe), pe.tls_index()
    insns: Dict[int, Insn] = {}
    memory, refused, ended = Memory(), {}, 0
    for f in every if functions is None else functions:
        p, why = Program(pe, None, insns, True, quiet), None
        try:
            p.call(f, STEPS)
        except EmuError as e:
            why = re.sub(r":? ?(at )?-?0x[0-9a-f]+", "", re.sub(r"`(\w+) [^`]*`", r"`\1`", str(e)))
        if why is None and not _settled(p, index):
            why = "read memory another initializer may have changed"
        if why is None:
            ended += 1
        else:
            refused[why] = refused.get(why, 0) + 1
        for a, v in p.written.items():
            rva = a - pe.image_base
            if 0 <= rva < pe.size_of_image:
                memory.put(rva, v if why is None else None)
    return Started(table, len(every), ended, refused, memory)
