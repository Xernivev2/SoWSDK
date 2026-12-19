# SPDX-License-Identifier: MIT
"""Method ownership (sdkgen/methods.py, roadmap 3.4 step 2): the classes each function is a method
of, and the classes members and inner objects are handed to. Without an exe: the spread over calls
given directly, and the calls, stores and inner objects read from a few hand-assembled functions
(how rcx is followed through copies and the frame is globalobj's, tested in tests/test_argflow.py)."""

import collections
import types

import pytest

from sdkgen import methods
from sdkgen.bindings import BindingReader
from sdkgen.flowgraph import FlowGraph
from sdkgen.globalobj import GlobalObjects
from sdkgen.methods import Methods, candidates_json

T1, T2, TQ, TC = 0x3000, 0x3100, 0x3200, 0x3300      # four classes' tables
A, B, Q, G, K, H, H2, Z, C1, C2 = 0x10, 0x20, 0x30, 0x40, 0x50, 0x60, 0x70, 0x80, 0x90, 0xA0
CALLS = {
    A: [(G, ("this", A)), (H, ("member", A, 0x20)), (Z, ("member", A, 0)),   # [this + 0]: its table
        (H, ("inner", A, 0x40)), (H, ("inner", A, 0x50))],
    G: [(K, ("this", G)),                           # this handed on twice: K is T1's too
        (C1, ("inner", G, 0x40))],                  # read after A: T1's +0x40 goes to C1 as well
    Q: [(H, ("this", Q)), (H2, ("this", Q)), (Z, ("this", Q))],   # H, H2 and Z: methods of TQ
    B: [(H2, ("member", B, 0x30)), (H2, ("this", B)),    # H2 is T2's as well: two owners
        (C1, ("this", B))],                         # a T2 is a TC too (C1 builds its base part)
    C1: [(C2, ("this", C1))],                       # a constructor hands its this on: C2 is TC's
}


class _Methods(Methods):
    def __init__(self, *a):
        super().__init__(*a)
        self.reads = collections.Counter()

    def calls(self, f):
        self.reads[f] += 1
        return CALLS.get(f, [])

    def builds(self):
        return {C1: {TC}}                           # C1 stores TC's table at its own this


def _methods():
    tables = {T1: {"slots": [A], "kind": "classdef", "rtti": None},
              T2: {"slots": [B], "kind": "classdef", "rtti": None},
              TQ: {"slots": [Q], "kind": "unnamed", "rtti": None},
              TC: {"slots": [], "kind": "rtti", "rtti": ".?AVInner@@"}}
    every_row = types.SimpleNamespace(primary=lambda a: a)   # every function has a .pdata row
    return _Methods(types.SimpleNamespace(pe=types.SimpleNamespace(image_base=0)), every_row, None, tables), tables


def test_owners_spread_through_this():
    """A function in a table is that class's method, and so is one that stores the class's table at
    its this; one called with a method's own this is the same classes' method, however many calls
    down; a call with something else passes nothing on. Each function is read once, however many
    owners reach it (H2 gets TQ and T2)."""
    m, _t = _methods()
    got = {f: v for f, v in m.owners().items() if v}
    assert got == {A: {T1}, G: {T1}, K: {T1}, B: {T2}, Q: {TQ}, H: {TQ}, H2: {TQ, T2}, Z: {TQ},
                   C1: {TC, T2}, C2: {TC, T2}}
    assert m.read_all and m.read == len(m.reads) and max(m.reads.values()) == 1


def test_the_spread_stops_at_its_cap(monkeypatch):
    """Past MAX_FUNCTIONS functions read the spread stops, and says so."""
    monkeypatch.setattr(methods, "MAX_FUNCTIONS", 2)
    m, _t = _methods()
    m.owners()
    assert (m.read, m.read_all) == (2, False)


