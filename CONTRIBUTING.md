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

Use LithTech naming: `m_` and a type prefix (`p` pointer, `f` float, `n` integer, `b` flag,
`v` LTVector, `r` LTRotation), then the name in PascalCase.

## Status words

- **MEASURED**: read and proven, with the proof cited. Becomes C++.
- **IN-GAME CONFIRMED**: seen working in the game. Becomes C++.
- **LEAD** / **GUESS**: written as a comment only. Say what would prove it.

## Changing the generator

- Every rule needs a test that fails when the rule is broken. Add the rule to
  `tools/mutation_check.py` and confirm its mutant is killed.
- Steam and GOG must still agree (`python -m sdkgen compare`).
- Never commit game files, game code bytes or game assets. Addresses, offsets and names are fine.

## Style

American spelling. No emojis in code, comments, commits or docs.
