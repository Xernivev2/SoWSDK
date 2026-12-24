# SPDX-License-Identifier: MIT
"""data/<build>/engine.json (roadmap 3.19): the objects of the engine's interfaces that engine.py finds, each function of their tables
with the signature its code and its callers prove, and what the builds say of them together.

THE ROOT is found by its use: of the globals an object's function is called through right where it is loaded (`mov rcx, [rip + g]; mov rax,
[rcx]; call [rax + 8k]`), the most called one that holds one new object whose constructor makes others with tables of their own.

A TABLE is one class's: each of the objects is the only one of its kind. So each of its functions is one slot's only implementation, and
slotproof.py's rules hold of it as of a class's: what it reads, what the calls through the table pass and leave unset, what it returns and
what the callers do with that. The object +0x18 of the engine is `Engine+0x18`, its table at +8 `Engine+0x18/0x8`.

TOGETHER (`together`): the builds are one source compiled twice, so a parameter one shows is one, a list one shows whole is whole where the other
reads nothing past it, and a type one proves stands where the other proves no other.

CONTROL (`control`): no call asks a table for a function past its end, and no function that surely reads a parameter on the stack has a call
that leaves the stack unset.
"""

from __future__ import annotations

import collections
import json
import re
import struct
from types import MappingProxyType
from typing import Callable, Dict, Iterable, List, Mapping, NamedTuple, Optional, Tuple

from . import engine, slotcalls, slotparams, slotproof
from .callsites import CallSites
from .engine import At, Entry, Known, Walks
from .globalobj import GlobalObjects
from .implreturns import Returns
from .objwalk import PARAMS
from .savedwork import tail_jumps
from .signatures import UNSIGNED
from .vtables import VTableReader, own_blocks

CALL = re.compile(rb"\x48\x8B\x0D(.{4})\x48\x8B\x01\xFF[\x10\x20\x50\x60\x90\xA0]", re.S)     # the root's rule, call or jmp
WIDTH = {t: w for w, t in UNSIGNED.items()}     # an untyped parameter is declared as wide as the widest read of it
FEW = 2                             # the least objects with tables of their own the engine's constructor makes
TRIED = 16                          # how many of the most called globals are asked


def most_called(pe) -> List[int]:
    """The globals an object's function is called through where they are loaded, the most called first."""
    n: collections.Counter = collections.Counter()
    for s in pe.sections:
        if s.executable and s.raw_size:
            for m in CALL.finditer(pe.section_raw(s)):
                n[s.rva + m.start() + 7 + struct.unpack("<i", m[1])[0]] += 1
    return [g for g, _n in sorted(n.items(), key=lambda x: (-x[1], x[0]))]


def root(go, walks: Walks, slots, candidates: Iterable[int]) -> Optional[int]:
    """The first of the globals that holds one new object whose constructor makes others with tables of their own."""
    for g in candidates:
        made = engine.root_of(go, walks, g)
        if made is not None and sum(p.holder is not None and p.holder[0] == 0 and bool(p.tables) for p in engine.tree(walks, slots, made)) >= FEW:
            return g
    return None


def paths(parts: List[engine.Part]) -> List[str]:
    """Each object by the way to it: `Engine+0x18.0x68` is what the function at slot 0x68 of the engine's +0x18 makes."""
    out: List[str] = []
    for p in parts:
        if p.given is not None:
            out.append(f"{table_name(out[p.given[0]], p.given[1])}.{p.given[2]:#x}")
        else:
            out.append("Engine" if p.holder is None else f"{out[p.holder[0]]}+{p.holder[1]:#x}")
    return out


def table_name(path: str, off: int) -> str:
    return f"{path}/{off:#x}" if off else path


def tables(known: Known, slots) -> List[Dict]:
    """The tables as slotproof.py takes a class: one of no parent and no children."""
    return [{"name": table_name(path, off), "at": (n, off), "parent": None, "children": [], "classdef_children": [],
             "vtable": {"status": "resolved", "rva": f"{t:#x}", "slots": [f"{f:#x}" for f in slots(t)], "destructor": None}}
            for n, (p, path) in enumerate(zip(known.parts, paths(known.parts))) for off, t in sorted(p.tables.items())]


