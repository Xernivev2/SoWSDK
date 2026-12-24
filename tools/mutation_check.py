# SPDX-License-Identifier: MIT
"""Mutation check: break each rule once in a throwaway copy; its tests must fail.

A test that passes on broken code guards nothing. Each mutant below disables
or inverts one rule; the listed tests must fail against it. A mutant ends in
one of four outcomes, read from pytest's exit code and its JUnit counts:

- killed: tests failed (exit code 1). The rule is guarded.
- SURVIVED: the tests ran and passed. Nothing guards the rule.
- not run: every selected test skipped. Accepted only for a mutant whose
  `needs` names the build its tests read, on a machine without that exe (CI).
  Anywhere else it fails: a skip must never read as a kill or a pass.
- ERROR: pytest did not run the tests (collection error, nothing selected),
  the headers could not be regenerated or the copy could not be made. A broken
  run proves nothing.

A run past TIMEOUT is stopped; it counts as killed only where the report pytest
wrote as its session ended records a failing test (the interpreter can take
minutes more to free a test session's exe readings), and as an error otherwise.

A mutant that names `needs` but is killed without that exe fails as well: its
tests no longer need the exe, and the stale mark would hide a later skip.

    python tools/mutation_check.py [--jobs N] [--part K/N]

N mutants run side by side, each in a copy of its own (default: half the processors). Those whose tests read
an exe that is here run one at a time, beside the others: such tests may hold several GB. The report keeps the
mutants' order. Every anchor is checked before the first run. `--part 2/4` runs every fourth mutant from the second
on: the CI shares the parts out between jobs, and the N parts together are every mutant once. There, what fails is
also written as an annotation: anyone may read those, a job's log only who is signed in.

Run it after changing a rule. The mutants live in tools/mutants/, one module
per part of the roadmap: a new rule's mutant goes into its part's module. When a
rule's code changes, update its anchor there (the script refuses an anchor that
does not match exactly once).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Set, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sdkgen.builds import find_exe  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # tools/, for the mutants package
from mutants import MUTANTS  # noqa: E402

# seconds one mutant's tests may run: those reading both exes through test_steam_and_gog_agree took
# 26 minutes and some 40 GB before insns.py (2026-12-19), and run far under this since
TIMEOUT = 3600
# the most mutants one CI job may be given: parts of 938 and 939 took 23 to more than 30 minutes, the job's limit, on
# 2026-12-24, so 600 take 20 on such a day. tests/test_ci_tools.py holds the workflow's parts to it
MOST_A_PART = 600


def classify(rc: Optional[int], counts: Dict[str, int]) -> str:
    """killed, survived, not run or error, from pytest's exit code and counts; a run stopped past
    the time limit (rc None) is killed only where its report records a failing test."""
    if rc is None:
        return "killed" if counts.get("failures", 0) > 0 else "error"
    if rc == 1:
        return "killed"
    if rc == 0 and counts.get("passed", 0) > 0:
        return "survived"
    if rc == 0 and counts.get("skipped", 0) > 0:
        return "not run"
    return "error"


def judge(outcome: str, needs: Optional[str], available: Set[str]) -> Tuple[bool, str]:
    """(acceptable, why) for one mutant's outcome."""
    missing = needs is not None and needs not in available
    if outcome == "killed":
        if missing:
            return False, f"killed without {needs}: its tests no longer need that exe, so drop the mark"
        return True, ""
    if outcome == "not run":
        if missing:
            return True, f"needs {needs}, which is not here"
        return False, ("every test skipped although " + (f"{needs} is here" if needs else
                                                          "the mutant needs no exe"))
    if outcome == "survived":
        why = "the tests ran and passed"
        if missing:
            why += f"; the ones that need {needs} skipped, so select only those"
        return False, why
    return False, "pytest did not run the tests"


def junit_counts(path: str) -> Dict[str, int]:
    """tests, failures, errors, skipped and passed from a JUnit XML file (zeros if absent).

    The file is the one this script's own pytest run just wrote to its temporary
    folder, never outside input.
    """
    keys = ("tests", "failures", "errors", "skipped")
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return {k: 0 for k in keys + ("passed",)}
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    c = {k: sum(int(s.get(k, 0)) for s in suites) for k in keys}
    c["passed"] = max(0, c["tests"] - c["failures"] - c["errors"] - c["skipped"])
    return c


