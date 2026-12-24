# SPDX-License-Identifier: MIT
"""include/sow/saved.hpp: the objects the game saves, as C++ (roadmap 3.16): the Nemesis System's captains, their
factions, pools and events, what they wear, the quests' state.

Each object `saved` reads on every build alike becomes a struct in `sow::saved`, its fields at their offsets under the
names the game saves them by, a list one that a range-for walks (a `DynArray`, the engine's own, where the code grows it, else a `Range`), elements that
lie in the object a C++ array. An element of
either is a struct `<Name>Entry` of the exact size the game steps by, what a pointer of no object's leads to a `<Name>Data`. An object's size is known only
where a list holds it in place: the others say so, and a mod reaches them by pointer. A record is a `db::Record*`,
with the category the game looks it up in: `Is<T>()` and the getters of sow/db/ read it. What the code that works on an object shows of its other places (savedwork.py)
fills the gaps, a captain's key gets the functions that look one up. Flags are one number, whose bits
`HasFlag` and `SetFlag` read and write by the names of the exe's enum. A function the save code asks of an object is named
with its address in a comment.

The four objects a global leads to have a function each: `sow::saved::GetFactionMgr()`.
"""

from __future__ import annotations

import copy
import re
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple

from . import telemetry
from .emit_cpp import method_call
from .facts import parse_type
from .fields import declare, member_type
from .growing import SIZE as GROWN
from .recordparams import note
from .recordtypes import said as leads_to
from .said import methods_of
from .saved import agreed
from .savedwork import REFERENCE, TARGET
from .savefile import BOOL, ENUM, FLOAT, INT, RECORD, TEXT, UINT, WORD

ID = "Saved"                            # the kind of the IDs of the globals that lead to them
KEY, KEY_FIELDS = (0, 8), ("m_pFactionRecord", "m_nFactionID")          # where a key has the faction's record and the captain's number
WHOLE = {1: "uint8", 2: "uint16", 4: "uint32", 8: "uint64"}
LISTS = "list", "row"
UNTOLD = "how long it may be is not known"     # of a text that no call shows the room of
LIST = 16                               # bytes a list takes: two pointers, or a pointer and a count with what aligns it;
                                        # one the game grows (growing.SIZE) has how many elements there is room for and whether it owns them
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
// Who a character is, and who a captain's boss is, is asked by the key the game itself looks captains up by:
//
//     sow::saved::FactionMember* pMember = sow::saved::GetFactionMember(pNpc);        // null for one the game does not remember
//     sow::saved::FactionMember* pBoss = sow::saved::GetBoss(pMember);
//
// A member that no save code names is called after its offset (`m_pUnk0048`), and its comment says what the code that works
// on the object does with it. So are lists: a captain's traits, and the captains that guard one, by their keys:
//
//     for (sow::db::Faction_Trait* pTrait : pMember->m_aUnk0198) { ... }
//     for (const sow::saved::FactionMemberKey& Key : pMember->m_aUnk02E8) { ... sow::saved::GetFactionMember(Key) ... }
//
// A pointer to a record has the record's type: include that type's header (sow/db/Faction.hpp
// for a db::Faction_Tribe) to read it.
//
// The functions a comment names by their addresses may return null where they return a text or a pointer: an object need not have one.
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
        return f"db::{r['record']['struct'] if 'record' in r else 'Record'}*", "p"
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


def rows_of(key: str, fields: List[Dict]) -> List[Dict]:
    """The arrays in place among an object's fields, or a list's elements', as savedwork.json has those the code indexes."""
    out = [{"at": f"{key}+0x{f['at']:x}", "count": f["count"], "stride": f["stride"]} for f in fields if f["is"] == "row"]
    return out + [r for f in fields if f["is"] == "list" for r in rows_of(f"{key}[0x{f['at']:x}]", f["of"].get("fields", ()))]


