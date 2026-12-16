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
G_CTOR, G_DTOR, GUARDED, GUARDED_WRONG, TAILFREE, SWITCHY, COOKIE, VIA_COOKIE, HOOKCALL = (
    0x1E00, 0x1F00, 0x2000, 0x2100, 0x2200, 0x2300, 0x2400, 0x2500, 0x2600)
R3, R2, R1, RF = 0x2700, 0x2780, 0x2800, 0x2880


def asm(at, *parts):
    """Bytes for a function at `at`: raw bytes, or ("call" | "jmp", target) with the offset filled in."""
    out = b""
    for p in parts:
        if isinstance(p, tuple):
            out += (call if p[0] == "call" else jmp)(at + len(out), p[1])
        else:
            out += p
    return out


H = bytes.fromhex
# the stack guard, as measured: [frame+8] = L; [frame+4] = ((top - base) >> 4) - r8d + r9d
GUARD_CTOR_BODY = H("48895108" "488b4248" "482b4250" "48c1f804" "8901" "4429c0" "4401c8" "894104") + RET
# its destructor: L from [frame+8]; skip if the status at +0xBC is the error status; move the top
GUARD_DTOR_BODY = H("4c8b4108" "4181b8bc0000000cfeffff" "7404" "49014048") + RET


def guarded(at, results, inner):
    """push rbx; sub rsp, 0x30; build a guard (0, results) at [rsp+0x20]; inner; destroy it."""
    return asm(at, H("53" "4883ec30" "4889cb" "4889ca" "488d4c2420" "4531c0" "41b9") + results.to_bytes(4, "little"),
               ("call", G_CTOR), H("4889d9"), *inner, H("488d4c2420"), ("call", G_DTOR),
               H("4883c430" "5b"), RET)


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
        G_CTOR: GUARD_CTOR_BODY,
        G_DTOR: GUARD_DTOR_BODY,
        # a guard (0 args, 1 result) around a call this module cannot follow: call [rbx + 0x10]
        GUARDED: guarded(GUARDED, 1, [H("ff5310")]),
        # a guard (0, 0) around a push: the handler control must see the push
        GUARDED_WRONG: guarded(GUARDED_WRONG, 0, [("call", PUSH)]),
        # the allocator's tail call: G = [L+0x10]; rcx = [G+8]; jmp [G] (no Lua state passed)
        TAILFREE: H("488b4110" "488b4808" "ff20"),
        # an indexed jump with no Lua state in the argument registers: may be a switch
        SWITCHY: H("488b4110" "31c9" "ff24c2"),
        # __security_check_cookie's shape; its failure path would push through rdx
        COOKIE: asm(COOKIE, H("483b0d00000000" "7501"), RET, ("jmp", PUSH_RDX)),
        VIA_COOKIE: asm(VIA_COOKIE, H("4889ca" "31c9"), ("call", COOKIE), RET),
        # the GC hook: rax = [gc + 0x128]; rcx = [gc + 0x50]; call rax (the Lua state in rdx)
        HOOKCALL: H("488b8128010000" "488b4950" "ffd0") + RET,
        # a raiser three calls down: R3 traps; R2 and R1 return only if their callee does
        R3: INT3,
        R2: asm(R2, ("call", R3), RET),
        R1: asm(R1, ("call", R2), RET),
        RF: asm(RF, ("call", R1), ("call", PUSH), RET),
        VIA_THUNK: call(VIA_THUNK, THUNK) + RET,
        RESTORE: SAVE_TOP + call(RESTORE + 4, PUSH) + RESTORE_TOP + RET,  # re-stores the old top
    }
    return f


