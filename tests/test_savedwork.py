# SPDX-License-Identifier: MIT
"""Who works on the objects the game saves, and what that code says of them (sdkgen/savedwork.py, roadmap 3.16 step 3): the made-up
game of tests/test_savefile.py with functions that work on what it saves, a function or a loop a rule; then what is committed, and
the exes read again."""

import json
import os
import struct
import types

import pytest

from sdkgen import fields, saved, savedwork
from sdkgen.bindings import BindingReader
from sdkgen.callsites import CallSites
from sdkgen.catalog import compare as compare_builds, compare_md
from sdkgen.savedwork import Place, Shapes
from test_savefile import GAME, OF, T, WORLD
from test_setnames import made
from test_startup import RET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]
R = {r: i for i, r in enumerate(("rax", "rcx", "rdx", "rbx", "rsp", "rbp", "rsi", "rdi"))}


# -- a few instructions ----------------------------------------------------------------------------------
def ld(to, base, off, op="488B"):
    """to = [base + off]"""
    return f"{op}{0x80 | R[to] << 3 | R[base]:02X}" + struct.pack("<i", off).hex()


def ld4(to, base, off):
    return ld(to, base, off, "8B")


def st(base, off, what, op="4889"):
    """[base + off] = what"""
    return ld(what, base, off, op)


def lea(to, base, off):
    return ld(to, base, off, "488D")


def mv(to, what):
    return f"488B{0xC0 | R[to] << 3 | R[what]:02X}"


def cmp4(base, off, n):
    """cmp dword ptr [base + off], n"""
    return f"83{0xB8 | R[base]:02X}" + struct.pack("<ib", off, n).hex()


def fn(*body):
    return ["4883EC28", *body, "4883C428", RET]


TO_WORLD = ["488B05", WORLD], ld("rax", "rax", 0x68)          # rax = the world the global leads to
WORLD_IN = [tuple(TO_WORLD[0]), TO_WORLD[1]]
CAPTAIN = [*WORLD_IN, ld("rcx", "rax", 0x20), ld("rcx", "rcx", 0)]         # rcx = the first captain of its list
LAIR = [*WORLD_IN, ld("rcx", "rax", 0x30)]


def never(_t):
    return False


def work_of(functions, shape=None, settings=None, leaves=()):
    """(the Work over the made-up game and these functions, {name: rva}). `shape(doc)` changes what saved.json says; `settings`:
    {a function's name: what getters.returns says of it}; `leaves`: functions .pdata does not list."""
    reader, sym = made({**GAME, **functions}, const=T.raw.ljust(0x400, b"\0"))
    BindingReader._call_sites(reader)
    doc = json.loads(json.dumps(saved.document(*saved.modeled(reader, never, reader._block, OF))))
    if shape:
        shape(doc)
    pe = reader.pe
    keep = [i for i, a in enumerate(pe._fn_begin) if a not in {sym[n] for n in leaves}]
    pe._fn_begin, pe._fn_end = [pe._fn_begin[i] for i in keep], [pe._fn_end[i] for i in keep]
    pe._fn_unwind = [0] * len(keep)
    return savedwork.worked_on(reader, never, reader._block, doc, {p: f"0x{g:x}" for g, p in OF.items()}, (),
                               {sym[n]: s for n, s in (settings or {}).items()}), sym


def places(functions, name="Captain", past=0x50, way=(), **more):
    """{offset: the uses} of an object, past the bytes the save code reads; `way`: the path to a list's element."""
    work, _sym = work_of(functions, **more)
    return {p[-1]: set(u) for p, u in work.uses().get(name, {}).items() if p[:-1] == way and p[-1] >= past and u}


# -- what a path leads through ---------------------------------------------------------------------------
def value(at, width=4, **more):
    return {"at": at, "is": "value", "width": width, "kind": "uint", **more}


def pointer(at, **to):
    return {"at": at, "is": "pointer", "to": to}


def of_objects(**objects):
    return Shapes({"objects": [{"name": n, "fields": f, "ways": []} for n, f in objects.items()]})


MADE = {
    "Mgr": [pointer(0, object="Pool"), {"at": 8, "is": "list", "how": "array", "end": 8, "stride": 0x30, "of": {
        "is": "struct", "fields": [value(0), {"at": 8, "is": "object", "object": "Pool"}, pointer(0x28, fields=[value(4)])]}},
        {"at": 0x20, "is": "list", "how": "range", "end": 8, "stride": 0x20, "of": {"is": "object", "object": "Pool"}},
        {"at": 0x40, "is": "object", "object": "Pool"}, pointer(0x70),
        {"at": 0x80, "is": "row", "count": 3, "stride": 0x10, "of": {"is": "struct", "fields": [value(0), pointer(8, object="Pool")]}},
        {"at": 0xC0, "is": "row", "count": 2, "stride": 0x20, "of": {"is": "object", "object": "Pool"}},
        {"at": 0x100, "is": "list", "how": "range", "end": 8, "stride": 0x40, "of": {"is": "struct", "fields": [value(0), {"at": 8, "is": "object", "object": "Pool"}]}}],
    "Box": [{"at": 0, "is": "object", "object": "Pool"}],
    "Pool": [value(0), pointer(8, object="Mgr"), {"at": 0x10, "is": "list", "how": "range", "end": 8, "stride": 8,
                                                  "of": {"is": "pointer", "to": {"object": "Mgr"}}}]}


