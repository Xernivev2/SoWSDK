# SPDX-License-Identifier: MIT
"""Mutants for the last limits of roadmap 1.3, 1.4 and 1.5, closed before item 1.6: the slot
functions param_reads gave up on, the classes' None, the loop's element, the globals' records
and the parameters' names."""

from .paths import AF, STEAM

MUTANTS = [
    ("reads: a block is walked once per set of written registers", "sdkgen/argcallees.py",
     "            if have is not None:\n"
     "                if have <= written:\n"
     "                    continue                            # no path brings a register unwritten that others wrote\n"
     "                written = have & written",
     "            if have is not None and have == written:\n"
     "                continue",
     [AF, "-k", "branches_in_a_row"], False, None),
    ("loops: a cursor moved by a constant stays at the first element", "sdkgen/argflow.py",
     "            every = None if place in strided or place not in firsts else self.stride(firsts[place], st, back)",
     "            every = None",
     [AF, "-k", "array_of_objects"], False, STEAM),
    ("loops: two moved registers make a cursor", "sdkgen/argvalues.py",
     "        if len(moved) != 1:\n            return None", "        if not moved:\n            return None",
     [AF, "-k", "cursor_is_every"], False, None),
    ("loops: the first element's flow is kept beside every element's", "sdkgen/arguments.py",
     '        cover = next((g for g in flows if g is not f and g["site"] == f["site"] and _element_of(g, f)), None)',
     "        cover = None",
     [AF, "-k", "every_element_covers"], False, None),
    ("loops: an element index covers any displacement", "sdkgen/arguments.py",
     '    return index is not None and diff[0][1] == (index.group(1) or "0x0")',
     "    return index is not None",
     [AF, "-k", "every_element_covers"], False, None),
    ("loops: two branches meeting make a cursor", "sdkgen/argvalues.py",
     "        if not back:\n            return None\n        moved = []", "        moved = []",
     [AF, "-k", "cursor_is_every"], False, None),
    ("loops: a backward jump is no loop's edge", "sdkgen/argflow.py",
     "                        work.append((t, dict(st, _back=True) if t <= a else dict(st)))",
     "                        work.append((t, dict(st)))",
     [AF, "-k", "array_of_objects"], False, STEAM),
]
