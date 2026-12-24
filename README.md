# SoWSDK

[![CI](https://github.com/Xernivev2/SoWSDK/actions/workflows/ci.yml/badge.svg)](https://github.com/Xernivev2/SoWSDK/actions/workflows/ci.yml)

A C++ SDK for Middle-earth: Shadow of War. Headers describe the game's object classes as the
engine lays them out, so a mod writes `npc->m_pCombat->m_fHealth` instead of
`*(float*)(*(char**)(p + 0x26A8) + 0x42C)`.
`sdkgen`, the generator in this repository, builds the headers from the game's executable, and
every named member and virtual function carries the evidence that proves it.

Supported builds: Steam 1.21 and GOG Definitive Edition 1.21, each identified by its SHA-256.

## Status (`main`, 2026-12-24; last release 0.2.0, 2026-12-18)

| Part | State |
| --- | --- |
| Classes: name, parent, exact size, constructor, destructor | 443 (433 concrete, 10 abstract), from the engine's own class table; 435 registered in the engine's class list, 8 never (nothing in the exe refers to their records: debug visualizations and two streaming classes) |
| Virtual tables: address and slot count | all 433 concrete classes; 3 of the 10 abstract classes, their tables recovered from their descendants' constructors and destructors; a proven lower bound for 6 of the other 7 |
| Lua script methods decoded | 1,574 handlers in 142 script classes |
| Lua helpers classified | all 50 that 5 or more handlers call: what each fetches or pushes and how far it moves the Lua stack, with the Lua type and the C value (type and register) of every fetch and push |
| Lua arguments traced | all 3,258 arguments of the 1,574 handlers, to the call parameter, slot, field or result each reaches; none lost |
| Lua results traced | all 730 results of the 730 handlers that return one, with their Lua type on every path (where a cast refuses its object, the class's `None`: the userdata its registration stores) and the value each pushes (known on every path for 614: a call's result, what a call left in a frame area it was given, a member, an argument, a constant); the C type of each call result and member a handler uses, where its uses (a push the handler later drops among them), the function's other call sites in the exe, what the function itself returns or what a callee it is handed to does with it prove one (1,124 of 1,177 calls, 25 of 40 members) |
| Virtual functions named | 64: 56 by the Lua method that calls exactly that slot, and 8 holding the very function one of those holds at that slot (BaseLayerClass's and BrushBase's SetVisible, GetVisible, Remove and RemoveFromWorld, BaseClass's); each receives every argument of its method; names confirmed in game come in through `facts/slots.json`, checked against the tables |
| Virtual signatures | the 64 named slots: 51 proven whole (33 of their returns `void` because an implementation returns nothing and none a value), 13 with proven parameters (return type unproven), none unproven; every slot a class is proven to override declared with `override` (1,068; the 326 slots no table decides, under abstract classes whose table no constructor or destructor stores or one C++ base no ClassDef record names, listed in each header), and slot 0 as the destructor of every class (proven on all 436 tables read) |
| Unnamed virtual functions' signatures (item 3.11) | of the 327 unnamed slots, 117 with the parameters and the return type the game's code proves, 116 more with the parameters (declared `void`), 94 open, what is known of each in a comment; from what each of the 2,001 table functions reads and returns and what 1,213 calls through the tables of objects of a known class pass and use, alike on both builds; held blind to the 64 named slots, no type or parameter it proves is wrong and 3 of 52 lists are short (a parameter no implementation reads leaves no trace) |
| Members named | 293: 143 by accessor methods (Get/Set/Is/Has, an Is-predicate and its setter naming one subject; 88 the field that is the accessor's only effect on self, 32 of them through a leaf method that touches the field and nothing else; 20 the field their setter's method stores its argument in; 7 the one field their setter's method writes, of a value made from its argument; 6 the field a virtual accessor's implementations return or store; 4 the field their method's returned value is read from; 4 from what a setter's handler stores: three floats in a row, constants a family of setters shares, an argument beside cleared flags; 14 by two of these), 145 by the property their class's reader fills them with (`Get(record, Hash("LookAtLocked"), default)` stored there on every path, the name a literal in the exe; 174 fields in all, the 29 an accessor also names keeping its name with the property's proof; 4 are quoted by the game's own messages, `m_bCanSpawnWithoutTrait == false`, and have the source's name), 4 hand-named with checked proofs, 1 seen to work in the game (`BaseClass::m_fScale`); 196 table pointers, each the first qword of an object built in place or a class's second table (the table its methods store there); and 33 fields of what 7 members point to, in views nested in their classes (CCharacter's `m_pCombat`: health, its maximum and its fraction, the dead flag, the XP level), with 6 pointers no one has named yet (`NPC::m_pUnk2CE8` among them); and 32 members their class's constructor fills through their address (NPC's 14 components among them), the 30 no other rule declares declared `m_pUnk<offset>` pointers that say what the constructor stores there: its size, whether it has a table, the function that builds it on each build |
| Fields declared by offset (item 3.13) | 4,224 more in 215 classes, typed by what the classes' own functions, and all they hand the object to, do with them on both builds (memory reached through it: `m_pUnk02D0`; used by a float instruction: `m_fUnk02C4`), each with the instruction that shows it; 2,119 of the 7,092 fields so proven have a proven width and no proven kind (`m_Unk02B8`) |
| What the pointers point to (item 3.14) | 43 pointers declared as pointers to their class, and 116 references (`CCharacter* m_pMount`, `Quest*`, `BaseClass*`), the class shown by a method of it called on the object, by a function that uses that class's own part, or by a class check; 7,653 fields of the objects behind 1,079 more pointers and references, in 566 views, 55 of them named by several members (`CCharacterCombatView`, by 66); 118 kinds of object have their exact length, by the code that builds them |
| References to objects that may go (item 3.18, steps 1, 4 and 6) | 305 in 107 classes and 359 in 88 kinds of object their pointers lead to, each a `Reference<T>` in place of the table, links and pointers it was read as: a mod uses it as the pointer it holds, which the game clears when the object goes; 300 lead to one of 24 classes or to an object the game saves (`CombatProp::m_refUnk04B8`, a `Reference<QuestTrigger>`), 192 to a view of what the game does with it, and 169 to an object nothing is known of; the 11 whose pointer has a name (`m_pCombat`) keep it, a pointer as before |
| Arrays in place (item 3.18, step 2) | 47 in 32 classes and 43 in the views of what their pointers lead to, each as long as the game's code has it: `CCharacter::m_aUnk1B40` is 8 elements of a struct of its own (`Unk1B40Entry`), and what the code does with any of them is said of each; `LightController::m_aUnk0120` holds a reference to each of its 4 lights |
| Lists that grow (item 3.18, steps 3 and 7) | 236 in 80 classes and 237 in what their pointers lead to, each a `DynArray<T>` in place of the four fields it was read as, found by running the functions that add to one and free it, and by the code that frees one where it lies: a mod walks one with a `for` (`CCharacter::m_aUnk27E0`, a `DynArray<Reference<CCharacter>>`); 110 hold references, 40 pointers to records, 43 a struct with what the code does with its elements, and of the other 280 the size of an element is known, but for one; 74 more in the objects the game saves |
| Fields named by the database (item 3.15, step 2) | 110 members of the classes and 140 fields of the views and of the elements of arrays and lists, each filled by one setting of the game's database and by nothing else but constants on both builds, with the setting's own name and type (`CombatProjectile::m_fMaxTurnSpeed`, `m_pRangedWeaponData`; `CCharacter::m_ePlaybackMethod`, an `ERagdollSequencePlaybackMethod`); 210 more say which setting fills them and keep their offset's name, for it fills another field of the object too |
| The game's database (item 3.15, steps 1 and 2) | the 3,137 types of record the exe declares (`HUDWidget`, `BossInfo`, `QuestAlert`), with their 25,061 settings: the name, the type, the default, and for 11,325 of them the type of record they lead to, in `data/<build>/schemas.json`; and the game's 400 enums with their 3,793 values (`EActions::Jump`), in `include/sow/enums.hpp`; read by running the exe's static initializers on an emulator; and beside each setting the functions that return it, 10,603 on each build for 10,602 of the settings, found by running each on records made up |
| The game's records as C++ (item 3.15, steps 3 and 4) | a struct for each of the 3,137 types in `include/sow/db/`, with a `Get` and a `Set` for every setting by its own name, 41,029 functions in all: a mod finds a loaded record by its name and type and reads or changes it (`sow::db::Find<sow::db::Inventory_RangedWeaponData>(name)`, then `SetMaxTurnSpeed(180.0f)`); held to the game's own code by running its getters and these structs on the same made-up records; 450 of the types are not in the game's own database but in those of the engine's animation blending, effects and tools, which the headers do not reach yet: finding a record of one does not compile; NOT RUN in the game |
| The objects the game saves (item 3.16) | 26, the Nemesis System's captains, factions and events among them, with 228 values by the names the game's own save code gives them (`FactionMember`: `m_szName`, `m_nXPLevel`, `m_pTribe`, `m_pRole`, `m_nPlayerKills`, and 25 flags: `HasFlag(EFactionMemberFlags::IsDead)`), in `include/sow/saved.hpp`; `sow::saved::GetFactionMgr()` leads to every captain, `GetQuestMgr()`, `GetInventory()` and `GetGameDataVars()` to the rest; `GetFactionMember(npc)` finds the captain a character is and `GetBoss(member)` whom it serves, by the key the game's own lookup takes (that function was run on made-up factions); beside them, what the code that works on the objects shows: 72 more lists with what their elements hold (`FactionMember::m_aUnk0198`, a captain's traits; 74 of all their lists are the engine's list that grows, a `DynArray<T>`), 31 references and lists of references that say what they lead to for all but 2 (`Reference<Quest>`), 7 arrays in place, 15 places in linked lists, the sizes of 10 objects, and 312 single fields called by their offsets; a pointer to a record has the record's type where the code shows it; 7 fields named by what the game reports to its makers' server (`m_szGUID`, `m_nCreatedAt`), and for 16 more such names (`is_spy`, `rarity`) the function that answers them, in comments with both addresses; a text has the length the game's own copying code gives it, or the comment says that it is not known (item 3.17); 11 pointers of the engine's classes lead to one and say so (`CCharacter::m_pInventory`, a `saved::Inventory*`); 103 of the values and 24 of the flags are saved by one function and loaded by another, each at the same place; the captains RUN in the game on Steam, the rest BUILT |
| What class an object is (item 4.2) | `sow::Cast<sow::NPC>(object)`, by the object's class record and its parents, as the game's own casts ask; for the 7 classes whose C++ base is not their record's parent, by that base. All 374 classes of BaseClass's line asked of an object of each of the 443, in a program whose records are laid out as the exe's: every answer is the headers' own line of bases |
| Example mods (items 3.22, 4.2) | [examples/first_mod](examples/first_mod/README.md): a DLL that reads the build, the database, the player's position and health and the captains, and throws the player into the air if asked to; [examples/lua_mod](examples/lua_mod/README.md): a DLL that runs a text file in the game's own Lua, and again each time it is saved; both built by CMake and run by the tests in programs that stand in for each build of the game; NOT RUN in the game yet, but most of what the first uses was ([docs/in-game.md](docs/in-game.md)) |
| The game's own Lua (item 3.22) | the 130 script classes, 17 libraries, 1,604 functions and 200 tables of records the game registers, each described for an editor in [lua/](lua/README.md); `sow/lua.hpp` runs a text in the game's Lua, calls a script function by its name and gives scripts functions of a mod's; checked against the GOG exe's own Lua code, run outside the game; NOT RUN in the game |
| Run in the game | on Steam 1.21: finding the build, the player and what an object is, its position, size and health, all captains, `TeleportToPoint` and `SetVisible` ([docs/in-game.md](docs/in-game.md)); on GOG nothing yet |
| Pointers to records (items 3.15, 3.21) | 528 members of the classes and views declared as pointers to the struct of the record they lead to (`CombatProjectile::m_pRangedWeaponData`, a `db::Inventory_RangedWeaponData*`), 486 of them to 209 types and 42 to a `db::Record` of a type not known, and 40 lists of such pointers, `BaseClass::m_pUnk0050`, the record every object is made from, among them |
| Functions that take a record (item 3.21) | 271 parameters and results of 252 functions, 246 of them of a known type, by the getters the function hands it to and by the category of the database a script's record is looked up in: `CCharacter::ApplyBuff(db::Combat_Buff* pBuff)`, its comment naming the category; the records of 841 of the 1,260 categories are of a known type |
| Non-virtual methods named (item 1.7) | 744, each the one function a Lua method's handler calls on self with every Lua argument it uses, or hands the list it pushes: 211 signatures proven whole, 526 with proven parameters (return type unproven: nothing uses the result, and at 452 none of the function's call sites in the exe reads it), 7 unproven (5 a Lua integer passed one byte wide); each class's header declares its 737 as members that call the running build's address (item 2.4) and lists the 7 unproven, with the proving Lua method and the Steam and GOG addresses |
| The engine's interfaces (items 3.19, 3.20) | the 22 objects the game reaches its engine through (its physics, animation and input among them) and 26 kinds of object their functions make, each with its exact size and tables, in `include/sow/engine/`: `sow::engine::Engine::Get()` leads to the rest, and 1,107 of their 1,328 functions are declared with every parameter proven, 287 of those with the return type too; the exe's own texts name four of the classes and 24 functions, 16 of them `CMaterialOverrideHandle`'s, which changes how one object is drawn (`SetParamFloat`, `SetParamVector4`, `SetParamTexture`), the others are named by their place; 27 members of the classes hold one (`CCharacter::m_pUnk29A8`, an `engine::CMaterialOverrideHandle*`); NOT RUN in the game |
| Functions the exe's own texts name (item 3.20) | 161 beside the engine's, each the one function that loads the texts that begin with its name: 66 shown by something else too to be a method of that class, with an address ID (`FactionMgr::EquipFortUpgrade`, `CUIPauseMenuBaseLayer::OnActivate`; 61 are of the libraries built into the exe), four of them declared as members of `saved::FactionMgr`, and 95 LEADs, listed in `data/<build>/derived.md` with both addresses and what is proven of the parameters |
| Free functions named (item 3.10, step 1) | 23, each the one engine function a static Lua function's handler calls with every Lua argument, its other calls only keeping the Lua stack (`System::GetPlayer`, `Math::GetRandomInt`): 7 signatures proven whole, 8 with proven parameters (return type unproven), 8 unproven; the 15 not unproven declared in `include/sow/script/<Class>.hpp` as calls through the running build's address; 47 more static functions call theirs on an object a global leads to (item 3.23 is to name them) and 8 are shaped as methods, named once item 3.4 names their classes |
| Classes outside the engine's class table (item 3.12) | 73 the exe's own texts name (`CUIHUDCombat`, `CUIPauseMenuBaseLayer`, `CUIQuestCompleteLayer`), each with its exact size, table, slot count and constructor and no member yet, and 4 singletons (`CAvianMgr`, `CSpiderMgr`, `CClutterMgr`, `CNativeLifeMgr`) with the global that holds each, in `include/sow/named_classes.hpp` |
| Address IDs (item 2.1) | 2,753 on each build in `data/<build>/addresses.json`, each a name (`ClassDef:NPC`, `Ctor:NPC`, `Dtor:NPC`, `VTable:NPC`, `NPC::GetFollowers`, `System::GetPlayer`, `Global:CAvianMgr`, `Global:GameDatabase`, `Global:Engine`, `Saved:FactionMgr`, `Lua:Load`), never an address; every one paired across the builds and held to its exe (a function's start, a table's first entry, a record's name) |
| Class identity and member classes (item 3.4, in progress) | 5,513 class tables the code stores on Steam, 5,271 on GOG, all 436 engine classes' among them; which classes each of about 36,000 functions is a method of; 625 objects built in place inside engine classes' objects and 62 second tables (the tables their methods store there); as leads, 53 member pointers and 163 objects inside with one candidate class, and the objects along globals' paths handlers call methods on |
| Steam and GOG agree | 443 / 443 classes and C++ bases, 436 / 436 slot counts, 1,574 / 1,574 methods, 436 / 436 tables' destructors and entries, 255 / 255 classes' overrides, undecided slots and floors, 64 / 64 named and 327 / 327 unnamed slots' signatures, 744 / 744 non-virtual methods' and 23 / 23 free functions' names and signatures, 26 / 26 saved objects with 228 / 228 named values, 17 / 17 places and 16 / 16 answers the game's reports name, 4 / 4 texts' lengths, 2,753 / 2,753 address IDs, 48 / 48 objects of the engine's and their 1,383 / 1,383 functions, 161 / 161 functions the texts name, 73 / 73 classes and 4 / 4 singletons the texts name, 174 / 174 fields named by properties, 7,092 / 7,092 fields' widths, kinds and signs, 1,309 / 1,309 kinds of object the pointers lead to, with 11,729 fields alike, 118 / 118 objects' exact lengths, 664 / 664 references and which are of one type, 106 / 106 arrays in place, 498 / 498 lists that grow, which are of one type and how long their elements are, 3,137 / 3,137 types of record and 400 / 400 enums of the database, 525 / 525 pointers to records, every member's and object's candidate classes |

Everything else is padding: bytes no function of the class is seen to use alone, with every offset
that a script method touches listed beside it as a lead for the next name.

## How it works

`sdkgen` reads the exe from disk. It never attaches to the running game and never writes inside a
game install.

1. **Class table.** The engine keeps a LithTech `ClassDef` record per object class: name, parent,
   constructor, destructor and exact instance size. Abstract classes (CCharacter, the base of the
   player and every NPC, among them) have no constructor and are found through their children.
2. **Virtual tables.** Each constructor stores its class's table at `[this+0]`; the table's length
   is read up to the next table the code refers to. An abstract class's table, where the compiler
   kept it, is the one table that all of its descendants' constructors and destructors store and
   no other class's do, and its slot 0 frees exactly that class's size. Where none of them stores
   a table for an abstract class, its descendants' tables decide what it holds wherever they agree.
   A class's C++ base is the one its constructor builds: seven classes are built on another than
   their ClassDef parent (SkyCamera on GameBase, though its ClassDef parent is BaseClass), and
   their headers derive from it.
3. **Lua bindings.** Every script method is a small handler that checks its argument count, fetches
   `self` through a per-class cast and calls the engine. The cast's type test names a `ClassDef`
   record, which proves `self`'s class. What the method then does to `self` (fields read or
   written, slots called) is evidence about that class.
