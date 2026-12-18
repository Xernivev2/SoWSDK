# SPDX-License-Identifier: MIT
"""Naming rules derived from bindings, on a small made-up hierarchy (no exe needed).

Root (0x20, polymorphic) <- Mid (0x40) <- Leaf (0x60); Mid is abstract.
"""

from sdkgen import derive
from sdkgen.emit_cpp import plan_slots

CLASSES = {
    "Root": {"name": "Root", "parent": None, "children": ["Mid"], "size": 0x20, "abstract": False},
    "Mid": {"name": "Mid", "parent": "Root", "children": ["Leaf"], "size": 0x40, "abstract": True},
    "Leaf": {"name": "Leaf", "parent": "Mid", "children": [], "size": 0x60, "abstract": False},
}
POLY = {"Root": True}


def b(cls, member, self_class=None, fields=None, vslots=(), calls=(), paths=(), args=1, results=1):
    return {"class": cls, "member": member, "self_class": self_class or cls,
            "fields": fields or {}, "vslots": list(vslots), "calls": list(calls),
            "paths": list(paths), "lua_args": args, "lua_results": results}


def test_getter_and_setter_name_one_field():
    doc, refused = derive.accessor_members(CLASSES, [
        b("Leaf", "GetSpeed", fields={"0x48": ["r:f32"]}),
        b("Leaf", "SetSpeed", fields={"0x48": ["w:f32"]}, args=2, results=0)], POLY)
    (m,) = doc["classes"]["Leaf"]["members"]
    assert (m["name"], m["offset"], m["type"]) == ("m_fSpeed", "0x48", "float")
    assert m["proof"] == ["lua:Leaf.GetSpeed", "lua:Leaf.SetSpeed"] and refused == []


def test_field_goes_to_the_class_that_owns_it():
    doc, _ = derive.accessor_members(CLASSES, [b("Leaf", "GetFlags", fields={"0x28": ["r:i32"]})], POLY)
    assert list(doc["classes"]) == ["Mid"]          # 0x28 lies in Mid's bytes [0x20, 0x40)


def test_getter_with_an_argument_is_not_an_accessor():
    doc, refused = derive.accessor_members(CLASSES, [
        b("Leaf", "GetThing", fields={"0x48": ["r:i64"]}, args=2)], POLY)
    assert doc["classes"] == {} and "a getter has 1 and 1" in refused[0]


def test_a_getter_that_writes_is_refused():
    doc, refused = derive.accessor_members(CLASSES, [b("Leaf", "GetX", fields={"0x48": ["w:i32"]})], POLY)
    assert doc["classes"] == {} and "not a getter's access" in refused[0]


def test_two_names_for_one_field_name_neither():
    doc, refused = derive.accessor_members(CLASSES, [
        b("Leaf", "GetCount", fields={"0x48": ["r:i32"]}),
        b("Leaf", "GetSpawnCount", fields={"0x48": ["r:i32"]})], POLY)
    assert doc["classes"] == {} and "disagree" in refused[0]


def test_one_name_for_two_fields_names_neither():
    doc, refused = derive.accessor_members(CLASSES, [
        b("Leaf", "GetValue", fields={"0x48": ["r:i32"]}),
        b("Leaf", "SetValue", fields={"0x4C": ["w:i32"]}, args=2, results=0)], POLY)
    assert doc["classes"] == {} and "names 2 offsets" in refused[0]


def test_script_only_class_is_not_an_object():
    doc, _ = derive.accessor_members(CLASSES, [
        b("Engine", "IsObjectOfType", self_class="Leaf", fields={"0x48": ["r:i64"]})], POLY)
    assert doc["classes"] == {}


def test_more_than_the_field_is_not_an_accessor():
    for extra in ({"vslots": [3]}, {"calls": ["0x1000"]}, {"paths": [["0x48", "0x10"]]}):
        doc, _ = derive.accessor_members(CLASSES, [b("Leaf", "GetX", fields={"0x48": ["r:i64"]}, **extra)], POLY)
        assert doc["classes"] == {}, extra


def test_flag_bytes_keep_b_prefix_but_stay_uint8():
    doc, _ = derive.accessor_members(CLASSES, [b("Leaf", "GetIsReady", fields={"0x48": ["r:i8"]})], POLY)
    (m,) = doc["classes"]["Leaf"]["members"]
    assert (m["name"], m["type"]) == ("m_bIsReady", "uint8")


def _plan(totals):
    return plan_slots(CLASSES, ["Root", "Mid", "Leaf"], totals)


