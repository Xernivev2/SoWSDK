# SPDX-License-Identifier: MIT
"""The engine's interfaces (sdkgen/engine.py, roadmap 3.19): each rule on hand-assembled functions, then what both builds show."""

import os
import struct
import types

import pytest
from capstone.x86 import X86_OP_MEM, X86_REG_RIP

from sdkgen import births, engine
from sdkgen.engine import Walks
from sdkgen.flowgraph import FlowGraph
from sdkgen.vtables import VTableReader
from test_births import IN, OUT, ask
from test_setnames import made
from test_startup import BASE, CONST, DATA, RET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]

# -- a small engine, hand-assembled --------------------------------------------------------------------
G0, G1, G2, G3, G4 = (DATA + 8 * i for i in range(5))
T0, T8, TA, TB, TB8, BASE_T = (CONST + 0x40 * i for i in range(6))
SLOTS = {T0: ["get_a", "get_base", "get_b8", "either", "itself", "null_a", "far"], T8: ["base_a", "base_own"], TA: ["done", "done"], TB: ["done"],
         TB8: ["done", "own_b"], BASE_T: ["done"]}


def table(t, off=0, r="rcx"):
    """[r + off] = the table t"""
    return [("488D05", t), {"rcx": "488941", "rbx": "488943"}[r] + f"{off:02X}"]


def load(g, r="rcx"):
    return ({"rcx": "488B0D", "rax": "488B05", "rdx": "488B15"}[r], g)


CALL = "488B01"                                                         # rax = [rcx]: its table
CODE = {
    "new": ["33C0", RET],
    "base": [*table(BASE_T), "488BC1", RET],
    # the engine: 0x30 bytes, a base's constructor first, two tables, A at +0x18 by a function that leaves it there, B at +0x20; two copies in globals
    "engine": [*IN, ("E8", "base"), *table(T0, 0, "rbx"), *table(T8, 8, "rbx"), "488D4B18", ("E8", "make_a"), *ask(0x18), "488BC8", ("E8", "b"), "48894320",
               "488B4318", ("488905", G1), "488B4320", "4883C008", ("488905", G2), "488BC3", *OUT],
    "a": [*table(TA), "488BC1", RET],
    "b": [*table(TB), *table(TB8, 8), "488BC1", RET],
    "make_a": [*IN, *ask(0x40), "488BC8", ("E8", "a"), "488903", *OUT],
    "make": [*IN, *ask(0x30), "488BC8", ("E8", "engine"), "488903", "488BC3", *OUT],
    "init": ["4883EC38", "488D4C2420", ("E8", "make"), "488B442420", ("488905", G0), "4883C438", RET],
    "stop": [("488325", G0, "00"), ("48C705", G1, "00000000"), RET],
    # what the functions of its tables return
    "get_a": ["488B4118", RET], "get_base": ["488D4108", RET], "get_b8": [load(G2, "rax"), RET], "itself": ["488BC1", RET],
    "either": ["84D2", "7405", "488B4118", RET, "488B4120", RET], "null_a": ["84D2", "7405", "488B4118", RET, "33C0", RET], "far": ["488B4128", RET],
    "base_a": ["488B4110", RET], "base_own": ["488D41F8", RET], "own_b": ["488D41F8", RET], "done": [RET],
    # who calls them
    "uses": ["4883EC28", load(G0), CALL, "FF10", "488BC8", "488B10", "FF5208", load(G0), CALL, "FF5008", "488BC8", "488B00", "FF5000", "4883C428", RET],
    "by_register": ["4883EC28", load(G1), CALL, "488B5008", "FFD2", "4883C428", RET],
    "tail": [load(G2), CALL, "48FF6008"],
    "asks_b": ["4883EC28", load(G0), CALL, "FF5010", "488BC8", "488B00", "FF5000", "4883C428", RET],
    "helper": [load(G0, "rax"), RET], "by_helper": ["4883EC28", ("E8", "helper"), "488BC8", CALL, "FF5030", "4883C428", RET],
    "other_this": ["4883EC28", load(G0), CALL, "488BCA", "FF10", "4883C428", RET],              # through its table, on another object
    "keeps": [load(G0, "rax"), "488B4018", ("488905", G3), RET],                                # G3 = the engine's A
}


def constants():
    """Every made-up table's functions lie nowhere: only their addresses count, and `slots` says which."""
    return bytes(0x40 * len(SLOTS))