@pytest.mark.parametrize("path, moved, leads", [
    ((), 4, Place("Mgr", (), 4)),
    ((0,), 0, Place("Pool")), ((0,), 4, Place("Pool", (), 4)), ((0, 8), 0, Place("Mgr")),
    ((), 0x40, Place("Pool")), ((), 0x44, Place("Pool", (), 4)), ((0x48,), 0, Place("Mgr")),             # in place, up to where its named fields end
    ((), 0x60, Place("Mgr", (), 0x60)),
    ((8,), 0, Place("Mgr", (8,), 0)), ((8,), 0x34, Place("Mgr", (8,), 4)),                               # a list's elements are one
    ((8,), 0x38, Place("Pool")), ((8, 0x40), 0, Place("Mgr")), ((8, 0x28), 4, Place("Mgr", (8, 0x28), 4)),
    ((0x20,), 0, Place("Pool")), ((0x28,), -0x20, Place("Pool")), ((0x28, -0x18), 0, Place("Mgr")),      # from its end as from its start
    ((0x108,), -0x3C, Place("Mgr", (0x100,), 4)), ((0x100,), 0x30, Place("Mgr", (0x100,), 0x30)),        # past the Pool in the element
    ((0x20, 0x10, 0), 8, Place("Mgr", (), 8)), ((0x20, 0x18, -8), 0, Place("Mgr")),
    ((0x88,), 0, Place("Pool")), ((0xA8,), 0, Place("Pool")), ((0xE8,), 0, Place("Mgr")), ((), 0xE4, Place("Pool", (), 4)),
    ((0x70,), 8, Place("Mgr", (0x70,), 8, False)), ((0x70, 0x10), 0, Place("Mgr", (0x70, 0x10), 0, False)),      # a pointer to nothing known
    ((0x60,), 0, Place("Mgr", (0x60,), 0, False)), ((0, 0),  0, Place("Pool", (0,), 0, False)), ((4,), 0, Place("Mgr", (4,), 0, False)),
])
def test_where_a_path_leads(path, moved, leads):
    assert of_objects(**MADE).lead("Mgr", path, moved) == leads


def test_a_link_leads_on():
    s = of_objects(**MADE)
    s.links["Mgr", 0x70] = "Pool"
    assert s.lead("Mgr", (0x70,), 4) == Place("Pool", (), 4) and s.lead("Mgr", (0x70, 8)) == Place("Mgr")
    s.links["Pool", 0x18 + 0x10] = "Pool"           # past a Pool's named fields, so not where one lies in place
    assert s.lead("Mgr", (0, 0x28)) == Place("Pool")


def test_the_place_at_the_end_of_a_path():
    """In the object that lies there; a list's element has no name of its own but the way to it."""
    s = of_objects(**MADE)
    assert s.place("Mgr", (0x44,)) == Place("Pool", (), 4) and s.place("Mgr", (8, 4)) == Place("Mgr", (8,), 4)
    assert s.place("Box", (0,)) == Place("Pool") and s.lead("Box", ()) == Place("Box")       # the value there, the address of the whole
    assert s.place("Mgr", (0x90,)) == Place("Mgr", (), 0x80) and s.place("Mgr", (0x70, 4)) == Place("Mgr", (0x70,), 4, False)


# -- who works on them -----------------------------------------------------------------------------------
def test_from_a_global_through_the_lists():
    """The element a cursor, an index or the list's end leads to, all one captain."""
    got = places({"main": [*CAPTAIN, ld4("rdx", "rcx", 0x60), ld("rcx", "rax", 0x28), ld("rcx", "rcx", -8), ld4("rdx", "rcx", 0x64),
                           ld("rdx", "rax", 0x20), "488B0CCA", ld4("rdx", "rcx", 0x68), RET]})
    assert set(got) == {0x60, 0x64, 0x68} and all({w for _u, w in u} == {4} for u in got.values())


