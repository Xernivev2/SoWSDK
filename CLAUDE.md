# SoWSDK

An open-source C++ SDK for Middle-earth: Shadow of War (MIT), and `sdkgen`, the generator that
builds it from the game's exe. README.md says what it is; this file says how to work on it.

**Start every session with ROADMAP.md:** work the first item not DONE, follow its working
protocol, and update its status line when it lands.

## Red lines

1. **Static only.** `sdkgen` reads exe files from disk. It never attaches to a running game, never
   writes inside a game install (every output path goes through `sdkgen/guard.py`) and never
   writes game memory.
2. **Separate from SoW:CE.** Never import from the SoW:CE workspace (`AIRE`, the framework,
   `tools/re`) and never copy its data, kb or notes in. SoW:CE's knowledge may point at where to
   look; every fact here is re-derived by `sdkgen` from the exe and carries its own evidence.
3. **No game code or assets in the repository.** Names, offsets and addresses only.
4. **Evidence on every name.** Only MEASURED and IN-GAME CONFIRMED become C++. Hand-named
   members cite `lua:Class.Member` proofs, which the generator re-checks. Status words: MEASURED,
   IN-GAME CONFIRMED, LEAD, GUESS.
5. **Commit or push only when the user asks.** Commits use the user's GitHub no-reply identity,
   never a personal address (the repository will be public).

## Working rules

- A rule counts only once its test has been seen to fail: give each new rule a mutant in
  `tools/mutants/` (the module for its part of the roadmap), which `tools/mutation_check.py`
  runs. Pin readers to measured values in `tests/`.
- The state tables of README.md and ROADMAP.md are held to `data/` by `tests/test_status.py`: a count that moves with a scan fails until both follow.
- A test that reads an exe goes in `tests/exe_tests.txt`: CI has no exe, and any skip that list
  does not name fails it. A mutant whose tests read an exe names it (`needs`).
- Steam and GOG must agree (`python -m sdkgen compare`); a disagreement is a reader bug until
  shown otherwise.
- LithTech style in C++: `uint8` .. `uint64`, `LTVector`, `LTRotation`, `m_` + type prefix.
- American spelling. No emojis anywhere. Files under 1,500 lines.
- Generated files (`include/`, `data/`, `lua/library/`) are never edited by hand: change the generator or
  `facts/members.json` and regenerate.

## Commands

```
python -m sdkgen all            # scan, compare, headers, compile check
python -m sdkgen headers        # headers from data/ alone
python -m pytest                # tests (pytest.ini turns off a broken global hydra plugin)
python tools/check_skips.py     # tests, failing unless the skips are those in tests/exe_tests.txt
python tools/mutation_check.py  # every rule's test must fail on its mutant
```

## Engine facts the generator relies on (measured 2026-12-14)

- `ClassDef` (0x38 bytes): name, parent, flags, constructor, destructor, a create-hook byte (+0x28:
  the creation routine calls slot 0xD where it is 1), size, +0x30 (4 on abstract records, 8 on
  concrete, 16 on one). Abstract records are found through parent links.
- Constructors store their table at `[this+0]`; whole-program optimization lets code keep using
  `rcx` after a call, so the reader drops only `rax` at calls.
- Lua handlers: `r8d` = argument count (self included), `r9d` = result count, the handler returns
  the result count; arguments are popped from the top, so `self` is the LAST cast.
- Lua stack: top at `[L+0x48]`, 16-byte slots (tag dword at +0, `and 0xF` is the type; value at
  +8). The tag numbers come from the engine's type-name table (`luaL_checktype` reports
  `names[t + 1]`), never from Lua 5.1. Numbers are float32.