def world(functions=CODE, roots=(G0,), slots=SLOTS, unseen=(), taken=(), leaves=()):
    """(the known objects of the functions, {name: rva}, what known_of reads them through). leaves: functions .pdata has no row for."""
    reader, sym = made(functions, const=constants())
    fg = FlowGraph(reader)
    at = {a: n for n, a in sym.items()}
    refs, calls = {}, {}
    for name, a in sym.items():
        end = min([x for x in sym.values() if x > a], default=a + 0x200)
        for i in reader.md.disasm(reader.pe.read(a, end - a), BASE + a):
            for o in i.operands:
                if o.type == X86_OP_MEM and o.mem.base == X86_REG_RIP:
                    refs.setdefault(i.address - BASE + i.size + o.mem.disp, {})[i.address - BASE] = i
            if i.mnemonic == "call" and i.op_str.startswith("0x"):
                calls.setdefault(i.operands[0].imm - BASE, set()).add(a)

    def holder(x):
        return max(a for a in sym.values() if a <= x)

    def primary(x):
        return holder(x) if at[holder(x)] not in leaves else None
    go = types.SimpleNamespace(references=lambda g: (refs.get(g, {}), [1] if g in unseen else []), holder=holder, fg=types.SimpleNamespace(primary=primary))
    for g in taken:
        refs[g][0] = next(iter(reader.md.disasm(bytes.fromhex("488D0500000000"), BASE)))
    news = frozenset({sym["new"]})
    plain = births.makers(news, lambda t: calls.get(t, ()), lambda m: engine.ObjWalks(reader, fg, news=news, makers=m))

    def of(t):
        return [sym[f] for f in slots.get(t, ())]

    def fresh(makers=(), **kw):
        return Walks(reader, fg, news=news, makers={**plain, **dict(makers)}, **kw)
    got = engine.known_of(go, fresh, of, roots, lambda gs: {holder(a) for g in gs for a in refs.get(g, ())}, lambda t: calls.get(t, ()))
    return types.SimpleNamespace(known=got, sym=sym, at=at, go=go, fresh=fresh, slots=of, reader=reader, fg=fg, calls=calls)


@pytest.fixture(scope="module")
def small():
    return world()


def test_what_the_engine_is_made_of(small):
    """The object its global holds, and what its constructor makes and stores in it, by whichever function makes it; each as long as is asked for."""
    k, sym = small.known, small.sym
    assert [(p.holder, p.size, p.by) for p in k.parts] == [(None, 0x30, sym["engine"]), ((0, 0x18), 0x40, sym["a"]), ((0, 0x20), 0x18, sym["b"])]
    assert [p.tables for p in k.parts] == [{0: T0, 8: T8}, {0: TA}, {0: TB, 8: TB8}], "its own table, not the one its base's constructor stored first"
    assert k.members == {(0, 0x18): 1, (0, 0x20): 2}


def test_two_roots():
    """The parts of the second global's object are its own."""
    w = world({**CODE, "init_2": ["4883EC38", "488D4C2420", ("E8", "make_2"), "488B442420", ("488905", G4), "4883C438", RET],
               "make_2": [*IN, *ask(0x20), "488BC8", ("E8", "other"), "488903", "488BC3", *OUT],
               "other": [*IN, *table(TB, 0, "rbx"), "488D4B10", ("E8", "make_a"), "488BC3", *OUT]}, roots=(G4, G0))
    k = w.known
    assert [(p.holder, p.size) for p in k.parts] == [(None, 0x20), ((0, 0x10), 0x40), (None, 0x30), ((2, 0x18), 0x40), ((2, 0x20), 0x18)]
    assert k.members == {(0, 0x10): 1, (2, 0x18): 3, (2, 0x20): 4} and k.globals_[G4] == (0, 0) and k.globals_[G0] == (2, 0)


def test_an_object_of_a_kind_met_before_is_not_opened_again():
    """One whose constructor builds another of itself is listed, and what that one holds is not, for ever."""
    w = world({**CODE, "a": [*IN, *table(TA, 0, "rbx"), "488D4B10", ("E8", "make_a"), "488BC3", *OUT]})
    assert [p.holder for p in w.known.parts] == [None, (0, 0x18), (0, 0x20), (1, 0x10)]


