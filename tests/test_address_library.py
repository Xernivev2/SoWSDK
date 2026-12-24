# SPDX-License-Identifier: MIT
"""The address library's headers (sdkgen/emit_ids.py, roadmap 2.2 and 2.3): the IDs as C++
constants, every build's table, and the lookup, generated from made-up IDs, compiled and run
(MSVC, as CI has it), and the compiled lookup's assembly; the known builds' PE identities held to
their exes."""

import os
import re
import tempfile

import pytest

from sdkgen import emit_ids
from sdkgen.builds import KNOWN

BANNER = "// test\n"
IDS = {"steam-1.21": {"A::F": "0x100", "VTable:A": "0x200", "ClassDef:A": "0x300"},
       "gog-1.21": {"A::F": "0x1100", "ClassDef:A": "0x1300"}}            # GOG has no VTable:A


def test_the_ids_and_their_names():
    """Every ID any build derives, in one order; each makes a namespace and a constant, and an ID
    that makes no C++ names, or a class with methods named as a kind of ID, is refused."""
    order = emit_ids.id_order(IDS)
    assert order == ["A::F", "ClassDef:A", "VTable:A"]
    assert [emit_ids.split_id(i) for i in order] == [("A", "F"), ("ClassDef", "A"), ("VTable", "A")]
    with pytest.raises(ValueError):
        emit_ids.split_id("A::Get-Name")
    with pytest.raises(ValueError):
        emit_ids.ids_hpp(["VTable::F"], BANNER)
    text = emit_ids.ids_hpp(order, BANNER)
    assert "inline constexpr uint32 kCount = 3;" in text
    assert text.index("namespace ClassDef {") < text.index("namespace A {")           # kinds first
    assert "namespace A {\ninline constexpr uint32 F = 0;\n}" in text


def test_every_builds_table():
    """Each known build's RVAs in ID order, 0 where the build lacks the ID, and its PE identity."""
    text = emit_ids.address_hpp(emit_ids.id_order(IDS), [
        ("gog-1.21", 0x631BB422, 0x2E3D000, IDS["gog-1.21"]), ("steam-1.21", 0x5B7F5782, 0x73FD000, IDS["steam-1.21"])],
        BANNER)
    assert "inline constexpr uint32 kRva_steam_1_21[ids::kCount] = {\n    0x100, 0x300, 0x200,\n};" in text
    assert "inline constexpr uint32 kRva_gog_1_21[ids::kCount] = {\n    0x1100, 0x1300, 0x0,\n};" in text
    assert '{"steam-1.21", 0x5B7F5782u, 0x073FD000u, kRva_steam_1_21},' in text