def test_a_place_in_an_element():
    """An array's element is its first one, an index times its size added or not."""
    got = places({"main": [*WORLD_IN, ld("rcx", "rax", 0x10), ld4("rdx", "rcx", 0x18 + 0xC), lea("rcx", "rcx", 0x10), "0FB6D2", "486BD218", "4803CA",
                           ld4("rdx", "rcx", 4), RET]}, "World", 0xC, (0x10,))
    assert set(got) == {0xC, 0x14}


def test_what_it_is_handed_on_to():
    """By a call and by a jump, as any parameter, and a place inside it."""
    got = places({
        "main": fn(*CAPTAIN, mv("rdx", "rcx"), ("E8", "takes")), "takes": [ld4("rax", "rdx", 0x60), mv("rcx", "rdx"), ("E9", "last")],
        "last": fn(lea("rcx", "rcx", 0x70), ("E8", "part")), "part": [ld4("rax", "rcx", 8), RET]})
    assert set(got) == {0x60, 0x78}


def test_a_function_no_one_hands_it_says_nothing():
    assert places({"alone": [ld4("rax", "rcx", 0x60), RET]}) == {}


FIRST = [*WORLD_IN, ld("rcx", "rax", 0x20), "4885C9", "740B", ld("rax", "rcx", 0), RET, "90" * 3, "33C0", RET]         # the first captain, or null


def test_what_a_small_function_returns():
    """Its caller works on it, that of one that jumps to it too; null aside, it returns one thing."""
    touch = {"caller": fn(("E8", "first"), ld4("rcx", "rax", 0x60))}
    assert set(places({"first": FIRST, **touch})) == {0x60}
    assert set(places({"first": FIRST, "hop": [("E9", "first")], "caller": fn(("E8", "hop"), ld4("rcx", "rax", 0x60))})) == {0x60}
    two = [*WORLD_IN, "85C9", "7508", ld("rax", "rax", 0x30), RET, *CAPTAIN[2:], mv("rax", "rcx"), RET]
    assert places({"first": two, **touch}) == {}
    assert places({"first": [*FIRST, "90" * savedwork.GETTER], **touch}) == {}


def test_a_leaf_that_pdata_does_not_list():
    """It begins where it is called; one no call reaches is no one's."""
    functions = {"first": FIRST, "hop": [("E9", "first")], "caller": fn(("E8", "hop"), ld4("rcx", "rax", 0x60))}
    assert set(places(functions, leaves=["hop"])) == {0x60}


def test_what_it_returns_of_what_it_is_given():
    """A getter of a place of its parameter: whatever the caller has, a path through it, an address in an object too."""
    def main(*rcx):
        return fn(*WORLD_IN, *rcx, ("E8", "lair_of"), ld4("rcx", "rax", 0x24))
    assert set(places({"lair_of": [ld("rax", "rcx", 0x30), RET], "main": main(mv("rcx", "rax"))}, "Lair", 0x14)) == {0x24}
    assert set(places({"lair_of": [ld("rax", "rcx", 0x28), RET], "main": main(lea("rcx", "rax", 8))}, "Lair", 0x14)) == {0x24}


def test_a_getter_that_may_return_something_else():
    """On one path the captain, on the other a number the walk does not know."""
    first = [*CAPTAIN, mv("rax", "rcx"), "85D2", "7501", RET, "480FAFC0", RET]
    assert places({"first": first, "caller": fn(("E8", "first"), ld4("rcx", "rax", 0x60))}) == {}


def test_a_getter_that_calls_itself_returns_nothing_known():
    got = places({"first": fn(*CAPTAIN, mv("rax", "rcx"), "4885C0", "7505", ("E8", "first")), "caller": fn(("E8", "first"), ld4("rcx", "rax", 0x60))})
    assert got == {}


def test_a_block_s_header():
    """Who reads below the address it is handed reads a block's header: none of its uses is the object's."""
    assert places({"main": fn(*CAPTAIN, ("E8", "frees")), "frees": [ld("rax", "rcx", -8), ld4("rax", "rcx", 0x60), RET]}) == {}


def test_a_save_function_hands_it_on_but_what_it_saves_is_left_out():
    work, sym = work_of({})
    said = {u for by in work.uses().values() for uses in by.values() for u, _w in uses}
    assert ("load" in said and not any("saved" in u for u in said)) and work.done >= {sym["save_captain"], sym["load_captain"], sym["save_world"]}


# -- uses ------------------------------------------------------------------------------------------------
def test_beside_a_compare_with_a_constant():
    """Where the captain's rank is 3, what lies near may be a union's part there: in doubt, in a function handed it too."""
    body = [*CAPTAIN, cmp4("rcx", 0x60, 3), "750E", ld("rdx", "rcx", 0x68), ld4("rax", "rdx", 0), RET, ld("rdx", "rcx", 0x90), ld4("rax", "rdx", 0), RET]
    got = places({"main": body})
    assert ("pointer?", 8) in got[0x68] and ("pointer", 8) in got[0x90]
    deep = {"main": fn(*CAPTAIN, cmp4("rcx", 0x60, 3), "7505", ("E8", "deep")), "deep": [ld("rdx", "rcx", 0x68), ld4("rax", "rdx", 0), RET]}
    assert ("pointer?", 8) in places(deep)[0x68]


