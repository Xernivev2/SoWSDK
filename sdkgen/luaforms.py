# SPDX-License-Identifier: MIT
"""What a fetch through calls accepts and what a push through calls pushes (roadmap 1.2).

luahelpers classifies a helper whose effect across calls is one slot popped, or one
slot pushed, without reading the Lua type involved. This module reads it. MEASURED on
Steam and GOG 1.21 (2026-12-15); docs/lua-internals.md has the functions involved:

- Type predicates. The engine tests a slot's type with small functions of (L, index)
  that return 1 or 0: `0x564BE8` is 1 for a table or a struct (tags 5 and 12),
  `0x5644D4` for nil. predicate_tags runs a candidate on the emulator once per tag (and
  once with no slot at the index) and keeps it only when every run returns 0 or 1
  without a call or a store into the state or the slot.
- Type gates. A fetch through calls reaches the argument slot through callees: the
  struct fetch `0x407BAC` calls `0x407FF8`, which calls `0x4092D4`, which tests slot -1
  with those predicates and raises a type error on every other type. accepts() follows
  each path of a function with the tags the argument may still have, narrowing them at
  each predicate's branch, dropping paths that raise or fault, and descending into
  callees that receive the Lua state before the top moves. The tags of the returning
  paths are the tags the helper accepts.
- Tags through a stack temporary. lua_createtable and lua_pushfstring store a pushed
  slot as 16 bytes built on their own stack (`mov dword [tmp], tag`, then `movups` to the
  top); luahelpers' walk records those as tag stores too (direct_tag).
- Four push forms, each a rule below: an object, a record, a list and a format.
- One fetch form: a record. Lua holds a record as a reference, two hashes: the record's name's and its category's. The struct fetch
  reads them and has the category it is given in rdx searched for the first: it returns a loaded record of that category, or null.

Every rule says only what its checks establish; a helper no rule matches keeps null
fields.
"""

from __future__ import annotations

from typing import Dict, FrozenSet, List, Optional

from capstone.x86 import X86_OP_MEM, X86_OP_REG

from .database import finds_record
from .emulate import Emu, EmuError
from .luastack import REGISTRY_INDEX
from .vtables import _norm
from .vtables import mnemonic as _mn

L = ("L",)
RECORD = "db::Record*"                 # a loaded record of the game's database (sow/db/)
TAGS = tuple(range(-1, 16))           # -1: no value at the index
GLOBALS_INDEX = 0xFFFFD8EE            # -10002
_LA, _TOP, _STACK = 0x100000, 0x200100, 0x300000
_SLOT = 0x10


# -- type predicates ---------------------------------------------------------------------------
def _run_predicate(hr, fn: int, tag: int, at_slot: bool) -> Optional[int]:
    emu = Emu(hr.pe, hr.r.md)
    for a in range(_STACK - 0x400, _STACK + 0x40, 8):
        emu.give(a, 8, 0)
    emu.reg["rsp"] = _STACK
    base = _TOP if tag < 0 else _TOP - _SLOT
    if tag >= 0:
        emu.give(_TOP - _SLOT, 8, tag)
        emu.give(_TOP - 8, 8, 0)
    if at_slot:                       # the tail form: a slot pointer in rcx
        if tag < 0:
            return None
        emu.reg["rcx"] = _TOP - _SLOT
    else:                             # (L, -1)
        emu.give(_LA + 0x48, 8, _TOP)
        emu.give(_LA + 0x50, 8, base)
        emu.reg["rcx"], emu.reg["rdx"] = _LA, 0xFFFFFFFF
    try:
        emu.run(fn)
    except EmuError:
        return None
    if any(_TOP - _SLOT <= a < _TOP or _LA <= a < _LA + 0x200 for a in emu.written):
        return None                   # it writes the slot or the state: not a predicate
    return emu.reg["rax"] & 0xFFFFFFFF


def predicate_tags(hr, fn: int, at_slot: bool = False) -> Optional[FrozenSet[int]]:
    """The tags for which fn(L, -1) (or fn(slot) when at_slot) returns 1, or None when fn
    is not a type predicate: some run calls, faults, writes the slot or the state, or
    returns something other than 0 or 1, or it accepts every tag or none."""
    cache = hr.__dict__.setdefault("_predicates", {})
    key = (fn, at_slot)
    if key not in cache:
        out: Optional[FrozenSet[int]] = None
        results = {}
        for tag in TAGS:
            if at_slot and tag < 0:
                continue
            v = _run_predicate(hr, fn, tag, at_slot)
            if v not in (0, 1):
                results = None
                break
            results[tag] = v
        if results is not None:
            got = frozenset(t for t, v in results.items() if v)
            if got and got != frozenset(results):
                out = got
        cache[key] = out
    return cache[key]


