# SPDX-License-Identifier: MIT
"""How far a function moves the Lua stack top, across the calls it makes (roadmap 1.2, part 2).

A helper's effect on the stack is often made in its callees. This module
computes, for a function and the register its Lua state arrives in, the set
of net top moves (in slots) over the paths that return.

MEASURED on Steam and GOG 1.21 (2026-12-15); docs/lua-internals.md has the
whole map with both builds' addresses:

- MSVC writes `int3` after a call it knows does not return, and the error
  chain ends in one: luaD_throw throws a C++ exception (`call; int3`) while
  a protected call is under way, and otherwise jumps to the panic report,
  which ends in `int3` with no path to its return.
- Lua C API entry points compare their index argument with the registry
  pseudo-index -10000 (`mov eax, 0xFFFFD8F0 ... cmp edx, eax`) in their
  first block.
- The stack guard. Every handler (through its argument check) and many
  helpers build a guard frame on their own stack: [frame + 8] = L,
  [frame + 0] = n = (top - base) / 16, [frame + 4] = n - args + results.
  Its destructor pops, or pushes nils, until the count is [frame + 4],
  unless the state's status at +0xBC is 0xFFFFFE0C, which luaD_throw writes
  (the only `mov` of that value there in the exe). So from a guard's
  construction to its destruction, the top moves by exactly results - args.
- The GC hook. Both ways into the collector first call the function pointer
  at +0x128 of the GC state, when one is set, with the userdata at +0x50
  (the main Lua state), and skip the collection when it returns non-zero.
  The state constructor sets it from its settings, whose default is null,
  and the game's state creator keeps that default.
- The allocator is the function pointer at +0 of the global state, called
  as frealloc(ud, block, osize, nsize) without the Lua state.

RULES

- A path ends at `ret` (it returns), and at `int3`, `ud2`, __fastfail or a
  call to a raiser (it does not). A function whose every path ends without
  `ret` is a raiser. A call this module cannot follow, or one past DEPTH,
  is taken to return: that only ever keeps a path.
- Top moves are absolute offsets from the top at entry, so a callee's
  change is right however the caller re-reads the top afterwards.
- A call that is not given the Lua state in rcx, rdx, r8 or r9 does not
  move the top. One that is given it moves the top by the callee's effect.
  __security_check_cookie never touches the Lua state (a stale copy of it
  may sit in rdx).
- An indirect jmp through a field with no index register (a stored function
  pointer, as the allocator is called) is a tail call; any other indirect
  jmp may be a switch, and leaves the effect unknown.
- A thunk (`jmp target` as the first instruction) has its target's effect.
- A guard: a call to the guard constructor with a frame address and
  immediate (args, results) records the target top; a call to the guard
  destructor on that frame sets the top to it. Between the two, a call this
  module cannot determine makes the top unknown rather than the whole
  effect, since the destructor will set it.
- PREMISE: inside a Lua C API entry point, a call given a stack-frame result
  buffer in rcx and the Lua state in rdx (the VM's table access, as in
  lua_gettable) leaves the top where it found it. It can reach the call
  routine, and so run any code, which no walk can bound. Every other call
  is followed. (First written for every call inside an entry; lua_getfield
  disproved that.)
- PREMISE: the GC hook (a call through +0x128 of a structure, given +0x50
  of the same structure) leaves the top alone. In the game's own state no
  hook is set, so the call is never made; another state could set one.

The handler control (`handler_control`) tests these rules and the premises on
every handler, without applying the handler's own guard: what the handler's
own code does must equal its declared results minus its arguments.

Anything else that is not determined (a store to the top that is not
relative to it, a loop that moves the top, a walk past MAX_INSNS) makes the
effect unknown (None).
"""

from __future__ import annotations

from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .flowgraph import null_store
from .vtables import _norm
from .vtables import mnemonic as _mn

