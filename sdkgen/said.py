# SPDX-License-Identifier: MIT
"""Functions the exe's own texts name (roadmap 3.20): `CUIMgr::Render`, `FactionMgr::EquipFortUpgrade`, `avBool::print`.

MSVC writes `__FUNCTION__` into the exe as a plain text, and the developers wrote others by hand into their log lines; the function that loads one
says its own name ("X::F() ..." at the text's start, or "... in X::F").

THE FUNCTION. A name is one function's where all the loads of the texts that begin with it lie in that function, as its flow reaches them
(diagnostics.Diagnostics.holders), and it says no other name. A constructor's and a destructor's are left to diagnostics.py.
THE CLASS. The compiler may write a function out in place in its caller, which then says the name: CAICommandMgr::HandlePieceMsg is said by a function
of NPC's table. So a name is taken as proven (`CONFIRMED`) only where something else shows that the function is a method of that class:
- `own`: methods.py finds it to be one: the class's table (known by its ClassDef record, its RTTI or its constructor's own text) holds it, it stores
  that table at its own this, or a method of the class calls it on its own this;
- `saved`: the code that works on the objects the game saves hands it the object of that name first (savedwork.json's `workers`).
Where it is another class's method, the name is refused. Any other is a LEAD: it says which code to look at, no more (a text of that form may also name
a thread, `AK::EventManager`, or a timer).
CONTROL: of the 138 names both builds give one function whose class is known otherwise, 136 are of that class (73 of them constructors), one is of a
class derived from it, and one is the function written out in place; Havok's 12 timers (`TtStaticTree::castRay`) are no names of functions, and refused.

THE SIGNATURE is proven as a table's function's is (enginedoc.evidence, slotproof.py): what the function reads of its parameters, what its callers pass
and what they do with its result. PREMISE: it is a method, so its first parameter is its object.
BOTH BUILDS must give the name one function (`together`): the GOG exe keeps a log function that the Steam exe has only a stub of, so it names more.
"""

from __future__ import annotations

import collections
import re
from typing import Dict, Iterable, List, Mapping, Optional, Set, Tuple

from . import enginedoc, slotproof
from .callsites import CallSites
from .signatures import UNSIGNED, param_names
from .vtables import mnemonic, own_blocks

SAYS = re.compile(rb"(?<=\0)(?:[\t\n\r\x20-\x7e]*\bin )?(?:\w+::)*\w+::~?[A-Za-z]\w+(?!\w|::)[\t\n\r\x20-\x7e]*(?=\0)")
NAME = re.compile(r"(?:^|\bin )(?:\w+::)*(\w+)::(~?[A-Za-z]\w+)(?!\w|::)")
RTTI = re.compile(r"\.\?A[UV](\w+)@")                    # a class's own name, before those it lies in
CONFIRMED = ("own", "saved")
SIGNATURE = ("status", "ret", "ret_proof", "params", "params_proof", "why")


def names_in(text: str) -> List[str]:
    """The functions a text names as the one that says it, `Class::Function` each."""
    return [f"{m[1]}::{m[2]}" for m in NAME.finditer(text)]


def functions(said: Mapping[str, Iterable[Tuple[int, Optional[int]]]]) -> Tuple[Dict[str, int], Dict[str, str]]:
    """({a name: the one function that says it}, {a name no one function has: why}). said: {text: [(a load of it, the function it lies in)]}."""
    by: Dict[str, Set[Optional[int]]] = collections.defaultdict(set)
    says: Dict[Optional[int], Set[str]] = collections.defaultdict(set)
    for text, loads in said.items():
        for name in names_in(text):
            for _at, f in loads:
                by[name].add(f)
                says[f].add(name)
    found, refused = {}, {}
    for name, fns in sorted(by.items()):
        cls, _, function = name.partition("::")
        if function.lstrip("~") == cls or function == "operator":
            continue
        if None in fns:
            refused[name] = "a load of it lies where no function's flow reaches"
        elif len(fns) != 1:
            refused[name] = f"{len(fns)} functions say it"
        elif len(says[min(fns)]) != 1:
            refused[name] = "its function says another name too"
        else:
            found[name] = min(fns)
    return found, refused


def class_names(tables: Mapping[int, Dict], named: Mapping[int, str]) -> Dict[int, str]:
    """{a table: its class's name}, by its ClassDef record or its constructor's text (`named`), else by its RTTI. tables: census.Census.tables."""
    of = {t: m[1] for t, row in tables.items() if (m := RTTI.match(row["rtti"] or "")) is not None}
    return {**of, **named}


