# SPDX-License-Identifier: MIT
"""The generated headers compile, and the compile check can fail.

The negative controls matter more than the pass: a check nobody has seen fail
proves nothing. Each control breaks one header in a copy and must fail.
"""

import os
import re
import shutil
import struct

import pytest

from sdkgen import cppcheck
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


BESIDE_WINDOWS = """#include <windows.h>
#include "sow/enums.hpp"
static_assert(sizeof(sow::EActions) == 4 && int(sow::EActions::Forward) == 1);
"""


def test_the_enums_compile_beside_windows(have_headers):
    """No name of an enum's value is a macro of <windows.h>."""
    ok, out = compile_check(INCLUDE, BESIDE_WINDOWS)
    assert ok, out[-3000:]


def test_control_an_enum_value_named_like_a_macro_fails(have_headers, tmp_path):
    inc = str(tmp_path / "include")
    shutil.copytree(INCLUDE, inc)
    _edit(os.path.join(inc, "sow", "enums.hpp"), r" Reverse = 2,", " ERROR = 2,")
    assert not compile_check(inc, BESIDE_WINDOWS)[0]


def test_control_wrong_size_fails(have_headers, tmp_path):
    inc = str(tmp_path / "include")
    shutil.copytree(INCLUDE, inc)
    _edit(os.path.join(inc, "sow", "classes", "CCharacter.hpp"),
          r"sizeof\(CCharacter\) == 0x2C60", "sizeof(CCharacter) == 0x2C68")
    ok, out = check_umbrella(inc)
    assert not ok and "CCharacter size" in out


def test_control_shifted_member_fails(have_headers, tmp_path):
    """8 bytes of padding put in before m_pCombat move it off +0x26A8."""
    inc = str(tmp_path / "include")
    shutil.copytree(INCLUDE, inc)
    _edit(os.path.join(inc, "sow", "classes", "CCharacter.hpp"), r"    CCharacterCombatView\* m_pCombat;",
          "    uint8 _pad_test[8];\n    CCharacterCombatView* m_pCombat;")
    ok, out = check_umbrella(inc)
    assert not ok and "CCharacter::m_pCombat" in out


def test_a_views_fields_land_where_the_engine_reads_them(have_headers):
    """Roadmap 3.4: through m_pCombat's view, health is the float at +0x42C (1068) of the object
    CCharacter's +0x26A8 (9896) points to, as GetHealth's method reads it; through NPC's +0x2CE8
    (11496), CanGiveUpOnPlayer is the byte at +0xCBD (3261) SetCanGiveUpOnPlayer stores."""
    src = ('#include "sow/sow.hpp"\n'
           'extern "C" float health(sow::CCharacter* c) { return c->m_pCombat->m_fHealth; }\n'
           'extern "C" unsigned char give_up(sow::NPC* n) { return n->m_pUnk2CE8->m_bCanGiveUpOnPlayer; }\n')
    ok, asm = compile_asm(INCLUDE, src)
    assert ok, asm[-3000:]
    body = dict(re.findall(r"^(\w+)\s+PROC\b.*?\n(.*?)^\1\s+ENDP", asm, re.M | re.S))
    assert re.search(r"\+9896\]", body["health"]) and re.search(r"\+1068\]", body["health"]), body["health"]
    assert re.search(r"\+11496\]", body["give_up"]) and re.search(r"\+3261\]", body["give_up"]), body["give_up"]


def test_control_a_shifted_view_field_fails(have_headers, tmp_path):
    """Four bytes put in before the health in m_pCombat's view move its fields off their offsets."""
    inc = str(tmp_path / "include")
    shutil.copytree(INCLUDE, inc)
    _edit(os.path.join(inc, "sow", "views", "CCharacterCombatView.hpp"), r"    float m_fHealthMax;", "    float m_fTest;\n    float m_fHealthMax;")
    ok, out = check_umbrella(inc)
    assert not ok and "CCharacterCombatView::m_fHealthMax" in out


