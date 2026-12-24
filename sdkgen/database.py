# SPDX-License-Identifier: MIT
"""Where the running game keeps its database, and how a record says its type (roadmap 3.15, step 4).

The exe declares the record types (`schemas`); the records themselves come from the game's data files, which this
project does not read. What the exe says of them is how they lie in memory once loaded and how its own code finds
them, and that is all a mod needs to reach every one:

- a DATABASE holds CATEGORIES, 0x58 bytes each, in the order of the hashes of their names ("Quest/Quests");
- a category holds RECORDS, 0x28 bytes each, in the order of the hashes of theirs, and names the path of the type
  they have; a record points back at its category;
- a MODULE is a database of one name ("GameDatabase") and the list of the record types its categories may have. The
  exe holds a table of them, `{name*, types function*, enums function*}`; the first function fills a static row with
  the addresses of the types and returns it with its length;
- once a database is loaded, the BINDER asks, for each category that holds something, which type of its module
  has the category's path, and stores that type in the category. So a record in memory says its own type;
- one manager, a static object, holds the game's database. Its last virtual function then looks up 1,260 categories
  by name and keeps each in a global of its own.

Nothing here is read by shape alone. The lists come from running the game's functions, and the binder, the lookup and
the function that fills the globals are run on a database made up here, laid out as `DATABASE`, `CATEGORY` and
`RECORD` say: what they find, and where they store it, is what holds the layout to each exe.
"""

from __future__ import annotations

import json
import re
import struct
import zlib
from collections import Counter
from typing import Callable, Dict, FrozenSet, Iterator, List, NamedTuple, Optional, Tuple

from .emulate import EmuError, Program
from .insns import Insn
from .schemas import KINDS, Classes, exe_hash
from .startup import After, Memory

# The offsets of what the headers declare, in bytes; "size" is the size of one.
DATABASE = {"count": 0x48, "categories": 0x50}
CATEGORY = {"name": 0, "path": 8, "database": 0x18, "type": 0x20, "records": 0x28, "first_record": 0x38,
            "structs": 0x40, "first_struct": 0x48, "hash": 0x50, "size": 0x58}
RECORD = {"settings": 0, "flags": 1, "hash": 4, "descriptors": 8, "values": 0x10, "category": 0x18, "name": 0x20,
          "size": 0x28}
DESCRIPTOR = {"hash": 0, "sorted": 4, "own": 8, "place": 9, "type": 0xA, "count": 0xC, "first": 0xE, "size": 0x10}
MODULE = 0x18                           # one of the table: its name, the function of its types, that of its enums

OUT, MADE, MANAGER = 0x20000, 0x600000000000, 0x610000000000
STEPS = 1 << 23
SLOTS = 16                              # virtual functions a manager may have before the one that keeps categories
LEAST = 100                             # categories the function that keeps them all looks up, at the least
UNBOUND, BOUND = 1, 2                   # a setting's state once the binder has compared it with a record's
PASSED = 0x280                          # flags of a setting the binder does not compare
TRIED = 6                               # record types the binder is tried on
NUMBER = {v: k for k, v in KINDS.items()}

# lea rax, [type]; mov [slot], rax
_LISTED = re.compile(rb"(?=\x48\x8D\x05(....)\x48\x89\x05(....))", re.S)
# mov rdx, rax; mov rcx, r11; call lookup; mov [global], rax; test rax, rax; jne
_KEPT = re.compile(rb"\x48\x8B\xD0\x49\x8B\xCB\xE8(....)\x48\x89\x05....\x48\x85\xC0\x75", re.S)
_LEA = re.compile(rb"(?=[\x48\x4C]\x8D[\x05\x0D\x15\x1D\x25\x2D\x35\x3D](....))", re.S)       # lea r64, [rip + d]
_NAME = re.compile(r"\w+\Z")


class DatabaseError(Exception):
    """The exe's database is not laid out as this module reads it."""


class Module(NamedTuple):
    name: str
    types_at: int                       # the function that returns its types
    enums_at: int
    types: List[int]                    # the record types' addresses, in its own order