def evidence(reader, fg, rows: List[Dict], calls: Dict[At, set]) -> Dict:
    """slot_calls, slot_params and slot_returns of the tables, as arguments.json has them of the classes'."""
    from .arguments import CallerAndCallee, own_param_types, this_impls
    sc = slotcalls.SlotCalls(reader, fg, CallSites(reader, fg, own_blocks(reader)), own_blocks(reader))
    through = {(r["name"], (0,)): calls[r["at"]] for r in rows if r["at"] in calls}
    made = slotcalls.read(sc, through, lambda _c, _o: (None, None))
    params = slotparams.read(reader, fg, rows, [int(at, 16) for at in made["sites"]], sc.passes, sc.calls.loaded)
    extra = CallerAndCallee.of(reader, fg)
    rets = Returns(reader, fg, this_impls(rows), block=extra.rets._block)
    own: Dict[str, Dict] = {}
    for f in {f for r in rows for f in r["vtable"]["slots"]}:
        got, (types, widths) = rets.of(int(f, 16)), own_param_types(extra, int(f, 16))
        own[f] = {"kind": got["kind"], "values": [list(v) for v in got["values"]], "complete": got["complete"], "why": got["why"], "params": types, "widths": widths}
    return {"slot_calls": made, "slot_params": params, "slot_returns": own}


def control(rows: List[Dict], data: Dict) -> Dict[str, List[str]]:
    """What must not be: calls past a table's end, and calls that leave the stack unset of a function that reads it."""
    past, stack = [], []
    for r in rows:
        fs = r["vtable"]["slots"]
        for at in data["slot_calls"]["classes"].get(r["name"], []):
            site = data["slot_calls"]["sites"][at]
            if site["slot"] >= len(fs):
                past.append(at)
            elif site.get("stale", 0) >= 5 and any(n.startswith("s") and int(n[1:]) >= site["stale"]
                                                   for n in data["slot_params"]["functions"][fs[site["slot"]]].get("definite", {})):
                stack.append(at)
    return {"past_a_tables_end": past, "stack_read_and_unset": stack}


def param_rows(sig: Dict, widths: Mapping[str, int]) -> List[List]:
    """[[where a parameter lies, its type or None, how long that is, or how many bytes of it are read where that is known]] of a signature of slotproof.signatures."""
    return [[x, t, slotproof.SIZES.get(t, 8) if t else w if (w := WIDTH.get(as_, 8)) < 8 or x in widths else None]
            for (x, t, _k), (as_, _n) in zip(sig["reads"], sig["params"])]


class Model(NamedTuple):
    """The engine: the global that holds it, its known objects, and what they were read with. slots(t): a table's functions; users(globals): the functions
    that refer to one; callers(f): those that call f."""
    root: int
    known: Known
    slots: Callable[[int], List[int]]
    users: Callable[[Iterable[int]], set]
    callers: Callable[[int], set]
    go: GlobalObjects
    destructor: Callable[[int], bool]


def know(reader, fg, walks) -> Optional[Model]:
    """The engine's objects, None where no global holds one. walks: an objwalk.ObjWalks that knows the image's `operator new` and makers; known.walks
    are those that meet the objects too."""
    pe, go, vt = reader.pe, GlobalObjects(reader), VTableReader(reader.pe)
    stops, jumps, tabled, above = vt.lea_targets(), tail_jumps(pe), {}, {}

    def slots(t: int) -> List[int]:
        if t not in tabled:
            s = pe.section_of(t)
            tabled[t] = vt.whole(t, stops) if s is not None and not s.executable and vt.walk(t, stops)[0] else []
        return tabled[t]

    def fresh(makers=MappingProxyType({}), **known) -> Walks:
        return Walks(reader, fg, walks.ends, walks._block, walks.records, walks.settings, walks.indexed, walks.built, walks.news, {**walks.makers, **makers},
                     looks=walks.looks, **known)

    def callers(f: int):
        if f not in above:
            those = {go.holder(s) for s in (*reader.sites.get(f, ()), *jumps.between(f, f))} - {None}
            above[f] = {p for p in those if f"{f:#x}" in fg.calls_from(p, walks.ends)}
        return above[f]

    def users(gs):
        return {go.holder(a) for g in gs for a in go.references(g)[0]} - {None}
    g = root(go, fresh(), slots, most_called(pe)[:TRIED])
    return None if g is None else Model(g, engine.known_of(go, fresh, slots, [g], users, callers), slots, users, callers, go, vt._deleting)


