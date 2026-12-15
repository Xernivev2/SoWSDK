# SPDX-License-Identifier: MIT
"""The generated headers compile, and the compile check can fail.

The negative controls matter more than the pass: a check nobody has seen fail
proves nothing. Each control breaks one header in a copy and must fail.
"""

import os
import re
import shutil

import pytest

from sdkgen.cppcheck import check_umbrella, compile_asm, compile_check, find_vcvars
from sdkgen.emit_cpp import emit
from sdkgen.facts import Layout, check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INCLUDE = os.path.join(ROOT, "include")

pytestmark = pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")


def _edit(path, pattern, repl):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    new, n = re.subn(pattern, repl, text, count=1)
    assert n == 1, f"control could not apply {pattern!r} to {path}"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)


@pytest.fixture(scope="module")
def have_headers():
    if not os.path.isfile(os.path.join(INCLUDE, "sow", "sow.hpp")):
        pytest.skip("headers not generated yet (python -m sdkgen all)")


def test_generated_headers_compile(have_headers):
    ok, out = check_umbrella(INCLUDE)
    assert ok, out[-3000:]


def test_control_wrong_size_fails(have_headers, tmp_path):
    inc = str(tmp_path / "include")
    shutil.copytree(INCLUDE, inc)
    _edit(os.path.join(inc, "sow", "classes", "CCharacter.hpp"),
          r"sizeof\(CCharacter\) == 0x2C60", "sizeof(CCharacter) == 0x2C68")
    ok, out = check_umbrella(inc)
    assert not ok and "CCharacter size" in out


def test_control_shifted_member_fails(have_headers, tmp_path):
    """8 more bytes of padding before m_pCombat moves it off +0x26A8."""
    inc = str(tmp_path / "include")
    shutil.copytree(INCLUDE, inc)
    path = os.path.join(inc, "sow", "classes", "CCharacter.hpp")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"uint8 (_pad_[0-9A-F]+)\[(0x[0-9A-F]+)\];\n    void\* m_pCombat;", text)
    assert m, "no padding right before m_pCombat"
    _edit(path, re.escape(m.group(0)),
          f"uint8 {m.group(1)}[{hex(int(m.group(2), 16) + 8)}];\n    void* m_pCombat;")
    ok, out = check_umbrella(inc)
    assert not ok and "CCharacter::m_pCombat" in out


def test_virtual_slot_lands_where_the_table_says(have_headers):
    """The compiler must read the engine's table entry for each declared slot.

    GameBase declares slots 0x20..0x22 and CCharacter continues at 0x23, so
    NPC's Unk_023 reads byte 0x118 (280) of the table and Unk_022 byte 0x110
    (272); the named BaseClass slot SetVisible (0x18) reads byte 192, and
    CPlayerObj's last slot (0x89) byte 1096. An off-by-N anywhere in the
    inherited count shows here.
    """
    src = ('#include "sow/sow.hpp"\n'
           'extern "C" void call_23(sow::NPC* p) { p->Unk_023(); }\n'
           'extern "C" void call_22(sow::NPC* p) { p->Unk_022(); }\n'
           'extern "C" void call_18(sow::GameBase* p) { p->SetVisible(); }\n'
           'extern "C" void call_89(sow::CPlayerObj* p) { p->Unk_089(); }\n')
    ok, asm = compile_asm(INCLUDE, src)
    assert ok, asm[-3000:]
    for disp in ("+280]", "+272]", "+192]", "+1096]"):
        assert disp in asm, disp


def test_unproven_signature_warns_on_use(have_headers):
    """A named slot whose signature is unproven must not be called silently."""
    src = ('#include "sow/sow.hpp"\n'
           "void f(sow::GameBase* p) { p->SetVisible(); }\n"
           "int main() { return 0; }\n")
    ok, out = compile_check(INCLUDE, src)
    assert not ok and "C4996" in out and "signature not yet proven" in out


def test_unknown_slot_warns_on_use(have_headers):
    """An Unk_ slot holds the later slots in place; calling one must not pass silently either."""
    src = ('#include "sow/sow.hpp"\n'
           "void f(sow::NPC* p) { p->Unk_03E(); }\n"
           "int main() { return 0; }\n")
    ok, out = compile_check(INCLUDE, src)
    assert not ok and "C4996" in out and "name and signature unknown" in out


# The named slots in the README status table, measured 2026-12-14. A new name
# changes this number on purpose: the README's must change with it.
NAMED_SLOTS = 56

_TABLE_CALL = re.compile(r"^\s*(?:call|jmp|rex_jmp)\s+QWORD PTR \[\w+(?:\+(\d+))?\]", re.M)


def _table_reads(asm):
    """Function name -> byte offset of every call through a table in it, from a /FA listing."""
    return {name: [int(d or 0) for d in _TABLE_CALL.findall(body)]
            for name, body in re.findall(r"^(\w+)\s+PROC\b.*?\n(.*?)^\1\s+ENDP", asm, re.M | re.S)}


