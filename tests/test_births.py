# SPDX-License-Identifier: MIT
"""What builds the objects the classes' pointers lead to (sdkgen/births.py, roadmap 3.18 step 6): each rule on hand-assembled functions, then what
both builds show."""

import json
import os
import types

import pytest

from sdkgen import births, objwalk
from sdkgen.births import Births, Made, allocators, makers, what
from sdkgen.flowgraph import FlowGraph
from sdkgen.inner import Inner
from sdkgen.objwalk import ObjWalks, Reach
from test_setnames import made
from test_startup import CONST, RET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]

# -- the functions, hand-assembled ---------------------------------------------------------------------
IN, OUT = ["53", "4883EC20", "488BD9"], ["4883C420", "5B", RET]           # rbx = the object


def ask(n, of="new"):
    """rax = of(n)"""
    return ["B9" + n.to_bytes(4, "little").hex(), ("E8", of)]


KEEP = "48894320"                                                       # [rbx + 0x20] = rax
BUILT = [*ask(0x40), "488BC8", ("E8", "ctor")]                          # rax = ctor(new(0x40))
CODE = {
    "new": [("E9", "real")], "real": ["33C0", RET],
    # its table at the start, 0 at +8, a float at +0x10; it returns the object
    "ctor": [("488D05", CONST), "488901", "83610800", "F30F114910", "488BC1", RET],
    "main": [*IN, *BUILT, KEEP, *OUT],
    "factory": ["4883EC28", *BUILT, "4883C428", RET],
    "through": [*IN, ("E8", "factory"), "C6402C01", KEEP, *OUT],        # [it + 0x2C] = 1, the function's own doing
    "setter": ["48895120", "895130", RET],                              # [rcx + 0x20] = rdx, [rcx + 0x30] = edx
    "sets": [*IN, *ask(0x18), "C7400805000000", "488BD0", "488BCB", ("E8", "setter"), *OUT],
    "wrong": [*IN, *ask(0x18), "48834008FF", "488D5008", "488BCB", ("E8", "setter"), *OUT],          # it hands on the object's +8
    # null where there is no memory
    "careful": [*IN, *ask(0x40), "4885C0", "740A", "488BC8", ("E8", "ctor"), "EB02", "33C0", KEEP, *OUT],
    "twice": [*IN, *ask(0x18), "488BF0", "488BC8", ("E8", "ctor"), "488BCE", ("E8", "slot"), "48897320", *OUT],       # two calls on it
    # a jump to another module's memset clears the memory first; "jumps" goes on to a constructor by itself
    "memset": ["FF2500010000"], "jumps": [("E9", "ctor")],
    **{f"{n}_first": [*IN, *ask(0x40), "488BF0", "488BC8", ("E8", n), "488BCE", ("E8", "ctor"), "48897320", *OUT] for n in ("memset", "jumps")},
    "own": [*IN, *ask(8), "488BC8", ("E8", "own"), KEEP, *OUT],         # it builds an object by itself, for ever
    "holds": [("488D05", CONST + 0x20), "48894140", RET],               # a table at [rcx + 0x40]: an object in place
    "within": [*IN, *ask(0x18), "488D4008", KEEP, *OUT],                # it keeps the address of the object's +8
    # `last` leaves 7 bytes of 0x18, `short` 8, and `void` returns nothing
    "last": ["C6411000", "488BC1", RET], "short": ["C6410F00", "488BC1", RET], "void": ["C6411700", RET],
    **{f"by_{n}": [*IN, *ask(0x18), "488BF0", "488BC8", ("E8", n), "48897320", *OUT] for n in ("last", "short", "void")},
    # functions of the table: [rcx + 0x14], [rcx + 0x44], [[rcx + 0x18] + 4]
    "slot": ["8B4114", RET], "beyond": ["8B4144", RET], "deep": ["488B4118", "8B4004", RET],
}


