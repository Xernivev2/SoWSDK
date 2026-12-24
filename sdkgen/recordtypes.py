# SPDX-License-Identifier: MIT
"""Which type of record a pointer leads to (roadmap 3.15, step 3): `m_pConfig` becomes a `db::HUD_ConfigData*`, through whose
functions a mod reads the record.

The game holds a record by an address that says no type. Two things in its code do:

- READ: the value a field holds is handed to a getter (getters.py). Each getter reads the records of one type (or
  of one that derives from it): fields.json says `record Combat.Hit/Hit` of the place.
- FILLED: a setting is stored there (`set Path.Setting`) that declares which type of record it leads to, and nothing else
  is, over any of its bytes: another store (`set`, or a setting that declares none, or a copy of several fields at once) may
  put a record of any type there.

A third says that it leads to one, of no type: the game's own SEARCH for a setting in a record (propnames.py's `lookup`)
reads the settings' count, the byte a record begins with, of what the pointer leads to.

A pointer's TYPE is the lowest of all the types shown, both builds' together, where they lie on one line of parents and
each build shows one: a type holds its parent's settings, so the functions of the lowest are all of those the game calls.
Types on several lines are those of a place that holds a record of one now and of another later: it has the lowest type they
all derive from, or none (`db::Record*`). The pointers at one offset of objects of one class have one type (pointed.py), so
what is shown of one is shown of all. A pointer to an object of a class, or one an accessor names a field behind, is refused.

A record that has no such setting returns the setting's default, so a struct that is lower than a record's own type
reads it safely.
CONTROLS (tests): where a place is both read and filled, the two agree; no object behind a pointer so typed is used past a
record's 0x28 bytes, or otherwise than a record is laid out.
"""

from __future__ import annotations

import collections
import re
from typing import Dict, Iterable, List, Optional, Set, Tuple

from . import emit_db
from .database import RECORD
from .objwalk import SET

READ_AS = "record"                      # the use `record Combat.Hit/Hit`: handed to a getter of that type
ANY = "Record"                          # the struct of a record of no known type
At = Tuple[str, int]                    # (a class, or an object behind a pointer, and an offset)


class Types:
    """The record types, by `path/name`: each one's struct and line of parents, and the one a path names."""

    def __init__(self, types: List[Dict]):
        plan = emit_db.plan(types)
        self.struct = {emit_db.key(t.row): t.cpp for t in plan}
        self.parent = {emit_db.key(t.row): t.row["parent"] for t in plan}
        keys = {t.cpp: emit_db.key(t.row) for t in plan}
        self.of_path = {p: keys[cpp] for p, cpp in emit_db.link_names(plan).items()}

    def line(self, k: str) -> List[str]:
        return [k] + (self.line(self.parent[k]) if self.parent[k] else [])

    def lowest(self, keys: Iterable[str]) -> Optional[str]:
        """The type below all the others, None where they do not lie on one line."""
        low = max(sorted(keys), key=lambda k: len(self.line(k)), default=None)
        return low if low is not None and set(keys) <= set(self.line(low)) else None

    def shared(self, keys: Iterable[str]) -> Optional[str]:
        """The lowest type that each is or derives from, None where there is none."""
        lines = [self.line(k) for k in sorted(keys)]
        return next((k for k in lines[0] if all(k in line for line in lines)), None)


def shown(uses: Iterable[List], settings: Dict[str, Dict], types: Types) -> Tuple[Dict[str, str], Dict[str, Tuple[str, str]], bool]:
    """({a type the place is read as: a getter's address}, {a type a setting stored there leads to: (the setting, where)},
    is anything else stored there) of a place's uses on one build."""
    read, filled, other = {}, {}, False
    for u, _w, _f, at in uses:
        how, _, what = u.partition(" ")
        if how == READ_AS:
            read[what] = min(at, read.get(what, at), key=lambda x: int(x, 16))
        elif how == SET:
            s = settings.get(what) or {}
            to = types.of_path.get(s.get("to", "").lower()) if s.get("type") == "record" else None
            if to:
                filled.setdefault(to, (what, at))
            other = other or not to
    return read, filled, other


def across(rows: Iterable[Dict]) -> List[Tuple[int, int]]:
    """[(first byte, end)] of what is stored in an object that is no constant and longer than a pointer: a copy of several fields at once."""
    return [(int(r["offset"], 16), int(r["offset"], 16) + w) for r in rows for u, w, _f, _at in r["uses"] if u.startswith(SET) and w > 8]


def searched(rows: Iterable[Dict], search: str) -> bool:
    """Does the game's search for a setting read the settings' count of the object whose places these are?"""
    return any(int(r["offset"], 16) == RECORD["settings"] and w == 1 and f == search for r in rows for _u, w, f, _at in r["uses"])


