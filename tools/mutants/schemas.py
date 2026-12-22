# SPDX-License-Identifier: MIT
"""Mutants for the game database's record types and enums (roadmap 3.15): sdkgen/emulate.py's Program and
sdkgen/startup.py (tests/test_startup.py), sdkgen/schemas.py and sdkgen/emit_enums.py (tests/test_schemas.py)."""

TS, TB = "tests/test_startup.py", "tests/test_schemas.py"
EM, SU, SC, EE, PE = "sdkgen/emulate.py", "sdkgen/startup.py", "sdkgen/schemas.py", "sdkgen/emit_enums.py", "sdkgen/pe.py"

CALLS, READS, COPY, FLOAT, KNOWN, QUIET, THREAD, CONSTANT, ARITH = (
    "follows_its_calls", "cannot_change", "copy_keeps", "float_load", "imports_a_program", "quiet_function",
    "threads_storage", "constant_is_stored", "arithmetic_an")
TABLE, LEAVE, NOT_END, BELIEVED, UNKNOWN, WAKES = (
    "one_initterm", "initializers_leave", "does_not_end", "believed_run", "once_unknown", "wakes_waiting")


def e(name, old, new, pick, path=EM):
    return ("program: " + name, path, old, new, [TS, "-k", pick], False, None)


def s(name, old, new, pick, path=SU):
    return ("startup: " + name, path, old, new, [TS, "-k", pick], False, None)


def d(name, old, new, pick, path=SC):
    return ("schemas: " + name, path, old, new, [TB, "-k", pick], False, None)


