# SPDX-License-Identifier: MIT
"""What a global pointer holds: every instruction that writes it, and the constructor of the
object it is given (roadmap 1.3: calls through a singleton's table).

The engine reaches its singletons (interfaces, managers) through global pointers:
`mov rcx, [rip + g]; mov rax, [rcx]; call [rax + 8 n]`. They are not ClassDef classes, so
classes.json has no table for them. What the code writes into the global says what it holds:

- REFERENCES. Every instruction whose rip-relative operand is the global: each place a disp32
  resolves to it (after 0, 1, 2 or 4 immediate bytes) is decoded by following the control flow
  from an entry before it (a .pdata begin or a call's target), from the function its .pdata row
  chains to, from the functions that jump into it, or, for a function reached only through a
  pointer, from just after the int3 padding before it. A place no decoded instruction confirms, an
  instruction that takes the global's address (lea), or the global's address stored as data
  leaves the global UNRESOLVED: code could write it unseen.
- STORES. An instruction that writes the global (a mov, an exchange, a read-modify-write) is a
  store. Only `mov qword [rip + g], reg` and `mov qword [rip + g], imm` say what they store; any
  other store leaves the global unresolved. The stored value comes from a constant propagation
  over the storing function's blocks, from its entry: a call replaces rax, rcx, rdx and r8-r11
  and keeps rbx, rbp, rdi, rsi and r12-r15 (Win64), and two paths that meet keep only the values
  they agree on. A store of zero empties the global. A store of what `call C` returned, where C was
  given what an earlier call returned (fresh memory), stores an object C builds.
- RESOLVED: every store is one of the two, every C is the same function, and C stores a table at
  [this + 0] (vtables.primary_from_ctor). The table's slots are read as a class's are.
"""

from __future__ import annotations

import bisect
import re
import struct
from typing import Dict, List, Optional, Tuple

from capstone import CS_AC_WRITE
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from .flowgraph import MAX_BLOCKS, FlowGraph
from .vtables import VTableReader, _norm, mnemonic

# ModRM bytes of [rip + disp32]: mod 00, r/m 101, any reg field
_MODRM_RIP = re.compile(rb"[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]")
# jmp rel32 and jcc rel32
_JUMP32 = re.compile(rb"\xe9|\x0f[\x80-\x8f]")
JUMP_WINDOW = 0x60       # a jump into code with no .pdata row lands at most this far before a place
IMM_LENGTHS = (0, 1, 2, 4)
VOLATILE = ("rax", "rcx", "rdx", "r8", "r9", "r10", "r11")
# capstone 5 reports the destination of these as read only
READ_MODIFY_WRITE = ("cmpxchg", "xadd", "lock cmpxchg", "lock xadd")
REACH = 0x40000          # a descent stays within this many bytes of its entry
TRIED_ENTRIES = 4        # entries before a place a confirming descent starts from
PADDED = 0x400           # how far back the int3 padding before a pointer-reached function is sought


