# SPDX-License-Identifier: MIT
"""Control-flow facts over a reader's blocks, shared by every walk that needs them.

A FUNCTION is its .pdata primary entry with every part chained to it (cold code the compiler
split off into rows of its own): a jmp into a part of the same function is a jump, a jmp to any
other entry (a .pdata begin or a direct call's target) is a tail call. A block the reader cut for
length goes on at its end (vtables.BLOCK_CAP; no real block is that long).

On that one rule: where control goes after a block, every block a descent from a place reaches,
the places jumps land in a function, whether an instruction runs again (a loop) and whether a jump
closes one, and the calls a place reaches. `null_store` names an instruction that always faults: a store to the null page,
which the engine's fatal-error report (0x819104 on Steam) executes on purpose; luastack ends a
path there as it does at int3.
"""

from __future__ import annotations

from typing import Callable, Dict, Iterator, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM

from .vtables import mnemonic

MAX_BLOCKS = 6000        # blocks one descent visits
NULL_PAGE = 0x10000      # a store below this address faults
_MOVES = ("mov", "movss", "movsd", "movaps", "movups", "movd", "movq", "movdqa", "movdqu")


def null_store(insn) -> bool:
    """A move into an absolute address in the null page: it always faults (`mov dword ptr [0], 0`)."""
    ops = insn.operands
    return mnemonic(insn) in _MOVES and bool(ops) and ops[0].type == X86_OP_MEM and not ops[0].mem.base \
        and not ops[0].mem.index and 0 <= ops[0].mem.disp < NULL_PAGE


class FlowGraph:
    """Control flow over a BindingReader's blocks (its `_block`, `entries` and `pe`)."""

    def __init__(self, reader):
        self.r = reader
        self.pe = reader.pe
        self.base = reader.pe.image_base
        self._primary: Dict[int, Optional[int]] = {}
        self._targets: Dict[int, frozenset] = {}
        self._loops: Dict[Tuple[int, int], bool] = {}

    @property
    def entries(self) -> Set[int]:
        if not self.r.entries:
            self.r._call_sites()                         # .pdata begins and direct call targets
        return self.r.entries

    def primary(self, rva: int) -> Optional[int]:
        """The .pdata primary entry of the function holding `rva` (None: no .pdata row holds it)."""
        if rva not in self._primary:
            fn = self.pe.function_of(rva)
            self._primary[rva] = fn[0] if fn else None
        return self._primary[rva]

    def local(self, t: int, primary: Optional[int]) -> bool:
        """A jmp to t stays in the function `primary`: t is no entry, or a part of the same one."""
        return t not in self.entries or (primary is not None and self.primary(t) == primary)

    def successors(self, blk, primary: Optional[int] = None, follow_tail: bool = False) -> List[int]:
        """Where control goes after a block (a tail call's target only when `follow_tail`)."""
        if not blk:
            return []
        last = blk[-1]
        m, ops = mnemonic(last), last.operands
        nxt = last.address - self.base + last.size
        if m in ("ret", "int3", "ud2", "hlt"):
            return []
        if not m.startswith("j"):
            return [nxt]                                  # a block cut for length
        out = [] if m == "jmp" else [nxt]
        t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
        if t is not None and (m != "jmp" or follow_tail or self.local(t, primary)):
            out.append(t)
        return out

    def reach(self, start: int, primary: Optional[int] = None, follow_tail: bool = False,
              allow: Optional[Callable[[int], bool]] = None,
              stop: Optional[Callable[[list], bool]] = None) -> Iterator[Tuple[int, list]]:
        """(start, block) for every block reachable from `start` by jumps (calls not entered). A
        block `stop` accepts is reported but not left; a place `allow` refuses is not entered."""
        work, seen = [start], set()
        while work and len(seen) < MAX_BLOCKS:
            pos = work.pop()
            if pos in seen or (allow is not None and not allow(pos)):
                continue
            seen.add(pos)
            blk = self.r._block(pos)
            yield pos, blk
            if blk and not (stop is not None and stop(blk)):
                work.extend(self.successors(blk, primary, follow_tail))

    def targets(self, fn: int) -> frozenset:
        """Every place a jump inside fn lands: a walk starts a block at each, so the paths that fall
        into one meet the paths that jump there."""
        got = self._targets.get(fn)
        if got is None:
            primary = self.primary(fn)
            out = set()
            for _pos, blk in self.reach(fn, primary):
                if blk and mnemonic(blk[-1]).startswith("j"):
                    last = blk[-1]
                    ops = last.operands
                    t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
                    if t is not None and (mnemonic(last) != "jmp" or self.local(t, primary)):
                        out.add(t)
            got = self._targets[fn] = frozenset(out)
        return got

    def in_loop(self, site: int) -> bool:
        """The instruction at `site` runs again: control comes back to it from its successor."""
        blk = self.r._block(site)
        if not blk:
            return False
        nxt = site + blk[0].size
        primary = self.primary(site)
        return any(any(i.address - self.base == site for i in b) for _p, b in self.reach(nxt, primary))

    def closes_loop(self, site: int, t: int) -> bool:
        """The jump at `site` to `t` closes a loop: control comes back to `site` from `t`. Every
        loop has a jump back to a lower address, but not every such jump is a loop's: MSVC lays a
        branch's tail out after the function's ret and jumps back from it into the main line."""
        key = (site, t)
        got = self._loops.get(key)
        if got is None:
            primary = self.primary(site)
            got = self._loops[key] = any(any(i.address - self.base == site for i in b)
                                         for _p, b in self.reach(t, primary))
        return got

    def calls_from(self, start: int, ends: Callable[[int], bool]) -> Set[str]:
        """Every call reachable from `start` (direct ones by address, others by operand; a tail call
        counts); a call `ends` says does not return ends its path."""
        out: Set[str] = set()
        primary = self.primary(start)

        def stop(blk) -> bool:
            for insn in blk:
                ops = insn.operands
                if mnemonic(insn) == "call":
                    t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
                    out.add(f"{t:#x}" if t is not None else insn.op_str)
                    if t is not None and ends(t):
                        return True
            last = blk[-1]
            if mnemonic(last) == "jmp":
                ops = last.operands
                t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
                if t is None or not self.local(t, primary):
                    out.add(f"{t:#x}" if t is not None else last.op_str)
            return False

        for _pos, _blk in self.reach(start, primary, stop=stop):
            pass
        return out
