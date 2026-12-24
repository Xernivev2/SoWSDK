# SPDX-License-Identifier: MIT
"""The values the argument walk (sdkgen/argflow.py) carries, and how it names places and calls.

Forms in a walk's state (a register, a frame slot `("stk", d)`, or a frame buffer):

- ("arg", k, c_type, conv, width, through): Lua argument k as its helper returned it, with the
  conversions, the width of the last move and the calls it went through since.
- ("topv", d): the stack top plus d bytes; ("lin", t, b, c): t x top + b x base + c, the top and
  base being the Lua state's; ("imm", c): a constant. A compare of two of them is exact when
  top - base is known (16 bytes per slot of the modelled stack).
- ("gp", g, path, pending): what the global at g holds, followed along a path of loads, with a
  pointer moved by `pending` bytes since the last load.
- SELF, VT (self's table), ("f", off) (a field of self), ("vtof", owner) (another object's table),
  ("af", k, off) (a field of argument k's object), ("ld", base) (an element of a table at base),
  ("tagof", k) (read from argument k's slot), ("fp", d) and ("addr", d) (frame addresses).
- ("ret", target, register, conv, width): what a call returned in rax or xmm0 (roadmap 1.4), with
  the conversions since and the narrowest width it has been read at; ("rip", rva): an address in
  the image (a string's, for an object push's class name).
"""

from __future__ import annotations

import struct
from fractions import Fraction
from typing import Dict, List, Optional

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .bindings import L_STATE
from .vtables import _norm, mnemonic, writes_flags

SELF, VT, TMP = ("self",), ("vt",), "t"
INT = ["rcx", "rdx", "r8", "r9"]
FLT = ["xmm0", "xmm1", "xmm2", "xmm3"]
CONV = {"cvttss2si": "f2i", "cvtss2si": "f2i", "cvtss2sd": "f2d", "cvtsd2ss": "d2f", "cvtsi2ss": "i2f",
        "cvtdq2ps": "i2f", "cvttsd2si": "d2i"}
# what a conversion reads of its source: cvtdq2ps converts packed dwords; cvtsi2ss reads its
# source register's size (not listed)
CONV_READS = {"cvtdq2ps": 4, "cvttss2si": 4, "cvtss2si": 4, "cvtss2sd": 4, "cvtsd2ss": 8, "cvttsd2si": 8}
MOVES = ("mov", "movaps", "movups", "movss", "movsd", "movzx", "movsx", "movsxd", "movd", "movq", "movdqa")
COMPARE = ("cmp", "test", "comiss", "ucomiss", "comisd", "ucomisd", "bt")
TOP = 0x48
FIELDS = ("field", "path", "global")    # a member read (a value source that is not a call)
BUF_SPAN = 0x40          # bytes of a frame buffer a converting callee fills
PARAM_REGS = frozenset(INT + FLT)
ZEROING = ("xor", "sub", "pxor", "xorps", "xorpd")
# arithmetic that keeps an argument when its other operand is itself or a constant
KEEP_OPS = ("add", "sub", "imul", "and", "or", "xor", "shl", "shr", "sar", "rol", "ror",
            "addss", "subss", "mulss", "divss", "minss", "maxss", "sqrtss",
            "addsd", "subsd", "mulsd", "divsd", "minsd", "maxsd", "sqrtsd",
            "andps", "andnps", "orps", "xorps", "andpd", "andnpd", "orpd", "xorpd")
KEEP_ONE = ("neg", "not", "inc", "dec")
# the registers a call may change besides its result's (rax, xmm0): MSVC keeps one across a call only
# when the callee leaves it as it came in
VOLATILE = frozenset(INT + FLT[1:] + ["r10", "r11", "xmm4", "xmm5"])
REGISTERS = tuple(INT + FLT) + ("rax", "rbx", "rsi", "rdi", "rbp", "r10", "r11", "r12", "r13", "r14", "r15",
                                "xmm4", "xmm5", "xmm6", "xmm7", "xmm8", "xmm9", "xmm10", "xmm11")


def sets_flags(m):
    return m in ("and", "or", "xor", "inc", "dec", "shl", "shr", "sar", "rol", "ror", "bt", "imul", "mul",
                 "sbb", "adc", "comiss", "ucomiss", "comisd", "ucomisd", "bsf", "bsr")


# the branches, setcc and cmov that read a compare's flags as signed or as unsigned numbers
SIGNED = frozenset({"jl", "jle", "jg", "jge", "js", "jns", "setl", "setle", "setg", "setge", "sets", "setns",
                    "cmovl", "cmovle", "cmovg", "cmovge", "cmovs", "cmovns"})
