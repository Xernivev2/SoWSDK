# SPDX-License-Identifier: MIT
"""What callers do with a function's result (sdkgen/callsites.py).

Without an exe: each rule on hand-assembled callers of one function, checked against capstone.
"""

import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.callsites import CallSites
from sdkgen.flowgraph import FlowGraph

BASE = 0x140000000
MD = Cs(CS_ARCH_X86, CS_MODE_64)
MD.detail = True
H = bytes.fromhex
F, G = 0x1000, 0x1080                               # the functions called
SIGNED, ZEXT, STORED, DEREF, MOVED, RETURNED, KILLED, MIDDLE, PARAM = (0x1100, 0x1200, 0x1300, 0x1400, 0x1500,
                                                                       0x1600, 0x1700, 0x1800, 0x1900)
VALUE, AT, AGAIN, SIGN, ZERO, UNS, LEA, INDEX = 0x1A00, 0x1B00, 0x1C00, 0x1D00, 0x1E00, 0x1F00, 0x2000, 0x2100
G1, G2, G3 = 0x2200, 0x2300, 0x2400                 # G's callers
COLDER = 0x2500                                     # its call to F in a part a jump reaches past junk
HANDS, TAILS, DEEP1, DEEP2, DEEP3, DEEP4, POINTS, HALF, DEREF8 = (0x2600, 0x2700, 0x2800, 0x2900, 0x2A00, 0x2B00,
                                                                  0x2C00, 0x2D00, 0x2E00)
COLD = COLDER + 0xB


def call(at, f=F):
    return H("e8") + (f - (at + 5)).to_bytes(4, "little", signed=True)


