# SPDX-License-Identifier: MIT
"""The lists the engine's objects grow, by the functions that work on them (sdkgen/growing.py, roadmap 3.18 step 3)."""

import collections
import json
import os
import re
import types

import pytest

from sdkgen import fields, growing, pointed, savedptrs, savedwork
from sdkgen.builds import find_exe
from sdkgen.cppcheck import compile_check, find_vcvars
from sdkgen.flowgraph import FlowGraph
from sdkgen.growing import Found, Growers, List
from sdkgen.inplace import Builders, Indexers
from sdkgen.objwalk import ObjWalks, Reach
from sdkgen.pe import PEImage
from test_setnames import made
from test_startup import DATA, RET, image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]


def committed(build, name):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


# -- the functions, hand-assembled ---------------------------------------------------------------------
END = "488B4108"                                                        # rax = [rcx + 8]
COUNT = ["4C8BC0", "4C2B01", "49C1F803"]                                # r8 = (rax - [rcx]) / 8
FULL = ["443B4110", "730B"]                                             # cmp r8d, [rcx + 0x10]; jae past the adding
ADD = ["4C8B0A", "4C8908", "4883410808", RET]                           # [rax] = [rdx]; [rcx + 8] += 8
MOVE = ["FF4110", RET]                                                  # more room


def grows(*body, **more):
    pe, sym = image({"f": list(body), **more})
    return Growers(pe)(sym["f"])


def test_a_function_that_adds():
    """An element where there is room for it, and something else where there is none."""
    assert grows(END, *COUNT, *FULL, *ADD, *MOVE) == 8
    assert grows(END, *COUNT, "443B4110", "7315", "4C8B0A", "4C8908", "4883411018", RET, *MOVE) is None, "[rcx + 0x10] is no end"


def test_a_function_that_adds_elsewhere():
    """A vector's room is an address; one that never looks for room; one that adds two; one that changes the room or who owns it; one that
    does nothing."""
    assert grows(END, "483B4110", "730B", *ADD, *MOVE) is None
    assert grows(END, "483B4110", "770B", *ADD, *MOVE) is None
    assert grows(END, *ADD) is None
    assert grows(END, *COUNT, "443B4110", "7317", "4C8B0A", "4C8908", "4D85C0", "7405", "4883410808", "4883410808", RET, *MOVE) is None
    assert grows(END, *COUNT, "443B4110", "730F", "4C8B0A", "4C8908", "C6411401", "4883410808", RET, *MOVE) is None
    assert grows(END, "4C8BC0", "4C2B01", "49C1F80B", "443B4110", "730F", "4C8B0A", "4C8908", "4881410800080000", RET, *MOVE) is None, "an element of 0x800 bytes"
    assert grows(END, *COUNT, "443B4110", "7301", RET, *MOVE) is None, "one that makes room, and adds nothing"
    assert grows(RET) is None


ENTER = ["53", "4883EC20", "488BD9"]                                    # rbx = the list
MANY = ["488B5308", "482B13", "48C1FA04"]                               # rdx = how many elements of 16 bytes
EACH = ["488B0B", ("E8", "destroy")]                                    # destroy(first, rdx)
OWNS = ["807B1400", "7408", "488B0B", ("E8", "free")]                   # if (owned) free(first)
LEAVE = ["488323", "00", "4883C420", "5B", RET]                         # first = null
MORE = {"destroy": ["0F0B"], "free": ["0F0B"]}                          # neither is followed


def test_a_function_that_frees():
    """It hands the elements on once more where the list owns them, having counted them."""
    assert grows(*ENTER, *MANY, *EACH, *OWNS, *LEAVE, **MORE) == 16
    assert grows(*ENTER, "488B5308", "482B13", "4889542430", "48C17C243004", "33D2", *EACH, *OWNS, *LEAVE, **MORE) == 16, \
        "counted in its caller's part of the frame"
    assert grows(*ENTER, "488B0B", "EB00", *MANY, ("E8", "destroy"), *OWNS, *LEAVE, **MORE) == 16, "a jump is no call"
    assert grows(*ENTER, *OWNS, *LEAVE, **MORE) == 0, "it destroys none, and does not say how long one is"
    assert grows(*ENTER, "BA00000100", *EACH, *OWNS, *LEAVE, **MORE) == 0, "a number that is no count"


def test_a_function_that_frees_no_list():
    """One that frees whoever owns the elements; one that asks something else; one that frees what the list does not own."""
    assert grows(*ENTER, *MANY, *EACH, "488B0B", ("E8", "free"), *LEAVE, **MORE) is None
    assert grows(*ENTER, "807B1500", "7408", "488B0B", ("E8", "free"), *LEAVE, **MORE) is None
    assert grows(*ENTER, "807B1400", "7508", "488B0B", ("E8", "free"), *LEAVE, **MORE) is None
    assert grows(*ENTER, "807B1400", "7408", "488BCB", ("E8", "free"), *LEAVE, **MORE) is None, "it hands the list on"


def refers(at=0, wide=0x28, table=("4C8D0D", DATA + 0x10), links=(8, 8), itself=0, hidden=False):
    """A function that adds an element of `wide` bytes with a reference at `at` of it: a table, two links, its own address. `hidden`: it asks
    where in a way that a walk of its code does not follow (not rax, twice)."""
    place = lambda off: f"{at + off:02X}"                                                       # noqa: E731
    return [END, *["48F7D0"] * 2 * hidden, "4C8BC0", "4C2B01", f"446B4910{wide:02X}", "453BC1", "732F" if isinstance(table, tuple) else "732B",      # room for (bytes / wide) more?
            table, f"4C8948{place(0)}", f"4C8D48{place(links[0])}", f"4C8948{place(8)}", f"4C8D48{place(links[1])}", f"4C8948{place(0x10)}",
            f"4C8D48{place(itself)}", f"4C8948{place(0x18)}", "4C8B4A20", f"4C8948{place(0x20)}", f"48834108{wide:02X}", RET, *MOVE]