4. **Naming.** A method whose only effect on `self` is one virtual call names that slot
   (GameBase:SetVisible calls slot 0x18). A Get/Set/Is method whose only effect is one field names
   that field (GetRevengeCameraEnabled reads only CCharacter+0x24FE). Ambiguity names nothing.
5. **Types.** A value's C type is what its uses prove: converted as a signed integer, tested as a
   truth value one byte wide, read through as an address. They are read where the handler calls,
   at the function's other call sites in the exe, and in the function's own code: GetVisible is a
   `bool` because its callers test one byte and each of its four implementations returns only 0
   or 1; SetDepthOfFieldToDefaults returns `void` because its implementation writes no return
   register.
6. **Fields.** Every place a class's own functions read or write through `this` is a field of it, at the
   width they use and of the kind their instructions prove. Both builds must use it, and together
   decide it.
7. **Headers.** One header per class, `static_assert` on every size and member offset, compiled
   with MSVC on every generation.

## Using the headers

Add `include/` to the include path:

```cpp
#include "sow/sow.hpp"

// Once, at start-up, in the game's process: the module base GetModuleHandleW(nullptr) returns.
bool StartSdk(const void* gameModule) {
    return sow::Init(gameModule);            // false on an unknown build: every address stays null
}

float HealthOfVisibleBoss(sow::BaseClass* engineObject) {
    auto* npc = sow::Cast<sow::NPC>(engineObject);
    if (npc == nullptr) {
        return 0.0f;                         // an object of another class
    }
    auto* combat = npc->m_pCombat;           // CCharacter +0x26A8: health, death, buffs
    bool visible = npc->GetVisible();        // slot 0x19, CCharacter's: signature proven, no warning
    bool boss = npc->HasScriptTag("Boss");   // GameBase's, non-virtual: called by its address
    return combat && visible && boss ? combat->m_fHealth : 0.0f;   // +0x42C of what it points to
}

float PositionX(const sow::NPC* npc) {
    return npc->m_vPos.x;                    // BaseClass +0xAC, world position
}

sow::BaseClass* ThePlayer() {
    return sow::script::System::GetPlayer(); // what Lua's System:GetPlayer() returns
}
```

