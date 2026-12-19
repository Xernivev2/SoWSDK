# SPDX-License-Identifier: MIT
"""Where a method stores its arguments, as paths of loads from the object it is called on (roadmap
3.6: a setter names the field its method stores its Lua argument in).

Each block of the method is walked as retpaths walks it (sdkgen/retpaths.py), from rcx = `this` and
each other parameter register an ARGUMENT (rdx, r8, r9; xmm1 to xmm3): a store (`mov`, `movss`,
`movsd`) of what an argument register held at entry, whole, widened (`movzx`, `movsx`) or its low
part, at a path from `this` is noted with its kind (i8 to i64 as wide as stored, f32 and f64 for
movss and movsd). A register copy of it, of any width, is it, and so is `lea r, [it]`; tested for
zero, it is still the argument on both branches. Read as a value by anything else (a conversion,
a vector move, arithmetic), or held by one path into a block and not another, it goes somewhere
not followed.

TRUTHS (roadmap 3.6, measured 2026-12-19): read with `truths`, for a bool argument, `setne` after a
test of it for zero (`test r, r`, `cmp r, 0`) is the argument itself (a bool is 0 or 1), in a
register or straight into memory, and is followed as the argument is: WorldCameraController::
SetEnabled stores `bEnabled != 0` at +0x2A of the object its +0x120 holds. Any other value made
from its flags (`sete`, `setg`, `cmovne` on its test), and the truth of any other argument, is not
the argument's value: neither a store of it nor somewhere it goes.

THE FRAME: rsp is followed from entry through push, pop and constants added or taken, and a
register made from it (rbp, r11) holds a frame address. An argument stored into the frame is kept
in its slot and is itself again where it is loaded back; one in the stack parameters of a call
(the 0x40 bytes above its home space) or in a frame area a call is handed the address of goes on
to that call; rsp set any other way gives up the slots.

A direct call, or a jump to another function, handed an argument in rdx, r8, r9 or xmm1 to xmm3
stores it where the callee stores that parameter, the callee's `this` being the object the call
gave it (a path from this, or an object inside it), at most DEPTH calls down. An argument stored
through a pointer no path from `this` explains, handed to a call or jump through a pointer or to
one that cannot be read, handed as a call's first parameter or on the stack, or spilled where the
frame is not followed, goes somewhere not known.

THE RESULT: for each argument register, the set of (path offsets, kind) its value is stored at,
or None when where it goes is not known.
"""

from __future__ import annotations

from typing import Dict, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .retpaths import DEPTH, ReturnPaths
from .vtables import _norm, mnemonic

ARGS = ("rdx", "r8", "r9", "xmm1", "xmm2", "xmm3")
FIRST = ("rcx", "xmm0")                  # a call's first parameter: its `this`, or a free function's
PARAMS = ("rcx", "rdx", "r8", "r9", "xmm0", "xmm1", "xmm2", "xmm3")   # the registers a call is handed
STORES = ("mov", "movss", "movsd")
COPIES = ("mov", "movzx", "movsx", "movsxd", "movss", "movsd", "movaps", "movups")   # register to register

Stores = Dict[str, Optional[Set[Tuple[Tuple[int, ...], str]]]]


def _chain(v) -> Optional[Tuple[int, ...]]:
    """The offsets of a pointer read from `this` through loads: this -> (), [this + a] -> (a,)."""
    if v == ("this",):
        return ()
    if v is not None and v[0] == "load":
        inner = _chain(v[1])
        return None if inner is None else inner + (v[2],)
    return None


def _join(at, path: Tuple[int, ...]) -> Optional[Tuple[int, ...]]:
    """A callee's path from its `this`, from the caller's, the callee's `this` being `at`: a
    pointer read from this, or an object inside one (`addr`)."""
    extra = 0
    if at is not None and at[0] == "addr":
        at, extra = at[1], at[2]
    prefix = _chain(at)
    return None if prefix is None else prefix + (path[0] + extra,) + tuple(path[1:])


