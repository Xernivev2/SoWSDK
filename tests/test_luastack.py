# SPDX-License-Identifier: MIT
"""Stack effects across calls (sdkgen/luastack.py, roadmap 1.2 part 2).

Without an exe: each rule on a few hand-assembled functions, decoded by the
real reader (every snippet is checked against capstone first). Against the
Steam exe: values measured 2026-12-15, the same on GOG at its own addresses.
"""

import json
import os
import types

import pytest
from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.luahelpers import HelperReader
from sdkgen.luastack import DEPTH, handler_control

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x140000000

# -- hand-assembled functions -----------------------------------------------------------
LOAD_TOP = bytes.fromhex("488b4148")         # mov rax, qword ptr [rcx + 0x48]
ADD_16 = bytes.fromhex("4883c010")           # add rax, 0x10
STORE_TOP = bytes.fromhex("48894148")        # mov qword ptr [rcx + 0x48], rax
POP_TOP = bytes.fromhex("48834148f0")        # add qword ptr [rcx + 0x48], -0x10
SAVE_TOP = bytes.fromhex("488b5948")         # mov rbx, qword ptr [rcx + 0x48]  (kept across a call)
RESTORE_TOP = bytes.fromhex("48895948")      # mov qword ptr [rcx + 0x48], rbx
RET, INT3 = b"\xc3", b"\xcc"
PUSH_VIA_RDX = bytes.fromhex("488b42484883c01048894248")   # the same push, the Lua state in rdx
TO_TABLE_ACCESS = bytes.fromhex("4889ca488d4c2420")        # mov rdx, rcx ; lea rcx, [rsp + 0x20]
API_PROLOGUE = bytes.fromhex("b8f0d8ffff39c2")   # mov eax, 0xffffd8f0 ; cmp edx, eax


def call(at, target):
    return b"\xe8" + (target - (at + 5)).to_bytes(4, "little", signed=True)


def jmp(at, target):
    return b"\xe9" + (target - (at + 5)).to_bytes(4, "little", signed=True)


PUSH, CALLER, RAISER, NORET, MAYBE, API, VIA_API, THUNK, VIA_THUNK, RESTORE = (
    0x1000, 0x1100, 0x1200, 0x1300, 0x1400, 0x1500, 0x1600, 0x1700, 0x1800, 0x1900)
PUSH_RDX, TABLE_API, VIA_TABLE_API, TABLE_NOT_API = 0x1A00, 0x1B00, 0x1C00, 0x1D00


def _functions():
    f = {
        PUSH: LOAD_TOP + ADD_16 + STORE_TOP + RET,                       # pushes one slot
        CALLER: call(CALLER, PUSH) + call(CALLER + 5, PUSH) + POP_TOP + RET,   # +1 +1 -1
        NORET: RET,
        RAISER: call(RAISER, NORET) + INT3,                               # call; int3: never returns
        # test edx, edx ; je over the call ; call RAISER ; ret: returns when edx is zero
        MAYBE: bytes.fromhex("85d27405") + call(MAYBE + 4, RAISER) + RET,
        API: API_PROLOGUE + call(API + 7, PUSH) + RET,                    # an API entry calling a push
        VIA_API: call(VIA_API, API) + RET,
        PUSH_RDX: PUSH_VIA_RDX + RET,
        # an API entry calling in the VM's table-access shape: a frame buffer in rcx, L in rdx
        TABLE_API: API_PROLOGUE + TO_TABLE_ACCESS + call(TABLE_API + 15, PUSH_RDX) + RET,
        VIA_TABLE_API: call(VIA_TABLE_API, TABLE_API) + RET,
        TABLE_NOT_API: TO_TABLE_ACCESS + call(TABLE_NOT_API + 8, PUSH_RDX) + RET,
        THUNK: jmp(THUNK, TABLE_API),
        VIA_THUNK: call(VIA_THUNK, THUNK) + RET,
        RESTORE: SAVE_TOP + call(RESTORE + 4, PUSH) + RESTORE_TOP + RET,  # re-stores the old top
    }
    return f


class _PE:
    image_base = BASE

    def __init__(self, funcs):
        self.code = bytearray(b"\xcc" * 0x1000)
        for at, body in funcs.items():
            self.code[at - 0x1000:at - 0x1000 + len(body)] = body

    def read(self, rva, n):
        lo = rva - 0x1000
        return bytes(self.code[lo:lo + n]) if 0 <= lo < len(self.code) else b""


@pytest.fixture(scope="module")
def synthetic():
    funcs = _functions()
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    pe = _PE(funcs)
    # the encodings say what the tests think they say
    assert [i.mnemonic for i in md.disasm(funcs[PUSH], BASE + PUSH)] == ["mov", "add", "mov", "ret"]
    assert [f"{i.mnemonic} {i.op_str}" for i in md.disasm(API_PROLOGUE, 0)] == \
        ["mov eax, 0xffffd8f0", "cmp edx, eax"]
    assert [i.mnemonic for i in md.disasm(funcs[MAYBE], BASE + MAYBE)] == ["test", "je", "call", "ret"]
    assert [f"{i.mnemonic} {i.op_str}" for i in md.disasm(funcs[RESTORE], BASE + RESTORE)][0::2] == \
        ["mov rbx, qword ptr [rcx + 0x48]", "mov qword ptr [rcx + 0x48], rbx"]
    assert [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(funcs[TABLE_API], BASE + TABLE_API)] == \
        ["mov eax, 0xffffd8f0", "cmp edx, eax", "mov rdx, rcx", "lea rcx, [rsp + 0x20]",
         f"call {BASE + PUSH_RDX:#x}", "ret"]
    assert [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(funcs[PUSH_RDX], BASE + PUSH_RDX)] == \
        ["mov rax, qword ptr [rdx + 0x48]", "add rax, 0x10", "mov qword ptr [rdx + 0x48], rax", "ret"]
    reader = types.SimpleNamespace(pe=pe, md=md, entries=set(funcs))
    return HelperReader(reader).stack


