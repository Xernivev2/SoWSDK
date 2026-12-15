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
    assert "is not lua:Class.Member" in e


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
