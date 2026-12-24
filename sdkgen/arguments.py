# SPDX-License-Identifier: MIT
"""data/<build>/arguments.json: every binding's Lua arguments and where they go (roadmap 1.3).

argflow walks each handler; this module writes what it finds, merges each call site's paths into
what any of them passes, and says what both builds must agree on (no addresses, no sites).

Per binding: `lua_args`, `lua_results`, `self_arg`, `args` (each argument's status, its fetch,
and for a condition the calls it `selects`), `flows` (site, target, `rcx`, and the parameters
arguments reach), `moved` (how far each return leaves the top from where it came in, in slots: []
when no path returns, null when not determined, with the reason in `moved_unknown`), `premise`
and `lost`. Per build: status and target counts, the two controls, and every global a call that
passes arguments went through (resolved: its constructor, table, slots and stores; or the reason
it is not).
"""

from __future__ import annotations

import collections
import re
from typing import Dict, List, NamedTuple, Optional, Set, Tuple

from . import luahelpers as lh
from .argflow import ArgFlow
from .census import Census
from .fills import base_of_classes, constructors, fill_of, fills_json, read_fills
from .fills import neutral as fills_neutral
from . import diagnostics, propnames, said
from . import slotaccess, slotcalls, slotparams
from .functions import functions_json, held_back, starts_function, unused_type
from .retpaths import ReturnPaths, path_of
from .storepaths import StorePaths
from .writepaths import WritePaths, one_field
from .methods import Methods, candidates_json, globals_json, tables_json
from .registry import Registry, type_reads
from . import returns
from .argvalues import hex_or_text, target_json, through_json
from .bindings import BindingReader
from .flowgraph import MAX_BLOCKS, FlowGraph
from .callsites import HANDED_ON, CallSites
from .derive import thin_virtuals
from .hierarchy import view
from .savedwork import tail_jumps
from .vtables import own_blocks, rewritten
from .implreturns import Returns


def _param(key, p) -> Dict:
    out = {"position": p.get("param", key), "arg": p["arg"], "via": p["via"],
           "c_type": p.get("c_type"), "width": p.get("width"), "conv": list(p.get("conv", [])),
           "through": through_json(p.get("through", []))}
    if isinstance(key, str) and "@" in key:      # a field of a frame area passed by address
        out["offset"] = key.split("@")[1]
    if p.get("by_reference"):
        out["by_reference"] = True
    for k in ("set", "read", "forwarded"):
        if k in p:
            out[k] = p[k]
    return out


def to_json(b, got: Dict, names: Optional[Dict[int, str]] = None, extra=None) -> Dict:
    """One binding's arguments and flows (at each call site and target, what any path passes), its
    results and the calls whose results it uses. `names`: the engine's type names by tag; `extra`:
    the other side of a call's result (returns.returns_json)."""
    names = names or {}
    merged: Dict[str, Dict] = {}
    for f in got.get("flows", []):
        row = {"site": f["site"], "target": target_json(f["target"]), "rcx": f.get("rcx"), "params": []}
        key = repr((row["site"], row["target"], row["rcx"]))
        have = merged.setdefault(key, row)["params"]
        for k, p in f["params"].items():
            q = _param(k, p)
            if q not in have:
                have.append(q)
        if "live" in f:                                 # a call through a table (1.5), on self (1.7), static (3.10)
            live = merged[key].setdefault("live", [])
            for x in f["live"]:
                q = {"via": x["via"], "position": x["position"], "width": x["width"],
                     "value": returns.value_json(x["value"])}
                if q not in live:
                    live.append(q)
    flows = every_element(list(merged.values()))
    for row in flows:
        row["params"].sort(key=lambda p: (p["position"], p.get("offset") or "", p["arg"], repr(p)))
    flows.sort(key=lambda r: (int(r["site"], 16), repr(r["target"])))
    for row in flows:
        if "live" in row:
            row["live"].sort(key=repr)
    args = {}
    for k, v in sorted(got.get("args", {}).items()):
        row = {"status": v["status"]}
        if v.get("at"):
            row["at"] = v["at"]
        if v.get("selects"):
            row["selects"] = v["selects"]
        if v.get("fetch"):
            h, kind, ct = v["fetch"]
            row["fetch"] = {"by": h, "kind": kind, "c_type": ct, **({"category": v["category"]} if "category" in v else {})}
        args[str(k)] = row
    return {"class": b.cls, "member": b.member, "lua_args": got.get("lua_args"), "lua_results": b.results,
            "self_arg": got.get("self_arg"), "args": args, "flows": flows, "moved": got.get("moved"),
            "moved_unknown": got.get("moved_unknown", []),
            "results": returns.results_json(got.get("results"), names),
            "returns": returns.returns_json(got.get("results"), got.get("ret_uses", {}), names, extra=extra,
                                            pushed=got.get("pushed")),
            "fields": returns.returns_json(got.get("results"), got.get("ret_uses", {}), names, fields=True,
                                           pushed=got.get("pushed")),
            "premise": got.get("premise", []), "lost": got.get("lost", []),
            # direct calls handed the object a global holds, one along its members, or one inside
            # either (at `inner`), as their this (roadmap 3.4): an object of the callee's classes
            "handed": [{"site": f"{a:#x}", "function": f"{t:#x}", "global": f"{g:#x}",
                        "path": [hex_or_text(x) for x in path], "inner": f"{inner:#x}"}
                       for a, t, g, path, inner in got.get("handed", [])]}


