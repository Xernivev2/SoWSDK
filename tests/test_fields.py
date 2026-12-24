# SPDX-License-Identifier: MIT
"""The fields of each class's objects (sdkgen/fields.py, roadmap 3.13): what the uses of a place prove, what the
builds prove together, the headers, and the committed data of both builds. The walk that finds the uses, and whose
field a place is: test_objwalk.py."""

import collections
import glob
import json
import os
import re

import pytest

from sdkgen import fields
from sdkgen.facts import Member
from sdkgen.fields import decide
from sdkgen.flowgraph import FlowGraph

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# -- what uses prove ----------------------------------------------------------------------------------
def _decide(**places):
    """decide() for {"x8": "load 4, signed 4"}, as "4 integer signed" or the reason."""
    got = decide({int(k[1:], 16): {(u.split()[0], int(u.split()[1])): 0 for u in v.split(", ")} for k, v in places.items()})
    sign = {True: " signed", False: " unsigned", None: ""}
    return {f"x{o:X}": r["why"] if "why" in r else f"{r['width']} {r['kind']}{sign[r['signed']]}" for o, r in got.items()}


NOTHING = "only set to constants, or copied with what lies beside it"
MOVED = "8 bytes moved at once: one field or several"
MASKED = "only one byte masked: a field of its own or a part of a wider one"
DOUBT = "used only where a field beside it was compared with a constant: a union's part may be so"


def test_the_width_the_uses_prove():
    """What does something with the value decides its width, an address's use above all; else its moves, of 4 bytes at
    most and all alike, or a one-byte constant (a wider one may set several fields). Eight bytes moved at once may be
    two fields."""
    assert _decide(x8="load 4, store 4", x18="store 4, clear 8", x20="signed 4, load 8, load 4", x30="one 1, bits 4, pointer 8",
                   x40="zero 1", x41="clear 1", x42="constant 1", x43="block 1, clear 1", x48="equal 8", x50="constant 1, load 1", x58="pointer 8, integer 4, load 4") == {
        "x58": "8 pointer", "x8": "4 None", "x18": "4 None", "x20": "4 integer signed", "x30": "8 pointer", "x40": "1 None",
        "x41": "1 None", "x42": "1 None", "x43": "1 None", "x48": "8 None", "x50": "1 None"}
    assert _decide(x8="clear 8", x10="constant 2, block 16", x20="array 4", x28="load 4, load 8", x30="integer 1, signed 4",
                   x38="load 8, clear 8", x40="load 4, load 2", x48="load 8, clear 1", x50="equal 4, equal 8") == {
        "x8": NOTHING, "x10": NOTHING, "x20": "an array begins there", "x28": "used at 4 and at 8 bytes",
        "x30": "used at 1 and at 4 bytes", "x38": MOVED, "x40": "used at 2 and at 4 bytes", "x48": MOVED,
        "x50": "used at 4 and at 8 bytes"}
    assert decide({8: {("load", 8): 0, ("clear", 4): 0}})[8]["moved"] == 8


def test_a_byte_of_a_wider_field():
    """MSVC tests and masks a part of a wider field alone, so a mask narrower than another use is a part's, a mask of one
    byte proves no width, and beside a wider use a zero test of one byte does not either (a store of one is one byte's);
    a move wider than what is done with the value may be of several fields."""
    assert _decide(x8="bits 1, integer 4", x10="bits 1, zero 1, signed 4", x18="bits 1, load 4", x20="bits 1", x28="bits 1, load 1",
                   x30="zero 1, load 4", x34="one 1, signed 4", x38="equal 2, store 4", x40="bits 1, clear 1",
                   x48="bits 1, bits 2, load 2, bits 4, load 4", x50="bits 2, signed 4", x58="equal 2, signed 4") == {
        "x8": "4 integer", "x10": "4 integer signed", "x18": "4 integer", "x20": MASKED, "x28": "1 integer",
        "x30": "used at 1 and at 4 bytes", "x34": "used at 1 and at 4 bytes", "x38": "used at 2 and at 4 bytes", "x40": "1 integer",
        "x48": "4 integer", "x50": "4 integer signed", "x58": "used at 2 and at 4 bytes"}


