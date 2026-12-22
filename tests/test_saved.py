# SPDX-License-Identifier: MIT
"""The objects both exes save (sdkgen/saved.py, roadmap 3.16): what is committed, and the exes read again. The rules are
tested one by one on a made-up game in tests/test_savefile.py."""

import collections
import json
import os
import re

import pytest

from sdkgen import saved
from sdkgen.catalog import compare as compare_builds, compare_md

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]


def committed(build, name="saved"):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


def both():
    return {o["name"]: o for o in saved.agreed({b: committed(b) for b in BUILDS})[0]}


def leaves(x):
    """Every row among an object's fields, those of lists' elements and behind pointers included."""
    if isinstance(x, list):
        return [r for v in x for r in leaves(v)]
    return [x, *leaves([v for v in x.values() if isinstance(v, (dict, list))])] if isinstance(x, dict) else []


# -- the committed data ------------------------------------------------------------------------
def test_the_builds_save_the_same_objects():
    docs = {b: committed(b) for b in BUILDS}
    objects, differ = saved.agreed(docs)
    assert not differ and sum(saved.count(o["fields"]) for o in objects) == 228
    assert [o["name"] for o in objects] == [
        "AmbushMgr", "Equipment", "Faction", "FactionMember", "FactionMemberInventory", "FactionMemberInventoryEquipment", "FactionMgr", "FactionPool", "FortUpgrades",
        "GameDataVars", "GauntletMgr", "HierarchyMenuOverrides", "Inventory", "Item", "LootTags", "MonumentMgr", "NemesisGearName",
        "NemesisGearUnlock", "Participant", "QuestData", "QuestMgr", "Relationship", "SMCStorage", "SimEvent", "Socket", "SocketMgr"]
    assert all(not d["refused"] and sorted(d["format"]["writers"].values()) ==
               ["bool", "float", "int", "node", "record", "text", "uint", "uint64"] for d in docs.values())


def test_a_captain():
    """What a member of the Nemesis System is known by: its name, its level, its tribe, its role, what it wears."""
    fields = {f["name"]: f for f in both()["FactionMember"]["fields"] if f["is"] != "flags"}
    got = {n: (f["at"], f.get("kind"), f.get("width")) for n, f in fields.items()}
    assert [got[n] for n in ("Name", "XPLevel", "Tribe", "Role", "FactionID", "RandomSeed", "PurposeTimeOut")] == [
        (0x498, "text", 1), (0x4B8, "uint", 4), (0x328, "record", 8), (0x318, "record", 8), (0x174, "uint", 4), (0x168, "uint64", 8), (0x512, "int", 2)]
    assert fields["Tribe"]["category"] == ["Faction/Tribes/Definitions"] and fields["Inventory"]["object"] == "FactionMemberInventory"
    assert fields["EventHistory"]["of"]["fields"][0]["name"] == "FactionEvent"


def test_what_is_worn():
    """A captain has 10 pieces of equipment and 15 more, the player 10 lists and 15. A captain's say where they come from,
    past the 0x100 bytes that an Equipment's own destructor frees (Steam 0x4F26AF, GOG 0x51E0C7)."""
    objects = both()

    def rows(name):
        return [(f["at"], f["count"], f["stride"], f["of"]["to"]["object"] if "to" in f["of"] else f["of"]["fields"][0]["of"]["to"]["object"])
                for f in objects[name]["fields"] if f["is"] == "row"]
    assert rows("FactionMemberInventory") == [(0, 10, 8, "FactionMemberInventoryEquipment"), (0x50, 15, 8, "FactionMemberInventoryEquipment")]
    assert rows("Inventory") == [(0x4D0, 10, 0x18, "Equipment"), (0x5C0, 15, 0x18, "Equipment")]
    more = objects["FactionMemberInventoryEquipment"]["fields"]
    assert [(f["at"], f["is"], f["name"]) for f in more] == [(0, "object", "Equipment"), (0x100, "value", "Source")]
    assert max(f["at"] for f in objects["Equipment"]["fields"]) < 0x100


def test_a_captain_s_flags():
    """Dead, a spy, a follower: 25 bits of the eight bytes at +0x508, each saved by the function that reads a bit and loaded
    by the one that sets it, under one name (the loader, Steam 0x1BC159C, never asks for CanResurrect). The exe's own enum has
    the same names at 22 of them and like ones at the rest."""
    (row,) = [f for f in both()["FactionMember"]["fields"] if f["is"] == "flags"]
    assert (row["at"], row["width"], row["enum"], len(row["bits"])) == (0x508, 8, "EFactionMemberFlags", 25)
    assert all(b["saved"] for b in row["bits"]) and [b["name"] for b in row["bits"] if not b["loaded"]] == ["CanResurrect"]
    of = {v: n for e in committed("steam-1.21", "schemas")["enums"] if e["name"] == row["enum"] for n, v in e["values"]}
    assert {b["name"]: of[b["bit"]] for b in row["bits"] if b["other"]} == {
        "HasVow": "Vow", "IsMockDead": "IsDeadMockMember", "WasEverPreset": "WasEverPresetFactionMember"}
    assert all(of[b["bit"]] == b["name"] for b in row["bits"] if not b["other"])
    assert {b["name"]: b["bit"] for b in row["bits"] if b["name"] in ("IsDead", "PlayerFollower", "Spy", "Prisoner")} == {
        "IsDead": 2, "PlayerFollower": 27, "Spy": 28, "Prisoner": 36}


