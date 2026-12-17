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
    """Every concrete class's table is read (roadmap 3.2 closed the last two)."""
    status = [v.status for v in steam_vtables.values()]
    assert status.count("resolved") == 433
    assert status.count("abstract") == 10
    assert not [n for n, v in steam_vtables.items() if v.status == "none"]


def test_a_constructor_thunk_is_followed(steam_table):
    """CAnimatedExtra's and GameModeChangeTrigger's records name a null-checking thunk (`test rcx,
    rcx; jne ctor; ret`), whose linear read ends at the ret: a branch taken with this in rcx is
    followed like a jump (roadmap 3.2)."""
    reader = VTableReader(steam_table.pe)
    assert reader.primary_from_ctor(steam_table["CAnimatedExtra"].ctor_rva) == (0x1F77178, [0xD43D40, 0xD43560])
    assert reader.primary_from_ctor(steam_table["GameModeChangeTrigger"].ctor_rva) == \
        (0x1FAC910, [0xEF89C0, 0xEF8620])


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


def test_a_table_ends_where_another_destructor_begins(steam_table):
    """Slot 0 of every table is its scalar deleting destructor, and only slot 0: a walk that meets
    another has run into the next table. Steam's GameModeChangeTrigger runs into a 40-byte class's
    table no visible code loads; CGridVisualization and WorldUIZoneMap (on both builds) into an
    8-byte one's. Each ends at 35 slots, GameBase's."""
    reader = VTableReader(steam_table.pe)
    lea = reader.lea_targets()
    got = {t: reader.walk(t, lea) for t in (0x1FAC910, 0x1FFB8C8, 0x1F715F8)}
    assert {t: (len(s), end) for t, (s, end) in got.items()} == {
        0x1FAC910: (35, "next_destructor"), 0x1FFB8C8: (35, "next_destructor"), 0x1F715F8: (35, "next_destructor")}
