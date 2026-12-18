# SPDX-License-Identifier: MIT
"""Mutants for the class table, the tables' readers, naming, the headers and the CI tools (roadmap
0.1, 1.1)."""

from .paths import STEAM

MUTANTS = [
    ("ABI register rule (forget rcx at calls)", "sdkgen/vtables.py",
     'this.discard("rax")\n                    lea.pop("rax", None)',
     'for r in ("rax", "rcx", "rdx", "r8", "r9", "r10", "r11"):\n'
     '                        this.discard(r)\n'
     '                        lea.pop(r, None)',
     ["tests/test_vtables.py"], False, STEAM),
    ("virtual names shifted by one", "sdkgen/emit_cpp.py",
     'void Unk_{slot:03X}(){tail}"', 'void Unk_{slot + 1:03X}(){tail}"',
     ["tests/test_emit_compile.py", "-k", "slot"], True, None),
    ("unknown slots carry no marker", "sdkgen/emit_cpp.py",
     'return f"SOW_UNKNOWN_SLOT {virt}void Unk_', 'return f"{virt}void Unk_',
     ["tests/test_emit_compile.py", "-k", "unknown_slot"], True, None),
    # CCharacter's 0x61 / 0x62 (TutorialGameplayShow / Hide): the four fixed
    # probes of test_virtual_slot_lands_where_the_table_says never look there.
    ("two named slots swapped", "sdkgen/emit_cpp.py",
     "v = vnames.get(i)", "v = vnames.get({0x61: 0x62, 0x62: 0x61}.get(i, i))",
     ["tests/test_emit_compile.py", "-k", "every_named_slot"], True, None),
    ("self = first cast instead of last", "sdkgen/bindings.py",
     "at, t = max(casts)", "at, t = min(casts)",
     ["tests/test_bindings.py", "-k", "not only_touches_one_field"], False, STEAM),
    ("accessor rule ignores argument/result counts", "sdkgen/derive.py",
     'if (b["lua_args"], b["lua_results"]) != want:', 'if False:',
     ["tests/test_derive.py"], False, None),
    ("proofs never checked", "sdkgen/facts.py",
     '    errs = []\n    for p in m.get("proof") or []:',
     '    errs = []\n    for p in []:',
     ["tests/test_facts.py"], False, None),
    ("a name may repeat along an inheritance line", "sdkgen/derive.py",
     "if any(name in used[x] for x in line):", "if False:",
     ["tests/test_derive.py"], False, None),
    ("returns not compared with the declared result count", "sdkgen/catalog.py",
     'if rets != {b["lua_results"]}:', "if False:",
     ["tests/test_bindings.py", "-k", "not only_touches_one_field"], False, STEAM),
    ("skip check: a skip the list does not name passes", "tools/check_skips.py",
     'out.append(f"skipped, but not listed: {node}: {reason}")', "pass",
     ["tests/test_ci_tools.py", "-k", "skips"], False, None),
    ("skip check: a listed skip for another reason passes", "tools/check_skips.py",
     "elif build not in reason:", "elif False:",
     ["tests/test_ci_tools.py", "-k", "skips"], False, None),
    ("skip check: a listed test may skip with its exe here", "tools/check_skips.py",
     "elif build in available:", "elif False:",
     ["tests/test_ci_tools.py", "-k", "skips"], False, None),
    ("skip check: a listed test that runs without its exe passes", "tools/check_skips.py",
     "elif build is not None and build not in available:", "elif False:",
     ["tests/test_ci_tools.py", "-k", "skips"], False, None),
    ("skip check: a listed test that never ran passes", "tools/check_skips.py",
     "for node in sorted(set(listed) - set(outcomes)):", "for node in []:",
     ["tests/test_ci_tools.py", "-k", "skips"], False, None),
    ("mutation check: a pytest error counts as a kill", "tools/mutation_check.py",
     'if rc == 1:\n        return "killed"', 'if rc != 0:\n        return "killed"',
     ["tests/test_ci_tools.py", "-k", "mutation"], False, None),
    ("mutation check: an all-skipped run passes without a missing exe", "tools/mutation_check.py",
     'if outcome == "not run":\n        if missing:', 'if outcome == "not run":\n        if True:',
     ["tests/test_ci_tools.py", "-k", "mutation"], False, None),
]
