# SPDX-License-Identifier: MIT
"""The game database's record types and enums, as the exe declares them (roadmap 3.15).

The game keeps its tuning in database records and asks for a setting by name: `Get(record, Hash("Name"),
default)`. What each type of record holds is declared in the exe, and built by its static initializers
(`startup` runs them):

- a RECORD TYPE is 0x40 static bytes: `{settings*, u32 count, name*, description*, path*, parent*,
  function*, u32 flags}`. The path is what the data and the links call it ("Interface.HUD.State"). The types
  whose flags have bit 1 (STRUCT) are only ever led to by settings of the type "struct";
- a SETTING is 0x48 bytes, `count` of them in a row: `{name*, text*, default (16 bytes), u32 hash, u32
  type, u32 count, u32 flags, u32 state, index function*, u8 index}`. One constructor builds each from
  constants, its hash computed from its name by the loop the getters' keys use;
- an ENUM is 0x18 bytes: `{name*, values*, u32 count}`, each value 16 bytes: `{name*, u32 hash, i32 value}`.

A type is taken only whole: every one of its `count` settings built, each with the hash of its name and its
place in the row as its index. A type without settings is taken where it lies in the row of the others.

Not kept, because it is the developers' text and not a fact about the layout: the descriptions, the labels
of the setting groups, what an enum's or a flag's value is described as, and a default that is no name or path (null in
the file: three settings have one). A string without a default is null in the exe, and has none here; an empty one is "".
"""

from __future__ import annotations

import json
import re
import struct
from typing import Callable, Dict, Iterator, List, NamedTuple, Optional, Tuple

from .emulate import Program
from .insns import Insn
from .startup import Memory, Started

TYPE_SIZE, SETTING_SIZE, ENUM_SIZE, VALUE_SIZE = 0x40, 0x48, 0x18, 0x10
MOST = 4096                             # settings of a type, values of an enum: far more than any has
STRUCT = 2                              # a record type's flag: no setting of the type "record" leads to one
GROUP_BEGIN, GROUP_END = 0x80000000, 0x40000000        # a setting's flags: no setting, a group's bounds
ANY = 0xFFFFFFFF                        # a setting's count: a list of any length
# a setting's type number -> what it holds. 1 to 9 are what the database's getters check before they return
# a bit, a float, an int, a pointer (4 and 6: a text), an enum's 4 bytes, or 8, 12 or 16 bytes of floats; 10 and
# 11 name a record type in their text; 12 to 16 name a curve there
KINDS = {1: "bool", 2: "float", 3: "int", 4: "string", 5: "enum", 6: "text", 7: "vector2", 8: "vector3",
         9: "vector4", 10: "record", 11: "struct", 12: "color curve", 13: "float curve", 14: "texture curve",
         15: "int curve", 16: "vector curve"}
TEXTS = ("string", "text")
_CURVES = {"color curve": "CurveColor", "float curve": "CurveFloat", "int curve": "CurveInt",
           "vector curve": "CurveVector"}
_WORD = re.compile(r"[A-Za-z0-9_]+\Z")
_PATH = re.compile(r"[A-Za-z0-9_][\w ]*(\.[\w ]+)*\Z")
_VALUE = re.compile(r"[\w./\\-]+\Z")                  # a default that is a name or a path, not a sentence
_NUMBER = re.compile(r"-?\d+(\.\d*)?f?\Z")


class SchemaError(Exception):
    """The declarations do not fit together as this module reads them."""


class Reader:
    """Texts and numbers of the image, and of the memory the initializers left."""

    def __init__(self, pe, memory: Memory):
        self.pe, self.memory, self.base = pe, memory, pe.image_base

    def rva(self, va: Optional[int]) -> Optional[int]:
        return self.pe.va_to_rva(va) if va else None

    def text(self, va: Optional[int], cap: int = 4096) -> Optional[str]:
        """The text at an address, "" where it is empty; None where there is none."""
        at = self.rva(va)
        if at is None:
            return None
        return "" if self.pe.read(at, 1) == b"\0" else self.pe.cstr(at, cap)


def setting(r: Reader, at: int) -> Optional[Dict]:
    """The setting built at `at`, or None where the initializers left none."""
    m = r.memory
    name = r.text(m.u64(at), 256)
    numbers = [m.u32(at + k) for k in (0x20, 0x24, 0x28, 0x2C)]
    index = m.get(at + 0x40)
    if not name or None in numbers or index is None:
        return None
    return {"name": name, "text": r.text(m.u64(at + 8)) or "", "default": [m.get(at + 0x10 + i) for i in range(16)],
            "hash": numbers[0], "type": numbers[1], "count": numbers[2], "flags": numbers[3], "index": index}


