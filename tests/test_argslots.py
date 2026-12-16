# SPDX-License-Identifier: MIT
"""Whole Lua slots in the argument walk (sdkgen/argslots.py, roadmap 1.4 limit E).

Without an exe: each rule on hand-assembled instructions (checked against capstone first), applied
to a walk state as argflow keeps it. Against the Steam exe: the string rule on the engine's own
copy routine.
"""

import types

import pytest
from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.argflow import ArgFlow, Res
from sdkgen.argvalues import Values
from sdkgen.bindings import L_STATE

BASE = 0x140000000
H = bytes.fromhex


class _PE:
    """An image of hand-assembled code, one import slot and its hint/name."""
    image_base = BASE

    def __init__(self, code, data=None):
        self.code = dict(code)
        self.data = dict(data or {})

    def read(self, rva, n):
        for at, body in list(self.code.items()) + list(self.data.items()):
            if at <= rva < at + len(body):
                return body[rva - at:rva - at + n]
        return b""

    def u64(self, rva):
        raw = self.read(rva, 8)
        return int.from_bytes(raw, "little") if len(raw) == 8 else 0

    def cstr(self, rva, n):
        raw = self.read(rva, n)
        return raw.split(b"\0")[0].decode("latin-1") if raw else None


def _md():
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    return md


def _af(pe=None, se=None):
    """An ArgFlow with no image work done: what the slot rules use of it."""
    af = ArgFlow.__new__(ArgFlow)
    af.r = types.SimpleNamespace(pe=pe or _PE({}), md=_md())
    af.base = BASE
    af.se = se
    af.start_walk()
    return af


def one(code, at=0x1000):
    insn = next(_md().disasm(code, BASE + at))
    return insn


def run(af, st, res, *codes):
    """Apply the slot rules (and, for what they leave, argvalues' arithmetic) instruction by instruction."""
    at = 0x1000
    for code in codes:
        insn = one(code, at)
        m = insn.mnemonic
        if not af.slots_step(insn, m, insn.operands, st, res, at):
            af.arith(insn, m, insn.operands, st)
        at += insn.size


def text(code):
    insn = one(code)
    return f"{insn.mnemonic} {insn.op_str}"


MOVUPS_LOAD = H("0f1040f0")          # movups xmm0, xmmword ptr [rax - 0x10]
MOVUPS_OVER = H("0f1140e0")          # movups xmmword ptr [rax - 0x20], xmm0
MOVUPS_TOP = H("0f1100")             # movups xmmword ptr [rax], xmm0
GSTATE = H("488b4110")               # mov rax, qword ptr [rcx + 0x10]
REGISTRY = H("440f1080d0010000")     # movups xmm8, xmmword ptr [rax + 0x1d0]
TO_FRAME = H("66440f7f442430")       # movdqa xmmword ptr [rsp + 0x30], xmm8
TAG_DWORD = H("c7400805000000")      # mov dword ptr [rax + 8], 5  (the slot at the top - 0x10: its value)
TAG_OVER = H("c740f005000000")       # mov dword ptr [rax - 0x10], 5


def test_the_encodings():
    assert text(MOVUPS_LOAD) == "movups xmm0, xmmword ptr [rax - 0x10]"
    assert text(MOVUPS_OVER) == "movups xmmword ptr [rax - 0x20], xmm0"
    assert text(MOVUPS_TOP) == "movups xmmword ptr [rax], xmm0"
    assert text(GSTATE) == "mov rax, qword ptr [rcx + 0x10]"
    assert text(REGISTRY) == "movups xmm8, xmmword ptr [rax + 0x1d0]"
    assert text(TO_FRAME) == "movdqa xmmword ptr [rsp + 0x30], xmm8"
    assert text(TAG_OVER) == "mov dword ptr [rax - 0x10], 5"


