# SPDX-License-Identifier: MIT
"""The example mod (examples/first_mod, roadmap 4.2), built as its CMakeLists.txt says and loaded into a program that it takes
for each build of the game (tests/stand_in_game.cpp): what it finds, what it does to the player, and that it changes nothing else."""

import json
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest

from made_records import MADE, Laid
from sdkgen.builds import KNOWN
from sdkgen.cppcheck import compile_exe, find_vcvars
from sdkgen.database import hasher

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE = os.path.join(ROOT, "examples", "first_mod")
MOVEMENT = "Client.PlayerMovement/PlayerMovement"
pytestmark = pytest.mark.skipif(find_vcvars() is None or shutil.which("cmake") is None, reason="no MSVC install, or no CMake")


def data(build, name):
    with open(os.path.join(ROOT, "data", build, f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """(the mod, the program it is loaded into)."""
    at = tmp_path_factory.mktemp("first_mod")
    for how in (["-S", EXAMPLE, "-B", str(at / "build"), "-A", "x64"], ["--build", str(at / "build"), "--config", "Release"]):
        done = subprocess.run(["cmake", *how], capture_output=True, text=True, timeout=900)
        assert done.returncode == 0, (done.stdout + done.stderr)[-3000:]
    with open(os.path.join(ROOT, "tests", "stand_in_game.cpp"), encoding="utf-8") as f:
        ok, out = compile_exe(os.path.join(ROOT, "include"), f.read(), str(at / "stand_in_game.exe"))
    assert ok, out[-3000:]
    return at / "build" / "Release" / "first_mod.dll", at / "stand_in_game.exe"


@pytest.fixture(scope="module")
def made():
    """A database with the player's movement records and those of another type."""
    schemas, of_db = data("steam-1.21", "schemas"), data("steam-1.21", "database")
    types = [t for t in schemas["types"] if f"{t['path']}/{t['name']}" in (MOVEMENT, "Region.Region/Region")]
    assert len(types) == 2
    return Laid(types, {e["name"]: e["values"] for e in schemas["enums"]}, hasher(of_db))


def play(built, at, *args, meters=None):
    """(how the program ended, the mod's log, what the program printed), after the mod ran in it with these arguments, from the folder `at`."""
    mod, game = at / "first_mod.dll", built[1]
    shutil.copy(built[0], mod)
    if meters is not None:
        (at / "first_mod.txt").write_text(meters, encoding="ascii")
    log = at / "first_mod.log"
    done = subprocess.run([str(game), str(mod), str(log), *args], capture_output=True, text=True, timeout=300)
    text = log.read_text(encoding="ascii") if log.exists() else "no log"
    return done.returncode, text.split("\n"), done.stdout


PLAYED = [("steam-1.21", "20"), ("gog-1.21", None), ("gog-1.21", "41"), ("steam-1.21", "0.5")]


@pytest.fixture(scope="module")
def played(built, made, tmp_path_factory):
    """{(a build, what first_mod.txt holds): (how the program ended, the mod's log, what the program printed, the database's memory after it)}: all at
    once, for each takes some ten seconds of waiting."""
    def one(case):
        build, meters = case
        ids, known, at = data(build, "addresses")["ids"], KNOWN[build], tmp_path_factory.mktemp("played")
        (at / "database").write_bytes(made.mem)
        code, log, out = play(built, at, *(f"{known[k]:X}" for k in ("pe_timestamp", "size_of_image")),
                   *(ids[k][2:] for k in ("Global:GameDatabase", "System::GetPlayer", "ClassDef:CPlayerObj", "ClassDef:GameBase")),
                   str(at / "database"), f"{MADE:X}", str(at / "after"), ids["Saved:FactionMgr"][2:] if meters != "41" else "0", meters=meters)
        return code, log, out, bytearray((at / "after").read_bytes() if code == 0 else b"")
    with ThreadPoolExecutor(len(PLAYED)) as pool:
        return dict(zip(PLAYED, pool.map(one, PLAYED)))


@pytest.mark.parametrize("build, meters", PLAYED)
def test_the_mod_in_a_stand_in_for_the_game(played, made, build, meters):
    """It waits for the database and for the player, says what they hold and who the captains are, and throws the player up as far as it
    was told, once and on the game's own thread. Without a number, or with one out of its bounds, no one is moved; the database is left as it was."""
    code, log, out, after = played[build, meters]
    assert code == 0, (code, log, out)
    said = {n: made.values[MOVEMENT, n][0] for n in ("FallDamageMinHeight", "FallDamageMaxHeight")}
    own = meters == "20"
    full = "player movement Full: fall damage from {FallDamageMinHeight:g} to {FallDamageMaxHeight:g}".format(**said)
    none = "player movement None: fall damage from 600 to 1200"
    assert log[:2] == [f"build: {build}", "database: 2 categories, 4 records, 4 of a known type"]
    assert sorted(log[2:4]) == [full, none]
    captains = next(i for i, ln in enumerate(log) if "captain" in ln)
    assert log[captains:] == (["no captains", "done", ""] if meters == "41" else
                              [f"captain Ratbag: level 12, tribe Machine, serves {'x' * 32}, the player's", f"captain {'x' * 32}: level 16843013, tribe none, dead",
                               "captains: 2 in 2 pools", "done", ""])
    rest = [ln for i, ln in enumerate(log[4:captains]) if i == 0 or ln != log[4 + i - 1]]       # it looks once a second
    y = "2020.25" if own else "20.25"
    assert [ln for ln in rest if ln != f"player at 10.5, {y}, -3, health 812.5 of 1000" or not own] == \
        ["no player now, but GameBase", "no player now, but nothing", "player at 10.5, 20.25, -3, health 812.5 of 1000", *["thrown 20 meters up"] * own, f"player at 10.5, {y}, -3"]
    assert out == ("put at 10.5 2020.25 -3 by the game's thread\n" if own else "")
    assert after == made.mem


def test_the_mod_in_a_program_that_is_no_known_build(built, tmp_path):
    assert play(built, tmp_path, "1", "1", *"0" * 8) == (0, ["a build of the game the SDK does not know", ""], "")
