# SPDX-License-Identifier: MIT
"""Stable IDs for the engine's addresses (roadmap 2.1), from data/<build>/ alone.

An ID is a name, never an address, so a mod built against one build finds the same thing on
another: `ClassDef:NPC` (the class's ClassDef record), `Ctor:NPC` and `Dtor:NPC` (the functions
the record names), `VTable:NPC` (the class's table, read from its constructor or recovered from
its descendants'), and `NPC::GetFollowers` for a non-virtual method item 1.7 names. A class outside the
ClassDef line that the exe's own texts name (item 3.12) has `Ctor:` and `VTable:` alike, and a
singleton `Global:CAvianMgr`, the pointer that holds its one object; `Global:GameDatabase` is the pointer
to the game's loaded database (item 3.15), `Global:Engine` the pointer to its engine (item 3.19). `Saved:FactionMgr` is the pointer the way to an object the game saves
begins at (item 3.16). `Lua:Load` and the rest are the functions that run Lua in the game, `Lua:Game` the pointer the way to its Lua state
begins at (item 3.22). A function the exe's own texts name, shown to be a method of the class they say (item 3.20), has
its name: `FactionMgr::EquipFortUpgrade`. Each build's
IDs map to its RVAs in `data/<build>/addresses.json`.

PAIRING: the builds are paired by ID, never by address. A method's ID pairs only where both builds
name it from the same Lua handlers (its evidence); a class's IDs pair by the class's name, which
the ClassDef records carry. An ID one build lacks is reported, not invented: GOG's compiler may
inline a function Steam keeps.

CHECKS (tests/test_addresses.py, against each exe): every function's ID (a method, a constructor,
a destructor) starts a function (functions.starts_function: a `.pdata` row's primary entry, or a
leaf no row holds); every table's slot 0 is a function's start; every ClassDef record's first
field points at the class's own name; every pointer (`Global:`, `Saved:`, `Lua:Game`) lies in the image, outside its code.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Set, Tuple

from . import luadoc, said
from .functions import starts_function

KINDS = ("ClassDef", "Ctor", "Dtor", "Global", "Lua", "Saved", "VTable")      # a class's IDs: `Kind:Class`


def class_ids(classes: List[Dict]) -> Dict[str, str]:
    """`Kind:Class` -> RVA for every class whose record, constructor, destructor or table the build
    knows (an abstract record names no constructor, and 7 abstract classes have no table)."""
    out: Dict[str, str] = {}
    for c in classes:
        n = c["name"]
        vt = c.get("vtable") or {}
        for kind, rva in (("ClassDef", c.get("record_rva")), ("Ctor", c.get("ctor_rva")),
                          ("Dtor", c.get("dtor_rva")), ("VTable", vt.get("rva"))):
            if rva:
                out[f"{kind}:{n}"] = rva
    return out


def named_ids(diagnostics: Optional[Dict]) -> Dict[str, str]:
    """`Kind:Class` -> RVA for the classes the exe's own texts name (item 3.12): a constructor's text
    gives the constructor and the table, a singleton's its global too."""
    out: Dict[str, str] = {}
    for key in ("classes", "singletons"):
        for r in (diagnostics or {}).get(key, []):
            for kind, rva in (("Ctor", r["constructor"]), ("VTable", r["table"]), ("Global", r.get("global"))):
                if rva:
                    out[f"{kind}:{r['class']}"] = rva
    return out


def method_ids(functions: Optional[Dict]) -> Dict[str, Tuple[str, Tuple[str, ...]]]:
    """`Class::Method` -> (RVA, the Lua handlers that name it) for item 1.7's functions and the free
    functions static script functions name (item 3.10: `System::GetPlayer`)."""
    functions = functions or {}
    return {f["name"]: (f["function"], tuple(f["evidence"]))
            for f in functions.get("functions", []) + functions.get("statics", [])}


def free_functions(cat: Dict) -> Set[str]:
    """The IDs of the free functions static script functions name (item 3.10): `System::GetPlayer`
    is spelled as a method's ID is, so the counts tell them apart by this list."""
    return {f["name"] for f in (((cat.get("arguments") or {}).get("functions") or {}).get("statics") or [])}


def id_kinds(ids, free: Set[str]) -> Dict[str, int]:
    """How many of `ids` are of each kind: a class's (ClassDef:, Ctor:, Dtor:, Global:, VTable:), the Lua's, a saved object's, a method's
    and a free function's."""
    return {k: sum(1 for i in ids if i.startswith(k + ":")) for k in KINDS} \
        | {"methods": sum(1 for i in ids if "::" in i and i not in free),
           "free functions": sum(1 for i in ids if i in free)}