class StorePaths(ReturnPaths):
    """The stores of each argument of the functions of one image (reader, fg: as ReturnPaths)."""

    ENTRY = dict({"rcx": ("this",), "_sp": 0}, **{r: ("arg", r) for r in ARGS})

    def __init__(self, reader, fg, truths: bool = False):
        super().__init__(reader, fg)
        self.truths = truths                             # a bool's truth is the bool (TRUTHS above)
        self._stores: Dict[Tuple[int, int], Optional[Stores]] = {}

    def _zero_edge(self, jcc, st: Dict):
        return None                                      # an argument tested for zero is the argument

    @staticmethod
    def _frame(insn, op, st: Dict) -> Optional[int]:
        """The frame offset (from rsp at entry) a memory operand names: through rsp, or a register
        holding a frame address (rbp or r11 made from rsp); None otherwise."""
        if op.type != X86_OP_MEM or op.mem.index or not op.mem.base:
            return None
        b = _norm(insn.reg_name(op.mem.base))
        if b == "rsp":
            return st["_sp"] + op.mem.disp if "_sp" in st else None
        v = st.get(b)
        return v[1] + op.mem.disp if v is not None and v[0] == "sp" else None

    @staticmethod
    def _spilled(st: Dict, lo: int = None, hi: int = None) -> Set[str]:
        """The arguments the frame slots in [lo, hi) hold (all slots when no bounds)."""
        return {v[1] for k, v in st.items() if isinstance(k, tuple) and k[0] == "frame" and v[0] == "arg"
                and (lo is None or lo <= k[1]) and (hi is None or k[1] < hi)}

    @staticmethod
    def _drop(st: Dict, lo: int = None, hi: int = None) -> None:
        for k in [k for k in st if isinstance(k, tuple) and k[0] == "frame"
                  and (lo is None or lo <= k[1]) and (hi is None or k[1] < hi)]:
            del st[k]

    def _step(self, insn, st: Dict) -> None:
        """retpaths' step, and the frame: rsp moved by push, pop and constants, frame addresses in
        registers, and arguments reloaded from the slots they were spilled to; `movzx` or `movsx`
        of an argument keeps it; with truths, `setne` on a test of an argument is the argument."""
        m, ops = mnemonic(insn), insn.operands
        if self.truths and m == "setne" and ops and ops[0].type == X86_OP_REG \
                and (f := st.get("_flags")) is not None and f[0] == "arg":
            d = _norm(insn.reg_name(ops[0].reg))
            st.pop("_flags", None)
            if st.get("_zero") == d:
                st.pop("_zero", None)                    # the register a jz would find zero changed
            st[d] = f                                    # a bool's truth is the bool
            return
        if m in ("push", "pop") and len(ops) == 1 and "_sp" in st:
            if m == "push":
                st["_sp"] -= 8
                v = st.get(_norm(insn.reg_name(ops[0].reg))) if ops[0].type == X86_OP_REG else None
                if v is not None and v[0] == "arg":
                    st[("frame", st["_sp"])] = v
                else:
                    st.pop(("frame", st["_sp"]), None)
            else:
                if ops[0].type == X86_OP_REG:
                    r = _norm(insn.reg_name(ops[0].reg))
                    v = st.get(("frame", st["_sp"]))
                    if v is not None:
                        st[r] = v
                    else:
                        st.pop(r, None)
                st["_sp"] += 8
            return
        if len(ops) == 2 and ops[0].type == X86_OP_REG and _norm(insn.reg_name(ops[0].reg)) == "rsp":
            if m in ("sub", "add") and ops[1].type == X86_OP_IMM and "_sp" in st:
                st["_sp"] += -ops[1].imm if m == "sub" else ops[1].imm
            else:
                st.pop("_sp", None)                      # _observe gave up the slots
            return
        if len(ops) == 2 and ops[0].type == X86_OP_REG:
            d = _norm(insn.reg_name(ops[0].reg))
            if m == "mov" and ops[1].type == X86_OP_REG and _norm(insn.reg_name(ops[1].reg)) == "rsp":
                if "_sp" in st:
                    st[d] = ("sp", st["_sp"])            # a frame pointer
                else:
                    st.pop(d, None)
                return
            if m == "lea":
                at = self._frame(insn, ops[1], st)
                if at is not None:
                    st[d] = ("sp", at)
                    return
            if m in ("mov", "movzx", "movsx", "movsxd", "movss", "movsd") and ops[1].type == X86_OP_MEM:
                at = self._frame(insn, ops[1], st)
                if at is not None:                       # a reload from the frame
                    v = st.get(("frame", at))
                    if v is not None:
                        st[d] = v
                    else:
                        st.pop(d, None)
                    return
            if m in COPIES and ops[1].type == X86_OP_REG:
                v = st.get(_norm(insn.reg_name(ops[1].reg)))
                if v is not None and v[0] == "arg":      # a copy, widened or a part of it, is itself
                    st[d] = v
                    return
            if m == "lea" and ops[1].type == X86_OP_MEM and not ops[1].mem.index and not ops[1].mem.disp \
                    and ops[1].mem.base:
                v = st.get(_norm(insn.reg_name(ops[1].mem.base)))
                if v is not None and v[0] == "arg":      # lea r, [the argument]: a copy
                    st[d] = v
                    return
        super()._step(insn, st)

    def _meet_states(self, old: Dict, out: Dict) -> Dict:
        """retpaths' meet, and an argument one path holds where another does not (a register, a
        slot) goes somewhere not followed from there: kept in `_lost`, which paths add up."""
        new = super()._meet_states(old, out)
        lost = set(old.get("_lost", ())) | set(out.get("_lost", ()))
        for k in set(old) | set(out):
            if k == "_lost" or old.get(k) == out.get(k):
                continue
            lost |= {v[1] for v in (old.get(k), out.get(k)) if isinstance(v, tuple) and v and v[0] == "arg"}
        if lost:
            new["_lost"] = frozenset(lost)
        return new

    @staticmethod
    def _read_as_data(insn, ops) -> Set[str]:
        """The registers an instruction reads as values: all it reads, but those it reads only to
        form a memory address."""
        try:
            rd, _wr = insn.regs_access()
        except Exception:  # noqa: BLE001 - capstone raises on some encodings
            return {"?"}
        reads = {_norm(insn.reg_name(r)) for r in rd}
        address = {_norm(insn.reg_name(r)) for op in ops if op.type == X86_OP_MEM
                   for r in (op.mem.base, op.mem.index) if r}
        explicit = {_norm(insn.reg_name(op.reg)) for op in ops if op.type == X86_OP_REG}
        return (reads - address) | (reads & explicit)

    def _observe(self, insn, st: Dict, primary) -> list:
        m, ops = mnemonic(insn), insn.operands
        notes: list = []
        if st.get("_lost"):
            notes.append(("lost", None, None, set(st["_lost"])))     # a path that met lost these
        if len(ops) == 2 and ops[0].type == X86_OP_REG and _norm(insn.reg_name(ops[0].reg)) == "rsp" \
                and not (m in ("sub", "add") and ops[1].type == X86_OP_IMM and "_sp" in st):
            lost = self._spilled(st)                     # rsp set otherwise: its slots are not followed
            self._drop(st)
            return notes + ([("lost", None, None, lost)] if lost else [])
        # an argument read as a value by anything but a store, a copy, a compare, a push or a call
        # (a conversion, a vector move, arithmetic) goes somewhere not followed
        held = {v[1] for r in self._read_as_data(insn, ops) if (v := st.get(r)) is not None and v[0] == "arg"}
        copy = len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG and m in COPIES
        zeroing = m in ("xor", "sub") and len(ops) == 2 and ops[1].type == X86_OP_REG and ops[1].reg == ops[0].reg
        if held and not (copy or zeroing or m == "lea" or m in ("cmp", "test", "push", "call", "jmp")
                         or (m in STORES and ops[0].type == X86_OP_MEM)):
            notes.append(("lost", None, None, held))
        if self.truths and m == "setne" and ops and ops[0].type == X86_OP_MEM \
                and (f := st.get("_flags")) is not None and f[0] == "arg":
            return notes + self._store(insn, ops[0], st, f, "i8")     # a bool's truth, straight into memory
        if ops and ops[0].type == X86_OP_MEM and m not in ("cmp", "test", "push") and m not in STORES:
            at = self._frame(insn, ops[0], st)           # anything else written into a slot
            if at is not None:
                self._drop(st, at, at + ops[0].size)
        if m in STORES and len(ops) == 2 and ops[0].type == X86_OP_MEM:
            src = st.get(_norm(insn.reg_name(ops[1].reg))) if ops[1].type == X86_OP_REG else None
            return notes + self._store(insn, ops[0], st, src, {"movss": "f32", "movsd": "f64"}.get(
                m, f"i{ops[0].size * 8}"))
        tail = m == "jmp" and ops and (ops[0].type != X86_OP_IMM
                                        or not self.fg.local(ops[0].imm - self.base, primary))
        if m == "call" or tail:
            handed = {r: v[1] for r in ARGS + FIRST if (v := st.get(r)) is not None and v[0] == "arg"}
            lost: Set[str] = set()
            if "_sp" in st:
                sp = st["_sp"]
                given = [v[1] for r in PARAMS if (v := st.get(r)) is not None and v[0] == "sp"]
                lost |= self._spilled(st, sp + 0x20, sp + 0x60)      # its stack parameters
                if given:
                    lost |= self._spilled(st, min(given))           # slots it is handed the address of
                    self._drop(st, min(given))
                self._drop(st, sp, sp + 0x20)            # its home space
            else:
                lost |= self._spilled(st)
                self._drop(st)
            if handed or lost:
                t = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
                notes.append(("call", t, st.get("rcx"), handed, lost))
        return notes

    def _store(self, insn, op, st: Dict, src, kind: str) -> list:
        """The notes for a store of value `src` (as wide as `kind`) at memory operand `op`: an
        argument's at its path from `this` (none: through a pointer no path explains); a spill into
        the frame keeps it in its slot until reloaded, the stack's frame not followed loses it."""
        at = self._frame(insn, op, st)
        if at is not None:                               # a spill: the slot keeps it until reloaded
            self._drop(st, at, at + op.size)
            if src is not None and src[0] == "arg":
                st[("frame", at)] = src
            return []
        if src is None or src[0] != "arg":
            return []
        base = _norm(insn.reg_name(op.mem.base)) if op.mem.base else None
        if base == "rsp":
            return [("lost", None, None, {src[1]})]      # the stack, its frame not followed
        a = self._address(st, insn, op)
        path = None if a is None else _chain(a[0])
        return [("store", src[1], None if path is None else path + (a[1],), kind)]

    def stores(self, f: int, depth: int = DEPTH) -> Optional[Stores]:
        """{argument register: {(path offsets, kind)} or None (not known)}, or None when the
        function cannot be walked."""
        key = (f, depth)
        if key in self._stores:
            return self._stores[key]
        self._stores[key] = None                         # recursion guard: calling itself is not known
        w = self.walk(f)
        if w is None:
            return None
        out: Stores = {r: set() for r in ARGS}

        def lost(r: str) -> None:
            if r in out:
                out[r] = None
        for item in w["noted"]:
            if item[0] == "store":
                _k, r, path, kind = item
                if out.get(r) is None:
                    continue
                if path is None:
                    lost(r)                              # through a pointer no path from this explains
                else:
                    out[r].add((path, kind))
                continue
            if item[0] == "lost":
                for r in item[3]:
                    lost(r)                              # spilled where it is not followed
                continue
            _k, t, at, handed, gone = item
            for r in gone:
                lost(r)                                  # a stack parameter, or in a frame area handed on
            sub = self.stores(t, depth - 1) if t is not None and depth > 0 else None
            for cr, r in handed.items():
                if out.get(r) is None:
                    continue
                if sub is None or sub.get(cr) is None:
                    lost(r)                              # a call that cannot be followed, or its first
                    continue                             # parameter (no argument of the callee's)
                for path, kind in sub[cr]:
                    joined = _join(at, path)
                    if joined is None:
                        lost(r)
                        break
                    out[r].add((joined, kind))
        self._stores[key] = out
        return out
