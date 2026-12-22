# SPDX-License-Identifier: MIT
"""Names the exe's own diagnostic texts give (roadmap 3.12): C++ classes outside the ClassDef line,
members, and the classes of singletons.

MSVC writes `__FUNCTION__`, asserts and log lines into the exe as plain texts, and code loads each with
a rip-relative `lea`. A text says what the source called something; what it names is read from the code
around the load, never from the text being near. A load counts only where the control flow of the
function .pdata says holds it reaches it as that instruction (`holder`): a load anywhere else (leaf
code, bytes no flow reaches) leaves who uses the text unknown, and the text names nothing.

GATES. A conditional branch every path from a function's entry to a place takes the same way: taking
that way out of the flow leaves the place unreached (`gates`). What a branch tests is the last
instruction before it that writes the flags, a compare with zero of a field of `this` or of a global,
directly or through a register loaded from it in the same block (`tested`).

CLASSES. `__FUNCTION__` in a constructor is `X::X`. The class X is named where one function per build
loads the text and
- it loads no other constructor's text (an inlined member's or base's constructor brings its own);
- it stores tables at its own this + 0, and the last one it stores (no other such store can follow)
  is one table: a constructor stores its base's table, inlined, before its own;
- the class's size is known: what that table's slot 0, a scalar deleting destructor, frees, and what
  every call handing the constructor memory just allocated for a constant size allocates; the two
  agree where both are read (Steam's DRM hides one destructor, 0x6C71D00);
- no function that loads a text `X::Method` belongs to another named class's table and not to X's.
PREMISE: the class the function builds is the one its text names, not a member's whose constructor was
inlined into one that has no text of its own. Both builds must name the class alike (the comparison).
Checks of it, on both builds: each of the 58 classes (59 on GOG) whose two sizes are read is allocated at
the size its table frees, and each of the 9 `X::Method` texts whose function lies in a named class's
table lies in X's (CUIPauseMenuBaseLayer, avBinaryType, avMutex, avWinHttpTransport).

MEMBERS. A message that prints a condition, `m_bName == false` (or `= false`; `p->m_bName` is another
object's and names nothing), names the byte of `this` that condition reads: the text goes from its load straight to a call that takes it, with no branch on
the way (`printed`), and among the gates of that load, in a function of a ClassDef class's table,
exactly one tests a byte of `this`, letting it be zero. The byte lies in the own part of the class that
introduces the function. The name is the game's own source name.

SINGLETONS. `Multiple Xs constructed` is handed to a call (`uses`: the compiler loads a text before the
branch that decides on it, too) only where one global was found not null, and the function doing it,
X's constructor, stores its own `this` there: the global holds the X. Each
`X Singleton not instantiated!` is then handed on only where that global is null: one handed on where
another global is null and this one is not known to be refuses the name. One whose gates name no global,
or in code no function's flow reaches, is counted apart (`getters_unread`): it says nothing either way.
"""

from __future__ import annotations

import collections
import re
import struct
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_EFLAGS, X86_REG_RIP

from .destructor import DestructorReader
from .flowgraph import MAX_BLOCKS
from .hierarchy import view
from .methods import Methods
from .vtables import VTableReader, _norm, mnemonic

CONSTRUCTOR = re.compile(rb"(?<=\0)(?:\w+::)*(\w+)::\1(?=\0)")
METHOD = re.compile(rb"(?<=\0)(?:\w+::)*\w+::~?\w+(?=\0)")
QUOTED = re.compile(rb"(?<=\0)[\t\n\r\x20-\x7e]*\bm_[A-Za-z]\w* ==? false\b[\t\n\r\x20-\x7e]*(?=\0)")
QUOTED_MEMBER = re.compile(r"(?:(?<![\w.>])|(?<=\bthis->))(m_[A-Za-z]\w*) ==? false\b")    # not another object's
MULTIPLE = re.compile(rb"(?<=\0)Multiple (\w+)s constructed(?=\0)")
MISSING = re.compile(rb"(?<=\0)(\w+) Singleton not instantiated!(?=\0)")
GATE_BLOCKS = 400        # blocks of a function whose gates are read
_LEA = re.compile(rb"[\x48\x4C]\x8D[\x05\x0D\x15\x1D\x25\x2D\x35\x3D]", re.DOTALL)


