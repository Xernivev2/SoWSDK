# SPDX-License-Identifier: MIT
"""Members a class's constructor fills through their address (sdkgen/fills.py, roadmap 3.4): what a
filler stores at its own this, on hand-assembled code checked against capstone with the register
values the propagation would give (no exe needed); which class's constructor fills which member;
the rows as arguments.json holds them and the headers declare them; the committed data; and the
Steam exe."""

import collections
import json
import os

from capstone import CS_ARCH_X86, CS_MODE_64, Cs

from sdkgen.fills import (annotate, base_of_classes, constructors, fill_of, fill_note, fills_json, members_doc,
                          neutral, on_builds, own_part, read_fills, with_leads)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x140000000
F = 0x1000                                       # the filler
K, A = 0x45F354, 0x3DE238                        # NPC +0x2CE8's builder and the allocator (Steam)
NEW = ("ret", K, ("ret", A, ("imm", 0xFF8), None), None)   # what K returned, called on A(0xFF8)


def _code(hexbytes):
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    out = {}
    for i in md.disasm(bytes.fromhex(hexbytes), BASE + F):
        out[i.address - BASE] = i
    return out


def _fill(hexbytes, **regs):
    """fill_of on the code, every site seeing rcx = this and the registers given."""
    insns = _code(hexbytes)
    state = dict({"rcx": ("this", F)}, **regs)
    return fill_of(insns, lambda sites: {a: dict(state) for a in sites}, F)


def test_the_hand_assembled_code():
    def text(h):
        return [f"{i.mnemonic} {i.op_str}" for i in _code(h).values()]
    assert text("488901c3") == ["mov qword ptr [rcx], rax", "ret "]
    assert text("48832100488901c3") == ["and qword ptr [rcx], 0", "mov qword ptr [rcx], rax", "ret "]
    assert text("48c70101000000c3") == ["mov qword ptr [rcx], 1", "ret "]
    assert text("488902c3") == ["mov qword ptr [rdx], rax", "ret "]
    assert text("48894108c3") == ["mov qword ptr [rcx + 8], rax", "ret "]
    assert text("8901c3") == ["mov dword ptr [rcx], eax", "ret "]
    assert text("488901488919c3") == ["mov qword ptr [rcx], rax", "mov qword ptr [rcx], rbx", "ret "]
    assert text("48890148c70101000000c3") == ["mov qword ptr [rcx], rax", "mov qword ptr [rcx], 1", "ret "]
    assert text("488901895904c3") == ["mov qword ptr [rcx], rax", "mov dword ptr [rcx + 4], ebx", "ret "]
    assert text("48890148891ac3") == ["mov qword ptr [rcx], rax", "mov qword ptr [rdx], rbx", "ret "]
    assert text("488901e800000000c3") == ["mov qword ptr [rcx], rax", f"call {BASE + F + 8:#x}", "ret "]
    assert text("48890148895908c3") == ["mov qword ptr [rcx], rax", "mov qword ptr [rcx + 8], rbx", "ret "]
    assert text("48895c2408488901c3") == ["mov qword ptr [rsp + 8], rbx", "mov qword ptr [rcx], rax", "ret "]
    assert text("488901e900010000") == ["mov qword ptr [rcx], rax", f"jmp {BASE + F + 0x108:#x}"]
    assert text("488901eb00c3") == ["mov qword ptr [rcx], rax", f"jmp {BASE + F + 5:#x}", "ret "]
    assert text("488901488904d1c3") == ["mov qword ptr [rcx], rax", "mov qword ptr [rcx + rdx*8], rax", "ret "]
    assert text("488701c3") == ["xchg qword ptr [rcx], rax", "ret "]


