# SPDX-License-Identifier: MIT
"""The engine's data and headers (sdkgen/enginedoc.py, sdkgen/emit_engine.py, roadmap 3.19): the whole step on a small engine assembled by hand, how
both builds are joined and compared, the headers, then what both exes show."""

import copy
import json
import os
import re
import struct
import types

import pytest

from sdkgen import births, emit_engine, engine, enginedoc
from sdkgen.addresses import address_ids
from sdkgen.bindings import BindingReader
from sdkgen.cppcheck import compile_check, compile_run, find_vcvars
from sdkgen.emit_ids import ids_hpp
from sdkgen.flowgraph import FlowGraph
from sdkgen.pe import PEImage, Section
from test_births import IN, OUT, ask
from test_engine import CALL, CODE, G0, G1, G2, MADE, MADE_SLOTS, SLOTS, T0, T8, TA, TB, TB8, TC, load, table
from test_setnames import made
from test_startup import BASE, CONST, DATA, RET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]
TEXTS = CONST + 0x40 * len(MADE_SLOTS)


def read(functions=CODE, slots=SLOTS, texts=(), leaves=(), members=(), through=()):
    """(engine.json's content for the functions, their tables and texts in the image, {name: rva}). texts: {name: text}; leaves: the functions
    .pdata has no row for; members, through: what the game's classes hold, and the calls through it, each call's first two by {name: rva}."""
    words, at = {}, TEXTS + 1
    raw = b"\0"
    for name, text in dict(texts).items():
        words[name], raw, at = at, raw + text.encode() + b"\0", at + len(text) + 1
    functions = {n: [(x[0], words.get(x[1], x[1]), *x[2:]) if isinstance(x, tuple) else x for x in items] for n, items in functions.items()}
    const = bytearray(TEXTS - CONST) + raw
    sym = made(functions, const=bytes(const))[1]
    for t, fs in slots.items():
        for i, f in enumerate(fs):
            struct.pack_into("<Q", const, t - CONST + 8 * i, BASE + sym[f])
    reader, sym = made(functions, const=bytes(const))
    BindingReader._call_sites(reader)
    rows, no_row = reader.pe.function_of, {sym[n] for n in leaves}
    reader.pe.function_of = lambda at: fn if (fn := rows(at)) is not None and fn[0] not in no_row else None
    fg, news = FlowGraph(reader), frozenset({sym["new"]})
    plain = births.makers(news, lambda t: {fg.primary(s) for s in reader.sites.get(t, ())} - {None}, lambda m: engine.ObjWalks(reader, fg, news=news, makers=m))
    calls = {k: {(sym[f], slot, sym[f] + at, *more) for f, slot, at, *more in those} for k, those in dict(through).items()}
    return enginedoc.read(reader, fg, enginedoc.know(reader, fg, engine.ObjWalks(reader, fg, news=news, makers=plain)), dict(members), calls), sym


@pytest.fixture(scope="module")
def small():
    return read()


def test_the_most_called_global():
    """By `mov rcx, [rip + g]; mov rax, [rcx]; call [rax + 8k]`, the same at any place, a slot's offset of any width, a jump too; the most first."""
    def pe(*items):
        """Sections of code: calls through the globals, each with the bytes of its call."""
        raws = []
        for one in items:
            raw = b""
            for g, call in one:
                raw += b"\x48\x8b\x0d" + struct.pack("<i", g - (0x1000 * (1 + len(raws)) + len(raw) + 7)) + b"\x48\x8b\x01" + bytes.fromhex(call)
            raws.append(raw)
        sections = [Section(f"s{i}", 0x1000 * (i + 1), len(raw), 0, len(raw), 0x60000020) for i, raw in enumerate(raws)]
        return types.SimpleNamespace(sections=[*sections, Section("d", 0x8000, 8, 0, 8, 0xC0000040)], section_raw=lambda s: raws[(s.rva >> 12) - 1] if s.rva < 0x8000 else 1 / 0)
    assert enginedoc.most_called(pe([(0x9010, "FF10"), (0x9000, "FF5008")], [(0x9000, "FF9010010000"), (0x9020, "FFD0"), (0x9008, "48FFA010010000")])) == [0x9000, 0x9010]
    assert enginedoc.most_called(pe([(0x9010, "FF10"), (0x9000, "FF10"), (0x9010, "FF10")])) == [0x9010, 0x9000], "not the first in the image"
    assert enginedoc.most_called(pe([(0x9010, "FF6008"), (0x9000, "FFA010010000"), (0x9008, "FF20")])) == [0x9000, 0x9008, 0x9010], "by address where as many call"


def test_the_root_is_the_first_whose_constructor_makes_two_objects(small):
    """Objects of the engine itself, with a table of their own."""
    doc, _sym = small
    assert doc["root"] == f"{G0:#x}"
    one = {**CODE, "engine": [*IN, *table(T0, 0, "rbx"), "488D4B18", ("E8", "make_a"), "488BC3", *OUT]}
    assert read(one)[0] == {"root": None, "objects": [], "globals": {}, "functions": {}, "members": {}, "unsure": {}, "control": {}}
    bare = {**CODE, "b": ["488BC1", RET]}
    assert read(bare)[0]["root"] is None, "the second object has no table"
    within = {**one, "a": [*IN, *table(TA, 0, "rbx"), *ask(0x18), "488BC8", ("E8", "b"), "48894308", "488BC3", *OUT]}
    assert read(within)[0]["root"] is None, "the second is the first one's, not the engine's"


def slots(doc, table):
    return {i: s for (n, i), s in enginedoc.slots_of(doc).items() if n == table}


