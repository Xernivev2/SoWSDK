# SPDX-License-Identifier: MIT
"""Names the exe's own diagnostic texts give (sdkgen/diagnostics.py, roadmap 3.12): the classes their
constructors' texts name, the members a printed condition quotes and the singletons' globals, on small
hand-assembled images (no exe needed); the names in the headers and IDs; the committed data; both exes."""

import json
import os
import struct

import pytest

from sdkgen import addresses, emit_named
from sdkgen.arguments import compare_arguments
from sdkgen.bindings import BindingReader
from sdkgen.catalog import compare as compare_builds, compare_md
from sdkgen.derive import accessor_members
from sdkgen.diagnostics import (Diagnostics, derived_lines, introduced_by, loads, neutral, proof_index, read,
                                report_lines, texts, CONSTRUCTOR, METHOD, QUOTED)
from sdkgen.facts import Layout, check
from sdkgen.flowgraph import FlowGraph
from sdkgen.globalobj import GlobalObjects
from sdkgen.pe import PEImage, Section

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE, DATA, BASE = 0x1000, 0x8000, 0x140000000


class _Table:
    """What BindingReader reads of a ClassTable."""

    def __init__(self, pe):
        self.pe = pe


def size(items):
    """The bytes a function's items take."""
    return sum((len(x[0]) + len("".join(x[2:]))) // 2 + 4 if isinstance(x, tuple) else 0 if x.endswith(":") else len(x) // 2
               for x in items)


def image(functions, strings=(), tables=None, pointers=(), leaf=()):
    """A PEImage of the functions (name -> a list of hex bytes, labels ("here:") and (opcode bytes, the
    name a rel32 after them reaches, bytes after the rel32)), each with a .pdata row unless in `leaf`, C
    strings by themselves, tables (name -> its functions) and 8-byte pointers; and {name: its RVA}."""
    at, sym = CODE, {}
    for name, items in functions.items():
        sym[name] = at
        at += (size(items) + 31) & ~15
    end = at
    data, at = bytearray(8), DATA + 8
    for s in strings:
        sym[s] = at
        data += s.encode() + b"\0"
        at = DATA + len(data)
    data += bytes(-len(data) % 8)
    for name, slots in (tables or {}).items():
        sym[name] = DATA + len(data)
        data += b"".join(struct.pack("<Q", BASE + sym[f]) for f in slots) + bytes(8)
    for name in pointers:
        sym[name] = DATA + len(data)
        data += bytes(8)
    code = bytearray(b"\xcc" * (end - CODE))
    for name, items in functions.items():
        here, labels, pos = sym[name], {}, sym[name]
        for x in items:
            if isinstance(x, str) and x.endswith(":"):
                labels[x[:-1]] = pos
            pos += size([x])
        for x in items:
            if isinstance(x, tuple):
                target = labels.get(x[1], sym.get(x[1]))
                body = bytes.fromhex(x[0]) + struct.pack("<i", target - (here + size([x]))) + bytes.fromhex("".join(x[2:]))
            else:
                body = b"" if x.endswith(":") else bytes.fromhex(x)
            code[here - CODE:here - CODE + len(body)] = body
            here += len(body)
    pe = PEImage.__new__(PEImage)
    pe.path, pe.data, pe.image_base, pe.size_of_image = "", bytes(code + data), BASE, DATA + len(data)
    pe.sections = [Section("code", CODE, len(code), 0, len(code), 0x20000000),
                   Section("data", DATA, len(data), len(code), len(data), 0)]
    pe._starts, pe._exc = [CODE, DATA], (0, 0)
    rows = [(sym[n], sym[n] + size(i)) for n, i in functions.items() if n not in leaf]
    pe._fn_begin, pe._fn_end, pe._fn_unwind = [r[0] for r in rows], [r[1] for r in rows], [DATA] * len(rows)
    return pe, sym


def diag(functions, strings=(), tables=None, pointers=(), leaf=(), ends="FATAL"):
    """Diagnostics over such an image; a call of `ends` never returns."""
    pe, sym = image(functions, strings, tables, pointers, leaf)
    reader = BindingReader(_Table(pe))
    return Diagnostics(reader, FlowGraph(reader), GlobalObjects(reader, lambda t: t == sym.get(ends))), sym


LEA_RAX, LEA_RCX, LEA_RDX, CALL, JMP, JE, JNE = "488d05", "488d0d", "488d15", "e8", "e9", "0f84", "0f85"
RET = ["c3"]


def dtor(size):
    """A scalar deleting destructor: test dl, 1; the size in edx; delete(this, size)."""
    return ["53", "4883ec20", "4889cb", "f6c201", (JE, "out"), f"ba{struct.pack('<I', size).hex()}", "4889d9",
            (CALL, "DELETE"), "out:", "4889d8", "4883c420", "5b", "c3"]


def ctor(text, table, base=None, more=()):
    """push rbx; mov rbx, rcx; [call base]; the text into [this + 0x10]; the table into [this]."""
    return ["53", "4889cb", *([(CALL, base)] if base else []), (LEA_RAX, text), "48894310", *more, (LEA_RAX, table),
            "488903", "4889d8", "5b", "c3"]


def new(size, made):
    """mov ecx, size; call ALLOC; mov rcx, rax; call the constructor."""
    return ["4883ec28", f"b9{struct.pack('<I', size).hex()}", (CALL, "ALLOC"), "4889c1", (CALL, made), "4883c428", "c3"]


