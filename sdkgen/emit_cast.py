# SPDX-License-Identifier: MIT
"""include/sow/cast.hpp: what class an object of the running game is (roadmap 4.2).

The engine answers that with one record a class, its ClassDef, and so does each of its Lua casts (item 1.2): an
object's class info, at +0x78, begins with the address of its record, and each record with a parent leads to that one.
`sow::Cast` walks the same line, but for the classes whose C++ base is not their record's parent (item 3.3): from those it
goes on to the C++ base, so that what it returns a pointer to is what the headers declare.
"""

from __future__ import annotations

from typing import Dict

HEAD = """#pragma once

#include <array>
#include <type_traits>

#include "sow/address.hpp"
#include "sow/classes/BaseClass.hpp"

// What class an object is (roadmap 4.2), asked as the game's own casts ask it. After sow::Init:
//
//     if (auto* pPlayer = sow::Cast<sow::CPlayerObj>(pObject)) { ... }     // null where it is none
//
// The class's own header must be included (sow/sow.hpp has them all).
namespace sow {

"""

BODY = """
// The record of an object's class; null where the object has none.
inline const ClassDef* ClassOf(const BaseClass* pObject) noexcept {
    const void* pInfo = pObject != nullptr ? pObject->m_pClassInfo : nullptr;
    return pInfo != nullptr ? *static_cast<const ClassDef* const*>(pInfo) : nullptr;
}

// The name of an object's class ("NPC"); null where the object has none.
inline const char* ClassName(const BaseClass* pObject) noexcept {
    const ClassDef* pClass = ClassOf(pObject);
    return pClass != nullptr ? pClass->m_ClassName : nullptr;
}

namespace detail {

// The record of a class's C++ base.
inline const ClassDef* BaseOf(const ClassDef* pClass) noexcept {
    for (const OtherBase& Row : kOtherBases) {
        if (pClass == Address(Row.m_nClass)) {
            return static_cast<const ClassDef*>(Address(Row.m_nBase));
        }
    }
    return pClass->m_ParentClass;
}

}  // namespace detail

// Is an object a T, or of a class that derives from T? Before sow::Init, and on an unknown build, nothing is.
template <class T>
bool IsA(const BaseClass* pObject) noexcept {
    static_assert(detail::kClassDefOf<T> != ids::kCount, "no class of the engine's class list");
    static_assert(std::is_base_of_v<BaseClass, T>, "a class outside BaseClass's line: its objects are no BaseClass");
    for (const ClassDef* p = ClassOf(pObject); p != nullptr; p = detail::BaseOf(p)) {
        if (p == Address(detail::kClassDefOf<T>)) {
            return true;
        }
    }
    return false;
}

template <class T>
T* Cast(BaseClass* pObject) noexcept {
    return IsA<T>(pObject) ? static_cast<T*>(pObject) : nullptr;
}
template <class T>
const T* Cast(const BaseClass* pObject) noexcept {
    return IsA<T>(pObject) ? static_cast<const T*>(pObject) : nullptr;
}

}  // namespace sow
"""


def cast_hpp(classes: Dict[str, Dict], banner: str) -> str:
    """`classes`: hierarchy.view's: "parent" is the C++ base, "classdef_parent" the ClassDef record's."""
    names = sorted(classes)
    other = [(n, classes[n]["parent"]) for n in names if classes[n]["classdef_parent"] != classes[n]["parent"]]
    if any(base is None for _n, base in other):
        raise ValueError(f"classes whose record has a parent, but that have no C++ base: {[n for n, base in other if base is None]}")
    out = [banner.rstrip("\n") + "\n" + HEAD.rstrip("\n"), ""]
    out += [f"class {n};" for n in names if n != "BaseClass"]
    out += ["", "namespace detail {", "", "template <class T>", "inline constexpr uint32 kClassDefOf = ids::kCount;"]
    out += [f"template <> inline constexpr uint32 kClassDefOf<{n}> = ids::ClassDef::{n};" for n in names]
    out += ["", "// Classes whose C++ base is not their record's parent (roadmap 3.3).", "struct OtherBase {",
            "    uint32 m_nClass, m_nBase;", "};", f"inline constexpr std::array<OtherBase, {len(other)}> kOtherBases = {{{{"]
    out += [f"    {{ ids::ClassDef::{n}, ids::ClassDef::{base} }}," for n, base in other]
    return "\n".join(out + ["}};", "", "}  // namespace detail"]) + "\n" + BODY
