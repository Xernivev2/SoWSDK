# SPDX-License-Identifier: MIT
"""The game's save format, found in the exe by its shape, and what the code that uses it says (roadmap 3.16).

A save file is a tree of named entries. One small function a kind of value writes one: `F(entry, "XPLevel", value)`, and
one reads it back: `F(entry, "XPLevel")`. Neither has a name in the exe; they are found so:

- a WRITER makes the entry (its first call, the same for all), puts a tag there that says the kind, and its value beside
  it; the kind is told by the register, how wide it is stored, and for four bytes by how the file's own printer writes
  them (`%ld`, `%lu`). The one that stores no value makes an entry for more entries;
- a READER is called with names the writers are called with, all of one kind, and finds the entry by its first call.

`SaveWalks` follows a function's parameters as `objwalk` does and says of each place of an object under which name its value
is saved or loaded, which entry an object is handed on with, and which lists a loop runs over. A writer or reader the
compiler wrote out in place counts as one called. A value a small function picks from the object (picks.py), one bit of a place
among them, is that place's. `Objects` joins the functions that are of one object."""

from __future__ import annotations

import collections
import re
from typing import Dict, List, NamedTuple, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from .database import RECORD as RECORD_AT
from .objwalk import IMAGE, NONE, NUM, PARAMS, SET, SETTING, ObjWalks, Walk, num, of_object, step
from .picks import Picks
from .vtables import _norm, mnemonic

SMALL = 0x90                      # bytes of the longest writer or reader
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
SAVED = "saved"
NODE, TEXT, RECORD, WORD, INT, UINT, BOOL, FLOAT = "node", "text", "record", "uint64", "int", "uint", "bool", "float"
FLAG, ENUM = "flag", "enum"       # "saved flag <name> <n>": what is saved is bit n of the place; "saved enum <name> of <enum>": its value's name
WIDTH = {RECORD: 8, WORD: 8, INT: 4, UINT: 4, BOOL: 1, FLOAT: 4, TEXT: 8, ENUM: 4}
PRINTED = {"%ld": INT, "%lu": UINT}     # how the file's own printer writes four bytes
# mov r8d, [r + d]; lea rdx, [a text]
_PRINTS = re.compile(rb"\x44\x8b[\x40-\x43\x45-\x47](.)\x48\x8d\x15(....)", re.S)
ENTRY, TIMES, END, SPAN, GLOBAL, MADE = "entry", "times", "end", "span", "global", "made"
RECORD_NAME = RECORD_AT["name"], RECORD_AT["flags"], 2      # where a record of the database has its name; the byte and bit that say it has
ANSWER, BITS, BIT = "answer", "bits", "bit"      # what a call returns; a place's value moved down by n bits; its bit n
ELSEWHERE = "?"                         # the entry a name is looked up in, where the walk does not know it


def small(pe, fn: int) -> Optional[bytes]:
    f = pe.function_of(fn)
    return pe.read(fn, f[1] - fn) if f and f[0] == fn and f[1] - fn <= SMALL else None


class Format(NamedTuple):
    """The save format's functions, and how an entry lies in memory."""
    writers: Dict[int, str]             # {function: the kind of value it saves}; NODE: it makes an entry for more
    readers: Dict[int, str]             # {function: the kind of value it reads back}
    maker: int                          # makes the entry of a name: each writer's first call
    finder: int                         # finds the entries of a name: each reader's first call
    tag: int                            # where an entry says what it holds
    node: int                           # what it says where it holds entries
    places: Dict[Tuple[int, int], str]  # {(where an entry holds a value, how wide): its kind}


def printed(pe) -> Dict[int, str]:
    """{an entry's place: the one kind of number it is printed as from there}."""
    out: Dict[int, Set[str]] = collections.defaultdict(set)
    for s in pe.sections:
        if s.executable and s.raw_size:
            for m in _PRINTS.finditer(bytes(pe.section_raw(s))):
                text = pe.cstr(s.rva + m.end() + int.from_bytes(m.group(2), "little", signed=True))
                if text in PRINTED:
                    out[m.group(1)[0]].add(PRINTED[text])
    return {at: kinds.pop() for at, kinds in out.items() if len(kinds) == 1}


