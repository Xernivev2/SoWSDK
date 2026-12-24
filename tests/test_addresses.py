# SPDX-License-Identifier: MIT
"""Stable IDs for the engine's addresses (sdkgen/addresses.py, roadmap 2.1): the IDs one build
derives and how two builds pair them, on made-up catalogs (no exe needed); the committed IDs; and
each ID held to its exe."""

import json
import os

from sdkgen.addresses import address_ids, agrees, class_ids, pair_ids

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cat(build, classes, functions=(), statics=()):
    """A catalog as data/ holds it: the classes, item 1.7's functions and item 3.10's free functions
    (name, RVA, handlers)."""
    return {"build": {"name": build},
            "classes": [{"name": n, "record_rva": r, "ctor_rva": c, "dtor_rva": d, "vtable": {"rva": t}}
                        for n, r, c, d, t in classes],
            "arguments": {"functions": {"functions": [{"name": n, "function": f, "evidence": list(e)}
                                                      for n, f, e in functions],
                                        "statics": [{"name": n, "function": f, "evidence": list(e)}
                                                    for n, f, e in statics]}}}


NPC = ("NPC", "0x100", "0x200", "0x210", "0x300")
ABSTRACT = ("AINodeAbstract", "0x140", None, None, None)          # a record, no constructor, no table


def test_the_ids_of_a_build():
    """A class's record, constructor, destructor and table, each where the build knows it; a method
    by the name item 1.7 gives it."""
    assert class_ids(cat("x", [NPC, ABSTRACT])["classes"]) == {
        "ClassDef:NPC": "0x100", "Ctor:NPC": "0x200", "Dtor:NPC": "0x210", "VTable:NPC": "0x300",
        "ClassDef:AINodeAbstract": "0x140"}
    got = address_ids(cat("x", [NPC], [("NPC::GetFollowers", "0x400", ["NPC:GetFollowers"])]))
    assert list(got) == sorted(got) and got["NPC::GetFollowers"] == "0x400" and len(got) == 5
    # the pointer to the game's database, where the catalog has it (item 3.15): its address, not its manager's
    database = {"database": {"database": "0x900", "manager": "0x8E8"}}
    assert address_ids(dict(cat("x", [NPC]), **database)) == dict(address_ids(cat("x", [NPC])), **{"Global:GameDatabase": "0x900"})


def test_the_way_in_to_an_object_the_game_saves():
    """Its first way's global (item 3.16); none for an object nothing leads to. Its pointer lies in a data section."""
    from types import SimpleNamespace

    from sdkgen.addresses import check
    objects = [{"name": "QuestMgr", "ways": [{"global": "0x900", "path": [8]}, {"global": "0xa00", "path": [16]}]}, {"name": "Orc", "ways": []}]
    assert address_ids(dict(cat("x", [NPC]), saved={"objects": objects})) == dict(address_ids(cat("x", [NPC])), **{"Saved:QuestMgr": "0x900"})
    pe = SimpleNamespace(section_of=lambda rva: object() if rva < 0x1000 else None, is_exec=lambda rva: rva < 0x100)
    ids = {"Saved:Data": "0x900", "Saved:Code": "0x80", "Global:None": "0x2000"}
    assert check(ids, pe, None) == ["Saved:Code: it lies in no data section", "Global:None: it lies in no data section"]


def test_what_runs_lua_in_the_game():
    """The functions, the pointer the way to the Lua state begins at and the table of a handle (item 3.22): a function starts one, the pointer is
    data, and the table's slot 0 starts a function."""
    from types import SimpleNamespace

    from sdkgen.addresses import check
    lua = {"api": {"Load": "0x40", "Call": "0x60"}, "state": {"global": "0x900", "manager": 8}, "handle": "0x700"}
    assert address_ids(dict(cat("x", [NPC]), lua=lua)) == dict(address_ids(cat("x", [NPC])), **{
        "Lua:Load": "0x40", "Lua:Call": "0x60", "Lua:Game": "0x900", "Lua:Handle": "0x700"})
    slot0 = {0x700: 0x60, 0x40: 0x60, 0x708: 0x900, 0x710: 0x64}
    pe = SimpleNamespace(section_of=lambda rva: object(), is_exec=lambda rva: rva < 0x100, image_base=0, va_to_rva=lambda va: va,
                         read=lambda rva, n: slot0[rva].to_bytes(n, "little"), function_of=lambda rva: (rva & ~0x1F, 0))
    assert check(address_ids(dict(cat("x", []), lua=lua)), pe, None) == []
    wrong = {"Lua:Load": "0x44", "Lua:Call": "0x700", "Lua:Game": "0x40"}
    assert check(wrong, pe, None) == ["Lua:Load: it lies inside the function at 0x40", "Lua:Call: it lies outside the code", "Lua:Game: it lies in no data section"]
    assert check({"Lua:Handle": "0x708"}, pe, None) == ["Lua:Handle: slot 0: it points outside the code"]
    assert check({"Lua:Handle": "0x710"}, pe, None) == ["Lua:Handle: slot 0: it lies inside the function at 0x60"]


