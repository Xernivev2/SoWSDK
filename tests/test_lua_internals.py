# SPDX-License-Identifier: MIT
"""docs/lua-internals.md, held to the exes.

On each build whose exe is present, the addresses in the document's function table are derived
again, from the helpers the generator classified (data/<build>/lua_helpers.json), from what the
whole exe holds exactly once, and from the calls that lead on from those; each function is checked
by what it does. The call routine and the protected runner are taken from the table and checked by
what they do alone. Every offset in the document's tables is checked in the code that uses it, and
the string hash runs twice: the exe's own instructions on a small emulator, and the document's
description of it. They must agree.
"""

import json
import os
import re
from typing import Dict, List, Optional

import pytest
from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from sdkgen.luahelpers import L_STATE, HelperReader
from sdkgen.luastack import DEPTH
from sdkgen.vtables import mnemonic

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "docs", "lua-internals.md")
BUILDS = ("steam-1.21", "gog-1.21")
M32 = 0xFFFFFFFF
HEX = r"0x[0-9a-f]+"

# -- the document ------------------------------------------------------------------------------


def _doc() -> str:
    with open(DOC, encoding="utf-8") as f:
        return f.read()


def _section(title: str, level: str = "##") -> str:
    """A section's text, up to the next heading of its level or above."""
    text = _doc()
    head = f"\n{level} {title}\n"
    assert text.count(head) == 1, title
    return re.split(r"\n#{1,%d} " % len(level), text.split(head, 1)[1])[0]


def _table(body: str, first: str) -> List[List[str]]:
    """The rows of the table whose header starts `| first |`, cells stripped."""
    lines = body.splitlines()
    at = [i for i, ln in enumerate(lines) if ln.startswith(f"| {first} |")]
    assert len(at) == 1, first
    rows = []
    for ln in lines[at[0] + 2:]:
        if not ln.startswith("|"):
            break
        rows.append([c.strip() for c in ln.strip().strip("|").split("|")])
    return rows


def _offsets(title: str, first: str) -> set:
    return {int(row[0].lstrip("+"), 16) for row in _table(_section(title), first)}


def _functions() -> Dict[str, Dict[str, List[int]]]:
    out: Dict[str, Dict[str, List[int]]] = {}
    for role, steam, gog in _table(_section("Functions"), "Role"):
        assert role not in out, role
        out[role] = {"steam-1.21": [int(a, 16) for a in steam.split(", ")],
                     "gog-1.21": [int(a, 16) for a in gog.split(", ")]}
    return out


# -- one exe -----------------------------------------------------------------------------------


class Exe:
    def __init__(self, reader, build: str):
        self.build = build
        self.pe = reader.pe
        self.base = reader.pe.image_base
        self.sites = reader.sites                  # call target -> its `call rel32` sites
        self.hr = HelperReader(reader)
        self.se = self.hr.stack
        self.md = Cs(CS_ARCH_X86, CS_MODE_64)
        self.mdd = Cs(CS_ARCH_X86, CS_MODE_64)
        self.mdd.detail = True
        with open(os.path.join(ROOT, "data", build, "lua_helpers.json"), encoding="utf-8") as f:
            self.helpers = json.load(f)
        with open(os.path.join(ROOT, "data", build, "classes.json"), encoding="utf-8") as f:
            self.classes = json.load(f)
        self._bodies: Dict[int, list] = {}

    def one(self, rva: int):
        return next(self.md.disasm(self.pe.read(rva, 16), self.base + rva), None)

    def target(self, insn) -> Optional[int]:
        return int(insn.op_str, 16) - self.base if re.fullmatch(HEX, insn.op_str) else None

    def _inside(self, t: int, fn: int, home) -> bool:
        if home is not None:
            h = self.pe.function_of(t)
            return h is not None and h[0] == home[0]
        return fn <= t < fn + 0x200 and self.pe.function_of(t) is None

    def _blocks(self, fn: int, start: int) -> Dict[int, object]:
        home, out, work = self.pe.function_of(fn), {}, [start]
        while work:
            pos = work.pop()
            while pos not in out:
                insn = self.one(pos)
                assert insn is not None, f"{self.build}: no code at {pos:#x}"
                out[pos] = insn
                m, t = mnemonic(insn), self.target(insn)
                if m in ("ret", "int3", "ud2"):
                    break
                if m == "jmp":
                    if t is not None and self._inside(t, fn, home):
                        work.append(t)
                    break
                if m.startswith("j") and t is not None:
                    work.append(t)
                pos += insn.size
        return out

    def body(self, fn: int) -> list:
        """fn's instructions, in address order, from every block a jump inside fn reaches."""
        if fn not in self._bodies:
            home = self.pe.function_of(fn)
            assert home is None or home[0] == fn, f"{self.build} {fn:#x} is not a function's entry"
            out = self._blocks(fn, fn)
            self._bodies[fn] = [out[a] for a in sorted(out)]
        return self._bodies[fn]

    def reach(self, fn: int, start: int) -> Dict[int, str]:
        """The instructions of fn reachable from `start`: address -> text."""
        return {a: f"{mnemonic(i)} {i.op_str}".strip() for a, i in self._blocks(fn, start).items()}

    def lines(self, fn: int) -> List[str]:
        return [f"{mnemonic(i)} {i.op_str}".strip() for i in self.body(fn)]

    def calls(self, fn: int) -> List[tuple]:
        """(target or None, tail) for each call and each jmp out of fn, in address order."""
        home, out = self.pe.function_of(fn), []
        for i in self.body(fn):
            m, t = mnemonic(i), self.target(i)
            if m == "call":
                out.append((t, False))
            elif m == "jmp" and t is not None and not self._inside(t, fn, home):
                out.append((t, True))
        return out

    def callees(self, fn: int) -> List[int]:
        return [t for t, _tail in self.calls(fn) if t is not None]

    def tails(self, fn: int) -> List[int]:
        return [t for t, tail in self.calls(fn) if tail and t is not None]

    def chase(self, fn: int) -> int:
        """Through thunks (a `jmp` as the first instruction)."""
        for _ in range(4):
            t = self.se.thunk(fn)
            if t is None or t == fn:
                break
            fn = t
        return fn

    def find(self, fn: int, *patterns: str, gap: int = 0) -> List[str]:
        """The regexes match whole instructions of fn in order, each within `gap` instructions
        of the one before (0: the next one). `<1>`, `<2>`... stand for the groups captured by the
        patterns before. Returns the groups of the first match."""
        lines = self.lines(fn)

        def match(i: int, k: int, groups: List[str]) -> Optional[List[str]]:
            if k == len(patterns):
                return groups
            p = patterns[k]
            for n, g in enumerate(groups, 1):
                p = p.replace(f"<{n}>", re.escape(g))
            stop = len(lines) if k == 0 else min(len(lines), i + gap + 1)
            for j in range(i, stop):
                m = re.fullmatch(p, lines[j])
                got = match(j + 1, k + 1, groups + list(m.groups())) if m else None
                if got is not None:
                    return got
            return None

        got = match(0, 0, [])
        assert got is not None, f"{self.build} {fn:#x}: no {patterns}"
        return got

    def table_access(self, fn: int) -> List[int]:
        """Targets of fn's calls given a stack-frame buffer in rcx and the Lua state in rdx."""
        return [t for _a, t, _tail, args in self.hr.walk(fn, 0, "rcx").calls
                if args.get("rdx") == L_STATE and (args.get("rcx") or ("",))[0] == "frame"]