def test_a_view_cannot_be_made(have_headers, monkeypatch):
    """A view has no size: it cannot be made, by braces neither (C2512; in C++17, where a struct with a deleted constructor
    is still an aggregate, too), nor copied, only used through the member (C2280)."""
    monkeypatch.setattr(cppcheck, "FLAGS", [f.replace("c++20", "c++17") for f in cppcheck.FLAGS])
    for body in ("sow::CCharacter::CombatView v;", "sow::CCharacter::CombatView v{};", "sow::NPC::Unk2CE8View v{};", "void g(sow::CCharacter::CombatView* p) { auto v = *p; }"):
        ok, out = compile_check(INCLUDE, '#include "sow/sow.hpp"\n'
                                         + (f"void f() {{ {body} }}\n" if "void g" not in body else body + "\n")
                                         + "int main() { return 0; }\n")
        assert not ok and ("C2280" in out or "{}" in body and "C2512" in out), body


def test_virtual_slot_lands_where_the_table_says(have_headers):
    """The compiler must read the engine's table entry for each declared slot.

    GameBase declares slots 0x20..0x22 and CCharacter continues at 0x23, so
    NPC's Unk_023 reads byte 0x118 (280) of the table and Unk_022 byte 0x110
    (272); the named BaseClass slot SetVisible (0x18) reads byte 192, and
    CPlayerObj's last slot (0x89) byte 1096. An off-by-N anywhere in the
    inherited count shows here.
    """
    src = ('#include "sow/sow.hpp"\n#pragma warning(disable: 4996)\n'
           'extern "C" void call_23(sow::NPC* p) { p->Unk_023(); }\n'
           'extern "C" void call_22(sow::NPC* p) { p->Unk_022(nullptr, 0, 0); }\n'
           'extern "C" void call_18(sow::GameBase* p) { p->SetVisible(true); }\n'
           'extern "C" void call_89(sow::CPlayerObj* p) { p->Unk_089(); }\n')
    ok, asm = compile_asm(INCLUDE, src)
    assert ok, asm[-3000:]
    for disp in ("+280]", "+272]", "+192]", "+1096]"):
        assert disp in asm, disp


def test_unproven_signature_warns_on_use(have_headers):
    """A named slot whose signature is unproven must not be called silently. No named slot has one
    since roadmap 1.5's limits closed (SetSpawnArea's r8 is a bool), so the marker is held where
    the generator writes it (slot_decl) and on a declaration of its own."""
    from sdkgen.emit_cpp import slot_decl
    sig = {"status": "unproven", "ret": None, "params": [("void*", "pArg1"), ("uint8", "nArg2")]}
    assert slot_decl(0x6A, {"name": "SetSpawnArea"}, sig) == \
        "SOW_UNPROVEN_SIGNATURE virtual void SetSpawnArea(void* pArg1, uint8 nArg2);"
    assert slot_decl(0x6A, {"name": "SetSpawnArea"}, None) == "SOW_UNPROVEN_SIGNATURE virtual void SetSpawnArea();"
    src = ('#include "sow/sow.hpp"\n'
           "struct T { SOW_UNPROVEN_SIGNATURE void f(); };\n"
           "void g(T* p) { p->f(); }\n"
           "int main() { return 0; }\n")
    ok, out = compile_check(INCLUDE, src)
    assert not ok and "C4996" in out and "signature not yet proven" in out


def test_unproven_result_warns_on_use(have_headers):
    """Parameters proven, return type not: a call warns, through NPC's override of the slot and
    through GameBase, which inherits BaseClass's declaration of it (RemoveFromWorld: neither of its
    implementations is read as returning nothing)."""
    for cls in ("GameBase", "NPC"):
        src = ('#include "sow/sow.hpp"\n'
               f"void f(sow::{cls}* p) {{ p->RemoveFromWorld(); }}\n"
               "int main() { return 0; }\n")
        ok, out = compile_check(INCLUDE, src)
        assert not ok and "C4996" in out and "return type not proven" in out, cls


