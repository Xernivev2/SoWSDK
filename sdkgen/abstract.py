# SPDX-License-Identifier: MIT
"""The tables of abstract classes (roadmap 3.3).

An abstract class has no ClassDef constructor, so the table reader (vtables.py) finds no table for
it. Its C++ constructor and destructor still store its table into `this` while one of its
descendants is built or destroyed (so that calls made there dispatch to its own functions), unless
the compiler removed the store: the next class's store overwrites it at once, so it is dead
whenever nothing between the two can call through the table.

THE CHAINS. For every class with a table: the tables stored into `[this]` by its constructor and by
its destructor (table slot 0), and by every function they call or jump to with `this` still in
rcx, following control flow on every path (cold parts and jumps into the same function included,
flowgraph.py). `this` is rcx at entry and every register a 64-bit move copies it into.

THE OWNER. A table stored in some chain and owned by no class is the table of the abstract class
whose descendants with tables are exactly the classes whose chains store it, when exactly one
abstract class has those descendants; and its slot 0 must be a destructor that frees exactly that
class's size (destructor.py), a second proof. Measured 2026-12-16, the same on both builds:
AINodeUsableAbstract (stored by its 18 descendants), AINodeSmartObject (15) and CinematicEffectBase
(2). For the other seven abstract classes no chain stores a table of theirs. Two tables stored in
chains belong to no ClassDef class. One is stored before BaseClass's by 416 classes: BaseClass's
own C++ base (LithTech's ILTBaseClass by its place). The other (`0x1824CBD` on Steam) is stored by
the 14 classes below CClientCinematicGameBase, by CinematicFireStream and by
CinematicMaterialController; its slot 0 frees 0x140 bytes, the size of both
CClientCinematicEditorBase and CClientCinematicGameBase, which have the same descendants, and two
of its users are below neither in the ClassDef table: a ClassDef parent is not always the C++ base
(roadmap 3.9).
"""

from __future__ import annotations

import collections
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP

from .vtables import _norm, mnemonic

DEPTH = 6                   # calls followed from a constructor or destructor
BUDGET = 4000               # instructions read in one function, over all its paths
VOLATILE = ("rax", "rcx", "rdx", "r8", "r9", "r10", "r11")


class ChainReader:
    """The tables stored into `this` along a function and what it calls with `this` (reader: a
    BindingReader, for its blocks; fg: a FlowGraph, for what is a jump inside one function)."""

    def __init__(self, reader, fg):
        self.r, self.fg = reader, fg
        self.base = reader.pe.image_base
        self._stores: Dict[Tuple[int, int], FrozenSet[int]] = {}

    def stores(self, fn: int, depth: int = DEPTH) -> FrozenSet[int]:
        key = (fn, depth)
        if key in self._stores:
            return self._stores[key]
        self._stores[key] = frozenset()             # recursion guard
        out: Set[int] = set()
        if depth >= 0 and self.r.pe.is_exec(fn):
            self._walk(fn, depth, out)
        self._stores[key] = frozenset(out)
        return self._stores[key]

    def _walk(self, fn: int, depth: int, out: Set[int]) -> None:
        base, prim = self.base, self.fg.primary(fn)
        work: List[Tuple[int, FrozenSet[str], Tuple]] = [(fn, frozenset({"rcx"}), ())]
        seen, n = set(), 0
        while work and n < BUDGET:
            pos, this_in, lea_in = work.pop()
            if (pos, this_in, lea_in) in seen:
                continue
            seen.add((pos, this_in, lea_in))
            this, lea = set(this_in), dict(lea_in)
            for insn in self.r._block(pos) or ():
                n += 1
                m, ops = mnemonic(insn), insn.operands
                if m == "lea" and len(ops) == 2 and ops[1].type == X86_OP_MEM and ops[1].mem.base == X86_REG_RIP \
                        and not ops[1].mem.index:
                    d = _norm(insn.reg_name(ops[0].reg))
                    lea[d] = insn.address + insn.size + ops[1].mem.disp - base
                    this.discard(d)
                    continue
                if m == "mov" and len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[1].type == X86_OP_REG:
                    b = _norm(insn.reg_name(ops[0].mem.base)) if ops[0].mem.base else None
                    if ops[0].size == 8 and b in this and not ops[0].mem.index and ops[0].mem.disp == 0:
                        src = _norm(insn.reg_name(ops[1].reg))
                        if src in lea:
                            out.add(lea[src])           # a table stored into [this]
                    continue
                if m == "mov" and len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG \
                        and ops[0].size == 8:
                    d, s = _norm(insn.reg_name(ops[0].reg)), _norm(insn.reg_name(ops[1].reg))
                    if s in this:
                        this.add(d)
                    else:
                        this.discard(d)
                    if s in lea:
                        lea[d] = lea[s]
                    else:
                        lea.pop(d, None)
                    continue
                if m in ("call", "jmp"):
                    t = ops[0].imm - base if ops and ops[0].type == X86_OP_IMM else None
                    if m == "jmp" and t is not None and self.fg.local(t, prim):
                        work.append((t, frozenset(this), tuple(sorted(lea.items()))))
                        break
                    if t is not None and "rcx" in this:
                        out.update(self.stores(t, depth - 1))
                    if m == "jmp":
                        break
                    for v in VOLATILE:                  # the callee may change them; this stays where kept
                        if v != "rcx":
                            this.discard(v)
                        lea.pop(v, None)
                    continue
                if m in ("ret", "int3", "ud2"):
                    break
                if m.startswith("j"):
                    state = (frozenset(this), tuple(sorted(lea.items())))
                    if ops and ops[0].type == X86_OP_IMM:
                        work.append((ops[0].imm - base,) + state)
                    work.append((insn.address - base + insn.size,) + state)
                    break
                try:
                    _rd, wr = insn.regs_access()
                except Exception:  # noqa: BLE001
                    wr = ()
                for w in wr:
                    v = _norm(insn.reg_name(w))
                    this.discard(v)
                    lea.pop(v, None)


