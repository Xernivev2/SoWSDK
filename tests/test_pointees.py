# SPDX-License-Identifier: MIT
"""What a member points to (sdkgen/pointees.py, roadmap 3.4): the fields Lua accessors reach
through a member, named and declared in a view. Made-up rows first (no exe needed), then the data
both builds give and the headers.

Root (0x20, polymorphic) <- Mid (0x40) <- Leaf (0x60); Mid is abstract.
"""

import json
import os
import re

from sdkgen import pointees
from sdkgen.emit_cpp import class_header
from sdkgen.facts import Layout, Member, check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLASSES = {
    "Root": {"name": "Root", "parent": None, "children": ["Mid"], "size": 0x20, "abstract": False},
    "Mid": {"name": "Mid", "parent": "Root", "children": ["Leaf"], "size": 0x40, "abstract": True},
    "Leaf": {"name": "Leaf", "parent": "Mid", "children": [], "size": 0x60, "abstract": False},
}
POLY = {"Root": True}
PTR = {"0x48": ["ptr", "r:i64"]}


def b(cls, member, m="0x48", f="0x20", calls=(), args=1, results=1, self_class=None, fields=None):
    """A bindings.json row whose whole effect on self is reading m and the field [m + f]."""
    return {"class": cls, "member": member, "self_class": self_class or cls,
            "fields": fields if fields is not None else {m: ["ptr", "r:i64"]}, "paths": [[m, f]],
            "calls": list(calls), "vslots": [], "lua_args": args, "lua_results": results}


def getter(cls, member, m="0x48", f="0x20", width=4, conv=(), c_type=None, pushed=None):
    """An arguments.json row pushing the field [m + f] (or `pushed`), beside a constant default."""
    fld = {"kind": "path", "owner": "self", "member": m, "offset": f}
    value = pushed or {"from": "field", "field": fld, "width": width, "conv": list(conv)}
    return {"class": cls, "member": member,
            "results": [{"position": 1, "pushes": [{"value": value}, {"value": {"from": "constant", "value": 0}}]}],
            "fields": [{"field": fld, "register": "mem", "width": width, "conv": list(conv), "c_type": c_type}]}


def setter(cls, member, m="0x48", f="0x30", width=1, c_type="bool", arg=2):
    """An arguments.json row storing Lua argument `arg` at [m + f]."""
    return {"class": cls, "member": member, "results": [],
            "flows": [{"site": "0x1", "target": {"kind": "path", "owner": "self", "member": m, "offset": f},
                       "rcx": None, "params": [{"position": 0, "arg": arg, "via": "mov", "c_type": c_type,
                                                "width": width, "conv": [], "through": []}]}]}


def _names(found, key=("Leaf", 0x48)):
    return {int(e["offset"], 16): (e["name"], e["type"]) for e in found.get(key, {}).values()}


def test_getters_and_setters_name_fields_through_a_member():
    """A getter whose whole effect is reading the member and one field through it names that field
    as it pushes it: a float, a pointer by its uses, an integer by its width, a flag byte's truth;
    a setter storing its Lua argument there names it by the argument's fetch (a bool)."""
    binds = [b("Leaf", "GetSpeed", f="0x20"), b("Leaf", "GetTarget", f="0x38"), b("Leaf", "GetCount", f="0x3c"),
             b("Leaf", "IsReady", f="0x34"), b("Leaf", "SetArmed", f="0x30", args=2, results=0)]
    rows = [getter("Leaf", "GetSpeed", f="0x20", width=4, c_type="float"),
            getter("Leaf", "GetTarget", f="0x38", width=8, c_type="void*"),
            getter("Leaf", "GetCount", f="0x3c", width=4, c_type=None, conv=["i2f"]),
            getter("Leaf", "IsReady", f="0x34", width=1, conv=["setne"]),
            setter("Leaf", "SetArmed", f="0x30", width=1, c_type="bool")]
    found, refused = pointees.fields(CLASSES, binds, rows, [], POLY)
    assert _names(found) == {0x20: ("m_fSpeed", "float"), 0x30: ("m_bArmed", "uint8"),
                             0x34: ("m_bIsReady", "uint8"), 0x38: ("m_pTarget", "ptr"), 0x3C: ("m_nCount", "int32")}
    assert refused == []
    armed = found[("Leaf", 0x48)][0x30]
    assert (armed["proof"], armed["evidence"]) == (
        ["lua:Leaf.SetArmed"], "Lua Leaf:SetArmed: it stores its argument here and nothing else through the member.")


