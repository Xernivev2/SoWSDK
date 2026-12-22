# SPDX-License-Identifier: MIT
"""include/sow/named_classes.hpp: the C++ classes outside the ClassDef line that the exe's own texts name
(roadmap 3.12, `diagnostics` in arguments.json).

A class here has a name, a size, a table and a constructor, and no members: what the exe shows of it so
far. Each is a struct of its size with its table's pointer first, that cannot be made or copied, and the
IDs its addresses have (sow/ids.hpp); a mod compares an object's table with sow::Address(T::kVTableId),
or hooks a slot of it. Only what every build names alike is declared.
"""

from __future__ import annotations

import collections
from typing import Dict, List

HEAD = """#pragma once

#include "sow/ids.hpp"

// C++ classes outside the engine's ClassDef list (roadmap 3.12), named by the exe's own texts: a class's
// constructor loads "X::X", which MSVC wrote for __FUNCTION__, or its singleton's messages do. The size is
// what the class's own destructor frees and what its constructor's callers allocate. No member is known:
// each is its table's pointer and bytes. kVTableId and kConstructorId index the running build's addresses
// (sow::Address, after sow::Init); kNumSlots counts the table's functions, the destructor first.
namespace sow {
"""


def named(cats: Dict[str, Dict], key: str) -> Dict[str, Dict[str, Dict]]:
    """{class: {build: its row}} for the classes every build's `diagnostics` names (key: "classes" or
    "singletons"), with one size and one number of slots."""
    rows = {b: {r["class"]: r for r in ((c.get("arguments") or {}).get("diagnostics") or {}).get(key, [])}
            for b, c in cats.items()}
    everywhere = set.intersection(*(set(r) for r in rows.values())) if rows else set()
    return {n: {b: rows[b][n] for b in rows} for n in sorted(everywhere)
            if len({(rows[b][n]["size"], len(rows[b][n]["slots"])) for b in rows}) == 1}


def _where(by: Dict[str, Dict], primary: str, get) -> str:
    """Steam 0x1f8f0a0, Gog 0x1f9e968: the primary build's address first."""
    return ", ".join(f"{b.split('-')[0].capitalize()} {get(by[b])}" for b in sorted(by, key=lambda b: (b != primary, b)))


def _struct(name: str, row: Dict, constants: List[str]) -> List[str]:
    out = [f"struct {name} {{"]
    if row["table"]:
        out += [f"    static constexpr uint32 kVTableId = ids::VTable::{name};",
                f"    static constexpr uint32 kNumSlots = {len(row['slots'])};"]
    out += [f"    static constexpr uint32 kConstructorId = ids::Ctor::{name};", *constants,
            f"    {name}() = delete;", f"    {name}(const {name}&) = delete;"]
    size = int(row["size"], 16) if row["size"] else None
    if size is not None:
        out += ["", "    void* const* m_pVTable;", f"    uint8 m_aData[0x{size - 8:X}];"]
    out.append("};")
    if size is not None:
        out.append(f'static_assert(sizeof({name}) == 0x{size:X}, "{name}: size");')
    return out


def named_hpp(cats: Dict[str, Dict], primary: str, banner: str) -> str:
    """The header's text."""
    classes, singles = named(cats, "classes"), named(cats, "singletons")
    lines = [banner.rstrip("\n"), HEAD.rstrip("\n")]
    shared = collections.Counter(by[primary]["base"]["constructor"] for by in classes.values() if by[primary]["base"])
    for n, by in classes.items():
        r = by[primary]
        lines += ["", f"// {n}: table {_where(by, primary, lambda x: x['table'])}.",
                  f"// Constructor {_where(by, primary, lambda x: x['constructor'])} loads \"{r['text']}\"."]
        if all(x["base"] for x in by.values()):
            k = shared[r["base"]["constructor"]] - 1
            lines.append(f"// Its C++ base's constructor: {_where(by, primary, lambda x: x['base']['constructor'])}"
                         + (f", the base of {k} more here." if k > 1 else ", the base of one more here." if k else "."))
        for m in r["methods"]:
            lines.append(f"// Slot {m['slot']}'s function loads the text \"{n}::{m['name']}\".")
        lines += _struct(n, r, [])
    for n, by in singles.items():
        r = by[primary]
        lines += ["", f"// {n}, a singleton: its constructor ({_where(by, primary, lambda x: x['constructor'])}) stores the",
                  f"// one object's address in the global at {_where(by, primary, lambda x: x['global'])}."]
        lines.append(f"// Its table: {_where(by, primary, lambda x: x['table'])}." if r["size"] else "// Its size is not known.")
        lines += _struct(n, r, [f"    static constexpr uint32 kGlobalId = ids::Global::{n};    // the address of its pointer"])
    lines += ["", "}  // namespace sow", ""]
    return "\n".join(lines)
