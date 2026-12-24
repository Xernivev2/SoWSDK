# SPDX-License-Identifier: MIT
"""Which parameters and results of the classes' functions are records of the game's database, and of which type (roadmap 3.21).

A record is handed on by an address that says no type. Of a parameter two things in the code do:
- READ: the function, or one it hands the parameter to, hands it to a getter of a type's settings (getters.py), or to the game's own search for
  a setting (propnames.py's `lookup`), which says no more than that it is a record;
- LOOKED UP: the Lua method whose handler calls the function looks its argument up in a category of the database, whose records are of a known
  type (categories.py).
What it is read as says what the function needs, and so what it is declared to take: the lowest of those types. What is looked up says it where
nothing reads it, by the type all of the categories' records are or derive from. PREMISE: a parameter has one type in C++; where the types lie on
no one line, or a category's is not known, it is a record of no known type (`db::Record*`).

Of a result: the function returns a record of one category, or what one setting leads to (categories.py's `gives`), whatever way it takes; or it
returns a member that leads to a record of a known type (recordtypes.py).

A parameter nothing names (`pArg1`) is called by the exe's own name for its records' type (`pBuff`), where no other of the function's is.
"""

from __future__ import annotations

import collections
import re
from types import MappingProxyType
from typing import Callable, Dict, Iterable, List, Mapping, NamedTuple, Optional, Set, Tuple

from . import recordtypes
from .categories import ANY, GIVEN
from .hierarchy import view
from .objwalk import PARAMS, SETTING, ObjWalks, Reach
from .signatures import implementations, prefix

UNTYPED = ("db::Record*", "void*", "uint64")    # what a parameter that is a record is declared as while nothing says its type
LUA = "Lua "                                    # ... begins the name of a Lua method where the builds are compared
MOST = 3                                        # categories a comment names
Call = Tuple[str, object]                       # ("0x12", None): a function; ("Quest:Fail", 5): the slot 5 a Lua method calls


def read(walks: ObjWalks, fns: Iterable[int], takes: Mapping[int, str], search: Optional[int]) -> Dict[int, Dict[int, Dict[str, int]]]:
    """{a function: {the number of a parameter: {a type whose getter it is handed to: the getter, "": the search, where it is handed to that}}}."""
    reach, out = Reach(walks, lambda cls, _guards: cls), {}
    for f in sorted(set(fns)):
        got = reach.read(f, ANY, lambda _cls: 1 << 40, GIVEN).handed
        for i in range(len(PARAMS)):
            by: Dict[str, int] = {}
            for t, j in sorted(got.get((ANY, (8 * i,)), ())):
                if not j and (t in takes or t == search):
                    by.setdefault(takes.get(t, ""), t)
            if by:
                out.setdefault(f, {})[i] = by
    return out


def rows(params: Mapping[int, Mapping[int, Mapping[str, int]]], gives: Mapping[int, Tuple[str, str, int]]) -> Dict:
    """arguments.json's "records": {"params": {a function: {a parameter's number: {a type, "" where only the search reads it: the getter}}}, "returns":
    {a function: the category, or the setting, whose record it returns}}."""
    return {"params": {f"{f:#x}": {str(i): {t: f"{g:#x}" for t, g in sorted(by.items())} for i, by in sorted(of.items())} for f, of in sorted(params.items())},
            "returns": {f"{f:#x}": what for f, (what, _reg, _w) in sorted(gives.items())}}


def _as_it_came(p: Mapping) -> bool:
    """Is what a handler hands on, or stores, the argument itself: not converted, not what a call made of it (`through`), not where it lies?"""
    return not (p.get("conv") or p.get("through") or p.get("by_reference"))


def looked_up(bindings: Iterable[Mapping]) -> Dict[Call, Dict[int, Set[Optional[str]]]]:
    """{a call Lua methods make: {a parameter's number: the categories their arguments are looked up in, None for one not known}}."""
    out: Dict[Call, Dict[int, Set[Optional[str]]]] = collections.defaultdict(lambda: collections.defaultdict(set))
    for b in bindings:
        for f in b.get("flows") or ():
            to = f["target"]
            call = (to["function"], None) if to["kind"] == "call" else (f"{b['class']}:{b['member']}", to["slot"]) if to["kind"] == "slot" else None
            for p in f["params"] if call else ():
                fetch = b["args"][str(p["arg"])].get("fetch") or {}
                if "category" in fetch and _as_it_came(p):
                    out[call][p["position"] - 1].add(fetch["category"])
    return {c: dict(of) for c, of in out.items()}


