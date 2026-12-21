# SPDX-License-Identifier: MIT
"""Members named by the property their class's reader fills them with (sdkgen/propnames.py, roadmap
3.6): the walk and the rule on hand-assembled code checked against capstone first (no exe needed), the
names and proofs they give, the committed data, and the Steam exe."""

import collections
import json
import os
import re
import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen import derive
from sdkgen.facts import Layout, check
from sdkgen.flowgraph import FlowGraph
from sdkgen.propnames import Machinery, PropertyPaths, create_functions, neutral, proof_index, read_properties

BASE = 0x140000000
STUB = "31c031c931d24531c04531c94531d24531dbc3"     # writes rax, rcx, rdx, r8 to r11 (a call's volatiles)
PRO, EPI = "53" "4883ec40" "4889cb", "4883c440" "5bc3"   # push rbx; sub rsp, 0x40; mov rbx, rcx / back
REC, OTHER, CREATED = "488b4b50", "488b8b78050000", "488b8a98010000"   # rcx = [rbx+0x50], [rbx+0x578], [rdx+0x198]
(HASH, MAKER, CORE_B, CORE_F, CORE_I, CORE_S, LOOKUP, NOP) = (0x1000, 0x1040, 0x1080, 0x10C0, 0x1100, 0x1140,
                                                               0x1180, 0x11C0)
WRAP_B, WRAP_F, WRAP_S, THUNK_A, THUNK_S, THUNK_F = 0x1200, 0x1240, 0x1280, 0x12C0, 0x1300, 0x1340
(FRAME, SETE, SETNE, SQUARE, TWICE, COND, STALE, ELSEWHERE, LOOKED, MADE_KEY, CREATE, NOTCREATE, AGAIN,
 SETNEMEM, DEEP, HELPER, INIT, BRANCH) = range(0x1400, 0x1AC0, 0x60)
BELOW, GUARDED, CREATOR, MADE, UNMADE, SETEMEM = range(0x1AC0, 0x1D00, 0x60)
K_A, K_B, K_S, K_F = 0x3100, 0x3104, 0x3108, 0x310C      # key statics
LIT_GAMMA = 0x3200                                      # a literal a key maker hashes into a frame buffer
KEYS = {K_A: "Alpha", K_B: "Beta", K_S: "Scenario", K_F: "Radius"}


def asm(at: int, *parts) -> bytes:
    """Hex text, or (opcode hex, target) for a rel32 (call, jmp, rip-relative) ending the instruction."""
    out = bytearray()
    for p in parts:
        if isinstance(p, tuple):
            op = bytes.fromhex(p[0])
            out += op + (p[1] - (at + len(out) + len(op) + 4)).to_bytes(4, "little", signed=True)
        else:
            out += bytes.fromhex(p)
    return bytes(out)


def _wrapper(at: int, core: int) -> bytes:
    # mov rax, rsp; mov [rax+0x10], edx; sub rsp, 0x28; lea r9, [rax+0x18]; mov [rax+0x18], r8b;
    # lea rdx, [rax+0x10]; call core; add rsp, 0x28; ret: the key the wrapper is handed, by address
    return asm(at, "4889e0" "895010" "4883ec28" "4c8d4818" "44884018" "488d5010", ("e8", core), "4883c428" "c3")


def _reader(at: int, *body) -> bytes:
    return asm(at, PRO, *body, EPI)