_EXES: Dict[str, Exe] = {}


@pytest.fixture(params=BUILDS)
def exe(request) -> Exe:
    build = request.param
    if build not in _EXES:
        from sdkgen.bindings import BindingReader
        reader = BindingReader(request.getfixturevalue(
            "steam_table" if build == "steam-1.21" else "gog_table"))
        reader.read()
        _EXES[build] = Exe(reader, build)
    return _EXES[build]


def _rows(x: Exe) -> Dict[str, List[int]]:
    return {role: by_build[x.build] for role, by_build in _functions().items()}


def _one(found, what: str) -> int:
    found = sorted(set(found))
    assert len(found) == 1, f"{what}: {[hex(a) for a in found]}"
    return found[0]


def _hx(text: str, x: Exe) -> int:
    return int(text, 16) - x.base


# -- whole-exe scans -----------------------------------------------------------------------------


def _code(x: Exe):
    for s in x.pe.sections:
        if s.executable and s.raw_size:
            yield s.rva, x.pe.section_raw(s)


def _status_stores(x: Exe) -> List[int]:
    """Every `mov dword ptr [reg + 0xbc], 0xfffffe0c`, any base register."""
    pat = re.compile(rb"\xc7(?:[\x80-\x83\x85-\x87]|\x84\x24)\xbc\x00\x00\x00\x0c\xfe\xff\xff")
    return [rva + m.start() for rva, raw in _code(x) for m in pat.finditer(raw)]


def _jumps_to(x: Exe, target: int) -> List[int]:
    """Every `jmp rel32` to target."""
    out = []
    for rva, raw in _code(x):
        i = raw.find(b"\xE9")
        while i != -1 and i + 5 <= len(raw):
            if rva + i + 5 + int.from_bytes(raw[i + 1:i + 5], "little", signed=True) == target:
                out.append(rva + i)
            i = raw.find(b"\xE9", i + 1)
    return out


def _hook_installers(x: Exe) -> set:
    """(function, hook) for each 64-bit store to [reg + 0x128], in a function with unwind data,
    of a register last written by a rip-relative `lea` of a function whose whole body is
    `mov eax, 1; ret`. Each function is decoded from its entry, so every instruction is aligned."""
    out = set()
    for rva, raw in _code(x):
        for m in re.finditer(rb"[\x48\x4c]\x89[\x80-\xbf]\x28\x01\x00\x00", raw):
            at = rva + m.start()
            home = x.pe.function_of(at)
            if home is None:
                continue
            body = x.body(home[0])
            k = [n for n, i in enumerate(body) if i.address - x.base == at]
            if not k or mnemonic(body[k[0]]) != "mov":
                continue                                     # not an instruction of this function
            src = _REGS.get(body[k[0]].op_str.split(", ")[-1], (None,))[0]
            for i in reversed(body[:k[0]]):                  # back to what last wrote the register
                if mnemonic(i) in ("cmp", "test") or _REGS.get(i.op_str.split(",")[0], (None,))[0] != src:
                    continue
                lm = re.fullmatch(rf"\w+, \[rip ([+-]) ({HEX})\]", i.op_str)
                if mnemonic(i) == "lea" and lm:
                    hook = i.address - x.base + i.size + int(lm.group(2), 16) * (-1 if lm.group(1) == "-" else 1)
                    head = [f"{mnemonic(j)} {j.op_str}".strip()
                            for j in x.md.disasm(x.pe.read(hook, 6), x.base + hook)]
                    if head[:2] == ["mov eax, 1", "ret"]:
                        out.add((home[0], hook))
                break
    return out


# -- the function table -------------------------------------------------------------------------


