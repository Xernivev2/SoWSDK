# SPDX-License-Identifier: MIT
"""include/sow/enums.hpp: the game's own enums, by the names and values its exe declares (roadmap 3.15).

The database's settings name an enum's values in text, so the exe holds a table of each: `schemas` reads
them. An enum every build declares alike is an `enum class` of 32 bits, the width its table and the
settings that hold one have. A name C++ or a Windows header takes gets an underscore after it; one that
begins with a digit gets one before.
"""

from __future__ import annotations

from typing import Dict, List

HEAD = """#pragma once

#include "sow/core.hpp"

// The game's enums (roadmap 3.15), from the tables its exe declares for its database: names and values are
// the game's own. The count of settings is how many of the database's settings hold a value of the enum. A
// member of a class that holds one may be narrower than the enum's 32 bits.
namespace sow {
"""

# C++'s words, and names Windows headers define as macros
TAKEN = frozenset("""alignas alignof and and_eq asm auto bitand bitor bool break case catch char char8_t char16_t char32_t
class compl concept const consteval constexpr constinit const_cast continue co_await co_return co_yield decltype default
delete do double dynamic_cast else enum explicit export extern false float for friend goto if inline int long mutable
namespace new noexcept not not_eq nullptr operator or or_eq private protected public register reinterpret_cast requires
return short signed sizeof static static_assert static_cast struct switch template this thread_local throw true try
typedef typeid typename union unsigned using virtual void volatile wchar_t while xor xor_eq
ABSOLUTE ALTERNATE CALLBACK CONST DELETE DIFFERENCE DOMAIN ERROR FAR FALSE IGNORE IN INFINITE MessageBox NEAR NULL OPAQUE
OPTIONAL OUT OVERFLOW PASSTHROUGH RELATIVE STRICT TRANSPARENT TRUE UNDERFLOW VOID far interface max min near small
GetClassInfo GetClassName GetCurrentTime GetFreeSpace GetJob GetMessage GetObject GetProp SetForm SetJob SetPort SetProp
""".split())


def identifier(name: str) -> str:
    return f"_{name}" if name[0].isdigit() else f"{name}_" if name in TAKEN else name


def agreed(cats: Dict[str, Dict]) -> Dict[str, Dict[str, Dict]]:
    """{enum: {build: its row}} for the enums every build declares with the same values."""
    rows = {b: {e["name"]: e for e in (c.get("schemas") or {}).get("enums", [])} for b, c in cats.items()}
    everywhere = set.intersection(*(set(r) for r in rows.values())) if rows else set()
    return {n: {b: rows[b][n] for b in rows} for n in sorted(everywhere, key=lambda n: (n.lower(), n))
            if all(rows[b][n]["values"] == next(iter(rows.values()))[n]["values"] for b in rows)}


def users(doc: Dict) -> Dict[str, int]:
    """How many settings hold each enum's values."""
    out: Dict[str, int] = {}
    for t in doc.get("types", []):
        for s in t["settings"]:
            if "enum" in s:
                out[s["enum"]] = out.get(s["enum"], 0) + 1
    return out


def enums_hpp(cats: Dict[str, Dict], primary: str, banner: str) -> str:
    """The header's text."""
    used = users(cats[primary].get("schemas") or {})
    lines: List[str] = [banner.rstrip("\n"), HEAD.rstrip("\n")]
    for name, by in agreed(cats).items():
        where = ", ".join(f"{b.split('-')[0].capitalize()} {by[b]['at']}" for b in sorted(by, key=lambda b: (b != primary, b)))
        n = used.get(name, 0)
        lines += ["", f"// {name}, declared at {where}" + (f"; {n} setting{'s' if n > 1 else ''} of the database." if n else "."),
                  f"enum class {identifier(name)} : int32 {{"]
        lines += [f"    {identifier(v)} = {value}," for v, value in by[primary]["values"]]
        lines.append("};")
    return "\n".join(lines + ["", "}  // namespace sow", ""])