def test_a_field_set_in_parts():
    """A place moved whole but set to constants in parts is several fields (a color's four bytes); a zero says
    nothing, for MSVC clears neighbors with one wide zero and the rest after it."""
    assert _decide(x8="load 4, constant 1", x10="load 4", x11="constant 1", x18="load 4", x19="clear 1", x20="equal 4",
                   x21="constant 1", x28="load 4, constant 4", x30="load 4, ones 2", x38="load 4, clear 1") == {
        "x38": "4 None",
        "x30": "4 bytes moved at once: one field or several", "x8": "4 bytes moved at once: one field or several", "x10": "overlaps the field at 0x11", "x11": "overlaps the field at 0x10",
        "x18": "overlaps the field at 0x19", "x19": "overlaps the field at 0x18", "x20": "overlaps the field at 0x21",
        "x21": "overlaps the field at 0x20", "x28": "4 None"}
    assert _decide(x8="pointer 8", xC="clear 4") == {"x8": "8 pointer", "xC": NOTHING}


def test_an_unaligned_access_moves_several_fields():
    """No field lies at an address its width does not divide: such an access proves nothing, and one beside it
    that is aligned decides."""
    assert _decide(x9="load 4", xD="bits 2", x11="store 4, load 1", x12="array 4") == {
        "x9": NOTHING, "xD": NOTHING, "x11": "1 None", "x12": "an array begins there"}


def test_the_type_the_uses_prove():
    """A float beside an integer decides nothing; an address may be moved on, compared or masked, so eight bytes
    are an integer by a signed use of all of them alone; a sign only where every use that shows one agrees."""
    assert _decide(x50="integer 8, bits 8", x58="unsigned 8", x60="signed 8, bits 8", x68="pointer 8, signed 8",
                   x70="pointer 8, signed 4, bits 1", x78="address 8, store 8, clear 8", x80="address 8, pointer 8") == {
        "x78": "8 pointer", "x80": "8 pointer", "x50": "8 None", "x58": "8 None", "x60": "8 integer signed", "x68": "used as integer and as pointer", "x70": "8 pointer"}
    assert _decide(x8="float 4, load 4", x10="float 4, bits 4", x18="pointer 8, integer 8, unsigned 8", x20="signed 4, unsigned 4",
                   x24="unsigned 4, equal 4", x30="double 8", x40="floats 16") == {
        "x8": "4 float", "x10": "used as float and as integer", "x18": "8 pointer", "x20": "4 integer",
        "x24": "4 integer unsigned", "x30": "8 double", "x40": "16 floats"}


def test_what_a_flag_is():
    """A byte set to a test's result, or to 1 and to 0 or asked whether it is 0, and never taken for a number: it may be
    flipped, or combined with another. One only ever set to 1, or to something not known too, may be any number, and
    one that a constant sets to another is none: a wider constant's byte that is neither 0 nor 1, wherever it begins."""
    assert _decide(x8="truth 1, load 1, zero 1, joined 1", x7="truth 1, store 1, zero 1", x9="truth 1, integer 1", xA="clear 1, load 1", xB="truth 1, equal 1",
                   xC="truth 1, constant 1", xD="joined 1, load 1", xE="one 1, zero 1", xF="one 1, clear 1, load 1", x10="one 1",
                   x11="one 1, store 1, load 1", x12="one 1, clear 1, equal 1", x13="one 1, clear 1, store 1") == {
        "x7": "1 None", "x8": "1 flag", "x9": "1 integer", "xA": "1 None", "xB": "1 None", "xC": "1 None", "xD": "1 None", "xE": "1 flag",
        "xF": "1 flag", "x10": "1 None", "x11": "1 None", "x12": "1 None", "x13": "1 None"}
    assert _decide(x8="one 1, clear 1, ones 2", x9="truth 1", x10="constant@01 2, one 1, clear 1", x11="truth 1", x12="truth 1",
                   x18="constant@23? 4", x19="truth 1", x1B="truth 1", x24="constant@0 8, one 1, clear 1", x25="truth 1") == {
        "x8": "1 flag", "x9": "1 flag", "x10": "1 None", "x11": "1 None", "x12": "1 flag", "x18": DOUBT, "x19": "1 flag",
        "x1B": "1 None", "x24": "1 None", "x25": "1 flag"}