def test_a_parameter_stored():
    """An address where it is an object, else a store."""
    got = places({"main": fn(*CAPTAIN, mv("rdx", "rcx"), ("E8", "puts")), "puts": [st("rcx", 0x60, "rdx"), RET]})
    assert got == {0x60: {("address", 8), ("set", 8)}}
    assert places({"main": fn(*CAPTAIN, "BA05000000", ("E8", "puts")), "puts": [st("rcx", 0x60, "rdx"), RET]}) == {0x60: {("store", 8), ("set", 8)}}


def test_an_object_in_place_ends_where_its_own_functions_stop():
    """A Purse's last named field is at +4 of it; its worker reads +0x10. What the World's do up to there is the Purse's."""
    game = {"main": fn(*WORLD_IN, lea("rcx", "rax", 0x40), ("E8", "pays")), "pays": [ld4("rax", "rcx", 0x10), RET],
            "other": [*WORLD_IN, ld4("rcx", "rax", 0x48), ld4("rcx", "rax", 0x50), ld4("rcx", "rax", 0x54), RET]}
    assert set(places(game, "Purse", 8)) == {8, 0x10} and set(places(game, "World", 0x48)) == {0x54}


def test_a_record_s_getter():
    """A place whose value a getter of a type's settings is handed, by its worker or by one it hands it on to."""
    game = {"main": fn(*CAPTAIN, ld("rcx", "rcx", 0x60), ("E8", "hop")), "hop": [("E9", "get")], "get": ["33C0", RET]}
    work, sym = work_of(game)
    assert ("record Orc/Kind", 8) in work.uses({sym["get"]: "Orc/Kind"})["Captain"][0x60,]
    assert not any(u.startswith("record") for by in work.uses().values() for uses in by.values() for u, _w in uses)
    second = {**game, "main": fn(*CAPTAIN, ld("rdx", "rcx", 0x60), ("E8", "hop"))}             # handed as another parameter
    work, sym = work_of(second)
    assert ("record Orc/Kind", 8) not in work.uses({sym["get"]: "Orc/Kind"})["Captain"][0x60,]


# -- pointers -------------------------------------------------------------------------------------------
READS_LINK = [*WORLD_IN, ld("rdx", "rax", 0x90), ld4("rcx", "rdx", 0x28), RET]


def links(work):
    return {at: to for at, to in work.shapes.links.items()}


def test_a_pointer_an_object_s_address_is_stored_in():
    """And of no other: then what is read past it is that object's."""
    puts = [*LAIR, st("rax", 0x90, "rcx"), RET]
    work, sym = work_of({"puts": puts, "reads": READS_LINK})
    assert links(work) == {("World", 0x90): "Lair"} and (0x28,) in work.uses()["Lair"] and work.why == {("World", 0x90): sym["puts"]}
    assert links(work_of({"puts": puts, "more": [*CAPTAIN, st("rax", 0x90, "rcx"), RET], "reads": READS_LINK})[0]) == {}
    assert links(work_of({"puts": puts, "more": [*LAIR, "4883C108", st("rax", 0x90, "rcx"), RET], "reads": READS_LINK})[0]) == {}


KEEPS = {"keep": [st("rcx", 0x90, "rcx"), RET], "keeps": fn(*WORLD_IN, mv("rcx", "rax"), ("E8", "keep")), "reads": READS_LINK}


def test_an_object_s_own_address():
    """Stored in the parameter it is the address of, also at the start of an object that lies in it; one read out of an object may be another's."""
    assert work_of(KEEPS)[0].own() == {("World", 0x90)}
    other = fn(*WORLD_IN, ld("rdx", "rax", 0x90), st("rdx", 0x90, "rax"))                    # the next one's is this one
    work = work_of({**KEEPS, "other": other})[0]
    assert links(work) == {("World", 0x90): "World"} and work.own() == set()
    assert work_of({**KEEPS, "keep": [lea("rdx", "rcx", 8), st("rcx", 0x90, "rdx"), RET]})[0].own() == set()


