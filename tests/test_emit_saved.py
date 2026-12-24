# SPDX-License-Identifier: MIT
"""include/sow/saved.hpp (sdkgen/emit_saved.py, roadmap 3.16): what is written for made-up objects, and that the header a mod
includes reads the lists of a game laid out here."""

import copy
import os
import re

import pytest

from sdkgen import emit_saved, fields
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
        "    db::Record* m_pTribe;  // +0x20; looked up in World/Tribes as it is loaded; saved, Steam 0x1, GOG 0x1",
        "    const char* m_szTitle;  // +0x28; saved, Steam 0x1, GOG 0x1", "    char m_szName[0x1];  // +0x30; saved, Steam 0x1, GOG 0x1; how long it may be is not known",
        "    uint8 _pad_0031[0x1F];", "    uint8 m_bNew;  // +0x50; loaded, Steam 0x1, GOG 0x1"]


ROW = {"is": "struct", "fields": [value(0, "Kind", "record", 8, category=["A/B", "C"]), value(8, "Count", "uint", 4)]}
ORC = one("Orc", value(8, "Level", "uint", 4))


def test_lists():
    """An element as wide as the step; pointers; values; one held in place, whose size the step is."""
    assert struct("World", ORC, one("World", listed(0, "Item", ROW, "array", 0x18), listed(0x18, "Orc", {"is": "pointer", "name": "Orc", "to": {"object": "Orc"}}),
                                    listed(0x30, "Id", {"is": "value", "name": "Id", "kind": "uint", "width": 4, "where": "0x1"}, stride=4),
                                    listed(0x48, "Tribe", {"is": "value", "name": "Tribe", "kind": "record", "width": 8, "category": ["T"], "where": "0x1"}))) == [
        "    struct ItemEntry {", "        db::Record* m_pKind;  // +0x0; looked up in A/B or C as it is loaded; saved, Steam 0x1, GOG 0x1",
        "        uint32 m_nCount;  // +0x8; saved, Steam 0x1, GOG 0x1", "        uint8 _pad_000C[0xC];", "    };",
        "    Array<ItemEntry> m_aItem;  // +0x0", "    uint8 _pad_0010[0x8];", "    Range<Orc*> m_aOrc;  // +0x18", "    uint8 _pad_0028[0x8];",
        "    Range<uint32> m_aId;  // +0x30", "    uint8 _pad_0040[0x8];", "    Range<db::Record*> m_aTribe;  // +0x48; looked up in T as they are loaded"]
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


# -- what the code that works on them shows (savedwork.py) -------------------------------------------------
POINTER, NUMBER, FLOAT, SHOWN = ("pointer", 8), ("unsigned", 4), ("float", 4), ("load", 4)


def used(uses, more=()):
    """savedwork.proven's rows where both builds show these: {an object: {an offset: a use, as (what, its width)}}."""
    rows = fields.agreed({b: {"classes": {n: fields.to_json({off: {use: (0x7, 0x8)} for off, use in by.items()}) for n, by in uses.items()}}
                          for b in ("steam-1.21", "gog-1.21")})
    for (n, off), what in dict(more).items():
        rows[n][off].update(what)
    return rows


def worked(*objects, name="Orc", rows=(), records=(), links=(), behind=(), keys=(), find=None, lists=(), references=(), heads=(), arrays=(), sizes=(), answers=(), rooms=(), grown=()):
    """(the header, the lines of one struct) where savedwork.proven gives these."""
    by = {"steam-1.21": "0x7", "gog-1.21": "0x8"}
    record = {"type": "Orc/Tribe", "struct": "Orc_Tribe", "how": "a getter of its settings is handed it", "at": by, "setting": None}
    work = {"rows": rows if any("width" in r for by in dict(rows).values() for r in by.values()) else used(dict(rows)), "records": {at: record for at in records}, "links": [{"at": a, "to": to, "by": by} for a, to in links],
            "behind": [{"at": a, "is": c, "by": {b: [["method", x, 0]] for b, x in by.items()}} for a, c in behind],
            "keys": [{"in": n, "is": is_, "at": at, "by": by} for n, is_, at in keys], "lookup": find,
            "lists": [{"at": at, "how": how, "end": end, "stride": stride, "by": other[0] if other else by} for at, how, end, stride, *other in lists],
            "arrays": [{"at": at, "count": n, "stride": stride, "by": by} for at, n, stride in arrays], "sizes": [{"at": n, "size": size, "by": by} for n, size in sizes],
            "rooms": [{"at": at, "size": size, "by": by} for at, size in rooms], "grown": [{"at": at, "by": by} for at in grown],
            "references": [{"at": at, "by": by, **({"to": to[0]} if to else {}), **({"alike": True} if to[1:] else {})} for at, *to in ([r] if isinstance(r, str) else r for r in references)], "heads": [{"at": at, "by": by} for at in heads],
            "answers": [{"in": n, "name": said, "kind": kind, "given": given, "reads": reads, "beside": beside, "function": by, "bit": bit[0] if bit else None}
                        for n, said, kind, given, reads, beside, *bit in answers]}
    whole = emit_saved.saved_hpp({b: {"objects": copy.deepcopy(list(objects))} for b in by}, "// test\n", work)[0]
    return whole, re.search(rf"^struct {name} \{{\n(.*?)^\}};", whole, re.S | re.M)[1].split("\n")[:-1]


SAID = "saved, Steam 0x1, GOG 0x1"