def walked(functions=CODE, wrap=lambda w: w, **kw):
    reader, sym = made(functions, const=bytes(0x40))
    fg = FlowGraph(reader)
    news = frozenset({sym["new"], sym["real"]})
    calls = {t: [s for s, body in functions.items() if any(isinstance(x, tuple) and x[1] == t for x in body)] for t in functions}
    found = makers(news, lambda t: [sym[f] for f in calls[next(n for n, a in sym.items() if a == t)]],
                   lambda m: ObjWalks(reader, fg, news=news, makers=m, **kw))
    return ObjWalks(reader, fg, news=news, makers=found, **kw), sym


@pytest.fixture(scope="module")
def code():
    return walked()


def born(code, name, cls="C"):
    w, sym = code
    got = Reach(w, lambda c, _g: c).read(sym[name], cls, lambda _c: 0x100)
    return got


def kinds(code, name):
    """{the path something new is stored at: (its length, its constructor's name)}"""
    w, sym = code
    names = {a: n for n, a in sym.items()}
    return {p: {(n, names.get(c)) for n, c in (what(w.walk, f, at) for f, at in those)} for (_c, p), those in born(code, name).born.items()}


# -- what is new ---------------------------------------------------------------------------------------
def test_the_function_that_gives_memory():
    """The one every constructor's fills ask, and the one it jumps to, not one it calls; where they ask two, none is known."""
    reader, sym = made({**CODE, "calls": [("E8", "real"), RET]}, const=bytes(0x40))
    at = {n: hex(a) for n, a in sym.items()}

    def of(*names):
        return allocators([{"allocator": at[n]} for n in names], reader.pe, reader._block)
    assert of("new", "new") == {sym["new"], sym["real"]} and of("real") == {sym["real"]} and of("calls") == {sym["calls"]}
    assert of("new", "ctor") == of() == frozenset()
    assert allocators([{"allocator": "0x9000"}], reader.pe, lambda _at: []) == {0x9000}


def test_a_new_object_is_followed(code):
    """Through its constructor, which returns the `this` it was given, into a member; where there may be no memory too."""
    w, sym = code
    walk = w.walk(sym["main"])
    assert [n[::2] for n in walk.news] == [(0x40, None)] and {f for f, _at in walk.built[4]} == {sym["ctor"]}
    assert kinds(code, "main") == kinds(code, "careful") == {(0x20,): {(0x40, "ctor")}}
    assert kinds(code, "twice") == {(0x20,): {(0x18, "ctor")}}, "the first of two calls on it builds it"
    assert kinds(code, "memset_first") == {(0x20,): {(0x40, "ctor")}} and kinds(code, "jumps_first") == {(0x20,): {(0x40, "jumps")}}
    assert kinds(code, "own") == {} and not w.itself(sym["own"])
    assert w.itself(sym["ctor"]) and not w.itself(sym["real"]) and not w.itself(sym["setter"]) and not w.itself(0x9000)


def test_a_function_that_makes_one(code):
    """It is known by what it returns, always the one object, or null (and by what it leaves in rax, which no caller reads); so is one that calls it."""
    w, sym = code
    left = {"main", "careful", "through", "by_last", "by_short", "memset_first", "jumps_first"}
    assert {n for n in sym if sym[n] in w.makers} == {"factory", *left} and w.makers[sym["factory"]][0] == 0x40
    assert w.walk(sym["through"]).news[0][2] == (sym["factory"], w.makers[sym["factory"]][1])
    assert kinds(code, "through") == {(0x20,): {(0x40, "ctor")}}
    more = {**CODE, "again": ["4883EC28", ("E8", "factory"), "4883C428", RET],
            "either": ["4883EC28", "85D2", "740A", *ask(8), "4883C428", RET],                   # rax is anything where edx is 0
            "null": ["4883EC28", "33C0", "85D2", "740A", *ask(8), "4883C428", RET],
            "apart": ["4883EC28", "85D2", "740F", *ask(8), "4883C428", RET, "33C0", "4883C428", RET],       # null by a return of its own
            "two": ["4883EC28", "85D2", "740F", *ask(8), "4883C428", RET, *ask(8), "4883C428", RET],
            "inside": ["4883EC28", *ask(8), "4883C004", "4883C428", RET], "none": ["4883EC28", *ask(8), "33C0", "4883C428", RET]}
    w, sym = walked(more)
    assert {n for n in sym if sym[n] in w.makers} == {"factory", "again", "null", "apart", *left} and w.makers[sym["again"]][0] == 0x40


