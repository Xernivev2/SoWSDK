# SPDX-License-Identifier: MIT
"""What the game reports, and the names it reports it under (sdkgen/telemetry.py, roadmap 3.17): a made-up game whose functions have the
shapes of the exe's, one that breaks each rule; then what is committed, and the exes read again."""

import os

import pytest

from sdkgen import savedwork, telemetry
from sdkgen.insns import Decoder
from sdkgen.telemetry import BOOL, DOUBLE, FLOAT, INT64, NODE, NUMBER, SMALL_NUMBER, STRING, WIDE, Tell, member, one_name, roles, spelled
from test_savedwork import CAPTAIN, GOT, WORLD_IN as TO_WORLD, ld, ld4, work_of
from test_savefile import T, name
from test_startup import RET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["steam-1.21", "gog-1.21"]


# -- a game that reports ---------------------------------------------------------------------------------
def maker(read, builds):
    """rcx = where the node goes, r8 = where the value lies: what `read` takes through rbx is handed to `builds`."""
    return ["48895C2408", "57", "4883EC20", "488BF9", "498BD8", "B910000000", ("E8", "alloc"), read, "488BC8", ("E8", builds), "488B5C2430",
            "488907", "488BC7", "4883C420", "5F", RET]


def writer(store, made, insert="insert"):
    """rcx = the report, rdx = the name; `store` puts the value in [rax + 0x18]."""
    return ["488BC4", "48895808", store, "57", "4883EC30", "488BF9", "4C8D4018", "488D48E8", "488BDA", ("E8", made), "488BD3", "488BCF",
            "4C8B00", "48832000", "4C89442458", "4C8D442458", ("E8", insert), "488D4C2420", ("E8", "drop"), "488B5C2440", "4883C430", "5F", RET]


REPORTS = {
    "alloc": ["488BC1", RET], "drop": ["33C0", RET], "insert": ["4889542410", "4883EC28", ("E8", "drop"), "4883C428", RET],
    "says": ["4883EC28", "488BCA", ("E8", "measure"), "4883C428", RET], "says_wide": ["4883EC28", "488BCA", ("E8", "measure_wide"), "4883C428", RET],
    "measure": ["33C0", "803C0800", "7405", "48FFC0", "EBF5", RET], "measure_wide": ["33C0", "66833C4100", "7405", "48FFC0", "EBF4", RET], "counts": ["895108", RET], "keeps": ["488BC1", "48895108", RET], "holds": ["488BC1", RET],
    "loses": ["488BC1", RET], "make_lost": maker("488B13", "loses"),
    "make_text": maker("488B13", "says"), "make_int64": maker("488B13", "keeps"), "make_other": maker("488B13", "holds"),
    "make_bool": maker("8A13", "counts"), "make_number": maker("8B13", "counts"), "make_small": maker("0FB613", "counts"),
    "make_float": maker("F30F100B", "counts"), "make_double": maker("F20F100B", "counts"),
    "tell_text": writer("4C894018", "make_text"), "tell_int64": writer("4C894018", "make_int64"), "tell_number": writer("44894018", "make_number"),
    "tell_bool": writer("44884018", "make_bool"), "tell_float": writer("F30F115018", "make_float"), "tell_double": writer("F20F115018", "make_double"),
    "tell_node": ["48895C2408", "4889742410", "57", "4883EC30", "488BF9", "498BF0", "488D4C2420", "488BDA", ("E8", "drop"), "4C8D442458", "488BD3",
                  "488BCF", "4C8B08", "48832000", "4C894C2458", ("E8", "insert"), "488BCE", "488B5C2440", "488B742448", "4883C430", "5F", ("E9", "drop")],
    # a record's own name where its flag says it has one, else "no name"
    "record_name": ["F6410102", "7405", "488B4120", RET, ("488D05", T("no name")), RET],
}
LEAVES = "alloc", "drop", "counts", "keeps", "loses", "record_name", "measure", "measure_wide"


def tell(kind, called, *load):
    """Report under a name what `load` leaves in r8 or xmm2."""
    return [*load, name(called), "488BCE", ("E8", f"tell_{kind}")]