def test_the_gaps_are_filled():
    """By a place's width and kind; not over a named field's bytes, a text's room included, nor where one begins."""
    _whole, got = worked(one("Orc", value(8, "Level", "uint", 4), value(0x10, "Name", "text", 1), value(0x30, "Rank", "int", 2)), rows={"Orc": {
        0: POINTER, 8: NUMBER, 0xA: ("load", 2), 0xC: FLOAT, 0x20: SHOWN, 0x34: ("signed", 4)}})
    assert [x.partition(";  //")[0].strip() for x in got] == ["void* m_pUnk0000", "uint32 m_nLevel", "float m_fUnk000C", "char m_szName[0x1]", "uint8 _pad_0011[0x1F];",
                                                              "uint16 m_nRank", "uint8 _pad_0032[0x2];", "int32 m_nUnk0034"]


def test_a_text_has_the_room_a_call_shows():
    """What is read of its letters is no field, and what lies after it is one; in a list's element and an array's too."""
    name, rank = value(0x10, "Name", "text", 1), value(0x40, "Rank", "int", 2)
    _whole, got = worked(one("Orc", name, rank), rows={"Orc": {0x18: NUMBER, 0x24: NUMBER, 0x30: FLOAT}}, rooms=[("Orc+0x10", 0x14)])
    assert [x.partition(";  //")[0].strip() for x in got] == [
        "uint8 _pad_0000[0x10];", "char m_szName[0x14]", "uint32 m_nUnk0024", "uint8 _pad_0028[0x8];", "float m_fUnk0030", "uint8 _pad_0034[0xC];", "uint16 m_nRank"]
    entry = {"is": "struct", "fields": [value(0, "Id", "uint", 4), value(4, "Name", "text", 1)]}
    for rows_, rooms in ((listed(0, "Item", entry, "array", 0x18), [("Orc[0x0]+0x4", 8)]), (row(0, "Item", entry, 2, 0x18), [("Orc+0x4", 8)])):
        whole, _got = worked(one("Orc", copy.deepcopy(rows_)), rooms=rooms)
        assert "char m_szName[0x8];" in whole and "uint8 _pad_000C[0xC];" in whole
    with pytest.raises(ValueError, match="lies in the field before it"):
        worked(one("Orc", name, rank), rooms=[("Orc+0x10", 0x34)])


def test_a_link_types_a_pointer():
    """By the object it leads to, whose name it takes where no other of the object's does; one to its own kind has its offset's."""
    objects = one("Orc", value(8, "Level", "uint", 4)), one("Lair", value(0, "Depth", "uint", 4)), one("Pit", value(0, "Depth", "uint", 4))
    rows = {"Orc": {at: POINTER for at in (0x10, 0x18, 0x20, 0x28, 0x30)}}
    whole, got = worked(*objects, rows=rows, links=[("Orc+0x10", "Lair"), ("Orc+0x18", "Pit"), ("Orc+0x20", "Pit"), ("Orc+0x28", "Orc")],
                        behind=[("Orc+0x30", "NPC")])
    assert got[3:] == ["    Lair* m_pLair;  // +0x10; it leads to a Lair, as shown at Steam 0x7, GOG 0x8",
                       "    Pit* m_pUnk0018;  // +0x18; it leads to a Pit, as shown at Steam 0x7, GOG 0x8",
                       "    Pit* m_pUnk0020;  // +0x20; it leads to a Pit, as shown at Steam 0x7, GOG 0x8",
                       "    Orc* m_pUnk0028;  // +0x28; it leads to an Orc, as shown at Steam 0x7, GOG 0x8",
                       "    NPC* m_pUnk0030;  // +0x30; it leads to a NPC, as shown at Steam 0x7, GOG 0x8"]
    assert "namespace sow {\n\nclass NPC;\n\n}  // namespace sow" in whole and "class Lair;" not in whole
    called = worked(one("Orc", {"at": 8, "is": "pointer", "name": "Lair", "to": {}}), objects[1], rows=rows, links=[("Orc+0x10", "Lair")])[1]
    assert called[1:3] == ["    void* m_pLair;  // +0x8", "    Lair* m_pUnk0010;  // +0x10; it leads to a Lair, as shown at Steam 0x7, GOG 0x8"]


def test_a_record_of_a_known_type():
    """One the save code names, in the object, in a list or an element of one, and one it does not."""
    said = "it leads to an Orc (Tribe) record: a getter of its settings is handed it, Steam 0x7, GOG 0x8"
    _whole, got = worked(one("Orc", value(0, "Tribe", "record", 8), listed(8, "Kin", {"is": "value", "kind": "record", "width": 8}),
                             listed(0x18, "Item", copy.deepcopy(ROW), "array", 0x18)),
                         rows=used({"Orc": {0x28: POINTER}}, {("Orc", 0x28): {"record": {"type": "Orc/Tribe", "struct": "Orc_Tribe", "how": "it is", "at": {}, "setting": None}}}),
                         records=[("Orc", 0), ("Orc[0x8]", 0), ("Orc[0x18]", 0)])
    assert got[1].startswith("        db::Orc_Tribe* m_pKind;") and f"    db::Orc_Tribe* m_pTribe;  // +0x0; {said}; {SAID}" in got
    assert any(x.startswith("    Range<db::Orc_Tribe*> m_aKin;") for x in got) and got[-1].startswith("    db::Orc_Tribe* m_pUnk0028;")


def test_an_element_s_gaps_are_filled():
    """An element, up to its size, and what an unnamed struct behind a pointer holds."""
    _whole, got = worked(one("Orc", listed(0, "Item", copy.deepcopy(ROW), "array", 0x18), pointer(0x10, "Den", fields=[value(8, "Age", "uint", 4)])),
                         rows={"Orc[0x0]": {0x10: FLOAT}, "Orc[0x10]": {0: NUMBER}})
    assert "        float m_fUnk0010;  // +0x10; " in "\n".join(got) and "        uint32 m_nUnk0000;  // +0x0; " in "\n".join(got)