def test_what_names_no_field_through_a_member():
    """A getter that calls a function, pushes another value, pushes a wider field's truth or a bit
    of a field, takes an argument, or reads before the object's start; a setter storing something
    other than its argument, or a value made from it; two names for one field, or one name for two
    fields of one object: none names a field."""
    binds = [b("Leaf", "GetBusy", f="0x20", calls=["0x9"]),
             b("Leaf", "GetOther", f="0x24"), b("Leaf", "GetLinked", f="0x28"), b("Leaf", "GetBit", f="0x2c"),
             b("Leaf", "GetSized", f="0x30", args=2),
             b("Leaf", "SetDefault", f="0x34", args=2, results=0),
             b("Leaf", "GetHeat", f="0x38"), b("Leaf", "GetWarmth", f="0x38"),
             b("Leaf", "GetLoad", m="0x28", f="0x10", fields={"0x28": ["ptr", "r:i64"]}),
             b("Mid", "GetLoad", m="0x28", f="0x18", fields={"0x28": ["ptr", "r:i64"]}, self_class="Mid"),
             b("Leaf", "GetBack", f="-0x8"), b("Leaf", "SetSquare", f="0x3c", args=2, results=0)]
    rows = [getter("Leaf", "GetBusy", f="0x20", c_type="float"),
            getter("Leaf", "GetOther", f="0x24", pushed={"from": "argument", "arg": 2, "conv": []}),
            getter("Leaf", "GetLinked", f="0x28", width=8, conv=["setne"]),
            getter("Leaf", "GetBit", f="0x2c", conv=["shr 0x1b", "and 0x1", "zext"]),
            getter("Leaf", "GetSized", f="0x30", c_type="float"),
            setter("Leaf", "SetDefault", f="0x34", arg=None),
            getter("Leaf", "GetHeat", f="0x38", c_type="float"), getter("Leaf", "GetWarmth", f="0x38", c_type="float"),
            getter("Leaf", "GetLoad", m="0x28", f="0x10", width=4), getter("Mid", "GetLoad", m="0x28", f="0x18", width=4),
            getter("Leaf", "GetBack", f="-0x8", width=8, c_type="void*"),
            dict(setter("Leaf", "SetSquare", f="0x3c", width=4, c_type="float"))]
    rows[-1]["flows"][0]["params"][0]["conv"] = ["mulss itself"]
    found, refused = pointees.fields(CLASSES, binds, rows, [], POLY)
    assert found == {}
    assert refused == [
        "Leaf:GetOther +0x48 -> +0x24: it pushes something other than the field",
        "Leaf:GetLinked +0x48 -> +0x28: no single type",
        "Leaf:GetBit +0x48 -> +0x2c: it pushes the field through shr 0x1b, and 0x1, zext",
        "Leaf:GetSized: 2 argument(s) and 1 result(s); a getter has 1 and 1",
        "Leaf:SetDefault +0x48 -> +0x34: what it stores there is not its Lua argument",
        "Leaf:GetBack +0x48 -> -0x8: before the start of what the member points to",
        "Leaf:SetSquare +0x48 -> +0x3c: it stores a value made from its argument (mulss itself)",
        "Leaf +0x48 -> +0x38: ['m_fHeat', 'm_fWarmth'] / ['float'] disagree",
        "Mid +0x28 -> +0x10: m_nLoad names 2 fields",
        "Mid +0x28 -> +0x18: m_nLoad names 2 fields"]
    # a negative offset is no field a view can hold, nor one it notes
    assert pointees.touched(CLASSES, [b("Leaf", "GetBack", f="-0x8")], POLY) == {}


