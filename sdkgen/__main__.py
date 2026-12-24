# SPDX-License-Identifier: MIT
"""sdkgen command line.

    python -m sdkgen scan [--exe PATH [--build NAME] [--allow-unknown]]
    python -m sdkgen compare
    python -m sdkgen headers [--primary steam-1.21]
    python -m sdkgen check
    python -m sdkgen all

`scan` without --exe reads every build listed in local.json. Each exe is
identified by its SHA-256 first; an unknown file is refused unless
--allow-unknown and --build are both given.
"""

from __future__ import annotations

import argparse
import collections
import glob
import itertools
import json
import os
import sys
from typing import Dict, List, Optional, Tuple

from . import __version__, addresses, arrays, categories, database, derive, diagnostics, emit_cast, emit_db, emit_engine, emit_enums, emit_ids, emit_lua, emit_named, emit_saved, engineptrs, fields, \
    fills, growing, inheritance, lists, luameta, pointed, pointees, propnames, recordparams, recordtypes, references, said, savedptrs, savedwork, setnames, signatures, slotproof
from .abstract import has_table
from .hierarchy import view
from .builds import KNOWN, REPO_ROOT, identify, local_paths
from .catalog import compare, compare_md, scan_build, write_catalog
from .cppcheck import check_umbrella
from .emit_cpp import BANNER, _users, _w, emit, plan_slots
from .facts import (COMMENT_ONLY, Layout, Member, add_method_reach, add_slot_reach, binding_index, check as check_facts,
                    check_slots, load as load_facts)
from .functions import held_back
from .guard import checked_output

DATA = os.path.join(REPO_ROOT, "data")
INCLUDE = os.path.join(REPO_ROOT, "include")
SCRIPTS = os.path.join(REPO_ROOT, "lua", "library")      # what the game gives its Lua, for a script's editor
FACTS = os.path.join(REPO_ROOT, "facts", "members.json")
SLOT_FACTS = os.path.join(REPO_ROOT, "facts", "slots.json")


def _catalogs() -> Dict[str, Dict]:
    out = {}
    for p in sorted(glob.glob(os.path.join(DATA, "*", "classes.json"))):
        with open(p, encoding="utf-8") as f:
            cat = json.load(f)
        bp = os.path.join(os.path.dirname(p), "bindings.json")
        if os.path.isfile(bp):
            with open(bp, encoding="utf-8") as f:
                cat["bindings"] = json.load(f)["bindings"]
        hp = os.path.join(os.path.dirname(p), "lua_helpers.json")
        if os.path.isfile(hp):
            with open(hp, encoding="utf-8") as f:
                cat["lua_helpers"] = json.load(f)
        ap = os.path.join(os.path.dirname(p), "arguments.json")
        if os.path.isfile(ap):
            with open(ap, encoding="utf-8") as f:
                cat["arguments"] = json.load(f)
        fp = os.path.join(os.path.dirname(p), "fields.json")
        if os.path.isfile(fp):
            with open(fp, encoding="utf-8") as f:
                cat["fields"] = json.load(f)
        op = os.path.join(os.path.dirname(p), "pointers.json")
        if os.path.isfile(op):
            with open(op, encoding="utf-8") as f:
                cat["pointers"] = json.load(f)
        dp = os.path.join(os.path.dirname(p), "schemas.json")
        if os.path.isfile(dp):
            with open(dp, encoding="utf-8") as f:
                cat["schemas"] = json.load(f)
        bp = os.path.join(os.path.dirname(p), "database.json")
        if os.path.isfile(bp):
            with open(bp, encoding="utf-8") as f:
                cat["database"] = json.load(f)
        sp = os.path.join(os.path.dirname(p), "saved.json")
        if os.path.isfile(sp):
            with open(sp, encoding="utf-8") as f:
                cat["saved"] = json.load(f)
        wp = os.path.join(os.path.dirname(p), "savedwork.json")
        if os.path.isfile(wp):
            with open(wp, encoding="utf-8") as f:
                cat["savedwork"] = json.load(f)
        ep = os.path.join(os.path.dirname(p), "engine.json")
        if os.path.isfile(ep):
            with open(ep, encoding="utf-8") as f:
                cat["engine"] = json.load(f)
        lp = os.path.join(os.path.dirname(p), "lua.json")
        if os.path.isfile(lp):
            with open(lp, encoding="utf-8") as f:
                cat["lua"] = json.load(f)
        out[cat["build"]["name"]] = cat
    return out


def cmd_scan(args) -> int:
    jobs: List[tuple] = []
    if args.exe:
        found = identify(args.exe)
        if found is None:
            if not (args.allow_unknown and args.build):
                print(f"refused: {args.exe} is not a known build (pass --allow-unknown --build NAME)")
                return 2
            found = args.build
        elif args.build and args.build != found:
            print(f"refused: {args.exe} is {found}, not {args.build}")
            return 2
        jobs.append((found, args.exe))
    else:
        paths = local_paths()
        if not paths:
            print("no exe given and no local.json; see README.md")
            return 2
        for build, exe in paths.items():
            if not os.path.isfile(exe):
                print(f"skip {build}: {exe} not found")
                continue
            got = identify(exe)
            if got != build:
                print(f"refused: local.json says {exe} is {build}, its content says {got}")
                return 2
            jobs.append((build, exe))
    for build, exe in jobs:
        cat = scan_build(build, exe)
        j, r = write_catalog(DATA, cat)
        s = cat["stats"]
        print(f"{build}: {s['classes']} classes ({s['abstract']} abstract), vtables {s['vtables']} -> {j}")
    return 0


