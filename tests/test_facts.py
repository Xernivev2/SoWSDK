# SPDX-License-Identifier: MIT
"""The curated-member checks, on a small made-up hierarchy (no exe needed).

Root (0x20, has a table) <- Mid (0x40) <- Leaf (0x60)
"""

import pytest

from sdkgen.facts import Layout, check

LAYOUT = Layout({"Root": {"parent": None, "size": 0x20},
                 "Mid": {"parent": "Root", "size": 0x40},
                 "Leaf": {"parent": "Mid", "size": 0x60}},
                {"Root": True})


def one(cls, **m):
    base = {"offset": "0x28", "name": "m_x", "type": "float", "status": "MEASURED", "evidence": "read live"}
    base.update(m)
    return {"classes": {cls: {"members": [base]}}}


def errors_of(raw):
    return check(raw, LAYOUT)[1]


def test_valid_member_passes():
    members, errors = check(one("Mid"), LAYOUT)
    assert errors == []
    assert [(m.name, m.offset, m.published) for m in members["Mid"]] == [("m_x", 0x28, True)]


def test_member_past_the_class_belongs_to_a_subclass():
    (e,) = errors_of(one("Mid", offset="0x50"))
    assert "past Mid's end 0x40" in e and "subclass" in e


def test_member_below_the_class_belongs_to_an_ancestor():
    (e,) = errors_of(one("Mid", offset="0x10"))
    assert "belongs to Root" in e


def test_offset_zero_of_a_root_is_the_table_pointer():
    (e,) = errors_of(one("Root", offset="0x0", type="ptr"))
    assert "vtable pointer" in e


def test_member_straddling_the_end():
    (e,) = errors_of(one("Mid", offset="0x3C", type="double"))
    assert "runs past Mid's end" in e


def test_misaligned_member():
    (e,) = errors_of(one("Mid", offset="0x22"))
    assert "not 4-byte aligned" in e


def test_overlap():
    raw = {"classes": {"Mid": {"members": [
        {"offset": "0x28", "name": "m_a", "type": "uint64", "status": "MEASURED", "evidence": "e"},
        {"offset": "0x2C", "name": "m_b", "type": "float", "status": "MEASURED", "evidence": "e"}]}}}
    (e,) = errors_of(raw)
    assert "overlaps m_b" in e


@pytest.mark.parametrize("typ, msg", [("vec3", "unknown type"), ("ptr:Nope", "not a known class"),
                                      ("float:Mid", "only ptr takes a target"), ("float[0]", ">= 1")])
def test_bad_types(typ, msg):
    (e,) = errors_of(one("Mid", type=typ))
    assert msg in e


def test_pointer_to_a_known_class():
    members, errors = check(one("Mid", offset="0x28", type="ptr:Leaf"), LAYOUT)
    assert errors == [] and members["Mid"][0].cpp_type == "Leaf*"


def test_lead_is_kept_but_not_published():
    members, errors = check(one("Mid", status="LEAD"), LAYOUT)
    assert errors == [] and members["Mid"][0].published is False


@pytest.mark.parametrize("field, value, msg", [("status", "PROVEN", "is not one of"),
                                               ("evidence", " ", "has no evidence"),
                                               ("name", "2bad", "bad member name")])
def test_bad_fields(field, value, msg):
    (e,) = errors_of(one("Mid", **{field: value}))
    assert msg in e


def test_unknown_class():
    (e,) = errors_of(one("Nope"))
    assert "no such class" in e


def test_lithtech_vector_type():
    members, errors = check(one("Mid", offset="0x24", type="LTVector"), LAYOUT)
    assert errors == [] and (members["Mid"][0].size, members["Mid"][0].cpp_type) == (12, "LTVector")


# -- proofs: lua:Class.Member, checked against the binding index -------------
INDEX = {"Leaf.GetX": {"self_class": "Leaf", "offsets": {0x28}},
         "Root.GetY": {"self_class": "Root", "offsets": {0x28}},
         "Leaf.Other": {"self_class": "Leaf", "offsets": {0x30}},
         "Engine.Static": {"self_class": None, "offsets": set()}}


def proved(proof, index=INDEX, **kw):
    return check(one("Mid", proof=[proof], **kw), LAYOUT, index)[1]


def test_proof_from_a_subclass_binding_holds():
    assert proved("lua:Leaf.GetX") == []


def test_proof_needs_a_self_of_the_class_or_below():
    (e,) = proved("lua:Root.GetY")
    assert "not Mid or a subclass" in e


