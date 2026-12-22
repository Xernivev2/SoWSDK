# SPDX-License-Identifier: MIT
"""What the functions the exe imports are, and the parameters of those its virtual functions call.

An import's code is not in the exe, so nothing here can read what it does with its arguments. Its name
is: until Windows loads the exe, an import slot holds the address of the import's name (after a 2-byte
hint), and a call names its slot. Read so, the slots of both builds agree; the Steam exe's import
directory does not list them, since its copy protection moved the directory.

PREMISE. A documented function has the parameters its documentation gives (Microsoft's, for Windows and
the C and C++ runtimes): `PROTOTYPES`, one letter per parameter, `i` for an integer or a pointer, `f` for
a float. The exes hold the table to account: a caller sets every parameter, so a position whose registers
both still hold what an earlier call left there is none of the callee's
(tests/test_imports.py finds none the table names, at every call site of both exes).
"""

from __future__ import annotations

from typing import FrozenSet, NamedTuple, Optional

from capstone.x86 import X86_OP_MEM, X86_REG_RIP

INT = ("rcx", "rdx", "r8", "r9")
FLOAT = ("xmm0", "xmm1", "xmm2", "xmm3")

# those a virtual function of the ClassDef classes calls where one of its own parameters may still lie in
# a register (measured on both builds, 2026-12-21)
PROTOTYPES = {
    # Windows
    "EnterCriticalSection": "i", "LeaveCriticalSection": "i",
    "InitializeCriticalSectionAndSpinCount": "ii", "InitializeCriticalSectionEx": "iii",
    "SetEvent": "i", "ResetEvent": "i", "WaitForSingleObject": "ii", "Sleep": "i", "SleepEx": "ii",
    "QueryPerformanceCounter": "i", "GetCurrentThreadId": "", "GetLogicalProcessorInformation": "ii",
    "IsProcessorFeaturePresent": "i", "RtlCaptureContext": "i", "VirtualAlloc": "iiii", "VirtualQuery": "iii",
    # the C runtime
    "strncpy_s": "iiii", "strncat_s": "iiii", "_stricmp": "ii", "memset": "iii", "memcpy": "iii",
    "__stdio_common_vsnprintf_s": "iiiiiii", "__stdio_common_vsnwprintf_s": "iiiiiii",
    "sinf": "f", "cosf": "f", "tanf": "f", "acosf": "f", "floorf": "f", "ceilf": "f", "atan2f": "ff", "powf": "ff",
    "rand": "", "_crt_atexit": "i", "_register_onexit_function": "ii",
    # the C++ runtime: std::_Xout_of_range(const char*)
    "?_Xout_of_range@std@@YAXPEBD@Z": "i",
}


class Import(NamedTuple):
    """A documented import: its name, the registers its parameters are in, and whether it has more than
    four (the rest on the stack)."""
    name: str
    regs: FrozenSet[str]
    stack: bool


def name_of(pe, slot: Optional[int]) -> Optional[str]:
    """The function an import slot will hold once the exe is loaded, or None for any other place."""
    v = pe.u64(slot) if slot is not None else None
    name = pe.cstr(v + 2, 256) if v else None
    return name if name and name.isprintable() and " " not in name else None


def slot_of(insn, at: int) -> Optional[int]:
    """The place a call or jump at `at` reads its target from, where that is `[rip + disp]`."""
    op = insn.operands[0] if insn.operands else None
    if op is None or op.type != X86_OP_MEM or op.mem.base != X86_REG_RIP or op.mem.index:
        return None
    return at + insn.size + op.mem.disp


def documented(pe, insn, at: int) -> Optional[Import]:
    """The import a call or jump at `at` goes to, if PROTOTYPES has it."""
    name = name_of(pe, slot_of(insn, at))
    kinds = PROTOTYPES.get(name)
    if kinds is None:
        return None
    return Import(name, frozenset((INT if k == "i" else FLOAT)[n] for n, k in enumerate(kinds[:4])), len(kinds) > 4)
