<!-- What this changes and why. For a roadmap item, name it, for example "1.2 Classify the Lua fetch helpers". -->

## Checklist

Each box is a rule of the project (CONTRIBUTING.md, and the working protocol in ROADMAP.md). If one
does not apply, say why.

- [ ] Measured before building: the engine code the rule is about was read, and its addresses and
      counts are written into the roadmap item.
- [ ] Each new rule has a test that fails without it, and a mutant in `tools/mutants/` that
      `tools/mutation_check.py` kills.
- [ ] Steam and GOG agree (`python -m sdkgen compare`).
- [ ] Green: `python -m sdkgen all` (needs the exe), `python tools/check_skips.py`,
      `python tools/mutation_check.py`. CI runs all of these except the scan.
- [ ] Generated files (`include/`, `data/`) were regenerated, not edited by hand, and are
      committed with the change.
- [ ] A new test that reads an exe is listed in `tests/exe_tests.txt`.
- [ ] Every new name has evidence: only MEASURED and IN-GAME CONFIRMED become C++, and hand-named
      members cite `lua:Class.Member` proofs.
- [ ] Recorded: the roadmap status line, the README status table and `CHANGELOG.md`. A renamed or
      removed member or virtual function is marked as a breaking change.
- [ ] No game code bytes or game assets.