def test_the_objects_and_what_leads_to_them(small):
    """Each by its place in the engine, with every table its constructor leaves; the globals and functions that lead to one, and the slots that give one."""
    doc, sym = small
    assert [(o["at"], o["size"], o["constructor"], [(t["offset"], t["table"], len(t["slots"])) for t in o["tables"]]) for o in doc["objects"]] == [
        ("Engine", "0x30", f"{sym['engine']:#x}", [("0x0", f"{T0:#x}", 7), ("0x8", f"{T8:#x}", 2)]),
        ("Engine+0x18", "0x40", f"{sym['a']:#x}", [("0x0", f"{TA:#x}", 2)]),
        ("Engine+0x20", "0x18", f"{sym['b']:#x}", [("0x0", f"{TB:#x}", 1), ("0x8", f"{TB8:#x}", 2)])]
    assert doc["globals"] == {f"{G0:#x}": ["Engine", "0x0"], f"{G1:#x}": ["Engine+0x18", "0x0"], f"{G2:#x}": ["Engine+0x20", "0x8"], f"{G2 + 8:#x}": ["Engine+0x18", "0x0"]}
    assert doc["functions"][f"{sym['helper']:#x}"] == ["Engine", "0x0"]
    assert {i: s.get("gives") for i, s in slots(doc, "Engine").items()} == {
        0: "Engine+0x18", 1: "Engine/0x8", 2: "Engine+0x20/0x8", 3: None, 4: None, 5: "Engine+0x18", 6: None}
    assert {i: s.get("gives") for i, s in slots(doc, "Engine+0x20/0x8").items()} == {0: None, 1: "Engine+0x20"}


def test_what_each_function_takes_and_returns(small):
    """From its code and the calls through its table, as slotproof.py's rules have it of a class's."""
    doc, sym = small
    got = slots(doc, "Engine")
    assert [got[i]["function"] for i in range(7)] == [f"{sym[f]:#x}" for f in SLOTS[T0]]
    assert (got[3]["status"], got[3]["params"], got[3]["ret"]) == ("result", [["rdx", "bool", 1]], None) and got[0]["params"] == []
    assert (got[1]["ret"], got[1]["calls"]) == ("void*", 1) and [got[i]["calls"] for i in (3, 6)] == [0, 1]
    assert (slots(doc, "Engine+0x18")[1]["status"], slots(doc, "Engine+0x18")[1]["ret"], slots(doc, "Engine+0x18")[1]["calls"]) == ("proven", "void", 2)
    wide = read({**CODE, "far": ["448902", "488B4128", RET]})[0]                        # [rdx] = r8d
    assert slots(wide, "Engine")[6]["params"] == [["rdx", "void*", 8], ["r8", None, 4]], "an untyped one is as wide as the widest read of it"
    saved = read({**CODE, "far": ["9C", "448902", "488B4128", "9D", RET]})[0]            # pushfq first: the protection's code
    assert (slots(saved, "Engine")[6]["status"], slots(saved, "Engine")[6]["params"]) == ("partial", [])
    def handed(rdx, far=CODE["far"]):
        """What the function takes where its one caller writes rdx for it."""
        return slots(read({**CODE, "far": far, "by_helper": ["4883EC28", ("E8", "helper"), "488BC8", rdx, "488B01", "FF5030", "4883C428", RET]})[0], "Engine")[6]["params"]
    assert handed("488BD0") == [["rdx", None, None]] and handed("B201") == [["rdx", None, 1]], "rdx = rax, dl = 1: no code of the function's uses it"
    assert ["s5", None, 8] in handed("488BD0", ["488B442428", "48894108", "488B4128", RET]), "[rcx + 8] = its fifth"
    part = read({**CODE, "far": ["8B442428", "4C8B0A", RET]})[0]                        # it reads its fifth, and [rdx]
    assert (slots(part, "Engine")[6]["status"], bool(slots(part, "Engine")[6]["why"])) == ("partial", True)


FREED = ["53", "4883EC20", "488BD9", "F6C201", "740A", "BA18000000", ("E8", "done"), "488BC3", "4883C420", "5B", RET]


def test_names_destructors_and_calls_past_the_end():
    """A name a function's own text says, the function reached by a jump of the table's too; an interface's by the text its answer decides; a
    destructor in its place; a call of a slot the table does not have."""
    texts = {"told": "Bad thing passed to IThing.GetAThing", "failed": "Could not initialize IMain!", "far": "GetFarThing() -- no"}
    code = {**CODE, "base_a": [("E9", "tells")], "tells": [("488D0D", "told"), "488B4110", RET], "far": [("488D0D", "far"), "488B4128", RET],
            "starts": ["4883EC28", load(G1), CALL, "FF10", "84C0", "7507", ("488D0D", "failed"), "4883C428", RET],
            "past": ["4883EC28", load(G1), CALL, "FF5040", "4883C428", RET], "freed": FREED}
    doc, sym = read(code, {**SLOTS, TB: ["done", "freed", "done"]}, texts)
    assert {(o["at"], t["offset"]): t["interface"] for o in doc["objects"] for t in o["tables"] if t["interface"]} == {("Engine", "0x8"): "IThing", ("Engine+0x18", "0x0"): "IMain"}
    assert {k: s["name"] for k, s in enginedoc.slots_of(doc).items() if "name" in s} == {("Engine/0x8", 0): "GetAThing", ("Engine", 6): "GetFarThing"}
    assert slots(doc, "Engine+0x20") == {0: slots(doc, "Engine+0x20")[0], 1: {"function": f"{sym['freed']:#x}", "destructor": True}, 2: slots(doc, "Engine+0x20")[2]}
    assert len(doc["control"]["past_a_tables_end"]) == 1 and doc["control"]["stack_read_and_unset"] == [] and doc["unsure"] == {}
    twice = read({**code, "base_own": [("488D0D", "told"), "488D41F8", RET]}, SLOTS, {**texts, "failed": "no", "far": "no"})[0]
    assert twice["unsure"] == {"GetAThing": ["Engine/0x8 slot 0x0", "Engine/0x8 slot 0x1"]} and twice["objects"][0]["tables"][1]["interface"] == "IThing"


