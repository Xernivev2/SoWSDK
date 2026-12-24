# The game's Lua

Shadow of War runs its level scripts in Lua, and the compiler is still in the exe: a mod can hand it a text, and the text can
call everything the game's own scripts call. `library/` lists all of it, read from the exe by `sdkgen` (Steam and GOG have
the same): 130 script classes, 17 libraries, 1,604 functions with what they take and return, and the 200 tables of the database's
records. The files hold no code of the game's. They are descriptions for you and for your editor.

To run a script, use [`examples/lua_mod`](../examples/lua_mod). To call Lua from C++, include `sow/lua.hpp`.

## Let your editor help

With Visual Studio Code and its extension *Lua* (by sumneko), open the folder `examples/lua_mod`: its `.luarc.json` leads to
`library/`, so names complete themselves, and a call with the wrong arguments is marked. For a folder of your own, copy that
file and set `workspace.library` to where `library/` lies.

## How to call things

**With a colon, always**, on libraries too:

```lua
local Player = System:GetPlayer()
Player:SetVisible(false)
```

**What is not there is `None`, not `nil`.** Every class has one. Ask before you use what a function gives you:

```lua
if Player ~= GameBase.None then ... end
```

**Records come from their table, by name:**

```lua
Player:ApplyBuff(DBCombatBuff["the buff's name"])
```

`library/_records.lua` says which category each table has. Which names a category has is in the game's files, not in its exe:
`Mod.List("Combat/Buffs")` of the example mod writes them to a file.

**A list is good for one frame.** Ask for it again in the next one. It counts from 0, but `WBObjectPair` counts from 1:

```lua
for i, Object in WBObjectPair(System:GetObjectsWithTag("a tag")) do ... end
```

**A number is a float of 4 bytes:** whole numbers are exact up to 16,777,216.

## What the descriptions say, and what they do not

- The exe has no names for arguments. The ones here are made from their types (`flag`, `count`, `object`, `combatBuff`).
- *not used by the shipped game* means that the function takes the argument and drops it. The `GameConsole` functions that
  print are of this kind: they show nothing.
- *not known* means that the arguments could not be read: 5 functions.
- A function that is listed need not work everywhere: many need a level, a quest or an object in a certain state.
