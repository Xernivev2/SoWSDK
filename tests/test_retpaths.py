# SPDX-License-Identifier: MIT
"""What a function returns, as a path of loads from `this` (sdkgen/retpaths.py, roadmap 3.6), on
hand-assembled functions checked against capstone first (no exe needed)."""

import types

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.flowgraph import FlowGraph
from sdkgen.retpaths import ReturnPaths, path_of

BASE = 0x140000000
H = bytes.fromhex
FLOAT, TRUTH, INVERT, NULLCHK, CALLER, TWO, FIVE, ZERO = (0x1000, 0x1100, 0x1200, 0x1300, 0x1400, 0x1500,
                                                          0x1600, 0x1700)
INNER = 0x1800                                     # an object inside this: the offsets add up
FLEE, SETTER = 0x1900, 0x1A00                      # NPC::IsFleeing's shape, a setter's
ZEROS = 0x3000                                     # 16 zero bytes in the image: a constant 0.0


def rel(op, at, target, n=4):
    return op + (target - (at + len(op) + n)).to_bytes(n, "little", signed=True)


FUNCS = {
    FLOAT: H("f30f104120" "c3"),                                       # movss xmm0, [rcx+0x20]; ret
    TRUTH: H("31c0" "3881" "6c010000" "0f95c0" "c3"),                  # xor eax,eax; cmp [rcx+0x16c],al; setne al
    INVERT: H("31c0" "3881" "6c010000" "0f94c0" "c3"),                 # ... sete al: the opposite
    # mov rax, [rcx+0x26a8]; test rax, rax; je null; movss xmm0, [rax+0x42c]; ret;
    # null: movss xmm0, [rip + ZEROS]; ret
    NULLCHK: H("488b81a8260000" "4885c0" "7409" "f30f10802c040000" "c3")
    + rel(H("f30f1005"), NULLCHK + 0x15, ZEROS) + H("c3"),
    # sub rsp, 0x28; call NULLCHK; cvttss2si eax, xmm0; add rsp, 0x28; ret
    CALLER: H("4883ec28") + rel(H("e8"), CALLER + 4, NULLCHK) + H("f30f2cc0" "4883c428" "c3"),
    # test edx, edx; je other; mov eax, [rcx+0x10]; ret; other: mov eax, [rcx+0x14]; ret
    TWO: H("85d2" "7404" "8b4110" "c3" "8b4114" "c3"),
    # test rcx, rcx; je other; mov eax, [rcx+0x10]; ret; other: mov eax, 5; ret
    FIVE: H("4885c9" "7404" "8b4110" "c3" "b805000000" "c3"),
    # test rcx, rcx; je other; mov eax, [rcx+0x10]; ret; other: xor eax, eax; ret
    ZERO: H("4885c9" "7404" "8b4110" "c3" "31c0" "c3"),
    INNER: H("488d4110" "8b4004" "c3"),                                # lea rax, [rcx+0x10]; mov eax, [rax+4]
    # mov rax, [rcx+0x2d08]; movss xmm0, [rax+0x18]; ucomiss xmm0, [rip + ZEROS]; jp no; je yes;
    # no: xor eax, eax; ret; yes: mov eax, 1; ret
    FLEE: H("488b81082d0000" "f30f104018") + rel(H("0f2e05"), FLEE + 0xC, ZEROS)
    + H("7a02" "7403" "31c0" "c3" "b801000000" "c3"),
    SETTER: H("488b81a8260000" "8890a6040000" "c3"),                   # mov rax, [rcx+0x26a8]; mov [rax+0x4a6], dl
}


def _image():
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    code = bytearray(0x3000 - 0x1000)
    for at, body in FUNCS.items():
        code[at - 0x1000:at - 0x1000 + len(body)] = body
    data = bytearray(0x10)

    def read(rva, n):
        if 0x1000 <= rva < 0x3000:
            return bytes(code[rva - 0x1000:rva - 0x1000 + n])
        if ZEROS <= rva < ZEROS + 0x10:
            return bytes(data[rva - ZEROS:rva - ZEROS + n])
        return b""

    def block(start):
        out = []
        for i in md.disasm(read(start, 0x60), BASE + start):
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
    fg = FlowGraph(reader)
    return ReturnPaths(reader, fg), md, read


