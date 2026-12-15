# SPDX-License-Identifier: MIT
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sdkgen.builds import find_exe  # noqa: E402


def _exe(build: str):
    """The build's exe, or a skip. A test that can skip must be listed in tests/exe_tests.txt."""
    path, why = find_exe(build)
    if path is None:
        pytest.skip(why)
    return path


@pytest.fixture(scope="session")
def steam_table():
    from sdkgen.classdefs import ClassTable
    from sdkgen.pe import PEImage
    return ClassTable(PEImage(_exe("steam-1.21"))).scan()


@pytest.fixture(scope="session")
def gog_table():
    from sdkgen.classdefs import ClassTable
    from sdkgen.pe import PEImage
    return ClassTable(PEImage(_exe("gog-1.21"))).scan()


@pytest.fixture(scope="session")
def steam_vtables(steam_table):
    from sdkgen.vtables import read_vtables
    return read_vtables(steam_table)