- [examples/first_mod](examples/first_mod/README.md) is a whole mod to start from: a DLL that says which build it runs in,
  what the database holds and where the player is, and throws the player into the air if asked to.
- [examples/lua_mod](examples/lua_mod/README.md) needs no C++ at all: it runs a Lua file of yours in the game's own Lua, with everything
  the game's scripts can call ([lua/](lua/README.md)). From C++ the same is in `sow/lua.hpp`, which `sow/sow.hpp` does not include:

  ```cpp
  #include "sow/sow.hpp"
  #include "sow/lua.hpp"

  void HidePlayer() {                                              // on the game's own thread: examples/common/game_thread.hpp
      if (sow::lua::State* L = sow::lua::Get()) {                  // null before the game has made its Lua
          char error[256];
          if (!sow::lua::Run(L, "System:GetPlayer():SetVisible(false)", "my_mod", error, sizeof(error))) {
              // error says which line, and why
          }
      }
  }
  ```

- Classes cannot be constructed or copied: they mirror engine objects.
- `sow::Cast<sow::NPC>(object)` is the object as an `NPC*`, or null where it is none: it asks what the game's own casts
  ask, the object's class record and its parents (`sow/cast.hpp`; `sow::IsA<T>`, `sow::ClassName`). A `static_cast` asks nothing.
