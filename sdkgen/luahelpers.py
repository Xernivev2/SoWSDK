# SPDX-License-Identifier: MIT
"""What each Lua helper does, read from its own code (roadmap item 1.2).

A handler calls helpers on the Lua state (rcx = L) to fetch its arguments,
cast `self`, push its results and move values on the stack; bindings.json
lists them per handler (`lua_fetches`). This module reads each helper and
says which of these it is, from what its code does to the Lua stack.

MEASURED on Steam and GOG 1.21 (2026-12-14):

- [L + 0x48] is the stack top. A slot is 16 bytes: a tag dword at +0, whose
  low four bits are the type, and the value at +8. A pop is `top -= 0x10`.
- The type check (luaL_checktype) compares the slot's type with its third
  argument t and, when they differ, passes names[t + 1] to the type-error
  function. `names` is the engine's own table of type names, so the tag
  numbers are read, not assumed (type_names below).
- Numbers are float32: the number conversion reads [slot + 8] with movss.

KINDS, for each helper at least MIN_USERS handlers call:

- fetch: pops one slot after one type check and one conversion, both of
  slot -1. The tag is the check's constant argument, or the type name it
  reports, looked up in the names table. The C type and register are what
  the conversion returns: an int32 in eax (cvttss2si), a float in xmm0, a
  pointer in rax; or a bool in al when the helper tests the result and sets
  al from it.
- cast: the binding decoder's ClassDef type test (BindingReader.cast_class),
  ending in `neg al; sbb rax, rax; and rax, <object>`: the object in rax
  when the test passes, null when it fails. A tag is given only when a type
  check is seen on the way.
- push: stores a tag at [top], a value at [top + 8], and top += 0x10.
- stack: changes the top and calls nothing (lua_remove).
- shared: does not change the top itself, but calls fetch helpers on the
  Lua state: a method body several handlers share, fetching its own
  arguments.
- raises: no path returns; every one ends in a Lua error or a trap
  (luastack.StackEffects.raises), as in luaL_argerror.
- fetch through calls: none of the above, but its effect across calls
  (luastack.StackEffects) is exactly one slot popped and it returns a
  pointer in rax. Its Lua type is not read yet (tag and lua_type are null).
- push through calls: none of the above, but its effect across calls is
  exactly one slot pushed (the object pushes make it inside a stack guard).
  What it pushes is not read yet: tag, lua_type, c_type and register are
  null (roadmap item 1.4).
- unclassified: anything else, with the reason.

Every helper also gets `slots`, its effect across calls in slots (null when
not determined), and lua_helpers.json carries the handler control.

Helpers that fewer handlers call are listed with their use counts only.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from . import luaforms
from .luastack import StackEffects, handler_control
from .vtables import BLOCK_CAP, _norm
from .vtables import mnemonic as _mn

TOP = 0x48          # [L + TOP] is the stack top
SLOT = 0x10         # one stack slot
MIN_USERS = 5
MAX_INSNS = 800
DEPTH = 3           # how deep a return value or a preserved register is followed

L_STATE = ("L",)        # the Lua state, in whichever register a walk starts it
_PARAMS = ("rcx", "rdx", "r8", "r9", "xmm0", "xmm1", "xmm2", "xmm3")
_BYTE = {"rdx": "dl", "r8": "r8b", "r9": "r9b", "rcx": "cl"}
_DWORD = {"rdx": "edx", "r8": "r8d", "r9": "r9d", "rcx": "ecx"}
_ZERO_KINDS = ("zero",)
_WHOLE = ("movups", "movaps", "movdqu", "movdqa")    # 16-byte moves: a whole slot


def _fastfail(insn) -> bool:
    """`int 0x29` is __fastfail: it ends the process, so the path stops there."""
    return insn.mnemonic == "int" and insn.op_str == "0x29"


@dataclass
class Walk:
    """What one function does, from its own code; callees are not entered."""
    calls: List[Tuple[int, Optional[int], bool, Dict[str, Optional[tuple]]]] = field(default_factory=list)
    tops: List[Tuple[int, Optional[int]]] = field(default_factory=list)      # (site, delta) of [L+TOP]
    tags: List[Tuple[int, int, int]] = field(default_factory=list)           # (site, slot k, tag)
    values: List[Tuple[int, int, Optional[tuple]]] = field(default_factory=list)  # (site, slot k, value)
    rets: List[Tuple[Optional[tuple], int, Optional[tuple], int]] = field(default_factory=list)
    cmps: List[Tuple[Optional[tuple], Optional[tuple]]] = field(default_factory=list)
    reps: int = 0                    # rep-prefixed moves (slots shifted in memory)
    truncated: bool = False


def _once(w: Walk) -> Walk:
    """Keep one record per instruction: a block reached by two paths is walked twice."""
    def first(rows):
        seen, out = set(), []
        for row in rows:
            if row[0] not in seen:
                seen.add(row[0])
                out.append(row)
        return out
    w.calls, w.tops, w.tags, w.values = first(w.calls), first(w.tops), first(w.tags), first(w.values)
    return w


def c_type(kind: str, lua_type: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """(C type, register) for what a conversion returns."""
    if kind == "bool":
        return "bool", "al"
    if kind == "float":
        return "float", "xmm0"
    if kind == "int32":
        return "int32", "eax"
    if kind == "pointer":
        return ("const char*" if lua_type == "string" else "void*"), "rax"
    return None, None


def combine(found: Set[Tuple[str, Optional[str]]]) -> Tuple[str, Optional[str]]:
    """One (kind, register) from every return path; zero fits int, bool and pointer paths."""
    found = {f for f in found if f[0] != "none"}
    real = {f for f in found if f[0] not in _ZERO_KINDS}
    if not real:
        return ("zero", "rax") if found else ("none", None)
    if len(real) == 1:
        return next(iter(real))
    return "mixed", None


class HelperReader:
    """Classifies helpers with a BindingReader that has already read its bindings."""

    def __init__(self, reader):
        self.r = reader
        self.pe = reader.pe
        self.base = reader.pe.image_base
        self._walks: Dict[Tuple[int, int, str], Walk] = {}
        self._blocks: Dict[int, list] = {}
        self._returns: Dict[Tuple[int, int], Tuple[str, Optional[str]]] = {}
        self.type_errors: Set[int] = set()
        self._kinds: Dict[int, Optional[str]] = {}
        self.stack = StackEffects(self)
        self.name_tables: Set[Tuple[int, int]] = set()

    # -- one function ----------------------------------------------------------
    def _block(self, rva: int) -> list:
        """Instructions from `rva` to the first control transfer (inclusive).

        Unlike BindingReader._block it also stops at __fastfail (`int 0x29`).
        """
        got = self._blocks.get(rva)
        if got is not None:
            return got
        out, pos = [], rva
        while len(out) < BLOCK_CAP:
            code = self.pe.read(pos, 160)
            if not code:
                break
            stop = progressed = False
            for insn in self.r.md.disasm(code, self.base + pos):
                progressed = True
                out.append(insn)
                pos = insn.address - self.base + insn.size
                m = _mn(insn)
                if m in ("ret", "int3", "ud2", "hlt") or m.startswith("j") or _fastfail(insn):
                    stop = True
                    break
            if stop or not progressed:
                break
        self._blocks[rva] = out
        return out

    def walk(self, fn: int, depth: int = DEPTH, lreg: str = "rcx") -> Walk:
        """Walk fn with the Lua state arriving in `lreg` (rcx for every handler helper)."""
        key = (fn, depth, lreg)
        if key in self._walks:
            return self._walks[key]
        w = Walk()
        self._walks[key] = w                     # recursion guard
        entry: Dict[str, object] = {r: ("in", r) for r in _PARAMS}
        entry[lreg] = L_STATE
        entry["_rax"] = entry["_xmm0"] = 0
        work = [(fn, entry)]
        seen: Set[int] = set()
        n = 0
        while work:
            start, st = work.pop()
            if start in seen:
                continue
            seen.add(start)
            for insn in self._block(start):
                n += 1
                if n > MAX_INSNS:
                    w.truncated = True
                    return _once(w)
                if self._step(fn, insn, st, w, work, depth, n):
                    break
        return _once(w)

    def _val(self, insn, op, st) -> Optional[tuple]:
        if op.type == X86_OP_REG:
            return st.get(_norm(insn.reg_name(op.reg)))
        if op.type == X86_OP_IMM:
            return ("imm", op.imm)
        return None

    @staticmethod
    def _set(st, name: str, value: Optional[tuple], seq: int) -> None:
        if value is None:
            st.pop(name, None)
        else:
            st[name] = value
        if name in ("rax", "xmm0"):
            st["_" + name] = seq

    def _step(self, fn, insn, st, w: Walk, work, depth: int, seq: int) -> bool:
        """Apply one instruction; True when the block ends here."""
        a = insn.address - self.base
        m, ops = _mn(insn), insn.operands
        if m == "ret":
            w.rets.append((st.get("rax"), st["_rax"], st.get("xmm0"), st["_xmm0"]))
            return True
        if m in ("int3", "ud2", "hlt") or _fastfail(insn):
            return True
        if m == "call" or m == "jmp":
            target = ops[0].imm - self.base if ops and ops[0].type == X86_OP_IMM else None
            if m == "jmp" and target is not None and (target not in self.r.entries or target == fn):
                work.append((target, dict(st)))       # a jump inside the function
                return True
            if m == "jmp" and target is None:
                return True                           # an indirect jump: path not followed
            args = {r: st.get(r) for r in ("rcx", "rdx", "r8", "r9")}
            w.calls.append((a, target, m == "jmp", args))
            if m == "jmp":                            # a tail call returns the callee's result
                if target is not None and not self.noreturn(target, depth - 1):
                    w.rets.append((("ret", target), seq, ("ret", target), seq))
                return True
            if target is None or not self.preserves(target, depth - 1):
                st["rax"] = st["xmm0"] = ("ret", target)
                st["_rax"] = st["_xmm0"] = seq
            return False
        if m.startswith("j"):
            if ops and ops[0].type == X86_OP_IMM:
                work.append((ops[0].imm - self.base, dict(st)))
            work.append((a + insn.size, dict(st)))
            return True
        self._data(insn, st, w, seq)
        return False

    def _data(self, insn, st, w: Walk, seq: int) -> None:
        m, ops = insn.mnemonic, insn.operands
        mem = [i for i, o in enumerate(ops) if o.type == X86_OP_MEM]
        mop = ops[mem[0]] if mem else None
        base = None
        if mop is not None and mop.mem.base:
            base = (("rip",) if mop.mem.base == X86_REG_RIP
                    else st.get(_norm(insn.reg_name(mop.mem.base))))
        on_top = mop is not None and base == L_STATE and mop.mem.disp == TOP and mop.mem.index == 0
        # stores to the stack top
        if on_top and mem[0] == 0 and len(ops) == 2:
            if m in ("add", "sub") and ops[1].type == X86_OP_IMM:
                w.tops.append((insn.address - self.base, ops[1].imm if m == "add" else -ops[1].imm))
                return
            if m == "mov":
                v = self._val(insn, ops[1], st)
                w.tops.append((insn.address - self.base, v[1] if v and v[0] == "top" else None))
                return
        # stores into a slot near the top: the tag at +0, the value at +8
        if (mop is not None and mem[0] == 0 and m == "mov" and len(ops) == 2
                and isinstance(base, tuple) and base[0] == "top" and mop.mem.index == 0):
            k, d = base[1], mop.mem.disp
            v = self._val(insn, ops[1], st)
            if d == 0 and mop.size == 4 and v and v[0] == "imm":
                w.tags.append((insn.address - self.base, k, v[1]))
            elif d == 8:
                w.values.append((insn.address - self.base, k, v))
            return
        # a slot built on the stack, then copied whole to the top (lua_createtable,
        # lua_pushfstring, lua_pushlstring): the tag stored into the temporary is the slot's tag,
        # and the eight bytes stored 8 above it its value
        frame = (_norm(insn.reg_name(mop.mem.base)) if mop is not None and mop.mem.base
                 and mop.mem.base != X86_REG_RIP and mop.mem.index == 0 else None)
        if mop is not None and mem[0] == 0 and len(ops) == 2 and frame in ("rsp", "rbp"):
            v = self._val(insn, ops[1], st)
            key, vkey = f"_tmp:{frame}:{mop.mem.disp}", f"_tmpv:{frame}:{mop.mem.disp}"
            if m == "mov" and mop.size == 4 and v and v[0] == "imm":
                st[key] = v[1]
            else:
                st.pop(key, None)
            if m == "mov" and mop.size == 8 and v is not None:
                st[vkey] = v
            else:
                st.pop(vkey, None)
            self._clobber(insn, st, seq)
            return
        if m in _WHOLE and len(ops) == 2 and ops[0].type == X86_OP_REG and frame in ("rsp", "rbp") \
                and mem == [1]:
            tag = st.get(f"_tmp:{frame}:{mop.mem.disp}")
            val = st.get(f"_tmpv:{frame}:{mop.mem.disp + 8}")
            self._set(st, _norm(insn.reg_name(ops[0].reg)), None if tag is None else ("slot", tag, val), seq)
            return
        if (m in _WHOLE and len(ops) == 2 and mem == [0] and ops[1].type == X86_OP_REG
                and isinstance(base, tuple) and base[0] == "top" and mop.mem.index == 0 and mop.mem.disp == 0):
            v = st.get(_norm(insn.reg_name(ops[1].reg)))
            if v and v[0] == "slot":
                w.tags.append((insn.address - self.base, base[1], v[1]))
                if v[2] is not None:
                    w.values.append((insn.address - self.base, base[1], v[2]))
            return
        if m.startswith("rep") or (insn.prefix and insn.prefix[0] in (0xF2, 0xF3) and "movs" in m):
            w.reps += 1
        if m == "cmp" and len(ops) == 2:
            w.cmps.append((self._val(insn, ops[0], st), self._val(insn, ops[1], st)))
            return
        if m == "test" and len(ops) == 2 and ops[0].type == X86_OP_REG:
            st["_test"] = self._val(insn, ops[0], st)
            return
        if not ops or ops[0].type != X86_OP_REG:
            self._clobber(insn, st, seq)
            return
        dst = _norm(insn.reg_name(ops[0].reg))
        src = ops[1] if len(ops) > 1 else None
        val: Optional[tuple] = None
        if m.startswith("set"):
            val = ("bool", st.get("_test"))
        elif m in ("mov", "movzx", "movsx", "movsxd", "movaps", "movups", "movss") and src is not None:
            if src.type == X86_OP_REG:
                val = st.get(_norm(insn.reg_name(src.reg)))
            elif src.type == X86_OP_IMM:
                val = ("imm", src.imm)
            elif src.type == X86_OP_MEM:
                val = self._load(insn, src, base, st)
                if m == "movss":
                    val = ("flt", val)
        elif m == "or" and src is not None and src.type == X86_OP_IMM and src.imm in (-1, 0xFFFFFFFF):
            val = ("imm", -1)
        elif m in ("xor", "sub") and src is not None and src.type == X86_OP_REG and src.reg == ops[0].reg:
            val = ("imm", 0)
        elif m in ("xorps", "xorpd", "pxor") and src is not None and src.type == X86_OP_REG \
                and src.reg == ops[0].reg:
            val = ("flt", "zero")
        elif m == "lea" and src is not None:
            val = self._lea(insn, src, base, st, ops[0].size)
        elif m == "add" and src is not None and src.type == X86_OP_IMM:
            cur = st.get(dst)
            if cur and cur[0] == "top":
                val = ("top", cur[1] + src.imm)
            elif cur is not None and cur[0] != "imm":
                val = ("off", cur, src.imm)
        elif m in ("cvttss2si", "cvtss2si"):
            val = ("f2i", self._val(insn, src, st) if src is not None else None)
        elif m in ("cvtsi2ss", "cvtdq2ps"):
            val = ("flt", "i2f")
        else:
            self._clobber(insn, st, seq)
            return
        self._set(st, dst, val, seq)

    def _load(self, insn, src, base, st) -> Optional[tuple]:
        if base == L_STATE and src.mem.disp == TOP and src.mem.index == 0 and src.size == 8:
            return ("top", 0)
        if src.mem.index:
            iv = st.get(_norm(insn.reg_name(src.mem.index)))
            if isinstance(base, tuple) and base[0] == "addr" and src.mem.scale == 8 and src.mem.disp == 0:
                return ("table", base[1], iv)
            return None
        if base == ("rip",):
            return ("global", insn.address - self.base + insn.size + src.mem.disp)
        return ("load", base, src.mem.disp)

    def _lea(self, insn, src, base, st, size: int) -> Optional[tuple]:
        if src.mem.base == X86_REG_RIP:
            return ("addr", insn.address - self.base + insn.size + src.mem.disp)
        if src.mem.index:
            # a 64-bit address from an incoming or loaded pointer plus an index is a pointer
            iv = st.get(_norm(insn.reg_name(src.mem.index)))
            ptrs = [v for v in (base, iv) if isinstance(v, tuple) and v[0] in ("in", "load", "off", "L")]
            return ("off", ptrs[0], src.mem.disp) if size == 8 and len(ptrs) == 1 else None
        name = _norm(insn.reg_name(src.mem.base)) if src.mem.base else None
        if name in ("rsp", "rbp"):
            return ("frame", src.mem.disp)
        if isinstance(base, tuple) and base[0] == "top":
            return ("top", base[1] + src.mem.disp)
        if isinstance(base, tuple) and base[0] == "imm":
            return ("imm", base[1] + src.mem.disp)
        return ("off", base, src.mem.disp)

    def _clobber(self, insn, st, seq: int) -> None:
        try:
            _r, written = insn.regs_access()
        except Exception:  # noqa: BLE001
            written = ()
        for r in written:
            n = _norm(insn.reg_name(r))
            if n:
                self._set(st, n, None, seq)

    # -- across calls --------------------------------------------------------
    def cookie_check(self, fn: int) -> bool:
        """MSVC's __security_check_cookie: `cmp rcx, [rip + cookie]` first, and its
        returns leave rax and xmm0 alone. Its other path reports a stack overrun
        and ends the process, so a call to it keeps the caller's return value."""
        ins = self._block(fn)
        if not ins or ins[0].mnemonic != "cmp" or not ins[0].op_str.startswith("rcx, qword ptr [rip"):
            return False
        w = self.walk(fn, 0)
        own = [r for r in w.rets if not (r[0] and r[0][0] == "ret" and r[1] > 0)]
        return bool(own) and all(sr == 0 and sx == 0 for _r, sr, _x, sx in own)

    def preserves(self, fn: int, depth: int) -> bool:
        """True when every return of fn leaves rax and xmm0 as they came in."""
        if depth < 0:
            return False
        if self.cookie_check(fn):
            return True
        w = self.walk(fn, depth)
        if w.truncated or not w.rets:
            return False
        return all(sr == 0 and sx == 0 for _r, sr, _x, sx in w.rets)

    def noreturn(self, fn: int, depth: int) -> bool:
        """True when fn has no path to a return (it ends in a fail-fast or a trap)."""
        if depth < 0:
            return False
        w = self.walk(fn, depth)
        return not w.truncated and not w.rets

    def returns(self, fn: int, depth: int = DEPTH) -> Tuple[str, Optional[str]]:
        """(kind, register) of what fn returns, over every path that returns."""
        key = (fn, depth)
        if key in self._returns:
            return self._returns[key]
        self._returns[key] = ("unknown", None)       # recursion guard
        w = self.walk(fn, depth)
        found: Set[Tuple[str, Optional[str]]] = set()
        if w.truncated:
            found.add(("unknown", None))
        for rax, sr, x0, sx in w.rets:
            if sr == 0 and sx == 0:
                found.add(("none", None))
            elif sr > sx:
                found.add((self._kind(rax, depth), "rax"))
            elif sx > sr:
                found.add((self._kind(x0, depth), "xmm0"))
            elif rax and rax[0] == "ret" and rax[1] is not None and depth > 0:
                found.add(self.returns(rax[1], depth - 1))
            else:
                found.add(("unknown", None))
        out = combine(found)
        self._returns[key] = out
        return out

    def _kind(self, v: Optional[tuple], depth: int) -> str:
        if not v:
            return "unknown"
        if v[0] == "f2i":
            return "int32"
        if v[0] == "flt":
            return "float"
        if v[0] == "bool":
            return "bool"
        if v[0] == "imm":
            return "zero" if v[1] == 0 else "int"
        if v[0] == "off" and v[1] is not None and v[1][0] not in ("imm", "frame"):
            return "pointer"
        if v[0] == "ret" and v[1] is not None and depth > 0:
            return self.returns(v[1], depth - 1)[0]
        return "unknown"

    # -- type checks ---------------------------------------------------------
    def type_names(self, table: int) -> List[Optional[str]]:
        """The engine's names, read until the first null entry."""
        out: List[Optional[str]] = []
        for i in range(64):
            ptr = self.pe.u64(table + 8 * i)
            if not ptr:
                break
            rva = self.pe.va_to_rva(ptr)
            out.append(self.pe.cstr(rva, 40) if rva is not None else None)
        return out

    def find_checktype(self, fn: int) -> Optional[Tuple[int, int, int]]:
        """(names table, index offset, error function) if fn is luaL_checktype.

        Its error path loads names[t + c] from a table of pointers, where t is
        its third argument (r8), and passes it to the type-error function; on
        the way it compares a type with that same argument.
        """
        w = self.walk(fn, 1)
        if not any(("in", "r8") in pair for pair in w.cmps):
            return None
        for _site, callee, _tail, args in w.calls:
            r8 = args.get("r8")
            if (r8 and r8[0] == "table" and r8[2] and r8[2][0] == "off"
                    and r8[2][1] == ("in", "r8") and callee is not None):
                return r8[1], r8[2][2], callee
        return None

    def type_check(self, fn: int, r8: Optional[tuple]) -> Optional[Dict]:
        """The type a call of fn checks: {tag, lua_type, form}, or None."""
        found = self.find_checktype(fn)
        if found is not None:
            table, off, err = found
            self.type_errors.add(err)
            self.name_tables.add((table, off))
            if not r8 or r8[0] != "imm":
                return None
            names = self.type_names(table)
            i = r8[1] + off
            return {"tag": r8[1], "lua_type": names[i] if 0 <= i < len(names) else None,
                    "form": "checktype", "error": err}
        # a check that reports one fixed type name to a known type-error function
        for _site, callee, _tail, args in self.walk(fn, 1).calls:
            v = args.get("r8")
            if callee in self.type_errors and v and v[0] == "addr":
                name = self.pe.cstr(v[1], 40)
                tag = None
                for table, off in self.name_tables:
                    count = len(self.type_names(table))      # up to the null entry only
                    hits = [i - off for i in range(count)
                            if self.pe.u64(table + 8 * i) == self.base + v[1]]
                    if len(hits) == 1:
                        tag = hits[0]
                return {"tag": tag, "lua_type": name, "form": "reports", "error": callee}
        return None

    def checks_within(self, fn: int, depth: int) -> List[Dict]:
        """Type checks of the Lua state that fn makes, directly or through its callees."""
        out: List[Dict]= []
        for _site, callee, _tail, args in self.walk(fn, 1).calls:
            if callee is None or args.get("rcx") != L_STATE:
                continue
            got = self.type_check(callee, args.get("r8"))
            if got:
                out.append(got)
            elif depth > 0:
                out.extend(self.checks_within(callee, depth - 1))
        return out

    # -- one helper ------------------------------------------------------------
    def ends_in_cast_idiom(self, fn: int) -> bool:
        """`neg al; sbb rax, rax; and rax, <reg>`, then only the epilogue, then ret."""
        ins = list(self._block(fn))
        k = next((j for j, i in enumerate(ins) if _mn(i) == "ret"), None)
        if k is None:
            return False
        j = k - 1
        while j >= 0 and (ins[j].mnemonic == "pop" or
                          (ins[j].mnemonic == "add" and ins[j].op_str.startswith("rsp"))):
            j -= 1
        if j < 2:
            return False
        a, b, c = ins[j - 2], ins[j - 1], ins[j]
        return (a.mnemonic == "neg" and a.op_str == "al" and b.mnemonic == "sbb"
                and b.op_str == "rax, rax" and c.mnemonic == "and" and c.op_str.startswith("rax, "))

    def classify(self, fn: int) -> Dict:
        cls = self.r.cast_class(fn)
        if cls:
            if not self.ends_in_cast_idiom(fn):
                return {"kind": "unclassified", "class": cls,
                        "reason": f"tests for {cls} but does not end in the conditional-pointer return"}
            checks = self.checks_within(fn, 1)
            tags = {(c["tag"], c["lua_type"]) for c in checks if c["tag"] is not None}
            tag, name = tags.pop() if len(tags) == 1 else (None, None)
            return {"kind": "cast", "class": cls, "tag": tag, "lua_type": name,
                    "c_type": f"{cls}*", "register": "rax"}
        if self.stack.raises(fn):
            return {"kind": "raises"}
        w = self.walk(fn)
        if w.truncated:
            return {"kind": "unclassified", "reason": f"longer than {MAX_INSNS} instructions"}
        deltas = [d for _a, d in w.tops]
        on_l = [(t, args) for _a, t, _tail, args in w.calls if args.get("rcx") == L_STATE]
        if deltas == [-SLOT] and on_l:
            return self._fetch(w, on_l)
        if deltas == [SLOT] and len(w.tags) == 1 and w.tags[0][1] == 0:
            return self._push(w)
        if deltas and None not in deltas and not w.calls and not w.tags:
            return {"kind": "stack", "own_slots": sum(deltas) // SLOT, "moves_slots": w.reps > 0}
        fetches = sorted({f"{t:#x}" for t, _args in on_l if t is not None and self.is_fetch(t)})
        if fetches and not deltas and not w.tags:
            return {"kind": "shared", "fetches": fetches}
        if self.stack.effect(fn) == frozenset({-1}):
            kind, _reg = self.returns(fn)
            ctype, reg = c_type(kind, None)
            if ctype is not None:
                out = {"kind": "fetch", "tag": None, "lua_type": None, "c_type": ctype,
                       "register": reg, "through_calls": True}
                tags = luaforms.accepts(self, fn)
                if tags is not None:
                    out["tags"] = sorted(tags)
                    out["lua_type"] = luaforms.lua_type(self, tags)
                    if len(tags) == 1:
                        out["tag"] = min(tags)
                return {**out, **(luaforms.record_fetch(self, fn) or {})}
        if self.stack.effect(fn) == frozenset({1}):
            out = {"kind": "push", "tag": None, "lua_type": None, "c_type": None,
                   "register": None, "through_calls": True}
            out.update(luaforms.push_form(self, fn) or {})
            return out
        in_rcx = sorted({f"{t:#x}" for t, _args in on_l if t is not None})
        in_rdx = sorted({f"{t:#x}" for _a, t, _tail, args in w.calls
                         if t is not None and args.get("rdx") == L_STATE})
        passes = (f"; passes the Lua state in rcx to {', '.join(in_rcx)}" if in_rcx else
                  f"; passes the Lua state in rdx to {', '.join(in_rdx)}" if in_rdx else "")
        if not deltas:
            return {"kind": "unclassified", "reason": "does not change the stack top itself" + passes}
        return {"kind": "unclassified",
                "reason": f"stores to the stack top at {len(deltas)} place(s) "
                          f"({', '.join('?' if d is None else f'{d:+d}' for d in deltas)}), with "
                          f"{len(w.calls)} call(s) and {len(w.tags)} tag store(s)" + passes}

    def is_fetch(self, fn: int) -> bool:
        """True when fn classifies as a fetch helper (memoized; a cycle counts as not)."""
        if fn not in self._kinds:
            self._kinds[fn] = None                    # recursion guard
            self._kinds[fn] = self.classify(fn)["kind"]
        return self._kinds[fn] == "fetch"

    def _fetch(self, w: Walk, on_l) -> Dict:
        checks, convs = [], []
        for t, args in on_l:
            if args.get("rdx") != ("imm", -1) or t is None:
                return {"kind": "unclassified", "reason": "pops one slot, but not every call reads slot -1"}
            got = self.type_check(t, args.get("r8"))
            (checks if got else convs).append((t, got))
        if len(checks) != 1 or len(convs) != 1:
            return {"kind": "unclassified",
                    "reason": f"pops one slot with {len(checks)} type check(s) and {len(convs)} other call(s)"}
        (check, info), (conv, _none) = checks[0], convs[0]
        kinds = set()
        for rax, sr, _x0, sx in w.rets:
            if sr > sx and rax and rax[0] == "bool" and rax[1] == ("ret", conv):
                kinds.add(("bool", "al"))
            elif sr == sx and rax == ("ret", conv):
                kinds.add(self.returns(conv))
            else:
                kinds.add(("unknown", None))
        kind, _reg = combine(kinds)
        ctype, reg = c_type(kind, info["lua_type"])
        out = {"kind": "fetch", "tag": info["tag"], "lua_type": info["lua_type"],
               "c_type": ctype, "register": reg, "check": f"{check:#x}", "convert": f"{conv:#x}"}
        if ctype is None:
            out["kind"] = "unclassified"
            out["reason"] = f"pops one checked slot, but its conversion returns {kind}"
        return out

    def _push(self, w: Walk) -> Dict:
        _site, _k, tag = w.tags[0]
        vals = [v for _a, k, v in w.values if k == 0]
        out = {"kind": "push", "tag": tag, "lua_type": None, "c_type": None, "register": None}
        for table, off in sorted(self.name_tables):
            names = self.type_names(table)
            if 0 <= tag + off < len(names):
                out["lua_type"] = names[tag + off]
        if len(vals) == 1 and vals[0]:
            v = vals[0]
            if v[0] == "bool" and v[1] and v[1][0] == "in":
                out["c_type"], out["register"] = "bool", _BYTE.get(v[1][1], v[1][1])
            elif v[0] == "in":
                out["c_type"], out["register"] = "int32", _DWORD.get(v[1], v[1])
            elif v[0] == "ret" and tag == 4:
                # a string its one call makes from the text in the caller's rdx and the length in
                # its r8 (lua_pushlstring interns it): the text is the value
                made = [a for _s, t, _tail, a in w.calls if t == v[1]]
                if len(w.calls) == 1 and len(made) == 1 and ("in", "rdx") in made[0].values() \
                        and ("in", "r8") in made[0].values():
                    out["c_type"], out["register"] = "const char*", "rdx"
        return out


def rank_helpers(fetches: Iterable[Iterable[int]]) -> List[Tuple[int, int]]:
    """(helper, handlers calling it) for every helper the handlers call on the Lua state,
    most used first, then by address."""
    users = Counter(t for f in fetches for t in set(f))
    return sorted(users.items(), key=lambda kv: (-kv[1], kv[0]))


def warm_up(hr: HelperReader, helpers: Iterable[int]) -> None:
    """The type checks first: the type-error function and the names table come from them."""
    for fn in helpers:
        for _site, callee, _tail, args in hr.walk(fn).calls:
            if callee is not None and args.get("rcx") == L_STATE:
                hr.type_check(callee, args.get("r8"))


def helper_entry(hr: HelperReader, fn: int) -> Dict:
    """One helper's classification and the slots it moves the top by."""
    moves = hr.stack.effect(fn)
    return {**hr.classify(fn), "slots": sorted(moves) if moves else None}


def classify_helpers(reader, bindings: List[Dict], min_users: int = MIN_USERS) -> Dict:
    """data/<build>/lua_helpers.json: every helper the handlers call, by use count."""
    ranked = rank_helpers([int(t, 16) for t in b["lua_fetches"]] for b in bindings)
    hr = HelperReader(reader)
    warm_up(hr, [t for t, n in ranked if n >= min_users])
    helpers, listed = [], []
    for t, n in ranked:
        if n < min_users:
            listed.append({"helper": f"{t:#x}", "users": n})
            continue
        helpers.append({"helper": f"{t:#x}", "users": n, **helper_entry(hr, t)})
    tables = sorted(hr.name_tables)
    names = {}
    if len(tables) == 1:
        table, off = tables[0]
        names = {str(i - off): v for i, v in enumerate(hr.type_names(table))}
    return {
        "min_users": min_users,
        "lua_state": {"top": f"{TOP:#x}", "slot_size": SLOT},
        "type_names": {"tables": [f"{t:#x}" for t, _o in tables],
                       "index_offset": tables[0][1] if len(tables) == 1 else None,
                       "by_tag": names},
        "type_error": [f"{e:#x}" for e in sorted(hr.type_errors)],
        "counts": dict(sorted(Counter(h["kind"] for h in helpers).items())),
        "handler_control": handler_control(hr.stack, bindings),
        "helpers": helpers,
        "listed": listed,
    }


# a helper entry's fields that hold addresses or counts of this build alone
BUILD_SPECIFIC = ("helper", "users", "check", "convert", "fetches", "reason")


def _frozen(v):
    if isinstance(v, dict):
        return tuple(sorted((k, _frozen(x)) for k, x in v.items()))
    if isinstance(v, list):
        return tuple(_frozen(x) for x in v)
    return v


def neutral(entry: Optional[Dict]) -> Tuple:
    """Every part of a helper's classification that must not depend on the build: all its
    fields but the BUILD_SPECIFIC ones, so a field added later is compared too."""
    if entry is None:
        return ("listed",)
    return tuple(sorted((k, _frozen(v)) for k, v in entry.items() if k not in BUILD_SPECIFIC))


def compare_by_handler(a: Dict, b: Dict) -> Dict:
    """Steam and GOG agree on what each handler's helpers are, call by call.

    Helper addresses differ between builds, so a pair is made by handler: the
    k-th helper one build's handler calls must classify like the k-th helper
    the other build's handler calls.
    """
    ha = {h["helper"]: h for h in a.get("lua_helpers", {}).get("helpers", [])}
    hb = {h["helper"]: h for h in b.get("lua_helpers", {}).get("helpers", [])}
    ka = {(x["class"], x["member"]): x for x in a.get("bindings", [])}
    kb = {(x["class"], x["member"]): x for x in b.get("bindings", [])}
    both = sorted(set(ka) & set(kb))
    differ = []
    calls = 0
    for key in both:
        sa = [neutral(ha.get(t)) for t in ka[key]["lua_fetches"]]
        sb = [neutral(hb.get(t)) for t in kb[key]["lua_fetches"]]
        calls += len(sa)
        if sa != sb:
            differ.append(f"{key[0]}:{key[1]}")
    return {"handlers": len(both), "calls": calls, "differ": differ}
