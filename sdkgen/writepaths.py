# SPDX-License-Identifier: MIT
"""What a method writes of the object it is called on, and which of its parameters each written
value is made from (roadmap 3.6: a setter whose method's only write to `this` is one field, of a
value made from its Lua argument, names that field: AINodeAttract::SetMovementSpeed stores at
+0x2B0 the speed its string names).

The walk is storepaths' (sdkgen/storepaths.py: the frame followed, `this` in rcx at entry, each
other parameter register an argument), with what each value is MADE FROM: the parameter registers
(rdx, r8, r9; xmm1 to xmm3) its computation read, by data flow: an instruction's registers (an
address's too: a value read through an argument's pointer is made from it), the frame slots it
reads, and the flags where it reads them (a setcc or cmov after a compare); a call's result is made
from what the parameters its callee reads are (`reads`: argcallees.Callees.param_reads, registers and
stack positions), and from the frame where it reads a frame address it is handed; a call whose
reads are not known (through a pointer, or no `reads`) makes its result from nothing, so that no
value is said to be made from an argument it may not be. A zeroing `xor r, r` reads nothing; a branch the argument chooses makes nothing of it (a constant
stored on one is no value made from it). Paths that meet keep what any of them made a value from. A
value is made from the fields of `this` it is loaded from too (("at", path)), so that a write that
keeps part of what its field held is told from one that sets it: GameBase::SetGore sets bit 3 of the
flags at +0xCC (`and [m], ~8; or [m], eax`), which are not the gore; its value is made from `OLD`.

A WRITE is any instruction storing into memory: at a path from `this` (`this` itself, a member's
object through loads, or an object inside either) it is noted with its path, its width and what its
value is made from; into the frame or a global it is none; into another object (an argument's, a
call's result, a global's) it is none either: PREMISE, a pointer the method is handed or a call
returns is another object than its `this` (a method returning its own this would be read as
another's). A write through a pointer the walk does not know, an indexed write or a string store
into `this`, `this` (or an address inside it) handed to a call in any register but rcx, as a stack
parameter, or to a call through a pointer, or a callee that cannot be followed, makes the writes
NOT KNOWN: they could reach any field. A direct call or jump handed `this` (or an object inside it)
in rcx writes what its callee writes, through its own `this`, at most DEPTH calls down, each value
made from what the call handed the callee's parameters it is made from. A callee handed only other
objects writes nothing of `this`.

THE RESULT: [(path offsets from this, kind, the parameter registers the value is made from, and OLD
where it is made from what the field held)] for a function, or None where its writes are not known; the kind as storepaths gives it (i8 to i64 as wide
as written, f32 and f64 for movss and movsd).
"""

from __future__ import annotations

from typing import Callable, Dict, FrozenSet, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_EFLAGS, X86_REG_RIP

from .retpaths import DEPTH
from .storepaths import ARGS, PARAMS, StorePaths, _chain, _join
from .vtables import _norm, mnemonic

Write = Tuple[Tuple[int, ...], str, FrozenSet[str]]
NONE: FrozenSet[str] = frozenset()
OLD = "old"             # what a written field held before: part of it is kept, or added to
VOLATILE_REGS = ("rax", "rcx", "rdx", "r8", "r9", "r10", "r11",
                 "xmm0", "xmm1", "xmm2", "xmm3", "xmm4", "xmm5")
STRINGS = ("stosb", "stosw", "stosd", "stosq", "movsb", "movsw", "movsq")   # and rep-prefixed ones, string movsd


def _string(m: str, ops) -> bool:
    """A string store (`rep stosq`, `movsb`, ...): not SSE's movss, movsd or a movsx, whose
    mnemonics begin alike (a string movsd has two memory operands, SSE's a register)."""
    return m.startswith("rep") or m in STRINGS or (m == "movsd" and bool(ops) and
                                                     all(op.type == X86_OP_MEM for op in ops))


def _key(name: str) -> tuple:
    return ("dep", name)


def _into_this(v) -> bool:
    """A pointer to `this` or to an object inside it (not one a member points to)."""
    return v == ("this",) or (isinstance(v, tuple) and len(v) == 3 and v[0] == "addr" and v[1] == ("this",))


