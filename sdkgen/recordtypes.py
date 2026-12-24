# SPDX-License-Identifier: MIT
"""Which type of record a pointer leads to (roadmap 3.15, step 3): `m_pConfig` becomes a `db::HUD_ConfigData*`, through whose
functions a mod reads the record.

The game holds a record by an address that says no type. Two things in its code do:

- READ: the value a field holds is handed to a getter (getters.py). Each getter reads the records of one type (or
  of one that derives from it): fields.json says `record Combat.Hit/Hit` of the place.
- FILLED: a setting is stored there (`set Path.Setting`) that declares which type of record it leads to, or a record of a category whose
  records are of a known type (`set [Quest/Quests]`, categories.py), and nothing else is, over any of its bytes: another store (`set`, or a
  setting that declares none, or a copy of several fields at once) may put a record of any type there.

Two more say that it leads to one, of no type: the game's own SEARCH for a setting in a record (propnames.py's `lookup`)
reads the settings' count, the byte a record begins with, of what the pointer leads to; and nothing but records is stored there on
either build, those of categories of several types or of one not known among them.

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
from typing import Dict, Iterable, List, NamedTuple, Optional, Set, Tuple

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


class Shown(NamedTuple):
    """What a place's uses on one build say. read: {a type it is read as: a getter's address}; filled: {a type a setting stored there leads to: (the
    setting, where)}; other: is anything else stored there; records: {a setting that leads to a record, of whatever type: where}; more: is anything stored that none is."""
    read: Dict[str, str]
    filled: Dict[str, Tuple[str, str]]
    other: bool
    records: Dict[str, str]
    more: bool


def leads(setting: Dict, types: Types) -> Optional[str]:
    """The type of record a setting, or a category (categories.as_settings), leads to, as schemas.json declares it."""
    return setting.get("is") or types.of_path.get(setting.get("to", "").lower()) if setting.get("type") == "record" else None


def shown(uses: Iterable[List], settings: Dict[str, Dict], types: Types) -> Shown:
    read, filled, records, other, more = {}, {}, {}, False, False
    for u, _w, _f, at in uses:
        how, _, what = u.partition(" ")
        if how == READ_AS:
            read[what] = min(at, read.get(what, at), key=lambda x: int(x, 16))
        elif how == SET:
            s = settings.get(what) or {}
            one = s.get("type") == "record"
            to = leads(s, types)
            if to:
                filled.setdefault(to, (what, at))
            if one:
                records.setdefault(what, at)
            other, more = other or not to, more or not one
    return Shown(read, filled, other, records, more)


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
        wider = any(lo < off + 8 and off < hi for by in wide.values() for k, off in those for lo, hi in by.get(k, ()))
        mixed = wider or any(s.other for s in found.values())
        each = {b: (s.read, {} if mixed else s.filled) for b, s in found.items()}
        typed = all(read or filled for read, filled in each.values())
        only = not wider and all(s.records and not s.more for s in found.values())
        if not typed and not only and not all(searched(d.get(name, ()), search[b]) for b, d in docs.items()):
            if mixed and all(s.read or s.filled for s in found.values()):
                refused.append(f"{at[0]}+0x{at[1]:X}: a setting leads to a record, but not all that is stored there is known")
            continue
        if barred & set(those):
            refused.append(f"{at[0]}+0x{at[1]:X}: it leads to an object")
            continue
        both += all(read and filled for read, filled in each.values())
        by = shown_by(each, types) if typed else {"type": None, "struct": ANY, "setting": None, **(
            {"how": "only records are stored in it, " + " and ".join(sorted({stored(k) for s in found.values() for k in s.records})),
             "at": {b: min(s.records.values(), key=lambda x: int(x, 16)) for b, s in found.items()}} if only else
            {"how": "the game's search for a setting is handed it", "at": dict(search)})}
        if at in listed and by["type"]:
            by = {**by, "type": None, "struct": ANY, "how": "getters of a record's settings are handed those of one list or more"}
        out[at] = rows[at[0]][at[1]]["record"] = by
    return out, refused, both


def stored(setting: str) -> str:
    """`those of the category Quest/Quests`, `that of the setting Combat.Hit`."""
    return f"those of the category {setting[1:-1]}" if setting.startswith("[") else f"that of the setting {setting}"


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
        how = f"a record of the category {setting[1:-1]} is stored in it" if setting.startswith("[") else f"the setting {setting} is stored in it"
        at = {b: x for b, (_s, x) in by.items()}
    return {"type": low, "struct": types.struct[low] if low else ANY, "how": how, "at": at, "setting": setting}


def said(r: Dict) -> str:
    """`it leads to a Combat.Hit record: a getter of its settings is handed it, Steam 0x12, GOG 0x34`."""
    where = ", ".join(f"{'GOG' if b.startswith('gog') else b.split('-')[0].capitalize()} {x}" for b, x in sorted(r["at"].items(), reverse=True))
    path, _, name = (r["type"] or "").partition("/")
    kind = "" if not path else f"{path} " if path.rpartition(".")[2] == name else f"{path} ({name}) "
    return f"it leads to a{'n' if kind[:1] in tuple('AEIO') else ''} {kind}record: {r['how']}, {where}"


ALONE = " It leads to a record."                         # what recordparams.members says of a member that Lua takes for one


def annotate(marked: Dict[At, Dict], members: Dict[str, List]) -> int:
    """Give each member another rule names, a pointer of no type yet, the type of the record it leads to. Returns how many."""
    n = 0
    for (cls, off), r in marked.items():
        for m in members.get(cls, []):
            if m.offset == off and m.type in ("ptr", f"record:{ANY}") and m.published:
                text = said(r)
                m.type, m.cpp_type = f"record:{r['struct']}", f"db::{r['struct']}*"
                m.evidence = f"{m.evidence.rstrip().removesuffix(ALONE)} {text[0].upper()}{text[1:]}."
                n += 1
    return n


def structs(members: Iterable, types: Iterable[str] = ()) -> List[str]:
    """The declarations a header needs of the records its members lead to, and of those its functions' `types` name."""
    names = sorted({n for t in [*(m.cpp_type for m in members), *types] for n in re.findall(r"\bdb::(\w+)", t)})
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
