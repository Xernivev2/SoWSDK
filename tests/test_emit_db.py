# SPDX-License-Identifier: MIT
"""The database's records as C++ (sdkgen/emit_db.py, roadmap 3.15 step 4): the text of small types; a program that reads
and changes records made up byte by byte (tests/made_records.py) through the structs, compiled and run; the committed
headers, alone and beside <windows.h>."""

import json
import os
import re
import shutil
import struct

import pytest

from made_records import MADE, Laid, once
from sdkgen import emit_db, emit_enums
from sdkgen.cppcheck import compile_check, compile_run, find_vcvars
from sdkgen.database import hasher
from sdkgen.schemas import TEXTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INCLUDE = os.path.join(ROOT, "include")
BANNER = "// test\n"
ENUMS = [{"name": "EMood", "at": "0x1", "values": [["Calm", 0], ["Angry", 5], ["Sad", -2]]}, {"name": "delete", "at": "0x2", "values": [["1st", 1], ["ERROR", 3]]}]


def row(name, kind, **more):
    return {"name": name, "type": kind, "flags": 6, **more}


def kind_of(path, settings, name=None, parent=None, struct=False):
    return {"path": path, "name": name or path.split(".")[-1], "at": "0x10", "settings_at": "0x20", "parent": parent,
            "struct": struct, "flags": 0, "function": None, "settings": settings}


THING = [row("Flag", "bool", default=True), {"name": "BeginThing", "group": "begin"}, row("Size", "float", default=0.1, min=0, max=2.5)]
HIT = THING + [
    row("Flags", "bool", count=40), row("Speeds", "float", count="any", default=1e10), row("Level", "int", default=-3, min=1),
    row("Levels", "int", count=3, max=9), row("Mask", "int", default=0xFFFFFFFF), row("Mood", "enum", enum="EMood", default="Angry"),
    row("Moods", "enum", enum="EMood", count="any"), row("Odd", "enum", enum="EMood", default=7), row("Rank", "int", enum="delete", default="ERROR"),
    row("Ranks", "int", enum="delete", count=2), row("Name", "string", default="Audio/Hit_1", to="Audio.Event"), row("Empty", "string", default=""),
    row("Prose", "string", default=None), row("Names", "string", count="any", enum="EMood"), row("Title", "text"), row("Titles", "text", count=2),
    row("Spot", "vector2", default=[1.0, 2.5]), row("Place", "vector3"), row("Places", "vector3", count="any"), row("Tint", "vector4", default=[1.0, 0.0, 0.0, 1.0]),
    row("Next", "record", to="combat.HIT"), row("Things", "record", to="Base.Thing", count="any"), row("Else", "record", to="Not.Declared"),
    row("Held", "struct", to="Combat.Inner"), row("Parts", "struct", to="Combat.Inner", count="any"), row("Fade", "float curve", count="any", default=0.5), row("Steps", "int curve", count="any"),
    row("Color", "color curve", count="any"), row("Path", "vector curve", count="any"), row("Skin", "texture curve", count="any", to="Texture"),
    row("Late", "bool")]
TYPES = [
    kind_of("Combat.Hit", HIT, parent="Base.Thing/Thing"), kind_of("Base.Thing", THING), kind_of("Combat.Hit", [row("A", "int")], name="Blow"),
    kind_of("Combat.Inner", [row("Row", "int", count=2), row("RowCount", "int"), row("Object", "record")], struct=True),
    kind_of("Lone", [row("Twice", "int", default=1), row("Twice", "float"), row("twice", "bool")]), kind_of("Combat.Big-Hit", HIT, name="BigHit", parent="Combat.Hit/Hit"),
    kind_of("Blend.Tree", [row("Speed", "float")]), kind_of("Blend.Leaf", [row("Speed", "float")], parent="Blend.Tree/Tree")]
GAME = [{"name": "ToolDB", "types": ["Lone/Lone", "Blend.Tree/Tree", "Blend.Leaf/Leaf"]},
        {"name": "GameDatabase", "types": ["Combat.Inner/Inner", "Combat.Hit/Blow", "Lone/Lone", "Combat.Big-Hit/BigHit"]}]


def committed(build="steam-1.21"):
    out = []
    for name in ("schemas", "database"):
        with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
            out.append(json.load(f))
    return out


CLASSES = committed()[1]["hash"]["classes"]
HASH = hasher({"hash": {"classes": CLASSES}})
VALUES = {e["name"]: e["values"] for e in ENUMS}