def test_what_an_object_held_in_place_shows_takes_its_room():
    """Its own places come first: the holder's gaps begin where they end."""
    _whole, got = worked(one("Orc", {"at": 0, "is": "object", "name": "Pit", "object": "Pit"}), one("Pit", value(0, "Depth", "uint", 4)),
                         rows={"Orc": {8: SHOWN, 0x10: NUMBER}, "Pit": {8: NUMBER}})
    assert [x.partition(";  //")[0].strip() for x in got] == ["Pit m_Pit", "uint8 _pad_000C[0x4];", "uint32 m_nUnk0010"]


def test_what_the_game_s_reports_call_a_field():
    """One nothing else names, where its uses fit; a text has the room a call shows, or is said to have one not known."""
    by = {"steam-1.21": "0x9", "gog-1.21": "0xa"}

    def told(called, kind, width):
        return {"told": {"name": called, "said": f"npc_{called}", "kind": kind, "width": width, "by": by}}
    rows = {"Orc": {0x10: NUMBER, 0x14: FLOAT, 0x18: ("load", 1), 0x1C: NUMBER, 0x28: NUMBER, 0x30: ("load", 1)}}
    more = {("Orc", 0x10): told("state_id", "int64", 4), ("Orc", 0x14): told("rank", "number", 4), ("Orc", 0x18): told("guid", "text", 1),
            ("Orc", 0x28): told("level", "number", 4), ("Orc", 0x30): told("slug", "text", 1)}
    _whole, got = worked(one("Orc", value(0, "Level", "uint", 4)), rows=used(rows, more), rooms=[("Orc+0x18", 0xC)])
    assert [x.partition(";  //")[0].strip() for x in got if "_pad_" not in x] == [
        "uint32 m_nLevel", "uint32 m_nStateID", "float m_fUnk0014", "char m_szGUID[0xC]", "uint32 m_nUnk0028", "char m_szSlug[0x1]"]
    assert got[2].partition("; ")[2].startswith(" // +0x10; the game's reports call it npc_state_id, Steam 0x9, GOG 0xa; ") and "; how long it may be is not known; the game's reports" in got[-1]


def test_a_report_renames_nothing():
    """What the setting that fills a field calls it stays, as does what the save code does."""
    by = {"steam-1.21": "0x9", "gog-1.21": "0xa"}
    told = {"name": "rank", "said": "rank", "kind": "number", "width": 4, "by": by}
    filled = {"settings": ["Orc/Tribe.Level"], "type": "int32", "member": ("int32", "m_nTribeLevel"), "at": by}
    _whole, got = worked(one("Orc", value(0, "Level", "uint", 4)), rows=used({"Orc": {0: NUMBER, 0x10: NUMBER}}, {("Orc", 0): {"told": told}, ("Orc", 0x10): {"told": told, "filled": filled}}))
    assert [x.partition(";  //")[0].strip() for x in got if "_pad_" not in x] == ["uint32 m_nLevel", "int32 m_nTribeLevel"]


def test_what_answers_for_an_object():
    """What the function is given; it answers for what else it reads, where the reports hand it something not known."""
    whole, _got = worked(ORC, rows={"Orc": {}}, answers=[
        ("Orc", "is_spy", "bool", None, [], {}, [0x10, 3]), ("Orc", "score", "number", 2, ["r8", "rdx"], {"r8": 0}), ("Orc", "slots", "number", "Orc+0x20", ["rdx"], {}),
        ("Orc", "rank", "number", None, ["rdx"], {}), ("Orc", "worth", "number", 1, ["r8", "r9", "rdx"], {"r8": 5}), ("Orc", "luck", "number", None, ["r8", "rdx"], {}),
        ("Pit", "depth", "number", None, [], {})])
    at = "from the function at Steam 0x7, GOG 0x8, given the object"
    assert re.findall(r"^// The game's reports get (.*)", whole, re.M) == [
        f"its is_spy (bool) {at}: bit 3 of +0x10", f"its score (number) {at}, 2 in rdx, 0 in r8", f"its slots (number) {at}, what Orc+0x20 holds in rdx",
        f"the rank of what rdx names (number) {at} and that", f"the worth of what r9 names (number) {at}, 1 in rdx, 5 in r8 and that",
        f"the luck of what r8 and rdx name (number) {at} and that"]


def test_an_answer_with_a_member_s_name():
    """It is said to be another value: a captain's state_id is answered one less than it is saved."""
    by = {"steam-1.21": "0x9", "gog-1.21": "0xa"}
    rows = used({"Orc": {0x10: NUMBER}}, {("Orc", 0x10): {"told": {"name": "state_id", "said": "state_id", "kind": "number", "width": 4, "by": by}}})
    whole, _got = worked(one("Orc", value(0, "Level", "uint", 4)), rows=rows, answers=[("Orc", n, "number", None, [], {}) for n in ("state_id", "rank")])
    assert re.findall(r"^// The game's reports get its (\w+) .*given the object(.*)", whole, re.M) == [("state_id", "; the member of that name may hold another value"), ("rank", "")]


def walked(*lists, more=(), **shown):
    """The members of an Orc with these lists: {a type and a name: its comment}, the structs in it left out."""
    _whole, got = worked(one("Orc", value(0, "Level", "uint", 4), *more), one("Den", value(0, "Depth", "uint", 4)), lists=lists, **shown)
    return {x.partition(";  //")[0].strip(): x.partition(";  // ")[2] for x in got if ";  //" in x and not x.startswith("        ")}


