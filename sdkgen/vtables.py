# SPDX-License-Identifier: MIT
"""Each class's primary vtable, found from its constructor, and its slot count.

ROUTE. A ClassDef constructor is usually a wrapper (`test rcx, rcx; je; call
real_ctor`). The real constructor stores the class's vtable at [this+0] after
its base constructor has stored the base's. So: disassemble the function
linearly, track which registers hold `this` (rcx and its copies) and which
hold a RIP-relative `lea` target, and take the LAST `mov qword [this], reg`
store. A function with no store of its own is a wrapper: follow the calls it
makes with `this` still in rcx, up to `MAX_DEPTH` hops.

CHECKS. A store found two or more calls deep may be a base constructor's;
such a path is kept (`ctor_path`) and reported as deep. A table owned by more
than one class is reported as shared (see `read_vtables`).

LENGTH. A table has no terminator. Slots are read until an entry that is not
a pointer into an executable section, or until the next known table start
(another class's table, or any address code loads with a RIP-relative `lea`,
which is how MSVC code refers to a table). The stop reason is kept so a
count that ran into a neighbor can be told apart. The lea stop is what ends
NPC's and CPlayerObj's tables at 138 slots: the next entry is each class's
SECOND table (an embedded polymorphic part of the object), loaded by the
same constructor and destructor, and a walk without that stop runs on into
it (151 and 156 slots).

Abstract classes have no constructor and so no table here; their slots are
inside their children's tables.
"""

from __future__ import annotations

import collections
import re
import struct
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_EFLAGS, X86_REG_RIP

from .classdefs import ClassTable
from .insns import Decoder
from .pe import PEImage

MAX_DEPTH = 3
# A basic block's readers (BindingReader._block, HelperReader._block) stop at its first control
# transfer, or after this many instructions as a guard against decoding junk forever. The longest
# block any walk meets is 1,083 instructions on both builds (Steam 0x505627, GOG 0x2345b7), so no
# real block is cut; tests/test_argflow.py pins that block.
BLOCK_CAP = 4096
# The argument walk keeps every block it reads (some 100,000, read again and again; insns.py makes an
# instruction small enough for that); a pass over other functions' code (callsites.py,
# implreturns.py: some 470,000 more blocks, each read once or twice) keeps at most this many of its
# own, the least recently used dropped first. Decoding is deterministic, so a dropped block is
# decoded again when next asked for.
BLOCK_CACHE = 20000
MAX_INSNS = 400
MAX_SLOTS = 4096

_ALIAS: Dict[str, str] = {}
for _full, _subs in {
    "rax": ("eax", "ax", "al", "ah"), "rbx": ("ebx", "bx", "bl", "bh"),
    "rcx": ("ecx", "cx", "cl", "ch"), "rdx": ("edx", "dx", "dl", "dh"),
    "rsi": ("esi", "si", "sil"), "rdi": ("edi", "di", "dil"),
    "rbp": ("ebp", "bp", "bpl"), "rsp": ("esp", "sp", "spl"),
}.items():
    _ALIAS[_full] = _full
    for _s in _subs:
        _ALIAS[_s] = _full
for _n in range(8, 16):
    for _suffix in ("", "d", "w", "b"):
        _ALIAS[f"r{_n}{_suffix}"] = f"r{_n}"


class BlockCache(collections.OrderedDict):
    """Decoded blocks by address, at most `size` of them: the least recently used is dropped."""

    def __init__(self, size: int = BLOCK_CACHE):
        super().__init__()
        self.size = size

    def get(self, key, default=None):
        if key not in self:
            return default
        self.move_to_end(key)
        return self[key]

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        self.move_to_end(key)
        if len(self) > self.size:
            self.popitem(last=False)


def own_blocks(reader, size: int = BLOCK_CACHE):
    """A block decoder over the reader's image (BindingReader._block) with a cache of its own, so a
    pass over other functions' code neither displaces the blocks the walk reads again nor keeps
    every block it reads."""
    from .bindings import BindingReader
    import types
    own = types.SimpleNamespace(pe=reader.pe, md=reader.md, _blocks=BlockCache(size))
    return types.MethodType(BindingReader._block, own)


def _norm(name: Optional[str]) -> Optional[str]:
    return _ALIAS.get(name, name) if name else None


def rewritten(insns) -> bool:
    """Whether a function that begins with these instructions is no compiler's code: it saves the flags (`pushfq`), as the Steam exe's protection
    does where it wrote a function anew. What such code does with a register says nothing of the function's parameters."""
    return any(mnemonic(i) == "pushfq" for i in insns or ())


def mnemonic(insn) -> str:
    """The mnemonic without a branch prefix, so `bnd jne` is a `jne` and `bnd ret` a `ret`.

    MSVC's CRT writes them: __security_check_cookie and __chkstk, which the
    binding reader reaches on both builds. A reader that tests the raw
    mnemonic walks straight past their branches and returns.
    """
    m = insn.mnemonic
    for p in ("bnd ", "notrack "):
        if m.startswith(p):
            m = m[len(p):]
    return m


