# The engine's Lua, taken apart

The exe's own strings call its Lua HavokScript. This page takes it apart far enough to say what
every script method does to the Lua stack and how a string becomes a Lua value. Each fact was read
in the Steam 1.21 and GOG 1.21 exes from 2026-12-14 to 2026-12-16, and is MEASURED unless marked
LEAD or PREMISE. `tests/test_lua_internals.py` holds this page to each exe that is present: it
finds every function in the table at the end again, checks every offset in the tables in the code
that uses it, and runs the exe's own string hash against the description of it below.

Addresses are RVAs. The exe carries no symbols: a name such as `lua_gettable` is the Lua C API
name for the role the function plays (its arguments and what it does to the stack), not a name
read from the exe. `sdkgen/luastack.py` and `sdkgen/luahelpers.py` rely on these facts.

## The Lua state

| Offset | Field | How it was read |
| --- | --- | --- |
| +0x10 | the global state | `lua_pushlstring` and the object allocator read it |
| +0x48 | stack top | every push and pop moves it, 16 bytes a slot |
| +0x50 | base of the running function | the guard counts `(top - base) / 16` |
| +0x58 | end of the stack | the call routine grows the stack when `top + 16 * n` would pass it |
| +0x60 | the stack's first slot | the call routine keeps the function it calls as an index from it, and recomputes its address from it after a call |
| +0x70 | the globals table's slot | index2adr, inlined in each entry that takes an index, gives it for LUA_GLOBALSINDEX (-10002) |
| +0x90 | protected calls under way | the protected runner counts itself in it; `luaD_throw` throws while it is non-zero |
| +0x94 | C call depth | the call routine counts each call in it and raises an error past 0x80 |
| +0xBC | status | `luaD_throw` writes 0xFFFFFE0C (-500): the only `mov` of that value to +0xBC in the exe |

A stack slot is 16 bytes: a tag dword at +0, whose low four bits are the type, and the value at +8.
The tags come from the engine's own type-name table (`luaL_checktype` reports `names[t + 1]`):
-1 no value, 0 nil, 1 boolean, 2 userdata, 3 number, 4 string, 5 table, 6 function, 7 userdata,
8 thread, 9 and 10 function, 11 ui64, 12 struct. Numbers are float32. The call routine runs a
tag 9 function in an interpreter loop and calls a tag 10 function as C code.

## The global state

| Offset | Field | How it was read |
| --- | --- | --- |
| +0x00 | the allocator, `frealloc(ud, block, old size, new size)` | the string table's growth frees its old array with a tail call through it, `rcx = [G + 8]` and new size 0 |
| +0x08 | the allocator's userdata | as above |
| +0x10 | a dword the object allocator ORs into each new header | LEAD: the collector's current white |
| +0x58 | the GC state (below) | the object allocator passes `G + 0x58` to the GC trigger |
| +0x1B0 | the string table (below) | `lua_pushlstring` passes `G + 0x1B0` to string interning |
| +0x1D0 | the registry's slot | index2adr gives it for LUA_REGISTRYINDEX (-10000) |
| +0x1C8 | which interpreter loop runs Lua functions: 0, 1 or 2 | the call routine picks one of three on it |
| +0x588 | a panic function, `f(L)`, or null | `luaD_throw` calls it when no protected call is under way |
| +0x5A0 | the panic report's output function | the panic report calls it with format strings |

The state constructor builds the global state from a settings block: it copies the allocator and
its userdata, the panic function, the output function, the interpreter loop and the GC hook (below)
from it. The game's state creator fills the block with the settings defaults first, then changes a
few fields, none of them the interpreter loop or the GC hook, so the state it creates runs loop 0.
Once the state exists, the creator installs its own panic function at +0x588.

The GC state, at global +0x58:

| GC state offset | Field | How it was read |
| --- | --- | --- |
| +0x50 | the hook's userdata | the GC initialiser stores its second argument there: the main Lua state, as the state constructor calls it |
| +0x120 | a byte: while it is non-zero, the trigger never collects | the GC initialiser sets it to 1 (LEAD: what clears it was not read) |
| +0x128 | the GC hook, `int hook(ud)`, or null | the trigger and the GC run call it, when it is set, before collecting, and collect only when it returns 0 |

