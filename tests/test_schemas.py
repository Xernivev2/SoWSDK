# SPDX-License-Identifier: MIT
"""The game database's record types and enums (sdkgen/schemas.py, roadmap 3.15) and the enums' header
(sdkgen/emit_enums.py): on a small image whose initializers' memory is written here; the committed data;
both exes."""

import json
import os
import re
import struct

import pytest

from sdkgen import emit_enums
from sdkgen.catalog import compare as compare_builds, compare_md
from sdkgen.pe import PEImage, Section
from sdkgen.schemas import (ANY, GETTERS, GROUP_BEGIN, GROUP_END, OWN, SETTING_SIZE, TYPE_SIZE, Classes, Reader, SchemaError,
                            compare, compare_lines, dump, enums, exe_hash, parts, read, report_lines, types)
from sdkgen.startup import Memory, Started

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE, TEXTS, ROWS, BUILT, BASE = 0x1000, 0x2000, 0x8000, 0xC000, 0x140000000
# h = 0; for each byte c of rcx: h = h * 0x397 + c; return h
HASH = bytes.fromhex("33D2" "0FB601" "84C0" "740D" "69D297030000" "03D0" "48FFC1" "EBEC" "8BC2" "C3")
SELF = object()                                       # a pointer to the image's code: a function


def hashed(text):
    h = 0
    for ch in text.encode():
        h = (h * 0x397 + ch) & 0xFFFFFFFF
    return h


class Made:
    """An image with texts, record types and enums, and the memory its initializers leave."""

    def __init__(self):
        self.texts, self.rows, self.memory, self.built = bytearray(8), bytearray(), Memory(), BUILT

    def text(self, s):
        if s is None:
            return 0
        if s is SELF:
            return BASE + CODE
        at = TEXTS + len(self.texts)
        self.texts += s.encode() + b"\0"
        return BASE + at

    def write(self, data):
        at, self.built = self.built, self.built + len(data)
        for i, ch in enumerate(data):
            if ch is not None:
                self.memory.put(at + i, ch)
        return at

    def type(self, path, settings, name=None, parent=None, function=None, flags=0, gap=0):
        """A record type `gap` bytes after the last, of rows `setting` made; its rva."""
        self.rows += bytes(gap)
        at = ROWS + len(self.rows)
        first = self.built if settings else BUILT
        for k, s in enumerate(settings):
            self.write(s(k))
        self.rows += struct.pack("<8Q", BASE + first, len(settings), self.text(name or path.split(".")[-1]),
                                 self.text("What it is for."), self.text(path), BASE + parent if parent else 0,
                                 self.text(function), flags)
        return at

    def setting(self, name, kind, default=b"", said="", count=1, flags=6, hash_=None, index=None):
        """-> the bytes of the k-th row: {name, text, default, hash, type, count, flags, state, fn, index}."""
        d = struct.pack("<Q", self.text(default)) if isinstance(default, str) else default
        head = struct.pack("<2Q", self.text(name), self.text(said))
        tail = struct.pack("<5I4xQ", hashed(name) if hash_ is None else hash_, kind, count, flags, 0, BASE + CODE)

        def row(k):
            return [*head, *d, *[None] * (16 - len(d)), *tail, k & 0xFF if index is None else index, *[None] * 7]
        return row

    def enum(self, name, values, wrong=()):
        rows = [struct.pack("<QIi", self.text(n), hashed(n) + (n in wrong), v) for n, v in values]
        at = self.write(b"".join(rows)) if rows else BUILT
        mine = ROWS + len(self.rows)
        self.rows += struct.pack("<Q", self.text(name)) + bytes(16)
        for i, ch in enumerate(struct.pack("<QI", BASE + at, len(values))):
            self.memory.put(mine + 8 + i, ch)
        return mine

    def pe(self):
        pe = PEImage.__new__(PEImage)
        texts, rows = bytes(self.texts), bytes(self.rows)
        pe.path, pe.data, pe.image_base, pe.size_of_image = "", HASH + texts + rows, BASE, 0x20000
        pe.sections = [Section("code", CODE, len(HASH), 0, len(HASH), 0x60000020),
                       Section("texts", TEXTS, len(texts), len(HASH), len(texts), 0x40000040),
                       Section("rows", ROWS, BUILT - ROWS, len(HASH) + len(texts), len(rows), 0xC0000040),
                       Section("built", BUILT, 0x4000, 0, 0, 0xC0000040)]
        pe._starts, pe._exc = [s.rva for s in pe.sections], (0, 0)
        return pe

    def reader(self):
        return Reader(self.pe(), self.memory), Classes(ord)

    def read(self):
        return read(self.pe(), Started(0x500, 9, 8, {"int3": 1}, self.memory), CODE)


