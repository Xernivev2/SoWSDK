# SPDX-License-Identifier: MIT
"""What callers pass a virtual function and do with its result, at the calls through the table of an
object whose class is known (roadmap 3.11, steps 3, 5 and 7): arguments.json's `slot_calls`, the callers'
side of a slot's signature.

THE CALLS are those the walk of the objects (objwalk.py) sees in every function the classes' own functions
hand their object, or something of it, to: `mov t, [obj]` and then `call [t + 8k]`, or slot k loaded into a
register that is called or jumped to, with that object in rcx. Its class is the one the walk knows there, a
class check it stands under included; the object a pointer of a class leads to has the class that pointer's
type names (pointed.py).

AT A SITE the uses of rax and of xmm0 after the call are read as at a direct call's
(callsites.CallSites: a test, a compare, an address read through, a conversion, a store, a later
call's parameter, the caller's own result). returns.c_type says what they prove; a tail jump hands
the result to the caller's caller and uses none of it.

WHAT A CALL PASSES, on every path to it:
- `passes`: a parameter register the caller writes on the straight code before the call and that
  nothing reads in between, the call's own operand included (`mov r8, [rcx]; call [r8 + 128h]`). No
  code after the call can read it (a call through a pointer changes it), and MSVC leaves no register
  write that nothing reads (implreturns.py's premise): the function called takes it. Only plain
  moves, setcc and zeroing count: an instruction with another result (cdq, sub's flags) may be there
  for that. A byte or word written where an earlier call or the caller's own parameter was is the
  whole parameter, the rest of the register being that; over a value written since (`xor edx, edx;
  cmp [rcx + 8], edx; sete dl`) it may be the low part of a wider one, and counts as a dword.
- `stale`: the first position that cannot be a parameter: on some path its integer register and, on
  some path, its xmm register hold what an earlier call left there. A caller sets every parameter
  after the last call that changes its register, so the list ends before it. A register still
  holding what the function was entered with may be the function's own parameter, passed on.

MEASURED on both builds, alike, 2026-12-21; the counts are in the roadmap's item 3.11.
"""

from __future__ import annotations

import types
from typing import Callable, Dict, FrozenSet, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_REG

from .registers import clobbers
from .slotparams import PARAMS, POSITION, VOLATILE, effects, ends_path, reg_name
from .vtables import mnemonic

BUDGET = 20000                      # instructions one walk reads, over all its paths
RESULT = frozenset({"rax"})
ENTRY, WRITTEN, GONE = "entry", "written", "gone"      # what a parameter register holds: see passes()
FLOAT = frozenset({"movss", "cvtsd2ss", "cvtsi2ss"})   # a float written in xmm
DOUBLE = frozenset({"movsd", "cvtss2sd", "cvtsi2sd"})
MOVES = FLOAT | DOUBLE | {"mov", "lea", "movzx", "movsx", "movsxd", "movd", "movq", "movaps", "movups",
                          "cvttss2si", "cvttsd2si"}
ZEROES = frozenset({"xor", "xorps"})