FUNCS = {f: bytes.fromhex(STUB) for f in (HASH, MAKER, CORE_B, CORE_F, CORE_I, CORE_S, LOOKUP, NOP)}
FUNCS.update({
    WRAP_B: _wrapper(WRAP_B, CORE_B), WRAP_F: _wrapper(WRAP_F, CORE_F), WRAP_S: _wrapper(WRAP_S, CORE_S),
    # mov edx, [K]; xor r8d, r8d; jmp wrapper: a getter of one property
    THUNK_A: asm(THUNK_A, ("8b15", K_A), "4531c0", ("e9", WRAP_B)),
    THUNK_S: asm(THUNK_S, ("8b15", K_S), "4531c0", ("e9", WRAP_S)),
    THUNK_F: asm(THUNK_F, ("8b15", K_F), "4531c0", ("e9", WRAP_F)),
    # two cores handed one frame slot's address: the slot holds Alpha's key at the first, Beta's at
    # the second (mov eax, [K]; lea rdx, [rsp+0x38]; mov [rsp+0x38], eax; rcx = record; call core)
    FRAME: _reader(FRAME, ("8b05", K_A), "488d542438" "89442438", REC, ("e8", CORE_B), "884330",
                   ("8b05", K_B), "488d542438" "89442438", REC, ("e8", CORE_B), "884331"),
    SETE: _reader(SETE, REC, ("e8", THUNK_A), "84c0" "0f94c0" "884330"),          # its opposite
    SETNE: _reader(SETNE, REC, ("e8", THUNK_A), "84c0" "0f95c0" "884330"),        # the bool itself
    SQUARE: _reader(SQUARE, REC, ("e8", THUNK_F), "f30f59c0" "f30f114330"),       # mulss xmm0, xmm0
    TWICE: _reader(TWICE, REC, ("e8", THUNK_A), "884330" "884331"),               # two fields
    COND: _reader(COND, REC, ("e8", THUNK_A), "84c0" "7403" "884330"),            # je past the store
    STALE: _reader(STALE, REC, ("e8", THUNK_A), "f30f114330"),                    # xmm0 after a bool
    ELSEWHERE: _reader(ELSEWHERE, OTHER, ("e8", THUNK_A), "884330"),              # another record
    # the string's record: call thunk; mov rcx, rax; call lookup; mov [rbx+0x38], rax
    LOOKED: _reader(LOOKED, REC, ("e8", THUNK_S), "4889c1", ("e8", LOOKUP), "48894338"),
    # lea rcx, [rsp+0x30]; lea rdx, "Gamma"; call maker; lea rdx, [rsp+0x30]; rcx = record; call core
    MADE_KEY: _reader(MADE_KEY, "488d4c2430", ("488d15", LIT_GAMMA), ("e8", MAKER), "488d542430", REC,
                      ("e8", CORE_I), "894340"),
    CREATE: _reader(CREATE, CREATED, ("e8", THUNK_A), "884330"),                  # the create struct's record
    NOTCREATE: _reader(NOTCREATE, CREATED, ("e8", THUNK_A), "884330"),            # rdx is no create struct
    AGAIN: _reader(AGAIN, REC, ("e8", THUNK_A), "884330", ("e8", NOP), "c6433001"),   # then mov byte [+0x30], 1
    SETNEMEM: _reader(SETNEMEM, REC, ("e8", THUNK_A), "84c0" "0f954330"),         # setne byte [rbx+0x30]
    DEEP: _reader(DEEP, "4889d9", ("e8", HELPER)),                                # mov rcx, rbx; call HELPER
    HELPER: _reader(HELPER, REC, ("e8", THUNK_A), "884334"),                      # this handed on
    INIT: _reader(INIT, "c6433000", REC, ("e8", THUNK_A), "884330"),              # mov byte [+0x30], 0 first
    # call NOP; test al, al; je l; rcx = record; call thunk; mov [rbx+0x30], al; jmp e;
    # l: mov [rbx+0x30], dl; e: (ScenarioOverrideVolume +0x15B: another value on the other branch)
    BRANCH: _reader(BRANCH, ("e8", NOP), "84c0" "740e", REC, ("e8", THUNK_A), "884330" "eb03" "885330"),
    BELOW: _reader(BELOW, REC, ("e8", THUNK_A), "884320"),                        # +0x20: its base's part
    # the string tested for null before its record is looked up: test rax, rax; je past the store
    GUARDED: _reader(GUARDED, REC, ("e8", THUNK_S), "4885c0" "740c" "4889c1", ("e8", LOOKUP), "48894338"),
    # a creation: mov rax, [rcx]; call [rax+0x70]: slot 0xE of this's table, handed the create struct
    CREATOR: asm(CREATOR, "488b01" "ff5070" "c3"),
    MADE: _reader(MADE, CREATED, ("e8", THUNK_A), "884330"),
    UNMADE: _reader(UNMADE, CREATED, ("e8", THUNK_A), "884330"),
    SETEMEM: _reader(SETEMEM, REC, ("e8", THUNK_A), "84c0" "0f944330"),           # sete byte [rbx+0x30]
})
CLASSES = ["Frame", "Sete", "Setne", "Square", "Twice", "Cond", "Stale", "Elsewhere", "Looked", "MadeKey",
           "Create", "NotCreate", "Again", "SetneMem", "Deep", "Init", "Branch", "Below", "Guarded", "SeteMem"]
