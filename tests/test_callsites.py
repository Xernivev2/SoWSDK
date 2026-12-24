# SPDX-License-Identifier: MIT
"""What callers do with a function's result (sdkgen/callsites.py).

Without an exe: each rule on hand-assembled callers of one function, checked against capstone.
"""

import types


from sdkgen.callsites import CallSites
from sdkgen.flowgraph import FlowGraph
from sdkgen.insns import Decoder

BASE = 0x140000000
MD = Decoder()
H = bytes.fromhex
F, G = 0x1000, 0x1080                               # the functions called
SIGNED, ZEXT, STORED, DEREF, MOVED, RETURNED, KILLED, MIDDLE, PARAM = (0x1100, 0x1200, 0x1300, 0x1400, 0x1500,
                                                                       0x1600, 0x1700, 0x1800, 0x1900)
VALUE, AT, AGAIN, SIGN, ZERO, UNS, LEA, INDEX = 0x1A00, 0x1B00, 0x1C00, 0x1D00, 0x1E00, 0x1F00, 0x2000, 0x2100
G1, G2, G3 = 0x2200, 0x2300, 0x2400                 # G's callers
COLDER = 0x2500                                     # its call to F in a part a jump reaches past junk
NOUGHT, NOUGHT4, STALE, OTHERS = 0x2F00, 0x3000, 0x3100, 0x3200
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
    # mov rdi, rdx; test rdi, rdi; jne +0xE; mov [rsp + 0x40], dil; mov r8, rdi; call PARAM; ret; mov [rcx], rdi; ret
    NOUGHT: H("488bfa" "4885ff" "750e" "40887c2440" "4c8bc7") + call(NOUGHT + 0x10, PARAM) + H("c3" "488939" "c3"),
    # cmp edx, 0; je +4; mov [rcx], edx; nop; ret; mov [rcx + 8], dl; mov [rcx + 0x10], rdx; mov r8, rdx; call PARAM; ret
    NOUGHT4: H("83fa00" "7404" "8911" "90" "c3" "885108" "48895110" "4c8bc2") + call(NOUGHT4 + 0x13, PARAM) + H("c3"),
    # test edx, edx; add rax, 1; je +1; ret; mov [rcx], dl; ret: the branch reads the sum's flags
    STALE: H("85d2" "4883c001" "7401" "c3" "8811" "c3"),
    # test edx, r8d (cmp edx, 1; test r9d, r9d); je +1; ret; mov [rcx], dl; ret, and test edx, edx; jle +1; ...: none says it is 0
    OTHERS: H("4485c2" "7401" "c3" "8811" "c3"), OTHERS + 0x10: H("83fa01" "7401" "c3" "8811" "c3"),
    OTHERS + 0x20: H("4585c9" "7401" "c3" "8811" "c3"), OTHERS + 0x30: H("85d2" "7e01" "c3" "8811" "c3"),
}
ENDS = {F: 1, G: 1, G1: 0xB, G2: 6, G3: 0xE, SIGNED: 0xA, ZEXT: 0x12, STORED: 0xB, DEREF: 0xB, MOVED: 0x10, RETURNED: 6, KILLED: 8, MIDDLE: 6,
        PARAM: 7, VALUE: 0xB, AT: 0xD, AGAIN: 0xE, SIGN: 0xB, ZERO: 0xC, UNS: 0xC, LEA: 0xB, INDEX: 0xB,
        COLDER: 0x11, HANDS: 0xF, TAILS: 5, DEEP1: 6, DEEP2: 6, DEEP3: 6, DEEP4: 6, POINTS: 7, HALF: 0xA, DEREF8: 4, NOUGHT: 0x1A, NOUGHT4: 0x19, STALE: 0xC,
        OTHERS: 9, OTHERS + 0x10: 9, OTHERS + 0x20: 9, OTHERS + 0x30: 8}