class Classes:
    """The hash of a name: h = h * 0x397 + the class of each character, a signed byte of the exe's table.
    Of one character it is the class itself, so the exe's own function, run on each, gives the table."""

    def __init__(self, run: Callable[[str], int]):
        self._of = {c: run(chr(c)) for c in range(0x20, 0x7F)}

    def of(self, ch: str) -> int:
        return self._of[ord(ch)]

    def hash(self, name: str) -> Optional[int]:
        h = 0
        for ch in name:
            if ord(ch) not in self._of:
                return None
            h = (h * 0x397 + self._of[ord(ch)]) & 0xFFFFFFFF
        return h


def _data(pe) -> Iterator[Tuple[int, bytes]]:
    for s in pe.sections:
        if not s.executable and s.raw_size:
            yield s.rva, pe.section_raw(s)


def types(r: Reader, classes: Classes) -> List[Dict]:
    """Every record type of the image, by address, with its settings as built."""
    pe, lo, hi = r.pe, r.base, r.base + r.pe.size_of_image
    found: Dict[int, Dict] = {}
    empty: Dict[int, Dict] = {}
    for start, raw in _data(pe):
        for i in range(0, len(raw) - TYPE_SIZE + 1, 8):
            settings, count, name, _about, path, parent, fn, flags = struct.unpack_from("<8Q", raw, i)
            if not (lo < name < hi and lo < path < hi and lo < settings < hi) or count > MOST or flags >> 32:
                continue
            row = {"at": start + i, "name": r.text(name, 256), "path": r.text(path, 256), "parent": r.rva(parent),
                   "function": r.rva(fn), "flags": flags, "settings_at": settings - r.base, "settings": []}
            if not row["name"] or not _WORD.match(row["name"]) or not row["path"] or not _PATH.match(row["path"]):
                continue
            if not count:
                empty[row["at"]] = row
                continue
            got = [setting(r, row["settings_at"] + SETTING_SIZE * k) for k in range(count)]
            if not any(got):
                continue                             # four pointers and a number that are something else
            for k, s in enumerate(got):
                if s is None or s["index"] != k & 0xFF or s["hash"] != classes.hash(s["name"]):
                    raise SchemaError(f"{row['path']}: setting {k} is {'not built' if s is None else 'built wrong'}")
            found[row["at"]] = dict(row, settings=got)
    todo = [a + d for a in found for d in (-TYPE_SIZE, TYPE_SIZE)]
    while todo:                                      # those without settings, next to one that is taken
        a = todo.pop()
        if a in empty:
            found[a] = empty.pop(a)
            todo += [a - TYPE_SIZE, a + TYPE_SIZE]
    for t in found.values():
        if t["parent"] is not None and t["parent"] not in found:
            raise SchemaError(f"{t['path']}: its parent at {t['parent']:#x} is no record type")
    return [found[a] for a in sorted(found)]


def enums(r: Reader, classes: Classes) -> List[Dict]:
    """Every enum of the image, by address: [{"at", "name", "values": [(name, value)]}]."""
    out = []
    lo, hi, m = r.base, r.base + r.pe.size_of_image, r.memory
    for start, raw in _data(r.pe):
        for i in range(0, len(raw) - ENUM_SIZE + 1, 8):
            name, = struct.unpack_from("<Q", raw, i)
            if not lo < name < hi:
                continue
            values, count = r.rva(m.u64(start + i + 8)), m.u32(start + i + 0x10)
            if values is None or not count or count > MOST:
                continue
            text = r.text(name, 256)
            got = [(r.text(m.u64(values + VALUE_SIZE * k), 256), m.u32(values + VALUE_SIZE * k + 8),
                    m.u32(values + VALUE_SIZE * k + 12)) for k in range(count)]
            if text and _WORD.match(text) and all(n and h is not None and h == classes.hash(n) and v is not None
                                                  for n, h, v in got):
                out.append({"at": start + i, "name": text, "values": [(n, _signed(v)) for n, _h, v in got]})
    names = [e["name"] for e in out]
    if len(set(names)) != len(names):
        raise SchemaError("two enums of one name")
    return out


def _signed(v: int) -> int:
    return v - (1 << 32) if v >> 31 else v