- A pointer to an object of a declared class has that class's type (`CCharacter* m_pMount`). One to an object of
  a class no header declares yet points to a view of it (`CCharacter::CombatView`): the fields the game's code
  uses, at their offsets, and nothing else, so it has no size and is used through the pointer only. A view
  several members share is declared once, in `include/sow/views/`; one that derives from a class
  (`WorldMapUnk05F8View : BaseClass`) is an object of a class below it. A pointer no one has named yet is
  `m_pUnk` and its offset.
- The game refers to an object that may go through a `Reference<T>` (`m_refUnk04B8`), and clears it when the object goes. Use it
  as the pointer it holds (`if (prop->m_refUnk04B8)`; `auto* trigger = prop->m_refUnk04B8.get();`), ask it each time instead of keeping
  what it leads to, and never copy or write one. The same holds of a named pointer behind a `ReferenceLink`, like `m_pCombat`.
- A list the game grows is a `DynArray<T>`: `for (auto& objective : quest->m_aUnk0190)` goes over the objectives a quest has, each with its
  record (`objective.m_pObjective`) and the progress it is complete at (`objective.m_nCompleteProgress`); `size()`, `empty()` and `[i]` are
  there too. Read one, and change an element in place, but never add, remove or copy: the memory is the game's. Where nothing shows what
  its elements hold, `T` has their size (`uint64`, `Bytes<0x28>`).
