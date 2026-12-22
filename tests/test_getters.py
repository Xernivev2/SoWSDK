# SPDX-License-Identifier: MIT
"""The getters of a record's settings, found by running them (sdkgen/getters.py, roadmap 3.15 step 2): on small
hand-assembled functions that read a record as the game's do. Both exes are run in the tests at the end."""

import collections
import json
import os
import struct

import pytest

from sdkgen import getters
from sdkgen.schemas import SETTING_SIZE
from sdkgen.startup import Memory
from test_startup import BASE, CONST, DATA, go, image, number

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RET = "C3"
TYPE, ROWS = DATA, DATA + 0x100
SETTINGS = [{"name": n, "type": t, **more} for n, t, more in (
    ("Link", "record", {}), ("Speed", "float", {}), ("Count", "int", {}), ("On", "bool", {}), ("Off", "bool", {}),
    ("Mode", "enum", {"enum": "EMode"}), ("List", "record", {"count": "any"}), ("Title", "string", {}))]
ENUMS = [{"name": "EMode", "values": [["None", 0], ["Walk", 7], ["Run", 9]]}]
HASHES = {n: h for h, n in enumerate(["Run", "Title", "On", "Speed", "None", "Mode", "Link", "Count", "List", "Off", "Walk"], 0x1000)}
VALUE = {"pointer": "488B04C8", "dword": "8B04C8", "float": "F30F1004C8"}      # mov rax / mov eax / movss xmm0, [rax + rcx*8]
BIT = "8BD1" + "C1EA05" + "8B04D0" + "0FA3C8" + "0F92C0"      # edx = ecx >> 5; eax = [rax + rdx*8]; bt eax, ecx; setb al


def number4(n):
    return struct.pack("<I", n & 0xFFFFFFFF).hex()