READERS = [FRAME, SETE, SETNE, SQUARE, TWICE, COND, STALE, ELSEWHERE, LOOKED, MADE_KEY, CREATE, NOTCREATE, AGAIN,
           SETNEMEM, DEEP, INIT, BRANCH, BELOW, GUARDED, SETEMEM]
DATA = {LIT_GAMMA: b"Gamma\0"}


def _image(create=frozenset({CREATE})):
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    mem = bytearray(0x3000)
    spans = sorted((at, at + len(body)) for at, body in FUNCS.items())
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), "two hand-assembled functions overlap"
    for at, body in FUNCS.items():
        mem[at - 0x1000:at - 0x1000 + len(body)] = body
    for at, body in DATA.items():
        mem[at - 0x1000:at - 0x1000 + len(body)] = body

    def read(rva, n):
        return bytes(mem[rva - 0x1000:rva - 0x1000 + n]) if 0x1000 <= rva < 0x4000 else b""

    def block(start):
        out = []
        for i in md.disasm(read(start, 0x80), BASE + start):
            out.append(i)
            if i.mnemonic in ("ret", "int3", "ud2") or i.mnemonic.startswith("j"):
                break
        return out

    ends = {f: f + len(b) for f, b in FUNCS.items()}

    def function_of(rva):
        f = max((f for f in FUNCS if f <= rva), default=None)
        return (f, ends[f]) if f is not None and rva < ends[f] else None
    pe = types.SimpleNamespace(image_base=BASE, read=read, function_of=function_of)
    reader = types.SimpleNamespace(pe=pe, _block=block, entries=set(FUNCS), sites={})
    mc = types.SimpleNamespace(hash=HASH, makers={MAKER}, lookups={LOOKUP}, keys=dict(KEYS),
                               cores={CORE_B: "bool", CORE_F: "float", CORE_I: "int", CORE_S: "string"},
                               _name=lambda rva: DATA[rva][:-1].decode() if rva in DATA else None,
                               _row=lambda rva: None)
    getters = {WRAP_B, WRAP_F, WRAP_S, THUNK_A, THUNK_S, THUNK_F}
    pp = PropertyPaths(reader, FlowGraph(reader), mc, getters, set(create),
                       set(READERS) | {HELPER, CREATOR, MADE, UNMADE})
    return pp, md, read


def _classes():
    """A base of 0x28 bytes with one slot; each class adds its reader in slot 1."""
    out = {"Base": {"name": "Base", "parent": None, "size": 0x28, "vtable": {"slots": [f"{NOP:#x}"]}}}
    for name, f in zip(CLASSES, READERS):
        out[name] = {"name": name, "parent": "Base", "size": 0x100, "vtable": {"slots": [f"{NOP:#x}", f"{f:#x}"]}}
    # Setne's reader stores Alpha at +0x30, Square's one made from Radius: both this class's methods
    out["Mixed"] = {"name": "Mixed", "parent": "Base", "size": 0x100,
                    "vtable": {"slots": [f"{NOP:#x}", f"{SETNE:#x}", f"{SQUARE:#x}"]}}
    # Parent's reader (Setne's) stores Alpha at +0x30, in its own part; Child's own (Square's) stores
    # a value made from Radius there
    out["Parent"] = {"name": "Parent", "parent": "Base", "size": 0x40,
                     "vtable": {"slots": [f"{NOP:#x}", f"{SETNE:#x}"]}}
    out["Child"] = {"name": "Child", "parent": "Parent", "size": 0x100,
                    "vtable": {"slots": [f"{NOP:#x}", f"{SETNE:#x}", f"{SQUARE:#x}"]}}
    return out