def _element_of(general: Dict, first: Dict) -> bool:
    """`general` is the same call through a table at every element of an array (an element index in
    its owner's path, "8i" or "0x10+8i") and `first` the one its first pass reads (that index's
    base displacement there)."""
    a, b = general["target"], first["target"]
    if a.get("kind") != "table" or b.get("kind") != "table" or not b.get("in_loop") \
            or {k: v for k, v in a.items() if k != "owner"} != {k: v for k, v in b.items() if k != "owner"}:
        return False
    oa, ob = a["owner"], b["owner"]
    if oa.get("of") != "global" or ob.get("of") != "global" or oa["global"] != ob["global"] \
            or len(oa["path"]) != len(ob["path"]):
        return False
    diff = [(x, y) for x, y in zip(oa["path"], ob["path"]) if x != y]
    index = re.fullmatch(r"(0x[0-9a-f]+)?[+-]?\d+i", diff[0][0]) if len(diff) == 1 else None
    return index is not None and diff[0][1] == (index.group(1) or "0x0")


def every_element(flows: List[Dict]) -> List[Dict]:
    """A call in a loop over an array is walked at the first element, then at every element (the
    walk's stride, roadmap 1.3's limit): the flow through every element covers the first's, whose
    parameters join it."""
    out = []
    for f in flows:
        cover = next((g for g in flows if g is not f and g["site"] == f["site"] and _element_of(g, f)), None)
        if cover is None:
            out.append(f)
            continue
        for q in f["params"]:
            if q not in cover["params"]:
                cover["params"].append(q)
    return out


def type_names(af: ArgFlow) -> Dict[int, str]:
    """The engine's type names by tag, from the table its type checks report (lua_helpers reads the
    same one); empty when there is not exactly one."""
    tables = sorted(af.hr.name_tables)
    if len(tables) != 1:
        return {}
    table, off = tables[0]
    return {i - off: v for i, v in enumerate(af.hr.type_names(table))}


class CallerAndCallee:
    """The other side of a direct call's result (roadmap 1.4; returns.other_side): what its other
    call sites in the exe do with it (callsites.py) and what the callee returns (implreturns.py),
    each read once per callee."""

    def __init__(self, calls: CallSites, rets: Returns):
        self.calls, self.rets = calls, rets
        self._sites: Dict = {}
        self._values: Dict = {}
        self._params: Dict = {}

    @classmethod
    def of(cls, reader, fg) -> "CallerAndCallee":
        """Over the reader's image, each side with a block decoder of its own (vtables.own_blocks):
        their passes over other functions' code stay out of the walk's blocks."""
        blocks = own_blocks(reader)
        calls = CallSites(reader, fg, blocks)
        calls.unread = slotparams.SlotParams(reader, fg, blocks).unread
        return cls(calls, Returns(reader, fg, block=own_blocks(reader)))

    def sites(self, target, reg: str):
        """(every confirmed call site's uses of the result in `reg`, how many sites were read, the
        widest width a site reads it at): callsites.CallSites.evidence."""
        f = int(target[1], 16)
        if (f, reg) not in self._sites:
            self._sites[(f, reg)] = self.calls.evidence(f, reg)
        return self._sites[(f, reg)]

    def param(self, f: int, reg: str) -> List[Tuple]:
        """What f does with its parameter in `reg` (callsites.param_uses), read once per function."""
        if (f, reg) not in self._params:
            self._params[(f, reg)] = self.calls.param_uses(f, reg)
        return self._params[(f, reg)]

    def callee(self, target):
        """Every value the callee returns, or none when not known on every path."""
        f = int(target[1], 16)
        if f not in self._values:
            got = self.rets.of(f)
            self._values[f] = got["values"] if got["complete"] else []
        return self._values[f]


def read_arguments(reader, raw_bindings, classes: List[Dict]) -> Dict:
    """data/<build>/arguments.json: every binding's arguments and where they go."""
    af = ArgFlow(reader, lh.rank_helpers(b.l_fetches for b in raw_bindings), classes)
    names = type_names(af)
    extra = CallerAndCallee.of(reader, af.fg)
    rows = [to_json(b, af.binding(b), names, extra) for b in sorted(raw_bindings, key=lambda b: (b.cls, b.member))]
    reg = Registry(af).read()                       # the classes' None, as registrations store it
    reg["reads"] = type_reads(rows, reg, names)
    readings = MethodPaths(af, classes, extra)
    functions = read_functions(af, raw_bindings, rows, classes, extra, readings)
    counts = collections.Counter(a["status"] for r in rows for a in r["args"].values())
    targets = collections.Counter(f["target"]["kind"] for r in rows for f in r["flows"])
    own, texts = read_owners(af, classes), diagnostics.Diagnostics(reader, af.fg, af.go)
    named = diagnostics.read(texts, classes)
    return {"counts": dict(sorted(counts.items())),
            "targets": dict(sorted(targets.items())),
            "bindings_with_premise": sum(1 for r in rows if r["premise"]),
            "bindings_lost": sum(1 for r in rows if r["lost"]),
            "control": control(rows),
            "results_control": returns.control(rows),
            "globals": read_globals(af, rows),
            "registry": reg,
            "members": read_members(af, classes, own, handed_of(rows)),
            # roadmap 3.6: the fields classes' readers fill with a property of the object's record
            "properties": propnames.read(reader, af.fg, classes,
                                         base_of_classes({c["name"]: c for c in classes}), af.param_reads),
            "slot_reads": slot_reads(af, raw_bindings, classes),
            "slot_returns": slot_returns(af, raw_bindings, classes, extra),
            "functions": functions,
            # roadmap 3.12: what the exe's own diagnostic texts name
            "diagnostics": named,
            # roadmap 3.20: the functions they name
            "said": read_said(texts, named["classes"], own),
            # roadmap 3.6: the fields the implementations of a script class's virtual accessors read or store
            "slot_accessors": slotaccess.read(rows, [BindingReader.to_json(b) for b in raw_bindings],
                                              view({c["name"]: c for c in classes}), readings.path, readings.stored,
                                              readings.written, readings.into),
            "bindings": rows}