def base_ctor(table):
    return [(LEA_RAX, table), "488901", "c3"]          # lea rax, [table]; mov [rcx], rax


STUBS = {"DELETE": RET, "ALLOC": RET}
GOOD = {**STUBS, "G": ctor("Good::Good", "TGood", "BaseCtor"), "BaseCtor": base_ctor("TBase"), "D": dtor(0x40),
        "DBase": dtor(0x18), "New": new(0x40, "G"), "Open": [(LEA_RCX, "Good::Open"), "c3"]}
GOOD_TABLES = {"TGood": ["D", "Open"], "TBase": ["DBase"]}


def names(functions, strings, tables, taken=(), **k):
    d, sym = diag(functions, dict.fromkeys([*strings, "Good::Open"]), tables, **k)
    rows, refused = d.classes(set(taken), d.holders(METHOD))
    return rows, refused, sym


def test_the_hand_assembled_code():
    """The harness's code is what its comments say."""
    pe, sym = image(GOOD, ["Good::Good", "Good::Open"], GOOD_TABLES)
    md = BindingReader(_Table(pe)).md
    text = [f"{i.mnemonic} {i.op_str}".strip() for i in md.disasm(pe.read(sym["G"], 0x23), 0)]
    assert text == ["push rbx", "mov rbx, rcx", f"call {sym['BaseCtor'] - sym['G']:#x}", f"lea rax, [rip + {sym['Good::Good'] - sym['G'] - 16:#x}]",
                    "mov qword ptr [rbx + 0x10], rax", f"lea rax, [rip + {sym['TGood'] - sym['G'] - 27:#x}]",
                    "mov qword ptr [rbx], rax", "mov rax, rbx", "pop rbx", "ret"]
    assert pe.function_of(sym["G"] + 5) == (sym["G"], sym["G"] + 0x23) and pe.function_of(sym["G"] + 0x23) is None
    assert [pe.ptr_rva(sym["TGood"] + 8 * k) for k in range(3)] == [sym["D"], sym["Open"], None]


def test_texts_are_whole_strings():
    """A constructor's text is X::X, whole; a longer string, or X::Y, is none. Each load is found by the
    address it makes."""
    pe, sym = image({"F": [(LEA_RCX, "A::B::B"), (LEA_RAX, "A::B::B"), "c3"]},
                    ["A::B::B", "C::C()", "D::D failed", "xE::Ex", "F::~F", "G::H"])
    assert texts(pe, CONSTRUCTOR) == {sym["A::B::B"]: "A::B::B"}
    assert set(texts(pe, METHOD).values()) == {"A::B::B", "xE::Ex", "F::~F", "G::H"}
    assert loads(pe, [sym["A::B::B"], sym["G::H"]]) == {sym["A::B::B"]: [sym["F"], sym["F"] + 7]}


def test_a_constructors_text_names_its_class():
    """G stores its own name and leaves TGood at its object's start after its base's constructor; TGood
    frees 0x40 bytes and New allocates them; Good::Open's function is TGood's slot 1."""
    rows, refused, sym = names(GOOD, ["Good::Good", "Good::Open"], GOOD_TABLES)
    assert refused == {} and rows == [{
        "class": "Good", "text": "Good::Good", "constructor": sym["G"], "table": sym["TGood"], "slots": [sym["D"], sym["Open"]],
        "size": 0x40, "freed": True, "allocated": True, "base": {"constructor": sym["BaseCtor"], "table": sym["TBase"]},
        "methods": [{"name": "Open", "slot": 1, "function": sym["Open"]}]}]


def refusal(change, strings=("Good::Good", "Good::Open"), tables=None, **k):
    rows, refused, _sym = names({**GOOD, **change}, list(strings), {**GOOD_TABLES, **(tables or {})}, **k)
    return [r["class"] for r in rows], refused.get("Good::Good")


def test_what_refuses_a_constructors_text():
    """Two functions loading the text, a load in code no .pdata function's flow reaches, another
    constructor's text beside it, no table left at the object's start, and a ClassDef class's name."""
    assert refusal({"Other": [(LEA_RAX, "Good::Good"), "c3"]}) == ([], "2 functions load it")
    unread = "a load of it lies where no function's flow reaches"
    assert refusal({"Other": [(LEA_RAX, "Good::Good"), "c3"]}, leaf=("Other",)) == ([], unread)
    assert refusal({"Other": ["c3", (LEA_RAX, "Good::Good"), "c3"]}) == ([], unread)       # past the ret
    two = ctor("Good::Good", "TGood", more=[(LEA_RCX, "Item::Item"), "48894b18"])
    assert refusal({"G": two}, ["Good::Good", "Item::Item"]) == ([], "its function loads another constructor's text")
    # a factory: the table goes into what ALLOC returned, not into the object it is called on
    factory = ["53", "4883ec20", "b940000000", (CALL, "ALLOC"), (LEA_RCX, "Good::Good"), "48894810", (LEA_RCX, "TGood"),
               "488908", "4883c420", "5b", "c3"]
    assert refusal({"G": factory}) == ([], "it stores no table at its object's start")
    assert refusal({}, taken=["Good"]) == ([], "a ClassDef class has the name")