def emitted(types=TYPES, enums=ENUMS, **more):
    modules = GAME if types is TYPES else [{"name": "GameDatabase", "types": []}]
    cats = {b: {"schemas": {"types": types, "enums": enums}, "database": {"modules": modules}} for b in ("steam-1.21", "gog-1.21")}
    return cats, emit_db.texts(cats, "steam-1.21", HASH, CLASSES, BANNER, **more)


def struct_of(text, name):
    return re.search(rf"struct {name} : .*?\n}};", text, re.S).group(0)


# -- the text ----------------------------------------------------------------------------------
def test_the_files_and_the_structs():
    """A base in Base.hpp, the others by their path's first word; two types of one path make two structs."""
    _cats, files = emitted()
    assert sorted(files) == ["Base.hpp", "Blend.hpp", "Combat.hpp", "Types.hpp", "all.hpp", "enums.hpp", "forward.hpp", "record.hpp"]
    assert {f: re.findall(r"^struct (\w+) : (\w+) \{$", t, re.M) for f, t in files.items() if f[0].isupper()} == {
        "Base.hpp": [("Base_Thing", "Record"), ("Combat_Hit", "Base_Thing"), ("Blend_Tree", "Record")], "Blend.hpp": [("Blend_Leaf", "Blend_Tree")],
        "Combat.hpp": [("Combat_Blow", "Record"), ("Combat_Inner", "Record"), ("Combat_Big_Hit", "Combat_Hit")], "Types.hpp": [("Lone", "Record")]}
    assert '#include "sow/db/Base.hpp"' in files["Combat.hpp"] and "Base.hpp" not in files["Types.hpp"] + files["Base.hpp"]
    assert files["all.hpp"].split("\n")[3:-1] == [f'#include "sow/db/{f}.hpp"' for f in ("Base", "Blend", "Combat", "Types")]
    assert "struct Record;\nstruct Base_Thing;\nstruct Blend_Leaf;\nstruct Blend_Tree;\nstruct Combat_Big_Hit;\nstruct Combat_Blow;\n" in files["forward.hpp"]
    assert "// Combat.Hit (type Blow)\nstruct Combat_Blow" in files["Combat.hpp"] and "// Combat.Inner, held in place\n" in files["Combat.hpp"]
    big = struct_of(files["Combat.hpp"], "Combat_Big_Hit")
    assert big.split("\n")[1:] == ['    static constexpr const char* kPath = "Combat.Big-Hit";', '    static constexpr const char* kType = "BigHit";', "};"]


def test_a_struct_says_where_its_records_lie():
    """The categories whose records are of the type, not of one that derives from it (roadmap 3.21)."""
    of = {"Fights/Hits": {"type": "Combat.Hit/Hit"}, "Blows": {"type": "Combat.Hit/Blow"}, "All/Hits": {"type": "Combat.Hit/Hit"}}
    files = emitted(of=of)[1]
    assert "\n// Combat.Hit\n// in the game's categories All/Hits, Fights/Hits\nstruct Combat_Hit : " in files["Base.hpp"]
    assert "\n// Combat.Hit (type Blow)\n// in the game's category Blows\nstruct Combat_Blow : " in files["Combat.hpp"]
    assert sum(t.count("in the game's categor") for t in files.values()) == 2 and not any("in the game's categor" in t for t in emitted()[1].values())


def test_the_types_of_the_games_own_database():
    """A type is in it where the module lists it, or one that derives from it; the first of a line that is not says so."""
    assert emit_db.held_types(TYPES, GAME) == {"Combat.Inner/Inner", "Combat.Hit/Blow", "Lone/Lone", "Combat.Big-Hit/BigHit", "Combat.Hit/Hit", "Base.Thing/Thing"}
    text = "".join(emitted()[1].values())
    assert [m for m in re.findall(r"^struct (\w+) : \w+ \{$", text, re.M) if "kInGameDatabase = false;" in struct_of(text, m)] == ["Blend_Tree"]
    lower = [kind_of("A", []), kind_of("B", [], parent="A/A"), kind_of("C", [], parent="B/B")]
    assert [t.cpp for t in emit_db.plan(lower, {"A/A"}) if t.left] == ["B"] and not any(t.left for t in emit_db.plan(lower))


