# SPDX-License-Identifier: MIT
"""Decoded instructions, small enough to keep by the million.

capstone's own instruction object holds its whole detail record, about 5 KB, and reads every field through
ctypes each time it is asked. The scan keeps every block its walks read, so those objects held most of its
memory and their fields most of its time. An `Insn` here has the fields the generator reads, with the values
capstone gives (tests/test_insns.py compares the two over random bytes and over both exes), as plain Python
values: about 100 bytes, its text and operands shared with every instruction of the same bytes.

One field is put right: of many stores capstone says that they read their memory (`movups [rcx], xmm0`, `setb [rcx]`,
`rol [rcx], 8`), and of `test [rcx], 1` that it does nothing to it. So what those do to a first operand that is memory is
taken from their names (READ, WRITE, CHANGE).

`Decoder` stands in for `capstone.Cs`. An x86 instruction's length is settled by its own bytes, so no
instruction's bytes begin another's: the bytes at a place that an instruction already decoded has are that
instruction, wherever they lie. Two kinds have a number that hardly ever comes back, or whose meaning
depends on where they lie: a relative branch and an operand relative to rip. Of those the bytes before the
number (and after it, an immediate) are kept with the rest of what capstone said, and the number is put in
(`_Branch`, `_Rip`). capstone itself decodes each distinct encoding once.
"""

from __future__ import annotations

import sys
from typing import Dict, Iterator, List, Optional, Tuple

from capstone import CS_AC_READ, CS_AC_WRITE, CS_ARCH_X86, CS_ERR_OK, CS_MODE_64, Cs, CsError
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_REG_ENDING, X86_REG_RIP, X86_GRP_BRANCH_RELATIVE

_LENGTHS = (3, 4, 5, 2, 7, 8, 1, 6, 9, 10, 11, 12, 13, 14, 15)      # the common ones first
# instructions, by how their names begin, that only read a first operand that is memory, only write it, or change what it holds
READ = ("test", "cmps")
WRITE = ("mov", "vmov", "kmov", "vmaskmov", "vpmaskmov", "set", "pextr", "vpextr", "extractps", "vextract", "stmxcsr", "vstmxcsr", "fnstcw", "fst",
         "fist", "vcvtps2ph")
CHANGE = ("cmpxchg", "rol", "ror", "rcl", "rcr")


class Mem:
    """A memory operand's parts, by capstone's names."""
    __slots__ = ("segment", "base", "index", "scale", "disp")

    def __init__(self, segment: int, base: int, index: int, scale: int, disp: int):
        self.segment, self.base, self.index, self.scale, self.disp = segment, base, index, scale, disp


class Op:
    """An operand: its type, width and access, and capstone's union read each way (reg, imm, mem)."""
    __slots__ = ("type", "size", "access", "reg", "imm", "mem")

    def __init__(self, typ: int, size: int, access: int, reg: int, imm: int, mem: Mem):
        self.type, self.size, self.access, self.reg, self.imm, self.mem = typ, size, access, reg, imm, mem


class Insn:
    """One instruction. `regs_access` raises as capstone does where capstone cannot say."""
    __slots__ = ("address", "size", "mnemonic", "op_str", "operands", "prefix", "disp_offset", "_access")

    def __init__(self, address: int, form: Tuple):
        self.address = address
        self.size, self.mnemonic, self.op_str, self.operands, self.prefix, self.disp_offset, self._access = form

    def reg_name(self, reg: int, default: Optional[str] = None) -> Optional[str]:
        return _NAMES.get(reg, default)

    def regs_access(self) -> Tuple[Tuple[int, ...], Tuple[int, ...]]:
        """(the registers read, the registers written), implicit ones and the flags among them."""
        if type(self._access) is int:
            raise CsError(self._access)
        return self._access

    def __repr__(self) -> str:
        return f"<Insn {self.address:#x}: {self.mnemonic} {self.op_str}>"


def _names() -> Dict[int, str]:
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    return {r: sys.intern(n) for r in range(X86_REG_ENDING) if (n := md.reg_name(r)) is not None}


_NAMES = _names()
# shared by every Decoder of the process: what bytes decode to does not depend on the image
_FORMS: Dict[bytes, object] = {}        # an instruction's bytes -> its fields; those before its number -> a template
_OPS: Dict[Tuple, Op] = {}
_ACCESS: Dict[Tuple, Tuple] = {}


def _op(o, access: int) -> Op:
    v = o.value
    m = v.mem
    key = (o.type, o.size, access, m.segment, m.base, m.index, m.scale, m.disp)
    got = _OPS.get(key)
    if got is None:
        got = _OPS[key] = Op(o.type, o.size, access, v.reg, v.imm, Mem(m.segment, m.base, m.index, m.scale, m.disp))
    return got


def _access(mnem: str, k: int, o) -> int:
    """What an instruction does to its k-th operand."""
    if k or o.type != X86_OP_MEM:
        return o.access
    name = mnem.rpartition(" ")[2]                       # without a prefix ("lock cmpxchg")
    for names, does in ((READ, CS_AC_READ), (WRITE, CS_AC_WRITE), (CHANGE, CS_AC_READ | CS_AC_WRITE)):
        if name.startswith(names):
            return does
    return o.access