def test_the_hand_assembled_code():
    _pp, md, read = _image()

    def text(at, n):
        return [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(read(at, n), BASE + at)]
    assert text(WRAP_B, 32) == ["mov rax, rsp", "mov dword ptr [rax + 0x10], edx", "sub rsp, 0x28",
                                "lea r9, [rax + 0x18]", "mov byte ptr [rax + 0x18], r8b", "lea rdx, [rax + 0x10]",
                                f"call {BASE + CORE_B:#x}", "add rsp, 0x28", "ret"]
    assert text(THUNK_A, 14) == [f"mov edx, dword ptr [rip + {K_A - (THUNK_A + 6):#x}]", "xor r8d, r8d",
                                 f"jmp {BASE + WRAP_B:#x}"]
    assert text(FRAME, 68) == ["push rbx", "sub rsp, 0x40", "mov rbx, rcx",
                               f"mov eax, dword ptr [rip + {K_A - (FRAME + 14):#x}]", "lea rdx, [rsp + 0x38]",
                               "mov dword ptr [rsp + 0x38], eax", "mov rcx, qword ptr [rbx + 0x50]",
                               f"call {BASE + CORE_B:#x}", "mov byte ptr [rbx + 0x30], al",
                               f"mov eax, dword ptr [rip + {K_B - (FRAME + 41):#x}]", "lea rdx, [rsp + 0x38]",
                               "mov dword ptr [rsp + 0x38], eax", "mov rcx, qword ptr [rbx + 0x50]",
                               f"call {BASE + CORE_B:#x}", "mov byte ptr [rbx + 0x31], al",
                               "add rsp, 0x40", "pop rbx", "ret"]
    assert text(COND, 30) == ["push rbx", "sub rsp, 0x40", "mov rbx, rcx", "mov rcx, qword ptr [rbx + 0x50]",
                              f"call {BASE + THUNK_A:#x}", "test al, al", f"je {BASE + COND + 24:#x}",
                              "mov byte ptr [rbx + 0x30], al", "add rsp, 0x40", "pop rbx", "ret"]
    assert text(MADE_KEY, 47)[3:9] == ["lea rcx, [rsp + 0x30]", f"lea rdx, [rip + {LIT_GAMMA - (MADE_KEY + 20):#x}]",
                                       f"call {BASE + MAKER:#x}", "lea rdx, [rsp + 0x30]",
                                       "mov rcx, qword ptr [rbx + 0x50]", f"call {BASE + CORE_I:#x}"]
    assert text(BRANCH, 40)[3:11] == [f"call {BASE + NOP:#x}", "test al, al", f"je {BASE + BRANCH + 31:#x}",
                                     "mov rcx, qword ptr [rbx + 0x50]", f"call {BASE + THUNK_A:#x}",
                                     "mov byte ptr [rbx + 0x30], al", f"jmp {BASE + BRANCH + 34:#x}",
                                     "mov byte ptr [rbx + 0x30], dl"]
    assert text(AGAIN, 40)[3:9] == ["mov rcx, qword ptr [rbx + 0x50]", f"call {BASE + THUNK_A:#x}",
                                    "mov byte ptr [rbx + 0x30], al", f"call {BASE + NOP:#x}",
                                    "mov byte ptr [rbx + 0x30], 1", "add rsp, 0x40"]


def test_what_a_getter_returns():
    """A wrapper returns the property its caller hands the key of in rdx, from the record it is handed
    in rcx; a thunk, the one property its key static holds."""
    pp, _md, _read = _image()
    assert pp.summary(WRAP_B) == ("attr", ("arg", "rdx"), "bool")
    assert pp.summary(WRAP_F) == ("attr", ("arg", "rdx"), "float")
    assert pp.summary(THUNK_A) == ("attr", "Alpha", "bool")
    assert pp.summary(THUNK_F) == ("attr", "Radius", "float")


def test_a_frame_slot_holds_its_key_at_the_call():
    """The slot a core is handed the address of is read when the call is made: the `lea` of its
    address comes before the store of the key, and the slot is used again for the next property."""
    pp, _md, _read = _image()
    got = {(n[0], n[2][1]) for n in pp.fills(FRAME) if n[2] and n[2][0] == "attr"}
    assert got == {((0x30,), "Alpha"), ((0x31,), "Beta")}


