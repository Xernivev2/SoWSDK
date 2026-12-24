# SPDX-License-Identifier: MIT
"""The database's categories in the game's code (sdkgen/categories.py, roadmap 3.21): which functions find a record, which
give one of one category, what its records are handed to, on small hand-assembled functions; the types; the committed data."""

import collections
import json
import os
import types

import pytest

from sdkgen import categories, objwalk
from sdkgen.categories import ANY, FIRST, Finding, Found, Hands, Names, as_settings, handed_on, looks, only, rows, searches, types_of, words
from sdkgen.flowgraph import FlowGraph
from sdkgen.objwalk import KEPT, Looks, ObjWalks, Reach, record_of
from sdkgen.recordtypes import Types
from test_setnames import made
from test_startup import CONST, DATA, RET, image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]
QUESTS, ITEMS = DATA + 0x10, DATA + 0x18                                # the globals that hold two categories

# -- the functions, hand-assembled ---------------------------------------------------------------------
# rax = the record of r8d that begin at rcx whose hash rdx leads to, one after another
SEARCH = "4585C0" "7410" "8B02" "394104" "740C" "4883C128" "41FFC8" "75F2" "33C0C3" "488BC1C3"
IN, OUT = ["53", "4883EC20", "488BD9"], ["4883C420", "5B", RET]         # rbx = the object
QUEST = [("488B0D", QUESTS), ("488D15", CONST)]                         # rcx = the quests, rdx = a hash
CODE = {
    "search": [SEARCH],
    # rax = the record of the category rcx whose hash rdx leads to; the same of the category an object's +0x10 leads to
    "find": ["448B4128", "488B4938", ("E8", "search"), RET], "of_its": ["488B4910", ("E9", "find")],
    "quest": ["4883EC28", *QUEST, ("E8", "find"), "4883C428", RET],     # one of the quests, whichever
    "again": ["4883EC28", ("E8", "quest"), "4883C428", RET],
    "either": ["4883EC28", "84C9", "7407", ("488B0D", QUESTS), "EB07", ("488B0D", ITEMS), ("488D15", CONST), ("E8", "find"), "4883C428", RET],
    "one_of_two": ["4883EC28", "84C9", "740A", ("E8", "quest"), "4883C428", RET, ("488B0D", ITEMS), ("488D15", CONST), ("E8", "find"), "4883C428", RET],
    "or_null": ["4883EC28", "84C9", "740A", ("E8", "quest"), "4883C428", RET, "33C0", "4883C428", RET],
    "keeps": [*IN, ("E8", "quest"), "48894320", "33C0", *OUT],          # [this + 0x20] = it
    "careful": [*IN, "33C0", "84D2", "7405", ("E8", "quest"), "48894320", "33C0", *OUT],        # ... or null
    "by_hand": [*IN, ("488B05", QUESTS), "488B4038", "4883C028", "48894328", "33C0", *OUT],     # [this + 0x28] = the second of them
    **{n: [*IN, ("488B05", QUESTS), "488B4038", "488D0C92", body, "48894330", "33C0", *OUT] for n, body in {        # [this + 0x30] = the one of a number
        "by_lea": "488D04C8", "by_index": "488D0401", "by_added": "4801C8", "to_added": "4801C1488BC1", "a_place": "488D44C808", "past": "4883C008"}.items()},
    "asks": ["4883EC28", ("E8", "quest"), "488BC8", ("E8", "getter"), "4883C428", RET],
    "tells": ["4883EC28", ("E8", "quest"), "488BD0", ("E8", "passes"), "4883C428", RET],
    "passes": ["488BCA", ("E9", "getter")],                             # its second on to the getter, as the first
    "second": ["4883EC28", ("E8", "quest"), "488BD0", ("E8", "getter"), "4883C428", RET],
    "whole": [("488B0D", QUESTS), ("E9", "eats")], "eats": ["8B4128", RET],       # the category itself handed on; how many it has
    "getter": ["8B01", RET],
    "sets": ["48895120", RET], "sets_low": ["895120", RET], "sets_on": ["4883EC28", ("E8", "sets"), "4883C428", RET],          # [this + 0x20] = its second
    "sets_other": ["498BD0", ("E9", "sets")], "puts": ["48895130", RET],                   # ... its third; [this + 0x30] = its second
}


