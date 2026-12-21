# SPDX-License-Identifier: MIT
"""Members named by the property their class's reader fills them with (roadmap 3.6, measured
2026-12-20).

A placed object reads its settings from its PROPERTY RECORD: `[this + 0x50]`, or, in the table
slot handed the create struct in rdx (slot 0xC), `[rdx + 0x198]`. Its class's reader asks the record
for each property by the hash of its name and stores the value in a field:
`[this + off] = Get<T>(record, Hash("Name"), default)`. The name is a literal in the exe (no getter
call site is handed a hash computed beforehand), so it names the field.

THE MACHINERY, found by shape on each build (never by address):
- the HASH: the one call target holding `imul r, r, 0x397` (h = h * 0x397 + class[c] over the
  bytes) at most MAKER_SIZE bytes past its start;
- KEY MAKERS: functions of at most MAKER_SIZE bytes storing Hash(rdx, 0) through the rcx they are
  handed and returning it;
- KEYS: a static a key maker fills with a literal's hash (`lea rdx, "Name"; lea rcx, [G]; call
  maker`), or the hash itself with seed 0 (`lea rcx, "Name"; xor r8d, r8d; call hash; mov [G],
  eax`), is the key of that name: an identifier (category paths such as "Quest/Quests" name
  records, not properties). A static filled with two names is no key;
- the descriptor LOOKUP: the one call target beginning `test byte [rcx + 1], 1; movzx r8d, byte
  [rcx]` after a push;
- CORES: the functions calling it whose next TYPE_REACH instructions check the descriptor's type
  (`and r, 0x3F`, then `cmp` of the same register with N: 1 bool, 2 float, 3 int, 4 string),
  handed the record in rcx and the key's address in rdx; a float comes back in xmm0, the rest in
  rax;
- RECORD LOOKUPS: functions whose first call hashes, with seed 0, the string they are handed in rcx
  (a record found by name), and that return what a call after it returns;
- GETTERS, read by the walk below for what they return: the functions reading a key static, the
  callers of a core, and a function of at most GETTER_SIZE bytes (its .pdata row) whose own code
  calls or jumps to a getter or the machinery, GETTER_LEVELS such calls above one (Steam's
  LightBase reader calls 0x1BEBD1C, which takes its key from a provider and calls GetFloat). What
  one returns is a property of the record it is handed in rcx, by a key it holds or is handed in rdx
  (by value or by address), or a key, or a key's address, or the buffer it is handed with a key
  written into it.

THE WALK is storepaths' (sdkgen/storepaths.py: the frame followed, a register a callee leaves
kept), from rcx = this; in a slot-0xC function rdx is the create struct. A call's result is the
property K of the record in rcx ("attr", K, type, record, call): its key read from what the call is
handed when it is made (a frame slot's key is the one stored there by then, not at the `lea` of its
address); a record lookup handed a property's string returns the record of that name (type
"record"). A property's value stays itself through register copies (widened, or a part of it), a
frame slot, and a bool's `setne` over a test of itself; anything else made from it (arithmetic, a
conversion, `sete`, a load through it, a call that reads it: argcallees' param_reads) is MADE from
it. A direct call or jump
handed `this` in rcx is followed, at most DEPTH calls down, where it may lead to a getter
(RELEVANT_LEVELS callers above one); a slot-0xC function only where it is handed the create struct.

A FIELD `[this + off]` OF CLASS C IS NAMED by the property K where:
- a method of C stores K's value there: C's table holds the method at a slot C's C++ base's table
  does not hold it at, read through it and the calls it hands `this`;
- K is read from the object's own record (`[this + 0x50]`, or `[create struct + 0x198]` in slot
  0xC);
- the store follows the getter on every path; every other store over the field the method makes
  comes before the getter on every path through it (an initial value; a store in a call the method
  hands `this` counts at that call), and none where the store is in such a call;
- `off` lies in C's own part, past its C++ base (each store is filed under the class whose own part
  holds it, along the C++ line of the class whose method makes it);
- every store of a property's value any class's methods make over the field is K's, as itself
  (none made from one: a subclass's reader storing something else there refuses it), a method of C
  itself among them, and K fills no other field of C so;
- the store is as wide as the type: a bool 1 byte, a float 4, an int 1, 2 or 4 (its C type by the
  width), a record 8; a string names nothing.
The name is m_ + a prefix from the type (bool b, float f, int n, record n) + K verbatim, a proof
`prop:C.K`. sdkgen/derive.py never lets it rename a field another rule names: agreeing in type, K
adds its proof (StartEnabled fills m_bEnabled), differing, the other name stays.

CREATE SLOTS (measured 2026-12-20): a class's creation, the function its table holds at slot 0xC
walked with rdx the create struct, calls slots of `this`'s table handing it on (the AINode classes'
0x483C810 calls slot 0x23 through `[[this] + 0x118]` on Steam); those slots' functions are walked so
too, and again from them. A function is one only where every class whose table holds it holds it at
such a slot: 78 on each build.

MEASURED 2026-12-20, alike on Steam and GOG: hash 0x423E70 / 0x4373A0, descriptor lookup 0x25180C /
0x10D754, 19 key makers and 195 record lookups each, 3,899 / 3,894 key statics, 174 fields named,
the same 174 and the same refusals on both builds. Of the 185 fields report B's survey named, 173
are named alike; the rule refuses 8 record fields whose lookup a null or empty string skips (the
survey read the condition only between the lookup and the store), Prop +0x130 (its creation stores
the create struct's +0x28 data over it later), and loses three the frame holds (below).

THE OBJECT'S RECORD (measured 2026-12-20): the engine's creation routine (Steam 0x1CD454 / GOG
0x371638) calls slot 0xC with the create params in rdx (`call [[obj] + 0x60]`, Steam 0x1CD4A4 / GOG
0x371688) and copies their +0x198 into the object's +0x50 (Steam 0x1CD4F0 / GOG 0x3716D4): the two
are one record. PREMISES: a value the frame holds is lost at a call
handed an address below it (storepaths' frame: InventoryItemUI +0x968 and +0x970, AISpawnerAmbientSet
+0x1C8). A key static an inlined hash fills in a dynamic initializer is not read (shader constants
such as k_vBloomTexCoordScale0 in Steam's protected code): a getter call with one names nothing, and
`unkeyed` counts the getter calls whose key is not known.
"""

from __future__ import annotations

import bisect
import re
from collections import defaultdict
from typing import Callable, Dict, FrozenSet, Iterable, List, Optional, Set, Tuple

from capstone import CS_AC_WRITE
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from .callsites import CallSites
from .retpaths import DEPTH, ZERO
from .storepaths import COPIES, StorePaths, _chain
from .vtables import _norm, mnemonic

