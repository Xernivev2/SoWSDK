# SPDX-License-Identifier: MIT
"""include/sow/saved.hpp (sdkgen/emit_saved.py, roadmap 3.16): what is written for made-up objects, and that the header a mod
includes reads the lists of a game laid out here."""

import copy
import os
import re

import pytest

from sdkgen import emit_saved
from sdkgen.cppcheck import compile_check, compile_run, find_vcvars

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INCLUDE = os.path.join(ROOT, "include")
MSVC = pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")


def value(at, name, kind, width, **more):
    return {"at": at, "is": "value", "saved": True, "name": name, "kind": kind, "width": width, "where": "0x1", **more}


def listed(at, name, of, how="range", stride=8):
    return {"at": at, "is": "list", "name": name, "how": how, "end": 8, "stride": stride, "of": of}


def pointer(at, name, **to):
    return {"at": at, "is": "pointer", "name": name, "to": to}


def one(name, *fields, ways=(), asks=()):
    return {"name": name, "functions": ["0x10"], "ways": [{"global": g, "path": p} for g, p in ways],
            "asks": [{"name": n, "kind": kind, "function": f} for n, kind, f in asks], "fields": list(fields)}


def flags(at, *bits, width=8, enum=None):
    """`bits`: (the bit, its name, whether the enum has another)."""
    return {"at": at, "is": "flags", "width": width, "enum": enum, "bits": [
        {"bit": n, "name": name, "saved": True, "loaded": True, "where": f"0x{i + 1}", "other": other} for i, (n, name, other) in enumerate(bits)]}


def text(*objects, change=lambda rows: None):
    """The header of the objects on two builds, after the banner's lines."""
    other = copy.deepcopy(list(objects))
    change(other)
    return emit_saved.saved_hpp({"steam-1.21": {"objects": list(objects)}, "gog-1.21": {"objects": other}}, "// test\n")[0]


def struct(name, *objects):
    """The lines of one struct."""
    return re.search(rf"^struct {name} \{{\n(.*?)^\}};", text(*objects), re.S | re.M)[1].split("\n")[:-1]


def test_values_by_kind_and_width():
    assert struct("Orc", one("Orc", value(0, "iLvl", "uint", 4), value(4, "Rank", "int", 2), value(6, "Row", "int", 1, signed=True),
                             value(8, "Loss", "int", 4, signed=True), value(0xC, "Dead", "bool", 1), value(0x10, "Health", "float", 4),
                             value(0x18, "Seed", "uint64", 8), value(0x20, "Tribe", "record", 8, category=["World/Tribes"]),
                             value(0x28, "Title", "text", 8), value(0x30, "Name", "text", 1), value(0x50, "New", "bool", 1, saved=False))) == [
        '    uint32 m_nLvl;  // +0x0; saved as "iLvl", Steam 0x1, GOG 0x1', "    uint16 m_nRank;  // +0x4; saved, Steam 0x1, GOG 0x1",
        "    int8 m_nRow;  // +0x6; saved, Steam 0x1, GOG 0x1", "    uint8 _pad_0007[0x1];", "    int32 m_nLoss;  // +0x8; saved, Steam 0x1, GOG 0x1",
        "    uint8 m_bDead;  // +0xC; saved, Steam 0x1, GOG 0x1", "    uint8 _pad_000D[0x3];", "    float m_fHealth;  // +0x10; saved, Steam 0x1, GOG 0x1",
        "    uint8 _pad_0014[0x4];", "    uint64 m_nSeed;  // +0x18; saved, Steam 0x1, GOG 0x1",
        "    db::Record* m_pTribe;  // +0x20; a record of World/Tribes; saved, Steam 0x1, GOG 0x1",
        "    const char* m_szTitle;  // +0x28; saved, Steam 0x1, GOG 0x1", "    char m_szName[0x20];  // +0x30; saved, Steam 0x1, GOG 0x1",
        "    uint8 m_bNew;  // +0x50; loaded, Steam 0x1, GOG 0x1"]


ROW = {"is": "struct", "fields": [value(0, "Kind", "record", 8, category=["A/B", "C"]), value(8, "Count", "uint", 4)]}
ORC = one("Orc", value(8, "Level", "uint", 4))


