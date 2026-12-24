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
    assert len(by) == 1574
    assert list(meta["arg_check_helpers"]) == ["0x500930"]


def test_get_health(steam_bindings):
    b = steam_bindings[0][("CCharacter", "GetHealth")]
    assert (b.handler, b.cast, b.self_class) == (0x1B86A1C, 0x500904, "CCharacter")
    assert (b.args, b.results, b.returns) == (1, 1, {1})
    assert set(b.fields) == {0x26A8} and b.paths == {(0x26A8, 0x42C)}


def test_a_getter_through_a_leaf_method(steam_bindings):
    """AINodeAbstract:GetEnabled calls 0x114A4A4, which returns the truth of the byte at +0x16C and
    does nothing else: the binding records the leaf (roadmap 3.6). GetHealth's call reads through
    a member: no leaf."""
    by = steam_bindings[0]
    assert by[("AINodeAbstract", "GetEnabled")].leaf == {0x114A4A4: "r:0x16c"}
    assert by[("CCharacter", "GetHealth")].leaf == {}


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
    assert ctl["results_checked"] == 944 and ctl["results_mismatched"] == []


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


LEAVES = {                                                  # hand-assembled leaf methods (no exe)
    0x10: "33c0" "38816c010000" "0f95c0" "c3",          # xor eax, eax; cmp byte [rcx + 0x16C], al; setne al
    0x30: "8b8140010000" "c3",                          # mov eax, [rcx + 0x140]
    0x40: "488991c0010000" "c3",                        # mov [rcx + 0x1C0], rdx
    0x50: "4883b94001000000" "0f95c0" "c3",             # cmp qword [rcx + 0x140], 0; setne al: no flag
    0x60: "33c0" "38816c010000" "0f94c0" "c3",          # ... sete al: the field's negation
    0x70: "80b96c01000004" "0f95c0" "c3",               # cmp byte [rcx + 0x16C], 4: a compare with 4
    0x80: "488b8140010000" "4885c0" "7501" "c3",        # a branch
    0x90: "8b8240010000" "c3",                          # mov eax, [rdx + 0x140]: another object's
    0xA0: "488981c0010000" "c3",                        # mov [rcx + 0x1C0], rax: not the argument
    0xB0: "33c0" "38816c010000" "c3",                   # a compare with no setne after it
    0xC0: "8b8940010000" "c3",                          # mov ecx, [rcx + 0x140]: not the result
}


def test_a_leaf_method_that_only_touches_one_field():
    """leaf_access (roadmap 3.6): a method that reads one field of this into its result, or returns
    a flag byte's truth, or stores its argument into one field, and does nothing else."""
    import types
    from sdkgen.insns import Decoder
    r = BindingReader.__new__(BindingReader)
    r.md = Decoder()
    r.pe = types.SimpleNamespace(image_base=0x140000000, read=lambda a, n: bytes.fromhex(LEAVES[a])[:n])
    assert {a: r.leaf_access(a) for a in LEAVES} == {
        0x10: "r:0x16c", 0x30: "r:0x140", 0x40: "w:0x1c0",
        0x50: None, 0x60: None, 0x70: None, 0x80: None, 0x90: None, 0xA0: None, 0xB0: None, 0xC0: None}


def test_the_constants_a_handler_stores(steam_bindings):
    """AISpawnVolume's SetLayoutColumns stores 1 at +0x180 and SetLayoutRows 0 (roadmap 3.6); a setter
    that stores its argument, and a getter, store none."""
    by = steam_bindings[0]
    assert by[("AISpawnVolume", "SetLayoutColumns")].consts == {0x180: {1}}
    assert by[("AISpawnVolume", "SetLayoutRows")].consts == {0x180: {0}}
    assert BindingReader.to_json(by[("AISpawnVolume", "SetLayoutColumns")])["constants"] == {"0x180": [1]}
    predicate = by[("AISpawnerAmbientBase", "SetPredicate")]
    assert predicate.consts[0x168] == {None}
    assert "0x168" not in BindingReader.to_json(predicate)["constants"]
    assert "constants" not in BindingReader.to_json(by[("CCharacter", "GetHealth")])