def test_what_a_function_that_ends_in_a_jump_returns():
    """What the one it goes to does, there or by a jump of its own: a constructor's `this`, a factory's new object; what no walk knows where it goes through
    a pointer. A jump through a register is a switch's. One way back that returns something else is enough for neither; two that end in each other never return."""
    this, else_ = ["84D2", "7404", "488BC1", RET], ["84D2", "740E", "4883EC28", ("E8", "factory"), "4883C428", RET]
    more = {**CODE, "ctor_by": [("E9", "ctor")], "ctor_on": [("E9", "ctor_by")], "this_or": [*this, ("E9", "ctor")], "this_not": [*this, ("E9", "slot")],
            "this_far": [*this, "FF2500010000"], "this_slot": [*this, "488B01", "48FF6008"], "this_case": [*this, "FFE0"],
            "of_rdx": ["488BCA", ("E9", "ctor")], "round": [*this, ("E9", "round_on")], "round_on": [*this, ("E9", "round")],
            "makes_by": [("E9", "factory")], "makes_or": [*else_, ("E9", "factory")], "makes_not": [*else_, ("E9", "slot")]}
    w, sym = walked(more)
    same = {n for n in ("ctor", "ctor_by", "ctor_on", "this_or", "this_not", "this_far", "this_slot", "this_case", "of_rdx", "round") if w.itself(sym[n])}
    assert same == {"ctor", "ctor_by", "ctor_on", "this_or", "this_case"} and w.itself(sym["of_rdx"], 1) and not w.itself(sym["ctor_by"], 1)
    assert {n for n in ("makes_by", "makes_or", "makes_not") if sym[n] in w.makers} == {"makes_by"}, "makes_or makes two"
    assert w.makers[sym["makes_by"]][0] == 0x40 and not {sym["new"], sym["real"]} & set(w.makers), "`operator new` makes no kind"


HAND = ["488BD9", *BUILT, "488903", "488BC3"]                           # *rcx = ctor(new(0x40)); it returns rcx
LEFT = {**CODE,
        "hand": ["53", "4883EC20", *HAND, *OUT],
        "hand_rdx": ["53", "4883EC20", "488BDA", *BUILT, "488903", "33C0", "FFC0", *OUT],        # *rdx, and it returns 1
        "hand_both": ["53", "4883EC20", "488BD9", *BUILT, "488903", *OUT],                      # rax is the object's still
        "hand_other": ["53", "4883EC20", "488BD9", *BUILT, "488903", *ask(8), *OUT],            # it returns another
        "hand_on": ["53", "4883EC20", ("E8", "hand"), *OUT],                                    # *rcx, by the one it calls
        # *rcx = 0 first, or 0 by a register, an `and`, where there is no memory
        "clear": ["53", "4883EC20", "48C70100000000", "4883210033C0488901", *HAND, *OUT],
        "clear_4": ["53", "4883EC20", "832100", *HAND, *OUT],                                   # 0 in its low half alone
        "table": ["53", "4883EC20", ("488D05", CONST), "488901", *HAND, *OUT],                  # an object of its own there first
        "lose": ["53", "4883EC20", "488911", *HAND, *OUT], "one": ["53", "4883EC20", "48C70101000000", *HAND, *OUT],     # *rcx = rdx; *rcx = 1
        "both": ["53", "4883EC20", *HAND, *ask(8), "488903", "33C0", *OUT],                     # one, then another; it returns 0
        "keep": ["53", "4883EC20", "488911", *ask(8), "33C0", *OUT],                            # *rcx = rdx, its caller's, and it makes one for itself
        "pair": ["53", "4883EC20", "488BD9", "488BF2", *BUILT, "488903", *ask(8), "488906", *OUT],                      # *rcx and *rdx
        "at_8": ["53", "4883EC20", "488BD9", *BUILT, "48894308", *OUT],
        "given": ["488911", "488BC1", RET],                                                     # *rcx = rdx, its caller's
        # callers: p = [rsp + 0x30], `hand(&p)`, and [this + 0x20] = p, read in the frame or through what it returns
        **{f"from_{n}": ["53", "4883EC40", "488BD9", *a, ("E8", n), *b, KEEP, "4883C440", "5B", RET] for n, a, b in (
            ("hand", ["488D4C2430"], ["488B442430"]), ("hand_both", ["488D4C2430"], ["488B442430"]), ("hand_other", ["488D4C2430"], ["488B442430"]),
            ("hand_on", ["488D4C2430"], ["488B00"]), ("hand_rdx", ["33C9", "488D542430"], ["488B442430"]),
            ("clear", ["488D4C2430"], ["488B442430"]), ("lose", ["488D4C2430"], ["488B442430"]), ("at_8", ["488D4C2430"], ["488B442438"]))},
        "from_member": [*IN, "488D4B18", ("E8", "hand"), *OUT]}                                 # hand(&this->m18)


