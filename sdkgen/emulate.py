# SPDX-License-Identifier: MIT
"""Just enough x86-64 to run small pieces of the exe's own code on chosen inputs.

Reading a function says what it can do; running it says what it does for an
input. sdkgen runs code where that is the more certain answer: which type tags a
Lua type predicate accepts (luaforms.predicate_tags), and, in the tests, the
engine's string hash.

Registers and memory hold only what the caller gives, what the code writes and,
read-only, the exe's own bytes (rip-relative loads). Reading any other memory, an
instruction this module does not run, a branch or conditional move on a flag it
does not keep, or a call (unless the caller asks to stop there) raises EmuError:
the answer is then unknown, never guessed. Arithmetic keeps the zero, carry, sign
and overflow flags; shifts and rotates drop them.
"""

from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from .vtables import mnemonic

M64 = (1 << 64) - 1

REGS: Dict[str, Tuple[str, int]] = {}
for _full, (_d, _w, _b) in {"rax": ("eax", "ax", "al"), "rbx": ("ebx", "bx", "bl"), "rcx": ("ecx", "cx", "cl"),
                            "rdx": ("edx", "dx", "dl"), "rsi": ("esi", "si", "sil"), "rdi": ("edi", "di", "dil"),
                            "rbp": ("ebp", "bp", "bpl"), "rsp": ("esp", "sp", "spl")}.items():
    REGS.update({_full: (_full, 8), _d: (_full, 4), _w: (_full, 2), _b: (_full, 1)})
for _n in range(8, 16):
    REGS.update({f"r{_n}": (f"r{_n}", 8), f"r{_n}d": (f"r{_n}", 4), f"r{_n}w": (f"r{_n}", 2),
                 f"r{_n}b": (f"r{_n}", 1)})

# condition -> (flags it needs, test on (zero, carry, sign, overflow))
_COND: Dict[str, Tuple[str, Callable[[bool, bool, bool, bool], bool]]] = {
    "e": ("z", lambda z, c, s, o: z), "z": ("z", lambda z, c, s, o: z),
    "ne": ("z", lambda z, c, s, o: not z), "nz": ("z", lambda z, c, s, o: not z),
    "a": ("zc", lambda z, c, s, o: not z and not c), "ae": ("c", lambda z, c, s, o: not c),
    "nb": ("c", lambda z, c, s, o: not c), "b": ("c", lambda z, c, s, o: c), "c": ("c", lambda z, c, s, o: c),
    "be": ("zc", lambda z, c, s, o: z or c),
    "l": ("so", lambda z, c, s, o: s != o), "ge": ("so", lambda z, c, s, o: s == o),
    "le": ("zso", lambda z, c, s, o: z or s != o), "g": ("zso", lambda z, c, s, o: not z and s == o),
    "s": ("s", lambda z, c, s, o: s), "ns": ("s", lambda z, c, s, o: not s),
}


class EmuError(Exception):
    """The emulator cannot say what the code does."""


def _mask(size: int) -> int:
    return (1 << (8 * size)) - 1


def _signed(v: int, size: int) -> int:
    bits = 8 * size
    return v - (1 << bits) if v >> (bits - 1) & 1 else v