def test_the_fields_properties_name():
    pp, _md, _read = _image()
    rows, refused = read_properties(pp, _classes(), lambda n: _classes()[n]["parent"])
    got = {(r["class"], r["offset"], r["property"], r["type"], r["ctype"]) for r in rows}
    assert got == {
        ("Frame", "0x30", "Alpha", "bool", "uint8"), ("Frame", "0x31", "Beta", "bool", "uint8"),
        ("Setne", "0x30", "Alpha", "bool", "uint8"),              # a bool's setne over a test of itself
        ("SetneMem", "0x30", "Alpha", "bool", "uint8"),           # straight into memory
        ("Looked", "0x38", "Scenario", "record", "uint64"),       # the record the string names
        ("MadeKey", "0x40", "Gamma", "int", "int32"),             # a key a maker writes into the frame
        ("Create", "0x30", "Alpha", "bool", "uint8"),             # [create struct + 0x198] in slot 0xC
        ("Deep", "0x34", "Alpha", "bool", "uint8"),               # a call handed this
        ("Init", "0x30", "Alpha", "bool", "uint8"),               # an initial value before the getter
    }
    text = "\n".join(refused)
    assert "Sete +0x30: a value made from Alpha, not the property itself" in text
    assert "SeteMem +0x30: a value made from Alpha, not the property itself" in text
    assert "Square +0x30: a value made from Radius, not the property itself" in text
    assert "Twice +0x30 Alpha: the property fills 2 fields of the class" in text
    assert "Twice +0x31 Alpha: the property fills 2 fields of the class" in text
    assert f"Cond +0x30 Alpha: the store at {COND + 21:#x} does not follow the getter on every path" in text
    assert "Elsewhere +0x30 Alpha: read from another record than the object's own" in text
    assert "NotCreate +0x30 Alpha: read from another record than the object's own" in text
    assert f"Again +0x30 Alpha: {AGAIN:#x} stores over the field again" in text
    assert f"Branch +0x30 Alpha: {BRANCH:#x} stores over the field again" in text
    assert not any(r.startswith("Stale") for r in refused)    # xmm0 after a bool getter is no property
    assert "Base +0x20 Alpha: only a subclass's method fills it (Below)" in text
    assert "Mixed +0x30 Alpha: a value made from Radius is stored there too" in text
    assert "Parent +0x30 Alpha: a value made from Radius is stored there too" in text
    assert f"Guarded +0x38 Scenario: the store at {GUARDED + 30:#x} does not follow the getter on every path" in text


def test_the_slots_a_creation_hands_the_create_struct():
    """A class's creation (slot 0xC) calling slot 0xE of this's table with the create struct in
    rdx makes slot 0xE's function one handed it: its [rdx + 0x198] is the object's record; the same
    code in a class whose creation calls nothing is no such function."""
    pp, _md, _read = _image(create=())
    classes = {"Base": {"name": "Base", "parent": None, "size": 0x28, "vtable": {"slots": [f"{NOP:#x}"]}}}
    for name, f in (("Made", MADE), ("Unmade", UNMADE)):
        slots = [f"{NOP:#x}"] * 0xF
        slots[0xC], slots[0xE] = f"{CREATOR if name == 'Made' else NOP:#x}", f"{f:#x}"
        classes[name] = {"name": name, "parent": "Base", "size": 0x100, "vtable": {"slots": slots}}
    pp.create = create_functions(classes, pp)
    assert {CREATOR, MADE} <= pp.create and UNMADE not in pp.create and NOP not in pp.create
    rows, refused = read_properties(pp, classes, lambda n: classes[n]["parent"])
    assert [(r["class"], r["offset"], r["property"]) for r in rows] == [("Made", "0x30", "Alpha")]
    assert "Unmade +0x30 Alpha: read from another record than the object's own" in "\n".join(refused)


# -- the hash, by its shape (Machinery._is_hash) ----------------------------------------------------------
H_OK, H_MEM, H_RDX, H_TWO, H_UNCALLED, H_CALLER = 0x5000, 0x5040, 0x5080, 0x50C0, 0x5100, 0x5140
# h = seed (r8d); for each byte of the string at rcx: h = h * 0x397 + byte; return h
LOOP = "0fb611" "84d2" "7414" "4569c097030000" "4101d0" "48ffc1" "0fb611" "84d2" "75ec" "4489c0" "c3"
HASHES = {H_OK: LOOP, H_UNCALLED: LOOP,
          H_MEM: "48894c2408" + LOOP,                                     # mov [rsp+8], rcx first
          H_RDX: LOOP.replace("0fb611", "0fb612"),                        # the bytes of [rdx]
          H_TWO: "0fb611" "84d2" "741b" "4569c097030000" "4569c097030000" "4101d0" "48ffc1" "0fb611" "84d2" "75e5"
                 "4489c0" "c3"}                                          # two imuls


