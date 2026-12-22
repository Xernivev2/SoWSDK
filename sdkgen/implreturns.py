# SPDX-License-Identifier: MIT
"""What a function returns, read from its own code: the callee's side of a call's result
(roadmap 1.4's and 1.5's limits on return types).

A function returns its value in rax (al for a bool) or in xmm0 (a float or a double), and MSVC's
optimizer leaves no register write that nothing reads. So a write to rax or xmm0 that nothing
reads before `ret` is the value the function returns, and a path that writes neither register
returns nothing.

ON EACH PATH to a `ret` (control flow inside the function, flowgraph.py): the last write to rax
and the last to xmm0, each with what it wrote and whether anything read it since. A call writes
both registers as its callee does, read where the walk meets the call: when the callee writes
neither (`__security_check_cookie` leaves rax as it was), what was there before the call stays,
and one that returns in rax leaves xmm0 as it was (and the other way round). A jump to another
function returns what that function returns. A call or a jump through `this`'s own table (rcx at
entry, and the registers it is copied to; its table read from [this]) is one to that slot's
functions in the tables of the classes that hold the function read (`this_impls`), every one of
them. The table pointer itself, left in rax, is nothing returned: no C++ function returns its
object's table. A constant zeroed into a whole register stays under a byte written over it
(`xor eax, eax; ...; setne al` returns 0 or 1 in all of eax); `ah` is no value in al.

WHAT A PATH RETURNS:
- nothing: it writes neither register, or only through callees that return nothing;
- a value: its last write to one register is read by nothing after it (a call's value, when the
  last write is a callee's that returns one: then the function may also be a void function that
  ends in a call, which the code does not tell apart, so such a path decides nothing alone);
- not known: the last write is read before `ret` (scratch, or a value used and returned), or
  both registers hold values, or a callee cannot be read.

WHAT A VALUE IS (`kind`): "truth" (0 or 1: a `setcc`, or the constants 0 and 1), "const" (other
constants), "load" (memory read at a width; "zext" / "sext" for movzx / movsx), "reg" (another
register: a parameter passed on), "member" (the address of a place in its object, `lea rax, [this +
d]`), "static" (of one in the image, `lea rax, [rip + d]`), "addr" (any other lea), "computed", or, in xmm0,
"float" / "double" by the width of the last write or conversion. Its width is that of the last
write: one byte for `setne al`, four for `mov eax, 1`.

THE FUNCTION (`of`): "void" when every path returns nothing; "value" when one path at least
returns a value its own code writes (a non-void function), with every path's values listed; else
"unknown", with why. `complete`: every path returns one of the values listed (a path that returns
nothing beside values, or a path not known, leaves it false), so the values are all the function
returns.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .vtables import _norm, mnemonic

BUDGET = 4000                       # instructions read in one function, over all its paths
DEPTH = 4                           # calls followed down for what a callee returns
ZEROING = ("xor", "sub", "xorps", "xorpd", "pxor")
VOLATILE = frozenset({"rax", "rcx", "rdx", "r8", "r9", "r10", "r11"})
FLOATS = {"movss": 4, "movsd": 8, "cvtsi2ss": 4, "cvtsi2sd": 8, "cvtsd2ss": 4, "cvtss2sd": 8,
          "addss": 4, "subss": 4, "mulss": 4, "divss": 4, "addsd": 8, "subsd": 8, "mulsd": 8, "divsd": 8,
          "sqrtss": 4, "sqrtsd": 8, "minss": 4, "maxss": 4, "minsd": 8, "maxsd": 8}


def _write(insn, m: str, ops, reg: str) -> Tuple[str, int]:
    """(kind, width) of what one instruction writes into rax or xmm0 (see the module's kinds)."""
    if reg == "xmm0":
        if m in FLOATS:
            return ("float" if FLOATS[m] == 4 else "double"), FLOATS[m]
        if m in ZEROING and len(ops) == 2 and ops[1].type == X86_OP_REG and ops[0].reg == ops[1].reg:
            return "zero", 16
        return "xmm", 16
    width = ops[0].size if ops and ops[0].type == X86_OP_REG else 8
    if ops and ops[0].type == X86_OP_REG and insn.reg_name(ops[0].reg) == "ah":
        return "computed", 2                             # the second byte: no value in al
    if m.startswith("set"):
        return "truth", 1
    if m in ZEROING and len(ops) == 2 and ops[1].type == X86_OP_REG and ops[0].reg == ops[1].reg:
        return "const:0", width
    if m == "mov" and len(ops) == 2 and ops[1].type == X86_OP_IMM:
        return f"const:{ops[1].imm & ((1 << (8 * width)) - 1)}", width
    if m == "or" and len(ops) == 2 and ops[1].type == X86_OP_IMM \
            and ops[1].imm & ((1 << (8 * width)) - 1) == (1 << (8 * width)) - 1:
        return "const:-1", width                         # every bit set: -1 at this width
    if m in ("mov", "movzx", "movsx", "movsxd") and len(ops) == 2 and ops[1].type == X86_OP_MEM:
        return {"mov": "load", "movzx": "zext", "movsx": "sext", "movsxd": "sext"}[m], ops[1].size
    if m in ("mov", "movzx", "movsx", "movsxd") and len(ops) == 2 and ops[1].type == X86_OP_REG:
        src = _norm(insn.reg_name(ops[1].reg))
        return (f"reg:{src}" if m == "mov" else {"movzx": "zext", "movsx": "sext", "movsxd": "sext"}[m]), \
            (width if m == "mov" else ops[1].size)
    if m == "lea":
        return "addr", width
    return "computed", width


class Returns:
    """What functions return (reader: a BindingReader, for its blocks; fg: a FlowGraph)."""

    def __init__(self, reader, fg, this_impls=None, block=None):
        self.r, self.fg = reader, fg
        self._block = block or reader._block            # vtables.own_blocks in a scan: a cache of its own
        self.base = reader.pe.image_base
        self.this_impls = this_impls or (lambda fn, slot: None)   # (function, slot) -> functions
        self._memo: Dict[Tuple[int, int], Dict] = {}

    def of(self, fn: int, depth: int = DEPTH) -> Dict:
        """{"kind": "void" | "value" | "unknown", "values": [(register, kind, width)], "why": str,
        "complete": every path returns one of `values` (or, void, nothing)}"""
        key = (fn, depth)
        if key in self._memo:
            return self._memo[key]
        self._memo[key] = _unknown("it calls itself")  # recursion guard
        self._memo[key] = self._decide(fn, depth)
        return self._memo[key]

    def _decide(self, fn: int, depth: int) -> Dict:
        if depth < 0 or not self.r.pe.is_exec(fn):
            return _unknown(f"{fn:#x} is not read")
        ends = self._paths(fn, depth)
        if ends is None:
            return _unknown(f"{fn:#x} is longer than {BUDGET} instructions")
        if not ends:
            return _unknown(f"{fn:#x} never returns")
        own, values, nothing = False, set(), False
        for end in ends:
            got = self._path(fn, end, depth)
            if got[0] == "unknown":
                return _unknown(got[1])
            if got[0] == "nothing":
                nothing = True
                continue
            own = own or got[1] == "own"
            values.update(got[2])
        if not values:
            return {"kind": "void", "values": [], "why": "no path writes rax or xmm0", "complete": True}
        if nothing:
            return {"kind": "unknown", "values": sorted(values), "why": "a path returns nothing beside values",
                    "complete": False}
        if not own:
            return {"kind": "unknown", "values": sorted(values), "complete": True,
                    "why": "no path writes a value only for the return: a void function that ends in a call, "
                           "or uses rax, reads the same"}
        return {"kind": "value", "values": sorted(values), "why": "", "complete": True}

    def _callees(self, fn: int, target, depth: int) -> Dict:
        """What a call's callee returns: a function, or ("slot", k) through `this`'s table (every
        function in that slot of the tables holding fn, which must agree)."""
        if not (isinstance(target, tuple) and target[0] == "slot"):
            return self.of(target, depth)
        fns = self.this_impls(fn, target[1])
        if not fns:
            return _unknown(f"slot {target[1]:#x} of this has no function read")
        got = [self.of(f, depth) for f in sorted(fns)]
        if all(g["kind"] == "void" for g in got):
            return {"kind": "void", "values": [], "why": "", "complete": True}
        vals = {v for g in got for v in g["values"]}
        if all(g["kind"] == "value" for g in got):
            return {"kind": "value", "values": sorted(vals), "why": "", "complete": True}
        why = next((g["why"] for g in got if g["kind"] == "unknown"), "they return different kinds")
        return _unknown(f"slot {target[1]:#x} of this: {why}")

    def _path(self, fn: int, end, depth: int) -> Tuple:
        """("nothing",) | ("value", "own" (written for the return alone) | "read" (a value read
        before the return, or a callee's), [(reg, kind, width)]) | ("unknown", why), for one path."""
        if end[0] == "tail":
            sub = self._callees(fn, end[1], depth - 1)
            if sub["kind"] == "void":
                return ("nothing",)
            if sub["kind"] == "value":
                return ("value", "read", list(sub["values"]))
            where = f"slot {end[1][1]:#x} of this" if isinstance(end[1], tuple) else f"{end[1]:#x}"
            return ("unknown", f"its tail call {where}: {sub['why'] or 'more than one kind of value'}")
        _ret, rax, xmm0 = end
        a, x = self._settle(fn, rax, "rax", depth), self._settle(fn, xmm0, "xmm0", depth)
        if a[0] == "unknown" or x[0] == "unknown":
            return a if a[0] == "unknown" else x
        if a[0] != "nothing" and x[0] != "nothing":
            return ("unknown", "rax and xmm0 both hold a value at a return")
        return a if a[0] != "nothing" else x

    def _call(self, fn: int, t, rax, xmm0, depth: int) -> Tuple:
        """rax and xmm0 after a call (see _paths): what its callee leaves of each."""
        if t is None:
            return ("call", None), ("call", None)       # a call through a pointer: anything
        sub = self._callees(fn, t, depth - 1)
        regs = {v[0] for v in sub["values"]}
        if sub["kind"] == "void":
            return rax, xmm0                            # it writes neither register
        if sub["kind"] == "value" and regs == {"rax"}:
            return ("call", t), xmm0
        if sub["kind"] == "value" and regs == {"xmm0"}:
            return rax, ("call", t)
        return ("call", t), ("call", t)

    def _settle(self, fn: int, d, reg: str, depth: int) -> Tuple:
        """What one register's last definition at a return gives (see _path)."""
        if d is not None and d[0] == "call":
            target = d[1]
            if target is None:
                return ("unknown", "a call through a pointer writes it")
            sub = self._callees(fn, target, depth - 1)
            if sub["kind"] == "value":                  # _paths kept the call: it returns in this register
                return ("value", "read", list(sub["values"]))
            where = f"slot {target[1]:#x} of this" if isinstance(target, tuple) else f"{target:#x}"
            return ("unknown", f"its call {where}: {sub['why'] or 'more than one kind of value'}")
        if d is None or d[1] == "vtable":
            return ("nothing",)                         # this's table pointer is no C++ value
        _w, kind, width, used = d
        if used and kind.startswith("const") or not used:
            return ("value", "read" if used else "own", [(reg, kind, width)])   # a constant read stays itself
        return ("unknown", f"the last write to {reg} is read before the return")

    def _paths(self, fn: int, depth: int) -> Optional[List[Tuple]]:
        """Each path's end: ("ret", rax, xmm0) or ("tail", target); None past the budget. A
        definition is ("w", kind, width, read since) or ("call", callee): a callee's value, the callee
        being a function, None for a pointer, or ("slot", k) through `this`'s table. Where the walk
        meets a call it reads what the callee returns (_call): one that returns nothing leaves both
        registers as they were, one that returns in rax leaves xmm0 and the other way round, and
        any other leaves both its own. So a definition never stacks on another, and a loop of calls
        repeats its state and ends."""
        base, prim = self.base, self.fg.primary(fn)
        work = [(fn, None, None, frozenset({"rcx"}), frozenset())]
        seen: Set = set()
        ends: List[Tuple] = []
        n = 0
        while work:
            item = work.pop()
            if item in seen:
                continue
            seen.add(item)
            pos, rax, xmm0, this_in, vt_in = item
            this, vt = set(this_in), set(vt_in)
            blk = self._block(pos) or []
            for insn in blk:
                n += 1
                if n > BUDGET:
                    return None
                m, ops = mnemonic(insn), insn.operands
                if m == "ret":
                    ends.append(("ret", rax, xmm0))
                    break
                if m in ("int3", "ud2", "hlt") or (m == "mov" and ops and ops[0].type == X86_OP_MEM
                                                   and not ops[0].mem.base and not ops[0].mem.index
                                                   and ops[0].mem.disp < 0x10000):
                    break                               # no return: a crash on purpose
                if m in ("call", "jmp"):
                    t = ops[0].imm - base if ops and ops[0].type == X86_OP_IMM else None
                    if m == "jmp" and t is not None and self.fg.local(t, prim):
                        work.append((t, rax, xmm0, frozenset(this), frozenset(vt)))
                        break
                    if t is None and ops and ops[0].type == X86_OP_MEM and ops[0].mem.base \
                            and not ops[0].mem.index and ops[0].mem.disp % 8 == 0 \
                            and _norm(insn.reg_name(ops[0].mem.base)) in vt:
                        t = ("slot", ops[0].mem.disp // 8)          # through this's own table
                    rax, xmm0 = _read(insn, rax, xmm0)
                    if m == "jmp":
                        if t is not None:
                            ends.append(("tail", t))
                        else:
                            ends.append(("ret", ("call", None), ("call", None)))
                        break
                    rax, xmm0 = self._call(fn, t, rax, xmm0, depth)
                    this -= VOLATILE                    # what the callee may change holds neither
                    vt -= VOLATILE
                    if insn is blk[-1]:                 # a block that ends at the call goes on after it
                        work.append((insn.address - base + insn.size, rax, xmm0, frozenset(this), frozenset(vt)))
                    continue
                if m.startswith("j"):
                    rax, xmm0 = _read(insn, rax, xmm0)
                    if ops and ops[0].type == X86_OP_IMM:
                        work.append((ops[0].imm - base, rax, xmm0, frozenset(this), frozenset(vt)))
                    work.append((insn.address - base + insn.size, rax, xmm0, frozenset(this), frozenset(vt)))
                    break
                rax, xmm0 = _read(insn, rax, xmm0)
                try:
                    _rd, wr = insn.regs_access()
                except Exception:  # noqa: BLE001
                    wr = ()
                written = {_norm(insn.reg_name(w)) for w in wr}
                where = _address(insn, m, ops, this)
                if m == "mov" and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[0].size == 8:
                    d = _norm(insn.reg_name(ops[0].reg))
                    src = ops[1]
                    if src.type == X86_OP_REG:
                        sname = _norm(insn.reg_name(src.reg))
                        (this.add if sname in this else this.discard)(d)
                        (vt.add if sname in vt else vt.discard)(d)
                        written.discard(d)
                    elif src.type == X86_OP_MEM and src.mem.base and not src.mem.index and src.mem.disp == 0 \
                            and _norm(insn.reg_name(src.mem.base)) in this:
                        vt.add(d)                       # this's table
                        this.discard(d)
                        written.discard(d)
                        if d == "rax":                  # no function returns its object's table
                            rax = ("w", "vtable", 8, False)
                            wr = [w for w in wr if _norm(insn.reg_name(w)) != "rax"]
                this -= written
                vt -= written
                if "rax" in {_norm(insn.reg_name(w)) for w in wr}:
                    rax = ("w",) + (where or _widen(insn, ops, _write(insn, m, ops, "rax"), rax)) + (False,)
                if "xmm0" in {_norm(insn.reg_name(w)) for w in wr}:
                    xmm0 = ("w",) + _write(insn, m, ops, "xmm0") + (False,)
        return ends


def _address(insn, m: str, ops, this) -> Optional[Tuple[str, int]]:
    """A `lea` that says what it points at: a place in the object (`lea rax, [this + d]`, d > 0) or one
    in the image (`lea rax, [rip + d]`). None for any other (arithmetic, a frame address)."""
    if m != "lea" or len(ops) != 2 or ops[0].size != 8 or ops[1].mem.index or not ops[1].mem.base:
        return None
    base = insn.reg_name(ops[1].mem.base)
    if base == "rip":
        return "static", 8
    return ("member", 8) if _norm(base) in this and ops[1].mem.disp > 0 else None


def _widen(insn, ops, new: Tuple[str, int], prev) -> Tuple[str, int]:
    """A truth value or a constant written into al over a zero (xor eax, eax; ...; setne al): as
    wide as the zero below it, which the byte write leaves in the rest of the register."""
    kind, width = new
    if width == 1 and (kind == "truth" or kind.startswith("const:")) and ops and ops[0].type == X86_OP_REG \
            and insn.reg_name(ops[0].reg) == "al" and prev is not None and prev[0] == "w" \
            and prev[1] == "const:0" and prev[2] > 1:
        return kind, prev[2]
    return new


def _unknown(why: str) -> Dict:
    """A function whose return is not known, and why."""
    return {"kind": "unknown", "values": [], "why": why, "complete": False}


def _read(insn, rax, xmm0):
    """Mark the definitions an instruction reads (a register zeroed by xor with itself is not read)."""
    m, ops = mnemonic(insn), insn.operands
    if m in ZEROING and len(ops) == 2 and ops[1].type == X86_OP_REG and ops[0].type == X86_OP_REG \
            and ops[0].reg == ops[1].reg:
        return rax, xmm0
    try:
        rd, _wr = insn.regs_access()
    except Exception:  # noqa: BLE001
        rd = ()
    read = {_norm(insn.reg_name(r)) for r in rd}
    return _mark(rax, "rax" in read), _mark(xmm0, "xmm0" in read)


def _mark(d, read: bool):
    """A definition once an instruction reads it: a write, marked read; a callee's value keeps its
    callee (read or not, it is the callee's: no proof of a value written for the return)."""
    if not read or d is None or d[0] != "w":
        return d
    return d[:3] + (True,)