def settings(m, *rows):
    """The settings of a type with these rows, as schemas.json has them, without their flags."""
    m.type("A.B", rows)
    got = m.read()["types"][0]["settings"]
    return [{k: v for k, v in s.items() if k != "flags"} for s in got]


# -- the hash --------------------------------------------------------------------------------
def test_a_names_hash_from_the_exes_function():
    m = Made()
    run = exe_hash(m.pe(), CODE)
    assert run("A") == 0x41 and run("AimSpeed") == hashed("AimSpeed")
    classes = Classes(run)
    assert classes.hash("AimSpeed") == hashed("AimSpeed") and classes.hash("caf\xe9") is None


def test_a_character_may_count_below_zero():
    """The class of a character is a signed byte: its sum wraps at 32 bits."""
    assert Classes(lambda c: 0xFFFFFFFF).hash("ab") == (-0x397 - 1) & 0xFFFFFFFF


# -- record types ----------------------------------------------------------------------------
def test_a_record_type_and_its_settings():
    m = Made()
    base = m.type("Interface.Widget", [m.setting("Speed", 2, struct.pack("<f", 1.5)), m.setting("On", 1, "true")], "HUDWidget", flags=5)
    m.type("Interface.Widget.Row", [m.setting("Speed", 2, struct.pack("<f", 0.5), count=3)], parent=base, function=SELF, flags=2)
    doc = m.read()
    first, second = doc["types"]
    assert first == {"path": "Interface.Widget", "name": "HUDWidget", "at": f"{ROWS:#x}", "settings_at": f"{BUILT:#x}",
                     "parent": None, "struct": False, "flags": 5, "function": None,
                     "settings": [{"name": "Speed", "type": "float", "default": 1.5, "flags": 6},
                                  {"name": "On", "type": "bool", "default": True, "flags": 6}]}
    assert second["parent"] == "Interface.Widget/HUDWidget" and second["struct"] and second["function"] == f"{CODE:#x}"
    assert second["settings"] == [{"name": "Speed", "type": "float", "count": 3, "default": 0.5, "flags": 6}]
    assert doc["initializers"] == {"table": "0x500", "functions": 9, "believed": 8, "refused": {"int3": 1}}
    assert "What it is for" not in json.dumps(doc)                    # the developers' words stay out


@pytest.mark.parametrize("wrong", [{"hash_": 5}, {"index": 0}, {"index": 2}])
def test_a_type_is_taken_whole_or_not_at_all(wrong):
    """The second of its settings has another name's hash or another place in the row, or is not built."""
    m = Made()
    m.type("A.B", [m.setting("One", 3), m.setting("Two", 3, **wrong)])
    with pytest.raises(SchemaError, match="setting 1 is built wrong"):
        types(*m.reader())
    m = Made()
    m.type("A.B", [m.setting("One", 3), lambda k: [None] * SETTING_SIZE])
    with pytest.raises(SchemaError, match="setting 1 is not built"):
        types(*m.reader())
    m = Made()
    m.type("A.B", [lambda k: [None] * SETTING_SIZE] * 2)
    assert types(*m.reader()) == []                                   # four pointers and a number of something else


def test_an_index_is_a_byte():
    m = Made()
    m.type("A.B", [m.setting(f"S{k}", 3) for k in range(258)])
    assert len(types(*m.reader())[0]["settings"]) == 258


def test_a_type_without_settings_lies_in_the_row_of_the_others():
    m = Made()
    m.type("Lone.Before", [])
    m.type("Next.Two", [], gap=8)
    m.type("Next.One", [])
    m.type("A.B", [m.setting("One", 3)])
    m.type("Next.Three", [])
    m.type("Lone.After", [], gap=8)
    assert [t["path"] for t in types(*m.reader())] == ["Next.Two", "Next.One", "A.B", "Next.Three"]


