# Milestone 3: coverage, the record of its closed items

Moved here whole from [ROADMAP.md](../ROADMAP.md) on 2026-12-22, whose other items stay there. Each states its goal, its
method, what it produced and what it measured. The counts are those of the day each was closed: the roadmap's status
table has today's.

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