def test_a_member_is_what_its_callees_are_methods_of():
    """[this + 0x20] of T1's object is handed to H, which only TQ owns: a LEAD that the member holds
    a TQ; T2's +0x30 is handed to H2, which two classes own: no one class. [this + 0] is the
    object's table, no member. The object inside T1's at +0x40 is handed to H by A and to C1 by G;
    C1 builds a TC (and is called on T2's objects too): the inner object is a TC, whichever method
    is read first. The one at +0x50 is handed to H alone, which builds nothing: TQ owns it."""
    m, tables = _methods()
    found = m.members([T1, T2])
    assert {k: (v["candidates"], v["callees"], v["built"]) for k, v in found.items()} == {
        (T1, "member", 0x20): ({TQ}, {H}, False), (T2, "member", 0x30): ({TQ, T2}, {H2}, False),
        (T1, "inner", 0x40): ({TC}, {C1}, True), (T1, "inner", 0x50): ({TQ}, {H}, False)}
    rows = candidates_json(found, tables, {T1: "Owner", T2: "Other"})
    assert rows[0] == {"class": "Other", "offset": "0x30", "how": "member", "status": "LEAD", "built": False,
                       "candidates": {"classdef": 1, "rtti": 0, "unnamed": 1}, "callees": ["0x70"]}
    assert [(r["class"], r["offset"], r["how"], r["built"], r["holds"], r["callees"]) for r in rows[1:]] == [
        ("Owner", "0x20", "member", False, {"table": "0x3200", "kind": "unnamed", "slots": 1}, ["0x60"]),
        ("Owner", "0x40", "inner", True, {"table": "0x3300", "kind": "rtti", "slots": 0, "rtti": ".?AVInner@@"},
         ["0x90"]),
        ("Owner", "0x50", "inner", False, {"table": "0x3200", "kind": "unnamed", "slots": 1}, ["0x60"])]


# -- hand-assembled code ---------------------------------------------------------------------------
BASE = 0x140000000
HX = bytes.fromhex
M, CT, FAB, P, S, X, ALLOC, LF, N = 0x1000, 0x1100, 0x1140, 0x1180, 0x11C0, 0x1200, 0x1240, 0x1280, 0x12C0
TABLE = 0x3000                                      # TC's table, in data
DATA = 0x3400                                       # an address in data that is no table
SECOND = 0x3500                                     # a table no census holds (a second table)


def rel(op, at, target):
    return op + (target - (at + len(op) + 4)).to_bytes(4, "little", signed=True)


def _code():
    return {
        # push rbx; mov rbx, rcx; lea rcx, [rcx + 0x40]; call CT; mov rcx, [rbx + 0x20]; call P;
        # mov rcx, rbx; call S; lea ecx, [rbx + 0x50]; call X; pop rbx; ret
        M: HX("53" "4889cb" "488d4940") + rel(HX("e8"), M + 8, CT) + HX("488b4b20") + rel(HX("e8"), M + 0x11, P)
        + HX("4889d9") + rel(HX("e8"), M + 0x19, S) + HX("8d4b50") + rel(HX("e8"), M + 0x21, X) + HX("5b" "c3"),
        # a leaf constructor (no .pdata row): lea rax, [rip + TABLE]; mov [rcx + 8], rax; mov [rcx], rax; ret
        CT: rel(HX("488d05"), CT, TABLE) + HX("48894108" "488901" "c3"),
        # a factory: sub rsp, 0x28; mov ecx, 0x18; call ALLOC; lea rcx, [rip + TABLE]; mov [rax], rcx;
        # add rsp, 0x28; ret
        FAB: HX("4883ec28" "b918000000") + rel(HX("e8"), FAB + 9, ALLOC) + rel(HX("488d0d"), FAB + 0xE, TABLE)
        + HX("488908" "4883c428" "c3"),
        P: HX("c3"), S: HX("c3"), ALLOC: HX("c3"),
        # xor ecx, ecx; call LF; ret (a method of TC that hands LF no object of its own)
        X: HX("31c9") + rel(HX("e8"), X + 2, LF) + HX("c3"),
        # leaf code that stores the table into fresh memory: call ALLOC; lea rcx, [rip + TABLE];
        # mov [rax], rcx; ret
        LF: rel(HX("e8"), LF, ALLOC) + rel(HX("488d0d"), LF + 5, TABLE) + HX("488908" "c3"),
        # a method of T1 that builds a TC in place at this + 0x60: lea rax, [rip + TC];
        # mov [rcx + 0x60], rax; lea rax, [rip + DATA]; mov [rcx + 0x68], rax; lea rax, [rip + TC];
        # mov [rdx + 0x70], rax; through the object's own address, a TC at +0x80:
        # lea r8, [rcx + 0x80]; lea rax, [rip + TC]; mov [r8], rax; a second table at +0x90:
        # mov r9, rcx; add r9, 0x90; lea rax, [rip + SECOND]; mov [r9], rax; a TC further inside, at
        # +0xA0: lea r10, [r8 + 0x20]; lea rax, [rip + TC]; mov [r10], rax; ret
        N: rel(HX("488d05"), N, TC) + HX("48894160") + rel(HX("488d05"), N + 0xB, DATA) + HX("48894168")
        + rel(HX("488d05"), N + 0x16, TC) + HX("48894270") + HX("4c8d8180000000")
        + rel(HX("488d05"), N + 0x28, TC) + HX("498900" "4989c9" "4981c190000000")
        + rel(HX("488d05"), N + 0x3C, SECOND) + HX("498901" "4d8d5020")
        + rel(HX("488d05"), N + 0x4A, TC) + HX("498902" "c3"),
    }


