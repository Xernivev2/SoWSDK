# SPDX-License-Identifier: MIT
"""include/sow/db/: the game's database records as C++ (roadmap 3.15, step 4).

Every record type the exe declares becomes a struct that adds functions, and no data, to `Record`: one that returns
each setting and one that changes it, with the name, the type and the default the exe declares. A setting is found by the
hash of its name, as the game's own code finds one; a record that lacks it gives the declared default, as the game's
getters do.

- `record.hpp`: how a database, its categories, records and their types lie in memory (`database` holds that
  layout to each exe), and the functions the structs are made of;
- `forward.hpp`: every struct's name, so that a link can be declared before what it leads to;
- `enums.hpp`: the hashes by which records hold an enum's values;
- `Base.hpp`: the types others derive from. A type repeats its parent's settings, in their order, before its own;
- one header for each first word of the types' paths (`Combat.hpp`: "Combat.*"), `Types.hpp` for the types whose path
  is one word, and `all.hpp`.

A struct is named by its type's path ("AI.BandType" is `sow::db::AI_BandType`). Where a path has several types (24 do:
the game's modules each declare some of their own), the one named as the path ends takes it and the others put their own
name in the place of its last word.

The database the headers reach is the game's own (`GAME`). The types only other modules list (447), or none (3), have structs
too, but asking it for one of their records does not compile.
"""

from __future__ import annotations

import collections
import os
import re
import struct
from types import MappingProxyType
from typing import Callable, Dict, List, Mapping, NamedTuple, Optional, Set, Tuple

from .database import CATEGORY, DATABASE, DESCRIPTOR, RECORD
from .emit_enums import agreed, identifier
from .schemas import KINDS, SETTING_SIZE, TEXTS, TYPE_SIZE

NUMBER = {v: k for k, v in KINDS.items()}
# a setting's kind -> (its C++ type, the function of Record that returns it, the one that changes it)
VALUE = {"bool": ("bool", "Bool", "PutBool"), "float": ("float", "Float", "PutFloat"), "int": ("int32", "Int", "PutInt"),
         "string": ("const char*", "Text", "PutText"), "text": ("const char*", "Label", "PutLabel")}
VECTORS = {"vector2": ("Vector2", 2), "vector3": ("LTVector", 3), "vector4": ("Vector4", 4)}
CURVES = {"color curve": "uint32", "float curve": "float", "int curve": "int32", "vector curve": "LTVector",
          "texture curve": "CurveText"}
ALL = "all.hpp"
GAME = "GameDatabase"                   # the module of the database `Global:GameDatabase` leads to
_FUNCTION = re.compile(r"    [^=(]*?(\w+)\([^)]*\) (?:const )?noexcept \{")


class Type(NamedTuple):
    cpp: str                            # the struct
    row: Dict                           # the type, as schemas.json has it
    file: str                           # the header it is in
    base: Optional[str]                 # the struct it derives from
    own: List[Tuple[Dict, str]]         # its settings past its parent's -> the name their functions share
    left: bool                          # the first of its line that the game's own database holds no record of


def key(t: Dict) -> str:
    return f"{t['path']}/{t['name']}"


def struct_names(types: List[Dict]) -> Dict[str, str]:
    """{path/name: the struct}: each name once."""
    out: Dict[str, str] = {}
    of_path = collections.Counter(t["path"] for t in types)
    for t in types:
        head = t["path"].rpartition(".")[0]
        path = t["path"] if of_path[t["path"]] == 1 else f"{head}.{t['name']}" if head else t["name"]
        out[key(t)] = identifier(re.sub(r"\W", "_", path))
    if len(set(out.values())) != len(out):
        raise ValueError("two record types make one C++ name")
    return out


def headers_of(types: List[Dict]) -> Dict[str, str]:
    """{path/name: the header's file name}."""
    parents = {t["parent"] for t in types if t["parent"]}
    return {key(t): "Base.hpp" if key(t) in parents else f"{t['path'].split('.')[0]}.hpp" if "." in t["path"] else "Types.hpp"
            for t in types}


def held_types(types: List[Dict], modules: List[Dict]) -> Set[str]:
    """The types the game's own database may have records of, and the types those derive from. `modules`: database.json's."""
    parent = {key(t): t["parent"] for t in types}
    out: Set[str] = set()
    for k in next(m["types"] for m in modules if m["name"] == GAME):
        while k and k not in out:
            out.add(k)
            k = parent[k]
    return out


