# SPDX-License-Identifier: MIT
"""C++ bases that are not the ClassDef parent (sdkgen/hierarchy.py, roadmap 3.9).

Without an exe: each rule on synthetic classes and chains, and both builds' committed data.
Against the Steam exe: the bases its constructors and destructors prove (measured 2026-12-16).
"""

import json
import os

from sdkgen import hierarchy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _classes(spec):
    """{name: (ClassDef parent, size, table address or None, slot count)} -> classes."""
    out = {}
    for n, (p, size, rva, slots) in spec.items():
        out[n] = {"name": n, "parent": p, "size": size, "children": [],
                  "vtable": {"status": "resolved" if rva else "abstract", "rva": f"{rva:#x}" if rva else None,
                             "slot_count": slots}}
    for n, c in out.items():
        if c["parent"]:
            out[c["parent"]]["children"].append(n)
    return out


# R (0x100) is a root; G (0x200) and O (0x300) are R's; M (0x400) is G's. S's ClassDef parent is R,
# but its chains store G's table: G is its C++ base. W is a ClassDef root built on R; N, W's
# child, stores R's table too, which W's base explains. F's ClassDef parent is O, but its chains
# store M's table. T stores two siblings' tables (G's and O's): no one most derived. B stores M's
# table, but M is larger than B.
SPEC = {
    "R": (None, 0x10, 0x100, 4), "G": ("R", 0x20, 0x200, 6), "O": ("R", 0x20, 0x300, 6),
    "M": ("G", 0x30, 0x400, 7), "S": ("R", 0x20, 0x500, 6), "W": (None, 0x10, 0x600, 4),
    "N": ("W", 0x10, 0x700, 4), "F": ("O", 0x40, 0x800, 7), "T": ("R", 0x40, 0x900, 7),
    "B": ("R", 0x28, 0xA00, 7),
}
CHAINS = {
    "R": {0x100, 0xF00}, "G": {0x100, 0x200}, "O": {0x100, 0x300}, "M": {0x100, 0x200, 0x400},
    "S": {0x100, 0x200, 0x500}, "W": {0x100, 0x600}, "N": {0x100, 0x700}, "F": {0x100, 0x200, 0x400, 0x800},
    "T": {0x100, 0x200, 0x300, 0x900}, "B": {0x100, 0x400, 0xA00},
}


def test_the_bases_the_chains_prove():
    classes = _classes(SPEC)
    got = hierarchy.find_bases(classes, {n: frozenset(v) for n, v in CHAINS.items()})
    assert got["bases"] == {
        "S": {"name": "G", "tables": ["0x200"]},
        "W": {"name": "R", "tables": ["0x100"]},
        "F": {"name": "M", "tables": ["0x200", "0x400"]},
    }
    assert sorted(got["refused"]) == ["B", "T"]
    assert "no one most derived" in got["refused"]["T"] and "larger" in got["refused"]["B"]


def test_the_view_the_headers_read():
    classes = _classes(SPEC)
    found = hierarchy.find_bases(classes, {n: frozenset(v) for n, v in CHAINS.items()})
    for n, b in found["bases"].items():
        classes[n]["cpp_base"] = b
    tree = hierarchy.view(classes)
    assert [tree[n]["parent"] for n in ("S", "W", "N", "F", "T")] == ["G", "R", "W", "M", "R"]
    assert (tree["S"]["classdef_parent"], tree["F"]["classdef_parent"], tree["W"]["classdef_parent"]) == ("R", "O", None)
    assert sorted(tree["R"]["children"]) == ["B", "G", "O", "T", "W"]
    assert tree["G"]["children"] == ["M", "S"] and tree["M"]["children"] == ["F"] and tree["O"]["children"] == []
    order = list(tree)
    assert all(order.index(tree[n]["parent"]) < order.index(n) for n in order if tree[n]["parent"])
    assert classes["S"]["parent"] == "R"                # the input is left as it was