def test_a_parent_is_a_record_type():
    m = Made()
    m.type("A.B", [m.setting("One", 3)], parent=ROWS + 8)
    with pytest.raises(SchemaError, match="no record type"):
        types(*m.reader())


def test_what_is_no_record_type():
    """A path that is a sentence, and a name that is one."""
    for path, name in (("A, B", "B"), ("A.B", "B of C")):
        m = Made()
        m.type(path, [m.setting("One", 3)], name)
        assert types(*m.reader()) == []


def test_two_types_of_one_path_and_name():
    m = Made()
    for _ in range(2):
        m.type("A.B", [m.setting("One", 3)])
    with pytest.raises(SchemaError, match="one path and name"):
        m.read()


# -- enums -----------------------------------------------------------------------------------
def test_an_enum_and_its_values():
    m = Made()
    at = m.enum("EMood", [("None", 0), ("Angry", 4), ("Bad", -1)])
    m.enum("ENot", [("None", 0), ("Angry", 1)], wrong=("Angry",))     # a value whose hash is not its name's
    assert enums(*m.reader()) == [{"at": at, "name": "EMood", "values": [("None", 0), ("Angry", 4), ("Bad", -1)]}]
    m.enum("EMood", [("None", 0)])
    with pytest.raises(SchemaError, match="one name"):
        enums(*m.reader())


# -- settings --------------------------------------------------------------------------------
def test_what_a_settings_text_declares():
    assert parts("min=0.0f;max=1.0f") == {"min": 0.0, "max": 1.0}
    assert parts("type=EActions") == {"enum": "EActions"}
    assert parts("public Combat.Bool") == {"to": "Combat.Bool"} and parts("ValueNode") == {"to": "ValueNode"}
    assert parts("Flag1=PC|PC;Flag2=Orbis|(%s) Adds a console.") == {"bits": {"PC": 1, "Orbis": 2}}
    assert parts("min=0.0fmax=1.0f;CurveFloat;curve=Linear") == {"to": "CurveFloat"} and parts("") == {}


def test_a_settings_default():
    m = Made()
    m.enum("EMood", [("None", 0), ("Angry", 4), ("Furious", 4)])
    f, said = struct.pack, "type=EMood"
    fn = f("<Q", BASE + CODE)                                         # the function that names a value
    got = settings(m, m.setting("F", 2, f("<f", 2.5) + b"\1\2\3\4"), m.setting("I", 3, f("<i", -3)),
                   m.setting("Written", 3, "0x7FF"), m.setting("Mood", 3, fn + f("<i", 4), said),
                   m.setting("Odd", 3, fn + f("<i", 9), said), m.setting("Name", 5, "Angry", said),
                   m.setting("No", 1, "false"), m.setting("V", 8, f("<3f", 1, 2, 3)),
                   m.setting("C", 13, "0.5f", "CurveFloat;curve=Linear", ANY), m.setting("Path", 4, "Audio/Hit_1"),
                   m.setting("Prose", 4, "Put a name here"), m.setting("Empty", 4, ""), m.setting("Null", 4, bytes(8)),
                   m.setting("Blank", 13, "", "CurveFloat", ANY), m.setting("Half", 3, b"\1\2"))
    assert got == [{"name": "F", "type": "float", "default": 2.5}, {"name": "I", "type": "int", "default": -3},
                   {"name": "Written", "type": "int", "default": 0x7FF},
                   {"name": "Mood", "type": "int", "enum": "EMood", "default": "Angry"},
                   {"name": "Odd", "type": "int", "enum": "EMood", "default": 9},
                   {"name": "Name", "type": "enum", "enum": "EMood", "default": "Angry"},
                   {"name": "No", "type": "bool", "default": False},
                   {"name": "V", "type": "vector3", "default": [1.0, 2.0, 3.0]},
                   {"name": "C", "type": "float curve", "count": "any", "default": 0.5},
                   {"name": "Path", "type": "string", "default": "Audio/Hit_1"}, {"name": "Prose", "type": "string", "default": None},
                   {"name": "Empty", "type": "string", "default": ""}, {"name": "Null", "type": "string"},
                   {"name": "Blank", "type": "float curve", "count": "any"}, {"name": "Half", "type": "int"}]


