# SPDX-License-Identifier: MIT
"""Fields named by the setting that fills them (sdkgen/setnames.py on what objwalk.py follows, roadmap 3.15 step 2):
the walk on small hand-assembled functions, the rules on made-up fields, and what the committed builds give."""

import collections
import json
import os
import re
import struct
import types

import pytest

from sdkgen import fields, objwalk, setnames
from sdkgen.facts import Member, parse_type
from sdkgen.flowgraph import FlowGraph
from sdkgen.insns import Decoder
from sdkgen.objwalk import ObjWalks, Reach
from test_startup import BASE, CONST, DATA, image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RET = "C3"
IN, OUT = ["53", "56", "4883EC28", "488BD9", "488BF2"], ["4883C428", "5E", "5B", RET]     # rbx = the object, rsi = the record
GET = {"speed": ["F30F1001", RET], "turn": ["F30F104104", RET], "on": ["8A01", RET], "count": ["8B01", RET], "link": ["488B01", RET]}
SETTINGS = {"speed": ("A.Speed", "xmm0", 4), "turn": ("A.Turn", "xmm0", 4), "on": ("A.On", "rax", 1), "count": ("A.Count", "rax", 4), "link": ("A.Link", "rax", 8)}


PUTS = {"puts": ["895108", "F30F11510C", "44884910", "4C894118", RET]}         # [+8] = edx, [+0xC] = xmm2, [+0x10] = r9b, [+0x18] = r8


def get(name):
    """rax or xmm0 = the setting of the record in rsi."""
    return ["488BCE", ("E8", name)]


def made(functions, **parts):
    """(what the readers read an exe through, over the functions, {name: rva})."""
    pe, sym = image(functions, **parts)
    ends = sorted(sym.values())[1:] + [pe.sections[0].rva + pe.sections[0].vsize]
    pe._fn_begin, pe._fn_end = sorted(sym.values()), ends
    md = Decoder()

    def block(at):
        out = []
        for i in md.disasm(pe.read(at, 0x200), BASE + at):
            out.append(i)
            if i.mnemonic in ("ret", "int3") or i.mnemonic.startswith("j"):
                break
        return out
    return types.SimpleNamespace(pe=pe, _block=block, entries=set(sym.values()), sites={}, md=md), sym


def walks(functions, **parts):
    """(ObjWalks over the functions, {name: rva})."""
    reader, sym = made({**GET, **functions}, **parts)
    return ObjWalks(reader, FlowGraph(reader), settings={sym[n]: s for n, s in SETTINGS.items()}), sym


def sets(body, name="main", **parts):
    """{offset: what the function `name` and all it calls put there} of its first parameter's object."""
    w, sym = walks(body if isinstance(body, dict) else {"main": IN + body + OUT}, **parts)
    got = Reach(w, lambda c, _g: c).read(sym[name], "C", lambda _c: 0x100)
    return {p[0]: {(u, n) for u, n in uses if u.startswith(objwalk.SET)} for (_c, p), uses in got.places.items() if len(p) == 1}


# -- the walk ----------------------------------------------------------------------------------------
def test_a_setting_is_followed_to_where_it_is_stored():
    """A float from xmm0, a bool, an int, whole or its low byte, an address; half of an address, and a bool
    stored as four bytes, are something else."""
    assert sets([*get("speed"), "F30F114308", *get("on"), "88430C", *get("count"), "894310", "884314", *get("link"), "48894318",
                 "894320", *get("on"), "0FB6C8", "894B24"]) == {
        8: {("set A.Speed", 4)}, 0xC: {("set A.On", 1)}, 0x10: {("set A.Count", 4)}, 0x14: {("set A.Count", 1)},
        0x18: {("set A.Link", 8)}, 0x20: {("set", 4)}, 0x24: {("set", 4)}}