def test_a_methods_path_through_a_member_names_its_field():
    """Roadmap 3.6's returned paths with two offsets: the getter's method returns a field of what
    the member points to (CCharacter::GetHealth's [[this + 0x26A8] + 0x42C]); a wider field's truth
    names nothing."""
    fns = [{"name": "Leaf::GetHeat", "method": "GetHeat", "function": "0x500", "ret": "int32",
            "evidence": ["Leaf:GetHeat"], "path": {"offsets": ["0x48", "0x50"], "kind": "f32", "truth": False,
                                                    "conv": "cvttss2si"}},
           {"name": "Leaf::GetLinked", "method": "GetLinked", "function": "0x510", "ret": "bool",
            "evidence": ["Leaf:GetLinked"], "path": {"offsets": ["0x48", "0x58"], "kind": "i64", "truth": True,
                                                      "conv": None}}]
    binds = [b("Leaf", "GetHeat", f="0x50", calls=["0x500"]), b("Leaf", "GetLinked", f="0x58", calls=["0x510"])]
    found, refused = pointees.fields(CLASSES, binds, [], fns, POLY)
    assert _names(found) == {0x50: ("m_fHeat", "float")}
    assert found[("Leaf", 0x48)][0x50]["evidence"] == "Lua Leaf:GetHeat: the value its method 0x500 returns is this field."
    assert refused == ["Leaf::GetLinked +0x48 -> +0x58: its method returns whether a i64 field is nonzero, "
                       "which is no flag byte"]


def test_a_setters_method_storing_through_a_member_names_its_field():
    """A setter whose method stores its Lua argument through the member (CCharacter's
    SetCanGainMenaceXP: the byte at [[this + 0x26A8] + 0x4A6]) names that field, of the C type the
    binding fetches the argument as, a float where the method stores one (movss) whatever that;
    a method storing it in a field of self too names the field it stores through the member (its
    paths, one per object: WorldCameraController::SetAllowHints)."""
    def setter(method, params, offsets, kind, function):
        return {"name": f"Leaf::{method}", "method": method, "function": function, "ret": None, "params": params,
                "evidence": [f"Leaf:{method}"], "stored": {"2": [{"offsets": offsets, "kind": kind}]}}
    fns = [setter("SetMenace", [["bool", "bMenace"]], ["0x48", "0x4a6"], "i8", "0x600"),
           setter("SetHeat", [["uint32", "nHeat"]], ["0x48", "0x50"], "f32", "0x610"),
           setter("SetOwn", [["bool", "bOwn"]], ["0x4c"], "i8", "0x620"),
           dict(setter("SetHinted", [["bool", "bHinted"]], ["0x44"], "i8", "0x630"),
                stored={"2": [{"offsets": ["0x44"], "kind": "i8"}, {"offsets": ["0x48", "0x2b"], "kind": "i8"}]})]
    binds = [b("Leaf", "SetMenace", f="0x4a6", calls=["0x600"], args=2, results=0),
             b("Leaf", "SetHeat", f="0x50", calls=["0x610"], args=2, results=0),
             b("Leaf", "SetOwn", f="0x4c", calls=["0x620"], args=2, results=0),
             b("Leaf", "SetHinted", f="0x44", calls=["0x630"], args=2, results=0)]
    rows = [{"class": "Leaf", "member": "SetMenace", "args": {"2": {"status": "flows", "fetch": {"c_type": "bool"}}}},
            {"class": "Leaf", "member": "SetHinted", "args": {"2": {"status": "flows", "fetch": {"c_type": "bool"}}}},
            {"class": "Leaf", "member": "SetHeat", "args": {"2": {"status": "flows", "fetch": {"c_type": "int32"}}}}]
    found, refused = pointees.fields(CLASSES, binds, rows, fns, POLY)
    assert _names(found) == {0x4A6: ("m_bMenace", "uint8"), 0x50: ("m_fHeat", "float"), 0x2B: ("m_bHinted", "uint8")}
    assert found[("Leaf", 0x48)][0x4A6]["evidence"] == \
        "Lua Leaf:SetMenace: its method 0x600 stores its argument in this field."
    assert refused == []


def _layout():
    return Layout({n: {"parent": c["parent"], "size": c["size"]} for n, c in CLASSES.items()}, POLY)


