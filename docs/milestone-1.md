# Milestone 1: signatures (0.2.0), the record of its closed items

Moved here whole from [ROADMAP.md](../ROADMAP.md) on 2026-12-21; item 1.6, still open, stays there.
Each item states its goal, its method, what it produced and what it measured. The counts are those
of the day each was closed: the roadmap's status table has today's.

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
