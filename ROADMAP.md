# SoWSDK roadmap

Status as of 2026-12-14: version 0.1.0 (commit `b9ee980`). Work from the top. Each item states its
goal, its method, what it produces and the measurable checks that close it.

## Where 0.1.0 stands

| Part | State |
| --- | --- |
| Classes: name, parent, exact size, constructor, destructor | 443 (433 concrete, 10 abstract) |
| Virtual tables with slot counts | 431 of 433 concrete classes; floors for 3 of 10 abstract classes |
| Lua handlers decoded | 1,573 in 142 script classes; `self` proven for 1,085 |
| Lua helpers classified | all 50 that 5 or more handlers call, with the Lua type and C value of every fetch and push: 5 fetch, 35 cast, 6 push, 1 stack, 2 shared, 1 raises (item 1.2) |
| Stack effects across calls | 1,547 handlers determined, 0 off their declared results minus arguments; 1 never returns (item 1.2) |
| Lua arguments | all 3,254 arguments of the 1,573 handlers traced to where they go (a call's parameter, a slot, a field, the result); none lost; each of the 56 named slots receives every argument of its method (item 1.3) |
| Lua internals | `docs/lua-internals.md`: 38 functions on both builds, held to both exes by a test (item 1.2) |
| Virtual functions named | 56, all with unproven signatures; a call to any slot, named or `Unk_`, warns (C4996) |
| Members named | 75 (71 by accessor rule, 4 hand-named with re-checked proofs) |
| Steam / GOG agreement | 443 / 443 classes, 431 / 431 slot counts, 1,573 / 1,573 methods |
| Decoder controls (Steam) | 0 / 1,915 fields outside class, 0 / 107 slots outside table, 0 / 943 result counts off |
| Tests | 208 passing (72 read the Steam exe and 12 the GOG exe, so CI skips them); 107 / 107 mutants killed |
| Continuous integration | Green on `main`: Windows with MSVC, Python 3.10 and 3.14 (item 0.1) |

## Priorities

Feedback on the 0.1.0 release (2026-12-15) from Nightswitch, a Shadow of War mod author: work on
the virtual functions first, their names and their arguments, and on member types after that. The
roadmap's order follows it:

1. Arguments and returns of the named virtual functions: items 1.3 to 1.5.
2. More virtual functions named: item 1.6.
3. Member types: items 3.4 (pointee types) and 3.6 (more naming rules), next after Milestone 1,
   before the address library (Milestone 2).

## Working protocol (every item)

1. **Measure before building.** Read the engine code the rule is about, and write what was measured
   (addresses, counts) into the item before writing the rule.
2. **A rule ships with its failure.** Each new rule gets a test that fails without it and a mutant
   in `tools/mutation_check.py`. A surviving mutant means the item is not done.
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
  README's minimum) and 3.14. Actions are pinned by commit (checkout v7.0.1, setup-python v7.1.0)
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
      System:ForceAISpawnWithName never returns.)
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
      implementations then give the move, as they already do through self's table.
    - The one call in a loop over an array of objects (AdvanceDemoSequence: slot 4 of each
      element) names the owners its first two passes read, marked `in_loop`.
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
- **Built:** `sdkgen/argflow.py` (the walk), `sdkgen/arguments.py` (`arguments.json`, the controls,
  the build comparison), `sdkgen/flowgraph.py`, `sdkgen/globalobj.py`; `scan` writes
  `data/<build>/arguments.json` and a section in each `report.md`; the build comparison holds
  every binding's statuses, fetches, targets and parameters, and the resolved globals: 0 of
  1,573 differ. `BindingReader` reads an argument count reaching `r8d` through another register
  (13 more handlers, System:IsDayTime among them). 48 mutants for this item, all killed.

### 1.4 Return flow (TODO)

- **Method:** after the call, which register the handler consumes (`al` bool, `eax` int, `xmm0`
  float, `rax` pointer) and which tag it pushes. A handler with `lua_results == 0` returns `void`.
- **Checks:** GetHealth's implementation returns int and pushes a number; every handler's push count
  equals `lua_results` (already 0 / 943 off).
- **From item 1.3:** the argument walk already sees 37 handlers push a value computed from an
  argument inline (a store into the new top slot, target `result`), and models the stack at every
  return (0 of 1,564 off). 630 handlers return a count the binding reader does not read as a
  constant (`handler_returns` holds -1): the guard fixes their stack, so the walk's stack at each
  `ret` gives the count to check against.

### 1.5 Emit signatures (TODO)

- **Method:** proven signatures in the headers, for example `virtual void SetVisible(bool bVisible);`.
  Parameter names follow LithTech style: a type prefix, plus the method's subject when the method
  has one parameter, otherwise `bArg1`, `fArg2`. A slot with any unproven part keeps
  `SOW_UNPROVEN_SIGNATURE`.
- **Checks:** an assembly test that a call passes each argument where the engine reads it (for
  example, `SetVisible(true)` sets `dl = 1` before `call [vt+0xC0]`); Steam / GOG agree on every
  signature; the C4996 test still fails for every slot that keeps the marker; the 1.1 slot probe
  still passes for every named slot with its new parameter list.

