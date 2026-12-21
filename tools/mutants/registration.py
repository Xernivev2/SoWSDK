# SPDX-License-Identifier: MIT
"""Mutants for the engine's class list (roadmap 3.7: sdkgen/registration.py; tests/test_registration.py)."""

RG = "tests/test_registration.py"

MUTANTS = [
    ("registration: the last run of slots is the list", "sdkgen/registration.py",
     "        if len(run) > len(best):", "        if True:",
     [RG, "-k", "the_class_list and not steam and not gog"], False, None),
    ("registration: slots need not be consecutive", "sdkgen/registration.py",
     "        run = run + [s] if run and s - run[-1] == 8 else [s]", "        run = run + [s]",
     [RG, "-k", "the_class_list and not steam and not gog"], False, None),
    ("registration: a register changed before the store still stores the record", "sdkgen/registration.py",
     "        if name in {_norm(i.reg_name(w)) for w in written} or i.mnemonic in (\"call\", \"ret\") \\",
     "        if False or i.mnemonic in (\"call\", \"ret\") \\",
     [RG, "-k", "the_class_list and not steam and not gog"], False, None),
    ("registration: a pointer in data is no reference", "sdkgen/registration.py",
     "bool(refs.get(r) or ptrs.get(r))", "bool(refs.get(r))",
     [RG, "-k", "the_class_list and not steam and not gog"], False, None),
    ("registration: the header does not say whether a class is registered", "sdkgen/emit_cpp.py",
     "    ] + ([f\"  registered: entry {reg} of the engine's class list\"] if isinstance(reg, int) else",
     "    ] + ([] if isinstance(reg, int) else",
     [RG, "-k", "header_says"], False, None),
    ("registration: the builds' class lists are not compared", "sdkgen/catalog.py",
     '    fields = ("parent", "size", "flags", "abstract", "create_hook", "unknown30", "registered")',
     '    fields = ("parent", "size", "flags", "abstract", "create_hook", "unknown30")',
     ["tests/test_guard_compare.py", "-k", "catches_each_field"], False, None),
]
