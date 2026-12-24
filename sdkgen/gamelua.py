# SPDX-License-Identifier: MIT
"""The Lua inside the game, for code outside it (roadmap 3.22): what compiles a text, what runs it, what gives it C++ functions, and where the
game keeps its one Lua state.

The game's Lua is whole: `loadstring` and `pcall` are in the base library its scripts get, and at every start the game compiles a script of its
own from plain text. So a mod can hand the game's Lua a text and have it run, with every class and function of `scriptapi.py` at hand.

Everything is found from the names Lua itself gives its base library, rows of `{name*, function*}` in the image:

    LOAD       in `loadstring`'s function, the call that hands on the text: load(L, [L + 0x10] + options, text, size, name); 0 where it compiled
    CALL       in `pcall`'s function, the call for all its arguments but the first: call(L, arguments, results, error function); 0 where it ran
    REGISTER   what the base library's own rows are handed to: register(L, name or null, rows)

and from what the script handlers themselves use (lua_helpers.json) and the registrar of the script classes calls (scriptapi.py):

    GET FIELD  the registrar's call for a global: getfield(L, -10002, name) pushes it
    PUSH TEXT  what the registrar hands the class's name to that hands it on to the push of a text: pushstring(L, text)
    TO TEXT    what the handlers' own fetch of a text converts with: tolstring(L, index, length or null)
    PUSH OBJECT, PUSH RECORD, POP OBJECT     the handlers' most used ones; an object is taken off as a GameBase
    POP RECORD KEY   what the handlers' fetch of a record begins with: key(address, L) leaves the record's hash and its category's there
    PUSH FUNCTION    what REGISTER hands each row's function to: pushfunction(L, function, 0, name, 1)

THE HANDLE. An object of the game's is a userdata that holds a C++ object of one class, the same for all: its table, which the function that
pushes an object has stored in it, tells it from any other userdata (Lua's own files are some).

THE STATE. One function (the KEEPER) has the state made and hands it to the function that has the game's own script run; it stores it in its
object. Who made that object, and where it is kept, is read by running the game's own code on made-up objects (emulate.Program), each call
skipped but the one that matters: the object's maker returns a made-up address, the smart pointer's functions after it are run for real, and where
the address lies then is the member that keeps it; the function that calls all this stores the same object in a global. Each of these functions has
one caller, or the reader refuses.

    state = [[[global] + manager] + state]
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

from capstone.x86 import X86_OP_IMM

from . import diagnostics
from .database import leas
from .emulate import EmuError, Program
from .scriptapi import text_places
from .vtables import mnemonic

GLOBALS = -10002 & 0xFFFFFFFF                      # the index that stands for the table of the globals (Lua 5.1's LUA_GLOBALSINDEX)
THIS, MADE = 0x7F1000000000, 0x7F2000000000        # made-up: the object a function runs on, and the one it has made
ROOM = 1 << 16                                     # the made-up object's bytes: the game's own has 0x6DD8
STEPS = 1 << 14
NULL_PAGE = 0x10000
FOLLOWED = 6                                       # calls after the maker's that may move what it made into its place


class GameLuaError(Exception):
    """The game's Lua is not laid out as this module reads it."""


def one(what: str, those) -> int:
    """The one there is."""
    those = sorted(set(those))
    if len(those) != 1:
        raise GameLuaError(f"{len(those)} functions, not one: {what}")
    return those[0]


def rows(pe, name: str) -> List[Tuple[int, int]]:
    """[(where the row lies, its function)] of the rows {the name, a function} in the image's data."""
    out = []
    for at in text_places(pe, name):
        word = (pe.image_base + at).to_bytes(8, "little")
        for sec in pe.sections:
            raw = b"" if sec.executable else pe.section_raw(sec)
            k = raw.find(word)
            while k >= 0:
                fn = pe.ptr_rva(sec.rva + k + 8)
                if (sec.rva + k) % 8 == 0 and pe.is_exec(fn):
                    out.append((sec.rva + k, fn))
                k = raw.find(word, k + 1)
    return out


