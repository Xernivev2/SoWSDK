# Milestone 0: project hygiene, the record of its closed items

Moved here whole from [ROADMAP.md](../ROADMAP.md) on 2026-12-23. Each states its goal, its method, what it produced and what it
measured. The counts are those of the day each was closed: the roadmap's status table has today's.

### 0.1 Continuous integration (DONE 2026-12-14, `15029b7`)

- **Goal:** every push and pull request runs the checks that do not need the game.
- **Built:** `.github/workflows/ci.yml`, on `windows-latest` (it has MSVC) with Python 3.10 (the
  README's minimum then) and 3.14; since 2026-12-16 the README requires Python 3.14 or newer and
  CI runs on 3.14 alone. Actions are pinned by commit (checkout v7.0.1, setup-python v7.1.0)
  and the packages by version (`requirements.txt`). Steps:
  1. `pip install -r requirements.txt`.
  2. Generated files: delete `include/sow`, run `python -m sdkgen headers` and
     `python -m sdkgen compare` from the committed `data/`, then fail on any line of
     `git status --porcelain --untracked-files=all -- include data`. `git diff --exit-code include/`
     would miss two cases: a new file the generator writes (untracked) and a stale header it no
     longer writes (still committed). Deleting first turns the stale header into a deletion.
  3. `python -m sdkgen check` (MSVC, every static_assert).
  4. `python tools/check_skips.py`: the whole suite, then the skips held to `tests/exe_tests.txt`.
  5. `python tools/mutation_check.py --jobs 4`, in parts since 2026-12-22 (below).
- **Skips, measured** on a replay of these steps (a copy of the tree without `local.json`, fresh
  virtual environments holding only `requirements.txt`, Python 3.10.22 and 3.14.8): 78 passed,
  16 skipped, all with "steam-1.21 exe not available". The 16 are exactly the list in
  `tests/exe_tests.txt`: every test in `test_bindings.py` (7), `test_classdefs.py` (4) and
  `test_vtables.py` (5). `check_skips.py` fails on a skip the list does not name, a listed skip
  whose reason does not name its build, a listed test that runs without its exe or never runs,
  and a listed test that skips while its exe is present. It compares names, not a count, so one
  test starting to skip while another stops cannot cancel out.
- **Mutants, measured:** in CI 11 are killed and 3 are "not run" (forget `rcx` at calls, self =
  first cast, returns not compared): their tests all read the Steam exe. Each mutant names the exe
  its tests need (`needs`); "not run" is accepted only for those, and only where that exe is
  missing. With the exe (locally) all 14 are killed. The replay took 35 seconds.
- **Controls seen failing** on the replay: a hand-broken header (CCharacter's size), a stale
  header, a hand-edited `derived.md` (step 2); a new unlisted skip, an exe test taken off the
  list, a listed test renamed, a failing test (step 4); a `needs` mark removed (step 5).
- **Seen on GitHub (2026-12-14).** Green on `main` at `15029b7`, both jobs and every step
  (Python 3.14 in 52 seconds, 3.10 in 1 minute 55 seconds):
  https://github.com/Xernivev2/SoWSDK/actions/runs/49459361431. Red on the push of branch
  `ci-control/broken-header` (`2c9e84e`, CCharacter's size assertion changed by hand): both jobs
  fail at "Generated files are what the generator makes" with that step's error annotation, and
  the later steps are skipped: https://github.com/Xernivev2/SoWSDK/actions/runs/49459936309.
  Job logs need admin rights to read, so the counts above are known from the exit codes: on a
  runner without `local.json`, `check_skips.py` passes only when exactly the 16 listed tests skip,
  and the mutation check only with 11 killed and the 3 Steam-exe mutants not run.
- **Red on a pull request.** Pull request #1 from that branch: both jobs fail at "Generated files
  are what the generator makes" with the step's own annotation ("include/ or data/ differs from
  what python -m sdkgen headers / compare writes"), and the later steps are skipped:
  https://github.com/Xernivev2/SoWSDK/actions/runs/49466223179. The pull request was closed
  unmerged by deleting its branch.
- **Side by side (2026-12-21).** The mutation check had grown to 27 of the 29 minutes CI took (816
  mutants, one after another, under a 30-minute limit). `--jobs N` runs N at a time, each in its own
  copy, those that read an exe that is here one at a time beside them, the report in the mutants'
  order; CI uses 4. Every anchor is checked before the first run. 4 new mutants of the check itself.
- **In parts (2026-12-22).** With 1,618 mutants the job for `cc6215c` reached the 30 minutes again and GitHub
  cancelled it 27 minutes into the mutation check, every step before it green
  (https://github.com/Xernivev2/SoWSDK/actions/runs/51072511145). `--part K/N` runs every N-th mutant from the
  K-th on; the workflow's new job `mutants` takes parts 1 to 4 of 4 on a runner each, beside `checks`. A test
  holds the workflow's parts to 1..N of the N its command names, so no part can be left out unseen. 4 new mutants.
- **What fails is said in public (2026-12-22).** Part 3 failed on `f97572b` alone
  (https://github.com/Xernivev2/SoWSDK/actions/runs/51150492701); every replay of it passed, and the log needs a sign-in.
  LEAD: a text copied without its end was caught only where the heap held no zero behind it (with zeros there that mutant
  survives: seen). The test's `malloc` is filled now. A mutant that fails is an annotation, which anyone may read, and a copy
  that cannot be made is that mutant's error, no end of the check. 6 new mutants.
- **In eight parts (2026-12-24).** With 3,755 mutants part 4 of 4 reached the 30 minutes on `5fca9bd` and GitHub cancelled it,
  the other three done after 23 to 27 with no mutant surviving
  (https://github.com/Xernivev2/SoWSDK/actions/runs/51594697484). The workflow has eight parts now, and a test asks for
  more once a part would hold over 600 (`MOST_A_PART`). 1 new mutant.

### 0.2 Releases (DONE 2026-12-15, tag `v0.1.0` on `b9ee980`)

- `CHANGELOG.md` has the 0.1.0 entry. Tag `v0.1.0` and publish a GitHub release when the user asks.
- Done: the annotated tag `v0.1.0` is on `b9ee980`, the commit the 0.1.0 entry describes (its
  message is that entry), and the release "SoWSDK 0.1.0" was published on 2026-12-15:
  https://github.com/Xernivev2/SoWSDK/releases/tag/v0.1.0. Everything since is under
  "Unreleased" in `CHANGELOG.md`.
- From then on: Semantic Versioning. A minor version for each milestone item that changes headers,
  a patch for fixes. Renaming or removing a member or virtual is a breaking change: say so in the
  changelog.
- 0.2.0, Milestone 1, released 2026-12-18 when the user asked (tag `v0.2.0`, annotated, on the
  release commit; the GitHub release "SoWSDK 0.2.0"). Before tagging, everything was regenerated
  from both exes with the version raised, and only the version strings changed.

### 0.3 Contribution intake (DONE 2026-12-14, `382888f`)

- Issue forms in `.github/ISSUE_TEMPLATE/`: "Name a member" (class, offset, type, name, proof
  bindings, evidence, status, builds checked) and "Generator bug" (build, commit, command,
  expected, got, environment). Both ask the reporter to confirm the issue holds no game code or
  assets. Validated against the SchemaStore issue-forms schema: 0 errors, and a copy with one
  field's label removed is rejected.
- `.github/pull_request_template.md`: the working protocol above as a checklist.

### 0.4 A scan that fits any PC (DONE 2026-12-21)

- **Why:** a scan of one build took about 27 minutes and some 47 GB of memory, so only a PC with
  64 GB and nothing else open could regenerate the SDK or run the whole test suite. capstone's
  instruction object holds its full detail record, about 5 KB, and reads every field through ctypes
  each time it is asked; the scan keeps every block its walks read.
- **Built:** `sdkgen/insns.py`. A `Decoder` gives instructions with the fields the generator reads and
  the values capstone gives, their text and operands shared by every instruction of the same bytes; a
  relative branch and an operand relative to rip are kept without their number, which is put in
  where they lie. capstone decodes each distinct encoding once. Two searches over the whole code
  (`globalobj.py`: every jump to a place, every operand that reaches a global) ask an index built once
  instead of reading the code again each time; three others look for the encoding first.
- **Measured:** Steam 8 minutes 32 seconds and 3.7 GB at its peak, GOG 6 minutes 15 seconds and 3.2 GB,
  both at the lowest priority with the game open.
- **Checks:** every field against capstone's own, 0 differences over 200,000 random bytes and every 97th
  function of both exes in the tests, and over about 2 million instructions (every 7th function) once.
  Both builds' data came out the same as the old decoder's, but for 17 proof sentences of
  `arguments.json` that item 3.11's step 4 had changed since they were last written. 21 new mutants.