def test_a_function_that_leaves_one_where_a_parameter_points():
    """`make(&p)` makes one too, by whichever parameter, or by handing the address on; not where something else but 0 is ever stored there, nor
    one of two."""
    w, sym = walked(LEFT)
    into = {n: w.makers[sym[n]][2:] for n in sym if sym[n] in w.makers and w.makers[sym[n]].into is not None}
    assert into == {"hand": (0, False), "hand_on": (0, False), "clear": (0, False), "hand_rdx": (1, False), "hand_both": (0, True)}
    assert w.makers[sym["hand"]].size == w.makers[sym["hand_on"]].size == 0x40
    one = {(0x20,): {(0x40, "ctor")}}
    assert kinds((w, sym), "from_hand") == kinds((w, sym), "from_hand_on") == kinds((w, sym), "from_clear") == one
    assert kinds((w, sym), "from_hand_rdx") == kinds((w, sym), "from_hand_both") == one
    assert kinds((w, sym), "from_lose") == kinds((w, sym), "from_at_8") == kinds((w, sym), "from_hand_other") == {}
    assert kinds((w, sym), "from_member") == {(0x18,): {(0x40, "ctor")}}, "in a member, the object is stored where it is made"
    assert w.walk(sym["from_hand"]).news[0][2] == (sym["hand"], w.makers[sym["hand"]].at)
    assert w.itself(sym["hand"]) and w.itself(sym["hand_on"]) and w.itself(sym["table"], 0) and not w.itself(sym["hand"], 1)