def test_lists():
    """An element as wide as the step; pointers; values; one held in place, whose size the step is."""
    assert struct("World", ORC, one("World", listed(0, "Item", ROW, "array", 0x18), listed(0x18, "Orc", {"is": "pointer", "name": "Orc", "to": {"object": "Orc"}}),
                                    listed(0x30, "Id", {"is": "value", "name": "Id", "kind": "uint", "width": 4, "where": "0x1"}, stride=4),
                                    listed(0x48, "Tribe", {"is": "value", "name": "Tribe", "kind": "record", "width": 8, "category": ["T"], "where": "0x1"}))) == [
        "    struct ItemEntry {", "        db::Record* m_pKind;  // +0x0; a record of A/B or C; saved, Steam 0x1, GOG 0x1",
        "        uint32 m_nCount;  // +0x8; saved, Steam 0x1, GOG 0x1", "        uint8 _pad_000C[0xC];", "    };",
        "    Array<ItemEntry> m_aItem;  // +0x0", "    uint8 _pad_0010[0x8];", "    Range<Orc*> m_aOrc;  // +0x18", "    uint8 _pad_0028[0x8];",
        "    Range<uint32> m_aId;  // +0x30", "    uint8 _pad_0040[0x8];", "    Range<db::Record*> m_aTribe;  // +0x48; records of T"]
    held = text(ORC, one("World", listed(0, "Orc", {"is": "object", "name": "Orc", "object": "Orc"}, stride=0x20)))
    assert "// Orc, 0x20 bytes; in the save code of" in held and "    uint8 _pad_000C[0x14];\n};" in held and 'static_assert(sizeof(Orc) == 0x20, "Orc");' in held
    assert "// World, its size is not known; in the save code of Steam 0x10; GOG 0x10" in held


def row(at, name, of, count, stride=8):
    return {"at": at, "is": "row", "name": name, "count": count, "stride": stride, "of": of}


def test_arrays_in_the_object():
    """Pointers; values; structs of the exact step, an object held in place among them, which comes first."""
    zoo = {"at": 0, "is": "object", "name": "Zoo", "object": "Zoo"}
    world = one("World", row(0, "Orc", {"is": "pointer", "name": "Orc", "to": {"object": "Orc"}}, 3), row(0x18, "Id", {
        "is": "value", "name": "Id", "kind": "uint", "width": 4, "where": "0x1"}, 2, 4), row(0x20, None, {"is": "struct", "fields": [zoo]}, 2, 0x10),
        value(0x40, "Year", "uint", 4))
    assert struct("World", ORC, world, one("Zoo", value(8, "Cages", "uint", 4))) == [
        "    struct Unk0020Entry {", "        Zoo m_Zoo;  // +0x0", "        uint8 _pad_000C[0x4];", "    };",
        "    Orc* m_aOrc[3];  // +0x0", "    uint32 m_aId[2];  // +0x18", "    Unk0020Entry m_aUnk0020[2];  // +0x20",
        "    uint32 m_nYear;  // +0x40; saved, Steam 0x1, GOG 0x1"]
    whole = text(ORC, world, one("Zoo", value(8, "Cages", "uint", 4)))
    assert whole.index("struct Zoo {") < whole.index("struct World {") and 'static_assert(sizeof(World::Unk0020Entry) == 0x10, "World::Unk0020Entry");' in whole


def test_a_list_in_an_array_s_elements_gives_its_object_s_size():
    """Each element holds a list of zoos, 0x20 bytes apart."""
    zoos = listed(0, "Zoo", {"is": "object", "name": "Zoo", "object": "Zoo"}, stride=0x20)
    whole = text(one("World", row(0, None, {"is": "struct", "fields": [zoos]}, 2, 0x18)), one("Zoo", value(8, "Cages", "uint", 4)))
    assert "// Zoo, 0x20 bytes;" in whole


def test_the_room_an_object_that_ends_in_an_array_takes():
    """Three elements of 0xC bytes end at +0x24, and its address is a multiple of what the widest of their fields is."""
    def after(kind, width):
        fields = [value(0, "Seed", kind, width), value(8, "Size", "uint", 4)]
        lines = struct("World", one("Zoo", row(0, "Cage", {"is": "struct", "fields": fields}, 3, 0x10 if width == 8 else 0xC)),
                       one("World", {"at": 0, "is": "object", "name": "Zoo", "object": "Zoo"}, value(0x40, "Year", "uint", 4)))
        return lines[1]
    assert after("uint", 4) == "    uint8 _pad_0024[0x1C];" and after("uint64", 8) == "    uint8 _pad_0030[0x10];"


def test_a_number_that_may_be_wider_says_so():
    """A byte read with zeros above it, up to the next field or the end; one a sign widens is a byte."""
    lines = struct("Orc", one("Orc", value(0, "Row", "int", 1), value(1, "Column", "int", 1), value(4, "Rank", "int", 2), value(8, "Loss", "int", 1, signed=True),
                              value(0xC, "On", "bool", 1), value(0x10, "Last", "uint", 1)))
    assert [ln.split("saved")[1].split(", Steam")[0] for ln in lines if "saved" in ln] == [
        "", " (its low 8 bits: it may be wider)", " (its low 16 bits: it may be wider)", "", "", " (its low 8 bits: it may be wider)"]


