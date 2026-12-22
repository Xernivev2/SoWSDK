# SPDX-License-Identifier: MIT
"""include/sow/saved.hpp: the objects the game saves, as C++ (roadmap 3.16): the Nemesis System's captains, their
factions, pools and events, what they wear, the quests' state.

Each object `saved` reads on every build alike becomes a struct in `sow::saved`, its fields at their offsets under the
names the game saves them by, a list one that a range-for walks, elements that lie in the object a C++ array. An element of
either is a struct `<Name>Entry` of the exact size the game steps by, what a pointer of no object's leads to a `<Name>Data`. An object's size is known only
where a list holds it in place: the others say so, and a mod reaches them by pointer. A record is a `db::Record*`,
with the category the game looks it up in: `Is<T>()` and the getters of sow/db/ read it. Flags are one number, whose bits
`HasFlag` and `SetFlag` read and write by the names of the exe's enum. A function the save code asks of an object is named
with its address in a comment.

The four objects a global leads to have a function each: `sow::saved::GetFactionMgr()`.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Set, Tuple

from .saved import agreed
from .savefile import BOOL, ENUM, FLOAT, INT, RECORD, TEXT, UINT, WORD

ID = "Saved"                            # the kind of the IDs of the globals that lead to them
WHOLE = {1: "uint8", 2: "uint16", 4: "uint32", 8: "uint64"}
LISTS = "list", "row"
LIST = 16                               # bytes a list takes: two pointers, or a pointer and a count with what aligns it
HEAD = r"""
#include <cstddef>
#include <initializer_list>

#include "sow/address.hpp"
#include "sow/db/forward.hpp"
#include "sow/enums.hpp"

// The objects the game saves, by the names its own save code gives them (roadmap 3.16). Every captain of the
// Nemesis System is a FactionMember:
//
//     if (sow::saved::FactionMgr* pMgr = sow::saved::GetFactionMgr()) {
//         for (auto& Pool : pMgr->m_aFactionPool) {
//             for (sow::saved::FactionMember* pMember : Pool.m_FactionPool.m_aFactionMember) {
//                 if (pMember != nullptr) { ... pMember->m_szName, pMember->m_nXPLevel, pMember->m_pTribe ... }
//             }
//         }
//     }
//
// Read them on the game's own thread: it changes the lists while it runs. An object's size is not known unless its
// comment gives it, so reach one by pointer and never copy or allocate it.
namespace sow::detail {

// What a global leads to through these offsets; null where any pointer on the way is.
inline void* Follow(uint32 id, std::initializer_list<uint32> aOffset) noexcept {
    void* p = Address(id);
    p = p != nullptr ? *static_cast<void**>(p) : nullptr;
    for (uint32 nOffset : aOffset) {
        p = p != nullptr ? *reinterpret_cast<void**>(static_cast<uint8*>(p) + nOffset) : nullptr;
    }
    return p;
}

}  // namespace sow::detail

namespace sow::saved {

// A list the game keeps as its first element's address and how many there are.
template <class T>
struct Array {
    T*     m_pFirst;
    uint32 m_nCount;

    T* begin() const noexcept { return m_pFirst; }
    T* end() const noexcept { return m_pFirst + m_nCount; }
    uint32 size() const noexcept { return m_nCount; }
    T& operator[](std::size_t i) const noexcept { return m_pFirst[i]; }
};

// A list the game keeps as the address of its first element and the one past its last.
template <class T>
struct Range {
    T* m_pFirst;
    T* m_pLast;

