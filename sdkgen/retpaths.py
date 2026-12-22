# SPDX-License-Identifier: MIT
"""What a function returns, as a path of loads from the object it is called on (roadmap 3.6: a
getter names the field its method's returned value is read from).

Each block of the function is walked with a symbolic state, from rcx = `this` at entry: a load
`[r + off]` from a known value r gives ("load", r, off, kind), an address `lea r, [b + off]` (or
`add r, off`) gives ("addr", b, off) and a load through it adds the offsets; a conversion
(`cvttss2si`, `cvtss2sd`...) keeps its source as ("conv", value, mnemonic); a byte set by `setne`
after a compare of a value with zero (`test r, r` / `cmp x, 0`) is ("truth", value), and any other
compare or setcc gives nothing (a `sete` inverts the flag: a name taken from it would name the
opposite). A direct call leaves ("ret", callee, rcx given) in rax and xmm0; a jump to another
function returns what it returns. Paths meet on the values they agree on.

THE RESULT: the value every path's `ret` leaves in the register asked for (rax or xmm0), resolved
through calls (a callee's own result, its `this` replaced by what the call gave it), at most
`DEPTH` calls down. A path that returns a constant (an immediate, `xor`, or a constant read from
the image) beside one value is a default, as a null check's (CCharacter::GetHealth returns 1.0
where its member is null, 0x72DD30's cold path), and leaves that value: the field is what the
function returns wherever it returns one; an address in the image is such a constant too, and a cmov chooses
as a branch does: after a compare of the whole field with zero, `cmovne r, [field]` over a constant in
r (GameBase::GetName, an empty string where its member is null), or `cmove r, constant` over the field
in r, is the field. A register a 64-bit `test r, r` (or `cmp r, 0`) finds
zero is the constant 0 on the branch that says so, while it still holds what was tested
(CCharacter::GetXPLevel returns its member itself where that is null). A field's TRUTH is also
returned by branches: a jz or jnz after a compare of a field with zero (nothing since wrote the
flags) gives each branch its condition, any other conditional branch makes the conditions not
known, paths that meet keep the conditions all of them have, and a function that returns 1 only
where the one field it tested is nonzero (null checks of the pointers that field is read through
aside) and 0 everywhere else returns the field's truth
(CCharacter::IsDead's byte at [[this + 0x26A8] + 0x4A0]; IsAlive returns the opposite, which names
nothing). Two values, or a path not known, give nothing. KINDS of a load: i8..i64 as wide as read, z8 /
z16 for movzx, s8.. for movsx, f32 / f64 for movss / movsd.
"""

from __future__ import annotations

from typing import Dict, Optional, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .registers import clobbers
from .vtables import _norm, mnemonic

DEPTH = 4               # calls followed down
CONDITIONS = 3          # branch conditions known along a path; more makes them unknown
UNKNOWN = "?"           # conditions not known (too many)
MAX_BLOCKS = 400        # blocks walked in one function
VOLATILE = frozenset({"rax", "rcx", "rdx", "r8", "r9", "r10", "r11",
                      "xmm0", "xmm1", "xmm2", "xmm3", "xmm4", "xmm5"})
LOADS = {"mov": "i", "movzx": "z", "movsx": "s", "movsxd": "s", "movss": "f", "movsd": "f",
         "movd": "i", "movq": "i"}
CONVERTS = ("cvttss2si", "cvtss2si", "cvttsd2si", "cvtsd2si", "cvtss2sd", "cvtsd2ss", "cvtsi2ss", "cvtsi2sd")
ZERO = ("xor", "xorps", "xorpd", "pxor", "sub")
CONSTANTS = ("imm", "const", "static")  # an immediate, a constant read from the image, an address in it
# instructions that leave the flags as a test set them (a jz after them still reads the test)
FLAGS_KEPT = ("mov", "movzx", "movsx", "movsxd", "movss", "movsd", "movaps", "movups", "movd", "movq", "lea",
              "push", "pop", "nop")


