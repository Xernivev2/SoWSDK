# A first mod

`first_mod.cpp` is a whole mod for Middle-earth: Shadow of War, some 160 lines with its comments: a DLL that

- finds out which build of the game it is in (Steam or GOG, version 1.21);
- waits until the game has loaded its database, and writes down how much it holds and what the player's movement
  records say;
- waits until there is a player, and writes down where they are and how much health they have, once a second, ten times;
- writes down the captains the Nemesis System knows, with their level and tribe, whom they serve, and which are dead or
  the player's;
- sets the player's speed in the loaded database, but only if you ask it to.

It writes to `first_mod.log`, beside the DLL. It hooks nothing, and changes no file of the game.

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
player movement ...: speed ..., fall damage from ... to ...
player at ..., ..., ..., health ... of ...
captain ...: level ..., tribe ..., serves ...
captains: ... in ... pools
done
```

`a build of the game the SDK does not know` means that your exe is not one the SDK was made from; the mod then does nothing.

To change something, put a file `first_mod.txt` with a number from 0.5 to 3 beside the DLL before you start the game. The
mod sets it as `BaseSpeedMultiplier` in the player's movement records. The change is to what the game has loaded: it is
gone when the game ends. Whether the game reads the number again after it has made the player is not known yet; if nothing
changes at once, load a save.

**Not run in the game yet.** The mod is built and run by the SDK's tests in a program that stands in for the game, with a
made-up database at the addresses of the real one (`tests/test_example.py`). If you run it, please open an issue with your log.

## Make it yours

- The settings a record has are in `include/sow/db/`: `Client.hpp` for the player, `Combat.hpp`, `Inventory.hpp`, `AI.hpp`.
  Each `Get` and `Set` is named as the game's developers named the setting.
- `sow::db::Find<T>("Name")` gives one record, `sow::db::ForEach<T>` all of a type. The log can tell you the names: write
  each record's `RecordName()`.
- What the game remembers and saves is in `include/sow/saved.hpp`: a captain's role, personality, scars, events, gear and
  looks, what is true of them (`HasFlag(sow::EFactionMemberFlags::Spy)`), the state of the quests, what the player carries.
  `sow::saved::GetFactionMember(pNpc)` gives what it remembers of a character you meet, `GetBoss` the captain another serves.
- `sow::Cast<sow::NPC>(object)` tells what an object is before you read its members.
- A Get, a Set and a read of a member are plain memory accesses from the mod's own thread. That does for a first look;
  a mod that changes the game as it runs should do so on the game's thread, from a function of the game it hooks.
