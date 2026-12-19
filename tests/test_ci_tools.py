# SPDX-License-Identifier: MIT
"""The two CI gates that keep a skip from reading as a pass (no exe needed).

tools/check_skips.py holds the suite's skips to tests/exe_tests.txt;
tools/mutation_check.py tells a killed mutant from one whose tests skipped.
"""

import importlib.util
import os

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


def test_mutation_every_needs_names_a_known_build():
    from sdkgen.builds import KNOWN
    assert all(m[6] is None or m[6] in KNOWN for m in mutation.MUTANTS)
