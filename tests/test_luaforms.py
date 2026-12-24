# SPDX-License-Identifier: MIT
"""What a fetch through calls accepts and what a push through calls pushes (sdkgen/luaforms.py).

Without an exe: type predicates, a type gate and a slot built on the stack, hand-assembled
and checked against capstone first, then read by the real code. Against the Steam exe: the
values measured 2026-12-15, the same on GOG at its own addresses (the build comparison holds
every field of every helper to that).
"""

import copy
import types

import pytest

from sdkgen import luaforms as lf
from sdkgen import luahelpers as lh
from sdkgen.emulate import Emu, EmuError
from sdkgen.insns import Decoder
from test_database import BY_HASH

BASE = 0x140000000
H = bytes.fromhex
RET, INT3 = b"\xc3", b"\xcc"


def rel(op, at, target):
    return op + (target - (at + len(op) + 4)).to_bytes(4, "little", signed=True)


def asm(at, *parts):
    """Bytes at `at`: raw bytes, or ("call" | "jmp" | "jne" | "je", target) with the offset filled in."""
    ops = {"call": b"\xe8", "jmp": b"\xe9", "jne": b"\x0f\x85", "je": b"\x0f\x84"}
    out = b""
    for p in parts:
        out += rel(ops[p[0]], at + len(out), p[1]) if isinstance(p, tuple) else p
    return out


# the slot at index -1 (rdx = -1, the Lua state in rcx), or 0 when that is below the base
SLOT_OF = H("488b4148" "4863d2" "48c1e204" "4801d0" "483b4150")     # rax = top + 16 * idx; cmp rax, base
PRED_TABLE, PRED_NIL, NOT_PRED, RAISER, NORET, GATE, TEMP_PUSH, SLOT_PRED = (
    0x1000, 0x1100, 0x1200, 0x1300, 0x1380, 0x1400, 0x1600, 0x1700)
FILL, SEARCH, FETCH = 0x1800, 0x1840, 0x1880          # and the fetches that are none, 0x40 apart from FETCH on
NO_FETCH = {"another's category": ("4889D3", "4C89C3"), "another buffer": ("4889DA488D4C2440", "4889DA488D4C2430"),
            "what the search returns is lost": ("4883C4205BC3", "31C04883C4205BC3"), "not the Lua state": ("4889CA", "4C89CA")}


def _gate():
    """The struct fetch's filler: (pair, L in rdx); its read path at +0x40, its error path at +0x50.
    As in the engine, the raising call is followed by a jump to the epilogue, not by a trap."""
    head = asm(GATE, H("53" "4883ec20" "4889d3" "4889d9" "83caff"), ("call", PRED_TABLE), H("85c0"),
               ("jne", GATE + 0x40), H("4889d9" "83caff"), ("call", PRED_NIL), H("85c0"),
               ("je", GATE + 0x50), H("48834348f0" "4883c420" "5b"), RET)
    body = head + INT3 * (0x40 - len(head)) + H("48834348f0" "4883c420" "5b") + RET
    return body + INT3 * (0x50 - len(body)) + asm(GATE + 0x50, ("call", RAISER), ("jmp", GATE + 0x33))


def _fetch(at, old="", new="", find=SEARCH):
    """rax = find(fill(&pair, L), the category in rdx)"""
    a, b = "53" "4883EC20" "4889D3" "4889CA" "488D4C2440", "4889DA" "488D4C2440"
    return asm(at, H(a.replace(old, new) if old else a), ("call", FILL), H(b.replace(old, new) if old else b), ("call", find),
               H("4883C4205BC3".replace(old, new) if old else "4883C4205BC3"))