def test_a_slot_copied_over_another_moves_its_entry():
    """lua_insert's and lua_remove's moves: the copy is the slot's entry, and an argument overwritten
    is gone (taken)."""
    af, res = _af(), Res()
    st = {"rcx": L_STATE, "_stk": (1, 2), "rax": ("topv", 0)}
    run(af, st, res, MOVUPS_LOAD, MOVUPS_OVER)
    assert st["xmm0"] == ("slot", 2)
    assert st["_stk"] == (2, 2)
    assert res.taken[1].startswith("overwritten at")


def test_a_copy_stored_at_the_top_is_pushed_as_its_entry():
    """lua_pushvalue: a push record's copy is that record again; an argument's is a record of its own."""
    af, res = _af(), Res()
    rec = af.pushed({"by": "0x1234"})
    st = {"rcx": L_STATE, "_stk": (1, rec), "rax": ("topv", 0)}
    run(af, st, res, MOVUPS_LOAD, MOVUPS_TOP)
    assert st["_slot"] == {"copy": ("slot", rec)}
    assert af.copy_entry(("slot", rec)) == rec
    arg = af.copy_entry(("slot", 1))
    assert arg != 1 and af.records(arg) == [{"by": "argument", "value": ("arg", 1, None, (), 8, ())}]


def test_a_tag_stored_alone_over_a_slot_is_a_store():
    af, res = _af(), Res()
    rec = af.pushed({"by": "0x1234"})
    st = {"rcx": L_STATE, "_stk": (rec,), "rax": ("topv", 0)}
    run(af, st, res, TAG_OVER)
    assert af.records(st["_stk"][0])[0]["by"] == "store" and af.records(st["_stk"][0])[0]["tag"] == 5


def test_the_registry_is_a_slot_of_its_own():
    """[[L + 0x10] + 0x1D0]: LUA_REGISTRYINDEX's slot, as index2adr computes it."""
    af, res = _af(), Res()
    st = {"rcx": L_STATE, "_stk": (), "_rsp": 0}
    run(af, st, res, GSTATE, REGISTRY)
    assert st["rax"] == ("gstate",)
    kind, entry = st["xmm8"]
    assert kind == "slot" and af.records(entry) == [{"by": "registry"}]


def test_the_vm_reads_the_table_whose_copy_r8_points_at():
    af, res = _af(), Res()
    st = {"rcx": L_STATE, "_stk": (), "_rsp": 0}
    run(af, st, res, GSTATE, REGISTRY, TO_FRAME)
    st["r8"] = ("addr", 0x30)
    assert af.records(af.table_entry(st)) == [{"by": "registry"}]
    key = af.pushed({"by": "0x4082d8", "names": ["Name"]})
    read = af.vm_read(0x2000, af.table_entry(st), key)
    assert af.vm_read(0x2000, af.table_entry(st), key) == read           # one record per site, table, key
    assert af.records(read)[0]["table"] == [{"by": "registry"}]


def test_the_vm_store_keeps_its_table_key_and_value():
    """PREMISE: lua_settable's call (L in rcx, the two top slots in r8 and r9): the stack stays."""
    af, res = _af(), Res()
    t, k, v = (af.pushed({"by": n}) for n in ("table", "key", "value"))
    st = {"rcx": L_STATE, "_stk": (t, k, v), "rdx": ("topv", -0x30), "r8": ("topv", -0x20), "r9": ("topv", -0x10)}
    assert af.store_premise(st, 0x3000, res)
    assert af.stores == [{"site": "0x3000", "table": t, "key": k, "value": v}]
    assert st["_stk"] == (t, k, v) and "0x3000" in res.premise
    # not the VM's store: the value is not the top slot
    st2 = dict(st, r9=("topv", -0x20))
    assert not af.store_premise(st2, 0x3004, Res())