@pytest.fixture(scope="module")
def code():
    reader, sym = made(CODE, const=bytes(0x10), data=bytes(0x40))
    calls = {n: [s for s, body in CODE.items() if any(isinstance(x, tuple) and x[1] == n for x in body)] for n in CODE}
    names = {a: n for n, a in sym.items()}
    fg = FlowGraph(reader)

    def walks(kind, how, settings):
        return kind(reader, fg, settings=settings, looks=how)
    kept = {QUESTS: "Quest/Quests", ITEMS: "Inventory/Items"}
    users = [n for n, body in CODE.items() if any(isinstance(x, tuple) and x[1] in kept for x in body)]
    how, gives = looks(reader.pe, kept, [sym[n] for n in users], lambda t: [sym[c] for c in calls[names[t]]], walks)
    return types.SimpleNamespace(reader=reader, sym=sym, names=names, walks=walks, kept=kept, how=how, gives=gives)


# -- what finds a record -------------------------------------------------------------------------------
def test_a_search_is_tried():
    """Each of the records it is given, none for a hash they do not have, none where there are none."""
    for body, good in ((SEARCH, True), (SEARCH.replace("394104", "394100"), False), (SEARCH.replace("4883C128", "4883C120"), False),
                       (SEARCH.replace("4585C07410", "9090909090"), False), (SEARCH.replace("33C0C3", "90C390"), False), ("33C0C3", False), ("CC", False)):
        pe, sym = image({"search": [body]})
        assert searches(pe, sym["search"]) is good, body


def test_the_finders_and_what_they_are_handed(code):
    """The search is handed the first record; what hands a category's on to it is a finder too, by the way there from its parameter."""
    assert {code.names[f]: way for f, way in code.how.finders.items()} == {"search": (0, ()), "find": (0, (FIRST,)), "of_its": (0, (0x10, FIRST))}
    assert code.how.kept == code.kept


def test_the_functions_that_give_a_record(code):
    """Of one category, whichever record it is, through each other, or null; one that takes either category's, or gives one of each, gives no one's."""
    assert {code.names[f]: v for f, v in code.gives.items()} == dict.fromkeys(("quest", "again", "or_null"), ("[Quest/Quests]", "rax", 8))


def test_what_every_call_returns(code):
    """null aside; two values are none."""
    w = code.walks(ObjWalks, code.how, code.gives)
    assert only(w, code.sym["quest"])[:4] == record_of("Quest/Quests")[:4] and only(w, code.sym["either"]) is None
    assert only(w, code.sym["search"]) is None and only(w, code.sym["getter"]) == (0, (0,), 0, 4), "of whatever object: no record"


# -- where a record goes -------------------------------------------------------------------------------
def places(code, name, tell=()):
    w = code.walks(ObjWalks, code.how, code.gives)
    got = Reach(w, lambda c, _g: c).read(code.sym[name], "C", lambda _c: 0x100, tell=tell)
    return {p: {(u, n) for u, n in uses if u.startswith(objwalk.SET)} for (_c, p), uses in got.places.items()}


def test_where_a_record_is_stored(code):
    """It is a value of its category there, as a setting's is of the setting; where the way that finds none leaves 0 too. One taken from the array itself is."""
    record = {("set [Quest/Quests]", 8)}
    assert places(code, "keeps") == places(code, "careful") == {(0x20,): record} and places(code, "by_hand") == {(0x28,): record}
    for n in ("by_lea", "by_index", "by_added", "to_added"):
        assert places(code, n) == {(0x30,): record}, n
    assert places(code, "a_place") == places(code, "past") == {(0x30,): {("set", 8)}}, "an address inside a record is none's"


