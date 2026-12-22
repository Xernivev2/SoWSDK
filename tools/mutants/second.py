# SPDX-License-Identifier: MIT
"""Mutants for the tables classes store: at this + offset, objects built in place and second tables,
declared as table pointers (roadmap 3.1; sdkgen/methods.py, census.py, derive.py and the inner
objects globalobj reads for them); and the constructors behind a thunk (roadmap 3.2, vtables.py)."""

MT = "tests/test_methods.py"
CE = "tests/test_census.py"
DE = "tests/test_derive.py"

MUTANTS = [
    # roadmap 3.2: the two classes without a table
    ("vtables: a branch taken with this in rcx is not followed", "sdkgen/vtables.py",
     "                calls.append(ops[0].imm - base)\n                continue\n            if m in (\"call\", \"jmp\"):",
     "                continue\n            if m in (\"call\", \"jmp\"):",
     ["tests/test_vtables.py", "-k", "thunk_is_followed"], False, "steam-1.21"),
    ("vtables: a deleting destructor past slot 0 is the table's", "sdkgen/vtables.py",
     "            if i and self._deleting(tgt):\n                return slots, \"next_destructor\"",
     "            if False:\n                return slots, \"next_destructor\"",
     ["tests/test_vtables.py", "-k", "another_destructor_begins"], False, "steam-1.21"),
    ("second: a table no census holds is no table", "sdkgen/methods.py",
     '                if off > 0 and v and v[0] == "rip" and (v[1] in self.tables or self.slot_count(v[1]) > 0):',
     '                if off > 0 and v and v[0] == "rip" and v[1] in self.tables:',
     [MT, "-k", "stored_inside_this"], False, None),
    ("second: a store through an inner object's address is no place", "sdkgen/methods.py",
     '                off = disp if at == ("this", f) else at[2] + disp if at and at[0] == "inner" and at[1] == f else 0',
     '                off = disp if at == ("this", f) else 0',
     [MT, "-k", "stored_inside_this"], False, None),
    ("second: a second table reads as a census class's", "sdkgen/methods.py",
     '        return {"table": f"{x:#x}", "kind": "second", "slots": slot_count(x)}',
     '        return {"table": f"{x:#x}", "kind": "unnamed", "slots": slot_count(x)}',
     [MT, "-k", "stored_inside_this"], False, None),
    ("second: add makes no address inside this", "sdkgen/globalobj.py",
     '                if v and v[0] in ("this", "inner"):', "                if False:",
     [MT, "-k", "stored_inside_this"], False, None),
    ("second: an address further inside an inner object is none", "sdkgen/globalobj.py",
     '                elif inner and v and v[0] == "inner" and src.mem.disp >= 0 and ops[0].size == 8:',
     "                elif False:",
     [MT, "-k", "stored_inside_this"], False, None),
    ("second: code holds a table", "sdkgen/census.py",
     "        if sec is None or sec.executable:\n            return []\n        vt, lea = self._reader()",
     "        if sec is None:\n            return []\n        vt, lea = self._reader()",
     [CE, "-k", "how_many"], False, None),
    ("second: a base's part is declared on the class storing it", "sdkgen/derive.py",
     '        owner = owner_of_field(classes, r["class"], off, has_vptr)',
     '        owner = r["class"] if off < classes[r["class"]]["size"] else None',
     [DE, "-k", "table_pointer"], False, None),
    ("second: a second table reads as an object built in place", "sdkgen/derive.py",
     '            "note": "the class\'s second table (a second base\'s part)" if second else',
     '            "note": "the table of an object built in place here" if second else',
     [DE, "-k", "table_pointer"], False, None),
]
