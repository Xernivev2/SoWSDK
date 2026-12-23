# SPDX-License-Identifier: MIT
"""What the game reports to its makers' server, and the names it reports it under (roadmap 3.17).

A report is a tree of named values that is printed as JSON. The code that makes one hands each value on with its name, as the
save code does (savefile.py): `F(report, "state_id", member->...)`. Its functions have no name in the exe either; they are found so:

- every report says `schemaName` and `schemaVersion`. The functions called with these two names each call the one that puts a NODE under
  a name (INSERT), and no other function both call takes the name;
- a WRITER is a short function that calls INSERT with the name it is handed itself, and a value: in r8 or xmm2, or a node whose
  address r8 has;
- a MAKER makes a node of the value whose address it is handed in r8, and leaves the node's address where rcx leads, which it returns.
  How it reads the value says its KIND: a byte is a bool, or a small number where it is widened; an address is a number of 64 bits where
  what builds the node only keeps it, else a text, of the letters it is read by: one byte wide, or two.

`Telling` is added to a walk (objwalk.py): in the functions that report, it notes each value handed on with a name: the place it was read
from, or the function that answered it of an object. A record is told by its own name, which a function of the database returns. Nothing
here sends anything: only the names of places and functions are read."""

from __future__ import annotations

import re
from typing import Dict, FrozenSet, Iterable, List, NamedTuple, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .database import RECORD as RECORD_AT
from .emulate import EmuError, Program
from .objwalk import COPIES, FRAME, IMAGE, MOVES, NONE, NUM, of_object, step
from .savefile import ANSWER, RECORD, RECORD_NAME, is_a, tagged
from .vtables import _norm, mnemonic

ANCHORS = "schemaName", "schemaVersion"
SMALL = 0x80                                    # bytes of the longest writer or maker
NAME = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*\Z")
NODE = "telling node"                           # what a frame slot holds: a node made of a value
MADE, TEXT = 0x5_1000_0000, 0x5_1100_0000       # where the made-up record lies, and its name
CALL = re.compile(rb"(?=\xe8(....))", re.S)


BOOL, NUMBER, SMALL_NUMBER, INT64, FLOAT, DOUBLE, STRING, WIDE = "bool", "number", "small number", "int64", "float", "double", "text", "UTF-16 text"
DEEP = 5                                        # calls a text is followed through to where its letters are read
KEPT = frozenset({"rbx", "rsi", "rdi", "rbp", "r12", "r13", "r14", "r15"})      # what a call leaves alone


class Report(NamedTuple):
    insert: int
    writers: Dict[int, Tuple[str, Optional[str]]]       # {function: (where its value is: "r8", "xmm2", or NODE: a node whose address r8 has, its kind)}
    makers: Dict[int, Optional[str]]            # {function: the kind of value it makes a node of}
    functions: FrozenSet[int]                   # those that hand a writer a name of their own


def _named_calls(pe, decoder, texts: Iterable[str]) -> Dict[str, Set[int]]:
    """{a text: the functions called with its address in rdx}."""
    want = {t.encode() + b"\0" for t in texts}
    at: Dict[int, str] = {}
    for s in pe.sections:
        if not s.executable and s.raw_size:
            raw = bytes(pe.section_raw(s))
            for t in want:
                at.update({s.rva + m.start() + 1: t[:-1].decode() for m in re.finditer(rb"\0" + re.escape(t), raw)})
    out: Dict[str, Set[int]] = {t: set() for t in texts}
    for s in pe.sections:
        if s.executable and s.raw_size:
            raw = bytes(pe.section_raw(s))
            for m in re.finditer(rb"\x48\x8d\x15(....)", raw, re.S):
                name = at.get(s.rva + m.end() + int.from_bytes(m.group(1), "little", signed=True))
                if name is not None:
                    for insn in decoder.disasm(raw[m.end():m.end() + 0x20], s.rva + m.end()):
                        if mnemonic(insn) == "call":
                            if insn.operands[0].type == X86_OP_IMM:
                                out[name].add(insn.operands[0].imm)
                            break
    return out


def _small(pe, decoder, fn: int) -> Optional[List]:
    f = pe.function_of(fn)
    return list(decoder.disasm(pe.read(fn, f[1] - fn), fn)) if f and f[0] == fn and f[1] - fn <= SMALL else None


def _calls(code: List) -> List[int]:
    return [i.operands[0].imm for i in code if mnemonic(i) == "call" and i.operands[0].type == X86_OP_IMM]