def test_a_setting_kept_across_a_call():
    """In the frame, by a float's move or an integer's, and in a register the call leaves; not once something is made
    of it."""
    assert sets([*get("speed"), "F30F11442420", *get("on"), "F30F104C2420", "F30F114B28"])[0x28] == {("set A.Speed", 4)}
    assert sets([*get("count"), "89442420", *get("speed"), "8B442420", "894310"])[0x10] == {("set A.Count", 4)}
    assert sets({**PUTS, "main": IN + [*get("speed"), "0F28F0", *get("on"), "0F28D6", "488BCB", ("E8", "puts")] + OUT})[0xC] == {("set A.Speed", 4)}
    assert sets([*get("speed"), "F30F58C0", "F30F11432C"])[0x2C] == {("set", 4)}
    assert sets([*get("count"), "83C801", "894310"])[0x10] == {("set", 4)}


def test_constants_are_no_other_value():
    """A number in the code or the image's read-only data, zeros, all ones, an address in the image: nothing is said of
    them. A number the game may change, a count and a value no one knows are something else."""
    number = struct.pack("<f", 2.5)
    assert sets(["C7433005000000", "33C0", "894334", ("F30F1005", CONST), "F30F114338", "834B40FF", "83634400", ("488D05", CONST),
                 "48894350", "0F57C0", "0F114360", "488D7B70", "33C0", "AB"], const=number) == {
        k: set() for k in (0x30, 0x34, 0x38, 0x40, 0x44, 0x50, 0x60, 0x70)}
    assert sets([("F30F1005", DATA), "F30F11433C", "FF4348", "488D7B74", "8B06", "AB"], data=number) == {
        0x3C: {("set", 4)}, 0x48: {("set", 4)}, 0x74: {("set", 4)}}