def test_a_byte_within_an_instruction_is_no_caller():
    """An E8 in a number reads as a call: two functions seem to reach the one that speaks, and only one does."""
    code = {**CODE, "base_a": [("E9", "tells")], "tells": [("488D0D", "told"), "488B4110", RET], "number": [("48B8E8", "tells"), "000000", RET]}
    doc, sym = read(code, texts={"told": "Bad thing passed to IThing.GetAThing"})
    assert doc["objects"][0]["tables"][1]["interface"] == "IThing" and slots(doc, "Engine/0x8")[0]["name"] == "GetAThing"


def test_a_function_pdata_does_not_list(small):
    """A leaf has no row there: what it calls through a global's table, and the function it jumps to, count as any other's."""
    assert read(leaves=("tail",))[0] == small[0]
    code = {**CODE, "base_a": [("E9", "tells")], "tells": [("488D0D", "told"), "488B4110", RET]}
    texts = {"told": "Bad thing passed to IThing.GetAThing"}
    assert slots(read(code, texts=texts, leaves=("base_a",))[0], "Engine/0x8")[0]["name"] == "GetAThing"
    both = read({**code, "base_own": [("E9", "tells")]}, texts=texts, leaves=("base_a", "base_own"))[0]
    assert both["unsure"] == {"GetAThing": ["Engine/0x8 slot 0x0", "Engine/0x8 slot 0x1"]}


def test_an_object_within_a_part():
    """Its place is on from the part that holds it, which declares it."""
    doc = read({**CODE, "a": [*IN, *table(TA, 0, "rbx"), *ask(0x18), "488BC8", ("E8", "b"), "48894308", "488BC3", *OUT]})[0]
    assert [o["at"] for o in doc["objects"]] == ["Engine", "Engine+0x18", "Engine+0x20", "Engine+0x18+0x8"]
    new = emit_engine.headers(cats(doc), "steam-1.21", "")
    assert "EnginePart_018_008* m_pEnginePart_018_008;" in new["EnginePart_018.hpp"] and "class EnginePart_018_008;" in new["EnginePart_018.hpp"]
    assert "EnginePart_018_008" not in new["Engine.hpp"] and "What the engine's +0x18+0x8 leads to" in new["EnginePart_018_008.hpp"]


@pytest.fixture(scope="module")
def making():
    return read(MADE, MADE_SLOTS)


def test_the_objects_the_functions_make(making):
    """By the slot that makes one, `Engine+0x18.0x1`, with what it holds; a slot says what it makes, and where it leaves it."""
    doc, sym = making
    assert [(o["at"], o["size"], o["constructor"], {t["offset"]: t["table"] for t in o["tables"]}) for o in doc["objects"][3:]] == [
        ("Engine+0x18.0x1", "0x20", f"{sym['c']:#x}", {"0x0": f"{TC:#x}"}), ("Engine+0x18.0x1+0x10", "0x18", f"{sym['d']:#x}", {"0x0": f"{TC + 0x40:#x}"})]
    a = slots(doc, "Engine+0x18")
    assert {i: (s.get("makes"), s.get("into")) for i, s in a.items()} == {
        0: (None, None), 1: ("Engine+0x18.0x1", None), 2: ("Engine+0x18.0x1", "rdx"), 3: (None, None), 4: ("Engine+0x18", None)}
    assert all("gives" not in s for s in a.values())
    assert [s["calls"] for s in slots(doc, "Engine+0x18.0x1").values()] == [0, 1, 2] and [s["calls"] for s in slots(doc, "Engine+0x18.0x1+0x10").values()] == [0, 1], \
        "whoever has a maker's object at hand"


def test_what_the_games_classes_do_with_one():
    """A call through the table of what a member holds is a call of that object's function, at the table's own place; a member says which it holds."""
    more = {**CODE, "prop": ["488B4910", "488B01", "BA01000000", "FF6008"]}                     # rcx = [rcx + 0x10]; rax = [rcx]; edx = 1; jmp [rax + 8]
    call = ("prop", 1, 12, 3, True)
    doc, _sym = read(more, members={("Prop", 0x10): 1, ("Prop", 0x20): 2}, through={("Prop", (0x10, 0)): {call}})
    assert doc["members"] == {"Prop+0x10": "Engine+0x18", "Prop+0x20": "Engine+0x20"}
    assert [s["calls"] for s in slots(doc, "Engine+0x18").values()] == [0, 3] and slots(read()[0], "Engine+0x18")[1]["calls"] == 2
    for at in ((0x10, 8), (0x18, 0), (0x10,), (0x10, 0, 0)):
        other = read(more, members={("Prop", 0x10): 1}, through={("Prop", at): {call}})[0]
        assert [s["calls"] for t in ("Engine+0x18", "Engine", "Engine/0x8") for s in slots(other, t).values()][:2] == [0, 2], at
    further = read(more, members={("Prop", 0x10): 2}, through={("Prop", (0x10, 8)): {call}})[0]
    assert [s["calls"] for s in slots(further, "Engine+0x20/0x8").values()][1] == 1 + slots(read()[0], "Engine+0x20/0x8")[1]["calls"]


def test_the_control_of_the_stack():
    """A call that leaves the fifth parameter unset, of a function that surely reads one on the stack; not one that only may, nor a call that leaves
    a register unset."""
    row = {"name": "Engine", "at": (0, 0), "vtable": {"slots": ["0x1", "0x2", "0x3"]}}
    data = {"slot_calls": {"classes": {"Engine": ["0xa", "0xb", "0xc", "0xd", "0xe", "0xf"]},
                           "sites": {"0xa": {"slot": 0, "stale": 5}, "0xb": {"slot": 0, "stale": 3}, "0xc": {"slot": 1, "stale": 5}, "0xd": {"slot": 2, "stale": 5}, "0xe": {"slot": 3},
                                     "0xf": {"slot": 0}}},
            "slot_params": {"functions": {"0x1": {"definite": {"rdx": 1, "s5": 1}}, "0x2": {"definite": {"rdx": 1}, "possible": ["s5"]}, "0x3": {}}}}
    assert enginedoc.control([row], data) == {"past_a_tables_end": ["0xe"], "stack_read_and_unset": ["0xa"]}


