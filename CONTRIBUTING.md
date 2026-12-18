# Contributing

Thank you for helping. The SDK is only as good as the evidence behind each name, so the rules
are about evidence.

## Naming a member

1. Find the Lua methods that touch it: `data/steam-1.21/bindings.json`, or the comment beside the
   padding in the class's header.
2. Add it to `facts/members.json` with `offset`, `name`, `type`, `status`, `evidence` and `proof`.
3. Run `python -m sdkgen headers` and `python -m pytest`. The generator re-checks every proof
   against the exe and refuses a member outside its class's bytes, overlapping another, or
   misaligned.
4. Commit the regenerated `include/` and `data/` with the entry: CI regenerates them and fails on
   any difference.

Not ready for a pull request? Open a "Name a member" issue: it asks for the same fields.

Use LithTech naming: `m_` and a type prefix (`p` pointer, `f` float, `n` integer, `b` flag,
`v` LTVector, `r` LTRotation), then the name in PascalCase.

## Naming a virtual function

The exe names no slot beyond the 56 its Lua bindings prove (roadmap 1.6), so a new name comes from
the game: what calling or hooking the slot does.

1. Find the slot: an `Unk_` declaration under "first declared on this class" in the class's
   header (`Unk_022` is slot 0x22).
2. Add it to `facts/slots.json` under that class, with `slot`, `name`, `status`, `evidence` (what
   you hooked or called, on which objects, and what the game did) and `by`.
3. Run `python -m sdkgen headers` and `python -m pytest`. The generator refuses a slot the class
   does not first declare, a name already used on its inheritance line or a class's name there,
   and a name other than the one a Lua binding proves for that slot.
4. Commit the regenerated `include/` and `data/` with the entry.

An IN-GAME CONFIRMED name is declared `SOW_CONFIRMED_NAME`: calling it warns until its signature is
proven. Not ready for a pull request? Open a "Name a virtual function" issue.

## Status words

- **MEASURED**: read and proven, with the proof cited. Becomes C++.
- **IN-GAME CONFIRMED**: seen working in the game. Becomes C++.
- **LEAD** / **GUESS**: written as a comment only. Say what would prove it.

## Changing the generator

- Every rule needs a test that fails when the rule is broken. Add the rule's mutant to
  `tools/mutants/` (the module for its part of the roadmap) and confirm
  `python tools/mutation_check.py` kills it.
- Steam and GOG must still agree (`python -m sdkgen compare`).
- CI has no game exe. A test that reads one skips there, so list it in `tests/exe_tests.txt`
  (`python tools/check_skips.py` fails on any skip the list does not name). Commit the regenerated
  `include/` and `data/` with the change: CI regenerates them and fails on any difference.
- Never commit game files, game code bytes or game assets. Addresses, offsets and names are fine.

## Style

American spelling. No emojis in code, comments, commits or docs.