def plan(types: List[Dict], held: Optional[Set[str]] = None) -> List[Type]:
    """Every struct, a base before what derives from it. `held`: held_types' (None: all of them)."""
    by, names, files = {key(t): t for t in types}, struct_names(types), headers_of(types)
    absent = set() if held is None else set(by) - held
    out: List[Type] = []
    done: Set[str] = set()

    def add(t: Dict) -> None:
        k = key(t)
        if k in done:
            return
        done.add(k)
        parent = by[t["parent"]] if t["parent"] else None
        if parent is not None:
            add(parent)
            head = parent["settings"]
            if [_declared(s) for s in t["settings"][:len(head)]] != [_declared(s) for s in head]:
                raise ValueError(f"{k} does not begin with its parent's settings")
        taken = {n.lower() for _s, n in accessors(parent)} if parent is not None else set()
        own = [(s, n) for s, n in accessors(t) if n.lower() not in taken]
        out.append(Type(names[k], t, files[k], names[key(parent)] if parent else None, own, k in absent and t["parent"] not in absent))
    for t in types:
        add(t)
    return out


def _declared(s: Dict) -> Dict:
    return {k: v for k, v in s.items() if k not in ("getters", "element_getters")}


def accessors(t: Dict) -> List[Tuple[Dict, str]]:
    """A type's settings, its parent's first, each with the name its functions share. A second setting of a name is
    found by the first's hash, which knows no case: it has no functions."""
    out: Dict[str, Dict] = {}
    for s in t["settings"]:
        if "group" not in s:
            out.setdefault(s["name"].lower(), s)
    return [(s, s["name"]) for s in out.values()]


def number(v: float) -> str:
    """The shortest C++ literal that is this float."""
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError(f"a default of {v}")
    most, want = 3.4028234663852886e38, struct.pack("<f", v)          # a rounded one may be past the largest float
    text = next(t for t in (f"{v:.{n}g}" for n in range(1, 18)) if abs(float(t)) <= most and struct.pack("<f", float(t)) == want)
    return text + ("f" if re.search(r"[.e]", text) else ".0f")


def text_literal(v: str) -> str:
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'


def default(s: Dict, enums: Dict[str, Dict]) -> str:
    """What a record without the setting gives, in C++."""
    kind, v = s["type"], s.get("default")
    if kind == "bool":
        return "true" if v else "false"
    if kind == "float":
        return number(v or 0.0)
    if kind == "int" and "enum" not in s:
        v = ((v or 0) + (1 << 31)) % (1 << 32) - (1 << 31)            # one is written 0xFFFFFFFF
        return "INT32_MIN" if v == -1 << 31 else str(v)
    if kind in TEXTS:
        return text_literal(v) if v is not None else "nullptr"
    if kind in VECTORS:
        return "{ " + ", ".join(number(x) for x in (v or [0.0] * VECTORS[kind][1])) + " }"
    if kind in ("enum", "int"):
        e = identifier(s["enum"])
        return f"{e}::{identifier(v)}" if v in {n for n, _x in enums[s["enum"]]["values"]} else f"{e}{{{v if isinstance(v, int) else ''}}}"
    raise ValueError(f"no default of a {kind}")


def bounds(s: Dict) -> str:
    """What the declaration says a setting's values keep to."""
    lo, hi = s.get("min"), s.get("max")
    said = [f"{lo:g} to {hi:g}"] if lo is not None and hi is not None else [f"at least {lo:g}"] if lo is not None \
        else [f"at most {hi:g}"] if hi is not None else []
    if s["type"] in TEXTS and "default" in s and s["default"] is None:
        said.append("the game's default is another text")
    if s["type"] == "string" and "enum" in s:
        said.append(f"of {s['enum']}")
    if s["type"] in ("string", "texture curve") and "to" in s:
        said.append(f"names a {s['to']}")
    if s["type"] in ("record", "struct") and "to" in s:
        said.append(f"declared as {s['to']}")
    return "; ".join(said)


