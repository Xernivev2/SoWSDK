# SPDX-License-Identifier: MIT
"""One build's catalog (data/<build>/classes.json), its report, and cross-build checks.

The catalog is the generator's product from the exe. Headers are built from
catalogs, never from the exe directly, so anyone can regenerate the headers
from the committed data without owning a copy of the game.
"""

from __future__ import annotations

import collections
import json
import os
from typing import Dict, List, Optional, Tuple

from . import __version__, arrays, births, categories, database, enginedoc, fields, getters, luadoc, pointed, recordparams, references, said, saved, savedwork, schemas, startup
from .bindings import BindingReader
from .builds import KNOWN, sha256_of
from .classdefs import ClassTable
from .abstract import has_table, read_chains, recover
from .destructor import DestructorReader
from .flowgraph import FlowGraph
from .guard import checked_output
from .arguments import classdef_tables, compare_arguments, read_arguments, read_slots, report_lines as arguments_md
from .census import Census
from .luahelpers import HelperReader, classify_helpers, compare_by_handler
from .pe import PEImage
from .registration import class_list
from .hierarchy import find_bases, unlisted, view
from .inner import tables_of
from .inheritance import direct
from .vtables import VTableReader, read_vtables


def _binding_controls(table: ClassTable, vts, bindings: List[Dict]) -> Dict:
    """Every field a method touches must fit its self class, every slot its table.

    A tracker that lost `self` reads other objects' offsets: with the wrong
    rule for which fetch is self (the first cast instead of the last), Steam
    showed 142 fields and 6 slots outside their class; with the right one, 0.
    """
    def slot_bound(name: str) -> Optional[int]:
        v = vts[name]
        if v.slots:
            return len(v.slots)
        counts = [len(vts[r.name].slots) for r in table.subtree(name) if vts[r.name].slots]
        return min(counts) if counts else None

    fields = slots = 0
    bad_fields: List[str] = []
    bad_slots: List[str] = []
    for b in bindings:
        s = b["self_class"]
        if not s:
            continue
        size = table[s].size
        for off_hex in b["fields"]:
            fields += 1
            if not 0 < int(off_hex, 16) < size:
                bad_fields.append(f"{b['class']}:{b['member']} {s}+{off_hex}")
        bound = slot_bound(s)
        for slot in b["vslots"]:
            slots += 1
            if bound is None or slot >= bound:
                bad_slots.append(f"{b['class']}:{b['member']} {s} slot {slot} (table {bound})")
    # r9d at the argument check is the result count: the handler must return it
    res_checked = 0
    res_bad: List[str] = []
    for b in bindings:
        rets = set(b["handler_returns"]) - {-1}
        if b["lua_results"] is None or not rets:
            continue
        res_checked += 1
        if rets != {b["lua_results"]}:
            res_bad.append(f"{b['class']}:{b['member']} declares {b['lua_results']}, returns {sorted(rets)}")
    return {"fields_checked": fields, "fields_outside_class": bad_fields,
            "slots_checked": slots, "slots_outside_table": bad_slots,
            "results_checked": res_checked, "results_mismatched": res_bad}


def _hex(v: Optional[int]) -> Optional[str]:
    return None if v is None else f"{v:#x}"


def tables_and_bases(classes: List[Dict], chains, vt_reader, dtors, stops) -> Tuple[Dict, Dict, Dict]:
    """From the tables each class's chains store: the C++ bases they prove (3.9), recorded as
    `cpp_base`; the abstract classes' tables, owned by their descendants in C++ (3.3); the tables
    no class owns that may lie under a class's base, recorded as `unlisted_bases`."""
    by = {c["name"]: c for c in classes}
    bases = find_bases(by, chains)
    for n, b in bases["bases"].items():
        by[n]["cpp_base"] = b
    abstract = recover(classes, chains, vt_reader, dtors, stops, view(by))
    unl = unlisted(view(by), chains)                    # with the recovered tables read
    for n, ts in unl.items():
        by[n]["unlisted_bases"] = ts
    return abstract, bases, unl


