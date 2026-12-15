# Changelog

All notable changes. Versions follow Semantic Versioning: renaming or removing a member or a
virtual function is a breaking change.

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
