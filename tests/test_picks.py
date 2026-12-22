# SPDX-License-Identifier: MIT
"""What small functions pick from the object they are handed (sdkgen/picks.py, roadmap 3.16 step 2), on hand-assembled ones,
each run on a made-up object. The game's own are read in tests/test_saved.py."""

import pytest

from sdkgen.picks import Pick, Picks
from test_startup import CONST, DATA, RET, go, image, number

BIT_N = ["488B4110", "480FA3D0", "0F92C0", RET]                       # mov rax, [rcx + 0x10]; bt rax, rdx; setb al


def ask(*body, k=0, put=False, **more):
    pe, sym = image({"asked": list(body), **more}, const=b"Slim\0\0\0\0Buff\0\0\0\0Stocky\0\0")
    return Picks(pe)(sym["asked"], k, put)


# -- one place -----------------------------------------------------------------------------------
def test_a_place_s_value():
    """In rax as wide as it is read, or in xmm0; through a call too."""
    assert ask("488B4108", RET) == Pick(8, 8) and ask("8A4109", RET) == Pick(9, 1) and ask("0FB7410A", RET) == Pick(10, 2)
    assert ask("F30F104104", RET) == Pick(4, 4, None, "single")
    assert ask("4883C108", ("E8", "reads"), RET, reads=["488B4120", RET]) == Pick(0x28, 8)


def test_a_place_the_number_chooses():
    """The third of its pointers: for a number that is not known, none."""
    nth = "488B44D128", RET                                             # mov rax, [rcx + rdx*8 + 0x28]
    assert ask(*nth, k=3) == Pick(0x40, 8) and ask(*nth, k=None) is None
    assert ask("488B4128", RET, k=None) == Pick(0x28, 8), "one that does not ask for it needs none"


def test_a_place_s_truth():
    """`x != 0`, not `x == 0`, nor `x != 5`."""
    assert ask("80790900", "0F95C0", RET) == Pick(9, 1, None, "truth")
    assert ask("80790900", "0F94C0", RET) is None and ask("80790905", "0F95C0", RET) is None


def test_a_function_that_picks_no_place():
    """What follows a pointer, adds two places, writes the object, returns a constant, or never ends."""
    for body in (["488B4108", "488B00", RET], ["8B4108", "03410C", RET], ["8B4108", "FF4108", RET], ["B801000000", RET], ["EBFE"],
                 ["8B4108", "FFC0", RET]):
        assert ask(*body) is None, body


# -- one bit ---------------------------------------------------------------------------------------
def test_a_bit():
    """The one the number says, or one fixed by a mask; its opposite is none, nor are two."""
    assert ask(*BIT_N, k=2) == Pick(0x10, 8, 2, "bit") and ask(*BIT_N, k=36) == Pick(0x10, 8, 36, "bit")
    assert ask("8A4109", "C0E803", "2401", RET) == Pick(9, 1, 3, "bit")
    assert ask("8A4109", "C0E803", "F6D0", "2401", RET) is None, "not al"
    assert ask("F6410903", "0F95C0", RET) is None, "either of two bits"
    assert ask("8079097E", "0F97C0", RET) is None, "x > 0x7E: bit 7, or every other"
    assert ask(*BIT_N, k=None) is None


SET_N = ["4C8B4910", "4584C0", "7406", "490FABD1", "EB04", "490FB3D1", "4C894910", RET]      # bts or btr r9, rdx, by r8b


def test_a_bit_that_is_put():
    """The setter's: on by 1, off by 0, and nothing else."""
    assert ask(*SET_N, k=5, put=True) == Pick(0x10, 8, 5, "bit") and ask(*SET_N, k=41, put=True) == Pick(0x10, 8, 41, "bit")
    assert ask("4C8B4910", "490FABD1", "4C894910", RET, k=5, put=True) is None, "it never clears it"
    assert ask("4C8B4910", "4584C0", "7404", "490FABD1", "4C894910", RET, k=5, put=True) is None, "nor does this, handed 0"
    assert ask("FF4120", *SET_N, k=5, put=True) is None, "it counts too"
    assert ask("4183F001", *SET_N, k=5, put=True) is None, "it sets the opposite"
    assert ask("44884120", RET, k=5, put=True) is None, "a whole byte"
    assert ask("4C8B4910", "490FBBD1", "4C894910", RET, k=5, put=True) is None, "it turns it, whatever it is handed"
    assert ask("4584C0", "7405", "80490903", RET, "806109FC", RET, k=0, put=True) is None, "two bits at once"
    assert ask("4584C0", "7405", "80490902", RET, "806109FD", RET, k=0, put=True) == Pick(9, 1, 1, "bit")


# -- a number's name ---------------------------------------------------------------------------------


def named(enums, *body):
    pe, sym = image({"asked": list(body)}, const=b"Slim\0\0\0\0Buff\0\0\0\0Stocky\0\0")
    return Picks(pe, enums).enum(sym["asked"])


BODY = {"name": "EBody", "values": [["Slim", 0], ["Buff", 1], ["Stocky", 2]]}
OF_BODY = ["83F902", "770C", "4863C1", ("488D15", CONST), "488D04C2", RET, "33C0", RET]     # n > 2 ? null : texts + 8 * n


def test_an_enum_s_names():
    """Every value's name, and one enum only: fewer than three values say too little."""
    assert named([BODY], *OF_BODY) == "EBody"
    assert named([BODY, {**BODY, "name": "ESize"}], *OF_BODY) is None, "two enums of the same names"
    for values in ([["Slim", 0], ["Buff", 1]], [["Slim", 0], ["Buff", 1], ["Giant", 2]], [*BODY["values"], ["Troll", 3]]):
        assert named([{"name": "EBody", "values": values}], *OF_BODY) is None


# -- the emulator's part ----------------------------------------------------------------------------------
@pytest.mark.parametrize("op, was, now, carry", [("AB", 0b100, 0b101, 0), ("AB", 1, 1, 1), ("B3", 0b101, 0b100, 1), ("B3", 4, 4, 0),
                                                 ("BB", 0b101, 0b100, 1), ("BB", 0b100, 0b101, 0)])
def test_a_bit_set_cleared_or_turned(op, was, now, carry):
    """bts, btr, btc eax, ecx: bit 32 of 32 is bit 0, and the carry says what it was."""
    p = go({"main": ["B820000000", "8BC8", f"B8{was:02X}000000", f"0F{op}C8", "0F92C2", ("8905", DATA), "0FB6D2", ("8915", DATA + 8), RET]})
    assert (number(p, DATA), number(p, DATA + 8)) == (now, carry)