def writers(pe, decoder) -> Tuple[Dict[int, str], int, int, int, Dict[Tuple[int, int], str]]:
    """(Format.writers, .maker, .tag, .node, .places)."""
    signs, places = printed(pe), {}
    families: Dict[Tuple[int, int], Dict[int, Tuple[int, str]]] = collections.defaultdict(dict)
    for fn in pe.function_entries():
        code = small(pe, fn)
        if code is None or b"\xc6\x40" not in code:                 # mov byte [rax + d], tag
            continue
        first, tags, stored, seen = None, [], [], set()
        kept: Dict[str, str] = {}
        for insn in decoder.disasm(code, fn):
            m, ops = mnemonic(insn), insn.operands
            if m == "call" and first is None and ops[0].type == X86_OP_IMM:
                first = ops[0].imm
            if len(ops) != 2:
                continue
            a, b = ops
            if first is None and m == "lea" and _norm(insn.reg_name(a.reg)) == "rdx":
                break                                               # it says a name itself: one that uses the format
            src = _norm(insn.reg_name(b.reg)) if b.type == X86_OP_REG else None
            if a.type == X86_OP_REG and src in ("r8", "xmm2") and first is None:
                kept[_norm(insn.reg_name(a.reg))] = src
            for op in ops:
                if op.type == X86_OP_MEM and op.mem.base and _norm(insn.reg_name(op.mem.base)) == "r8":
                    seen.add("text")
            if m == "test" and src == "r8":
                seen.add("null")
            if a.type == X86_OP_MEM and a.mem.base and _norm(insn.reg_name(a.mem.base)) == "rax" and not a.mem.index:
                if b.type == X86_OP_IMM and a.size == 1:
                    tags.append((a.mem.disp, b.imm))
                elif src in kept:
                    stored.append((kept[src], a.size, a.mem.disp))
        if first is not None and len(tags) == 1:
            reg, size, place = stored[0] if len(stored) == 1 else (None, 0, None)
            if "text" in seen:
                kind = TEXT
            elif reg == "r8":
                kind = {8: RECORD if "null" in seen else WORD, 4: signs.get(place), 1: BOOL}.get(size)
            else:
                kind = FLOAT if (reg, size) == ("xmm2", 4) else NODE if not stored and not kept else None
            families[first, tags[0][0]][fn] = tags[0][1], kind
            places[fn] = place, size
    (maker, tag), best = max(families.items(), key=lambda f: len({t for t, _k in f[1].values()}))
    return {fn: kind for fn, (_t, kind) in best.items() if kind}, maker, tag, next(t for t, k in best.values() if k == NODE), {
        places[fn]: kind for fn, (_t, kind) in best.items() if kind not in (None, NODE, TEXT)}


class SaveWalk(Walk):
    """A walk that also says: given {(function, parameter, value, the parameter the entry is, the entry's name): address}, an
    object handed on with an entry of the file; likely: the same with, in rdx, what the walk lost after an entry was made in
    place: a save function's rdx is an entry, and that is the last one made; strides {(root, path): bytes a cursor that begins with the pointer there
    moves on by}; arrays {(root, path): (its count's path, bytes an element)}; ranges {(root, path): (its end's path,
    bytes an element or None)}; rows {(root, path, an array's offset there): {(how far apart its elements lie, how many)}}, one that
    lies in the object itself; steps {the same: the bytes a cursor there moves on by}; ends {the same: the offsets it is
    compared with}; lost: {(kind, name): address} saved from no place the walk knows; entries {(the parameter that
    is an entry, the name of one made in it): address}; under {(root, path): the names of the entries a value is saved in, None
    for one the function was given}; read {(the entry it is loaded from, a record's name): the categories it is looked up in},
    None for the entry the function was given; looked {a function called: the entries last looked for before}; records
    {(root, path)}: pointers to what is asked whether it has a name as a record of the database is; asked {(kind, name): {(the
    function whose answer is saved, the object or value it is asked of, the number it is handed)}}, where it picks no place."""
    __slots__ = ("given", "likely", "strides", "arrays", "ranges", "rows", "steps", "ends", "lost", "entries", "under", "read", "looked", "records", "asked")

    def __init__(self):
        super().__init__()
        self.given: Dict[Tuple, int] = {}
        self.likely: Dict[Tuple, int] = {}
        self.strides: Dict[Tuple, Set[int]] = {}
        self.arrays: Dict[Tuple, Set[Tuple]] = {}
        self.ranges: Dict[Tuple, Set[Tuple]] = {}
        self.rows: Dict[Tuple, Set[Tuple[int, int]]] = {}
        self.steps: Dict[Tuple, Set[int]] = {}
        self.ends: Dict[Tuple, Set[int]] = {}
        self.lost: Dict[Tuple[str, str], int] = {}
        self.entries: Dict[Tuple[int, str], int] = {}
        self.under: Dict[Tuple, Set[Optional[str]]] = {}
        self.read: Dict[Tuple[Optional[str], str], Set[str]] = {}
        self.looked: Dict[int, Set[str]] = {}
        self.records: Set[Tuple] = set()
        self.asked: Dict[Tuple[str, str], Set[Tuple]] = collections.defaultdict(set)