def derive(x: Exe) -> Dict[str, List[int]]:
    """Every role of the function table, found again on this build."""
    d: Dict[str, List[int]] = {}
    fetch = {h["c_type"]: h for h in x.helpers["helpers"] if h["kind"] == "fetch"}
    pushes = [int(h["helper"], 16) for h in x.helpers["helpers"]
              if h["kind"] == "push" and h.get("through_calls")]
    H = lambda a: int(a, 16)  # noqa: E731

    # type checks and conversions: the classified fetchers name them
    ct = _one([H(fetch[c]["check"]) for c in ("bool", "int32", "float")], "luaL_checktype")
    assert x.hr.find_checktype(ct) is not None
    x.hr.type_check(ct, ("imm", 1))     # learns the type-error function, as the classifier does
    d["`luaL_checktype`"] = [ct]
    d["`lua_type`"] = [_one([t for t in x.callees(ct) if x.se.is_api(t)], "lua_type")]
    te = _one([H(a) for a in x.helpers["type_error"]], "type-error function")
    assert x.se.raises(te) and te in x.callees(ct)
    d["type-error function (never returns)"] = [te]
    d["`lua_toboolean`"] = [H(fetch["bool"]["convert"])]
    assert x.se.is_api(d["`lua_toboolean`"][0])
    d["`lua_tointeger` (int32 in eax)"] = [H(fetch["int32"]["convert"])]
    assert x.hr.returns(d["`lua_tointeger` (int32 in eax)"][0]) == ("int32", "rax")
    tonumber = H(fetch["float"]["convert"])
    assert x.hr.returns(tonumber) == ("float", "xmm0")
    d["`lua_tonumber` (float in xmm0)"] = [tonumber]
    core = _one(x.tails(tonumber), "number core")
    assert x.hr.returns(core) == ("float", "xmm0")
    d["number core (slot to float)"] = [core]
    sc = H(fetch["const char*"]["check"])
    assert x.hr.type_check(sc, None) is not None
    d['string check (reports "string")'] = [sc]
    entry = H(fetch["const char*"]["convert"])
    assert x.se.is_api(entry)
    d["`lua_tolstring` (entry)"] = [entry]
    tcore = _one(x.tails(entry), "lua_tolstring core")
    assert x.hr.returns(tcore)[0] == "pointer"
    d["`lua_tolstring` core"] = [tcore]

    # the struct fetch: its pair filler, the table reader behind it, lua_gettable, the record lookup
    sf = H(fetch["void*"]["helper"])
    filler = x.callees(sf)[0]
    x.find(filler, r"and dword ptr \[rcx\], 0", r"and dword ptr \[rcx \+ 4\], 0", gap=1)
    d["struct pair filler (struct fetch)"] = [filler]
    reader = x.callees(filler)[0]
    assert x.se.effect(reader, "rdx") == frozenset({-1})
    gettable = _one([x.chase(t) for t in x.callees(reader)
                     if x.se.is_api(x.chase(t)) and x.table_access(x.chase(t))], "lua_gettable")
    assert x.se.effect(gettable, "rcx", DEPTH, True) == frozenset({0})
    d["`lua_gettable`"] = [gettable]
    lookup = x.callees(x.callees(sf)[1])[0]
    x.find(lookup, r"sar eax, 1", r"movsxd (\w+), eax", r"lea (\w+), \[<1> \+ <1>\*4\]",
           r"mov \w+, dword ptr \[\w+ \+ <2>\*8 \+ 4\]")        # records of 5 * 8 bytes, key at +4
    d["record lookup (binary search, 40-byte records)"] = [lookup]

    # the object pushes: the guard, lua_getfield, and the string path behind it
    under = {x.chase(t) for p in pushes for t in x.callees(p)}
    d["guard constructor"] = [_one([t for t in under if x.se.is_guard_ctor(t)], "guard constructor")]
    d["guard destructor"] = [_one([t for t in under if x.se.is_guard_dtor(t)], "guard destructor")]
    getfield = _one([t for t in under if x.se.is_api(t) and x.table_access(t)
                     and x.se.effect(t, "rcx", DEPTH, True) == frozenset({1})], "lua_getfield")
    assert len(x.table_access(getfield)) == len(x.table_access(gettable)) == 1
    d["`lua_getfield`"] = [getfield]
    pushstring = _one([t for t in x.callees(getfield) if x.se.effect(t) == frozenset({1})],
                      "lua_pushstring")
    d["`lua_pushstring`"] = [pushstring]
    pls = _one(x.tails(pushstring), "lua_pushlstring")
    assert x.se.effect(pls) == frozenset({1})
    d["`lua_pushlstring`"] = [pls]
    assert len(x.calls(pls)) == 1
    wrapper = _one(x.callees(pls), "string interning (wrapper)")
    x.find(wrapper, r"xor r8d, r8d")                              # no string object yet
    d["string interning (wrapper)"] = [wrapper]
    intern = _one(x.callees(wrapper), "string interning")
    d["string interning"] = [intern]
    under = x.callees(intern)
    creator = _one([t for t in under if "mov r8d, 0x1c" in x.lines(t)], "string creator")
    d["string creator"] = [creator]
    gcrun = _one([t for t in under if any(re.fullmatch(r"mov rax, qword ptr \[\w+ \+ 0x128\]", ln)
                                          for ln in x.lines(t))], "GC run")
    d["GC run (consults the hook)"] = [gcrun]
    growth = _one([t for t in under if any(re.fullmatch(r"jmp qword ptr \[\w+\]", ln) for ln in x.lines(t))],
                  "string table growth")
    d["string table growth"] = [growth]
    assert set(under) == {creator, gcrun, growth}
    alloc = x.callees(creator)[0]
    d["object allocator"] = [alloc]
    trigger = _one([t for t in x.callees(alloc)
                    if any(re.fullmatch(r"cmp byte ptr \[\w+ \+ 0x120\], 0", ln) for ln in x.lines(t))],
                   "GC trigger")
    d["GC trigger"] = [trigger]
    assert gcrun in x.callees(alloc)                              # a failed allocation runs it too
    d["GC step"] = [_one(set(x.callees(trigger)) & set(x.callees(gcrun)), "GC step")]

    # errors: the one store of the error status
    stores = _status_stores(x)
    assert len(stores) == 1, [hex(a) for a in stores]
    throw = x.pe.function_of(stores[0])[0]
    d["`luaD_throw`"] = [throw]
    report = _one(x.tails(throw), "panic report")
    assert x.se.raises(report) and x.se.raises(throw)
    d["panic report (ends in `int3`)"] = [report]

    # building the state: the one store of a `mov eax, 1; ret` hook, its caller, the thunk to
    # that, and the game's creator
    installers = _hook_installers(x)
    assert len(installers) == 1, installers
    (init, hook), = installers
    d["GC initialiser"] = [init]
    d["the GC initialiser's hook (returns 1)"] = [hook]
    ctor = _one([x.pe.function_of(s)[0] for s in x.sites.get(init, [])], "state constructor")
    d["state constructor"] = [ctor]
    thunk = _one(_jumps_to(x, ctor), "state constructor (thunk)")
    assert x.se.thunk(thunk) == ctor and x.pe.function_of(thunk) is None
    d["state constructor (thunk)"] = [thunk]
    creator_fn = _one([x.pe.function_of(s)[0] for s in x.sites.get(thunk, [])], "the game's state creator")
    d["the game's state creator"] = [creator_fn]
    d["settings defaults"] = [x.callees(creator_fn)[0]]

    # the handlers' argument check
    argcheck = _one([H(a) for a in x.classes["stats"]["bindings"]["arg_check_helpers"]], "argument check")
    assert x.se.is_guard_ctor(argcheck)
    d["argument check (builds the handler's guard)"] = [argcheck]

    # calls: the routine and its three loops, the protected runner (checked by what they do)
    rows = _rows(x)
    routine = rows["call routine"][0]
    x.find(routine, r"mov (\w+), dword ptr \[\w+ \+ 0x1c8\]", r"test <1>, <1>", r"jne " + HEX, gap=2)
    x.find(routine, r"cmp \w+, 1", r"jne " + HEX, r"mov rcx, \w+", r"call " + HEX)
    x.find(routine, r"cmp \w+, 2", r"jne " + HEX, r"mov rcx, \w+", r"call " + HEX)
    at = [i for i, ln in enumerate(x.lines(routine)) if re.fullmatch(r"mov \w+, dword ptr \[\w+ \+ 0x1c8\]", ln)]
    assert len(at) == 1
    loops = [x.target(i) for i in x.body(routine)[at[0]:at[0] + 16] if mnemonic(i) == "call"]
    assert len(loops) == 3 and all(x.pe.function_of(t)[0] == t for t in loops)
    d["interpreter loops 0, 1 and 2"] = loops
    d["call routine"] = [routine]
    runner = rows["protected runner"][0]
    x.find(runner, r"inc dword ptr \[rcx \+ 0x90\]", r"call (r\w+)", r"dec dword ptr \[\w+ \+ 0x90\]", gap=6)
    d["protected runner"] = [runner]
    return d