def texts(pe, pattern) -> Dict[int, str]:
    """{address: text} for every C string of the data sections the pattern matches whole."""
    out: Dict[int, str] = {}
    for sec in pe.sections:
        if sec.executable or not sec.raw_size:
            continue
        raw = pe.section_raw(sec)
        for m in pattern.finditer(raw):
            out[sec.rva + m.start()] = m.group().decode("ascii")
    return out


def loads(pe, wanted: Iterable[int]) -> Dict[int, List[int]]:
    """{address: the places whose bytes read as `lea r64, [rip + it]`} in every code section."""
    want = set(wanted)
    out: Dict[int, List[int]] = collections.defaultdict(list)
    for sec in pe.sections:
        if not sec.executable or not sec.raw_size:
            continue
        raw = pe.section_raw(sec)
        for m in _LEA.finditer(raw, 0, max(0, len(raw) - 4)):
            p = m.start()
            t = sec.rva + p + 7 + struct.unpack_from("<i", raw, p + 3)[0]
            if t in want:
                out[t].append(sec.rva + p)
    return dict(out)


def writes_flags(insn) -> bool:
    """Whether the instruction changes the flags a conditional branch reads."""
    try:
        return X86_REG_EFLAGS in insn.regs_access()[1]
    except Exception:  # noqa: BLE001 - capstone raises on some encodings
        return True