def tagged(*what) -> Tuple:
    return what, (), 0, 8, NONE


def unknown(v: Optional[Tuple]) -> bool:
    return v is None or is_a(v, ANSWER)


def picked(of: Tuple, pick) -> Tuple:
    """The place a function picks from the object it is handed."""
    return of[0], of[1] + (of[2] + pick.at,), 0, pick.width, NONE


def is_a(v: Optional[Tuple], what: str) -> bool:
    return v is not None and isinstance(v[0], tuple) and v[0][0] == what


class SaveWalks(ObjWalks):
    """objwalk's walks with the names of the save file. With `globals_`, a global's value is a root too, by its address."""
    record = SaveWalk

    def __init__(self, reader, fg, ends, block, form: Format, categories: Dict[int, str], globals_: bool = False, picks: Optional[Picks] = None):
        super().__init__(reader, fg, ends, block)
        self.form, self.categories, self.globals, self.picks = form, categories, globals_, picks or Picks(reader.pe)

    def text(self, v: Optional[Tuple]) -> Optional[str]:
        s = self.pe.cstr(v[2]) if v is not None and v[0] == IMAGE else None
        return s if s and NAME.match(s) else None

    def _handed(self, t: Optional[int], at: int, vals, guards, rec) -> Optional[str]:
        """Record what a call or a tail jump to t is handed: an object with an entry, a value to save. -> the name in rdx."""
        name = self.text(vals.get("rdx"))
        for i, r in enumerate(PARAMS):
            if t is not None and is_a(vals.get(r), ENTRY):
                for j, q in enumerate(PARAMS):
                    v = vals.get(q)
                    if of_object(v):
                        rec.given.setdefault((t, j, v[:3], i, vals[r][0][1]), at)
        if is_a(vals.get("node"), ENTRY) and of_object(vals.get("rcx")) and unknown(vals.get("rdx")) and t is not None:
            rec.likely.setdefault((t, 0, vals["rcx"][:3], 1, vals["node"][0][1]), at)
        if t is not None and "looking" in vals and any(unknown(vals.get(r)) for r in PARAMS[:2]):
            rec.looked.setdefault(t, set()).add(vals["looking"][0][1])
        kind = self.form.writers.get(t, NODE)
        if name is not None and kind != NODE:
            self._save(kind, name, vals.get("xmm2" if kind == FLOAT else "r8"), vals.get("rcx"), guards, rec, at)
        return name

    def _left(self, insn, ops, t, vals, guards, rec):
        at = insn.address - self.base
        name = self._handed(t, at, vals, guards, rec)
        if self.form.writers.get(t, NODE) != NODE:
            return {}
        into = vals.get("rcx")
        if name is not None and t == self.form.maker:   # a writer the compiler wrote out in place begins so
            vals.pop("node", None)
            return {"making": tagged(MADE, name, into)}
        if name is not None and t == self.form.finder:  # what it reads next it reads from the entries found
            return {"looking": tagged(ENTRY, name)}
        if name is not None and self.form.readers.get(t, NODE) != NODE:
            kind, of = self.form.readers[t], vals.get("r8")
            path = self.categories.get(of[0][1] if is_a(of, GLOBAL) else of[0] if of_object(of) and not of[1] else None)
            what = f"{SAVED} {kind} {name}" + (f" of {path}" if kind == RECORD and path else "")
            entry = entry_of(vals.get("looking")) if entry_of(into) == ELSEWHERE else entry_of(into)
            if kind == RECORD:
                rec.read.setdefault((entry, name), set()).update({path} - {None})
            return {"xmm0" if kind == FLOAT else "rax": ((SETTING, what), (), 0, WIDTH[kind], NONE)}
        if name is not None:
            if of_object(into) and not into[1] and not into[2]:
                rec.entries.setdefault((into[0], name), at)
            return {"rax": tagged(ENTRY, name)}
        got, k = super()._left(insn, ops, t, vals, guards, rec), vals.get("rdx")
        if not got and t is not None and of_object(into):
            k, value = k[2] if k is not None and k[0] == NUM else None, vals.get("r8")
            if is_a(value, SETTING) and value[0][1].startswith(f"{SAVED} {BOOL} ") and into[3] == 8:
                bit = self.picks(t, k, put=True)        # what is loaded is handed to a function that puts it in one bit
                if bit is not None:
                    self._flag(value[0][1].split(" ")[2], picked(into, bit), bit.bit, f"{SET} ", guards, rec, at)
            answer = tagged(ANSWER, t, into[:4], k)
            return {"rax": answer, "xmm0": answer}
        return got

    @staticmethod
    def _flag(name: str, place: Tuple, bit: int, how: str, guards, rec, at: int):
        rec.use(place, guards, f"{how}{SAVED} {FLAG} {name} {bit}", place[3], at)

    def _answered(self, kind: str, name: str, v, guards, rec, at: int) -> Optional[Tuple]:
        """The place whose value an answer that is saved is, None where it is none's or has been recorded here: one bit of a
        place, or the name of an enum's value."""
        if is_a(v, BIT):
            if kind == BOOL:
                self._flag(name, (*v[0][1], 0, v[0][2], NONE), v[0][3], "", guards, rec, at)
            return None
        _answer, t, of, k = v[0]
        if of[3] == 8:
            pick = self.picks(t, k)
            if pick is not None and pick.how == "bit" and kind == BOOL:
                self._flag(name, picked(of, pick), pick.bit, "", guards, rec, at)
                return None
            if pick is not None and (pick.how == "single" if kind == FLOAT else pick.how == "truth" or pick[1:] == (1, None, "value")
                                     if kind == BOOL else pick.how == "value"):
                return picked(of, pick)
        elif kind == TEXT and of[1] and not of[2] and of[3] == WIDTH[ENUM] and self.picks.enum(t) is not None:
            rec.use(of + (NONE,), guards, f"{SAVED} {ENUM} {name} of {self.picks.enum(t)}", of[3], at)
            return None
        rec.asked[kind, name].add((t, of[:3], k))
        return None

    def _save(self, kind: str, name: str, v, into, guards, rec, at: int):
        if is_a(v, ANSWER) or is_a(v, BIT):
            v = self._answered(kind, name, v, guards, rec, at)
            if v is None:
                return
        inside = of_object(v) and kind == TEXT and (v[2] or not v[1])               # the text lies in the object
        if not inside and not (of_object(v) and v[1] and not v[2]):
            rec.lost.setdefault((kind, name), at)
            return
        v = step(v, 0, 1) if inside else v
        rec.use(v, guards, f"{SAVED} {kind} {name}", v[3], at)
        rec.under.setdefault(v[:2], set()).add(entry_of(into) if is_a(into, ENTRY) else None)

    def _written_out(self, insn, m, ops, at: int, vals, guards, rec):
        """A value stored in an entry just made: what a writer written out in place does."""
        made = vals.get("making")
        if made is None or m not in ("mov", "movss") or len(ops) != 2 or ops[0].type != X86_OP_MEM or ops[0].mem.index or \
                ops[1].type != X86_OP_REG or of_object(vals.get(self._reg(insn, ops[0].mem.base))):
            return
        kind, v = self.form.places.get((ops[0].mem.disp, ops[0].size)), vals.get(self._reg(insn, ops[1].reg))
        if kind is not None and of_object(v):
            self._save(kind, made[0][1], v, made[0][2], guards, rec, at)

    def _step(self, insn, m, ops, vals):
        asked = None                                    # the place whose truth the flags hold
        if m in ("cmp", "test") and len(ops) == 2:
            a, b = (self._held(insn, op, vals) for op in ops)
            if of_object(a) and a[1] and not a[2] and (b is not None and b[:3] == (NUM, (), 0) if m == "cmp" else a == b):
                asked = a
        made = vals.get("making")
        node = self._reg(insn, ops[0].mem.base) if made is not None and m == "mov" and ops[0].type == X86_OP_MEM and ops[0].size == 1 and \
            ops[0].mem.disp == self.form.tag and ops[1].type == X86_OP_IMM and ops[1].imm == self.form.node else None
        super()._step(insn, m, ops, vals)
        if m == "mov" and ops[0].type == X86_OP_MEM and not ops[0].mem.index and ops[0].size >= 4 and ops[1].type == X86_OP_IMM:
            slot = self._place(insn, ops[0], vals)
            if slot is not None:                        # a loop's count, kept in the frame
                vals[slot] = num(ops[1].imm)
        if node is not None:
            vals[node] = vals["node"] = tagged(ENTRY, made[0][1])
        if any(insn.reg_name(r) == "rflags" for r in insn.regs_access()[1]):
            vals.pop("asked", None)
        if asked is not None:
            vals["asked"] = asked

    def _uses(self, insn, m, ops, at, after, vals, guards, rec):
        super()._uses(insn, m, ops, at, after, vals, guards, rec)
        self._written_out(insn, m, ops, at, vals, guards, rec)
        if len(ops) == 2 and ops[0].type == X86_OP_REG:
            v = vals.get(self._reg(insn, ops[0].reg))
            if m == "add":
                other = self._held(insn, ops[1], vals)
                for n, p in ((v, other), (other, v)):
                    if is_a(n, TIMES) and n[0][1] is None and of_object(p) and p[1] and not p[2] and p[3] == 8:
                        rec.strides.setdefault(p[:2], set()).add(n[0][2])
            by = ops[1].imm if m == "add" and ops[1].type == X86_OP_IMM else ops[1].mem.disp if m == "lea" and not ops[1].mem.index \
                and ops[1].mem.base == ops[0].reg else None
            if by and by > 0 and of_object(v) and v[3] == 8 and (not v[1] or v[2]):     # an address in the object: an array's that lies there
                rec.steps.setdefault(v[:3], set()).add(by)
                times = self._rounds(insn, after, vals)
                if times:
                    rec.rows.setdefault(v[:3], set()).add((by, times))
        if m == "test" and ops[0].type == X86_OP_MEM and ops[0].size == 1 and not ops[0].mem.index and \
                (ops[0].mem.disp, ops[1].imm) == RECORD_NAME[1:]:
            v = vals.get(self._reg(insn, ops[0].mem.base))
            if of_object(v) and v[1] and not v[2]:
                rec.records.add(v[:2])
        if m == "cmp":
            a, b = (self._held(insn, op, vals) for op in ops)
            self._compared(a, b, rec)
        if m == "jmp" and (t := self._target(insn)) is not None and (self.pe.function_of(t) or (None,))[0] == t:
            self._handed(t, at, vals, guards, rec)      # a tail jump
        if m == "call" and len(ops) == 1 and ops[0].type == X86_OP_IMM:                # `it != end`, both in the frame
            a, b = (vals.get((v[0], v[2])) if v is not None and v[0] == "frame" else None for v in (vals.get("rcx"), vals.get("rdx")))
            self._compared(a, b, rec)
        if m in ("sar", "shr") and len(ops) == 2 and ops[1].type == X86_OP_IMM and ops[0].type == X86_OP_REG:
            v = vals.get(self._reg(insn, ops[0].reg))
            if is_a(v, SPAN):
                rec.ranges.setdefault(v[0][1], set()).add((v[0][2][1], 1 << ops[1].imm))

    def _again_at(self, first, back, _guards, _at, rec):
        """A pointer a loop moves on steps by an element; one moved before the loop only begins elsewhere in the first."""
        for k, v in first.items():
            now = back.get(k)
            if of_object(v) and of_object(now) and v[1] and v[:2] == now[:2] and v[2] != now[2] and v[3] == now[3] == 8:
                rec.strides.setdefault(v[:2], set()).add(now[2] - v[2])

    def _rounds(self, insn, after, vals) -> int:
        """How often the loop runs that ends with this block: what its count, less one each time, began as. 0: not known."""
        n = None
        for one in after or ():
            m, ops = mnemonic(one), one.operands
            if m in ("jne", "jnz"):
                return n[2] if n is not None and n[0] == NUM and 1 < n[2] < 0x10000 else 0
            if any(one.reg_name(r) == "rflags" for r in one.regs_access()[1]):
                less = m == "dec" or m == "sub" and ops[1].type == X86_OP_IMM and ops[1].imm == 1
                n = self._held(one, ops[0], vals) if less else None
        return 0

    @staticmethod
    def _compared(a, b, rec):
        for x, y in ((a, b), (b, a)):
            if of_object(x) and of_object(y) and x[:2] == y[:2] and x[3] == y[3] == 8 and x[2] < y[2]:
                rec.ends.setdefault(x[:3], set()).add(y[2])
            if of_object(x) and x[1] and not x[2] and x[3] == 8 and y is not None:
                if is_a(y, END) and y[0][1] == x[:2]:
                    rec.arrays.setdefault(x[:2], set()).add((y[0][2][1], y[0][3]))
                elif of_object(y) and y[0] == x[0] and y[1] == x[1][:-1] + (x[1][-1] + 8,) and not y[2] and y[3] == 8:
                    rec.ranges.setdefault(x[:2], set()).add((y[1], None))

    def _held(self, insn, op, vals):
        v = super()._held(insn, op, vals)
        if v is None and op.type == X86_OP_MEM:
            slot = self._place(insn, op, vals)
            v = vals.get(slot) if slot is not None else None
        return v

    def _value(self, insn, m, ops, vals):
        src = ops[1] if len(ops) > 1 else None
        if src is None:
            return vals["asked"] if m == "setne" and "asked" in vals else super()._value(insn, m, ops, vals)
        at_rip = src.type == X86_OP_MEM and src.mem.base == X86_REG_RIP and not src.mem.index
        if m == "mov" and at_rip and src.size == 8:
            g = insn.address - self.base + insn.size + src.mem.disp
            s = self.pe.section_of(g)
            return ((g, (), 0, 8, NONE) if self.globals else tagged(GLOBAL, g)) if s is not None and s.writable else None
        if m in ("movss", "movsx") and src.type == X86_OP_MEM and src.mem.base and not src.mem.index and not at_rip:
            v = vals.get(self._reg(insn, src.mem.base))
            if of_object(v) and v[3] == 8 and len(v[1]) <= 2:
                return step(v, src.mem.disp, src.size)
        held = vals.get(self._reg(insn, src.reg)) if src.type == X86_OP_REG and m in ("mov", "movzx", "movaps") else None
        if is_a(held, ANSWER) or is_a(held, BIT):
            return held                                 # however wide: what is asked is what a writer takes of it
        got = self._bit_of(insn, m, ops, vals) or self._times(insn, m, ops, vals)
        return got if got is not None else super()._value(insn, m, ops, vals)

    def _bit_of(self, insn, m, ops, vals):
        """One bit of a place's value, moved down and masked."""
        v = vals.get(self._reg(insn, ops[0].reg)) if ops[0].type == X86_OP_REG and ops[1].type == X86_OP_IMM else None
        if m == "shr" and of_object(v) and not v[2] and 0 < ops[1].imm < 8 * v[3]:
            return tagged(BITS, v[:2], v[3], ops[1].imm)
        if m == "and" and is_a(v, BITS) and ops[1].imm == 1:
            return tagged(BIT, *v[0][1:])
        return None

    def _times(self, insn, m, ops, vals):
        """A count times an element's size, the end of an array, or the bytes between two pointers of one object."""
        def times(v, k):
            if unknown(v) or v[:3] == (NUM, (), 0):
                return tagged(TIMES, None, k)           # an index times it: an element's distance from the first
            if is_a(v, TIMES):
                return tagged(TIMES, v[0][1], v[0][2] * k)
            return tagged(TIMES, v[:2], k) if of_object(v) and v[1] and not v[2] and v[3] <= 4 else None
        a = vals.get(self._reg(insn, ops[0].reg)) if ops[0].type == X86_OP_REG else None
        b = ops[1]
        if m == "imul" and len(ops) == 3 and ops[2].type == X86_OP_IMM and b.type == X86_OP_REG:
            return times(vals.get(self._reg(insn, b.reg)), ops[2].imm)
        if m == "shl" and b.type == X86_OP_IMM:
            return times(a, 1 << b.imm)
        if m == "lea" and b.mem.base and b.mem.index and not b.mem.disp:
            base, index = (vals.get(self._reg(insn, r)) for r in (b.mem.base, b.mem.index))
            if b.mem.base == b.mem.index:
                return times(base, 1 + b.mem.scale)
            for p, n in ((base, times(index, b.mem.scale)), (index, times(base, 1)) if b.mem.scale == 1 else (None, None)):
                if of_object(p) and p[1] and not p[2] and p[3] == 8 and n is not None and n[0][1] is not None:
                    return tagged(END, p[:2], n[0][1], n[0][2])
            return None
        if m == "add" and len(ops) == 2 and b.type != X86_OP_IMM:
            other = self._held(insn, b, vals)
            for n, p in ((a, other), (other, a)):
                if is_a(n, TIMES) and of_object(p) and p[1] and not p[2] and p[3] == 8:
                    return p if n[0][1] is None else tagged(END, p[:2], n[0][1], n[0][2])
        if m == "sub" and len(ops) == 2 and b.type != X86_OP_IMM:
            other = self._held(insn, b, vals)
            if of_object(a) and of_object(other) and a[0] == other[0] and a[1] and a[1] == other[1][:-1] + (other[1][-1] + 8,) \
                    and not a[2] and not other[2]:
                return tagged(SPAN, other[:2], a[:2])
        return None