def test_function_table(exe):
    """Every role in the table, found again on this build, at the document's address."""
    rows = _rows(exe)
    found = derive(exe)
    assert set(found) == set(rows)
    wrong = {role: ([hex(a) for a in found[role]], [hex(a) for a in rows[role]])
             for role in rows if found[role] != rows[role]}
    assert not wrong, wrong


def test_table_access_can_run_code(exe):
    """The premise's reason: each VM table access reaches the call routine within three calls."""
    x, r = exe, _rows(exe)
    for api in (r["`lua_gettable`"][0], r["`lua_getfield`"][0]):
        start = _one(x.table_access(api), "table access")
        seen, frontier = {start}, [start]
        for _ in range(3):
            frontier = [t for f in frontier for t in map(x.chase, x.callees(f)) if t not in seen]
            seen.update(frontier)
        assert r["call routine"][0] in seen, hex(api)


# -- the offsets in the tables, and what the prose says the functions do -------------------------


def test_lua_state(exe):
    x, r = exe, _rows(exe)
    pls, routine, throw = r["`lua_pushlstring`"][0], r["call routine"][0], r["`luaD_throw`"][0]
    seen = set()
    x.find(pls, r"mov (\w+), qword ptr \[\w+ \+ 0x10\]", r"add <1>, 0x1b0", gap=2)
    x.find(r["object allocator"][0], r"mov \w+, qword ptr \[rcx \+ 0x10\]")
    seen.add(0x10)
    x.find(pls, r"add (\w+), 0x10", r"mov qword ptr \[\w+ \+ 0x48\], <1>")
    seen.add(0x48)
    x.find(r["guard constructor"][0], r"mov (\w+), qword ptr \[(\w+) \+ 0x48\]",
           r"sub <1>, qword ptr \[<2> \+ 0x50\]", r"sar <1>, 4")
    seen.add(0x50)
    # the call routine: the function below its arguments, room for n slots, the slot index
    x.find(routine, r"mov (\w+), qword ptr \[\w+ \+ 0x48\]", r"lea (\w+), \[\w+ \+ 1\]", r"shl <2>, 4",
           r"mov (\w+), <1>", r"sub <3>, <2>")
    x.find(routine, r"add (\w+), qword ptr \[rcx \+ 0x48\]", r"cmp <1>, qword ptr \[rcx \+ 0x58\]",
           r"jbe " + HEX)
    seen.add(0x58)
    x.find(routine, r"sub (\w+), qword ptr \[\w+ \+ 0x60\]", r"sar <1>, 4")
    x.find(routine, r"shl (\w+), 4", r"add <1>, qword ptr \[\w+ \+ 0x60\]")
    seen.add(0x60)
    # +0x90: the runner counts itself in it; luaD_throw tests it after a leaf that leaves eax alone
    runner = r["protected runner"][0]
    g = x.find(runner, r"mov (\w+), r9d", r"mov (\w+), r8", r"mov (\w+), rdx")
    x.find(runner, r"xor r9d, r9d", rf"mov r8d, {g[0]}", rf"mov rdx, {g[1]}", rf"call {g[2]}")
    lines = x.lines(runner)
    upto = lines.index(f"call {g[2]}")
    assert not any(re.match(r"\w+ (rcx|ecx|cx|cl),", ln) for ln in lines[:upto])   # rcx is still L
    ok = x.find(runner, r"dec dword ptr \[\w+ \+ 0x90\]", r"mov eax, (\w+)")[0]
    x.find(runner, rf"xor {ok}, {ok}")                           # it returns 0
    x.find(throw, r"mov eax, dword ptr \[rcx \+ 0x90\]", r"call " + HEX,
           r"mov dword ptr \[\w+ \+ 0xbc\], 0xfffffe0c", r"test eax, eax", r"jne " + HEX, gap=3)
    leaf = x.callees(throw)[0]
    assert x.pe.function_of(leaf) is None
    assert not any(re.search(r"\b(rax|eax|ax|al|ah)\b", ln) for ln in x.lines(leaf))
    thrower = _hx(x.find(throw, r"call (" + HEX + ")", r"int3")[0], x)
    imp = next(x.mdd.disasm(x.pe.read(thrower, 6), x.base + thrower))
    assert mnemonic(imp) == "jmp" and imp.operands[0].mem.base == X86_REG_RIP
    assert x.pe.cstr(x.pe.u64(thrower + imp.size + imp.operands[0].mem.disp) + 2) == "_CxxThrowException"
    seen.add(0x90)
    # +0x94: both paths count the call, and past 0x80 call a raiser; the C call counts back down
    assert sum(bool(re.fullmatch(r"mov dword ptr \[\w+ \+ 0x94\], \w+", ln)) for ln in x.lines(routine)) == 2
    g = x.find(routine, r"mov (\w+), 0x80", r"inc (\w+)", r"mov dword ptr \[\w+ \+ 0x94\], <2>",
               r"cmp <2>, <1>", r"jle " + HEX, r"lea rdx, \[rip \+ " + HEX + r"\]", r"mov rcx, \w+",
               r"call (" + HEX + ")", gap=3)
    assert x.se.raises(_hx(g[2], x))
    x.find(routine, r"call (r\w+)", r"dec dword ptr \[\w+ \+ 0x94\]")
    seen.add(0x94)
    assert [x.pe.function_of(a)[0] for a in _status_stores(x)] == [throw]
    seen.add(0xBC)
    assert seen == _offsets("The Lua state", "Offset")


