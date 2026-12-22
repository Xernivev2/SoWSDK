# SPDX-License-Identifier: MIT
"""The accessor rules beyond one getter or setter and one field (roadmap 3.6), on test_derive's made-up
hierarchy (no exe needed): Root (0x20) <- Mid (0x40, abstract) <- Leaf (0x60)."""

from sdkgen import derive
from sdkgen.facts import Layout, add_slot_reach, binding_index, check
from tests.test_derive import CLASSES, POLY, b

CLASSES3 = {**CLASSES, "Mid": {**CLASSES["Mid"], "children": ["Leaf", "Twin"]},
            "Twin": {"name": "Twin", "parent": "Mid", "children": [], "size": 0x60, "abstract": False}}


def named(doc):
    return {(c, m["offset"], m["name"], m["type"]) for c, x in doc["classes"].items() for m in x["members"]}


def pushes(off, conv=()):
    """An arguments.json row of a getter that pushes self's field at `off`."""
    return [{"position": 1, "pushes": [{"value": {"from": "field", "conv": list(conv),
                                                  "field": {"kind": "field", "owner": "self", "offset": off}}}]}]


def stores(off, arg=2, conv=(), c_type="void*", owner="self", through=()):
    """An arguments.json flow of a setter that stores Lua argument `arg` in self's field at `off`."""
    return {"target": {"kind": "field", "owner": owner, "offset": off},
            "params": [{"arg": arg, "conv": list(conv), "c_type": c_type, "through": list(through)}]}


def row(name, results=(), flows=()):
    cls, member = name.split(":")
    return {"class": cls, "member": member, "results": list(results), "flows": list(flows)}


def test_a_has_predicate_keeps_its_word():
    doc, _ = derive.accessor_members(CLASSES, [b("Leaf", "HasBrand", fields={"0x48": ["r:i8"]}),
                                               b("Leaf", "Hash", fields={"0x4C": ["r:i32"]})], POLY)
    assert named(doc) == {("Leaf", "0x48", "m_bHasBrand", "uint8")}


def test_the_fuller_of_two_names_of_one_field():
    """GetCount and GetSpawnCount push one field itself: the longer name says all the shorter does."""
    binds = [b("Leaf", "GetCount", fields={"0x48": ["r:i16"]}), b("Leaf", "GetSpawnCount", fields={"0x48": ["r:i16"]})]
    whole = [row("Leaf:GetCount", pushes("0x48", ["zext", "i2f"])), row("Leaf:GetSpawnCount", pushes("0x48", ["zext", "i2f"]))]
    doc, refused = derive.accessor_members(CLASSES, binds, POLY, rows=whole)
    assert named(doc) == {("Leaf", "0x48", "m_nSpawnCount", "uint16")} and refused == []
    tag = [b("Leaf", "SetAutoNodeTag", fields={"0x50": ["w:i64"]}, args=2, results=0),
           b("Leaf", "GetAutoNodeTagRecord", fields={"0x50": ["r:i64"]})]
    doc, _ = derive.accessor_members(CLASSES, tag, POLY, rows=[
        row("Leaf:SetAutoNodeTag", flows=[stores("0x50")]), row("Leaf:GetAutoNodeTagRecord", pushes("0x50"))])
    assert named(doc) == {("Leaf", "0x50", "m_nAutoNodeTagRecord", "uint64")}      # its first words, too


def test_two_names_that_say_different_things_name_neither():
    def names(first, second, rows=None):
        binds = [b("Leaf", first, fields={"0x48": ["r:i32"]}), b("Leaf", second, fields={"0x48": ["r:i32"]})]
        rows = rows or [row(f"Leaf:{first}", pushes("0x48")), row(f"Leaf:{second}", pushes("0x48"))]
        return named(derive.accessor_members(CLASSES, binds, POLY, rows=rows)[0])
    assert names("GetCount", "GetSpawnCount")
    assert not names("GetCount", "GetAccount")                          # its letters end alike, no word does
    assert not names("GetCount", "GetHeadAccount")
    assert not names("GetCount", "GetSpawnCountMax")                    # in the middle: a maximum is another thing
    assert not names("GetMinHealth", "GetMaxHealth")
    # one that converts the field (a percentage of it) speaks of another value
    scaled = [row("Leaf:GetHealth", pushes("0x48")), row("Leaf:GetHealthPct", pushes("0x48", ["i2f", "mulss 0.01"]))]
    assert not names("GetHealth", "GetHealthPct", scaled)
    assert not names("GetCount", "GetSpawnCount", [row("Leaf:GetCount", pushes("0x48"))])      # not known
    other = [row("Leaf:GetCount", pushes("0x4C")), row("Leaf:GetSpawnCount", pushes("0x48"))]
    assert not names("GetCount", "GetSpawnCount", other)
    # a setter that stores a value computed from its argument, or none of it
    for flow in (stores("0x48", conv=["f2i", "addss"]), stores("0x48", through=["0x1000"]), stores("0x4C")):
        binds = [b("Leaf", "SetCount", fields={"0x48": ["w:i32"]}, args=2, results=0),
                 b("Leaf", "GetSpawnCount", fields={"0x48": ["r:i32"]})]
        doc, _ = derive.accessor_members(CLASSES, binds, POLY, rows=[
            row("Leaf:SetCount", flows=[flow]), row("Leaf:GetSpawnCount", pushes("0x48"))])
        assert not named(doc), flow


