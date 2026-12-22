# SPDX-License-Identifier: MIT
"""What class an object is (sdkgen/emit_cast.py, include/sow/cast.hpp, roadmap 4.2): every class of the engine's list asked
of an object of every other, in a program whose class records are the exe's, laid out here; and what does not compile."""

import json
import os
import re

import pytest

from sdkgen.cppcheck import compile_check, compile_run, find_vcvars
from sdkgen.emit_cast import cast_hpp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INCLUDE = os.path.join(ROOT, "include")


def row(parent, record):
    return {"parent": parent, "classdef_parent": record}


def test_the_text():
    """Every class with its ID; those whose C++ base is not their record's parent, with that base."""
    text = cast_hpp({"BaseClass": row(None, None), "Actor": row("Mover", "BaseClass"), "Mover": row("BaseClass", "BaseClass")}, "// test\n")
    assert text.startswith("// test\n#pragma once\n") and "\n\nclass Actor;\nclass Mover;\n\nnamespace detail {" in text
    assert re.findall(r"kClassDefOf<(\w+)> = ids::ClassDef::(\w+);", text) == [(n, n) for n in ("Actor", "BaseClass", "Mover")]
    assert re.findall(r"\{ ids::ClassDef::(\w+), ids::ClassDef::(\w+) \}", text) == [("Actor", "Mover")]


def test_what_is_refused():
    """A class whose record has a parent but that has no C++ base: the line would end there."""
    with pytest.raises(ValueError, match=r"no C\+\+ base: \['B'\]"):
        cast_hpp({"A": row(None, None), "B": row(None, "A"), "C": row("A", "B")}, "")


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_no_class_need_have_another_base():
    """Where every C++ base is its record's parent, the list of the others is empty, and that is C++ too."""
    text = cast_hpp({"BaseClass": row(None, None), "GameBase": row("BaseClass", "BaseClass")}, "").replace("#pragma once", "")
    assert "std::array<OtherBase, 0> kOtherBases = {{\n}};" in text
    ok, out = compile_check(INCLUDE, text + '#include "sow/classes/GameBase.hpp"\nbool Is(const sow::BaseClass* p) { return sow::IsA<sow::GameBase>(p); }\n')
    assert ok, out[-2000:]


def lines():
    """({a class: its record's parent}, {a class: its C++ base, as its header has it})."""
    with open(os.path.join(ROOT, "data", "steam-1.21", "classes.json"), encoding="utf-8") as f:
        record = {c["name"]: c["parent"] for c in json.load(f)["classes"]}
    base = {}
    for n in record:
        with open(os.path.join(INCLUDE, "sow", "classes", f"{n}.hpp"), encoding="utf-8") as f:
            base[n] = re.search(rf"^class {n}(?: : public (\w+))? \{{$", f.read(), re.M)[1]
    return record, base


def line(n, up):
    return [n] + (line(up[n], up) if up[n] else [])


ASKS = r"""
#include <cstdio>
#include "sow/sow.hpp"
using namespace sow;
static ClassDef g_aRecords[@COUNT@];
static const ClassDef* g_aInfo[@COUNT@];
static BaseClass* Object(int i) {                       // of the i-th class: only its class info is read
    alignas(16) static unsigned char s_aObject[sizeof(BaseClass)];
    g_aInfo[i] = &g_aRecords[i];
    auto* p = reinterpret_cast<BaseClass*>(s_aObject);
    p->m_pClassInfo = &g_aInfo[i];
    return p;
}
template <class T> static void Ask(const char* pName) {
    std::printf("%s ", pName);
    for (int i = 0; i < @COUNT@; ++i) {
        BaseClass* p = Object(i);
        const T* pCast = Cast<T>(static_cast<const BaseClass*>(p));
        const bool bIs = IsA<T>(p);
        if ((pCast != nullptr) != bIs || (Cast<T>(p) != nullptr) != bIs || (bIs && static_cast<const BaseClass*>(pCast) != p)) { std::printf("!"); }
        std::printf("%d", bIs ? 1 : 0);
    }
    std::printf("\n");
}
int main() {
    g_aRecords[0].m_ClassName = "First";
    BaseClass* p = Object(0);
    if (IsA<BaseClass>(p) || Cast<NPC>(p) != nullptr) { return 1; }                          // before sow::Init
    @RECORDS@
    if (ClassOf(nullptr) != nullptr || ClassName(nullptr) != nullptr || IsA<BaseClass>(nullptr)) { return 2; }
    if (std::strcmp(ClassName(p), "@FIRST@") != 0 || ClassOf(p) != &g_aRecords[0]) { return 3; }
    p->m_pClassInfo = nullptr;
    if (ClassOf(p) != nullptr || ClassName(p) != nullptr || IsA<BaseClass>(p)) { return 4; }
    @ASKS@
    return 0;
}
"""


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_every_class_asked_of_an_object_of_every_class():
    """The answer is the headers' own line of bases, whatever the records' parents are."""
    record, base = lines()
    names = sorted(record)
    at = {n: i for i, n in enumerate(names)}
    asked = [n for n in names if line(n, base)[-1] == "BaseClass"]
    records = "\n    ".join(f'g_aRecords[{i}].m_ClassName = "{n}"; g_aRecords[{i}].m_ParentClass = {f"&g_aRecords[{at[record[n]]}]" if record[n] else "nullptr"}; '
                            f"detail::g_address[ids::ClassDef::{n}] = &g_aRecords[{i}];" for n, i in at.items())
    ok, out = compile_run(INCLUDE, ASKS.replace("@COUNT@", str(len(names))).replace("@FIRST@", names[0]).replace("@RECORDS@", records)
                          .replace("@ASKS@", "\n    ".join(f'Ask<{n}>("{n}");' for n in asked)))
    assert ok, out[-2000:]
    got = dict(ln.split(" ") for ln in out.split("\n"))
    assert (len(names), len(asked)) == (443, 374) and got == {t: "".join(str(int(t in line(n, base))) for n in names) for t in asked}
    engine = {t: "".join(str(int(t in line(n, record))) for n in names) for t in asked}
    assert sum(got[t] != engine[t] for t in asked) == 10, "the records alone say otherwise of ten classes"


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
@pytest.mark.parametrize("asked, said", [("BrushBase", "outside BaseClass's line"), ("ClassDef", "no class of the engine's class list")])
def test_control_what_no_object_can_be(asked, said):
    code = '#include "sow/sow.hpp"\nbool Is(const sow::BaseClass* p) {{ return sow::IsA<sow::{}>(p); }}\n'
    assert compile_check(INCLUDE, code.format("Quest"))[0]
    ok, out = compile_check(INCLUDE, code.format(asked))
    assert not ok and said in out
