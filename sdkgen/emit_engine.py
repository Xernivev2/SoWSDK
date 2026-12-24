# SPDX-License-Identifier: MIT
"""include/sow/engine/: the engine's interfaces (roadmap 3.19), from every build's engine.json.

A header for each object the engine's constructor makes, a class for each of its tables. The exe names three of the interfaces
(IEngineInput); the engine itself is `Engine`, this SDK's word for the object that holds the others, and any other class is named by its place:
`EnginePart_018` is what the engine's +0x18 leads to, `EnginePart_048_0F0` the interface at that object's +0xF0, `EngineMade_018_068` what the function
at slot 0x68 of the first makes at each call. A slot is declared as slotproof.py's rules prove it on both builds together (enginedoc.together); one that
gives another of these objects, or makes one, returns its class, or takes a pointer to where it leaves its address.
"""

from __future__ import annotations

import os
import re
from typing import Dict, List, Optional, Sequence, Tuple

from . import enginedoc
from .emit_cpp import MARKERS, UNNAMED
from .guard import checked_output
from .signatures import UNSIGNED, param_names

HEAD = """// The engine's interfaces (roadmap 3.19): the object behind the global the game calls the engine through, and the objects
// its constructor makes. `sow::engine::Engine::Get()` is the way in, after sow::Init and once the game has made it.
//
// A slot's comment has its function's address on each build and how many calls of it the game makes. SOW_UNKNOWN_SLOT marks a function whose
// parameters are not all known: `takes at least` says what is. A class the exe does not name is named by its place: EnginePart_018 is what
// the engine's +0x18 leads to, EnginePart_048_0F0 the interface at that object's +0xF0."""


def agreed(cats: Dict[str, Dict]) -> Optional[Dict[str, Dict]]:
    """{build: its engine.json} where every build has one and they agree; None otherwise."""
    docs = {b: c.get("engine") for b, c in sorted(cats.items())}
    if not docs or not all(d and d["objects"] for d in docs.values()):
        return None
    first, *rest = docs.values()
    return docs if all(not enginedoc.compare(first, d)["differ"] for d in rest) else None


def class_name(table: str, interface: Optional[str]) -> str:
    """Engine+0x18/0x8 -> EnginePart_018_008."""
    if interface:
        return interface
    offs = [int(x, 16) for x in re.findall(r"0x[0-9a-f]+", table)]
    kind = "EngineMade_" if "." in table else "EnginePart_" if table.startswith("Engine+") else "Engine_"
    return kind + "_".join(f"{x:03X}" for x in offs) if offs else "Engine"


def held_by(at: str) -> Tuple[Optional[str], int]:
    """(the object that holds the one at `at`, where), (None, 0) for the engine and for one a function makes."""
    m = re.fullmatch(r"(.+)\+(0x[0-9a-f]+)", at)
    return (m[1], int(m[2], 16)) if m else (None, 0)


def what_it_is(at: str) -> str:
    """An object's place in words: Engine+0x18.0x68 is what a function of the engine's +0x18 makes."""
    if at == "Engine":
        return "The engine: this SDK's word for the object that holds the others"
    m = re.fullmatch(r"(.+)\.(0x[0-9a-f]+)", at)
    if m:
        return f"What the function at slot {m[2]} of {'the engine' if m[1] == 'Engine' else m[1]} makes at each call"
    by, off = held_by(at)
    return f"What {by}'s +{off:#x} leads to" if "." in at else f"What the engine's {at[6:]} leads to"


def _where(by: Dict[str, str], primary: str) -> str:
    """Steam 0x66b18c, GOG 0x...: the primary build's address first."""
    return ", ".join(f"{'GOG' if b.startswith('gog') else b.split('-')[0].capitalize()} {by[b]}" for b in sorted(by, key=lambda b: (b != primary, b)))