class Made:
    """A database made up here. `categories`: (name, type path, the settings of its records as (hash, type number,
    how many) rows, the names of its records)."""

    def __init__(self, categories: List[Tuple[str, str, List[Tuple[int, int, int]], List[str]]], hash_of: Callable[[str], int]):
        self.blocks: List[Tuple[int, bytes]] = []
        self.categories: Dict[str, int] = {}                 # name -> address
        self.records: Dict[Tuple[str, str], int] = {}        # (category, name) -> address
        self.end = MADE + 0x100
        texts: Dict[str, int] = {}

        def text(t: str) -> int:
            if t not in texts:
                texts[t] = self._add(t.encode("ascii") + b"\0")
            return texts[t]
        ordered = sorted(categories, key=lambda c: hash_of(c[0]))
        first = self._room(CATEGORY["size"] * len(ordered))
        for k, (name, path, rows, records) in enumerate(ordered):
            at = self.categories[name] = first + k * CATEGORY["size"]
            sort = sorted((h, i) for i, (h, _kind, _many) in enumerate(rows))
            table = self._add(b"".join(struct.pack("<IIBBBBHH", h, sort[i][0], i, sort[i][1], kind, 0, many, 8 * i)
                                       for i, (h, kind, many) in enumerate(rows)))
            rest = sorted(records, key=hash_of)
            home = self._room(RECORD["size"] * len(rest))
            for i, r in enumerate(rest):
                where = self.records[name, r] = home + i * RECORD["size"]
                self._put(where, RECORD, {"settings": (1, len(rows)), "flags": (1, 2), "hash": (4, hash_of(r)),
                                          "descriptors": (8, table), "values": (8, 0), "category": (8, at), "name": (8, text(r))})
            self._put(at, CATEGORY, {"name": (8, text(name)), "path": (8, text(path)), "database": (8, MADE), "type": (8, 0),
                                     "records": (4, len(rest)), "first_record": (8, home), "structs": (4, 0),
                                     "first_struct": (8, 0), "hash": (4, hash_of(name))})
        self._put(MADE, DATABASE, {"count": (4, len(ordered)), "categories": (8, first)})

    def _room(self, size: int) -> int:
        at, self.end = self.end, self.end + (size + 15 & ~15)
        return at

    def _add(self, data: bytes) -> int:
        at = self._room(len(data))
        self.blocks.append((at, data))
        return at

    def _put(self, at: int, layout: Dict[str, int], values: Dict[str, Tuple[int, int]]) -> None:
        self.blocks += [(at + layout[k], v.to_bytes(size, "little")) for k, (size, v) in values.items()]

    def give(self, p: Program) -> Program:
        for at, data in self.blocks:
            p.put_bytes(at, data)
        return p


def _code(pe) -> Iterator[Tuple[int, bytes]]:
    return ((s.rva, pe.section_raw(s)) for s in pe.sections if s.executable and s.raw_size)


def _to(at: int, d: bytes) -> int:
    return at + struct.unpack("<i", d)[0]


def leas(pe, targets) -> List[Tuple[int, int]]:
    """(place, target) of every `lea r64, [rip + d]` of one of `targets`."""
    return [(rva + m.start(), t) for rva, raw in _code(pe) for m in _LEA.finditer(raw)
            if (t := _to(rva + m.start() + 7, m.group(1))) in targets]


def pointers(pe, targets) -> List[Tuple[int, int]]:
    """(place, target) of every aligned 8 bytes of the image's data that hold the address of one of `targets`."""
    wanted = {pe.image_base + t: t for t in targets}
    return [(s.rva + 8 * i, wanted[v]) for s in pe.sections if not s.executable and s.raw_size
            for i, (v,) in enumerate(struct.iter_unpack("<Q", pe.section_raw(s)[:s.raw_size & ~7])) if v in wanted]


def listed(pe, types: FrozenSet[int]) -> Dict[int, int]:
    """{a slot: the record type whose address the code stores there}: the rows the modules' functions return."""
    out = {}
    for rva, raw in _code(pe):
        for m in _LISTED.finditer(raw):
            t = _to(rva + m.start() + 7, m.group(1))
            if t in types:
                out[_to(rva + m.start() + 14, m.group(2))] = t
    return out


def _returned(pe, memory: Memory, quiet, f: int) -> Optional[List[int]]:
    """The addresses a module's function returns: how many through rcx, where they lie through rdx."""
    p = After(pe, memory, quiet, {})
    p.reg.update(rcx=OUT, rdx=OUT + 8)
    try:
        p.call(f)
        row = p.load(OUT + 8, 8)
        return [p.load(row + 8 * i, 8) - p.base for i in range(p.load(OUT, 4))]
    except EmuError:
        return None