def constant(member, off, value, **kw):
    return {**b("Leaf", member, fields={off: ["w:i32"]}, args=1, results=0, **kw),
            "constants": {off: value if isinstance(value, list) else [value]}}


def test_setters_of_a_constant_name_their_field_by_the_words_they_share():
    """AISpawnVolume::SetLayoutColumns stores 1 at +0x180 and SetLayoutRows 0: m_nLayout."""
    columns, rows = constant("SetLayoutColumns", "0x48", 1), constant("SetLayoutRows", "0x48", 0)
    doc, refused = derive.accessor_members(CLASSES, [columns, rows], POLY)
    assert named(doc) == {("Leaf", "0x48", "m_nLayout", "int32")} and refused == []
    (m,) = doc["classes"]["Leaf"]["members"]
    assert m["proof"] == ["lua:Leaf.SetLayoutColumns", "lua:Leaf.SetLayoutRows"]
    assert "Leaf:SetLayoutColumns (1), Leaf:SetLayoutRows (0)" in m["evidence"]

    def names(*binds):
        return named(derive.accessor_members(CLASSES, list(binds), POLY)[0])
    assert not names(columns)                                                       # one is no family
    assert not names(columns, constant("SetLayoutRows", "0x48", 1))                 # one value for both
    assert not names(columns, constant("SetLayoutRows", "0x48", [0, 1]))            # either of two
    assert not names(columns, constant("SetLayout", "0x48", 0))                     # the stem is a whole name
    assert not names(constant("SetLayoutColumns", "0x48", 1), constant("SetLaydown", "0x48", 0))   # half a word
    assert not names(columns, constant("SetLayoutRows", "0x48", 0, calls=["0x1000"]))
    assert not names(columns, constant("SetLayoutRows", "0x4C", 0))                 # another field
    assert not names(columns, constant("SetRows", "0x48", 0))                       # no word in common
    two = [constant("SetDirectionRightLeft", "0x48", 1), constant("SetDirectionLeftRight", "0x48", 0),
           constant("SetDirectionBackFront", "0x4C", 1), constant("SetDirectionFrontBack", "0x4C", 0)]
    doc, refused = derive.accessor_members(CLASSES, two, POLY)
    assert not named(doc) and "names 2 offsets" in refused[0]


def vector(offs=("0x44", "0x48", "0x4C"), args=(2, 3, 4), member="SetTargetOffset", c_type="float", conv=(), **kw):
    bind = b("Leaf", member, fields={o: ["w:f32"] for o in offs}, args=kw.pop("args_n", 4), results=0, **kw)
    return bind, row(f"Leaf:{member}", flows=[stores(o, a, conv, c_type) for o, a in zip(offs, args)])


def test_three_floats_stored_in_a_row_are_a_vector():
    """KeyFramer::SetTargetOffset(x, y, z) stores them at +0x294, +0x298 and +0x29C."""
    def names(bind, r):
        return named(derive.accessor_members(CLASSES, [bind], POLY, rows=[r])[0])
    assert names(*vector()) == {("Leaf", "0x44", "m_vTargetOffset", "LTVector")}
    assert not names(*vector(args=(2, 4, 3)))                                       # out of order
    assert not names(*vector(offs=("0x44", "0x48", "0x50")))                        # a gap
    assert not names(*vector(conv=["mulss 0.5"]))                                   # scaled
    assert not names(*vector(c_type="int32"))
    assert not names(*vector(calls=["0x1000"]))
    assert not names(*vector(member="GetTargetOffset"))
    assert not names(*vector(offs=("0x38", "0x3C", "0x40")))                        # over the end of Mid's bytes
    bind, r = vector()
    r["flows"].append(stores("0x50"))
    assert not names(bind, r)                                                       # an argument goes elsewhere too
    bind, r = vector()
    r["flows"].insert(0, stores("0x48", 2, (), "float"))                            # x at +0x48 on another path
    assert not names(bind, r)


