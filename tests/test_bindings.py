# SPDX-License-Identifier: MIT
"""The Lua binding decoder against the Steam exe: values measured 2026-12-14."""

import pytest

from sdkgen.bindings import BindingReader
from sdkgen.catalog import _binding_controls


@pytest.fixture(scope="session")
def steam_bindings(steam_table):
    reader = BindingReader(steam_table)
    binds, meta = reader.read()
    return {(b.cls, b.member): b for b in binds}, meta, [BindingReader.to_json(b) for b in binds]


def test_handler_table(steam_bindings):
    by, meta, _ = steam_bindings
    assert len(by) == 1573
    assert list(meta["arg_check_helpers"]) == ["0x500930"]


def test_get_health(steam_bindings):
    b = steam_bindings[0][("CCharacter", "GetHealth")]
    assert (b.handler, b.cast, b.self_class) == (0x1B86A1C, 0x500904, "CCharacter")
    assert (b.args, b.results, b.returns) == (1, 1, {1})
    assert set(b.fields) == {0x26A8} and b.paths == {(0x26A8, 0x42C)}


def test_counts_reach_r8d_through_another_register(steam_bindings):
    """System:IsDayTime sets edi = 1 and later `mov r8d, edi`: the count is read wherever it goes."""
    by = steam_bindings[0]
    assert (by[("System", "IsDayTime")].args, by[("System", "IsDayTime")].results) == (1, 1)
    assert (by[("ParticleSurface", "Create")].args, by[("ParticleSurface", "Create")].results) == (4, 1)
    assert not [k for k, b in by.items() if b.args is None]


def test_set_visible_is_one_virtual_call(steam_bindings):
    b = steam_bindings[0][("GameBase", "SetVisible")]
    assert (b.self_class, b.vslots, b.fields, b.calls) == ("GameBase", [0x18], {}, [])
    assert (b.args, b.results, b.returns) == (2, 0, {0})


def test_self_is_the_last_cast(steam_bindings):
    """Arguments are popped from the top: TeleportToObject casts its target first."""
    b = steam_bindings[0][("CCharacter", "TeleportToObject")]
    assert b.self_class == "CCharacter" and b.vslots == [0x6D]


def test_controls_hold(steam_table, steam_vtables, steam_bindings):
    ctl = _binding_controls(steam_table, steam_vtables, steam_bindings[2])
    assert ctl["fields_checked"] == 1915 and ctl["fields_outside_class"] == []
    assert ctl["slots_checked"] == 107 and ctl["slots_outside_table"] == []
    assert ctl["results_checked"] == 943 and ctl["results_mismatched"] == []


def test_controls_catch_a_lost_self(steam_table, steam_vtables, steam_bindings):
    """Credit the controls: move one real binding's self to a smaller class."""
    import copy
    bad = copy.deepcopy([b for b in steam_bindings[2]
                         if b["class"] == "CCharacter" and b["member"] == "GetHealth"])
    bad[0]["self_class"] = "GameBase"                 # 0x26A8 is far past GameBase's 0x120
    ctl = _binding_controls(steam_table, steam_vtables, bad)
    assert ctl["fields_outside_class"] == ["CCharacter:GetHealth GameBase+0x26a8"]


def test_controls_catch_a_wrong_result_count(steam_table, steam_vtables, steam_bindings):
    """A handler returning a count other than its declared one must be flagged."""
    import copy
    bad = copy.deepcopy([b for b in steam_bindings[2]
                         if b["class"] == "CCharacter" and b["member"] == "GetHealth"])
    bad[0]["handler_returns"] = [0]
    ctl = _binding_controls(steam_table, steam_vtables, bad)
    assert ctl["results_mismatched"] == ["CCharacter:GetHealth declares 1, returns [0]"]


def test_branch_prefixes_end_blocks(steam_table):
    """MSVC's CRT writes `bnd jne` and `bnd ret`. The decoder reaches __security_check_cookie
    (0x8C3D50) on both builds; a block must end at its first branch, not run on past its return."""
    reader = BindingReader(steam_table)
    assert [i.mnemonic for i in reader._block(0x8C3D50)] == ["cmp", "bnd jne"]
