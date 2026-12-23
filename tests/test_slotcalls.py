# SPDX-License-Identifier: MIT
"""The calls through the tables of objects of a known class, what they pass and what their callers do with the
result (sdkgen/slotcalls.py and objwalk.py's `through`, roadmap 3.11 steps 3, 5 and 7), on hand-assembled
functions checked against capstone first. The exes' own are held in tests/test_fields.py, whose walk finds them."""

import json
import os
import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.callsites import CallSites
from sdkgen.flowgraph import FlowGraph
from sdkgen.objwalk import IS, ObjWalks, Reach, Walk
from sdkgen.slotcalls import SlotCalls, read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x140000000
(LEAF, WRITES, USES, TAIL, MEMBER, BOTH, KEPT, LOST, POINTER, HANDS, HANDS2, HANDS3, HANDS4, SWITCH, DWORD, FIELD,
 OTHER, SWAPPED, FLOAT, PASSED, NULLED, TAILED, KEPT_DEEP, LOOP, MERGE, KEPT_THEN,
 GIVES, NEXT, OPERAND, READ, SUBS, SPLIT, SOME, CLEARS, CLEARED, KEPT_ARG, FLOATS, WIDENED,
 MEETS) = range(0x1000, 0x1000 + 39 * 0x40, 0x40)
DATA = 0x2F00                                           # a pointer slot, then a switch's table


def asm(at: int, *parts) -> bytes:
    """Hex text, or (opcode hex, target) for a rel32 ending the instruction."""
    out = bytearray()
    for p in parts:
        if isinstance(p, tuple):
            op = bytes.fromhex(p[0])
            out += op + (p[1] - (at + len(out) + len(op) + 4)).to_bytes(4, "little", signed=True)
        else:
            out += bytes.fromhex(p)
    return bytes(out)