def _machinery():
    """A Machinery over the hash candidates and one function calling all but H_UNCALLED."""
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    caller = asm(H_CALLER, "4883ec28", ("e8", H_OK), ("e8", H_MEM), ("e8", H_RDX), ("e8", H_TWO), "4883c428" "c3")
    mem = bytearray(0x200)
    for at, body in list({k: bytes.fromhex(v) for k, v in HASHES.items()}.items()) + [(H_CALLER, caller)]:
        mem[at - 0x5000:at - 0x5000 + len(body)] = body
    end = H_CALLER + len(caller)

    def read(rva, n):
        return bytes(mem[rva - 0x5000:rva - 0x5000 + n]) if 0x5000 <= rva < 0x5200 else b""
    pe = types.SimpleNamespace(image_base=BASE, read=read, _fn_begin=[H_CALLER], _fn_end=[end],
                               function_of=lambda rva: (H_CALLER, end) if H_CALLER <= rva < end else None)
    sites = {f: [H_CALLER + 4 + 5 * i] for i, f in enumerate((H_OK, H_MEM, H_RDX, H_TWO))}
    mc = object.__new__(Machinery)
    mc.r, mc.pe, mc.base, mc._sites = types.SimpleNamespace(md=md, pe=pe, sites=sites), pe, BASE, {}
    mc.cs = types.SimpleNamespace(_reached=lambda start, site, f: False)
    return mc


def test_the_hash_is_found_by_its_shape():
    """The hash: straight to a `ret`, one imul by 0x397, a byte read at [rcx], no write to memory, and
    a call reaching it; each other candidate fails one of these only."""
    mc = _machinery()
    assert mc.sites(H_OK) == [H_CALLER + 4] and mc.sites(H_UNCALLED) == []
    assert mc._is_hash(H_OK)
    assert not mc._is_hash(H_MEM) and not mc._is_hash(H_RDX) and not mc._is_hash(H_TWO)
    assert not mc._is_hash(H_UNCALLED)


# -- the names the rows give (sdkgen/derive.py) and their proofs (sdkgen/facts.py) -------------------------
LINE = {"Base": {"name": "Base", "parent": None, "children": ["Kid", "Other"], "size": 0x28},
        "Kid": {"name": "Kid", "parent": "Base", "children": [], "size": 0x100},
        "Other": {"name": "Other", "parent": "Base", "children": [], "size": 0x100}}


def _row(cls, off, prop, typ, ctype):
    return {"class": cls, "offset": f"{off:#x}", "property": prop, "type": typ, "ctype": ctype,
            "reader": "0x1000", "store": "0x1010"}


def test_a_property_names_a_field_no_other_rule_names():
    doc, refused = derive.accessor_members(LINE, [], {"Base": False}, [],
                                           [_row("Kid", 0x30, "LookAtLocked", "bool", "uint8"),
                                            _row("Kid", 0x34, "Radius", "float", "float"),
                                            _row("Kid", 0x38, "Scenario", "record", "uint64"),
                                            _row("Kid", 0x40, "Count", "int", "int16")])
    got = [(m["offset"], m["name"], m["type"], m["proof"]) for m in doc["classes"]["Kid"]["members"]]
    assert got == [("0x30", "m_bLookAtLocked", "uint8", ["prop:Kid.LookAtLocked"]),
                   ("0x34", "m_fRadius", "float", ["prop:Kid.Radius"]),
                   ("0x38", "m_nScenario", "uint64", ["prop:Kid.Scenario"]),
                   ("0x40", "m_nCount", "int16", ["prop:Kid.Count"])]
    assert doc["classes"]["Kid"]["members"][0]["evidence"] == (
        "Property LookAtLocked: its class's reader 0x1000 stores here the bool its object's property record holds "
        "for it, Get(record, Hash(\"LookAtLocked\"), default).")
    assert doc["classes"]["Kid"]["members"][2]["evidence"] == (
        "Property Scenario: its class's reader 0x1000 stores here what a lookup by name returns for the string its "
        "object's property record holds for it, Get(record, Hash(\"Scenario\"), default).")
    assert refused == []


def test_a_property_never_renames_a_field():
    """A field the other rules name keeps its name: of the same C type it gets the property's proof
    (StartEnabled fills m_bEnabled), of another nothing; a property's name a field of the class's line
    has at another offset names nothing (a sibling's is no matter)."""
    p, q, r = derive._proposal(), derive._proposal(), derive._proposal()
    p["names"], p["types"] = {"m_bEnabled"}, {"uint8"}
    q["names"], q["types"] = {"m_nCount"}, {"int32"}
    r["names"], r["types"] = {"m_fRadius"}, {"float"}
    proposals = {("Kid", 0x30): p, ("Kid", 0x40): q, ("Base", 0x20): r}
    refused = []
    derive._property_members(LINE, proposals, [_row("Kid", 0x30, "StartEnabled", "bool", "uint8"),
                                               _row("Kid", 0x40, "Count", "int", "int16"),
                                               _row("Kid", 0x50, "Radius", "float", "float"),
                                               _row("Other", 0x50, "Speed", "float", "float")], refused)
    assert p["names"] == {"m_bEnabled"} and "prop:Kid.StartEnabled" in p["proof"]
    assert q["names"] == {"m_nCount"} and not any(x.startswith("prop:") for x in q["proof"])
    assert ("Kid", 0x50) not in proposals and proposals[("Other", 0x50)]["names"] == {"m_fSpeed"}
    assert refused == ["Kid+0x40: its reader fills it with the int property Count (int16); ['m_nCount'] (int32), "
                       "from the other rules, stays",
                       "Kid+0x50: its reader fills it with the property ['m_fRadius'], a name Base+0x20 has"]