MOVES = {**LEFT,
         "move": ["488B02", "488901", "48832200", "488BC1", RET],                               # *rcx = *rdx, *rdx = 0; it returns rcx
         "move_on": [*IN, ("E8", "move"), "488BC3", *OUT], "move_on_2": ["4883EC28", ("E8", "move_on"), "4883C428", RET],
         "move_on_3": ["4883EC28", ("E8", "move_on_2"), "4883C428", RET],                       # a call too far
         "reset": ["48C70100000000", "488911", RET],                                            # *rcx = 0, then rdx
         "swap": ["488B02", "4C8B01", "488901", "4C8902", RET],
         "low": ["488B02", "8901", RET], "at_8_of": ["488B4208", "488901", RET], "deeper": ["488B02", "488B00", "488901", RET],
         "inside_of": ["4883C208", "488911", RET], "itself_to": ["488909", RET], "frame_to": ["488BC4", "488901", RET], "wide": ["0F1002", "0F1101", RET],
         "either_of": ["4585C9", "7404", "488911", RET, "4C8901", RET],                         # rdx, or r8
         "or_none": ["4585C9", "7404", "488911", RET, "488901", RET],                           # rdx, or what no one knows
         "either_on": ["4883EC28", "488911", "498BD0", ("E8", "given"), "4883C428", RET],       # rdx, then r8 by the one it calls
         "unknown_to": ["4883EC28", "488B12", "488B12", ("E8", "given"), "4883C428", RET],      # **rdx
         "none_on": ["4883EC28", "488911", "488BD0", ("E8", "given"), "4883C428", RET],         # rdx, then what no one knows
         "to_18": ["4883C118", ("E9", "move")], "and_8": ["488911", "48894108", RET],           # [rcx + 0x18] = *rdx; *rcx = rdx, [rcx + 8] = rax
         "loops": ["4883EC28", ("E8", "loops"), "4883C428", RET], "move_void": ["488B02", "488901", RET],       # rax is the object's address still
         # `hand(&q)`, then p = q by the function, and [this + 0x20] = p; p = [rsp + 0x30], q = [rsp + 0x38]
         **{f"by_{n}": ["53", "4883EC40", "488BD9", "488D4C2438", ("E8", "hand"), "488D542438", "488D4C2430", ("E8", n), *b, KEEP, "4883C440", "5B", RET]
            for n, b in (("move", ["488B442430"]), ("move_on", ["488B00"]), ("low", ["488B442430"]), ("move_void", ["488B00"]))},
         # p = the object itself
         "by_given": ["53", "4883EC40", "488BD9", *BUILT, "488BD0", "488D4C2430", ("E8", "given"), "488B442430", KEEP, "4883C440", "5B", RET],
         # p = this->m10, by `given`; p->m8 = 1
         "of_member": ["53", "4883EC40", "488B5110", "488D4C2430", ("E8", "given"), "488B442430", "C6400801", "4883C440", "5B", RET],
         # into this->m18, and where a parameter points; by the low half of its address, which is none
         "to_low": ["53", "4883EC40", "488BDA", "488D4C2438", ("E8", "hand"), "488D542438", "8BCB", ("E8", "move"), "33C0", "FFC0", "4883C440", "5B", RET],
         "to_member": ["53", "4883EC40", "488BD9", "488D4C2438", ("E8", "hand"), "488D542438", "488D4B18", ("E8", "move"), "4883C440", "5B", RET],
         "to_caller": ["53", "4883EC40", "488BDA", "488D4C2438", ("E8", "hand"), "488D542438", "488BCB", ("E8", "move"), "33C0", "FFC0", "4883C440", "5B", RET],
         "from_caller": ["53", "4883EC40", "488BD9", "488D542430", ("E8", "to_caller"), "488B442430", KEEP, "4883C440", "5B", RET]}


def test_a_smart_pointers_functions():
    """`p(&q)` and `p = q` put where one parameter points what another is, or what lies where it points, and nothing else ever but 0, by calls too."""
    w, sym = walked(MOVES)
    got = {n: w.moves(sym[n]) for n in ("move", "move_on", "move_on_2", "move_on_3", "given", "reset", "swap", "low", "at_8_of", "deeper", "inside_of",
                                         "itself_to", "frame_to", "wide", "either_of", "or_none", "either_on", "unknown_to", "none_on", "to_18", "and_8", "loops", "hand", "ctor")}
    assert {n: v for n, v in got.items() if v} == {"move": {0: (1, True)}, "move_on": {0: (1, True)}, "move_on_2": {0: (1, True)}, "given": {0: (1, False)},
                                                  "reset": {0: (1, False)}, "and_8": {0: (1, False)}, "swap": {0: (1, True), 1: (0, True)}}


def test_no_walk_waits_for_all_that_is_called_below_it():
    """What a function moves is asked of walks that ask nothing: an object is handed on 200 calls deep, and no callee's own walk is begun. A function
    longer than SHORT is no smart pointer's."""
    w, sym = walked({**{f"d{i}": ["4883EC28", ("E8", f"d{i + 1}"), "4883C428", RET] for i in range(200)}, "d200": [RET], "new": [RET], "real": [RET]})
    assert len(w.walk(sym["d0"]).calls) == 1 and set(w.walks) == {sym["d0"]}
    w, sym = walked({**MOVES, **{f"of_{n}": ["488B02", "488901", *["90"] * (n - 3), RET] for n in (objwalk.SHORT, objwalk.SHORT + 1)}})
    assert w.moves(sym[f"of_{objwalk.SHORT}"]) == {0: (1, True)} and w.moves(sym[f"of_{objwalk.SHORT + 1}"]) == {}