def test_a_view_hangs_from_its_member():
    """The view is named after the member (m_pCombat: CombatView); a member no one named is declared
    m_pUnk<offset>, checked as any derived member is; a member that is no pointer has no view."""
    binds = [b("Leaf", "GetSpeed", f="0x20")]
    found, _ = pointees.fields(CLASSES, binds, [getter("Leaf", "GetSpeed", f="0x20", c_type="float")], [], POLY)
    combat = Member(cls="Leaf", offset=0x48, name="m_pCombat", type="ptr", cpp_type="void*", count=None, size=8,
                    align=8, status="MEASURED", evidence="x")
    got, refused = pointees.views(found, {"Leaf": [combat]}, {("Leaf", 0x48): {0x20: {"Leaf:GetSpeed"}, 0x24: {"Leaf:X"}}})
    v = got["Leaf"][0x48]
    assert (v["name"], v["member"], [(f.offset, f.name, f.cpp_type) for f in v["fields"]], v["touched"], refused) == \
        ("CombatView", "m_pCombat", [(0x20, "m_fSpeed", "float")], {0x20: ["Leaf:GetSpeed"], 0x24: ["Leaf:X"]}, [])
    doc = pointees.unnamed_members(found, {})
    index = {"Leaf.GetSpeed": {"self_class": "Leaf", "offsets": [0x48]}}
    members, errors = check(doc, _layout(), index, derived=True)
    assert errors == [] and [(m.name, m.offset, m.type) for m in members["Leaf"]] == [("m_pUnk0048", 0x48, "ptr")]
    assert pointees.views(found, members)[0]["Leaf"][0x48]["name"] == "Unk0048View"
    assert pointees.unnamed_members(found, {"Leaf": [combat]}) == {"classes": {}}
    count = Member(cls="Leaf", offset=0x48, name="m_nCount", type="uint64", cpp_type="uint64", count=None, size=8,
                   align=8, status="MEASURED", evidence="x")
    assert pointees.views(found, {"Leaf": [count]}) == ({}, ["Leaf +0x48: m_nCount is no published pointer there"])
    assert [pointees.view_name(n) for n in ("m_pCombat", "m_hThing", "m_p")] == ["CombatView", None, None]
    # two fields that overlap: the later one is refused
    wide = {("Leaf", 0x48): {0x20: {"offset": "0x20", "name": "m_pFirst", "type": "ptr", "status": "MEASURED",
                                    "proof": ["lua:Leaf.GetFirst"], "evidence": "e"},
                             0x24: {"offset": "0x24", "name": "m_fSecond", "type": "float", "status": "MEASURED",
                                    "proof": ["lua:Leaf.GetSecond"], "evidence": "e"}}}
    got, refused = pointees.views(wide, {"Leaf": [combat]})
    assert ([f.name for f in got["Leaf"][0x48]["fields"]], refused) == (
        ["m_pFirst"], ["Leaf.m_pCombat +0x24 m_fSecond: misaligned or overlapping"])


def test_a_view_is_declared_in_its_class():
    """The class declares the view where the member is: a struct with the fields at their offsets,
    padding, every other offset reached through the member as a comment, no way to make or copy
    one; the member points to it, and each field's offset is asserted."""
    combat = Member(cls="Leaf", offset=0x48, name="m_pCombat", type="ptr", cpp_type="void*", count=None, size=8,
                    align=8, status="MEASURED", evidence="its evidence")
    health = Member(cls="Leaf::CombatView", offset=0x42C, name="m_fHealth", type="float", cpp_type="float",
                    count=None, size=4, align=4, status="MEASURED", evidence="Lua Leaf:GetHealth: why.", derived=True)
    view = {"name": "CombatView", "member": "m_pCombat", "fields": [health],
            "touched": {0x42C: ["Leaf:GetHealth"], 0x4A0: ["Leaf:IsAlive"], 0x50: ["Leaf:AddScar"]}}
    leaf, mid = (dict(CLASSES[n], flags=1, unknown30=8) for n in ("Leaf", "Mid"))
    text = class_header(leaf, mid, range(0), None, [combat], {}, {}, {}, views={0x48: view})
    body = text[text.index("struct CombatView"):text.index("CombatView* m_pCombat;")]
    assert [x.strip() for x in body.splitlines()] == [
        "struct CombatView : ObjectView {", "// +0x50: Lua Leaf:AddScar",
        "uint8 _pad_0000[0x42C];", "float m_fHealth;                         // +0x42C  derived",
        "//     Lua Leaf:GetHealth: why.", "// +0x4A0: Lua Leaf:IsAlive", "};", ""]
    assert "    CombatView* m_pCombat;                       // +0x48  MEASURED" in text
    assert 'static_assert(offsetof(Leaf::CombatView, m_fHealth) == 0x42C, "Leaf::CombatView::m_fHealth");' in text
    plain = class_header(leaf, mid, range(0), None, [combat], {}, {}, {})
    assert "CombatView" not in plain and "void* m_pCombat;" in plain