def test_a_prop_proof_is_checked():
    """A `prop:` proof must be a field a reader fills with the property, at a byte of the member."""
    layout = Layout({n: {"parent": c["parent"], "size": c["size"]} for n, c in LINE.items()}, {"Base": False})
    index = proof_index([_row("Kid", 0x30, "LookAtLocked", "bool", "uint8")])
    member = {"offset": "0x30", "name": "m_bLookAtLocked", "type": "uint8", "status": "MEASURED", "evidence": "x",
              "proof": ["prop:Kid.LookAtLocked"]}
    got, errs = check({"classes": {"Kid": {"members": [member]}}}, layout, index)
    assert errs == [] and [m.name for m in got["Kid"]] == ["m_bLookAtLocked"]
    _got, errs = check({"classes": {"Kid": {"members": [dict(member, offset="0x31")]}}}, layout, index)
    assert errs == ["Kid.members[0]: m_bLookAtLocked: proof 'prop:Kid.LookAtLocked': the binding never touches "
                    "[0x31, 0x32) on self"]
    _got, errs = check({"classes": {"Kid": {"members": [dict(member, proof=["prop:Kid.Other"])]}}}, layout, index)
    assert errs == ["Kid.members[0]: m_bLookAtLocked: proof 'prop:Kid.Other': no such property a reader fills"]


# -- the committed data --------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _properties(build):
    with open(os.path.join(ROOT, "data", build, "arguments.json"), encoding="utf-8") as f:
        return json.load(f)["properties"]


def test_the_data_names_fields_by_property():
    """arguments.json's properties, measured 2026-12-20: the same 174 fields on both builds, and the
    same refusals but for addresses; the machinery found by shape on each."""
    steam, gog = _properties("steam-1.21"), _properties("gog-1.21")
    assert len(steam["rows"]) == 174 and neutral(steam["rows"]) == neutral(gog["rows"])
    assert collections.Counter(r["type"] for r in steam["rows"]) == {"bool": 73, "record": 56, "float": 34, "int": 11}

    def masked(p):
        return sorted(re.sub(r"0x[0-9a-f]{5,}", "X", r) for r in p["refused"])
    assert masked(steam) == masked(gog)
    for p, hashed, lookup in ((steam, "0x423e70", "0x25180c"), (gog, "0x4373a0", "0x10d754")):
        m = p["machinery"]
        assert (m["hash"], m["lookup"], m["key_makers"], m["record_lookups"], m["create"]) == (hashed, lookup, 19, 195, 78)