def test_raise_a_call_then_int3_never_returns(synthetic):
    assert synthetic.raises(RAISER) and not synthetic.raises(NORET)


def test_raise_a_conditional_jump_reaches_the_return(synthetic):
    """The taken branch skips the raising call: the function returns."""
    assert not synthetic.raises(MAYBE)


def test_effects_add_up_across_calls(synthetic):
    assert synthetic.effect(PUSH) == frozenset({1})
    assert synthetic.effect(CALLER) == frozenset({1})


def test_a_store_of_an_earlier_top_is_absolute(synthetic):
    """Re-storing the top read before a push undoes the push."""
    assert synthetic.effect(RESTORE) == frozenset({0})


def test_api_entry_follows_its_own_pushes(synthetic):
    """A push an API entry makes through its own call counts (lua_getfield pushes its key so)."""
    assert synthetic.is_api(API) and not synthetic.is_api(PUSH)
    assert synthetic.effect(VIA_API) == frozenset({1})


def test_api_entry_table_access_is_balanced(synthetic):
    """PREMISE: in an API entry, a call with a frame buffer in rcx and L in rdx is balanced..."""
    assert synthetic.effect(VIA_TABLE_API) == frozenset({0})
    # ...and only in an API entry: the same call elsewhere is followed
    assert synthetic.effect(TABLE_NOT_API) == frozenset({1})


def test_a_thunk_to_an_api_entry_is_one(synthetic):
    assert synthetic.thunk(THUNK) == TABLE_API
    assert synthetic.effect(VIA_THUNK) == frozenset({0})


# -- measured on the Steam exe --------------------------------------------------------------


@pytest.fixture(scope="module")
def steam_stack(steam_table):
    from sdkgen.bindings import BindingReader
    reader = BindingReader(steam_table)
    reader.read()
    return reader


def test_raise_measured(steam_stack):
    se = HelperReader(steam_stack).stack
    assert se.raises(0x1D0A230)            # luaD_throw: throw, or panic then a trap
    assert se.raises(0x1D0E190)            # a varargs error: formats, then luaD_throw
    assert not se.raises(0x564AF0)         # luaL_checktype returns on a match
    assert not se.raises(0x1D0B7FC)        # returns: not an error function after all


def test_effects_measured(steam_stack):
    se = HelperReader(steam_stack).stack
    assert se.is_api(0x40894C) and se.thunk(0x1159650) == 0x40894C     # lua_gettable
    assert se.effect(0x40894C, "rcx", DEPTH, True) == frozenset({0})   # its table access: the premise
    assert se.effect(0x4081E4, "rcx", DEPTH, True) is None              # lua_getfield: not wrongly 0
    assert se.effect(0x501444) == frozenset({-1})                       # the bool fetch
    assert se.effect(0x1159618) == frozenset({1})                       # pushboolean
    assert se.effect(0x4092D4, "rdx") == frozenset({-1})                # the table reader
    assert se.effect(0x407BAC) == frozenset({-1})                       # the struct fetch


def test_effects_do_not_depend_on_query_order(steam_stack):
    """Each answer is the same whether helpers or handlers are asked about first."""
    path = os.path.join(ROOT, "data", "steam-1.21")
    with open(os.path.join(path, "bindings.json"), encoding="utf-8") as f:
        binds = json.load(f)["bindings"]
    with open(os.path.join(path, "lua_helpers.json"), encoding="utf-8") as f:
        helpers = [int(h["helper"], 16) for h in json.load(f)["helpers"]]
    a = HelperReader(steam_stack).stack
    first = {h: a.effect(h) for h in helpers}
    ctl_a = handler_control(a, binds)
    b = HelperReader(steam_stack).stack
    ctl_b = handler_control(b, binds)
    second = {h: b.effect(h) for h in reversed(helpers)}
    assert first == second and ctl_a == ctl_b
    assert first[0x407BAC] == frozenset({-1})
    assert (ctl_a["checked"], ctl_a["mismatched"]) == (896, [])


def test_control_catches_a_wrong_effect(synthetic):
    """A handler that pushes one slot but declares no results must be reported."""
    binds = [{"class": "X", "member": "Pushes", "handler": hex(PUSH), "lua_args": 0, "lua_results": 0},
             {"class": "X", "member": "Fine", "handler": hex(PUSH), "lua_args": 0, "lua_results": 1}]
    ctl = handler_control(synthetic, binds)
    assert (ctl["checked"], ctl["mismatched"]) == (2, ["X:Pushes moves [1], declares 0"])