class Diagnostics:
    """The texts of one image and the code that loads them (reader: a BindingReader; fg: its
    FlowGraph; go: its GlobalObjects, whose value walk follows `this`)."""

    def __init__(self, reader, fg, go):
        self.r, self.pe, self.fg, self.go = reader, reader.pe, fg, go
        self.base = reader.pe.image_base
        self.meth = Methods(reader, fg, go, {})
        self._flows: Dict[int, Optional[Dict[int, list]]] = {}
        _ = fg.entries                                   # the reader's call sites, which `allocated` reads
        self._vt = VTableReader(reader.pe)
        self._dr = DestructorReader(reader.pe)

    # -- what the code says ----------------------------------------------------------------------
    def flow(self, f: int) -> Optional[Dict[int, list]]:
        """{start: block} of the function f; None where the descent was cut short."""
        if f not in self._flows:
            got = dict(self.fg.reach(f, self.fg.primary(f)))
            self._flows[f] = got if len(got) < MAX_BLOCKS else None
        return self._flows[f]

    def holder(self, site: int) -> Optional[int]:
        """The function whose control flow reaches the `lea` at `site`: None in leaf code or where
        no flow of its .pdata function decodes one there."""
        f = self.fg.primary(site)
        for blk in (self.flow(f) or {}).values() if f is not None else ():
            for i in blk:
                if i.address - self.base == site:
                    return f if mnemonic(i) == "lea" else None
        return None

    def holders(self, pattern) -> Dict[str, List[Tuple[int, Optional[int]]]]:
        """{text: [(a load of it, its holder)]} for every text the pattern matches."""
        found = texts(self.pe, pattern)
        out: Dict[str, List[Tuple[int, Optional[int]]]] = collections.defaultdict(list)
        for at, sites in loads(self.pe, found).items():
            out[found[at]].extend((s, self.holder(s)) for s in sites)
        return {t: sorted(v, key=lambda x: x[0]) for t, v in sorted(out.items())}

    def gates(self, f: int, site: int) -> Optional[List[Tuple[list, int]]]:
        """[(a block a conditional branch ends, the place control goes)] for every branch each path
        from f's entry to `site` takes that way (GATES). None where f is too long to say."""
        blocks = self.flow(f)
        if blocks is None or len(blocks) > GATE_BLOCKS:
            return None
        primary = self.fg.primary(f)
        after = {p: set(self.fg.successors(b, primary)) for p, b in blocks.items()}
        goal = {p for p, b in blocks.items() if any(i.address - self.base == site for i in b)}
        # a branch's address -> the shortest block it ends: what lies there every path to it runs, while
        # a compare before a place code jumps to may not be the one that set the flags
        branches: Dict[int, int] = {}
        for p, b in blocks.items():
            if b and mnemonic(b[-1]).startswith("j") and len(after[p]) == 2:
                a = b[-1].address
                if a not in branches or len(b) < len(blocks[branches[a]]):
                    branches[a] = p

        def reached(cut: Tuple[int, int]) -> bool:
            work, seen = [f], set()
            while work:
                p = work.pop()
                if p in seen or p not in blocks:
                    continue
                if p in goal:
                    return True
                seen.add(p)
                last = blocks[p][-1].address if blocks[p] else None
                work.extend(s for s in after[p] if (last, s) != cut)
            return False
        return [(blocks[p], s) for a, p in sorted(branches.items()) for s in sorted(after[p])
                if not reached((a, s))]

    def tested(self, f: int, blk: list) -> Optional[Tuple[str, int, int, int]]:
        """("this" or "global", its offset or address, the width read, where control goes when it is
        zero) for the compare with zero the branch ending `blk` reads; None for any other test."""
        last = blk[-1]
        if mnemonic(last) not in ("je", "jne") or last.operands[0].type != X86_OP_IMM:
            return None
        k = next((k for k in range(len(blk) - 2, -1, -1) if writes_flags(blk[k])), None)
        if k is None:
            return None
        insn, ops = blk[k], blk[k].operands
        if len(ops) != 2 or mnemonic(insn) not in ("cmp", "test"):
            return None
        at = insn.address - self.base

        def zero(op) -> bool:
            if op.type == X86_OP_IMM:
                return op.imm == 0
            return op.type == X86_OP_REG and self._value(f, at, _norm(insn.reg_name(op.reg))) == ("imm", 0)
        if mnemonic(insn) == "test":
            if any(o.type != X86_OP_REG for o in ops) or ops[0].reg != ops[1].reg:
                return None
        elif not zero(ops[1]):
            return None
        op, where = ops[0], insn
        if op.type == X86_OP_REG:                         # a register loaded from it before, in this block
            reg = _norm(insn.reg_name(op.reg))
            where = next((i for i in reversed(blk[:k]) if self._writes(i, reg)), None)
            if where is None or mnemonic(where) not in ("mov", "movzx") or where.operands[1].type != X86_OP_MEM \
                    or op.size < where.operands[1].size:
                return None
            op = where.operands[1]
        if op.type != X86_OP_MEM or op.mem.index:
            return None
        if op.mem.base == X86_REG_RIP:
            what = ("global", where.address - self.base + where.size + op.mem.disp)
        elif op.mem.base and self._value(f, where.address - self.base, _norm(where.reg_name(op.mem.base))) == ("this", f):
            what = ("this", op.mem.disp)
        else:
            return None
        nxt = last.address - self.base + last.size
        return (*what, op.size, last.operands[0].imm - self.base if mnemonic(last) == "je" else nxt)

    def _value(self, f: int, at: int, reg: str):
        return (self.go.values_before(f, [at]).get(at) or {}).get(reg)

    @staticmethod
    def _writes(insn, reg: str) -> bool:
        try:
            return any(_norm(insn.reg_name(w)) == reg for w in insn.regs_access()[1])
        except Exception:  # noqa: BLE001 - capstone raises on some encodings
            return True

    def null_gates(self, f: int, site: int, kind: str) -> Optional[List[Tuple[int, int, bool]]]:
        """[(offset or address, width, whether it is zero on the way to `site`)] for the gates of
        `site` that test a field of this ("this") or a global ("global") against zero."""
        gates = self.gates(f, site)
        if gates is None:
            return None
        out = []
        for blk, way in gates:
            t = self.tested(f, blk)
            if t is not None and t[0] == kind:
                out.append((t[1], t[2], way == t[3]))
        return out

    def printed(self, site: int) -> bool:
        """The text the `lea` at `site` loads goes straight to a call as one of its arguments: no
        branch, return or other call comes first, and nothing writes its register."""
        reg, pos, seen = None, site, set()
        while pos not in seen:
            seen.add(pos)
            for i in self.r._block(pos):
                m = mnemonic(i)
                if reg is None:
                    reg = _norm(i.reg_name(i.operands[0].reg))
                elif m == "call":
                    return reg in ("rcx", "rdx", "r8", "r9")
                elif m == "jmp" and i.operands[0].type == X86_OP_IMM:
                    pos = i.operands[0].imm - self.base
                elif self._writes(i, reg):
                    return False
        return False                                      # the block ends at a branch or a return

    def uses(self, f: int, text: Set[int]) -> List[int]:
        """The calls in f, and its jumps to other functions, that take the text at one of the
        addresses as their first argument."""
        primary = self.fg.primary(f)
        sites = [a for a, i in self.meth.insns(f).items()
                 if i.operands and i.operands[0].type == X86_OP_IMM and (mnemonic(i) == "call" or (
                     mnemonic(i) == "jmp" and not self.fg.local(i.operands[0].imm - self.base, primary)))]
        vals = self.go.values_before(f, sites) if sites else {}
        return sorted(a for a in sites if (v := (vals.get(a) or {}).get("rcx")) and v[0] == "rip" and v[1] in text)

    # -- constructors ----------------------------------------------------------------------------
    def own_table(self, f: int) -> Tuple[Optional[int], str]:
        """(the table f leaves at its own this + 0, why there is none): the one store there no other
        can follow."""
        insns = self.meth.insns(f)
        sites = {}
        for a, i in insns.items():
            ops = i.operands
            if len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].mem.base and not ops[0].mem.index \
                    and ops[0].mem.disp == 0 and mnemonic(i) not in ("cmp", "test", "lea"):
                sites[a] = (_norm(i.reg_name(ops[0].mem.base)), i)
        vals = self.go.values_before(f, list(sites)) if sites else {}
        stores: Dict[int, Optional[int]] = {}
        for a, (b, i) in sites.items():
            st = vals.get(a) or {}
            if st.get(b) != ("this", f):
                continue
            v = st.get(_norm(i.reg_name(i.operands[1].reg))) if i.operands[1].type == X86_OP_REG else None
            whole = mnemonic(i) == "mov" and i.operands[0].size == 8
            stores[a] = v[1] if whole and v and v[0] == "rip" else None
        if not stores:
            return None, "it stores no table at its object's start"
        final = set()
        for a in stores:
            nxt = a + insns[a].size
            after = {i.address - self.base for _p, blk in self.fg.reach(nxt, self.fg.primary(f)) for i in blk}
            if not after & set(stores):
                final.add(stores[a])
        if len(final) != 1 or None in final:
            return None, "what it leaves at its object's start is no one table"
        return final.pop(), ""

    def slots(self, table: int) -> List[int]:
        return self._vt.walk(table, self._vt.lea_targets())[0]

    def allocated(self, f: int) -> Set[int]:
        """The constant sizes of the memory f's direct callers hand it fresh from a call."""
        out = set()
        for s in self.r.sites.get(f, ()):
            fn = self.fg.primary(s)
            v = self._value(fn, s, "rcx") if fn is not None else None
            if v and v[0] == "ret" and v[2] and v[2][0] == "imm":
                out.add(v[2][1])
        return out

    def base_of(self, f: int) -> Optional[Dict]:
        """The one constructor f calls on its own this, with the table it leaves there: the C++ base's."""
        got = {}
        for g, rcx in self.meth.calls(f):
            if rcx == ("this", f) and g not in got:
                t, _why = self.own_table(g)
                if t is not None and self.slots(t):
                    got[g] = t
        if len(got) != 1:
            return None
        (g, t), = got.items()
        return {"constructor": g, "table": t}

    # -- the three rules -------------------------------------------------------------------------
    def classes(self, taken: Set[str], methods: Dict[str, List[Tuple[int, Optional[int]]]]) -> Tuple[List[Dict], Dict[str, str]]:
        """(the classes the constructor texts name, {text: why it names none}) (CLASSES). `taken`: the
        ClassDef classes' names; `methods`: holders(METHOD)."""
        found = self.holders(CONSTRUCTOR)
        by_fn: Dict[int, Set[str]] = collections.defaultdict(set)
        for text, sites in found.items():
            for _s, f in sites:
                if f is not None:
                    by_fn[f].add(text)
        rows, refused = [], {}
        for text, sites in found.items():
            why, row = self._class(text, sites, by_fn)
            if row is not None and row["class"] in taken:
                why, row = "a ClassDef class has the name", None
            if row is None:
                refused[text] = why
            else:
                rows.append(row)
        for key, what in (("class", "name"), ("table", "table")):
            many = {v for v, n in collections.Counter(r[key] for r in rows).items() if n > 1}
            for r in [r for r in rows if r[key] in many]:
                refused[r["text"]] = f"two texts give one {what}"
                rows.remove(r)
        for r in self._other_owners(rows, methods):
            refused[r["text"]] = "a method the texts give it lies in another class's table"
            rows.remove(r)
        return rows, refused

    def _class(self, text: str, sites, by_fn) -> Tuple[str, Optional[Dict]]:
        fns = {f for _s, f in sites}
        if None in fns:
            return "a load of it lies where no function's flow reaches", None
        if len(fns) != 1:
            return f"{len(fns)} functions load it", None
        f, = fns
        if len(by_fn[f]) != 1:
            return "its function loads another constructor's text", None
        table, why = self.own_table(f)
        if table is None:
            return why, None
        slots = self.slots(table)
        dtor = self._dr.read(slots[0]) if slots else None
        allocated = self.allocated(f)
        sizes = allocated | ({dtor["frees"]} if dtor else set())
        if not slots or not sizes:
            return "nothing gives its class's size" if slots else "what it stores is no table", None
        if len(sizes) != 1:
            return "its class's size is not one", None
        return "", {"class": text.split("::")[-1], "text": text, "constructor": f, "table": table, "slots": slots,
                    "size": sizes.pop(), "freed": dtor is not None, "allocated": bool(allocated), "base": self.base_of(f), "methods": []}

    def _other_owners(self, rows: List[Dict], methods) -> List[Dict]:
        """The rows a text `X::Method` speaks against: its one function lies in another named class's
        table and not in X's. Each that lies in X's own is added to its row's `methods`."""
        against = []
        by = {r["class"]: r for r in rows}
        for text, sites in methods.items():
            cls, _, name = text.rpartition("::")
            r = by.get(cls.split("::")[-1])
            fns = {f for _s, f in sites}
            if r is None or name == r["class"] or len(fns) != 1 or None in fns:
                continue
            f, = fns
            at = [k for k, s in enumerate(r["slots"]) if s == f]
            if len(at) == 1:
                r["methods"].append({"name": name, "slot": at[0], "function": f})
            elif not at and any(f in o["slots"] for o in rows) and r not in against:
                against.append(r)
        return against

    def members(self, classes: Dict[str, Dict]) -> Tuple[List[Dict], Dict[str, str]]:
        """(the members the printed conditions name, {text: why it names none}) (MEMBERS)."""
        by = view(classes)
        rows, refused = [], {}
        for text, sites in self.holders(QUOTED).items():
            names = set(QUOTED_MEMBER.findall(text))
            got, why = set(), "it quotes no one member of its object" if len(names) != 1 else ""
            for site, f in sites if not why else ():
                cls = introduced_by(f, by) if f is not None else None
                if cls is None:
                    why = "a function of no ClassDef class's table loads it"
                    break
                if not self.printed(site):
                    why = "a load of it does not go straight to a call"
                    break
                gates = self.null_gates(f, site, "this")
                zero = sorted({o for o, w, null in gates or () if w == 1 and null})
                if len(zero) != 1:
                    why = f"{len(zero)} bytes of this must be zero where it is loaded"
                    break
                got.add((cls, zero[0], f))
            if not why and len(got) != 1:
                why = "its loads disagree"
            if not why:
                (cls, off, f), = got
                parent = by[cls]["parent"]
                if not (by[parent]["size"] if parent else 0) <= off < by[cls]["size"]:
                    why = "the byte lies outside the class's own part"
            if why:
                refused[text] = why
                continue
            rows.append({"class": cls, "offset": off, "member": names.pop(), "text": text, "function": f,
                         "loads": [s for s, _f in sites]})
        for key in (lambda r: (r["class"], r["offset"]), lambda r: (r["class"], r["member"])):
            many = {k for k in map(key, rows) if len({(r["offset"], r["member"]) for r in rows if key(r) == k}) > 1}
            for r in [r for r in rows if key(r) in many]:
                refused[r["text"]] = "another text gives the byte another name, or the name another byte"
                rows.remove(r)
        return rows, refused

    def singletons(self) -> Tuple[List[Dict], Dict[str, str]]:
        """(the globals the singletons' texts name, {class: why its texts name none}) (SINGLETONS)."""
        def by_class(pattern) -> Dict[str, Tuple[Set[int], List]]:
            at = texts(self.pe, pattern)
            return {pattern.search(b"\0" + t.encode() + b"\0").group(1).decode():
                    ({a for a, x in at.items() if x == t}, v) for t, v in self.holders(pattern).items()}
        missing = by_class(MISSING)
        rows, refused = [], {}
        for cls, (at, sites) in by_class(MULTIPLE).items():
            why, g, read = self._singleton(at, sites, *missing.get(cls, (set(), [])))
            if why:
                refused[cls] = why
                continue
            f = sites[0][1]
            table, _why = self.own_table(f)
            slots = self.slots(table) if table is not None else []
            dtor = self._dr.read(slots[0]) if slots else None
            rows.append({"class": cls, "global": g, "constructor": f, "getters": read,
                         "getters_unread": len(missing.get(cls, ((), ()))[1]) - read,
                         "table": table if slots else None, "slots": slots, "size": dtor["frees"] if dtor else None})
        for cls in missing:
            if cls not in refused and cls not in {r["class"] for r in rows}:
                refused[cls] = "no constructor's text"
        return rows, refused

    def _tested_globals(self, f: Optional[int], text: Set[int], null: bool) -> Set[int]:
        """The globals found null (or not null) wherever f hands the text on, over every such use."""
        out: Set[int] = set()
        for u in self.uses(f, text) if f is not None else ():
            out |= {g for g, w, z in self.null_gates(f, u, "global") or () if w == 8 and z == null}
        return out

    def _singleton(self, at: Set[int], sites, missing_at: Set[int], getters) -> Tuple[str, Optional[int], int]:
        """(why the texts name no global, the global, how many getters' gates were read)."""
        if len(sites) != 1 or sites[0][1] is None:
            return "its constructor's text is not loaded by one function's flow, once", None, 0
        (_site, f), = sites
        found = self._tested_globals(f, at, null=False)
        if len(found) != 1:
            return f"{len(found)} globals must be set where its constructor's text is handed on", None, 0
        g, = found
        if not self._stores_this(f, g):
            return "its constructor does not store its this there", None, 0
        read = 0
        for s, h in getters:
            null = self._tested_globals(h, missing_at, null=True)
            if null and g not in null:
                return f"the text at {s:#x} is handed on where another global is null", None, 0
            read += bool(null)
        return "", g, read

    def _stores_this(self, f: int, g: int) -> bool:
        """f stores its own this, whole, into the global g, and nothing else there."""
        sites = {}
        for a, i in self.meth.insns(f).items():
            ops = i.operands
            if len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].mem.base == X86_REG_RIP \
                    and a + i.size + ops[0].mem.disp == g and mnemonic(i) not in ("cmp", "test", "lea"):
                sites[a] = i
        return bool(sites) and all(
            mnemonic(i) == "mov" and i.operands[0].size == 8 and i.operands[1].type == X86_OP_REG
            and self._value(f, a, _norm(i.reg_name(i.operands[1].reg))) == ("this", f) for a, i in sites.items())


