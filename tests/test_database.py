# SPDX-License-Identifier: MIT
"""The game's database in memory (sdkgen/database.py, roadmap 3.15 step 4): on a small image that has the parts the
reader looks for, a list of modules, a binder, a lookup and a manager, made by hand; the committed data; both exes."""

import copy
import json
import os
import struct
from collections import Counter

import pytest

from sdkgen import database
from sdkgen.catalog import compare as compare_builds, compare_md
from sdkgen.database import (BOUND, CATEGORY, DATABASE, DESCRIPTOR, MADE, OUT, PASSED, RECORD, UNBOUND, After, DatabaseError,
                             Made, Module, agree, binder, compare_line, dump, finds, finds_record, hasher, kept, listed, lookup, manager,
                             modules, read, report_lines)
from sdkgen.emulate import EmuError
from sdkgen.schemas import SETTING_SIZE
from sdkgen.startup import Memory
from made_records import Laid, On, once
from test_getters import rows_of
from test_schemas import HASH, hashed
from test_startup import BASE, CONST, DATA, RET, image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]

# category* find(database* db, uint32* hash): the category whose hash (+0x50) it is, one after another (+0x48, +0x50)
FIND = "4885C9742B448B49484533C0453BC1731F448B12488B5150418BC0486BC0584803C244395050740A41FFC0453BC172E833C0C3"
# void bind(char* name, database* db, module* table), compiled from C: the module of that name (0x18 bytes each); its
# types, by the function at +8; for each category the type of its path (+0x20 of the type, +8 of the category), stored at
# the category's +0x20; and for each setting (0x48 bytes) of the type its state (+0x30), unless it is 1 already: 2 where the
# first record's descriptor in that place has its hash and its type, else 1
BIND = ("48895C24185556574883EC20488BEA4C8BD94D8B084D8BD3418A0184C0741A418A02413801751949FFC149FFC2418A0184C075EB418A0AEB03"
        "418A0B3AC174064983C018EBCC488D542448488D4C244041FF500833C93B4D480F83C20000004C8B4424488BC1486BF85848037D504533C9E995"
        "0000004F8B1CC8488B57084D8B5320418A0284C0740F8A02413802757849FFC248FFC2EBEA448A12413AC275684C895F2033D24C8B442448EB52"
        "4B8B04C84C8D1CD2448BD2488B1842837CDB3001743A488B47384D03D24C8B4008428B44DB20433904D07515430FB644D00A83E03F423B44DB24"
        "B8020000007405B801000000428944DB304C8B442448FFC24B8B04C83B500872A541FFC1443B4C24400F8260FFFFFFFFC13B4D480F8243FFFFFF"
        "488B5C24504883C4205F5E5DC3")
STOP = BIND.replace("428944DB30", "9090909090")          # stores no setting's state
TYPES = [("Quest.Quest", ["bool", "int"]), ("Combat.Hit", ["float", "record", "enum"]), ("Lone", ["string", "string"]),
         ("Wide", ["int"] * 7), ("Ui.Row", ["bool", "text"])]
NUMBER = database.NUMBER
OBJECT, HELD = DATA + 0x10, 0x18                         # the manager, and where in it the database's address is
SLOTS, GLOBALS, ROWS, SETTINGS = DATA + 0x100, DATA + 0x200, DATA + 0x800, DATA + 0x1000
CATEGORIES = [f"Cat/{i:03}" for i in range(database.LEAST)]