class ReturnPaths:
    """Return paths over one image (reader: a BindingReader, for its blocks and image; fg: a
    FlowGraph)."""

    ENTRY: Dict[str, tuple] = {"rcx": ("this",)}        # the state a walk starts from
    BLOCKS = MAX_BLOCKS                                 # block visits one walk makes before it is cut short

    def _observe(self, insn, st: Dict, primary) -> Optional[tuple]:
        """What a walk notes of an instruction in the state before it (sdkgen/storepaths.py: the
        stores and calls an argument reaches); returns are all this reads."""
        return None

    def __init__(self, reader, fg):
        self.r, self.fg = reader, fg
        self.base = reader.pe.image_base
        self._walked: Dict[int, Optional[Dict[str, list]]] = {}
        self._memo: Dict[Tuple[int, str, int], Optional[tuple]] = {}
        self._clobbers: Dict[Tuple[int, int], frozenset] = {}     # registers.clobbers, by (function, depth)

    def _call_result(self, insn, t: int, st: Dict) -> Tuple[tuple, tuple]:
        """What a direct call of t leaves in (rax, xmm0), from the state before it: its result,
        ("ret", callee, the rcx it is given, register). sdkgen/propnames.py reads a property getter's
        result here."""
        given = st.get("rcx")
        return ("ret", t, given, "rax"), ("ret", t, given, "xmm0")

    def _changed(self, t: Optional[int]) -> Optional[frozenset]:
        """The volatile registers a direct call of t is seen to change (registers.clobbers: MSVC
        keeps one across a call the callee leaves, and the caller may rely on that; Steam's
        Quest::SetCanAwardItems keeps its this in r10 across its log call); None for a call through
        a pointer, which may change any."""
        return None if t is None else clobbers(self.r, self.base, self.fg, lambda f: False, self._clobbers, t)

    def _address(self, st: Dict, insn, op) -> Optional[Tuple[tuple, int]]:
        """(base value, offset) of a memory operand on a known value; None otherwise."""
        if op.mem.index or not op.mem.base:
            return None
        b = st.get(_norm(insn.reg_name(op.mem.base)))
        if b is None or b[0] in CONSTANTS or b[0] in ("truth", "conv"):
            return None
        if b[0] == "addr":
            return b[1], b[2] + op.mem.disp
        return b, op.mem.disp

    def _chosen(self, m: str, insn, st: Dict) -> Optional[tuple]:
        """The field a cmovne or cmove leaves in its register wherever that field is nonzero, a constant
        being left where it is zero: the flags hold a compare of the whole field with zero (`_test`).
        None for any other choice."""
        dst, src = insn.operands
        kept = st.get(_norm(insn.reg_name(dst.reg)))
        moved = None
        if src.type == X86_OP_REG:
            moved = st.get(_norm(insn.reg_name(src.reg)))
        elif src.type == X86_OP_MEM:
            a = self._address(st, insn, src)
            moved = ("load", a[0], a[1], f"i{src.size * 8}") if a else None
        nonzero, zero = (moved, kept) if m == "cmovne" else (kept, moved)
        if nonzero is None or nonzero != st.get("_test") or zero is None or zero[0] not in CONSTANTS:
            return None
        return nonzero

    def _step(self, insn, st: Dict) -> None:
        m, ops = mnemonic(insn), insn.operands
        if ("_zero" in st or "_test" in st or "_flags" in st) and m not in ("cmp", "test"):
            try:
                _rd, wr = insn.regs_access()
            except Exception:  # noqa: BLE001 - capstone raises on some encodings
                wr = None
            kept = wr is not None and (m in FLAGS_KEPT or m.startswith(("set", "cmov")))
            if not kept or st.get("_zero") in {_norm(insn.reg_name(w)) for w in wr}:
                st.pop("_zero", None)                    # the register or the flags changed since the test
            if not kept:
                st.pop("_test", None)                    # the flags changed since the test
                st.pop("_flags", None)                   # what a setne would read (add rcx, 8 returns early)
        if m in ("cmp", "test") and len(ops) == 2:
            st.pop("_flags", None)
            st.pop("_zero", None)
            st.pop("_test", None)
            whole = ops[0].type == X86_OP_REG and ops[0].size == 8 and (
                (m == "test" and ops[1].type == X86_OP_REG and ops[1].reg == ops[0].reg)
                or (m == "cmp" and ops[1].type == X86_OP_IMM and ops[1].imm == 0))
            if whole:                                    # which register a jz or jnz finds zero
                st["_zero"] = _norm(insn.reg_name(ops[0].reg))
            if m == "test" and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG and ops[0].reg == ops[1].reg:
                v = st.get(_norm(insn.reg_name(ops[0].reg)))
                if v is not None:
                    st["_flags"] = v                     # test r, r: is it zero
            elif m == "cmp" and ops[1].type == X86_OP_IMM and ops[1].imm == 0:
                if ops[0].type == X86_OP_MEM:
                    a = self._address(st, insn, ops[0])
                    if a is not None:
                        st["_flags"] = ("load", a[0], a[1], f"i{ops[0].size * 8}")
                elif ops[0].type == X86_OP_REG and st.get(_norm(insn.reg_name(ops[0].reg))) is not None:
                    st["_flags"] = st[_norm(insn.reg_name(ops[0].reg))]
            elif m == "cmp" and ops[0].type == X86_OP_MEM and ops[1].type == X86_OP_REG \
                    and st.get(_norm(insn.reg_name(ops[1].reg))) == ("imm", 0):
                a = self._address(st, insn, ops[0])      # cmp byte [x], al with eax zeroed
                if a is not None:
                    st["_flags"] = ("load", a[0], a[1], f"i{ops[0].size * 8}")
            v = st.get("_flags")
            if v is not None and v[0] == "load" and _tests_whole(v[3], ops[0].size):
                st["_test"] = v                          # a field the flags say is zero or not
            return
        if m.startswith("set") and ops and ops[0].type == X86_OP_REG:
            d = _norm(insn.reg_name(ops[0].reg))
            f = st.pop("_flags", None)
            if m == "setne" and f is not None:
                st[d] = ("truth", f)
            else:
                st.pop(d, None)
            return
        if m in CONVERTS and len(ops) == 2 and ops[0].type == X86_OP_REG:
            d = _norm(insn.reg_name(ops[0].reg))
            src = ops[1]
            v = None
            if src.type == X86_OP_REG:
                v = st.get(_norm(insn.reg_name(src.reg)))
            elif src.type == X86_OP_MEM:
                a = self._address(st, insn, src)
                v = ("load", a[0], a[1], f"f{src.size * 8}") if a else None
            if v is not None:
                st[d] = ("conv", v, m)
            else:
                st.pop(d, None)
            return
        if len(ops) == 2 and ops[0].type == X86_OP_REG:
            d = _norm(insn.reg_name(ops[0].reg))
            src = ops[1]
            if m in ZERO and src.type == X86_OP_REG and src.reg == ops[0].reg:
                st[d] = ("imm", 0)
                return
            if m == "mov" and src.type == X86_OP_IMM:
                st[d] = ("imm", src.imm)
                return
            if m in ("mov", "movaps", "movups", "movss", "movsd") and src.type == X86_OP_REG:
                v = st.get(_norm(insn.reg_name(src.reg)))
                if v is not None and (ops[0].size >= 4 or d.startswith("xmm")):
                    st[d] = v
                else:
                    st.pop(d, None)
                return
            if m in LOADS and src.type == X86_OP_MEM:
                if src.mem.base and _norm(insn.reg_name(src.mem.base)) == "rip" and not src.mem.index:
                    at = insn.address - self.base + insn.size + src.mem.disp
                    st[d] = ("const", at)                # a constant in the image
                    return
                a = self._address(st, insn, src)
                if a is None:
                    st.pop(d, None)
                    return
                kind = "f" if m in ("movss", "movsd") else LOADS[m]
                st[d] = ("load", a[0], a[1], f"{kind}{src.size * 8}")
                return
            if m in ("cmovne", "cmove"):
                v = self._chosen(m, insn, st)
                if v is not None:
                    st[d] = v
                else:
                    st.pop(d, None)
                return
            if m == "lea" and src.type == X86_OP_MEM:
                if src.mem.base and _norm(insn.reg_name(src.mem.base)) == "rip" and not src.mem.index:
                    st[d] = ("static", insn.address - self.base + insn.size + src.mem.disp)
                    return
                a = self._address(st, insn, src)
                if a is not None:
                    st[d] = ("addr", a[0], a[1])
                else:
                    st.pop(d, None)
                return
            if m == "add" and src.type == X86_OP_IMM and st.get(d) is not None \
                    and st[d][0] in ("this", "load", "addr"):
                v = st[d]
                st[d] = ("addr", v[1], v[2] + src.imm) if v[0] == "addr" else ("addr", v, src.imm)
                return
        try:
            _rd, written = insn.regs_access()
        except Exception:  # noqa: BLE001 - capstone raises on some encodings
            written = ()
        for w in written:
            st.pop(_norm(insn.reg_name(w)), None)
        if m in ("add", "sub", "and", "or", "xor", "inc", "dec", "neg", "shl", "shr", "sar"):
            st.pop("_flags", None)
            st.pop("_zero", None)

    def _run(self, pos: int, st: Dict, primary) -> Optional[Tuple[bool, list, object, list, list]]:
        """Run one block from state `st` (changed in place): (whether it ends the function, its
        returns as (rax, xmm0, conditions), the jump it ends with, the block, what _observe noted);
        None when it cannot be read."""
        blk = self.r._block(pos)
        if not blk:
            return None
        out: list = []
        noted: list = []
        for insn in blk:
            m, ops = mnemonic(insn), insn.operands
            seen = self._observe(insn, st, primary)
            if seen:
                noted.extend(seen if isinstance(seen, list) else [seen])
            if m == "ret":
                out.append((st.get("rax"), st.get("xmm0"), st.get("_cond", frozenset())))
                return True, out, None, blk, noted
            if m in ("int3", "ud2"):
                return True, out, None, blk, noted
            tail = m == "jmp" and ops and ops[0].type == X86_OP_IMM \
                and not self.fg.local(ops[0].imm - self.base, primary)
            if m == "call" or tail:
                t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
                result = self._call_result(insn, t, st) if t is not None else None
                changed = self._changed(t)
                for v in VOLATILE:                       # what the callee leaves stays (rax and xmm0: its result)
                    if changed is None or v in ("rax", "xmm0") or v in changed:
                        st.pop(v, None)
                st.pop("_flags", None)
                if result is not None:
                    st["rax"], st["xmm0"] = result
                if tail:
                    out.append((st.get("rax"), st.get("xmm0"), st.get("_cond", frozenset())))
                    return True, out, None, blk, noted
                st.pop("_zero", None)
                st.pop("_test", None)
                continue
            if m.startswith("j"):
                return False, out, insn, blk, noted
            self._step(insn, st)
        return False, out, None, blk, noted

    def walk(self, f: int) -> Optional[Dict[str, list]]:
        """{"rax": [values at each return], "xmm0": [...], "cond": [its branch conditions]}, read
        from each block's state once every path into it has met (a visit before then knows more
        than holds); None when cut short."""
        if f in self._walked:
            return self._walked[f]
        self._walked[f] = None
        primary = self.fg.primary(f)
        entry: Dict[int, Dict] = {f: dict(self.ENTRY)}
        work, done = [f], 0
        while work and done < self.BLOCKS:
            pos = work.pop()
            done += 1
            st = dict(entry[pos])
            got = self._run(pos, st, primary)
            if got is None:
                return None
            ended, _out, jcc, blk, _noted = got
            if ended:
                continue
            zero = self._zero_edge(jcc, st)
            for s in self.fg.successors(blk, primary):
                out = dict(st)
                if zero is not None and s == zero[0]:
                    out[zero[1]] = ("imm", 0)            # the branch on which it is zero
                cond = self._condition(jcc, st, s)
                if cond is not None:
                    have = out.get("_cond", frozenset())
                    more = UNKNOWN if have == UNKNOWN else have | {cond}
                    out["_cond"] = UNKNOWN if more != UNKNOWN and len(more) > CONDITIONS else more
                elif jcc is not None and mnemonic(jcc) != "jmp":
                    out["_cond"] = UNKNOWN                   # a branch on something it does not read
                old = entry.get(s)
                new = dict(out) if old is None else self._meet_states(old, out)
                if old is None or new != old:
                    entry[s] = new
                    work.append(s)
        if work:
            return None
        rets: Dict[str, list] = {"rax": [], "xmm0": [], "cond": [], "noted": []}
        for pos in sorted(entry):                        # each return from its block's final state
            got = self._run(pos, dict(entry[pos]), primary)
            if got is None:
                return None
            for rax, xmm0, cond in got[1]:
                rets["rax"].append(rax)
                rets["xmm0"].append(xmm0)
                rets["cond"].append(cond)
            rets["noted"] += got[4]
        self._walked[f] = rets
        return rets

    def _meet_states(self, old: Dict, out: Dict) -> Dict:
        """What every path into a block has in common: the values they agree on, and the branch
        conditions all of them have."""
        new = {k: v for k, v in old.items() if k != "_cond" and out.get(k) == v}
        both = _meet(old.get("_cond", frozenset()), out.get("_cond", frozenset()))
        if both:
            new["_cond"] = both
        return new

    def _zero_edge(self, jcc, st: Dict) -> Optional[Tuple[int, str]]:
        """(the successor, the register) where a block's jz or jnz finds a register zero that a
        64-bit test of it left in the flags: nothing since wrote the register or the flags (_step
        drops the record then); None otherwise."""
        if jcc is None or mnemonic(jcc) not in ("je", "jz", "jne", "jnz") or "_zero" not in st:
            return None
        ops = jcc.operands
        if not ops or ops[0].type != X86_OP_IMM:
            return None
        r = st["_zero"]
        target, after = ops[0].imm - self.base, jcc.address - self.base + jcc.size
        if target == after:
            return None
        return (target if mnemonic(jcc) in ("je", "jz") else after), r

    def _condition(self, jcc, st: Dict, succ: int) -> Optional[Tuple[tuple, bool]]:
        """(the field, whether it is nonzero) on the branch to `succ` of a block's jz or jnz after a
        compare of that field with zero (`_test`); None otherwise."""
        if jcc is None or "_test" not in st or mnemonic(jcc) not in ("je", "jz", "jne", "jnz"):
            return None
        ops = jcc.operands
        if not ops or ops[0].type != X86_OP_IMM:
            return None
        target, after = ops[0].imm - self.base, jcc.address - self.base + jcc.size
        if target == after or succ not in (target, after):
            return None
        return st["_test"], (succ == target) != (mnemonic(jcc) in ("je", "jz"))

    def _branch_truth(self, vals: list, conds: list, depth: int) -> Optional[tuple]:
        """("truth", field) where every return is 0 but those of 1 made only where the one field
        tested is nonzero, beside null checks of the pointers it is read through, and where some
        return is 0 (every branch on the way to a 1 read: one it does not read makes the conditions
        not known); None otherwise."""
        if ("imm", 0) not in vals:
            return None
        subject = None
        for v, cs in zip(vals, conds):
            if v == ("imm", 0):
                continue
            if v != ("imm", 1) or not cs or cs == UNKNOWN:
                return None
            got = [(self._resolve(c, depth), nonzero) for c, nonzero in cs]
            if any(c is None or not nonzero for c, nonzero in got):
                return None                              # 1 where something is zero, or not known
            fields = {c for c, _n in got}
            main = [c for c in fields if not any(c in _bases(o) for o in fields if o != c)]
            if len(main) != 1:
                return None                              # two fields tested, not one through another
            if subject not in (None, main[0]):
                return None
            subject = main[0]
        return None if subject is None else ("truth", subject)

    def _subst(self, v, this):
        """v, with `this` the value the call gave its callee."""
        if v is None:
            return None
        if v == ("this",):
            return this
        if v[0] in ("load", "addr", "conv", "truth"):
            inner = self._subst(v[1], this)
            return None if inner is None else (v[0], inner) + tuple(v[2:])
        if v[0] == "ret":
            return ("ret", v[1], self._subst(v[2], this) if v[2] is not None else None, v[3])
        return v

    def _resolve(self, v, depth: int):
        if v is None or depth < 0:
            return None
        if v[0] == "ret":
            if v[2] is None:
                return None
            got = self.of(v[1], v[3], depth - 1)
            return None if got is None else self._resolve(self._subst(got, v[2]), depth - 1)
        if v[0] in ("load", "addr", "conv", "truth"):
            inner = self._resolve(v[1], depth)
            return None if inner is None else (v[0], inner) + tuple(v[2:])
        return v

    def of(self, f: int, reg: str = "rax", depth: int = DEPTH) -> Optional[tuple]:
        """What f returns in `reg` on every path, constant defaults aside (see the module), or None."""
        key = (f, reg, depth)
        if key in self._memo:
            return self._memo[key]
        self._memo[key] = None                            # recursion guard
        w = self.walk(f)
        got = None
        if w is not None and w[reg]:
            vals = [self._resolve(v, depth) for v in w[reg]]
            if None not in vals:
                real = {v for v in vals if v[0] not in CONSTANTS}
                if len(real) == 1:
                    got = real.pop()
                elif not real and reg == "rax":
                    got = self._branch_truth(vals, w["cond"], depth)
        self._memo[key] = got
        return got