def test_call_routine_tags(exe):
    """Tag 9 runs an interpreter loop, tag 10 calls `[closure + 0x10](L)`."""
    x = exe
    routine = _rows(x)["call routine"][0]
    g = x.find(routine, r"and (\w+), 0xf", r"sub <1>, 9", r"je (" + HEX + ")", r"cmp <1>, 1", r"je (" + HEX + ")")
    t9, t10 = x.reach(routine, _hx(g[1], x)), x.reach(routine, _hx(g[2], x))
    only9 = [ln for a, ln in t9.items() if a not in t10]
    only10 = [ln for a, ln in t10.items() if a not in t9]
    loop, c_call = r"mov \w+, dword ptr \[\w+ \+ 0x1c8\]", r"call r\w+"
    assert any(re.fullmatch(loop, ln) for ln in only9) and not any(re.fullmatch(loop, ln) for ln in t10.values())
    assert any(re.fullmatch(c_call, ln) for ln in only10) and not any(re.fullmatch(c_call, ln) for ln in only9)
    x.find(routine, r"mov (\w+), qword ptr \[\w+ \+ 8\]", r"mov <1>, qword ptr \[<1> \+ 0x10\]",
           r"mov rcx, \w+", r"call <1>", gap=10)


def test_global_state(exe):
    x, r = exe, _rows(exe)
    seen = set()
    x.find(r["string table growth"][0], r"mov (\w+), qword ptr \[\w+ \+ 0x10\]", r"xor r9d, r9d",
           r"mov rcx, qword ptr \[<1> \+ 8\]", r"jmp qword ptr \[<1>\]", gap=8)
    seen |= {0x00, 0x08}
    x.find(r["object allocator"][0], r"movsxd rax, dword ptr \[\w+ \+ 0x10\]", r"shl (\w+), 8",
           r"or <1>, \w+", r"shl <1>, 2", r"or <1>, rax", r"mov qword ptr \[\w+\], <1>", gap=2)
    seen.add(0x10)
    x.find(r["object allocator"][0], r"lea rcx, \[\w+ \+ 0x58\]", r"call " + HEX, gap=3)
    seen.add(0x58)
    x.find(r["`lua_pushlstring`"][0], r"add rcx, 0x1b0")
    seen.add(0x1B0)
    x.find(r["call routine"][0], r"mov \w+, dword ptr \[\w+ \+ 0x1c8\]")
    seen.add(0x1C8)
    x.find(r["`luaD_throw`"][0], r"mov (\w+), qword ptr \[\w+ \+ 0x588\]", r"test <1>, <1>",
           r"je " + HEX, r"mov rcx, \w+", r"call <1>")
    seen.add(0x588)
    report = r["panic report (ends in `int3`)"][0]
    out = x.find(report, r"mov (\w+), qword ptr \[\w+ \+ 0x5a0\]")[0]
    g = x.find(report, r"or edx, 0xffffffff", r"mov \w+, rcx", r"call (" + HEX + ")")
    assert _hx(g[0], x) == r["`lua_tolstring` (entry)"][0]          # the message, lua_tolstring(L, -1)
    x.find(report, r"call " + HEX, r"mov (\w+), rax", r"mov r8, <1>", rf"call {out}", gap=12)
    x.find(report, r"lea rdx, \[rip \+ " + HEX + r"\]", rf"call {out}", gap=6)
    seen.add(0x5A0)
    assert seen == _offsets("The global state", "Offset")