def test_a_guard_leaves_its_count():
    """The destructor pops what is over the count its constructor recorded; the handler's own guard
    is not applied unless the walk applies its own (a registration's)."""
    se = types.SimpleNamespace(is_guard_ctor=lambda t: t == 0x10, is_guard_dtor=lambda t: t == 0x20)
    af, res = _af(se=se), Res()
    b = types.SimpleNamespace(handler=0x500, own_guards=False)
    st = {"rcx": ("addr", 0x20), "r8": ("imm", 0), "r9": ("imm", 1), "_stk": (1,)}
    af.guard_call(b, 0x600, 0x10, st, res, 0x700)
    assert st[("dw", 0x24)] == ("imm", 2)
    st["_stk"] = (1, af.pushed({"by": "a"}), af.pushed({"by": "b"}))
    handler = dict(st)
    af.guard_call(b, 0x500, 0x20, handler, res, 0x710)     # the handler's own: not applied
    assert len(handler["_stk"]) == 3
    af.guard_call(b, 0x600, 0x20, st, res, 0x710)          # a callee's: applied
    assert len(st["_stk"]) == 2
    b.own_guards = True
    own = dict(handler)
    af.guard_call(b, 0x500, 0x20, own, res, 0x710)
    assert len(own["_stk"]) == 2


def test_an_inlined_read_needs_the_vm_read_at_its_store():
    """PREMISE: a value read through the table's object, stored over the key's slot, is the table's
    field only where the VM's table access stores its value there on another path."""
    af = _af()
    table, key = af.pushed({"by": "registry"}), af.pushed({"by": "0x408300", "names": ["N"]})
    anchored = af.entry_of(("viaval", table), 0x40, key)
    alone = af.entry_of(("viaval", table), 0x80, key)
    read = af.vm_read(0x30, table, key)
    assert af.entry_of(("slot", read), 0x40, read) == read         # the VM's value, stored at 0x40
    res = Res()
    af.finish_walk(res)
    assert af.records(anchored)[0]["by"] == "table read" and af.records(anchored)[0]["inlined"] == "0x40"
    assert af.records(alone) == [{"by": "store", "at": "0x80"}]
    assert res.premise == {"0x40"}


def test_exact_flags_at_the_operands_width():
    """A 32-bit compare of -1 with -10000 (0xFFFFD8F0) is not below, signed or unsigned."""
    v, st = Values(), {}
    st["_flags"] = Values.exact(-1, 0xFFFFD8F0, "sub", 4)
    assert v.decide("jle", st) is False and v.decide("jl", st) is False and v.decide("jb", st) is False
    st["_flags"] = Values.exact(0xFFFFFFFE, 0xFFFFFFFE, "and", 4)   # test edx, edx with edx = -2
    assert v.decide("js", st) is True and v.decide("jle", st) is True and v.decide("je", st) is False
    st["_flags"] = Values.exact(2, 1, "sub", 8)
    assert v.decide("jle", st) is False and v.decide("jg", st) is True


CMP_EDX_EAX = H("39c2")              # cmp edx, eax
TEST_RDX = H("4885d2")               # test rdx, rdx
MOVSXD = H("4c63ca")                 # movsxd r9, edx
INC_EAX = H("ffc0")                  # inc eax
PSRLDQ = H("660f73d808")             # psrldq xmm0, 8
MOVQ = H("66490f7ec0")               # movq r8, xmm0
NODES = H("4d8b4820")                # mov r9, qword ptr [r8 + 0x20]
NODE_VALUE = H("410f104110")         # movups xmm0, xmmword ptr [r9 + 0x10]