def test_a_use_in_doubt_proves_nothing():
    """What a place is used as only where a field beside it was compared with a constant may be a union's part: it proves
    no width and no kind, and speaks against another, or its sign."""
    assert _decide(x8="pointer? 8, load 8, store 8", x10="pointer? 8, equal 8, load? 8", x18="pointer 8, integer? 8, zero? 8",
                   x20="pointer 8, float? 4", x28="load 4, store 4, pointer? 8", x30="load? 4", x34="float 4, signed? 4",
                   x38="float? 4", x40="load 8, store? 8", x48="load 4, load? 8", x50="array? 4", x58="signed 4, unsigned? 4",
                   x60="load 4, float? 4", x68="signed 4, truth? 1", x70="signed 4, bits? 1, zero? 1", x78="store 1, equal? 2",
                   x80="pointer 8, equal? 4, bits? 4") == {
        "x8": DOUBT, "x10": "8 None", "x18": "8 pointer", "x20": "used as float and as pointer", "x80": "8 pointer", "x28": "used at 4 and at 8 bytes",
        "x30": DOUBT, "x34": "used as float and as integer", "x38": DOUBT, "x40": MOVED, "x48": "4 None", "x50": DOUBT,
        "x58": "4 integer", "x60": "4 None", "x68": "used at 1 and at 4 bytes", "x70": "4 integer signed",
        "x78": "used at 1 and at 2 bytes"}


def test_two_fields_never_share_a_byte():
    """Where one would begin inside another, neither is decided; a place whose own width is not proven takes nothing
    from the field it lies in."""
    assert _decide(x8="load 8, store 8", xC="float 4") == {"x8": MOVED, "xC": "4 float"}
    assert _decide(x8="pointer 8", xC="load 4") == {"x8": "overlaps the field at 0xc", "xC": "overlaps the field at 0x8"}
    assert _decide(x8="signed 4", xC="signed 4") == {"x8": "4 integer signed", "xC": "4 integer signed"}


# -- what every build proves, and the headers ----------------------------------------------------------
def _doc(**classes):
    """A fields.json: Cls="8: 4 integer signed 0x10, 10: why" by offset."""
    use = {"pointer": "pointer", "float": "float", "integer": "integer", "flag": "truth", "None": "load"}
    out = {}
    for c, text in classes.items():
        rows = []
        for part in text.split(", "):
            off, rest = part.split(": ")
            if rest == "why":
                rows.append({"offset": "0x" + off, "why": "unknown", "uses": []})
                continue
            w, kind, sign, at = rest.split()
            signed = {"+-": True, "+": False, ".": None}[sign]
            u = "signed" if signed else "unsigned" if signed is False else use[kind]
            rows.append({"offset": "0x" + off, "width": int(w), "kind": None if kind == "None" else kind, "signed": signed,
                         "uses": [[u, int(w), "0x1", at], ["store" if int(w) > 1 else "clear", int(w), "0x1", "0x99"]]})
        out[c] = rows
    return {"classes": out}


STEAM = _doc(Mid="8: 8 pointer . 0x10, 10: 4 float . 0x20, 14: 4 integer +- 0x30, 18: 4 integer + 0x40, 1c: why, 20: 1 flag . 0x50",
             Leaf="40: 4 None . 0x60, 48: 4 float . 0x70, 50: 4 integer + 0x80")
GOG = _doc(Mid="8: 8 None . 0x11, 10: 4 float . 0x21, 14: 4 integer . 0x31, 18: 4 integer + 0x41, 1c: 4 None . 0x5, 20: 1 None . 0x51",
           Leaf="40: 8 None . 0x61, 48: 4 integer . 0x71, 50: 4 integer +- 0x81")