def _code(**functions):
    """(CallSites over a few functions, {name: where}): each a list of hex and, for a call of one, its name; 0x40 bytes apart."""
    at = {n: 0x1000 + 0x40 * i for i, n in enumerate(functions)}
    funcs = {}
    for n, body in functions.items():
        code = b""
        for x in body.split():
            code += call(at[n] + len(code), at[x]) if x in at else H(x)
        assert len(code) <= 0x40, n
        funcs[at[n]] = code
    image = bytearray(b"\xcc" * (0x1000 + 0x40 * len(at)))
    for a, code in funcs.items():
        image[a:a + len(code)] = code

    def block(start):
        out = []
        for i in MD.disasm(bytes(image[start:start + 0x40]), BASE + start):
            out.append(i)
            if i.mnemonic in ("ret", "int3") or i.mnemonic.startswith("j"):
                break
        return out

    def function_of(rva):
        f = 0x1000 + (rva - 0x1000) // 0x40 * 0x40
        return f, f + 0x40
    pe = types.SimpleNamespace(image_base=BASE, function_of=function_of, read=lambda a, n: bytes(image[a:a + n]), is_exec=lambda a: a >= 0x1000)
    reader = types.SimpleNamespace(_block=block, pe=pe, sites={0: []}, md=MD, entries=set(at.values()))
    return CallSites(reader, FlowGraph(reader)), at


def _uses(body, reg="rdx", **more):
    """[(use, width, conversions)] a function makes of a parameter."""
    cs, at = _code(main=body, **more)
    return [x[:3] for x in cs.param_uses(at["main"], reg)]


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
    cs, at = _code(main="8b02 c3", saves="9c 8b02 9d c3")                       # mov eax, [rdx]; the same between pushfq and popfq
    assert of(at["main"]) == ({"rdx": "void*"}, {}) and of(at["saves"]) == ({}, {}), "the code of the exe's protection"


def test_what_a_parameter_is_handed_on_to():
    """A parameter a function hands to another, by a call or a tail jump, whole or a copy of it, is what
    that one uses it as, three calls down; through a pointer, or further, what it is used as is not all
    known. Each use has the width and the conversions it was reached with."""
    cs, ins = _sites()
    assert f"{ins[HANDS].mnemonic} {ins[HANDS].op_str}" == "mov r8d, edx"
    test8 = ("condition", 1, (), None)
    assert cs.param_hands(HANDS, "rdx") == [(PARAM, "r8", 4, ()), (PARAM, "rdx", 8, ())], "a copy of its half, and all of it"
    assert cs.param_uses(HANDS, "rdx") == [("passed", 4, (), None), ("condition", 8, (), None), ("passed", 8, (), None)]
    assert cs.param_evidence(HANDS, "rdx") == ([("condition", 8, (), None), test8], True)
    assert cs.param_hands(TAILS, "rdx") == [(HANDS, "rdx", 8, ())]
    assert cs.param_evidence(TAILS, "rdx") == ([("condition", 8, (), None), test8], True)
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


def test_a_register_found_zero_is_no_value():
    """Where a test found it zero, what reads no more than was tested reads a 0 at hand: a byte stored there says nothing of its width, nor is
    it handed on; a wider read is one, and so is any where another instruction set the flags or the test asked something else."""
    cs, _ins = _sites()
    assert cs.param_uses(NOUGHT, "rdx") == [("condition", 8, (), None), ("stored", 8, (), None)] and cs.param_hands(NOUGHT, "rdx") == []
    assert cs.param_uses(NOUGHT4, "rdx") == [("condition", 4, (), None), ("stored", 4, (), None), ("stored", 8, (), None), ("passed", 8, (), None)]
    assert cs.param_hands(NOUGHT4, "rdx") == [(PARAM, "r8", 8, ()), (PARAM, "rdx", 8, ())]
    assert ("stored", 1, (), None) in cs.param_uses(STALE, "rdx")
    assert all(("stored", 1, (), None) in cs.param_uses(OTHERS + k, "rdx") for k in (0, 0x10, 0x20, 0x30))