def test_where_a_record_the_function_is_handed_is_stored(code):
    """As its own parameter, by what every Lua method that calls it hands it: whole, by it or by what it hands it on to; another parameter says nothing."""
    tell = None, (objwalk.SETTING, "[Quest/Quests]", 8), *[None] * 6
    assert places(code, "sets", tell) == places(code, "sets_on", tell) == {(0x20,): {("set [Quest/Quests]", 8)}}
    assert places(code, "sets") == places(code, "sets_on") == places(code, "sets_other", tell) == {(0x20,): {("set", 8)}} and places(code, "sets_low", tell) == {(0x20,): {("set", 4)}}


def test_a_class_keeps_what_its_method_is_handed(code, monkeypatch):
    """By the method alone: another of the class's functions that stores an argument stores what is not known."""
    from sdkgen import fields
    from test_pointed import _class
    monkeypatch.setattr(fields, "own_blocks", lambda _r: code.reader._block)
    code.reader.sites = {}
    classes = [{**_class("Prop", None, 0x80, [code.sym["sets"], code.sym["puts"]], 0x9100), "ctor_rva": None, "dtor_rva": None}]
    tells = {code.sym["sets"]: (None, (objwalk.SETTING, "[Quest/Quests]", 8), *[None] * 6)}
    at = fields.places_of(code.reader, FlowGraph(code.reader), lambda _t: False, classes, [], lambda _t: [], tells=tells)["places"]["Prop"]
    assert {(p, u, n) for p, uses in at.items() for u, n in uses if u.startswith(objwalk.SET)} == {((0x20,), "set [Quest/Quests]", 8), ((0x30,), "set", 8)}


def test_a_category_is_followed_to_its_records(code):
    """Its global's value is the category; only what lies where the first record's address does is a record, and only a whole step further is another."""
    w = code.walks(ObjWalks, code.how, {})
    category, record = ((KEPT, "Quest/Quests"), (), 0, 8, objwalk.NONE), record_of("Quest/Quests")
    assert w._read(category, FIRST, 8)[:4] == record[:4] and w._read(category, FIRST, 4) is None and w._read(category, 0x28, 8) is None
    assert objwalk.is_record(record) and not objwalk.is_record(category) and not objwalk.is_record(None)
    assert not objwalk.is_record(((objwalk.SETTING, "Quest.Quest.Name"), (), 0, 8, objwalk.NONE)), "a setting's value is none of a category"


def test_a_category_that_may_be_null_is_one_still(code):
    """Two ways that meet, one with the category and one with 0, leave the category; two categories leave neither."""
    def met(a, b):
        return objwalk.meet({"rax": a}, objwalk.NONE, {"rax": b}, objwalk.NONE)[0]
    a, b = (((KEPT, c), (), 0, 8, objwalk.NONE) for c in "AB")
    assert met(a, objwalk.num(0)) == met(objwalk.num(0), a) == {"rax": a} and met(a, b) == {}


def test_what_a_call_hands_on(code):
    """The number of the parameter, and whose record it is; None for the category itself, which is not asked what its records are."""
    w = code.walks(Hands, code.how, code.gives)

    def hands(name, kind=w):
        return {(code.names.get(t), i, what) for t, i, what in kind.walk(code.sym[name]).hands}
    assert hands("asks") == {("getter", 0, "Quest/Quests")} and hands("tells") == {("passes", 1, "Quest/Quests")} and hands("whole") == {("eats", 0, None)}
    first = code.walks(Finding, Looks(code.kept), {})
    assert hands("find", first) == {("search", 0, FIRST)} and hands("find") == set(), "of any object only where finders are looked for"


