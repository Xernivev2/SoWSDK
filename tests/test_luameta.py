# SPDX-License-Identifier: MIT
"""The definitions of what the game gives its Lua (sdkgen/luameta.py, lua/library/, roadmap 3.22): from data written here, and the committed ones."""

import json
import os
import re

import pytest

from sdkgen.luameta import HELPERS, LuaMetaError, Meta, camel, named

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIBRARY = os.path.join(ROOT, "lua", "library")
SELF = {"status": "self"}


def flows(c_type, status="flows", category=None):
    return {"status": status, "fetch": {"c_type": c_type, **({"category": category} if category else {})}}


def push(lua_type=None, value=None, **more):
    return {"lua_type": lua_type, "value": value, **more}


def row(cls, member, args=(), pushes=(), **more):
    """A function's row of arguments.json: its arguments from 1 on, and for each result what it pushes."""
    return {"class": cls, "member": member, "lua_args": len(args), "args": {str(i + 1): a for i, a in enumerate(args)}, "results": [{"pushes": list(p)} for p in pushes], **more}


CLASSES = {"GameBase": (None, "Gb"), "Actor": ("GameBase", "Ac"), "Npc": ("Actor", "Np"), "System": (None, None)}
RECORDS = {"DBBuff": "Combat/Buffs", "DBFaction": "Faction/Types", "DBFactionDefinition": "Faction/Types", "DBQuest": "Quest/Quests"}


def made(rows, records=None, others=None, handlers=None, builds=1, **more):
    """The definitions of these rows; `handlers`: {`Class:Function`: a handler two names share}."""
    classes = {c: {"base": b, "alias": a, "functions": {}} for c, (b, a) in CLASSES.items()}
    for i, r in enumerate(rows):
        n = f"{r['class']}:{r['member']}"
        classes[r["class"]]["functions"][r["member"]] = (handlers or {}).get(n, f"0x{0x1000 + i:x}")
    known = [r for r in rows if "args" in r]
    doc = {"lua": {"classes": classes, "records": RECORDS, "others": others or {}}, "arguments": {"bindings": known, "records": {"returns": records or {}}}}
    return Meta({f"build {k}": doc for k in range(builds)}, **more)


def lines(meta, cls, member):
    """The lines of one function in its class's file."""
    text = meta.class_file(cls)
    block = next(b for b in text.split("\n\n")[1:] if re.search(rf"^function {cls}[:.]{member}\(", b, re.M))
    return block.strip().split("\n")


def test_names_of_arguments():
    """From the type, the class's prefix taken off; those of one name are numbered."""
    assert [camel(n) for n in ("DBCombatBuff", "CPlayerObj", "NPC", "GameBase", "AINodeGoto", "CCharacter", "DBAIAlarmLevel", "CSVFile")] == \
        ["combatBuff", "playerObj", "npc", "gameBase", "aiNodeGoto", "character", "aiAlarmLevel", "csvFile"]
    assert named(["boolean", "integer", "DBFaction|DBFactionDefinition", "integer", "GameBase", "any"]) == ["flag", "count1", "faction", "count2", "object", "value"]


def test_what_a_function_takes():
    """Each argument by what the game's fetch of it returns: a record by the tables of its category, an object by its class; what the first one is called on
    makes the colon, and an argument that is dropped is said to be."""
    meta = made([row("Npc", "Give", [SELF, flows("db::Record*", category="Combat/Buffs"), flows("db::Record*", category="Faction/Types"), flows("db::Record*", category="No/Table"),
                                     flows("Actor*"), flows("void*"), flows("float", "discarded"), flows("const char*", "discarded")]),
                 row("Npc", "Make", [flows("bool"), flows("int32")]), row("System", "Quit", [{"status": "receiver"}]),
                 row("Npc", "Look", [{"status": "computed"}, {"status": "flows"}], flows=[{"params": [{"arg": 2, "c_type": "Npc*"}]}])])
    assert lines(meta, "Npc", "Give") == ["---@param buff DBBuff", "---@param faction DBFaction|DBFactionDefinition", "---@param record DBRecord", "---@param actor Actor",
                                          "---@param value any", "---@param number number", "---@param text string not used by the shipped game",
                                          "function Npc:Give(buff, faction, record, actor, value, number, text) end"]
    assert lines(meta, "Npc", "Make") == ["---@param flag boolean", "---@param count integer", "function Npc.Make(flag, count) end"]
    assert lines(meta, "System", "Quit") == ["function System:Quit() end"]
    assert lines(meta, "Npc", "Look")[0] == "---@param npc Npc"