def test_settings_and_the_games_state(exe):
    """The state constructor copies the settings; the game's creator keeps the hook and the loop."""
    x, r = exe, _rows(exe)
    ctor, creator, defaults = r["state constructor"][0], r["the game's state creator"][0], r["settings defaults"][0]
    x.find(ctor, r"mov (\w+), qword ptr \[(\w+) \+ 0x10\]", r"mov (\w+), qword ptr \[<2> \+ 8\]",
           r"mov qword ptr \[\w+\], <3>", r"mov qword ptr \[\w+ \+ 8\], <1>", gap=3)
    x.find(ctor, r"mov (\w+), qword ptr \[\w+ \+ 0x18\]", r"mov qword ptr \[\w+ \+ 0x588\], <1>", gap=2)
    x.find(ctor, r"mov (\w+), qword ptr \[\w+ \+ 0x20\]", r"mov qword ptr \[\w+ \+ 0x5a0\], <1>", gap=2)
    x.find(ctor, r"mov (\w+), dword ptr \[\w+ \+ 0x80\]", r"mov dword ptr \[\w+ \+ 0x1c8\], <1>", gap=2)
    x.find(ctor, r"mov (\w+), qword ptr \[\w+ \+ 0x78\]",
           r"mov qword ptr \[\w+ \+ 0x180\], <1>", gap=2)         # global +0x180: GC state +0x128
    # the GC initialiser gets the main state: the one the constructor returns
    lines = x.lines(ctor)
    at = [i for i, ins in enumerate(x.body(ctor))
          if mnemonic(ins) == "call" and x.target(ins) == r["GC initialiser"][0]]
    assert len(at) == 1
    passed = re.fullmatch(r"mov rdx, (\w+)", lines[at[0] - 1]).group(1)
    assert f"mov rax, {passed}" in lines[at[0]:]
    # the defaults: a null hook and loop 0, from one zeroed register
    dl = x.lines(defaults)
    zero = [i for i, ln in enumerate(dl) if re.fullmatch(r"xor (\w+), \1", ln)]
    assert len(zero) == 1
    r32 = re.fullmatch(r"xor (\w+), \1", dl[zero[0]]).group(1)
    r64 = {"eax": "rax", "ecx": "rcx", "edx": "rdx", "r8d": "r8", "r9d": "r9", "r10d": "r10", "r11d": "r11"}[r32]
    assert f"mov qword ptr [rcx + 0x78], {r64}" in dl and f"mov dword ptr [rcx + 0x80], {r32}" in dl
    assert not any(re.match(rf"\w+ ({r64}|{r32}),", ln) for ln in dl[zero[0] + 1:])
    # the creator: one block, given to the defaults and then to the thunk; nothing else touches the
    # hook (+0x78, 8 bytes) or the loop (+0x80, 4 bytes)
    cl = x.lines(creator)
    g = x.find(creator, r"lea rcx, \[rbp - (" + HEX + r")\]", r"call (" + HEX + ")")
    assert _hx(g[1], x) == defaults == x.callees(creator)[0]
    x.find(creator, rf"lea rcx, \[rbp - {g[0]}\]", rf"call {x.base + r['state constructor (thunk)'][0]:#x}", gap=1)
    block = -int(g[0], 16)
    rbp = [((1 if m.group(1) == "+" else -1) * int(m.group(2), 16), ln)
           for ln in cl for m in [re.search(r"\[rbp ([+-]) (" + HEX + r")\]", ln)] if m]
    inside = [ln for d, ln in rbp if ln.startswith("lea") and 0 <= d - block < 0x90]
    assert inside == [f"lea rcx, [rbp - {g[0]}]"] * 2, inside        # its address goes nowhere else
    size = {"byte": 1, "word": 2, "dword": 4, "qword": 8, "xmmword": 16}
    for d, ln in rbp:
        m = re.fullmatch(r"\w+ (\w+) ptr \[rbp [+-] " + HEX + r"\], .*", ln)
        if m:
            at = d - block
            for field, width in ((0x78, 8), (0x80, 4)):
                assert not (at < field + width and field < at + size[m.group(1)]), ln
    x.find(creator, r"call " + HEX, r"mov (\w+), rax", r"mov rcx, qword ptr \[rax \+ 0x10\]",
           r"lea rax, \[rip \+ " + HEX + r"\]", r"mov qword ptr \[rcx \+ 0x588\], rax")


def test_gc_state(exe):
    x, r = exe, _rows(exe)
    init, trigger, gcrun = r["GC initialiser"][0], r["GC trigger"][0], r["GC run (consults the hook)"][0]
    seen = set()
    x.find(init, r"mov (\w+), rdx", r"mov qword ptr \[\w+ \+ 0x50\], <1>", gap=30)
    for fn in (trigger, gcrun):
        x.find(fn, r"mov rcx, qword ptr \[rcx \+ 0x50\]", r"call rax")
    seen.add(0x50)
    x.find(trigger, r"cmp byte ptr \[rcx \+ 0x120\], 0", r"jne " + HEX)
    x.find(init, r"mov byte ptr \[\w+ \+ 0x120\], 1")
    seen.add(0x120)
    for fn in (trigger, gcrun):
        x.find(fn, r"mov rax, qword ptr \[rcx \+ 0x128\]", r"test rax, rax", gap=3)
        x.find(fn, r"call rax", r"test eax, eax")
    x.find(init, r"lea rax, \[rip - " + HEX + r"\]", r"mov qword ptr \[\w+ \+ 0x128\], rax", gap=3)
    seen.add(0x128)
    x.find(gcrun, r"mov dword ptr \[\w+ \+ 4\], 0x80000000", r"call " + HEX)
    assert seen == _offsets("The global state", "GC state offset")


def test_strings(exe):
    x, r = exe, _rows(exe)
    creator, intern, growth = r["string creator"][0], r["string interning"][0], r["string table growth"][0]
    seen = set()
    x.find(r["object allocator"][0], r"mov qword ptr \[rcx\], \w+")
    x.find(creator, r"mov r8d, 0x1c", r"call " + HEX, gap=2)
    seen.add(0x00)
    x.find(creator, r"mov qword ptr \[rax \+ 8\], \w+")
    x.find(intern, r"mov rax, qword ptr \[\w+ \+ 8\]", r"movabs rcx, 0x3fffffffffffffff", r"and rax, rcx")
    seen.add(0x08)
    x.find(creator, r"mov dword ptr \[rax \+ 0x10\], \w+")
    x.find(intern, r"cmp dword ptr \[\w+ \+ 0x10\], \w+")
    seen.add(0x10)
    x.find(creator, r"lea rcx, \[rax \+ 0x14\]")
    x.find(creator, r"mov byte ptr \[\w+ \+ \w+ \+ 0x14\], 0")
    x.find(intern, r"mov al, byte ptr \[\w+ \+ \w+ \+ 0x14\]")
    x.find(r["`lua_tolstring` core"][0], r"lea rax, \[\w+ \+ 0x14\]")
    seen.add(0x14)
    assert seen == _offsets("Objects and strings", "String offset")
    seen = set()
    x.find(intern, r"mov \w+, qword ptr \[rcx\]")
    x.find(intern, r"mov (\w+), qword ptr \[\w+ \+ \w+\*8\]", r"test <1>, <1>")
    x.find(growth, r"mov qword ptr \[\w+\], rax")
    seen.add(0x00)
    x.find(intern, r"inc dword ptr \[\w+ \+ 8\]")
    seen.add(0x08)
    x.find(intern, r"mov (\w+), dword ptr \[\w+ \+ 0xc\]", r"mov (\w+), dword ptr \[\w+ \+ 8\]",
           r"inc <1>", r"shr <1>, 1", r"inc <2>", r"cmp <2>, <1>", r"ja " + HEX)
    x.find(growth, r"lea eax, \[\w+ - 1\]", r"mov dword ptr \[\w+ \+ 0xc\], eax", gap=1)
    x.find(growth, r"lea \w+, \[(\w+) \+ \1\]")                     # the new size: twice the old
    seen.add(0x0C)
    assert seen == _offsets("Objects and strings", "String table offset")
    # a lookup probes linearly: the next index is (index + 1) AND mask
    x.find(intern, r"inc (\w+)", r"mov \w+, <1>", r"and \w+, \w+", r"mov \w+, qword ptr \[\w+ \+ \w+\*8\]")
    # interning grows the table only after the GC run
    calls = x.callees(intern)
    assert calls.index(r["GC run (consults the hook)"][0]) < calls.index(growth)


