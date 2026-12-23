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
from test_growing import ADD, COUNT, END, ENTER, FULL, LEAVE, MORE, MOVE, OWNS, refers
from test_savefile import GAME, OF, T, WORLD, loop
from test_setnames import made
from test_startup import CONST, RET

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


STRNCPY = CONST + 0x400                                 # the import slot of strncpy_s, behind the texts


def work_of(functions, shape=None, settings=None, leaves=()):
    """(the Work over the made-up game and these functions, {name: rva}). `shape(doc)` changes what saved.json says; `settings`:
    {a function's name: what getters.returns says of it}; `leaves`: functions .pdata does not list."""
    copies = T(" strncpy_s") - 1                         # its name, a hint of two bytes in front
    reader, sym = made({**GAME, **functions}, const=T.raw.ljust(0x400, b"\0") + struct.pack("<Q", copies))
    BindingReader._call_sites(reader)
    doc = json.loads(json.dumps(saved.document(*saved.modeled(reader, never, reader._block, OF))))
    if shape:
        shape(doc)
    pe = reader.pe
    keep = [i for i, a in enumerate(pe._fn_begin) if a not in {sym[n] for n in leaves}]
    pe._fn_begin, pe._fn_end = [pe._fn_begin[i] for i in keep], [pe._fn_end[i] for i in keep]
    pe._fn_unwind = [0] * len(keep)
    return savedwork.worked_on(reader, never, reader._block, doc, {p: f"0x{g:x}" for g, p in OF.items()}, (),
                               {sym[n]: s for n, s in (settings or {}).items()}, sym.get("free")), sym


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
    s.links["Mgr", (0x70,)] = "Pool"
    assert s.lead("Mgr", (0x70,), 4) == Place("Pool", (), 4) and s.lead("Mgr", (0x70, 8)) == Place("Mgr")
    s.links["Pool", (0x18 + 0x10,)] = "Pool"           # past a Pool's named fields, so not where one lies in place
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
    assert set(work.uses({sym["get"]: "Orc/Kind"})["Captain"][0x60,]) >= {("record Orc/Kind", 8), ("pointer", 8)}          # it reads the record through it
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
    assert links(work) == {("World", (0x90,)): "Lair"} and (0x28,) in work.uses()["Lair"] and work.why == {("World", (0x90,)): sym["puts"]}
    assert links(work_of({"puts": puts, "more": [*CAPTAIN, st("rax", 0x90, "rcx"), RET], "reads": READS_LINK})[0]) == {}
    assert links(work_of({"puts": puts, "more": [*LAIR, "4883C108", st("rax", 0x90, "rcx"), RET], "reads": READS_LINK})[0]) == {}


# -- lists, references and links ------------------------------------------------------------------------
def walks(at, step, *body, end=8, before=()):
    """While (cursor != last) body, over the World's list at `at`."""
    return [*WORLD_IN, ld("rcx", "rax", at), ld("rdx", "rax", at + end), *before, *loop([*body, f"4883C1{step:02X}"], test="483BCA"), RET]


COUNTED = ["8BD2", "486BD218", "4803D1"]                 # the end of an array: rcx + 0x18 * edx


def lists(work):
    return dict(work.shapes.lists)


def test_a_list_the_code_walks():
    """From the first to the last, or as many as there are; what is read of its elements is filed under it."""
    work, sym = work_of({"main": walks(0xA0, 0x18, ld4("rbx", "rcx", 4), before=[mv("rsi", "rcx")])})         # rsi stands still: no step
    row = {"how": "range", "end": 8, "stride": 0x18}
    assert lists(work) == {("World", (0xA0,)): row} and work.why["World", (0xA0,)] == sym["main"]
    assert work._known("World", (0xA0,)) and work._known("World", (0xA8,)) and not work._known("World", (0xB0,))             # its end is its own
    assert [p for p in work.uses()["World"] if len(p) == 2 and p[0] == 0xA0] == [(0xA0, 4)]
    counted = [*WORLD_IN, ld("rcx", "rax", 0xA0), ld4("rdx", "rax", 0xA8), *COUNTED, *loop([ld4("rbx", "rcx", 4), "4883C118"], test="483BCA"), RET]
    assert lists(work_of({"main": counted})[0]) == {("World", (0xA0,)): {**row, "how": "array"}}
    assert lists(work_of({"main": walks(0x20, 8)})[0]) == {}                                   # the save code names that one


def test_an_element_is_handed_on():
    """Once the list is known: what the function it is handed to reads is the element's."""
    game = {"main": ["4883EC28", *walks(0xA0, 0x18, ("E8", "reads"))[:-1], "4883C428", RET], "reads": [ld4("rax", "rcx", 0xC), RET]}
    assert (0xA0, 0xC) in work_of(game)[0].uses()["World"]


def test_a_list_all_find_alike():
    """One that two find of other widths, or whose end two read at other places, is none."""
    one = walks(0xA0, 0x18, ld4("rbx", "rcx", 4))
    assert lists(work_of({"main": one, "more": walks(0xA0, 0x20)})[0]) == {}
    assert lists(work_of({"main": one, "more": [*WORLD_IN, ld("rcx", "rax", 0xA0), ld4("rdx", "rax", 0xB0), *COUNTED, "483BCA", RET]})[0]) == {}


def test_a_cursor_moved_before_the_loop_is_no_step():
    """It begins 8 bytes into the first element: MSVC adds that once."""
    moved = [*WORLD_IN, ld("rcx", "rax", 0xA0), "4883C108", *loop([ld4("rbx", "rcx", 4), "4883C118"], test="85D2"), RET]
    work = work_of({"main": walks(0xA0, 0x18), "moved": moved})[0]
    assert [r["stride"] for r in lists(work).values()] == [0x18] and (0xA0, 0xC) in work.uses()["World"]


def test_a_list_in_an_element():
    """And what an element's pointer leads to: a Lair's address is stored there."""
    inner = [ld("rsi", "rcx", 0), ld("rdi", "rcx", 8), *loop([ld("rbx", "rsi", 0), "4883C610"], test="483BF7")]
    work = work_of({"main": walks(0xA0, 0x18, *inner)})[0]
    assert lists(work)["World", (0xA0, 0)] == {"how": "range", "end": 8, "stride": 0x10}
    puts = [*LAIR, ld("rdx", "rax", 0xA0), st("rdx", 0x10, "rcx"), RET]
    reads = walks(0xA0, 0x18, ld("rsi", "rcx", 0x10), ld4("rbx", "rsi", 0x28))
    work = work_of({"puts": puts, "reads": reads})[0]
    assert links(work) == {("World", (0xA0, 0x10)): "Lair"} and (0x28,) in work.uses()["Lair"]


