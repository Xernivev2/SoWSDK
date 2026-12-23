# SPDX-License-Identifier: MIT
"""The game's save code and what it says of the objects it saves (sdkgen/savefile.py, sdkgen/saved.py, roadmap 3.16): a
small made-up game with a save format of its own, a function or a loop a rule. Both exes are read in tests/test_saved.py."""

import json
import struct

import pytest

from sdkgen import saved, savefile
from sdkgen.bindings import BindingReader
from sdkgen.insns import Decoder
from test_setnames import made
from test_startup import CONST, DATA, RET

WORLD, TRIBES = DATA + 0x10, DATA + 0x20                # a global object's pointer, a record category's
OF = {TRIBES: "World/Tribes"}
IN, OUT = ["53", "56", "57", "55", "4156", "4883EC20", "488BD9", "488BFA"], ["4883C420", "415E", "5D", "5F", "5E", "5B"]
TO_ENTRY = "488BCF"                                     # rcx = the entry the function was given, in rdi; the object is in rbx
IN_ROW = "498BCE"                                       # rcx = the entry in r14


class Texts:
    """The made-up exe's constant texts, each where it is first asked for."""

    def __init__(self):
        self.at, self.raw = {}, b""

    def __call__(self, s):
        if s not in self.at:
            self.at[s] = CONST + len(self.raw)
            self.raw += s.encode() + b"\0"
        return self.at[s]


T = Texts()


def name(s):
    return "488D15", T(s)                               # lea rdx, [the text]


def writer(tag, keep=(), store=(), first=()):
    return [*first, "53", "4883EC20", *keep, ("E8", "make"), f"C64064{tag:02X}", *store, "4883C420", "5B", RET]


FORMAT = {
    "make": ["488BC1", "33D2", RET], "find": ["488BC2", "33D2", RET],       # the name in rdx is gone after them, as in the game
    "node": writer(11, store=["488D4068"]),
    "text": writer(6, ["498BD8"], ["488BD3"], ["4D85C0", "41803800"]),
    "int": writer(4, ["418BD8"], ["89585C"]), "uint": writer(3, ["418BD8"], ["895858"]),
    "float": writer(7, ["0F28F2"], ["F30F117060"]), "record": writer(0, ["498BD8"], ["48895840"], ["4D85C0"]),
    "uint64": writer(9, ["498BD8"], ["48895848"]), "bool": writer(5, ["418AD8"], ["885865"]),
    "decoy": ["53", "4883EC20", "418BD8", ("E8", "find"), "C6406403", "895858", "4883C420", "5B", RET],    # another call's result
    "prints": ["448B435C", ("488D15", T("%ld")), "448B4358", ("488D15", T("%lu")), RET],
    **{f"get_{kind}": ["53", "4883EC20", ("E8", "find"), "4883C420", "5B", RET] for kind in ("record", "bool", "uint64", "int", "node", "float")},
}


def put(kind, called, load, entry=TO_ENTRY):
    """Save under a name what `load` leaves in r8 or xmm2."""
    return [*load, name(called), entry, ("E8", kind)]


def get(kind, called, store, entry=TO_ENTRY, before=()):
    return [*before, name(called), entry, ("E8", f"get_{kind}"), store]


def node(called):
    return [name(called), TO_ENTRY, ("E8", "node")]