def test_what_a_setting_becomes():
    """Its type, its default and what the declaration says of it; a list has a count and takes an index."""
    _cats, files = emitted()
    hit = struct_of(files["Base.hpp"], "Combat_Hit")
    h = {s["name"]: f"0x{HASH(s['name']):08X}" for s in HIT if "type" in s}
    for line in (
            f"int32 GetLevel() const noexcept {{ return Int({h['Level']}, 0, -3); }}  // at least 1", f"bool SetLevel(int32 v) noexcept {{ return PutInt({h['Level']}, 0, v); }}",
            f"uint32 GetLevelsCount() const noexcept {{ return Count({h['Levels']}, EKind::Int); }}", f"int32 GetLevels(uint32 i) const noexcept {{ return Int({h['Levels']}, i, 0); }}  // at most 9",
            f"bool SetLevels(uint32 i, int32 v) noexcept {{ return PutInt({h['Levels']}, i, v); }}", f"int32 GetMask() const noexcept {{ return Int({h['Mask']}, 0, -1); }}",
            f"EMood GetMood() const noexcept {{ return Enum<EMood>({h['Mood']}, 0, EMood::Angry); }}", f"EMood GetOdd() const noexcept {{ return Enum<EMood>({h['Odd']}, 0, EMood{{7}}); }}",
            f"EMood GetMoods(uint32 i) const noexcept {{ return Enum<EMood>({h['Moods']}, i, EMood{{}}); }}", f"delete_ GetRank() const noexcept {{ return Number<delete_>({h['Rank']}, 0, delete_::ERROR_); }}",
            f"bool SetRanks(uint32 i, delete_ v) noexcept {{ return PutNumber<delete_>({h['Ranks']}, i, v); }}",
            f'const char* GetName() const noexcept {{ return Text({h["Name"]}, 0, "Audio/Hit_1"); }}  // names a Audio.Event', f'const char* GetEmpty() const noexcept {{ return Text({h["Empty"]}, 0, ""); }}',
            f"const char* GetProse() const noexcept {{ return Text({h['Prose']}, 0, nullptr); }}  // the game's default is another text", f"const char* GetTitle() const noexcept {{ return Label({h['Title']}, 0, nullptr); }}",
            f"const char* GetNames(uint32 i) const noexcept {{ return Text({h['Names']}, i, nullptr); }}  // of EMood",
            f"LTVector GetPlace() const noexcept {{ return Vector<LTVector>({h['Place']}, 0, EKind::Vector3, LTVector{{ 0.0f, 0.0f, 0.0f }}); }}",
            f"bool SetPlace(const LTVector& v) noexcept {{ return PutVector({h['Place']}, 0, EKind::Vector3, v); }}",
            f"bool SetPlaces(uint32 i, const LTVector& v) noexcept {{ return PutVector({h['Places']}, i, EKind::Vector3, v); }}",
            f"Combat_Hit* GetNext() const noexcept {{ return Link<Combat_Hit>({h['Next']}, 0); }}", f"Base_Thing* GetThings(uint32 i) const noexcept {{ return Link<Base_Thing>({h['Things']}, i); }}",
            f"Record* GetElse() const noexcept {{ return Link<Record>({h['Else']}, 0); }}  // declared as Not.Declared", f"Combat_Inner* GetHeld() const noexcept {{ return Link<Combat_Inner>({h['Held']}, 0); }}",
            f"const Curve<LTVector>* GetPath() const noexcept {{ return Pointer<const Curve<LTVector>>({h['Path']}, EKind::VectorCurve, 0); }}",
            f"bool SetSkin(const Curve<CurveText>* p) noexcept {{ return PutCurve({h['Skin']}, EKind::TextureCurve, p); }}"):
        assert f"    {line}\n" in hit, line
    assert "GetFlag()" not in hit and "GetSize" not in hit and "BeginThing" not in hit and "GetFadeCount" not in hit
    thing = struct_of(files["Base.hpp"], "Base_Thing")
    assert "Bool(" + f"0x{HASH('Flag'):08X}, 0, true)" in thing and "0, 0.1f); }  // 0 to 2.5\n" in thing and "BeginThing" not in thing


def test_the_names_of_functions():
    """A count's name that another setting has is told apart, a macro's of <windows.h> is no name, and a second setting
    of a name, whose hash finds the first whatever its case, has no functions."""
    _cats, files = emitted()
    inner = struct_of(files["Combat.hpp"], "Combat_Inner")
    assert re.findall(r" (\w+)\([^)]*\) (?:const )?noexcept", inner) == [
        "GetRowTotal", "GetRow", "SetRow", "GetRowCount", "SetRowCount", "GetObject_", "SetObject"]
    lone = struct_of(files["Types.hpp"], "Lone")
    assert "int32 GetTwice()" in lone and "float" not in lone and "bool Gettwice" not in lone


@pytest.mark.parametrize("types, said", [
    ([kind_of("A.B", []), kind_of("A_B", [])], "two record types make one C++ name"),
    ([kind_of("A", [row("X", "int")]), kind_of("B", [row("Y", "int"), row("X", "int")], parent="A/A")], "B/B does not begin with its parent's settings"),
    ([kind_of("A", [row("X", "int")]), kind_of("B", [row("X", "int", default=1)], parent="A/A")], "B/B does not begin with its parent's settings"),
    ([kind_of("A", [row("XTotal", "int"), row("XCount", "int"), row("X", "int", count=2)])], "A declares a function twice"),
    ([kind_of("A", [row("XCount", "int")]), kind_of("B", [row("XCount", "int"), row("X", "int", count=2)], parent="A/A")], "B declares a function twice"),
    ([kind_of("record.X", [])], "two headers of one name")])
