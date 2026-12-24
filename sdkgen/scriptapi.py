# SPDX-License-Identifier: MIT
"""The script classes and functions the game gives its Lua, as it registers them (roadmap 3.22).

`bindings.py` finds a script function by its handler: code that checks its arguments under a class's and a
function's name. This module asks the other side: the code that hands Lua those handlers. Two functions do, the
ones that set both `__classtype` and `__typeof` in a class's table:

    CLASS:   register(L, name, base, alias, functions)       an engine class; its table's metatable is its base's
    LIBRARY: register(L, name, functions)                    functions with no object (System, Faction, Math)

Two more register what is no class of functions; the function that finds a record by its name (LOOKUP) tells which they are:

    RECORDS: register(L, name, category*)                    `DBCombatBuff`: indexed by a record's name it gives that record of the category
    GLOBAL:  register(L, name, function)                     a function of its own name (LOOKUP is one)

`functions` is an array of `{name*, function*}` that ends in two nulls, which each caller builds on its stack from
constants; a category lies in a global of its own (database.json). So each caller is run on `emulate.Program` from its entry with every call it makes skipped, and what lies
in the registers and on the stack at a registrar's call is what the game registers there. A registration is handed the
Lua state, or an object whose table gives it: one made-up address stands for both, and for what a call returns.

CHECKS. Every call site of the four registrars is reached by such a run, or named (`unread`). `against` holds the
result to the handlers bindings.py found: a function one side lacks, or gives another handler, is named.
"""

from __future__ import annotations

import re
from typing import Dict, List, Mapping, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM

from . import diagnostics
from .database import leas
from .emulate import EmuError, Program
from .vtables import mnemonic

MARKS = ("__classtype", "__typeof")                  # what a registrar sets in a class's table
LOOKUP = "WBDBRecordLookup"                          # the script function that finds a record of a category by its name
STATE = 0x7F1000000000                               # made-up: the Lua state, or the object a registration asks for it
STEPS = 1 << 14
COOKIE = 8                                           # the one thing of memory a registration may read: the stack's cookie
MOST = 512                                           # more functions than any class has: an array without an end


class ScriptApiError(Exception):
    """The registrations are not laid out as this module reads them."""


def text_places(pe, text: str) -> Set[int]:
    """Where the text stands in the image, whole."""
    return set(diagnostics.texts(pe, re.compile(rb"(?<![\x20-\x7E])" + re.escape(text.encode("ascii")) + rb"(?=\0)")))


def users(pe, text: str) -> Set[int]:
    """The functions that take the text's address."""
    return {fn[0] for site, _t in leas(pe, text_places(pe, text)) if (fn := pe.function_of(site)) is not None}


def registrars(pe, hr) -> Tuple[int, int]:
    """(the function that registers a class, the one that registers a library). Both hand the array to one function
    that stores it, a library's registrar its own third argument (r8), a class's its fifth."""
    both = sorted(users(pe, MARKS[0]) & users(pe, MARKS[1]))
    third = {f: {to for _s, to, _t, regs in hr.walk(f).calls if isinstance(to, int) and regs.get("r8") == ("in", "r8")} for f in both}
    library = [f for f in both if any(third[f] - third[g] for g in both if g != f)]
    if len(both) != 2 or len(library) != 1:
        raise ScriptApiError(f"{len(both)} functions set {' and '.join(MARKS)}, {len(library)} of them a library's")
    return next(f for f in both if f != library[0]), library[0]


def others(pe, hr) -> Tuple[int, int]:
    """(the function that registers a category's records, the one that registers a global function): of the two that take LOOKUP's name, one has it
    registered as a global, the other gives it to each table of records."""
    named = {("addr", at) for at in text_places(pe, LOOKUP)}
    given = {(f, to) for f in users(pe, LOOKUP) for _s, to, _t, regs in hr.walk(f).calls
             if regs.get("rdx") in named and (v := regs.get("r8")) and v[0] == "addr" and pe.is_exec(v[1])}
    records = users(pe, LOOKUP) - {f for f, _to in given}
    if len(given) != 1 or len(records) != 1:
        raise ScriptApiError(f"{len(given)} functions register {LOOKUP}, {len(records)} give it to a table")
    return records.pop(), given.pop()[1]


