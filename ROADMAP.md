# SoWSDK roadmap

Status as of 2026-12-21; last release 0.2.0. Work from the top. Each item states its
goal, its method, what it produces and the measurable checks that close it.

## Where `main` stands (2026-12-22; last release 0.2.0)

| Part | State |
| --- | --- |
| Classes: name, parent, exact size, constructor, destructor | 443 (433 concrete, 10 abstract) |
| Virtual tables with slot counts | all 433 concrete classes (item 3.2); 3 of the 10 abstract classes' tables, recovered from their descendants; a floor for all of the other 7; 394 slots declared, each on the class that introduces it, every class on its C++ base (items 3.3, 3.9) |
| Lua handlers decoded | 1,573 in 142 script classes; `self` proven for 1,085 |
| Lua helpers classified | all 50 that 5 or more handlers call, with the Lua type and C value of every fetch and push: 5 fetch, 35 cast, 6 push, 1 stack, 2 shared, 1 raises (item 1.2) |
| Stack effects across calls | 1,549 handlers determined, 0 off their declared results minus arguments; 1 never returns (items 1.2, 1.4) |
| Lua arguments | all 3,254 arguments of the 1,573 handlers traced to where they go (a call's parameter, a slot, a field, the result); none lost; each of the 56 slots a binding names receives every argument of its method (item 1.3) |
| Lua results | all 730 results of the 730 handlers that return one, with their Lua type on every path (730; the 116 a cast reads from its class's `None` are the userdata the class's registration stores there) and value (614); the C type of 1,115 of the 1,160 call results (by their uses, the function's other call sites in the exe, what the function returns, and what a callee they are handed to does with them; item 3.4 in progress) and 25 of the 39 members handlers use; every named slot whose result a handler uses has one (9 bool, 4 object), and 308 of the 400 bool results and 7 of those 9 slots are proven by the callee returning only 0 or 1 (item 1.4) |
| Lua internals | `docs/lua-internals.md`: 51 functions on both builds, the script classes' metatables among them, held to both exes by a test (items 1.2, 1.4) |
| Virtual functions named | 64 (56 by the Lua method that calls the slot, 8 by the very function a named slot holds, item 1.6): 51 signatures proven whole, 13 with proven parameters, none unproven; every proven override declared (1,068; the 326 slots no table decides listed) and slot 0 as each class's destructor; a call to any slot not proven whole warns (C4996) (items 1.5, 3.3) |
| Virtual functions without a name | 327: 114 signatures proven whole by the game's code, 114 with proven parameters, 99 open; 41 more callable since the calls on every object of a known class are read (item 3.11, step 7) |
| Non-virtual methods named | 744, each the one function a handler calls on self with every Lua argument it uses, or hands the list it pushes: 211 signatures proven whole, 526 with proven parameters and a result nothing uses, 7 unproven; listed in each class's header with both builds' addresses (item 1.7) |
| Free functions named | 23 on each build, each the one engine function a static Lua function's handler calls with every Lua argument, its other calls only keeping the Lua stack: 7 signatures proven whole, 8 with proven parameters, 8 unproven; declared in `include/sow/script/<Class>.hpp` (item 3.10, step 1) |
| The objects the game saves | 26, with 228 values by the names the game's own save code gives them: the Nemesis System's captains (25 flags of theirs too: dead, a spy, the player's), factions, events and gear, the quests' state, the player's inventory; 66 lists, 28 references and lists of them, 7 arrays, 16 linked lists' places and 10 objects' sizes that the code shows; 7 fields, and the functions behind 16 more names, by what the game reports (item 3.17); 11 pointers and 4 keys of the engine's classes lead to them; 4 reached from a global (`sow::saved::GetFactionMgr()`), in `include/sow/saved.hpp` (item 3.16); BUILT, NOT RUN in the game |
| Address IDs | 2,673 on each build, every one paired by name and held to its exe: 443 ClassDef records, 433 constructors, 433 destructors, 436 tables, 744 methods, 23 free functions (items 2.1, 3.10), and 77 constructors, 75 tables and 4 singletons' pointers of the classes the exe's texts name (item 3.12), the pointer to the game's database (item 3.15), and the ways in to 4 saved objects (item 3.16) |
| Classes outside the ClassDef line | 73 the exe's own texts name, with their size, table, slot count and constructor, and 4 singletons with the global that holds each (2 of them with a size), declared in `include/sow/named_classes.hpp`; 11 texts refused (item 3.12) |
| Address library | `sow::Init(module)` knows the running build by its PE header and fills one table; `sow::Address(id)` is one memory read; 737 non-virtual methods callable as members and 15 free functions in `sow::script` (items 2.2 to 2.4, 3.10); BUILT, NOT RUN in the game |
| Members named | 292 (143 by accessor rules: 88 the accessor's only effect on self, 32 of them through a leaf method; 20 the field their setter's method stores its argument in; 7 the one field their setter's method writes; 6 the field a virtual accessor's implementations return or store; 4 the field their method returns; 4 from what a setter's handler stores; 14 by two of these; an Is-predicate and its setter naming one subject; 145 by the property their class's reader fills them with, item 3.6, 4 of them quoted by the game's own messages, two of which take the source's name, item 3.12; 4 hand-named with re-checked proofs); 67 table pointers (item 3.1; 129 more are references'); 35 fields of what 8 members point to, in views, and 7 pointers they hang from that no one has named yet; 32 members their class's constructor fills through their address, the 30 no other rule declares declared `m_pUnk<offset>` pointers saying what it stores there (item 3.4) |
| Fields declared by offset | 4,231 with no name from any other rule, typed by what the classes' own functions do with them on both builds: 7,029 fields in 237 classes are proven so (3,446 pointers, 857 floats, 25 doubles, 410 integers, 147 flags, 2,144 of a proven width alone), and none of the 359 members already declared at one is contradicted (items 3.13, 3.14) |
| What the pointers point to | 2,395 pointers lead to 1,348 kinds of object, 42 of them of a ClassDef class (131 pointers); 10,818 fields of them on both builds; 604 views declared, 44 shared by several members (item 3.14); 302 are the references' in 107 classes, of 80 types, 259 of which say what they lead to (item 3.18); 11 lead to objects the game saves, whose structs they have (item 3.16); 145 more were a record's, which has its type's struct now (item 3.15) |
| Arrays in place | 47 in 32 classes and 42 in 22 kinds of object their pointers lead to, by the code that indexes or builds them, alike on both builds; 66 declared, 25 of them with a struct of their elements; the rest lie in objects the game saves (item 3.18) |
| Lists that grow | 486, of 185 types, by the functions that add to one or free it, run on made-up lists; alike on both builds; 448 declared `DynArray<T>`, 224 of them in 76 classes; what an element holds is known of 158; the other 38 lie in objects the game saves (item 3.18) |
| Fields named by the database | 113 members of classes and 131 fields of views and elements, by the one setting that fills each on both builds; 458 places so filled in all, 2 of them named by another rule too, by the same words (item 3.15) |
| The game's database | 3,137 types of record with 25,061 settings (11,325 of them links to other records), each with its name, type and default, and 400 enums with 3,793 values (`include/sow/enums.hpp`), as the exe declares them; every setting's hash is its name's; 10,603 functions on each build that return one setting (item 3.15) |
| The database's records as C++ | 3,137 structs with 41,029 functions, one to read and one to change each setting, and the count of each list; what they read of made-up records, 130,666 results, is right in every one, and so is what the game's own getters return of them, 21,994 calls on each build; 402 pointers lead to records, 381 of them of 168 types, and the elements of 37 lists (item 3.15); BUILT, NOT RUN in the game |
| Class census and method ownership | 5,513 class tables the code stores on Steam, 5,271 on GOG (all 436 ClassDef tables on both); 36,379 functions owned on Steam, 35,605 on GOG; 625 objects built in place inside ClassDef classes' objects and 62 second tables (MEASURED); 53 member pointers and 163 inner objects of ClassDef classes with one candidate class, and 9 objects along globals' paths handlers call methods on, LEADs; alike on both builds (item 3.4) |
| Steam / GOG agreement | 443 / 443 classes and C++ bases, 436 / 436 slot counts, 1,573 / 1,573 methods, 436 / 436 tables' destructors and entries, 255 / 255 classes' overrides, undecided slots and floors, 56 / 56 signatures, 744 / 744 non-virtual methods, 23 / 23 free functions, 26 / 26 saved objects with 228 / 228 named values, 17 / 17 places and 16 / 16 functions the game's reports name, 2,673 / 2,673 address IDs, 73 / 73 classes and 4 / 4 singletons the texts name, 7,029 / 7,029 fields' widths, kinds and signs, 1,348 / 1,348 kinds of object behind the pointers, 302 / 302 references, 89 / 89 arrays in place, 486 / 486 lists that grow, 3,137 / 3,137 types of record and 400 / 400 enums, 413 / 413 pointers to records |
| Decoder controls (Steam) | 0 / 1,915 fields outside class, 0 / 107 slots outside table, 0 / 943 result counts off |
| Tests | 1,468 passing (136 read the Steam exe and 33 the GOG exe, so CI skips them); 2,769 / 2,769 mutants killed |
| A full scan | about 7 minutes and 4 GB a build (27 minutes and 47 GB before item 0.4) |
| Continuous integration | Green on `main`: Windows with MSVC, Python 3.14 (item 0.1) |

## Priorities

Feedback on the 0.1.0 release (2026-12-15) from Nightswitch, a Shadow of War mod author: work on
the virtual functions first, their names and their arguments, and on member types after that. The
roadmap's order follows it:

1. Arguments and returns of the named virtual functions: items 1.3 to 1.5, with every limit they
   recorded closed, and item 3.9 (C++ bases, found while closing them). What their methods leave
   needs the types of the objects calls go through: item 3.4 comes first for it.
2. More virtual functions named: item 1.6.
3. Member types: items 3.4 (pointee types) and 3.6 (more naming rules), next after Milestone 1,
   before the address library (Milestone 2).

Third feedback (2026-12-17, Nightswitch): a handler gives its implementation's signature, read
off its pseudocode (GameBase:HasScriptTag: `lua_checkargs(..., 2, 1, ...)` gives two arguments,
self included, and one result; the fetches, taken in reverse order, give `const char*` then
`self`; `lua_pushboolean` gives `bool`), so the non-virtual methods Lua reaches can be covered as
the virtual ones are. Items 1.2 to 1.4 already read exactly this from every handler (the counts,
the fetches' and pushes' C types, the reverse order, each argument to its parameter);
`arguments.json` holds `bool HasScriptTag(const char*)` at `0x50035C` already. What it adds is
naming and emitting the non-virtual implementations: item 1.7, ahead of the rest, and with it the
address library's first IDs (items 2.1 to 2.4), since a non-virtual method is called by address.

Second feedback (2026-12-15, Nightswitch): the headers miss the virtual overrides. A class's table
holds its own function in each slot it overrides, so each class should declare those slots again,
with the destructor in slot 0. Measured before deciding, the route holds on both builds: the
overrides are the table entries that differ from the nearest ancestor's (1,257; GameBase's are
exactly the ones Nightswitch listed), and slot 0 of all 431 tables is a destructor. Item 1.5 adopts
both. The parameter and return types in the feedback were read by eye; the headers keep to proven
ones (GameBase's slot 0x18, `uint8 Unknown24()` there, is `SetVisible(bool)` by its binding).

## Working protocol (every item)

1. **Measure before building.** Read the engine code the rule is about, and write what was measured
   (addresses, counts) into the item before writing the rule.
2. **A rule ships with its failure.** Each new rule gets a test that fails without it and a mutant
   in `tools/mutants/`, which `tools/mutation_check.py` runs. A surviving mutant means the item is
   not done.
3. **Two builds.** Steam and GOG are decoded independently and must agree. A disagreement is a
   reader bug until shown otherwise.
4. **Green before done.** `python -m sdkgen all`, `python -m pytest`, `python tools/mutation_check.py`.
5. **Record it.** Update this file (status line and numbers), the README status table and
   `CHANGELOG.md`.
6. **Commit and push only when the user asks.**

Status words for items: TODO, IN PROGRESS, DONE (date, commit), BLOCKED (reason). Evidence words
for facts: MEASURED, IN-GAME CONFIRMED, LEAD, GUESS (see CLAUDE.md).

---

## Milestone 0: project hygiene (0.1.x)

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
  5. `python tools/mutation_check.py --jobs 4`, in four parts since 2026-12-22 (below).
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

---

## Milestone 1: signatures (0.2.0)

**Goal:** every named virtual gets proven parameter and return types, or a recorded reason why
not. `SOW_UNPROVEN_SIGNATURE` comes off a slot only when every parameter and the return are proven.

Items 1.1 to 1.5 and 1.7 are done. Their record, with what each measured, the limits it named and
the corrections that closed them, is in [docs/milestone-1.md](docs/milestone-1.md):

| Item | Done |
| --- | --- |
| 1.1 Slot guards | 2026-12-14, `5ef635a` |
| 1.2 Classify the Lua fetch helpers | 2026-12-15, `05072e2` |
| 1.3 Argument flow | 2026-12-15, `07e9dc0` |
| 1.4 Return flow | 2026-12-15, `f0d3f23` |
| 1.5 Emit signatures and overrides | 2026-12-15, `f69fc86` |
| 1.7 The non-virtual methods and functions Lua reaches | 2026-12-18, `011f0e7` (the static functions are item 3.10) |

### 1.6 Name more virtual functions (BLOCKED: the exe names no more but the 8 of 2026-12-20; names come confirmed in game)

- **Goal:** more of the 429 virtual slots the headers declare get names, each with evidence
  (56 are named now, each by the one Lua method that calls exactly that slot).
- **Method:** measure first which evidence reaches more slots: Lua methods that reach a slot
  through a helper rather than calling it directly, and strings an implementation passes (debug or
  log names). Each source becomes a rule only once it is measured on both builds.
- **Checks:** each rule with its own test and mutant; Steam / GOG agree on every name; the 1.1
  slot probe passes for every new name; the one-name-per-slot rule still holds along every
  inheritance line.
- **Measured 2026-12-17 (Steam): the binary names no slot beyond the 56.**
  - Lua methods: the 56 are every binding whose whole effect on self is one call through its
    table. The 74 that make one direct call on self call non-virtual methods: none is a thin
    wrapper around a slot (`mov rax, [rcx]; jmp [rax + k]`), none sits in self's own table (a
    devirtualized call; corrected 2026-12-20 by report A: since item 1.7's methods, CCharacter's Hide
    and ForceSetHidden are such wrappers of slot 0x20, SetHidden's, and ClearPlayAsFactionMemberNPC
    reaches self's own entry through a lone jmp, so their names conflict with SetHidden's and none
    names a slot). The 37 that call one slot besides other effects hand it none of the
    method's arguments and return none of its results: shared notification slots (slot 0x3 after
    seven setters, 0x2A after three of LightBase's). The 12 calls through an argument's table are
    the userdata payload's slot 1, no class's.
  - Strings: 195 of the 2,011 slot functions reference a string; none is a function's name
    (`Class::Method`): they name properties (`ShadowOpacity`, `ReachRadius`) and log formats.
    BaseClass's 32 implementations are default stubs (return 0, 1 or false, or `ret`).
  - So more names need evidence the binary does not hold as names: names confirmed in game and
    contributed with their proof, through the facts intake the hand-named members use, each
    re-checked against the exe for its class, slot and line (the method this item continues
    with); names from the engine family's public SDK can point at what to confirm, as LEADs.
- **Done 2026-12-17: the intake.** `facts/slots.json` takes a slot's name with its status, evidence
  and who confirmed it; `sdkgen/facts.py` (`check_slots`) refuses one on a class that does not
  first declare the slot, a name used again along the line or a class's name there, and one other
  than a Lua binding's for the same slot, and every error stops the build. An IN-GAME CONFIRMED
  name is declared `SOW_CONFIRMED_NAME` (calling it warns until its signature is proven); LEAD and
  GUESS ones are comments beside the `Unk_` declaration; `derived.md` lists them all. CONTRIBUTING.md
  and a "Name a virtual function" issue form say how to add one. The item is blocked on names
  people confirm in game; each one that comes in is checked and declared on the next generation.
- **Done 2026-12-20: 8 names by the very function** (`derive.slot_names`, `same_as`; from report
  A of a reverse-engineering survey the same day). A slot whose table holds, at that slot, the
  function a named slot's line holds there, a function no table holds at another slot (only one
  function sits at two slots on either build: slots 56 and 83, `_purecall`'s kind), has that name,
  and the named slot's signature, proven over its line (the same code): BaseLayerClass's and
  BrushBase's 0x18 to 0x1B hold BaseClass's SetVisible, GetVisible, Remove and RemoveFromWorld (both
  roots have BaseClass's size and 31 of its 32 table entries, all but the destructor, on both
  builds). Nothing claims the inheritance itself: no constructor chain of theirs stores BaseClass's
  table. The headers say whose function each is. 64 slots named (56 before), 51 signatures proven
  whole, 13 with proven parameters, alike on both builds. 5 new mutants.
- **Done 2026-12-20: the engine's contracts for five of BaseClass's slots, as LEADs** (report D of
  the survey, read again in both exes). The creation routine (Steam 0x1CD454 / GOG 0x371638)
  calls slot 0xC with the create params after `ClassDef::m_ConstructFn` (false destroys the
  object), slot 0x10 on every object it set up, slot 0xD where `ClassDef`'s byte at +0x28 is 1;
  the per-frame tick calls slot 0x12 when the +0xD0 countdown runs out; GameBase's 0x13 fires the
  script event `GameBase.OnModelStringKey`; every caller of the creation routine calls slot 0x15
  on what it made. The roles are MEASURED; the names the engine family's public SDK gives these
  contracts (OnPrecreate, OnObjectCreated, OnUpdate, OnModelStringKey, OnAllObjectsCreated) are
  LEADs, entered through `facts/slots.json` and written beside the `Unk_` declarations. The same
  reading corrects `ClassDef`'s +0x28: no property count (LithTech's `m_nProps`) but a byte the
  creation routine tests (`cmp byte [ClassDef + 0x28], 1`) before calling slot 0xD, 1 on 17
  classes (the world models), now `m_bCreateHook` and three bytes of padding; and it shows the
  creation routine copying the create params' +0x198 into the object's +0x50, the premise the
  property rule (item 3.6) had stated, now measured and pinned by a test on each build.

**Milestone 1 is done when** every one of the 56 named slots has a proven signature or a written
reason in `data/<build>/derived.md`, and the README status table says how many were proven. Both
hold since item 1.5; item 1.6 has named every slot the exe proves, and takes the rest as they are
confirmed in game; item 1.7 has named the 744 non-virtual methods Lua reaches. Milestone 1 is
complete (2026-12-18): released as 0.2.0.

---

## Milestone 2: address library (0.3.0)

**Goal:** a mod calls an engine function by a stable name on any supported build.

### 2.1 Stable IDs (DONE 2026-12-18)

- **Method:** IDs are names, never addresses: `CCharacter::GetHealth` for the implementation a
  handler reaches, `ClassDef:CCharacter`, `Ctor:NPC`, `VTable:NPC`. Steam and GOG are paired by ID:
  a pair exists only when both builds derive it from the same handler or record.
- **Produces:** `data/<build>/addresses.json` (ID to RVA), plus a report of IDs one build lacks.
  GOG's compiler inlines some functions that Steam keeps, so expect some.
- **Checks:** both RVAs of every pair are function starts in their exe's function table (`.pdata`,
  following chained entries); a mutant that pairs by address instead of by handler.
- **Done 2026-12-18** (`sdkgen/addresses.py`, `data/<build>/addresses.json` with the build's exe
  identity): `ClassDef:`, `Ctor:`, `Dtor:` and `VTable:` IDs for every class the build knows them
  for, and item 1.7's `Class::Method` IDs, 2,489 on each build (443, 433, 433, 436, 744), every
  one paired: a class's IDs by name, a method's by name and the Lua handlers that name it. A class
  ID only one build derives, or a method the builds name from other handlers, makes the builds
  disagree; a method only one names is reported (none now). Each ID is held to its exe (both
  builds): a method, constructor or destructor starts a function (a `.pdata` row's primary entry,
  or a leaf no row holds), a table's slot 0 starts one, a ClassDef record's first field points at
  the class's name, each in code where code is meant; a control of wrong IDs fails every check.

### 2.2 Tables and lookup (DONE 2026-12-18; BUILT, NOT RUN in the game)

- **Produces:** generated `include/sow/ids.hpp` (one constexpr per ID) and `include/sow/address.hpp`,
  where `sow::Address(id)` returns module base + RVA for the running build.
- **Rule:** always module base + RVA. GOG can move (ASLR), so a stored absolute address is wrong
  there.
- **Rule:** resolve once. A start-up call (`sow::Init()`, run once by the mod before it calls into
  the engine) detects the build (2.3) and fills one table of absolute addresses, which IDs index.
  `sow::Address(id)` is then a single indexed read. Before `Init`, or on an unknown build, the
  table holds nulls. The table is written once, before other threads read it, so a lookup needs no
  lock. A lookup that hashes, searches or reads the PE header on every call would make calling the
  engine's own functions slow, which is the usual argument for rewriting them instead.
- **Checks:** an assembly test that `sow::Address(id)` with a constant ID compiles to one memory
  read (no call, no loop); a test that a lookup before `Init` returns null; a mutant that detects
  the build inside every lookup.
- **Done 2026-12-18** (`sdkgen/emit_ids.py`): `include/sow/ids.hpp` has one constant per ID
  (`sow::ids::GameBase::HasScriptTag`, `sow::ids::VTable::NPC`: 2,489), an index for this version
  of the SDK; `include/sow/address.hpp` has each known build's RVAs in ID order (0 where a build
  lacks the ID), `sow::Init(module)` and `sow::Address(id)`. `Init` takes the game's module base
  from the mod (what `GetModuleHandleW(nullptr)` returns in the game's process), so the SDK
  includes no Windows header. Compiled, `sow::Address(sow::ids::GameBase::HasScriptTag)` is
  `mov rax, QWORD PTR g_address+off` and `ret`; a program run against made-up headers returns
  null before `Init`, on an unknown header and for an ID a build lacks.

### 2.3 Runtime build detection (DONE 2026-12-18; BUILT, NOT RUN in the game)

- **Method:** read the running module's PE header (TimeDateStamp, SizeOfImage and a hash of the
  header page) and match it against the known builds. On an unknown build every lookup returns null,
  and one diagnostic says which build was seen.
