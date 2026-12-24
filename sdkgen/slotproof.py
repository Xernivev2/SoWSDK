# SPDX-License-Identifier: MIT
"""The signatures the code proves of the slots nothing names (roadmap 3.11, step 4), from
data/<build>/ alone. A slot's name stays unknown (`Unk_03A`); what is proven is how it is called.

THE PARAMETERS, from what the slot's implementations read (arguments.json's slot_params, resolved in
each holder class's table: slotparams.resolve) and what the calls through an object's own table pass
(slot_calls' `passes` and `stale`: slotcalls.py), on the stack too. A position some implementation surely reads, or some
call passes, is a parameter. No other is one where a call leaves it unset (`stale`: a caller sets
every parameter), nor one after it, nor in the other kind of register of a position already taken. The
list is whole when no implementation may read any that is left. No earlier position in a register may
be left out (on the stack one lies before a later one, whether anything reads it or not), none taken
in an integer register by one and in xmm by another, and none a call leaves unset. A parameter no
implementation reads and no known call passes stays unseen, so a whole list says how the slot can be
called, not how the source declares it.

THE TYPE of a position is the C type every implementation that uses it proves (its own uses,
slot_returns' `params`). Without one, an integer register has the width a call that writes only a
byte or a word of it proves, else the widest read of it (one only handed on: `uint64`, which carries
any type the engine passes there); a float register the type a call writes there. A position in xmm
needs its type proven, since the C type decides which kind of register a caller puts it in: without one
the list is not declared. One on the stack lies there whatever its type is: without one, an integer
as wide as the widest read of it, or as the narrowest store a call makes there.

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

from typing import Collection, Dict, Iterable, List, Optional, Tuple

from . import returns
from .callsites import HANDED_ON
from .returns import WIDE, proves
from .signatures import UNSIGNED, param_names
from .slotparams import ANY_STACK, EVERY, POSITION, Entry, Takes, could_take, resolve, within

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


def reads(resolved: Dict[Tuple[str, int], Dict], held: List[Tuple[str, str]], slot: int,
          sites: List[Dict]) -> Tuple[Dict[str, bool], Takes]:
    """A slot's parameters as its implementations read them: the names some read surely takes (with whether every such
    read rests on a kept register); and what its calls (`sites`) and they show it takes, whole where no implementation may
    read another."""
    names: Dict[str, bool] = {}
    for c, _f in held:
        for n, kept in resolved[(c, slot)]["definite"].items():
            names[n] = names.get(n, True) and kept
    shown = taken(sites, names)
    may, last = set(), max(map(position, shown.sure), default=1)
    for c, _f in held:
        p = resolved[(c, slot)]["possible"]
        may |= within(EVERY if p is None else p, shown.may)
    unset = passed(sites)[1]
    fits = unset is None or unset > last                # a position on the stack before the last there is one, read or not
    return names, Takes(shown.sure, shown.may, bool(held) and fits and
                        {n for n in may if n in POSITION or n == ANY_STACK or position(n) > last} <= shown.sure)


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


def taken(sites: List[Dict], read: Iterable[str] = ()) -> Takes:
    """What the calls of one slot, and what its implementations surely `read`, show it takes: the registers written
    for one of the calls alone among them, and those of the positions none leaves unset."""
    regs, unset = passed(sites)
    sure = {*regs, *read}
    can = could_take(sure, unset)
    return Takes(frozenset(sure), can if unset is not None else can | {ANY_STACK})


def param_list(names: Dict[str, bool], whole: bool, own: Dict[str, Dict], held: List[Tuple[str, str]],
               calls: Tuple[Dict[str, List[int]], Optional[int]] = ({}, None), floats: Collection[str] = (),
               ) -> Tuple[List[Tuple[str, Optional[str], int]], List[str]]:
    """([(name, C type or None, the widest read)] in order, why the list cannot be declared), from what
    the implementations read and what the calls pass (`passed`; `floats`: the stack positions one stores from an xmm
    register)."""
    why, out = [], []
    regs, unset = calls
    names = {**{r: False for r in regs}, **names}
    last = max(map(position, names), default=1)
    names.update({f"s{p}": False for p in range(5, last) if f"s{p}" not in names})
    taken = sorted(position(n) for n in names)
    if not whole:
        why.append(f"a call leaves position {unset} unset" if unset is not None and unset <= max(taken, default=1)
                   else "an implementation may read more")
    if len(set(taken)) < len(taken):
        why.append("a position is taken in an integer register and in xmm")
    if taken and taken != list(range(2, taken[-1] + 1)) and len(set(taken)) == len(taken):
        why.append("a position between is read by none")
    for n in sorted(names, key=lambda n: (position(n), n)):
        t, width = _use_of(n, [own.get(f) or {} for f in sorted({f for _c, f in held})])
        if t is None and n in regs:
            t, width = _passed_as(n, regs[n], width, n in floats)
        if t is None and n.startswith("xmm"):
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


def with_stack(own: Dict[str, Dict], functions: Dict[str, Dict]) -> Dict[str, Dict]:
    """function -> the types and the widths it uses its parameters as: the registers' (slot_returns) and the stack positions' (slot_params)."""
    out = {}
    for f in {*own, *functions}:
        mine, stack = own.get(f) or {}, (functions.get(f) or {}).get("stack") or {}
        out[f] = {"params": {**(mine.get("params") or {}), **{n: t for n, (t, _w) in stack.items()}},
                  "widths": {**(mine.get("widths") or {}), **{n: w for n, (_t, w) in stack.items()}}}
    return out


def _passed_as(name: str, writes: List[int], width: int, xmm: bool = False) -> Tuple[Optional[str], int]:
    """(the C type the calls' writes of an untyped parameter prove, its width): a float or a double in
    xmm where every call writes one; a byte or a word written alone is the whole parameter. On the stack each is stored as
    wide as it is, one that comes from an xmm register (`xmm`) a float or a double."""
    if name not in POSITION:
        kind = {4: "float", 8: "double"}.get(min(writes)) if xmm else None
        return kind, min(*writes, width)
    if name.startswith("xmm"):
        kind = {4: "float", 8: "double"}.get(writes[0]) if len(set(writes)) == 1 else None
        return kind, width
    return None, min(writes) if min(writes) < 4 else width


def callers(classes: Dict[str, Dict], plan: Dict[str, range], arguments: Dict) -> Dict[Tuple[str, int], List[Dict]]:
    """(declaring class, slot) -> its calls (slot_calls' sites, each once): a site belongs to the slot
    its object's class declares, where every class the object may be of agrees on it, or theirs are one function
    (`shared`: the first's then; a function that several tables hold calls another of them on its `this`)."""
    sites = (arguments.get("slot_calls") or {}).get("sites", {})
    of = shared(classes, [(n, i) for n, slots in plan.items() for i in slots])
    out: Dict[Tuple[str, int], List[Dict]] = {}
    for at, on in declared(classes, plan, arguments).items():
        slot = sites[at]["slot"]
        if len({of[n, slot][0] for n in on}) == 1:
            out.setdefault((min(on), slot), []).append(sites[at])
    return out


def declared(classes: Dict[str, Dict], plan: Dict[str, range], arguments: Dict) -> Dict[str, Dict[str, List[str]]]:
    """call -> {the class that declares its slot: the classes its object may be of}. A class whose line has no such slot
    is left out: the object is of one below it there, in a way the walk does not read."""
    def declaring(n: Optional[str], slot: int) -> Optional[str]:
        while n is not None and slot not in plan[n]:
            n = classes[n]["parent"]
        return n
    calls = arguments.get("slot_calls") or {}
    out: Dict[str, Dict[str, List[str]]] = {}
    for n, ats in calls.get("classes", {}).items():
        for at in ats:
            decl = declaring(n, calls["sites"][at]["slot"])
            if decl is not None:
                out.setdefault(at, {}).setdefault(decl, []).append(n)
    return out


def settled(classes: Dict[str, Dict], plan: Dict[str, range], arguments: Dict,
            calls: Dict[Tuple[str, int], List[Dict]]) -> Dict[Entry, Dict]:
    """What every entry of the classes' tables reads (slotparams.resolve), each call one makes on an object known
    held to what the slot called takes: where nothing takes more than a slot's known parameters, a function
    that passes its registers on to it has no other read there. An object of no known class is still of one: what
    all the calls of one slot of it pass and leave unset holds for each. Lists so found close others, until none
    is new."""
    data = arguments.get("slot_calls") or {}
    sites = data.get("sites", {})
    targets = {at: (sorted({(c, sites[at]["slot"]) for ns in on.values() for n in ns
                            for c, _f in holders(classes, n, sites[at]["slot"])}), Takes())
               for at, on in declared(classes, plan, arguments).items()}
    for ats in data.get("objects", {}).values():
        by: Dict[int, List[str]] = {}
        for at in ats:
            by.setdefault(sites[at]["slot"], []).append(at)
        for same in by.values():
            shown = taken([sites[at] for at in same])
            targets.update({at: ([], shown) for at in same if at not in targets})
    of = shared(classes, [(n, i) for n, slots in plan.items() for i in slots])
    lists: Dict[Entry, Takes] = {}
    while True:
        got = resolve(arguments["slot_params"]["functions"], list(classes.values()), targets, lists)
        new = dict(lists)
        for (_n, i), one in of.items():
            held = {h for k in one for h in holders(classes, *k)}
            theirs = [s for k in one for s in calls.get(k, [])]
            shown = reads(got, sorted(held), i, theirs)[1]
            new.update({(c, i): shown for c, _f in held})
        if new == lists:
            return got
        lists = new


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
    calls = callers(classes, plan, arguments)
    resolved = settled(classes, plan, arguments, calls)
    used_as = with_stack(own, arguments["slot_params"]["functions"])
    keys = [(n, i) for n, slots in plan.items() for i in slots
            if (n, i) not in named and not (i == 0 and classes[n]["parent"] is None
                                            and (classes[n].get("vtable") or {}).get("destructor"))]
    out: Dict[Tuple[str, int], Dict] = {}
    for (n, i), one in shared(classes, keys).items():
        if (n, i) in out:
            continue
        held = sorted({h for k in one for h in holders(classes, *k)})
        sites = [s for k in one for s in calls.get(k, [])]
        given = passed(sites)
        names, shown = reads(resolved, held, i, sites)
        alone = reads(resolved, held, i, [{"passes": s.get("passes", {})} for s in sites])[1]
        params, why = param_list(names, shown.whole, used_as, held, given, {n for s in sites for n in s.get("floats", ())})
        ret, proof = return_type([own.get(f) for f in sorted({f for _c, f in held})], caller_uses(sites))
        for n, i in one:
            types = [t or UNSIGNED.get(w, "uint64") for _n, t, w in params]
            out[(n, i)] = {"ret": ret, "ret_proof": proof, "why": why,
                           "status": "partial" if why else "proven" if ret else "result",
                           "reads": [(x, t, names.get(x, False)) for x, t, _w in params],
                           "params_proof": None if why else "no implementation may read another" if alone.whole
                           else f"a call leaves position {given[1]} unset" if given[1] == len(params) + 2
                           else f"no implementation may read another before position {given[1]}, which a call leaves unset",
                           "params": list(zip(types, param_names("Unk", types))),
                           "implementations": len({f for _c, f in held}), "same_as": [k for k in one if k != (n, i)]}
    return out
