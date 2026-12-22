# SPDX-License-Identifier: MIT
"""The static initializers, run (sdkgen/startup.py on sdkgen/emulate.py's Program, roadmap 3.15), on small
hand-assembled images: what a whole function leaves in memory, what it may read, and which runs are
believed. Both exes are run in tests/test_schemas.py."""

import struct

import pytest

from sdkgen.emulate import EmuError, Program
from sdkgen.pe import PEImage, Section
from sdkgen.startup import EPOCH, Memory, StartupError, initializers, notifiers, run

CODE, CONST, DATA, BASE = 0x1000, 0x4000, 0x6000, 0x140000000
RET = "C3"


def image(functions, const=b"", data=bytes(0x100), tls=0):
    """A PEImage of the functions (name -> a list of hex bytes and (opcode bytes, the name or address a rel32
    after them reaches, bytes after it)), a read-only and a writable section; and {name: rva}."""
    def size(x):
        return (len(x[0]) + len("".join(x[2:]))) // 2 + 4 if isinstance(x, tuple) else len(x) // 2
    at, sym, code = CODE, {}, b""
    for name, items in functions.items():
        sym[name] = at
        at += (sum(size(x) for x in items) + 31) & ~15
    for name, items in functions.items():
        code += b"\xcc" * (sym[name] - CODE - len(code))
        for x in items:
            if isinstance(x, tuple):
                to = x[1] if isinstance(x[1], int) else sym[x[1]]
                code += bytes.fromhex(x[0]) + struct.pack("<i", to - (CODE + len(code) + size(x)))
                code += bytes.fromhex("".join(x[2:]))
            else:
                code += bytes.fromhex(x)
    pe = PEImage.__new__(PEImage)
    pe.path, pe.data, pe.image_base, pe.size_of_image = "", code + const + data, BASE, DATA + len(data)
    pe.sections = [Section("code", CODE, len(code), 0, len(code), 0x60000020),
                   Section("const", CONST, len(const), len(code), len(const), 0x40000040),
                   Section("data", DATA, len(data), len(code) + len(const), len(data), 0xC0000040)]
    pe._starts, pe._exc, pe._tls = [s.rva for s in pe.sections], (0, 0), tls
    pe._fn_begin = [sym[n] for n in functions]
    pe._fn_end, pe._fn_unwind = [a + 1 for a in pe._fn_begin], [0] * len(pe._fn_begin)
    return pe, sym


def left(p, rva, n=4):
    """The bytes a run left at `rva`, None where it left none."""
    return [p.written.get(BASE + rva + i) for i in range(n)]


def number(p, rva):
    return int.from_bytes(bytes(left(p, rva)), "little")


def go(functions, first=False, quiet=(), **parts):
    pe, sym = image(functions, **parts)
    p = Program(pe, None, None, first, frozenset(sym[q] for q in quiet))
    p.call(sym["main"])
    return p


# -- a whole function --------------------------------------------------------------------------
def test_a_program_follows_its_calls():
    p = go({"main": ["4883EC28", "B905000000", ("E8", "twice"), ("8905", DATA), "4883C428", RET],
            "twice": ["8D0409", RET]})
    assert number(p, DATA) == 10


def test_a_program_reads_what_cannot_change():
    """A constant is read; memory the game may write is not, unless the run is the first of the process:
    then the file's bytes are, and each is kept as assumed."""
    const = {"main": [("8B05", CONST), ("8905", DATA + 8), RET]}
    assert number(go(const, const=struct.pack("<I", 77)), DATA + 8) == 77
    data = struct.pack("<I", 78) + bytes(12)
    changing = {"main": [("8B05", DATA), ("8905", DATA + 8), RET]}
    with pytest.raises(EmuError, match="not given"):
        go(changing, data=data)
    p = go(changing, first=True, data=data)
    assert number(p, DATA + 8) == 78 and p.assumed == {DATA, DATA + 1, DATA + 2, DATA + 3}
    p = go({"main": [("C705", DATA, "09000000"), *changing["main"]]}, first=True, data=data)
    assert number(p, DATA + 8) == 9 and not p.assumed                 # what it wrote itself is no assumption
    p = go({"main": [("C605", DATA + 1, "09"), *changing["main"]]}, first=True, data=data)
    assert number(p, DATA + 8) == 78 + (9 << 8) and p.assumed == {DATA, DATA + 2, DATA + 3}
    assert not go(const, first=True, const=struct.pack("<I", 77)).assumed      # nor is a constant


def test_a_copy_keeps_the_bytes_nobody_wrote_unknown():
    """16 bytes copied from the stack, of which the code wrote four; reading the others as a number raises."""
    copy = ["C74424E807000000", "0F104424E8", ("0F1105", DATA)]
    p = go({"main": copy + [RET]})
    assert number(p, DATA) == 7 and left(p, DATA + 4, 12) == [None] * 12
    with pytest.raises(EmuError, match="not given"):
        go({"main": copy + [("8B05", DATA + 4), RET]})


