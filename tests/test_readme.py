# SPDX-License-Identifier: MIT
"""The README's C++ example compiles against the generated headers, warnings as errors."""

import os
import re

import pytest

from sdkgen.cppcheck import compile_check, find_vcvars

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(find_vcvars() is None, reason="no MSVC install")
def test_readme_example_compiles():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        blocks = re.findall(r"```cpp\n(.*?)```", f.read(), re.S)
    assert blocks, "README has no C++ example"
    ok, out = compile_check(os.path.join(ROOT, "include"), blocks[0] + "\nint main() { return 0; }\n")
    assert ok, out[-3000:]