def tells(rows: Iterable[Mapping], bindings: Iterable[Mapping], classes: Iterable[Mapping], held: Mapping[str, str]) -> Dict[int, Tuple]:
    """{a function Lua methods call: what its parameters are there (objwalk.Reach.read's `tell`), a record of the one category every such method looks its argument
    up in, None for any other}: so what a method stores of one is a record of that category. rows: arguments.json's; bindings, classes: bindings.json's and classes.json's; held: {a category: the global that holds it},
    which is what the arguments say until `categories.name`. PREMISE: other code hands it records of the same type (the parameter has one in C++)."""
    of, line, own = {g: c for c, g in held.items()}, view({c["name"]: c for c in classes}), {f"{b['class']}:{b['member']}": b["self_class"] for b in bindings}
    at: Dict[int, Dict[int, Set[Optional[str]]]] = collections.defaultdict(lambda: collections.defaultdict(set))
    for (to, slot), params in looked_up(rows).items():
        for f in [to] if slot is None else implementations(line, own[to], slot) if own[to] in line else ():
            for i, those in params.items():
                at[int(f, 16)][i] |= {of.get(c, c if c in held else None) for c in those}
    return {f: tuple((SETTING, f"[{min(those)}]", 8) if len(those := params.get(i, ())) == 1 and None not in those else None for i in range(len(PARAMS))) + (None,) * 4
            for f, params in at.items()}


class Shown(NamedTuple):
    """What is known of a parameter or a result. type: a record type's key, None where none is shown; categories: those its record is looked up in."""
    type: Optional[str]
    how: str
    categories: Tuple[str, ...] = ()


