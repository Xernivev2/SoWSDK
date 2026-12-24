# SPDX-License-Identifier: MIT
"""The game's Lua as the exe has it (sdkgen/scriptapi.py, gamelua.py, luadoc.py, roadmap 3.22): what both exes register with it and what runs it; the
document they make, and how two builds' are compared."""

import copy
import json
import os
import re

import pytest

from sdkgen import gamelua, luadoc, scriptapi
from test_startup import CONST, image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ("steam-1.21", "gog-1.21")


def data(build, name):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.mark.parametrize("build, table", [("steam-1.21", "steam_table"), ("gog-1.21", "gog_table")])
def test_the_games_lua(build, table, request):
    """The committed lua.json is what the generator reads from the exe."""
    from sdkgen.bindings import BindingReader
    from sdkgen.luahelpers import HelperReader
    reader = BindingReader(request.getfixturevalue(table))
    reader._call_sites()
    want = data(build, "lua")
    got = luadoc.read(reader, HelperReader(reader), data(build, "lua_helpers")["helpers"], data(build, "bindings")["bindings"],
                      data(build, "database")["categories"], data(build, "classes")["classes"])
    got = json.loads(json.dumps(got))
    assert set(got) == set(want) - {"generator", "build"}
    for k in got:
        assert got[k] == want[k], k


@pytest.mark.parametrize("build", BUILDS)
def test_control_every_side_agrees(build):
    """No call that registers a class, its records or a function is left unread; every script function found by its handler is registered, with
    that handler; every category a script function looks a record up in has a table, and every class of records the registry names."""
    d, arguments = data(build, "lua"), data(build, "arguments")
    assert d["unread"] == [] == d["against_handlers"]["only_found"] == d["against_handlers"]["other_handler"]
    assert (len(d["classes"]), len(luadoc.functions(d)), len(d["records"]), len(d["globals"])) == (147, 1604, 200, 14)
    asked = {a["fetch"]["category"] for r in arguments["bindings"] for a in r["args"].values() if (a.get("fetch") or {}).get("category")}
    assert len(asked) == 153 and asked <= set(d["records"].values()) <= set(data(build, "database")["categories"])
    tags = {c: r["tag"] for c, r in arguments["registry"]["metatables"].items()}              # what a class's None is (registry.py)
    assert {c for c, t in tags.items() if t != 7} == set(d["records"]) and {c for c, t in tags.items() if t == 7} <= set(d["classes"])


def test_the_builds_agree():
    a, b = (data(build, "lua") for build in BUILDS)
    assert luadoc.compare(a, b) == {"classes": 147, "functions": 1604, "differ": []}
    assert "0 of 147 classes (1604 functions) differ" in luadoc.compare_line(luadoc.compare(a, b))
    assert {k: {x: r[x] for x in ("lua_args", "lua_results")} for k, r in a["others"].items()} == {k: {x: r[x] for x in ("lua_args", "lua_results")} for k, r in b["others"].items()}


def test_a_difference_is_named():
    """Another offset on the way to the state, a function one build lacks, another base, a table of other records, a global function: each by its name."""
    a = data("steam-1.21", "lua")

    def differ(change):
        b = copy.deepcopy(a)
        change(b)
        return luadoc.compare(a, b)["differ"]
    assert differ(lambda b: b.update(options="0x568")) == ["options"] and differ(lambda b: b["state"].update(manager="0x6cf0")) == ["manager"]
    assert differ(lambda b: b["state"].update(state="0x60")) == ["state"] and differ(lambda b: b["api"].pop("Call")) == ["Call"]
    assert differ(lambda b: b["classes"]["NPC"]["functions"].pop("GetFollowers")) == ["NPC"] and differ(lambda b: b["classes"]["NPC"].update(base="GameBase")) == ["NPC"]
    assert differ(lambda b: b["classes"].pop("Math")) == ["Math"] and differ(lambda b: b["records"].update(DBQuest="Combat/Buffs")) == ["DBQuest"]
    assert differ(lambda b: b["globals"].pop("WBNullObject")) == ["WBNullObject"] and differ(lambda b: b["unread"].append("0x10")) == ["0x10 read on no run"]
    assert differ(lambda b: b["state"].update({"global": "0x10"})) == []                 # an address: each build has its own


def test_registered_and_found():
    """What the game registers against the handlers found by their own names."""
    api = {"classes": {"A": {"functions": {"One": "0x1", "Two": "0x2", "Three": "0x3"}}}}
    found = [{"class": "A", "member": m, "handler": h} for m, h in (("One", "0x1"), ("Two", "0x9"), ("Four", "0x4"))]
    assert scriptapi.against(api, found) == {"only_registered": ["A:Three"], "only_found": ["A:Four"], "other_handler": ["A:Two"]}


