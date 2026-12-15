# SPDX-License-Identifier: MIT
"""How far a function moves the Lua stack top, across the calls it makes (roadmap 1.2, part 2).

A helper's effect on the stack is often made in its callees: the struct
fetch reads a table through lua_gettable and pops it two calls down. This
module computes, for a function and the register its Lua state arrives in,
the set of net top moves (in slots) over the paths that return.

MEASURED on Steam and GOG 1.21 (2026-12-15):

- MSVC writes `int3` after a call it knows does not return, and the error
  chain ends in one: luaD_throw throws a C++ exception (`call; int3`) or
  calls the panic function, which ends in `int3` (__debugbreak) with no
  path to its return.
- Lua C API entry points compare their index argument with the registry
  pseudo-index -10000 (`mov eax, 0xFFFFD8F0 ... cmp edx, eax`) in their
  first block (lua_gettable, lua_toboolean, the type predicates).

RULES

- A path ends at `ret` (it returns), and at `int3`, `ud2`, __fastfail or a
  call to a raiser (it does not). A function whose every path ends without
  `ret` is a raiser. A call or tail call this module cannot follow, or one
  past DEPTH, is taken to return: that only ever keeps a path.
- Top moves are tracked as absolute offsets from the top at entry, so a
  callee's change is right however the caller re-reads the top afterwards.
- A call that is not given the Lua state in rcx, rdx, r8 or r9 does not
  move the top. One that is given it moves the top by the callee's effect.
- A thunk (`jmp target` as the first instruction) has its target's effect.
- PREMISE: inside a Lua C API entry point, a call given a stack-frame
  result buffer in rcx and the Lua state in rdx (the VM's table access, as
  in lua_gettable) leaves the top where it found it. Every other call is
  followed. The premise was first written for every call inside an entry;
  lua_getfield (0x4081E4) disproves that: its own call 0x4082D8 pushes the
  key. The handler control in `handler_control` tests the premise against
  every handler: a handler's effect must equal its declared results minus
  its arguments.

Anything else that is not determined (a store to the top that is not
relative to it, an indirect call given the Lua state, a loop that moves the
top, a walk past MAX_INSNS) makes the effect unknown (None).
"""

from __future__ import annotations

from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .vtables import _norm
from .vtables import mnemonic as _mn

TOP = 0x48
SLOT = 0x10
DEPTH = 6
MAX_INSNS = 6000
MAX_STATES = 4            # distinct top offsets allowed at one block before the effect is unknown
_ARGS = ("rcx", "rdx", "r8", "r9")
L = ("L",)
REGISTRY_INDEX = 0xFFFFD8F0  # -10000