- **Checks:** a unit test with each known header; a test with an unknown header returns null.
- **Done 2026-12-18:** `Init` checks the MZ and PE signatures and matches TimeDateStamp and
  SizeOfImage (`sdkgen/builds.py`: Steam `0x5B7F5782`, `0x73FD000`; GOG `0x631BB422`,
  `0x2E3D000`, each held to its exe by a test). No hash of the header page: the Steam exe is
  protected, and what its protection leaves in memory is not measured; the two values already
  tell the builds apart. A known stamp with another size, a missing signature and a null module
  are refused; `sow::BuildName()` says which build `Init` found. Not yet run in the game.

### 2.4 Typed calls (DONE 2026-12-18; BUILT, NOT RUN in the game)

- `sow::Call<Id>(args...)` only for IDs whose signature milestone 1 proved; the rest are addresses
  only.
- **Status after milestone 2:** BUILT, NOT RUN until a mod using it runs in the game (milestone 4).
- **Done 2026-12-18:** each class declares the non-virtual methods item 1.7 names as members that
  call through the running build's address (`this` first, as the x64 ABI passes it): 737 of 744.
  One whose return type is unproven is declared `void` and marked `SOW_UNPROVEN_RESULT`, as a
  virtual's is (a caller may ignore rax); the 7 with an unproven signature, and any named as a
  virtual along the class's line (a member of that name would override it; none now), stay
  comments. Compiled, `g->HasScriptTag(t)` reads its address once and jumps through it.
- **Corrected 2026-12-18 (a code review):** a call went through its address unchecked, so before a
  successful `Init` or on an unknown build it jumped to address 0. Each call now tests its address
  and, where it is null, calls `sow::OnUnavailable(id)` (a mod's handler: log, throw) and then
  `std::abort`; a method is declared only where every known build has its address (`everywhere`).

**Milestone 2 is built (2026-12-18):** a mod calls an engine function by a stable name on either
supported build. Every item is BUILT, NOT RUN until a mod using it runs in the game (milestone 4);
tagging 0.3.0 is the maintainer's call.

---

## Milestone 3: coverage (continuous; each item a minor release)

### 3.1 Second tables (DONE 2026-12-17)

Done; its record is in [docs/milestone-3.md](docs/milestone-3.md): 168 members `m_pTable<offset>`, each an object built in place or a second table.

### 3.2 The two classes without a table (DONE 2026-12-17)

Done; its record is in [docs/milestone-3.md](docs/milestone-3.md).

### 3.3 Abstract class floors (DONE 2026-12-16, `c401419`)

Done; its record is in [docs/milestone-3.md](docs/milestone-3.md): 3 of the 10 tables recovered, a lower bound for 6 more.

### 3.4 Pointee types (IN PROGRESS)

The class behind a member pointer (`m_pCombat`, `m_pInventory`). Find the code that stores into the
member (an allocation of a known size, then a constructor that stores a table). If that table has
RTTI (1,486 classes in the binary do; the ClassDef classes do not), its name is the pointee's class.
Then name the pointee's members through the paths bindings already record: GetHealth reads
`[[self+0x26A8]+0x42C]` as a float.

Comes before item 1.6 (2026-12-16): the limits of items 1.4 and 1.5 leave what needs these types.
177 call results whose uses hand the value on (125 of them the object slot 13 of `0x26FF058`
makes); 92 bool results whose callee returns a byte read from memory, and HasTag's and
AttachObject's implementations; the return types of 37 named slots, whose 81 implementations not
read as void call through member objects' tables (35), use rax as scratch (30) or end in calls not
read whole (16). The method: the class of each object a member holds (every store into the
member, as `sdkgen/globalobj.py` reads a global's), the objects calls return (a constructor or a
factory builds them), and from them the functions those calls reach and the calls through each
slot elsewhere in the exe, whose uses of the result decide the rest.

- **Measured 2026-12-16 (Steam):**
  - RTTI: 1,513 tables have a Complete Object Locator before them (x64: signature 1, its own RVA
    at +20; 1,453 type names, 1,452 tables at offset 0). None of the 443 ClassDef tables does. The
    RTTI tables hold 5,586 functions, most of them Havok's and the engine's containers.
  - The ClassDef constructors fill no member with a new object: their stores into `this` are 240
    tables and 40 constants, and they build 18 objects in place (11 with a table, none with RTTI).
  - The members the bindings reach are filled at run time. CCharacter's `+0x26A8` (GetHealth reads
    `[[self + 0x26A8] + 0x42C]`) is the pointer at `+0x20` of a 0x28-byte object CCharacter's
    constructor (`0x44209C`, which NPC's and CPlayerObj's call first) builds in place at `+0x2688`
    with `0x2E20F0`: a table, a list link at `+8`, its owner at `+0x18`, the pointer cleared
    (corrected 2026-12-18: the two stores this note named, `0x1B51224`'s and `0x1B52918`'s, are
    another class's; see below). `0x17DC5E8`, which GetHealth calls with its `self` (corrected
    2026-12-17: the member is read one call down, in `0x72DD30`), is in no RTTI table, and neither
    are its two callers.
  - So the method is refined: a member's class and type come from the owner class's methods (the
    functions in its table, and those called with its `this`), each access `[this + off]` read as
    item 1.4 reads a value, and from the table the pointee's methods call through and the
    constructor of the objects stored there where a store is reached; RTTI names the pointee where
    its table has a locator.
  - Our own class identity, since RTTI names so few: a table some code stores at `[x + 0]` (a
    `lea` of it, then `mov [x], r` with the register unchanged in between) is a class's. Steam
    has 5,513 such tables, GOG 5,271: all 434 ClassDef tables on both, 1,186 / 1,105 with RTTI,
    3,893 / 3,732 with no name (2,711 / 2,592 of them under ten slots). The builds differ, not the
    reader: Steam's main code holds 114 RTTI classes GOG lacks (WB's `hydra` online layer), GOG 91
    Steam lacks (`CAssertWin32Mgr`, `CrashParams`, some `std` exceptions), and Steam's DRM wrapper
    stores 106 tables more.
  - A member is not always stored by its offset, and an offset is not always the member
    (corrected 2026-12-18). CCharacter's `+0x26A8` is set by `0x11CD9C`, the in-place object's
    set (it unlinks the object, clears the pointer and calls `0x18D8D0` with the new one), handed
    `this + 0x2688` and what `0x1161CFC` returns: an object it allocates from a pool (`0x2A34E58`)
    and constructs with `0x15CC30`, which stores the table `0x1F995E0` (step 2's LEAD for the
    member) and writes `+0x428`, `+0x42C` and `+0x4A0`, the fields GetHealthMax, GetHealth and
    IsAlive read. `0x3F9B1C` does it, at `0x3F9C58`; `0x19BE02C` calls it and `0x72DD30` on one
    object. The stores a displacement scan finds at `[x + 0x26A8]` (`0x1B51328`, `0x1B529CA`) are
    not CCharacter's: they are a 0x26C8-byte class's outside the ClassDef line, whose constructor
    `0x1B51224` only `0x17C31E8` calls, after allocating 0x26C8 bytes (stored at `+0xAA8` of the
    object `0x17C4550` runs on), with eight owned pointers at `+0x2688` to `+0x26C0`. A store
    counts for a member only where its base is an object of the member's class (step 2's
    ownership). `0x17DC5E8` is a CCharacter method (its other caller is handed a character): it
    calls `0x72DD30`, which reads `[this + 0x26A8]` and returns the float at `+0x42C` of the
    object there.
  - The 40 named slots with an unproven return type are mostly setters whose implementations end
    in a call through a member object (a reference-counted pointer's release, `0x341B9C`, calls
    slot 5), which a void function and one that returns that call's value read alike; and the
    object an argument's userdata gives through slot 1 of its payload's table is built by the
    userdata maker's callers, not the maker.