END = "4883c428" "c3"                                   # add rsp, 0x28; ret
CODE = {
    LEAF: asm(LEAF, "c3"),                                                   # ret: writes nothing
    WRITES: asm(WRITES, "4531db" "c3"),                                      # xor r11d, r11d
    # sub rsp, 0x28; mov rax, [rcx]; call [rax+0x10]; test al, al; je l; nop; l: ...
    USES: asm(USES, "4883ec28" "488b01" "ff5010" "84c0" "7401" "90", END),
    # mov rax, [rcx]; mov r10, [rax+0x10]; jmp r10; test al, al; ret: what follows the jump is other code
    TAIL: asm(TAIL, "488b01" "4c8b5010" "41ffe2" "84c0" "c3"),
    # mov rcx, [rcx+8]; mov rax, [rcx]; call [rax+8]: a member's object
    MEMBER: asm(MEMBER, "4883ec28" "488b4908" "488b01" "ff5008", END),
    # test edx, edx; je l; mov rcx, [rcx+8]; l: mov rax, [rcx]; call [rax+8]: the object on one path
    BOTH: asm(BOTH, "4883ec28" "85d2" "7404" "488b4908" "488b01" "ff5008", END),
    # mov r11, rcx; call LEAF; mov r10, [r11]; mov rcx, r11; call [r10+0x18]: r11 kept across the call
    KEPT: asm(KEPT, "4883ec28" "4989cb", ("e8", LEAF), "4d8b13" "4c89d9" "41ff5218", END),
    LOST: asm(LOST, "4883ec28" "4989cb", ("e8", WRITES), "4d8b13" "4c89d9" "41ff5218", END),
    POINTER: asm(POINTER, "4883ec28" "4989cb", ("ff15", DATA), "4d8b13" "4c89d9" "41ff5218", END),
    # push rbx; sub rsp, 0x20; mov rbx, rcx; call USES; mov rcx, rbx; mov rax, [rbx]; call [rax+0x20]; ...
    HANDS: asm(HANDS, "53" "4883ec20" "4889cb", ("e8", USES), "4889d9" "488b03" "ff5020" "4883c420" "5b" "c3"),
    HANDS2: asm(HANDS2, ("e9", HANDS)),
    HANDS3: asm(HANDS3, ("e9", HANDS2)),
    HANDS4: asm(HANDS4, ("e9", HANDS3)),
    # cmp edx, 1; ja d; lea r10, [rip - base]; mov eax, [r10 + rdx*4 + table]; add rax, r10; jmp rax;
    # c0: mov rax, [rcx]; jmp [rax+0x28]; c1: mov rcx, r10; mov rax, [rcx]; jmp [rax+0x30]; d: ret
    SWITCH: asm(SWITCH, "83fa01" "7722", ("4c8d15", 0), "418b8492" + (DATA + 8).to_bytes(4, "little").hex(),
                "4c01d0" "ffe0" "488b01" "ff6028" "4c89d1" "488b01" "ff6030" "c3"),
    DWORD: asm(DWORD, "4189cb" "498b03" "4c89d9" "ff6010"),                 # mov r11d, ecx; mov rax, [r11]; mov rcx, r11; ...
    FIELD: asm(FIELD, "488b4108" "ff6010"),                                 # mov rax, [rcx+8]; jmp [rax+0x10]
    OTHER: asm(OTHER, "488b02" "ff6010"),                                   # mov rax, [rdx]; jmp [rax+0x10]
    SWAPPED: asm(SWAPPED, "488b01" "488b4908" "ff6010"),                    # mov rax, [rcx]; mov rcx, [rcx+8]; jmp [rax+0x10]
    # sub rsp, 0x28; mov rax, [rcx]; call [rax+0x38]; cvtss2sd xmm0, xmm0; ...: a float in xmm0
    FLOAT: asm(FLOAT, "4883ec28" "488b01" "ff5038" "f30f5ac0", END),
    # mov rax, [rcx]; call [rax+0x80] (a long displacement); mov rcx, rax; call LEAF
    PASSED: asm(PASSED, "4883ec28" "488b01" "ff9080000000" "4889c1", ("e8", LEAF), END),
    # test edx, edx; je l; mov rcx, [rcx+8]; mov dword [0], 0; l: mov rax, [rcx]; jmp [rax+8]: the crash
    # path, with another object in rcx, ends there
    NULLED: asm(NULLED, "85d2" "740f" "488b4908" "c7042500000000" "00000000" "488b01" "ff6008"),
    TAILED: asm(TAILED, "53" "4883ec20" "4889cb", ("e8", LEAF), "4889d9" "4883c420" "5b", ("e9", USES)),
    # mov r11, rcx; call KEPT (which calls LEAF and a slot): a pointer call down there may write r11
    KEPT_DEEP: asm(KEPT_DEEP, "4883ec28" "4989cb", ("e8", KEPT), "4d8b13" "4c89d9" "41ff5218", END),
    # l: mov rax, [rcx]; call [rax+0x10]; mov rcx, [rsp+0x20]; jmp l: another object from the second time on
    LOOP: asm(LOOP, "4883ec28" "488b01" "ff5010" "488b4c2420" "ebf3"),
    # test edx, edx; je l; mov rcx, [rcx+8]; jmp l; int3; l: mov rax, [rcx]; jmp [rax+8]: two jumps meet at l
    MERGE: asm(MERGE, "85d2" "7407" "488b4908" "eb01" "cc" "488b01" "ff6008"),
    # KEPT's code, then mov rax, [r11]; mov rcx, r11; call [rax+0x20]: r11 is not kept by a slot's function
    KEPT_THEN: asm(KEPT_THEN, "4883ec28" "4989cb", ("e8", LEAF), "4d8b13" "4c89d9" "41ff5218" "498b03" "4c89d9" "ff5020",
                   END),
}
CODE.update({
    # sub rsp, 0x28; mov rax, [rcx]; mov edx, 1; call [rax+0x10]; add rsp, 0x28; ret
    GIVES: asm(GIVES, "4883ec28" "488b01" "ba01000000" "ff5010", END),
    # push rbx; sub rsp, 0x20; mov rbx, rcx; mov rax, [rcx]; mov r8d, 1; call [rax+8];
    # mov rax, [rbx]; mov dl, 1; mov rcx, rbx; call [rax+0x10]; ...
    NEXT: asm(NEXT, "53" "4883ec20" "4889cb" "488b01" "41b801000000" "ff5008" "488b03" "b201" "4889d9" "ff5010"
              "4883c420" "5b" "c3"),
    OPERAND: asm(OPERAND, "4c8b01" "b201" "41ff6010"),                      # mov r8, [rcx]; mov dl, 1; jmp [r8+0x10]
    # mov edx, 1; mov [rcx+8], edx; mov rax, [rcx]; jmp [rax+0x10]: the store reads it
    READ: asm(READ, "ba01000000" "895108" "488b01" "ff6010"),
    # mov rax, [rcx]; sub edx, 1; sete r8b; jmp [rax+0x10]: the subtraction may be there for its flags
    SUBS: asm(SUBS, "488b01" "83ea01" "410f94c0" "ff6010"),
    # mov edx, 1; test r8d, r8d; je l; nop; l: mov rax, [rcx]; jmp [rax+0x10]: a branch in between
    SPLIT: asm(SPLIT, "ba01000000" "4585c0" "7401" "90" "488b01" "ff6010"),
    # push rbx; sub rsp, 0x20; mov rbx, rcx; mov rax, [rcx]; call [rax+8]; test eax, eax; je l; mov dl, 1; l: ...
    SOME: asm(SOME, "53" "4883ec20" "4889cb" "488b01" "ff5008" "85c0" "7402" "b201" "488b03" "4889d9" "ff5010"
              "4883c420" "5b" "c3"),
    CLEARS: asm(CLEARS, "31d2" "0f57c9" "c3"),                              # xor edx, edx; xorps xmm1, xmm1; ret
    # push rbx; sub rsp, 0x20; mov rbx, rcx; call CLEARS; mov rcx, rbx; mov rax, [rbx]; call [rax+0x10]; ...
    CLEARED: asm(CLEARED, "53" "4883ec20" "4889cb", ("e8", CLEARS), "4889d9" "488b03" "ff5010" "4883c420" "5b" "c3"),
    KEPT_ARG: asm(KEPT_ARG, "53" "4883ec20" "4889cb", ("e8", LEAF), "4889d9" "488b03" "ff5010" "4883c420" "5b" "c3"),
    # SOME's code, but `je w; jmp l; w: mov dl, 1; jmp l; int3`: two jumps meet at l, the one read last
    # with nothing written
    MEETS: asm(MEETS, "53" "4883ec20" "4889cb" "488b01" "ff5008" "85c0" "7402" "eb05" "b201" "eb01" "cc" "488b03" "4889d9"
               "ff5010" "4883c420" "5b" "c3"),
    # xor edx, edx; cmp [rcx+8], edx; sete dl; mov rax, [rcx]; jmp [rax+0x10]: 0 or 1 in all of edx
    WIDENED: asm(WIDENED, "31d2" "395108" "0f94c2" "488b01" "ff6010"),
    # movss xmm1, [rcx+8]; movsd xmm2, [rcx+0x10]; movaps xmm3, xmm0; mov rax, [rcx]; jmp [rax+0x10]
    FLOATS: asm(FLOATS, "f30f104908" "f20f105110" "0f28d8" "488b01" "ff6010"),
})
CASES = (SWITCH + 0x19, SWITCH + 0x1F)