def test_the_data_as_text(small):
    """One function a line, and the same content."""
    text = enginedoc.dump(small[0], {"build": "x"})
    assert json.loads(text) == {"build": "x", **small[0]} and text.endswith("\n]}\n".replace("]", " ]\n"))
    assert sum('"function": ' in line for line in text.splitlines()) == text.count('"function": ') == 14


# -- both builds together --------------------------------------------------------------------------------
def one(status="result", params=(), ret=None, **more):
    return {"function": "0x1", "calls": 1, "status": status, "ret": ret, "ret_proof": f"{ret} by it", "params": [list(p) for p in params], "params_proof": f"{status} by it",
            "why": ["it may read more"] if status == "partial" else [], **more}


def test_one_slot_as_both_builds_show_it():
    """What one shows and the other does not contradict is shown."""
    def both(a, b):
        got, against = enginedoc.together(a, b)
        back, again = enginedoc.together(b, a)
        assert all(got[k] == back[k] for k in ("status", "ret", "ret_proof", "params", "calls")) and len(against) == len(again)
        return got["status"], got["ret"], got["params"], len(against)
    rdx, r8, xmm = ["rdx", "bool", 1], ["r8", None, 4], ["xmm2", "float", 4]
    assert both(one(params=[rdx]), one(params=[rdx])) == ("result", None, [rdx], 0)
    assert both(one("proven", [rdx], "void"), one("partial", [rdx, r8])) == ("partial", "void", [rdx, r8], 0), "the other surely reads past the end of the list"
    assert both(one("proven", [rdx, r8], "void"), one("partial", [rdx])) == ("proven", "void", [rdx, r8], 0)
    assert both(one(params=[rdx]), one(params=[rdx, r8], ret="bool", status="proven")) == ("proven", "bool", [rdx, r8], 0), "a call passes one more there"
    assert both(one("partial", [r8]), one("partial", [rdx], "bool")) == ("partial", "bool", [rdx, r8], 0)
    assert both(one("partial"), one("partial")) == ("partial", None, [], 0) and both(one(), one("partial", [rdx])) == ("partial", None, [rdx], 0)
    # types
    assert both(one(params=[["r8", None, 4]]), one(params=[["r8", None, 8]])) == ("result", None, [["r8", None, 8]], 0)
    assert both(one(params=[["rdx", None, 1]]), one(params=[["rdx", "bool", 8]])) == ("result", None, [["rdx", "bool", 8]], 0)
    assert both(one(params=[["rdx", None, 4]]), one(params=[["rdx", "bool", 8]])) == ("result", None, [["rdx", None, 8]], 1), "four bytes are read of one of one"
    assert both(one(params=[["rdx", None, None]]), one(params=[["rdx", "bool", 8]])) == ("result", None, [["rdx", "bool", 8]], 0), "no code of the one build uses it"
    assert both(one(params=[["rdx", None, None]]), one(params=[["rdx", None, 4]])) == ("result", None, [["rdx", None, 4]], 0)
    assert both(one(params=[["rdx", None, None]]), one(params=[["rdx", None, None]])) == ("result", None, [["rdx", None, None]], 0)
    assert both(one(params=[["rdx", "int32", 8]]), one(params=[["rdx", "bool", 8]])) == ("result", None, [["rdx", None, 8]], 1)
    # registers
    assert both(one(params=[xmm]), one(params=[["r8", "bool", 8]]))[0::3] == ("partial", 2), "and one of two types"
    assert both(one("partial", [["xmm1", None, 4]]), one(params=[["xmm1", "float", 8]])) == ("result", None, [["xmm1", "float", 8]], 0)
    assert both(one(params=[["xmm1", "float", 8]]), one(params=[["xmm1", "double", 8]])) == ("partial", None, [["xmm1", None, 8]], 1), "a caller cannot pass it"
    # what is returned
    assert both(one("proven", ret="bool"), one("proven", ret="void")) == ("result", None, [], 1) and both(one("proven", ret="bool"), one()) == ("proven", "bool", [], 0)


def test_what_a_joined_slot_says_of_itself():
    got = enginedoc.together(one("partial", calls=3), one("proven", ret="void", calls=5))[0]
    assert (got["ret_proof"], got["params_proof"], got["why"], got["calls"]) == ("void by it", "proven by it", [], 5)
    got = enginedoc.together(one("partial", why=["b"]), one("partial", why=["a", "b"], ret="void"))[0]
    assert (got["why"], got["ret_proof"]) == (["a", "b"], "void by it")
    assert "different" in enginedoc.together(one("proven", ret="bool"), one("proven", ret="void"))[0]["ret_proof"]
    gone = {"function": "0x1", "destructor": True}
    assert enginedoc.together(gone, {**gone, "function": "0x2"}) == (gone, [])