The GC initialiser installs a hook whose whole body is `mov eax, 1; ret` (skip every collection),
but the state constructor then overwrites the field with the settings' hook. The settings default
is null and the game's state creator keeps it: in the game's own Lua state the trigger and the GC
run collect without calling a hook. LEAD: no code that installs a hook later was found, but the
search was narrow (stores to +0x180 through a pointer just read from +0x10), not a proof.

## Objects and strings

The object allocator, `allocator(L, size, kind)`, runs the GC trigger, allocates, and writes a
header qword at +0: `((size << 8 OR kind) << 2) OR [G + 0x10]`. When an allocation fails it runs
the GC run and tries again. A string is kind 0x1C:

| String offset | Field |
| --- | --- |
| +0x00 | the header |
| +0x08 | the length, in the low 62 bits (a lookup masks the qword with 0x3FFFFFFFFFFFFFFF) |
| +0x10 | the hash, a dword |
| +0x14 | the characters, then a terminating zero; `lua_tolstring` returns this address |

The string table, at global +0x1B0:

| String table offset | Field |
| --- | --- |
| +0x00 | the array of string pointers |
| +0x08 | how many strings it holds (a dword) |
| +0x0C | the mask: the array's size minus one (a dword) |

It is open addressing with linear probing: a lookup starts at `hash AND mask` and steps by one,
comparing the hash, then the length, then the characters, until it finds the string or an empty
entry. When one more string would make the count pass half the array's size, interning first
starts the GC run, and if the count still would, the table doubles: the growth reinserts every
string by the same probing and frees the old array through the allocator.

### The string hash

`lua_pushlstring` hashes the characters inline before interning, and `lua_tolstring`'s number path
hashes its text the same way. For a string of n bytes, in 32-bit arithmetic:

- seed: a = b = c = n + 0x6B6F7265;
- only the first 31 bytes are hashed; the seed still counts all n;
- while more than 12 bytes are left, add the next three little-endian dwords to a, b and c, then
  apply Bob Jenkins' lookup3 `mix`;
- with 1 to 12 bytes left, add each whole dword little-endian; add the 1 to 3 bytes of a partial
  dword from the top byte down (the first byte at bits 24-31, the next at 16-23, the third at 8-15);
  then apply lookup3's `final`. The hash is c;
- with no bytes at all (n = 0), the hash is the seed, without `final`.

## The stack guard

Every handler and many helpers build a guard frame on their own stack:

| Frame offset | Value |
| --- | --- |
| +0 | n = (top - base) / 16 when the guard is built |
| +4 | n - args + results: the count expected at the end |
| +8 | the Lua state |

The argument check builds the guard inline and requires `n == args`. The guard constructor builds
it from `(frame, L, args, results)`. The destructor pops slots, or pushes nils, until the count is
`[frame+4]`, unless the status is the error status (an error is unwinding). So from a guard's
construction to its destruction, the top moves by exactly `results - args`. `sdkgen` applies this
to the helpers. The handler control does not apply it to the handler's own guard, so that it still
checks what the handler's own code does.

## Calls and errors

- **The call routine**, `call(L, nargs, n)`: the function sits below its `nargs` arguments, at
  `top - 16 * (nargs + 1)`. The routine first makes sure `n` more slots fit below the stack's end,
  growing the stack if not. It then calls a C function as `[closure + 0x10](L)`, or runs a Lua
  function in one of the three interpreter loops, the one global +0x1C8 picks. Either way it
  counts the call in +0x94 and raises an error past 0x80 nested calls.
- **The protected runner**, `run(L, f, a, b)`, calls `f(L, a, b, 0)` with +0x90 counted up around
  the call, and returns 0 when `f` returns. LEAD: it catches the exception `luaD_throw` throws; its
  handler was not read.