def _headers(tmp):
    """The made-up IDs' headers, as cmd_headers writes them, in a folder of their own."""
    def w(path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    w(os.path.join(tmp, "sow", "core.hpp"), "#pragma once\n#include <cstdint>\nnamespace sow { using uint32 = std::uint32_t; }\n")
    emit_ids.write(tmp, IDS, KNOWN, BANNER, w)
    return tmp


RUN = r'''
#include <cstdio>
#include <cstring>
#include "sow/address.hpp"

// a PE image's first page: MZ, e_lfanew = 0x80, PE\0\0, TimeDateStamp, SizeOfImage
static void header(unsigned char* m, unsigned stamp, unsigned size) {
    std::memset(m, 0, 0x200);
    m[0] = 'M'; m[1] = 'Z'; m[0x3C] = 0x80;
    m[0x80] = 'P'; m[0x81] = 'E';
    std::memcpy(m + 0x80 + 8, &stamp, 4);
    std::memcpy(m + 0x80 + 24 + 56, &size, 4);
}

#define CHECK(x) do { if (!(x)) { std::printf("FAIL %s\n", #x); return 1; } } while (0)

static unsigned char steam[0x200], gog[0x200], other[0x200];

int main() {
    CHECK(sow::Address(sow::ids::A::F) == nullptr);                   // before Init
    CHECK(sow::BuildName() == nullptr);
    header(other, 0x5B7F5782u, 0x1000u);                              // Steam's stamp, not its size
    CHECK(!sow::Init(other));
    CHECK(!sow::Init(nullptr));
    header(other, 0x5B7F5782u, 0x73FD000u);
    other[0] = 'X';                                                   // no MZ
    CHECK(!sow::Init(other));
    other[0] = 'M';
    other[0x81] = 'X';                                                // no PE signature
    CHECK(!sow::Init(other));
    CHECK(sow::Address(sow::ids::A::F) == nullptr && sow::BuildName() == nullptr);
    header(gog, 0x631BB422u, 0x2E3D000u);
    CHECK(sow::Init(gog));
    CHECK(std::strcmp(sow::BuildName(), "gog-1.21") == 0);
    CHECK(sow::Address(sow::ids::A::F) == gog + 0x1100);              // module base + RVA
    CHECK(sow::Address(sow::ids::ClassDef::A) == gog + 0x1300);
    CHECK(sow::Address(sow::ids::VTable::A) == nullptr);              // GOG lacks it
    header(steam, 0x5B7F5782u, 0x73FD000u);
    CHECK(sow::Init(steam));
    CHECK(sow::Address(sow::ids::VTable::A) == steam + 0x200);
    std::printf("ok\n");
    return 0;
}
'''


def test_init_and_lookup_run():
    """Compiled and run: null before Init; Init refuses an unknown header (a known stamp with
    another size), a null module, and a known stamp and size without the MZ or the PE signature;
    each known header fills the table with module base + RVA, null for an ID the build lacks."""
    from sdkgen.cppcheck import compile_run
    with tempfile.TemporaryDirectory(prefix="sow_ids_") as tmp:
        ok, out = compile_run(_headers(tmp), RUN)
    assert ok and out == "ok", out


def test_a_lookup_is_one_read():
    """`sow::Address(id)` with a constant ID compiles to one memory read (roadmap 2.2's check): no
    call, no branch, no loop, on the generated headers."""
    from sdkgen.cppcheck import compile_asm
    include = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "include")
    ok, asm = compile_asm(include, '#include "sow/address.hpp"\n'
                                   'void* probe() { return sow::Address(sow::ids::GameBase::HasScriptTag); }\n')
    assert ok, asm
    start = re.search(r"^\?probe@@\S*\s+PROC", asm, re.M)
    assert start, asm
    body = asm[start.end():]
    body = body[:body.index("ENDP")]
    code = [" ".join(line.split(";")[0].split()) for line in body.splitlines()]
    code = [c for c in code if c and not c.startswith(("$", "npad", "?probe@@"))]
    assert len(code) == 2 and code[1] == "ret 0", code
    with open(os.path.join(include, "sow", "ids.hpp"), encoding="utf-8") as f:
        ids = f.read()
    k = int(re.search(r"namespace GameBase \{[^}]*?HasScriptTag = (\d+);", ids).group(1))
    assert re.match(rf"mov rax, QWORD PTR \?g_address@detail@sow@@\S*\+{k * 8}$", code[0]), code


def _class(functions, line_virtuals=()):
    from sdkgen.emit_cpp import class_header
    c = {"name": "A", "size": 16, "abstract": False, "flags": 0, "create_hook": 0, "unknown30": 8, "parent": None,
         "vtable": {"status": "resolved", "slot_count": 0}}
    return class_header(c, None, range(0), None, [], {}, {}, {}, {}, [], None, [], [], [], {}, functions,
                        set(line_virtuals))


def _fn(method, ret, params, status):
    return {"name": f"A::{method}", "class": "A", "method": method, "ret": ret, "params": [list(p) for p in params],
            "status": status, "evidence": [f"A:{method}"], "at": [("Steam", "0x10"), ("Gog", "0x20")]}


def test_the_methods_a_class_declares():
    """Roadmap 2.4: a method whose signature is proven is a call through its ID, `this` first; one
    whose return type is unproven is declared void and marked; an unproven one, or one a virtual
    along the class's line names (a member of that name would override it), stays a comment."""
    text = _class([_fn("Show", "bool", [], "proven"), _fn("Hide", None, [("bool", "bArg1")], "result"),
                   _fn("Track", None, [("int32", "nArg1")], "unproven"), _fn("GetVisible", "bool", [], "proven")],
                  ["GetVisible"])
    assert '#include "sow/address.hpp"' in text
    assert ("    bool Show() {\n        void* at = sow::Address(sow::ids::A::Show);\n        if (at == nullptr) {\n"
            "            sow::detail::Unavailable(sow::ids::A::Show);\n        }\n"
            "        return reinterpret_cast<bool (*)(A*)>(at)(this);\n    }") in text
    assert ("    SOW_UNPROVEN_RESULT void Hide(bool bArg1) {\n        void* at = sow::Address(sow::ids::A::Hide);\n"
            "        if (at == nullptr) {\n            sow::detail::Unavailable(sow::ids::A::Hide);\n        }\n"
            "        return reinterpret_cast<void (*)(A*, bool)>(at)(this, bArg1);\n    }") in text
    assert "    //   void Track(int32 nArg1); (unproven)  Lua A:Track; Steam 0x10, Gog 0x20" in text
    assert "    //   bool GetVisible(); (a virtual's name)  Lua A:GetVisible; Steam 0x10, Gog 0x20" in text
    assert "GetVisible() {" not in text and "Track(int32 nArg1) {" not in text
    assert '#include "sow/address.hpp"' not in _class([_fn("Track", None, [], "unproven")])
    # a method one known build has no address for is not declared: its call could not happen there
    lone = _class([dict(_fn("Lone", "bool", [], "proven"), everywhere=False)])
    assert "    //   bool Lone(); (not on every build)  Lua A:Lone; Steam 0x10, Gog 0x20" in lone
    assert "Lone() {" not in lone


