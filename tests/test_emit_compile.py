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