def _slot(i: int, s: Dict, at: Dict[str, str], names: Dict[str, str], primary: str, texts: Sequence[str] = ()) -> str:
    """One slot's line. `texts`: the names its function's texts say, no one slot's."""
    types = [t or UNSIGNED.get(w, "uint64") for _x, t, w in s["params"]]
    whole, gives, makes = s["status"] in enginedoc.WHOLE, s.get("gives"), s.get("makes")
    ret = f"{names[gives]}*" if gives in names else f"{names[makes]}*" if makes and "into" not in s else s["ret"]
    if "into" in s:                                     # where that parameter points it leaves the object's address
        types = [f"{names[makes]}**" if x == s["into"] else t for (x, _t, _w), t in zip(s["params"], types)]
    status = ("proven" if ret else "result") if whole else "partial"
    params = ", ".join(f"{t} {n}" for t, n in zip(types, param_names("Unk", types))) if whole else ""
    name = s.get("name") or f"Unk_{i:03X}"
    mark = (MARKERS if s.get("name") else UNNAMED).get(status) if whole else MARKERS["unproven"] if s.get("name") else "SOW_UNKNOWN_SLOT "
    said = [f"slot {i:#x}", _where(at, primary)]
    if s["calls"]:
        said.append(f"{s['calls']} call{'s' if s['calls'] != 1 else ''}")
    if not whole:
        read = [f"{x} ({t or 'type not proven'})" for x, t, _w in s["params"]]
        said.append(("takes at least " + ", ".join(read)) if read else "parameters not known")
    if gives:
        said.append(f"gives {gives}" + ("" if gives in names else ", a place in it"))
    elif makes:
        said.append(f"makes a new {names[makes]}" + (f", and leaves its address where {s['into']} points" if "into" in s else ""))
    elif s["ret"]:
        said.append((f"returns {s['ret']}: " if not whole else "") + s["ret_proof"])
    said += texts
    return f"    {mark}virtual {ret if whole and ret else 'void'} {name}({params});  // " + "; ".join(said)


def unsure_of(doc: Dict) -> Dict[Tuple[str, int], List[str]]:
    """{a slot: what its line says of the names its function's texts say, which are no one slot's}."""
    out: Dict[Tuple[str, int], List[str]] = {}
    for n, slots in doc["unsure"].items():
        for table, _, i in (s.rpartition(" slot ") for s in slots):
            others = [s.replace(table + " slot", "slot") for s in slots if s != f"{table} slot {i}"]
            out.setdefault((table, int(i, 16)), []).append(f"its texts say {n}" + (f", as do those of {', '.join(others)}" if others else ""))
    return out


def _table(name: str, slots: List[Tuple[Dict, Dict[str, str], Sequence[str]]], names: Dict[str, str], primary: str) -> List[str]:
    """The declarations of a table's functions, its destructor in its place."""
    out = []
    for i, (s, at, texts) in enumerate(slots):
        if s.get("destructor"):
            out += ["protected:", f"    virtual ~{name}();  // slot {i:#x}, {_where(at, primary)}: its destructor", "public:"]
        else:
            out.append(_slot(i, s, at, names, primary, texts))
    return out


def _struct(o: Dict, names: Dict[str, str], held: Dict[int, str], lines: Dict[int, List[str]]) -> List[str]:
    """The object's class: the functions of its first table, then its fields: the tables further on and the objects it holds."""
    name, size = names[o["at"]], int(o["size"], 16)
    fields: Dict[int, Tuple[str, str, str]] = {}
    for t in o["tables"]:
        off = int(t["offset"], 16)
        if off:
            fields[off] = ("void* const*", f"m_pTable_{off:03X}", f"{names[enginedoc.table_name(o['at'], off)]}'s table")
    for off, to in sorted(held.items()):
        fields[off] = (f"{names[to]}*", f"m_p{names[to]}", f"the object {to}")
    out = [f"class {name} {{", "public:"]
    if name == "Engine":
        out += ["    // The engine, or null before sow::Init has found the build and the game has made it.",
                "    static Engine* Get() {", "        void* p = Address(ids::Global::Engine);", "        return p == nullptr ? nullptr : *static_cast<Engine**>(p);",
                "    }", ""]
    out += [f"    {name}() = delete;", f"    {name}(const {name}&) = delete;", f"    {name}& operator=(const {name}&) = delete;", "", *lines.get(0, [])]
    for t in o["tables"]:
        off = int(t["offset"], 16)
        if off:
            cls = names[enginedoc.table_name(o["at"], off)]
            out += ["", f"    // Its interface at +{off:#x}.", f"    {cls}* As_{cls}() {{ return reinterpret_cast<{cls}*>(reinterpret_cast<uint8*>(this) + {off:#x}); }}"]
    out.append("")
    at = 8 if 0 in lines else 0
    for off, (t, field, what) in sorted(fields.items()):
        if off > at:
            out.append(f"    uint8 _pad_{at:04X}[{off - at:#x}];")
        out.append(f"    {t} {field};  // +{off:#x}  {what}")
        at = off + 8
    if size > at:
        out.append(f"    uint8 _pad_{at:04X}[{size - at:#x}];")
    out += ["};", f'static_assert(sizeof({name}) == {size:#x}, "{name}: size");']
    out += [f'static_assert(offsetof({name}, {f}) == {off:#x}, "{name}::{f}");' for off, (_t, f, _w) in sorted(fields.items())]
    return out