def test_what_the_builds_prove_together():
    """A field is declared as the uses of every build prove it together: one build may show the kind or the sign
    the other does not (each use names its own instruction); a width, a kind or a sign against the other's is a
    disagreement, and a place one build does not use, or whose width it does not prove, is told apart."""
    got = fields.agreed({"gog-1": GOG, "steam-1": STEAM})
    assert {c: sorted(fs) for c, fs in got.items()} == {"Mid": [0x8, 0x10, 0x14, 0x18, 0x1C, 0x20], "Leaf": [0x50]}
    assert got["Mid"][0x18] == {"width": 4, "kind": "integer", "signed": False,
                                "uses": {"steam-1": ("unsigned", "0x40"), "gog-1": ("unsigned", "0x41")}}
    assert got["Mid"][0x8] == {"width": 8, "kind": "pointer", "signed": None, "uses": {"steam-1": ("pointer", "0x10")}}
    assert (got["Mid"][0x14]["signed"], got["Leaf"][0x50]["signed"]) == (True, None)
    assert fields.compare(STEAM, GOG) == {"alike": 2, "fuller": ["Mid+0x8", "Mid+0x14", "Mid+0x20"],
                                          "differ": ["Leaf+0x40", "Leaf+0x48", "Leaf+0x50"], "one": ["Mid+0x1c"]}
    moved, used = _doc(Mid="8: 4 None . 0x1"), _doc(Mid="8: 8 pointer . 0x2")
    assert set(fields.agreed({"a": moved, "b": used})["Mid"]) == {0x8}
    assert fields.compare(moved, used)["differ"] == ["Mid+0x8"], "two widths, though one use outweighs the other"
    assert fields.compare(STEAM, STEAM) == {"alike": 8, "fuller": [], "differ": [], "one": []}
    inside = _doc(Mid="8: 8 pointer . 0x2, c: 4 float . 0x3")
    assert "Mid" not in fields.agreed({"a": _doc(Mid="8: 8 pointer . 0x1"), "b": inside}), "one build shows another field inside it"
    assert fields.compare(_doc(Mid="8: 8 pointer . 0x1"), inside)["differ"] == ["Mid+0x8"]
    alone = _doc(Mid="8: 8 pointer . 0x1")
    assert fields.agreed({"steam-1": STEAM, "gog-1": alone}) == {"Mid": {0x8: {
        "width": 8, "kind": "pointer", "signed": None, "uses": {"steam-1": ("pointer", "0x10"), "gog-1": ("pointer", "0x1")}}}}
    assert len(fields.compare(STEAM, alone)["one"]) == 7


def test_the_members_no_one_named():
    """A field no member covers is declared by its offset, its prefix saying the kind, a kind not proven said
    so; an integer's sign only where its uses prove it."""
    rows = fields.agreed({"steam-1": STEAM})
    doc = fields.members_doc(rows, lambda c, lo, hi: c == "Mid" and lo < 0x14 and 0x10 < hi)
    assert [(c, m["offset"], m["type"], m["name"]) for c, b in doc["classes"].items() for m in b["members"]] == [
        ("Leaf", "0x40", "uint32", "m_Unk0040"), ("Leaf", "0x48", "float", "m_fUnk0048"),
        ("Leaf", "0x50", "uint32", "m_nUnk0050"), ("Mid", "0x8", "ptr", "m_pUnk0008"), ("Mid", "0x14", "int32", "m_nUnk0014"),
        ("Mid", "0x18", "uint32", "m_nUnk0018"), ("Mid", "0x20", "uint8", "m_bUnk0020")]
    said = {m["name"]: m["evidence"] for b in doc["classes"].values() for m in b["members"]}
    assert said["m_pUnk0008"] == "memory is reached through it, Steam 0x10"
    assert said["m_Unk0040"] == "only moved: read, Steam 0x60"
    low = {"classes": {"Mid": [{"offset": "0x8", "uses": [["zero", 4, "0x1", "0x10"], ["zero", 1, "0x1", "0x11"]]}]}}
    assert fields.agreed({"steam-1": low})["Mid"][8]["uses"] == {"steam-1": ("zero", "0x10")}, "the use of the whole field"
    kept = fields.members_doc({"Mid": {8: {"width": 4, "kind": None, "signed": None, "uses": {"steam-1": ("zero", "0x1"), "gog-1": ("load", "0x2")}}}},
                              lambda *_a: False)
    assert kept["classes"]["Mid"]["members"][0]["evidence"] == "kind not proven: compared with zero, Steam 0x1; read, GOG 0x2"
    both = fields.agreed({"gog-1": GOG, "steam-1": STEAM})["Mid"]
    assert fields.said(both[0x10]) == "a float instruction uses it, Steam 0x20, GOG 0x21"
    assert fields.said({"uses": {"steam-1": ("zero", "0x1"), "gog-1": ("load", "0x2")}}) == \
        "compared with zero, Steam 0x1; read, GOG 0x2"
    assert [fields.member_type({"kind": k, "width": w, "signed": s}) for k, w, s in
            (("float", 4, None), ("double", 8, None), ("floats", 16, None), ("integer", 2, True), (None, 8, None))] == [
        ("float", "m_fUnk"), ("double", "m_dUnk"), ("float[4]", "m_fUnk"), ("int16", "m_nUnk"), ("uint64", "m_Unk")]


