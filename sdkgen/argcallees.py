# SPDX-License-Identifier: MIT
"""What a callee is, for the argument walk (sdkgen/argflow.py): the parameters it reads, how it
moves the Lua stack and whether it returns, what it returns, and the implementations a table's
slot may hold."""

from __future__ import annotations

from typing import Dict, Optional, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from . import luahelpers as lh
from .argvalues import INT, MOVES, PARAM_REGS, VOLATILE, ZEROING, reg_size
from .bindings import L_STATE
from .luastack import DEPTH
from .vtables import _norm, mnemonic

# instructions param_reads reads in one function at most. Its walk takes a block again only when
# fewer of the registers it tracks (the eight parameter registers, and rax after a call) are
# written on every path into it: at most ten times, so a function of up to 2,000 instructions is
# read whole.
READS_BUDGET = 20000
# the home slots: the 32 bytes above the return address ([rsp + 8] .. [rsp + 0x20] at entry) the caller
# leaves for the four register parameters. MSVC saves a parameter there to read it back later, and
# a variadic function saves rdx, r8 and r9 at entry whatever it is passed (the fatal-error report
# 0x819104 saves them, then crashes): a register saved there is read only where its slot is.
HOME_SLOTS = (0x8, 0x10, 0x18, 0x20)


class Callees:
    """Facts about callees (a mixin of ArgFlow: `self.r`, `self.H`, `self.hr`, `self.se`, `self.fg`,
    `self.go` and `self.classes` are its own)."""

    def param_reads(self, fn, depth=2):
        """What fn reads before writing it: the parameter registers (rcx, rdx, r8, r9, xmm0-3) by
        name, the stack parameters by position (5, 6, ...); a call or tail jump passes on its
        callee's. None when fn cannot be read. The registers it only hands to a call through a
        pointer (unwritten there) are among them, and also kept apart: forwarded().

        A register is read before it is written on some path exactly when it is read where not
        every path into that point has written it: each block is walked with the registers every
        path into it has written (their intersection), again only when that shrinks, so branches
        one after another cost one pass each, not one per combination.

        A register stored unwritten into a home slot (HOME_SLOTS) through rsp is read only if that
        slot is: read through rsp, or reached by an address taken in the home area (va_start: the
        slots at and above it), or by a tail jump (the callee's home slots are fn's). PREMISE: a
        copy of rsp (`mov r, rsp`) or a frame register (rbp, r11) built from it may reach any slot,
        so fn has one, every register saved counts; an address below the return address (a
        local's) reaches none, the return address lies between."""
        key = (fn, depth)
        if key in self._reads:
            return self._reads[key]
        self._reads[key] = None                        # recursion guard: unknown
        base = self.base
        reads, fwd = set(), set()
        homed, slots_read, framed = set(), set(), False     # (slot, register) saved; slots read
        work = [(fn, frozenset(), 0)]
        every: Dict[Tuple[int, int], frozenset] = {}   # (block, rsp) -> written on every path into it
        n = 0
        while work and n < READS_BUDGET:
            pos, written, rsp = work.pop()
            have = every.get((pos, rsp))
            if have is not None:
                if have <= written:
                    continue                            # no path brings a register unwritten that others wrote
                written = have & written
            every[(pos, rsp)] = written
            blk = self.r._block(pos)
            if not blk:
                self._reads[key] = None
                return None
            for insn in blk:
                n += 1
                m, ops = mnemonic(insn), insn.operands
                a = insn.address - base
                saved = None                                    # a parameter register stored in a home slot
                # stack parameters: [rsp + d] at entry + 0x28 and up (rsp moves tracked)
                for op in ops:
                    if op.type == X86_OP_MEM and op.mem.base and _norm(insn.reg_name(op.mem.base)) == "rsp" \
                            and not op.mem.index:                # a lea of it passes it on by address
                        e = op.mem.disp + rsp
                        store = op is ops[0] and m in MOVES
                        if e >= 0x28 and (e - 0x28) % 8 == 0 and not store:
                            reads.add(5 + (e - 0x28) // 8)
                        elif 0x8 <= e < 0x28 and m == "lea":
                            slots_read |= {s for s in HOME_SLOTS if s + 8 > e}
                        elif 0x8 <= e < 0x28:
                            over = {s for s in HOME_SLOTS if s < e + max(op.size, 1) and e < s + 8}
                            src = _norm(insn.reg_name(ops[1].reg)) if store and len(ops) == 2 \
                                and ops[1].type == X86_OP_REG else None
                            if src in PARAM_REGS and src not in written:
                                saved = src
                                homed |= {(s_, src) for s_ in over}
                            elif not store:
                                slots_read |= over
                if len(ops) == 2 and ops[0].type == X86_OP_REG and m in ("mov", "lea"):
                    dst = _norm(insn.reg_name(ops[0].reg))
                    src_op = ops[1]
                    if m == "mov" and src_op.type == X86_OP_REG and _norm(insn.reg_name(src_op.reg)) == "rsp":
                        framed = True                           # a copy of rsp
                    elif m == "lea" and dst in ("rbp", "r11") and src_op.mem.base \
                            and _norm(insn.reg_name(src_op.mem.base)) == "rsp":
                        framed = True                           # a frame register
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
                        passed_on = self._fwd.get((t, depth - 1), frozenset())
                        reads |= {r for r in sub if isinstance(r, str) and r not in written and r not in passed_on}
                        fwd |= {r for r in passed_on if r not in written}
                        if m == "jmp" and rsp == 0:          # a tail jump: the same frame, the same stack parameters
                            reads |= {i for i in sub if isinstance(i, int)}
                    elif t is None:
                        # an indirect call reads what the target takes: unknown, so every unwritten register
                        fwd |= {r for r in PARAM_REGS if r not in written}
                    if m == "jmp":
                        if rsp == 0:
                            slots_read |= set(HOME_SLOTS)       # the callee's home slots are fn's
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
                rd = {_norm(insn.reg_name(x)) for x in rd} - {saved}
                wr = {_norm(insn.reg_name(x)) for x in wr}
                if m in ZEROING and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG \
                        and ops[0].reg == ops[1].reg:
                    rd = set()
                reads |= {x for x in rd if x in PARAM_REGS and x not in written}
                written = written | {x for x in wr if x in PARAM_REGS}
        if work:
            self._reads[key] = None
            return None
        reads |= {r_ for s_, r_ in homed if framed or s_ in slots_read}
        self._reads[key] = frozenset(reads | fwd)
        self._fwd[key] = frozenset(fwd - reads)
        return self._reads[key]

    def forwarded(self, fn, depth=2) -> frozenset:
        """The parameter registers fn may read only by handing them, unwritten, to a call through a
        pointer (itself or a callee down): what such a call takes is not known, so param_reads
        counts them, but fn itself never reads them (roadmap 1.4: passed on, not read)."""
        self.param_reads(fn, depth)
        return self._fwd.get((fn, depth), frozenset())

    def clobbers(self, fn, depth=3) -> frozenset:
        """The volatile registers (besides rax and xmm0) a call of fn is seen to change: those it
        writes on a path that returns, and those its callees change; a call through a pointer
        changes every one (the ABI's rule: no caller relies on a register across it). What the walk
        cannot read (a callee `depth` calls down, a switch, a walk cut short) proves nothing, so
        a register it may change is kept: whole-program optimization lets the caller rely on what
        a callee leaves (`mov rcx, r11` after two calls). A register the function pushes is its own
        to restore."""
        key = (fn, depth)
        if key in self._clobbers:
            return self._clobbers[key]
        self._clobbers[key] = frozenset()               # recursion guard: nothing seen
        base = self.base
        out, saved = set(), set()
        work = [(fn, frozenset())]
        seen, n = set(), 0
        while work and n < 3000:
            pos, written = work.pop()
            if (pos, written) in seen:
                continue
            seen.add((pos, written))
            for insn in self.r._block(pos) or ():
                n += 1
                m, ops = mnemonic(insn), insn.operands
                if m in ("call", "jmp"):
                    t = ops[0].imm - base if ops and ops[0].type == X86_OP_IMM else None
                    if m == "jmp" and t is None:
                        break                           # a switch, or a tail call it cannot name
                    if m == "jmp" and self.fg.local(t, self.fg.primary(fn)):
                        work.append((t, written))
                        break
                    if t is not None and self.ends(t):
                        break                           # the call does not return: nor does this path
                    written = written | (VOLATILE if t is None else
                                         self.clobbers(t, depth - 1) if depth > 0 else frozenset())
                    if m == "jmp":                      # a tail call: its callee returns for this one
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
        self._clobbers[key] = got
        return got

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

    def helper(self, t) -> Optional[Dict]:
        """A helper's classification, by its address or, for a thunk (a `jmp helper`), by its
        target's: the engine calls lua_remove through 0x1159380 as well as directly."""
        h = self.H.get(t)
        if h is None:
            j = self.se.thunk(t)
            h = self.H.get(j) if j is not None else None
        return h if h is not None else self.wrapped().get(t)

    def wrapped(self) -> Dict[int, Dict]:
        """Functions a classified push helper only wraps (register moves, then `jmp f`): f pushes
        what the helper pushes, its value register mapped through the moves. The list push
        0x115D200 swaps rcx and rdx into 0x406AEC, which four handlers call directly."""
        if getattr(self, "_wrapped", None) is None:
            self._wrapped = {}
            for w, h in self.H.items():
                if h.get("kind") != "push" or not h.get("register"):
                    continue
                moves: Dict[str, str] = {}
                f = None
                for insn in self.r._block(w):
                    ops = insn.operands
                    if mnemonic(insn) == "mov" and len(ops) == 2 and ops[0].type == ops[1].type == X86_OP_REG:
                        src = _norm(insn.reg_name(ops[1].reg))
                        moves[_norm(insn.reg_name(ops[0].reg))] = moves.get(src, src)
                        continue
                    if mnemonic(insn) == "jmp" and ops and ops[0].type == X86_OP_IMM:
                        f = ops[0].imm - self.base
                    break
                if f is None or f in self.H:
                    continue
                into = {moves.get(r, r): r for r in INT}        # w's entry register -> f's register
                entry = dict(h, register=into.get(_norm(h["register"])), register_width=reg_size(h["register"]))
                if h.get("class_name"):
                    entry["class_name"] = into.get(_norm(h["class_name"]))
                if entry["register"]:
                    self._wrapped[f] = entry
        return self._wrapped

    def kind(self, t):
        h = self.helper(t)
        return h.get("kind") if h else "unlisted"

    def effect(self, t, lreg="rcx"):
        h = self.helper(t)
        s = h.get("slots") if (h and lreg == "rcx") else None
        if s is None and self.se.keeps_slots(t):
            return [0]                                  # the stack's reallocation (luastack)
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
        h = self.helper(t) or {}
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
