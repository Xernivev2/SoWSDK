# SPDX-License-Identifier: MIT
"""The script classes' metatables, as their registrations fill them: what each holds at `None`
(roadmap 1.4, limit E).

A cast that refuses its object pushes its class's `None` instead: argflow records that push as a
table read of the metatable the registry holds under the class's name (`registry[name].None`, or
GameBase's when the class has no metatable). The value's Lua type is what the registrations store
there, and this module reads them.

THE TEXT. A Lua table's key "None" is a Lua string, which lua_pushlstring makes from the C string
in its rdx (luahelpers: a push of tag 4 whose value is the text its one call interns; lua_pushstring,
lua_getfield and lua_setfield all reach it). Every code reference to the C string "None" (a
rip-relative `lea` of an address whose text is exactly "None") is followed: its register, copies of
it, and the parameter it becomes in a direct callee (a thunk is its target), TEXT_DEPTH calls deep.
A call keeps what its callee does not write (argcallees.clobbers). It is "lua" when it reaches
lua_pushlstring's text, "escapes" when it is stored into memory,
returned, given to a call through a pointer or followed no further, and "no" otherwise (C++ code:
string hashes, logs, enum names).

THE STORES. Each function holding a "lua" reference is walked from its entry by argflow, with the
Lua state in rcx, slots of the caller's below (records of their own) and its own stack guards
applied: every table store the walk sees
(argslots: the VM's table store) whose key is the string "None" is kept. A store whose table is
named by no constant (a store helper takes the name as a parameter: 0x1CFF73C in rdx, 0x1CFF2E4
through a buffer) is read again from each caller of that function (a call or a tail jump to its
entry), walked the same way, with the helper's body walked for its stores wherever it is called
(its rcx the Lua state, as the helper's own walk takes it: a caller may get the state from a call),
up to LEVELS levels up. A function with a "lua" reference whose walk never makes the key a Lua
string (a push of it) is listed (`unread`): the walk did not read that use.

NAMES. A store's table is the registry's entry for a name when it is a table read of the registry
whose key is that name's string (luaL_getmetatable; luaL_newmetatable finding it), or the very value
(the same stack entry, not one that looks the same) the same walk stores into the registry under
that name (luaL_newmetatable making it). A table merged from paths is each one's. A nil table is no
store: indexing nil raises.

`registry` in arguments.json: the references by fate; each name with the Lua types stored into its
None and where; the stores no name resolves (`unresolved`); the reads of None the bindings make.

PREMISE: a class's None holds what its registration stores there. The class table is also the
global of the class's name (0x1CFF130 sets it), so a script can replace None; and a text that
escapes (a C++ name stored into memory, a text given through a pointer) is not followed.

READS. A push that is a table read whose key is the string "None", whose every table is the
registry's entry for a name whose stores all store one Lua type (or nil, which raises), gets that
type (`tag`, `lua_type`) and the names (`metatables`), when no store is unresolved.
"""

from __future__ import annotations

import collections
import re
import struct
import types
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from .argflow import Res
from .bindings import L_STATE
from .vtables import _norm, mnemonic

KEY = "None"
LEVELS = 2               # callers walked above a store whose table no constant names
DEPTH = 6                # bodies walked below a registration (argflow's max_depth for these walks)
TEXT_DEPTH = 4           # direct callees a text is followed into
TEXT_INSNS = 600         # instructions a text is followed through, per function
_ARGS = ("rcx", "rdx", "r8", "r9")
_VOLATILE = frozenset(("rax", "rcx", "rdx", "r8", "r9", "r10", "r11"))
_RANK = {"no": 0, "escapes": 1, "lua": 2}


def key_strings(pe) -> List[int]:
    """Every address whose C string is exactly the key (the string itself, or the tail of a longer
    one the linker kept whole)."""
    out = []
    want = KEY.encode() + b"\0"
    for sec in pe.sections:
        data = pe.read(sec.rva, sec.vsize) or b""
        i = data.find(want)
        while i >= 0:
            out.append(sec.rva + i)
            i = data.find(want, i + 1)
    return out


_RIP_LEA = re.compile(rb"[\x48\x4C]\x8D[\x05\x0D\x15\x1D\x25\x2D\x35\x3D]")      # no two overlap