# -- the data both builds give ----------------------------------------------------------------
def _data(build):
    def load(name):
        with open(os.path.join(ROOT, "data", build, name), encoding="utf-8") as f:
            return json.load(f)
    classes = {c["name"]: c for c in load("classes.json")["classes"]}
    poly = {n: c["parent"] is None for n, c in classes.items()}
    arg = load("arguments.json")
    return pointees.fields(classes, load("bindings.json")["bindings"], arg["bindings"],
                           arg["functions"]["functions"], poly)


def test_the_fields_the_data_names_through_members():
    """Measured 2026-12-18, alike on both builds: CCharacter's m_pCombat (+0x26A8) holds health, its
    maximum and its fraction (the floats its getters' methods return), the dead flag IsDead's method
    returns by branches, the flag SetCanGainMenaceXP's method stores and the XP level; NPC's +0x2CE8,
    which NPC's constructor fills with an object of 0xFF8 bytes, holds four record pointers its
    getters push or its setter stores, a flag IsDispatched's method returns and two flags its
    setters store; Quest's +0x210, QuestRelay's +0x140 (an object whose fields are a quest's) and
    DynamicObjectGroup's +0x188 hold the records their getters' methods return and their setters'
    methods store. Measured 2026-12-19 (roadmap 3.6, a setter's stores one per object): what
    WorldCameraController's +0x120 points to holds the truths of the bools SetEnabled and
    SetAllowHints also store in fields of self, and what NavMarker's +0x180 points to the record
    SetQuestRecord also stores at +0x208; with a register a callee leaves kept across its call,
    NPC's +0x2CE8 holds four more fields its setters' methods store and +0x2CF0 the perception
    override SetPerceptionOverride's method stores at its +0xA8. NPC::IsInfighting returns whether
    an 8-byte field there is nonzero: no flag byte."""
    got = [_data(b) for b in ("steam-1.21", "gog-1.21")]

    def neutral(x):                      # the evidence names each build's own method addresses
        return ({k: {f: (e["name"], e["type"], e["proof"]) for f, e in v.items()} for k, v in x[0].items()}, x[1])
    assert neutral(got[0]) == neutral(got[1])
    found, refused = got[0]
    assert {k: _names(found, k) for k in found} == {
        ("CCharacter", 0x26A8): {0x428: ("m_fHealthMax", "float"), 0x42C: ("m_fHealth", "float"),
                                 0x430: ("m_fHealthPct", "float"), 0x4A0: ("m_bIsDead", "uint8"),
                                 0x4A6: ("m_bCanGainMenaceXP", "uint8"), 0x568: ("m_nXPLevel", "int32")},
        ("DynamicObjectGroup", 0x188): {0x180: ("m_pStateRecord", "ptr")},
        ("NavMarker", 0x180): {0x2C8: ("m_pQuestRecord", "ptr")},
        ("WorldCameraController", 0x120): {0x2A: ("m_bEnabled", "uint8"), 0x2B: ("m_bAllowHints", "uint8")},
        ("NPC", 0x2CE8): {0x110: ("m_pFAStage", "ptr"), 0x788: ("m_pRemovalPolicy", "ptr"),
                          0x7A8: ("m_pDisptachConfig", "ptr"), 0x878: ("m_pSpawnSet", "ptr"),
                          0x921: ("m_bIsDispatched", "uint8"), 0x922: ("m_bDispatchedOnBrandActivation", "uint8"),
                          0xBD2: ("m_bInvestigateDeadBodies", "uint8"), 0xBD8: ("m_pQuestAssociation", "ptr"),
                          0xCBC: ("m_bRouteSuspension", "uint8"), 0xCBD: ("m_bCanGiveUpOnPlayer", "uint8"),
                          0xFF0: ("m_bPathfindingVIP", "uint8")},
        ("NPC", 0x2CF0): {0xA8: ("m_pPerceptionOverride", "ptr")},
        ("Quest", 0x210): {0x48: ("m_pSimEventRecord", "ptr"), 0x70: ("m_pSimEventUnlockSubjectTrait", "ptr")},
        ("QuestRelay", 0x140): {0x258: ("m_pQuestRecord", "ptr"), 0x260: ("m_pQuestOverride", "ptr"),
                                0x268: ("m_pAreaRecord", "ptr"), 0x288: ("m_pFailureReason", "ptr"),
                                0x290: ("m_pDistanceFailureReason", "ptr"),
                                0x298: ("m_pPlayerDeathFailureReason", "ptr"), 0x468: ("m_pNavMarkerTarget", "ptr"),
                                0x489: ("m_bAllowWarchiefReplay", "uint8"), 0x48F: ("m_bCanAwardPower", "uint8"),
                                0x490: ("m_bCanAwardItems", "uint8"), 0x491: ("m_bClearSimEventOnCleanup", "uint8")}}
    assert refused == ["NPC::IsInfighting +0x2ce8 -> +0xa60: its method returns whether a i64 field is nonzero, "
                       "which is no flag byte"]
    with open(os.path.join(ROOT, "data", "steam-1.21", "bindings.json"), encoding="utf-8") as f:
        binds = json.load(f)["bindings"]
    with open(os.path.join(ROOT, "data", "steam-1.21", "classes.json"), encoding="utf-8") as f:
        classes = {c["name"]: c for c in json.load(f)["classes"]}
    seen = pointees.touched(classes, binds, {n: c["parent"] is None for n, c in classes.items()})
    assert {"CCharacter:IsAlive", "CCharacter:IsDead"} <= seen[("CCharacter", 0x26A8)][0x4A0]
    assert "CCharacter:GetHealth" in seen[("CCharacter", 0x26A8)][0x42C]