def test_what_is_refused(types, said):
    with pytest.raises(ValueError, match=re.escape(said)):
        emitted(types)


def test_the_defaults_of_a_number():
    enums = {e["name"]: e for e in ENUMS}
    assert [emit_db.default(row("X", "int", default=v), enums) for v in (None, -1 << 31, (1 << 32) - 2, 5)] == ["0", "INT32_MIN", "-2", "5"]
    assert [emit_db.default(row("X", "enum", enum="EMood", **d), enums) for d in ({}, {"default": 5}, {"default": "Sad"}, {"default": "Gone"})] == [
        "EMood{}", "EMood{5}", "EMood::Sad", "EMood{}"]


def test_a_float_is_written_so_that_it_is_read_back():
    assert [emit_db.number(v) for v in (0.0, 1.0, -2.0, 0.1, struct.unpack("<f", struct.pack("<f", 0.1))[0], 1e10, 16777216.0, 3.4028234663852886e38, 1e-45)] == [
        "0.0f", "1.0f", "-2.0f", "0.1f", "0.1f", "1e+10f", "16777216.0f", "3.402823466e+38f", "1e-45f"]
    with pytest.raises(ValueError):
        emit_db.number(float("inf"))


# -- the structs, run --------------------------------------------------------------------------
HEAD = r'''
#include <windows.h>
#include <cstdio>
#include <cstring>
#include <fstream>
// What malloc hands out here holds no zero and is longer than asked: a text copied without its end is always seen, not only
// where the heap happens to hold something behind it.
namespace std { inline void* Filled(size_t n) { void* p = malloc(n + 8); return p != nullptr ? memset(p, 'x', n + 8) : nullptr; } }
#define malloc Filled
#include "sow/db/all.hpp"
#undef malloc
#pragma warning(disable : 4505)          // a function no program of one test calls
using namespace sow;
static std::uintptr_t At(const void* p) { return reinterpret_cast<std::uintptr_t>(p); }
static void Said(const char* w, bool v) { std::printf("%s %d\n", w, v ? 1 : 0); }
static void Said(const char* w, float v) { std::printf("%s %.9g\n", w, v); }
static void Said(const char* w, int32 v) { std::printf("%s %d\n", w, v); }
static void Said(const char* w, uint32 v) { std::printf("%s #%u\n", w, v); }
static void Said(const char* w, db::Vector2 v) { std::printf("%s %.9g %.9g\n", w, v.x, v.y); }
static void Said(const char* w, LTVector v) { std::printf("%s %.9g %.9g %.9g\n", w, v.x, v.y, v.z); }
static void Said(const char* w, db::Vector4 v) { std::printf("%s %.9g %.9g %.9g %.9g\n", w, v.x, v.y, v.z, v.w); }
static void Said(const char* w, const char* v) { std::printf("%s '%s'\n", w, v != nullptr ? v : "null"); }
static void Said(const char* w, const db::Record* v) { std::printf("%s @%llX\n", w, static_cast<unsigned long long>(At(v))); }
template <class T> static void Said(const char* w, const db::Curve<T>* v) { std::printf("%s @%llX\n", w, static_cast<unsigned long long>(At(v))); }
template <class E> requires std::is_enum_v<E> static void Said(const char* w, E v) { std::printf("%s %d\n", w, static_cast<int>(v)); }
template <class T> static T* To(unsigned long long n) { return reinterpret_cast<T*>(static_cast<std::uintptr_t>(n)); }
// What was set from `n` is a copy of its `s` bytes; the record then gets the address it is compared with.
static bool Copied(db::Record& a, uint32 h, db::EKind e, uint32 i, unsigned long long n, std::size_t s) {
    const void* p = a.Pointer<const void>(h, e, i);
    return p != To<const void>(n) && std::memcmp(p, To<const void>(n), s) == 0 && a.PutPointer(h, e, i, To<const void>(n));
}
'''
MAIN = r'''
int main() {
    char* pMade = static_cast<char*>(VirtualAlloc(To<void>(@MADE@), @SIZE@, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE));
    if (At(pMade) != @MADE@) { std::printf("no memory there\n"); return 1; }
    static db::Database* s_pDatabase = nullptr;
    if (db::Get() != nullptr) { return 2; }                       // before Init
    detail::g_address[ids::Global::GameDatabase] = &s_pDatabase;
    if (db::Get() != nullptr) { return 3; }                       // before the game has loaded it
    db::ForEach<db::Record0>([](auto&) { std::printf("none loaded\n"); });
    s_pDatabase = reinterpret_cast<db::Database*>(pMade);
    for (const char* pFile : { @FILES@ }) {
        std::printf("== %s\n", std::strrchr(pFile, '/') + 1);
        std::memset(pMade, 0, @SIZE@);
        std::ifstream(pFile, std::ios::binary).read(pMade, @SIZE@);
        @READS@
        @WRITES@
        std::ofstream(std::string(pFile) + ".out", std::ios::binary).write(pMade, @SIZE@);
    }
    return 0;
}
'''