def test_a_groups_bounds_are_no_settings():
    m = Made()
    assert settings(m, m.setting("BeginLooks", 4, "Its looks", "GROUP_BEGIN=Looks", flags=GROUP_BEGIN | 0x80),
                    m.setting("Size", 2, struct.pack("<f", 1)), m.setting("EndLooks", 4, "", flags=GROUP_END | 0x80)) == [
        {"name": "BeginLooks", "group": "begin"}, {"name": "Size", "type": "float", "default": 1.0},
        {"name": "EndLooks", "group": "end"}]


def test_a_setting_of_no_known_kind():
    m = Made()
    with pytest.raises(SchemaError, match="type 17"):
        settings(m, m.setting("One", 17))
    m = Made()
    with pytest.raises(SchemaError, match="no enum EGone"):
        settings(m, m.setting("One", 5, "None", "type=EGone"))


# -- the file, the builds, the report --------------------------------------------------------
def made():
    m = Made()
    m.enum("EMood", [("None", 0), ("Angry", 4)])
    m.type("A.B", [m.setting("One", 5, "Angry", "type=EMood"), m.setting("BeginX", 4, "", flags=GROUP_BEGIN)])
    m.type("A.C", [])
    return m.read()


def cat(name, doc):
    return {"build": {"name": name}, "classes": [], "schemas": doc}


def test_the_file_holds_what_was_read():
    doc = made()
    text = dump(doc, {"generator": "g", "build": {"name": "b"}})
    assert json.loads(text) == {"generator": "g", "build": {"name": "b"}, **json.loads(json.dumps(doc))}
    assert max(map(len, text.splitlines())) < 400 and len(text.splitlines()) == 12      # a line for each type and enum


def test_the_builds_must_declare_the_same():
    a, b = made(), made()
    for t in b["types"]:
        t.update(at="0x1", settings_at="0x2", function="0x3")         # each build has its own addresses
    a["types"][0]["settings"][0].update(getters=["0x10", "0x20"], element_getters=["0x30"])
    b["types"][0]["settings"][0].update(getters=["0x40"])                # and functions: a compiler folds or inlines some
    r = compare(a, b)
    assert r == {"types": 2, "settings": 2, "enums": 1, "values": 2, "getters": [3, 1], "differ": []}
    assert compare_lines(r)[1] == "| Functions that return one setting (each build's own) | 3 and 1 |"
    assert compare_builds(cat("x", a), cat("y", b))["agree"]
    b["types"][0]["settings"][0]["default"] = "None"
    b["enums"][0]["values"][1][1] = 5
    b["types"].pop()
    r = compare_builds(cat("x", a), cat("y", b))
    assert r["schemas"]["differ"] == ["A.B/B", "A.C/C", "EMood"] and not r["agree"]
    assert "3 of 2 (2 settings, 2 values) A.B/B, A.C/C, EMood" in compare_md(r)
    assert compare_lines(compare(a, a))[0].endswith("| 0 of 3 (2 settings, 2 values)  |")


def test_the_report_counts_them():
    doc = made()
    doc["types"][0]["settings"][0].update(getters=["0x10", "0x20"], element_getters=["0x30"])
    lines = "\n".join(report_lines(doc))
    assert "| Functions that return one setting (run on a record made up) | 2, and 1 that return one of its values |" in lines
    assert "| ... settings with one | 1 |" in lines
    assert "| Record types | 2, 1 of them without settings |" in lines and "| Enums | 1, 2 values |" in lines
    assert "not the bounds of a group | 1: enum 1 |" in lines and "table at 0x500 | 9 |" in lines