class Emu:
    def __init__(self, pe, md: Optional[Cs] = None):
        self.pe = pe
        self.base = pe.image_base
        if md is None:
            md = Cs(CS_ARCH_X86, CS_MODE_64)
            md.detail = True
        self.md = md
        self.reg: Dict[str, int] = {full: 0 for full, size in REGS.values() if size == 8}
        self.mem: Dict[int, int] = {}
        self.written: Dict[int, int] = {}            # every byte the code stored
        self.flags: Dict[str, Optional[bool]] = {"z": None, "c": None, "s": None, "o": None}
        self.pc = 0

    # -- state ---------------------------------------------------------------------------
    def give(self, addr: int, size: int, value: int) -> None:
        """Memory the code may read: `size` bytes of `value` at `addr`."""
        for i, ch in enumerate((value & _mask(size)).to_bytes(size, "little")):
            self.mem[addr + i] = ch

    def load(self, addr: int, size: int) -> int:
        if not all(addr + i in self.mem for i in range(size)):
            raise EmuError(f"a read of memory not given: {addr:#x}")
        return int.from_bytes(bytes(self.mem[addr + i] for i in range(size)), "little")

    def store(self, addr: int, size: int, value: int) -> None:
        for i, ch in enumerate((value & _mask(size)).to_bytes(size, "little")):
            self.mem[addr + i] = ch
            self.written[addr + i] = ch

    def _addr(self, insn, op) -> int:
        m = op.mem
        if m.base == X86_REG_RIP:
            if mnemonic(insn) == "lea":                # an address in the image, reaching no memory
                return insn.address + insn.size + m.disp
            raise EmuError("rip-relative address")
        a = self.reg[REGS[insn.reg_name(m.base)][0]] if m.base else 0
        if m.index:
            a += self.reg[REGS[insn.reg_name(m.index)][0]] * m.scale
        return (a + m.disp) & M64

    def get(self, insn, op) -> int:
        if op.type == X86_OP_REG:
            name = insn.reg_name(op.reg)
            if name not in REGS:
                raise EmuError(f"register {name}")
            full, size = REGS[name]
            return self.reg[full] & _mask(size)
        if op.type == X86_OP_IMM:
            return op.imm & _mask(op.size)
        if op.mem.base == X86_REG_RIP:                # the exe's own bytes, read-only
            rva = insn.address - self.base + insn.size + op.mem.disp
            data = self.pe.read(rva, op.size)
            if len(data) != op.size:
                raise EmuError(f"rip-relative read outside the image: {rva:#x}")
            return int.from_bytes(data, "little")
        return self.load(self._addr(insn, op), op.size)

    def put(self, insn, op, value: int) -> None:
        if op.type == X86_OP_MEM:
            self.store(self._addr(insn, op), op.size, value)
            return
        name = insn.reg_name(op.reg)
        if name not in REGS:
            raise EmuError(f"register {name}")
        full, size = REGS[name]
        if size >= 4:                                # a 32-bit write clears the upper half
            self.reg[full] = value & _mask(size)
        else:
            m = _mask(size)
            self.reg[full] = (self.reg[full] & ~m & M64) | (value & m)

    def cond(self, cc: str) -> bool:
        if cc not in _COND:
            raise EmuError(f"condition {cc}")
        need, test = _COND[cc]
        if any(self.flags[f] is None for f in need):
            raise EmuError(f"a branch on flags not kept ({cc})")
        return test(*(bool(self.flags[f]) for f in "zcso"))

    # -- running ---------------------------------------------------------------------------
    def run(self, pc: int, stop: Optional[Callable] = None, limit: int = 4000):
        """Run from `pc` to a `ret` (returns None) or to an instruction `stop` accepts (returns
        it, not run). A call, unless `stop` accepts it, raises EmuError."""
        self.pc = pc
        for _ in range(limit):
            code = self.pe.read(self.pc, 16)
            insn = next(self.md.disasm(code, self.base + self.pc), None)
            if insn is None:
                raise EmuError(f"no code at {self.pc:#x}")
            if stop is not None and stop(insn):
                return insn
            m = mnemonic(insn)
            if m == "ret":
                return None
            if m == "call":
                raise EmuError(f"a call at {self.pc:#x}")
            self.pc = self.step(insn, m)
        raise EmuError("too many instructions")

    def step(self, insn, m: str) -> int:
        ops, nxt = insn.operands, self.pc + insn.size
        size = ops[0].size if ops else 0
        mask = _mask(size) if size else 0
        if m in ("mov", "movzx", "movabs"):
            self.put(insn, ops[0], self.get(insn, ops[1]))
        elif m in ("movsx", "movsxd"):
            v = _signed(self.get(insn, ops[1]), ops[1].size)
            self.put(insn, ops[0], v & mask)
        elif m == "lea":
            self.put(insn, ops[0], self._addr(insn, ops[1]))
        elif m in ("add", "sub", "cmp", "xor", "and", "or", "test"):
            a, b = self.get(insn, ops[0]), self.get(insn, ops[1]) & mask
            if ops[1].type == X86_OP_IMM:            # sign-extended to the operand size
                b = _signed(ops[1].imm & _mask(ops[1].size), ops[1].size) & mask
            if m == "add":
                v = a + b
                c = v > mask
                o = (_signed(a, size) + _signed(b, size)) != _signed(v & mask, size)
            elif m in ("sub", "cmp"):
                v = a - b
                c = a < b
                o = (_signed(a, size) - _signed(b, size)) != _signed(v & mask, size)
            else:
                v = {"xor": a ^ b, "and": a & b, "or": a | b, "test": a & b}[m]
                c = o = False
            v &= mask
            self.flags = {"z": v == 0, "c": c, "s": bool(v >> (8 * size - 1) & 1), "o": o}
            if m not in ("cmp", "test"):
                self.put(insn, ops[0], v)
        elif m in ("inc", "dec", "neg"):
            a = self.get(insn, ops[0])
            if m == "neg":
                v = (-a) & mask
                self.flags = {"z": v == 0, "c": a != 0, "s": bool(v >> (8 * size - 1) & 1),
                              "o": a == 1 << (8 * size - 1)}
            else:
                v = (a + (1 if m == "inc" else -1)) & mask
                self.flags = {"z": v == 0, "c": self.flags["c"], "s": bool(v >> (8 * size - 1) & 1),
                              "o": _signed(v, size) != _signed(a, size) + (1 if m == "inc" else -1)}
            self.put(insn, ops[0], v)
        elif m in ("rol", "ror", "shl", "shr", "sar"):
            a, bits = self.get(insn, ops[0]), 8 * size
            n = self.get(insn, ops[1]) & (63 if bits == 64 else 31)
            if m == "rol":
                v = ((a << (n % bits)) | (a >> ((bits - n % bits) % bits))) & mask
            elif m == "ror":
                v = ((a >> (n % bits)) | (a << ((bits - n % bits) % bits))) & mask
            elif m == "shl":
                v = (a << n) & mask
            elif m == "shr":
                v = a >> n
            else:
                v = (_signed(a, size) >> n) & mask
            self.flags = {"z": None, "c": None, "s": None, "o": None}
            self.put(insn, ops[0], v)
        elif m.startswith("set"):
            self.put(insn, ops[0], 1 if self.cond(m[3:]) else 0)
        elif m.startswith("cmov"):
            take = self.cond(m[4:])
            self.put(insn, ops[0], self.get(insn, ops[1] if take else ops[0]))
        elif m == "push":
            self.reg["rsp"] = (self.reg["rsp"] - 8) & M64
            self.store(self.reg["rsp"], 8, self.get(insn, ops[0]))
        elif m == "pop":
            v = self.load(self.reg["rsp"], 8)
            self.reg["rsp"] = (self.reg["rsp"] + 8) & M64
            self.put(insn, ops[0], v)
        elif m == "jmp":
            if not ops or ops[0].type != X86_OP_IMM:
                raise EmuError("an indirect jmp")
            return ops[0].imm - self.base
        elif m.startswith("j"):
            if not ops or ops[0].type != X86_OP_IMM:
                raise EmuError("an indirect branch")
            return ops[0].imm - self.base if self.cond(m[1:]) else nxt
        elif m not in ("nop", "int3"):
            raise EmuError(f"the emulator does not run `{m} {insn.op_str}`")
        if m == "int3":
            raise EmuError("int3")
        return nxt
