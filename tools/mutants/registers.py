# SPDX-License-Identifier: MIT
"""Mutants for the value walk's reading of what a call changes (roadmap 3.4: sdkgen/registers.py,
used by sdkgen/globalobj.py; tests/test_registers.py)."""

RG = "tests/test_registers.py"

MUTANTS = [
    ("values: a call keeps no register", "sdkgen/globalobj.py",
     '''                if changed is None or r == "rax" or r in changed:''',
     '''                if True:''',
     [RG, "-k", "keeps_what_a_call_leaves"], False, None),
    ("values: a call keeps a register its callee writes", "sdkgen/globalobj.py",
     '''                if changed is None or r == "rax" or r in changed:''',
     '''                if changed is None or r == "rax":''',
     [RG, "-k", "keeps_what_a_call_leaves"], False, None),
    ("values: a call through a pointer keeps registers", "sdkgen/globalobj.py",
     '''            changed = clobbers(self.r, self.base, self.fg, self.ends, self._clobbers, t) if t is not None else None''',
     '''            changed = clobbers(self.r, self.base, self.fg, self.ends, self._clobbers, t) if t is not None else frozenset()''',
     [RG, "-k", "keeps_what_a_call_leaves"], False, None),
]