def told(kind, called, *load, store="48894C2430"):
    """The same by a node of its own; `load` leaves the value in rcx."""
    return [*load, store, "4C8D442430", "488D4C2420", ("E8", f"make_{kind}"), "4C8D442430", name(called), "488B08", "48894C2430", "488BCE", ("E8", "tell_node")]


def reports(*body, of=CAPTAIN):
    """rcx = the report; rbx = a captain."""
    return ["56", "53", "4883EC48", "488BF1", *tell("text", "schemaName", ("4C8D05", T("no name"))), *tell("number", "schemaVersion", "41B803000000"),
            *of, "488BD9", *body, "4883C448", "5B", "5E", RET]


def game(*body, leaves=(), **more):
    return work_of({**REPORTS, "report": reports(*body), **more}, leaves=(*LEAVES, *leaves))


GUID, MADE_AT = tell("text", "guid", "4C8D4360"), tell("int64", "created_at", "4C8B4358")


def tells(work):
    """({a captain's place: (the name, the kind, how wide)}, the same of the functions that answer for it)."""
    places, answers = work.told()
    return tuple({k: (one_name(r["names"]), *r["kinds"], *r["widths"]) for k, r in rows.items()} for rows in (places, answers))


def captains(*body, **more):
    """{a captain's offset: what is told of it}."""
    places, _answers = tells(game(*body, **more)[0])
    return {path[0]: what for (of, path), what in places.items() if of == "Captain" and len(path) == 1}


# -- the functions -----------------------------------------------------------------------------------------
EVERY = [*GUID, *told("small", "tier"), *told("other", "extra"), *told("lost", "more"), *told("float", "speed"), *told("double", "span")]


def found(leaves=LEAVES, **more):
    work, sym = work_of({**REPORTS, "report": reports(*EVERY), **more}, leaves=leaves)
    return telemetry.find(work.pe, Decoder()), {at: n for n, at in sym.items()}


def test_the_functions_a_report_is_made_with():
    """By the two names every report has, and what the functions called with them have in common."""
    r, names = found()
    assert names[r.insert] == "insert"
    assert {names[fn]: how for fn, how in r.writers.items()} == {
        "tell_text": ("r8", STRING), "tell_int64": ("r8", INT64), "tell_number": ("r8", NUMBER), "tell_bool": ("r8", BOOL), "tell_float": ("xmm2", FLOAT),
        "tell_double": ("xmm2", DOUBLE), "tell_node": (NODE, None)}
    assert {names[fn]: kind for fn, kind in r.makers.items()} == {
        "make_small": SMALL_NUMBER, "make_other": None, "make_lost": None, "make_float": FLOAT, "make_double": DOUBLE}
    assert {names[fn] for fn in r.functions} == {"report"}


@pytest.mark.parametrize("builder, kind", [
    (["4883EC28", "488BCA", ("E8", "measure_wide"), "4883C428", RET], WIDE), (["4883EC28", ("E8", "tells"), "4883C428", RET], None),
    (["4883EC28", "488BF2", ("E8", "drop"), "488BCE", ("E8", "measure"), "4883C428", RET], STRING),         # kept over a call, in rsi
    (["4883EC28", ("E8", "drop"), "488BCA", ("E8", "measure"), "4883C428", RET], None),                     # and not in rdx
    (["488D4202", "0FB702", RET], WIDE), (["488BD0", "0FB602", RET], None), (["8BC2", "0FB600", RET], None),
    (["483BD1", "0FB602", RET], STRING), (["4883EC28", ("E8", "tells"), RET, "0FB602"], None), (["33C0", RET, "0FB602"], None),
])
def test_how_wide_a_text_s_letters_are(builder, kind):
    """As what is handed its address first reads it; one no letter of which is seen read is of no kind."""
    r, names = found(says=builder, tells=["4883EC28", ("E8", "tells"), "4883C428", RET])
    assert {names[fn]: k for fn, (_how, k) in r.writers.items()}["tell_text"] == kind


def test_no_report_is_found_without_its_two_names():
    """Nor where the two functions share a second one that takes the name."""
    work, _sym = work_of({**REPORTS, "report": [*CAPTAIN, RET]}, leaves=LEAVES)
    assert telemetry.find(work.pe, Decoder()) is None and work.told() == ({}, {})
    listed = [n for n in LEAVES if n != "drop"]
    assert found(listed, drop=["488BC2", RET])[0] is None and found(listed, drop=["BA01000000", "488BC2", RET])[0] is not None


