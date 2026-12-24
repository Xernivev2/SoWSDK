# SPDX-License-Identifier: MIT
"""The classes' members that lead to an object of the engine's (sdkgen/engineptrs.py, roadmap 3.20)."""

import os
import re
import types

import pytest

from sdkgen import emit_engine, enginedoc, engineptrs
from sdkgen.facts import Member

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THING, LIGHT = "Engine+0x18.0x68", "Engine+0x18"
NAMES = {THING: "CThing", LIGHT: "EnginePart_018"}
LEADS = {("Prop", 0x10): THING, ("Npc", 0x20): THING, ("Npc", 0x28): LIGHT}


def member(cls, off, name, typ="ptr", cpp="void*", size=8, **more):
    return Member(cls=cls, offset=off, name=name, type=typ, cpp_type=cpp, count=None, size=size, align=size, status="MEASURED",
                  **{"evidence": "memory is reached through it", "source": "fields", **more})


def test_which_members_hold_an_object_of_the_engines():
    """Those each new object the class's code stores in is of one known kind; what lies behind another pointer is no member of the class's."""
    number = {(1, 0x10): 3, (2, 0x20): 3, (3, 0x30): 5, (4, 0x40): None}
    known = types.SimpleNamespace(walks=types.SimpleNamespace(number=lambda f, at: number[f, at]))
    born = {("Prop", (0x10,)): {(1, 0x10), (2, 0x20)}, ("Prop", (0x18,)): {(1, 0x10), (3, 0x30)}, ("Prop", (0x20,)): {(4, 0x40)}, ("Prop", (0x28,)): {(1, 0x10), (4, 0x40)},
            ("Prop", (0x30, 8)): {(1, 0x10)}, ("Npc", (0x30,)): {(3, 0x30)}}
    assert enginedoc.members_of({"born": born}, known) == {("Prop", 0x10): 3, ("Npc", 0x30): 5}


def test_what_every_build_shows():
    a = {"members": {"Prop+0x10": THING, "Npc+0x20": THING, "Npc+0x28": LIGHT, "Npc+0x30": THING}}
    b = {"members": {"Prop+0x10": THING, "Npc+0x20": THING, "Npc+0x28": LIGHT, "Npc+0x30": LIGHT, "Npc+0x38": LIGHT}}
    assert engineptrs.held({"s": a, "g": b}) == engineptrs.held({"g": b, "s": a}) == LEADS
    assert engineptrs.held({}) == engineptrs.held({"s": {}, "g": a}) == {}


@pytest.mark.parametrize("pointers, of_class, is_one", [
    ([("Prop", 0x10)], None, THING), ([("Prop", 0x10), ("Npc", 0x20)], None, THING), ([("Prop", 0x10), ("Npc", 0x28)], None, None),
    ([("Prop", 0x10), ("Npc", 0x40)], None, None), ([("Npc", 0x40)], None, None), ([("Prop", 0x10)], "Quest", None)])
def test_what_lies_behind_them(pointers, of_class, is_one):
    assert engineptrs.behind({"Prop+0x10": {"pointers": pointers, "is": of_class}}, LEADS) == ({"Prop+0x10": is_one} if is_one else {})


def test_the_type_of_each():
    """It keeps its name and what was known of it; a place no pointer is declared at is said to be left out."""
    of = {"Prop": [member("Prop", 0x10, "m_pUnk0010")], "Npc": [member("Npc", 0x28, "m_pUnk0028", points_to="View"), member("Npc", 0x20, "m_nCount", "uint32", "uint32", 4)]}
    said, refused = engineptrs.declare(of, LEADS, NAMES)
    assert said == ["Npc.m_pUnk0028 +0x28: engine::EnginePart_018*", "Prop.m_pUnk0010 +0x10: engine::CThing*"]
    assert refused == ["Npc +0x20: leads to the engine's Engine+0x18.0x68, and is declared as no pointer to it"]
    a, b = of["Prop"][0], of["Npc"][0]
    assert (a.type, a.cpp_type, a.points_to, b.points_to) == ("engine:CThing", "engine::CThing*", None, None)
    assert a.evidence == "memory is reached through it. It leads to a CThing, which the engine makes at each call (sow/engine/): the class's code stores one there."
    assert "It leads to an EnginePart_018, which the engine has (sow/engine/)" in b.evidence and of["Npc"][1].cpp_type == "uint32"
    assert engineptrs.declare({"Prop": [member("Prop", 0x10, "m_pUnk0010")]}, {("Prop", 0x10): THING}, {})[0] == [], "an object without a class"


def test_the_declarations_a_header_needs():
    ms = [member("Npc", 0, "m_pA", cpp="engine::CThing*"), member("Npc", 8, "m_pB", cpp="engine::CThing*"), member("Npc", 16, "m_pC", cpp="engine::AThing*"), member("Npc", 24, "m_pD")]
    assert engineptrs.structs(ms) == ["namespace engine {", "class AThing;", "class CThing;", "}  // namespace engine", ""] and engineptrs.structs(ms[3:]) == []


def test_the_report():
    assert engineptrs.report([]) == [] and engineptrs.report(["Prop.m_pA +0x10: engine::CThing*"])[-1] == "- Prop.m_pA +0x10: engine::CThing*"


def test_the_names_of_the_engines_classes():
    doc = {"objects": [{"at": "Engine", "tables": [{"offset": "0x0", "interface": None}, {"offset": "0x8", "interface": "IThing"}]},
                       {"at": "Engine.0x12", "tables": []}, {"at": THING, "tables": [{"offset": "0x0", "interface": "CThing"}]}]}
    assert emit_engine.names_of(doc) == {"Engine": "Engine", "Engine/0x8": "IThing", "Engine.0x12": "EngineMade_012", THING: "CThing"}


def test_the_headers_say_so():
    """`CCharacter` keeps a material override of the engine's: its type, no view of it, and the report's lists."""
    with open(os.path.join(ROOT, "include", "sow", "classes", "CCharacter.hpp"), encoding="utf-8") as f:
        character = f.read()
    assert re.search(r"^    engine::CMaterialOverrideHandle\* m_pUnk29A8; +// \+0x29A8 .* It leads to a CMaterialOverrideHandle, which the engine makes at each call", character, re.M)
    assert "namespace engine {\nclass CMaterialOverrideHandle;\n}  // namespace engine\n" in character
    assert not [n for n in os.listdir(os.path.join(ROOT, "include", "sow", "views")) if n.startswith(("CAnimatedExtraUnk03E8", "OutdoorShadowComponentUnk0120"))]
    with open(os.path.join(ROOT, "data", "steam-1.21", "derived.md"), encoding="utf-8") as f:
        derived = f.read()
    assert "## The engine's objects the classes hold (27 members)\n" in derived and "\n- CCharacter.m_pUnk29A8 +0x29A8: engine::CMaterialOverrideHandle*\n" in derived
    assert "## What the pointers point to (11334 fields of 1130 kinds of object)\n" in derived, "none of an object the engine's own class declares"