def test_a_pointer_handed_to_an_object_s_function():
    """One that reads a named place of the only object it is otherwise handed; the start is any object's."""
    def game(off):
        return {"digs": [ld4("rax", "rcx", off), RET], "main": fn(*LAIR, ("E8", "digs")), "hands": fn(*WORLD_IN, ld("rcx", "rax", 0x90), ("E8", "digs"))}
    assert links(work_of(game(0x10))[0]) == {("World", 0x90): "Lair"} and links(work_of(game(0x18))[0]) == {}
    both = {**game(0x10), "third": fn(*WORLD_IN, mv("rcx", "rax"), ("E8", "digs"))}          # a World has a named place at +0x10 too
    assert links(work_of(both)[0]) == {}


def test_a_getter_of_a_pointer_known_later():
    """Its callers are read again once what it returns is known."""
    work, _sym = work_of({"puts": [*LAIR, st("rax", 0x90, "rcx"), RET], "get": [*WORLD_IN, ld("rax", "rax", 0x90), RET],
                          "caller": fn(("E8", "get"), ld4("rcx", "rax", 0x2C))})
    assert (0x2C,) in work.uses()["Lair"]


def test_a_getter_of_two_pointers_known_to_be_one_object_s():
    """What it returned was two things until one of them was known to lead where the other does."""
    either = [*WORLD_IN, "85C9", "7508", ld("rax", "rax", 0x30), RET, ld("rax", "rax", 0x90), RET]
    game = {"get": either, "caller": fn(*WORLD_IN, ("E8", "get"), ld4("rcx", "rax", 0x2C))}             # read before, for the global it loads
    assert (0x2C,) not in work_of(game)[0].uses()["Lair"]
    assert (0x2C,) in work_of({**game, "puts": [*LAIR, st("rax", 0x90, "rcx"), RET]})[0].uses()["Lair"]


def test_who_takes_and_returns_what():
    work, sym = work_of({"first": FIRST, "caller": fn(("E8", "first"), mv("rcx", "rax"), ("E8", "takes")), "takes": [ld4("rax", "rcx", 0x60), RET],
                         "same": [mv("rax", "rcx"), RET], "main": fn(*CAPTAIN, ("E8", "same"), "33C0")})
    assert work.getters() == {sym["first"]: "Captain"}
    assert work.workers()[sym["takes"]] == {0: "Captain"} and sym["same"] not in work.workers()


# -- a captain by its key --------------------------------------------------------------------------------
def with_pools(doc):
    """The world's Items lead to pools, each a list of captains: what the lookup goes through."""
    world = next(o for o in doc["objects"] if o["name"] == "World")
    next(f for f in world["fields"] if f["at"] == 0x10)["of"]["fields"].append(pointer(0x10, object="Pool"))
    doc["objects"].append({"name": "Pool", "ways": [], "functions": [], "fields": [
        {"at": 0x18, "is": "list", "name": "Captain", "how": "range", "end": 8, "stride": 8, "of": {"is": "pointer", "to": {"object": "Captain"}}}]})


def find(bound="730A"):
    """find(world, key): the key is {the record of an Item, a number in its pool's list}."""
    return ["53", "4883EC20", mv("rbx", "rdx"), "488B12", ("E8", "item_of"), "4885C0", "7423", "448B4308", "488B4810", "488B4120", "482B4118", "48C1F803",
            "4C3BC0", bound, "488B4118", "4A8B04C0", "EB02", "33C0", "4883C420", "5B", RET]


# item_of(world, record): the Item that has the record, or null; r8 counts them
ITEM_OF = ["4533C0", "443B4118", "7312", "496BC018", "48034110", "483910", "7407", "41FFC0", "EBE8", "33C0", RET]
KEYED = {"looks": find(), "item_of": ITEM_OF, "world_find": fn(*WORLD_IN, lea("rdx", "rcx", 0x80), mv("rcx", "rax"), ("E8", "looks")),
         "main": fn(*CAPTAIN, ("E8", "world_find"))}


def test_the_lookup():
    work, sym = work_of(KEYED, with_pools)
    assert savedwork.lookup(work) == {"function": f"0x{sym['looks']:x}", "of": "World", "to": "Captain", "path": [0x10, 0x10, 0x18, 0],
                                      "key": 1, "record": 0, "number": 8}


def test_a_lookup_that_finds_what_is_not_there_is_none():
    """It returns something for a number past the list's end."""
    assert savedwork.lookup(work_of({**KEYED, "looks": find("9090")}, with_pools)[0]) is None


KNOWN = types.SimpleNamespace(common=lambda names: min(names), owner=lambda cls, off: "Base" if off < 0x100 else cls, line=lambda c: [c], base=lambda _c: None,
                              size={}, records={7: "Banner"})