def test_the_builds_compared(small):
    """What must not depend on the build; a signature one shows more of does not differ."""
    doc = small[0]

    def differ(change):
        other = copy.deepcopy(doc)
        change(other)
        assert len(enginedoc.compare(doc, other)["differ"]) == len(enginedoc.compare(other, doc)["differ"])
        return enginedoc.compare(doc, other)["differ"]
    assert enginedoc.compare(doc, doc) == {"objects": 3, "tables": 5, "slots": 14, "whole": 14, "differ": []}

    def slot(o, i):
        return o["objects"][0]["tables"][0]["slots"][i]
    assert differ(lambda o: o["objects"].pop()) == ["the objects and their tables"] and differ(lambda o: o["objects"][1]["tables"][0]["slots"].pop()) == ["the objects and their tables"]
    assert differ(lambda o: o["objects"][1].update(size="0x48")) == differ(lambda o: o["objects"][0]["tables"][0].update(interface="IThing")) == ["objects"]
    assert differ(lambda o: o["globals"].popitem()) == ["globals"] and differ(lambda o: o["functions"].popitem()) == ["functions"]
    assert differ(lambda o: o["unsure"].update(X=["Engine slot 0x1", "Engine slot 0x2"])) == ["unsure"]
    for one in ({"name": "Get"}, {"gives": "Engine"}, {"makes": "Engine+0x18.0x1"}, {"into": "rdx"}):
        assert differ(lambda o: slot(o, 3).update(one)) == ["Engine slot 0x3"]
    assert differ(lambda o: slot(o, 3).update(params=[["rdx", "int32", 8]])) == ["Engine slot 0x3: position 2 is bool or int32"]
    assert differ(lambda o: slot(o, 3).update(ret="void", status="proven", function="0x9", calls=7)) == []
    assert "14 functions (14 with their parameters)" in enginedoc.compare_line(enginedoc.compare(doc, doc)) and "0 differ" in enginedoc.compare_line(enginedoc.compare(doc, doc))


def test_the_report(small):
    text = "\n".join(enginedoc.report_lines(small[0]))
    assert "| Objects, tables, functions | 3, 5, 14 |" in text and "| Globals that lead to them | 4 |" in text and f"global {G0:#x} holds" in text
    assert "| Signatures | proven 6, result 8 |" in text and "| Interfaces the exe's texts name | none |" in text and "| Calls through their tables | 9 |" in text


# -- the headers -----------------------------------------------------------------------------------------
def cats(doc, change=lambda o: None):
    other = json.loads(json.dumps(doc))
    change(other)
    return {"steam-1.21": {"engine": doc}, "gog-1.21": {"engine": other}}


def text_of(new, name):
    """A class's part of a header, a line each."""
    text = next(t for t in new.values() if re.search(rf"^class {name} \{{$", t, re.M))
    return text[text.index(f"class {name} {{"):].split("};")[0].splitlines()


def test_what_a_class_is_called():
    of = emit_engine.class_name
    assert (of("Engine", None), of("Engine/0x8", None), of("Engine+0x18", None), of("Engine+0x48/0xf0", None)) == ("Engine", "Engine_008", "EnginePart_018", "EnginePart_048_0F0")
    assert of("Engine+0x18", "IThing") == "IThing" and of("Engine+0x18+0x1020/0x8", None) == "EnginePart_018_1020_008"
    assert (of("Engine.0x12", None), of("Engine/0x8.0x3e", None), of("Engine+0x18.0x68+0x8", None)) == ("EngineMade_012", "EngineMade_008_03E", "EngineMade_018_068_008")
    assert of("Engine+0x18.0x68", "CThing") == "CThing"


def test_what_holds_an_object():
    of = emit_engine.held_by
    assert (of("Engine"), of("Engine+0x18"), of("Engine+0x18.0x68")) == ((None, 0), ("Engine", 0x18), (None, 0))
    assert of("Engine+0x18.0x68+0x8") == ("Engine+0x18.0x68", 8) and of("Engine+0x18+0x1020") == ("Engine+0x18", 0x1020)
    says = emit_engine.what_it_is
    assert (says("Engine+0x18"), says("Engine.0x12")) == ("What the engine's +0x18 leads to", "What the function at slot 0x12 of the engine makes at each call")
    assert says("Engine/0x8.0x3e") == "What the function at slot 0x3e of Engine/0x8 makes at each call"
    assert says("Engine+0x18.0x68+0x8") == "What Engine+0x18.0x68's +0x8 leads to"


def test_the_headers_of_what_the_engine_makes(making):
    """A class of its own; the function that makes one returns it, or takes a pointer to where it leaves it."""
    new = emit_engine.headers(cats(making[0]), "steam-1.21", "")
    assert sorted(new) == ["Engine.hpp", "EngineMade_018_001.hpp", "EngineMade_018_001_010.hpp", "EnginePart_018.hpp", "EnginePart_020.hpp", "all.hpp"]
    lines = [x.strip() for x in text_of(new, "EnginePart_018") if " virtual " in x]
    assert [x.split("virtual ")[1].split("  // ")[0] for x in lines] == [
        "void Unk_000();", "EngineMade_018_001* Unk_001();", "void Unk_002(EngineMade_018_001** pArg1);", "void Unk_003();", "EnginePart_018* Unk_004();"]
    assert lines[1].endswith("; makes a new EngineMade_018_001") and lines[2].endswith("; makes a new EngineMade_018_001, and leaves its address where rdx points")
    made_h = new["EngineMade_018_001.hpp"]
    assert "// What the function at slot 0x1 of Engine+0x18 makes at each call" in made_h and "EngineMade_018_001_010* m_pEngineMade_018_001_010;" in made_h
    assert re.findall(r"^class (\w+);$", new["EnginePart_018.hpp"], re.M) == ["EngineMade_018_001", "EnginePart_018"]
    named = json.loads(json.dumps(making[0]))
    named["objects"][3]["tables"][0]["interface"] = "CThing"
    new = emit_engine.headers(cats(named), "steam-1.21", "")
    assert "void Unk_002(CThing** pArg1);" in new["EnginePart_018.hpp"] and "class CThing {" in new["CThing.hpp"]


