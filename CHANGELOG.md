# Changelog

All notable changes. Versions follow Semantic Versioning: renaming or removing a member or a
virtual function is a breaking change.

## Unreleased

- Item 2.1: stable IDs. `data/<build>/addresses.json` maps each ID, a name and never an address,
  to the build's RVA, with the build's exe identity: `ClassDef:`, `Ctor:`, `Dtor:` and `VTable:`
  for every class, and `Class::Method` for the 744 methods, 2,489 on each build, every one paired
  across the builds (a method by its name and the Lua handlers that name it). Each ID is held to
  its exe: a function's ID starts a function, a table's slot 0 starts one, a ClassDef record's
  first field points at the class's name; a control of wrong IDs fails each check. The cross-build
  report counts the pairs.
- Items 2.2 to 2.4: the address library, built and tested, not yet run in the game.
  `include/sow/ids.hpp` has one constant per ID; `include/sow/address.hpp` has every known build's
  RVAs, `sow::Init(module)` (the game's module base, from the mod: the SDK includes no Windows
  header), `sow::Address(id)` and `sow::BuildName()`. `Init` knows the build by the exe's
  TimeDateStamp and SizeOfImage (held to each exe by a test) and fills one table with module base
  + RVA; `Address` is one memory read, null before `Init`, on an unknown build, or for an ID a
  build lacks. Each class declares its non-virtual methods as members that call through it (737 of
  744; `void` and marked where the return type is unproven; the 7 unproven stay comments): the
  README's example calls `npc->HasScriptTag("Boss")`. Tests compile and run `Init` against made-up
  PE headers and read the compiled lookup and call. 23 new mutants for items 2.1 to 2.4: 591 in all.
- Correction to the typed calls (found by a code review): a declared method's call went through
  its address unchecked, so before a successful `sow::Init`, or on an unknown build, it jumped to
  address 0. Each call now checks its address and, where it is null, calls `sow::OnUnavailable(id)`
  (set by the mod, to log the ID or throw) and stops the process. A method is declared only where
  every known build has its address (all 737 do now). A compiled and run test calls a method before
  `Init` and catches its ID. 4 new mutants: 595 in all.
- Item 3.7: the engine's class list. The class setup stores 435 of the 443 ClassDef records into
  one array (`0x2A61A30` on Steam, `0x2A82D60` on GOG, in the same order); each class records its
  entry (`registered` in `classes.json`), and its header says it. The 8 left out are referenced by
  nothing in either exe (StreamingRegion, StreamingBrush, five debug visualizations and
  HostEffectPreviewer): compiled in, never registered, so the class system cannot make them.
  6 new mutants: 601 in all.