def test_the_last_table_stored_is_the_classs():
    """A base's constructor inlined stores its table first: the class's own is the one no other store
    can follow. Two that may both be last, a value that is no table stored last, or a 32-bit store
    over it, leave the class's table unknown."""
    inlined = ["53", "4889cb", (LEA_RAX, "TBase"), "488903", (LEA_RAX, "Good::Good"), "48894310", (LEA_RAX, "TGood"), "488903",
               "5b", "c3"]
    rows, _refused, sym = names({**GOOD, "G": inlined}, ["Good::Good"], GOOD_TABLES)
    assert [(r["class"], r["table"], r["base"]) for r in rows] == [("Good", sym["TGood"], None)]
    why = "what it leaves at its object's start is no one table"
    either = ["53", "4889cb", (LEA_RAX, "Good::Good"), "48894310", "84d2", (JE, "b"), (LEA_RAX, "TGood"), "488903", "5b", "c3",
              "b:", (LEA_RAX, "TBase"), "488903", "5b", "c3"]
    assert refusal({"G": either}) == ([], why)
    assert refusal({"G": inlined[:-2] + ["488913", "5b", "c3"]}) == ([], why)              # mov [rbx], rdx
    assert refusal({"G": inlined[:-2] + ["8903", "5b", "c3"]}) == ([], why)                # mov [rbx], eax
    # another object's start, and a compare there, store nothing at this one's
    assert refusal({"G": inlined[:-2] + ["488902", "48833b00", "5b", "c3"]})[0] == ["Good"]


def test_a_classs_size_is_one():
    """What the destructor frees and what each caller allocates agree; either alone is enough (Steam's
    DRM hides CUIMOTDCycler's destructor); neither, or two sizes, name nothing. Memory of no constant
    size, or an object inside another, says nothing."""
    assert refusal({"New": new(0x48, "G")}) == ([], "its class's size is not one")
    assert refusal({"New2": new(0x48, "G")}) == ([], "its class's size is not one")
    assert refusal({"D": RET}) == (["Good"], None)
    assert refusal({"D": RET, "New": RET}) == ([], "nothing gives its class's size")
    assert refusal({"New": RET}) == (["Good"], None)
    inside = ["53", "4889cb", "488d4b20", (CALL, "G"), "5b", "c3"]                       # lea rcx, [rbx + 0x20]
    assert refusal({"New": inside}) == (["Good"], None)
    rows, _refused, _sym = names({**GOOD, "New": RET}, ["Good::Good"], GOOD_TABLES)
    assert (rows[0]["freed"], rows[0]["allocated"]) == (True, False)
    assert refusal({}, tables={"TGood": []}) == ([], "what it stores is no table")


OTHER = {"O": ctor("Other::Other", "TOther"), "DOther": dtor(0x20)}


def test_methods_texts_hold_a_name_to_its_table():
    """Good::Open's function in Other's table and not in Good's speaks against Good; in both, or in no
    named table, against nothing."""
    s = ["Good::Good", "Good::Open", "Other::Other"]
    mine = {"TOther": ["DOther", "Open"], "TBase": ["DBase"]}
    assert refusal(OTHER, s, {**mine, "TGood": ["D"]}) == (["Other"], "a method the texts give it lies in another class's table")
    assert refusal(OTHER, s, mine) == (["Good", "Other"], None)
    assert refusal(OTHER, s, {"TOther": ["DOther"], "TGood": ["D"]}) == (["Good", "Other"], None)
    # one table two constructors leave is neither's
    both = refusal({"O": ctor("Other::Other", "TGood")}, s)
    assert both == ([], "two texts give one table")


# -- members ---------------------------------------------------------------------------------------
PRINTS = "%s - m_bFirst == false"
SECOND = "%s - m_bSecond = false && p->Get() == false"
CLASSES = {"Root": {"name": "Root", "parent": None, "children": ["C"], "size": 0x20},
           "C": {"name": "C", "parent": "Root", "children": ["Leaf"], "size": 0x30},
           "Leaf": {"name": "Leaf", "parent": "C", "children": [], "size": 0x38}}


def slot(*first, second=("807b2100", (JNE, "ok"))):
    """push rbx; mov rbx, rcx; a guard, then the first text to LOG; a guard, then the second."""
    return ["53", "4889cb", *(first or ("807b2000", (JNE, "next"))), (LEA_RDX, PRINTS), (CALL, "LOG"), (JMP, "ok"), "next:",
            *second, (LEA_RDX, SECOND), (CALL, "LOG"), "ok:", "5b", "c3"]


def members(code, strings=(PRINTS, SECOND), held=("C", "Leaf"), extra=None):
    d, sym = diag({"LOG": RET, "F": code, **(extra or {})}, list(strings))
    by = {n: dict(c, vtable={"slots": [f"{sym['F']:#x}"] if n in held else []}) for n, c in CLASSES.items()}
    rows, refused = d.members(by)
    return {(r["class"], r["offset"]): r["member"] for r in rows}, refused