def test_what_a_found_list_leads_through():
    s = of_objects(**MADE)
    s.lists["Mgr", (0x100, 0x30)] = {"how": "range", "end": 8, "stride": 0x10}
    assert s.lead("Mgr", (0x100, 0x30), 0x24) == Place("Mgr", (0x100, 0x30), 4) == s.lead("Mgr", (0x100, 0x38), -0xC)
    assert s.slot("Mgr", (0x100, 0)) == (MADE["Mgr"][-1]["of"]["fields"][0], 0) and s.slot("Mgr", (0x100, 0x30, 4)) == (None, 4)
    s.lists["Mgr", (0x60,)] = {"how": "array", "end": 8, "stride": 0x10}
    assert s.lead("Mgr", (0x60,), 0x14) == Place("Mgr", (0x60,), 4) and not s.lead("Mgr", (0x68,), 4).known          # its count leads nowhere
    assert s.is_one("Mgr", (0x100, 0)) and not s.is_one("Mgr", (0x44,)) and not s.is_one("Mgr", (0x70, 4))          # in a Pool; through what is not known


KEEPS = {"keep": [st("rcx", 0x18, "rcx"), RET], "keeps": fn(*WORLD_IN, lea("rcx", "rax", 0xC0), ("E8", "keep"))}


def test_a_reference_holds_its_own_address():
    """0x18 bytes on, stored in what the function is handed: one read out of an object may be another of its kind."""
    work, sym = work_of(KEEPS)
    assert work.references() == {("World", (0xC0,)): sym["keep"]}
    assert work_of({**KEEPS, "keep": [lea("rdx", "rcx", 8), st("rcx", 0x18, "rdx"), RET]})[0].references() == {}
    work, _sym = work_of({"main": fn(*WORLD_IN, st("rax", 0x18, "rax"))})
    assert work.references() == {} and links(work_of({"main": fn(*WORLD_IN, st("rax", 0x90, "rax"))})[0]) == {}         # nor does it lead to another World


def test_a_function_that_takes_a_reference_takes_no_other_thing():
    """What it reads where a reference has its target it reads of each it is handed."""
    both = {**KEEPS, "one": fn(*WORLD_IN, lea("rcx", "rax", 0xC0), ("E8", "gets")), "two": fn(*WORLD_IN, lea("rcx", "rax", 0xF0), ("E8", "gets"))}
    assert set(work_of({**both, "gets": [ld("rax", "rcx", 0x20), RET]})[0].references()) == {("World", (0xC0,)), ("World", (0xF0,))}
    assert set(work_of({**both, "gets": [ld("rax", "rcx", 0x10), RET]})[0].references()) == {("World", (0xC0,))}


def test_a_linked_list_s_head_leads_to_itself():
    """Both ways."""
    def head(*body):
        return work_of({"clear": [*body, RET], "main": fn(*WORLD_IN, lea("rcx", "rax", 0xC0), ("E8", "clear"))})
    work, sym = head(st("rcx", 0, "rcx"), st("rcx", 8, "rcx"))
    assert work.heads() == {("World", (0xC0,)): sym["clear"]}
    assert head(st("rcx", 0, "rcx"))[0].heads() == head(st("rcx", 8, "rcx"))[0].heads() == {}


# -- arrays in place, and sizes ---------------------------------------------------------------------------
STOP = ["7302", "EB0B", "C704250000000000000000"]        # past the last the game stops
NTH = {"nth": ["4883FA03", *STOP, "48C1E204", "488D0411", RET]}            # 3 elements of 0x10 bytes
ASKS = [*WORLD_IN, lea("rcx", "rax", 0x100), "33D2", ("E8", "nth"), ld4("rbx", "rax", 4)]


def arrays(work):
    return {at: (r["count"], r["stride"]) for at, r in work.shapes.arrays.items()}


def test_an_array_in_place():
    """What is done to any element is filed under the first; past the last nothing is."""
    reads = [*WORLD_IN, ld4("rbx", "rax", 0x118), ld4("rbx", "rax", 0x13C), RET]
    work, sym = work_of({**NTH, "main": fn(*ASKS), "reads": reads})
    assert arrays(work) == {("World", (0x100,)): (3, 0x10)} and work.why["World", (0x100,)] == sym["main"]
    assert {p for p in work.uses()["World"] if 0x100 <= p[0] < 0x140} == {(0x104,), (0x108,), (0x13C,)}
    jumps = work_of({**NTH, "main": [*WORLD_IN, lea("rcx", "rax", 0x100), "33D2", ("E9", "nth")], "reads": reads})[0]
    assert arrays(jumps) == arrays(work), "asked for by a jump"


ADDS = {"adds": [END, *COUNT, *FULL, *ADD, *MOVE]}       # adds an element of 8 bytes to a list


def handed(at, to="adds", arg="rcx"):
    """The address of a place of the World handed to a function."""
    return fn(*WORLD_IN, lea(arg, "rax", at), ("E8", to))


def test_a_list_the_game_grows():
    """One whose address is handed first to a function that adds to one is a list, as wide as that adds; to one that frees it, not saying how wide an
    element is, only where something else shows it. So is one the save code goes over."""
    work, sym = work_of({**ADDS, "main": handed(0xA0), "second": handed(0xC0, arg="rdx"), "named": handed(0x20)})
    assert lists(work) == {("World", (0xA0,)): {"how": "range", "end": 8, "stride": 8}} and work.why["World", (0xA0,)] == sym["adds"]
    assert work.grown() == {("World", (0xA0,)): {sym["adds"]: 8}, ("World", (0x20,)): {sym["adds"]: 8}} and work.makes() == []
    frees = {"frees": [*ENTER, *OWNS, *LEAVE], **MORE, "main": handed(0xA0, "frees")}
    work, sym = work_of(frees)
    assert lists(work) == {} and work.grown() == {("World", (0xA0,)): {sym["frees"]: 0}}
    work, sym = work_of({"list": walks(0xA0, 0x18), **frees})
    assert lists(work) == {("World", (0xA0,)): {"how": "range", "end": 8, "stride": 0x18}} and work.why["World", (0xA0,)] == sym["list"]
    work, sym = work_of({"list": walks(0xA0, 8), **frees, **ADDS, "more": handed(0xA0)})
    assert lists(work)["World", (0xA0,)]["stride"] == 8 and work.grown() == {("World", (0xA0,)): {sym["frees"]: 0, sym["adds"]: 8}}
    assert sym["list"] < sym["frees"] < sym["adds"] == work.why["World", (0xA0,)]
    assert savedwork.document(work, GOT, {})["grown"] == [{"at": "World+0xa0", "size": 8, "by": f"0x{sym['frees']:x}"}]