def modules(pe, memory: Memory, quiet, types: FrozenSet[int]) -> Tuple[int, List[Module]]:
    """(where the table of modules lies, the modules)."""
    slots = listed(pe, types)
    starts = {s for s in slots if s - 8 not in slots}
    known = {}
    for at, _row in leas(pe, starts):
        f = pe.function_of(at)
        if f is not None and f[0] not in known:
            known[f[0]] = _returned(pe, memory, quiet, f[0])
    known = {f: got for f, got in known.items() if got and types.issuperset(got)}
    places = sorted(at for at, _f in pointers(pe, known))
    if not places:
        raise DatabaseError("no table names the record types' lists")
    table, out = places[0] - 8, []
    while True:
        at = table + MODULE * len(out)
        name, f, g = (pe.ptr_rva(at + 8 * i) for i in range(3))
        text = pe.cstr(name) if name is not None else None
        if not text or not _NAME.match(text) or f is None or g is None or not (pe.is_exec(f) and pe.is_exec(g)):
            break
        got = _returned(pe, memory, quiet, f)
        if got is None or not types.issuperset(got):
            raise DatabaseError(f"{text}: its types are not known")
        out.append(Module(text, f, g, got))
    if places != [table + MODULE * i + 8 for i, m in enumerate(out) if m.types]:
        raise DatabaseError("the lists of record types lie in more than one table")
    return table, out


def _call(pe, memory: Memory, quiet, insns, made: Made, f: int, rcx: int, rdx: int, more=()) -> After:
    p = made.give(After(pe, memory, quiet, insns))
    for at, data in more:
        p.put_bytes(at, data)
    p.reg.update(rcx=rcx, rdx=rdx)
    p.call(f, STEPS)
    return p


def lookup(pe) -> Tuple[int, int]:
    """(the function that keeps the categories in globals, the one it finds each with)."""
    c = Counter()
    for rva, raw in _code(pe):
        for m in _KEPT.finditer(raw):
            f = pe.function_of(rva + m.start())
            if f is not None:
                c[f[0], _to(rva + m.end(1), m.group(1))] += 1
    big = [k for k, n in c.items() if n >= LEAST]
    if len(big) != 1:
        raise DatabaseError(f"{len(big)} functions keep the database's categories")
    return big[0]


def manager(pe, keeper: int) -> int:
    """The static object whose table holds `keeper`: `lea r, [table]`, then `mov [object], r`."""
    found = set()
    tables = {at - 8 * k for at, _f in pointers(pe, {keeper}) for k in range(SLOTS)}
    decoder = Program(pe).md
    for at, _t in leas(pe, tables):
        reg = None
        for insn in decoder.disasm(pe.read(at, 64), at, 12):
            ops = insn.operands
            if reg is None:
                reg = ops[0].reg
            elif insn.mnemonic == "mov" and "[rip" in insn.op_str.split(",")[0] and ops[1].type == 1 and ops[1].reg == reg:
                found.add(insn.address + insn.size + ops[0].mem.disp)
                break
    if len(found) != 1:
        raise DatabaseError(f"{len(found)} objects hold the function that keeps the categories")
    return found.pop()


class Keeping(After):
    """The function that keeps the categories, run on a manager whose every 8 bytes are a number of their own and
    a database that has every category it is asked for, each empty: what it asks for, by name, and of which database."""

    def __init__(self, pe, memory: Memory, quiet, hash_at: int, hash_of: Callable[[str], int], find: int):
        super().__init__(pe, memory, quiet, {})
        self.hash_of = hash_of
        self.hash_at, self.find = hash_at, find
        self.asked = ""                                      # the text hashed last
        self.found: Dict[int, str] = {}                      # the address handed out for a category -> its name
        self.databases = set()

    def _bytes(self, addr: int, size: int) -> List[Optional[int]]:
        if MANAGER <= addr < MANAGER + 0x1000 and addr not in self.mem:
            at, k = addr - MANAGER & ~7, addr & 7
            return (list(struct.pack("<Q", MANAGER + 0x1000 + at)[k:]) + [None] * size)[:size]
        if MADE <= addr < MADE + (CATEGORY["size"] << 16) and addr not in self.mem:
            return [0] * size
        return super()._bytes(addr, size)

    def _target(self, insn) -> Optional[int]:
        to = super()._target(insn)
        if to == self.hash_at:
            text = self.pe.cstr(self.reg["rcx"] - self.base)
            if text and not self.reg["r8"] & 0xFFFFFFFF:
                self.asked = text
        if to != self.find:
            return to
        if self.load(self.reg["rdx"], 4) != self.hash_of(self.asked):
            raise EmuError("a category asked for by another hash than the last made")
        self.databases.add(self.reg["rcx"] - MANAGER - 0x1000)
        self.reg["rax"] = MADE + CATEGORY["size"] * len(self.found)
        self.found[self.reg["rax"]] = self.asked
        return None