def introduced_by(fn: int, by: Dict[str, Dict]) -> Optional[str]:
    """The class (hierarchy.view) whose table first holds the function: the one every other class
    holding it derives from. None where no table holds it, or no one class is so."""
    text = f"{fn:#x}"
    held = [n for n, c in by.items() if text in ((c.get("vtable") or {}).get("slots") or ())]

    def line(n: Optional[str]) -> List[str]:
        out = []
        while n is not None:
            out.append(n)
            n = by[n]["parent"]
        return out
    tops = [n for n in held if all(n in line(m) for m in held)]
    return tops[0] if len(tops) == 1 else None


def read(reader, fg, go, classes: List[Dict]) -> Dict:
    """`diagnostics` in arguments.json: what the texts name, and why each other text names nothing."""
    d = Diagnostics(reader, fg, go)
    by_name = {c["name"]: c for c in classes}
    named, no_class = d.classes(set(by_name), d.holders(METHOD))
    members, no_member = d.members(by_name)
    singles, no_single = d.singletons()
    h: Callable[[Optional[int]], Optional[str]] = lambda x: None if x is None else f"{x:#x}"
    return {
        "classes": [{**r, "constructor": h(r["constructor"]), "table": h(r["table"]), "slots": [h(s) for s in r["slots"]],
                     "size": h(r["size"]),
                     "base": {k: h(v) for k, v in r["base"].items()} if r["base"] else None,
                     "methods": [{**m, "function": h(m["function"])} for m in r["methods"]]} for r in named],
        "classes_refused": no_class,
        "members": [{**r, "offset": h(r["offset"]), "function": h(r["function"]), "loads": [h(s) for s in r["loads"]]}
                    for r in members],
        "members_refused": no_member,
        "singletons": [{**r, "global": h(r["global"]), "constructor": h(r["constructor"]), "table": h(r["table"]),
                        "slots": [h(s) for s in r["slots"]], "size": h(r["size"])} for r in singles],
        "singletons_refused": no_single,
    }