- **Method, in four steps (each measured, tested and committed):**
  1. The class census: every table the code stores, its slots, kind, RTTI name and the
     functions storing it (constructors and destructors), in any code section that holds
     functions. DONE 2026-12-16 (`sdkgen/census.py`): the counts above, every ClassDef table
     among them on both builds.
  2. Method ownership: a function's classes, from the tables holding it, the tables it stores at
     its own `this` (constructors and destructors), and the calls made with a method's own `this`
     (or a copy of it); a member `[this + off]` or an object inside `this + off` handed to a
     function is an object of the classes that function is a method of, and of the class it
     builds where it stores a table at its `this`. DONE 2026-12-17 (`sdkgen/methods.py`,
     `members` in `arguments.json`, all LEADs): the spread reaches its fixpoint on both builds
     (36,648 functions owned on Steam, 35,837 on GOG, each read once, about four minutes a
     build). 106 member pointers of ClassDef classes are handed to owned functions, 51 to one
     class's (12 a ClassDef class: `WorldCameraFocusPoint + 0x120` a WorldCamera,
     `CombatProjectile + 0x298` an NPC, `MapMarker + 0x148` a NavMarker, `NPC + 0x20B0` a Quest;
     39 an unnamed one); 290 objects inside them, 153 of one class (all unnamed), 130 of those
     named by the constructor or destructor called on them. Steam and GOG agree on all 396. Two
     traps found on the way (both tested): evidence from several methods is pooled before it is
     weighed (the first method read decided whether an inner object was built, in an order that
     differs between builds), and leaf code (no .pdata row) holds the stores its own flow reaches
     from a call's target, not those after the nearest entry (any byte E8 reads as a call:
     GOG's FireProp destructor calls 0x1BACE8, whose store a false entry at 0x1BACEB reaches
     too). Rows with several candidates are kept as counts by kind: a function nearly every
     class's methods call with their `this` is a method of thousands (Steam's `0x8C4370`, a jump
     to `0x1B0444`, of 3,465 classes).
  3. Members: the class each member pointer holds, from the stores into it in its owner's (and
     sub-objects') methods of an object a constructor builds, and the methods called with it as
     `this`. DONE 2026-12-17 for what the code shows directly (`members` in `arguments.json`):
     - Measured first (Steam): the 3,418 methods of ClassDef classes store into 5,249 members.
       4,202 get only constants (constructors clearing them), 292 the object itself, 333 a call's
       result, and 213 a class table: 2 hold an object a constructor builds on fresh memory. So a
       member pointer's class comes from what is called on it (step 2) and what the calls stored
       there return (step 4), not from constructors.
     - A table a method stores at `this + off` builds an object of that class in place there
       (`built_in_place`, MEASURED): 213 places inside ClassDef classes' objects on each build, 11
       with one table, 202 with two (a constructor that inlines the object's base constructor; which
       is the object's class the order of stores does not say, a destructor storing them the other
       way round). 94 more stores put a table no census holds (a class's second table, multiple
       inheritance: item 3.1) and 8 plain data. Method for the 202: the base among two tables is the
       one every function that builds the other also stores (abstract.py's rule); it decides 20 of
       them on Steam, the rest need the constructors of the object's own class read.
     - Handlers make no direct call on a member of their self (0 of 1,573 on Steam): the members
       bindings dereference are reached inside the methods they call, which step 2 reads
       (GetHealth calls `0x17DC5E8` with its self; `0x72DD30`, one call down, reads `+0x26A8`).
       They do call methods of what globals hold (`globals`, LEADs): 129 calls in 104 handlers, on
       the object a global holds, one along its members (`[[0x26FFAA8] + 0x6C68]`, Faction's), or
       one inside either (a constructor called there names it). 6 such objects are handed to owned functions, 1 to one
       class's: the global `0x26FFA98`'s object, whose class the calls name as the table its
       constructor stores (`0x1F65D70`, 40 slots), read independently by `globalobj`. The globals
       the bindings read now include those: 25 on each build (19 before).
  4. Use: a call through a member of known class reaches that slot's functions (implreturns,
     argflow), and calls through `this`'s table in a class's methods give each slot evidence from
     its callers. Measured 2026-12-17 (Steam), before building it:
     - Of the 318 slot functions whose return implreturns does not decide, 131 stop at a call
       through a pointer (in 70 functions); by the code before each such call, 28 of those go
       through a member's table, 24 through another object's, 16 through this's (lost through a
       copy the reader does not follow), the rest through registers no load explains. A member
       of one candidate class is a LEAD (step 2), so what it decides is a LEAD too, and the
       headers take only proven types.
     - Of the 333 members a method stores a call's result into, 8 hold an object the called
       function builds on fresh memory (a factory: MEASURED); for 303 what the callee returns is
       not followed (getters and lookups, through further calls).
     - So a member's class is MEASURED today where an object is built in place there (item 3.1)
       and where a factory's result is stored; the rest comes from a type propagation over the
       whole program, a fixpoint over two kinds of fact: each member's classes (what its stores
       hold, what is called on it) and each function's returned class (what its returns hold, a
       member read included). It is this item's remaining work; item 1.6 comes first by the
       priorities above.
     - Measured 2026-12-18 (Steam), the propagation built as a measurement over every owned
       function (31,873 read, about four minutes): what each returns at its `ret`s (a factory's
       object, `this`, a member of `this`, another call's result, null) and every 8-byte store of
       a register into `[this + off]`, to a fixpoint (two rounds). 6,290 functions return one
       class, 420 of them a ClassDef class's; but of the 770 members of ClassDef classes their
       methods store into, 20 hold one class, 18 of them the owner's own (a back pointer, through
       `this`: a LEAD) and 2 an unnamed class a factory builds. The members bindings reach are
       filled through their addresses, which the propagation does not follow: CCharacter's
       `+0x26A8` lies in an object built in place at `+0x2688`, whose set (`0x11CD9C`) is handed
       that object's address and the object `0x1161CFC` builds (above). The class of 0x26C8 bytes
       that shares the offsets fills its own eight pointers the same way, through their addresses:
       `0x1B51E8C` hands each a factory's object (`0x1B5118C` allocates 0x88 bytes and constructs
       them with `0x184A09C`) through a frame slot and a move assignment (`0x1B51654`). (Corrected
       2026-12-18: this note had taken that class's members for CCharacter's.) The method goes on
       there: a member that a call handed its address, or the address of the object it lies in,
       sets to an object a factory builds holds that factory's class (the factory's own store of a
       table names it), where every store into it is found.
- **Done so far (2026-12-16), each rule with a test and a mutant:**
  - A push is a use of what it pushes whether the handler returns that slot or a later pop or
    guard drops it: the 125 Serialize handlers push the object slot 13 of `0x26FF058` finds by
    name, then their guard keeps only their argument (the guard's destructor `0x407F68` cuts the
    stack to its results from the bottom). Those results are `BaseClass*`, as the object push
    `0x4079FC` takes.
  - A result the handler only hands to a direct call takes the type the callee's own uses of that
    parameter prove, read as wide as it is handed (one only forwarded to a call through a pointer
    proves nothing): 7 more, all `void*`.
  - 1,115 of the 1,160 call results have a C type (983 before). 45 remain: 11 in `xmm0` handed to
    a call through a pointer, 10 the object an argument's userdata gives through slot 1 of its
    table, 5 what a call left in a frame area, the rest handed to callees whose uses of the
    parameter prove nothing, or compared as pointers.