def test_the_hand_assembled_code():
    _rp, md, read = _image()

    def text(at, n):
        return [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(read(at, n), BASE + at)]
    assert text(FLOAT, 6) == ["movss xmm0, dword ptr [rcx + 0x20]", "ret"]
    assert text(TRUTH, 12) == ["xor eax, eax", "cmp byte ptr [rcx + 0x16c], al", "setne al", "ret"]
    assert text(INVERT, 12)[2] == "sete al"
    assert text(NULLCHK, 0x1E) == ["mov rax, qword ptr [rcx + 0x26a8]", "test rax, rax", f"je {BASE + NULLCHK + 0x15:#x}",
                                   "movss xmm0, dword ptr [rax + 0x42c]", "ret",
                                   f"movss xmm0, dword ptr [rip + {ZEROS - (NULLCHK + 0x1D):#x}]", "ret"]
    assert text(CALLER, 0x12) == ["sub rsp, 0x28", f"call {BASE + NULLCHK:#x}", "cvttss2si eax, xmm0",
                                  "add rsp, 0x28", "ret"]
    assert text(FIVE, 0x10)[-2:] == ["mov eax, 5", "ret"]
    assert text(INNER, 8) == ["lea rax, [rcx + 0x10]", "mov eax, dword ptr [rax + 4]", "ret"]
    assert text(FLEE, 0x20) == ["mov rax, qword ptr [rcx + 0x2d08]", "movss xmm0, dword ptr [rax + 0x18]",
                                f"ucomiss xmm0, dword ptr [rip + {ZEROS - (FLEE + 0x13):#x}]",
                                f"jp {BASE + FLEE + 0x17:#x}", f"je {BASE + FLEE + 0x1A:#x}",
                                "xor eax, eax", "ret", "mov eax, 1", "ret"]
    assert text(SETTER, 14) == ["mov rax, qword ptr [rcx + 0x26a8]", "mov byte ptr [rax + 0x4a6], dl", "ret"]


def test_what_a_function_returns_from_this():
    """A float field; a flag byte's truth (setne after a compare with zero); a field through a
    member behind a null check whose default is a constant in the image; a caller converting its
    callee's float (cvttss2si); a field beside a constant default (5, or 0); and nothing for an
    inverted truth (sete) or two fields."""
    rp, _md, _read = _image()
    assert path_of(rp.of(FLOAT, "xmm0")) == ((0x20,), "f32", False, None)
    assert path_of(rp.of(TRUTH)) == ((0x16C,), "i8", True, None)
    assert rp.of(INVERT) is None
    assert path_of(rp.of(NULLCHK, "xmm0")) == ((0x26A8, 0x42C), "f32", False, None)
    assert path_of(rp.of(CALLER)) == ((0x26A8, 0x42C), "f32", False, "cvttss2si")
    assert rp.of(TWO) is None
    assert path_of(rp.of(FIVE)) == ((0x10,), "i32", False, None)
    assert path_of(rp.of(ZERO)) == ((0x10,), "i32", False, None)
    assert path_of(rp.of(INNER)) == ((0x14,), "i32", False, None)


def test_the_register_its_handlers_read_decides():
    """What a method returns is read in the register its Lua handlers read its result from
    (arguments.returned_path, measured 2026-12-18): NPC::IsFleeing's shape returns 0 or 1 in eax
    from a compare of the float it loads, which it leaves in xmm0, no result; a setter leaves the
    pointer it wrote through in rax, which no handler reads; a caller's float converted into eax
    is read in rax; and a register implreturns names that the handlers do not read decides
    nothing."""
    from sdkgen.arguments import returned_path
    rp, _md, _read = _image()
    assert path_of(rp.of(FLEE, "xmm0")) == ((0x2D08, 0x18), "f32", False, None)     # left there, not returned
    assert rp.of(FLEE) is None                                                        # 0 or 1
    assert returned_path(rp, FLEE, set(), {"rax"}) is None
    assert path_of(rp.of(SETTER)) == ((0x26A8,), "i64", False, None)
    assert returned_path(rp, SETTER, set(), set()) is None
    assert returned_path(rp, CALLER, set(), {"rax"}) == {"offsets": ["0x26a8", "0x42c"], "kind": "f32",
                                                         "truth": False, "conv": "cvttss2si"}
    assert returned_path(rp, CALLER, {"xmm0"}, {"rax"}) is None
    assert returned_path(rp, FLOAT, {"xmm0"}, {"xmm0"}) == {"offsets": ["0x20"], "kind": "f32", "truth": False,
                                                             "conv": None}