- A field no one has named has its offset for a name and its kind for a prefix: `m_pUnk02D0`,
  `m_fUnk02C4`, `m_bUnk0404`, `m_nUnk0014`. `m_Unk02B8` has a proven width and no proven kind: its
  `uint64` may be a pointer or a handle. Such a name goes when the field gets its own.
- `Unk_0A3()` is virtual slot 0xA3, whose name is unknown. Marked `SOW_UNNAMED_SLOT`, it has the
  parameters and the return type the game's code proves (`bool Unk_071(uint32 nArg1)`) and can be
  called so; `SOW_UNNAMED_RESULT`: the parameters, with the return type not proven and declared
  `void`; `SOW_UNKNOWN_SLOT`: it only holds every later slot in place and is not to be called.
  Calling any of them produces warning C4996.
- A named virtual carries the signature its Lua binding proves. `bool GetVisible()` is proven whole
  and calls cleanly. `SetVisible(bool bVisible)` has proven parameters, but no binding uses its
  result, so it is declared `void` and marked `SOW_UNPROVEN_RESULT`: a call warns (C4996), and is
  safe when the result is not needed. A signature with an unproven parameter would keep
  `SOW_UNPROVEN_SIGNATURE` (none does now); `data/<build>/derived.md` gives what proves each
  signature, and why a return type is not proven.
