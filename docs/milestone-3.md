# Milestone 3: coverage, the record of its closed items

Moved here whole from [ROADMAP.md](../ROADMAP.md) on 2026-12-22 (items 3.16 and 3.17 on 2026-12-23, but for what they left), whose other items stay there. Each states its goal, its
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

### 3.13 Every field the classes' own code uses (DONE 2026-12-22)

A member had to have a name before the headers gave it a type, so nearly all of an object was padding. The
functions of a class say more: each access to the object is a place of it, at a width, and what is done with the
value says what kind it is. `data/<build>/fields.json` holds every place with every use and one instruction for
each; the headers declare what both builds prove.

- **Which functions.** Those in the classes' tables, their constructors and destructors, the methods Lua
  names, and every function these hand the object, an address inside it or a value read from it to, in any of the
  four parameter registers, as deep as that goes (24 calls): about 19,000 on each build
  (`sdkgen/objwalk.py`). A function several classes hold runs on an object of the class above them all.
- **Whose field.** The class of that line whose own bytes hold the offset. Code that asks an object for its class
  (a walk up its ClassDef chain, a helper that makes one, a virtual function's constant answer, a guess at its
  table) goes on as that class's (`sdkgen/objclass.py`): what stands under a check no class meets is no one's.
- **What a use proves** (`sdkgen/fields.py`). Memory reached through the value, a call of it, or an address stored
  there: a pointer. A scalar float instruction: a float. A conversion, a sign extension or a signed branch: a signed
  integer. A test's result, or 1 where it is also set to 0 or asked whether it is 0, in a byte that nothing uses
  as a number and no other constant sets: a flag.
  A move of up to 4 bytes proves a width; one of 8 bytes, a wider constant or a 16-byte copy may cover several
  fields, so a place only moved so is a comment, no member. Eight bytes compared, masked or added to may be an address,
  so they are an integer by a signed use alone. Two kinds, or two fields that share a byte, decide nothing.
- **Unions.** What is used as a kind only where a field within 32 bytes of it was compared with a constant other than
  0 (a variant's tag, the capacity that says whether a string's text lies in place) may be a union's part: such a
  use proves nothing (51 places are undecided by it).
- **The builds together.** They are one source compiled twice: one compiler may show a kind the other
  does not, so a field takes the uses of both, and a place that one build does not use is left out.
- **Measured, both builds:** 6,575 fields in 237 classes: 3,301 pointers, 715 floats, 25 doubles, 389 integers, 136
  flags, and 2,009 whose kind is not proven, only their width (`m_Unk<offset>`). 6,075 have no name from
  any other rule and are declared by offset, each with the instruction on each build that shows it.
- **Members retyped by their uses (46).** 44 numbers of 8 bytes are pointers and are named `m_p...` (CCharacter's
  `m_pFaction`, SpecialFX's `m_pTarget`); ScriptTimer's `m_nIntervalMax` and `m_nTickLength` are unsigned.
- **Controls, both builds.** 0 of the 6,575 fields differ in width, kind or sign, and none is decided on one build
  alone. No type of the 486 members already declared at such a place is contradicted. Of some 19,000 functions, 6
  reach outside their class's exact size, which the walk does not use, the same six on both: three of the allocator's read
  the block's header, three ask the object's class in a way not read; they are left out. No move of 4 bytes or fewer
  is wider than its field where other uses prove one. None is cut for its length.
- **Three independent audits** read the code behind the fields of three earlier states, none published. The first found 6
  of 2,893 wrong (77 of 77 drawn at random right), the second 11 of 5,825 (94 of 95 right), the third 1 of 6,580 (129
  of 130 right) and 34 right ones dropped: 8-byte copies of two 4-byte fields, NPC code read as the player's, flags that
  take a 2, a byte's sign, and seven places that hold an address only while a tag or a capacity says so. Each cause
  is a rule with its test now (`test_what_the_second_audit_found`, `test_what_the_third_audit_found`).
- 235 new mutants (1,439 in all).
- **Left:** a float vector copied as 8 and 4 bytes is not told from two fields; the members of strings and variants
  built in place are read as their owner's; the rule for unions costs some 44 fields that are no union's part, until
  those types are told by their shape (item 3.14, step 4); what the pointers lead to (item 3.14).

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