UNSIGNED = frozenset({"jb", "jbe", "ja", "jae", "setb", "setbe", "seta", "setae",
                      "cmovb", "cmovbe", "cmova", "cmovae"})
SIGN_LOOK = 3                       # instructions looked at after a compare for what reads its flags


def address_use(insn, m: str, ops, held) -> Optional[str]:
    """How an instruction uses a value held in the registers `held` only inside an address it reads
    or writes memory at: "dereferenced" as the base (the value is an address: `mov ecx, [rax +
    0x10]`), "computed" as an index only (an integer); None when the value is an operand itself
    too, or the instruction reaches no memory (`lea` computes an address, `nop` reads nothing)."""
    if m in ("lea", "nop") or any(o.type == X86_OP_REG and _norm(insn.reg_name(o.reg)) in held for o in ops):
        return None
    mem = [o for o in ops if o.type == X86_OP_MEM]
    if any(o.mem.base and _norm(insn.reg_name(o.mem.base)) in held for o in mem):
        return "dereferenced"
    if any(o.mem.index and _norm(insn.reg_name(o.mem.index)) in held for o in mem):
        return "computed"
    return None


def flags_read(after) -> Optional[str]:
    """How the first branch, setcc or cmov among the instructions `after` reads the flags: as "signed" or
    "unsigned" numbers' order, or None (equality alone, or another instruction sets the flags first)."""
    for nxt in list(after)[:SIGN_LOOK]:
        n = mnemonic(nxt)
        if n in SIGNED:
            return "signed"
        if n in UNSIGNED:
            return "unsigned"
        if n.startswith(("j", "set", "cmov")) or n in ("call", "ret"):
            break
        try:
            _rd, wr = nxt.regs_access()
        except Exception:  # noqa: BLE001
            break
        if any(nxt.reg_name(r) in ("rflags", "eflags", "flags") for r in wr):
            break
    return None


def same_whatever_held(m: str, ops) -> bool:
    """`xor r, r`, `or r, -1`, `and r, 0`: what the register becomes does not depend on what it held, so none of that is read (MSVC loads -1 with
    the second)."""
    if len(ops) != 2 or ops[0].type != X86_OP_REG:
        return False
    if ops[1].type == X86_OP_REG:
        return m in ZEROING and ops[0].reg == ops[1].reg
    ones = (1 << 8 * ops[0].size) - 1
    return ops[1].type == X86_OP_IMM and (m, ops[1].imm & ones) in (("or", ones), ("and", 0))


def compare_use(insn, m: str, ops, held, after) -> str:
    """How a compare or a test (COMPARE) reads a value held in the registers `held` (returns.py's
    rules take it):
    - "dereferenced" or "computed": the value is only inside the address the compare reads memory
      at (address_use);
    - "condition": it asks only whether the value is zero (`test r, r`, `cmp r, 0`, `test r` with
      every bit of r's width);
    - "compared": with another value, another constant, or under a mask (`cmp r8b, 0xff`,
      `test al, 4`): what the value is, not whether it is zero;
    the last two followed by " signed" or " unsigned" when the first branch, setcc or cmov after
    it (`after`: the instructions that follow) reads the flags as signed or unsigned numbers, with
    no instruction between that sets the flags again."""
    regs = [o for o in ops if o.type == X86_OP_REG and _norm(insn.reg_name(o.reg)) in held]
    if not regs:
        return address_use(insn, m, ops, held) or "computed"
    full = (1 << (8 * regs[0].size)) - 1
    other = ops[1] if len(ops) == 2 else None
    if m == "test" and other is not None and (len(regs) == 2 or other.type == X86_OP_IMM and other.imm & full == full):
        how = "condition"
    elif m == "cmp" and other is not None and ops[0].type == X86_OP_REG and other.type == X86_OP_IMM \
            and other.imm == 0:
        how = "condition"
    else:
        how = "compared"
    sign = flags_read(after)
    return f"{how} {sign}" if sign else how


def tested_next(after) -> bool:
    """Whether the first of the instructions `after` that reads or sets the flags reads them: a branch, setcc or cmov."""
    for nxt in list(after or ())[:SIGN_LOOK]:
        n = mnemonic(nxt)
        if n.startswith(("j", "set", "cmov")):
            return n != "jmp"
        if n in ("call", "ret") or writes_flags(nxt):
            return False
    return False


def is_arg(v):
    return isinstance(v, tuple) and len(v) > 0 and v[0] == "arg"


def signed32(v):
    return v - (1 << 32) if v >= 0x80000000 else v