def test_a_table_no_class_owns():
    """A is abstract, with no table, under R; C1, C2 and C3 are its. 0xF00 (R's own C++ base) is
    above everything that stores it: R's chains store it. 0xE00, stored by every class with a table
    below A, may be A's own: it is above them. 0xD00, stored by C3 alone, may lie between A and C3.
    Once C1 stops storing 0xE00, nothing shows it above A for C2 and C3."""
    classes = _classes({"R": (None, 0x10, 0x100, 4), "A": ("R", 0x20, None, None), "C1": ("A", 0x20, 0xC10, 6),
                        "C2": ("A", 0x20, 0xC20, 6), "C3": ("A", 0x20, 0xC30, 6)})
    chains = {"R": frozenset({0x100, 0xF00}), "C1": frozenset({0x100, 0xF00, 0xC10, 0xE00}),
              "C2": frozenset({0x100, 0xF00, 0xC20, 0xE00}), "C3": frozenset({0x100, 0xF00, 0xC30, 0xD00, 0xE00})}
    tree = hierarchy.view(classes)
    assert hierarchy.unlisted(tree, chains) == {"C3": ["0xd00"]}
    chains["C1"] -= {0xE00}
    assert hierarchy.unlisted(tree, chains) == {"C2": ["0xe00"], "C3": ["0xd00", "0xe00"]}
    chains["R"] |= {0xE00}                              # R's own chains store it: above A after all
    assert hierarchy.unlisted(tree, chains) == {"C3": ["0xd00"]}


def test_the_bases_decide_whose_table_it_is():
    """C's ClassDef parent is R, but its chains store B's table: C is built on B, under abstract A.
    A's table (0xA00) is stored by B and C, exactly A's descendants in C++ (not in the ClassDef
    table, where C is R's): it is A's, read at the scan with the bases."""
    import types
    from sdkgen.catalog import tables_and_bases

    def cls(name, parent, size, rva, slots, abstract=False):
        return {"name": name, "parent": parent, "children": [], "size": size, "abstract": abstract,
                "vtable": {"status": "abstract" if abstract else "resolved", "rva": f"{rva:#x}" if rva else None,
                           "slot_count": len(slots) or None, "slots": [f"{x:#x}" for x in slots]}}
    classes = [cls("R", None, 0x10, 0x100, [0x10, 0x11]), cls("A", "R", 0x20, None, [], True),
               cls("B", "A", 0x30, 0x200, [0x20, 0x11, 0x12]), cls("C", "R", 0x30, 0x300, [0x30, 0x11, 0x12])]
    by = {c["name"]: c for c in classes}
    by["R"]["children"], by["A"]["children"] = ["A", "C"], ["B"]
    chains = {"R": frozenset({0x100}), "B": frozenset({0x100, 0xA00, 0x200}),
              "C": frozenset({0x100, 0xA00, 0x200, 0x300})}
    vt = types.SimpleNamespace(walk=lambda rva, stops: ([0x1A00, 0x11, 0x12], "next_table"))
    dtors = types.SimpleNamespace(destructor_of=lambda fn, size: {"frees": size, "delete": 7} if size == 0x20 else None)
    abstract, bases, unl = tables_and_bases(classes, chains, vt, dtors, set())
    assert bases["bases"] == {"C": {"name": "B", "tables": ["0x200"]}} and by["C"]["cpp_base"]["name"] == "B"
    assert abstract["recovered"] == ["A"] and by["A"]["vtable"]["rva"] == "0xa00" and unl == {}


def test_a_table_is_held_to_its_cpp_base():
    """C's ClassDef parent P has 5 slots, C 4: it is built on B (3 slots), and holds to B's."""
    from sdkgen.catalog import slot_violations

    def cls(name, parent, slots, **more):
        return {"name": name, "parent": parent, "children": [], "vtable": {"slot_count": slots}, **more}
    cat = {"classes": [cls("R", None, 2), cls("P", "R", 5), cls("B", "R", 3),
                       cls("C", "P", 4, cpp_base={"name": "B", "tables": []})]}
    cat["classes"][0]["children"], cat["classes"][1]["children"] = ["P", "B"], ["C"]
    assert slot_violations(cat) == []
    del cat["classes"][3]["cpp_base"]
    assert slot_violations(cat) == ["C 4 < P 5"]


BASES = {"CinematicFireStream": "CClientCinematicMovementBase", "SkyCamera": "GameBase",
         "WorldModelDetail": "BaseClass", "WorldUIFort": "WorldUIInteractable",
         "WorldUIMapPointOfInterest": "WorldMapNavMarker", "WorldUIMapZoneInfoNode": "WorldMapNavMarker",
         "WorldUIRegionPoint": "WorldMapNavMarker"}