def by_element(work: Dict, named: Sequence[Dict] = ()) -> Dict:
    """savedwork.proven's with what lies in an array in place filed under its element: `Mgr{0x50}+0x8`, as a list's is under `Mgr[0x50]`.
    `named`: rows_of the objects, arrays that the save code names."""
    out, every = dict(work), [*work.get("arrays", ()), *named]
    arrays = [r["at"] for r in every]
    for i in sorted(range(len(every)), key=lambda i: -every[i]["count"] * every[i]["stride"]):      # one in an element of another after it
        r = every[i]
        base, _plus, start = arrays[i].rpartition("+")
        start = int(start, 16)

        def moved(key: str, off: int) -> Tuple[str, int]:
            if key == base and start <= off < start + r["stride"]:
                return f"{base}{{0x{start:x}}}", off - start
            m = re.match(r"\[0x([0-9a-f]+)\]", key[len(base):]) if key.startswith(base) else None
            if m and start <= int(m.group(1), 16) < start + r["stride"]:
                return f"{base}{{0x{start:x}}}[0x{int(m.group(1), 16) - start:x}]{key[len(base) + m.end():]}", off
            return key, off

        def place(at: str) -> str:
            key, _plus, off = at.rpartition("+")
            key, off = moved(key, int(off, 16))
            return f"{key}+0x{off:x}"
        arrays = [at if j == i else place(at) for j, at in enumerate(arrays)]
        for kind in ("links", "behind", "lists", "grown", "rooms", "references", "heads"):
            out[kind] = [{**x, "at": place(x["at"])} for x in out.get(kind, ())]
        held = [moved(k["in"], int(k["at"], 16)) if k["is"] == "object" else None for k in out["keys"]]
        out["keys"] = [{**k, "in": to[0], "at": f"0x{to[1]:x}"} if to is not None else k for k, to in zip(out["keys"], held)]
        rows: Dict[str, Dict[int, Dict]] = {}
        for key, by in out["rows"].items():
            for off, row in by.items():
                k, o = moved(key, off)
                rows.setdefault(k, {})[o] = row
        out["rows"], out["records"] = rows, {moved(*k): v for k, v in out["records"].items()}
    out["arrays"] = [{**r, "at": at} for r, at in zip(work.get("arrays", ()), arrays)]
    return out


