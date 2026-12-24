# SPDX-License-Identifier: MIT
"""The compact instructions (sdkgen/insns.py) against capstone's own: every field the generator reads, over
chosen encodings, random bytes and code of both exes; and what each does to a first operand that is memory, which capstone
has wrong for many."""

import random
import types

import pytest
from capstone import CS_ARCH_X86, CS_MODE_64, Cs, CsError
from capstone.x86 import X86_OP_MEM

from sdkgen import insns
from sdkgen.globalobj import PlacesByTarget
from sdkgen.insns import Decoder, Insn

MD = Cs(CS_ARCH_X86, CS_MODE_64)
MD.detail = True


def fields(i):
    """What the generator reads of an instruction, of either kind; but what it does to a first operand that is memory (see
    test_what_an_instruction_does_to_memory)."""
    try:
        access = tuple(tuple(x) for x in i.regs_access())
    except CsError as e:
        access = e.errno
    return (i.address, i.size, i.mnemonic, i.op_str, tuple(i.prefix), i.disp_offset, access,
            tuple((o.type, o.size, o.access if k or o.type != X86_OP_MEM else None, o.reg, o.imm, o.mem.segment, o.mem.base, o.mem.index,
                   o.mem.scale, o.mem.disp) for k, o in enumerate(i.operands)))


def differ(code, at, d):
    """How many instructions of `code` were compared; fails on the first that differs."""
    want, got = [fields(i) for i in MD.disasm(code, at)], [fields(i) for i in d.disasm(code, at)]
    assert got == want, code.hex()
    return len(want)


def test_the_fields_are_capstones():
    """Each kind of operand, prefixes, no operands, and places at which nothing decodes: a cut
    instruction, a bad byte in the middle, no bytes."""
    d = Decoder()
    for code, n in (("488b4108", 1), ("4889c3c3", 2), ("48c7c0ffffffff", 1), ("f30f104120", 1), ("0f2f05ffff0000", 1),
                    ("f3a4", 1), ("6548a158000000", 0), ("65488b042558000000", 1), ("428b448a10", 1), ("9bd93c24", 2),
                    ("f3900f0b", 2), ("cc" * 5, 5), ("488b", 0), ("90064889c3", 1), ("", 0)):
        assert differ(bytes.fromhex(code), 0x140001000, d) == n
        assert differ(bytes.fromhex(code), 0x140001000, d) == n          # and decoded before


def encodings():
    """One of each instruction with a memory operand, [rsp + 20h]: every opcode of every map, with each prefix that chooses one."""
    modrm = [f"{0x44 | r << 3:02x}2420" for r in range(8)]
    for prefix in ("", "66", "f2", "f3", "48", "6648", "f048"):
        for escape in ("", "0f", "0f38", "0f3a"):
            for op in range(256):
                yield from (f"{prefix}{escape}{op:02x}{rm}" for rm in modrm)
    for m in (1, 2, 3):
        for v in (*range(0x78, 0x80), *range(0xF8, 0x100)):
            yield from (f"c4{0xE0 | m:02x}{v:02x}{op:02x}{modrm[0]}" for op in range(256))


def test_what_an_instruction_does_to_memory():
    """Every instruction there is that has its first operand in memory: 1: it reads it, 2: writes it, 3: both. Those not listed only write it."""
    d, got = Decoder(), {}
    for code in encodings():
        for i in d.disasm(bytes.fromhex(code) + bytes(12), 0, 1):
            if i.operands and i.operands[0].type == X86_OP_MEM:
                got.setdefault(i.mnemonic.rpartition(" ")[2], set()).add(i.operands[0].access)
    changes = {n for n, does in got.items() if does == {3}}
    assert changes == set("adc add and btc btr bts cmpxchg cmpxchg16b cmpxchg8b dec inc neg not or rcl rcr rol ror sal sar sbb shl shld shr shrd sub "
                          "xadd xchg xor".split())
    reads = {n for n, does in got.items() if does == {1}}
    assert reads == set("bt call clflush clflushopt clwb cmp cmpsb cmpsd cmpsq cmpsw div fadd fbld fcom fcomp fdiv fdivr fiadd ficom ficomp fidiv "
                        "fidivr fild fimul fisub fisubr fld fldcw fldenv fmul fsub fsubr fxrstor fxrstor64 idiv imul invlpg jmp ldmxcsr lgdt lidt lldt "
                        "lmsw ltr mul prefetch prefetchnta prefetcht0 prefetcht1 prefetcht2 prefetchw ptwrite push test verr verw vmclear vmptrld vmxon "
                        "xrstor xrstor64 xrstors xrstors64".split())
    rest = {n for n, does in got.items() if does - {1, 2, 3} or len(does) > 1}
    assert rest == set("cldemote clrssbsy insb insd insw lcall ljmp nop prefetchwt1 rstorssp wrssd wrssq wrussd wrussq".split()), "none a program has"
    writes = set(got) - changes - reads - rest
    assert len(writes) == 118 and {"mov", "movups", "movq", "movd", "movhps", "movss", "setb", "sete", "stosq", "pextrd", "fstp", "fnstcw"} <= writes