def test_a_proven_signature_compiles_clean(have_headers):
    """GetVisible is proven whole, and SetVisible since one of its implementations returns nothing
    and none a value (roadmap 3.11): a call needs no suppression, warnings as errors."""
    src = ('#include "sow/sow.hpp"\n'
           "bool f(sow::GameBase* p) { return p->GetVisible(); }\n"
           "void s(sow::NPC* p) { p->SetVisible(true); }\n"
           "bool g(sow::NPC* p) { return p->GetVisible(); }\n"
           "bool h(sow::CCharacter* p) { return p->HasTag(\"x\"); }\n"
           "int main() { return 0; }\n")
    ok, out = compile_check(INCLUDE, src)
    assert ok, out[-3000:]


def test_a_free_function_calls_cleanly(have_headers):
    """Roadmap 3.10: a static Lua function's free function is declared in sow::script::<class> as a
    call through the running build's address of it. System::GetPlayer and Math::GetRandomInt are
    proven whole: calls need no suppression, warnings as errors."""
    src = ('#include "sow/sow.hpp"\n'
           "sow::BaseClass* f() { return sow::script::System::GetPlayer(); }\n"
           "sow::int32 g() { return sow::script::Math::GetRandomInt(1, 6); }\n"
           "int main() { return 0; }\n")
    ok, out = compile_check(INCLUDE, src)
    assert ok, out[-3000:]


def test_a_free_function_with_an_unproven_result_warns(have_headers):
    """System::DisableAlarm's parameters are proven, its return type not: declared void and marked,
    a call warns (C4996), as a method's does."""
    src = ('#include "sow/sow.hpp"\n'
           "void f(sow::db::AI_SpawnAmbientAlarmArea* p) { sow::script::System::DisableAlarm(p); }\n"
           "int main() { return 0; }\n")
    ok, out = compile_check(INCLUDE, src)
    assert not ok and "C4996" in out and "return type not proven" in out


def test_a_script_namespace_named_like_a_class_still_names_the_class(have_headers, tmp_path):
    """Inside namespace sow::script::CPlayerObj a bare CPlayerObj is that namespace, not the class,
    so a free function's class types are written sow::CPlayerObj*. A made-up header in a copy of
    the headers compiles and calls; the same header with the bare name does not."""
    from sdkgen.emit_cpp import script_header
    inc = tmp_path / "include"
    shutil.copytree(INCLUDE, inc)
    f = {"name": "CPlayerObj::ActivateAchievement", "class": "CPlayerObj", "method": "ActivateAchievement",
         "function": "0x10", "ret": "CPlayerObj*", "params": [("CPlayerObj*", "pOther")], "status": "proven",
         "evidence": ["CPlayerObj:ActivateAchievement"], "at": [("steam-1.21", "0x10")], "everywhere": True}
    text = script_header("CPlayerObj", [f])
    assert "inline sow::CPlayerObj* ActivateAchievement(sow::CPlayerObj* pOther) {" in text
    made = inc / "sow" / "script" / "Made.hpp"
    made.parent.mkdir(exist_ok=True)
    made.write_text(text, encoding="utf-8")
    src = ('#include "sow/sow.hpp"\n#include "sow/script/Made.hpp"\n'
           "sow::CPlayerObj* f(sow::CPlayerObj* p) { return sow::script::CPlayerObj::ActivateAchievement(p); }\n"
           "int main() { return 0; }\n")
    ok, out = compile_check(str(inc), src)
    assert ok, out[-3000:]
    made.write_text(text.replace("sow::CPlayerObj*", "CPlayerObj*"), encoding="utf-8")
    ok, _out = compile_check(str(inc), src)
    assert not ok


def test_unknown_slot_warns_on_use(have_headers):
    """An Unk_ slot holds the later slots in place; calling one must not pass silently either,
    declared on the class (CCharacter's 0x24) or overridden there (AINodeAnimate's 0x15). One whose signature its
    code proves says so, whole (0x71, and 0x9, which CCharacter overrides) or without the return type (0x43, 0x82),
    and still warns."""
    unknown, whole = "name and signature unknown", "name unknown; parameters and return type read from the slot's code"
    for cls, call, said in (("NPC", "p->Unk_024();", unknown), ("AINodeAnimate", "p->Unk_015();", unknown),
                            ("NPC", "p->Unk_071(1u);", whole), ("NPC", "p->Unk_009();", whole),
                            ("NPC", "p->Unk_043(true);", "return type not proven (declared void)"),
                            ("NPC", "p->Unk_082(nullptr);", "return type not proven (declared void)")):
        src = ('#include "sow/sow.hpp"\n'
               f"void f(sow::{cls}* p) {{ {call} }}\n"
               "int main() { return 0; }\n")
        ok, out = compile_check(INCLUDE, src)
        assert not ok and "C4996" in out and said in out, call