def _image():
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    mem = bytearray(b"\xcc" * 0x2000)
    for at, body in CODE.items():
        assert len(body) <= 0x40, f"{at:#x} is {len(body)} bytes"
        mem[at - 0x1000:at - 0x1000 + len(body)] = body
    mem[DATA - 0x1000:DATA - 0x1000 + 8] = bytes(8)
    mem[DATA + 8 - 0x1000:DATA + 16 - 0x1000] = b"".join(c.to_bytes(4, "little") for c in CASES)

    def read_(rva, n):
        return bytes(mem[rva - 0x1000:rva - 0x1000 + n]) if 0x1000 <= rva < 0x3000 else b""

    def block(start):
        out = []
        for i in md.disasm(read_(start, 0x80), BASE + start):
            out.append(i)
            if i.mnemonic in ("ret", "int3", "ud2") or i.mnemonic.startswith("j"):
                break
        return out

    def function_of(rva):
        f = max((f for f in CODE if f <= rva), default=None)
        return (f, f + len(CODE[f])) if f is not None and rva < f + len(CODE[f]) else None

    def is_exec(rva):
        return 0x1000 <= rva < DATA

    pe = types.SimpleNamespace(image_base=BASE, read=read_, function_of=function_of, is_exec=is_exec,
                               section_of=lambda t: types.SimpleNamespace(executable=True) if is_exec(t) else None)
    return types.SimpleNamespace(pe=pe, _block=block, entries=set(CODE), sites={0: []}, md=md), md