# -- one function's code ------------------------------------------------------------------------
def _calls(hr, fn: int, lreg: str = "rcx") -> List[tuple]:
    return sorted(hr.walk(fn, 0, lreg).calls)


def _insns(hr, fn: int) -> list:
    """fn's instructions reachable by falling through and jumping inside it, in address order."""
    out, work = {}, [fn]
    while work:
        pos = work.pop()
        while pos not in out:
            blk = hr._block(pos)
            if not blk:
                break
            for insn in blk:
                out.setdefault(insn.address - hr.base, insn)
            last = blk[-1]
            m = _mn(last)
            nxt = last.address - hr.base + last.size
            ops = last.operands
            t = ops[0].imm - hr.base if ops and ops[0].type != X86_OP_MEM and ops[0].type != X86_OP_REG \
                and m.startswith("j") else None
            if m in ("ret", "int3", "ud2", "hlt"):
                break
            if m == "jmp":
                if t is not None and (t not in hr.r.entries or t == fn):
                    work.append(t)
                break
            if m.startswith("j"):
                if t is not None:
                    work.append(t)
                pos = nxt
                continue
            pos = nxt
    return [out[a] for a in sorted(out)]


def _crash(insn) -> bool:
    """A store to address 0: the engine's way to stop on an impossible state."""
    ops = insn.operands
    return (len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].mem.base == 0
            and ops[0].mem.index == 0 and ops[0].mem.disp == 0)


def _writes_rax(insn) -> bool:
    try:
        _r, written = insn.regs_access()
    except Exception:  # noqa: BLE001
        return True
    return any(_norm(insn.reg_name(r)) == "rax" for r in written)


def _sets_flags(insn) -> bool:
    return _mn(insn) in ("cmp", "test", "add", "sub", "and", "or", "xor", "inc", "dec", "neg",
                         "shl", "shr", "sar", "rol", "ror", "bt")


# -- type gates ---------------------------------------------------------------------------------
def accepts(hr, fn: int, lreg: str = "rcx", depth: int = 3,
            _active: Optional[set] = None) -> Optional[FrozenSet[int]]:
    """The tags of the argument slot (slot -1 when fn starts) for which some path of fn
    returns, or None when fn tests none (or cannot be followed)."""
    cache = hr.__dict__.setdefault("_accepts", {})
    key = (fn, lreg, depth)
    if key in cache:
        return cache[key]
    active = _active if _active is not None else set()
    if key in active:
        return None
    active.add(key)
    se = hr.stack
    calls = {site: (t, tail, args) for site, t, tail, args in hr.walk(fn, 0, lreg).calls}
    tops = {site for site, _d in hr.walk(fn, 0, lreg).tops}
    everything = frozenset(TAGS)
    out: set = set()
    tested = False
    seen = set()
    work = [(fn, everything, False)]
    unknown = False
    while work and len(seen) < 2000:
        pos, cons, moved = work.pop()
        if (pos, cons, moved) in seen:
            continue
        seen.add((pos, cons, moved))
        pending, armed = None, False
        for insn in hr._block(pos):
            a = insn.address - hr.base
            m = _mn(insn)
            if a in tops:
                moved = True
            if _crash(insn) or m in ("int3", "ud2", "hlt"):
                cons = None
                break
            if m == "call" or (m == "jmp" and a in calls):
                t, tail, args = calls.get(a, (None, False, {}))
                pending, armed = None, False
                if t is not None and se.raises(t):
                    cons = None
                    break
                on = next((r for r in ("rcx", "rdx", "r8", "r9") if args.get(r) == L), None)
                if on is not None and t is not None and not moved:
                    s = predicate_tags(hr, t) if on == "rcx" and args.get("rdx") == ("imm", -1) else None
                    if s is not None:
                        pending, tested = s, True
                    else:
                        sub = accepts(hr, t, on, depth - 1, active) if depth > 0 else None
                        if sub is not None:
                            cons, tested = cons & sub, True
                        if se.effect(t, on) != frozenset({0}):
                            moved = True
                elif on is not None:
                    moved = True
                if m == "jmp":                        # a tail call: its return is ours
                    out |= cons
                    cons = None
                    break
                continue
            if m == "test" and insn.op_str == "eax, eax" and pending is not None:
                armed = True
                continue
            if m in ("je", "jne") and pending is not None and armed:
                t = insn.operands[0].imm - hr.base
                yes, no = cons & pending, cons - pending
                taken, fall = (no, yes) if m == "je" else (yes, no)
                work.append((t, taken, moved))
                work.append((a + insn.size, fall, moved))
                cons = None
                break
            if _sets_flags(insn):
                armed = False
            if pending is not None and _writes_rax(insn):
                pending = None
            if m == "ret":
                out |= cons
                cons = None
                break
            if m == "jmp":
                ops = insn.operands
                if not ops or ops[0].type in (X86_OP_MEM, X86_OP_REG):
                    unknown = True
                    cons = None
                    break
                work.append((ops[0].imm - hr.base, cons, moved))
                cons = None
                break
            if m.startswith("j"):
                work.append((insn.operands[0].imm - hr.base, cons, moved))
                work.append((a + insn.size, cons, moved))
                cons = None
                break
        else:
            blk = hr._block(pos)
            if cons is not None and blk:
                last = blk[-1]
                work.append((last.address - hr.base + last.size, cons, moved))
    active.discard(key)
    got = None if (unknown or work or not tested or frozenset(out) == everything) else frozenset(out)
    cache[key] = got
    return got