def scan_build(build: str, exe: str) -> Dict:
    pe = PEImage(exe)
    table = ClassTable(pe).scan()
    vts = read_vtables(table)
    dr = DestructorReader(pe)
    classes = []
    for rec in table.topo():
        v = vts[rec.name]
        dtor = dr.destructor_of(v.slots[0], rec.size) if v.status == "resolved" and v.slots else None
        classes.append({
            "name": rec.name,
            "parent": rec.parent,
            "children": rec.children,
            "size": rec.size,
            "flags": rec.flags,
            "abstract": rec.abstract,
            "create_hook": rec.create_hook,
            "unknown30": rec.unknown30,
            "found_by": rec.found_by,
            "record_rva": _hex(rec.record_rva),
            "ctor_rva": _hex(rec.ctor_rva),
            "dtor_rva": _hex(rec.dtor_rva),
            "registered": None,                 # its entry in the engine's class list (3.7)
            "vtable": {
                "status": v.status,
                "rva": _hex(v.rva),
                "slot_count": len(v.slots) if v.slots else None,
                "end_reason": v.end_reason or None,
                "ctor_path": [_hex(p) for p in v.ctor_path],
                "slots": [_hex(s) for s in v.slots],
                # slot 0: the scalar deleting destructor, freeing exactly this class's size
                "destructor": {"frees": _hex(dtor["frees"]), "delete": _hex(dtor["delete"])} if dtor else None,
            },
        })
    # roadmap 3.7: the engine's class list, and the records it leaves out
    reg = class_list(pe, {rec.record_rva: rec.name for rec in table.topo() if rec.record_rva})
    for c in classes:
        c["registered"] = reg["index"].get(c["name"])
    reader = BindingReader(table)
    vt_reader = VTableReader(pe)
    # the tables each class's constructor and destructor store: its C++ bases (3.9), and the
    # abstract classes' tables, owned by their descendants in C++ (3.3)
    chains = read_chains(classes, reader, FlowGraph(reader))
    abstract, bases, unl = tables_and_bases(classes, chains, vt_reader, dr, vt_reader.lea_targets())
    st = collections.Counter(c["vtable"]["status"] for c in classes)
    raw_bindings, bmeta = reader.read()
    bindings = sorted((BindingReader.to_json(b) for b in raw_bindings),
                      key=lambda b: (b["class"], b["member"]))
    controls = _binding_controls(table, vts, bindings)
    helpers = classify_helpers(reader, bindings)
    arguments = read_arguments(reader, raw_bindings, classes)
    # roadmap 3.15: the database's record types and enums, as the static initializers build them, and each setting's getters
    declared = schemas.read(pe, started := startup.run(pe), hashed := int(arguments["properties"]["machinery"]["hash"], 16))
    quiet, record_types = startup.notifiers(pe), declared["types"]
    held = database.read(pe, started.memory, quiet, hashed, record_types)
    asked = getters.read(pe, record_types, declared["enums"], schemas.Classes(schemas.exe_hash(pe, hashed)).hash, quiet)
    getters.attach(record_types, getters.honest(pe, started.memory, record_types, declared["enums"], asked, quiet))
    # roadmap 3.13: every field the classes' own functions touch through `this`
    methods = arguments["functions"]["functions"]
    loads, takes, uses_of = getters.returns(record_types), getters.record_types(record_types), fields.functions_of(classes, methods)
    # roadmap 3.21: how the code finds the database's records, and the types its categories' records are read as
    finds = categories.read(reader, held["categories"], takes)
    held["read_as"] = categories.rows(finds)
    engines: List[Optional[enginedoc.Model]] = []

    def meets(walks):
        """Walks that meet the objects of the engine's interfaces (roadmap 3.19), where they are found."""
        engines.append(enginedoc.know(reader, FlowGraph(reader), walks))
        return walks if engines[0] is None else engines[0].known.walks
    got = fields.places_of(reader, FlowGraph(reader), HelperReader(reader).stack.raises, classes, methods,
                           tables_of(Census(pe, classdef_tables(classes))), {**loads, **finds.gives}, takes,
                           births.allocators(arguments["members"]["filled"], pe, reader._block), meets, finds.looks,
                           recordparams.tells(arguments["bindings"], bindings, classes, held["categories"]))
    categories.name(arguments["bindings"], held["categories"])
    # roadmap 3.16: the objects the game saves, and what the code that works on them says of their other places
    keeps = saved.read(reader, held["categories"], declared["enums"])
    works = savedwork.document(savedwork.worked(reader, keeps, held["categories"], declared["enums"], loads, savedwork.free_of(classes)), got, uses_of, takes,
                               got["inner"].slots)
    # roadmap 3.14: and what the pointers lead to, those in references (roadmap 3.18) by the references' types
    pointers, also = pointed.read(got, uses_of, references.tables_in(works["references"]))
    found = fields.read(got, classes, also)
    arguments.update(read_slots(reader, classes, got["through"], pointed.leads_of(pointers, got["known"].owner)))
    # roadmap 3.21: the parameters of the classes' and the named functions that are records of the database, and the functions that return one
    those = {*uses_of, *(int(f["function"], 16) for f in (*arguments["functions"].get("statics", ()), *arguments["said"]["functions"]))}
    arguments["records"] = recordparams.rows(recordparams.read(got["inner"].reach.walks, those, takes, int(arguments["properties"]["machinery"]["lookup"], 16)), finds.gives)
    # roadmap 3.19: the objects of the engine's interfaces, and what is proven of their tables' functions; roadmap 3.20: the members that hold one
    holds = enginedoc.members_of(got, engines[0].known) if engines[0] is not None else {}
    interfaces = enginedoc.read(reader, FlowGraph(reader), engines[0], holds, got["through"])
    bstats = {
        "handlers": len(bindings),
        "classes": len({b["class"] for b in bindings}),
        "with_self": sum(1 for b in bindings if b["self_class"]),
        "touching_fields": sum(1 for b in bindings if b["fields"]),
        "calling_virtuals": sum(1 for b in bindings if b["vslots"]),
        **bmeta,
        "controls": controls,
    }
    return {
        "generator": f"sdkgen {__version__}",
        "build": {
            "name": build,
            "label": KNOWN.get(build, {}).get("label", "unknown build"),
            "sha256": sha256_of(exe),
            "file_size": os.path.getsize(exe),
            "image_base": _hex(pe.image_base),
            "pe_timestamp": _hex(pe.timestamp),
        },
        "stats": {
            "classes": len(classes),
            "found_by_shape": sum(1 for c in classes if c["found_by"] == "shape"),
            "found_by_parent_closure": sum(1 for c in classes if c["found_by"] == "parent-closure"),
            "abstract": sum(1 for c in classes if c["abstract"]),
            "roots": [r.name for r in table.roots()],
            "duplicates": table.duplicates,
            "unresolved_parents": table.unresolved_parents,
            "size_violations": table.size_violations,
            "vtables": dict(st),
            "abstract_tables": {"recovered": abstract["recovered"], "refused": abstract["refused"],
                                "none": abstract["none"],
                                "unowned": {t: len(u) for t, u in abstract["unowned"].items()}},
            "cpp_bases": {"other_than_classdef": {n: b["name"] for n, b in sorted(bases["bases"].items())},
                          "refused": bases["refused"], "unlisted": unl},
            "vtable_end_reasons": dict(collections.Counter(
                c["vtable"]["end_reason"] for c in classes if c["vtable"]["slot_count"])),
            "vtables_unresolved": sorted(c["name"] for c in classes
                                         if c["vtable"]["status"] == "none"),
            "bindings": bstats,
            "class_list": {"rva": reg["rva"], "entries": reg["entries"], "left_out": reg["left_out"]},
        },
        "classes": classes,
        "bindings": bindings,
        "lua_helpers": helpers,
        "arguments": arguments,
        "fields": found,
        "pointers": pointers,
        "schemas": declared,
        "database": held,
        "saved": keeps,
        "savedwork": works,
        "engine": interfaces,
        "lua": luadoc.read(reader, HelperReader(reader), helpers["helpers"], bindings, held["categories"], classes),      # roadmap 3.22: what the game registers with its Lua, and runs it
    }