- Stack effects across calls (`docs/lua-internals.md`, held to both exes by
  `tests/test_lua_internals.py`): MSVC writes `int3` after a call that does not return; Lua C API
  entries compare `edx` with -10000 in their first block; a guard frame fixes the count at
  `results - args` between its constructor and destructor; `__security_check_cookie` does not move
  the top. PREMISES, each named in `sdkgen/luastack.py`: inside an API entry, the VM's table
  access (a frame buffer in `rcx`, the Lua state in `rdx`) and its table store (the Lua state in
  `rcx`, the two top slots' addresses in `r8` and `r9`) are balanced, and so are the GC hook (GC
  state +0x128; the game's own state sets none) and a collection step (`rcx` = `[L + 0x10] +
  0x58`, `rdx` = L). The handler control checks them (0 of 1,550 off) without
  applying the handler's own guard; every other call is followed, and one it cannot follow makes
  the top unknown on its own path only. A function that calls itself has the least effect that
  holds of every call back into it (the VM's table internals); a guard built inline (the count
  `(top - base) / 16` plus a constant as a dword at the frame's +4) sets the top as a called one
  does; a jmp into a chained part of the same function is a jump. A store to the null page ends a
  path (the fatal-error report `0x819104` crashes on purpose, with no `int3` after its calls).
- Lua values through calls (`sdkgen/luaforms.py`): type predicates (functions of (L, index)
  returning 0 or 1) are run on `sdkgen/emulate.py` once per tag; a fetch accepts the tags of its
  returning paths; the object, record, list and format pushes are read from their shapes.
- Argument flow (`sdkgen/argflow.py`, writing `data/<build>/arguments.json`): every path of each
  handler, with the Lua stack slot by slot; parameters are read by register (`rcx` and `xmm0`
  are both position 1); a call through a table names its owner, and a global's object is read
  through the constructor every store into it uses (`sdkgen/globalobj.py`); control flow, cold
  parts and junk after jumps included, comes from `sdkgen/flowgraph.py`. A loop's cursor that comes
  back over a backward jump, moved by a constant, stands for every element ("8i" in a global's
  path); a register that comes back holding a constant other than one the place held before is
  the loop's counter, unknown from there (`argvalues.counters`), and the loop is walked once more,
  so a constant bound decides no exit away and no test is said to choose a counter. A loop's edge
  is a jump back to a place that leads to the jump again (`flowgraph.closes_loop`): MSVC also
  jumps back into the main line from a branch's tail laid out after the `ret`.
- Whole Lua slots (`sdkgen/argslots.py`, measured 2026-12-16): a 16-byte copy of a slot keeps its
  entry, a store over a slot replaces it (an inlined lookup leaves its value where its key was);
  the registry is `[[L + 0x10] + 0x1D0]`, the globals table `L + 0x70`; a table read or store
  names its table (the VM's access gets a copy of it through `r8`); a callee's guard, called or
  inlined, is applied; a tag the walk knows decides a type check of it. A C string built in a frame
  buffer through `strncat_s` (an import) is followed into calls (a record class's name).
- Globals (`sdkgen/globalobj.py`, measured 2026-12-16): each global a binding reads is named by
  its stores: an object a constructor builds on fresh memory or that stores itself (`this`), with
  its table (calls through it are read) or with none; a database record cached by name
  (`0x45A0E0(db, 0x115B52C(buf, "Quest/Quests"))` on Steam); `and [g], 0` empties it. A reference
  counts only where a decoding confirms it: from the function .pdata says holds it first, then
  the entries before it, jumps into it, the int3 padding before it, code pointers stored in data,
  and the end of a function decoded before it (a packed leaf); MSVC's jump tables are followed
  (`flowgraph.cases`: `cmp i, n; ja`, then `[base + i*4 + table]` or a byte table first). A place
  no decoding reaches blocks only if some reading of its bytes writes the global (`may_write`: the
  opcode before a ModRM decides it wherever decoding starts). The store's value is propagated
  through the frame (a `this` saved in its home slot; a slot a call is handed holds what the call
  left there).
- Script classes' metatables (`sdkgen/registry.py`, `registry` in `arguments.json`): every
  reference to the text "None" is followed to where it goes (Lua strings, or C++ data that may
  differ between builds); each function that makes it a Lua string is walked, and a store helper's
  callers too. Each object class's registration stores a userdata (tag 7) at its metatable's
  `None`, each record class's a table or the global `WBNullRecord`; a cast's read of `None` takes
  that type. PREMISE: nothing replaces a class's `None` (the class table is also a global, so a
  script could); an inlined copy of the VM's table read reads what the VM's read does.
- Registers across calls (`clobbers` in `sdkgen/registers.py`, read by the argument walk and,
  measured 2026-12-19, the value walk `globalobj.values_before` and the return, stored and write
  walks: Steam's Quest::SetCanAwardItems keeps its this in r10 across its log call, GOG's in rbx):
  MSVC keeps a volatile register
  across a call only when the callee leaves it, and whole-program optimization lets a caller rely
  on that (`mov rcx, r11` after two calls; a constructor storing its table through the rcx it kept
  across its base's: 159 of the 433). A walk drops a register only where the callee is seen to
  write it on a path that returns, or after a call through a pointer; what it cannot read proves
  nothing.
- Home slots (`HOME_SLOTS` in `sdkgen/argcallees.py`, measured 2026-12-17): a parameter register
  stored in the 32 bytes above the return address is read only where that slot is (read through
  rsp, an address taken in the home area reaching the slots above it, a tail jump). The variadic
  fatal-error report `0x819104` saves rdx, r8 and r9 and reads none, so code that calls it on a
  cold path reads none of them (GameBase::HasScriptTag). PREMISE: only rsp, a copy of it or a
  frame register built from it (rbp, r11) reaches the slots.
- Return flow (`sdkgen/returns.py`; `results`, `returns` and `fields` in `arguments.json`): a
  call's result (rax, and xmm0 unless the callee leaves it), a member read, and what a call left
  in a frame area it was given the address of (until the handler stores there) are values; a
  value a call computes from one argument is that argument and that call's result at once (in
  rax, and a direct call's in xmm0 too); every push is numbered; a width is the one read before
  any conversion or setcc; a use proves a C type only when nothing transforms the value before
  its first conversion, which says what the value was. `lua_pushlstring` is known by its shape:
  its rdx is the string's text. A register a callee only hands to a call through a pointer is
  `forwarded`, not read.
- Slot 0 of every table is MSVC's scalar deleting destructor (flags in edx, bit 0 tested, frees the
  class's exact size): the headers declare it, protected. Only slot 0 holds one, so a table walk
  ends at one further on (another table begins there, loaded by code the reader may not see). Overrides are the table entries that
  differ from what the parent holds; each class declares them again with `override`.
- Abstract classes' tables (`sdkgen/abstract.py`, measured 2026-12-16): constructors and
  destructors store every table of the chain into `[this+0]` unless the compiler drops the store;
  a table no class owns is the abstract class's whose descendants with a table are exactly the
  classes storing it, and its slot 0 frees exactly that class's size (3 of 10; two more stored
  tables are no ClassDef class's: BaseClass's own C++ base, and one of 0x140 bytes stored under
  the CClientCinematic classes). For the other 7, what an
  abstract class holds is what its nearest tables, two or more, all hold, or its parent's when one
  of them still holds that; anything else is undecided (`sdkgen/inheritance.py`).
- C++ bases (`sdkgen/hierarchy.py`, measured 2026-12-16): a table a class's chains store is its
  own or a C++ base's; where one belongs to a class outside the ClassDef line, the most derived
  stored class is the C++ base (7 classes). The headers, the slot plan, the inference and the
  owner rule follow the C++ line (`hierarchy.view`); the Lua casts keep the ClassDef line, which
  the engine's checks walk. A table no class owns that nothing shows above a class's base leaves
  its overrides undecided (CinematicMaterialController).
- Signatures (`sdkgen/signatures.py`): a call through a table follows the standard ABI, so only a
  location the call site wrote since the last call that changes it can carry a parameter; the
  Lua arguments are the parameters unless another such location is read by an implementation,
  which then types it by its own uses. A slot no binding uses the result of is void when one
  implementation writes no return register on a path that returns and none returns a value (C4716:
  a value is written on every path that returns; overrides share the type; measured 2026-12-20).
- Slot parameters (`sdkgen/slotparams.py`, measured 2026-12-20): what each table function reads of
  its parameters (`slot_params`): a position read where no path from the entry wrote it (the union)
  is definite; one some path left unwritten (the intersection) possible. A call writes on the
  definite side every register its callee, read whole, may write (a register it never writes keeps
  the entry value: `kept`), on the possible side what `registers.clobbers` sees it write; a call
  through `this`'s table passes on slot k's function's reads in each holder class's table. Home
  slots through rsp or a copy of it; a home slot's address holding no saved parameter is a local's.
  Depth 24 (a list whole at 16 is whole on both builds), order-independent. Builds agree on every
  definite read.
- Documented imports (`sdkgen/imports.py`, measured 2026-12-21): a call through the import table slot
  of a function the Windows SDK or the C runtime documents (34 prototypes, one letter a parameter)
  reads its documented parameters and no other. The slot holds the address of the import's hint and
  name on disk, on both builds (Steam's import directory was moved by its protection, its slots not).
  No call site of either exe (2,033 and 1,920) contradicts a prototype.
- Unnamed slots' signatures (`sdkgen/slotproof.py`, `sdkgen/slotcalls.py`, measured 2026-12-22):
  parameters from what every implementation reads and what the calls through the tables of objects of a
  known class pass (`slot_calls`: 1,213 sites, seen by the object walk). A function that hands registers
  on to such a call reads what the slot called takes, lists closing lists until none is new (`settled`). A
  position is in one kind of register; none is a parameter from the first a call leaves unset on; one on
  the stack needs no type. PREMISE: one call in C++ is one virtual function's, so a slot called on an
  abstract class's object is that class's where every table below has it (`inheritance.called`). PREMISE:
  the linker folds no functions, so one that two children of an abstract class hold in a slot is its
  (`inheritance.floors`; a function at two slots is a stub). PREMISE: a parameter register written on the
  straight code before a call that nothing reads, the call's operand included, is a parameter (MSVC leaves
  no write nothing reads); a position whose integer and xmm registers both hold what an earlier call left
  is none, so the list ends before it. Returns: void, float, `void*` (the address of a place in the object
  or the image) by one implementation, bool by all, else by the callers' uses; a contradiction leaves the
  slot undecided. Slots of two declarations holding one function at one index are judged together. 117
  whole, 116 with parameters, 94 open; blind to the 64 named slots none is wrong, 3 lists are short.
- Non-virtual methods (`sdkgen/functions.py`, measured 2026-12-18): a handler whose calls on self
  all go to one function that receives every Lua argument (and whose result it pushes) names it
  `Class::Member`; the same call-site rule completes its signature (argflow records `live` at
  direct calls on self too). An address must start a `.pdata` function or a leaf no row holds:
  488 and 256 of the 744, on both builds. A list the method pushes ties to the call handed the
  frame area's address (`frame` in an `addr` value): a `void*` parameter. A result the handler
  leaves unused is typed by the function's other call sites (`returns.unused_result`). A call
  site counts where straight decoding or control flow from its function's start reaches it
  (`callsites._reached`: cold parts chained far away, junk after jumps in the Steam exe's
  protected code); how many call sites a function has can differ between the builds (Steam's
  protected code copies some callers).
- Returned paths (`sdkgen/retpaths.py`, measured 2026-12-18): a method's returned value as loads
  from `this`, through its calls, conversions and a `setne` truth (never `sete`), constants on
  other paths taken as defaults (GetHealth's 1.0 where its member is null), read in the register
  the method's handlers read its result from (a value left in a register no caller reads is no
  result: NPC::IsFleeing's float in xmm0, a setter's member in rax); a register a 64-bit test
  finds zero is 0 on that branch, and a field's truth is also returned by branches (1 only where
  the one field tested is nonzero, null checks of its pointers aside, 0 elsewhere, with some 0;
  a branch it does not read makes the conditions not known; meeting paths keep the conditions
  all have); returns come from each block's final state; 65 of the 744 methods return one. A getter names the field of `this` its method returns, or the flag byte
  whose truth it returns (a wider field's truth names nothing).
- Stored paths (`sdkgen/storepaths.py`, measured 2026-12-18; truths 2026-12-19): where a method
  stores each argument register's entry value (whole, widened or its low part; a register copy of
  any width or `lea r, [it]` is it; itself on both branches of a zero test), at paths from `this`,
  through the callees a call or a jump hands it to; the frame is followed (rsp from entry, frame
  pointers made from it, spills reloaded). Read with truths (a bool argument), `setne` on a test of
  it for zero is the argument (a bool is 0 or 1); any other value made from its flags (`sete`,
  `setg`, `cmovne`), and an int's truth, is not its value. Handed to a call or jump it cannot
  follow, as a first parameter, on the stack or in a frame area handed on, stored through a pointer
  no path explains, read as a value by anything else (a conversion, a vector move), or held by one
  path into a block and not another: not known. `stored` is by Lua argument, one path in each
  object it reaches (`this`, or what a path of members leads to), read in the register the call
  sites hand it in, a bool's with truths, a Lua argument passed converted being none: 58 methods
  store one so. A setter names the field of `this` among them (a view, a member's object's), typed
  as the binding rule types a write, but never renames a field the other rules name nor takes a
  name they give another; a proof's binding touches what its named method returns or stores
  (`facts.add_method_reach`); each proof is cited with its own rule's reason. A byte tested in a
  wider register is its truth only where the load widened it; flags another instruction wrote since
  a compare make no truth of it (retpaths).
- Written fields (`sdkgen/writepaths.py`, measured 2026-12-19): every write a method makes at a
  path from `this`, with the parameters its value is made from by data flow (registers, the frame,
  the flags; a call's result from what its callee reads, `param_reads`; a branch makes nothing);
  a callee handed `this` in rcx is followed, and `this` handed any other way, a write through a
  pointer the walk does not know, an indexed or string write through `this`: not known. PREMISE:
  what a method is handed or a call returns is another object. `written` gives the one field of
  its object a method writes, of a value made from a Lua argument: 25 methods; a setter names it
  where no stored argument names a field of `this` (7 members by it alone).
- More accessor rules (measured 2026-12-21, `sdkgen/derive.py`): the fuller of two names of one field
  (whole words, both accessors touching the field itself: `_takes_whole`); constant setters by the
  words they share (`constants` in `bindings.json`); three floats in a row are an `LTVector`; an
  argument stored beside constants. A write that keeps part of what its field held (in place, or
  through a register: `writepaths.OLD`) is no value of it: SetGore sets bit 3 of the flags at +0xCC.
  A `cmovne` over a constant returns its field with a default (GetName), an address in the image being
  a constant (`static`). Virtual accessors (`sdkgen/slotaccess.py`, `slot_accessors`): each
  implementation of the one slot an accessor calls is read as a method; the last rule, never a rename;
  a field two subjects' setters put values in is no one's, a value made from a bool may be its
  opposite, a subject is named once per inheritance line; the proof reaches the member through the
  classes that hold the implementation (`facts.add_slot_reach`).
- Properties (`sdkgen/propnames.py`, measured 2026-12-20): a reader stores
  `Get(record, Hash("Name"), default)` in its object's fields, the record `[this + 0x50]` or
  `[create struct + 0x198]`; the struct is rdx in slot 0xC and in the slots a class's creation
  calls on `this` handing it on (slot 0x23 for the AINode classes; 78 functions). The machinery
  by shape: the hash is the one called leaf with `imul r, r, 0x397` (the loop is inlined in
  hundreds of functions that write memory), key makers `*rcx = Hash(rdx, 0)` (rcx kept in r10),
  key statics by the literal hashed into them, cores by `and 0x3F; cmp N`, record lookups hashing
  the string in rcx first. A call's key is read when the call is made (a frame slot's key is
  stored after the `lea` of its address); a record's store is held to its string's getter. Each
  store is filed under the class whose own part holds it; a field is named where a method of that
  class stores the property's value itself on every path on from the getter, any other store of
  the method's over it comes first, the property fills one field of the class and every store
  over it, any class's, is the property's itself: 174 on both builds; never a rename (derive).
  The creation routine (Steam 0x1CD454) hands slot 0xC the create struct and copies its +0x198
  into the object's +0x50.
- Views (`sdkgen/pointees.py`, measured 2026-12-18): a field of what a member points to is named
  by a getter whose whole effect on self is reading the member and that field (the value it
  pushes, typed by its uses), a setter storing its Lua argument there, or a getter whose method
  returns it or a setter whose method stores it (retpaths, storepaths); it is declared in a view
  nested in the member's class, with no size, typed by the accessor's C type (members of `this`
  keep the binding rule's types). A member a view hangs from that no one named is
  `m_pUnk<offset>`: 33 fields in 7 views. NPC's constructor fills its
  +0x2CE8 through the member's address (`0x49CB20`: 0xFF8 bytes, constructed by `0x45F354`).
- Constructor fills (`sdkgen/fills.py`, measured 2026-12-18): a ClassDef class's constructor (the
  end of its vtable's `ctor_path`: what its ClassDef record's constructor reaches that stores its
  own table, rcx followed across calls; methods' `builds` also count destructors) hands `this +
  off` to a function whose every write over its own first 8 bytes stores zero or one object a
  builder returned for an allocation of a constant size, which writes through no pointer the walk
  lost and hands its `this` to no call (read as a global's object: `globalobj.table_of`); the
  member, wholly in the class's own part, past its C++ base: 32 on both builds, 30 declared
  `m_pUnk<offset>` pointers. Only that store is claimed: any code holding the object may store into
  the member after it (a move assignment).
- The class list (`sdkgen/registration.py`, measured 2026-12-18): the class setup stores 435
  ClassDef records (`lea r, [rip + record]`, then `mov [rip + slot], r`) into one array of
  consecutive slots, the same order on both builds; the other 8 records nothing in the exe refers to.
- Address IDs (`sdkgen/addresses.py`, measured 2026-12-18): an ID is a name (`ClassDef:NPC`,
  `Ctor:NPC`, `Dtor:NPC`, `VTable:NPC`, `NPC::GetFollowers`), paired across builds by name (a
  method also by the handlers naming it), never by address; 2,669 on each build (23 free
  functions; 156 of item 3.12's classes), each held to its exe (`addresses.check`). `sow::Init` knows a build by its PE
  TimeDateStamp and SizeOfImage (`builds.KNOWN`); `include/sow/ids.hpp` and `address.hpp` come
  from `sdkgen/emit_ids.py`.
- The exe's own texts (`sdkgen/diagnostics.py`, measured 2026-12-21): a constructor loads `X::X`
  (`__FUNCTION__`), a message prints `m_bName == false`, a singleton `Multiple Xs constructed`. A load
  counts only in the function whose flow reaches it; a GATE is a branch every path to a place takes
  the same way, and what it tests is read in the shortest block it ends (a jump between a compare and
  its branch brings other flags). A class's table is the last its constructor leaves at its object's
  start, its size what slot 0 frees and what callers allocate. 73 classes, 4 members, 4 singletons,
  alike; MSVC loads a text before the branch that decides on it, so a singleton's gates are those of
  the call that takes the text. PREMISE: the text names the class being built, not an inlined member's.
- Free functions (`static_proposal` in `sdkgen/functions.py`, measured 2026-12-18): a static
  script function names the one function its handler calls with every Lua argument (or whose
  result it pushes) when the rest of what the handler's own code calls (`arguments.engine_calls`,
  cold parts and tail calls included) keeps the Lua stack (a helper of a classified kind: a
  function called with the Lua state left in rcx is ranked too, `unclassified` where it never
  moves the stack; the guard frame; the cookie check; a call that does not return), pushes that
  result or fetches an argument it is given (a handler given nothing: its one call); the function
  is called at one place, not on what a global leads to (`handed`: a method of that object's
  class), nor shaped as a method (position 1, rcx or xmm0, holds no Lua argument while the
  arguments begin after it or its code reads it: its ID would be renamed). argflow records `live`
  at a static handler's own calls (positions 2 on), and a fetch's value is as wide as its return
  register (all of xmm0). 23 on both builds, in `include/sow/script/<Class>.hpp`
  (`sow::script::System::GetPlayer`); a script header's marker precedes `inline` (standard C++).
- What a function returns (`sdkgen/implreturns.py`, measured 2026-12-16): MSVC leaves no register
  write that nothing reads, so rax or xmm0 written and not read before `ret` is the value
  returned, and a function whose paths write neither returns nothing; a byte written into al over
  `xor eax, eax` is as wide as the zero; each call is read where the walk meets it (a callee that
  returns nothing leaves both registers, one that returns in rax leaves xmm0). A direct call's
  result is also typed at the function's other call sites in the exe (`sdkgen/callsites.py`),
  read as wide as the widest site reads it. Both read other functions' code through block caches
  of their own (`vtables.own_blocks`, at most `BLOCK_CACHE` blocks).
- Decoding (`sdkgen/insns.py`, measured 2026-12-21): every reader decodes through `Decoder`, never
  through `capstone.Cs`: capstone's instruction holds about 5 KB and reads each field through ctypes
  (a scan took some 47 GB), an `Insn` holds the fields the generator reads, shared by every
  instruction of the same bytes. A field the generator starts to read is added to `Insn` and to
  `tests/test_insns.py`, which holds every field to capstone's over random bytes and both exes. A
  search over the whole code by target is asked of an index built once
  (`globalobj.PlacesByTarget`), never by a new pass.
- Compares (`argvalues.compare_use`): `test r, r` and `cmp r, 0` ask whether a value is zero, any
  other compare reads the value (no bool); the first branch after it, with nothing between that
  sets the flags, reads it signed or unsigned, but a value widened with movzx or movsx and then
  compared has its extension's sign. A register only inside an address is read through (the
  base: an address) or an integer (an index); `lea` reaches no memory.
- Fields (`sdkgen/objwalk.py`, `objclass.py`, `fields.py`, `fields.json`, measured 2026-12-22): a place is a
  path from an object; each function is walked once with its four register parameters as roots, and `Reach` puts what
  a callee does with an address or a value it is handed onto the caller's object (24 calls deep, some 19,000 functions). A
  function several classes hold runs on their nearest common C++ class; a place belongs to the class whose own part
  holds it. GUARDS: under a class question (a ClassDef chain walk, inline or by a helper, 28 of these; a virtual function's
  constant answer, `mov al, 1` too; a table or an entry compared) a use counts for the classes that meet it. PREMISES: an
  answer that is computed meets every question; a callee keeps no frame address after it returns (measured: assuming it
  does changes nothing).
- What a field's uses prove: a move of 1, 2 or 4 bytes a width (no such move is wider than its field where other uses
  prove one), of 8 bytes none (MSVC copies two 4-byte fields with one: nine places); a constant may set several fields;
  8 bytes compared, masked or added to may be an address. A byte is a flag by a `setcc`, or by 1 beside 0 or a zero test,
  and by no other constant over it, any of a wider one's bytes included. An unsigned order against a constant shows no sign (a range check); a value widened with
  zeros has none. A use within 32 bytes of a field compared with a constant other than 0 may be a union's part: in
  doubt ("pointer?"), it proves nothing. A register a loop changes is not known after it, but where it follows a
  link (from a widget to its parent). A callee that reaches below the address it is handed reads a block's header (the allocator's three). A field
  takes both builds' uses together and must be used on both: 7,092 in 238 classes, 0 differ.
- Pointers (`sdkgen/pointed.py`, `pointers.json`, measured 2026-12-22): the field walk one step further, at what
  a field points to. A place's own table is, of those stored there, the one stored at the fewest places; places
  with one own table hold one class, so their pointers at one offset have one type (2,421 pointers, 1,312 kinds
  of object). Its class is shown by a METHOD called on it, by a function that USES the class's own part
  (elsewhere handed that object, reaching past the class's base) or by a class check (ASKED); BaseClass's only
  from +0x78 on: below it lies a C++ base other classes may share. Classes on no one line, or fields that
  differ, show none; nor does a function handed an object too small for it (`past`), or a method only Lua names
  that uses nothing of the class's own part (`lua`). A callee that reads below the address it is handed (the
  allocator's free: a block's header) says of that place only that a pointer to it lies in the field. What is
  done through a typed pointer is done to the class (`also`); an object used past its class's end is of a class
  below it, and its view derives from the class.
- Objects in place (`sdkgen/inner.py`, measured 2026-12-22): the functions of the tables stored at a place of a
  class run on the object there, so their uses of `this` are the class's, at that offset. Several tables at one
  place are one class's and its bases': each is stored wherever the one below it is, and code ties them
  (`Inner.one_line`, second bases' adjusting entries followed); where two are not, none is read. 1,058 places,
  none reaching past the class that holds it. A loop that a constant counts (a compare of constants, or of two
  addresses a constant apart) does not end at its first link: a register following one is unknown after it.
  PREMISES: a loop whose bound is not known may run once; a field compared with 0 puts no neighbor in doubt.
- Static initializers (`sdkgen/startup.py`, measured 2026-12-22): the C runtime calls `_initterm(first, last)` on a table of
  10,689 (GOG 10,886) functions, each run by itself on `emulate.Program` (calls followed, vector registers of bytes or
  None, TLS from the directory's template). A run counts where it ends and, of writable memory it had not written, read
  only the TLS index and "once" marks it went on to set to an epoch (0x80000000 up); a byte two runs leave differently
  is unknown. PREMISE: the runs not believed change nothing a believed one built (measured by address for `schemas`).
- The database (`sdkgen/schemas.py`, measured 2026-12-22): a record type is 0x40 bytes `{settings*, count, name*, description*,
  path*, parent*, function*, flags}`, a setting 0x48 `{name*, text*, default (16), hash (+0x20), type, count, flags, state,
  index fn*, index}`, an enum 0x18 `{name*, values*, count}`, its values 0x10 `{name*, hash, value}`. A type is taken whole: each
  hash its name's (`Classes` runs the exe's hash), each index its place. Type 3 with an enum holds a function and the value at
  +8; group bounds are rows by flag bits 31 and 30. The developers' descriptions are never written to `data/`.
- Records and their getters (`sdkgen/getters.py`, measured 2026-12-22): a record is `{u8 count, u8 flags (1: sorted by hash, 0x10:
  laid out as its type's struct), descriptors* +8, values* +0x10}`, a descriptor 16 bytes `{hash, type & 0x3F at +0xA, u16
  how many +0xC, u16 first place +0xE}`, a place 8 bytes (a bool a bit: place `n >> 5`, bit `n & 31`; an enum its name's hash; a
  text, a record, a curve and a vector an address). A getter asks by the setting's index once its state is 2, else by its hash.
  It is found by running it on a made-up record, six ways; it is asked of every type it may load (a byte E9 of another
  instruction reads as a jump). 10,603 on each build
  (`honest`: it must also return the default from a record that lacks the setting, which two that only compare it do not);
  vectors' getters (rcx the result's place, rdx the record) are not read.
- Fields the settings fill (`sdkgen/objwalk.py`, `setnames.py`, measured 2026-12-22): beside its use, a store that puts no constant
  there says `set <Path.Setting>` or `set` (anything else), a callee's own parameters by what each caller hands it. A field one
  setting's name fills on both builds, nothing else but constants over any of its bytes, has that name and type; never a rename,
  nor where the setting fills two fields of the object. A setting of 8 bytes proves a pointer, no other a width. PREMISE: code
  the walk does not reach stores nothing else there. CONTROL: 2 of the 467 have another rule's name, the same words.
- The database in memory (`sdkgen/database.py`, `emit_db.py`, measured 2026-12-22): the manager's (Steam 0x2A68350, GOG 0x2A89670) +0x18
  is the database, whose categories (0x58 bytes: name, type's path, `RecordType*` at +0x20 once the binder has run, records) and their
  records (0x28 bytes: `{u8 count, u8 flags, hash, descriptors*, values*, category*, name*}`, the name only with flag 2) lie in the
  order of their names' hashes, which know no case. Flag 1: the descriptors lie in the order of their hashes (else their +4 column
  and +9 do). A struct setting is loaded as a record (type 10). A curve is `{u32 count, keys {time, value}}`; a texture's value is
  the distance of its path from the curve's start. A record held in place (0x20 bytes) has its HOLDER's category at +0x18 and not
  flag 2 (the loaders, Steam 0x4BA1F0 and 0x1766594, set it on a category's own records only), so it says no type. The game's
  database has records of 2,687 of the types; 447 are listed by other modules only, 3 by none. PREMISE: no shipped record has flag 0x10 (the
  game's getters misread one; the headers take it to hold nothing).
- Pointers to records (`sdkgen/recordtypes.py`, measured 2026-12-22): one handed to getters of a type (`record Path/Name` in
  `fields.json`) or filled by a setting that leads to one, on both builds, is a pointer to the lowest type shown, or to the lowest
  that several derive from; what a setting shows counts only where nothing else is stored there (four pointers have no type for
  it); one handed to the game's search for a setting (`lookup` in `arguments.json`) is a `db::Record*`. 413. CONTROLS: at 80 both
  show a type and agree; no such object is used past 0x28 bytes.
- The objects the game saves (`sdkgen/savefile.py`, `saved.py`, `emit_saved.py`, measured 2026-12-22): a save file is a tree of named
  entries. A writer `F(entry, name, value in r8 or xmm2)` makes the entry (Steam 0x1878CF0), a tag at +0x64 says the kind, the value lies
  beside it; a reader's first call finds the entry. A value handed on with a name names its place, `setne` on it a bool's; an object handed
  on with an entry is called as it. A 4-byte place printed `%ld` is signed, `%lu` not; a narrower value is promoted to int, so only a `movsx`
  shows its sign, and one read with zeros above it may be wider. Functions of one object: handed one thing, or three names or more at equal
  places and none at another; one that saves more than what it hands its object on to (itself handed objects elsewhere) is of an object that
  begins with that one's. An array in the object is as long as its loop's count or its cursor's end says. 26 objects, 228 values.
  CONTROL: 103 values on each build are saved and loaded, all at one place, and 24 of the 25 flags. A text at +0x20 behind `test byte [r + 1], 2` is a record's name:
  the value is the record. A category's name is no type's path (447 of 1,260 are). A list handed whole to a function says nothing of its own.
  PREMISE: the last entry made is the one a save function is handed where the compiler lost sight of rdx (`likely`).
- Values picked by a function (`sdkgen/picks.py`, measured 2026-12-22): a value the save code asks `F(object, n)` for is the place F, run on
  a made-up object, reads and returns whatever its bytes are, its truth, or its one bit (each bit asked alone and beside all the others);
  a loaded bool handed to `G(object, n, value)` is the bit G sets for 1 and clears for 0. A bit saved under one name and loaded under
  another is no one's. An enum names flags where three bits or more have its names, none contradicts and no other enum fits as well. A
  function that names every value of one enum makes its operand that enum's. An answer that picks no place names the function (`asks`).
- Who works on the saved objects (`sdkgen/savedwork.py`, measured 2026-12-22): from the ways in, the save functions, what they hand an object on
  to and the callers of a GETTER (at most 0x200 bytes, one value returned on every path, null aside). A LINK: a pointer the save code does not
  follow leads to the object whose address alone is stored there, or that a function it is handed to is otherwise handed alone and reads a named
  place of, past its start. THE LOOKUP (Steam 0x18D93C, GOG 0x1F9FD0): a captain's KEY is `{its faction's record, its number in the faction's
  pool at +8}` (several factions may share a pool); the function is proven by running it on made-up factions; a place whose address it is handed is a key. PREMISE: a register a
  callee does not read is no parameter. CONTROL: 147 named places decided by their uses alone, none otherwise than it is saved.
  The category the loading code looks a record up in is no proof of what it is (`AmbushMgr`'s chances: the game looks in the wrong one).
- The saved objects' other lists (`Work._lists` in `sdkgen/savedwork.py`, measured 2026-12-22): one whose end every function that walks it reads
  at one place and whose step all find alike. A STEP is what a pointer moved between a loop's beginning and its coming back (`_again_at`): MSVC may add
  a constant once before the loop. A REFERENCE is 0x28 bytes, `{table, next, prev, its own address +0x18, target +0x20}`: shown where a function stores
  a parameter's own address so (one read out of an object may be another of its kind), then for whatever else a function that reads its +0x18 or +0x20
  takes. A linked list's head or node is made to lead to itself at +0 and +8. An address stored in the struct it lies in says nothing of a link.
  One build alone may show a class behind a pointer, a head or a reference (its compiler wrote the function out in place), never a list otherwise.
  Each kind of reference has a table of its own beside its bases': places that hold one are references, to what the others that hold it lead to.
- Arrays in place and sizes (`sdkgen/inplace.py`, measured 2026-12-22): a function handed an array's address and an index returns the element's address,
  and past the last stores to address 0 or returns null: run for every index until it refuses, it says how many and how wide (189 on Steam, 188 on
  GOG). MSVC's array constructor and destructor iterators `(address, size, count, element's function)` are proven by running them too. What is done with
  any element is the first's (`Shapes.folded`); an array takes what was found of another element back. A size is what `operator delete(p, size)`,
  the one function all the classes' destructors call, is handed. CONTROL: the arrays the save code's own loops show have the same lengths.
- Reports (`sdkgen/telemetry.py`, measured 2026-12-22): the functions called with `schemaName` and with `schemaVersion` share one callee that takes the
  name: INSERT (Steam 0x2CEC18, GOG 0x359928). A WRITER hands INSERT its own name and a value (r8, xmm2) or a node; a MAKER makes a node of the value
  r8 leads to. A reported name is a place's, or a function's that answers it of an object (`told`, `answers`); of several the one most
  reports give, a longer one counting for the shorter it ends with (`guid`, reported as `npc_guid`: `said`); what a function answers of
  something else it is handed (`given`) keeps its whole name. A text is UTF-16 where what its address is handed to reads its first letter two bytes
  wide. A constant handed beside the object is part of the answer (`beside`). CONTROL: `is_spy` answers with the bit the exe's enum calls `Spy`.
- Texts in an object (`sdkgen/rooms.py`, measured 2026-12-22): how many bytes one has is said only by a call that copies into it: `strncpy_s(to, room,
  from, most)` of the C runtime, reached through the game's own short functions with a constant for the room (4 texts). The next field used is no more
  than a bound, so any other text is declared `[0x1]`, its room not known.
- The saved objects from the classes (`sdkgen/savedptrs.py`, measured 2026-12-22): a class's pointer that is handed, alone, to a function working on
  saved objects of one kind (`held`) has that struct's type and no view; pointers.json's uses of the object behind it join savedwork.json's, build
  by build, before fields.decide. CONTROL: 318 places decided by either alone, none otherwise (another object's: 56 of 178). A pointer's type is no name: it keeps its offset's.
- References in the classes (`sdkgen/references.py`, measured 2026-12-22): a place one of whose tables lies in a proven reference of a saved object is one
  (305 in 107 classes); the second function of its own table is its type's (80, each `xor eax, eax; ret`), so those with one function lead to one
  class, and what any pointer of a type shows is every one's. In the headers `Reference<T>` replaces the five members it was read as; a pointer with a name
  stays one, behind a `ReferenceLink`. CONTROL: the 96 whose own pointers show a class show one a type; 1,000 random deals leave 5 to 17 that show two.
  BEHIND POINTERS (2026-12-23) the same tables show 359 more in 88 objects (`references.deeper`, `behind`; 664 of 111 types): what code does with the object
  of one is proof for every reference of its type, the classes' own too (`leads` in pointers.json). An object that such a one leads to as well has a shared view.
- Arrays in the classes (`sdkgen/arrays.py`, measured 2026-12-22): the field walk notes a call of inplace.py's indexers and iterators as the use `array 30` of the
  place it is handed (the element's size its width), and follows the first element. What is done to any element is the first's (`arrays.fold`, before anything is
  decided), one array in an element of another included; one said two ways or lying across another is none. 47 in 32 classes, 46 in 22 objects, alike. In the headers a
  one-field element is a C++ array, any other a nested struct (`entry`), named by its place in the object, its fields by theirs in the element. Tables at one place are
  judged (inner.py) only where several are stored: an element shows its constructor's alone.
- Lists that grow in the classes (`sdkgen/growing.py`, `lists.py`, measured 2026-12-23): 0x18 bytes, `{first, last, uint32 room, bool owned at +0x14}`. A
  function works on one where, run on a made-up list, it adds an element or frees it, and says how long one is (`Growers`); the walk notes whose address it
  is handed (`given`), and by how much a loop moves the pointer to the first or the end (the use `steps`, no width of a field). Lists that share a function
  are of one type: 459 places, 193 types, alike. Any element is the first's (`growing.folding`). COPY: a function whose every store through rcx is a constant
  or the same place of rdx's object (`Walk.copied`), and that writes a whole element (`whole`), copies one: its stores (`set copy 0x..`) say nothing there.
  An element that leads to a record leads to one of any type (`listed` in recordtypes.py); each list's own readers say which. In the headers `DynArray<T>`
  replaces the four fields: one field as long as the element is T, several a struct (`Entry`: nested in the one class that has such a list, else in
  sow/views/). CONTROL: at all 459 the parts no proof asks for fit; at 76 of 8,411 other pointers do.
  WHAT IS ADDED (2026-12-23): the function writes the element whole, so on the made-up list a reference in it shows (`Growers.makes`: a table, two links to
  themselves, its own address): 54 types on Steam, 52 on GOG, none known otherwise, some 10 known by this alone. The tables so made are references' everywhere.
- Lists freed in place, and how long an element is (`growing.freed`, `counts`, `divisor`, measured 2026-12-23): code that asks the byte at +0x14, hands the first's address on and
  puts 0 in all four parts frees a list where it lies: 37 more places, 496 of 221 types. Each is of its own type, but for those one address frees (`in_place` in
  pointers.json). What counts the elements divides how far the end is from the first (`sar`, or a product with the length's inverse: the use `counts`): at 493 places,
  always by the length the list's functions say. What several paths say of one place is one list's (`at_places`: a function's type before an address, the lengths pooled).
- New objects (`sdkgen/births.py`, measured 2026-12-23): what `operator new` returns (`Walk.news`, roots 4 and on) is followed as a parameter is, through a constructor
  (which returns its `this`: `itself`), a function that makes one and returns it (`makers`) and a setter (`born`). One kind of new object stored in a member: its length is the
  length asked for (`whole`: 118 kinds, 318 members), and what its constructor and its table's functions do is done to what the member leads to. A new object's address stored is a pointer
  (the use `address`). ONE TYPE: members whose objects one constructor builds to within the last 8 bytes, with the same tables at the start (`one_type`). A jump
  through an import slot (`_ours`) builds nothing: `memset` clears the memory first. CONTROLS: no use lies past an end; each length is the constant before the call in the bytes.
- An inlined `memcmp` (`objwalk._alike`, measured 2026-12-23): an 8-byte `sub` whose result is only asked whether it is 0 compares 8 bytes of anything (`block`), no number.
- The saved objects' lists that grow (`Work.grown` in `sdkgen/savedwork.py`, measured 2026-12-23): 74 places are handed to such a function or freed in place, on Steam all of them, on
  GOG 66 (7 of QuestMgr's were compiled in place, one of FactionMgr's is freed another way): one build is enough where both have the list. A loop's step that divides the element's length goes over an array in
  the element. A reference nothing says the target of leads where the classes' of its type do (`lead`, `references.classes_of`). CONTROL: at all 74 a byte is used
  at +0x14, at 67 four bytes at +0x10, which no proof asks for.
- The engine's interfaces (`sdkgen/engine.py`, `enginedoc.py`, `emit_engine.py`, `engine.json`, measured 2026-12-23): THE ROOT (Steam 0x26FEFD0, GOG 0x26FE6E8) is the
  global most called through (`mov rcx, [rip + g]; mov rax, [rcx]; call [rax + 8k]`) of those that hold one new object whose constructor makes two others with tables; its parts
  are what constructors store of new objects, 22 with 35 tables of 1,063 functions. A call of a function that gives a part has that part as its result (`Walks`). Each table is one
  class's, so slotproof.py's rules hold; `together` joins the builds. A table may hold its destructor further on than slot 0 (`VTableReader.whole`). A text `Name: ...`
  names a function only where another text's function name begins with its first word; an interface that "could not be initialized" is the one the last call before the branch
  asked. PREMISE: nothing stores another object in a place a constructor filled. CONTROLS: no call past a table's end; none that leaves unset a stack parameter surely read.
- Which records a function takes (`sdkgen/categories.py`, `recordparams.py`, measured 2026-12-23): the game keeps each category's address in a global (`database.json`) and finds a record by ONE search (first record, hash's address, count), found by
  running what is handed a category's first record on a made-up one. A category's type is its name's (the words of a type's path, plurals, a repeated type's name and the initials of a long part aside: `Names`) or its records' getters': the lowest
  shown, none where the two are on no one line. CONTROLS: 141 known both ways, 140 agree (`Inventory/GemSocketType` is the game's own mistake); 13 of 13 settings' default records are of their category's type. What only passes a record on (its name, its index,
  a set of records) takes ANY type, so two callers of one function prove nothing of each other's records. An argument counts only as it came: `through` in a flow says that a call made something else of it (`_as_it_came`). `objwalk.py` follows a record found in `[Category]` as a setting's value. A parameter is a record where getters are handed it (what the function needs: it wins) or where the Lua method looks its argument up (`category` of a fetch in `arguments.json`). PREMISE: a
  parameter has one type in C++, so what Lua hands a function is its parameter's in every call (`tells`, `Reach.read`'s `tell`). A function that ends in a jump returns what the one it jumps to does (the root `ENDS`, asked only when a caller needs it).
  A name's type prefix follows (`m_n` to `m_p`): BREAKING, so compare the headers' names (a changed name goes in the changelog).
- What capstone says wrongly (`insns._access`, measured 2026-12-23): many stores are said to read their memory, `test [m], 1` to do nothing to it; names decide (READ, WRITE,
  CHANGE). A register found zero by `test r, r` or `cmp r, 0` is no value past the branch (`callsites._follow`). A call hands a fifth parameter only where every way to it
  writes at rsp + 0x20 (`slotcalls.Frame`: rsp, its copies, an address taken there counts as a write, a push does not).
- What a signature is read from, more exactly (measured 2026-12-23): each register that holds a value is followed with its own width (`movzx ecx, dl` reads one byte of
  position 2 and says nothing of `edx`), an xmm register is as wide as what works on it alone; 4 bytes widened with zeros to be converted as 8 are a `uint32`, a sign extension
  is stronger than a range check, `sub r, n` before a branch compares (MSVC's switch), `or r, -1` reads nothing; a register a callee is seen to leave holds its value after the call;
  a leaf function has no `.pdata` row and its calls count (`vtables`, `pe`). `neg r; sbb r, r; and r, a` is `r ? a : 0`, an address converted to a base's. A function whose first
  instruction saves the flags (`pushfq`) is the protection's rewriting (one on Steam): its registers say nothing of its parameters. In engine.json a parameter's width is None where no code of
  that build uses it, and the other build's stands.
- What an engine's function makes (`sdkgen/engine.py`, `births.py`, measured 2026-12-23): a new object returned, or left where a parameter points (a smart pointer, emptied first). `ObjWalks.moves` says what a
  smart pointer's functions do (`p(&q)`, `p = q`), read by walks of short functions in which no call moves anything (`Still`): a walk that asked walks like itself would depend on the order. 25 kinds, each a
  class with its own tables; a text `CX::F() is being called` names only that class's functions, a name that several of one class say none of them.
- The classes' members that hold one (`sdkgen/engineptrs.py`, measured 2026-12-23): every new object the class's code stores there is of that one kind, on both builds: 27, 19 of them material overrides.
- Functions the texts name (`sdkgen/said.py`, `said` in `arguments.json`, measured 2026-12-23): a name is one function's where every load of the texts that begin with it lies in it and it says no other. CONFIRMED only
  where the function is that class's by something else (`own`: methods.py; `saved`: the save code hands it that object first), else a LEAD: the compiler writes functions out in their callers, which then say
  the name (CAICommandMgr::HandlePieceMsg in one of NPC's). CONTROL: of 138 whose class is known otherwise 136 are of it, one of a derived one, one written out in place. 66 and 95.
- Parameters, more exactly (`slotparams.py`, `callsites.py`, measured 2026-12-23): how wide one is that a function hands on is what the callees below read (`param_width`); one a callee surely never reads is not
  read by handing it on (`unread`); a part of a register saved in its home slot is a parameter as wide as that, unless another value is stored over it before anything can read it (Steam 0x6C4BD4).
- The game's own Lua (`sdkgen/scriptapi.py`, `gamelua.py`, `luadoc.py`, `luameta.py`, `emit_lua.py`, `lua.json`, measured 2026-12-24): the exe holds HavokScript's whole compiler and runs a text of its own at every start. Four registrars (class,
  library, a category's records, global function), each call of which is run on `emulate.Program` with its own calls skipped (`_Run`): 147 classes and libraries, 1,604 functions, 200 tables, none unread; `against` holds them to `bindings.py`'s handlers.
  What compiles, calls and registers is found from the names Lua gives its base library (`loadstring`, `pcall`); the state's place, `[[[global] + 0x6CE8] + 0x58]`, by running the game's own start code with its makers returning made-up addresses.
  A handler's two names may be stored through any register that points into its frame (`_names_at`). CHECKED outside the game: GOG's Lua code mapped into a program of its own (it holds the game's code: never in the repository). PREMISE: the window's thread
  runs the scripts. `lua/library/` and `include/sow/lua.hpp` are generated: change `luameta.py` or `emit_lua.py`.
- What ran in the game is in `docs/in-game.md` (Steam, 2026-12-24): a unit is about a centimeter, y is up, `m_vPos` of a character is the body's middle, a captain's name is Windows-1252 text. A mod's work is done on the thread of the game's window
  (`examples/common/game_thread.hpp`).
- Each cast's type test walks the object's ClassDef chain (`[[obj+0x78]]`, then `m_ParentClass`)
  against one record: that record is `self`'s class. `sow::Cast` (`sdkgen/emit_cast.py`) walks it too, but follows the C++ base
  where it is not the record's parent (7 classes), so that what it returns is what the headers declare.
- The example mod is tested without the game: `tests/stand_in_game.cpp` takes a known build's PE header and has a made-up
  database, function and object at that build's addresses. What a mod does in the game is still the user's to confirm.
- Class identity (`sdkgen/census.py`, measured 2026-12-16): a table some code stores at `[x + 0]`
  right after a `lea` of it (within 8 instructions of straight code) is a class's; RTTI names few
  (none of the ClassDef classes). Method ownership (`sdkgen/methods.py`, measured 2026-12-17): a
  function is a method of the classes whose tables hold it, whose table it stores at its own
  `this`, or whose method calls it with that `this`; leaf code is read from a real call's target
  (any byte E8 reads as a call, so the entry before an address can be false), and evidence from
  several functions is pooled before it is weighed (their order follows addresses). A table a
  method stores at `this + off` is an object built in place there; a member handed to a function
  as its `this` is an object of that function's classes (LEAD). An offset alone names no member:
  the stores a scan finds at `[x + 0x26A8]` are a 0x26C8-byte class's, while CCharacter's
  `+0x26A8` lies in an object built in place at `+0x2688` and is set through its address.