COPIED = TEXTS + tuple(emit_db.VECTORS) + tuple(emit_db.CURVES)


def text_at(mem, a):
    return bytes(mem[a - MADE:mem.index(0, a - MADE)]).decode()


def shown(kind, v, mem=None):
    """A value as the program prints it. `mem`: a text or a vector is held by its address in it."""
    if kind == "bool":
        return str(int(v or 0))
    if kind == "float":
        return "%.9g" % struct.unpack("<f", struct.pack("<f", v or 0))[0]
    if kind in TEXTS:
        return f"'{'null' if v is None else text_at(mem, v) if mem else v}'"
    if kind in emit_db.VECTORS:
        n = emit_db.VECTORS[kind][1]
        return " ".join("%.9g" % x for x in (struct.unpack_from(f"<{n}f", mem, v - MADE) if mem else v or [0] * n))
    if kind in ("int", "enum"):
        return str(((v or 0) + (1 << 31)) % (1 << 32) - (1 << 31))
    return f"@{v or 0:X}"


def written(kind, enum, v):
    """A value as the program writes it."""
    if kind in ("bool", "float"):
        return emit_db.number(v) if kind == "float" else "true" if v else "false"
    if kind in ("int", "enum"):
        return f"static_cast<{emit_enums.identifier(enum)}>({v})" if enum else str(v)
    t = {"string": "const char", "text": "const char", "record": "db::Record", "struct": "db::Record"}.get(kind) \
        or (f"const db::Curve<{emit_db.CURVES[kind].replace('Curve', 'db::Curve')}>" if kind in emit_db.CURVES
            else "const " + {"vector3": "LTVector"}.get(kind, "db::" + kind.capitalize()))
    return f"{'*' if kind in emit_db.VECTORS else ''}To<{t}>(0x{v:X}ull)"


def program(types, enums, full, after, files):
    """(the program's text, what it must print for one file). `full`, `after`: Laid's two ways of filling the records."""
    of = {k: {n: v for n, v in e} for k, e in enums.items()}
    reads, sets, want, functions = [], [], [], []
    for k, t in enumerate(emit_db.plan(types)):
        name, own, lines, puts = full.key(t.row), once(t.row), [], []
        for s, n in emit_db.accessors(t.row):
            if n in own:
                kind, many, e = s["type"], s.get("count", 1) != 1 and s["type"] not in emit_db.CURVES, s.get("enum") if s["type"] != "string" else None
                get, put = (emit_enums.identifier(p + n) for p in ("Get", "Set"))
                d = s.get("default")
                d = of[e].get(d, d) if e else d
                none = "@0" if kind in emit_db.CURVES or kind in ("record", "struct") else shown(kind, d)
                values, new = full.values[name, n], after.values[name, n]
                if many:
                    count = f"Get{n}Total" if f"{n}Count" in own else f"Get{n}Count"
                    lines += [f'Said("{n}", a.{count}()); Said("{n}", b.{count}()); Said("{n}", a.{get}({len(values)}));']
                    want += [f"{n} #{len(values)}", f"{n} #0", f"{n} {none}"]
                for j, (v, w) in enumerate(zip(values, new)):
                    i = str(j) if many else ""
                    lines += [f'Said("{n}", a.{get}({i})); Said("{n}", b.{get}({i}));']
                    want += [f"{n} {shown(kind, v, full.mem)}", f"{n} {none}"]
                    arg = f"{i}{', ' if many else ''}{written(kind, e, w)}"
                    arg = arg.replace("db::Record>", f"std::remove_pointer_t<decltype(a.{get}({i}))>>") if kind in ("record", "struct") else arg
                    copied = f" || !Copied(a, 0x{full.hash_of(n):X}, db::EKind::{emit_db._kind(kind)}, {j}, 0x{w:X}ull, {after.sizes[w]})" \
                        if kind in COPIED else ""
                    puts += [f"if (!a.{put}({arg}) || b.{put}({arg}){copied}) {{ std::printf(\"{t.cpp}.{put} {i}\\n\"); }}"]
        for what, body in (("Read", lines), ("Write", puts)):
            functions.append(f"static void {what}{k}([[maybe_unused]] db::{t.cpp}& a, [[maybe_unused]] db::{t.cpp}& b) {{\n    " + "\n    ".join(body) + "\n}")
        records = ", ".join(f"*To<db::{t.cpp}>(0x{full.places[name, r]:X}ull)" for r in ("Full", "None"))
        reads.append(f"Read{k}({records});")
        sets.append(f"Write{k}({records});")
    main = MAIN.replace("db::Record0", f"db::{emit_db.plan(types)[0].cpp}").replace("@MADE@", f"0x{MADE:X}ull").replace("@SIZE@", str(len(full.mem))) \
        .replace("@FILES@", ", ".join(f'"{f}"' for f in files)).replace("@READS@", "\n        ".join(reads)).replace("@WRITES@", "\n        ".join(sets))
    return HEAD + "\n".join(functions) + main, want