- The address library (roadmap 2): `sow::Init(module)` is called once, before other threads call
  into the engine, with the game's module base. It reads the running exe's PE header, knows the
  build (Steam or GOG 1.21) by its timestamp and image size, and fills one table with module base
  + RVA for every ID; on an unknown build it returns false and every address stays null.
  `sow::Address(sow::ids::GameBase::HasScriptTag)` is then one memory read. `sow/ids.hpp` has
  every ID (`ClassDef::NPC`, `Ctor::NPC`, `Dtor::NPC`, `VTable::NPC`, and each method).
- Each class declares the non-virtual methods Lua reaches (roadmap 1.7) as members that call the
  running build's address of each: 737 of 744, the other 7 (signature unproven) listed in a
  comment. One whose return type is unproven is declared `void` and marked, as a virtual's is.
  A call checks its address first: before a successful `sow::Init`, or on a build the SDK does not
  know, it calls `sow::OnUnavailable(id)` (a mod may set it, to log the ID or throw) and then stops
  the process; it never jumps to address 0. A method is declared only where every known build has
  its address. `System::GetPlayer` was called so in the running game on Steam ([docs/in-game.md](docs/in-game.md)).
- Static Lua functions (roadmap 3.10): where a static script function's handler calls one engine
  function with every Lua argument and makes no other call but to keep the Lua stack, that function
  is declared in `sow/script/<Class>.hpp`, in `sow::script::<Class>` (`System::GetPlayer`,
  `Math::GetRandomInt`), as a call through the running build's address of it, checked as a
  method's call is; one whose signature is unproven is listed in a comment. A static function
  that calls its function on an object a global leads to calls a method of that object's class:
  item 3.23 is to name those.
- The game's enums are `enum class`es of 32 bits with the game's own names and values (`sow::EActions::Jump`).
  A name C++ or a Windows header takes has an underscore after it, one that begins with a digit one before.
  A member that an enum's setting of the database fills has the enum's type where it holds all 32 bits.
- The objects the game saves (roadmap 3.16) are in `sow/saved.hpp`, by the names its save code gives them:

  ```cpp
  #include "sow/sow.hpp"

  // How many living captains are of this level or above.
  int CaptainsFrom(unsigned level) {
      int count = 0;
      if (sow::saved::FactionMgr* mgr = sow::saved::GetFactionMgr()) {        // null before a game is loaded
          for (auto& pool : mgr->m_aFactionPool) {
              for (sow::saved::FactionMember* captain : pool.m_FactionPool.m_aFactionMember) {
                  if (captain && captain->m_nXPLevel >= level && !captain->HasFlag(sow::EFactionMemberFlags::IsDead)) {
                      ++count;                                                // ->m_szName, ->m_pTribe, ->m_pRole
                  }
              }
          }
      }
      return count;
  }
  ```

  `sow::saved::GetFactionMember(npc)` gives what the game remembers of a character you meet (null for one it does not),
  `GetBoss(member)` the captain it serves. A list the save code does not name is called by its offset, its elements typed by
  what the game does with them: `for (db::Faction_Trait* trait : captain->m_aUnk0198)` walks a captain's traits,
  `for (auto& key : captain->m_aUnk02E8)` those that guard one, each found by `GetFactionMember(key)`. The classes' own pointers lead there too: `npc->m_pInventory` is a
  `saved::Inventory*`, `quest->m_refUnk01F0` leads to the `saved::SimEvent` it was made for. Reach an object by pointer and never copy it: but for
  the ten whose size the game's own `delete` says, the structs end at the last field that is known, not where the object does.
