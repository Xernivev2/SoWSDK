# SPDX-License-Identifier: MIT
"""Run the tests, then hold their skips to the list in tests/exe_tests.txt.

A skipped test reads as a pass. Tests that read a game exe skip where it is
missing, which is every CI run, so the list names each of them with the build
it needs. This script fails when the tests that skip are not exactly the
listed tests whose build is missing here:

- a test skips that the list does not name (no compiler, a new skip, a test
  that newly needs an exe without saying so);
- a listed test skips for a reason that does not name its build;
- a listed test runs although its build is missing (it no longer needs the
  exe: take it off the list), or is not run at all (renamed or removed);
- a listed test skips although its build is here.

It always runs the whole suite: a partial run would leave listed tests unrun.

    python tools/check_skips.py
"""

from __future__ import annotations

import os
import sys
from typing import Dict, List, Set, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sdkgen.builds import KNOWN, find_exe  # noqa: E402

LIST_NAME = "tests/exe_tests.txt"
LIST = os.path.join(ROOT, *LIST_NAME.split("/"))


def load_list(path: str) -> Dict[str, str]:
    """node id -> build, from `build node-id` lines; `#` starts a comment line."""
    out: Dict[str, str] = {}
    errors: List[str] = []
    with open(path, encoding="utf-8-sig") as f:
        for n, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                errors.append(f"{path}:{n}: expected `build node-id`, got {line!r}")
                continue
            build, node = parts[0], parts[1].strip()
            if build not in KNOWN:
                errors.append(f"{path}:{n}: {build!r} is not a known build ({', '.join(sorted(KNOWN))})")
            elif node in out:
                errors.append(f"{path}:{n}: {node} is listed twice")
            else:
                out[node] = build
    if errors:
        raise ValueError("\n".join(errors))
    return out


def problems(listed: Dict[str, str], outcomes: Dict[str, Tuple[str, str]],
             available: Set[str]) -> List[str]:
    """Every way the run's skips differ from the list. Empty means they match.

    `outcomes` maps node id to (outcome, skip reason); outcome is one of
    passed, failed, skipped, xfailed, xpassed.
    """
    out: List[str] = []
    for node, (outcome, reason) in sorted(outcomes.items()):
        build = listed.get(node)
        if outcome == "skipped":
            if build is None:
                out.append(f"skipped, but not listed: {node}: {reason}")
            elif build in available:
                out.append(f"skipped although {build} is here: {node}: {reason}")
            elif build not in reason:
                out.append(f"skipped for a reason that does not name {build}: {node}: {reason}")
        elif outcome in ("xfailed", "xpassed"):
            out.append(f"{outcome}: {node}: an expected failure checks nothing; this suite has none")
        elif build is not None and build not in available:
            out.append(f"listed as needing {build}, but {outcome} without it: {node} "
                       f"(take it off {LIST_NAME})")
    for node in sorted(set(listed) - set(outcomes)):
        out.append(f"listed, but did not run: {node} (renamed or removed?)")
    return out


class Ledger:
    """A pytest plugin that keeps each test's outcome and skip reason."""

    def __init__(self) -> None:
        self.outcomes: Dict[str, Tuple[str, str]] = {}

    def pytest_runtest_logreport(self, report) -> None:
        node = report.nodeid
        if report.failed:                       # in setup, call or teardown: it failed
            self.outcomes[node] = ("failed", "")
            return
        if self.outcomes.get(node, ("",))[0] == "failed":
            return
        if report.skipped:
            if hasattr(report, "wasxfail"):
                self.outcomes[node] = ("xfailed", "")
            else:
                self.outcomes[node] = ("skipped", _reason(report))
        elif report.when == "call":
            self.outcomes[node] = ("xpassed" if hasattr(report, "wasxfail") else "passed", "")


def _reason(report) -> str:
    lr = report.longrepr
    text = lr[2] if isinstance(lr, tuple) and len(lr) == 3 else str(lr)
    return text[len("Skipped: "):] if text.startswith("Skipped: ") else text


def main() -> int:
    import pytest

    try:
        listed = load_list(LIST)
    except (OSError, ValueError) as e:
        print(f"cannot read the list: {e}")
        return 2
    available = {b for b in sorted(set(listed.values())) if find_exe(b)[0] is not None}
    ledger = Ledger()
    rc = int(pytest.main(["-q", "-rs", os.path.join(ROOT, "tests")], plugins=[ledger]))
    found = problems(listed, ledger.outcomes, available)
    counts: Dict[str, int] = {}
    for outcome, _ in ledger.outcomes.values():
        counts[outcome] = counts.get(outcome, 0) + 1
    expected = sorted(n for n, b in listed.items() if b not in available)
    print()
    needed = sorted(set(listed.values()))
    print(f"{len(listed)} tests listed as needing an exe ({', '.join(needed)}); here: "
          + (", ".join(sorted(available)) or "none") + f"; so {len(expected)} should skip")
    print("outcomes: " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())))
    for p in found:
        print("PROBLEM " + p)
    if rc != 0:
        print(f"FAIL: pytest exited with {rc}")
        return rc
    if found:
        print(f"FAIL: {len(found)} problem(s) with the skips")
        return 1
    print(f"PASS: the {len(expected)} skips are exactly the listed tests whose exe is missing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
