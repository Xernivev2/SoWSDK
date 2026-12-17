# SPDX-License-Identifier: MIT
"""The abstract classes' tables (sdkgen/abstract.py, roadmap 3.3) and what each class's table holds
against its ancestors' (sdkgen/inheritance.py): overrides, undecided slots and floors.

Without an exe: the chain walker on synthetic code, the owner rule, each inference on synthetic
classes, and both builds' committed data. Against the Steam exe: the tables recovered from the
descendants' constructors and destructors (measured 2026-12-16).
"""

import json
import os
import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen import inheritance
from sdkgen.abstract import ChainReader, owners, read_chains, recover

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x140000000
MD = Cs(CS_ARCH_X86, CS_MODE_64)
MD.detail = True


def _code(at, parts):
    """Bytes for (hex) parts, ("call", target) and ("lea", register byte, target) at `at`."""
    out = b""
    for p in parts:
        if isinstance(p, str):
            out += bytes.fromhex(p)
        elif p[0] == "call":
            out += b"\xe8" + (p[1] - (at + len(out) + 5)).to_bytes(4, "little", signed=True)
        else:                                           # lea r64, [rip + target]
            out += bytes([0x48, 0x8D, p[1]]) + (p[2] - (at + len(out) + 7)).to_bytes(4, "little", signed=True)
    return out


def _reader(funcs):
    """A block reader and flow graph over synthetic functions {address: parts}."""
    ins = {}
    for at, parts in funcs.items():
        for i in MD.disasm(_code(at, parts), BASE + at):
            ins[i.address - BASE] = i

    def block(start):
        out, a = [], start
        while a in ins:
            i = ins[a]
            out.append(i)
            if i.mnemonic == "ret" or (i.mnemonic.startswith("j")):
                break
            a += i.size
        return out
    pe = types.SimpleNamespace(image_base=BASE, is_exec=lambda rva: rva < 0x10000)
    return (types.SimpleNamespace(_block=block, pe=pe),
            types.SimpleNamespace(primary=lambda fn: fn, local=lambda t, p: False))


# -- the chains ----------------------------------------------------------------------------------
def test_the_tables_a_chain_stores():
    """lea rax, T1; mov [rcx], rax; lea rax, T2; mov [rcx + 8], rax; call 0x2000; lea rcx, [rcx + 0x10];
    call 0x3000; ret. 0x2000 stores T0 into [rcx]; 0x3000 stores T3 into the member it is given."""
    t0, t1, t2, t3 = 0x9000, 0x9100, 0x9200, 0x9300
    funcs = {0x1000: [("lea", 0x05, t1), "488901", ("lea", 0x05, t2), "48894108", ("call", 0x2000), "488d4910",
                      ("call", 0x3000), "c3"],
             0x2000: [("lea", 0x15, t0), "488911", "c3"],
             0x3000: [("lea", 0x05, t3), "488901", "c3"]}
    text = [f"{i.mnemonic} {i.op_str}".strip() for i in MD.disasm(_code(0x1000, funcs[0x1000]), BASE + 0x1000)]
    assert text[1] == "mov qword ptr [rcx], rax" and text[3] == "mov qword ptr [rcx + 8], rax" \
        and text[5] == "lea rcx, [rcx + 0x10]"
    reader, fg = _reader(funcs)
    assert ChainReader(reader, fg).stores(0x1000) == {t1, t0}       # not [this + 8], not the member's
    assert ChainReader(reader, fg).stores(0x1000, depth=0) == {t1}  # 0x2000 is a call down


