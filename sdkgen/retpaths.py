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
function returns wherever it returns one. Two values, or a path not known, give nothing. KINDS of a load: i8..i64 as wide as read, z8 /
z16 for movzx, s8.. for movsx, f32 / f64 for movss / movsd.
"""

from __future__ import annotations

from typing import Dict, Optional, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .vtables import _norm, mnemonic

DEPTH = 4               # calls followed down
MAX_BLOCKS = 400        # blocks walked in one function
VOLATILE = frozenset({"rax", "rcx", "rdx", "r8", "r9", "r10", "r11",
                      "xmm0", "xmm1", "xmm2", "xmm3", "xmm4", "xmm5"})
LOADS = {"mov": "i", "movzx": "z", "movsx": "s", "movsxd": "s", "movss": "f", "movsd": "f",
         "movd": "i", "movq": "i"}
CONVERTS = ("cvttss2si", "cvtss2si", "cvttsd2si", "cvtsd2si", "cvtss2sd", "cvtsd2ss", "cvtsi2ss", "cvtsi2sd")
ZERO = ("xor", "xorps", "xorpd", "pxor", "sub")


class ReturnPaths:
    """Return paths over one image (reader: a BindingReader, for its blocks and image; fg: a
    FlowGraph)."""

    def __init__(self, reader, fg):
        self.r, self.fg = reader, fg
        self.base = reader.pe.image_base
        self._walked: Dict[int, Optional[Dict[str, list]]] = {}
        self._memo: Dict[Tuple[int, str, int], Optional[tuple]] = {}

    def _address(self, st: Dict, insn, op) -> Optional[Tuple[tuple, int]]:
        """(base value, offset) of a memory operand on a known value; None otherwise."""
        if op.mem.index or not op.mem.base:
            return None
        b = st.get(_norm(insn.reg_name(op.mem.base)))
        if b is None or b[0] in ("imm", "const", "truth", "conv"):
            return None
        if b[0] == "addr":
            return b[1], b[2] + op.mem.disp
        return b, op.mem.disp

    def _step(self, insn, st: Dict) -> None:
        m, ops = mnemonic(insn), insn.operands
        if m in ("cmp", "test") and len(ops) == 2:
            st.pop("_flags", None)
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
            if m == "lea" and src.type == X86_OP_MEM:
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

    def walk(self, f: int) -> Optional[Dict[str, list]]:
        """{"rax": [values at each return], "xmm0": [...]}, or None when cut short."""
        if f in self._walked:
            return self._walked[f]
        self._walked[f] = None
        primary = self.fg.primary(f)
        entry: Dict[int, Dict] = {f: {"rcx": ("this",)}}
        work, done = [f], 0
        rets: Dict[str, list] = {"rax": [], "xmm0": []}
        while work and done < MAX_BLOCKS:
            pos = work.pop()
            done += 1
            st = dict(entry[pos])
            blk = self.r._block(pos)
            if not blk:
                return None
            ended = False
            for insn in blk:
                m, ops = mnemonic(insn), insn.operands
                if m == "ret":
                    rets["rax"].append(st.get("rax"))
                    rets["xmm0"].append(st.get("xmm0"))
                    ended = True
                    break
                if m in ("int3", "ud2"):
                    ended = True
                    break
                tail = m == "jmp" and ops and ops[0].type == X86_OP_IMM \
                    and not self.fg.local(ops[0].imm - self.base, primary)
                if m == "call" or tail:
                    t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
                    given = st.get("rcx")
                    for v in VOLATILE:
                        st.pop(v, None)
                    st.pop("_flags", None)
                    if t is not None:
                        st["rax"] = ("ret", t, given, "rax")
                        st["xmm0"] = ("ret", t, given, "xmm0")
                    if tail:
                        rets["rax"].append(st.get("rax"))
                        rets["xmm0"].append(st.get("xmm0"))
                        ended = True
                        break
                    continue
                if m.startswith("j"):
                    break
                self._step(insn, st)
            if ended:
                continue
            for s in self.fg.successors(blk, primary):
                old = entry.get(s)
                new = dict(st) if old is None else {k: v for k, v in old.items() if st.get(k) == v}
                if old is None or new != old:
                    entry[s] = new
                    work.append(s)
        if work:
            return None
        self._walked[f] = rets
        return rets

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
                real = {v for v in vals if v[0] not in ("imm", "const")}
                if len(real) == 1:
                    got = real.pop()
        self._memo[key] = got
        return got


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