def test_a_filler_stores_one_new_object():
    """NPC +0x2CE8's filler (0x49CB20 on Steam) stores at its this what 0x45F354 returned for the
    0xFF8 bytes the allocator returned: the builder, the allocator and the size. Emptying it first
    changes nothing; anything else it stores there (a constant, another value, a second object, an
    allocation of no constant size), or no store at its this at all, is no fill."""
    got = {"builder": K, "allocator": A, "size": 0xFF8}
    assert _fill("488901c3", rax=NEW) == got
    assert _fill("48832100488901c3", rax=NEW) == got               # and qword ptr [rcx], 0 first
    assert _fill("488901c3", rax=("imm", 0)) is None                # only ever emptied: nothing built
    assert _fill("48c70101000000c3", rax=NEW) is None               # a constant
    assert _fill("488901c3", rax=("ret", K, ("this", F), None)) is None   # not fresh memory
    assert _fill("488901c3", rax=("ret", K, ("ret", A, ("arg", 2), None), None)) is None   # no constant size
    assert _fill("488901488919c3", rax=NEW, rbx=("ret", 0x10, ("ret", A, ("imm", 8), None), None)) is None
    assert _fill("488901488919c3", rax=NEW, rbx=("this", F)) is None        # the object and something else
    assert _fill("48890148c70101000000c3", rax=NEW) is None                  # the object and a constant
    assert _fill("488902c3", rax=NEW, rdx=("member", F, 8)) is None      # through another pointer only
    assert _fill("48894108c3", rax=NEW) is None                     # at +8, not at its this
    assert _fill("8901c3", rax=NEW) is None                         # four bytes
    # every other write over the member, a write it cannot place, or this handed on, is no fill;
    # what it writes past the member (in what holds it), on its frame or elsewhere is no matter
    assert _fill("488901895904c3", rax=NEW) is None                 # four bytes at +4, over the member
    assert _fill("48890148891ac3", rax=NEW) is None                 # through rdx, which the walk lost
    assert _fill("48890148891ac3", rax=NEW, rdx=("member", F, 8)) == got   # through what it loaded
    assert _fill("488901e800000000c3", rax=NEW) is None             # a call handed this
    assert _fill("488901e900010000", rax=NEW) is None               # a tail jump handed this
    assert _fill("488901eb00c3", rax=NEW) == got                    # a jump inside it
    assert _fill("48890148895908c3", rax=NEW) == got                # past the member
    assert _fill("48895c2408488901c3", rax=NEW) == got              # its frame
    assert _fill("488901488904d1c3", rax=NEW) is None               # indexed through this
    assert _fill("488701c3", rax=NEW) is None                       # exchanged


def test_each_class_s_constructor_and_its_own_part():
    """A class's constructor is where its vtable's ctor_path ends (the function its ClassDef record's
    constructor reaches that stores the class's own table: CinemaPlayer's 0x19CD998, which stores
    it through rcx kept across its base's constructor); one two classes' paths end at is none's,
    and a class whose table is no constructor's (abstract, recovered) has none. A member lies in
    the class's own part: past its C++ base (item 3.9's, else the ClassDef parent) and inside it."""
    classes = {"NPC": {"vtable": {"status": "resolved", "ctor_path": ["0x75f2c8", "0x49b858"]}},
               "CinemaPlayer": {"vtable": {"status": "resolved", "ctor_path": ["0x19cde14", "0x19cd998"]}},
               "Twin1": {"vtable": {"status": "resolved", "ctor_path": ["0x10", "0x30"]}},
               "Twin2": {"vtable": {"status": "resolved", "ctor_path": ["0x20", "0x30"]}},
               "AINodeAbstract": {"vtable": {"status": "recovered", "ctor_path": ["0x40"]}},
               "Bare": {"vtable": {"status": "resolved", "ctor_path": []}}}
    assert constructors(classes) == {0x49B858: "NPC", 0x19CD998: "CinemaPlayer"}
    by_name = {"WorldUIFort": {"parent": "GameBase", "cpp_base": {"name": "WorldUIInteractable"}, "size": 0x240},
               "WorldUIInteractable": {"parent": "GameBase", "size": 0x1D0}, "GameBase": {"parent": None, "size": 0x120}}
    base_of = base_of_classes(by_name)
    assert (base_of("WorldUIFort"), base_of("WorldUIInteractable"), base_of("GameBase")) == \
        ("WorldUIInteractable", "GameBase", None)
    assert own_part("WorldUIFort", 0x1D8, by_name, base_of)
    assert not own_part("WorldUIFort", 0x130, by_name, base_of)       # the C++ base's part, past GameBase
    assert not own_part("WorldUIFort", 0x23C, by_name, base_of)       # past its end
    assert own_part("WorldUIFort", 0x238, by_name, base_of) and own_part("GameBase", 0, by_name, base_of)