# -- what a function pushes directly ------------------------------------------------------------
def direct_tag(hr, fn: int) -> Optional[int]:
    """The tag fn pushes when its own code moves the top once, by one slot, and stores
    one tag into that slot (directly or through a stack temporary)."""
    w = hr.walk(fn)
    tags = [tag for _s, k, tag in w.tags if k == 0]
    if [d for _s, d in w.tops] == [_SLOT] and len(set(tags)) == 1:
        return tags[0]
    return None


def first_tag(hr, fn: int) -> Optional[int]:
    """The tag of fn's first store into a slot, when it comes before every write of the top."""
    w = hr.walk(fn)
    if not w.tags:
        return None
    site, _k, tag = min(w.tags)
    if any(s < site for s, _d in w.tops):
        return None
    return tag


def _name(hr, value) -> Optional[str]:
    if value and value[0] == "addr":
        return hr.pe.cstr(value[1], 64)
    return None


def lua_type(hr, tags) -> Optional[str]:
    """The engine's names for the tags: one name, or "a, b or c"."""
    names = []
    for t in sorted(tags):
        for table, off in sorted(hr.name_tables):
            got = hr.type_names(table)
            if 0 <= t + off < len(got) and got[t + off] not in names:
                names.append(got[t + off])
                break
    if not names:
        return None
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]


def _guarded(hr, calls) -> bool:
    """The first call builds a stack guard for 0 arguments and 1 result."""
    if not calls:
        return False
    _s, t, _tail, args = calls[0]
    return (t is not None and hr.stack.is_guard_ctor(t) and args.get("rdx") == L
            and args.get("r8") == ("imm", 0) and args.get("r9") == ("imm", 1))


# -- the push forms -----------------------------------------------------------------------------
def classdef_getter(hr, fn: int) -> bool:
    """fn returns [[rcx + 0x78]] (BaseClass::m_pClassInfo, then its first qword: the ClassDef)
    or null."""
    rets = {r[0] for r in hr.walk(fn, 0, "r11").rets}
    want = ("load", ("load", ("in", "rcx"), 0x78), 0)
    return want in rets and rets <= {want, ("imm", 0)}


def makes_userdata(hr, fn: int, depth: int = 2) -> bool:
    """fn's first slot store is tag 7 (a full userdata), or a callee given the Lua state in rcx
    has one."""
    if first_tag(hr, fn) == 7:
        return True
    return depth > 0 and any(t is not None and args.get("rcx") == L and makes_userdata(hr, hr.stack.thunk(t) or t,
                                                                                        depth - 1)
                             for _s, t, _tail, args in _calls(hr, fn))


def object_push(hr, fn: int) -> Optional[Dict]:
    """An object push: (L, class name in rdx, engine object in r8). Inside a guard for one
    result, it reads the object's ClassDef ([[r8 + 0x78]]), matches it with the named
    script class, and pushes the object's script userdata (a new one is a full userdata, tag
    7); a null object, or one not of that class, gets the class's field "None"."""
    calls = _calls(hr, fn)
    if not _guarded(hr, calls):
        return None
    getter = next((t for _s, t, _tl, a in calls
                   if t is not None and a.get("rcx") == ("in", "r8") and classdef_getter(hr, t)), None)
    if getter is None:
        return None
    if not any(a.get("rcx") == L and a.get("rdx") == ("in", "rdx") and a.get("r8") == ("ret", getter)
               for _s, _t, _tl, a in calls):
        return None
    if not any(a.get("rcx") == L and _name(hr, a.get("r8")) == "None" for _s, _t, _tl, a in calls):
        return None
    if not any(t is not None and a.get("rcx") == L and makes_userdata(hr, hr.stack.thunk(t) or t)
               for _s, t, _tl, a in calls):
        return None
    return {"tag": 7, "lua_type": lua_type(hr, [7]), "c_type": "BaseClass*", "register": "r8",
            "form": "object", "class_name": "rdx", "otherwise": "None"}