def _patch(path, old, new):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if text.count(old) != 1:
        raise SystemExit(f"anchor not found exactly once in {path}: {old!r}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.replace(old, new))


def _run(cwd, *args) -> Tuple[Optional[int], str]:
    """(exit code, output) of a Python run in cwd; (None, why) for one stopped past TIMEOUT."""
    try:
        p = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True,
                           errors="replace", timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return None, f"stopped after {TIMEOUT} s"
    return p.returncode, p.stdout + p.stderr


WORD = {"killed": "killed", "survived": "SURVIVED", "not run": "not run", "error": "ERROR"}


def part_of(mutants: List, part: str) -> List:
    """Every N-th mutant from the K-th on, for "K/N": the parts 1/N to N/N hold each mutant once."""
    k, slash, n = part.partition("/")
    if not (slash and k.isdecimal() and n.isdecimal() and 1 <= int(k) <= int(n) <= len(mutants)):
        raise ValueError(f"not a part of {len(mutants)} mutants: {part!r} (give K/N, K from 1 to N)")
    return mutants[int(k) - 1::int(n)]


def anchors(mutants, root: str = ROOT) -> List[str]:
    """The mutants whose anchor their file does not hold exactly once."""
    out = []
    for label, rel, old, *_rest in mutants:
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            n = f.read().count(old)
        if n != 1:
            out.append(f"{label}: its anchor is {n} times in {rel}")
    return out


def run_mutant(mutant, d: str, xml: str) -> Tuple[str, str]:
    """(outcome, detail) of one mutant, in a copy of the repository made at d and removed after."""
    _label, rel, old, new, tests, regen, _needs = mutant
    try:
        shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git"))
        _patch(os.path.join(d, rel), old, new)
        if regen:
            rc, out = _run(d, "-m", "sdkgen", "headers")
            if rc != 0:                                  # failed, or stopped past the limit (None)
                return "error", f"regenerating the headers failed ({rc}): {out.strip()[-300:]}"
        rc, out = _run(d, "-m", "pytest", "-q", f"--junitxml={xml}", *tests)
        c = junit_counts(xml)
        outcome = classify(rc, c)
        detail = (f"{c['failures'] + c['errors']} failed, {c['passed']} passed, "
                  f"{c['skipped']} skipped") + (f" ({out}, its report counts)" if rc is None else "")
        if outcome == "error":
            detail += f" (pytest exit {rc}): {out.strip()[-300:]}"
        return outcome, detail
    except OSError as e:                                     # a file another program holds: this mutant's run alone is lost
        return "error", f"its copy could not be made: {e}"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def run_all(mutants, available: Set[str], jobs: int, run=run_mutant):
    """Yield (outcome, detail) of each mutant in order, `jobs` at a time; those that read an exe that is here
    one at a time, beside the others."""
    with tempfile.TemporaryDirectory(prefix="sowsdk_mut_", ignore_cleanup_errors=True) as tmp, \
            ThreadPoolExecutor(1) as alone, ThreadPoolExecutor(max(1, jobs)) as beside:
        runs = [(alone if m[6] in available else beside).submit(
            run, m, os.path.join(tmp, f"m{i}"), os.path.join(tmp, f"m{i}.xml")) for i, m in enumerate(mutants)]
        for r in runs:
            yield r.result()


def annotation(label: str, said: str) -> str:
    """A line GitHub Actions shows beside the run (its workflow command, whose message is one line)."""
    message = f"{label}: {said}".replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    return f"::error title=Mutation check::{message}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="break each rule once; its tests must fail")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2), help="mutants run side by side")
    ap.add_argument("--part", default="1/1", metavar="K/N", help="run the K-th of N parts of the mutants")
    args = ap.parse_args(argv)
    try:
        chosen = part_of(MUTANTS, args.part)
    except ValueError as e:
        ap.error(str(e))
    stale = anchors(MUTANTS)
    if stale:
        print("\n".join(stale))
        return 1
    needed = sorted({m[6] for m in chosen if m[6]})
    available = {b for b in needed if find_exe(b)[0] is not None}
    print("exe here: " + (", ".join(sorted(available)) or "none")
          + (f" (mutants need: {', '.join(needed)})" if needed else ""))
    tally: Dict[str, int] = {}
    failing = 0
    for m, (outcome, detail) in zip(chosen, run_all(chosen, available, args.jobs)):
        ok, why = judge(outcome, m[6], available)
        tally[outcome] = tally.get(outcome, 0) + 1
        failing += not ok
        note = f" [{why}]" if ok and why else ("" if ok else f"  <- FAIL: {why}")
        print(f"{WORD[outcome]:8} {m[0]}: {detail}{note}", flush=True)
        if not ok and os.environ.get("GITHUB_ACTIONS") == "true":
            print(annotation(m[0], f"{WORD[outcome]}, {detail}; {why}"), flush=True)
    print((f"part {args.part} of {len(MUTANTS)}: " if len(chosen) < len(MUTANTS) else "") + f"{len(chosen)} mutants: " + ", ".join(f"{tally.get(k, 0)} {k}" for k in WORD)
          + f"; {failing} failing")
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main())