def _functions():
    return {
        # a record fetch: a reference filled, and what a search of a category finds by it (tests/test_database.py)
        FILL: H("832100" "83610400" "4889C8") + RET, SEARCH: H(BY_HASH), FETCH: _fetch(FETCH),
        **{FETCH + 0x40 * (k + 1): _fetch(FETCH + 0x40 * (k + 1), *x) for k, x in enumerate(NO_FETCH.values())},
        FETCH + 0x40 * (len(NO_FETCH) + 1): _fetch(FETCH + 0x40 * (len(NO_FETCH) + 1), find=FILL),
        # 1 for a table or a struct (5, 12), else 0; 0 when the index has no slot
        PRED_TABLE: SLOT_OF + H("720f" "8b00" "83e00f" "83f805" "7408" "83f80c" "7403" "31c0") + RET
        + H("b801000000") + RET,
        # 1 for nil (tag 0): test byte [slot], 0xf; sete
        PRED_NIL: SLOT_OF + H("720c" "4889c2" "31c0" "f6020f" "0f94c0") + RET + H("31c0") + RET,
        # lua_type's shape: returns the tag itself, not 0 or 1
        NOT_PRED: SLOT_OF + H("7206" "8b00" "83e00f") + RET + H("31c0") + RET,
        NORET: RET,
        RAISER: asm(RAISER, ("call", NORET), INT3),
        # the struct fetch's filler: table or struct -> read; else nil -> zero; else raise
        GATE: _gate(),
        # lua_createtable's shape: the slot built at [rsp + 0x20], then copied to the top
        TEMP_PUSH: H("4883ec38" "488b4148" "c744242005000000" "0f10442420" "0f1100" "4883c010"
                     "48894148" "4883c438") + RET,
        # the tail form: a slot pointer in rcx; 1 for a table or a struct
        SLOT_PRED: H("8b01" "83e00f" "83f805" "7408" "83f80c" "7403" "31c0") + RET + H("b801000000") + RET,
    }


class _PE:
    image_base = BASE

    def __init__(self, funcs):
        self.code = bytearray(b"\xcc" * 0x1000)
        self.spans = sorted((at, at + len(body)) for at, body in funcs.items())
        for at, body in funcs.items():
            self.code[at - 0x1000:at - 0x1000 + len(body)] = body

    def read(self, rva, n):
        lo = rva - 0x1000
        return bytes(self.code[lo:lo + n]) if 0 <= lo < len(self.code) else b""

    def is_exec(self, rva):
        return 0 <= rva - 0x1000 < len(self.code)

    def function_of(self, rva):
        """Each synthetic function is one span, as .pdata gives it."""
        return next((s for s in self.spans if s[0] <= rva < s[1]), None)