def test_what_is_read_of_an_xmm_register():
    """The float or the double in it, by an instruction that works on that alone; all of it by any other."""
    assert _uses("f30f114908 c3", "xmm1") == [("stored", 4, ())] and _uses("f20f114908 c3", "xmm1") == [("stored", 8, ())], "movss, movsd [rcx + 8]"
    assert _uses("0f2fc1 7601 c3 c3", "xmm1") == [("compared unsigned", 4, ())], "comiss xmm0, xmm1; jbe"
    assert _uses("660f2fc1 7601 c3 c3", "xmm1") == [("compared unsigned", 8, ())], "comisd"
    assert _uses("f30f59d1 c3", "xmm1") == [("computed", 4, ())] and _uses("0f59d1 c3", "xmm1") == [("computed", 16, ())], "mulss, mulps xmm2, xmm1"
    assert _uses("0f28d1 f30f1111 c3", "xmm1") == [("stored", 4, ())], "movaps xmm2, xmm1; movss [rcx], xmm2"
    assert _uses("f30f10d1 0f2911 c3", "xmm1") == [("stored", 4, ())], "movss xmm2, xmm1; movaps [rcx], xmm2"
    assert _uses("660f7ec9 890a c3", "xmm1") == [("stored", 4, ())] and _uses("66480f7ec9 48890a c3", "xmm1") == [("stored", 8, ())], "movd ecx, movq rcx, xmm1"
    assert _uses("660f7ec9 48890a c3", "xmm1") == [("stored", 4, ())], "movd ecx, xmm1; mov [rdx], rcx: its high half is no part of it"
    assert _uses("f30f5ad1 c3", "xmm1") == [("converted", 4, ("f2d",))] and _uses("f20f5ad1 c3", "xmm1") == [("converted", 8, ("d2f",))]


def test_an_integer_widened_to_be_converted():
    """A uint32 is converted as 8 bytes, its high half 0 by the write of the low one; an int32 as 4, or widened by its sign."""
    assert _uses("8bca f3480f2ac9 c3") == [("converted", 4, ("zext", "i2f"))], "mov ecx, edx; cvtsi2ss xmm1, rcx"
    assert _uses("f30f2aca c3") == [("converted", 4, ("i2f",))] and _uses("f3480f2aca c3") == [("converted", 8, ("i2f",))]
    assert _uses("4863ca f3480f2ac9 c3") == [("converted", 4, ("sext", "i2f"))] and _uses("0fb6ca f3480f2ac9 c3") == [("converted", 1, ("zext", "i2f"))]


def test_a_register_loaded_with_a_constant_in_place():
    """`or edx, -1` reads nothing of what edx held, and leaves nothing of it."""
    assert _uses("83caff 8911 c3") == [] == _uses("83e200 8911 c3") and _uses("83ca01 c3") == [("computed", 4, ())] == _uses("83e201 c3")


def test_which_instruction_reads_the_flags():
    """The first after that reads or sets them: a branch, setcc or cmov does the one, a jump and a call neither."""
    from sdkgen.argvalues import tested_next
    from sdkgen.insns import Decoder

    def after(text):
        return tested_next(list(Decoder().disasm(bytes.fromhex(text), 0)))
    assert after("7401") and after("0f94c0") and after("0f44c1") and after("8bc1 7401"), "je; sete; cmove; mov, je"
    assert not any(map(after, ("eb00", "85c9 7401", "ffd0 7401", "c3", "", "8bc1"))), "jmp; test, je; call, je; ret"
    assert not after("8bc1" * 40 + "7401"), "too far on"


def test_a_register_the_callee_leaves():
    """It holds the value after the call; no result's, none its callee writes or a call through a pointer may, and no pointer's function is handed
    one that only lies where it lay."""
    keeps = "4c8bda f 49895b08 c3"                                                                  # mov r11, rdx; call f; mov [r11 + 8], rbx
    assert ("dereferenced", 8, ()) in _uses(keeps, f="33c0 c3") and ("dereferenced", 8, ()) not in _uses(keeps, f="4533db c3")
    assert ("dereferenced", 8, ()) not in _uses("4c8bda ff5008 49895b08 c3"), "call [rax + 8]"
    assert ("dereferenced", 8, ()) not in _uses("488bc2 f 48895808 c3", f="c3"), "mov rax, rdx; call f; mov [rax + 8], rbx"
    cs, at = _code(main="f ff5008 c3", f="c3", moved="f 488bd2 ff5008 c3", two="f f c3")
    assert cs.param_hands(at["main"], "rdx") == [(at["f"], "rdx", 8, ())], "f, not the pointer's"
    assert (None, "rdx", 8, ()) in cs.param_hands(at["moved"], "rdx"), "mov rdx, rdx"
    assert cs.param_hands(at["two"], "rdx") == [(at["f"], "rdx", 8, ())]