class Writer:
    """The text of the structs. `hash_of` is the exe's hash of a name, `links` {a path: the struct a link to it gives}."""

    def __init__(self, hash_of: Callable[[str], int], enums: Dict[str, Dict], links: Dict[str, str], holds: Mapping[str, List[str]] = MappingProxyType({})):
        self.hash_of, self.enums, self.links, self.holds = hash_of, enums, links, holds
        self.held: Dict[Optional[str], Set[str]] = {None: set()}         # {a struct: its functions, its bases' too}

    def functions(self, s: Dict, name: str) -> List[str]:
        """The functions of one setting."""
        kind, many = s["type"], s.get("count", 1) != 1
        h = f"0x{self.hash_of(s['name']):08X}"
        get, put = identifier(f"Get{name}"), identifier(f"Set{name}")
        if kind in CURVES:
            t = f"const Curve<{CURVES[kind]}>*"
            arg, place, first = "", h, ""
            lines = [f"{t} {get}() const noexcept {{ return Pointer<const Curve<{CURVES[kind]}>>({h}, EKind::{_kind(kind)}, 0); }}",
                     f"bool {put}({t} p) noexcept {{ return PutCurve({h}, EKind::{_kind(kind)}, p); }}"]
            many = False
        else:
            arg, first, place = ("uint32 i", "uint32 i, ", f"{h}, i") if many else ("", "", f"{h}, 0")
            if kind == "enum" or "enum" in s and kind == "int":
                t, how = identifier(s["enum"]), "Enum" if kind == "enum" else "Number"
                lines = [f"{t} {get}({arg}) const noexcept {{ return {how}<{t}>({place}, {default(s, self.enums)}); }}",
                         f"bool {put}({first}{t} v) noexcept {{ return Put{how}<{t}>({place}, v); }}"]
            elif kind in VALUE:
                t, read, write = VALUE[kind]
                lines = [f"{t} {get}({arg}) const noexcept {{ return {read}({place}, {default(s, self.enums)}); }}",
                         f"bool {put}({first}{t} v) noexcept {{ return {write}({place}, v); }}"]
            elif kind in VECTORS:
                t = VECTORS[kind][0]
                lines = [f"{t} {get}({arg}) const noexcept {{ return Vector<{t}>({place}, EKind::{_kind(kind)}, "
                         f"{t}{default(s, self.enums)}); }}",
                         f"bool {put}({first}const {t}& v) noexcept {{ return PutVector({place}, EKind::{_kind(kind)}, v); }}"]
            else:
                t = self.links.get(s.get("to", "").lower(), "Record")
                lines = [f"{t}* {get}({arg}) const noexcept {{ return Link<{t}>({place}); }}",
                         f"bool {put}({first}{t}* p) noexcept {{ return PutLink({place}, p); }}"]
        said = bounds(s) if not (kind in ("record", "struct") and s.get("to", "").lower() in self.links) else ""
        lines[0] += f"  // {said}" if said else ""
        if many:
            lines.insert(0, f"uint32 {self.count_name(name)}() const noexcept {{ return Count({h}, EKind::{_kind(kind)}); }}")
        return ["    " + ln for ln in lines]

    def count_name(self, name: str) -> str:
        return f"Get{name}Count" if f"{name}Count" not in self.names else f"Get{name}Total"

    def struct(self, t: Type) -> List[str]:
        """One struct."""
        self.names = {n for _s, n in t.own}
        row = t.row
        out = ["", f"// {row['path']}" + (f" (type {row['name']})" if row["name"] != row["path"].split(".")[-1] else "")
               + (", held in place" if row["struct"] else ""),
               *(f"// in the game's categor{'y' if len(of) == 1 else 'ies'} {', '.join(of)}" for of in [self.holds.get(key(row))] if of),
               f"struct {t.cpp} : {t.base or 'Record'} {{",
               f"    static constexpr const char* kPath = {text_literal(row['path'])};",
               f"    static constexpr const char* kType = {text_literal(row['name'])};"]
        out += ["    static constexpr bool kInGameDatabase = false;"] if t.left else []
        for s, name in t.own:
            out += self.functions(s, name)
        mine = [m.group(1) for ln in out if (m := _FUNCTION.match(ln))]
        held = self.held[t.cpp] = self.held[t.base] | set(mine)
        if len(held) != len(self.held[t.base]) + len(mine):
            raise ValueError(f"{t.cpp} declares a function twice, or one of its base's")
        return out + ["};"]


def _kind(kind: str) -> str:
    return "".join(w.capitalize() for w in kind.split())


def link_names(types: List[Type]) -> Dict[str, str]:
    """{a path in lower case: the struct a link to it gives}: of the types of one path, the one named as it ends."""
    out: Dict[str, str] = {}
    for t in types:
        p = t.row["path"]
        if t.row["name"] == p.split(".")[-1] or p.lower() not in out:
            out[p.lower()] = t.cpp
    return out


def held_enums(types: List[Dict]) -> List[str]:
    """The enums some setting holds a value of, by its name's hash."""
    return sorted({s["enum"] for t in types for s in t["settings"] if s.get("type") == "enum"}, key=lambda n: (n.lower(), n))


def enums_text(names: List[str], enums: Dict[str, Dict], hash_of: Callable[[str], int], banner: str) -> str:
    """db/enums.hpp: for each enum, its values and the hashes of their names, in the exe's order."""
    out = [banner.rstrip("\n"), "#pragma once", "", '#include "sow/enums.hpp"', "",
           "// A record holds an enum's value as the hash of the value's name (roadmap 3.15).",
           "namespace sow::db {", "", "template <class E>", "struct EnumValue {", "    uint32 m_nHash;", "    E      m_Value;",
           "};", "", "template <class E>", "struct EnumValues;"]
    for n in names:
        e = identifier(n)
        rows = ", ".join(f"{{ 0x{hash_of(v):08X}, {e}::{identifier(v)} }}" for v, _x in enums[n]["values"])
        out += ["", "template <>", f"struct EnumValues<{e}> {{",
                f"    static constexpr EnumValue<{e}> kValues[] = {{ {rows} }};", "};"]
    return "\n".join(out + ["", "}  // namespace sow::db", ""])