def result(*pushes, **more):
    return [ln[11:] for ln in lines(made([row("Npc", "Get", [SELF], [pushes])], **more), "Npc", "Get") if ln.startswith("---@return")]


def test_what_a_function_gives():
    """By what every path pushes: `any` where one is not known; a class's None says nothing beside a named class, nor a constant beside a number."""
    of = {"from": "call", "conv": ["i2f"]}
    assert result(push("boolean")) == ["boolean"] and result(push("string"), push("nil")) == ["nil|string"] and result(push("string"), push()) == ["any"]
    assert result(push("number", of)) == ["integer"] and result(push("number", {"from": "call"})) == ["number"] == result(push("number", {"from": "call"}), push("number", {"value": 0}))
    assert result(push("number", {"value": 0})) == ["integer"] and result(push("number", of), push("number", {"value": 1})) == ["integer"]
    assert result(push("userdata", form="list")) == ["WBLinkedList"]
    assert result(push("userdata", **{"class": "Actor"})) == ["Actor"] == result(push("userdata", **{"class": "Actor"}), push("userdata", form="object"))
    assert result(push("userdata", form="object")) == ["GameBase"] and result(push("userdata", **{"class": "Actor"}), push("userdata")) == ["Actor"]
    assert result(push("userdata")) == ["any"] == result(push("table"))


def test_a_record_that_is_given():
    """Of the category its function is known to return, or of the struct the member it lies in leads to, a base's member too; a null one says nothing."""
    call = {"from": "call", "call": {"function": "0x9"}}
    field = {"from": "field", "field": {"owner": "self", "offset": "0x40"}}
    null = push(form="record", value={"from": "constant"})
    more = {"types": {"Quest/Quests": "Quest_Quest", "Faction/Types": "Faction_Type"}}
    assert result(push(form="record", value=call), null, records={"0x9": "[Combat/Buffs]"}) == ["DBBuff"]
    assert result(push(form="record", value=call), records={"0x9": "Quest_Quest"}, **more) == ["DBQuest"]
    assert result(push(form="record", value=call), records={"0x9": "Quest_Quest"}) == ["DBRecord"] == result(null) == result(push(c_type="db::Record*", value=call))
    assert result(push(form="record", value=field), members={("Actor", 0x40): "Quest_Quest"}, **more) == ["DBQuest"]
    assert result(push(form="record", value=field), members={("Npc", 0x40): "Faction_Type"}, **more) == ["DBFaction|DBFactionDefinition"]
    assert result(push(form="record", value=field), members={("Npc", 0x48): "Quest_Quest"}, **more) == ["DBRecord"]
    assert result(push(form="record", value={**field, "field": {"owner": "a global", "offset": "0x40"}}), members={("Npc", 0x40): "Quest_Quest"}, **more) == ["DBRecord"]


def test_a_function_nothing_is_known_of():
    """It takes and gives anything; one registered twice is described by the name that has a row, one without named arguments by what `others` has."""
    only = {"class": "Npc", "member": "Load"}
    assert lines(made([only]), "Npc", "Load") == ["---What it takes and gives is not known.", "---@param ... any", "---@return any", "function Npc:Load(...) end"]
    twice = made([row("Npc", "Get", [SELF], [[push("boolean")]]), only], handlers={"Npc:Get": "0x77", "Npc:Load": "0x77"})
    assert lines(twice, "Npc", "Load") == ["---@return boolean", "function Npc:Load() end"]
    assert lines(made([only], others={"Npc:Load": {"lua_args": 1, "args": {"1": SELF}, "results": []}}), "Npc", "Load") == ["function Npc:Load() end"]
    unread = made([row("Npc", "Get"), row("Npc", "Few", lua_args=None)])
    assert lines(unread, "Npc", "Get") == ["function Npc.Get() end"] and "not known" in lines(unread, "Npc", "Few")[0]