def _calls():
    reader, _md = _image()
    fg = FlowGraph(reader)
    return SlotCalls(reader, fg, CallSites(reader, fg))


def _walks():
    reader, _md = _image()
    return ObjWalks(reader, FlowGraph(reader), block=reader._block)


def _through(fn):
    """The calls through a table that fn's own code makes: {site offset: (the table's path, slot, whether a tail jump)}."""
    return {at - fn: (path, slot, tail) for (_root, path, _g), calls in _walks().walk(fn).through.items()
            for slot, at, _size, tail in calls}


def _slots(fn):
    """Those on the object fn is handed: {site offset: (slot, whether a tail jump)}."""
    return {at: (slot, tail) for at, (path, slot, tail) in _through(fn).items() if path == (0,)}


def test_the_hand_assembled_code():
    """The bytes say what the comments do: each function disassembles to its instructions, whole."""
    _reader, md = _image()
    text = {f: [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(b, BASE + f)] for f, b in CODE.items()}
    assert sum(i.size for i in md.disasm(CODE[SWITCH], BASE + SWITCH)) == len(CODE[SWITCH])
    assert text[USES] == ["sub rsp, 0x28", "mov rax, qword ptr [rcx]", "call qword ptr [rax + 0x10]", "test al, al",
                          f"je {BASE + USES + 15:#x}", "nop", "add rsp, 0x28", "ret"]
    assert text[KEPT][1:6] == ["mov r11, rcx", f"call {BASE + LEAF:#x}", "mov r10, qword ptr [r11]", "mov rcx, r11",
                               "call qword ptr [r10 + 0x18]"]
    assert text[BOTH][1:6] == ["test edx, edx", f"je {BASE + BOTH + 12:#x}", "mov rcx, qword ptr [rcx + 8]",
                               "mov rax, qword ptr [rcx]", "call qword ptr [rax + 8]"]
    assert text[HANDS][3:6] == [f"call {BASE + USES:#x}", "mov rcx, rbx", "mov rax, qword ptr [rbx]"]
    assert text[SWITCH][1] == f"ja {BASE + SWITCH + 0x27:#x}" and text[SWITCH][6:11] == \
        ["mov rax, qword ptr [rcx]", "jmp qword ptr [rax + 0x28]", "mov rcx, r10", "mov rax, qword ptr [rcx]",
         "jmp qword ptr [rax + 0x30]"]
    assert text[DWORD][0] == "mov r11d, ecx" and text[TAIL][1:4] == \
        ["mov r10, qword ptr [rax + 0x10]", "jmp r10", "test al, al"]
    assert text[NULLED][1:4] == [f"je {BASE + NULLED + 19:#x}", "mov rcx, qword ptr [rcx + 8]", "mov dword ptr [0], 0"]
    assert text[MERGE][1:4] == [f"je {BASE + MERGE + 11:#x}", "mov rcx, qword ptr [rcx + 8]", f"jmp {BASE + MERGE + 11:#x}"]
    assert text[KEPT_THEN][6:9] == ["mov rax, qword ptr [r11]", "mov rcx, r11", "call qword ptr [rax + 0x20]"]
    assert text[LOOP][1:] == ["mov rax, qword ptr [rcx]", "call qword ptr [rax + 0x10]",
                              "mov rcx, qword ptr [rsp + 0x20]", f"jmp {BASE + LOOP + 4:#x}"]
    for f, b in CODE.items():
        assert sum(i.size for i in md.disasm(b, BASE + f)) == len(b), f"{f:#x}"