def _named_slots():
    """(declaring class, slot, name) for every named slot, from the committed data/ (no exe)."""
    from sdkgen import derive
    from sdkgen.__main__ import _catalogs, slot_plan
    classes, _, _, _, plan, binds = slot_plan(_catalogs(), "steam-1.21")
    named, _ = derive.slot_names(classes, plan, binds)
    return sorted((c, s, v["name"]) for (c, s), v in named.items())


def test_every_named_slot_lands_where_the_table_says(have_headers):
    """Each named virtual, called through the class that declares it, reads its own slot.

    The slot is the engine's index, from the binding that names it; the offset
    is what MSVC compiles from the header. One probe function per slot, checked
    per function: with 56 probes in one listing, one probe's offset could
    otherwise stand in for another's missing one.
    """
    slots = _named_slots()
    assert len(slots) == NAMED_SLOTS
    src = ['#include "sow/sow.hpp"', "#pragma warning(disable: 4996)"]
    src += [f'extern "C" void probe_{c}_{s:03X}(sow::{c}* p) {{ p->{name}(); }}'
            for c, s, name in slots]
    ok, asm = compile_asm(INCLUDE, "\n".join(src) + "\n")
    assert ok, asm[-3000:]
    reads = _table_reads(asm)
    wrong = {}
    for c, s, name in slots:
        got = reads.get(f"probe_{c}_{s:03X}")
        if got != [s * 8]:
            wrong[f"{c}::{name} (slot 0x{s:X}, byte {s * 8})"] = got
    assert not wrong, wrong


def test_msvc_groups_overloaded_virtuals():
    """Measured 2026-12-14 on MSVC 19.52: overloads do not keep declaration order.

    MSVC pulls every overload of a name up to the name's first declaration, in
    reverse declaration order. Declared a, f(int), b, f(float), c, the table is
    a, f(float), f(int), b, c. This is why a name may not repeat along an
    inheritance line (derive.slot_names): once slots carry parameter lists, a
    repeated name would be an overload and would move slots.
    """
    src = ("struct Probe {\n"
           "    virtual void a();\n"
           "    virtual void f(int);\n"
           "    virtual void b();\n"
           "    virtual void f(float);\n"
           "    virtual void c();\n"
           "};\n"
           'extern "C" void call_a(Probe* p) { p->a(); }\n'
           'extern "C" void call_f_int(Probe* p) { p->f(1); }\n'
           'extern "C" void call_b(Probe* p) { p->b(); }\n'
           'extern "C" void call_f_float(Probe* p) { p->f(1.0f); }\n'
           'extern "C" void call_c(Probe* p) { p->c(); }\n')
    ok, asm = compile_asm(INCLUDE, src)
    assert ok, asm[-3000:]
    reads = _table_reads(asm)
    assert {k: reads.get(k) for k in ("call_a", "call_f_float", "call_f_int", "call_b", "call_c")} \
        == {"call_a": [0], "call_f_float": [8], "call_f_int": [16], "call_b": [24], "call_c": [32]}


def _synthetic(tmp_path):
    classes = {
        "Root": {"name": "Root", "parent": None, "children": ["Leaf"], "size": 0x20,
                 "flags": 1, "abstract": False, "unknown30": 8},
        "Leaf": {"name": "Leaf", "parent": "Root", "children": [], "size": 0x40,
                 "flags": 1, "abstract": False, "unknown30": 8},
    }
    layout = Layout({n: {"parent": c["parent"], "size": c["size"]} for n, c in classes.items()},
                    {"Root": True})
    members, errors = check({"classes": {
        "Root": {"members": [{"offset": "0x10", "name": "m_v", "type": "float[2]",
                              "status": "MEASURED", "evidence": "e"}]},
        "Leaf": {"members": [{"offset": "0x24", "name": "m_vPos", "type": "LTVector",
                              "status": "MEASURED", "evidence": "e"},
                             {"offset": "0x30", "name": "m_p", "type": "ptr:Root",
                              "status": "MEASURED", "evidence": "e"}]}}}, layout)
    assert errors == []
    inc = str(tmp_path / "include")
    stats = emit(inc, classes, ["Root", "Leaf"], {"Root": 3, "Leaf": 5}, members,
                 slot_names={("Leaf", 4): {"name": "Jump", "evidence": ["Leaf:Jump"]}})
    return inc, stats


def test_synthetic_hierarchy_round_trip(tmp_path):
    inc, stats = _synthetic(tmp_path)
    assert (stats["virtuals_declared"], stats["virtuals_named"]) == (5, 1)
    src = ('#include "sow/sow.hpp"\n'
           "static_assert(sizeof(sow::Leaf) == 0x40);\n"
           "static_assert(offsetof(sow::Leaf, m_vPos) == 0x24);\n"
           "int main() { return 0; }\n")
    ok, out = compile_check(inc, src)
    assert ok, out[-3000:]


def test_synthetic_control_shifted_member_fails(tmp_path):
    inc, _ = _synthetic(tmp_path)
    _edit(os.path.join(inc, "sow", "classes", "Leaf.hpp"), r"_pad_0020\[0x4\]", "_pad_0020[0x8]")
    ok, out = compile_check(inc, '#include "sow/sow.hpp"\nint main() { return 0; }\n')
    assert not ok and "Leaf::m_vPos" in out