class _PE:
    image_base = BASE

    def __init__(self, funcs):
        self.code = bytearray(b"\xcc" * 0x2000)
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

    def text(at):
        return [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(funcs[at], BASE + at)]
    assert text(G_CTOR) == ["mov qword ptr [rcx + 8], rdx", "mov rax, qword ptr [rdx + 0x48]",
                            "sub rax, qword ptr [rdx + 0x50]", "sar rax, 4", "mov dword ptr [rcx], eax",
                            "sub eax, r8d", "add eax, r9d", "mov dword ptr [rcx + 4], eax", "ret"]
    assert text(G_DTOR) == ["mov r8, qword ptr [rcx + 8]", "cmp dword ptr [r8 + 0xbc], 0xfffffe0c",
                            f"je {BASE + G_DTOR + 21:#x}", "add qword ptr [r8 + 0x48], rax", "ret"]
    assert text(GUARDED) == ["push rbx", "sub rsp, 0x30", "mov rbx, rcx", "mov rdx, rcx", "lea rcx, [rsp + 0x20]",
                             "xor r8d, r8d", "mov r9d, 1", f"call {BASE + G_CTOR:#x}", "mov rcx, rbx",
                             "call qword ptr [rbx + 0x10]", "lea rcx, [rsp + 0x20]", f"call {BASE + G_DTOR:#x}",
                             "add rsp, 0x30", "pop rbx", "ret"]
    assert text(GUARDED_WRONG)[6:10] == ["mov r9d, 0", f"call {BASE + G_CTOR:#x}", "mov rcx, rbx",
                                         f"call {BASE + PUSH:#x}"]
    assert text(TAILFREE) == ["mov rax, qword ptr [rcx + 0x10]", "mov rcx, qword ptr [rax + 8]",
                              "jmp qword ptr [rax]"]
    assert text(SWITCHY) == ["mov rax, qword ptr [rcx + 0x10]", "xor ecx, ecx", "jmp qword ptr [rdx + rax*8]"]
    assert text(RF) == [f"call {BASE + R1:#x}", f"call {BASE + PUSH:#x}", "ret"]
    assert text(COOKIE) == ["cmp rcx, qword ptr [rip]", f"jne {BASE + COOKIE + 10:#x}", "ret",
                            f"jmp {BASE + PUSH_RDX:#x}"]
    assert text(VIA_COOKIE) == ["mov rdx, rcx", "xor ecx, ecx", f"call {BASE + COOKIE:#x}", "ret"]
    assert text(HOOKCALL) == ["mov rax, qword ptr [rcx + 0x128]", "mov rcx, qword ptr [rcx + 0x50]",
                              "call rax", "ret"]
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
    assert se.effect(0x4081E4, "rcx", DEPTH, True) == frozenset({1})   # lua_getfield: its key push counts
    assert se.effect(0x408300) == frozenset({1})                        # lua_pushlstring, string interning
    assert se.effect(0x564708, "rcx", DEPTH, True) == frozenset({0})   # lua_tolstring: converts in place
    assert se.effect(0x407B80) == frozenset({-1})                       # the string fetch
    assert se.effect(0x4FDF5C) == frozenset({1})                        # an object push: its guard (0, 1)
    assert se.effect(0x1D0B7FC) == frozenset({1})                       # lua_pushfstring's shape
    assert se.is_guard_ctor(0x407FC0) and se.is_guard_ctor(0x500930)    # the guard, and the argument check
    assert se.is_guard_dtor(0x407F68) and not se.is_guard_ctor(0x4081E4)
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
    assert (ctl_a["checked"], ctl_a["unknown"], ctl_a["never_return"], ctl_a["mismatched"]) == \
        (1547, 25, ["System:ForceAISpawnWithName"], [])


def test_guard_recognizers(synthetic):
    assert synthetic.is_guard_ctor(G_CTOR) and not synthetic.is_guard_ctor(PUSH)
    assert synthetic.is_guard_dtor(G_DTOR) and not synthetic.is_guard_dtor(G_CTOR)


def test_guard_sets_the_top_whatever_happens_inside(synthetic):
    """The destructor leaves results - args, even after a call this module cannot follow."""
    assert synthetic.effect(GUARDED) == frozenset({1})
    assert synthetic.effect(GUARDED_WRONG) == frozenset({0})
    # without its own guard, the unknown call leaves the effect unknown
    assert synthetic.effect(GUARDED, own_guards=False) is None


def test_control_ignores_the_handlers_own_guard(synthetic):
    """A handler whose code pushes one more than it declares is caught, though its guard would fix it."""
    binds = [{"class": "X", "member": "Wrong", "handler": hex(GUARDED_WRONG), "lua_args": 0, "lua_results": 0}]
    assert handler_control(synthetic, binds)["mismatched"] == ["X:Wrong moves [1], declares 0"]


def test_pointer_jump_is_a_tail_call_and_a_switch_is_not(synthetic):
    assert synthetic.effect(TAILFREE) == frozenset({0})      # the allocator: no Lua state passed
    assert synthetic.effect(SWITCHY) is None


def test_raise_is_known_with_little_depth_left(synthetic):
    """Whether a callee returns is a property of the callee: asked with a full budget, even when
    the caller has one level of depth left. R1 raises only three calls down."""
    assert synthetic.raises(R1)
    assert synthetic.effect(RF, "rcx", 1) == frozenset()


def test_cookie_check_never_touches_the_state(synthetic):
    """A stale copy of the Lua state in rdx does not make __security_check_cookie a push."""
    assert synthetic.effect(VIA_COOKIE) == frozenset({0})


def test_gc_hook_is_balanced(synthetic):
    assert synthetic.effect(HOOKCALL, "rdx") == frozenset({0})


def test_control_catches_a_wrong_effect(synthetic):
    """A handler that pushes one slot but declares no results must be reported."""
    binds = [{"class": "X", "member": "Pushes", "handler": hex(PUSH), "lua_args": 0, "lua_results": 0},
             {"class": "X", "member": "Fine", "handler": hex(PUSH), "lua_args": 0, "lua_results": 1}]
    ctl = handler_control(synthetic, binds)
    assert (ctl["checked"], ctl["mismatched"]) == (2, ["X:Pushes moves [1], declares 0"])