def tree(tmp_path, types=TYPES, enums=ENUMS):
    """The headers of these types, beside the committed ones they include."""
    inc = tmp_path / "include"
    (inc / "sow" / "db").mkdir(parents=True)
    cats, files = emitted(types, enums)
    for f in ("core.hpp", "address.hpp", "ids.hpp"):
        shutil.copy(os.path.join(INCLUDE, "sow", f), inc / "sow" / f)
    for f, text in {"enums.hpp": emit_enums.enums_hpp(cats, "steam-1.21", BANNER), **{f"db/{f}": t for f, t in files.items()}}.items():
        (inc / "sow" / f).write_text(text, encoding="utf-8", newline="\n")
    return str(inc)


def ordered(types):
    """A parent before its children, as Laid takes them."""
    return [t.row for t in emit_db.plan(types)]


def laid(types, enums, tmp_path, **how):
    """Records whose values are chosen one way in a file, and what they must be once every setting is set the other way."""
    a, b = Laid(ordered(types), enums, HASH, **how), Laid(ordered(types), enums, HASH, way=1, **how)
    path = tmp_path / ("_".join(how) or "plain")
    path.write_bytes(a.mem)
    return a, b, str(path).replace("\\", "/")


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_a_program_reads_and_changes_every_kind_of_setting(tmp_path):
    """Each setting of each type, through its struct: the value of a record that holds it, the default of one that does
    not; then each set to another, and the memory compared whole. Records whose descriptors lie in the type's order and by
    their hashes."""
    inc = tree(tmp_path)
    runs = [laid(TYPES, VALUES, tmp_path), laid(TYPES, VALUES, tmp_path, by_hash=True)]
    assert runs[0][0].mem != runs[1][0].mem and len(runs[0][0].mem) == len(runs[0][1].mem)
    text, want = program(TYPES, VALUES, *runs[0][:2], [r[2] for r in runs])
    ok, out = compile_run(inc, text)
    assert ok, out[-3000:]
    assert out.split("\n") == [ln for r in runs for ln in [f"== {os.path.basename(r[2])}"] + want]
    for _a, b, path in runs:
        with open(path + ".out", "rb") as f:
            assert f.read() == b.mem


