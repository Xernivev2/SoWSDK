# SPDX-License-Identifier: MIT
"""Whole Lua slots in the argument walk (sdkgen/argflow.py): copies of a slot, stores over a slot,
the tables a read or a store reaches, and the stack guard (roadmap 1.4, limit E).

A Lua value is 16 bytes: a tag dword at +0, the value at +8. The engine copies whole values with
16-byte moves (movups, movaps, movdqu, movdqa): into the frame (the VM's table access is given
copies of its table and its key), from one stack slot to another (lua_insert, lua_remove and
lua_pushvalue move slots so) and over a slot (a table read leaves its value where its key was).

FORMS, in a walk's state beside argvalues':

- ("slot", e): a copy of the Lua slot that holds the stack entry e (an argument's number, or a
  push record ("t", i)). The registry and the globals table are entries of their own, records
  {"by": "registry"} and {"by": "globals"}, made once per walk.
- ("slotaddr", e): the address of the registry's or the globals table's slot.
- ("gstate",): the global state, [L + 0x10].
- ("tv", tag, value): a value built in the frame, a constant tag stored at +0 (and what was stored
  at +8) read back as one 16-byte value (lua_createtable and the userdata maker push so).
- ("nilv",): a 16-byte constant in the image whose tag dword is 0: nil.
- ("lowtag", t): a slot's tag dword whose low four bits are t (the rest not known).
- ("via", e) and ("viaval", e): a pointer or a number, and a 16-byte value, read through the
  object slot e holds (its value's pointer, then anything loaded or computed from that).
- ("cstr", parts): the address of a frame buffer holding a C string, the image strings at `parts`
  one after another (what a call is given where the walk knows the buffer's text).
- Frame memory: 16-byte values at ("slotf", d), dwords stored there at ("dw", d), a C string's
  parts at ("str", d).

RULES

- A slot's address: the top or the base plus a multiple of 16, inside the modelled stack (what
  index2adr computes for a constant index: the base + 16 (i - 1), or the top + 16 i); [L + 0x10]
  + 0x1D0 (the registry: LUA_REGISTRYINDEX's slot); L + 0x70 (the globals table:
  LUA_GLOBALSINDEX's slot).
- A 16-byte load from a slot's address copies the slot; copies through registers and the frame
  keep it. A store at the top of a copy pushes the copied entry again when the top rises over it
  (lua_pushvalue; an argument's copy is a record of its own, so the argument is still where it
  was). A store over a slot below the top replaces its entry: a copy of a slot is that slot's
  entry, a value built in the frame or nil is an inline record, anything else a new record
  {"by": "store"}. A tag or a value stored alone over a slot below the top is such a store too.
- A dword load of a slot's tag, where every record the slot stands for has one tag, holds that tag
  in its low four bits; masked to them (`and r, 0xf`) it is the tag, so a type check of a value
  the walk made is decided (ParticleSurface's reader takes GameBase's metatable when its lookup left
  nil, and never indexes the nil).
- The VM's table access (argflow's premise) reads the table its third argument (r8) points at a
  copy of: the read's record names it ("table"). Its result's address (rax) holds the value read.
- PREMISE: the VM's table store, a call given the Lua state in rcx and the addresses of the two
  slots below the top in r8 and r9 (the key, then the value: lua_settable), leaves the stack as it
  is and stores the value at the key in the table whose slot rdx points at (`stores`). It can
  reach the call routine through __newindex, which no walk can bound.
- PREMISE: an inlined copy of the VM's table access reads what the access reads. Where a store
  over a slot holding a key K writes, on one path, the value the VM's table access returned for a
  table T and that key, a value read through T's object and written there on another path is
  T[K] too (the inlined fast path: a node of T's, or of a table its metatable leads to). Without
  such a path, the value is only a store.
- A C string in a frame buffer: a zero byte stored at its start empties it; a call that, run on
  the emulator (emulate.py) to its first call, passes its rcx and rdx to an import the C runtime
  documents as appending or copying a string (strncat_s, strcat_s: append; strncpy_s, strcpy_s:
  copy; each (destination, size, source)) appends or copies the image string in rdx. PREMISE: the
  C runtime's import does what it documents. A call given the buffer's address is given its text
  ("cstr"): the registration of a record class names its metatable through such a buffer.
- The stack guard (luastack): its constructor, called with a frame address and (args, results),
  or inlined (the count (top - base) / 16 at the frame's +0, that count - args + results at +4),
  and its destructor, called with the frame, which leaves exactly the count at +4: extra slots
  popped, missing ones pushed as nil. The handler's own guard is not applied (its results control
  would hold by construction); a callee's is, and a registration's (`own_guards`).
"""