def test_the_engines_headers(small):
    """A header an object, the classes of its tables in it, each function in its slot, each object it holds at its offset."""
    new = emit_engine.headers(cats(small[0]), "steam-1.21", "// banner\n")
    assert sorted(new) == ["Engine.hpp", "EnginePart_018.hpp", "EnginePart_020.hpp", "all.hpp"] and emit_engine.classes(new) == 5
    assert re.findall(r'^#include "(.*)"$', new["all.hpp"], re.M) == ["sow/engine/Engine.hpp", "sow/engine/EnginePart_018.hpp", "sow/engine/EnginePart_020.hpp"]
    assert all(t.startswith("// banner\n#pragma once\n") for t in new.values())
    engine_h, sym = text_of(new, "Engine"), small[1]
    where = f"Steam {sym['get_a']:#x}, GOG {sym['get_a']:#x}"
    assert f"    SOW_UNNAMED_SLOT virtual EnginePart_018* Unk_000();  // slot 0x0; {where}; 1 call; gives Engine+0x18" in engine_h
    assert [re.sub(r"  //.*", "", x).split("virtual ")[1] for x in engine_h if " virtual " in x] == [
        "EnginePart_018* Unk_000();", "Engine_008* Unk_001();", "EnginePart_020_008* Unk_002();", "void Unk_003(bool bArg1);", "void Unk_004();",
        "EnginePart_018* Unk_005(bool bArg1);", "void Unk_006();"]
    assert [x.split(";")[0].strip() for x in engine_h if x.startswith("    ") and "m_p" in x or "_pad_" in x] == [
        "void* const* m_pTable_008", "uint8 _pad_0010[0x8]", "EnginePart_018* m_pEnginePart_018", "EnginePart_020* m_pEnginePart_020", "uint8 _pad_0028[0x8]"]
    assert "static Engine* Get()" in new["Engine.hpp"] and "Get()" not in new["EnginePart_018.hpp"].replace("Engine::Get()", "")
    assert re.findall(r"^class (\w+);$", new["Engine.hpp"], re.M) == ["Engine", "EnginePart_018", "EnginePart_020", "EnginePart_020_008", "Engine_008"]
    assert "// 1 function, table" in new["EnginePart_020.hpp"] and "// The interface at +0x8 of EnginePart_020: 2 functions" in new["EnginePart_020.hpp"]


def test_how_a_function_is_declared(small):
    """By what is proven of it: its name and its list, whole or not."""
    def line(**more):
        s = one(**more)
        return emit_engine._slot(5, s, {"gog-1.21": "0x2", "steam-1.21": "0x1"}, {"Engine/0x8": "IThing"}, "steam-1.21").strip().split("  // ")
    assert line() == ["SOW_UNNAMED_RESULT virtual void Unk_005();", "slot 0x5; Steam 0x1, GOG 0x2; 1 call"]
    assert line(status="proven", ret="bool", calls=0) == ["SOW_UNNAMED_SLOT virtual bool Unk_005();", "slot 0x5; Steam 0x1, GOG 0x2; bool by it"]
    assert line(name="Get", status="proven", ret="bool", calls=2)[0] == "virtual bool Get();" and line(calls=2)[1].endswith("; 2 calls")
    assert line(name="Get")[0] == "SOW_UNPROVEN_RESULT virtual void Get();"
    part = {"status": "partial", "params": [["rdx", "bool", 8], ["r8", None, 4]], "ret": "bool"}
    assert line(**part) == ["SOW_UNKNOWN_SLOT virtual void Unk_005();", "slot 0x5; Steam 0x1, GOG 0x2; 1 call; takes at least rdx (bool), r8 (type not proven); returns bool: bool by it"]
    assert line(**part, name="Get")[0] == "SOW_UNPROVEN_SIGNATURE virtual void Get();"
    assert "parameters not known" in line(status="partial", params=[])[1]
    assert line(status="proven", ret="void*", gives="Engine/0x8") == ["SOW_UNNAMED_SLOT virtual IThing* Unk_005();", "slot 0x5; Steam 0x1, GOG 0x2; 1 call; gives Engine/0x8"]
    assert line(gives="Engine/0x8")[0] == "SOW_UNNAMED_SLOT virtual IThing* Unk_005();", "what it gives is its type"
    assert line(gives="Engine/0x10", status="proven", ret="void*") == [
        "SOW_UNNAMED_SLOT virtual void* Unk_005();", "slot 0x5; Steam 0x1, GOG 0x2; 1 call; gives Engine/0x10, a place in it"]
    assert line(params=[["rdx", None, 4], ["r8", "float", 8]])[0].endswith("void Unk_005(uint32 nArg1, float fArg2);")


def test_what_the_texts_say_of_a_slot_without_a_name(small):
    """A name several functions say is no one's: each one's line says it, and whose else it is."""
    doc = copy.deepcopy(small[0])
    doc["unsure"] = {"SetIt": ["Engine slot 0x3", "Engine slot 0x4", "Engine/0x8 slot 0x0"], "GetIt": ["Engine slot 0x3"]}
    assert emit_engine.unsure_of(doc) == {
        ("Engine", 3): ["its texts say SetIt, as do those of slot 0x4, Engine/0x8 slot 0x0", "its texts say GetIt"],
        ("Engine", 4): ["its texts say SetIt, as do those of slot 0x3, Engine/0x8 slot 0x0"],
        ("Engine/0x8", 0): ["its texts say SetIt, as do those of Engine slot 0x3, Engine slot 0x4"]}
    lines = [x for x in text_of(emit_engine.headers(cats(doc), "steam-1.21", ""), "Engine") if " virtual " in x]
    assert lines[3].endswith("; its texts say SetIt, as do those of slot 0x4, Engine/0x8 slot 0x0; its texts say GetIt") and "Unk_003(" in lines[3]
    assert "its texts" not in lines[2]


def test_a_destructor_keeps_its_place(small):
    """Declared where the table has it, so that every function after it stays in its slot, and out of reach."""
    doc = copy.deepcopy(small[0])
    doc["objects"][1]["tables"][0]["slots"].insert(1, {"function": "0x77", "destructor": True})
    got = [x.strip() for x in text_of(emit_engine.headers(cats(doc), "steam-1.21", ""), "EnginePart_018")]
    k = got.index("virtual ~EnginePart_018();  // slot 0x1, Steam 0x77, GOG 0x77: its destructor")
    assert (got[k - 1], got[k + 1]) == ("protected:", "public:") and "Unk_000()" in got[k - 2] and "Unk_002()" in got[k + 2]