def test_a_setting_or_its_default():
    """Where a path without a record brings a constant, the field is the setting's; where it brings another setting's
    value, no one's."""
    def either(other):
        n = sum((len(x[0]) + 8) // 2 if isinstance(x, tuple) else len(x) // 2 for x in other)
        return ["4885F6", "740A", *get("speed"), f"EB{n:02X}", *other, "F30F114308"]
    assert sets(either([("F30F1005", CONST)]), const=bytes(4))[8] == {("set A.Speed", 4)}
    assert sets(either(["0F57C0"]))[8] == {("set A.Speed", 4)}
    assert sets(either([("F30F1005", DATA)]))[8] == {("set", 4)}
    assert sets(either(get("turn")))[8] == {("set", 4)}


def test_a_setting_handed_to_a_call():
    """What a callee stores of its own parameters is what each caller hands it, through a function between them and in
    an object that lies in another too; without a caller that says so it is something else."""
    hand = [*get("speed"), "0F28D0", *get("link"), "4C8BC0", *get("on"), "448BC8", *get("count"), "8BD0"]
    want = {8: {("set A.Count", 4)}, 0xC: {("set A.Speed", 4)}, 0x10: {("set A.On", 1)}, 0x18: {("set A.Link", 8)}}
    assert sets({**PUTS, "main": IN + hand + ["488BCB", ("E8", "puts")] + OUT}) == want
    assert sets({**PUTS, "thin": [("E9", "puts")], "main": IN + hand + ["488BCB", ("E8", "thin")] + OUT}) == want
    assert sets({**PUTS, "main": IN + hand + ["488D4B40", ("E8", "puts")] + OUT}) == {k + 0x40: v for k, v in want.items()}
    assert sets(PUTS, "puts") == {8: {("set", 4)}, 0xC: {("set", 4)}, 0x10: {("set", 1)}, 0x18: {("set", 8)}}
    both = sets({**PUTS, "main": IN + hand + ["488BCB", ("E8", "puts"), *get("on"), "8BD0", "488BCB", ("E8", "puts")] + OUT})
    assert both[8] == {("set A.Count", 4), ("set", 4)}


def test_a_setting_of_eight_bytes_is_an_address():
    """A record's, a text's or a curve's, stored whole: the place is a pointer though nothing reads through it. Eight bytes
    of no known origin may be two fields', and a use that speaks against an address is heard."""
    def decided(*uses):
        return fields.decide({8: {(u, w): (1, 2) for u, w in uses}})[8]
    assert decided(("store", 8), ("clear", 8), ("set A.Link", 8)) == {"width": 8, "kind": "pointer", "signed": None}
    assert decided(("store", 8), ("clear", 8), ("set", 8))["moved"] == 8 == decided(("store", 8))["moved"]
    assert "why" in decided(("store", 8), ("set A.Link", 8), ("float", 4))
    r = {**row(8, ("store", 8), ("set A.Link", 8)), "kind": "pointer", "width": 8}
    assert fields.proof(r, r["uses"]) == ("address", "0x101") and fields.proof({**r, "kind": None}, r["uses"]) == ("store", "0x100")


def test_the_settings_prove_no_width_or_type():
    """But for an address they stand beside the uses fields.py decides a field by, and change none; what else is stored is
    told only over a place some setting fills."""
    uses = {8: {("float", 4): (1, 2), ("set A.Speed", 4): (1, 2)}, 0x10: {("load", 4): (1, 3), ("store", 4): (1, 4), ("set", 4): (1, 4)},
            0x20: {("store", 4): (1, 5), ("load", 2): (1, 5), ("set A.Count", 4): (1, 5)}}
    plain = {off: {k: v for k, v in u.items() if not k[0].startswith("set")} for off, u in uses.items()}
    assert fields.decide(uses) == fields.decide(plain)
    rows = {r["offset"]: [u[0] for u in r["uses"]] for r in fields.to_json(uses)}
    assert rows == {"0x8": ["float", "set A.Speed"], "0x10": ["load", "store"], "0x20": ["load", "set A.Count", "store"]}
    uses[0xC] = {("block", 16): (1, 5), ("set", 16): (1, 5)}
    uses[0x18] = {("float", 4): (1, 6), ("set A.Speed", 4): (1, 6)}
    assert [r["offset"] for r in fields.to_json(uses) if ["set", 16, "0x1", "0x5"] in r["uses"]] == ["0xc"]


# -- the rule ----------------------------------------------------------------------------------------
def row(off, *uses, **more):
    return {"offset": f"{off:#x}", "uses": [[u, w, "0x1", f"{0x100 + k:#x}"] for k, (u, w) in enumerate(uses)], **more}


SCHEMAS = {"types": [
    {"path": "A", "name": "A", "settings": [
        {"name": "Speed", "type": "float"}, {"name": "Turn", "type": "float"}, {"name": "On", "type": "bool"}, {"name": "Count", "type": "int"}, {"name": "Value", "type": "int"},
        {"name": "Mode", "type": "enum", "enum": "EMode"}, {"name": "Slot", "type": "int", "enum": "ESlot"}, {"name": "Link", "type": "record", "to": "B"},
        {"name": "Title", "type": "string"}, {"name": "Fade", "type": "float curve"}, {"name": "Group", "group": "begin"}]},
    {"path": "B", "name": "B", "settings": [{"name": "Speed", "type": "float"}, {"name": "On", "type": "int"}, {"name": "Link", "type": "record", "to": "A"}]},
    {"path": "B", "name": "Bee", "settings": [{"name": "Count", "type": "int"}]},
    {"path": "B", "name": "Been", "settings": [{"name": "Count", "type": "float"}]}]}
ALL = setnames.declared({"steam": SCHEMAS})


def filled(*rows, other=None):
    return setnames.filled({"steam-1": list(rows), "gog-1": list(rows if other is None else other)}, ALL)


def test_the_settings_of_one_kind():
    assert ALL["A.Link"] == {"type": "record", "to": "B"} and "A.Group" not in ALL
    assert "B.Count" not in ALL, "two types of one path, whose settings of one name hold two kinds"


def test_a_field_one_setting_fills():
    """Settings of one name, of any types of record; not two names, not beside something else over any of its bytes, not
    where one build shows neither."""
    got = filled(row(8, ("set A.Speed", 4), ("set B.Speed", 4)))[8]
    assert got == {"settings": ["A.Speed", "B.Speed"], "name": "Speed", "type": "float", "width": 4, "at": {"steam-1": "0x100", "gog-1": "0x100"}}
    assert filled(row(8, ("set A.Link", 8), ("set B.Link", 8)))[8].get("to") is None, "two types of record"
    assert not filled(row(8, ("set A.Speed", 4), ("set A.Count", 4))) and not filled(row(8, ("set A.Speed", 4), ("set A.Turn", 4)))
    assert not filled(row(8, ("set A.On", 1), ("set B.On", 4))) and not filled(row(8, ("set A.Count", 4), ("set A.Count", 1)))
    assert not filled(row(8, ("set A.On", 1), ("set B.On", 1))), "a bool's and an int's"
    assert not filled(row(8, ("set B.Count", 4)))
    assert not filled(row(8, ("set A.Speed", 4), ("set", 4)))
    assert not filled(row(0, ("set", 16)), row(0xC, ("set A.Speed", 4))) and not filled(row(8, ("set A.Link", 8)), row(0xC, ("set", 4)))
    assert set(filled(row(0, ("set", 8)), row(8, ("set A.Speed", 4)), row(0xC, ("set", 4)))) == {8}
    assert not filled(row(8, ("set A.Speed", 4)), other=[])
    assert not filled(row(8, ("set A.Speed", 4)), other=[row(8, ("set A.Speed", 4), ("set", 4))])
    assert not filled(row(8, ("set A.Speed", 4)), other=[row(8, ("set A.Count", 4))])


def named(kind, width, setting, w=None, signed=None):
    """The (type, name) a setting gives a field of a kind and width, stored `w` bytes wide."""
    got = filled(row(8, (f"set A.{setting}", w or width)))[8]
    return setnames.member({"kind": kind, "width": width, "signed": signed}, got)


def test_the_name_and_the_type():
    """The setting's type, where the field's uses do not speak against it."""
    assert named("float", 4, "Speed") == named(None, 4, "Speed") == ("float", "m_fSpeed") and named("integer", 4, "Speed") is None
    assert named("flag", 1, "On") == named(None, 1, "On") == ("uint8", "m_bOn") and named("integer", 1, "On") is None
    assert named("integer", 4, "Count") == ("int32", "m_nCount") and named("float", 4, "Count") is None
    assert named("integer", 4, "Count", signed=False) == ("uint32", "m_nCount")
    assert named(None, 1, "Count") == ("uint8", "m_nCount") and named("integer", 2, "Count", signed=True) == ("int16", "m_nCount")
    assert named(None, 4, "Mode") == ("enum:EMode", "m_eMode") and named(None, 1, "Mode") == ("uint8", "m_nMode")
    assert named("integer", 4, "Slot") == ("enum:ESlot", "m_eSlot")
    assert named("pointer", 8, "Link") == named(None, 8, "Link") == ("ptr", "m_pLink")
    assert named("pointer", 8, "Title") == ("text", "m_szTitle") and named("pointer", 8, "Fade") == ("ptr", "m_pFade")
    assert named(None, 4, "Count", w=1) is None, "a field wider than what is stored in it"


def test_enum_and_text_members():
    assert parse_type("enum:EMode", ()) == ("EMode", None, 4, 4, None) and parse_type("text", ()) == ("const char*", None, 8, 8, None)
    with pytest.raises(ValueError, match="which enum"):
        parse_type("enum", ())


def test_which_fields_take_the_name():
    """One the setting alone fills in the object; `Value` is no name; each says what fills it."""
    def marked(*settings):
        rows = [row(8 * (k + 1), (f"set A.{s}", 4)) for k, s in enumerate(settings)]
        fs = {"C": {8 * (k + 1): {"kind": None, "width": 4, "signed": None, "uses": {}} for k in range(len(settings))}}
        got = setnames.mark(fs, {"steam-1": {"classes": {"C": rows}}, "gog-1": {"classes": {"C": rows}}}, {"steam-1": SCHEMAS})
        assert got == {"C": {off: r["filled"] for off, r in fs["C"].items()}}
        return [f.get("member") for f in got["C"].values()], fs["C"]
    assert marked("Speed", "Count")[0] == [("float", "m_fSpeed"), ("int32", "m_nCount")]
    assert marked("Speed", "Speed", "Count")[0] == [None, None, ("int32", "m_nCount")]
    assert marked("Value")[0] == [None]
    rows = marked("Speed")[1]
    typ, name, why = fields.declare(8, rows[8], set())
    assert (typ, name) == ("float", "m_fSpeed") and why.startswith("the setting A.Speed fills it, Steam 0x100, GOG 0x100; ")
    typ, name, why = fields.declare(8, rows[8], {"m_fSpeed"})
    assert (typ, name) == ("uint32", "m_Unk0008") and why.endswith("; the setting A.Speed fills it, Steam 0x100, GOG 0x100")


def test_what_is_said_of_it():
    assert setnames.said({**filled(row(8, ("set A.Speed", 4)))[8], "at": {"gog-1.21": "0x2", "steam-1.21": "0x1"}}).endswith(", Steam 0x1, GOG 0x2")
    assert setnames.said(filled(row(8, ("set A.Link", 8)))[8]) == "the setting A.Link fills it, a record of type B, Steam 0x100, GOG 0x100"
    assert setnames.said(filled(row(8, ("set A.Link", 8), ("set B.Link", 8)))[8]).startswith("the settings A.Link and B.Link fill it, a record, ")
    assert setnames.said(filled(row(8, ("set A.Slot", 4)))[8]).startswith("the setting A.Slot fills it, a value of ESlot, ")


def test_a_name_a_base_has_is_not_given_again():
    """Along the class's line, whether another rule named the base's or this one."""
    def filled_row(name):
        return {"kind": "float", "width": 4, "signed": None, "uses": {"steam-1": ("float", "0x1")},
                "filled": {**filled(row(8, ("set A.Speed", 4)))[8], "member": ("float", name)}}
    line = {"Root": ["Root"], "Mid": ["Mid", "Root"], "Other": ["Other"]}
    doc = fields.members_doc({"Mid": {0x40: filled_row("m_fSpeed"), 0x44: filled_row("m_fTurn")}, "Root": {8: filled_row("m_fSpeed")},
                              "Other": {8: filled_row("m_fSpeed")}}, lambda *_a: False, line.__getitem__, lambda c: {"m_fTurn"} if c == "Root" else set())
    assert {c: [m["name"] for m in d["members"]] for c, d in doc["classes"].items()} == {
        "Root": ["m_fSpeed"], "Mid": ["m_fUnk0040", "m_fUnk0044"], "Other": ["m_fSpeed"]}


def test_a_member_another_rule_names_says_so():
    """It keeps its name; the pair is the report's control."""
    def one(name, off, size, source=""):
        return Member("C", off, name, "float", "float", None, size, 4, "MEASURED", "Lua C:Get.", derived=True, source=source)
    found = {"C": {8: filled(row(8, ("set A.Speed", 4)))[8], 0x10: filled(row(8, ("set A.Count", 4)))[8], 0x20: filled(row(8, ("set A.Mode", 4)))[8]}}
    ms = [one("m_fSpeed", 8, 4), one("m_nLeft", 0x10, 4), one("m_fUnk0020", 0x20, 4, "fields"), one("m_n", 0x10, 8)]
    assert setnames.annotate(found, {"C": ms}) == [("C", "m_fSpeed", "A.Speed"), ("C", "m_nLeft", "A.Count")]
    assert ms[0].evidence == "Lua C:Get. The setting A.Speed fills it, Steam 0x100, GOG 0x100." and ms[2].evidence == "Lua C:Get."
    text = "\n".join(setnames.report(found, {}, setnames.annotate(found, {"C": ms[:2]})))
    assert "that a setting fills too (2, 1 of them by the same words)" in text and "| C | 0x8 | A.Speed | float |  |" in text


# -- the builds --------------------------------------------------------------------------------------
def _committed(build, name):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


def _header(*parts):
    with open(os.path.join(ROOT, "include", "sow", *parts), encoding="utf-8") as f:
        return f.read()


BUILDS = ("steam-1.21", "gog-1.21")


def test_the_committed_fields_the_settings_fill():
    """Both builds' functions put the same settings in the same places, but for what one build's compiler reads elsewhere;
    and the rule refuses what else is stored in a field: a prop's health begins as its setting and is counted down."""
    ds = {b: {n: _committed(b, n) for n in ("fields", "pointers", "schemas")} for b in BUILDS}
    settings = setnames.declared({b: d["schemas"] for b, d in ds.items()})
    cats = {f"[{c}]" for c in _committed(BUILDS[0], "database")["categories"]}

    def every(doc):
        return {(k, r["offset"], u, w) for k, rs in doc["classes"].items() for r in rs for u, w, *_at in r["uses"] if u.startswith("set ")}
    for name, count in (("fields", 337), ("pointers", 495)):
        a, b = (every(ds[x][name]) for x in BUILDS)
        assert a == b and len(a) == count
        assert {u[4:] for _k, _o, u, _w in a} <= {f"{t['path']}.{s['name']}" for t in ds[BUILDS[0]]["schemas"]["types"] for s in t["settings"]} | cats
    def of(cls):
        return setnames.filled({b: d["fields"]["classes"][cls] for b, d in ds.items()}, settings)
    assert of("CombatProjectile")[0x3AC]["settings"] == ["Inventory.RangedWeaponData.MaxTurnSpeed"]
    assert 0x518 not in of("CombatProp"), "its health"
    health = next(r for r in ds[BUILDS[0]]["fields"]["classes"]["CombatProp"] if r["offset"] == "0x518")
    assert {u for u, *_x in health["uses"]} >= {"set", "set Combat.Prop.Health"}


def test_the_names_in_the_headers():
    """A setting's name, its type and what fills it; an enum's own type (in an array's element), whose header is included wherever one is used."""
    text = _header("classes", "CombatProjectile.hpp")
    assert re.search(r"^    float m_fMaxTurnSpeed; +// \+0x3AC  the setting Inventory\.RangedWeaponData\.MaxTurnSpeed fills it, "
                     r"Steam 0x[0-9a-f]+, GOG 0x[0-9a-f]+; a float", text, re.M)
    assert re.search(r"^        ERagdollSequencePlaybackMethod m_ePlaybackMethod; ", _header("classes", "CCharacter.hpp"), re.M)
    enums = set(re.findall(r"^enum class (\w+)", _header("enums.hpp"), re.M))
    seen = 0
    for folder in ("classes", "views"):
        for n in os.listdir(os.path.join(ROOT, "include", "sow", folder)):
            text = _header(folder, n)
            used = enums & set(re.findall(r"^ +(\w+) m_e\w+;", text, re.M))
            assert ('#include "sow/enums.hpp"' in text) == bool(used), n
            seen += len(used)
    assert seen == 9


def test_every_name_a_setting_gives():
    """110 members of the classes and 140 fields of the views and of what arrays and lists hold; 7 and 203 more say what fills them and keep their offset's
    name, for the setting fills another field of the object too, or is a `Value`."""
    got = collections.Counter()
    for folder in ("classes", "views"):
        for n in os.listdir(os.path.join(ROOT, "include", "sow", folder)):
            view = folder == "views"
            for line in _header(folder, n).split("\n"):
                view = True if re.match("    struct .*(View|Entry)", line) else folder == "views" if line == "    };" else view
                m = re.match(r" +\S.* (m_\w+)(?:\[\d+\])?; +// \+0x[0-9A-F]+  (.*)", line)
                if m and re.search("the settings? .* fills? it, ", m[2]):
                    named = re.search("Unk[0-9A-F]{4}$", m[1]) is None
                    assert named == m[2].startswith("the setting"), line
                    got["view" if view else "class", named] += 1
    assert got == {("class", True): 110, ("view", True): 140, ("class", False): 7, ("view", False): 203}


def test_the_report_of_the_committed_builds():
    with open(os.path.join(ROOT, "data", "steam-1.21", "derived.md"), encoding="utf-8") as f:
        text = f.read()
    rows = text.split("## Fields a setting of the database fills (")[1].split("\n## ")[0]
    assert rows.startswith(f"{sum(l.startswith('| ') and '| 0x' in l for l in rows.splitlines())})")
    assert "| CombatProjectile | 0x3AC | Inventory.RangedWeaponData.MaxTurnSpeed | float | m_fMaxTurnSpeed |" in rows
    assert "a setting fills too (2, 2 of them by the same words)" in rows
