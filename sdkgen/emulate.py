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

`Program` runs a whole function with everything it calls, as the static initializers of the
exe do before the game starts: it writes the image's memory too, and it reads of the image only
what cannot change (a section the loader maps read-only) or what it wrote itself.
"""

from __future__ import annotations

from typing import Callable, Dict, FrozenSet, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from . import imports
from .insns import Decoder, Insn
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
    def __init__(self, pe, md: Optional[Decoder] = None):
        self.pe = pe
        self.base = pe.image_base
        if md is None:
            md = Decoder()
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
        elif m in ("adc", "sbb") and self.flags["c"] is not None:
            a, b = self.get(insn, ops[0]), self.get(insn, ops[1]) & mask
            v = a + b + self.flags["c"] if m == "adc" else a - b - self.flags["c"]
            self.flags = {"z": not v & mask, "c": v > mask or v < 0, "s": bool(v >> (8 * size - 1) & 1), "o": None}
            self.put(insn, ops[0], v & mask)
        elif m == "not":                             # leaves the flags
            self.put(insn, ops[0], ~self.get(insn, ops[0]) & mask)
        elif m == "imul" and len(ops) > 1:
            v = _signed(self.get(insn, ops[-2]), size) * _signed(self.get(insn, ops[-1]) & mask, size)
            self.flags = {"z": None, "c": None, "s": None, "o": None}
            self.put(insn, ops[0], v & mask)
        elif m in ("imul", "mul") and size >= 4:     # rdx:rax: rax by the operand
            a, b = self.reg["rax"] & mask, self.get(insn, ops[0])
            v = _signed(a, size) * _signed(b, size) if m == "imul" else a * b
            self.flags = {"z": None, "c": None, "s": None, "o": None}
            self.reg["rax"], self.reg["rdx"] = v & mask, v >> 8 * size & mask
        elif m == "cdq":                             # edx: the sign of eax
            self.reg["rdx"] = _mask(4) if self.reg["rax"] >> 31 & 1 else 0
        elif m == "cdqe":                            # rax: eax, its sign kept
            self.reg["rax"] = _signed(self.reg["rax"] & _mask(4), 4) & _mask(8)
        elif m == "idiv" and size == 4:              # edx:eax by the operand, toward zero
            by = _signed(self.get(insn, ops[0]), 4)
            v = _signed((self.reg["rdx"] & _mask(4)) << 32 | self.reg["rax"] & _mask(4), 8)
            q = abs(v) // abs(by) * (1 if (v < 0) == (by < 0) else -1) if by else 1 << 31
            if not -(1 << 31) <= q < 1 << 31:
                raise EmuError("a division that faults")
            self.flags = {"z": None, "c": None, "s": None, "o": None}
            self.reg["rax"], self.reg["rdx"] = q & _mask(4), (v - q * by) & _mask(4)
        elif m in ("bt", "bts", "btr", "btc") and ops[0].type == X86_OP_REG:     # in memory, a bit may lie beyond the operand
            n, a = self.get(insn, ops[1]) % (8 * size), self.get(insn, ops[0])
            self.flags = {"z": self.flags["z"], "c": bool(a >> n & 1), "s": None, "o": None}
            if m != "bt":
                self.put(insn, ops[0], a | 1 << n if m == "bts" else a & ~(1 << n) & mask if m == "btr" else a ^ 1 << n)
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


_STACK, _TEB, _TLS = 0x7FF000000000, 0x7FE000000000, 0x7FE000001000      # a Program's own memory, outside any image
_WHOLE = ("movups", "movaps", "movupd", "movapd", "movdqu", "movdqa", "lddqu")
_LOW = {"movss": 4, "movsd": 8, "movd": 4, "movq": 8}


class Program(Emu):
    """A function run to its return, its calls followed. Its stack is empty, its registers hold nothing it
    should read, and a call of an import raises EmuError, save memset and those of QUIET, whose effect is
    known. A vector register holds 16 bytes, each a number or None: a copy of memory nobody wrote (a
    struct's padding) stays unknown, and only reading it as a number raises.

    With `first`, the function runs as the first of the process: the image's writable memory holds what the
    loader puts there, and every byte of it read before the run wrote it is kept in `assumed`, for the
    caller to judge. The thread's storage is the TLS directory's template."""

    WRITABLE = 0x80000000                            # IMAGE_SCN_MEM_WRITE
    QUIET = {"EnterCriticalSection": None, "LeaveCriticalSection": None, "AcquireSRWLockExclusive": None,
             "ReleaseSRWLockExclusive": None, "WakeAllConditionVariable": None, "_crt_atexit": 0,
             "_register_onexit_function": 0, "_initialize_onexit_table": 0}      # -> what it returns

    def __init__(self, pe, md: Optional[Decoder] = None, insns: Optional[Dict[int, Insn]] = None, first: bool = False,
                 quiet: FrozenSet[int] = frozenset()):
        super().__init__(pe, md)
        self.insns = {} if insns is None else insns  # the decoded instructions, shared by the runs of one image
        self.xmm: Dict[str, List[Optional[int]]] = {}
        self.first, self.quiet = first, quiet        # quiet: functions that change nothing the run reads
        self.assumed: Set[int] = set()               # rvas
        if first:
            block, data = _TLS + 0x100, pe.tls_template()
            for slot in range(4):                    # the exe's block, whatever its index
                self.give(_TLS + 8 * slot, 8, block)
            self.mem.update((block + i, ch) for i, ch in enumerate(data))

    def put_bytes(self, addr: int, data: bytes) -> None:
        self.mem.update((addr + i, ch) for i, ch in enumerate(data))

    def call(self, rva: int, limit: int = 1 << 20) -> None:
        """Run the function at `rva` to the return that ends it."""
        top = self.reg["rsp"] = _STACK
        self.pc, insns = rva, self.insns
        self.store(top, 8, 0)
        for _ in range(limit):
            insn = insns.get(self.pc)
            if insn is None:
                insn = next(self.md.disasm(self.pe.read(self.pc, 16), self.base + self.pc, 1), None)
                if insn is None or not self.pe.is_exec(self.pc):
                    raise EmuError(f"no code at {self.pc:#x}")
                insns[self.pc] = insn
            m = mnemonic(insn)
            if m == "call":
                to = self._target(insn)
                if to is not None:
                    self.reg["rsp"] -= 8
                    self.store(self.reg["rsp"], 8, self.base + self.pc + insn.size)
                self.pc = self.pc + insn.size if to is None else to
                continue
            if m == "jmp":
                to = self._target(insn)
                if to is not None:
                    self.pc = to
                    continue
            elif m != "ret":
                self.pc = self.step(insn, m)
                continue
            at = self.reg["rsp"]                     # a return, or an import jumped to that is done
            if at == top:
                return
            self.pc = self.load(at, 8) - self.base
            self.reg["rsp"] = at + 8
        raise EmuError("too many instructions")

    def _target(self, insn) -> Optional[int]:
        """Where a call or an indirect jump goes, or None where it was an import and is done."""
        op = insn.operands[0]
        if op.type == X86_OP_IMM:
            to = op.imm - self.base
            return None if to in self.quiet else to
        name = imports.name_of(self.pe, imports.slot_of(insn, insn.address - self.base))
        if name is None:
            return self.get(insn, op) - self.base
        if name in self.QUIET:
            if self.QUIET[name] is not None:
                self.reg["rax"] = self.QUIET[name]
            return None
        if name != "memset" or self.reg["r8"] > 1 << 20:
            raise EmuError(f"a call of the import {name}")
        to = self.reg["rax"] = self.reg["rcx"]
        self._keep(to, [self.reg["rdx"] & 0xFF] * self.reg["r8"])
        return None

    # -- memory --------------------------------------------------------------------------
    def _bytes(self, addr: int, size: int) -> List[Optional[int]]:
        """What lies at an address: what the code wrote, else the image's own bytes where they cannot
        change, else None."""
        got = [self.mem.get(addr + i) for i in range(size)]
        if None in got:
            rva = addr - self.base
            s = self.pe.section_of(rva) if rva >= 0 else None
            if s is not None and (self.first or not s.flags & self.WRITABLE):
                own = self.pe.read(rva, size)
                if s.flags & self.WRITABLE:
                    self.assumed.update(rva + i for i, g in enumerate(got) if g is None)
                got = [g if g is not None or i >= len(own) else own[i] for i, g in enumerate(got)]
        return got

    def _keep(self, addr: int, data: List[Optional[int]]) -> None:
        for i, ch in enumerate(data):
            if ch is None:
                self.mem.pop(addr + i, None)
                self.written.pop(addr + i, None)
            else:
                self.mem[addr + i] = self.written[addr + i] = ch

    def load(self, addr: int, size: int) -> int:
        got = self._bytes(addr, size)
        if None in got:
            raise EmuError(f"a read of memory not given: {addr:#x}")
        return int.from_bytes(bytes(got), "little")

    def _addr(self, insn, op) -> int:
        if op.mem.segment:
            if self.first and insn.reg_name(op.mem.segment) == "gs" and op.mem.disp == 0x58 \
                    and not op.mem.base and not op.mem.index:      # the thread's array of TLS blocks
                self.give(_TEB, 8, _TLS)
                return _TEB
            raise EmuError("a segment's memory")
        if op.mem.base == X86_REG_RIP:
            return insn.address + insn.size + op.mem.disp
        return super()._addr(insn, op)

    def get(self, insn, op) -> int:
        if op.type == X86_OP_MEM:
            return self.load(self._addr(insn, op), op.size)
        return super().get(insn, op)

    # -- vector registers ------------------------------------------------------------------
    def _vector(self, insn, op, size: int) -> List[Optional[int]]:
        """The low `size` bytes of an operand: memory, a vector register or a plain one."""
        if op.type == X86_OP_MEM:
            return self._bytes(self._addr(insn, op), size)
        name = insn.reg_name(op.reg)
        if name.startswith("xmm"):
            return self.xmm.get(name, [None] * 16)[:size]
        return list(self.get(insn, op).to_bytes(size, "little"))

    def step(self, insn, m: str) -> int:
        ops = insn.operands
        if m in _WHOLE or m in _LOW and len(ops) == 2:
            size = _LOW.get(m, 16)
            v, to = self._vector(insn, ops[1], size), ops[0]
            name = insn.reg_name(to.reg) if to.type == X86_OP_REG else None
            if name is None:
                self._keep(self._addr(insn, to), v)
            elif name.startswith("xmm"):             # between registers movss and movsd keep the rest
                part = m in ("movss", "movsd") and ops[1].type == X86_OP_REG
                self.xmm[name] = v + (self._vector(insn, to, 16)[size:] if part else [0] * (16 - size))
            elif None in v:
                raise EmuError(f"{m} of bytes nobody wrote")
            else:
                self.put(insn, to, int.from_bytes(bytes(v), "little"))
        elif m in ("xorps", "xorpd", "pxor") and ops[1].type == X86_OP_REG and ops[1].reg == ops[0].reg:
            self.xmm[insn.reg_name(ops[0].reg)] = [0] * 16
        elif m in ("and", "or") and ops[1].type == X86_OP_IMM and \
                ops[1].imm & _mask(ops[0].size) == (0 if m == "and" else _mask(ops[0].size)):
            self.flags = {"z": m == "and", "c": False, "s": m == "or", "o": False}
            self.put(insn, ops[0], ops[1].imm)       # whatever it held
        else:
            return super().step(insn, m)
        return self.pc + insn.size
