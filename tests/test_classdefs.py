# SPDX-License-Identifier: MIT
"""The ClassDef reader against the Steam exe: values measured 2026-12-14."""


def test_character_chain(steam_table):
    t = steam_table
    assert (t["BaseClass"].size, t["BaseClass"].parent) == (0xE8, None)
    assert (t["GameBase"].size, t["GameBase"].parent) == (0x120, "BaseClass")
    cc = t["CCharacter"]
    assert (cc.size, cc.parent, cc.abstract, cc.found_by) == (0x2C60, "GameBase", True, "parent-closure")
    assert (t["NPC"].size, t["NPC"].parent) == (0x3180, "CCharacter")
    assert (t["CPlayerObj"].size, t["CPlayerObj"].parent) == (0x3F80, "CCharacter")


def test_table_is_whole(steam_table):
    t = steam_table
    by = [r.found_by for r in t.by_name.values()]
    # a drifting predicate must not quietly return a smaller table
    assert len(t) == 443
    assert by.count("shape") == 433 and by.count("parent-closure") == 10
    assert sum(r.abstract for r in t.by_name.values()) == 10
    assert t.duplicates == [] and t.unresolved_parents == [] and t.size_violations == []
    assert [r.name for r in t.roots()] == ["BaseClass", "BaseLayerClass", "BrushBase", "WorldModelDetail"]


def test_abstract_classes_need_the_closure(steam_table):
    """Without pass 2 the player's and every NPC's base class is missing."""
    closure = sorted(r.name for r in steam_table.by_name.values() if r.found_by == "parent-closure")
    assert "CCharacter" in closure
    assert all(steam_table[n].abstract for n in closure)


def test_unknown30_is_4_exactly_on_abstract_classes(steam_table):
    for r in steam_table.by_name.values():
        assert (r.unknown30 == 4) == r.abstract, r.name