def test_compares_and_extensions_as_the_processor_does():
    """flags(): a 32-bit compare of -1 (or 0xFFFFFFFF) with -10000 is not below; a frame or image
    address is not zero; movsxd sign-extends a 32-bit constant; inc counts one up."""
    assert [text(c) for c in (CMP_EDX_EAX, TEST_RDX, MOVSXD, INC_EAX)] == \
        ["cmp edx, eax", "test rdx, rdx", "movsxd r9, edx", "inc eax"]
    af = _af()
    for edx in (-1, 0xFFFFFFFF):
        st = {"rdx": ("imm", edx), "rax": ("imm", 0xFFFFD8F0)}
        insn = one(CMP_EDX_EAX)
        af.flags(insn, "cmp", insn.operands, st)
        assert af.decide("jle", st) is False and af.decide("jne", st) is True
    for v in (("cstr", (0x5000,)), ("addr", -0x40), ("rip", 0x5000)):
        st = {"rdx": v}
        insn = one(TEST_RDX)
        af.flags(insn, "test", insn.operands, st)
        assert af.decide("je", st) is False
    st = {"rdx": ("imm", 0xFFFFFFFE)}
    insn = one(MOVSXD)
    assert af.arith(insn, "movsxd", insn.operands, st) and st["r9"] == ("imm", -2)
    st = {"rax": ("lin", 0, 0, 0)}
    st["rax"] = af.mk(*af.lin(("topv", 0x10)))
    insn = one(INC_EAX)
    assert af.arith(insn, "inc", insn.operands, st) and st["rax"] == ("topv", 0x11)


TAG_LOAD = H("8b40f0")                # mov eax, dword ptr [rax - 0x10]
AND_15 = H("83e00f")                 # and eax, 0xf


def test_a_known_tag_decides_a_type_check():
    """A slot's tag, where its records have one, is a constant; and of two constants is one: a type
    check of a nil the walk stored there is decided, and an argument's slot stays argflow's own."""
    assert [text(c) for c in (TAG_LOAD, AND_15)] == ["mov eax, dword ptr [rax - 0x10]", "and eax, 0xf"]
    af, res = _af(), Res()
    nil = af.pushed({"by": "inline", "tag": 0})
    st = {"rcx": L_STATE, "_stk": (1, nil), "rax": ("topv", 0)}
    run(af, st, res, TAG_LOAD)
    assert st["rax"] == ("lowtag", 0)                                   # the low four bits only
    run(af, st, res, AND_15)
    assert st["rax"] == ("imm", 0)
    st["rax"] = ("imm", 0x47)
    run(af, st, res, AND_15)
    assert st["rax"] == ("imm", 7)
    st = {"rcx": L_STATE, "_stk": (nil, 1), "rax": ("topv", 0)}         # the slot is argument 1's
    insn = one(TAG_LOAD)
    assert not af.slots_step(insn, insn.mnemonic, insn.operands, st, res, 0x1000)
    mixed = af.pushed({"by": "paths", "alternatives": [{"by": "inline", "tag": 0}, {"by": "inline", "tag": 5}],
                       "entries": []})
    st = {"rcx": L_STATE, "_stk": (mixed,), "rax": ("topv", 0)}         # two tags: nothing decided
    assert not af.slots_step(insn, insn.mnemonic, insn.operands, st, res, 0x1000)


def test_what_is_read_through_a_slot_is_tainted_by_it():
    """The pointer half of a copy (psrldq 8, movq), what is loaded through it, and a 16-byte value
    read through that: the inlined table read's node value."""
    assert [text(c) for c in (PSRLDQ, MOVQ, NODES, NODE_VALUE)] == \
        ["psrldq xmm0, 8", "movq r8, xmm0", "mov r9, qword ptr [r8 + 0x20]", "movups xmm0, xmmword ptr [r9 + 0x10]"]
    af, res = _af(), Res()
    table = af.pushed({"by": "registry"})
    st = {"rcx": L_STATE, "_stk": (), "xmm0": ("slot", table)}
    at = 0x1000
    for code in (PSRLDQ, MOVQ, NODES, NODE_VALUE):
        insn = one(code, at)
        if not af.slots_step(insn, insn.mnemonic, insn.operands, st, res, at):
            st.pop(_norm_dst(insn), None)                  # what step would leave
            af.via_after(st)
        at += insn.size
    assert st["r8"] == ("via", table) and st["r9"] == ("via", table)
    assert st["xmm0"] == ("viaval", table)