def test_a_constant_taken_away_tells_a_value_apart():
    """MSVC's switch over a few cases: `sub edx, 1; je`; and one past 1 is no use of a bool, whatever becomes of what is left."""
    assert _uses("83ea01 7401 c3 c3") == [("compared", 4, ())] and _uses("80ea02 f6da 1bc0 c3") == [("compared", 1, ())], "sub dl, 2; neg dl; sbb eax, eax"
    assert _uses("83ea01 8911 c3") == [("computed", 4, ())], "sub edx, 1; mov [rcx], edx"
    assert _uses("83ea01 85c9 7401 c3 c3") == [("computed", 4, ())] and _uses("83ea01 ffd0 7401 c3 c3")[0] == ("computed", 4, ()), "the flags are another's"
    assert _uses("2bd1 7401 c3 c3") == [("computed", 4, ())] == _uses("83c201 7401 c3 c3"), "sub edx, ecx; add edx, 1"
    assert _uses("83ea01 0f94c0 c3") == [("compared", 4, ())] == _uses("83ea01 0f44c1 c3"), "sete al; cmove eax, ecx"
    assert _uses("83ea01 eb00 c3") == [("computed", 4, ())], "sub edx, 1; jmp"


def test_how_much_of_a_parameter_is_read():
    """By the function and by those it hands it on to, however far down, each as wide as it is handed it; through a pointer, or into code that is
    not read, as wide as that. A function that only saves the register it is handed reads none of it (`unread`)."""
    cs, at = _code(main="448bc2 ff5008 c3", byte="8811 c3", hands="byte c3", low="0fb6d2 word c3", word="668911 c3", none="c3", d1="hands c3", d2="d1 c3", d3="d2 c3",
                   d4="d3 word c3", again="8811 again c3", part="0fb7d2 deep c3", deep="488911 c3", out="0fb7d2 e800000070 c3")
    assert [cs.param_width(at[n], "rdx") for n in ("byte", "hands", "word", "low", "none", "d2", "d3", "d4")] == [1, 1, 2, 1, 0, 1, 1, 2]
    assert [cs.param_width(at[n], "rdx") for n in ("again", "part", "deep")] == [1, 2, 8], "one that calls itself; mov [rcx], rdx behind a movzx edx, dx"
    assert cs.param_width(at["out"], "rdx") == 2 and cs.param_width(at["none"], "xmm1") == 0, "a call of what is no code"
    assert cs.param_width(at["main"], "rdx") == 8, "rdx itself is handed on too"
    cs, at = _code(main="448bc2 33d2 ff5008 c3")
    assert cs.param_width(at["main"], "rdx") == 4, "mov r8d, edx; xor edx, edx; call [rax + 8]"


def test_a_register_a_callee_does_not_look_at():
    """What only saves a register it is handed says nothing of the value: neither what is done with it nor how wide it is."""
    from sdkgen.arguments import own_param_types
    cs, at = _code(main="895108 report c3", report="4889542410 c3", only="report c3")           # mov [rcx + 8], edx; mov [rsp + 0x10], rdx
    of = lambda n: own_param_types(types.SimpleNamespace(calls=cs), at[n])
    assert cs.param_width(at["main"], "rdx") == 8 and of("only") == ({"rdx": None}, {"rdx": 8})
    cs.unread, cs._evidence = lambda fn: {"rdx"} if fn == at["report"] else (), {}
    assert cs.param_width(at["main"], "rdx") == 4 and of("only") == ({}, {})
    assert cs.param_evidence(at["only"], "rdx") == ([], True)