def test_a_list_freed_where_it_lies():
    """One that code of a function's own frees (growing.freed) is one the game grows, and a list where something else shows how wide an element is,
    counting them included; one whose elements are only counted is a list, but none the game is seen to grow."""
    asks = ["80BBB400000000", "7413", ld("rcx", "rbx", 0xA0), ("E8", "free"), "C683B400000000"]             # if (owned) { free(first); owned = false }
    clears = ["4883A3A000000000", "4883A3A800000000", "83A3B000000000"]
    counts = [ld("rdx", "rbx", 0xA8), ld("rdx", "rbx", 0xA0, "482B"), "48C1FA04"]                             # rdx = (last - first) / 16

    def of(*body, **more):
        work, sym = work_of({"free": ["0F0B"], "main": ["53", "4883EC20", *WORLD_IN, "488BD8", *body, "4883C420", "5B", RET], **more})
        return lists(work), {k: {n: s for n, a in sym.items() for f, s in fns.items() if f == a} for k, fns in work.grown().items()}
    at = "World", (0xA0,)
    listed = {at: {"how": "range", "end": 8, "stride": 16}}
    assert of(*counts, *asks, *clears) == (listed, {at: {"main": 0}}) and of(*asks, *clears) == ({}, {at: {"main": 0}}) and of(*counts) == (listed, {})
    assert of(*counts, *counts[:2], "48C1FA03", *asks, *clears) == ({}, {at: {"main": 0}}) and of(*counts, *counts[:2], "48C1FA03") == ({}, {}), "counted two ways"
    assert of(*asks, *clears, more=handed(0xA0), **ADDS) == ({at: {**listed[at], "stride": 8}}, {at: {"main": 0, "adds": 8}}), "and another function adds"
    more = {"frees": [*ENTER, *OWNS, *LEAVE], **MORE, "second": handed(0xA0, "frees")}
    assert of(*counts, *asks, *clears, **more)[1] == {at: {"main": 0, "frees": 0}}


def test_a_step_in_an_element():
    """What adds one says how long an element is: a step it is a multiple of goes over an array in it, any other contradicts it."""
    def after(step, **more):
        return lists(work_of({**ADDS, "main": handed(0xA0), "list": walks(0xA0, step), **more})[0])
    assert after(4) == after(8) == {("World", (0xA0,)): {"how": "range", "end": 8, "stride": 8}}
    assert after(0x18) == after(5) == {}
    counted = [*WORLD_IN, ld("rcx", "rax", 0xA0), ld4("rdx", "rax", 0xB0), "8BD2", "488D14D1", "483BCA", RET]            # rdx = rcx + 8 * edx
    assert after(8, other=counted) == {}, "nor does one that ends elsewhere"


def test_the_references_of_a_list_that_grows():
    """What adds one makes a reference in it: it lies in every element, with its table, whatever a walk of the code sees."""
    work, sym = work_of({"adds": refers(at=8, wide=0x30, table=("4C8D0D", T(" strncpy_s")), hidden=True), "main": handed(0xA0)})
    at = "World", (0xA0, 8)
    assert lists(work)["World", (0xA0,)]["stride"] == 0x30 and work.makes() == [(at, sym["adds"], T(" strncpy_s"))]
    assert work.own(savedwork.ITSELF) == {} and work.references() == {at: sym["adds"]} and work.tables()[at] == {T(" strncpy_s"): sym["adds"]}


def test_what_is_no_array_of_an_object():
    """Two functions that index a place otherwise, one over a field that has a name, and one in such a field: a list's end."""
    more = {"five": ["4883FA05", *STOP, "48C1E204", "488D0411", RET], "main": fn(*ASKS)}
    also = fn(*WORLD_IN, lea("rcx", "rax", 0x100), "33D2", ("E8", "five"))
    assert arrays(work_of({**NTH, **more, "also": also})[0]) == {}
    assert arrays(work_of({**NTH, "main": fn(*WORLD_IN, lea("rcx", "rax", 0), "33D2", ("E8", "nth"))})[0]) == {}
    two = ["4883FA02", *STOP, "488D0491", RET]
    assert arrays(work_of({"two": two, "main": fn(*WORLD_IN, lea("rcx", "rax", 0x28), "33D2", ("E8", "two"))})[0]) == {}


def test_an_array_of_another_object():
    """An offset is in it only in the object that has it, and in what the same path leads to."""
    s = of_objects(**MADE)
    s.arrays["Mgr", (0x100, 0x30)] = {"count": 2, "stride": 8}
    assert [s.folded("Mgr", (0x100,), off) for off in (0x2C, 0x34, 0x3C, 0x40)] == [0x2C, 0x34, 0x34, 0x40]
    assert s.folded("Mgr", (), 0x3C) == s.folded("Pool", (0x100,), 0x3C) == 0x3C
    assert s.lead("Mgr", (0x100,), 0x3C) == Place("Mgr", (0x100,), 0x34) and s.lead("Mgr", (), 0x3C) == Place("Mgr", (), 0x3C)
    s.links["Mgr", (0x100, 0x30)] = "Box"
    assert s.lead("Mgr", (0x100, 0x38)) == Place("Box"), "a pointer in the second, in an element of a list"


def test_an_array_that_begins_past_the_address():
    """The function is handed the address of what holds it."""
    past = ["4883FA03", *STOP, "48C1E204", "488D441110", RET]                # lea rax, [rcx + rdx + 0x10]
    work, _sym = work_of({"nth": past, "main": fn(*ASKS)})
    assert arrays(work) == {("World", (0x110,)): (3, 0x10)} and (0x114,) in work.uses()["World"]


def test_an_array_in_an_array():
    """Whole in an element, the second's too; not over the edge of one."""
    def inner(at):
        return {**NTH, "two": ["4883FA02", *STOP, "488D0491", RET], "main": fn(*ASKS), "in": fn(*WORLD_IN, lea("rcx", "rax", at), "33D2", ("E8", "two"))}
    assert arrays(work_of(inner(0x118))[0]) == {("World", (0x100,)): (3, 0x10), ("World", (0x108,)): (2, 4)}
    assert arrays(work_of(inner(0x10C))[0]) == {("World", (0x100,)): (3, 0x10)}


def test_an_array_built_by_the_compiler_s_function():
    """What builds an element is handed each of them: what it does is done to the first."""
    build = ["53", "56", "57", "55", "4883EC28", "488BD9", "488BF2", "498BF8", "498BE9", "488BCB", "FFD5", "4803DE", "48FFCF", "75F3",
             "4883C428", "5D", "5F", "5E", "5B", RET]
    main = fn(*WORLD_IN, lea("rcx", "rax", 0x100), "BA10000000", "41B803000000", ("4C8D0D", "one"), ("E8", "build"))
    work, _sym = work_of({"build": build, "one": [ld4("rax", "rcx", 0xC), RET], "main": main})
    assert arrays(work) == {("World", (0x100,)): (3, 0x10)} and (0x10C,) in work.uses()["World"]
    not_so = work_of({"build": [RET], "one": [ld4("rax", "rcx", 0xC), RET], "main": main})[0]
    assert arrays(not_so) == {} and (0x10C,) not in not_so.uses()["World"]