def test_the_owner_of_a_table():
    """A table no class owns belongs to the abstract class whose descendants with tables are
    exactly the classes whose chains store it, when exactly one abstract class has them."""
    def c(parent, children, abstract=False):
        return {"parent": parent, "children": children, "abstract": abstract}
    classes = {"Root": c(None, ["X", "Y"]), "X": c("Root", ["A", "B"], True), "A": c("X", []), "B": c("X", []),
               "Y": c("Root", ["Z"], True), "Z": c("Y", ["W"], True), "W": c("Z", [])}
    tables = {"Root": 1, "A": 2, "B": 3, "W": 4}
    chains = {"Root": {1}, "A": {2, 1, 50, 60}, "B": {3, 1, 50, 60}, "W": {4, 1, 70}}
    got = owners(classes, tables, chains)
    # 50 and 60 are both X's by their users: a class gets one table or none; Y and Z share W
    assert got == {"owned": {}, "unowned": {50: ["A", "B"], 60: ["A", "B"], 70: ["W"]}}
    chains["B"] = {3, 1, 50}
    assert owners(classes, tables, chains)["owned"] == {"X": 50}


def test_what_is_recovered():
    """A table is recovered only when it is no longer than a descendant's and its slot 0 frees
    exactly the abstract class's size."""
    classes = [{"name": "Root", "parent": None, "children": ["X"], "abstract": False, "size": 0x20,
                "ctor_rva": "0x1000", "vtable": {"status": "resolved", "rva": "0x9000", "slots": ["0x1100"]}},
               {"name": "X", "parent": "Root", "children": ["A", "B"], "abstract": True, "size": 0x40,
                "ctor_rva": None, "vtable": {"status": "abstract", "rva": None, "slots": []}},
               {"name": "A", "parent": "X", "children": [], "abstract": False, "size": 0x60, "ctor_rva": "0x2000",
                "vtable": {"status": "resolved", "rva": "0x9100", "slots": ["0x1200", "0x1", "0x2"]}},
               {"name": "B", "parent": "X", "children": [], "abstract": False, "size": 0x60, "ctor_rva": "0x3000",
                "vtable": {"status": "resolved", "rva": "0x9200", "slots": ["0x1300", "0x1", "0x2"]}}]
    chains = {"Root": frozenset(), "A": frozenset({0x9500}), "B": frozenset({0x9500})}

    def run(walked, frees):
        cl = json.loads(json.dumps(classes))
        vt = types.SimpleNamespace(walk=lambda rva, stops: (walked, "next_table"))
        dtors = types.SimpleNamespace(destructor_of=lambda fn, size: {"frees": size, "delete": 7}
                                      if size == frees else None)
        got = recover(cl, chains, vt, dtors, set())
        return got, {c["name"]: c for c in cl}["X"]["vtable"]
    got, x = run([0x1400, 0x1, 0x2], 0x40)
    assert got["recovered"] == ["X"] and (x["status"], x["rva"], x["slot_count"], x["stored_by"]) == \
        ("recovered", "0x9500", 3, 2)
    got, x = run([0x1400, 0x1, 0x2, 0x3], 0x40)                         # longer than its descendants
    assert got["recovered"] == [] and "more than a descendant's" in got["refused"]["X"]
    got, x = run([0x1400, 0x1, 0x2], 0x48)                              # slot 0 frees another size
    assert got["recovered"] == [] and "no destructor freeing 0x40" in got["refused"]["X"]


# -- the inference -------------------------------------------------------------------------------
def _cl(spec):
    """{name: (parent, slots or None)} -> classes, in the order given (parents first)."""
    out = {}
    for n, (p, slots) in spec.items():
        out[n] = {"name": n, "parent": p, "children": [], "abstract": slots is None,
                  "vtable": {"status": "resolved", "slots": [hex(s) for s in slots]} if slots else {"status": "abstract"}}
        if p:
            out[p]["children"].append(n)
    return out


def _plan(classes, counts):
    upto, plan = {}, {}
    for n, c in classes.items():
        base = upto[c["parent"]] if c["parent"] else 0
        plan[n] = range(base, max(base, counts.get(n, base)))
        upto[n] = max(base, counts.get(n, base))
    return plan