def test_the_root_is_one_new_object():
    """Every store into the global says so, or empties it; not where one is not seen, nor where another object or anything else is stored there."""
    def parts(**more):
        return len(world({**CODE, **more}).known.parts)
    assert parts() == 3
    assert parts(again=["4883EC28", *ask(8), ("488905", G0), "4883C428", RET]) == 0
    assert parts(again=CODE["init"]) == 0, "two engines, one after the other"
    assert parts(again=[("488915", G0), RET]) == 0, "what the caller hands it"
    assert parts(again=["488B4208", ("488905", G0), RET]) == 0 and parts(again=[("48C705", G0, "01000000"), RET]) == 0
    assert parts(again=["33C0", ("488905", G0), RET]) == 3
    assert len(world(unseen=(G0,)).known.parts) == len(world(taken=(G0,)).known.parts) == 0
    assert len(world(roots=(G4,)).known.parts) == 0, "nothing is stored in it"
    assert len(world({**CODE, "stop": [RET, ("488915", G0), RET]}).known.parts) == 0, "a store no path reaches"


def test_the_globals_that_lead_to_its_parts(small):
    """Those the constructors fill, the second base of one too, and those any function that has the engine at hand does."""
    k = small.known
    assert k.globals_ == {G0: (0, 0), G1: (1, 0), G2: (2, 8), G3: (1, 0)}
    more = world({**CODE, "other": [("488915", G1), RET]})
    assert set(more.known.globals_) == {G0, G2, G3}, "something else is stored there too"
    assert set(world(unseen=(G2,)).known.globals_) == {G0, G1, G3}
    two = world({**CODE, "keeps": ["84C9", "740F", load(G0, "rax"), ("488905", G3), RET, load(G1, "rax"), ("488905", G3), RET]})
    assert set(two.known.globals_) == {G0, G1, G2}, "one of two objects"
    past = world({**CODE, "keeps": [*CODE["keeps"], ("488915", G3), RET]})
    assert set(past.known.globals_) == {G0, G1, G2}, "a store no path reaches"
    assert world(leaves=("keeps",)).known.globals_ == k.globals_, "a function .pdata does not list stores as any other"


def test_a_global_a_constructor_of_two_fills():
    """The constructor of two of its parts says of no global which of them it holds."""
    own = {**CODE, "b": [("48890D", G4), *CODE["b"]]}
    assert world(own).known.globals_[G4] == (2, 0)
    twice = {**own, "a": [*IN, *table(TA, 0, "rbx"), *ask(0x18), "488BC8", ("E8", "b"), "48894310", "488BC3", *OUT]}
    w = world(twice)
    assert [p.holder for p in w.known.parts] == [None, (0, 0x18), (0, 0x20), (1, 0x10)] and G4 not in w.known.globals_


def test_what_a_function_of_a_table_returns(small):
    """A part a member holds, one a global does, or another base of its own object: on every path that returns any. A base's function counts from its
    base; what a function runs on is no news."""
    told = {(n, off, SLOTS[small.known.parts[n].tables[off]][i]): to for (n, off, i), to in small.known.answers.items()}
    assert told == {(0, 0, "get_a"): (1, 0), (0, 0, "get_base"): (0, 8), (0, 0, "get_b8"): (2, 8), (0, 0, "null_a"): (1, 0),
                    (0, 8, "base_a"): (1, 0), (0, 8, "base_own"): (0, 0), (2, 8, "own_b"): (2, 0)}


def test_an_address_converted_to_its_bases():
    """Further on by a constant, and null where it is null: the carry of `neg` says which, and `sbb` makes a mask of it."""
    def gives(*body):
        return world({**CODE, "either": body}).known.answers.get((0, 0, 3))
    got, moved, mask = "488B4120", "488D4808", ("48F7D8", "481BC0", "4823C1")                       # rax = [rcx + 0x20]; rcx = rax + 8; rax = rax ? rcx : 0
    assert gives(got, moved, *mask, RET) == (2, 8) == gives(got, moved, "48F7D8", "BA01000000", "481BC0", "4823C1", RET)
    assert gives(got, moved, "48F7D8", "481BC0", "4823C8", "488BC1", RET) == (2, 8), "the other way round"
    assert gives(got, moved, "48F7D8", "4885D2", "481BC0", "4823C1", RET) is None, "the carry is another's"
    assert gives(got, moved, "48F7D8", "481BD2", "4823C1", RET) is None, "the mask lies elsewhere"
    assert gives(got, moved, "48F7D8", "481BC2", "4823C1", RET) is None, "another register less the carry"
    assert gives(got, "488D4A08", *mask, RET) is None and gives(got, "488B4918", *mask, RET) is None, "a mask of one, over the address of another"
    assert gives(got, moved, "F7D8", "481BC0", "4823C1", RET) is None and gives(got, moved, "48F7D8", "1BC0", "23C1", RET) is None, "half of it"
    assert gives("33C0", moved, *mask, RET) is None and gives(got, moved, "48F7D8", "481BC0", RET) is None, "no address"