def test_an_object_in_a_smart_pointer():
    """It is followed from one to another in the frame, by the address the function returns too; into a member; and where a parameter points, which makes
    the function one that leaves it there."""
    w, sym = walked(MOVES)
    one = {(0x40, "ctor")}
    assert kinds((w, sym), "by_move") == kinds((w, sym), "by_move_on") == kinds((w, sym), "by_given") == {(0x20,): one}
    assert kinds((w, sym), "by_low") == kinds((w, sym), "by_move_void") == {}
    assert kinds((w, sym), "to_member") == {(0x18,): one}
    assert ("C", (0x10, 8)) in born((w, sym), "of_member").places, "what a member leads to, in a smart pointer of the frame"
    assert sym["to_low"] not in w.makers and w.makers[sym["to_caller"]][2:] == (1, False) and kinds((w, sym), "from_caller") == {(0x20,): one}


def test_a_setter_stores_what_it_is_handed(code):
    """The object's address, whole, not a place in it, nor its low half; and only where it is new."""
    assert kinds(code, "sets") == {(0x20,): {(0x18, None)}} and kinds(code, "wrong") == kinds(code, "within") == kinds(code, "setter") == {}


def test_a_new_objects_address_is_one(code):
    """So is a place's in it, and what a setter is handed; what another function returns is anything."""
    more = walked({**CODE, "any": [*IN, *ask(8, "slot"), KEEP, *OUT]})

    def stored(code, fn):
        return {u for u, w in born(code, fn).places["C", (0x20,)] if w == 8} & {"address", "store"}
    assert [stored(code, n) for n in ("main", "careful", "through", "within", "sets")] == [{"address"}] * 5
    assert stored(more, "any") == stored(more, "setter") == stored(more, "wrong") == {"store"}


def test_a_new_object_is_no_parameter():
    """What a setter puts there is no setting's value that the function which makes the object was handed in the register the object's number stands for."""
    from test_setnames import GET, SETTINGS, get
    reader, sym = made({**GET, **CODE, "main": [*IN, *get("speed"), "488BCB", ("E8", "sets"), *OUT]}, const=bytes(0x40))
    w = ObjWalks(reader, FlowGraph(reader), settings={sym[n]: s for n, s in SETTINGS.items()}, news=frozenset({sym["new"]}))
    got = Reach(w, lambda c, _g: c).read(sym["main"], "C", lambda _c: 0x100)
    assert {(p[0], u) for (_c, p), uses in got.places.items() for u, _n in uses if u.startswith(objwalk.SET)} == {(0x20, objwalk.SET), (0x30, objwalk.SET)}
    assert ("C", (0x20,)) in got.born


# -- what is done to one -------------------------------------------------------------------------------
def done(code, name, slots=()):
    w, sym = code
    inner = Inner(w, lambda t: [sym[s] for s in slots] if t == CONST else [])
    one, = births.made(born(code, name).born, w.walk).values()
    return Births(inner).read(one)


def offsets(got):
    return {p[0] for p in got["places"] if len(p) == 1}


def test_what_its_constructor_does(code):
    got = done(code, "main")
    assert offsets(got) == {0, 8, 0x10} and got["past"] == {} and got["images"] == {(0,): {CONST}}
    assert ("float", 4) in got["places"][0x10,] and ("clear", 4) in got["places"][8,]
    assert offsets(done(code, "sets")) == {8}, "written by the function that made it"


def test_what_is_done_after_a_function_made_it(code):
    """By that function, and by the one it returned it to."""
    assert offsets(done(code, "through")) == {0, 8, 0x10, 0x2C}


def test_what_the_functions_of_its_table_do(code):
    """They run on the object; one that would reach past its end says so, and nothing else."""
    assert offsets(done(code, "main", ["slot"])) == {0, 8, 0x10, 0x14}
    got = done(code, "main", ["slot", "beyond"])
    assert offsets(got) == {0, 8, 0x10, 0x14} and set(got["past"]) == {0x44}