from __future__ import annotations

from typing import Dict, List, Optional

from capstone import CS_AC_WRITE
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from .argvalues import COMPARE, ZEROING, is_arg, is_ret
from .bindings import L_STATE
from .emulate import Emu, EmuError
from .vtables import _norm, mnemonic

WHOLE = ("movups", "movaps", "movdqu", "movdqa")
GLOBAL_STATE, REGISTRY_SLOT, GLOBALS_SLOT = 0x10, 0x1D0, 0x70
SLOT, VALUE = 0x10, 8
GUARD_TARGET = 4                         # the guard frame: the count it leaves, at +4
SLOTTY = ("slot", "tv", "nilv", "viaval")  # the 16-byte forms
MAX_FORKS = 4                            # stacks a callee may leave that the walk goes on with
STRING_SPAN = 0x100                      # bytes a C string fact covers in the frame
STRING_OPS = {"strncat_s": "append", "strcat_s": "append", "strncpy_s": "copy", "strcpy_s": "copy"}
_DST, _SRC, _STACK = 0x7FF000000000, 0x7FE000000000, 0x7FD000100000   # the emulated run's addresses


class Slots:
    """The slot rules, a mixin of ArgFlow: it uses argvalues' lin, const, frame_key and rebase,
    and argflow's pushed, records and mark_written. A walk's records start with start_walk."""

    # -- a walk's records ------------------------------------------------------------------
    def start_walk(self):
        """A new root walk (a binding, a registration): its records and what it finds."""
        self.pushes: List[Dict] = []
        self._named: Dict[str, tuple] = {}
        self.stores: List[Dict] = []            # the table stores the walk saw (registry.py)
        self._reads: Dict[tuple, tuple] = {}    # a table read's entry -> (table entry, key entry)
        self._anchors = set()                   # (store site, table, key) a read was stored at
        self._pending: List[tuple] = []         # inlined reads, waiting for their anchor
        self._vm: Dict[tuple, tuple] = {}       # (site, table, key) -> the read's entry
        if not hasattr(self, "_string_ops"):
            self._string_ops: Dict[int, Optional[str]] = {}

    def callers_slots(self, n: int = 8) -> tuple:
        """Slots a walk that does not start at a binding's handler finds below its own: records of
        their own, whatever the caller left there."""
        return tuple(self.pushed({"by": "caller"}) for _ in range(n))

    def named_entry(self, kind: str):
        """The entry of the registry's or the globals table's slot, one per walk."""
        e = self._named.get(kind)
        if e is None:
            e = self._named[kind] = self.pushed({"by": kind})
        return e

    def finish_walk(self, res) -> None:
        """An inlined read whose store a VM read reaches too is a read (the premise, listed in
        `premise`); any other is a store."""
        for site, table, key, entry in self._pending:
            rec = self.pushes[entry[1]]
            if (site, table, key) in self._anchors:
                res.premise.add(f"{site:#x}")
            else:
                rec.clear()
                rec.update({"by": "store", "at": f"{site:#x}"})
        self._pending = []

    # -- addresses -------------------------------------------------------------------------
    def slot_place(self, v, disp, st):
        """(stack index, offset in the slot) of the address v + disp: index 0 is the base's slot,
        len(stack) the slot at the top. None when it is no address in the modelled stack."""
        stk = st.get("_stk")
        x = self.lin(v) if v is not None else None
        if x is None or stk is None or x[0] + x[1] != 1:
            return None
        off = x[0] * SLOT * len(stk) + x[2] + disp       # bytes above the base
        if off.denominator != 1 or off < 0:
            return None
        i, within = divmod(int(off), SLOT)
        return (i, within) if i <= len(stk) else None

    def named_address(self, insn, m, ops, st) -> bool:
        """The global state, and the registry's and the globals table's slots."""
        if len(ops) != 2 or ops[0].type != X86_OP_REG or ops[0].size != 8:
            return False
        d, src = _norm(insn.reg_name(ops[0].reg)), ops[1]
        got = None
        if src.type == X86_OP_MEM and src.mem.base and not src.mem.index and src.mem.base != X86_REG_RIP:
            bv = st.get(_norm(insn.reg_name(src.mem.base)))
            if m == "mov" and bv == L_STATE and src.mem.disp == GLOBAL_STATE:
                got = ("gstate",)
            elif m == "lea" and bv == ("gstate",) and src.mem.disp == REGISTRY_SLOT:
                got = ("slotaddr", self.named_entry("registry"))
            elif m == "lea" and bv == L_STATE and src.mem.disp == GLOBALS_SLOT:
                got = ("slotaddr", self.named_entry("globals"))
        elif m == "add" and src.type == X86_OP_IMM and src.imm == REGISTRY_SLOT and st.get(d) == ("gstate",):
            got = ("slotaddr", self.named_entry("registry"))
        if got is None:
            return False
        self.mark_written(insn, st)
        st[d] = got
        return True

    # -- what 16 bytes hold ----------------------------------------------------------------
    def mem_value(self, insn, op, st):
        """What a 16-byte memory operand holds, in the slot forms, or None."""
        if op.mem.base == X86_REG_RIP and not op.mem.index:
            raw = self.r.pe.read(insn.address - self.base + insn.size + op.mem.disp, 4)
            return ("nilv",) if raw == b"\0\0\0\0" else None
        if not op.mem.base or op.mem.index:
            return None
        k = self.frame_key(insn, op, st)
        if k is not None:
            v = st.get(("slotf", k[1]))
            if v is not None:
                return v
            tag = st.get(("dw", k[1]))
            if tag is not None and tag[0] == "imm" and 0 <= tag[1] <= 0xF:
                val = st.get(("stk", k[1] + VALUE))
                return ("tv", tag[1], val if (is_arg(val) or is_ret(val)) else None)
            return None
        bv = st.get(_norm(insn.reg_name(op.mem.base)))
        if bv is None:
            return None
        if bv[0] == "slotaddr" and op.mem.disp == 0:
            return ("slot", bv[1])
        if bv == ("gstate",) and op.mem.disp == REGISTRY_SLOT:
            return ("slot", self.named_entry("registry"))
        if bv == L_STATE and op.mem.disp == GLOBALS_SLOT:
            return ("slot", self.named_entry("globals"))
        got = st.get("_vmres")
        if got is not None and bv == got[0] and op.mem.disp == 0:
            return ("slot", got[1])                       # what the VM's table access returned
        if bv[0] == "via":
            return ("viaval", bv[1])
        p = self.slot_place(bv, op.mem.disp, st)
        stk = st["_stk"] if p is not None else None
        if p is not None and p[1] == 0 and p[0] < len(stk):
            return ("slot", stk[p[0]])
        return None

    def entry_of(self, v, a: int, over):
        """The stack entry a 16-byte value stored over a slot holding `over` makes."""
        if v is not None and v[0] == "slot":
            if v[1] in self._reads:
                t, k = self._reads[v[1]]
                self._anchors.add((a, t, k))
            return v[1]
        if v is not None and v[0] == "tv":
            return self.pushed(dict({"by": "inline", "tag": v[1]}, **({"value": v[2]} if v[2] else {})))
        if v is not None and v[0] == "nilv":
            return self.pushed({"by": "inline", "tag": 0})
        if v is not None and v[0] == "viaval" and not isinstance(over, int):
            entry = self.pushed({"by": "table read", "table": self.records(v[1]), "key": self.records(over),
                                 "inlined": f"{a:#x}"})
            self._pending.append((a, v[1], over, entry))
            return entry
        return self.pushed({"by": "store", "at": f"{a:#x}"})

    def copy_entry(self, v):
        """The entry a 16-byte value stored at the top pushes: a slot's own entry again (an
        argument's, a record of its own), a value built in the frame or nil an inline record."""
        if v[0] == "slot":
            return self.pushed({"by": "argument", "value": ("arg", v[1], None, (), 8, ())}) \
                if isinstance(v[1], int) else v[1]
        if v[0] == "tv":
            return self.pushed(dict({"by": "inline", "tag": v[1]}, **({"value": v[2]} if v[2] else {})))
        if v[0] == "nilv":
            return self.pushed({"by": "inline", "tag": 0})
        return self.pushed({"by": "inline"})

    def replace(self, st, i: int, entry, res, a: int) -> None:
        stk = list(st["_stk"])
        old, stk[i] = stk[i], entry
        st["_stk"] = tuple(stk)
        if isinstance(old, int) and old not in stk:
            res.taken.setdefault(old, f"overwritten at {a:#x}")

    # -- the instruction hook ----------------------------------------------------------------
    def slots_step(self, insn, m, ops, st, res, a) -> bool:
        """Apply the slot rules to one instruction: True when it is wholly done here."""
        self.forget_frame(insn, m, ops, st)
        if self.named_address(insn, m, ops, st):
            return True
        if m in WHOLE and len(ops) == 2:
            return self.whole_move(insn, ops, st, res, a)
        if self.tag_load(insn, m, ops, st):
            return True
        self.over_slot(insn, m, ops, st, res, a)
        self.dword_store(insn, m, ops, st)
        self.empty_string(insn, m, ops, st)
        self.via_step(insn, m, ops, st)
        return False

    def empty_string(self, insn, m, ops, st) -> None:
        """A zero byte stored into the frame: an empty C string there."""
        if m != "mov" or len(ops) != 2 or ops[0].type != X86_OP_MEM or ops[0].size != 1:
            return
        k = self.frame_key(insn, ops[0], st)
        src = ops[1]
        v = ("imm", src.imm) if src.type == X86_OP_IMM else \
            st.get(_norm(insn.reg_name(src.reg))) if src.type == X86_OP_REG else None
        if k is not None and v is not None and v[0] == "imm" and v[1] & 0xFF == 0:
            self.frame_fact(st, ("str", k[1]), ())

    def string_op(self, t: int) -> Optional[str]:
        """What a call of t does to the C string its rcx points at with the one in rdx: "append",
        "copy", or None. Read by running t (emulate.py), given a destination and a source, to its
        first call: one through an import the C runtime documents (STRING_OPS), passed the same
        destination in rcx and source in r8."""
        if t in self._string_ops:
            return self._string_ops[t]
        self._string_ops[t] = None
        emu = Emu(self.r.pe, self.r.md)
        emu.reg.update({"rcx": _DST, "rdx": _SRC, "rsp": _STACK})
        try:
            insn = emu.run(t, stop=lambda i: mnemonic(i) == "call", limit=200)
        except EmuError:
            return None
        if insn is None or not insn.operands or insn.operands[0].type != X86_OP_MEM \
                or insn.operands[0].mem.base != X86_REG_RIP or insn.operands[0].mem.index:
            return None
        slot = insn.address - self.base + insn.size + insn.operands[0].mem.disp
        v = self.r.pe.u64(slot)
        name = self.r.pe.cstr(v + 2, 64) if v and v < 0x80000000 else None
        if name in STRING_OPS and emu.reg["rcx"] == _DST and emu.reg["r8"] == _SRC:
            self._string_ops[t] = STRING_OPS[name]
        return self._string_ops[t]

    def string_call(self, t: int, st) -> List[tuple]:
        """A call that appends or copies an image string (rdx) into a frame buffer (rcx) changes the
        buffer's text. Any other call given such a buffer is given its text ("cstr"), and may write
        it: the facts about the buffers it is given are returned, to end with the call."""
        dst, src = st.get("rcx"), st.get("rdx")
        op = self.string_op(t) if dst is not None and dst[0] == "addr" and src is not None \
            and src[0] == "rip" else None
        if op == "copy":
            self.frame_fact(st, ("str", dst[1]), (src[1],))
            return []
        if op == "append":
            if ("str", dst[1]) in st:
                self.frame_fact(st, ("str", dst[1]), st[("str", dst[1])] + (src[1],))
            return []
        given = []
        for r in ("rcx", "rdx", "r8", "r9"):
            v = st.get(r)
            if v is not None and v[0] == "addr" and ("str", v[1]) in st:
                st[r] = ("cstr", st[("str", v[1])])
                given.append(("str", v[1]))
        return given

    @staticmethod
    def forget(st, keys) -> None:
        for key in keys:
            st.pop(key, None)
        if keys and st.get("_frk"):
            st["_frk"] = st["_frk"] - set(keys)

    def text_of(self, v) -> Optional[str]:
        """The text an image string ("rip") or a known frame buffer ("cstr") holds."""
        if v is None:
            return None
        if v[0] == "rip":
            return self.r.pe.cstr(v[1], 64)
        if v[0] == "cstr":
            parts = [self.r.pe.cstr(x, 256) for x in v[1]]
            return "".join(parts) if all(p is not None for p in parts) else None
        return None

    @staticmethod
    def frame_fact(st, key, value) -> None:
        """Keep a fact about frame bytes (("slotf", d) or ("dw", d)); `_frk` lists them."""
        st[key] = value
        st["_frk"] = st.get("_frk", frozenset()) | {key}

    def forget_frame(self, insn, m, ops, st) -> None:
        """A write to the frame ends what the slot rules knew of the bytes it covers."""
        known = st.get("_frk")
        if not known or not ops or ops[0].type != X86_OP_MEM or m in COMPARE \
                or not (ops[0].access & CS_AC_WRITE):
            return
        k = self.frame_key(insn, ops[0], st)
        if k is None:
            return
        lo, hi = k[1], k[1] + max(ops[0].size, 1)
        width = {"slotf": SLOT, "dw": 4, "str": STRING_SPAN}
        gone = {key for key in known if key[1] < hi and lo < key[1] + width[key[0]]}
        if gone:
            for key in gone:
                st.pop(key, None)
            st["_frk"] = known - gone

    def whole_move(self, insn, ops, st, res, a) -> bool:
        dst, src = ops
        if dst.type == X86_OP_REG:
            d = _norm(insn.reg_name(dst.reg))
            v = st.get(_norm(insn.reg_name(src.reg))) if src.type == X86_OP_REG else \
                self.mem_value(insn, src, st) if src.type == X86_OP_MEM else None
            if v is None or v[0] not in SLOTTY:
                return False                               # step keeps what it knows of others
            if src.type == X86_OP_MEM and src.mem.base and not src.mem.index:
                r = st.get(_norm(insn.reg_name(src.mem.base)))
                if is_ret(r):                              # read through a call's result: an address
                    res.ret_uses[(r[1], r[2])].add(("dereferenced", 8, r[3]))
            self.mark_written(insn, st)
            st[d] = v
            return True
        if dst.type != X86_OP_MEM or src.type != X86_OP_REG:
            return False
        v = st.get(_norm(insn.reg_name(src.reg)))
        slotty = v is not None and v[0] in SLOTTY
        k = self.frame_key(insn, dst, st)
        if k is not None:
            if slotty:
                self.frame_fact(st, ("slotf", k[1]), v)
            return False                                   # step marks the frame written
        bv = st.get(_norm(insn.reg_name(dst.mem.base))) if dst.mem.base and not dst.mem.index else None
        p = self.slot_place(bv, dst.mem.disp, st)
        if p is None or p[1] != 0:
            return False
        stk = st["_stk"]
        if p[0] == len(stk):                               # at the top: pushed when the top rises
            if slotty:
                st["_slot"] = {"copy": v}
                return True
            return False
        self.replace(st, p[0], self.entry_of(v if slotty else None, a, stk[p[0]]), res, a)
        return True

    def tag_load(self, insn, m, ops, st) -> bool:
        """A dword load of a slot's tag, where every record the slot's entry stands for has the same
        tag (an argument's slot is argflow's own: "tagof"): a dword whose low four bits are that tag
        ("lowtag"); masked to those bits it is the tag, so a type check of it is decided
        (ParticleSurface's reader takes GameBase's metatable when its lookup left nil)."""
        if m == "and" and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_IMM \
                and not ops[1].imm & ~0xF:
            d = _norm(insn.reg_name(ops[0].reg))
            v = st.get(d)
            if v is not None and v[0] == "lowtag":
                for f in ("_cond", "_key", "_found", "_phi", "_cret"):
                    st.pop(f, None)                    # the flags are this and's now
                got = v[1] & ops[1].imm
                st["_flags"] = self.exact(got, got, "and", ops[0].size)
                self.mark_written(insn, st)
                st[d] = ("imm", got)
                return True
            return False
        if m != "mov" or len(ops) != 2 or ops[0].type != X86_OP_REG or ops[0].size != 4 \
                or ops[1].type != X86_OP_MEM or not ops[1].mem.base or ops[1].mem.index:
            return False
        p = self.slot_place(st.get(_norm(insn.reg_name(ops[1].mem.base))), ops[1].mem.disp, st)
        if p is None or p[1] != 0 or p[0] >= len(st["_stk"]) or isinstance(st["_stk"][p[0]], int):
            return False
        tags = {r.get("tag") for r in self.records(st["_stk"][p[0]])}
        if len(tags) != 1 or not isinstance(next(iter(tags)), int):
            return False
        self.mark_written(insn, st)
        st[_norm(insn.reg_name(ops[0].reg))] = ("lowtag", tags.pop())
        return True

    def over_slot(self, insn, m, ops, st, res, a) -> None:
        """A tag or a value stored alone over a slot below the top."""
        if len(ops) != 2 or ops[0].type != X86_OP_MEM or m in COMPARE or not (ops[0].access & CS_AC_WRITE) \
                or not ops[0].mem.base or ops[0].mem.index:
            return
        p = self.slot_place(st.get(_norm(insn.reg_name(ops[0].mem.base))), ops[0].mem.disp, st)
        if p is None or p[0] >= len(st["_stk"]):
            return
        rec = {"by": "store", "at": f"{a:#x}"}
        if p[1] == 0 and ops[0].size == 4 and m == "mov" and ops[1].type == X86_OP_IMM:
            rec["tag"] = ops[1].imm & 0xF
        self.replace(st, p[0], self.pushed(rec), res, a)

    def dword_store(self, insn, m, ops, st) -> None:
        """A dword stored into the frame: a constant (a tag being built), or a count the walk knows
        (a guard's, inlined)."""
        if m != "mov" or len(ops) != 2 or ops[0].type != X86_OP_MEM or ops[0].size != 4:
            return
        k = self.frame_key(insn, ops[0], st)
        if k is None:
            return
        src = ops[1]
        v = ("imm", src.imm) if src.type == X86_OP_IMM else \
            st.get(_norm(insn.reg_name(src.reg))) if src.type == X86_OP_REG else None
        if v is not None and self.lin(v) is not None:
            self.frame_fact(st, ("dw", k[1]), v)

    def via_step(self, insn, m, ops, st) -> None:
        """What is read through a slot's object: the pointer half of a copy (psrldq by 8, then movq;
        or a load of a slot's +8), then whatever a load or an arithmetic step makes of it. Set here
        before step, which leaves a register it cannot name alone (`_via`)."""
        st.pop("_via", None)
        if not ops or ops[0].type != X86_OP_REG:
            return
        d = _norm(insn.reg_name(ops[0].reg))
        src = ops[1] if len(ops) > 1 else None
        if m == "psrldq" and src is not None and src.type == X86_OP_IMM and src.imm == 8:
            v = st.get(d)
            if v is not None and v[0] == "slot":
                st["_via"] = (d, ("vhalf", v[1]))
            return
        if m in ("movq", "mov") and src is not None and src.type == X86_OP_REG:
            v = st.get(_norm(insn.reg_name(src.reg)))
            if v is not None and v[0] in ("vhalf", "via"):
                st["_via"] = (d, ("via", v[1]))
            return
        if m == "mov" and src is not None and src.type == X86_OP_MEM and src.mem.base and not src.mem.index \
                and ops[0].size == 8:
            bv = st.get(_norm(insn.reg_name(src.mem.base)))
            p = self.slot_place(bv, src.mem.disp, st) if bv is not None else None
            if p is not None and p[1] == VALUE and p[0] < len(st["_stk"]) \
                    and not isinstance(st["_stk"][p[0]], int):
                st["_via"] = (d, ("via", st["_stk"][p[0]]))
                return
        if m in COMPARE or (m in ZEROING and src is not None and src.type == X86_OP_REG and src.reg == ops[0].reg):
            return
        try:
            rd, _wr = insn.regs_access()
        except Exception:  # noqa: BLE001
            return
        seen = {st[n][1] for n in (_norm(insn.reg_name(r)) for r in rd)
                if st.get(n) is not None and st[n][0] in ("via", "vhalf")}
        if len(seen) == 1:
            st["_via"] = (d, ("via", seen.pop()))

    def via_after(self, st) -> None:
        got = st.pop("_via", None)
        if got is not None:
            st[got[0]] = got[1]

    # -- calls ---------------------------------------------------------------------------
    def vm_read(self, a: int, table, key) -> tuple:
        """The VM's table access at `a` reading `table` (an entry, or None) at `key`: one record per
        site, table and key, however many paths reach it."""
        got = self._vm.get((a, table, key))
        if got is None:
            rec = {"by": "table read"}
            if table is not None:
                rec["table"] = self.records(table)
            rec["key"] = self.records(key)
            got = self._vm[(a, table, key)] = self.pushed(rec)
            self._reads[got] = (table, key)
        return got

    def table_entry(self, st) -> Optional[tuple]:
        """The table the VM's table access reads: the slot r8 points at a copy of."""
        r8 = st.get("r8")
        if r8 is None or r8[0] != "addr":
            return None
        v = st.get(("slotf", r8[1]))
        return v[1] if v is not None and v[0] == "slot" else None

    def store_premise(self, st, a: int, res) -> bool:
        """PREMISE: the VM's table store (lua_settable's call): the stack stays; the store is kept."""
        stk = st.get("_stk")
        if stk is None or len(stk) < 2 or st.get("rcx") != L_STATE or st.get("r8") != ("topv", -2 * SLOT) \
                or st.get("r9") != ("topv", -SLOT):
            return False
        rdx = st.get("rdx")
        table = None
        if rdx is not None and rdx[0] == "slotaddr":
            table = rdx[1]
        else:
            p = self.slot_place(rdx, 0, st)
            if p is not None and p[1] == 0 and p[0] < len(stk):
                table = stk[p[0]]
        res.premise.add(f"{a:#x}")
        self.stores.append({"site": f"{a:#x}", "table": table, "key": stk[-2], "value": stk[-1]})
        return True

    def guard_call(self, b, fn, t, st, res, a) -> None:
        """A guard's constructor records the count its destructor leaves; the destructor leaves it."""
        rcx = st.get("rcx")
        if rcx is None or rcx[0] != "addr":
            return
        stk = st.get("_stk")
        target = ("dw", rcx[1] + GUARD_TARGET)
        if self.se.is_guard_ctor(t):
            r8, r9 = st.get("r8"), st.get("r9")
            if stk is not None and r8 is not None and r9 is not None and r8[0] == r9[0] == "imm":
                self.frame_fact(st, target, ("imm", len(stk) - r8[1] + r9[1]))
            return
        if not self.se.is_guard_dtor(t) or (fn == b.handler and not getattr(b, "own_guards", False)):
            return
        n = self.const(self.lin(st.get(target)), st) if st.get(target) is not None else None
        if stk is None or n is None or n.denominator != 1 or n < 0:
            return
        n = int(n)
        if n < len(stk):
            for x in stk[n:]:
                if isinstance(x, int):
                    res.taken.setdefault(x, f"popped by a guard at {a:#x}")
            st["_stk"] = stk[:n]
        elif n > len(stk):
            st["_stk"] = stk + tuple(self.pushed({"by": "guard", "tag": 0}) for _ in range(n - len(stk)))
        self.rebase(st, (n - len(stk)) * SLOT)