def test_a_setter_that_stores_its_argument_and_clears_flags():
    """AISpawnerAmbientBase::SetPredicate stores its argument at +0x168 and zero in two flags."""
    def names(constants=None, flows=None, functions=None, kinds="w:i8", **kw):
        bind = {**b("Leaf", "SetPredicate", fields={"0x48": ["w:i64"], "0x50": [kinds]}, args=2, results=0, **kw),
                "constants": {"0x50": [0]} if constants is None else constants}
        flows = [stores("0x48")] if flows is None else flows
        return named(derive.accessor_members(CLASSES, [bind], POLY, functions, rows=[row("Leaf:SetPredicate", flows=flows)])[0])
    assert names() == {("Leaf", "0x48", "m_nPredicate", "uint64")}
    assert not names(constants={})                                                  # another value stored there
    assert not names(kinds="r:i8")                                                  # it reads the other
    assert not names(flows=[stores("0x48"), stores("0x50")])
    assert not names(flows=[stores("0x48", conv=["f2i"])])
    assert not names(flows=[stores("0x48", owner="arg")])
    assert not names(calls=["0x1000"])
    # another rule's name for the field stays, and the setter's proof is added to its own alone
    other = b("Leaf", "GetFilter", fields={"0x48": ["r:i64"]})
    bind = {**b("Leaf", "SetPredicate", fields={"0x48": ["w:i64"], "0x50": ["w:i8"]}, args=2, results=0),
            "constants": {"0x50": [0]}}
    doc, refused = derive.accessor_members(CLASSES, [other, bind], POLY, rows=[row("Leaf:SetPredicate", flows=[stores("0x48")])])
    assert named(doc) == {("Leaf", "0x48", "m_nFilter", "uint64")} and "from the other rules, stays" in refused[0]


# -- a virtual accessor's implementations (sdkgen/slotaccess.py) -----------------------------------------------

def at(off, kind="i8", truth=False):
    return {"offsets": [off], "kind": kind, "truth": truth, "conv": None}


def impl(function, *classes, **facts):
    return {"function": function, "classes": list(classes), **facts}


def virtual(name, kind, slot, *impls, c_type="bool"):
    return {"binding": name, "self_class": name.split(":")[0], "slot": slot, "kind": kind, "register": "rax",
            "c_type": c_type, "implementations": list(impls)}


def slots(*accessors, binds=(), classes=CLASSES3, **kw):
    doc, refused = derive.accessor_members(classes, list(binds), POLY, slot_accessors=list(accessors), **kw)
    return named(doc), refused, doc


GET = virtual("Root:GetVisible", "get", 3, impl("0x10", "Root", "Mid", path=at("0x18", truth=True)))
SET = virtual("Root:SetVisible", "set", 2, impl("0x20", "Root", "Mid", stored=[at("0x18")], into=[at("0x18")]))


def test_a_virtual_accessor_names_its_implementations_field():
    got, refused, doc = slots(GET, SET)
    assert got == {("Root", "0x18", "m_bVisible", "uint8")} and refused == []
    (m,) = doc["classes"]["Root"]["members"]
    assert m["proof"] == ["lua:Root.GetVisible", "lua:Root.SetVisible"]
    assert "Lua Root:GetVisible: calls slot 0x3 and does nothing else; its implementation 0x10 returns" in m["evidence"]
    # the field of a class below self: the class that holds the implementation owns it
    below = virtual("Root:SetArea", "set", 5, impl("0x30", "Leaf", written=at("0x48", "i64")), c_type="void*")
    assert slots(below)[0] == {("Leaf", "0x48", "m_nArea", "uint64")}
    # one function two lines hold, at a field each owns itself: whose it is is not known
    both = virtual("Root:SetArea", "set", 5, impl("0x30", "Leaf", "Twin", stored=[at("0x48", "i64")]), c_type="void*")
    assert slots(both)[0] == set()
    shared = virtual("Root:SetArea", "set", 5, impl("0x30", "Leaf", "Twin", stored=[at("0x28", "i64")]), c_type="void*")
    assert slots(shared)[0] == {("Mid", "0x28", "m_nArea", "uint64")}


def test_what_a_virtual_accessors_implementation_does_not_prove():
    wide = virtual("Root:GetVisible", "get", 3, impl("0x10", "Root", path=at("0x18", "i64", truth=True)))
    assert slots(wide)[0] == set()                                                  # whether a pointer is null
    deep = virtual("Root:GetArea", "get", 3, impl("0x10", "Root", path={**at("0x18"), "offsets": ["0x18", "0x8"]}))
    assert slots(deep)[0] == set()
    # a value made from a bool may be its opposite; one made from a handle is not read so
    assert slots(virtual("Root:SetHidden", "set", 4, impl("0x20", "Root", written=at("0x18"))))[0] == set()
    assert slots(virtual("Root:SetHidden", "set", 4, impl("0x20", "Root", stored=[at("0x18")])))[0]
    assert slots(virtual("Script:GetVisible", "get", 3, *GET["implementations"]))[0] == set()       # no object class
    assert slots(virtual("Root:GetVisible", "set", 3, *SET["implementations"]))[0] == set()


