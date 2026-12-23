# SPDX-License-Identifier: MIT
"""Arrays in place, by the functions that index them and those that build them (sdkgen/inplace.py, roadmap 3.16), on hand-assembled
ones. What the game's own say of its objects is held in tests/test_savedwork.py."""

from sdkgen.inplace import Builders, Indexer, Indexers
from test_startup import RET, image

STOP = ["7302", "EB0B", "C704250000000000000000"]                       # jae +2; jmp over; mov dword ptr [0], 0


def index(*body, **more):
    pe, sym = image({"nth": list(body), **more})
    return Indexers(pe)(sym["nth"])


def test_a_function_that_indexes_an_array():
    """It stops the game for an index past the last, or returns null; the array may begin past the address it is handed."""
    assert index("4883FA07", *STOP, "488D0492", "48C1E004", "4803C1", RET) == Indexer(0, 7, 0x50)
    assert index("4883FA07", *STOP, "488D0492", "48C1E004", "488D440810", RET) == Indexer(0x10, 7, 0x50)
    assert index("4883FA03", "7305", "488D04D1", RET, "33C0", RET) == Indexer(0, 3, 8)


def test_a_function_that_indexes_none():
    """One that refuses no index, whose steps differ, that knows one element only, that goes backward, or that calls."""
    assert index("4883FA03", "488D04D1", RET) is None
    assert index("4883FA04", *STOP, "480FAFD2", "488D0411", RET) is None, "0, 1, 4, 9"
    assert index("4883FA01", *STOP, "488D04D1", RET) is None
    assert index("4883FA04", *STOP, "48F7DA", "488D04D1", RET) is None
    assert index("4883FA04", *STOP, "488D04D1", ("E8", "other"), RET, other=[RET]) is None


ENTER = ["53", "56", "57", "55", "4883EC28", "488BD9", "488BF2", "498BF8", "498BE9"]             # rbx = the array, rsi = a size, rdi = how many
LEAVE = ["4883C428", "5D", "5F", "5E", "5B", RET]
EACH = ["488BCB", "FFD5", "4803DE", "48FFCF", "75F3"]                   # do { rbp(rbx); rbx += rsi; } while (--rdi)


def builds(*body):
    pe, sym = image({"build": list(body)})
    return Builders(pe)(sym["build"])


def test_a_function_that_builds_an_array():
    """It calls what it is handed with every element, in either order."""
    last = ["488BC6", "480FAFC7", "4803D8"]                             # from the end: rbx += rsi * rdi
    back = ["482BDE", "488BCB", "FFD5", "48FFCF", "75F3"]
    assert builds(*ENTER, *EACH, *LEAVE) and builds(*ENTER, *last, *back, *LEAVE)
    assert not builds(*ENTER, "48FFCF", *EACH, *LEAVE), "all but the last"
    assert not builds(*ENTER, "BE10000000", *EACH, *LEAVE), "a step of its own"
    assert not builds(*ENTER, *LEAVE)
