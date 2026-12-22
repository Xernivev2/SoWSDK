# SPDX-License-Identifier: MIT
"""The functions that return one setting of a database record, found by running them (roadmap 3.15, step 2).

The game reads a record through small functions, one for each setting: handed the record in rcx, each asks for
the setting's place by the index its declaration holds once the database is loaded, or by its hash before, and
returns its value or a default. MSVC inlines the parts differently from one to the next, so what a function
does is not read from its shape: it is run (emulate.Program) on a record made up here, and what it returns says
what it is.

A RECORD, as the game's own lookups read it: a byte, how many settings it holds; a byte of flags (1: its
descriptors lie in the order of their hashes; 0x10: its values lie as its type's struct would); at +8 the DESCRIPTORS, 16 bytes each (the hash, the type at +0xA in the low 6
bits, how many values at +0xC, the first one's place at +0xE); at +0x10 the VALUES, 8 bytes a place, a bool one
bit of a place's low 32 (its place counts bits). The made-up record holds every setting of one type, each value
different, and the type's declarations are as the initializers left them, their state and index as the game
sets them.

A function is the getter of setting S of type T where its own code, or a function without a frame it calls, loads T's
declarations and each of six runs (the values two ways; by index and by hash;
rdx 0 and 1) ends, reads one place of the values, S's, and returns what lies there as S's type is returned: a
bit in al, a float in xmm0, an int in eax, an enum's value where the record holds its name's hash, else 8 bytes in
rax. With a setting of several values rdx picks one ("element"), or the first is always returned. The bytes are read
wherever they may begin an instruction (a byte of `mov rbp, rcx` is a jmp's), so a function may seem to load several types:
it is asked of each, given no other's declarations, and is a getter where one alone answers.

A getter also returns the default the exe declares where the record lacks the setting (`honest`): two functions of each
exe that ask a yes or no of a setting left the value read under their answer, and passed every run but this. Nothing is
said of a function that ends no run, reads two settings or returns something made from one: the game has many, and they
are no getters.
"""

from __future__ import annotations

import bisect
import re
import struct
from collections import defaultdict
from typing import Dict, Iterator, List, NamedTuple, Optional, Set, Tuple

from .emulate import EmuError, Program
from .insns import Insn
from .schemas import KINDS, SETTING_SIZE, TEXTS
from .startup import After, Memory

RECORD, DESCRIPTORS, VALUES, POINTED = 0x500000000000, 0x510000000000, 0x520000000000, 0x530000000000
STEPS = 1 << 18                         # an enum's getter first hashes the names of all its values
LEAF = 0x40                             # a function without a .pdata row that loads a type's declarations is no longer
RUNS = ((2, 0, 0), (2, 1, 0), (0, 0, 0), (0, 1, 0), (2, 0, 1), (0, 1, 1))      # (state, which values, rdx)
UNBOUND, BOUND = 1, 2                   # a declaration's state once a database is loaded: 2, its index is the database's
NUMBER = {v: k for k, v in KINDS.items()}

_LOAD = re.compile(rb"[\x48\x4C]\x8B[\x05\x0D\x15\x1D\x25\x2D\x35\x3D](....)", re.S)       # mov r64, [rip + d]
_BRANCH = re.compile(rb"(?=[\xE8\xE9](....))", re.S)                                      # call or jmp rel32


class Getter(NamedTuple):
    at: int                             # where the function starts
    type: int                           # the record type's place in the list
    setting: int                        # the setting's place in the type
    element: bool                       # rdx picks one of the setting's values