def test_two_builds_pair_by_id_never_by_address():
    """Every RVA differs between the builds, and every ID pairs; a method the builds name from other
    handlers is no pair, and an ID one build lacks is reported."""
    player = [("System::GetPlayer", "0x600", ["System:GetPlayer"])]
    a = cat("steam", [NPC], [("NPC::GetFollowers", "0x400", ["NPC:GetFollowers"]),
                             ("NPC::Track", "0x500", ["NPC:Track"])], player)
    b = cat("gog", [("NPC", "0x1100", "0x1200", "0x1210", "0x1300")],
            [("NPC::GetFollowers", "0x1400", ["NPC:GetFollowers"]), ("NPC::Track", "0x1500", ["NPC:Follow"]),
             ("NPC::Hide", "0x1600", ["NPC:Hide"])], [("System::GetPlayer", "0x1700", ["System:GetPlayer"])])
    got = pair_ids(a, b)
    assert (got["both"], got["only_a"], got["only_b"], got["unlike"]) == (6, [], ["NPC::Hide"], ["NPC::Track"])
    # a free function (item 3.10) is counted apart from the methods, though spelled as one's ID is
    assert got["kinds"] == {"ClassDef": 1, "Ctor": 1, "Dtor": 1, "VTable": 1, "Global": 0, "Lua": 0, "Saved": 0, "methods": 1,
                            "free functions": 1}
    # a method named from other handlers disagrees; one only a build names does not; a class ID
    # only one build derives does (both read the same classes)
    assert not agrees(got) and agrees(dict(got, unlike=[]))
    assert not agrees(dict(got, unlike=[], only_a=["VTable:NPC"]))
    # one name, from the same handler, a free function on one build and a method on the other
    c = cat("gog", [("NPC", "0x1100", "0x1200", "0x1210", "0x1300")], player + [("NPC::GetFollowers", "0x1400",
                                                                                 ["NPC:GetFollowers"])])
    assert pair_ids(a, c)["unlike"] == ["System::GetPlayer"]


def _data(build):
    with open(os.path.join(ROOT, "data", build, "addresses.json"), encoding="utf-8") as f:
        return json.load(f)


def test_the_data_ids():
    """addresses.json, measured 2026-12-18: 2,512 IDs on each build, every one paired (443 records,
    433 constructors and destructors, 436 tables, 744 methods, 23 free functions), and since
    2026-12-21 the 156 of the classes the exe's texts name (item 3.12: 77 constructors, 75 tables, 4
    singletons' pointers), the pointer to the game's database (item 3.15) and the ways in to four objects the game saves
    (item 3.16), the engine (item 3.19), 66 methods more, named by the exe's texts (item 3.20), and the 13 of the game's Lua (item 3.22); GameBase::HasScriptTag at 0x50035C on Steam and 0x21F384 on GOG, System::GetPlayer at 0x2F9F90 on Steam."""
    steam, gog = _data("steam-1.21"), _data("gog-1.21")
    for d in (steam, gog):
        assert d["counts"] == {"ClassDef": 443, "Ctor": 433 + 77, "Dtor": 433, "Global": 4 + 1 + 1, "Lua": 13, "Saved": 4, "VTable": 436 + 75, "methods": 744 + 66,
                               "free functions": 23}
        assert len(d["ids"]) == 2512 + 156 + 1 + 4 + 1 + 66 + 13
    assert set(steam["ids"]) == set(gog["ids"])
    assert (steam["ids"]["GameBase::HasScriptTag"], gog["ids"]["GameBase::HasScriptTag"]) == ("0x50035c", "0x21f384")
    assert steam["ids"]["System::GetPlayer"] == "0x2f9f90"
    assert steam["build"]["pe_timestamp"] != gog["build"]["pe_timestamp"]        # each file names its exe


# -- against each exe --------------------------------------------------------------------------
def _check(build, table):
    from sdkgen.addresses import check
    from sdkgen.bindings import BindingReader
    return check(_data(build)["ids"], table.pe, BindingReader(table)._block)


def test_every_steam_id_holds(steam_table):
    """Each Steam ID is what it names: methods, constructors and destructors start functions, each
    table's slot 0 starts one, each ClassDef record's first field points at the class's name. A
    CONTROL of wrong IDs fails each check: a constructor's address one byte in, a table that is a
    ClassDef record (its first field points at text), a record that is another class's, a method
    in data."""
    from sdkgen.addresses import check
    from sdkgen.bindings import BindingReader
    assert _check("steam-1.21", steam_table) == []
    ids = _data("steam-1.21")["ids"]
    wrong = {"Ctor:NPC": f"{int(ids['Ctor:NPC'], 16) + 1:#x}", "VTable:NPC": ids["ClassDef:NPC"],
             "ClassDef:NPC": ids["ClassDef:CCharacter"], "NPC::Hide": ids["ClassDef:NPC"]}
    got = check(wrong, steam_table.pe, BindingReader(steam_table)._block)
    assert [g.split(": ")[0] for g in got] == ["Ctor:NPC", "VTable:NPC", "ClassDef:NPC", "NPC::Hide"]
    assert got[1:] == ["VTable:NPC: slot 0: it points outside the code",
                       "ClassDef:NPC: its first field does not point at the name NPC",
                       "NPC::Hide: it lies outside the code"]
    assert got[0].startswith(f"Ctor:NPC: it lies inside the function at {ids['Ctor:NPC']}")


def test_every_gog_id_holds(gog_table):
    assert _check("gog-1.21", gog_table) == []