def test_what_an_abstract_class_holds():
    """Root has 4 slots. X (no table) has the tables A and B below it: both hold 0x21 at slot 1 (X's
    override), A holds Root's 0x12 at slot 2 (so X kept it and B, holding 0x32, overrides), they
    differ at slot 3 with neither holding Root's (undecided), and share 0x24 at slot 4, beyond
    Root's table (so X has at least 5 slots)."""
    classes = _cl({"Root": (None, [0x10, 0x11, 0x12, 0x13]), "X": ("Root", None),
                   "A": ("X", [0xA0, 0x21, 0x12, 0x23, 0x24, 0xA5]), "B": ("X", [0xB0, 0x21, 0x32, 0x33, 0x24, 0xB5])})
    assert inheritance.frontier(classes, "X") == ["A", "B"] and inheritance.nearest_table(classes, "A") == "Root"
    assert inheritance.floors(classes) == {"X": 5}
    assert inheritance.direct(classes) == {"A": [0, 1, 3], "B": [0, 1, 2, 3]}
    got = inheritance.analyse(classes, _plan(classes, {"Root": 4, "X": 5, "A": 6, "B": 6}))
    assert got == {"overrides": {"X": [1], "B": [2]}, "undecided": {"A": [3], "B": [3]}}


def test_one_child_proves_no_override():
    """With one table below it, an abstract class's own functions cannot be told from the child's:
    nothing is shared, and only what the child still holds of Root's is known."""
    classes = _cl({"Root": (None, [0x10, 0x11, 0x12]), "X": ("Root", None), "A": ("X", [0xA0, 0x11, 0x22, 0x23])})
    assert inheritance.floors(classes) == {}
    got = inheritance.analyse(classes, _plan(classes, {"Root": 3, "A": 4}))
    assert got == {"overrides": {}, "undecided": {"A": [2]}}


def test_an_unlisted_base_decides_nothing():
    """A holds its own function in slot 1; once a C++ base no ClassDef record names may lie
    between it and Root (hierarchy.unlisted), that function may be the base's: undecided."""
    classes = _cl({"Root": (None, [0x10, 0x11, 0x12]), "A": ("Root", [0xA0, 0x21, 0x12])})
    plan = _plan(classes, {"Root": 3, "A": 3})
    assert inheritance.analyse(classes, plan) == {"overrides": {"A": [1]}, "undecided": {}}
    classes["A"]["unlisted_bases"] = ["0xf00"]
    assert inheritance.analyse(classes, plan) == {"overrides": {}, "undecided": {"A": [1]}}


def test_a_recovered_table_is_no_floor():
    """A Lua binding that calls slot 2 on a `self` of abstract A proves A has at least 3 slots. Once
    A's table is recovered, the table counts A's slots and no floor is listed for it."""
    from sdkgen.__main__ import slot_plan

    def cls(name, parent, abstract, status, slots):
        return {"name": name, "parent": parent, "children": [], "abstract": abstract, "size": 0x10,
                "vtable": {"status": status, "rva": "0x100" if slots else None,
                           "slot_count": len(slots) or None, "slots": slots}}
    root = cls("R", None, False, "resolved", ["0x10", "0x11"])
    a = cls("A", "R", True, "recovered", ["0x20", "0x11", "0x22", "0x23"])
    b = cls("B", "A", False, "resolved", ["0x30", "0x11", "0x22", "0x23", "0x24"])
    root["children"], a["children"] = ["A"], ["B"]
    cats = {"x": {"classes": [root, a, b],
                  "bindings": [{"class": "A", "member": "M", "self_class": "A", "vslots": [2], "fields": []}]}}
    _classes, _topo, totals, floors, _plan, _b = slot_plan(cats, "x")
    assert totals["A"] == 4 and floors == {}
    a["vtable"] = {"status": "abstract", "rva": None, "slot_count": None, "slots": []}
    _classes, _topo, totals, floors, _plan, _b = slot_plan(cats, "x")
    assert totals["A"] == 3 and floors == {"A": 3}      # without its table, the binding's floor stands


# -- both builds' committed data ------------------------------------------------------------------
def _data(build):
    from sdkgen.__main__ import _catalogs, slot_plan
    classes, _, _, floors, plan, _ = slot_plan(_catalogs(), build)
    return classes, floors, plan