def test_abstract_floor_moves_slots_onto_the_abstract_class():
    binds = [b("Mid", "Poke", vslots=[6])]
    floors = derive.abstract_floors(CLASSES, binds)
    assert floors == {"Mid": 7}
    plan = _plan({"Root": 4, "Mid": 7, "Leaf": 9})
    assert (plan["Root"], plan["Mid"], plan["Leaf"]) == (range(0, 4), range(4, 7), range(7, 9))


def test_thin_virtual_names_its_slot():
    plan = _plan({"Root": 4, "Mid": None, "Leaf": 9})
    named, conflicts = derive.slot_names(CLASSES, plan, [b("Leaf", "Jump", vslots=[5], args=1, results=0)])
    assert named == {("Leaf", 5): {"name": "Jump", "evidence": ["Leaf:Jump"]}} and conflicts == []


def test_a_name_is_used_once_per_inheritance_line():
    """A second Jump() in a subclass would OVERRIDE the first, not add a slot."""
    plan = _plan({"Root": 4, "Mid": None, "Leaf": 9})
    named, conflicts = derive.slot_names(CLASSES, plan, [
        b("Root", "Jump", vslots=[2]), b("Leaf", "Jump", vslots=[6])])
    assert list(named) == [("Root", 2)]
    assert "already names another slot" in conflicts[0]


def test_two_names_for_one_slot_name_neither():
    plan = _plan({"Root": 4, "Mid": None, "Leaf": 9})
    named, conflicts = derive.slot_names(CLASSES, plan, [
        b("Leaf", "Jump", vslots=[5]), b("Leaf", "Hop", vslots=[5])])
    assert named == {} and "Hop, Jump" in conflicts[0]


def test_a_slot_call_with_field_work_names_nothing():
    plan = _plan({"Root": 4, "Mid": None, "Leaf": 9})
    named, _ = derive.slot_names(CLASSES, plan, [b("Leaf", "Jump", vslots=[5], fields={"0x48": ["r:i8"]})])
    assert named == {}


def test_a_table_stored_inside_this_is_a_table_pointer_member():
    """Roadmap 3.1: each place a class's methods store a table at is a table pointer, declared on
    the class that owns those bytes (a base's part is stored by its descendants' methods too),
    the tables pooled; a second table (one no code stores at [x + 0]) says so; an offset no class
    on the line owns is refused."""
    def row(cls, off, *tables):
        return {"class": cls, "offset": off, "status": "MEASURED", "tables": list(tables)}
    obj = {"table": "0x3300", "kind": "unnamed", "slots": 1}
    base = {"table": "0x3310", "kind": "unnamed", "slots": 2}
    second = {"table": "0x3400", "kind": "second", "slots": 3}
    doc, refused = derive.table_members(CLASSES, [
        row("Leaf", "0x28", obj), row("Mid", "0x28", base), row("Leaf", "0x48", second),
        row("Leaf", "0x60", obj)], POLY)
    got = {c: [(m["offset"], m["name"], m["type"], m["status"], m["note"]) for m in v["members"]]
           for c, v in doc["classes"].items()}
    assert got == {"Mid": [("0x28", "m_pTable0028", "ptr", "MEASURED", "the table of an object built in place here")],
                   "Leaf": [("0x48", "m_pTable0048", "ptr", "MEASURED", "the class's second table (a second base's part)")]}
    assert doc["classes"]["Mid"]["members"][0]["evidence"] == \
        "The methods of Leaf, Mid store 0x3300 (unnamed, 1 slot), 0x3310 (unnamed, 2 slots) here."
    assert refused == ["Leaf+0x60: no class on its line owns the offset"]


def test_an_accessor_through_a_leaf_method_names_its_field():
    """Roadmap 3.6: a getter whose one call on self is a leaf method reading that field (or a setter
    whose leaf stores its argument there) names the field; a call that is no leaf, or a leaf on
    another field, names nothing."""
    def leafy(member, off, calls, leaf, kind="r", args=1, results=1):
        x = b("Leaf", member, fields={off: [f"{kind}:i8"]}, calls=calls, args=args, results=results)
        if leaf:
            x["leaf"] = leaf
        return x
    doc, _ = derive.accessor_members(CLASSES, [
        leafy("GetReady", "0x48", ["0x10"], {"0x10": "r:0x48"}),
        leafy("SetArmed", "0x50", ["0x20"], {"0x20": "w:0x50"}, kind="w", args=2, results=0),
        leafy("GetBusy", "0x58", ["0x30"], None),
        leafy("GetLoaded", "0x5c", ["0x40"], {"0x40": "r:0x50"})], POLY)
    got = [(m["name"], m["offset"], m["evidence"]) for m in doc["classes"]["Leaf"]["members"]]
    assert got == [("m_nReady", "0x48", "Lua Leaf:GetReady: this field is the method's only effect on self "
                                        "(through the leaf method 0x10)."),
                   ("m_nArmed", "0x50", "Lua Leaf:SetArmed: this field is the method's only effect on self "
                                        "(through the leaf method 0x20).")]


