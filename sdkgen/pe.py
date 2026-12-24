# SPDX-License-Identifier: MIT
"""Minimal read-only PE32+ reader: sections, RVA reads, executability.

Executability comes from each section's characteristics, never from its name.
The Steam exe keeps its code in sections named `.arch` and `.bss a`, and its
`.text` is a 20-byte decoy, so a name-based test reads the wrong bytes.

Pointers stored in the file are absolute addresses against the header's
preferred ImageBase (the loader relocates them at run time when a build moves),
so `va_to_rva` always uses the header's base.
"""

from __future__ import annotations

import bisect
import struct
from dataclasses import dataclass
from typing import List, Optional

IMAGE_SCN_MEM_EXECUTE = 0x20000000
IMAGE_SCN_MEM_WRITE = 0x80000000


@dataclass(frozen=True)
class Section:
    name: str
    rva: int
    vsize: int
    raw_ptr: int
    raw_size: int
    flags: int

    @property
    def executable(self) -> bool:
        return bool(self.flags & IMAGE_SCN_MEM_EXECUTE)

    @property
    def writable(self) -> bool:
        return bool(self.flags & IMAGE_SCN_MEM_WRITE)

    @property
    def end(self) -> int:
        return self.rva + max(self.vsize, self.raw_size)


class PEImage:
    """An x64 PE file mapped by section, read like a loaded image."""

    def __init__(self, path: str):
        self.path = path
        with open(path, "rb") as f:
            self.data = f.read()
        d = self.data
        if d[:2] != b"MZ":
            raise ValueError(f"not a PE file: {path}")
        pe = struct.unpack_from("<I", d, 0x3C)[0]
        if d[pe:pe + 4] != b"PE\0\0":
            raise ValueError(f"bad PE signature: {path}")
        machine, nsec, timestamp = struct.unpack_from("<HHI", d, pe + 4)
        if machine != 0x8664:
            raise ValueError(f"not an x64 image (machine {machine:#x}): {path}")
        opt_size = struct.unpack_from("<H", d, pe + 20)[0]
        opt = pe + 24
        if struct.unpack_from("<H", d, opt)[0] != 0x20B:
            raise ValueError(f"not a PE32+ optional header: {path}")
        self.timestamp = timestamp
        self.image_base = struct.unpack_from("<Q", d, opt + 24)[0]
        self.size_of_image = struct.unpack_from("<I", d, opt + 56)[0]
        self.dll_characteristics = struct.unpack_from("<H", d, opt + 70)[0]

        self.sections: List[Section] = []
        first = opt + opt_size
        for i in range(nsec):
            o = first + 40 * i
            name = d[o:o + 8].split(b"\0")[0].decode("latin-1")
            vsize, va, rsize, rptr = struct.unpack_from("<IIII", d, o + 8)
            flags = struct.unpack_from("<I", d, o + 36)[0]
            self.sections.append(Section(name, va, vsize, rptr, rsize, flags))
        self.sections.sort(key=lambda s: s.rva)
        self._starts = [s.rva for s in self.sections]
        # data directory 3 = exception table (.pdata): RUNTIME_FUNCTION entries
        exc_rva, exc_size = struct.unpack_from("<II", d, opt + 112 + 3 * 8)
        self._exc = (exc_rva, exc_size)
        self._tls = struct.unpack_from("<I", d, opt + 112 + 9 * 8)[0]          # data directory 9
        self._fn_begin: List[int] = []
        self._fn_end: List[int] = []
        self._fn_unwind: List[int] = []

    # -- section lookup -------------------------------------------------
    def section_of(self, rva: int) -> Optional[Section]:
        i = bisect.bisect_right(self._starts, rva) - 1
        if i < 0:
            return None
        s = self.sections[i]
        return s if s.rva <= rva < s.end else None

    def is_exec(self, rva: Optional[int]) -> bool:
        if rva is None:
            return False
        s = self.section_of(rva)
        return bool(s and s.executable)

    def section_raw(self, s: Section) -> bytes:
        """The section's bytes as stored in the file (no virtual tail)."""
        return self.data[s.raw_ptr:s.raw_ptr + s.raw_size]

    # -- reads ----------------------------------------------------------
    def read(self, rva: int, n: int) -> bytes:
        """`n` bytes at `rva`, zero-filled past a section's raw data.

        Returns fewer bytes (possibly none) when the range leaves mapped
        sections, the same way a read of unmapped memory fails.
        """
        out = bytearray()
        while n > 0:
            s = self.section_of(rva)
            if s is None:
                break
            take = min(n, s.end - rva)
            off = rva - s.rva
            raw_take = max(0, min(take, s.raw_size - off))
            if raw_take:
                p = s.raw_ptr + off
                out += self.data[p:p + raw_take]
            out += bytes(take - raw_take)
            rva += take
            n -= take
        return bytes(out)

    def u32(self, rva: int) -> Optional[int]:
        b = self.read(rva, 4)
        return struct.unpack("<I", b)[0] if len(b) == 4 else None

    def u64(self, rva: int) -> Optional[int]:
        b = self.read(rva, 8)
        return struct.unpack("<Q", b)[0] if len(b) == 8 else None

    def cstr(self, rva: int, cap: int = 128) -> Optional[str]:
        raw = self.read(rva, cap)
        if not raw:
            return None
        raw = raw.split(b"\0")[0]
        if not raw or len(raw) >= cap:
            return None
        try:
            return raw.decode("ascii")
        except UnicodeDecodeError:
            return None

    def tls_template(self) -> bytes:
        """The bytes each thread's storage starts from (the TLS directory's raw data)."""
        first, last = (self.ptr_rva(self._tls), self.ptr_rva(self._tls + 8)) if self._tls else (None, None)
        return self.read(first, last - first) if first and last and last > first else b""

    def tls_index(self) -> Optional[int]:
        """Where the loader writes the exe's TLS index (the TLS directory's address of it)."""
        return self.ptr_rva(self._tls + 16) if self._tls else None

    # -- functions (.pdata) ----------------------------------------------
    def _load_functions(self) -> None:
        if self._fn_begin or not self._exc[0]:
            return
        raw = self.read(self._exc[0], self._exc[1])
        rows = []
        for i in range(0, len(raw) - 11, 12):
            b, e, u = struct.unpack_from("<III", raw, i)
            if b and e > b:
                rows.append((b, e, u))
        rows.sort()
        self._fn_begin = [r[0] for r in rows]
        self._fn_end = [r[1] for r in rows]
        self._fn_unwind = [r[2] for r in rows]

    def function_count(self) -> int:
        self._load_functions()
        return len(self._fn_begin)

    def function_entries(self) -> List[int]:
        self._load_functions()
        return list(self._fn_begin)

    def function_of(self, rva: int) -> Optional[tuple]:
        """(begin, end) of the function holding `rva`, following chained unwind
        info back to the primary entry. None for a leaf with no entry."""
        row = self._row_of(rva)
        return row[:2] if row is not None else None

    def has_handler(self, rva: int) -> bool:
        """Whether the function holding `rva` has a handler the unwinder calls (UNW_FLAG_EHANDLER, UNW_FLAG_UHANDLER): for C++ exceptions it
        runs cleanup code that lies in functions of its own and reads this one's frame."""
        row = self._row_of(rva)
        hdr = self.read(row[2] & ~1, 1) if row is not None else b""
        return bool(hdr) and bool((hdr[0] >> 3) & 0x3)

    def _row_of(self, rva: int) -> Optional[tuple]:
        """function_of's, and the primary entry's unwind info."""
        self._load_functions()
        i = bisect.bisect_right(self._fn_begin, rva) - 1
        if i < 0 or rva >= self._fn_end[i]:
            return None
        begin, end, unwind = self._fn_begin[i], self._fn_end[i], self._fn_unwind[i]
        for _ in range(16):
            hdr = self.read(unwind & ~1, 4)
            if len(hdr) < 4 or not (hdr[0] >> 3) & 0x4:      # UNW_FLAG_CHAININFO
                break
            n_codes = hdr[2]
            chain = (unwind & ~1) + 4 + 2 * (n_codes + (n_codes & 1))
            row = self.read(chain, 12)
            if len(row) < 12:
                break
            begin, _end, unwind = struct.unpack("<III", row)
        return begin, end, unwind

    # -- address conversion ---------------------------------------------
    def va_to_rva(self, va: Optional[int]) -> Optional[int]:
        if va and self.image_base <= va < self.image_base + self.size_of_image:
            return va - self.image_base
        return None

    def ptr_rva(self, rva: int) -> Optional[int]:
        """The RVA a stored absolute pointer at `rva` points to, if inside the image."""
        return self.va_to_rva(self.u64(rva))