def writes_flags(insn) -> bool:
    """Whether the instruction changes the flags a conditional branch reads."""
    try:
        return X86_REG_EFLAGS in insn.regs_access()[1]
    except Exception:  # noqa: BLE001 - capstone raises on some encodings
        return True


@dataclass
class VTable:
    rva: Optional[int] = None
    slots: List[int] = field(default_factory=list)
    end_reason: str = ""
    ctor_path: List[int] = field(default_factory=list)
    status: str = "none"          # resolved | shared | none | abstract

    @property
    def deep(self) -> bool:
        return len(self.ctor_path) > 2


class VTableReader:
    def __init__(self, pe: PEImage):
        self.pe = pe
        self.md = Decoder()
        self._lea_targets: Optional[Set[int]] = None
        self._dtors: Dict[int, bool] = {}
        self._dtor_reader = None

    # -- disassembly ----------------------------------------------------
    def _linear(self, rva: int):
        """Instructions from `rva` until ret / int3 / unconditional jmp."""
        pe, out, pos = self.pe, [], rva
        while len(out) < MAX_INSNS:
            code = pe.read(pos, 256)
            if not code:
                break
            progressed = False
            for insn in self.md.disasm(code, pe.image_base + pos):
                progressed = True
                out.append(insn)
                pos = insn.address - pe.image_base + insn.size
                if mnemonic(insn) in ("ret", "int3", "ud2", "jmp") or len(out) >= MAX_INSNS:
                    return out
            if not progressed:
                break
        return out

    def _stores_and_calls(self, fn_rva: int) -> Tuple[List[int], List[int]]:
        base = self.pe.image_base
        this: Set[str] = {"rcx"}
        lea: Dict[str, int] = {}
        stores: List[int] = []
        calls: List[int] = []
        for insn in self._linear(fn_rva):
            m, ops = mnemonic(insn), insn.operands
            if m == "lea" and len(ops) == 2 and ops[1].type == X86_OP_MEM \
                    and ops[1].mem.base == X86_REG_RIP and ops[1].mem.index == 0:
                dst = _norm(insn.reg_name(ops[0].reg))
                lea[dst] = insn.address + insn.size + ops[1].mem.disp - base
                this.discard(dst)
                continue
            if m == "mov" and len(ops) == 2:
                a, b = ops
                if a.type == X86_OP_MEM and b.type == X86_OP_REG:
                    breg = _norm(insn.reg_name(a.mem.base)) if a.mem.base else None
                    if (a.size == 8 and breg in this and a.mem.index == 0
                            and a.mem.disp == 0):
                        src = _norm(insn.reg_name(b.reg))
                        if src in lea:
                            stores.append(lea[src])
                    continue
                if a.type == X86_OP_REG and b.type == X86_OP_REG and a.size == 8:
                    dst, src = _norm(insn.reg_name(a.reg)), _norm(insn.reg_name(b.reg))
                    if src in this:
                        this.add(dst)
                    else:
                        this.discard(dst)
                    if src in lea:
                        lea[dst] = lea[src]
                    else:
                        lea.pop(dst, None)
                    continue
            if m.startswith("j") and m != "jmp" and ops and ops[0].type == X86_OP_IMM and "rcx" in this:
                # a branch taken with this in rcx goes on with it, like a jump: MSVC's null-checking
                # thunk at a ClassDef constructor (`test rcx, rcx; jne ctor; ret`: CAnimatedExtra's
                # and GameModeChangeTrigger's), whose linear read ends at the ret
                calls.append(ops[0].imm - base)
                continue
            if m in ("call", "jmp"):
                if ops and ops[0].type == X86_OP_IMM and "rcx" in this:
                    calls.append(ops[0].imm - base)
                if m == "call":
                    # Only rax is certainly replaced (the return value). This
                    # binary is built with whole-program optimization: GameBase's
                    # constructor 0x4DD214 calls 0x4DD2E4 and then stores its
                    # table through rcx, because the compiler knows that callee
                    # keeps rcx. Code that reads a volatile register after a
                    # call is trusting exactly that, so the tracking stays.
                    this.discard("rax")
                    lea.pop("rax", None)
                continue
            try:
                _read, written = insn.regs_access()
            except Exception:  # noqa: BLE001 - capstone raises on some encodings
                written = ()
            for r in written:
                n = _norm(insn.reg_name(r))
                this.discard(n)
                lea.pop(n, None)
        return stores, calls

    def primary_from_ctor(self, ctor_rva: int) -> Tuple[Optional[int], List[int]]:
        seen: Set[int] = set()

        def go(fn: int, depth: int) -> Tuple[Optional[int], List[int]]:
            if fn in seen or depth < 0 or not self.pe.is_exec(fn):
                return None, []
            seen.add(fn)
            stores, calls = self._stores_and_calls(fn)
            if stores:
                return stores[-1], [fn]
            for c in calls:
                vt, path = go(c, depth - 1)
                if vt is not None:
                    return vt, [fn] + path
            return None, []

        return go(ctor_rva, MAX_DEPTH)

    # -- table starts referenced from code -------------------------------
    _LEA = re.compile(rb"[\x48\x4C]\x8D[\x05\x0D\x15\x1D\x25\x2D\x35\x3D]", re.DOTALL)

    def lea_targets(self) -> Set[int]:
        """Every non-executable RVA some code loads with `lea reg, [rip+disp32]`.

        A byte-pattern scan: it can also match inside other instructions, which
        only ever adds stop points (a table could end early, never late).
        """
        if self._lea_targets is not None:
            return self._lea_targets
        pe, out = self.pe, set()
        for s in pe.sections:
            if not s.executable or not s.raw_size:
                continue
            raw = pe.section_raw(s)
            for m in self._LEA.finditer(raw):
                p = m.start()
                if p + 7 > len(raw):
                    break
                disp = struct.unpack_from("<i", raw, p + 3)[0]
                tgt = s.rva + p + 7 + disp
                if tgt % 8 == 0:
                    sec = pe.section_of(tgt)
                    if sec is not None and not sec.executable:
                        out.add(tgt)
        self._lea_targets = out
        return out

    def walk(self, vt_rva: int, stops: Iterable[int]) -> Tuple[List[int], str]:
        """The table's slots, up to where another begins: an address code loads (`stops`), an
        entry that is no code, or a scalar deleting destructor past slot 0. Every class's table
        holds its own in slot 0 and only there (436 of 436 tables on each build), so one further on
        starts the next table (Steam's GameModeChangeTrigger runs into a 40-byte class's table no
        visible code loads; CGridVisualization and WorldUIZoneMap, on both builds, into an 8-byte
        one's)."""
        stops = stops if isinstance(stops, (set, frozenset)) else set(stops)
        slots: List[int] = []
        for i in range(MAX_SLOTS):
            at = vt_rva + 8 * i
            if i and at in stops:
                return slots, "next_table"
            tgt = self.pe.ptr_rva(at)
            if tgt is None or not self.pe.is_exec(tgt):
                return slots, "non_code"
            if i and self._deleting(tgt):
                return slots, "next_destructor"
            slots.append(tgt)
        return slots, "cap"

    def whole(self, vt_rva: int, stops: Iterable[int]) -> List[int]:
        """The slots of a table whose class may declare its destructor anywhere: where slot 0 holds none, one further on is the
        table's own (the engine's interfaces: roadmap 3.19), and only a second begins another."""
        slots, end = self.walk(vt_rva, stops)
        if end == "next_destructor" and not self._deleting(slots[0]):
            slots = slots + self.walk(vt_rva + 8 * len(slots), stops)[0]
        return slots

    def _deleting(self, fn: int) -> bool:
        """fn is a scalar deleting destructor (destructor.DestructorReader's shape)."""
        if fn not in self._dtors:
            if self._dtor_reader is None:
                from .destructor import DestructorReader   # it reads with this module's helpers
                self._dtor_reader = DestructorReader(self.pe)
            self._dtors[fn] = self._dtor_reader.read(fn) is not None
        return self._dtors[fn]