class Record:
    """A record that holds every setting of one type, and the type's declarations."""

    def __init__(self, t: Dict, hashes: List[int], enums: Dict[str, List]):
        self.settings, self.enums = t["settings"], enums
        by_hash = sorted(range(len(hashes)), key=lambda i: hashes[i])
        self.places: Dict[int, Tuple[int, int]] = {}                   # place of the values -> (setting, which one)
        rows, at = b"", 0
        for i in by_hash:
            s = self.settings[i]
            many = 1 if s.get("count", 1) == 1 else 2
            rows += struct.pack("<IIBBBBHH", hashes[i], 0, 0, 0, NUMBER.get(s.get("type"), 0), 0, many,
                                at * 32 if s.get("type") == "bool" else at)
            self.places.update({at + j: (i, j) for j in range(many)})
            at += many
        self.descriptors = rows
        self.index = {i: k for k, i in enumerate(by_hash)}
        self.hashes = hashes

    def holds(self, place: int, which: int) -> int:
        """The 8 bytes of a place, one way (0) or the other (1)."""
        i, j = self.places.get(place, (None, 0))
        if i is None:
            return 0
        s = self.settings[i]
        if s.get("type") == "bool":
            return 0xFFFFFFFF * which
        if s.get("type") == "enum":
            return self.enumerator(s, j ^ which)[0]
        return POINTED + (place + 1 << 12) + (which << 11)

    def enumerator(self, s: Dict, k: int) -> Tuple[int, int]:
        """(hash, value) of the k-th value of a setting's enum."""
        values = self.enums.get(s.get("enum")) or [(0, 0)]
        return values[k % len(values)]

    def declared(self, state: int) -> bytes:
        """The type's declarations, bound to this record's places (state 2) or not (0)."""
        return b"".join(struct.pack("<4Q6I2Q", 0, 0, 0, 0, h, NUMBER.get(s.get("type"), 0), 1, s.get("flags", 0) & 0xFFFFFFFF,
                                    state, 0, 0, self.index[i] & 0xFF) for i, (s, h) in enumerate(zip(self.settings, self.hashes)))

    def returned(self, p: "Handed", place: int, which: int) -> bool:
        """Did the run return what lies in the place, as a setting of its type is returned?"""
        i, j = self.places[place]
        s, v, rax = self.settings[i], self.holds(place, which), p.reg["rax"]
        kind = s.get("type")
        if kind == "bool":
            return rax & 0xFF == which
        if kind == "float":
            return p.xmm.get("xmm0", [None])[:4] == list(struct.pack("<I", v & 0xFFFFFFFF))
        if kind == "int":
            return rax & 0xFFFFFFFF == v & 0xFFFFFFFF
        if kind == "enum":
            return rax & 0xFFFFFFFF == self.enumerator(s, j ^ which)[1] & 0xFFFFFFFF
        return rax == v


class Handed(Program):
    """A function run on a made-up record: blocks of memory it may read, and which places of the values it did."""

    def __init__(self, pe, insns: Dict[int, Insn], quiet, record: Record, which: int, blocks: List[Tuple[int, bytes]]):
        super().__init__(pe, None, insns, True, quiet)
        self.record, self.which, self.blocks = record, which, blocks
        self.read: Set[int] = set()

    def _bytes(self, addr: int, size: int) -> List[Optional[int]]:
        if VALUES <= addr < POINTED:
            place, at = divmod(addr - VALUES, 8)
            self.read.add(place)
            return (list(struct.pack("<Q", self.record.holds(place, self.which))[at:]) + [None] * size)[:size]
        for lo, data in self.blocks:
            if lo <= addr < lo + len(data):
                return (list(data[addr - lo:addr - lo + size]) + [None] * size)[:size]
        return super()._bytes(addr, size)


def loads(pe, types: Dict[int, int]) -> Iterator[Tuple[int, int]]:
    """(place, type) of every `mov r64, [rip + d]` of the code that loads a type's declarations."""
    for s in pe.sections:
        if s.executable and s.raw_size:
            for m in _LOAD.finditer(pe.section_raw(s)):
                t = types.get(s.rva + m.end() + struct.unpack("<i", m.group(1))[0])
                if t is not None:
                    yield s.rva + m.start(), t


def candidates(pe, types: Dict[int, int]) -> Dict[int, List[int]]:
    """{function: the types whose declarations it may load}, itself or through a leaf it may call or jump to."""
    branches: Dict[int, List[int]] = defaultdict(list)
    for s in pe.sections:
        if s.executable and s.raw_size:
            for m in _BRANCH.finditer(pe.section_raw(s)):
                to = s.rva + m.start() + 5 + struct.unpack("<i", m.group(1))[0]
                if 0 < to < pe.size_of_image and pe.is_exec(to):
                    branches[to].append(s.rva + m.start())
    starts = sorted(branches)

    def start(at: int) -> Optional[int]:
        row = pe.function_of(at)
        if row is not None:
            return row[0]
        i = bisect.bisect_right(starts, at) - 1
        return starts[i] if i >= 0 and at - starts[i] < LEAF else None
    found: Dict[int, Set[int]] = defaultdict(set)
    for at, t in loads(pe, types):
        f = start(at)
        if f is None:
            continue
        found[f].add(t)
        if pe.function_of(f) is None:
            for site in branches[f]:
                g = start(site)
                if g is not None:
                    found[g].add(t)
    return {f: sorted(ts) for f, ts in sorted(found.items())}


def read(pe, types: List[Dict], enums: List[Dict], hash_of, quiet) -> List[Getter]:
    """The getters of an image, by address. `types` and `enums` as schemas.json has them, `hash_of` the hash of a name,
    `quiet` the functions a run passes over (startup.notifiers)."""
    values = {e["name"]: [(hash_of(n), v) for n, v in e["values"]] for e in enums}
    rows = {int(t["at"], 16): k for k, t in enumerate(types) if t["settings"]}
    records: Dict[int, Record] = {}
    insns: Dict[int, Insn] = {}
    out = []
    for f, ks in candidates(pe, rows).items():
        answers = []
        for k in ks:
            if k not in records:
                records[k] = Record(types[k], [hash_of(s["name"]) for s in types[k]["settings"]], values)
            got = _setting(pe, f, types[k], records[k], insns, quiet)
            if got is not None:
                answers.append(Getter(f, k, *got))
        if len(answers) == 1:
            out += answers
    return out