MUTANTS = [
    # a whole function on the emulator
    e("a call returns to itself", "self.store(self.reg[\"rsp\"], 8, self.base + self.pc + insn.size)",
      "self.store(self.reg[\"rsp\"], 8, self.base + self.pc)", CALLS),
    e("the last return is a jump", "            if at == top:\n                return\n", "", CALLS),
    e("memory the game may write is read", "(self.first or not s.flags & self.WRITABLE)", "True", READS),
    e("no memory of the image is read", "(self.first or not s.flags & self.WRITABLE)", "self.first", READS),
    e("what a run assumes is not told", "self.assumed.update(rva + i for i, g in enumerate(got) if g is None)", "pass", READS),
    e("what a run wrote is assumed too", "for i, g in enumerate(got) if g is None)", "for i, g in enumerate(got))", READS),
    e("a constant is assumed", "                if s.flags & self.WRITABLE:\n", "                if True:\n", READS),
    e("a byte nobody wrote is 0", "        got = [self.mem.get(addr + i) for i in range(size)]",
      "        got = [self.mem.get(addr + i, 0) for i in range(size)]", COPY),
    e("a copy leaves what was known where its bytes are not", """                self.mem.pop(addr + i, None)
                self.written.pop(addr + i, None)""", """                self.mem[addr + i] = self.written[addr + i] = 0""", COPY),
    e("a float load keeps the rest of its register", "part = m in (\"movss\", \"movsd\") and ops[1].type == X86_OP_REG",
      "part = m in (\"movss\", \"movsd\")", FLOAT),
    e("a float move clears the rest of its register", "part = m in (\"movss\", \"movsd\") and ops[1].type == X86_OP_REG",
      "part = False", FLOAT),
    e("memset clears", "[self.reg[\"rdx\"] & 0xFF] * self.reg[\"r8\"]", "[0] * self.reg[\"r8\"]", KNOWN),
    e("memset returns nothing", "to = self.reg[\"rax\"] = self.reg[\"rcx\"]", "to = self.reg[\"rcx\"]", KNOWN),
    e("any import is a memset", "if name != \"memset\" or self.reg", "if self.reg", KNOWN),
    e("an unknown import does nothing", "        if name in self.QUIET:\n            if self.QUIET[name] is not None:",
      "        if name in self.QUIET or name != \"memset\":\n            if self.QUIET.get(name) is not None:", KNOWN),
    e("a quiet function is run", "return None if to in self.quiet else to", "return to", QUIET),
    e("the thread's storage is empty", "self.mem.update((block + i, ch) for i, ch in enumerate(data))", "pass", THREAD),
    e("any segment's memory is the thread's", "if self.first and insn.reg_name(op.mem.segment) == \"gs\"",
      "if insn.reg_name(op.mem.segment) == \"gs\"", THREAD),
    e("the template begins at its end", "return self.read(first, last - first) if first", "return self.read(last, last - first) if first",
      THREAD, PE),
    e("an and with 0 reads", "        elif m in (\"and\", \"or\") and ops[1]", "        elif m == \"or\" and ops[1]", CONSTANT),
    e("an or with -1 reads", "        elif m in (\"and\", \"or\") and ops[1]", "        elif m == \"and\" and ops[1]", CONSTANT),
    e("an and with 1 stores 1", "(0 if m == \"and\" else _mask(ops[0].size))", "(ops[1].imm if m == \"and\" else _mask(ops[0].size))", CONSTANT),
    e("a product of three operands takes the first", "v = _signed(self.get(insn, ops[-2]), size)", "v = _signed(self.get(insn, ops[0]), size)", ARITH),
    e("a borrow is not taken", "a - b - self.flags[\"c\"]", "a - b", ARITH),
    e("a carry is always added", "v = a + b + self.flags[\"c\"] if", "v = a + b + 1 if", ARITH),
    e("not negates", "self.put(insn, ops[0], ~self.get(insn, ops[0]) & mask)", "self.put(insn, ops[0], -self.get(insn, ops[0]) & mask)", ARITH),
    # the initializers
    s("any import's table is the initializers'", "if imports.name_of(pe, slot) == \"_initterm\" and first < last", "if first < last", TABLE),
    s("the table ends one early", "for i in range((last - first) // 8))", "for i in range((last - first) // 8 - 1))", TABLE),
    s("no table is no matter", "    if len(tables) != 1:", "    if len(tables) > 1:", TABLE),
    s("the last value stays", "        if known[i] and (value is None or values[i] != value) or value is None:", "        if value is None:", LEAVE),
    s("a byte written twice is unknown", "(value is None or values[i] != value)", "(True)", LEAVE),
    s("a run that did not end is believed", "memory.put(rva, v if why is None else None)", "memory.put(rva, v)", NOT_END),
    s("why a run stopped names its operands", "re.sub(r\"`(\\w+) [^`]*`\", r\"`\\1`\", str(e))", "str(e)", "instruction_alone"),
    s("what a run read does not matter", "if why is None and not _settled(p, index):", "if False:", BELIEVED),
    s("any mark is an epoch", "not EPOCH <= run.load(at, 4) < EPOCH + EPOCHS", "False", BELIEVED),
    s("a run may not read the TLS index", "        if d == index:\n            continue\n", "", BELIEVED),
    s("any place of its own is the TLS index", "        if d == index:", "        if d >= index:", BELIEVED),
    s("an unknown byte becomes known", "        elif not known[i]:", "        else:", UNKNOWN),
    s("a byte is known once it is set", "page[1][rva % PAGE] == 1 else None", "page[1][rva % PAGE] else None", UNKNOWN),
    s("any test of a pointer wakes threads", r"\x75.\x48\x8B\x1D....\x8B\xCB\x48\x33\x1D....\x83\xE1\x3F\x48\xD3\xCB", r"\x75.", WAKES),
    # the hash
    d("a name's hash forgets the last character", "        for ch in name:\n", "        for ch in name[:-1]:\n", "names_hash"),
    d("a hash grows past 32 bits", "self._of[ord(ch)]) & 0xFFFFFFFF", "self._of[ord(ch)])", "count_below_zero"),
    d("a text the table lacks has a hash", "            if ord(ch) not in self._of:\n                return None\n", "            if ord(ch) not in self._of:\n                continue\n", "names_hash"),
    # record types
    d("a setting's hash is not held to its name", "or s[\"hash\"] != classes.hash(s[\"name\"])", "", "whole_or_not"),
    d("a setting's place is not held to its index", "or s[\"index\"] != k & 0xFF", "", "whole_or_not"),
    d("an index is the whole number", "s[\"index\"] != k & 0xFF", "s[\"index\"] != k", "index_is_a_byte"),
    d("a type nothing builds is refused", "            if not any(got):\n                continue ", "            if False:\n                continue ", "whole_or_not"),
    d("half a type is none", "            if not any(got):\n", "            if not all(got):\n", "whole_or_not"),
    d("every type without settings is taken", "    todo = [a + d for a in found for d in (-TYPE_SIZE, TYPE_SIZE)]",
      "    todo = list(empty)", "lies_in_the_row"),
    d("only the next row is looked at", "            todo += [a - TYPE_SIZE, a + TYPE_SIZE]\n", "", "lies_in_the_row"),
    d("a parent may be anything", "        if t[\"parent\"] is not None and t[\"parent\"] not in found:", "        if False:", "parent_is_a_record"),
    d("a path may be a sentence", "or not _PATH.match(row[\"path\"])", "", "no_record_type"),
    d("a type's name may be a sentence", "or not _WORD.match(row[\"name\"])", "", "no_record_type"),
    d("two types may share path and name", "    if len(set(keys)) != len(keys):", "    if False:", "one_path_and_name"),
    d("the struct flag is the first", "STRUCT = 2 ", "STRUCT = 1 ", "record_type_and_its_settings"),
    d("a function is not kept", "f\"{t['function']:#x}\" if t[\"function\"] is not None else None", "None", "record_type_and_its_settings"),
    d("a list's length is not told", "            if s[\"count\"] != 1:\n", "            if False:\n", "record_type_and_its_settings"),
    # enums
    d("an enum's value need not have its name's hash", "all(n and h is not None and h == classes.hash(n) and", "all(n and h is not None and", "enum_and_its_values"),
    d("an enum's values have no sign", "return v - (1 << 32) if v >> 31 else v", "return v", "enum_and_its_values"),
    d("two enums may share a name", "    if len(set(names)) != len(names):", "    if False:", "enum_and_its_values"),
    # settings
    d("a bound may be prose", "            if _NUMBER.match(value):\n", "            if value[:3] == \"0.0\" or _NUMBER.match(value):\n", "text_declares"),
    d("a flag's description is kept", "[value.split(\"|\")[0]]", "[value]", "text_declares"),
    d("a link keeps its word public", "re.sub(r\"^public \", \"\", p)", "p", "text_declares"),
    d("an enum's int is where a float is", "        v = number(\"<i\", 8)\n", "        v = number(\"<i\", 0)\n", "settings_default"),
    d("a value the enum lacks is dropped", "enum.get(v[0], v[0])", "enum.get(v[0])", "settings_default"),
    d("the last of an enum's names for a value is its name", "{v: n for n, v in reversed(e[\"values\"])}", "{v: n for n, v in e[\"values\"]}", "settings_default"),
    d("an int written out is not read", "    if kind == \"int\" and text and re.match", "    if False and re.match", "settings_default"),
    d("a default may be prose", "_VALUE = re.compile(r\"[\\w./\\\\-]+\\Z\")", "_VALUE = re.compile(r\"[\\w ./\\\\-]+\\Z\")", "settings_default"),
    d("an unbuilt default is 0", "        return None if None in got else struct.unpack(fmt, bytes(got))",
      "        return struct.unpack(fmt, bytes(g or 0 for g in got))", "settings_default"),
    d("a curve's name is a link", "            if said.get(\"to\") == _CURVES.get(row[\"type\"], 0):\n", "            if False:\n", "settings_default"),
    d("a group's bounds are settings", "            if s[\"flags\"] & (GROUP_BEGIN | GROUP_END) and s[\"type\"] == 4:", "            if False:", "groups_bounds"),
    d("a group only begins", "\"begin\" if s[\"flags\"] & GROUP_BEGIN else \"end\"", "\"begin\"", "groups_bounds"),
    d("any kind of setting is taken", "            if s[\"type\"] not in KINDS:\n", "            if s[\"type\"] > 17:\n", "no_known_kind"),
    d("an enum nothing declares is taken", "            if \"enum\" in said and said[\"enum\"] not in values:", "            if False:", "no_known_kind"),
    # the builds against each other
    d("the builds' addresses must agree", "OWN = (\"at\", \"settings_at\", \"function\", ", "OWN = (\"at\", \"settings_at\", ", "declare_the_same"),
    d("a type one build lacks is no difference", "for n in set(ta) | set(tb) if", "for n in set(ta) & set(tb) if", "declare_the_same"),
    d("enums are not compared", "            + sorted(n for n in set(ea) | set(eb) if ea.get(n) != eb.get(n))}", "}", "declare_the_same"),
    d("the comparison forgets the database", "out[\"agree\"] = out[\"agree\"] and not out[\"schemas\"][\"differ\"]", "pass", "declare_the_same", "sdkgen/catalog.py"),
    # the header
    d("a name begins with its digit", "f\"_{name}\" if name[0].isdigit() else ", "", "enums_header", EE),
    d("a word of C++ is a name", "f\"{name}_\" if name in TAKEN else name", "name", "enums_header", EE),
    d("an enum one build changes is declared", "            if all(rows[b][n][\"values\"] == next(iter(rows.values()))[n][\"values\"] for b in rows)}",
      "            }", "enums_header", EE),
    d("an enum's settings are not counted", "out[s[\"enum\"]] = out.get(s[\"enum\"], 0) + 1", "out[s[\"enum\"]] = 2", "enums_header", EE),
]