def test_a_call_through_the_objects_table():
    """`mov rax, [rcx]; call [rax + 8k]` is slot k, through a register the slot was loaded into too;
    not through a field, another object's table, nor with another object in rcx, nor through a dword's copy.
    A pointer's object is called through the table at its own start (MEMBER)."""
    assert _slots(USES) == {7: (2, False)}
    assert _slots(TAIL) == {7: (2, True)}
    assert _slots(PASSED) == {7: (16, False)}
    for fn in (FIELD, OTHER, SWAPPED, DWORD):
        assert _through(fn) == {}, f"{fn:#x}"
    assert _through(MEMBER) == {11: ((8, 0), 1, False)}


def test_every_path_must_bring_the_object():
    """A call some path reaches with another object in rcx is not one on this object, where two jumps
    meet and where one lands inside the block. A loop's first pass is made on it whatever the next ones are, and a
    call in C++ is one virtual function's."""
    assert _slots(BOTH) == _slots(MERGE) == {}
    assert _slots(LOOP) == {7: (2, False)}


def test_a_register_kept_across_a_call():
    """r11 holds the object after a call whose callee never writes it (whole-program optimization), not
    after one that does, nor after a call through a pointer, in the function or in its callee."""
    assert _slots(KEPT) == _slots(KEPT_THEN) == {18: (3, False)}
    assert _slots(LOST) == _slots(POINTER) == _slots(KEPT_DEEP) == {}


def test_a_switchs_cases_keep_what_the_jump_leaves():
    """The cases run with what the registers hold after the block that jumps there: rcx still the
    object in the first; the second puts the image base there."""
    assert _slots(SWITCH) == {0x1C: (5, True)}


def _reached(fn, cls="A", narrow=lambda c, _g: c, walks=None):
    """{(class, table's path): the calls there, (function, slot, address)} of fn and all it calls on an object of cls."""
    got = Reach(walks or _walks(), narrow).read(fn, cls, lambda _c: 0x100).through
    return {k: sorted(c[:3] for c in v) for k, v in got.items()}


def test_what_the_object_is_handed_to():
    """A direct call or a tail jump with the object in rcx runs on the same object: its calls are the object's too,
    however many calls down (HANDS4 is three above HANDS, which hands it to USES)."""
    assert _reached(HANDS) == {("A", (0,)): [(USES, 2, USES + 7), (HANDS, 4, HANDS + 19)]}
    assert _reached(HANDS4) == _reached(HANDS)
    assert _reached(TAILED) == {("A", (0,)): [(USES, 2, USES + 7)]}
    assert _reached(MEMBER) == {("A", (8, 0)): [(MEMBER, 1, MEMBER + 11)]}


def test_a_call_under_a_class_check():
    """A call under a class check is made on an object of that class, and on none where no class meets it; one in a
    function that reaches past the object's class is on an object cast down in a way not read."""
    def walks(*uses):
        w = Walk()
        w.through[(0, (0,), frozenset({(IS, (0, (), 0), 0x77)}))] = {(3, 0x1010, 3, False)}
        w.through[(0, (0,), frozenset())] = {(1, 0x1020, 3, False)}
        for u in uses:
            w.uses[(0, u, frozenset())] = {("pointer", 8): 0x1030}
        return types.SimpleNamespace(pe=types.SimpleNamespace(is_exec=lambda _t: True), walk=lambda _f: w)
    below = {frozenset({(IS, (0, (), 0), 0x77)}): "B"}
    assert _reached(0x1000, narrow=lambda c, g: below.get(frozenset(g)), walks=walks()) == \
        {("B", (0,)): [(0x1000, 3, 0x1010)], ("A", (0,)): [(0x1000, 1, 0x1020)]}
    assert _reached(0x1000, narrow=lambda _c, _g: None, walks=walks()) == {("A", (0,)): [(0x1000, 1, 0x1020)]}
    got = Reach(walks((0xF8,)), lambda c, _g: c).read(0x1000, "A", lambda _c: 0x100).through
    assert len(got) == 1
    w = walks((0xF8,), (0x20,))
    w.walk(0).through[(0, (0x108, 0), frozenset())] = {(2, 0x1040, 3, False)}       # a pointer past the object's end
    w.walk(0).uses[(0, (0x108,), frozenset())] = {("pointer", 8): 0x1050}
    got = Reach(w, lambda c, _g: c).read(0x1000, "A", lambda _c: 0x100).through
    assert ("A", (0x108, 0)) not in got and ("A", (0,)) in got