def test_what_is_no_writer_or_maker():
    """One that inserts under a name of its own reports; one that keeps no node, or reads two values, makes none."""
    own = ["4883EC28", "4C89442430", name("fixed"), ("E8", "insert"), *tell("number", "schemaVersion", "41B803000000"), "4883C428", RET]
    r, names = found(own=own)
    assert "own" not in {names[fn] for fn in r.writers} and "own" in {names[fn] for fn in r.functions}
    code = maker("488B13", "holds")
    for broken in (maker("488B13488B0B", "holds"), [c for c in code if c != "488907"], ["33C0" if c == "488BC7" else c for c in code],
                   [c for c in code if c != ("E8", "alloc")]):
        r, names = found(make_other=broken)
        assert "make_other" not in {names[fn] for fn in r.makers} and "make_lost" in {names[fn] for fn in r.makers}


# -- what is told ------------------------------------------------------------------------------------------
def test_the_places_a_report_tells():
    assert captains(*GUID, *MADE_AT, *tell("number", "level", "448B4350"), *tell("bool", "is_hurt", "448A4354"), *tell("float", "speed", "F30F105348")) == {
        0x60: ("guid", STRING, 1), 0x58: ("created_at", INT64, 8), 0x50: ("level", NUMBER, 4), 0x54: ("is_hurt", BOOL, 1), 0x48: ("speed", FLOAT, 4)}


def test_a_value_told_by_a_node_of_its_own():
    """The node's kind is its maker's; a value widened first is the place's."""
    assert captains(*GUID, *told("small", "tier", "8A4B50", store="884C2430"), *told("number", "level", "0FB74B52", store="894C2430"),
                    *told("text", "slug", "488B4B68")) == {
        0x60: ("guid", STRING, 1), 0x50: ("tier", SMALL_NUMBER, 1), 0x52: ("level", NUMBER, 2), 0x68: ("slug", STRING, 8)}


def test_a_record_is_told_by_its_own_name():
    """What a function returns that returns no more than a record's name is that record's; another text's is an answer."""
    of = ["488B4B70", ("E8", "record_name"), "4C8BC0"]
    assert captains(*GUID, *tell("text", "tribe", *of)) == {0x60: ("guid", STRING, 1), 0x70: ("tribe", "record", 8)}
    always = game(*GUID, *tell("text", "tribe", *of), record_name=["4885C9", "7405", "488B4120", RET, ("488D05", T("no name")), RET])[0]
    assert ("Captain", (0x70,)) not in tells(always)[0], "it returns a name the record may not have"


def test_a_text_for_one_that_is_empty():
    """`cmove` over a constant text: the other is told."""
    either = ["488B4B70", ("E8", "record_name"), "84C0", ("488D0D", T("no name")), "480F44C8"]
    assert captains(*GUID, *told("text", "tribe", *either))[0x70] == ("tribe", "record", 8)
    two = ["488B4B78", ("E8", "record_name"), "488BD0", "488B4B70", ("E8", "record_name"), "480F44D0", "488BCA"]
    assert set(captains(*GUID, *MADE_AT, *told("text", "tribe", *two))) == {0x58, 0x60}, "one of two records is no one's"


def answers(*body, **more):
    work, sym = game(*body, **more)
    at = {a: n for n, a in sym.items()}
    return {(of, at[fn], given): what[:2] for (of, fn, given), what in tells(work)[1].items()}, work, sym


def test_what_a_function_answers_of_an_object():
    """A number handed second is told apart where the function reads it."""
    asks = ["488BCB", "33D2", ("E8", "scores"), "448BC0"], ["488BCB", "BA02000000", ("E8", "scores"), "448BC0"]
    body = [*GUID, *tell("number", "score", *asks[0]), *tell("number", "worth", *asks[1])]
    got, work, sym = answers(*body, scores=["8B4150", "0FAFC2", "03C2", RET], leaves=["scores"])
    assert got == {("Captain", "scores", 0): ("score", NUMBER), ("Captain", "scores", 2): ("worth", NUMBER)} and work.reads(sym["scores"]) == ["rdx"]
    alone = [*GUID, *tell("number", "score", *asks[0])]
    assert answers(*alone, scores=["8B4150", "0FAFC0", RET], leaves=["scores"])[0] == {("Captain", "scores", None): ("score", NUMBER)}