def key_references(reader) -> Dict[int, List[int]]:
    """function entry -> the sites of `lea r64, [rip + key]` in it (rip-relative leas, decoded)."""
    pe = reader.pe
    keys = set(key_strings(pe))
    found: Dict[int, List[int]] = collections.defaultdict(list)
    for sec in pe.sections:
        if not pe.is_exec(sec.rva):
            continue
        data = pe.section_raw(sec)
        for m in _RIP_LEA.finditer(data, 0, max(0, len(data) - 5)):
            o = m.start()
            t = sec.rva + o + 7 + struct.unpack_from("<i", data, o + 3)[0]
            if t not in keys:
                continue
            insn = next(reader.md.disasm(data[o:o + 7], pe.image_base + sec.rva + o), None)
            if insn is None or mnemonic(insn) != "lea" or insn.operands[1].type != X86_OP_MEM \
                    or insn.operands[1].mem.base != X86_REG_RIP:
                continue
            fn = pe.function_of(sec.rva + o)
            if fn is not None:
                found[fn[0]].append(sec.rva + o)
    return dict(found)


def tail_jumps(reader) -> Dict[int, List[int]]:
    """target -> the sites of `jmp rel32` to a function entry (scanned once per reader)."""
    got = getattr(reader, "_tail_jumps", None)
    if got is not None:
        return got
    pe = reader.pe
    entries = set(pe.function_entries())
    got = collections.defaultdict(list)
    for sec in pe.sections:
        if not pe.is_exec(sec.rva):
            continue
        data = pe.section_raw(sec)
        i = data.find(b"\xE9")
        while i != -1 and i + 5 <= len(data):
            t = sec.rva + i + 5 + struct.unpack_from("<i", data, i + 1)[0]
            if t in entries:
                got[t].append(sec.rva + i)
            i = data.find(b"\xE9", i + 1)
    reader._tail_jumps = dict(got)
    return reader._tail_jumps


def callers(reader, fn: int) -> List[int]:
    """The functions that call fn or jump to its entry (direct calls and tail jumps)."""
    pe = reader.pe
    out: Set[int] = set()
    for site in list(reader.sites.get(fn, ())) + list(tail_jumps(reader).get(fn, ())):
        f = pe.function_of(site)
        if f is not None and f[0] != fn:
            out.add(f[0])
    return sorted(out)


