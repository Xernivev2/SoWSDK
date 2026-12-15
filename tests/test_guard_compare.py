# SPDX-License-Identifier: MIT
"""Two safety nets: no output inside a game install, and the cross-build check."""

import copy
import os

import pytest

from sdkgen.catalog import compare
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
         "n_props": 0, "unknown30": 8, "vtable": {"slot_count": 4}},
        {"name": "B", "parent": "A", "size": 0x40, "flags": 1, "abstract": False,
         "n_props": 0, "unknown30": 8, "vtable": {"slot_count": 6}}]}


def test_compare_agrees_on_equal_builds():
    r = compare(_cat("x"), _cat("y"))
    assert r["agree"] and r["both"] == 2 and r["slot_pairs"] == 2


@pytest.mark.parametrize("field, value", [("size", 0x48), ("parent", None), ("flags", 0),
                                          ("abstract", True), ("unknown30", 4)])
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