def test_a_list_the_code_walks():
    """With its elements' one value, or a struct of what they hold; one of no known kind has the size of a step."""
    rows = {"Orc[0x10]": {0: POINTER}, "Orc[0x20]": {0: FLOAT, 8: NUMBER}, "Orc[0x50]": {4: NUMBER}, "Orc[0x70]": {0: POINTER}, "Orc[0x90]": {0: FLOAT}}
    got = walked(("Orc+0x10", "range", 8, 8), ("Orc+0x20", "array", 8, 0x10), ("Orc+0x30", "range", 8, 4), ("Orc+0x40", "range", 8, 0x18),
                 ("Orc+0x50", "range", 8, 8), ("Orc+0x60", "range", 0x10, 8), ("Orc+0x70", "array", 8, 8), ("Orc+0x90", "range", 8, 0x10),
                 rows=rows, links=[("Orc[0x70]+0x0", "Den")])
    assert list(got) == ["uint32 m_nLevel", "Range<void*> m_aUnk0010", "Array<Unk0020Entry> m_aUnk0020", "Range<uint32> m_aUnk0030",
                         "Range<Unk0040Entry> m_aUnk0040", "Range<Unk0050Entry> m_aUnk0050", "Array<Den*> m_aUnk0070", "Range<Unk0090Entry> m_aUnk0090"]
    assert got["Range<uint32> m_aUnk0030"] == "+0x30; a list the code uses, Steam 0x7, GOG 0x8; each: nothing shows its kind"
    assert got["Range<Unk0040Entry> m_aUnk0040"] == "+0x40; a list the code uses, Steam 0x7, GOG 0x8"
    assert got["Range<void*> m_aUnk0010"].startswith("+0x10; a list the code uses, Steam 0x7, GOG 0x8; each: memory is reached through it, ")


def test_a_list_lies_over_no_named_field():
    """Not over the whole of one nor half of it; one that begins where it ends is the list's own."""
    named = value(0x18, "Rank", "uint", 4), listed(0x40, "Kin", {"is": "value", "kind": "uint", "width": 4})
    got = walked(("Orc+0x10", "range", 8, 8), ("Orc+0x20", "range", 8, 8), ("Orc+0x30", "range", 8, 8), ("Orc+0x48", "range", 8, 8), ("Orc+0x50", "range", 8, 8),
                 ("Den+0x60", "range", 8, 8), more=named)
    assert [x.split()[1] for x in got] == ["m_nLevel", "m_nRank", "m_aUnk0020", "m_aUnk0030", "m_aKin", "m_aUnk0050"]


def test_a_list_in_an_element_of_one():
    whole, _got = worked(one("Orc", value(0, "Level", "uint", 4)), lists=[("Orc+0x10", "range", 8, 0x18), ("Orc[0x10]+0x8", "range", 8, 4)])
    assert "        Range<uint32> m_aUnk0008;  // +0x8; " in whole and 'sizeof(Orc::Unk0010Entry) == 0x18, "Orc::Unk0010Entry"' in whole
    row = {"is": "pointer", "name": "Kin", "to": {"fields": ROW["fields"]}}                  # one struct, whoever walks the lists in it
    _whole, got = worked(one("Orc", listed(0, "Kin", copy.deepcopy(row)), listed(0x18, "Kin", copy.deepcopy(row))),
                         lists=[("Orc[0x0][0x0]+0x20", "range", 8, 4), ("Orc[0x18][0x0]+0x20", "range", 8, 4, {"steam-1.21": "0x9", "gog-1.21": "0x9"})])
    assert sum("struct KinEntry" in x for x in got) == 1 and any("Range<uint32> m_aUnk0020;" in x for x in got)


def test_a_reference():
    """Named after the object it alone refers to; the engine's class or nothing where that is what is shown."""
    three = ["Orc+0x8", "Orc+0x30", "Orc+0x58"]
    got = walked(references=[*three, "Orc+0x80"], links=[("Orc+0x28", "Den")], behind=[("Orc+0x50", "NPC")])
    assert got == {"uint32 m_nLevel": "+0x0; " + SAID, "Reference<Den> m_refDen": "+0x8; a reference to a Den, as shown at Steam 0x7, GOG 0x8",
                   "Reference<NPC> m_refUnk0030": "+0x30; a reference to a NPC, as shown at Steam 0x7, GOG 0x8",
                   "Reference<void> m_refUnk0058": "+0x58; a reference to an object, as shown at Steam 0x7, GOG 0x8",
                   "Reference<void> m_refUnk0080": "+0x80; a reference to an object, as shown at Steam 0x7, GOG 0x8"}
    assert walked(references=[("Orc+0x8", "NPC", "alike")])["Reference<NPC> m_refUnk0008"] == "+0x8; a reference to a NPC, as those of its type in the " \
        "classes are; as shown at Steam 0x7, GOG 0x8"
    both = walked(references=three[:2], links=[("Orc+0x28", "Den"), ("Orc+0x50", "Den")])
    assert list(both)[1:] == ["Reference<Den> m_refUnk0008", "Reference<Den> m_refUnk0030"]
    assert "Reference<Den> m_refDen" in walked(references=three[:1], links=[("Orc+0x28", "Den"), ("Orc+0x50", "Den")])
    assert list(walked(references=["Orc+0x10"], more=[value(0x20, "Rank", "uint", 4)])) == ["uint32 m_nLevel", "uint32 m_nRank"]


def test_a_list_of_references():
    got = walked(("Orc+0x10", "range", 8, 0x28), references=["Orc[0x10]+0x0"], behind=[("Orc[0x10]+0x20", "NPC")])
    assert got["Range<Reference<NPC>> m_aUnk0010"].endswith("; each: a reference to a NPC, as shown at Steam 0x7, GOG 0x8")


def test_what_a_kind_of_reference_leads_to():
    """Its class is declared where the header has no struct of it; what the place itself shows goes first."""
    whole, got = worked(one("Orc", value(0, "Level", "uint", 4)), one("Den", value(0, "Depth", "uint", 4)), references=[("Orc+0x8", "Quest"), ("Orc+0x30", "Den"), ("Orc+0x58", "Den")],
                        behind=[("Orc+0x78", "NPC")])
    assert [x.split(";")[0].strip() for x in got if "Reference" in x] == ["Reference<Quest> m_refUnk0008", "Reference<Den> m_refDen", "Reference<NPC> m_refUnk0058"]
    assert "class NPC;\nclass Quest;\n" in whole and "class Den;" not in whole


