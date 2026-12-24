# Milestone 2: address library, the record of its closed items

Moved here whole from [ROADMAP.md](../ROADMAP.md) on 2026-12-23. Each states its goal, its method, what it produced and what it
measured. The counts are those of the day each was closed: the roadmap's status table has today's.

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

### 2.2 Tables and lookup (DONE 2026-12-18; IN-GAME CONFIRMED on Steam 2026-12-24)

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

### 2.3 Runtime build detection (DONE 2026-12-18; IN-GAME CONFIRMED on Steam 2026-12-24)

- **Method:** read the running module's PE header (TimeDateStamp, SizeOfImage and a hash of the
  header page) and match it against the known builds. On an unknown build every lookup returns null,
  and one diagnostic says which build was seen.
- **Checks:** a unit test with each known header; a test with an unknown header returns null.
- **Done 2026-12-18:** `Init` checks the MZ and PE signatures and matches TimeDateStamp and
  SizeOfImage (`sdkgen/builds.py`: Steam `0x5B7F5782`, `0x73FD000`; GOG `0x631BB422`,
  `0x2E3D000`, each held to its exe by a test). No hash of the header page: the Steam exe is
  protected, and what its protection leaves in memory is not measured; the two values already
  tell the builds apart. A known stamp with another size, a missing signature and a null module
  are refused; `sow::BuildName()` says which build `Init` found.

### 2.4 Typed calls (DONE 2026-12-18; a free function IN-GAME CONFIRMED on Steam 2026-12-24)

- `sow::Call<Id>(args...)` only for IDs whose signature milestone 1 proved; the rest are addresses
  only.
- **Status:** `sow::script::System::GetPlayer` was called so in the game; no class's non-virtual method yet ([in-game.md](in-game.md)).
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
supported build. A mod did so in the running game on Steam on 2026-12-24 ([in-game.md](in-game.md)); on GOG none has yet.
Tagging 0.3.0 is the maintainer's call.