def owned(found: Mapping[str, int], owners: Mapping[int, Iterable[int]], classes: Mapping[int, str]) -> Tuple[Set[str], Dict[str, str]]:
    """(the names whose function is a method of the class they name, {one whose function is another's: why it is refused})."""
    own, refused = set(), {}
    for name, f in found.items():
        of = sorted({classes[t] for t in owners.get(f, ()) if t in classes})
        if name.partition("::")[0] in of:
            own.add(name)
        elif of:
            refused[name] = f"its function is a method of {of[0]}" + (f" and {len(of) - 1} more" if len(of) > 1 else "")
    return own, refused


def callers(d, calls, jumps, f: int) -> Set[Tuple[int, int, int, int, bool]]:
    """The calls of f, and the jumps that end another function with one, as slotcalls.read takes them: (function, slot 0, address, size, whether a jump)."""
    out = {(d.fg.primary(s), 0, s, 5, False) for s in calls.sites(f)}
    for s in jumps.between(f, f):
        h = d.fg.primary(s)
        if h is not None and h != f and any(i.address - d.base == s and mnemonic(i) == "jmp" for blk in (d.flow(h) or {}).values() for i in blk):
            out.add((h, 0, s, 5, True))
    return {c for c in out if c[0] is not None}


def signatures(d, found: Mapping[str, int], jumps) -> Dict[str, Dict]:
    """What is proven of each function's parameters and result, as engine.json has it of a table's function."""
    rows = [{"name": n, "at": n, "parent": None, "children": [], "classdef_children": [],
             "vtable": {"status": "resolved", "rva": "0x0", "slots": [f"{f:#x}"], "destructor": None}} for n, f in found.items()]
    calls = CallSites(d.r, d.fg, own_blocks(d.r))
    by = {n: those for n, f in found.items() if (those := callers(d, calls, jumps, f))}
    data = enginedoc.evidence(d.r, d.fg, rows, by)
    sigs = slotproof.signatures({r["name"]: r for r in rows}, {r["name"]: range(1) for r in rows}, {}, data)
    used = slotproof.with_stack(data["slot_returns"], data["slot_params"]["functions"])
    out = {}
    for n, f in found.items():
        sig = sigs[n, 0]
        out[n] = {"calls": len(by.get(n, ())), **{k: sig[k] for k in SIGNATURE if k != "params"},
                  "params": enginedoc.param_rows(sig, used[f"{f:#x}"]["widths"])}
    return out


def read(d, owners: Mapping[int, Iterable[int]], classes: Mapping[int, str], jumps) -> Dict:
    """`said` in arguments.json. d: a diagnostics.Diagnostics; owners: methods.Methods.owners(); classes: class_names'; jumps: savedwork.tail_jumps'."""
    found, refused = functions(d.holders(SAYS))
    own, others = owned(found, owners, classes)
    kept = {n: f for n, f in found.items() if n not in others}
    sigs = signatures(d, kept, jumps)
    return {"functions": [{"name": n, "function": f"{f:#x}", "own": n in own, **sigs[n]} for n, f in kept.items()], "refused": dict(sorted({**refused, **others}.items()))}


# -- the builds together -----------------------------------------------------------------------------
def _of(cat: Dict) -> Dict:
    return (cat.get("arguments") or {}).get("said") or {"functions": [], "refused": {}}


def _confirmed(cat: Dict, row: Dict) -> Optional[str]:
    """Why the function is known to be a method of the class its name gives, None where nothing shows it."""
    if row["own"]:
        return "own"
    object_ = ((cat.get("savedwork") or {}).get("workers") or {}).get(row["function"], {}).get("0")
    return "saved" if object_ == row["name"].partition("::")[0] else None


def _in_tables(cat: Dict) -> Set[str]:
    """The functions of the engine's tables that engine.json names: they are declared there."""
    return {s["function"] for s in enginedoc.slots_of(cat["engine"]).values() if s.get("name")} if (cat.get("engine") or {}).get("objects") else set()


def together(cats: Mapping[str, Dict]) -> Tuple[Dict[str, Dict], List[str]]:
    """({a name every build gives one function: {"at": {build: the function}, "how": one of CONFIRMED or None for a lead, its signature}}, what one
    build proves of a signature and another contradicts). Without the functions of the engine's own tables."""
    rows = {b: {r["name"]: r for r in _of(c)["functions"]} for b, c in cats.items()}
    out, against = {}, []
    for name in sorted(set.intersection(*map(set, rows.values())) if rows else ()):
        mine = {b: r[name] for b, r in rows.items()}
        if any(mine[b]["function"] in _in_tables(c) for b, c in cats.items()):
            continue
        first, *rest = mine.values()
        sig = dict(first)
        for other in rest:
            sig, why = enginedoc.together(sig, other)
            against += [f"{name}: {x}" for x in why]
        how = {_confirmed(cats[b], r) for b, r in mine.items()}
        out[name] = {"at": {b: r["function"] for b, r in mine.items()}, "how": min(how) if None not in how else None,
                     "calls": sig["calls"], **{k: sig[k] for k in SIGNATURE}}
    return out, against