def test_every_place_whose_address_is_a_key():
    """A captain's own, one a function hands on, and one in a class's object."""
    game = {**KEYED, "class_fn": fn(lea("rcx", "rcx", 0x120), ("E8", "through")), "through": fn(mv("rdx", "rcx"), *WORLD_IN, mv("rcx", "rax"), ("E8", "looks")),
            "unknown": fn(lea("rcx", "rcx", 0x130), ("E8", "through"))}
    work, sym = work_of(game, with_pools)
    assert savedwork.keys(work, sym["looks"], 1, KNOWN, {sym["class_fn"]: {"Guard"}}) == [
        {"in": "Guard", "is": "class", "at": "0x120", "by": f"0x{sym['class_fn']:x}"},
        {"in": "Captain", "is": "object", "at": "0x80", "by": f"0x{sym['world_find']:x}"}]


# -- the engine's classes ---------------------------------------------------------------------------------
GOT = {"needs": {}, "past": {}, "lua": {}, "known": KNOWN, "handed": {}, "asked": {}}


def test_a_pointer_to_an_object_of_a_class():
    """By a method of the class it is handed to; not one that a name of the save code's says what it is."""
    game = {"main": fn(*CAPTAIN, ld("rcx", "rcx", 0x60), ("E8", "waves")), "waves": [ld4("rax", "rcx", 0x500), RET]}
    work, sym = work_of(game)
    assert savedwork.behind(work, GOT, {sym["waves"]: {"Banner"}}) == [{"at": "Captain+0x60", "is": "Banner", "by": [["method", f"0x{sym['waves']:x}", 0]]}]
    assert savedwork.behind(work, GOT, {}) == []
    tribe = {**game, "main": fn(*CAPTAIN, ld("rcx", "rcx", 0x38), ("E8", "waves"))}
    work, sym = work_of(tribe)
    assert savedwork.behind(work, GOT, {sym["waves"]: {"Banner"}}) == []


def test_a_class_s_pointer_to_one():
    """By a function it hands it to that is otherwise handed a Lair, and reads its depth."""
    work, sym = work_of({"digs": [ld4("rax", "rcx", 0x10), RET], "main": fn(*LAIR, ("E8", "digs"))})
    handed = {("Guard", (0x40,)): {(sym["digs"], 0)}, ("Guard", (0x48,)): {(sym["digs"], 1)}, ("Guard", (0x50, 8)): {(sym["digs"], 0)}}
    assert savedwork.held(work, {"handed": handed}) == [{"at": "Guard+0x40", "to": "Lair", "by": f"0x{sym['digs']:x}"}]


def test_one_build_s_document():
    work, sym = work_of({**KEYED, "first": FIRST}, with_pools)
    doc = savedwork.document(work, GOT, {})
    assert doc["lookup"]["function"] == f"0x{sym['looks']:x}" and [k["at"] for k in doc["keys"]] == ["0x80"]
    assert doc["getters"][f"0x{sym['first']:x}"] == "Captain" and doc["functions"] == len(work.done) and doc["workers"][f"0x{sym['looks']:x}"]["0"] == "World"
    assert [("own" in r, r["to"]) for r in savedwork.document(work_of({**KEYED, **KEEPS}, with_pools)[0], GOT, {})["links"]] == [(True, "World")]
    assert json.loads(savedwork.dump(doc, {"generator": "g", "build": "b"})) == {"generator": "g", "build": "b", **json.loads(json.dumps(doc))}


# -- both builds -----------------------------------------------------------------------------------------
def shows(**more):
    """What one build shows: a link, a key and the lookup, and a place 4 bytes wide."""
    return {"links": [{"at": "A+0x8", "to": "B", "by": "0x10"}], "behind": [], "held": [], "keys": [{"in": "A", "is": "object", "at": "0x20", "by": "0x18"}],
            "lookup": {"function": "0x30", "of": "Mgr", "to": "A", "path": [0], "key": 1, "record": 0, "number": 8}, "functions": 3, "getters": {},
            "classes": {"A": fields.to_json({0x40: {("float", 4): (0x50, 0x51)}})}, **more}


def test_only_what_both_builds_show_counts():
    other = shows(links=[{"at": "A+0x8", "to": "B", "by": "0x11"}], lookup={**shows()["lookup"], "function": "0x31"})
    got = savedwork.agreed({"s": shows(), "g": other})
    assert got["links"] == [{"at": "A+0x8", "to": "B", "by": {"s": "0x10", "g": "0x11"}}] and got["lookup"]["function"] == {"s": "0x30", "g": "0x31"}
    assert got["differ"] == [] and savedwork.compare(shows(), other) == {"alike": 1, "fuller": [], "differ": [], "one": [], "ways": 2}
    moved = shows(links=[{"at": "A+0x8", "to": "C", "by": "0x11"}], keys=[], lookup={**shows()["lookup"], "record": 8})
    got = savedwork.agreed({"s": shows(), "g": moved})
    assert (got["links"], got["keys"], got["lookup"]) == ([], [], None) and got["differ"] == ["links A+0x8 B", "links A+0x8 C", "keys A 0x20 object", "lookup"]
    assert savedwork.compare(shows(), shows(lookup=None))["differ"] == ["lookup"]
    own = [{"at": "A+0x8", "to": "A", "own": True, "by": "0x10"}]
    assert savedwork.agreed({"s": shows(links=own), "g": shows(links=own)})["links"] == [{**own[0], "by": {"s": "0x10", "g": "0x10"}}]
    assert savedwork.agreed({"s": shows(links=own), "g": shows(links=[{"at": "A+0x8", "to": "A", "by": "0x10"}])})["links"] == []