FINDING = r'''
static int g_n = 0;
#define CHECK(x) do { if (!(x)) { std::printf("%s: %s\n", pWhat, #x); return ++g_n; } } while (0)
static int Try(const char* pWhat, bool bNative) {
    auto* pHit = db::Find<db::Combat_Hit>("fULL");                 // a name's case does not count
    CHECK(pHit != nullptr && std::strcmp(pHit->RecordName(), "Full") == 0);
    CHECK(db::Find<db::Combat_Hit>("Nothing") == nullptr);
    CHECK(pHit->Is<db::Combat_Hit>() && pHit->Is<db::Base_Thing>() && !pHit->Is<db::Combat_Blow>());
    CHECK(pHit->As<db::Base_Thing>() == pHit && pHit->As<db::Lone>() == nullptr);
    CHECK(std::strcmp(pHit->Type()->m_pPath, "Combat.Hit") == 0 && pHit->Type()->m_nSettings == @HIT@);
    CHECK(pHit->Type()->m_pSettings[3].m_nHash == db::HashName("flags") && pHit->Type()->m_pSettings[3].m_eKind == db::EKind::Bool);
    CHECK(pHit->Type()->m_pSettings[3].m_nCount == 40 && pHit->Type()->m_pSettings[4].m_nCount == 0xFFFFFFFF);
    auto* pBlow = db::Find<db::Combat_Blow>("None");               // of the same path as Hit
    CHECK(pBlow != nullptr && pBlow->Is<db::Combat_Blow>() && !pBlow->Is<db::Combat_Hit>());
    int nThings = 0, nHits = 0, nLone = 0;
    db::ForEach<db::Base_Thing>([&](db::Base_Thing&) { ++nThings; });
    db::ForEach<db::Combat_Hit>([&](db::Combat_Hit& Hit) { nHits += Hit.Is<db::Combat_Hit>() ? 1 : 100; });
    db::ForEach<db::Lone>([&](db::Lone&) { ++nLone; });
    CHECK(nThings == 6 && nHits == 4 && nLone == 2);               // two of each type, a base's its children's too
    db::Database* pDatabase = db::Get();
    CHECK(pDatabase->Find("CAT/0") != nullptr && pDatabase->Find("Cat/9") == nullptr);
    CHECK(pDatabase->Find("Cat/0")->Find("Full")->m_pCategory == pDatabase->Find("Cat/0"));
    CHECK(pHit->GetSpeedsCount() == (bNative ? 0u : 2u) && pHit->SetSize(4.0f) == !bNative);
    CHECK(pHit->GetSize() == (bNative ? 0.1f : 4.0f));
    CHECK(pHit->SetMood(EMood::Sad) == !bNative && pHit->GetMood() == (bNative ? EMood::Angry : EMood::Sad));
    CHECK(!pHit->SetMood(EMood{99}) && pHit->GetMood() == (bNative ? EMood::Angry : EMood::Sad));      // no value of the enum
    CHECK(!pHit->SetSpeeds(2, 1.0f) && pHit->GetSpeeds(2) == 1e10f);                                   // past its last
    char aText[] = "Short";
    CHECK(pHit->SetName(aText) == !bNative && !pHit->SetName(nullptr) && !pHit->SetTitle(nullptr) && !pHit->SetPath(nullptr));
    std::memset(aText, 'x', 5);                                                                        // gone, as a mod's own may be
    CHECK(std::strcmp(pHit->GetName(), bNative ? "Audio/Hit_1" : "Short") == 0);
    CHECK(pHit->SetSpot({ 3.0f, 4.0f }) == !bNative && pHit->GetSpot().y == (bNative ? 2.5f : 4.0f));
    {
        db::CurveOf<float, 3> Fade;
        Fade.m_aKeys[2] = { 2.0f, 0.5f };
        CHECK(pHit->SetFade(Fade) == !bNative && Fade.m_nKeys == 3);
        Fade.m_aKeys[2] = {};
    }
    CHECK(bNative || (pHit->GetFade()->m_nKeys == 3 && pHit->GetFade()->m_aKeys[2].m_fTime == 2.0f && pHit->GetFade()->m_aKeys[2].m_Value == 0.5f));
    CHECK(pHit->SetNext(nullptr) == !bNative && pHit->GetNext() == nullptr);                           // a link may lead to none
    db::Record* pHeld = pHit->GetHeld();                                                               // held in place: its holder's category
    CHECK(bNative || (pHeld->m_pCategory == pHit->m_pCategory && pHeld->Type() == nullptr && !pHeld->Is<db::Combat_Hit>() && pHeld->RecordName() == nullptr));
    CHECK(pHit->Int(db::HashName("Size"), 0, 77) == 77 && !pHit->PutInt(db::HashName("Size"), 0, 5));  // it is a float
    CHECK(bNative || (pHit->GetSkin()->m_nKeys == 2 && std::strcmp(pHit->GetSkin()->Text(1), "@SKIN@") == 0));
    CHECK(bNative || (pHit->GetPath()->m_aKeys[1].m_fTime == 1.0f && pHit->GetPath()->m_aKeys[1].m_Value.z == pHit->GetPath()->m_aKeys[0].m_Value.z + 1));
    pHit->m_nFlags &= static_cast<uint8>(~db::Record::kNamed);
    CHECK(pHit->RecordName() == nullptr);
    CHECK(pHit->Type() == nullptr);                                // as a record held in place
    pHit->m_nFlags |= db::Record::kNamed;
    CHECK(pHit->Type() != nullptr);
    pHit->m_pCategory->m_pType = nullptr;                          // no type of its category's path is declared
    CHECK(pHit->Type() == nullptr && !pHit->Is<db::Combat_Hit>());
    pHit->m_pCategory = nullptr;
    CHECK(pHit->Type() == nullptr);
    return 0;
}
'''


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_a_program_finds_records_by_name_and_by_type(tmp_path):
    """Find, ForEach, Is and As, in a type and those that derive from it; what may go wrong; and a record whose values lie
    otherwise (flag 0x10) is said to hold nothing, and is not changed."""
    inc = tree(tmp_path)
    runs = [laid(TYPES, VALUES, tmp_path), laid(TYPES, VALUES, tmp_path, flags=0x10)]
    a = runs[0][0]
    skin = a.values["Combat.Hit/Hit", "Skin"][0]
    text = MAIN.replace("db::Record0", "db::Lone").replace("@MADE@", f"0x{MADE:X}ull").replace("@SIZE@", str(len(a.mem))) \
        .replace("@FILES@", ", ".join(f'"{r[2]}"' for r in runs)) \
        .replace("@READS@", 'Try(pFile, std::strstr(pFile, "flags") != nullptr);').replace("@WRITES@", "")
    ok, out = compile_run(inc, HEAD + FINDING.replace("@HIT@", str(len(HIT))).replace("@SKIN@", text_at(a.mem, skin + 23)) + text)
    assert ok and out == "== plain\n== flags", out[-3000:]


