# SPDX-License-Identifier: MIT
"""Mutants for the slot names people confirm in game (roadmap 1.6: facts/slots.json, checked by
sdkgen/facts.py's check_slots and declared by sdkgen/emit_cpp.py; tests/test_facts.py)."""

FA = "tests/test_facts.py"

MUTANTS = [
    ("names: a slot another class declares takes the name", "sdkgen/facts.py",
     "            if slot not in plan.get(cls, range(0)):", "            if False:",
     [FA, "-k", "does_not_hold"], False, None),
    ("names: Unk_ is a name", "sdkgen/facts.py",
     '            if not _NAME.match(name) or name.startswith("Unk_"):', "            if not _NAME.match(name):",
     [FA, "-k", "does_not_hold"], False, None),
    ("names: a status outside the evidence words is kept", "sdkgen/facts.py",
     "            if status not in PUBLISHED and status not in COMMENT_ONLY:", "            if False:",
     [FA, "-k", "does_not_hold"], False, None),
    ("names: a slot name needs no evidence", "sdkgen/facts.py",
     '            if not str(e.get("evidence", "")).strip():', "            if False:",
     [FA, "-k", "does_not_hold"], False, None),
    ("names: a confirmed name overrides the binding's", "sdkgen/facts.py",
     '            if proved is not None and proved["name"] != name:', "            if False:",
     [FA, "-k", "does_not_hold"], False, None),
    ("names: a class's name names a slot", "sdkgen/facts.py",
     "            if name in ln:", "            if False:",
     [FA, "-k", "does_not_hold"], False, None),
    ("names: a name repeats along a line", "sdkgen/facts.py",
     "            if proved is None and any(name in taken.get(c, set()) for c in ln):", "            if False:",
     [FA, "-k", "does_not_hold"], False, None),
    ("names: a confirmed name leaves the line free", "sdkgen/facts.py",
     "                taken.setdefault(cls, set()).add(name)", "                pass",
     [FA, "-k", "must_differ"], False, None),
    ("names: a confirmed name reads as a binding's", "sdkgen/emit_cpp.py",
     '    if v.get("status"):                                  # a name confirmed in game (facts/slots.json)',
     "    if False:",
     [FA, "-k", "declared_and_a_lead"], False, None),
    ("names: a lead is not written", "sdkgen/emit_cpp.py",
     "                if note:", "                if False:",
     [FA, "-k", "declared_and_a_lead"], False, None),
]