def test_a_setters_method_adds_its_proof_to_a_member():
    """Quest's m_pNavMarkerTarget (+0x468) is named by SetNavMarkerTarget alone: its binding only
    calls the method that stores its argument there, and the check counts what a binding's method
    reaches (facts.add_method_reach); WorldCameraController's +0x138 keeps IsEnabled's name, and
    SetEnabled's method, which stores there, adds its proof (roadmap 3.6: one subject)."""
    with open(os.path.join(ROOT, "data", "steam-1.21", "derived.md"), encoding="utf-8") as f:
        text = f.read()
    assert "| Quest | 0x468 | m_pNavMarkerTarget | ptr:BaseClass | lua:Quest.SetNavMarkerTarget |" in text
    assert "| WorldCameraController | 0x138 | m_bIsEnabled | uint8 | lua:WorldCameraController.IsEnabled, " \
           "lua:WorldCameraController.SetEnabled |" in text


def test_the_headers_declare_the_views():
    """CCharacter's m_pCombat points to its view, whose health lands at +0x42C, and which 65 other members share
    (roadmap 3.14, 3.18); NPC declares the pointer at +0x2CE8 no one has named, and its view, saying the view's accessors
    reach it (NPC's constructor also fills it: fills.py would declare it, without that); QuestRelay's +0x140, which
    only this rule finds, leads to a Quest."""
    def read(name, folder="classes"):
        with open(os.path.join(ROOT, "include", "sow", folder, f"{name}.hpp"), encoding="utf-8") as f:
            return f.read()
    character, npc, relay, combat = read("CCharacter"), read("NPC"), read("QuestRelay"), read("CCharacterCombatView", "views")
    assert "    using CombatView = CCharacterCombatView;\n" in character and '#include "sow/views/CCharacterCombatView.hpp"\n' in character
    assert "    CCharacterCombatView* m_pCombat;             // +0x26A8  MEASURED" in character
    assert 'static_assert(offsetof(CCharacterCombatView, m_fHealth) == 0x42C, "CCharacterCombatView::m_fHealth");' in combat
    assert "// What 66 members point to (roadmap 3.14):\n" in combat and "SpiderObject::m_refUnk08C0" in combat and "CCharacter::m_pCombat" in combat
    assert "    Unk2CE8View* m_pUnk2CE8;                     // +0x2CE8  derived" in npc
    assert ": a pointer they read and reach the fields of its view through." in \
        npc[npc.index("Unk2CE8View* m_pUnk2CE8;"):].split("\n", 2)[1]
    assert re.search(r"^    Reference<Quest> m_refUnk0120; +// \+0x120  a reference: .*; what it leads to, at its \+0x20: ", relay, re.M)
    assert 'static_assert(offsetof(NPC::Unk2CE8View, m_bPathfindingVIP) == 0xFF0, ' \
           '"NPC::Unk2CE8View::m_bPathfindingVIP");' in npc