def test_what_the_caller_does_with_the_result():
    """The uses after the call, wherever it ends: a byte tested, a float converted, a value handed to
    another call (each register the caller leaves at its own return is "returned"); a tail jump leaves
    the result to its own caller."""
    sc = _calls()
    assert sc.uses(USES + 7, 3, False) == {"rax": [["condition", 1, []], ["returned", 8, []]],
                                           "xmm0": [["returned", 16, []]]}
    assert ["converted", 4, ["f2d"]] in sc.uses(FLOAT + 7, 3, False)["xmm0"]
    assert ["passed", 8, []] in sc.uses(PASSED + 7, 6, False)["rax"]
    assert sc.uses(TAIL + 7, 3, True) == {}


def _passes(sc, fn):
    """What each slot call in fn passes: slot -> ({register: width}, the first position left unset)."""
    return {slot: sc.passes(fn)[fn + at] for at, (slot, _tail) in _slots(fn).items()}


def test_the_code_that_passes_parameters():
    _reader, md = _image()
    text = {f: [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(CODE[f], BASE + f)] for f in range(GIVES, MEETS + 1, 0x40)}
    assert text[GIVES][2:4] == ["mov edx, 1", "call qword ptr [rax + 0x10]"]
    assert text[NEXT][3:10] == ["mov rax, qword ptr [rcx]", "mov r8d, 1", "call qword ptr [rax + 8]",
                                "mov rax, qword ptr [rbx]", "mov dl, 1", "mov rcx, rbx", "call qword ptr [rax + 0x10]"]
    assert text[OPERAND] == ["mov r8, qword ptr [rcx]", "mov dl, 1", "jmp qword ptr [r8 + 0x10]"]
    assert text[READ][:2] == ["mov edx, 1", "mov dword ptr [rcx + 8], edx"]
    assert text[SUBS][1:3] == ["sub edx, 1", "sete r8b"]
    assert text[SPLIT][1:3] == ["test r8d, r8d", f"je {BASE + SPLIT + 11:#x}"]
    assert text[SOME][5:8] == ["test eax, eax", f"je {BASE + SOME + 0x14:#x}", "mov dl, 1"]
    assert text[MEETS][6:10] == [f"je {BASE + MEETS + 0x14:#x}", f"jmp {BASE + MEETS + 0x19:#x}", "mov dl, 1",
                                 f"jmp {BASE + MEETS + 0x19:#x}"]
    assert text[WIDENED][:3] == ["xor edx, edx", "cmp dword ptr [rcx + 8], edx", "sete dl"]
    assert text[CLEARS] == ["xor edx, edx", "xorps xmm1, xmm1", "ret"]
    assert text[FLOATS][:3] == ["movss xmm1, dword ptr [rcx + 8]", "movsd xmm2, qword ptr [rcx + 0x10]", "movaps xmm3, xmm0"]


def test_what_a_call_passes():
    """A register written before the call that nothing else can read is a parameter, at the width of the
    write; one the call's own operand or another instruction reads, one written before a branch and one
    an instruction with another result writes are not known to be."""
    sc = _calls()
    assert _passes(sc, GIVES) == {2: ({"rdx": 4}, None)}
    assert _passes(sc, OPERAND) == {2: ({"rdx": 1}, None)}
    assert _passes(sc, READ) == _passes(sc, SPLIT) == {2: ({}, None)}
    assert _passes(sc, SUBS) == {2: ({"r8": 1}, None)}
    assert _passes(sc, WIDENED) == {2: ({"rdx": 4}, None)}
    assert _passes(sc, FLOATS) == {2: ({"xmm1": 4, "xmm2": 8, "xmm3": 16}, None)}


def test_what_a_call_leaves_unset():
    """After a call that changes a position's registers, integer and xmm, the position is no parameter
    until written again, on every path; a register the callee leaves, or the caller was entered with,
    may still be one."""
    sc = _calls()
    assert _passes(sc, NEXT) == {1: ({"r8": 4}, None), 2: ({"rdx": 1}, 3)}
    assert _passes(sc, SOME) == {1: ({}, None), 2: ({"rdx": 1}, 2)}
    assert _passes(sc, MEETS) == {1: ({}, None), 2: ({}, 2)}
    assert _passes(sc, CLEARED) == {2: ({}, 2)}
    assert _passes(sc, KEPT_ARG) == {2: ({}, None)}