def read_slots(reader, classes: List[Dict], through: Dict, leads) -> Dict:
    """arguments.json's slot_calls and slot_params (roadmap 3.11): what the callers through the tables of objects of
    a known class pass and do with the result, and what every function of the classes' tables reads of its
    parameters, a call it makes there included."""
    fg = FlowGraph(reader)
    sc = slotcalls.SlotCalls(reader, fg, CallSites(reader, fg, own_blocks(reader)), own_blocks(reader))
    calls = slotcalls.read(sc, through, leads)
    return {"slot_calls": calls,
            "slot_params": slotparams.read(reader, fg, classes, [int(at, 16) for at in calls["sites"]], sc.passes, sc.calls.loaded)}


class MethodPaths:
    """What a method returns, stores and writes of its object (retpaths, storepaths, writepaths), read
    once for the named methods and for the implementations of virtual accessors."""

    def __init__(self, af: ArgFlow, classes: List[Dict], extra: "CallerAndCallee"):
        self.own = Returns(af.r, af.fg, this_impls(classes), block=extra.rets._block)
        self.rp = ReturnPaths(af.r, af.fg)
        self.sp, self.spt = StorePaths(af.r, af.fg), StorePaths(af.r, af.fg, truths=True)
        self.wp = WritePaths(af.r, af.fg, af.param_reads)

    def path(self, f: int, read: Set[str]) -> Optional[Dict]:
        return returned_path(self.rp, f, {r for r, _k, _w in self.own.of(f)["values"]}, read)

    def stored(self, f: int, lua_regs: Dict[int, str], bools: Set[int]) -> Optional[Dict]:
        return stored_paths(self.sp, f, lua_regs, bools, self.spt)

    def written(self, f: int, lua_regs: Dict[int, str]) -> Optional[Dict]:
        return written_field(self.wp, f, lua_regs)

    def into(self, f: int, reg: str, is_bool: bool) -> List[Dict]:
        """The fields of its object f is known to put its parameter `reg` in: stored whole (a bool's
        truth too), or in a write of a value made from it."""
        kept = (self.spt if is_bool else self.sp).stores(f) or {}
        at = {(p[0], kind) for p, kind in kept.get(reg) or () if len(p) == 1}
        at |= {(p[0], kind) for p, kind, made in self.wp.writes(f) or () if len(p) == 1 and reg in made}
        return [{"offsets": [f"{o:#x}"], "kind": k} for o, k in sorted(at)]


def read_functions(af: ArgFlow, raw_bindings, rows: List[Dict], classes: List[Dict], extra: "CallerAndCallee",
                   readings: Optional[MethodPaths] = None) -> Dict:
    """The non-virtual methods Lua reaches, named and typed (roadmap 1.7: functions.py), each
    function's own code read for what it may read of its parameters (af.param_reads), what it
    returns (implreturns, a call through this's table reaching this_impls) and the C type it uses
    each parameter register as (own_param_types); a result its handler does not use, typed by its
    other call sites in the exe (returns.unused_result)."""
    selfs = {f"{b.cls}:{b.member}": b.self_class for b in raw_bindings}
    readings = readings or MethodPaths(af, classes, extra)
    own = readings.own

    def reads(f: int) -> Optional[List]:
        got = af.param_reads(f)
        return None if got is None else sorted(got, key=str)

    def uses(f: int) -> Dict[str, str]:
        return {reg: t for reg, t in own_param_types(extra, f)[0].items() if t is not None}

    def start(f: int) -> Optional[str]:
        return starts_function(f, af.r.pe.function_of, af.r._block, af.base)

    def unused(f: int) -> Tuple[Optional[str], Optional[str]]:
        return unused_type({r for r, _k, _w in own.of(f)["values"]},
                           lambda reg: returns.unused_result(("call", f"{f:#x}"), reg, extra))

    # roadmap 3.10: what each static handler calls besides keeping the Lua stack
    engine = {f"{b.cls}:{b.member}": engine_calls(af, b.handler) for b in raw_bindings if not b.self_class}
    return functions_json(rows, selfs, reads, own.of, uses, start, unused, readings.path, readings.stored, engine,
                          readings.written)


# what a Lua helper is classified as (luahelpers.classify); a function any handler calls with the
# Lua state left in rcx is classified too, and one that never moves the stack is "unclassified"
LUA_KINDS = ("fetch", "cast", "push", "stack", "shared", "raises")


def lua_bookkeeping(af: ArgFlow, t: int) -> bool:
    """A call that keeps the Lua stack or ends its path (roadmap 3.10): a Lua helper (luahelpers'
    kinds), the guard frame's constructor or destructor (luastack; through a thunk too), the stack
    cookie's check, or a call that does not return."""
    j = af.through_thunks(t)
    return af.kind(t) in LUA_KINDS or af.se.is_guard_ctor(j) or af.se.is_guard_dtor(j) \
        or af.hr.cookie_check(j) or af.ends(t)


def engine_calls(af: ArgFlow, handler: int) -> Optional[List[str]]:
    """Every call a handler's own code makes that is no Lua bookkeeping (roadmap 3.10: what a
    static script function does besides keeping the Lua stack): cold parts and tail calls
    included, a call through a pointer by its operand. None where the walk would stop at its
    limit of blocks before reading the whole handler."""
    if sum(1 for _ in af.fg.reach(handler, af.fg.primary(handler))) >= MAX_BLOCKS:
        return None
    return sorted(c for c in af.fg.calls_from(handler, af.ends)
                  if not (c.startswith("0x") and lua_bookkeeping(af, int(c, 16))))