class Records:
    """What each build's code says of its functions' parameters and results, put together. docs: {build: arguments.json}; of: categories.types_of's; types: a
    recordtypes.Types; settings: setnames.declared's with categories.as_settings'."""

    def __init__(self, docs: Mapping[str, Mapping], of: Mapping[str, Mapping], types: recordtypes.Types, settings: Mapping[str, Mapping]):
        self.of, self.types, self.settings = of, types, settings
        self.said = {b: d.get("records") or {"params": {}, "returns": {}} for b, d in docs.items()}
        self.looked = {b: looked_up(d["bindings"]) for b, d in docs.items()}

    def _type(self, keys: Set[str]) -> Optional[str]:
        """The lowest of the types, the one all of them derive from where they lie on several lines, None where there is none."""
        return self.types.lowest(keys) or self.types.shared(keys)

    def parameter(self, at: Mapping[str, Iterable[str]], calls: Mapping[str, Iterable[Call]], i: int) -> Optional[Shown]:
        """What is known of parameter `i` (0 in rcx) of the functions `at` each build, any of which one call may reach, as the Lua methods' `calls` make
        it; None where one build does not show that it is a record."""
        read = {b: [self.said[b]["params"].get(f, {}).get(str(i), {}) for f in fs] for b, fs in at.items()}
        asked = {b: {c for x in calls.get(b, ()) for c in self.looked[b].get(x, {}).get(i, ())} for b in at}
        if not all(any(read[b]) or asked[b] for b in at):
            return None
        those = set().union(*asked.values())
        found = tuple(sorted(c for c in those if c is not None))
        needs = {b: {t: g for by in read[b] for t, g in by.items() if t} for b in at}
        if all(needs.values()):
            low = self._type({t for by in needs.values() for t in by})
            where = ", ".join(f"{b.split('-')[0]} {min(by.values(), key=lambda g: int(g, 16))}" for b, by in needs.items())
            return Shown(low, f"getters of its settings are handed it ({where})", found)
        kinds = {self.of[c]["type"] if c in self.of else None for c in those}
        if those and None not in kinds:
            return Shown(self.types.shared(kinds), "Lua looks it up in a category of the database", found)
        return Shown(None, "Lua looks it up in the database" if those else "the game's search for a setting is handed it", found)

    def result(self, at: Mapping[str, Iterable[str]]) -> Optional[Shown]:
        """What is known of what the functions `at` each build return; None where one of them returns no record, or one the walk does not know."""
        those = {self.said[b]["returns"].get(f) for b, fs in at.items() for f in fs}
        if not those or None in those:
            return None
        kinds = {recordtypes.leads(self.settings.get(what) or {}, self.types) for what in those}
        return Shown(None if None in kinds else self.types.shared(kinds), f"it returns {' or '.join(sorted(map(recordtypes.stored, those)))}",
                     tuple(sorted(w[1:-1] for w in those if w.startswith("["))))

    def signature(self, sig: Mapping, at: Mapping[str, Iterable[str]], calls: Mapping[str, Iterable[Call]], first: int, member: Optional[Mapping] = None) -> Dict:
        """The signature with its records' types, and "records": [what is known of each]. first: the number of its first parameter (1 behind `this`); member: recordtypes.mark's row
        of the member the function returns."""
        params, said, reads = [], [], list(sig.get("reads", ()))
        for i, (t, n) in enumerate(sig["params"], first):
            got = self.parameter(at, calls, i) if t in UNTYPED else None
            if got is not None:
                new = self._pointer(got.type)
                t, n = new, prefix(new) + n[len(prefix(t)):]
                reads[i - first:i - first + 1] = [(x, new, k) for x, _t, k in reads[i - first:i - first + 1]]
                said.append((n, got))
            params.append((t, n))
        ret = sig["ret"]
        if ret in UNTYPED[:2]:
            got = Shown(member["type"], member["how"]) if member is not None else self.result(at)
            if got is not None:
                ret = self._pointer(got.type)
                said.append(("result", got))
        params, said = by_type(params, said)
        return {**sig, "params": params, "ret": ret, "records": said, **({"reads": reads} if reads else {})} if said else dict(sig)

    def functions(self, rows: Mapping[str, List[Dict]], at: Mapping[str, Mapping[str, str]], first: int, held: Mapping[str, Mapping] = MappingProxyType({})) -> Dict[str, List[Dict]]:
        """emit_cpp's functions of each class, every one with what is known of its records. at: {build: {a function's name: its address}}; held: `returned`'s."""
        def of(f: Mapping) -> Dict:
            there = {b: [by[f["name"]]] for b, by in at.items() if f["name"] in by}
            return self.signature(f, there, {b: [(x, None) for x in fs] for b, fs in there.items()}, first, held.get(f["name"]))
        return {c: [of(f) for f in fs] for c, fs in rows.items()}

    def method(self, f: Mapping) -> Dict:
        """A method with its address on each build ("at")."""
        there = {b: [x] for b, x in f["at"].items()}
        return self.signature(f, there, {b: [(x, None) for x in fs] for b, fs in there.items()}, 1)

    def slots(self, sigs: Mapping[Tuple[str, int], Dict], classes: Mapping[str, Mapping]) -> Dict[Tuple[str, int], Dict]:
        """The signatures of the slots, named or not. classes: each build's."""
        def of(k: Tuple[str, int], g: Dict) -> Dict:
            same = g.get("same_as") or ()
            there = {b: sorted({f for c, i in (k, *same) for f in implementations(cs, c, i)}) for b, cs in classes.items()}
            return self.signature(g, there, {b: [(e, k[1]) for e in g.get("evidence") or ()] for b in classes}, 1)
        return {k: of(k, g) for k, g in sigs.items()}

    def _pointer(self, key: Optional[str]) -> str:
        return f"db::{self.types.struct[key] if key else recordtypes.ANY}*"