def test_a_printed_condition_names_its_byte():
    """`cmp byte ptr [this + 0x20], 0; jne` around the first text and +0x21 around the second: each byte
    has the name its text quotes, in the class that introduces the function (Leaf inherits it). The
    zero may be a register's, and the byte loaded first; je the other way round is the same."""
    want = {("C", 0x20): "m_bFirst", ("C", 0x21): "m_bSecond"}
    assert members(slot()) == (want, {})
    assert members(slot("31f6", "40387320", (JNE, "next"))) == (want, {})                   # cmp [rbx+0x20], sil
    assert members(slot("0fb64320", "84c0", (JNE, "next"))) == (want, {})                   # movzx eax, ..; test al, al
    assert members(slot("8a4320", "3c00", (JNE, "next"))) == (want, {})                     # mov al, ..; cmp al, 0
    assert members(slot("807b2000", (JE, "p"), (JMP, "next"), "p:")) == (want, {})


def why_first(*guard, **k):
    got, refused = members(slot(*guard), **k)
    assert ("C", 0x20) not in got and "m_bFirst" not in got.values()
    return refused[PRINTS]


def test_what_refuses_a_printed_condition():
    """The byte must be the one byte of this the way to the text needs zero: not a wider field, another
    object's, one that is not zero there, a test of a bit, one of two, or none; the text must go
    straight to the call; and the byte must be the class's own."""
    none = "0 bytes of this must be zero where it is loaded"
    assert why_first("48837b2000", (JNE, "next")) == none                                   # cmp qword ptr [rbx+0x20], 0
    assert why_first("80782000", (JNE, "next")) == none                                     # cmp byte ptr [rax+0x20], 0
    assert why_first("807b2000", (JE, "next")) == none
    assert why_first("807b2001", (JNE, "next")) == none                                     # compared with 1
    assert why_first("f6432002", (JNE, "next")) == none                                     # test byte ptr [rbx+0x20], 2
    assert why_first("807b2000", "39c0", (JNE, "next")) == none                             # another compare's flags
    assert why_first("8a4320", "b000", "84c0", (JNE, "next")) == none                       # al written again
    assert why_first("807b2000", (JNE, "next"), "807b2500", (JNE, "next")) == "2 bytes of this must be zero where it is loaded"
    assert why_first("807b1000", (JNE, "next")) == "the byte lies outside the class's own part"
    assert why_first("807b3000", (JNE, "next")) == "the byte lies outside the class's own part"
    assert why_first("807b2000", ("0f8f", "next")) == none                                  # jg: below zero, too
    assert why_first("807b2000", "83c001", (JNE, "next")) == none                           # add eax, 1 sets the flags
    assert why_first("384320", (JNE, "next")) == none                                       # cmp [rbx+0x20], al: not known
    assert why_first("8a4320", "84c8", (JNE, "next")) == none                               # test al, cl
    assert why_first("807c0b2000", (JNE, "next")) == none                                   # [rbx + rcx + 0x20]
    # code that jumps between the compare and the branch brings flags of its own
    assert why_first("84d2", (JE, "mid"), "807b2000", "mid:", (JNE, "next")) == none
    # reached around the guard, too: not every path tests the byte
    assert why_first("84d2", (JE, "p"), "807b2000", (JNE, "next"), "p:") == none
    # loaded before a later branch: what it decides is not among the load's gates
    early = ["53", "4889cb", "807b2500", (JNE, "ok"), (LEA_RDX, PRINTS), "807b2000", (JNE, "ok"), (CALL, "LOG"), "ok:", "5b", "c3"]
    assert members(early, [PRINTS])[1] == {PRINTS: "a load of it does not go straight to a call"}
    lost = ["53", "4889cb", "807b2000", (JNE, "ok"), (LEA_RDX, PRINTS), "31d2", (CALL, "LOG"), "ok:", "5b", "c3"]
    assert members(lost, [PRINTS])[1] == {PRINTS: "a load of it does not go straight to a call"}
    kept = ["53", "4889cb", "807b2000", (JNE, "ok"), (LEA_RAX, PRINTS), (CALL, "LOG"), "ok:", "5b", "c3"]
    assert members(kept, [PRINTS])[1] == {PRINTS: "a load of it does not go straight to a call"}      # in rax: no argument
    around = ["53", "4889cb", "807b2000", (JNE, "ok"), (LEA_RDX, PRINTS), (JMP, "log"), "ok:", "5b", "c3", "log:", (CALL, "LOG"),
              (JMP, "ok")]
    assert members(around, [PRINTS])[0] == {("C", 0x20): "m_bFirst"}                          # through a jump


def test_the_function_and_the_text_must_be_one_classs():
    """A function no ClassDef class's table holds, or one two unrelated classes hold; a text quoting two
    members; two texts for one byte, and one name for two bytes."""
    lone = "a function of no ClassDef class's table loads it"
    assert why_first("807b2000", (JNE, "next"), held=()) == lone
    two = "%s - m_bFirst == false || m_bSecond == false"
    code = ["53", "4889cb", "807b2000", (JNE, "ok"), (LEA_RDX, two), (CALL, "LOG"), "ok:", "5b", "c3"]
    assert members(code, [two]) == ({}, {two: "it quotes no one member of its object"})
    other = "%s - p->m_bFirst == false"                                                      # another object's
    code[4] = (LEA_RDX, other)
    assert members(code, [other]) == ({}, {other: "it quotes no one member of its object"})
    mine = "%s - this->m_bFirst == false && p->m_bSecond == false"
    code[4] = (LEA_RDX, mine)
    assert members(code, [mine]) == ({("C", 0x20): "m_bFirst"}, {})
    clash = "another text gives the byte another name, or the name another byte"
    assert members(slot(second=("807b2000", (JNE, "ok")))) == ({}, {PRINTS: clash, SECOND: clash})
    same = "%s - m_bFirst = false"
    code = [(op, same) if t == SECOND else (op, t) for op, t in [x if isinstance(x, tuple) else (x, None) for x in slot()]]
    code = [op if t is None else (op, t) for op, t in code]
    assert members(code, [PRINTS, same]) == ({}, {PRINTS: clash, same: clash})
    by = {n: {"parent": p, "vtable": {"slots": s}} for n, p, s in (
        ("A", None, []), ("B", "A", ["0x10"]), ("C", "A", ["0x10"]), ("D", "B", ["0x10", "0x20"]), ("E", "D", ["0x20"]))}
    assert (introduced_by(0x10, by), introduced_by(0x20, by), introduced_by(0x30, by)) == (None, "D", None)