    T* begin() const noexcept { return m_pFirst; }
    T* end() const noexcept { return m_pLast; }
    std::size_t size() const noexcept { return static_cast<std::size_t>(m_pLast - m_pFirst); }
    T& operator[](std::size_t i) const noexcept { return m_pFirst[i]; }
};
"""


def spelled(name: str) -> str:
    """The game's name without the type letter some begin with: `iLvl` is `Lvl`."""
    return re.sub(r"^[a-z](?=[A-Z])", "", name)


def member(name: Optional[str], prefix: str, at: int) -> str:
    return f"m_{prefix}{spelled(name)}" if name else f"m_{prefix}Unk{at:04X}"


def scalar(r: Dict) -> Tuple[str, str]:
    """(a value's C++ type, its member's prefix)."""
    kind, width = r["kind"], r["width"]
    if kind == RECORD:
        return "db::Record*", "p"
    if kind == TEXT:
        return "const char*", "sz"
    if kind == FLOAT:
        return "float", "f"
    if kind == ENUM:
        return r["enum"], "e"
    whole = WHOLE[width]
    return whole[1:] if kind == INT and r.get("signed") else whole, "b" if kind == BOOL else "n"


def flags_of(f: Dict) -> Optional[str]:
    """What a place of flags is called: as its enum is, without the E in front."""
    return f["enum"][1:] if f["enum"] else None


def flag_functions(f: Dict, called: str) -> List[str]:
    """The two functions that read and write one flag of a place, by its enum's names."""
    e, whole = f["enum"], WHOLE[f["width"]]
    return ["", f"bool HasFlag({e} eFlag) const noexcept {{ return ({called} >> static_cast<int32>(eFlag) & 1) != 0; }}",
            "// The flag alone: whatever else the game does when it sets it is not done.",
            f"void SetFlag({e} eFlag, bool bOn) noexcept {{",
            f"    const {whole} nBit = static_cast<{whole}>({whole}{{1}} << static_cast<int32>(eFlag));",
            f"    {called} = static_cast<{whole}>(bOn ? {called} | nBit : {called} & ~nBit);", "}"]


class Writer:
    """The structs of the objects, one after what it holds in place."""

    def __init__(self, objects: List[Dict], builds: List[str]):
        self.objects, self.builds = {o["name"]: o for o in objects}, builds
        self.sizes: Dict[str, int] = {}                 # an object a list holds in place: how far apart they lie
        self.asserts: List[str] = []
        for o in objects:
            self._sizes(o["fields"])
        self.done: List[str] = []
        self.lines: List[str] = []

    def _sizes(self, fields: List[Dict]) -> None:
        for f in fields:
            of = f["of"] if f["is"] in LISTS else None
            if of and of["is"] == "object":
                self.sizes[of["object"]] = f["stride"]
            self._sizes(of["fields"] if of and of["is"] == "struct" else [of] if of else f.get("to", {}).get("fields", []))

    def held(self, fields: List[Dict]) -> Set[str]:
        """The objects these fields hold in place, those of their lists' elements included: a struct needs them whole."""
        out: Set[str] = set()
        for f in fields:
            if f["is"] == "object":
                out.add(f["object"])
            if f["is"] in LISTS and f["of"]["is"] == "struct":
                out |= self.held(f["of"]["fields"])
            out |= self.held(f.get("to", {}).get("fields", []))
        return out

    def write(self, name: str) -> None:
        if name in self.done:
            return
        for other in sorted(self.held(self.objects[name]["fields"])):
            self.write(other)
        self.done.append(name)
        o, size = self.objects[name], self.sizes.get(name)
        at = "; ".join(f"{_label(b)} {', '.join(o['functions'][b])}" for b in self.builds)
        self.lines += ["", f"// {name}, {f'0x{size:X} bytes' if size else 'its size is not known'}; in the save code of {at}"]
        self.lines += [f"// Its save code gets {a['name']} ({a['kind']}) from the function at "
                       f"{', '.join(f'{_label(b)} {t}' for b, t in a['function'].items())}, given the object" for a in o["asks"]]
        self.lines += self.struct(name, name, o["fields"], size, "")

    def struct(self, name: str, path: str, fields: List[Dict], size: Optional[int], pad: str) -> List[str]:
        """A struct's lines, the structs of its lists' elements and of what its pointers lead to in it."""
        inner: List[str] = []
        body: List[str] = []
        kinds: Dict[str, Tuple[List[Dict], Optional[int]]] = {}
        taken = [member(_called(f), _prefix(f), f["at"]) for f in fields]
        cursor, after = 0, []

        def of_struct(called: Optional[str], at: int, suffix: str, rows: List[Dict], whole: Optional[int]) -> str:
            """The name of a struct inside this one, written once where two are the same."""
            n = f"{spelled(called) if called else f'Unk{at:04X}'}{suffix}"
            if n in kinds and [_bare(x) for x in kinds[n][0]] != [_bare(x) for x in rows]:
                n = f"{n}{at:04X}"
            if n not in kinds:
                kinds[n] = rows, whole
                inner.extend(self.struct(n, f"{path}::{n}", rows, whole, pad + "    "))
            return n