def _ends_path(insn) -> bool:
    m = _mn(insn)
    return m in ("int3", "ud2", "hlt") or (insn.mnemonic == "int" and insn.op_str == "0x29")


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
        self._effects: Dict[Tuple[int, str, int, bool], Optional[FrozenSet[int]]] = {}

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

    # -- effects -----------------------------------------------------------------
    def effect(self, fn: int, lreg: str = "rcx", depth: int = DEPTH,
               api_body: bool = False) -> Optional[FrozenSet[int]]:
        """Net top moves, in slots, over fn's returning paths; None when not determined."""
        if depth < 0:
            return None                          # past DEPTH: unknown
        key = (fn, lreg, depth, api_body)
        if key in self._effects:
            return self._effects[key]
        t = self.thunk(fn)
        if t is not None and t != fn:
            out = self.effect(t, lreg, depth - 1, api_body or self.is_api(t))
        else:
            out = self._walk(fn, lreg, depth, api_body)
        self._effects[key] = out
        return out

    def _callee(self, t: Optional[int], args: Dict[str, Optional[tuple]], depth: int,
                api_body: bool) -> Optional[FrozenSet[int]]:
        """The top moves of one call, in bytes: frozenset() when it does not return."""
        lreg = next((r for r in _ARGS if args.get(r) == L), None)
        if t is not None and self.raises(t):    # a property of t alone: always a full budget
            return frozenset()
        if lreg is None:
            return frozenset({0})
        rcx = args.get("rcx")
        if api_body and lreg == "rdx" and rcx is not None and rcx[0] == "frame":
            return frozenset({0})                         # PREMISE: the VM's table access
        if t is None:
            return None                                   # an indirect call given the Lua state
        sub = self.effect(t, lreg, depth - 1, api_body=self.is_api(t))
        return None if sub is None else frozenset(s * SLOT for s in sub)

    def _walk(self, fn: int, lreg: str, depth: int, api_body: bool) -> Optional[FrozenSet[int]]:
        entry: Dict[str, Optional[tuple]] = {lreg: L}
        work: List[Tuple[int, Dict, int]] = [(fn, entry, 0)]
        states: Dict[int, Set[int]] = {}
        results: Set[int] = set()
        n = 0
        while work:
            start, st, d = work.pop()
            seen = states.setdefault(start, set())
            if d in seen:
                continue
            seen.add(d)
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
                        work.append((t, st, d))             # a jump inside the function
                        break
                    if tail and t is None:
                        return None                         # an indirect jump: not followed
                    args = {r: st.get(r) for r in _ARGS}
                    moves = self._callee(t, args, depth, api_body)
                    if moves is None:
                        return None
                    if tail:
                        results.update(d + mv for mv in moves)
                        break
                    if not moves:
                        break                               # the callee raises
                    st.pop("rax", None)
                    if len(moves) > 1:
                        for mv in sorted(moves)[1:]:
                            work.append((insn.address - self.base + insn.size, dict(st), d + mv))
                    d += min(moves)
                    continue
                if m.startswith("j"):
                    tgt = self._target(insn)
                    if tgt is not None:
                        work.append((tgt, st, d))
                    work.append((insn.address - self.base + insn.size, st, d))
                    break
                got = self._data(insn, st, d)
                if got is False:
                    return None
                d = got
        if any(r % SLOT for r in results):
            return None
        return frozenset(r // SLOT for r in results)

    def _data(self, insn, st: Dict, d: int):
        """Apply one data instruction; returns the new top offset, or False when unknown."""
        m, ops = _mn(insn), insn.operands
        mem = [o for o in ops if o.type == X86_OP_MEM]
        mop = mem[0] if mem else None
        mbase = st.get(_norm(insn.reg_name(mop.mem.base))) if mop is not None and mop.mem.base else None
        on_top = (mop is not None and mbase == L and mop.mem.disp == TOP and mop.mem.index == 0)
        if on_top and ops[0].type == X86_OP_MEM:             # a write to the top
            if m in ("add", "sub") and len(ops) == 2 and ops[1].type == X86_OP_IMM:
                return d + (ops[1].imm if m == "add" else -ops[1].imm)
            if m == "mov" and len(ops) == 2 and ops[1].type == X86_OP_REG:
                v = st.get(_norm(insn.reg_name(ops[1].reg)))
                return v[1] if v and v[0] == "top" else False
            return False
        if not ops or ops[0].type != X86_OP_REG:
            return d
        dst = _norm(insn.reg_name(ops[0].reg))
        if (m == "lea" and mop is not None and mop.mem.base and mop.mem.index == 0
                and _norm(insn.reg_name(mop.mem.base)) in ("rsp", "rbp")):
            st[dst] = ("frame", mop.mem.disp)                 # an address in the caller's frame
            return d
        src = ops[1] if len(ops) > 1 else None
        val: Optional[tuple] = None
        if m == "mov" and src is not None and ops[0].size == 8:
            if src.type == X86_OP_REG:
                val = st.get(_norm(insn.reg_name(src.reg)))
            elif on_top:
                val = ("top", d)
        elif m == "lea" and src is not None and src.type == X86_OP_MEM and src.mem.index == 0 \
                and isinstance(mbase, tuple) and mbase[0] == "top":
            val = ("top", mbase[1] + src.mem.disp)
        elif m in ("add", "sub") and src is not None and src.type == X86_OP_IMM:
            cur = st.get(dst)
            if cur and cur[0] == "top" and ops[0].size == 8:
                val = ("top", cur[1] + (src.imm if m == "add" else -src.imm))
        if val is None:
            try:
                _r, written = insn.regs_access()
            except Exception:  # noqa: BLE001
                written = (ops[0].reg,)
            for r in written:
                st.pop(_norm(insn.reg_name(r)), None)
        else:
            st[dst] = val
        return d


def handler_control(se: StackEffects, bindings: List[Dict]) -> Dict:
    """Every handler whose effect is determined must move the top by results - arguments."""
    checked, unknown, bad = 0, 0, []
    for b in bindings:
        if b["lua_args"] is None or b["lua_results"] is None:
            continue
        e = se.effect(int(b["handler"], 16))
        if e is None or not e:
            unknown += 1
            continue
        checked += 1
        want = b["lua_results"] - b["lua_args"]
        if e != frozenset({want}):
            bad.append(f"{b['class']}:{b['member']} moves {sorted(e)}, declares {want}")
    return {"checked": checked, "unknown": unknown, "mismatched": bad}