def test_a_function_that_returns_what_a_global_holds(small):
    """And one that has an object in rax as it ends, which no caller of its reads."""
    assert {small.at[f]: to for f, to in small.known.direct.items()} == {"helper": (0, 0), "keeps": (1, 0), "uses": (1, 0), "tail": (2, 0)}


def sites(w, *names):
    got = engine.calls_of(w.known.walks, {w.sym[n] for n in names})
    return {(n, off, slot, tail) for (n, off), those in got.items() for _f, slot, _at, _size, tail in those}


def test_who_calls_them(small):
    """From the global to the function called in the end: through what one returns, a register, a tail jump, a function that hands the engine out."""
    assert sites(small, "uses") == {(0, 0, 0, False), (1, 0, 1, False), (0, 0, 1, False), (0, 8, 0, False)}
    assert sites(small, "by_register") == {(1, 0, 1, False)} and sites(small, "tail") == {(2, 8, 1, True)}
    assert sites(small, "asks_b") == {(0, 0, 2, False), (2, 8, 0, False)}
    assert sites(small, "by_helper") == {(0, 0, 6, False)} and sites(small, "other_this", "keeps") == set()
    (f, _slot, at, size, _tail), = engine.calls_of(small.known.walks, [small.sym["tail"]])[2, 8]
    assert f == small.sym["tail"] and at == f + 10 and size == 4


def test_the_calls_the_tables_own_functions_make():
    """A function of a table runs on its object, from that table's place on: it calls the others there, its other bases' and its members'."""
    def own(name, at, *body):
        w = world({**CODE, name: body})
        f = w.sym[name]
        alone = engine.calls_of(w.known.walks, [f], w.known.members)
        assert alone == {}, "of an object no one names"
        got = engine.calls_of(w.known.walks, (), w.known.members, {f: {at}})
        return {(*to, slot) for to, those in got.items() for g, slot, _at, _size, _tail in those if g == f}
    assert own("either", (0, 0), "488B01", "FF6008") == {(0, 0, 1)}, "rax = [rcx]; jmp [rax + 8]"
    assert own("either", (0, 0), "4883C108", "488B01", "FF20") == {(0, 8, 0)} and own("base_a", (0, 8), "488B01", "FF6008") == {(0, 8, 1)}
    assert own("either", (0, 0), "488B4918", "488B01", "FF6008") == {(1, 0, 1)} == own("base_a", (0, 8), "488B4910", "488B01", "FF6008"), "its member's at +0x18"
    assert own("either", (0, 0), "488B4910", "488B01", "FF6008") == set() and own("either", (0, 0), "488BCA", "488B01", "FF6008") == set(), "of no part; of a parameter"
    w = world({**CODE, "either": ["488B01", "FF6008"]})
    two = engine.calls_of(w.known.walks, (), w.known.members, {w.sym["either"]: {(0, 0), (1, 0)}})
    assert {to: {c[1] for c in those} for to, those in two.items()} == {(0, 0): {1}, (1, 0): {1}}, "one that two tables hold"


def test_a_function_that_calls_one_that_hands_the_engine_out():
    """What it stores and returns is read too: G3 is filled there, and only there."""
    w = world({**CODE, "keeps": [RET], "through": ["4883EC28", ("E8", "helper"), "488B4018", ("488905", G3), "4883C428", RET]})
    assert w.known.globals_[G3] == (1, 0) and {w.at[f] for f in w.known.direct} == {"helper", "uses", "through", "tail"}


def test_a_member_of_the_engine():
    """Read in place, without asking the engine for it."""
    w = world({**CODE, "reads": ["4883EC28", load(G0, "rax"), "488B4818", CALL, "FF5008", "4883C428", RET]})
    assert sites(w, "reads") == {(1, 0, 1, False)}


