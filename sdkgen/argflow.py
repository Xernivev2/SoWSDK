# SPDX-License-Identifier: MIT
"""Argument flow: where every Lua argument of every binding goes (roadmap item 1.3).

A handler pops its Lua arguments from the top of the stack (luahelpers' fetches and casts), then
hands them to the engine: the implementation call, a call through a table, a store into memory,
or the Lua result it pushes. This module follows each argument from the helper that pops it to
every place it goes, so that item 1.5 can write proven parameter lists.

THE WALK. Every path of the handler, with:

- the Lua stack: the handler's arguments 1..n in order, plus slots calls push ("t"). A fetch pops
  the top; lua_remove(L, i) takes position i (also inlined: a `rep movs` onto base + 16 (i - 1),
  then the top lowered by one slot); a call given the Lua state moves it by its effect
  (luastack). A body that takes arguments itself (a shared body, or a callee with a negative
  effect) is walked with the same stack, three calls deep at most.
- values: an argument in a register, a frame slot or a frame buffer, with the C type its helper
  returns, the conversions on the way (cvttss2si, cvtss2sd ...), the width of the last move and
  the calls it went through. It is kept through pointer arithmetic, through arithmetic with
  itself or a constant (`mulss xmm7, xmm7`; the operation is recorded), through a setcc after a
  test of it, and through what a call computes from it alone.
- places: a global's object and every field along its path ([[*g + a] + b], pointer arithmetic
  included), self's fields and the objects in them, an argument's object and its fields.
- top and base as linear values (top - base is 16 times the modelled stack's length), so a
  compare of slot pointers, or the count an inlined lua_remove computes, is a number; a jump on
  such exact flags takes only the branch it takes. `rsp` is followed from entry, so `[rsp + d]`,
  `[rbp + d]` and copies of rsp name the same slots.
- control flow (flowgraph): a path that falls into a place a jump reaches meets the paths that
  jump there; a jmp into a part of the same function is a jump; a call that raises a Lua error or
  crashes on purpose (a store to the null page: the engine's fatal-error report) ends the path.

PATHS MEET. Paths that reach one place with the same stack and the same arguments held are walked
once. Where they hold different constants in one register, and the branches that separate them
test one argument (and no other), the register holds what that test chose: the argument (an
inlined lua_toboolean leaves 0 or 1; a search sets a flag where it finds the argument). A later
zero test of that register knows each constant again on its own side.

SEARCHES. An argument compared for equality with an element of a table at a known place (an
inlined binary or linear search): on the path where it is found, the element's address (a lea of
the table's base) carries the argument ("lookup").

WHERE AN ARGUMENT GOES (a "flow"):

- a call's parameters: positions 1-4 in rcx/rdx/r8/r9 or xmm0-3, 5 and up at [rsp + 0x20 + 8 k];
  a frame area passed by address carries the arguments stored in it (by reference, with their
  offset). A parameter is "set" when written since the previous call, and "read" when the callee
  reads its register (or stack slot) before writing it. A direct call takes what its callee
  reads; a call through a table also takes what was set for it (an override may ignore a
  parameter the signature has). A call through a table names whose table: self's (a slot; read
  through every implementation in the class's and its subclasses' tables), a global's object or
  one along its path (read through its constructor's table when globalobj resolves the global),
  an object in a field of self, an argument's object or one in a field of it. `in_loop` marks a
  call that runs again: its owner is the one the first pass reads.
- a field: [self + off], [[self + a] + b], a global's path, [argument + off], [[argument + a] + b].
- the result: a store into a new Lua slot (an inlined push).

STATUSES, one per argument: self (the self cast), flows (it reaches a call, a field or the
result), condition (tested or compared; `selects` lists the calls only one side of the jump that
follows reaches), computed (combined with another value), stored (written to memory the walk
cannot name), read inline (the handler reads its slot's tag or value itself), receiver (argument
1 of a method with no self cast: the class table, left or removed), discarded (popped, never
read), taken (removed by lua_remove or a lowered top, never read), lost (the walk could not say;
with the reason).

PREMISE (named in luastack too): the VM's table access, a call given a stack-frame result buffer
in rcx and the Lua state in rdx, leaves the top where it found it; a binding that relies on it
here (an inlined lua_gettable) lists the call in `premise`. A call through an import slot never
touches the Lua state (the engine's Lua is linked into the exe).
"""

from __future__ import annotations

import collections
import struct
from fractions import Fraction
from typing import Dict, List, Optional, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from . import luahelpers as lh
from .bindings import L_STATE
from .flowgraph import FlowGraph
from .globalobj import GlobalObjects
from .luastack import DEPTH
from .vtables import _norm, mnemonic

SELF, VT, TMP = ("self",), ("vt",), "t"
INT = ["rcx", "rdx", "r8", "r9"]
FLT = ["xmm0", "xmm1", "xmm2", "xmm3"]
CONV = {"cvttss2si": "f2i", "cvtss2si": "f2i", "cvtss2sd": "f2d", "cvtsd2ss": "d2f", "cvtsi2ss": "i2f",
        "cvtdq2ps": "i2f", "cvttsd2si": "d2i"}
MOVES = ("mov", "movaps", "movups", "movss", "movsd", "movzx", "movsx", "movsxd", "movd", "movq", "movdqa")
COMPARE = ("cmp", "test", "comiss", "ucomiss", "comisd", "ucomisd", "bt")
TOP = 0x48
POPPERS = ("fetch", "cast", "unlisted", "unclassified")
MAX_INSNS = 8000
MAX_DEPTH = 3
MAX_ARRIVALS = 8         # paths kept per place and stack, to find what a branch chose
MAX_PATH = 6             # loads a global's path follows
BUF_SPAN = 0x40          # bytes of a frame buffer a converting callee fills
AREA_SPAN = 0x400        # at most this far does a frame area passed by address reach


def _sets_flags_any(m):
    return m in ("and", "or", "xor", "inc", "dec", "shl", "shr", "sar", "rol", "ror", "bt", "imul", "mul",
                 "sbb", "adc", "comiss", "ucomiss", "comisd", "ucomisd", "bsf", "bsr")


def is_arg(v):
    return isinstance(v, tuple) and len(v) > 0 and v[0] == "arg"


def signed32(v):
    return v - (1 << 32) if v >= 0x80000000 else v


class Res:
    """What one binding's walk finds."""

    def __init__(self):
        self.pops, self.fetch, self.flows, self.uses = {}, {}, [], {}
        self.taken, self.lost, self.self_arg = {}, set(), None
        self.premise = set()
        self.unknown = set()             # why a return's stack is not known


PARAM_REGS = frozenset(INT + FLT)
ZEROING = ("xor", "sub", "pxor", "xorps", "xorpd")
# arithmetic that keeps an argument when its other operand is itself or a constant
KEEP_OPS = ("add", "sub", "imul", "and", "or", "xor", "shl", "shr", "sar", "rol", "ror",
            "addss", "subss", "mulss", "divss", "minss", "maxss", "sqrtss",
            "addsd", "subsd", "mulsd", "divsd", "minsd", "maxsd", "sqrtsd",
            "andps", "andnps", "orps", "xorps", "andpd", "andnpd", "orpd", "xorpd")
KEEP_ONE = ("neg", "not", "inc", "dec")
REGISTERS = tuple(INT + FLT) + ("rax", "rbx", "rsi", "rdi", "rbp", "r10", "r11", "r12", "r13", "r14", "r15",
                                "xmm4", "xmm5", "xmm6", "xmm7", "xmm8", "xmm9", "xmm10", "xmm11")


