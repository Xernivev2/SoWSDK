# A mod in Lua

`lua_mod.dll` runs a text file, `lua_mod.lua`, in the game's own Lua, and runs it again each time you save it. You build
the DLL once; after that a mod is a text you write in any editor while the game runs.

The script can call what the game's own scripts call: 130 classes and 1,604 functions (`System`, `NPC`, `FortAssaultMgr`,
`WeatherObject` ...), and take any of 200 kinds of records from the game's database. They are all listed in
[`lua/library/`](../../lua/library), and [`lua/README.md`](../../lua/README.md) says how to use them.

## Build it

You need Visual Studio 2022 or newer with "Desktop development with C++", and this repository.

```
cmake -S examples/lua_mod -B build -A x64
cmake --build build --config Release
```

The mod is `build/Release/lua_mod.dll`. (In Visual Studio: *File, Open, Folder*, then the x64 Release configuration.)

## Run it

1. Copy `lua_mod.lua` beside `lua_mod.dll`.
2. Load the DLL with the loader you trust that loads a plain DLL into the game. Play offline.
3. Read `lua_mod.log`, which the mod writes beside the DLL:

   ```
   build: steam-1.21
   hello from the game's own Lua
   lua_mod.lua ran
   CPlayerObj has ... health of ...
   ```

4. Change `lua_mod.lua` and save it. It runs at once. Where it is wrong, the log says why and in which line:

   ```
   lua_mod.lua failed: lua_mod.lua:3: attempt to index a nil value
   ```

What the mod itself gives a script:

| Function | What it does |
|---|---|
| `Mod.Log(...)` | writes a line to the log: texts, numbers, true and false, an object's class, a record's name |
| `Mod.List("Quest/Quests")` | writes the names of all records of a category there, and returns how many it has |
| `Mod.Update` | a function the script puts here is called ten times a second, until it fails or the file is saved again |

A script that has run is not undone when you save another: what it changed in the game stays until the game loads it anew.
A function of the game's that is given something it cannot use may crash the game, as it would in one of its own scripts.

**Not run in the game yet.** The mod has been run outside the game, with the game's real Lua and all of its classes. If you
run it, please open an issue with your log.

## Make it yours

- To add functions of your own in C++, add them to `kFunctions` in `lua_mod.cpp`: each takes its arguments from the stack and
  returns how many results it pushed (`include/sow/lua.hpp`).
- `examples/common/game_thread.hpp` runs a function on the game's own thread. Any mod can use it: calls of the game's
  functions, and changes to what it holds, belong there.