def proof_index(rows: Iterable[Dict]) -> Dict[str, Dict]:
    """{"text:Class.Member": {self_class, offsets}}: what a `text:` proof may cite (facts' index)."""
    return {f"text:{r['class']}.{r['member']}": {"self_class": r["class"], "offsets": {int(r["offset"], 16)}} for r in rows}


def neutral(d: Dict) -> Tuple:
    """What the builds must agree on (no addresses): a class's size and slots, that a base's constructor
    is known and how its methods' texts fit; a member's byte; a singleton's size, slots and getters."""
    return (sorted((r["class"], r["size"], len(r["slots"]), r["allocated"], r["base"] is not None,
                    tuple((m["name"], m["slot"]) for m in r["methods"])) for r in d["classes"]),
            sorted((r["class"], r["offset"], r["member"], r["text"]) for r in d["members"]),
            sorted((r["class"], r["size"] or "", len(r["slots"]), r["getters"], r["getters_unread"]) for r in d["singletons"]))


def report_lines(d: Optional[Dict]) -> List[str]:
    """The scan report's rows on what the texts name."""
    if not d:
        return []
    cs = d["classes"]
    return [f"| C++ classes outside the ClassDef line their constructors' own texts name (roadmap 3.12) | {len(cs)}: "
            f"{sum(1 for r in cs if r['allocated'])} allocated at the size their destructor frees; "
            f"{len(d['classes_refused'])} texts refused |",
            f"| CONTROL: texts X::Method whose function lies in a named table: in X's | "
            f"{sum(len(r['methods']) for r in cs)}; in another's "
            f"{sum(1 for w in d['classes_refused'].values() if w.startswith('a method'))} |",
            f"| Members a printed condition quotes | {len(d['members'])}: "
            f"{', '.join(r['class'] + '::' + r['member'] for r in d['members'])}; {len(d['members_refused'])} refused |",
            f"| Singletons their messages name (global, getters read) | {len(d['singletons'])}: "
            + "; ".join(f"{r['class']} {r['global']}, {r['getters']}" for r in d["singletons"])
            + f"; {len(d['singletons_refused'])} refused |"]


def derived_lines(d: Optional[Dict]) -> List[str]:
    """derived.md's section on the classes and singletons the texts name, and the texts refused."""
    if not d:
        return []
    lines = ["", f"## C++ classes the exe's own texts name ({len(d['classes'])}, and {len(d['singletons'])} singletons)", "",
             "Classes outside the ClassDef line (roadmap 3.12, sdkgen/diagnostics.py); addresses are this build's.", "",
             "| Class | Size | Slots | Table | Constructor | Base's constructor | Global |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in d["classes"] + d["singletons"]:
        lines.append(f"| {r['class']} | {r['size'] or 'not known'} | {len(r['slots']) or '-'} | {r['table'] or 'none'} | "
                     f"{r['constructor']} | {(r.get('base') or {}).get('constructor', '-')} | {r.get('global', '-')} |")
    refused = {**d["classes_refused"], **d["members_refused"], **d["singletons_refused"]}
    lines += ["", f"Texts refused ({len(refused)}):", ""]
    return lines + [f"- {t}: {why}" for t, why in sorted(refused.items())]
