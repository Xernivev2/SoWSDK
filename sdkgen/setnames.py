# SPDX-License-Identifier: MIT
"""Fields named by the setting of the game's database that fills them (roadmap 3.15, step 2).

A setting has a name of its own (schemas.py), and a small function returns it (getters.py). The walk of the classes'
functions (objwalk.py) follows what that function returns to where it is stored, so fields.json and pointers.json say of
a place that `set Models.Bundle` is stored there, or `set`: something else that is no constant.

A FIELD IS FILLED BY A SETTING where, on every build, a setting of one name is stored in it, whatever types of
record have one of that name, and nothing but constants beside it, over any of its bytes. A constant is a first value, a
default or a reset. What is stored elsewhere, or counted down from it, refuses it: `MaxHP` fills the health an object
begins with, and is not its name. PREMISE: code the walk does not reach (it reads the classes' own functions and all they call)
stores nothing else there.

ITS NAME is m_, a prefix by the setting's type and the setting's own name: `m_fMaxTurnSpeed`. It goes to a field no other
rule names, and only where the setting fills no other field of the object and no other member has the name; a field it
does not name still says which setting fills it. `Value` names nothing: it is what a record of one number calls it.

ITS TYPE is the setting's, where the field's uses do not speak against it: a float; a bool's byte; an int, narrower
where the field is; a text's address; an enum's own type, where the field has its 32 bits; and the address of a record or
a curve.
"""

from __future__ import annotations

import collections
import re
from typing import Dict, Iterable, List, Optional, Tuple

from .objwalk import SET

NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
VALUE = "Value"
# a setting's type -> a member that holds it: its prefix, its type (facts.py), how wide it is, the kinds of use that do not
# speak against it. An int or an enum may be kept in fewer bytes; an int may be declared with an enum of its own.
POINTER = frozenset({"pointer", None})
NUMBER = ("n", "int32", 4, frozenset({"integer", "flag", None}))
CURVE = ("p", "ptr", 8, POINTER)
KINDS = {"bool": ("b", "uint8", 1, frozenset({"flag", None})), "float": ("f", "float", 4, frozenset({"float", None})),
         "int": NUMBER, "enum": NUMBER, "string": ("sz", "text", 8, POINTER)}


def declared(docs: Dict[str, Dict]) -> Dict[str, Dict]:
    """{`Models.Bundle`: its row} of the settings every build's schemas.json declares, each name of one type."""
    out: Dict[str, Dict] = {}
    several = set()
    for doc in docs.values():
        for t in doc["types"]:
            for s in t["settings"]:
                if "type" in s:
                    k, row = f"{t['path']}.{s['name']}", {x: s[x] for x in ("type", "to", "enum") if x in s}
                    if out.setdefault(k, row) != row:
                        several.add(k)
    return {k: row for k, row in out.items() if k not in several}


def stored(rows: Iterable[Dict]) -> Dict[int, Dict]:
    """{offset: {"by": {(setting, how wide): address}, "else": whether anything else that is no constant is stored over it}}
    from one class's or object's rows of a build."""
    every = [(int(r["offset"], 16), u, w, at) for r in rows for u, w, _f, at in r["uses"] if u.startswith(SET)]
    other = [(off, off + w) for off, u, w, _at in every if u == SET]
    out: Dict[int, Dict] = {}
    for off, u, w, at in every:
        if u != SET:
            row = out.setdefault(off, {"by": {}, "else": False})
            row["by"][u[len(SET) + 1:], w] = at
            row["else"] = row["else"] or any(lo < off + w and off < hi for lo, hi in other)
    return out


def filled(docs: Dict[str, List[Dict]], settings: Dict[str, Dict]) -> Dict[int, Dict]:
    """{offset: {"settings": those that fill it, "name": theirs, "type", "width", "at": {build: address}, "to"/"enum"}} of one
    class or object, `docs` its rows on each build: the fields filled by a setting on every one."""
    each = {b: stored(rows) for b, rows in docs.items()}
    out = {}
    for off in sorted(set.intersection(*(set(e) for e in each.values())) if each else ()):
        by, widths = ({x[i] for e in each.values() for x in e[off]["by"]} for i in (0, 1))
        names = {k.rpartition(".")[2] for k in by}
        rows = [settings.get(k) for k in by]
        if any(e[off]["else"] for e in each.values()) or len(names) > 1 or len(widths) > 1 or None in rows \
                or len({r["type"] for r in rows}) > 1:
            continue
        same = {x: rows[0][x] for x in ("to", "enum") if x in rows[0] and all(r.get(x) == rows[0][x] for r in rows)}
        out[off] = {"settings": sorted(by), "name": names.pop(), "type": rows[0]["type"], "width": widths.pop(), **same,
                    "at": {b: min(e[off]["by"].values(), key=lambda at: int(at, 16)) for b, e in each.items()}}
    return out