def _number(n: int) -> str:
    """A number as capstone writes it: decimal up to 9."""
    return f"{n:#x}" if n > 9 else str(n)


class _Branch:
    """A relative branch without its number: `at(code, pos, address)` puts in the one that lies there."""
    __slots__ = ("form", "off")

    def __init__(self, form: Tuple, off: int):
        self.form, self.off = form, off

    def at(self, code: bytes, pos: int, address: int) -> Optional[Tuple]:
        size, mnem, _text, (op,), prefix, disp, access = self.form
        if pos + size > len(code):
            return None
        rel = int.from_bytes(code[pos + self.off:pos + size], "little", signed=True)
        to = address + size + rel
        # capstone's union: the target's halves read as a memory operand's segment and base
        o = Op(op.type, op.size, op.access, to & 0xFFFFFFFF, to, Mem(to & 0xFFFFFFFF, to >> 32, 0, 0, 0))
        return size, mnem, _number(to), (o,), prefix, disp, access


class _Rip:
    """An instruction with an operand relative to rip, without its displacement, by the bytes after it."""
    __slots__ = ("off", "size", "tails")

    def __init__(self, off: int, size: int):
        self.off, self.size = off, size
        self.tails: Dict[bytes, Tuple] = {}              # -> (its fields, the operand's place, the text around)

    def at(self, code: bytes, pos: int, address: int) -> Optional[Tuple]:
        """None where the instruction is cut short; an empty tuple where its tail is a new one."""
        end = pos + self.size
        if end > len(code):
            return None
        got = self.tails.get(code[pos + self.off + 4:end])
        if got is None:
            return ()
        (size, mnem, _text, ops, prefix, disp_at, access), k, before, after = got
        d = int.from_bytes(code[pos + self.off:pos + self.off + 4], "little", signed=True)
        op, m = ops[k], ops[k].mem
        new = Op(op.type, op.size, op.access, op.reg, op.imm, Mem(m.segment, m.base, m.index, m.scale, d))
        text = f"{before}{'' if not d else ' + ' + _number(d) if d > 0 else ' - ' + _number(-d)}{after}"
        return size, mnem, text, (*ops[:k], new, *ops[k + 1:]), prefix, disp_at, access


def _keep(i, code: bytes) -> Tuple:
    """The fields of a CsInsn whose bytes are `code`, kept for every place its encoding comes back at."""
    form = _form(i)
    ops = form[3]
    if X86_GRP_BRANCH_RELATIVE in i.groups:
        off = i.imm_offset
        if len(ops) == 1 and ops[0].type == X86_OP_IMM and off + i.imm_size == i.size:
            _FORMS[code[:off]] = _Branch(form, off)
        return form
    rip = [k for k, o in enumerate(ops) if o.type == X86_OP_MEM and o.mem.base == X86_REG_RIP]
    if rip:
        text, (k, *_more) = form[2], rip
        at, end = text.index("[rip"), text.index("]")
        known = _FORMS.setdefault(code[:i.disp_offset], _Rip(i.disp_offset, i.size))
        known.tails[code[i.disp_offset + 4:]] = (form, k, text[:at + 4], text[end:])
        return form
    _FORMS[code] = form
    return form


def _form(i) -> Tuple:
    """An Insn's fields but its address, of a CsInsn."""
    try:
        read, written = i.regs_access()
        access = (tuple(read), tuple(written))
        access = _ACCESS.setdefault(access, access)
    except CsError as e:
        access = e.errno if e.errno != CS_ERR_OK else -1
    return i.size, sys.intern(i.mnemonic), i.op_str, tuple(_op(o, _access(i.mnemonic, k, o)) for k, o in enumerate(i.operands)), tuple(i.prefix), i.disp_offset, access


class Decoder:
    """capstone.Cs for x86-64 with detail, giving Insns."""

    def __init__(self):
        self._cs = Cs(CS_ARCH_X86, CS_MODE_64)
        self._cs.detail = True

    def disasm(self, code: bytes, offset: int, count: int = 0) -> Iterator[Insn]:
        """As Cs.disasm: the instructions of `code`, at `offset`, up to `count` of them (0: all), ending
        at the first byte that begins none."""
        for at, form in self._forms(code, offset, count):
            yield Insn(at, form)

    def disasm_lite(self, code: bytes, offset: int, count: int = 0) -> Iterator[Tuple[int, int, str, str]]:
        """As Cs.disasm_lite: (address, size, mnemonic, operands' text)."""
        for at, form in self._forms(code, offset, count):
            yield at, form[0], form[1], form[2]

    def _forms(self, code: bytes, offset: int, count: int) -> Iterator[Tuple[int, Tuple]]:
        code, get = bytes(code), _FORMS.get
        pos, n, end = 0, 0, len(code)
        while pos < end and (not count or n < count):
            for size in _LENGTHS:
                form = get(code[pos:pos + size])
                if form is not None:
                    if type(form) is not tuple:
                        form = form.at(code, pos, offset + pos)
                        if form is None:
                            return                       # cut short
                    break
            if not form:
                got = next(self._cs.disasm(code[pos:pos + 15], offset + pos, 1), None)
                if got is None:
                    return
                form = _keep(got, code[pos:pos + got.size])
            yield offset + pos, form
            pos += form[0]
            n += 1