def _descendants_with_tables(classes: Dict[str, Dict], name: str, tables: Dict[str, int]) -> Set[str]:
    out, todo = set(), list(classes[name]["children"])
    while todo:
        c = todo.pop()
        if c in tables:
            out.add(c)
        todo.extend(classes[c]["children"])
    return out


def owners(classes: Dict[str, Dict], tables: Dict[str, int], chains: Dict[str, FrozenSet[int]]) -> Dict:
    """{"owned": abstract class -> table, "unowned": table -> classes that store it}: `tables` maps
    each class with a table to it, `chains` each such class to the tables its chains store."""
    own = set(tables.values())
    users: Dict[int, Set[str]] = collections.defaultdict(set)
    for name, stored in chains.items():
        for t in stored:
            if t not in own:
                users[t].add(name)
    by_set: Dict[FrozenSet[str], List[str]] = collections.defaultdict(list)
    for n, c in classes.items():
        if c.get("abstract") and n not in tables:
            by_set[frozenset(_descendants_with_tables(classes, n, tables))].append(n)
    owned: Dict[str, int] = {}
    unowned: Dict[int, List[str]] = {}
    claimed: Dict[str, List[int]] = collections.defaultdict(list)
    for t, u in users.items():
        cand = by_set.get(frozenset(u), [])
        if len(cand) == 1:
            claimed[cand[0]].append(t)
        else:
            unowned[t] = sorted(u)
    for name, ts in claimed.items():
        if len(ts) == 1:                                # one table for one class, or none
            owned[name] = ts[0]
        else:
            for t in ts:
                unowned[t] = sorted(users[t])
    return {"owned": owned, "unowned": unowned}


def read_chains(classes: List[Dict], reader, fg) -> Dict[str, FrozenSet[int]]:
    """Each class with a table of its own -> the tables its constructor's and its destructor's
    (slot 0's) chains store (ChainReader)."""
    chain = ChainReader(reader, fg)
    out: Dict[str, FrozenSet[int]] = {}
    for c in classes:
        if c["vtable"]["status"] != "resolved" or not c["vtable"]["rva"]:
            continue
        fns = [int(c["ctor_rva"], 16)] if c.get("ctor_rva") else []
        if c["vtable"]["slots"]:
            fns.append(int(c["vtable"]["slots"][0], 16))
        out[c["name"]] = frozenset().union(*(chain.stores(f) for f in fns)) if fns else frozenset()
    return out


def recover(classes: List[Dict], chains: Dict[str, FrozenSet[int]], vt_reader, dtors, stops: Set[int],
            tree: Optional[Dict[str, Dict]] = None) -> Dict:
    """Read the abstract classes' tables into `classes` (status "recovered"); return what was found.
    `chains`: read_chains(); `vt_reader` walks a table (vtables.VTableReader), `dtors` proves slot
    0 (destructor.py); `tree`: the classes as C++ lays them out (hierarchy.view), whose descendants
    a table's users must be (the ClassDef line when not given)."""
    by = {c["name"]: c for c in classes}
    tree = tree if tree is not None else by
    tables = {n: int(by[n]["vtable"]["rva"], 16) for n in chains}
    found = owners(tree, tables, chains)
    all_stops = set(stops) | set(tables.values()) | set(found["owned"].values())
    refused: Dict[str, str] = {}
    for name, rva in sorted(found["owned"].items()):
        slots, why = vt_reader.walk(rva, all_stops)
        kids = [len(by[k]["vtable"]["slots"]) for k in _descendants_with_tables(tree, name, tables)]
        if not slots or (kids and len(slots) > min(kids)):
            refused[name] = f"its table at {rva:#x} reads {len(slots)} slots, more than a descendant's"
            continue
        dtor = dtors.destructor_of(slots[0], by[name]["size"])
        if dtor is None:                                # the second proof: slot 0 frees this class
            refused[name] = f"slot 0 of its table at {rva:#x} is no destructor freeing {by[name]['size']:#x} bytes"
            continue
        by[name]["vtable"] = {
            "status": "recovered", "rva": f"{rva:#x}", "slot_count": len(slots), "end_reason": why,
            "ctor_path": [], "slots": [f"{s:#x}" for s in slots],
            "destructor": {"frees": f"{dtor['frees']:#x}", "delete": f"{dtor['delete']:#x}"},
            "stored_by": len(_descendants_with_tables(tree, name, tables)),
        }
    return {"recovered": sorted(n for n in found["owned"] if n not in refused), "refused": refused,
            "unowned": {f"{t:#x}": u for t, u in sorted(found["unowned"].items())},
            "none": sorted(n for n, c in by.items() if c.get("abstract") and n not in found["owned"])}


def has_table(c: Dict) -> bool:
    """A class whose table is read: its own (resolved) or an abstract class's recovered one."""
    return (c.get("vtable") or {}).get("status") in ("resolved", "recovered")


def nearest(classes: Dict[str, Dict], name: str) -> Optional[str]:
    """The nearest ancestor of `name` whose table is read."""
    p = classes[name]["parent"]
    while p is not None and not has_table(classes[p]):
        p = classes[p]["parent"]
    return p