class _Run(Program):
    """A registration, run with its calls skipped; `got`: (call site, registrar, its five arguments). A global that holds a category reads as its
    own address."""

    def __init__(self, pe, insns, home: Tuple[int, int], stops: Set[int], held: Set[int] = frozenset()):
        super().__init__(pe, None, insns, first=True)
        self.home, self.stops = home, stops
        for at in held:
            self.give(self.base + at, 8, self.base + at)
        self.got: List[Tuple[int, int, Tuple[Optional[int], ...]]] = []
        self.reg["rcx"] = STATE
        self.give(STATE, 8, STATE)                   # its table: calls through it are skipped, so any address does

    def _target(self, insn) -> Optional[int]:
        op = insn.operands[0]
        to = op.imm - self.base if op.type == X86_OP_IMM else None
        if to is not None and mnemonic(insn) == "jmp" and self.home[0] <= to < self.home[1]:
            return to
        if to in self.stops:
            self.got.append((insn.address - self.base, to, (*(self.reg[r] for r in ("rcx", "rdx", "r8", "r9")), self._fifth())))
        self.reg["rax"] = STATE
        return None

    def _fifth(self) -> Optional[int]:
        try:
            return self.load(self.reg["rsp"] + 0x20, 8)
        except EmuError:
            return None

    def functions(self, at: Optional[int]) -> Dict[str, int]:
        """The array of {name, function} pairs at `at`, up to its two nulls."""
        out: Dict[str, int] = {}
        for k in range(MOST):
            name, fn = self.load(at + 16 * k, 8), self.load(at + 16 * k + 8, 8)
            if not name and not fn:
                return out
            text = self.pe.cstr(name - self.base) if name else None
            if not text or not fn or not self.pe.is_exec(fn - self.base) or text in out:
                raise ScriptApiError(f"an entry of a class's functions that is none: {text!r}")
            out[text] = fn - self.base
        raise ScriptApiError("a class's functions have no end")


def read(reader, hr, held: Mapping[str, str]) -> Dict:
    """Every class and library the game registers: `classes` (name -> its base, alias, functions and where), `records` (name -> the category),
    `globals` (name -> the function), and the call sites no run reached. held: database.json's categories."""
    pe = reader.pe
    cls, lib = registrars(pe, hr)
    rec, glo = others(pe, hr)
    of = {int(at, 16): c for c, at in held.items()}
    sites = {s for r in (cls, lib, rec, glo) for s in reader.sites.get(r, ()) if pe.function_of(s) is not None}
    insns: Dict = {}
    out: Dict[str, Dict] = {}
    records: Dict[str, str] = {}
    functions: Dict[str, str] = {}
    met: Set[int] = set()
    for home in sorted({pe.function_of(s)[:2] for s in sites}):
        run = _Run(pe, insns, home, {cls, lib, rec, glo}, set(of))
        try:
            run.call(home[0], STEPS)
        except EmuError:
            pass                                     # what it met before is as it is; what it did not is `unread`
        for site, to, (state, name, third, fourth, fifth) in run.got:
            if site in met or state != STATE or len(run.assumed) > COOKIE:
                continue
            met.add(site)
            text = pe.cstr(name - run.base)
            if text and to in (rec, glo):
                where, what = (records, of.get(third - run.base)) if to == rec else (functions, f"{third - run.base:#x}" if pe.is_exec(third - run.base) else None)
                if what is None or where.setdefault(text, what) != what:
                    raise ScriptApiError(f"{text} is registered as nothing known, or twice")
                continue
            if not text or text in out:
                raise ScriptApiError(f"a class registered twice, or with no name: {text!r}")
            row = {"registered_at": f"{site:#x}", "base": None, "alias": None}
            if to == cls:
                row["base"], row["alias"] = pe.cstr(third - run.base) or None, pe.cstr(fourth - run.base) or None
            row["functions"] = {n: f"{f:#x}" for n, f in sorted(run.functions(fifth if to == cls else third).items())}
            out[text] = row
    return {"class_registrar": f"{cls:#x}", "library_registrar": f"{lib:#x}", "classes": dict(sorted(out.items())),
            "record_registrar": f"{rec:#x}", "records": dict(sorted(records.items())), "global_registrar": f"{glo:#x}", "globals": dict(sorted(functions.items())),
            "unread": [f"{s:#x}" for s in sorted(sites - met)]}


def against(api: Dict, bindings: List[Dict]) -> Dict[str, List[str]]:
    """Where the registered functions and the handlers bindings.py found differ, by `Class:Function`."""
    ours = {f"{b['class']}:{b['member']}": b["handler"] for b in bindings}
    game = {f"{c}:{n}": f for c, row in api["classes"].items() for n, f in row["functions"].items()}
    return {"only_registered": sorted(set(game) - set(ours)), "only_found": sorted(set(ours) - set(game)),
            "other_handler": sorted(n for n in set(ours) & set(game) if ours[n] != game[n])}