def test_what_the_records_are_read_as(code):
    """The type whose getters they are handed to as the record, directly or by what they are handed on to: not as another parameter."""
    w, takes = code.walks(Hands, code.how, code.gives), {code.sym["getter"]: "Quest.Quest/Quest"}
    reach = Reach(w, lambda c, _g: c)
    at = {n: code.sym[n] for n in ("asks", "tells", "getter", "second", "whole")}
    assert handed_on(w, reach, [at["asks"]], takes) == {"Quest/Quests": {"Quest.Quest/Quest": [at["asks"], at["getter"]]}}
    assert handed_on(w, reach, [at["tells"]], takes) == {"Quest/Quests": {"Quest.Quest/Quest": [at["tells"], at["getter"]]}}
    assert handed_on(w, reach, [at["second"], at["whole"]], takes) == handed_on(w, reach, [at["asks"]], {}) == {}
    both = handed_on(w, reach, [at["tells"], at["asks"]], takes)
    assert both == {"Quest/Quests": {"Quest.Quest/Quest": min([at["asks"], at["getter"]], [at["tells"], at["getter"]])}}, "the first of them"
    assert rows(Found(None, {}, both)) == {"Quest/Quests": {"Quest.Quest/Quest": [f"{x:#x}" for x in both["Quest/Quests"]["Quest.Quest/Quest"]]}}
    assert ANY == "?"


def test_the_arguments_categories_are_named():
    """argflow.py says which global a Lua method looks its argument up in; a global that holds no category is none."""
    held = {"Quest/Quests": "0x6010"}
    b = [{"args": {"1": {"status": "self"}, "2": {"fetch": {"by": "0x1", "category": "0x6010"}}, "3": {"fetch": {"category": "0x6018"}}, "4": {"fetch": {"by": "0x2"}},
                   "5": {"fetch": {"category": None}}}}]
    categories.name(b, held)
    assert [a.get("fetch", {}).get("category", "-") for a in b[0]["args"].values()] == ["-", "Quest/Quests", None, "-", None]


# -- the types -----------------------------------------------------------------------------------------
def record(path, name, parent=None):
    return {"path": path, "name": name, "parent": parent, "settings": []}


@pytest.fixture(scope="module")
def kinds():
    return Types([record("Quest.Quests", "Quest"), record("Combat.Hit", "Hit"), record("Combat.Hit.Low", "LowHit", "Combat.Hit/Hit"), record("Combat.Buff", "Buff")])


def test_the_type_a_name_says():
    """The type whose path it is; else the one type of the same words, but for a plural, for the type's own name after its path, or for a part of three words
    or more by its initials; none where several have them."""
    of = Names(Types([record("Quest.JobGroup", "JobGroup"), record("AI.SpawnAmbientAIType", "Kind"), record("Faction.Event", "Event"), record("Faction.Personality", "Member"),
                      record("DOG.Tag", "Tag"), record("DO.Tag", "Tag"), record("Sound.Key", "One"), record("SoundKey", "Two"), record("Quest.Lists", "Many"), record("Quest.List", "Lone")])).of
    said = {"Quest/Jobs/Group": "Quest.JobGroup/JobGroup", "Quest/JobGroups": "Quest.JobGroup/JobGroup", "quest/jobgroup": "Quest.JobGroup/JobGroup", "AI/SpawnAmbient/AITypes": "AI.SpawnAmbientAIType/Kind",
            "Faction/Events/Events": "Faction.Event/Event", "Faction/Events": "Faction.Event/Event", "Faction/Personalities": "Faction.Personality/Member", "DynamicObjectGroup/Tags": "DOG.Tag/Tag",
            "Quest/Lists": "Quest.Lists/Many", "Quest/List": "Quest.List/Lone"}
    assert {c: of(c) for c in said} == said
    assert {c: of(c) for c in ("Sounds/Keys", "Faction/Events/Definitions", "Faction/Personality/Traits", "DynamicObject/Tag", "Group/Job/Quest", "Quests/Lists")} == dict.fromkeys(
        ("Sounds/Keys", "Faction/Events/Definitions", "Faction/Personality/Traits", "DynamicObject/Tag", "Group/Job/Quest", "Quests/Lists"))
    assert words("Character/RenderIDs/AIMoodsPC2") == ("character", "render", "id", "ai", "mood", "pc", "2")