def stored_paths(sp: "StorePaths", f: int, lua_regs: Dict[int, str], bools: Set[int] = frozenset(),
                 truths: Optional["StorePaths"] = None) -> Optional[Dict[str, List[Dict]]]:
    """Where function f stores the Lua arguments its call sites hand it (storepaths.StorePaths):
    {Lua argument: [{"offsets", "kind"}, ...]}, one path in each object it stores the argument in
    (`this`, or the object a path of members leads to: the path but its last offset), for each it
    stores so and nowhere not known, read in the register the call sites hand it in (`lua_regs`: a
    Lua argument to rdx, r8, r9 or xmm1 to xmm3). A bool's (`bools`) are read with `truths` (the
    same reading, its truth the bool itself: roadmap 3.6, WorldCameraController::SetEnabled stores
    its bool at its +0x138 and its truth at +0x2A of the object its +0x120 holds). None when it
    stores none so."""
    got = {False: sp.stores(f), True: truths.stores(f) if truths is not None and bools else None}
    out: Dict[str, List[Dict]] = {}
    for arg, reg in sorted(lua_regs.items()):
        where = (got[arg in bools and truths is not None] or {}).get(reg)
        if not where:
            continue                                     # not known, or stored nowhere
        by_object: Dict[Tuple[int, ...], Tuple[Tuple[int, ...], str]] = {}
        for offs, kind in sorted(where):
            if by_object.setdefault(offs[:-1], (offs, kind)) != (offs, kind):
                break                                    # two places in one object
        else:
            out[str(arg)] = [{"offsets": [f"{o:#x}" for o in offs], "kind": kind}
                             for offs, kind in sorted(by_object.values())]
    return out or None


def written_field(wp: "WritePaths", f: int, lua_regs: Dict[int, str]) -> Optional[Dict[str, Dict]]:
    """The one field of its object function f writes (writepaths.WritePaths, writepaths.one_field),
    for each Lua argument its call sites hand it (`lua_regs`) one of whose writes there is made
    from: {Lua argument: {"offsets", "kind"}}; None when there is none (roadmap 3.6)."""
    got = wp.writes(f)
    out: Dict[str, Dict] = {}
    for arg, reg in sorted(lua_regs.items()):
        one = one_field(got, reg)
        if one is not None:
            out[str(arg)] = {"offsets": [f"{one[0]:#x}"], "kind": one[1]}
    return out or None


def returned_path(rp: "ReturnPaths", f: int, regs: Set[str], read: Set[str]) -> Optional[Dict]:
    """The loads from `this` function f returns (retpaths.ReturnPaths): {"offsets", "kind",
    "truth", "conv"}, read in the register its handlers read its result from (`read`: the
    registers of the handlers' returns of the call; one, or the function returns nothing they use).
    Where implreturns names the one register its code returns in (`regs`), it must name the same.
    A value a function leaves in a register its callers do not read is no result: a setter that
    returns nothing leaves the member it wrote through in rax (CCharacter::SetCanGainMenaceXP), and
    NPC::IsFleeing returns 0 or 1 in eax from a compare of the float it leaves in xmm0. None
    otherwise."""
    if len(read) != 1:
        return None                                      # no handler uses a result of it
    reg = next(iter(read))
    if reg not in ("rax", "xmm0") or (len(regs) == 1 and regs != {reg}):
        return None                                      # implreturns: another register
    got = path_of(rp.of(f, reg))
    if got is None:
        return None
    offs, kind, truth, conv = got
    return {"offsets": [f"{o:#x}" for o in offs], "kind": kind, "truth": truth, "conv": conv}


def own_param_types(extra: "CallerAndCallee", f: int) -> Tuple[Dict[str, Optional[str]], Dict[str, int]]:
    """The C type function f uses each parameter register as (callsites.py, returns.c_type): its own
    uses, or, where they prove none, those of the functions it hands it on to as well (None: these
    prove none either); and, for one no use types, the widest read of it (as wide as it is handed on
    where it goes where the walk does not follow: CallSites.param_width). A register it only hands on, to code that does not use it, is not listed, nor one it only
    saves (CallSites.unread); nor is any where the function is not as a compiler wrote it (vtables.rewritten)."""
    params: Dict[str, Optional[str]] = {}
    widths: Dict[str, int] = {}
    for reg in SLOT_PARAMS if not rewritten(extra.calls._block(f)) else ():
        if reg in extra.calls.unread(f):
            continue
        kind = "xmm" if reg.startswith("xmm") else "mem"
        own = [u for u in extra.calls.param_uses(f, reg) if u[0] not in HANDED_ON]
        t = returns.c_type(kind, own)
        ev, whole = (own, True) if t is not None else extra.calls.param_evidence(f, reg)
        width = extra.calls.param_width(f, reg) if t is None else 0
        if not ev and (whole or not width):
            continue
        params[reg] = t if t is not None else returns.c_type(kind, ev)
        if params[reg] is None:
            widths[reg] = width or 8
    return params, widths


def slot_reads(af: ArgFlow, raw_bindings, classes: List[Dict]) -> Dict:
    """What each function in a slot a binding may name can read of its parameters (roadmap 1.5):
    the registers (rcx, rdx, r8, r9, xmm0-3) and stack positions (5, 6, ...) it may read before
    writing them, a call it makes passing on its callee's, and a call through a pointer counting
    every register it has not written (null: the function cannot be read). For every table and
    every slot a binding calls and nothing else (derive.thin_virtuals)."""
    slots = sorted({b["vslots"][0] for b in thin_virtuals([BindingReader.to_json(x) for x in raw_bindings])})
    return {"slots": slots, "functions": reads_of(af, classes, slots)}


def reads_of(af: ArgFlow, classes: List[Dict], slots: List[int]) -> Dict[str, Optional[List]]:
    """What each function in those slots of the classes' tables may read (af.param_reads), sorted;
    null when the function cannot be read: what it reads is then not known, which is not reading
    nothing."""
    funcs: Dict[int, Optional[List]] = {}
    for c in classes:
        vt = c.get("vtable") or {}
        if vt.get("status") != "resolved":
            continue
        for i in slots:
            if i < len(vt["slots"]):
                f = int(vt["slots"][i], 16)
                if f not in funcs:
                    got = af.param_reads(f)
                    funcs[f] = None if got is None else sorted(got, key=str)
    return {f"{f:#x}": funcs[f] for f in sorted(funcs)}