- **`luaD_throw`** sets the status to 0xFFFFFE0C. While a protected call is under way (+0x90 is
  non-zero) it throws a C++ exception (`_CxxThrowException`, then `int3`). Otherwise it calls the
  panic function at global +0x588, if one is set, then jumps to the panic report. The report
  prints the error message through global +0x5A0 (LEAD: then a traceback) and ends in `int3`, with
  no path to its return. So no error path returns, and MSVC's `int3` after a call marks one.

## What the frequent helpers make and read

`sdkgen/luaforms.py` reads these from the code; `tests/test_luaforms.py` pins them, and
`data/<build>/lua_helpers.json` gives each helper's address on each build.

- **Type predicates**, functions of (L, index), return 1 or 0: one is 1 for a table or a struct
  (tags 5 and 12), one for nil, one for a userdata (tags 2 and 7). sdkgen runs each candidate on
  its emulator (`sdkgen/emulate.py`) once per tag, and once with no slot at the index; `lua_type`,
  which returns the tag itself, is not one.
- **A record reference** is a table, or a struct, whose fields 1 and 2 hold a database record's
  pair as light userdata: `[[record + 0x18] + 0x50]` (0 when `[record + 0x18]` is null), and
  `[record + 4]` when bit 1 of `[record + 1]` is set (else 0). A new one gets the metatable
  `WBRecordMT`, made on first use with
  `__tostring` and `__eq`; one already made for the same pair is pushed again. The struct fetch
  reads one back: a table or a struct is read, nil gives a zero pair, and anything else raises a
  type error. It returns the matching 40-byte record of the descriptor the handler passes (keyed by
  the dword at +4), or null.
- **A script object** is a full userdata (tag 7) whose payload, at +0x20 of the userdata object, is
  a C++ wrapper holding the engine object's id (`[object + 0x38]`). A two-level table indexed by
  that id caches it; a cached value is pushed again when it is a userdata whose wrapper still
  returns the same engine object. A null engine object, or one the handler's named class does not
  take (LEAD: the class match), is pushed as the field `None` of that class (or of `GameBase`).
- **A script list** is what the global `WBLinkedList.New` returns, required to be a table or a
  struct (anything else faults on a store to address 0); the list push calls its `Insert` with the
  script object of each element's engine object.
- **A formatted string** is pushed by `lua_pushfstring`, which formats into a buffer on its stack,
  then hashes and interns the text as `lua_pushlstring` does.

## The script classes' metatables

Each script class has a table in the registry under its name, its metatable, which its registration
makes and fills (read by `sdkgen/registry.py`, which walks every registration):

- **The class registration**, `register(L, name, base, alias, methods)`, builds a guard inline (the
  count at the frame's +0 and the same count at +4: it leaves the stack as it found it). It makes the
  table with `luaL_newmetatable(name)` (which pushes the registry's entry, or a new table it first
  stores there; when the entry already exists the registration pops it and stops), registers the
  methods (`luaL_register(L, NULL, methods)`, an array of name and function pairs that ends in two
  nulls), gives the table the base's table as its metatable when the base's name is not empty, sets
  `__typeof`, `__gc`, `__eq` and `__tostring` to the globals `WBUserDataIsType`,
  `WBUserDataDestroy`, `WBUserDataCompare` and `WBUserDataToString`, sets `__index` to the table
  itself and `__classtype` to the name, and sets the table as the global of the class's name. When
  the alias differs from the name, the alias's global is set to the name (the string, not the
  table). LEAD: the method registration (`luaI_openlib`) was not read in detail, and the call that
  sets the metatable is `lua_setmetatable` by its shape and use; their effect on the stack is the
  guard's.