TOP = 0x48                   # lua_State: the stack top
BASE = 0x50                  # lua_State: the current function's base
STATUS = 0xBC                # lua_State: the status luaD_throw sets
ERROR_STATUS = 0xFFFFFE0C    # -500: the error status
GUARD_L, GUARD_TARGET = 8, 4  # guard frame: the Lua state, the count expected at exit
GC_HOOK, GC_HOOK_UD = 0x128, 0x50  # GC state: the hook and its userdata
SLOT = 0x10
DEPTH = 14                   # where the search saturates: 14 and 16 give the same answers
MAX_INSNS = 6000
MAX_STATES = 4               # distinct states allowed at one block before the effect is unknown
_ARGS = ("rcx", "rdx", "r8", "r9")
L = ("L",)
REGISTRY_INDEX = 0xFFFFD8F0  # -10000


def _ends_path(insn) -> bool:
    """No path goes on: a trap, __fastfail (int 0x29), or a store to the null page (a crash the
    engine's fatal-error report makes on purpose)."""
    m = _mn(insn)
    return m in ("int3", "ud2", "hlt") or (insn.mnemonic == "int" and insn.op_str == "0x29") or null_store(insn)


class StackEffects:
    """Stack effects over a HelperReader's decoder (its blocks know `bnd` and __fastfail)."""

    def __init__(self, hr):
        self.hr = hr
        self.base = hr.base
        self.entries = hr.r.entries
        # Both caches are keyed by the remaining depth, and every recursive query lowers it:
        # an answer is a function of its key alone (one cut off by DEPTH is conservative and
        # belongs to that depth), so no query can meet itself and no result depends on the
        # order of queries.
        self._raises: Dict[Tuple[int, int], bool] = {}
        self._effects: Dict[tuple, Optional[FrozenSet[int]]] = {}
        self._ctor: Dict[int, bool] = {}
        self._dtor: Dict[int, bool] = {}

    # -- boundaries ------------------------------------------------------------
    def _target(self, insn) -> Optional[int]:
        ops = insn.operands
        return ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None

    def thunk(self, fn: int) -> Optional[int]:
        """The target of a function whose first instruction is a direct `jmp`."""
        ins = self.hr._block(fn)
        if ins and _mn(ins[0]) == "jmp":
            return self._target(ins[0])
        return None

    def is_api(self, fn: int) -> bool:
        """A Lua C API entry: `mov eax, 0xFFFFD8F0`, then `cmp edx, eax`, in its first block."""
        seen = False
        for insn in self.hr._block(fn):
            ops = insn.operands
            if (_mn(insn) == "mov" and len(ops) == 2 and ops[0].type == X86_OP_REG
                    and insn.reg_name(ops[0].reg) == "eax" and ops[1].type == X86_OP_IMM
                    and ops[1].imm & 0xFFFFFFFF == REGISTRY_INDEX):
                seen = True
            elif (seen and _mn(insn) == "cmp" and len(ops) == 2 and ops[0].type == X86_OP_REG
                  and ops[1].type == X86_OP_REG and insn.reg_name(ops[0].reg) == "edx"
                  and insn.reg_name(ops[1].reg) == "eax"):
                return True
        return False

    def raises(self, fn: int, depth: int = DEPTH) -> bool:
        """True when no path of fn reaches `ret` (it always raises or traps)."""
        if depth < 0:
            return False                         # past DEPTH: taken to return
        if (fn, depth) in self._raises:
            return self._raises[(fn, depth)]
        work, seen, n = [fn], set(), 0
        returns = False
        while work and not returns:
            start = work.pop()
            if start in seen:
                continue
            seen.add(start)
            for insn in self.hr._block(start):
                n += 1
                if n > MAX_INSNS:
                    returns = True
                    break
                m = _mn(insn)
                if m == "ret":
                    returns = True
                    break
                if _ends_path(insn):
                    break
                t = self._target(insn) if (m == "call" or m.startswith("j")) else None
                if m == "call":
                    if t is not None and t != fn and self.raises(t, depth - 1):
                        break
                    continue
                if m == "jmp":
                    if t is None:
                        returns = True               # an indirect jump: assume it returns
                    elif t in self.entries and t != fn:
                        if not self.raises(t, depth - 1):
                            returns = True           # a tail call that returns
                    else:
                        work.append(t)
                    break
                if m.startswith("j"):
                    if t is not None:
                        work.append(t)
                    work.append(insn.address - self.base + insn.size)
                    break
        self._raises[(fn, depth)] = not returns
        return not returns

    # -- the stack guard ---------------------------------------------------------
    def _fallthrough(self, fn: int, limit: int = 48) -> list:
        """Instructions along the path from fn that takes no conditional jump."""
        out, pos = [], fn
        while len(out) < limit:
            blk = self.hr._block(pos)
            if not blk:
                break
            out.extend(blk)
            last = blk[-1]
            if _mn(last) in ("ret", "jmp") or _ends_path(last):
                break
            pos = last.address - self.base + last.size
        return out[:limit]

    def is_guard_ctor(self, fn: int) -> bool:
        """Stores L at [frame + 8] and ((top - base) >> 4) - r8d + r9d at [frame + 4].

        The frame arrives in rcx, the Lua state in rdx. Values are followed
        through register copies and through the frame's own memory.
        """
        if fn in self._ctor:
            return self._ctor[fn]
        v: Dict[str, str] = {"rcx": "F", "rdx": "L", "r8": "A", "r9": "R"}
        mem: Dict[int, str] = {}
        got_l = got_target = False
        for insn in self._fallthrough(fn):
            m, ops = _mn(insn), insn.operands
            if len(ops) != 2 or m in ("cmp", "test"):
                continue                                   # compares write no register
            a, b = ops
            if (a.type == X86_OP_MEM and a.mem.index == 0 and a.mem.base
                    and v.get(_norm(insn.reg_name(a.mem.base))) == "F"):
                src = v.get(_norm(insn.reg_name(b.reg))) if b.type == X86_OP_REG else None
                if m == "mov" and a.mem.disp == GUARD_L and a.size == 8 and src == "L":
                    got_l = True
                if m == "mov" and a.mem.disp == GUARD_TARGET and a.size == 4 and src == "N-A+R":
                    got_target = True
                if m == "mov" and src is not None:
                    mem[a.mem.disp] = src
                continue
            if a.type != X86_OP_REG:
                continue
            dst = _norm(insn.reg_name(a.reg))
            if b.type == X86_OP_REG:
                s = v.get(_norm(insn.reg_name(b.reg)))
                if m == "mov":
                    v[dst] = s
                elif m == "sub" and v.get(dst) == "N" and s == "A":
                    v[dst] = "N-A"
                elif m == "add" and v.get(dst) == "N-A" and s == "R":
                    v[dst] = "N-A+R"
                else:
                    v.pop(dst, None)
            elif b.type == X86_OP_MEM and b.mem.index == 0 and b.mem.base:
                base = v.get(_norm(insn.reg_name(b.mem.base)))
                if m == "mov" and base == "L" and b.mem.disp == TOP:
                    v[dst] = "TOP"
                elif m == "sub" and base == "L" and b.mem.disp == BASE and v.get(dst) == "TOP":
                    v[dst] = "DIFF"
                elif m == "mov" and base == "F" and b.mem.disp in mem:
                    v[dst] = mem[b.mem.disp]
                else:
                    v.pop(dst, None)
            elif b.type == X86_OP_IMM and m == "sar" and b.imm == 4 and v.get(dst) == "DIFF":
                v[dst] = "N"
            else:
                v.pop(dst, None)
        self._ctor[fn] = got_l and got_target
        return self._ctor[fn]

    def is_guard_dtor(self, fn: int) -> bool:
        """Loads L from [frame + 8], compares the status at +0xBC with 0xFFFFFE0C, writes the top."""
        if fn in self._dtor:
            return self._dtor[fn]
        lregs: Set[str] = set()
        status = top_write = False
        work, seen = [fn], set()
        while work and len(seen) < 8:
            start = work.pop()
            if start in seen:
                continue
            seen.add(start)
            for insn in self.hr._block(start):
                m, ops = _mn(insn), insn.operands
                if len(ops) == 2:
                    a, b = ops
                    if (m == "mov" and a.type == X86_OP_REG and b.type == X86_OP_MEM and b.mem.base
                            and b.mem.index == 0 and b.mem.disp == GUARD_L and b.size == 8):
                        lregs.add(_norm(insn.reg_name(a.reg)))
                    if (m == "cmp" and a.type == X86_OP_MEM and a.mem.base and a.mem.disp == STATUS
                            and _norm(insn.reg_name(a.mem.base)) in lregs and b.type == X86_OP_IMM
                            and b.imm & 0xFFFFFFFF == ERROR_STATUS):
                        status = True
                    if (a.type == X86_OP_MEM and a.mem.base and a.mem.disp == TOP and m in ("add", "sub", "mov")
                            and _norm(insn.reg_name(a.mem.base)) in lregs):
                        top_write = True
                if m.startswith("j") and ops and ops[0].type == X86_OP_IMM:
                    t = ops[0].imm - self.base
                    if t not in self.entries:
                        work.append(t)
                    if m != "jmp":
                        work.append(insn.address - self.base + insn.size)
        self._dtor[fn] = status and top_write
        return self._dtor[fn]

    # -- effects -----------------------------------------------------------------
    def effect(self, fn: int, lreg: str = "rcx", depth: int = DEPTH, api_body: bool = False,
               own_guards: bool = True) -> Optional[FrozenSet[int]]:
        """Net top moves, in slots, over fn's returning paths; None when not determined.

        own_guards=False ignores the guards fn itself builds (the handler control's view).
        """
        if depth < 0:
            return None                          # past DEPTH: unknown
        key = (fn, lreg, depth, api_body, own_guards)
        if key in self._effects:
            return self._effects[key]
        t = self.thunk(fn)
        if t is not None and t != fn:
            out = self.effect(t, lreg, depth - 1, api_body or self.is_api(t), own_guards)
        else:
            out = self._walk(fn, lreg, depth, api_body, own_guards)
        self._effects[key] = out
        return out

    def _callee(self, t: Optional[int], args: Dict[str, Optional[tuple]], depth: int,
                api_body: bool, pointer: Optional[tuple] = None) -> Optional[FrozenSet[int]]:
        """The top moves of one call, in bytes: frozenset() when it does not return.

        `pointer` is the value of the register an indirect call goes through.
        """
        lreg = next((r for r in _ARGS if args.get(r) == L), None)
        if t is not None and self.raises(t):    # a property of t alone: always a full budget
            return frozenset()
        if t is not None and self.hr.cookie_check(t):
            return frozenset({0})                         # never touches the Lua state
        rcx = args.get("rcx")
        if (t is None and pointer is not None and pointer[0] == "field" and pointer[2] == GC_HOOK
                and rcx is not None and rcx[0] == "field" and rcx[2] == GC_HOOK_UD
                and rcx[1] == pointer[1]):
            return frozenset({0})                         # PREMISE: the GC hook
        if lreg is None:
            return frozenset({0})
        if api_body and lreg == "rdx" and rcx is not None and rcx[0] == "frame":
            return frozenset({0})                         # PREMISE: the VM's table access
        if t is None:
            return None                                   # an indirect call given the Lua state
        sub = self.effect(t, lreg, depth - 1, self.is_api(t), True)
        return None if sub is None else frozenset(s * SLOT for s in sub)

    def _pointer_jump(self, insn, st: Dict) -> bool:
        """An indirect jmp through a function pointer read from a field (no index register).

        A switch's jump table is indexed; a tail call through a stored pointer is not.
        """
        ops = insn.operands
        if not ops:
            return False
        o = ops[0]
        if o.type == X86_OP_MEM:
            return o.mem.index == 0 and o.mem.base != 0 and _norm(insn.reg_name(o.mem.base)) != "rip"
        if o.type == X86_OP_REG:
            v = st.get(_norm(insn.reg_name(o.reg)))
            return bool(v) and v[0] == "field"
        return False

    def _walk(self, fn: int, lreg: str, depth: int, api_body: bool,
              own_guards: bool) -> Optional[FrozenSet[int]]:
        entry: Dict[str, Optional[tuple]] = {r: ("arg", r) for r in _ARGS}
        entry[lreg] = L
        # a path: (block, registers, top offset or None, rsp offset or None, open guards)
        work: List[tuple] = [(fn, entry, 0, 0, ())]
        states: Dict[int, Set[tuple]] = {}
        results: Set[Optional[int]] = set()
        n = 0
        while work:
            start, st, d, rsp, guards = work.pop()
            seen = states.setdefault(start, set())
            if (d, guards) in seen:
                continue
            seen.add((d, guards))
            if len(seen) > MAX_STATES:
                return None                                 # a loop that moves the top
            st = dict(st)
            for insn in self.hr._block(start):
                n += 1
                if n > MAX_INSNS:
                    return None
                m, ops = _mn(insn), insn.operands
                if m == "ret":
                    results.add(d)
                    break
                if _ends_path(insn):
                    break
                if m in ("call", "jmp"):
                    t = self._target(insn)
                    tail = m == "jmp"
                    if tail and t is not None and (t not in self.entries or t == fn):
                        work.append((t, st, d, rsp, guards))  # a jump inside the function
                        break
                    if tail and t is None and not self._pointer_jump(insn, st):
                        return None                         # an indirect jump that may be a switch
                    args = {r: st.get(r) for r in _ARGS}
                    rcx = args.get("rcx")
                    if own_guards and not tail and t is not None and rcx is not None and rcx[0] == "frame":
                        if self.is_guard_ctor(t):
                            a, r = args.get("r8"), args.get("r9")
                            target = (d + (r[1] - a[1]) * SLOT
                                      if d is not None and a and r and a[0] == "imm" and r[0] == "imm"
                                      else None)
                            guards = tuple(g for g in guards if g[0] != rcx[1]) + ((rcx[1], target),)
                            st.pop("rax", None)
                            continue
                        if self.is_guard_dtor(t):
                            match = [g[1] for g in guards if g[0] == rcx[1]]
                            d = match[0] if match else None
                            guards = tuple(g for g in guards if g[0] != rcx[1])
                            st.pop("rax", None)
                            continue
                    pointer = None
                    if t is None and ops and ops[0].type == X86_OP_REG:
                        pointer = st.get(_norm(insn.reg_name(ops[0].reg)))
                    moves = self._callee(t, args, depth, api_body, pointer)
                    if moves is None:
                        if not guards:
                            return None
                        moves = frozenset({0})
                        d = None                            # unknown until a guard's destructor
                    if tail:
                        results.update(d + mv if d is not None else None for mv in moves)
                        break
                    if not moves:
                        break                               # the callee raises
                    st.pop("rax", None)
                    if d is not None:
                        for mv in sorted(moves)[1:]:
                            work.append((insn.address - self.base + insn.size, dict(st), d + mv, rsp, guards))
                        d += min(moves)
                    continue
                if m.startswith("j"):
                    tgt = self._target(insn)
                    if tgt is not None:
                        work.append((tgt, st, d, rsp, guards))
                    work.append((insn.address - self.base + insn.size, st, d, rsp, guards))
                    break
                got = self._data(insn, st, d, rsp)
                if got is False:
                    if not guards:
                        return None
                    d = None                                # a store this module cannot read
                    continue
                d, rsp = got
        if None in results or any(r % SLOT for r in results):
            return None
        return frozenset(r // SLOT for r in results)

    def _data(self, insn, st: Dict, d: Optional[int], rsp: Optional[int]):
        """Apply one data instruction: (top offset, rsp offset), or False for an unreadable store."""
        m, ops = _mn(insn), insn.operands
        # the stack pointer, as an offset from its value at entry
        if m == "push":
            return d, (rsp - 8 if rsp is not None else None)
        if m == "pop":
            if ops and ops[0].type == X86_OP_REG:
                st.pop(_norm(insn.reg_name(ops[0].reg)), None)
            return d, (rsp + 8 if rsp is not None else None)
        if ops and ops[0].type == X86_OP_REG and _norm(insn.reg_name(ops[0].reg)) == "rsp":
            if m in ("sub", "add") and len(ops) == 2 and ops[1].type == X86_OP_IMM and rsp is not None:
                return d, rsp + (ops[1].imm if m == "add" else -ops[1].imm)
            if m in ("mov", "lea") and len(ops) == 2:
                v = self._frame_of(insn, ops[1], st, rsp)
                return d, (v[1] if v and v[0] == "frame" else None)
            return d, None
        mem = [o for o in ops if o.type == X86_OP_MEM]
        mop = mem[0] if mem else None
        mbase = self._base_value(insn, mop, st, rsp) if mop is not None else None
        on_top = (mop is not None and mbase == L and mop.mem.disp == TOP and mop.mem.index == 0)
        if on_top and ops[0].type == X86_OP_MEM:             # a write to the top
            if m in ("add", "sub") and len(ops) == 2 and ops[1].type == X86_OP_IMM:
                return (d + (ops[1].imm if m == "add" else -ops[1].imm) if d is not None else None), rsp
            if m == "mov" and len(ops) == 2 and ops[1].type == X86_OP_REG:
                v = st.get(_norm(insn.reg_name(ops[1].reg)))
                if v and v[0] == "top":
                    return v[1], rsp                       # absolute: the offset the value was read at
            return False
        if not ops or ops[0].type != X86_OP_REG:
            return d, rsp
        dst = _norm(insn.reg_name(ops[0].reg))
        src = ops[1] if len(ops) > 1 else None
        val: Optional[tuple] = None
        if m == "lea" and mop is not None and mop.mem.index == 0 and isinstance(mbase, tuple):
            if mbase[0] == "frame" and mbase[1] is not None:
                val = ("frame", mbase[1] + mop.mem.disp)   # an address in a frame on the stack
            elif mbase[0] == "top":
                val = ("top", mbase[1] + mop.mem.disp if mbase[1] is not None else None)
            elif mbase[0] == "imm" and ops[0].size in (4, 8):
                val = ("imm", mbase[1] + mop.mem.disp)
        elif m == "mov" and src is not None:
            if src.type == X86_OP_REG:
                name = _norm(insn.reg_name(src.reg))
                val = ("frame", rsp) if (name == "rsp" and rsp is not None) else st.get(name)
            elif src.type == X86_OP_IMM:
                val = ("imm", src.imm)
            elif on_top and ops[0].size == 8:
                val = ("top", d)
            elif (mop is not None and mop.mem.index == 0 and ops[0].size == 8
                  and mbase is not None and mbase != L):
                val = ("field", mbase, mop.mem.disp)        # a value read from a structure
        elif m == "xor" and src is not None and src.type == X86_OP_REG and src.reg == ops[0].reg:
            val = ("imm", 0)
        elif m in ("add", "sub") and src is not None and src.type == X86_OP_IMM:
            cur = st.get(dst)
            if cur and cur[0] == "top" and ops[0].size == 8:
                val = ("top", (cur[1] + (src.imm if m == "add" else -src.imm)) if cur[1] is not None else None)
        if val is None:
            try:
                _r, written = insn.regs_access()
            except Exception:  # noqa: BLE001
                written = (ops[0].reg,)
            for r in written:
                name = _norm(insn.reg_name(r))
                if name != "rsp":
                    st.pop(name, None)
        else:
            st[dst] = val
        return d, rsp

    def _base_value(self, insn, mop, st: Dict, rsp: Optional[int]) -> Optional[tuple]:
        if not mop.mem.base:
            return None
        name = _norm(insn.reg_name(mop.mem.base))
        if name == "rsp":
            return ("frame", rsp) if rsp is not None else None
        return st.get(name)

    def _frame_of(self, insn, op, st: Dict, rsp: Optional[int]) -> Optional[tuple]:
        if op.type == X86_OP_REG:
            return st.get(_norm(insn.reg_name(op.reg)))
        if op.type == X86_OP_MEM and op.mem.index == 0:
            base = self._base_value(insn, op, st, rsp)
            if base and base[0] == "frame" and base[1] is not None:
                return ("frame", base[1] + op.mem.disp)
        return None


def handler_control(se: StackEffects, bindings: List[Dict]) -> Dict:
    """Every handler whose effect is determined must move the top by results - arguments.

    The handler's own guard is not applied (it would make the check true by
    construction); the guards of the helpers it calls are.
    """
    checked, unknown, never, bad = 0, 0, [], []
    for b in bindings:
        if b["lua_args"] is None or b["lua_results"] is None:
            continue
        e = se.effect(int(b["handler"], 16), own_guards=False)
        if e is None:
            unknown += 1
            continue
        if not e:                                # no path returns: it raises or crashes on every one
            never.append(f"{b['class']}:{b['member']}")
            continue
        checked += 1
        want = b["lua_results"] - b["lua_args"]
        if e != frozenset({want}):
            bad.append(f"{b['class']}:{b['member']} moves {sorted(e)}, declares {want}")
    return {"checked": checked, "unknown": unknown, "never_return": never, "mismatched": bad}