SLOT_PARAMS = ("rdx", "r8", "r9", "xmm1", "xmm2", "xmm3")      # positions 2 to 4 (rcx is this)


def this_impls(classes: List[Dict]):
    """(function, slot) -> the functions in that slot of the tables of the classes whose table holds
    the function, and of their C++ descendants (hierarchy.view): what a call through `this`'s own
    table reaches from inside the function. `this` there is an object whose table holds it, or one
    of a C++ class below such a class (an override calling it by name); a class below only on the
    ClassDef line is built on another C++ base and never runs it as its own. None when no table
    holds the function, or none has the slot."""
    tree = view({c["name"]: c for c in classes})
    holders: Dict[int, set] = collections.defaultdict(set)
    for n, c in tree.items():
        if (c.get("vtable") or {}).get("status") == "resolved":
            for f in c["vtable"]["slots"]:
                holders[int(f, 16)].add(n)
    below: Dict[str, set] = {}

    def under(n: str) -> set:
        if n not in below:
            out, todo = set(), [n]
            while todo:
                x = todo.pop()
                if x not in out:
                    out.add(x)
                    todo += tree[x]["children"]                   # the C++ line
            below[n] = out
        return below[n]

    def impls(fn: int, slot: int):
        cls = set().union(*(under(h) for h in holders.get(fn, ())))
        return {int(tree[c]["vtable"]["slots"][slot], 16) for c in cls
                if (tree[c].get("vtable") or {}).get("status") == "resolved"
                and slot < len(tree[c]["vtable"]["slots"])} or None
    return impls


def slot_returns(af: ArgFlow, raw_bindings, classes: List[Dict], extra: "CallerAndCallee") -> Dict:
    """What each function of the classes' tables returns, from its own code (roadmap 1.5's limits,
    and item 3.11's unnamed slots: every slot of every table read, 2,001 functions on each build;
    implreturns.py, a call through this's table reaching this_impls), and the C type its uses of
    each parameter register prove, with the width read of one they prove none of (own_param_types):
    {function: {kind, values, complete, why, params, widths}}."""
    r = Returns(af.r, af.fg, this_impls(classes), block=extra.rets._block)
    out: Dict[str, Dict] = {}
    for c in classes:
        vt = c.get("vtable") or {}
        if vt.get("status") != "resolved":
            continue
        for i in range(len(vt["slots"])):
            if vt["slots"][i] not in out:
                f = int(vt["slots"][i], 16)
                got = r.of(f)
                params, widths = own_param_types(extra, f)
                out[vt["slots"][i]] = {"kind": got["kind"], "values": [list(v) for v in got["values"]],
                                       "complete": got["complete"], "why": got["why"], "params": params}
                if widths:
                    out[vt["slots"][i]]["widths"] = widths
    return {k: out[k] for k in sorted(out, key=lambda x: int(x, 16))}


def control(rows: List[Dict]) -> Dict:
    """Two checks of the walk. No call receives more Lua arguments than its handler has besides self
    (a parameter invented from a stale register would break it). Every return leaves the modelled
    stack results - arguments slots from where it came in (luastack's handler control, measured a
    second way: the walk models each slot, inlined lua_remove and top arithmetic included)."""
    checked, over = 0, []
    moved = {"checked": 0, "unknown": [], "never_return": [], "mismatched": []}
    for r in rows:
        if r["lua_args"] is None:
            continue
        name = f"{r['class']}:{r['member']}"
        limit = r["lua_args"] - (1 if r["self_arg"] else 0)
        for f in r["flows"]:
            if f["target"]["kind"] in ("call", "slot", "table"):
                checked += 1
                if len({p["arg"] for p in f["params"]} - {r["self_arg"]}) > limit:
                    over.append(f"{name} {f['site']}")
        if r["lua_results"] is None:
            continue
        if r["moved"] is None:
            moved["unknown"].append(f"{name} ({'; '.join(r['moved_unknown'])})")
        elif not r["moved"]:
            moved["never_return"].append(name)
        else:
            moved["checked"] += 1
            if r["moved"] != [r["lua_results"] - r["lua_args"]]:
                moved["mismatched"].append(f"{name} moves {r['moved']}, declares {r['lua_results'] - r['lua_args']}")
    return {"calls_checked": checked, "calls_over_bound": over, "returns": moved}


def member_lines(m: Optional[Dict]) -> List[str]:
    """The report's rows on the class census and the members' classes (roadmap 3.4)."""
    if m is None:
        return []
    t = m["tables"]
    out = [f"| Class tables the code stores (roadmap 3.4's census) | {sum(t.values())}: ClassDef {t['classdef']}, "
           f"RTTI {t['rtti']}, unnamed {t['unnamed']} |",
           f"| Functions owned by a class (in its table, storing its table at their this, or called with a "
           f"method's this) | {m['functions_owned']} ({m['read']} read, "
           f"{'to the fixpoint' if m['read_all'] else 'CUT SHORT'}) |"]
    for how, what in (("member", "Member pointers of ClassDef classes"),
                      ("inner", "Objects inside ClassDef classes' objects")):
        rows = [r for r in m["rows"] if r["how"] == how]
        one = [r for r in rows if "holds" in r]
        kinds = collections.Counter(r["holds"]["kind"] for r in one)
        built = sum(1 for r in one if r["built"])
        out.append(f"| {what} handed to one class's methods (LEAD) | {len(one)}: a "
                   f"ClassDef class {kinds['classdef']}, RTTI {kinds['rtti']}, unnamed {kinds['unnamed']}"
                   + (f" ({built} named by a constructor)" if how == "inner" else "")
                   + f"; {len(rows) - len(one)} more handed to several classes' |")
    rows = m.get("globals", [])
    one = [r for r in rows if "holds" in r]
    kinds = collections.Counter(r["holds"]["kind"] for r in one)
    out.append(f"| Objects along globals' paths the handlers hand to one class's methods (LEAD) | "
               f"{len(one)}: a ClassDef class {kinds['classdef']}, RTTI {kinds['rtti']}, unnamed "
               f"{kinds['unnamed']}; {len(rows) - len(one)} more handed to several classes' |")
    rows = m.get("built_in_place", [])
    census = [r for r in rows if any(t["kind"] != "second" for t in r["tables"])]
    n = collections.Counter(len(r["tables"]) for r in census)
    out.append(f"| Objects built in place inside ClassDef classes' objects (a table their methods store at "
               f"this + offset) | {len(census)}: one table {n[1]}, two or more {len(census) - n[1]} |")
    second = [r for r in rows if all(t["kind"] == "second" for t in r["tables"])]
    out.append(f"| Second tables of ClassDef classes (a table no code stores at [x + 0], at this + offset) | "
               f"{len(second)} places in {len({r['class'] for r in second})} classes |")
    return out