def test_the_recovered_tables_and_the_inference():
    for build in ("steam-1.21", "gog-1.21"):
        classes, floors, plan = _data(build)
        rec = {n: c["vtable"]["slot_count"] for n, c in classes.items() if c["vtable"]["status"] == "recovered"}
        assert rec == {"AINodeSmartObject": 84, "AINodeUsableAbstract": 84, "CinematicEffectBase": 35}, build
        assert {n for n, c in classes.items() if c["vtable"]["status"] == "abstract"} == {
            "AINodeAbstract", "AtmosphereController", "CCharacter", "CClientCinematicNonAnimPropEdit",
            "CClientCinematicEditorBase", "CClientCinematicGameBase", "CClientCinematicEffectBase"}
        d = inheritance.direct(classes)
        assert (len(d), sum(len(v) for v in d.values())) == (433, 1568)        # on the C++ line
        assert d["GameBase"] == [0, 2, 3, 4, 0xD, 0xE, 0xF, 0x10, 0x13, 0x18, 0x19]   # Nightswitch's list
        got = inheritance.analyse(classes, plan)
        o, u = got["overrides"], got["undecided"]
        assert (sum(map(len, o.values())), len(o), sum(map(len, u.values())), len(u)) == (1068, 247, 294, 13)
        assert len(u["CinematicMaterialController"]) == 8                  # under an unlisted C++ base
        assert o["CCharacter"] == [0x9, 0xA, 0xB, 0x14, 0x19] and o["NPC"][:2] == [0x1A, 0x1B]
        assert floors == {"AINodeAbstract": 66, "AtmosphereController": 36, "CCharacter": 133,
                          "CClientCinematicNonAnimPropEdit": 39, "CClientCinematicEditorBase": 39,
                          "CClientCinematicGameBase": 39}
        # CCharacter's descendants share slot 0x81; AtmosphereController's share none beyond GameBase's
        assert inheritance.floors(classes) == {"AINodeAbstract": 66, "CCharacter": 0x82,
                                               "CClientCinematicNonAnimPropEdit": 39,
                                               "CClientCinematicEditorBase": 39, "CClientCinematicGameBase": 39}


def test_the_report_counts_every_table_read():
    """Slot 0 is the destructor on every table read, the three recovered ones included."""
    from sdkgen.catalog import report_md
    for build in ("steam-1.21", "gog-1.21"):
        with open(os.path.join(ROOT, "data", build, "classes.json"), encoding="utf-8") as f:
            cat = json.load(f)
        rows = [r for r in report_md(cat).splitlines() if r.startswith("| Slot 0 ")]
        assert rows == ["| Slot 0 a deleting destructor that frees its class's size | "
                        "436 of 436 tables (recovered ones included) |"], build


# -- against the Steam exe -----------------------------------------------------------------------
def test_the_abstract_tables_of_the_steam_exe(steam_table, steam_vtables):
    from conftest import argflow_classes
    from sdkgen.bindings import BindingReader
    from sdkgen.destructor import DestructorReader
    from sdkgen.flowgraph import FlowGraph
    from sdkgen.vtables import VTableReader
    classes = argflow_classes(steam_table, steam_vtables)
    for c, rec in zip(classes, steam_table.topo()):
        c.update({"parent": rec.parent, "abstract": rec.abstract, "size": rec.size,
                  "ctor_rva": f"{rec.ctor_rva:#x}" if rec.ctor_rva else None})
        c["vtable"]["rva"] = f"{steam_vtables[rec.name].rva:#x}" if steam_vtables[rec.name].rva else None
    reader = BindingReader(steam_table)
    vt = VTableReader(steam_table.pe)
    chains = read_chains(classes, reader, FlowGraph(reader))
    got = recover(classes, chains, vt, DestructorReader(steam_table.pe), vt.lea_targets())
    assert got["recovered"] == ["AINodeSmartObject", "AINodeUsableAbstract", "CinematicEffectBase"]
    assert {t: len(u) for t, u in got["unowned"].items()} == {"0x1db7358": 418, "0x1f79a88": 16}   # 416 before 3.2
    by = {c["name"]: c["vtable"] for c in classes}
    assert (by["AINodeUsableAbstract"]["rva"], by["AINodeUsableAbstract"]["destructor"]["frees"]) == ("0x1db09f8", "0x240")