# -- singletons --------------------------------------------------------------------------------------
MULTI, GONE = "Multiple CMgrs constructed", "CMgr Singleton not instantiated!"


def made(tested="G", stored="G", store="488905", jump=JE):
    """mov rax, rcx; cmp qword ptr [tested], 0; je skip; FATAL(MULTI); skip: mov [stored], rax; ret."""
    return ["4889c8", ("48833d", tested, "00"), (jump, "skip"), (LEA_RCX, MULTI), (CALL, "FATAL"), "skip:", (store, stored), "c3"]


def getter(tested="G"):
    """mov rax, [tested]; test rax, rax; jne ok; FATAL(GONE); ok: ret."""
    return [("488b05", tested), "4885c0", (JNE, "ok"), (LEA_RCX, GONE), (CALL, "FATAL"), "ok:", "c3"]


def singles(functions, leaf=(), tables=None):
    d, sym = diag({"FATAL": RET, **functions}, [MULTI, GONE], tables, ["G", "H"], leaf)
    rows, refused = d.singletons()
    at = {v: k for k, v in sym.items()}
    return [(r["class"], at[r["global"]], at[r["constructor"]], r["getters"], r["getters_unread"]) for r in rows], refused


def test_a_singletons_messages_name_its_global():
    """The constructor reports a second object only where G is set, then stores its own this there; the
    getter reports none only where G is null. A getter whose text is loaded before the branch, as MSVC
    schedules it, is read at the call that takes it; one in code no function's flow reaches is counted
    apart, as is one no gate says anything about."""
    assert singles({"M": made(), "Get": getter()}) == ([("CMgr", "G", "M", 1, 0)], {})
    early = [("488b05", "G"), (LEA_RCX, GONE), "4885c0", (JNE, "ok"), (CALL, "FATAL"), "ok:", "c3"]
    assert singles({"M": made(), "Get": getter(), "Early": early}) == ([("CMgr", "G", "M", 2, 0)], {})
    assert singles({"M": made(), "Get": getter("H")}, leaf=("Get",)) == ([("CMgr", "G", "M", 0, 1)], {})
    bare = [(LEA_RCX, GONE), (CALL, "FATAL"), "c3"]
    assert singles({"M": made(), "Get": bare}) == ([("CMgr", "G", "M", 0, 1)], {})
    tail = [("488b05", "H"), "4885c0", (JNE, "ok"), (LEA_RCX, GONE), (JMP, "FATAL"), "ok:", "c3"]      # a tail call
    at = CODE + 0x20 + ((size(made()) + 31) & ~15) + size(tail[:3])               # after FATAL and M
    assert singles({"M": made(), "Get": tail}) == ([], {"CMgr": f"the text at {at:#x} is handed on where another global is null"})


def test_what_refuses_a_singleton():
    """A constructor that stores another global than it tests, tests the wrong way, stores another value
    or half of its this; two places that load its text; no constructor's text at all."""
    no_store = "its constructor does not store its this there"
    assert singles({"M": made(stored="H")}) == ([], {"CMgr": no_store})
    assert singles({"M": made(jump=JNE)}) == ([], {"CMgr": "0 globals must be set where its constructor's text is handed on"})
    assert singles({"M": made(store="488915")}) == ([], {"CMgr": no_store})                      # mov [G], rdx
    assert singles({"M": made(store="8905")}) == ([], {"CMgr": no_store})                        # mov [G], eax
    assert singles({"M": made()[:-1] + [("488915", "G"), "c3"]}) == ([], {"CMgr": no_store})     # and rdx after it
    half = ["4889c8", ("488b15", "G"), "85d2", (JE, "skip"), *made()[3:]]                         # test edx, edx
    assert singles({"M": half}) == ([], {"CMgr": "0 globals must be set where its constructor's text is handed on"})
    assert singles({"M": [*half[:2], "4885d2", *half[3:]]}) == ([("CMgr", "G", "M", 0, 0)], {})   # test rdx, rdx
    once = "its constructor's text is not loaded by one function's flow, once"
    assert singles({"M": made(), "M2": made()}) == ([], {"CMgr": once})
    assert singles({"M": made()}, leaf=("M",)) == ([], {"CMgr": once})
    assert singles({"Get": getter()}) == ([], {"CMgr": "no constructor's text"})
    assert singles({"M": made(), "Get": getter(), "Get2": getter("H")})[0] == []


# -- the names in the SDK --------------------------------------------------------------------------
def prop(cls, off, name):
    return {"class": cls, "offset": f"{off:#x}", "property": name, "type": "bool", "ctype": "uint8", "reader": "0x100",
            "store": "0x120"}