def is_ret(v):
    return isinstance(v, tuple) and len(v) > 0 and v[0] == "ret"


def carried(v):
    """The call's result an argument value carries (the walk keeps what a call computes from one
    argument as that argument, the call last in its `through`: ("xmm0", call) for the float it
    returns), as the ("ret", call, register, conv, width) it also is; None for any other value."""
    if not (is_arg(v) and len(v) > 5 and v[5] and isinstance(v[5][-1], tuple)):
        return None
    t = v[5][-1]
    target, reg = (t[1], "xmm0") if t[0] == "xmm0" else (t, "rax")
    return ("ret", target, reg, v[3], v[4] if v[4] is not None else (16 if reg == "xmm0" else 8))


def narrow(v, size):
    """A call's result read at `size` bytes (`mov cl, al` reads one). After a conversion or a setcc
    the register holds a new value: its width is no longer the result's (`test rax, rax; setne dl`
    reads all eight bytes of a pointer), so it stays as it was."""
    if not size or any(c in CONV.values() or c.startswith("set") for c in v[3]):
        return v
    return ("ret", v[1], v[2], v[3], min(v[4], size))


def converted(v, conv):
    """A call's result after a conversion or a test (`cvtdq2ps`, `setne`)."""
    return ("ret", v[1], v[2], v[3] + (conv,), v[4])


def widened(v, m, src_size, dst_size):
    """A call's result (or a member) read `src_size` bytes wide into a register `dst_size` wide:
    `movzx` widens it unsigned, `movsx` / `movsxd` signed (the sign of a narrow integer)."""
    v = narrow(v, src_size)
    ext = {"movzx": "zext", "movsx": "sext", "movsxd": "sext"}.get(m) if src_size < dst_size else None
    return converted(v, ext) if ext and v[3][-1:] != (ext,) else v


def reg_size(name: str) -> int:
    """The width in bytes a register's name reads (al 1, ax 2, eax 4, rax 8, r8d 4; xmm 16)."""
    if name.startswith(("xmm", "ymm")):
        return 16
    if name.startswith("r") and name[1:2].isdigit():
        return {"b": 1, "w": 2, "d": 4}.get(name[-1], 8)
    if len(name) == 3 and name.startswith("r"):
        return 8
    if len(name) == 3 and name.startswith("e"):
        return 4
    return 1 if name.endswith(("l", "h")) else 2


def hex_or_text(x) -> str:
    return f"{x:#x}" if isinstance(x, int) else str(x)


def owner_json(o) -> Dict:
    if o[0] == "global":                          # the object at [[*g + p1] + p2] ...
        return {"of": "global", "global": f"{o[1]:#x}", "path": [hex_or_text(x) for x in o[2]]}
    if o[0] == "self":
        return {"of": "self", "offset": f"{o[1]:#x}"}
    if len(o) > 2:
        return {"of": "arg", "arg": o[1], "offset": f"{o[2]:#x}"}
    return {"of": "arg", "arg": o[1]}


def target_json(t) -> Dict:
    kind = t[0]
    if kind == "call":
        return {"kind": "call", "function": t[1]}
    if kind == "slot":
        return {"kind": "slot", "slot": t[1]}
    if kind == "table":
        return {"kind": "table", "owner": owner_json(t[1]), "slot": t[2],
                "function": f"{t[3]:#x}" if t[3] is not None else None, "in_loop": t[4]}
    if kind == "indirect":
        return {"kind": "indirect", "operand": t[1]}
    if kind == "field":
        return {"kind": "field", "owner": t[1], "offset": f"{t[2]:#x}"}
    if kind == "path":
        return {"kind": "path", "owner": t[1], "member": f"{t[2]:#x}", "offset": f"{t[3]:#x}"}
    if kind == "result":
        return {"kind": "result"}
    if kind == "output":                            # what a call left in a frame area it was given
        return {"kind": "output", "call": target_json(t[1]), "via": t[2], "offset": f"{t[3]:#x}"}
    return {"kind": "global", "global": t[1], "offsets": [hex_or_text(x) for x in t[2:]]}



def through_json(through) -> list:
    """The calls a value went through, by name: a call itself (kept so a result is known as that
    call's return) is printed as Values.describe prints it."""
    return [x if isinstance(x, str) else Values.describe(x) for x in through]


