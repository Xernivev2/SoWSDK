# SPDX-License-Identifier: MIT
"""The fields a virtual accessor's implementations read and store (roadmap 3.6).

A script getter or setter whose only effect on self is one call through self's table (GameBase:
SetVisible calls slot 0x18 and does nothing else) names no field itself, but each function the
tables hold in that slot is its implementation for the classes that hold it, and reads as a named
method does: GameBase's slot 0x19 returns whether its byte at +0xE9 is nonzero, its slot 0x18 stores
the bool there.

WHICH BINDINGS. One slot called, no field, path or other call of self (derive.thin_virtuals); a
getter takes self and pushes what that slot returns, whole (a constant pushed on another path aside: a
null self's), in the one register it is read from; a setter takes self and one value, pushes nothing,
and hands the value to that slot whole, in the one register it is handed in.

WHAT IS READ of each implementation, by the readers the named methods use: `path`, the field it
returns (retpaths, read in the getter's register); `stored`, the one field of its object it stores the
argument in, where it stores it nowhere not known (storepaths, a bool's with truths); `written`, the
one field of its object it writes, of a value made from the argument (writepaths); and `into`, every
field of its object it is known to store the argument in or to write a value made from it to, whether
or not anything else is known: two setters that store into one field (LightBase's SetHidden and
SetVisible both store theirs at +0x121) name neither. Every implementation is listed with the classes
whose tables hold it, one that shows nothing too.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Set, Tuple

from .derive import thin_virtuals
from .slotproof import holders

NUMBER = frozenset({"zext", "sext", "i2f", "f2i"})      # a number's own conversions between C and Lua


def pushed_register(row: Dict, slot: int) -> Optional[str]:
    """The register a getter's handler reads slot `slot`'s result from, where its one Lua result is
    that value whole, or a constant on another path; None otherwise."""
    results = row.get("results") or []
    if len(results) != 1:
        return None
    values = [p.get("value") or {} for p in results[0]["pushes"]]
    of_slot = [v for v in values if v.get("from") == "call" and v["call"] == {"kind": "slot", "slot": slot}]
    if not of_slot or any(v not in of_slot and v.get("from") != "constant" for v in values):
        return None
    regs = {v["register"] for v in of_slot}
    return regs.pop() if len(regs) == 1 and all(set(v["conv"]) <= NUMBER for v in of_slot) else None


def handed(row: Dict, slot: int) -> Optional[Tuple[str, Optional[str]]]:
    """(register, C type) a setter's handler hands its Lua argument to slot `slot` in, whole and to
    nothing else; None otherwise."""
    got = set()
    for f in row.get("flows") or []:
        for p in f["params"]:
            if f["target"] != {"kind": "slot", "slot": slot} or f.get("rcx") != "self" or p["arg"] != 2 \
                    or p["conv"] or p["through"]:
                return None
            got.add((p["via"], p.get("c_type")))
    return got.pop() if len(got) == 1 else None


def read(rows: List[Dict], bindings: List[Dict], classes: Dict[str, Dict],
         path: Callable[[int, Set[str]], Optional[Dict]],
         stored: Callable[[int, Dict[int, str], Set[int]], Optional[Dict]],
         written: Callable[[int, Dict[int, str]], Optional[Dict]],
         into: Callable[[int, str, bool], List[Dict]]) -> List[Dict]:
    """`slot_accessors` of arguments.json: each such binding with its implementations and what each
    reads or stores. `rows`: arguments.json's bindings; `bindings`: bindings.json's; `classes`: as C++
    lays them out (hierarchy.view)."""
    row_of = {f"{r['class']}:{r['member']}": r for r in rows}
    out = []
    for b in thin_virtuals(bindings):
        name, slot = f"{b['class']}:{b['member']}", b["vslots"][0]
        row = row_of.get(name)
        if row is None or b["self_class"] not in classes:
            continue
        shape = (b["lua_args"], b["lua_results"])
        entry = {"binding": name, "self_class": b["self_class"], "slot": slot}
        if shape == (1, 1):
            reg = pushed_register(row, slot)
            if reg is None:
                continue
            types = {p.get("c_type") for p in row["results"][0]["pushes"]}
            entry.update({"kind": "get", "register": reg, "c_type": types.pop() if len(types) == 1 else None})
        elif shape == (2, 0):
            got = handed(row, slot)
            if got is None:
                continue
            entry.update({"kind": "set", "register": got[0], "c_type": got[1]})
        else:
            continue
        held: Dict[str, List[str]] = {}
        for c, f in holders(classes, b["self_class"], slot):
            held.setdefault(f, []).append(c)
        entry["implementations"] = []
        for f, cs in sorted(held.items(), key=lambda x: int(x[0], 16)):
            at, impl = int(f, 16), {"function": f, "classes": cs}
            if entry["kind"] == "get":
                facts = {"path": path(at, {entry["register"]})}
            else:
                regs, is_bool = {2: entry["register"]}, entry["c_type"] == "bool"
                facts = {"stored": (stored(at, regs, {2} if is_bool else set()) or {}).get("2"),
                         "written": (written(at, regs) or {}).get("2"),
                         "into": into(at, entry["register"], is_bool)}
            impl.update({k: v for k, v in facts.items() if v})
            entry["implementations"].append(impl)
        out.append(entry)
    return sorted(out, key=lambda e: e["binding"])


def neutral(rows: List[Dict]) -> List[Tuple]:
    """The accessors as both builds must read them: no addresses, each implementation by the classes
    whose tables hold it."""
    def bare(i: Dict) -> Tuple:
        return tuple(i["classes"]), repr(i.get("path")), repr(i.get("stored")), repr(i.get("written")), repr(i.get("into"))
    return [(r["binding"], r["slot"], r["kind"], r["register"], r["c_type"] or "",
             tuple(sorted(bare(i) for i in r["implementations"]))) for r in rows]