def quoted(cls, off, name):
    return {"class": cls, "offset": f"{off:#x}", "member": name, "text": "t", "function": "0x500", "loads": ["0x510"]}


def named_members(props, texts_, bindings=()):
    classes = {n: dict(c, vtable={"slots": []}) for n, c in CLASSES.items()}
    doc, refused = accessor_members(classes, list(bindings), {"Root": True}, None, props, None, None, texts_)
    return {(c, m["offset"]): m for c, b in doc["classes"].items() for m in b["members"]}, refused


def test_the_quoted_name_is_the_members():
    """A quoted name replaces the one the data's property gave and keeps its proof; alone it names a
    uint8; a Lua accessor's name stays unless it says the same (then the source's prefix is the
    member's); a subject another field of the class's line has names nothing."""
    got, refused = named_members([prop("C", 0x20, "CanDoItAll")], [quoted("C", 0x20, "m_bCanDoIt"), quoted("C", 0x21, "m_bAlone")])
    assert refused == [] and {k: (m["name"], m["type"], m["proof"]) for k, m in got.items()} == {
        ("C", "0x20"): ("m_bCanDoIt", "uint8", ["prop:C.CanDoItAll", "text:C.m_bCanDoIt"]),
        ("C", "0x21"): ("m_bAlone", "uint8", ["text:C.m_bAlone"])}
    assert got[("C", "0x21")]["evidence"] == ("The game's own name: 0x500 prints a message quoting `m_bAlone == false` only "
                                              "where this byte is zero.")
    lua = {"class": "C", "member": "GetReady", "self_class": "C", "vslots": [], "paths": [], "calls": [], "fields": {"0x20": ["r:i8"]},
           "lua_args": 1, "lua_results": 1, "leaf": {}}
    got, refused = named_members([], [quoted("C", 0x20, "m_bOther")], [lua])
    kept = got[("C", "0x20")]
    assert (kept["name"], kept["proof"]) == ("m_nReady", ["lua:C.GetReady"])
    assert refused == ["C+0x20: a message quotes it as m_bOther; ['m_nReady'] (uint8), from the other rules, stays"]
    got, refused = named_members([], [quoted("C", 0x20, "m_bReady")], [lua])
    assert (got[("C", "0x20")]["name"], got[("C", "0x20")]["proof"], refused) == ("m_bReady", ["lua:C.GetReady", "text:C.m_bReady"], [])
    got, refused = named_members([], [quoted("C", 0x20, "m_bReady")], [dict(lua, fields={"0x20": ["r:i32"]})])
    assert got[("C", "0x20")]["type"] == "int32" and len(refused) == 1                   # four bytes, not one
    got, refused = named_members([prop("Leaf", 0x30, "Flag")], [quoted("C", 0x20, "m_bFlag")])
    assert set(got) == {("Leaf", "0x30")} and refused == ["C+0x20: a message quotes it as m_bFlag, a name Leaf+0x30 has"]


def test_a_text_proof_is_checked():
    """`text:Class.Member` cites a byte a text quotes by that name, in the class or one deriving from it."""
    layout = Layout({n: {"parent": c["parent"], "size": c["size"]} for n, c in CLASSES.items()}, {"Root": True})
    index = proof_index([quoted("C", 0x20, "m_bIt")])
    assert index == {"text:C.m_bIt": {"self_class": "C", "offsets": {0x20}}}

    def errors(cls, off, proof):
        doc = {"classes": {cls: {"members": [{"offset": off, "name": "m_bIt", "type": "uint8", "status": "MEASURED", "proof": [proof],
                                              "evidence": "e"}]}}}
        return check(doc, layout, index, derived=True)[1]
    assert errors("C", "0x20", "text:C.m_bIt") == []
    assert "no such member a text quotes" in errors("C", "0x20", "text:C.m_bElse")[0]
    assert "never touches" in errors("C", "0x21", "text:C.m_bIt")[0]
    assert "is not lua:Class.Member" in errors("C", "0x20", "log:C.m_bIt")[0]


def row(cls="Good", at=0x1000, size="0x40", slots=2, base=True, methods=(), **more):
    return {"class": cls, "text": f"{cls}::{cls}", "constructor": f"{at:#x}", "table": f"{at + 0x5000:#x}",
            "slots": [f"{at + k:#x}" for k in range(slots)], "size": size, "freed": True, "allocated": True,
            "base": {"constructor": f"{at + 0x100:#x}", "table": f"{at + 0x6000:#x}"} if base else None,
            "methods": [{"name": n, "slot": k, "function": f"{at + k:#x}"} for n, k in methods], **more}


def single(at=0x2000, table=True, **more):
    return {"class": "CMgr", "global": f"{at + 0x7000:#x}", "constructor": f"{at:#x}", "getters": 2, "getters_unread": 1,
            "table": f"{at + 0x5000:#x}" if table else None, "slots": ["0x1"] if table else [], "size": "0x20" if table else None, **more}


def data(classes=(), singletons=(), members_=()):
    return {"classes": list(classes), "classes_refused": {"No::No": "2 functions load it"}, "members": list(members_),
            "members_refused": {}, "singletons": list(singletons), "singletons_refused": {}}


def cat(build, d):
    return {"build": {"name": build}, "classes": [], "bindings": [], "arguments": {"bindings": [], "globals": [], "diagnostics": d}}