class Registry:
    """The registrations' stores at None, read with an ArgFlow (its walk, its records)."""

    def __init__(self, af):
        self.af = af
        self.r = af.r
        self._uses: Dict[Tuple[int, FrozenSet[str]], str] = {}
        self._makers: Dict[int, bool] = {}

    # -- where a text goes ----------------------------------------------------------------
    def makes_lua_string(self, t: int) -> bool:
        """lua_pushlstring's shape (luahelpers): a push of tag 4 whose value is the text in rdx."""
        if t not in self._makers:
            h = self.af.hr.classify(t)
            self._makers[t] = h.get("kind") == "push" and h.get("tag") == 4 and h.get("register") == "rdx"
        return self._makers[t]

    def text_fate(self, site: int) -> str:
        """Where the text a `lea` at `site` loads goes: "lua", "escapes" or "no"."""
        insn = next(self.r.md.disasm(self.r.pe.read(site, 16), self.r.pe.image_base + site))
        fn = self.r.pe.function_of(site)
        return self._follow(site + insn.size, frozenset({_norm(insn.reg_name(insn.operands[0].reg))}),
                            fn[0] if fn else site, 0)

    def text_in(self, fn: int, regs: FrozenSet[str], depth: int) -> str:
        """Where a text a callee receives in `regs` goes (cached per callee and registers)."""
        fn = self.af.through_thunks(fn)
        key = (fn, regs)
        if key not in self._uses:
            self._uses[key] = "escapes"              # a call back into it: followed no further
            if self.makes_lua_string(fn):
                self._uses[key] = "lua" if "rdx" in regs else "no"
            else:
                self._uses[key] = self._follow(fn, regs, fn, depth)
        return self._uses[key]

    def _follow(self, at: int, regs: FrozenSet[str], primary: int, depth: int) -> str:
        best = "no"
        work = [(at, regs)]
        seen: Set[Tuple[int, FrozenSet[str]]] = set()
        n = 0
        while work:
            start, held0 = work.pop()
            if (start, held0) in seen:
                continue
            seen.add((start, held0))
            held = set(held0)
            for insn in self.r._block(start):
                n += 1
                if n > TEXT_INSNS:
                    return _best(best, "escapes")
                m, ops = mnemonic(insn), insn.operands
                if m in ("call", "jmp") and ops:
                    t = ops[0].imm - self.r.pe.image_base if ops[0].type == X86_OP_IMM else None
                    tail = m == "jmp"
                    if tail and t is not None and self.af.fg.local(t, primary):
                        work.append((t, frozenset(held)))
                        break
                    given = frozenset(held & set(_ARGS))
                    if given:
                        if t is None or depth >= TEXT_DEPTH:
                            return _best(best, "escapes")
                        best = _best(best, self.text_in(t, given, depth + 1))
                        if best == "lua":
                            return best
                    if tail:
                        break
                    # what the callee may change is gone (argcallees.clobbers: MSVC keeps a volatile
                    # register across a call the callee leaves; lua_pushstring's rdx outlives strlen)
                    held -= set(self.af.clobbers(t)) if t is not None else _VOLATILE
                    if not held:
                        break
                    continue
                if m == "ret":
                    if "rax" in held:
                        best = _best(best, "escapes")
                    break
                if m in ("int3", "ud2"):
                    break
                if m.startswith("j"):
                    if ops and ops[0].type == X86_OP_IMM:
                        work.append((ops[0].imm - self.r.pe.image_base, frozenset(held)))
                    work.append((insn.address - self.r.pe.image_base + insn.size, frozenset(held)))
                    break
                src = ops[1] if len(ops) == 2 else None
                if src is not None and src.type == X86_OP_REG and _norm(insn.reg_name(src.reg)) in held:
                    if ops[0].type == X86_OP_MEM:
                        return _best(best, "escapes")      # stored into memory: not followed
                    if m == "mov" or m.startswith("cmov"):
                        held.add(_norm(insn.reg_name(ops[0].reg)))
                        continue
                if m == "push" and ops and ops[0].type == X86_OP_REG and _norm(insn.reg_name(ops[0].reg)) in held:
                    return _best(best, "escapes")
                try:
                    _rd, wr = insn.regs_access()
                except Exception:  # noqa: BLE001
                    wr = ()
                if not m.startswith("cmov"):
                    held -= {_norm(insn.reg_name(r)) for r in wr}
                if not held:
                    break
        return best

    # -- walking --------------------------------------------------------------------------
    def walk(self, fn: int, observe: FrozenSet[int] = frozenset()) -> Tuple[List[Dict], bool, List[str]]:
        """Walk fn from its entry: the None stores it makes (each with its names, or None, and the
        values' tags), whether its walk makes the key a Lua string at all (a push of it, a read or a
        store with it), and why the walk was cut, when it was. The bodies of `observe` are walked
        for their stores wherever fn calls them."""
        af = self.af
        b = types.SimpleNamespace(self_class=None, cast=None, handler=fn, site=-1, args=0, results=0,
                                  cls="registry", member=f"{fn:#x}", own_guards=True)
        keep = af.max_depth, af.observe
        af.max_depth, af.observe = DEPTH, observe
        try:
            af.start_walk()
            res = Res()
            af.walk(b, fn, {"rcx": L_STATE, "_stk": af.callers_slots()}, None, 0, res)
            af.finish_walk(res)
            values = self._registry_values()
            out = []
            for s in af.stores:
                if not _is_key(af.records(s["key"])):
                    continue                         # another key (or one not known on every path)
                out.append({"site": s["site"], "names": self._names(s["table"], values),
                            "value": sorted({_tag(v) for v in af.records(s["value"])}, key=_order)})
            seen = any(p.get("names") == [KEY] for p in af.pushes)
            return out, seen, sorted(res.lost)
        finally:
            af.max_depth, af.observe = keep

    def _registry_values(self) -> List[Tuple[tuple, str]]:
        """(the value's entry, the name) of each store the walk saw into the registry under a name:
        that very value is the registry's entry for the name from there on."""
        af = self.af
        out = []
        for s in af.stores:
            if s["table"] is None or af.records(s["table"]) != [{"by": "registry"}]:
                continue
            names = {n for k in af.records(s["key"]) for n in (k.get("names") or ())}
            if not names or any(not k.get("names") for k in af.records(s["key"])):
                continue                             # a key not known on every path names nothing
            for v in af.entries_of(s["value"]):
                out.extend((v, n) for n in sorted(names))
        return out

    def _names(self, table, values) -> Optional[List[str]]:
        """The names whose registry entry a store's table is (empty: nil, which raises); None when
        one of the entries it stands for is no registry entry."""
        if table is None:
            return None
        names: Set[str] = set()
        for e in self.af.entries_of(table):
            recs = self.af.records(e)
            got = registry_name(recs[0]) if len(recs) == 1 else None
            if got is None:
                got = {n for v, n in values if v == e} or None
            if got is None and len(recs) == 1 and _is_nil(recs[0]):
                got = set()
            if got is None:
                return None
            names |= got
        return sorted(names)

    # -- the whole exe --------------------------------------------------------------------
    def read(self) -> Dict:
        """Every reference's fate; every None store the walks find, by metatable name."""
        refs = key_references(self.r)
        fates: Dict[str, List[str]] = collections.defaultdict(list)
        roots = []
        for fn, sites in sorted(refs.items()):
            got = [self.text_fate(s) for s in sites]
            for s, g in zip(sites, got):
                fates[g].append(f"{s:#x}")
            if "lua" in got:
                roots.append(fn)
        stores: Dict[str, List[Dict]] = collections.defaultdict(list)
        unresolved, unread, cut = [], [], []
        todo = [(fn, 0, frozenset()) for fn in roots]
        walked: Set[Tuple[int, FrozenSet[int]]] = set()
        while todo:
            fn, level, observe = todo.pop(0)
            if (fn, observe) in walked:
                continue
            walked.add((fn, observe))
            got, seen, lost = self.walk(fn, observe)
            if lost:
                cut.append({"function": f"{fn:#x}", "why": lost[:3]})
            if level == 0 and not seen:
                unread.append(f"{fn:#x}")             # the walk never made the key a Lua string
            if any(s["names"] is None for s in got):  # a table no constant names: read from the callers
                ups = callers(self.r, fn)
                if level < LEVELS and ups:
                    todo.extend((c, level + 1, observe | {fn}) for c in ups)
                else:
                    unresolved.extend({"function": f"{fn:#x}", "site": s["site"]} for s in got if s["names"] is None)
            for s in got:
                for n in s["names"] or ():
                    stores[n].append({"function": f"{fn:#x}", "site": s["site"], "value": s["value"]})
        return {"key": KEY,
                "references": {k: len(v) for k, v in sorted(fates.items())},
                "escapes": sorted(fates.get("escapes", [])),
                "functions_walked": len(walked),
                "metatables": {n: _summary(v) for n, v in sorted(stores.items())},
                "unresolved": _dedupe(unresolved), "unread": unread, "cut": cut}