def _loads(insns, base: str, disp: int, size: int) -> List[str]:
    """Registers loaded from [base + disp] (size bytes)."""
    out = []
    for i in insns:
        ops = i.operands
        if (len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_MEM
                and ops[1].mem.index == 0 and ops[1].mem.disp == disp and ops[1].size == size
                and ops[1].mem.base and i.reg_name(ops[1].mem.base) == base):
            out.append(_norm(i.reg_name(ops[0].reg)))
    return out


def _stores(insns, base: str, disp: int, size: int) -> bool:
    return any(len(i.operands) == 2 and i.operands[0].type == X86_OP_MEM and i.operands[0].mem.index == 0
               and i.operands[0].mem.disp == disp and i.operands[0].size == size and i.operands[0].mem.base
               and i.reg_name(i.operands[0].mem.base) == base for i in insns)


def record_pair(hr, fn: int) -> bool:
    """fn(pair, record) writes the record's pair: [rdx + 4] and [[rdx + 0x18] + 0x50] into the
    dwords at rcx and rcx + 4."""
    ins = _insns(hr, fn)
    via = _loads(ins, "rdx", 0x18, 8)
    return (bool(_loads(ins, "rdx", 4, 4)) and any(_loads(ins, r, 0x50, 4) for r in via)
            and _stores(ins, "rcx", 0, 4) and _stores(ins, "rcx", 4, 4))


def _metatable(hr, calls) -> Optional[str]:
    """The name given to a luaL_newmetatable-shaped callee: it looks the name up in the registry."""
    for _s, t, _tl, a in calls:
        if t is None or a.get("rcx") != L or not _name(hr, a.get("rdx")):
            continue
        inner = _calls(hr, t)
        if inner and inner[0][3].get("rdx") == ("imm", REGISTRY_INDEX) and inner[0][3].get("r8") == ("in", "rdx"):
            return _name(hr, a.get("rdx"))
    return None


def record_push(hr, fn: int) -> Optional[Dict]:
    """A record push: (L, record in rdx). It writes the record's pair into a buffer, then a
    guarded callee creates a table (lua_createtable) and sets keys 1.0 and 2.0 to the pair's
    halves as light userdata (tags 3, 2, 3, 2 at the top): the reference the struct fetch reads
    back."""
    calls = _calls(hr, fn)
    if len(calls) != 2:
        return None
    (_s0, b, _t0, a0), (_s1, p, _t1, a1) = calls
    if not (b is not None and p is not None and a0.get("rdx") == ("in", "rdx") and a1.get("rdx") == L
            and a0.get("rcx") is not None and a0.get("rcx") == a1.get("rcx") and a0["rcx"][0] == "frame"
            and record_pair(hr, b)):
        return None
    inner = _calls(hr, p, "rdx")
    if not _guarded(hr, inner):
        return None
    if not any(t is not None and a.get("rcx") == L and direct_tag(hr, hr.stack.thunk(t) or t) == 5
               for _s, t, _tl, a in inner):
        return None
    w = hr.walk(p, 0, "rdx")
    tags = [tag for _s, _k, tag in sorted(w.tags)]
    nums = [v[1] for _s, _k, v in sorted(w.values) if v and v[0] == "imm"]
    if tags[:4] != [3, 2, 3, 2] or nums[:2] != [0x3F800000, 0x40000000]:
        return None
    out = {"tag": 5, "lua_type": lua_type(hr, [5]), "c_type": RECORD, "register": "rdx", "form": "record"}
    mt = _metatable(hr, inner)
    if mt:
        out["metatable"] = mt
    return out