class Game:
    """The small image. `of`: which types each module lists; what a test changes is a function's code or the data."""

    def __init__(self, of=((0, 1, 2, 3), (4,), ()), names=("GameDatabase", "FXDB", "Tool"), functions=None, categories=CATEGORIES, tables=1):
        self.const, self.data, self.memory = bytearray(8), bytearray(0x1000), Memory()
        self.texts = {}
        for i, (path, kinds) in enumerate(TYPES):
            at = SETTINGS + 0x200 * i
            row = struct.pack("<8Q", BASE + at, len(kinds), self.text(path.split(".")[-1]), 0, self.text(path), 0, 0, 0)
            self.data[ROWS - DATA + 0x40 * i:ROWS - DATA + 0x40 * i + 0x40] = row
            for k, kind in enumerate(kinds):             # the settings are what the initializers leave
                held = bytes(0x20) + struct.pack("<4I", hashed(f"S{k}"), NUMBER[kind], 1, 0) + bytes(0x18)
                for j, ch in enumerate(held):
                    self.memory.put(at + 0x48 * k + j, ch)
        self.table = DATA + 0x700
        code = {"hash": [HASH.hex()], "find": [FIND], "enums": [RET], "bind": [BIND], "binder": [("4C8D05", self.table), ("E9", "bind")]}
        for m, held in enumerate(of):
            code[f"types{m}"] = self.lists(SLOTS + 0x40 * m, held)
        code["keeper"] = self.keeps(categories)
        code["other"] = [RET]
        self.vtable = CONST + self.room(bytes(8 * 6))
        code["setup"] = [("488D05", self.vtable), "33C9", ("488905", OBJECT), RET]
        code["tear"] = [("488D0D", self.vtable), "C3"]
        code.update({n: f(self) if callable(f) else f for n, f in (functions or {}).items()})
        for n in names:
            self.text(n)
        self.pe, self.sym = image(code, const=bytes(0x1800), data=bytes(0x2000))
        for m, n in enumerate(names):
            self.ptr(self.data, self.table - DATA + 0x18 * m, self.texts[n], BASE + self.sym[f"types{m}"], BASE + self.sym["enums"])
        self.ptr(self.const, self.vtable - CONST, *[BASE + self.sym[n] for n in ("other", "other", "enums", "keeper")])
        rows_of(self.pe, self.sym, self.sym)
        self.seal()

    def room(self, data):
        self.const += bytes(-len(self.const) % 8)
        at = len(self.const)
        self.const += data
        return at

    def text(self, s):
        if s not in self.texts:
            self.texts[s] = BASE + CONST + self.room(s.encode() + b"\0")
        return self.texts[s]

    @staticmethod
    def ptr(part, at, *values):
        struct.pack_into(f"<{len(values)}Q", part, at, *values)

    def seal(self):
        """The image's bytes as they now stand."""
        code = self.pe.sections[0].vsize
        assert len(self.const) <= 0x1800 and code <= 0x3000
        self.pe.data = self.pe.data[:code] + bytes(self.const).ljust(0x1800, b"\0") + bytes(self.data).ljust(0x2000, b"\0")
        return self

    @staticmethod
    def lists(slots, held):
        """void types(uint32* count, type*** row): fills the row, returns it."""
        out = [x for k, i in enumerate(held) for x in (("488D05", ROWS + 0x40 * i), ("488905", slots + 8 * k))]
        return out + [f"C701{len(held):02X}000000", ("488D05", slots), "488902", RET]

    def keeps(self, categories, find="find", seed="4533C0", off=HELD, repeat=()):
        """void keep(manager* this): each category by its name, kept in a global of its own."""
        out = ["4155", "4883EC40", f"4C8B69{off:02X}"]                                 # r13 = the database
        for k, name in list(enumerate(categories)) + list(repeat):
            out += [("488D0D", self.text(name) - BASE), seed, ("E8", "hash"), "89442430", "4D8BDD", "488D442430",
                    "488BD0", "498BCB", ("E8", find), ("488905", GLOBALS + 8 * k), "4885C0", "7500"]
        return out + ["4883C440", "415D", RET]

    def types(self):
        """The record types as schemas.json has them."""
        return [{"path": p, "name": p.split(".")[-1], "at": f"{ROWS + 0x40 * i:#x}", "settings_at": f"{SETTINGS + 0x200 * i:#x}",
                 "parent": None, "settings": [{"name": f"S{k}", "type": t, "flags": 0} for k, t in enumerate(kinds)]}
                for i, (p, kinds) in enumerate(TYPES)]

    def at(self, name):
        return self.sym[name]