def registry_name(rec: Dict) -> Optional[Set[str]]:
    """The names a table read of the registry reads (a record of argflow's), or None."""
    if rec.get("by") != "table read" or rec.get("table") != [{"by": "registry"}]:
        return None
    names: Set[str] = set()
    for k in rec.get("key") or ():
        if not k.get("names"):
            return None
        names |= set(k["names"])
    return names or None


def _best(a: str, b: str) -> str:
    return a if _RANK[a] >= _RANK[b] else b


def _is_key(recs: List[Dict]) -> bool:
    return bool(recs) and all(k.get("names") == [KEY] for k in recs)


def _is_nil(rec: Dict) -> bool:
    return rec.get("tag") == 0 and rec.get("by") in ("inline", "guard")


def _tag(rec: Dict) -> Optional[int]:
    """A pushed value's tag, when its record has one."""
    if rec.get("tag") is not None:
        return rec["tag"]
    tags = rec.get("tags")
    return tags[0] if tags and len(tags) == 1 else None


def _order(t: Optional[int]) -> Tuple[bool, int]:
    return (t is None, t if t is not None else 0)


def _summary(stores: List[Dict]) -> Dict:
    tags = sorted({t for s in stores for t in s["value"]}, key=_order)
    one = tags[0] if len(tags) == 1 and tags[0] is not None else None
    sites = sorted({(s["function"], s["site"]) for s in stores})
    return {"tag": one, "tags": tags, "stores": [{"function": f, "site": s} for f, s in sites]}


def _dedupe(rows: List[Dict]) -> List[Dict]:
    seen, out = set(), []
    for r in rows:
        k = tuple(sorted(r.items()))
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def type_reads(rows: List[Dict], reg: Dict, tag_names: Dict[int, str]) -> Dict:
    """Give each pushed read of None its metatables' Lua type (the bindings' rows, as written). The
    count of reads typed, and of those left (with why)."""
    metas = reg["metatables"]
    typed, left = 0, []
    for row in rows:
        for res in row.get("results") or ():
            for p in res["pushes"]:
                if p.get("by") != "table read" or not _is_key(p.get("key") or []):
                    continue
                names: Optional[Set[str]] = set()
                for t in p.get("table") or [None]:
                    got = registry_name(_shape(t)) if t is not None else None
                    if got is None and t is not None and _is_nil(t):
                        continue                     # nil: indexing it raises
                    if got is None:
                        names = None
                        break
                    names |= got
                if not names:
                    left.append(f"{row['class']}:{row['member']}: a table no registry entry names")
                    continue
                tags = {metas[n]["tag"] if n in metas else None for n in names}
                if reg["unresolved"] or reg["unread"] or len(tags) != 1 or None in tags:
                    left.append(f"{row['class']}:{row['member']}: {sorted(names)} hold {sorted(map(str, tags))}")
                    continue
                tag = tags.pop()
                p["tag"], p["lua_type"], p["metatables"] = tag, tag_names.get(tag), sorted(names)
                typed += 1
    return {"typed": typed, "left": left}


def _shape(push: Dict) -> Dict:
    """A push as arguments.json writes it, in argflow's record shape (by, table, key names)."""
    out = {"by": push.get("by")}
    if push.get("table") is not None:
        out["table"] = [_shape(t) for t in push["table"]]
    if push.get("key") is not None:
        out["key"] = [{"names": k["names"]} if k.get("names") else {} for k in push["key"]]
    return out