def record_fetch(hr, fn: int) -> Optional[Dict]:
    """A record fetch: (L, a category in rdx). A callee fills a buffer from the Lua value (the reference record_push leaves), and what is
    returned is the record of the category that a second finds by it (database.finds_record runs it)."""
    calls = _calls(hr, fn)
    if len(calls) != 2:
        return None
    (_s0, fill, _t0, a0), (_s1, find, _t1, a1) = calls
    buffer = a0.get("rcx")
    if fill is None or find is None or a0.get("rdx") != L or not buffer or buffer[0] != "frame" or a1.get("rcx") != buffer \
            or a1.get("rdx") != ("in", "rdx") or {r[0] for r in hr.walk(fn).rets} != {("ret", find)} or not finds_record(hr.pe, find):
        return None
    return {"c_type": RECORD, "form": "record", "category": "rdx"}


def list_push(hr, fn: int) -> Optional[Dict]:
    """A list push: (L, container in rdx), passed to a callee as (container, L). Inside a guard
    for one result, the callee calls the global table's "New" (its name read from the code),
    requires a table or a struct back (anything else faults), and inserts each element through
    an object push of a pointer inside the element."""
    calls = _calls(hr, fn)
    if len(calls) != 1 or not calls[0][2]:
        return None
    _s, g, _tail, a = calls[0]
    if g is None or a.get("rcx") != ("in", "rdx") or a.get("rdx") != L:
        return None
    inner = _calls(hr, g, "rdx")
    if not _guarded(hr, inner):
        return None
    name = next((_name(hr, b.get("r8")) for _s, _t, _tl, b in inner
                 if b.get("rcx") == L and b.get("rdx") == ("imm", GLOBALS_INDEX) and _name(hr, b.get("r8"))), None)
    if not name or not any(b.get("rcx") == L and b.get("rdx") == ("imm", -1) and _name(hr, b.get("r8")) == "New"
                           for _s, _t, _tl, b in inner):
        return None
    ins = _insns(hr, g)
    if not any(_crash(i) for i in ins):
        return None
    gate = [predicate_tags(hr, t, at_slot=True) for _s, t, _tl, _b in inner if t is not None]
    gate = [s for s in gate if s is not None]
    if len(set(gate)) != 1:
        return None
    element = None
    for k, i in enumerate(ins):
        t = i.operands[0].imm - hr.base if _mn(i) == "call" and i.operands and i.operands[0].type not in (
            X86_OP_MEM, X86_OP_REG) else None
        if t is None:
            continue
        e = _calls(hr, t)
        if len(e) != 1 or not e[0][2]:
            continue
        _es, obj, _et, ea = e[0]
        r8, rdx = ea.get("r8"), ea.get("rdx")
        if not (obj is not None and r8 and r8[0] == "load" and r8[1] == ("in", "rdx") and _name(hr, rdx)
                and object_push(hr, obj)):
            continue
        prev = [p for p in ins[max(0, k - 4):k] if _mn(p) == "mov" and p.op_str.startswith("rdx, ")]
        reg = prev[-1].op_str.split(", ")[1] if prev else None
        steps = [p.operands[1].imm for p in ins if _mn(p) == "add" and reg and p.op_str.startswith(f"{reg}, ")
                 and p.operands[1].type not in (X86_OP_MEM, X86_OP_REG)]
        if len(set(steps)) == 1:
            element = {"stride": steps[0], "offset": r8[2], "class_name": _name(hr, rdx)}
    if element is None:
        return None
    tags = sorted(gate[0])
    return {"tag": None, "tags": tags, "lua_type": lua_type(hr, tags), "c_type": "void*", "register": "rdx",
            "form": "list", "list": name, "element": element}


def format_push(hr, fn: int) -> Optional[Dict]:
    """A format push (lua_pushfstring): its one call gives the Lua state and its own rdx (the
    format) to a function that formats into a buffer on its stack (rcx a stack address, r8 the
    format, r9 the argument list) and pushes the result as a string."""
    calls = _calls(hr, fn)
    if len(calls) != 1 or calls[0][2]:
        return None
    _s, d, _tail, a = calls[0]
    if d is None or a.get("rcx") != L or a.get("rdx") != ("in", "rdx"):
        return None
    inner = _calls(hr, d)
    if not inner:
        return None
    fa = inner[0][3]
    if not (fa.get("rcx") and fa["rcx"][0] == "frame" and fa.get("r8") == ("in", "rdx")
            and fa.get("r9") == ("in", "r8")):
        return None
    if direct_tag(hr, d) != 4:
        return None
    return {"tag": 4, "lua_type": lua_type(hr, [4]), "c_type": "const char*", "register": "rdx",
            "form": "format"}


def push_form(hr, fn: int) -> Optional[Dict]:
    for rule in (object_push, record_push, list_push, format_push):
        got = rule(hr, fn)
        if got:
            return got
    return None