def alone(cats: Mapping[str, Dict]) -> Dict[str, Tuple[str, str]]:
    """{a name one build gives one function, where no other build has a text of it: (the build, the function)}."""
    rows = {b: {r["name"]: r["function"] for r in _of(c)["functions"]} for b, c in cats.items()}
    known = {b: {*rows[b], *_of(c)["refused"]} for b, c in cats.items()}
    return {n: (b, f) for b, r in rows.items() for n, f in sorted(r.items()) if not any(n in k for x, k in known.items() if x != b)} if len(cats) > 1 else {}


def ids(cats: Mapping[str, Dict]) -> Dict[str, Dict[str, str]]:
    """{build: {the ID of a confirmed function, its name: its address}}."""
    those, _against = together(cats)
    return {b: {n: r["at"][b] for n, r in those.items() if r["how"] is not None} for b in cats}


def methods_of(those: Mapping[str, Dict], cls: str) -> List[Dict]:
    """The confirmed functions of the saved object `cls` whose parameters are known to the last, as emit_cpp.method_call takes them."""
    out = []
    for name, r in those.items():
        if r["how"] == "saved" and name.partition("::")[0] == cls and r["status"] in enginedoc.WHOLE:
            function, types = name.partition("::")[2], types_of(r)
            out.append({"method": function, "status": r["status"], "ret": r["ret"], "at": r["at"], "params": list(zip(types, param_names(function, types)))})
    return out


def compare(a: Dict, b: Dict) -> Dict:
    """Do two builds agree? {"named", "confirmed": how many, "alone": the names of one build only, "differ": the signatures they contradict each other on}."""
    those, against = together({"a": a, "b": b})
    return {"named": len(those), "confirmed": sum(r["how"] is not None for r in those.values()), "alone": sorted(alone({"a": a, "b": b})), "differ": against}


def compare_line(r: Dict) -> str:
    return (f"| Functions the exe's own texts name (roadmap 3.20) | {r['named']} alike, {r['confirmed']} of them shown to be of the class named, "
            f"{len(r['alone'])} on one build only; {len(r['differ'])} signatures differ {'; '.join(r['differ'][:8])} |")


# -- the reports -------------------------------------------------------------------------------------
def report_lines(doc: Optional[Dict]) -> List[str]:
    """The scan report's rows."""
    if not doc:
        return []
    of, why = collections.Counter(r["status"] for r in doc["functions"]), collections.Counter(re.sub(r"^\d+ | of .*", "", w) for w in doc["refused"].values())
    return [f"| Functions the exe's own texts name (roadmap 3.20) | {len(doc['functions'])}: {sum(r['own'] for r in doc['functions'])} known to be the class's; "
            f"signatures {', '.join(f'{k} {v}' for k, v in sorted(of.items()))}; refused {', '.join(f'{v}: {k}' for k, v in sorted(why.items())) or 'none'} |"]


def types_of(r: Dict) -> List[str]:
    """The parameters' types; one not proven is an unsigned number as wide as what is read of it."""
    return [t or UNSIGNED.get(w, "uint64") for _x, t, w in r["params"]]


def spelled(r: Dict) -> str:
    """A signature as a reader takes it: `void* (void*, uint64)`, `...` where more may follow."""
    more = [] if r["status"] in enginedoc.WHOLE else ["..."]
    return f"{r['ret'] or 'not proven'} ({', '.join(types_of(r) + more)})"


def derived_lines(cats: Mapping[str, Dict]) -> List[str]:
    """derived.md's section."""
    those, _against = together(cats)
    if not those:
        return []
    sure = sum(r["how"] is not None for r in those.values())
    builds, only = list(cats), alone(cats)
    out = ["", f"## Functions the exe's own texts name ({sure} confirmed, {len(those) - sure} leads)", "",
           "Each says its own name in a text it loads (roadmap 3.20, sdkgen/said.py). A confirmed one is shown to be a method of that class by something else "
           "too, and has an ID; a LEAD may be the function's caller, with the function written out in place, or the name a thread's or a timer's. The parameters are "
           "those after the object.", "",
           "| Function | " + " | ".join(builds) + " | Status | Result and parameters |", "| --- |" + " --- |" * (len(builds) + 2)]
    out += [f"| {n} | {' | '.join(r['at'][b] for b in builds)} | {'MEASURED' if r['how'] else 'LEAD'} | {spelled(r)} |" for n, r in those.items()]
    return out + ["", f"Named by one build's texts only ({len(only)}), LEADS all:", ""] + [f"- {n}: {b} {f}" for n, (b, f) in sorted(only.items())]