def slot_violations(cat: Dict) -> List[str]:
    """A class whose table is shorter than its nearest C++ ancestor's with a table."""
    by = view({c["name"]: c for c in cat["classes"]})
    out = []
    for c in by.values():
        n = c["vtable"]["slot_count"]
        if not n:
            continue
        p = c["parent"]
        while p is not None:
            pn = by[p]["vtable"]["slot_count"]
            if pn:
                if n < pn:
                    out.append(f"{c['name']} {n} < {p} {pn}")
                break
            p = by[p]["parent"]
    return out


def _bases_md(s: Dict) -> str:
    cb = s.get("cpp_bases") or {}
    got = cb.get("other_than_classdef") or {}
    text = f"{len(got)}: " + ", ".join(f"{n} ({b})" for n, b in got.items()) if got else "none"
    refused = cb.get("refused") or {}
    return text + (f"; refused: {', '.join(sorted(refused))}" if refused else "")


def _unlisted_md(s: Dict) -> str:
    got = (s.get("cpp_bases") or {}).get("unlisted") or {}
    return ", ".join(f"{n} ({', '.join(ts)})" for n, ts in sorted(got.items())) or "none"


def write_catalog(data_dir: str, cat: Dict) -> Tuple[str, str]:
    folder = os.path.join(data_dir, cat["build"]["name"])
    jpath = checked_output(os.path.join(folder, "classes.json"))
    os.makedirs(folder, exist_ok=True)
    body = {k: v for k, v in cat.items() if k not in ("bindings", "lua_helpers", "arguments", "fields", "pointers", "schemas", "database", "saved", "savedwork", "engine", "lua")}
    with open(jpath, "w", encoding="utf-8", newline="\n") as f:
        json.dump(body, f, indent=1)
        f.write("\n")
    bpath = checked_output(os.path.join(folder, "bindings.json"))
    with open(bpath, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"generator": cat["generator"], "build": cat["build"],
                   "bindings": cat["bindings"]}, f, indent=1)
        f.write("\n")
    if "lua_helpers" in cat:
        hpath = checked_output(os.path.join(folder, "lua_helpers.json"))
        with open(hpath, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"generator": cat["generator"], "build": cat["build"],
                       **cat["lua_helpers"]}, f, indent=1)
            f.write("\n")
    if "arguments" in cat:
        apath = checked_output(os.path.join(folder, "arguments.json"))
        with open(apath, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"generator": cat["generator"], "build": cat["build"],
                       **cat["arguments"]}, f, indent=1)
            f.write("\n")
    for name in ("fields", "pointers"):
        if name in cat:
            with open(checked_output(os.path.join(folder, f"{name}.json")), "w", encoding="utf-8", newline="\n") as f:
                f.write(fields.dump(cat[name], {"generator": cat["generator"], "build": cat["build"]}))
    if "schemas" in cat:
        with open(checked_output(os.path.join(folder, "schemas.json")), "w", encoding="utf-8", newline="\n") as f:
            f.write(schemas.dump(cat["schemas"], {"generator": cat["generator"], "build": cat["build"]}))
    if "database" in cat:
        with open(checked_output(os.path.join(folder, "database.json")), "w", encoding="utf-8", newline="\n") as f:
            f.write(database.dump(cat["database"], {"generator": cat["generator"], "build": cat["build"]}))
    if "saved" in cat:
        with open(checked_output(os.path.join(folder, "saved.json")), "w", encoding="utf-8", newline="\n") as f:
            f.write(saved.dump(cat["saved"], {"generator": cat["generator"], "build": cat["build"]}))
    if "savedwork" in cat:
        with open(checked_output(os.path.join(folder, "savedwork.json")), "w", encoding="utf-8", newline="\n") as f:
            f.write(savedwork.dump(cat["savedwork"], {"generator": cat["generator"], "build": cat["build"]}))
    if "engine" in cat:
        with open(checked_output(os.path.join(folder, "engine.json")), "w", encoding="utf-8", newline="\n") as f:
            f.write(enginedoc.dump(cat["engine"], {"generator": cat["generator"], "build": cat["build"]}))
    if "lua" in cat:
        with open(checked_output(os.path.join(folder, "lua.json")), "w", encoding="utf-8", newline="\n") as f:
            f.write(luadoc.dump(cat["lua"], {"generator": cat["generator"], "build": cat["build"]}))
    rpath = checked_output(os.path.join(folder, "report.md"))
    with open(rpath, "w", encoding="utf-8", newline="\n") as f:
        f.write(report_md(cat))
    return jpath, rpath