def test_a_place_only_moved_is_a_comment():
    """Eight bytes moved at once on every build, and never used as anything, are no member but a comment that says
    where; one a build uses is no such place."""
    def doc(*uses):
        return {"classes": {"Mid": [{"offset": "0x8", "why": "", "uses": [list(u) for u in uses]}]}}
    steam, gog = doc(("load", 8, "0x1", "0x10"), ("store", 8, "0x1", "0x12")), doc(("store", 8, "0x2", "0x20"), ("clear", 8, "0x2", "0x22"))
    assert fields.leads({"steam-1": steam, "gog-1": gog}) == {
        "Mid": {8: "8 bytes moved at once, one field or several: read, Steam 0x10; written, GOG 0x20"}}
    assert fields.agreed({"steam-1": steam, "gog-1": gog}) == {}
    assert fields.leads({"steam-1": steam, "gog-1": doc(("zero", 8, "0x2", "0x20"))}) == {"Mid": {}}


def test_a_named_member_takes_the_type_its_uses_prove():
    """A uint64 memory is reached through is a pointer, name and all; an int32 used as an unsigned number a
    uint32. A person's fact, an array and a type the uses do not contradict stay."""
    def m(off, name, typ, size, **kw):
        return Member(cls="Mid", offset=off, name=name, type=typ, cpp_type=typ, count=kw.pop("count", None), size=size,
                      align=size, status="MEASURED", evidence="Lua.", **{"derived": True, **kw})
    ms = [m(0x8, "m_nTarget", "uint64", 8), m(0x10, "m_fScale", "float", 4), m(0x14, "m_nCount", "int32", 4),
          m(0x18, "m_nTicks", "int32", 4)]
    got = fields.retype({"Mid": ms}, fields.agreed({"steam-1": STEAM}))
    assert got == ["Mid.m_nTarget +0x8: void* m_pTarget", "Mid.m_nTicks +0x18: uint32 m_nTicks"]
    assert [(x.name, x.type, x.cpp_type) for x in ms] == [("m_pTarget", "ptr", "void*"), ("m_fScale", "float", "float"),
                                                         ("m_nCount", "int32", "int32"), ("m_nTicks", "uint32", "uint32")]
    assert ms[0].evidence == "Lua. Its type by its uses: memory is reached through it, Steam 0x10."
    kept = [m(0x8, "m_nTarget", "uint64", 8, derived=False), m(0x18, "m_nTicks", "int32", 4, count=1)]
    assert fields.retype({"Mid": kept}, fields.agreed({"steam-1": STEAM})) == []


def test_the_data_file():
    """fields.json: one field a line, and what was put in read back."""
    doc = {"functions": 2, "cut": [], "past": {"0x1": {"offsets": ["0x2"], "classes": 1}}, **STEAM}
    text = fields.dump(doc, {"generator": "g", "build": {"name": "b"}})
    assert json.loads(text) == {"generator": "g", "build": {"name": "b"}, **doc}
    assert sum(1 for l in text.split("\n") if l.startswith("   {")) == 9


# -- the committed data ---------------------------------------------------------------------------------
def _committed(build):
    with open(os.path.join(ROOT, "data", build, "fields.json"), encoding="utf-8") as f:
        return json.load(f)