def report_lines(a: Dict) -> List[str]:
    """The report's section on arguments.json."""
    g = [x for x in a["globals"] if x["status"] == "resolved"]
    objects = [x for x in a["globals"] if x["status"] == "object"]
    records = [x for x in a["globals"] if x["status"] == "record"]
    m = a["control"]["returns"]
    return ["", "## Lua arguments (arguments.json)", "",
            "Where every Lua argument of every binding goes: the walk, its rules and statuses are "
            "described in sdkgen/argflow.py.", "",
            "| What | Count |", "| --- | --- |",
            f"| Arguments by status | {', '.join(f'{k} {v}' for k, v in a['counts'].items())} |",
            f"| Flows by target | {', '.join(f'{k} {v}' for k, v in a['targets'].items())} |",
            f"| Bindings relying on the table-access premise | {a['bindings_with_premise']} |",
            f"| Bindings with an argument the walk lost | {a['bindings_lost']} |",
            f"| Globals the bindings read, resolved to a constructor and table | {len(g)} of {len(a['globals'])}"
            + "".join(f"; {x['global']} (constructor {x['constructor']}, {x['slot_count']} slots)" for x in g) + " |",
            f"| Globals holding an object with no table (its constructor) | {len(objects)}"
            + "".join(f"; {x['global']} ({x['constructor']})" for x in objects) + " |",
            f"| Globals caching a database record (its name) | {len(records)}"
            + "".join(f"; {x['global']} ({x['name']})" for x in records) + " |",
        ] + member_lines(a.get("members")) + propnames.report_lines(a.get("properties")) \
        + diagnostics.report_lines(a.get("diagnostics")) + said.report_lines(a.get("said")) \
        + function_lines(a.get("functions")) + [
            f"| CONTROL: calls receiving more Lua arguments than the handler has besides self | "
            f"{len(a['control']['calls_over_bound'])} of {a['control']['calls_checked']} |",
            f"| CONTROL: handlers whose modelled stack at a return is not results - arguments | "
            f"{len(m['mismatched'])} of {m['checked']} ({len(m['unknown'])} not determined"
            f"{': ' + ', '.join(m['unknown']) if m['unknown'] else ''}; "
            f"never returning: {', '.join(m['never_return']) if m['never_return'] else 'none'}) |"] \
        + registry_lines(a["registry"]) + returns.report_lines(a["results_control"], a["bindings"])


def function_lines(fs: Optional[Dict]) -> List[str]:
    """The report's row on the non-virtual methods Lua reaches (roadmap 1.7)."""
    if not fs:
        return []
    st = collections.Counter(f["status"] for f in fs["functions"])
    out = [f"| Non-virtual methods Lua reaches, named by the one call each handler makes on self (item 1.7) | "
           f"{len(fs['functions'])}: proven {st['proven']}, return type unproven {st['result']}, unproven "
           f"{st['unproven']}; {len(fs['refused'])} handlers or names refused |"]
    if "statics" in fs:
        ss = collections.Counter(f["status"] for f in fs["statics"])
        out.append(f"| Free functions static Lua functions name, the one engine call each handler makes with every "
                   f"argument (item 3.10) | {len(fs['statics'])}: proven {ss['proven']}, return type unproven "
                   f"{ss['result']}, unproven {ss['unproven']}; {len(fs['statics_refused'])} handlers or names "
                   f"refused |")
    return out


def registry_lines(r: Dict) -> List[str]:
    """The report's lines on the script classes' None (registry.py)."""
    kinds = collections.Counter(tuple(m["tags"]) for m in r["metatables"].values())
    return [f"| References to the text \"{r['key']}\", by where it goes | "
            f"{', '.join(f'{k} {v}' for k, v in r['references'].items())} |",
            f"| Metatables whose None a registration stores, by the Lua tags stored | "
            f"{', '.join(f'{list(k)} {v}' for k, v in sorted(kinds.items(), key=repr))} |",
            f"| CONTROL: None stores no name resolves; Lua uses of the text no walk read; walks cut | "
            f"{len(r['unresolved'])}; {len(r['unread'])}; {len(r['cut'])} |",
            f"| Reads of a class's None typed by its registrations | {r['reads']['typed']} "
            f"({len(r['reads']['left'])} left) |"]


def classdef_tables(classes: List[Dict]) -> Dict[int, str]:
    """{table: class name} for every ClassDef class whose table is known: read from its own
    constructor ("resolved"), or recovered from its descendants' ("recovered": three abstract
    classes, AINodeUsableAbstract among them)."""
    return {int(c["vtable"]["rva"], 16): c["name"] for c in classes if (c.get("vtable") or {}).get("rva")}