def test_a_disagreement_fails_the_comparison():
    cats = [{"build": {"name": b}, "classes": [], "savedwork": shows()} for b in BUILDS]
    r = compare_builds(*cats)
    line = "| What the code that works on the saved objects shows (roadmap 3.16) | 1 places alike, 0 on one build only, 2 pointers and keys alike, 0 differ |"
    assert r["agree"] and line in compare_md(r).split("\n")
    cats[1]["savedwork"] = shows(keys=[])
    r = compare_builds(*cats)
    assert not r["agree"] and "1 differ: keys A 0x20 object |" in compare_md(r)
    cats[1]["savedwork"] = shows(classes={"A": fields.to_json({0x40: {("load", 2): (0x50, 0x51)}})})
    assert not compare_builds(*cats)["agree"]


def test_the_report():
    text = "\n".join(savedwork.report_lines(shows()))
    assert "3 functions work on one, 0 of them return one. 1 places touched, 1 with a proven width." in text
    assert "- a A is looked up by its key by 0x30: a Mgr in, a record at +0x0 of the key and a number at +0x8" in text and "- key: A+0x20\n- A+0x8 leads to B" in text
    assert "- no lookup by key" in savedwork.report_lines(shows(lookup=None))
    assert "- A+0x8 holds its object's own address" in savedwork.report_lines(shows(links=[{"at": "A+0x8", "to": "A", "own": True, "by": "0x10"}]))


SAVED = {"objects": [{"name": "A", "fields": [
    {"at": 0, "is": "value", "name": "Tribe", "kind": "record", "width": 8}, {"at": 8, "is": "value", "name": "Level", "kind": "uint", "width": 4},
    {"at": 0xC, "is": "value", "name": "Speed", "kind": "float", "width": 4}, {"at": 0x10, "is": "list", "name": "Kin", "of": {
        "is": "struct", "fields": [{"at": 4, "is": "value", "name": "Rank", "kind": "int", "width": 4, "signed": True}]}},
    {"at": 0x20, "is": "list", "name": "Traits", "of": {"is": "value", "kind": "record", "width": 8}},
    {"at": 0x30, "is": "flags", "width": 8, "bits": []}, {"at": 0x38, "is": "pointer", "to": {"object": "B"}}]}]}


def test_the_places_that_have_a_name():
    got = savedwork.named(SAVED)
    assert {n: sorted(v) for n, v in got.items()} == {"A": [0, 8, 0xC, 0x30], "A[0x10]": [4]}
    assert savedwork.named(SAVED, True)["A[0x20]"] == {0: {"is": "value", "kind": "record", "width": 8}}


@pytest.mark.parametrize("name, at, row, ok", [
    ("A", 0, (8, "pointer", None), True), ("A", 0, (8, "integer", None), False), ("A", 0, (4, None, None), False), ("A", 8, (4, None, False), True),
    ("A", 8, (4, "integer", True), False), ("A", 8, (4, "flag", None), True), ("A", 0xC, (4, "float", None), True), ("A", 0xC, (4, "integer", None), False),
    ("A[0x10]", 4, (4, "integer", True), True), ("A[0x10]", 4, (4, "integer", False), False)])
def test_the_control(name, at, row, ok):
    """What the uses prove of a place that has a name, against what it is saved as."""
    row = dict(zip(("width", "kind", "signed"), row))
    n, bad = savedwork.control(SAVED, {name: {at: row, 0x99: row}})
    assert n == 1 and len(bad) == (0 if ok else 1)


# -- the committed data ----------------------------------------------------------------------------------
def committed(build, name="savedwork"):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def docs():
    return {b: committed(b) for b in BUILDS}


@pytest.fixture(scope="module")
def together(docs):
    search = {b: committed(b, "arguments")["properties"]["machinery"]["lookup"] for b in BUILDS}
    return savedwork.proven(docs, committed(BUILDS[0], "saved"), {b: committed(b, "schemas") for b in BUILDS}, search)


def test_the_builds_show_the_same(docs):
    c = savedwork.compare(*docs.values())
    assert (c["alike"], len(c["fuller"]), c["differ"], c["one"], c["ways"]) == (824, 7, [], [], 29)
    assert all(d["functions"] > 5800 and len(d["getters"]) > 100 for d in docs.values())


