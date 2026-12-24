# SPDX-License-Identifier: MIT
"""The state tables of README.md and ROADMAP.md say what the data says: each row below is found by how it begins, and must
hold every phrase made here from data/. A count that moves with a scan fails until the documents follow."""

import collections
import json
import os
import re

import pytest

from sdkgen import arrays, fields, pointed
from tools.mutants import MUTANTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ("steam-1.21", "gog-1.21")


def _text(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def _load(build, name):
    return json.loads(_text(f"data/{build}/{name}.json"))


def _both(n):
    return f"{n:,} / {n:,}"


@pytest.fixture(scope="module")
def counts():
    """What the rows count, from the data of both builds (the comparison holds the builds to each other)."""
    steam = {n: _load(BUILDS[0], n) for n in ("arguments", "addresses", "bindings", "classes", "engine", "lua", "savedwork", "saved", "schemas")}
    pair = {n: {b: _load(b, n) for b in BUILDS} for n in ("fields", "pointers")}
    derived, bindings = _text(f"data/{BUILDS[0]}/derived.md"), steam["arguments"]["bindings"]

    def section(head):
        return [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", re.search(rf"^## {head}.*\((\d.*)\)$", derived, re.M)[1])]
    behind = pointed.together(pair["pointers"])
    typed = [o for o in behind.values() if o["is"]]
    own = fields.agreed(pair["fields"])
    kinds = collections.Counter(f["kind"] for of in own.values() for f in of.values())
    slots = [s for o in steam["engine"]["objects"] for t in o["tables"] for s in t["slots"]]
    results = steam["arguments"]["results_control"]
    return {
        "classes": len(steam["classes"]["classes"]), "tables": sum(c["vtable"]["status"] in ("resolved", "recovered") for c in steam["classes"]["classes"]),
        "handlers": len(bindings), "script": len({b["class"] for b in bindings}), "arguments": sum(b["lua_args"] for b in bindings),
        "self": sum(a["status"] == "self" for b in bindings for a in b["args"].values()), "results": results["results"], "valued": results["valued"],
        "named": section("Signatures of the named slots"), "unnamed": section("Signatures the code proves of the unnamed slots"),
        "methods": section("Non-virtual methods Lua reaches"), "free": section("Free functions static Lua functions name"),
        "accessors": section("Members named by accessor bindings")[0], "views": section("Fields of what members point to"),
        "tables_in": section("Table pointers the classes' methods store")[0], "filled": section("Members their class's constructor fills")[0],
        "ids": len(steam["addresses"]["ids"]), "lua_ids": sum(n.startswith("Lua:") for n in steam["addresses"]["ids"]),
        "fields": sum(kinds.values()), "kinds": kinds, "field_classes": len(own), "pointers": sum(len(o["pointers"]) for o in behind.values()),
        "objects": len(behind), "typed": len(typed), "typed_pointers": sum(len(o["pointers"]) for o in typed),
        "whole": sum(bool(o["whole"]) for o in behind.values()), "deep": sum(1 for o in behind.values() for at in o["fields"] if at >= 0),
        "references": len(pair["pointers"][BUILDS[0]]["references"]), "lists": len(pair["pointers"][BUILDS[0]]["lists"]),
        "arrays": sum(len(x) for n in pair for x in arrays.agreed(pair[n]).values()), "records": section("Pointers to records of the database"),
        "engine": (len(steam["engine"]["objects"]), sum(len(o["tables"]) for o in steam["engine"]["objects"]), len(slots)),
        "lua": (len(steam["lua"]["classes"]), sum(len(c["functions"]) for c in steam["lua"]["classes"].values()), len(steam["lua"]["records"]), len(steam["lua"]["globals"])),
        "saved": len(steam["saved"]["objects"]), "work": {k: len(steam["savedwork"][k]) for k in ("lists", "grown", "references", "arrays", "sizes", "held")},
        "types": len(steam["schemas"]["types"]), "enums": len(steam["schemas"]["enums"]), "values": sum(len(e["values"]) for e in steam["schemas"]["enums"]),
    }


def rows(c):
    """(document, how its row begins, what it must say)."""
    k, (objects, tables, slots), (registered, functions, records, plain) = c["kinds"], c["engine"], c["lua"]
    named = c["accessors"] + 4 + 1                      # four by hand with checked proofs, one seen in the game (facts/members.json)
    agree = [f"{_both(c['classes'])} classes", f"{_both(c['tables'])} slot counts", f"{_both(c['handlers'])} methods", f"{_both(c['named'][0])} named and {_both(c['unnamed'][0])} unnamed slots",
             f"{_both(c['methods'][0])} non-virtual methods", f"{_both(c['free'][0])} free functions", f"{_both(c['saved'])} saved objects", f"{_both(c['ids'])} address IDs",
             f"{_both(objects)} objects of the engine's and their {_both(slots)} functions", f"{_both(c['fields'])} fields' widths", f"{_both(c['objects'])} kinds of object", f"with {c['deep']:,} fields alike",
             f"{_both(c['whole'])} objects' exact lengths", f"{_both(c['references'])} references", f"{_both(c['arrays'])} arrays in place", f"{_both(c['lists'])} lists that grow",
             f"{_both(c['types'])} types of record and {_both(c['enums'])} enums"]
    unnamed = c["unnamed"]
    return [
        ("README.md", "| Lua script methods decoded", [f"{c['handlers']:,} handlers in {c['script']} script classes"]),
        ("README.md", "| Lua arguments traced", [f"all {c['arguments']:,} arguments of the {c['handlers']:,} handlers"]),
        ("README.md", "| Lua results traced", [f"all {c['results']} results", f"known on every path for {c['valued']}"]),
        ("README.md", "| Virtual functions named", [f"| {c['named'][0]}: "]),
        ("README.md", "| Virtual signatures", [f"the {c['named'][0]} named slots: {c['named'][1]} proven whole", f"{c['named'][2]} with proven parameters"]),
        ("README.md", "| Unnamed virtual functions' signatures", [f"of the {unnamed[0]} unnamed slots, {unnamed[1]} with the parameters and the return type", f"{unnamed[2]} more with the parameters", f"{unnamed[3]} open"]),
        ("README.md", "| Members named", [f"| {named}: ", f"{c['views'][0]} fields of what {c['views'][1]} members point to", f"{c['filled']} members their class's constructor fills"]),
        ("README.md", "| Fields declared by offset", [f"{k[None]:,} of the {c['fields']:,} fields"]),
        ("README.md", "| The game's own Lua", [f"{functions:,} functions and {records} tables of records"]),
        ("README.md", "| Address IDs", [f"| {c['ids']:,} on each build"]),
        ("README.md", "| Steam and GOG agree", agree),
        ("ROADMAP.md", "| Classes: name", [f"| {c['classes']} ("]),
        ("ROADMAP.md", "| Lua handlers decoded", [f"| {c['handlers']:,} in {c['script']} script classes; `self` proven for {c['self']:,}"]),
        ("ROADMAP.md", "| Lua arguments", [f"all {c['arguments']:,} arguments of the {c['handlers']:,} handlers"]),
        ("ROADMAP.md", "| Virtual functions named", [f"| {c['named'][0]} (", f"{c['named'][1]} signatures proven whole, {c['named'][2]} with proven parameters"]),
        ("ROADMAP.md", "| Virtual functions without a name", [f"| {unnamed[0]}: {unnamed[1]} signatures proven whole by the game's code, {unnamed[2]} with proven parameters, {unnamed[3]} open"]),
        ("ROADMAP.md", "| Non-virtual methods named", [f"| {c['methods'][0]}, ", f"{c['methods'][1]} signatures proven whole, {c['methods'][2]} with proven parameters", f"{c['methods'][3]} unproven"]),
        ("ROADMAP.md", "| Members named", [f"| {named} (", f"{c['tables_in']} table pointers", f"{c['views'][0]} fields of what {c['views'][1]} members point to", f"{c['filled']} members their class's constructor fills"]),
        ("ROADMAP.md", "| Fields declared by offset", [f"{c['fields']:,} fields in {c['field_classes']} classes are proven so ({k['pointer']:,} pointers, {k['float']} floats, {k['double']} doubles, {k['integer']} integers, "
                                                       f"{k['flag']} flags, {k[None]:,} of a proven width alone)"]),
        ("ROADMAP.md", "| What the pointers point to", [f"{c['pointers']:,} pointers lead to {c['objects']:,} kinds of object, {c['typed']} of them of a ClassDef class ({c['typed_pointers']} pointers), {c['whole']} of an exact length",
                                                        f"{c['deep']:,} fields of them"]),
        ("ROADMAP.md", "| Lists that grow", [f"| {c['lists']}, "]),
        ("ROADMAP.md", "| The database's records as C++", ["{} pointers lead to records, {} of them of {} types".format(*c["records"])]),
        ("ROADMAP.md", "| The game's database", [f"{c['types']:,} types of record", f"{c['enums']} enums with {c['values']:,} values"]),
        ("ROADMAP.md", "| The objects the game saves", [f"| {c['saved']}, with ", "{lists} lists beside the save code's own, {grown} of all".format(**c["work"]), "{references} references and lists of them, {arrays} arrays".format(**c["work"]),
                                                        "{sizes} objects' sizes".format(**c["work"]), "{held} pointers".format(**c["work"])]),
        ("ROADMAP.md", "| The engine's interfaces", [f"| {objects} objects", f"with {tables} tables of {slots:,} functions"]),
        ("ROADMAP.md", "| The game's Lua", [f"{registered - 17} classes, 17 libraries, {functions:,} functions, {records} tables of records and {plain} global functions"]),
        ("ROADMAP.md", "| Address IDs", [f"| {c['ids']:,} on each build", f"{c['lua_ids']} for the game's Lua"]),
        ("ROADMAP.md", "| Steam / GOG agreement", agree),
        ("ROADMAP.md", "| Tests |", [f"{len(MUTANTS):,} / {len(MUTANTS):,} mutants killed"]),
    ]


def wrong(want, texts):
    """The phrases a row does not hold, and the rows that are not there once."""
    out = []
    for name, start, phrases in want:
        found = [line for line in texts[name].splitlines() if line.startswith(start)]
        if len(found) != 1:
            out.append(f"{name}: {len(found)} rows begin with {start!r}")
            continue
        out += [f"{name}, {start!r} does not say {p!r}" for p in phrases if p not in found[0]]
    return out


def test_the_tables_say_what_the_data_says(counts):
    want = rows(counts)
    texts = {name: _text(name) for name in ("README.md", "ROADMAP.md")}
    assert wrong(want, texts) == []
    # each phrase is looked for: with any one of them taken out of its row, the check says so
    for name, start, phrases in want:
        for p in phrases:
            line = next(x for x in texts[name].splitlines() if x.startswith(start))
            assert wrong(want, {**texts, name: texts[name].replace(line, line.replace(p, "?"))}) != [], p
    assert wrong([("README.md", "| No such row", ["1"])], texts) == ["README.md: 0 rows begin with '| No such row'"]


def test_the_readmes_gaps_and_layout_are_todays(counts):
    text = _text("README.md")
    named, unnamed = counts["named"], counts["unnamed"]
    assert f"{named[2]} of the {named[0]} named slots lack a proven return type" in text and f"{unnamed[3]} of the {unnamed[0]} unnamed slots have no signature" in text
    assert f"{counts['methods'][0]} are named and typed, with stable IDs, {counts['methods'][1] + counts['methods'][2]} declared callable" in text
    assert f"{counts['kinds'][None]:,} fields have a proven width and no proven kind" in text
    layout = re.search(r"^sdkgen/ +the generator: (.*?)^facts/", text, re.M | re.S)[1]
    modules = {f[:-3] for f in os.listdir(os.path.join(ROOT, "sdkgen")) if f.endswith(".py") and not f.startswith("__")}
    assert set(re.findall(r"\w+", layout)) == modules


def test_the_roadmaps_items_are_in_order_and_say_where_they_stand():
    items = re.findall(r"^### (\d+)\.(\d+) (.*)$", _text("ROADMAP.md"), re.M)
    numbers = [(int(a), int(b)) for a, b, _ in items]
    assert numbers == sorted(set(numbers)) and len(numbers) > 25
    said = {f"{a}.{b}": re.search(r"\b(TODO|IN PROGRESS|DONE|BLOCKED|BUILT|MEASURED|after the SDK is complete)\b", t) for a, b, t in items}
    assert [n for n, m in said.items() if m is None] == ["4.4"]          # the criteria for 1.0.0: no work of its own