def test_what_was_found_of_another_element_is_the_first_s():
    """A pointer in the second leads to a Lair before the array is known: it is seen only where a World is known to be."""
    puts = [*LAIR, st("rax", 0x118, "rcx"), st("rax", 0x90, "rax"), RET]
    other = fn(*WORLD_IN, lea("rcx", "rax", 0x118), ("E8", "takes"))
    later = {**NTH, "puts": puts, "other": other, "takes": [ld4("rax", "rcx", 4), RET], "bears": [*CAPTAIN, st("rcx", 0x78, "rax"), RET],
             "main": fn(*CAPTAIN, ld("rax", "rcx", 0x78), *ASKS[2:])}
    work, sym = work_of(later)
    assert arrays(work) == {("World", (0x100,)): (3, 0x10)}
    assert links(work) == {("World", (0x108,)): "Lair", ("Captain", (0x78,)): "World"} and set(work.why) == {*links(work), ("World", (0x100,))}
    assert work.given[sym["takes"], 0] == {(Place("World", (), 0x108), frozenset())}


def test_a_pointer_in_an_element_known_after_the_array():
    """Who read one through the third element is read again, once with the array and once with where the pointer leads: to a Lair, on to its
    World and to that one's Lair, further than a path is followed that begins at the first World."""
    work = work_of({**NTH, "main": fn(*ASKS), "puts": [*LAIR, st("rax", 0x118, "rcx"), st("rcx", 0x18, "rax"), RET],
                    "reads": [*WORLD_IN, ld("rcx", "rax", 0x128), ld("rcx", "rcx", 0x18), ld("rcx", "rcx", 0x128), ld4("rbx", "rcx", 0x2C), RET]})[0]
    assert links(work) == {("World", (0x108,)): "Lair", ("Lair", (0x18,)): "World"} and (0x2C,) in work.uses()["Lair"]


def test_the_size_an_object_is_freed_with():
    """One, which its named fields fit in; an element of a list has none of its own here."""
    def freed(*sizes, way=LAIR):
        work, sym = work_of({"free": [RET], **{f"main{i}": fn(*way, "BA" + struct.pack("<i", n).hex(), ("E8", "free")) for i, n in enumerate(sizes)}})
        assert all(fn_ == sym["main0"] for _n, fn_ in work.sizes().values())
        return {name: n for name, (n, _fn) in work.sizes().items()}
    assert freed(0x80) == {"Lair": 0x80} == freed(0x80, 0x80) and freed(0x80, 0x88) == {} == freed(4)
    assert freed(0x80, way=[*LAIR, "4883C108"]) == {}, "a place in it"


def test_the_room_of_a_text():
    """What strncpy_s is handed with its address, here or in a function that is handed it; two are none."""
    def of(*body, more=()):
        work, sym = work_of({"main": fn(*CAPTAIN, *body), "copy": ["BA20000000", ("48FF25", STRNCPY)], **dict(more)})
        assert all(f == sym["main"] for said in work.rooms().values() for f in said.values())
        return {r["at"]: r["size"] for r in savedwork.document(work, GOT, {})["rooms"]}
    text, there = "4883C160", ("E8", "copy")
    assert of(text, "BA30000000", ("FF15", STRNCPY)) == {"Captain+0x60": 0x30} and of(text, there) == {"Captain+0x60": 0x20}
    assert of(text, there, *CAPTAIN, text, "BA30000000", ("FF15", STRNCPY)) == {} == of(text, "BA30000000", ("E8", "taker"), more={"taker": [RET]})
    assert savedwork.document(work_of({"main": [*CAPTAIN, text, ("E9", "copy")], "copy": ["BA20000000", ("48FF25", STRNCPY)]})[0], GOT, {})["rooms"][0]["size"] == 0x20


def test_what_is_handed_a_size_that_is_not_freed():
    """By another function than the one that all the classes' destructors call."""
    assert work_of({"free": [RET], "other": [RET], "main": fn(*LAIR, "BA80000000", ("E8", "other"))})[0].sizes() == {}


def test_the_function_the_classes_free_with():
    def row(at):
        return {"vtable": {"destructor": {"frees": "0x80", "delete": at} if at else None}}
    assert savedwork.free_of([row("0x10"), row(None), {"vtable": {}}, row("0x10")]) == 0x10
    assert savedwork.free_of([row("0x10"), row("0x20")]) is None is savedwork.free_of([row(None)])


def test_a_reference_whose_tables_say_two():
    """It holds a table of each of two kinds: what it leads to is not known."""
    a, b, both = (("World", (at,)) for at in (0xC0, 0xF0, 0x120))
    leads = {("World", (0xE0,)): "Lair", ("World", (0x110,)): "Captain"}
    assert savedwork.Work.targets([a, b, both], {a: {1: 0}, b: {2: 0}, both: {1: 0, 2: 0}}, leads) == {a: "Lair", b: "Captain"}


def test_a_table_of_references():
    """A place that holds a table a reference does is one, and leads where the others that hold it do; a table that two kinds hold says nothing."""
    def holds(at, *names):
        return [x for n in names for x in (("488D15", T(n)), st("rax", at, "rdx"))]
    keep = [st("rcx", 0x18, "rcx"), RET]
    game = {"keep": keep, "main": fn(*WORLD_IN, *holds(0xC0, "all", "lairs"), *holds(0xF0, "lairs"), *holds(0x120, "all"), *holds(0x150, "more"),
                                     lea("rcx", "rax", 0xC0), ("E8", "keep")),
            "puts": [*LAIR, st("rax", 0xE0, "rcx"), RET], "bears": [*CAPTAIN, ("488B05", WORLD), ld("rax", "rax", 0x68), st("rax", 0x140, "rcx"), RET]}
    work, _sym = work_of(game)
    tables = work.tables()
    refs = work.references(tables)
    assert {p[0] for _n, p in refs} == {0xC0, 0xF0, 0x120}
    assert links(work) == {("World", (0xE0,)): "Lair", ("World", (0x140,)): "Captain"}
    assert {p[0]: to for (_n, p), to in work.targets(refs, tables, links(work)).items()} == {0xC0: "Lair", 0xF0: "Lair", 0x120: "Captain"}
    (lairs,), (every,) = tables["World", (0xF0,)], tables["World", (0x120,)]
    functions = {lairs: [2, 0x77], every: [1]}
    rows = {r["at"]: r for r in savedwork.document(work, GOT, {}, slots=lambda t: functions.get(t, []))["references"]}
    assert {at: (r["tables"], r.get("type")) for at, r in rows.items()} == {
        "World+0xc0": ([f"0x{t:x}" for t in sorted((lairs, every))], "0x77"), "World+0xf0": ([f"0x{lairs:x}"], "0x77"), "World+0x120": ([f"0x{every:x}"], None)}
    assert not any("tables" in r for r in savedwork.document(work, GOT, {})["references"]), "what has no function is no table"
    alone = {("World", (0xC0,)): "Lair", ("World", (0x120,)): "Captain"}
    assert work.targets(refs, {at: {1: 2} for at in refs}, {(n, (p[0] + 0x20,)): to for (n, p), to in alone.items()}) == alone