def test_proof_must_touch_the_member():
    (e,) = proved("lua:Leaf.Other")
    assert "never touches [0x28, 0x2c)" in e


def test_a_proof_reaches_what_its_method_returns_or_stores():
    """Roadmap 3.6: a binding also touches, on self, the first offset of what its named method
    returns or stores a parameter at (arguments.json's functions); Leaf:Other's method stores its
    argument at +0x28 and at +0x10 of what its +0x40 points to and writes the one field +0x48 (of a
    value made from its third), Leaf:GetZ's returns [[this + 0x40] + 8]: the member at +0x40."""
    from sdkgen.facts import add_method_reach
    index = {k: dict(v) for k, v in INDEX.items()}
    index["Leaf.GetZ"] = {"self_class": "Leaf", "offsets": set()}
    fns = [{"evidence": ["Leaf:Other"], "stored": {"2": [{"offsets": ["0x28"], "kind": "i32"},
                                                         {"offsets": ["0x40", "0x10"], "kind": "i32"}]},
            "written": {"3": {"offsets": ["0x48"], "kind": "i8"}}},
           {"evidence": ["Leaf:GetZ"], "path": {"offsets": ["0x40", "0x8"], "kind": "i64", "truth": False,
                                                 "conv": None}}]
    assert add_method_reach(index, fns) is index
    assert (index["Leaf.Other"]["offsets"], index["Leaf.GetZ"]["offsets"]) == ({0x28, 0x30, 0x40, 0x48}, {0x40})
    assert proved("lua:Leaf.Other", index) == [] and proved("lua:Leaf.Other") != []


def test_proof_must_exist():
    (e,) = proved("lua:Leaf.Nope")
    assert "no such Lua binding" in e


def test_proof_of_a_static_method_fails():
    (e,) = proved("lua:Engine.Static")
    assert "not an object" in e


def test_proof_cannot_pass_unchecked():
    (e,) = proved("lua:Leaf.GetX", index=None)
    assert "cannot be checked" in e


def test_malformed_proof():
    (e,) = proved("Leaf.GetX")
    assert "is not lua:Class.Member, prop:Class.Property or text:Class.Member" in e


def test_real_facts_file_is_clean():
    """facts/members.json, proofs included, against the committed Steam catalog."""
    import json
    import os
    from sdkgen import derive
    from sdkgen.emit_cpp import plan_slots
    from sdkgen.facts import binding_index, load
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cat_path = os.path.join(root, "data", "steam-1.21", "classes.json")
    if not os.path.isfile(cat_path):
        pytest.skip("no Steam catalog yet")
    with open(cat_path, encoding="utf-8") as f:
        cat = json.load(f)
    with open(os.path.join(root, "data", "steam-1.21", "bindings.json"), encoding="utf-8") as f:
        binds = json.load(f)["bindings"]
    classes = {c["name"]: c for c in cat["classes"]}
    totals = {c["name"]: c["vtable"]["slot_count"] for c in cat["classes"]}
    totals.update({k: v for k, v in derive.abstract_floors(classes, binds).items() if totals.get(k) is None})
    plan = plan_slots(classes, [c["name"] for c in cat["classes"]], totals)
    layout = Layout({n: {"parent": c["parent"], "size": c["size"]} for n, c in classes.items()},
                    {n: len(plan[n]) > 0 for n in classes if classes[n]["parent"] is None})
    index = binding_index(binds)
    members, errors = check(load(os.path.join(root, "facts", "members.json")), layout, index)
    assert errors == []
    assert {m.name for m in members["CCharacter"]} == {"m_pInventory", "m_pCombat"}
    # the rule the ownership check exists for: +0x2CE8 is NPC's, not CCharacter's
    moved = {"classes": {"CCharacter": {"members": [
        {"offset": "0x2CE8", "name": "m_pPlanner", "type": "ptr", "status": "MEASURED", "evidence": "e"}]}}}
    (e,) = check(moved, layout, index)[1]
    assert "past CCharacter's end 0x2c60" in e
    # and a real proof that does not hold: GetHealth never touches the position
    wrong = {"classes": {"BaseClass": {"members": [
        {"offset": "0xAC", "name": "m_vPos", "type": "LTVector", "status": "MEASURED",
         "evidence": "e", "proof": ["lua:CCharacter.GetHealth"]}]}}}
    (e,) = check(wrong, layout, index)[1]
    assert "never touches [0xac, 0xb8)" in e