def mark(rows: Dict[str, Dict[int, Dict]], docs: Dict[str, Dict[str, List[Dict]]], objects: Dict[str, List[At]], barred: Set[At],
         settings: Dict[str, Dict], types: Types, search: Dict[str, str], listed: Set[At] = frozenset()) -> Tuple[Dict[At, Dict], List[str], int]:
    """Put "record" into the rows of the pointers that lead to records: {"type": `path/name` or None, "struct", "how": what
    shows it, "at": {build: where}, "setting": the one setting that shows it, or None}.
    `rows`: fields.agreed's, of the classes and of the objects behind pointers; `docs`: each build's places of both, with their
    uses; `objects`: {an object: the pointers, of one type, that lead to it}; `barred`: those that lead to something else;
    `settings`: setnames.declared's; `search`: {build: the game's search for a setting}; `listed`: the pointers that are elements of
    lists, those of all the lists of one type together: any two may hold records of two types (lists.py says which, list by list).
    Returns (the pointers so marked, what was refused and why, how many are both read and filled)."""
    group = {at: (name, tuple(ps)) for name, ps in objects.items() for at in ps}
    uses = {b: {(k, int(r["offset"], 16)): r["uses"] for k, rs in d.items() for r in rs} for b, d in docs.items()}
    wide = {b: {k: across(rs) for k, rs in d.items()} for b, d in docs.items()}
    out, refused, both = {}, [], 0
    for at in sorted((k, off) for k, fs in rows.items() for off, r in fs.items() if r["kind"] == "pointer"):
        name, those = group.get(at, (None, (at,)))
        found = {b: shown([u for a in those for u in by.get(a, ())], settings, types) for b, by in uses.items()}
        mixed = any(other for _read, _filled, other in found.values()) \
            or any(lo < off + 8 and off < hi for by in wide.values() for k, off in those for lo, hi in by.get(k, ()))
        each = {b: (read, {} if mixed else filled) for b, (read, filled, _other) in found.items()}
        typed = all(read or filled for read, filled in each.values())
        if not typed and not all(searched(d.get(name, ()), search[b]) for b, d in docs.items()):
            if mixed and all(read or filled for read, filled, _other in found.values()):
                refused.append(f"{at[0]}+0x{at[1]:X}: a setting leads to a record, but not all that is stored there is known")
            continue
        if barred & set(those):
            refused.append(f"{at[0]}+0x{at[1]:X}: it leads to an object")
            continue
        both += all(read and filled for read, filled in each.values())
        by = shown_by(each, types) if typed else {
            "type": None, "struct": ANY, "how": "the game's search for a setting is handed it", "at": dict(search), "setting": None}
        if at in listed and by["type"]:
            by = {**by, "type": None, "struct": ANY, "how": "getters of a record's settings are handed those of one list or more"}
        out[at] = rows[at[0]][at[1]]["record"] = by
    return out, refused, both


def shown_by(each: Dict[str, Tuple[Dict, Dict]], types: Types) -> Dict:
    """What `shown` says on each build, as one type and the reason."""
    every = {k for pair in each.values() for one in pair for k in one}
    low, setting = types.lowest(every), None
    if low is None:
        low, how = types.shared(every), f"records of {len(every)} types are read or stored there ({', '.join(sorted(every))})"
        at = {b: min([*read.values(), *(x for _s, x in filled.values())], key=lambda x: int(x, 16)) for b, (read, filled) in each.items()}
    elif at := {b: read[low] for b, (read, _filled) in each.items() if low in read}:
        how = "a getter of its settings is handed it"
    else:
        by = {b: filled[low] for b, (_read, filled) in each.items() if low in filled}
        setting = min(s for s, _at in by.values())
        how, at = f"the setting {setting} is stored in it", {b: x for b, (_s, x) in by.items()}
    return {"type": low, "struct": types.struct[low] if low else ANY, "how": how, "at": at, "setting": setting}


def said(r: Dict) -> str:
    """`it leads to a Combat.Hit record: a getter of its settings is handed it, Steam 0x12, GOG 0x34`."""
    where = ", ".join(f"{'GOG' if b.startswith('gog') else b.split('-')[0].capitalize()} {x}" for b, x in sorted(r["at"].items(), reverse=True))
    path, _, name = (r["type"] or "").partition("/")
    kind = "" if not path else f"{path} " if path.rpartition(".")[2] == name else f"{path} ({name}) "
    return f"it leads to a {kind}record: {r['how']}, {where}"


def annotate(marked: Dict[At, Dict], members: Dict[str, List]) -> int:
    """Give each member another rule names, a pointer of no type yet, the type of the record it leads to. Returns how many."""
    n = 0
    for (cls, off), r in marked.items():
        for m in members.get(cls, []):
            if m.offset == off and m.type == "ptr" and m.published:
                text = said(r)
                m.type, m.cpp_type = f"record:{r['struct']}", f"db::{r['struct']}*"
                m.evidence = f"{m.evidence.rstrip()} {text[0].upper()}{text[1:]}."
                n += 1
    return n


def structs(members: Iterable) -> List[str]:
    """The declarations a header needs of the records its members lead to."""
    names = sorted({n for m in members for n in re.findall(r"\bdb::(\w+)", m.cpp_type)})
    return ["namespace db {"] + [f"struct {n};" for n in names] + ["}  // namespace db", ""] if names else []


def report(marked: Dict[At, Dict], refused: List[str], both: int) -> List[str]:
    """derived.md's section."""
    if not marked:
        return []
    kinds = collections.Counter(r["type"] for r in marked.values())
    unknown = kinds.pop(None, 0)
    lines = ["", f"## Pointers to records of the database ({len(marked)}: {len(marked) - unknown} to {len(kinds)} types, {unknown} to a "
             "type not known)", "",
             "Each is handed to getters of a record type on every build, or a setting that declares the type of record it "
             "leads to is stored there, or the game's own search for a setting is handed it (roadmap 3.15, "
             "sdkgen/recordtypes.py): it is declared as a pointer to that type's struct (`include/sow/db/`), or to a `db::Record`. "
             f"CONTROL: at {both} a getter and a setting both show a type.", "",
             "| Class, or the pointer to the object | Offset | Type | Shown by |", "| --- | --- | --- | --- |"]
    lines += [f"| {k} | 0x{off:X} | {r['type'] or 'not known'} | {r['how']} |"
              for (k, off), r in sorted(marked.items())]
    return lines + ["", f"Not typed ({len(refused)}):", ""] + [f"- {x}" for x in refused]