AT = frozenset(ROWS + 0x40 * i for i in range(len(TYPES)))
QUIET = frozenset()


def read_game(g, types=None):
    return read(g.pe, g.memory, QUIET, g.at("hash"), types or g.types())


# -- the whole ---------------------------------------------------------------------------------
def test_the_database_is_read_from_a_small_image():
    g = Game()
    doc = read_game(g)
    assert doc == {
        "database": f"{OBJECT + HELD:#x}", "manager": f"{OBJECT:#x}",
        "hash": {"at": f"{g.at('hash'):#x}", "classes": list(range(0x20, 0x7F))},
        "find": f"{g.at('find'):#x}", "bind": f"{g.at('binder'):#x}", "modules_at": f"{g.table:#x}",
        "modules": [{"name": n, "types_at": f"{g.at(f'types{m}'):#x}", "enums_at": f"{g.at('enums'):#x}", "types": t} for m, (n, t) in enumerate((
            ("GameDatabase", ["Quest.Quest/Quest", "Combat.Hit/Hit", "Lone/Lone", "Wide/Wide"]), ("FXDB", ["Ui.Row/Row"]), ("Tool", [])))],
        "kept_by": f"{g.at('keeper'):#x}", "categories": {n: f"{GLOBALS + 8 * k:#x}" for k, n in enumerate(CATEGORIES)}, "read_as": {}}
    text = dump(doc, {"generator": "g", "build": "b"})
    assert json.loads(text) == {"generator": "g", "build": "b", **doc} and '\n  "Cat/007": ' in text


# -- the modules -------------------------------------------------------------------------------
def test_a_modules_list_is_what_its_function_returns():
    """Not what its code names: a function that fills three slots and says it has two has two."""
    g = Game(functions={"types1": Game.lists(SLOTS + 0x40, (4, 0, 1))[:-4] + ["C70102000000", ("488D05", SLOTS + 0x40), "488902", RET],
                        "more": [("488D05", ROWS + 0x20), ("488905", SLOTS + 0x100), RET]})                # what it stores is no type
    assert listed(g.pe, AT) == {SLOTS + 8 * i: ROWS + 0x40 * i for i in range(4)} | {SLOTS + 0x40 + 8 * k: ROWS + 0x40 * i for k, i in enumerate((4, 0, 1))}
    table, got = modules(g.pe, g.memory, QUIET, AT)
    assert table == g.table and [(m.name, len(m.types)) for m in got] == [("GameDatabase", 4), ("FXDB", 2), ("Tool", 0)]
    assert got[1].types == [ROWS + 0x100, ROWS]


def test_a_modules_list_holds_record_types_only():
    """A list with a place that is none: the table is not believed."""
    g = Game(functions={"types2": [("488D05", ROWS + 0x20), ("488905", SLOTS + 0x80), "C70101000000", ("488D05", SLOTS + 0x80), "488902", RET]})
    with pytest.raises(DatabaseError, match="Tool: its types are not known"):
        modules(g.pe, g.memory, QUIET, AT)
    g = Game(functions={"types2": ["CC"]})               # nor where its function does not end
    with pytest.raises(DatabaseError, match="Tool: its types are not known"):
        modules(g.pe, g.memory, QUIET, AT)


