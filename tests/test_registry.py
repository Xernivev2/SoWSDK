# SPDX-License-Identifier: MIT
"""The script classes' metatables and their None (sdkgen/registry.py, roadmap 1.4 limit E).

Without an exe: how a store's table is named and how a read of None is typed, on records shaped as
argflow makes them. Against the Steam exe: the references to "None", the registrations' stores and
the reads they type, measured 2026-12-16 (the same on GOG at its own addresses).
"""

import types

import pytest

from sdkgen.registry import KEY, Registry, registry_name, type_reads

REGISTRY = {"by": "registry"}


def read(table, name):
    return {"by": "table read", "table": table, "key": [{"by": "0x408300", "names": [name]}]}


def test_a_registry_read_is_named_by_its_key():
    assert registry_name(read([REGISTRY], "GameBase")) == {"GameBase"}
    assert registry_name(read([{"by": "globals"}], "GameBase")) is None        # another table
    assert registry_name({"by": "table read", "table": [REGISTRY], "key": [{"by": "0x408300"}]}) is None


class _AF:
    """What Registry._names reads of an ArgFlow: records by entry, and the entries a merge of
    paths stands for."""

    def __init__(self, recs, merged):
        self.recs, self.merged = recs, merged

    def records(self, e):
        return self.recs[e]

    def entries_of(self, e):
        return self.merged.get(e, [e])


def test_a_store_table_is_named_by_a_read_or_by_a_store_into_the_registry():
    """luaL_newmetatable's table: the registry's entry when found, the very table it stores there
    when not (not one that only looks the same); nil raises (no store); anything else is no
    registry entry."""
    reg = Registry.__new__(Registry)
    reg.af = _AF({"found": [read([REGISTRY], "X")], "new": [{"by": "inline", "tag": 5}],
                  "lookalike": [{"by": "inline", "tag": 5}], "nil": [{"by": "inline", "tag": 0}],
                  "other": [{"by": "store", "at": "0x10"}]},
                 {"either": ["found", "new"], "either2": ["found", "lookalike"]})
    values = [("new", "X")]                           # the walk stored "new" at registry["X"]
    assert reg._names("found", values) == ["X"]
    assert reg._names("either", values) == ["X"]
    assert reg._names("either2", values) is None      # looks like the table stored, is not it
    assert reg._names("either", []) is None           # the new table stored nowhere the walk saw
    assert reg._names("nil", values) == []
    assert reg._names("other", values) is None


def _row(tables):
    key = [{"by": "0x408300", "names": [KEY]}]
    return {"class": "C", "member": "Cast", "results": [{"position": 1, "pushes": [
        {"by": "table read", "tag": None, "lua_type": None, "table": tables, "key": key}]}]}


def test_a_read_of_none_takes_its_metatables_type():
    reg = {"metatables": {"C": {"tag": 7}, "GameBase": {"tag": 7}, "R": {"tag": 5}},
           "unresolved": [], "unread": []}
    rows = [_row([read([REGISTRY], "C"), read([REGISTRY], "GameBase"), {"by": "inline", "tag": 0}])]
    got = type_reads(rows, reg, {7: "userdata", 5: "table"})
    push = rows[0]["results"][0]["pushes"][0]
    assert got == {"typed": 1, "left": []}
    assert (push["tag"], push["lua_type"], push["metatables"]) == (7, "userdata", ["C", "GameBase"])
    # two types: not typed
    rows = [_row([read([REGISTRY], "C"), read([REGISTRY], "R")])]
    assert type_reads(rows, reg, {})["typed"] == 0
    # a name no registration stores into
    rows = [_row([read([REGISTRY], "Nobody")])]
    assert type_reads(rows, reg, {})["typed"] == 0
    # a table that is no registry entry
    rows = [_row([{"by": "store", "at": "0x10"}])]
    assert type_reads(rows, reg, {})["left"] == ["C:Cast: a table no registry entry names"]
    # a store the walks could not name, or a use they did not read: nothing is typed
    for blocked in ({"unresolved": [{"function": "0x1", "site": "0x2"}]}, {"unread": ["0x1"]}):
        rows = [_row([read([REGISTRY], "C")])]
        assert type_reads(rows, dict(reg, **blocked), {})["typed"] == 0


# -- measured on the Steam exe ----------------------------------------------------------------


def test_the_registry_of_the_steam_exe(steam_registry):
    """Every reference to "None": 130 become Lua strings (the casts' and the object pushes' reads,
    the registrations' stores), 163 escape into C++ (names, hashes, logs). Each object class's
    registration stores a userdata (tag 7) at its metatable's None; each record class's, a table
    (tag 5) or the global WBNullRecord's value; none is unresolved, unread or cut."""
    reg = steam_registry
    assert reg["references"] == {"escapes": 163, "lua": 130}
    assert (reg["unresolved"], reg["unread"], reg["cut"]) == ([], [], [])
    metas = reg["metatables"]
    for name, store in (("AINavMeshObstacle", "0x1b90790"), ("GameBase", "0x1b97998"),
                        ("ParticleSurface", "0xf7a4f0")):
        assert metas[name]["tag"] == 7 and store in {s["function"] for s in metas[name]["stores"]}
    tags = {}
    for m in metas.values():
        tags[tuple(map(str, m["tags"]))] = tags.get(tuple(map(str, m["tags"])), 0) + 1
    assert tags == {("7",): 125, ("5", "None"): 200}
    assert metas["DBAIAlertnessLevel"]["stores"] == [{"function": "0x1b9f69c", "site": "0x563405"}]


def test_the_steam_casts_reads_of_none_are_typed(steam_rows, steam_registry):
    """The 116 results read from a metatable's None (115 casts and ParticleSurface:Serialize) are
    userdata on every path: each cast's own metatable, or GameBase's."""
    assert steam_registry["reads"]["left"] == []
    typed = sorted({f"{r['class']}:{r['member']}" for r in steam_rows for x in r.get("results") or ()
                    for p in x["pushes"] if p.get("metatables")})
    assert len(typed) == 116 and "ParticleSurface:Serialize" in typed
    cast = next(r for r in steam_rows if r["class"] == "AINavMeshObstacle" and r["member"] == "Cast")
    reads = [p for p in cast["results"][0]["pushes"] if p["by"] == "table read"]
    assert reads and all(p["lua_type"] == "userdata" and p["tag"] == 7 for p in reads)
    assert {n for p in reads for n in p["metatables"]} == {"AINavMeshObstacle", "GameBase"}
    # the inlined reader 0xF76BC0: its own registry lookup (the VM's, and the inlined copy of it), and
    # GameBase's when that finds no table (a path the walk takes apart by the constant tested there)
    ps = next(r for r in steam_rows if r["class"] == "ParticleSurface" and r["member"] == "Cast")
    reads = [p for p in ps["results"][0]["pushes"] if p["by"] == "table read"]
    assert {n for p in reads for n in p["metatables"]} == {"ParticleSurface", "GameBase"}
    assert any(t.get("inlined") for p in reads for t in p["table"])