class SlotCalls:
    """What the calls of functions pass and what is done with their results (reader: a BindingReader; fg: a
    FlowGraph; calls: a callsites.CallSites, for the uses after each)."""

    def __init__(self, reader, fg, calls, block=None):
        self.fg, self.calls = fg, calls
        self._block = block or reader._block            # vtables.own_blocks in a scan: a cache of its own
        self.base = reader.pe.image_base
        self._uses: Dict[int, Dict] = {}
        self._written: Dict[Tuple[int, int], FrozenSet[str]] = {}
        self._passes: Dict[int, Dict[int, Tuple[Dict[str, int], Optional[int]]]] = {}
        self._decoder = types.SimpleNamespace(_block=self._block)

    def _clobbers(self, t: Optional[int]) -> FrozenSet[str]:
        """The registers a call may change: what its callee is seen to write (registers.clobbers) and
        its result's, every volatile one through a pointer."""
        if t is None:
            return VOLATILE
        return clobbers(self._decoder, self.base, self.fg, lambda _t: False, self._written, t) | RESULT

    # -- what each call passes -------------------------------------------------------------------
    def passes(self, fn: int) -> Dict[int, Tuple[Dict[str, int], Optional[int]]]:
        """{call or tail jump in fn: ({parameter register: the widest write only the call can read},
        the first position that cannot be a parameter)}; {} when the walk is cut (BUDGET)."""
        if fn not in self._passes:
            self._passes[fn] = self._pass_walk(fn)
        return self._passes[fn]

    def _pass_walk(self, fn: int) -> Dict[int, Tuple[Dict[str, int], Optional[int]]]:
        prim = self.fg.primary(fn)
        into: Dict[int, Dict[str, FrozenSet[str]]] = {fn: {r: frozenset({ENTRY}) for r in PARAMS}}
        work, n = [fn], 0
        held: Dict[int, Dict[str, FrozenSet[str]]] = {}     # call -> what each register may hold there
        only: Dict[int, Dict[str, int]] = {}                # call -> the writes only it can read
        while work:
            pos = work.pop()
            blk = self._block(pos) or []
            n += len(blk)
            if n > BUDGET:
                return {}
            state, goes = self._pass_block(blk, dict(into[pos]), prim, held, only)
            for t in goes:
                old = into.get(t)
                new = state if old is None else {r: old[r] | state[r] for r in PARAMS}
                if new != old:
                    into[t] = new
                    work.append(t)
        return {at: (only[at], _stale(held[at])) for at in held}

    def _pass_block(self, blk, state, prim, held, only) -> Tuple[Dict[str, FrozenSet[str]], List[int]]:
        """One block: (what the parameter registers hold after it, where it goes on)."""
        unread: Dict[str, int] = {}                         # written here, read by nothing since
        for insn in blk:
            m, ops, at = mnemonic(insn), insn.operands, insn.address - self.base
            if ends_path(insn, m):
                return state, []
            direct = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
            reads, writes, low = effects(insn, m, ops)
            if m == "call" or (m == "jmp" and not (direct is not None and self.fg.local(direct, prim))):
                there = held.setdefault(at, dict.fromkeys(PARAMS, frozenset()))
                mine = only.setdefault(at, {})
                for r in PARAMS:
                    there[r] = there[r] | state[r]
                for r, width in unread.items():
                    if r not in reads:                      # call [r8 + 128h] reads r8 itself
                        mine[r] = max(mine.get(r, 0), width)
                if m == "jmp":
                    return state, list(self.fg.successors(blk, prim)) if direct is None else []
                changed = self._clobbers(direct)
                state = {r: frozenset({GONE}) if r in changed else s for r, s in state.items()}
                unread = {}
                continue
            if m.startswith("j"):
                break
            for r in PARAMS:
                if r in reads or r in low:
                    unread.pop(r, None)
                if r in writes:
                    unread.pop(r, None)
                    if (m in MOVES or m.startswith("set") or (m in ZEROES and r not in reads)) \
                            and ops[0].type == X86_OP_REG and reg_name(insn, ops[0].reg) == r:
                        width = 4 if m in FLOAT else 8 if m in DOUBLE else ops[0].size
                        unread[r] = max(width, 4) if WRITTEN in state[r] else width
                    state[r] = frozenset({WRITTEN})
        return state, list(self.fg.successors(blk, prim))

    # -- what is done with the result --------------------------------------------------------------
    def uses(self, at: int, size: int, tail: bool) -> Dict[str, List]:
        """{register: [[use, width, conversions]]} of the result after the call at `at`."""
        if tail:
            return {}
        if at not in self._uses:
            got = {}
            for reg in ("rax", "xmm0"):
                ev = sorted({(u, w, tuple(c)) for u, w, c, _p in self.calls.uses_from(at + size, reg)}, key=str)
                if ev:
                    got[reg] = [[u, w, list(c)] for u, w, c in ev]
            self._uses[at] = got
        return self._uses[at]


def _stale(held: Dict[str, FrozenSet[str]]) -> Optional[int]:
    """The first position of which no register can hold a parameter: each holds, on some path, what an
    earlier call left."""
    for p in sorted(set(POSITION.values())):
        if all(GONE in held[r] for r in PARAMS if POSITION[r] == p):
            return p
    return None


def read(sc: SlotCalls, through: Dict, leads: Callable[[str, int], Tuple[Optional[str], Optional[str]]]) -> Dict:
    """arguments.json's slot_calls: {"sites": {a call: its slot, what it passes, what its caller does with the result},
    "classes": {class: the calls through the table of an object of it}, "objects": {an object of pointers.json: those
    of an object behind its pointers, where no class of it is known}}, of the calls the object walk saw
    (fields.places_of's `through`); leads(class, offset): (the class of what the pointer there leads to, the object of
    pointers.json it is), None where not known."""
    sites: Dict[int, Dict] = {}
    of: Dict[str, Dict[str, Set[int]]] = {"classes": {}, "objects": {}}
    for (cls, path), those in sorted(through.items()):
        on, obj = (cls, None) if path == (0,) else leads(cls, path[0]) if len(path) == 2 and path[1] == 0 else (None, None)
        for f, slot, at, size, tail in sorted(those) if on is not None or obj is not None else ():
            of["classes" if on is not None else "objects"].setdefault(on or obj, set()).add(at)
            site = sites.setdefault(at, dict({"slot": slot, "tail": tail}, **sc.uses(at, size, tail)))
            passed, stale = sc.passes(f).get(at, ({}, None))
            if passed:
                have = site.setdefault("passes", {})
                have.update({r: max(w, have.get(r, 0)) for r, w in sorted(passed.items())})
            if stale is not None:
                site["stale"] = min(stale, site.get("stale", stale))
    return {**{k: {c: [f"{at:#x}" for at in sorted(ats)] for c, ats in sorted(v.items())} for k, v in of.items()},
            "sites": {f"{at:#x}": sites[at] for at in sorted(sites)}}