HASH_IMUL = re.compile(rb"\x69[\xc0-\xff]\x97\x03\x00\x00")      # imul r32, r32, 0x397
LOOKUP_HEAD = b"\xF6\x41\x01\x01\x44\x0F\xB6\x01"               # test byte [rcx+1], 1; movzx r8d, byte [rcx]
RIP_REF = re.compile(rb"[\x40-\x4F]?[\x8B\x8D][\x05\x0D\x15\x1D\x25\x2D\x35\x3D]")   # mov/lea r, [rip + d32]
NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
TYPES = {1: "bool", 2: "float", 3: "int", 4: "string"}
PREFIX = {"bool": "b", "float": "f", "int": "n", "record": "n"}
WIDTHS = {"bool": {1: "uint8"}, "float": {4: "float"}, "int": {1: "int8", 2: "int16", 4: "int32"},
          "record": {8: "uint64"}}
RECORD = 0x50                       # [this + 0x50]: the object's property record
CREATE_SLOT = 0xC                   # the table slot handed the create struct in rdx
CREATE_RECORD = 0x198               # [create struct + 0x198]: the record of the object created
MAKER_SIZE = 0x40                   # a key maker's and the hash's reach from their start
TYPE_REACH = 12                     # instructions after a core's lookup call that check the type
RELEVANT_LEVELS = 3                 # callers above a getter call walked for the stores it reaches
GETTER_SIZE = 0x100                 # a small function calling a getter is read as one (LightBase's)
GETTER_LEVELS = 3                   # small functions above a getter so read
FLOW_BLOCKS = 4000                  # blocks a post-dominance search visits
READER_BLOCKS = 4000                # block visits a walk makes (retpaths' 400 cuts readers of 3.5 KB short)
OCS = ("ocs",)                      # the create struct
PARAMS = ("rcx", "rdx", "r8", "r9", "xmm0", "xmm1", "xmm2", "xmm3")


def _rip_target(addr: int, size: int, op_str: str) -> Optional[int]:
    """The address a `[rip + d]` operand names, in capstone's text, from the instruction's end."""
    m = re.search(r"\[rip ([+-]) (0x[0-9a-f]+|\d+)\]", op_str)
    if not m:
        return None
    d = int(m.group(2), 0)
    return addr + size + (d if m.group(1) == "+" else -d)


def names_in(v) -> FrozenSet:
    """The properties a value is made from: an attribute's own, a made value's, or those inside it
    (a truth, a conversion, a load through it)."""
    if not isinstance(v, tuple) or not v:
        return frozenset()
    if v[0] == "attr":
        return frozenset({v[1] if isinstance(v[1], str) else "?"})
    if v[0] == "made":
        return v[1]
    out: FrozenSet = frozenset()
    for x in v[1:]:
        if isinstance(x, tuple):
            out |= names_in(x)
    return out