def test_what_a_constructor_fills():
    """Each call a class's constructor makes with this + off that fills its this names the member at
    +off; a call with this itself, with another object, or to a function that fills nothing names
    none; a fill outside the class's own part is refused, and a member filled with two objects
    names none, however many fills follow."""
    classes = {"NPC": {"size": 0x3000}, "CCharacter": {"size": 0x26C8}}
    bases = {"NPC": "CCharacter", "CCharacter": None}.get
    calls = {0x100: [(0x500, ("inner", 0x100, 0x2CE8)), (0x501, ("inner", 0x100, 0x2D08)), (0x500, ("this", 0x100)),
                     (0x502, ("inner", 0x999, 0x2D40)), (0x500, ("inner", 0x100, 0x26A8)),
                     (0x500, ("inner", 0x100, 0x2FFC)), (0x500, ("inner", 0x100, 0x2D50)),
                     (0x503, ("inner", 0x100, 0x2D50)), (0x500, ("inner", 0x100, 0x2D50))]}
    fills = {0x500: {"builder": 0x10, "allocator": 0x20, "size": 0xFF8}, 0x501: None,
             0x502: {"builder": 0x11, "allocator": 0x20, "size": 8}, 0x503: {"builder": 0x12, "allocator": 0x20, "size": 0x10}}
    rows, refused = read_fills({0x100: "NPC"}, calls.get, fills.get, classes, bases)
    assert rows == [{"class": "NPC", "offset": 0x2CE8, "constructor": 0x100, "filler": 0x500, "builder": 0x10,
                     "allocator": 0x20, "size": 0xFF8}]
    assert refused == ["NPC +0x26a8: 0x100 fills it outside the class's own part",
                       "NPC +0x2d50: its constructor fills it with two objects",
                       "NPC +0x2ffc: 0x100 fills it outside the class's own part"]


def test_the_rows_as_the_data_holds_them():
    """The data gives each address as text, the table the builder stores at its object's start
    (none: an object with no table) with its slot count and RTTI name; the builds compare each
    member by its object's size and whether it has a table, with what RTTI name, never by
    address or slot count (a table's walk stops where code loads an address into it)."""
    row = {"class": "NPC", "offset": 0x2C78, "constructor": 0x100, "filler": 0x500, "builder": 0x455448,
           "allocator": A, "size": 0x188}
    plain = dict(row, offset=0x2CE8, builder=K, size=0xFF8)
    got = fills_json([row, plain], lambda k: (0x1DB5880, [1, 2, 3]) if k == 0x455448 else None, lambda t: None)
    assert got == [
        {"class": "NPC", "offset": "0x2c78", "constructor": "0x100", "filler": "0x500", "builder": "0x455448",
         "allocator": "0x3de238", "size": "0x188", "table": "0x1db5880", "slots": 3, "rtti": None},
        {"class": "NPC", "offset": "0x2ce8", "constructor": "0x100", "filler": "0x500", "builder": "0x45f354",
         "allocator": "0x3de238", "size": "0xff8", "table": None, "slots": None, "rtti": None}]
    other = [dict(r, builder="0x1", constructor="0x2", filler="0x3", table=r["table"] and "0x4",
                  slots=r["slots"] and 9) for r in got]
    assert neutral(got) == neutral(other) == [("NPC", "0x2c78", "0x188", True, ""), ("NPC", "0x2ce8", "0xff8", False, "")]
    assert neutral(got) != neutral([dict(got[0], size="0x190"), got[1]])


def test_the_members_the_headers_declare():
    """A filled member no rule declares is declared m_pUnk<offset>, a pointer, saying what the
    class's constructor stores there on each build, the primary build first (its size and
    table); one already declared is left to its rule."""
    steam = [{"class": "NPC", "offset": "0x2cd8", "size": "0x530", "builder": "0x100", "table": "0x200"},
             {"class": "NPC", "offset": "0x2ce8", "size": "0xff8", "builder": "0x300", "table": None}]
    gog = [dict(steam[0], builder="0x101", table="0x201"), dict(steam[1], builder="0x301")]
    builds = {"steam-1.21": steam, "gog-1.21": gog}
    doc = members_doc(builds, "steam-1.21", lambda c, o: o == 0x2CE8)
    assert doc == {"classes": {"NPC": {"members": [{
        "offset": "0x2CD8", "name": "m_pUnk2CD8", "type": "ptr", "status": "MEASURED",
        "evidence": "NPC's constructor stores in it a new 0x530-byte object with a table (built by Steam 0x100, "
                    "Gog 0x101); what is stored there after that is not read."}]}}}
    assert [b for b, _r in on_builds(builds, "gog-1.21", "NPC", "0x2ce8")] == ["gog-1.21", "steam-1.21"]
    assert fill_note("NPC", [("steam-1.21", steam[1])]) == \
        "NPC's constructor stores in it a new 0xff8-byte object (built by Steam 0x300); what is stored there after that is not read."


