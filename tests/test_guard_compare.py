# SPDX-License-Identifier: MIT
"""Two safety nets: no output inside a game install, and the cross-build check."""

import copy
import os

import pytest

from sdkgen.catalog import compare, compare_md
from sdkgen.guard import GameFolderWrite, checked_output


def test_refuses_a_game_install(tmp_path):
    game = tmp_path / "Shadow of War"
    (game / "x64").mkdir(parents=True)
    (game / "x64" / "ShadowOfWar.exe").write_bytes(b"MZ")
    for target in (game / "x64" / "out.hpp", game / "Mods" / "deep" / "x.json", game / "a.txt"):
        with pytest.raises(GameFolderWrite):
            checked_output(str(target))


def test_allows_a_normal_folder(tmp_path):
    target = tmp_path / "SoWSDK" / "include" / "x.hpp"
    assert checked_output(str(target)) == os.path.abspath(str(target))


def _cat(name):
    return {"build": {"name": name}, "classes": [
        {"name": "A", "parent": None, "size": 0x20, "flags": 1, "abstract": False,
         "create_hook": 0, "unknown30": 8, "vtable": {"slot_count": 4}},
        {"name": "B", "parent": "A", "size": 0x40, "flags": 1, "abstract": False,
         "create_hook": 0, "unknown30": 8, "vtable": {"slot_count": 6}}]}


def test_compare_agrees_on_equal_builds():
    r = compare(_cat("x"), _cat("y"))
    assert r["agree"] and r["both"] == 2 and r["slot_pairs"] == 2


@pytest.mark.parametrize("field, value", [("size", 0x48), ("parent", None), ("flags", 0),
                                          ("abstract", True), ("unknown30", 4), ("registered", 5)])
def test_compare_catches_each_field(field, value):
    b = copy.deepcopy(_cat("y"))
    b["classes"][1][field] = value
    r = compare(_cat("x"), b)
    assert not r["agree"] and r["mismatches"][field] == ["B"]


def test_compare_catches_slot_counts_and_missing_classes():
    b = copy.deepcopy(_cat("y"))
    b["classes"][1]["vtable"]["slot_count"] = 7
    r = compare(_cat("x"), b)
    assert r["mismatches"]["slot_count"] == ["B"]
    b = copy.deepcopy(_cat("y"))
    del b["classes"][1]
    r = compare(_cat("x"), b)
    assert not r["agree"] and r["only_a"] == ["B"]


def test_compare_catches_a_field_decided_two_ways():
    """Two builds that prove another width of one field disagree; one showing its kind and one not agree
    (roadmap 3.13)."""
    def cat(name, width, kind=None):
        use = ["pointer" if kind else "load", width, "0x1", "0x2"]
        return dict(_cat(name), fields={"classes": {"A": [{"offset": "0x8", "width": width, "kind": kind, "signed": None, "uses": [use]}]}})
    assert compare(cat("x", 8, "pointer"), cat("y", 8))["agree"]
    r = compare(cat("x", 8), cat("y", 4))
    assert not r["agree"] and r["fields"]["differ"] == ["A+0x8"]


def test_compare_catches_a_pointer_to_another_object():
    """Two builds whose pointers lead to objects of two classes disagree, and so do two that prove another width of a
    field there (roadmap 3.14)."""
    def cat(name, cls=None, width=4, refs=(), lists=()):
        use = ["load", width, "0x1", "0x2"]
        return dict(_cat(name), pointers={"references": [{"at": at, "type": "0x9", "tables": []} for at in refs], "lists": [
            {"at": at, "type": "0x9", "size": 8, "leads": {}, "references": {}, "read": {}} for at in lists], "objects": {"A+0x8": {"pointers": ["A+0x8"], "is": cls, "by": []}}, "classes": {
            "A+0x8": [{"offset": "0x10", "width": width, "kind": None, "signed": None, "uses": [use]}]}})
    assert compare(cat("x", "B"), cat("y", "B"))["agree"]
    r = compare(cat("x", "B"), cat("y"))
    assert not r["agree"] and r["pointers"]["objects"] == ["A+0x8"] and "(roadmap 3.14) | 1 A+0x8 |" in compare_md(r)
    r = compare(cat("x"), cat("y", width=2))
    assert not r["agree"] and r["pointers"]["differ"] == ["A+0x8+0x10"] and "each other | 1 of 1 A+0x8+0x10 |" in compare_md(r)
    r = compare(cat("x"), cat("y", refs=["A+0x20"]))
    assert not r["agree"] and "| References on one build alone, or of another type (roadmap 3.18) | 1 A+0x20 |" in compare_md(r)
    assert compare(cat("x", refs=["A+0x20"]), cat("y", refs=["A+0x20"]))["agree"]
    r = compare(cat("x", lists=["A+0x20"]), cat("y"))
    assert not r["agree"] and "| Lists that grow, read otherwise on one build (roadmap 3.18) | 1 A+0x20: a list on one build only |" in compare_md(r)
    assert compare(cat("x", lists=["A+0x20"]), cat("y", lists=["A+0x20"]))["agree"]


