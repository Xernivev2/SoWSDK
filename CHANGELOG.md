# Changelog

All notable changes. Versions follow Semantic Versioning: renaming or removing a member or a
virtual function is a breaking change.

## Unreleased

No change to the headers.

- Continuous integration (GitHub Actions, Windows with MSVC, Python 3.10 and 3.14): every push and
  pull request regenerates the headers and reports from the committed data and fails if anything
  differs, then runs the compile check, the tests and the mutation check.
- `tools/check_skips.py` runs the tests and fails unless the tests that skip are exactly those
  `tests/exe_tests.txt` lists as needing an exe that is missing.
- The mutation check tells a killed mutant from one whose tests all skipped ("not run", accepted
  only for a mutant that names the exe it needs, where that exe is missing) and from a broken
  test run. Seven new mutants cover these checks: 14 in all.
- `requirements.txt` pins capstone 5.0.7 and pytest 9.2.0.
- Issue forms for naming a member and for reporting a generator bug, and a pull request
  checklist that follows the roadmap's working protocol.

## 0.1.0 (2026-12-14)

First version.

- `sdkgen` reads the Steam and GOG 1.21 executables (identified by SHA-256) and writes one C++
  header per engine class, plus per-build address data.
- 443 classes from the engine's LithTech ClassDef table (10 abstract, found through parent links),
  with exact sizes, constructors and destructors.
- Virtual tables for 431 of 433 concrete classes; lower bounds for 3 abstract classes.
- 1,573 Lua script handlers decoded; 56 virtual slots named, 71 members named by accessor methods,
  4 members hand-named with proofs the generator re-checks.
- Checks: decoder controls, Steam / GOG agreement, MSVC static_asserts on every size and offset,
  73 tests, 7 mutants.