- **Done 2026-12-18: what members point to, seen through their fields** (`sdkgen/pointees.py`, the
  views the headers declare). A member pointer whose fields Lua accessors reach through it gets a
  view of the object it points to, nested in its class: those fields at their offsets and nothing
  else, so no size and no way to make or copy one, and every other offset Lua methods reach
  through the member as a comment. A field is named by a getter whose whole effect on self is
  reading the member and that field (the value it pushes, typed by its uses), a setter storing its
  Lua argument there, or a getter whose method returns it or a setter whose method stores its
  argument there (item 3.6's paths). On both builds, alike, 27 fields in 5 views: CCharacter's
  `m_pCombat` (+0x26A8) points to a `CombatView` with the health, its maximum and its fraction
  (`m_fHealth` +0x42C, `m_fHealthMax` +0x428, `m_fHealthPct` +0x430), the dead flag
  (`m_bIsDead` +0x4A0), `m_bCanGainMenaceXP` (+0x4A6) and the XP level (`m_nXPLevel` +0x568);
  NPC's +0x2CE8, which no one had named, is declared `m_pUnk2CE8`, a pointer to an `Unk2CE8View`
  with four records its getters push or its setter stores (FAStage +0x110, RemovalPolicy +0x788,
  DisptachConfig +0x7A8, SpawnSet +0x878), the flag IsDispatched's method returns (+0x921) and
  those SetCanGiveUpOnPlayer (+0xCBD) and SetPathfindingVIP (+0xFF0) store; QuestRelay's +0x140
  (11 fields, a quest's: the records its getters return, the failure reasons and flags its setters
  store),
  Quest's +0x210 (2) and DynamicObjectGroup's +0x188 (1) are declared the same way. 19 new
  mutants.
  - Measured on the way (Steam): NPC's constructor fills +0x2CE8 itself, through its address:
    `0x49CB20` allocates 0xFF8 bytes, constructs them with `0x45F354` and stores the object there
    (the view's fields all lie below 0xFF8), and `0x49C3F0` does the same at +0x2D08 (0xA8 bytes,
    constructed with `0x49C428`, given the NPC). Where every store into a member is such a
    constructor's, the view gets its class's size and identity: the method's next step.
- **Done 2026-12-19 (measured 2026-12-18): what a class's constructor stores in a member through its address**
  (`sdkgen/fills.py`, `filled` in `arguments.json`'s members). A ClassDef class's constructor (the
  function its ClassDef record's constructor reaches that stores the class's own table at the
  object's start: the end of the vtable reader's `ctor_path`, which follows rcx across calls)
  hands `this + off` to a filler whose every write over its own first 8 bytes is a store of zero
  or of one object (what a builder returned, called on the memory the allocator returned for a
  constant size), which writes through no pointer the walk lost and hands its `this` to no call;
  the object is read as a global's is (the same value, the same table at its start:
  `globalobj.table_of`). A fill counts for the class only where the member lies wholly in its own
  part, past its C++ base. 32 members on each build, alike, in 14 classes, none refused; 11 of the
  objects have a table at their start, none named by RTTI. NPC's constructor fills 14, +0x2C70 to
  +0x2D30 (+0x2CE8 with the 0xFF8 bytes `0x45F354` builds on Steam); CinemaPlayer's (`0x19CD998`,
  which stores its table through rcx kept across its base's constructor) fills +0x170. The headers
  declare the 31 no other rule declares as `m_pUnk<offset>` pointers that say what the constructor
  stores there on both builds and keep the Lua methods reaching them; `m_pUnk2CE8`, which a view
  hangs from, says so too; `derived.md` lists each. What is MEASURED is that store, an event of the
  construction: nothing after it is read, in the constructor or elsewhere (any code holding the
  object can store into the member: CWorldUICollectible's +0x1D8 takes another holder's object by a
  move assignment, `0x184FE84` on Steam), so no size or type is claimed. Measured first (Steam): a
  walk proves 10 of the 32 set by nothing but their fill and zero in their class's methods and the
  calls handed an address at or below them; 22 meet a call through an in-place object's table
  (NPC's +0x2100) or a move assignment. A code review found, before this landed, destructors and
  other classes' constructors counted as the class's (any function storing its table), writes over
  the member the filler rule did not read, a third fill of a refused member crashing the reader,
  and the Lua leads of the declared offsets lost: each fixed with its test. Next: those calls'
  implementations through the in-place objects' known tables, and the moves followed to their
  sources, toward the members' classes.

- **Done 2026-12-19: the value walk keeps what a call leaves** (`sdkgen/registers.py`, read by
  `globalobj.values_before`). The walk that follows `this` through a function (ownership, the
  objects built in place, the fills, the globals) dropped every volatile register at a call, the
  ABI's rule; MSVC's whole-program optimization keeps using one the callee leaves, and 159 of the
  433 classes' constructors store their table through the rcx they keep across their base's
  (BaseClass's and GameBase's among them), so none of them was seen building its class. It now
  drops a register at a direct call only where the callee is seen to write it on a path that
  returns (the argument walk's reading, `clobbers`, moved into one module both walks share), and
  every one at a call through a pointer. All 433 constructors are seen; on Steam 490 more
  functions are owned (36,379; GOG 35,605) and a table is stored at 320 more places inside
  ClassDef objects (687: 625 objects built in place, 62 second tables; 178 places already read
  show more of their chain), so the headers declare 28 more table pointers (196) and lose or move
  no member. One more global is resolved (6 of 25): Steam's `0x26FFB08`, a singleton whose
  constructor (`0x1889674`, 0x860 bytes, a table of 3 slots) stores its own `this` there after
  two calls to a leaf that writes only through rcx. Steam and GOG agree. 3 new mutants.

### 3.5 RTTI classes (TODO)

The 1,486 RTTI-named classes (components, managers, Havok) as a second family of headers. Sizes
come from their allocation sites; tables from RTTI. Separate namespace or folder.

- **Measured 2026-12-18:** Steam has 1,486 RTTI classes (1,485 with a primary table), GOG 1,391;
  1,341 on both, with the same bases at the same offsets for all but one; 62 use multiple
  inheritance, none virtual inheritance; 661 plain names, 473 in namespaces, 352 templates. None
  is the game's own: 897 are Havok's, 187 WB's online layer (`hydra`, `apiframework`), 190 the
  C++ runtime's, and the rest Havok's own tests and anonymous helpers. The game's classes (the
  ClassDef line) carry no RTTI. So this family serves a mod that works with Havok physics or the
  online layer; for Shadow of War's own objects, items 3.4 and 3.6 come first. The records give,
  per class, its bases and their offsets (the class hierarchy descriptor) and its secondary
  tables; sizes come from allocation sites as for the globals' objects.

### 3.6 More naming rules (IN PROGRESS)

Each with its own mutant: getters that convert on the way (`cvttss2si`); Get/Set pairs on paths;
Is-predicates that test one bit (`test` / `bt` masks) as named bit flags.

- **Measured 2026-12-17 (Steam):** of the 521 accessor-named bindings with a proven self, 128 touch
  one field of self but also call a function on self, which the accessor rule refused. 41 of those
  calls (alike on GOG) go to a leaf method: no branch, no call, one access to `[rcx + off]`, either
  that field read into the result (or a flag byte's truth: `xor eax, eax; cmp byte [rcx + 0x16C],
  al; setne al`, AINodeAbstract::GetEnabled's) or the argument stored there (`mov [rcx + 0x1C0],
  rdx`). The rest branch on, call on through a member, or compare with a constant other than zero
  (CCharacter:IsFactionMember's `!= -1`); a wider field's truth (`cmp qword ..., 0`: a pointer
  tested for null) names no flag.
- **Done 2026-12-17: accessors through a leaf method.** The binding reader records each call that
  is a leaf (`leaf` in a binding's row of `bindings.json`: `r:0x16c`, `w:0x1c0`;
  `bindings.leaf_access`), and the accessor rule accepts a call when it is a leaf touching the same
  field: 27 more members (98 by the accessor rule, 71 before); 39 cite a leaf, the other 12 getters
  joining the setter that already named their field. One field two accessors name differently stays unnamed
  (AISpawnVolume's +0x18C: `m_bEnabled` and `m_bIsEnabled`; a rule that reads Is-predicates
  as their subject would name it: done 2026-12-19, below). Steam and GOG agree.
- **Done 2026-12-18: a getter names the field its method returns** (`sdkgen/retpaths.py`, `path`
  on each function in `arguments.json`, `derive.accessor_members`). What each method item 1.7
  names returns is read as loads from `this` through its own code and the calls it makes: a
  conversion on top (`cvttss2si`), a flag byte's truth (`setne` after a compare with zero; a
  `sete` inverts it and names nothing), and constants on other paths as defaults
  (CCharacter::GetHealth returns 1.0 where its member is null). It is read in the register the
  method's handlers read its result from (implreturns, where it names one, agreeing): a value a
  function leaves in a register its callers do not read is no result (NPC::IsFleeing returns 0 or
  1 in eax from a compare of the float it leaves in xmm0; nine setters leave in rax the member
  they write through; CCharacter::GetHealthPct returns in xmm0, its handler's register, the float
  at `[[this + 0x26A8] + 0x430]`, while rax still holds the member). 51 of the 744 methods return
  such a path on both builds, alike: 47 a field of `this`, 4 a field through a member. A getter whose method returns one field of `this`, or a
  flag byte's truth, names it whatever else its binding touches: 3 more members (101 by the
  accessor rules, 98 before): CCharacter's `m_pMount` (+0x2578) and `m_pRider` (+0x25A0),
  ResurrectionPoint's `m_bEnabled`. Whether a wider field is nonzero names nothing, as with the
  leaf rule (AIStimulusEmitterPersistent::GetEnabled returns `[this + 0x140] != 0`). The 4 through
  a member (`[[this + 0x26A8] + 0x42C]`, CCharacter::GetHealth's float) are listed in
  `derived.md`, and declared in the views of what their members point to (item 3.4). 18 new
  mutants.
- **Done 2026-12-18: null checks, truths by branches, and setters** (`sdkgen/retpaths.py`,
  `sdkgen/storepaths.py`). A register a 64-bit test finds zero is the constant 0 on the branch
  that says so (CCharacter::GetXPLevel returns its member itself where it is null). A field's
  truth is also returned by branches: a jz or jnz after a compare of a field with zero gives each
  branch its condition, any other conditional branch makes them not known, paths that meet keep
  the conditions all of them have (more than three are not known), and a function returning 1
  only where the one field it tested is nonzero (null checks of the pointers it is read through
  aside) and 0 everywhere else, with some 0, returns that field's truth (CCharacter::IsDead's byte
  at `[[this + 0x26A8] + 0x4A0]`; IsAlive's opposite names nothing; `flag && m_p->Check()` names
  nothing). Returns are read from each block's state once every path into it has met. 63 methods
  return a path on both builds, alike: 47 a field of `this`, 12 through a member, 4 further in.
  Where a method stores its arguments (storepaths): each store of what a parameter register held
  at entry (whole, widened or its low part; still itself on both branches of a test for zero) at
  a path from `this`, through the callees a direct call or a jump hands it to; the frame is
  followed (rsp from entry, frame pointers made from it, spills reloaded). One handed to a call or
  jump it cannot follow (through a pointer), as a first parameter, on the stack or in a frame area
  a call is handed, or stored through a pointer no path explains, goes somewhere not known. Each
  Lua argument is read in the register its call sites hand it in. A setter whose method stores
  its Lua argument at one field and nowhere else names it: 41 methods store a Lua argument so
  (the first: 27 at a field of `this`, 10 through a member, 2 further in); the others hand it on
  too (AINodeSet::SetEnabled also calls each child's SetEnabled with it), and their fields keep
  their getters' names alone. 16 more members (117 by the accessor rules, 101 before), typed as
  the binding rule types a write, and 3 members gain a setter's proof, each proof cited with its
  own rule's reason. A setter never renames a field the other rules name (WorldCameraController's
  +0x138 stays `m_bIsEnabled`, its SetEnabled's method aside) nor takes a name they give another,
  and a proof's binding touches what its named method returns or stores
  (`facts.add_method_reach`): Quest's `m_nNavMarkerTarget` is named by SetNavMarkerTarget, whose
  binding only calls the method that stores there.
  Members of `this` keep the binding rule's types (an integer unless dereferenced) where views
  take the accessor's C type: Quest's `m_nNavMarkerTarget` (+0x468) is the pointer QuestRelay's
  view of its +0x140 calls `m_pNavMarkerTarget`. Next: a setter whose method stores a converted
  argument (`setne`: WorldCameraController's +0x120 object) and getters reading a bit of a field.
  51 new mutants. Two code reviews of the change found eleven faults before it landed, each fixed
  with its test: an indirect tail jump; argument values lost at a zero test, a spill, a `movzx`, a
  vector move, a conversion or a meet; branches not read; the Lua argument taken for the first
  parameter or passed converted; merged evidence; a setter taking a name another field has; a
  byte tested in a wider register over stale bits; a view field before the object's start.

- **Done 2026-12-19: an Is-predicate and its setter name one subject** (`derive._subject`,
  `derive._one_name`). Names that differ only by an Is-predicate's `Is` (followed by a capital:
  Island keeps it) and, for a byte, by `b` or `n` (the prefix the name's words choose) name one
  thing: the field keeps the Is form where the rules give one, so no name already published
  changes, and one subject naming two fields names neither, as one name does. AISpawnVolume's
  +0x18C, which `m_bIsEnabled` and `m_bEnabled` had left unnamed, is `m_bIsEnabled` (122 members
  named, 118 by the accessor rules); ResurrectionTower's `m_bIsActive` and WorldCameraController's
  `m_bIsEnabled` gain their setters' proofs, refused before. 5 new mutants.
- **Measured 2026-12-19: bit flags have no case yet.** No handler of a method with a proven self,
  and none of the 744 named methods, returns the truth of one bit (a `test` or `bt` of a single
  bit, then a `setcc`): of the three single-bit tests in their straight-line code, two choose a
  branch in Prop's size code and one in a Quest job's; the Is-predicates read whole bytes. The
  rule waits for a case (deeper in the calls, or confirmed in game).
- **Done 2026-12-19: a bool's truth, and one field in each object** (`sdkgen/storepaths.py`,
  `arguments.stored_paths`). A setter may store its bool as `setne` makes it after a test of it
  for zero (`test dl, dl; setne al; mov [r8 + 0x2A], al`): read with truths, for a bool argument,
  that is the argument itself (a bool is 0 or 1), followed as the argument is. Any other value made
  from its flags (`sete`, `setg`, `cmovne` on its test), and an int's truth, is not its value,
  neither stored nor somewhere it goes: CPlayerObj::SetSpectatorInvisible hands `!bInvisible` to a
  call and Quest::SetCanAwardItems a log string its bool chooses, and both still name their fields
  (a first reading that counted such values as the argument going somewhere unknown lost seven
  such setters). A method's stores are kept one path in each object it reaches (`this`, or what a
  path of members leads to), two fields of one object naming neither: WorldCameraController's
  SetEnabled and SetAllowHints store their bool at +0x138 and +0x139 and its truth at +0x2A and
  +0x2B of what +0x120 points to; NavMarker::SetQuestRecord stores its record at +0x208 (through
  the object built in place at +0x120) and at +0x2C8 of what +0x180 points to. On both builds,
  alike: 42 methods store a Lua argument so (41 before; 28 fields of `this`, 13 through a member, 2
  further in), 3 of them in two objects; 30 fields in 7 views (27 in 5), the new two views hanging
  from `m_pUnk0120` and `m_pUnk0180`; `m_nQuestRecord` gains SetQuestRecord's proof; no name
  changes. Found on the way: retpaths kept a compare's flags across `add rcx, 8` (it reads the add
  as an address and returned before forgetting them), so a setne after it read the old truth;
  fixed, nothing the exe holds changed by it. 11 new mutants.
- **Done 2026-12-19: the one field a setter's method writes** (`sdkgen/writepaths.py`, `written`
  in `arguments.json`'s functions). A setter whose method's only write to its object is one field,
  of a value made from its Lua argument by data flow (a branch it chooses makes nothing of it, so a
  dirty flag set on one is not named), names that field where no stored argument does:
  AINodeAttract's and AINodePatrol's SetMovementSpeed store at +0x2B0 and +0x2DC the speed their
  string names (`m_nMovementSpeed`). The walk notes every write at a path from `this` with the
  parameters its value is made from (a call's result is made from what its callee reads:
  argcallees' `param_reads`), follows a callee handed `this` in rcx, and makes the writes not
  known where `this` reaches a call any other way or a write goes through a pointer it does not
  know (PREMISE: what a method is handed or a call returns is another object). Measured on the way:
  the return, stored and write walks dropped every volatile register at a call, while Steam's
  Quest::SetCanAwardItems keeps its `this` in r10 across its log call (GOG's in rbx), so the builds
  disagreed; they now keep what a callee leaves (`registers.clobbers`, as the value walk does since
  item 3.4's change), and agree. On both builds, alike: 27 methods write one field so; 58 store a
  Lua argument (42 before: arguments kept in registers across calls that leave them reach their
  stores); 64 return a path (NPC::IsInfighting's, through +0x2CE8, is a wide field's truth and names
  nothing); 130 members named by the accessor rules (118 before), 8 by the new rule alone, among
  them `m_nGore` (+0xCC, BaseClass, GameBase:SetGore), `m_nPersonality`, `m_bScriptEnabled`, and
  the NPC flags `m_nBlockMountedBehavior` and `m_nNeverSimulate`; 35 fields in 8 views (30 in 7):
  NPC's +0x2CE8 gains four and +0x2CF0 a view with `m_pPerceptionOverride`. Withdrawn:
  CCharacter's `m_nOverrideNavMarkerCharacterStates` (+0x23A0): its setter tail-jumps to
  `0x10AFB0`, which forwards rdx, still the argument, to a call through a pointer, so the walk no
  longer proves the field is where the argument goes. 23 new mutants.
- **Done 2026-12-20: members named by the property their class's reader fills them with**
  (`sdkgen/propnames.py`, `properties` in `arguments.json`; from a reverse-engineering survey of the
  same day). A placed object reads its settings from its property record (`[this + 0x50]`, or
  `[create struct + 0x198]` where a slot is handed the create struct) by the hash of each property's
  name, a literal in the exe: `[this + off] = Get(record, Hash("Name"), default)`. The machinery is
  found by shape on each build: the hash (the one leaf `imul r, r, 0x397` loop called, the loop
  inlined in hundreds of other functions that write memory), 19 key makers (`*rcx = Hash(rdx, 0)`,
  keeping rcx in r10 across the hash), 3,899 / 3,894 key statics (a static two literals fill is
  none), the descriptor lookup and its four typed cores (`and 0x3F; cmp N`: bool, float, int,
  string), 195 record lookups (the first call hashes the string handed in rcx), and the getters the
  walk reads for what they return (thunks, wrappers, key providers, small functions calling one:
  LightBase's reader calls 0x1BEBD1C, a provider then GetFloat). The slots handed the create struct
  are proven by each class's creation: slot 0xC, walked with rdx the create struct, calls `[[this] +
  0x118]` (slot 0x23) handing it on for the AINode classes: 78 functions on each build. A field is
  named where a method its class introduces stores the property's value itself on every path on from
  the getter, every other store over the field it makes comes before the getter, the property fills
  one field of the class, and every store over the field is the property's, filed under the class
  whose own part holds it (a subclass's reader storing another value there refuses its base's field;
  one filling only a base's field, as AINodeSmartObject's does AINodeUsableAbstract's +0x230, names
  nothing): 174 fields on both builds, alike, refusals alike but for addresses. derive never lets it
  rename: 148 new members (278 by the accessor and property rules, 130 before); the other rules name
  the other 26 fields, 25 of which keep their names and gain the property's proof (StartEnabled
  fills LookAtTrigger's `m_bEnabled`), while AISpawnerAmbientSet's +0x2D8 stays unnamed, its getter
  and setter naming it differently; `prop:Class.Property` proofs are checked against the rows
  (facts). With argcallees' `param_reads`, a call's result is made from the properties its callee
  reads, not from every register (AINodeBattle's +0x590 reads its setup record, not
  PresentationBannerTextRecord, as report B found): 123 refusals. Traps measured on the way: a frame
  slot's key is the one stored there when the core is called (LookAtTrigger stores it after the
  `lea` of the slot's address); a store walked in two overlapping blocks is one store; a base
  reader's stores are its own class's, not the derived reader's that calls it; a record's store is
  held to its string's getter (a null or empty string skipping the lookup makes it conditional:
  AINodeSet's SmartObjectOverride and 8 more report B's survey had named); a second value stored on
  a path the getter is not on (ScenarioOverrideVolume +0x15B) or later (Prop +0x130: its creation
  copies the create struct's +0x28 data over it) names nothing. Of the survey's 185 fields, 173 are
  named alike, the other 12 refused as above or lost in the frame (below); one it missed is named,
  DynamicOffMeshLink's `m_nMovementType` (a getter returning the record). 31 new mutants.
- **Done 2026-12-21: seven more accessor rules** (from a survey of the 337 accessors that named
  nothing, each sorted by what blocks it). On both builds, alike: 143 members by the accessor rules
  (130 before, 3 of the new ones named by a property until now), no name changed, one withdrawn
  (below).
  - `Has` is a predicate like `Is`: CCharacter's `m_bHasBrand` (+0x2C04).
  - Of two names of one field, the one whose words begin or end with all of the other's says more:
    AISpawnerAmbientSet's `m_nSpawnCount` (GetCount and GetSpawnCount) and `m_nAutoNodeTagRecord`.
    Only where both accessors read or store the field itself (`derive._takes_whole`): SetMinHealthPct
    converts the field SetMinHealth stores.
  - Setters without an argument that each store their own constant in one field name it by the words
    they share: AISpawnVolume's `m_nLayout` (SetLayoutColumns stores 1, SetLayoutRows 0). The binding
    reader records what constants each write stores (`constants` in `bindings.json`). `Direction`,
    which names two fields so, is refused.
  - Three float arguments stored at three consecutive floats are an `LTVector`: KeyFramer's and
    CClientKeyframer's `m_vTargetOffset`.
  - A handler that stores its argument in one field and only constants in others names the one:
    AISpawnerAmbientBase's `m_nPredicate` gains SetPredicate's proof.
  - `cmovne r, [field]` after a compare of that field with zero, over a constant, returns the field with
    a default, as a branch does (retpaths): BaseClass's `m_pName` (+0x40), where GameBase::GetName
    returns an empty string for null.
  - A virtual accessor names the field its slot's implementations return or store
    (`sdkgen/slotaccess.py`, `slot_accessors` in `arguments.json`: 39 accessors that only call a slot,
    101 implementations, each read as a named method is): GameBase's `m_bVisible` (+0xE9),
    CCharacter's `m_nSpawnAlarmArea`, CPlayerObj's `m_nCheckpointRespawnObject`, WorldPuzzleDoor's
    `m_bHidden`; three fields gain a proof. It is the last of the rules and never renames; a field two
    subjects' setters put their values in is no one's (LightBase, SpecialFX and SpecialFXSeq store both
    SetHidden's and SetVisible's bool in one byte); a value only made from a bool names nothing (it
    may be its opposite: FactionMemberProp's SetHidden writes `h == 0`); a subject is named once per
    inheritance line (CCharacter's own visible byte, +0x2C13). A proof whose self is an ancestor holds
    where the class that has the member holds the implementation (`facts.add_slot_reach`).
  - Withdrawn: BaseClass's `m_nGore` (+0xCC, named 2026-12-19). GameBase::SetGore sets bit 3 of a flags
    word there (`and [m], ~8; or [m], eax`), which SetSolid and others use too: the word is not the
    gore. A write that keeps part of what its field held (an and, or or add in place, or a value made
    from the field's own) now names nothing (`writepaths.OLD`). Every other name of that rule was read
    again: each is stored whole.
  - The build comparison now holds each named method's returned, stored and written fields, and the
    virtual accessors' (it compared signatures alone): all alike.
- **Open, with method (accessors):** single bits as named flags (SetGore's bit 3, AISpawnerAmbientBase
  SetEnabled's bit 2 of +0x1A0): record the mask a write in place changes and the bit a getter tests,
  and declare a flag constant beside the word; views inside views (CCharacter::GetCurrentCombatState,
  NPC::GetLeader and two more reach a third object): let a view's member point to another view.
- **Open, with method (property names):** fields read through a record another property names
  (AINodeBattle's `[[this + 0x578] + ...]`, its SetupRecord's): type the record by the category
  its lookup searches and name the field `SetupRecord.Field`; the properties filling what a member
  points to (WorldCameraController's +0x120 view: BreakOnLook, UseOnce, Priority...; the NPC's
  +0x2CE8 view, filled by spawners): the same walk over `[[this + a] + off]`; fields of an
  abstract class with no table (AINodeAbstract's +0x16C): the inferred abstract tables
  (`sdkgen/inheritance.py`) as the method's class; values the frame holds across a call handed an
  address below them (InventoryItemUI +0x968 and +0x970, AISpawnerAmbientSet +0x1C8): the callee's
  writes through what it is handed; key statics an inlined hash fills in a dynamic initializer
  (shader constants in Steam's protected code) and the database schemas' 13,700 key accessors
  (report B's second family): walk each initializer for the literal it hashes.

### 3.10 Static script functions (IN PROGRESS: step 1 DONE 2026-12-18; step 2 awaits the user's choice of names, measured 2026-12-19; step 3 needs its object's class)

- **Goal:** the 488 script functions with no self (System:, Faction:, each class's `Create` and
  `Serialize`) named as the engine functions they reach.
- **Measured 2026-12-18 (Steam, from `arguments.json`; the counts corrected the same day, an
  earlier count having said 160 and 132):** 125 are classes' `Create` and 126 their `Serialize`,
  and they funnel into one object: every `Class:Serialize(name)` calls slot 13 of the object the
  global `0x26FF058` holds with the name, and every `Class:Create` reaches slot 14 of the same
  object through one shared Lua-aware helper (`0x501B64`, given the Lua state and the class's
  name). Step 1 accounts for the other 237.
- **Step 1, free functions (DONE 2026-12-18, `static_proposal` in `sdkgen/functions.py`):** a
  static script function names the one engine function its handler calls with every Lua argument
  it uses (or whose result it pushes; a handler given nothing, the one function it calls) when the
  rest of what the handler's own code calls (`arguments.engine_calls`: cold parts and tail calls
  included, a call through a pointer by its operand) keeps the Lua stack (a Lua helper of a
  classified kind, the guard frame's constructor and destructor, the stack cookie's check, a call
  that does not return), pushes that function's result or fetches an argument it is given; it
  calls the function at one place, not on an object a global leads to, and the function is not
  shaped as a method (position 1, rcx or xmm0, holds a Lua argument, or the arguments begin there
  and its code does not read it: else it may be a this, and its ID would be renamed once its
  class is known). Only calls are held to this, not what the handler stores or pushes besides.
  23 on each build, alike in names, signatures and handlers: 7 proven whole (`BaseClass*
  System::GetPlayer()`, `int32 Math::GetRandomInt(int32, int32)`, `float
  Math::GetRandomFloat(float, float)`), 8 with proven parameters, 8 unproven. Each has an address
  ID (2,512 on each build then) and is declared in `include/sow/script/<Class>.hpp`, in
  `sow::script::<Class>`, as a call through the running build's address of it, checked as a
  method's is; the unproven are listed there, and `derived.md` gives each with why. Their
  signatures follow item 1.7's call-site rule: argflow now records what the call site leaves
  written at a static handler's own calls (`live`, positions 2 on), and a fetch's value is as wide
  as the register it returns in (all of xmm0: `GetRandomFloat`'s first float). The other 214
  handlers say why (211 refusals in `statics_refused`): 48 call no engine function, 47 call theirs
  on an object a global leads to (step 2; `Faction:SetAllCurrentWorldAreasPlayerOwned` does so
  for each entry of a list `0x1A03E88` fills), 35 hand their arguments to several functions or
  push their results, 21 push a value they make themselves (`Math:Floor`), 20 call several
  functions none given an argument, 11 call through a table, 9 store an argument, 8 are shaped as
  methods, 8 call another engine function too (`Faction:AddFactionSimEventPicker` calls
  `0x18DE04` for the object its function is called on), 1 pushes no result of its function, and 3
  functions are reached by two script functions each. A code review found the marker of a
  return type not proven placed between `inline` and the type (standard C++ forbids it; MSVC
  accepts it), handlers given nothing skipped, functions shaped as methods named, and five rules
  untested: each fixed with its test.
- **Step 2, methods of the objects globals lead to:** the 41 handlers whose function is called on
  an object a global leads to (argflow's `handed`: `Faction:SetAreaPlayerOwned` calls `0x1B5ECA8`
  on `[0x26FFAA8] + 0x6C68`): once item 3.4 names the class of each such object, the function is
  that class's method, named as item 1.7 names a ClassDef class's.
- **Step 3, `Create` and `Serialize`:** through slots 14 and 13 of the object the global
  `0x26FF058` holds, once item 3.4 gives its class (the method below).
- **Measured 2026-12-19 for step 2 (both builds, alike):** the 47 handlers each make one call, on
  one of 20 objects a global leads to (the object a global holds, a member along it, or an object
  inside either: 20 of the calls on `[[0x26FFAA8] + 0x6C68]` on Steam); 8 functions are reached by
  two script functions each (`System:LoadWorld` and `LoadWorldCustom` call `0x1780824`), so 31
  are reached by one: 14 System, 10 Faction, 2 each AISpawnManager, DOGMgr and FortAssaultMgr, 1
  ScriptAudioManager. Item 3.4 cannot name these objects' classes from the exe: no RTTI names any of
  the 11 globals' tables, and only 2 constructors name their class at all, in the free text of an
  error report ("Multiple CAvianMgrs constructed", "Failed to destroy the previous
  CGameModeClientHydra prior to creating a new instance"). So naming step 2's functions is a
  decision about the public API, not a measurement.
- **Proposal (awaiting the user's choice):** name each of the 31 after the one script function that
  reaches it, as step 1 names free functions (`Faction::SetAreaPlayerOwned`): an address ID that
  stays when a class name is confirmed in game later (the class's header would then call the same
  ID). Declare it in `sow::script::<Class>` as a call on the object read along its global's path
  at the call (the global's address an ID of its own), reported unavailable where a pointer on the
  way is null. The alternative is to leave step 2 until the classes are confirmed in game.
- **Method:** the global's object is a class the census knows by its table (item 3.4) but no
  record names; once item 3.4 gives the classes globals hold, a static function whose one call
  goes through such an object's table, given every Lua argument, names that slot as item 1.5
  names a ClassDef class's; one whose one direct call is given every argument names a free
  function after the script function (step 1).

### 3.7 Reconcile 435 vs 443 (DONE 2026-12-18)

Done; its record is in [docs/milestone-3.md](docs/milestone-3.md): 435 classes are in the engine's list, in one order on both builds; nothing refers to the other 8.

### 3.8 Microsoft Store build (TODO)

Its exe cannot be read from disk. Accept a memory image the user provides, identified by content.
sdkgen itself never attaches to a game.

### 3.9 C++ bases that are not the ClassDef parent (DONE 2026-12-16, `6c174e6`)

Done; its record is in [docs/milestone-3.md](docs/milestone-3.md): 7 classes.

### 3.11 What the code proves of the slots' signatures (IN PROGRESS: steps 1 to 7 DONE 2026-12-22)

From a reverse-engineering survey of 2026-12-20 (report F, measured on both builds): the headers
declare 413 slots, 56 named, 3 root destructors and 354 `Unk_` slots on 39 classes, whose 1,437
implementations' own code proves complete parameter lists for 181 / 179 (151 / 149 of them
`()`), lower bounds for 90 more, 182 parameter positions (51 typed by their own uses), and 37
void returns, the builds agreeing on every position, type and return.

- **Step 1, done 2026-12-20: one implementation returning nothing decides the slot**
  (`sdkgen/signatures.py`). A slot no binding uses the result of is void when an implementation
  returns nothing on every path that returns (implreturns: a function that never returns is
  unknown) and none returns a value: a function returning a value writes it on every path that
  returns (MSVC refuses one that does not, C4716), and the overrides of a slot share its return
  type; an implementation not read, or unknown, contradicts nothing, and one returning a value
  beside it leaves the slot undecided (none does, of the 56 named and the 354 unnamed). 29 of the
  40 named slots whose return was unproven are proven void (SetVisible, Remove, SetHidden,
  CCharacter's ShowHUD, SetMotionBlur and the tutorial and combat-hint setters among them): 45
  signatures proven whole (16 before), 11 with proven parameters, alike on both builds. 3 new
  mutants.
- **Step 2, done 2026-12-20: what each table function reads of its parameters**
  (`sdkgen/slotparams.py`, `slot_params` in `arguments.json`). For each of the 2,001 functions of
  the 433 tables, the parameter positions it surely reads (where no path from its entry has written
  them: the union of the writes) and whether any further one may be read (the intersection), calls
  and jumps through `this`'s own table resolved per holder class. A definite read across a call
  needs the callee read whole (its may-write set); the possible side drops only what
  `registers.clobbers` sees a callee write. Measured on both builds, alike: of the 346 unnamed slots
  (report F's 354 less the 8 item 1.6 names by their function), 177 parameter lists complete (147 of
  them `()`), 90 partial (11 with a gap), 79 with nothing proven, 182 positions, 3 proven only
  through a kept register; on the 56 slots their bindings name, the implementations surely read 50
  of the positions the bindings pass and nothing else. Report F's two GOG-only open slots close (its
  reader stopped at depth 6; this walk goes 10 deep and depends on the function and depth alone, not
  on the order functions are read in). Traps fixed on the way: blocks split at every jump target,
  switch cases included (report F's reader let paths fall past one without meeting the jump's);
  `kept` only where every path into the read crossed a call; a home slot's address holding no saved
  parameter is a local's, not `va_start` (12 Steam slots stay open otherwise); `mov eax, size; call
  __chkstk; sub rsp, rax` keeps the frame. The builds agree on every definite read of all 16,928
  (class, slot) pairs; the possible reads, each build's upper bound on its own code, differ on 39
  (GOG's AINode 0x1AD41A8 copies rdx into r9 where Steam's 0x1AB32AC does not; GOG's CPlayerObj 0x68
  and 0x69 call its logger; the rest walks cut by depth), the 346 slots' verdicts alike. 79 new
  mutants.
- **Step 3, done 2026-12-21: what callers do with a result** (`sdkgen/slotcalls.py`, `slot_calls`
  in `arguments.json`). The calls through an object's own table (`mov t, [obj]; call [t + 8k]`) in
  the functions whose object has a known class: the tables' 2,001 and the named methods, and what
  they hand the object to in rcx, 3 calls deep. A site counts where every path into it brings the
  object; a volatile register is followed across a call its callee leaves alone
  (`registers.clobbers`). 265 sites reached from 423 functions on each build, alike, 236 with a use
  of the result: exactly the sites report F's own reader lists (1,218 of 1,218 function and site
  pairs).
- **Step 4, done 2026-12-21: the signatures the code proves, in the headers**
  (`sdkgen/slotproof.py`). The overrides of a slot share its types, so what one implementation
  proves holds for all and what another contradicts holds for none. The return: void by an
  implementation returning nothing (none a value, no caller using one), float or double by one
  written to xmm0, `void*` by the address of a place in the object or the image (`implreturns.py`'s
  new `member` and `static`), bool where every implementation returns 0 or 1 with one in al alone,
  else by the callers' uses. The parameters: the list step 2 reads, each typed by its uses there or
  in the functions it is handed on to (3 calls down: `callsites.param_evidence`), an untyped integer
  register a `uint` of the widest read. Slots of two declarations whose tables hold one function at
  one index are one virtual function and judged together (BaseClass, BaseLayerClass and BrushBase
  share 31; no function sits at two indices). A slot proven whole is declared `Unk_071(uint32
  nArg1)` with its return type, marked `SOW_UNNAMED_SLOT`; one with its parameters alone `void`,
  marked `SOW_UNNAMED_RESULT`; the rest stay `SOW_UNKNOWN_SLOT` with what is known in the comment
  beside them. (Two markers of their own, not `SOW_UNPROVEN_RESULT` as first planned: that one names
  a function whose meaning is known.)
- **Step 5, done 2026-12-21: what callers pass** (`slot_calls`' `passes` and `stale`). A parameter
  register a caller writes on the straight code before the call and that nothing reads in between,
  the call's own operand included, is a parameter: nothing after the call can read it, and MSVC
  leaves no write nothing reads. A position whose integer and xmm registers both hold, on some path,
  what an earlier call left is none: a caller sets every parameter, so the list ends before it. That
  closes 40 lists an implementation the walk cannot read whole had left open (BaseClass's 0xB, 0x12
  and 0x16 among them, which 36, 88 and 20 functions implement).
- **Step 6, done 2026-12-21: what a documented import reads** (`sdkgen/imports.py`). Many
  implementations take a lock first, and a call through a pointer could read any register left. A call
  through the import table slot of a function the Windows SDK or the C runtime documents reads its
  documented parameters and nothing else: 34 prototypes, named by the hint and name the slot itself
  points to on disk (Steam's import directory was moved by its protection, its slots were not). Held to
  every call site of both exes (2,033 on Steam, 1,920 on GOG): none lacks a parameter the
  documentation has. With the walk 24 calls deep instead of 10 (from 16 on nothing changes; at 10 GOG
  closed one list Steam cut) 10 more lists close, the same on both builds, CCharacter's 0x7F among
  them, and none is lost or changed. 14 new mutants. Tried and taken out: following objects loaded
  from globals (9 globals, 2 with a known object, no list closed: 7 are copies of members of the
  engine's main object).
- **Measured, both builds alike (2026-12-21):** of the 346 unnamed slots 88 are proven whole, 99 with
  their parameters, 159 with neither; 33 of the 187 lists hold parameters, 40 in all; 94 returns
  void, 28 bool, 26 `void*`, 6 float. No evidence contradicts another. Held blind to the 64 slots
  the bindings prove: 42 return types the same and none different; of the 43 whole lists 40 the
  same and 3 short, none with a parameter too many or of another kind. Every register a
  call passes is one an implementation reads, on every slot. Compiled, each of the 187 reads its own
  table entry and leaves each argument where its implementations read it. 59 new mutants and 2 for
  the parameters' types (994 in all).
- **Step 7, done 2026-12-22: the calls on every object whose class is known.** The walk of the
  objects (item 3.13) knows the class of what a function holds: the object it was handed, one under a
  class check, and since item 3.14 what a pointer of a class leads to. It records every call through
  such an object's own table, wherever the function that makes it is handed it: 1,213 calls on each
  build (265 before, all of them among these with the same slot), on objects of 373 classes and on 199
  that `pointers.json` lists with no class. Seven things follow:
  - What a call passes and leaves unset, as step 5 reads it, now says so of its slot at 1,213 places.
  - An implementation that hands its registers on to such a call no longer may read anything: it reads
    what the functions in that slot of the object's class do, and no more than the slot takes
    (`slotproof.settled`: a list so proven closes the lists of the functions that call it, until none is
    new). Of an object with no known class, what all the calls of one slot of it show holds for each.
  - A call through any pointer cannot take what that call itself shows it does not: a position it leaves
    unset, or the other register of one it is given (`slotparams.could_take`).
  - The same of a slot's own list: a position is in one kind of register, so one taken in an integer register is
    in no float register; and no position is a parameter from the first a call of the slot leaves unset on. A list
    is whole when no implementation may read any position these leave.
  - On the stack a parameter lies at its position whatever its type: without a proven type it is declared as an
    integer as wide as the widest read of it, and a position below one that is read exists though nothing reads it.
  - A slot called on an abstract class's object is that class's, where every table below has it: one call in
    C++ names one virtual function, declared at or above the class its object is held as. CCharacter has 137
    slots, not 133 (0x85 to 0x88 were declared apart by NPC and CPlayerObj), and CClientCinematicEffectBase
    its 0x27 to 0x29.
  - A slot in which two children of an abstract class hold one function is that class's too, where every table below
    has it: the linker folded no functions in these exes (one function alone sits at two slots of the class tables, the
    stub of a pure virtual one), so both inherit it. AtmosphereController has 42 slots, not 36.
  With the last two, 19 slots declared by several children are one of their parent's (346 to 327), and 326 are
  undecided (294).
  114 slots are proven whole (88) and 114 have their parameters (99): 228 callable, 187 before; of what was
  proven before, five slots change, each now judged over all the children that share it: AtmosphereLinear's and
  AtmosphereSpatialBlend's 0x29 gain a parameter, AtmosphereLinear's and AtmosphereVolume's 0x24 are open again,
  and CPlayerObj's 0x87 loses its `bool`. Tried and left out, for what it gave: a register each of several calls
  leaves unset, taken together (2 slots, both named already); an outgoing stack area no caller writes (none);
  what a caller's own entry left in a register, as no parameter (none, and one contradiction). Controls: of the
  calls on classes with a table, 1 of 1,526 lies past the table (a BaseClass's slot 0x43, at Steam's
  `0x1834551`: the object is cast down in a way the walk does not read, and the call is left out); held blind to
  the 64 named slots, 42 return types the same and none different, 50 whole lists (43 before) with the same 3
  short and none wrong. **An independent audit** (given the lists without how they were made, with a reader of
  its own over all 718 functions and 245 calls of the slots, and code of each of the 56 with parameters read by
  hand) found one of 202 lists wrong: AtmosphereLinear's slot 0x29 lacked the parameter its sibling's override
  reads, each child having been judged alone; the rule of two children above is its correction. 57 new mutants.
- **The limit:** a parameter no implementation reads and no known call passes leaves no trace
  (DebugEnter, DebugExit and SetDepthOfFieldToDefaults are bare rets: the 3 short lists), so a list
  proven whole says how the slot can be called, not how the source declares it; the marker's comment
  in `core.hpp` says so.
- **Left:** the 99 open slots. What keeps them open, by implementation: a call through an object a global holds
  (`mov rax, [rip + g]; lea rcx, [rip + g]; call [rax + 118h]`: item 3.4 names those objects' tables), one
  handed as an argument, a callback's address, a COM-style object of the system's, what a getter returns. 26 are
  open for a float register alone, which such a call could take, and 10 for the stack alone. The audit left two
  improvements: a parameter only read in part could have a tighter type than `uint64` (14 slots), and five
  functions that only a recovered abstract table holds are not read. BaseClass's 13 count three times, once each
  for BaseLayerClass and BrushBase, which hold the same functions; the engine's creation routine and its loops
  over its object lists call them.

### 3.12 Names the exe's own texts give (DONE 2026-12-21)

Done; its record is in [docs/milestone-3.md](docs/milestone-3.md): 73 classes outside the ClassDef line, 4 members, 4 singletons.

- **Left:** the members of these classes (item 3.4's rules read a class's own methods, which these
  tables now give), names for the bases 40 of them share, and the 9 names `X::Method` gives slots of
  the named classes, emitted as comments today.

### 3.13 Every field the classes' own code uses (DONE 2026-12-22)

Done; its record is in [docs/milestone-3.md](docs/milestone-3.md): 7,029 fields today, 0 of which differ between the builds.

- **Left:** a float vector copied as 8 and 4 bytes is not told from two fields; the members of strings and variants
  built in place are read as their owner's; the rule for unions costs some 44 fields that are no union's part, until
  those types are told by their shape (item 3.14, step 4); what the pointers lead to (item 3.14).

### 3.14 What the pointers point to (IN PROGRESS: steps 1 to 3 DONE 2026-12-22)

The walk of item 3.13 follows a value read from the object one step further: what is done at each offset of what
a pointer leads to, which functions the pointer is handed to, and whether the object there is asked for its
class. Continues item 3.4. `data/<build>/pointers.json` holds all of it, with every use.

1. **One kind of object behind several pointers (DONE 2026-12-22).** Objects built in place that store the same
   table are of one class, so the pointers at one offset of theirs have one type, whoever holds them
   (CCharacter's `m_pCombat` lies in one, and 18 other members are the same). A place's own table is the one
   stored at the fewest places, its bases' being stored wherever it is. 2,479 pointers lead to 1,479 kinds of
   object, with 11,054 fields on both builds. The headers declare a view of each (961, with 9,831 fields no one
   named), the 76 several members share once, in `include/sow/views/`.
2. **The class of the object (DONE 2026-12-22).** 42 kinds, 131 pointers, 120 of them declared as pointers to
   the class: `CCharacter* m_pMount`, `Quest*`, `CPlayerObj*`, `BaseClass*`. Shown by a method only that class
   and those below it have, called on the pointer; by a function that uses the class's own part of what it is
   given there, and is given objects of no other class, none too small for it; or by a class check. Proofs that
   lie on no one line, and one whose own fields the uses speak against, show none (0 of either). What is done
   through such a pointer is done to the class: its fields hear of it. An object used past the class's end is of
   a class below it: its view derives from the class.
3. **The objects built in place (DONE 2026-12-22).** Their tables' functions run on them, so what those do with
   their `this` is done to the object they lie in, at their offset (`sdkgen/inner.py`): 1,058 places. Several
   tables at one place are a class's and its bases', which code ties together (a destructor stores its base's,
   or both hold one function), or none is read. With step 2 this adds 405 fields to item 3.13's 6,575, and gives
   97 a kind they had none of.
4. **The library types in place:** MSVC's `std::string` (0x20 bytes, a capacity of 15 or more at +0x18), the script
   variant (16 bytes, its tag at +8). (Records are item 3.15's step 3.) The rule for unions of item
   3.13 then doubts only what lies in one of them.
5. **Kinds from what is stored:** a parameter's or another field's value, a call's result, a float's constant.
6. **Sizes and tables of the objects a constructor fills a pointer with** (item 3.4's 32): the view's own size,
   and the functions of its table.

- **Controls, both builds.** The 813 fields that the 42 typed kinds show and the class's own functions show too
  are the same, every one. What the 1,058 objects in place show of themselves lies within the exact size of the
  class that holds them, which the walk does not use. No pointer or class differs between the builds, and no
  field is decided two ways; of one object only the Steam build shows anything.
- **Kept from item 3.13's last audit:** a loop that a constant counts does not end at its first link, so what is
  read after it is no field of the first object; a byte that also takes a value no one knows is no flag (7
  fewer).
- **An independent audit** (given the finished work and asked to break it; it read each deciding instruction
  itself) found the 43 typed objects, 45 of 45 groups, 147 of 147 class fields and the 5 carried names right,
  and three published statements wrong, all by one cause: the allocator's free and copy read the block's header
  before the address they are handed. A callee that reads below an address a field leads to now says nothing of
  what lies there, only that the field is a pointer: 751 of the 856 places "before the object" were that header,
  and one field's evidence (CPlayerObj's +0x2FA0, at +0x880). The audit's other holes, shown on synthetic code,
  are closed too: a function also handed an object too small for it proves no class; a method only Lua names
  proves one only where it uses that class's own part (Lua's DynamicObjectGroup methods reach none of it, so one
  object behind two pointers lost its class); the tables at one place must be tied by code (all 2,685 pairs are,
  adjusting entries of second bases followed); the place a table is stored at leads to no object; a name that
  holds the pointer's own (`m_fMountHealth` through `m_pMount`) is not carried to the class. Three premises are
  written down in `sdkgen/pointed.py`.
- **Leads the audit left for step 5:** nine typed objects are of a class below the one shown
  (DynamicObjectGroup's +0x188 is a DynamicObjectGroupState, AINodeUsableAbstract's three characters are NPCs),
  and 14 pointers hold their own object: what is stored into them, after a cast or as `this`, says so.
- 156 new mutants (1,575 in all).
- **A lead, for a person:** InventoryItemUI's +0x940 shows 8 of InventoryItemUISpawner's 9 fields; no code read
  so far shows the class.

### 3.15 The game database's record types (steps 1 to 4 DONE 2026-12-22)

The game keeps its data in database records (`Get(record, "Name", default)`, item 3.6), and the exe declares what each
type of record holds: `HUDWidget`, `BossInfo`, each with its settings, and each setting with its name, its type, its
default, and for a link the type of record it leads to.

- **Step 1, done 2026-12-22: the types, their settings and the enums** (`data/<build>/schemas.json`,
  `include/sow/enums.hpp`). None of it lies in the exe's data as such: the static initializers build it, one
  constructor call a setting, before the game's own code starts. So `sdkgen/startup.py` finds the table of them the C
  runtime calls (`_initterm`: 10,689 functions on Steam, 10,886 on GOG) and runs each on the
  emulator, which now follows calls, vector registers and the imports an initializer needs. A run is believed only
  where it ends and has read nothing another may have changed: 4,268 on Steam and 4,298 on GOG; the others are the
  engine's and the C++ runtime's own objects, and of what they do nothing is taken. Then `sdkgen/schemas.py` reads the
  memory they left:
  - 3,137 types of record, 148 of them without settings; 27,701 rows, 2,640 of them the
    bounds of a group and 25,061 settings: 9,769 record, 3,528 bool, 3,127 string, 2,766 float, 2,029 int, 1,556
    struct, 891 vector2, 622 enum, 297 vector3, 205 vector curve, 171 float curve, 41 color curve, 30 vector4, 18 int
    curve, 8 texture curve, 3 text. A type is taken whole or not at all: every row built, its hash its name's (the hash is
    run in the exe's own code) and its index its place. 770 types are only ever held in place ("struct"): no setting of the
    type "record" leads to one.
  - 400 enums with 3,793 values, each value's hash its name's (`EActions`: 377 of them), declared as `enum class`
    of 32 bits.
  - Steam and GOG declare the same types, settings, defaults, enums and values: 0 differ. The first probe, which read the
    constructor calls without running them, had found 1,192 of the types whole.
  - Measured of the premise that no other code changes them: each of the instructions that write a type, a setting or an
    enum by address, over the whole of both exes, is one that a believed run executed, or an inlined copy of the code that
    builds an enum's values, writing the same ones.
  - Not kept: the developers' descriptions of the types, settings, flags and groups (red line 3). 82 new mutants.
- **Step 2, done 2026-12-22: the getters, and the fields the settings fill.** Small functions each return one setting of
  the record they are handed. They take their key from the setting's declaration, not from a name of their own, so item
  3.6 could not name what they return.
  - `sdkgen/getters.py` finds them by running: each function that may load a type's declarations is run six times on a
    record made up of that type, every value its own, bound to its places by index and by hash; it is a getter where each
    run reads one place and returns what lies there as the setting's type is returned. 10,605 on each build. 10,599
    settings have one on both; for 5 on each build alone the other's compiler inlined it into its one user (each looked at).
    Step 4 found two of them on each build to be no getters (they compare the setting: a yes or a no): 10,603.
  - `sdkgen/objwalk.py` follows what a getter returns through registers, the frame and calls to where it is stored, and
    tells a constant from anything else that is stored. `sdkgen/setnames.py`: a field one setting fills on both
    builds, and nothing else but constants over any of its bytes, takes the setting's name and type: 118 members of the
    classes, 124 fields of the views (`CombatProjectile::m_fMaxTurnSpeed`, `CCharacter::m_ePlaybackMethod` with its enum's
    type). CombatProp +0x518 begins as `Combat.Prop.Health` and is counted down, so it is not named so.
  - A setting of 8 bytes is an address, whole: 99 places that were only written are proven pointers.
  - CONTROL: two of the 460 places so filled have a name from another rule, both the same words (AISpawnVolume's
    `m_nLayout`, CombatProp's `m_pDefaultState`). No field lost, no name another rule gave changed. 85 new mutants.
  - Left: 201 fields share their setting with another field of the object (a spring's `Target` and `Smooth`, three floats
    set to one radius), and 6 are a `Value`: named once the object they lie in is. The getters of vectors, some 900,
    write their value where rcx says, and are not read.
- **Step 3, done 2026-12-22: the pointers to records** (`sdkgen/recordtypes.py`). A pointer is one to a type's struct
  where it is handed to getters of that type, or a setting that declares the type of record it leads to is stored there,
  on both builds. It has the lowest type shown; the one place that holds records of several types (five kinds of movie
  event) has the type they all derive from. 390 pointers, to 170 types; what is shown at every place is the same on both.
  - A setting shows a type only where nothing else is stored: four pointers (`NPC +0x2EC0`, `Quest +0x318` and two behind
    pointers) are also filled with what no setting names, which may be another type, and are left without one.
  - What the game's own search for a setting is handed is a record too, of a type not known (`db::Record*`): 21 more,
    `BaseClass +0x50` among them, the record an object is made from. 411 pointers in all, 409 of them
    declared (the other two lie where no view is declared). No class lost a member and no name changed; 145 views that
    were a record's own fields are gone.
  - CONTROLS: at 78 a getter and a setting both show a type, and they agree. None of the 145 objects behind such a pointer
    is used past a record's 0x28 bytes or otherwise than a record is laid out. What the game's Lua methods and editor
    properties call 15 of the members, by rules that know nothing of records, says the same (`Quest::m_pQuestRecord`: a
    `Quest.Quest`; `NPC::m_pDisptachConfig`: an `AI.DispatchConfig`).
- **Step 4, done 2026-12-22: the records as C++** (`sdkgen/database.py`, `emit_db.py`, `data/<build>/database.json`,
  `include/sow/db/`).
  - How the running game keeps them, read from its code and held to it by running that code on a database made up here:
    one manager holds the database (`Global:GameDatabase`), a database its categories (`Quest/Quests`) and a category its
    records, each in the order of their names' hashes; once loaded, each category has its type's address, so a record
    says its own type. Six modules list the types; 1,260 categories are kept in globals by name.
  - A record is `{count, flags, hash, descriptors*, values*, category*, name*}`; a descriptor says a setting's hash, type,
    count and first place; a value has 8 bytes, a bool one of the 32 bits of a place, an enum the hash of its value's name.
    A curve is a count and its keys, `{time, value}`, a texture's value being how far from the curve's start its path lies.
    Records flagged 0x10 are laid out as their type's struct; the game's own getters misread one, so none should be
    shipped, and the headers take such a record to hold nothing.
  - One struct a type, deriving from its parent's, with a `Get` and a `Set` a setting (and its default), in 79 headers
    by the first word of the type's path. A second setting of a name (36) is found by the first's hash and has no functions.
  - CHECKED: the same made-up records are read by the game's own getters on both exes (21,994 calls, none wrong) and by the
    compiled structs (130,666 results of all 3,137 types, none wrong), and after every setting is set another way the whole
    memory is the one expected. The headers compile after `<windows.h>`, whose macros' names have an underscore after them.
  - A record held in place says no type: the game's loader gives it the category of the record that holds it. So `Type()`
    answers null for one, and the setting that holds it says which struct it is.
  - A `Set` of a text, a vector or a curve keeps a copy, for the record holds its address; no struct is made or copied.
  - The database the game's code asks holds records of 2,687 of the types; 447 are listed only by other modules
    (`BlendDB` 375, `FXDB` 50, `ToolDB`, `BehaviorOptionsDB`) and 3 by none; `Find` and `ForEach` do not compile for them.
  - Two of step 2's getters on each build were none: 10,603. No name came from them.
- **Left.** Where the running game keeps the other modules' databases, so that a mod reaches their records too. Getters of
  vectors (some 900) write their value where rcx says, and are not read. 201 fields share their setting with another. The type of the 21 records not known: the lookups by name that fill many of them say a category
  (`AI/Factions`), whose type only the game's data files say. Whether an object's own record (`BaseClass +0x50`) has a
  category is not known. To be confirmed in the game: that the shipped records are laid out so, and what a `Set` does.

### 3.16 The objects the game saves (steps 1 to 5 DONE 2026-12-22)

The Nemesis System's captains, their factions, events and gear, and the state of the quests are no classes of the engine's
table (item 3.12 found no text that names them either). But the game saves them, and a save file is a tree of named entries: the code that
writes one hands each value over with its name (`"XPLevel"`), and each object with the name of the entry it goes in
(`"FactionMember"`). Output: `data/<build>/saved.json`, `savedwork.json`, `include/sow/saved.hpp`.

- **Step 1, done 2026-12-22: the objects and their named values** (`sdkgen/savefile.py`, `saved.py`, `emit_saved.py`).
  - The format's functions, found by their shape: one a kind of value writes an entry (its first call makes it, a tag
    says the kind), one reads it back; what a number is printed as says its sign. 8 writers and 5 or 6 readers a build.
  - A value handed on with a name names the place it was read from, an object handed on with an entry is called as the entry (walked as
    item 3.13's). Functions handed one object are of one object, and so are two that save or load three names or more at the same places and
    none at another. A function that saves more than one it hands its object on to is of an object that begins with that one's.
  - 26 objects, alike on both builds: `FactionMember` (48 names), `Faction`, `FactionPool`, `FactionMgr`, `SimEvent` and its
    `Participant`s, `Equipment`, the player's `Inventory`, `QuestMgr`, `GameDataVars`. A list is `{first, count}` or `{first, last}`.
    Ways in from a global (IDs `Saved:`): `GetFactionMgr()`, `GetQuestMgr()`, `GetGameDataVars()`, `GetInventory()`.
  - CONTROLS: what is both saved and loaded is so at one place, all 103 values on each build; the way in to `Inventory` goes through
    the player's `+0x2348`, where `CCharacter` has its `m_pInventory`. A category's name is not its type's path (447 of 1,260 are).
  - AUDIT: no wrong place and no wrong name; five faults of other kinds, fixed before this was published.
- **Step 2, done 2026-12-22: what is saved through a function** (`sdkgen/picks.py`). Running a small function on a made-up object says which
  place it returns, or which bit of one. A captain's 25 flags at `FactionMember +0x508` by the exe's own enum (22 of the names are the
  same, 3 like it), 15 more of a captain's models, 228 named values in all; three functions of a captain named by what they answer.
- **Step 3, done 2026-12-22: from a character to its captain, and a captain's other places** (`sdkgen/savedwork.py`).
  - Who works on the objects: the functions a global, a list or another object leads to one, whatever they hand it on to, and the callers of
    the 106 (GOG 107) small functions that return one: 5,852 functions on Steam, 5,855 on GOG.
  - THE LOOKUP: the game keeps a captain by a KEY, its faction's record and its number in that faction's pool. The function that finds one
    (Steam `0x18D93C`, GOG `0x1F9FD0`) was found by its shape and proven by running it on made-up factions. Every place whose address it is
    handed holds a key: `GetFactionMember(pNpc)`, `GetBoss(pMember)`, `GetSource` and `GetOther` of a `Relationship`.
  - What the code does with the places no save code names, some of them named by the setting that fills them; the types of the records.
  - CONTROLS: of the 228 named values the uses alone decide 147, none otherwise than it is saved.
  - AUDIT: the 20 pointers, the lookup, the 9 keys, the 41 types and 55 fields drawn at random are right. One false comment, published since
    step 1: `AmbushMgr`'s chances are records of `Faction/Ambush/Chance`, but the game's own loading code looks them up in
    `Faction/Definition` (LEAD: so their use counts are not loaded back).
- **Step 4, done 2026-12-22: the lists no save code names, the game's references, arrays in place and sizes** (`sdkgen/savedwork.py`, `inplace.py`).
  - A list is one where every function that walks it reads its end at one place and steps by one width: 68 on each build, all 68 alike, 66 of
    them declared (`Range<db::Faction_Trait*> FactionMember::m_aUnk0198`, a captain's traits). What the code does with an element is
    filed under it, and what an element leads to is followed: 987 places alike on both builds, none against another.
  - A step is what a pointer moves between two rounds of a loop; MSVC also adds a constant once before one (8 on GOG, 24 the step).
  - A list whose elements begin with a key is one of captains by their keys: `FactionMember::m_aUnk02E8`, who guards one (the
    game reports how many as `current_bodyguards`, item 3.17). `FactionMemberKey`, and `GetFactionMember(Key)`.
  - A REFERENCE to an object that may go is `{table, next, prev, its own address, target}`, 0x28 bytes, and hangs in a list the object keeps:
    shown by its own address at +0x18, by a function that takes several, and by its table of functions, which each kind of reference has of its
    own: so 26 of the 28 say what they lead to (`Reference<Quest>`, `Reference<CCharacter>`). 5 in the objects, 23 lists of them. A linked list's
    head or node (16) is made to lead to itself, both ways. Three pointers of step 3 were references' own addresses.
  - AN ARRAY IN PLACE is indexed through a small function of its own that stops the game past the last element, or built by the compiler's array
    constructor; both are proven by running them, and say how many elements and how wide. 7: `QuestMgr::m_aUnk01A8[7]`, three lists of quests for
    each way a quest starts (`EQuestActivationType`), `Inventory`'s 10 and 15 references. What is done with any element is filed under the first.
  - An object is as large as the size the game frees it with: 10 (`FactionMember` 0x528).
  - AUDIT, before this was published: of 74 lists, 25 references, 47 heads, 8 types and 33 places of elements, 2 lists were wrong (each the first
    of an array of them), the references in `Inventory` and three sizes were missing, and one word misled. All are fixed above.
- **Step 5, done 2026-12-22: the same objects from the classes' side** (`sdkgen/savedptrs.py`).
  - 11 pointers of the classes lead to one and are declared so, on both builds: `CCharacter::m_pInventory` is a `saved::Inventory*`, `Quest +0x210` a
    `saved::SimEvent*`, `FactionMemberProp +0x3A0` a `saved::FactionMember*`. Their views are gone; a pointer nothing names keeps its offset's name.
  - What the classes' code does through them joins what the saved objects' own code does, build by build, before a field is decided: of
    `Inventory`, `SimEvent` and `FactionMemberInventory`, 9 fields have a stronger type and 8 are new.
  - The four keys the classes hold are typed: the faction's record and the captain's number in its pool (`CCharacter +0x2708`, `+0x2710`).
  - CONTROLS: at 318 places the classes' code alone and the objects' own code alone say the same width and kind, at none another; with the pointers
    of the other objects 56 of 178 disagree. Quest's accessors return an event's `SimEvent` and `SubjectTrait`, as the save code calls them.
  - References in the classes: item 3.18, step 1.
- **Left.** LEADs of the audit, each to be proven: the quest lists' roles by the log texts of the functions that fill them (`QuestMgr +0x3D8` active,
  `+0x428` activating, `+0x478` all); `+0x158`, `+0x170`, `+0x188` a game variable's record and its value; a captain's +0x2C8 the key of whom it
  guards, +0x228 its severed parts' effects; `Faction +0x68` its overlord. The word at +0x10 of an array whose elements begin with a record is the
  records' category, which would type 11 more. Lists not read: `Faction +0x128`, `FactionMember +0x210`, `FactionMgr +0x1C0`, `+0x1D8`, `+0x1F0`,
  `FactionPool +0x90`; references: `AmbushMgr +0x8`, `GauntletMgr +0x60`. A list that owns its memory has its room at +0x10 and says so at +0x14.
  `Faction +0x160` is the interrogation subject's key, `Inventory` 0x7B8 bytes; `FactionMember +0x3B0` leads to a key; `FactionMgr +0x20`, `+0x28` to queued `SimEvent`s.
  Lists the save code hands on through a copy (`FactionMember`'s `Marker`, `Picker` and `RewardSetup`, `QuestMgr`'s `QuestRelatedItems`). The code
  that loads eight of the objects is written out in place, hash and all, and is not read.

### 3.17 Names from the game's reports (DONE 2026-12-22)

The game reports what happens to its makers' server, and its code hands each value on with a name, as the save code does:
`F(report, "created_at", value)`. Only the names and the places they are read from are taken; nothing is sent and nothing of a report is kept.
Output: `told` and `answers` in `data/<build>/savedwork.json`, `include/sow/saved.hpp`.

- **Step 1, done 2026-12-22: the objects the game saves** (`sdkgen/telemetry.py`, `rooms.py`).
  - Every report says `schemaName` and `schemaVersion`: the functions called with both lead to the one that puts a value under a name (Steam
    `0x2CEC18`, GOG `0x359928`). 8 functions write a value with a name, 17 make one of a value (how they read it says its kind), 73 report, the same
    on both builds. CONTROL: two names the save code hands on, both to the same two functions, lead to no report.
  - 17 places have a name, 10 of them one the save code gives already; 7 are new: `FactionMember::m_szGUID`, `m_szUnpackSlug`,
    `m_nCreatedAt`, `m_nStateID`, `Faction::m_szGUID`, `m_nCreatedAt`, `m_nStateID`. A name most reports give wins; one that says the object's part in
    the report (`npc_guid`) counts for the shorter; a tie names nothing; a report never renames.
  - 16 more names have a function that answers them of an object (`is_spy`, `rarity`, `turns_remaining`, `warchief_slots_unlocked`): it stands as a
    comment with both addresses, what else it is handed, and the bit of the object it answers with (5). Whether they become callable is item 2.4's
    question.
  - THE ROOM OF A TEXT: the next field used is only a bound, so a text's length is the one the game's own copying code is told (4: a captain's name
    and GUID, a fort's GUID, an `Equipment`'s slug), else not known. A text of two bytes a letter is told from one of one byte by how it is read.
  - CONTROLS: of the 10 places the save code names too, 6 have the same words (personality, role, tribe, purpose, location, preset record) and the
    other 4 have other words for the same record (`faction`, `FactionRecord`; `event_quest`, `Quest`; `class`, `CombatTree`); `is_spy` and `was_ever_preset` answer with bits 28 and 25
    of a captain's flags, which the exe's own enum calls `Spy` and `WasEverPresetFactionMember`.
  - AUDIT, before this was published: every name was right. Two lengths of texts were wrong (the distance to the next field), three answers were
    the manager's instead of a faction's, a text of two bytes a letter was not told from one of one byte, and some comments cited a function that
    gives the place another name. All are fixed above.
- **Step 2, done 2026-12-22: the engine's classes, of which the reports say nothing new.** The LEAD that `player_guid`, `session_id`, `frames` and
  their like are read from `CPlayerObj` was WRONG: those functions' first parameter is an object of the reports' own, in the game's state at +0x6D18
  (Steam `[0x26FFAA8]`). Of the 73 functions that report, the classes' functions lead to 9, and those tell one thing of a class's object:
  `Quest +0x210`'s `turns_remaining`, which the saved objects' step has already. The same on both builds (336 of the 351 values reported come from
  the same place; the other 15 are constant texts, whose addresses differ). So no rule reads the reports for the classes.
- **Left.** `FactionMember +0x510` is a second byte of flags: bit 0 its name is unlocked, 4 its strengths, 5 its weaknesses (by the functions that answer);
  not declared so yet.
  LEADs of the audit: THE PACKED READER. A second reader takes the whole Nemesis state from a stream of bits (manager Steam `0xF665F0`, captain
  `0x1BC0F2C`, GOG `0x1BDF114`; its text reader `0x1797830`, GOG `0x17C24B8`, is handed each text's room): it would check every width a second time,
  and shows `m_szUnpackSlug` 0x20 bytes and a text of 0x22 at `FactionMember +0x476`. `SimEvent +0x98` the turn it ends, `+0x94` its number;
  `FactionMgr +0x218` the turn it is; a faction's overlord by `0x1E484C`, GOG `0x17FEA8`; `rank` `0x4F82F8`, `full_name` `0x471DD4`, `title` `0x471ED8`.

### 3.18 References and arrays in place in the engine's classes (IN PROGRESS: steps 1 to 3 DONE 2026-12-23)

1. **The references to objects that may go (DONE 2026-12-22, `sdkgen/references.py`).** The game refers to an object that may go through 0x28
   bytes: a table, a place in the list the object keeps of them, the reference's own address, and the object's, which the game clears when the
   object goes. Item 3.16 proved it in the objects the game saves; the classes hold 301, in 106 of them.
   - A place whose tables include one that lies in a proven reference is one. The second function of its own table is made once for each type it can
     lead to (`xor eax, eax; ret`, at 79 addresses: the linker folds none), so references with one function lead to objects of one class.
   - All that is known of any pointer of a type is known of each. 119 lead to a class or a saved object (72 `BaseClass`, 12 `CCharacter`, 7 `Quest`, 5
     `QuestTrigger`), 139 to a view, 43 to an object nothing is known of. `Reference<T>` stands in place of the five members it was read as; a
     pointer with a name stays one, and four that scripts hand on as numbers became pointers (`CCharacter::m_pActiveQuest`, a `Quest*`).
   - CONTROLS: the 96 references whose own pointers alone show a class show one a type (22 types), where 1,000 random deals of the types leave 5 to 17
     that show two. The 21 of a type the saved objects' own references have lead where those do. No two lie over each other, nor across two classes'
     parts. The builds agree on every place and which are of one type.
2. **Arrays in place (DONE 2026-12-22, `sdkgen/arrays.py`).** Item 3.16's two readers of arrays hold for every object: 189 functions on Steam and 188
   on GOG index one and stop past its last element, and the compiler's array constructor and destructor are called with a length, a width and what
   builds an element. The field walk (item 3.13) notes both, and follows the element the first returns and the constructor as the first element.
   - What is done to any element is every one's, so the place +0x138 of `CombatListener`'s 30 elements of 0x18 bytes at +0x120 is +0x120's. One said
     two ways, or that lies across another and in no element of it, is none. 47 in 32 classes, 42 in 22 kinds of object behind their pointers.
   - The headers declare 66: an array of one field each is a C++ array of it (`void* m_aUnk0270[23]`), any other has a struct nested beside it
     (`Unk0120Entry m_aUnk0120[30]`). The other 23 lie in objects the game saves. None is refused for a member that lies across it. They show one more
     reference (`LightController`, to each of its 4 lights).
   - CONTROLS: each lies whole in the part its class adds, which nothing in the search asks for. An `Inventory` and an `SMCStorage` reached from the classes
     have the arrays the saved objects' own code shows, and two more, which are the lists of equipment its save code names, as long as those. Before the
     fold 151 fields of elements were read place by place, 27 of them not the first's; each is said the same after it.
   - Item 3.14's rule that several tables at one place are one line's held an array's elements to it, which show their constructor's table alone where
     the compiler wrote the destroying loop out: it asks this of places with several tables only (952, all in line).
3. **The lists that grow (DONE 2026-12-23, `sdkgen/growing.py`, `lists.py`).** The engine has one container: 0x18 bytes, `{first, end, uint32 how many
   fit, bool whether it owns them}`. A function works on one where, run on a made-up list, it adds an element to it (one more where there is room, more
   room where there is none) or frees it (only what the list owns); both say how long an element is. The field walk notes whose address each is handed.
   - 486 places on each build, the same: 224 in 76 classes, 262 in 68 objects behind their pointers. Lists that share a function are of one type, 185 in all;
     of one type nothing shows how long an element is. What a loop does with any element, from the first on or from the end back, is the first's.
   - The headers declare 448, `DynArray<T> m_aUnk0190` in place of the four fields one was read as; the other 38 lie in objects the game saves. What T is, is
     said of a type: 99 hold references (63 say to what), 37 pointers to records (whose type is each list's own), 22 a struct; of the other 290 its size.
   - A function that writes a whole element and puts in every place a constant or what lies at that place of another one copies it, so it says nothing of
     what is stored there. Without that rule the two names `Quest::Unk0190Entry` has from the database would be lost; it changed four places.
   - CONTROLS: what no proof asks of the 486 fits at every one (a pointer first, 8 bytes at +8, a uint32 or nothing at +0x10, a byte at +0x14), as at 103 of the
     8,110 other pointers. The 11 lists of the saved objects reached from the classes lie where their own save code has them, and are as long.
4. **The saved objects' own.** Their lists are a `Range<T>` still, by the loops that go over them: `DynArray<T>` where a function that adds or frees shows it;
   and their references by the tables that the classes' own have shown (`saved::Inventory`'s 25 in place among them).
5. **Lists freed in place (LEAD).** Some 30 more places have the four fields (`CPlayerObj` +0x3E38, `NavMarker` +0x4C0, `InventoryModel` +0x170), but the compiler wrote
   the freeing out where it is done, so no function is handed them. A loop that frees what the byte at +0x14 says is owned would show them.

---

## Milestone 4: using it (1.0.0)

### 4.1 Loader story (TODO, needs the user's decision)

The SDK does not load mods. Decide with the user which loader(s) to document, then write an
integration guide: how a DLL gets in, which thread it starts on, and when the world exists.

### 4.2 Example mod (BUILT 2026-12-22; to be run in the game by the user)

A minimal DLL that reads a character's position and health through the SDK. Built in CI; run in the game by the user
(IN-GAME CONFIRMED on Steam and GOG).

- `examples/first_mod`: one source file, a `CMakeLists.txt` (Visual Studio opens the folder as it is) and a guide. A thread
  logs the build, what the database holds, the player's movement records, and the player's position and health; where a file
  says a number, it sets the player's `BaseSpeedMultiplier`. Since item 3.16 it also logs every captain with their level, their tribe and whom they serve.
- CHECKED without the game: `tests/stand_in_game.cpp` is a program whose PE header says it is a known build, with a database
  made up byte by byte at the real global's address, a function at `System::GetPlayer`'s and an object with a class record. The
  mod, built by CMake, is loaded into it, for Steam and for GOG: it waits for the database and for the player, says what lies
  there, sets the one number and changes nothing else; it leaves an object that is no player alone, and does nothing in a
  program that is no known build.
- It needed one thing the SDK did not have: to ask what an object is. `sow::Cast<T>`, `IsA<T>`, `ClassName`
  (`sdkgen/emit_cast.py`, `include/sow/cast.hpp`) walk the object's class record as the game's own casts do, but go from the 7
  classes whose C++ base is not their record's parent to that base: the records alone would call a `CinematicFireStream`, whose
  C++ base is another, a `CinematicObject`. Every class of BaseClass's line is asked of an object of every class.
- 23 mutants. **Left:** the user's log from the game, on each build.

### 4.3 Class reference site (TODO)

GitHub Pages generated from `data/`: one page per class with members, slots and their evidence.
No game bytes.

### 4.4 Criteria for 1.0.0

Signatures for the named slots; the address library on both builds; the example mod IN-GAME
CONFIRMED on Steam and GOG; CI green; documentation complete.

---

## Traps already met (do not relearn)

- **Whole-program optimization.** Code keeps using `rcx` after a call when the compiler knows the
  callee leaves it alone. An ABI-correct reader lost 157 tables. Drop only `rax` at calls.
- **Pop order.** Handlers pop Lua arguments from the top, so `self` is the LAST cast. Taking the
  first put 142 field accesses outside their class.
- **`r8d` / `r9d`** at the argument check are (arguments, results), not (minimum, maximum).
- **Tables have no terminator.** A walk to the first non-code entry ran into the next table (NPC
  read 156 slots, not 138). Stop at any address code loads with `lea`, and at a scalar deleting
  destructor past slot 0 (every table holds its own in slot 0 alone): a table some code loads
  only where the reader cannot see it (Steam's DRM wrapper) still begins with one. Without that,
  GameModeChangeTrigger read 37 slots on Steam and 35 on GOG, and CGridVisualization and
  WorldUIZoneMap 43 on both, 8 of them an 8-byte class's.
- **Abstract classes** have null constructor and destructor, so a shape scan misses them. Follow
  parent links.
- **C++ overrides by name.** A repeated virtual name in a subclass overrides instead of adding a
  slot, shifting every later slot. Names are unique per inheritance line.
- **A cast is not the method.** Lists that record the cast helper as a method's implementation are
  wrong (GameBase:SetVisible is one virtual call, not `0x403DE0`).
- **Steam's code** partly lives in the protector's region. Take executability from the section
  table, never from section names.
- **A skip is not a kill.** pytest exits 0 when every selected test skips. Without the exe, three
  mutants' tests all skip, and the mutation check would have called them SURVIVED for the wrong
  reason (and a check that took any nonzero exit for a kill would count a collection error as
  one). Outcomes come from the exit code and the JUnit counts: killed only on exit 1.
- **`git diff` misses files.** It ignores untracked files and cannot see a stale generated file
  the generator no longer writes. Delete the generated folder, regenerate, then read
  `git status --porcelain --untracked-files=all`.
- **Branch prefixes.** MSVC's CRT writes `bnd jne`, `bnd jae` and `bnd ret`
  (`__security_check_cookie`, `__chkstk`). A reader that tests `mnemonic == "ret"` or
  `startswith("j")` walks straight past them. Every reader now strips the prefix
  (`vtables.mnemonic`). Measured 2026-12-15 before the fix: the binding reader decoded such
  instructions in exactly those two functions on each build, the vtable reader in none; after it,
  a full scan of both builds changed no byte of `data/` or `include/`.
- **Junk after a jump.** Steam's protected code pads after unconditional jumps with bytes that
  decode as nonsense (`0x6F5FA7A` onward): a linear sweep from a function's start loses
  alignment. Decode by following control flow from an entry (globalobj, flowgraph).
- **Cold parts.** The compiler moves rarely run code into `.pdata` rows chained to its function,
  some with no row at all; a `jmp` there is a jump inside the function, not a tail call.
- **A crash with no `int3`.** The engine's fatal-error report `0x819104` ends with a store to
  address 0 and a `ret`, and MSVC writes no `int3` after its calls: walks that trusted the `ret`
  kept going past it (a type check's failure flag then looked like an argument). A store to the
  null page ends a path.
- **Parameters by position.** `rcx` and `xmm0` are both parameter 1. A callee that reads `rcx` does
  not read a float left in `xmm0`; counting reads by position passed stale registers for
  parameters (`r9` at the object push in 124 handlers, `xmm0` at the guard's destructor in 24).
  Read them by register.
- **The nearest entry is no function's start.** The entries a reader knows include every place a
  byte E8 reads as a call to, so the entry before an address in leaf code (no .pdata row) can be
  false: one three bytes into GOG's leaf constructor `0x1BACE8` decodes back into step at its
  table store and took the constructor's credit. Read leaf code from a real call's target along
  its own flow (`methods.build_of`).
- **The first evidence read decides nothing.** Where several functions bear on one answer, pool
  them, then weigh: the methods of a class are read in an order that follows addresses, which
  differ between builds, and the first one read decided whether an inner object was built.
- **An offset is not a member.** A scan of the code for a displacement finds every class's
  accesses at that offset: the stores at `[x + 0x26A8]` are a 0x26C8-byte class's, while
  CCharacter's `+0x26A8` lies in an object built in place at `+0x2688` and is set through its
  address. A store counts for a member only where its base is an object of the member's class.
- **A register its callers do not read is no result.** A function leaves values in rax and xmm0
  that are not its result: a setter the member it wrote through, NPC::IsFleeing the float it
  compared before returning 0 or 1. What a function returns is read in the register its callers
  read.
- **A test's classes are the catalog's.** `conftest.argflow_classes` gives what argflow reads of
  a class (no table address, no recovered table); anything keyed by table reads the classes as
  `data/<build>/classes.json` has them, recovered tables included. Built from the former, GOG's
  members came out empty.
- **Windows tooling.** PowerShell 5.1 writes a byte-order mark (`facts.load` accepts one). Git's
  `core.autocrlf` is overridden by `.gitattributes` (LF). `vcvars64.bat` prints a harmless
  "'vswhere.exe' is not recognized" line. Pass commit messages from a file, not a PowerShell string.