- The game's database (roadmap 3.15) is in `sow/db/`, a header for each group of types, which `sow/sow.hpp` does not
  include: a mod includes the ones it uses. After `sow::Init`, once the game has loaded its data:

  ```cpp
  #include "sow/sow.hpp"
  #include "sow/db/Inventory.hpp"

  void FasterProjectiles(sow::CombatProjectile* projectile) {
      if (auto* data = projectile->m_pRangedWeaponData) {             // null where it has none
          data->SetMaxTurnSpeed(data->GetMaxTurnSpeed() * 2.0f);      // every projectile made from this record
      }
      sow::db::ForEach<sow::db::Inventory_RangedWeaponData>([](auto& each) { each.SetMaxTurnSpeed(180.0f); });
  }
  ```

  The functions that take a record say which type, and the comment beside each names the category the game finds one in (roadmap 3.21):

  ```cpp
  #include "sow/sow.hpp"
  #include "sow/db/Combat.hpp"

  void GiveBuff(sow::CCharacter* who, const char* name) {
      sow::db::Combat_Buff* buff = sow::db::Find<sow::db::Combat_Buff>(name);  // null where no buff has that name
      if (buff && !who->HasBuff(buff)) {
  #pragma warning(suppress : 4996)                                             // what it returns is not proven
          who->ApplyBuff(buff);
      }
  }
  ```

  A `Set` changes the loaded record, never the game's files. Where the record has no such setting it returns false, and a
  `Get` the setting's default, as the game's own getters do. A text, a vector or a curve that is set is copied, and the copy
  never freed, so set one when it changes and not each frame. `db::Record::As<T>()` asks a record's type.
- The engine's interfaces (roadmap 3.19) are in `sow/engine/`, which `sow/sow.hpp` includes.
  `sow::engine::Engine::Get()` gives the engine after `sow::Init`, null until the game has made it, and its members lead to the parts
  (`Engine::Get()->m_pIEngineInput`). Most functions have no name yet: each says in a comment its address on both builds and what is not proven of it.
- Each class declares again the slots it is proven to override (with `override`, so a declaration
  can never add a slot), and lists in a comment the slots no table decides. Slot 0 is the
  destructor. It is protected: the engine makes and destroys its objects, so `delete` on one does
  not compile.
- Base types use LithTech's names: `uint8` ... `uint64`, `LTVector`, `LTRotation`. Members use its
  prefixes: `m_p` pointer, `m_f` float, `m_n` integer, `m_b` flag, `m_v` vector, `m_e` enum, `m_sz` text. A `uint64` that
  no method dereferences may be a pointer or a handle; the SDK does not guess.

## Evidence and status

Only **MEASURED** and **IN-GAME CONFIRMED** facts become C++. **LEAD** and **GUESS** are written
as comments. A hand-named member in `facts/members.json` cites the Lua methods that prove it
(`"proof": ["lua:CCharacter.GetHealth"]`). Every generation re-checks each citation against the
exe: the method must take `self` of that class or a subclass and touch the member's bytes. A
virtual function named in game goes in `facts/slots.json`, checked against the class's table and
the names the bindings prove (CONTRIBUTING.md).

## Regenerating

Requirements: Python 3.14 or newer, the packages in `requirements.txt` at the versions it pins
(`pip install -r requirements.txt`), Visual Studio with the C++ tools. Using the headers needs
none of this, only a C++ compiler; regenerating them reads your own copy of the game.

Create `local.json` (git-ignored) with your exe paths:

```json
{ "exe": { "steam-1.21": "C:/.../ShadowOfWar/x64/ShadowOfWar.exe",
           "gog-1.21":   "D:/.../Shadow of War/x64/ShadowOfWar.exe" } }
```

```
python -m sdkgen all              # scan every build, compare them, write headers, compile-check
python -m sdkgen headers          # headers from the committed data/ alone (no game needed)
python -m pytest                  # the tests
python tools/check_skips.py       # the tests, failing unless the skips are the listed ones
python tools/mutation_check.py    # break each rule once; its tests must fail
```

## Quality gates

- **Controls on the decoder.** Every field a method touches must lie inside its `self` class, every
  slot inside its table, and every handler must return the result count it declares. On Steam:
  0 of 1,915 fields, 0 of 107 slots, 0 of 944 result counts out of line. Every handler whose
  stack effect across calls is determined must move the top by its declared results minus its
  arguments: 0 of 1,550 off. The argument walk measures it again from its own model of the stack:
  0 of 1,573 off (every handler that returns decided), and no call receives more Lua arguments
  than its handler has besides `self`.
- **Two builds.** Steam and GOG are decoded independently and must agree on every class and method.
- **The internals document.** `docs/lua-internals.md` is held to both exes: a test derives every
  function it lists again and checks every offset it states in the code that uses it.
- **The compiler.** A wrong size or offset fails the build. A compiled call to each of the 64 named
  virtuals, and to each of the 1,068 overrides through its class, must read the engine's table
  entry for its slot, and must pass each argument where the engine's own call passes it
  (`SetVisible(true)` sets `dl` to 1).