def test_tables_of_no_one_class():
    """Two tables at one start that nothing ties are a class's and its base's nowhere: neither is read."""
    other = CONST + 0x20
    w, sym = walked({**CODE, "main": [*IN, *BUILT, ("488D0D", other), "488908", KEEP, *OUT]})
    one, = births.made(born((w, sym), "main").born, w.walk).values()

    def of(**slots):
        inner = Inner(w, lambda t: [sym[s] for s in slots.get({CONST: "a", other: "b"}.get(t), [])])
        return offsets(Births(inner).read(one))
    assert of(a=["slot"], b=["slot"]) == {0, 8, 0x10, 0x14} and of(a=["slot"], b=["ctor"]) == {0, 8, 0x10, 0x14}
    assert of(a=["slot"], b=["setter"]) == {0, 8, 0x10}


def test_which_members_lead_to_one_kind(code):
    """Where two functions store objects of two lengths, or of two constructors, in a member, none is what it leads to."""
    w, sym = code
    at = {n: next(iter(born(code, n).born.values())) for n in ("main", "careful", "sets", "through")}
    one = births.made({("C", (0x20,)): at["main"] | at["careful"] | at["through"]}, w.walk)
    assert [(m.size, m.by, len(m.where)) for m in one.values()] == [(0x40, sym["ctor"], 3)]
    assert births.made({("C", (0x20,)): at["main"] | at["sets"]}, w.walk) == {("C", (0x20,)): None}


def test_what_members_of_one_type_lead_to():
    """One kind, whoever makes it, where each of them that new objects are stored in leads to that one."""
    a, b, c = Made(0x40, 0x1, ((0x5, 0x6),)), Made(0x40, 0x1, ((0x7, 0x8),)), Made(0x40, 0x2, ((0x5, 0x6),))
    assert births.one_kind([a, b]) == a and births.one_kind([]) is births.one_kind([a, None]) is births.one_kind([None]) is births.one_kind([a, c]) is None


def test_the_member_has_what_its_object_has(code):
    """One place on from the member's; what lies behind the object's own pointers is a step too far, and so is an object stored there."""
    w, sym = code
    inner = Inner(w, lambda t: [sym["slot"], sym["deep"]] if t == CONST else [])
    into, places = {n: {} for n in births.KINDS}, {}
    a, b = (next(iter(born(code, n).born.values())) for n in ("main", "sets"))
    of = {("Low", (0x20,)): a, ("Low", (0x20, 8)): b, ("Low", (0x28,)): a | b}
    got, beyond, _one = births.read(inner, of, into, lambda c, p, uses: places.setdefault((c, p), {}).update(uses), lambda _c, _o: "Top")
    assert beyond == {} and got == {("Top", 0x20): Made(0x40, sym["ctor"], tuple(sorted(a))), ("Top", 0x28): None}
    assert set(places) == {("Low", (0x20, x)) for x in (0, 8, 0x10, 0x14, 0x18)} and into["images"] == {("Low", (0x20, 0)): {CONST}}
    far = Inner(w, lambda t: [sym["beyond"]] if t == CONST else [])
    assert births.read(far, {("Low", (0x20,)): a}, into, lambda *_a: None, lambda _c, _o: "Top")[1] == {("Top", 0x20): [0x44]}


def one_type(code, **members):
    """The members, by letter, that are of one type, each with what the function named stores in it."""
    w, _sym = code
    of = {(m, (0x20,)): next(iter(born(code, fn).born.values())) for m, fn in members.items()}
    got = births.read(Inner(w, lambda _t: []), of, {n: {} for n in births.KINDS}, lambda *_a: None, lambda c, _o: c)[2]
    return ["".join(sorted(c for c, _o in those)) for those in got]


