# SPDX-License-Identifier: MIT
"""Mutation check: break each rule once in a throwaway copy; its tests must fail.

A test that passes on broken code guards nothing. Each mutant below disables
or inverts one rule of the generator; the listed tests must fail against it.
A surviving mutant means a rule has no test that would notice it breaking.

    python tools/mutation_check.py

Run it after changing a rule. When a rule's code changes, update its anchor
here (the script refuses an anchor that does not match exactly once).
"""

import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (label, file, exact text, replacement, test arguments, regenerate headers first)
MUTANTS = [
    ("ABI register rule (forget rcx at calls)", "sdkgen/vtables.py",
     'this.discard("rax")\n                    lea.pop("rax", None)',
     'for r in ("rax", "rcx", "rdx", "r8", "r9", "r10", "r11"):\n'
     '                        this.discard(r)\n'
     '                        lea.pop(r, None)',
     ["tests/test_vtables.py"], False),
    ("virtual names shifted by one", "sdkgen/emit_cpp.py",
     'virtual void Unk_{i:03X}();{tail}', 'virtual void Unk_{i + 1:03X}();{tail}',
     ["tests/test_emit_compile.py", "-k", "slot"], True),
    ("self = first cast instead of last", "sdkgen/bindings.py",
     "at, t = max(casts)", "at, t = min(casts)",
     ["tests/test_bindings.py"], False),
    ("accessor rule ignores argument/result counts", "sdkgen/derive.py",
     'if (b["lua_args"], b["lua_results"]) != want:', 'if False:',
     ["tests/test_derive.py"], False),
    ("proofs never checked", "sdkgen/facts.py",
     '    errs = []\n    for p in m.get("proof") or []:',
     '    errs = []\n    for p in []:',
     ["tests/test_facts.py"], False),
    ("a name may repeat along an inheritance line", "sdkgen/derive.py",
     "if any(name in used[x] for x in line):", "if False:",
     ["tests/test_derive.py"], False),
    ("returns not compared with the declared result count", "sdkgen/catalog.py",
     'if rets != {b["lua_results"]}:', "if False:",
     ["tests/test_bindings.py"], False),
]


def _patch(path, old, new):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if text.count(old) != 1:
        raise SystemExit(f"anchor not found exactly once in {path}: {old!r}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.replace(old, new))


def _run(cwd, *args):
    p = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True, timeout=1800)
    return p.returncode, p.stdout + p.stderr


def main() -> int:
    survived = 0
    with tempfile.TemporaryDirectory(prefix="sowsdk_mut_") as tmp:
        for i, (label, rel, old, new, tests, regen) in enumerate(MUTANTS):
            d = os.path.join(tmp, f"m{i}")
            shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git"))
            _patch(os.path.join(d, rel), old, new)
            if regen:
                _run(d, "-m", "sdkgen", "headers")
            rc, out = _run(d, "-m", "pytest", "-q", *tests)
            tail = [ln for ln in out.strip().splitlines() if "passed" in ln or "failed" in ln][-1:]
            killed = rc != 0
            survived += not killed
            print(f"{'killed  ' if killed else 'SURVIVED'} {label}: {tail[0] if tail else out[-200:]}")
    print(f"survivors: {survived} of {len(MUTANTS)}")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