def test_the_type_of_a_categorys_records(kinds):
    """The one its name is the path of, whatever its letters' case, the one its records are read as on both builds, or the lowest of these on one line."""
    names = ["Quest/quests", "Hits", "Combat/Hit", "Combat/Buff", "Else", "One"]
    steam = {"Hits": {"Combat.Hit/Hit": ["0x1", "0x2"]}, "Combat/Hit": {"Combat.Hit.Low/LowHit": ["0x1", "0x2"]}, "Combat/Buff": {"Combat.Hit/Hit": ["0x1", "0x2"]},
             "One": {"Combat.Hit/Hit": ["0x1", "0x2"]}}
    got, against = types_of(names, {"steam": steam, "gog": {k: v for k, v in steam.items() if k != "One"}}, kinds)
    by_name, by_use = "its name", "the getters its records are handed to"
    assert got == {"Quest/quests": {"type": "Quest.Quests/Quest", "how": by_name}, "Hits": {"type": "Combat.Hit/Hit", "how": by_use},
                   "Combat/Hit": {"type": "Combat.Hit.Low/LowHit", "how": f"{by_name} and {by_use}"}}
    assert against == ["Combat/Buff: Combat.Buff/Buff, Combat.Hit/Hit"]
    assert types_of(names, {}, kinds)[0].keys() == {"Quest/quests", "Combat/Hit", "Combat/Buff"}
    assert as_settings(["Hits", "Else"], got) == {"[Hits]": {"type": "record", "is": "Combat.Hit/Hit"}, "[Else]": {"type": "record", "is": None}}


# -- the committed data --------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def committed():
    def of(build, name):
        with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
            return json.load(f)
    declared = of("steam-1.21", "schemas")["types"]
    return {b: of(b, "database") for b in BUILDS}, declared, Types(declared)


def test_the_types_of_the_games_categories(committed):
    """CONTROL: of the 141 categories whose name and whose getters both say a type, 140 have one; the other the game itself mixes up."""
    docs, _declared, types = committed
    names, shown = docs["steam-1.21"]["categories"], {b: d["read_as"] for b, d in docs.items()}
    got, against = types_of(names, shown, types)
    assert (len(names), len(got)) == (1260, 841) and against == ["Inventory/GemSocketType: Inventory.GemSocketType/GemSocketType, Inventory.Item/Item"]
    assert collections.Counter(k["how"] for k in got.values()) == {"its name": 661, "its name and the getters its records are handed to": 140, "the getters its records are handed to": 40}
    say = Names(types)
    assert {c: say.of(c) for c in ("Quest/ObjectiveLists", "Faction/Events/Events", "DynamicObjectGroup/BrushSetup", "AudioHooks/EventPlaybackInfo", "Quest/AutoObjectives")} == {
        "Quest/ObjectiveLists": "Quest.ObjectiveList/ObjectiveList", "Faction/Events/Events": "Faction.Event/Event", "DynamicObjectGroup/BrushSetup": "DOG.BrushSetup/BrushSetup",
        "AudioHooks/EventPlaybackInfo": None, "Quest/AutoObjectives": None}


def test_the_records_settings_name(committed):
    """CONTROL: a setting that leads to a record has a default that names one by its category (`Faction/RowRanks/Overlord`): the type the setting declares is
    the category's in each of the 13 whose type is known."""
    docs, declared, types = committed
    names, shown = {c.lower(): c for c in docs["steam-1.21"]["categories"]}, {b: d["read_as"] for b, d in docs.items()}
    got, seen = types_of(names.values(), shown, types)[0], {}
    for t in declared:
        for s in t["settings"]:
            if s.get("type") == "record" and "/" in str(s.get("default")):
                seen.setdefault(names[s["default"].rpartition("/")[0].lower()], set()).add(types.of_path[s["to"].lower()])
    assert len(seen) == 14 and {c for c in seen if c not in got} == {"Combat/Predicates/Bool"}
    assert all({got[c]["type"]} == ts for c, ts in seen.items() if c in got)
