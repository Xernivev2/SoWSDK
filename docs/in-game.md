# What has been run in the game

Everything in the SDK is read from the exe on disk and tested without the game. This page says what has also been seen to
work in the running game: which build, what was done, what happened. A fact of this page is IN-GAME CONFIRMED on the build
named, and on no other.

If you run something of the SDK's, please open an issue with your log: what worked is as useful as what did not.

## 2026-12-24, Steam 1.21

A mod built with the SDK's headers, loaded as a plain DLL into a running game with a save, wrote a log and showed a panel.
The user who ran it reported what they saw.

| What of the SDK | What was done | What happened |
| --- | --- | --- |
| `sow::Init`, `sow::BuildName` | called once from the mod's thread | it knew the build |
| `sow::script::System::GetPlayer`, through the address library, and `sow::Cast<sow::CPlayerObj>` | called on the game's thread, several times a second | the player each time, after another level was loaded too |
| `BaseClass::m_vPos`, `CCharacter::m_pCombat` with `m_fHealth` and `m_fHealthMax` | read as the player moved | the position followed the player; health 736 of 736 |
| `sow::saved::GetFactionMgr`, its pools, `FactionMember::m_szName`, `m_nXPLevel`, `HasFlag` | all captains counted | 551 captains, 255 dead, 188 the player's, the strongest of level 84 |
| `BaseClass::m_fScale`, by the engine's own function that sets it (Steam `0x402810`, `(this, float)`) | set to 2, 0.5 and 1 | the player was a giant, then small, then as before; the game never set it back; the body's middle rose and sank with it |
| `CCharacter::TeleportToPoint`, slot 0x6E, with its three floats | called twice with the player's own position and 2,000 units more height | the player stood 4,000 units up, fell to the ground, and lost no health |
| `GameBase::SetVisible`, slot 0x18 | called 11 times | the player disappeared, as the user who ran it says; no fault |
| A hook on the messages of the window's thread, as `examples/common/game_thread.hpp` sets it | the mod's calls of the game's functions made there | no fault in some minutes of play |

What the run also showed:

- **A unit is about a centimeter, and y points up.** At scale 2 the middle of the player's body lay 104 units higher and at 0.5 52 units lower, so the
  player is some 208 units tall.
- **`m_vPos` of a character is the middle of the body**, not the feet.
- **A captain's name is Windows-1252 text.** Convert it (code page 1252) before you show it with a function that takes UTF-8.

## Not yet tried in the game

- Anything on GOG.
- The database's records (`sow/db/`): finding one, reading one, changing one.
- The game's Lua (`sow/lua.hpp`, `examples/lua_mod`): the game's own Lua code has been run outside the game, with all of its classes registered.
- The engine's interfaces (`sow/engine/`).
- `examples/first_mod` and `examples/lua_mod` themselves.