class Machinery:
    """The property system's functions and keys in one image (reader: a BindingReader; fg: a
    FlowGraph)."""

    def __init__(self, reader, fg):
        self.r, self.fg, self.pe = reader, fg, reader.pe
        self.base = self.pe.image_base
        if not getattr(reader, "sites", None):
            reader._call_sites()
        self.cs = CallSites(reader, fg)
        self._sites: Dict[int, List[int]] = {}
        self.pe._load_functions()
        self.hash = self._find_hash()
        self.makers: Set[int] = set()
        self.lookups: Set[int] = set()
        self.keys: Dict[int, str] = {}
        self.lookup: Optional[int] = None
        self.cores: Dict[int, str] = {}
        if self.hash is None:
            return
        self._hash_writes = self._writes(self.hash) | {"rax"}
        self._classify_hash_callers()
        self._read_keys()
        self.lookup = self._find_lookup()
        if self.lookup is not None:
            self.cores = self._find_cores()

    # -- straight decoding ------------------------------------------------------------------
    def _lite(self, lo: int, hi: int):
        """(rva, size, mnemonic, operands) decoded straight from lo to before hi."""
        if hi <= lo:
            return
        for addr, size, m, op in self.r.md.disasm_lite(self.pe.read(lo, hi - lo), self.base + lo):
            for p in ("bnd ", "notrack "):
                m = m[len(p):] if m.startswith(p) else m
            yield addr - self.base, size, m, op

    def _start(self, site: int) -> Optional[int]:
        """The primary start of the function holding the site (.pdata, chains followed)."""
        fn = self.pe.function_of(site)
        return fn[0] if fn else None

    def _row(self, site: int) -> Optional[Tuple[int, int]]:
        """The .pdata row holding the site, its own begin (a chained part's, not its primary's)."""
        begins, ends = self.pe._fn_begin, self.pe._fn_end
        i = bisect.bisect_right(begins, site) - 1
        return (begins[i], ends[i]) if i >= 0 and site < ends[i] else None

    def _name(self, rva: Optional[int]) -> Optional[str]:
        """The identifier a literal at rva spells, or None (not text, not an identifier)."""
        if rva is None:
            return None
        s = self.pe.cstr(rva, 96)
        return s if s and NAME.match(s) else None

    # -- the hash, the key makers, the record lookups ----------------------------------------
    def _find_hash(self) -> Optional[int]:
        """The one call target that is the hash (_is_hash) holding an `imul` by 0x397 (the loop is
        inlined in hundreds of other functions, which write memory or call)."""
        found: Set[int] = set()
        for s in self.pe.sections:
            if not s.executable or not s.raw_size:
                continue
            raw = self.pe.section_raw(s)
            for mt in HASH_IMUL.finditer(raw):
                at = s.rva + mt.start()
                found |= {t for t in range(at - MAKER_SIZE, at) if t in self.r.sites and self._is_hash(t)}
        return next(iter(found)) if len(found) == 1 else None

    def _is_hash(self, t: int) -> bool:
        """Straight from t to a `ret` within MAKER_SIZE bytes: one `imul` by 0x397, a byte read
        from [rcx] (the string), no call or unconditional jump, no write to memory; and a call to t
        decodes from its function's start."""
        imuls, reads = 0, False
        for _a, _z, m, op in self._lite(t, t + MAKER_SIZE):
            parts = [p.strip() for p in op.split(",")] if op else []
            if m == "ret":
                return imuls == 1 and reads and bool(self.sites(t))
            if m in ("call", "jmp", "int3", "ud2") or (parts and "[" in parts[0] and m not in ("cmp", "test")):
                return False
            imuls += m == "imul" and op.endswith("0x397")
            reads = reads or "byte ptr [rcx]" in op
        return False

    def sites(self, f: int) -> List[int]:
        """The confirmed `call f` sites: an instruction begins at the site, decoding straight from the
        start of its .pdata row (one decode a row), or control flow from there reaches it
        (callsites._reached: junk after jumps in Steam's protected code). A row, not the function's
        primary start: a chained part may lie megabytes away from it."""
        got = self._sites.get(f)
        if got is not None:
            return got
        by_row: Dict[Tuple[int, int], List[int]] = defaultdict(list)
        for site in self.r.sites.get(f, []):
            row = self._row(site)
            if row is not None:
                by_row[row].append(site)
        out: List[int] = []
        for row, sites in sorted(by_row.items()):
            want, hit, last = set(sites), set(), max(sites)
            for a, _z, m, op in self._lite(row[0], last + 16):
                if a in want and m == "call" and op.startswith("0x") and int(op, 16) - self.base == f:
                    hit.add(a)
                if a >= last:
                    break
            out += [s for s in sites if s in hit or self.cs._reached(row[0], s, f)]
        self._sites[f] = sorted(out)
        return self._sites[f]

    def _writes(self, f: int) -> Set[str]:
        """The registers straight code from f writes before its first `ret` (a leaf's)."""
        out: Set[str] = set()
        for insn in self.r.md.disasm(self.pe.read(f, MAKER_SIZE), self.base + f):
            if mnemonic(insn) == "ret":
                break
            try:
                _rd, wr = insn.regs_access()
            except Exception:  # noqa: BLE001 - capstone raises on some encodings
                continue
            out |= {_norm(insn.reg_name(w)) for w in wr}
        return out

    def _classify_hash_callers(self) -> None:
        for site in self.sites(self.hash):
            row = self._row(site)
            lo = self._start(site)
            if row is None or lo is None or row[0] != lo:
                continue
            if row[1] - lo <= MAKER_SIZE and self._is_maker(lo, row[1]):
                self.makers.add(lo)
            elif self._is_lookup(lo, site, row[1]):
                self.lookups.add(lo)

    def _regs(self, lo: int, site: int, start: Dict[str, object]) -> Optional[Dict[str, object]]:
        """What each register holds at the site, straight from lo: `start`'s values followed
        through register moves and `xor r, r` (0); None where a call, an unconditional jump or a
        return comes first, or decoding does not land on the site."""
        regs = dict(start)
        for a, _z, m, op in self._lite(lo, site + 16):
            if a == site:
                return regs
            if a > site or m in ("call", "jmp", "ret"):
                return None
            parts = [p.strip() for p in op.split(",")] if op else []
            if m.startswith("j") or m in ("push", "cmp", "test", "nop") or not parts:
                continue
            dst = _norm(parts[0]) if "[" not in parts[0] else None
            if dst is None or dst == "rsp":
                continue
            if m == "mov" and len(parts) == 2 and "[" not in parts[1]:
                regs[dst] = regs.get(_norm(parts[1]))
            elif m == "xor" and len(parts) == 2 and _norm(parts[1]) == dst:
                regs[dst] = 0
            else:
                regs.pop(dst, None)
        return None

    def _is_maker(self, lo: int, hi: int) -> bool:
        """`*rcx = Hash(rdx, 0); return rcx` in straight code: the hash called with the entry rdx in
        rcx and r8 zero, its result stored through the entry rcx (kept in a register the hash leaves:
        r10 on both builds), the entry rcx returned."""
        regs: Dict[str, object] = {"rcx": "A", "rdx": "B"}
        stored = called = False
        for _a, _z, m, op in self._lite(lo, hi):
            parts = [p.strip() for p in op.split(",")] if op else []
            if m in ("push", "pop", "nop") or (m in ("sub", "add") and parts and parts[0] == "rsp"):
                continue
            if m == "mov" and len(parts) == 2 and "[" not in op:
                regs[_norm(parts[0])] = regs.get(_norm(parts[1]))
            elif m == "xor" and len(parts) == 2 and parts[0] == parts[1]:
                regs[_norm(parts[0])] = 0
            elif m == "call":
                if called or not (op.startswith("0x") and int(op, 16) - self.base == self.hash
                                  and regs.get("rcx") == "B" and regs.get("r8") == 0):
                    return False
                called = True
                for r in self._hash_writes:
                    regs.pop(r, None)
                regs["rax"] = "H"
            elif m == "mov" and len(parts) == 2 and parts[0].startswith("dword ptr [") and parts[1] == "eax":
                if regs.get(_norm(parts[0][len("dword ptr ["):-1])) != "A" or regs.get("rax") != "H":
                    return False
                stored = True
            elif m == "ret":
                return stored and regs.get("rax") == "A"
            else:
                return False
        return False

    def _is_lookup(self, lo: int, site: int, hi: int) -> bool:
        """The site is the function's first call, handed the entry rcx with r8 zero, and every
        `ret` straight on after it returns what the call before it returned (a record found by the
        hash of the string it is handed)."""
        regs = self._regs(lo, site, {"rcx": "S"})
        if regs is None or regs.get("rcx") != "S" or regs.get("r8") != 0:
            return False
        returns = 0
        held: Dict[str, object] = {}
        for a, _z, m, op in self._lite(site + 5, hi):
            parts = [p.strip() for p in op.split(",")] if op else []
            if m == "call":
                held = {"rax": a}                        # what this call returns
            elif m == "ret":
                if not isinstance(held.get("rax"), int):
                    return False
                returns += 1
            elif m == "jmp" and op.startswith("0x") and not self.fg.local(int(op, 16) - self.base, lo):
                return False                             # a tail call: what it returns is not read here
            elif parts and "[" not in parts[0] and m not in ("cmp", "test", "push") and not m.startswith("j"):
                dst = _norm(parts[0])
                if m == "mov" and len(parts) == 2 and "[" not in parts[1]:
                    held[dst] = held.get(_norm(parts[1]))
                elif m != "pop" or dst == "rax":
                    held.pop(dst, None)
        return returns > 0

    # -- keys ------------------------------------------------------------------------------
    def _before(self, site: int) -> Optional[Dict[str, int]]:
        """At a call site: the statics `lea r, [rip + X]` last put in rcx and rdx, and r8 = 0 where
        `xor r8d, r8d` last set it, straight from the start of its .pdata row (a register written
        otherwise since holds nothing); None where decoding does not land on the site."""
        row = self._row(site)
        if row is None:
            return None
        got: Dict[str, int] = {}
        for a, z, m, op in self._lite(row[0], site + 16):
            if a == site:
                return got
            if a > site:
                return None
            parts = [p.strip() for p in op.split(",")] if op else []
            if m == "call":
                got.clear()
                continue
            if not parts or "[" in parts[0] or m in ("cmp", "test", "push") or m.startswith("j"):
                continue
            dst = _norm(parts[0])
            if m == "lea" and dst in ("rcx", "rdx"):
                tgt = _rip_target(a, z, op)
                if tgt is not None:
                    got[dst] = tgt
                    continue
            if m == "xor" and dst == "r8" and len(parts) == 2 and _norm(parts[1]) == "r8":
                got["r8"] = 0
                continue
            got.pop(dst, None)
        return None

    def _read_keys(self) -> None:
        """Each key static, by the literal whose hash fills it; a static two literals fill is none."""
        seen: Dict[int, Set[str]] = defaultdict(set)
        for maker in sorted(self.makers):
            for site in self.sites(maker):
                got = self._before(site) or {}
                name = self._name(got.get("rdx"))
                if name and "rcx" in got and not self.pe.is_exec(got["rcx"]):
                    seen[got["rcx"]].add(name)
        for site in self.sites(self.hash):
            lo = self._start(site)
            if lo is None or lo in self.makers or lo in self.lookups:
                continue
            got = self._before(site) or {}
            name = self._name(got.get("rcx"))
            if not name or got.get("r8") != 0:
                continue
            for a, z, m, op in self._lite(site + 5, site + 5 + 32):
                if m == "mov" and op.startswith("dword ptr [rip") and op.endswith(", eax"):
                    seen[_rip_target(a, z, op)].add(name)
                    break
                if "eax" in op or "rax" in op or m in ("call", "jmp", "ret") or m.startswith("j"):
                    break
        self.keys = {g: next(iter(ns)) for g, ns in seen.items() if len(ns) == 1}

    # -- the descriptor lookup and the cores -------------------------------------------------
    def _find_lookup(self) -> Optional[int]:
        found = set()
        for s in self.pe.sections:
            if not s.executable or not s.raw_size:
                continue
            raw = self.pe.section_raw(s)
            i = raw.find(LOOKUP_HEAD)
            while i != -1:
                for back in (1, 2):
                    if s.rva + i - back in self.r.sites:
                        found.add(s.rva + i - back)
                i = raw.find(LOOKUP_HEAD, i + 1)
        return next(iter(found)) if len(found) == 1 else None

    def _find_cores(self) -> Dict[int, str]:
        out: Dict[int, str] = {}
        for site in self.sites(self.lookup):
            lo = self._start(site)
            if lo is None:
                continue
            masked = None
            for n, (_a, _z, m, op) in enumerate(self._lite(site + 5, site + 5 + 15 * TYPE_REACH)):
                parts = [p.strip() for p in op.split(",")] if op else []
                if m == "and" and len(parts) == 2 and parts[1] == "0x3f":
                    masked = parts[0]
                elif m == "cmp" and masked and len(parts) == 2 and parts[0] == masked:
                    try:
                        t = TYPES.get(int(parts[1], 0))
                    except ValueError:
                        t = None
                    if t:
                        out[lo] = t if out.get(lo, t) == t else "?"     # two types: no core
                    break
                if n + 1 >= TYPE_REACH or m in ("ret", "call"):
                    break
        return {f: t for f, t in out.items() if t != "?"}

    # -- callers ---------------------------------------------------------------------------
    def callers(self, targets: Set[int]) -> Set[int]:
        """The functions (primary starts) calling or jumping to any of `targets` (E8 and E9)."""
        out: Set[int] = set()
        for t in targets:
            for site in self.sites(t):
                lo = self._start(site)
                if lo is not None:
                    out.add(lo)
        want = set(targets)
        for s in self.pe.sections:
            if not s.executable or not s.raw_size:
                continue
            raw = self.pe.section_raw(s)
            n = len(raw)
            i = raw.find(b"\xE9")
            while i != -1 and i + 5 <= n:
                tgt = s.rva + i + 5 + int.from_bytes(raw[i + 1:i + 5], "little", signed=True)
                if tgt in want:
                    lo = self._start(s.rva + i)
                    if lo is not None and lo != tgt:
                        out.add(lo)
                i = raw.find(b"\xE9", i + 1)
        return out

    def getters(self) -> Set[int]:
        """The functions the walk reads for what they return: those reading a key static, and the
        callers of a core (by call or jump)."""
        out: Set[int] = set()
        keys = set(self.keys)
        for s in self.pe.sections:
            if not s.executable or not s.raw_size:
                continue
            raw = self.pe.section_raw(s)
            for mt in RIP_REF.finditer(raw):
                end = mt.end() + 4
                if end > len(raw):
                    continue
                tgt = s.rva + end + int.from_bytes(raw[mt.end():end], "little", signed=True)
                if tgt in keys:
                    lo = self._start(s.rva + mt.start())
                    if lo is not None:
                        out.add(lo)
        out |= self.callers(set(self.cores))
        return out - set(self.cores) - self.makers - self.lookups - {self.hash}