def read_vtables(table: ClassTable) -> Dict[str, VTable]:
    """Primary vtable and slots for every class of `table`."""
    reader = VTableReader(table.pe)
    out: Dict[str, VTable] = {}
    for rec in table.by_name.values():
        if rec.abstract:
            out[rec.name] = VTable(status="abstract")
            continue
        vt, path = reader.primary_from_ctor(rec.ctor_rva)
        sec = table.pe.section_of(vt) if vt is not None else None
        if vt is None or sec is None or sec.executable:
            out[rec.name] = VTable(ctor_path=path, status="none")
            continue
        out[rec.name] = VTable(rva=vt, ctor_path=path, status="resolved")

    # One table, several classes: either the linker folded identical tables
    # (/OPT:ICF), or a wrapper walk reached a base constructor. Both leave the
    # table's length a safe count for each owner (it never adds slots a class
    # lacks), so the table is kept and the sharing is reported.
    owners: Dict[int, List[str]] = {}
    for name, v in out.items():
        if v.status == "resolved":
            owners.setdefault(v.rva, []).append(name)
    for names in owners.values():
        if len(names) > 1:
            for n in names:
                out[n].status = "shared"

    stops = set(reader.lea_targets())
    stops.update(v.rva for v in out.values() if v.rva is not None)
    for v in out.values():
        if v.status in ("resolved", "shared"):
            v.slots, v.end_reason = reader.walk(v.rva, stops)
            if not v.slots:
                v.status, v.slots = "none", []
    return out