def _meet(a, b):
    """The branch conditions two paths that meet both have; unknown if either's are not known."""
    return UNKNOWN if UNKNOWN in (a, b) else a & b


def _bits(kind: str) -> int:
    """The width in bits of a load's kind (i8, z16, f32...)."""
    return int(kind[1:])


def _tests_whole(kind: str, size: int) -> bool:
    """Whether a test `size` bytes wide of a register a load of `kind` wrote tests that field and
    nothing else: as wide as it, or wider over a load that zero- or sign-extended it (movzx, movsx,
    a dword's mov); `mov al, [x]` leaves the rest of eax as it was."""
    bits = _bits(kind)
    return bits == size * 8 or (bits < size * 8 and (kind[0] in "zs" or kind == "i32"))


def _bases(v) -> list:
    """The values a load is read through: [[this + a] + b]'s [this + a] and this."""
    out = []
    while v is not None and v[0] in ("load", "addr", "conv", "truth"):
        v = v[1]
        out.append(v)
    return out


def path_of(v) -> Optional[Tuple[Tuple[int, ...], str, bool, Optional[str]]]:
    """(offsets from this, the last load's kind, a truth of it, a conversion) for a value that is
    loads from `this` (a truth or a conversion on top); None otherwise."""
    truth, conv = False, None
    while v is not None and v[0] in ("truth", "conv"):
        if v[0] == "truth":
            truth = True
        else:
            conv = v[2]
        v = v[1]
    if v is None or v[0] != "load":
        return None
    kind = v[3]
    offs = []
    while v is not None and v[0] == "load":
        offs.append(v[2])
        v = v[1]
    if v != ("this",):
        return None
    return tuple(reversed(offs)), kind, truth, conv