def test_what_the_headers_say_of_members_declared_there():
    """A pointer another rule declares where a constructor fills (NPC's m_pUnk2CE8, a view's) says
    the fill in its evidence too; one this rule declares already says it; anything else declared
    over the 8 bytes is refused, with what. A member this rule declares keeps the Lua methods that
    reach its offset."""
    from types import SimpleNamespace as NS
    rows = [{"class": "NPC", "offset": o, "size": "0x10", "builder": "0x1", "table": None}
            for o in ("0x2ce8", "0x2d08", "0x2d10", "0x2d18")]
    view = NS(name="m_pUnk2CE8", offset=0x2CE8, type="ptr", source="pointees", evidence="Lua NPC:GetFAStage.")
    mine = NS(name="m_pUnk2D08", offset=0x2D08, type="ptr", source="fills", evidence="Its own.")
    flag = NS(name="m_nFlags", offset=0x2D10, type="u32", source="", evidence="")
    over = {0x2CE8: [view], 0x2D08: [mine], 0x2D10: [flag], 0x2D18: []}
    refused = annotate({"steam-1.21": rows}, "steam-1.21", lambda c, o: over[o])
    assert view.evidence == "Lua NPC:GetFAStage. NPC's constructor stores in it a new 0x10-byte object (built by " \
                            "Steam 0x1); what is stored there after that is not read."
    assert mine.evidence == "Its own."
    assert refused == ["NPC +0x2D10: its constructor fills it, but m_nFlags is declared there",
                       "NPC +0x2D18: its constructor fills it, but no pointer is declared there"]
    members = {"NPC": [mine, NS(cls="NPC", offset=0x2D20, source="", evidence="")]}
    mine.cls = "NPC"
    with_leads(members, {"NPC": {0x2D08: {"bindings": {"NPC:IsFleeing", "NPC:ForceFlee"}, "kinds": {"ptr", "r:i64"}},
                                 0x2D20: {"bindings": {"NPC:TalkClear"}, "kinds": {"r:i64"}}}}, ", ".join)
    assert mine.evidence == "Its own. Lua NPC:ForceFlee, NPC:IsFleeing reach it (ptr/r:i64)."
    assert members["NPC"][1].evidence == ""                      # another rule's member: its own evidence


def test_the_builds_compare_the_filled_members():
    """sdkgen compare holds the filled members to agree, by size and table, not by address."""
    from sdkgen.arguments import compare_arguments

    def cat(size, at):
        return {"arguments": {"bindings": [], "globals": [], "members": {"rows": [], "globals": [], "built_in_place": [],
                "filled": [{"class": "NPC", "offset": "0x2ce8", "size": size, "builder": at, "table": None,
                            "slots": None, "rtti": None}]}}}
    assert compare_arguments(cat("0xff8", "0x1"), cat("0xff8", "0x2"))["members_agree"]
    assert not compare_arguments(cat("0xff8", "0x1"), cat("0xff0", "0x1"))["members_agree"]


def test_the_headers_declare_the_filled_members():
    """NPC's header declares the members its constructor fills that no other rule declares as
    m_pUnk<offset> pointers, each saying what the constructor stores there on both builds, Steam
    first, and keeping the Lua methods that reach it; those views hang from (m_pUnk2CE8, and since
    2026-12-19 m_pUnk2CF0: SetPerceptionOverride's method stores its argument at its +0xA8) say so
    too. CinemaPlayer's +0x170 is declared the same way."""
    def header(n):
        with open(os.path.join(ROOT, "include", "sow", "classes", f"{n}.hpp"), encoding="utf-8") as f:
            return f.read()
    text = header("NPC")
    for off in (0x2C70, 0x2C78, 0x2CD8, 0x2CE0, 0x2CF8, 0x2D00, 0x2D08, 0x2D10, 0x2D18, 0x2D20, 0x2D28, 0x2D30):
        assert f"void* m_pUnk{off:04X};" in text, hex(off)
    assert "static_assert(offsetof(NPC, m_pUnk2C78) == 0x2C78" in text
    assert "NPC's constructor stores in it a new 0x188-byte object (built by Steam 0x455448, Gog " in text
    assert "NPC's constructor stores in it a new 0x530-byte object with a table (built by Steam 0x4e5e50, Gog " in text
    d08 = text[text.index("void* m_pUnk2D08;"):].split("\n", 2)[1]
    assert "Lua NPC:ApplyMoraleModifier" in d08 and "reach it (" in d08
    view = text[text.index("Unk2CE8View* m_pUnk2CE8;"):].split("\n", 2)[1]
    assert "NPC's constructor stores in it a new 0xff8-byte object (built by Steam 0x45f354, Gog " in view
    view = text[text.index("Unk2CF0View* m_pUnk2CF0;"):].split("\n", 2)[1]
    assert "NPC's constructor stores in it a new 0x1c8-byte object (built by Steam " in view
    assert "void* m_pUnk0170;" in header("CinemaPlayer")