def test_members_of_one_type():
    """Those that one constructor's objects are stored in, where it writes in the last 8 bytes of each: one that leaves more may build a part of
    objects of several classes, one that does not return the object is none, and another table at the start is another class's."""
    code = walked({**CODE, "low": [*IN, *ask(0x18), "488BC8", ("E8", "last"), ("488D0D", CONST), "488908", KEEP, *OUT],
                   **{f"for_{n:x}": [*IN, *ask(n), "488BC8", ("E8", "last"), KEEP, *OUT] for n in (0x14, 0x20)}})
    assert one_type(code, a="by_last", b="by_last", c="sets", d="sets", e="by_last") == ["abe"]
    assert one_type(code, a="by_last", b="low", c="low", d="by_last", e="low") == ["ad", "bce"]
    assert one_type(code, a="by_last", b="low", c="for_14") == one_type(code, a="for_20", b="for_20") == []
    assert one_type(code, a="by_short", b="by_short") == one_type(code, a="by_void", b="by_void") == one_type(code, a="main", b="main") == []


def test_a_classs_members(monkeypatch):
    """All of it, from a class's own functions: what its member leads to is `operator new`'s, by the constructor that builds it and by the functions of
    its table; two of one constructor's lead to one type. Without `operator new` none of it is known."""
    from sdkgen import fields, pointed
    from test_pointed import _class
    two = [f"to_{o:x}" for o in (0x28, 0x30)]
    reader, sym = made({**CODE, **{n: [*IN, *ask(0x18), "488BC8", ("E8", "last"), f"488943{n[3:]}", *OUT] for n in two}}, const=bytes(0x40))
    monkeypatch.setattr(fields, "own_blocks", lambda _r: reader._block)
    classes = [{**_class("Prop", None, 0x80, [sym[n] for n in ("through", "holds", *two)], 0x9100), "ctor_rva": None, "dtor_rva": None}]
    reader.sites = {sym["new"]: [sym[n] + 12 for n in ("main", "factory", *two)], sym["factory"]: [sym["through"] + 8]}
    fg = FlowGraph(reader)

    met = []

    def meets(w):
        met.append(ObjWalks(reader, fg, news=w.news, makers=w.makers))          # those that meet more are read with, and know who makes one
        return met[-1]

    def read(news):
        got = fields.places_of(reader, fg, lambda _t: False, classes, [], lambda t: {CONST: [sym["slot"]], CONST + 0x20: [sym["main"]]}.get(t, []), news=news, meets=meets)
        assert got["inner"].reach.walks is met[-1] and (sym["factory"] in met[-1].makers) == bool(news)
        doc, _also = pointed.read(got, fields.functions_of(classes, []))
        assert {k: v["size"] for k, v in doc["objects"].items() if "size" in v} == ({"Prop+0x20": "0x40", "Prop+0x28": "0x18", "Prop+0x60": "0x40"} if news else {}), \
            "what the object in place at +0x40 makes too"
        return got, doc["objects"].get("Prop+0x20", {}), [r["offset"] for r in doc["classes"].get("Prop+0x20", [])]
    got, o, at = read(frozenset({sym["new"], sym["real"]}))
    assert (o["size"], o["built"], at) == ("0x40", hex(sym["ctor"]), ["0x0", "0x8", "0x10", "0x14", "0x2c"]) and got["beyond"] == {}
    assert got["one_type"] == [{("Prop", 0x28), ("Prop", 0x30)}]
    assert read(frozenset())[1:] == ({}, [])


# -- what both builds show -----------------------------------------------------------------------------
def committed(build, name):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.mark.parametrize("build", BUILDS)
def test_control_no_field_lies_past_an_objects_end(build):
    """What any code does through these members, the functions that build the objects or others, lies within the length they are built with, which
    no other rule reads. 118 of the kinds of object have one (40 before a smart pointer was followed)."""
    doc = committed(build, "pointers")
    sizes = {n: int(o["size"], 16) for n, o in doc["objects"].items() if "size" in o}
    ends = {n: max(int(r["offset"], 16) + r.get("width", 1) for r in doc["classes"][n]) for n in sizes}
    assert len(sizes) == 118 and all(ends[n] <= sizes[n] for n in sizes)