def test_the_fields_of_both_builds():
    """Measured 2026-12-24: 7,092 fields in 238 classes, none decided two ways and none on one build alone: 7,089 alike on
    each, and three of which one build shows more. The controls of the whole reading: of some 24,900 functions,
    24 calls deep, 6 reach outside their class's exact size (which the walk does not know), the same six on both builds: three
    of the allocator's, handed an object to free, read the block's header before it, and three ask a GameBase for its class in
    a way not read; and what the 1,065 objects in place show of themselves (inner.py) lies within their class's size, all of it."""
    steam, gog = _committed("steam-1.21"), _committed("gog-1.21")
    r = fields.compare(steam, gog)
    assert (r["alike"], r["fuller"], r["differ"], r["one"]) == (7089, ["AINodePatrol+0x2d8", "CPlayerObj+0x2d08", "CPlayerObj+0x2d0c"], [], [])
    assert (steam["functions"], gog["functions"]) == (24985, 24947) and steam["cut"] == gog["cut"] == []
    assert (steam["in_place"], steam["spilled"]) == (gog["in_place"], gog["spilled"]) == (1065, [])
    header = {"offsets": ["-0x10", "-0x8"], "classes": 433}
    past = [header, {"offsets": ["0x12b"], "classes": 1}, header, header, {"offsets": ["0x12a", "0x138"], "classes": 1},
            {"offsets": ["0x128", "0x129"], "classes": 1}]
    assert list(steam["past"].values()) == list(gog["past"].values()) == past
    docs = {"steam-1.21": steam, "gog-1.21": gog}
    got = fields.agreed(docs)
    assert (len(got), collections.Counter(x["kind"] for fs in got.values() for x in fs.values())) == \
        (238, {"pointer": 3536, None: 2119, "float": 857, "integer": 408, "flag": 147, "double": 25})
    assert sum(len(v) for v in fields.leads(docs).values()) == 85


def test_what_the_second_audit_found():
    """An independent reading of 5,825 fields (2026-12-22) found eleven wrong: a byte widened with zeros and converted
    called signed, a flag that takes a 2, NPC code read as the player's, and seven places that hold an address only while a
    tag or a capacity beside them says so. Each is right now, or not decided."""
    for build in ("steam-1.21", "gog-1.21"):
        rows = {c: fields._by_offset(fs) for c, fs in _committed(build)["classes"].items()}
        assert rows["WorldModelBase"][0x121]["signed"] is False and rows["AINodeBattle"][0x5AC]["kind"] is None
        assert rows["CPlayerObj"][0x2F40]["kind"] == "pointer"
        assert (rows["CPlayerObj"][0x2D38]["width"], rows["CPlayerObj"][0x2D38]["kind"]) == (4, "float"), "the player's own, not the NPC's pointer"
        for cls, off in (("CPlayerObj", 0x3BF8), ("InventoryItemUI", 0x600), ("NavMarker", 0x280), ("TravelPoint", 0x2C8),
                         ("CCharacter", 0x1930), ("CClientKeyframer", 0x218), ("KeyFramer", 0x240)):
            assert rows[cls][off].get("why") == DOUBT, (build, cls)


def test_what_the_third_audit_found():
    """A third independent reading (2026-12-22) found one field of 6,580 wrong, a byte that takes a 2 called a flag, and
    34 right ones dropped: fields beside a value compared with a constant, and those a loop reads through a register that
    changes after it. The byte is a signed number (what is done through the pointers to such an item says so, roadmap 3.14),
    and what the loops and the narrower uses prove is back."""
    for build in ("steam-1.21", "gog-1.21"):
        rows = {c: fields._by_offset(fs) for c, fs in _committed(build)["classes"].items()}
        got = lambda cls, off: (rows[cls][off]["kind"], rows[cls][off]["width"], rows[cls][off].get("why"))
        assert got("InventoryItemUI", 0x9AC) == ("integer", 1, None) and rows["InventoryItemUI"][0x9AC]["signed"] is True
        assert got("GameBase", 0xE8) == got("CinemaPlayer", 0x1A9) == ("flag", 1, None)
        for off in (0xAD0, 0xAD8, 0xAE0):
            assert got("CWorldUICharacter", off) == ("integer", 4, None), (build, hex(off))
        for off in (0xAA4, 0xAB4, 0xAB8, 0xABC, 0xB08):
            assert got("CWorldUICharacter", off) == ("float", 4, None), (build, hex(off))
        for cls, off in (("AINodePatrol", 0x2B8), ("CBehaviorVisualization", 0xAA8), ("CClientKeyframer", 0x298),
                         ("KeyFramer", 0x2C0), ("LookAtTrigger", 0x148), ("MapMarker", 0x148),
                         ("CombatProjectileEmitter", 0x180)):
            assert got(cls, off) == ("pointer", 8, None), (build, cls)