def test_a_place_changes_only_what_depends_on_it():
    """The same bytes at two places: a relative branch's target moves with it, and so does no other
    instruction's operand; instructions of the same bytes share their operands."""
    d, code = Decoder(), bytes.fromhex("e800000000" "e2fe" "488d0500010000" "4889c3")
    a, b = list(d.disasm(code, 0x1000)), list(d.disasm(code, 0x5000))
    assert [i.operands[0].imm for i in a[:2]] == [0x1005, 0x1005] and [i.operands[0].imm for i in b[:2]] == [0x5005, 0x5005]
    assert (a[0].op_str, b[0].op_str) == ("0x1005", "0x5005")
    assert a[2].operands[1].mem.disp == b[2].operands[1].mem.disp == 0x100
    assert [i.address for i in b] == [0x5000, 0x5005, 0x5007, 0x500e]
    assert a[3].operands is b[3].operands and a[3] is not b[3]
    assert [type(insns._FORMS[k]).__name__ for k in (code[:1], code[5:6], code[7:10], code[14:])] == ["_Branch", "_Branch", "_Rip", "tuple"]
    assert differ(code, 0x1000, d) == differ(code, 0x5000, d) == 4


def test_a_number_is_put_into_what_is_known():
    """A branch's target and a displacement, forward and back, by one byte and by four, small numbers in
    decimal, the immediate after a displacement; a 16-bit prefix (capstone cuts no
    target for it); one cut short ends the decoding."""
    d = Decoder()
    for one in ("e8", "0f84", "f2e9", "66e8", "66e9"):
        for rel in (0, 5, -5, 0x7FFFFFF0, -0x7FFFF000):
            assert differ(bytes.fromhex(one) + rel.to_bytes(4, "little", signed=True), 0x140001000, d) == 1
    for one in ("eb", "74", "e2"):
        assert [differ(bytes.fromhex(one) + bytes([rel]), 0x140001000, d) for rel in (0, 0x7F, 0x80, 0xFE)] == [1] * 4
    assert differ(bytes.fromhex("e800000000e2fe"), 0, d) == differ(bytes.fromhex("e8fbffffff"), 0x140001000, d) + 1 == 2
    for before, after in (("488d05", ""), ("833d", "05"), ("833d", "ff"), ("c705", "78563412"), ("f30f1005", ""), ("ff15", "")):
        for disp in (0, 9, 10, -9, -10, 0x1234, -0x1234):
            code = bytes.fromhex(before) + disp.to_bytes(4, "little", signed=True) + bytes.fromhex(after)
            assert differ(code, 0x140001000, d) == 1
            assert differ(code[:-1], 0x140001000, d) == 0
    for code in ("66e800000000", "66e800010000", "e80000", "74", "0f84000000"):
        differ(bytes.fromhex(code), 0x140001000, d)


def test_a_count_ends_the_decoding():
    d, code = Decoder(), bytes.fromhex("9090c39090")
    assert [i.address for i in d.disasm(code, 0, 3)] == [0, 1, 2]
    assert [i.address for i in d.disasm(code, 0)] == [0, 1, 2, 3, 4]
    assert [x[:2] for x in d.disasm_lite(code, 0)] == [(0, 1), (1, 1), (2, 1), (3, 1), (4, 1)]
    assert len(list(d.disasm(bytearray(code), 0))) == 5


def test_registers_have_capstones_names():
    i = next(Decoder().disasm(b"\x90", 0))
    c = next(MD.disasm(b"\x90", 0))
    for r in range(insns.X86_REG_ENDING + 2):
        assert (i.reg_name(r), i.reg_name(r, "none")) == (c.reg_name(r), c.reg_name(r, "none"))


def test_what_capstone_cannot_say_raises():
    """An instruction whose registers capstone cannot give raises its error each time it is asked."""
    def no():
        raise CsError(5)
    fake = types.SimpleNamespace(operands=[], groups=[], prefix=[0, 0, 0, 0], disp_offset=0, size=1, mnemonic="odd", op_str="", regs_access=no)
    i = Insn(0x10, insns._form(fake))
    for _ in range(2):
        with pytest.raises(CsError) as e:
            i.regs_access()
        assert e.value.errno == 5
    assert repr(i) == "<Insn 0x10: odd >"


def test_places_by_target():
    """The index globalobj's scans ask: the places reaching a target or a range of them, both ends in it,
    in the order of the code; a target junk bytes give before the image is a target like any other."""
    index = PlacesByTarget([(0x50, 0x1000), (0x10, 0x1008), (0x30, 0x1000), (0x20, 0x1010), (0x40, -0x20)])
    assert (index.between(0x1000, 0x1000), index.between(0x1000, 0x1008)) == ([0x30, 0x50], [0x10, 0x30, 0x50])
    assert (index.between(0x1001, 0x1007), index.between(-0x20, -0x20)) == ([], [0x40])


def test_random_bytes_decode_alike():
    """Over 200,000 random bytes, in pieces of 40, as capstone decodes each."""
    rnd, d = random.Random(20261221), Decoder()
    assert sum(differ(bytes(rnd.randrange(256) for _ in range(40)), 0x140001000 + 40 * k, d) for k in range(5000)) > 25000


@pytest.mark.parametrize("build", ["steam-1.21", "gog-1.21"])
def test_the_exes_code_decodes_alike(build):
    """Every 97th function of each exe, whole (up to 4,000 bytes): 70,000 instructions and more."""
    from sdkgen.pe import PEImage
    from tests.conftest import _exe
    pe, d, n = PEImage(_exe(build)), Decoder(), 0
    for at in pe.function_entries()[::97]:
        span = pe.function_of(at)
        if span:
            n += differ(pe.read(at, min(span[1] - at, 4000)), pe.image_base + at, d)
    assert n > 60000
