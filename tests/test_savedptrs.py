# SPDX-License-Identifier: MIT
"""The classes' pointers to the objects the game saves, and the keys they hold (sdkgen/savedptrs.py, roadmap 3.16 step 5)."""

import json
import os
import re

import pytest

from sdkgen import fields, pointed, savedptrs, savedwork
from sdkgen.cppcheck import compile_check, find_vcvars
from sdkgen.facts import Member

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]
BY = {"steam-1.21": "0x12", "gog-1.21": "0x34"}
LEADS = {("Prop", 0x10): {"to": "Bag", "by": BY}, ("Npc", 0x20): {"to": "Bag", "by": BY}}


def committed(build, name):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


def header(name):
    with open(os.path.join(ROOT, "include", "sow", *name.split("/")), encoding="utf-8") as f:
        return f.read()


def member(cls, off, name, typ="ptr", cpp="void*", size=8, **more):
    return Member(cls=cls, offset=off, name=name, type=typ, cpp_type=cpp, count=None, size=size, align=size, status="MEASURED",
                  **{"evidence": "memory is reached through it", "source": "fields", **more})


def row(at, *uses):
    return {"offset": f"{'-' if at < 0 else ''}0x{abs(at):x}", "uses": [[u, w, "0x1", "0x2"] for u, w in uses]}


# -- made up -------------------------------------------------------------------------------------------
def test_which_pointers_lead_to_a_saved_object():
    assert savedptrs.held({"held": [{"at": "Prop+0x10", "to": "Bag", "by": BY}, {"at": "Npc+0x20", "to": "Bag", "by": BY}]}) == LEADS


@pytest.mark.parametrize("pointers, of_class, is_one", [
    ([("Prop", 0x10)], None, True), ([("Prop", 0x10), ("Npc", 0x20)], None, True),
    ([("Prop", 0x10), ("Npc", 0x28)], None, False), ([("Npc", 0x28)], None, False), ([("Prop", 0x10)], "Quest", False)])
def test_an_object_behind_pointers_is_a_saved_one_where_all_lead_to_it(pointers, of_class, is_one):
    assert savedptrs.behind({"Prop+0x10": {"pointers": pointers, "is": of_class}}, LEADS) == ({"Prop+0x10": "Bag"} if is_one else {})


def test_pointers_to_one_object_that_lead_to_two_kinds():
    two = {**LEADS, ("Npc", 0x20): {"to": "Purse", "by": BY}}
    assert savedptrs.behind({"Prop+0x10": {"pointers": [("Prop", 0x10), ("Npc", 0x20)], "is": None}}, two) == {}


def test_what_is_done_through_a_pointer_is_done_with_the_object():
    """The uses of a place are joined, each once; what lies before the object is left out; the documents stay as they were."""
    docs = {"b": {"lists": [], "classes": {"Bag": [row(0, ("zero", 8)), row(0x10, ("load", 4))], "Purse": [row(8, ("load", 4))]}}}
    before = json.dumps(docs)
    through = {"b": {"classes": {"Prop+0x10": [row(-0x10, ("load", 8)), row(0, ("zero", 8), ("pointer", 8)), row(8, ("float", 4))], "Npc+0x28": [row(0x18, ("load", 4))]}}}
    got = savedptrs.pooled(docs, through, {"Prop+0x10": "Bag"})
    assert got["b"]["classes"] == {"Bag": [row(0, ("zero", 8), ("pointer", 8)), row(8, ("float", 4)), row(0x10, ("load", 4))], "Purse": [row(8, ("load", 4))]}
    assert got["b"]["lists"] == [] and json.dumps(docs) == before


def test_an_object_only_the_classes_use():
    got = savedptrs.pooled({"b": {"classes": {}}}, {"b": {"classes": {"Prop+0x10": [row(8, ("float", 4))]}}}, {"Prop+0x10": "Bag"})
    assert got["b"]["classes"] == {"Bag": [row(8, ("float", 4))]}


def test_the_pointer_is_declared_as_one():
    """It keeps its name; what the accessors reach through it are fields of no view now."""
    members = {"Prop": [member("Prop", 8, "m_pUnk0008"), member("Prop", 0x10, "m_pUnk0010", evidence="Lua reaches the fields of its view through it.")],
               "Npc": [member("Npc", 0x20, "m_pBag")]}
    assert savedptrs.declare(members, LEADS) == ["Npc.m_pBag +0x20: saved::Bag*", "Prop.m_pUnk0010 +0x10: saved::Bag*"]
    other, one = members["Prop"]
    assert (one.name, one.type, one.cpp_type) == ("m_pUnk0010", "saved:Bag", "saved::Bag*") and other.cpp_type == "void*"
    assert one.evidence == ("Lua reaches its fields through it. It leads to a Bag, which the game saves (sow/saved.hpp): it is handed to a function of "
                            "those, Steam 0x12, GOG 0x34.")
    assert savedptrs.structs(members["Prop"]) == ["namespace saved {", "struct Bag;", "}  // namespace saved", ""] and savedptrs.structs([other]) == []