def report_md(cat: Dict) -> str:
    b, s = cat["build"], cat["stats"]
    viol = slot_violations(cat)
    top = sorted(cat["classes"], key=lambda c: -c["size"])[:15]
    lines = [
        f"# Class catalog: {b['name']}",
        "",
        f"Generated by {cat['generator']} from {b['label']} "
        f"(SHA-256 `{b['sha256']}`, {b['file_size']:,} bytes, image base `{b['image_base']}`).",
        "",
        "## Counts",
        "",
        "| What | Count |",
        "| --- | --- |",
        f"| Classes | {s['classes']} |",
        f"| Found by record shape | {s['found_by_shape']} |",
        f"| Found only as a parent (abstract chains) | {s['found_by_parent_closure']} |",
        f"| Abstract (no constructor) | {s['abstract']} |",
        f"| Roots | {len(s['roots'])}: {', '.join(s['roots'])} |",
        f"| Duplicate names | {len(s['duplicates'])} |",
        f"| Parents not found | {len(s['unresolved_parents'])} |",
        f"| Child smaller than parent | {len(s['size_violations'])} |",
        f"| Vtables by status | {', '.join(f'{k} {v}' for k, v in sorted(s['vtables'].items()))} |",
        f"| Table ends | {', '.join(f'{k} {v}' for k, v in sorted(s['vtable_end_reasons'].items()))} |",
        f"| Child table shorter than its parent's | {len(viol)} |",
        f"| Slot 0 a deleting destructor that frees its class's size | "
        f"{sum(1 for c in cat['classes'] if c['vtable'].get('destructor'))} of "
        f"{sum(1 for c in cat['classes'] if has_table(c))} tables (recovered ones included) |",
        f"| Table entries other than the nearest ancestor's table's (overrides, before inference) | "
        f"{sum(len(v) for v in direct(view({c['name']: c for c in cat['classes']})).values())} in "
        f"{len(direct(view({c['name']: c for c in cat['classes']})))} classes |",
        f"| Abstract classes' tables recovered from their descendants' constructors and destructors | "
        f"{', '.join(s.get('abstract_tables', {}).get('recovered', [])) or 'none'} "
        f"({len(s.get('abstract_tables', {}).get('recovered', []))} of {s['abstract']}) |",
        f"| C++ bases other than the ClassDef parent (the class's constructor and destructor store "
        f"their tables) | {_bases_md(s)} |",
        f"| Tables no class owns that may lie between a class and its C++ base (its overrides "
        f"undecided) | {_unlisted_md(s)} |",
        "",
        "## Concrete classes with no table read",
        "",
        ", ".join(s["vtables_unresolved"]) or "none",
        "",
        "## Largest classes",
        "",
        "| Class | Size | Parent | Slots |",
        "| --- | --- | --- | --- |",
    ]
    for c in top:
        lines.append(f"| {c['name']} | {c['size']:#x} ({c['size']:,}) | {c['parent'] or '-'} | "
                     f"{c['vtable']['slot_count'] if c['vtable']['slot_count'] else '-'} |")
    bs = s.get("bindings")
    if bs:
        ctl = bs["controls"]
        lines += [
            "",
            "## Lua bindings",
            "",
            "| What | Count |",
            "| --- | --- |",
            f"| Handlers (one per class method) | {bs['handlers']} |",
            f"| Script classes | {bs['classes']} |",
            f"| Argument-check helper(s) | {', '.join(bs['arg_check_helpers'])} |",
            f"| Methods with a proven `self` (cast to a ClassDef class) | {bs['with_self']} |",
            f"| ... touching `self` fields | {bs['touching_fields']} |",
            f"| ... calling `self` virtual slots | {bs['calling_virtuals']} |",
            f"| Casts unrelated to the method's class, treated as arguments | {bs['self_dropped_unrelated']} |",
            f"| CONTROL: fields outside their self class | {len(ctl['fields_outside_class'])} of {ctl['fields_checked']} |",
            f"| CONTROL: slots outside their self table | {len(ctl['slots_outside_table'])} of {ctl['slots_checked']} |",
            f"| CONTROL: handlers returning other than their declared result count | "
            f"{len(ctl['results_mismatched'])} of {ctl['results_checked']} |",
        ]
    lines += _helpers_md(cat.get("lua_helpers"))
    if cat.get("arguments"):
        lines += arguments_md(cat["arguments"])
    if cat.get("fields"):
        lines += fields.report_lines(cat["fields"])
    if cat.get("pointers"):
        lines += pointed.report_lines(cat["pointers"])
    if cat.get("schemas"):
        lines += schemas.report_lines(cat["schemas"])
    if cat.get("schemas") and cat.get("database"):
        lines += database.report_lines(cat["database"], cat["schemas"]["types"])
    if cat.get("saved"):
        lines += saved.report_lines(cat["saved"])
    if cat.get("savedwork"):
        lines += savedwork.report_lines(cat["savedwork"])
    if cat.get("engine"):
        lines += enginedoc.report_lines(cat["engine"])
    if cat.get("lua"):
        lines += luadoc.report_lines(cat["lua"])
    lines.append("")
    return "\n".join(lines)