def test_the_address_ids():
    """The functions that run Lua, the global its state is found from, and the table of an object's handle."""
    d = data("gog-1.21", "lua")
    ids = luadoc.ids(d)
    assert len(ids) == 13 and ids["Lua:Load"] == "0x55d6e0" and ids["Lua:Game"] == "0x26ff1c0" and ids["Lua:Handle"] == "0x1dcde38"
    assert {k: v for k, v in data("gog-1.21", "addresses")["ids"].items() if k.startswith("Lua:")} == ids
    assert set(luadoc.POINTERS) <= set(ids)


def test_the_report():
    text = "\n".join(luadoc.report_lines(data("steam-1.21", "lua")))
    assert "| Script classes the game registers | 130 |" in text and "| Functions | 1604 |" in text and "| Tables of a category's records, by their names | 200 |" in text
    assert re.search(r"Libraries \(functions with no object\) \| 17: .*Math.*System", text) and "| Global functions of the game's own | 14: LithLoadScriptId, " in text
    assert "The Lua state: [[[0x26ffaa8] + 0x6ce8] + 0x58]." in text and "Load 0x55b920" in text


def test_the_handlers_most_used():
    """The bridge takes of each kind of helper the first the list has, the one most handlers use; one that is missing is named."""
    rows = [{"helper": "0x1", "kind": "push", "form": "object"}, {"helper": "0x2", "kind": "push", "form": "object"}, {"helper": "0x3", "kind": "push", "form": "record"},
            {"helper": "0x4", "kind": "cast", "class": "NPC", "tag": 7}, {"helper": "0x5", "kind": "cast", "class": "GameBase", "tag": 7},
            {"helper": "0x6", "kind": "fetch", "form": "record"}, {"helper": "0x7", "kind": "fetch", "c_type": "const char*", "convert": "0x8"}]
    assert gamelua.of_helpers(rows) == {"PushObject": 1, "PushRecord": 3, "PopObject": 5, "PopRecord": 6, "ToText": 8}
    with pytest.raises(gamelua.GameLuaError, match="a GameBase taken off"):
        gamelua.of_helpers([r for r in rows if r["helper"] != "0x5"])
    assert gamelua.one("x", [3, 3]) == 3
    with pytest.raises(gamelua.GameLuaError, match="2 functions, not one: x"):
        gamelua.one("x", [3, 4])


def test_a_text_is_whole():
    """Not the end of a longer one."""
    pe, _ = image({"f": ["C3"]}, const=b"__Load\0Load\0Loads\0Load\0")
    assert scriptapi.text_places(pe, "Load") == {CONST + 7, CONST + 18}


def test_a_registration():
    """Its calls are skipped, its jumps over junk followed; an array of functions on the stack or a constant one ends in two nulls, and one of anything else
    is refused."""
    names = b"Npc\0One\0Two\0" + bytes(4)                                            # CONST, + 4, + 8
    head = ["4883EC58", ("488D15", CONST), "4C8D442420"]                              # rdx = the name; r8 = the array, at rsp + 0x20
    pairs = [("488D05", CONST + 4), "4889442420", ("488D05", "one"), "4889442428", ("488D05", CONST + 8), "4889442430", ("488D05", "two"), "4889442438", "33C0"]
    end = ["4889442440", "4889442448"]
    small = {"one": ["C3"], "two": ["C3"], "asked": ["0F0B"], "register": ["0F0B"]}

    def got(*body, **more):
        pe, sym = image({"f": [*body], **small, **more}, const=names)
        pe._fn_end[0] = sym["one"]
        run = scriptapi._Run(pe, {}, pe.function_of(sym["f"])[:2], {sym["register"]})
        try:
            run.call(sym["f"], scriptapi.STEPS)
        except scriptapi.EmuError:
            pass
        return [(pe.cstr(a[1] - run.base), {k: v - sym["one"] for k, v in run.functions(a[2]).items()}, a[0] == scriptapi.STATE) for _site, _to, a in run.got]
    two = 32                                                                          # where `two` lies past `one`
    assert got(*head, *pairs, *end, ("E8", "register"), "C3") == [("Npc", {"One": 0, "Two": two}, True)]
    assert got("E902000000", "0F0B", *head, *pairs, *end, ("E8", "register"), "C3") == [("Npc", {"One": 0, "Two": two}, True)], "a jump over junk"
    assert got("4883EC28", ("E8", "asked"), "488BC8", "4883C428", *head, *pairs, *end, ("E8", "register"), "C3")[0][2], "the state, asked of a call"
    with pytest.raises(scriptapi.ScriptApiError, match="that is none"):
        got(*head, *pairs, "4889442440", ("488D05", "one"), "4889442448", ("E8", "register"), "C3")