@pytest.fixture(scope="module")
def synthetic():
    funcs = _functions()
    md = Decoder()

    def text(at, n=None):
        out = [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(funcs[at], BASE + at)]
        return out if n is None else out[:n]
    assert text(PRED_TABLE) == ["mov rax, qword ptr [rcx + 0x48]", "movsxd rdx, edx", "shl rdx, 4", "add rax, rdx",
                                "cmp rax, qword ptr [rcx + 0x50]", f"jb {BASE + PRED_TABLE + 0x23:#x}",
                                "mov eax, dword ptr [rax]", "and eax, 0xf", "cmp eax, 5",
                                f"je {BASE + PRED_TABLE + 0x26:#x}", "cmp eax, 0xc", f"je {BASE + PRED_TABLE + 0x26:#x}",
                                "xor eax, eax", "ret", "mov eax, 1", "ret"]
    assert text(PRED_NIL)[5:] == [f"jb {BASE + PRED_NIL + 0x20:#x}", "mov rdx, rax", "xor eax, eax",
                                  "test byte ptr [rdx], 0xf", "sete al", "ret", "xor eax, eax", "ret"]
    assert text(NOT_PRED)[5:] == [f"jb {BASE + NOT_PRED + 0x1a:#x}", "mov eax, dword ptr [rax]", "and eax, 0xf",
                                  "ret", "xor eax, eax", "ret"]
    gate = [f"{i.address - BASE - GATE:#x} {i.mnemonic} {i.op_str}".strip()
            for i in md.disasm(funcs[GATE], BASE + GATE) if i.mnemonic != "int3"]
    assert gate == ["0x0 push rbx", "0x1 sub rsp, 0x20", "0x5 mov rbx, rdx", "0x8 mov rcx, rbx",
                    "0xb or edx, 0xffffffff", f"0xe call {BASE + PRED_TABLE:#x}", "0x13 test eax, eax",
                    f"0x15 jne {BASE + GATE + 0x40:#x}", "0x1b mov rcx, rbx", "0x1e or edx, 0xffffffff",
                    f"0x21 call {BASE + PRED_NIL:#x}", "0x26 test eax, eax", f"0x28 je {BASE + GATE + 0x50:#x}",
                    "0x2e add qword ptr [rbx + 0x48], -0x10", "0x33 add rsp, 0x20", "0x37 pop rbx", "0x38 ret",
                    "0x40 add qword ptr [rbx + 0x48], -0x10", "0x45 add rsp, 0x20", "0x49 pop rbx", "0x4a ret",
                    f"0x50 call {BASE + RAISER:#x}", f"0x55 jmp {BASE + GATE + 0x33:#x}"]
    assert text(TEMP_PUSH) == ["sub rsp, 0x38", "mov rax, qword ptr [rcx + 0x48]", "mov dword ptr [rsp + 0x20], 5",
                               "movups xmm0, xmmword ptr [rsp + 0x20]", "movups xmmword ptr [rax], xmm0",
                               "add rax, 0x10", "mov qword ptr [rcx + 0x48], rax", "add rsp, 0x38", "ret"]
    assert text(SLOT_PRED) == ["mov eax, dword ptr [rcx]", "and eax, 0xf", "cmp eax, 5",
                               f"je {BASE + SLOT_PRED + 0x12:#x}", "cmp eax, 0xc", f"je {BASE + SLOT_PRED + 0x12:#x}",
                               "xor eax, eax", "ret", "mov eax, 1", "ret"]
    reader = types.SimpleNamespace(pe=_PE(funcs), md=md, entries=set(funcs))
    return lh.HelperReader(reader)


def test_a_predicate_is_run_once_per_tag(synthetic):
    assert lf.predicate_tags(synthetic, PRED_TABLE) == frozenset({5, 12})
    assert lf.predicate_tags(synthetic, PRED_NIL) == frozenset({0})
    assert lf.predicate_tags(synthetic, SLOT_PRED, at_slot=True) == frozenset({5, 12})


def test_a_function_returning_the_tag_is_no_predicate(synthetic):
    """lua_type's shape returns 2, 3... : a predicate returns only 0 or 1."""
    assert lf.predicate_tags(synthetic, NOT_PRED) is None
    assert lf.predicate_tags(synthetic, RAISER) is None             # it calls


def test_a_gate_keeps_the_tags_of_the_returning_paths(synthetic):
    """Table or struct: read; else nil: zero; else raise. So 0, 5 and 12, and nothing else."""
    assert lf.accepts(synthetic, GATE, "rdx") == frozenset({0, 5, 12})


def test_a_slot_built_on_the_stack_is_a_push(synthetic):
    """lua_createtable's shape: the tag stored into a stack temporary, copied whole to the top."""
    assert lf.direct_tag(synthetic, TEMP_PUSH) == 5


def test_a_record_fetch(synthetic):
    """(L, a category in rdx): it returns the category's record that the reference it reads from L names, by a function that finds each record of a
    made-up category. Not one of another category, by another buffer, nor where it returns something else or reads something else than L."""
    assert lf.record_fetch(synthetic, FETCH) == {"c_type": "db::Record*", "form": "record", "category": "rdx"}
    for k, why in enumerate([*NO_FETCH, "what it calls finds nothing"]):
        assert lf.record_fetch(synthetic, FETCH + 0x40 * (k + 1)) is None, why
    assert lf.record_fetch(synthetic, FILL) is lf.record_fetch(synthetic, GATE) is None


def test_the_emulator_refuses_what_it_was_not_given(synthetic):
    emu = Emu(synthetic.pe, synthetic.r.md)
    emu.reg["rcx"] = 0x100000
    with pytest.raises(EmuError):
        emu.run(PRED_TABLE)                     # reads [rcx + 0x48], which nobody gave it