# The named slots in the README status table, measured 2026-12-14. A new name
# changes this number on purpose: the README's must change with it.
NAMED_SLOTS = 64

_TABLE_CALL = re.compile(r"^\s*(?:call|jmp|rex_jmp)\s+QWORD PTR \[\w+(?:\+(\d+))?\]", re.M)


def _table_reads(asm):
    """Function name -> byte offset of every call through a table in it, from a /FA listing."""
    return {name: [int(d or 0) for d in _TABLE_CALL.findall(body)]
            for name, body in re.findall(r"^(\w+)\s+PROC\b.*?\n(.*?)^\1\s+ENDP", asm, re.M | re.S)}


def _plan():
    """Steam's classes, slot plan, named slots, their signatures, with the records among their parameters typed, and arguments.json (no exe)."""
    from sdkgen import derive, signatures
    from sdkgen.__main__ import _catalogs, slot_plan
    cats = _catalogs()
    classes, _, _, _, plan, binds = slot_plan(cats, "steam-1.21")
    named, _ = derive.slot_names(classes, plan, binds)
    args = cats["steam-1.21"]["arguments"]
    return classes, plan, named, _with_records(cats, signatures.signatures(classes, named, args)), args


def _with_records(cats, sigs):
    """The signatures as the headers declare them: the parameters and results that are the database's records typed (roadmap 3.21)."""
    from sdkgen import categories, recordparams, recordtypes, setnames
    from sdkgen.__main__ import slot_plan
    declared, names = {b: c["schemas"] for b, c in cats.items()}, sorted(cats["steam-1.21"]["database"]["categories"])
    types = recordtypes.Types(declared["steam-1.21"]["types"])
    of, _against = categories.types_of(names, {b: c["database"]["read_as"] for b, c in cats.items()}, types)
    known = recordparams.Records({b: c["arguments"] for b, c in cats.items()}, of, types, {**setnames.declared(declared), **categories.as_settings(names, of)})
    return known.slots(sigs, {b: slot_plan(cats, b)[0] for b in cats})


def _unnamed():
    """What the code proves of Steam's unnamed slots, for those whose signature the headers declare."""
    from sdkgen import slotproof
    from sdkgen.__main__ import _catalogs
    classes, plan, named, _sigs, args = _plan()
    return {k: g for k, g in _with_records(_catalogs(), slotproof.signatures(classes, plan, named, args)).items() if g["status"] != "partial"}


def _arg(t, j):
    """(C++ text, the value a compiled call puts in its place) of argument j of type t."""
    if t == "bool":
        return "true", 1
    if t.endswith("*"):
        base = t[:-1].replace("const ", "")
        cpp = t if base in ("void", "char") else f"sow::{t}"
        return f"reinterpret_cast<{cpp}>({0x1234 + j})", 0x1234 + j
    if t == "float":
        return f"{2.0 + j}f", struct.unpack("<I", struct.pack("<f", 2.0 + j))[0]
    return f"(sow::{t}){7 + j}", 7 + j


def _call(name, sig):
    if sig is None:
        return f"{name}()", []
    args = [_arg(t, j) for j, (t, _n) in enumerate(sig["params"])]
    return f"{name}({', '.join(a for a, _v in args)})", [v for _a, v in args]


def _named_slots():
    """(declaring class, slot, name, call, values passed) for every named slot."""
    _cl, _plan_, named, sigs, _a = _plan()
    return sorted((c, s, v["name"]) + tuple(_call(v["name"], sigs.get((c, s)))) for (c, s), v in named.items())


_SUB = {"dl": "rdx", "dx": "rdx", "edx": "rdx", "rdx": "rdx"}
_SUB.update({f"r{n}{x}": f"r{n}" for n in (8, 9) for x in ("", "b", "w", "d")})