def cmd_compare(_args) -> int:
    cats = _catalogs()
    ok = True
    for a, b in itertools.combinations(sorted(cats), 2):
        r = compare(cats[a], cats[b])
        r["inheritance"] = inheritance_differ(cats, a, b)
        r["agree"] = r["agree"] and not r["inheritance"]["differ"]
        if cats[a].get("arguments") and cats[b].get("arguments"):
            r["signatures"] = signatures_differ(cats, a, b)
            r["agree"] = r["agree"] and not r["signatures"]["differ"]
            r["unnamed"] = unnamed_differ(cats, a, b)
            r["agree"] = r["agree"] and not r["unnamed"]["differ"]
        r["addresses"] = addresses.pair_ids(cats[a], cats[b])          # roadmap 2.1: paired by ID
        r["agree"] = r["agree"] and addresses.agrees(r["addresses"])
        path = checked_output(os.path.join(DATA, f"compare_{a}_vs_{b}.md"))
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(compare_md(r))
        n_bad = sum(len(v) for v in r["mismatches"].values())
        print(f"{a} vs {b}: {'AGREE' if r['agree'] else 'DISAGREE'} "
              f"({r['both']} classes, {r['slot_pairs']} slot counts, {n_bad} mismatches) -> {path}")
        ok &= r["agree"]
    return 0 if ok else 1


def _slot_totals(primary: Dict, others: List[Dict]) -> Dict[str, Optional[int]]:
    """Slot count per class: the primary's, else one every other build agrees on."""
    out: Dict[str, Optional[int]] = {}
    other_maps = [{c["name"]: c["vtable"]["slot_count"] for c in o["classes"]} for o in others]
    for c in primary["classes"]:
        n = c["vtable"]["slot_count"]
        if n is None:
            vals = {m.get(c["name"]) for m in other_maps} - {None}
            n = vals.pop() if len(vals) == 1 else None
        out[c["name"]] = n
    return out


def _merge(curated: Dict[str, List], derived: Dict[str, List]) -> Tuple[Dict[str, List], List[str]]:
    """Curated members win; a derived member that overlaps or renames one is dropped."""
    out: Dict[str, List] = {k: list(v) for k, v in curated.items()}
    dropped: List[str] = []
    for cls, ms in derived.items():
        have = out.setdefault(cls, [])
        for m in sorted(ms, key=lambda x: x.offset):
            clash = next((h for h in have if h.offset < m.end and m.offset < h.end), None)
            same = next((h for h in have if h.name == m.name), None)
            if clash or same:
                dropped.append(f"{cls}.{m.name} +0x{m.offset:X}: "
                               f"{'overlaps ' + clash.name if clash else 'name used by a curated member'}")
                continue
            have.append(m)
        have.sort(key=lambda x: x.offset)
    return out, dropped