def members_of(got: Dict, known: Known) -> Dict[Tuple[str, int], int]:
    """{(class, offset): the known object every new one a member of a class of the game's is seen to hold is} (got: fields.places_of's result, by
    known.walks): one a function of the engine's made for it, or one of the engine's own."""
    out = {}
    for (cls, p), those in got["born"].items():
        of = {known.walks.number(f, at) for f, at in those} if len(p) == 1 else {None}
        if len(of) == 1 and None not in of:
            out[cls, p[0]] = of.pop()
    return out


def read(reader, fg, model: Optional[Model], members: Mapping[Tuple[str, int], int] = MappingProxyType({}), through: Mapping[Tuple[str, Tuple], set] = MappingProxyType({})) -> Dict:
    """engine.json's content. members: {(class, offset): the known object a member of a class of the game's leads to}; through: the calls through the
    classes' objects' tables (fields.places_of's)."""
    from .diagnostics import Diagnostics
    if model is None:
        return {"root": None, "objects": [], "globals": {}, "functions": {}, "members": {}, "unsure": {}, "control": {}}
    known, slots, users, callers = model.known, model.slots, model.users, model.callers
    rows = tables(known, slots)
    entries = {(*r["at"], i): int(f, 16) for r in rows for i, f in enumerate(r["vtable"]["slots"])}
    held: Dict[int, set] = {}
    for e, f in entries.items():
        held.setdefault(f, set()).add(e[:2])
    calls = engine.calls_of(known.walks, users(known.globals_) | {c for f in (*known.direct, *known.makers) for c in callers(f)}, known.members, held)
    for (cls, p), those in through.items():              # a table of the object such a member leads to
        if len(p) == 2 and (n := members.get((cls, p[0]))) is not None:
            calls[n, p[1]] = calls.get((n, p[1]), set()) | those
    data = evidence(reader, fg, rows, calls)
    named = engine.names_of(Diagnostics(reader, fg, model.go), known, entries, callers)
    return document(model.root, known, rows, data, named, {f for f in set(entries.values()) if model.destructor(f)}, members)


def document(g: int, known: Known, rows: List[Dict], data: Dict, named: Tuple[Dict[At, str], Dict[Entry, str], Dict[str, List[Entry]]], destructors: Iterable[int],
             members: Mapping[Tuple[str, int], int]) -> Dict:
    """engine.json's content, of what `read` found."""
    interfaces, functions, unsure = named
    path = paths(known.parts)
    sigs = slotproof.signatures({r["name"]: r for r in rows}, {r["name"]: range(len(r["vtable"]["slots"])) for r in rows}, {}, data)
    sites, used = data["slot_calls"], slotproof.with_stack(data["slot_returns"], data["slot_params"]["functions"])
    of = {r["at"]: r for r in rows}

    def slot(r: Dict, i: int, f: str) -> Dict:
        e, sig = (*r["at"], i), sigs[r["name"], i]
        out: Dict = {"function": f}
        if e in functions:
            out["name"] = functions[e]
        if int(f, 16) in destructors:
            return {**out, "destructor": True}
        out["calls"] = sum(sites["sites"][at]["slot"] == i for at in sites["classes"].get(r["name"], []))
        if e in known.answers:
            to, off = known.answers[e]
            out["gives"] = table_name(path[to], off)
        if int(f, 16) in known.makers:
            one = known.makers[int(f, 16)]
            out["makes"] = path[known.walks.kinds[int(f, 16)]]
            if one.into is not None:
                out["into"] = PARAMS[one.into]
        return {**out, "status": sig["status"], "ret": sig["ret"], "ret_proof": sig["ret_proof"], "params": param_rows(sig, used[f]["widths"]), "params_proof": sig["params_proof"], "why": sig["why"]}
    objects = []
    for n, p in enumerate(known.parts):
        objects.append({"at": path[n], "size": f"{p.size:#x}", "constructor": f"{p.by:#x}", "made": [f"{x:#x}" for x in p.made],
                        "tables": [{"offset": f"{off:#x}", "table": f"{t:#x}", "interface": interfaces.get((n, off)),
                                    "slots": [slot(of[n, off], i, f) for i, f in enumerate(of[n, off]["vtable"]["slots"])]} for off, t in sorted(p.tables.items())]})
    return {"root": f"{g:#x}", "objects": objects,
            "globals": {f"{a:#x}": [path[k], f"{off:#x}"] for a, (k, off) in sorted(known.globals_.items())},
            "functions": {f"{f:#x}": [path[k], f"{off:#x}"] for f, (k, off) in sorted(known.direct.items())},
            "members": {f"{cls}+{off:#x}": path[k] for (cls, off), k in sorted(members.items())},
            "unsure": {n: [f"{table_name(path[k], off)} slot {i:#x}" for k, off, i in es] for n, es in sorted(unsure.items())},
            "control": control(rows, data)}