def _passed(body):
    """What each parameter place holds at the first call through a table in a /FA listing:
    rdx, r8, r9, xmm1-3 and [rsp+N] (N in decimal), from the constants moved there."""
    regs = {}
    for line in body.splitlines():
        m = re.match(r"\s*(mov\w*)\s+(?:\w+ PTR )?([^,\s]+),\s*(?:\w+ PTR )?([^\s;]+)", line)
        if re.match(r"\s*(call|jmp|rex_jmp)\s+QWORD PTR \[\w+", line):
            return {k: v for k, v in regs.items()
                    if k in ("rdx", "r8", "r9", "xmm1", "xmm2", "xmm3") or k.startswith("[rsp+")}
        if not m:
            continue
        _op, dst, src = m.groups()
        val = int(src[len("__real@"):], 16) if src.startswith("__real@") else \
            regs.get(_SUB.get(src, src)) if not re.fullmatch(r"-?\d+", src) else int(src)
        regs[dst if dst.startswith("[rsp") or dst.startswith("xmm") else _SUB.get(dst, dst)] = val
    return {}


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
    src += [f'extern "C" void probe_{c}_{s:03X}(sow::{c}* p) {{ p->{call}; }}'
            for c, s, _name, call, _v in slots]
    ok, asm = compile_asm(INCLUDE, "\n".join(src) + "\n")
    assert ok, asm[-3000:]
    reads = _table_reads(asm)
    wrong = {}
    for c, s, name, _call_, _v in slots:
        got = reads.get(f"probe_{c}_{s:03X}")
        if got != [s * 8]:
            wrong[f"{c}::{name} (slot 0x{s:X}, byte {s * 8})"] = got
    assert not wrong, wrong


def test_each_argument_goes_where_the_engine_puts_it(have_headers):
    """A compiled call through the header passes each parameter in the place the engine's own call
    passes it (the binding's flow: rdx, r8, r9, xmm1-3, [rsp+0x20] ...): SetVisible(true) sets dl to
    1 before its jump through [vt+0xC0]; SetSpawnArea's second, a byte, goes in r8 as the engine's
    constant does."""
    _cl, _plan_, named, sigs, args = _plan()
    rows = {f"{r['class']}:{r['member']}": r for r in args["bindings"]}
    probes, want = [], {}
    for (c, s), v in sorted(named.items()):
        sig = sigs[(c, s)]
        if not sig["params"]:
            continue
        call, values = _call(v["name"], sig)
        f, = [f for f in rows[v["evidence"][0]]["flows"] if f["target"] == {"kind": "slot", "slot": s}]
        where = {p["position"]: p["via"] for p in f["params"]}
        where.update({x["position"]: x["via"] for x in f.get("live", [])})
        places = [where[k] for k in range(2, len(values) + 2)]
        places = [str(int(w[5:-1], 16)) if w.startswith("[rsp+") else w for w in places]
        want[f"pass_{c}_{s:03X}"] = dict(zip(places, values))
        probes.append(f'extern "C" void pass_{c}_{s:03X}(sow::{c}* p) {{ p->{call}; }}')
    assert len(probes) == 38                         # the named slots that take parameters
    ok, asm = compile_asm(INCLUDE, "\n".join(['#include "sow/sow.hpp"', "#pragma warning(disable: 4996)"] + probes) + "\n")
    assert ok, asm[-3000:]
    bodies = dict(re.findall(r"^(\w+)\s+PROC\b.*?\n(.*?)^\1\s+ENDP", asm, re.M | re.S))
    wrong = {}
    for fn, places in want.items():
        got = _passed(bodies[fn])
        got = {(k[5:-1] if k.startswith("[rsp+") else k): v for k, v in got.items()}
        if {k: got.get(k) for k in places} != places:
            wrong[fn] = (places, got)
    assert not wrong, wrong
    assert _passed(bodies["pass_BaseClass_018"]) == {"rdx": 1}