def test_a_function_that_adds_a_reference():
    """Its table, where the element has it, both links and its own address there; not one that lacks any, nor a function that adds something
    shorter, frees, or is none."""
    def makes(body, **more):
        pe, sym = image({"f": list(body), **more}, data=bytes(0x40))
        return Growers(pe).makes(sym["f"])
    assert makes(refers()) == makes(refers(hidden=True)) == {0: DATA + 0x10} and makes(refers(at=8, wide=0x30)) == makes(refers(at=8, wide=0x38)) == {8: DATA + 0x10}
    assert makes(refers(links=(0, 8))) == makes(refers(links=(8, 0))) == makes(refers(links=(0, 0))) == makes(refers(itself=8)) == {}
    assert makes(refers(table="4C8B4A20")) == {}, "no table: what the other element has there"
    assert makes([END, *COUNT, *FULL, *ADD, *MOVE]) == makes([*ENTER, *OWNS, *LEAVE], **MORE) == makes([RET]) == {}


def test_no_function():
    """An address no code lies at, bytes that read as such a function among them."""
    pe, sym = image({"f": [RET]}, data=bytes.fromhex("".join([END, *COUNT, *FULL, *ADD, *MOVE])))
    assert Growers(pe)(sym["f"] + 0x100000) is None and Growers(pe)(DATA) is None


# -- what the walk notes -------------------------------------------------------------------------------
OVER = ["488B4B20", "483B4B28", "7411", "C7410800000000", "4883C118", "483B4B28", "75EF"]          # for (p = this->list.first; p != last; p += 0x18) p[8] = 0


def walked(*body, size=0x400, **more):
    reader, sym = made({"other": [RET], "main": ["53", "4883EC28", "488BD9", *body, "4883C428", "5B", RET], **more})
    w = ObjWalks(reader, FlowGraph(reader), indexed=Indexers(reader.pe), built=Builders(reader.pe))
    return Reach(w, lambda c, _g: c).read(sym["main"], "C", lambda _c: size), sym


def steps(read):
    return {p: w for (_c, p), uses in read.places.items() for u, w in uses if u == "steps"}


def test_a_loop_over_a_list():
    """It moves the pointer it read from the object on by an element each time, either way; one that goes on from an address in the object,
    reads the next pointer, or goes over nothing of the object says nothing."""
    assert steps(walked(*OVER)[0]) == {(0x20,): 0x18}
    assert steps(walked("488B4B28", "483B4B20", "7411", "C741F000000000", "4883E918", "483B4B20", "75EF")[0]) == {(0x28,): 0x18}
    assert steps(walked("488D4B20", "C7410800000000", "4883C118", "483B4B28", "75EF")[0]) == {}
    assert steps(walked("488B4B20", "488B4908", "4885C9", "75F7")[0]) == {}
    assert steps(walked("488B4B20", "488B4908", "4883C108", "4885C9", "75F3")[0]) == {}, "a place of the next"
    assert steps(walked("488B4B20", "C7410800000000", "FFC8", "75F5")[0]) == {}, "it stays"
    row = ["C70100000000", "4883C108", "483BCA", "75F1", RET]
    assert steps(walked("488B4B20", ("E8", "row"), row=row)[0]) == {}, "a function that copies or clears moves by less than an element"


def test_a_step_is_no_width():
    """The pointer to a list may lie at its object's end, whatever the length of an element."""
    read, _sym = walked(OVER[0], "837B1005", "7517", *OVER[1:], size=0x30)            # if (this->n == 5): the loop's uses are a field's beside one compared
    assert steps(read) == {(0x20,): 0x18} and read.past == {}
    read, _sym = walked(OVER[0], "837B1005", "7515", "837B1406", "7507", "C7410800000000", "488D4918", "FFC8", "75EB", size=0x30)      # there, it is only moved on
    assert steps(read) == {(0x20,): 0x18} and read.past == {}
    read, _sym = walked(*OVER, size=0x30)
    assert steps(read) == {(0x20,): 0x18} and read.past == {} and growing.widths([("load", 8), ("steps", 0x18), ("list", 4), ("zero", 1)]) == [8, 1]
    assert growing.widths([("steps", 0x18)]) == [1] and fields.decide({0x20: {("steps", 0x18): (1, 1), ("load", 4): (1, 1), ("list", 8): (1, 1)}})[0x20]["width"] == 4
    assert [u for u in fields.to_json({0x20: {("steps", 0x18): (1, 1)}})[0]["uses"]] == [["steps", 0x18, "0x1", "0x1"]]


PUT = {"byte": "C6433400", "first": "4883632000", "last": "4883632800", "room": "83633000"}       # 0 in each part of the list at [rbx + 0x20]
ASKS = ["807B3400", "740D", "488B4B20", ("E8", "other"), PUT["byte"]]                              # if (owned) { other(first); owned = false }
CLEARS = [PUT[k] for k in ("first", "last", "room")]


def said(name, *body, **more):
    """{a place of C: the widths of the use `name` of it}."""
    out = {}
    for (_c, p), uses in walked(*body, **more)[0].places.items():
        for u, w in uses:
            if u == name:
                out.setdefault(p, set()).add(w)
    return out


def test_a_list_freed_in_place():
    """The function asks whether the list owns its elements, hands them on and puts 0 in all four parts, wherever the list lies; one that hands on
    something else, asks nothing or leaves a part as it is does not."""
    assert said("frees", *ASKS, *CLEARS) == {(0x20,): {0}}
    assert said("frees", "488B5B40", *ASKS, *CLEARS) == {(0x40, 0x20): {0}}, "in what a pointer leads to"
    for left in range(3):
        assert said("frees", *ASKS, *CLEARS[:left], *CLEARS[left + 1:]) == {}
    assert said("frees", *ASKS[:4], "90909090", *CLEARS) == said("frees", *ASKS[2:], *CLEARS) == {}, "the byte stays, or is not asked"
    assert said("frees", *ASKS[:2], "488B4B28", *ASKS[3:], *CLEARS) == said("frees", *ASKS[:2], "488D4B20", *ASKS[3:], *CLEARS) == {}
    read, _sym = walked(*ASKS, *CLEARS)
    assert fields.shown("frees", 0) is None and growing.widths(read.places["C", (0x20,)]) == [8] * len(read.places["C", (0x20,)].keys() - {("frees", 0)})