def fields_of(whole, name):
    """The fields of one struct written inside another, as "type name", those of the structs inside it left out."""
    edge, inside = re.search(rf"^( +)struct {name} \{{\n(.*?)\n\1\}};", whole, re.S | re.M).groups()
    return [x.split(";")[0].strip() for x in inside.split("\n") if re.match(rf"{edge}    \w[^{{]*;", x) and "_pad_" not in x]


def test_a_list_that_grows():
    """Eight bytes more than another: the room and who owns the elements, which are no fields of their own; be it named, found by the code or in an
    element, or the last field of an object that lies in another."""
    rows = {"Orc": {at: SHOWN for at in (0x10, 0x18, 0x28, 0x40)} | {0x2C: ("one", 1)}, "Orc[0x18]": {0: NUMBER}}
    orcs = {"is": "pointer", "name": "Orc", "to": {"object": "Orc"}}
    whole, got = worked(one("Orc", listed(0, "Kin", orcs)), rows=rows, grown=["Orc+0x0", "Orc+0x18"], lists=[("Orc+0x18", "range", 8, 4)])
    assert [x.partition(";  //")[0].strip() for x in got] == ["DynArray<Orc*> m_aKin", "DynArray<uint32> m_aUnk0018", "uint8 _pad_0030[0x10];", "uint32 m_Unk0040"]
    assert "Range<Orc*> m_aKin;" in worked(one("Orc", listed(0, "Kin", orcs)), rows=rows)[0]
    inside = {"is": "struct", "fields": [listed(0, "Kin", orcs)]}
    assert "DynArray<Orc*> m_aKin;" in worked(one("Orc", listed(0, "Item", inside, stride=0x18)), grown=["Orc[0x0]+0x0"])[0]
    den, orc = one("Den", {"at": 0, "is": "object", "name": "Kin", "object": "Orc"}), one("Orc", listed(0, "Kin", orcs))
    _whole, got = worked(den, orc, name="Den", rows={"Orc": {0x10: SHOWN}, "Den": {0x18: FLOAT, 0x1C: SHOWN}}, grown=["Orc+0x0"])
    assert [x.partition(";  //")[0].strip() for x in got] == ["Orc m_Kin", "float m_fUnk0018", "uint32 m_Unk001C"]
    with pytest.raises(ValueError, match="lies in the field before it"):
        worked(one("Orc", listed(0, "Kin", orcs), value(0x10, "Level", "uint", 4)), grown=["Orc+0x0"])


def test_a_list_found_that_grows_takes_no_field_s_place():
    """One the code uses, where a field that has a name begins in its last 8 bytes, is not declared."""
    for grown, shown in (((), True), (["Orc+0x0"], False)):
        whole, _got = worked(one("Orc", value(0x10, "Level", "uint", 4)), lists=[("Orc+0x0", "range", 8, 4)], grown=grown)
        assert ("m_aUnk0000;" in whole) == shown


def test_an_array_in_place():
    """Of what its elements are; where no field that has a name lies in it."""
    rows = {"Orc": {0x14: NUMBER, 0x40: FLOAT, 0x64: NUMBER}, "Orc[0x18]": {4: FLOAT}}
    got = walked(arrays=[("Orc+0x10", 3, 0x10), ("Orc+0x40", 4, 4), ("Orc+0x50", 2, 8), ("Orc+0x60", 2, 0x30), ("Orc+0xc0", 2, 8)],
                 references=["Orc+0x68"], more=[value(0xC8, "Rank", "uint", 4)], rows=rows)
    assert list(got) == ["uint32 m_nLevel", "Unk0010Entry m_aUnk0010[3]", "float m_aUnk0040[4]", "uint64 m_aUnk0050[2]", "Unk0060Entry m_aUnk0060[2]", "uint32 m_nRank"]
    assert got["Unk0010Entry m_aUnk0010[3]"] == "+0x10; 3 of them: the code has them indexed or built, as at Steam 0x7, GOG 0x8"
    assert got["float m_aUnk0040[4]"].startswith("+0x40; 4 of them: the code has them indexed or built, as at Steam 0x7, GOG 0x8; each: a float instruction uses it, ")
    whole, _got = worked(one("Orc", value(0, "Level", "uint", 4)), lists=[("Orc+0x18", "range", 8, 8)], references=["Orc+0x68"], rows=rows,
                         arrays=[("Orc+0x10", 3, 0x18), ("Orc+0x60", 2, 0x30)])
    assert fields_of(whole, "Unk0010Entry") == ["uint32 m_nUnk0004", "Range<Unk0008Entry> m_aUnk0008"]
    assert fields_of(whole, "Unk0060Entry") == ["uint32 m_nUnk0004", "Reference<void> m_refUnk0008"]
    assert 'static_assert(sizeof(Orc::Unk0010Entry) == 0x18, "Orc::Unk0010Entry");' in whole
    assert 'static_assert(sizeof(Orc::Unk0060Entry) == 0x30, "Orc::Unk0060Entry");' in whole


def test_an_array_in_an_array():
    whole, _got = worked(one("Orc", value(0, "Level", "uint", 4)), arrays=[("Orc+0x10", 3, 0x10), ("Orc+0x18", 2, 4)], rows={"Orc": {0x18: FLOAT}})
    assert fields_of(whole, "Unk0010Entry") == ["float m_aUnk0008[2]"] and "Unk0010Entry m_aUnk0010[3];" in whole