def _derived_md(build: str, slot_names, conflicts, members, refused, dropped, floors, sigs=None,
                confirmed=None, recovered=None, bases=None, functions=None, views=None, filled=None,
                properties=None, unnamed=None, texts=None, found_fields=None, retyped=None,
                pointer_lines=None) -> str:
    views = views or {}
    filled = filled or []
    properties = properties or {"rows": [], "refused": []}
    sigs = sigs or {}
    confirmed = confirmed or {}
    recovered = recovered or {}
    bases = bases or {}
    lines = [f"# Derived from the Lua bindings ({build})", "",
             "Everything here is recomputed by `python -m sdkgen headers` from data/ alone.", "",
             f"## Virtual slots named ({len(slot_names)})", "",
             "| Class | Slot | Name | Lua binding |", "| --- | --- | --- | --- |"]
    for (c, s), v in sorted(slot_names.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        lines.append(f"| {c} | 0x{s:X} | {v['name']} | {', '.join(v['evidence'])} |")
    lines += ["", f"Not named, with reasons ({len(conflicts)}):", ""] + [f"- {x}" for x in conflicts]
    lines += ["", f"## Slot names confirmed in game (facts/slots.json: {len(confirmed)})", ""]
    lines += [f"- {c} slot 0x{s:X}: {v['name']} ({v['status']}{', ' + v['by'] if v['by'] else ''}): {v['evidence']}"
              for (c, s), v in sorted(confirmed.items())] or ["None yet: names come in with their proof."]
    if sigs:
        count = {k: sum(1 for g in sigs.values() if g["status"] == k) for k in ("proven", "result", "unproven")}
        lines += ["", f"## Signatures of the named slots ({len(sigs)}: {count['proven']} proven, "
                      f"{count['result']} with proven parameters and an unproven return type, "
                      f"{count['unproven']} unproven)", "",
                  "| Class | Slot | Signature | Status | Proven by | Reasons |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for (c, s), g in sorted(sigs.items(), key=lambda kv: (kv[0][0], kv[0][1])):
            params = ", ".join(f"{t} {n}" for t, n in g["params"])
            proofs = ([f"result: {g['ret_proof']}"] if g.get("ret_proof") else []) + g.get("proofs", [])
            lines.append(f"| {c} | 0x{s:X} | `{g['ret'] or 'void'} {g['name']}({params})` | {g['status']} | "
                         f"{'; '.join(proofs) or '-'} | {'; '.join(g['reasons']) or '-'} |")
    if unnamed:
        count = collections.Counter(g["status"] for g in unnamed.values())
        lines += ["", f"## Signatures the code proves of the unnamed slots ({len(unnamed)}: {count['proven']} with "
                      f"parameters and return type, {count['result']} with parameters alone, {count['partial']} "
                      "with neither whole)", "",
                  "Read from the game's code (roadmap 3.11, slotproof.py): what every implementation reads and "
                  "returns, what callers pass and do with the result. A parameter no implementation reads and no "
                  "known call passes is not seen.",
                  "", "| Class | Slot | Signature | Status | Return proven by | Parameters |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for (c, s), g in sorted(unnamed.items()):
            params = ", ".join(f"{t} {n}" for t, n in g["params"]) + (", ..." if g["why"] and g["params"] else
                                                                      "..." if g["why"] else "")
            lines.append(f"| {c} | 0x{s:X} | `{g['ret'] or 'void'} Unk_{s:03X}({params})` | {g['status']} | "
                         f"{g['ret_proof'] if g['ret'] else 'not proven: ' + g['ret_proof']} | "
                         f"{'open: ' + '; '.join(g['why']) if g['why'] else 'whole: ' + g['params_proof']} |")
    if functions:
        fs = functions["functions"]
        count = collections.Counter(f["status"] for f in fs)
        why = collections.Counter(w for f in fs for w in f["reasons"])
        lines += ["", f"## Non-virtual methods Lua reaches ({len(fs)}: {count['proven']} proven, "
                      f"{count['result']} with proven parameters and an unproven return type, "
                      f"{count['unproven']} unproven)", "",
                  "Each class's header lists its own, with the Lua method that proves each and its address on "
                  "each build (roadmap 1.7). Reasons, by how many functions give each:", ""]
        lines += [f"- {n}: {w}" for w, n in sorted(why.items(), key=lambda kv: (-kv[1], kv[0]))]
        lines += ["", f"Handlers that name no function, and names refused ({len(functions['refused'])}):", ""]
        lines += [f"- {x}" for x in functions["refused"]]
        statics = functions.get("statics") or []
        count = collections.Counter(f["status"] for f in statics)
        lines += ["", f"## Free functions static Lua functions name ({len(statics)}: {count['proven']} proven, "
                      f"{count['result']} with proven parameters and an unproven return type, "
                      f"{count['unproven']} unproven)", "",
                  "Each the one engine function a static script function's handler calls with every Lua argument, "
                  "its other calls only keeping the Lua stack; declared in `include/sow/script/<Class>.hpp` "
                  "(roadmap 3.10).", "",
                  "| Function | Lua | Address | Signature | Status | Why not proven |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for f in statics:
            params = ", ".join(f"{t} {n}" for t, n in f["params"])
            lines.append(f"| {f['name']} | {', '.join(f['evidence'])} | {f['function']} | "
                         f"`{f['ret'] or 'void'} {f['method']}({params})` | {f['status']} | "
                         f"{'; '.join(f['reasons']) or '-'} |")
        lines += ["", f"Static handlers that name no free function, and names refused "
                      f"({len(functions.get('statics_refused') or [])}):", ""]
        lines += [f"- {x}" for x in functions.get("statics_refused") or []]
        deep = [f for f in fs if f.get("path") and len(f["path"]["offsets"]) > 1]
        lines += ["", f"## Fields getters reach through a member ({len(deep)})", "",
                  "What the method each getter calls returns, read as loads from `this` (roadmap 3.6): the "
                  "member's offset, then the field's in the object it points at. Each getter names its field "
                  "in the member's view (below).", "",
                  "| Method | Path | Read as | Function |", "| --- | --- | --- | --- |"]
        for f in sorted(deep, key=lambda x: x["name"]):
            pth = f["path"]
            how = pth["kind"] + (", its truth" if pth["truth"] else "") + (f", then {pth['conv']}" if pth["conv"] else "")
            lines.append(f"| {f['name']} | {' -> '.join('+' + o for o in pth['offsets'])} | {how} | {f['function']} |")
    rows = [(c, off, v, f) for c, vs in sorted(views.items()) for off, v in sorted(vs.items()) for f in v["fields"]]
    lines += ["", f"## Fields of what members point to ({len(rows)}, in {sum(len(vs) for vs in views.values())} views)",
              "", "The object a member points to, seen through the fields Lua methods reach in it (roadmap 3.4): "
              "each class declares a view of it nested in itself, with those fields and no size.", "",
              "| Class | Member | View | Offset | Field | Type | Proof |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for c, off, v, f in rows:
        lines.append(f"| {c} | {v['member']} (+0x{off:X}) | {v['name']} | 0x{f.offset:X} | {f.name} | {f.type} | "
                     f"{', '.join(f.proof)} |")
    lines += ["", f"## Abstract classes' table floors ({len(floors)})", ""]
    lines += [f"- {k}: at least {v} slots" for k, v in sorted(floors.items())]
    if recovered:
        lines += ["", f"## Abstract classes' tables, recovered from their descendants ({len(recovered)})", ""]
        lines += [f"- {k}: {v} slots" for k, v in sorted(recovered.items())]
    if bases:
        lines += ["", f"## C++ bases other than the ClassDef parent ({len(bases)})", "",
                  "Each class's constructor and destructor store its C++ base's table; the header derives "
                  "from that base.", ""]
        lines += [f"- {k}: {b} (ClassDef parent: {p or 'none, a ClassDef root'})"
                  for k, (p, b) in sorted(bases.items())]
    der = [m for ms in members.values() for m in ms if m.derived and not m.source]
    lines += ["", f"## Members named by accessor bindings ({len(der)})", "",
              "| Class | Offset | Member | Type | Proof |", "| --- | --- | --- | --- | --- |"]
    for m in sorted(der, key=lambda x: (x.cls, x.offset)):
        lines.append(f"| {m.cls} | 0x{m.offset:X} | {m.name} | {m.type} | {', '.join(m.proof)} |")
    tab = [m for ms in members.values() for m in ms if m.source == "tables"]
    lines += ["", f"## Table pointers the classes' methods store at this + offset ({len(tab)})", "",
              "| Class | Offset | Member | What | Evidence |", "| --- | --- | --- | --- | --- |"]
    for m in sorted(tab, key=lambda x: (x.cls, x.offset)):
        lines.append(f"| {m.cls} | 0x{m.offset:X} | {m.name} | {m.note} | {m.evidence} |")
    names = {(m.cls, m.offset): m.name for ms in members.values() for m in ms}
    lines += ["", f"## Members their class's constructor fills through their address ({len(filled)})", "",
              "The class's constructor hands the member's address to a function that stores there a new object "
              "a builder makes of fresh memory (roadmap 3.4). What is stored there after that is not read, so no "
              "type is claimed for the member.", "",
              "| Class | Offset | Member | Size | Table | Constructor | Filler | Builder |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in filled:
        off = int(r["offset"], 16)
        lines.append(f"| {r['class']} | 0x{off:X} | {names.get((r['class'], off), '-')} | {r['size']} | "
                     f"{(r['rtti'] or r['table']) if r['table'] else 'none'} | {r['constructor']} | {r['filler']} | "
                     f"{r['builder']} |")
    rows = properties["rows"]
    lines += ["", f"## Fields named by the property their class's reader fills them with ({len(rows)})", "",
              "The class's reader stores there, on every path on from the call, the value its object's property "
              "record holds for the property: Get(record, Hash(\"Name\"), default), the name a literal in the exe "
              "(roadmap 3.6, sdkgen/propnames.py). The member is the property's name where no other rule names the "
              "field; where one does, its name stays.", "",
              "| Class | Offset | Property | Type | Member | Reader | Store |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        off = int(r["offset"], 16)
        lines.append(f"| {r['class']} | 0x{off:X} | {r['property']} | {r['type']} | {names.get((r['class'], off), '-')} | "
                     f"{r['reader']} | {r['store']} |")
    lines += ["", f"Property stores refused ({len(properties['refused'])}):", ""]
    lines += [f"- {x}" for x in properties["refused"]]
    lines += diagnostics.derived_lines(texts)
    lines += fields.derived_lines(found_fields or {}, members, retyped or []) + (pointer_lines or [])
    lines += ["", f"Refused ({len(refused) + len(dropped)}):", ""]
    lines += [f"- {x}" for x in refused + dropped]
    return "\n".join(lines) + "\n"


def slot_plan(cats: Dict[str, Dict], primary_name: str):
    """One build's classes, slot counts and the slot range each class declares.

    Returns (classes, topo, totals, floors, plan, bindings). The headers are
    written from this, and the slot probe in tests/ checks the compiled headers
    against the names derived from it, so both read one plan.
    """
    primary = cats[primary_name]
    binds = primary.get("bindings", [])
    classes = view({c["name"]: c for c in primary["classes"]})   # as C++ lays them out (3.9)
    topo = list(classes)
    totals = _slot_totals(primary, [v for k, v in cats.items() if k != primary_name])
    floors = derive.abstract_floors(classes, binds)
    # the slots its descendants' tables share, and those called on its objects
    for more in (inheritance.floors(classes), inheritance.called(classes, (primary.get("arguments") or {}).get("slot_calls"))):
        for k, v in more.items():
            floors[k] = max(floors.get(k, 0), v)
    for k, v in floors.items():
        if totals.get(k) is None:
            totals[k] = v
    floors = {k: v for k, v in floors.items() if not has_table(classes[k])}   # a table counts its own
    return classes, topo, totals, floors, plan_slots(classes, topo, totals), binds


def inheritance_differ(cats: Dict[str, Dict], a: str, b: str) -> Dict:
    """The classes whose overrides or undecided slots each build's own data decides differently
    (inheritance.analyse on each build's plan), and the abstract floors each sets."""
    got = {}
    for build in (a, b):
        classes, _, _, floors, plan, _ = slot_plan(cats, build)
        got[build] = (inheritance.analyse(classes, plan), floors)
    (ia, fa), (ib, fb) = got[a], got[b]
    names = set(ia["overrides"]) | set(ib["overrides"]) | set(ia["undecided"]) | set(ib["undecided"])
    differ = sorted(n for n in names if (ia["overrides"].get(n), ia["undecided"].get(n)) !=
                    (ib["overrides"].get(n), ib["undecided"].get(n)))
    differ += sorted(f"{n} floor" for n in set(fa) | set(fb) if fa.get(n) != fb.get(n))
    return {"compared": len(names), "differ": differ}


def signatures_differ(cats: Dict[str, Dict], a: str, b: str) -> Dict:
    """The named slots whose signature each build's own data proves differently. Their reads are
    over code the two compilers emitted differently, so builds are compared by what they decide."""
    sa, sb = _signatures(cats, a), _signatures(cats, b)
    keys = set(sa) | set(sb)
    return {"compared": len(keys),
            "differ": sorted(f"{c} slot 0x{s:X}" for (c, s) in keys if sa.get((c, s)) != sb.get((c, s)))}


def _signatures(cats: Dict[str, Dict], build: str) -> Dict:
    """(declaring class, slot) -> (name, return type, parameter types, status, what proved the
    return type) on one build's data."""
    classes, _, _, _, plan, binds = slot_plan(cats, build)
    named, _ = derive.slot_names(classes, plan, binds)
    sigs = signatures.signatures(classes, named, cats[build].get("arguments"))
    return {k: (g["name"], g["ret"], tuple(t for t, _n in g["params"]), g["status"], g.get("ret_proof"))
            for k, g in sigs.items()}


def unnamed_differ(cats: Dict[str, Dict], a: str, b: str) -> Dict:
    """The unnamed slots of which each build's own code proves something else (roadmap 3.11): the
    parameters, the return type, what proves it, and why a list is left open."""
    def of(build: str) -> Dict:
        classes, _, _, _, plan, binds = slot_plan(cats, build)
        named, _ = derive.slot_names(classes, plan, binds)
        return slotproof.signatures(classes, plan, named, cats[build].get("arguments"))
    sa, sb = of(a), of(b)
    keys = sorted(set(sa) | set(sb))
    return {"compared": len(keys), "differ": [f"{c} slot 0x{s:X}" for c, s in keys if sa.get((c, s)) != sb.get((c, s))]}


def functions_of(cats: Dict[str, Dict], build: str) -> Dict:
    """What a build's scan says of the functions Lua reaches, with those another build's code holds back (functions.held_back) unproven."""
    def of(b: str) -> Dict:
        return ((cats.get(b) or {}).get("arguments") or {}).get("functions") or {}
    others = [of(b) for b in cats if b != build]
    return {**of(build), **{k: held_back(of(build)[k], [f for o in others for f in o.get(k, [])]) for k in ("functions", "statics") if k in of(build)}}


def functions_by_class(cats: Dict[str, Dict], primary: str, key: str = "functions") -> Dict[str, List[Dict]]:
    """The primary build's non-virtual methods Lua reaches (roadmap 1.7), or with `key` "statics"
    the free functions static script functions name (roadmap 3.10), by class, each with its
    address on every build that names it alike (`at`: [(build, rva)]) and whether every build does
    (`everywhere`: only such a function is declared callable, roadmap 2.4)."""
    def of(build: str) -> List[Dict]:
        return functions_of(cats, build).get(key, [])
    where: Dict[str, List[Tuple[str, str]]] = collections.defaultdict(list)
    for build in sorted(cats, key=lambda b: (b != primary, b)):
        for f in of(build):
            where[f["name"]].append((build.split("-")[0].capitalize(), f["function"]))
    out: Dict[str, List[Dict]] = collections.defaultdict(list)
    for f in of(primary):
        out[f["class"]].append(dict(f, at=where[f["name"]], everywhere=len(where[f["name"]]) == len(cats)))
    return {c: sorted(v, key=lambda f: f["method"]) for c, v in out.items()}


def cmd_headers(args) -> int:
    cats = _catalogs()
    if args.primary not in cats:
        print(f"no catalog for {args.primary}; run `python -m sdkgen scan` first")
        return 2
    classes, topo, totals, floors, plan, binds = slot_plan(cats, args.primary)
    poly = {n: len(plan[n]) > 0 for n in classes if classes[n]["parent"] is None}
    layout = Layout({n: {"parent": c["parent"], "size": c["size"]} for n, c in classes.items()}, poly)
    # a proof's binding touches what it touches on self, or what its named method returns or stores;
    # a `prop:` proof cites a field its class's reader fills with the property (roadmap 3.6)
    index = add_method_reach(binding_index(binds), (((cats[args.primary].get("arguments") or {})
                                                     .get("functions") or {}).get("functions")))
    props = ((cats[args.primary].get("arguments") or {}).get("properties") or {}).get("rows") or []
    index.update(propnames.proof_index(props))
    texts = (cats[args.primary].get("arguments") or {}).get("diagnostics") or {}
    index.update(diagnostics.proof_index(texts.get("members") or []))
    virtuals = (cats[args.primary].get("arguments") or {}).get("slot_accessors") or []
    add_slot_reach(index, virtuals)
    curated, errors = check_facts(load_facts(FACTS), layout, index)
    if errors:
        print(f"{len(errors)} error(s) in {FACTS}; no headers written:")
        for e in errors:
            print("  " + e)
        return 1
    acc_doc, refused = derive.accessor_members(
        classes, binds, poly, (((cats[args.primary].get("arguments") or {}).get("functions") or {}).get("functions")),
        props, (cats[args.primary].get("arguments") or {}).get("bindings"), virtuals, texts.get("members"))
    derived, derr = check_facts(acc_doc, layout, index, derived=True)
    refused += [f"check: {e}" for e in derr]
    members, dropped = _merge(curated, derived)
    # roadmap 3.1: the table pointers the classes' methods store at this + offset
    places = ((cats[args.primary].get("arguments") or {}).get("members") or {}).get("built_in_place", [])
    tab_doc, trefused = derive.table_members(classes, places, poly)
    tabled, terr = check_facts(tab_doc, layout, None, derived=True)
    refused += trefused + [f"check: {e}" for e in terr]
    for ms in tabled.values():
        for m in ms:
            m.source = "tables"
    members, tdropped = _merge(members, tabled)
    dropped += tdropped
    # roadmap 3.4: the fields of what members point to, in views; a member a view hangs from that no
    # member names is declared m_pUnk<offset>
    arg = cats[args.primary].get("arguments") or {}
    found, vrefused = pointees.fields(classes, binds, arg.get("bindings") or [],
                                      (arg.get("functions") or {}).get("functions"), poly)
    unk, uerr = check_facts(pointees.unnamed_members(found, members), layout, index, derived=True)
    refused += vrefused + [f"check: {e}" for e in uerr]
    for ms in unk.values():
        for m in ms:
            m.source = "pointees"
    members, udropped = _merge(members, unk)
    dropped += udropped
    # roadmap 3.4: a member its class's constructor fills through its address with a new object: one
    # no rule declares is declared m_pUnk<offset>, a pointer; one declared says so too
    filled = {b: ((c.get("arguments") or {}).get("members") or {}).get("filled") or [] for b, c in cats.items()}

    def taken(cls: str, off: int) -> List[Member]:
        return [x for x in members.get(cls, []) if x.offset < off + 8 and off < x.end]
    fdoc = fills.members_doc(filled, args.primary, lambda c, o: bool(taken(c, o)))
    fmem, ferr = check_facts(fdoc, layout, None, derived=True)
    refused += [f"check: {e}" for e in ferr]
    for ms in fmem.values():
        for m in ms:
            m.source = "fills"
    members, fdropped = _merge(members, fmem)
    dropped += fdropped
    refused += fills.annotate(filled, args.primary, taken)
    # roadmap 3.13: the fields the classes' own functions use, as every build's uses prove them together
    fdocs = {b: c["fields"] for b, c in cats.items()} if all("fields" in c for c in cats.values()) else {}
    found_fields = fields.agreed(fdocs) if fdocs else {}
    retyped = fields.retype(members, found_fields)
    # roadmap 3.15: named by the setting of the database that fills them, or by their offset
    declared = {b: c["schemas"] for b, c in cats.items() if "schemas" in c}
    declared = declared if len(declared) == len(cats) else {}
    by_setting = setnames.mark(found_fields, fdocs, declared) if declared else {}
    named_twice = setnames.annotate(by_setting, members)
    odocs = {b: c["pointers"] for b, c in cats.items()} if all("pointers" in c for c in cats.values()) else {}
    objects = pointed.together(odocs) if odocs else {}
    size = {n: c["size"] for n, c in classes.items()}
    # roadmap 3.16, step 5: what leads to an object the game saves has its struct (sow/saved.hpp), and no view
    first = sorted(cats, key=lambda b: b != args.primary)
    sdocs = {b: cats[b]["savedwork"] for b in first} if declared and all("savedwork" in c for c in cats.values()) else {}
    leads = savedptrs.held(savedwork.agreed(sdocs)) if sdocs else {}
    # roadmap 3.18: the references in the classes
    refs = references.agreed({b: odocs[b]["references"] for b in first}) if odocs else {}
    own_refs = {at: by for at, by in refs.items() if at[0] in size}
    objects = references.led_to(objects, own_refs)
    shown_there = references.shown_to({b: odocs[b]["references"] for b in first}) if odocs else {}
    ref_classes = references.classes_of(objects, own_refs, shown_there)
    same = savedptrs.behind(objects, leads)
    # roadmap 3.20: what leads to an object of the engine's has its class (sow/engine/), and no view
    engines = emit_engine.agreed({b: cats[b] for b in first}) or {}
    to_engine = {at: to for at, to in engineptrs.held(engines).items() if at not in leads}
    objects = {n: o for n, o in objects.items() if n not in same and n not in engineptrs.behind(objects, to_engine)}
    behind = setnames.mark({n: o["fields"] for n, o in objects.items()}, odocs, declared) if declared else {}
    searches = {b: c["arguments"]["properties"]["machinery"]["lookup"] for b, c in cats.items()} if declared else {}
    grown, not_alike = growing.agreed({b: odocs[b]["lists"] for b in first} if odocs else {})
    record_types = recordtypes.Types(declared[args.primary]["types"]) if declared else None
    # roadmap 3.21: the types of the records the database's categories hold
    held_as = {b: c["database"].get("read_as") or {} for b, c in cats.items()} if declared else {}
    category_names = sorted(cats[args.primary]["database"]["categories"]) if declared else []
    category_types, category_against = categories.types_of(category_names, held_as, record_types) if declared else ({}, [])
    of_settings = {**setnames.declared(declared), **categories.as_settings(category_names, category_types)} if declared else {}
    records, rrefused, rboth = recordtypes.mark(
        {**found_fields, **{n: pointed.past(o, size) for n, o in objects.items()}},
        {b: {**fdocs[b]["classes"], **odocs[b]["classes"]} for b in cats}, {n: o["pointers"] for n, o in objects.items()},
        set(found) | set(leads) | {at for o in objects.values() if o["is"] for at in o["pointers"]}, of_settings,
        record_types, searches, lists.pointers_in(grown, objects)) if declared and fdocs and odocs else ({}, [], 0)
    recordparams.members(members, arg.get("bindings") or [], (arg.get("functions") or {}).get("functions") or [], props)
    recordtypes.annotate(records, members)
    udoc = fields.members_doc(found_fields, lambda c, lo, hi: lo < layout.own_range(c)[0]
                              or any(x.offset < hi and lo < x.end for x in members.get(c, [])),
                              layout.chain, lambda c: {x.name for x in members.get(c, [])})
    fields_read, uerr = check_facts(udoc, layout, None, derived=True)
    refused += [f"check: {e}" for e in uerr]
    for ms in fields_read.values():
        for m in ms:
            m.source = "fields"
    members, udropped = _merge(members, fields_read)
    dropped += udropped
    # roadmap 3.4 and 3.14: what the pointers lead to, a class or a view
    views, vrefused = pointees.views(found, members, pointees.touched(classes, binds, poly))
    refused += vrefused
    views = {c: {off: v for off, v in vs.items() if (c, off) not in leads} for c, vs in views.items()}
    named_views = views
    saved = {b: cats[b].get("saved", {"objects": []}) for b in first}
    work = savedwork.proven(savedptrs.pooled(sdocs, odocs, same), declared, searches) if sdocs else None
    if work:
        savedwork.lead(work["references"], ref_classes)
    to_saved = savedptrs.declare(members, leads)
    in_engine, not_engine = engineptrs.declare(members, to_engine, emit_engine.names_of(engines[args.primary]) if engines else {})
    refused += not_engine
    keyed = savedptrs.give_keys(members, work["keys"], work["lookup"], emit_saved.faction_type(saved, work)) if work and work["lookup"] else []
    recordtypes.annotate(records, pointed.named_behind(objects, named_views))
    of_class = pointed.give_classes(objects, members, size)
    carried, crefused = pointed.carry_names(objects, members, named_views, layout.owner_of)
    refused += crefused
    in_classes = arrays.agreed({b: fdocs[b] for b in first}) if fdocs else {}
    held_in = lists.elements(grown, objects)
    of_lists = {e.object for e in held_in.values()}
    elsewhere = references.led_elsewhere(objects, own_refs, [by for at, by in refs.items() if at not in own_refs] +
                                         [by for found in grown.values() for by in found.references.values()])
    views, shared = pointed.views({n: o for n, o in objects.items() if n not in of_lists}, members, named_views, size, in_classes, elsewhere)
    in_refs, not_refs = lists.with_references(members, views, shared, refs, grown, held_in, shown_there)
    in_lists, not_lists = lists.declare(members, views, shared, grown, held_in, record_types)
    refused += not_alike + not_refs + not_lists
    only_moved = fields.leads(fdocs) if fdocs else {}
    in_place, not_whole = arrays.declare_all(members, views, shared, in_classes, arrays.agreed({b: odocs[b] for b in first}), only_moved) if odocs else ([], [])
    refused += not_whole
    slot_names, conflicts = derive.slot_names(classes, plan, binds)
    slot_users = derive.slot_users(classes, plan, binds)
    field_ev = derive.field_evidence(classes, binds, poly)
    fills.with_leads(members, field_ev, _users)          # a filled member keeps the Lua methods reaching it
    sigs = signatures.signatures(classes, slot_names, cats[args.primary].get("arguments"))
    # roadmap 3.11: what the code proves of the slots nothing names
    unnamed = slotproof.signatures(classes, plan, slot_names, cats[args.primary].get("arguments"))
    # roadmap 3.21: which of their parameters and results are records, and of which type
    methods, statics = functions_by_class(cats, args.primary), functions_by_class(cats, args.primary, "statics")
    known = recordparams.Records({b: cats[b]["arguments"] for b in first}, category_types, record_types, of_settings) if declared else None
    if known:
        by_name = {k: {b: {f["name"]: f["function"] for f in functions_of(cats, b)[k]} for b in first} for k in ("functions", "statics")}
        methods, statics = known.functions(methods, by_name["functions"], 1, recordparams.returned(methods, records, objects, layout.owner_of)), known.functions(statics, by_name["statics"], 0)
        every_build = {b: classes if b == args.primary else slot_plan(cats, b)[0] for b in first}
        sigs, unnamed = known.slots(sigs, every_build), known.slots(unnamed, every_build)
    # roadmap 1.6: names confirmed in game, checked against the tables and the bindings' names
    confirmed, serr = check_slots(load_facts(SLOT_FACTS) if os.path.isfile(SLOT_FACTS) else {},
                                  classes, plan, slot_names)
    if serr:
        print(f"{len(serr)} error(s) in {SLOT_FACTS}; no headers written:")
        for e in serr:
            print("  " + e)
        return 1
    notes = {k: v for k, v in confirmed.items() if v["status"] in COMMENT_ONLY}
    engine_hpp = emit_engine.headers(cats, args.primary, BANNER.format(ver=__version__))      # roadmap 3.19
    named = dict(slot_names, **{k: v for k, v in confirmed.items()
                                if v["status"] not in COMMENT_ONLY and k not in slot_names})
    stats = emit(INCLUDE, classes, topo, totals, members, named, slot_users, field_ev, sigs, notes,
                 methods, address=True, views=views, statics=statics, unnamed=unnamed,
                 moved=only_moved, shared=shared, engine=bool(engine_hpp))
    emit_engine.write(INCLUDE, engine_hpp, _w)
    stats["engine_classes"] = emit_engine.classes(engine_hpp)
    ids = addresses.of_builds(cats)
    for build, cat in sorted(cats.items()):              # roadmap 2.1: every build's IDs
        with open(checked_output(os.path.join(DATA, build, "addresses.json")), "w", encoding="utf-8",
                  newline="\n") as f:
            json.dump(addresses.addresses_json(cat, ids[build], f"sdkgen {__version__}"), f, indent=1)
            f.write("\n")
    # roadmap 2.2 and 2.3: the IDs as constants, every build's table, the lookup
    stats["ids"] = emit_ids.write(INCLUDE, ids, KNOWN,
                                  BANNER.format(ver=__version__), _w)
    # roadmap 3.12: the C++ classes and singletons the exe's own texts name
    _w(os.path.join(INCLUDE, "sow", "named_classes.hpp"),
       emit_named.named_hpp(cats, args.primary, BANNER.format(ver=__version__)))
    stats["named_classes"] = len(emit_named.named(cats, "classes")) + len(emit_named.named(cats, "singletons"))
    # roadmap 4.2: what class an object of the running game is
    _w(os.path.join(INCLUDE, "sow", "cast.hpp"), emit_cast.cast_hpp(classes, BANNER.format(ver=__version__)))
    # roadmap 3.16: the objects the game saves
    objects_hpp, stats["saved_objects"] = emit_saved.saved_hpp(saved, BANNER.format(ver=__version__), work, said.together({b: cats[b] for b in first})[0],
                                                              known.method if known else dict)
    _w(os.path.join(INCLUDE, "sow", "saved.hpp"), objects_hpp)
    # roadmap 3.22: the game's own Lua
    if to_lua := emit_lua.agreed(cats):
        _w(os.path.join(INCLUDE, "sow", "lua.hpp"), emit_lua.lua_hpp(to_lua, BANNER.format(ver=__version__)))
        structs = {c: record_types.struct[t["type"]] for c, t in category_types.items()}
        leads = {(m.cls, m.offset): m.cpp_type[4:-1] for ms in members.values() for m in ms if m.cpp_type.startswith("db::")}
        meta = luameta.Meta({b: cats[b] for b in (args.primary, *(b for b in cats if b != args.primary))}, structs, leads).files()
        for name, text in meta.items():
            _w(os.path.join(SCRIPTS, name), text)
        stats["scripts"] = len(meta)
    # roadmap 3.15: the enums the database's settings hold values of
    _w(os.path.join(INCLUDE, "sow", "enums.hpp"),
       emit_enums.enums_hpp(cats, args.primary, BANNER.format(ver=__version__)))
    stats["enums"] = len(emit_enums.agreed(cats))
    # roadmap 3.15: the database's records, by the types the exe declares
    if declared and all("database" in c for c in cats.values()):
        of_db = cats[args.primary]["database"]
        new = emit_db.texts(cats, args.primary, database.hasher(of_db), of_db["hash"]["classes"], BANNER.format(ver=__version__), category_types)
        emit_db.write(INCLUDE, new, _w)
        stats["records"] = len(cats[args.primary]["schemas"]["types"])
        stats["record_pointers"] = len(records)
    path = checked_output(os.path.join(DATA, args.primary, "derived.md"))
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(_derived_md(args.primary, slot_names, conflicts, members, refused, dropped, floors, sigs, confirmed,
                            {n: c["vtable"]["slot_count"] for n, c in classes.items()
                             if c["vtable"].get("status") == "recovered"},
                            {n: (c["classdef_parent"], c["parent"]) for n, c in classes.items()
                             if c.get("cpp_base")},
                            functions_of(cats, args.primary) or None, named_views,
                            filled.get(args.primary, []),
                            (cats[args.primary].get("arguments") or {}).get("properties"), unnamed, texts,
                            found_fields, retyped, pointed.derived_lines(objects, of_class, carried, views, shared)
                            + setnames.report(by_setting, behind, named_twice)
                            + recordtypes.report(records, rrefused, rboth)
                            + recordparams.report([*((f["name"], f) for by in (methods, statics) for fs in by.values() for f in fs),
                                                   *((f"{c} slot {i:#x}", g) for by in (sigs, unnamed) for (c, i), g in by.items())],
                                                  category_types, len(category_names), category_against) + savedptrs.report(to_saved, keyed, same) + engineptrs.report(in_engine)
                            + said.derived_lines({b: cats[b] for b in first})
                            + references.report(in_refs, refs) + lists.report(in_lists) + arrays.report(in_place)))
    print(f"headers from {args.primary}: {stats} -> {os.path.join(INCLUDE, 'sow')}")
    print(f"derived: {len(slot_names)} slot names ({len(conflicts)} refused), "
          f"{stats['members_derived']} accessor members ({len(refused) + len(dropped)} refused) -> {path}")
    return 0


def cmd_check(_args) -> int:
    ok, out = check_umbrella(INCLUDE, "sow/db/all.hpp", "sow/lua.hpp")      # the database's records and the Lua are included by who uses them
    print(("PASS" if ok else "FAIL") + ": include/sow/sow.hpp, include/sow/db/all.hpp and include/sow/lua.hpp compiled with MSVC /Zs")
    if not ok:
        print(out[-4000:])
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sdkgen", description=f"sdkgen {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--exe")
    s.add_argument("--build")
    s.add_argument("--allow-unknown", action="store_true")
    sub.add_parser("compare")
    h = sub.add_parser("headers")
    h.add_argument("--primary", default="steam-1.21")
    sub.add_parser("check")
    a = sub.add_parser("all")
    a.add_argument("--primary", default="steam-1.21")
    args = ap.parse_args(argv)
    if args.cmd == "scan":
        return cmd_scan(args)
    if args.cmd == "compare":
        return cmd_compare(args)
    if args.cmd == "headers":
        return cmd_headers(args)
    if args.cmd == "check":
        return cmd_check(args)
    args.exe = args.build = None
    args.allow_unknown = False
    for step in (cmd_scan, cmd_compare, cmd_headers, cmd_check):
        rc = step(args)
        if rc:
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