def test_the_table_of_modules_ends_where_a_row_is_none():
    g = Game()
    g.ptr(g.data, g.table - DATA + 0x18 * 3, g.texts["Tool"], BASE + g.at("types1"), BASE + DATA)     # its third is no code
    with pytest.raises(DatabaseError, match="more than one table"):                                   # a list no row holds
        modules(g.seal().pe, g.memory, QUIET, AT)
    g.ptr(g.data, g.table - DATA + 0x18 * 3 + 8, BASE + g.at("other"))
    assert len(modules(g.seal().pe, g.memory, QUIET, AT)[1]) == 3
    g.ptr(g.data, g.table - DATA + 0x90, BASE + g.at("types1"))                                       # the same list elsewhere
    with pytest.raises(DatabaseError, match="more than one table"):
        modules(g.seal().pe, g.memory, QUIET, AT)
    g = Game()
    g.ptr(g.data, g.table - DATA, *[0] * 9)
    with pytest.raises(DatabaseError, match="no table"):
        modules(g.seal().pe, g.memory, QUIET, AT)


# -- the binder --------------------------------------------------------------------------------
def bound(g, module=0, types=None):
    table, got = modules(g.pe, g.memory, QUIET, AT)
    samples = database._samples(types or g.types(), got[module], hashed)
    return binder(g.pe, g.memory, QUIET, hashed, table, got[module], samples)


def test_the_binder_is_the_function_that_stores_the_types_and_the_states():
    g = Game(functions={"names": lambda g: [("488D05", g.table), RET]})                # it too loads the table
    assert bound(g) == g.at("binder") == bound(g, 1)
    for wrong in (STOP, BIND.replace("4C895F20", "90909090"), BIND.replace("83E03F", "33C090"), RET):
        with pytest.raises(DatabaseError, match="0 functions"):
            bound(Game(functions={"bind": [wrong]}))
    with pytest.raises(DatabaseError, match="2 functions"):
        bound(Game(functions={"twin": lambda g: [("4C8D05", g.table), ("E9", "bind")]}))


def test_the_binder_must_know_a_record_that_lays_a_setting_out_otherwise():
    """One that finds every setting bound, whatever the record holds, is none."""
    with pytest.raises(DatabaseError, match="0 functions"):
        bound(Game(functions={"bind": [BIND.replace("B801000000428944", "B802000000428944")]}))


def test_what_the_binder_is_tried_on():
    """Types of the module, of two to six settings, without a parent, a group's bounds or a setting it passes over."""
    g = Game()
    types = g.types()
    got = modules(g.pe, g.memory, QUIET, AT)[1]
    assert [s["path"] for s in database._samples(types, got[0], hashed)] == ["Quest.Quest", "Combat.Hit", "Lone"]
    types[0]["parent"], types[1]["settings"][0]["flags"] = "Lone/Lone", PASSED & 0x80
    types[2]["settings"][0] = {"name": "S0", "group": "begin"}
    assert database._samples(types, got[0], hashed) == []
    types = g.types()
    types[1]["settings"][1]["count"], types[1]["settings"][2]["count"] = "any", 3
    assert database._samples(types, got[0], hashed)[1]["rows"] == [
        (hashed("S0"), NUMBER["float"], 1), (hashed("S1"), NUMBER["record"], 1), (hashed("S2"), NUMBER["enum"], 3)]


# -- the lookup and the kept categories --------------------------------------------------------
def test_the_lookup_is_tried():
    """It must find each category made up, none it does not have, and none in no database."""
    names = ["Nothing", "Quest/Quests", "A", "Zz"]
    for code, good in ((FIND, True), (FIND.replace("33C0C3", "90C3"), False), (FIND.replace("44395050", "44395028"), False),
                       (FIND.replace("4885C9742B", "9090909090"), False),
                       (FIND.replace("742B", "742E").replace("33C0C3", "9090C333C0C3"), False)):          # the last where it has none
        g = Game(functions={"find": [code]})
        assert finds(g.pe, g.memory, QUIET, hashed, g.at("find"), names) is good


# rax = the record of the category rdx whose hash the reference rcx begins with, one after another
BY_HASH = "33C0" "4885D2" "7421" "448B01" "448B4A28" "488B4238" "4585C9" "740F" "443B4004" "740B" "4883C028" "41FFC9" "EBEC" "33C0" "C3"