def is_maker(code: List) -> bool:
    """It reads one value through its r8, and stores what its last call returned through its rcx."""
    regs, read, stored, called = {"rcx": "out", "r8": "value"}, 0, False, 0
    for insn in code:
        m, ops = mnemonic(insn), insn.operands
        if m == "call":
            called += 1
            regs = {r: v for r, v in regs.items() if r in KEPT}
            regs["rax"] = "made"
            continue
        if len(ops) != 2:
            continue
        a, b = ops
        if b.type == X86_OP_MEM and b.mem.base and regs.get(_norm(insn.reg_name(b.mem.base))) == "value" and not b.mem.disp:
            read += 1
        src = regs.get(_norm(insn.reg_name(b.reg))) if b.type == X86_OP_REG and m == "mov" and b.size == 8 else None
        if a.type == X86_OP_MEM and a.mem.base and src == "made" and regs.get(_norm(insn.reg_name(a.mem.base))) == "out" and not a.mem.disp:
            stored = True
        if a.type == X86_OP_REG:
            regs.pop(_norm(insn.reg_name(a.reg)), None)
            if src is not None:
                regs[_norm(insn.reg_name(a.reg))] = src
    return called >= 2 and read == 1 and stored and regs.get("rax") == "out"


def letter(pe, decoder, fn: int, reg: str, deep: int = 0) -> Optional[int]:
    """How wide the first letter is that fn, or what it calls, reads of the text whose address it is handed in reg; None where it reads none."""
    has, f = {reg}, pe.function_of(fn)
    for insn in decoder.disasm(pe.read(fn, f[1] - fn if f and f[0] == fn else SMALL), fn):
        m, ops = mnemonic(insn), insn.operands
        if m == "ret":
            return None
        if m == "call":
            for r in ("rcx", "rdx", "r8", "r9"):
                if r in has and deep < DEEP and ops[0].type == X86_OP_IMM and (got := letter(pe, decoder, ops[0].imm, r, deep + 1)) is not None:
                    return got
            has &= KEPT
        elif len(ops) == 2:
            for op in ops if m != "lea" else ():
                if op.type == X86_OP_MEM and has & {_norm(insn.reg_name(r)) for r in (op.mem.base, op.mem.index) if r}:
                    return op.size
            if ops[0].type == X86_OP_REG and m not in ("cmp", "test"):
                to, src = _norm(insn.reg_name(ops[0].reg)), _norm(insn.reg_name(ops[1].reg)) if ops[1].type == X86_OP_REG else None
                has = has | {to} if m == "mov" and src in has and ops[0].size == 8 else has - {to}
    return None


def kind_of(pe, decoder, code: List) -> Optional[str]:
    """What a maker makes a node of, by how it reads the value and what it hands it to; None for another node."""
    for i, insn in enumerate(code):
        m, ops = mnemonic(insn), insn.operands
        if len(ops) != 2 or ops[1].type != X86_OP_MEM or ops[0].type != X86_OP_REG or ops[1].mem.disp or _norm(insn.reg_name(ops[1].mem.base)) in ("rsp", "rip"):
            continue
        if m in ("movss", "movsd"):
            return FLOAT if m == "movss" else DOUBLE
        if m != "mov":
            return SMALL_NUMBER if m.startswith("movz") else None
        if ops[1].size != 8:
            return {1: BOOL, 4: NUMBER}.get(ops[1].size)
        builds = next(iter(_calls(code[i:])), None)
        if builds is None:
            return None
        kept = [x for x in decoder.disasm(pe.read(builds, SMALL), builds)] if pe.function_of(builds) is None else []
        for x in kept:
            if mnemonic(x) == "ret":
                return None
            to = x.operands[0] if len(x.operands) == 2 else None
            if mnemonic(x) == "mov" and to.type == X86_OP_MEM and to.mem.disp == 8 and x.operands[1].type == X86_OP_REG and x.reg_name(x.operands[1].reg) == "rdx":
                return INT64
        return {1: STRING, 2: WIDE}.get(letter(pe, decoder, builds, "rdx"))
    return None