# -- the header ------------------------------------------------------------------------------
def test_the_enums_header():
    a, b = made(), made()
    b["enums"][0]["at"] = "0x999"
    a["enums"].append({"name": "EOnlyHere", "at": "0x1", "values": [["X", 1]]})
    for d in (a, b):
        d["enums"].append({"name": "eWords", "at": "0x2", "values": [["1_Pre", 0], ["nullptr", 1], ["DELETE", 2], ["Post", 3]]})
    text = emit_enums.enums_hpp({"steam-1": cat("steam-1", a), "gog-1": cat("gog-1", b)}, "steam-1", "// banner\n")
    assert f"// EMood, declared at Steam {a['enums'][0]['at']}, Gog 0x999; 1 setting of the database.\n" \
           "enum class EMood : int32 {\n    None = 0,\n    Angry = 4,\n};\n" in text
    assert "    _1_Pre = 0,\n    nullptr_ = 1,\n    DELETE_ = 2,\n    Post = 3,\n" in text
    assert "// eWords, declared at Steam 0x2, Gog 0x2.\n" in text and "EOnlyHere" not in text
    b["enums"][-1]["values"][3][1] = 4                                # another value on one build: not declared
    assert "eWords" not in emit_enums.enums_hpp({"steam-1": cat("s", a), "gog-1": cat("g", b)}, "steam-1", "")


# -- the committed data ----------------------------------------------------------------------
def _committed(build):
    path = os.path.join(ROOT, "data", build, "schemas.json")
    if not os.path.isfile(path):
        pytest.skip("not generated yet (python -m sdkgen all)")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def test_the_committed_builds_declare_one_database():
    a, b = _committed("steam-1.21"), _committed("gog-1.21")
    assert compare(a, b) == {"types": 3137, "settings": 27701, "enums": 400, "values": 3793, "getters": [10603, 10603], "differ": []}
    by = {(t["path"], t["name"]): t for t in a["types"]}
    named = {s["name"]: s for s in by["Interface.HUD.Widget", "HUDWidget"]["settings"]}
    assert {k: v for k, v in named["HUDStateConfig"].items() if k not in OWN} == {"name": "HUDStateConfig", "type": "record", "to": "Interface.HUD.StateConfig", "flags": 6}
    assert named["UseGameView"]["default"] is True
    actions = next(e["values"] for e in a["enums"] if e["name"] == "EActions")
    assert len(actions) == 377 and actions[:2] == [["None", 0], ["Forward", 1]]


def test_the_links_lead_to_record_types():
    """What the settings of type record and struct name is declared, by path or by name, but for three names
    the exe has no type of; none of type record leads to a struct's."""
    a = _committed("steam-1.21")
    paths, names = {t["path"]: t for t in a["types"]}, {t["name"]: t for t in a["types"]}
    links = [(s["type"], s.get("to")) for t in a["types"] for s in t["settings"] if s.get("type") in ("record", "struct")]
    assert len(links) == 11325
    assert {to for _k, to in links if to not in paths and to not in names} == {
        None, "FxKey", "Profile.Commandset", "Interface.CombatCritElementState"}
    assert not any(paths[to]["struct"] for kind, to in links if kind == "record" and to in paths)


def test_no_prose_is_committed():
    """Names, numbers and paths only: the developers' descriptions stay out of the repository."""
    words = re.compile(r"[\w ./\\-]*\Z")

    def texts(x):
        return [x] if isinstance(x, str) else [t for y in (x.values() if isinstance(x, dict) else x) for t in texts(y)] \
            if isinstance(x, (dict, list)) else []
    a = _committed("steam-1.21")
    every = texts(a["types"]) + texts(a["enums"])
    assert len(every) > 50000 and all(words.match(t) and t.count(" ") < 4 for t in every)


# -- the exes --------------------------------------------------------------------------------
@pytest.mark.parametrize("build", ["steam-1.21", "gog-1.21"])
def test_the_database_of_an_exe(begun, build):
    """The exe's initializers, run, give the committed data, all of it but the getters (test_getters.py)."""
    (pe, started, _quiet), doc = begun(build), _committed(build)
    with open(os.path.join(ROOT, "data", build, "arguments.json"), encoding="utf-8") as f:
        function = int(json.load(f)["properties"]["machinery"]["hash"], 16)
    got = json.loads(json.dumps(read(pe, started, function)))
    for t in doc["types"]:
        t["settings"] = [{k: v for k, v in s.items() if k not in GETTERS} for s in t["settings"]]
    assert got["types"] == doc["types"] and got["enums"] == doc["enums"]
    assert got["initializers"] == doc["initializers"]
