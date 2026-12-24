# SPDX-License-Identifier: MIT
"""The address library's headers (roadmap 2.2 and 2.3), from data/<build>/ alone.

include/sow/ids.hpp: one constant per ID (roadmap 2.1), `sow::ids::GameBase::HasScriptTag` for a
method and `sow::ids::VTable::NPC` for a class's table, each an index into one table of addresses.
The indices hold for one version of the SDK: a mod compiles them in, so it never needs a name
lookup at run time.

include/sow/address.hpp: every known build's RVAs, in ID order (0 where a build lacks the ID), and
the lookup. `sow::Init(module)` is called once by the mod, with the game's module base (what
`GetModuleHandleW(nullptr)` returns in the game's process: the SDK includes no Windows header). It
reads the running exe's PE header, matches its TimeDateStamp and SizeOfImage against the known
builds (sdkgen/builds.py, each held to its exe by a test), and fills the table once with module
base + RVA: GOG can move (ASLR), so no absolute address is stored. `sow::Address(id)` is then one
indexed read, null before Init, on an unknown build, or for an ID the build lacks. The table is
written once, before other threads read it, so a lookup needs no lock.

BUILT, NOT RUN in the game until a mod uses it (roadmap 4). Tests compile and run Init against
made-up PE headers, and read the compiled lookup's assembly.
"""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

KIND_NAMES = ("ClassDef", "Ctor", "Dtor", "Global", "Lua", "Saved", "VTable")
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")


def id_order(builds: Dict[str, Dict[str, str]]) -> List[str]:
    """Every ID any build derives, sorted: an ID's index is its position."""
    return sorted({i for ids in builds.values() for i in ids})


def split_id(i: str) -> Tuple[str, str]:
    """The C++ namespace and constant of an ID: `VTable:NPC` -> (VTable, NPC), `NPC::Hide` -> (NPC,
    Hide). An ID that would not make two C++ identifiers is refused (ValueError)."""
    if "::" in i:
        ns, name = i.split("::", 1)
    else:
        ns, _, name = i.partition(":")
    if not (IDENT.match(ns) and IDENT.match(name)):
        raise ValueError(f"the ID {i!r} makes no C++ names")
    return ns, name


def ids_hpp(order: List[str], banner: str) -> str:
    """include/sow/ids.hpp."""
    by_ns: Dict[str, List[Tuple[str, int]]] = {}
    for k, i in enumerate(order):
        ns, name = split_id(i)
        by_ns.setdefault(ns, []).append((name, k))
    clash = sorted({split_id(i)[0] for i in order if "::" in i} & set(KIND_NAMES))
    if clash:
        raise ValueError(f"a class with methods is named as a kind of ID: {clash}")
    lines = [banner.rstrip("\n"), "#pragma once", "", '#include "sow/core.hpp"', "",
             "// One constant per ID (roadmap 2.1): an index into the table sow::Init fills",
             "// (sow/address.hpp). A class's IDs: ClassDef::, Ctor::, Dtor::, VTable::; a method's: its class.",
             "// Global:: is where a singleton's pointer lies (roadmap 3.12), Saved:: where the way to an object the game",
             "// saves begins (3.16; sow/saved.hpp), Lua:: what runs Lua in the game (3.22; sow/lua.hpp).",
             "namespace sow::ids {", "", f"inline constexpr uint32 kCount = {len(order)};"]
    for ns in sorted(by_ns, key=lambda n: (n not in KIND_NAMES, n)):
        lines += ["", f"namespace {ns} {{"]
        lines += [f"inline constexpr uint32 {name} = {k};" for name, k in by_ns[ns]]
        lines.append(f"}}  // namespace {ns}")
    lines += ["", "}  // namespace sow::ids", ""]
    return "\n".join(lines)