# -- against the Steam exe -----------------------------------------------------------------------
def test_the_properties_of_the_steam_exe(steam_flow):
    """Read from the exe as the generator reads them (2026-12-20): the machinery by shape; LookAtTrigger's
    reader hands its cores one frame slot, its key stored there after the `lea` of its address; the
    AINode classes' creation hands slot 0x23 the create struct (AINodeBattle's reader 0x528D4C reads
    [rdx + 0x198]); LightBase's reader calls a small getter (0x1BEBD1C: a key provider, then GetFloat);
    DynamicOffMeshLink's a getter returning MovementType's record; and the refusals report B pinned."""
    from sdkgen import propnames
    from sdkgen.fills import base_of_classes
    with open(os.path.join(ROOT, "data", "steam-1.21", "classes.json"), encoding="utf-8") as f:
        classes = json.load(f)["classes"]
    af = steam_flow.af
    got = propnames.read(af.r, af.fg, classes, base_of_classes({c["name"]: c for c in classes}), af.param_reads)
    m = got["machinery"]
    assert (m["hash"], m["lookup"], m["key_makers"], m["record_lookups"], m["create"]) == ("0x423e70", "0x25180c", 19, 195, 78)
    assert m["cores"] == {"bool": "0x1157114", "float": "0x115b43c", "int": "0x1169594", "string": "0x115a54c"}
    assert m["cut"] == []                        # CPlayerObj's 0x4CD070 needs more than retpaths' 400 visits
    rows = {(r["class"], r["offset"]): (r["property"], r["type"]) for r in got["rows"]}
    assert len(rows) == 174
    assert {k: rows.get(k) for k in [("LookAtTrigger", "0x1a8"), ("LookAtTrigger", "0x1cc"), ("LookAtTrigger", "0x1cd"),
                                      ("LookAtTrigger", "0x1ce"), ("LookAtTrigger", "0x1cf")]} == {
        ("LookAtTrigger", "0x1a8"): ("LineOfSightRadius", "float"), ("LookAtTrigger", "0x1cc"): ("LookAtLocked", "bool"),
        ("LookAtTrigger", "0x1cd"): ("LookAwayLocked", "bool"), ("LookAtTrigger", "0x1ce"): ("StartEnabled", "bool"),
        ("LookAtTrigger", "0x1cf"): ("IgnoreWorldInVisionMode", "bool")}
    assert [rows.get(k) for k in [("AISpawnerAmbientSet", "0x25a"), ("AISpawnerAmbientSet", "0x1b8"),
                                  ("AISpawnerAmbientBase", "0x158"), ("AINodeBattle", "0x578"), ("AINodeBattle", "0x59c"),
                                  ("LightBase", "0x140"), ("LightBase", "0x144"), ("DynamicOffMeshLink", "0x170")]] == [
        ("DisableOnScenarioSpawn", "bool"), ("ScenarioSetup", "record"), ("Area", "record"), ("SetupRecord", "record"),
        ("CaptureNumber", "int"), ("LightRadius", "float"), ("IntensityScale", "float"), ("MovementType", "record")]
    refused = got["refused"]
    for r in ["Camera +0x130 FovY: the property fills 3 fields of the class",
              "AINodeAbstract +0x16c: a value made from StartDisabled, not the property itself",
              "AINodeUsableAbstract +0x230 AllowOvershoot: only a subclass's method fills it (AINodeSmartObject)",
              "AISpawnerAmbientSet +0x150: a value made from OptionalMinDistance, not the property itself",
              "Quest +0x268 AreaOverrideRecord: the store at 0x19f7c17 does not follow the getter on every path",
              "AINodeSet +0x140 SmartObjectOverride: the store at 0x73e014 does not follow the getter on every path",
              "CPlayerObj +0x2eb8 DisableDistance: read from another record than the object's own (0x2b3b74)",
              "Prop +0x130 MoveToFloor: 0x6dafae0 stores over the field again",
              "ScenarioOverrideVolume +0x15b RemoveLocalAI: 0x1ab54b4 stores over the field again"]:
        assert r in refused


# -- the engine's creation routine (what the rule takes as the object's record) ----------------------
def _creation(build, start):
    """The creation routine's instructions, as text, straight from its start."""
    from capstone import CS_ARCH_X86, CS_MODE_64, Cs
    from sdkgen.builds import find_exe
    from sdkgen.pe import PEImage
    import pytest
    path, why = find_exe(build)
    if path is None:
        pytest.skip(why)
    pe = PEImage(path)
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    return [f"{i.mnemonic} {i.op_str}" for i in md.disasm(pe.read(start, 0x1C0), start)]


def _creation_says(text):
    """It keeps the create params in rdi, hands them to slot 0xC (`[[obj] + 0x60]`), copies their +0x198
    (the property record) into the object's +0x50, and calls slot 0xD (`+ 0x68`) where ClassDef's byte
    at +0x28 is 1 (ClassDef m_bCreateHook)."""
    joined = " | ".join(text)
    assert "mov rdi, rdx" in text
    assert "mov rdx, rdi | mov rcx, rbx | call qword ptr [r8 + 0x60]" in joined
    assert "mov rax, qword ptr [rdi + 0x198] | mov qword ptr [rbx + 0x50], rax" in joined
    assert "cmp byte ptr [rax + 0x28], 1" in text and "call qword ptr [rax + 0x68]" in text


def test_the_steam_creation_routine():
    _creation_says(_creation("steam-1.21", 0x1CD454))


def test_the_gog_creation_routine():
    _creation_says(_creation("gog-1.21", 0x371638))