def entry_of(v: Optional[Tuple]) -> Optional[str]:
    """The entry a value is: its name, None for one the function was given."""
    return v[0][1] if is_a(v, ENTRY) else None if of_object(v) and not v[1] and not v[2] else ELSEWHERE


# -- the readers, and who calls either ----------------------------------------------------------------
def named_calls(pe, decoder) -> List[Tuple[int, str, int]]:
    """(function called, the name in its rdx, the call's address) wherever `lea rdx, [a text]` runs straight on to a call or
    a tail jump."""
    out = []
    for s in pe.sections:
        if not (s.executable and s.raw_size):
            continue
        raw = bytes(pe.section_raw(s))
        at = raw.find(b"\x48\x8d\x15")
        while at >= 0:
            rva = s.rva + at
            name = pe.cstr(rva + 7 + int.from_bytes(raw[at + 3:at + 7], "little", signed=True))
            if name and NAME.match(name):
                for insn in decoder.disasm(raw[at + 7:at + 67], rva + 7):
                    m, ops = mnemonic(insn), insn.operands
                    if m in ("call", "jmp") and ops[0].type == X86_OP_IMM:
                        out.append((ops[0].imm, name, insn.address))
                    if m in ("call", "ret", "int3") or m.startswith("j") or any(
                            o.type == X86_OP_REG and _norm(insn.reg_name(o.reg)) == "rdx" for o in ops[:1]):
                        break
            at = raw.find(b"\x48\x8d\x15", at + 1)
    return out