def test_an_element_that_leads_to_one_like_it():
    """The pointer is not named after the object that holds the array."""
    whole, _got = worked(one("Orc", value(0, "Level", "uint", 4)), arrays=[("Orc+0x10", 2, 0x10)], links=[("Orc+0x18", "Orc")], rows={"Orc": {0x18: POINTER}})
    assert fields_of(whole, "Unk0010Entry") == ["Orc* m_pUnk0008"]


def test_what_lies_in_an_array_is_its_first_element_s():
    """Each kind of thing found, filed under the element; what lies past it, in another object or in one whose name begins alike stays."""
    row, record = {"width": 4}, {"type": "Orc/Tribe"}
    got = emit_saved.by_element({
        "rows": {"Orc": {0xC: row, 0x10: row, 0x22: row, 0x28: row}, "Orc[0x18]": {4: row}, "Orc[0x18][0x20]": {8: row}, "Orc[0x28]": {4: row}, "OrcDen": {0x14: row}, "Den[0x18]": {4: row}},
        "records": {("Orc", 0x20): record, ("Orc[0x18]", 0): record, ("OrcDen", 0x10): record}, "lookup": None,
        "links": [{"at": "Orc+0x10", "to": "Den"}], "behind": [{"at": "OrcDen+0x10", "is": "NPC"}], "lists": [{"at": "Orc+0x18"}, {"at": "Orc[0x18]+0x20"}], "grown": [{"at": "Orc+0x18"}],
        "references": [{"at": "Orc+0x28"}], "heads": [{"at": "Orc+0x20"}],
        "keys": [{"in": "Orc", "is": "object", "at": "0x18"}, {"in": "Orc[0x18]", "is": "object", "at": "0x0"}, {"in": "Orc", "is": "class", "at": "0x18"}],
        "arrays": [{"at": "Orc+0x20", "count": 2, "stride": 4}, {"at": "Orc+0x10", "count": 2, "stride": 0x18}, {"at": "Orc+0x40", "count": 2, "stride": 4}]})
    assert {k: sorted(by) for k, by in got["rows"].items()} == {
        "Orc": [0xC, 0x28], "Orc{0x10}": [0], "Orc{0x10}{0x10}": [2], "Orc{0x10}[0x8]": [4], "Orc{0x10}[0x8][0x20]": [8], "Orc[0x28]": [4], "OrcDen": [0x14], "Den[0x18]": [4]}
    assert set(got["records"]) == {("Orc{0x10}{0x10}", 0), ("Orc{0x10}[0x8]", 0), ("OrcDen", 0x10)}
    assert [[r["at"] for r in got[kind]] for kind in ("links", "behind", "lists", "grown", "references", "heads", "arrays")] == [
        ["Orc{0x10}+0x0"], ["OrcDen+0x10"], ["Orc{0x10}+0x8", "Orc{0x10}[0x8]+0x20"], ["Orc{0x10}+0x8"], ["Orc+0x28"], ["Orc{0x10}{0x10}+0x0"], ["Orc{0x10}+0x10", "Orc+0x10", "Orc+0x40"]]
    assert [(k["in"], k["at"]) for k in got["keys"]] == [("Orc{0x10}", "0x8"), ("Orc{0x10}[0x8]", "0x0"), ("Orc", "0x18")]


def test_the_elements_of_an_array_the_save_code_names():
    """What the code uses of them besides; so for one in a list's elements, and what a pointer that fills them leads to."""
    cage = {"is": "struct", "fields": [value(0, "Beast", "record", 8)]}
    yard = {"is": "struct", "fields": [value(0, "Size", "uint", 4), row(8, "Den", {"is": "struct", "fields": [value(4, "Depth", "uint", 4)]}, 2, 8)]}
    whole, got = worked(one("Orc", row(0, "Cage", cage, 2, 0x10), row(0x20, "Tribe", {"is": "value", "name": "Tribe", "kind": "record", "width": 8, "where": "0x1"}, 2),
                            row(0x30, "Way", pointer(0, "Way", fields=[value(0, "Name", "uint", 4)]), 2), listed(0x40, "Yard", yard, stride=0x18)),
                        rows={"Orc": {8: NUMBER}, "Orc[0x40]": {8: FLOAT}, "Orc[0x30]": {4: FLOAT}}, records=[("Orc", 0), ("Orc", 0x20)])
    assert fields_of(whole, "CageEntry") == ["db::Orc_Tribe* m_pBeast", "uint32 m_nUnk0008"]
    assert fields_of(whole, "DenEntry") == ["float m_fUnk0000", "uint32 m_nDepth"] and fields_of(whole, "WayEntry") == ["uint32 m_nName", "float m_fUnk0004"]
    assert any(x.startswith("    db::Orc_Tribe* m_aTribe[2];") for x in got)


def test_an_object_as_large_as_it_is_freed():
    whole, got = worked(one("Orc", value(0, "Level", "uint", 4)), one("Den", value(0, "Depth", "uint", 4)), sizes=[("Orc", 0x20)])
    assert "// Orc, 0x20 bytes (freed at Steam 0x7, GOG 0x8); in the save code of" in whole and "// Den, its size is not known;" in whole
    assert got[-1].strip() == "uint8 _pad_0004[0x1C];" and 'static_assert(sizeof(Orc) == 0x20, "Orc");' in whole
    holds = [one("Orc", value(0, "Level", "uint", 4)), one("Den", listed(0, "Orc", {"is": "object", "name": "Orc", "object": "Orc"}, stride=0x20))]
    assert worked(*holds, sizes=[("Orc", 0x20)])[1] == got
    with pytest.raises(ValueError, match="Orc: a list's elements are 0x20 bytes apart, and it is freed as 0x28"):
        worked(*holds, sizes=[("Orc", 0x28)])