def test_a_function_that_finds_a_record():
    """By the reference's first hash, among the category's records: each of them, none it does not have, and none in no category."""
    for code, good in ((BY_HASH, True), (BY_HASH.replace("448B01", "448B4104").replace("7421", "7422"), False),       # by the category's hash
                       (BY_HASH.replace("33C0C3", "90C3").replace("740F", "740E"), False),            # past the last where it has none
                       (BY_HASH.replace("4885D27421", "9090909090"), False), ("33C0C3", False),       # null read; never one
                       (BY_HASH.replace("443B4004", "443B4000"), False), ("488B423883784800C3", False), ("CC", False)):
        g = Game(functions={"by": [code]})
        assert finds_record(g.pe, g.at("by")) is good, code
    assert not finds_record(Game().pe, Game().at("find")), "a category's name's"


def test_the_function_that_keeps_the_categories():
    g = Game()
    assert lookup(g.pe) == (g.at("keeper"), g.at("find"))
    with pytest.raises(DatabaseError, match="0 functions keep"):
        lookup(Game(categories=CATEGORIES[1:]).pe)
    with pytest.raises(DatabaseError, match="2 functions keep"):
        lookup(Game(functions={"again": lambda g: g.keeps(CATEGORIES)}).pe)


def keeping(g):
    return kept(g.pe, g.memory, QUIET, g.at("keeper"), g.at("hash"), hashed, g.at("find"))


def test_a_category_is_kept_where_the_function_stores_what_it_finds():
    """Run, whatever the code's shape: the database's place in the manager, a name looked up twice, one never stored."""
    off, got = keeping(Game())
    assert off == HELD and got == {n: GLOBALS + 8 * k for k, n in enumerate(CATEGORIES)}
    assert keeping(Game(functions={"keeper": lambda g: g.keeps(CATEGORIES, off=0x28)}))[0] == 0x28
    again = keeping(Game(functions={"keeper": lambda g: g.keeps(CATEGORIES, repeat=[(120, CATEGORIES[3])])}))[1]
    assert again[CATEGORIES[3]] == GLOBALS + 8 * 120 and len(again) == len(CATEGORIES)
    with pytest.raises(DatabaseError, match="101 categories of 1 databases are looked up, 100 kept"):
        keeping(Game(functions={"keeper": lambda g: g.keeps(CATEGORIES, repeat=[(3, "Else")])}))


def test_a_category_is_asked_for_by_the_hash_of_its_name():
    """A hash the function made with a seed is no name's."""
    with pytest.raises(EmuError, match="another hash"):
        keeping(Game(functions={"keeper": lambda g: g.keeps(CATEGORIES, seed="4C8BC1")}))


def test_the_manager_is_the_object_whose_table_has_the_function():
    g = Game()
    assert manager(g.pe, g.at("keeper")) == OBJECT
    with pytest.raises(DatabaseError, match="0 objects"):
        manager(Game(functions={"setup": lambda g: [("488D05", g.vtable), "33C9", ("48890D", OBJECT), RET]}).pe, g.at("keeper"))
    with pytest.raises(DatabaseError, match="2 objects"):
        manager(Game(functions={"tear": lambda g: [("488D0D", g.vtable), ("48890D", OBJECT + 8), RET]}).pe, g.at("keeper"))


# -- a function in the memory the initializers left --------------------------------------------
def test_a_function_runs_in_the_memory_the_initializers_left():
    """What they left comes before the file's bytes, and what the function itself stores before both."""
    g = Game(functions={"main": [("8B05", DATA + 0x80), ("C705", DATA + 0x80, "05000000"), ("0305", DATA + 0x80), RET]})
    for i, ch in enumerate(struct.pack("<I", 40)):
        g.memory.put(DATA + 0x80 + i, ch)
    p = After(g.pe, g.memory, QUIET, {})
    p.call(g.at("main"))
    assert p.reg["rax"] == 45