def test_what_is_no_answer_of_an_object():
    """A number made with an answer, and an answer of what lies in it."""
    asks = [("E8", "scores"), "41B801000000", "4101C0"]
    game_ = dict(scores=["8B4150", "0FAFC0", RET], leaves=["scores"])
    assert answers(*GUID, *tell("number", "score", "488BCB", *asks), **game_)[0] == {}
    assert answers(*GUID, *tell("number", "score", "488D4B10", ("E8", "scores"), "448BC0"), **game_)[0] == {}


def test_a_function_that_picks_a_place_tells_that_place():
    """Its truth too. But one that picks a bit of it answers: the place holds more."""
    assert captains(*GUID, *tell("number", "level", "488BCB", ("E8", "level"), "448BC0"), level=["8B4150", RET], leaves=["level"])[0x50] == ("level", NUMBER, 4)
    alive = dict(alive=["33C0", "394150", "0F95C0", RET], leaves=["alive"])
    assert captains(*GUID, *tell("bool", "is_alive", "488BCB", ("E8", "alive"), "448AC0"), **alive)[0x50] == ("is_alive", BOOL, 4)
    got, work, _sym = answers(*GUID, *tell("bool", "is_spy", "488BCB", ("E8", "spy"), "448AC0"), spy=["8B4150", "C1E81C", "83E001", RET], leaves=["spy"])
    assert got == {("Captain", "spy", None): ("is_spy", BOOL)} and [r["bit"] for r in savedwork.document(work, GOT, {})["answers"]] == [[0x50, 28]]


def finds(*load):
    """What a function returns of the lair the world leads to, 0 where there is none."""
    return [*TO_WORLD, ld("rax", "rax", 0x30), "4885C0", f"74{sum(len(x) // 2 for x in load) + 1:02X}", *load, RET, "33C0", RET]


def test_a_value_out_of_an_object_a_function_finds():
    """It is told of the object it lies in, not of the one the function was asked of; one made of it is an answer."""
    body = [*GUID, *(x for n in ("depth", "age") for x in tell("number", n, "488BCB", ("E8", n), "448BC0"))]
    funcs = {"depth": finds(ld4("rax", "rax", 0x60)), "age": finds(ld4("rax", "rax", 0x64))}
    work, sym = game(*body, **funcs, leaves=funcs)
    places, asked = tells(work)
    assert work.walks.returned(sym["depth"]) is None and work.walks.returned(sym["depth"], True)[1:4] == ((0x60,), 0, 4), "a number leads nowhere"
    assert {k: v for k, v in places.items() if k[0] != "Captain"} == {("Lair", (0x60,)): ("depth", NUMBER, 4), ("Lair", (0x64,)): ("age", NUMBER, 4)} and asked == {}
    through = {n: [ld("rax", "rcx", 0x30), ld4("rax", "rax", at), RET] for n, at in (("depth", 0x60), ("age", 0x64))}
    of_world = [x for n in ("depth", "age") for x in tell("number", n, *TO_WORLD, "488BC8", ("E8", n), "448BC0")]
    assert tells(game(*GUID, *of_world, **through, leaves=through)[0]) == (places, {}), "by a way through what it is handed"
    got, _work, _sym = answers(*body, **{**funcs, "depth": finds(ld4("rax", "rax", 0x60), "FFC8")}, leaves=funcs)
    assert got == {("Captain", "depth", None): ("depth", NUMBER)}


def test_who_says_a_name():
    """The function that reports the name itself, not one that says it with a role or calls the same place otherwise."""
    fort = reports(*tell("text", "overlord_guid", "4C8D4360"), *tell("int64", "overlord_created_at", "4C8B4358"))
    work, sym = work_of({**REPORTS, "fort": fort, "report": reports(*GUID, *MADE_AT)}, leaves=LEAVES)
    rows = savedwork.document(work, GOT, {})["told"]
    assert {r["name"]: (r["said"], r["by"]) for r in rows} == {n: (n, f"0x{sym['report']:x}") for n in ("guid", "created_at")}
    alone, sym = work_of({**REPORTS, "report": fort}, leaves=LEAVES)
    assert {r["name"]: r["said"] for r in savedwork.document(alone, GOT, {})["told"]} == {"guid": "overlord_guid", "created_at": "overlord_created_at"}
    assert savedwork.said_so({("guid", "npc_guid"): 5, ("guid", "a_guid"): 9, ("guid", "b_guid"): 7, ("id", "id"): 1}, "guid") == {"said": "a_guid", "by": "0x9"}