def size(items):
    return sum((len(x[0]) + len("".join(x[2:]))) // 2 + 4 if isinstance(x, tuple) else len(x) // 2 for x in items)


def loop(body, test="483BF5"):
    """While (rsi != rbp) body."""
    n = size(body)
    return [test, "0F84" + struct.pack("<i", n + 5).hex(), *body, "E9" + struct.pack("<i", -(size([test]) + 6 + n + 5)).hex()]


CAPTAIN = [*put("text", "Name", ["4C8D4308"]), *put("uint", "Level", ["448B4328"]), *put("int", "Rank", ["440FBF432C"]),
           *put("int", "Kills", ["440FB7432E"]), *put("bool", "Alive", ["807B3000", "410F95C0"]),
           *put("float", "Health", ["F30F105334"]), *put("record", "Tribe", ["4C8B4338"])]
GAME = {
    **FORMAT,
    "save_captain": [*IN, *CAPTAIN, "4C8B4340", name("Seed"), TO_ENTRY, *OUT, ("E9", "uint64")],
    "load_captain": [*IN, *get("int", "Level", "894328"), *get("int", "Rank", "6689432C"), *get("bool", "Alive", "884330"),
                     *get("record", "Tribe", "48894338", before=[("4C8B05", TRIBES)]), *get("uint64", "Seed", "48894340"),
                     *get("bool", "IsNew", "884348"), *get("float", "Health", "F30F114334"), *OUT, RET],
    "save_purse": [*IN, *put("uint", "Gold", ["448B4300"]), *put("uint", "Gems", ["448B4304"]), *OUT, RET],
    "save_lair": [*IN, *put("float", "Depth", ["F30F105310"]), *OUT, RET],
    "save_world": [
        *IN,
        # an array {first +0x10, count +0x18} of 0x18-byte rows, a node each
        "488B7310", "8B4318", "488D0440", "488D2CC6",
        *loop([*node("Item"), "4C8BF0", *put("record", "Kind", ["4C8B06"], IN_ROW), *put("uint", "Count", ["448B4608"], IN_ROW), "4883C618"]),
        # a range {first +0x20, last +0x28} of pointers to captains
        "488B7320", "488B6B28", *loop([*node("Captain"), "488B0E", "488BD0", ("E8", "save_captain"), "4883C608"]),
        *node("Purse"), "488D4B40", "488BD0", ("E8", "save_purse"),             # an object that lies in this one
        *node("Lair"), "488B4B30", "488BD0", ("E8", "save_lair"),               # one it points to
        *OUT, RET],
    "load_world": [*IN, *get("node", "Captain", "488BD0"), "488B4B20", "488B09", ("E8", "load_captain"), *OUT, RET],
    "save_game": [*IN, *node("World"), "488BD0", ("488B0D", WORLD), "488B4968", ("E8", "save_world"), *OUT, RET],
}


def model(functions=(), of=None, enums=()):
    reader, sym = made({**GAME, **dict(functions)}, const=T.raw.ljust(0x400, b"\0"))
    BindingReader._call_sites(reader)
    f, m = saved.modeled(reader, lambda _t: False, reader._block, OF if of is None else of, enums)
    return f, m, sym


def bare(x):
    """Rows without the addresses that show them."""
    if isinstance(x, dict):
        return {k: bare(v) for k, v in x.items() if k not in ("where", "functions")}
    return [bare(v) for v in x] if isinstance(x, list) else x


def objects(functions=(), of=None, enums=()):
    return {o["name"]: o for o in bare(model(functions, of, enums)[1].rows())}


def value(at, called, kind, width, **more):
    return {"at": at, "is": "value", "saved": True, "name": called, "kind": kind, "width": width, **more}


# -- the format ----------------------------------------------------------------------------------------
def test_the_format_is_found_by_its_shape():
    f, _m, sym = model()
    assert {t: k for t, k in f.writers.items()} == {sym[k]: k for k in ("node", "text", "int", "uint", "float", "record", "uint64", "bool")}
    assert f.readers == {sym[f"get_{k}"]: k for k in ("record", "bool", "uint64", "int", "node", "float")}
    assert (f.maker, f.finder, f.tag, f.node) == (sym["make"], sym["find"], 0x64, 11)
    assert f.places == {(0x5C, 4): "int", (0x58, 4): "uint", (0x60, 4): "float", (0x40, 8): "record", (0x48, 8): "uint64", (0x65, 1): "bool"}


def test_a_captain_s_values():
    got = objects()["Captain"]["fields"]
    assert got == [value(8, "Name", "text", 1), value(0x28, "Level", "uint", 4), value(0x2C, "Rank", "int", 2, signed=True),
                   value(0x2E, "Kills", "int", 2), value(0x30, "Alive", "bool", 1), value(0x34, "Health", "float", 4),
                   value(0x38, "Tribe", "record", 8, category=["World/Tribes"]), value(0x40, "Seed", "uint64", 8),
                   {**value(0x48, "IsNew", "bool", 1), "saved": False}]


def test_the_world_holds_lists_and_objects():
    world = objects()["World"]
    assert world["ways"] == [{"global": f"0x{WORLD:x}", "path": [0x68]}]
    assert world["fields"] == [
        {"at": 0x10, "is": "list", "name": "Item", "how": "array", "end": 8, "stride": 0x18, "of": {"is": "struct", "fields": [
            value(0, "Kind", "record", 8, category=[]), value(8, "Count", "uint", 4)]}},
        {"at": 0x20, "is": "list", "name": "Captain", "how": "range", "end": 8, "stride": 8,
         "of": {"is": "pointer", "name": "Captain", "to": {"object": "Captain"}}},
        {"at": 0x30, "is": "pointer", "name": "Lair", "to": {"object": "Lair"}},
        {"at": 0x40, "is": "object", "name": "Purse", "object": "Purse"}]


def test_what_a_number_is_printed_as_is_its_sign():
    """A place printed both ways, or never, says no sign, and its writer saves no known kind of value."""
    both = [*FORMAT["prints"][:-1], "448B435C", ("488D15", T("%lu")), RET]
    f, _m, sym = model({"prints": both})
    assert sym["int"] not in f.writers and f.writers[sym["uint"]] == "uint" and (0x5C, 4) not in f.places
    assert savefile.printed(made({"prints": both}, const=T.raw)[0].pe) == {0x58: "uint"}


def test_a_reader_is_of_the_kind_its_names_have_in_common():
    """Called with a name saved as a number and with one saved as a bool, it reads neither."""
    f, _m, sym = model({"load_lair": [*IN, *get("bool", "Gold", "90"), *OUT, RET]})
    assert sym["get_bool"] not in f.readers and f.readers[sym["get_int"]] == "int"


# -- one value -----------------------------------------------------------------------------------------
def purse(*body):
    """The fields of the purse a function saves."""
    return objects({"save_purse": [*IN, *body, *OUT, RET]}).get("Purse", {}).get("fields")


GOLD = value(0, "Gold", "uint", 4)


def test_a_text_lies_in_the_object_or_behind_a_pointer():
    assert purse(*put("text", "Owner", ["4C8D4318"]), *put("text", "Maker", ["4C8B4320"])) == [
        value(0x18, "Owner", "text", 1), value(0x20, "Maker", "text", 8)]


def test_a_bool_is_its_field_s_truth():
    """`x != 0` is the field; `x == 0` is not, nor `x != 5`, nor a flag set after another compare."""
    assert purse(*put("bool", "Open", ["8B4308", "85C0", "410F95C0"])) == [value(8, "Open", "bool", 1)]
    for load in (["807B0800", "410F94C0"], ["807B0805", "410F95C0"], ["807B0800", "83FE05", "410F95C0"]):
        assert purse(*put("bool", "Open", load), *put("uint", "Gold", ["448B4300"])) == [GOLD]


def test_a_value_the_code_works_out_is_no_field():
    """The sum of two fields, or what a call returns."""
    for load in (["448B4304", "44034308"], ["488BCB", ("E8", "find"), "448BC0"]):
        assert purse(*put("uint", "Sum", load), *put("uint", "Gold", ["448B4300"])) == [GOLD]


def test_a_writer_written_out_in_place():
    """The entry made, its tag and its value stored: the place says the kind, whichever writer it is."""
    out = [name("Gems"), TO_ENTRY, ("E8", "make")]
    assert purse("8B6B04", *out, "C6406403", "896858") == [value(4, "Gems", "uint", 4)]
    assert purse("8B6B04", *out, "C6406404", "89685C") == [value(4, "Gems", "int", 4, signed=True)]
    assert purse("8B6B04", *out, "C6406404", "896850", *put("uint", "Gold", ["448B4300"])) == [GOLD], "no place of a value"


# -- values that a function picks (picks.py) ----------------------------------------------------------------
SMALL = {"has": ["488B4110", "480FA3D0", "0F92C0", RET],                # bit rdx of [rcx + 0x10]
         "let": ["4C8B4910", "4584C0", "7406", "490FABD1", "EB04", "490FB3D1", "4C894910", RET],       # and what sets it to r8b
         "nth": ["488B44D128", RET],                                    # the record at rcx + 0x28 + 8 * rdx
         "size": ["8B4104", RET], "mass": ["F30F104108", RET], "open": ["80790C00", "0F95C0", RET],
         "level": ["8B4120", "03C0", RET]}                              # twice a place: it picks none


def asks(function, k=None, of="488BCB"):
    """What `function(the object, k)` returns, in eax or xmm0."""
    return [*([f"BA{k:02X}000000"] if k is not None else []), of, ("E8", function)]


def flag(called, n):
    return put("bool", called, [*asks("has", n), "448AC0"])


def let(called, n):
    return [name(called), TO_ENTRY, ("E8", "get_bool"), "448AC0", *asks("let", n)]


def picked(*body, load=(), enums=(), **more):
    """(the purse's fields but for its gold, what is refused) of the functions that save and load it."""
    m = model({**SMALL, "save_purse": [*IN, *put("uint", "Gold", ["448B4300"]), *body, *OUT, RET],
               "load_purse": [*IN, *get("int", "Gold", "8903"), *load, *OUT, RET], "save_world": [
                   *IN, *(x for f in ("save_purse", "load_purse") for x in [*node("Purse"), "488D4B40", "488BD0", ("E8", f)]), *OUT, RET], **more}, enums=enums)[1]
    (o,) = [o for o in m.rows() if o["name"] == "Purse"]
    assert bare(o["fields"][0]) == GOLD
    return bare(o["fields"][1:]), m.refused


def bit(n, called, **more):
    return {"bit": n, "name": called, "saved": True, "loaded": False, "other": False, **more}


def flags(*bits, enum=None, at=0x10, width=8):
    return {"at": at, "is": "flags", "width": width, "enum": enum, "bits": list(bits)}


def test_a_value_a_function_returns_is_the_place_it_reads():
    """By its number, as a float, as a truth; one it works out, or handed another kind of value, is no field but asked for."""
    got, _refused = picked(*put("record", "Coin", [*asks("nth", 1), "4C8BC0"]), *put("uint", "Size", [*asks("size"), "448BC0"]),
                           *put("float", "Mass", [*asks("mass"), "0F28D0"]), *put("bool", "Open", [*asks("open"), "448AC0"]))
    assert got == [value(4, "Size", "uint", 4), value(8, "Mass", "float", 4), value(0xC, "Open", "bool", 1), value(0x30, "Coin", "record", 8, category=[])]
    for load in (("float", [*asks("size"), "0F28D0"]), ("uint", [*asks("level"), "448BC0"]), ("uint", [*asks("open"), "440FB6C0"]),
                 ("bool", [*asks("size"), "448AC0"]), ("uint", [*asks("has", 2), "440FB6C0"])):
        assert picked(*put(load[0], "Size", load[1])) == ([], [])


def test_what_the_save_code_asks_of_an_object():
    """The function and the name its answer is saved under, where it picks no place; not what is asked of what it points to,
    nor by a number, nor one name of two functions."""
    def asked(*body):
        _f, m, sym = model({**SMALL, "save_purse": [*IN, *put("uint", "Gold", ["448B4300"]), *body, *OUT, RET]})
        (o,) = [o for o in m.rows() if o["name"] == "Purse"]
        names = {f"0x{at:x}": called for called, at in sym.items()}
        return [(a["name"], a["kind"], names[a["function"]]) for a in o["asks"]]
    level = put("uint", "Level", [*asks("level"), "448BC0"])
    assert asked(*level) == [("Level", "uint", "level")] and asked(*put("uint", "Size", [*asks("size"), "448BC0"])) == []
    assert asked(*put("uint", "Level", [*asks("level", of="488B4B18"), "448BC0"])) == asked(*put("uint", "Level", [*asks("level", 3), "448BC0"])) == []
    assert asked(*level, *put("uint", "Level", [*asks("nth"), "448BC0"])) == []


def test_flags_are_bits_a_function_picks():
    """Each by its number, saved and loaded, and read out of the place by the code itself."""
    got, refused = picked(*flag("Full", 2), *flag("Lost", 36), load=[*let("Full", 2), *let("Torn", 5)])
    assert got == [flags(bit(2, "Full", loaded=True), bit(5, "Torn", saved=False, loaded=True), bit(36, "Lost"))] and not refused
    itself = put("bool", "Lost", ["488B4310", "48C1E824", "2401", "448AC0"])                    # (x >> 36) & 1
    assert picked(*itself) == ([flags(bit(36, "Lost"))], [])
    for other in (["488B4310", "48C1E824", "2403", "448AC0"], ["488B4310", "2401", "448AC0"], ["488BC3", "48C1E824", "2401", "448AC0"],
                  ["488B4310", "4883C008", "48C1E824", "2401", "448AC0"]):
        assert picked(*put("bool", "Lost", other)) == ([], []), "two bits, the lowest, the object's address's, an address's in it"
    assert picked(*put("uint", "Lost", ["488B4310", "48C1E824", "2401", "440FB6C0"])) == ([], []), "a number that is one bit"
    count = [name("Lost"), TO_ENTRY, ("E8", "get_int"), "448BC0", *asks("let", 2)]
    assert picked(load=count) == ([], []), "a number's low byte, put in a bit"


def test_a_bit_has_one_name_and_a_name_one_bit():
    """What is saved under one name comes back under it."""
    assert picked(*flag("Full", 2), load=let("Torn", 2)) == ([], ["Purse 0x10 bit 2: Full, Torn"])
    assert picked(*flag("Full", 2), *flag("Full", 3), *flag("Lost", 4)) == (
        [flags(bit(4, "Lost"))], ["Purse 0x10 bit 2: Full, which bit 3 is too", "Purse 0x10 bit 3: Full, which bit 2 is too"])


def test_flags_and_a_field_in_one_place():
    """One that lies in their bytes, or where they begin: the flags are withdrawn, what is saved as a number stays."""
    inside = value(0x14, "Size", "uint", 4)
    assert picked(*flag("Full", 2), *put("uint", "Size", ["448B4314"])) == ([inside], ["Purse 0x10: flags, and a field that lies in them"])
    assert picked(*flag("Full", 2), *put("uint", "Size", ["448B4310"])) == ([{**inside, "at": 0x10}], ["Purse 0x10: flags, and a value of its own"])
    around = put("uint64", "Seed", ["4C8B430C"])
    assert picked(*flag("Full", 2), *around) == ([value(0xC, "Seed", "uint64", 8)], ["Purse 0x10: flags, and a field that lies in them"])
    assert picked(*flag("Full", 2), *put("uint", "Size", ["448B4318"]))[0] == [flags(bit(2, "Full")), {**inside, "at": 0x18}]


def test_the_enum_that_names_the_flags():
    """Three names of its own at the same bits, none at another, every bit one of its values, and no other enum as many."""
    state = {"name": "EState", "values": [["Full", 2], ["Torn", 3], ["Lost", 36], ["Found", 5], ["Empty", 6]]}
    saves = [*flag("Full", 2), *flag("Torn", 3), *flag("Lost", 36)]

    def enum(body, *enums):
        (row,), _refused = picked(*body, enums=enums)
        return row["enum"], [b["name"] for b in row["bits"] if b["other"]]
    assert enum(saves, state) == ("EState", []) and enum([*saves, *flag("IsEmpty", 6)], state) == ("EState", ["IsEmpty"])
    assert enum(saves[len(saves) // 3:], state) == (None, []), "two names"
    assert enum([*saves, *flag("Found", 6)], state) == (None, []), "one at another bit"
    assert enum([*saves, *flag("Worn", 9)], state) == (None, []), "a bit that is none of its values"
    assert enum(saves, state, {**state, "name": "EOther"}) == (None, [])
    assert enum(saves, state, {"name": "ELess", "values": [["Full", 2], ["Torn", 3], ["Gone", 36]]}) == ("EState", [])
    assert enum([*saves, *flag("Found", 5)], state, {"name": "ELess", "values": [["Full", 2], ["Torn", 3], ["Lost", 36], ["Gone", 5]]}) == ("EState", [])


def test_a_value_saved_by_its_enum_s_name():
    """What a function that names the values of an enum makes of a place, as a text."""
    size = {"name": "ESize", "values": [["Slim", 0], ["Buff", 1], ["Stocky", 2]]}
    texts = [T(s) for s in ("Slim", "Buff", "Stocky")]
    # xor eax, eax; for each: lea rdx, [a text]; cmp ecx, i; cmove rax, rdx
    called = {"called": ["33C0", *(x for i, t in enumerate(texts) for x in (("488D15", t), f"83F9{i:02X}", "480F44C2")), RET]}

    def body(load="8B4B10"):
        return put("text", "Shape", [load, ("E8", "called"), "4C8BC0"])
    assert picked(*body(), enums=[size], **called) == ([value(0x10, "Shape", "enum", 4, enum="ESize")], [])
    assert picked(*body(), **called) == picked(*body("0FB74B10"), enums=[size], **called) == ([], []), "no enum's, or of two bytes"


def test_two_places_of_one_name_are_no_one_s():
    m = model({"save_purse": [*IN, *put("uint", "Gold", ["448B4300"]), *put("uint", "Gold", ["448B4304"]), *put("uint", "Gems", ["448B4308"]), *OUT, RET]})[1]
    assert [bare(o["fields"]) for o in m.rows() if o["name"] == "Purse"] == [[value(8, "Gems", "uint", 4)]]
    assert m.refused == ["Purse 0x0: Gold is at 2 places", "Purse 0x4: Gold is at 2 places"]


def test_one_place_of_several_names_is_a_union():
    assert purse("807B0800", "7415", *put("float", "Weight", ["F30F105300"]), *put("uint", "Gold", ["448B4300"])) == [
        {"at": 0, "is": "union", "of": [{"name": "Gold", "kind": "uint", "width": 4}, {"name": "Weight", "kind": "float", "width": 4}]}]


def test_what_is_only_loaded_gives_way_to_what_is_saved():
    """A name saved from one place and loaded into another too is the place's it is saved from."""
    load = {"load_captain": [x for x in GAME["load_captain"] if x != "884348"] + []}
    i = load["load_captain"].index(name("IsNew"))
    load["load_captain"] = load["load_captain"][:i] + [name("Alive"), *load["load_captain"][i + 1:i + 3], "884349", *load["load_captain"][i + 3:]]
    assert [f["name"] for f in objects(load)["Captain"]["fields"]] == ["Name", "Level", "Rank", "Kills", "Alive", "Health", "Tribe", "Seed"]


# -- records and their categories ------------------------------------------------------------------------
def test_the_width_is_that_of_the_widest_move():
    """Saved by its low two bytes; set to a constant in all four."""
    def width(*body):
        return next(f["width"] for f in objects({"save_captain": [*IN, *CAPTAIN, *body, *OUT, RET]})["Captain"]["fields"] if f["name"] == "Rank")
    assert width() == 2 and width("C7432C00000000") == 4 and width("48C7432C00000000") == 2, "eight bytes may be two fields"


def test_a_field_cites_the_code_that_saves_it():
    """Where one only loads it, that."""
    _f, m, sym = model()
    fields = {f["name"]: int(f["where"], 16) for o in m.rows() if o["name"] == "Captain" for f in o["fields"]}
    ends = sorted(sym.values())
    save, load = ((sym[n], next(e for e in ends if e > sym[n])) for n in ("save_captain", "load_captain"))
    assert sym["load_captain"] != sym["save_captain"] and load[0] <= fields.pop("IsNew") < load[1]
    assert all(save[0] <= at < save[1] for at in fields.values()) and len(fields) == 8


def test_a_record_s_category_is_the_one_it_is_looked_up_in():
    """Read back by the object's own loader, or by the one that reads the entry of a list's element; none where the
    category is not known."""
    def tribe(**more):
        return next(f for f in objects(**more)["Captain"]["fields"] if f["name"] == "Tribe")
    assert tribe()["category"] == ["World/Tribes"] and tribe(of={})["category"] == []
    for found in (get("node", "Item", "488BC8"), [name("Item"), TO_ENTRY, ("E8", "find"), "488B08"]):      # by a call, or by a search written out
        kinds = {"load_world": [*IN, *found, name("Kind"), ("4C8B05", TRIBES), ("E8", "get_record"), *OUT, RET]}
        assert objects(kinds)["World"]["fields"][0]["of"]["fields"][0]["category"] == ["World/Tribes"]


# -- lists ----------------------------------------------------------------------------------------------
def world(*body, **more):
    return objects({"save_world": [*IN, *body, *OUT, RET], **more})["World"]["fields"]


FIRST_LAST = ["488B7320", "488B6B28"]                   # rsi = [rbx + 0x20], rbp = [rbx + 0x28]
TRIBE_ROWS = [value(0, "Tribe", "record", 8, category=[])]


def test_a_list_of_records():
    """Its elements are the values themselves where they are as far apart as one is wide."""
    row = [*node("Tribe"), *put("record", "Tribe", ["4C8B06"], "488BC8")]
    of = {"is": "value", "saved": True, "name": "Tribe", "kind": "record", "width": 8, "category": []}
    got = world(*FIRST_LAST, *loop([*row, "4883C608"]))
    assert got == [{"at": 0x20, "is": "list", "name": "Tribe", "how": "range", "end": 8, "stride": 8, "of": of}]
    got = world(*FIRST_LAST, *loop([*row, "4883C610"]))
    assert got == [{"at": 0x20, "is": "list", "name": "Tribe", "how": "range", "end": 8, "stride": 16, "of": {"is": "struct", "fields": TRIBE_ROWS}}]


def test_a_list_needs_its_end_and_its_step():
    """A cursor no compare ends, or that moves by two steps, runs over no list that is known."""
    row = [*node("Tribe"), *put("record", "Tribe", ["4C8B06"], "488BC8")]
    for body in ([*FIRST_LAST, *loop([*row, "4883C608"], "483BF7")], [*FIRST_LAST, *loop([*row, "833B00", "7406", "4883C608", "EB04", "4883C610"])]):
        assert not [f for f in world(*body, *put("uint", "Year", ["448B4308"])) if f["is"] == "list"]
    twice = [*FIRST_LAST, *loop([*row, "4883C608"]), *FIRST_LAST, *loop([*row, "4883C610"])]
    assert not [f for f in world(*twice, *put("uint", "Year", ["448B4308"])) if f["is"] == "list"], "one loop steps by 8, another by 16"


def test_two_pointers_of_one_object_are_no_list():
    """A cursor compared with a pointer that does not lie right behind it."""
    row = [*node("Tribe"), *put("record", "Tribe", ["4C8B06"], "488BC8"), "4883C608"]
    got = world("488B7320", "488B6B30", *loop(row), *put("uint", "Year", ["448B4308"]))
    assert got == [value(8, "Year", "uint", 4), {"at": 0x20, "is": "pointer", "name": "Tribe", "to": {"fields": TRIBE_ROWS}}]


def test_a_list_s_end_worked_out_other_ways():
    """`first + count * size` by a multiplication, and a list's length as its bytes shifted, or divided by a multiplication (growing.divisor)."""
    row = [*node("Tribe"), *put("record", "Tribe", ["4C8B06"], "488BC8"), "4883C608"]
    array = {"at": 0x10, "is": "list", "name": "Tribe", "how": "array", "end": 8, "stride": 8}
    got = world("488B7310", "8B6B18", "48C1E503", "4803EE", *loop(row))
    assert [{k: v for k, v in f.items() if k != "of"} for f in got] == [array]
    got = world("488B7310", "8B4318", "486BE808", "4803EE", *loop(row))
    assert [{k: v for k, v in f.items() if k != "of"} for f in got] == [array]
    span = ["488B4328", "482B4320", "48C1F803", "488B7320", *node("Tribe"), *put("record", "Tribe", ["4C8B06"], "488BC8")]
    assert [{k: v for k, v in f.items() if k != "of"} for f in world(*span)] == [{**array, "at": 0x20, "how": "range"}]
    span[:3] = ["488B5328", "482B5320", "48B8" + ((1 << 67) // 48 + 1).to_bytes(8, "little").hex(), "48F7EA", "48C1FA03"]
    assert [{k: v for k, v in f.items() if k != "of"} for f in world(*span)] == [{**array, "at": 0x20, "how": "range", "stride": 48}]


def test_a_list_walked_by_an_iterator():
    """`it != end`, a call of both, which lie in the frame."""
    body = [*FIRST_LAST, *loop(["4889742440", "48896C2448", "488D4C2440", "488D542448", ("E8", "find"), *node("Tribe"),
                                *put("record", "Tribe", ["4C8B06"], "488BC8"), "4883C608"], test="84C0")]
    frame = [x if x != "4883EC20" else "4883EC60" for x in IN], [x if x != "4883C420" else "4883C460" for x in OUT]
    got = objects({"save_world": [*frame[0], *body, *frame[1], RET]})["World"]["fields"]
    assert [(f["name"], f["how"], f["stride"]) for f in got] == [("Tribe", "range", 8)]


def test_a_record_saved_by_its_name():
    """`(r->flags & 2) ? r->name : nullptr`, as a text: the value is the record; without that question it is a text of
    what the pointer leads to."""
    def saves(question):
        return [*FIRST_LAST, *loop([*node("Tribe"), "488BC8", "488B06", question, "7505", "4533C0", "EB04", "4C8B4020", name("Tribe"), ("E8", "text"), "4883C608"])]
    of = {"is": "value", "saved": True, "name": "Tribe", "kind": "record", "width": 8, "category": []}
    assert world(*saves("F6400102"))[0]["of"] == of
    for other in ("F6400101", "F6400202"):
        assert world(*saves(other))[0]["of"] == {"is": "pointer", "name": "Tribe", "to": {"fields": [value(0x20, "Tribe", "text", 8)]}}


def test_a_list_handed_whole_to_a_function_of_its_own():
    """The function is handed a place of the object, where a list begins: it says nothing that hides the list."""
    row = [*node("Tribe"), *put("record", "Tribe", ["4C8B06"], "488BC8"), "4883C608"]
    got = world(*FIRST_LAST, *loop(row), "488D4B20", "488BD7", ("E8", "load_list"),
                load_list=[*IN, name("Tribe"), TO_ENTRY, ("E8", "find"), *OUT, RET])
    assert [(f["at"], f["is"], f["name"]) for f in got] == [(0x20, "list", "Tribe")]


# -- arrays in the object itself ------------------------------------------------------------------------
BIG = [x if x != "4883EC20" else "4883EC60" for x in IN], [x if x != "4883C420" else "4883C460" for x in OUT]
TRIBE = [*node("Tribe"), *put("record", "Tribe", ["4C8B06"], "488BC8")]             # saves the record rsi leads to


def rounds(body, less):
    """Do body while (--count)."""
    return [*body, *less, "0F85" + struct.pack("<i", -(size(body) + size(less) + 6)).hex()]


def rows(*body, **more):
    """The world's fields but for its year, of a function with room for locals."""
    fields = objects({"save_world": [*BIG[0], *body, *put("uint", "Year", ["448B4308"]), *BIG[1], RET], **more})["World"]["fields"]
    assert fields.pop(0) == value(8, "Year", "uint", 4)
    return fields


def test_an_array_in_the_object_ends_where_its_cursor_does():
    """Four records at +0x50: the cursor and its end are addresses in the object, compared before each round or after it."""
    of = {"is": "value", "saved": True, "name": "Tribe", "kind": "record", "width": 8, "category": []}
    row = {"at": 0x50, "is": "row", "name": "Tribe", "count": 4, "stride": 8, "of": of}
    ends = ["488D7350", "488D6B70"]                     # rsi = rbx + 0x50, rbp = rbx + 0x70
    assert rows(*ends, *loop([*TRIBE, "4883C608"])) == [row]
    assert rows(*ends, *rounds([*TRIBE, "4883C608"], ["483BF5"])) == [row]
    assert rows(*ends, *loop([*TRIBE, "4883C618"])) == [value(0x50, "Tribe", "record", 8, category=[])], "no whole number of steps"
    assert rows("488D7350", "488D6B58", *loop([*TRIBE, "4883C608"])) == [value(0x50, "Tribe", "record", 8, category=[])], "one is no array"


def test_an_array_in_the_object_is_as_long_as_its_loop_counts():
    """Its count in a register, or in the frame with other moves before the branch."""
    def got(begin, less):
        return [(f["is"], f.get("count"), f.get("stride")) for f in rows("488D7350", begin, *rounds([*TRIBE, "4883C608"], less))]
    assert got("BD05000000", ["83ED01"]) == got("BD05000000", ["FFCD"]) == [("row", 5, 8)]
    assert got("48C744244005000000", ["48836C244001", "8B4308"]) == [("row", 5, 8)]
    for begin, less in (("8B6B0C", ["83ED01"]), ("BD05000000", ["83ED02"]), ("BD05000000", ["83ED01", "85C0"]), ("BD01000000", ["83ED01"])):
        assert got(begin, less) == [("value", None, None)], "a count not known, by twos, another branch, one round"


def test_two_lengths_of_one_array_are_none():
    """Two loops over it, one of three rounds and one of five: how long it is no one says."""
    def twice(first, second):
        return [f["is"] for n in (first, second) for f in rows(*(x for n in (first, second) for x in (
            "488D7350", f"BD{n:02X}000000", *rounds([*TRIBE, "4883C608"], ["83ED01"]))))]
    assert twice(3, 5) == ["value"] * 2 and twice(5, 5) == ["row"] * 2


def test_an_array_s_elements_are_structs_where_they_hold_more():
    """A record and a number every 0x10 bytes; a field of its own among them, and it is no array."""
    pair = [*node("Tribe"), "4C8BF0", *put("record", "Tribe", ["4C8B06"], IN_ROW), *put("uint", "Size", ["448B4608"], IN_ROW), "4883C610"]
    fields = [value(0, "Tribe", "record", 8, category=[]), value(8, "Size", "uint", 4)]
    body = ["488D7350", "BD03000000", *rounds(pair, ["83ED01"])]
    assert rows(*body) == [{"at": 0x50, "is": "row", "name": None, "count": 3, "stride": 0x10, "of": {"is": "struct", "fields": fields}}]
    assert [f["name"] for f in rows(*body, *put("uint", "Moon", ["448B4368"]))] == ["Tribe", "Size", "Moon"]


def test_an_array_of_lists():
    """Each element a list's two pointers and eight bytes more."""
    lists = ["488D4350", "4889442440", "48C744244803000000"]            # a cursor and a count, both in the frame
    each = ["488B442440", "488B30", "488B6808", *loop([*TRIBE, "4883C608"]), "488B442440", "4883C018", "4889442440"]
    (got,) = rows(*lists, *rounds(each, ["48836C244801"]))
    assert (got["at"], got["is"], got["count"], got["stride"]) == (0x50, "row", 3, 0x18)
    assert [(f["at"], f["is"], f["name"], f["stride"]) for f in got["of"]["fields"]] == [(0, "list", "Tribe", 8)]


# -- which object ---------------------------------------------------------------------------------------
def test_an_object_that_begins_with_another():
    """What a captain keeps is a purse and more: the purse is saved without that in other places, so the more is not the purse's."""
    keep = {"save_kept": [*IN, *put("uint", "Origin", ["448B4310"]), "488BD7", "488BCB", ("E8", "save_purse"), *OUT, RET],
            "save_captain": [*IN, *CAPTAIN, *node("Purse"), "488B4B50", "488BD0", ("E8", "save_kept"), *OUT, RET]}
    got = objects(keep)
    assert [f["name"] for f in got["Purse"]["fields"]] == ["Gold", "Gems"]
    assert got["CaptainPurse"]["fields"] == [{"at": 0, "is": "object", "name": "Purse", "object": "Purse"}, value(0x10, "Origin", "uint", 4)]
    assert got["Captain"]["fields"][-1] == {"at": 0x50, "is": "pointer", "name": "Purse", "to": {"object": "CaptainPurse"}}
    alone = objects({**keep, "save_world": [*IN, *put("uint", "Year", ["448B4308"]), *OUT, RET]})
    assert [f["name"] for f in alone["Purse"]["fields"]] == ["Gold", "Gems", "Origin"], "handed on by that one alone, it is one object"


def test_one_that_saves_no_more_is_of_the_same_object():
    """It only hands the purse on: a captain's purse is a purse."""
    keep = {"save_kept": [*IN, name("Note"), TO_ENTRY, ("E8", "find"), "488BD7", "488BCB", ("E8", "save_purse"), *OUT, RET],
            "save_captain": [*IN, *CAPTAIN, *node("Purse"), "488B4B50", "488BD0", ("E8", "save_kept"), *OUT, RET]}
    assert objects(keep)["Captain"]["fields"][-1]["to"] == {"object": "Purse"}


def test_two_places_of_an_object_called_after_its_holder():
    """Each is called as the entry it is saved in, not as the object."""
    keep = {"save_kept": [*IN, *put("uint", "Origin", ["448B4310"]), "488BD7", "488BCB", ("E8", "save_purse"), *OUT, RET],
            "save_captain": [*IN, *CAPTAIN, *node("Purse"), "488B4B50", "488BD0", ("E8", "save_kept"),
                             *node("Purse"), "488B4B58", "488BD0", ("E8", "save_kept"), *OUT, RET]}
    assert [(f["name"], f["to"]["object"]) for f in objects(keep)["Captain"]["fields"][-2:]] == [("Purse", "CaptainPurse")] * 2


def test_what_another_begins_with_is_called_as_it():
    """Saved elsewhere with an entry the walk does not know, the purse has no name but that of the one that begins with it."""
    keep = {"save_kept": [*IN, *put("uint", "Origin", ["448B4310"]), "488BD7", "488BCB", ("E8", "save_purse"), *OUT, RET],
            "save_captain": [*IN, *CAPTAIN, *node("Purse"), "488B4B50", "488BD0", ("E8", "save_kept"), *OUT, RET],
            "save_world": [*IN, *put("uint", "Year", ["448B4308"]), "488B4B40", "488B5310", ("E8", "save_purse"), *OUT, RET]}
    got = objects(keep)
    assert got["World"]["fields"][1] == {"at": 0x40, "is": "pointer", "name": "Purse", "to": {"object": "Purse"}}
    assert [f["name"] for f in got["CaptainPurse"]["fields"]] == ["Purse", "Origin"]


def test_an_object_handed_on_with_an_entry_made_in_place():
    """rdx is lost after `lea rdx, [rax + 0x68]`: a save function's rdx is an entry, and that is the last one made."""
    body = [name("Lair"), TO_ENTRY, ("E8", "make"), "C640640B", "488D5068", "488B4B30", ("E8", "save_lair")]
    assert world(*body) == [{"at": 0x30, "is": "pointer", "name": "Lair", "to": {"object": "Lair"}}]
    got = objects({"save_world": [*IN, name("Lair"), TO_ENTRY, ("E8", "make"), "C6406403", "488D5068", "488B4B30", ("E8", "save_lair"),
                                  *put("uint", "Year", ["448B4308"]), *OUT, RET]})
    assert "Lair" not in got and got["World"]["fields"][1]["to"] == {"fields": [value(0x10, "Depth", "float", 4)]}, "no entry for more entries"


def test_a_function_that_makes_its_own_entry_names_its_object():
    """Handed the entry it was itself given: its object is called as the one it makes."""
    lair = {"save_lair": [*IN, *node("Den"), "488BC8", *put("float", "Depth", ["F30F105310"], "90"), *OUT, RET]}
    got = objects({**lair, "save_world": [*IN, "488BD7", "488B4B30", ("E8", "save_lair"), *put("uint", "Year", ["448B4308"]), *OUT, RET]})
    assert got["Den"]["fields"] == [value(0x10, "Depth", "float", 4)]
    assert got["World"]["fields"][1] == {"at": 0x30, "is": "pointer", "name": "Den", "to": {"object": "Den"}}


def test_the_entries_of_a_list_s_elements_do_not_name_the_object():
    """Handed the entry it was itself given, it makes one an element: the object has no name, and its list lies in its holder."""
    row = [*node("Tribe"), *put("record", "Tribe", ["4C8B06"], "488BC8"), "4883C608"]
    tribes = [*IN, "488B33", "488B6B08", *loop(row), *OUT, RET]
    got = objects({"save_lair": tribes, "save_world": [*IN, "488BD7", "488D4B20", ("E8", "save_lair"), *put("uint", "Year", ["448B4308"]), *OUT, RET]})
    assert "Tribe" not in got and [(f["at"], f["is"], f["name"]) for f in got["World"]["fields"]] == [(8, "value", "Year"), (0x20, "list", "Tribe")]


def test_two_objects_in_entries_of_one_name():
    """One holder puts two different objects in entries of one name: it says what neither is called."""
    got = objects({"save_world": [*IN, *node("Thing"), "488B4B30", "488BD0", ("E8", "save_lair"), *node("Thing"), "488B4B50", "488BD0", ("E8", "save_purse"),
                                  *OUT, RET]})
    assert "Thing" not in got and [f["to"]["fields"][0]["name"] for f in got["World"]["fields"]] == ["Depth", "Gold"]


def test_a_holder_that_saves_nothing():
    """A function that only hands an object on, with an entry another one gave it, is no save function: it says where the
    object lies all the same."""
    reader = {"load_all": [*IN, *get("node", "Purse", "488BD0"), "488D4B40", ("E8", "save_purse"), *OUT, RET]}
    assert objects({**reader, **{f"load_{n}": [*IN, *get("node", n, "90"), *OUT, RET] for n in ("Gold", "Depth")}})["Purse"]["fields"][0]["name"] == "Gold"


def test_two_objects_of_one_name_take_their_holder_s():
    """The entry of both is Bag: the one that lies in a captain is a CaptainBag, the one in a lair a LairBag."""
    def bag(kind, called, load):
        return [*IN, *put(kind, called, load), *OUT, RET]
    got = objects({"save_a": bag("uint", "Gold", ["448B4300"]), "save_b": bag("float", "Weight", ["F30F105304"]),
                   "save_captain": [*IN, *CAPTAIN, *node("Bag"), "488D4B50", "488BD0", ("E8", "save_a"), *OUT, RET],
                   "save_lair": [*IN, *put("float", "Depth", ["F30F105310"]), *node("Bag"), "488D4B20", "488BD0", ("E8", "save_b"), *OUT, RET]})
    assert {"CaptainBag", "LairBag"} <= set(got) and "Bag" not in got
    assert got["Captain"]["fields"][-1] == {"at": 0x50, "is": "object", "name": "Bag", "object": "CaptainBag"}


def test_functions_of_one_object_are_joined_by_three_names():
    """A loader no one is seen to hand the object: three names at the same places make it one; two do not, nor three
    beside one that lies elsewhere."""
    def load(*rows):
        return {"load_alone": [*IN, *(x for r in rows for x in r), *get("bool", "Hidden", "884349"), *OUT, RET],
                "load_world": [RET]}
    level, rank, alive = get("int", "Level", "894328"), get("int", "Rank", "6689432C"), get("bool", "Alive", "884330")

    def names(functions):
        return {f["name"] for f in objects(functions)["Captain"]["fields"]}
    assert "Hidden" in names(load(level, rank, alive)) and "Hidden" not in names(load(level, rank))
    assert "Hidden" not in names(load(level, rank, alive, get("float", "Health", "F30F114334"), get("uint64", "Seed", "48894368")))


def test_a_pointer_to_an_object_that_names_nothing():
    """Handed on with an entry to a function that saves nothing by name: a pointer, called as the entry."""
    assert world(*node("Memory"), "488BD0", "488B4B50", ("E8", "find"), *put("uint", "Year", ["448B4308"])) == [
        value(8, "Year", "uint", 4), {"at": 0x50, "is": "pointer", "name": "Memory", "to": {}}]


def test_what_a_pointer_of_no_object_leads_to():
    """Its fields are the holder's own, one pointer further on."""
    assert world("488B7350", *node("Ruler"), "4C8BF0", *put("uint", "Age", ["448B4608"], IN_ROW), *put("uint", "Year", ["448B4308"])) == [
        value(8, "Year", "uint", 4), {"at": 0x50, "is": "pointer", "name": "Ruler", "to": {"fields": [value(8, "Age", "uint", 4)]}}]


def test_the_plainest_of_several_spellings():
    assert saved.plain(["FACTIONMEMBER", "FactionMember", None]) == {"FactionMember"}
    assert saved.plain(["SIMEvent_NOTLOADEDFROMHERE", "SimEvent"]) == {"SimEvent"}
    assert saved.plain(["Item", "Items"]) == {"Item", "Items"} and saved.plain([]) == set()


# -- both builds ----------------------------------------------------------------------------------------
def docs(change=lambda rows: None):
    """The made-up game as two builds, the second one's rows changed."""
    a, b = (json.loads(json.dumps({"objects": model()[1].rows(), "refused": []})) for _ in range(2))
    change({o["name"]: o for o in b["objects"]})
    return {"a": a, "b": b}


def test_the_builds_agree_but_for_their_addresses():
    both, differ = saved.agreed(docs(lambda o: (o["Purse"].update(functions=["0x1"]), o["World"]["ways"][0].update(globals="0x2"))))
    assert not differ and [o["name"] for o in both] == ["Captain", "Lair", "Purse", "World"]
    assert both[2]["functions"]["b"] == ["0x1"] and len(both[2]["fields"][0]["where"]) == 2
    line = saved.compare_line(*docs().values())
    assert "| 4 alike, 14 named values, 0 differ |" in line


@pytest.mark.parametrize("change", [
    lambda o: o["Purse"]["fields"][0].update(at=4), lambda o: o["Purse"]["fields"][0].update(kind="int"),
    lambda o: o["Purse"]["fields"].pop(), lambda o: o["Purse"].update(ways=[{"global": "0x1", "path": [8]}]),
    lambda o: o["Purse"]["fields"][0].update(signed=True)])
def test_what_the_builds_show_differently_is_no_one_s(change):
    made_up = docs(change)
    assert saved.agreed(made_up)[1] == ["Purse"] and "3 alike, 12 named values, 1 differ: Purse" in saved.compare_line(*made_up.values())


def test_an_object_or_an_element_only_one_build_shows():
    lone = docs()
    lone["b"]["objects"] = [o for o in lone["b"]["objects"] if o["name"] != "Purse"]
    assert saved.agreed(lone)[1] == ["Purse"]
    assert saved.agreed(docs(lambda o: o["World"]["fields"][0]["of"]["fields"][1].update(name="Number")))[1] == ["World"]


def test_a_category_one_build_shows_is_both_s():
    """Both read one file; where they show two, the field is no one's."""
    def tribe(category):
        both, differ = saved.agreed(docs(lambda o: o["Captain"]["fields"][6].update(category=category)))
        return differ or next(f["category"] for f in both[0]["fields"] if f["name"] == "Tribe")
    assert tribe([]) == tribe(["World/Tribes"]) == ["World/Tribes"] and tribe(["World/Clans"]) == ["Captain"]


def test_the_document():
    """saved.json holds the rows as they are, one a line."""
    doc = {"format": {"make": "0x1"}, "objects": model()[1].rows(), "refused": []}
    text = saved.dump(doc, {"generator": "test"})
    assert json.loads(text) == {"generator": "test", **doc} and '\n  {"at": 40, "is": "value"' in text
    report = saved.report_lines({**doc, "refused": ["Purse 0x0: 2 names"]})
    assert any("4 objects the save code names, 14 named values; 1 places refused" in ln for ln in report) and "- refused: Purse 0x0: 2 names" in report


def test_the_code_is_what_it_is_meant_to_be():
    """The bytes above, decoded: no function falls apart."""
    reader, sym = made(GAME, const=T.raw)
    ends = dict(zip(sorted(sym.values()), sorted(sym.values())[1:]))
    for called, at in sym.items():
        raw = reader.pe.read(at, ends.get(at, at + 0x20) - at).rstrip(b"\xcc")
        assert sum(i.size for i in Decoder().disasm(raw, at)) >= len(raw) - 1, called