        def typed(f: Dict, at: int, called: Optional[str], stride: Optional[int]) -> str:
            """The C++ type of a value, a pointer or an object."""
            if f["is"] == "value":
                return scalar(f)[0]
            if f["is"] == "object":
                return f["object"]
            if f["is"] == "struct":
                return of_struct(called, at, "Entry", f["fields"], stride)
            to = f["to"]
            return f"{to['object']}*" if "object" in to else "void*" if not to else \
                of_struct(f.get("name") or called, at, "Entry" if stride else "Data", to["fields"], None) + "*"

        for i, f in enumerate(fields):
            at, called = f["at"], member(_called(f), _prefix(f), f["at"])
            if taken.count(called) > 1:
                called += f"{at:04X}"
            if at < cursor:
                raise ValueError(f"{path}: +0x{at:X} lies in the field before it")
            if at > cursor:
                body.append(f"uint8 _pad_{cursor:04X}[0x{at - cursor:X}];")
            room = (fields[i + 1]["at"] if i + 1 < len(fields) else size or at + 1) - at
            if f["is"] == "union":
                each = [(scalar(x), x) for x in f["of"]]
                body += ["union {"] + [f"    {t} {member(x['name'], p, at)};{self.note(x, at)}" for (t, p), x in each] + ["};"]
                called, cursor = member(f["of"][0]["name"], each[0][0][1], at), at + max(x["width"] for _t, x in each)
            elif f["is"] == "flags":
                body.append(f"{WHOLE[f['width']]} {called};{self.flags_note(f, at)}")
                cursor = at + f["width"]
                after += flag_functions(f, called) if f["enum"] else []
            elif f["is"] == "value" and f["kind"] == TEXT and f["width"] == 1:
                body.append(f"char {called}[0x{room:X}];{self.note(f, at)}")
                cursor = at + room
            elif f["is"] == "row":
                body.append(f"{typed(f['of'], at, f.get('name'), f['stride'])} {called}[{f['count']}];{self.note(f, at)}")
                cursor = at + f["stride"] * f["count"]
            elif f["is"] == "list":
                shape = "Array" if f["how"] == "array" else "Range"
                body.append(f"{shape}<{typed(f['of'], at, f.get('name'), f['stride'])}> {called};{self.note(f, at)}")
                cursor = at + LIST
            else:
                last = i + 1 == len(fields) and not size
                body.append(f"{typed(f, at, f.get('name'), None)} {called};{self.note(f, at, 8 if last else room)}")
                cursor = at + (f["width"] if f["is"] == "value" else 8 if f["is"] == "pointer" else self.least(f["object"]))
            self.asserts.append(f'static_assert(offsetof({path}, {called}) == 0x{at:X}, "{path}::{called}");')
        if size is not None:
            if cursor > size:
                raise ValueError(f"{path}: its fields end past its 0x{size:X} bytes")
            if cursor < size:
                body.append(f"uint8 _pad_{cursor:04X}[0x{size - cursor:X}];")
            self.asserts.append(f'static_assert(sizeof({path}) == 0x{size:X}, "{path}");')
        return [f"{pad}struct {name} {{", *inner, *(f"{pad}    {x}" if x else "" for x in body + after), f"{pad}}};"]