def find(pe, decoder) -> Optional[Report]:
    """The report's functions; None where the exe has none that this finds."""
    first = _named_calls(pe, decoder, ANCHORS)
    each = [set(_calls(_small(pe, decoder, fn) or [])) for fn in sorted(set().union(*first.values()))]
    both = set.intersection(*each) if all(first.values()) else set()
    both = {t for t in both if _takes_name(pe, decoder, t)}
    if len(both) != 1:
        return None
    insert, writers, reporters, makers = both.pop(), {}, set(), {}
    sites = _sites(pe, {insert})
    for fn in {f[0] for at in sites for f in [pe.function_of(at)] if f}:
        how = _writes(pe, decoder, fn, insert)
        if how is not None:
            made = [code for t in _calls(_small(pe, decoder, fn)) if (code := _small(pe, decoder, t)) and is_maker(code)]
            writers[fn] = how, kind_of(pe, decoder, made[0]) if len(made) == 1 and how != NODE else None
    for at in _sites(pe, set(writers)):
        f = pe.function_of(at)
        if f is not None:
            reporters.add(f[0])
    for fn in reporters:
        f = pe.function_of(fn)
        for t in {t for t in _calls(list(decoder.disasm(pe.read(fn, f[1] - fn), fn)))}:
            if t not in makers and t not in writers and (code := _small(pe, decoder, t)) and is_maker(code):
                makers[t] = kind_of(pe, decoder, code)
    return Report(insert, writers, makers, frozenset(reporters))


def _sites(pe, to: Set[int]) -> List[int]:
    return [s.rva + m.start() for s in pe.sections if s.executable and s.raw_size for m in CALL.finditer(bytes(pe.section_raw(s)))
            if s.rva + m.start() + 5 + int.from_bytes(m.group(1), "little", signed=True) in to]


def _takes_name(pe, decoder, fn: int) -> bool:
    """A function that reads its rdx before it writes it."""
    for insn in _small(pe, decoder, fn) or []:
        read, written = ({_norm(insn.reg_name(r)) for r in rs} for rs in insn.regs_access())
        if "rdx" in read:
            return True
        if "rdx" in written or mnemonic(insn) == "call":
            return False
    return False


def _writes(pe, decoder, fn: int, insert: int) -> Optional[str]:
    """Where a writer has its value; None for a function that is none: its name is not its own rdx."""
    code = _small(pe, decoder, fn)
    if code is None or insert not in _calls(code):
        return None
    names, value, node = {"rdx"}, None, False
    for insn in code:
        m, ops = mnemonic(insn), insn.operands
        if m == "call":
            if ops[0].type == X86_OP_IMM and ops[0].imm == insert:
                return (NODE if node else value) if "rdx" in names else None
            names &= KEPT
        elif len(ops) == 2:
            a, b = ops
            src = _norm(insn.reg_name(b.reg)) if b.type == X86_OP_REG else None
            if m in ("mov", "movss", "movsd") and src in ("r8", "xmm2") and value is None:
                value, node = src, a.type == X86_OP_REG
            if a.type == X86_OP_REG:
                r = _norm(insn.reg_name(a.reg))
                names = names | {r} if m == "mov" and src in names and a.size == 8 else names - {r}
    return None


class Names:
    """Which functions return a record's own name."""

    def __init__(self, pe):
        self.pe, self.insns, self.known = pe, {}, {}

    def __call__(self, fn: int) -> bool:
        """fn returns the text at a record's name where its flag says it has one, and not where it says it has none."""
        if fn not in self.known:
            self.known[fn] = self._run(fn, RECORD_NAME[2]) == TEXT and self._run(fn, 0) not in (None, TEXT)
        return self.known[fn]

    def _run(self, fn: int, flags: int) -> Optional[int]:
        p = Program(self.pe, None, self.insns)
        for at, size, value in ((RECORD_AT["flags"], 1, flags), (RECORD_AT["name"], 8, TEXT)):
            p.give(MADE + at, size, value)
        p.reg.update(rcx=MADE)
        try:
            p.call(fn, 200)
        except EmuError:
            return None
        return p.reg["rax"]


class Tell(NamedTuple):
    """A value handed on with a name: what a place holds, or what a function answers of an object."""
    name: str
    object: Tuple                               # (root, path): what the place lies in, or what the function was asked of
    place: Optional[int]                        # its offset there, None for an answer
    asked: Optional[Tuple]                      # (the function, its constant second parameter or None), None for a place
    kind: Optional[str]                         # what the report makes of it (BOOL to WIDE)
    width: int
    given: Optional[Tuple] = None               # an answer's: (root, path, moved) of the value it is handed second, () for one not known; None: it
                                                # reads none, or a constant
    beside: Tuple = (None, None)                # an answer's: the constants it is handed third and fourth, None for another value
    said: Optional[str] = None                  # the name as the report has it, where `name` is it without a role