def test_a_pointer_handed_to_an_object_s_function():
    """One that reads a named place of the only object it is otherwise handed; the start is any object's."""
    def game(off):
        return {"digs": [ld4("rax", "rcx", off), RET], "main": fn(*LAIR, ("E8", "digs")), "hands": fn(*WORLD_IN, ld("rcx", "rax", 0x90), ("E8", "digs"))}
    assert links(work_of(game(0x10))[0]) == {("World", (0x90,)): "Lair"} and links(work_of(game(0x18))[0]) == {}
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
    keeps = fn(*WORLD_IN, mv("rcx", "rax"), ("E8", "keep"))
    more = {"keep": [st("rcx", 0x18, "rcx"), st("rcx", 0, "rcx"), st("rcx", 8, "rcx"), RET], "keeps": keeps, "list": walks(0xA0, 0x18)}
    doc, sym = (got := work_of({**KEYED, **more}, with_pools)) and savedwork.document(got[0], GOT, {}), got[1]
    by = {"by": f"0x{sym['keep']:x}"}
    assert doc["links"] == [] and doc["references"] == [{"at": "World+0x0", **by}] == doc["heads"]        # its own address leads to no other
    assert doc["lists"] == [{"at": "World+0xa0", "how": "range", "end": 8, "stride": 0x18, "by": f"0x{sym['list']:x}"}]
    assert json.loads(savedwork.dump(doc, {"generator": "g", "build": "b"})) == {"generator": "g", "build": "b", **json.loads(json.dumps(doc))}


# -- both builds -----------------------------------------------------------------------------------------
def shows(**more):
    """What one build shows: a link, a key and the lookup, and a place 4 bytes wide."""
    return {"links": [{"at": "A+0x8", "to": "B", "by": "0x10"}], "lists": [], "grown": [], "arrays": [], "sizes": [], "rooms": [], "references": [], "heads": [],
            "behind": [], "held": [], "keys": [{"in": "A", "is": "object", "at": "0x20", "by": "0x18"}], "told": [], "answers": [],
            "lookup": {"function": "0x30", "of": "Mgr", "to": "A", "path": [0], "key": 1, "record": 0, "number": 8}, "functions": 3, "getters": {},
            "classes": {"A": fields.to_json({0x40: {("float", 4): (0x50, 0x51)}})}, **more}


def test_only_what_both_builds_show_counts():
    other = shows(links=[{"at": "A+0x8", "to": "B", "by": "0x11"}], lookup={**shows()["lookup"], "function": "0x31"})
    got = savedwork.agreed({"s": shows(), "g": other})
    assert got["links"] == [{"at": "A+0x8", "to": "B", "by": {"s": "0x10", "g": "0x11"}}] and got["lookup"]["function"] == {"s": "0x30", "g": "0x31"}
    assert got["differ"] == [] and savedwork.compare(shows(), other) == {
        "alike": 1, "fuller": [], "differ": [], "one": [], "ways": 2, "lists": 0, "grown": 0, "arrays": 0, "sizes": 0, "rooms": 0, "references": 0, "heads": 0, "told": 0, "answers": 0}
    moved = shows(links=[{"at": "A+0x8", "to": "C", "by": "0x11"}], keys=[], lookup={**shows()["lookup"], "record": 8})
    got = savedwork.agreed({"s": shows(), "g": moved})
    assert (got["links"], got["keys"], got["lookup"]) == ([], [], None) and got["differ"] == ["links A+0x8 B", "links A+0x8 C", "keys A 0x20 object", "lookup"]
    assert savedwork.compare(shows(), shows(lookup=None))["differ"] == ["lookup"]
    row = {"at": "A+0x40", "count": 3, "stride": 8, "by": "0x1"}
    one, other = (shows(arrays=[{**row, "count": n}], sizes=[{"at": "A", "size": 0x60 + n, "by": "0x2"}], rooms=[{"at": "A+0x50", "size": n, "by": "0x3"}]) for n in (3, 4))
    assert savedwork.compare(one, other)["differ"] == ["arrays A+0x40 3 8", "arrays A+0x40 4 8", "sizes A 100", "sizes A 99", "rooms A+0x50 3", "rooms A+0x50 4"]
    got = savedwork.agreed({"s": one, "g": one})
    assert got["arrays"] == [{**row, "by": {"s": "0x1", "g": "0x1"}}] and got["sizes"] == [{"at": "A", "size": 0x63, "by": {"s": "0x2", "g": "0x2"}}]


def test_a_list_is_as_wide_on_both_builds():
    row = {"at": "A+0x40", "how": "range", "end": 8, "stride": 0x28, "by": "0x1"}
    assert savedwork.agreed({"s": shows(lists=[row]), "g": shows(lists=[row])})["lists"] == [{**row, "by": {"s": "0x1", "g": "0x1"}}]
    got = savedwork.agreed({"s": shows(lists=[row]), "g": shows(lists=[{**row, "stride": 8}])})
    assert got["lists"] == [] and got["differ"] == ["lists A+0x40 range 8 40", "lists A+0x40 range 8 8"]


def test_what_one_build_shows_and_the_other_only_does_not():
    """A class is shown by a method called on it, a reference by the function that makes it one: a compiler may write either out in place.
    That is no disagreement, but two classes are. A list's elements of a reference's size are references where one build shows it."""
    ways = [{"at": "A+0x8", "is": "B", "by": [["method", "0x1", 0]]}]
    got = savedwork.agreed({"s": shows(behind=ways), "g": shows()})
    assert (got["behind"], got["differ"], got["one"]) == ([], [], ["behind A+0x8 B"])
    assert savedwork.agreed({"s": shows(behind=ways), "g": shows(behind=[{**ways[0], "is": "C"}])})["differ"] == ["behind A+0x8 B", "behind A+0x8 C"]
    refs = [{"at": "A[0x40]+0x0", "by": "0x5"}, {"at": "A[0x60]+0x0", "by": "0x6"}, {"at": "A+0x80", "by": "0x7"}]
    rows = [{"at": f"A+0x{at:x}", "how": "range", "end": 8, "stride": wide, "by": "0x1"} for at, wide in ((0x40, 0x28), (0x60, 0x30))]
    got = savedwork.agreed({"s": shows(lists=rows, references=refs, heads=refs[:1]), "g": shows(lists=rows)})
    assert got["references"] == [{"at": "A[0x40]+0x0", "by": {"s": "0x5"}}] and got["heads"] == [] and got["differ"] == []
    assert got["one"] == ["references A+0x80", "references A[0x60]+0x0", "heads A[0x40]+0x0"]
    both = savedwork.agreed({"s": shows(references=refs[2:], heads=refs[2:]), "g": shows(references=refs[2:], heads=refs[2:])})
    assert both["references"] == both["heads"] == [{"at": "A+0x80", "by": {"s": "0x7", "g": "0x7"}}]