class Values:
    """Value forms, linear arithmetic over the top and base, exact flags, and names (a mixin of
    ArgFlow: `self.r` is its reader, `self.base` the image base)."""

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
        """A call target in a value's `through` list (("xmm0", target): its float result)."""
        if target[0] == "xmm0":
            return f"{Values.describe(target[1])} (xmm0)"
        if target[0] == "output":
            return f"{Values.describe(target[1])} output [{target[2]}]+{target[3]:#x}"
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

    @staticmethod
    def stride(first, again, back: bool):
        """A loop's cursor (roadmap 1.3's limit): the one register that holds the same global path
        at a place's first arrival and at a later one that came back over a loop's edge (`back`;
        two branches meeting with two displacements are no loop), moved there by a constant. The later arrival with that register at every element: "8i" when it started at
        the path's own displacement 0 and moves 8 bytes a pass ("0x10+8i" from 0x10, "0x18-8i"
        moving back). None when no register, or more than one, moved so."""
        if not back:
            return None
        moved = []
        for r in REGISTERS:
            a, b = first.get(r), again.get(r)
            if a and b and a[0] == b[0] == "gp" and a[1:3] == b[1:3] and isinstance(a[3], int) \
                    and isinstance(b[3], int) and a[3] != b[3]:
                moved.append((r, a[3], b[3] - a[3]))
        if len(moved) != 1:
            return None
        r, p0, d = moved[0]
        out = dict(again)
        out[r] = ("gp", again[r][1], again[r][2], f"{d}i" if p0 == 0 else f"{p0:#x}{d:+d}i")
        return out

    @staticmethod
    def counters(again, before) -> List[str]:
        """A loop's counters (roadmap 1.4, limit E): the registers that, coming back over a loop's
        edge, hold a constant other than one the place held when it was reached `before` (a count
        one up, a flag the loop set). At the place they hold one or the other on some pass, so the
        walk holds neither: a compare of a counter with its bound decides nothing (the loop's exit
        is walked), and no test chose its value."""
        return [r for r in REGISTERS if (v := again.get(r)) and v[0] == "imm"
                and any((w := old.get(r)) and w[0] == "imm" and w[1] != v[1] for old in before)]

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

    @staticmethod
    def put(st, loc, value):
        st[loc] = value
        st[("gen", loc)] = st.get("_gen", 0)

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
        """Exact flags when the operands are known: (zero, sign, carry, overflow).

        Two constants are computed as the processor does, at the operand's width (a 32-bit compare
        of -1 with -10000 is not below it). A value with the top or the base in it is an address or
        a small count, which does not wrap. An address in the image or in the frame is not zero, nor
        negative, wherever the loader puts the image and the stack (a 64-bit test of it, or a 64-bit
        compare with zero)."""
        st.pop("_flags", None)
        if m == "neg" and len(ops) == 1 and ops[0].type == X86_OP_REG:
            x = self.lin(st.get(_norm(insn.reg_name(ops[0].reg))))
            v = self.const(x, st)
            if v is not None and v.denominator == 1:
                st["_flags"] = self.exact(0, int(v), "sub", ops[0].size) if x[0] == x[1] == 0 \
                    else (-v == 0, -v < 0, v != 0, False)
            return
        if m not in ("cmp", "test", "sub", "add") or len(ops) != 2:
            return
        if ops[0].type == X86_OP_REG and ops[0].size == 8 and (
                (m == "test" and ops[1].type == X86_OP_REG and ops[1].reg == ops[0].reg)
                or (m == "cmp" and ops[1].type == X86_OP_IMM and ops[1].imm == 0)):
            v = st.get(_norm(insn.reg_name(ops[0].reg)))
            if v and v[0] in ("rip", "addr", "fp", "cstr"):
                st["_flags"] = (False, False, False, False)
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
        plain = x[0] == x[1] == 0 and y[0] == y[1] == 0     # two constants
        if m == "test":
            if ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG and ops[0].reg == ops[1].reg:
                v = self.const(x, st)
                if v is not None and v.denominator == 1:
                    st["_flags"] = self.exact(int(v), int(v), "and", ops[0].size) if plain \
                        else (v == 0, v < 0, False, False)
            return
        if plain:
            if x[2].denominator == 1 and y[2].denominator == 1:
                st["_flags"] = self.exact(int(x[2]), int(y[2]), "sub" if m in ("cmp", "sub") else "add",
                                          ops[0].size)
            return
        d = self.const(tuple(p - q for p, q in zip(x, y)) if m in ("cmp", "sub")
                       else tuple(p + q for p, q in zip(x, y)), st)
        if d is not None and m in ("cmp", "sub"):
            st["_flags"] = (d == 0, d < 0, d < 0, False)    # addresses and small counts: no wrap
        elif d is not None:
            st["_flags"] = (d == 0, d < 0, False, False)

    @staticmethod
    def exact(a: int, b: int, op: str, size: int):
        """The flags `op` (sub, add, and) of two constants sets at `size` bytes, as (ZF, SF, CF, OF)."""
        bits = 8 * size
        mask = (1 << bits) - 1
        ua, ub = a & mask, b & mask
        sa = ua - (1 << bits) if ua >> (bits - 1) else ua
        sb = ub - (1 << bits) if ub >> (bits - 1) else ub
        if op == "sub":
            r, c, s = (ua - ub) & mask, ua < ub, sa - sb
        elif op == "add":
            r, c, s = (ua + ub) & mask, ua + ub > mask, sa + sb
        else:
            r, c, s = ua & ub, False, 0
        return (r == 0, bool(r >> (bits - 1)), c, not -(1 << (bits - 1)) <= s < (1 << (bits - 1)))

    def decide(self, m, st):
        """Whether a conditional jump is taken, when its flags are known."""
        f = st.get("_flags")
        if f is None:
            return None
        z, s, c, o = f
        return {"je": z, "jne": not z, "js": s, "jns": not s, "jb": c, "jae": not c,
                "jbe": c or z, "ja": not c and not z, "jl": s != o, "jge": s == o,
                "jle": z or s != o, "jg": not z and s == o}.get(m)

    def arith(self, insn, m, ops, st):
        """Linear arithmetic over the stack top and base (an inlined lua_remove computes its slot so)."""
        if len(ops) == 1 and ops[0].type == X86_OP_REG and m in ("neg", "inc", "dec"):
            d = _norm(insn.reg_name(ops[0].reg))
            x = self.lin(st.get(d))
            if x is not None:
                st[d] = self.mk(*(-y for y in x)) if m == "neg" else \
                    self.mk(x[0], x[1], x[2] + (1 if m == "inc" else -1))   # a count one up or down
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
        if m == "movsxd" and y[0] == y[1] == 0 and y[2].denominator == 1:
            st[d] = ("imm", signed32(int(y[2]) & 0xFFFFFFFF))   # a 32-bit constant, sign-extended
            return True
        if m in ("movsxd",) or (m == "mov" and src.type == X86_OP_REG):
            st[d] = self.mk(*y)
            return True
        if x is None:
            return False
        if m in ("and", "or", "xor") and x[0] == x[1] == y[0] == y[1] == 0 \
                and x[2].denominator == 1 and y[2].denominator == 1:
            a, b, mask = int(x[2]), int(y[2]), (1 << (8 * ops[0].size)) - 1
            got = (a & b) if m == "and" else (a | b) if m == "or" else (a ^ b)
            st[d] = ("imm", got & mask)                 # two constants: the constant they make
            return True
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

    def rebase(self, st, delta):
        """The top moved by delta bytes: values measured from it now sit delta further down."""
        for k, v in list(st.items()):
            if isinstance(v, tuple) and v and v[0] == "topv":
                st[k] = ("topv", v[1] - delta)
            elif isinstance(v, tuple) and v and v[0] == "lin" and v[1] != 0:
                st[k] = self.mk(v[1], v[2], v[3] - v[1] * delta)

    def constant(self, insn, op, m) -> str:
        """The image constant a rip-relative operand reads, as a build-neutral string."""
        at = insn.address - self.base + insn.size + op.mem.disp
        if m.endswith("ss"):
            return f"{struct.unpack('<f', self.r.pe.read(at, 4))[0]:.9g}"
        if m.endswith("sd"):
            return f"{struct.unpack('<d', self.r.pe.read(at, 8))[0]:.17g}"
        n = min(op.size, 8) or 8
        return f"{int.from_bytes(self.r.pe.read(at, n), 'little'):#x}"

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

    def output_of(self, key, st):
        """A frame address inside an area a call was given the address of (roadmap 1.4), that
        nothing has stored into since: ("output", the call, the register that held the area's
        address, the offset into it), what the call left there. The most recent such call, where
        areas meet; None for any other address."""
        best = None
        for k2, v in st.items():
            if isinstance(k2, tuple) and k2[0] == "out" and k2[1] <= key[1] < v[2] \
                    and st.get(("wrote", key[1]), -1) < v[3] and (best is None or v[3] > best[1][3]):
                best = (k2, v)
        if best is None:
            return None
        (_o, off), (target, reg, _end, _since) = best
        return ("output", target, reg, key[1] - off)

    def buffer_value(self, key, st):
        """A load from inside a frame buffer an argument was converted into."""
        for k2, v in st.items():
            if isinstance(k2, tuple) and k2[0] == "buf" and k2[1] <= key[1] < k2[1] + BUF_SPAN and is_arg(v):
                return v
        return None