### 1.6 Name more virtual functions (TODO)

- **Goal:** more of the 1,022 virtual functions the headers declare get names, each with evidence
  (56 are named now, each by the one Lua method that calls exactly that slot).
- **Method:** measure first which evidence reaches more slots: Lua methods that reach a slot
  through a helper rather than calling it directly, and strings an implementation passes (debug or
  log names). Each source becomes a rule only once it is measured on both builds.
- **Checks:** each rule with its own test and mutant; Steam / GOG agree on every name; the 1.1
  slot probe passes for every new name; the one-name-per-slot rule still holds along every
  inheritance line.

**Milestone 1 is done when** every one of the 56 named slots has a proven signature or a written
reason in `data/<build>/derived.md`, and the README status table says how many were proven.

---

## Milestone 2: address library (0.3.0)

**Goal:** a mod calls an engine function by a stable name on any supported build.

### 2.1 Stable IDs (TODO)

- **Method:** IDs are names, never addresses: `CCharacter::GetHealth` for the implementation a
  handler reaches, `ClassDef:CCharacter`, `Ctor:NPC`, `VTable:NPC`. Steam and GOG are paired by ID:
  a pair exists only when both builds derive it from the same handler or record.
- **Produces:** `data/<build>/addresses.json` (ID to RVA), plus a report of IDs one build lacks.
  GOG's compiler inlines some functions that Steam keeps, so expect some.
- **Checks:** both RVAs of every pair are function starts in their exe's function table (`.pdata`,
  following chained entries); a mutant that pairs by address instead of by handler.

### 2.2 Tables and lookup (TODO)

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

### 2.3 Runtime build detection (TODO)

- **Method:** read the running module's PE header (TimeDateStamp, SizeOfImage and a hash of the
  header page) and match it against the known builds. On an unknown build every lookup returns null,
  and one diagnostic says which build was seen.
- **Checks:** a unit test with each known header; a test with an unknown header returns null.

### 2.4 Typed calls (TODO)

- `sow::Call<Id>(args...)` only for IDs whose signature milestone 1 proved; the rest are addresses
  only.
- **Status after milestone 2:** BUILT, NOT RUN until a mod using it runs in the game (milestone 4).

---

## Milestone 3: coverage (continuous; each item a minor release)

### 3.1 Second tables (TODO)

Objects with an embedded polymorphic part store a second table at `[this+off]` in their
constructor. NPC and CPlayerObj load theirs right after the main table (`0x1FB3A90`, `0x1F96C68`).
LEAD to re-derive: GameBase's constructor `0x4DD214` stores `0x1DB7120` at +0xF0. Read every
constructor's stores of table addresses at nonzero offsets; declare each embedded part as a member
(its table pointer first). Checks: Steam / GOG agree; offsets inside the owning class.

### 3.2 The two classes without a table (TODO)

CAnimatedExtra and GameModeChangeTrigger: read their constructors, find why the store was not seen,
and fix the reader or record the reason.

### 3.3 Abstract class floors (TODO)

Only 3 of the 10 abstract classes have a floor from bindings. Look for other evidence: an abstract
class's own constructor, inlined into its children, stores its table before theirs, so read the
store sequence in each child's constructor chain.

### 3.4 Pointee types (TODO)

The class behind a member pointer (`m_pCombat`, `m_pInventory`). Find the code that stores into the
member (an allocation of a known size, then a constructor that stores a table). If that table has
RTTI (1,486 classes in the binary do; the ClassDef classes do not), its name is the pointee's class.
Then name the pointee's members through the paths bindings already record: GetHealth reads
`[[self+0x26A8]+0x42C]` as a float.

### 3.5 RTTI classes (TODO)

The 1,486 RTTI-named classes (components, managers, Havok) as a second family of headers. Sizes
come from their allocation sites; tables from RTTI. Separate namespace or folder.

### 3.6 More naming rules (TODO)

Each with its own mutant: getters that convert on the way (`cvttss2si`); Get/Set pairs on paths;
Is-predicates that test one bit (`test` / `bt` masks) as named bit flags.

### 3.7 Reconcile 435 vs 443 (TODO)

The engine's class-setup function fills a 435-entry list. Find it with the SDK's own reader (code
that stores ClassDef record addresses into one contiguous array) and record which 8 records it
leaves out and why.

### 3.8 Microsoft Store build (TODO)

Its exe cannot be read from disk. Accept a memory image the user provides, identified by content.
sdkgen itself never attaches to a game.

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
  read 156 slots, not 138). Stop at any address code loads with `lea`.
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
- **Windows tooling.** PowerShell 5.1 writes a byte-order mark (`facts.load` accepts one). Git's
  `core.autocrlf` is overridden by `.gitattributes` (LF). `vcvars64.bat` prints a harmless
  "'vswhere.exe' is not recognized" line. Pass commit messages from a file, not a PowerShell string.
