# SPDX-License-Identifier: MIT
"""What callers pass a virtual function and do with its result, at the calls through an object's own
table (roadmap 3.11, steps 3 and 5): arguments.json's `slot_calls`, the callers' side of a slot's
signature.

THE OBJECTS whose class is known where a function starts: `this` in every function of the ClassDef
classes' tables (an object whose table holds it) and in every non-virtual method item 1.7 names (its
class). A direct call or tail jump that hands the object on in rcx is followed, DEPTH calls down: it
runs on the same object.

A CALL THROUGH ITS TABLE is `mov t, [obj]` and then `call [t + 8k]`, or slot k loaded into a register
that is called or jumped to. The object, its table and a loaded slot are followed through register
copies; a register a direct call's callee is seen to write (registers.clobbers) holds none of them
after it, nor any volatile one after a call through a pointer: whole-program optimization keeps a
volatile register across a call whose callee leaves it (`mov r11, rcx; call f; call [r10 + 150h]`). A site counts only where
every path into it brings the object: one that some path reaches with another value in the register
is another object's call there.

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
from typing import Callable, Dict, FrozenSet, Iterable, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .flowgraph import null_store
from .registers import clobbers
from .slotparams import PARAMS, POSITION, VOLATILE, effects, ends_path, reg_name
from .vtables import _norm, mnemonic, own_blocks

DEPTH = 3                           # direct calls followed that hand the object on
BUDGET = 20000                      # instructions one walk reads, over all its paths
RESULT = frozenset({"rax"})
ENTRY, WRITTEN, GONE = "entry", "written", "gone"      # what a parameter register holds: see passes()
FLOAT = frozenset({"movss", "cvtsd2ss", "cvtsi2ss"})   # a float written in xmm
DOUBLE = frozenset({"movsd", "cvtss2sd", "cvtsi2sd"})
MOVES = FLOAT | DOUBLE | {"mov", "lea", "movzx", "movsx", "movsxd", "movd", "movq", "movaps", "movups",
                          "cvttss2si", "cvttsd2si"}
ZEROES = frozenset({"xor", "xorps"})
OBJ, TABLE = ("obj",), ("table",)   # what a register holds; a loaded slot is ("slot", k)


class SlotCalls:
    """Calls through the table of the object a function is handed in rcx (reader: a BindingReader;
    fg: a FlowGraph; calls: a callsites.CallSites, for the uses after each)."""

    def __init__(self, reader, fg, calls, block=None):
        self.fg, self.calls = fg, calls
        self._block = block or reader._block            # vtables.own_blocks in a scan: a cache of its own
        self.base = reader.pe.image_base
        self._walks: Dict[int, Optional[Tuple[Dict, Set[int]]]] = {}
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

    # -- one function ----------------------------------------------------------------------------
    def walk(self, fn: int) -> Optional[Tuple[Dict[int, Tuple[int, int, bool]], Set[int]]]:
        """({site: (slot, instruction size, tail)}, the functions handed the object in rcx), or None
        when the walk is cut (BUDGET)."""
        if fn not in self._walks:
            # reading what every callee writes is most of the cost, and matters only where a kept
            # register does: what holds with all of them dropped at a call and with all kept holds
            least = self._walk(fn, lambda _t: VOLATILE)
            most = self._walk(fn, lambda t: VOLATILE if t is None else RESULT)
            self._walks[fn] = least if least == most else self._walk(fn, self._clobbers)
        return self._walks[fn]

    def _walk(self, fn: int, gone: Callable[[Optional[int]], FrozenSet[str]]) -> Optional[Tuple[Dict, Set[int]]]:
        """One walk; `gone(t)`: the registers a call of t (None: through a pointer) may change."""
        prim = self.fg.primary(fn)
        into: Dict[int, FrozenSet] = {fn: frozenset({("rcx", OBJ)})}
        work, found, n = [fn], {}, 0                    # found: each block's own calls, from its last walk
        while work:
            pos = work.pop()
            blk = self._block(pos) or []
            n += len(blk)
            if n > BUDGET:
                return None
            mine: Dict[int, Tuple] = {}
            last, goes = self._block_walk(blk, pos, dict(into[pos]), prim, mine, gone)
            for t, out in goes:
                met = out if t not in into else into[t] & out
                if into.get(t) != met:
                    into[t] = met
                    work.append(t)
            found[pos] = (last, mine)
        sites: Dict[int, Tuple[int, int, bool]] = {}
        handed: Set[int] = set()
        for _p, (_last, mine) in found.items():
            for at, call in mine.items():
                # blocks overlap where a jump lands inside one, each with its own paths: a call one of
                # them does not see made on the object is, on some path, another object's
                if all(o[1].get(at) == call for q, o in found.items() if q <= at <= o[0]):
                    if call[0] == "to":
                        handed.add(call[1])
                    else:
                        sites[at] = call
        return sites, handed

    def _block_walk(self, blk, pos, held: Dict[str, Tuple], prim, mine,
                    gone) -> Tuple[int, List[Tuple[int, FrozenSet]]]:
        """(the last instruction its paths run, where it goes on with what the registers hold there);
        its calls on the object in `mine`."""
        at = pos
        for insn in blk:
            m, ops, at = mnemonic(insn), insn.operands, insn.address - self.base
            if m in ("ret", "int3", "ud2", "hlt") or null_store(insn):
                return at, []
            nxt, t = at + insn.size, None
            if m.startswith("j") or m == "call":
                t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
            if m in ("call", "jmp"):
                if m == "jmp" and t is not None and self.fg.local(t, prim):
                    return at, [(t, frozenset(held.items()))]
                if held.get("rcx") == OBJ:
                    slot = _called_slot(insn, ops, held)
                    if slot is not None:
                        mine[at] = (slot, insn.size, m == "jmp")
                    elif t is not None:
                        mine[at] = ("to", t)
                if m == "jmp":
                    return at, []
                changed = gone(t)
                held = {r: v for r, v in held.items() if r not in changed}
            elif m.startswith("j"):
                state = frozenset(held.items())
                out = [(nxt, state)] + ([(t, state)] if t is not None else [])
                cases = self.fg.cases(blk)              # a switch: its cases after the block that jumps there
                if cases:
                    for i in (self._block(nxt) or [])[:-1]:
                        _step(i, mnemonic(i), i.operands, held)
                    out += [(c, frozenset(held.items())) for c in cases]
                return at, out
            else:
                _step(insn, m, ops, held)
        return at, [(at + blk[-1].size, frozenset(held.items()))] if blk else []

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

    # -- over the image --------------------------------------------------------------------------
    def sites(self, fn: int, depth: int = DEPTH) -> Dict[int, Tuple[int, int, bool]]:
        """The calls through the table of the object fn is handed, in fn and in what it hands the
        object to, `depth` calls down."""
        out: Dict[int, Tuple[int, int, bool]] = {}
        level, seen = {fn}, set()
        for _hop in range(depth + 1):
            seen |= level
            below: Set[int] = set()
            for f in level:
                got = self.walk(f)
                if got is not None:
                    out.update(got[0])
                    below |= got[1]
            level = below - seen
        return out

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


def _called_slot(insn, ops, held) -> Optional[int]:
    """The slot of the object's table a call or a jump goes through: `[table + 8k]`, or a register
    slot k was loaded into."""
    if ops and ops[0].type == X86_OP_REG:
        what = held.get(_norm(insn.reg_name(ops[0].reg)))
        return what[1] if what and what[0] == "slot" else None
    return _slot_at(insn, ops[0], held) if ops and ops[0].type == X86_OP_MEM else None


def _slot_at(insn, op, held) -> Optional[int]:
    """The slot a memory operand names in the object's table: [table + 8k]."""
    if op.mem.base and not op.mem.index and op.mem.disp >= 0 and op.mem.disp % 8 == 0 \
            and held.get(_norm(insn.reg_name(op.mem.base))) == TABLE:
        return op.mem.disp // 8
    return None