def test_names_are_compared_without_their_case():
    """_stricmp, an import; and the stack's lowest page, which a function with a large frame reads."""
    name = b"\0\0_stricmp\0"
    for a, b, want in (("AbC", "aBc", 0), ("abd", "ABC", 1), ("ab", "ABC", 0xFFFFFFFF)):
        g = Game(functions={"main": lambda g: [("488D0D", g.text(a) - BASE), ("488D15", g.text(b) - BASE), "4883EC28",
                                               ("FF15", DATA + 0x90), "4883C428", RET],
                            "limit": ["65488B042510000000", RET]})
        g.ptr(g.data, 0x90, CONST + g.room(name))
        p = After(g.seal().pe, g.memory, QUIET, {})
        p.call(g.at("main"))
        assert p.reg["rax"] == want
    p = After(g.pe, g.memory, QUIET, {})
    p.call(g.at("limit"))
    assert p.reg["rax"] == 0


# -- the database made up ----------------------------------------------------------------------
def test_a_made_up_database_is_laid_out_as_the_headers_say():
    made = Made([(n, p, r, c) for n, p, r, c in sorted((("Z", "Quest.Quest", [(9, 1, 1), (4, 10, 2)], sorted(("One", "Two"), key=hashed, reverse=True)),
                                                        ("A/B", "X", [], [])), key=lambda c: hashed(c[0]), reverse=True)], hashed)      # given in the other order
    mem = {}
    for at, data in made.blocks:
        mem.update((at + i, ch) for i, ch in enumerate(data))

    def u(at, n):
        return int.from_bytes(bytes(mem[at + i] for i in range(n)), "little")

    def text(at):
        return bytes(iter(lambda c=iter(range(99)): mem[at + next(c)], 0)).decode()
    first = u(MADE + DATABASE["categories"], 8)
    assert u(MADE + DATABASE["count"], 4) == 2 and made.categories == {n: first + 0x58 * i for i, n in enumerate(sorted(("Z", "A/B"), key=hashed))}
    z = made.categories["Z"]
    assert text(u(z + CATEGORY["name"], 8)) == "Z" and text(u(z + CATEGORY["path"], 8)) == "Quest.Quest"
    assert u(z + CATEGORY["records"], 4) == 2 and u(z + CATEGORY["database"], 8) == MADE and u(z + CATEGORY["hash"], 4) == hashed("Z")
    home = u(z + CATEGORY["first_record"], 8)
    assert [made.records["Z", n] for n in sorted(("One", "Two"), key=hashed)] == [home, home + RECORD["size"]]
    one = made.records["Z", "One"]
    assert u(one + RECORD["flags"], 1) == 2 and (u(one, 1), u(one + RECORD["hash"], 4), u(one + RECORD["category"], 8), text(u(one + RECORD["name"], 8))) == (2, hashed("One"), z, "One")
    rows = u(one + RECORD["descriptors"], 8)
    got = [tuple(u(rows + 16 * i + DESCRIPTOR[k], n) for k, n in (("hash", 4), ("sorted", 4), ("own", 1), ("place", 1), ("type", 1), ("count", 2), ("first", 2)))
           for i in range(2)]
    assert got == [(9, 4, 0, 1, 1, 1, 0), (4, 9, 1, 0, 10, 2, 8)]


# -- what is said of it ------------------------------------------------------------------------
def test_the_builds_must_hold_the_same():
    a = read_game(Game())
    b = copy.deepcopy(a)
    b.update(database=f"{int(a['database'], 16) + 64:#x}", manager=f"{int(a['manager'], 16) + 64:#x}", find="0x1", bind="0x2", kept_by="0x3")
    b["categories"] = {n: "0x1" for n in b["categories"]}
    b["modules"][0]["types_at"] = "0x5"
    assert agree(a, b) and "alike: 3 modules, 5 types, 100 categories" in compare_line(a, b)
    for change in (lambda d: d.update(database=a["database"]), lambda d: d["categories"].pop("Cat/001"),
                   lambda d: d["modules"][0]["types"].reverse(), lambda d: d["modules"][1].update(name="F"),
                   lambda d: d["hash"]["classes"].reverse()):
        c = copy.deepcopy(b)
        change(c)
        assert not agree(a, c) and "DIFFER" in compare_line(a, c)