class WritePaths(StorePaths):
    """The writes each function of one image makes to its `this` (reader, fg: as StorePaths)."""

    ENTRY = {**StorePaths.ENTRY, **{_key(r): frozenset({r}) for r in ARGS}}

    def __init__(self, reader, fg, reads: Optional[Callable[[int], Optional[list]]] = None):
        super().__init__(reader, fg)
        self.reads = reads                               # the parameters a function reads (param_reads)
        self._writes: Dict[Tuple[int, int], Optional[List[Write]]] = {}

    # -- what values are made from -----------------------------------------------------------
    def _made_from(self, insn, ops, st: Dict, regs: Optional[Set[str]] = None) -> FrozenSet[str]:
        """The parameters the values an instruction reads are made from: its registers (`regs`, or
        all it reads), the frame slots it reads, and the flags where it reads them."""
        if regs is None:
            try:
                rd, _wr = insn.regs_access()
            except Exception:  # noqa: BLE001 - capstone raises on some encodings
                return NONE
            regs = {"flags" if r == X86_REG_EFLAGS else _norm(insn.reg_name(r)) for r in rd}
        out: Set[str] = set()
        for r in regs:
            out |= st.get(_key(r), NONE)
        for op in ops:
            if op.type == X86_OP_MEM and (op.access & 1):
                at = self._frame(insn, op, st)
                if at is not None:
                    out |= st.get(_key(("frame", at)), NONE)
                    continue
                a = self._address(st, insn, op)
                path = _chain(a[0]) if a is not None else None
                if path is not None:                     # a field of this, or of what its members hold
                    out.add(("at", path + (a[1],)))
        return frozenset(out)

    def _step(self, insn, st: Dict) -> None:
        """storepaths' step, and what each register, frame slot and the flags it writes are made
        from: what the instruction reads (nothing for a zeroing `xor r, r`)."""
        m, ops = mnemonic(insn), insn.operands
        zeroing = m in ("xor", "sub", "pxor", "xorps", "xorpd") and len(ops) == 2 and ops[1].type == X86_OP_REG \
            and ops[0].type == X86_OP_REG and ops[1].reg == ops[0].reg
        made = NONE if zeroing else self._made_from(insn, ops, st)
        try:
            _rd, wr = insn.regs_access()
            written = {"flags" if r == X86_REG_EFLAGS else _norm(insn.reg_name(r)) for r in wr}
        except Exception:  # noqa: BLE001
            written = set()
        pushed = m == "push" and ops and ops[0].type == X86_OP_REG and "_sp" in st
        slot = st.get(_key(("frame", st["_sp"]))) if m == "pop" and "_sp" in st else None
        super()._step(insn, st)
        for r in written - {"rsp", "rip"}:
            got = slot if m == "pop" else made
            if got:
                st[_key(r)] = got
            else:
                st.pop(_key(r), None)
        if pushed:                                       # the slot the push wrote
            if made:
                st[_key(("frame", st["_sp"]))] = made
            else:
                st.pop(_key(("frame", st["_sp"])), None)

    def _meet_states(self, old: Dict, out: Dict) -> Dict:
        """storepaths' meet, and a value is made from what any path into the block made it from."""
        new = super()._meet_states(old, out)
        for k in set(old) | set(out):
            if isinstance(k, tuple) and k and k[0] == "dep":
                got = old.get(k, NONE) | out.get(k, NONE)
                if got:
                    new[k] = got
            elif isinstance(k, tuple) and k and k[0] == "thisf":
                new[k] = True                            # a pointer into this one path left in the frame
        return new

    # -- the writes ----------------------------------------------------------------------------
    def _observe(self, insn, st: Dict, primary) -> list:
        m, ops = mnemonic(insn), insn.operands
        notes: list = []
        for op in ops:
            if op.type == X86_OP_MEM and (op.access & 2) and m != "push":
                notes += self._write(insn, m, ops, op, st)
        tail = m == "jmp" and ops and (ops[0].type != X86_OP_IMM
                                        or not self.fg.local(ops[0].imm - self.base, primary))
        if m == "call" or tail:
            notes += self._call(insn, ops, st)
        super()._observe(insn, st, primary)              # its bookkeeping of the frame (its notes unused)
        return notes

    def _write(self, insn, m: str, ops, op, st: Dict) -> list:
        """The note for one memory operand an instruction writes."""
        regs = {_norm(insn.reg_name(o.reg)) for o in ops if o.type == X86_OP_REG}
        made = st.get(_key("flags"), NONE) if m.startswith("set") else self._made_from(insn, [], st, regs)
        at = self._frame(insn, op, st)
        if at is not None:                               # the frame: what the slot now holds is made from
            if made:
                st[_key(("frame", at))] = made
            else:
                st.pop(_key(("frame", at)), None)
            for k in [k for k in st if isinstance(k, tuple) and k[:1] == ("thisf",) and at <= k[1] < at + op.size]:
                del st[k]
            if any(_into_this(st.get(r)) for r in regs):
                st[("thisf", at)] = True                 # a pointer into this kept in the frame
            return []
        if not op.mem.base:
            return [("unknown", f"a write to an absolute address at {insn.address - self.base:#x}")]
        base = _norm(insn.reg_name(op.mem.base))
        if op.mem.base == X86_REG_RIP and not op.mem.index:
            return []                                    # a global
        b = st.get(base)
        if b is not None and b[0] in ("const", "static", "sp") and not op.mem.index:
            return []                                    # a global's address in a register; the frame
        if op.mem.index or _string(m, ops):
            if b is None or _into_this(b) or _chain(b) == ():
                return [("unknown", f"an indexed or string write through {base} at {insn.address - self.base:#x}")]
            return []
        a = self._address(st, insn, op)
        if a is None:
            return [("unknown", f"a write through a pointer the walk does not know at {insn.address - self.base:#x}")]
        path = _chain(a[0])
        if path is None:
            return []                                    # another object: an argument's, a call's result
        if op.access & 1:                                # and, or, add...: part of what it held stays
            made |= {OLD}
        return [("write", path + (a[1],), {"movss": "f32", "movsd": "f64"}.get(m, f"i{op.size * 8}"), made)]

    def _call(self, insn, ops, st: Dict) -> list:
        """A call's or tail jump's notes, and what its result is made from."""
        t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
        vals = {r: st.get(r) for r in PARAMS}
        given = sorted(r for r, v in vals.items() if _into_this(v))
        sp = st.get("_sp")
        frames = [v[1] for v in vals.values() if v is not None and v[0] == "sp"]
        read = self.reads(t) if self.reads is not None and t is not None else None
        made: FrozenSet[str] = NONE
        for r in read or ():                             # what the callee reads: its result is made from
            if isinstance(r, str):
                made |= st.get(_key(r), NONE)
                v = st.get(r)
                if v is not None and v[0] == "sp":       # a frame address it reads: what the frame holds there
                    made |= frozenset().union(*(x for k, x in st.items() if isinstance(k, tuple)
                                                and k[:1] == ("dep",) and isinstance(k[1], tuple)
                                                and k[1][0] == "frame" and k[1][1] >= v[1]))
            elif isinstance(r, int) and sp is not None:  # a stack parameter, by position
                made |= st.get(_key(("frame", sp + 0x20 + 8 * (r - 5))), NONE)
        handed = {r: st.get(_key(r), NONE) for r in ARGS}
        notes: list = []
        stack = sp is not None and any(isinstance(k, tuple) and k[:1] == ("thisf",) and sp + 0x20 <= k[1] < sp + 0x60
                                        for k in st)
        if stack or (frames and any(isinstance(k, tuple) and k[:1] == ("thisf",) and k[1] >= min(frames) for k in st)):
            notes.append(("unknown", f"a call at {insn.address - self.base:#x} is handed a pointer into this "
                                     f"through the frame"))
        elif given and (t is None or given != ["rcx"]):
            notes.append(("unknown", f"a call at {insn.address - self.base:#x} is handed a pointer into this "
                                     f"in {', '.join(given)}" + (" through a pointer" if t is None else "")))
        elif given:
            notes.append(("call", t, vals["rcx"], handed))
        changed = self._changed(t)
        for r in VOLATILE_REGS:                          # what the call leaves: its result, and what the callee keeps
            if changed is None or r in ("rax", "xmm0") or r in changed:
                st.pop(_key(r), None)
        if made:
            st[_key("rax")] = made
            st[_key("xmm0")] = made
        st.pop(_key("flags"), None)
        if sp is not None:                               # its home space and what it is handed
            low = min(frames) if frames else None
            for k in [k for k in st if isinstance(k, tuple) and k[:1] == ("dep",) and isinstance(k[1], tuple)
                      and k[1][0] == "frame" and (sp <= k[1][1] < sp + 0x20 or (low is not None and k[1][1] >= low))]:
                del st[k]
        return notes

    def writes(self, f: int, depth: int = DEPTH) -> Optional[List[Write]]:
        """[(path from this, kind, parameters the value is made from)] f writes to its `this`, its
        callees' writes through the `this` it hands them included; None where not known."""
        key = (f, depth)
        if key in self._writes:
            return self._writes[key]
        self._writes[key] = None                         # recursion guard: calling itself is not known
        w = self.walk(f)
        if w is None:
            return None
        out: Set[Write] = set()
        for item in w["noted"]:
            if item[0] == "unknown":
                return None
            if item[0] == "write":
                out.add((item[1], item[2], _kept_old(item[1], item[3])))
            elif item[0] == "call":
                _k, t, at, handed = item
                sub = self.writes(t, depth - 1) if t is not None and depth > 0 else None
                if sub is None:
                    return None
                for path, kind, made in sub:
                    joined = _join(at, path)
                    if joined is None:
                        return None
                    made = frozenset().union(*(handed.get(r, NONE) if r != OLD else {OLD} for r in made))
                    out.add((joined, kind, _kept_old(joined, made)))
        got = sorted(out, key=lambda x: (x[0], x[1], sorted(x[2])))
        self._writes[key] = got
        return got


def _kept_old(path: Tuple[int, ...], made: FrozenSet) -> FrozenSet[str]:
    """What a value written at `path` is made from, the fields it is loaded from told by one word: OLD
    where one of them is the field written."""
    return frozenset(r for r in made if isinstance(r, str)) | ({OLD} if ("at", path) in made else NONE)


def one_field(writes: Optional[List[Write]], reg: str) -> Optional[Tuple[int, str]]:
    """(offset, kind) of the one field of `this` a method writes, where every write it makes to
    `this` is that field, as one kind (writes into objects its members point to aside), and one of
    them stores a value made from parameter `reg`; None otherwise, and where any keeps part of what the
    field held (one bit of a flags word is not the word, a sum not what was added)."""
    if not writes:
        return None
    own = {(p[0], kind) for p, kind, _m in writes if len(p) == 1}
    if len(own) != 1 or any(len(p) == 1 and OLD in made for p, _k, made in writes):
        return None
    (off, kind), = own
    if not any(len(p) == 1 and reg in made for p, _k, made in writes):
        return None
    return off, kind