def test_what_is_held_in_place_comes_first():
    """Zoo is written before the World that holds it, and the room it takes ends as its fields do."""
    whole = text(one("World", {"at": 8, "is": "object", "name": "Zoo", "object": "Zoo"}, value(0x18, "Year", "uint", 4)), one("Zoo", value(8, "Cages", "uint", 4)))
    assert whole.index("struct Zoo {") < whole.index("struct World {")
    assert "    uint8 _pad_0000[0x8];\n    Zoo m_Zoo;  // +0x8\n    uint8 _pad_0014[0x4];\n    uint32 m_nYear;  // +0x18" in whole, "Zoo ends at +0xC"
    whole = text(one("Attic", listed(0, "Box", {"is": "struct", "fields": [{"at": 0, "is": "object", "name": "Zoo", "object": "Zoo"}]}, stride=0x10)), one("Zoo", value(8, "Cages", "uint", 4)))
    assert whole.index("struct Zoo {") < whole.index("struct Attic {")


def test_pointers_and_what_they_lead_to():
    lines = struct("World", ORC, one("World", pointer(0, "Orc", object="Orc"), pointer(8, "Ruler", fields=[value(8, "Age", "uint", 4)]), pointer(0x10, "PIS"),
                                     pointer(0x18, None, fields=[value(0, "Age", "uint", 4)])))
    assert [ln.strip() for ln in lines] == ["struct RulerData {", "uint8 _pad_0000[0x8];", "uint32 m_nAge;  // +0x8; saved, Steam 0x1, GOG 0x1", "};",
                                            "struct Unk0018Data {", "uint32 m_nAge;  // +0x0; saved, Steam 0x1, GOG 0x1", "};",
                                            "Orc* m_pOrc;  // +0x0", "RulerData* m_pRuler;  // +0x8", "void* m_pPIS;  // +0x10", "Unk0018Data* m_pUnk0018;  // +0x18"]


def test_two_of_one_name_have_their_offsets():
    """Members, and the structs of two lists where they differ; one struct where they do not."""
    other = {"is": "struct", "fields": [value(0, "Age", "uint", 4)]}
    lines = struct("World", ORC, one("World", pointer(0, "Orc", object="Orc"), pointer(8, "Orc", object="Orc"),
                                     listed(0x10, "Item", {"is": "pointer", "name": "Item", "to": {"fields": ROW["fields"]}}),
                                     listed(0x28, "Item", {"is": "pointer", "name": "Item", "to": {"fields": ROW["fields"]}}),
                                     listed(0x40, "Item", {"is": "pointer", "name": "Item", "to": {"fields": other["fields"]}})))
    members = [ln.split(";")[0].strip() for ln in lines if re.search(r" m_\w+;", ln) and not ln.startswith("        ")]
    assert members == ["Orc* m_pOrc0000", "Orc* m_pOrc0008", "Range<ItemEntry*> m_aItem0010", "Range<ItemEntry*> m_aItem0028", "Range<ItemEntry0040*> m_aItem0040"]
    assert sum("struct ItemEntry" in ln for ln in lines) == 2


def test_a_union():
    lines = struct("World", one("World", {"at": 8, "is": "union", "of": [{"name": "On", "kind": "bool", "width": 1, "where": "0x1"},
                                                                        {"name": "Speed", "kind": "float", "width": 4, "where": "0x2"}]}, value(0xC, "Year", "uint", 4)))
    assert [ln.strip() for ln in lines] == ["uint8 _pad_0000[0x8];", "union {", "uint8 m_bOn;  // +0x8; saved, Steam 0x1, GOG 0x1",
                                            "float m_fSpeed;  // +0x8; saved, Steam 0x2, GOG 0x2", "};", "uint32 m_nYear;  // +0xC; saved, Steam 0x1, GOG 0x1"]


STATE = flags(8, (0, "Dead", False), (2, "HasVow", True), (3, "Spy", False), enum="EFactionMemberFlags")