# -- the committed data ------------------------------------------------------------------------
def _filled(build):
    with open(os.path.join(ROOT, "data", build, "arguments.json"), encoding="utf-8") as f:
        return json.load(f)["members"]


def test_the_data_fills():
    """arguments.json's filled members, measured 2026-12-18: 32 on both builds, alike, none refused,
    in 14 classes, 11 of the objects with a table (none named by RTTI); NPC's constructor fills 14
    (+0x2C70 to +0x2D30), +0x2CE8 with the 0xFF8 bytes 0x45F354 builds on Steam; CinemaPlayer's
    constructor (0x19CD998, which stores its table through rcx kept across its base's constructor)
    fills its +0x170."""
    steam, gog = _filled("steam-1.21"), _filled("gog-1.21")
    for got in (steam, gog):
        assert (len(got["filled"]), got["filled_refused"]) == (32, [])
        assert len({r["class"] for r in got["filled"]}) == 14
        npc = [r["offset"] for r in got["filled"] if r["class"] == "NPC"]
        assert (len(npc), npc[0], npc[-1]) == (14, "0x2c70", "0x2d30")
        assert [r["offset"] for r in got["filled"] if r["class"] == "CinemaPlayer"] == ["0x170"]
    assert neutral(steam["filled"]) == neutral(gog["filled"])
    (row,) = [r for r in steam["filled"] if (r["class"], r["offset"]) == ("NPC", "0x2ce8")]
    assert (row["filler"], row["builder"], row["size"], row["table"]) == ("0x49cb20", "0x45f354", "0xff8", None)
    assert collections.Counter(r["table"] is not None for r in steam["filled"]) == {False: 21, True: 11}
    assert not any(r["rtti"] for r in steam["filled"])


# -- against the Steam exe ---------------------------------------------------------------------
def test_the_fills_of_the_steam_exe(steam_flow):
    """Read from the exe as the generator reads them: NPC's constructor 0x49B858 fills 14 members,
    each through a function it hands the member's address (0x49CB20 stores at +0x2CE8 the 0xFF8
    bytes 0x45F354 builds), +0x2CD8's object with a table at its start; CinemaPlayer's 0x19CD998
    fills +0x170 with 0x258 bytes 0x1D297EC builds."""
    from sdkgen.arguments import classdef_tables
    from sdkgen.census import Census
    from sdkgen.methods import Methods
    with open(os.path.join(ROOT, "data", "steam-1.21", "classes.json"), encoding="utf-8") as f:
        classes = json.load(f)["classes"]
    af = steam_flow.af
    cd = classdef_tables(classes)
    census = Census(af.r.pe, cd)
    meth = Methods(af.r, af.fg, af.go, census.tables, census.slot_count)
    by_name = {c["name"]: c for c in classes}
    rows, refused = read_fills(constructors(by_name), meth.calls,
                               lambda g: fill_of(meth.insns(g), lambda s: af.go.values_before(g, s), g),
                               by_name, base_of_classes(by_name))
    got = fills_json(rows, af.go.table_of, lambda t: None)
    assert (len(got), refused) == (32, [])
    assert [(r["offset"], r["filler"], r["builder"], r["size"], r["table"] is not None) for r in got
            if r["class"] in ("NPC", "CinemaPlayer")] == [
        ("0x170", "0x1785f08", "0x1d297ec", "0x258", False), ("0x2c70", "0x70b440", "0x70b478", "0x80", False),
        ("0x2c78", "0x455410", "0x455448", "0x188", False), ("0x2cd8", "0x4e5e18", "0x4e5e50", "0x530", True),
        ("0x2ce0", "0x49cb48", "0x49cb70", "0x218", False), ("0x2ce8", "0x49cb20", "0x45f354", "0xff8", False),
        ("0x2cf0", "0x49b820", "0x49add8", "0x1c8", False), ("0x2cf8", "0x49c4f8", "0x49c530", "0x4a0", False),
        ("0x2d00", "0x49c498", "0x49c4d0", "0x38", False), ("0x2d08", "0x49c3f0", "0x49c428", "0xa8", False),
        ("0x2d10", "0x49c38c", "0x49c3c4", "0x38", False), ("0x2d18", "0x49c28c", "0x49c2c4", "0x738", False),
        ("0x2d20", "0x49c254", "0x460550", "0xc0", False), ("0x2d28", "0x49c1a0", "0x49c1d8", "0x100", False),
        ("0x2d30", "0x49c07c", "0x49c0b4", "0xf8", False)]
    assert all(r["constructor"] == "0x49b858" for r in got if r["class"] == "NPC")
