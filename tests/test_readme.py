# SPDX-License-Identifier: MIT
"""The README's C++ examples compile against the generated headers, warnings as errors."""

import os
import re

import pytest

from sdkgen.cppcheck import compile_check, find_vcvars

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_the_readmes_examples_compile():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        blocks = re.findall(r"```cpp\n(.*?)```", f.read(), re.S)
    assert ["sow::Init" in b for b in blocks] == [True, False, False]
    assert "sow::saved::" in blocks[1] and "sow/db/" in blocks[2]
    for b in blocks:
        ok, out = compile_check(os.path.join(ROOT, "include"), b + "\nint main() { return 0; }\n")
        assert ok, out[-3000:]