class PropertyPaths(StorePaths):
    """The walk: what functions store at paths from `this`, a property's value known as such."""

    BLOCKS = READER_BLOCKS

    def __init__(self, reader, fg, mc: Machinery, getters: Set[int], create: Set[int], relevant: Set[int],
                 param_reads: Optional[Callable[[int], Optional[Set]]] = None):
        super().__init__(reader, fg)
        self.mc = mc
        self.param_reads = param_reads                  # argcallees' param_reads: what a callee reads
        self.getters = getters
        self.create = create                            # slot-0xC functions: rdx is the create struct
        self.relevant = relevant                        # functions a getter call may lead from
        self._summary: Dict[int, Optional[tuple]] = {}
        self._small: Dict[Tuple[int, int], bool] = {}
        self._notes: Dict[Tuple[int, int, bool], Optional[list]] = {}
        self._slots: Dict[Tuple[int, int], Set[int]] = {}
        self._walks: Dict[bool, Dict] = {False: self._walked, True: {}}   # by whether rdx is the create struct
        self._entry_rdx = None
        self._pos = None
        self._pending = None
        self.unkeyed: Set[int] = set()                  # getter calls whose key is not known

    @property
    def ENTRY(self):  # noqa: N802 - retpaths' entry state, by the function walked
        st = dict(StorePaths.ENTRY)
        if self._entry_rdx is not None:
            st["rdx"] = self._entry_rdx
        return st

    def walk(self, f: int, ocs: Optional[bool] = None):
        """retpaths' walk of f, rdx the create struct where `ocs` (by default, where f is a create
        function); each way has a cache of its own."""
        ocs = f in self.create if ocs is None else ocs
        saved = (self._entry_rdx, self._pos, self._pending, self._walked)
        self._entry_rdx = OCS if ocs else None
        self._walked = self._walks[bool(ocs)]
        try:
            return super().walk(f)
        finally:
            self._entry_rdx, self._pos, self._pending, self._walked = saved

    def _run(self, pos, st, primary):
        self._pos = pos
        return super()._run(pos, st, primary)

    # -- values ------------------------------------------------------------------------------
    def _norm_value(self, v):
        """A key static's dword is the key ("key", name), its address ("keyaddr", name)."""
        if not isinstance(v, tuple) or not v:
            return v
        keys = self.mc.keys
        if v[0] == "const" and v[1] in keys:
            return ("key", keys[v[1]])
        if v[0] == "rip" and v[1] in keys:
            return ("keyaddr", keys[v[1]])
        if v[0] == "load" and v[2] == 0 and isinstance(v[1], tuple):
            b = self._norm_value(v[1])
            if b and b[0] == "keyaddr":
                return ("key", b[1])
        return v

    def _key(self, v):
        """The key a value is (its name), or the walked function's own parameter that holds one."""
        v = self._norm_value(v)
        if not isinstance(v, tuple) or not v:
            return None
        if v[0] == "key":
            return v[1]
        if v[0] == "arg":
            return v
        return None

    def _key_at(self, ptr, st: Dict):
        """The key at an address: a key static's, a frame slot's (what it holds when read), or the
        one at an address the walked function is handed."""
        ptr = self._norm_value(ptr)
        if not isinstance(ptr, tuple) or not ptr:
            return None
        if ptr[0] == "keyaddr":
            return ptr[1]
        if ptr[0] == "sp":
            return self._key(st.get(("frame", ptr[1])))
        if ptr[0] == "arg":
            return ("argptr", ptr[1])
        return None

    def _made_from(self, insn, m: str, ops, st: Dict) -> FrozenSet:
        names: FrozenSet = frozenset()
        for r in self._read_as_data(insn, ops):
            names |= names_in(st.get(r))
        if m.startswith(("set", "cmov", "adc", "sbb")):
            names |= names_in(st.get("_flags"))
        return names

    def _step(self, insn, st: Dict) -> None:
        m, ops = mnemonic(insn), insn.operands
        made = self._made_from(insn, m, ops, st)
        if len(ops) == 2 and ops[0].type == X86_OP_REG:
            d = _norm(insn.reg_name(ops[0].reg))
            src = ops[1]
            if m == "lea" and src.type == X86_OP_MEM and src.mem.base == X86_REG_RIP and not src.mem.index:
                st[d] = self._norm_value(("rip", insn.address - self.base + insn.size + src.mem.disp))
                return
            if m in COPIES and src.type == X86_OP_REG:
                v = st.get(_norm(insn.reg_name(src.reg)))
                if v is not None and v[0] == "attr":
                    st[d] = v                           # a copy, widened or a part of it, is itself
                    return
        super()._step(insn, st)
        zero = m in ZERO and len(ops) == 2 and ops[1].type == X86_OP_REG and ops[1].reg == ops[0].reg
        try:
            _rd, written = insn.regs_access()
        except Exception:  # noqa: BLE001 - capstone raises on some encodings
            written = ()
        for w in written:
            r = _norm(insn.reg_name(w))
            if r in ("rsp", "rflags", "rip"):
                continue
            v = st.get(r)
            if v is not None:
                v = st[r] = self._norm_value(v)
            if made and not zero and not made <= names_in(v):
                st[r] = ("made", made | names_in(v))    # made from a property

    def _store(self, insn, op, st: Dict, src, kind: str) -> list:
        at = self._frame(insn, op, st)
        if at is not None and src is not None and src[0] != "arg":
            self._drop(st, at, at + op.size)
            st[("frame", at)] = src                     # a key or a property's value kept in the frame
            return []
        return super()._store(insn, op, st, src, kind)

    def _call_result(self, insn, t: int, st: Dict) -> Tuple[tuple, tuple]:
        rax, xmm0 = super()._call_result(insn, t, st)
        here = insn.address - self.base
        got = self._pending[1] if self._pending is not None and self._pending[0] == here else None
        self._pending = None
        if got is not None:
            new_rax, new_xmm0, writes = got
            for k, v in writes:
                st[k] = v                               # what the call leaves in the frame
            return (rax if new_rax is None else new_rax), (xmm0 if new_xmm0 is None else new_xmm0)
        reads = self.param_reads(t) if self.param_reads is not None else None
        made: FrozenSet = frozenset()
        for r in PARAMS if reads is None else [r for r in PARAMS if r in reads]:
            made |= names_in(st.get(r))
        if made:
            return ("made", made), ("made", made)       # a value a call makes from a property it reads
        return rax, xmm0

    def _literal(self, v) -> Optional[str]:
        return self.mc._name(v[1]) if isinstance(v, tuple) and v and v[0] == "rip" else None

    def _property_call(self, t: int, st: Dict, here: int):
        """(rax, xmm0, frame writes) a direct call of t leaves, as the property walk reads it (None
        in a register: as retpaths reads it), or None when it is no call of the machinery."""
        mc = self.mc
        rcx, rdx = st.get("rcx"), st.get("rdx")
        if t == mc.hash:
            name = self._literal(rcx)
            return (("key", name), None, []) if name and st.get("r8") == ("imm", 0) else None
        if t in mc.makers:
            name = self._literal(rdx)
            if name is None or rcx is None:
                return None
            if rcx[0] == "sp":
                return rcx, None, [(("frame", rcx[1]), ("key", name))]    # a key in a frame buffer
            got = self._norm_value(rcx)
            return (got if got[0] == "keyaddr" else ("keyaddr", name)), None, []
        if t in mc.cores:
            k = self._key_at(rdx, st)
            if k is None:
                self.unkeyed.add(here)
                return None
            v = ("attr", k, mc.cores[t], rcx, here)
            return (None, v, []) if mc.cores[t] == "float" else (v, None, [])
        if t in mc.lookups:
            if rcx is not None and rcx[0] == "attr" and rcx[2] == "string":
                # the record the string names: its store must follow the string's getter on every
                # path (IsNullOrEmpty and a compare with "<none>" may skip the lookup)
                return ("attr", rcx[1], "record", rcx[3], rcx[4]), None, []
            return None
        if t not in self.getters and not self.small_getter(t):
            return None
        s = self.summary(t)
        if s is None:
            return None
        if s[0] in ("key", "keyaddr"):
            return s, None, []
        if s[0] == "keybuf":
            if rcx is not None and rcx[0] == "sp":
                return rcx, None, [(("frame", rcx[1]), ("key", s[1]))]
            return ("keyaddr", s[1]), None, []
        k = s[1]
        if isinstance(k, tuple):                         # the key the call is handed
            k = self._key(st.get(k[1])) if k[0] == "arg" else self._key_at(st.get(k[1]), st)
            if k is None:
                self.unkeyed.add(here)
                return None
        v = ("attr", k, s[2], rcx, here)
        return (None, v, []) if s[2] == "float" else (v, None, [])

    def small_getter(self, t: int, levels: int = GETTER_LEVELS) -> bool:
        """t is a function of at most GETTER_SIZE bytes (a .pdata row of its own) whose own code calls
        or jumps to a getter or the machinery, or to such a small function (`levels` above one)."""
        key = (t, levels)
        if key not in self._small:
            self._small[key] = False                    # recursion guard
            mc = self.mc
            row = mc._row(t)
            ok = False
            if row is not None and row[0] == t and row[1] - t <= GETTER_SIZE:
                known = set(mc.cores) | mc.lookups | mc.makers | {mc.hash}
                for _a, _z, m, op in mc._lite(t, row[1]):
                    if m in ("call", "jmp") and op.startswith("0x"):
                        u = int(op, 16) - self.base
                        if u in known or u in self.getters or (levels > 1 and u != t and self.small_getter(u, levels - 1)):
                            ok = True
                            break
            self._small[key] = ok
        return self._small[key]

    def summary(self, f: int) -> Optional[tuple]:
        """What getter f returns: ("attr", key, type) of the record it is handed in rcx (the key a
        name, or ("arg" | "argptr", register) for one it is handed), ("key", name),
        ("keyaddr", name), or ("keybuf", name) for the buffer it is handed and returns with a key
        written at its start; None otherwise. Paths returning anything else (a default) aside, every
        return must agree."""
        if f in self._summary:
            return self._summary[f]
        self._summary[f] = None                         # recursion guard
        w = self.walk(f)
        got = None
        if w is not None and w["rax"]:
            vals = set()
            for rax, xmm0 in zip(w["rax"], w["xmm0"]):
                for v in (self._norm_value(rax), self._norm_value(xmm0)):
                    if isinstance(v, tuple) and v and v[0] == "attr":
                        vals.add(("attr", v[1], v[2]) if v[3] == ("this",) else ("other",))
                    elif isinstance(v, tuple) and v and v[0] in ("key", "keyaddr"):
                        vals.add(v)
            if not vals and all(self._norm_value(r) == ("this",) for r in w["rax"]):
                written = {n[3] for n in w["noted"] if n[0] == "store" and n[1] == (0,)}
                one = next(iter(written)) if len(written) == 1 else None
                if isinstance(one, tuple) and one[0] == "key":
                    vals.add(("keybuf", one[1]))
            if len(vals) == 1 and ("other",) not in vals:
                got = vals.pop()
        self._summary[f] = got
        return got

    # -- stores ------------------------------------------------------------------------------
    def _stored_value(self, insn, m: str, ops, st: Dict):
        """What a write stores, as the rule reads it: a property's value itself, one made from
        properties, a key, or None (anything else)."""
        v = None
        if m in ("mov", "movss", "movsd") and len(ops) == 2 and ops[1].type == X86_OP_REG:
            v = st.get(_norm(insn.reg_name(ops[1].reg)))
        elif m == "setne":
            f = st.get("_flags")
            v = ("truth", f) if f is not None else None
        v = self._norm_value(v)
        if isinstance(v, tuple) and v:
            if v[0] == "truth" and isinstance(v[1], tuple) and v[1][:1] == ("attr",) and v[1][2] == "bool":
                return v[1]                             # a bool's setne over a test of itself
            if v[0] in ("attr", "key"):
                return v
        made = names_in(v) | self._made_from(insn, m, ops, st)
        return ("made", made) if made else None

    def _observe(self, insn, st: Dict, primary) -> list:
        m, ops = mnemonic(insn), insn.operands
        here = insn.address - self.base
        notes: list = []
        tail = m == "jmp" and ops and (ops[0].type != X86_OP_IMM
                                        or not self.fg.local(ops[0].imm - self.base, primary))
        if m == "call" or tail:
            this = st.get("rcx") in (("this",), ("addr", ("this",), 0))
            if ops and ops[0].type == X86_OP_IMM:
                t = ops[0].imm - self.base
                self._pending = (here, self._property_call(t, st, here))   # before the frame is given up
                if this:
                    notes.append(("call", t, st.get("rdx"), here))
            elif this and ops and ops[0].type == X86_OP_MEM and not ops[0].mem.index and ops[0].mem.base \
                    and st.get(_norm(insn.reg_name(ops[0].mem.base))) == ("load", ("this",), 0, "i64") \
                    and ops[0].mem.disp % 8 == 0:
                notes.append(("vcall", ops[0].mem.disp // 8, st.get("rdx")))   # a slot of this's table
        elif m != "push":
            for op in ops:
                if op.type != X86_OP_MEM or not (op.access & CS_AC_WRITE):
                    continue
                if self._frame(insn, op, st) is not None or op.mem.base == X86_REG_RIP:
                    continue
                if op.mem.index:
                    b = st.get(_norm(insn.reg_name(op.mem.base))) if op.mem.base else None
                    if b is not None and _chain(b[1] if b[0] == "addr" else b) == ():
                        notes.append(("indexed", here))  # a write into this at an index
                    continue
                a = self._address(st, insn, op)
                path = None if a is None else _chain(a[0])
                if path is None:
                    continue
                notes.append(("store", path + (a[1],), op.size, self._stored_value(insn, m, ops, st),
                              here, self._pos))
        super()._observe(insn, st, primary)             # its bookkeeping of the frame
        return notes

    def fills(self, f: int, depth: int = DEPTH, ocs: Optional[bool] = None) -> Optional[list]:
        """The stores f makes at paths from `this`, and those of the calls it hands `this` that may
        lead to a getter call, at most `depth` down (a call handed the create struct in rdx walked so):
        [(path, width, value, address, block, function, the call in f it is reached through or
        None)], ("indexed", address, function) for a write into `this` at an index; None where f
        cannot be read."""
        ocs = f in self.create if ocs is None else ocs
        key = (f, depth, ocs)
        if key in self._notes:
            return self._notes[key]
        self._notes[key] = []                           # recursion guard
        w = self.walk(f, ocs)
        if w is None:
            self._notes[key] = None
            return None
        out: list = []
        for item in w["noted"]:
            if item[0] == "store":
                out.append(item[1:] + (f, None))
            elif item[0] == "indexed":
                out.append(("indexed", item[1], f))
            elif item[0] == "call" and depth > 0 and item[1] in self.relevant:
                for x in self.fills(item[1], depth - 1, item[2] == OCS) or []:
                    out.append(x if x[0] == "indexed" else x[:6] + (item[3],))   # through this call
        self._notes[key] = list(dict.fromkeys(out))
        return self._notes[key]

    def create_slots(self, f: int, depth: int = DEPTH) -> Set[int]:
        """The slots of `this`'s table that f, walked with rdx the create struct, calls handing on
        `this` and the create struct, it or a call it hands both (at most `depth` down)."""
        key = (f, depth)
        if key in self._slots:
            return self._slots[key]
        self._slots[key] = set()                        # recursion guard
        w = self.walk(f, True)
        out: Set[int] = set()
        for item in (w or {}).get("noted", []):
            if item[0] == "vcall" and item[2] == OCS:
                out.add(item[1])
            elif item[0] == "call" and item[2] == OCS and depth > 0:
                out |= self.create_slots(item[1], depth - 1)
        self._slots[key] = out
        return out

    def reaches(self, fn: int, start: int, targets: Set[int]) -> bool:
        """Control flow on from the instruction at `start` (past it) reaches one at an address in
        `targets` before it leaves fn (or a search too long to finish)."""
        primary = self.fg.primary(fn)
        work, seen = [start], set()
        while work:
            pos = work.pop()
            if pos in seen:
                continue
            seen.add(pos)
            b = self.r._block(pos)
            if not b or len(seen) > FLOW_BLOCKS:
                return True
            if any(i.address - self.base in targets for i in (b[1:] if pos == start else b)):
                return True
            work.extend(self.fg.successors(b, primary))
        return False

    def postdominates(self, fn: int, store_at: int, call_at: int) -> bool:
        """Every path on from the call at call_at passes the store at store_at before it leaves fn
        (blocks from the call itself, so a call walked in two overlapping blocks is one); paths that
        end in int3 or ud2 do not leave."""
        primary = self.fg.primary(fn)
        work, seen = [call_at], set()
        while work:
            pos = work.pop()
            if pos in seen:
                continue
            seen.add(pos)
            b = self.r._block(pos)
            if not b or len(seen) > FLOW_BLOCKS:
                return False
            if any(i.address - self.base == store_at for i in b[1:] if pos == call_at) or \
                    (pos != call_at and any(i.address - self.base == store_at for i in b)):
                continue                                # this path stores
            succ = self.fg.successors(b, primary)
            if not succ:
                if mnemonic(b[-1]) in ("int3", "ud2"):
                    continue                            # a path that does not return
                return False                            # a return or a tail call before the store
            work.extend(succ)
        return True


def introducers(classes: Dict[str, Dict], base_of: Callable[[str], Optional[str]]) -> Dict[int, Set[str]]:
    """{function: classes}: each class whose table holds the function at a slot its C++ base's
    table does not hold it at."""
    out: Dict[int, Set[str]] = defaultdict(set)
    for n, c in classes.items():
        slots = (c.get("vtable") or {}).get("slots") or []
        if not isinstance(slots, list):
            continue
        b = base_of(n)
        bslots = ((classes.get(b) or {}).get("vtable") or {}).get("slots") if b else None
        bslots = bslots if isinstance(bslots, list) else []
        for i, s in enumerate(slots):
            if not (i < len(bslots) and bslots[i] == s):
                out[int(s, 16)].add(n)
    return out


def create_functions(classes: Dict[str, Dict], pp: "PropertyPaths") -> Set[int]:
    """The functions handed the create struct in rdx: each class's CREATE_SLOT, and the slots its
    creation calls on `this` handing it on (PropertyPaths.create_slots), again from those; a function
    only where every class whose table holds it holds it at one of that class's."""
    by_class: Dict[str, Set[int]] = {}
    holders: Dict[int, List[Tuple[str, int]]] = defaultdict(list)
    for n, c in sorted(classes.items()):
        slots = (c.get("vtable") or {}).get("slots") or []
        if not isinstance(slots, list):
            continue
        for i, s in enumerate(slots):
            holders[int(s, 16)].append((n, i))
        seen: Set[int] = set()
        todo = [CREATE_SLOT] if len(slots) > CREATE_SLOT else []
        while todo:
            i = todo.pop()
            if i in seen or i >= len(slots):
                continue
            seen.add(i)
            todo += sorted(pp.create_slots(int(slots[i], 16)))
        by_class[n] = seen
    return {f for f, hs in holders.items() if all(i in by_class.get(n, ()) for n, i in hs)}


def part_owner(cls: str, off: int, width: int, classes: Dict[str, Dict], base_of) -> Optional[str]:
    """The class along cls's C++ line whose own part (past its C++ base, inside its size) holds the
    `width` bytes at `off`, or None."""
    c = cls
    while c is not None:
        base = base_of(c)
        if (classes[base]["size"] if base else 0) <= off and off + width <= classes[c]["size"]:
            return c
        c = base
    return None


def _one(values: Set) -> Optional[tuple]:
    """What one store instruction stores on every walk of it (blocks that overlap walk it again):
    its one value, a made value where any is made, or None."""
    made = frozenset().union(*(v[1] for v in values if v is not None and v[0] == "made"))
    if made:
        return ("made", made)
    return next(iter(values)) if len(values) == 1 else None


def read_properties(pp: PropertyPaths, classes: Dict[str, Dict],
                    base_of: Callable[[str], Optional[str]]) -> Tuple[List[Dict], List[str]]:
    """The fields named by the property their class's reader fills them with, and what was refused
    with why, by the rule in this module's docstring. A store a function some table holds makes is
    that function's classes' (its own walk names it); one a helper makes, the classes' of the table
    function handing it `this`."""
    held = introducers(classes, base_of)
    refused: List[str] = []
    direct: Dict[Tuple[str, int], List[tuple]] = defaultdict(list)   # (field's class, off) -> stores of a value
    made: Dict[str, List[Tuple[int, int, FrozenSet]]] = defaultdict(list)
    by_key: Dict[Tuple[str, str], Set[int]] = defaultdict(set)
    reach: Dict[int, Tuple[Dict, Set[int]]] = {}
    for f in sorted(set(held) & pp.relevant):
        notes = pp.fills(f)
        if not notes:
            continue
        stores: Dict[Tuple[int, int, tuple, int], Set] = defaultdict(set)
        vias: Dict[Tuple[int, int], Set] = defaultdict(set)
        indexed: Set[int] = set()
        for n in notes:
            if n[0] == "indexed":
                indexed.add(n[1])
                continue
            path, width, v, at, _pos, fn, via = n
            stores[(fn, at, path, width)].add(v)
            vias[(fn, at)].add(via)
        reach[f] = (stores, vias, indexed)
        for (fn, at, path, width), vals in stores.items():
            v = _one(vals)
            if len(path) != 1 or v is None or v[0] not in ("attr", "made") or (fn != f and fn in held):
                continue
            for c in held[f]:
                owner = part_owner(c, path[0], width, classes, base_of)
                if owner is None:
                    refused.append(f"{c} +{path[0]:#x}: {f:#x} stores past every own part of its class's line")
                    continue
                if v[0] == "made":
                    made[owner].append((path[0], width, v[1]))
                    continue
                direct[(owner, path[0])].append((v, width, at, fn, f, c))
                by_key[(owner, v[1] if isinstance(v[1], str) else "?")].add(path[0])
    rows: List[Dict] = []
    for c, ms in sorted(made.items()):
        for off, width, ns in sorted(set(ms), key=lambda m: (m[0], m[1], sorted(m[2]))):
            if (c, off) not in direct:
                refused.append(f"{c} +{off:#x}: a value made from {', '.join(sorted(ns))}, not the property itself")
    for (c, off), stores in sorted(direct.items()):
        what = f"{c} +{off:#x}"
        keys = {s[0][1] for s in stores}
        kinds = {(s[0][2], s[1]) for s in stores}
        if len(keys) != 1 or len(kinds) != 1 or not isinstance(next(iter(keys)), str):
            refused.append(f"{what}: filled by {sorted(map(str, keys))} as {sorted(kinds)}")
            continue
        k, (typ, width) = next(iter(keys)), next(iter(kinds))
        what = f"{c} +{off:#x} {k}"
        ctype = WIDTHS.get(typ, {}).get(width)
        if ctype is None:
            refused.append(f"{what}: a {typ} stored {width} bytes wide")
            continue
        others = sorted({n for o, w, ns in made[c] if o < off + width and off < o + w for n in ns})
        if others:
            refused.append(f"{what}: a value made from {', '.join(others)} is stored there too")
            continue
        if len(by_key[(c, k)]) != 1:
            refused.append(f"{what}: the property fills {len(by_key[(c, k)])} fields of the class")
            continue
        if all(s[5] != c for s in stores):
            refused.append(f"{what}: only a subclass's method fills it ({', '.join(sorted({s[5] for s in stores}))})")
            continue
        why = None
        for v, _w, at, fn, f, _c in stores:
            own = {("load", ("this",), RECORD, "i64"), ("load", OCS, CREATE_RECORD, "i64")}
            stores_f, vias, indexed = reach[f]
            others = {(g, a) for (g, a, path, w) in stores_f if len(path) == 1 and path[0] < off + width
                      and off < path[0] + w} - {(fn, at)}
            # where in f another store over the field is made: its own instruction, or the call it is
            # made through (a store in a helper: any other store over the field is one too many)
            later = {a if via is None else via for g, a in others for via in vias[(g, a)]}
            if v[3] not in own:
                why = f"read from another record than the object's own ({fn:#x})"
            elif not pp.postdominates(fn, at, v[4]):
                why = f"the store at {at:#x} does not follow the getter on every path"
            elif others and (fn != f or pp.reaches(f, at, later)
                             or not all(pp.postdominates(f, v[4], q) for q in later)):
                # another store the getter's does not end: after it, or on a path the getter is not on
                # (ScenarioOverrideVolume +0x15B: RemoveLocalAI on one branch, another value on the other)
                why = f"{f:#x} stores over the field again"
            elif indexed:
                why = f"{f:#x} writes into its object at an index"
            if why:
                break
        if why:
            refused.append(f"{what}: {why}")
            continue
        _v, _w, at, _fn, f, _c = min((s for s in stores if s[5] == c), key=lambda s: (s[4], s[2]))
        rows.append({"class": c, "offset": f"{off:#x}", "property": k, "type": typ, "ctype": ctype,
                     "reader": f"{f:#x}", "store": f"{at:#x}"})
    return rows, sorted(set(refused))


def relevant_functions(mc: Machinery, getters: Set[int]) -> Set[int]:
    """The functions a store of a property's value may be reached from: those calling the machinery
    or a getter, and their callers (RELEVANT_LEVELS)."""
    level = mc.callers(set(mc.cores) | mc.lookups | mc.makers | {mc.hash} | getters)
    out = set(level)
    for _ in range(RELEVANT_LEVELS):
        level = mc.callers(level) - out
        out |= level
    return out


def read(reader, fg, classes: List[Dict], base_of: Callable[[str], Optional[str]],
         param_reads: Optional[Callable[[int], Optional[Set]]] = None) -> Dict:
    """arguments.json's `properties`: the machinery, the fields it names and what was refused
    (`param_reads`: argcallees' param_reads, what a callee reads; a call's result is made from the
    properties among them, or from any it is handed where the callee cannot be read)."""
    by_name = {c["name"]: c for c in classes}
    mc = Machinery(reader, fg)
    if mc.hash is None or mc.lookup is None or not mc.cores:
        return {"machinery": machinery_json(mc), "rows": [], "refused": ["the machinery is not found"]}
    getters = mc.getters()
    pp = PropertyPaths(reader, fg, mc, getters, set(), relevant_functions(mc, getters), param_reads)
    pp.create = create_functions(by_name, pp)
    rows, refused = read_properties(pp, by_name, base_of)
    cut = sorted(f for f in set(introducers(by_name, base_of)) & pp.relevant if pp.fills(f) is None)
    return {"machinery": dict(machinery_json(mc), getters=len(getters), create=len(pp.create),
                              walked=sum(len(w) for w in pp._walks.values()), unkeyed=len(pp.unkeyed),
                              cut=[f"{f:#x}" for f in cut]),
            "rows": rows, "refused": refused}


def machinery_json(mc: Machinery) -> Dict:
    """The machinery as arguments.json records it."""
    return {"hash": f"{mc.hash:#x}" if mc.hash is not None else None,
            "lookup": f"{mc.lookup:#x}" if mc.lookup is not None else None,
            "key_makers": len(mc.makers), "record_lookups": len(mc.lookups), "keys": len(mc.keys),
            "cores": {t: f"{c:#x}" for c, t in sorted(mc.cores.items(), key=lambda kv: (kv[1], kv[0]))}}


def neutral(rows: Iterable[Dict]) -> List[Tuple]:
    """What the builds must agree on (no addresses)."""
    return sorted((r["class"], r["offset"], r["property"], r["type"], r["ctype"]) for r in rows)


def member_name(row: Dict) -> str:
    """The member name a row gives: m_ + its type's prefix + the property verbatim."""
    return f"m_{PREFIX[row['type']]}{row['property']}"


def proof_index(rows: Iterable[Dict]) -> Dict[str, Dict]:
    """{"prop:Class.Property": {self_class, offsets}}, for facts' proof check (facts.binding_index's
    shape): what a `prop:` proof may cite."""
    return {f"prop:{r['class']}.{r['property']}": {"self_class": r["class"], "offsets": {int(r["offset"], 16)}}
            for r in rows}


def report_lines(p: Optional[Dict]) -> List[str]:
    """The scan report's rows on the property readers (roadmap 3.6)."""
    if not p:
        return []
    m = p["machinery"]
    kinds = defaultdict(int)
    for r in p["rows"]:
        kinds[r["type"]] += 1
    why = defaultdict(int)
    for r in p["refused"]:
        why[re.sub(r"0x[0-9a-f]+|made from .*", "...", r.split(": ", 1)[-1])] += 1
    return [f"| Property machinery (roadmap 3.6): hash, descriptor lookup, cores by type | {m['hash']}, {m['lookup']}, "
            f"{', '.join(f'{t} {c}' for t, c in m['cores'].items())} |",
            f"| Key makers, record lookups, key statics, getters, functions handed the create struct | "
            f"{m['key_makers']}, {m['record_lookups']}, {m['keys']}, {m.get('getters', 0)}, {m.get('create', 0)} |",
            f"| Fields named by the property their class's reader fills them with | {len(p['rows'])}: "
            f"{', '.join(f'{t} {n}' for t, n in sorted(kinds.items()))} |",
            f"| Property stores refused, by reason | {len(p['refused'])}: "
            f"{'; '.join(f'{w} {n}' for w, n in sorted(why.items(), key=lambda kv: -kv[1]))} |",
            f"| CONTROL: getter calls whose key is not known; readers the walk cuts short (READER_BLOCKS) | "
            f"{m.get('unkeyed', 0)}; {len(m.get('cut', []))} |"]