def test_no_headers_where_the_builds_do_not_agree(small):
    doc = small[0]
    assert emit_engine.headers(cats(doc, lambda o: o["objects"][1].update(size="0x48")), "steam-1.21", "") == {}
    assert emit_engine.headers({**cats(doc), "x": {}}, "steam-1.21", "") == emit_engine.headers({}, "steam-1.21", "") == {}
    empty = {"root": None, "objects": [], "globals": {}, "functions": {}, "members": {}, "unsure": {}, "control": {}}
    assert emit_engine.headers({"steam-1.21": {"engine": empty}, "gog-1.21": {"engine": empty}}, "steam-1.21", "") == {}
    assert emit_engine.headers(cats(doc, lambda o: o["objects"][0]["tables"][0]["slots"][3].update(params=[["rdx", "bool", 8], ["r8", "bool", 8]])), "steam-1.21", "")["Engine.hpp"].count(
        "Unk_003(bool bArg1, bool bArg2)") == 1, "both builds are read together"


def test_a_header_no_longer_there_is_removed(tmp_path):
    kept = {}
    os.makedirs(tmp_path / "sow" / "engine")
    for n in ("Old.hpp", "New.hpp", "notes.txt"):
        (tmp_path / "sow" / "engine" / n).write_text("old")
    emit_engine.write(str(tmp_path), {"New.hpp": "new"}, lambda p, t: kept.update({os.path.basename(p): t}))
    assert kept == {"New.hpp": "new"} and sorted(os.listdir(tmp_path / "sow" / "engine")) == ["New.hpp", "notes.txt"]


def test_the_engines_id(small):
    cat = {"classes": [], "engine": small[0]}
    assert address_ids(cat) == {"Global:Engine": f"{G0:#x}"} and address_ids({"classes": [], "engine": {"root": None}}) == address_ids({"classes": []}) == {}