- **None**: each object class's registration then makes a script object with no engine object (the
  userdata maker: a full userdata of 0x78 bytes, tag 7, given the class's metatable) and jumps to the
  None store helper, `store(L, name)`: `luaL_newmetatable(name)`, `lua_pushvalue(-2)`,
  `lua_setfield(-2, "None")`, then two slots popped. So the class table's `None` is that userdata.
  ParticleSurface's registration does the same inline. Each record class's registration copies its
  name into a buffer (the string append, through the C runtime's `strncat_s`), makes the metatable
  under that name, and stores the global `WBNullRecord` (a record reference, made on first use) at
  its `None`.
- **Reading None**: a cast that refuses its object calls a None reader, `none(L, name)`:
  `luaL_getmetatable(name)` (`lua_getfield` of the registry), GameBase's when that is not a table,
  `lua_getfield(-1, "None")`, then `lua_remove(-2)`. The object pushes read it the same way.
  ParticleSurface's reader inlines its registry lookup: the VM's table read, whose fast path (the
  table's hash nodes, then its metatable's `__index`) is copied into the function, falling back to
  the VM's own access function.
- **Writing a slot**: `lua_setfield(L, i, k)` grows the stack when it must (the stack's
  reallocation, which moves every slot to a new stack and keeps the top at its index), pushes the
  key, moves it below the value (`lua_insert(L, -2)`), and jumps to `lua_settable(L, i')`, which
  hands the table's slot, the key's and the value's to the VM's table store, then pops both.

## Running a text of a mod's

Read on 2026-12-24 (roadmap 3.22). `data/<build>/lua.json` has every address of this section, found again on each generation by `sdkgen/gamelua.py`
and `sdkgen/scriptapi.py`, and `tests/test_gamelua.py` holds it to both exes.

- **The compiler is there.** `loadstring` calls `load(L, options, text, size, name)`, with the options at global +0x560, and `pcall` calls `call(L, arguments, results, error function)`. Both return 0 where it went well, and
  leave the error's text on the stack where it did not. At every start the game hands the same two a text of its own, some 4 KB that define `WBLinkedList` and a few helpers.
- **One state.** The game makes one Lua state as it starts and keeps it in its script manager: `[[[global] + 0x6CE8] + 0x58]`.
- **What it registers.** One function registers a class (`register(L, name, base, alias, functions)`), one a library, one the table of a category's records, one a global function; `functions` is an array of `{name, function}` that ends in two
  nulls. A library's functions are called with a colon too, for each handler counts the value before the colon as its first argument.
- **An object** is a userdata whose C++ object begins with one table (`Lua:Handle`), the same for all classes; it tells an object from a file, which is a userdata of Lua's own. The class's `None` is one too, and leads to no object.
- **A record** is a table with the record's name's hash and its category's; the game looks it up each time it is handed over.
- **`type(v)`** pushes a text the state copied as it was made, from texts that one of the exe's static initializers builds. A program that runs this code without the exe's start-up code gets empty texts.
- **A push does not make the stack longer.** Whoever pushes asks for room first: [L + 0x58] is the stack's end.

## What a static walk cannot settle

Two calls are taken on trust, and `sdkgen/luastack.py` names both as PREMISE:

- The VM's table access: the one call in `lua_gettable`, and the one in `lua_getfield`, that is
  given a stack-frame result buffer and the Lua state. Each calls its own VM function, and both
  reach the call routine within three calls (LEAD: to run a metamethod), so they can run any code.
  Inside a Lua C API entry, that call shape is counted as leaving the top where it found it. The
  handler control tests it on every handler whose effect is determined.
- The GC hook gets the main Lua state as its userdata, so a hook could reach the stack. Its call is
  counted as leaving the top alone. In the game's own state there is no hook (above), so the call
  is never made.
- The VM's table store: the one call in `lua_settable`, given the Lua state and the addresses of the
  two slots below the top (the key, then the value). Through `__newindex` it can run any code; inside
  a Lua C API entry it is counted as leaving the top where it found it, and storing the value at
  the key in the table whose slot it is given.
- A collection step, a call given the GC state (`[L + 0x10] + 0x58`) and the Lua state: the
  collector can run finalizers through the call routine; it is counted as leaving the top alone.
- An inlined copy of the VM's table read reads what the VM's read reads: where a value read through
  a table's own memory is stored over a key on one path and the VM's table access stores its value
  there on another, both are that table's field (ParticleSurface's registry lookups).
- The C runtime's `strncat_s` appends as it is documented to (an import: its name is all the exe
  holds of it).