def readers(pe, decoder, saves: Dict[int, str], calls: List[Tuple[int, str, int]]) -> Tuple[Dict[int, str], int]:
    """({function: the kind of value it reads back}, what each calls first): the small ones called with names the
    writers are called with that begin with one same call, each of the kind its names have in common."""
    kinds: Dict[str, Set[str]] = collections.defaultdict(set)
    for t, name, _at in calls:
        if t in saves:                                  # a number is read back as one, signed or not
            kinds[name].add(INT if saves[t] == UINT else saves[t])
    shared: Dict[int, Set[str]] = collections.defaultdict(set)
    for t, name, _at in calls:
        if t not in saves and name in kinds:
            shared[t].add(name)
    def first(fn: int) -> Optional[int]:
        code = small(pe, fn)
        return next((i.operands[0].imm for i in decoder.disasm(code, fn) if mnemonic(i) == "call" and i.operands[0].type == X86_OP_IMM), None) if code else None
    def kind(fn: int) -> Optional[str]:
        got = set.intersection(*(kinds[n] for n in shared[fn]))
        return got.pop() if len(got) == 1 else None
    finders: Dict[int, Set[int]] = collections.defaultdict(set)
    for fn in shared:
        if first(fn) is not None:
            finders[first(fn)].add(fn)
    finder, family = max(finders.items(), key=lambda x: (len({kind(f) for f in x[1]} - {None}), len(x[1])))
    return {fn: kind(fn) for fn in family if kind(fn) is not None}, finder


