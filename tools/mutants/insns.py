# SPDX-License-Identifier: MIT
"""Mutants for the compact instructions (roadmap 0.4: sdkgen/insns.py; tests/test_insns.py)."""

IN = "tests/test_insns.py"
PY = "sdkgen/insns.py"


def m(name, old, new, pick, needs=None):
    return ("insns: " + name, PY, old, new, [IN, "-k", pick], False, needs)


MUTANTS = [
    m("a relative branch means one place everywhere", "    if X86_GRP_BRANCH_RELATIVE in i.groups:", "    if False:", "place_changes"),
    m("an operand relative to rip is kept whole", "    if rip:\n", "    if False:\n", "place_changes"),
    m("a branch's number is unsigned", """code[pos + self.off:pos + size], "little", signed=True)""",
      """code[pos + self.off:pos + size], "little")""", "number_is_put"),
    m("a displacement is unsigned", """code[pos + self.off:pos + self.off + 4], "little", signed=True)""",
      """code[pos + self.off:pos + self.off + 4], "little")""", "number_is_put"),
    m("a branch is counted from its own start", "        to = address + size + rel", "        to = address + rel", "number_is_put"),
    m("a branch cut short decodes", """        if pos + size > len(code):
            return None""", """        if False:
            return None""", "number_is_put"),
    m("an operand relative to rip cut short decodes", """        if end > len(code):
            return None""", """        if False:
            return None""", "number_is_put"),
    m("the immediate after a displacement is the first one met", "        got = self.tails.get(code[pos + self.off + 4:end])",
      "        got = next(iter(self.tails.values()), None)", "number_is_put"),
    m("small numbers are written in hex", """    return f"{n:#x}" if n > 9 else str(n)""", """    return f"{n:#x}\"""", "number_is_put"),
    m("a target is no memory operand's halves", "Mem(to & 0xFFFFFFFF, to >> 32, 0, 0, 0))", "Mem(0, 0, 0, 0, 0))", "number_is_put"),
    m("an operand's access is no part of it", "    key = (o.type, o.size, access,", "    key = (o.type, o.size,", "random_bytes or does_to_memory"),
    m("an operand's width is no part of it", "    key = (o.type, o.size, access,", "    key = (o.type, access,", "random_bytes"),
    m("capstone is right about every store", "        if name.startswith(names):\n", "        if False:\n", "does_to_memory"),
    m("a rotation only writes", "(CHANGE, CS_AC_READ | CS_AC_WRITE)):", "(CHANGE, CS_AC_WRITE)):", "does_to_memory"),
    m("a prefix hides the name", '''    name = mnem.rpartition(" ")[2] ''', "    name = mnem ", "does_to_memory"),
    m("a register is written as memory is", "    if k or o.type != X86_OP_MEM:\n", "    if k:\n", "random_bytes"),
    m("a second operand in memory is written", "    if k or o.type != X86_OP_MEM:\n", "    if o.type != X86_OP_MEM:\n", "random_bytes"),
    m("a displacement is no part of an operand", "m.index, m.scale, m.disp)\n    got", "m.index, m.scale)\n    got", "random_bytes"),
    m("a count is not heeded", "while pos < end and (not count or n < count):", "while pos < end:", "count_ends"),
    m("no error is kept", "        access = e.errno if e.errno != CS_ERR_OK else -1", "        access = ((), ())", "cannot_say"),
    m("a register without a name has one", "return _NAMES.get(reg, default)", "return _NAMES.get(reg, str(reg))", "capstones_names"),
    m("the registers written are those read", "access = (tuple(read), tuple(written))", "access = (tuple(read), tuple(read))",
      "fields_are"),
    m("the Steam exe's instructions are kept by their first bytes", "    _FORMS[code] = form\n", "    _FORMS[code[:6]] = form\n",
      "exes_code and steam", needs="steam-1.21"),
    # sdkgen/globalobj.py's index
    ("insns: a target's places come in the order of the targets", "sdkgen/globalobj.py",
     "        return sorted(k & 0x3FFFFFFF for k in self._keys[a:b])", "        return [k & 0x3FFFFFFF for k in self._keys[a:b]]",
     [IN, "-k", "places_by_target"], False, None),
    ("insns: the last target asked for is left out", "sdkgen/globalobj.py", "(hi + 1 + self.BIAS) << 30)", "(hi + self.BIAS) << 30)",
     [IN, "-k", "places_by_target"], False, None),
    ("insns: a target before the image is lost", "sdkgen/globalobj.py", "    BIAS = 1 << 33 ", "    BIAS = 0 ",
     [IN, "-k", "places_by_target"], False, None),
]