@pytest.mark.parametrize("have", [[], [member("Prop", 0x10, "m_nUnk0010", "uint64", "uint64")], [member("Prop", 8, "m_pUnk0008")]])
def test_a_pointer_that_is_not_declared_is_a_fault(have):
    with pytest.raises(ValueError, match="Prop\\+0x10 leads to a saved Bag, and no pointer is declared there"):
        savedptrs.declare({"Prop": have, "Npc": [member("Npc", 0x20, "m_pBag")]}, LEADS)


KEYS = [{"in": "Npc", "is": "class", "at": "0x30", "by": BY}, {"in": "Bag", "is": "object", "at": "0x8", "by": BY}]
LOOKUP = {"record": 0, "number": 8}


def test_a_key_s_two_places():
    """A place no use says a kind of is declared; one that has a name keeps it, and what its evidence said."""
    members = {"Npc": [member("Npc", 0x38, "m_nUnk0038", "uint32", "uint32", 4, evidence="compared")]}
    assert savedptrs.give_keys(members, KEYS, LOOKUP, "Faction_Definition") == ["Npc +0x30"] and set(members) == {"Npc"}
    record, number = members["Npc"]
    assert (record.offset, record.name, record.type, record.cpp_type) == (0x30, "m_pUnk0030", "record:Faction_Definition", "db::Faction_Definition*")
    assert record.evidence == "a captain's faction: with +0x38 the key the game finds the captain by, Steam 0x12, GOG 0x34"
    assert (number.name, number.cpp_type) == ("m_nUnk0038", "uint32")
    assert number.evidence == "a captain's number in its faction's pool: with +0x30 the key the game finds the captain by, Steam 0x12, GOG 0x34; compared"
    named = {"Npc": [member("Npc", 0x30, "m_pFaction", "record:Record", "db::Record*", evidence="Lua Npc:GetFaction.", source="")]}
    savedptrs.give_keys(named, KEYS, LOOKUP, "Faction_Definition")
    assert [m.name for m in named["Npc"]] == ["m_pFaction", "m_nUnk0038"] and named["Npc"][0].cpp_type == "db::Faction_Definition*"
    assert named["Npc"][0].evidence.startswith("Lua Npc:GetFaction. A captain's faction: with +0x38 the key")


@pytest.mark.parametrize("wrong", [member("Npc", 0x34, "m_pUnk0034"), member("Npc", 0x30, "m_nUnk0030", "uint32", "uint32", 4),
                                   member("Npc", 0x30, "m_pQuest", "record:Quest_Quest", "db::Quest_Quest*"), member("Npc", 0x38, "m_pUnk0038")])
def test_a_key_over_something_else_is_a_fault(wrong):
    with pytest.raises(ValueError, match=f"Npc.{wrong.name} "):
        savedptrs.give_keys({"Npc": [wrong]}, KEYS, LOOKUP, "Faction_Definition")


def test_what_the_report_says():
    said = savedptrs.report(["Prop.m_pUnk0010 +0x10: saved::Bag*"], ["Npc +0x30"], {"Prop+0x10": "Bag"})
    assert said[1] == "## The objects the game saves, from the classes (1 pointers, 1 keys)" and "does with Bag." in said[3]
    assert said[-2:] == ["- Prop.m_pUnk0010 +0x10: saved::Bag*", "- Npc +0x30: a captain's key"] and savedptrs.report([], [], {}) == []


# -- what is committed ---------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def data():
    """(savedwork.json, pointers.json) of both builds, what the builds agree on of the first, the objects behind the pointers."""
    work, pointers = ({b: committed(b, n) for b in BUILDS} for n in ("savedwork", "pointers"))
    return work, pointers, savedwork.agreed(work), pointed.together(pointers)


def test_the_pointers_of_the_classes(data):
    work, _pointers, together, objects = data
    leads = savedptrs.held(together)
    assert {pointed.key(at): r["to"] for at, r in leads.items()} == {
        "CCharacter+0x2348": "Inventory", "CPlayerObj+0x2ec8": "SMCStorage", "CWorldUICharacter+0x768": "Inventory", "CombatProp+0x3f8": "Inventory",
        "FactionMemberProp+0x3a0": "FactionMember", "FactionMemberProp+0x3d8": "Inventory", "InventoryItem+0x180": "Inventory",
        "PortraitLocation+0x148": "SMCStorage", "PortraitLocation+0x1a0": "FactionMemberInventory", "Quest+0x210": "SimEvent",
        "WorldUIMenuManager+0x428": "SimEvent"}
    assert all({r["at"] for r in d["held"]} == {pointed.key(at) for at in leads} for d in work.values())
    behind = savedptrs.behind(objects, leads)          # CCharacter's, CombatProp's and FactionMemberProp's lead to one kind of object
    assert set(behind.values()) == {r["to"] for r in leads.values()} and len(behind) == 9