def getter(i, value, element=False, wrong=None, record="4C8BD1", pick=None):
    """The function that returns setting i of the record in rcx: by its index where the declarations are bound, else by
    its hash, through every descriptor. `wrong`: the setting it takes by hash instead; `pick`: r8d, which of its values."""
    at, other = SETTING_SIZE * i, SETTING_SIZE * (i if wrong is None else wrong)
    pick = pick or ("448BC2" if element else "4533C0")                # r8d = edx, or 0
    take = "0FB7490E" + "4103C8" + "498B4210" + value + RET           # ecx = the descriptor's place + r8d; rax = the values
    slow = "8B90" + number4(other + 0x20) + "498B4A08" + "3911" + "7406" + "4883C110" + "EBF6" + take
    fast = "0FB688" + number4(at + 0x40) + "48C1E104" + "49034A08" + take
    return [record, pick, ("488B05", TYPE), "83B8" + number4(at + 0x30) + "02", "0F8C" + number4(len(fast) // 2), fast + slow]


def rows_of(pe, sym, names):
    """Only these functions have a .pdata row, each as long as it is."""
    ends = sorted(sym.values()) + [pe.sections[0].rva + pe.sections[0].vsize]
    pe._fn_begin = sorted(sym[n] for n in names)
    pe._fn_end = [next(e for e in ends if e > a) for a in pe._fn_begin]
    pe._fn_unwind = [0] * len(pe._fn_begin)


def made(functions, settings=SETTINGS, rows=(), types=1):
    """The functions in an image with one record type (or several alike, their declarations' pointers side by side), called once each by one that returns 0: {name: (the setting it
    returns, whether rdx picks one of its values)}. `rows`: those with a .pdata row."""
    calls = {"caller": [("E8", n) for n in functions] + ["33C0", "0F57C0", RET]}
    pe, sym = image({**calls, **functions}, data=bytes(0x900))
    rows_of(pe, sym, rows)
    ts = [{"at": f"{TYPE + 8 * i:#x}", "settings_at": f"{ROWS:#x}", "settings": settings} for i in range(types)]
    got = getters.read(pe, ts, ENUMS, HASHES.__getitem__, frozenset())
    assert [g.at for g in got] == sorted(g.at for g in got)
    names = {a: n for n, a in sym.items()}
    return {names[g.at]: (settings[g.setting]["name"], g.element) for g in got}


AT = {s["name"]: i for i, s in enumerate(SETTINGS)}


def test_each_type_of_setting_is_returned_its_way():
    kinds = {"Link": "pointer", "Speed": "float", "Count": "dword", "Title": "pointer"}
    functions = {n: getter(AT[n], VALUE[kind]) for n, kind in kinds.items()}
    functions.update({n: getter(AT[n], BIT) for n in ("On", "Off")})
    assert made(functions) == {n: (n, False) for n in functions} == made(functions, rows=functions)
    # the same bits in another register, or too few of them, are not the setting
    assert made({"speed": getter(AT["Speed"], VALUE["dword"]), "link": getter(AT["Link"], VALUE["dword"]),
                 "on": getter(AT["On"], VALUE["dword"]), "all": getter(AT["On"], "8BD1C1EA058B04D0"), "count": getter(AT["Count"], VALUE["float"])}) == {}


def test_an_enums_getter_returns_the_value_the_name_stands_for():
    """The record holds the hash of the value's name: a function that returns the hash is no getter."""
    said = "".join(f"3D{number4(HASHES[n])}7506B8{number4(v)}C3" for n, v in ENUMS[0]["values"])      # cmp eax; jne; mov eax; ret
    assert made({"value": getter(AT["Mode"], VALUE["dword"] + said), "hash": getter(AT["Mode"], VALUE["dword"])}) == {"value": ("Mode", False)}


def test_rdx_may_pick_one_of_several_values():
    assert made({"each": getter(AT["List"], VALUE["pointer"], element=True), "first": getter(AT["List"], VALUE["pointer"]),
                 "past": getter(AT["Link"], VALUE["pointer"], element=True),
                 "second": getter(AT["List"], VALUE["pointer"], pick="41B801000000")}) == {"each": ("List", True), "first": ("List", False)}


def test_a_getter_says_the_same_on_every_run():
    """Another setting by hash than by index; one more value read; a value changed; a run that does not end."""
    more = "488B5008" + VALUE["pointer"]                              # rdx = [rax + 8], then the value
    assert made({"two": getter(AT["Link"], VALUE["pointer"], wrong=AT["Title"]), "reads": getter(AT["Link"], more),
                 "makes": getter(AT["Count"], VALUE["dword"] + "FFC0"), "none": [("488B05", TYPE), "33C0", RET],
                 "ends": [("488B05", TYPE), "CC"], "stops": getter(AT["Link"], VALUE["pointer"] + "CC"),
                 "off": getter(AT["On"], BIT + "33C0"), "good": getter(AT["Link"], VALUE["pointer"])}) == {"good": ("Link", False)}


def test_a_function_is_asked_where_a_leaf_it_calls_loads_the_declarations():
    """The game's own: `call bound; test; call index; ...`, each a leaf that loads the type's declarations."""
    at = SETTING_SIZE * AT["Link"]
    leaf = [("488B05", TYPE), "0FB680" + number4(at + 0x40), RET]     # al = the setting's index
    calls = ["4C8BD1", ("E8", "index"), "8BC8", "48C1E104", "49034A08", "0FB7490E", "498B4210", VALUE["pointer"], RET]
    assert made({"index": leaf, "link": calls}, rows=["link", "caller"]) == {"link": ("Link", False)}
    assert made({"index": leaf, "link": calls}, rows=["link", "caller", "index"]) == {}      # one with a frame is none of these


def test_a_leaf_is_short():
    """Of code without a .pdata row the function is the call's target before it, and only near it."""
    far = ["90" * getters.LEAF] + getter(AT["Link"], VALUE["pointer"])
    assert made({"near": ["90" * 8] + getter(AT["Link"], VALUE["pointer"]), "far": far}, rows=["caller"]) == {"near": ("Link", False)}
    assert made({"far": far}, rows=["caller", "far"]) == {"far": ("Link", False)}


def test_code_that_may_load_two_types_is_asked_of_each():
    """A byte that is no instruction's first reads as a jump (Steam's getter of a UIItemData's UnknownSkillName: the E9 of
    `mov rbp, rcx`); code that does need both types' declarations answers of neither, and two answers are none."""
    pe, sym = image({"caller": [("E8", "two"), ("E8", "one"), RET], "one": [("488B05", DATA), RET],
                     "two": [("488B05", DATA), ("4C8B0D", DATA + 8), RET]}, data=bytes(0x100))
    rows_of(pe, sym, ["caller"])
    assert getters.candidates(pe, {DATA: 0, DATA + 8: 1}) == {sym["caller"]: [0, 1], sym["one"]: [0], sym["two"]: [0, 1]}
    link, other = getter(AT["Link"], VALUE["pointer"]), [("488B05", TYPE + 8), RET]
    assert made({"other": other, "link": link + [("E9", "other")]}, rows=["caller", "link"], types=2) == {"link": ("Link", False)}
    second = [("488B05", TYPE + 8) if x == ("488B05", TYPE) else x for x in link]
    assert made({"other": [("488B05", TYPE), RET], "link": second + [("E9", "other")]}, rows=["caller", "link"], types=2) == {"link": ("Link", False)}
    either = link[:2] + [("488B05", TYPE), "4885C0", "7507", ("488B05", TYPE + 8)] + link[3:]         # whichever there is
    assert made({"either": either}, types=2) == {} and made({"either": either}) == {"either": ("Link", False)}
    both = link[:2] + [("4C8B0D", TYPE + 8), "418B11"] + link[2:]        # r9 = the other type's; edx = [r9]
    assert made({"both": both}, types=2) == {} and made({"both": link}, types=2) == {"both": ("Link", False)}


def test_the_made_up_record_is_the_one_the_games_lookup_reads():
    """Sorted by hash, 16 bytes each; a bool's place counts bits; a list has two values."""
    r = getters.Record({"settings": SETTINGS}, [HASHES[s["name"]] for s in SETTINGS], {"EMode": [(5, 0), (6, 7)]})
    rows = [struct.unpack("<IIBBBBHH", r.descriptors[i:i + 16]) for i in range(0, len(r.descriptors), 16)]
    assert [x[0] for x in rows] == sorted(HASHES[s["name"]] for s in SETTINGS)
    by = {x[0]: x for x in rows}
    title, on, many = by[HASHES["Title"]], by[HASHES["On"]], by[HASHES["List"]]
    assert title[4:] == (4, 0, 1, 0) and on[4:] == (1, 0, 1, 32) and many[4] == 10 and many[6] == 2
    assert len(r.places) == len(SETTINGS) + 1 and r.places[title[7]] == (AT["Title"], 0)
    assert r.holds(on[7] // 32, 0) == 0 and r.holds(on[7] // 32, 1) == 0xFFFFFFFF
    mode = by[HASHES["Mode"]][7]
    assert (r.holds(mode, 0), r.holds(mode, 1)) == (5, 6) and r.holds(many[7], 0) != r.holds(many[7] + 1, 0) != r.holds(many[7], 1)
    assert r.holds(99, 1) == 0


def test_the_getters_in_the_file():
    """Beside the setting they return; what the walk follows is the whole setting, in the register and as wide as its type."""
    ts = [{"path": "A", "settings": [{"name": n, "type": t} for n, t in (("On", "bool"), ("Count", "int"), ("Mode", "enum"), ("Speed", "float"),
                                                                         ("Title", "string"), ("Link", "record"))] + [{"name": "Group"}]}]
    getters.attach(ts, [getters.Getter(0x10 * (i + 1), 0, i, False) for i in range(6)] + [getters.Getter(0x99, 0, 5, True), getters.Getter(0xA0, 0, 5, False)])
    assert [s.get("getters") for s in ts[0]["settings"]] == [["0x10"], ["0x20"], ["0x30"], ["0x40"], ["0x50"], ["0x60", "0xa0"], None]
    assert [s.get("element_getters") for s in ts[0]["settings"]] == [None] * 5 + [["0x99"], None]
    assert getters.returns(ts) == {
        0x10: ("A.On", "rax", 1), 0x20: ("A.Count", "rax", 4), 0x30: ("A.Mode", "rax", 4), 0x40: ("A.Speed", "xmm0", 4),
        0x50: ("A.Title", "rax", 8), 0x60: ("A.Link", "rax", 8), 0xA0: ("A.Link", "rax", 8)}


TEXTS = {"none": 0, "one": CONST + 0x10, "same": CONST + 0x20, "other": CONST + 0x30, "empty": CONST + 0x40}
CONSTS = b"".join(x.ljust(0x10, b"\0") for x in (struct.pack("<f", 2.5), b"Hit", b"Hit", b"Miss", b""))


def eax(n):
    return "B8" + number4(n)


@pytest.mark.parametrize("kind, default, code, honest", [
    ("float", 2.5, [("F30F1005", CONST)], True), ("float", 2.0, [("F30F1005", CONST)], False), ("float", None, ["0F57C0"], True), ("float", None, [], False),
    ("int", -3, [eax(-3)], True), ("int", None, ["33C0"], True), ("int", 3, ["33C0"], False), ("int", 0xFFFFFFFF, [eax(-1)], True),
    ("int", None, [eax(0x500)], False), ("int", None, ["0FB601"], True), ("int", 1, [("8B05", ROWS + 0x30)], True),
    ("bool", True, ["B001"], True), ("bool", None, [eax(0x500)], True), ("bool", True, ["32C0"], False),
    ("enum", "Walk", [eax(7)], True), ("enum", "Run", [eax(7)], False), ("enum", 9, [eax(9)], True), ("int of", "Run", [eax(9)], True),
    ("string", "one", [("488B05", ROWS + 0x10)], True), ("string", "one", [("488D05", TEXTS["same"])], True), ("string", "one", [("488D05", TEXTS["other"])], False),
    ("string", "none", ["33C0"], True), ("string", "none", [("488D05", TEXTS["empty"])], False), ("text", "empty", ["33C0"], False), ("text", "one", ["B801000000"], False),
    ("record", None, ["33C0"], True), ("record", "A/Record", ["33C0"], True), ("record", None, ["48B80000000001000000"], False), ("vector3", [1.0, 0.0, 0.0], ["33C0"], True),
    ("int", None, ["CC"], False)])
def test_a_getter_returns_the_default_of_a_record_that_lacks_the_setting(kind, default, code, honest):
    """The function is run on a record without settings. What it leaves above a bool's byte is no matter; above an int's
    four bytes neither, but an int is all four: a yes or no over what was read is none. A text is compared as a text."""
    pe, sym = image({"get": [*code, RET]}, const=CONSTS, data=bytes(0x900))
    s = {"name": "S", "type": kind.split()[0]}
    if kind in ("enum", "int of"):
        s["enum"] = "EMode"
    memory = Memory()
    if s["type"] in ("string", "text"):
        for i, ch in enumerate(struct.pack("<Q", TEXTS[default] and BASE + TEXTS[default])):
            memory.put(ROWS + 0x10 + i, ch)
    elif default is not None:
        s["default"] = default
    g = getters.Getter(sym["get"], 0, 0, False)
    assert getters.honest(pe, memory, [{"settings_at": f"{ROWS:#x}", "settings": [s]}], ENUMS, [g], frozenset()) == [g] * honest


# -- what the emulator learned for them ------------------------------------------------------
def test_a_signed_division_and_a_bit():
    """cdq; idiv: toward zero; bt: the bit in the carry, the zero flag kept."""
    code = ["B8F9FFFFFF", "99", "B902000000", "F7F9", ("8905", DATA), ("8915", DATA + 4),       # -7 / 2 = -3, -1 left
            "B80C000000", "33D2", "B903000000", "0FA3C8", "0F92C2", ("8915", DATA + 8), RET]    # bit 3 of 12
    p = go({"main": code})
    assert (number(p, DATA), number(p, DATA + 4), number(p, DATA + 8)) == (0xFFFFFFFD, 0xFFFFFFFF, 1)
    p = go({"main": ["B807000000", "99", "B902000000", "F7F9", ("8905", DATA), ("8915", DATA + 4), RET]})
    assert (number(p, DATA), number(p, DATA + 4)) == (3, 1)
    p = go({"main": ["33C0", "0FA3C0", "0F94C1", "0FB6C9", ("890D", DATA), RET]})                # xor; bt; sete
    assert number(p, DATA) == 1
    for eax, high in (("F0FFFFFF", 0xFFFFFFFF), ("F0FFFF7F", 0)):                                # cdqe; mov [m], rax
        p = go({"main": ["48B8" + eax + "05000000", "4898", ("488905", DATA), RET]})
        assert (number(p, DATA), number(p, DATA + 4)) == (int.from_bytes(bytes.fromhex(eax), "little"), high)


@pytest.mark.parametrize("by", ["33C9", "83C9FF"])
def test_a_division_that_faults_raises(by):
    """By 0; the lowest number by -1."""
    from sdkgen.emulate import EmuError
    with pytest.raises(EmuError, match="faults"):
        go({"main": ["B800000080", "99", by, "F7F9", RET]})


# -- the builds ------------------------------------------------------------------------------
def _committed(build):
    with open(os.path.join(ROOT, "data", build, "schemas.json"), encoding="utf-8") as f:
        return json.load(f)


def test_the_committed_getters():
    """No function returns two settings, and both builds have a function for all but a few of the same settings."""
    have, kinds = {}, {}
    for build in ("steam-1.21", "gog-1.21"):
        rows = [(t["path"], t["name"], s) for t in _committed(build)["types"] for s in t["settings"]]
        every = [f for _p, _n, s in rows for k in ("getters", "element_getters") for f in s.get(k, ())]
        assert len(every) == len(set(every)) and not any("getters" in s for _p, _n, s in rows if "type" not in s)
        have[build] = {(p, n, s["name"], k) for p, n, s in rows for k in ("getters", "element_getters") if k in s}
        kinds[build] = collections.Counter(s["type"] for _p, _n, s in rows for k in ("getters", "element_getters") for _f in s.get(k, ()))
    a, b = have.values()
    assert (len(a), len(b), len(a - b), len(b - a)) == (10602, 10602, 5, 5), "each of these is inlined into its one user there"
    assert kinds["steam-1.21"].most_common(6) == [
        ("record", 5215), ("bool", 1469), ("float", 1406), ("string", 1180), ("int", 846), ("enum", 226)]


# -- the exes --------------------------------------------------------------------------------
ASKS = [("Faction.ResurrectionChance", "MinTotalResurrected", {"steam-1.21": "0x6dc784", "gog-1.21": "0x26d4f0"}),
        ("Inventory.ItemAffix", "Pred_ILvlMin", {"steam-1.21": "0x64a1a0", "gog-1.21": "0x63b108"})]


@pytest.mark.parametrize("build", ["steam-1.21", "gog-1.21"])
def test_the_getters_of_an_exe(begun, build):
    """Each candidate function of the exe, run on a record made up, gives the committed getters and two more: each asks a
    yes or no of a setting, and does not return its default."""
    from sdkgen.schemas import Classes, exe_hash
    (pe, started, quiet), doc = begun(build), _committed(build)
    want = {k: [[s.pop(k, None) for s in t["settings"]] for t in doc["types"]] for k in ("getters", "element_getters")}
    with open(os.path.join(ROOT, "data", build, "arguments.json"), encoding="utf-8") as f:
        function = int(json.load(f)["properties"]["machinery"]["hash"], 16)
    got = getters.read(pe, doc["types"], doc["enums"], Classes(exe_hash(pe, function)).hash, quiet)
    good = getters.honest(pe, started.memory, doc["types"], doc["enums"], got, quiet)
    assert sorted((doc["types"][g.type]["path"], doc["types"][g.type]["settings"][g.setting]["name"], hex(g.at)) for g in set(got) - set(good)) == \
        [(p, n, at[build]) for p, n, at in ASKS]
    getters.attach(doc["types"], good)
    assert {k: [[s.get(k) for s in t["settings"]] for t in doc["types"]] for k in want} == want