def test_each_unnamed_slot_is_called_as_its_code_reads(have_headers):
    """Each unnamed slot whose signature the code proves, called through the class that declares it,
    reads its own table entry and leaves each argument in the very place the slot's implementations
    read it from (slot_params: rdx, r8, r9, xmm1-3, or s5 on: [rsp+0x20] at the call)."""
    got = _unnamed()
    assert len(got) == 233
    src, want = ['#include "sow/sow.hpp"', "#pragma warning(disable: 4996)"], {}
    for (c, s), g in sorted(got.items()):
        call, values = _call(f"Unk_{s:03X}", g)
        want[f"un_{c}_{s:03X}"] = s * 8, dict(zip((r for r, _t, _k in g["reads"]), values))
        src.append(f'extern "C" void un_{c}_{s:03X}(sow::{c}* p) {{ p->{call}; }}')
    ok, asm = compile_asm(INCLUDE, "\n".join(src) + "\n")
    assert ok, asm[-3000:]
    reads, bodies = _table_reads(asm), dict(re.findall(r"^(\w+)\s+PROC\b.*?\n(.*?)^\1\s+ENDP", asm, re.M | re.S))
    wrong = {}
    for fn, (at, places) in want.items():
        passed = _passed(bodies[fn])
        passed = {f"s{int(k[5:-1]) // 8 + 1}" if k.startswith("[rsp+") else k: v for k, v in passed.items()}
        if reads.get(fn) != [at] or {k: passed.get(k) for k in places} != places:
            wrong[fn] = (at, places, reads.get(fn), passed)
    assert not wrong, wrong
    assert want["un_AINodeAbstract_03D"] == (0x1E8, {"rdx": 0x1234, "r8": 0x1235, "r9": 1})


def test_the_declaration_of_an_unnamed_slot():
    """`Unk_025` with the signature its code proves and the marker that says how much of it; one whose
    parameters are not proven keeps the bare declaration, and the comment says what is known."""
    from sdkgen.emit_cpp import slot_decl, unnamed_note
    sig = {"ret": "bool", "ret_proof": "a caller's use", "why": [], "status": "proven", "reads": [("rdx", "uint8", False)],
           "params": [("uint8", "nArg1")], "implementations": 1, "same_as": []}
    assert slot_decl(0x25, None, sig) == "SOW_UNNAMED_SLOT virtual bool Unk_025(uint8 nArg1);"
    assert slot_decl(0x25, None, sig, override=True) == "SOW_UNNAMED_SLOT bool Unk_025(uint8 nArg1) override;"
    assert unnamed_note(0x25, sig) == "slot 0x25, 1 implementation; returns bool: a caller's use"
    alone = dict(sig, ret=None, status="result", implementations=2, same_as=[("BrushBase", 0x25)])
    assert slot_decl(0x25, None, alone) == "SOW_UNNAMED_RESULT virtual void Unk_025(uint8 nArg1);"
    assert unnamed_note(0x25, alone) == "slot 0x25, 2 implementations; one function with BrushBase's"
    part = dict(sig, status="partial", why=["an implementation may read more"], reads=[("rdx", None, False)])
    assert slot_decl(0x25, None, part) == slot_decl(0x25, None, None) == "SOW_UNKNOWN_SLOT virtual void Unk_025();"
    assert unnamed_note(0x25, part) == \
        "slot 0x25, 1 implementation; takes at least rdx (type not proven); returns bool: a caller's use"
    assert "parameters not known" in unnamed_note(0x25, dict(part, reads=[]))


def test_an_unnamed_slot_returns_what_its_code_does(have_headers):
    """The declared return types compile as they are used: a bool from al, a float from xmm0, a pointer."""
    src = ('#include <type_traits>\n#include "sow/sow.hpp"\n#pragma warning(disable: 4996)\n'
           "static_assert(std::is_same_v<decltype(static_cast<sow::CCharacter*>(nullptr)->Unk_055()), float>);\n"
           "static_assert(std::is_same_v<decltype(static_cast<sow::CCharacter*>(nullptr)->Unk_071(1u)), bool>);\n"
           "static_assert(std::is_same_v<decltype(static_cast<sow::BaseClass*>(nullptr)->Unk_003()), void*>);\n"
           "static_assert(std::is_same_v<decltype(static_cast<sow::CCharacter*>(nullptr)->Unk_082(nullptr)), void>);\n"
           "int main() { return 0; }\n")
    ok, out = compile_check(INCLUDE, src)
    assert ok, out[-3000:]