def test_guard_frame(exe):
    x, r = exe, _rows(exe)
    ctor, dtor = r["guard constructor"][0], r["guard destructor"][0]
    assert x.se.is_guard_ctor(ctor) and x.se.is_guard_dtor(dtor)
    x.find(ctor, r"sar \w+, 4", r"mov dword ptr \[rcx\], \w+")
    x.find(ctor, r"sub (\w+), r8d", r"add <1>, r9d", r"mov dword ptr \[\w+ \+ 4\], <1>")
    x.find(ctor, r"mov qword ptr \[rcx \+ 8\], rdx")
    x.find(dtor, r"mov (\w+), qword ptr \[rcx \+ 8\]", r"cmp dword ptr \[<1> \+ 0xbc\], 0xfffffe0c", gap=1)
    x.find(dtor, r"and dword ptr \[rax\], 0", r"add rax, 0x10")    # a nil pushed
    assert _offsets("The stack guard", "Frame offset") == {0, 4, 8}


# -- the string hash ----------------------------------------------------------------------------


_REGS: Dict[str, tuple] = {}
for _full, (_d, _w, _b) in {"rax": ("eax", "ax", "al"), "rbx": ("ebx", "bx", "bl"), "rcx": ("ecx", "cx", "cl"),
                            "rdx": ("edx", "dx", "dl"), "rsi": ("esi", "si", "sil"), "rdi": ("edi", "di", "dil"),
                            "rbp": ("ebp", "bp", "bpl"), "rsp": ("esp", "sp", "spl")}.items():
    _REGS.update({_full: (_full, 8), _d: (_full, 4), _w: (_full, 2), _b: (_full, 1)})
for _n in range(8, 16):
    _REGS.update({f"r{_n}": (f"r{_n}", 8), f"r{_n}d": (f"r{_n}", 4), f"r{_n}w": (f"r{_n}", 2),
                  f"r{_n}b": (f"r{_n}", 1)})
_JCC = {"je": lambda z, c: z, "jne": lambda z, c: not z, "ja": lambda z, c: not z and not c,
        "jbe": lambda z, c: z or c, "jae": lambda z, c: not c, "jb": lambda z, c: c}


class Emu:
    """Just enough x86-64 to run lua_pushlstring up to its first call: moves, integer arithmetic,
    shifts, rotates, compares and branches, on registers and memory. An instruction it does not
    know, memory it was not given, or a branch on flags it does not keep stops it with an error."""

    L, G, STR, STACK = 0x10000, 0x20000, 0x30000, 0x80000

    def __init__(self, x: Exe, fn: int, text: bytes):
        self.x, self.pc = x, fn
        self.reg = {full: 0 for full, size in _REGS.values() if size == 8}
        self.reg.update(rcx=self.L, rdx=self.STR, r8=len(text), rsp=self.STACK)
        self.mem: Dict[int, int] = {}
        self.flags = None                            # (zero, carry) from the last instruction that sets them
        self.store(self.L + 0x10, 8, self.G)
        for i, ch in enumerate(text):
            self.mem[self.STR + i] = ch
        for a in range(self.STACK - 0x200, self.STACK + 0x80):
            self.mem.setdefault(a, 0)

    def load(self, a: int, n: int) -> int:
        assert all(a + i in self.mem for i in range(n)), f"a read of memory not given: {a:#x}"
        return int.from_bytes(bytes(self.mem[a + i] for i in range(n)), "little")

    def store(self, a: int, n: int, v: int) -> None:
        for i, ch in enumerate((v & ((1 << 8 * n) - 1)).to_bytes(n, "little")):
            self.mem[a + i] = ch

    def addr(self, insn, op) -> int:
        m = op.mem
        assert m.base != X86_REG_RIP, insn.op_str
        a = self.reg[_REGS[insn.reg_name(m.base)][0]] if m.base else 0
        if m.index:
            a += self.reg[_REGS[insn.reg_name(m.index)][0]] * m.scale
        return (a + m.disp) & ((1 << 64) - 1)

    def get(self, insn, op) -> int:
        if op.type == X86_OP_REG:
            full, size = _REGS[insn.reg_name(op.reg)]
            return self.reg[full] & ((1 << 8 * size) - 1)
        if op.type == X86_OP_IMM:
            return op.imm & ((1 << 8 * op.size) - 1)
        assert op.type == X86_OP_MEM
        return self.load(self.addr(insn, op), op.size)

    def put(self, insn, op, v: int) -> None:
        if op.type == X86_OP_MEM:
            self.store(self.addr(insn, op), op.size, v)
            return
        full, size = _REGS[insn.reg_name(op.reg)]
        if size >= 4:                                # a 32-bit write clears the upper half
            self.reg[full] = v & ((1 << 8 * size) - 1)
        else:
            mask = (1 << 8 * size) - 1
            self.reg[full] = (self.reg[full] & ~mask) | (v & mask)

    def run(self) -> int:
        """The hash lua_pushlstring passes to string interning (its fifth argument, [rsp + 0x20])."""
        for _ in range(4000):
            insn = next(self.x.mdd.disasm(self.x.pe.read(self.pc, 16), self.x.base + self.pc))
            m = mnemonic(insn)
            if m == "call":
                return self.load(self.reg["rsp"] + 0x20, 4)
            self.pc = self.step(insn, m)
        raise AssertionError("no call")

    def step(self, insn, m: str) -> int:
        ops, nxt = insn.operands, self.pc + insn.size
        size = ops[0].size if ops else 0
        mask = (1 << 8 * size) - 1
        if m in ("mov", "movzx", "movabs"):
            self.put(insn, ops[0], self.get(insn, ops[1]))
        elif m == "lea":
            self.put(insn, ops[0], self.addr(insn, ops[1]))
        elif m in ("add", "sub", "cmp", "xor", "and", "or", "test"):
            a, b = self.get(insn, ops[0]), self.get(insn, ops[1]) & mask
            v = {"add": a + b, "sub": a - b, "cmp": a - b, "xor": a ^ b, "and": a & b, "or": a | b,
                 "test": a & b}[m]
            carry = (v > mask) if m == "add" else (a < b) if m in ("sub", "cmp") else False
            self.flags = ((v & mask) == 0, carry)
            if m not in ("cmp", "test"):
                self.put(insn, ops[0], v & mask)
        elif m in ("inc", "dec"):
            v = (self.get(insn, ops[0]) + (1 if m == "inc" else -1)) & mask
            self.flags = (v == 0, self.flags[1] if self.flags else None)   # the carry is kept
            self.put(insn, ops[0], v)
        elif m in ("rol", "ror", "shl", "shr"):
            a, bits = self.get(insn, ops[0]), 8 * size
            n = self.get(insn, ops[1]) & (63 if bits == 64 else 31)
            if m == "rol":
                v = ((a << n) | (a >> (bits - n))) & mask if n % bits else a
            elif m == "ror":
                v = ((a >> n) | (a << (bits - n))) & mask if n % bits else a
            else:
                v = (a << n) & mask if m == "shl" else a >> n
            self.flags = None
            self.put(insn, ops[0], v)
        elif m in ("cmovae", "cmovb", "cmova", "cmovbe", "cmove", "cmovne"):
            assert self.flags is not None and self.flags[1] is not None, insn.op_str
            take = _JCC["j" + m[4:]](*self.flags)
            self.put(insn, ops[0], self.get(insn, ops[1 if take else 0]))
        elif m == "push":
            self.reg["rsp"] -= 8
            self.store(self.reg["rsp"], 8, self.get(insn, ops[0]))
        elif m == "jmp":
            t = self.x.target(insn)
            assert t is not None, insn.op_str
            return t
        elif m in _JCC:
            assert self.flags is not None and self.flags[1] is not None, f"{m} on flags not kept"
            return self.x.target(insn) if _JCC[m](*self.flags) else nxt
        elif m != "nop":
            raise AssertionError(f"the emulator does not run `{m} {insn.op_str}`")
        return nxt