GAME = r'''
#include <cstdio>
#include "sow/engine/all.hpp"
using namespace sow::engine;
static int s_nCalled = -1;
template <int N> static sow::uint64 Fn(void*, sow::uint64 a) { s_nCalled = N * 1000 + static_cast<int>(a & 0xFF); return 0; }
int main() {
    if (Engine::Get() != nullptr) { return 1; }                                   // before Init
    static sow::uint64 s_aEngine[6] = {}, s_aB[3] = {};
    using F = sow::uint64 (*)(void*, sow::uint64);
    static F s_aTable[7] = {Fn<0>, Fn<1>, Fn<2>, Fn<3>, Fn<4>, Fn<5>, Fn<6>}, s_aSecond[2] = {Fn<10>, Fn<11>}, s_aLast[2] = {Fn<20>, Fn<21>};
    s_aEngine[0] = reinterpret_cast<sow::uint64>(s_aTable), s_aEngine[1] = reinterpret_cast<sow::uint64>(s_aSecond), s_aEngine[4] = reinterpret_cast<sow::uint64>(s_aB);
    s_aB[1] = reinterpret_cast<sow::uint64>(s_aLast);
    static void* s_pEngine = nullptr;
    sow::detail::g_address[sow::ids::Global::Engine] = &s_pEngine;
    if (Engine::Get() != nullptr) { return 2; }                                   // before the game has made it
    s_pEngine = s_aEngine;
    Engine* p = Engine::Get();
    p->Unk_005(true);
    std::printf("%d ", s_nCalled);
    p->Unk_006();
    std::printf("%d ", s_nCalled / 1000);
    p->As_Engine_008()->Unk_001();
    std::printf("%d ", s_nCalled / 1000);
    p->m_pEnginePart_020->As_EnginePart_020_008()->Unk_001();
    std::printf("%d\n", s_nCalled / 1000);
    return 0;
}
'''


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_the_headers_call_the_right_functions(small, tmp_path):
    """Compiled and run against a made-up engine in memory: each call reaches the table's function at its slot, on the table's own object."""
    from sdkgen.emit_ids import write as write_ids
    from sdkgen.builds import KNOWN
    from sdkgen.emit_cpp import _w, core_header
    include = str(tmp_path / "include")
    os.makedirs(os.path.join(include, "sow"))
    with open(os.path.join(include, "sow", "core.hpp"), "w", encoding="utf-8") as f:
        f.write(core_header([]))

    def w(path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    write_ids(include, {b: {"Global:Engine": f"{G0:#x}"} for b in BUILDS}, KNOWN, "// banner\n", w)
    emit_engine.write(include, emit_engine.headers(cats(small[0]), "steam-1.21", "// banner\n"), w)
    ok, out = compile_run(include, "#pragma warning(disable: 4996)\n" + GAME)
    assert (ok, out) == (True, "5001 6 11 21")


# -- both exes -------------------------------------------------------------------------------------------
def _committed(build):
    with open(os.path.join(ROOT, "data", build, "engine.json"), encoding="utf-8") as f:
        return json.load(f)


OVERRIDE = {1: "AddRef", 2: "Release", 3: "SetParamFloat", 7: "SetParamVector", 9: "SetParamVector4", 0xB: "SetParamVector2", 0xD: "SetParamMatrix3x4", 0xF: "SetParamMatrix4x4",
            0x11: "SetParamTexture", 0x12: "SetParamDynamicTexture", 0x13: "SetParamTextureAnim", 0x14: "SetParamRenderTarget", 0x15: "SetParamRenderTargetVis",
            0x16: "SetParamInt", 0x1A: "CopyParam", 0x1D: "RemoveAllOverrides"}


def test_the_engine_of_both_builds():
    """Measured 2026-12-23: one object the game calls 94 functions of, and 99 more of its second base's, the 21 it leads to, and 26 that their functions
    make or that those hold; alike on both builds, but for how many calls each makes. The exe's own texts name four interfaces and 24 functions."""
    steam, gog = (_committed(b) for b in BUILDS)
    assert (steam["root"], gog["root"]) == ("0x26fefd0", "0x26fe6e8")
    assert [(o["at"], o["size"], {t["offset"]: len(t["slots"]) for t in o["tables"]}) for o in steam["objects"]] == [
        ("Engine", "0xd8", {"0x0": 94, "0x8": 99}), ("Engine+0x18", "0x70", {"0x0": 175}), ("Engine+0x20", "0x8", {"0x0": 16}),
        ("Engine+0x28", "0x8", {"0x0": 19}), ("Engine+0x30", "0x20", {"0x0": 9}), ("Engine+0x38", "0xd808", {"0x0": 41}),
        ("Engine+0x40", "0x40170", {"0x0": 7, "0x10": 11, "0x40": 11, "0x70": 11}), ("Engine+0x48", "0x248", {"0x0": 37, "0xf0": 11}),
        ("Engine+0x50", "0x28", {"0x0": 7, "0x8": 9}), ("Engine+0x58", "0xa0", {"0x0": 12, "0x38": 11}), ("Engine+0x60", "0x8", {"0x0": 243}),
        ("Engine+0x68", "0x10", {"0x0": 7}), ("Engine+0x70", "0x8", {"0x0": 8}),
        ("Engine+0x78", "0xc840", {"0x0": 38, "0x8": 7, "0xc0": 11, "0x198": 11, "0x250": 11, "0x2e0": 6}), ("Engine+0x80", "0x68", {"0x0": 27}),
        ("Engine+0x88", "0x20", {"0x0": 5, "0x8": 3}), ("Engine+0x90", "0x28", {"0x0": 19}), ("Engine+0x98", "0x110", {"0x0": 47}),
        ("Engine+0xa0", "0x8", {"0x0": 15}), ("Engine+0xa8", "0x8", {"0x0": 7}), ("Engine+0xb0", "0x10", {"0x0": 11}), ("Engine+0xc8", "0x28", {"0x0": 7}),
        ("Engine+0x78+0xc838", "0x500", {}), ("Engine.0x12", "0x118", {"0x0": 27, "0x8": 9}), ("Engine.0x28", "0x20", {"0x0": 20}),
        *((f"Engine/0x8.{i:#x}", size, {"0x0": n}) for i, size, n in ((0x17, "0x110", 14), (0x2F, "0x18", 20), (0x30, "0x18", 20), (0x31, "0x80", 4), (0x32, "0x40", 2), (0x3E, "0x28", 3))),
        ("Engine+0x18.0xb", "0x80", {"0x0": 5}), ("Engine+0x18.0x67", "0x28", {"0x0": 8}), ("Engine+0x18.0x68", "0x20", {"0x0": 30}), ("Engine+0x18.0x68+0x8", "0x28", {}),
        ("Engine+0x18.0x72", "0x18", {"0x0": 10}), ("Engine+0x18.0x72+0x10", "0x68", {}), ("Engine+0x20.0xe", "0x28", {"0x0": 16}), ("Engine+0x38.0xe", "0x28", {"0x0": 3}),
        ("Engine+0x38.0x15", "0xb0", {"0x0": 3}), ("Engine+0x38.0x28", "0x30", {"0x0": 2}), ("Engine+0x78.0x18", "0x178", {"0x0": 8}), ("Engine+0x78.0x1b", "0x20", {"0x0": 2}),
        ("Engine+0x90.0x2", "0x18", {"0x0": 11}), ("Engine+0x90.0x11", "0x38", {"0x0": 23}), ("Engine+0x90.0x12", "0x38", {"0x0": 23}), ("Engine.0x28.0x4", "0x40", {"0x0": 34}),
        ("Engine+0x90.0x11.0xa", "0x38", {"0x0": 23})]
    for doc in (steam, gog):
        named = {enginedoc.table_name(o["at"], int(t["offset"], 16)): t["interface"] for o in doc["objects"] for t in o["tables"] if t["interface"]}
        assert named == {"Engine/0x8": "IEnginePhysics", "Engine+0x38": "IEngineAnimation", "Engine+0x48": "IEngineInput", "Engine+0x18.0x68": "CMaterialOverrideHandle"}
        slots = enginedoc.slots_of(doc)
        assert {k: s["name"] for k, s in slots.items() if s.get("name")} == {
            ("Engine/0x8", 5): "RegisterThread", ("Engine/0x8", 6): "UnregisterThread", ("Engine+0x18", 0x32): "BeginRenderTarget", ("Engine+0x18", 0x37): "BeginPerspectiveViewport",
            ("Engine+0x38", 0xE): "CreateTracker", ("Engine+0x48", 0xB): "SetControllerPort", ("Engine+0x48", 0xF): "SetControllerThumbstickDeadzones", ("Engine.0x12", 6): "HostMesh",
            **{("Engine+0x18.0x68", i): n for i, n in OVERRIDE.items()}}
        assert set(doc["unsure"]) == {"SetCommandData", "SetControllerEffectValue", "AddRef", "JoinMesh", "Release", "RemoveOverride", "SendJoinRequest", "SetParamBool"} and len(doc["globals"]) == 18
        assert doc["control"] == {"past_a_tables_end": [], "stack_read_and_unset": []}
        assert (len(slots), sum(s.get("destructor", False) for s in slots.values()), sum("gives" in s for s in slots.values())) == (1383, 55, 25)
    got = enginedoc.compare(steam, gog)
    assert (got["objects"], got["tables"], got["slots"], got["whole"], got["differ"]) == (48, 59, 1383, 1107, [])