def test_a_float_load_clears_the_rest_of_its_register():
    const = struct.pack("<f", 1.5)
    p = go({"main": [("F30F1005", CONST), ("0F1105", DATA), RET]}, const=const)
    assert bytes(left(p, DATA, 16)) == const + bytes(12)
    p = go({"main": [("F30F1005", CONST), "F30F10C8", ("0F110D", DATA), RET]}, const=const)
    assert bytes(left(p, DATA)) == const and left(p, DATA + 4, 12) == [None] * 12      # movss xmm1, xmm0 keeps it


IMPORTS = b"\0\0memset\0" + bytes(7) + b"\0\0EnterCriticalSection\0" + bytes(9) + b"\0\0CreateEventW\0" + bytes(1)
MEMSET, ENTER, EVENT = CONST, CONST + 16, CONST + 48


def with_imports(items):
    """main, and the thunks of three imports whose slots begin the writable section."""
    slots = struct.pack("<3Q", MEMSET, ENTER, EVENT) + bytes(0x40)
    return {"functions": {"main": items, "memset": [("FF25", DATA)], "enter": [("FF25", DATA + 8)],
                          "event": [("FF25", DATA + 16)]}, "const": IMPORTS, "data": slots}


def test_the_imports_a_program_knows():
    """memset fills and returns its first argument; a lock does nothing; any other import raises."""
    p = go(**with_imports(["4883EC28", ("E8", "enter"), ("488D0D", DATA + 0x20), "BA5A000000", "41B808000000",
                           ("E8", "memset"), ("488905", DATA + 0x30), "4883C428", RET]))
    assert bytes(left(p, DATA + 0x20, 8)) == b"\x5A" * 8 and left(p, DATA + 0x28) == [None] * 4
    assert bytes(left(p, DATA + 0x30, 8)) == struct.pack("<Q", BASE + DATA + 0x20)
    with pytest.raises(EmuError, match="the import CreateEventW"):
        go(**with_imports(["4883EC28", ("E8", "event"), "4883C428", RET]))


def test_a_quiet_function_is_passed_over():
    functions = {"main": ["4883EC28", ("E8", "wake"), ("C705", DATA, "01000000"), "4883C428", RET], "wake": ["CC"]}
    assert number(go(functions, quiet=["wake"]), DATA) == 1
    with pytest.raises(EmuError, match="int3"):
        go(functions)


def test_the_threads_storage_is_the_template():
    """mov rax, gs:[0x58]; mov rax, [rax]; mov eax, [rax + 4]: the second dword of the TLS directory's data."""
    code = {"main": ["65488B042558000000", "488B00", "8B4004", ("8905", DATA), RET]}
    const = struct.pack("<3Q", BASE + CONST + 24, BASE + CONST + 32, BASE + DATA + 0x40) + struct.pack("<2I", 5, 6)
    assert number(go(code, first=True, const=const, tls=CONST), DATA) == 6
    with pytest.raises(EmuError, match="segment"):
        go(code, const=const, tls=CONST)


def test_a_constant_is_stored_whatever_was_there():
    """and [m], 0 and or [m], -1 of memory nobody wrote."""
    p = go({"main": ["836424F800", "834C24F0FF", "8B4424F8", ("8905", DATA), "8B4424F0", ("8905", DATA + 4), RET]})
    assert number(p, DATA) == 0 and number(p, DATA + 4) == 0xFFFFFFFF
    with pytest.raises(EmuError, match="not given"):
        go({"main": ["836424F801", RET]})                             # and [m], 1 is what was there


def test_the_arithmetic_an_initializer_uses():
    p = go({"main": ["B903000000", "69C197030000", ("8905", DATA),    # imul eax, ecx, 0x397
                     "83F904", "1BD2", ("8915", DATA + 4),            # cmp ecx, 4; sbb edx, edx: below
                     "F7D1", ("890D", DATA + 8),                      # not ecx
                     "83F904", "83D200", ("8915", DATA + 12), RET]})  # above: adc edx, 0
    assert number(p, DATA) == 3 * 0x397 and number(p, DATA + 4) == 0xFFFFFFFF
    assert number(p, DATA + 8) == 0xFFFFFFFC and number(p, DATA + 12) == 0xFFFFFFFF


def test_a_wide_multiplication():
    """rdx:rax = rax by the operand, signed or not, of 4 bytes and of 8: how a division by a constant begins."""
    p = go({"main": ["48C7C0FEFFFFFF", "48C7C103000000", "48F7E9", ("488905", DATA), ("488915", DATA + 8),          # -2 * 3: imul rcx
                     "B8FFFFFFFF", "B902000000", "F7E1", ("8905", DATA + 16), ("8915", DATA + 20), RET]})           # 0xFFFFFFFF * 2: mul ecx
    assert bytes(left(p, DATA, 16)) == struct.pack("<qq", -6, -1) and bytes(left(p, DATA + 16, 8)) == struct.pack("<II", 0xFFFFFFFE, 1)