def _overrides():
    """(class, slot, call) for every override the headers declare, as emit_cpp lists them."""
    from sdkgen import inheritance
    classes, plan, named, sigs, _a = _plan()
    unnamed = _unnamed()
    out = []
    for n, slots in inheritance.analyse(classes, plan)["overrides"].items():
        for i in slots:
            d = n
            while i not in plan[d]:
                d = classes[d]["parent"]
            v = named.get((d, i))
            call, _v = _call(v["name"], sigs.get((d, i))) if v else _call(f"Unk_{i:03X}", unnamed.get((d, i)))
            out.append((n, i, call))
    return sorted(out)


def test_every_override_lands_where_the_table_says(have_headers):
    """Each override, called through the class that declares it again, reads the same slot: the
    `override` specifier lets no declaration add one."""
    ovr = _overrides()
    assert len(ovr) == 1068
    src = ['#include "sow/sow.hpp"', "#pragma warning(disable: 4996)"]
    src += [f'extern "C" void ov_{c}_{s:03X}(sow::{c}* p) {{ p->{call}; }}' for c, s, call in ovr]
    ok, asm = compile_asm(INCLUDE, "\n".join(src) + "\n")
    assert ok, asm[-3000:]
    reads = _table_reads(asm)
    wrong = {f"{c} slot 0x{s:X}": reads.get(f"ov_{c}_{s:03X}") for c, s, _call_ in ovr
             if reads.get(f"ov_{c}_{s:03X}") != [s * 8]}
    assert not wrong, wrong


def test_the_headers_say_what_no_table_decides(have_headers):
    """NPC and CPlayerObj list the slots whose override nothing decides, CCharacter's own overrides
    are its (both of its tables share them), and its slot count says where it comes from (four of its slots
    only calls on a CCharacter show: inheritance.called)."""
    def read(name):
        with open(os.path.join(INCLUDE, "sow", "classes", f"{name}.hpp"), encoding="utf-8") as f:
            return f.read()
    npc, character = read("NPC"), read("CCharacter")
    assert "// not decided whether NPC overrides: slots 0xC, 0x10..0x13, 0x15, 0x18, 0x20, 0x22..0x3A" in npc
    assert "no constructor or destructor stores a table for CCharacter" in npc
    assert "bool GetVisible() override;" not in npc
    assert "    bool GetVisible() override;  // slot 0x19, declared on BaseClass" in character
    assert "137 virtual slots (at least: Lua bindings, and the slots its descendants share)" in character
    assert "84 virtual slots (its table, recovered from its descendants' constructors and destructors)" \
        in read("AINodeUsableAbstract")


def test_the_headers_derive_from_the_cpp_base(have_headers):
    """A class whose constructor and destructor build another base than its ClassDef parent derives
    from that base and names the ClassDef parent; one under a C++ base no ClassDef record names
    declares none of its overrides as its own, and says why."""
    def read(name):
        with open(os.path.join(INCLUDE, "sow", "classes", f"{name}.hpp"), encoding="utf-8") as f:
            return f.read()
    sky = read("SkyCamera")
    assert "class SkyCamera : public GameBase {" in sky and '#include "sow/classes/GameBase.hpp"' in sky
    assert "ClassDef parent: BaseClass (the line the engine checks a class by); its constructor and " \
           "destructor build GameBase (they store its table)" in sky
    detail = read("WorldModelDetail")
    assert "class WorldModelDetail : public BaseClass {" in detail and "none (a ClassDef root)" in detail
    assert "class CinematicFireStream : public CClientCinematicMovementBase {" in read("CinematicFireStream")
    cmc = read("CinematicMaterialController")
    assert "// overrides:" not in cmc and "not decided whether CinematicMaterialController overrides" in cmc
    assert "its constructor also stores 0x1f79a88, the table of a C++ base no ClassDef record names, " \
           "which may lie between it and CinematicEditorBase" in cmc