def unlike(rows, others):
    """(how many places both have, how many of them otherwise)."""
    both = [(r, others[at]) for at, r in rows.items() if at in others]
    return len(both), sum(a["width"] != b["width"] or None not in (a["kind"], b["kind"]) and a["kind"] != b["kind"] for a, b in both)


def test_control_the_classes_use_the_objects_as_their_own_code_does(data):
    """Each place that both use is of one width and kind by either alone. The object behind another pointer is not so."""
    work, _pointers, together, objects = data
    leads, own = savedptrs.held(together), fields.agreed(work)
    same = savedptrs.behind(objects, leads)
    got = {name: unlike(objects[name]["fields"], own[to]) for name, to in same.items()}
    assert (sum(n for n, _bad in got.values()), sum(bad for _n, bad in got.values())) == (208, 0)
    others = [unlike(objects[name]["fields"], own[to]) for name, mine in same.items() for to in set(same.values()) - {mine}]
    assert (sum(n for n, _bad in others), sum(bad for _n, bad in others)) == (132, 42)


def test_control_the_accessors_name_an_event_s_places_as_the_save_code_does(data):
    """Quest:GetSimEventRecord and GetSimEventUnlockSubjectTrait return what lies behind Quest's pointer: at the places the save code
    calls SimEvent and SubjectTrait."""
    for build in BUILDS:
        names = savedwork.named(committed(build, "saved"))["SimEvent"]
        assert {f["name"]: names[int(f["path"]["offsets"][1], 16)]["name"] for f in committed(build, "arguments")["functions"]["functions"]
                if f["class"] == "Quest" and (f.get("path") or {}).get("offsets", [None])[0] == "0x210"} == {
            "Quest::GetSimEventRecord": "SimEvent", "Quest::GetSimEventUnlockSubjectTrait": "SubjectTrait"}


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
@pytest.mark.parametrize("event, compiles", [("sow::saved::SimEvent*", True), ("sow::saved::Inventory*", False)])
def test_a_mod_reaches_them_from_the_classes(event, compiles):
    """CONTROL: the pointer is one to an event, and to nothing else."""
    ok, out = compile_check(os.path.join(ROOT, "include"), f"""#include "sow/sow.hpp"
sow::db::Faction_SimEvent* Event(const sow::Quest* quest) {{
    {event} event = quest->m_refUnk01F0;
    return event != nullptr ? quest->m_refUnk01F0->m_pSimEvent : nullptr;
}}
const sow::saved::Inventory* Carried(const sow::NPC* npc) {{ return npc->m_pInventory; }}
sow::saved::FactionMember* Captain(const sow::AISpawnerAmbientNemesis* spawner) {{
    return sow::saved::GetFactionMember(reinterpret_cast<const sow::db::Record*>(spawner->m_pUnk01C0), spawner->m_nUnk01C8);
}}
int main() {{ return 0; }}
""")
    assert ok == compiles and (compiles or "C2440" in out), out[-2000:]


def test_the_headers_say_so():
    character, quest, saved = header("classes/CCharacter.hpp"), header("classes/Quest.hpp"), header("saved.hpp")
    assert re.search(r"^    saved::Inventory\* m_pInventory; +// \+0x2348  MEASURED", character, re.M) and "InventoryView" not in character
    assert re.search(r"^    db::Faction_Definition\* m_pFaction; +// \+0x2708", character, re.M) and "with +0x2708 the key" in character
    assert re.search(r"^    Reference<saved::SimEvent> m_refUnk01F0; ", quest, re.M) and "Unk0210View" not in quest and "namespace saved {\nstruct FactionMember;\nstruct SimEvent;\n}" in quest
    assert re.search(r"^    void\* m_pUnk0498;  // \+0x498; memory is reached through it", saved, re.M)
    with open(os.path.join(ROOT, "data", BUILDS[0], "derived.md"), encoding="utf-8") as f:
        derived = f.read()
    assert "| Quest | m_pUnk0210 " not in derived and "- Quest.m_pUnk0210 +0x210: saved::SimEvent*\n" in derived and "- CCharacter +0x2708: a captain's key" in derived