class _PE:
    image_base = BASE
    ROWS = [(M, M + 0x28, M), (FAB, FAB + 0x1D, FAB), (P, P + 1, P), (S, S + 1, S), (X, X + 8, X),
            (ALLOC, ALLOC + 1, ALLOC), (N, N + 0x55, N)]   # CT and LF have no row: leaf code

    def __init__(self):
        self.code = bytearray(b"\xcc" * 0x400)
        for at, body in _code().items():
            self.code[at - 0x1000:at - 0x1000 + len(body)] = body
        self.sections = [types.SimpleNamespace(rva=0x1000, vsize=len(self.code), raw_size=len(self.code),
                                               executable=True)]
        self.data = bytes(self.code)

    def section_raw(self, section):
        return bytes(self.code)

    def is_exec(self, rva):
        return 0x1000 <= rva < 0x1000 + len(self.code)

    def read(self, rva, n):
        lo = rva - 0x1000
        return bytes(self.code[lo:lo + n]) if 0 <= lo < len(self.code) else b""

    def function_of(self, rva):
        for begin, end, primary in self.ROWS:
            if begin <= rva < end:
                return primary, end
        return None

    def function_entries(self):
        return [r[0] for r in self.ROWS]


@pytest.fixture(scope="module")
def code():
    reader = BindingReader(types.SimpleNamespace(pe=_PE()))
    go = GlobalObjects(reader)
    tables = {T1: {"slots": [M, N], "stores": [], "kind": "classdef", "rtti": None},
              T2: {"slots": [P], "stores": [], "kind": "classdef", "rtti": None},
              TC: {"slots": [X], "stores": [CT, FAB + 0xE, LF + 5], "kind": "unnamed", "rtti": None}}
    text = [f"{i.address - BASE:#x} {i.mnemonic} {i.op_str}".strip() for i in reader.md.disasm(_PE().read(M, 0x28), BASE + M)]
    assert text == ["0x1000 push rbx", "0x1001 mov rbx, rcx", "0x1004 lea rcx, [rcx + 0x40]",
                    f"0x1008 call {BASE + CT:#x}", "0x100d mov rcx, qword ptr [rbx + 0x20]",
                    f"0x1011 call {BASE + P:#x}", "0x1016 mov rcx, rbx", f"0x1019 call {BASE + S:#x}",
                    "0x101e lea ecx, [rbx + 0x50]", f"0x1021 call {BASE + X:#x}", "0x1026 pop rbx", "0x1027 ret"]
    return Methods(reader, FlowGraph(reader), go, tables, lambda a: 3 if a == SECOND else 0), go


def test_what_a_method_hands_its_calls(code):
    """rcx at each call of M: an object inside M's (a 64-bit lea of this plus a constant), a member
    (a load through this), this itself (kept in rbx across the calls), and nothing known (a 32-bit
    lea). Only methods.py asks for inner objects: the globals' reading sees none."""
    m, go = code
    assert m.calls(M) == [(CT, ("inner", M, 0x40)), (P, ("member", M, 0x20)), (S, ("this", M)), (X, None)]
    assert "rcx" not in go.values_before(M, [M + 8])[M + 8]