def test_a_call_by_a_register_or_on_another_object():
    """The function called may lie in a register; one called through the engine's table on something else is no call of the engine's."""
    w = world({**CODE, "other_this": ["4883EC28", load(G0), CALL, "488BCA", "FF5018", "488BC8", "488B00", "FF10", "4883C428", RET],
               "by_register": ["4883EC28", load(G0), CALL, "488B00", "FFD0", "488BC8", "488B00", "FF10", "4883C428", RET]})
    assert sites(w, "other_this") == set() and sites(w, "by_register") == {(0, 0, 0, False), (1, 0, 0, False)}
    odd = world({**CODE, "other_this": ["4883EC28", load(G0), CALL, "488BCA", "FF10", "488BC8", "488B00", "FF10", "4883C428", RET]})
    assert sites(odd, "other_this") == set(), "what it returns there is not the engine's"


def test_a_known_object_is_no_functions_own(small):
    """A function that returns what a global holds makes no object."""
    w = small.known.walks
    assert w.makes(small.sym["helper"]) is None and w.makes(small.sym["make_a"]) is not None
    assert w.walk(small.sym["helper"]).known == {4: 0}


def test_a_functions_walk_ends_within_its_callers():
    """The walk of a function that is walked because another calls it leaves the other's known objects as they were."""
    within = {**CODE, "keeps_this": ["488BC1", RET],
              "uses": ["4883EC28", *ask(8), "488BC8", ("E8", "keeps_this"), load(G0), CALL, "FF10", "488BC8", "488B10", "FF5208", "4883C428", RET]}
    w = world(within)
    fresh = w.fresh(globals_=w.known.globals_, members=w.known.members, answers=w.known.answers)
    assert set(fresh.walk(w.sym["uses"]).known.values()) == {0, 1}