ENDS = ["488B4B20", "488B5328", "482BD1"]                               # rdx = [rbx + 0x28] - [rbx + 0x20]


def by(n, shift):
    """rax = the number whose product's high half, shifted right by so many bits, is the n-th part"""
    return "48B8" + ((1 << 64 + shift) // n + 1).to_bytes(8, "little").hex()


def test_how_many_elements_there_are():
    """What code divides the distance from the first to the last by is an element's length: a shift, or a product's high half; of nothing else."""
    assert said("counts", *ENDS, "48C1FA03") == said("counts", "488B5328", "482B5320", "48C1FA03") == {(0x20,): {8}}
    assert said("counts", *ENDS, by(48, 3), "48F7EA", "48C1FA03") == {(0x20,): {48}}
    assert said("counts", *ENDS, by(264, 4), "4892", "48F7EA", "48C1FA04") == {}, "an exchange is not followed"
    assert said("counts", *ENDS, by(264, 4), "488BC8", "488BC2", "48F7E9", "48C1FA04") == {(0x20,): {264}}, "either is multiplied"
    assert said("counts", *ENDS, by(184, 7), "488BCA", "48F7EA", "4803D1", "48C1FA07") == {(0x20,): {184}}, "a number whose top bit is set: imul took it for less"
    assert said("counts", *ENDS, by(184, 7), "48F7EA", "48C1FA07") == said("counts", *ENDS, by(48, 3), "488BCA", "48F7EA", "4803D1", "48C1FA03") == {}
    assert said("counts", *ENDS, by(48, 3), "48C1F803") == {}, "nothing was multiplied"
    assert said("counts", *ENDS, by(3, 0), "488BCA", "48F7EA", "4803D1", "48C1FA02") == {(0x20,): {3}}, "x / 3 + x, a quarter of it"
    assert said("counts", *ENDS, by(3, 0), "48F7EA", "4803D2", "48C1FA02") == {}, "x / 3 + x / 3"
    assert said("counts", "488B7348", "482B7340", *ENDS, by(3, 0), "48F7EA", "4803D6", "48C1FA02") == {}, "another list's added"
    assert said("counts", *ENDS[:2], "4883C208", *ENDS[2:], "48C1FA03") == {}, "one moved on"
    for other in (["488B4B20", "488B5228"], ["488B4B20", "488B5330"], ["488B4B28", "488B5320"], ["488B4B20", "488B5640"], ["488D4B20", "488D5328"], ["488B4B20", "488B5B40", "488B5328"]):
        assert said("counts", *other, "482BD1", "48C1FA03") == {}
    assert said("counts", *ENDS, "C1FA03") == said("counts", *ENDS, "48C1EA03") == said("counts", *ENDS[:2], "2BD1", "48C1FA03") == {}


def test_what_a_number_divides_by():
    for shift in range(9):
        assert growing.divisor(0, shift) == 1 << shift
        for n in range(3, 0x400):
            if n & n - 1:
                times = (1 << 64 + shift) // n + 1
                assert growing.divisor(times, shift) == n and growing.divisor(times + 1, shift) is growing.divisor(times - 1, shift) is None
    assert growing.divisor(1, 3) is growing.divisor(-5, 3) is None


def test_who_is_handed_a_place():
    """Its address, not its value nor the object, with the function and the parameter."""
    read, sym = walked("488D4B20", ("E8", "other"), "488B4B40", ("E8", "other"), "488BCB", ("E8", "other"), "488D5310", ("E8", "other"))
    assert read.given == {("C", (0x20,)): {(sym["other"], 0)}, ("C", (0x10,)): {(sym["other"], 1)}} and ("C", (0x40,)) in read.handed


COPY = ["488B02", "488901", "8B4208", "894108", "8A420C", "88410C", "C6410D00", "4883611000"]   # +0, +8 and +0xC from rdx's, 0 to +0xD and +0x10


def copied(*body):
    """({offset: what a function handed the elements at [this + 0x20] and something else stores in them}, its Walk.copied, its address)."""
    read, sym = walked("488B4B20", "488BD6", ("E8", "copy"), copy=[*body, RET])
    return {p[1]: {u for u, _w in uses if u.startswith("set")} for (_c, p), uses in read.places.items() if len(p) == 2}, sym["copy"], read


def test_a_function_that_copies_what_it_is_handed():
    """Every store of it puts there a constant or the same place of what rdx leads to. One that puts anything else there copies nothing."""
    said, at, _read = copied(*COPY)
    assert said == {0: {f"set copy {at:#x}"}, 8: {f"set copy {at:#x}"}, 0xC: {f"set copy {at:#x}"}, 0xD: set(), 0x10: set()}
    for other in (["0F94C0", "88410E"], ["8B4208", "894118"], ["8B4208", "884114"], ["8B4208", "884108"], ["8B4114", "894114"], ["418B4014", "894114"], ["FF4114"]):
        said, _at, _read = copied(*COPY, *other)
        assert {u for us in said.values() for u in us} == {"set"}, other
    said, at, _read = copied(*COPY, "894208")
    assert said[8] == {f"set copy {at:#x}"}, "what it stores in the other object is not asked"


def test_a_function_that_copies_a_whole_element():
    """From its first byte to its last, but for what aligns the next field or the next element."""
    copy = {(0, 8): True, (8, 4): True, (0xC, 1): True, (0xD, 1): True, (0x10, 8): True}
    assert growing.whole(copy, 0x18) and growing.whole({**copy, (0x18, 1): True}, 0x20) and growing.whole({(0, 1): True}, 1)
    assert not growing.whole(copy, 0x20), "the last 8 bytes are not written"
    assert not growing.whole({(8, 8): True}, 0x10), "nor the first"
    assert not growing.whole(copy, 0x10), "it writes past the end"
    assert not growing.whole({k: v for k, v in copy.items() if k[0] != 8}, 0x18), "+8 is not written"
    assert not growing.whole({**copy, (0xD, 1): False}, 0x18), "something else goes there"
    assert not growing.whole({**copy, (-8, 8): True}, 0x18) and not growing.whole({}, 8)


# -- one build -----------------------------------------------------------------------------------------
class Known:
    size = {"Prop": 0x200, "Npc": 0x400}

    @staticmethod
    def owner(cls, off):
        return "Prop" if off < 0x200 else cls


ADDS, FREES, OTHER, ADDS4, ADDS32 = 0x10, 0x20, 0x30, 0x40, 0x50
WORK = {ADDS: 16, FREES: 0, ADDS4: 4}


def got(given, places=(), **more):
    return {"given": given, "places": {c: dict(p) for c, p in dict(places).items()}, "known": Known, "handed": {}, "asked": {}, "images": {},
            "through": {}, "held": {}, "tables": set(), **more}


def test_where_the_lists_lie():
    """A place whose address a function that works on a list is handed first. Those that share a function are of one type, whose elements are
    as long as any of its functions, or a loop over one of them, says, if they agree."""
    lists = growing.find(got({("Prop", (0x20,)): {(ADDS, 0), (OTHER, 0)}, ("Prop", (0x40,)): {(FREES, 0), (ADDS, 0)}, ("Npc", (0x240, 8)): {(FREES, 0)},
                              ("Prop", (0x60,)): {(ADDS, 1)}, ("Prop", (0x80,)): {(OTHER, 0)}, ("Prop", (0xA0,)): {(ADDS4, 0)}}), WORK.get)
    assert lists == {("Prop", (0x20,)): Found(ADDS, 16, ADDS), ("Prop", (0x40,)): Found(ADDS, 16, ADDS), ("Npc", (0x240, 8)): Found(ADDS, 16, FREES),
                     ("Prop", (0xA0,)): Found(ADDS4, 4, ADDS4)}


def test_a_loop_says_how_long_an_element_is():
    given = {("Prop", (0x20,)): {(FREES, 0)}, ("Prop", (0x40,)): {(FREES, 0)}}
    steps = {"Prop": {(0x40,): {("steps", 24): (1, 1), ("load", 8): (1, 1)}}}
    assert {f.size for f in growing.find(got(given, steps), WORK.get).values()} == {24}
    steps["Prop"][0x20,] = {("steps", 48): (1, 1)}
    assert {f.size for f in growing.find(got(given, steps), WORK.get).values()} == {0}, "two that differ"


def test_what_code_that_counts_them_says():
    given = {("Prop", (0x20,)): {(FREES, 0)}, ("Prop", (0x40,)): {(FREES, 0)}}
    uses = {"Prop": {(0x40,): {("counts", 24): (1, 1)}}}
    assert {f.size for f in growing.find(got(given, uses), WORK.get).values()} == {24}
    uses["Prop"][0x20,] = {("steps", 48): (1, 1)}
    assert {f.size for f in growing.find(got(given, uses), WORK.get).values()} == {0}


def test_the_lists_freed_in_place():
    """Each is of its own type, but for those one address frees, whose elements are as long as any of them says; one whose address a function that
    works on a list is handed is of that function's type."""
    uses = {"Prop": {(0x20,): {("frees", 0): (7, 9), ("counts", 24): (7, 8)}, (0x40, 0): {("frees", 0): (7, 9)}, (0x60,): {("frees", 0): (7, 0xB), ("load", 8): (7, 7)},
                     (0x80,): {("frees", 0): (7, 9), ("counts", 8): (1, 1)}, (0xA0,): {("counts", 8): (1, 1)}}}
    g = got({("Prop", (0x80,)): {(FREES, 0)}}, uses)
    want = {("Prop", (0x20,)): Found(9, 24, 7, 9), ("Prop", (0x40, 0)): Found(9, 24, 7, 9), ("Prop", (0x60,)): Found(0xB, 0, 7, 0xB),
            ("Prop", (0x80,)): Found(FREES, 8, FREES)}
    assert growing.find(g, WORK.get) == want
    growing.read(g, WORK.get, Known.owner)
    assert g["lists"] == want and g["places"]["Prop"][0x60,] == {("frees", 0): (7, 0xB), ("load", 8): (7, 7), ("list", 0): (7, 7)}


def test_any_element_is_the_first():
    """Reached from the first or from the end, on either side of it; what lies in no list, or in one of elements of no known length, stays."""
    at = growing.folding({("Prop", (0x20,)): Found(1, 16, 1), ("Prop", (0x40, 0x8)): Found(1, 24, 1), ("Prop", (0x80,)): Found(2, 0, 2)}, Known.owner)
    assert [at("Prop", p) for p in ((0x20,), (0x28,), (0x20, 4), (0x20, 0x34), (0x28, -0xC), (0x28, -0x10, 8), (0x30, 4))] == \
        [(0x20,), (0x28,), (0x20, 4), (0x20, 4), (0x20, 4), (0x20, 0, 8), (0x30, 4)]
    assert [at("Prop", p) for p in ((0x40, 0x8, 0x1C), (0x40, 0x10, -8), (0x80, 0x44), (0x88, -8))] == [(0x40, 0x8, 4), (0x40, 0x8, 16), (0x80, 0x44), (0x88, -8)]
    assert at("Npc", (0x28, -0xC)) == (0x20, 4), "a function of a class below the one that has the list"
    assert at("Npc", (0x220, 0x34)) == (0x220, 0x34) and at("Npc", ()) == ()


def test_a_build_s_lists():
    """What the code does with any element is done to the first; each list's place says so, by the first function that works on it."""
    g = got({("Prop", (0x20,)): {(ADDS, 0), (FREES, 0)}}, {"Prop": {(0x20,): {("load", 8): (5, 5)}, (0x28, -12): {("float", 4): (6, 6)}, (0x20, 0x14): {("load", 4): (7, 7)}}},
            images={("Npc", (0x28, -16)): {9}})
    growing.read(g, WORK.get, Known.owner)
    assert g["lists"] == {("Prop", (0x20,)): Found(ADDS, 16, ADDS)}
    assert g["places"]["Prop"] == {(0x20,): {("load", 8): (5, 5), ("list", 16): (ADDS, ADDS)}, (0x20, 4): {("float", 4): (6, 6), ("load", 4): (7, 7)}}
    assert g["images"] == {("Npc", (0x20, 0)): {9}}


def test_the_references_made_in_an_element():
    """Those of every function that adds to a list of the type, handed it first, wherever such a list lies."""
    g = got({("Prop", (0x20,)): {(ADDS32, 0), (ADDS, 1), (OTHER, 0)}, ("Prop", (0x40, 8)): {(FREES, 0), (ADDS32, 0)}, ("Npc", (0x240,)): {(ADDS4, 0)}, ("Prop", (0x60,)): {(OTHER, 0)}},
            {"Prop": {}, "Npc": {}})
    makes = {ADDS32: {0: REF}, FREES: {0: ELSE, 0x28: REF}, ADDS: {8: REF}, OTHER: {0x30: REF}}
    growing.read(g, {ADDS32: 0x50, FREES: 0, ADDS4: 4}.get, Known.owner, lambda f: makes.get(f, {}))
    assert g["makes"] == {FREES: {0: {REF, ELSE}, 0x28: {REF}, 0x30: {REF}}} and growing.tables_in(g) == {REF, ELSE}
    assert growing.tables_in(got({})) == frozenset()


def test_what_an_element_s_arrays_hold():
    """What the code does with any of their elements is done to the first's, in any element of the list."""
    g = got({("Prop", (0x20,)): {(ADDS32, 0)}}, {"Prop": {(0x20, 0x10): {("array 2", 8): (5, 5)}, (0x28, -4): {("float", 4): (6, 6)}}})
    growing.read(g, {ADDS32: 32}.get, Known.owner)
    assert g["places"]["Prop"][0x20, 0x14] == {("float", 4): (6, 6)} and (0x20, 0x1C) not in g["places"]["Prop"]


def test_what_a_copy_of_an_element_says():
    """Nothing, of a list's element that the function writes whole; elsewhere it stores something, as any other."""
    walks = {0x77: types.SimpleNamespace(copied={(0, 8): True, (8, 8): True}), 0x78: types.SimpleNamespace(copied={(0, 8): True})}
    uses = {("set copy 0x77", 4): (6, 6), ("store", 4): (6, 6), ("set A.Speed", 4): (9, 9)}

    def after(at, use=uses, sizes=WORK.get):
        g = got({("Prop", (0x20,)): {(ADDS, 0)}, ("Prop", (0x80,)): {(FREES, 0)}}, {"Prop": {at: dict(use)}}, walks=walks)
        growing.read(g, sizes, Known.owner)
        return {u: w for ps in g["places"].values() for uses in ps.values() for u, w in uses.items() if u[0] not in growing.USES}
    kept = {("store", 4): (6, 6), ("set A.Speed", 4): (9, 9)}
    assert after((0x20, 8)) == after((0x28, -8)) == kept
    said = {**kept, ("set", 4): (6, 6)}
    assert after((0x40, 8)) == after((0x80, 8)) == after((8,)) == said, "no list, elements of no known length, the object itself"
    assert after((0x20, 8), {("set copy 0x78" if u == "set copy 0x77" else u, w): at for (u, w), at in uses.items()}) == said, "half an element"
    assert after((0x40, 8), {**uses, ("set", 4): (5, 5)}) == {**said, ("set", 4): (5, 5)}
    assert after((0x40, 8), {**uses, ("set", 4): (7, 7)}) == said


def test_the_lists_of_one_type():
    """Those in the classes: their pointers lead to objects of one class."""
    lists = {("Prop", (0x20,)): Found(1, 8, 1), ("Npc", (0x240,)): Found(1, 8, 1), ("Prop", (0x40,)): Found(2, 8, 2), ("Prop", (0x60, 8)): Found(1, 8, 1)}
    assert growing.one_type(lists) == [{("Prop", 0x20), ("Npc", 0x240)}, {("Prop", 0x40)}]


REF, ELSE = 0x900, 0x901


def rows(g, lists, where=lambda c, p: (c, p[0]) if len(p) == 1 else None, shown=lambda at: {}):
    return {r.pop("at"): r for r in growing.rows({**g, "lists": lists}, where, shown, lambda cs: min(cs) if len(set(cs)) == 1 else None,
                                                 frozenset({REF}), lambda t: {REF: [1, 0x77]}.get(t, []))}


def test_what_a_list_s_elements_hold():
    """Of all the lists of the type in classes: what their pointers lead to, where the uses agree, and the references whose tables lie
    in them, stored by a function of a class below the one that has the list, or past the first element."""
    lists = {("Prop", (0x20,)): Found(1, 0x30, 1), ("Npc", (0x240,)): Found(1, 0x30, 1), ("Prop", (0x40,)): Found(2, 0, 2), ("Prop", (0x60, 8)): Found(1, 0x30, 1)}
    g = got({}, handed={("Prop", (0x20, 0x28)): {1}, ("Npc", (0x240, 0x20)): {1}, ("Prop", (0x40, 0)): {1}, ("Prop", (0x70, 0)): {1}, ("Prop", (0x20,)): {1}},
            asked={("Npc", (0x240, 0x28)): {2}, ("Npc", (0x240, 0x50)): {2}},
            images={("Npc", (0x20, 0x30)): {REF, ELSE}, ("Prop", (0x40, 0x100)): {ELSE}, ("Prop", (0x20, 8)): {ELSE}, ("Prop", (0x20,)): {REF},
                    ("Gone", (0x20, 0x10)): {REF}, ("Npc", (0x440, 0)): {REF}})
    shown = {("Prop", 0x20, 0x28): {"Quest": {1}}, ("Npc", 0x240, 0x28): {"Quest": {2}}, ("Npc", 0x240, 0x20): {"Quest": {1}},
             ("Npc", 0x240, 0x50): {"Prop": {1}}, ("Prop", 0x40, 0): {"Prop": {1}}}
    of = rows(g, lists, shown=lambda at: shown.get(at, {}))
    one = {"type": "0x1", "size": 0x30, "leads": {"0x28": "Quest"}, "references": {"0x0": "0x77"}, "read": {}}
    assert of == {"Prop+0x20": one, "Npc+0x240": one, "Prop+0x40": {"type": "0x2", "size": 0, "leads": {"0x0": "Prop"}, "references": {}, "read": {}}}


def test_the_references_that_adding_makes():
    """They lie in the elements of every list of the type, be it behind pointers, and say their type with the tables stored there."""
    lists = {("Prop", (0x20,)): Found(1, 0x50, 1), ("Prop", (0x60, 8)): Found(1, 0x50, 1), ("Prop", (0x40,)): Found(2, 0x28, 2)}
    g = got({}, makes={1: {0: {REF}, 0x28: {REF + 2}}}, images={("Prop", (0x20, 0x28)): {REF}, ("Prop", (0x40, 0)): {ELSE}})
    of = rows(g, lists, where=lambda c, p: (c, p[0]) if len(p) == 1 else ("Prop+0x60", p[1]))
    assert [of[at]["references"] for at in ("Prop+0x20", "Prop+0x60+0x8", "Prop+0x40")] == [{"0x0": "0x77", "0x28": "0x77"}] * 2 + [{}]


def test_a_list_found_through_a_pointer():
    """It lies in the class the pointer leads to, whose own functions say what its elements hold; behind another it is that object's."""
    lists = {("Prop", (0x60, 0x240)): Found(1, 0x30, 1), ("Prop", (0x68, 8)): Found(2, 8, 2), ("Prop", (0x70, 8)): Found(3, 8, 2)}
    g = got({}, images={("Npc", (0x240, 0x30)): {REF}, ("Prop", (0x60, 0x240)): {REF}})
    to = {0x60: ("Npc", 0x240), 0x68: ("Prop+0x68", 8)}
    of = rows(g, lists, where=lambda c, p: to.get(p[0]))
    assert list(of) == ["Npc+0x240", "Prop+0x68+0x8"] and of["Npc+0x240"]["references"] == {"0x0": "0x77"}


def test_the_records_of_a_list_are_its_own():
    """Not those of another list, though both be of one type; and only of elements that are a pointer each."""
    uses = {("record Quest/Quests", 8): (1, 0x55), ("record A.B/B", 8): (1, 0x44), ("load", 8): (1, 1)}
    g = got({}, {"Prop": {(0x20, 0): uses, (0x60, 0): uses}})
    of = rows(g, {("Prop", (0x20,)): Found(1, 8, 1), ("Prop", (0x40,)): Found(1, 8, 1), ("Prop", (0x60,)): Found(2, 16, 1)})
    assert [of[f"Prop+{x:#x}"]["read"] for x in (0x20, 0x40, 0x60)] == [{"A.B/B": "0x44", "Quest/Quests": "0x55"}, {}, {}]
    of = rows(g, {("Prop", (0x20,)): Found(1, 8, 1), ("Prop", (0x40,)): Found(9, 8, 1, 9)})
    assert "in_place" not in of["Prop+0x20"] and of["Prop+0x40"]["in_place"] == "0x9", "one is freed by code where it lies"


def test_what_every_path_says_of_one_list():
    """A place the class's own functions reach and a pointer to such an object does is one list: of a function's type where any path has one, and as
    long as any says; so are all lists of the types that meet there. One no path has handed to a function is freed in place."""
    here, there = Found(9, 0, 7, 9), Found(5, 16, 6)
    assert growing.at_places({"a": [there, here], "b": [here], "c": [Found(5, 16, 8)], "d": [Found(3, 8, 3), Found(3, 8, 2)]}) == {
        "a": there, "b": Found(5, 16, 7, 9), "c": Found(5, 16, 8), "d": Found(3, 8, 2)}
    assert growing.at_places({"a": [here, there]}) == {"a": there}, "whichever is met first"
    assert growing.at_places({"a": [there, Found(4, 24, 4)]}) == {"a": Found(4, 0, 4)}, "said two ways"
    g = got({("Npc", (0x240, 0)): {(ADDS, 1)}}, images={("Prop", (0x20, 8)): {REF}}, makes={9: {0x10: {REF}}})
    to = {("Prop", (0x68, 0x20)): ("Prop", 0x20), ("Prop", (0x20,)): ("Prop", 0x20), ("Prop", (0x40,)): ("Prop", 0x40)}
    of = rows(g, {("Prop", (0x68, 0x20)): Found(5, 24, 5), ("Prop", (0x20,)): here, ("Prop", (0x40,)): here}, where=lambda c, p: to[c, p])
    assert [(r["type"], r["size"], r.get("in_place"), sorted(r["references"])) for r in (of["Prop+0x20"], of["Prop+0x40"])] == [
        ("0x5", 24, None, ["0x10", "0x8"]), ("0x5", 24, "0x9", ["0x10", "0x8"])]


def test_what_is_one_with_what():
    assert growing.one_of([[3, 2], [5], [2, 1], [9, 8]]) == {1: 1, 2: 1, 3: 1, 5: 5, 8: 8, 9: 8} and growing.one_of([]) == {}


# -- both builds ---------------------------------------------------------------------------------------
def row(at, typ, size=8, leads=(), refs=(), read=()):
    return {"at": at, "type": typ, "size": size, "leads": dict(leads), "references": dict(refs), "read": dict(read)}


def test_what_the_builds_say_together():
    """Lists are of one type where one build says so, their elements as long as one says; what an element's pointer leads to, and where
    references lie, is so where both say it. Each keeps the functions that show it, and the builds where code frees it in place."""
    steam = [row("A+0x10", "0x1", 0, {"0x0": "Quest", "0x8": "Npc"}, {"0x0": "0x5", "0x28": None}, {"X/Y": "0x9"}), row("B+0x20", "0x1", 0), row("C+0x30", "0x2", 0),
             row("A+0x10+0x8", "0x3", 4)]
    gog = [row("A+0x10", "0x7", 16, {"0x0": "Quest", "0x8": "Prop"}, {"0x0": "0x6"}), row("B+0x20", "0x8", 0), {**row("C+0x30", "0x8", 0), "in_place": "0x4"}, row("A+0x10+0x8", "0x1", 4)]     # another function
    got_, differ = growing.agreed({"steam": steam, "gog": gog})
    one = List(("A", 0x10), 16, {0: "Quest"}, {0: {"steam": "0x5", "gog": "0x6"}}, {"steam": "0x1", "gog": "0x7"}, {"steam": {}, "gog": {}})
    assert got_ == {("A", 0x10): one._replace(read={"steam": {"X/Y": "0x9"}, "gog": {}}), ("B", 0x20): one._replace(shown={"steam": "0x1", "gog": "0x8"}),
                    ("C", 0x30): one._replace(shown={"steam": "0x2", "gog": "0x4"}, here=frozenset({"gog"})),
                    ("A+0x10", 8): List(("A+0x10", 8), 4, {}, {}, {"steam": "0x3", "gog": "0x1"}, {"steam": {}, "gog": {}})} and not differ


def test_what_the_builds_do_not_agree_on():
    got_, differ = growing.agreed({"steam": [row("A+0x10", "0x1"), row("B+0x20", "0x2", 8)], "gog": [row("C+0x10", "0x1"), row("B+0x20", "0x2", 16)]})
    assert got_ == {} and differ == ["A+0x10: a list on one build only", "B+0x20: elements of 0x8 and 0x10 bytes", "C+0x10: a list on one build only"]
    assert growing.agreed({}) == ({}, [])


def test_the_builds_compared():
    """One's list alone, another length, a reference in one's elements alone, a pointer that leads to an object of another class; what one
    alone shows of a length or a class is none."""
    a = [row("A+0x10", "0x1", 8, {"0x0": "Quest", "0x8": "Npc"}, {"0x10": "0x5"}), row("B+0x20", "0x2", 0)]
    assert growing.differ({"a": a, "b": a}) == growing.differ({}) == []
    assert growing.differ({"a": a, "b": [row("A+0x10", "0x9", 8, {"0x0": "Quest"}, {"0x10": None}), row("B+0x20", "0x9", 8)]}) == []
    b = [row("A+0x10", "0x1", 16, {"0x0": "Prop"}, {"0x18": "0x5"}), row("C+0x8", "0x2")]
    assert growing.differ({"a": a, "b": b}) == [
        "A+0x10: a pointer at 0x0 of an element leads to Prop and Quest", "A+0x10: a reference at 0x10 of an element on one build only",
        "A+0x10: a reference at 0x18 of an element on one build only", "A+0x10: elements of 0x8 and 0x10 bytes", "B+0x20: a list on one build only",
        "C+0x8: a list on one build only"]


# -- the committed data --------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def data():
    return {name: {b: committed(b, name) for b in BUILDS} for name in ("fields", "pointers", "savedwork")}


@pytest.fixture(scope="module")
def lists(data):
    return growing.agreed({b: d["lists"] for b, d in data["pointers"].items()})[0]


def test_the_lists_of_the_committed_builds(data, lists):
    """Measured 2026-12-23: 502 places hold one, the same on both builds, 236 of them in 80 classes and the others behind their pointers; 32 are
    shown by code that frees them where they lie. They are of 209 types, one of elements of no known length; 73 types' elements hold references,
    11 a pointer to an object of a class."""
    assert growing.differ({b: d["lists"] for b, d in data["pointers"].items()}) == [] and [len(d["lists"]) for d in data["pointers"].values()] == [502, 502]
    types, mine = {f.type: f for f in lists.values()}, [cls for cls, _off in lists if "+" not in cls]
    assert (len(lists), len(mine), len(set(mine)), len(types)) == (502, 236, 80, 209)
    assert [at for at, f in lists.items() if not f.size] == [("CPlayerObj", 0x2EF0)] and lists["WorldFocusPuzzle", 0x1D0].size == 0x18
    assert collections.Counter(len(f.here) for f in lists.values()) == {0: 470, 2: 32}
    assert (sum(bool(f.references) for f in types.values()), sum(bool(f.leads) for f in types.values())) == (73, 11)


def test_control_the_other_two_parts_of_a_list(data, lists):
    """The proof by a function that is handed one asks nothing of what the engine does with its parts: at each of those 470 the address of the
    first is used as a pointer, that past the last is 8 bytes, how many there is room for 4 and no signed number, and who owns them one byte. So
    they are at 30 of the 32 that code frees where they lie, and the other two contradict none of it: nothing uses the end alone. Of the pointers
    that no proof says begin a list fewer than one in 115 have such neighbors."""
    rows = {**fields.agreed(data["fields"]), **{n: o["fields"] for n, o in pointed.together(data["pointers"]).items()}}

    def fits(fs, off, last=(8,)):
        end, room, owned = (fs.get(off + x, {"width": None, "kind": None}) for x in (growing.LAST, growing.ROOM, growing.OWNED))
        return fs[off]["kind"] == "pointer" and end["width"] in last and owned["width"] == 1 and room["width"] in (None, 4) and \
            room["kind"] in (None, "integer") and not room.get("signed")
    handed, here = ([at for at, f in lists.items() if bool(f.here) == x] for x in (False, True))
    assert len(handed) == 470 and all(fits(rows[cls], off) for cls, off in handed)
    assert (len(here), sum(fits(rows[cls], off) for cls, off in here)) == (32, 30) and all(fits(rows[cls], off, (8, None)) for cls, off in here)
    others = [fits(fs, off) for cls, fs in rows.items() for off, r in fs.items() if r["kind"] == "pointer" and (cls, off) not in lists]
    assert (sum(others), len(others)) == (71, 8219)


def test_control_code_counts_the_elements_by_their_length(data):
    """At 499 of the 502 code divides how far the end is from the first, each time by how long the list's functions say that an element is (two sources
    that differ would leave no length, and one list has none), and every loop over one, at 224 (223 on GOG), moves on by as much."""
    for b, loops in zip(BUILDS, (224, 223)):
        rows = {**data["fields"][b]["classes"], **data["pointers"][b]["classes"]}
        said = collections.defaultdict(list)
        for r in data["pointers"][b]["lists"]:
            cls, _plus, off = r["at"].rpartition("+")
            uses = next(x["uses"] for x in rows[cls] if int(x["offset"], 16) == int(off, 16))
            for use in ("counts", "steps"):
                if those := {w for u, w, *_at in uses if u == use}:
                    said[use].append(those == {r["size"]})
        assert {u: (len(x), all(x)) for u, x in said.items()} == {"counts": (499, True), "steps": (loops, True)}


def test_control_the_lists_of_the_saved_objects(data, lists):
    """Those that a class's pointer reaches are where the code that saves the object goes over one (savedwork.py), and as long an element is."""
    leads = {f"{cls}+{off:#x}": r["to"] for (cls, off), r in savedptrs.held(savedwork.agreed(data["savedwork"])).items()}
    found = collections.defaultdict(set)
    for (name, off), f in lists.items():
        if name in leads:
            found[leads[name], off].add(f.size)
    with open(os.path.join(ROOT, "include", "sow", "saved.hpp"), encoding="utf-8") as f:
        text = f.read()
    theirs = {(s, int(off, 16)): t for s, body in re.findall(r"^struct (\w+)[^\n]*\{\n(.*?)^\};", text, re.S | re.M)
              for t, off in re.findall(r"^    (DynArray<.+>|EquipmentEntry) m_\w+(?:\[\d+\])?; +// \+0x(\w+)", body, re.M)}
    assert len(found) == 11 and set(found) <= set(theirs)
    for at, sizes in found.items():
        size = re.search(rf"sizeof\({at[0]}::{theirs[at][9:-1]}\) == 0x(\w+)", text)          # no pointer, number or list of pointers
        assert sizes == {int(size[1], 16) if size else 8}, (at, theirs[at])


def test_the_lists_in_the_headers():
    """What each holds, by the class, a struct beside it, the record or the reference its elements are, or how long they are."""
    def header(name):
        with open(os.path.join(ROOT, "include", "sow", "classes", f"{name}.hpp"), encoding="utf-8") as f:
            return f.read()
    character, quest = header("CCharacter"), header("Quest")
    assert "    DynArray<Reference<CCharacter>> m_aUnk27E0; " in character and "    DynArray<CCharacterUnk19D0Entry> m_aUnk19D0; " in character
    assert re.search(r"\n    struct Unk0190Entry \{\n        db::Quest_Objective\* m_pObjective; .*\n(?:        .*\n)*?        uint8 m_nInitialProgress; .*\n(?:        .*\n)*?"
                     r"    \};\n    DynArray<Unk0190Entry> m_aUnk0190; +// \+0x190  a list that grows: ", quest), "a copy of an element is no other value"
    player = header("CPlayerObj")
    assert re.search(r"\n    DynArray<void> m_aUnk2EF0; +// \+0x2EF0  a list that grows: code frees it where it lies, .*nothing shows how long an element is", player)
    with open(os.path.join(ROOT, "data", BUILDS[0], "derived.md"), encoding="utf-8") as f:
        text = f.read()
    assert "## Lists that grow (464)" in text and "Of 194 what they hold is known." in text and "\n- Quest.m_aUnk0190 +0x190: DynArray<Unk0190Entry>\n" in text


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
@pytest.mark.parametrize("body, compiles", [
    ("for (sow::Reference<sow::CCharacter>& Entry : who->m_aUnk27E0) { sow::CCharacter* other = Entry; n += other != nullptr; }", True),
    ("n = static_cast<int>(who->m_aUnk27E0.size()) + who->m_aUnk27E0.empty(); if (n) { sow::CCharacter* other = who->m_aUnk27E0[0]; n += other != nullptr; }", True),
    ("for (sow::Reference<sow::CCharacter>& Entry : who->m_aUnk27E0) { sow::Quest* other = Entry; n += other != nullptr; }", False),
    ("sow::DynArray<void> none{}; n = none.empty();", True), ("sow::DynArray<void> none{}; n = static_cast<int>(none.size());", False)])
def test_a_mod_goes_over_one(body, compiles):
    ok, out = compile_check(os.path.join(ROOT, "include"), f"""#include "sow/sow.hpp"
int Count(const sow::CCharacter* who) {{ int n = 0; {body} return n + (who != nullptr); }}
int main() {{ return 0; }}
""")
    assert ok == compiles, out


# -- the exes ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("build", BUILDS)
def test_the_functions_of_an_exe(build):
    """The function each type's lists share does to a made-up list what the engine's do, 159 of the 186 saying how long an element is; of
    every 101st function of the exe, whose lists are not the classes' alone, one in 40 or fewer. What one makes in the element it adds, of 55
    types (53 on GOG), is a reference of the type the data has there."""
    exe, _why = find_exe(build)
    if exe is None:
        pytest.skip(f"no {build} exe")
    pe = PEImage(exe)
    lists = [r for r in committed(build, "pointers")["lists"] if "in_place" not in r]
    grown, shared = Growers(pe), {int(r["type"], 16): r["size"] for r in lists}
    said = {fn: grown(fn) for fn in shared}
    assert None not in said.values() and all(size in (0, shared[fn]) for fn, size in said.items())
    assert (len(said), sum(map(bool, said.values()))) == (186, 159)
    types, held = {int(r["type"], 16): r["references"] for r in lists}, 0
    for fn, theirs in types.items():
        made = {f"{x:#x}": f"{pe.va_to_rva(pe.u64(t + 8)):#x}" for x, t in grown.makes(fn).items()}
        assert made.items() <= theirs.items(), f"{fn:#x}"
        held += bool(made)
    assert held == {"steam-1.21": 55, "gog-1.21": 53}[build]
    other = [grown(fn) for fn in pe.function_entries()[::101]]
    assert (sum(size is not None for size in other), len(other) // 100) == ({"steam-1.21": 26, "gog-1.21": 41}[build], 16)
