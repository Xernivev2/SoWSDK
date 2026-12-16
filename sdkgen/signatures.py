# SPDX-License-Identifier: MIT
"""Overrides and signatures of the virtual functions (roadmap 1.5), from data/<build>/ alone.

OVERRIDES. A class overrides slot i when its table holds a different function there from the
table of its nearest ancestor that has one (MSVC fills a table with the base's function in every
slot a class does not override). The slots an abstract class introduces are not compared: its
table is not read.

SIGNATURES, for each slot a Lua binding names (derive.slot_names). The parameters are the Lua
arguments the binding passes, at their positions, with the C types their helpers give (item 1.3).
The list is complete when nothing else the call passes can be a parameter. A call through a table
follows the standard ABI, so a register or stack slot carries a parameter only if the call site
wrote it since the last call that changes it (argflow's `live`); each such location other than an
argument must be read by no implementation of the slot (the functions in the declaring class's
and its subclasses' tables, `slot_reads` in arguments.json). An implementation that cannot be
read only matters then. The return type is the C type the binding's use of the result proves
(item 1.4).

A signature is `proven` (no marker); `result` when its parameters are and no binding's use of the
result proves its type (declared void: safe for a result in rax or xmm0, which a caller may
ignore); `unproven` otherwise, with the reasons. Parameter names follow LithTech style: a type
prefix and, for the one parameter of a method named verb + subject, the subject (SetVisible's is
bVisible); otherwise Arg and the parameter's number, from 1 (fArg2 for a float second).
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

# a method named verb + subject: its one parameter is the subject
VERBS = ("Set", "Has", "Is", "Attach", "Detach", "Clear", "Apply", "Release", "Show", "Allow", "Reset",
         "Add", "Remove", "Enable", "Disable")
INTS = ("int8", "int16", "int32", "int64", "uint8", "uint16", "uint32", "uint64")
# the widths a call may pass each type at (a register holding a float or a double is 16 bytes)
WIDTHS = {"bool": (1, 4), "int32": (4,), "float": (4, 16), "double": (8, 16)}
UNSIGNED = {1: "uint8", 2: "uint16", 4: "uint32", 8: "uint64"}


def nearest_table(classes: Dict[str, Dict], name: str) -> Optional[str]:
    """The nearest ancestor of `name` whose table is read."""
    p = classes[name]["parent"]
    while p is not None and (classes[p].get("vtable") or {}).get("status") != "resolved":
        p = classes[p]["parent"]
    return p


def overrides(classes: Dict[str, Dict]) -> Dict[str, List[int]]:
    """class -> the slots its table overrides, for every class with a table and an ancestor with one."""
    out: Dict[str, List[int]] = {}
    for n, c in classes.items():
        mine = c.get("vtable") or {}
        if mine.get("status") != "resolved":
            continue
        a = nearest_table(classes, n)
        if a is None:
            continue
        theirs = classes[a]["vtable"]["slots"]
        out[n] = [i for i in range(min(len(theirs), len(mine["slots"]))) if mine["slots"][i] != theirs[i]]
    return out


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
    """The functions in slot `slot` of the tables of `decl` and of every class below it."""
    out, todo = [], [decl]
    while todo:
        c = classes[todo.pop()]
        vt = c.get("vtable") or {}
        if vt.get("status") == "resolved" and slot < len(vt["slots"]):
            out.append(vt["slots"][slot])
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


def signature(classes: Dict[str, Dict], decl: str, slot: int, name: str, evidence: List[str],
              rows: Dict[str, Dict], reads: Dict) -> Dict:
    """The signature of slot `slot` declared on `decl`, named `name` by the bindings `evidence`."""
    reasons: List[str] = []
    lists, rets = [], []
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
        impls = implementations(classes, decl, slot)
        for x in f.get("live", []):                     # written by the call site, not an argument
            where = x["position"] if x["via"].startswith("[") else x["via"]   # a stack slot by its number
            readers = [fn for fn in impls if fn not in reads or reads[fn] is None or where in reads[fn]]
            if not readers:
                continue                                # no implementation reads it: not a parameter
            v = x["value"]
            what = f"the constant {v['value']}" if v["from"] == "constant" else f"a value ({v['from']})"
            unread = sum(1 for fn in readers if fn not in reads or reads[fn] is None)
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
    if reasons or not lists:
        status = "unproven"                             # the parameters are not proven
    elif ret is None:
        status = "result"
        reasons.append("the result is used, but no use proves its type" if used else "no binding uses the result")
    else:
        status = "proven"
    return {"name": name, "ret": ret, "params": list(zip(types, param_names(name, types))),
            "status": status, "reasons": reasons, "evidence": evidence}


def signatures(classes: Dict[str, Dict], named: Dict[Tuple[str, int], Dict], arguments: Optional[Dict]) -> Dict:
    """(declaring class, slot) -> signature, for every named slot (empty without arguments.json)."""
    if not arguments:
        return {}
    rows = {f"{r['class']}:{r['member']}": r for r in arguments["bindings"]}
    reads = (arguments.get("slot_reads") or {}).get("functions", {})
    return {k: signature(classes, k[0], k[1], v["name"], v["evidence"], rows, reads) for k, v in named.items()}