def first_row(pe, at: int) -> int:
    """The first of the rows that lie one after another up to this one."""
    while pe.is_exec(pe.ptr_rva(at - 8)) and (name := pe.ptr_rva(at - 16)) is not None and pe.cstr(name):
        at -= 16
    return at


class _Run(Program):
    """A function run on the made-up object THIS, whose every 8 bytes hold what `fill` gives for their offset. A call of `maker` returns MADE;
    after it `followed` calls are run for real; every other call is skipped and returns 1, for some are asked whether they succeeded. The run
    ends at a call of `stop`. What null leads to reads as 0: a global that only the running game fills is null on disk."""

    def __init__(self, pe, fill: Callable[[int], int], maker: Optional[int] = None, followed: int = 0, stop: Optional[int] = None):
        super().__init__(pe, None, None, first=True)
        self.fill, self.maker, self.followed, self.stop = fill, maker, followed, stop
        self.made, self.stopped = False, False
        self.reg["rcx"] = THIS
        for k in range(0, 0x100, 8):                # the new object: its table, its count of references, nothing else
            self.give(MADE + k, 8, 0)

    def _bytes(self, addr: int, size: int):
        if addr < NULL_PAGE:
            return [0] * size
        for k in range(addr & ~7, addr + size, 8):
            if THIS <= k < THIS + ROOM and all(k + i not in self.mem for i in range(8)):
                self.give(k, 8, self.fill(k - THIS))
        return super()._bytes(addr, size)

    def _target(self, insn) -> Optional[int]:
        op = insn.operands[0]
        to = op.imm - self.base if op.type == X86_OP_IMM else None
        if mnemonic(insn) == "jmp" and to is not None:
            return to
        if to is not None and to == self.stop:
            self.stopped = True
            raise EmuError("the end asked for")
        if to is not None and to == self.maker:
            self.made, self.reg["rax"] = True, MADE
            return None
        if self.made and self.followed > 0 and to is not None:
            self.followed -= 1
            return to
        self.reg["rax"] = 1
        return None

    def go(self, fn: int) -> "_Run":
        try:
            self.call(fn, STEPS)
        except EmuError:
            pass                                     # what it did before is as it is
        return self

    def holds(self, value: int, lo: int, hi: int) -> List[int]:
        """The places from lo to hi the run left the value at."""
        first = value.to_bytes(8, "little")
        return sorted(a for a in self.written if lo <= a < hi and all(self.written.get(a + i) == first[i] for i in range(8)))


