# SPDX-License-Identifier: MIT
"""Argument flow: where every Lua argument of every binding goes (roadmap item 1.3), and what every
handler's results are and what each call's result becomes (item 1.4, see sdkgen/returns.py).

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
  test of it, and through what a call computes from it alone (in rax; a direct call's also in
  xmm0, when it writes xmm0: ceilf's float is the argument rounded).
- a call's result: rax, and xmm0 unless the callee leaves it as it came in, hold what the call
  returned ("ret"); a member read is a value the same way. Each is followed like an argument (the
  narrowest width read, the conversions, `movzx` / `movsx`, setcc after a test of it, MSVC's
  null select), and each use is kept: pushed, tested, computed with, stored, or passed on.
- registers across a call: MSVC keeps a volatile register (rcx, rdx, r8-r11, xmm1-5) across a
  call only when the callee leaves it, so one the callee is seen to write on a path that returns,
  or any after a call through a pointer, is dropped. Whole-program optimization lets a caller rely
  on a register a callee never touches (`mov rcx, r11` after two calls), so what the walk cannot
  read proves nothing and keeps the register.
- places: a global's object and every field along its path ([[*g + a] + b], pointer arithmetic
  included), self's fields and the objects in them, an argument's object and its fields.
- top and base as linear values (top - base is 16 times the modelled stack's length), so a
  compare of slot pointers, or the count an inlined lua_remove computes, is a number; a jump on
  such exact flags takes only the branch it takes. `rsp` is followed from entry, so `[rsp + d]`,
  `[rbp + d]` and copies of rsp name the same slots.
- whole Lua slots (argslots.py): a 16-byte copy of a slot, a store over a slot, the registry's and
  the globals table's slots, the table each table read or store reaches, and the stack guard of a
  callee (a constructor called, or built inline); a callee that leaves the stack in a few shapes is
  gone on from in each (MAX_FORKS); a thunk is walked as its target.
- control flow (flowgraph): a path that falls into a place a jump reaches meets the paths that
  jump there; a jmp into a part of the same function is a jump; a call that raises a Lua error or
  crashes on purpose (a store to the null page: the engine's fatal-error report) ends the path.

PATHS MEET. Paths that reach one place with the same stack and the same arguments held are walked
once, unless they hold different call results (what they push may differ: up to MAX_ARRIVALS),
different whole slots, or different constants in a register the place's first compare reads (it
decides where they go: ParticleSurface's reader takes GameBase's metatable on one of them).
Where they hold different constants in one register, and the branches that separate them test one
argument (and no other), the register holds what that test chose: the argument (an inlined
lua_toboolean leaves 0 or 1; a search sets a flag where it finds the argument). A later zero test
of that register knows each constant again on its own side; where they test one call's result
instead, the register holds that result's choice ("chosen by a test").

LOOPS. A loop's edge is a jump back to a place that leads to the jump again (flowgraph.closes_loop:
MSVC also jumps back from a branch's tail laid out after the ret, which closes none). A register
that comes back over a loop's edge holding a constant other than one the place held before is the
loop's counter, or a value the loop sets: it holds one or the other on some pass, so the walk
holds neither from there (argvalues.counters), and takes the loop once more (a compare of the
counter with a constant bound no longer decides, so the loop's exit is walked; and no test chose
the counter: System:ClearCustomGPSPath's index is not its count).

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
  call that runs again. Where the loop's cursor comes back over the loop's edge, moved by a
  constant (`add rbx, 8`), the walk takes the loop once more with the cursor at every element
  ("8i" in the owner's path), which covers the first pass's owner; otherwise the owner is the one
  the first pass reads.
- a field: [self + off], [[self + a] + b], a global's path, [argument + off], [[argument + a] + b].
- the result: a store into a new Lua slot (an inlined push).

RESULTS (item 1.4). Each push is numbered with its record: a push helper's (its value register, Lua
type and C type), an inlined push (the tag stored at the new top slot's +0, the value at +8, then
the top raised), another callee's (walked with the caller's registers), or a table read the VM's
table access leaves in place of its key. The stack at each `ret` holds the handler's results.

STATUSES, one per argument: self (the self cast), flows (it reaches a call, a field or the
result), condition (tested or compared; `selects` lists the calls only one side of the jump that
follows reaches), computed (combined with another value), stored (written to memory the walk
cannot name), read inline (the handler reads its slot's tag or value itself), receiver (argument
1 of a method with no self cast: the class table, left or removed), discarded (popped, never
read), taken (removed by lua_remove or a lowered top, never read), lost (the walk could not say;
with the reason).

PREMISE (named in luastack too): the VM's table access, a call given a stack-frame result buffer
in rcx and the Lua state in rdx, leaves the top where it found it; a binding that relies on it
here (an inlined lua_gettable) lists the call in `premise`. So does the VM's table store (argslots)
and the inlined copy of a table read argslots accepts. A call through an import slot never touches
the Lua state (the engine's Lua is linked into the exe).
"""

from __future__ import annotations

import collections
from typing import Dict, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from . import luahelpers as lh
from .argcallees import Callees
from .argslots import MAX_FORKS, SLOTTY, Slots
from .argvalues import (COMPARE, CONV, CONV_READS, FIELDS, FLT, INT, KEEP_ONE, KEEP_OPS, MOVES, REGISTERS, SELF,
                        TOP, VOLATILE, VT, ZEROING, Values, address_use, carried, compare_use, converted, is_arg,
                        is_ret, narrow, reg_size, sets_flags, signed32, widened)
from .bindings import L_STATE
from .flowgraph import FlowGraph
from .globalobj import GlobalObjects
from .vtables import _norm, mnemonic

PARAMETERS = ("rdx", "r8", "r9", "xmm1", "xmm2", "xmm3")   # positions 2 to 4 after `this`
POPPERS = ("fetch", "cast", "unlisted", "unclassified")
MAX_INSNS = 16000        # a walk budget: paths that write other parameter registers are walked apart
MAX_DEPTH = 3
MAX_ARRIVALS = 8         # paths kept per place and stack, to find what a branch chose
MAX_PATH = 6             # loads a global's path follows
AREA_SPAN = 0x400        # at most this far does a frame area passed by address reach


