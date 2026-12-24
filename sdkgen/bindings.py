# SPDX-License-Identifier: MIT
"""Lua script bindings, read from the exe: the SDK's evidence engine.

Every script method is a small handler the engine registers with Lua:

    lea  rax, "GetHealth"     ; method name   -> stack argument 6
    lea  rax, "CCharacter"    ; class name    -> stack argument 5
    mov  r8d, args            ; Lua arguments, self included
    mov  r9d, results         ; Lua results; the handler returns the same count
    call ARG_CHECK            ; (frame, L, args, results, class, method)
    mov  rcx, L
    call CAST                 ; L -> self, or null: a per-class "get self"
    mov  rcx, rax
    call IMPLEMENTATION       ; the engine code behind the method
    ...push the result...

CAST is the join to the class table: its type test compares the object's
ClassDef chain against one ClassDef record (CCharacter's cast tests
0x2672D38), so each handler's `self` has a proven static type.

From IMPLEMENTATION (and any code it calls with `self` still in rcx) this
module collects what the method does to `self`:

- FIELDS: every [self + off] read or write, with width and kind
  (float, double, integer, pointer when it is dereferenced again);
- PATHS: [[self + off] + off2], one level into a member object;
- VIRTUAL SLOTS: every call through self's own table, `call [vt + 8 * n]`.

CONTROLS. Every field a method touches must lie inside its class's size and
every slot inside its class's table; a tracker that lost `self` would read
other objects' offsets and fail both. Steam and GOG are decoded separately
and must agree binding by binding.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from .classdefs import ClassTable
from .insns import Decoder
from .vtables import BLOCK_CAP, _norm, mnemonic

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{1,63}$")
MIN_HELPER_SITES = 25
SAMPLE = 24
MAX_DEPTH = 3
MAX_FN_INSNS = 600

L_STATE = ("L",)
SELF = ("self",)
VT = ("vt",)

_FLOAT = {"movss", "comiss", "ucomiss", "addss", "subss", "mulss", "divss", "maxss", "minss",
          "cvtss2sd", "cvttss2si", "cvtss2si", "sqrtss"}
_DOUBLE = {"movsd", "comisd", "ucomisd", "addsd", "subsd", "mulsd", "divsd", "cvtsd2ss",
           "cvttsd2si", "sqrtsd"}
_READ_ONLY = {"cmp", "test", "comiss", "ucomiss", "comisd", "ucomisd", "bt", "push"}


@dataclass
class Binding:
    cls: str
    member: str
    handler: int
    site: int
    args: Optional[int] = None        # r8d at the argument check: Lua arguments, self included
    results: Optional[int] = None     # r9d at the argument check: Lua results
    returns: Set[int] = field(default_factory=set)   # what the handler returns (eax at ret)
    cast: Optional[int] = None
    self_class: Optional[str] = None
    calls: List[int] = field(default_factory=list)          # direct calls made with self in rcx
    vslots: List[int] = field(default_factory=list)          # self's table slots called
    fields: Dict[int, Set[str]] = field(default_factory=dict)  # off -> {"r:f32", "w:u8", "ptr", ...}
    paths: Set[Tuple[int, int]] = field(default_factory=set)  # (off, off2)
    events: int = 0                                          # total self events (thinness test)
    l_fetches: List[int] = field(default_factory=list)       # helpers called on the Lua state, in order
    leaf: Dict[int, str] = field(default_factory=dict)       # call -> "r:0x16c" / "w:0x1c0" (leaf_access)
    consts: Dict[int, Set[Optional[int]]] = field(default_factory=dict)   # off -> what each write stores: a constant, or None


def _constant_store(m: str, ops) -> Optional[int]:
    """The constant an instruction stores in its memory operand (`mov [m], 1`; `and [m], 0`), as the
    unsigned number its bytes are; None for any other write."""
    if len(ops) != 2 or ops[1].type != X86_OP_IMM or m not in ("mov", "and"):
        return None
    if m == "and" and ops[1].imm != 0:
        return None
    return ops[1].imm & ((1 << (8 * ops[0].size)) - 1)


class BindingReader:
    def __init__(self, table: ClassTable):
        self.table = table
        self.pe = table.pe
        self.md = Decoder()
        self._blocks: Dict[int, list] = {}
        self._cast_cache: Dict[int, Optional[str]] = {}
        self._trace_cache: Dict[tuple, dict] = {}
        self.sites: Dict[int, List[int]] = {}
        self.entries: Set[int] = set()

    # -- raw code ---------------------------------------------------------
    def _call_sites(self) -> None:
        pe = self.pe
        sites: Dict[int, List[int]] = defaultdict(list)
        for s in pe.sections:
            if not s.executable or not s.raw_size:
                continue
            raw = pe.section_raw(s)
            n = len(raw)
            i = raw.find(b"\xE8")
            while i != -1 and i + 5 <= n:
                tgt = s.rva + i + 5 + int.from_bytes(raw[i + 1:i + 5], "little", signed=True)
                if pe.is_exec(tgt):
                    sites[tgt].append(s.rva + i)
                i = raw.find(b"\xE8", i + 1)
        self.sites = sites
        self.entries = set(pe.function_entries()) | set(sites)

    def _block(self, rva: int) -> list:
        """Instructions from `rva` to the first control transfer (inclusive)."""
        got = self._blocks.get(rva)
        if got is not None:
            return got
        out, pos = [], rva
        while len(out) < BLOCK_CAP:
            code = self.pe.read(pos, 160)
            if not code:
                break
            stop = False
            progressed = False
            for insn in self.md.disasm(code, self.pe.image_base + pos):
                progressed = True
                out.append(insn)
                pos = insn.address - self.pe.image_base + insn.size
                m = mnemonic(insn)
                if m in ("ret", "int3", "ud2") or m.startswith("j"):
                    stop = True
                    break
            if stop or not progressed:
                break
        self._blocks[rva] = out
        return out

    # -- handler discovery ------------------------------------------------
    def _string(self, rva: int) -> Optional[str]:
        s = self.pe.cstr(rva, 64)
        return s if s and IDENT.match(s) else None

    def _names_at(self, site: int):
        """(class, member, min, max) stored fresh for the call at `site`, else None."""
        fn = self.pe.function_of(site)
        if fn is None:
            return None
        begin = fn[0]
        if site - begin > 0x400:
            return None
        code = self.pe.read(begin, site + 5 - begin)
        base = self.pe.image_base
        regstr: Dict[str, int] = {}
        slots: Dict[int, int] = {}                   # by distance from the return address, whichever register reaches it
        frame = {"rsp": 0}                           # the registers that point into the frame, and how far from there
        imm: Dict[str, int] = {}
        for insn in self.md.disasm(code, base + begin):
            a = insn.address - base
            m, ops = mnemonic(insn), insn.operands
            if a == site:
                break
            if m == "call":
                slots.clear()
                regstr.clear()
                continue
            if m == "push":
                frame["rsp"] -= 8
                continue
            if m == "sub" and ops[0].type == X86_OP_REG and insn.reg_name(ops[0].reg) == "rsp" and ops[1].type == X86_OP_IMM:
                frame["rsp"] -= ops[1].imm
                continue
            if m in ("mov", "lea") and ops[0].type == X86_OP_REG and ops[0].size == 8:
                to = _norm(insn.reg_name(ops[0].reg))
                if m == "mov" and ops[1].type == X86_OP_REG and _norm(insn.reg_name(ops[1].reg)) in frame:
                    frame[to] = frame[_norm(insn.reg_name(ops[1].reg))]
                elif m == "lea" and ops[1].mem.index == 0 and ops[1].mem.base and _norm(insn.reg_name(ops[1].mem.base)) in frame:
                    frame[to] = frame[_norm(insn.reg_name(ops[1].mem.base))] + ops[1].mem.disp
                elif to != "rsp":
                    frame.pop(to, None)
            if m == "lea" and len(ops) == 2 and ops[1].type == X86_OP_MEM \
                    and ops[1].mem.base == X86_REG_RIP:
                dst = _norm(insn.reg_name(ops[0].reg))
                tgt = a + insn.size + ops[1].mem.disp
                if self._string(tgt):
                    regstr[dst] = tgt
                else:
                    regstr.pop(dst, None)
                if dst in ("r8", "r9"):
                    imm.pop(dst, None)
                continue
            if m == "lea" and len(ops) == 2 and ops[1].type == X86_OP_MEM and ops[0].type == X86_OP_REG:
                dst = _norm(insn.reg_name(ops[0].reg))
                b = _norm(insn.reg_name(ops[1].mem.base)) if ops[1].mem.base else None
                if b in imm and ops[1].mem.index == 0:
                    imm[dst] = imm[b] + ops[1].mem.disp
                else:
                    imm.pop(dst, None)
                regstr.pop(dst, None)
                continue
            if m == "xor" and len(ops) == 2 and ops[0].type == X86_OP_REG \
                    and ops[1].type == X86_OP_REG and ops[0].reg == ops[1].reg:
                dst = _norm(insn.reg_name(ops[0].reg))
                imm[dst] = 0
                regstr.pop(dst, None)
                continue
            if m == "mov" and len(ops) == 2:
                x, y = ops
                if x.type == X86_OP_MEM and y.type == X86_OP_REG and x.size == 8:
                    b = _norm(insn.reg_name(x.mem.base)) if x.mem.base else None
                    src = _norm(insn.reg_name(y.reg))
                    if b in frame and x.mem.index == 0 and src in regstr:
                        slots[frame[b] + x.mem.disp] = regstr[src]
                    continue
                if x.type == X86_OP_REG:
                    dst = _norm(insn.reg_name(x.reg))
                    # every register: a count may reach r8d through another (mov edi, 1 ... mov r8d, edi)
                    if y.type == X86_OP_IMM:
                        imm[dst] = y.imm
                    elif y.type == X86_OP_REG:
                        src = _norm(insn.reg_name(y.reg))
                        if src in imm:
                            imm[dst] = imm[src]
                        else:
                            imm.pop(dst, None)
                    else:
                        imm.pop(dst, None)
                    regstr.pop(dst, None)
                    continue
            try:
                _r, written = insn.regs_access()
            except Exception:  # noqa: BLE001
                written = ()
            for r in written:
                n = _norm(insn.reg_name(r))
                regstr.pop(n, None)
                imm.pop(n, None)
                if n != "rsp":
                    frame.pop(n, None)
        pairs = sorted(d for d in slots if d + 8 in slots)
        if not pairs:
            return None
        cls, mem = self._string(slots[pairs[0]]), self._string(slots[pairs[0] + 8])
        if not cls or not mem:
            return None
        return cls, mem, imm.get("r8"), imm.get("r9")

    _LEA_RIP = re.compile(rb"[\x48\x4C]\x8D[\x05\x0D\x15\x1D\x25\x2D\x35\x3D]", re.DOTALL)

    def _two_names_before(self, site: int) -> bool:
        """Cheap byte test: two RIP-relative loads of identifier strings just before `site`."""
        lo = max(0, site - 0x80)
        raw = self.pe.read(lo, site - lo)
        hits = 0
        for m in self._LEA_RIP.finditer(raw):
            p = m.start()
            if p + 7 > len(raw):
                break
            tgt = lo + p + 7 + int.from_bytes(raw[p + 3:p + 7], "little", signed=True)
            if self._string(tgt):
                hits += 1
                if hits >= 2:
                    return True
        return False

    def find_arg_check_helpers(self, top: int = 400) -> Dict[int, float]:
        """Callees that receive a fresh (class, method) string pair as stack arguments."""
        helpers: Dict[int, float] = {}
        ranked = sorted(self.sites.items(), key=lambda kv: -len(kv[1]))[:top]
        for tgt, s in ranked:
            if len(s) < MIN_HELPER_SITES:
                break
            step = max(1, len(s) // SAMPLE)
            probe = s[::step][:SAMPLE]
            good = sum(1 for x in probe if self._two_names_before(x) and self._names_at(x))
            if good / len(probe) >= 0.6:
                helpers[tgt] = good / len(probe)
        return helpers

    # -- casts: Lua value -> self of one ClassDef class ---------------------
    def cast_class(self, fn: int, depth: int = 2) -> Optional[str]:
        """The ClassDef a function tests its argument against, if it is a cast."""
        if fn in self._cast_cache:
            return self._cast_cache[fn]
        self._cast_cache[fn] = None
        found: List[str] = []
        callees: List[int] = []
        seen, work, n = set(), [fn], 0
        base = self.pe.image_base
        while work and n < 120:
            b = work.pop()
            if b in seen:
                continue
            seen.add(b)
            for insn in self._block(b):
                n += 1
                a = insn.address - base
                ops = insn.operands
                m = mnemonic(insn)
                if m == "lea" and len(ops) == 2 and ops[1].type == X86_OP_MEM \
                        and ops[1].mem.base == X86_REG_RIP:
                    rec = self.table.by_rva.get(a + insn.size + ops[1].mem.disp)
                    if rec is not None:
                        found.append(rec.name)
                if m == "call" and ops and ops[0].type == X86_OP_IMM:
                    callees.append(ops[0].imm - base)
                if m.startswith("j") and ops and ops[0].type == X86_OP_IMM:
                    t = ops[0].imm - base
                    if m == "jmp" and t in self.entries and t != fn:
                        callees.append(t)
                    else:
                        work.append(t)
                    if m != "jmp":
                        work.append(a + insn.size)
        if not found and depth > 0:
            for c in callees:
                got = self.cast_class(c, depth - 1)
                if got:
                    found.append(got)
        names = set(found)
        result = names.pop() if len(names) == 1 else None
        self._cast_cache[fn] = result
        return result

    # -- tracing what a function does to `self` -----------------------------
    def trace(self, fn: int, depth: int) -> dict:
        """Self events of `fn` called with self in rcx (cached per function)."""
        key = (fn, depth)
        if key in self._trace_cache:
            return self._trace_cache[key]
        ev = {"calls": [], "vslots": [], "fields": defaultdict(set), "consts": defaultdict(set), "paths": set(), "events": 0}
        self._trace_cache[key] = ev               # recursion guard
        self._walk(fn, {"rcx": SELF}, depth, ev)
        return ev

    def _walk(self, fn: int, entry: dict, depth: int, ev: dict) -> None:
        base = self.pe.image_base
        work = [(fn, dict(entry))]
        seen: Set[int] = set()
        n = 0
        while work and n < MAX_FN_INSNS:
            start, st = work.pop()
            if start in seen:
                continue
            seen.add(start)
            for insn in self._block(start):
                n += 1
                a = insn.address - base
                nxt = a + insn.size
                m, ops = mnemonic(insn), insn.operands
                if m in ("ret", "int3", "ud2"):
                    break
                if m == "call" or m == "jmp":
                    tail = m == "jmp"
                    if ops and ops[0].type == X86_OP_IMM:
                        t = ops[0].imm - base
                        if tail and t not in self.entries:
                            work.append((t, dict(st)))
                            break
                        self._on_call(t, st, depth, ev)
                    elif ops and ops[0].type == X86_OP_MEM:
                        bv = st.get(_norm(insn.reg_name(ops[0].mem.base))) if ops[0].mem.base else None
                        if bv == VT and ops[0].mem.index == 0 and ops[0].mem.disp % 8 == 0 \
                                and st.get("rcx") == SELF:
                            ev["vslots"].append(ops[0].mem.disp // 8)
                            ev["events"] += 1
                    elif ops and ops[0].type == X86_OP_REG:
                        v = st.get(_norm(insn.reg_name(ops[0].reg)))
                        if isinstance(v, tuple) and v[0] == "slot" and st.get("rcx") == SELF:
                            ev["vslots"].append(v[1])
                            ev["events"] += 1
                    if tail:
                        break
                    st.pop("rax", None)
                    continue
                if m.startswith("j"):
                    if ops and ops[0].type == X86_OP_IMM:
                        work.append((ops[0].imm - base, dict(st)))
                    work.append((nxt, dict(st)))
                    break
                self._data_insn(insn, st, ev)

    def _on_call(self, t: int, st: dict, depth: int, ev: dict) -> None:
        rcx = st.get("rcx")
        if rcx == SELF:
            ev["calls"].append(t)
            ev["events"] += 1
            if depth > 0:
                sub = self.trace(t, depth - 1)
                ev["calls"].extend(sub["calls"])
                ev["vslots"].extend(sub["vslots"])
                for off, kinds in sub["fields"].items():
                    ev["fields"][off] |= kinds
                for off, values in sub["consts"].items():
                    ev["consts"][off] |= values
                ev["paths"] |= sub["paths"]
                ev["events"] += sub["events"]

    def _data_insn(self, insn, st: dict, ev: dict) -> None:
        m, ops = insn.mnemonic, insn.operands
        # memory operands on self or one level below
        for i, op in enumerate(ops):
            if op.type != X86_OP_MEM or op.mem.index != 0 or not op.mem.base:
                continue
            bv = st.get(_norm(insn.reg_name(op.mem.base)))
            if m == "lea":
                continue
            kind = ("f32" if m in _FLOAT else "f64" if m in _DOUBLE else f"i{op.size * 8}")
            rw = "w" if (i == 0 and len(ops) > 1 and m not in _READ_ONLY) else "r"
            if bv == SELF and op.mem.disp != 0:
                ev["fields"][op.mem.disp].add(f"{rw}:{kind}")
                if rw == "w":
                    ev["consts"][op.mem.disp].add(_constant_store(m, ops))
                ev["events"] += 1
            elif isinstance(bv, tuple) and bv[0] == "f":
                ev["fields"][bv[1]].add("ptr")
                ev["paths"].add((bv[1], op.mem.disp))
        # register effects
        if m in ("mov", "movzx", "movsx", "movsxd", "lea") and len(ops) == 2 and ops[0].type == X86_OP_REG:
            dst = _norm(insn.reg_name(ops[0].reg))
            src = ops[1]
            val = None
            if src.type == X86_OP_REG and m == "mov" and ops[0].size == 8:
                val = st.get(_norm(insn.reg_name(src.reg)))
            elif src.type == X86_OP_MEM and src.mem.index == 0 and src.mem.base:
                bv = st.get(_norm(insn.reg_name(src.mem.base)))
                d = src.mem.disp
                if m == "lea":
                    val = ("sub", d) if bv == SELF else None
                elif ops[0].size == 8 and m == "mov":
                    if bv == SELF:
                        val = VT if d == 0 else ("f", d)
                    elif bv == VT and d % 8 == 0:
                        val = ("slot", d // 8)
            if val is None:
                st.pop(dst, None)
            else:
                st[dst] = val
            return
        try:
            _r, written = insn.regs_access()
        except Exception:  # noqa: BLE001
            written = ()
        for r in written:
            st.pop(_norm(insn.reg_name(r)), None)

    # -- one handler --------------------------------------------------------
    def _handler_self(self, b: Binding) -> None:
        """Walk the handler twice: find which fetch is `self`, then trace with it.

        Handlers POP their Lua arguments from the top of the stack: GameBase:
        SetVisible reads its bool (argument 2) with 0x501444 and only then
        casts argument 1 with 0x403DE0. So the LAST cast in the handler is
        `self`, and any earlier cast is an object argument.
        """
        fetches: List[Tuple[int, int]] = []
        self._handler_walk(b, None, fetches)
        casts = [(a, t) for a, t in fetches if self.cast_class(t)]
        b.l_fetches = [t for _a, t in sorted(fetches)]
        if casts:
            at, t = max(casts)
            b.cast, b.self_class = t, self.cast_class(t)
            self._handler_walk(b, at, None)

    def _handler_walk(self, b: Binding, self_at: Optional[int],
                      fetches: Optional[List[Tuple[int, int]]]) -> None:
        base = self.pe.image_base
        work = [(b.handler, {"rcx": L_STATE})]
        seen: Set[int] = set()
        n = 0
        ev = {"calls": [], "vslots": [], "fields": defaultdict(set), "consts": defaultdict(set), "paths": set(), "events": 0}
        while work and n < MAX_FN_INSNS:
            start, st = work.pop()
            if start in seen:
                continue
            seen.add(start)
            for insn in self._block(start):
                n += 1
                a = insn.address - base
                nxt = a + insn.size
                m, ops = mnemonic(insn), insn.operands
                if m in ("ret", "int3", "ud2"):
                    if m == "ret" and fetches is not None:
                        b.returns.add(st.get("_eax", -1))     # -1: not a constant
                    break
                if m in ("call", "jmp"):
                    tail = m == "jmp"
                    st.pop("_eax", None)
                    if ops and ops[0].type == X86_OP_IMM:
                        t = ops[0].imm - base
                        if tail and t not in self.entries:
                            work.append((t, dict(st)))
                            break
                        if st.get("rcx") == L_STATE and a > b.site:
                            if fetches is not None:
                                fetches.append((a, t))
                            if a == self_at and not tail:
                                st["rax"] = SELF
                                continue
                        self._on_call(t, st, MAX_DEPTH, ev)
                    elif ops and ops[0].type == X86_OP_MEM:
                        bv = st.get(_norm(insn.reg_name(ops[0].mem.base))) if ops[0].mem.base else None
                        if bv == VT and ops[0].mem.disp % 8 == 0 and st.get("rcx") == SELF:
                            ev["vslots"].append(ops[0].mem.disp // 8)
                            ev["events"] += 1
                    if tail:
                        break
                    st.pop("rax", None)
                    continue
                if m.startswith("j"):
                    if ops and ops[0].type == X86_OP_IMM:
                        work.append((ops[0].imm - base, dict(st)))
                    work.append((nxt, dict(st)))
                    break
                # the handler's return value: the number of Lua results it pushed
                if len(ops) == 2 and ops[0].type == X86_OP_REG \
                        and _norm(insn.reg_name(ops[0].reg)) == "rax":
                    if m == "mov" and ops[1].type == X86_OP_IMM:
                        st["_eax"] = ops[1].imm
                    elif m == "xor" and ops[1].type == X86_OP_REG and ops[1].reg == ops[0].reg:
                        st["_eax"] = 0
                    else:
                        st.pop("_eax", None)
                else:
                    try:
                        _r, written = insn.regs_access()
                    except Exception:  # noqa: BLE001
                        written = ()
                    if any(_norm(insn.reg_name(r)) == "rax" for r in written):
                        st.pop("_eax", None)
                # keep the Lua state register through copies
                if m == "mov" and len(ops) == 2 and ops[0].type == X86_OP_REG \
                        and ops[1].type == X86_OP_REG and ops[0].size == 8:
                    src = st.get(_norm(insn.reg_name(ops[1].reg)))
                    dst = _norm(insn.reg_name(ops[0].reg))
                    if src is None:
                        st.pop(dst, None)
                    else:
                        st[dst] = src
                    continue
                self._data_insn(insn, st, ev)
        if self_at is None:
            return
        b.calls = ev["calls"]
        b.leaf = {c: got for c in set(b.calls) if (got := self.leaf_access(c)) is not None}
        b.vslots = sorted(set(ev["vslots"]))
        b.fields = {k: set(v) for k, v in ev["fields"].items()}
        b.consts = {k: set(v) for k, v in ev["consts"].items()}
        b.paths = set(ev["paths"])
        b.events = ev["events"]

    # -- the whole table ------------------------------------------------------
    def read(self) -> Tuple[List[Binding], Dict]:
        self._call_sites()
        helpers = self.find_arg_check_helpers()
        out: List[Binding] = []
        seen_sites: Set[int] = set()
        for h in helpers:
            for site in self.sites[h]:
                if site in seen_sites:
                    continue
                seen_sites.add(site)
                got = self._names_at(site)
                if not got:
                    continue
                fn = self.pe.function_of(site)
                b = Binding(cls=got[0], member=got[1], handler=fn[0], site=site,
                            args=got[2], results=got[3])
                self._handler_self(b)
                out.append(b)
        dropped = 0
        for b in out:
            if b.self_class and b.cls in self.table and not self._related(b.cls, b.self_class):
                # a cast unrelated to the method's own class is an object argument
                b.self_class, b.calls, b.vslots, b.fields, b.paths, b.events = None, [], [], {}, set(), 0
                b.consts = {}
                dropped += 1
        casts = Counter((hex(b.cast), b.self_class) for b in out if b.self_class)
        meta = {"arg_check_helpers": {hex(k): round(v, 3) for k, v in helpers.items()},
                "casts": len(casts), "self_dropped_unrelated": dropped,
                "functions_in_pdata": self.pe.function_count()}
        return out, meta

    @staticmethod
    def to_json(b: Binding) -> Dict:
        return {
            "class": b.cls,
            "member": b.member,
            "handler": f"{b.handler:#x}",
            "lua_args": b.args,
            "lua_results": b.results,
            "handler_returns": sorted(b.returns),
            "self_cast": f"{b.cast:#x}" if (b.cast is not None and b.self_class) else None,
            "self_class": b.self_class,
            "lua_fetches": [f"{t:#x}" for t in b.l_fetches],
            "calls": sorted({f"{c:#x}" for c in b.calls}),
            "vslots": sorted(set(b.vslots)),
            "fields": {f"{k:#x}": sorted(v) for k, v in sorted(b.fields.items())},
            "paths": [[f"{a:#x}", f"{c:#x}"] for a, c in sorted(b.paths)],
            **({"leaf": {f"{c:#x}": v for c, v in sorted(b.leaf.items())}} if b.leaf else {}),
            # the fields every write of which stores a constant, and those constants
            **({"constants": {f"{k:#x}": sorted(v) for k, v in sorted(b.consts.items()) if None not in v}}
               if any(None not in v for v in b.consts.values()) else {}),
        }

    def leaf_access(self, fn: int) -> Optional[str]:
        """How a leaf method touches its object, when that is all it does: "r:0x16c" for one that
        reads one field of `this` into its return register and returns it, or returns a flag byte's
        truth (`xor eax, eax; cmp byte [rcx + 0x16C], al; setne al`: a compare with zero, then
        setne; a wider field's truth is not its value);
        "w:0x1c0" for one that stores its argument (rdx, xmm1) into one field. None for anything
        else: a branch, a call, a second memory access, another register's memory, a compare with
        anything but zero, or sete (the field's negation)."""
        insns = []
        for insn in self.md.disasm(self.pe.read(fn, 64), self.pe.image_base + fn):
            insns.append(insn)
            if mnemonic(insn) == "ret" or len(insns) >= 6:
                break
        if not insns or mnemonic(insns[-1]) != "ret":
            return None
        access, zero, compared = None, set(), False
        for insn in insns[:-1]:
            m, ops = mnemonic(insn), insn.operands
            mems = [op for op in ops if op.type == X86_OP_MEM]
            if not mems:
                if m == "xor" and len(ops) == 2 and ops[0].type == ops[1].type == X86_OP_REG \
                        and ops[0].reg == ops[1].reg:
                    zero.add(_norm(insn.reg_name(ops[0].reg)))
                elif m == "setne" and compared and _norm(insn.reg_name(ops[0].reg)) == "rax":
                    compared = False
                else:
                    return None
                continue
            mem = mems[0].mem
            if access is not None or len(mems) != 1 or len(ops) != 2 or not mem.base or mem.index \
                    or _norm(insn.reg_name(mem.base)) != "rcx":
                return None
            if m == "cmp":                               # a flag byte's truth, if setne follows
                if not (ops[0].type == X86_OP_MEM and ops[0].size == 1 and (ops[1].type == X86_OP_IMM and
                        ops[1].imm == 0 or ops[1].type == X86_OP_REG and _norm(insn.reg_name(ops[1].reg)) in zero)):
                    return None
                access, compared = f"r:{mem.disp:#x}", True
            elif ops[0].type == X86_OP_MEM:              # a store: of the argument, and nothing else
                if m not in ("mov", "movss", "movsd") or ops[1].type != X86_OP_REG \
                        or _norm(insn.reg_name(ops[1].reg)) not in ("rdx", "xmm1"):
                    return None
                access = f"w:{mem.disp:#x}"
            elif m in ("mov", "movzx", "movsx", "movsxd", "movss", "movsd") and ops[0].type == X86_OP_REG \
                    and _norm(insn.reg_name(ops[0].reg)) in ("rax", "xmm0"):
                access = f"r:{mem.disp:#x}"
            else:
                return None
        return None if compared else access

    def _related(self, a: str, b: str) -> bool:
        if a == b:
            return True
        if a not in self.table or b not in self.table:
            return False
        return (b in {x.name for x in self.table.ancestors(a)}
                or a in {x.name for x in self.table.ancestors(b)})