def test_a_virtual_accessors_field_two_setters_use_names_neither():
    """LightBase::SetHidden and SetVisible both store their bool at +0x121."""
    hidden = virtual("Root:SetHidden", "set", 4, impl("0x40", "Leaf", stored=[at("0x48")], into=[at("0x48")]))
    visible = virtual("Root:SetVisible", "set", 2, impl("0x50", "Leaf", into=[at("0x18"), at("0x48")]))
    assert slots(hidden)[0] == {("Leaf", "0x48", "m_bHidden", "uint8")}
    got, refused, _ = slots(hidden, visible)
    assert got == set() and "those of another setter put a value there (m_bnVisible)" in refused[0]
    other = virtual("Root:GetHidden", "get", 3, impl("0x10", "Root", path=at("0x18", truth=True)))
    got, refused, _ = slots(GET, other)
    assert got == set() and "disagree" in refused[0]


def test_a_virtual_accessors_subject_is_named_once_on_a_line():
    """CCharacter keeps a visible byte of its own, below GameBase's m_bVisible."""
    own = virtual("Root:GetVisible", "get", 3, impl("0x60", "Leaf", path=at("0x48", truth=True)),
                  *GET["implementations"])
    got, refused, _ = slots(own)
    assert got == {("Root", "0x18", "m_bVisible", "uint8")}
    assert "a name Root+0x18 has on its line" in refused[0]
    # another rule's name on the line, above or below, comes first too
    below = b("Leaf", "GetVisible", fields={"0x50": ["r:i8"]})
    got, refused, _ = slots(GET, binds=[below])
    assert got == {("Leaf", "0x50", "m_bVisible", "uint8")} and "Leaf+0x50 has on its line" in refused[0]


def test_a_virtual_accessor_never_renames_a_field():
    getter = b("Root", "GetIsVisible", fields={"0x18": ["r:i8"]})
    got, refused, doc = slots(SET, binds=[getter])
    assert got == {("Root", "0x18", "m_bIsVisible", "uint8")} and refused == []     # one subject: its proof is added
    assert doc["classes"]["Root"]["members"][0]["proof"] == ["lua:Root.GetIsVisible", "lua:Root.SetVisible"]
    getter = b("Root", "GetScriptEnabled", fields={"0x18": ["r:i8"]})
    got, refused, doc = slots(SET, binds=[getter])
    assert got == {("Root", "0x18", "m_bScriptEnabled", "uint8")} and "from the other rules, stays" in refused[0]
    assert doc["classes"]["Root"]["members"][0]["proof"] == ["lua:Root.GetScriptEnabled"]
    wide = b("Root", "GetVisible", fields={"0x18": ["r:i32"]})
    got, refused, _ = slots(SET, binds=[wide])                                      # another type: another reading
    assert got == {("Root", "0x18", "m_nVisible", "int32")} and "stays" in refused[0]


def test_a_proof_reaches_what_the_slots_implementation_does():
    """CCharacter:SetCheckpointRespawnObject's self is a CCharacter; the implementation CPlayerObj holds
    stores it in CPlayerObj's own bytes."""
    layout = Layout({n: {"parent": c["parent"], "size": c["size"]} for n, c in CLASSES3.items()}, POLY)
    binds = [b("Root", "SetArea", vslots=[5], args=2, results=0)]
    accessor = virtual("Root:SetArea", "set", 5, impl("0x30", "Leaf", stored=[at("0x48", "i64")]),
                       impl("0x31", "Twin", written=at("0x50", "i64")), c_type="void*")
    def fails(cls, off, index):
        doc = {"classes": {cls: {"members": [{"offset": off, "name": "m_nArea", "type": "uint64", "status": "MEASURED",
                                              "evidence": "x", "proof": ["lua:Root.SetArea"]}]}}}
        return bool(check(doc, layout, index)[1])
    index = add_slot_reach(binding_index(binds), [accessor])
    assert not fails("Leaf", "0x48", index) and not fails("Twin", "0x50", index)
    assert fails("Leaf", "0x50", index) and fails("Twin", "0x48", index)            # each class's own implementation
    assert fails("Leaf", "0x48", binding_index(binds))                              # without them, self is a Root