def test_a_long_function_passes_nothing_known(monkeypatch):
    monkeypatch.setattr("sdkgen.slotcalls.BUDGET", 3)
    assert _calls().passes(GIVES) == {}


def test_the_record():
    """arguments.json's slot_calls: each call once, with its slot and uses, under the class of its object: the one the
    walk knows, or the one the pointer it was read from leads to; under that pointer's object where it is of no known
    class. An object in place, and a pointer nothing is known of, give none."""
    through = {("A", (0,)): {(USES, 2, USES + 7, 3, False), (HANDS, 4, HANDS + 19, 3, False)},
               ("B", (0,)): {(USES, 2, USES + 7, 3, False)},
               ("A", (8, 0)): {(MEMBER, 1, MEMBER + 11, 3, False)}, ("A", (0x10, 0)): {(TAIL, 2, TAIL + 7, 3, True)},
               ("A", (0x18, 0)): {(FLOAT, 7, FLOAT + 7, 3, False)}, ("A", (0x20,)): {(PASSED, 16, PASSED + 7, 6, False)},
               ("A", (0x10, 8)): {(PASSED, 16, PASSED + 7, 6, False)}}
    leads = {("A", 8): ("C", "A+0x8"), ("A", 0x10): (None, "A+0x10")}
    got = read(_calls(), through, lambda cls, off: leads.get((cls, off), (None, None)))
    assert (got["classes"], got["objects"]) == (
        {"A": [f"{USES + 7:#x}", f"{HANDS + 19:#x}"], "B": [f"{USES + 7:#x}"], "C": [f"{MEMBER + 11:#x}"]},
        {"A+0x10": [f"{TAIL + 7:#x}"]})
    assert list(got["sites"]) == [f"{at:#x}" for at in sorted((USES + 7, HANDS + 19, MEMBER + 11, TAIL + 7))]
    assert got["sites"][f"{USES + 7:#x}"] == {"slot": 2, "tail": False, "rax": [["condition", 1, []], ["returned", 8, []]],
                                              "xmm0": [["returned", 16, []]]}
    assert got["sites"][f"{HANDS + 19:#x}"] == {"slot": 4, "tail": False, "rax": [["returned", 8, []]],
                                                "xmm0": [["returned", 16, []]], "stale": 2}
    given = read(_calls(), {("A", (0,)): {(GIVES, 2, GIVES + 12, 3, False)}}, lambda _c, _o: (None, None))
    assert given["sites"][f"{GIVES + 12:#x}"]["passes"] == {"rdx": 4}


def _committed(build):
    with open(os.path.join(ROOT, "data", build, "arguments.json"), encoding="utf-8") as f:
        return json.load(f)


def test_the_committed_calls_of_both_builds():
    """1,213 calls through the tables of known objects on each build (2026-12-22): 373 classes have 1,581 between
    them, 198 objects of no known class 753 (since 3.18 a list has one first element, and members whose objects one
    constructor builds lead to one). Each class and each object has the same slots called on both; what a
    call passes or does with the result differs at 3 (a register one compiler reuses)."""
    from collections import Counter
    steam, gog = _committed("steam-1.21")["slot_calls"], _committed("gog-1.21")["slot_calls"]
    for got in (steam, gog):
        sites = got["sites"].values()
        assert (len(got["classes"]), len(got["objects"]), len(sites)) == (373, 198, 1213)
        assert (sum(map(len, got["classes"].values())), sum(map(len, got["objects"].values()))) == (1581, 753)
        assert not any(s.get("rax") for s in sites if s["tail"])
        assert {at for k in ("classes", "objects") for ats in got[k].values() for at in ats} == set(got["sites"])
    for k in ("classes", "objects"):
        a, b = ({n: Counter(got["sites"][at]["slot"] for at in ats) for n, ats in got[k].items()} for got in (steam, gog))
        assert a == b
    a, b = (Counter(json.dumps(s, sort_keys=True) for s in got["sites"].values()) for got in (steam, gog))
    assert sum((a - b).values()) == sum((b - a).values()) == 3