def test_what_an_answer_is_handed_after_the_second():
    """A constant every report hands it, where the function reads it."""
    def handed(*thirds, scores=("8B4150", "410FAFC0", "03C2", RET)):
        body = [x for third in thirds for x in tell("number", "score", "488BCB", "BA02000000", third, "4533C9", ("E8", "scores"), "448BC0")]
        work, _sym = game(*GUID, *body, scores=list(scores), leaves=["scores"])
        return [(r["given"], r["reads"], r["beside"]) for r in savedwork.document(work, GOT, {})["answers"]]
    assert handed("41B807000000") == [(2, ["r8", "rdx"], {"r8": 7})] == handed("41B807000000", "41B807000000")
    assert handed("41B807000000", "41B808000000") == handed("4C8B4370") == [(2, ["r8", "rdx"], {})]
    assert handed("41B807000000", scores=("8B4150", "0FAFC2", RET)) == [(2, ["rdx"], {})]


def test_one_build_s_document():
    """What two reports make two kinds of has no row, nor what no kind is known of."""
    work, sym = game(*GUID, *tell("number", "level", "448B4350"), *tell("int64", "level", "448B4350"), *told("lost", "more", "488B4B68"), *tell("number", "slots", "488BCB", "488B5370", ("E8", "slots"), "448BC0"),
                     slots=["8B4210", "034150", RET], leaves=["slots"])
    doc, by = savedwork.document(work, GOT, {}), f"0x{sym['report']:x}"
    assert doc["told"] == [{"at": "Captain+0x60", "width": 1, "name": "guid", "kind": "text", "said": "guid", "by": by}]
    assert doc["answers"] == [{"in": "Captain", "function": f"0x{sym['slots']:x}", "given": "Captain+0x70", "reads": ["rdx"], "beside": {}, "bit": None, "name": "slots",
                               "kind": "number", "said": "slots", "by": by}]


def test_what_an_answer_is_handed_second():
    """The place it was read from, where the function reads it; one that is not known is said to be read."""
    unknown = [x for n in ("slots_taken", "slots_free") for x in tell("number", n, "488BCB", "488B12", ("E8", n), "448BC0")]
    funcs = {n: ["8B4210", "034150", *more, RET] for n, more in (("slots_taken", []), ("slots_free", ["FFC0"]))}
    got, _work, _sym = answers(*unknown, **funcs, leaves=funcs)
    assert got == {("Captain", n, None): (n, NUMBER) for n in funcs}
    fixed = ["BA02000000" if x == "488B12" else x for x in unknown]
    assert {name for name, _kind in answers(*fixed, **funcs, leaves=funcs)[0].values()} == {"taken", "free"}, "a constant is no other thing"
    body = [*GUID, *tell("number", "slots", "488BCB", "488B5370", ("E8", "slots"), "448BC0")]
    places = [set(r["given"]) for f in (["8B4210", "034150", RET], ["8B4150", "0FAFC0", RET]) for r in game(*body, slots=f, leaves=["slots"])[0].told()[1].values()]
    assert places == [{"Captain+0x70"}, {None}]


# -- the names ---------------------------------------------------------------------------------------------
def row(called, place, of=0, path=()):
    return Tell(called, (of, path), place, None, NUMBER, 4)