FUNCS = {
    F: H("c3"),
    G: H("c3"),
    G1: call(G1, G) + H("84c0" "7401" "c3" "c3"),     # call G; test al, al; je +1; ret; ret: one byte
    G2: call(G2, G) + H("c3"),                        # call G; ret: hands it on whole, reads none of it
    G3: call(G3, G) + H("4889c1") + call(G3 + 8, F) + H("c3"),   # call G; mov rcx, rax; call F: passed
    # call F; cmp eax, 5; jl +1; ret; ret
    SIGNED: call(SIGNED) + H("83f805" "7c01" "c3" "c3"),
    # call F; movzx ecx, al; cvtsi2ss xmm0, ecx; xor eax, eax; xorps xmm0, xmm0; ret
    ZEXT: call(ZEXT) + H("0fb6c8" "f30f2ac1" "31c0" "0f57c0" "c3"),
    # call F; mov [rbx + 8], eax; xor eax, eax; ret
    STORED: call(STORED) + H("894308" "31c0" "c3"),
    # call F; mov ecx, [rax + 0x10]; xor eax, eax; ret
    DEREF: call(DEREF) + H("8b4810" "31c0" "c3"),
    # call F; mov rbx, rax; call F (rax written again, rbx kept); test ebx, ebx; ret
    MOVED: call(MOVED) + H("4889c3") + call(MOVED + 8) + H("85db" "c3"),
    # call F; ret
    RETURNED: call(RETURNED) + H("c3"),
    # call F; xor eax, eax; ret (the result is never read)
    KILLED: call(KILLED) + H("31c0" "c3"),
    # mov eax, 0x1000E8 (an E8 byte inside another instruction: no call site); ret
    MIDDLE: H("b8e8100000" "c3"),
    # test r8b, r8b; je +1; ret; ret: its third parameter tested at one byte
    PARAM: H("4584c0" "7401" "c3" "c3"),
    # call F; cmp al, 0xff; je +1; ret; ret: a byte compared with a value
    VALUE: call(VALUE) + H("3cff" "7401" "c3" "c3"),
    # call F; cmp byte ptr [rax + 0x10], 0; je +1; ret; ret: the result is an address
    AT: call(AT) + H("80781000" "7401" "c3" "c3"),
    # call F; cmp eax, 5; test ecx, ecx; jl +1; ret; ret: the branch reads the second test's flags
    AGAIN: call(AGAIN) + H("83f805" "85c9" "7c01" "c3" "c3"),
    # call F; test al, al; js +1; ret; ret: the sign of a byte
    SIGN: call(SIGN) + H("84c0" "7801" "c3" "c3"),
    # call F; cmp eax, 0; je +1; ret; ret: is it zero
    ZERO: call(ZERO) + H("83f800" "7401" "c3" "c3"),
    # call F; cmp eax, 5; jb +1; ret; ret: compared unsigned
    UNS: call(UNS) + H("83f805" "7201" "c3" "c3"),
    # call F; lea ecx, [rax + rax*2]; xor eax, eax; ret: arithmetic, no memory read
    LEA: call(LEA) + H("8d0c40" "31c0" "c3"),
    # call F; mov ecx, [rdx + rax*4]; xor eax, eax; ret: an index
    INDEX: call(INDEX) + H("8b0c82" "31c0" "c3"),
    # test ecx, ecx; jne COLD; ret; then junk (48 b8: mov rax, imm64 swallows what follows when
    # decoded straight on); COLD: call F; ret
    COLDER: H("85c9" "0f85") + (COLD - (COLDER + 8)).to_bytes(4, "little", signed=True) + H("c3" "48b8")
    + call(COLD) + H("c3"),
    # mov r8d, edx; test rdx, rdx; je +6; call PARAM; ret; ret: tested, then handed on as r8, four bytes wide
    HANDS: H("4189d0" "4885d2" "7406") + call(HANDS + 8, PARAM) + H("c3" "c3"),
    TAILS: H("e9") + (HANDS - (TAILS + 5)).to_bytes(4, "little", signed=True),       # jmp HANDS
    DEEP1: call(DEEP1, PARAM) + H("c3"),
    DEEP2: call(DEEP2, DEEP1) + H("c3"),
    DEEP3: call(DEEP3, DEEP2) + H("c3"),
    DEEP4: call(DEEP4, DEEP3) + H("c3"),
    POINTS: H("4584c0" "ff5108" "c3"),                # test r8b, r8b; call [rcx + 8]; ret: handed to a pointer
    HALF: H("450fb6c0") + call(HALF + 4, DEREF8) + H("c3"),   # movzx r8d, r8b; call DEREF8; ret
    DEREF8: H("418b00" "c3"),                         # mov eax, [r8]; ret
}
ENDS = {F: 1, G: 1, G1: 0xB, G2: 6, G3: 0xE, SIGNED: 0xA, ZEXT: 0x12, STORED: 0xB, DEREF: 0xB, MOVED: 0x10, RETURNED: 6, KILLED: 8, MIDDLE: 6,
        PARAM: 7, VALUE: 0xB, AT: 0xD, AGAIN: 0xE, SIGN: 0xB, ZERO: 0xC, UNS: 0xC, LEA: 0xB, INDEX: 0xB,
        COLDER: 0x11, HANDS: 0xF, TAILS: 5, DEEP1: 6, DEEP2: 6, DEEP3: 6, DEEP4: 6, POINTS: 7, HALF: 0xA, DEREF8: 4}


def _sites():
    ins = {}
    for at, code in FUNCS.items():
        for i in MD.disasm(code, BASE + at):
            ins[i.address - BASE] = i
    for i in MD.disasm(FUNCS[COLDER][COLD - COLDER:], BASE + COLD):       # what a jump to COLD decodes
        ins[i.address - BASE] = i

    def block(start):
        out, a = [], start
        while a in ins:
            out.append(ins[a])
            m = ins[a].mnemonic
            if m in ("ret", "call") or m.startswith("j"):
                break
            a += ins[a].size
        return out

    def function_of(rva):
        f = max((f for f in FUNCS if f <= rva), default=None)
        return (f, f + ENDS[f]) if f is not None and rva < f + ENDS[f] else None
    sites = {F: [SIGNED, ZEXT, STORED, DEREF, MOVED, MOVED + 8, RETURNED, KILLED, MIDDLE + 1, VALUE, AT, AGAIN, SIGN,
                 ZERO, UNS, LEA, INDEX, COLD], G: [G1, G2, G3]}
    image = bytearray(max(FUNCS) + 0x100)
    for at, code in FUNCS.items():
        image[at:at + len(code)] = code

    def read(rva, n):
        return bytes(image[rva:rva + n])
    pe = types.SimpleNamespace(image_base=BASE, function_of=function_of, read=read)
    reader = types.SimpleNamespace(_block=block, pe=pe, sites=sites, md=MD)
    fg = types.SimpleNamespace(primary=lambda a: function_of(a)[0], local=lambda t, p: False, base=BASE)
    fg.successors = types.MethodType(FlowGraph.successors, fg)
    return CallSites(reader, fg), ins


