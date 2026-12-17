# SPDX-License-Identifier: MIT
"""Method ownership (roadmap 3.4, step 2): which classes each function is a method of, and which
class each member of a class's objects holds, as far as the calls its methods make show.

- SLOT: a function in a class table (census.py) is a method of that table's class.
- BUILD: a function that stores a class's table at its own `this` (a constructor or a destructor:
  the census's store, whose base register holds rcx at entry, as globalobj.values_before follows
  it through copies and the frame) is a method of that class. A function with a .pdata row holds
  the stores in its row; leaf code (no row) holds those its own flow reaches from a call's target,
  read where a call reaches it: the nearest entry before a store proves nothing, since any byte E8
  reads as a call to somewhere (GOG's FireProp destructor calls 0x1BACE8, whose store a false
  entry at 0x1BACEB reaches as well).
- THIS: a direct call in a method f handed f's own `this` in rcx (rcx at entry, or a copy kept in
  another register or in f's frame) is to a method of f's classes: the object is the same. Owners
  spread so to a fixpoint; each function is read once, and at most MAX_FUNCTIONS are read
  (`read_all` says the fixpoint was reached, so the result does not depend on the order).
- MEMBER: a direct call in a method f handed `[this + off]` in rcx (an 8-byte member of f's object,
  off > 0) is to a method of the class the object that member points at is: the classes owning
  that callee are the member's candidates.
- INNER: a direct call in a method f handed `this + off` in rcx (off > 0) is to a method of the
  object inside f's at off: the classes owning the callee are that object's candidates, and a
  callee that builds a class (BUILD) names it.

Both are LEADs, not proofs: a function owned by one class may also be a method of a class above,
called on other objects too. A store into the member of an object that class's constructor builds
proves it (step 3).
"""

from __future__ import annotations

import collections
from typing import Dict, Iterable, List, Optional, Set, Tuple

from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from .census import WINDOW
from .vtables import _norm, mnemonic

MAX_FUNCTIONS = 60000   # functions read while owners spread
MAX_INSNS = 3000        # instructions read of one function


