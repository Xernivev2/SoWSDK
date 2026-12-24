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
  The fifth parameter and those after it lie on the stack, from 0x20 bytes above rsp on: the first
  place there that some way from the function's entry to the call writes nothing in is none, nor is any
  after it. A place may hold a local too, so one that is written says nothing by itself; but a register
  pushed there is one the function saves, no parameter (MSVC pushes none). Followed through rsp and what
  is copied or made from it; an address of the place itself that is taken counts as a write, a write by
  an index as one anywhere.
- on the stack (`s5`, `s6`, ... in `passes`; `floats`: those stored from an xmm register): a place there
  written on every way since the call before, that nothing in the whole function reads, nor may reach by an
  address taken at the place or between it and the callee's home space. A local is read somewhere, and a store
  nothing reads is none MSVC leaves: the function called takes it, as wide as it is stored (measured
  2026-12-23). Not in a function with a handler for exceptions (its .pdata row says so): what cleans up
  after one reads the frame too, and is no code of the function's.

MEASURED on both builds, alike, 2026-12-21; the counts are in the roadmap's item 3.11.
"""

from __future__ import annotations

import itertools
import types
from typing import Callable, Dict, FrozenSet, Iterable, List, Mapping, Optional, Set, Tuple

from capstone import CS_AC_WRITE
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .registers import clobbers
from .slotparams import PARAMS, POSITION, VOLATILE, effects, ends_path, memory_access, reg_name
from .vtables import mnemonic

BUDGET = 20000                      # instructions one walk reads, over all its paths
RESULT = frozenset({"rax"})
INTEGERS = frozenset({"rcx", "rdx", "r8", "r9"})
ENTRY, WRITTEN, GONE = "entry", "written", "gone"      # what a parameter register holds: see passes()
FLOAT = frozenset({"movss", "cvtsd2ss", "cvtsi2ss"})   # a float written in xmm
DOUBLE = frozenset({"movsd", "cvtss2sd", "cvtsi2sd"})
MOVES = FLOAT | DOUBLE | {"mov", "lea", "movzx", "movsx", "movsxd", "movd", "movq", "movaps", "movups",
                          "cvttss2si", "cvttsd2si"}
ZEROES = frozenset({"xor", "xorps"})
FIFTH = 0x20                        # above rsp at a call: the fifth parameter, after the callee's home space
ANYWHERE = -(1 << 32)               # below every place in a frame


class Frame:
    """What is known of a function's frame at a place: `at`: {a register that holds an address in it: how far from rsp at the entry, None
    where two ways bring different ones}; `wrote`: the 8-byte places written on every way there, None where any may be; `fresh`: {a place
    written on every way since the last call: (how wide, whether from an xmm register)}. `read` and `taken`, one for the whole function: the
    places read anywhere in it, and those whose address is (a place read by an index too: what lies past it may be)."""
    __slots__ = ("at", "wrote", "fresh", "read", "taken")

    def __init__(self, at: Dict[str, Optional[int]], wrote: Optional[FrozenSet[int]] = frozenset(), fresh: Mapping[int, Tuple[int, bool]] = types.MappingProxyType({}),
                 read: Optional[Set[int]] = None, taken: Optional[Set[int]] = None):
        self.at, self.wrote, self.fresh = dict(at), wrote, dict(fresh)
        self.read, self.taken = set() if read is None else read, set() if taken is None else taken

    def __eq__(self, other) -> bool:
        return (self.at, self.wrote, self.fresh) == (other.at, other.wrote, other.fresh)

    def copy(self) -> "Frame":
        return Frame(self.at, self.wrote, self.fresh, self.read, self.taken)

    def meet(self, other: "Frame") -> "Frame":
        return Frame({r: self.at[r] if r in self.at and r in other.at and self.at[r] == other.at[r] else None for r in {*self.at, *other.at}},
                     other.wrote if self.wrote is None else self.wrote if other.wrote is None else self.wrote & other.wrote,
                     {k: min(w, other.fresh[k]) for k, w in self.fresh.items() if k in other.fresh}, self.read, self.taken)

    def _written(self, off: Optional[int], size: int):
        """`size` bytes at an address in the frame may hold something now; an address not known may be any."""
        self.wrote = None if off is None or self.wrote is None else self.wrote | {k & ~7 for k in range(off, off + max(size, 1))}

    def _stored(self, insn, ops, off: Optional[int], size: int):
        """A store of `size` bytes: those of its places that were stored for a call hold something else now."""
        if off is None:
            self.fresh.clear()
            return
        for k in [k for k in self.fresh if off < k + 8 and k < off + size]:
            del self.fresh[k]
        if size <= 8:
            src = ops[1] if len(ops) == 2 else None
            self.fresh[off] = size, src is not None and src.type == X86_OP_REG and reg_name(insn, src.reg).startswith("xmm")

    def step(self, insn, m: str, ops, writes: Iterable[str]):
        """An instruction that is no call and no jump."""
        def moved(r: Optional[str], by: Optional[int]) -> Tuple[bool, Optional[int]]:
            return r in self.at, None if self.at.get(r) is None or by is None else self.at[r] + by

        def place(mem) -> Tuple[bool, Optional[int]]:
            regs = [reg_name(insn, r) for r in (mem.base, mem.index) if r]
            return moved(next((r for r in regs if r in self.at), None), None if mem.index else mem.disp)
        for i, op in enumerate(ops):
            known, off = place(op.mem) if op.type == X86_OP_MEM else (False, None)
            if not known:
                continue
            how, stores = memory_access(m, i)
            if m == "lea" or op.mem.index:
                self.taken.add(ANYWHERE if off is None and not op.mem.index else self._least(insn, op.mem))
            elif how and not (m == "and" and ops[1].type == X86_OP_IMM and not ops[1].imm):
                self.read.update({ANYWHERE} if off is None else {k & ~7 for k in range(off, off + max(op.size, 1))})
            if stores and m != "lea":
                self._stored(insn, ops, off, op.size)
            if m == "lea" or op.access & CS_AC_WRITE:
                self._written(off, op.size if m != "lea" else 1)
        dst, src = reg_name(insn, ops[0].reg) if ops and ops[0].type == X86_OP_REG else None, ops[1] if len(ops) == 2 else None
        known, off = False, None
        if m in ("push", "pop"):
            _known, self.at["rsp"] = moved("rsp", 8 if m == "pop" else -8)
            writes = set(writes) - {"rsp"}
        elif src is not None and m == "mov" and src.type == X86_OP_REG and ops[0].size == 8:
            known, off = moved(reg_name(insn, src.reg), 0)
        elif src is not None and m == "lea":
            known, off = place(src.mem)
        elif src is not None and m in ("add", "sub", "and"):
            by = None if m == "and" or src.type != X86_OP_IMM else src.imm if m == "add" else -src.imm
            known, off = moved(reg_name(insn, src.reg) if dst not in self.at and src.type == X86_OP_REG else dst, by)
        self.called(writes)
        if known and dst is not None or "rsp" in writes:
            self.at[dst if known else "rsp"] = off

    def through(self, insn, ops):
        """A call or a jump through a pointer that lies in the frame reads it."""
        for op in ops:
            r = reg_name(insn, op.mem.base) if op.type == X86_OP_MEM and op.mem.base else None
            if r in self.at:
                self.read.add(ANYWHERE if self.at[r] is None else self.at[r] + op.mem.disp & ~7)

    def _least(self, insn, mem) -> int:
        """The least place an address with an index reaches: its base's (a row's first element)."""
        base = self.at.get(reg_name(insn, mem.base)) if mem.base else None
        return ANYWHERE if base is None else base + mem.disp

    def called(self, changed: Iterable[str]):
        for r in changed:
            self.at.pop(r, None)

    def unset(self) -> Optional[int]:
        """The first position on the stack that some way to a call made here writes nothing for; None where that is not known."""
        rsp = self.at.get("rsp")
        if rsp is None or self.wrote is None:
            return None
        return next(p for p in itertools.count(5) if self.place(p) not in self.wrote)

    def place(self, position: int) -> int:
        """Where a call made here has the parameter at a position on the stack."""
        return self.at["rsp"] + FIFTH + 8 * (position - 5)

    def given(self) -> Dict[int, Tuple[int, int, bool]]:
        """{a position on the stack: (its place, how wide, whether from an xmm register)} of what is stored for a call made here, if nothing else
        in the function has a use for it (`alone`). The frame ends at the return address."""
        rsp = self.at.get("rsp")
        if rsp is None:
            return {}
        first = rsp + FIFTH
        return {5 + (k - first) // 8: (k, *what) for k, what in self.fresh.items() if first <= k < 0 and (k - first) % 8 == 0}

    def alone(self, rsp: int, place: int) -> bool:
        """Nothing in the function reads the place, nor may by an address: one at a place between it and the callee's home space."""
        return not ({place, ANYWHERE} & self.read or ANYWHERE in self.taken or any(rsp + FIFTH <= t < place + 8 for t in self.taken))