def roles(tells: Iterable[Tell]) -> Dict[Tell, str]:
    """What each tells, without the role its object has in the report: of a fort's report, `overlord_faction`, `overlord_tribe` and
    `overlord_level` are a captain's `faction`, `tribe` and `level`. An object of which one thing is told is not described, and its name
    may be the role itself (a captain's name as `bodyguard_of`): it names nothing. What a function answers of something else it is handed (the
    manager's `warchief_slots_unlocked` of a faction) is no part of the object's description: its name stands."""
    by: Dict[Tuple, List[Tell]] = {}
    out: Dict[Tell, str] = {}
    for t in tells:
        if t.given is None or t.given and (t.given[0], t.given[1][:len(t.object[1])]) == t.object:
            by.setdefault(t.object, []).append(t)
        else:
            out[t] = t.name
    for rows in by.values():
        words = sorted({tuple(t.name.split("_")) for t in rows})
        if len({(t.place, t.asked) for t in rows}) > 1 and len(words) > 1:
            n = next((i for i, (x, y) in enumerate(zip(words[0], words[-1])) if x != y), min(len(words[0]), len(words[-1])))
            n = min(n, min(len(w) for w in words) - 1)
            out.update({t: "_".join(t.name.split("_")[n:]) for t in rows})
    return out


def one_name(names: Dict[str, Set[int]]) -> Optional[str]:
    """The name of what several reports tell, {a name: the functions that tell it under it}: the one the most give, None where two are given as
    often. `subject_guid` and `npc_guid` say `guid` too, where one report does; `id`, which says least, counts where nothing else is said."""
    names = {n: fns for n, fns in names.items() if n != "id"} or names
    votes = {n: len(set().union(*(fns for other, fns in names.items() if other == n or other.endswith(f"_{n}")))) for n in names}
    first = [n for n, v in votes.items() if v == max(votes.values())]
    return first[0] if len(first) == 1 else None


# -- the names it gives ------------------------------------------------------------------------------------------------
UPPER = {"id": "ID", "guid": "GUID", "npc": "NPC", "xp": "XP"}          # as the save code and the classes write them
# a kind of value -> its member's prefix, the types it may have by its width (None: the integer its uses prove), and the kinds of use that do not
# speak against it
WHOLE = {1: None, 2: None, 4: None, 8: None}    # a number may be widened or cut before it is told
GIVES = {BOOL: ("b", {1: "uint8"}, ("flag", None)), NUMBER: ("n", WHOLE, ("integer", "flag", None)),
         SMALL_NUMBER: ("n", WHOLE, ("integer", "flag", None)), INT64: ("n", WHOLE, ("integer", None)),
         FLOAT: ("f", {4: "float"}, ("float", None)), DOUBLE: ("d", {8: "double"}, ("double", None)),
         STRING: ("sz", {1: "char", 8: "text"}, ("integer", "pointer", None)), RECORD: ("p", {8: "record:Record"}, ("pointer", None))}


def spelled(name: str) -> str:
    """`state_id` as the engine writes its members: StateID."""
    return "".join(UPPER.get(w, w[0].upper() + w[1:]) for w in name.split("_"))


def member(row: Dict, told: Dict, whole: str) -> Optional[Tuple[str, str]]:
    """(facts type, name) of a field with these uses (fields.decide's row) that the reports name; None where they do not fit. `whole`: the integer
    its uses prove."""
    if told["kind"] not in GIVES:                   # no report tells one that lies in an object
        return None
    prefix, types, kinds = GIVES[told["kind"]]
    if row["width"] != told["width"] or told["width"] not in types or row["kind"] not in kinds or told["kind"] == STRING and (told["width"] == 1) == (row["kind"] == "pointer"):
        return None
    return types[told["width"]] or whole, f"m_{prefix}{spelled(told['name'])}"