def entry_state(nargs: int) -> Dict:
    """A handler's state at entry: the Lua state in rcx, its arguments on the stack, and every
    parameter register written (the caller may have left anything in it, as far as is known)."""
    st: Dict = {("live", r): 8 if r in INT else 16 for r in PARAMETERS}
    st.update({"rcx": L_STATE, "_stk": tuple(range(1, nargs + 1))})
    return st


class Res:
    """What one binding's walk finds."""

    def __init__(self):
        self.pops, self.fetch, self.flows, self.uses = {}, {}, [], {}
        self.taken, self.lost, self.self_arg = {}, set(), None
        self.premise = set()
        self.unknown = set()             # why a return's stack is not known
        self.ret_uses = collections.defaultdict(set)   # (call, register) -> how the handler uses it
        self.handed = set()              # (site, callee, global, path, inner): a call handed what a global holds
        self.categories = {}             # an argument that is a record -> the globals that hold the category it is looked up in


class ArgFlow(Values, Callees, Slots):
    """Reads, for every binding, where each Lua argument goes (roadmap 1.3)."""

    max_depth = MAX_DEPTH                               # bodies walked below a binding's handler
    observe: frozenset = frozenset()                    # callees walked for their stores (registry.py)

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
        self._fwd = {}
        self._clobbers = {}
        self.classes = {c["name"]: c for c in classes}
        self.go = GlobalObjects(reader, self.se.raises)  # the objects global pointers hold
        self.fg = FlowGraph(reader)                     # where control goes
        self.start_walk()

    def through_thunks(self, t: int) -> int:
        """A thunk (`jmp f` first) is walked as f: the jump is no call level."""
        for _ in range(4):
            j = self.se.thunk(t)
            if j is None or j == t:
                break
            t = j
        return t

    def descend(self, b, t, st, stk, depth):
        """The stack a callee given the Lua state leaves when luastack cannot say: walked here with
        the caller's Lua state and self (so a call through self's table reads its implementations),
        for the stack alone (what it finds stays out). None unless every return leaves one stack and
        no argument is taken. The caller's other registers go in too: what the callee pushes from
        them is the caller's value (ParticleSurface:Cast's callee pushes the string it is given)."""
        if depth >= self.max_depth:
            return None
        scratch = Res()
        st0 = {r: st[r] for r in INT + FLT if r in st}
        st0["_stk"] = stk
        got = self.walk(b, self.through_thunks(t), st0, None, depth + 1, scratch)
        out = self.one_stack(got) if not scratch.lost else None
        if out is None or any(isinstance(x, int) and x not in out for x in stk):
            return None
        return out

    def descend_all(self, b, t, st, stk, depth) -> Optional[List[tuple]]:
        """The stacks a callee given the Lua state leaves when luastack cannot say: one (descend),
        or each of a few shapes its returns leave (MAX_FORKS), which the walk goes on with."""
        if depth >= self.max_depth:
            return None
        scratch = Res()
        st0 = {r: st[r] for r in INT + FLT if r in st}
        st0["_stk"] = stk
        got = self.walk(b, self.through_thunks(t), st0, None, depth + 1, scratch)
        if scratch.lost or not got or None in got:
            return None
        shapes: Dict[tuple, list] = collections.defaultdict(list)
        for f in got:                                   # one stack per shape (its length, its arguments)
            shapes[tuple(isinstance(e, int) and e for e in f)].append(f)
        outs = [self.one_stack(shapes[k]) for k in sorted(shapes, key=repr)]
        if len(outs) > MAX_FORKS or any(isinstance(x, int) and x not in f for f in outs for x in stk):
            return None
        return outs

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
        for f in ("_cond", "_key", "_found", "_phi", "_cret"):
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
        if not ks:
            # no argument: a test of one call's result (`test al, al`), at the width it reads, or a
            # member compared with zero where it lies (`cmp byte ptr [rcx + 0x48], dl` with dl 0)
            rets = [(v, op.size) for op in ops for v in (self.operand_value(insn, op, st),) if is_ret(v)]
            zero = len(ops) == 2 and (ops[1].type == X86_OP_IMM and ops[1].imm == 0
                                      or self.operand_value(insn, ops[1], st) == ("imm", 0))
            if not rets and m == "cmp" and len(ops) == 2 and ops[0].type == X86_OP_MEM and zero:
                field = self.field_read(insn, ops[0], st)
                if field is not None:
                    rets = [(("ret", field, "mem", (), ops[0].size), ops[0].size)]
            if rets and len({r for r, _s in rets}) == 1:
                st["_cret"] = (rets[0][0], min(sz for _r, sz in rets))
            return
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

    def field_read(self, insn, src, st):
        """The member a load reads, as a place: a field of self ("field", "self", off), along a
        path from self ("path", "self", a, b), of an argument's object, or along a global's path."""
        if not src.mem.base or src.mem.index or src.mem.base == X86_REG_RIP:
            return None
        bv, d = st.get(_norm(insn.reg_name(src.mem.base))), src.mem.disp
        if bv == SELF:
            return ("field", "self", d)
        if bv and bv[0] == "f":
            return ("path", "self", bv[1], d)
        if is_arg(bv):
            return ("field", f"arg{bv[1]}", d)
        if bv and bv[0] == "af":
            return ("path", f"arg{bv[1]}", bv[2], d)
        if bv and bv[0] == "gp":
            return ("global", f"{bv[1]:#x}") + bv[2] + (self.add(bv[3], d),)
        return None

    def select(self, insn, m, ops, st) -> bool:
        """MSVC's branchless null select, as every cast ends: `neg al; sbb r8, r8; and r8, r9` leaves
        r9's value or null; the value goes on, recorded "or null"."""
        if len(ops) != 2 or ops[0].type != X86_OP_REG or ops[1].type != X86_OP_REG:
            return False
        d, s2 = _norm(insn.reg_name(ops[0].reg)), _norm(insn.reg_name(ops[1].reg))
        if m == "sbb" and d == s2:
            st[d] = ("mask",)
            return True
        if m != "and":
            return False
        v, w = st.get(d), st.get(s2)
        x = w if v == ("mask",) else v if w == ("mask",) else None
        if is_arg(x):
            self.put(st, d, ("arg", x[1], x[2], x[3] + ("or null",), x[4], x[5]))
        elif is_ret(x):
            st[d] = converted(x, "or null")
        else:
            return False
        return True

    def keep_through(self, insn, m, ops, st, res, a) -> bool:
        """Arithmetic on an argument with itself or a constant keeps it (the operation is recorded);
        arithmetic on an argument's slot keeps that ("tagof")."""
        if len(ops) == 1 and ops[0].type == X86_OP_REG and m in KEEP_ONE:
            d = _norm(insn.reg_name(ops[0].reg))
            v = st.get(d)
            if v and v[0] == "tagof":
                return True
            if is_ret(v):
                st[d] = converted(narrow(v, ops[0].size), m)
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
        if not (is_arg(v) or is_ret(v)):
            return False
        if src.type == X86_OP_REG and src.reg == ops[0].reg and m not in ZEROING:
            what = f"{m} itself"
        elif src.type == X86_OP_IMM:
            what = f"{m} {src.imm:#x}"
        elif src.type == X86_OP_MEM and src.mem.base == X86_REG_RIP and not src.mem.index:
            what = f"{m} {self.constant(insn, src, m)}"
        else:
            return False
        if is_ret(v):
            st[d] = converted(narrow(v, ops[0].size), what)
            return True
        self.note_use(res, v, a, m, insn, "computed")
        self.put(st, d, ("arg", v[1], v[2], v[3] + (what,), ops[0].size, v[5]))
        return True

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

    def mark_written(self, insn, st):
        """A parameter register, or a frame slot, written here holds what the code put there until a
        call changes it (roadmap 1.5): the bytes written are kept, for the width a call passes."""
        ops = insn.operands
        if ops and ops[0].type == X86_OP_MEM and mnemonic(insn) not in COMPARE + ("push", "pop"):
            k = self.frame_key(insn, ops[0], st)
            if k is not None:
                st[("live", k)] = ops[0].size
        try:
            _rd, wr = insn.regs_access()
        except Exception:  # noqa: BLE001
            return
        for w in wr:
            name = insn.reg_name(w)
            n = _norm(name)
            if n in PARAMETERS:
                st[("live", n)] = reg_size(name)

    def live_at(self, insn, st, p) -> List[Dict]:
        """At a call through a table: the parameter registers written since the last call that
        changes them, other than the arguments it is passed and the register the call goes
        through. Only they can carry a parameter besides the arguments."""
        ops = insn.operands
        through = _norm(insn.reg_name(ops[0].mem.base)) if ops and ops[0].type == X86_OP_MEM and ops[0].mem.base \
            else None
        passed = {v.get("reg") for v in p.values()}
        out = [{"via": r, "position": PARAMETERS.index(r) % 3 + 2, "width": st[("live", r)], "value": st.get(r)}
               for r in PARAMETERS if ("live", r) in st and r != through and r not in passed]
        rsp = st.get("_rsp", 0)
        for key in sorted(k[1] for k in st if isinstance(k, tuple) and k[0] == "live" and isinstance(k[1], tuple)):
            d = key[1] - rsp                            # a stack parameter: [rsp + 0x20 + 8 (n - 5)]
            if d >= 0x20 and (d - 0x20) % 8 == 0 and (d - 0x20) // 8 + 5 not in p:
                out.append({"via": f"[rsp+{d:#x}]", "position": (d - 0x20) // 8 + 5,
                            "width": st[("live", key)], "value": st.get(key)})
        return out

    def note_use(self, res, v, a, m, insn, how):
        res.uses.setdefault(v[1], (how, f"{a:#x} {m} {insn.op_str}"))

    def step(self, insn, m, ops, st, res):
        a = insn.address - self.base
        self.mark_written(insn, st)
        if m in ("cmp", "test", "sub", "add", "neg"):
            self.flags(insn, m, ops, st)
        elif sets_flags(m):
            st.pop("_flags", None)
        if m in COMPARE or m in ("sub", "add", "neg") or sets_flags(m):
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
                st[("wrote", k[1])] = st.get("_gen", 0)  # the frame there holds what is stored now
                v = st.get(_norm(insn.reg_name(src.reg))) if src.type == X86_OP_REG else None
                if is_arg(v):
                    self.put(st, k, ("arg", v[1], v[2], v[3], dst.size, v[5]))
                elif is_ret(v):
                    st[k] = narrow(v, dst.size)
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
                    out = self.output_of(ks, st) if v is None else None
                    if out is not None:                 # what a call left there (roadmap 1.4)
                        v = ("ret", out, "xmm" if d.startswith("xmm") else "mem", (), src.size)
                    if is_arg(v):
                        self.put(st, d, ("arg", v[1], v[2], v[3], dst.size, v[5]))
                    elif is_ret(v):
                        st[d] = widened(v, m, src.size, dst.size)   # movzx ecx, byte [rsp + 0x20] reads one
                    else:
                        st.pop(d, None)
                    return
                if m == "lea" and src.type == X86_OP_MEM and src.mem.base == X86_REG_RIP and not src.mem.index:
                    st[d] = ("rip", a + insn.size + src.mem.disp)   # an address in the image
                    return
                if m in MOVES and src.type == X86_OP_REG and _norm(insn.reg_name(src.reg)) == "rsp":
                    st[d] = ("fp", st.get("_rsp", 0))
                    return
                if m in MOVES and src.type == X86_OP_REG:
                    v = st.get(_norm(insn.reg_name(src.reg)))
                    if is_arg(v):
                        self.put(st, d, ("arg", v[1], v[2], v[3], dst.size, v[5]))
                    elif is_ret(v):
                        st[d] = widened(v, m, src.size, dst.size)   # mov cl, al reads one byte of it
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
                    reads = CONV_READS.get(m, src.size)
                    if is_arg(v):
                        # what a call computed from an argument is that call's result: an integer
                        # converted is read as wide as the conversion reads it
                        derived = CONV[m] == "i2f" and v[5] and isinstance(v[5][-1], tuple)
                        self.put(st, d, ("arg", v[1], v[2], v[3] + (CONV[m],), reads if derived else dst.size, v[5]))
                    elif is_ret(v):
                        st[d] = converted(narrow(v, reads), CONV[m])
                    elif v and v[0] in ("imm", "computed"):
                        st[d] = v                               # 0 converted is 0.0: the constant stays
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
                field = self.field_read(insn, src, st) if m in MOVES and src.type == X86_OP_MEM else None
                if field is not None:
                    # read into an xmm register: a float or a double (the width says which)
                    st[d] = widened(("ret", field, "xmm" if d.startswith("xmm") else "mem", (), src.size), m,
                                    src.size, dst.size)
                    res.ret_uses[(field, st[d][2])].add(("read", src.size, ()))     # the member's width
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
                if m in ZEROING and src.type == X86_OP_REG and src.reg == dst.reg:
                    st[d] = ("imm", 0)                  # xor eax, eax; xorps xmm0, xmm0: zero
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
            elif st.get("_cret") is not None:           # setne cl after test al, al: a bool of the result
                v, w = st["_cret"]
                st[d] = converted(narrow(v, w), m)
            else:
                # flags a test of a constant decides: 0 or 1, where the rest of the register is clear
                # (xor ebx, ebx; ...; test al, al; setne bl, with al 0 on this path)
                taken, prev = self.decide("j" + m[3:], st), st.get(d)
                if taken is not None and prev and prev[0] == "imm" and not prev[1] & ~0xFF:
                    st[d] = ("imm", int(taken))
                else:
                    st.pop(d, None)
            return
        if self.select(insn, m, ops, st):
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
                v = carried(v)                          # and a use of the call's result it carries
            if is_ret(v):
                use, w, held = how, narrow(v, reg_size(insn.reg_name(x)))[4], {_norm(insn.reg_name(x))}
                if m in COMPARE:                        # what the compare asks of it (argvalues.compare_use)
                    use = compare_use(insn, m, ops, held, self.r._block(a + insn.size))
                else:                                   # or an address it reads or writes through
                    use = address_use(insn, m, ops, held) or how
                w = 8 if use == "dereferenced" else w
                res.ret_uses[(v[1], v[2])].add((use, w, v[3]))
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
        # what it writes is computed from what it read, when that is known (a result's value)
        sources = frozenset(s for x in rd for s in self.sources(st.get(_norm(insn.reg_name(x)))))
        for w in written:
            name = _norm(insn.reg_name(w))
            if sources and name in REGISTERS:
                st[name] = ("computed", sources)
            else:
                st.pop(name, None)

    @staticmethod
    def sources(v) -> Tuple:
        """What a value is made from, for a value computed from it: a call's result or a member
        (its place), an argument (its number), or the sources of a value already computed."""
        if v is None:
            return ()
        if v[0] == "computed":
            return tuple(v[1])
        if is_ret(v):
            return (v[1],)
        if is_arg(v):
            return (("arg", v[1]),)
        return ()

    def walk(self, b, fn, st0, me, depth, res):
        """Walk fn; returns the Lua stacks at its returns."""
        base = self.base
        work = [(fn, dict(st0))]
        seen: Dict[Tuple, List[Dict]] = {}
        walked: Dict[Tuple, set] = {}
        firsts: Dict[Tuple, Dict] = {}                 # (place, Lua stack) -> its first arrival
        strided: Set[Tuple] = set()                    # those a loop's cursor was walked again at
        finals, n = set(), 0
        joins = self.fg.targets(fn)
        primary = self.fg.primary(fn)
        while work and n < MAX_INSNS:
            start, st = work.pop()
            back = st.pop("_back", False)              # came here over a loop's edge
            place = (start, st.get("_stk"))
            key = (start, st.get("_stk"),
                   tuple(sorted((str(k2), v[1]) for k2, v in st.items() if is_arg(v))))
            # a loop's counters: a constant that comes back other than one the place held before
            count = self.counters(st, seen.get(key, []) + ([firsts[place]] if place in firsts else [])) \
                if back else []
            for r in count:
                st.pop(r)
            # a loop's cursor: compared with the place's first arrival on the same Lua stack (what
            # else holds an argument may differ: a call in the loop leaves one in rax), the loop is
            # walked once more at every element, and at every count
            every = None if place in strided or place not in firsts else self.stride(firsts[place], st, back)
            if every is None and count and place not in strided:
                every = st
            firsts.setdefault(place, dict(st))
            if every is not None:
                strided.add(place)
                st = every
            held = tuple(sorted((r, st[r]) for r in REGISTERS if is_ret(st.get(r)) and st[r][1][0] not in FIELDS)) + \
                tuple(sorted(str(k[1]) for k in st if isinstance(k, tuple) and k[0] == "live")) + \
                tuple(sorted(r for r in REGISTERS if st.get(r) and st[r][0] == "gp" and isinstance(st[r][3], str))) + \
                tuple(sorted(str((r, st[r])) for r in REGISTERS if st.get(r) and st[r][0] in SLOTTY)) + \
                tuple((r, st[r][1]) for r in self.tested(start) if st.get(r) and st[r][0] == "imm")
            # (what is written, a loop's cursor at every element and its counters at every count: that
            # pass goes on through the loop, and a constant the place's first compare reads: it
            # decides where the path goes)
            if every is not None:
                seen.setdefault(key, [dict(st)])
                walked.setdefault(key, set()).add(held)
            elif key in seen:
                if any(self.join(old, st, start, work) for old in seen[key]):
                    continue
                if len(seen[key]) < MAX_ARRIVALS:
                    seen[key].append(dict(st))
                # a path that holds other call results goes on (what it pushes may differ)
                if held in walked[key] or len(walked[key]) >= MAX_ARRIVALS:
                    continue
                walked[key].add(held)
            else:
                seen[key] = [dict(st)]
                walked[key] = {held}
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
                        loop = t <= a and self.fg.closes_loop(a, t)     # a loop's edge
                        work.append((t, dict(st, _back=True) if loop else dict(st)))
                        break
                    if t is not None and self.ends(t):
                        break                           # it never returns: the path ends here
                    self.call(b, fn, insn, a, t, m == "jmp", st, stk, me, depth, res)
                    forks = st.pop("_forks", ())
                    if m == "jmp":
                        finals.add(st.get("_stk"))
                        finals.update(forks)
                        break
                    for other in forks:                 # the other stacks the callee may leave
                        s2 = dict(st, _stk=other)
                        self.rebase(s2, (len(other) - len(st["_stk"])) * 0x10)
                        work.append((a + insn.size, s2))
                    continue
                if m.startswith("j"):
                    taken = self.decide(m, st)
                    c, key, phi = st.get("_cond"), st.get("_key"), st.get("_phi")
                    hist = st.get("_hist", ())
                    k = c[0] if c else (st["_cret"][0] if st.get("_cret") else None)
                    for side, to, go in ((1, ops[0].imm - base if ops and ops[0].type == X86_OP_IMM else None,
                                          taken is not False),
                                         (0, a + insn.size, taken is not True)):
                        if to is None or not go:
                            continue
                        s2 = dict(st)
                        if taken is None:
                            s2["_hist"] = hist + ((a, side, k),)   # where this path split from the other
                        s2.pop("_found", None)
                        if side == 1 and to <= a and self.fg.closes_loop(a, to):
                            s2["_back"] = True                     # a backward branch closing a loop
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
                if self.slots_step(insn, m, ops, st, res, a):
                    continue
                self.slot_store(insn, m, ops, st)
                if self.field_store(insn, m, ops, st, a, res):
                    st.pop("_via", None)
                    continue
                self.step(insn, m, ops, st, res)
                self.via_after(st)
            else:
                if blk:                                 # a block cut for length goes on at its end
                    work.append((blk[-1].address - base + blk[-1].size, st))
        if work:
            res.lost.add(f"longer than {MAX_INSNS} instructions in {fn:#x}")
        return finals

    def tested(self, start: int) -> Tuple[str, ...]:
        """The registers the first compare of the block at `start` reads before the block writes them."""
        cache = self.__dict__.setdefault("_tested", {})
        got = cache.get(start)
        if got is None:
            written: Set[str] = set()
            got = ()
            for insn in self.r._block(start):
                m = mnemonic(insn)
                try:
                    rd, wr = insn.regs_access()
                except Exception:  # noqa: BLE001
                    break
                if m in COMPARE:
                    got = tuple(sorted({_norm(insn.reg_name(r)) for r in rd} - written - {"rsp", "rip"}))
                    break
                if m in ("call", "ret") or m.startswith("j"):
                    break
                written |= {_norm(insn.reg_name(r)) for r in wr}
            cache[start] = got
        return got

    def join(self, first, other, start, work):
        """Two paths meet with the same stack and the same arguments held. A register holding a
        different constant on each, where the branches one path took and the other did not test
        one argument (and no other), holds what that test chose: the argument (an inlined
        lua_toboolean leaves 0 or 1 so; a search leaves 1 where it found the argument)."""
        h1, h2 = set(first.get("_hist", ())), set(other.get("_hist", ()))
        tested = {k for _site, _side, k in h1 ^ h2 if isinstance(k, int)}
        results = {k for _site, _side, k in h1 ^ h2 if is_ret(k)}
        if len(tested) != 1 and (tested or len(results) != 1):
            return False
        k = tested.pop() if tested else results.pop()
        merged = None
        for reg in REGISTERS:
            v1, v2 = first.get(reg), other.get(reg)
            if v1 and v2 and v1[0] == "imm" and v2[0] == "imm" and v1[1] != v2[1]:
                merged = merged if merged is not None else dict(first)
                if is_ret(k):                           # a constant chosen by a test of a call's result
                    merged[reg] = converted(k, "chosen by a test")
                    continue
                ct = "bool" if {v1[1], v2[1]} == {0, 1} else None
                # the constants ride along: a later zero test of it knows them again
                self.put(merged, reg, ("arg", k, ct, ("chosen by a test",), None, (), (v1[1], v2[1])))
        if merged is None:
            return False
        work.append((start, merged))
        return True

    def top_move(self, insn, m, ops, st, stk, a, res):
        if m in ("add", "sub"):
            for f in ("_flags", "_cond", "_key", "_found", "_phi", "_cret"):
                st.pop(f, None)                         # the flags now come from the top
        slot = st.pop("_slot", None)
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
            if k == 1 and slot and "copy" in slot:     # a whole value stored there (argslots)
                st["_stk"] = stk + (self.copy_entry(slot["copy"]),)
            elif k >= 0:                                # an inline push: the slot's tag and value
                st["_stk"] = stk + tuple(self.pushed(dict({"by": "inline"}, **(slot or {})) if j == k - 1
                                                     else {"by": "inline"}) for j in range(k))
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
        r = carried(v)                                  # a call's result carrying it is stored too
        if r is not None:
            res.ret_uses[(r[1], r[2])].add(("stored", narrow(r, ops[0].size)[4], r[3]))
        return True

    def call(self, b, fn, insn, a, t, tail, st, stk, me, depth, res):
        given = []
        if t is not None:
            self.guard_call(b, fn, t, st, res, a)      # argslots: a guard's count, or its destructor
            stk = st.get("_stk")
            given = self.string_call(t, st)            # argslots: the text of a buffer it is given
        before, vm = stk, None
        lr = next((x for x in INT if st.get(x) == L_STATE), None)
        live = lr is not None and (fn != b.handler or a > b.site) and t is not None and self.uses_l(t, lr)
        if lr is not None and t is None and not self.import_call(a):
            live = True
        result = None
        handled = False
        if t is not None and self.observe and self.through_thunks(t) in self.observe:
            # a store helper (registry.py): its stores, wherever it is called, its rcx the Lua state
            # it takes (a caller may hold that state in a call's result: a manager's getter)
            self.descend(b, t, dict(st, rcx=L_STATE), stk if live and stk is not None else self.callers_slots(),
                         depth)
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
                if kd == "unlisted" and stk and depth < self.max_depth:
                    self.descend(b, t, st, stk, depth)  # what it stores (argslots), its pop as below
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
                            ct, fam = self.value_of(t)       # as wide as the register it returns in
                            result = (fam, ("arg", x, ct, (), 16 if fam == "xmm0" else 8, ()))
                            res.fetch.setdefault(x, (f"{t:#x}", kd, ct))
                            if "category" in (self.helper(t) or {}):
                                res.categories.setdefault(x, set()).add(self.looked_in(st.get(self.helper(t)["category"])))
                handled = True
            elif kd == "shared" or (eff is not None and len(eff) == 1 and eff[0] < 0 and kd not in ("push", "raises")):
                if depth < self.max_depth:
                    # with the caller's constants (an index, a key's text), not its arguments: what
                    # the body does with those is the call's, recorded at the call
                    st0 = {r: st[r] for r in INT + FLT if st.get(r) is not None and not is_arg(st[r])
                           and not is_ret(st[r])}
                    st0.update({lr: L_STATE, "_stk": stk})
                    got = self.walk(b, self.through_thunks(t), st0, None, depth + 1, res)
                    one = self.one_stack(got)
                    if one is not None:
                        st["_stk"] = one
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
                    res.lost.add(f"a body {self.max_depth} calls down at {a:#x}")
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
                    # a push helper with no value register nor type (the Create body makes what it
                    # pushes; lua_pushstring calls lua_pushlstring): read inside
                    h = self.helper(t) or {}
                    inside = self.pushes_inside(b, t, st, stk, depth, eff[0]) if kd != "push" or not (
                        h.get("register") or h.get("tag") is not None or h.get("tags")) else None
                    st["_stk"] = inside if inside is not None else \
                        stk + tuple(self.pushed(self.push_record(t, st) if j == eff[0] - 1
                                                else {"by": f"{t:#x}"}) for j in range(eff[0]))
                idx = st.get("rdx")
                if eff[0] == 0 and idx and idx[0] == "imm" and stk is not None and lr == "rcx" and self.se.is_api(t):
                    i = signed32(idx[1])
                    if 1 <= i <= len(stk) or -len(stk) <= i <= -1:
                        x = stk[i - 1] if i > 0 else stk[i]
                        if isinstance(x, int):
                            res.fetch.setdefault(x, (f"{t:#x}", "read by index", None))
                            result = ("rax", ("arg", x, None, (), 8, (f"{t:#x}",)))
                if eff[0] == 0 and idx and idx[0] == "imm" and stk is not None and lr == "rcx" \
                        and kd not in ("fetch", "cast", "push", "raises", "stack"):
                    # a call given an index that leaves the top: it may move slots (lua_insert)
                    got = self.descend(b, t, st, stk, depth)
                    if got is not None and len(got) == len(stk):
                        st["_stk"] = got
            elif eff is None and lr == "rdx" and st.get("rcx") and st["rcx"][0] == "addr":
                res.premise.add(f"{a:#x}")             # PREMISE: the VM's table access, inlined here
                if stk and not isinstance(stk[-1], int):   # the key on top: the value's address comes
                    vm = self.vm_read(a, self.table_entry(st), stk[-1])   # back in rax (argslots)
            elif eff is None and stk is not None and self.store_premise(st, a, res):
                pass                                    # PREMISE: the VM's table store (argslots)
            elif eff is None and stk is not None and not self.ends(t):
                got = self.descend_all(b, t, st, stk, depth)
                st["_stk"] = got[0] if got else None
                if got and len(got) > 1:
                    st["_forks"] = tuple(got[1:])       # the walk goes on with each
                if not got:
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
            rcx = st.get("rcx")
            if t is not None and isinstance(rcx, tuple) and len(rcx) == 4 and rcx[0] == "gp" \
                    and isinstance(rcx[3], int) and rcx[3] >= 0:
                # the object along a global's path, or one inside it, is the callee's this (3.4)
                res.handed.add((a, t, rcx[1], rcx[2], rcx[3]))
            p = self.params(st)
            if target and target[0] == "table":         # the function there, when the owner resolves:
                # on every path alike (a call site's target does not hang on what a path left in a
                # parameter register)
                target = target[:3] + (self.table_impl(target[1], target[2]),) + target[4:]
            fns = [t] if t is not None else \
                sorted(self.slot_impls(b.self_class, target[1])) if target and target[0] == "slot" and b.self_class else \
                [target[3]] if target and target[0] == "table" and target[3] is not None else []
            got = [self.param_reads(f) for f in fns]
            known = [g for g in got if g is not None]
            # read only by handing it to a call through a pointer, in every callee that reads it
            fwd = {n for n in set().union(*known)
                   if all(n in self.forwarded(f) for f, g in zip(fns, got) if g is not None and n in g)}
            self.passed_results(st, target, got, known, res, fwd)
            for i, v in list(p.items()):
                n = v["reg"] or v["param"]                # a register by name, a stack parameter by position
                if any(n in g for g in known):
                    v["read"] = True
                    if n in fwd:
                        v["forwarded"] = True           # only a call through a pointer could take it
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
                # what else the call may pass: a call through a table (roadmap 1.5), a direct call
                # on self (roadmap 1.7: a non-virtual method) or in a static handler's own code
                # (roadmap 3.10: a free function)
                if target[0] == "slot" or (target[0] == "call" and (st.get("rcx") == SELF
                                                                    or (depth == 0 and not b.self_class))):
                    res.flows[-1]["live"] = self.live_at(insn, st, p)
            # what a call computes from one argument carries it: a direct call's result, and one
            # through a table (an inlined fetch asks the userdata's object for the game object)
            derived = sorted({v["arg"] for v in p.values()})
            if result is None and len(derived) == 1 and target is not None \
                    and not (t is not None and self.kind(t) == "push"):
                result = ("rax", ("arg", derived[0], None, (), 8, (target,)))      # the call itself: a return
            returned = target if not (t is not None and self.kind(t) == "push") else None
        else:
            returned = None
        if returned is not None:
            # a frame area the call is given the address of holds its output from here on (1.4),
            # to the next frame address the code has taken, at most AREA_SPAN bytes
            for reg in INT:
                v = st.get(reg)
                if v and v[0] == "addr":
                    end = min([o for (tag, o) in (k3 for k3 in st if isinstance(k3, tuple) and len(k3) == 2
                                                  and k3[0] == "lea") if o > v[1]] + [v[1] + AREA_SPAN])
                    st[("out", v[1])] = (returned, reg, end, st.get("_gen", 0) + 1)
        for f in ("_cond", "_key", "_found", "_phi", "_cret", "_slot"):
            st.pop(f, None)                             # a call leaves the flags its own
        st.pop("rax", None)
        for reg in VOLATILE if t is None else self.clobbers(t):
            st.pop(reg, None)                           # what the callee may change is not kept
            st.pop(("live", reg), None)
        for k in [k for k in st if isinstance(k, tuple) and k[0] == "live" and isinstance(k[1], tuple)]:
            del st[k]                                   # a callee owns its stack parameters
        writes_xmm0 = t is None or not self.keeps_xmm0(t)
        if writes_xmm0:
            st.pop("xmm0", None)
        if returned is not None:                        # what the call returns (roadmap 1.4)
            if result is None:
                st["rax"] = ("ret", returned, "rax", (), 8)
            if writes_xmm0 and (result is None or (t is not None and result[0] != "xmm0")):
                # also beside what a direct call computes from one argument (in rax): a float it
                # returns (ceilf), which carries the argument as rax does, in the register it is in;
                # a call through a table does so only for the inline fetch's object
                k = result[1] if result is not None and is_arg(result[1]) and result[1][5] == (returned,) else None
                st["xmm0"] = ("arg", k[1], None, (), 16, (("xmm0", returned),)) if k else \
                    ("ret", returned, "xmm0", (), 16)
        st["_gen"] = st.get("_gen", 0) + 1                # a call: later writes are for later calls
        st.pop("_flags", None)
        if result is not None:
            if is_arg(result[1]):
                self.put(st, result[0], result[1])
            else:
                st[result[0]] = result[1]
        after = st.get("_stk")
        if before is not None and after is not None and len(after) != len(before):
            self.rebase(st, (len(after) - len(before)) * 0x10)   # the top moved under what is kept
        st.pop("_vmres", None)
        if vm is not None:
            st["_vmres"] = (st.get("rax"), vm)          # argslots: rax is the value's address
        self.forget(st, given)                          # the callee may have written those buffers

    def one_stack(self, finals):
        """The stack a body leaves when all its returns leave the same shape (the same arguments
        at the same places): a slot pushed differently on different paths is one slot, pushed by
        any of them. None for two shapes, or a stack lost."""
        if not finals or None in finals or len({tuple(isinstance(e, int) and e for e in f) for f in finals}) != 1:
            return None
        rows = sorted(finals, key=repr)
        out = []
        for entries in zip(*rows):
            if len(set(entries)) == 1:
                out.append(entries[0])
            else:                                       # one slot, pushed differently on each path
                alts = []
                for e in entries:
                    for r in self.records(e):
                        if r not in alts:
                            alts.append(r)
                out.append(self.pushed({"by": "paths", "alternatives": alts, "entries": sorted(set(entries), key=repr)}))
        return tuple(out)

    def entries_of(self, e) -> List:
        """The stack entries a slot stands for: its own, or each one a merge of paths took."""
        if isinstance(e, tuple) and e[0] == "t" and self.pushes[e[1]].get("by") == "paths":
            out = []
            for x in self.pushes[e[1]]["entries"]:
                out.extend(y for y in self.entries_of(x) if y not in out)
            return out
        return [e]

    def records(self, e) -> List[Dict]:
        """The push records a stack entry stands for (an entry merged from paths, several)."""
        if isinstance(e, int):
            return [{"by": "argument", "value": ("arg", e, None, (), 8, ())}]
        if isinstance(e, tuple) and e[0] == "t":
            rec = self.pushes[e[1]]
            return rec["alternatives"] if rec.get("by") == "paths" else [rec]
        return [{"by": None}]

    def pushed(self, record: Dict):
        """A slot pushed: its record, and the entry the modelled stack holds for it."""
        self.pushes.append(record)
        return ("t", len(self.pushes) - 1)

    def pushes_inside(self, b, t, st, stk, depth, count):
        """The stack a callee that pushes `count` slots (not a push helper) leaves, read by walking it
        with the caller's registers, so its pushes are recorded with the caller's values (the Create
        body pushes the object it makes). None when the walk cannot say, or takes a slot."""
        if depth >= self.max_depth:
            return None
        scratch = Res()
        st0 = {r: st[r] for r in INT + FLT if r in st}
        st0["_stk"] = stk
        got = self.walk(b, self.through_thunks(t), st0, None, depth + 1, scratch)
        one = self.one_stack(got) if not scratch.lost else None
        if one is None or len(one) != len(stk) + count or one[:len(stk)] != stk:
            return None
        return one

    @staticmethod
    def looked_in(v) -> Optional[str]:
        """The global whose value a record fetch (luaforms.record_fetch) is given as the category, None where it is given another."""
        return f"{v[1]:#x}" if v and v[0] == "gp" and v[2:] == ((), 0) else None

    @staticmethod
    def one_of(globals_: Set[Optional[str]]) -> Optional[str]:
        """The one every path gives, None for two or for one not known."""
        return next(iter(globals_)) if len(globals_) == 1 else None

    def push_record(self, t, st) -> Dict:
        """What a call that pushes one slot pushes: a push helper's value register, Lua type and C
        type (and, for an object push, the script class named in its string); another callee's
        push is only its own."""
        h = self.helper(t) or {}
        if h.get("kind") != "push" or not h.get("register"):
            # another callee's push: the strings it is given name what it reads (a global, a field);
            # a push helper whose value is made inside (lua_pushlstring interns it) gives its type
            names = [self.text_of(v) for v in (st.get(r) for r in INT[1:]) if v and v[0] in ("rip", "cstr")]
            out = {"by": f"{t:#x}"}
            if h.get("kind") == "push":
                out.update({k: h[k] for k in ("tag", "tags", "lua_type", "c_type") if h.get(k) is not None})
            if any(names):
                out["names"] = sorted({n for n in names if n})
            return out
        reg = h["register"]
        v = st.get(_norm(reg))
        out = {"by": f"{t:#x}", "lua_type": h.get("lua_type"), "tag": h.get("tag"), "tags": h.get("tags"),
               "c_type": h.get("c_type"), "form": h.get("form"),
               "value": narrow(v, h.get("register_width") or reg_size(reg)) if is_ret(v) else v,
               "width": h.get("register_width") or reg_size(reg)}
        name = st.get(_norm(h["class_name"])) if h.get("class_name") else None
        if name and name[0] == "rip":
            out["class"] = self.r.pe.cstr(name[1], 64)
        if h.get("c_type") == "const char*" and self.text_of(v):
            out["names"] = [self.text_of(v)]               # the text itself, where the image holds it
        return out

    def slot_store(self, insn, m, ops, st):
        """A store into the slot at the top, kept until the top rises over it: its tag (a dword at
        +0) or its value (+8), as an inlined push writes them."""
        if (m not in MOVES and m != "and") or len(ops) != 2 or ops[0].type != X86_OP_MEM or not ops[0].mem.base \
                or ops[0].mem.index:
            return
        bv = st.get(_norm(insn.reg_name(ops[0].mem.base)))
        if not (bv and bv[0] == "topv") or bv[1] + ops[0].mem.disp not in (0, 8):
            return
        slot = dict(st.get("_slot") or {})
        src = ops[1]
        if m == "and":                                  # and dword [top], 0: the tag is nil's
            if bv[1] + ops[0].mem.disp == 0 and src.type == X86_OP_IMM and src.imm == 0 and ops[0].size == 4:
                slot["tag"] = 0
                st["_slot"] = slot
            elif src.type == X86_OP_IMM and src.imm == 0:  # and dword [top + 8], 0: the value is 0
                slot["value"], slot["width"] = ("imm", 0), ops[0].size
                st["_slot"] = slot
            return
        if bv[1] + ops[0].mem.disp == 0:
            if ops[0].size != 4:
                return
            if src.type == X86_OP_IMM:
                c = src.imm
            else:                                       # mov dword [top], edi with edi = 1
                v = st.get(_norm(insn.reg_name(src.reg))) if src.type == X86_OP_REG else None
                c = v[1] if v and v[0] == "imm" else None
            if c is None:
                return
            slot["tag"] = c & 0xF
        else:
            v = st.get(_norm(insn.reg_name(src.reg))) if src.type == X86_OP_REG else \
                ("imm", src.imm) if src.type == X86_OP_IMM else None
            slot["value"] = narrow(v, ops[0].size) if is_ret(v) else v
            slot["width"] = ops[0].size
        st["_slot"] = slot

    def passed_results(self, st, target, got, known, res, fwd=frozenset()):
        """A call's result handed to another call: recorded as a use when the callee reads it, or
        could (no callee to read, and set for this call); `fwd`: the registers the callees read only
        by handing them to a call through a pointer (the use says so)."""
        if target is None:
            return
        gen = st.get("_gen", 0)
        for i, reg in enumerate(INT + FLT):
            v = st.get(reg)
            v = carried(v) if is_arg(v) else v          # an argument carried by a call's result is one
            if not is_ret(v):
                continue
            reads = any(reg in g for g in known) or ((not got or len(known) < len(got))
                                                     and st.get(("gen", reg)) == gen)
            if reads:
                res.ret_uses[(v[1], v[2])].add((("passed", target, i % 4 + 1, reg in fwd), v[4], v[3]))

    def binding(self, b):
        res = Res()
        self.start_walk()
        nargs = b.args
        if nargs is None:
            return {"lua_args": None, "args": {}, "lost": ["the argument count is unknown"]}
        finals = self.walk(b, b.handler, entry_state(nargs),
                           self.self_site(b), 0, res)
        self.finish_walk(res)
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
                if k in res.categories:
                    s["category"] = self.one_of(res.categories[k])
            args[k] = s
        return {"lua_args": nargs, "self_arg": res.self_arg, "args": args, "flows": res.flows,
                "lost": sorted(res.lost), "premise": sorted(res.premise), "moved": moved,
                "moved_unknown": sorted(res.unknown) if moved is None else [],
                "results": self.results(finals, b.results), "ret_uses": dict(res.ret_uses),
                "pushed": list(self.pushes),          # every push the walk saw, kept or dropped later
                "handed": sorted(res.handed, key=lambda h: (h[0], h[1], h[2], tuple(str(x) for x in h[3]), h[4]))}

    def results(self, finals, count):
        """What each of the handler's results is: the slots left on top at its returns, each the
        record of the push that made it (an argument left there is itself). None: a stack lost."""
        if count is None or not finals or None in finals:
            return None
        out: List[List[Dict]] = [[] for _ in range(count)]
        for f in finals:
            if len(f) < count:
                return None
            for i, e in enumerate(f[len(f) - count:]):
                for rec in self.records(e):
                    if rec not in out[i]:
                        out[i].append(rec)
        return out