def test_flags():
    """One number called as its enum, with what reads and writes a bit of it behind the fields; without an enum its bits are told."""
    assert struct("Orc", one("Orc", STATE, value(0x10, "Year", "uint", 4))) == [
        "    uint8 _pad_0000[0x8];", "    uint64 m_nFactionMemberFlags;  // +0x8; 3 of its bits are saved one by one, the first Steam 0x1, GOG 0x1; "
        'EFactionMemberFlags names them (saved otherwise: 2 as "HasVow")',
        "    uint32 m_nYear;  // +0x10; saved, Steam 0x1, GOG 0x1", "",
        "    bool HasFlag(EFactionMemberFlags eFlag) const noexcept { return (m_nFactionMemberFlags >> static_cast<int32>(eFlag) & 1) != 0; }",
        "    // The flag alone: whatever else the game does when it sets it is not done.",
        "    void SetFlag(EFactionMemberFlags eFlag, bool bOn) noexcept {",
        "        const uint64 nBit = static_cast<uint64>(uint64{1} << static_cast<int32>(eFlag));",
        "        m_nFactionMemberFlags = static_cast<uint64>(bOn ? m_nFactionMemberFlags | nBit : m_nFactionMemberFlags & ~nBit);", "    }"]
    assert struct("Orc", one("Orc", flags(4, (0, "Dead", False), (5, "Spy", False), width=1), value(8, "Year", "uint", 4))) == [
        "    uint8 _pad_0000[0x4];", "    uint8 m_nUnk0004;  // +0x4; 2 of its bits are saved one by one, the first Steam 0x1, GOG 0x1: 0 Dead, 5 Spy",
        "    uint8 _pad_0005[0x3];", "    uint32 m_nYear;  // +0x8; saved, Steam 0x1, GOG 0x1"]
    whole = text(one("World", {"at": 0, "is": "object", "name": "Orc", "object": "Orc"}, value(0x10, "Year", "uint", 4)), one("Orc", flags(4, (0, "Dead", False), width=2)))
    assert "    Orc m_Orc;  // +0x0\n    uint8 _pad_0006[0xA];" in whole, "two bytes that end the object"


def test_a_value_of_an_enum():
    assert struct("Orc", one("Orc", value(0, "BodyType", "enum", 4, enum="ESMCBodyType"))) == ["    ESMCBodyType m_eBodyType;  // +0x0; saved, Steam 0x1, GOG 0x1"]


def test_what_the_save_code_asks():
    """Said before the struct: the function's address on each build. Asked of one build's object alone, the object is no one's."""
    asked = one("Orc", value(0, "Year", "uint", 4), asks=[("RowNumber", "int", "0x20")])
    whole = text(asked, change=lambda rows: rows[0]["asks"][0].update(function="0x30"))
    assert "// Its save code gets RowNumber (int) from the function at Steam 0x20, GOG 0x30, given the object\nstruct Orc {" in whole
    assert "struct Orc" not in text(asked, change=lambda rows: rows[0].update(asks=[]))


@pytest.mark.parametrize("fields, said", [([value(0, "A", "uint64", 8), value(4, "B", "uint", 4)], r"World: \+0x4 lies in the field before it"),
                                          ([listed(0, "Row", {"is": "struct", "fields": [value(0, "A", "uint64", 8)]}, stride=4)], "its fields end past its 0x4 bytes")])
def test_fields_that_do_not_fit_are_refused(fields, said):
    with pytest.raises(ValueError, match=said):
        text(one("World", *fields))


def test_only_what_both_builds_show_is_written():
    whole = text(ORC, one("World", value(0, "Year", "uint", 4)), change=lambda rows: rows[1]["fields"][0].update(at=4))
    assert "struct Orc {" in whole and "World" not in whole.split("// Read them on")[1]


def test_the_way_in():
    whole = text(one("World", value(0, "Year", "uint", 4), ways=[("0x100", [0x68, 8]), ("0x200", [8])]))
    assert "// The game's World, null before the game has made it (or sow::Init); the global Steam 0x100, GOG 0x100.\ninline World* GetWorld() noexcept {\n" \
           "    return static_cast<World*>(detail::Follow(ids::Saved::World, {0x68, 0x8}));\n}" in whole and whole.count("return static_cast<World*>(detail::Follow(") == 1