class GlobalObjects:
    """The object behind each global pointer a walk calls through, resolved once per global."""

    def __init__(self, reader):
        self.r = reader                      # a BindingReader: pe, md (detail on), _block, entries
        self.pe = reader.pe
        self.base = reader.pe.image_base
        self._begins = sorted(set(self.pe.function_entries()))
        self._entries: Optional[List[int]] = None        # .pdata begins and direct call targets
        self.fg = FlowGraph(reader)
        self._descents: Dict[int, Dict[int, object]] = {}
        self._code = [(s.rva, self.pe.section_raw(s)) for s in self.pe.sections
                      if s.executable and s.raw_size]
        self._vt: Optional[VTableReader] = None
        self._got: Dict[int, Dict] = {}

    # -- references --------------------------------------------------------------------------
    def references(self, g: int) -> Tuple[Dict[int, object], List[int]]:
        """({address: instruction} whose rip-relative operand is g, disp32 places none confirms)."""
        found: Dict[int, object] = {}
        unconfirmed: List[int] = []
        for rva, raw in self._code:
            want = {g - rva - 5 - k for k in IMM_LENGTHS}       # ModRM place + disp32 = g - 5 - imm
            unpack = struct.unpack_from
            for m in _MODRM_RIP.finditer(raw, 0, max(0, len(raw) - 5)):
                p = m.start()
                if p + unpack("<i", raw, p + 1)[0] not in want:
                    continue
                insn = self._decoded_at(rva + p + 1)
                if insn is None:
                    unconfirmed.append(rva + p)
                elif self._rip_target(insn) == g:
                    found[insn.address - self.base] = insn
                # else: an instruction whose immediate is longer than this place assumed; not g
        return found, unconfirmed

    def _decoded_at(self, disp_at: int):
        """The instruction whose disp32 starts at `disp_at`: found by following the control flow
        from the nearest entries before it (the exe pads code with bytes a linear sweep misreads)."""
        if self._entries is None:
            self._entries = sorted(self.fg.entries)
        i = bisect.bisect_right(self._entries, disp_at) - 1
        tried = [self._entries[j] for j in range(i, max(-1, i - TRIED_ENTRIES), -1)]
        fn = self.pe.function_of(disp_at)
        if fn and fn[0] not in tried:
            tried.append(fn[0])                          # cold code split off its function
        got = self._held_by(disp_at, tried)
        if got is not False:
            return got
        # code with no .pdata row: reached only from the functions that jump into it
        sources = self._jump_sources(disp_at - JUMP_WINDOW, disp_at)
        more = [self.fg.primary(src) or self._entries[max(0, bisect.bisect_right(self._entries, src) - 1)]
                for src in sources]
        got = self._held_by(disp_at, [e for e in more if e not in tried])
        if got is not False:
            return got
        # a function reached only through a pointer (a table's slot): no call or jump names it, but
        # MSVC pads between functions with int3, so it starts right after the padding before it
        start = self._after_padding(disp_at)
        got = self._held_by(disp_at, [start]) if start is not None and start not in tried else False
        return None if got is False else got

    def _after_padding(self, disp_at: int) -> Optional[int]:
        """The first byte after the last int3 before `disp_at`, within PADDED bytes."""
        lo = max(0, disp_at - PADDED)
        code = self.pe.read(lo, disp_at - lo)
        k = code.rfind(b"\xcc")
        return lo + k + 1 if k >= 0 else None

    def _held_by(self, disp_at: int, entries: List[int]):
        """The instruction a descent from one of `entries` decodes over `disp_at` (None: one whose
        disp32 is elsewhere), or False when no descent reaches it."""
        for entry in entries:
            insns = self._descent(entry)
            for start in range(disp_at - 15, disp_at):
                insn = insns.get(start)
                if insn is not None and start + insn.size > disp_at:
                    return insn if start + insn.disp_offset == disp_at else None
        return False

    def _jump_sources(self, lo: int, hi: int) -> List[int]:
        """Every jmp rel32 / jcc rel32 whose target lies in [lo, hi]."""
        out = []
        for rva, raw in self._code:
            for m in _JUMP32.finditer(raw, 0, max(0, len(raw) - 6)):
                p = m.start()
                n = len(m.group())
                t = rva + p + n + 4 + struct.unpack_from("<i", raw, p + n)[0]
                if lo <= t <= hi:
                    out.append(rva + p)
        return out

    def _descent(self, entry: int) -> Dict[int, object]:
        """Every instruction reachable from `entry` by its jumps (calls not followed): near it, in
        a part of the same function, or in code no .pdata row holds (it belongs to who jumps there)."""
        got = self._descents.get(entry)
        if got is not None:
            return got
        primary = self.fg.primary(entry)

        def allow(start: int) -> bool:
            owner = self.fg.primary(start)
            return entry <= start < entry + REACH or owner is None or (primary is not None and owner == primary)

        out: Dict[int, object] = {}
        for _pos, blk in self.fg.reach(entry, primary, follow_tail=True, allow=allow):
            for insn in blk:
                out[insn.address - self.base] = insn
        self._descents[entry] = out
        return out

    def _rip_target(self, insn) -> Optional[int]:
        for op in insn.operands:
            if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP:
                return insn.address - self.base + insn.size + op.mem.disp
        return None

    # -- what a store stores ------------------------------------------------------------------
    def values_before(self, fn: int, sites: List[int]) -> Dict[int, Dict]:
        """Register values just before each site, by constant propagation over fn's blocks."""
        primary = self.fg.primary(fn)
        entry: Dict[int, Dict] = {fn: {}}
        work, done = [fn], 0
        at: Dict[Tuple[int, int], Dict] = {}             # (block, site): the state of its last visit
        while work and done < MAX_BLOCKS:
            start = work.pop()
            done += 1
            st = dict(entry[start])
            blk = self.r._block(start)
            for insn in blk:
                a = insn.address - self.base
                if a in sites:
                    at[(start, a)] = dict(st)
                self._transfer(insn, mnemonic(insn), insn.operands, st)
            for s in self.fg.successors(blk, primary):
                old = entry.get(s)
                new = dict(st) if old is None else {k: v for k, v in old.items() if st.get(k) == v}
                if old is None or new != old:
                    entry[s] = new
                    work.append(s)
        if work:
            return {}                                    # cut short: nothing is known
        out: Dict[int, Dict] = {}
        for (_start, a), st in at.items():               # a site in two decoded blocks: their meet
            out[a] = st if a not in out else {k: v for k, v in out[a].items() if st.get(k) == v}
        return out

    def _transfer(self, insn, m, ops, st) -> None:
        if m == "call":
            t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
            given = st.get("rcx")
            for r in VOLATILE:
                st.pop(r, None)
            if t is not None:
                st["rax"] = ("ret", t, given)
            return
        if len(ops) == 2 and ops[0].type == X86_OP_REG:
            d = _norm(insn.reg_name(ops[0].reg))
            src = ops[1]
            if m == "xor" and src.type == X86_OP_REG and src.reg == ops[0].reg:
                st[d] = ("imm", 0)
                return
            if m == "mov" and src.type == X86_OP_IMM:
                st[d] = ("imm", src.imm)
                return
            if m == "lea" and src.type == X86_OP_MEM and src.mem.base and not src.mem.index \
                    and src.mem.base != X86_REG_RIP:
                v = st.get(_norm(insn.reg_name(src.mem.base)))
                if v and v[0] == "imm":
                    st[d] = ("imm", v[1] + src.mem.disp)         # lea ecx, [r12 + 0x18] with r12 = 0
                else:
                    st.pop(d, None)
                return
            if m == "mov" and src.type == X86_OP_REG:
                v = st.get(_norm(insn.reg_name(src.reg)))
                if v is not None and (ops[0].size == 8 or v[0] == "imm"):
                    st[d] = v
                else:
                    st.pop(d, None)
                return
        try:
            _rd, written = insn.regs_access()
        except Exception:  # noqa: BLE001 - capstone raises on some encodings
            written = ()
        for r in written:
            st.pop(_norm(insn.reg_name(r)), None)

    # -- the global ------------------------------------------------------------------------------
    def resolve(self, g: int) -> Dict:
        """{"global", "status", "reason" or "constructor", "allocation", "table", "slots", "stores"}."""
        if g in self._got:
            return self._got[g]
        out = {"global": g, "status": "unresolved"}
        self._got[g] = out
        if self.pe.data.find(struct.pack("<Q", self.base + g)) >= 0:
            out["reason"] = "its address is stored as data"
            return out
        refs, unconfirmed = self.references(g)
        if unconfirmed:
            out["reason"] = f"a reference at {unconfirmed[0]:#x} no decoded instruction confirms"
            return out
        stores = []
        for a, insn in sorted(refs.items()):
            m = mnemonic(insn)
            if m == "lea":
                out["reason"] = f"its address is taken at {a:#x}"
                return out
            writes = m in READ_MODIFY_WRITE or any(
                op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP and op.access & CS_AC_WRITE
                for op in insn.operands)
            if writes:
                stores.append((a, insn, m))
        ctors, allocs, kinds = set(), set(), []
        for a, insn, m in stores:
            ops = insn.operands
            if m != "mov" or ops[0].size != 8 or ops[1].type not in (X86_OP_REG, X86_OP_IMM):
                out["reason"] = f"a store at {a:#x} ({m}) does not say what it stores"
                return out
            if ops[1].type == X86_OP_IMM:
                v = ("imm", ops[1].imm)
            else:
                fn = self.pe.function_of(a)
                start = fn[0] if fn else self._begins[bisect.bisect_right(self._begins, a) - 1]
                v = self.values_before(start, [a]).get(a, {}).get(_norm(insn.reg_name(ops[1].reg)))
            if v == ("imm", 0):
                kinds.append((a, "empties it"))
            elif v and v[0] == "ret" and v[2] and v[2][0] == "ret":
                ctors.add(v[1])
                allocs.add(v[2])
                kinds.append((a, f"an object {v[1]:#x} builds"))
            else:
                out["reason"] = f"the store at {a:#x} stores a value the walk cannot name"
                return out
        if len(ctors) != 1:
            out["reason"] = f"{len(ctors)} constructors store into it"
            return out
        ctor = ctors.pop()
        if self._vt is None:
            self._vt = VTableReader(self.pe)
        vt, _path = self._vt.primary_from_ctor(ctor)
        sec = self.pe.section_of(vt) if vt is not None else None
        if vt is None or sec is None or sec.executable:
            out["reason"] = f"its constructor {ctor:#x} stores no table"
            return out
        slots, _end = self._vt.walk(vt, self._vt.lea_targets())
        alloc = allocs.pop() if len(allocs) == 1 else None
        size = alloc[2][1] if alloc and alloc[2] and alloc[2][0] == "imm" else None
        out.update({"status": "resolved", "constructor": ctor, "size": size, "table": vt,
                    "slots": slots, "stores": kinds})
        return out