def form(pe, decoder, calls: List[Tuple[int, str, int]]) -> Format:
    """The save format of one exe. `calls`: named_calls'."""
    saves, maker, tag, node, places = writers(pe, decoder)
    loads, finder = readers(pe, decoder, saves, calls)
    return Format(saves, loads, maker, finder, tag, node, places)


# -- which functions are of one object ------------------------------------------------------------------
class Objects:
    """The objects the save functions save and load, each a set of (function, parameter), and what lies where in them."""

    def __init__(self, far: SaveWalks, near: SaveWalks, functions: Set[int]):
        self.far, self.near, self.functions = far, near, functions
        self.up: Dict[Tuple, Tuple] = {}
        self.called: Dict[Tuple, Dict[str, int]] = collections.defaultdict(dict)       # key: the names it is saved under
        every = [(fn, *k, at) for fn in sorted(far.walks) for k, at in far.walks[fn].given.items() if k[0] not in far.form.writers]
        rows = [r for r in every if r[1] in functions] + [(fn, *k, at) for fn in sorted(far.walks) for k, at in
                                                          far.walks[fn].likely.items() if k[0] in functions]
        self.others = [r for r in every if r[1] not in functions and r[0] in functions and r[2] == 0]      # to one that names nothing itself
        known = {(r[0], r[1], r[-1]) for r in rows}
        passed = []                                     # an object handed on with the entry the function was itself given
        for fn in sorted(functions):
            for (t, given, _g, _s), at in far.walks[fn].calls.items():
                if t in functions and any(v is not None and not v[1] and not v[2] and v[0] == 1 for v in given[1:]):
                    passed += [(fn, t, 0, given[0][:3], 1, None, at)] if given[0] is not None else []
                elif t in functions and (fn, t, at) not in known and given[0] is not None and (given[0][1] or given[0][2]):
                    passed.append((fn, t, 0, given[0][:3], 1, None, at))        # with an entry the walk does not know
        self.rows = rows + passed
        apart = {t for _fn, t, j, (_root, path, moved), _i, _name, _at in self.rows if not j and (path or moved)}
        self.begins = {(fn, t) for fn, t, j, (root, path, moved), _i, _name, _at in self.rows if not j and not root and not path
                       and not moved and t in apart and fn in functions and self._names(fn)}
        self._join()

    def find(self, k: Tuple) -> Tuple:
        while self.up.get(k, k) != k:
            k = self.up[k]
        return k

    def _union(self, a: Tuple, b: Tuple) -> bool:
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        self.up[max(a, b)] = min(a, b)
        return True

    @staticmethod
    def holder(fn: int, root: int) -> Tuple:
        return (fn, root) if root < len(PARAMS) else (0, root)

    def _join(self):
        """What is handed the same object is of one object: the object itself as it came, or what lies at one place of one;
        and two that save and load three names or more, each at the same place, and none at another. A function that saves more of
        its object than the one it hands it on to is of an object that BEGINS with that one's, where that one is handed
        objects elsewhere too, without what is more."""
        names = {(fn, 0): self._names(fn) for fn in sorted(self.functions)}
        for fn, _t, _j, (root, path, moved), _i, name, _at in self.rows:
            if name and not root and (path or moved) and (fn, 0) in names:
                names[fn, 0][f"<{name}>"].add(path + (moved,))
        more = True
        while more:
            more, at = False, {}
            for fn, t, j, (root, path, moved), _i, _name, _at in self.rows:
                h = self.find(self.holder(fn, root))
                k = (t, j)
                if not j and not root and (fn, t) in self.begins:
                    path = ("begins",)
                if not path and not moved:
                    more |= self._union(h, k)
                elif (h, path, moved) in at:
                    more |= self._union(at[h, path, moved], k)
                else:
                    at[h, path, moved] = k
            whole: Dict[Tuple, Dict[str, Set[Tuple]]] = collections.defaultdict(lambda: collections.defaultdict(set))
            for k, by in names.items():
                for n, places in by.items():
                    whole[self.find(k)][n] |= places
            keys = sorted(whole)
            for i, a in enumerate(keys):
                for b in keys[i + 1:]:
                    both = set(whole[a]) & set(whole[b])
                    if sum(whole[a][n] == whole[b][n] and len(whole[a][n]) == 1 for n in both) > 2 and \
                            all(n[0] == "<" or whole[a][n] & whole[b][n] for n in both):
                        more |= self._union(a, b)

    def _names(self, fn: int) -> Dict[str, Set[Tuple]]:
        """{a name: where in its first parameter's object the function itself saves it from or loads it to}."""
        out: Dict[str, Set[Tuple]] = collections.defaultdict(set)
        for (root, path, _g), uses in self.near.walks[fn].uses.items():
            for use, _w in uses:
                if root == 0 and path and name_of(use):
                    out[name_of(use)].add(path)
        return out

    def groups(self) -> Dict[Tuple, List[int]]:
        """An object's key -> the save functions its first parameter is one of."""
        out: Dict[Tuple, List[int]] = collections.defaultdict(list)
        for fn in sorted(self.functions):
            out[self.find((fn, 0))].append(fn)
        return dict(out)


def name_of(use: str) -> Optional[str]:
    """The name a use says a value is saved under or loaded by."""
    parts = use.removeprefix("set ").split(" ")
    return parts[2] if len(parts) > 2 and parts[0] == SAVED else None
