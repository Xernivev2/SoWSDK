# SPDX-License-Identifier: MIT
"""The game's Lua from C++ (sdkgen/emit_lua.py, include/sow/lua.hpp) and the example mod that runs a script in it (examples/lua_mod),
over a made-up Lua at the addresses of each build's (tests/made_lua.hpp, roadmap 3.22)."""

import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest

from sdkgen import __version__
from sdkgen.builds import KNOWN
from sdkgen.cppcheck import compile_check, compile_exe, find_vcvars
from sdkgen.emit_cpp import BANNER
from sdkgen.emit_lua import agreed, lua_hpp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INCLUDE, EXAMPLE, BUILDS = os.path.join(ROOT, "include"), os.path.join(ROOT, "examples", "lua_mod"), ("steam-1.21", "gog-1.21")
needs_msvc = pytest.mark.skipif(find_vcvars() is None or shutil.which("cmake") is None, reason="no MSVC install, or no CMake")


def text(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


def lua(build):
    return json.loads(text("data", build, "lua.json"))


def catalog(build):
    return {"lua": lua(build), "lua_helpers": json.loads(text("data", build, "lua_helpers.json"))}


def places(build):
    """Where the build's Lua keeps what the programs lay out, as their arguments."""
    d = lua(build)
    return [f"{KNOWN[build]['pe_timestamp']:X}", f"{KNOWN[build]['size_of_image']:X}", *(v[2:] for v in (d["options"], d["state"]["manager"], d["state"]["state"]))]


def header():
    return lua_hpp(agreed({b: catalog(b) for b in BUILDS}), BANNER.format(ver=__version__))


def program(name, at):
    """tests/<name>.cpp, built with the made-up Lua, over the header as the generator writes it now."""
    whole = text("tests", f"{name}.cpp").replace('#include "made_lua.hpp"', text("tests", "made_lua.hpp").replace("#pragma once", ""))
    whole = whole.replace('#include "sow/lua.hpp"', header().replace("#pragma once", ""))
    ok, out = compile_exe(INCLUDE, whole, str(at / f"{name}.exe"))
    assert ok, out[-3000:]
    return at / f"{name}.exe"


def test_the_committed_header_is_the_data():
    assert text("include", "sow", "lua.hpp") == header()


def test_builds_that_disagree_have_no_header():
    """Another way to the state, other options, or a function one build lacks: the header would be wrong on one of them. Nor where both agree on what the
    header does not say: a function of its missing, another name for a tag, another stack."""
    of, d = {b: catalog(b) for b in BUILDS}, lua("gog-1.21")

    def cats(**change):
        return {**of, "gog-1.21": {**of["gog-1.21"], "lua": {**d, **change}}}
    assert agreed(cats()) and agreed({"steam-1.21": {}}) is None
    assert agreed(cats(options="0x568")) is None
    assert agreed(cats(state={**d["state"], "manager": "0x6CF0"})) is None and agreed(cats(state={**d["state"], "state": "0x60"})) is None
    assert agreed(cats(api={k: v for k, v in d["api"].items() if k != "Call"})) is None
    assert agreed({b: {**c, "lua": {**c["lua"], "api": {k: v for k, v in c["lua"]["api"].items() if k != "Call"}}} for b, c in of.items()}) is None
    for change in ({"type_names": {"by_tag": {**of["gog-1.21"]["lua_helpers"]["type_names"]["by_tag"], "3": "string"}}}, {"lua_state": {"top": "0x50", "slot_size": 16}}):
        assert agreed({b: {**c, "lua_helpers": {**c["lua_helpers"], **change}} for b, c in of.items()}) is None


@needs_msvc
def test_the_bridge(tmp_path):
    """Every function of the header does what it says, on either build: values there and back, texts that fail, a full stack, objects and records."""
    at = program("lua_bridge", tmp_path)
    for build in BUILDS:
        done = subprocess.run([str(at), *places(build)], capture_output=True, text=True, timeout=120)
        assert (done.returncode, done.stdout.strip()) == (0, "49 checks"), (build, done.returncode, done.stdout)


@needs_msvc
def test_what_does_not_compile():
    """Any other pointer would become `true`."""
    use = f'#include "sow/sow.hpp"\n{header().replace("#pragma once", "")}\nbool Use(sow::lua::State* L, KIND) {{ return sow::lua::Push(L, p); }}\n'
    kinds = ("int* p", "void* p", "sow::db::Record* p", "sow::NPC* p", "sow::lua::Function p", "char* p", "unsigned long long p")
    with ThreadPoolExecutor(4) as pool:
        assert [ok for ok, _out in pool.map(lambda k: compile_check(INCLUDE, use.replace("KIND", k)), kinds)] == [False, False, True, True, True, True, True]


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    """{build: how the stand-in game ended, and what it printed}, for both builds and one the SDK does not know."""
    at = tmp_path_factory.mktemp("lua_mod")
    for how in (["-S", EXAMPLE, "-B", str(at / "build"), "-A", "x64"], ["--build", str(at / "build"), "--config", "Release"]):
        done = subprocess.run(["cmake", *how], capture_output=True, text=True, timeout=900)
        assert done.returncode == 0, (done.stdout + done.stderr)[-3000:]
    game = program("stand_in_lua", at)

    def one(build):
        folder = tmp_path_factory.mktemp("played")
        shutil.copy(at / "build" / "Release" / "lua_mod.dll", folder)
        args = places(build) if build else ["1", "1", "0", "0", "0"]
        done = subprocess.run([str(game), str(folder / "lua_mod.dll"), str(folder), *args], capture_output=True, text=True, timeout=300)
        return done.returncode, done.stdout
    names = (*BUILDS, None)
    with ThreadPoolExecutor(3) as pool:
        return dict(zip(names, pool.map(one, names)))


def steps(played, build):
    """{a step of the stand-in game's: what was printed in it}; a step the mod never ends ends the game with another code."""
    code, out = played[build]
    assert code == 0, (code, out)
    return {k: rest for k, _nl, rest in (s.partition("\n") for s in out.split("== ")[1:])}


@needs_msvc
@pytest.mark.parametrize("build", BUILDS)
def test_the_mod_runs_the_file_each_time_it_is_saved(played, build):
    got = steps(played, build)
    ran = "lua_mod.lua ran\n"
    assert got["no window"] == f"build: {build}\n"
    assert got["no window of the game's"] == got["no Lua"] == got["no file"] == got["not twice"] == ""
    assert got["a file"] == "1 0.1 16777216 true false nil CPlayerObj None FirstQuest ? hello\n" + ran
    assert got["a list"] == "  FirstQuest\n  ?\nQuest/Quests: 2 records\n2\nQuest/None: 0 records\n0\n" + ran
    assert got["an error"] == "begins\nlua_mod.lua failed: lua_mod.lua:2: it stops\n"
    assert got["no Lua at all"] == "lua_mod.lua failed: lua_mod.lua:1: no Lua\n"
    assert got["the stacks"] == "0 0\n" and got["the messages"] == "1 of its own, 0 of the mod's\n"


@needs_msvc
@pytest.mark.parametrize("build", BUILDS)
def test_the_mod_calls_the_scripts_update(played, build):
    """Until the file is saved again, or it fails; and it goes on in another window and another Lua of the game's."""
    got = steps(played, build)
    ran = "lua_mod.lua ran\n"
    assert got["an update"].startswith(ran + "tick\n") and set(got["an update"].split("\n")) == {ran.strip(), "tick", ""}
    assert got["the update is gone"].replace("tick\n", "") == "quiet\n" + ran and got["and stays away"] == ""
    assert got["an update that fails"] == ran + "Mod.Update failed, and is not called again: Mod.Update:1: it breaks\n"
    assert got["is not called again"] == ""
    assert got["the game made its window anew"] == "another window\n" + ran == got["the game made its Lua anew"]


@needs_msvc
def test_the_mod_in_a_program_that_is_no_known_build(played):
    assert steps(played, None) == {"no known build": "a build of the game the SDK does not know\n"}


def test_the_sample_calls_only_what_there_is():
    """Every function the sample script calls on a class is one the game registers, and every category it names is the database's."""
    d, sample = lua("steam-1.21"), text("examples", "lua_mod", "lua_mod.lua")
    of = {"System": ("System",), "Player": ("CPlayerObj", "CCharacter", "GameBase"), "GetPlayer()": ("CPlayerObj", "CCharacter", "GameBase")}
    calls = re.findall(r"(?=\b(System|Player|GetPlayer\(\)):(\w+)\()", sample)
    assert len(calls) >= 6 and [c for c in calls if not any(c[1] in d["classes"][k]["functions"] for k in of[c[0]])] == []
    named = re.findall(r'Mod\.List\("([^"]+)"\)', sample + text("examples", "lua_mod", "README.md") + text("lua", "README.md"))
    held = json.loads(text("data", "steam-1.21", "database.json"))["categories"]
    assert named and [n for n in named if n not in held] == []