def parts(text: str) -> Dict:
    """What a setting's text declares: {"min", "max", "enum", "bits" (the names of its flags), "to" (what it
    names: a record type, a kind of asset)}. A flag's description after its name is not kept."""
    out: Dict = {}
    for p in filter(None, (x.strip() for x in text.split(";"))):
        key, eq, value = p.partition("=")
        if key in ("min", "max") and eq:
            if _NUMBER.match(value):
                out[key] = float(value.rstrip("f"))
        elif key == "type" and eq:
            out["enum"] = value
        elif re.match(r"Flag\d+\Z", key) and eq:
            out.setdefault("bits", {})[value.split("|")[0]] = int(key[4:])
        elif not eq:
            out.setdefault("to", re.sub(r"^public ", "", p))
    return out


def _default(r: Reader, s: Dict, enum: Optional[Dict[int, str]]):
    """The value a setting has where a record gives none, or None where it is null, no name or not known."""
    d, kind = s["default"], KINDS[s["type"]]

    def number(fmt: str, at: int = 0):
        n = struct.calcsize(fmt)
        got = d[at:at + n]
        return None if None in got else struct.unpack(fmt, bytes(got))
    if kind == "int" and enum is not None:           # the function that names a value, then the value
        v = number("<i", 8)
        return None if v is None else enum.get(v[0], v[0])
    p = number("<Q")
    text = r.text(p[0]) if p else None
    if kind == "int" and text and re.match(r"(0x[0-9A-Fa-f]+|-?\d+)\Z", text):       # its value written out
        return int(text, 0)
    fmt = {"float": "<f", "int": "<i", "int curve": "<i", "color curve": "<I", "vector2": "<2f", "vector3": "<3f",
           "vector4": "<4f", "vector curve": "<3f"}.get(kind)
    if fmt:
        v = number(fmt)
        return None if v is None else v[0] if len(v) == 1 else list(v)
    if kind == "bool":
        return {"true": True, "false": False}.get(text)
    if kind == "float curve":
        return float(text.rstrip("f")) if text and _NUMBER.match(text) else None
    return text if text is not None and (_VALUE.match(text) or not text and kind in TEXTS) else None


def exe_hash(pe, function: int):
    """The exe's own hash function `(text, seed)`, to run on a text."""
    insns: Dict[int, Insn] = {}
    at = 0x10000                                     # a place of its own, outside the image

    def run(text: str) -> int:
        p = Program(pe, None, insns)
        for i, ch in enumerate(text.encode("ascii") + b"\0"):
            p.give(at + i, 1, ch)
        p.reg["rcx"] = at
        p.call(function)
        return p.reg["rax"] & 0xFFFFFFFF
    return run


def read(pe, started: Started, function: int) -> Dict:
    """`schemas.json`'s content: {"types", "enums", "initializers"}. `function` is the exe's hash of a text."""
    r, classes = Reader(pe, started.memory), Classes(exe_hash(pe, function))
    found, listed = types(r, classes), enums(r, classes)
    values = {e["name"]: {v: n for n, v in reversed(e["values"])} for e in listed}
    by_at = {t["at"]: t for t in found}
    out = []
    for t in found:
        rows = []
        for s in t["settings"]:
            if s["type"] not in KINDS:
                raise SchemaError(f"{t['path']}.{s['name']}: type {s['type']}")
            if s["flags"] & (GROUP_BEGIN | GROUP_END) and s["type"] == 4:
                rows.append({"name": s["name"], "group": "begin" if s["flags"] & GROUP_BEGIN else "end"})
                continue
            row = {"name": s["name"], "type": KINDS[s["type"]]}
            said = parts(s["text"])
            if said.get("to") == _CURVES.get(row["type"], 0):
                del said["to"]
            if "enum" in said and said["enum"] not in values:
                raise SchemaError(f"{t['path']}.{s['name']}: no enum {said['enum']}")
            if s["count"] != 1:
                row["count"] = "any" if s["count"] == ANY else s["count"]
            row.update(said)
            v = _default(r, s, values.get(said.get("enum")))
            if v is not None or row["type"] in TEXTS and any(s["default"][:8]):      # some text of the developers'
                row["default"] = v
            row["flags"] = s["flags"]
            rows.append(row)
        parent = by_at.get(t["parent"])
        out.append({"path": t["path"], "name": t["name"], "at": f"{t['at']:#x}",
                    "settings_at": f"{t['settings_at']:#x}",
                    "parent": f"{parent['path']}/{parent['name']}" if parent else None,
                    "struct": bool(t["flags"] & STRUCT), "flags": t["flags"],
                    "function": f"{t['function']:#x}" if t["function"] is not None else None, "settings": rows})
    out.sort(key=lambda t: (t["path"], t["name"]))
    keys = [(t["path"], t["name"]) for t in out]
    if len(set(keys)) != len(keys):
        raise SchemaError("two record types of one path and name")
    return {"types": out,
            "enums": sorted(({"name": e["name"], "at": f"{e['at']:#x}", "values": [list(v) for v in e["values"]]}
                             for e in listed), key=lambda e: e["name"]),
            "initializers": {"table": f"{started.table:#x}", "functions": started.count, "believed": started.ended,
                             "refused": dict(sorted(started.refused.items()))}}