def test_compare_catches_destructors_and_overrides():
    def cat(name, leaf_slot0="0x20", dtor=True):
        c = _cat(name)
        c["classes"][0]["vtable"] = {"slot_count": 2, "status": "resolved", "slots": ["0x10", "0x11"],
                                     "destructor": {"frees": "0x20"}}
        c["classes"][1]["vtable"] = {"slot_count": 3, "status": "resolved", "slots": [leaf_slot0, "0x11", "0x22"],
                                     "destructor": {"frees": "0x40"} if dtor else None}
        return c
    assert compare(cat("x"), cat("y"))["agree"]
    r = compare(cat("x"), cat("y", leaf_slot0="0x10"))           # B keeps A's slot 0 on one build
    assert not r["agree"] and r["mismatches"]["overrides"] == ["B"]
    r = compare(cat("x"), cat("y", dtor=False))
    assert not r["agree"] and r["mismatches"]["destructor"] == ["B"]


def test_compare_catches_a_cpp_base():
    """The C++ base a class's chains prove, and the unowned tables under it, must agree."""
    b = copy.deepcopy(_cat("y"))
    b["classes"][1]["cpp_base"] = {"name": "A", "tables": ["0x10"]}
    r = compare(_cat("x"), b)
    assert not r["agree"] and r["mismatches"]["cpp_base"] == ["B"]
    b = copy.deepcopy(_cat("y"))
    b["classes"][1]["unlisted_bases"] = ["0x1"]
    assert compare(_cat("x"), b)["mismatches"]["cpp_base"] == ["B"]


def test_compare_catches_a_signature():
    """Each build's own data proves the named slots' signatures; a change on one shows."""
    from sdkgen.__main__ import _catalogs, signatures_differ
    cats = _catalogs()
    assert signatures_differ(cats, "gog-1.21", "steam-1.21") == {"compared": 64, "differ": []}
    gog = copy.deepcopy(cats["gog-1.21"])
    row, = [r for r in gog["arguments"]["bindings"] if (r["class"], r["member"]) == ("GameBase", "GetVisible")]
    row["returns"][0]["c_type"] = "int32"
    assert signatures_differ(dict(cats, **{"gog-1.21": gog}), "gog-1.21", "steam-1.21")["differ"] == \
        ["BaseClass slot 0x19", "BaseLayerClass slot 0x19", "BrushBase slot 0x19"]   # theirs is BaseClass's
    # what proves a return type is compared too: one of GetVisible's implementations returning 2
    from sdkgen import hierarchy, signatures
    gog = copy.deepcopy(cats["gog-1.21"])
    own = gog["arguments"]["slot_returns"]
    tree = hierarchy.view({c["name"]: c for c in gog["classes"]})
    f, = [f for f in signatures.implementations(tree, "BaseClass", 0x19) if own[f]["values"] == [["rax", "const:0", 1]]]
    own[f]["values"] = [["rax", "const:2", 1]]
    assert signatures_differ(dict(cats, **{"gog-1.21": gog}), "gog-1.21", "steam-1.21")["differ"] == \
        ["BaseClass slot 0x19", "BaseLayerClass slot 0x19", "BrushBase slot 0x19"]   # theirs is BaseClass's


def test_compare_catches_what_the_tables_decide():
    """Each build's own tables decide the overrides and undecided slots; a change on one shows."""
    from sdkgen.__main__ import _catalogs, inheritance_differ
    cats = _catalogs()
    assert inheritance_differ(cats, "gog-1.21", "steam-1.21") == {"compared": 255, "differ": []}
    gog = copy.deepcopy(cats["gog-1.21"])
    by = {c["name"]: c for c in gog["classes"]}
    by["NPC"]["vtable"]["slots"][0x1A] = by["CPlayerObj"]["vtable"]["slots"][0x1A]   # NPC keeps slot 0x1A
    assert inheritance_differ(dict(cats, **{"gog-1.21": gog}), "gog-1.21", "steam-1.21")["differ"] == ["NPC"]