def address_ids(cat: Dict) -> Dict[str, str]:
    """Every ID one build derives, sorted, to its RVA."""
    out = named_ids((cat.get("arguments") or {}).get("diagnostics"))
    out.update(class_ids(cat["classes"]))
    out.update({k: v[0] for k, v in method_ids((cat.get("arguments") or {}).get("functions")).items()})
    if "database" in cat:
        out["Global:GameDatabase"] = cat["database"]["database"]
    if (cat.get("engine") or {}).get("root"):
        out["Global:Engine"] = cat["engine"]["root"]
    out.update(luadoc.ids(cat["lua"]) if cat.get("lua") else {})
    out.update({f"Saved:{o['name']}": o["ways"][0]["global"] for o in cat.get("saved", {}).get("objects", []) if o["ways"]})
    return dict(sorted(out.items()))


def of_builds(cats: Dict[str, Dict]) -> Dict[str, Dict[str, str]]:
    """{build: its IDs}, those of the functions the texts name included, which take every build to say (said.together)."""
    named = said.ids(cats)
    return {b: dict(sorted({**named[b], **address_ids(c)}.items())) for b, c in cats.items()}


def pair_ids(a: Dict, b: Dict) -> Dict:
    """The IDs both builds derive alike, and those only one does: a class's IDs by name, a method's
    by name and the handlers that name it (a name the builds give from other handlers is no pair,
    nor one that is a method on one build and a free function on the other)."""
    ia, ib = of_builds({"a": a, "b": b}).values()
    ma = method_ids((a.get("arguments") or {}).get("functions"))
    mb = method_ids((b.get("arguments") or {}).get("functions"))
    fa, fb = free_functions(a), free_functions(b)
    both, only_a, only_b, unlike = [], [], [], []
    for i in sorted(set(ia) | set(ib)):
        if i not in ib:
            only_a.append(i)
        elif i not in ia:
            only_b.append(i)
        elif i in ma and ma[i][1] != mb.get(i, (None, None))[1]:
            unlike.append(i)                            # named from other handlers on each build
        elif (i in fa) != (i in fb):
            unlike.append(i)                            # a method on one build, a free function on the other
        else:
            both.append(i)
    return {"both": len(both), "only_a": only_a, "only_b": only_b, "unlike": unlike,
            "kinds": id_kinds(both, fa | fb)}


def agrees(r: Dict) -> bool:
    """The builds agree on their IDs (pair_ids' result): no class ID only one derives (both read the
    same classes) and no method named from other handlers. A method only one build names is
    reported, not a disagreement: a compiler may inline it on one build."""
    return not r["unlike"] and not [i for i in r["only_a"] + r["only_b"] if "::" not in i]


def addresses_json(cat: Dict, ids: Dict[str, str], generator: str) -> Dict:
    """data/<build>/addresses.json: the build (its exe's identity) and its IDs' RVAs, by kind."""
    return {"generator": generator, "build": cat["build"], "counts": id_kinds(ids, free_functions(cat)), "ids": ids}


def compare_lines(r: Dict, a: str, b: str) -> List[str]:
    """The cross-build report's rows on the IDs (roadmap 2.1)."""
    k = r["kinds"]
    return [f"| Address IDs both builds derive alike (roadmap 2.1) | {r['both']}: "
            + ", ".join(f"{n} {k[n]}" for n in (*KINDS, "methods", "free functions")) + " |",
            f"| IDs only {a} derives | {len(r['only_a'])} {', '.join(r['only_a'][:8])} |",
            f"| IDs only {b} derives | {len(r['only_b'])} {', '.join(r['only_b'][:8])} |",
            f"| Method IDs the builds name from other handlers | {len(r['unlike'])} {', '.join(r['unlike'][:8])} |"]


def check(ids: Dict[str, str], pe, block: Callable[[int], list]) -> List[str]:
    """What is wrong with a build's IDs against its exe (`pe`, `block` a block reader): a method,
    constructor or destructor that starts no function, a table whose slot 0 starts none, a
    ClassDef record whose first field does not point at the class's name, a singleton's pointer in
    code or outside the image. Empty when all hold."""
    out: List[str] = []

    def pointee(rva: int) -> Optional[int]:
        return pe.va_to_rva(int.from_bytes(pe.read(rva, 8), "little"))
    for i, text in ids.items():
        rva = int(text, 16)
        kind, _, name = i.partition(":")
        if "::" in i or kind in ("Ctor", "Dtor") or kind == "Lua" and name not in ("Game", "Handle"):
            why = "it lies outside the code" if not pe.is_exec(rva) else \
                starts_function(rva, pe.function_of, block, pe.image_base)
            if why:
                out.append(f"{i}: {why}")
        elif kind == "VTable" or i == "Lua:Handle":
            slot0 = pointee(rva)
            why = "it points outside the code" if slot0 is None or not pe.is_exec(slot0) else \
                starts_function(slot0, pe.function_of, block, pe.image_base)
            if why:
                out.append(f"{i}: slot 0: {why}")
        elif kind in ("Global", "Lua", "Saved"):
            if pe.section_of(rva) is None or pe.is_exec(rva):
                out.append(f"{i}: it lies in no data section")
        elif kind == "ClassDef":
            at = pointee(rva)
            if at is None or pe.cstr(at) != name:
                out.append(f"{i}: its first field does not point at the name {name}")
    return out