def test_the_hand_assembled_code():
    _cs, ins = _sites()
    text = {a: f"{i.mnemonic} {i.op_str}" for a, i in ins.items()}
    assert [text[a] for a in (SIGNED + 5, SIGNED + 8)] == ["cmp eax, 5", f"jl {BASE + SIGNED + 0xB:#x}"]
    assert [text[a] for a in (ZEXT + 5, ZEXT + 8)] == ["movzx ecx, al", "cvtsi2ss xmm0, ecx"]
    assert text[MIDDLE] == "mov eax, 0x10e8"
    assert [text[a] for a in (VALUE + 5, AT + 5, AGAIN + 5, AGAIN + 8, AGAIN + 0xA, SIGN + 5, SIGN + 7)] == \
        ["cmp al, 0xff", "cmp byte ptr [rax + 0x10], 0", "cmp eax, 5", "test ecx, ecx",
         f"jl {BASE + AGAIN + 0xD:#x}", "test al, al", f"js {BASE + SIGN + 0xA:#x}"]
    assert [text[a] for a in (ZERO + 5, UNS + 5, UNS + 8, LEA + 5, INDEX + 5)] == \
        ["cmp eax, 0", "cmp eax, 5", f"jb {BASE + UNS + 0xB:#x}", "lea ecx, [rax + rax*2]",
         "mov ecx, dword ptr [rdx + rax*4]"]
    straight = {i.address - BASE: i.mnemonic for i in MD.disasm(FUNCS[COLDER] + bytes(8), BASE + COLDER)}
    assert COLD not in straight and straight[COLDER + 9] == "movabs" and text[COLD] == f"call {BASE + F:#x}"


def test_the_sites_of_a_call():
    cs, _ins = _sites()
    assert cs.sites(F) == [SIGNED, ZEXT, STORED, DEREF, MOVED, MOVED + 8, RETURNED, KILLED, VALUE, AT, AGAIN,
                           SIGN, ZERO, UNS, LEA, INDEX, COLD]                               # not MIDDLE + 1
    # COLD: straight decoding from COLDER's start reads `mov rax, imm64` over it; the jne reaches it


def test_what_each_caller_does_with_it():
    cs, _ins = _sites()
    # compared and branched on signed (jl); both branches then return it as the caller's own result
    assert cs.uses(SIGNED) == [("compared signed", 4, (), None), ("returned", 8, (), None),
                               ("returned", 8, (), None)]
    assert cs.uses(STORED) == [("stored", 4, (), None)]
    assert cs.uses(DEREF) == [("dereferenced", 8, (), None)]
    assert cs.uses(RETURNED) == [("returned", 8, (), None)]
    assert cs.uses(KILLED) == []
    # widened into ecx (one byte read, zero-extended), then converted: the conversion is the use
    assert cs.uses(ZEXT) == [("converted", 1, ("zext", "i2f"), None)]
    # kept in rbx across a call that writes rax again, then tested at four bytes
    assert cs.uses(MOVED) == [("condition", 4, (), None)]


def test_what_a_compare_asks():
    """Whether a value is zero, or what it is (argvalues.compare_use), and which branch reads it."""
    cs, _ins = _sites()
    returned = [("returned", 8, (), None)] * 2
    assert cs.uses(VALUE) == [("compared", 1, (), None)] + returned          # cmp al, 0xff: no truth value
    assert cs.uses(AT) == [("dereferenced", 8, (), None)] + returned         # read through: an address
    assert cs.uses(AGAIN) == [("compared", 4, (), None)] + returned          # test ecx, ecx sets the flags again
    assert cs.uses(SIGN) == [("condition signed", 1, (), None)] + returned   # js: the sign of a byte
    assert cs.uses(ZERO) == [("condition", 4, (), None)] + returned           # cmp eax, 0: is it zero
    assert cs.uses(UNS) == [("compared unsigned", 4, (), None)] + returned