- Item 3.6: a getter names the field its method's returned value is read from. Each method item
  1.7 names records `path` in `arguments.json` where its code (and the calls it makes) returns
  loads from `this`, read in the register its handlers read its result from: 51 on both builds,
  alike, 47 a field of `this` and 4 one through a member; a conversion (`cvttss2si`), a flag's
  truth (`setne`) and constant defaults (GetHealth's 1.0 where its member is null) are read, an
  inverted truth (`sete`) names nothing, and neither does whether a field wider than a byte is
  nonzero. 3 more members: CCharacter's `m_pMount` and `m_pRider`, ResurrectionPoint's
  `m_bEnabled` (105 named members). `derived.md` lists the 4 fields reached through a member
  (CCharacter::GetHealth reads the float at `[[this + 0x26A8] + 0x42C]`). 18 new mutants: 619 in
  all.
- Roadmap 3.4's notes on CCharacter's `+0x26A8` are corrected: the stores they named are a
  0x26C8-byte class's outside the ClassDef line; CCharacter's member is the pointer inside an
  object its constructor builds in place at `+0x2688`, set to an object whose constructor stores
  the table `0x1F995E0`.
- Item 3.4: what members point to, seen through their fields (`sdkgen/pointees.py`). A member
  pointer whose fields Lua accessors reach through it points to a view nested in its class: those
  fields at their offsets and nothing else (no size; it cannot be made or copied), and every other
  offset Lua methods reach through the member as a comment. A field is named by a getter whose
  whole effect on self is reading the member and that field, a setter storing its argument there,
  or a getter whose method returns it (or a setter whose method stores its argument there). 27
  fields in 5 views: CCharacter's `m_pCombat` points to a `CombatView` with `m_fHealth` (+0x42C),
  `m_fHealthMax`, `m_fHealthPct`, `m_bIsDead`, `m_bCanGainMenaceXP` and `m_nXPLevel`; NPC's +0x2CE8
  is declared `m_pUnk2CE8`, a pointer to an `Unk2CE8View` with 7 fields (four records, three
  flags); QuestRelay's +0x140, Quest's +0x210 and DynamicObjectGroup's +0x188 hold records. The
  README's example reads health through the view. 19 new mutants: 638 in all.
- Item 3.6: null checks, truths by branches, setters. A register a 64-bit test finds zero is 0 on
  that branch (GetXPLevel returns its member where it is null); a field's truth returned by
  branches is read (IsDead: 1 only where the byte at `[[this + 0x26A8] + 0x4A0]` is nonzero),
  with the conditions all meeting paths have; returns are read from each block's final state.
  63 methods return a path on both builds, alike. Where a method stores its arguments
  (`sdkgen/storepaths.py`, `stored` in `arguments.json` by Lua argument; the frame followed):
  41 methods store a Lua argument at one field and nowhere they cannot follow it. A setter whose
  method stores its Lua argument at one field names it: 16 more members (121 named) and 3 members
  gain a setter's proof, each with its own rule's reason; a setter never renames a field the other
  rules name nor takes a name they give another, and a proof's binding touches what its named
  method returns or stores (Quest's `m_nNavMarkerTarget` is named by its setter alone). Two code
  reviews found eleven faults before this landed, each fixed with its test. 51 new mutants: 689 in
  all.
- Item 3.10, step 1: free functions. A static script function names the one engine function its
  handler calls with every Lua argument (or whose result it pushes) when the rest of what the
  handler's own code calls keeps the Lua stack, pushes that result or fetches an argument it is
  given, and the function is not called on an object a global leads to (a method of that object's
  class: step 2); it calls the function at one place, and the function is not shaped as a method
  (position 1 holds no Lua argument while the arguments begin after it or its code reads it). A
  handler given nothing names the one function it calls. 23 on each build, alike: 7 proven whole
  (`System::GetPlayer`, `Math::GetRandomInt`, `Math::GetRandomFloat`), 8 with proven parameters, 8
  unproven. Each has an address ID (2,512 on each build; the reports count methods and free
  functions apart) and is declared in `include/sow/script/<Class>.hpp`, in `sow::script::<Class>`,
  as a call through its address checked as a method's is; `derived.md` lists each with why, and
  why each of the other 214 static handlers besides `Create` and `Serialize` names none. A header
  no class needs any more is removed when the headers are written. The build comparison and the
  ID pairing hold the free functions to agree, apart from methods. Roadmap 3.10's count of
  `Create` and `Serialize` is corrected (125 and 126, not 160 and 132).
- argflow records what the call site leaves written at a static handler's own calls, as at a call
  on self (`live`, read by the signature rule: `Math::GetRandomInt`'s function hands r8 and r9 on
  unwritten to an import, and the handler writes neither); a fetch's value is as wide as the
  register it returns in (a float left in xmm0 was taken as 8 bytes wide). A code review found the
  marker of a return type not proven placed between `inline` and the type (standard C++ forbids
  it), handlers given nothing skipped, functions shaped as methods named, and five rules untested;
  each is fixed with its test. 50 new mutants: 739 in all.
- Correction to the README: each class's header declares its non-virtual methods (item 2.4); the
  status table still said they were to be declared.
- Item 3.4: what a class's constructor stores in a member through its address
  (`sdkgen/fills.py`, `filled` in `arguments.json`'s members). A class's constructor (where its
  vtable's `ctor_path` ends) hands `this + off` to a function whose every write over its own
  first 8 bytes stores zero or one object a builder makes of a constant-size allocation: 32 members
  on each build, alike, in 14 classes (NPC's 14 components among them: +0x2CE8 takes the 0xFF8
  bytes `0x45F354` builds on Steam). The headers declare the 31 no other rule declares as
  `m_pUnk<offset>` pointers that say what the constructor stores there on both builds and keep the
  Lua methods reaching them, and `derived.md` lists each. Only that store is claimed: what is
  stored there after it is not read. The global reader and this rule share the reading of a
  builder's table (`globalobj.table_of`). A code review found destructors counted as
  constructors, unread writes over the member, a crash on a third fill of a refused member and the
  Lua leads lost; each is fixed with its test. 34 new mutants: 773 in all.
- Item 3.6: an Is-predicate and its setter name one subject. Names that differ only by the
  predicate's `Is` (and, for a byte, by its `b` or `n` prefix) agree; the field keeps the Is form,
  so no published name changes. AISpawnVolume's +0x18C, which `IsEnabled` and `SetEnabled` had
  named two ways, is `m_bIsEnabled` (122 members named); ResurrectionTower's `m_bIsActive` and
  WorldCameraController's `m_bIsEnabled` gain their setters' proofs. 5 new mutants: 778 in all.
- Item 3.4: the value walk keeps a register a call is not seen to change (`sdkgen/registers.py`,
  the argument walk's reading, now shared). It dropped every volatile register at a call, so the
  159 constructors that store their table through the rcx they keep across their base's (BaseClass's
  and GameBase's among them) were not seen building their classes. All 433 are now: 490 more
  functions owned on Steam, 320 more places inside ClassDef objects where a table is stored, 28
  more table pointers declared (196), no member lost or moved, one more global resolved (6 of
  25: Steam's 0x26FFB08, a singleton whose constructor stores its own this there). 3 new
  mutants.
- The mutation check lets a mutant's tests run an hour (`TIMEOUT`, 30 minutes before): the two
  whose tests read both exes through test_steam_and_gog_agree now run about 26 minutes and then
  free some 40 GB as the interpreter exits. A run stopped past the limit no longer ends the
  check: it counts as killed only where the report pytest wrote as its session ended records a
  failing test, and as an error otherwise. 1 new mutant: 782 in all.
- Item 3.6: a setter that stores its bool's truth (`setne` after a test of it for zero) stores the
  bool, and a method's stores are kept one path in each object it reaches, two fields of one
  object naming neither. WorldCameraController's SetEnabled and SetAllowHints also store their
  bools in the object at +0x120, now a view with `m_bEnabled` and `m_bAllowHints`; NavMarker's
  +0x180 points to a view with `m_pQuestRecord`, and `m_nQuestRecord` gains SetQuestRecord's
  proof: 30 fields in 7 views, no name changed. Other values made from an argument's flags
  (`sete`, `setg`, `cmovne`) and an int's truth are not its value. retpaths no longer reads a
  compare's flags across an instruction that wrote them since (`add rcx, 8`). 11 new mutants: 793
  in all.
- Item 3.6: a setter whose method's only write to its object is one field, of a value made from
  its argument (`sdkgen/writepaths.py`, `written`), names that field where no stored argument
  does: AINodeAttract's and AINodePatrol's `m_nMovementSpeed`, `m_nGore`, `m_nPersonality`, NPC's
  `m_nBlockMountedBehavior` and `m_nNeverSimulate` among 8 new members, and setters' proofs for
  existing names. The return, stored and write walks now keep a register a call's callee leaves,
  as the value walk does (Steam's Quest::SetCanAwardItems keeps its this in r10 across a call):
  58 methods store a Lua argument (42 before), 130 members named by the accessor rules (118), 35
  fields in 8 views (30 in 7). Breaking: CCharacter's `m_nOverrideNavMarkerCharacterStates`
  (+0x23A0) is withdrawn: its setter hands its argument on, in rdx, to code that forwards it to a
  call through a pointer, which the walk now sees, so the field is no longer proven to be where
  the argument goes. 23 new mutants: 816 in all.
- Item 3.6: members named by the property their class's reader fills them with
  (`sdkgen/propnames.py`, `properties` in `arguments.json`). A placed object's reader stores
  `Get(record, Hash("Name"), default)` in its fields, the property's name a literal in the exe.
  Where a method of the field's class stores the property's value itself on every path on from the
  getter, nothing else is stored over the field, and the property fills that one field of the
  class, the property names it: 174 fields on both builds, alike. 148 new members, among them
  LookAtTrigger's `m_bLookAtLocked` and `m_fLineOfSightRadius`, LightBase's `m_fLightRadius` and
  AINodeBattle's `m_nSetupRecord` and `m_nCaptureNumber` (278 named by the accessor and property
  rules, 130 before); the 25 fields other rules already name keep their names and gain a
  `prop:Class.Property` proof, which facts checks as it checks a `lua:` one. No name changes. 31
  new mutants: 847 in all.
- Item 3.11, step 1: a slot no binding uses the result of is `void` when one implementation
  returns nothing on every path that returns and none returns a value (a function returning a
  value writes it on every path that returns, and overrides share the type). 29 of the 40 named
  slots whose return was unproven are now declared without `SOW_UNPROVEN_RESULT` (SetVisible,
  Remove, SetHidden, CCharacter's ShowHUD and SetMotionBlur among them): 45 signatures proven
  whole, 11 with proven parameters. 3 new mutants: 850 in all.
- Item 1.6: 8 virtual functions named by the very function. A slot whose table holds, at that
  slot, the function a named slot's line holds there (a function no table holds at another slot)
  has that name and signature: BaseLayerClass's and BrushBase's 0x18 to 0x1B are BaseClass's
  SetVisible, GetVisible, Remove and RemoveFromWorld, and their headers say so. 64 slots named, 51
  signatures proven whole, 13 with proven parameters. 4 new mutants: 854 in all.
- Item 3.11, step 2: what each function of the classes' tables reads of its parameters
  (`sdkgen/slotparams.py`, `slot_params` in `arguments.json`): of the 346 unnamed slots, 177
  parameter lists complete (147 of them `()`), 90 partial, 182 positions proven, alike on both
  builds; the cross-build check holds every definite read. No header changes yet. 79 new mutants:
  933 in all.
- Item 1.6: the engine's contracts for BaseClass's slots 0xC, 0x10, 0x12, 0x13 and 0x15, read in
  both exes (the creation routine, the per-frame tick, the model-string-key event), with the names
  the engine family's SDK gives them (OnPrecreate, OnObjectCreated, OnUpdate, OnModelStringKey,
  OnAllObjectsCreated) as LEADs: comments beside the `Unk_` declarations, through
  `facts/slots.json`. Breaking: `ClassDef`'s `uint32 m_nProps` at +0x28 is `uint8 m_bCreateHook`
  and `uint8 _pad29[3]`: the creation routine tests that byte for 1 before calling slot 0xD (17
  classes), no property count; `classes.json`'s `n_props` is `create_hook`. The property rule's
  record premise is measured: the creation routine copies the create params' +0x198 into the
  object's +0x50.
- Item 3.11, steps 3 to 5: signatures for the virtual functions without a name. 177 of the 346
  `Unk_` slots are declared with the parameters the game's code proves (what their implementations
  read, what the calls through an object's own table pass), 87 of them with their return type too
  (`bool Unk_071(uint32 nArg1)`, `void* Unk_003()`), alike on both builds; the comment beside each
  says what proves it, and `derived.md` lists all 346. Two new markers, `SOW_UNNAMED_SLOT` and
  `SOW_UNNAMED_RESULT`: a call still warns, since what the function does is not known. The other 169
  keep `SOW_UNKNOWN_SLOT`, now with what is known of them. `arguments.json` gains `slot_calls`, and
  `slot_returns` covers every table function. 61 new mutants: 994 in all.
  **Breaking:** an override or a call written against `void Unk_XXX()` of one of these 177 no longer
  matches its declaration.
- Item 3.11, step 6: 10 more of the unnamed virtual functions have their parameters proven, on both
  builds alike: 187 of the 346 now (88 with their return type too), 159 open. A call the game makes
  through its import table to a documented Windows or C runtime function (`EnterCriticalSection`, 34 in
  all) reads that function's documented parameters and nothing else (`sdkgen/imports.py`), where it used
  to leave the list open. 14 new mutants.
  **Breaking:** as for steps 3 to 5, for the 10.
- Item 3.6: seven more accessor rules. 11 new members on both builds, alike: BaseClass's `m_pName`,
  GameBase's `m_bVisible`, CCharacter's `m_bHasBrand` and `m_nSpawnAlarmArea`, CPlayerObj's
  `m_nCheckpointRespawnObject`, WorldPuzzleDoor's `m_bHidden`, KeyFramer's and CClientKeyframer's
  `m_vTargetOffset` (an `LTVector`), AISpawnVolume's `m_nLayout`, AISpawnerAmbientSet's `m_nSpawnCount`
  and `m_nAutoNodeTagRecord`; 292 named members in all. A virtual accessor names the field its slot's
  implementations return or store (`sdkgen/slotaccess.py`, `slot_accessors` in `arguments.json`);
  `Has` reads as `Is` does; the fuller of two names of one field; constant setters by the words they
  share (`constants` in `bindings.json`); three floats in a row; an argument stored beside cleared
  flags; a `cmovne`'s constant default. The build comparison holds the fields each method returns,
  stores and writes.
  **Breaking, a correction:** BaseClass's `m_nGore` (+0xCC) is withdrawn. GameBase::SetGore sets one
  bit of a flags word other methods use too, so the name was wrong; a write that keeps part of what
  its field held names nothing now.
- Item 3.12: names the exe's own texts give (`sdkgen/diagnostics.py`, `diagnostics` in
  `arguments.json`). `include/sow/named_classes.hpp` declares 73 C++ classes outside the engine's
  class table (the HUD, the menu layers, the online layer), named by the `X::X` their constructors
  load, each with its size, table, slot count and constructor, and 4 singletons (CAvianMgr,
  CSpiderMgr, CClutterMgr, CNativeLifeMgr) with the global that holds each; no member of them is known
  yet. 156 more address IDs on each build, 2,668 in all, `Global:` a new kind. 4 members carry the
  name a message of the game quotes. 81 new mutants: 1,165 in all.
  **Breaking, a correction:** `m_bCanSpawnWithoutGangLeaderTrait` is `m_bCanSpawnWithoutTrait` in
  AISpawnerAmbientGangMember (+0x200) and AISpawnerAmbientGangSimEvent (+0x1D8), the source's name
  (no release had the old one).

- Item 3.13: every field the classes' own functions use, themselves and through all they hand the object to
  (`sdkgen/objwalk.py`, `objclass.py`, `fields.py`, `data/<build>/fields.json`).
  The headers declare 6,075 more fields in 237 classes by their offset, each with the type its uses prove
  on both builds and the instruction that shows it: `m_pUnk02D0` is a pointer, `m_fUnk02C4` a float,
  `m_bUnk` a flag, `m_nUnk` an integer, and `m_Unk02B8` a field whose width alone is proven. They were
  padding before. A place only moved 8 bytes at a time is a comment: it may be two fields. No type is contradicted by
  the other build or by a member already declared, and three independent audits of earlier states found the rules'
  faults before anything was published. 235 new mutants: 1,439 in all.
  **Breaking:** the type of 46 members follows their uses. 44 that were `uint64 m_n...` are pointers, `void* m_p...`;
  of these release 0.2.0 had 12: AISpawnerAmbientLocation's `m_nLocation`, AISpawnerAmbientQuestJob's `m_nJob`,
  AISpawnerAmbientSet's `m_nAreaRecord` and `m_nScenarioSetup`, AISpawnerVignetteSet's `m_nGatherParams`,
  AlarmAreaListener's `m_nAlarmAreaRecord`, CCharacter's `m_nFaction` and `m_nSpawnArea`, CombatProp's
  `m_nDefaultState`, DynamicObjectGroup's `m_nScriptID`, and Quest's `m_nQuestOverride` and `m_nQuestRecord`.
  ScriptTimer's `m_nIntervalMax` and `m_nTickLength` are `uint32`. A `m_Unk` name goes away when the field gets a
  name: do not build on it.
- Item 3.14, steps 1 to 3: what the pointers point to (`sdkgen/pointed.py`, `inner.py`,
  `data/<build>/pointers.json`). 120 member pointers have the class of what they lead to: `CCharacter* m_pMount`
  and `m_pRider`, NavMarker's `BaseClass* m_pTargetObject`, QuestRelay's `Quest*`, CCharacter's `CPlayerObj*`.
  Each says what shows the class: a method of it called on the object, a function that uses that class's own
  part, or a class check. 1,552 more point to a view with the fields the game's code uses there, 9,831 fields in
  961 views; 76 views belong to several members, which one table shows to be one type, and are declared once in
  `include/sow/views/`. 405 more fields of the classes themselves are declared, used by the functions of the
  objects they hold or through a typed pointer, and 97 fields get a kind. Both builds agree on every object and
  class, and no field is decided two ways. 156 new mutants: 1,575 in all. **Breaking:** pointers that were
  `void*` have a class's or a view's type. `CCharacter::CombatView` is another name for `CCharacterCombatView`,
  which 19 members point to; the view `QuestRelay::Unk0140View` is gone (its pointer is a `Quest*`). Seven
  members are renamed by what the pointers show: Quest's `m_nAreaRecord`, `m_nFailureReason`,
  `m_nDistanceFailureReason`, `m_nPlayerDeathFailureReason` and `m_nNavMarkerTarget`, and
  DynamicObjectGroupBrush's `m_nAlignment`, are `m_p...`; Quest's `m_nClearSimEventOnCleanup` is
  `m_bClearSimEventOnCleanup`. Release 0.2.0 had six of them (not `m_nNavMarkerTarget`). Seven fields declared
  as flags take a value no one knows and are `m_Unk`.
- Item 0.4: a scan of one build takes 4 GB of memory and under 10 minutes; it took some 47 GB and
  27 minutes. `sdkgen/insns.py` keeps the fields of an instruction the generator reads, not
  capstone's whole record of it, and every one is held to capstone's by a test. The data is the same.
  21 new mutants: 1,186 in all.
- Item 3.11, step 7: 41 more of the virtual functions without a name can be called with proven parameters,
  on both builds alike: 228 of 327 now (114 with their return type too, 88 before), 99 open. The generator
  reads the calls the game makes on every object whose class it knows (1,213, 265 before), what each passes
  and does with the result, and holds a function that passes its parameters on to such a call to what the
  slot called takes. A parameter on the stack no longer needs a proven type to be declared (its place there
  is the same for any). BREAKING: `Unk_085` to `Unk_088` are declared by CCharacter, no longer by NPC and
  CPlayerObj each, `Unk_027` to `Unk_029` by CClientCinematicEffectBase, no longer by CClientCinematicEffect
  and EffectSeq, and `Unk_024` to `Unk_029` by AtmosphereController, no longer by its three children: a call
  on any of them still compiles, a pointer to a member of it is the base's. `slot_calls` in `arguments.json`
  lists its calls by the class of their object (`classes`, `objects`) instead of the function that reaches
  them (`functions`), and `slot_params` gains `object_calls`. FIXED: `Unk_029` of AtmosphereLinear and
  AtmosphereSpatialBlend lacked the parameter AtmosphereVolume's reads. 57 new mutants: 1,618 in all.
- Item 3.15, step 1: the game's database, as the exe declares it (`sdkgen/startup.py`, `schemas.py`,
  `data/<build>/schemas.json`): 3,137 types of record (`HUDWidget`, `BossInfo`) with 25,061 settings, each
  with its name, type and default, the enum or the type of record it leads to, its bounds and its flags' names.
  The exe's static initializers build them; the generator runs those on its emulator, as the C runtime does before
  the game starts, and believes a run only where it depends on nothing that ran before. New header
  `include/sow/enums.hpp`: the game's 400 enums with their 3,793 values, as `enum class`es of 32 bits
  (`sow::EActions::Jump`). Both builds agree on every type, setting, enum and value. 82 new mutants: 1,700 in all.
- Item 0.1: `tools/mutation_check.py --part K/N` runs one of N parts of the mutants, and the CI shares them out between
  four jobs: one job alone ran into its 30-minute limit. 4 new mutants: 1,704 in all.
- Item 3.15, step 2: fields named by the game's database (`sdkgen/getters.py`, `setnames.py`). The generator finds the
  functions that return one setting of a record by running them (10,605 on each build, listed beside each setting in
  `schemas.json`) and follows what they return to where it is stored. A field that one setting fills on both builds,
  and nothing else but constants, takes the setting's name and type: 118 members (`CombatProjectile::m_fMaxTurnSpeed`,
  `m_pRangedWeaponData`, `CCharacter::m_ePlaybackMethod` with the type of its enum) and 124 fields of views; 207 more say
  which setting fills them. A text is a `const char*`. 99 places the code only writes are proven pointers, for what is
  stored there is a setting's address. BREAKING: a field so named no longer has its `Unk` name, nor the view it leads to
  (`CombatProjectile::Unk0318View` is `RangedWeaponDataView`, `AnimatedCameraAnchorUnk0188View` is
  `WorldPerspectivePuzzleModelConfigView`). 85 new mutants: 1,789 in all.
- Item 3.15, steps 3 and 4: the game's records as C++ (`include/sow/db/`, `sdkgen/database.py`, `emit_db.py`,
  `recordtypes.py`, `data/<build>/database.json`). Every one of the 3,137 types of record is a struct with a `Get` and a
  `Set` for each of its settings, by the setting's own name, with the default the exe declares: 41,029 functions. After
  `sow::Init`, `sow::db::Find<T>(name)` finds a loaded record, `ForEach<T>` visits all of a type (of the 2,687 types in the
  game's own database: for the other 450 neither compiles), and a member that leads to
  one leads to its settings: `projectile->m_pRangedWeaponData->SetMaxTurnSpeed(180.0f)`. 409 members are declared as such
  pointers, 21 of them to a `db::Record` of a type not known (`BaseClass::m_pUnk0050`, the record an object is made from).
  New ID `Global:GameDatabase`: 2,669 on each build. The structs and the game's own getters read the same made-up records alike
  on both builds. Not yet run in the game. BREAKING: members that lead to records have the record's type, where they
  were `void*` or had a view of it (145 such views are gone), and `MessageBox`, a value of an enum, is `MessageBox_` (it is a macro
  of `<windows.h>`). FIXED: two functions on each build listed as getters are none (they answer yes or no): 10,603.
  164 new mutants: 1,953 in all.
- Item 4.2: a mod to start from, `examples/first_mod`: a DLL that logs the build, what the game's database holds and the player's
  position and health, and sets the player's speed if asked to, with a guide. The tests build it with CMake and run it in a
  program that stands in for each build of the game; not yet run in the game itself. New in the SDK: `sow::Cast<sow::NPC>(object)`,
  `sow::IsA<T>` and `sow::ClassName` (`include/sow/cast.hpp`) ask what class an object is, as the game's own casts do.
  19 new mutants: 1,972 in all.
- Item 3.16, step 1: the objects the game saves (`include/sow/saved.hpp`, `sdkgen/savefile.py`, `saved.py`, `emit_saved.py`,
  `data/<build>/saved.json`). The Nemesis System's captains, factions, pools and events, their gear, the player's inventory and the
  quests' state are no engine classes, and nothing named them so far; the game's save code does, value by value. 26 objects with
  187 named values, alike on both builds: `sow::saved::FactionMember` has a captain's name, level, tribe, role, personality,
  scars and kills. `GetFactionMgr()`, `GetQuestMgr()`, `GetGameDataVars()` and `GetInventory()` lead to them, by the new IDs
  `Saved:` (2,673 IDs on each build). The example mod logs every captain. Not yet run in the game.
  108 new mutants: 2,080 in all.
- Item 3.16, step 2: what the save code asks a function for (`sdkgen/picks.py`: a small function is run on a made-up object, which
  shows the place or the bit it picks). A captain's 25 flags, `HasFlag(EFactionMemberFlags::IsDead)` and `SetFlag`, by an enum of the
  exe's own; 15 more of the models a captain is made of and `SMCStorage::m_eBodyType`; the functions behind `RowNumber`,
  `MaxRewardXPLevel` and `CanSave`, in comments. 228 named values. The example mod says which captains are dead and which the player's.
  59 new mutants: 2,139 in all.
- The checks on GitHub name the mutant that fails where anyone may read it, and one test no longer depends on what the heap
  holds. 6 new mutants: 2,145 in all.
- Item 3.16, step 3: from a character to its captain, and what the code does with a captain's other places. A captain is kept by a KEY, its
  faction's record and its number there: `GetFactionMember(pNpc)` finds the one a `CCharacter` is, `GetBoss` whom a captain serves, `GetSource`
  and `GetOther` the two of a `Relationship`, as the game's own lookup does, which was run on made-up factions to prove it. 573 more
  fields in `sow/saved.hpp`, 7 pointers from one object to another (`FactionPool* m_pFactionPool`), 2 to an object of a class.
  CHANGED: 41 pointers to records have the record's type (`db::Faction_Tribe* m_pTribe`, once `db::Record*`): include `sow/db/Faction.hpp` to
  read one. The example mod says whom each captain serves. The emulator multiplies into two registers. 99 new mutants: 2,244 in all.
- Correction (found by an audit of both exes): a record's comment in `sow/saved.hpp` said "a record of X", X being the category the loading code
  looks it up in. For `AmbushMgr::ChanceEntry::m_pAmbushChanceRecord` that is not what it is (a record of `Faction/Ambush/Chance`): the game's
  own code looks in the wrong category. The comments now say "looked up in X as it is loaded". No name, type or offset changed.
- Item 3.16, step 4: the lists no save code names, the game's references, arrays and sizes. 66 more lists in `sow/saved.hpp` that a range-for walks, with
  what their elements hold: a captain's traits (`FactionMember::m_aUnk0198`, `db::Faction_Trait*`), the captains that guard one by their keys
  (`m_aUnk02E8`; `GetFactionMember(Key)` finds each), a faction's rows, the quests' items. `Reference<T>`, how the game refers to an object that
  may go: 5 of them and 23 lists, 26 with what they lead to (`Reference<Quest>`). `Link`, a place in a linked list: 16. Arrays in place, by the
  functions that index and build them: 7 (`QuestMgr::m_aUnk01A8[7]`, three lists of quests for each way a quest starts). The sizes of 10 objects.
  CHANGED: `Faction::m_pFactionPool` is `m_refFactionPool` (the pool is its `m_pTarget`), `Faction::m_pFactionMember` is `m_refFactionMember`, and
  members that are part of a list, a reference or an array are no longer members of their own (`m_pUnk0018` of `Faction`, `GauntletMgr` and `QuestData`).
  110 new mutants: 2,354 in all.
- Item 3.17, step 1: names from the game's reports. The game reports what happens to its makers' server with a name for each value, and the code that
  does names 7 more fields in `sow/saved.hpp`: `FactionMember::m_szGUID`, `m_szUnpackSlug`, `m_nCreatedAt`, `m_nStateID`, `Faction::m_szGUID`,
  `m_nCreatedAt`, `m_nStateID`. For 16 more names (`is_spy`, `rarity`, `turns_remaining`) the function that answers them of an object stands in a
  comment with both builds' addresses, what it is handed and, for 5, the bit it answers with. Nothing is sent, and nothing of a report is kept but
  the names. A text in an object has the length the game's own copying code is told (4 texts); where none is, the comment says so.
  CHANGED: those seven had their offsets for names (`m_Unk03D0`, `m_Unk0400`, `m_Unk0460`, `m_Unk0468`; `Faction`'s `m_Unk021E`, `m_Unk0250`, `m_Unk0258`).
  114 new mutants: 2,468 in all.
- Item 3.16, step 5: the saved objects from the engine's classes. 11 pointers of the classes have the struct of `sow/saved.hpp` they lead to:
  `CCharacter::m_pInventory` (`saved::Inventory*`), `Quest::m_pUnk0210` (`saved::SimEvent*`), `FactionMemberProp::m_pUnk03A0` (`saved::FactionMember*`),
  and those of `CPlayerObj`, `CWorldUICharacter`, `CombatProp`, `InventoryItem`, `PortraitLocation` and `WorldUIMenuManager`. What the classes do through
  them joins what is known of the objects: 9 fields have a stronger type and 8 are new, 15 of them `Inventory`'s. The four keys that classes hold are typed.
  CHANGED: the views those pointers had are gone (`CCharacter::InventoryView`, `Quest::Unk0210View` and nine more); `Quest`'s two accessor names are the save
  code's in `saved::SimEvent`: `m_pSimEventRecord` is `m_pSimEvent`, `m_pSimEventUnlockSubjectTrait` is `m_pSubjectTrait`.
  22 new mutants: 2,490 in all.
- Item 3.18, step 1: the references to objects that may go, in the engine's classes. 301 members in 106 classes are a `Reference<T>` (`sow/core.hpp`),
  which a mod uses as the pointer it holds and which the game clears when the object goes: `CombatProp::m_refUnk04B8` leads to a `QuestTrigger`. All
  that is known of one is known of every other of its type, so 119 lead to a class or a saved object and 139 to a view; 43 are a `Reference<void>`.
  The 11 whose pointer has a name keep it, a pointer as before (`m_pCombat`), behind a `ReferenceLink`.
  CHANGED: what a reference was read as is one member now: `Quest::m_pUnk0210` is `Quest::m_refUnk01F0`, `QuestRelay::m_pUnk0140` is
  `QuestRelay::m_refUnk0120`, and 129 table pointers inside one (`m_pTable01F0`) are gone with it. Four names a script hands on as a number are
  pointers: `CCharacter::m_nActiveQuest` is `m_pActiveQuest`, `m_nObjectAttachedTo` is `m_pObjectAttachedTo`, `CPlayerObj::m_nCheckpointRespawnObject` is
  `m_pCheckpointRespawnObject`, `TeleportPoint::m_nRelativeObject` is `m_pRelativeObject`. Views several members share may be named after another of them.
  69 new mutants: 2,559 in all.
- Item 3.18, step 2: the arrays in place. 66 members are arrays, as long as the game's code has them (`sdkgen/arrays.py`): one field each a C++ array of
  it (`WorldPerspectivePuzzle::m_aUnk0260`, 23 pointers), any other a struct of its own (`CombatListener::m_aUnk0120`, 30 of `Unk0120Entry`), whose fields
  have the uses of every element. `for (auto& entry : lights->m_aUnk0120)` walks a `LightController`'s 4 lights.
  CHANGED: 80 members of 32 classes that lay in one are in its element: `CCharacter::m_ePlaybackMethod`, `m_fMinPlaybackRate`, `m_fMaxPlaybackRate`,
  `m_fTargetPlaybackRate` and `m_fMinTime` are `CCharacter::m_aUnk1B40[i]`'s, one in each of 8, beside the `Ragdoll.Sequence` record it plays. The views
  such members led to are the element's too (`WorldUIFortPiece::Unk0120Entry::Unk0008View`).
  82 new mutants: 2,641 in all.
- Item 3.18, step 3: the lists that grow. 448 members are a `DynArray<T>` (`sow/core.hpp`) in place of the four fields each was read as (`sdkgen/growing.py`),
  224 in 76 classes and 224 in the views of what pointers lead to: `for (auto& objective : quest->m_aUnk0190)` goes over a quest's objectives. 99 hold
  references, 37 pointers to records, 22 a struct with the uses of every element; the rest say how long an element is, but for one.
  CHANGED: 770 members of 75 classes, none of them with a name of its own, are parts of a list, and the views of a list's first element are gone with
  them: `Quest::Unk0190View`'s `m_nInitialProgress` and `m_nCompleteProgress` are `Quest::Unk0190Entry`'s, with its `m_pObjective` and `m_bRequired`. An
  array of lists is one (`CombatListener::m_aUnk0120`, a `DynArray<db::Record*>[30]`, had elements of a struct `Unk0120Entry`).
  128 new mutants: 2,769 in all.
- Item 3.18, step 4: the references in what the classes' pointers lead to. 288 more members, in 76 kinds of object, are a `Reference<T>`: to a
  character's combat state in what the player leads to (`player->m_pUnk2FA0->m_refUnk01C8->m_fHealth`), to an `AINodePatrol` in what an NPC does
  (`NPC::Unk2CE8View::m_refUnk0540`). What code does with one says what every reference of its type leads to, so six more lists say what they hold (`NPC::m_aUnk2F50`).
  CHANGED: the members of 76 views that a reference was read as are one member, none of them with a name of its own. Four views are declared once now
  (`AINodeSmartObject::Unk0278View` is `AINodeSmartObjectUnk0278View`; so `AINodeUsableAbstractUnk0228View`, `WorldUIFactionHierarchyUnk01E8View`,
  `WorldUIMenuManagerUnk0338View`), and `WorldMapUnk04F0View` is gone: the object is a `WorldUIInteractable`.
  43 new mutants: 2,812 in all.
- Item 3.18, step 5: the saved objects' own lists and references. 70 lists of `sow/saved.hpp` are a `DynArray<T>`, the engine's list that grows, where they were
  a `Range<T>` and the two members after it, and 3 are new (`FactionMember::m_aUnk0210`, `Faction::m_aUnk0128`, `FactionMgr::m_aUnk01F0`). Run on a made-up
  list, a function that adds an element to one says what references it makes there: 14 more lists of the classes hold references, 12 of them with what these lead
  to, 9 more a struct that has some, and 2 of the saved objects' do (`FactionMember::m_aUnk0210`, to a `CCharacter`; `FactionMgr::m_aUnk0258`, to a `StreamingStamp`).
  CHANGED: the members that are a list's room and whether it owns its elements are parts of it (`Faction::m_nUnk00A0`, `m_bUnk00A4`), none with a name of its own.
  54 new mutants: 2,866 in all.
- Item 3.18, step 6: what builds the objects that the classes' pointers lead to. 38 kinds of object, behind 46 members, have their exact length in
  their view (`static_assert(sizeof(...))`), with what builds them on each build, and all that their constructors and the functions of their tables do:
  11,132 fields behind the pointers where 10,818 were, and 325 references where 288 were. A member that a new object's address is stored in is a
  pointer: `UISceneCamera::m_pUnk0180` to `m_pUnk01B0`, seven that were a comment.
  CHANGED: members whose objects one constructor builds share a view, so `CinemaPlayer::Unk0170View`, `CWorldUICollectible::Unk01D8View`,
  `CWorldUIGarrison::Unk01D0View`, `InventoryItem::Unk0140View` and `WorldUIFactionHierarchy::Unk01B8View` are `CinemaPlayerUnk0170View` and so on, in
  `sow/views/`, and the views they had in other classes are gone. `AINodeUsableAbstractUnk0198View` is an `NPC` and `CCharacter::Unk2288View` an
  `InventoryItem`. 15 places of views, none with a name of its own, have another kind (`NPC::Unk2CD8View::m_Unk0128` is `m_fUnk0128`), and
  `CharacterProp`'s aimer flag has the database's name, `m_bAimerIsObjectRelative`.
- Item 3.18, step 7: the lists that code frees where they lie. 32 more members are a `DynArray<T>` (`CPlayerObj::m_aUnk3E38`, `NavMarker::m_aUnk04C0`,
  `InventoryModel::m_aUnk0170`), 464 in all, and code that counts a list's elements says how long one is: that of `WorldFocusPuzzle::m_aUnk01D0` is known
  now. 4 more lists of `sow/saved.hpp` are one (`Faction::m_aUnk00C0`, `FactionMgr::m_aUnk0198`), and `FactionMember::m_aUnk0210` holds references to an `NPC`.
  CHANGED: the members that were such a list's parts are in it, and the views of its first element are its element's (`CCharacter::Unk1F60View` is
  `Unk1F60Entry`). Three places of `CCharacter` that only an inlined `memcmp` read as numbers say so no more: `m_nUnk1E34` is `m_Unk1E34`, `m_nUnk1F58`
  is `m_Unk1F58`, and `m_Unk1F50` is a comment.
  116 new mutants: 2,982 in all.
- Item 3.19: the engine's interfaces, `include/sow/engine/` and `data/<build>/engine.json`. The object the game calls its engine through and the 21 it leads to,
  each with its exact size, tables and functions: 1,063 functions, 838 of the 1,031 that are no destructor with their parameters proven, 259 of them with the return
  type too. `sow::engine::Engine::Get()` is the way in, after `sow::Init` (`Global:Engine` is its address ID). The exe's own texts name three of the interfaces
  (`IEngineInput`, `IEngineAnimation`, `IEnginePhysics`) and seven functions; the rest are named by their place. BUILT, NOT RUN in the game.
- The readers put right (item 3.19, step 4): what an instruction does to its memory where capstone says it wrongly, a register a test has found to be zero, what a call hands on the
  stack, how wide each register's own reads are, which conversions and compares show a type, registers a callee leaves, leaf functions, and code the Steam exe's protection wrote.
  Of the classes' 327 unnamed functions 116 are proven whole now, two more than before (`CCharacter`'s slot 0x2F takes a float, `WorldUIInteractable`'s 0x3A returns a `uint8`),
  `GameBase`'s slot 0x22 can be called, and 13 more say their parameters more exactly (a `void*` or a `uint8` where a `uint64` stood). `CCharacter`'s slot 0x26, still open, takes a
  `uint32`, not the `uint16` it said; `WorldMapNavMarker`'s 0x23, still open, says no type where it said `bool`: a function its argument is handed to lies deeper than the reader follows.
  `CombatProjectile` (+0x2A0) and `QuestTrigger` (+0x1C8) hold a `Reference<CombatProp>` each. A function one build's code leaves unproven, for nothing but what a call may read
  there, is unproven on both.
  BREAKING: three names of `NPC`'s members were wrong and are withdrawn: `m_pBrandedAlignment` (+0x2EE8) and `m_pAlignment` (+0x2EF0) are `m_pUnk2EE8` and `m_pUnk2EF0` again, `m_pDespawnOffscreenAlignment`
  (+0x2EC8) `m_pUnk2EC8`: they are places in an array one function fills by number.
  300 new mutants: 3,281 in all.
- Item 3.20, step 1: what the engine's functions make. 25 more kinds of object in `include/sow/engine/`, each made anew at each call of a function of an interface,
  with its exact size and tables: 47 objects with 1,369 functions in all, 1,096 of the 1,315 that are no destructor with their parameters proven, 284 of them with the return
  type too. `CMaterialOverrideHandle`, which `EnginePart_018`'s slot 0x68 makes, changes how one object is drawn: 16 of its 30 functions have the names the exe's own texts give them
  (`SetParamFloat`, `SetParamVector4`, `SetParamTexture`, `SetParamInt`, `CopyParam`, `RemoveAllOverrides`). BUILT, NOT RUN in the game.
- Item 3.20, step 2: 27 members of the classes lead to an object of the engine's and have its type: `CCharacter::m_pUnk29A8` is an `engine::CMaterialOverrideHandle*`, where it was a `void*`.
- Item 3.20, step 3: the functions the exe's own texts name. 161 beside the engine's; 66 are shown by something else too to be a method of the class the text names, and have an address ID
  (`CUIPauseMenuBaseLayer::OnActivate`; 61 are of the libraries built into the exe, `avBool::print`, `hknpBroadPhase::setFromCopy`), four of them to call as members: `saved::FactionMgr::EquipFortUpgrade`, `RemoveFortUpgrade`, `UnequipFortUpgrade`, `RemoveNonPlayerPurchasedFortUpgrade`. The other 95 are LEADs
  in `derived.md`. `data/<build>/arguments.json` has them all (`said`).
- What building these put right in the readers: an object left in a smart pointer is followed, so 118 kinds of object behind the classes' pointers have their exact size, where 40 had, and
  11,689 fields are read behind the pointers, where 11,248 were. How wide a parameter is, is read through every call below: of the 327 unnamed functions 117 are proven whole now
  (`AINodeUsableAbstract`'s slot 0x52 is `float ()`) and 116 with their parameters. A typed parameter's width in `engine.json` is its type's (a `bool`'s was given as 8 bytes).
  CHANGED: parameters that said `uint64` say what the code reads: slot 0x24 of `CClientCinematicNonAnimPropEdit` and of `CinematicMaterialController`, the third of `AISpawnerAmbientSet`'s slot 0x23
  and of `GameBase`'s 0x22 take a `uint32`, the third of `EffectPreviewer`'s 0x23 a `bool`; `WorldMapNavMarker`'s 0x23, still open, says `bool` again.
  CHANGED: members whose objects one constructor builds share a view, and more of these constructors are known, so 24 views are gone. `AINodeBattle::Unk0570View` is `AINodeBattleUnk0570View`
  (what `CombatProjectile` +0x2F0, `CombatProp` +0x4E0 and `MapMarker` +0x120 lead to as well), `CCharacter::Unk22B0View` is `CCharacterUnk22B0View` (`CharacterSeverModel` +0x130, `CombatCompanionModelInstance` +0x120; what was
  `CWorldUIGarrisonUnk01D0View` is this one too), `CCharacter::Unk2340View` is `CCharacterUnk2340View` (`CharacterSeverModel` +0x138, `CombatProp` +0x3F0, `CWorldUICharacter` +0x730, `FactionMemberProp` +0x3A8,
  `Prop` +0x138), `CPlayerObj::Unk3908View` is `CPlayerObjUnk3908View` (`CPlayerObj` +0x3EC8, `WeatherCameraFXController` +0x120), `CWorldUICharacter::Unk01D8View` is `CWorldUICharacterUnk01D8View` (`SpiderObject` +0x130) and
  `CWorldUICollectible::Unk0208View` is `CWorldUICollectibleUnk0208View` (`CWorldUIGarrison` +0x1E0, `CWorldUIStash` +0x1E0), in `sow/views/`; `WorldUIMenuManager` +0x3A0 leads to a `CinemaPlayerUnk0170View`.
  BREAKING: a field of such an object that one class fills from one setting and another class from another has no name: `m_pFXSequence` of what `WeatherCameraFXController` +0x120 leads to and
  `m_pHiddenFxSequence` of what `CPlayerObj` +0x3EC8's view had are `m_pUnk00D0`, a `db::Client_ClientFXSequence*` as before; so is `m_pStates` of what `CWorldUICharacter` +0x740 leads to (+0x518).
  143 new mutants: 3,424 in all.
- Item 3.21: which records the game's functions take. 271 parameters and results of 252 functions and virtual functions are records of the game's database, 246 of them of a known type: `CCharacter::ApplyBuff(db::Combat_Buff* pBuff)`,
  `Quest::DisplayObjectiveList(db::Quest_ObjectiveList* ...)`. Each takes what `sow::db::Find<...>(name)` gives, one of another type does not compile, and its comment names the category such a record lies in. `data/<build>/arguments.json` says
  what each parameter is read as (`records`) and in which category each Lua method looks its argument up (`category`); `database.json` says what the game reads the records of 181 categories as (`read_as`). 841 of the 1,260 categories hold records of a known type.
- 519 pointers lead to records of the database, where 398 did, 484 of them of a known type: a record found in a category, or handed over by a script, is followed to where it is stored.
  BREAKING: 37 members that said `m_n...`, a `uint64`, are pointers now and say so: `AINodeBattle::m_nPresentationBannerTextRecord` (`m_pPresentationBannerTextRecord`), `AINodeSet::m_nSmartObjectOverride` (`m_pSmartObjectOverride`), `AINodeSet::m_nAutoNodeTag` (`m_pAutoNodeTag`), `AISpawnCloset::m_nOpenAnimation` (`m_pOpenAnimation`), `AISpawnCloset::m_nCloseAnimation` (`m_pCloseAnimation`), `AISpawnCloset::m_nFortAssaultTag` (`m_pFortAssaultTag`), `AISpawnerAmbientBase::m_nPredicate` (`m_pPredicate`), `AISpawnerAmbientBase::m_nAutoNodeTag` (`m_pAutoNodeTag`), `AISpawnerAmbientBase::m_nFortAssaultStage` (`m_pFortAssaultStage`), `AISpawnerAmbientBase::m_nFortAssaultStageList` (`m_pFortAssaultStageList`), `AISpawnerAmbientGangMember::m_nAIType` (`m_pAIType`), `AISpawnerAmbientQuestJobNormal::m_nJob` (`m_pJob`), `AISpawnerAmbientQuestPreset::m_nQuestPresetMember` (`m_pQuestPresetMember`), `AISpawnerAmbientRow::m_nRequiredRow` (`m_pRequiredRow`), `AISpawnerAmbientSet::m_nSpawnPredicate` (`m_pSpawnPredicate`), `AISpawnerAmbientSet::m_nRemovalRecord` (`m_pRemovalRecord`), `AISpawnerAmbientSet::m_nAutoNodeTagRecord` (`m_pAutoNodeTagRecord`), `AreaListener::m_nAreaRecord` (`m_pAreaRecord`), `AreaListener::m_nAreaForAILocations` (`m_pAreaForAILocations`), `AvianMarker::m_nAvianRenderIDSetup` (`m_pAvianRenderIDSetup`), `Camera::m_nTransitionOut` (`m_pTransitionOut`), `CCharacter::m_nCombatCharacterType` (`m_pCombatCharacterType`), `CCharacter::m_nPersonality` (`m_pPersonality`), `CinemaPlayer::m_nLocator` (`m_pLocator`), `CombatProjectileEmitter::m_nDefaultItem` (`m_pDefaultItem`), `CombatProjectileEmitter::m_nItemOverride` (`m_pItemOverride`), `InventoryItemUI::m_nOverrideNavMarker` (`m_pOverrideNavMarker`), `InventoryItemUISpawner::m_nAreaOverride` (`m_pAreaOverride`), `MapCanvas::m_nCanvasSettingsOverride` (`m_pCanvasSettingsOverride`), `MobController::m_nLocator` (`m_pLocator`), `NavMarker::m_nQuestRecord` (`m_pQuestRecord`), `SpiderHabitatMarker::m_nSpiderRenderIDSetup` (`m_pSpiderRenderIDSetup`), `TriggerSpatialBase::m_nIncludedCharacterTypeList` (`m_pIncludedCharacterTypeList`), `TriggerSpatialBase::m_nExcludedCharacterTypeList` (`m_pExcludedCharacterTypeList`), `WorldActiveTag::m_nTagRecord` (`m_pTagRecord`), `WorldUIInteractionPoint::m_nIncludedReplayType` (`m_pIncludedReplayType`), `WorldUIInteractionPoint::m_nExcludedReplayType` (`m_pExcludedReplayType`).
  CHANGED: 46 more members have the type of the record they lead to where they were a `void*`, a `db::Record*` or a view of their own, so 21 views are gone: `AINodeBattle::Unk0368View`, `AINodeBattle::Unk03A0View`, `AISpawnCloset::FortAssaultSideView`, `AISpawnerAmbientBase::AreaView`, `AISpawnerAmbientBase::FortAssaultSideView`, `AISpawnerAmbientBase::FortAssaultTagView`, `AISpawnerAmbientLocation::LocationView`, `AISpawnerAmbientSet::ScenarioCategoryView`, `AISpawnerAmbientSet::HijackTypeView`, `Camera::Unk0158View`, `CCharacter::SpawnAreaView`, `CombatTeleportPoint::Unk0120View`, `CombatTrapPlacement::AlignmentView`, `CombatTrapWorld::AreaOverrideView`, `DynamicObjectGroup::ScriptIDView`, `DynamicObjectGroup::Unk0158View`, `DynamicObjectGroupBrush::AlignmentView`, `DynamicObjectGroupPlacement::Unk0130View`, `Quest::Unk0250View`, `RemoteScript::ActivationRecordView`, `ScenarioOverrideVolume::Unk0120View`.
- What a function returns that ends in a jump to another is what that one does.
- 13 more arrays in place are known (eight of 36 elements, such as `CPlayerObj::m_aUnk3BF8`), two more lists that grow, and one more object of the
  engine's, made by the physics, with 14 functions (`include/sow/engine/`). `Unk04E0` and `Unk04F0` of `CCharacterCombatView` are arrays of two now.
  164 new mutants: 3,588 in all.
- Item 3.22: the game's own Lua, for mods. The exe holds Lua's whole compiler, so a mod can run a script from plain text with everything the game's scripts have.
  - `sow/lua.hpp`: `sow::lua::Run(L, text)`, calls by name with C++ values (`CallLibrary(L, 1, "System", "GetPlayer")`, `CallMethod`), C++ functions given to scripts (`Register`), values there and back.
  - `examples/lua_mod`: a DLL that runs `lua_mod.lua`, the file beside it, in the game's Lua, and again each time it is saved. No C++ is needed.
  - `lua/library/`: all the game registers with its Lua, 130 classes, 17 libraries, 1,604 functions and 200 tables of records, described for an editor, with what each function takes and gives. `data/<build>/lua.json` has it with its addresses.
  - `examples/common/game_thread.hpp`: runs a mod's function on the game's own thread, with nothing of the game patched.
  - 13 address IDs, `Lua:Load` and the rest. NOT RUN in the game yet; the Lua code of the GOG exe was run outside the game with all of its registrations, the header and the example DLL.
- One more script function's handler is read, `CPlayerObj:Script_OnEnterThermalVent`: a handler may store its names through any register that points into its frame. 1,574 in all.
- The SDK ran in the game for the first time, on Steam: `docs/in-game.md` says what was tried and what happened. `BaseClass::m_fScale` (+0xC8), a comment until now, is a member: IN-GAME CONFIRMED.
- CHANGED: `examples/first_mod` works on the game's own thread, and a number in `first_mod.txt` throws the player that many meters up. It set a speed before, which no code of the game was found to read again.
  167 new mutants: 3,755 in all.
- The counts in the state tables of README.md and ROADMAP.md are held to `data/` by a test (`tests/test_status.py`); those that had gone stale are right again, and the roadmap's items say where each stands today.
- Item 0.1: the CI shares the mutants out between eight jobs: one of four ran into its 30-minute limit on GitHub. A test holds each
  part to the 600 mutants a job has time for. 1 new mutant: 3,756 in all.

## 0.2.0 (2026-12-18)

Milestone 1, signatures, is complete. The 56 named virtual functions carry the signatures their
Lua bindings prove (16 whole, 40 with proven parameters), every proven override is declared, and
the 744 non-virtual methods Lua reaches are named and typed, each listed in its class's header with
its Steam and GOG addresses (calling them needs the address library, roadmap 2). Every concrete
class has its table and every class derives from its C++ base; 102 members are named, and 168
table pointers of the objects classes build inside themselves. Steam and GOG agree on all of it. Regenerated from both exes for this release: the data and headers are
byte for byte what `sdkgen` produces, the version string aside.

Headers:

- Item 0.1: `tools/mutation_check.py --jobs N` runs N mutants side by side (default: half the processors),
  those that read a game exe one at a time; CI runs 4 at once. 4 new mutants.
- Signatures read their implementations' own code (closing roadmap 1.5's limits on them).
  SetDepthOfFieldToDefaults, DebugEnter and DebugExit return `void`, proven: every implementation
  writes no return register. 16 signatures are proven whole (was 13). SetSpawnArea and
  SetSpawnAlarmArea take `(void* pArg1, bool bArg2)`: NPC's implementation tests the second as a
  truth value and the calls pass 1. No signature keeps `SOW_UNPROVEN_SIGNATURE` now. Breaking: the
  spawn areas' second parameter is `bool` (was `uint8 nArg2`). `derived.md` says what proves each
  return type and each such parameter, and that 7 of the 9 bool slots' implementations all return
  only 0 or 1.
- Each class derives from its C++ base: the class its constructor builds (roadmap 3.9). Seven
  classes are built on another than their ClassDef parent and now derive from it: SkyCamera from
  GameBase (was BaseClass), WorldModelDetail from BaseClass (was a root), WorldUIFort from
  WorldUIInteractable, WorldUIMapPointOfInterest, WorldUIMapZoneInfoNode and WorldUIRegionPoint from
  WorldMapNavMarker (were GameBase), CinematicFireStream from CClientCinematicMovementBase (was
  CinematicObject); each header names its ClassDef parent. They inherit their bases' members and
  slot names and no longer declare their bases' slots or overrides again: 429 slots declared (was
  514), 1,058 overrides (was 1,071). CinematicMaterialController is built on a C++ base no ClassDef
  record names, so none of its overrides is decided (its header lists them, with why): 294 slots
  undecided in 13 classes. Breaking: a CinematicFireStream is no longer a CinematicObject in C++
  (it never was one in the engine's memory).
- Overrides under abstract classes are decided where the binary allows (roadmap 3.3, closing item
  1.5's limit on them). Three abstract classes have their table, recovered from their descendants'
  constructors and destructors: AINodeUsableAbstract, AINodeSmartObject and CinematicEffectBase. For
  the seven whose table no constructor or destructor stores, a slot is decided where the tables
  below them decide it. A class declares an override only where what it holds is proven to differ
  from what its parent holds: 1,071 (it was 1,001). CCharacter now declares its own five (slots 0x9,
  0xA, 0xB, 0x14 and GetVisible at 0x19); NPC keeps Remove and RemoveFromWorld (0x1A, 0x1B), and its
  other former overrides (SetVisible, SetHidden among them) may be CCharacter's, so they are no
  longer declared on NPC. Each header lists the slots no table decides (286 in 12 classes) and why.
  The 30 slots AINodeUsableAbstract introduces are declared once, on it, instead of on each of its
  17 descendants: 514 slots declared (it was 1,022). No slot or member moves, and every call that
  compiled still does.
- Each class declares again every slot its own table overrides (1,001), with `override`, so a
  declaration cannot add a slot; slot 0 is each class's destructor, protected. Breaking: `Unk_000`
  is gone, and `delete` on an engine object no longer compiles.
- The 56 named virtuals carry the signatures their Lua bindings prove: 13 whole (unmarked), 41
  with proven parameters and a return type no binding uses (declared `void`, marked by the new
  `SOW_UNPROVEN_RESULT`), 2 with an unproven parameter (still `SOW_UNPROVEN_SIGNATURE`). Breaking:
  a call must now pass the parameters (`SetVisible(true)`).
- Every `Unk_` virtual is marked `SOW_UNKNOWN_SLOT`, so calling one warns (C4996), as calling a
  named virtual with an unproven signature already did. No slot or member moves. Code that calls
  an `Unk_` slot with warnings as errors stops compiling until it checks the call and suppresses
  C4996 there.

Checks and tooling:

- Running the generator needs Python 3.14 or newer (it was 3.10), with the packages at the
  versions `requirements.txt` pins: the generated files must come out byte for byte the same on
  every machine. CI runs on Python 3.14 alone. Using the headers needs no Python.
- A compiled call to each of the 56 named virtuals must read the engine's table entry for its slot
  (before: 4 slots probed, 1 of them named). A pinned test records how MSVC orders overloaded
  virtuals, which is why a name may not repeat along an inheritance line. Two new mutants.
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
- `data/<build>/lua_helpers.json` (roadmap item 1.2, in progress): what the Lua helpers the handlers
  call do, read from their code. The engine's own type-name table gives the tags; 41 of the 50
  helpers that 5 or more handlers call are classified (4 fetch, 35 cast, 1 push, 1 stack), with
  the C type and register of each fetched value. Steam and GOG agree on every handler's calls.
  Five new mutants: 21 in all.
- The binding and vtable readers read `bnd`-prefixed branches and returns (MSVC's
  `__security_check_cookie` and `__chkstk`) as branches and returns. A full scan of both builds
  changed no generated file. One new mutant: 22 in all.
- Two more Lua helpers classified (43 of 50): shared method bodies, which fetch their own
  arguments through the classified fetchers. One new mutant: 23 in all.
- Stack effects across calls (`sdkgen/luastack.py`): raisers read from the code, Lua C API entry
  points recognized, and the net top move of a function over its calls. A new control: each of the
  931 handlers whose effect is determined moves the top by its declared results minus its
  arguments (0 off). With it, the struct fetch and one raiser are classified: 45 of 50. Lua helper
  entries gain `slots` (the effect across calls); the stack kind's own count is now `own_slots`.
  Eight new mutants: 31 in all.
- Correction to the stack-effect premise. It said the VM calls inside a Lua C API entry are
  balanced; `lua_getfield` disproves that (its own call pushes the key). It now covers only the VM's
  table access (a frame buffer in rcx, the Lua state in rdx); every other call is followed. No
  helper's kind changed. The string fetcher's `slots`, which rested on the broad premise, is now
  null (not determined), and the handler control checks 896 handlers, 0 off. Three mutants replace
  one: 33 in all.
- Stack effects across the Lua internals: the stack guard (a guard frame fixes the count at
  `results - args` between its constructor and destructor), tail calls through stored function
  pointers, and a search 14 calls deep. A second premise, named as such: the GC hook leaves the
  stack alone (the game's own state sets none). With them all 50 frequent helpers are
  classified: the two object pushes, two other pushes and `lua_pushfstring`'s shape push one slot
  (kind push, through calls). The handler control checks 1,538 handlers (0 off) and does not
  apply the handler's own guard.
- `docs/lua-internals.md`: the engine's Lua taken apart (the state, the collector, strings and
  their hash, the guard, calls and errors), with both builds' addresses.
  `tests/test_lua_internals.py` holds it to both exes: it derives every function again, checks
  every offset in the code that uses it, and runs the exe's own string hash on an emulator
  against the document's description. 14 new mutants: 47 in all.
- Correction: `0x1D09138` is the panic report that `luaD_throw` jumps to after the panic function
  at global +0x588; the roadmap called it the panic function.
- Roadmap item 1.2 is done: every frequent fetch and push has its Lua type and C value
  (`sdkgen/luaforms.py`). Type predicates run on a small emulator (`sdkgen/emulate.py`); a type
  gate gives the struct fetch's accepted types (nil, table or struct: a record reference); four
  push forms read the object pushes (a full userdata of the named script class, or the class's
  `None`), the record push (a `WBRecordMT` table), the list push (a `WBLinkedList`) and
  `lua_pushfstring`. New fields in `lua_helpers.json`: `tags`, `form` and the form's details. The
  build comparison now holds every field of every helper except its address, its counts and its
  free-text reason. 12 new mutants: 59 in all.
- Roadmap priorities from community feedback: virtual-function names and arguments first, then
  member types. New item 1.6 (more virtual-function names); member types move ahead of the
  address library.
- Roadmap item 1.3 is done: `data/<build>/arguments.json` says where every Lua argument of every
  binding goes. All 3,254 arguments of the 1,573 handlers have a status and none is lost. A flow
  names the call parameter it fills (by register, on the stack, or in a frame area passed by
  address), a slot of self's table, the table of another object (an argument's, one in a field,
  or a global's, read through its constructor when every store into the global is understood), a
  field, or the handler's own result. Each of the 56 named slots receives every argument of its
  method. New modules `argflow`, `arguments`, `globalobj` and `flowgraph`; a section in each
  `report.md`; the build comparison holds every binding's arguments (0 of 1,573 differ).
- A store to the null page ends a path: the engine's fatal-error report crashes on purpose, so
  System:ForceAISpawnWithName never returns. The binding reader reads an argument count that
  reaches `r8d` through another register (13 more handlers). The handler control now checks
  1,547 handlers, 0 off (25 not determined, 1 never returns; it was 1,538 and 22). Blocks are read
  whole up to 4,096 instructions (it was 200; the longest is 1,083; no other generated value
  changed). 48 new mutants: 107 in all.
- Roadmap item 1.4 is done: `arguments.json` gains, for every binding, its Lua results
  (`results`: each push with its Lua type and the value it pushes), the calls whose result the
  handler uses (`returns`) and the members it reads and uses (`fields`), each with its width,
  conversions, uses and the C type those uses prove. All 730 results of the 730 handlers that
  return one are read, none lost: the Lua type of 614 on every path (the other 116 are read from a
  Lua table at run time), the value of 611. GetHealth's implementation returns an `int32`, pushed
  as a number. Every named slot whose result a handler uses has a C type (9 bool, 4 object). New
  module `returns`; argflow's value and callee rules move to `argvalues` and `argcallees`; each
  `report.md` gains the results rows; the build comparison holds results, returns and members
  (0 of 1,573 differ).
- Correction to item 1.3: the argument walk kept a volatile register across calls that write it.
  It now drops one where the callee is seen to write it on a path that returns (every one after a
  call through a pointer) and keeps the rest, as whole-program optimization lets callers rely on
  them. The 8 handlers whose stack it could not determine are decided (all 1,572, 0 off); three
  stale flows are gone (a call on self in SetCinematicReference, a parameter in ForceAISpawnerSet,
  a second pass through AdvanceDemoSequence's loop) and MSVC's null select adds three. No
  argument's status changed. The two rules for a call given the Lua state (through self's
  table, to an import inside a callee) met only that stale register; a synthetic test holds them
  now. 69 new mutants: 176 in all.
- Roadmap item 1.5 is done, after Nightswitch's second feedback (the missing overrides). Slot 0's
  shape proves it a destructor on all 431 tables (`sdkgen/destructor.py`; `destructor` in
  `classes.json`). A signature's parameters are the Lua arguments its binding passes; the list is
  complete when nothing else the call site wrote since the last call that changes it can be read
  by an implementation (`live` and `slot_reads` in `arguments.json`, `sdkgen/signatures.py`).
  `data/<build>/derived.md` lists every signature with its reasons. The build comparison holds
  destructors, overrides and signatures (0 differ). 49 new mutants: 225 in all.
- Roadmap item 3.3 is done: `sdkgen/abstract.py` reads every class's constructor and destructor
  chain for the tables stored into the object, and gives a table no class owns to the one
  abstract class whose descendants with a table are exactly the classes that store it, when its
  slot 0 frees exactly that class's size. `sdkgen/inheritance.py` decides what each class holds
  at each slot against its parent (overrides, undecided slots, and floors from the slots an
  abstract class's descendants share). `classes.json` gains the `recovered` table status and
  `abstract_tables` in its stats; each `report.md` lists the recovered tables, counts the table
  entries that differ from the nearest ancestor's (1,560 in 430 classes, before inference) and
  finds slot 0 a destructor on all 434 tables read; `derived.md` lists the recovered tables. The
  build comparison holds every class's overrides, undecided slots and floors (0 of 252 differ).
  Found on the way: the chains of 8 classes store the table of a class that is not their
  ClassDef ancestor, so their C++ line is not their ClassDef line (roadmap 3.9). 21 new mutants:
  246 in all.
- Roadmap 1.4's limits on strings, floats, frame areas and passed values are closed.
  `lua_pushlstring` is recognized by its shape, so a string's text is its value (GameBase:GetName
  pushes `0x1152388`'s name, its first proven `const char*`; ParticleSurface:Cast and Serialize
  push "ParticleSurface"). A direct call's float result computed from one argument carries it in
  `xmm0`, as `rax` already did (Math:Ceiling). A frame area a call is given the address of holds
  what the call left there until the handler stores there itself: `{"kind": "output"}` in
  `arguments.json` (Faction:DEBUG_GetFactionBundleCountX pushes `0x4B3B24`'s `int32`). A
  parameter or result a callee only hands to a call through a pointer is marked `forwarded`.
  Corrections on the way: a call's result that carries an argument counts as a use of that result
  (306 more calls in `returns`: 1,161, 635 with a C type); a call through a global's table names
  its function on every path; the first conversion a use makes says what the value was. 31 new
  mutants: 277 in all.
- Roadmap item 3.9 is done: `sdkgen/hierarchy.py` reads each class's C++ base from the tables its
  constructor's and destructor's chains store (the chains are now read once for both 3.3 and 3.9),
  and `classes.json` records `cpp_base` where it differs from the ClassDef parent and
  `unlisted_bases` where a table no class owns may lie under a class's base. The slot plan, the
  inference of item 3.3, the abstract tables' owner rule and the floors follow the C++ line; a
  slot's implementations are its C++ and ClassDef descendants'. Each report and `derived.md` list
  the bases; the build comparison holds them (0 of 443 differ). 20 new mutants: 297 in all.
- Roadmap 1.4's limits on call results' types and on bools are closed by their methods, and 1.5's
  on return types in part and on the spawn areas' parameter whole. `sdkgen/implreturns.py` reads
  what a function returns from its own code; `sdkgen/callsites.py` reads what every caller in the
  exe does with a function's result, and what a function does with its parameters. A direct
  call's result whose type the handler's uses leave open takes the uses at the function's other
  call sites, then what the function returns: 984 of the 1,161 call results have a C type (was
  635). Each bool result's callee is read: 308 of 400 return only 0 or 1 (`proof` in
  `arguments.json`), and none returns another value; Faction:IsPlayerFollower's byte of a result
  every other caller reads as an 8-byte pointer is no bool. Corrected on the way: a compare asks
  whether a value is zero only as `test r, r` or `cmp r, 0`, and a branch after it reads it
  signed or unsigned (`argvalues.compare_use`), so a byte CPlayerObj:OnNPCReleasedFromCage
  compares with 0xFF is a `uint8`, no bool; a value read through as an address is a `void*` in
  the handler too, and `lea` is no read. `arguments.json` gains `slot_returns`. Both new readers
  keep bounded block caches of their own: a Steam scan holds about 9 GB at its peak. 66 new
  mutants: 363 in all.
- The mutation check's 363 mutants moved to `tools/mutants/`, one module per part of the roadmap,
  in the same order (the runner was near the 1,500-line limit; it is 150 lines now). A new rule's
  mutant goes into its part's module.
- Every implementation of a named slot is read whole (462 of 462; three SetVisible
  implementations were cut off): the parameter-reads walk takes each block with what every path
  into it has written, not one walk per set of written registers. Three handlers' calls of them
  now read a parameter they marked not known (CCharacter:RegenResource, CombatProp:ApplyCombatState
  and SetHiddenIgnoreWorldModel). 1 new mutant: 364 in all.
- A call in a loop over an array names every element (roadmap 1.3's limit): where the loop's
  cursor comes back over a backward jump moved by a constant, the walk takes the loop once more
  with it at every element, "8i" in the owner's path, and that flow covers the first pass's.
  System:AdvanceDemoSequence calls slot 4 of `[[[[*0x26FFA98 + 0xA60] + 0] + 0] + 8i]`. 6 new
  mutants: 370 in all.
- A test holds every mutant's text to occurring exactly once in its file (and its label to being
  its own): a rule's code that moved fails the tests at once, not an hour into the mutation run.
- Roadmap 1.4's last limit on results is closed: the 116 results a cast reads from its class's
  `None` are the userdata the class's registration stores there, on every path (all 730 results
  now have their Lua type). `sdkgen/registry.py` reads the registrations: every reference to the
  text "None" is followed to where it goes (130 become Lua strings; the rest are C++ data, 163 on
  Steam and 165 on GOG, whose `0xF25620` logs it twice more), and each function that makes it a Lua
  string is walked, with a store helper's callers: 125 object classes store a userdata (tag 7) at
  their metatable's `None`, 200 record classes a table or the global `WBNullRecord`; none is left
  unnamed. `arguments.json` gains `registry`, each table read's `table` (which table it read) and
  each typed read's `metatables`; each report counts them. To read this the argument walk follows
  whole Lua slots (`sdkgen/argslots.py`): 16-byte copies, stores over a slot, the registry's and
  the globals table's slots, the table a read or a store reaches, a callee's stack guard (called
  or built inline), a tag it knows, and C strings built in a frame buffer; ParticleSurface's
  inlined registry lookups are read as the VM's table read they copy (a premise, accepted where
  the VM's own access stores at the same place). `sdkgen/luastack.py` gives a function that calls
  itself its least effect (the VM's table internals), follows guards built inline and jumps into a
  part of the same function, takes the VM's table store and a collection step as balanced
  (premises), and lets a call it cannot follow make the top unknown on that path alone: 1,549
  handlers determined (Math:Ceiling and ParticleSurface:Cast join), 0 off. Corrected on the way:
  a store over a slot replaced nothing in the walk's stack (ParticleSurface's Cast and Serialize
  never push the string "ParticleSurface": the registry lookup replaces it); a compare of two
  constants ignored its width (inside `lua_getfield`, -1 against -10000 took the wrong branch);
  paths whose next compare reads a constant that differs between them merged; the top was not
  rebased after a callee's pushes; a loop that compares its counter with a constant bound could
  end the walk inside it (a register that comes back over the loop's edge with another constant
  is now the loop's counter, unknown from there, and the loop is walked once more; a loop's edge is
  a jump back that closes a loop, not one from a branch's tail laid out after the `ret`). A tag the walk knows decides a type check: ParticleSurface:Create
  never reaches its generic-key lookup with the constant key "PrefabName", so `returns` lists 1,160
  call results (983 with a C type). `docs/lua-internals.md` describes the metatables and the new
  premises, with 13 more functions on both builds. 56 new mutants: 426 in all.
- Roadmap 1.3's last limit is closed: every global a binding reads is read by what its stores put
  there (`globals` in `arguments.json`, 19 on each build, held by the build comparison). 8 cache a
  table of the game's database by name, read from the string its key is made from (Quest/Quests,
  Faction/Definition, AI/SpawnAmbient/SpawnScenarioOverrideList and five more); 5 hold an object
  with a table and 3 one with none, singletons whose constructor stores its own `this` among them;
  3 hold a member of another object or what a call left in a frame area, whose type is item
  3.4's. References are confirmed behind MSVC's jump tables (`flowgraph.cases`), from code pointers
  stored in data, from a function packed after another's end, and by a place's own function
  first; a place no decoding reaches whose every reading only reads the global no longer blocks
  (Steam's DRM wrapper). `globalobj` follows the frame (a `this` saved in its home slot; a slot a
  call is handed holds what the call left there). No binding's data changed. 23 new
  mutants: 449 in all.
- Item 3.4 begun: 1,115 of the 1,160 call results handlers use have a C type (983 before). A push is
  a use of what it pushes even where a later pop or guard drops the slot (the 125 Serialize
  handlers push the object slot 13 of `0x26FF058` finds by name, then keep only their argument:
  those results are `BaseClass*`), and a result handed only to a direct call takes the type the
  callee's own uses of that parameter prove (7, all `void*`). Measured for the rest of the item:
  1,513 tables carry RTTI, none of them a ClassDef class's; the ClassDef constructors fill no
  member with an object; the members bindings reach are filled at run time, so their types come
  from their owner classes' methods (the method the roadmap now records). 4 new mutants: 453 in
  all.
- Item 3.4, step 1: the class census (`sdkgen/census.py`), our own class identity where the exe has
  no RTTI. Every table some code stores at `[x + 0]` right after loading its address is a class's:
  Steam has 5,513 (all 434 ClassDef tables, 1,186 with RTTI, 3,893 unnamed), GOG 5,271 (434, 1,105,
  3,732); the builds differ where their code does (Steam's online layer and the functions its DRM
  wrapper moved, GOG's crash and assert managers). Not yet used by the generator's output. 5 new
  mutants: 458 in all.
- Item 3.4, step 2: method ownership (`sdkgen/methods.py`, `members` in `arguments.json`, all
  LEADs). A function is a method of the classes whose tables hold it, whose table it stores at its
  own `this` (constructors and destructors), or whose method calls it with that method's own
  `this`; a member pointer, or an object inside a class's objects, handed to a function is an
  object of the classes that function is a method of, or of the class it builds. The spread
  reaches its fixpoint on both builds (36,648 functions owned on Steam, 35,837 on GOG). 106 member
  pointers of ClassDef classes are handed to owned functions, 51 to one class's (12 a ClassDef
  class: WorldCameraFocusPoint + 0x120 a WorldCamera, CombatProjectile + 0x298 an NPC, MapMarker +
  0x148 a NavMarker, NPC + 0x20B0 a Quest); 290 objects inside them, 153 of one unnamed class, 130
  named by the constructor or destructor called on them. The build comparison holds all 396 alike.
  `globalobj` reads an object inside `this` (`lea r, [this + off]`) when asked; the globals'
  reading is unchanged. `docs/lua-internals.md`: the class registration sets the alias's global to
  the class's name (a string), not to its table, and the paragraph now lists the base's metatable
  and the four metamethods it sets. 19 new mutants: 477 in all.
- Item 3.4, step 3: what the code shows of members directly. A table a method stores at `this +
  off` builds an object of that class in place there (`built_in_place` in `arguments.json`,
  MEASURED): 213 places inside ClassDef classes' objects on each build, 11 with one table, 202
  with two (an inlined base constructor; the order of stores does not say which is the object's
  class). Handlers make no direct call on a member of their self; they call methods of what
  globals hold, which the walk now records (`handed` in each binding's row: the global, the path
  of members, how far inside): 129 calls in 104 handlers on Steam, pooled by object into
  `globals` (LEADs; the global 0x26FFA98's object is named as the table its constructor stores,
  read independently). The globals the bindings read now include those six more: 25 on each
  build. Measured for the rest of the item: the methods of ClassDef classes store into 5,249
  members, 2 of them an object a constructor builds on fresh memory, so member pointers' classes
  come from the calls made on them and from what the calls stored there return. A wrong reading
  in the roadmap is corrected (GetHealth calls `0x17DC5E8` with its self, not with `+0x26A8`).
  `CLAUDE.md` records the census and ownership facts, and the roadmap three traps met on the way.
  8 new mutants: 485 in all.
- Items 3.1 and 3.2: every concrete class has its table, and the tables classes store inside their
  objects are declared.
  - CAnimatedExtra and GameModeChangeTrigger have their tables: their ClassDef records name a
    null-checking thunk (`test rcx, rcx; jne ctor; ret`), which the table reader now follows. All
    433 concrete classes have one on both builds; their headers declare their overrides.
  - A table walk ends at a scalar deleting destructor past slot 0 (each table holds its own in slot
    0 alone): GameModeChangeTrigger read 37 slots on Steam and 35 on GOG, CGridVisualization and
    WorldUIZoneMap 43 on both, the last 8 an 8-byte class's. Breaking: CGridVisualization and
    WorldUIZoneMap no longer declare `Unk_023` to `Unk_02A`, slots they do not have (413 slots
    declared, 429 before).
  - The tables a class's methods store inside its objects are read through the object's own
    address too (an inlined constructor's way): 310 places hold an object built in place, 57 a
    class's second table. Each place is a member `void* m_pTable<offset>` on the class that owns
    those bytes, MEASURED, with its tables as evidence (168 members; `derived.md` lists them).
  - The census follows the shorter tables, and ownership with it: 35,889 functions owned on Steam,
    35,120 on GOG.
  - Measured, in the roadmap: item 1.6's evidence names no slot beyond the 56 (more names come
    confirmed in game, through the facts intake), and item 3.4's step 4 (a member's class is
    MEASURED where an object is built in place or a factory's result is stored; the rest needs a
    type propagation).
  10 new mutants: 495 in all.
- Item 1.6: slot names confirmed in game have an intake. The exe names no slot beyond the 56 its
  Lua bindings prove (measured with the previous entry), so `facts/slots.json` takes a name with
  its status, evidence and who confirmed it. Each is checked on every generation: the class must
  first declare the slot, the name must be new along its inheritance line and no class's name
  there, and a slot a binding names keeps that name; an error stops the build. An IN-GAME
  CONFIRMED name is declared `SOW_CONFIRMED_NAME` (a new marker in `core.hpp`: calling it warns
  until its signature is proven); LEAD and GUESS names are comments beside the `Unk_` declaration.
  CONTRIBUTING.md and a "Name a virtual function" issue form say how to add one. The file starts
  empty. 10 new mutants: 505 in all.
- Item 3.6 begun: accessors through a leaf method. An accessor binding whose one call on self goes
  to a leaf method (no branch, no call, one access to the field: its value or a flag byte's truth
  returned, or the argument stored) names the field it touches: 27 more members, 98 by the accessor
  rule (71 before), alike on both builds; 39 members cite a leaf method. `bindings.json` records each leaf call (`leaf`, in the
  rows that have one). The roadmap records Nightswitch's third feedback, the non-virtual methods
  Lua reaches (720 measured, named and typed by the data already read), as item 1.7, next.
  11 new mutants: 516 in all.
- Item 1.7, step 1: the non-virtual methods Lua reaches are named and typed (Nightswitch's third
  feedback). A handler whose calls on self all go to one function, which receives every Lua
  argument and whose result the method pushes, names it `Class::Member` (`sdkgen/functions.py`,
  `functions` in `arguments.json`): 720 functions on each build, alike in name, signature and
  status; 140 handlers that split their arguments or push another result are listed, refused.
  Each class's header lists its own in a comment, with the Lua method that proves each and its
  Steam and GOG addresses (`GameBase::HasScriptTag(const char* pszScriptTag)` returns bool, at
  `0x50035C` on Steam and `0x21F384` on GOG); they become callable with the address library
  (roadmap 2), since a non-virtual method has no table slot. A signature is complete by item 1.5's
  call-site rule, now read at direct calls on self too: 210 are proven whole, 505 have proven
  parameters and a result nothing uses, 5 pass an int32 Lua argument one byte wide. Nine calls
  also pass a value of the handler's own, typed by the function's own code (NPC::ClearFollow
  takes a bool, passed false). Every address starts a `.pdata` function (470) or a leaf no row
  holds (250); one that does not is refused. `derived.md` tallies the statuses and reasons.
- Correction to the parameter reader (`argcallees.param_reads`): a register saved in its home
  slot is read only where the slot is. The fatal-error report `0x819104` is variadic and saves
  rdx, r8 and r9 before it crashes; every function that reports a failure on a cold path seemed
  to read all three. Four slot implementations read fewer registers (no named slot's signature
  changes), and two calls no longer count as passed arguments: an empty variadic log stub
  (`0x1A9FBB4`, FortAssaultMgr:ActivateJobGroup) and ParticleSurface:Cast's `0xF76BC0`, which never
  reads r8. 32 new mutants: 548 in all.
- Item 1.7, step 2: a result the handler leaves unused takes the type the function's other call
  sites in the exe prove (1.4's other side): CClientCinematicModel::AttachCinemaArmor returns a
  bool, by its 9 call sites. For the rest the reason says what the call sites show: none of them
  reads the result of 435 functions on Steam (436 on GOG). A Lua argument the handler discards need
  not reach the function: 726 functions on each build (6 more), 211 proven, 509 with an unproven
  return type, 6 unproven, 134 handlers refused (112 classes' Cast functions, 18 that push a list
  the function fills, 4 others).
- Correction to the call-site reader (`sdkgen/callsites.py`): a call site straight decoding from
  its function's start does not reach is confirmed where control flow does. Straight decoding
  missed sites in cold parts chained to their function, and after junk bytes a jump skips in the
  Steam exe's protected code (a call to Camera::SetEnabled at `0x6F5FB8E`): 39 more call sites of
  the 726 functions on GOG, 47 on Steam. 12 new mutants: 560 in all.
- Item 1.7, step 3: the 18 Lua methods that push a list name the function that fills it. A frame
  area's value in `arguments.json` keeps where it lies (`frame`), which ties a pushed list to the
  call handed its address; that address is a `void*` parameter by the call site's own value
  (NPC::GetFollowers takes the list and its Lua argument: `(void* pArg1, void* pArg2)`). The
  classes' `Cast` handlers are refused with what they are: the colon call's receiver is the
  class table and the object is self. 744 functions on each build, alike: 211 proven, 526 with
  an unproven return type, 7 unproven; 116 handlers refused. 8 new mutants: 568 in all.
- Item 1.7 is closed for the methods, completing Milestone 1; the 488 static script functions,
  measured (each class's `Create` and `Serialize` funnel into slots 14 and 13 of the object the
  global `0x26FF058` holds), move to item 3.10, after the classes globals hold (item 3.4).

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