def returned(rows: Mapping[str, Iterable[Mapping]], held: Mapping[Tuple[str, int], Mapping], objects: Mapping[str, Mapping],
             owner: Callable[[str, int], Optional[str]]) -> Dict[str, Mapping]:
    """{a method that returns a member of its object, or of what one leads on to: what is known of the record there}. rows: emit_cpp's functions of each class; held:
    recordtypes.mark's rows; objects: pointed.together's; owner: facts.Layout.owner_of."""
    leads, out = {at: (o["is"], n) for n, o in objects.items() for at in o["pointers"]}, {}
    for f in (f for fs in rows.values() for f in fs):
        path, at, on = [int(x, 16) for x in (f.get("path") or {}).get("offsets") or ()], None, (f["class"], None)
        for off in path:
            cls, name = on
            at = (owner(cls, off) if cls else name, off)
            if at not in held and cls and name:
                at = name, off                          # what is known of it only through this pointer
            on = leads.get(at, (None, None))
        if at in held:
            out[f["name"]] = held[at]
    return out


def by_type(params: List[Tuple[str, str]], said: List[Tuple[str, Shown]]) -> Tuple[List[Tuple[str, str]], List[Tuple[str, Shown]]]:
    """The parameters and what is known of them, those no Lua method names called by their records' type where that leaves no two of one name."""
    own = {n: "p" + re.sub(r"[\W_]", "", got.type.rpartition("/")[2]) for n, got in said if got.type and re.fullmatch(r"pArg\d+", n)}
    taken = collections.Counter([*own.values(), *(n for _t, n in params)])
    own = {n: new for n, new in own.items() if taken[new] == 1}
    return [(t, own.get(n, n)) for t, n in params], [(own.get(n, n), got) for n, got in said]


def note(sig: Mapping) -> str:
    """For the comment beside a function: `; pQuest: of Quest/Quests`, the categories a mod finds such a record in."""
    return "".join(f"; {n}: of {', '.join(got.categories[:MOST])}" + (f" and {len(got.categories) - MOST} more" if len(got.categories) > MOST else "")
                   for n, got in sig.get("records", ()) if got.categories)


def types_in(sigs: Iterable[Mapping]) -> List[str]:
    """Every type the signatures name."""
    return [t for g in sigs for t in [g["ret"] or "", *(p for p, _n in g["params"])]]


def held(binding: Mapping, method: Optional[Mapping]) -> Dict[int, List[str]]:
    """{an offset in its own object where a Lua method keeps a record: the categories it looks it up in}: it, or the engine's `method` it calls, stores there
    an argument it looked up, or gives back as a record what lies there. method: functions.py's row."""
    out: Dict[int, List[str]] = {}
    looked = {int(k): a["fetch"]["category"] for k, a in binding["args"].items() if "category" in (a.get("fetch") or {})}
    for f in binding.get("flows") or ():
        if f["target"]["kind"] == "field" and f["target"]["owner"] == "self":
            for p in f["params"]:
                if p["arg"] in looked and _as_it_came(p) and p["width"] == 8:
                    out.setdefault(int(f["target"]["offset"], 16), []).append(looked[p["arg"]] or "")
    for k, paths in ((method or {}).get("stored") or {}).items():
        for path in paths:
            if int(k) in looked and len(path["offsets"]) == 1:
                out.setdefault(int(path["offsets"][0], 16), []).append(looked[int(k)] or "")
    for x in (p.get("value") or {} for r in binding.get("results") or () for p in r["pushes"] if p.get("form") == "record"):
        path = ((method or {}).get("path") or {}).get("offsets") or []
        if x.get("from") == "field" and x["field"]["kind"] == "field" and x["field"]["owner"] == "self" and not x["conv"]:
            out.setdefault(int(x["field"]["offset"], 16), [])
        elif x.get("from") == "call" and x["call"].get("function") == (method or {}).get("function") and len(path) == 1:
            out.setdefault(int(path[0], 16), [])
    return out