def test_a_table_with_its_destructor_further_on():
    """An interface may declare functions before its destructor: the first is the table's own, wherever it lies, a second another table's."""
    def whole(*functions, stops=()):
        reader = VTableReader(types.SimpleNamespace(ptr_rva=lambda at: functions[at // 8] if at // 8 < len(functions) else None, is_exec=lambda f: f > 0))
        reader._deleting = lambda f: f >= 100                               # those from 100 on are deleting destructors
        return reader.whole(0, stops)
    assert whole(1, 100, 2, 3, 101, 4) == [1, 100, 2, 3] and whole(100, 1, 2, 101, 3) == [100, 1, 2]
    assert whole(1, 2, 100) == [1, 2, 100] and whole(1, 2, 3) == whole(1, 2, 3, 0, 100) == [1, 2, 3]
    assert whole(1, 100, 2, 3, stops={0x10}) == [1, 100] and whole(1, 2, 100, 3, stops={0x10}) == [1, 2]


# -- objects its functions make ------------------------------------------------------------------------
TC, TD = (CONST + 0x40 * (len(SLOTS) + i) for i in range(2))
MADE_SLOTS = {**SLOTS, TA: ["done", "new_c", "into_c", "new_plain", "new_a"], TC: ["done", "c_own", "done"], TD: ["done", "done"]}
A = load(G1)                                                            # rcx = the engine's A, a global has it
MADE = {**CODE,
        "c": [*IN, *table(TC, 0, "rbx"), *ask(0x18), "488BC8", ("E8", "d"), "48894310", "488BC3", *OUT],       # it makes a D of its own, at +0x10
        "d": [*table(TD), "488BC1", RET], "plain": ["C7010000000048", "488BC1", RET],
        "c_own": ["488B4910", "488B01", "FF6008"],                                              # its D's slot 1
        "new_c": ["4883EC28", *ask(0x20), "488BC8", ("E8", "c"), "4883C428", RET],              # rax = a C
        "into_c": [*IN, "488BDA", *ask(0x20), "488BC8", ("E8", "c"), "488903", "488BC3", *OUT],                 # *rdx = a C
        "new_plain": ["4883EC28", *ask(8), "488BC8", ("E8", "plain"), "4883C428", RET],         # no table
        "new_a": ["4883EC28", *ask(0x40), "488BC8", ("E8", "a"), "4883C428", RET],              # one like the engine's own A
        # a->new_c()->slot 2
        "asks_c": ["4883EC28", A, CALL, "FF5008", "488BC8", "488B00", "FF5010", "4883C428", RET],
        # a->into_c(&p); p->slot 1; p = [rsp + 0x20]
        "holds_c": ["4883EC38", A, CALL, "488D542420", "FF5010", "488B4C2420", CALL, "FF5008", "4883C438", RET],
        # one that hands on what it was so given, and who calls that one
        "hands_c": ["4883EC28", A, CALL, "FF5008", "4883C428", RET], "hands_c_on": ["4883EC28", ("E8", "hands_c"), "4883C428", RET],
        "gets_c": ["4883EC28", ("E8", "hands_c"), "488BC8", CALL, "FF5010", "4883C428", RET],
        "main_plain": ["4883EC28", *ask(8), "488BC8", ("E8", "plain"), "33C0", "4883C428", RET],
        "asks_a": ["4883EC28", A, CALL, "FF5020", "488BC8", "488B00", "FF5008", "4883C428", RET]}


@pytest.fixture(scope="module")
def making():
    return world(MADE, slots=MADE_SLOTS)


def test_an_object_a_function_of_the_engines_makes(making):
    """One kind an object, by its constructor, whichever slots make it, with what its constructor makes in turn; not one without functions of its own."""
    k, s = making.known, making.sym
    assert [(p.holder, p.size, p.by, p.tables, p.given) for p in k.parts[3:]] == [
        (None, 0x20, s["c"], {0: TC}, (1, 0, 1)), ((3, 0x10), 0x18, s["d"], {0: TD}, None)]
    assert k.members == {(0, 0x18): 1, (0, 0x20): 2, (3, 0x10): 4}
    left = {n: (0x20, None) for n in ("hands_c_on", "by_register", "asks_a")}              # the last two have one in rax as they end, which no caller reads
    assert {making.at[f]: (m.size, m.into) for f, m in k.makers.items()} == {"new_c": (0x20, None), "into_c": (0x20, 1), "hands_c": (0x20, None), "new_a": (0x40, None), **left}
    assert {making.at[f]: n for f, n in k.walks.kinds.items()} == {"new_c": 3, "into_c": 3, "hands_c": 3, "new_a": 1, **dict.fromkeys(left, 3)}, "one like a part it holds is of its kind"
    assert k.globals_ == {G0: (0, 0), G1: (1, 0), G2: (2, 8), G3: (1, 0)} and not set(k.direct) & set(k.makers)


def test_who_calls_an_object_it_makes(making):
    assert sites(making, "asks_c") == {(1, 0, 1, False), (3, 0, 2, False)} and sites(making, "holds_c") == {(1, 0, 2, False), (3, 0, 1, False)}
    assert sites(making, "hands_c") == {(1, 0, 1, False)} and sites(making, "gets_c") == {(3, 0, 2, False)}
    assert sites(making, "asks_a") == {(1, 0, 4, False), (1, 0, 1, False)}
    k, f = making.known, making.sym["c_own"]
    got = engine.calls_of(k.walks, (), k.members, {f: {(3, 0)}})
    assert {(*to, slot) for to, those in got.items() for _f, slot, *_ in those} == {(4, 0, 1)}, "its own functions call what it holds"


def test_which_object_a_function_met_where(making):
    """By the address of the call that made it, or of the load that met it."""
    w, s = making.known.walks, making.sym
    assert [w.number(s["holds_c"], n[1]) for n in w.walk(s["holds_c"]).news] == [1, 3] and w.number(s["holds_c"], 0) is None
    assert [w.number(s["main_plain"], n[1]) for n in w.walk(s["main_plain"]).news] == [None], "what it makes for itself"


def test_an_object_a_call_made_is_nowhere_twice():
    """A global that holds one leads to no known object, for another call makes another; nor is a function that returns one a way to the engine's own."""
    w = world({**MADE, "keeps_c": ["4883EC28", A, CALL, "FF5008", ("488905", G4), "4883C428", RET]}, slots=MADE_SLOTS)
    assert G4 not in w.known.globals_ and w.sym["keeps_c"] in w.known.makers and w.sym["keeps_c"] not in w.known.direct
    assert w.known.walks.kind(w.sym["keeps_c"]) == 3 and w.known.walks.kind(w.sym["new_c"]) is None and w.known.walks.kind(w.sym["done"]) is None


# -- names ---------------------------------------------------------------------------------------------
def test_a_name_in_a_text():
    of = engine.name_in
    assert of("Invalid EngineTimer passed to IEngineAnimation.CreateTracker") == ("IEngineAnimation", "CreateTracker")
    assert of("IEnginePhysics.UnregisterThread called from an invalid thread.") == ("IEnginePhysics", "UnregisterThread")
    assert of("BeginRenderTarget() -- Cannot start") == of("BeginRenderTarget: too late", {"Begin"}) == (None, "BeginRenderTarget")
    assert of("ResourceHandle: Deleting one", {"Begin"}) is of("BeginRenderTarget: too late") is of("Say BeginThis: no", {"Begin"}) is None
    assert of("Invalid controller passed to SetControllerPort") == (None, "SetControllerPort")
    assert of("not declared in IResourceMgr.h") is of("english") is None
    assert of("CThingMgr.AddThread called twice") == (None, "AddThread"), "the class behind an interface: it names no table"
    assert of("AddThread called before CThingMgr.Term") is None, "another function than the one that says it"
    assert of("CThing::AddThing() is being called") is None, "a class's own: names_of reads those"


def says(text):
    return b"\0" + text.encode() + b"\0"


def test_which_texts_name_a_function():
    def whole(pattern, text):
        m = pattern.search(says(text))
        return m is not None and m.group().decode() == text
    for text in ("Invalid EngineTimer passed to IEngineAnimation.CreateTracker", "IEnginePhysics.UnregisterThread called from an invalid thread.",
                 "BeginRenderTarget() -- Cannot start", "BeginPerspectiveViewport: Vertical FOV", "Invalid controller passed to SetControllerPort",
                 "CThingMgr.AddThread called twice", "CThing::AddThing() is being called"):
        assert whole(engine.SAYS, text), text
    for text in ("ERROR: no", "Failed: it", "not declared in IResourceMgr.h", "Invalid thing passed to it", "FileName.txt", "%s passed to Foo"):
        assert not whole(engine.SAYS, text), text
    assert whole(engine.FAILED, "ERROR in CInterfaceMgr::Init():  Could not initialize IEngineInput!") and not whole(engine.FAILED, "Could not initialize it!")


class Texts:
    """A diagnostics.Diagnostics whose texts are {text: [(a load, its function)]}, and whose gates are, by the load, the blocks before it and where each goes;
    the load lies at the block of its own address."""
    base = BASE

    def __init__(self, said=(), failed=(), gates=()):
        self.said, self.failed, self._gates = dict(said), dict(failed), dict(gates)

    def holders(self, pattern):
        return self.said if pattern is engine.SAYS else self.failed

    def gates(self, _f, site):
        return self._gates.get(site)

    def flow(self, _f):
        return {site: [types.SimpleNamespace(address=BASE + site, mnemonic="lea")] for site in self._gates}


def names(w, callers=None, **texts):
    k = w.known
    entries = {(n, off, i): f for n, p in enumerate(k.parts) for off, t in p.tables.items() for i, f in enumerate(w.slots(t))}
    return engine.names_of(Texts(**texts), k, entries, callers or (lambda f: w.calls.get(f, ())))


def test_a_slot_is_named_by_what_its_function_says(small):
    """The function itself, or one nothing else calls; the interface a text names is the table's."""
    s = small.sym
    one = {"Bad thing passed to IThing.GetAThing": [(1, s["get_a"])], "GetFarThing() -- no": [(2, s["far"]), (3, s["far"])], "Nowhere passed to NoSuchThing": [(4, None)],
           "Elsewhere passed to OtherThing": [(5, s["uses"])]}
    assert names(small, said=one) == ({(0, 0): "IThing"}, {(0, 0, 0): "GetAThing", (0, 0, 6): "GetFarThing"}, {})
    below = {"Bad thing passed to MakeBase": [(1, s["base"])]}
    assert names(small, said=below)[1] == {} and names(small, lambda f: {s["far"]}, said=below)[1] == {(0, 0, 6): "MakeBase"}
    assert names(small, lambda f: {s["far"], s["get_a"]}, said=below) == ({}, {}, {"MakeBase": [(0, 0, 0), (0, 0, 6)]}), "two functions call it"
    shared = {"Bad thing passed to IThing.MakeBase": [(1, s["base"])]}
    assert names(small, lambda f: {s["far"], s["uses"]}, said=shared) == ({}, {}, {"MakeBase": [(0, 0, 6)]}), "one of them is no slot's"


def test_a_classs_own_function_says_its_name(small):
    """`CThing::GetIt() is being called ...` names the table's class too, where one class's functions say so of it; not where a function it calls does."""
    s = small.sym
    own = {"CThing::GetIt() is being called too late": [(1, s["get_a"])], "CThing::GetFar: no": [(2, s["far"])]}
    assert names(small, said=own) == ({(0, 0): "CThing"}, {(0, 0, 0): "GetIt", (0, 0, 6): "GetFar"}, {})
    assert names(small, lambda f: {s["far"]}, said={"CThing::GetIt() is late": [(1, s["base"])]}) == ({}, {}, {})
    two = {**own, "COther::GetEither() -- no": [(3, s["either"])]}
    assert names(small, said=two) == ({}, {(0, 0, 0): "GetIt", (0, 0, 3): "GetEither", (0, 0, 6): "GetFar"}, {}), "of two classes"
    apart = {**own, "CThing::GetBase() -- no": [(3, s["base_a"])]}
    assert names(small, said=apart)[0] == {}, "one class's of two tables"


def test_what_speaks_is_a_function_where_others_begin_so(small):
    """`GetAThing: ...` where some text says a function's name that begins with Get; a class speaks alike."""
    s = small.sym
    spoken = {"GetAThing: too late": [(1, s["get_a"])], "ThingHandle: gone": [(2, s["base_a"])]}
    assert names(small, said=spoken)[1] == {}
    assert names(small, said={**spoken, "Bad thing passed to GetSomeThing": [(3, None)]})[1] == {(0, 0, 0): "GetAThing"}


def test_a_name_two_slots_say_is_neithers(small):
    s = small.sym
    both = {"Bad thing passed to SetThing": [(1, s["get_a"]), (2, s["far"])], "GetFarThing() -- no": [(3, s["far"])]}
    assert names(small, said=both) == ({}, {}, {"GetFarThing": [(0, 0, 6)], "SetThing": [(0, 0, 0), (0, 0, 6)]})
    assert names(small, said={"SetThing() -- no": [(1, s["done"])]})[1] == {}, "one function in several slots"
    apart = {"x passed to IOne.GetThis": [(1, s["get_a"])], "x passed to IOne.GetThat": [(2, s["base_a"])]}
    assert names(small, said=apart)[0] == {}, "one name of two tables"


def test_two_classes_may_each_have_a_function_of_one_name(small):
    """Each text says whose function it is; where one does not, or one class's two functions say it, it is no slot's."""
    s = small.sym
    each = {"COne::Release() -- no": [(1, s["get_a"])], "CTwo::Release() -- no": [(2, s["base_a"])]}
    assert names(small, said=each)[1:] == ({(0, 0, 0): "Release", (0, 8, 0): "Release"}, {})
    ways = {"x passed to IOne.Release": [(1, s["get_a"])], "x passed to ITwo.Release": [(2, s["base_a"])]}
    assert names(small, said=ways)[1:] == ({(0, 0, 0): "Release", (0, 8, 0): "Release"}, {})
    third = {**each, "CTwo::Release: again": [(3, s["far"])]}
    assert names(small, said=third)[1:] == ({(0, 0, 0): "Release"}, {"Release": [(0, 0, 6), (0, 8, 0)]})
    nobodys = {**each, "Release() -- no": [(3, s["far"])]}
    assert names(small, said=nobodys)[1:] == ({}, {"Release": [(0, 0, 0), (0, 0, 6), (0, 8, 0)]}), "whose the third is, it does not say"


def test_an_interface_that_could_not_be_initialized(small):
    """The one whose function's answer decides that the text is said."""
    f = small.sym["uses"]
    at = sorted((at, table) for table, got in engine.calls_of(small.known.walks, [f]).items() for _f, _slot, at, _size, _tail in got)
    assert [t for _at, t in at] == [(0, 0), (1, 0), (0, 0), (0, 8)]

    def blk(*sites):
        return [types.SimpleNamespace(address=BASE + a, mnemonic=m) for a, m in sites]

    def interface(*gates):
        return names(small, failed={"Could not initialize IThing!": [(7, f)]}, gates={7: gates})[0]
    first, second = ((a, "call") for a, _t in at[:2])
    assert interface((blk(first, (3, "test")), 7)) == {(0, 0): "IThing"}
    assert interface((blk(first, second, (3, "test")), 7)) == {(1, 0): "IThing"}, "the answer of the last call decides"
    assert interface((blk(first, (3, "call"), (4, "test")), 7)) == {}, "a call of something else's function"
    assert interface((blk(first), 7), (blk((3, "call")), 8)) == interface((blk((3, "call")), 8), (blk(first), 7)) == {(0, 0): "IThing"}, "the branch that goes there"
    assert interface((blk(first), 8)) == interface((blk((3, "test")), 7)) == interface() == {}
    assert names(small, failed={"Could not initialize IThing!": [(7, f)]})[0] == {}, "a function too long to say"
