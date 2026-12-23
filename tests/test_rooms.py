# SPDX-License-Identifier: MIT
"""How many bytes a text in an object has (sdkgen/rooms.py, roadmap 3.17): made-up functions that hand its address on to the C runtime's
copying functions; what the exes' functions show is held in tests/test_savedwork.py."""

import struct

import pytest

from sdkgen.rooms import THERE, Rooms
from test_setnames import made
from test_startup import CONST, RET

NAMES = "strncpy_s", "strncat_s", "memcpy"
TEXTS = b"".join(b"\0\0" + n.encode().ljust(14, b"\0") for n in NAMES)          # a hint and a name each
SLOTS = {n: CONST + len(TEXTS) + 8 * i for i, n in enumerate(NAMES)}
IMPORTS = TEXTS + b"".join(struct.pack("<Q", CONST + 16 * i) for i in range(len(NAMES)))


def through(n, op="FF15"):
    return op, SLOTS[n]                                     # call, or jump, through an import's slot


# as the exe's Copy(to, from, room): the room is kept in ebx, and nothing is copied into none
COPY = ["53", "4883EC20", "418BD8", "85DB", "740B", "4C8BC2", "8BD3", through("strncpy_s"), "4883C420", "5B", RET]
# and its text class's Assign(to, from): an empty text where it is handed none
ASSIGN = ["4883EC28", "4885D2", "740D", "41B820000000", ("E8", "copy"), "EB03", "C60100", "4883C428", RET]


def room(code, *handed, **more):
    reader, sym = made({"main": code, "copy": COPY, "other": [RET], **more}, const=IMPORTS)
    return Rooms(reader.pe)(sym["main"], (*handed, None, None, None, None)[:4])


def test_a_function_that_hands_the_room_on():
    """The text's place in the first parameter, the room in the third, as they come."""
    assert room(COPY, THERE, None, 0x20) == 0x20 and room(COPY, THERE, None, 0x30) == 0x30
    assert room(COPY, THERE) is room(COPY, None, THERE, 0x20) is room(COPY, None, None, 0x20) is room(COPY, THERE, None, 0) is None


def test_a_text_class():
    """It has its room of its own, on the one way that copies."""
    assert room(ASSIGN, THERE) == 0x20 and room(ASSIGN, None, THERE) is None


@pytest.mark.parametrize("code, shows", [
    (["BA20000000", through("strncpy_s", "FF25")], 0x20), (["BA20000000", through("strncat_s", "FF25")], 0x20),
    (["BA20000000", through("memcpy", "FF25")], None),                                                  # how much is copied is no room
    (["41B820000000", ("E9", "copy")], 0x20), (["41B820000000", ("E9", "main")], None),
    (["4883EC28", "BA20000000", "85C0", "7405", "BA10000000", through("strncpy_s"), "4883C428", RET], None),    # one room or another
    (["4883EC28", "BA20000000", "85C0", "7405", "BB10000000", through("strncpy_s"), "4883C428", RET], 0x20),
    (["4883EC28", "BA20000000", "85C0", "740C", "BA10000000", "33C0", "4883C428", RET, through("strncpy_s"), RET], 0x20),     # it left before
    (["4883EC28", "BA20000000", "85C0", "740B", through("strncpy_s"), "4883C428", RET, "BA10000000", through("strncpy_s"), RET], None),
    (["4883EC28", ("E8", "other"), "BA20000000", through("strncpy_s"), "4883C428", RET], None),         # rcx is gone after a call
    (["53", "4883EC20", "488BD9", ("E8", "other"), "488BCB", "BA20000000", through("strncpy_s"), "4883C420", "5B", RET], 0x20),
    (["8BC9", "BA20000000", through("strncpy_s", "FF25")], None), (["33C9", "BA20000000", through("strncpy_s", "FF25")], None),
    (["BA20000000", "3BD1", through("strncpy_s", "FF25")], 0x20),
    (["BA20000000", "FFC0", "75F7", through("strncpy_s", "FF25")], None),                               # it goes back
    (["BA20000000", *["90"] * 0x80, through("strncpy_s", "FF25")], None),
])
def test_what_shows_a_room(code, shows):
    assert room(code, THERE) == shows