def _norm_dst(insn):
    from sdkgen.vtables import _norm
    return _norm(insn.reg_name(insn.operands[0].reg))


def test_a_merge_of_paths_keeps_the_entries_it_merged():
    """one_stack: a slot pushed differently on two paths stands for both entries (registry.py names
    a table by the very entry stored into the registry)."""
    af = _af()
    a, b = af.pushed({"by": "inline", "tag": 5}), af.pushed({"by": "inline", "tag": 5})
    merged = af.one_stack({(1, a), (1, b)})
    assert merged[0] == 1 and sorted(af.entries_of(merged[1])) == sorted([a, b])
    assert af.records(merged[1]) == [{"by": "inline", "tag": 5}]      # one record shown: they look alike
    assert af.entries_of(a) == [a]


# -- the string rule ------------------------------------------------------------------------
WRAP, IAT, NAME = 0x1000, 0x2000, 0x2100
# mov r8, rdx ; mov edx, 0x100 ; or r9, -1 ; call qword ptr [rip + IAT] ; ret
_WRAP = H("4989d0" "ba00010000" "4983c9ff") + b"\xff\x15" + (IAT - (WRAP + 18)).to_bytes(4, "little", signed=True) + b"\xc3"


def _string_pe(name):
    return _PE({WRAP: _WRAP}, {IAT: NAME.to_bytes(8, "little"), NAME: b"\0\0" + name.encode() + b"\0"})


def test_a_string_append_is_read_by_running_it():
    assert [f"{i.mnemonic} {i.op_str}" for i in _md().disasm(_WRAP, BASE + WRAP)][:4] == \
        ["mov r8, rdx", "mov edx, 0x100", "or r9, 0xffffffffffffffff", f"call qword ptr [rip + {IAT - WRAP - 18:#x}]"]
    af = _af(_string_pe("strncat_s"))
    assert af.string_op(WRAP) == "append"
    assert _af(_string_pe("strncpy_s")).string_op(WRAP) == "copy"
    assert _af(_string_pe("memcpy")).string_op(WRAP) is None


def test_a_buffer_text_is_followed_into_a_call():
    af = _af(_string_pe("strncat_s"))
    st = {"rcx": ("addr", 0x40), "rdx": ("rip", 0x5000)}
    af.frame_fact(st, ("str", 0x40), ())                     # a zero byte stored there
    assert af.string_call(WRAP, st) == []
    assert st[("str", 0x40)] == (0x5000,)
    st2 = {"rcx": L_STATE, "rdx": ("addr", 0x40), ("str", 0x40): (0x5000,), "_frk": frozenset({("str", 0x40)})}
    given = af.string_call(0x9999, st2)
    assert st2["rdx"] == ("cstr", (0x5000,)) and given == [("str", 0x40)]
    af.forget(st2, given)
    assert ("str", 0x40) not in st2


@pytest.fixture(scope="module")
def steam_reader(steam_table):
    from sdkgen.bindings import BindingReader
    reader = BindingReader(steam_table)
    reader.read()
    return reader


def test_the_record_registrations_name_copy_measured(steam_reader):
    """The record registration 0x1CFF2E4 names its metatable through a buffer: 0x1203974 appends the
    name to it (strncat_s, through 0x2FEF50)."""
    af = _af(steam_reader.pe)
    af.r = steam_reader
    assert af.string_op(0x1203974) == "append"
    assert af.string_op(0x2FEF50) is None                    # its size is the caller's r8, zero here


def test_dereferenced_through_the_vms_result_measured(steam_flow):
    """ParticleSurface:Create's inlined lua_gettable reads the VM's value through the address its
    access call returns (rax): each such call's result is used as an address."""
    got = {r["call"].get("function"): r for r in steam_flow.flow("ParticleSurface:Create")["returns"]}
    for f in ("0x65c7bc", "0x10346b4", "0x1034540"):
        assert got[f]["uses"] == ["dereferenced"] and got[f]["c_type"] == "void*"