def honest(pe, memory: Memory, types: List[Dict], enums: List[Dict], got: List[Getter], quiet) -> List[Getter]:
    """Those of the getters that also return the default the exe declares where the record lacks the setting. A function
    that asks something of a setting, and leaves what it read in the register, is none: "is this level between the two the
    record gives" returns the lower one's bits under its yes. `memory`: what the initializers left (startup.run)."""
    values = {e["name"]: dict(e["values"]) for e in enums}
    insns: Dict[int, Insn] = {}
    return [g for g in got if _defaulted(pe, memory, types[g.type], g, values, insns, quiet)]


def _defaulted(pe, memory: Memory, t: Dict, g: Getter, enums: Dict[str, Dict[str, int]], insns: Dict[int, Insn], quiet) -> bool:
    s = t["settings"][g.setting]
    kind, v = s["type"], s.get("default")
    row = pe.image_base + int(t["settings_at"], 16) + SETTING_SIZE * g.setting
    p = After(pe, memory, quiet, insns)
    p.put_bytes(RECORD, struct.pack("<BB6x4Q", 0, 1, DESCRIPTORS, VALUES, 0, 0))              # it holds no setting
    p.put_bytes(row + 0x30, struct.pack("<I", UNBOUND))
    p.reg.update(rcx=RECORD, rdx=0)
    try:
        p.call(g.at, STEPS)
        if kind in TEXTS:                                # null where the declaration has none
            at, rax = p.load(row + 0x10, 8), p.reg["rax"]
            return p.text(rax) == p.text(at) if at and rax else at == rax
    except EmuError:
        return False
    if kind == "float":
        return p.xmm.get("xmm0", [None])[:4] == list(struct.pack("<f", v or 0.0))
    if isinstance(v, str):
        v = enums[s["enum"]].get(v, 0) if "enum" in s else 0
    register, size = RETURNED.get(kind, ("rax", 8))
    return (p.reg[register] ^ int(v if kind in RETURNED and v else 0)) & (1 << 8 * size) - 1 == 0


def attach(types: List[Dict], got: List[Getter]):
    """Put the getters into schemas.json's types: a setting's "getters", and its "element_getters", where rdx picks."""
    for g in got:
        types[g.type]["settings"][g.setting].setdefault("element_getters" if g.element else "getters", []).append(f"{g.at:#x}")


RETURNED = {"bool": ("rax", 1), "int": ("rax", 4), "enum": ("rax", 4), "float": ("xmm0", 4)}


def returns(types: List[Dict]) -> Dict[int, Tuple[str, str, int]]:
    """{a getter of a whole setting, or of a list's first value: (`AI.BandType.BandData`, the register, how many
    bytes)}, from schemas.json's types: what the walk of the classes' functions follows (objwalk.py)."""
    return {int(f, 16): (f"{t['path']}.{s['name']}",) + RETURNED.get(s["type"], ("rax", 8))
            for t in types for s in t["settings"] for f in s.get("getters", [])}


def record_types(types: List[Dict]) -> Dict[int, str]:
    """{a getter: the type whose records it reads, `Combat.Hit/Hit`}: what a pointer handed to one leads to (recordtypes.py)."""
    return {int(f, 16): f"{t['path']}/{t['name']}" for t in types for s in t["settings"]
            for k in ("getters", "element_getters") for f in s.get(k, [])}


def _setting(pe, f: int, t: Dict, record: Record, insns: Dict[int, Insn], quiet) -> Optional[Tuple[int, bool]]:
    """(the setting f returns, whether rdx picks one of its values), or None where the runs do not say."""
    head = struct.pack("<BB6x3Q", len(t["settings"]) & 0xFF, 1, DESCRIPTORS, VALUES, 0)
    got = set()
    for state, which, element in RUNS:
        blocks = [(RECORD, head), (DESCRIPTORS, record.descriptors), (pe.image_base + int(t["at"], 16),
                  struct.pack("<Q", pe.image_base + int(t["settings_at"], 16))),
                  (pe.image_base + int(t["settings_at"], 16), record.declared(state))]
        p = Handed(pe, insns, quiet, record, which, blocks)
        p.reg.update(rcx=RECORD, rdx=element)
        try:
            p.call(f, STEPS)
        except EmuError:
            return None
        if len(p.read) != 1:
            return None
        place, = p.read
        if place not in record.places or not record.returned(p, place, which):
            return None
        got.add((record.places[place][0], element, record.places[place][1]))
    settings = {i for i, _e, _j in got}
    picks = {(e, j) for _i, e, j in got}
    if len(settings) != 1 or picks not in ({(0, 0), (1, 0)}, {(0, 0), (1, 1)}):
        return None
    return next(iter(settings)), (1, 1) in picks
