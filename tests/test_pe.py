# SPDX-License-Identifier: MIT
"""The function table of an exe (sdkgen/pe.py) on a made-up one: rows of .pdata and the unwind info each leads to."""

import struct

from sdkgen.pe import PEImage

INFO = {0x5000: 0x01, 0x5010: 0x09, 0x5020: 0x11, 0x5030: 0x19}         # an unwind info's place: its version, and its flags << 3: none, E, U, both


def _image(rows, chained=()):
    """rows: (begin, end, unwind info); chained: {a place: (how many codes, the row it goes on with)}."""
    pe = PEImage.__new__(PEImage)
    pe._fn_begin, pe._fn_end, pe._fn_unwind = (list(x) for x in zip(*sorted(rows)))
    mem = {at: bytes([first, 4, 0, 0]) for at, first in INFO.items()}
    for at, (n, row) in dict(chained).items():
        mem[at] = bytes([0x21, 4, n, 0]) + bytes(2 * (n + n % 2)) + struct.pack(f"<{len(row)}I", *row)
    pe.read = lambda rva, n: next((b[rva - at:rva - at + n] for at, b in mem.items() if at <= rva < at + len(b)), b"")
    return pe


def test_which_functions_have_a_handler():
    """The flags of the unwind info of the row that holds an address, the primary one's where the row is a part's."""
    primary = (0x1000, 0x1100, 0x5010)
    pe = _image([primary, (0x1100, 0x1200, 0x5000), (0x1200, 0x1300, 0x5020), (0x1300, 0x1400, 0x5030), (0x2000, 0x2100, 0x6000), (0x2100, 0x2200, 0x6100),
                 (0x2200, 0x2300, 0x7000), (0x2300, 0x2400, 0x6200)],
                {0x6000: (3, primary), 0x6100: (2, (0x1100, 0x1200, 0x5000)), 0x6200: (0, ())})
    assert [pe.has_handler(at) for at in (0x1000, 0x10FF, 0x1100, 0x1250, 0x1300)] == [True, True, False, True, True]
    assert pe.has_handler(0x2000) and not pe.has_handler(0x2100), "a part of the first, a part of the second"
    assert not pe.has_handler(0x2200) and not pe.has_handler(0x1400) and not pe.has_handler(0x800), "no info there; no row's"
    assert not pe.has_handler(0x2300), "a part of no one knows what"
    assert pe.function_of(0x2050) == (0x1000, 0x2100) and pe.function_of(0x1150) == (0x1100, 0x1200) and pe.function_of(0x1400) is None