def member(row: Dict, f: Dict) -> Optional[Tuple[str, str]]:
    """(facts type, name) of a field with these uses (fields.decide's row) filled by a setting; None where they do not fit."""
    prefix, typ, width, kinds = KINDS.get(f["type"], CURVE)
    w, number = row["width"], f["type"] in ("int", "enum")
    if row["kind"] not in kinds or w != f["width"] or w != width and not number or not NAME.match(f["name"]):
        return None
    if number and "enum" in f and w == width:
        prefix, typ = "e", f"enum:{f['enum']}"
    elif number:
        typ = ("uint" if row["signed"] is False or w < width and row["signed"] is None else "int") + str(8 * w)
    return typ, f"m_{prefix}{f['name'][0].upper()}{f['name'][1:]}"


def said(f: Dict) -> str:
    """`the setting Models.Bundle fills it, a record of type Models.Bundle, Steam 0x12, GOG 0x34`."""
    one = f["settings"]
    what = {"record": f", a record of type {f['to']}" if "to" in f else ", a record",
            }.get(f["type"], f", a value of {f['enum']}" if "enum" in f else "")
    where = ", ".join(f"{'GOG' if b.startswith('gog') else b.split('-')[0].capitalize()} {at}" for b, at in sorted(f["at"].items(), reverse=True))
    return f"the setting{'s' if len(one) > 1 else ''} {' and '.join(one)} fill{'' if len(one) > 1 else 's'} it{what}, {where}"


def mark(rows: Dict[str, Dict[int, Dict]], docs: Dict[str, Dict], schemas: Dict[str, Dict]) -> Dict[str, Dict[int, Dict]]:
    """Put "filled" into the rows of fields.agreed that a setting fills, with "member", the (type, name) it gives, where it
    gives one: {class or object: {offset: filled's row}}. `docs`: each build's fields.json or pointers.json."""
    settings, out = declared(schemas), {}
    for key, fs in rows.items():
        got = {off: f for off, f in filled({b: d["classes"].get(key, []) for b, d in docs.items()}, settings).items() if off in fs}
        times = collections.Counter(f["name"].lower() for f in got.values())
        for off, f in got.items():
            named = member(fs[off], f) if times[f["name"].lower()] == 1 and f["name"] != VALUE else None
            fs[off]["filled"] = {**f, **({"member": named} if named else {})}
        if got:
            out[key] = {off: fs[off]["filled"] for off in got}
    return out


def report(found: Dict[str, Dict[int, Dict]], objects: Dict[str, Dict[int, Dict]], other: List[Tuple[str, str, str]]) -> List[str]:
    """derived.md's section."""
    if not found and not objects:
        return []
    each = [f for d in (found, objects) for fs in d.values() for f in fs.values()]
    lines = ["", f"## Fields a setting of the database fills ({len(each)})", "",
             "Every place that the classes' functions, and all they call, store one setting in on every build, and nothing else "
             "but constants (roadmap 3.15, sdkgen/setnames.py). It names the field where no other rule does, it fills no "
             "other field of the object and no other member has the name.", "",
             "| Class, or the pointer to the object | Offset | Setting | Holds | The name it gives |", "| --- | --- | --- | --- | --- |"]
    for d in (found, objects):
        for key, fs in sorted(d.items()):
            for off, f in sorted(fs.items()):
                lines.append(f"| {key} | 0x{off:X} | {', '.join(f['settings'])} | {f.get('to') or f.get('enum') or f['type']} | "
                             f"{f['member'][1] if 'member' in f else ''} |")
    same = [x for x in other if x[1].split("_", 1)[-1].lstrip("abcdefghijklmnopqrstuvwxyz").lower() == x[2].rpartition(".")[2].lower()]
    return lines + ["", f"CONTROL: members another rule names that a setting fills too ({len(other)}, {len(same)} of them by the "
                    "same words):", ""] + [f"- {c}.{m}: {k}" for c, m, k in other]


def annotate(found: Dict[str, Dict[int, Dict]], members: Dict[str, List]) -> List[Tuple[str, str, str]]:
    """Say of each member another rule names which setting fills it. Returns (class, member, setting) of each: the names
    two rules give one field, a control."""
    out = []
    for cls, fs in sorted(found.items()):
        for m in members.get(cls, []):
            f = fs.get(m.offset)
            if f is not None and m.source != "fields" and m.size == f["width"]:
                text = said(f)
                m.evidence = f"{m.evidence.rstrip()} {text[0].upper()}{text[1:]}."
                out.append((cls, m.name, f["settings"][0]))
    return out