def test_a_function_storing_a_table_at_its_this_builds_it(code):
    """CT, leaf code with no .pdata row, stores TC's table at the object it is called on: read where
    M's call reaches it, it builds a TC. FAB (a row) and LF (none, reached from X) store the table
    into fresh memory: neither is a method of TC. The store is the first at offset 0 after the lea."""
    m, _go = code
    assert m.store_after(CT) == (CT + 0xB, "rcx")
    assert m.stores() == ({FAB: [(FAB + 0x15, "rax", TC)]}, {CT + 0xB: ("rcx", TC), LF + 0xC: ("rax", TC)})
    assert m.builds() == {} and (m.build_of(CT), m.build_of(LF), m.build_of(FAB)) == ({TC}, set(), set())
    assert {f: v for f, v in m.owners().items() if v} == {M: {T1}, S: {T1}, P: {T2}, X: {TC}, CT: {TC}, N: {T1}}
    found = m.members([T1])
    assert {k: (v["candidates"], v["built"]) for k, v in found.items()} == {
        (T1, "inner", 0x40): ({TC}, True), (T1, "member", 0x20): ({T2}, False)}


def test_a_table_stored_inside_this_builds_an_object_there(code):
    """N, a method of T1, stores TC's table at this + 0x60: a TC is built in place there; so it is
    at +0x80, stored through the object's own address (an inlined constructor's way), and at
    +0xA0, through an address further inside; at +0x90 (an address made with add) it stores a
    table no census holds, a second table. An address that is no table (+0x68) and a table stored
    into another object (rdx) say nothing."""
    from sdkgen.methods import tables_json
    m, _go = code
    found = m.table_stores([T1])
    assert found == {(T1, 0x60): {TC}, (T1, 0x80): {TC}, (T1, 0x90): {SECOND}, (T1, 0xA0): {TC}}
    unnamed = [{"table": "0x3300", "kind": "unnamed", "slots": 1}]
    assert tables_json(found, m.tables, {T1: "Owner"}, m.slot_count) == [
        {"class": "Owner", "offset": "0x60", "status": "MEASURED", "tables": unnamed},
        {"class": "Owner", "offset": "0x80", "status": "MEASURED", "tables": unnamed},
        {"class": "Owner", "offset": "0x90", "status": "MEASURED",
         "tables": [{"table": "0x3500", "kind": "second", "slots": 3}]},
        {"class": "Owner", "offset": "0xa0", "status": "MEASURED", "tables": unnamed}]


def test_what_the_handlers_hand_on():
    """Each object along a global's path that handlers hand to a function as its this is an object
    of the classes that function is a method of, pooled over every handler; a callee no class owns
    says nothing, and an object handed only to such callees has no row. An object inside one (an
    address `inner` bytes in) is named by a callee that builds a class."""
    from sdkgen.arguments import handed_of
    from sdkgen.methods import globals_json
    def row(cls, member, *handed):
        return {"class": cls, "member": member,
                "handed": [{"site": "0x1", "function": f"{f:#x}", "global": g, "path": list(p), "inner": i}
                           for g, p, i, f in handed]}
    rows = [row("Mgr", "A", ("0x5000", ["0x20"], "0x0", H)),
            row("Mgr", "B", ("0x5000", ["0x20"], "0x0", Z), ("0x5000", ["0x20", "0x8"], "0x0", H2)),
            row("Mgr", "C", ("0x5000", ["0x20", "0x8"], "0x0", H), ("0x5000", ["0x20"], "0x98", C1),
                ("0x5000", ["0x20"], "0x98", H)),
            row("Other", "D", ("0x5100", [], "0x0", Z))]
    handed = handed_of(rows)
    assert handed == [("Mgr:A", "0x5000", ("0x20",), "0x0", H), ("Mgr:B", "0x5000", ("0x20",), "0x0", Z),
                      ("Mgr:B", "0x5000", ("0x20", "0x8"), "0x0", H2), ("Mgr:C", "0x5000", ("0x20", "0x8"), "0x0", H),
                      ("Mgr:C", "0x5000", ("0x20",), "0x98", C1), ("Mgr:C", "0x5000", ("0x20",), "0x98", H),
                      ("Other:D", "0x5100", (), "0x0", Z)]
    owners = collections.defaultdict(set, {H: {TQ}, H2: {TQ, T2}, C1: {TC, T2}})
    _m, tables = _methods()
    got = globals_json(owners, lambda f: {TC} if f == C1 else set(), tables, {T1: "Owner", T2: "Other"}, handed)
    unnamed = {"table": "0x3200", "kind": "unnamed", "slots": 1}
    assert got == [
        {"global": "0x5000", "path": ["0x20"], "inner": "0x0", "status": "LEAD", "built": False, "holds": unnamed,
         "callees": ["0x60"], "handlers": ["Mgr:A", "Mgr:B"]},
        {"global": "0x5000", "path": ["0x20"], "inner": "0x98", "status": "LEAD", "built": True,
         "holds": {"table": "0x3300", "kind": "rtti", "slots": 0, "rtti": ".?AVInner@@"},
         "callees": ["0x90"], "handlers": ["Mgr:C"]},
        {"global": "0x5000", "path": ["0x20", "0x8"], "inner": "0x0", "status": "LEAD", "built": False,
         "candidates": {"classdef": 1, "rtti": 0, "unnamed": 1}, "callees": ["0x60", "0x70"], "handlers": ["Mgr:B", "Mgr:C"]}]


