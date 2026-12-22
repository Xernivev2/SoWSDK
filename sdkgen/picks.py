# SPDX-License-Identifier: MIT
"""What a small function picks from the object it is handed: one place, or one bit of one (roadmap 3.16 step 2).

`IsDead` is no field that the save code reads: it asks `F(member, 2)`, which returns bit 2 of the eight bytes at +0x508, and
the loading code calls `G(member, 2, value)`, which sets that bit. What such a function does is seen by running it
(`emulate.Program`) on a made-up object, whose bytes are all known:

- one that reads one place of it, writes nothing there and returns what lies there, whichever bytes do, picks the PLACE; one
  that returns whether that is zero, its TRUTH; one that returns 1 for one bit of it set, whatever the others are, that BIT;
- one that sets one bit where it is handed 1 and clears it where it is handed 0, and changes no other, PUTS that bit;
- one that takes a number and returns its name, for every value of one of the exe's enums, NAMES that enum's values.

Any other function (one that follows a pointer, counts, or asks a global) picks nothing here."""

from __future__ import annotations

from typing import Dict, List, NamedTuple, Optional, Set, Tuple

from .emulate import EmuError, Program
from .startup import notifiers

OBJECT, SPAN = 0x5_0000_0000, 0x10000      # where the made-up object lies, and how far
STEPS = 400                                # instructions one run may take
NAMING = 1 << 14                           # and one that builds an enum's table first
OTHER = 0x7A6B_5C4D                        # in rdx, where the caller gives nothing the walk knows


class Pick(NamedTuple):
    at: int                                # the place's offset in the object
    width: int                             # bytes
    bit: Optional[int] = None              # the one bit it answers for; None: the place's own value
    how: str = "value"                     # "value" in rax, "single" in xmm0, "truth": whether it is not 0, "bit"


class Handed(Program):
    """A run on the made-up object: which of its places it read."""

    def __init__(self, pe, insns: Dict, fill):
        super().__init__(pe, None, insns)
        self.fill, self.read = fill, set()                          # fill(an offset): the byte there

    def _bytes(self, addr: int, size: int) -> List[Optional[int]]:
        if not OBJECT <= addr < OBJECT + SPAN:
            return super()._bytes(addr, size)
        self.read.add((addr - OBJECT, size))
        return [self.mem.get(addr + i, self.fill(addr - OBJECT + i)) for i in range(size)]

    def changed(self) -> Dict[int, int]:
        """{an offset in the object: its byte now}, of those the run changed."""
        return {a - OBJECT: v for a, v in self.written.items() if OBJECT <= a < OBJECT + SPAN and v != self.fill(a - OBJECT)}


def pattern(seed: int):
    return lambda off: off * 167 + seed * 89 + (off >> 8) * 31 + 1 & 0xFF


class Picks:
    """What functions pick, each asked once for each number it is handed. `enums`: schemas.json's."""

    def __init__(self, pe, enums=()):
        self.pe, self.enums = pe, [(e["name"], [(n, v) for n, v in e["values"]]) for e in enums]
        self.insns: Dict = {}
        self.quiet = None
        self.known: Dict[Tuple, Optional[Pick]] = {}
        self.named: Dict[int, Optional[str]] = {}

    def __call__(self, fn: int, k: Optional[int], put: bool = False) -> Optional[Pick]:
        """`k`: the number in rdx; None: unknown, so the answer may not depend on it. put: the bit it sets."""
        if (fn, k, put) not in self.known:
            asked = {(self._put if put else self._pick)(fn, x) for x in ((k,) if k is not None else (0, 1, OTHER))}
            self.known[fn, k, put] = asked.pop() if len(asked) == 1 else None
        return self.known[fn, k, put]

    def _run(self, fn: int, k: int, fill, value: int = 0) -> Optional[Handed]:
        p = Handed(self.pe, self.insns, fill)
        p.reg.update(rcx=OBJECT, rdx=k, r8=value)
        try:
            p.call(fn, STEPS)
        except EmuError:
            return None
        return p

    def _pick(self, fn: int, k: int) -> Optional[Pick]:
        places: Set[Tuple[int, int]] = set()
        whole = single = True
        for seed in (1, 2, 3):
            p = self._run(fn, k, pattern(seed))
            if p is None or p.changed() or len(p.read) != 1:
                return None
            places |= p.read
            (off, size), = p.read
            there = bytes(pattern(seed)(off + i) for i in range(size))
            whole = whole and p.reg["rax"].to_bytes(8, "little")[:size] == there
            single = single and size == 4 and p.xmm.get("xmm0", [None])[:4] == list(there)
        if len(places) != 1:
            return None
        (off, size), = places
        return Pick(off, size, None, "single" if single else "value") if single or whole else self._bit(fn, k, off, size)

    def _bit(self, fn: int, k: int, off: int, size: int) -> Optional[Pick]:
        def answer(v: int) -> Optional[int]:
            there = v.to_bytes(size, "little")
            p = self._run(fn, k, lambda at: there[at - off] if off <= at < off + size else 0xA5)
            return None if p is None or p.read != {(off, size)} else p.reg["rax"] & 0xFF
        every = (1 << 8 * size) - 1
        if answer(0) != 0 or answer(every) != 1:
            return None
        said = [n for n in range(8 * size) if answer(1 << n) == 1]
        if len(said) == 8 * size:
            return Pick(off, size, None, "truth")
        return Pick(off, size, said[0], "bit") if len(said) == 1 and answer(every ^ 1 << said[0]) == 0 else None

    def _put(self, fn: int, k: int) -> Optional[Pick]:
        """Over an object of zeros and one of ones: which bit the value 1 sets and 0 clears, and that nothing else changes."""
        said = set()
        for byte, value in ((0, 1), (0xFF, 0), (0, 0), (0xFF, 1)):
            p = self._run(fn, k, lambda _at, byte=byte: byte, value)
            if p is None:
                return None
            bits = [(at, n) for at, v in p.changed().items() for n in range(8) if (v ^ byte) >> n & 1]
            if (byte == 0) != (value == 1):
                if bits:
                    return None                         # it is so already
            elif len(bits) != 1 or len({r for r in p.read if r[0] <= bits[0][0] < r[0] + r[1]}) != 1:
                return None
            else:
                (off, size), = {r for r in p.read if r[0] <= bits[0][0] < r[0] + r[1]}
                said.add(Pick(off, size, 8 * (bits[0][0] - off) + bits[0][1], "bit"))
        return said.pop() if len(said) == 1 else None

    # -- a number's name ----------------------------------------------------------------------------------
    def enum(self, fn: int) -> Optional[str]:
        """The enum for each of whose values fn returns its name; None where two are, or it has fewer than three."""
        if fn not in self.named:
            said: Dict[int, Optional[str]] = {}

            def name(k: int) -> Optional[str]:
                if k not in said:
                    said[k] = self._name(fn, k)
                return said[k]
            fit = [e for e, values in self.enums if len(values) > 2 and all(name(v) == n for n, v in values)]
            self.named[fn] = fit[0] if len(fit) == 1 else None
        return self.named[fn]

    def _name(self, fn: int, k: int) -> Optional[str]:
        if self.quiet is None:
            self.quiet = notifiers(self.pe)
        p = Program(self.pe, None, self.insns, True, self.quiet)
        p.reg.update(rcx=k & 0xFFFFFFFF)
        try:
            p.call(fn, NAMING)
        except EmuError:
            return None
        return self.pe.cstr(p.reg["rax"] - self.pe.image_base)