class ArgFlow:
    """Reads, for every binding, where each Lua argument goes (roadmap 1.3)."""

    def __init__(self, reader, ranked: List[Tuple[int, int]], classes: List[Dict]):
        self.r = reader
        # every helper a binding calls on the Lua state, classified as lua_helpers.json classifies
        # the frequent ones (the same warm-up, the same order), at any number of users
        self.hr = lh.HelperReader(reader)
        lh.warm_up(self.hr, [t for t, _n in ranked])
        self.H: Dict[int, Dict] = {t: lh.helper_entry(self.hr, t) for t, _n in ranked}
        self.se = self.hr.stack
        self.base = reader.pe.image_base
        self._uses_l = {}
        self._xmm0 = {}
        self._reads = {}
        self.classes = {c["name"]: c for c in classes}
        self.go = GlobalObjects(reader)                 # the objects global pointers hold
        self.fg = FlowGraph(reader)                     # where control goes

    # -- what a callee takes ------------------------------------------------------------------------
    def param_reads(self, fn, depth=2):
        """What fn reads before writing it: the parameter registers (rcx, rdx, r8, r9, xmm0-3) by
        name, the stack parameters by position (5, 6, ...); a call or tail jump passes on its
        callee's. None when fn cannot be read."""
        key = (fn, depth)
        if key in self._reads:
            return self._reads[key]
        self._reads[key] = None                        # recursion guard: unknown
        base = self.base
        reads = set()
        work = [(fn, frozenset(), 0)]
        seen, n = set(), 0
        while work and n < 3000:
            pos, written, rsp = work.pop()
            if (pos, written, rsp) in seen:
                continue
            seen.add((pos, written, rsp))
            blk = self.r._block(pos)
            if not blk:
                self._reads[key] = None
                return None
            for insn in blk:
                n += 1
                m, ops = mnemonic(insn), insn.operands
                a = insn.address - base
                # stack parameters: [rsp + d] at entry + 0x28 and up (rsp moves tracked)
                for op in ops:
                    if op.type == X86_OP_MEM and op.mem.base and _norm(insn.reg_name(op.mem.base)) == "rsp" \
                            and not op.mem.index:                # a lea of it passes it on by address
                        e = op.mem.disp + rsp
                        if e >= 0x28 and (e - 0x28) % 8 == 0 and not (op is ops[0] and m in MOVES):
                            reads.add(5 + (e - 0x28) // 8)
                if m in ("call", "jmp"):
                    t = ops[0].imm - base if ops and ops[0].type == X86_OP_IMM else None
                    if m == "jmp" and t is not None and self.fg.local(t, self.fg.primary(fn)):
                        work.append((t, written, rsp))
                        break
                    if t is not None and depth > 0:
                        sub = self.param_reads(t, depth - 1)
                        if sub is None:
                            self._reads[key] = None
                            return None
                        reads |= {r for r in sub if isinstance(r, str) and r not in written}
                        if m == "jmp" and rsp == 0:          # a tail jump: the same frame, the same stack parameters
                            reads |= {i for i in sub if isinstance(i, int)}
                    elif t is None:
                        # an indirect call reads what the target takes: unknown, so every unwritten register
                        reads |= {r for r in PARAM_REGS if r not in written}
                    if m == "jmp":
                        break
                    written = written | {"rax", "xmm0"}
                    continue
                if m == "ret" or m in ("int3", "ud2"):
                    break
                if m.startswith("j"):
                    if ops and ops[0].type == X86_OP_IMM:
                        work.append((ops[0].imm - base, written, rsp))
                    work.append((a + insn.size, written, rsp))
                    break
                if m in ("push", "pop"):
                    if m == "push" and ops and ops[0].type == X86_OP_REG:
                        r_ = _norm(insn.reg_name(ops[0].reg))
                        if r_ in PARAM_REGS and r_ not in written:
                            reads.add(r_)
                    rsp += -8 if m == "push" else 8
                    continue
                if m in ("sub", "add") and len(ops) == 2 and ops[0].type == X86_OP_REG \
                        and _norm(insn.reg_name(ops[0].reg)) == "rsp" and ops[1].type == X86_OP_IMM:
                    rsp += -ops[1].imm if m == "sub" else ops[1].imm
                    continue
                try:
                    rd, wr = insn.regs_access()
                except Exception:
                    rd, wr = (), ()
                rd = {_norm(insn.reg_name(x)) for x in rd}
                wr = {_norm(insn.reg_name(x)) for x in wr}
                if m in ZEROING and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG \
                        and ops[0].reg == ops[1].reg:
                    rd = set()
                reads |= {x for x in rd if x in PARAM_REGS and x not in written}
                written = written | {x for x in wr if x in PARAM_REGS}
        if work:
            self._reads[key] = None
            return None
        self._reads[key] = frozenset(reads)
        return self._reads[key]

    def slot_impls(self, cls, slot):
        """The functions in slot `slot` of cls's table and of every subclass's table."""
        out, todo = set(), [cls]
        while todo:
            c = self.classes.get(todo.pop())
            if not c:
                continue
            vt = c.get("vtable") or {}
            if vt.get("status") == "resolved" and slot < len(vt.get("slots", [])):
                out.add(int(vt["slots"][slot], 16))
            todo.extend(c.get("children", []))
        return out

    def table_impl(self, owner, slot) -> Optional[int]:
        """The function in slot `slot` of the table of a global's object, when the global resolves."""
        if owner[0] != "global" or owner[2] != ():
            return None
        got = self.go.resolve(owner[1])
        slots = got.get("slots") or []
        return slots[slot] if got["status"] == "resolved" and 0 <= slot < len(slots) else None

    # -- what a callee is -------------------------------------------------------------------------
    def kind(self, t):
        h = self.H.get(t)
        return h.get("kind") if h else "unlisted"

    def effect(self, t, lreg="rcx"):
        h = self.H.get(t)
        s = h.get("slots") if (h and lreg == "rcx") else None
        if s is None:
            e = self.se.effect(t, lreg, DEPTH, self.se.is_api(t))
            s = sorted(e) if e is not None else None
        return s

    def uses_l(self, t, lreg, depth=4):
        """The callee does something with the Lua state: writes the top, or gives it to a call that
        does (followed `depth` calls down; an indirect call given it, or a walk cut short, counts)."""
        key = (t, lreg, depth)
        if key in self._uses_l:
            return self._uses_l[key]
        self._uses_l[key] = True                       # recursion guard: assume it does
        w = self.hr.walk(t, 0, lreg)
        got = bool(w.tops) or w.truncated
        for site, c, _tl, a in w.calls:
            if got:
                break
            on = [x for x in INT if a.get(x) == L_STATE]
            if on and c is None and self.import_call(site):
                continue                               # outside the exe: it cannot move the Lua stack
            if on:
                got = c is None or depth <= 0 or any(self.uses_l(c, x, depth - 1) for x in on)
        self._uses_l[key] = got
        return got

    def import_call(self, site):
        """A call through an import slot: its slot holds a hint/name entry, as the loader leaves it."""
        insn = next(self.r.md.disasm(self.r.pe.read(site, 16), self.base + site), None)
        if insn is None or not insn.operands or insn.operands[0].type != X86_OP_MEM \
                or insn.operands[0].mem.base != X86_REG_RIP:
            return False
        v = self.r.pe.u64(site + insn.size + insn.operands[0].mem.disp)
        name = self.r.pe.cstr(v + 2, 64) if v and v < 0x80000000 else None
        return bool(name) and name.replace("_", "a").replace("?", "a").replace("@", "a").replace("$", "a").isalnum()

    def selects(self, at: int) -> Optional[Dict]:
        """An argument tested at `at` chooses between the calls one side of the jump that follows
        reaches and the other does not (EnableCombatWidget(b): one function if b, another if not)."""
        jcc = next((i for i in self.r._block(at) if mnemonic(i).startswith("j")), None)
        if jcc is None or mnemonic(jcc) == "jmp" or not jcc.operands or jcc.operands[0].type != X86_OP_IMM:
            return None
        a = jcc.address - self.base
        taken = self.fg.calls_from(jcc.operands[0].imm - self.base, self.ends)
        other = self.fg.calls_from(a + jcc.size, self.ends)
        return {"jump": f"{a:#x} {mnemonic(jcc)}", "taken": sorted(taken - other), "not_taken": sorted(other - taken)}

    @staticmethod
    def place(v) -> str:
        """Where a value comes from, for a `through` list: a global's path, or a field of self."""
        if v and v[0] == "gp":
            out = f"*{v[1]:#x}"                         # [[*g + a] + b] ...
            for x in v[2]:
                out = f"[{out} + {x:#x}]" if isinstance(x, int) else f"[{out} + {x}]"
            return out
        if v and v[0] == "f":
            return f"self + {v[1]:#x}"
        return "a table"

    @staticmethod
    def describe(target) -> str:
        """A call target in a value's `through` list."""
        if target[0] == "call":
            return target[1]
        if target[0] == "slot":
            return f"self slot {target[1]:#x}"
        if target[0] == "table":
            o = target[1]
            who = {"global": "a global's object", "self": "an object of self", "arg": "an argument's object"}[o[0]]
            return f"{who} slot {target[2]:#x}" + (f" ({target[3]:#x})" if target[3] is not None else "")
        return target[1]

    @staticmethod
    def add(pend, d):
        """A displacement along a path: a number, or an element index ("8i") a loop moves."""
        return pend + d if isinstance(pend, int) else (f"{pend}+{d:#x}" if d else pend)

    def descend(self, b, t, st, stk, depth):
        """The stack a callee given the Lua state leaves when luastack cannot say: walked here with
        the caller's Lua state and self (so a call through self's table reads its implementations),
        for the stack alone (what it finds stays out). None unless every return leaves one stack and
        no argument is taken."""
        if depth >= MAX_DEPTH:
            return None
        scratch = Res()
        st0 = {r: v for r, v in st.items() if r in INT and v in (L_STATE, SELF)}
        st0["_stk"] = stk
        got = self.walk(b, t, st0, None, depth + 1, scratch)
        out = got.pop() if len(got) == 1 and not scratch.lost else None
        if out is None or any(isinstance(x, int) and x not in out for x in stk):
            return None
        return out

    def table_effect(self, b, insn, st, lr, depth) -> Optional[int]:
        """The top move, in slots, of a call through self's table given the Lua state: the one every
        implementation in the class's and its subclasses' tables makes (luastack's, or this walk's
        when luastack cannot say), or None."""
        ops = insn.operands
        if not (b.self_class and ops and ops[0].type == X86_OP_MEM and ops[0].mem.base
                and not ops[0].mem.index and st.get(_norm(insn.reg_name(ops[0].mem.base))) == VT):
            return None
        impls = self.slot_impls(b.self_class, ops[0].mem.disp // 8)
        moves = set()
        for f in impls:
            e = self.effect(f, lr)
            if e is None:
                out = self.descend(b, f, st, (), depth)
                e = None if out is None else [len(out)]
            moves.add(tuple(e) if e is not None else None)
        if not impls or None in moves or len(moves) != 1:
            return None
        one = moves.pop()
        return one[0] if len(one) == 1 else None

    @staticmethod
    def moved(stk, k):
        """The stack after a top move of k slots (None: unknown, or arguments it would take)."""
        if stk is None or k is None:
            return None
        if k >= 0:
            return stk + (TMP,) * k
        if -k > len(stk) or any(isinstance(x, int) for x in stk[len(stk) + k:]):
            return None
        return stk[:len(stk) + k]

    def ends(self, t) -> bool:
        """A call of t does not return (luastack: a Lua error, a trap, a deliberate crash)."""
        return self.se.raises(t)

    def keeps_xmm0(self, t):
        """Every return of t leaves xmm0 as it came in."""
        if t not in self._xmm0:
            w = self.hr.walk(t, 1)
            self._xmm0[t] = bool(w.rets) and not w.truncated and all(sx == 0 for _r, _sr, _x, sx in w.rets)
        return self._xmm0[t]

    def value_of(self, t):
        h = self.H.get(t, {})
        if h.get("kind") == "cast":
            return h.get("c_type"), "rax"
        if h.get("c_type"):
            return h["c_type"], ("xmm0" if h.get("register") == "xmm0" else "rax")
        cls = self.r.cast_class(t)
        if cls:
            return f"{cls}*", "rax"
        k, _reg = self.hr.returns(t)
        c, rg = lh.c_type(k, None)
        return c, ("xmm0" if rg == "xmm0" else "rax")

    def self_site(self, b):
        if not b.self_class:                    # the reader's rule: an unrelated cast is an argument
            return None
        fetches = []
        self.r._handler_walk(b, None, fetches)
        sites = [a for a, t in fetches if t == b.cast]
        return max(sites) if sites else None

    # -- values ----------------------------------------------------------------------------------
    def frame_key(self, insn, op, st):
        """("stk", offset from rsp at entry) for a frame address, or None."""
        if op.type != X86_OP_MEM or not op.mem.base or op.mem.index:
            return None
        b = _norm(insn.reg_name(op.mem.base))
        if b == "rsp":
            return ("stk", st.get("_rsp", 0) + op.mem.disp)
        v = st.get(b)
        if v and v[0] == "fp":
            return ("stk", v[1] + op.mem.disp)
        return None

    @staticmethod
    def object_of(v):
        """Whose table a load of [v + 0] reads: an object in a field of self, an argument's object,
        or an object in a field of an argument's object (a global's path names its own)."""
        if v and v[0] == "f":
            return ("self", v[1])
        if is_arg(v):
            return ("arg", v[1])
        if v and v[0] == "af":
            return ("arg", v[1], v[2])
        return None

    @staticmethod
    def slot_arg(v, st):
        """The argument whose Lua slot a top-relative pointer points at, or None."""
        stk = st.get("_stk")
        if not (v and v[0] == "topv" and stk is not None):
            return None
        off = v[1]
        if off < 0 and off % 0x10 == 0 and -off // 0x10 <= len(stk) and isinstance(stk[len(stk) + off // 0x10], int):
            return stk[len(stk) + off // 0x10]
        return None

    def operand_value(self, insn, op, st):
        """What an operand holds, for a compare: an argument, an argument's slot ("tagof"), or an
        element of a table at a known place ("ld")."""
        if op.type == X86_OP_REG:
            return st.get(_norm(insn.reg_name(op.reg)))
        if op.type != X86_OP_MEM or not op.mem.base or op.mem.base == X86_REG_RIP:
            return None
        kk = self.frame_key(insn, op, st)
        if kk is not None:
            return st.get(kk) or self.buffer_value(kk, st)
        bv = st.get(_norm(insn.reg_name(op.mem.base)))
        k = self.slot_arg(bv, st) if not op.mem.index else None
        if k is not None and op.mem.disp in (0, 8):
            return ("tagof", k)
        if bv and bv[0] == "ld":
            return bv
        if op.mem.index and bv is not None and not is_arg(bv) and bv[0] in ("gp", "f", "vtof"):
            return ("ld", bv)
        return None

    def flag_source(self, insn, m, ops, st):
        """What the flags now depend on: one argument (`_cond`: its value, its slot, or what it
        computes), and a search key (`_key`): an argument compared with an element of a table."""
        for f in ("_cond", "_key", "_found", "_phi"):
            st.pop(f, None)
        if m == "test" and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG \
                and ops[0].reg == ops[1].reg:
            v = st.get(_norm(insn.reg_name(ops[0].reg)))
            if is_arg(v) and len(v) > 6:
                st["_phi"] = (_norm(insn.reg_name(ops[0].reg)), v[6])
        if len(ops) == 2 and m in ZEROING and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG \
                and ops[0].reg == ops[1].reg:
            return                                      # xor eax, eax: the flags are fixed
        found, tables = [], []
        for op in ops:
            v = self.operand_value(insn, op, st)
            if is_arg(v):
                found.append((v[1], v))
            elif v and v[0] == "tagof":
                found.append((v[1], None))
            elif v and v[0] == "ld":
                tables.append(v[1])
        ks = {k for k, _v in found}
        if len(ks) != 1:
            return
        k = ks.pop()
        st["_cond"] = (k, next((v for _k, v in found if v is not None), None))
        if m == "cmp" and len(found) == 1 and found[0][1] is not None and len(tables) == 1:
            st["_key"] = (found[0][1], tables[0])

    def found_entry(self, insn, src, st):
        """On the path where a search found its key: the entry's address (a lea of the table's
        element) carries the argument it was searched by."""
        argv, table = st["_found"]
        for r in (src.mem.base, src.mem.index):
            if r and st.get(_norm(insn.reg_name(r))) == table:
                st.pop("_found")
                return ("arg", argv[1], argv[2], argv[3] + ("lookup",), 8, argv[5] + (f"search of {self.place(table)}",))
        return None

    def constant(self, insn, op, m) -> str:
        """The image constant a rip-relative operand reads, as a build-neutral string."""
        at = insn.address - self.base + insn.size + op.mem.disp
        if m.endswith("ss"):
            return f"{struct.unpack('<f', self.r.pe.read(at, 4))[0]:.9g}"
        if m.endswith("sd"):
            return f"{struct.unpack('<d', self.r.pe.read(at, 8))[0]:.17g}"
        n = min(op.size, 8) or 8
        return f"{int.from_bytes(self.r.pe.read(at, n), 'little'):#x}"

    def keep_through(self, insn, m, ops, st, res, a) -> bool:
        """Arithmetic on an argument with itself or a constant keeps it (the operation is recorded);
        arithmetic on an argument's slot keeps that ("tagof")."""
        if len(ops) == 1 and ops[0].type == X86_OP_REG and m in KEEP_ONE:
            d = _norm(insn.reg_name(ops[0].reg))
            v = st.get(d)
            if v and v[0] == "tagof":
                return True
            if is_arg(v):
                self.note_use(res, v, a, m, insn, "computed")
                self.put(st, d, ("arg", v[1], v[2], v[3] + (m,), ops[0].size, v[5]))
                return True
            return False
        if len(ops) != 2 or ops[0].type != X86_OP_REG or m not in KEEP_OPS:
            return False
        d = _norm(insn.reg_name(ops[0].reg))
        v, src = st.get(d), ops[1]
        if v and v[0] == "tagof":
            return True
        if not is_arg(v):
            return False
        if src.type == X86_OP_REG and src.reg == ops[0].reg and m not in ZEROING:
            what = f"{m} itself"
        elif src.type == X86_OP_IMM:
            what = f"{m} {src.imm:#x}"
        elif src.type == X86_OP_MEM and src.mem.base == X86_REG_RIP and not src.mem.index:
            what = f"{m} {self.constant(insn, src, m)}"
        else:
            return False
        self.note_use(res, v, a, m, insn, "computed")
        self.put(st, d, ("arg", v[1], v[2], v[3] + (what,), ops[0].size, v[5]))
        return True

    def buffer_value(self, key, st):
        """A load from inside a frame buffer an argument was converted into."""
        for k2, v in st.items():
            if isinstance(k2, tuple) and k2[0] == "buf" and k2[1] <= key[1] < k2[1] + BUF_SPAN and is_arg(v):
                return v
        return None

    def params(self, st):
        out = {}
        gen = st.get("_gen", 0)
        for i in range(0, 4):
            for reg in (INT[i], FLT[i]):
                v = st.get(reg)
                if is_arg(v):
                    out[reg] = {"via": reg, "reg": reg, "param": i + 1, "arg": v[1], "c_type": v[2],
                                "conv": list(v[3]), "width": v[4], "through": list(v[5]),
                                "set": st.get(("gen", reg)) == gen}
                elif v and v[0] == "addr" and is_arg(st.get(("buf", v[1]))):
                    b = st[("buf", v[1])]
                    out[reg] = {"via": reg, "reg": reg, "param": i + 1, "arg": b[1], "c_type": None, "conv": [],
                                "width": 8, "through": list(b[5]), "by_reference": True,
                                "set": st.get(("gen", reg)) == gen}
                elif v and v[0] == "addr":
                    # a frame area passed by address: the arguments stored in it go with it
                    # it runs to the next frame address the code has taken, at most AREA_SPAN bytes
                    end = min([o for (tag, o) in (k3 for k3 in st if isinstance(k3, tuple) and len(k3) == 2
                                                  and k3[0] == "lea") if o > v[1]] + [v[1] + AREA_SPAN])
                    for key, w in sorted((k2, w2) for k2, w2 in st.items()
                                         if isinstance(k2, tuple) and k2[0] == "stk" and is_arg(w2)
                                         and v[1] <= k2[1] < end):
                        out[f"{i + 1}@{key[1] - v[1]:#x}"] = {
                            "via": f"{reg} -> +{key[1] - v[1]:#x}", "arg": w[1], "c_type": w[2], "conv": list(w[3]),
                            "width": w[4], "through": list(w[5]), "by_reference": True,
                            "set": st.get(("gen", reg)) == gen, "param": i + 1, "reg": reg}
        rsp = st.get("_rsp", 0)
        for key, v in list(st.items()):
            if isinstance(key, tuple) and key[0] == "stk" and is_arg(v):
                d = key[1] - rsp                         # its address from rsp at the call
                if d >= 0x20 and (d - 0x20) % 8 == 0:
                    n = (d - 0x20) // 8 + 5
                    out[n] = {"via": f"[rsp+{d:#x}]", "reg": None, "param": n, "arg": v[1], "c_type": v[2],
                              "conv": list(v[3]), "width": v[4], "through": list(v[5]),
                              "set": st.get(("gen", key)) == gen}
        return out

    @staticmethod
    def put(st, loc, value):
        st[loc] = value
        st[("gen", loc)] = st.get("_gen", 0)

    def note_use(self, res, v, a, m, insn, how):
        res.uses.setdefault(v[1], (how, f"{a:#x} {m} {insn.op_str}"))

    @staticmethod
    def mk(t, b, c):
        """The simplest form: a top offset, a constant, or a mix of top and base."""
        if t == 1 and b == 0 and c.denominator == 1:
            return ("topv", int(c))
        if t == 0 and b == 0 and c.denominator == 1:
            return ("imm", int(c))
        return ("lin", t, b, c)

    @staticmethod
    def lin(v):
        if v and v[0] == "topv":
            return (Fraction(1), Fraction(0), Fraction(v[1]))
        if v and v[0] == "lin":
            return v[1:]
        if v and v[0] == "imm":
            return (Fraction(0), Fraction(0), Fraction(v[1]))
        return None

    def const(self, x, st):
        """A linear value as a number: top - base is 16 times the modelled stack's length."""
        stk = st.get("_stk")
        if x is None:
            return None
        t, b, c = x
        if t == 0 and b == 0:
            return c
        if t + b == 0 and stk is not None:
            return t * 0x10 * len(stk) + c
        return None

    def flags(self, insn, m, ops, st):
        """Exact flags when the operands are known: (zero, sign, carry)."""
        st.pop("_flags", None)
        if m == "neg" and len(ops) == 1 and ops[0].type == X86_OP_REG:
            v = self.const(self.lin(st.get(_norm(insn.reg_name(ops[0].reg)))), st)
            if v is not None:
                st["_flags"] = (-v == 0, -v < 0, v != 0)
            return
        if m not in ("cmp", "test", "sub", "add") or len(ops) != 2:
            return
        def val(op):
            if op.type == X86_OP_REG:
                return self.lin(st.get(_norm(insn.reg_name(op.reg))))
            if op.type == X86_OP_IMM:
                return (Fraction(0), Fraction(0), Fraction(op.imm))
            if op.type == X86_OP_MEM and op.mem.base and not op.mem.index \
                    and st.get(_norm(insn.reg_name(op.mem.base))) == L_STATE and op.mem.disp in (TOP, TOP + 8):
                return (Fraction(1), Fraction(0), Fraction(0)) if op.mem.disp == TOP else \
                    (Fraction(0), Fraction(1), Fraction(0))
            return None
        x, y = val(ops[0]), val(ops[1])
        if x is None or y is None:
            return
        if m == "test":
            if ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG and ops[0].reg == ops[1].reg:
                v = self.const(x, st)
                if v is not None:
                    st["_flags"] = (v == 0, v < 0, False)
            return
        d = self.const(tuple(p - q for p, q in zip(x, y)) if m in ("cmp", "sub")
                       else tuple(p + q for p, q in zip(x, y)), st)
        if d is not None and m in ("cmp", "sub"):
            st["_flags"] = (d == 0, d < 0, d < 0)        # pointers and small counts: no wrap
        elif d is not None:
            st["_flags"] = (d == 0, d < 0, False)

    def decide(self, m, st):
        """Whether a conditional jump is taken, when its flags are known."""
        f = st.get("_flags")
        if f is None:
            return None
        z, sgn, c = f
        return {"je": z, "jne": not z, "js": sgn, "jns": not sgn, "jb": c, "jae": not c,
                "jbe": c or z, "ja": not c and not z, "jl": sgn, "jge": not sgn,
                "jle": z or sgn, "jg": not z and not sgn}.get(m)

    def arith(self, insn, m, ops, st):
        """Linear arithmetic over the stack top and base (an inlined lua_remove computes its slot so)."""
        if len(ops) == 1 and ops[0].type == X86_OP_REG and m == "neg":
            d = _norm(insn.reg_name(ops[0].reg))
            x = self.lin(st.get(d))
            if x is not None:
                st[d] = self.mk(*(-y for y in x))
                return True
            return False
        if len(ops) != 2 or ops[0].type != X86_OP_REG:
            return False
        d = _norm(insn.reg_name(ops[0].reg))
        x = self.lin(st.get(d))
        src = ops[1]
        if src.type == X86_OP_MEM and src.mem.base and not src.mem.index \
                and st.get(_norm(insn.reg_name(src.mem.base))) == L_STATE and src.mem.disp in (TOP, TOP + 8):
            y = (Fraction(1), Fraction(0), Fraction(0)) if src.mem.disp == TOP else (Fraction(0), Fraction(1), Fraction(0))
            if m == "mov" and src.size == 8:
                st[d] = self.mk(*y)
                return True
        elif src.type == X86_OP_REG:
            y = self.lin(st.get(_norm(insn.reg_name(src.reg))))
        elif src.type == X86_OP_IMM:
            y = (Fraction(0), Fraction(0), Fraction(src.imm))
        else:
            return False
        if y is None:
            return False
        if m in ("movsxd",) or (m == "mov" and src.type == X86_OP_REG):
            st[d] = self.mk(*y)
            return True
        if x is None:
            return False
        if m == "add":
            st[d] = self.mk(*(p + q for p, q in zip(x, y)))
        elif m == "sub":
            st[d] = self.mk(*(p - q for p, q in zip(x, y)))
        elif m == "sar" and src.type == X86_OP_IMM:
            st[d] = self.mk(*(p / (1 << src.imm) for p in x))
        elif m == "shl" and src.type == X86_OP_IMM:
            st[d] = self.mk(*(p * (1 << src.imm) for p in x))
        else:
            return False
        return True

    def step(self, insn, m, ops, st, res):
        a = insn.address - self.base
        if m in ("cmp", "test", "sub", "add", "neg"):
            self.flags(insn, m, ops, st)
        elif _sets_flags_any(m):
            st.pop("_flags", None)
        if m in COMPARE or m in ("sub", "add", "neg") or _sets_flags_any(m):
            self.flag_source(insn, m, ops, st)
        if m in ("rep movsq", "movsq") or (m.startswith("rep") and "movs" in m):
            x = self.lin(st.get("rdi"))                 # the slots move down onto rdi
            stk = st.get("_stk")
            if x is not None and stk is not None and x[0] + x[1] == 1:
                # rdi = base + d: base = top - 16 len(stk)
                d = (x[0] * 0x10 * len(stk) + x[2]) if x[0] == 1 else x[2]
                if d.denominator == 1 and d % 0x10 == 0 and 0 <= d // 0x10 < len(stk):
                    st["_rm"] = int(d // 0x10) + 1       # lua_remove(L, that index), inlined
            for r in ("rdi", "rsi", "rcx"):
                st.pop(r, None)
            return
        if self.arith(insn, m, ops, st):
            return
        if m in ("push", "pop") and len(ops) == 1:
            st["_rsp"] = st.get("_rsp", 0) + (-8 if m == "push" else 8)
            if m == "pop" and ops[0].type == X86_OP_REG:
                st.pop(_norm(insn.reg_name(ops[0].reg)), None)
            return
        if m in ("sub", "add") and len(ops) == 2 and ops[0].type == X86_OP_REG \
                and _norm(insn.reg_name(ops[0].reg)) == "rsp" and ops[1].type == X86_OP_IMM:
            st["_rsp"] = st.get("_rsp", 0) + (-ops[1].imm if m == "sub" else ops[1].imm)
            return
        if len(ops) == 2:
            dst, src = ops
            k = self.frame_key(insn, dst, st)
            if k is not None and m in MOVES:
                v = st.get(_norm(insn.reg_name(src.reg))) if src.type == X86_OP_REG else None
                if is_arg(v):
                    self.put(st, k, ("arg", v[1], v[2], v[3], dst.size, v[5]))
                else:
                    st.pop(k, None)
                return
            if dst.type == X86_OP_REG:
                d = _norm(insn.reg_name(dst.reg))
                if m == "lea" and st.get("_found") and src.type == X86_OP_MEM:
                    got = self.found_entry(insn, src, st)
                    if got is not None:
                        self.put(st, d, got)
                        return
                ks = self.frame_key(insn, src, st)
                if m == "lea" and ks is not None:
                    st[d] = ("fp", ks[1]) if d == "rbp" else ("addr", ks[1])
                    st[("gen", d)] = st.get("_gen", 0)
                    if d != "rbp":
                        st[("lea", ks[1])] = True           # a frame area starts here
                    return
                if ks is not None and m in MOVES:
                    v = st.get(ks) or self.buffer_value(ks, st)
                    if is_arg(v):
                        self.put(st, d, ("arg", v[1], v[2], v[3], dst.size, v[5]))
                    else:
                        st.pop(d, None)
                    return
                if m in MOVES and src.type == X86_OP_REG and _norm(insn.reg_name(src.reg)) == "rsp":
                    st[d] = ("fp", st.get("_rsp", 0))
                    return
                if m in MOVES and src.type == X86_OP_REG:
                    v = st.get(_norm(insn.reg_name(src.reg)))
                    if is_arg(v):
                        self.put(st, d, ("arg", v[1], v[2], v[3], dst.size, v[5]))
                    elif v is not None:
                        st[d] = v
                    else:
                        st.pop(d, None)
                    return
                if m.startswith("cmov") and src.type == X86_OP_REG:
                    v, w = st.get(d), st.get(_norm(insn.reg_name(src.reg)))
                    if v and v[0] in ("topv", "arg") and w == ("imm", 0):
                        return                          # null only off the path that goes on
                if m in CONV and src.type == X86_OP_REG:
                    v = st.get(_norm(insn.reg_name(src.reg)))
                    if is_arg(v):
                        self.put(st, d, ("arg", v[1], v[2], v[3] + (CONV[m],), dst.size, v[5]))
                    else:
                        st.pop(d, None)
                    return
                if m == "mov" and src.type == X86_OP_MEM and src.mem.base == X86_REG_RIP and dst.size == 8:
                    st[d] = ("gp", a + insn.size + src.mem.disp, (), 0)   # what the global holds
                    return
                if m == "mov" and src.type == X86_OP_MEM and src.mem.base and src.mem.index == 0:
                    bv = st.get(_norm(insn.reg_name(src.mem.base)))
                    stk = st.get("_stk")
                    if bv and bv[0] == "topv" and stk is not None and src.mem.disp == 8 and dst.size == 8:
                        off = bv[1]
                        if off < 0 and off % 0x10 == 0 and -off // 0x10 <= len(stk) \
                                and isinstance(stk[len(stk) + off // 0x10], int):
                            x = stk[len(stk) + off // 0x10]
                            res.fetch.setdefault(x, (f"{a:#x}", "read inline", None))
                            self.put(st, d, ("arg", x, None, ("slot value",), 8, ()))
                            return
                    k = self.slot_arg(bv, st)
                    if k is not None and src.mem.disp == 0:
                        res.uses.setdefault(k, ("read inline", f"{a:#x} {m} {insn.op_str}"))
                        st[d] = ("tagof", k)                 # its tag: a test of it tests the argument
                        return
                    if bv and bv[0] == "gp" and dst.size == 8:
                        if len(bv[2]) < MAX_PATH:              # one more field along the global's path
                            st[d] = ("gp", bv[1], bv[2] + (self.add(bv[3], src.mem.disp),), 0)
                        else:
                            st.pop(d, None)
                        return
                    if bv == SELF and dst.size == 8:
                        st[d] = VT if src.mem.disp == 0 else ("f", src.mem.disp)
                        return
                    if bv == L_STATE and src.mem.disp == TOP and dst.size == 8:
                        st[d] = ("topv", 0)
                        return
                    if is_arg(bv) and src.mem.disp != 0 and dst.size == 8:
                        self.note_use(res, bv, a, m, insn, "computed")
                        st[d] = ("af", bv[1], src.mem.disp)  # a field of the argument's object
                        return
                    owner = self.object_of(bv) if src.mem.disp == 0 and dst.size == 8 else None
                    if owner is not None:
                        if is_arg(bv):
                            self.note_use(res, bv, a, m, insn, "computed")
                        st[d] = ("vtof", owner)              # the table of that object
                        return
                    if bv and bv[0] == "ld":
                        st[d] = bv                           # a field of a table's element
                        return
                if m in ("mov", "movzx", "movsx", "movsxd") and src.type == X86_OP_MEM and src.mem.base \
                        and src.mem.index and src.mem.base != X86_REG_RIP:
                    bv = st.get(_norm(insn.reg_name(src.mem.base)))
                    iv = st.get(_norm(insn.reg_name(src.mem.index)))
                    if is_arg(iv) and not is_arg(bv):
                        self.note_use(res, iv, a, m, insn, "computed")
                        self.put(st, d, ("arg", iv[1], None, iv[3] + ("indexes a table",), dst.size, iv[5]))
                        return
                    if bv is not None and not is_arg(bv) and bv[0] in ("gp", "f", "vtof", "ld"):
                        st[d] = bv if bv[0] == "ld" else ("ld", bv)   # an element of a table at a known place
                        return
                if m == "mov" and src.type == X86_OP_IMM:
                    st[d] = ("imm", src.imm)
                    return
                if m == "xor" and src.type == X86_OP_REG and src.reg == dst.reg:
                    st[d] = ("imm", 0)
                    return
                if m == "or" and src.type == X86_OP_IMM and src.imm in (-1, 0xFFFFFFFF):
                    st[d] = ("imm", -1)
                    return
                if m in ("add", "sub") and src.type == X86_OP_IMM:
                    v = st.get(d)
                    if v and v[0] == "gp" and dst.size == 8:   # a pointer along a global's path moves
                        st[d] = ("gp", v[1], v[2], self.add(v[3], src.imm if m == "add" else -src.imm))
                        return
                    if v and v[0] in ("topv", "imm"):
                        st[d] = (v[0], v[1] + (src.imm if m == "add" else -src.imm))
                        return
                    if is_arg(v) and dst.size == 8:
                        self.put(st, d, ("arg", v[1], v[2], v[3] + (f"{m} {src.imm:#x}",), 8, v[5]))
                        return
                if m == "lea" and src.type == X86_OP_MEM and src.mem.base and src.mem.index == 0:
                    bn = _norm(insn.reg_name(src.mem.base))
                    v = st.get(bn)
                    if v and v[0] in ("imm", "topv"):
                        st[d] = (v[0], v[1] + src.mem.disp)
                        return
                    if v and v[0] == "fp":
                        st[d] = ("fp", v[1] + src.mem.disp) if d == "rbp" else ("addr", v[1] + src.mem.disp)
                        return
                    if v and v[0] == "tagof":
                        st[d] = v
                        return
                    if v and v[0] == "gp":
                        st[d] = ("gp", v[1], v[2], self.add(v[3], src.mem.disp))
                        return
        if m.startswith("set") and len(ops) == 1 and ops[0].type == X86_OP_REG:
            c, d = st.get("_cond"), _norm(insn.reg_name(ops[0].reg))
            if c is not None:                           # setne dl after a test of an argument
                k, v = c
                self.put(st, d, ("arg", k, "bool", (v[3] if v else ()) + (m,), 1, v[5] if v else ()))
            else:
                st.pop(d, None)
            return
        if self.keep_through(insn, m, ops, st, res, a):
            return
        # anything else that reads an argument uses it here
        try:
            rd, written = insn.regs_access()
        except Exception:
            rd, written = (), ()
        how = "condition" if m in COMPARE else "stored" if (ops and ops[0].type == X86_OP_MEM) else "computed"
        for x in rd:
            v = st.get(_norm(insn.reg_name(x)))
            if is_arg(v):
                self.note_use(res, v, a, m, insn, how)
        for x in ops:
            # the handler reading an argument's slot itself (its tag at +0, its value at +8)
            if x.type == X86_OP_MEM and x.mem.base and not x.mem.index and x.mem.disp in (0, 8):
                bv = st.get(_norm(insn.reg_name(x.mem.base)))
                stk = st.get("_stk")
                if bv and bv[0] == "topv" and bv[1] < 0 and bv[1] % 0x10 == 0 and stk is not None \
                        and -bv[1] // 0x10 <= len(stk) and isinstance(stk[len(stk) + bv[1] // 0x10], int):
                    res.uses.setdefault(stk[len(stk) + bv[1] // 0x10], ("read inline", f"{a:#x} {m} {insn.op_str}"))
        for x in ops:
            if x.type == X86_OP_MEM:
                kk = self.frame_key(insn, x, st)
                v = (st.get(kk) or self.buffer_value(kk, st)) if kk is not None else None
                if is_arg(v) and not (x is ops[0] and m in MOVES):
                    self.note_use(res, v, a, m, insn, how)
        for w in written:
            st.pop(_norm(insn.reg_name(w)), None)

    # -- the walk ------------------------------------------------------------------------------------
    def walk(self, b, fn, st0, me, depth, res):
        """Walk fn; returns the Lua stacks at its returns."""
        base = self.base
        work = [(fn, dict(st0))]
        seen: Dict[Tuple, List[Dict]] = {}
        finals, n = set(), 0
        joins = self.fg.targets(fn)
        primary = self.fg.primary(fn)
        while work and n < MAX_INSNS:
            start, st = work.pop()
            key = (start, st.get("_stk"),
                   tuple(sorted((str(k2), v[1]) for k2, v in st.items() if is_arg(v))))
            if key in seen:
                if not any(self.join(old, st, start, work) for old in seen[key]) and len(seen[key]) < MAX_ARRIVALS:
                    seen[key].append(dict(st))
                continue
            seen[key] = [dict(st)]
            blk = self.r._block(start)
            for insn in blk:
                a = insn.address - base
                if a != start and a in joins:
                    work.append((a, st))                # falling into a place jumps also reach
                    break
                n += 1
                m, ops = mnemonic(insn), insn.operands
                if m == "ret":
                    finals.add(st.get("_stk"))
                    if st.get("_stk") is None:
                        res.unknown.add(st.get("_why") or "the stack was lost")
                    break
                if m in ("int3", "ud2"):
                    break
                stk = st.get("_stk")
                if len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].mem.base and ops[0].mem.disp == TOP \
                        and ops[0].mem.index == 0 and st.get(_norm(insn.reg_name(ops[0].mem.base))) == L_STATE:
                    self.top_move(insn, m, ops, st, stk, a, res)
                    continue
                if m in ("call", "jmp"):
                    t = ops[0].imm - base if ops and ops[0].type == X86_OP_IMM else None
                    if m == "jmp" and t is not None and self.fg.local(t, primary):
                        work.append((t, dict(st)))
                        break
                    if t is not None and self.ends(t):
                        break                           # it never returns: the path ends here
                    self.call(b, fn, insn, a, t, m == "jmp", st, stk, me, depth, res)
                    if m == "jmp":
                        finals.add(st.get("_stk"))
                        break
                    continue
                if m.startswith("j"):
                    taken = self.decide(m, st)
                    c, key, phi = st.get("_cond"), st.get("_key"), st.get("_phi")
                    hist = st.get("_hist", ())
                    k = c[0] if c else None
                    for side, to, go in ((1, ops[0].imm - base if ops and ops[0].type == X86_OP_IMM else None,
                                          taken is not False),
                                         (0, a + insn.size, taken is not True)):
                        if to is None or not go:
                            continue
                        s2 = dict(st)
                        if taken is None:
                            s2["_hist"] = hist + ((a, side, k),)   # where this path split from the other
                        s2.pop("_found", None)
                        if key and (m, side) in (("je", 1), ("jne", 0)):
                            s2["_found"] = key                     # the search found its key
                        if phi and m in ("je", "jne"):
                            reg, consts = phi                      # a test of what a branch chose: known again
                            zero = (m, side) in (("je", 1), ("jne", 0))
                            other = [c for c in consts if c != 0]
                            if zero and 0 in consts:
                                s2[reg] = ("imm", 0)
                            elif not zero and len(other) == 1:
                                s2[reg] = ("imm", other[0])
                        work.append((to, s2))
                    break
                if self.field_store(insn, m, ops, st, a, res):
                    continue
                self.step(insn, m, ops, st, res)
            else:
                if blk:                                 # a block cut for length goes on at its end
                    work.append((blk[-1].address - base + blk[-1].size, st))
        if work:
            res.lost.add(f"longer than {MAX_INSNS} instructions in {fn:#x}")
        return finals

    def join(self, first, other, start, work):
        """Two paths meet with the same stack and the same arguments held. A register holding a
        different constant on each, where the branches one path took and the other did not test
        one argument (and no other), holds what that test chose: the argument (an inlined
        lua_toboolean leaves 0 or 1 so; a search leaves 1 where it found the argument)."""
        h1, h2 = set(first.get("_hist", ())), set(other.get("_hist", ()))
        tested = {k for _site, _side, k in h1 ^ h2 if k is not None}
        if len(tested) != 1:
            return False
        k = tested.pop()
        merged = None
        for reg in REGISTERS:
            v1, v2 = first.get(reg), other.get(reg)
            if v1 and v2 and v1[0] == "imm" and v2[0] == "imm" and v1[1] != v2[1]:
                merged = merged if merged is not None else dict(first)
                ct = "bool" if {v1[1], v2[1]} == {0, 1} else None
                # the constants ride along: a later zero test of it knows them again
                self.put(merged, reg, ("arg", k, ct, ("chosen by a test",), None, (), (v1[1], v2[1])))
        if merged is None:
            return False
        work.append((start, merged))
        return True

    def rebase(self, st, delta):
        """The top moved by delta bytes: values measured from it now sit delta further down."""
        for k, v in list(st.items()):
            if isinstance(v, tuple) and v and v[0] == "topv":
                st[k] = ("topv", v[1] - delta)
            elif isinstance(v, tuple) and v and v[0] == "lin" and v[1] != 0:
                st[k] = self.mk(v[1], v[2], v[3] - v[1] * delta)

    def top_move(self, insn, m, ops, st, stk, a, res):
        if m in ("add", "sub"):
            for f in ("_flags", "_cond", "_key", "_found", "_phi"):
                st.pop(f, None)                         # the flags now come from the top
        delta = None
        if m == "add" and ops[1].type == X86_OP_IMM:
            delta = ops[1].imm
        elif m == "mov" and ops[1].type == X86_OP_REG:
            v = st.get(_norm(insn.reg_name(ops[1].reg)))
            x = self.lin(v)
            delta = int(x[2]) if x is not None and x[0] == 1 and x[1] == 0 and x[2].denominator == 1 else None
        if delta is not None:
            self.rebase(st, delta)
        if stk is None:
            return
        if delta is not None and delta == -0x10 and st.get("_rm") and stk is not None and st["_rm"] <= len(stk):
            lst = list(stk)
            x = lst.pop(st.pop("_rm") - 1)
            if isinstance(x, int):
                res.taken.setdefault(x, f"lua_remove inlined at {a:#x}")
            st["_stk"] = tuple(lst)
            return
        if delta is not None and delta % 0x10 == 0:
            k = delta // 0x10
            if k >= 0:
                st["_stk"] = stk + (TMP,) * k
            elif -k <= len(stk):
                for x in stk[len(stk) + k:]:
                    if isinstance(x, int):
                        res.taken.setdefault(x, f"popped at {a:#x}")
                st["_stk"] = stk[:len(stk) + k]
            else:
                res.lost.add(f"a pop below the stack at {a:#x}")
                st["_stk"] = None
        else:
            res.lost.add(f"the top set to an unknown place at {a:#x}")
            st["_stk"] = None

    def field_store(self, insn, m, ops, st, a, res):
        """A move of an argument into memory the walk can name (a compare is not a store)."""
        if not (m in MOVES and len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].mem.base
                and ops[0].mem.index == 0 and ops[1].type == X86_OP_REG):
            return False
        bv = st.get(_norm(insn.reg_name(ops[0].mem.base)))
        v = st.get(_norm(insn.reg_name(ops[1].reg)))
        if not is_arg(v):
            return False
        if bv == SELF:
            target = ("field", "self", ops[0].mem.disp)
        elif bv and bv[0] == "f":
            target = ("path", "self", bv[1], ops[0].mem.disp)
        elif is_arg(bv):
            target = ("field", f"arg{bv[1]}", ops[0].mem.disp)
        elif bv and bv[0] == "af":
            target = ("path", f"arg{bv[1]}", bv[2], ops[0].mem.disp)
        elif bv and bv[0] == "topv" and bv[1] + ops[0].mem.disp >= 0:
            target = ("result",)                         # a new Lua slot: the handler pushes it inline
        elif bv and bv[0] == "gp":
            target = ("global", f"{bv[1]:#x}") + bv[2] + (self.add(bv[3], ops[0].mem.disp),)
        else:
            return False
        res.flows.append({"site": f"{a:#x}", "target": target, "rcx": None,
                          "params": {0: {"via": m, "arg": v[1], "c_type": v[2], "conv": list(v[3]),
                                         "width": ops[0].size, "through": list(v[5])}}})
        return True

    def call(self, b, fn, insn, a, t, tail, st, stk, me, depth, res):
        lr = next((x for x in INT if st.get(x) == L_STATE), None)
        live = lr is not None and (fn != b.handler or a > b.site) and t is not None and self.uses_l(t, lr)
        if lr is not None and t is None and not self.import_call(a):
            live = True
        result = None
        handled = False
        if live and t is not None:
            kd, eff = self.kind(t), self.effect(t, lr)
            if kd == "stack" and lr == "rcx":
                idx = st.get("rdx")
                i = signed32(idx[1]) if idx and idx[0] == "imm" else None
                if stk is not None and i is not None and i != 0 and -len(stk) <= i <= len(stk):
                    lst = list(stk)
                    x = lst.pop(i - 1 if i > 0 else i)
                    if isinstance(x, int):
                        res.taken.setdefault(x, f"lua_remove at {a:#x}")
                    st["_stk"] = tuple(lst)
                else:
                    res.lost.add(st.get("_why") if stk is None and st.get("_why")
                                 else f"lua_remove with an unknown index at {a:#x}")
                    st["_stk"] = None
                handled = True
            elif eff == [-1] and kd in POPPERS and lr == "rcx":
                if not stk:
                    res.lost.add(st.get("_why") or f"a pop at {a:#x} with the stack empty")
                    st["_stk"] = None
                else:
                    x = stk[-1]
                    st["_stk"] = stk[:-1]
                    if isinstance(x, int):
                        prev = res.pops.get(a)
                        if prev is not None and prev != x:
                            res.lost.add(f"the pop at {a:#x} takes argument {prev} on one path, {x} on another")
                        res.pops[a] = x
                        if a == me:
                            result = ("rax", SELF)
                            res.self_arg = x
                        else:
                            ct, fam = self.value_of(t)
                            result = (fam, ("arg", x, ct, (), 8, ()))
                            res.fetch.setdefault(x, (f"{t:#x}", kd, ct))
                handled = True
            elif kd == "shared" or (eff is not None and len(eff) == 1 and eff[0] < 0 and kd not in ("push", "raises")):
                if depth < MAX_DEPTH:
                    got = self.walk(b, t, {lr: L_STATE, "_stk": stk}, None, depth + 1, res)
                    if len(got) == 1:
                        st["_stk"] = got.pop()
                    elif stk is not None and eff is not None and len(eff) == 1 and eff[0] <= 0 and len(stk) >= -eff[0]:
                        st["_stk"] = stk[:len(stk) + eff[0]]
                    else:
                        res.lost.add(f"a body at {a:#x} leaves the stack in {len(got)} ways")
                        st["_stk"] = None
                    if stk is not None and st.get("_stk") is not None:
                        gone = [x for x in stk if isinstance(x, int) and x not in st["_stk"]]
                        for reg in INT:
                            v = st.get(reg)
                            if reg != lr and v and v[0] == "addr" and len(gone) == 1:
                                st[("buf", v[1])] = ("arg", gone[0], None, (), None, (f"{t:#x}",))
                else:
                    res.lost.add(f"a body {MAX_DEPTH} calls down at {a:#x}")
                    st["_stk"] = None
                handled = True
            elif eff is not None and len(eff) == 1:
                for reg in INT:
                    v = st.get(reg)
                    if reg != lr and v and v[0] == "topv" and v[1] < 0 and v[1] % 0x10 == 0 and stk is not None \
                            and -v[1] // 0x10 <= len(stk) and isinstance(stk[len(stk) + v[1] // 0x10], int):
                        x = stk[len(stk) + v[1] // 0x10]
                        ct, _fam = self.value_of(t)
                        res.fetch.setdefault(x, (f"{t:#x}", "read through a slot pointer", ct))
                        result = ("rax", ("arg", x, ct, (), 8, (f"{t:#x}",)))
                if eff[0] > 0 and stk is not None:
                    st["_stk"] = stk + (TMP,) * eff[0]
                idx = st.get("rdx")
                if eff[0] == 0 and idx and idx[0] == "imm" and stk is not None and lr == "rcx" and self.se.is_api(t):
                    i = signed32(idx[1])
                    if 1 <= i <= len(stk) or -len(stk) <= i <= -1:
                        x = stk[i - 1] if i > 0 else stk[i]
                        if isinstance(x, int):
                            res.fetch.setdefault(x, (f"{t:#x}", "read by index", None))
                            result = ("rax", ("arg", x, None, (), 8, (f"{t:#x}",)))
            elif eff is None and lr == "rdx" and st.get("rcx") and st["rcx"][0] == "addr":
                res.premise.add(f"{a:#x}")             # PREMISE: the VM's table access, inlined here
            elif eff is None and stk is not None and not self.ends(t):
                got = self.descend(b, t, st, stk, depth)
                st["_stk"] = got
                if got is None:
                    st["_why"] = f"a call at {a:#x} moves the stack by an unknown amount"
        elif live and t is None and stk is not None and not self.import_call(a):
            got = self.moved(stk, self.table_effect(b, insn, st, lr, depth))
            st["_stk"] = got
            if got is None:
                st["_why"] = f"an indirect call given the Lua state at {a:#x}"
        if not handled:
            ops = insn.operands
            target = None
            if t is not None:
                target = ("call", f"{t:#x}")
            elif ops and ops[0].type == X86_OP_MEM and ops[0].mem.base and ops[0].mem.index == 0 \
                    and st.get(_norm(insn.reg_name(ops[0].mem.base))) == VT:
                target = ("slot", ops[0].mem.disp // 8)
            elif ops and ops[0].type == X86_OP_MEM and ops[0].mem.base and ops[0].mem.index == 0 \
                    and ops[0].mem.disp % 8 == 0 and ops[0].mem.base != X86_REG_RIP:
                bv = st.get(_norm(insn.reg_name(ops[0].mem.base)))
                owner = bv[1] if bv and bv[0] == "vtof" else ("global", bv[1], bv[2][:-1]) \
                    if bv and bv[0] == "gp" and bv[2] and bv[2][-1] == 0 and bv[3] == 0 else None  # [obj + 0]
                if owner is not None:
                    target = ("table", owner, ops[0].mem.disp // 8, None, self.fg.in_loop(a))
                else:
                    target = ("indirect", insn.op_str)
            elif ops:
                target = ("indirect", insn.op_str)
            p = self.params(st)
            if target and target[0] == "table" and p:   # a global is read only for a call that passes arguments
                target = target[:3] + (self.table_impl(target[1], target[2]),) + target[4:]
            got = []
            if t is not None:
                got = [self.param_reads(t)]
            elif target and target[0] == "slot" and b.self_class:
                got = [self.param_reads(f) for f in self.slot_impls(b.self_class, target[1])]
            elif target and target[0] == "table" and target[3] is not None:
                got = [self.param_reads(target[3])]
            known = [g for g in got if g is not None]
            for i, v in list(p.items()):
                n = v["reg"] or v["param"]                # a register by name, a stack parameter by position
                if any(n in g for g in known):
                    v["read"] = True
                elif got and len(known) == len(got):
                    v["read"] = False
                else:
                    v["read"] = None                     # no callee that could be read
                # a direct call takes what its callee reads; a call through a table may pass what an
                # override ignores (the signature is shared), so what was set for it counts too
                virtual = target is not None and target[0] in ("slot", "table")
                if v["read"] is True or (v["set"] and (virtual or v["read"] is None)):
                    continue
                del p[i]
            if target and (p or st.get("rcx") == SELF):
                res.flows.append({"site": f"{a:#x}", "target": target,
                                  "rcx": "self" if st.get("rcx") == SELF else "L" if st.get("rcx") == L_STATE else None,
                                  "params": p})
            # what a call computes from one argument carries it: a direct call's result, and one
            # through a table (an inlined fetch asks the userdata's object for the game object)
            derived = sorted({v["arg"] for v in p.values()})
            if result is None and len(derived) == 1 and target is not None \
                    and not (t is not None and self.kind(t) == "push"):
                result = ("rax", ("arg", derived[0], None, (), 8, (self.describe(target),)))
        for f in ("_cond", "_key", "_found", "_phi"):
            st.pop(f, None)                             # a call leaves the flags its own
        st.pop("rax", None)
        if t is None or not self.keeps_xmm0(t):
            st.pop("xmm0", None)
        st["_gen"] = st.get("_gen", 0) + 1                # a call: later writes are for later calls
        st.pop("_flags", None)
        if result is not None:
            if is_arg(result[1]):
                self.put(st, result[0], result[1])
            else:
                st[result[0]] = result[1]

    # -- one binding ---------------------------------------------------------------------------------
    def binding(self, b):
        res = Res()
        nargs = b.args
        if nargs is None:
            return {"lua_args": None, "args": {}, "lost": ["the argument count is unknown"]}
        finals = self.walk(b, b.handler, {"rcx": L_STATE, "_stk": tuple(range(1, nargs + 1))},
                           self.self_site(b), 0, res)
        # how far each return leaves the top from where it came in (None: a stack the walk lost)
        moved = None if None in finals else sorted({len(f) - nargs for f in finals})
        reached = collections.defaultdict(list)
        for f in res.flows:
            for i, p in f["params"].items():
                reached[p["arg"]].append((f["target"], i))
        args = {}
        for k in range(1, nargs + 1):
            if k == res.self_arg:
                s = {"status": "self"}
            elif k in reached:
                s = {"status": "flows"}
            elif k in res.uses:
                s = {"status": res.uses[k][0], "at": res.uses[k][1]}
                if s["status"] == "condition":
                    sel = self.selects(int(s["at"].split()[0], 16))
                    if sel:
                        s["selects"] = sel
            elif k == 1:
                s = {"status": "receiver"}
            elif k in res.fetch:
                s = {"status": "discarded"}
            elif k in res.taken:
                s = {"status": "taken", "at": res.taken[k]}
            else:
                s = {"status": "lost"}
            if k in res.fetch:
                s["fetch"] = res.fetch[k]
            args[k] = s
        return {"lua_args": nargs, "self_arg": res.self_arg, "args": args, "flows": res.flows,
                "lost": sorted(res.lost), "premise": sorted(res.premise), "moved": moved,
                "moved_unknown": sorted(res.unknown) if moved is None else []}
