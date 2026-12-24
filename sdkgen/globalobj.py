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
  pointer, from just after the int3 padding before it, or from where a pointer stored in data
  points (a leaf function has no .pdata row, and may have no padding before it), or from right
  after the end of a function decoded before it (a leaf packed against it). A place no
  decoded instruction confirms, where some reading of its bytes writes the global or takes its
  address (the opcode right before a ModRM decides that, wherever decoding starts: may_write), an
  instruction that takes the global's address (lea), or the global's address stored as data
  leaves the global UNRESOLVED: code could write it unseen.
- STORES. An instruction that writes the global (a mov, an exchange, a read-modify-write) is a
  store. Only `mov qword [rip + g], reg` and `mov qword [rip + g], imm` say what they store; any
  other store leaves the global unresolved, but `and qword [rip + g], 0`, MSVC's short store of
  zero, which empties it. The stored value comes from a constant propagation
  over the storing function's blocks, from its entry (rcx: the object it is called on), through
  its frame (the stack pointer from entry, pushes and pops, 8-byte slots: a this saved in its home
  slot): a call replaces rax, rcx, rdx and r8-r11, the frame below its own home space and every
  slot from the lowest frame address it is handed (what it left there, at that address), keeps
  rbx, rbp, rdi, rsi and r12-r15 (Win64), a call that never returns (luastack.raises: the
  fatal-error report) ends its path, and two paths that meet keep only the values they agree on.
  A member read through the object the function is called on is named in the reason it gives. A store of zero empties the global. A store of what `call C`
  returned, where C was given what an earlier call returned (fresh memory), stores an object C
  builds; a store of the object the storing function C is called on stores an object C builds too
  (a singleton that registers itself). A store of what a call returned, given no fresh object in
  rcx and in rdx the key a call made from a constant string, stores the RECORD that string names
  (a table of the game's database, cached by name: "Quest/Quests").
- RESOLVED: every store is an object's or empties it, every C is the same function, and C stores
  a table at [this + 0] (vtables.primary_from_ctor). The table's slots are read as a class's are.
  An OBJECT: the same, where C stores no table (nothing to call through). A RECORD: every store
  but those that empty it holds the same record.
"""

from __future__ import annotations

import array
import bisect
import re
import struct
from typing import Callable, Dict, Iterable, Iterator, List, Optional, Tuple

from capstone import CS_AC_WRITE
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from .flowgraph import MAX_BLOCKS, FlowGraph
from .registers import clobbers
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


class PlacesByTarget:
    """Which places of the code reach which targets, from every (place, target): built once, so that
    asking for one target does not read the whole code again."""
    BIAS = 1 << 33                                       # a target read from junk bytes may lie before the image

    def __init__(self, pairs: Iterable[Tuple[int, int]]):
        self._keys = array.array("Q", sorted((t + self.BIAS) << 30 | p for p, t in pairs))

    def between(self, lo: int, hi: int) -> List[int]:
        """The places whose target lies in [lo, hi], in the order of the code."""
        a = bisect.bisect_left(self._keys, (lo + self.BIAS) << 30)
        b = bisect.bisect_left(self._keys, (hi + 1 + self.BIAS) << 30)
        return sorted(k & 0x3FFFFFFF for k in self._keys[a:b])


class GlobalObjects:
    """The object behind each global pointer a walk calls through, resolved once per global."""

    def __init__(self, reader, ends: Optional[Callable[[int], bool]] = None):
        self.r = reader                      # a BindingReader: pe, md (detail on), _block, entries
        self.ends = ends or (lambda t: False)            # a call of t never returns (luastack.raises)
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
        self._ptrs: Optional[List[int]] = None            # code addresses stored in data
        self._jumps: Optional[PlacesByTarget] = None      # every jmp rel32 and jcc rel32
        self._rips: Optional[PlacesByTarget] = None       # every ModRM of [rip + disp32], by what no immediate gives
        self._clobbers: Dict[Tuple[int, int], frozenset] = {}   # registers.clobbers, by (function, depth)

    # -- references --------------------------------------------------------------------------
    def references(self, g: int) -> Tuple[Dict[int, object], List[int]]:
        """({address: instruction} whose rip-relative operand is g, disp32 places none confirms)."""
        found: Dict[int, object] = {}
        unconfirmed: List[int] = []
        if self._rips is None:
            unpack = struct.unpack_from
            self._rips = PlacesByTarget(
                (rva + m.start(), rva + m.start() + 5 + unpack("<i", raw, m.start() + 1)[0])
                for rva, raw in self._code for m in _MODRM_RIP.finditer(raw, 0, max(0, len(raw) - 5)))
        for place in sorted(p for k in IMM_LENGTHS for p in self._rips.between(g - k, g - k)):
            insn = self._decoded_at(place + 1)
            if insn is None:
                if self.may_write(place, g):
                    unconfirmed.append(place)
                # else: whatever instruction holds the place reads g, or none references it
            elif self._rip_target(insn) == g:
                found[insn.address - self.base] = insn
            # else: an instruction whose immediate is longer than this place assumed; not g
        return found, unconfirmed

    def may_write(self, place: int, g: int) -> bool:
        """Whether some reading of the bytes at `place` (a ModRM byte, its disp32 after it) is an
        instruction that writes g or takes its address: one decoded from each start up to 14 bytes
        before it whose rip-relative operand is g, with its disp32 there. The opcode right before a
        ModRM decides what its operand is, wherever decoding starts, so a place whose every reading
        only reads g (or none references g) cannot store into it, even in code no decoding reaches
        (Steam's DRM wrapper, .bss)."""
        for s in range(place - 14, place):
            insn = next(self.r.md.disasm(self.pe.read(s, 16), self.base + s), None)
            if insn is None or s + insn.disp_offset != place + 1 or self._rip_target(insn) != g:
                continue
            m = mnemonic(insn)
            if m == "lea" or m in READ_MODIFY_WRITE or any(
                    op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP and op.access & CS_AC_WRITE
                    for op in insn.operands):
                return True
        return False

    def _decoded_at(self, disp_at: int):
        """The instruction whose disp32 starts at `disp_at`: found by following the control flow
        from where a function that holds it may start (_starts)."""
        for entries in self._starts(disp_at):
            got = self._held_by(disp_at, entries)
            if got is not False:
                return got
        return None

    def holder(self, at: int) -> Optional[int]:
        """The function the instruction at `at` is part of: the one .pdata says, or, for a leaf's (it has no row), the start whose
        control flow reaches it; None where none is seen to."""
        f = self.fg.primary(at)
        if f is not None:
            return f
        return next((e for entries in self._starts(at) for e in entries if at in self._descent(e)), None)

    def _starts(self, disp_at: int) -> Iterator[List[int]]:
        """Where a function that holds a place may start, the likeliest first: the nearest entries before
        it (the exe pads code with bytes a linear sweep misreads), then, each found only when asked for,
        what jumps to it, what points at it and what ends before it."""
        if self._entries is None:
            self._entries = sorted(self.fg.entries)
        i = bisect.bisect_right(self._entries, disp_at) - 1
        tried = [self._entries[j] for j in range(i, max(-1, i - TRIED_ENTRIES), -1)]
        fn = self.pe.function_of(disp_at)
        if fn:
            # the function .pdata says holds the place decodes it first (cold code split off its
            # function too): a call's target inside one of its instructions is no entry to trust
            tried = [fn[0]] + [e for e in tried if e != fn[0]]
        yield tried
        # code with no .pdata row: reached only from the functions that jump into it
        sources = self._jump_sources(disp_at - JUMP_WINDOW, disp_at)
        more = [self.fg.primary(src) or self._entries[max(0, bisect.bisect_right(self._entries, src) - 1)]
                for src in sources]
        yield [e for e in more if e not in tried]
        # a function reached only through a pointer (a table's slot): no call or jump names it, but
        # MSVC pads between functions with int3, so it starts right after the padding before it
        start = self._after_padding(disp_at)
        yield [start] if start is not None and start not in tried else []
        # or, with no padding before it (a leaf function has no .pdata row either), where a pointer
        # stored in data points: the nearest such addresses before the place
        ptrs = self.pointed()
        j = bisect.bisect_right(ptrs, disp_at) - 1
        near = [ptrs[k] for k in range(j, max(-1, j - TRIED_ENTRIES), -1)
                if disp_at - ptrs[k] < REACH and ptrs[k] not in tried and ptrs[k] != start]
        yield near
        # or packed right after the end (a ret or a jmp) of a function decoded before the place: a
        # leaf needs neither a .pdata row nor padding, and nothing may point at it in the image
        after = set()
        for e in [x for x in tried + near + [start] if x is not None]:
            insns = self._descent(e)
            for a, insn in insns.items():
                end = a + insn.size
                if mnemonic(insn) in ("ret", "jmp") and end <= disp_at < end + REACH and end not in insns:
                    after.add(end)
        yield sorted(after, reverse=True)[:TRIED_ENTRIES]

    def pointed(self) -> List[int]:
        """Every code address stored as an aligned 8-byte value in a section that is no code (a
        table's slot, a callback's pointer): where functions reached only through a pointer start."""
        if self._ptrs is None:
            spans = [(sec.rva, sec.rva + sec.vsize) for sec in self.pe.sections if sec.executable]
            lo, hi = min(a for a, _b in spans), max(b for _a, b in spans)
            out = set()
            for sec in self.pe.sections:
                if sec.executable or not sec.raw_size:
                    continue
                raw = self.pe.section_raw(sec)
                for (v,) in struct.iter_unpack("<Q", raw[:len(raw) // 8 * 8]):
                    t = v - self.base
                    if lo <= t < hi and any(a <= t < b for a, b in spans):
                        out.add(t)
            self._ptrs = sorted(out)
        return self._ptrs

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
        if self._jumps is None:
            self._jumps = PlacesByTarget(
                (rva + m.start(), rva + m.end() + 4 + struct.unpack_from("<i", raw, m.end())[0])
                for rva, raw in self._code for m in _JUMP32.finditer(raw, 0, max(0, len(raw) - 6)))
        return self._jumps.between(lo, hi)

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
    def values_before(self, fn: int, sites: List[int], inner: bool = False) -> Dict[int, Dict]:
        """Register values just before each site, by constant propagation over fn's blocks, from
        fn's entry with the object it is called on in rcx ("this"); a path ends at a call that
        never returns. With `inner`, `lea r, [this + off]` or `add r, off` on this (off > 0) gives
        ("inner", fn, off): an object inside fn's own, and the same from such an address adds up
        (methods.py asks for it; the globals' reading does not)."""
        primary = self.fg.primary(fn)
        entry: Dict[int, Dict] = {fn: {"rcx": ("this", fn), "_sp": 0}}
        work, done = [fn], 0
        at: Dict[Tuple[int, int], Dict] = {}             # (block, site): the state of its last visit
        while work and done < MAX_BLOCKS:
            start = work.pop()
            done += 1
            st = dict(entry[start])
            blk = self.r._block(start)
            ended = False
            for insn in blk:
                a = insn.address - self.base
                if a in sites:
                    at[(start, a)] = dict(st)
                m = mnemonic(insn)
                self._transfer(insn, m, insn.operands, st, inner)
                if m == "call" and insn.operands and insn.operands[0].type == X86_OP_IMM \
                        and self.ends(insn.operands[0].imm - self.base):
                    ended = True                         # it never returns: the path ends here
                    break
            for s in ([] if ended else self.fg.successors(blk, primary)):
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

    def _frame_at(self, insn, op, st) -> Optional[int]:
        """The frame offset (from the stack pointer at entry) a memory operand names, when known."""
        if op.type != X86_OP_MEM or not op.mem.base or op.mem.index:
            return None
        b = _norm(insn.reg_name(op.mem.base))
        v = ("sp", st["_sp"]) if b == "rsp" and "_sp" in st else st.get(b)
        return v[1] + op.mem.disp if v and v[0] == "sp" else None

    def _frame_step(self, insn, m, ops, st) -> bool:
        """The stack pointer and the frame: pushes and pops, rsp moved by a constant, a register
        given a frame address (mov rbp, rsp; lea rax, [rsp + 8]), and 8-byte stores and loads of
        frame slots (a this saved in its home slot and loaded again)."""
        if m in ("push", "pop") and len(ops) == 1 and ops[0].type == X86_OP_REG and "_sp" in st:
            r = _norm(insn.reg_name(ops[0].reg))
            if m == "push":
                st["_sp"] -= 8
                v = st.get(r)
                if v is not None:
                    st[("frame", st["_sp"])] = v
                else:
                    st.pop(("frame", st["_sp"]), None)
            else:
                v = st.get(("frame", st["_sp"]))
                if v is not None:
                    st[r] = v
                else:
                    st.pop(r, None)
                st["_sp"] += 8
            return True
        if len(ops) != 2:
            return False
        if ops[0].type == X86_OP_REG and _norm(insn.reg_name(ops[0].reg)) == "rsp":
            if m in ("sub", "add") and ops[1].type == X86_OP_IMM and "_sp" in st:
                st["_sp"] += -ops[1].imm if m == "sub" else ops[1].imm
            else:
                st.pop("_sp", None)                      # rsp set some other way: the frame is lost
            return True
        if ops[0].type == X86_OP_REG and m in ("mov", "lea"):
            d = _norm(insn.reg_name(ops[0].reg))
            if m == "mov" and ops[1].type == X86_OP_REG and _norm(insn.reg_name(ops[1].reg)) == "rsp":
                if "_sp" in st:
                    st[d] = ("sp", st["_sp"])
                else:
                    st.pop(d, None)
                return True
            at = self._frame_at(insn, ops[1], st)
            if at is not None:
                v = ("sp", at) if m == "lea" else st.get(("frame", at)) if ops[0].size == 8 else None
                if v is not None:
                    st[d] = v
                else:
                    st.pop(d, None)
                return True
        if ops[0].type == X86_OP_MEM and m == "mov":
            at = self._frame_at(insn, ops[0], st)
            if at is not None:
                v = st.get(_norm(insn.reg_name(ops[1].reg))) if ops[1].type == X86_OP_REG and ops[0].size == 8 else None
                if v is not None:
                    st[("frame", at)] = v
                else:
                    st.pop(("frame", at), None)
                return True
        return False

    def _transfer(self, insn, m, ops, st, inner: bool = False) -> None:
        if self._frame_step(insn, m, ops, st):
            return
        if m == "call":
            t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
            given, key = st.get("rcx"), st.get("rdx")
            areas = [v[1] for r in ("rcx", "rdx", "r8", "r9") if (v := st.get(r)) and v[0] == "sp"]
            # a register the callee is not seen to change stays (registers.clobbers: a constructor
            # keeps rcx across its base's); a call through a pointer changes every one
            changed = clobbers(self.r, self.base, self.fg, self.ends, self._clobbers, t) if t is not None else None
            for r in VOLATILE:
                if changed is None or r == "rax" or r in changed:
                    st.pop(r, None)
            low = min(areas) if areas else None
            for k in [k for k in st if isinstance(k, tuple) and k[0] == "frame"
                      and (k[1] < st.get("_sp", 0) + 0x20 or (low is not None and k[1] >= low))]:
                del st[k]                                # the callee's home space and below, and what it is handed
            if t is not None:
                for x in areas:
                    st[("frame", x)] = ("output", t, x)  # what the call left in a frame area it was given
            if t is not None:
                st["rax"] = ("ret", t, given, key)      # what it returns, given rcx and rdx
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
            if inner and m == "add" and src.type == X86_OP_IMM and ops[0].size == 8 and src.imm > 0:
                v = st.get(d)
                if v and v[0] in ("this", "inner"):
                    st[d] = ("inner", v[1], (v[2] if v[0] == "inner" else 0) + src.imm)   # add rcx, 0x1C0
                    return
            if m == "lea" and src.type == X86_OP_MEM and src.mem.base == X86_REG_RIP and not src.mem.index:
                st[d] = ("rip", insn.address - self.base + insn.size + src.mem.disp)   # an image address
                return
            if m == "lea" and src.type == X86_OP_MEM and src.mem.base and not src.mem.index \
                    and src.mem.base != X86_REG_RIP:
                v = st.get(_norm(insn.reg_name(src.mem.base)))
                if v and v[0] == "imm":
                    st[d] = ("imm", v[1] + src.mem.disp)         # lea ecx, [r12 + 0x18] with r12 = 0
                elif inner and v and v[0] == "this" and src.mem.disp > 0 and ops[0].size == 8:
                    st[d] = ("inner", v[1], src.mem.disp)       # an object inside the one fn is called on
                elif inner and v and v[0] == "inner" and src.mem.disp >= 0 and ops[0].size == 8:
                    st[d] = ("inner", v[1], v[2] + src.mem.disp)   # further inside it
                else:
                    st.pop(d, None)
                return
            if m == "mov" and src.type == X86_OP_MEM and src.mem.base and not src.mem.index and ops[0].size == 8 \
                    and src.mem.base != X86_REG_RIP:
                v = st.get(_norm(insn.reg_name(src.mem.base)))
                if v and v[0] == "this":
                    st[d] = ("member", v[1], src.mem.disp)     # a member of the object fn is called on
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
        ctors, allocs, kinds, records = set(), set(), [], set()
        for a, insn, m in stores:
            ops = insn.operands
            if m == "and" and len(ops) == 2 and ops[0].size == 8 and ops[1].type == X86_OP_IMM and ops[1].imm == 0:
                kinds.append((a, "empties it"))         # and qword [rip + g], 0: MSVC's short store of zero
                continue
            if m != "mov" or ops[0].size != 8 or ops[1].type not in (X86_OP_REG, X86_OP_IMM):
                out["reason"] = f"a store at {a:#x} ({m}) does not say what it stores"
                return out
            if ops[1].type == X86_OP_IMM:
                v = ("imm", ops[1].imm)
            else:
                fn = self.pe.function_of(a)
                start = fn[0] if fn else self._begins[bisect.bisect_right(self._begins, a) - 1]
                v = self.values_before(start, [a]).get(a, {}).get(_norm(insn.reg_name(ops[1].reg)))
            name = self.record_name(v)
            if v == ("imm", 0):
                kinds.append((a, "empties it"))
            elif v and v[0] == "ret" and v[2] and v[2][0] == "ret":
                ctors.add(v[1])
                allocs.add(v[2])
                kinds.append((a, f"an object {v[1]:#x} builds"))
            elif name is not None:
                records.add((v[1], v[3][1], name))
                kinds.append((a, f"the record {name}"))
            elif v and v[0] == "this":
                ctors.add(v[1])                          # the object the storing function is called on
                kinds.append((a, f"the object {v[1]:#x} is called on"))
            elif v and v[0] == "output":
                out["reason"] = (f"the store at {a:#x} stores what the call {v[1]:#x} left in a frame area it was "
                                 f"given (its type is item 3.4's)")
                return out
            elif v and v[0] == "member":
                out["reason"] = (f"the store at {a:#x} stores the member at {v[2]:+#x} of the object {v[1]:#x} is "
                                 f"called on (its type is item 3.4's)")
                return out
            else:
                out["reason"] = f"the store at {a:#x} stores a value the walk cannot name"
                return out
        if records:
            if ctors or len(records) != 1:
                out["reason"] = f"it holds {len(records)} records" + (" and objects" if ctors else "")
                return out
            lookup, key, name = records.pop()
            out.update({"status": "record", "name": name, "lookup": lookup, "key": key, "stores": kinds})
            return out
        if len(ctors) != 1:
            out["reason"] = f"{len(ctors)} constructors store into it"
            return out
        ctor = ctors.pop()
        alloc = allocs.pop() if len(allocs) == 1 else None
        size = alloc[2][1] if alloc and alloc[2] and alloc[2][0] == "imm" else None
        got = self.table_of(ctor)
        if got is None:
            # an object with no table: nothing to call through, its constructor names it
            out.update({"status": "object", "constructor": ctor, "size": size, "stores": kinds})
            return out
        vt, slots = got
        out.update({"status": "resolved", "constructor": ctor, "size": size, "table": vt,
                    "slots": slots, "stores": kinds})
        return out

    def table_of(self, ctor: int) -> Optional[Tuple[int, List[int]]]:
        """The table a constructor stores at its object's start, and its slots (VTableReader); None
        for an object with no table (one the constructor does not store, or one lying in code). A
        filled member's object is read so too (fills.py)."""
        if self._vt is None:
            self._vt = VTableReader(self.pe)
        vt, _path = self._vt.primary_from_ctor(ctor)
        sec = self.pe.section_of(vt) if vt is not None else None
        if vt is None or sec is None or sec.executable:
            return None
        slots, _end = self._vt.walk(vt, self._vt.lea_targets())
        return vt, slots

    def record_name(self, v) -> Optional[str]:
        """The record a stored value is, when it is one: what a call returned, given in rdx the key a
        call made from a constant string of printable text, which names the record (Steam:
        `0x45A0E0(db, 0x115B52C(buf, "Faction/LocationLists"))`, a table of the game's database
        looked up by its name). A call given fresh memory in rcx builds an object: that rule is
        asked first."""
        if not (v and v[0] == "ret" and len(v) > 3):
            return None
        key = v[3]
        if not (key and key[0] == "ret" and len(key) > 3 and key[3] and key[3][0] == "rip"):
            return None
        text = self.pe.cstr(key[3][1])
        return text if text and all(" " <= c <= "~" for c in text) else None
