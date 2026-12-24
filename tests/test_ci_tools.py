# SPDX-License-Identifier: MIT
"""The two CI gates that keep a skip from reading as a pass (no exe needed).

tools/check_skips.py holds the suite's skips to tests/exe_tests.txt;
tools/mutation_check.py tells a killed mutant from one whose tests skipped.
"""

import importlib.util
import os
import re
import shutil
import threading

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _tool(name):
    spec = importlib.util.spec_from_file_location(f"sowsdk_tool_{name}", os.path.join(ROOT, "tools", f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


skips = _tool("check_skips")
mutation = _tool("mutation_check")

LISTED = {"tests/test_a.py::test_reads_exe": "steam-1.21"}
NOT_HERE = "steam-1.21 exe not available (local.json)"


def test_skips_match_the_list():
    outcomes = {"tests/test_a.py::test_reads_exe": ("skipped", NOT_HERE),
                "tests/test_a.py::test_pure": ("passed", "")}
    assert skips.problems(LISTED, outcomes, available=set()) == []


def test_skips_with_the_exe_here_nothing_may_skip():
    outcomes = {"tests/test_a.py::test_reads_exe": ("passed", "")}
    assert skips.problems(LISTED, outcomes, available={"steam-1.21"}) == []


def test_skips_an_unlisted_skip_fails():
    outcomes = {"tests/test_a.py::test_reads_exe": ("skipped", NOT_HERE),
                "tests/test_b.py::test_compiles": ("skipped", "no MSVC install")}
    (p,) = skips.problems(LISTED, outcomes, available=set())
    assert "not listed" in p and "test_compiles" in p and "no MSVC install" in p


def test_skips_a_listed_test_skipping_for_another_reason_fails():
    outcomes = {"tests/test_a.py::test_reads_exe": ("skipped", "no MSVC install")}
    (p,) = skips.problems(LISTED, outcomes, available=set())
    assert "does not name steam-1.21" in p


def test_skips_a_listed_test_may_not_skip_with_its_exe_here():
    outcomes = {"tests/test_a.py::test_reads_exe": ("skipped", NOT_HERE)}
    (p,) = skips.problems(LISTED, outcomes, available={"steam-1.21"})
    assert "although steam-1.21 is here" in p


@pytest.mark.parametrize("outcome", ["passed", "failed"])
def test_skips_a_listed_test_that_runs_without_its_exe_fails(outcome):
    outcomes = {"tests/test_a.py::test_reads_exe": (outcome, "")}
    (p,) = skips.problems(LISTED, outcomes, available=set())
    assert f"{outcome} without it" in p and "tests/exe_tests.txt" in p


def test_skips_a_listed_test_that_never_ran_fails():
    (p,) = skips.problems(LISTED, {}, available=set())
    assert "did not run" in p and "test_reads_exe" in p


def test_skips_an_expected_failure_is_not_a_pass():
    (p,) = skips.problems({}, {"tests/test_a.py::test_x": ("xfailed", "")}, available=set())
    assert p.startswith("xfailed")


def test_skips_list_format(tmp_path):
    good = tmp_path / "good.txt"
    good.write_text("# comment\n\nsteam-1.21   tests/t.py::test_x[a b]\ngog-1.21 tests/t.py::test_y\n",
                    encoding="utf-8")
    assert skips.load_list(str(good)) == {"tests/t.py::test_x[a b]": "steam-1.21",
                                          "tests/t.py::test_y": "gog-1.21"}
    bad = tmp_path / "bad.txt"
    bad.write_text("steam-1.21 tests/t.py::a\nsteam-1.21 tests/t.py::a\nepic-1.0 tests/t.py::b\nlonely\n",
                   encoding="utf-8")
    with pytest.raises(ValueError) as e:
        skips.load_list(str(bad))
    assert "listed twice" in str(e.value) and "'epic-1.0' is not a known build" in str(e.value)
    assert "expected `build node-id`" in str(e.value)


def test_skips_the_real_list_reads():
    listed = skips.load_list(skips.LIST)
    assert listed and all(n.startswith("tests/test_") and "::" in n for n in listed)


@pytest.mark.parametrize("rc, counts, want", [
    (1, {"passed": 3, "skipped": 0}, "killed"),
    (0, {"passed": 3, "skipped": 2}, "survived"),
    (0, {"passed": 0, "skipped": 5}, "not run"),
    (2, {"passed": 0, "skipped": 0}, "error"),       # collection error, e.g. a syntax error
    (5, {"passed": 0, "skipped": 0}, "error"),       # no tests selected
    (4, {}, "error"),                                # usage error, no JUnit file
    # stopped past the time limit: its report decides (pytest writes it as the session ends)
    (None, {"failures": 1, "passed": 0, "skipped": 0}, "killed"),
    (None, {"failures": 0, "passed": 3, "skipped": 0}, "error"),
    (None, {}, "error"),                             # no report written
])
def test_mutation_classify(rc, counts, want):
    assert mutation.classify(rc, counts) == want


def test_mutation_all_skipped_passes_only_without_the_exe_it_needs():
    assert mutation.judge("not run", "steam-1.21", set())[0] is True
    assert mutation.judge("not run", "steam-1.21", {"steam-1.21"})[0] is False
    assert mutation.judge("not run", None, set())[0] is False


def test_mutation_verdicts():
    assert mutation.judge("killed", None, set()) == (True, "")
    assert mutation.judge("killed", "steam-1.21", {"steam-1.21"}) == (True, "")
    ok, why = mutation.judge("killed", "steam-1.21", set())
    assert not ok and "drop the mark" in why
    assert mutation.judge("survived", None, set())[0] is False
    assert mutation.judge("error", None, set())[0] is False


def test_mutation_junit_counts(tmp_path):
    p = tmp_path / "r.xml"
    p.write_text('<?xml version="1.0"?><testsuites><testsuite name="pytest" tests="7" '
                 'failures="1" errors="1" skipped="3"></testsuite></testsuites>', encoding="utf-8")
    assert mutation.junit_counts(str(p)) == {"tests": 7, "failures": 1, "errors": 1, "skipped": 3,
                                             "passed": 2}
    assert mutation.junit_counts(str(tmp_path / "missing.xml"))["passed"] == 0


def test_mutation_every_anchor_matches_once():
    """Every mutant's text occurs exactly once in its file, and its replacement changes it: a rule's
    code that moved breaks here at once, not an hour into the mutation run (which stops at it)."""
    labels = [m[0] for m in mutation.MUTANTS]
    assert len(labels) == len(set(labels)), "two mutants share a label"
    for label, rel, old, new, *_rest in mutation.MUTANTS:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            text = f.read()
        assert text.count(old) == 1, f"{label}: its text occurs {text.count(old)} times in {rel}"
        assert old != new, f"{label}: the replacement changes nothing"


def test_mutation_a_stale_anchor_is_named_before_any_run(tmp_path):
    """An anchor its file holds twice, or not at all, is refused with its mutant's name."""
    (tmp_path / "a.py").write_text("x = 1\ny = 1\n", encoding="utf-8")
    rows = [(n, "a.py", old, "z", [], False, None) for n, old in (("one", "x = 1"), ("two", " = 1"), ("none", "q"))]
    assert mutation.anchors(rows, str(tmp_path)) == ["two: its anchor is 2 times in a.py", "none: its anchor is 0 times in a.py"]


def test_mutation_the_parts_hold_every_mutant_once():
    """1/N to N/N together are the mutants, none twice; what names no part of them is refused."""
    rows = list(range(10))
    for n in (1, 3, 4, 10):
        parts = [mutation.part_of(rows, f"{k}/{n}") for k in range(1, n + 1)]
        assert sorted(x for p in parts for x in p) == rows and max(map(len, parts)) - min(map(len, parts)) <= 1
    for bad in ("0/4", "5/4", "1/11", "1", "/4", "1/", "-1/4", "a/b"):
        with pytest.raises(ValueError, match="not a part"):
            mutation.part_of(rows, bad)


def test_mutation_a_part_is_all_that_runs(monkeypatch, capsys):
    """main runs the part's mutants, says which part it was, and refuses a part that is none."""
    rows = [(n, "", "", "", [], False, None) for n in "abcde"]
    monkeypatch.setattr(mutation, "MUTANTS", rows)
    monkeypatch.setattr(mutation, "anchors", lambda _m: [])
    monkeypatch.setattr(mutation, "run_all", lambda ms, _a, jobs: iter([("killed", f"{jobs} jobs")] * len(ms)))
    assert mutation.main(["--jobs", "3", "--part", "2/2"]) == 0
    assert capsys.readouterr().out.splitlines()[1:] == [
        "killed   b: 3 jobs", "killed   d: 3 jobs", "part 2/2 of 5: 2 mutants: 2 killed, 0 survived, 0 not run, 0 error; 0 failing"]
    assert mutation.main(["--jobs", "3"]) == 0
    assert capsys.readouterr().out.splitlines()[-1].startswith("5 mutants: 5 killed")
    with pytest.raises(SystemExit):
        mutation.main(["--part", "3/2"])


def test_mutation_what_fails_is_an_annotation_on_github(monkeypatch, capsys):
    """One line for each mutant that fails, its own line breaks and percent signs written as GitHub reads them; none for
    what is killed, and none elsewhere."""
    monkeypatch.setattr(mutation, "MUTANTS", [(n, "", "", "", [], False, None) for n in ("a", "b", "c")])
    monkeypatch.setattr(mutation, "anchors", lambda _m: [])
    monkeypatch.setattr(mutation, "run_all", lambda *_a: iter([("killed", "1 failed"), ("survived", "2 passed"), ("error", "100%\r\nlost")]))
    for where, want in (("true", ["::error title=Mutation check::b: SURVIVED, 2 passed; the tests ran and passed",
                                  "::error title=Mutation check::c: ERROR, 100%25%0D%0Alost; pytest did not run the tests"]), ("", [])):
        monkeypatch.setenv("GITHUB_ACTIONS", where)
        assert mutation.main([]) == 1
        assert [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("::")] == want


def test_mutation_the_ci_runs_every_part():
    """The workflow's jobs take the parts 1 to N of N: a part left out would leave its mutants unrun unseen. No part has
    more mutants than a job has time for."""
    with open(os.path.join(ROOT, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
        text = f.read()
    (parts,), (of,) = (re.findall(p, text, re.M) for p in (
        r"^ +part: \[([\d, ]+)\]$", r"tools/mutation_check\.py --jobs 4 --part \$\{\{ matrix\.part \}\}/(\d+)$"))
    assert [int(x) for x in parts.split(",")] == list(range(1, int(of) + 1)) and text.count("mutation_check.py") == 1
    assert len(mutation.part_of(mutation.MUTANTS, f"1/{of}")) <= mutation.MOST_A_PART          # else: more parts


def test_mutation_runs_side_by_side_in_order_and_exe_mutants_alone():
    """Two mutants that wait for each other both end (they run at once), the results keep the mutants' order
    though the first ends last, and no two that read an exe that is here ever run together."""
    meet, last, two, busy, seen = threading.Barrier(2, timeout=20), threading.Event(), threading.Event(), [], []

    def run(m, _d, _xml):
        if m[6]:
            busy.append(m[0])
            seen.append(len(busy))
            if len(busy) > 1:
                two.set()
            two.wait(0.5)                                # time enough for another to come in, were it let in
            busy.remove(m[0])
        elif m[0] in ("a", "b"):
            meet.wait()
            if m[0] == "a":
                assert last.wait(20)
        else:
            last.set()
        return "killed", m[0]
    rows = [(n, "", "", "", [], False, need) for n, need in
            (("a", None), ("x", "steam-1.21"), ("b", None), ("y", "steam-1.21"), ("c", None), ("z", "steam-1.21"))]
    assert [d for _o, d in mutation.run_all(rows, {"steam-1.21"}, 4, run)] == ["a", "x", "b", "y", "c", "z"]
    assert seen == [1, 1, 1]


def test_mutation_breaks_a_copy_and_removes_it(tmp_path, monkeypatch):
    """One mutant end to end on a small repository: its test fails on the copy, the repository's own file
    stays as it was, and the copy is gone afterwards; a mutant nothing guards survives."""
    root = tmp_path / "repo"
    root.mkdir()
    shutil.copy(os.path.join(ROOT, "pytest.ini"), root)
    (root / "rule.py").write_text("LIMIT = 5\nOTHER = 1\n", encoding="utf-8")
    (root / "test_rule.py").write_text("import rule\ndef test_rule():\n    assert rule.LIMIT == 5\n", encoding="utf-8")
    monkeypatch.setattr(mutation, "ROOT", str(root))

    def run(old, new):
        d = tmp_path / "copy"
        got = mutation.run_mutant(("m", "rule.py", old, new, ["test_rule.py", "-p", "no:cacheprovider"], False, None),
                                  str(d), str(tmp_path / "m.xml"))
        assert not d.exists()
        return got
    assert run("LIMIT = 5", "LIMIT = 6") == ("killed", "1 failed, 0 passed, 0 skipped")
    assert run("OTHER = 1", "OTHER = 2") == ("survived", "0 failed, 1 passed, 0 skipped")
    assert (root / "rule.py").read_text(encoding="utf-8") == "LIMIT = 5\nOTHER = 1\n"


def test_mutation_a_copy_that_cannot_be_made_is_that_mutant_s_error(tmp_path, monkeypatch):
    """The others still run and are reported: a file another program holds for a moment is no end of the check."""
    monkeypatch.setattr(mutation, "ROOT", str(tmp_path / "gone"))
    rows = [(n, "rule.py", "1", "2", [], False, None) for n in ("a", "b")]
    got = list(mutation.run_all(rows, set(), 2))
    assert [o for o, _d in got] == ["error", "error"] and all("copy could not be made" in d for _o, d in got)


def test_mutation_every_needs_names_a_known_build():
    from sdkgen.builds import KNOWN
    assert all(m[6] is None or m[6] in KNOWN for m in mutation.MUTANTS)
