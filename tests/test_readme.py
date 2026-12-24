# SPDX-License-Identifier: MIT
"""The README's C++ examples compile against the generated headers, warnings as errors, and its counts of the checks are the checks'."""

import os
import re

import pytest

from sdkgen.cppcheck import compile_check, find_vcvars
from tools.mutants import MUTANTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_the_readme_counts_the_checks():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        text = f.read()
    with open(os.path.join(ROOT, "tests", "exe_tests.txt"), encoding="utf-8") as f:
        listed = [x for x in f.read().splitlines() if x.strip() and not x.startswith("#")]
    assert re.findall(r"^- \*\*Mutation check\.\*\* ([\d,]+) deliberate bugs", text, re.M) == [f"{len(MUTANTS):,}"]
    assert re.findall(r"The (\d+) tests that read a game exe", text) == [str(len(listed))]


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_the_readmes_examples_compile():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        blocks = re.findall(r"```cpp\n(.*?)```", f.read(), re.S)
    assert ["sow::Init" in b for b in blocks] == [True, False, False, False, False]
    assert "sow::lua::" in blocks[1] and "sow::saved::" in blocks[2] and "sow/db/" in blocks[3] and "ApplyBuff" in blocks[4]
    for b in blocks:
        ok, out = compile_check(os.path.join(ROOT, "include"), b + "\nint main() { return 0; }\n")
        assert ok, out[-3000:]