# -- the file, the builds against each other --------------------------------------------------
OWN = ("at", "settings_at", "function", "getters", "element_getters")      # the addresses: each build has its own


def dump(doc: Dict, head: Dict) -> str:
    """`schemas.json`'s text: one line for each record type's settings and for each enum's values."""
    def line(x) -> str:
        return json.dumps(x, separators=(",", ":"))
    out = ["{"] + [f' "{k}": {json.dumps(v)},' for k, v in head.items()]
    out.append(f' "initializers": {json.dumps(doc["initializers"])},')
    for key in ("types", "enums"):
        rows = [f"  {line(x)}" for x in doc[key]]
        out.append(f' "{key}": [\n' + ",\n".join(rows) + "\n ]" + ("," if key == "types" else ""))
    return "\n".join(out + ["}", ""])


GETTERS = ("getters", "element_getters")


def compare(a: Dict, b: Dict) -> Dict:
    """Do two builds declare the same database? Everything but the addresses."""
    def types_of(d: Dict) -> Dict[str, Dict]:
        return {f"{t['path']}/{t['name']}": {**{k: v for k, v in t.items() if k not in OWN},
                                             "settings": [{k: v for k, v in s.items() if k not in OWN} for s in t["settings"]]}
                for t in d["types"]}

    def enums_of(d: Dict) -> Dict[str, List]:
        return {e["name"]: e["values"] for e in d["enums"]}
    ta, tb, ea, eb = types_of(a), types_of(b), enums_of(a), enums_of(b)
    return {"types": len(set(ta) & set(tb)), "settings": sum(len(t["settings"]) for n, t in ta.items() if n in tb),
            "enums": len(set(ea) & set(eb)), "values": sum(len(v) for n, v in ea.items() if n in eb),
            "getters": [sum(len(s.get(k, ())) for t in d["types"] for s in t["settings"] for k in GETTERS) for d in (a, b)],
            "differ": sorted(n for n in set(ta) | set(tb) if ta.get(n) != tb.get(n))
            + sorted(n for n in set(ea) | set(eb) if ea.get(n) != eb.get(n))}


def compare_lines(r: Dict) -> List[str]:
    return [f"| Record types and enums of the database that the exes declare otherwise (roadmap 3.15) | "
            f"{len(r['differ'])} of {r['types'] + r['enums']} ({r['settings']} settings, {r['values']} values) "
            f"{', '.join(r['differ'][:8])} |",
            f"| Functions that return one setting (each build's own) | {' and '.join(map(str, r['getters']))} |"]


def report_lines(doc: Dict) -> List[str]:
    """report.md's section on what the exe declares of its database."""
    run, types_, listed = doc["initializers"], doc["types"], doc["enums"]
    every = [s for t in types_ for s in t["settings"]]
    held = [s for s in every if "type" in s]
    kinds = {k: sum(1 for s in held if s["type"] == k) for k in KINDS.values()}
    return ["", "## The game database (schemas.json)", "", "| What | Count |", "| --- | --- |",
            f"| Static initializers, their table at {run['table']} | {run['functions']} |",
            f"| ... whose run says what they leave | {run['believed']} |",
            f"| Record types | {len(types_)}, {sum(1 for t in types_ if not t['settings'])} of them without settings |",
            f"| Rows of the types: each built, its hash its name's | {len(every)} |",
            f"| ... that are settings, not the bounds of a group | {len(held)}: "
            f"{', '.join(f'{k} {n}' for k, n in kinds.items() if n)} |",
            f"| Functions that return one setting (run on a record made up) | {sum(len(s.get('getters', ())) for s in held)}, and "
            f"{sum(len(s.get('element_getters', ())) for s in held)} that return one of its values |",
            f"| ... settings with one | {sum(1 for s in held if any(s.get(k) for k in GETTERS))} |",
            f"| Enums | {len(listed)}, {sum(len(e['values']) for e in listed)} values |"]