def test_builds_that_differ():
    """What they say alike is written; a type they differ in is `any`, and another count of arguments is refused."""
    meta = made([row("Npc", "Get", [SELF, flows("bool")], [[push("boolean")]])], builds=2)
    second = json.loads(json.dumps(meta.docs[1]))
    meta.rows[1] = {"Npc:Get": row("Npc", "Get", [SELF, flows("int32")], [[push("string")]])}
    assert lines(meta, "Npc", "Get") == ["---@param value any", "---@return any", "function Npc:Get(value) end"] and second
    for other in (row("Npc", "Get", [SELF], [[push("boolean")]]), row("Npc", "Get", [SELF, flows("bool")]), row("Npc", "Get", [flows("bool"), flows("bool")], [[push("boolean")]])):
        meta.rows[1] = {"Npc:Get": other}
        with pytest.raises(LuaMetaError, match="disagree on Npc:Get"):
            lines(meta, "Npc", "Get")


def test_the_files():
    """A file a class with its base and its None, a library with neither; the tables of the records, with their C++ struct where it is known."""
    meta = made([row("Npc", "B", [SELF]), row("Npc", "A", [SELF])], types={"Combat/Buffs": "Combat_Buff"})
    files = meta.files()
    assert sorted(files) == ["Actor.lua", "GameBase.lua", "Npc.lua", "System.lua", "_helpers.lua", "_records.lua"] and files["_helpers.lua"] == HELPERS
    assert files["Npc.lua"] == ("---@meta\n-- Generated by sdkgen: what the game registers with its Lua, from the exe.\n\n---@class Npc : Actor\n---@field None Npc an object that is not there\n"
                                "Npc = {}\n\nfunction Npc:A() end\n\nfunction Npc:B() end\n")
    assert "---@class System\nSystem = {}\n" in files["System.lua"] and "None" not in files["System.lua"] and "with a colon, `System:Name()`" in files["System.lua"]
    assert "---The records of Combat/Buffs (C++: sow::db::Combat_Buff).\n---@class DBBuff : DBRecord\n---@field None DBBuff\n---@field [string] DBBuff\nDBBuff = {}\n" in files["_records.lua"]
    assert "---The records of Quest/Quests.\n" in files["_records.lua"]


def committed():
    out = {}
    for name in sorted(os.listdir(LIBRARY)):
        with open(os.path.join(LIBRARY, name), encoding="utf-8") as f:
            out[name[:-4]] = f.read()
    return out


@pytest.mark.parametrize("build", ["steam-1.21", "gog-1.21"])
def test_the_committed_definitions_are_all_there_is(build):
    """Every class, function and table either build registers has its definition, and nothing else has; every type a line names is defined."""
    with open(os.path.join(ROOT, "data", build, "lua.json"), encoding="utf-8") as f:
        d = json.load(f)
    texts = committed()
    assert set(texts) == {"_helpers", "_records", *d["classes"]}
    for name, c in d["classes"].items():
        assert sorted(re.findall(rf"^function {name}[:.](\w+)\(", texts[name], re.M)) == sorted(c["functions"]), name
    assert re.findall(r"^(\w+) = \{\}$", texts["_records"], re.M) == sorted(d["records"])
    whole = "\n".join(texts.values())
    defined = set(re.findall(r"^---@class (\w+)", whole, re.M)) | {"boolean", "number", "integer", "string", "any", "nil", "function"}
    used = {t for kinds in re.findall(r"^---@(?:param \S+|return) ([\w|]+)", whole, re.M) for t in kinds.split("|")}
    assert used - defined - {"fun"} == set() and whole.count("is not known") == 5
    assert [n for n in re.findall(r"^function (\w+)\(", texts["_helpers"], re.M) if n.startswith(("Lith", "WBUser", "WBNull")) and n not in d["globals"]] == []