def address_hpp(order: List[str], builds: List[Tuple[str, int, int, Dict[str, str]]], banner: str) -> str:
    """include/sow/address.hpp. `builds`: (name, TimeDateStamp, SizeOfImage, ID -> RVA) for every
    known build."""
    lines = [banner.rstrip("\n"), "#pragma once", "", "#include <cstdlib>", "#include <cstring>", "",
             '#include "sow/ids.hpp"', "",
             "namespace sow {", "", "namespace detail {", "",
             "// A known build: the running exe's PE header names it (TimeDateStamp, SizeOfImage).",
             "struct Build {",
             "    const char*   name;",
             "    uint32        timestamp;",
             "    uint32        size_of_image;",
             "    const uint32* rva;      // ids::kCount entries, in ID order; 0: the build has no such address",
             "};", ""]
    tables = []
    for name, stamp, size, ids in builds:
        arr = "kRva_" + re.sub(r"\W", "_", name)
        tables.append((name, stamp, size, arr))
        vals = [int(ids[i], 16) if i in ids else 0 for i in order]
        lines.append(f"inline constexpr uint32 {arr}[ids::kCount] = {{")
        for k in range(0, len(vals), 8):
            lines.append("    " + ", ".join(f"0x{v:X}" for v in vals[k:k + 8]) + ",")
        lines += ["};", ""]
    lines.append("inline constexpr Build kBuilds[] = {")
    lines += [f'    {{"{n}", 0x{s:08X}u, 0x{z:08X}u, {a}}},' for n, s, z, a in tables]
    lines += ["};", "",
              "inline void*        g_address[ids::kCount] = {};   // filled once by sow::Init",
              "inline const Build* g_build = nullptr;", "",
              "}  // namespace detail", "",
              "// The build sow::Init found, or null (before Init, or on an unknown build).",
              "inline const char* BuildName() noexcept { return detail::g_build ? detail::g_build->name : nullptr; }", "",
              "// Detects the running build from its exe's PE header and fills the address table once.",
              "// `module` is the game's module base: GetModuleHandleW(nullptr) in the game's process.",
              "// Call it once, before other threads read addresses. False on an unknown build: every",
              "// address then stays null.",
              "inline bool Init(const void* module) noexcept {",
              "    const auto* base = static_cast<const unsigned char*>(module);",
              "    if (base == nullptr || base[0] != 'M' || base[1] != 'Z') {",
              "        return false;",
              "    }",
              "    uint32 lfanew = 0, stamp = 0, size = 0;",
              "    std::memcpy(&lfanew, base + 0x3C, 4);",
              "    const unsigned char* nt = base + lfanew;",
              "    if (nt[0] != 'P' || nt[1] != 'E' || nt[2] != 0 || nt[3] != 0) {",
              "        return false;",
              "    }",
              "    std::memcpy(&stamp, nt + 8, 4);          // IMAGE_FILE_HEADER.TimeDateStamp",
              "    std::memcpy(&size, nt + 24 + 56, 4);     // IMAGE_OPTIONAL_HEADER64.SizeOfImage",
              "    for (const detail::Build& b : detail::kBuilds) {",
              "        if (b.timestamp == stamp && b.size_of_image == size) {",
              "            for (uint32 i = 0; i < ids::kCount; ++i) {",
              "                detail::g_address[i] = b.rva[i] != 0 ? const_cast<unsigned char*>(base) + b.rva[i] : nullptr;",
              "            }",
              "            detail::g_build = &b;",
              "            return true;",
              "        }",
              "    }",
              "    return false;",
              "}", "",
              "// The address of an ID in the running build: one indexed read. Null before Init, on an",
              "// unknown build, or for an ID the build lacks.",
              "inline void* Address(uint32 id) noexcept { return detail::g_address[id]; }", "",
              "// Called with an ID when a declared method's address is null (before Init, or on an",
              "// unknown build): a mod may set it, to log the ID or throw. A call never jumps to",
              "// address 0: when this returns, or is not set, the process stops (std::abort).",
              "inline void (*OnUnavailable)(uint32 id) = nullptr;", "",
              "namespace detail {", "",
              "[[noreturn]] inline void Unavailable(uint32 id) {",
              "    if (OnUnavailable != nullptr) {",
              "        OnUnavailable(id);",
              "    }",
              "    std::abort();",
              "}", "",
              "}  // namespace detail", "",
              "}  // namespace sow", ""]
    return "\n".join(lines)


def write(include_dir: str, builds: Dict[str, Dict[str, str]], known: Dict[str, Dict], banner: str, w) -> int:
    """Write ids.hpp and address.hpp (`w(path, text)`) for every build with IDs whose exe identity is
    known (`known`: sdkgen/builds.py's KNOWN). Returns how many IDs there are."""
    import os
    order = id_order(builds)
    rows = [(n, int(known[n]["pe_timestamp"]), int(known[n]["size_of_image"]), builds[n])
            for n in sorted(builds) if n in known]
    w(os.path.join(include_dir, "sow", "ids.hpp"), ids_hpp(order, banner))
    w(os.path.join(include_dir, "sow", "address.hpp"), address_hpp(order, rows, banner))
    return len(order)