def _entry(**extra):
    return {"helper": "0x10", "users": 2, "kind": "push", "tag": 7, "lua_type": "userdata",
            "c_type": "BaseClass*", "register": "r8", "slots": [1], "through_calls": True, **extra}


def test_the_build_comparison_holds_every_field():
    """A form, a class-name register or an element that differs between builds is a difference."""
    a = _entry(form="object", class_name="rdx", element={"stride": 40, "offset": 32})
    for key, value in (("form", "record"), ("class_name", "r9"), ("element", {"stride": 40, "offset": 24})):
        b = copy.deepcopy(a)
        b[key] = value
        b["helper"], b["users"] = "0x20", 9                 # the build's own address and count do not count
        assert lh.neutral(a) != lh.neutral(b), key
    b = copy.deepcopy(a)
    b["helper"], b["users"] = "0x20", 9
    assert lh.neutral(a) == lh.neutral(b)


# -- measured on the Steam exe ----------------------------------------------------------------


@pytest.fixture(scope="module")
def steam_forms(steam_table):
    from sdkgen.bindings import BindingReader
    reader = BindingReader(steam_table)
    reader.read()
    hr = lh.HelperReader(reader)
    hr.type_check(0x564AF0, ("imm", 1))          # the names table, as classify_helpers learns it
    return hr


def test_engine_predicates(steam_forms):
    hr = steam_forms
    assert lf.predicate_tags(hr, 0x1159390) == frozenset({5, 12})      # a thunk to 0x564BE8
    assert lf.predicate_tags(hr, 0x5644D4) == frozenset({0})           # lua_isnil
    assert lf.predicate_tags(hr, 0x564CA8) == frozenset({2, 7})        # lua_isuserdata
    assert lf.predicate_tags(hr, 0x564C90, at_slot=True) == frozenset({5, 12})
    assert lf.predicate_tags(hr, 0x564B2C) is None                     # lua_type


def test_struct_fetch_accepts_a_record_reference_or_nil(steam_forms):
    """0x407BAC -> 0x407FF8 -> 0x4092D4: a table or a struct is read, nil gives a null record."""
    assert lf.accepts(steam_forms, 0x407BAC) == frozenset({0, 5, 12})
    assert lf.lua_type(steam_forms, [0, 5, 12]) == "nil, table or struct"


def test_slots_built_on_the_stack(steam_forms):
    hr = steam_forms
    assert lf.direct_tag(hr, 0x566590) == 5          # lua_createtable
    assert lf.direct_tag(hr, 0x1D0B820) == 4         # lua_pushfstring's body
    assert lf.direct_tag(hr, 0x408300) == 4          # lua_pushlstring
    assert lf.first_tag(hr, 0xF778A0) == 7           # the script userdata: a full userdata first


OBJECT = {"tag": 7, "lua_type": "userdata", "c_type": "BaseClass*", "register": "r8", "form": "object",
          "class_name": "rdx", "otherwise": "None"}


def test_push_forms(steam_forms):
    hr = steam_forms
    for fn in (0x4FDF5C, 0x79FC30, 0x4079FC):        # three copies of the object push
        assert lf.push_form(hr, fn) == OBJECT, hex(fn)
    assert lf.push_form(hr, 0x4FFC8C) == {"tag": 5, "lua_type": "table", "c_type": "db::Record*", "register": "rdx",
                                          "form": "record", "metatable": "WBRecordMT"}
    assert lf.push_form(hr, 0x115D200) == {
        "tag": None, "tags": [5, 12], "lua_type": "table or struct", "c_type": "void*", "register": "rdx",
        "form": "list", "list": "WBLinkedList", "element": {"stride": 40, "offset": 32, "class_name": "GameBase"}}
    assert lf.push_form(hr, 0x1D0B7FC) == {"tag": 4, "lua_type": "string", "c_type": "const char*",
                                           "register": "rdx", "form": "format"}
    assert lf.push_form(hr, 0x1159618) is None       # lua_pushboolean: a direct push, no form