def test_a_register_no_one_reads_far_down():
    """It is no parameter's: four functions hand on what the last only saves, further down than what is done with one is followed."""
    from sdkgen.arguments import CallerAndCallee, own_param_types
    cs, at = _code(saves="4889542410 c3", d1="saves c3", d2="d1 c3", d3="d2 c3", main="d3 c3", reads="d3 8811 c3")
    side = CallerAndCallee.of(cs.r, cs.fg)
    assert own_param_types(side, at["main"]) == ({}, {}) and own_param_types(side, at["reads"]) == ({"rdx": None}, {"rdx": 1})
    assert own_param_types(side, at["saves"]) == ({}, {})
    assert own_param_types(types.SimpleNamespace(calls=cs), at["main"]) == ({"rdx": None}, {"rdx": 8}), "mov [rsp + 0x10], rdx taken for a use"


def test_what_a_load_reads():
    """The value an instruction reads from memory: what it is loaded into, the uses of it, how wide it is."""
    def loaded(body, **more):
        cs, at = _code(main=body, **more)
        kind, uses, width = cs.loaded(at["main"])
        return kind, [x[:3] for x in uses], width
    assert loaded("8b442428 85c0 7e01 c3 c3") == ("mem", [("loaded", 4, ()), ("condition signed", 4, ())], 4), "mov eax, [rsp + 28h]; test eax, eax; jle"
    assert loaded("f30f10442428 c3") == ("xmm", [("loaded", 4, ())], 4) and loaded("f20f10442428 c3") == ("xmm", [("loaded", 8, ())], 8)
    assert loaded("0fb6442428 84c0 7401 c3 c3") == ("mem", [("loaded", 1, ("zext",)), ("condition", 1, ("zext",))], 1)
    assert loaded("4863442428 c3")[1:] == ([("loaded", 4, ("sext",))], 4)
    assert loaded("f30f2a442428 c3") == ("mem", [("converted", 4, ("i2f",))], 4) and loaded("f30f5a442428 c3") == ("xmm", [("converted", 4, ("f2d",))], 4)
    assert loaded("807c242800 7401 c3 c3") == ("mem", [("condition", 1, ())], 1) and loaded("837c242805 7c01 c3 c3") == ("mem", [("compared signed", 4, ())], 4)
    assert loaded("0f2f442428 7601 c3 c3") == ("xmm", [("compared unsigned", 4, ())], 4), "comiss xmm0, [rsp + 28h]; jbe"
    assert loaded("03442428 c3") == ("mem", [("computed", 4, ())], 4) and loaded("f30f58442428 c3") == ("xmm", [("computed", 4, ())], 4), "add, addss"
    assert loaded("8b542428 f c3", f="85d2 7e01 c3 c3") == ("mem", [("loaded", 4, ()), ("condition signed", 4, ())], 4), "handed on"
    assert loaded("0f10442428 c3") == ("xmm", [("loaded", 8, ())], 8), "movups: more than the place"
    assert loaded("33c0 c3") == ("mem", [], 8), "it reads no memory"


def test_a_part_copied_leaves_the_whole_as_it_was():
    """What a register that holds part of a value, or the value converted, is used as says that of the part; the other registers' uses are the
    value's own. What the flags say of it holds for both."""
    assert _uses("8bca 890b 48895308 c3") == [("stored", 4, ()), ("stored", 8, ())], "mov ecx, edx; mov [rbx], ecx; mov [rbx + 8], rdx"
    assert _uses("0fb6ca 890b 895308 c3") == [("stored", 1, ("zext",)), ("stored", 4, ())], "movzx ecx, dl"
    assert _uses("0fb6d2 8913 c3") == [("stored", 1, ("zext",))] and _uses("488bca 890b 48895308 c3") == [("stored", 4, ()), ("stored", 8, ())]
    assert _uses("85d2 8bca 7401 c3 890b 895308 c3") == [("condition", 4, ())], "test edx, edx; mov ecx, edx; je: both are 0 there"