class Writer:
    """The structs of the objects, one after what it holds in place."""

    def __init__(self, objects: List[Dict], builds: List[str], work: Optional[Dict] = None, named: Optional[Dict[str, Dict]] = None, typed: Callable[[Dict], Dict] = dict):
        """`work`: savedwork.proven's, what the code that works on the objects shows of their other places; `named`: said.together's, the functions the
        exe's texts name; `typed`: a method with its records' types (recordparams.Records.method)."""
        self.objects, self.builds, self.named, self.typed = {o["name"]: copy.deepcopy(o) for o in objects}, builds, named or {}, typed
        self.work = by_element(work or {"rows": {}, "records": {}, "links": [], "behind": [], "keys": [], "lookup": None},
                               [r for o in objects for r in rows_of(o["name"], o["fields"])])
        self.links = {r["at"]: r for r in self.work["links"]}
        self.behind = {r["at"]: r for r in self.work["behind"]}
        self.lists = {r["at"]: r for r in self.work.get("lists", ())}
        self.grown = {r["at"] for r in self.work.get("grown", ())}
        self.arrays = {r["at"]: r for r in self.work.get("arrays", ())}
        self.freed = {r["at"]: r for r in self.work.get("sizes", ())}
        self.rooms = {r["at"]: r["size"] for r in self.work.get("rooms", ())}
        self.refs, self.heads = ({r["at"]: r for r in self.work.get(kind, ())} for kind in ("references", "heads"))
        self.keys = [r for r in self.work["keys"] if r["is"] == "object"]
        self.called: Dict[Tuple[str, int], str] = {}    # {(a struct, an offset): the member there}
        self.structs: Dict[Tuple[str, int], str] = {}   # {(a struct, a list's offset): its elements'}
        self.sizes: Dict[str, int] = {}                 # an object a list holds in place: how far apart they lie
        self.asserts: List[str] = []
        for o in objects:
            self._sizes(o["fields"])
        for name, r in self.freed.items():
            if self.sizes.setdefault(name, r["size"]) != r["size"]:
                raise ValueError(f"{name}: a list's elements are 0x{self.sizes[name]:X} bytes apart, and it is freed as 0x{r['size']:X}")
        self.done: List[str] = []
        self.lines: List[str] = []
        self._whole: Set[str] = set()
        for name in sorted(self.objects):
            self._complete(name)

    # -- the places that have no name ------------------------------------------------------------------------------
    def _complete(self, name: str) -> None:
        """Give an object the fields its workers show in the gaps, after those of what it holds in place."""
        if name not in self._whole:
            self._whole.add(name)
            for other in sorted(self.held(self.objects[name]["fields"])):
                self._complete(other)
            self.objects[name]["fields"] = self._with_used(self.objects[name]["fields"], name)

    def _with_used(self, rows: List[Dict], key: str) -> List[Dict]:
        """A struct's fields and those the code uses besides; `key`: what savedwork.json files its places under."""
        for f in rows:
            if _in_place(f):
                f["room"] = self.rooms.get(f"{key}+0x{f['at']:x}")
            if f["is"] == "list":
                f["grown"] = f"{key}+0x{f['at']:x}" in self.grown
            of = f["of"] if f["is"] in LISTS else f
            inside = f"{key}{{0x{f['at']:x}}}" if f["is"] == "row" else f"{key}[0x{f['at']:x}]"
            for r in [f, of] if of is not f else [f]:
                record = self.work["records"].get((key, f["at"]) if r is f else (inside, 0))
                if r["is"] == "value" and r["kind"] == RECORD and record is not None and record["type"]:
                    r["record"] = record
            if of is not f and of["is"] == "struct":
                of["fields"] = self._with_used(of["fields"], inside)
            elif of["is"] == "pointer" and "fields" in of["to"]:
                of["to"]["fields"] = self._with_used(of["to"]["fields"], inside + ("[0x0]" if of is not f else ""))
        for more in (self._arrayed, self._walked, self._referred):
            rows = sorted(rows + more(key, rows), key=lambda f: f["at"])
        used = self.work["rows"].get(key, {})
        pairs = {int(k["at"], 16): k for k in self.keys if k["in"] == key}
        find = self.work["lookup"]
        keyed = {at + find[part]: (part, at, k) for at, k in pairs.items() for part in ("record", "number")}
        taken = self._taken(rows)
        names = {member(_called(f), _prefix(f), f["at"]) for f in rows}
        more = []
        for at in sorted(set(used) | set(keyed)):
            if not any(lo <= at < hi for lo, hi in taken):
                more.append(self._used(key, at, used.get(at), names | {f["called"] for f in more}, rows, keyed.get(at)))
                if more[-1]["type"] == "char":          # what is read of its letters is no field
                    taken.append((at, at + more[-1]["width"]))
        every = sorted(rows + more, key=lambda f: f["at"])
        return every

    def _taken(self, rows: List[Dict]) -> List[Tuple[int, int]]:
        return [(f["at"], f["at"] + self._covers(f, rows[i + 1]["at"] if i + 1 < len(rows) else None)) for i, f in enumerate(rows)]

    def _arrayed(self, key: str, rows: List[Dict]) -> List[Dict]:
        """The arrays in place of a struct that the code indexes, where no field lies yet."""
        taken, out = self._taken(rows), []
        for place, r in self.arrays.items():
            within, _plus, at = place.rpartition("+")
            at = int(at, 16)
            if within == key and not any(lo < at + r["count"] * r["stride"] and at < hi for lo, hi in taken):
                out.append({"at": at, "is": "row", "name": None, "count": r["count"], "stride": r["stride"],
                            "of": self._element(f"{key}{{0x{at:x}}}", r["stride"]), "found": self._where(r["by"])})
        return out

    def _walked(self, key: str, rows: List[Dict]) -> List[Dict]:
        """The lists the code walks in a struct whose places no named field has."""
        taken, out = self._taken(rows), []
        for place, r in self.lists.items():
            within, _plus, at = place.rpartition("+")
            at = int(at, 16)
            f = {"at": at, "is": "list", "how": r["how"], "grown": place in self.grown, "stride": r["stride"], "found": self._where(r["by"])}
            if within == key and r["end"] == LIST // 2 and not any(lo < at + _long(f) and at < hi for lo, hi in taken):
                out.append({**f, "of": self._element(f"{key}[0x{at:x}]", r["stride"])})
        return out

    def _referred(self, key: str, rows: List[Dict]) -> List[Dict]:
        """The references and the places in linked lists of a struct, where no field lies yet."""
        out: List[Dict] = []
        for shown, size in ((self.refs, REFERENCE), (self.heads, LIST)):
            taken = self._taken(rows) + [(f["at"], f["at"] + f["width"]) for f in out]
            for place, r in shown.items():
                within, _plus, at = place.rpartition("+")
                at = int(at, 16)
                if within != key or any(lo < at + size and at < hi for lo, hi in taken):
                    continue
                where = f"as shown at {self._where(r['by'])}"
                if shown is self.heads:
                    out.append({"at": at, "is": "used", "called": f"m_Unk{at:04X}", "type": "Link", "count": None, "width": size, "align": 8,
                                "why": f"a place in a linked list, {where}"})
                    continue
                to = self._target(place)
                alone = to in self.objects and sum(self._target(p) == to for p in self.refs if p.rpartition("+")[0] == key) == 1
                called = f"m_ref{to}" if alone else f"m_refUnk{at:04X}"
                out.append({"at": at, "is": "used", "called": called, "type": f"Reference<{to or 'void'}>", "count": None, "width": size, "align": 8,
                            "target": to, "why": f"a reference to {_a(to) if to else 'an object'}, {'as those of its type in the classes are; ' if r.get('alike') else ''}{where}"})
        return out

    def _target(self, place: str) -> Optional[str]:
        """What a reference leads to."""
        key, _plus, at = place.rpartition("+")
        target = f"{key}+0x{int(at, 16) + TARGET:x}"
        return self.links[target]["to"] if target in self.links else self.behind[target]["is"] if target in self.behind else self.refs[place].get("to")

    def _element(self, key: str, stride: int) -> Dict:
        """What a list the code walks has as an element: a key, the one value that fills it, or a struct."""
        find = self.work["lookup"]
        if stride == LIST and find is not None and (find["record"], find["number"]) == KEY and any(k["in"] == key and not int(k["at"], 16) for k in self.keys):
            return {"is": "key"}
        rows = self._with_used([], key)
        if not rows and stride in WHOLE:
            return {"is": "used", "type": WHOLE[stride], "width": stride, "align": stride, "why": "nothing shows its kind"}
        whole = len(rows) == 1 and not rows[0]["at"] and rows[0]["is"] == "used" and rows[0]["width"] == stride and not rows[0]["count"]
        return rows[0] if whole else {"is": "struct", "fields": rows}

    def _covers(self, f: Dict, after: Optional[int]) -> int:
        """The bytes from a field's start that are its own; a text's, where its room is not known, may reach up to the next field with a name."""
        if _in_place(f) and f.get("room") is None:
            return after - f["at"] if after is not None else 1
        return self.least(f["object"]) if f["is"] == "object" else f["stride"] * f["count"] if f["is"] == "row" else \
            _long(f) if f["is"] == "list" else self.wide(f)

    def _used(self, key: str, at: int, row: Optional[Dict], names: Set[str], rows: List[Dict], keyed: Optional[Tuple]) -> Dict:
        """The field at a place no save code names: {"at", "is": "used", "called", "type", "count", "width", "align", "why"}."""
        place, own = f"{key}+0x{at:x}", re.split(r"[\[{]", key)[0]
        if keyed is not None:
            part, start, k = keyed
            other = start + self.work["lookup"]["number" if part == "record" else "record"]
            stem = next((f["name"][:-2] for f in rows if f["at"] == other and f.get("name", "").endswith("ID")), None) if part == "record" else None
            called = f"m_p{stem if stem != 'Faction' else ''}FactionRecord" if stem else f"m_{'p' if part == 'record' else 'n'}Unk{at:04X}"
            what = "faction" if part == "record" else "number in its faction's pool"
            why = f"a captain's {what}: with +0x{other:X} a key the game finds one by, {self._where(k['by'])}"
            return {"at": at, "is": "used", "called": called, "type": f"db::{self._faction_type()}*" if part == "record" else "uint32", "count": None,
                    "width": 8 if part == "record" else 4, "align": 8 if part == "record" else 4, "why": why}
        if place in self.links or place in self.behind:
            shown = self.links.get(place) or self.behind[place]
            to = shown["to"] if "to" in shown else shown["is"]
            called = f"m_p{to}"
            if "is" in shown or to == own or called in names or sum(r["to"] == to and r["at"].startswith(key + "+") for r in self.links.values()) > 1:
                called = f"m_pUnk{at:04X}"
            by = {b: x if isinstance(x, str) else x[0][1] for b, x in shown["by"].items()}
            return {"at": at, "is": "used", "called": called, "type": f"{to}*", "count": None, "width": 8, "align": 8,
                    "why": f"it leads to {_a(to)}, as shown at {self._where(by)}"}
        typ, called, why = declare(at, row, names)
        told = row.get("told")
        got = telemetry.member(row, told, member_type(row)[0]) if told and called.endswith(f"Unk{at:04X}") else None
        if got is not None and got[1] not in names:
            typ, called = got[0] if typ == member_type(row)[0] else typ, got[1]
            why = f"the game's reports call it {told['said']}, {self._where(told['by'])}; {why}"
            if typ == "char":
                n = self.rooms.get(place)
                return {"at": at, "is": "used", "called": called, "type": typ, "count": f"0x{n or 1:X}", "width": n or 1, "align": 1,
                        "why": why if n else f"{UNTOLD}; {why}"}
        cpp, count, size, align, _to = parse_type(typ, ())
        return {"at": at, "is": "used", "called": called, "type": cpp, "count": count, "width": size, "align": align, "why": why}

    def _where(self, by: Dict[str, str]) -> str:
        return ", ".join(f"{_label(b)} {by[b]}" for b in self.builds if b in by)

    def _faction_type(self) -> str:
        return _record_of(self.objects, self.work)

    # -- the structs -------------------------------------------------------------------------------------------------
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
        bytes_ = f"0x{size:X} bytes" + (f" (freed at {self._where(self.freed[name]['by'])})" if name in self.freed else "") if size else "its size is not known"
        self.lines += ["", f"// {name}, {bytes_}; in the save code of {at}"]
        self.lines += [f"// Its save code gets {a['name']} ({a['kind']}) from the function at "
                       f"{', '.join(f'{_label(b)} {t}' for b, t in a['function'].items())}, given the object" for a in o["asks"]]
        told = {r["told"]["name"] for r in self.work.get("rows", {}).get(name, {}).values() if r.get("told")}
        self.lines += [f"// The game's reports get {_asked(a)} ({a['kind']}) from the function at {self._where(a['function'])}, {_handed(a)}"
                       + ("; the member of that name may hold another value" if a["name"] in told else "")
                       for a in self.work.get("answers", ()) if a["in"] == name]
        struct, methods = self.struct(name, name, o["fields"], size, ""), [self.typed(f) for f in methods_of(self.named, name)]
        calls = ["", "    // Functions that name themselves in the exe's own texts (roadmap 3.20); call sow::Init first."] if methods else []
        for f in methods:
            calls += [f"    // {self._where(f['at'])}{note(f)}", *(f"    {x}" for x in method_call(name, f))]
        self.lines += [*struct[:-1], *calls, struct[-1]]

    def struct(self, name: str, path: str, fields: List[Dict], size: Optional[int], pad: str) -> List[str]:
        """A struct's lines, the structs of its lists' elements and of what its pointers lead to in it."""
        inner: List[str] = []
        body: List[str] = []
        kinds: Dict[str, Tuple[List[Dict], Optional[int]]] = {}
        taken = [f["called"] if f["is"] == "used" else member(_called(f), _prefix(f), f["at"]) for f in fields]
        cursor, after = 0, []

        def of_struct(called: Optional[str], at: int, suffix: str, rows: List[Dict], whole: Optional[int]) -> str:
            """The name of a struct inside this one, written once where two are the same."""
            n = f"{spelled(called) if called else f'Unk{at:04X}'}{suffix}"
            if n in kinds and [_bare(x) for x in kinds[n][0]] != [_bare(x) for x in rows]:
                n = f"{n}{at:04X}"
            self.structs[path, at] = f"{path}::{n}"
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
            if f["is"] == "used":
                return f["type"]
            if f["is"] == "key":
                return f"{self.work['lookup']['to']}Key"
            to = f["to"]
            return f"{to['object']}*" if "object" in to else "void*" if not to else \
                of_struct(f.get("name") or called, at, "Entry" if stride else "Data", to["fields"], None) + "*"

        for i, f in enumerate(fields):
            at, called = f["at"], taken[i]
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
            elif f["is"] == "used":
                body.append(f"{f['type']} {called}{f'[{f_count}]' if (f_count := f['count']) else ''};  // +0x{at:X}; {f['why']}")
                cursor = at + f["width"]
            elif f["is"] == "flags":
                body.append(f"{WHOLE[f['width']]} {called};{self.flags_note(f, at)}")
                cursor = at + f["width"]
                after += flag_functions(f, called) if f["enum"] else []
            elif _in_place(f):
                body.append(f"char {called}[0x{self.wide(f):X}];{self.note(f, at)}{'' if f.get('room') else f'; {UNTOLD}'}")
                cursor = at + self.wide(f)
            elif f["is"] == "row":
                body.append(f"{typed(f['of'], at, f.get('name'), f['stride'])} {called}[{f['count']}];{self.note(f, at)}")
                cursor = at + f["stride"] * f["count"]
            elif f["is"] == "list":
                shape = "DynArray" if f["grown"] else "Array" if f["how"] == "array" else "Range"
                body.append(f"{shape}<{typed(f['of'], at, f.get('name'), f['stride'])}> {called};{self.note(f, at)}")
                cursor = at + _long(f)
            else:
                last = i + 1 == len(fields) and not size
                body.append(f"{typed(f, at, f.get('name'), None)} {called};{self.note(f, at, 8 if last else room)}")
                cursor = at + (f["width"] if f["is"] == "value" else 8 if f["is"] == "pointer" else self.least(f["object"]))
            self.called[path, at] = called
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
                            else _long(last) if last["is"] == "list" else self.wide(last))
        return -(-end // by) * by

    @staticmethod
    def wide(f: Dict) -> int:
        """The bytes of a value, a union's widest, or of a list's pointer."""
        return f.get("room") or f["width"] if f["is"] in ("value", "flags", "used") else max(x["width"] for x in f["of"]) if f["is"] == "union" else 8

    def aligned(self, name: str) -> int:
        """What an object's address is a multiple of: what the widest thing in it is."""
        return self._widest(self.objects[name]["fields"])

    def _widest(self, fields: List[Dict]) -> int:
        return max(self.aligned(f["object"]) if f["is"] == "object" else f["align"] if f["is"] == "used" else self._widest(f["of"].get("fields") or [f["of"]]) if f["is"] == "row"
                   else self.wide(f) for f in fields)

    def note(self, f: Dict, at: int, room: int = 8) -> str:
        """The comment behind a field: where it lies, what the record is one of, what it is saved as. `room`: the bytes up to
        the next field."""
        said = [f"+0x{at:X}"]
        if f.get("category"):
            said.append(f"looked up in {' or '.join(f['category'])} as it is loaded")
        if f.get("is") == "list" and f["of"].get("category"):
            said.append(f"looked up in {' or '.join(f['of']['category'])} as they are loaded")
        if "record" in f or f.get("is") == "list" and "record" in f["of"]:
            said.append(leads_to(f["record"] if "record" in f else f["of"]["record"]))
        if "found" in f:
            what = f"{f['count']} of them: the code has them indexed or built, as at" if f["is"] == "row" else "a list the code uses,"
            said.append(f"{'captains by their keys: ' if f['of']['is'] == 'key' else ''}{what} {f['found']}"
                        + (f"; each: {f['of']['why']}" if f["of"].get("why") else ""))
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


    # -- a captain by its key -------------------------------------------------------------------------------------------
    def key(self) -> List[str]:
        """The struct of a key, as the lists of them hold it."""
        find = self.work["lookup"]
        if find is None or (find["record"], find["number"]) != KEY:
            return []
        name = f"{find['to']}Key"
        self.asserts += [f'static_assert(offsetof({name}, {m}) == 0x{at:X}, "{name}::{m}");' for m, at in zip(KEY_FIELDS, KEY)]
        self.asserts.append(f'static_assert(sizeof({name}) == 0x{LIST:X}, "{name}");')
        return ["", f"// What the game finds a {find['to']} by: Get{find['to']}(Key), null where it is no one's.", f"struct {name} {{",
                f"    db::{self._faction_type()}* {KEY_FIELDS[0]};  // +0x{KEY[0]:X}",
                f"    uint32 {KEY_FIELDS[1]};  // +0x{KEY[1]:X}; its number in the faction's pool; 0xFFFFFFFF says none", "};"]

    def lookup(self) -> List[str]:
        """The functions that find a captain by its key, as the game's own does: by the faction's record and the captain's number, and by each
        place that holds the two."""
        find = self.work["lookup"]
        if find is None:
            return []
        of, to, (first, inside, second, _last) = find["of"], find["to"], find["path"]
        entry = self.structs[of, first]
        rows = next(f["of"]["fields"] for f in self.objects[of]["fields"] if f["at"] == first)
        record = next(f["at"] for f in rows if f["is"] == "value" and f["kind"] == RECORD)
        held = next(f for f in rows if f["is"] == "object" and f["at"] <= inside < f["at"] + self.least(f["object"]))
        pool = next(f for f in self.objects[held["object"]]["fields"] if f["is"] == "used" and f["at"] <= inside - held["at"] < f["at"] + f["width"])
        kind, way = (f"{pool['target']}*", f"{pool['called']}.m_pTarget") if pool.get("target") else (pool["type"], pool["called"])
        lines = [f"// The {to} of a faction by its number there, as the game's own lookup finds it ({self._where(find['function'])}). The number is",
                 "// that in the faction's pool, which several factions may share. Null for a number no one has (0xFFFFFFFF says none), and for a",
                 "// record that is no faction the game keeps a list of (handed one of another category, the game's own stops the game).",
                 f"inline {to}* Get{to}(const db::Record* pFaction, uint32 nFactionID) noexcept {{",
                 f"    const {of}* pMgr = Get{of}();",
                 "    if (pMgr == nullptr || pFaction == nullptr) {", "        return nullptr;", "    }",
                 f"    for (const {entry}& Entry : pMgr->{self.called[of, first]}) {{",
                 f"        if (static_cast<const void*>(Entry.{self.called[entry, record]}) == pFaction) {{",
                 f"            const {kind} pPool = Entry.{self.called[entry, held['at']]}.{way};",
                 f"            return pPool != nullptr && nFactionID < pPool->{self.called[kind[:-1], second]}.size() ? "
                 f"pPool->{self.called[kind[:-1], second]}[nFactionID] : nullptr;",
                 "        }", "    }", "    return nullptr;", "}", "",
                 *([f"inline {to}* Get{to}(const {to}Key& Key) noexcept {{",
                    f"    return Get{to}(reinterpret_cast<const db::Record*>(Key.{KEY_FIELDS[0]}), Key.{KEY_FIELDS[1]});", "}", ""]
                   if (find["record"], find["number"]) == KEY else []),
                 "}  // namespace sow::saved", "", "namespace sow::detail {", "",
                 "// The one whose key, the faction's record and the number, lies at an offset of an object.",
                 f"inline saved::{to}* ByKey(const void* pObject, uint32 nAt) noexcept {{",
                 "    if (pObject == nullptr) {", "        return nullptr;", "    }",
                 "    const auto* p = static_cast<const uint8*>(pObject) + nAt;",
                 f"    return saved::Get{to}(*reinterpret_cast<const db::Record* const*>(p + 0x{find['record']:X}), "
                 f"*reinterpret_cast<const uint32*>(p + 0x{find['number']:X}));", "}", "", "}  // namespace sow::detail", "", "namespace sow::saved {"]
        for k in self.work["keys"]:
            at, stem = int(k["at"], 16), to
            if k["is"] == "object":
                number = next((f.get("name") for f in self.objects.get(k["in"], {"fields": []})["fields"] if f["at"] == at + find["number"]), None)
                if not number or not number.endswith("ID"):     # what the save code calls it says which captain it is
                    continue
                stem = stem if number == "FactionID" else number[:-2]
            lines += ["", f"// The {to} whose key {_a(k['in'])} holds at +0x{at:X} ({self._where(k['by'])}); null where it names none.",
                      f"inline {to}* Get{stem}(const {k['in']}* p) noexcept {{ return detail::ByKey(p, 0x{at:X}); }}"]
        return lines + [""]

    def classes(self) -> List[str]:
        """The engine's classes that the header names."""
        out = {r["is"] for r in self.behind.values()} | {k["in"] for k in self.work["keys"] if k["is"] == "class"}
        return sorted(out | {r["to"] for r in self.refs.values() if "to" in r and r["to"] not in self.objects})


def _in_place(f: Dict) -> bool:
    """A text that lies in the object itself."""
    return f["is"] == "value" and f["kind"] == TEXT and f["width"] == 1


def _long(f: Dict) -> int:
    """The bytes a list takes."""
    return GROWN if f["grown"] else LIST


def _a(name: str) -> str:
    return f"{'an' if name[0] in 'AEIOU' else 'a'} {name}"


def _called(f: Dict) -> Optional[str]:
    return flags_of(f) if f["is"] == "flags" else f.get("name")


def _others(a: Dict) -> List[str]:
    """The parameters that what a function answers rests on beside the object, where the reports hand it something not known."""
    return [r for r in a["reads"] if r not in dict(a["beside"]) and (r != "rdx" or a["given"] is None)]


def _asked(a: Dict) -> str:
    """Whose value a function answers: the object's, or one of what else it is handed names."""
    return f"the {a['name']} of what {' and '.join(_others(a))} {'name' if _others(a)[1:] else 'names'}" if _others(a) else f"its {a['name']}"


def _handed(a: Dict) -> str:
    """What a function that answers for an object is given: the object, what the reports hand it second, and the constants after that."""
    given = a["given"]
    more = ([] if given is None else [f"what {given} holds in rdx" if isinstance(given, str) else f"{given} in rdx"]) + [f"{n} in {r}" for r, n in sorted(dict(a["beside"]).items())]
    what = "" if a["bit"] is None else f": bit {a['bit'][1]} of +0x{a['bit'][0]:X}"
    return f"given the object{''.join(f', {x}' for x in more)}{' and that' if _others(a) else ''}{what}"


def _label(build: str) -> str:
    return "GOG" if build.startswith("gog") else build.split("-")[0].capitalize()


def _prefix(f: Dict) -> str:
    return {"list": "a", "row": "a", "pointer": "p", "object": "", "flags": "n"}.get(f["is"]) if f["is"] not in ("value", "union") else \
        scalar(f)[1] if f["is"] == "value" else "u"


def _bare(f):
    """A field without the addresses that show it."""
    if isinstance(f, dict):
        return {k: v["struct"] if k == "record" else _bare(v) for k, v in f.items() if k not in ("where", "why", "found")}
    return [_bare(x) for x in f] if isinstance(f, list) else f


def _record_of(objects: Dict[str, Dict], work: Dict) -> str:
    """The struct of a faction's record: that of the records the lookup compares a key's with."""
    find = work["lookup"]
    factions = next(f for f in objects[find["of"]]["fields"] if f["at"] == find["path"][0])
    at = next(f["at"] for f in factions["of"]["fields"] if f["is"] == "value" and f["kind"] == RECORD)
    record = work["records"].get((f"{find['of']}[0x{factions['at']:x}]", at))
    return record["struct"] if record is not None else "Record"


def faction_type(docs: Dict[str, Dict], work: Dict) -> str:
    """The struct of a faction's record, of saved_hpp's arguments."""
    return _record_of({o["name"]: o for o in agreed(docs)[0]}, work)


def saved_hpp(docs: Dict[str, Dict], banner: str, work: Optional[Dict] = None, named: Optional[Dict[str, Dict]] = None,
              typed: Callable[[Dict], Dict] = dict) -> Tuple[str, int]:
    """(include/sow/saved.hpp, how many objects it has). `docs`: {build: saved.json}, the primary one first; `work`: savedwork.proven's; `named`:
    said.together's; `typed`: Writer's."""
    objects, _differ = agreed(docs)
    w = Writer(objects, list(docs), work, named, typed)
    for name in sorted(w.objects):
        w.write(name)
    classes = ["namespace sow {", "", *(f"class {c};" for c in w.classes()), "", "}  // namespace sow", "", ""] if w.classes() else []
    lines = [banner.rstrip("\n"), "#pragma once", HEAD.rstrip("\n").replace("namespace sow::saved {", "\n".join(classes) + "namespace sow::saved {"), ""]
    lines += [f"struct {name};" for name in sorted(w.objects)] + w.key() + w.lines
    lines.append("")
    for o in objects:
        for way in o["ways"][:1]:
            path = ", ".join(f"0x{x:X}" for x in way["path"])
            at = ", ".join(f"{_label(b)} {g}" for b, g in way["global"].items())
            lines += [f"// The game's {o['name']}, null before the game has made it (or sow::Init); the global {at}.",
                      f"inline {o['name']}* Get{o['name']}() noexcept {{",
                      f"    return static_cast<{o['name']}*>(detail::Follow(ids::{ID}::{o['name']}, {{{path}}}));", "}", ""]
    lines += w.lookup() + w.asserts + ["", "}  // namespace sow::saved", ""]
    return "\n".join(lines), len(objects)