def test_a_list_grows_where_one_build_shows_it():
    """The other's compiler wrote the function out in place."""
    s, g = shows(grown=[{"at": "A+0x40", "size": 8, "by": "0x1"}, {"at": "A+0x60", "size": 0, "by": "0x2"}]), shows(grown=[{"at": "A+0x60", "size": 4, "by": "0x3"}])
    got = savedwork.agreed({"s": s, "g": g})
    assert got["grown"] == [{"at": "A+0x40", "by": {"s": "0x1"}}, {"at": "A+0x60", "by": {"s": "0x2", "g": "0x3"}}]
    assert got["one"] == ["grown A+0x40"] and got["differ"] == [] and savedwork.compare(s, g)["grown"] == 2


def test_what_the_reports_of_both_builds_tell():
    """A place by its name, a function by what it answers and is given; two of one build that answer the same are neither."""
    place = {"at": "A+0x40", "name": "level", "said": "npc_level", "kind": "number", "width": 4}
    asks = {"in": "A", "name": "score", "said": "score", "given": 1, "kind": "number", "reads": ["rdx"], "beside": {"r8": 0}, "bit": [0x10, 3]}
    s = shows(told=[{**place, "by": "0x1"}], answers=[{**asks, "function": "0x5", "by": "0x1"}])
    g = shows(told=[{**place, "by": "0x2"}], answers=[{**asks, "function": "0x6", "by": "0x2"}])
    got = savedwork.agreed({"s": s, "g": g})
    assert got["told"] == [{**place, "by": {"s": "0x1", "g": "0x2"}}] and got["differ"] == got["one"] == []
    assert [{**r, "reads": list(r["reads"]), "beside": dict(r["beside"]), "bit": list(r["bit"])} for r in got["answers"]] == [{**asks, "function": {"s": "0x5", "g": "0x6"}, "by": {"s": "0x1", "g": "0x2"}}]
    c = savedwork.compare(s, g)
    assert (c["told"], c["answers"]) == (1, 1) and "1 places and 1 functions the reports name, 0 differ |" in savedwork.compare_line(c)
    for more in ({"told": [{**place, "name": "rank", "by": "0x2"}]}, {"answers": [{**asks, "reads": [], "function": "0x6", "by": "0x2"}]},
                 {"told": [{**place, "said": "level", "by": "0x2"}]}, {"answers": [{**asks, "beside": {}, "function": "0x6", "by": "0x2"}]},
                 {"answers": g["answers"] + [{**asks, "function": "0x7", "by": "0x2"}]}):
        got = savedwork.agreed({"s": s, "g": {**g, **more}})
        assert (len(got["told"]), len(got["answers"])) == (("told" not in more), ("answers" not in more))
    rows = savedwork.proven({"s": s, "g": g}, {b: {"types": [], "enums": []} for b in "sg"}, {})["rows"]
    assert rows["A"][0x40]["told"]["name"] == "level"


def test_where_references_lead_on_both_builds():
    """One build may show it alone; two classes are a disagreement."""
    refs = {to: [{"at": "A+0x80", **({"to": to} if to else {}), "by": "0x7"}] for to in ("B", "C", "")}
    got = savedwork.agreed({"s": shows(references=refs["B"]), "g": shows(references=refs[""])})
    assert got["references"] == [{"at": "A+0x80", "to": "B", "by": {"s": "0x7", "g": "0x7"}}] and got["differ"] == []
    got = savedwork.agreed({"s": shows(references=refs["B"]), "g": shows(references=refs["C"])})
    assert got["references"] == [{"at": "A+0x80", "by": {"s": "0x7", "g": "0x7"}}] and got["differ"] == ["references A+0x80 B C"]


def test_where_the_classes_references_of_a_type_lead():
    """What a list's elements lead to where nothing of the saved objects' says it: on every build that shows their type. One whose own pointer says it
    keeps that; one of no known type, or whose builds' types lead to two classes or to none known, stays as it was."""
    def typed(**types):
        return [{"at": f"{a}+0x0", **({"type": t} if t else {}), **({"to": "Den"} if a == "B" else {}), "by": "0x7"} for a, t in types.items()]
    lists = [{"at": "O+0x8", "how": "range", "end": 8, "stride": 0x28, "by": "0x7"}]
    only = {"at": "O[0x8]+0x0", "type": "0x9", "by": "0x7"}                                  # one build's compiler wrote it out in place
    got = savedwork.agreed({"s": shows(lists=lists, references=typed(A="0x1", B="0x1", C=None, D="0x2", E="0x3")),
                            "g": shows(lists=lists, references=[*typed(A="0x4", B="0x4", C=None, D="0x5", E="0x6"), only])})["references"]
    assert {r["at"]: r.get("types") for r in got} == {"A+0x0": {"s": "0x1", "g": "0x4"}, "B+0x0": {"s": "0x1", "g": "0x4"}, "C+0x0": None,
                                                      "D+0x0": {"s": "0x2", "g": "0x5"}, "E+0x0": {"s": "0x3", "g": "0x6"}, "O[0x8]+0x0": {"g": "0x9"}}
    savedwork.lead(got, {("s", "0x1"): "NPC", ("g", "0x4"): "NPC", ("s", "0x2"): "NPC", ("g", "0x5"): "Quest", ("s", "0x3"): "NPC", ("g", "0x9"): "Quest"})
    assert {r["at"]: (r.get("to"), r.get("alike")) for r in got} == {"A+0x0": ("NPC", True), "B+0x0": ("Den", None), "C+0x0": (None, None), "D+0x0": (None, None),
                                                                     "E+0x0": (None, None), "O[0x8]+0x0": ("Quest", True)}


def test_a_disagreement_fails_the_comparison():
    cats = [{"build": {"name": b}, "classes": [], "savedwork": shows()} for b in BUILDS]
    r = compare_builds(*cats)
    line = "| What the code that works on the saved objects shows (roadmap 3.16) | 1 places alike, 0 on one build only, " \
           "2 pointers and keys, 0 lists, 0 that grow, 0 arrays in place, 0 sizes, 0 rooms of texts, 0 references and 0 heads of linked lists alike, " \
           "0 places and 0 functions the reports name, 0 differ |"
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
    row = {"at": "A+0x40", "how": "range", "end": 8, "stride": 8, "by": "0x1"}
    said = "\n".join(savedwork.report_lines(shows(lists=[row, row], references=[{"at": "A+0x50", "by": "0x1"}], sizes=[{"at": "A", "size": 0x60, "by": "0x2"}],
                                                arrays=[{"at": "A+0x58", "count": 2, "stride": 4, "by": "0x1"}])))
    assert "2 lists are walked that the save code does not name, 1 arrays in place indexed; 1 references to objects and 0 heads or nodes of linked lists." in said
    assert "- A+0x58: an array of 2, 0x4 bytes each\n- A: 0x60 bytes, freed so by 0x2" in said
    said = savedwork.report_lines(shows(told=[{"at": "A+0x40", "name": "level", "kind": "number", "width": 4, "by": "0x1"}], answers=[
        {"in": "A", "name": "score", "given": 1, "kind": "number", "reads": ["rdx"], "bit": None, "function": "0x5", "by": "0x1"}]))
    assert said[-2:] == ["- A+0x40 is reported as level (number)", "- A: 0x5 answers score (number)"]


