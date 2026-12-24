# A first mod

`first_mod.cpp` is a whole mod for Middle-earth: Shadow of War, some 180 lines with its comments: a DLL that

- finds out which build of the game it is in (Steam or GOG, version 1.21);
- waits until the game has loaded its database, and writes down how much it holds and what the player's movement
  records say;
- waits until there is a player, and writes down where they are and how much health they have, once a second, ten times;
- writes down the captains the Nemesis System knows, with their level and tribe, whom they serve, and which are dead or
  the player's;
- throws the player into the air, but only if you ask it to.

It writes to `first_mod.log`, beside the DLL. It changes no code and no file of the game. All of it happens on the game's own thread, once a second:
`../common/game_thread.hpp` asks Windows to call the mod when that thread takes a message.

## Build it

You need Visual Studio 2022 or newer with "Desktop development with C++", and this repository.

- In Visual Studio: *File, Open, Folder*, and choose `examples/first_mod`. Pick the x64 Release configuration and build.
- On a command line with CMake, in the repository's folder:

  ```
  cmake -S examples/first_mod -B build -A x64
  cmake --build build --config Release
  ```

  The mod is `build/Release/first_mod.dll`.

## Run it

SoWSDK does not load mods: use the loader you trust that loads a plain DLL into the game. Play offline. Then read
`first_mod.log`:

```
build: steam-1.21
database: ... categories, ... records, ... of a known type
player movement ...: fall damage from ... to ...
player at ..., ..., ..., health ... of ...
thrown ... meters up
captain ...: level ..., tribe ..., serves ...
captains: ... in ... pools
done
```

`a build of the game the SDK does not know` means that your exe is not one the SDK was made from; the mod then does nothing.

To change something, put a file `first_mod.txt` with a number from 1 to 40 beside the DLL before you start the game: the player is
thrown that many meters into the air, once, as soon as there is one. Load your save in the open.

**This mod has not been run in the game yet**, but another one has that finds the player, throws them 20 meters up and reads the captains in the same way:
[docs/in-game.md](../../docs/in-game.md) says what happened (they lost no health). The SDK's tests build this one and run it in a program that stands in for the
game, with a made-up database at the addresses of the real one (`tests/test_example.py`). If you run it, please open an issue with your log.

## Make it yours

- The settings a record has are in `include/sow/db/`: `Client.hpp` for the player, `Combat.hpp`, `Inventory.hpp`, `AI.hpp`.
  Each `Get` and `Set` is named as the game's developers named the setting.
- `sow::db::Find<T>("Name")` gives one record, `sow::db::ForEach<T>` all of a type. The log can tell you the names: write
  each record's `RecordName()`.
- What the game remembers and saves is in `include/sow/saved.hpp`: a captain's role, personality, scars, events, gear and
  looks, what is true of them (`HasFlag(sow::EFactionMemberFlags::Spy)`), the state of the quests, what the player carries.
  `sow::saved::GetFactionMember(pNpc)` gives what it remembers of a character you meet, `GetBoss` the captain another serves.
- `sow::Cast<sow::NPC>(object)` tells what an object is before you read its members.
- What reads or changes the game belongs on the game's own thread: in `Work`, or in what it calls. The mod's thread (`Run`) only waits.
- For a mod without C++, see [examples/lua_mod](../lua_mod/README.md): the game's own Lua, from a text file.
