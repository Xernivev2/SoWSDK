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
def begun():
    """`begun(build)`: the build's exe, what its static initializers leave and its notifiers, worked out once."""
    held = {}

    def of(build):
        if build not in held:
            from sdkgen import startup
            from sdkgen.pe import PEImage
            pe = PEImage(_exe(build))
            held[build] = pe, startup.run(pe), startup.notifiers(pe)
        return held[build]
    return of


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


def argflow_classes(table, vts):
    """The classes list as scan_build writes it: what argflow reads of it."""
    return [{"name": rec.name, "parent": rec.parent, "children": rec.children,
             "vtable": {"status": vts[rec.name].status, "slots": [f"{s:#x}" for s in vts[rec.name].slots]}}
            for rec in table.topo()]


@pytest.fixture(scope="session")
def steam_flow(steam_table, steam_vtables):
    """The argument walk over the Steam exe, one binding at a time (`flow(name)`, cached), each row
    as arguments.json writes it: with the other side of its direct calls (`side`)."""
    import types
    from sdkgen import luahelpers as lh
    from sdkgen.argflow import ArgFlow
    from sdkgen.arguments import CallerAndCallee, to_json, type_names
    from sdkgen.bindings import BindingReader
    reader = BindingReader(steam_table)
    raw, _ = reader.read()
    af = ArgFlow(reader, lh.rank_helpers(b.l_fetches for b in raw), argflow_classes(steam_table, steam_vtables))
    names = type_names(af)
    side = CallerAndCallee.of(reader, af.fg)
    by = {f"{b.cls}:{b.member}": b for b in raw}
    rows = {}

    def flow(name):
        if name not in rows:
            rows[name] = to_json(by[name], af.binding(by[name]), names, side)
        return rows[name]
    return types.SimpleNamespace(af=af, raw=raw, by=by, flow=flow, reader=reader, names=names, side=side)


@pytest.fixture(scope="session")
def steam_registry(steam_flow):
    """The script classes' metatables as the Steam exe's registrations fill them (registry.py)."""
    from sdkgen.registry import Registry
    return Registry(steam_flow.af).read()


@pytest.fixture(scope="session")
def steam_rows(steam_flow, steam_registry):
    """Every Steam binding's row, as arguments.json writes it: the reads of a class's None typed
    by the registry, as read_arguments types them."""
    from sdkgen.registry import type_reads
    rows = [steam_flow.flow(f"{b.cls}:{b.member}") for b in steam_flow.raw]
    steam_registry["reads"] = type_reads(rows, steam_registry, steam_flow.names)
    return rows