SAVED = {"objects": [{"name": "A", "fields": [
    {"at": 0, "is": "value", "name": "Tribe", "kind": "record", "width": 8}, {"at": 8, "is": "value", "name": "Level", "kind": "uint", "width": 4},
    {"at": 0xC, "is": "value", "name": "Speed", "kind": "float", "width": 4}, {"at": 0x10, "is": "list", "name": "Kin", "of": {
        "is": "struct", "fields": [{"at": 4, "is": "value", "name": "Rank", "kind": "int", "width": 4, "signed": True}]}},
    {"at": 0x20, "is": "list", "name": "Traits", "of": {"is": "value", "kind": "record", "width": 8}},
    {"at": 0x30, "is": "flags", "width": 8, "bits": []}, {"at": 0x38, "is": "pointer", "to": {"object": "B"}}]}]}


def test_the_places_that_have_a_name():
    got = savedwork.named(SAVED)
    assert {n: sorted(v) for n, v in got.items()} == {"A": [0, 8, 0xC, 0x30], "A[0x10]": [4], "A[0x20]": [0]}
    assert got["A[0x20]"] == {0: {"is": "value", "kind": "record", "width": 8}}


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
    return savedwork.proven(docs, {b: committed(b, "schemas") for b in BUILDS}, search)


def test_the_builds_show_the_same(docs):
    c = savedwork.compare(*docs.values())
    assert (c["alike"], len(c["fuller"]), c["differ"], c["one"], c["ways"]) == (
        988, 10, [], ["behind QuestMgr[0x3d8]+0x20 Quest", "heads FactionMember[0x3b8]+0x8", "heads GauntletMgr[0x28]+0x8", *c["one"][3:]], 31)
    assert [x for x in c["one"] if x.startswith("grown")] == ["grown FactionMgr[0xc8]+0x8", *(f"grown QuestMgr{at}" for at in (
        "+0x1a8", "+0x3d8", "+0x428", "+0x478", "+0x4c8", "+0x530", "[0x518]+0x8"))]
    assert len(c["one"]) == 35 and [c[k] for k in ("lists", "grown", "arrays", "sizes", "references", "heads")] == [72, 74, 7, 10, 31, 41]
    assert all(d["functions"] > 5800 and len(d["getters"]) > 100 for d in docs.values())


def test_how_the_game_finds_a_captain(together):
    find = together["lookup"]
    assert find == {"function": {"steam-1.21": "0x18d93c", "gog-1.21": "0x1f9fd0"}, "of": "FactionMgr", "to": "FactionMember",
                    "path": [0x98, 0x28, 0x18, 0], "key": 1, "record": 0, "number": 8}
    assert [(k["in"], k["at"]) for k in together["keys"]] == [
        ("AISpawnerAmbientGangSimEvent", "0x1c8"), ("AISpawnerAmbientNemesis", "0x1c0"), ("CCharacter", "0x2708"), ("Faction", "0x160"),
        ("FactionMember", "0x2c8"), ("FactionMember[0x2e8]", "0x0"), ("FactionMgr[0x110]", "0x0"), ("InventoryItemUI", "0x8c0"), ("Participant", "0x28"), ("Relationship", "0x50"), ("Relationship", "0x60")]


def test_a_captain_s_boss_is_a_key(together):
    """The number the save code calls BossID lies beside a faction's record: the two are a key the lookup is handed."""
    at = {f["name"]: f["at"] for o in committed(BUILDS[0], "saved")["objects"] if o["name"] == "FactionMember" for f in o["fields"] if "name" in f}
    assert at["BossID"] == 0x2C8 + together["lookup"]["number"]


def test_what_leads_where(together):
    assert [(r["at"], r["to"]) for r in together["links"]] == [
        ("Faction+0x20", "FactionPool"), ("Faction+0x88", "FactionMember"), ("FactionMember+0x4f0", "SimEvent"), ("FactionMgr[0x80]+0x8", "FactionPool"),
        ("Inventory+0x1c8", "Equipment"), ("NemesisGearUnlock+0x18", "Equipment")]
    assert [(r["at"], r["is"]) for r in together["behind"]] == [
        ("FactionMember+0x48", "CCharacter"), ("Inventory+0x38", "InventoryItem"), ("QuestMgr[0x1a8]+0x20", "Quest")]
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
    """None of the 147 named places that they decide too is decided otherwise than it is saved."""
    assert savedwork.control(committed(BUILDS[0], "saved"), together["rows"]) == (147, [])


def test_the_records_of_known_types(together):
    got = {f"{n}+0x{at:x}": r["struct"] for (n, at), r in together["records"].items()}
    assert len(got) == 72 and [got[f"FactionMember+0x{at:x}"] for at in (0x188, 0x318, 0x328)] == ["Combat_Tree", "Faction_Role", "Faction_Tribe"]
    assert got["FactionMgr[0x98]+0x0"] == got["Faction+0xd8"] == "Faction_Definition" and got["FactionMember[0x198]+0x0"] == "Faction_Trait"


def test_the_lists_and_references_the_exes_agree_on(together):
    """A captain's traits, and the captains that guard one: a list of keys; what a reference leads to, its table says."""
    rows = {r["at"]: (r["how"], r["stride"]) for r in together["lists"]}
    assert rows["FactionMember+0x198"] == ("range", 8) and rows["FactionMember+0x2e8"] == ("range", 16) and rows["QuestMgr+0x1a8"] == ("range", 0x28)
    to = {r["at"]: r.get("to") for r in together["references"]}
    assert {k: v for k, v in to.items() if not k.startswith("QuestMgr")} == {
        "Faction+0x0": "FactionPool", "Faction+0x68": "FactionMember", "FactionMember+0x28": "CCharacter", "FactionMember+0x4d0": "SimEvent",
        "FactionMember[0x210]+0x0": None, "FactionMember[0x3b8]+0x0": "Quest", "FactionMgr[0x258]+0x0": None, "GauntletMgr+0x0": None,
        "GauntletMgr[0x28]+0x0": None, "QuestData+0x0": "Quest"}
    assert [v for k, v in to.items() if k.startswith("QuestMgr")] == ["Quest"] * 21
    assert {"FactionPool+0x30", "FactionPool+0x48", "FactionPool+0x60"} <= {r["at"] for r in together["heads"]}