def dump(doc: Dict, head: Dict) -> str:
    """engine.json's text, one function a line."""
    def one(x) -> str:
        return json.dumps(x, separators=(", ", ": "))
    lines = ["{"] + [f" {one(k)}: {one(v)}," for k, v in {**head, **{k: v for k, v in doc.items() if k != "objects"}}.items()] + [' "objects": [']
    for o in doc["objects"]:
        last = o is doc["objects"][-1]
        lines.append("  {" + ", ".join(f"{one(k)}: {one(v)}" for k, v in o.items() if k != "tables") + ', "tables": [')
        for t in o["tables"]:
            lines.append("   {" + ", ".join(f"{one(k)}: {one(v)}" for k, v in t.items() if k != "slots") + ', "slots": [')
            lines += [f"    {one(s)}{',' if s is not t['slots'][-1] else ''}" for s in t["slots"]]
            lines.append("   ]}" + ("," if t is not o["tables"][-1] else ""))
        lines.append("  ]}" + ("" if last else ","))
    return "\n".join(lines + [" ]", "}"]) + "\n"


# -- both builds together ----------------------------------------------------------------------------
WHOLE = ("proven", "result")        # the parameters are known, to the last


def slots_of(doc: Dict) -> Dict[Tuple[str, int], Dict]:
    """(a table's name, a slot's index) -> the slot."""
    return {(table_name(o["at"], int(t["offset"], 16)), i): s for o in doc["objects"] for t in o["tables"] for i, s in enumerate(t["slots"])}


def shape(doc: Dict) -> List[Tuple]:
    """What must not depend on the build: the objects, their sizes, their tables, their names, how many globals lead to each place, the names no one
    slot has; and of each slot its name, whether it is a destructor and what it gives."""
    out = [(o["at"], o["size"], [(t["offset"], t["interface"], len(t["slots"])) for t in o["tables"]]) for o in doc["objects"]]
    led = [collections.Counter(tuple(to) for to in doc[k].values()) for k in ("globals", "functions")]
    return [("objects", out), ("globals", sorted(led[0].items())), ("functions", sorted(led[1].items())), ("unsure", doc["unsure"])] + \
        [(f"{n} slot {i:#x}", (s.get("name"), s.get("destructor", False), s.get("gives"), s.get("makes"), s.get("into"))) for (n, i), s in slots_of(doc).items()]