def handed_of(rows: List[Dict]) -> List[Tuple[str, str, Tuple[str, ...], str, int]]:
    """(handler, global, path, inner, callee) for each direct call a handler makes on the object a
    global holds, one along its members, or one inside either (each row's `handed`)."""
    return [(f"{r['class']}:{r['member']}", h["global"], tuple(h["path"]), h["inner"], int(h["function"], 16))
            for r in rows for h in r.get("handed", [])]


class Owned(NamedTuple):
    """The image's class tables, and the functions that are methods of their classes. named: the ClassDef classes' tables."""
    named: Dict[int, str]
    census: Census
    meth: Methods
    owners: Dict[int, Set[int]]


def read_owners(af: ArgFlow, classes: List[Dict]) -> Optional[Owned]:
    """None without the classes' table addresses (a catalog read before them)."""
    cd = classdef_tables(classes)
    if not cd:
        return None
    census = Census(af.r.pe, cd)
    meth = Methods(af.r, af.fg, af.go, census.tables, census.slot_count)
    return Owned(cd, census, meth, meth.owners())


def read_said(texts: diagnostics.Diagnostics, named: List[Dict], own: Optional[Owned]) -> Dict:
    """The functions the exe's texts name (said.py). named: the classes the texts name (diagnostics.read's)."""
    if own is None:
        return {"functions": [], "refused": {}}
    of = {**{int(r["table"], 16): r["class"] for r in named if r["table"]}, **own.named}
    return said.read(texts, own.owners, said.class_names(own.census.tables, of), tail_jumps(texts.pe))


def read_members(af: ArgFlow, classes: List[Dict], own: Optional[Owned], handed=()) -> Optional[Dict]:
    """The members of ClassDef classes the methods of their classes hand on as `this`, and the
    classes owning the functions they are handed to (roadmap 3.4, step 2: methods.py), as LEADs;
    the objects along globals' paths the handlers hand on so (`handed`, handed_of), and the
    objects the classes' methods build in place (roadmap 3.4, step 3). None without `own`."""
    if own is None:
        return None
    cd, census, meth, owners = own
    tables = census.tables
    rows = candidates_json(meth.members(cd), tables, cd)
    # roadmap 3.4: the members the classes' constructors fill through their address (fills.py)
    by_name = {c["name"]: c for c in classes}
    filled, frefused = read_fills(constructors(by_name), meth.calls,
                                  lambda g: fill_of(meth.insns(g), lambda s: af.go.values_before(g, s), g),
                                  by_name, base_of_classes(by_name))
    return {"tables": Census.counts_of(tables), "functions_owned": sum(1 for v in owners.values() if v),
            "read": meth.read, "read_all": meth.read_all, "rows": rows,
            "globals": globals_json(owners, meth.build_of, tables, cd, handed),
            "built_in_place": tables_json(meth.table_stores(cd), tables, cd, census.slot_count),
            "filled": fills_json(filled, af.go.table_of, lambda t: (tables.get(t) or {}).get("rtti")),
            "filled_refused": frefused}


def globals_named(x) -> Set[int]:
    """Every global a binding's row names: a field along its path, the owner of a call through its
    table, a flow into it (any {"global": address} in the row)."""
    out: Set[int] = set()
    if isinstance(x, dict):
        if isinstance(x.get("global"), str) and x["global"].startswith("0x"):
            out.add(int(x["global"], 16))
        for v in x.values():
            out |= globals_named(v)
    elif isinstance(x, list):
        for v in x:
            out |= globals_named(v)
    return out


def read_globals(af: ArgFlow, rows: List[Dict]) -> List[Dict]:
    """What each global the bindings read holds (globalobj.resolve): the ones the walk called
    through, and every other one a row names."""
    for g in sorted(set().union(*(globals_named(r) for r in rows)) if rows else ()):
        af.go.resolve(g)
    return [_global(g) for _a, g in sorted(af.go._got.items())]


def _global(g: Dict) -> Dict:
    """A global pointer a binding reads, and what it holds: an object with a table (resolved), an
    object with none, a database record, or why it is not known."""
    out = {"global": f"{g['global']:#x}", "status": g["status"]}
    if g["status"] == "unresolved":
        out["reason"] = g["reason"]
        return out
    if g["status"] == "record":
        out.update({"name": g["name"], "lookup": f"{g['lookup']:#x}", "key": f"{g['key']:#x}"})
    else:
        out.update({"constructor": f"{g['constructor']:#x}", "size": g["size"]})
    if g["status"] == "resolved":
        out.update({"table": f"{g['table']:#x}", "slot_count": len(g["slots"]), "slots": [f"{x:#x}" for x in g["slots"]]})
    out["stores"] = [{"at": f"{a:#x}", "what": w} for a, w in g["stores"]]
    return out


def neutral(row: Dict) -> Tuple:
    """A binding's arguments as both builds must read them: no addresses or sites."""
    args = tuple((k, v["status"], (v.get("fetch") or {}).get("kind"), (v.get("fetch") or {}).get("c_type"),
                  tuple(len(v["selects"][s]) for s in ("taken", "not_taken")) if v.get("selects") else None)
                 for k, v in sorted(row["args"].items()))
    flows = []
    for f in row["flows"]:
        t = f["target"]
        o = t.get("owner")
        owner = (o["of"], o.get("offset"), o.get("arg"), tuple(o.get("path", ()))) if isinstance(o, dict) else o
        tk = (t["kind"], t.get("slot"), owner, t.get("member"), t.get("offset"),
              tuple(t.get("offsets", ())), t.get("operand"), t.get("function") is not None
              if t["kind"] == "table" else None, t.get("in_loop"))
        for p in f["params"]:
            flows.append((tk, p["position"], p.get("offset"), p["arg"], p.get("c_type"), p.get("width"),
                          tuple(p["conv"]), p.get("set"), p.get("read"), p.get("forwarded", False),
                          p.get("by_reference", False),
                          len(p["through"])))
        for x in f.get("live", []):                     # what else the call may pass: no addresses
            v = x["value"]
            flows.append((tk, "live", x["position"], x["width"], v["from"], v.get("value") if v["from"] == "constant"
                          else v.get("arg")))
    return (row["lua_args"], row["self_arg"], args, tuple(sorted(flows, key=repr)), len(row["premise"]),
            tuple(row["lost"]), returns.neutral(row))