class Telling:
    """Added before a walk's class: in the functions that report, what is told under which name, noted in the record's `told`: {a Tell, its name
    without the role: address}. `report`: None for a walk that reads no report."""
    report: Optional[Report] = None
    names: Optional[Names] = None
    picks = None
    telling = False
    tells: Dict[Tell, int]                      # those of the pass being made
    second: Dict[Tuple, Tuple]                  # {an answer: (Tell.given, Tell.beside) of what the function was last handed}

    def _pass(self, fn: int, *rest):
        before = self.telling, getattr(self, "tells", None), getattr(self, "second", None)
        self.telling, self.tells, self.second = self.report is not None and fn in self.report.functions, {}, {}
        try:
            rec, more = super()._pass(fn, *rest)
            if self.telling and not more:
                rec.told = {t._replace(name=name, said=t.name): self.tells[t] for t, name in roles(self.tells).items()}
            return rec, more
        finally:
            self.telling, self.tells, self.second = before

    def reads_second(self, fn: int) -> bool:
        """Whether a function reads its second parameter."""
        return False

    def _slot(self, v: Optional[Tuple]) -> Optional[Tuple]:
        return (FRAME, v[2]) if v is not None and v[0] == FRAME else None

    def _left(self, insn, ops, t, vals, guards, rec):
        if not self.telling or t is None:
            return super()._left(insn, ops, t, vals, guards, rec)
        at = insn.address - self.base
        out, of = self._slot(vals.get("rcx")), vals.get("r8")
        if t in self.report.makers and out is not None:
            v = vals.get(self._slot(of))
            return {"rax": vals["rcx"], **({out: tagged(NODE, v, self.report.makers[t])} if v is not None else {})}
        if t in self.report.writers or t == self.report.insert:
            name = vals.get("rdx")
            name = self.pe.cstr(name[2]) if name is not None and name[0] == IMAGE else None
            how, kind = self.report.writers.get(t, (NODE, None))
            v = vals.get(self._slot(of)) if how == NODE else vals.get(how)
            if how == NODE:
                v, kind = v[0][1:] if is_a(v, NODE) else (None, None)
            if name and NAME.match(name) and v is not None:
                self._tell(name, v, kind, at)
            return {}
        this = vals.get("rcx")
        got = super()._left(insn, ops, t, vals, guards, rec)
        if (not got or not of_object(got.get("rax"))) and of_object(this) and this[3] == 8:
            k, *beside = (vals.get(r) for r in ("rdx", "r8", "r9"))
            v = tagged(ANSWER, t, this[:4], k[2] if k is not None and k[0] == NUM else None)
            self.second[v[0]] = k[:3] if of_object(k) and k[3] == 8 else None, tuple(x[2] if x is not None and x[0] == NUM else None for x in beside)
            return {**got, "rax": v, "xmm0": v}
        return got

    def _tell(self, name: str, v: Tuple, kind: Optional[str], at: int):
        """A value is told under a name: the place it is, or the record it is the name of; else what a function answers."""
        if is_a(v, ANSWER):
            _tag, t, of, k = v[0]
            pick = self.picks(t, k) if self.picks is not None else None
            if self.names is not None and of[1] and not of[2] and self.names(t):
                v, kind = of + (NONE,), RECORD
            elif pick is not None and pick.how != "bit":
                v = of[0], of[1] + (of[2] + pick.at,), 0, pick.width, NONE
            else:
                if not of[2]:
                    given, beside = self.second.get(v[0], (None, (None, None)))
                    given = (given or ()) if k is None and self.reads_second(t) else None
                    self.tells.setdefault(Tell(name, of[:2], None, (t, k), kind, v[3], given, beside), at)
                return
        if of_object(v):
            if not v[1] or v[2]:
                v = step(v, 0, 1)                       # a text that lies in the object
            self.tells.setdefault(Tell(name, (v[0], v[1][:-1]), v[1][-1], None, kind, v[3]), at)

    def _step(self, insn, m, ops, vals):
        v = into = None
        if self.telling and len(ops) == 2 and m in MOVES | COPIES and ops[0].type == X86_OP_MEM and not ops[0].mem.index and ops[1].type == X86_OP_REG:
            v, into = vals.get(self._reg(insn, ops[1].reg)), self._place(insn, ops[0], vals)
        super()._step(insn, m, ops, vals)
        if into is not None and v is not None and (of_object(v) and v[3] <= ops[0].size or is_a(v, ANSWER)):
            vals[into] = v                              # a narrow value too, or one that was widened, for the maker

    def _value(self, insn, m, ops, vals):
        if self.telling and len(ops) == 2 and ops[1].type in (X86_OP_REG, X86_OP_MEM):
            v = vals.get(self._reg(insn, ops[1].reg)) if ops[1].type == X86_OP_REG else None
            if m.startswith("cmov"):                    # a text for one that is empty
                old = vals.get(self._reg(insn, ops[0].reg))
                each = [x for x in (old, v) if x is not None and x[0] not in (IMAGE, NUM)]
                return each[0] if len(each) == 1 else None
            if is_a(v, ANSWER):
                return v if m in MOVES | COPIES else None
        return super()._value(insn, m, ops, vals)