def test_a_place_in_a_linked_list():
    """Its two pointers; a reference holds one of its own, and a list of no more than two pointers beside it is not it."""
    got = walked(("Orc+0x60", "range", 8, 8), references=["Orc+0x8"], heads=["Orc+0x10", "Orc+0x30", "Orc+0x58", "Orc+0x70"])
    assert [x for x in got if "Link" in x] == ["Link m_Unk0030", "Link m_Unk0070"]
    assert got["Link m_Unk0030"] == "+0x30; a place in a linked list, as shown at Steam 0x7, GOG 0x8"


FIND = {"function": {"steam-1.21": "0x70", "gog-1.21": "0x80"}, "of": "Mgr", "to": "Orc", "path": [8, 0x10, 0x18, 0], "key": 1, "record": 0, "number": 8}
CLANS = [one("Mgr", listed(8, "Clan", {"is": "struct", "fields": [value(0, "ClanRecord", "record", 8), {"at": 8, "is": "object", "name": "Clan", "object": "Clan"}]},
                           "array", 0x20), ways=[("0x100", [8])]), one("Clan", value(0, "Size", "uint", 4)),
         one("Den", listed(0x18, "Orc", pointer(0, "Orc", object="Orc"))),
         one("Orc", value(0x28, "BossID", "uint", 4), value(0x48, "Level", "uint", 4)), one("Raid", value(8, "FactionID", "uint", 4))]


def clans(keys, name="Orc"):
    return worked(*CLANS, name=name, rows={"Clan": {8: POINTER}}, records=[("Mgr[0x8]", 0)], links=[("Clan+0x8", "Den")], keys=keys, find=FIND)