def test_the_report_counts_the_modules():
    g = Game(of=((0, 1, 2), (4,), ()))
    text = "\n".join(report_lines(read_game(g), g.types()))
    assert "GameDatabase 3, FXDB 1, Tool 0; 1 types are in none. 100 categories" in text and f"`[{OBJECT + HELD:#x}]`" in text


def test_a_name_is_hashed_as_the_exe_does():
    of = hasher({"hash": {"classes": list(range(0x20, 0x7F))}})
    assert of("Quest/Quests") == hashed("Quest/Quests")


# -- the committed data ------------------------------------------------------------------------
def committed(build):
    with open(os.path.join(ROOT, "data", build, "database.json"), encoding="utf-8") as f:
        doc = json.load(f)
    with open(os.path.join(ROOT, "data", build, "schemas.json"), encoding="utf-8") as f:
        return doc, json.load(f)["types"]


def test_the_committed_builds_hold_one_database():
    """Six modules, whose lists are the record types the initializers build (schemas.py) but three: two readings of the
    exe, one through the memory and one through the functions, say the same."""
    (steam, types), (gog, _t) = map(committed, BUILDS)
    assert agree(steam, gog)
    assert [(m["name"], len(m["types"])) for m in steam["modules"]] == [
        ("GameDatabase", 2687), ("ToolDB", 24), ("FXDB", 50), ("BlendDB", 375), ("BehaviorOptionsDB", 15), ("ObjectPropertyDB", 0)]
    every, held = {f"{t['path']}/{t['name']}" for t in types}, {t for m in steam["modules"] for t in m["types"]}
    assert len(every) == 3137 and every - held == {f"Interface.TutorialMenu.Tutorial{n}Data/Tutorial{n}Data" for n in ("Equipment", "Hierarchy", "ZoneMap")}
    assert held <= every and len(steam["categories"]) == 1260 and "Quest/Quests" in steam["categories"]
    assert (steam["database"], gog["database"]) == ("0x2a68368", "0x2a89688")
    hash_of = hasher(steam)
    assert hash_of("AddToWorldEditList") == 0x1CB01E2E == hash_of("addtoworldeditlist")
    assert len({hash_of(n) for n in steam["categories"]}) == 1260


def test_the_comparison_reports_the_database():
    cats = []
    for b in BUILDS:
        doc, _types = committed(b)
        cats.append({"build": {"name": b}, "classes": [], "database": doc})
    r = compare_builds(*cats)
    assert "alike: 6 modules, 3151 types, 1260 categories" in r["database"] and r["database"] in compare_md(r)
    assert r["agree"]
    cats[1]["database"]["categories"].popitem()
    assert not compare_builds(*cats)["agree"]


# -- the exes ----------------------------------------------------------------------------------
@pytest.mark.parametrize("build", BUILDS)
def test_the_exe_gives_the_committed_database(begun, build):
    pe, started, quiet = begun(build)
    doc, types = committed(build)
    got = read(pe, started.memory, quiet, int(doc["hash"]["at"], 16), types)
    assert got == {k: v for k, v in {**doc, "read_as": {}}.items() if k not in ("generator", "build")}, "read_as is categories.py's part"


RECORD_OF = {"steam-1.21": 0x278510, "gog-1.21": 0x2B5AB8}         # record* of(category*, uint32* hash)
SEARCH = {"steam-1.21": 0x25180C, "gog-1.21": 0x10D754}            # descriptor* of(record*, uint32* hash): item 3.6's `lookup`