def test_the_builds_must_agree():
    """No address counts; a size, a slot count, a method's slot, a member's byte or the getters do, and a
    disagreement fails the comparison."""
    a = data([row(methods=[("Open", 1)])], [single()], [quoted("C", 0x20, "m_bIt")])
    b = data([row(at=0x3000, methods=[("Open", 1)])], [single(0x4000)], [dict(quoted("C", 0x20, "m_bIt"), function="0x900")])
    assert neutral(a) == neutral(b)
    assert compare_arguments(cat("a", a), cat("b", b))["diagnostics_agree"]
    for other in (data([row(size="0x48")]), data([row(slots=3, methods=[("Open", 1)])]), data([row(methods=[("Open", 0)])]),
                  data([row(methods=[("Open", 1)], base=False)])):
        assert neutral(other)[0] != neutral(a)[0]
    assert neutral(data(members_=[quoted("C", 0x21, "m_bIt")]))[1] != neutral(a)[1]
    assert neutral(data(singletons=[single(getters=3)]))[2] != neutral(a)[2]
    bad = compare_builds(cat("a", a), dict(cat("b", data())))
    assert not bad["agree"] and "alike (roadmap 3.12) | no |" in compare_md(bad)
    good = compare_builds(cat("a", a), cat("b", b))
    assert good["arguments"]["diagnostics_agree"] and "alike (roadmap 3.12) | yes |" in compare_md(good)


def test_the_header_of_the_named_classes():
    """Each class every build names alike, with its size, slots and IDs; a singleton's pointer has an ID of
    its own, and one of unknown size declares none."""
    cats = {"steam-1.21": cat("steam", data([row(methods=[("Open", 1)]), row("Two", 0x1800), row("Lone", 0x1C00)], [single()])),
            "gog-1.21": cat("gog", data([row(at=0x3000, methods=[("Open", 1)]), row("Two", 0x3800, size="0x48")],
                                        [single(0x4000)]))}
    assert list(emit_named.named(cats, "classes")) == ["Good"]
    text = emit_named.named_hpp(cats, "steam-1.21", "// banner\n")
    assert text.startswith("// banner\n#pragma once\n")
    assert ("// Good: table Steam 0x6000, Gog 0x8000.\n// Constructor Steam 0x1000, Gog 0x3000 loads \"Good::Good\".\n"
            "// Its C++ base's constructor: Steam 0x1100, Gog 0x3100.\n// Slot 1's function loads the text \"Good::Open\".\n"
            "struct Good {\n    static constexpr uint32 kVTableId = ids::VTable::Good;\n"
            "    static constexpr uint32 kNumSlots = 2;\n    static constexpr uint32 kConstructorId = ids::Ctor::Good;\n"
            "    Good() = delete;\n    Good(const Good&) = delete;\n\n    void* const* m_pVTable;\n    uint8 m_aData[0x38];\n};\n"
            'static_assert(sizeof(Good) == 0x40, "Good: size");\n') in text
    assert "kGlobalId = ids::Global::CMgr;" in text and "sizeof(CMgr) == 0x20" in text and "struct Two" not in text
    none = {b: cat(b, data([], [single(table=False)])) for b in ("steam-1.21", "gog-1.21")}
    text = emit_named.named_hpp(none, "steam-1.21", "// banner\n")
    assert "Its size is not known." in text and "sizeof(CMgr)" not in text and "ids::VTable::CMgr" not in text
    three = {"steam-1.21": cat("s", data([row(), row("B", 0x1000), row("C", 0x1000)]))}
    assert "Steam 0x1100, the base of 2 more here.\n" in emit_named.named_hpp(three, "steam-1.21", "//\n")


def test_the_ids_of_the_named_classes():
    """Ctor: and VTable: for a class, Global: too for a singleton; none for a table there is not; a
    ClassDef class's IDs are its own."""
    d = data([row()], [single(table=False)])
    assert addresses.named_ids(d) == {"Ctor:Good": "0x1000", "VTable:Good": "0x6000", "Ctor:CMgr": "0x2000", "Global:CMgr": "0x9000"}
    assert addresses.named_ids(None) == {}
    c = dict(cat("a", d), classes=[{"name": "Good", "record_rva": "0x1", "ctor_rva": "0x2", "dtor_rva": "0x3", "vtable": {"rva": "0x4"}}])
    ids = addresses.address_ids(c)
    assert (ids["Ctor:Good"], ids["VTable:Good"], ids["Global:CMgr"]) == ("0x2", "0x4", "0x9000")
    assert addresses.id_kinds(ids, set())["Global"] == 1
    pe, sym = image({"F": RET}, ["x"], pointers=["G"])
    bad = {"Global:A": f"{sym['G']:#x}", "Global:B": f"{sym['F']:#x}", "Global:C": "0x900000"}
    assert addresses.check(bad, pe, None) == ["Global:B: it lies in no data section", "Global:C: it lies in no data section"]