def kept(pe, memory: Memory, quiet, keeper: int, hash_at: int, hash_of, find: int) -> Tuple[int, Dict[str, int]]:
    """(where in the manager the database's address is, {a category's name: the global it is kept in})."""
    p = Keeping(pe, memory, quiet, hash_at, hash_of, find)
    p.reg.update(rcx=MANAGER, rdx=0)
    p.call(keeper, STEPS)
    out: Dict[str, int] = {}
    for at in sorted(a for a in p.written if not a % 8 and 0 <= a - p.base < pe.size_of_image):
        name = p.found.get(p.load(at, 8)) if all(at + i in p.written for i in range(8)) else None
        if name is not None:
            out[name] = at - p.base
    if len(p.databases) != 1 or len(out) != len(set(p.found.values())):
        raise DatabaseError(f"{len(p.found)} categories of {len(p.databases)} databases are looked up, {len(out)} kept")
    return p.databases.pop(), out


def finds(pe, memory: Memory, quiet, hash_of, f: int, names: List[str]) -> bool:
    """Does `f`, given a database and the address of a name's hash, return the category of that name, or null?"""
    made = Made([(n, "", [], []) for n in names[1:]], hash_of)
    insns: Dict[int, Insn] = {}
    try:
        got = [_call(pe, memory, quiet, insns, made, f, db, OUT, [(OUT, struct.pack("<I", hash_of(n)))]).reg["rax"]
               for db, n in [(MADE, n) for n in names] + [(0, names[1])]]
    except EmuError:
        return False
    return got == [0] + [made.categories[n] for n in names[1:]] + [0]


def finds_record(pe, f: int) -> bool:
    """Does `f`, given the address of a reference (a record's hash, then its category's) and a category, return that category's record of
    that hash, or null?"""
    names, hash_of = ["Absent", "One", "Two", "Three", "Four", "Five", "Six"], lambda t: zlib.crc32(t.encode("ascii"))
    made = Made([("Some/Category", "", [], names[1:]), ("Other/Category", "", [], names[:1])], hash_of)
    at, insns = made.categories["Some/Category"], {}
    try:
        for n, category in [(n, at) for n in names] + [(names[1], 0)]:
            p = made.give(Program(pe, None, insns))
            p.put_bytes(OUT, struct.pack("<II", hash_of(n), hash_of("Some/Category")))
            p.reg.update(rcx=OUT, rdx=category)
            p.call(f, STEPS)
            if p.reg["rax"] != (made.records.get(("Some/Category", n), 0) if category else 0):
                return False
    except EmuError:
        return False
    return True


def binder(pe, memory: Memory, quiet, hash_of, table: int, module: Module, samples: List[Dict]) -> int:
    """The function that stores each category's type, among those that load the table of modules. `samples`: record
    types with settings, as {"at", "path", "settings_at", "rows"}, `rows` the (hash, type number, how many) of each
    setting. Of each, one category holds a record as declared, and one a record whose first setting has another type."""
    made = Made([(f"{kind}/{i}", s["path"], [(h, t % 3 + 1 if kind == "Odd" and not k else t, n)
                                             for k, (h, t, n) in enumerate(s["rows"])], ["One"])
                 for i, s in enumerate(samples) for kind in ("Good", "Odd") if kind == "Good" or i % 2], hash_of)
    found = []
    for f in sorted({row[0] for at, _t in leas(pe, {table + 8 * i for i in range(3)}) if (row := pe.function_of(at))}):
        p = made.give(After(pe, memory, quiet, {}))
        p.put_bytes(OUT, module.name.encode("ascii") + b"\0")
        p.reg.update(rcx=OUT, rdx=MADE)
        try:
            p.call(f, STEPS)
            types = {n: p.load(at + CATEGORY["type"], 8) for n, at in made.categories.items()}
            states = [[p.load(p.base + s["settings_at"] + 0x48 * k + 0x30, 4) for k in range(len(s["rows"]))] for s in samples]
        except EmuError:
            continue
        if all(types[n] == p.base + samples[int(n.split("/")[1])]["at"] for n in types) and \
                states == [[UNBOUND if i % 2 and not k else BOUND for k in range(len(s["rows"]))] for i, s in enumerate(samples)]:
            found.append(f)
    if len(found) != 1:
        raise DatabaseError(f"{len(found)} functions store a category's type")
    return found[0]