def test_every_classdef_table_names_its_class():
    """A table recovered from the descendants' constructors (three abstract classes) names its
    class as one read from its own does; a class with no table known names none."""
    from sdkgen.arguments import classdef_tables
    classes = [{"name": "Own", "vtable": {"status": "resolved", "rva": "0x10"}},
               {"name": "Recovered", "vtable": {"status": "recovered", "rva": "0x20"}},
               {"name": "Abstract", "vtable": {"status": "abstract"}}, {"name": "Bare"}]
    assert classdef_tables(classes) == {0x10: "Own", 0x20: "Recovered"}


def test_the_members_in_the_data():
    """Measured 2026-12-19 (data/<build>/arguments.json, which `python -m sdkgen all` writes from
    each exe; tests/test_argflow.py holds GOG's to its exe): ownership spreads to its fixpoint on
    both builds, each function read once, and the members and inner objects read alike; so do the
    objects built in place and the objects along globals' paths handlers call methods on. The value
    walk keeps a register a call is not seen to change (registers.clobbers), so all 433 classes'
    constructors are seen storing their tables through the rcx they keep across their bases'
    (274 before): 490 more functions owned on Steam, 320 more places where a table is stored."""
    import json
    import os
    from sdkgen.arguments import compare_arguments
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data = {b: json.load(open(os.path.join(root, "data", b, "arguments.json"), encoding="utf-8"))
            for b in ("steam-1.21", "gog-1.21")}
    got = {b: d["members"] for b, d in data.items()}
    assert {b: (m["functions_owned"], m["read"], m["read_all"]) for b, m in got.items()} == {
        "steam-1.21": (36379, 36379, True), "gog-1.21": (35605, 35605, True)}
    for m in got.values():
        rows = m["rows"]
        one = [r for r in rows if "holds" in r]
        assert (len(rows), len(one)) == (448, 216)
        assert collections.Counter((r["how"], r["holds"]["kind"], r["built"]) for r in one) == {
            ("member", "classdef", False): 13, ("member", "unnamed", False): 40,
            ("inner", "unnamed", True): 142, ("inner", "unnamed", False): 20, ("inner", "classdef", False): 1}
        named = {(r["class"], r["offset"]): r["holds"]["class"] for r in one if r["holds"]["kind"] == "classdef"}
        assert {k: named[k] for k in [("WorldCameraFocusPoint", "0x120"), ("CombatProjectile", "0x298"),
                                      ("MapMarker", "0x148"), ("NPC", "0x20b0")]} == {
            ("WorldCameraFocusPoint", "0x120"): "WorldCamera", ("CombatProjectile", "0x298"): "NPC",
            ("MapMarker", "0x148"): "NavMarker", ("NPC", "0x20b0"): "Quest"}
    for b, d in data.items():                       # step 3: what the code shows directly
        m = d["members"]
        bip = m["built_in_place"]
        assert (len(bip), sum(1 for r in bip if len(r["tables"]) == 1)) == (687, 447)
        assert sum(1 for r in bip if all(t["kind"] == "second" for t in r["tables"])) == 62   # second tables
        assert (len(m["globals"]), sum(1 for r in m["globals"] if "holds" in r)) == (9, 4)
        assert (sum(len(r["handed"]) for r in d["bindings"]), sum(1 for r in d["bindings"] if r["handed"])) == (129, 104)
    assert compare_arguments({"arguments": data["steam-1.21"]}, {"arguments": data["gog-1.21"]})["members_agree"]
