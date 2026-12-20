# SPDX-License-Identifier: MIT
"""Signatures of the virtual functions (roadmap 1.5), from data/<build>/ alone.

Overrides: inheritance.py.

SIGNATURES, for each slot a Lua binding names (derive.slot_names). The parameters are the Lua
arguments the binding passes, at their positions, with the C types their helpers give (item 1.3).
The list is complete when nothing else the call passes can be a parameter. A call through a table
follows the standard ABI, so a register or stack slot carries a parameter only if the call site
wrote it since the last call that changes it (argflow's `live`); each such location other than an
argument must be read by no implementation of the slot (the functions in the declaring class's
and its subclasses' tables, `slot_reads` in arguments.json). An implementation that cannot be
read only matters then. The return type is the C type the binding's use of the result proves
(item 1.4).

THE IMPLEMENTATIONS' SIDE (arguments.json's slot_returns: implreturns.py and callsites.py read
each function's own code). A slot no binding uses the result of returns void when every
implementation returns nothing (no path writes rax or xmm0), and also when one does and none
returns a value (measured 2026-12-20): a function returning a value writes it on every path that
returns (MSVC refuses one that does not, C4716; implreturns calls one that never returns unknown),
and the overrides of a slot share its return type; an implementation that cannot be read
contradicts nothing, one returning a value leaves the slot undecided. A bool result is also proven so when
every implementation returns 0 or 1 on every path (a setcc, or those constants): a byte the
callers only test could otherwise be a uint8. A location the call site leaves written that
implementations read is a parameter of the C type every one of them that reads it uses it as (its
own uses of the register, 1.4's rules), when the call passes it at a width that type takes, and,
for a bool, when a constant passed is 0 or 1. `ret_proof` and `proofs` say which proved what.

A signature is `proven` (no marker); `result` when its parameters are and no binding's use of the
result proves its type (declared void: safe for a result in rax or xmm0, which a caller may
ignore); `unproven` otherwise, with the reasons. Parameter names follow LithTech style: a type
prefix and, for the one parameter of a method named verb + subject, the subject (SetVisible's is
bVisible); otherwise Arg and the parameter's number, from 1 (fArg2 for a float second).
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from .returns import callee_type

# a method named verb + subject: its one parameter is the subject
VERBS = ("Set", "Has", "Is", "Attach", "Detach", "Clear", "Apply", "Release", "Show", "Allow", "Reset",
         "Add", "Remove", "Enable", "Disable")
INTS = ("int8", "int16", "int32", "int64", "uint8", "uint16", "uint32", "uint64")
# the widths a call may pass each type at (a register holding a float or a double is 16 bytes)
WIDTHS = {"bool": (1, 4), "int32": (4,), "float": (4, 16), "double": (8, 16)}
UNSIGNED = {1: "uint8", 2: "uint16", 4: "uint32", 8: "uint64"}


def words(name: str) -> List[str]:
    """SetDepthOfField -> Set Depth Of Field; ShowHUD -> Show HUD."""
    return re.findall(r"[A-Z]+(?![a-z])|[A-Z][a-z0-9]*|[a-z0-9]+", name)


def prefix(c_type: str) -> str:
    """The LithTech Hungarian prefix of a parameter of this type."""
    if c_type == "bool":
        return "b"
    if c_type in ("float", "double"):
        return c_type[0]
    if c_type == "const char*":
        return "psz"
    if c_type.endswith("*"):
        return "p"
    return "n"


def param_names(method: str, types: List[str]) -> List[str]:
    w = words(method)
    if len(types) == 1 and len(w) > 1 and w[0] in VERBS and "To" not in w[1:]:
        return [prefix(types[0]) + "".join(w[1:])]
    return [f"{prefix(t)}Arg{i + 1}" for i, t in enumerate(types)]


def implementations(classes: Dict[str, Dict], decl: str, slot: int) -> List[str]:
    """The functions in slot `slot` of the tables of `decl` and of every class below it, in C++
    (what the header's declaration covers) and in the ClassDef table (the objects a Lua call can
    reach, its casts walking that line): hierarchy.view keeps both."""
    out, todo, seen = [], [decl], set()
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        c = classes[n]
        vt = c.get("vtable") or {}
        if vt.get("status") == "resolved" and slot < len(vt["slots"]):
            out.append(vt["slots"][slot])
        todo.extend(c.get("classdef_children", []))
        todo.extend(c["children"])
    return sorted(set(out))


def _param_type(p: Dict) -> Tuple[Optional[str], Optional[str]]:
    """(C type, or None and why) of a Lua argument a call passes."""
    t = p.get("c_type")
    if t is None:
        return None, f"argument {p['arg']} has no C type"
    if p.get("conv"):
        return None, f"argument {p['arg']} is converted on the way ({', '.join(p['conv'])})"
    if p.get("by_reference"):
        return None, f"argument {p['arg']} is passed in a frame area"
    want = (8,) if t.endswith("*") else WIDTHS.get(t)
    if want is None or p.get("width") not in want:
        return None, f"argument {p['arg']} ({t}) is passed {p.get('width')} bytes wide"
    return t, None


def only_truth(own: Optional[Dict]) -> bool:
    """A function that returns 0 or 1 in al on every path (a setcc, or those constants):
    implreturns.py's reading, as arguments.json's slot_returns holds it, by returns.callee_type's
    rule for a bool."""
    return bool(own and own.get("complete") and callee_type("rax", 1, [tuple(v) for v in own["values"]]) == "bool")


def read_as(own: Dict, readers: List[str], x: Dict) -> Optional[str]:
    """The C type every implementation that reads a register the call site leaves written uses it
    as (each one's own uses of the register, slot_returns' params), when the call passes it at a
    width that type takes; for a bool, a constant passed must be 0 or 1."""
    if not readers or any(fn not in own for fn in readers):
        return None
    typed = {(own[fn].get("params") or {}).get(x["via"]) for fn in readers}
    if len(typed) != 1 or None in typed:
        return None
    t = typed.pop()
    want = (8,) if t.endswith("*") else WIDTHS.get(t)
    if want is None or x["width"] not in want:
        return None
    v = x["value"]
    if t == "bool" and v["from"] == "constant" and v["value"] not in (0, 1):
        return None
    return t


def signature(classes: Dict[str, Dict], decl: str, slot: int, name: str, evidence: List[str],
              rows: Dict[str, Dict], reads: Dict, own: Optional[Dict] = None) -> Dict:
    """The signature of slot `slot` declared on `decl`, named `name` by the bindings `evidence`.
    `own`: what each function returns and how it uses its parameter registers, read from its own
    code (arguments.json's slot_returns): the implementations' side of the call."""
    own = own or {}
    reasons: List[str] = []
    proofs: List[str] = []
    lists, rets = [], []
    impls = implementations(classes, decl, slot)
    for ev in evidence:
        row = rows.get(ev)
        flows = [f for f in (row or {}).get("flows", []) if f["target"] == {"kind": "slot", "slot": slot}]
        if len(flows) != 1:
            reasons.append(f"{ev} calls the slot at {len(flows)} sites")
            continue
        f = flows[0]
        params, extra = [], []
        for p in sorted(f["params"], key=lambda q: q["position"]):
            if p["position"] < 2:
                continue
            t, why = _param_type(p)
            if why:
                reasons.append(f"{ev}: {why}")
            params.append((p["position"], t, p.get("width")))
        for x in f.get("live", []):                     # written by the call site, not an argument
            where = x["position"] if x["via"].startswith("[") else x["via"]   # a stack slot by its number
            readers = [fn for fn in impls if fn not in reads or reads[fn] is None or where in reads[fn]]
            if not readers:
                continue                                # no implementation reads it: not a parameter
            v = x["value"]
            what = f"the constant {v['value']}" if v["from"] == "constant" else f"a value ({v['from']})"
            unread = sum(1 for fn in readers if fn not in reads or reads[fn] is None)
            t = None if unread else read_as(own, readers, x)
            if t is not None:                           # a parameter its readers type (1.5's limit)
                extra.append((x["position"], t, x["width"]))
                proofs.append(f"parameter {x['position'] - 1} ({x['via']}, {what} at {ev}): every implementation "
                              f"that reads it ({len(readers)}) uses it as {t}")
                continue
            reasons.append(f"{ev}: the call also passes {what} in {x['via']}, which "
                           + (f"{unread} implementation(s) that cannot be read may read"
                              if unread == len(readers) else "an implementation reads"))
            extra.append((x["position"], UNSIGNED.get(x["width"], "uint64"), x["width"]))
        lists.append(tuple(sorted(params + extra)))
        used = [e for e in row.get("returns", []) if e["call"] == {"kind": "slot", "slot": slot}]
        rets.append(used[0]["c_type"] if used else "unused")
    if len(set(lists)) > 1:
        reasons.append("the bindings pass different parameters")
    plist = list(lists[0]) if lists else []
    if [p[0] for p in plist] != list(range(2, len(plist) + 2)):
        reasons.append("the parameters it passes leave a position out")
    types = [t or UNSIGNED.get(w, "uint64") for _pos, t, w in plist]
    used = [r for r in rets if r != "unused"]
    kinds = set(used)
    ret = next(iter(kinds)) if len(kinds) == 1 and None not in kinds else None
    ret_proof = "its uses" if ret else None
    mine = [own.get(fn) for fn in impls]
    void = sum(1 for o in mine if o and o["kind"] == "void")
    value = sum(1 for o in mine if o and o["kind"] == "value")
    if not used and own and impls and void == len(impls):
        ret, ret_proof = "void", f"every implementation ({len(impls)}) returns nothing"
    elif not used and void and not value:
        ret, ret_proof = "void", (f"{void} of its {len(impls)} implementations return nothing and none a value, "
                                  f"which its overrides would share")
    elif ret == "bool" and own and impls and all(only_truth(o) for o in mine):
        ret_proof = f"its uses, and every implementation ({len(impls)}) returns 0 or 1"
    if reasons or not lists:
        status = "unproven"                             # the parameters are not proven
    elif ret is None:
        status = "result"
        reasons.append("the result is used, but no use proves its type" if used else "no binding uses the result")
        if not used and own and impls:
            reasons.append(f"{void} of {len(impls)} implementations return nothing")
    else:
        status = "proven"
    return {"name": name, "ret": ret, "params": list(zip(types, param_names(name, types))),
            "status": status, "reasons": reasons, "evidence": evidence, "ret_proof": ret_proof,
            "proofs": proofs}


def signatures(classes: Dict[str, Dict], named: Dict[Tuple[str, int], Dict], arguments: Optional[Dict]) -> Dict:
    """(declaring class, slot) -> signature, for every named slot (empty without arguments.json); a
    slot named by the function another named slot's line holds there (derive's `same_as`) has that
    slot's signature, proven over that line."""
    if not arguments:
        return {}
    rows = {f"{r['class']}:{r['member']}": r for r in arguments["bindings"]}
    reads = (arguments.get("slot_reads") or {}).get("functions", {})
    own = arguments.get("slot_returns") or {}
    out = {k: signature(classes, k[0], k[1], v["name"], v["evidence"], rows, reads, own)
           for k, v in named.items() if not v.get("same_as")}
    for k, v in named.items():
        if v.get("same_as"):                         # the source slot's function: its signature, its line proven
            src = out[(v["same_as"], k[1])]
            out[k] = dict(src, proofs=list(src["proofs"]) + [f"the same function as {v['same_as']}'s slot "
                                                             f"0x{k[1]:X}, whose signature this is"])
    return out