def names_of(doc: Dict) -> Dict[str, str]:
    """{an object, or a table further on in one: its class's name}."""
    names = {enginedoc.table_name(o["at"], int(t["offset"], 16)): class_name(enginedoc.table_name(o["at"], int(t["offset"], 16)), t["interface"])
             for o in doc["objects"] for t in o["tables"]}
    return {**{o["at"]: class_name(o["at"], None) for o in doc["objects"]}, **names}


def headers(cats: Dict[str, Dict], primary: str, banner: str) -> Dict[str, str]:
    """{a file's name in include/sow/engine/: its text}; none where the builds have no engine they agree on."""
    docs = agreed(cats)
    if docs is None:
        return {}
    doc, others = docs[primary], [d for b, d in docs.items() if b != primary]
    joined = enginedoc.slots_of(doc)
    for d in others:
        theirs = enginedoc.slots_of(d)
        joined = {k: enginedoc.together(s, theirs[k])[0] for k, s in joined.items()}
    where = {b: enginedoc.slots_of(d) for b, d in docs.items()}
    names, unsure = names_of(doc), unsure_of(doc)
    out: Dict[str, str] = {}
    for o in doc["objects"]:
        name = names[o["at"]]
        held = {off: x["at"] for x in doc["objects"] for by, off in [held_by(x["at"])] if by == o["at"]}
        text, lines, uses = [], {}, set()
        for t in o["tables"]:
            off, table = int(t["offset"], 16), enginedoc.table_name(o["at"], int(t["offset"], 16))
            slots = [(joined[table, i], {b: where[b][table, i]["function"] for b in docs}, unsure.get((table, i), ())) for i in range(len(t["slots"]))]
            lines[off] = _table(names[table], slots, names, primary)
            uses |= {names[s[k]] for s, _at, _texts in slots for k in ("gives", "makes") if s.get(k) in names}
            if off:
                text += [f"// The interface at +{off:#x} of {name}: {_functions(len(slots))}, table {_where({b: _of(docs[b], o['at'], t['offset']) for b in docs}, primary)}.",
                         f"class {names[table]} {{", "public:", f"    {names[table]}() = delete;", f"    {names[table]}(const {names[table]}&) = delete;", "", *lines[off], "};", ""]
        what = what_it_is(o["at"])
        makers = {b: next(x for x in d["objects"] if x["at"] == o["at"])["constructor"] for b, d in docs.items()}
        text += [f"// {what}: {int(o['size'], 16):#x} bytes, constructor {_where(makers, primary)}."]
        if 0 in lines:
            text.append(f"// {_functions(sum(n == o['at'] for n, _i in joined))}, table {_where({b: _of(docs[b], o['at'], '0x0') for b in docs}, primary)}.")
        text += _struct(o, names, held, lines)
        known = sorted(uses | {names[x] for x in held.values()})
        head = [banner.rstrip("\n"), "#pragma once", "", '#include "sow/address.hpp"' if o["at"] == "Engine" else '#include "sow/core.hpp"', "",
                *(HEAD.splitlines() if o["at"] == "Engine" else ["// One of the engine's interfaces (roadmap 3.19): sow/engine/Engine.hpp says how they are named."]),
                "namespace sow::engine {", "", *(f"class {n};" for n in known), *([""] if known else [])]
        out[f"{name}.hpp"] = "\n".join([*head, *text, "", "}  // namespace sow::engine", ""])
    out["all.hpp"] = "\n".join([banner.rstrip("\n"), "#pragma once", "", "// Every interface of the engine (roadmap 3.19).",
                                *(f'#include "sow/engine/{n}"' for n in sorted(out)), ""])
    return out


def _functions(n: int) -> str:
    return f"{n} function{'s' if n != 1 else ''}"


def _of(doc: Dict, at: str, offset: str) -> str:
    return next(t["table"] for o in doc["objects"] if o["at"] == at for t in o["tables"] if t["offset"] == offset)


def classes(new: Dict[str, str]) -> int:
    """How many classes the headers declare."""
    return sum(len(re.findall(r"^class \w+ \{$", text, re.M)) for text in new.values())


def write(include_dir: str, new: Dict[str, str], w) -> None:
    """The headers, and none an earlier run wrote of what is no longer there."""
    where = os.path.join(include_dir, "sow", "engine")
    for name in sorted(os.listdir(where)) if os.path.isdir(where) else ():
        if name.endswith(".hpp") and name not in new:
            os.remove(checked_output(os.path.join(where, name)))
    for name, text in new.items():
        w(os.path.join(where, name), text)