def _samples(types: List[Dict], module: Module, hash_of) -> List[Dict]:
    """Record types of a module the binder is tried on: a few settings each, no parent, no group's bounds, none it
    passes over (two flags of a setting)."""
    of = frozenset(module.types)
    out = []
    for t in types:
        rows = t["settings"]
        if int(t["at"], 16) in of and 2 <= len(rows) <= 6 and not t["parent"] and \
                not any("group" in s or s["flags"] & PASSED for s in rows):
            out.append({"at": int(t["at"], 16), "path": t["path"], "settings_at": int(t["settings_at"], 16),
                        "rows": [(hash_of(s["name"]), NUMBER[s["type"]], 1 if s.get("count", 1) == "any" else s.get("count", 1))
                                 for s in rows]})
    return out[::max(1, len(out) // TRIED)][:TRIED]


def read(pe, memory: Memory, quiet, hash_at: int, types: List[Dict]) -> Dict:
    """`database.json`'s content. `types` as schemas.json has them, `hash_at` the exe's hash of a text."""
    of_text = Classes(exe_hash(pe, hash_at))
    hash_of = of_text.hash
    names = {int(t["at"], 16): f"{t['path']}/{t['name']}" for t in types}
    table, found = modules(pe, memory, quiet, frozenset(names))
    keeper, find = lookup(pe)
    if not finds(pe, memory, quiet, hash_of, find, ["Nothing", "Quest/Quests", "A", "Bb/Cc", "Zz"]):
        raise DatabaseError(f"{find:#x} finds no category")
    off, globals_ = kept(pe, memory, quiet, keeper, hash_at, hash_of, find)
    at = manager(pe, keeper)
    return {"database": f"{at + off:#x}", "manager": f"{at:#x}",
            "hash": {"at": f"{hash_at:#x}", "classes": [of_text.of(chr(c)) for c in range(0x20, 0x7F)]},
            "find": f"{find:#x}",
            "bind": f"{binder(pe, memory, quiet, hash_of, table, found[0], _samples(types, found[0], hash_of)):#x}",
            "modules_at": f"{table:#x}",
            "modules": [{"name": m.name, "types_at": f"{m.types_at:#x}", "enums_at": f"{m.enums_at:#x}",
                         "types": [names[t] for t in m.types]} for m in found],
            "kept_by": f"{keeper:#x}", "categories": {n: f"{globals_[n]:#x}" for n in sorted(globals_)}, "read_as": {}}


def dump(doc: Dict, head: Dict) -> str:
    """`database.json`'s text: one line for each module's types, for each category and for what its records are read as (categories.py)."""
    out = [f' "{k}": {json.dumps(v)},' for k, v in list(head.items()) + list(doc.items()) if k not in ("modules", "categories", "read_as")]
    out.append(' "modules": [\n' + ",\n".join("  " + json.dumps(m, separators=(",", ":")) for m in doc["modules"]) + "\n ],")
    keyed = [f' "{k}": {{\n' + ",\n".join(f"  {json.dumps(n)}: {json.dumps(v)}" for n, v in doc[k].items()) + "\n }" for k in ("categories", "read_as")]
    return "\n".join(["{"] + out + [",\n".join(keyed), "}", ""])


def hasher(doc: Dict) -> Callable[[str], int]:
    """The exe's hash of a name, from the character classes `database.json` keeps."""
    classes = doc["hash"]["classes"]
    return Classes(lambda ch: classes[ord(ch) - 0x20]).hash


def agree(a: Dict, b: Dict) -> bool:
    """Do two builds say the same of the database? Everything but the addresses."""
    return neutral(a) == neutral(b)


def neutral(d: Dict) -> Tuple:
    return d["hash"]["classes"], [(m["name"], m["types"]) for m in d["modules"]], sorted(d["categories"]), \
        {c: sorted(by) for c, by in d["read_as"].items()}, int(d["database"], 16) - int(d["manager"], 16)


def compare_line(a: Dict, b: Dict) -> str:
    """The cross-build report's row."""
    n = sum(len(m["types"]) for m in a["modules"])
    return f"| The database's modules, the types they list and its kept categories (roadmap 3.15) | " \
           f"{'alike' if agree(a, b) else 'DIFFER'}: {len(a['modules'])} modules, {n} types, {len(a['categories'])} categories |"


def report_lines(doc: Dict, types: List[Dict]) -> List[str]:
    every = {f"{t['path']}/{t['name']}" for t in types}
    listed_ = {t for m in doc["modules"] for t in m["types"]}
    return ["", "## The database in memory (roadmap 3.15)", "",
            f"The game's database lies at `[{doc['database']}]` once loaded. {len(doc['modules'])} modules list the record types: "
            + ", ".join(f"{m['name']} {len(m['types'])}" for m in doc["modules"])
            + f"; {len(every - listed_)} types are in none. {len(doc['categories'])} categories are kept in globals of their own."]