def test_a_key_s_two_places():
    """The faction's record takes the number's name, where that is one of a captain; a key nothing names has two offsets."""
    _whole, got = clans([("Orc", "object", "0x20"), ("Orc", "object", "0x38")])
    why = "a captain's {}: with +0x{:X} a key the game finds one by, Steam 0x7, GOG 0x8"
    assert [x for x in got if "a key" in x] == [
        f"    db::Orc_Tribe* m_pBossFactionRecord;  // +0x20; {why.format('faction', 0x28)}",
        f"    db::Orc_Tribe* m_pUnk0038;  // +0x38; {why.format('faction', 0x40)}",
        f"    uint32 m_nUnk0040;  // +0x40; {why.format("number in its faction's pool", 0x38)}"]
    assert "m_pFactionRecord;" in "\n".join(clans([("Raid", "object", "0x0")], "Raid")[1])


def test_the_functions_that_find_one():
    """By the two; by an object of a class or one here that holds them, called as the save code calls the number; none without a name."""
    whole, _got = clans([("NPC", "class", "0x700"), ("Orc", "object", "0x20"), ("Orc", "object", "0x38"), ("Raid", "object", "0x0")])
    assert "const Den* pPool = Entry.m_Clan.m_pDen;" in whole
    assert "inline Orc* GetOrc(const db::Record* pFaction, uint32 nFactionID) noexcept {" in whole and "(Steam 0x70, GOG 0x80)" in whole
    assert re.findall(r"^inline Orc\* (.*)$", whole, re.M)[1:] == ["GetOrc(const OrcKey& Key) noexcept {",
        "GetOrc(const NPC* p) noexcept { return detail::ByKey(p, 0x700); }", "GetBoss(const Orc* p) noexcept { return detail::ByKey(p, 0x20); }",
        "GetOrc(const Raid* p) noexcept { return detail::ByKey(p, 0x0); }"]
    assert "class NPC;" in whole and "ByKey" not in worked(*CLANS)[0]


def test_a_key_as_a_list_holds_it():
    """A list whose elements begin with one is of keys, where it steps by a key's size; a lookup that has the two elsewhere has no such struct."""
    lists, keys = [("Orc+0x60", "range", 8, 0x10), ("Orc+0x70", "range", 8, 0x18), ("Orc+0x80", "range", 8, 0x10)], ["Orc[0x60]", "Orc[0x70]", "Den[0x60]"]

    def got(find=FIND, at="0x0"):
        return worked(*CLANS, rows={"Clan": {8: POINTER}}, records=[("Mgr[0x8]", 0)], links=[("Clan+0x8", "Den")], keys=[(k, "object", at) for k in keys], find=find, lists=lists)
    whole, members = got()
    assert "struct OrcKey {\n    db::Orc_Tribe* m_pFactionRecord;  // +0x0\n    uint32 m_nFactionID;  // +0x8; " in whole
    assert "static_assert(offsetof(OrcKey, m_nFactionID) == 0x8, " in whole and 'static_assert(sizeof(OrcKey) == 0x10, "OrcKey");' in whole
    assert "    return GetOrc(reinterpret_cast<const db::Record*>(Key.m_pFactionRecord), Key.m_nFactionID);" in whole
    lines = [x.strip() for x in members if x.startswith("    Range<")]
    assert lines[0] == "Range<OrcKey> m_aUnk0060;  // +0x60; captains by their keys: a list the code uses, Steam 0x7, GOG 0x8"
    assert [x.split(";")[0] for x in lines[1:]] == ["Range<Unk0070Entry> m_aUnk0070", "Range<Unk0080Entry> m_aUnk0080"]
    assert "Range<Unk0060Entry> m_aUnk0060" in got(at="0x4")[0]
    whole, _members = got({**FIND, "key": 0, "record": 8, "number": 0})
    assert "OrcKey" not in whole and "Range<Unk0060Entry> m_aUnk0060" in whole


def test_a_lookup_through_a_reference():
    """The pool a faction refers to is asked for what it refers to."""
    mgr = copy.deepcopy(CLANS[0])
    mgr["fields"][0]["stride"] = 0x40
    whole, _got = worked(mgr, *CLANS[1:], records=[("Mgr[0x8]", 0)], references=["Clan+0x8"], links=[("Clan+0x28", "Den")], find={**FIND, "path": [8, 0x30, 0x18, 0]})
    assert "const Den* pPool = Entry.m_Clan.m_refDen.m_pTarget;" in whole


GAME = r"""
#include <cstdio>
#include "sow/sow.hpp"
#include "sow/db/Faction.hpp"
using namespace sow;
using namespace sow::saved;
int main() {
    alignas(8) static uint8 aBytes[3][0x28]{};                             // three records: nothing of them is read
    const db::Record* aRecord[3];
    for (uint32 i = 0; i < 3; ++i) { aRecord[i] = reinterpret_cast<const db::Record*>(aBytes[i]); }
    if (GetFactionMgr() != nullptr || GetFactionMember(aRecord[0], 0) != nullptr) { return 1; }      // before sow::Init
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

    // the captains by their keys: the second of two factions is Ratbag's and has the second pool
    static FactionMgr::FactionEntry aFactions[3]{};                        // the third has no record
    auto* pFirst = reinterpret_cast<db::Faction_Definition*>(aBytes[0]);
    auto* pSecond = reinterpret_cast<db::Faction_Definition*>(aBytes[1]);
    if (GetFactionMember(aRecord[1], 0) != nullptr) { return 9; }        // no factions yet
    Mgr.m_aFaction = {aFactions, 3};
    aFactions[0].m_pFactionRecord = pFirst;
    aFactions[1].m_pFactionRecord = pSecond;
    if (GetFactionMember(aRecord[1], 0) != nullptr) { return 10; }       // nor a pool
    if (aFactions[0].m_Faction.m_refFactionPool || aFactions[0].m_Faction.m_refFactionPool.get() != nullptr) { return 17; }
    aFactions[0].m_Faction.m_refFactionPool.m_pTarget = &aPools[0].m_FactionPool;
    aFactions[1].m_Faction.m_refFactionPool.m_pTarget = &aPools[1].m_FactionPool;
    aFactions[2].m_Faction.m_refFactionPool.m_pTarget = &aPools[1].m_FactionPool;
    if (!aFactions[1].m_Faction.m_refFactionPool || aFactions[1].m_Faction.m_refFactionPool->m_aFactionMember.size() != 1) { return 18; }
    if (GetFactionMember(aRecord[1], 0) != &aMembers[2] || GetFactionMember(aRecord[0], 1) != &aMembers[1]) { return 11; }
    if (GetFactionMember(aRecord[1], 1) != nullptr || GetFactionMember(aRecord[0], 0xFFFFFFFF) != nullptr) { return 12; }
    if (GetFactionMember(aRecord[2], 0) != nullptr || GetFactionMember(static_cast<const db::Record*>(nullptr), 0) != nullptr) { return 13; }
    aMembers[0].m_nBossID = 0xFFFFFFFF;
    aMembers[1].m_pBossFactionRecord = pSecond;                            // serves Ratbag, who serves no one
    if (GetBoss(&aMembers[1]) != &aMembers[2] || GetBoss(&aMembers[0]) != nullptr || GetBoss(&aMembers[2]) != nullptr) { return 14; }
    if (GetBoss(nullptr) != nullptr) { return 15; }
    static uint8 aNpc[0x4000];                                             // a character of the game's: its key is at @KEY@
    *reinterpret_cast<const void**>(aNpc + @KEY@) = aRecord[0];
    *reinterpret_cast<uint32*>(aNpc + @KEY@ + 8) = 1;
    const auto* pNpc = reinterpret_cast<const NPC*>(aNpc);
    if (GetFactionMember(pNpc) != &aMembers[1]) { return 16; }

    // the captains that guard one, and its traits
    FactionMemberKey aGuards[] = {{pSecond, 0}, {pFirst, 1}, {pFirst, 7}};
    aMembers[0].m_aUnk02E8 = {aGuards, aGuards + 3};
    uint32 nGuards = 0;
    for (const FactionMemberKey& Key : aMembers[0].m_aUnk02E8) {
        FactionMember* pGuard = GetFactionMember(Key);
        if (pGuard != (nGuards == 0 ? &aMembers[2] : nGuards == 1 ? &aMembers[1] : nullptr)) { return 19; }
        ++nGuards;
    }
    db::Faction_Trait* aTraits[] = {reinterpret_cast<db::Faction_Trait*>(aBytes[2])};
    aMembers[0].m_aUnk0198 = {aTraits, aTraits + 1};
    if (nGuards != 3 || aMembers[0].m_aUnk0198.size() != 1 || aMembers[0].m_aUnk0198[0] != aTraits[0]) { return 20; }

    // a list of either kind: one whose room nothing shows, and one that grows
    uint32 aNumbers[] = {7, 8, 9}, nAll = 0;
    const Range<uint32> Known{aNumbers, aNumbers + 3};
    const DynArray<uint32> Grows{aNumbers, aNumbers + 3, 8, true};
    for (uint32 n : Known) { nAll += n; }
    if (nAll != 24 || Known.size() != 3 || Known[2] != 9) { return 21; }
    for (uint32 n : Grows) { nAll += n; }
    if (nAll != 48 || Grows.size() != 3 || Grows[2] != 9 || Grows.empty() || !DynArray<uint32>{}.empty()) { return 22; }
    return 0;
}
"""


@MSVC
def test_a_mod_walks_the_lists():
    """The header itself, over a manager, two pools and three captains laid out here."""
    with open(os.path.join(INCLUDE, "sow", "saved.hpp"), encoding="utf-8") as f:
        whole = f.read()
    at = re.search(r"ids::Saved::FactionMgr, \{(0x[0-9A-F]+)\}\)", whole)[1]
    key = re.search(r"GetFactionMember\(const CCharacter\* p\) noexcept \{ return detail::ByKey\(p, (0x[0-9A-F]+)\)", whole)[1]
    ok, out = compile_run(INCLUDE, GAME.replace("@AT@", at).replace("@KEY@", key))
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