def test_how_the_game_finds_a_captain(together):
    find = together["lookup"]
    assert find == {"function": {"steam-1.21": "0x18d93c", "gog-1.21": "0x1f9fd0"}, "of": "FactionMgr", "to": "FactionMember",
                    "path": [0x98, 0x28, 0x18, 0], "key": 1, "record": 0, "number": 8}
    assert [(k["in"], k["at"]) for k in together["keys"]] == [
        ("AISpawnerAmbientGangSimEvent", "0x1c8"), ("AISpawnerAmbientNemesis", "0x1c0"), ("CCharacter", "0x2708"), ("Faction", "0x160"),
        ("FactionMember", "0x2c8"), ("InventoryItemUI", "0x8c0"), ("Participant", "0x28"), ("Relationship", "0x50"), ("Relationship", "0x60")]


def test_a_captain_s_boss_is_a_key(together):
    """The number the save code calls BossID lies beside a faction's record: the two are a key the lookup is handed."""
    at = {f["name"]: f["at"] for o in committed(BUILDS[0], "saved")["objects"] if o["name"] == "FactionMember" for f in o["fields"] if "name" in f}
    assert at["BossID"] == 0x2C8 + together["lookup"]["number"]


def test_what_leads_where(together):
    assert [(r["at"], r["to"]) for r in together["links"]] == [
        ("Faction+0x18", "Faction"), ("Faction+0x20", "FactionPool"), ("Faction+0x88", "FactionMember"), ("FactionMember+0x4f0", "SimEvent"),
        ("GauntletMgr+0x18", "GauntletMgr"), ("NemesisGearUnlock+0x18", "Equipment"), ("QuestData+0x18", "QuestData")]
    assert [(r["at"], r["is"]) for r in together["behind"]] == [("FactionMember+0x48", "CCharacter"), ("Inventory+0x38", "InventoryItem")]
    assert [(r["at"], r["to"]) for r in together["held"]] == [
        ("CCharacter+0x2348", "Inventory"), ("CPlayerObj+0x2ec8", "SMCStorage"), ("CWorldUICharacter+0x768", "Inventory"), ("CombatProp+0x3f8", "Inventory"),
        ("FactionMemberProp+0x3a0", "FactionMember"), ("FactionMemberProp+0x3d8", "Inventory"), ("InventoryItem+0x180", "Inventory"),
        ("PortraitLocation+0x148", "SMCStorage"), ("PortraitLocation+0x1a0", "FactionMemberInventory"), ("Quest+0x210", "SimEvent"),
        ("WorldUIMenuManager+0x428", "SimEvent")]


def test_the_inventory_is_where_the_way_in_says(together):
    """CCharacter's own pointer, shown here by the functions it is handed to, is the last step of the way saved.json has."""
    way = next(o for o in committed(BUILDS[0], "saved")["objects"] if o["name"] == "Inventory")["ways"][0]["path"]
    assert f"CCharacter+0x{way[-1]:x}" in [r["at"] for r in together["held"]]


def test_control_what_the_uses_prove_of_named_places(together):
    """None of the 136 named places that they decide too is decided otherwise than it is saved."""
    assert savedwork.control(committed(BUILDS[0], "saved"), together["rows"]) == (136, [])


def test_the_records_of_known_types(together):
    got = {f"{n}+0x{at:x}": r["struct"] for (n, at), r in together["records"].items()}
    assert len(got) == 41 and [got[f"FactionMember+0x{at:x}"] for at in (0x188, 0x318, 0x328)] == ["Combat_Tree", "Faction_Role", "Faction_Tribe"]
    assert got["FactionMgr[0x98]+0x0"] == got["Faction+0xd8"] == "Faction_Definition"


# -- the exes --------------------------------------------------------------------------------------------
@pytest.mark.parametrize("build", BUILDS)
def test_the_exe_s_own_lookup_finds_captains(request, docs, build):
    """The function is run on made-up factions; and with the key's two places taken the other way round, it finds none."""
    pe, find = request.getfixturevalue(f"{build.split('-')[0]}_table").pe, docs[build]["lookup"]
    shapes = Shapes(committed(build, "saved"))
    shapes.links.update({(at["at"].partition("+")[0], int(at["at"].partition("+")[2], 16)): at["to"] for at in docs[build]["links"]})
    made_up = savedwork.Factions(shapes, find["of"], tuple(find["path"]))
    assert made_up.finds(pe, int(find["function"], 16), 0, find["key"], (find["record"], find["number"]))
    assert not made_up.finds(pe, int(find["function"], 16), 0, find["key"], (find["record"], find["number"] + 4))