class Methods:
    """Owners and members over one image (reader: a BindingReader; fg: a FlowGraph; go: a
    GlobalObjects, whose propagation follows `this`; tables: census.Census.tables)."""

    def __init__(self, reader, fg, go, tables: Dict[int, Dict]):
        self.r, self.fg, self.go = reader, fg, go
        self.base = reader.pe.image_base
        self.tables = tables
        self._owners: Optional[Dict[int, Set[int]]] = None
        self._builds: Optional[Dict[int, Set[int]]] = None         # functions with a .pdata row
        self._leaf_built: Dict[int, Set[int]] = {}                 # leaf code, as calls reach it
        self._sites: Optional[Tuple[Dict, Dict]] = None
        self._handed: Dict[Tuple[str, int, int], Set[int]] = {}   # (how, method, offset) -> callees
        self.read = 0                                              # functions read
        self.read_all = False                                      # owners spread to a fixpoint

    # -- what the code says ----------------------------------------------------------------------
    def calls(self, f: int) -> List[Tuple[int, tuple]]:
        """(callee, rcx's value) for every direct call in f (rcx as values_before gives it, inner
        objects included)."""
        insns = {}
        for _p, blk in self.fg.reach(f, self.fg.primary(f)):
            for i in blk:
                insns[i.address - self.base] = i
            if len(insns) > MAX_INSNS:
                break
        sites = [a for a, i in insns.items()
                 if mnemonic(i) == "call" and i.operands and i.operands[0].type == X86_OP_IMM]
        if not sites:
            return []
        vals = self.go.values_before(f, sites, inner=True)
        return [(insns[a].operands[0].imm - self.base, (vals.get(a) or {}).get("rcx")) for a in sites]

    def store_after(self, lea: int) -> Optional[Tuple[int, str]]:
        """(the store's address, its base register) for the census's store of the table a `lea`
        loads: the first `mov qword ptr [x], r` of that register within WINDOW instructions."""
        ins = list(self.r.md.disasm(self.r.pe.read(lea, 16 * (WINDOW + 1)), self.base + lea, WINDOW + 1))
        if not ins or mnemonic(ins[0]) != "lea":
            return None
        r = ins[0].operands[0].reg
        for i in ins[1:]:
            ops = i.operands
            if (mnemonic(i) == "mov" and len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].size == 8
                    and ops[0].mem.base and not ops[0].mem.index and ops[0].mem.disp == 0
                    and ops[1].type == X86_OP_REG and ops[1].reg == r):
                return i.address - self.base, _norm(i.reg_name(ops[0].mem.base))
        return None

    def stores(self) -> Tuple[Dict[int, List[Tuple[int, str, int]]], Dict[int, Tuple[str, int]]]:
        """The census's stores: ({the .pdata function holding them: [(store, base register,
        table)]}, {a store in leaf code: (base register, table)})."""
        if self._sites is None:
            by_fn: Dict[int, List[Tuple[int, str, int]]] = collections.defaultdict(list)
            leaf: Dict[int, Tuple[str, int]] = {}
            for t, v in self.tables.items():
                for lea in v.get("stores", ()):
                    got = self.store_after(lea)
                    if got is None:
                        continue
                    fn = self.fg.primary(lea)
                    if fn is None:
                        leaf[got[0]] = (got[1], t)
                    else:
                        by_fn[fn].append((got[0], got[1], t))
            self._sites = (dict(by_fn), leaf)
        return self._sites

    def builds(self) -> Dict[int, Set[int]]:
        """{function with a .pdata row: the tables it stores at its own this} (BUILD)."""
        if self._builds is not None:
            return self._builds
        by_fn, _leaf = self.stores()
        out: Dict[int, Set[int]] = {}
        for fn, stores in by_fn.items():
            vals = self.go.values_before(fn, [a for a, _b, _t in stores])
            for a, base, t in stores:
                if (vals.get(a) or {}).get(base) == ("this", fn):
                    out.setdefault(fn, set()).add(t)
        self._builds = out
        return out

    def build_of(self, g: int) -> Set[int]:
        """The tables g stores at its own this: builds()'s for a function with a .pdata row; for
        leaf code, the stores its own flow reaches from g."""
        if self.fg.primary(g) is not None:
            return self.builds().get(g, set())
        if g not in self._leaf_built:
            leaf = self.stores()[1]
            sites = [i.address - self.base for _p, blk in self.fg.reach(g) for i in blk
                     if i.address - self.base in leaf]
            vals = self.go.values_before(g, sites) if sites else {}
            self._leaf_built[g] = {leaf[a][1] for a in sites
                                   if (vals.get(a) or {}).get(leaf[a][0]) == ("this", g)}
        return self._leaf_built[g]

    # -- owners and members ----------------------------------------------------------------------
    def owners(self) -> Dict[int, Set[int]]:
        """{function: the tables of the classes it is a method of} (SLOT, BUILD, then THIS)."""
        if self._owners is not None:
            return self._owners
        owners: Dict[int, Set[int]] = collections.defaultdict(set)
        for t, v in self.tables.items():
            for f in v["slots"]:
                owners[f].add(t)
        for f, ts in self.builds().items():
            owners[f] |= ts
        work = sorted(owners)
        seen: Dict[int, List[Tuple[int, tuple]]] = {}
        while work:
            f = work.pop()
            if f not in seen:
                if len(seen) >= MAX_FUNCTIONS:
                    work.append(f)
                    break
                seen[f] = self.calls(f)
                for g, rcx in seen[f]:
                    if rcx and rcx[0] in ("member", "inner") and rcx[1] == f and rcx[2] > 0:
                        self._handed.setdefault((rcx[0], f, rcx[2]), set()).add(g)
                    built = self.build_of(g) if self.fg.primary(g) is None else None
                    if built and not built <= owners[g]:
                        owners[g] |= built                     # leaf code that builds a class
                        work.append(g)
            for g, rcx in seen[f]:
                if rcx == ("this", f):
                    new = owners[f] - owners[g]
                    if new:
                        owners[g] |= new
                        work.append(g)
        self.read = len(seen)
        self.read_all = not work
        self._owners = owners
        return owners

    def members(self, of: Iterable[int]) -> Dict[Tuple[int, str, int], Dict]:
        """{(table, how, offset): {"candidates": the tables of the classes the callees are methods
        of (for an inner object, the ones they build when any builds one), "callees", "one": the
        table when one class alone is a candidate}} for the members ("member": a pointer) and inner
        objects ("inner") of the classes whose tables are `of`."""
        owners = self.owners()
        wanted = set(of)
        handed: Dict[Tuple[int, str, int], Set[int]] = {}   # every method's callees, pooled first:
        for (how, f, off), callees in self._handed.items():  # no order of the methods decides
            for t in owners.get(f, ()) & wanted:
                handed.setdefault((t, how, off), set()).update(callees)
        found: Dict[Tuple[int, str, int], Dict] = {}
        for key, callees in handed.items():
            built = [g for g in callees if self.build_of(g)] if key[1] == "inner" else []
            owned = built or [g for g in callees if owners.get(g)]
            if not owned:
                continue
            cands: Set[int] = set()
            for g in owned:
                cands |= self.build_of(g) if built else owners[g]
            found[key] = {"candidates": cands, "callees": set(owned), "built": bool(built),
                          "one": next(iter(cands)) if len(cands) == 1 else None}
        return found


def candidates_json(found: Dict[Tuple[int, str, int], Dict], tables: Dict[int, Dict],
                    names: Dict[int, str]) -> List[Dict]:
    """The members as data: the owning class (by its ClassDef name), the offset, whether it is a
    pointer ("member") or an object inside ("inner"), whether a constructor names it, and the class
    it holds where one class alone is a candidate (a ClassDef class by name, an RTTI class by its
    type name, an unnamed one by its table and slot count); where several are, how many of each
    kind (a function every class's methods call with their this has thousands)."""
    def holder(t: int) -> Dict:
        v = tables[t]
        out = {"table": f"{t:#x}", "kind": v["kind"], "slots": len(v["slots"])}
        if t in names:
            out["class"] = names[t]
        elif v["rtti"]:
            out["rtti"] = v["rtti"]
        return out
    rows = []
    for (t, how, off), e in found.items():
        if t not in names:
            continue
        row = {"class": names[t], "offset": f"{off:#x}", "how": how, "status": "LEAD", "built": e["built"]}
        if e["one"] is not None:
            row["holds"] = holder(e["one"])
        else:
            kinds = collections.Counter(tables[x]["kind"] for x in e["candidates"])
            row["candidates"] = {k: kinds[k] for k in ("classdef", "rtti", "unnamed")}
        row["callees"] = [f"{g:#x}" for g in sorted(e["callees"])]
        rows.append(row)
    return sorted(rows, key=lambda r: (r["class"], int(r["offset"], 16), r["how"]))