# -- slot names confirmed in game (facts/slots.json, roadmap 1.6) ------------------------------------
SLOT_CLASSES = {"Root": {"parent": None, "children": ["Mid"]}, "Mid": {"parent": "Root", "children": ["Leaf"]},
                "Leaf": {"parent": "Mid", "children": []}}
PLAN = {"Root": range(0, 4), "Mid": range(4, 6), "Leaf": range(6, 8)}
PROVED = {("Root", 2): {"name": "SetVisible", "evidence": ["Root:SetVisible"]}}


def slots(cls, **e):
    base = {"slot": "0x5", "name": "Think", "status": "IN-GAME CONFIRMED", "evidence": "hooked it: runs each frame",
            "by": "a modder"}
    base.update(e)
    return {"classes": {cls: {"slots": [base]}}}


def test_a_confirmed_slot_name_is_checked_and_kept():
    from sdkgen.facts import check_slots
    got, errors = check_slots(slots("Mid"), SLOT_CLASSES, PLAN, PROVED)
    assert errors == [] and got == {("Mid", 5): {"name": "Think", "status": "IN-GAME CONFIRMED",
                                                 "evidence": "hooked it: runs each frame", "by": "a modder"}}
    lead, errors = check_slots(slots("Mid", status="LEAD"), SLOT_CLASSES, PLAN, PROVED)
    assert errors == [] and lead[("Mid", 5)]["status"] == "LEAD"
    agree, errors = check_slots(slots("Root", slot="0x2", name="SetVisible"), SLOT_CLASSES, PLAN, PROVED)
    assert errors == [] and agree[("Root", 2)]["name"] == "SetVisible"   # the binding's name, confirmed too


@pytest.mark.parametrize("raw, msg", [
    (slots("Nope"), "Nope: no such class"),
    (slots("Leaf", slot="0x5"), "slot 0x5 is not first declared on Leaf but on Mid"),
    (slots("Mid", slot="0x9"), "slot 0x9 is not first declared on Mid: no class on its line declares it"),
    (slots("Mid", name="Unk_005"), "bad slot name 'Unk_005'"),
    (slots("Mid", name="9lives"), "bad slot name '9lives'"),
    (slots("Mid", status="SURE"), "status 'SURE' is not one of"),
    (slots("Mid", evidence=" "), "Think has no evidence"),
    (slots("Root", slot="0x2", name="Show"), "Lua Root:SetVisible proves slot 0x2 is SetVisible, not Show"),
    (slots("Mid", name="SetVisible"), "SetVisible already names another slot on Mid's line"),
    (slots("Mid", name="Leaf"), "Leaf is a class name on Mid's line"),
])
def test_a_slot_name_that_does_not_hold_is_refused(raw, msg):
    from sdkgen.facts import check_slots
    got, errors = check_slots(raw, SLOT_CLASSES, PLAN, PROVED)
    assert got == {} and len(errors) == 1 and msg in errors[0], errors


def test_two_confirmed_names_on_one_line_must_differ():
    from sdkgen.facts import check_slots
    raw = {"classes": {"Mid": {"slots": [dict(slots("Mid")["classes"]["Mid"]["slots"][0])]},
                       "Leaf": {"slots": [dict(slots("Mid")["classes"]["Mid"]["slots"][0], slot="0x6")]}}}
    got, errors = check_slots(raw, SLOT_CLASSES, PLAN, PROVED)
    assert len(got) == 1 and len(errors) == 1 and "Think already names another slot on" in errors[0]   # any error stops the build


def test_a_confirmed_name_is_declared_and_a_lead_is_a_comment():
    """The header declares a confirmed name with its own marker and evidence; a LEAD stays a
    comment beside the unknown slot."""
    from sdkgen.emit_cpp import class_header
    mid = {"name": "Mid", "size": 0x40, "abstract": False, "flags": 0, "vtable": {"status": "resolved"}}
    root = {"name": "Root", "size": 0x20}
    text = class_header(mid, root, range(4, 6), 6, [], {5: {"name": "Think", "status": "IN-GAME CONFIRMED",
                                                           "evidence": "hooked it", "by": "a modder"}},
                        {}, {}, notes={4: {"name": "Tick", "status": "LEAD", "evidence": "looks like it"}})
    assert "    SOW_CONFIRMED_NAME virtual void Think();  // slot 0x5, IN-GAME CONFIRMED (a modder): hooked it" \
        in text.splitlines()
    assert "    SOW_UNKNOWN_SLOT virtual void Unk_004();  // LEAD: Tick - looks like it" in text.splitlines()