# -- both builds' committed data ------------------------------------------------------------------
def test_the_bases_in_the_data():
    """Steam and GOG prove the same seven C++ bases, and the same class under an unlisted one."""
    for build, unlisted_table in (("steam-1.21", "0x1f79a88"), ("gog-1.21", None)):
        with open(os.path.join(ROOT, "data", build, "classes.json"), encoding="utf-8") as f:
            cat = json.load(f)
        by = {c["name"]: c for c in cat["classes"]}
        assert {n: c["cpp_base"]["name"] for n, c in by.items() if c.get("cpp_base")} == BASES, build
        assert {n: len(c["unlisted_bases"]) for n, c in by.items() if c.get("unlisted_bases")} == \
            {"CinematicMaterialController": 1}, build
        if unlisted_table:
            assert by["CinematicMaterialController"]["unlisted_bases"] == [unlisted_table]
        assert cat["stats"]["cpp_bases"]["refused"] == {}
        tree = hierarchy.view(by)
        assert (tree["SkyCamera"]["parent"], tree["SkyCamera"]["classdef_parent"]) == ("GameBase", "BaseClass")
        assert tree["WorldModelDetailNoSave"]["parent"] == "WorldModelDetail"
        assert "WorldModelDetail" in tree["BaseClass"]["children"]


def test_the_report_and_derived_md_list_the_bases():
    """Each report lists the bases and the class under an unlisted one; derived.md lists the bases
    the headers derive from, with each ClassDef parent."""
    from sdkgen.catalog import report_md
    with open(os.path.join(ROOT, "data", "steam-1.21", "classes.json"), encoding="utf-8") as f:
        rows = report_md(json.load(f)).splitlines()
    bases = next(r for r in rows if r.startswith("| C++ bases other than the ClassDef parent"))
    assert bases.endswith("| 7: CinematicFireStream (CClientCinematicMovementBase), SkyCamera (GameBase), "
                          "WorldModelDetail (BaseClass), WorldUIFort (WorldUIInteractable), WorldUIMapPointOfInterest "
                          "(WorldMapNavMarker), WorldUIMapZoneInfoNode (WorldMapNavMarker), WorldUIRegionPoint "
                          "(WorldMapNavMarker) |")
    assert next(r for r in rows if r.startswith("| Tables no class owns")).endswith(
        "| CinematicMaterialController (0x1f79a88) |")
    with open(os.path.join(ROOT, "data", "steam-1.21", "derived.md"), encoding="utf-8") as f:
        derived = f.read()
    assert "## C++ bases other than the ClassDef parent (7)" in derived
    assert "- SkyCamera: GameBase (ClassDef parent: BaseClass)" in derived
    assert "- WorldModelDetail: BaseClass (ClassDef parent: none, a ClassDef root)" in derived


# -- against the Steam exe -----------------------------------------------------------------------
def test_the_bases_of_the_steam_exe(steam_table, steam_vtables):
    """The chains the constructors and destructors store, read again from the exe."""
    from conftest import argflow_classes
    from sdkgen.abstract import read_chains
    from sdkgen.bindings import BindingReader
    from sdkgen.catalog import tables_and_bases
    from sdkgen.destructor import DestructorReader
    from sdkgen.flowgraph import FlowGraph
    from sdkgen.vtables import VTableReader
    classes = argflow_classes(steam_table, steam_vtables)
    for c, rec in zip(classes, steam_table.topo()):
        c.update({"parent": rec.parent, "abstract": rec.abstract, "size": rec.size,
                  "ctor_rva": f"{rec.ctor_rva:#x}" if rec.ctor_rva else None})
        c["vtable"]["rva"] = f"{steam_vtables[rec.name].rva:#x}" if steam_vtables[rec.name].rva else None
        c["vtable"]["slot_count"] = len(c["vtable"]["slots"]) or None
    reader = BindingReader(steam_table)
    chains = read_chains(classes, reader, FlowGraph(reader))
    by = {c["name"]: c for c in classes}
    vt = VTableReader(steam_table.pe)
    rec, got, unl = tables_and_bases(classes, chains, vt, DestructorReader(steam_table.pe), vt.lea_targets())
    assert {n: b["name"] for n, b in got["bases"].items()} == BASES and got["refused"] == {}
    assert got["bases"]["SkyCamera"]["tables"] == ["0x1db7140"]        # GameBase's table
    assert rec["recovered"] == ["AINodeSmartObject", "AINodeUsableAbstract", "CinematicEffectBase"]
    assert unl == {"CinematicMaterialController": ["0x1f79a88"]}
    assert by["CinematicMaterialController"]["unlisted_bases"] == ["0x1f79a88"] and \
        by["SkyCamera"]["cpp_base"]["name"] == "GameBase"