def _rot(v: int, n: int) -> int:
    return ((v << n) | (v >> (32 - n))) & M32


def _mix(a: int, b: int, c: int):
    """lookup3's mix (Bob Jenkins, public domain)."""
    a = (a - c) & M32; a ^= _rot(c, 4); c = (c + b) & M32         # noqa: E702
    b = (b - a) & M32; b ^= _rot(a, 6); a = (a + c) & M32         # noqa: E702
    c = (c - b) & M32; c ^= _rot(b, 8); b = (b + a) & M32         # noqa: E702
    a = (a - c) & M32; a ^= _rot(c, 16); c = (c + b) & M32        # noqa: E702
    b = (b - a) & M32; b ^= _rot(a, 19); a = (a + c) & M32        # noqa: E702
    c = (c - b) & M32; c ^= _rot(b, 4); b = (b + a) & M32         # noqa: E702
    return a, b, c


def _final(a: int, b: int, c: int):
    """lookup3's final."""
    c ^= b; c = (c - _rot(b, 14)) & M32                            # noqa: E702
    a ^= c; a = (a - _rot(c, 11)) & M32                            # noqa: E702
    b ^= a; b = (b - _rot(a, 25)) & M32                            # noqa: E702
    c ^= b; c = (c - _rot(b, 16)) & M32                            # noqa: E702
    a ^= c; a = (a - _rot(c, 4)) & M32                             # noqa: E702
    b ^= a; b = (b - _rot(a, 14)) & M32                            # noqa: E702
    c ^= b; c = (c - _rot(b, 24)) & M32                            # noqa: E702
    return a, b, c


def doc_hash(text: bytes) -> int:
    """The string hash as the document describes it, its seed and length cap read from it."""
    body = _section("The string hash", "###")
    seed = int(re.search(r"a = b = c = n \+ (0x[0-9A-F]+)", body).group(1), 16)
    cap = int(re.search(r"only the first (\d+) bytes are hashed", body).group(1))
    a = b = c = (len(text) + seed) & M32
    k = text[:cap]
    if not k:
        return c
    while len(k) > 12:
        a = (a + int.from_bytes(k[0:4], "little")) & M32
        b = (b + int.from_bytes(k[4:8], "little")) & M32
        c = (c + int.from_bytes(k[8:12], "little")) & M32
        a, b, c = _mix(a, b, c)
        k = k[12:]
    acc = [a, b, c]
    for i in range(0, len(k), 4):
        w = k[i:i + 4]
        v = int.from_bytes(w, "little") if len(w) == 4 else sum(ch << (24 - 8 * j) for j, ch in enumerate(w))
        acc[i // 4] = (acc[i // 4] + v) & M32
    return _final(*acc)[2]


def _texts():
    for n in range(65):
        yield bytes((i * 151 + n * 7 + 13) & 0xFF for i in range(n))
    for n in (1, 3, 5, 12, 13, 31, 32, 40):
        yield b"\xff" * n


def test_string_hash(exe):
    """The exe's own lua_pushlstring and the document's description give the same hash."""
    pls = _rows(exe)["`lua_pushlstring`"][0]
    for text in _texts():
        assert Emu(exe, pls, text).run() == doc_hash(text), (len(text), text[:8])


def test_tolstring_hashes_the_same_way(exe):
    """lua_tolstring's number path: the same seed, length cap and rotations as lua_pushlstring."""
    r = _rows(exe)

    def shape(fn):
        lines = exe.lines(fn)
        rot = sorted(int(m.group(2), 16) if m.group(1) == "rol" else 32 - int(m.group(2), 16)
                     for m in (re.fullmatch(r"(rol|ror) \w+, (0x[0-9a-f]+|\d+)", ln) for ln in lines) if m)
        seeds = [ln for ln in lines if re.fullmatch(r"lea \w+, \[\w+ \+ 0x6b6f7265\]", ln)]
        return rot, len(seeds), "mov eax, 0x1f" in lines

    a, b = shape(r["`lua_pushlstring`"][0]), shape(r["`lua_tolstring` core"][0])
    assert a == b and a[1] == 1 and a[2] and a[0]