def together(a: Dict, b: Dict) -> Tuple[Dict, List[str]]:
    """(one slot as the builds show it together, what one proves and the other contradicts)."""
    if a.get("destructor") or b.get("destructor"):
        return a, []
    against: List[str] = []
    mine, theirs = ({slotproof.position(x): (x, t, w) for x, t, w in s["params"]} for s in (a, b))
    params, apart = [], False
    for p in sorted({*mine, *theirs}):
        x, y = mine.get(p), theirs.get(p)
        if x is None or y is None:
            params.append(list(x or y))
            continue
        if x[0] != y[0]:
            against.append(f"position {p} is {x[0]} or {y[0]}")
            apart = True
        t, more = x[1] or y[1], max((z[2] for z in (x, y) if z[2]), default=None)
        if None not in (x[1], y[1]) and x[1] != y[1]:
            against.append(f"position {p} is {x[1]} or {y[1]}")
            t = None
        elif t is not None and any(z[1] is None and (z[2] or 0) > slotproof.SIZES.get(t, 8) for z in (x, y)):
            against.append(f"position {p} is {t}, and {more} bytes of it are read")
            t = None
        params.append([min(x[0], y[0]), t, more])
    # whole where one build's list is, and the other surely reads nothing past it
    ends = [max(those, default=1) for s, those in ((a, mine), (b, theirs)) if s["status"] in WHOLE]
    whole = bool(ends) and max(ends) >= max((*mine, *theirs), default=1) and not any(x.startswith("xmm") and t is None for x, t, _w in params) \
        and not apart
    ret = a if a["ret"] is not None else b
    if None not in (a["ret"], b["ret"]) and a["ret"] != b["ret"]:
        against.append(f"it returns {a['ret']} or {b['ret']}")
        ret = {"ret": None, "ret_proof": "the builds prove different types"}
    status = ("proven" if ret["ret"] is not None else "result") if whole else "partial"
    proof = a if a["status"] in WHOLE or b["status"] not in WHOLE else b
    return {**a, "status": status, "ret": ret["ret"], "ret_proof": ret["ret_proof"], "params": params, "params_proof": proof["params_proof"],
            "why": [] if whole else sorted({*a["why"], *b["why"]}), "calls": max(a["calls"], b["calls"])}, against


def compare(a: Dict, b: Dict) -> Dict:
    """Do two builds agree on the engine? {"objects", "tables", "slots", "whole": how many, "differ": where they do not}."""
    mine, theirs = shape(a), shape(b)
    differ = [n for (n, x), (_m, y) in zip(mine, theirs) if x != y] if [n for n, _x in mine] == [n for n, _x in theirs] else ["the objects and their tables"]
    whole = 0
    if not differ or differ[0] != "the objects and their tables":
        of = slots_of(b)
        for (n, i), s in slots_of(a).items():
            got, against = together(s, of[n, i])
            whole += got.get("status") in WHOLE
            differ += [f"{n} slot {i:#x}: {x}" for x in against]
    return {"objects": len(a["objects"]), "tables": sum(len(o["tables"]) for o in a["objects"]), "slots": len(slots_of(a)), "whole": whole, "differ": differ}


def compare_line(r: Dict) -> str:
    """The cross-build report's row."""
    return f"| The engine's objects, their tables and names, and what is proven of their functions (roadmap 3.19) | {len(r['differ'])} differ of " \
        f"{r['objects']} objects, {r['tables']} tables, {r['slots']} functions ({r['whole']} with their parameters) {'; '.join(r['differ'][:8])} |"


def report_lines(doc: Dict) -> List[str]:
    """report.md's section."""
    slots = [s for s in slots_of(doc).values()]
    of = collections.Counter(s.get("status", "destructor") for s in slots)
    names = [(table_name(o["at"], int(t["offset"], 16)), t["interface"]) for o in doc["objects"] for t in o["tables"] if t["interface"]]
    return ["", "## The engine's interfaces (engine.json)", "",
            f"The engine is the object the global {doc['root']} holds: the one most called through its table right where it is loaded, of those whose "
            "constructor makes others with tables of their own.", "",
            "| What | Count |", "| --- | --- |",
            f"| Objects, tables, functions | {len(doc['objects'])}, {sum(len(o['tables']) for o in doc['objects'])}, {len(slots)} |",
            f"| Globals that lead to them | {len(doc['globals'])} |",
            f"| Calls through their tables | {sum(s.get('calls', 0) for s in slots)} |",
            f"| Signatures | {', '.join(f'{k} {v}' for k, v in sorted(of.items()))} |",
            f"| Interfaces the exe's texts name | {'; '.join(f'{n} {i}' for n, i in names) or 'none'} |",
            f"| Functions they name | {'; '.join(f'{n} slot {i:#x} ' + s['name'] for (n, i), s in slots_of(doc).items() if s.get('name')) or 'none'} |",
            f"| CONTROL: calls past a table's end | {len(doc['control'].get('past_a_tables_end', []))} |",
            f"| CONTROL: calls that leave unset a stack parameter that is read | {len(doc['control'].get('stack_read_and_unset', []))} |"]