- A class's `None` holds what its registration stores: the class table is also the global of the
  class's name, so a script can replace it, and a name stored into memory as C++ data is not
  followed (`sdkgen/registry.py` lists every reference to the text "None" by where it goes).

## Functions

| Role | Steam | GOG |
| --- | --- | --- |
| `luaL_checktype` | 0x564AF0 | 0x5667A0 |
| `lua_type` | 0x564B2C | 0x5667DC |
| type-error function (never returns) | 0x1D0AD68 | 0x1D25748 |
| `lua_toboolean` | 0x564F70 | 0x566C20 |
| `lua_tointeger` (int32 in eax) | 0x5650F0 | 0x566DA0 |
| `lua_tonumber` (float in xmm0) | 0x7B6E78 | 0x7B1B68 |
| number core (slot to float) | 0x1170D70 | 0x11A8658 |
| string check (reports "string") | 0x5643E4 | 0x566094 |
| `lua_tolstring` (entry) | 0x564708 | 0x5663B8 |
| `lua_tolstring` core | 0x5647B4 | 0x566464 |
| `lua_gettable` | 0x40894C | 0x43547C |
| `lua_getfield` | 0x4081E4 | 0x434D14 |
| `lua_pushstring` | 0x4082D8 | 0x434E08 |
| `lua_pushlstring` | 0x408300 | 0x434E30 |
| string interning (wrapper) | 0x4085FC | 0x43512C |
| string interning | 0x408620 | 0x435150 |
| string creator | 0x406098 | 0x432B78 |
| string table growth | 0x1D0900C | 0x1D239EC |
| object allocator | 0x567284 | 0x568F34 |
| GC trigger | 0x567318 | 0x568FC8 |
| GC run (consults the hook) | 0x1D1CFA4 | 0x1D37764 |
| GC step | 0x565B98 | 0x567848 |
| GC initialiser | 0x1D0C79C | 0x1D270D0 |
| the GC initialiser's hook (returns 1) | 0x7FB1B0 | 0x7F6F30 |
| state constructor | 0x1D0A294 | 0x1D24C74 |
| state constructor (thunk) | 0x1D098C0 | 0x1D242A0 |
| settings defaults | 0x1D0173C | 0x1D1C148 |
| the game's state creator | 0x1CFE890 | 0x1D1929C |
| call routine | 0x406C94 | 0x433774 |
| interpreter loops 0, 1 and 2 | 0x1D88000, 0x1D8B378, 0x1D8E188 | 0x1DA1000, 0x1DA4378, 0x1DA7188 |
| protected runner | 0x4064EC | 0x432FCC |
| `luaD_throw` | 0x1D0A230 | 0x1D24C10 |
| panic report (ends in `int3`) | 0x1D09138 | 0x1D23B18 |
| argument check (builds the handler's guard) | 0x500930 | 0x22EC5C |
| guard constructor | 0x407FC0 | 0x434AD8 |
| guard destructor | 0x407F68 | 0x434A80 |
| struct pair filler (struct fetch) | 0x407FF8 | 0x434B10 |
| record lookup (binary search, 40-byte records) | 0x278540 | 0x2B5AE0 |
| `lua_setfield` | 0x5632E4 | 0x564FA4 |
| `lua_settable` | 0x563364 | 0x565024 |
| the VM's table store | 0x564E30 | 0x566AE0 |
| the stack's reallocation | 0x55C8A4 | 0x55E664 |
| `lua_insert` | 0x563288 | 0x564F48 |
| `luaL_newmetatable` | 0x4FF3FC | 0x551278 |
| `lua_pushvalue` | 0x40878C | 0x4352BC |
| None store helper | 0x1CFF73C | 0x1D1A148 |
| record class registration | 0x1CFF2E4 | 0x1D19CF0 |
| class registration | 0x1CFF130 | 0x1D19B3C |
| userdata maker (wrapper) | 0x406178 | 0x432C58 |
| userdata maker | 0xF778A0 | 0xF99CA0 |
| string append (strncat_s) | 0x1203974 | 0x1230328 |

The helpers the handlers call (fetches, casts, pushes) are in `data/<build>/lua_helpers.json`.