def record_text(classes: List[int], banner: str) -> str:
    """db/record.hpp. `classes`: the class of each character from 0x20 to 0x7E, as the exe's hash takes it."""
    table = ",\n    ".join(", ".join(str(v) for v in classes[i:i + 20]) for i in range(0, len(classes), 20))
    return banner.rstrip("\n") + CORE.replace("@CLASSES@", table).replace("@SETTING@", f"0x{SETTING_SIZE:X}") \
        .replace("@TYPE@", f"0x{TYPE_SIZE:X}") % {
            **{f"d_{k}": v for k, v in DATABASE.items()}, **{f"c_{k}": v for k, v in CATEGORY.items()},
            **{f"r_{k}": v for k, v in RECORD.items()}, **{f"s_{k}": v for k, v in DESCRIPTOR.items()}}


CORE = r"""
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <type_traits>

#include "sow/address.hpp"
#include "sow/core.hpp"
#include "sow/db/enums.hpp"

// The game's database (roadmap 3.15). The game keeps its tuning in records: each has a name, belongs to a category
// ("Quest/Quests") and is of a type the exe declares, which says what it holds. Include the header of the types a mod
// uses (sow/db/Combat.hpp), call sow::Init once, and:
//
//     if (auto* pQuest = sow::db::Find<sow::db::Quest_Quest>("SomeQuest")) { ... }
//     sow::db::ForEach<sow::db::Inventory_WeaponData>([](auto& Weapon) { ... });
//
// A Set function changes the loaded record, not the game's files: it lasts until the game loads its database again, and
// takes effect where the game reads the setting after it (it reads many only when it makes an object). It returns false,
// and changes nothing, where the record has no such setting. A record holds a text, a vector or a curve by its address:
// what is set is a copy, made with malloc and never freed, so set one when it changes and not each frame.
//
// Find and ForEach see what the game has loaded, once it has loaded it. A pointer to a record, and one a Get function
// returns, is good until the game loads its database again. Nothing here takes a lock: change records from the game's own
// thread. A bool shares its 8 bytes with others of its record.
//
// NOT YET RUN IN THE GAME: the layout is read from the exe's code, and held to it by running that code.
namespace sow::db {

struct Category;
struct Database;

struct Vector2 {
    float x, y;
};

struct Vector4 {
    float x, y, z, w;
};

// What a key of a curve of textures holds: how far from the curve's own start the texture's path begins.
struct CurveText {
    uint32 m_nOffset;
};

// A curve: keys in the order of their times. A Get function returns null where the record has none. Some of the game's code
// stops the process on one with fewer than two keys.
template <class T>
struct Curve {
    struct Key {
        float m_fTime;
        T     m_Value;
    };
    uint32 m_nKeys;
    Key    m_aKeys[1];      // m_nKeys of them

    Curve() = delete;       // see CurveOf
    Curve(const Curve&) = delete;
    Curve& operator=(const Curve&) = delete;

    // A key's text, of a curve of textures.
    const char* Text(uint32 i) const noexcept {
        static_assert(std::is_same_v<T, CurveText>, "only a curve of textures holds texts");
        return reinterpret_cast<const char*>(this) + m_aKeys[i].m_Value.m_nOffset;
    }

    // How many bytes it takes, all its keys and their texts.
    std::size_t Size() const noexcept {
        std::size_t nSize = sizeof(m_nKeys) + sizeof(Key) * m_nKeys;
        if constexpr (std::is_same_v<T, CurveText>) {
            for (uint32 i = 0; i < m_nKeys; ++i) {
                const std::size_t nEnd = m_aKeys[i].m_Value.m_nOffset + std::strlen(Text(i)) + 1;
                nSize = nEnd > nSize ? nEnd : nSize;
            }
        }
        return nSize;
    }
};
static_assert(sizeof(Curve<float>::Key) == 8 && sizeof(Curve<CurveText>::Key) == 8 && sizeof(Curve<LTVector>::Key) == 16 &&
              offsetof(Curve<float>, m_aKeys) == 4, "Curve");

// A curve of N keys that a mod makes, to be set in a record:
//
//     sow::db::CurveOf<float, 2> Fade;
//     Fade.m_aKeys[0] = { 0.0f, 1.0f };        // a time and the value there
//     Fade.m_aKeys[1] = { 2.0f, 0.0f };
//     pRecord->SetFade(Fade);
template <class T, uint32 N>
struct CurveOf {
    static_assert(N > 0 && !std::is_same_v<T, CurveText>, "a curve has keys; one of textures has its texts after them");
    uint32                 m_nKeys = N;
    typename Curve<T>::Key m_aKeys[N] = {};

    operator const Curve<T>*() const noexcept { return reinterpret_cast<const Curve<T>*>(this); }
};

// What a setting holds, by the number its declaration has for it.
enum class EKind : uint8 {
    Bool = 1, Float, Int, String, Enum, Text, Vector2, Vector3, Vector4, Record, Struct, ColorCurve, FloatCurve,
    TextureCurve, IntCurve, VectorCurve
};

namespace detail {
inline constexpr uint8 kClass[] = {
    @CLASSES@
};
}  // namespace detail

// The game's hash of a name. Upper and lower case count the same.
constexpr uint32 HashName(const char* pName) noexcept {
    uint32 nHash = 0;
    for (; *pName != 0; ++pName) {
        const auto c = static_cast<unsigned char>(*pName);
        nHash = nHash * 0x397 + (c >= 0x20 && c < 0x7F ? detail::kClass[c - 0x20] : 0);
    }
    return nHash;
}

// One setting of a type, as the exe declares it.
struct Setting {
    const char* m_pName;
    const char* m_pText;            // the developers' words about it, its bounds and what it links to among them
    uint8       m_aDefault[16];
    uint32      m_nHash;
    EKind       m_eKind;
    uint8       m_aUnk0025[3];
    uint32      m_nCount;           // 0xFFFFFFFF: a list of any length
    uint32      m_nFlags;
    uint32      m_nState;           // once a database is loaded: 1, some record lays the setting out otherwise; 2, none does
    uint32      m_nUnk0034;
    void*       m_pUnk0038;
    uint8       m_nIndex;
    uint8       m_aUnk0041[7];
};
static_assert(sizeof(Setting) == @SETTING@, "Setting size");

// A type of record, as the exe declares it.
struct RecordType {
    const Setting*    m_pSettings;
    uint32            m_nSettings;
    uint32            m_nUnk000C;
    const char*       m_pName;
    const char*       m_pDescription;
    const char*       m_pPath;
    const RecordType* m_pParent;
    void*             m_pUnk0030;
    uint32            m_nFlags;
    uint32            m_nUnk003C;

    // Is it this type, or one that derives from it?
    bool Is(const char* pPath, const char* pName) const noexcept {
        for (const RecordType* p = this; p != nullptr; p = p->m_pParent) {
            if (std::strcmp(p->m_pPath, pPath) == 0 && std::strcmp(p->m_pName, pName) == 0) {
                return true;
            }
        }
        return false;
    }
};
static_assert(sizeof(RecordType) == @TYPE@, "RecordType size");

// Where one setting of a record lies.
struct Descriptor {
    uint32 m_nHash;
    uint32 m_nSortedHash;
    uint8  m_nIndex;
    uint8  m_nSortedIndex;
    uint8  m_nKind;                 // an EKind in the low 6 bits
    uint8  m_nUnk000B;
    uint16 m_nCount;
    uint16 m_nFirst;                // the place of its first value, 8 bytes each; a bool's counts bits, 32 to a place
};
static_assert(sizeof(Descriptor) == %(s_size)d && offsetof(Descriptor, m_nKind) == %(s_type)d &&
              offsetof(Descriptor, m_nCount) == %(s_count)d && offsetof(Descriptor, m_nFirst) == %(s_first)d, "Descriptor");

// A record. The structs of the types derive from it and add no data.
struct Record {
    enum : uint8 {
        kSorted = 1,        // its descriptors lie in the order of their hashes
        kNamed  = 2,
        kNative = 0x10      // its values lie as its type's struct would: see Holds
    };
    static constexpr bool kInGameDatabase = true;       // false in the types Get()'s database holds no record of

    Record() = delete;                                  // one is the game's: it is used where it lies, by pointer or by reference
    Record(const Record&) = delete;
    Record& operator=(const Record&) = delete;


    uint8             m_nSettings;
    uint8             m_nFlags;
    uint8             m_aUnk0002[2];
    uint32            m_nHash;      // its name's; a record held in place has no name
    const Descriptor* m_pDescriptors;
    uint64*           m_pValues;
    Category*         m_pCategory;  // of a record held in place, the one of the record that holds it
    const char*       m_pName;      // only where kNamed is set: a record held in place ends before it

    const char* RecordName() const noexcept { return (m_nFlags & kNamed) != 0 ? m_pName : nullptr; }

    // The type the exe declares for it, null where it knows none. A record held in place does not say its own: the setting
    // that holds it does, and its Get function returns that type.
    const RecordType* Type() const noexcept;

    // Is it a record of T, or of a type that derives from T?
    template <class T>
    bool Is() const noexcept;

    template <class T>
    T* As() noexcept { return Is<T>() ? static_cast<T*>(this) : nullptr; }

    // Where it holds a setting, null where it does not.
    const Descriptor* FindSetting(uint32 nHash) const noexcept {
        for (uint32 i = 0; i < m_nSettings; ++i) {
            if (m_pDescriptors[i].m_nHash == nHash) {
                return &m_pDescriptors[i];
            }
        }
        return nullptr;
    }

    // How many values it holds of a setting.
    uint32 Count(uint32 nHash, EKind eKind) const noexcept {
        const Descriptor* p = Holds(nHash, eKind);
        return p != nullptr ? p->m_nCount : 0;
    }

    // The values themselves: a default is returned where the record has none, nothing is changed where it has none.
    bool Bool(uint32 nHash, uint32 i, bool bDefault) const noexcept {
        uint32 nBit = 0;
        const uint64* p = Bit(nHash, i, nBit);
        return p != nullptr ? (*p >> nBit & 1) != 0 : bDefault;
    }
    bool PutBool(uint32 nHash, uint32 i, bool bValue) noexcept {
        uint32 nBit = 0;
        uint64* p = Bit(nHash, i, nBit);
        if (p != nullptr) {
            *p = bValue ? *p | uint64{1} << nBit : *p & ~(uint64{1} << nBit);
        }
        return p != nullptr;
    }
    float Float(uint32 nHash, uint32 i, float fDefault) const noexcept { return Low(nHash, EKind::Float, i, fDefault); }
    bool PutFloat(uint32 nHash, uint32 i, float fValue) noexcept { return PutLow(nHash, EKind::Float, i, fValue); }
    int32 Int(uint32 nHash, uint32 i, int32 nDefault) const noexcept { return Low(nHash, EKind::Int, i, nDefault); }
    bool PutInt(uint32 nHash, uint32 i, int32 nValue) noexcept { return PutLow(nHash, EKind::Int, i, nValue); }

    // An enum's value is held as the hash of its name, or, by a setting of the kind Int, as its number.
    template <class E>
    E Enum(uint32 nHash, uint32 i, E eDefault) const noexcept {
        const uint64* p = Place(nHash, EKind::Enum, i);
        if (p != nullptr) {
            for (const EnumValue<E>& Value : EnumValues<E>::kValues) {
                if (Value.m_nHash == static_cast<uint32>(*p)) {
                    return Value.m_Value;
                }
            }
        }
        return eDefault;
    }
    template <class E>
    bool PutEnum(uint32 nHash, uint32 i, E eValue) noexcept {
        for (const EnumValue<E>& Value : EnumValues<E>::kValues) {
            if (Value.m_Value == eValue) {
                return PutLow(nHash, EKind::Enum, i, Value.m_nHash);
            }
        }
        return false;
    }

    template <class E>
    E Number(uint32 nHash, uint32 i, E eDefault) const noexcept { return Low(nHash, EKind::Int, i, eDefault); }
    template <class E>
    bool PutNumber(uint32 nHash, uint32 i, E eValue) noexcept { return PutLow(nHash, EKind::Int, i, eValue); }

    // Texts, vectors, curves and links are held by address. PutPointer alone keeps the address it is given: what lies there
    // has to stay as long as the database does.
    template <class T>
    T* Pointer(uint32 nHash, EKind eKind, uint32 i) const noexcept {
        const uint64* p = Place(nHash, eKind, i);
        return p != nullptr ? reinterpret_cast<T*>(static_cast<std::uintptr_t>(*p)) : nullptr;
    }
    bool PutPointer(uint32 nHash, EKind eKind, uint32 i, const void* pValue) noexcept {
        uint64* p = Place(nHash, eKind, i);
        if (p == nullptr) {
            return false;
        }
        *p = reinterpret_cast<std::uintptr_t>(pValue);
        return true;
    }
    const char* Text(uint32 nHash, uint32 i, const char* pDefault) const noexcept {
        const char* p = Pointer<const char>(nHash, EKind::String, i);
        return p != nullptr ? p : pDefault;
    }
    bool PutText(uint32 nHash, uint32 i, const char* pValue) noexcept { return PutWords(nHash, EKind::String, i, pValue); }
    const char* Label(uint32 nHash, uint32 i, const char* pDefault) const noexcept {
        const char* p = Pointer<const char>(nHash, EKind::Text, i);
        return p != nullptr ? p : pDefault;
    }
    bool PutLabel(uint32 nHash, uint32 i, const char* pValue) noexcept { return PutWords(nHash, EKind::Text, i, pValue); }
    template <class T>
    T Vector(uint32 nHash, uint32 i, EKind eKind, T Default) const noexcept {
        const T* p = Pointer<const T>(nHash, eKind, i);
        return p != nullptr ? *p : Default;
    }
    template <class T>
    bool PutVector(uint32 nHash, uint32 i, EKind eKind, const T& Value) noexcept { return PutCopy(nHash, eKind, i, &Value, sizeof(T)); }
    template <class T>
    bool PutCurve(uint32 nHash, EKind eKind, const Curve<T>* p) noexcept { return p != nullptr && PutCopy(nHash, eKind, 0, p, p->Size()); }

    // A link to another record, or a record held in place: null where there is none.
    template <class T>
    T* Link(uint32 nHash, uint32 i) const noexcept { return Pointer<T>(nHash, EKind::Record, i); }
    bool PutLink(uint32 nHash, uint32 i, const void* pRecord) noexcept { return PutPointer(nHash, EKind::Record, i, pRecord); }

private:
    bool PutWords(uint32 nHash, EKind eKind, uint32 i, const char* pValue) noexcept {
        return pValue != nullptr && PutCopy(nHash, eKind, i, pValue, std::strlen(pValue) + 1);
    }
    bool PutCopy(uint32 nHash, EKind eKind, uint32 i, const void* pFrom, std::size_t nSize) noexcept {
        uint64* p = Place(nHash, eKind, i);
        void* pCopy = p != nullptr ? std::malloc(nSize) : nullptr;
        if (pCopy == nullptr) {
            return false;
        }
        std::memcpy(pCopy, pFrom, nSize);
        *p = reinterpret_cast<std::uintptr_t>(pCopy);
        return true;
    }

    // A record held in place counts as a link: the game marks both alike when it loads them. A kNative record is said to
    // hold nothing: the game's own getters misread one (its bools, its short lists, whatever they find by its index), so
    // none of the game's records should be one.
    const Descriptor* Holds(uint32 nHash, EKind eKind) const noexcept {
        const Descriptor* p = (m_nFlags & kNative) == 0 ? FindSetting(nHash) : nullptr;
        if (p == nullptr) {
            return nullptr;
        }
        const auto eHeld = static_cast<EKind>(p->m_nKind & 0x3F);
        const auto Kind = [](EKind e) { return e == EKind::Struct ? EKind::Record : e; };
        return Kind(eHeld) == Kind(eKind) ? p : nullptr;
    }
    uint64* Place(uint32 nHash, EKind eKind, uint32 i) const noexcept {
        const Descriptor* p = Holds(nHash, eKind);
        return p != nullptr && i < p->m_nCount ? m_pValues + p->m_nFirst + i : nullptr;
    }
    // The 8 bytes a bool lies in, and which bit of them it is: 32 share a place.
    uint64* Bit(uint32 nHash, uint32 i, uint32& nBit) const noexcept {
        const Descriptor* p = Holds(nHash, EKind::Bool);
        if (p == nullptr || i >= p->m_nCount) {
            return nullptr;
        }
        nBit = (p->m_nFirst + i) & 31;
        return m_pValues + ((p->m_nFirst + i) >> 5);
    }
    template <class T>
    T Low(uint32 nHash, EKind eKind, uint32 i, T Default) const noexcept {
        if (const uint64* p = Place(nHash, eKind, i)) {
            std::memcpy(&Default, p, sizeof(T));
        }
        return Default;
    }
    template <class T>
    bool PutLow(uint32 nHash, EKind eKind, uint32 i, T Value) noexcept {
        uint64* p = Place(nHash, eKind, i);
        if (p != nullptr) {
            std::memcpy(p, &Value, sizeof(T));
        }
        return p != nullptr;
    }
};
static_assert(sizeof(Record) == %(r_size)d && offsetof(Record, m_nHash) == %(r_hash)d &&
              offsetof(Record, m_pDescriptors) == %(r_descriptors)d && offsetof(Record, m_pValues) == %(r_values)d &&
              offsetof(Record, m_pCategory) == %(r_category)d && offsetof(Record, m_pName) == %(r_name)d, "Record");

// Records of one type.
struct Category {
    const char*       m_pName;          // "Quest/Quests"
    const char*       m_pTypePath;      // "Quest.Quest"
    const char*       m_pUnk0010;
    Database*         m_pDatabase;
    const RecordType* m_pType;          // null where the exe declares no type of that path
    uint32            m_nRecords;
    uint32            m_nIndex;
    uint8             m_nUnk0030;
    uint8             m_aUnk0031[7];
    Record*           m_pRecords;
    uint32            m_nInPlace;
    uint32            m_nUnk0044;
    void*             m_pInPlace;       // the records other records hold in place, 0x20 bytes each: no name
    uint32            m_nHash;          // its name's
    uint32            m_nUnk0054;

    Record* Find(uint32 nHash) const noexcept {
        for (uint32 i = 0; i < m_nRecords; ++i) {
            if (m_pRecords[i].m_nHash == nHash) {
                return &m_pRecords[i];
            }
        }
        return nullptr;
    }
    Record* Find(const char* pName) const noexcept { return Find(HashName(pName)); }
};
static_assert(sizeof(Category) == %(c_size)d && offsetof(Category, m_pTypePath) == %(c_path)d &&
              offsetof(Category, m_pDatabase) == %(c_database)d && offsetof(Category, m_pType) == %(c_type)d &&
              offsetof(Category, m_nRecords) == %(c_records)d && offsetof(Category, m_pRecords) == %(c_first_record)d &&
              offsetof(Category, m_nInPlace) == %(c_structs)d && offsetof(Category, m_pInPlace) == %(c_first_struct)d &&
              offsetof(Category, m_nHash) == %(c_hash)d, "Category");

struct Database {
    uint8     m_aUnk0000[72];
    uint32    m_nCategories;
    uint32    m_nUnk004C;
    Category* m_pCategories;

    Category* Find(uint32 nHash) const noexcept {
        for (uint32 i = 0; i < m_nCategories; ++i) {
            if (m_pCategories[i].m_nHash == nHash) {
                return &m_pCategories[i];
            }
        }
        return nullptr;
    }
    Category* Find(const char* pName) const noexcept { return Find(HashName(pName)); }
};
static_assert(offsetof(Database, m_nCategories) == %(d_count)d && offsetof(Database, m_pCategories) == %(d_categories)d, "Database");

inline const RecordType* Record::Type() const noexcept {
    return (m_nFlags & kNamed) != 0 && m_pCategory != nullptr ? m_pCategory->m_pType : nullptr;
}

template <class T>
bool Record::Is() const noexcept {
    const RecordType* p = Type();
    return p != nullptr && p->Is(T::kPath, T::kType);
}

// The game's database: null before sow::Init, on an unknown build, and until the game has loaded it.
inline Database* Get() noexcept {
    const void* p = Address(ids::Global::GameDatabase);
    return p != nullptr ? *static_cast<Database* const*>(p) : nullptr;
}

// Calls Do(T&) with every record of T and of the types that derive from it, but not with those other records hold in place.
template <class T, class F>
void ForEach(F Do) {
    static_assert(T::kInGameDatabase, "the game's own database holds no records of this type");
    const Database* pDatabase = Get();
    for (uint32 i = 0; pDatabase != nullptr && i < pDatabase->m_nCategories; ++i) {
        const Category& Held = pDatabase->m_pCategories[i];
        if (Held.m_pType != nullptr && Held.m_pType->Is(T::kPath, T::kType)) {
            for (uint32 k = 0; k < Held.m_nRecords; ++k) {
                Do(static_cast<T&>(Held.m_pRecords[k]));
            }
        }
    }
}

// The record of T, or of a type that derives from it, with this name: null where there is none.
template <class T>
T* Find(const char* pName) noexcept {
    static_assert(T::kInGameDatabase, "the game's own database holds no records of this type");
    const uint32 nHash = HashName(pName);
    const Database* pDatabase = Get();
    for (uint32 i = 0; pDatabase != nullptr && i < pDatabase->m_nCategories; ++i) {
        const Category& Held = pDatabase->m_pCategories[i];
        if (Held.m_pType != nullptr && Held.m_pType->Is(T::kPath, T::kType)) {
            if (Record* p = Held.Find(nHash)) {
                return static_cast<T*>(p);
            }
        }
    }
    return nullptr;
}

}  // namespace sow::db
"""