def _step(insn, m, ops, held: Dict[str, Tuple]) -> None:
    """What the registers hold after one instruction (`held`, updated): a whole move carries the
    object, its table or a slot of it; `mov t, [object]` loads the table, `mov r, [table + 8k]` a slot;
    any other write leaves nothing known."""
    value = None
    if m == "mov" and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[0].size == 8:
        if ops[1].type == X86_OP_REG:
            value = held.get(_norm(insn.reg_name(ops[1].reg)))
        elif ops[1].type == X86_OP_MEM:
            k, op = _slot_at(insn, ops[1], held), ops[1].mem
            if k is not None:
                value = ("slot", k)
            elif op.base and not op.index and op.disp == 0 and held.get(_norm(insn.reg_name(op.base))) == OBJ:
                value = TABLE
    try:
        _rd, wr = insn.regs_access()
    except Exception:  # noqa: BLE001
        wr = ()
    for r in wr:
        held.pop(_norm(insn.reg_name(r)), None)
    if value is not None:
        held[_norm(insn.reg_name(ops[0].reg))] = value


def read(reader, fg, calls, classes: List[Dict], methods: Iterable[Dict]) -> Dict:
    """arguments.json's slot_calls: for each function whose `this` has a known class (the tables'
    functions, and the methods item 1.7 names), the sites it reaches; and each site's slot, what it
    passes and what the caller does with the result."""
    sc = SlotCalls(reader, fg, calls, own_blocks(reader))
    roots = {int(f, 16) for c in classes if (c.get("vtable") or {}).get("status") == "resolved"
             for f in c["vtable"]["slots"]} | {int(m["function"], 16) for m in methods}
    functions, sites = {}, {}
    for f in sorted(roots):
        got = sc.sites(f)
        if got:
            functions[f"{f:#x}"] = [f"{at:#x}" for at in sorted(got)]
        for at, (slot, size, tail) in got.items():
            sites[at] = dict({"slot": slot, "tail": tail}, **sc.uses(at, size, tail))
    for g, walked in sorted(sc._walks.items()):             # each function that makes one, read once
        for at in walked[0] if walked is not None else ():
            passed, stale = sc.passes(g).get(at, ({}, None))
            if at in sites and passed:
                have = sites[at].setdefault("passes", {})
                have.update({r: max(w, have.get(r, 0)) for r, w in sorted(passed.items())})
            if at in sites and stale is not None:
                sites[at]["stale"] = min(stale, sites[at].get("stale", stale))
    return {"depth": DEPTH, "functions": functions, "sites": {f"{at:#x}": sites[at] for at in sorted(sites)}}