class GameLua:
    def __init__(self, reader, hr):
        self.pe, self.reader, self.hr = reader.pe, reader, hr

    def through(self, fn: int) -> int:
        """The function a thunk (one jmp) leads to, or the function itself."""
        insn = next(self.reader.md.disasm(self.pe.read(fn, 16), self.pe.image_base + fn, 1), None)
        if insn is not None and mnemonic(insn) == "jmp" and insn.operands[0].type == X86_OP_IMM:
            return insn.operands[0].imm - self.pe.image_base
        return fn

    def calls(self, fn: int) -> List[Tuple[int, Dict]]:
        return [(self.through(to), regs) for _site, to, _tail, regs in self.hr.walk(fn).calls if isinstance(to, int)]

    def callers(self, fn: int) -> List[int]:
        return sorted({f[0] for s in self.reader.sites.get(fn, ()) if (f := self.pe.function_of(s)) is not None})

    def users(self, fn: int) -> List[int]:
        """The functions that call it, through a thunk of it too."""
        thunks = [t for t in self.reader.sites if t != fn and self.through(t) == fn]
        return sorted({f for t in (fn, *thunks) for f in self.callers(t)})

    # -- the C API ---------------------------------------------------------------------------
    def library(self, name: str) -> Tuple[int, int]:
        got = rows(self.pe, name)
        if len(got) != 1:
            raise GameLuaError(f"{len(got)} rows name {name}")
        return got[0]

    def load(self) -> Tuple[int, int]:
        """(the function, where the options it is handed lie in what [L + 0x10] leads to)."""
        got = {(to, regs["rdx"][2]) for to, regs in self.calls(self.library("loadstring")[1])
               if regs.get("rcx") == ("L",) and (v := regs.get("rdx")) and v[0] == "off" and v[1] == ("load", ("L",), 0x10)}
        if len(got) != 1:
            raise GameLuaError(f"loadstring loads through {len(got)} functions")
        return got.pop()

    def call(self) -> int:
        return one("pcall's own call", (to for to, regs in self.calls(self.library("pcall")[1]) if regs.get("rcx") == ("L",)
                   and (v := regs.get("rdx")) and v[0] == "off" and v[2] == -1 and regs.get("r8") == ("imm", -1) and regs.get("r9") == ("imm", 0)))

    def register(self) -> Tuple[int, int]:
        """(the function, the base library's rows)."""
        table = first_row(self.pe, self.library("loadstring")[0])
        return one("the base library's rows are handed to", (to for site, _t in leas(self.pe, [table]) if (f := self.pe.function_of(site)) is not None
                   for to, regs in self.calls(f[0]) if regs.get("r8") == ("addr", table) and regs.get("rcx") == ("L",))), table

    def of_registrar(self, registrar: int) -> Dict[str, int]:
        """The two functions the registrar of the script classes shows: what pushes a global, and what pushes a text."""
        calls = self.calls(registrar)
        field = one("pushes a global", (to for to, regs in calls if regs.get("rcx") == ("L",) and regs.get("rdx") == ("imm", GLOBALS)))

        def text(fn: int) -> bool:
            return any(regs.get("rdx") == ("in", "rdx") and (c := self.hr.classify(to))["kind"] == "push" and c.get("c_type") == "const char*"
                       for to, regs in self.calls(fn))
        return {"GetField": field, "PushText": one("pushes a text", {to for to, regs in calls if regs.get("rcx") == ("L",)
                                                                    and regs.get("rdx") == ("in", "rdx") and text(to)})}

    def push_function(self, register: int) -> int:
        """What the function that registers rows, or the one it hands them on to, pushes a row's function with."""
        those = {register} | {to for to, regs in self.calls(register) if regs.get("rcx") == ("L",) and regs.get("r8") == ("in", "r8")}
        return one("pushes a C++ function", (to for f in those for to, regs in self.calls(f) if regs.get("rcx") == ("L",)
                                             and regs.get("rdx") == ("load", ("in", "r8"), 8) and regs.get("r8") == ("imm", 0)))

    def record_key(self, pop: int) -> int:
        return one("reads a record's key", (to for to, regs in self.calls(pop) if regs.get("rdx") == ("L",) and (v := regs.get("rcx")) and v[0] == "frame"))

    def handle(self, push: int) -> int:
        """The table of the C++ object in the userdata of an object the game pushes: what the function that takes a new userdata and the object
        stores at its start."""
        def fills(fn: int) -> List[int]:
            calls = self.calls(fn)
            made = {to for to, regs in calls if regs.get("rcx") == ("L",) and regs.get("rdx") == ("in", "rdx")}
            return [to for to, regs in calls if (v := regs.get("rcx")) and v[0] == "ret" and v[1] in made and regs.get("rdx") == ("in", "r8")]
        ctor = one("fills a new userdata", (c for to, regs in self.calls(push) if regs.get("rcx") == ("L",) for c in fills(to)))
        run = _Run(self.pe, lambda off: 0).go(ctor)
        table = run.load(THIS, 8) - run.base
        if not self.pe.is_exec(self.pe.ptr_rva(table)):
            raise GameLuaError("a userdata's object begins with no table")
        return table

    # -- the state -----------------------------------------------------------------------------
    def script(self, load: int, call: int) -> Tuple[int, int, int]:
        """(the function that compiles and runs a text, the one that has it run the game's own, that text's address)."""
        runs = one("compiles a text and calls it", (f for f in set(self.users(load)) & set(self.users(call))))
        own = {(f, regs["rdx"][1]) for f in self.callers(runs) for to, regs in self.calls(f)
               if to == runs and regs.get("rcx") == ("L",) and (v := regs.get("rdx")) and v[0] == "addr"}
        if len(own) != 1:
            raise GameLuaError(f"{len(own)} functions have a text of the game's own run")
        return (runs, *own.pop())

    def state(self, starts: int) -> Dict[str, int]:
        """Where the state is kept. starts: the function that has the game's own script run."""
        setup = one("sets the state up", self.callers(starts))
        keeper = one("has the state set up", self.callers(setup))
        creator = one("makes the state", (regs["rcx"][1] for to, regs in self.calls(keeper) if to == setup and (v := regs.get("rcx")) and v[0] == "ret" and v[1]))
        run = _Run(self.pe, lambda off: 0, creator, stop=setup).go(keeper)
        state = one("the state is stored in the keeper's object", run.holds(MADE, THIS, THIS + ROOM)) - THIS
        build = one("builds the keeper's object", self.callers(keeper))
        if not any(to == keeper and regs.get("rcx") == ("L",) for to, regs in self.calls(build)):
            raise GameLuaError("the keeper runs on another object than its caller")
        maker = one("makes the keeper's object", self.callers(build))
        holder = one("keeps the keeper's object", self.callers(maker))
        run = _Run(self.pe, lambda off: 0, maker, FOLLOWED).go(holder)
        manager = one("the keeper's object is stored in", run.holds(MADE, THIS, THIS + ROOM)) - THIS
        top = one("has all that made", self.callers(holder))
        run = _Run(self.pe, lambda off: MADE + ROOM + off, stop=holder).go(top)
        if not run.stopped:
            raise GameLuaError("the function that has the managers made is not followed to that call")
        kept = one("the global the game's object is kept in", run.holds(run.reg["rcx"], run.base, run.base + self.pe.sections[-1].end)) - run.base
        return {"global": kept, "manager": manager, "state": state, "creator": creator, "setup": setup, "keeper": keeper, "holder": holder}

    def read(self, helpers: List[Dict], registrar: int) -> Dict:
        """lua.json's part of this module. helpers: lua_helpers.json's; registrar: the function that registers a script class."""
        load, options = self.load()
        call = self.call()
        register, base = self.register()
        runs, starts, text = self.script(load, call)
        state = self.state(starts)
        api = {"Load": load, "Call": call, "Register": register, **self.of_registrar(registrar), **of_helpers(helpers)}
        api.update(PushFunction=self.push_function(register), PopRecordKey=self.record_key(api.pop("PopRecord")))
        return {"api": {k: f"{v:#x}" for k, v in sorted(api.items())}, "options": f"{options:#x}", "handle": f"{self.handle(api['PushObject']):#x}",
                "state": {k: f"{state.pop(k):#x}" for k in ("global", "manager", "state")},
                "found_by": {k: f"{v:#x}" for k, v in {**state, "run_text": runs, "own_text": text, "base_library": base}.items()}}


def of_helpers(helpers: List[Dict]) -> Dict[str, int]:
    """The handlers' own pushes and fetches the bridge takes: of each kind the one most handlers use, which the list has first."""
    def first(what: str, **like) -> Dict:
        for h in helpers:
            if all(h.get(k) == v for k, v in like.items()):
                return h
        raise GameLuaError(f"no handler has {what}")
    return {name: int(h, 16) for name, h in (
        ("PushObject", first("a push of an object", kind="push", form="object")["helper"]),
        ("PushRecord", first("a push of a record", kind="push", form="record")["helper"]),
        ("PopObject", first("a GameBase taken off", kind="cast", **{"class": "GameBase"}, tag=7)["helper"]),
        ("PopRecord", first("a record taken off", kind="fetch", form="record")["helper"]),
        ("ToText", first("a text taken off", kind="fetch", c_type="const char*")["convert"]))}