def _fn(cls, method, offsets, kind, truth=False, ret=None, evidence=None):
    return {"name": f"{cls}::{method}", "class": cls, "method": method, "function": "0x500", "ret": ret,
            "evidence": evidence or [f"{cls}:{method}"],
            "path": {"offsets": offsets, "kind": kind, "truth": truth, "conv": None}}


def test_a_getter_names_the_field_its_method_returns():
    """Roadmap 3.6: a getter whose method returns one field of self (retpaths) names it, whatever
    else the binding touches (here a call, which the binding rule refuses): a float, a flag byte's
    truth (kept uint8, as the binding rule does), a pointer the method returns as an object. A
    path through a member names nothing yet; a setter, or a getter with an argument, names nothing."""
    binds = [b("Leaf", "GetSpeed", fields={"0x48": ["r:f32"], "0x50": ["r:i64"]}, calls=["0x9"]),
             b("Leaf", "IsReady", fields={"0x4c": ["r:i8"]}, calls=["0x9"]),
             b("Leaf", "GetOwner", fields={"0x58": ["r:i64"]}, calls=["0x9"]),
             b("Leaf", "GetHealth", fields={"0x50": ["ptr", "r:i64"]}, calls=["0x9"]),
             b("Leaf", "GetSize", fields={"0x5c": ["r:i32"]}, calls=["0x9"], args=2)]
    fns = [_fn("Leaf", "GetSpeed", ["0x48"], "f32"), _fn("Leaf", "IsReady", ["0x4c"], "i8", truth=True),
           _fn("Leaf", "GetOwner", ["0x58"], "i64", ret="BaseClass*"), _fn("Leaf", "GetHealth", ["0x50", "0x42c"], "f32"),
           _fn("Leaf", "SetSpeed", ["0x48"], "f32"), _fn("Leaf", "GetSize", ["0x5c"], "i32")]
    doc, refused = derive.accessor_members(CLASSES, binds, POLY, fns)
    got = {m["name"]: (m["offset"], m["type"]) for m in doc["classes"]["Leaf"]["members"]}
    assert got == {"m_fSpeed": ("0x48", "float"), "m_bIsReady": ("0x4C", "uint8"), "m_pOwner": ("0x58", "ptr")}
    speed = next(m for m in doc["classes"]["Leaf"]["members"] if m["name"] == "m_fSpeed")
    assert speed["evidence"] == ("Lua Leaf:GetSpeed: the value its method 0x500 returns is this field, read in the "
                                 "method's code (a constant default aside).")
    assert "Leaf:GetSize: 2 argument(s) and 1 result(s); a getter has 1 and 1" in refused
    doc2, _ = derive.accessor_members(CLASSES, binds, POLY)                      # without the methods' paths
    assert "Leaf" not in doc2["classes"]


def test_the_truth_of_a_wider_field_names_nothing():
    """Roadmap 3.6: a getter whose method returns whether a field wider than a byte is nonzero
    (AIStimulusEmitterPersistent::GetEnabled returns [this + 0x140] != 0, a pointer tested for null)
    names nothing: that is not the field's value, and only a byte's truth is a flag, as the leaf rule
    has it. A flag byte's truth still names its byte."""
    binds = [b("Leaf", "GetArmed", fields={"0x50": ["r:i64"]}, calls=["0x9"]),
             b("Leaf", "GetBusy", fields={"0x58": ["r:i32"]}, calls=["0x9"]),
             b("Leaf", "GetReady", fields={"0x5c": ["r:i8"]}, calls=["0x9"])]
    fns = [_fn("Leaf", "GetArmed", ["0x50"], "i64", truth=True, ret="bool"),
           _fn("Leaf", "GetBusy", ["0x58"], "s32", truth=True, ret="bool"),
           _fn("Leaf", "GetReady", ["0x5c"], "z8", truth=True, ret="bool")]
    doc, refused = derive.accessor_members(CLASSES, binds, POLY, fns)
    assert [(m["name"], m["offset"], m["type"]) for m in doc["classes"]["Leaf"]["members"]] == \
        [("m_nReady", "0x5C", "uint8")]
    assert [x for x in refused if "nonzero" in x] == [
        "Leaf::GetArmed +0x50: its method returns whether a i64 field is nonzero, which is no flag byte",
        "Leaf::GetBusy +0x58: its method returns whether a s32 field is nonzero, which is no flag byte"]
