# SPDX-License-Identifier: MIT
"""Compile check of the generated headers with MSVC (front end only, /Zs).

/Zs runs the full front end, so every static_assert is evaluated: a header
whose layout disagrees with the exe fails here. The compiler environment
comes from the newest Visual Studio install (vswhere), through a temporary
batch file so no path is ever quoted on a command line.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from typing import Optional, Tuple

FLAGS = ["/nologo", "/std:c++20", "/permissive-", "/W4", "/WX", "/Zs", "/EHsc"]


def find_vcvars() -> Optional[str]:
    vswhere = os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                           "Microsoft Visual Studio", "Installer", "vswhere.exe")
    if not os.path.isfile(vswhere):
        return None
    try:
        out = subprocess.run([vswhere, "-latest", "-products", "*",
                              "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                              "-property", "installationPath"],
                             capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    if not out:
        return None
    bat = os.path.join(out.splitlines()[0], "VC", "Auxiliary", "Build", "vcvars64.bat")
    return bat if os.path.isfile(bat) else None


def compile_check(include_dir: str, source: str) -> Tuple[bool, str]:
    """Compile `source` (C++ text) with include_dir on the include path."""
    vcvars = find_vcvars()
    if vcvars is None:
        return False, "no MSVC install found (vswhere / vcvars64.bat)"
    with tempfile.TemporaryDirectory(prefix="sdkgen_") as tmp:
        src = os.path.join(tmp, "check.cpp")
        with open(src, "w", encoding="utf-8") as f:
            f.write(source)
        bat = os.path.join(tmp, "run.bat")
        with open(bat, "w", encoding="utf-8") as f:
            f.write("@echo off\r\n")
            f.write(f'call "{vcvars}" >nul\r\n')
            f.write("cl " + " ".join(FLAGS) + f' /I "{os.path.abspath(include_dir)}" "{src}"\r\n')
        proc = subprocess.run(["cmd", "/c", bat], capture_output=True, text=True, timeout=900)
        output = (proc.stdout + proc.stderr).strip()
        return proc.returncode == 0, output


def compile_asm(include_dir: str, source: str) -> Tuple[bool, str]:
    """Compile `source` for real (/O2) and return the assembly listing.

    Used to prove a declared virtual reads the table entry the engine uses:
    the listing shows the byte offset of every call through the table.
    """
    vcvars = find_vcvars()
    if vcvars is None:
        return False, "no MSVC install found (vswhere / vcvars64.bat)"
    with tempfile.TemporaryDirectory(prefix="sdkgen_") as tmp:
        src = os.path.join(tmp, "probe.cpp")
        asm = os.path.join(tmp, "probe.asm")
        obj = os.path.join(tmp, "probe.obj")
        with open(src, "w", encoding="utf-8") as f:
            f.write(source)
        bat = os.path.join(tmp, "run.bat")
        flags = ["/nologo", "/std:c++20", "/permissive-", "/O2", "/c", "/EHsc"]
        with open(bat, "w", encoding="utf-8") as f:
            f.write("@echo off\r\n")
            f.write(f'call "{vcvars}" >nul\r\n')
            f.write("cl " + " ".join(flags) + f' /I "{os.path.abspath(include_dir)}" '
                    f'/FA "/Fa{asm}" "/Fo{obj}" "{src}"\r\n')
        proc = subprocess.run(["cmd", "/c", bat], capture_output=True, text=True, timeout=900)
        if proc.returncode != 0 or not os.path.isfile(asm):
            return False, (proc.stdout + proc.stderr).strip()
        with open(asm, encoding="utf-8", errors="replace") as f:
            return True, f.read()


def compile_run(include_dir: str, source: str) -> Tuple[bool, str]:
    """Compile `source` into a program (/O2, warnings as errors) and run it: (compiled and exited 0,
    what it printed, or the compiler's output). Tests of the address library's run-time part."""
    with tempfile.TemporaryDirectory(prefix="sdkgen_") as tmp:
        exe = os.path.join(tmp, "run.exe")
        ok, out = compile_exe(include_dir, source, exe)
        if not ok:
            return False, out
        run = subprocess.run([exe], capture_output=True, text=True, timeout=120)
        return run.returncode == 0, (run.stdout + run.stderr).strip()


def compile_exe(include_dir: str, source: str, exe: str) -> Tuple[bool, str]:
    """Compile `source` into the program `exe` (/O2, warnings as errors): (it was, the compiler's output)."""
    vcvars = find_vcvars()
    if vcvars is None:
        return False, "no MSVC install found (vswhere / vcvars64.bat)"
    with tempfile.TemporaryDirectory(prefix="sdkgen_") as tmp:
        src = os.path.join(tmp, "run.cpp")
        with open(src, "w", encoding="utf-8") as f:
            f.write(source)
        bat = os.path.join(tmp, "build.bat")
        flags = ["/nologo", "/std:c++20", "/permissive-", "/W4", "/WX", "/O2", "/EHsc"]
        with open(bat, "w", encoding="utf-8") as f:
            f.write("@echo off\r\n")
            f.write(f'call "{vcvars}" >nul\r\n')
            f.write("cl " + " ".join(flags) + f' /I "{os.path.abspath(include_dir)}" "/Fe{exe}" "{src}"\r\n')
        proc = subprocess.run(["cmd", "/c", bat], capture_output=True, text=True, timeout=900, cwd=tmp)
        return proc.returncode == 0 and os.path.isfile(exe), (proc.stdout + proc.stderr).strip()


def check_umbrella(include_dir: str, *more: str) -> Tuple[bool, str]:
    """sow.hpp, and `more` headers after it, in one file."""
    return compile_check(include_dir, "".join(f'#include "{h}"\n' for h in ("sow/sow.hpp", *more)) + "int main() { return 0; }\n")
