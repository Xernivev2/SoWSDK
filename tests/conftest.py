# SPDX-License-Identifier: MIT
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sdkgen.builds import identify, local_paths  # noqa: E402


def _exe(build: str):
    path = local_paths().get(build)
    if not path or not os.path.isfile(path):
        pytest.skip(f"{build} exe not available (local.json)")
    if identify(path) != build:
        pytest.skip(f"{path} is not {build}")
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