def members(members: Mapping[str, Iterable], bindings: Iterable[Mapping], functions: Iterable[Mapping], properties: Iterable[Mapping]) -> int:
    """Give each member a rule names, a number or a pointer of no type yet, the type and the name of a pointer to a record where the accessors that name it keep one
    there (`held`), or its class's reader looks one up by what the property that names it says. Returns how many."""
    of = {e: f for f in functions for e in f["evidence"]}
    keeps = {f"lua:{b['class']}.{b['member']}": held(b, of.get(f"{b['class']}:{b['member']}")) for b in bindings}
    named = {f"prop:{r['class']}.{r['property']}": int(r["offset"], 16) for r in properties if r["type"] == "record"}
    n = 0
    for those in members.values():
        for m in those:
            found = [keeps[p][m.offset] for p in m.proof if m.offset in keeps.get(p, ())]
            if m.type in ("uint64", "ptr") and (found or any(named.get(p) == m.offset for p in m.proof)):
                m.type, m.cpp_type, m.name = f"record:{recordtypes.ANY}", f"db::{recordtypes.ANY}*", "m_p" + m.name[3:]
                where = sorted({c for one in found for c in one if c})
                m.evidence = m.evidence.rstrip() + (f"{recordtypes.ALONE[:-1]}, which Lua looks up in {' and '.join(where)}." if where else recordtypes.ALONE)
                n += 1
    return n


def report(functions: Iterable[Tuple[str, Mapping]], of: Mapping[str, Mapping], names: int, against: Iterable[str]) -> List[str]:
    """derived.md's section. functions: (what one is called, its signature); of, against: categories.types_of's, of `names` categories."""
    lines = [f"| {f} | {n} | {got.type or 'not known'} | {got.how} | {', '.join(got.categories)} |" for f, sig in sorted(functions, key=lambda r: r[0])
             for n, got in sig.get("records", ())]
    if not lines:
        return []
    typed = sum("| not known |" not in x for x in lines)
    return ["", f"## Parameters and results that are records of the database ({len(lines)}, {typed} of them of a known type)", "",
            "The function hands the parameter to getters of a record type, or the Lua method that calls it looks its argument up in a category of the database "
            f"(roadmap 3.21, sdkgen/recordparams.py). The records of {len(of)} of the {names} categories are of a known type (sdkgen/categories.py): the one the "
            "category's name is the path of, or whose getters the game hands them to.", "",
            "| Function | Parameter | Type | Shown by | Categories Lua looks it up in |", "| --- | --- | --- | --- | --- |", *lines, "",
            "Categories whose name and getters say two types: " + ("; ".join(against) or "none") + "."]


# -- the builds together -----------------------------------------------------------------------------
def _named(cat: Mapping) -> Dict[str, str]:
    """{what both builds call a function, by its name or a class's slot: its address}, of those whose parameters are read."""
    a = cat["arguments"]
    out = {f["name"]: f["function"] for key in ("functions", "statics") for f in a["functions"].get(key, ())}
    for c in cat["classes"]:
        if c["vtable"]["status"] == "resolved":
            out.update({f"{c['name']} slot {i:#x}": f for i, f in enumerate(c["vtable"]["slots"])})
    return out


def compare(a: Mapping, b: Mapping) -> Dict:
    """Do two builds agree? {"parameters", "typed": how many of the functions both have by one name, "looked": of the Lua methods' arguments, "differ": where they do not}."""
    names, each = [_named(c) for c in (a, b)], []
    for cat, by in zip((a, b), names):
        params = cat["arguments"]["records"]["params"]
        rows = {(n, i): sorted(t for t in of if t) for n, f in by.items() for i, of in params.get(f, {}).items()}
        rows.update({(f"{LUA}{r['class']}:{r['member']}", k): x["fetch"]["category"] for r in cat["arguments"]["bindings"] for k, x in r["args"].items()
                     if "category" in (x.get("fetch") or {})})
        each.append(rows)
    one, other = each
    both = {k for k in one.keys() | other.keys() if k[0].startswith(LUA) or all(k[0] in by for by in names)}
    read = [v for k, v in one.items() if k in both and isinstance(v, list)]
    return {"parameters": len(read), "typed": sum(map(bool, read)), "looked": sum(not isinstance(v, list) for v in one.values()),
            "differ": sorted(f"{n} {i}" for n, i in both if one.get((n, i)) != other.get((n, i)))}


def compare_line(r: Mapping) -> str:
    return (f"| Parameters that are records (roadmap 3.21) | {r['parameters']} read alike, {r['typed']} of them by getters of a type; {r['looked']} arguments of the Lua "
            f"methods looked up in one category; {len(r['differ'])} differ {'; '.join(r['differ'][:8])} |")
