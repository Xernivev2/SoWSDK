# SoWSDK roadmap

Status as of 2026-12-14: version 0.1.0 (commit `b9ee980`). Work from the top. Each item states its
goal, its method, what it produces and the measurable checks that close it.

## Where `main` stands (2026-12-19; last release 0.2.0)

| Part | State |
| --- | --- |
| Classes: name, parent, exact size, constructor, destructor | 443 (433 concrete, 10 abstract) |
| Virtual tables with slot counts | all 433 concrete classes (item 3.2); 3 of the 10 abstract classes' tables, recovered from their descendants; a floor for 6 of the other 7; 413 slots declared, each on the class that introduces it, every class on its C++ base (items 3.3, 3.9) |
| Lua handlers decoded | 1,573 in 142 script classes; `self` proven for 1,085 |
| Lua helpers classified | all 50 that 5 or more handlers call, with the Lua type and C value of every fetch and push: 5 fetch, 35 cast, 6 push, 1 stack, 2 shared, 1 raises (item 1.2) |
| Stack effects across calls | 1,549 handlers determined, 0 off their declared results minus arguments; 1 never returns (items 1.2, 1.4) |
| Lua arguments | all 3,254 arguments of the 1,573 handlers traced to where they go (a call's parameter, a slot, a field, the result); none lost; each of the 56 named slots receives every argument of its method (item 1.3) |
| Lua results | all 730 results of the 730 handlers that return one, with their Lua type on every path (730; the 116 a cast reads from its class's `None` are the userdata the class's registration stores there) and value (614); the C type of 1,115 of the 1,160 call results (by their uses, the function's other call sites in the exe, what the function returns, and what a callee they are handed to does with them; item 3.4 in progress) and 25 of the 39 members handlers use; every named slot whose result a handler uses has one (9 bool, 4 object), and 308 of the 400 bool results and 7 of those 9 slots are proven by the callee returning only 0 or 1 (item 1.4) |
| Lua internals | `docs/lua-internals.md`: 51 functions on both builds, the script classes' metatables among them, held to both exes by a test (items 1.2, 1.4) |
| Virtual functions named | 56: 16 signatures proven whole, 40 with proven parameters, none unproven; every proven override declared (1,068; the 294 slots no table decides listed) and slot 0 as each class's destructor; a call to any slot not proven whole warns (C4996) (items 1.5, 3.3) |
| Non-virtual methods named | 744, each the one function a handler calls on self with every Lua argument it uses, or hands the list it pushes: 211 signatures proven whole, 526 with proven parameters and a result nothing uses, 7 unproven; listed in each class's header with both builds' addresses (item 1.7) |
| Free functions named | 23 on each build, each the one engine function a static Lua function's handler calls with every Lua argument, its other calls only keeping the Lua stack: 7 signatures proven whole, 8 with proven parameters, 8 unproven; declared in `include/sow/script/<Class>.hpp` (item 3.10, step 1) |
| Address IDs | 2,668 on each build, every one paired by name and held to its exe: 443 ClassDef records, 433 constructors, 433 destructors, 436 tables, 744 methods, 23 free functions (items 2.1, 3.10), and 77 constructors, 75 tables and 4 singletons' pointers of the classes the exe's texts name (item 3.12) |
| Classes outside the ClassDef line | 73 the exe's own texts name, with their size, table, slot count and constructor, and 4 singletons with the global that holds each (2 of them with a size), declared in `include/sow/named_classes.hpp`; 11 texts refused (item 3.12) |
| Address library | `sow::Init(module)` knows the running build by its PE header and fills one table; `sow::Address(id)` is one memory read; 737 non-virtual methods callable as members and 15 free functions in `sow::script` (items 2.2 to 2.4, 3.10); BUILT, NOT RUN in the game |
| Members named | 292 (143 by accessor rules: 88 the accessor's only effect on self, 32 of them through a leaf method; 20 the field their setter's method stores its argument in; 7 the one field their setter's method writes; 6 the field a virtual accessor's implementations return or store; 4 the field their method returns; 4 from what a setter's handler stores; 14 by two of these; an Is-predicate and its setter naming one subject; 145 by the property their class's reader fills them with, item 3.6, 4 of them quoted by the game's own messages, two of which take the source's name, item 3.12; 4 hand-named with re-checked proofs); 196 table pointers (item 3.1); 35 fields of what 8 members point to, in views, and 7 pointers they hang from that no one has named yet; 32 members their class's constructor fills through their address, the 31 no other rule declares declared `m_pUnk<offset>` pointers saying what it stores there (item 3.4) |
| Class census and method ownership | 5,513 class tables the code stores on Steam, 5,271 on GOG (all 436 ClassDef tables on both); 36,379 functions owned on Steam, 35,605 on GOG; 625 objects built in place inside ClassDef classes' objects and 62 second tables (MEASURED); 53 member pointers and 163 inner objects of ClassDef classes with one candidate class, and 9 objects along globals' paths handlers call methods on, LEADs; alike on both builds (item 3.4) |
| Steam / GOG agreement | 443 / 443 classes and C++ bases, 436 / 436 slot counts, 1,573 / 1,573 methods, 436 / 436 tables' destructors and entries, 255 / 255 classes' overrides, undecided slots and floors, 56 / 56 signatures, 744 / 744 non-virtual methods, 23 / 23 free functions, 2,668 / 2,668 address IDs, 73 / 73 classes and 4 / 4 singletons the texts name |
| Decoder controls (Steam) | 0 / 1,915 fields outside class, 0 / 107 slots outside table, 0 / 943 result counts off |
| Tests | 568 passing (115 read the Steam exe and 17 the GOG exe, so CI skips them); 816 / 816 mutants killed |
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
  5. `python tools/mutation_check.py`.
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

---

## Milestone 1: signatures (0.2.0)

**Goal:** every named virtual gets proven parameter and return types, or a recorded reason why
not. `SOW_UNPROVEN_SIGNATURE` comes off a slot only when every parameter and the return are proven.

**Starting points.** Read in handler listings on 2026-12-14. sdkgen does not decode these yet, so
each is a LEAD until the SDK's own reader reproduces it:

- The Lua stack top is at `[L+0x48]`. Each stack slot is 16 bytes: a u32 type tag at +0 and the
  value at +8. CCharacter:GetHealth (handler `0x1B86A1C`) pushes tag 3 with a float32 (it converts
  the int its implementation returns with `cvtdq2ps`).
- Arguments are popped from the top, so the k-th fetch from the end is Lua argument k (`self`,
  argument 1, is fetched last). This one is MEASURED by sdkgen's controls.
- GameBase:SetVisible (handler `0x31EB7C`) fetches argument 2 with `0x501444`, which returns in `al`.
  The value moves to `dil`, then to `dl` at the call through slot 0x18. So parameter 1 of slot 0x18
  is a byte-sized value from that helper.

### 1.1 Slot guards (DONE 2026-12-14, `5ef635a`)

Both parts had to land before 1.5 writes parameter lists into the headers.

- **Unknown slots warn on use.** Measured 2026-12-14 in the generated headers: named slots carried
  `SOW_UNPROVEN_SIGNATURE`, so calling one failed a `/W4 /WX` build with C4996
  (`test_unproven_signature_warns_on_use`). `Unk_` slots carried no marker, so `npc->Unk_03E()`
  compiled silently, although its signature is just as unknown.
  - **Built:** `SOW_UNKNOWN_SLOT` in `core.hpp`, `[[deprecated]]` with its own message ("name and
    signature unknown"), on all 966 `Unk_` declarations in 65 headers. Regenerating changed only
    those lines and `core.hpp`; `data/` came out byte-identical. The slot probes (`compile_asm`)
    build without `/WX`, so the warning does not stop them.
  - **Checks:** `test_unknown_slot_warns_on_use` (calling `Unk_03E` fails `/W4 /WX` with C4996 and
    the new message); the mutant "unknown slots carry no marker" is killed.
- **Every named slot probed.** Measured 2026-12-14: `test_virtual_slot_lands_where_the_table_says`
  probed 4 slots, and only one of them (0x18, SetVisible) was named. `plan_slots` placed the other
  55 named slots, but no compiled call checked them.
  - **Built:** `test_every_named_slot_lands_where_the_table_says`, one probe function per named
    slot from the committed data (`slot_plan` in `sdkgen/__main__.py`, now shared with `headers`,
    then `derive.slot_names`; CI needs no exe), each calling its slot through the class that
    declares it. The `/FA` listing is split at `PROC` / `ENDP`, and each probe's own call (a tail
    `rex_jmp` at `/O2`) must read byte slot x 8 of the table. All 56 do.
  - **Overloads, MEASURED** on MSVC 19.52.37029 (x64): MSVC pulls every overload of a name up to
    the name's first declaration, in reverse declaration order. Declared `a, f(int), b, f(float),
    c`, the table is `a, f(float), f(int), b, c`; three overloads of `g` also came out reversed. So
    the one-name-per-slot rule is required, not just tidy: once slots get parameter lists, a
    repeated name would be an overload and would move slots. `test_msvc_groups_overloaded_virtuals`
    pins it.
  - **Checks:** the mutant "two named slots swapped" (CCharacter's 0x61 TutorialGameplayShow and
    0x62 TutorialGameplayHide). Seen on a copy: the headers still compile, nothing in them looks
    wrong, and the old 4-probe test passes; the new test fails, naming exactly those two slots
    (bytes 776 and 784). The mutation check kills it.
- **Green:** `python -m sdkgen all` (Steam / GOG agree), 97 tests passing, 16 / 16 mutants killed.
  CI replay (a copy without `local.json`): 81 passed and the 16 listed exe tests skipped; 13
  mutants killed and 3 not run (the three that need the Steam exe). The two new mutants need no
  exe.

### 1.2 Classify the Lua fetch helpers (DONE 2026-12-15, `05072e2`)

- **Method:** for each helper a handler calls on the Lua state (`lua_fetches` in `bindings.json`),
  read its body: the type tag it compares and the register it returns in (`al`, `eax`, `xmm0`,
  `rax`). Do not assume Lua 5.1's tag table (nil 0, boolean 1, lightuserdata 2, number 3,
  string 4, table 5, function 6, userdata 7, thread 8). HavokScript may differ, so read the
  compares.
- **Produces:** `data/<build>/lua_helpers.json`, mapping helper to {Lua type, C type, register}.
  Every helper used by 5 or more handlers is classified; the rest are listed with their use counts.
- **Checks:** pinned tests for `0x501444` and for the number fetcher; a mutant that swaps two
  classifications; Steam / GOG agreement by handler, not by helper address.
- **Measured (Steam; GOG the same at its own addresses).**
  - The Lua stack: the top is `[L+0x48]`; a slot is 16 bytes, a tag dword at +0 (`and 0xF` gives
    the type) and the value at +8; a pop is `top -= 0x10`.
  - `luaL_checktype` (`0x564AF0`) compares the slot's type with its argument t and, on a mismatch,
    passes `names[t + 1]` to the type-error function `0x1D0AD68`. The table `names` (`0x21DAE30`)
    is the engine's own: -1 no value, 0 nil, 1 boolean, 2 userdata, 3 number, 4 string, 5 table,
    6 function, 7 userdata, 8 thread, 9 and 10 function, 11 ui64, 12 struct, then a null. Tags 0 to
    8 are Lua 5.1's; 9 to 12 are HavokScript's.
  - Numbers are float32: the number core `0x1170D70` reads `movss [slot+8]` for tag 3 and parses
    tag 4.
  - Fetchers: `0x501444` boolean to bool in `al` (toboolean, then `setne al`); `0x56C0A8` number to
    float in `xmm0`; `0x5009B0` number to int32 in `eax` (`cvttss2si`); `0x407B80` string to
    `const char*` in `rax` (its check reports the name "string", which is `names[4 + 1]`, and
    `lua_tolstring` returns the string object + 0x14).
  - Casts (35): each ends in `neg al; sbb rax, rax; and rax, <object>`, so the object or null in
    `rax`. 4 of them are seen to check tag 7 (userdata) first.
  - `0x1159618` pushes a boolean from `dl` (tag 1); `0x565800` removes a slot (lua_remove).
  - Shared method bodies (2, added 2026-12-15): `0x5013A8` and `0x1C6624C` do not change the top
    themselves but call the classified fetchers on the Lua state (`0x501444` and `0x407B80`;
    `0x407B80`). Of the 9 then unclassified, exactly these 2 do, on each build.
  - Stack effects across calls (`sdkgen/luastack.py`): the net move of the stack top over each
    function's returning paths, following the Lua state into whichever register carries it.
    `docs/lua-internals.md` takes the engine's Lua apart (the state, the collector, strings and
    their hash, the guard, calls and errors) with both builds' addresses, and
    `tests/test_lua_internals.py` holds it to both exes. Measured on both builds:
    - Raisers: MSVC writes `int3` after a call it knows does not return, and the error chain ends
      in one. `luaD_throw` (`0x1D0A230`) throws a C++ exception while a protected call is under
      way, and otherwise calls the panic function at global +0x588, if one is set, then jumps to
      the panic report `0x1D09138`, which ends in `int3` with no path to its return. (Corrected
      2026-12-15: this entry called `0x1D09138` the panic function.)
    - Lua C API entry points are recognized by `mov eax, 0xFFFFD8F0` then `cmp edx, eax` (the
      -10000 registry index) in their first block.
    - The stack guard: every handler (through its argument check) and many helpers build a guard
      frame; its destructor pops, or pushes nils, until the count is `n - args + results`, unless
      the status is the error status (0xFFFFFE0C at +0xBC: `luaD_throw` writes it, the only `mov`
      of that value there in the exe). So a guarded span moves the top by exactly
      `results - args`, whatever happens inside it.
    - An indirect `jmp` through a field with no index register (as the allocator is called) is a
      tail call; any other may be a switch, and leaves the effect unknown.
      `__security_check_cookie` does not move the top. The search goes 14 calls deep, where it
      saturates (14 and 16 give the same answers).
    - PREMISE (corrected 2026-12-15): inside an API entry, a call given a stack-frame result
      buffer in `rcx` and the Lua state in `rdx` (the VM's table access, as in `lua_gettable`)
      leaves the top where it found it; every other call is followed. It was first written for
      every call inside an entry, which `lua_getfield` (`0x4081E4`) disproves: its own call
      `0x4082D8` (`lua_pushstring`) pushes the key through `lua_pushlstring` (`0x408300`, which
      stores `top + 0x10` at `0x40841E`); with the deeper search `lua_getfield` is measured +1.
      The table access reaches the call routine within three calls, so no walk can bound it.
    - PREMISE: the GC hook (GC state +0x128, given its userdata at +0x50, the main Lua state)
      leaves the top alone. In the game's own state no hook is set: the state constructor copies
      it from the settings, whose default is null, and the game's state creator keeps that.
    - The handler control tests all of it without applying the handler's own guard: on each build,
      1,538 handlers have a determined effect and all 1,538 move the top by exactly their
      declared results minus their arguments (22 are not determined). No result depends on
      the order of queries (both caches are keyed by the remaining depth). (Updated 2026-12-15 by
      item 1.3: 13 more handlers have argument counts, and a store to the null page ends a path;
      1,547 are determined, all on their declared results minus arguments, 25 are not, and
      System:ForceAISpawnWithName never returns. Updated 2026-12-16 by item 1.4's limit E:
      luastack follows the VM's table internals, which call each other (each with its least
      effect), and guards built inline: 1,549 are determined, Math:Ceiling and
      ParticleSurface:Cast among them, and 23 are not.)
  - With it, all 50 are classified (5 fetch, 35 cast, 6 push, 1 stack, 2 shared, 1 raises):
    every fetcher, the string and struct fetches included, and every cast pops one slot. The
    object pushes `0x4FDF5C` and `0x79FC30` push one inside their own guards; `0x4FFC8C`,
    `0x115D200` and `0x1D0B7FC` (the shape of `lua_pushfstring`) push one across their calls. All
    five are kind push, through calls. `0x1D0ABA4` raises on every path.
  - Fetches and pushes through calls, read to the end (2026-12-15, `sdkgen/luaforms.py`), the
    same on both builds:
    - Type predicates: the engine tests a slot's type with functions of (L, index) that return 1
      or 0: `0x564BE8` (reached through `0x1159390`) is 1 for a table or a struct (tags 5 and 12),
      `0x5644D4` for nil, `0x564CA8` for a userdata (tags 2 and 7). sdkgen runs each candidate on
      a small emulator (`sdkgen/emulate.py`) once per tag, and once with no slot at the index.
      `lua_type` (`0x564B2C`), which returns the tag itself, is not one.
    - The struct fetch `0x407BAC` (397 handlers) takes a record reference: its filler
      `0x4092D4` (through `0x407FF8`) reads fields 1 and 2 of a table or a struct, zeroes the pair
      for nil, and raises a type error for anything else. A type gate follows each path with the
      tags the argument may still have and keeps those of the paths that return: 0, 5 and 12 (nil,
      table or struct). It returns in `rax` the descriptor's matching 40-byte record (`0x278540`, a
      binary search on the dword at +4) or null.
    - The object pushes `0x4FDF5C` (129), `0x79FC30` (9) and `0x4079FC` (the list's element
      push), three identical copies: the engine object in `r8`, the script class name in `rdx`.
      Inside a guard for one result they read the object's ClassDef (`0x274A90`:
      `[[obj + 0x78]]`) and pass it with the name to `0x4FE1C8` (LEAD: the class match). Then they
      push the object's script userdata: the cached one (`0x4FE0E0`, a two-level table indexed by
      the id at `[obj + 0x38]`) when it is a userdata whose wrapper returns this object, else a new
      full userdata (tag 7: `0xF778A0` through `0x406178`; its payload at +0x20 is a C++ wrapper
      built by `0x4061A0`), falling back to the class GameBase. A null object, or one the class
      match refuses, gets the class's field `None` (`GameBase.None` as the fallback; a state that
      cannot happen faults on a store to address 0).
    - The record push `0x4FFC8C` (60): a database record in `rdx` (the getters pass
      `[obj + 0x1C0]`). `0x4FFCB0` writes its pair (`[[rec + 0x18] + 0x50]`, and `[rec + 4]` when
      bit 1 of `[rec + 1]` is set), then `0x407C9C` pushes the reference already made for that pair,
      or a new table (lua_createtable, then keys 1.0 and 2.0 set to the pair's halves as light
      userdata) with the metatable `WBRecordMT`, made on first use with `__tostring` and `__eq`. It
      is the struct fetch's inverse.
    - The list push `0x115D200` (20): a container in `rdx` (begin and end pointers, 40-byte
      elements). `0x406AEC` calls the global `WBLinkedList.New`, requires a table or a struct back
      (a store to address 0 otherwise), then calls its `Insert` for each element with the object
      push of `[element + 0x20]` as GameBase.
    - The format push `0x1D0B7FC` (7) is lua_pushfstring: the format in `rdx`, its values
      after it. `0x1D0B820` formats into a stack buffer, hashes and interns the text as
      lua_pushlstring does, and pushes a string (tag 4).
    - Rules, each with its own test and mutant: a type gate for fetches through calls; tags stored
      through a stack temporary (`mov dword [tmp], tag`, then a 16-byte copy to the top, as
      lua_createtable and lua_pushfstring do) count as tag stores; four push forms (object,
      record, list, format) read from the code's shape. The build comparison now holds every
      field of every helper except its address, its counts and its free-text reason.
- **Built:** `sdkgen/luahelpers.py`, `sdkgen/luastack.py`, `sdkgen/luaforms.py` and
  `sdkgen/emulate.py`, run by `scan`. `data/<build>/lua_helpers.json`; a section in each
  `report.md`; the build comparison pairs helper calls by handler, every field compared: 0 of
  1,573 handlers (3,670 calls) differ. `docs/lua-internals.md`, held to both exes by
  `tests/test_lua_internals.py`. Forty-two mutants for this item, all killed.
- **Closed:** all 50 helpers that 5 or more handlers call are classified, with the Lua type and
  the C value of every fetch and push. Nothing is left open in this item.

### 1.3 Argument flow (DONE 2026-12-15, `07e9dc0`)

- **Method:** extend the handler walk to follow each fetched value from its helper's return register
  to the register it occupies at the implementation call, or at the call through self's table.
  Win64 places arguments in `rdx` / `r8` / `r9` or `xmm1`..`xmm3` by position, then on the stack.
  Conversions on the way (`cvttss2si`, `movzx`, `test` + `setne`) change the C type: record them.
- **Produces:** per binding, [(Lua argument k, helper, C type, call parameter index)].
- **Checks:** SetVisible gives `(bool)` on slot 0x18; a control binding with a float argument; no
  binding has more call parameters than `lua_args - 1`; a mutant that reverses the pop order.
- **Measured (Steam; GOG the same at its own addresses, `data/<build>/arguments.json`).**
  - All 3,254 Lua arguments of the 1,573 bindings have a status, and the walk loses none: self
    1,085, flows 1,447, receiver 493, discarded 220, condition 5, computed 2, read inline 2.
    Flows, merged per call site and target: call 1,487, table 144, slot 57, field 55, result 37,
    global 8, path 6.
  - Each of the 57 bindings that name the 56 slots passes every argument to that slot's call.
    SetVisible: argument 2 (`bool`) in `rdx` of slot 0x18, which reads it. TeleportToPoint:
    arguments 2 to 4 (`float`) in `xmm1` to `xmm3`. SetDepthOfField: eight parameters, 5 to 9 on
    the stack at `[rsp+0x20]` to `[rsp+0x40]`.
  - Controls, both in each `report.md`: no call receives more Lua arguments than its handler has
    besides self (0 of 1,688 calls); every return leaves the modelled stack results - arguments
    slots from where it came in (0 of 1,564 handlers off, 8 not determined, 1 never returns).
    The second is luastack's handler control measured another way: where both decide a handler
    they agree, and the walk decides 17 of the 25 handlers luastack does not.
  - What the walk follows, each rule found on the code and held by its own test and mutant:
    - Pops in order from the top; `lua_remove(L, i)` by its index, also inlined (a `rep movs` onto
      base + 16 (i - 1), then the top lowered); bodies that take arguments, walked with the stack.
    - Parameters are read by register: a callee that reads `rcx` does not take a float left in
      `xmm0`, its position twin. Read by position, stale registers passed for parameters: `r9` at
      the object push in 124 of the 125 Create handlers, a float in `xmm0` at the guard's
      destructor in 24 handlers.
    - Calls through a table name whose table: self's (a slot), a global's object or one along its
      path, an object in a field of self, an argument's object or one in a field of it. Ten
      bindings fetch an object inline: they take the userdata's payload at +0x20 and call slot 1
      of its table, which returns the game object; that object is argument 1, `this` of the
      implementation (AttachCombatProp: `0xE7C5C0(arg1, CombatProp*, arg3)`).
    - Singletons (`sdkgen/globalobj.py`): 128 bindings call through the object the global
      `0x26FF058` holds (127 its slot 13, which receives their string argument in `rdx`; what it
      returns is pushed as an object, or cast).
      Every reference to the global is found and decoded (264: 263 `mov`, one `cmp`); its two
      stores are a teardown that empties it and `0x117CFF3`, which stores what constructor
      `0x1198158` builds on 0x18 fresh bytes; that constructor's table `0x22C0B28` has 17 slots,
      so slot 13's implementation `0x2F9FB4` is read like any callee (it reads `rdx`).
    - Inlined searches (7 bindings, seven global tables, their elements at `[*g + 0x38]`): an
      argument compared for equality with the elements hands on the entry found
      (MarkQuestComplete: `0x103EF50(entry)`).
    - What a branch chose (4 bindings): where two paths meet holding different constants, and
      the branches between them test one argument, the register holds that argument (an inlined
      `lua_toboolean`; HasTag's search result). A zero test of it knows each constant again, so
      TriggerBehaviorStateDispatchEvents' type-check flag is not taken for an argument.
    - Arithmetic with itself or a constant keeps an argument, recorded (SetOptionalDistance
      stores argument 2 squared at self + 0x150); a `setcc` after a test of it gives a bool (10
      results).
    - Results: 37 handlers push a value computed from an argument inline (a store into the new
      top slot).
    - Control flow (`sdkgen/flowgraph.py`): a jump into cold code the compiler split off and
      `.pdata` chains to the same function is a jump (4 such jumps); a path that falls into a
      place jumps reach meets the paths that jump there; a block the reader cut for length goes
      on (no real block is: `vtables.BLOCK_CAP` is 4,096, the longest block any walk meets is
      1,083 instructions). The engine's fatal-error report `0x819104` (3,226 call sites) stores to
      address 0 on purpose: a store to the null page now ends a path (luastack), so
      System:ForceAISpawnWithName, which always calls it, never returns.
  - Statuses that are not flows, each read on the code: the 4 bool conditions choose between
    two engine functions (`selects`: EnableCombatWidget calls `0x437A9C` when true, `0x188BFA4`
    when false); DEBUG_AnimateRecoil's search is used by nothing. Math:Modulus computes `a % b`
    itself. ParticleSurface:Create reads its argument 1 (the class table) by index, and
    type-checks its argument 3 inline and drops it.
  - Limits, each with its method:
    - 8 handlers' returns are not determined: each reaches a call, passed the Lua state, through
      the table of an object other than self whose class the walk does not know. The
      method is that object's class, which item 3.4 (pointee types) reads; its slot's
      implementations then give the move, as they already do through self's table. (Item 1.4
      found the cause elsewhere and decided all 8: see the correction below.)
    - The one call in a loop over an array of objects (AdvanceDemoSequence: slot 4 of each
      element) names the owners its first two passes read, marked `in_loop` (the first pass's
      only, since item 1.4: see the correction below). CLOSED 2026-12-16: where a place is
      reached again over a backward jump with one register holding the same global path moved by
      a constant (the loop's cursor, `add rbx, 8`), the walk takes the loop once more with it at
      every element ("8i"), and the flow through every element covers the first pass's at the
      same site: AdvanceDemoSequence calls slot 4 of `[[[[*0x26FFA98 + 0xA60] + 0] + 0] + 8i]`,
      each element of the array the container at `+0xA60` holds. What class the elements are is
      item 3.4's (pointee types).
    - A global's object is read through its constructor only when every store into the global
      is understood; one is called through with arguments, and it is. Of the other 12 globals the
      bindings store into or search through (Steam), 9 cache a database record found by name
      (`0x45A0E0(db, hash(name))`, not a constructed object): the method is to read that name,
      which names the table each inlined search goes through. 3 have a reference in code no
      decoding reaches yet (behind a switch table, a short jump, or a pointer with no padding
      before its function): the method is to follow MSVC's switch tables, short jumps, and the
      code pointers stored in data. Each refusal rule (an unconfirmed reference, an address taken
      or stored as data, a store that does not say what it stores, no or two constructors, a
      constructor with no table, a value the walk cannot name) has a synthetic test and a
      mutant.
      CLOSED 2026-12-16 by those methods (`sdkgen/globalobj.py`, `flowgraph.cases`). Every
      global a binding reads is read now, not only those it calls through: 19 on each build
      (`globals` in `arguments.json`, a row per kind in each report, held by the build
      comparison). The 8 database records are named by the string their key is made from
      (`0x45A0E0(db, 0x115B52C(buf, "Quest/Quests"))` on Steam): Quest/Quests,
      Presentation/Relays, Combat/Attack, Faction/LocationLists, Faction/CountFilters,
      Faction/Definition, Client/PlayerMovement and AI/SpawnAmbient/SpawnScenarioOverrideList. A
      singleton whose constructor stores its own `this` (from rcx, or from the home slot it saved
      it in) holds the object that constructor builds: 5 globals hold an object with a table
      (17, 40, 30, 2 and 1 slots), 3 one with none (CAvianMgr's `0x2A86878` reports a second
      instance first; that report never returns, so its path stores nothing); `and [g], 0`
      empties a global. A reference is confirmed now behind MSVC's jump tables (`cmp i, n; ja`,
      then `[base + i*4 + table]`, or a byte table first), from code pointers stored in data,
      from the end of a function decoded before a packed leaf, and by the function .pdata says
      holds it before any nearer entry (a call's target inside `0x1DF596`'s instruction read it
      as `add eax, imm32`); a place no decoding reaches whose every reading only reads the global
      no longer blocks (Steam's one in the DRM wrapper's `.bss`). 3 remain on each build, the
      same: `0x26FEFE8` and `0x26FFAA8` hold a member (+0x60, +0x40) of the object the storing
      function is called on, `0x26FEFD0` what a call left in a frame area it was given: their
      type is item 3.4's (pointee types), whose method reads those members and outputs. Each new
      rule has a synthetic test and a mutant.
- **Built:** `sdkgen/argflow.py` (the walk), `sdkgen/arguments.py` (`arguments.json`, the controls,
  the build comparison), `sdkgen/flowgraph.py`, `sdkgen/globalobj.py`; `scan` writes
  `data/<build>/arguments.json` and a section in each `report.md`; the build comparison holds
  every binding's statuses, fetches, targets and parameters, and the resolved globals: 0 of
  1,573 differ. `BindingReader` reads an argument count reaching `r8d` through another register
  (13 more handlers, System:IsDayTime among them). 48 mutants for this item, all killed.
- **Corrected 2026-12-15, by item 1.4** (the counts above are as 1.3 measured them):
  - The 8 undetermined handlers were the walk's error, not the engine's: it kept a register
    across calls that write it. GetDesiredGangSize sets `rdx` to the Lua state, then calls
    `0x500930` and `0x501308`, which both write `rdx`; the walk still held the Lua state there, so
    `0x1AC7B98`, a game function that never reads `rdx`, looked as if given it. MSVC keeps a
    volatile register across a call only when the callee leaves it: the walk now drops one a
    callee is seen to write on a path that returns, and every one after a call through a
    pointer. What it cannot read proves nothing and keeps the register, since whole-program
    optimization lets a caller rely on what a callee leaves (FortDefenseEliminateFactionMember
    reads self from `r11` after calls to `0x565800` and `0x1E6474`). All 1,572 handlers that
    return are now decided, 0 off. The two rules for a call given the Lua state, through self's
    table and to an import inside a callee, met only that stale register on both builds (12 and
    6 calls in 1.3, none now); they stand for code that does pass it, held by a synthetic test.
  - Three flows were stale registers and are gone: SetCinematicReference's call of `0x2F7CE8` on
    self (`0x274A58` writes `rcx` first), argument 3 in `r9` at ForceAISpawnerSet's `0x1A917C4`
    (`0x565800` writes `r9` first), and AdvanceDemoSequence's second pass through its loop
    (walked again only because a stale value told the passes apart). Three are new, from MSVC's
    null select (`neg al; sbb r, r; and r, obj`: the object or null): ForceAISpawnerSet's
    argument 3 in `r8`; DEBUG_GetNPC's object, found by argument 2 through slot 13, in `r8` of
    `0x1B70F90`; SetCustomHuntLoopObjects' arguments 2 and 3 in `rdx` and `r8` of `0x17E7974`.
    At call sites in 15 bindings, `rcx` no longer reads as the Lua
    state where a callee had written it. Flows by target: call 1,488, table 143, the others as
    above; 1,688 calls checked, none over; no argument's status changed.

### 1.4 Return flow (DONE 2026-12-15, `f0d3f23`)

- **Method:** after the call, which register the handler consumes (`al` bool, `eax` int, `xmm0`
  float, `rax` pointer) and which tag it pushes. A handler with `lua_results == 0` returns `void`.
- **Checks:** GetHealth's implementation returns int and pushes a number; every handler's push count
  equals `lua_results` (already 0 / 943 off).
- **Measured (Steam; GOG the same at its own addresses: the build comparison holds every binding's
  results, returns and members, 0 of 1,573 differ).**
  - GetHealth: `0x17DC5E8` returns `eax`, which the handler converts as a signed integer
    (`cvtdq2ps`) and pushes as a number: `int32`. With no self it pushes 0.
  - Every one of the 730 results of the 730 handlers that declare one is read on every path (none
    lost; the walk's stack at every return holds the declared results, 0 of 1,572 off). Its Lua
    type is known on every path for 614; the other 116 are read from a Lua table at run time (a
    cast's `None`, through the VM's table access; typed since, by limit E below: all 730). Its value is known on every path for 611: a
    call's result, a member, an argument, a constant, or a value computed from them.
  - Pushes by Lua type: userdata 429, boolean 324, argument (left in place) 126, table read 117,
    number 113, table 89, table or struct 24, string 3, nil 2.
  - The 855 calls whose result a handler uses, by the C type the uses prove: bool 276,
    `BaseClass*` 149, `int32` 43, `void*` 30, float 9, not proven 348. The 39 members a handler
    reads and uses: float 9, bool 7, `int32` 3, `uint16` 2, `void*` 2, `BaseClass*` 1, double 1,
    not proven 14.
  - The 57 bindings that name the 56 slots: 13 use the slot's result, each with its C type (9
    bool: GetVisible's slot 0x19, HasTag's slot 0x3B, which also receives the tag; 4
    `BaseClass*`); the other 44 handlers return no result and do not use the slot's.
  - Each rule was found on the code and is held by its own test and mutant (`tests/test_returns.py`
    pins one handler per rule):
    - A call's result: `rax`, and `xmm0` unless the callee leaves it as it came in (a float
      function's result also beside what 1.3 carries from one argument in `rax`:
      GetRestockWaitTime's `0x1ABE5B0`). A member read is a value the same way (GetCaptureAmount:
      the float at self + 0x594).
    - Widths: the narrowest read before any conversion or setcc (after one, the register holds a
      new value: HasFactionMemberAtPosition tests `0x16E128`'s pointer with `test rax, rax`, so
      it is no bool); a conversion reads what it converts (`cvtdq2ps` dwords, `cvtsi2ss eax` four
      bytes); a member's width is the one it is read from memory at; `movzx` and `movsx` record
      the sign of a narrow integer (GetCount: `uint16` at self + 0x244).
    - Through frame slots, `setcc` after a test of a result, a constant a test of one result
      chose, and MSVC's null select (`neg al; sbb r, r; and r, obj`: DEBUG_GetNPC pushes slot
      13's object or null). A setcc on flags a test of a constant decides is that constant
      (IsObjectOfType's false path); a member compared with zero where it lies is tested
      (GetEnabled); `and dword ptr [top + 8], 0` stores false (GetHierarchyTutorialViewed).
    - Pushes: a push helper's value register, Lua type and C type (and an object push's class,
      named in its string); a thunk or a wrapper of one inherits it (`0x1159380` is `jmp
      lua_remove`; the list push `0x115D200` swaps `rcx` and `rdx` into `0x406AEC`); an inlined
      push's tag at the new slot's +0 (an immediate, a register holding one, or nil by `and`) and
      value at +8; another callee's pushes, walked with the caller's registers (the Create body
      pushes the object slot 14 of `0x26FF058` makes); the VM's table access leaves a table read
      in place of its key. Paths that push one slot differently leave one slot with each way;
      paths that hold different call results are walked apart.
    - C types: each use proves what its own conversions show, in order: a transform before the
      conversion (a bit taken out of a word: GetFactionPlayerOwned's bit 27) proves nothing,
      one after it changes only the converted value (ScriptTimer:GetTickLength: the `int32` at
      self + 0x140, scaled to seconds). `int32` / `int64` from a signed conversion of 4 / 8
      bytes, `uint8` / `uint16` (`int8` / `int16`) from a narrow `movzx` (`movsx`) then one;
      bool for one byte used as a truth value (tested at one byte, or pushed as a Lua boolean;
      IsDayTime tests `0x43CE3C`'s `eax`, so it is no bool); float / double from `xmm0` read
      four / eight bytes wide or converted; an object push's C type; `void*` for a record or list
      push; `const char*` for a string.
- **Limits, each with its method:**
  - Calls' results used without a proven C type: 348 of 855 when the item was done; 526 of 1,161
    since the correction below lists every call whose result a handler uses. 275 are only tested
    at four bytes, and 253 of those are Lua's own: `lua_type` (through its thunk `0x115F8BC`, 127
    handlers) and the table-or-struct predicate `0x564C90` (126), both `int` by
    `docs/lua-internals.md`. Method: the same rules at the function's other call sites in the
    exe (any caller that pushes, converts or stores the result proves its type), and the
    callee's own returns (each returning path's `rax`, read as 1.4 reads a handler's values).
    CLOSED 2026-12-16 by that method (`sdkgen/callsites.py`, `sdkgen/implreturns.py`): a direct
    call's result whose type the handler's uses leave open takes the uses at every confirmed call
    site of the function in the exe, read as wide as the widest site reads it (a type every caller
    shares holds what each reads; a site that returns the value or hands it to a call reads none
    of it), then what the function returns. 349 more are typed: 281 `int32` (133 by the compares
    at `lua_type`'s 7 other call sites, 146 because the callee returns only 0 or 1 in eax, the
    table-or-struct predicate among them, 2 by the sign of the branch after their test), 65
    `void*` (41 by other call sites, 24 read through as addresses in the handler), 4 `uint32`
    compared and branched on unsigned; one bool is withdrawn (below). 177 of 1,161 remain: 137
    calls through a table (125 the object slot 13 of `0x26FF058` makes, handed to the object push
    `0x4079FC`, which only tests it for null), 33 direct calls, 2 indirect calls and 5 frame
    outputs, whose uses hand the value on or test it at 8 bytes. Their type is that of what the
    call returns (the object a constructor or a factory builds, a member of known type): item
    3.4, next.
  - A bool is a byte used as a truth value: MSVC returns and tests a bool so, and a `uint8` used
    only so would read the same. Method to tell them apart: every implementation's returns
    (`setcc`, or the constants 0 and 1 in `al`). CLOSED 2026-12-16 by that method: each bool
    call result's callee is read (`implreturns.py`): 308 of the 400 return only 0 or 1 in al on
    every path (their `proof` in `arguments.json` says so), and none returns another value in
    that byte (none is a `uint8`); every implementation of 7 of the 9 bool slots does too (each
    signature's `ret_proof`). A bool's other call sites are read too: Faction:IsPlayerFollower
    tests one byte of `0x16E128`'s result, which its 26 other call sites read all 8 bytes of (a
    pointer, as HasFactionMemberAtPosition tests it), so it is no bool (`not_bool`). The other 92
    results' callees, and HasTag's and AttachObject's implementations, return a byte read from
    memory or call through a pointer: the member's type and the pointer's callee decide them,
    item 3.4. The rule itself was corrected on the way: a byte compared with a value other than
    0, tested under a mask, or branched on as a number is no truth value
    (`argvalues.compare_use`): CPlayerObj:OnNPCReleasedFromCage's byte at argument 1 + 0x3880,
    compared with 0xFF and with another byte, is a `uint8`, not the bool it was.
  - 116 results are read from a Lua table at run time: their type is the table's entry (a script
    class's `None`). Method: the script class's registration, which stores those entries. CLOSED
    2026-12-16 by that method (`sdkgen/registry.py`, `sdkgen/argslots.py`). A table read now names
    the table it reads: the walk follows whole 16-byte Lua slots (copies, stores over a slot, the
    registry's slot `[[L + 0x10] + 0x1D0]`), so a cast's fallback is `registry[class].None`, or
    GameBase's. Every reference to the text "None" is followed to where it goes: 130 become Lua
    strings (the casts' and the object pushes' reads, the registrations' stores) and the rest are
    C++ data (163 on Steam; 165 on GOG, whose `0xF25620` logs it as a default name twice more).
    Each function that makes it a Lua string is walked, and a store helper's callers with it: each
    of the 125 object classes' registrations stores a userdata (tag 7) at its metatable's `None`
    (124 through the store helper `0x1CFF73C`, ParticleSurface inline), each of the 200 record
    classes' (whose names reach `luaL_newmetatable` through a buffer filled by `strncat_s`) a
    table or the global `WBNullRecord`; no store is left unnamed, no Lua use unread. All 116
    results are a userdata on every path (`metatables` names whose), so all 730 have their Lua
    type. PREMISES, each named: nothing replaces a class's `None` (the class table is also a
    global, so a script could), an inlined copy of the VM's table read reads what the VM's read
    does (ParticleSurface's lookups, accepted where the VM's own access stores at the same place),
    the VM's table store and a collection step leave the top alone, and `strncat_s` appends.
  - Faction:DEBUG_GetFactionBundleCountX and Y push a field of a frame area a callee fills.
    CLOSED 2026-12-16: a frame area a call is given the address of holds what the call left
    there, from that address to the next frame address the code takes (at most 0x400 bytes),
    until the handler stores there itself (`{"kind": "output", "call", "via", "offset"}` in
    `arguments.json`). X pushes `0x4B3B24`'s dword at +0x2C, converted as a signed integer
    (`int32`), Y `0x4B3A24`'s; 11 such outputs in 10 handlers.
  - The strings GameBase:GetName, ParticleSurface:Cast and Serialize push go through
    `lua_pushstring` and `lua_pushlstring` (`0x408300`). CLOSED 2026-12-16: `lua_pushlstring` is
    recognized by its shape (it builds its slot on the stack: tag 4, and the string its one call
    makes from the caller's `rdx` and `r8`), so its `rdx` is the value. GetName pushes
    `0x1152388`'s name (`const char*`, its first proven string) or a constant; Serialize and
    Cast push the constant "ParticleSurface", Cast through a callee walked for its stack, which
    now gets the caller's registers too. Corrected 2026-12-16 (limit E): they never push it. The
    string is the key of an inlined registry lookup, which leaves the class's metatable in its
    slot; the walk kept the string there because it did not follow a store over a slot. They push
    the metatable's `None`.
  - A value a call computes from one argument was carried in `rax` only. CLOSED 2026-12-16: a
    direct call's float result carries it in `xmm0` as well, and a use of such a value is a use
    of the call's result too: Math:Ceiling, AISpawnerAmbientSet:GetRestockWaitTime and
    GameBase:GetDistanceToObject push their argument through the call, and their calls keep the
    `float` their uses prove.
  - A use "passed" to a callee was one the callee may read: it reads the register before writing
    it, or calls through a pointer with it unwritten. CLOSED 2026-12-16: one the callee only
    hands to a call through a pointer (an import thunk among them: `ceilf`, `floorf`) is marked
    `forwarded` (10 parameters, 12 uses of a call's result).
- **Corrected 2026-12-16** (closing the limits above):
  - A call's result that carries an argument (1.3's rule) is a use of that call's result as well:
    `returns` lists 306 more calls (bool 125, `int32` 2, not proven 179): 1,161 calls, 635 with a
    proven C type. Every result's value is now known on every path for 614 of the 730 (611
    before: GetName, DEBUG_GetFactionBundleCountX and Y).
  - A call through a global's table names the function there on every path (it did only on a
    path that passed a Lua argument, so one call site read two ways): 125 bindings' targets gain
    it, and the walk reads two more globals (`0x26FEFD0`, `0x26FEFE8`; neither resolves).
  - C types: the first conversion each use makes says what the value was (`cvttss2si` after
    `cvtss2sd` reads a double), and an integer moved into an xmm register (`movd`) and converted
    (`cvtdq2ps`) is an `int32`.
  - Flows by target: call 1,491 (three more: an argument a float result carries, handed on in
    `xmm0` and forwarded), result 40 (three more); no argument's status changed; the controls
    check 1,691 calls, none over. `lua_helpers.json` is unchanged. Steam and GOG agree on every
    binding and on the three globals. 31 new mutants: 277 in all.
- **Corrected 2026-12-16** (closing limit E, each with a test that fails without it):
  - A store over a slot below the top replaced nothing in the walk's model of the stack: an
    inlined lookup's value, or `lua_insert`'s and `lua_remove`'s moves, kept the slot's old
    record (ParticleSurface's string above). A whole copy now moves the slot's entry; anything
    else is a new record.
  - A compare of two constants was taken without its width: inside `lua_getfield`, `cmp edx,
    eax` with -1 and -10000 took the pseudo-index branch. It is now computed as the processor does
    it (zero, sign, carry, overflow at the operand's size); `movsxd` sign-extends a 32-bit
    constant; a frame address, like an image address, is not null.
  - Paths meeting at a place merged even when a constant in a register the place's first compare
    reads differed between them, so a path was cut where it differed: ParticleSurface's GameBase
    fallback was never walked, and in 7 handlers' inlined binary search of a record cache the
    signed compare of the count at +0x28, less one, with the search's low end (`cmp esi, edi;
    jle`) was never seen. They are walked apart now.
  - Values measured from the top were not rebased when a callee's pushes moved it; a callee that
    leaves the stack in a few shapes lost it (it is gone on from in each now, up to four); a
    callee's guard was not applied; a thunk was a call level of its own.
  - A loop that compares its counter with a constant bound could end the walk inside it: the
    compare decided every pass the walk took (a count stepped by `add` was followed, and one
    stepped by `inc` or `dec` now is too), and a pass that came back holding nothing else new was
    not walked again. A register that comes back over a loop's edge holding a constant other than
    one the place held before is now the loop's counter, unknown from there, and the loop is
    walked once more (`argvalues.counters`), so its exit is reached; no test is said to choose a
    counter (System:ClearCustomGPSPath's index is not its count). A loop's edge is a jump back to
    a place that leads to the jump again (`flowgraph.closes_loop`); every jump back was taken for
    one, but MSVC also jumps back into the main line from a branch's tail laid out after the `ret`
    (Faction:DoJobsOverlap's flag), which closes no loop.
  - A tag the walk knows decides a type check of it: ParticleSurface:Create's generic-key lookup
    (`0x563B58`, for a key that is no string) is never reached with its constant key "PrefabName",
    and its `returns` entry is gone.
  - luastack treated a jump into a chained part of the same function as a tail call, losing the
    guard built before it, and read an API entry's own body as an API body only when a caller
    asked.
  - Data: the 116 reads typed (`results_control`: 730 typed, 0 read at run time); 1,160 call
    results in `returns` (983 with a C type: ParticleSurface:Create's unreachable `0x563B58` above
    is gone); 124 Create handlers' object push gains the path where it names its class; `premise` lists the inlined
    reads' stores (ParticleSurface:Cast and Serialize, 3 bindings rely on a premise). Steam and
    GOG agree on every binding and on the registry (the C++ uses of "None" aside).
- **Built:** `sdkgen/returns.py` (results, returns and members, the C type rules, the results
  control, the build comparison); `sdkgen/argvalues.py` and `sdkgen/argcallees.py` (argflow's
  value and callee rules, split out to keep each file under 1,500 lines); `arguments.json` gains
  `results`, `returns` and `fields` for every binding, and each `report.md` the rows above. The
  walk keeps a volatile register across a call only where the callee leaves it (see 1.3's
  correction). 69 mutants for this item, all killed.

### 1.5 Emit signatures and overrides (DONE 2026-12-15, `f69fc86`)

- **Method:**
  - Overrides: a class overrides slot i when its table holds a different function there from its
    nearest ancestor that has a table. Each override is declared on the class with the slot's
    name, marker and signature, and with C++'s `override`, so the compiler refuses one that
    would add a slot instead. The slots an abstract class introduces have no known overrides (its
    table is not read): item 3.3's method, the store sequence in each child's constructor chain,
    gives them.
  - The destructor: slot 0 is MSVC's scalar deleting destructor when it takes its flags in `edx`,
    tests bit 0 and, when set, frees exactly the class's size. It is declared `virtual ~Class()`,
    protected (the engine makes and destroys its objects, so `delete` on one does not compile), and
    again with `override` on every class whose slot 0 is its own.
  - Signatures: the parameters are the Lua arguments the naming binding passes, at their positions
    and with their C types (item 1.3), plus a constant it passes that an implementation may read.
    Completeness is read at the call site: a call through a table follows the standard ABI, so a
    parameter register carries a parameter only if the call site wrote it since the last call
    that changes it (item 1.4's rule); any other register the call site leaves written must be read
    by no implementation in the declaring class's subtree. The return type is the one the
    binding's use of the result proves (item 1.4). Parameter names follow LithTech style (`b`,
    `f`, `n`, `p`, `psz`): the subject of a one-parameter method named verb + subject (Set, Has,
    Is, Attach, Detach, Clear, Apply, Release, Show, Allow, Reset, Add, Remove, Enable, Disable),
    otherwise `bArg1`, `fArg2`.
  - Markers: none on a proven signature; `SOW_UNPROVEN_RESULT` when the parameters are proven and
    no binding uses the result (declared `void`, which is safe for a result in `rax` or `xmm0`);
    `SOW_UNPROVEN_SIGNATURE` otherwise, with the reason in `data/<build>/derived.md`.
- **Measured before building (Steam; GOG the same):**
  - 397 classes have a table and a parent with one: 1,257 overrides on each build. 30 classes have
    an abstract parent; their slots up to the nearest ancestor's table compare with that table.
  - Slot 0 of all 431 tables passes the destructor test on both builds. GameBase's ClassDef
    destructor (`0x7D4AC8`) is `mov rax, [rcx]; xor edx, edx; jmp [rax]`: the engine destroys an
    object through slot 0 with flags 0.
  - At each of the 56 named slots' calls, the parameter registers written since the last call that
    changes them are the Lua arguments, except: GetTriggeringObject and GetTriggeringCharacter
    (TriggerSpatialBase, PhysicsTestRay) leave `r8 = 0` written, for the null path's push, and no
    implementation reads it; SetSpawnArea and SetSpawnAlarmArea pass the constant 1 in `r8b`,
    which NPC's implementation tests (`test r8b, r8b`).
- **Checks:** an assembly test that a call passes each argument where the engine reads it (for
  example, `SetVisible(true)` sets `dl = 1` before `call [vt+0xC0]`); Steam / GOG agree on every
  signature, override and destructor; the C4996 test still fails for every slot that keeps a
  marker, called through the declaring class and through an override; the 1.1 slot probe still
  passes for every named slot with its new parameter list, and for every override through its
  class; a control where an override's parameters differ fails to compile; an explicit
  destructor call reads slot 0, and `delete` on an engine object does not compile.
- **Measured (Steam; GOG the same: 0 of 431 tables' overrides or destructors and 0 of 56 signatures
  differ).**
  - Every class declares its destructor (443; proven from the class's own table for all 431 that
    have one), and 1,001 overrides besides it: 1,428 table entries in 427 classes differ from the
    nearest ancestor's table, 427 of them slot 0.
  - The 56 named slots: 13 signatures proven whole (GetVisible and GetHidden `bool`, the three
    GetEnabled, IsAvailable and IsAI `bool`, HasTag `bool (const char* pszTag)`, AttachObject
    `bool (GameBase* pObject)`, and the four trigger getters `BaseClass* ()`), 41 with proven
    parameters and an unproven return type (`SetVisible(bool bVisible)`, `SetMotionBlur(float,
    bool, int32, float, float, float)`, `TeleportToPoint(float, float, float)` ...), 2 unproven
    (SetSpawnArea and SetSpawnAlarmArea: their calls pass the constant 1 in `r8b`, which NPC's
    implementation tests, so a second parameter whose type is not proven).
  - A compiled call through the headers passes each of the 36 named slots' parameters in the
    place the engine's own call passes it, and reads the slot's table entry, as do the 1,001
    overrides through their classes.
  - Call sites: of the 57 calls the naming bindings make, 51 leave no parameter register written
    besides the arguments; the trigger getters leave `r8 = 0` (for the null path's push) and no
    implementation reads it; the spawn areas pass their constant. The implementations' reads are
    kept for every slot a binding may name (42 slots, 462 functions, 3 that cannot be read).
    CLOSED 2026-12-16: the three (SetVisible's NPC, CPlayerObj and CWorldUI implementations) were
    cut off at 3,000 instructions, the walk taking each set of written registers apart. It now
    takes each block with what every path into it has written (the same reads, each block at
    most ten times), and reads all 462; three handlers' calls of them now read a parameter they
    marked not known.
  - Steam and GOG were compiled differently in places (GOG's `0x1AD41A8` calls a helper its Steam
    twin `0x1AB32AC` inlines), so the conservative read sets of the functions in 29 table entries
    differ between the builds. They are compared by what they decide: the signatures agree.
- **Limits, each with its method:**
  - 41 return types are not proven: no binding uses the result. Method: the same rules at the
    other calls through the slot in the exe (a call that reads the table of an object of the
    slot's class line), and each implementation's returns as a lead. CLOSED in part 2026-12-16:
    each implementation's own code is read (`implreturns.py`; `slot_returns` in
    `arguments.json`), and a slot whose every implementation writes neither rax nor xmm0 returns
    `void`, proven: SetDepthOfFieldToDefaults, DebugEnter and DebugExit. The other 37 slots have
    81 implementations not read as void: 35 call through a pointer (a member object's table), 30
    use rax as scratch before returning (a void function and one that returns that value read
    the same), 11 end in a tail call to a function not known, 5 call functions not read whole.
    Method: item 3.4: the member objects' tables name the pointer calls' callees, and the type of
    the object each call through the slot elsewhere in the exe goes through finds those calls,
    whose uses of the result decide the rest.
  - The spawn areas' second parameter is a byte used as a truth value by NPC's implementation:
    reading the implementations' uses of a parameter (1.4's rules, applied inside the callee)
    would type it. CLOSED 2026-12-16 by that method: a register the call site leaves written,
    which implementations read, is a parameter of the type every implementation that reads it
    uses it as (their uses from the function's entry, `callsites.py`), when the call passes it at
    a width that type takes and, for a bool, a constant 0 or 1: NPC's implementation tests `r8b`
    and the calls pass 1, so `SetSpawnArea(void* pArg1, bool bArg2)` and
    `SetSpawnAlarmArea(void* pArg1, bool bArg2)` have proven parameters. No signature is
    unproven now.
  - Overrides of the slots an abstract class introduces (CCharacter's, for NPC and CPlayerObj)
    are not known, and an override under an abstract parent may be that parent's (each header
    says so). Method: item 3.3. CLOSED 2026-12-16 by item 3.3: three abstract tables are read,
    and for the seven whose table no constructor or destructor stores, every slot their
    descendants' tables decide is decided (1,071 overrides declared); the other 286, in 12
    classes, are listed in each header as undecided, with why: no table holds the abstract
    class's function there.
  - Parameter names are positional (`fArg1`) unless the method is verb + subject.
- **Built 2026-12-16 (closing these limits and item 1.4's on call results' types and on bools):**
  `sdkgen/implreturns.py` (what a function returns, read from its own code),
  `sdkgen/callsites.py` (what the callers in the exe do with a function's result, and a function
  with its parameters), `argvalues.compare_use` and `address_use` (what a compare asks of a
  value, and a value read through as an address, on both sides alike); `arguments.json` gains
  each result's `proof` and `slot_returns`, and each signature its `ret_proof` and `proofs`,
  listed in `derived.md`'s Proven by column and held by the build comparison. Both read other
  functions' code through block caches of their own, bounded (`vtables.own_blocks`): a Steam
  scan holds 9 GB at its peak, 2 GB more than the walk alone (unbounded, they held 7.5 GB more).
  66 mutants for these, all killed: 363 in all.
- **Built:** `sdkgen/destructor.py` (slot 0's shape; `classes.json` gains `destructor` per table),
  `sdkgen/signatures.py` (overrides and the signature rules, from `data/` alone; item 3.3 moved
  the overrides to `sdkgen/inheritance.py`), the walk's record of what each parameter register and
  stack slot holds since the last call that changes it (`live` on each call through self's table)
  and `slot_reads` in `arguments.json`, the third marker `SOW_UNPROVEN_RESULT`, and the build
  comparison of destructors, overrides and signatures. The walk's budget is 16,000 instructions:
  paths that write other parameter registers are walked apart, and ParticleSurface:Create's walk
  now needs more than 8,000. ParticleSurface:Serialize gains a third premise site, `0xF7C384`, on
  such a path; nothing else in `arguments.json` changed. 49 mutants for this item and two 1.1
  mutants re-pointed at the new declarations: 225 in all, all killed.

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

### 1.7 The non-virtual methods and functions Lua reaches (DONE 2026-12-18, `011f0e7`: the methods; the static functions are item 3.10)

- **Goal:** each implementation a Lua handler reaches by a direct call gets the method's name and
  a proven signature, so a mod can call `GameBase::HasScriptTag(const char*)` as it can call the
  56 named virtual slots.
- **Measured 2026-12-17 (data already in `arguments.json`, alike on both builds):** of the 1,085
  handlers with a proven self, 720 make one direct call on self that takes every Lua argument and
  gives the method's result, every parameter and result with its C type proven: 720 distinct
  functions, none reached by two methods of different names. 57 call a virtual slot (item 1.5),
  168 make no call on self (the implementation is inlined: their fields are item 3.6's), 123 hand
  their arguments to more than one call, 17 take their result elsewhere. 488 handlers have no self
  (System:, Faction: and the other static script classes): they call methods of what globals hold
  (`handed` in each row, item 3.4) or free functions.
- **Method:** the rule is item 1.5's for virtual slots: a handler whose one direct call on self
  receives every Lua argument (and whose results come from it) names the function `Class::Member`
  and types it by the parameters and returns already proven; a function two methods name
  differently stays unnamed and is reported. Then the 123 and the 17 by the same evidence where it
  holds part-way (the call each argument reaches), and the 488 static functions on their globals'
  classes or as free functions.
- **Produces:** `functions` in `data/<build>/arguments.json` (name, RVA, signature, status and
  reasons, proving binding), compared across builds by name (item 2.1's IDs); in the headers, each
  class lists its non-virtual methods in a comment (signature, proving Lua method, Steam and GOG
  RVAs), declared once the address library can define them (items 2.2 to 2.4: a non-virtual method
  has no table slot, so a call goes through the running build's address of it); `derived.md`
  tallies the statuses and reasons and lists every handler the rule refuses.
- **Checks:** the rule's test and mutant; Steam / GOG agree on every name and signature; every RVA
  a function start in `.pdata` (item 2.1's check).
- **Step 1, done 2026-12-17: the one-call rule** (`sdkgen/functions.py`). A handler with a proven self
  whose direct calls on self all go to one function F, which receives every Lua argument besides
  self and whose result the method pushes (if it has results), names F `Class::Member`; a function
  two names reach and a name two functions take stay unnamed (none on either build). The
  parameters are the Lua arguments with their fetches' C types; the list is complete by item 1.5's
  rule: a location the handler's call leaves written (`live`, now read at direct calls on self too)
  that is no argument must be one F's own code does not read. The return type is the handler's use
  of F's result, or void when nothing uses it and F's code returns nothing. A location the call
  leaves written that F's code reads is a parameter of the type F's code uses it as (1.5's rule),
  named ArgN: the handler's own value, not the method's subject. An address must start a `.pdata`
  function or a leaf no row holds (one calling nothing and moving no stack), else it is refused.
  Measured on both builds, alike: 720 functions, 210 proven whole, 505 with proven parameters and
  a result nothing uses, 5 that pass an int32 Lua argument one byte wide; nine calls also pass a
  value of the handler's own (8 bools such as NPC::ClearFollow's flag, passed false, and a
  pointer), typed by the function's code; 140 handlers refused (121 hand a Lua argument to another
  call, 2 two of them, 17 push no result of the one call); 470 addresses start a `.pdata`
  function, 250 a leaf.
  Reading F's code needed one more rule (`argcallees.HOME_SLOTS`): a parameter register saved in
  its home slot is read only where the slot is. The fatal-error report `0x819104` is variadic: it
  saves rdx, r8 and r9 and crashes, so every function that reports a failure on a cold path seemed
  to read all three (GameBase::HasScriptTag among them); 419 of the 720 now read nothing beyond
  self and their arguments on their own code alone (179 before), and the rest hand registers on to
  calls through pointers, which the call-site rule settles.
- **Step 2, done 2026-12-17: results nothing uses, and discarded arguments.** A result the
  handler leaves unused takes the type the function's other call sites in the exe prove, with
  what the function returns (1.4's other side, `returns.unused_result`), read in the register its
  code returns in, else rax and xmm0 both; with none, the reason says why. A Lua argument the
  handler discards unread need not reach the function. Measured on both builds: 726 functions
  (6 more), 211 proven, 509 with an unproven return type, 6 unproven; the other call sites type
  one (CClientCinematicModel::AttachCinemaArmor, a bool by its 9 sites), and none of the call
  sites reads the result of 435 on Steam (436 on GOG: Steam's 0x49FB80 also calls
  CCharacter::Die, in a loop GOG's code lacks). Reading the call sites needed one correction
  (`callsites._reached`): a site straight decoding from its function's start does not reach is
  confirmed where control flow does. Straight decoding misses a site in a cold part chained to
  its function, past every function between, and one after junk bytes a jump skips in the Steam
  exe's protected code (a call to Camera::SetEnabled at 0x6F5FB8E): 39 more sites of these
  functions on GOG, 47 on Steam. How many call sites a function has still differs between the
  builds for 6 of the 726 (Steam's protected code copies some callers), so a reason's count is
  not compared; the type it proves is.
- **Step 3, done 2026-12-18: lists the function fills.** A frame area's value keeps its offset
  from rsp at entry (`frame`), so a push of the area is tied to the call handed its address: a
  method whose results are such an area names the one function given it (`functions.filled`).
  A frame address a call site passes is a pointer parameter by the call site's own value
  (`void*`), whatever the function's code does with it (the 18 hand it on). A handler whose
  missing Lua argument is the colon call's receiver (the class table `Class:Cast(obj)` passes;
  the object is self) is refused as such. Measured on both builds, alike: 744 functions (18
  more), 211 proven, 526 with an unproven return type, 7 unproven; 27 take a parameter beyond
  the Lua arguments, typed (18 lists, 8 bools, 1 pointer); 116 handlers refused (114 receivers,
  2 that hand a Lua argument to another call: Faction:SetPlayerBodyguard and
  System:SetCinematicReference); 488 addresses start a `.pdata` function, 256 a leaf.
- **Closed 2026-12-18 for the methods.** Every handler with a self names its function or is
  refused with a measured reason (114 colon-call receivers, 2 that hand a Lua argument to another
  call). The 488 static script functions call methods of objects globals hold, so naming them
  needs those objects' classes: item 3.10, after item 3.4's globals.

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

Objects with an embedded polymorphic part store a second table at `[this+off]` in their
constructor. NPC and CPlayerObj load theirs right after the main table (`0x1FB3A90`, `0x1F96C68`).
LEAD to re-derive: GameBase's constructor `0x4DD214` stores `0x1DB7120` at +0xF0. Read every
constructor's stores of table addresses at nonzero offsets; declare each embedded part as a member
(its table pointer first). Checks: Steam / GOG agree; offsets inside the owning class.

- **Done:** item 3.4's step 3 reads the tables every method of a ClassDef class stores inside its
  object (`members.built_in_place` in `arguments.json`); this item widens the reading and declares
  each place. A store is read at `[this + off]`, and through an address inside the object, which
  is how an inlined member constructor writes (`lea rdx, [rcx + 0xF0]`, then `mov [rdx], rax`:
  GameBase's `0x1DB7120`, the LEAD above, re-derived), an address made with `add` and one further
  inside included. A table no code stores at `[x + 0]` (`census.slot_count`: it holds code
  addresses) is the class's own second table ("second"). Measured on each build: 310 places hold
  an object built in place (95 with one table, 215 with two), 57 places in 51 classes a second
  table; the build comparison holds them alike.
- **In the headers:** each place is a member `void* m_pTable<offset>`, MEASURED, on the class that
  owns those bytes (a base's part is stored by its descendants' methods too), with the tables as
  its evidence (`derived.md` lists them): 168 members. Curated and accessor members win an overlap;
  one place no class on its line owns is refused and listed (a function BaseClass owns stores at
  +0xF0, past BaseClass's 0xE8 bytes; why ownership reaches it is not yet read).

### 3.2 The two classes without a table (DONE 2026-12-17)

CAnimatedExtra and GameModeChangeTrigger: read their constructors, find why the store was not seen,
and fix the reader or record the reason.

- **Why:** their ClassDef records name a null-checking thunk, `test rcx, rcx; jne ctor; ret`,
  whose linear read ends at the `ret`. A branch taken with `this` in rcx now goes on like a jump:
  CAnimatedExtra's table is `0x1F77178`, GameModeChangeTrigger's `0x1FAC910` (GOG `0x1F86C90`,
  `0x1FC4618`), each with a slot 0 that frees its class's size; no other class's table moves.
  All 433 concrete classes have a table on both builds.
- **Found on the way:** GameModeChangeTrigger's table read 37 slots on Steam and 35 on GOG: on Steam
  no visible code loads the table after it, so the walk ran on into it. A table walk now also ends
  at a scalar deleting destructor past slot 0 (every table holds its own in slot 0 alone). That
  cut two more tables on both builds, CGridVisualization's and WorldUIZoneMap's, from 43 slots to
  35: the 8 after GameBase's are an 8-byte class's table (its destructor frees 8 bytes), so their
  headers no longer declare 8 slots each that they do not have (413 declared, 429 before). The
  census's tables shorten alike (197 on Steam, 173 on GOG), so ownership spreads over fewer
  functions that are not the classes' own: 35,889 owned on Steam, 35,120 on GOG.

### 3.3 Abstract class floors (DONE 2026-12-16, `c401419`)

Only 3 of the 10 abstract classes have a floor from bindings. Look for other evidence: an abstract
class's own constructor, inlined into its children, stores its table before theirs, so read the
store sequence in each child's constructor chain.

- **Measured first (Steam; GOG the same).** The constructor chains alone do not do it: the
  compiler removed most abstract classes' table stores, since the child's own store overwrites
  them at once (NPC's and CPlayerObj's chains store BaseClass's, GameBase's and their own table,
  never CCharacter's), and where one survives its position among two abstract parents is
  ambiguous. Destructors store tables too, child first, and a linear decoder stops short of them
  in long destructors. A table's shape proves nothing either: GameBase-derived tables of 35 slots
  agree with GameBase's everywhere but slot 0, so they match every abstract class under it.
- **Method (`sdkgen/abstract.py`).** For each class with a table: the set of tables stored into
  `[this]` by its constructor and its destructor (slot 0), following control flow on every path
  and every call or jump made with `this` in rcx, six calls down. A table no class owns belongs to
  the abstract class whose descendants with tables are exactly the classes that store it, when
  exactly one abstract class has those descendants, and when its slot 0 is a destructor that
  frees exactly that class's size (a second, independent proof).
- **Measured.** Three tables, the same on both builds, each slot 0 freeing its class's size:
  AINodeUsableAbstract (84 slots, stored by its 18 descendants, `0x240` bytes), AINodeSmartObject
  (84, 15, `0x2B0`) and CinematicEffectBase (35, 2, `0x120`). For the other seven abstract
  classes no chain stores a table of theirs. Two stored tables belong to no ClassDef class. One is
  stored before BaseClass's by 416 classes (418 since item 3.2 read the last two tables):
  BaseClass's own C++ base (LithTech's ILTBaseClass by its place). The other (`0x1824CBD` on Steam) is stored by the 14 classes below
  CClientCinematicGameBase, by CinematicFireStream and by CinematicMaterialController; its slot 0
  frees `0x140` bytes, the size of both CClientCinematicEditorBase and CClientCinematicGameBase,
  which have the same descendants, so it is not told which one's it is, if either's.
- **Found: a ClassDef parent is not always the C++ base.** The chains of 8 classes store the table
  of a class that is not their ClassDef ancestor, on both builds: item 3.9.
- **What the tables decide (`sdkgen/inheritance.py`).** An abstract class without a table holds a
  function at a slot when its nearest descendants with a table, two or more, all hold it; it
  keeps its parent's when one of them still holds the parent's; otherwise what it holds is not
  known. A class overrides a slot when what it holds differs from what its parent holds, both
  known. Declared: 1,071 overrides in 245 classes (CCharacter's own: slots 0x9, 0xA, 0xB, 0x14
  and 0x19, which both of its tables share; NPC's 0x1A and 0x1B, decided because CPlayerObj still
  holds GameBase's function there). Undecided: 286 slots in 12 classes (NPC and CPlayerObj 98
  each), listed in each header with why.
- **Floors.** An abstract class without a table has at least the slots its descendants' tables
  share, contiguous from its ancestor's: AINodeAbstract 66 (its bindings said 54), CCharacter
  0x82 (its bindings say 133, which stands), CClientCinematicNonAnimPropEdit,
  CClientCinematicEditorBase and CClientCinematicGameBase 39 (none before), AtmosphereController
  36 (its bindings). The 30 slots AINodeUsableAbstract introduces were each declared on all 17 of
  its descendants; they are now declared once, on it: the headers declared 514 slots (1,022 with
  those copies), every table position unchanged.
- **Checks.** Steam and GOG agree on the recovered tables, every class's overrides and undecided
  slots and every floor (0 of 252 classes differ, `sdkgen compare`); the 1,071 overrides and
  every named slot compile to their table entries; a synthetic chain, owner rule and each
  inference case have their tests; 20 mutants, all killed.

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

The engine's class-setup function fills a 435-entry list. Find it with the SDK's own reader (code
that stores ClassDef record addresses into one contiguous array) and record which 8 records it
leaves out and why.

- **Done 2026-12-18** (`sdkgen/registration.py`, `registered` on each class in `classes.json`,
  `class_list` in its stats): 435 code references to ClassDef records are each `lea r, [rip +
  record]` then `mov qword ptr [rip + slot], r`, into 435 consecutive slots, `0x2A61A30` on
  Steam and `0x2A82D60` on GOG, in the same order (BrushBase first, UIEffectPreviewer last); a
  class's entry is its slot's position. The 8 records left out are referenced by nothing in
  either exe, neither by an instruction (rip-relative lea or mov) nor by a pointer in any
  section: StreamingRegion, StreamingBrush, CComplexAnimVisualization, CParameterVisualization,
  CGridVisualization, CCharacterVisualization, CBehaviorVisualization and HostEffectPreviewer,
  all concrete leaves. They are compiled in and never registered, so the class system cannot
  make their objects; their headers say so. Steam and GOG agree on every class's entry.

### 3.8 Microsoft Store build (TODO)

Its exe cannot be read from disk. Accept a memory image the user provides, identified by content.
sdkgen itself never attaches to a game.

### 3.9 C++ bases that are not the ClassDef parent (DONE 2026-12-16, `6c174e6`)

Found by item 3.3's chains (2026-12-16; Steam and GOG the same). A constructor stores its C++
bases' tables into `[this]` before its own, so a table its chain stores is a C++ base's. The
chains of 8 classes store the table of a class that is not their ClassDef ancestor: SkyCamera
(ClassDef parent BaseClass) builds a GameBase; WorldModelDetail (a ClassDef root) and
WorldModelDetailNoSave build a BaseClass; WorldUIMapPointOfInterest, WorldUIMapZoneInfoNode and
WorldUIRegionPoint (ClassDef parent GameBase) build a WorldMapNavMarker, and WorldUIFort a
WorldUIInteractable; CinematicFireStream (ClassDef parent CinematicObject) builds a
CClientCinematicMovementBase. CinematicMaterialController (ClassDef parent CinematicEditorBase)
builds the `0x140`-byte table no ClassDef class owns (item 3.3). Each one's table is as long as
the C++ base's or longer, and its size as large or larger. The headers follow the ClassDef line,
so these miss their C++ bases' members and slot names, and count their overrides as their own.

- **Goal:** each header derives from the class's C++ base where the binary proves one other than
  the ClassDef parent, and names the ClassDef parent in its comment; the engine's class checks
  (the Lua casts) keep using the ClassDef parent.
- **Method:** the tables each class's chains store, attributed to their classes; where one is no
  ClassDef ancestor's, the most derived of them (by the bases already found) is the C++ base, and
  a table no class owns between them leaves the class's overrides undecided.
- **Checks:** the 8 classes and their bases pinned on both builds; Steam / GOG agree; each rule
  with its test and mutant.
- **Measured (Steam; GOG the same).** `sdkgen/hierarchy.py` reads each class's C++ base from the
  tables its constructor's and destructor's chains store (`sdkgen/abstract.py` reads the chains
  once for both items): where one belongs to a class that is neither the ClassDef parent nor one
  of its C++ bases, the most derived of the classes stored is the C++ base, if exactly one has
  all the others among its own C++ bases and it is no larger than the class (in bytes and in
  slots); none is refused. Seven classes: SkyCamera (GameBase), WorldModelDetail (BaseClass),
  WorldUIMapPointOfInterest, WorldUIMapZoneInfoNode and WorldUIRegionPoint (WorldMapNavMarker),
  WorldUIFort (WorldUIInteractable), CinematicFireStream (CClientCinematicMovementBase).
  WorldModelDetailNoSave keeps its ClassDef parent, WorldModelDetail, now built on BaseClass.
  `classes.json` records `cpp_base` (the name and the tables that prove it) where it differs.
- **A table no class owns** stored by a class may be a C++ base's that no ClassDef record names,
  lying between the class and its base: it is shown above the base when one of the class's C++
  ancestors stores it too, or when every class with a table at or below the base does. Only
  CinematicMaterialController stores one that nothing shows so (`0x1F79A88`, item 3.3's): its
  `unlisted_bases`, and none of its overrides is decided (each listed, with why).
- **Built:** the headers derive each class from its C++ base and name the ClassDef parent where
  it differs; the slot plan, the inference (item 3.3), the abstract tables' owner rule and the
  floors read the C++ line; a slot's implementations are its C++ and ClassDef descendants' (what
  a declaration covers and what a Lua call reaches); each report lists the bases and the unowned
  tables under them; the build comparison holds both (0 of 443 differ); `derived.md` lists the
  bases. The Lua casts keep the ClassDef line, as the engine's checks walk it.

### 3.11 What the code proves of the slots' signatures (IN PROGRESS: steps 1 to 5 DONE 2026-12-21)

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
- **Measured, both builds alike (2026-12-21):** of the 346 unnamed slots 87 are proven whole, 90 with
  their parameters, 169 with neither; 28 of the 177 lists hold parameters, 34 in all; 94 returns
  void, 28 bool, 26 `void*`, 6 float. No evidence contradicts another. Held blind to the 64 slots
  the bindings prove: 42 return types the same and none different; of the 38 whole lists (36 on GOG)
  35 the same (33) and 3 short, none with a parameter too many or of another kind. Every register a
  call passes is one an implementation reads, on every slot. Compiled, each of the 177 reads its own
  table entry and leaves each argument where its implementations read it. 59 new mutants and 2 for
  the parameters' types (994 in all).
- **The limit:** a parameter no implementation reads and no known call passes leaves no trace
  (DebugEnter, DebugExit and SetDepthOfFieldToDefaults are bare rets: the 3 short lists), so a list
  proven whole says how the slot can be called, not how the source declares it; the marker's comment
  in `core.hpp` says so.
- **Left, step 6:** the 169 open slots. 167 have an implementation that hands a register on to code
  the walk does not follow (a call through another object's pointer) and no call that closes the
  list. More callers would close them: the Lua handlers' calls on self (5 of the 169), calls on an
  object a member or a global of known class leads to (item 3.4's classes), and the engine's own
  loops over its object lists.

### 3.12 Names the exe's own texts give (DONE 2026-12-21)

From the reverse-engineering survey of 2026-12-20 (report C, measured on both builds): MSVC wrote
`__FUNCTION__`, assert expressions and log lines into the exe as plain texts, so the source names
some of its own classes and members. `sdkgen/diagnostics.py` reads them, `diagnostics` in
`arguments.json`; what a text names is read from the code around its load, never from being near.

- **Classes outside the ClassDef line.** A constructor's text is `X::X`. The class X is named where
  one function loads it (and no other constructor's), leaves one table at its own object's start
  after any base's, and has one size: what the table's slot 0 frees and what every caller allocates
  before calling it. 73 on both builds, alike in size, slot count and base: the HUD (`CUIHUDCombat`,
  `CUIHUDCombo`), the menu layers (`CUIPauseMenuBaseLayer`, `CUIQuestCompleteLayer`), the online
  layer's (`avWinHttpTransport`). 11 texts are refused, each with its reason in `derived.md`: 4 are
  loaded in code no function's flow reaches, 3 with another constructor's text beside them, 2 by
  several functions, 2 with no size to read.
- **Members a message quotes.** `%s unable to spawn - m_bCanSpawnWithoutTrait == false && ...` is
  printed only where that condition held: the one byte of `this` every path to the text finds zero
  is the member. 4 bools, 2 of AISpawnerAmbientGangMember and 2 of AISpawnerAmbientGangSimEvent. In
  each class one corrects the name the data's property had given (the data says
  CanSpawnWithoutGangLeaderTrait, the source `m_bCanSpawnWithoutTrait`): the source's name wins, the
  property stays as proof beside `text:Class.Member`; the other two agree.
- **Singletons.** `Multiple CAvianMgrs constructed` is reported only where one global is set, and
  the constructor doing it then stores its own `this` there; each getter reporting `CAvianMgr
  Singleton not instantiated!` does so only where that global is null. 4: CAvianMgr, CSpiderMgr,
  CClutterMgr, CNativeLifeMgr, 20 getters read and 3 whose code says nothing either way.
- **In the SDK.** `include/sow/named_classes.hpp` declares each class as its table's pointer and its
  bytes, with its IDs (`Ctor:`, `VTable:`, and `Global:` for a singleton's pointer: 156 more on each
  build, 2,668 in all), its slot count, and its C++ base's constructor (26 share one with 32 slots,
  14 HUD classes another with 40). No member of them is known yet, and the header says so.
- **Controls, both builds:** 62 classes are allocated by a caller; each one whose two sizes are both
  read (58 on Steam, 59 on GOG) is allocated at the size its destructor frees. 9 texts `X::Method`
  belong to a function in a named class's table: all 9 in X's own (`CUIPauseMenuBaseLayer::OnActivate`
  is its slot 27), none in another's.
- **PREMISE:** the class a function builds is the one its text names, not a member's whose
  constructor was inlined into one without a text of its own. The controls above would show it.
- 81 new mutants (1,165 in all).
- **Left:** the members of these classes (item 3.4's rules read a class's own methods, which these
  tables now give), names for the bases 40 of them share, and the 9 names `X::Method` gives slots of
  the named classes, emitted as comments today.

---

## Milestone 4: using it (1.0.0)

### 4.1 Loader story (TODO, needs the user's decision)

The SDK does not load mods. Decide with the user which loader(s) to document, then write an
integration guide: how a DLL gets in, which thread it starts on, and when the world exists.

### 4.2 Example mod (TODO)

A minimal DLL (CMake and a Visual Studio project) that reads a character's position and health
through the SDK. Built in CI; run in the game by the user (IN-GAME CONFIRMED on Steam and GOG).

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
