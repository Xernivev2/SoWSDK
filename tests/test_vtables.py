# SPDX-License-Identifier: MIT
"""The vtable reader against the Steam exe: values measured 2026-12-14."""

from sdkgen.vtables import VTableReader


def test_known_tables(steam_vtables):
    v = steam_vtables
    assert (v["BaseClass"].rva, len(v["BaseClass"].slots)) == (0x1DB7258, 32)
    assert (v["GameBase"].rva, len(v["GameBase"].slots)) == (0x1DB7140, 35)
    assert (v["NPC"].rva, len(v["NPC"].slots)) == (0x1FB3640, 138)
    assert (v["CPlayerObj"].rva, len(v["CPlayerObj"].slots)) == (0x1F96818, 138)


def test_characters_stop_at_their_second_table(steam_vtables):
    """Slot 138 is where each character's second table starts (its constructor loads it)."""
    for n in ("NPC", "CPlayerObj"):
        assert steam_vtables[n].end_reason == "next_table"


def test_coverage(steam_vtables):
    status = [v.status for v in steam_vtables.values()]
    assert status.count("resolved") == 431
    assert status.count("abstract") == 10
    assert sorted(n for n, v in steam_vtables.items() if v.status == "none") == \
        ["CAnimatedExtra", "GameModeChangeTrigger"]


def test_register_kept_across_call(steam_table):
    """GameBase's constructor stores its table through rcx AFTER a call.

    A reader that follows the ABI and forgets rcx at every call falls through
    to the innermost base and reports 0x1DB7358 (one slot) for 72 classes.
    """
    reader = VTableReader(steam_table.pe)
    vt, path = reader.primary_from_ctor(steam_table["GameBase"].ctor_rva)
    assert vt == 0x1DB7140
    assert path == [0x7DCC78, 0x4DD214]


def test_child_tables_never_shorter(steam_table, steam_vtables):
    for name, v in steam_vtables.items():
        if not v.slots:
            continue
        for anc in steam_table.ancestors(name):
            av = steam_vtables[anc.name]
            if av.slots:
                assert len(v.slots) >= len(av.slots), (name, anc.name)
                break


def test_linear_walk_stops_at_a_prefixed_return(steam_table):
    """__chkstk (0xB39470) returns with `bnd ret`; a walk must stop there, not run into the
    next function's code."""
    ins = VTableReader(steam_table.pe)._linear(0xB39470)
    assert (ins[-1].mnemonic, ins[-1].address - steam_table.pe.image_base) == ("bnd ret", 0xB394BF)