def texts(cats: Dict[str, Dict], primary: str, hash_of: Callable[[str], int], classes: List[int], banner: str,
          of: Mapping[str, Mapping] = MappingProxyType({})) -> Dict[str, str]:
    """{a header's name in include/sow/db/: its text}. of: categories.types_of's, for the comment that says where a type's records lie."""
    holds: Dict[str, List[str]] = {}
    for c, by in sorted(of.items()):
        holds.setdefault(by["type"], []).append(c)
    enums = {n: by[primary] for n, by in agreed(cats).items()}
    types = cats[primary]["schemas"]["types"]
    every = plan(types, held_types(types, cats[primary]["database"]["modules"]))
    w = Writer(hash_of, enums, link_names(every), holds)
    structs = {t.cpp: w.struct(t) for t in every}
    top = banner.rstrip("\n")
    out = {"record.hpp": record_text(classes, banner),
           "enums.hpp": enums_text(held_enums(types), enums, hash_of, banner),
           "forward.hpp": "\n".join([top, "#pragma once", "", "// The database's record types (roadmap 3.15), each declared in the header "
                                   "named after its path's first word.", "namespace sow::db {", "", "struct Record;"]
                                  + [f"struct {t.cpp};" for t in sorted(every, key=lambda t: t.cpp)]
                                  + ["", "}  // namespace sow::db", ""])}
    files: Dict[str, List[Type]] = {}
    for t in every:
        files.setdefault(t.file, []).append(t)
    if len({f.lower() for f in list(files) + list(out) + [ALL]}) != len(files) + len(out) + 1:
        raise ValueError("two headers of one name")
    for f, held in files.items():
        lines = [top, "#pragma once", "", '#include "sow/db/record.hpp"', '#include "sow/db/forward.hpp"']
        lines += ['#include "sow/db/Base.hpp"'] if f != "Base.hpp" and any(t.base for t in held) else []
        lines += ["", "namespace sow::db {"]
        for t in held:
            lines += structs[t.cpp]
        out[f] = "\n".join(lines + ["", "}  // namespace sow::db", ""])
    out[ALL] = "\n".join([top, "#pragma once", ""] + [f'#include "sow/db/{f}"' for f in sorted(files)] + [""])
    return out


def write(include_dir: str, new: Dict[str, str], w) -> None:
    for name, text in new.items():
        w(os.path.join(include_dir, "sow", "db", name), text)