# -- the committed headers ---------------------------------------------------------------------
WINDOWS = "#include <windows.h>\n#include <windowsx.h>\n#include <mmsystem.h>\n"


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_the_committed_records_compile():
    """Every header, after <windows.h> and the rest of the SDK; one alone brings what it needs."""
    for text in (WINDOWS + '#include "sow/sow.hpp"\n#include "sow/db/all.hpp"\nstatic_assert(sizeof(sow::db::Quest_Quest) == 40);\n',
                 '#include "sow/db/Combat.hpp"\nstatic_assert(sow::db::HashName("AddToWorldEditList") == 0x1CB01E2E);\n'):
        ok, out = compile_check(INCLUDE, text)
        assert ok, out[-3000:]


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_control_a_function_named_like_a_macro_fails(tmp_path):
    inc = tree(tmp_path)
    good = WINDOWS + '#include "sow/db/all.hpp"\nbool Held(const sow::db::Combat_Inner& v) { return v.GetObject_() != nullptr; }\n'
    assert compile_check(inc, good)[0]
    ok, out = compile_check(inc, good.replace("GetObject_", "GetObject"))
    assert not ok and "GetObject" in out


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
@pytest.mark.parametrize("line, said", [
    ("db::Find<db::Blend_Leaf>(\"X\");", "holds no records of this type"), ("db::ForEach<db::Blend_Tree>([](auto&) {});", "holds no records of this type"),
    ("db::Combat_Hit Mine;", "Combat_Hit"), ("auto Mine = *db::Find<db::Combat_Hit>(\"X\");", "Combat_Hit"),
    ("*db::Find<db::Combat_Hit>(\"X\") = *db::Find<db::Combat_Hit>(\"Y\");", "Combat_Hit"),
    ("db::CurveOf<db::CurveText, 2> Skin;", "has its texts after them"), ("auto Mine = *db::Find<db::Combat_Hit>(\"X\")->GetFade();", "Curve")])
def test_control_what_a_mod_cannot_write(tmp_path, line, said):
    """A record the game's own database cannot hold is not asked for, and none is made or copied: it would hold the addresses
    of another's values. Without the line, all of it compiles."""
    inc = tree(tmp_path)
    code = '#include "sow/db/all.hpp"\nusing namespace sow;\nvoid Mod() {{\n    db::ForEach<db::Combat_Hit>([](auto&) {{}});\n    {}\n}}\n'
    assert compile_check(inc, code.format(""))[0]
    ok, out = compile_check(inc, code.format(line))
    assert not ok and said in out


def test_the_committed_records_are_the_data():
    """Every type of schemas.json has its struct and every setting its functions; 450 types are not in the
    game's own database."""
    d, db = committed()
    text = {}
    for f in os.listdir(os.path.join(INCLUDE, "sow", "db")):
        with open(os.path.join(INCLUDE, "sow", "db", f), encoding="utf-8") as g:
            text[f] = g.read()
    assert len(text) == 83
    structs = [m for f in text if f[0].isupper() for m in re.findall(r"^struct (\w+) : ", text[f], re.M)]
    assert len(structs) == len(set(structs)) == len(d["types"]) == 3137
    assert sum(len(re.findall(r"\) (?:const )?noexcept \{", t)) for f, t in text.items() if f[0].isupper()) == 41029
    assert "GetDescription" in text["Quest.hpp"]
    assert len(d["types"]) - len(emit_db.held_types(d["types"], db["modules"])) == 450
    assert {m for t in text.values() for m in re.findall(r"^struct (\w+) : [^}]*?kInGameDatabase = false;", t, re.M)} == {
        t.cpp for t in emit_db.plan(d["types"], emit_db.held_types(d["types"], db["modules"])) if t.left}