    def least(self, name: str) -> int:
        """The bytes an object's struct takes: its own size, or where its last field ends, aligned as its fields are."""
        if name in self.sizes:
            return self.sizes[name]
        last, by = self.objects[name]["fields"][-1], self.aligned(name)
        end = last["at"] + (self.least(last["object"]) if last["is"] == "object" else last["stride"] * last["count"] if last["is"] == "row"
                            else self.wide(last) * (2 if last["is"] == "list" else 1))
        return -(-end // by) * by

    @staticmethod
    def wide(f: Dict) -> int:
        """The bytes of a value, a union's widest, or of a list's pointer."""
        return f["width"] if f["is"] in ("value", "flags") else max(x["width"] for x in f["of"]) if f["is"] == "union" else 8

    def aligned(self, name: str) -> int:
        """What an object's address is a multiple of: what the widest thing in it is."""
        return self._widest(self.objects[name]["fields"])

    def _widest(self, fields: List[Dict]) -> int:
        return max(self.aligned(f["object"]) if f["is"] == "object" else self._widest(f["of"].get("fields") or [f["of"]]) if f["is"] == "row"
                   else self.wide(f) for f in fields)

    def note(self, f: Dict, at: int, room: int = 8) -> str:
        """The comment behind a field: where it lies, what the record is one of, what it is saved as. `room`: the bytes up to
        the next field."""
        said = [f"+0x{at:X}"]
        if f.get("category"):
            said.append(f"a record of {' or '.join(f['category'])}")
        if f.get("is") == "list" and f["of"].get("category"):
            said.append(f"records of {' or '.join(f['of']['category'])}")
        if "where" in f:
            low = f["kind"] in (INT, UINT) and f["width"] < 4 and room > f["width"] and not f.get("signed")     # widened with zeros
            said.append(("saved" if f.get("saved", True) else "loaded") + (f" (its low {8 * f['width']} bits: it may be wider)" if low else "")
                        + (f' as "{f["name"]}"' if spelled(f["name"]) != f["name"] else "")
                        + ", " + ", ".join(f"{_label(b)} {x}" for b, x in zip(self.builds, f["where"])))
        return "  // " + "; ".join(said) if len(said) > 1 else f"  // {said[0]}"


    def flags_note(self, f: Dict, at: int) -> str:
        """The comment behind a place of flags: how many the save file names, those it calls otherwise than the enum, or all
        where no enum has them."""
        where = ", ".join(f"{_label(b)} {x}" for b, x in zip(self.builds, f["bits"][0]["where"]))
        said = f"  // +0x{at:X}; {len(f['bits'])} of its bits are saved one by one, the first {where}"
        if not f["enum"]:
            return said + ": " + ", ".join(f"{b['bit']} {b['name']}" for b in f["bits"])
        others = [f'{b["bit"]} as "{b["name"]}"' for b in f["bits"] if b["other"]]
        return said + f"; {f['enum']} names them" + (f" (saved otherwise: {', '.join(others)})" if others else "")


def _called(f: Dict) -> Optional[str]:
    return flags_of(f) if f["is"] == "flags" else f.get("name")


def _label(build: str) -> str:
    return "GOG" if build.startswith("gog") else build.split("-")[0].capitalize()


def _prefix(f: Dict) -> str:
    return {"list": "a", "row": "a", "pointer": "p", "object": "", "flags": "n"}.get(f["is"]) if f["is"] not in ("value", "union") else \
        scalar(f)[1] if f["is"] == "value" else "u"


def _bare(f):
    """A field without the addresses that show it."""
    if isinstance(f, dict):
        return {k: _bare(v) for k, v in f.items() if k != "where"}
    return [_bare(x) for x in f] if isinstance(f, list) else f


def saved_hpp(docs: Dict[str, Dict], banner: str) -> Tuple[str, int]:
    """(include/sow/saved.hpp, how many objects it has). `docs`: {build: saved.json}, the primary one first."""
    objects, _differ = agreed(docs)
    w = Writer(objects, list(docs))
    for name in sorted(w.objects):
        w.write(name)
    lines = [banner.rstrip("\n"), "#pragma once", HEAD.rstrip("\n"), ""]
    lines += [f"struct {name};" for name in sorted(w.objects)] + w.lines
    lines.append("")
    for o in objects:
        for way in o["ways"][:1]:
            path = ", ".join(f"0x{x:X}" for x in way["path"])
            at = ", ".join(f"{_label(b)} {g}" for b, g in way["global"].items())
            lines += [f"// The game's {o['name']}, null before the game has made it (or sow::Init); the global {at}.",
                      f"inline {o['name']}* Get{o['name']}() noexcept {{",
                      f"    return static_cast<{o['name']}*>(detail::Follow(ids::{ID}::{o['name']}, {{{path}}}));", "}", ""]
    lines += w.asserts + ["", "}  // namespace sow::saved", ""]
    return "\n".join(lines), len(objects)