- **Mutation check.** 3,756 deliberate bugs, at least one per rule; the tests must catch all of them. A mutant whose tests all skip counts as not run, never as caught.
- **Continuous integration.** Every push and pull request runs the checks that need no game exe on
  Windows with MSVC, on Python 3.14: the committed headers, `derived.md` and the build
  comparison must be exactly what the generator writes from `data/`, the headers must compile, the
  tests must pass, and the mutation check, shared out between eight jobs, must hold. The 174 tests that read a game exe skip
  there; `tests/exe_tests.txt` names them, and any other skip fails the run.

## Layout

```
sdkgen/        the generator: pe, builds, guard, classdefs, vtables, abstract, hierarchy,
               inheritance, bindings, luahelpers, luastack, luaforms, emulate, argflow, argvalues,
               argcallees, argslots, registry, globalobj, flowgraph, returns, implreturns,
               callsites, census, methods, arguments, derive, destructor, signatures, slotparams,
               slotcalls, slotproof, slotaccess, imports, insns, registers, functions, retpaths,
               storepaths, writepaths, propnames, pointees, fills, fields, pointed, startup, schemas,
               getters, setnames, database, categories, recordtypes, recordparams, diagnostics, registration, addresses, facts,
               objwalk, objclass, inner, savefile, saved, savedwork, savedptrs, picks, telemetry,
               rooms, inplace, arrays, growing, lists, references, births, engine, enginedoc, engineptrs, said,
               scriptapi, gamelua, luadoc, luameta,
               emit_cpp, emit_ids, emit_named, emit_enums, emit_db, emit_cast, emit_saved, emit_engine, emit_lua,
               cppcheck, catalog
facts/         hand-named members and slot names with their proofs (the only hand-edited input)
data/<build>/  classes.json, bindings.json, lua_helpers.json, arguments.json, fields.json, pointers.json,
               schemas.json, database.json, saved.json, savedwork.json, engine.json, lua.json, addresses.json,
               report.md, derived.md (every address is here)
include/sow/   generated headers: core.hpp, sow.hpp, ids.hpp, address.hpp, enums.hpp, named_classes.hpp, cast.hpp, saved.hpp, lua.hpp,
               classes/<Class>.hpp, views/<View>.hpp, script/<Class>.hpp, db/<Group>.hpp,
               engine/<Interface>.hpp
lua/           what the game's Lua has, for your editor (library/, generated), and how to call it
examples/      first_mod: a mod to start from; lua_mod: a mod in Lua; common/: the game's thread
tests/         readers pinned to measured values, plus controls that must fail
tools/         mutation_check.py (its mutants in mutants/, one module per roadmap part), check_skips.py
docs/          lua-internals.md: the engine's Lua taken apart, with both builds' addresses; in-game.md: what has been run in the game;
               milestone-<n>.md: the roadmap's closed items
.github/       the CI workflow
```

## Known gaps

The plan for each is in [ROADMAP.md](ROADMAP.md).

- Signatures: 13 of the 64 named slots lack a proven return type: no binding uses the result, and no
  implementation of theirs is read as returning nothing (roadmap item 3.4 reads the objects their
  calls go through). 94 of the 327 unnamed slots have no signature: an implementation hands its
  registers on to code the reader does not follow (item 3.11, what is left). A signature proven of an
  unnamed slot says how it can be called: a parameter that no implementation reads and no known call
  passes is not seen.
- Non-virtual methods: 744 are named and typed, with stable IDs, 737 declared callable through
  the address library; 526 lack a proven
  return type (nothing uses the result).
- Static script functions: 23 of the 488 name a free function (roadmap 3.10, step 1). 47 call
  theirs on an object a global leads to: item 3.23 is to name them, and to give mods what the 251 `Create` and `Serialize`
  call, slots of one object a global holds. 8 are shaped as methods: they are named once item 3.4 names their objects' classes.
- No constructor or destructor stores a table for 7 abstract classes (inlined into a child's, a
  store that nothing reads before the next one is dropped by the compiler), and one class,
  CinematicMaterialController, is built on a C++ base no ClassDef record names. Below them, 326
  slots in 13 classes are undecided: no table tells whether the class or its base overrides them.
  Each header lists them.
- 2,119 fields have a proven width and no proven kind, and the classes of most objects behind member pointers
  have no name: a view says what is known of them (items 3.4, 3.13 and 3.14).
- The Microsoft Store build is not supported: its exe cannot be read from disk.

## Legal

Not affiliated with or endorsed by Warner Bros. Games or Monolith Productions. Middle-earth:
Shadow of War is a trademark of its owners. This repository contains no game code or assets: it
describes data layouts and addresses, for interoperability. You need your own copy of the game to
run a mod.

## License

MIT. See [LICENSE](LICENSE).