def test_a_move_of_four_bytes_at_most_is_one_field():
    """The control of the width rule: where the other uses of a place prove its width, no move of 1, 2 or 4 bytes there is
    wider than it, on either build; moves of 8 bytes, over two fields of 4, are at 13 places."""
    for build in ("steam-1.21", "gog-1.21"):
        n = collections.Counter()
        for rows in _committed(build)["classes"].values():
            for r in rows:
                real = fields.width_of((u, w) for u, w, _f, _at in r["uses"] if u not in fields.WEAK and u[-1] != "?")
                n.update((w, real) for w in {w for u, w, _f, _at in r["uses"] if u in ("load", "store")} if real and w != real)
        assert {k: v for k, v in n.items() if k[0] > k[1]} == {(8, 4): 13}, build


DECLARED = re.compile(r"^    (?P<type>(?:db::)?[A-Za-z_]\w*\*?) (?P<name>m_\w+);\s+// \+0x(?P<off>[0-9A-F]+)  (?:derived|MEASURED|IN-GAME CONFIRMED)")
SIZES = {"bool": 1, "uint8": 1, "uint16": 2, "uint32": 4, "int32": 4, "float": 4, "uint64": 8, "double": 8}


def test_the_named_members_have_the_types_their_uses_prove():
    """A blind control: every member another rule declares (the Lua bindings, the property getters, the tables
    stored in place, a person's fact), against the type its uses prove on each build. None differs; the 82
    whose type the uses gave (fields.retype) say so."""
    members, given = [], []
    for path in sorted(glob.glob(os.path.join(ROOT, "include", "sow", "classes", "*.hpp"))):
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        for line, evidence in zip(lines, lines[1:]):
            m = DECLARED.match(line)
            if m:
                members.append((os.path.basename(path)[:-4], m["type"], m["name"], int(m["off"], 16)))
                given += [m["name"]] if "Its type by its uses" in evidence else []
    assert len(given) == 82 and [n for n in given if not n.startswith("m_p")] == ["m_nIntervalMax", "m_nTickLength"]
    assert {"m_pTarget", "m_pTargetObject", "m_pActivationRecord", "m_pFaction", "m_pSpawnArea"} <= set(given)
    for build in ("steam-1.21", "gog-1.21"):
        rows = {c: fields._by_offset(fs) for c, fs in _committed(build)["classes"].items()}
        same, other = 0, []
        for cls, typ, name, off in members:
            r = rows.get(cls, {}).get(off)
            width = 8 if typ.endswith("*") else SIZES.get(typ)
            if r is None or "why" in r or width is None:
                continue
            kind = "pointer" if typ.endswith("*") else typ if typ in ("float", "double") else "integer"
            fits = r["width"] == width and (r["kind"] in (None, kind) or (r["kind"], width) == ("flag", 1))
            if fits and not (typ == "int32" and r["signed"] is False):
                same += 1
            else:
                other.append(f"{cls}::{name}")
        assert (same, other) == (380, []), build


def test_the_fields_in_the_headers():
    """A field no one named is one line of its class, its offset asserted, with what proves it on each build;
    the Lua methods that reach it keep their comment under it. A place only moved is a comment beside its padding
    where no other rule declares it: 81 of the 85 (a reference has the places of its own: references.py). The fields a setting names are test_setnames.py's."""
    with open(os.path.join(ROOT, "include", "sow", "classes", "BaseClass.hpp"), encoding="utf-8") as f:
        text = f.read()
    at = text.index("    db::Record* m_pUnk0050;")
    line, lead = text[at:].split("\n", 2)[:2]
    assert re.fullmatch(r"    db::Record\* m_pUnk0050; +// \+0x50  it leads to a record: [^;]*; memory is reached through it, Steam 0x[0-9a-f]+, GOG 0x[0-9a-f]+", line)
    assert lead.startswith("    // +0x50 r:i64: Lua AINodeAbstract:GetNodeSet, ")
    assert 'static_assert(offsetof(BaseClass, m_pUnk0050) == 0x50, "BaseClass::m_pUnk0050");' in text
    assert "\n    void* m_pUnk0000" not in text and "    float m_fScale;                              // +0xC8  IN-GAME CONFIRMED  the object's size" in text
    rx, n = re.compile(r"^    \S+ m_[pfnbd]?Unk[0-9A-F]{4}(?:\[4\])?; +// \+0x[0-9A-F]+  (?!derived)", re.M), 0
    moved = 0
    for path in glob.glob(os.path.join(ROOT, "include", "sow", "classes", "*.hpp")):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        n += len(rx.findall(text))
        moved += len(re.findall(r"^    // \+0x[0-9A-F]+  [48] bytes moved at once, one field or several: ", text, re.M))
    assert (n, moved) == (4224, 81)