def test_control_an_override_with_other_parameters_fails(have_headers, tmp_path):
    """An override whose parameters differ would be a new slot: `override` refuses it (C3668)."""
    inc = str(tmp_path / "include")
    shutil.copytree(INCLUDE, inc)
    _edit(os.path.join(inc, "sow", "classes", "CCharacter.hpp"), r"bool GetVisible\(\) override;",
          "bool GetVisible(int nArg1) override;")
    ok, out = check_umbrella(inc)
    assert not ok and "C3668" in out


def test_the_destructor_is_slot_0(have_headers):
    """Slot 0 is the destructor: an explicit destructor call reads byte 0 of the table, with flags
    0 in edx, as the engine's ClassDef destructor does; `delete` on an engine object does not
    compile (the destructor is protected)."""
    src = ('#include "sow/sow.hpp"\n'
           "struct Probe : sow::GameBase { void kill() { this->~Probe(); } };\n"
           'extern "C" void kill_probe(Probe* p) { p->kill(); }\n')
    ok, asm = compile_asm(INCLUDE, src)
    assert ok, asm[-3000:]
    body = dict(re.findall(r"^(\w+)\s+PROC\b.*?\n(.*?)^\1\s+ENDP", asm, re.M | re.S))["kill_probe"]
    assert _table_reads(asm)["kill_probe"] == [0] and re.search(r"xor\s+edx, edx", body)
    ok, out = compile_check(INCLUDE, '#include "sow/sow.hpp"\nvoid f(sow::GameBase* p) { delete p; }\n'
                                     "int main() { return 0; }\n")
    assert not ok and "C2248" in out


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


def test_synthetic_destructor_and_overrides(tmp_path):
    """A root whose table proves its destructor declares it at slot 0; a leaf whose table holds
    other functions in slots 0 and 2 declares its destructor and slot 2 again, with the slot's
    proven signature; the compiled calls read slots 2 and 3, and the destructor slot 0."""
    def cls(name, parent, children, size, slots):
        return {"name": name, "parent": parent, "children": children, "size": size, "flags": 1, "abstract": False,
                "unknown30": 8, "vtable": {"status": "resolved", "slots": slots,
                                           "destructor": {"frees": hex(size), "delete": "0x99"}}}
    classes = {"Root": cls("Root", None, ["Leaf"], 0x20, ["0x10", "0x11", "0x12"]),
               "Leaf": cls("Leaf", "Root", [], 0x40, ["0x20", "0x11", "0x22", "0x23"])}
    jump = {"name": "Jump", "ret": "bool", "params": [("float", "fArg1")], "status": "proven", "reasons": []}
    inc = str(tmp_path / "include")
    stats = emit(inc, classes, ["Root", "Leaf"], {"Root": 3, "Leaf": 4}, {},
                 slot_names={("Root", 2): {"name": "Jump", "evidence": ["Root:Jump"]}}, sigs={("Root", 2): jump})
    assert (stats["destructors"], stats["overrides"], stats["signatures"]) == (2, 1, {"proven": 1, "result": 0,
                                                                                      "unproven": 0})
    with open(os.path.join(inc, "sow", "classes", "Leaf.hpp"), encoding="utf-8") as f:
        leaf = f.read()
    assert "    ~Leaf() override;" in leaf and "    bool Jump(float fArg1) override;  // slot 0x2, declared on Root" \
        in leaf and "SOW_UNKNOWN_SLOT virtual void Unk_003();" in leaf
    with open(os.path.join(inc, "sow", "classes", "Root.hpp"), encoding="utf-8") as f:
        assert "    virtual ~Root();" in f.read()
    src = ('#include "sow/sow.hpp"\n#pragma warning(disable: 4996)\n'
           'extern "C" bool jump(sow::Leaf* p) { return p->Jump(2.0f); }\n'
           'extern "C" void three(sow::Leaf* p) { p->Unk_003(); }\n'
           "struct Probe : sow::Leaf { void kill() { this->~Probe(); } };\n"
           'extern "C" void kill_probe(Probe* p) { p->kill(); }\n')
    ok, asm = compile_asm(inc, src)
    assert ok, asm[-3000:]
    reads = _table_reads(asm)
    assert (reads["jump"], reads["three"], reads["kill_probe"]) == ([16], [24], [0])