def test_a_method_call_is_one_read_and_a_jump():
    """A declared method's call (GameBase::HasScriptTag) compiles to one read of its address and a
    call or jump through it, on the generated headers."""
    from sdkgen.cppcheck import compile_asm
    include = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "include")
    ok, asm = compile_asm(include, '#include "sow/sow.hpp"\n'
                                   'bool probe(sow::GameBase* g, const char* t) { return g->HasScriptTag(t); }\n')
    assert ok, asm[-3000:]
    start = re.search(r"^\?probe@@\S*\s+PROC", asm, re.M)
    body = asm[start.end():]
    code = [" ".join(line.split(";")[0].split()) for line in body[:body.index("ENDP")].splitlines()]
    code = [c for c in code if c and not c.startswith(("$", "npad", "?probe@@"))]
    with open(os.path.join(include, "sow", "ids.hpp"), encoding="utf-8") as f:
        k = int(re.search(r"namespace GameBase \{[^}]*?HasScriptTag = (\d+);", f.read()).group(1))
    reads = [c for c in code if "g_address@" in c]
    assert len(reads) == 1 and reads[0].endswith(f"+{k * 8}"), code
    assert any(c in ("rex_jmp rax", "jmp rax", "call rax") for c in code), code
    # the one other call is the unavailable path's, taken where the address is null
    assert [c for c in code if c.startswith("call") and c != "call rax"] == \
        ["call ?Unavailable@detail@sow@@YAXI@Z"], code
    assert any(c.startswith("test rax, rax") for c in code), code


CALL = r'''
#include <cstdio>
#include "sow/classes/A.hpp"

static sow::uint32 seen = 0;
static void handler(sow::uint32 id) { seen = id; throw 7; }

int main() {
    sow::OnUnavailable = handler;
    auto* a = reinterpret_cast<sow::A*>(&seen);      // any object: the call must not happen
    try {
        a->Show();
        std::printf("FAIL: no throw\n");
        return 1;
    } catch (int) {
    }
    if (seen != sow::ids::A::Show) {
        std::printf("FAIL: id %u\n", static_cast<unsigned>(seen));
        return 1;
    }
    std::printf("ok\n");
    return 0;
}
'''


def test_a_method_without_its_address_is_never_called():
    """Before Init a declared method's address is null: its call reaches sow::OnUnavailable with
    the method's ID (here a handler that throws) and never jumps to address 0."""
    from sdkgen.cppcheck import compile_run
    from sdkgen.emit_cpp import core_header
    with tempfile.TemporaryDirectory(prefix="sow_call_") as tmp:
        def w(path, text):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        w(os.path.join(tmp, "sow", "core.hpp"), core_header([]))
        emit_ids.write(tmp, {"steam-1.21": {"A::Show": "0x100"}}, KNOWN, BANNER, w)
        w(os.path.join(tmp, "sow", "classes", "A.hpp"), _class([_fn("Show", "bool", [], "proven")]))
        ok, out = compile_run(tmp, CALL)
    assert ok and out == "ok", out


def test_a_method_on_every_build():
    """functions_by_class: a method's addresses on every build that names it, and whether every
    known build does (only such a method is declared callable)."""
    from sdkgen.__main__ import functions_by_class
    def cat(names):
        return {"arguments": {"functions": {"functions": [
            {"name": f"A::{n}", "class": "A", "method": n, "function": f"0x{k + 1:x}0", "status": "proven"} for k, n in enumerate(names)]}}}
    got = functions_by_class({"steam-1.21": cat(["Show", "Hide"]), "gog-1.21": cat(["Show"])}, "steam-1.21")
    assert [(f["method"], f["at"], f["everywhere"]) for f in got["A"]] == [
        ("Hide", [("Steam", "0x20")], False), ("Show", [("Steam", "0x10"), ("Gog", "0x10")], True)]


def test_the_steam_exes_header(steam_table):
    """The PE identity sow::Init matches for Steam (builds.KNOWN) is the exe's own."""
    assert (KNOWN["steam-1.21"]["pe_timestamp"], KNOWN["steam-1.21"]["size_of_image"]) == \
        (steam_table.pe.timestamp, steam_table.pe.size_of_image)


def test_the_gog_exes_header(gog_table):
    assert (KNOWN["gog-1.21"]["pe_timestamp"], KNOWN["gog-1.21"]["size_of_image"]) == \
        (gog_table.pe.timestamp, gog_table.pe.size_of_image)