@pytest.mark.parametrize("build, table", [("steam-1.21", "steam_table"), ("gog-1.21", "gog_table")])
def test_the_fields_of_an_exe(build, table, request):
    """The committed fields, what the pointers among them lead to (pointers.json, roadmap 3.14) and the calls through the
    tables of the objects they reach (arguments.json's slot_calls and slot_params, 3.11) are what the generator reads from
    the exe; so are the engine's interfaces and the members that hold one (engine.json, 3.19 and 3.20), which the same walks reach,
    and the functions' parameters and results that are records of the database (3.21)."""
    from sdkgen import births, categories, enginedoc, getters, pointed, recordparams, references
    from sdkgen.arguments import classdef_tables, read_slots
    from sdkgen.bindings import BindingReader
    from sdkgen.census import Census
    from sdkgen.inner import tables_of
    from sdkgen.luahelpers import HelperReader
    r = BindingReader(request.getfixturevalue(table))
    data = {}
    for name in ("classes", "arguments", "bindings", "pointers", "schemas", "savedwork", "database"):
        with open(os.path.join(ROOT, "data", build, name + ".json"), encoding="utf-8") as f:
            data[name] = json.load(f)
    classes, methods = data["classes"]["classes"], data["arguments"]["functions"]["functions"]
    engines = []

    def meets(walks):
        engines.append(enginedoc.know(r, FlowGraph(r), walks))
        return engines[0].known.walks
    takes = getters.record_types(data["schemas"]["types"])
    finds = categories.read(r, data["database"]["categories"], takes)
    assert json.loads(json.dumps(categories.rows(finds))) == data["database"]["read_as"]
    got = fields.places_of(r, FlowGraph(r), HelperReader(r).stack.raises, classes, methods, tables_of(Census(r.pe, classdef_tables(classes))),
                           {**getters.returns(data["schemas"]["types"]), **finds.gives}, takes,
                           births.allocators(data["arguments"]["members"]["filled"], r.pe, r._block), meets, finds.looks,
                           recordparams.tells(data["arguments"]["bindings"], data["bindings"]["bindings"], classes, data["database"]["categories"]))
    assert got["beyond"] == {}, "no new object is used past the length asked for"
    pointers, also = pointed.read(got, fields.functions_of(classes, methods), references.tables_in(data["savedwork"]["references"]))
    found, want = fields.read(got, classes, also), _committed(build)                # here, as the catalog has it: what follows walks more functions, which it counts
    rest = ("functions", "cut", "past", "in_place", "spilled")
    assert {k: found[k] for k in rest} == {k: want[k] for k in rest}
    assert json.loads(json.dumps(found["classes"])) == want["classes"]
    names = ("references", "lists", "objects", "classes")
    assert {k: json.loads(json.dumps(pointers[k])) for k in names} == {k: data["pointers"][k] for k in names}
    those = {*fields.functions_of(classes, methods), *(int(f["function"], 16) for f in (*data["arguments"]["functions"]["statics"], *data["arguments"]["said"]["functions"]))}
    read = recordparams.read(got["inner"].reach.walks, those, takes, int(data["arguments"]["properties"]["machinery"]["lookup"], 16))
    assert recordparams.rows(read, finds.gives) == data["arguments"]["records"]
    slots = json.loads(json.dumps(read_slots(r, classes, got["through"], pointed.leads_of(pointers, got["known"].owner))))
    assert slots["slot_calls"] == data["arguments"]["slot_calls"]
    assert slots["slot_params"] == data["arguments"]["slot_params"]
    with open(os.path.join(ROOT, "data", build, "engine.json"), encoding="utf-8") as f:
        whole = json.load(f)
    doc = json.loads(json.dumps(enginedoc.read(r, FlowGraph(r), engines[0], enginedoc.members_of(got, engines[0].known), got["through"])))
    assert doc == {k: v for k, v in whole.items() if k in doc} and {"root", "objects", "globals", "members", "control"} <= set(doc)