def compare_arguments(a: Dict, b: Dict) -> Dict:
    """Steam and GOG read every binding's arguments the same way."""
    ka = {(r["class"], r["member"]): r for r in a["arguments"]["bindings"]}
    kb = {(r["class"], r["member"]): r for r in b["arguments"]["bindings"]}
    both = sorted(set(ka) & set(kb))
    differ = [f"{c}:{m}" for c, m in both if neutral(ka[(c, m)]) != neutral(kb[(c, m)])]

    def globals_of(x: Dict) -> List[Tuple]:
        return sorted((g["status"], g.get("slot_count"), g.get("size"), len(g.get("stores", [])), g.get("name") or "")
                      for g in x["arguments"]["globals"])

    def registry_of(x: Dict) -> Tuple:
        """The registry with no addresses: the references that become Lua strings (C++ code may name
        the text more on one build: GOG's 0xF25620 logs it as a default name twice more), each
        metatable's types and number of stores, what is unresolved, unread or cut, the reads typed."""
        r = x["arguments"].get("registry")
        if r is None:
            return None                              # a catalog read before the registry (or none)
        return (r["references"].get("lua"), {n: (m["tag"], tuple(map(str, m["tags"])), len(m["stores"]))
                                  for n, m in r["metatables"].items()},
                len(r["unresolved"]), len(r["unread"]), len(r["cut"]), r["reads"]["typed"], r["reads"]["left"])

    def members_of(x: Dict) -> Optional[List[Tuple]]:
        """Each member and inner object read, whether a constructor names it, and the one class it
        holds, with no addresses: a ClassDef class by name, an RTTI class by its type name, an
        unnamed one by its kind alone (its slot count is where the table walk stops, which a
        reference into the table cuts short on one build: CParameterVisualization's +0x120 holds a
        table of 11 slots on Steam, 3 on GOG, the same constructor storing it). Several candidates
        are not compared: they include each build's own classes (Steam's online layer, GOG's
        assert manager)."""
        m = x["arguments"].get("members")
        if m is None:
            return None
        def one(h: Optional[Dict]):
            return (h["kind"], h.get("class") or h.get("rtti")) if h else "several"
        def kinds(hs: List[Dict]):
            return tuple(sorted((h["kind"], h.get("class") or h.get("rtti") or "") for h in hs))
        return sorted([(r["class"], r["offset"], r["how"], r["built"], one(r.get("holds"))) for r in m["rows"]]
                      + [(" ".join(r["handlers"]), "/".join(r["path"]) + "+" + r["inner"], "global", r["built"],
                          one(r.get("holds"))) for r in m.get("globals", [])]
                      + [(r["class"], r["offset"], "built in place", True, kinds(r["tables"]))
                         for r in m.get("built_in_place", [])]
                      + [("filled",) + x for x in fills_neutral(m.get("filled", []))], key=repr)

    def functions_of(x: Dict, other: Dict) -> Optional[List[Tuple]]:
        """Each function named, by name, with its signature and status, and the fields of its object it
        returns, stores an argument in or writes (no addresses): the methods and the free functions
        static script functions name (roadmap 3.10). One the other build holds back is unproven on both."""
        fs, theirs = (y["arguments"].get("functions") for y in (x, other))
        if fs is None:
            return None
        return sorted((f["name"], kind, f["ret"] or "", tuple(t for t, _n in f["params"]), f["status"],
                       repr([f.get(k) for k in ("path", "stored", "written")]))
                      for kind, key in (("method", "functions"), ("free", "statics")) for f in held_back(fs.get(key, []), (theirs or {}).get(key, [])))

    def properties_of(x: Dict) -> Optional[List[Tuple]]:
        """The fields properties name (roadmap 3.6), with no addresses."""
        p = x["arguments"].get("properties")
        return None if p is None else propnames.neutral(p["rows"])

    def slot_params_differ() -> List[str]:
        """What each build's table functions read of their parameters, per class and slot, where
        the builds must agree (slotparams.compare); nothing to compare without them or the classes."""
        pa, pb = a["arguments"].get("slot_params"), b["arguments"].get("slot_params")
        if pa is None or pb is None or "classes" not in a or "classes" not in b:
            return []
        return slotparams.compare(pa, a["classes"], pb, b["classes"])

    def accessors_of(x: Dict) -> Optional[List[Tuple]]:
        """What the implementations of virtual accessors read and store (roadmap 3.6), no addresses."""
        rows = x["arguments"].get("slot_accessors")
        return None if rows is None else slotaccess.neutral(rows)

    def diagnostics_of(x: Dict) -> Optional[Tuple]:
        """What the exe's texts name (roadmap 3.12), no addresses."""
        d = x["arguments"].get("diagnostics")
        return None if d is None else diagnostics.neutral(d)

    params_differ = slot_params_differ()
    return {"bindings": len(both), "differ": differ,
            "functions_agree": functions_of(a, b) == functions_of(b, a),
            "properties_agree": properties_of(a) == properties_of(b),
            "accessors_agree": accessors_of(a) == accessors_of(b),
            "diagnostics_agree": diagnostics_of(a) == diagnostics_of(b),
            "slot_params_agree": not params_differ, "slot_params_differ": params_differ,
            "globals_agree": globals_of(a) == globals_of(b),
            "registry_agree": registry_of(a) == registry_of(b),
            "members_agree": members_of(a) == members_of(b)}