GAME = r"""
#include <cstdio>
#include "sow/sow.hpp"
using namespace sow;
using namespace sow::saved;
int main() {
    if (GetFactionMgr() != nullptr) { return 1; }                          // before sow::Init
    static uint8 aRoot[0x8000];
    static FactionMgr Mgr{};
    static FactionMgr::FactionPoolEntry aPools[2]{};
    static FactionMember aMembers[3]{};
    FactionMember* aFirst[] = {&aMembers[0], &aMembers[1]};
    FactionMember* aSecond[] = {&aMembers[2]};
    for (uint32 i = 0; i < 3; ++i) { aMembers[i].m_nXPLevel = 10 + i; }
    std::memcpy(aMembers[2].m_szName, "Ratbag", 7);
    void* pRoot = nullptr;
    detail::g_address[ids::Saved::FactionMgr] = &pRoot;
    if (GetFactionMgr() != nullptr) { return 2; }                          // no game yet
    pRoot = aRoot;
    if (GetFactionMgr() != nullptr) { return 3; }                          // nor a manager
    *reinterpret_cast<FactionMgr**>(aRoot + @AT@) = &Mgr;
    if (GetFactionMgr() != &Mgr || Mgr.m_aFactionPool.size() != 0) { return 4; }
    Mgr.m_aFactionPool = {aPools, 2};
    aPools[0].m_FactionPool.m_aFactionMember = {aFirst, aFirst + 2};
    aPools[1].m_FactionPool.m_aFactionMember = {aSecond, aSecond + 1};
    uint32 nSum = 0, nPools = 0;
    for (auto& Pool : Mgr.m_aFactionPool) {
        ++nPools;
        for (FactionMember* pMember : Pool.m_FactionPool.m_aFactionMember) { nSum += pMember->m_nXPLevel; }
    }
    auto& Second = Mgr.m_aFactionPool[1].m_FactionPool.m_aFactionMember;
    if (nPools != 2 || nSum != 33 || Second.size() != 1 || std::strcmp(Second[0]->m_szName, "Ratbag") != 0) { return 5; }
    FactionMember& Orc = *Second[0];
    Orc.m_nFactionMemberFlags = 1ull << 2 | 1ull << 36;                    // as the game keeps them: dead, a prisoner
    if (!Orc.HasFlag(EFactionMemberFlags::IsDead) || !Orc.HasFlag(EFactionMemberFlags::Prisoner) || Orc.HasFlag(EFactionMemberFlags::Spy)) { return 6; }
    Orc.SetFlag(EFactionMemberFlags::Spy, true);
    Orc.SetFlag(EFactionMemberFlags::Prisoner, false);
    if (Orc.m_nFactionMemberFlags != (1ull << 2 | 1ull << 28)) { return 7; }
    static SMCStorage Looks{};
    *reinterpret_cast<int32*>(&Looks) = 5;
    if (Looks.m_eBodyType != ESMCBodyType::Olog_Base) { return 8; }
    return 0;
}
"""


@MSVC
def test_a_mod_walks_the_lists():
    """The header itself, over a manager, two pools and three captains laid out here."""
    with open(os.path.join(INCLUDE, "sow", "saved.hpp"), encoding="utf-8") as f:
        at = re.search(r"ids::Saved::FactionMgr, \{(0x[0-9A-F]+)\}\)", f.read())[1]
    ok, out = compile_run(INCLUDE, GAME.replace("@AT@", at))
    assert ok, out[-2000:]


@MSVC
def test_made_up_objects_compile():
    """Every shape above, its asserts included."""
    whole = text(ORC, one("Zoo", value(8, "Cages", "uint", 4)), one(
        "World", listed(0, "Item", ROW, "array", 0x18), pointer(0x18, "Ruler", fields=[value(8, "Age", "uint", 4)]), pointer(0x20, "PIS"),
        {"at": 0x28, "is": "object", "name": "Zoo", "object": "Zoo"}, value(0x34, "Name", "text", 1), value(0x58, "Row", "int", 1, signed=True),
        {"at": 0x5C, "is": "union", "of": [{"name": "On", "kind": "bool", "width": 1, "where": "0x1"}, {"name": "Speed", "kind": "float", "width": 4, "where": "0x2"}]},
        row(0x60, "Cage", {"is": "struct", "fields": [{"at": 0, "is": "object", "name": "Zoo", "object": "Zoo"}]}, 2, 0x10), row(0x80, "Orc", {
            "is": "pointer", "name": "Orc", "to": {"object": "Orc"}}, 3), value(0x98, "Year", "uint", 4)), one(
        "Elf", STATE, value(0x10, "BodyType", "enum", 4, enum="ESMCBodyType"), asks=[("Row", "int", "0x20")]), *(one(
            f"Elf{n}", flags(0, (0, "Dead", False), width=n, enum="EFactionMemberFlags")) for n in (1, 2, 4)))
    ok, out = compile_check(INCLUDE, whole.replace("#pragma once", ""))
    assert ok, out[-2000:]
    ok, out = compile_check(INCLUDE, whole.replace("#pragma once", "").replace("_pad_0010[0x8]", "_pad_0010[0x10]"))
    assert not ok and "World::m_pRuler" in out, "a field that slips is refused"