def test_what_the_save_code_asks_a_captain():
    """Its row, the level its reward is of, and whether it is saved: worked out by functions of it, at no place of it."""
    assert [(a["name"], a["kind"], *a["function"].values()) for a in both()["FactionMember"]["asks"]] == [
        ("CanSave", "bool", "0x595890", "0x4a133c"), ("MaxRewardXPLevel", "uint", "0xf847a0", "0xfa9320"), ("RowNumber", "int", "0x1e4d90", "0x17f630")]
    assert not any(o["asks"] for name, o in both().items() if name != "FactionMember")


def test_how_a_captain_looks():
    """The kind of its body, saved by its name, and 16 records in a row, each got by its number."""
    fields = [f for f in both()["SMCStorage"]["fields"] if f["is"] == "value"]
    assert [(f["at"], f["name"], f["enum"]) for f in fields if f["kind"] == "enum"] == [(0, "BodyType", "ESMCBodyType")]
    assert [(f["at"], f["name"]) for f in fields if 0x28 <= f["at"] <= 0xA0] == [(0x28 + 8 * i, name) for i, name in enumerate((
        "BodyModel", "HeadModel", "HairModel", "AccessoryModel1", "AccessoryModel2", "BodyFlairModel", "BodyScarModel", "HelmetModel", "ArmorShoulder",
        "ArmorChest", "ArmorArms", "ArmorPants", "ArmorLegs", "LowLOD", "HeadScarModel", "HeadAccessory1"))]


def test_the_ways_in():
    """The inventory is reached through the player: the pointer there is the one CCharacter's own code names (item 3.3)."""
    ways = {o["name"]: [(tuple(w["path"]), *w["global"].values()) for w in o["ways"]] for o in both().values() if o["ways"]}
    assert ways == {"FactionMgr": [((0x6C68,), "0x26ffaa8", "0x26ff1c0")], "GameDataVars": [((0x6C58,), "0x26ffaa8", "0x26ff1c0")],
                    "QuestMgr": [((0x6C60,), "0x26ffaa8", "0x26ff1c0")], "Inventory": [((0x888, 0x2348), "0x26ffa98", "0x26ff1b0")]}
    with open(os.path.join(ROOT, "include", "sow", "classes", "CCharacter.hpp"), encoding="utf-8") as f:
        assert re.search(r"offsetof\(CCharacter, m_pInventory\) == 0x2348\b", f.read())


def test_every_category_is_the_database_s():
    """A record is looked up in one the database has (database.py read it from the running of another code)."""
    named = {c for o in both().values() for r in leaves(o["fields"]) for c in r.get("category", ())}
    assert len(named) == 46 and named <= set(committed("steam-1.21", "database")["categories"])


def test_the_comparison():
    """A field one build shows elsewhere is a disagreement."""
    cats = [{"build": {"name": b}, "classes": [], "saved": committed(b)} for b in BUILDS]
    r = compare_builds(*cats)
    assert r["agree"] and "26 alike, 228 named values, 0 differ" in r["saved"] and r["saved"] in compare_md(r)
    cats[1]["saved"]["objects"][0]["fields"][0]["at"] += 4
    r = compare_builds(*cats)
    assert not r["agree"] and "1 differ: AmbushMgr" in r["saved"]


# -- the exes ----------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def modeled(request):
    """`modeled(build)`: its save format and what its code says, worked out once."""
    held = {}

    def of(build):
        if build not in held:
            from sdkgen.bindings import BindingReader
            from sdkgen.luahelpers import HelperReader
            from sdkgen.vtables import own_blocks
            reader = BindingReader(request.getfixturevalue(f"{build.split('-')[0]}_table"))
            held[build] = saved.modeled(reader, HelperReader(reader).stack.raises, own_blocks(reader),
                                        {int(g, 16): path for path, g in committed(build, "database")["categories"].items()},
                                        committed(build, "schemas")["enums"])
        return held[build]
    return of


@pytest.mark.parametrize("build", BUILDS)
def test_the_exe_gives_the_committed_objects(modeled, build):
    assert saved.document(*modeled(build)) == {k: v for k, v in committed(build).items() if k not in ("generator", "build")}


@pytest.mark.parametrize("build", BUILDS)
def test_control_what_is_saved_is_loaded_into_the_same_place(modeled, build):
    """The code that saves a value and the code that loads it are two readings of one place: no name is saved from one
    and loaded into another."""
    model, same = modeled(build)[1], 0
    for values in model.values.values():
        places = collections.defaultdict(lambda: {"saved": set(), "loaded": set()})
        for path, row in values.items():
            for way in ("saved", "loaded"):
                for name, _kind in row[way]:
                    places[path[:-1], name][way].add(path[-1])
        for where, p in places.items():
            assert not (p["saved"] and p["loaded"]) or p["saved"] == p["loaded"], where
            same += bool(p["saved"] and p["loaded"])
    assert same == 103
