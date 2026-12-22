# SPDX-License-Identifier: MIT
"""The signatures the code proves of the slots nothing names (roadmap 3.11, step 4), from
data/<build>/ alone. A slot's name stays unknown (`Unk_03A`); what is proven is how it is called.

THE PARAMETERS, from what the slot's implementations read (arguments.json's slot_params, resolved in
each holder class's table: slotparams.resolve) and what the calls through an object's own table pass
(slot_calls' `passes` and `stale`: slotcalls.py). A position some implementation surely reads, or some
call passes, is a parameter. The list is whole when no implementation may read any further position,
or when a call leaves the next one unset (`stale`): a caller sets every parameter. No earlier position
may be left out, none taken in an integer register by one and in xmm by another, and none a call
leaves unset. A parameter no implementation reads and no known call passes stays unseen, so a whole
list says how the slot can be called, not how the source declares it.

THE TYPE of a position is the C type every implementation that uses it proves (its own uses,
slot_returns' `params`). Without one, an integer register has the width a call that writes only a
byte or a word of it proves, else the widest read of it (one only handed on: `uint64`, which carries
any type the engine passes there); a float register the type a call writes there. A position in xmm
or on the stack needs its type proven, since the C type decides where a caller puts it: without one
the list is not declared.

THE RETURN, from what the implementations return (slot_returns: implreturns.py) and what the callers
do with the result (slot_calls: slotcalls.py). The overrides of a slot share its return type, so
what one implementation proves holds for all, and what another contradicts holds for none:
- void: one implementation returns nothing on every path (a function returning a value writes it on
  each, C4716), none returns a value and no caller uses one;
- float or double: one writes xmm0 at that width for the return alone;
- void*: one returns the address of a place in its object or in the image;
- bool: every implementation returns 0 or 1 on every path, one of them in al alone (the type is one
  byte wide: the rest of rax is left as it was);
- else the type the callers' uses prove (returns.c_type), where no implementation contradicts it.

A signature is `proven` when both are; `result` when only the parameters are: declared void, safe for
a result in rax or xmm0, which a caller may ignore; `partial` otherwise, with what is known.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import returns
from .callsites import HANDED_ON
from .returns import WIDE, proves
from .signatures import UNSIGNED, param_names
from .slotparams import POSITION, resolve

FLOATS = {"float": "float", "double": "double"}
SIZES = {"bool": 1, "float": 4, "int8": 1, "int16": 2, "int32": 4, "uint8": 1, "uint16": 2, "uint32": 4}
POINTERS = ("member", "static")     # implreturns' kinds: an address in the object, or in the image


def holders(classes: Dict[str, Dict], decl: str, slot: int) -> List[Tuple[str, str]]:
    """(class, function) for each table under `decl` that has the slot, on the C++ line and the
    ClassDef line (as signatures.implementations takes them)."""
    out, todo, seen = [], [decl], set()
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        vt = classes[n].get("vtable") or {}
        if vt.get("status") == "resolved" and slot < len(vt["slots"]):
            out.append((n, vt["slots"][slot]))
        todo += classes[n].get("classdef_children", [])
        todo += classes[n]["children"]
    return sorted(out)


def reads(resolved: Dict[Tuple[str, int], Dict], held: List[Tuple[str, str]], slot: int) -> Tuple[Dict[str, bool], bool]:
    """A slot's parameters as its implementations read them: the names some read surely takes (with
    whether every such read rests on a kept register), and whether none may read another."""
    names: Dict[str, bool] = {}
    for c, _f in held:
        for n, kept in resolved[(c, slot)]["definite"].items():
            names[n] = names.get(n, True) and kept
    whole = bool(held) and all(resolved[(c, slot)]["possible"] is not None
                               and resolved[(c, slot)]["possible"] <= set(names) for c, _f in held)
    return names, whole


def shared(classes: Dict[str, Dict], keys: List[Tuple[str, int]]) -> Dict[Tuple[str, int], List[Tuple[str, int]]]:
    """slot -> the slots that are one virtual function with it, itself included: those whose tables
    hold the same function at the same index (BaseLayerClass and BrushBase hold BaseClass's). A
    function has one signature, so what the implementations of any of them prove holds for all. The
    linker folds no identical code (42 identical stubs lie at 42 addresses; roadmap 1.6)."""
    of: Dict[Tuple[str, int], List[Tuple[str, int]]] = {}
    group = {k: {k} for k in keys}
    for n, i in keys:
        for _c, f in holders(classes, n, i):
            of.setdefault((f, i), []).append((n, i))
    for same in of.values():
        for k in same[1:]:
            if group[k] is not group[same[0]]:
                one = group[same[0]] | group[k]
                for m in one:
                    group[m] = one
    return {k: sorted(v) for k, v in group.items()}


def position(name: str) -> int:
    return POSITION[name] if name in POSITION else int(name[1:])


def passed(sites: List[Dict]) -> Tuple[Dict[str, List[int]], Optional[int]]:
    """What the calls of a slot pass: ({register: [each call's widest write]}, the first position some
    call leaves unset)."""
    regs: Dict[str, List[int]] = {}
    for s in sites:
        for r, w in s.get("passes", {}).items():
            regs.setdefault(r, []).append(w)
    unset = [s["stale"] for s in sites if s.get("stale") is not None]
    return regs, min(unset) if unset else None


def param_list(names: Dict[str, bool], whole: bool, own: Dict[str, Dict], held: List[Tuple[str, str]],
               calls: Tuple[Dict[str, List[int]], Optional[int]] = ({}, None),
               ) -> Tuple[List[Tuple[str, Optional[str], int]], List[str]]:
    """([(name, C type or None, the widest read)] in order, why the list cannot be declared), from what
    the implementations read and what the calls pass (`passed`)."""
    why, out = [], []
    regs, unset = calls
    names = {**{r: False for r in regs}, **names}
    taken = sorted(position(n) for n in names)
    if unset is not None and taken and unset <= taken[-1]:
        why.append(f"a call leaves position {unset} unset")
    elif not whole and unset != (taken[-1] if taken else 1) + 1:
        why.append("an implementation may read more")
    if len(set(taken)) < len(taken):
        why.append("a position is taken in an integer register and in xmm")
    if taken and taken != list(range(2, taken[-1] + 1)) and len(set(taken)) == len(taken):
        why.append("a position between is read by none")
    for n in sorted(names, key=lambda n: (position(n), n)):
        t, width = _use_of(n, [own.get(f) or {} for f in sorted({f for _c, f in held})])
        if t is None and n in regs:
            t, width = _passed_as(n, regs[n], width)
        if t is None and n not in ("rdx", "r8", "r9"):
            why.append(f"position {position(n)} ({n}) has no proven type")
        out.append((n, t, width))
    return out, why


def _use_of(name: str, mine: List[Dict]) -> Tuple[Optional[str], int]:
    """(the C type the implementations use a parameter as, the widest read of it): the overrides of a
    slot share its parameters, so the type one proves is the slot's, unless another proves a
    different one or reads more bytes than it has."""
    types, width = set(), 0
    for o in mine:
        if name in (o.get("params") or {}):
            t = o["params"][name]
            if t is None:
                width = max(width, (o.get("widths") or {}).get(name, 8))
            else:
                types.add(t)
    width = width or 8
    if len(types) == 1 and (not any((o.get("params") or {}).get(name, "") is None for o in mine)
                            or width <= SIZES.get(next(iter(types)), 8)):
        return types.pop(), width
    return None, 8 if types else width


def _passed_as(name: str, writes: List[int], width: int) -> Tuple[Optional[str], int]:
    """(the C type the calls' writes of an untyped parameter prove, its width): a float or a double in
    xmm where every call writes one; a byte or a word written alone is the whole parameter."""
    if name.startswith("xmm"):
        kind = {4: "float", 8: "double"}.get(writes[0]) if len(set(writes)) == 1 else None
        return kind, width
    return None, min(writes) if min(writes) < 4 else width


def callers(classes: Dict[str, Dict], plan: Dict[str, range], arguments: Dict) -> Dict[Tuple[str, int], List[Dict]]:
    """(declaring class, slot) -> its calls (slot_calls' sites, each once): a site belongs to the slot
    its object's class declares, where every class the object may be of agrees on it."""
    calls = arguments.get("slot_calls") or {}
    of: Dict[str, set] = {}
    for n, c in classes.items():
        if (c.get("vtable") or {}).get("status") == "resolved":
            for f in c["vtable"]["slots"]:
                of.setdefault(f, set()).add(n)
    for m in (arguments.get("functions") or {}).get("functions", []):
        of.setdefault(m["function"], set()).add(m["class"])

    def declaring(n: Optional[str], slot: int) -> Optional[str]:
        while n is not None and slot not in plan[n]:
            n = classes[n]["parent"]
        return n
    out: Dict[Tuple[str, int], Dict[str, Dict]] = {}
    for f, ats in calls.get("functions", {}).items():
        for at in ats:
            site = calls["sites"][at]
            decl = {declaring(n, site["slot"]) for n in of.get(f, ())}
            if len(decl) == 1 and None not in decl:
                out.setdefault((decl.pop(), site["slot"]), {})[at] = site
    return {k: list(got.values()) for k, got in out.items()}


def caller_uses(sites: List[Dict]) -> Dict[str, List]:
    """{register: [each call's uses of the result]} of a slot's calls."""
    return {reg: [s[reg] for s in sites if s.get(reg)] for reg in ("rax", "xmm0") if any(s.get(reg) for s in sites)}


def used_type(uses: Dict[str, List]) -> Tuple[Optional[str], int]:
    """(the C type the callers' uses prove, how many callers use the result): each reads it as wide as
    its narrowest use, and the type holds what the widest of them reads (callsites.evidence)."""
    found, n = set(), 0
    for reg, sites in uses.items():
        real = [[(u, w, tuple(c), None) for u, w, c in s if u not in HANDED_ON] for s in sites]
        real = [s for s in real if s]
        if not real:
            continue
        n += len(real)
        narrow = [min(ws) for s in real for ws in [[w for _u, w, c, _p in s if w is not None and w < WIDE and proves(c)]] if ws]
        found.add(returns.c_type(reg, [e for s in real for e in s], max(narrow) if narrow else None))
    return (found.pop() if len(found) == 1 else None), n


def return_type(mine: List[Optional[Dict]], uses: Dict[str, List]) -> Tuple[Optional[str], str]:
    """(the slot's return type, what proves it), or (None, why not)."""
    used, callers = used_type(uses)
    void = sum(1 for o in mine if o and o["kind"] == "void")
    valued = [o for o in mine if o and o["kind"] == "value"]
    values = {tuple(v) for o in valued for v in o["values"]}
    if void and valued:
        return None, "one implementation returns nothing and another a value"
    if void:
        if callers:
            return None, "one implementation returns nothing and a caller uses the result"
        return "void", f"{void} of {len(mine)} implementations return{'s' * (void == 1)} nothing, none a value"
    whole = bool(mine) and all(o and o["complete"] and o["values"] for o in mine)
    every = {tuple(v) for o in mine if o for v in o["values"]}
    got: Dict[str, str] = {}
    for _r, k, _w in values:
        if _r == "xmm0" and k in FLOATS:
            got[FLOATS[k]] = f"an implementation returns a {k} in xmm0"
    places = sorted({k for r, k, _w in values if r == "rax" and k in POINTERS})
    if places:
        got["void*"] = "an implementation returns the address of a place in " + \
            " or ".join({"member": "its object", "static": "the image"}[k] for k in reversed(places))
    if whole and all(r == "rax" and k in ("truth", "const:0", "const:1") for r, k, _w in every) \
            and any(w == 1 for _r, _k, w in values):
        got["bool"] = f"every implementation ({len(mine)}) returns 0 or 1, in al"
    if used is not None:
        got[used] = (got[used] + "; " if used in got else "") + (f"{callers} callers' uses" if callers > 1 else "a caller's use")
    if len(got) != 1:
        return None, ("they prove different types: " + ", ".join(sorted(got))) if got else \
            ("callers use the result, which proves no type" if callers else "no implementation or caller proves its type")
    t, proof = got.popitem()
    clash = next((v for v in sorted(every) if _contradicts(t, v)), None)
    return (None, f"proven {t}, but an implementation returns {clash[1]} in {clash[0]} ({clash[2]} bytes)") if clash else (t, proof)


def _contradicts(t: str, value: Tuple[str, str, int]) -> bool:
    """A value no function of return type t returns: the other register; for a pointer, one written
    narrower than a zero-extended dword, or a truth value."""
    reg, kind, width = value
    if (reg == "xmm0") != (t in ("float", "double")):
        return True
    if t in ("float", "double"):
        return kind in FLOATS and FLOATS[kind] != t
    return t.endswith("*") and (width < 4 or kind == "truth")


def signatures(classes: Dict[str, Dict], plan: Dict[str, range], named, arguments: Optional[Dict]) -> Dict:
    """(declaring class, slot) -> what the code proves of each planned slot neither in `named` nor a
    root's destructor: {ret, ret_proof, params, params_proof, why, status, reads, implementations,
    same_as}. Empty without slot_params."""
    if not arguments or not arguments.get("slot_params"):
        return {}
    own = arguments.get("slot_returns") or {}
    resolved = resolve(arguments["slot_params"]["functions"], list(classes.values()))
    calls = callers(classes, plan, arguments)
    keys = [(n, i) for n, slots in plan.items() for i in slots
            if (n, i) not in named and not (i == 0 and classes[n]["parent"] is None
                                            and (classes[n].get("vtable") or {}).get("destructor"))]
    out: Dict[Tuple[str, int], Dict] = {}
    for (n, i), one in shared(classes, keys).items():
        if (n, i) in out:
            continue
        held = sorted({h for k in one for h in holders(classes, *k)})
        names, whole = reads(resolved, held, i)
        sites = [s for k in one for s in calls.get(k, [])]
        given = passed(sites)
        params, why = param_list(names, whole, own, held, given)
        ret, proof = return_type([own.get(f) for f in sorted({f for _c, f in held})], caller_uses(sites))
        for n, i in one:
            types = [t or UNSIGNED.get(w, "uint64") for _n, t, w in params]
            out[(n, i)] = {"ret": ret, "ret_proof": proof, "why": why,
                           "status": "partial" if why else "proven" if ret else "result",
                           "reads": [(x, t, names.get(x, False)) for x, t, _w in params],
                           "params_proof": None if why else "no implementation may read another" if whole
                           else f"a call leaves position {given[1]} unset",
                           "params": list(zip(types, param_names("Unk", types))),
                           "implementations": len({f for _c, f in held}), "same_as": [k for k in one if k != (n, i)]}
    return out