def _helpers_md(h: Optional[Dict]) -> List[str]:
    if not h:
        return []
    names = ", ".join(f"{k} {v}" for k, v in h["type_names"]["by_tag"].items())
    lines = ["", "## Lua helpers (lua_helpers.json)", "",
             f"Every helper at least {h['min_users']} handlers call is classified from its own code; "
             f"{len(h['listed'])} helpers called by fewer are listed with their use counts.", "",
             "| What | Value |", "| --- | --- |",
             f"| Type names, by tag (read from the exe) | {names} |",
             f"| Type-error function | {', '.join(h['type_error'])} |",
             f"| Helpers by kind | {', '.join(f'{k} {v}' for k, v in h['counts'].items())} |"]
    hc = h.get("handler_control")
    if hc:
        never = hc.get("never_return", [])
        lines.append(f"| CONTROL: handlers whose effect across calls is not results - arguments | "
                     f"{len(hc['mismatched'])} of {hc['checked']} ({hc['unknown']} not determined; "
                     f"never returning: {', '.join(never) if never else 'none'}) |")
    lines += ["", "| Helper | Handlers | Kind | Tag | Lua type | C type | Register | Slots |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for x in h["helpers"]:
        if x["kind"] in ("fetch", "push", "stack"):
            tag = x.get("tag")
            if tag is None and x.get("tags"):
                tag = ", ".join(str(t) for t in x["tags"])
            slots = x.get("slots")
            lines.append(f"| {x['helper']} | {x['users']} | {x['kind']}"
                         f"{' (through calls)' if x.get('through_calls') else ''} | "
                         f"{'-' if tag is None else tag} | {x.get('lua_type') or '-'} | "
                         f"{x.get('c_type') or '-'} | {x.get('register') or '-'} | "
                         f"{'-' if not slots else ', '.join(f'{v:+d}' for v in slots)} |")
    forms = [x for x in h["helpers"] if x.get("form")]
    if forms:
        lines += ["", "Forms read through calls: " + "; ".join(_form_md(x) for x in forms)]
    casts = [x for x in h["helpers"] if x["kind"] == "cast"]
    lines += ["", f"Casts ({len(casts)}): the object in rax, or null. "
              + "; ".join(f"{x['helper']} {x['class']}" + (f" (tag {x['tag']})" if x.get("tag") is not None else "")
                          for x in casts)]
    shared = [x for x in h["helpers"] if x["kind"] == "shared"]
    if shared:
        lines += ["", f"Shared method bodies ({len(shared)}), which fetch their own arguments: "
                  + "; ".join(f"{x['helper']} (with {', '.join(x['fetches'])})" for x in shared)]
    raisers = [x for x in h["helpers"] if x["kind"] == "raises"]
    if raisers:
        lines += ["", f"Raise a Lua error on every path ({len(raisers)}): "
                  + "; ".join(f"{x['helper']} ({x['users']} handlers)" for x in raisers)]
    rest = [x for x in h["helpers"] if x["kind"] == "unclassified"]
    if not rest:
        return lines + ["", "Unclassified: none."]
    lines += ["", f"Unclassified ({len(rest)}):", ""]
    lines += [f"- {x['helper']} ({x['users']} handlers): {x['reason']}" for x in rest]
    return lines


def _form_md(x: Dict) -> str:
    """One helper's form, in words."""
    f, out = x["form"], f"{x['helper']} {x['form']}"
    if f == "object":
        return (f"{out} (the object in {x['register']}, the script class name in {x['class_name']}; "
                f"a null object, or one not of that class, gets the class's \"{x['otherwise']}\")")
    if f == "record":
        mt = f", metatable {x['metatable']}" if x.get("metatable") else ""
        return f"{out} (the record in {x['register']}: fields 1 and 2 as light userdata{mt})"
    if f == "list":
        e = x["element"]
        return (f"{out} (the container in {x['register']}: a {x['list']} of the object at element + "
                f"{e['offset']} as {e['class_name']}, {e['stride']}-byte elements)")
    if f == "format":
        return f"{out} (the format in {x['register']}, its values after it)"
    return out


def _neutral(b: Dict) -> Tuple:
    """The parts of a binding that must not depend on the build."""
    return (b["self_class"], tuple(b["vslots"]),
            tuple(sorted((k, tuple(v)) for k, v in b["fields"].items())),
            tuple(tuple(p) for p in b["paths"]), b["lua_args"], b["lua_results"],
            tuple(b["handler_returns"]))


def compare_bindings(a: Dict, b: Dict) -> Dict:
    ka = {(x["class"], x["member"]): x for x in a.get("bindings", [])}
    kb = {(x["class"], x["member"]): x for x in b.get("bindings", [])}
    both = sorted(set(ka) & set(kb))
    diff = [f"{c}:{m}" for c, m in both if _neutral(ka[(c, m)]) != _neutral(kb[(c, m)])]
    return {"both": len(both), "only_a": sorted(f"{c}:{m}" for c, m in set(ka) - set(kb)),
            "only_b": sorted(f"{c}:{m}" for c, m in set(kb) - set(ka)), "differ": diff}


def compare(a: Dict, b: Dict) -> Dict:
    """Do two builds agree on everything that should not depend on the build?"""
    ca = {c["name"]: c for c in a["classes"]}
    cb = {c["name"]: c for c in b["classes"]}
    both = sorted(set(ca) & set(cb))
    same = ("parent", "size", "flags", "abstract", "create_hook", "unknown30", "registered")
    mism: Dict[str, List[str]] = {f: [] for f in same + ("cpp_base", "slot_count", "destructor", "overrides")}
    slot_pairs = 0
    oa, ob = direct(view(ca)), direct(view(cb))
    for n in both:
        for f in same:
            if ca[n].get(f) != cb[n].get(f):
                mism[f].append(n)
        # the C++ base the chains prove, and how many unowned tables lie under it
        if ((ca[n].get("cpp_base") or {}).get("name"), len(ca[n].get("unlisted_bases", []))) != \
                ((cb[n].get("cpp_base") or {}).get("name"), len(cb[n].get("unlisted_bases", []))):
            mism["cpp_base"].append(n)
        sa, sb = ca[n]["vtable"]["slot_count"], cb[n]["vtable"]["slot_count"]
        if sa and sb:
            slot_pairs += 1
            if sa != sb:
                mism["slot_count"].append(n)
            if bool(ca[n]["vtable"].get("destructor")) != bool(cb[n]["vtable"].get("destructor")):
                mism["destructor"].append(n)
            if oa.get(n) != ob.get(n):
                mism["overrides"].append(n)
    out = {
        "a": a["build"]["name"], "b": b["build"]["name"],
        "only_a": sorted(set(ca) - set(cb)), "only_b": sorted(set(cb) - set(ca)),
        "both": len(both), "slot_pairs": slot_pairs,
        "mismatches": {k: v for k, v in mism.items()},
        "agree": not any(mism.values()) and not (set(ca) ^ set(cb)),
    }
    if "bindings" in a and "bindings" in b:
        rb = compare_bindings(a, b)
        out["bindings"] = rb
        out["agree"] = out["agree"] and not (rb["differ"] or rb["only_a"] or rb["only_b"])
        if "lua_helpers" in a and "lua_helpers" in b:
            rh = compare_by_handler(a, b)
            out["lua_helpers"] = rh
            out["agree"] = out["agree"] and not rh["differ"]
        if "arguments" in a and "arguments" in b:
            ra = compare_arguments(a, b)
            out["arguments"] = ra
            out["agree"] = out["agree"] and not ra["differ"] and ra["globals_agree"] and ra["registry_agree"] \
                and ra.get("members_agree", True) and ra.get("functions_agree", True) \
                and ra.get("properties_agree", True) and ra.get("slot_params_agree", True) \
                and ra.get("accessors_agree", True) and ra.get("diagnostics_agree", True)
    if "fields" in a and "fields" in b:
        out["fields"] = fields.compare(a["fields"], b["fields"])
        out["agree"] = out["agree"] and not out["fields"]["differ"]
    if "pointers" in a and "pointers" in b:
        out["pointers"] = pointed.compare(a["pointers"], b["pointers"])
        out["agree"] = out["agree"] and not any(out["pointers"][k] for k in ("differ", "objects", "references", "lists"))
    if "fields" in out and "pointers" in out:
        out["arrays"] = [x for k in ("fields", "pointers") for x in arrays.differ({"a": a[k], "b": b[k]})]
        out["agree"] = out["agree"] and not out["arrays"]
    if "schemas" in a and "schemas" in b:
        out["schemas"] = schemas.compare(a["schemas"], b["schemas"])
        out["agree"] = out["agree"] and not out["schemas"]["differ"]
    if "database" in a and "database" in b:
        out["database"] = database.compare_line(a["database"], b["database"])
        out["agree"] = out["agree"] and database.agree(a["database"], b["database"])
    if "saved" in a and "saved" in b:
        out["saved"] = saved.compare_line(a["saved"], b["saved"])
        out["agree"] = out["agree"] and not saved.agreed({"a": a["saved"], "b": b["saved"]})[1]
    if "savedwork" in a and "savedwork" in b:
        out["savedwork"] = savedwork.compare(a["savedwork"], b["savedwork"])
        out["agree"] = out["agree"] and not out["savedwork"]["differ"]
    if "engine" in a and "engine" in b:
        out["engine"] = enginedoc.compare(a["engine"], b["engine"])
        out["agree"] = out["agree"] and not out["engine"]["differ"]
    if "lua" in a and "lua" in b:
        out["lua"] = luadoc.compare(a["lua"], b["lua"])
        out["agree"] = out["agree"] and not out["lua"]["differ"]
    if all("said" in (c.get("arguments") or {}) for c in (a, b)):
        out["said"] = said.compare(a, b)
        out["agree"] = out["agree"] and not out["said"]["differ"]
    if all("records" in (c.get("arguments") or {}) for c in (a, b)):
        out["records"] = recordparams.compare(a, b)
        out["agree"] = out["agree"] and not out["records"]["differ"]
    return out


def compare_md(r: Dict) -> str:
    lines = [f"# Cross-build check: {r['a']} vs {r['b']}", "",
             "Layouts come from the same source code, so every field below must agree. A "
             "disagreement is a reader bug until shown otherwise.", "",
             "| Check | Result |", "| --- | --- |",
             f"| Classes in both | {r['both']} |",
             f"| Only in {r['a']} | {len(r['only_a'])} {', '.join(r['only_a'][:10])} |",
             f"| Only in {r['b']} | {len(r['only_b'])} {', '.join(r['only_b'][:10])} |"]
    for k, v in r["mismatches"].items():
        denom = r["slot_pairs"] if k in ("slot_count", "destructor", "overrides") else r["both"]
        lines.append(f"| {k} differs | {len(v)} of {denom} {', '.join(v[:10])} |")
    rb = r.get("bindings")
    if rb:
        lines += [f"| Lua bindings in both | {rb['both']} |",
                  f"| Bindings only in {r['a']} | {len(rb['only_a'])} {', '.join(rb['only_a'][:8])} |",
                  f"| Bindings only in {r['b']} | {len(rb['only_b'])} {', '.join(rb['only_b'][:8])} |",
                  f"| Bindings that decode differently (self, slots, fields, paths, argument counts) | "
                  f"{len(rb['differ'])} of {rb['both']} {', '.join(rb['differ'][:8])} |"]
    rh = r.get("lua_helpers")
    if rh:
        lines += [f"| Lua helper calls classified differently, paired by handler | "
                  f"{len(rh['differ'])} of {rh['handlers']} handlers ({rh['calls']} calls) "
                  f"{', '.join(rh['differ'][:8])} |"]
    ra = r.get("arguments")
    if ra:
        lines += [f"| Bindings whose arguments go elsewhere (status, fetch, targets, parameters) | "
                  f"{len(ra['differ'])} of {ra['bindings']} {', '.join(ra['differ'][:8])} |",
                  f"| Globals the bindings read, resolved alike (status, slots, size, stores, record name) | "
                  f"{'yes' if ra['globals_agree'] else 'no'} |",
                  f"| Script classes' None, read alike (references, each metatable's types, reads typed) | "
                  f"{'yes' if ra['registry_agree'] else 'no'} |",
                  f"| Member pointers and inner objects of ClassDef classes (roadmap 3.4), and the one class each holds, alike | "
                  f"{'yes' if ra.get('members_agree', True) else 'no'} |",
                  f"| Non-virtual methods and free functions Lua reaches, named and typed alike (roadmap 1.7, 3.10) | "
                  f"{'yes' if ra.get('functions_agree', True) else 'no'} |",
                  f"| Fields named by the property their class's reader fills them with, alike (roadmap 3.6) | "
                  f"{'yes' if ra.get('properties_agree', True) else 'no'} |",
                  f"| What the implementations of virtual accessors return and store, alike (roadmap 3.6) | "
                  f"{'yes' if ra.get('accessors_agree', True) else 'no'} |",
                  f"| Classes, members and singletons the exe's own texts name, alike (roadmap 3.12) | "
                  f"{'yes' if ra.get('diagnostics_agree', True) else 'no'} |",
                  f"| What each class's table functions read of their parameters, alike per class and slot "
                  f"(roadmap 3.11) | {'yes' if ra.get('slot_params_agree', True) else 'no'}"
                  + "".join(f"; {d}" for d in ra.get("slot_params_differ", [])[:8]) + " |"]
    ri = r.get("inheritance")
    if ri:
        lines += [f"| Classes whose overrides or undecided slots, or abstract floors, differ | "
                  f"{len(ri['differ'])} of {ri['compared']} {', '.join(ri['differ'][:8])} |"]
    rs = r.get("signatures")
    if rs:
        lines += [f"| Named slots whose signature differs (return type, parameters, status) | "
                  f"{len(rs['differ'])} of {rs['compared']} {', '.join(rs['differ'][:8])} |"]
    ru = r.get("unnamed")
    if ru:
        lines += [f"| Unnamed slots of which the code proves something else (parameters, return type, proof) | "
                  f"{len(ru['differ'])} of {ru['compared']} {', '.join(ru['differ'][:8])} |"]
    rf = r.get("fields")
    if rf:
        n = rf["alike"] + len(rf["fuller"]) + len(rf["differ"])
        lines += [f"| Fields the classes' own functions use, the builds against each other (width, kind, sign: roadmap "
                  f"3.13) | {len(rf['differ'])} of {n} {', '.join(rf['differ'][:8])} |",
                  f"| ... one build showing more of the kind than the other | {len(rf['fuller'])} {', '.join(rf['fuller'][:8])} |",
                  f"| ... whose width one build alone proves | {len(rf['one'])} {', '.join(rf['one'][:8])} |"]
    rp = r.get("pointers")
    if rp:
        lines += [f"| Pointers that lead to another object, or one of another class (roadmap 3.14) | "
                  f"{len(rp['objects'])} {', '.join(rp['objects'][:8])} |",
                  f"| References on one build alone, or of another type (roadmap 3.18) | {len(rp['references'])} {', '.join(rp['references'][:8])} |",
                  f"| Lists that grow, read otherwise on one build (roadmap 3.18) | {len(rp['lists'])} {'; '.join(rp['lists'][:8])} |",
                  f"| Fields of what they lead to, the builds against each other | {len(rp['differ'])} of "
                  f"{rp['alike'] + len(rp['fuller']) + len(rp['differ'])} {', '.join(rp['differ'][:8])} |"]
    if "arrays" in r:
        lines.append(f"| Arrays in place on one build alone, or of another length or width (roadmap 3.18) | {len(r['arrays'])} {', '.join(r['arrays'][:8])} |")
    if r.get("schemas"):
        lines += schemas.compare_lines(r["schemas"])
    if r.get("database"):
        lines.append(r["database"])
    if r.get("saved"):
        lines.append(r["saved"])
    if r.get("savedwork"):
        lines.append(savedwork.compare_line(r["savedwork"]))
    if r.get("engine"):
        lines.append(enginedoc.compare_line(r["engine"]))
    if r.get("lua"):
        lines.append(luadoc.compare_line(r["lua"]))
    if r.get("said"):
        lines.append(said.compare_line(r["said"]))
    if r.get("records"):
        lines.append(recordparams.compare_line(r["records"]))
    if r.get("addresses"):
        from .addresses import compare_lines
        lines += compare_lines(r["addresses"], r["a"], r["b"])
    lines += ["", f"Overall: {'AGREE' if r['agree'] else 'DISAGREE'}", ""]
    return "\n".join(lines)