# -- the initializers --------------------------------------------------------------------------
NAMES = b"\0\0_initterm\0" + bytes(4) + b"\0\0_initterm_e\0" + bytes(2)
TABLE, TLS = CONST + 0x40, CONST + 0x20


def started(functions, order=None, only=None):
    """The functions in the table _initterm is handed, run; a second table goes to _initterm_e."""
    order = list(functions) if order is None else order
    last = TABLE + 8 * (len(order) + 1)
    start = [("488D15", last), ("488D0D", TABLE), ("E8", "initterm"), ("488D15", TABLE), ("488D0D", CONST),
             ("E8", "initterm_e"), RET]
    every = {"start": start, "initterm": [("FF25", DATA)], "initterm_e": [("FF25", DATA + 8)], **functions}
    sym = image(every)[1]
    const = NAMES + struct.pack("<4Q", 0, 0, BASE + DATA + 0x10, 0)
    const += struct.pack(f"<{len(order) + 1}Q", 0, *(BASE + sym[f] for f in order))
    pe, sym = image(every, const=const, data=struct.pack("<2Q", CONST, CONST + 16) + bytes(0x100), tls=TLS)
    return pe, sym, run(pe, None if only is None else [sym[f] for f in only])


def put(rva, value):
    return ("C705", rva, struct.pack("<I", value).hex())


def test_the_table_is_the_one_initterm_is_handed():
    pe, sym, _ = started({"a": [RET], "b": [RET]})
    assert initializers(pe) == (TABLE, [sym["a"], sym["b"]])
    pe, _ = image({"start": [RET]})
    with pytest.raises(StartupError):
        initializers(pe)


def test_what_the_initializers_leave():
    """Each run's writes; a byte two runs leave with two values is unknown, with one it is that."""
    s = started({"a": [put(DATA + 0x20, 1), put(DATA + 0x24, 5), RET], "b": [put(DATA + 0x24, 6), put(DATA + 0x20, 1), RET]})[2]
    assert (s.table, s.count, s.ended, s.refused) == (TABLE, 2, 2, {})
    assert s.memory.u32(DATA + 0x20) == 1 and s.memory.get(DATA + 0x24) is None and s.memory.get(DATA + 0x25) == 0
    assert s.memory.u32(DATA + 0x24) is None and s.memory.read(DATA + 0x30, 1) is None
    assert started({"a": [put(DATA + 0x20, 1), RET], "b": [put(DATA + 0x20, 2), RET]}, only=["b"])[2].memory.u32(DATA + 0x20) == 2


def test_a_run_that_does_not_end_leaves_nothing_known():
    s = started({"a": [put(DATA + 0x20, 1), "CC"], "b": [put(DATA + 0x20, 1), RET]})[2]
    assert s.ended == 1 and s.refused == {"int3": 1} and s.memory.u32(DATA + 0x20) is None


def test_why_a_run_is_not_believed_is_told_by_the_instruction_alone():
    """xchg [rdx], eax and xchg [rcx], eax are one reason."""
    s = started({"a": ["8702", RET], "b": ["8701", RET]})[2]
    assert s.ended == 0 and s.refused == {"the emulator does not run `xchg`": 2}


GUARD = DATA + 0x40


def guarded(mark):
    """cmp [guard], 0; jne over; the object; mov [guard], mark."""
    return [("833D", GUARD, "00"), "7514", put(DATA + 0x20, 7), put(GUARD, mark), RET]


def test_what_a_believed_run_may_have_read():
    """The mark of a static object it found empty and left an epoch in, and the TLS index; no other number
    of the game's memory, one it goes on to change included."""
    s = started({"a": guarded(EPOCH + 1)})[2]
    assert s.ended == 1 and s.memory.u32(DATA + 0x20) == 7
    s = started({"a": guarded(1)})[2]
    assert s.ended == 0 and list(s.refused) == ["read memory another initializer may have changed"]
    assert s.memory.u32(DATA + 0x20) is None
    index = [("8B05", DATA + 0x10), ("8905", DATA + 0x20), RET]
    assert started({"a": index})[2].memory.u32(DATA + 0x20) == 0
    other = [("8B05", DATA + 0x14), ("8905", DATA + 0x20), RET]
    assert started({"a": other})[2].ended == 0


def test_a_byte_once_unknown_stays_unknown():
    m = Memory()
    for v in (1, 2, 1):
        m.put(5, v)
    m.put(6, None)
    m.put(6, 3)
    m.put(7, 0)
    assert (m.get(5), m.get(6), m.get(7), m.get(8)) == (None, None, 0, None)
    assert m.read(7, 2) is None and m.read(7, 1) == b"\0"


def test_the_function_that_wakes_waiting_threads():
    """_Init_thread_notify by its shape: the test of the event, then the encoded pointer and the cookie."""
    shape = [("488B0D", DATA), "4885C9", "7530", ("488B1D", DATA + 8), "8BCB", ("48331D", DATA + 16), "83E13F", "48D3CB", RET]
    pe, sym = image({"other": [("488B0D", DATA), "4885C9", "7530", RET], "notify": shape})
    assert notifiers(pe) == {sym["notify"]}