STORES = {                                                  # hand-assembled writes to rcx's object (no exe)
    0x10: ("c6413001" "c3", {0x30: {1}}),                   # mov byte [rcx + 0x30], 1
    0x20: ("48c74130ffffffff" "c3", {0x30: {0xFFFFFFFFFFFFFFFF}}),    # mov qword [rcx + 0x30], -1
    0x30: ("83613000" "c3", {0x30: {0}}),                   # and dword [rcx + 0x30], 0
    0x40: ("836130f7" "c3", {0x30: {None}}),                # and dword [rcx + 0x30], ~8: the rest stays
    0x50: ("83493001" "c3", {0x30: {None}}),                # or dword [rcx + 0x30], 1
    0x60: ("895130" "c3", {0x30: {None}}),                  # mov [rcx + 0x30], edx
    0x70: ("c6413001" "885130" "c3", {0x30: {1, None}}),    # both
    0x80: ("80793001" "c3", {}),                            # cmp byte [rcx + 0x30], 1: a read
}


def test_what_constants_a_write_stores():
    """The constant each write of self's field stores, or None for any other value; a field is listed
    with its constants only where every write of it stores one."""
    import types
    from collections import defaultdict
    from sdkgen.insns import Decoder
    from sdkgen.bindings import SELF, Binding
    md = Decoder()
    r = BindingReader.__new__(BindingReader)
    r.pe = types.SimpleNamespace(image_base=0x140000000)
    for a, (code, want) in STORES.items():
        ev = {"calls": [], "vslots": [], "fields": defaultdict(set), "consts": defaultdict(set), "paths": set(), "events": 0}
        for insn in md.disasm(bytes.fromhex(code), 0x140000000 + a):
            r._data_insn(insn, {"rcx": SELF}, ev)
        assert dict(ev["consts"]) == want, hex(a)
    b = Binding("A", "SetX", 0x10, 0x10, consts={0x30: {1}, 0x40: {None}, 0x50: {0, None}, 0x60: {2, 0}})
    assert BindingReader.to_json(b)["constants"] == {"0x30": [1], "0x60": [0, 2]}


def test_names_stored_through_any_register_that_points_into_the_frame():
    """A handler's class and function lie side by side on its stack; each may be stored through rsp, a copy of it or an address made of it, taken before
    or after room was made (roadmap 3.22)."""
    from sdkgen.insns import Decoder
    from test_startup import CONST, image
    names = b"Npc\0Load\0"

    def read(*into):
        """What is read before the call, with the class at rsp + 0x28 after a push and room for 0x40 bytes."""
        code = [*into[0], "53", "4883EC40", *into[1], ("488D05", CONST), "4889442428", ("488D05", CONST + 4), into[2], "41B802000000", "41B901000000"]
        pe, sym = image({"f": [*code, ("E8", "check")], "check": ["C3"]}, const=names)
        site = next(a for a in range(sym["f"], sym["check"]) if pe.read(a, 1) == b"\xe8" and a + 5 + int.from_bytes(pe.read(a + 1, 4), "little", signed=True) == sym["check"])
        pe._fn_end[0] = site + 5
        r = BindingReader.__new__(BindingReader)
        r.md, r.pe = Decoder(), pe
        return r._names_at(site)
    named = ("Npc", "Load", 2, 1)
    assert read([], [], "4889442430") == named, "through rsp"
    assert read(["4C8BDC"], [], "498943E8") == named, "through r11, a copy of rsp at the entry"
    assert read([], ["4C8D5C2408"], "49894328") == named, "through r11, rsp + 8 after it"
    assert read(["4C8BDC"], [], "498943F0") is None and read(["4C8BDC"], [], "498943E0") is None and read(["4C8BDC"], ["4C8BD9"], "498943E8") is None, "elsewhere, and through another object"