def test_control_the_lists_that_grow(together):
    """74, 21 of them lists the save code names. The proof by a function that is handed one asks nothing of what the engine does with the other two
    parts: at all 74 the code uses a byte 0x14 on, and where it uses what lies before that, at 67, a number of 4 bytes. No list whose loops find it
    otherwise is one."""
    found, grown = {r["at"]: r for r in together["lists"]}, {r["at"] for r in together["grown"]}
    named = {f"{o['name']}+0x{f['at']:x}" for o in committed(BUILDS[0], "saved")["objects"] for f in o["fields"] if f["is"] == "list"}
    assert len(grown) == 74 and len(grown - set(found)) == 23
    assert grown - set(found) - named == {"FactionMember[0x158]+0x0", "FactionMgr[0xc8]+0x8"}, "in what a named list holds; one that Steam's code alone frees"
    assert all((found[at]["how"], found[at]["end"]) == ("range", 8) for at in grown & set(found))
    parts = []
    for at in grown:
        name, _plus, off = at.rpartition("+")
        parts.append([together["rows"][name].get(int(off, 16) + x) for x in (0x10, 0x14)])
    assert all(owns["width"] == 1 for _room, owns in parts) and [r["width"] for r, _o in parts if r is not None] == [4] * 67
    assert {r["kind"] for r, _o in parts if r is not None} <= {None, "integer"}


def test_what_the_exes_reports_tell(together):
    """The same of both. CONTROL: the bits of a captain's flags that two answers pick have those names in the exe's own enum too."""
    told = {r["at"]: (r["name"], r["kind"]) for r in together["told"]}
    assert len(told) == 17 and told["FactionMember+0x3d0"] == ("guid", "text") and told["FactionMember+0x460"] == ("created_at", "int64")
    assert told["Faction+0x250"] == ("state_id", "int64") and {r["at"]: r["said"] for r in together["told"] if r["said"] != r["name"]} == {
        "Faction+0x21e": "fort_guid", "FactionMember+0x3d0": "npc_guid"}
    names = savedwork.named(committed(BUILDS[0], "saved"))
    both = {at: (name, names[at.partition("+")[0]][int(at.partition("+")[2], 16)]["name"]) for at, (name, _kind) in told.items()
            if int(at.partition("+")[2], 16) in names[at.partition("+")[0]]}
    assert both == {
        "FactionMember+0x178": ("faction", "FactionRecord"), "FactionMember+0x188": ("class", "CombatTree"), "FactionMember+0x190": ("preset_record", "PreSetRecord"),
        "FactionMember+0x270": ("personality", "Personality"), "FactionMember+0x290": ("purpose", "Purpose"), "FactionMember+0x318": ("role", "Role"),
        "FactionMember+0x328": ("tribe", "Tribe"), "FactionMember+0x330": ("location", "Location"),
        "SimEvent+0x48": ("event_sim_name", "SimEvent"), "SimEvent+0x50": ("event_quest", "Quest")}
    answers = {(r["in"], r["name"]): r for r in together["answers"]}
    assert len(answers) == len(together["answers"]) == 16 and answers["FactionMember", "is_spy"]["function"] == {"steam-1.21": "0x1149e50", "gog-1.21": "0x11831c4"}
    enum = next(e for e in committed(BUILDS[0], "schemas")["enums"] if e["name"] == "EFactionMemberFlags")
    picked = {r["bit"][1]: r["name"] for r in answers.values() if r["bit"] and r["bit"][0] == 0x508}
    assert picked == {28: "is_spy", 25: "was_ever_preset"} and {v: n for n, v in map(tuple, enum["values"]) if v in picked} == {28: "Spy", 25: "WasEverPresetFactionMember"}
    pis = {r["name"]: (r["given"], dict(r["beside"])) for r in answers.values() if r["name"].startswith("pis_")}
    assert pis == {"pis_total": (0, {"r8": 0}), "pis_follower": (1, {"r8": 0}), "pis_importance": (2, {"r8": 0})}
    assert answers["FactionMember", "name"]["kind"] == "UTF-16 text" and answers["FactionMember", "state_id"]["said"] == "npc_state_id"
    assert [(n, list(r["reads"])) for (of, n), r in sorted(answers.items()) if of == "FactionMgr"] == [("warchief_slots_occupied", ["rdx"]), ("warchief_slots_unlocked", ["rdx"])]


def test_the_rooms_of_texts_the_exes_agree_on(together):
    """What strncpy_s is told; the save code names two of the four, the reports the others."""
    assert {r["at"]: r["size"] for r in together["rooms"]} == {
        "Equipment+0xd8": 0x20, "Faction+0x21e": 0x30, "FactionMember+0x3d0": 0x30, "FactionMember+0x498": 0x20}


def test_the_arrays_and_sizes_the_exes_agree_on(together):
    """QuestMgr has three lists of quests for each of the ways a quest starts (EQuestActivationType: 7)."""
    assert [(r["at"], r["count"], r["stride"]) for r in together["arrays"]] == [
        ("AmbushMgr+0x50", 30, 0x18), ("FactionPool+0xb4", 4, 1), ("GameDataVars+0x20", 3, 8), ("Inventory+0x18", 10, 0x28), ("Inventory+0x1a8", 15, 0x28),
        ("QuestMgr+0x1a8", 7, 0x50), ("SMCStorage+0xe0", 15, 8)]
    assert len(next(e for e in committed(BUILDS[0], "schemas")["enums"] if e["name"] == "EQuestActivationType")["values"]) == 7
    assert {r["at"]: r["size"] for r in together["sizes"]} == {
        "FactionMember": 0x528, "FactionMemberInventory": 0x100, "FactionMemberInventoryEquipment": 0x110, "FortUpgrades": 0x48, "HierarchyMenuOverrides": 0x20,
        "Item": 0x30, "LootTags": 0x18, "NemesisGearName": 0x20, "SMCStorage": 0x1C0, "SocketMgr": 0x18}


# -- the exes --------------------------------------------------------------------------------------------
@pytest.mark.parametrize("build", BUILDS)
def test_the_exe_s_own_lookup_finds_captains(request, docs, build):
    """The function is run on made-up factions; and with the key's two places taken the other way round, it finds none."""
    pe, find = request.getfixturevalue(f"{build.split('-')[0]}_table").pe, docs[build]["lookup"]
    shapes = Shapes(committed(build, "saved"))
    shapes.links.update({(at["at"].partition("+")[0], (int(at["at"].partition("+")[2], 16),)): at["to"] for at in docs[build]["links"]})
    made_up = savedwork.Factions(shapes, find["of"], tuple(find["path"]))
    assert made_up.finds(pe, int(find["function"], 16), 0, find["key"], (find["record"], find["number"]))
    assert not made_up.finds(pe, int(find["function"], 16), 0, find["key"], (find["record"], find["number"] + 4))