def test_a_name_without_the_role_its_object_has():
    """What all that is told of one object begins with; an object of which one thing is told is not described."""
    said = [row("overlord_tribe", 1), row("overlord_level", 2), row("guid", 1, 5), row("state_id", 2, 5), row("bodyguard_of", 9, 7)]
    assert list(roles(said).values()) == ["tribe", "level", "guid", "state_id"]
    assert list(roles([row("overlord", 1), row("overlord_level", 2)]).values()) == ["overlord", "overlord_level"], "a name keeps a word"
    assert roles([row("level", 1), row("level", 2)]) == roles([row("level", 1), row("rank", 1)]) == {}
    asked = [row(n, None, 3, (8,))._replace(asked=(n, None)) for n in ("slots_taken", "slots_free")]
    for given, names in ((None, ["taken", "free"]), ((), ["slots_taken", "slots_free"]), ((0, (), 0), ["slots_taken", "slots_free"]), ((3, (0x10,), 0), ["slots_taken", "slots_free"]),
                         ((3, (8, 0x20), 0), ["taken", "free"])):
        assert list(roles([t._replace(given=given) for t in asked]).values()) == names, "of a value that does not lie in it"


def test_the_name_most_reports_give():
    assert one_name({"guid": {1}, "subject_guid": {2}, "npc_guid": {3, 4}}) == "guid" and one_name({"npc_guid": {3, 4}, "bodyguard_of": {1}}) == "npc_guid"
    assert one_name({"id": {1, 2, 3}, "fort_guid": {1}}) == "fort_guid" and one_name({"id": {1}}) == "id"
    assert one_name({"faction": {1}, "target_zone": {2}}) is None is one_name({}) and one_name({"faction": {1, 2}, "zone": {2}}) == "faction"


def test_how_a_name_is_spelled():
    assert [spelled(n) for n in ("state_id", "guid", "npc_guid", "created_at", "xp_gained")] == ["StateID", "GUID", "NPCGUID", "CreatedAt", "XPGained"]


@pytest.mark.parametrize("kind, width, uses, gives", [
    (BOOL, 1, "flag", ("uint8", "m_bState")), (BOOL, 4, "flag", None), (BOOL, 1, "integer", None),
    (NUMBER, 2, "integer", ("whole", "m_nState")), (INT64, 4, "integer", ("whole", "m_nState")), (INT64, 8, "flag", None), (NUMBER, 4, "float", None),
    (FLOAT, 4, None, ("float", "m_fState")), (DOUBLE, 8, "double", ("double", "m_dState")), (STRING, 1, "integer", ("char", "m_szState")),
    (STRING, 8, "pointer", ("text", "m_szState")), (WIDE, 1, "integer", None), (STRING, 8, "integer", None), (STRING, 1, "pointer", None), ("record", 8, "pointer", ("record:Record", "m_pState")),
])
def test_what_a_field_is_named_and_typed(kind, width, uses, gives):
    said = {"name": "state", "kind": kind, "width": width}
    assert member({"width": width, "kind": uses}, said, "whole") == gives and member({"width": width + 1, "kind": uses}, said, "whole") is None


# -- the exes --------------------------------------------------------------------------------------------
@pytest.mark.parametrize("build, insert, captain", [("steam-1.21", 0x2CEC18, 0x50C138), ("gog-1.21", 0x359928, 0x5595FC)])
def test_the_functions_the_exe_reports_with(request, monkeypatch, build, insert, captain):
    """The same of both builds. CONTROL: two names the save code hands on, both to the same two functions, lead to no report."""
    pe = request.getfixturevalue(f"{build.split('-')[0]}_table").pe
    decoder = Decoder()
    got = telemetry.find(pe, decoder)
    assert got is not None and got.insert == insert and captain in got.functions
    assert (len(got.writers), len(got.makers), len(got.functions)) == (8, 17, 73)
    assert sorted((how, k or "") for how, k in got.writers.values()) == [
        ("r8", WIDE), ("r8", BOOL), ("r8", INT64), ("r8", NUMBER), ("r8", STRING), (NODE, ""), ("xmm2", DOUBLE), ("xmm2", FLOAT)]
    assert sorted(k or "" for k in got.makers.values()) == ["", WIDE, *[BOOL] * 2, DOUBLE, FLOAT, *[INT64] * 2, *[NUMBER] * 6, SMALL_NUMBER, *[STRING] * 2]
    saved = "PlayerKills", "XPLevel"
    called = telemetry._named_calls(pe, decoder, saved)
    assert len(called[saved[0]]) == 2 and called[saved[0]] == called[saved[1]]
    monkeypatch.setattr(telemetry, "ANCHORS", saved)
    assert telemetry.find(pe, decoder) is None