@pytest.mark.parametrize("build", BUILDS)
def test_the_game_reads_made_up_records_as_the_headers_do(begun, build):
    """The game's own code, on records made up byte by byte, with which the structs of include/sow/db/ agree too
    (test_emit_db.py): it finds a record in its category, and each of its getters returns the value that was put there,
    by the setting's index, and, where a setting has none, by its hash, in descriptors that lie in the hashes' order.
    Its search for a setting, which shows that a pointer leads to a record (recordtypes.py), finds each of them."""
    pe, started, quiet = begun(build)
    doc, types = committed(build)
    with open(os.path.join(ROOT, "data", build, "schemas.json"), encoding="utf-8") as f:
        enums = {e["name"]: e["values"] for e in json.load(f)["enums"]}
    asked = [t for t in types if any("getters" in s or "element_getters" in s for s in t["settings"])]
    insns, wrong, runs = {}, [], 0
    for state, by_hash in ((BOUND, False), (UNBOUND, True)):
        held = Laid(asked, enums, hasher(doc), way=int(by_hash), by_hash=by_hash)

        def call(f, rcx, rdx, *more):
            p = On(pe, started.memory, quiet, insns, held.mem)
            for at, data in more:
                p.put_bytes(at, data)
            p.reg.update(rcx=rcx, rdx=rdx)
            p.call(f, 1 << 18)
            return p
        for t in asked[::40]:
            for name in ("Full", "None", "Else"):
                p = call(RECORD_OF[build], held.places[held.key(t)], OUT, (OUT, struct.pack("<I", hasher(doc)(name))))
                assert p.reg["rax"] == held.places.get((held.key(t), name), 0)
            for name in [*once(t), "NoSuchSetting"]:
                h = hasher(doc)(name)
                p = call(SEARCH[build], held.places[held.key(t), "Full"], OUT, (OUT, struct.pack("<I", h)))
                at = p.reg["rax"]
                assert at and p.load(at, 4) == h if name in once(t) else at == 0, name
        for t in asked:
            for name, i in once(t).items():
                s, values = t["settings"][i], held.values[held.key(t), name]
                row = pe.image_base + int(t["settings_at"], 16) + SETTING_SIZE * i
                for f, j in [(f, 0) for f in s.get("getters", ())] + [(f, j) for f in s.get("element_getters", ()) for j in range(len(values))]:
                    got = call(int(f, 16), held.places[held.key(t), "Full"], j, (row + 0x30, struct.pack("<I", state))).result(s["type"])
                    runs += 1
                    if got != values[j]:
                        wrong.append((held.key(t), name, f, j, got, values[j]))
    assert not wrong, wrong[:5]
    assert runs == 21994


CURVES_READ = {"steam-1.21": 0x70850C, "gog-1.21": 0x4F7C18}


@pytest.mark.parametrize("build", BUILDS)
def test_the_game_reads_the_keys_of_a_curve_as_the_headers_do(begun, build):
    """One function (a material's) compares every key of its curves, of all five kinds, with the first. How it addresses
    them: the 4 bytes at +8 and 8 a key where a value is a float, an int or how far a texture's path lies; by address, 8 a
    key, where a color; 16 a key where a vector. Each of the five loops ends at the count at the curve's start."""
    pe = begun(build)[0]
    at, end = pe.function_of(CURVES_READ[build])[:2]
    code = list(After(pe, Memory(), QUIET, {}).md.disasm(pe.read(at, end - at), at))
    keyed = Counter((i.mnemonic == "lea", o.size, o.mem.scale, o.mem.disp) for i in code for o in i.operands if o.type == 3 and o.mem.index)
    assert keyed == {(False, 4, 8, 8): 3, (True, 8, 8, 0): 1, (False, 8, 8, 0): 2}               # the last: its own list of curves
    assert [i.operands[1].imm for i in code if i.mnemonic == "shl"] == [4]
    first = [o for i in code if i.mnemonic == "cmp" and i.operands[0].type == 1 for o in i.operands[1:] if o.type == 3 and o.size == 4]
    assert sum(not o.mem.index and o.mem.disp == 0 for o in first) == 5