class SlotCalls:
    """What the calls of functions pass and what is done with their results (reader: a BindingReader; fg: a
    FlowGraph; calls: a callsites.CallSites, for the uses after each)."""

    def __init__(self, reader, fg, calls, block=None):
        self.fg, self.calls = fg, calls
        self._block = block or reader._block            # vtables.own_blocks in a scan: a cache of its own
        self.pe, self.base = reader.pe, reader.pe.image_base
        self._uses: Dict[int, Dict] = {}
        self._written: Dict[Tuple[int, int], FrozenSet[str]] = {}
        self._passes: Dict[int, Dict[int, Tuple[Dict[str, int], Optional[int]]]] = {}
        self._decoder = types.SimpleNamespace(_block=self._block)
        self.floats: Set[Tuple[int, str]] = set()           # (a call, a position on the stack) stored from an xmm register

    def _clobbers(self, t: Optional[int]) -> FrozenSet[str]:
        """The registers a call may change: what its callee is seen to write (registers.clobbers) and
        its result's, every volatile one through a pointer."""
        if t is None:
            return VOLATILE
        return clobbers(self._decoder, self.base, self.fg, lambda _t: False, self._written, t) | RESULT

    # -- what each call passes -------------------------------------------------------------------
    def passes(self, fn: int) -> Dict[int, Tuple[Dict[str, int], Optional[int]]]:
        """{call or tail jump in fn: ({parameter register, or position on the stack: the widest write only the
        call can read}, the first position that cannot be a parameter)}; {} when the walk is cut (BUDGET)."""
        if fn not in self._passes:
            self._passes[fn] = self._pass_walk(fn)
        return self._passes[fn]

    def _pass_walk(self, fn: int) -> Dict[int, Tuple[Dict[str, int], Optional[int]]]:
        prim = self.fg.primary(fn)
        into: Dict[int, Dict[str, FrozenSet[str]]] = {fn: {r: frozenset({ENTRY}) for r in PARAMS}}
        frames = {fn: Frame({"rsp": 0})}
        work, n = [fn], 0
        held: Dict[int, Dict[str, FrozenSet[str]]] = {}     # call -> what each register may hold there
        only: Dict[int, Dict[str, int]] = {}                # call -> the writes only it can read
        unset: Dict[Tuple[int, int], Optional[int]] = {}    # (block, call in it) -> the first parameter on the stack not written for it
        stack: Dict[Tuple[int, int], Tuple] = {}            # -> rsp, and what is stored for it there
        while work:
            pos = work.pop()
            blk = self._block(pos) or []
            n += len(blk)
            if n > BUDGET:
                return {}
            frame = frames[pos].copy()
            state, goes = self._pass_block(blk, dict(into[pos]), prim, held, only, frame, bare := {})
            unset.update({(pos, at): no for at, (no, _rsp, _given) in bare.items()})        # a block that falls into another reads its calls too
            stack.update({(pos, at): (rsp, given) for at, (_no, rsp, given) in bare.items()})
            for t in goes:
                old = into.get(t)
                new = state if old is None else {r: old[r] | state[r] for r in PARAMS}
                there = frame if old is None else frames[t].meet(frame)
                if new != old or there != frames[t]:
                    into[t], frames[t] = new, there
                    work.append(t)
        none: Dict[int, int] = {}
        for (_pos, at), no in unset.items():
            if no is not None:
                none[at] = min(no, none.get(at, no))
        on: Dict[int, List[Dict[int, Tuple[int, int, bool]]]] = {}
        for (_pos, at), (rsp, given) in stack.items():
            on.setdefault(at, []).append({p: what for p, what in given.items() if frames[fn].alone(rsp, what[0])})
        for at, ways in on.items() if not self.pe.has_handler(fn) else ():
            for p in sorted(set.intersection(*map(set, ways))):
                only[at][f"s{p}"] = min(way[p][1] for way in ways)
                if all(way[p][2] for way in ways):
                    self.floats.add((at, f"s{p}"))
        return {at: (only[at], _stale(held[at]) or none.get(at)) for at in held}

    def _pass_block(self, blk, state, prim, held, only, frame: Frame, unset: Dict[int, Tuple]) -> Tuple[Dict[str, FrozenSet[str]], List[int]]:
        """One block: (what the parameter registers hold after it, where it goes on); `frame` is brought on to its end."""
        unread: Dict[str, int] = {}                         # written here, read by nothing since
        for insn in blk:
            m, ops, at = mnemonic(insn), insn.operands, insn.address - self.base
            if ends_path(insn, m):
                return state, []
            direct = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
            reads, writes, low = effects(insn, m, ops)
            if m == "call" or (m == "jmp" and not (direct is not None and self.fg.local(direct, prim))):
                frame.through(insn, ops)
                there = held.setdefault(at, dict.fromkeys(PARAMS, frozenset()))
                mine = only.setdefault(at, {})
                for r in PARAMS:
                    there[r] = there[r] | state[r]
                for r, width in unread.items():
                    if r not in reads:                      # call [r8 + 128h] reads r8 itself
                        mine[r] = max(mine.get(r, 0), width)
                if m == "jmp":
                    return state, list(self.fg.successors(blk, prim)) if direct is None else []
                unset[at] = frame.unset(), frame.at.get("rsp"), frame.given()
                changed = self._clobbers(direct)
                frame.taken.update(ANYWHERE if off is None else off for r, off in frame.at.items() if r in INTEGERS)
                frame.called(changed)
                frame.fresh.clear()
                state = {r: frozenset({GONE}) if r in changed else s for r, s in state.items()}
                unread = {}
                continue
            if m.startswith("j"):
                break
            frame.step(insn, m, ops, writes)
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
    """The first position of the registers' of which none can hold a parameter: each holds, on some path, what an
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
                if floats := sorted({r for r in passed if (at, r) in sc.floats}):
                    site["floats"] = floats
            if stale is not None:
                site["stale"] = min(stale, site.get("stale", stale))
    return {**{k: {c: [f"{at:#x}" for at in sorted(ats)] for c, ats in sorted(v.items())} for k, v in of.items()},
            "sites": {f"{at:#x}": sites[at] for at in sorted(sites)}}
