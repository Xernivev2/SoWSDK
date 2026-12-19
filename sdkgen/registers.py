# SPDX-License-Identifier: MIT
"""What a call changes of the volatile registers: one reading for the argument walk
(argcallees.Callees.clobbers) and the value walk (globalobj.GlobalObjects.values_before).

MSVC keeps a volatile register across a call only when the callee leaves it, and whole-program
optimization lets the caller rely on that: a constructor keeps using rcx after calling its base's
constructor (`call 0x4DD214; lea rax, [table]; mov [rcx], rax`, CinemaPlayer's 0x19CD998 on Steam).
So a walk drops a register at a call only where the callee is seen to write it on a path that
returns, or after a call through a pointer (the ABI's rule: no caller relies on a register across
one); what it cannot read proves nothing.
"""

from __future__ import annotations

from typing import Callable, Dict, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_REG

from .argvalues import VOLATILE
from .vtables import _norm, mnemonic


def clobbers(reader, base: int, fg, ends: Callable[[int], bool], cache: Dict[Tuple[int, int], frozenset], fn: int,
             depth: int = 3) -> frozenset:
    """The volatile registers (besides rax and xmm0) a call of fn is seen to change: those it
    writes on a path that returns, and those its callees change; a call through a pointer
    changes every one (the ABI's rule: no caller relies on a register across it). What the walk
    cannot read (a callee `depth` calls down, a switch, a walk cut short) proves nothing, so
    a register it may change is kept: whole-program optimization lets the caller rely on what
    a callee leaves (`mov rcx, r11` after two calls). A register the function pushes is its own
    to restore. `reader` gives blocks (`_block`) decoded at image base `base`, `fg` is a
    flowgraph.FlowGraph, `ends(t)` says a call of t never returns, and `cache` holds what was read, by
    (function, depth)."""
    key = (fn, depth)
    if key in cache:
        return cache[key]
    cache[key] = frozenset()                            # recursion guard: nothing seen
    out, saved = set(), set()
    work = [(fn, frozenset())]
    seen, n = set(), 0
    while work and n < 3000:
        pos, written = work.pop()
        if (pos, written) in seen:
            continue
        seen.add((pos, written))
        for insn in reader._block(pos) or ():
            n += 1
            m, ops = mnemonic(insn), insn.operands
            if m in ("call", "jmp"):
                t = ops[0].imm - base if ops and ops[0].type == X86_OP_IMM else None
                if m == "jmp" and t is None:
                    break                               # a switch, or a tail call it cannot name
                if m == "jmp" and fg.local(t, fg.primary(fn)):
                    work.append((t, written))
                    break
                if t is not None and ends(t):
                    break                               # the call does not return: nor does this path
                written = written | (VOLATILE if t is None else
                                     clobbers(reader, base, fg, ends, cache, t, depth - 1) if depth > 0
                                     else frozenset())
                if m == "jmp":                          # a tail call: its callee returns for this one
                    out |= written
                    break
                continue
            if m == "ret":
                out |= written
                break
            if m in ("int3", "ud2", "hlt"):
                break
            if m.startswith("j"):
                if ops and ops[0].type == X86_OP_IMM:
                    work.append((ops[0].imm - base, written))
                work.append((insn.address - base + insn.size, written))
                break
            if m == "push" and ops and ops[0].type == X86_OP_REG:
                saved.add(_norm(insn.reg_name(ops[0].reg)))
            try:
                _rd, wr = insn.regs_access()
            except Exception:  # noqa: BLE001
                continue
            written = written | {x for x in (_norm(insn.reg_name(r)) for r in wr) if x in VOLATILE}
    got = frozenset(out - saved)
    cache[key] = got
    return got