def test_the_reports_say_what_the_texts_name():
    d = data([row(methods=[("Open", 1)]), row("Two", 0x1800, allocated=False)], [single()], [quoted("C", 0x20, "m_bIt")])
    text = "\n".join(report_lines(d))
    assert "name (roadmap 3.12) | 2: 1 allocated at the size their destructor frees; 1 texts refused |" in text
    assert "in X's | 1; in another's 0 |" in text and "| 1: C::m_bIt; 0 refused |" in text and "| 1: CMgr 0x9000, 2; 0 refused |" in text
    assert report_lines(None) == [] and derived_lines(None) == []
    md = "\n".join(derived_lines(d))
    assert "## C++ classes the exe's own texts name (2, and 1 singletons)" in md and "- No::No: 2 functions load it" in md
    assert "| Good | 0x40 | 2 | 0x6000 | 0x1000 | 0x1100 | - |" in md and "| CMgr | 0x20 | 1 | 0x7000 | 0x2000 | - | 0x9000 |" in md


# -- the committed data, and the exes ----------------------------------------------------------------
def _data(build):
    with open(os.path.join(ROOT, "data", build, "arguments.json"), encoding="utf-8") as f:
        return json.load(f)["diagnostics"]


MEMBERS = {("AISpawnerAmbientGangMember", "0x200", "m_bCanSpawnWithoutTrait"),
           ("AISpawnerAmbientGangMember", "0x201", "m_bCanSpawnBeforeGangLeader"),
           ("AISpawnerAmbientGangSimEvent", "0x1d8", "m_bCanSpawnWithoutTrait"),
           ("AISpawnerAmbientGangSimEvent", "0x1d9", "m_bCanSpawnWithoutGangLeader")}
METHODS = {("CUIPauseMenuBaseLayer", "OnActivate", 27), ("avBinaryType", "packIntoRecord", 4), ("avBinaryType", "print", 7),
           ("avBinaryType", "unpackFromBuffer", 9), ("avMutex", "lock", 1), ("avMutex", "unlock", 2),
           ("avWinHttpTransport", "doRequest", 1), ("avWinHttpTransport", "init", 4), ("avWinHttpTransport", "shutdown", 5)}
SINGLETONS = {"steam-1.21": {"CAvianMgr": ("0x2a86878", "0x19c7d8c", None), "CSpiderMgr": ("0x2a86870", "0x19c4ddc", None),
                             "CClutterMgr": ("0x2a86840", "0x178db44", "0x40"), "CNativeLifeMgr": ("0x2a86848", "0x178fe5c", "0x188")},
              "gog-1.21": {"CAvianMgr": ("0x2aa7b98", "0x19eb3d4", None), "CSpiderMgr": ("0x2aa7b90", "0x19e859c", None),
                           "CClutterMgr": ("0x2aa7b60", "0x17b8cc4", "0x40"), "CNativeLifeMgr": ("0x2aa7b68", "0x17bab5c", "0x188")}}
LAYER = {"steam-1.21": ("0x7215bc", "0x1dc7d50", "0x7216ac"), "gog-1.21": ("0x438730", "0x1dce270", "0x43840c")}


def holds(d, build):
    """What the texts of either exe name (measured 2026-12-21)."""
    assert (len(d["classes"]), len(d["classes_refused"])) == (73, 11)
    by = {r["class"]: r for r in d["classes"]}
    layer = by["CUIQuestCompleteLayer"]
    assert (layer["constructor"], layer["table"], layer["base"]["constructor"]) == LAYER[build]
    assert (layer["size"], len(layer["slots"])) == ("0xbc28", 32)
    assert (by["CUIMessageBox"]["size"], by["CUIMOTDCycler"]["size"]) == ("0x5268", "0xe0")
    assert sum(r["allocated"] for r in d["classes"]) == 62
    assert {(r["class"], m["name"], m["slot"]) for r in d["classes"] for m in r["methods"]} == METHODS
    assert not any(w.startswith("a method") for w in d["classes_refused"].values())
    assert {"CUITimedMessage::CUITimedMessage", "CUIContractAssignmentLayer::CUIContractAssignmentLayer",
            "CUIMenuLayerOnlineArena::CUIMenuLayerOnlineArena", "CUITreeAnalogInput::CUITreeAnalogInput"} <= set(d["classes_refused"])
    assert {(r["class"], r["offset"], r["member"]) for r in d["members"]} == MEMBERS and d["members_refused"] == {}
    assert {r["class"]: (r["global"], r["constructor"], r["size"]) for r in d["singletons"]} == SINGLETONS[build]
    assert {r["class"]: (r["getters"], r["getters_unread"]) for r in d["singletons"]} == {
        "CAvianMgr": (4, 1), "CClutterMgr": (3, 0), "CNativeLifeMgr": (1, 1), "CSpiderMgr": (12, 1)}


def test_the_data_names():
    steam, gog = _data("steam-1.21"), _data("gog-1.21")
    holds(steam, "steam-1.21")
    holds(gog, "gog-1.21")
    assert neutral(steam) == neutral(gog)


@pytest.mark.parametrize("build", ["steam-1.21", "gog-1.21"])
def test_the_exes_texts(build):
    """Read again from each exe, the texts name what the data holds."""
    from sdkgen.argflow import ArgFlow
    from sdkgen.classdefs import ClassTable
    from tests.conftest import _exe
    with open(os.path.join(ROOT, "data", build, "classes.json"), encoding="utf-8") as f:
        classes = json.load(f)["classes"]
    reader = BindingReader(ClassTable(PEImage(_exe(build))).scan())
    af = ArgFlow(reader, [], classes)
    got = read(Diagnostics(reader, af.fg, af.go), classes)
    holds(got, build)
    assert got == _data(build)