def test_what_an_address_says():
    """The result as the base of an address is read through; as an index it is an integer; `lea`
    computes with it and reads no memory (argvalues.address_use)."""
    cs, _ins = _sites()
    assert cs.uses(DEREF) == [("dereferenced", 8, (), None)]
    assert cs.uses(INDEX) == [("computed", 8, (), None)]                      # all of rax indexes
    assert cs.uses(LEA) == [("computed", 8, (), None)]


def test_the_widest_reading_site():
    """evidence() gathers every site's uses, and the widest width one site reads the result at: a
    site that returns it, or hands it to a call, reads none of it."""
    cs, _ins = _sites()
    ev, n, widest = cs.evidence(G)
    assert (n, widest) == (3, 1)
    assert sorted(ev) == sorted([("condition", 1, (), None), ("returned", 8, (), None), ("returned", 8, (), None),
                                 ("returned", 8, (), None), ("passed", 8, (), None)])
    assert cs.evidence(F)[2] == 8                       # DEREF's site reads all of it, as an address


def test_the_types_of_a_functions_parameters():
    """arguments.own_param_types: the C type a function's own uses of a parameter prove, or those of what
    it hands it on to; with none, the widest read of it, all eight bytes where it goes where the walk
    does not follow; a parameter neither it nor they use is not listed."""
    from sdkgen.arguments import own_param_types
    cs, _ins = _sites()

    def of(fn):
        return own_param_types(types.SimpleNamespace(calls=cs), fn)
    assert of(PARAM) == of(DEEP3) == ({"r8": "bool"}, {})
    assert of(DEREF8) == ({"r8": "void*"}, {})
    assert of(HALF) == ({"r8": None}, {"r8": 1})                 # a byte of it read as an address: no type
    typed, widths = of(POINTS)
    assert (typed["r8"], typed["rdx"], widths["rdx"], widths["xmm1"]) == ("bool", None, 8, 16) and "r8" not in widths


def test_what_a_parameter_is_handed_on_to():
    """A parameter a function hands to another, by a call or a tail jump, whole or a copy of it, is what
    that one uses it as, three calls down; through a pointer, or further, what it is used as is not all
    known. Each use has the width and the conversions it was reached with."""
    cs, ins = _sites()
    assert f"{ins[HANDS].mnemonic} {ins[HANDS].op_str}" == "mov r8d, edx"
    test8 = ("condition", 1, (), None)
    assert cs.param_hands(HANDS, "rdx") == [(PARAM, "r8", 4, ()), (PARAM, "rdx", 4, ())]
    assert cs.param_uses(HANDS, "rdx") == [("condition", 4, (), None), ("passed", 4, (), None)]
    assert cs.param_evidence(HANDS, "rdx") == ([("condition", 4, (), None), test8], True)
    assert cs.param_hands(TAILS, "rdx") == [(HANDS, "rdx", 8, ())]
    assert cs.param_evidence(TAILS, "rdx") == ([("condition", 4, (), None), test8], True)
    assert cs.param_evidence(DEEP3, "r8") == ([test8], True)
    assert cs.param_evidence(DEEP4, "r8") == ([], False)
    assert cs.param_hands(POINTS, "r8") == [(None, "r8", 8, ())]
    assert cs.param_evidence(POINTS, "r8") == ([test8], False)
    assert cs.param_evidence(HALF, "r8") == ([("dereferenced", 1, ("zext",), None)], True)
    assert cs.param_hands(PARAM, "r8") == [] and cs.param_evidence(PARAM, "r9") == ([], True)


def test_what_a_function_does_with_a_parameter():
    cs, ins = _sites()
    assert f"{ins[PARAM].mnemonic} {ins[PARAM].op_str}" == "test r8b, r8b"
    assert cs.param_uses(PARAM, "r8") == [("condition", 1, (), None)]
    assert cs.param_uses(PARAM, "r9") == []
