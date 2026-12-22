# SPDX-License-Identifier: MIT
"""Mutants for the settings' getters and the fields the settings fill (roadmap 3.15, step 2): sdkgen/getters.py and what
sdkgen/emulate.py learned for them (tests/test_getters.py); the settings in sdkgen/objwalk.py, sdkgen/setnames.py and what
sdkgen/fields.py, facts.py and emit_cpp.py make of them (tests/test_setnames.py)."""

GE, EM, OW, SN, FI, FA, EC, PE, SC = (f"sdkgen/{n}.py" for n in (
    "getters", "emulate", "objwalk", "setnames", "fields", "facts", "emit_cpp", "pe", "schemas"))
MUTANTS = []


def g(name, old, new, pick, path=GE):
    MUTANTS.append((f"getters: {name}", path, old, new, ["tests/test_getters.py", "-k", pick], False, None))


def n(name, old, new, pick, path=SN):
    MUTANTS.append((f"settings: {name}", path, old, new, ["tests/test_setnames.py", "-k", pick], False, None))


# what a run says of a function
_EACH, _ENUM, _RDX, _SAME, _LEAF, _TWO, _MADE, _FILE = (
    "returned_its_way", "value_the_name", "rdx_may_pick", "same_on_every_run", "leaf_it_calls", "asked_of_each", "record_is_the_one", "in_the_file")
g("a bool is any byte", "return rax & 0xFF == which", "return bool(rax & 0xFF) == bool(which)", _EACH)
g("a float is returned in rax", 'if kind == "float":', "if False:", _EACH)
g("an int fills rax", '''if kind == "int":
            return rax & 0xFFFFFFFF == v & 0xFFFFFFFF''', '''if kind == "int":
            return rax == v''', _EACH)
g("an address may lack its high half", "return rax == v\n", "return rax & 0xFFFFFFFF == v & 0xFFFFFFFF\n", _EACH)
g("an enum's hash is its value", "self.enumerator(s, j ^ which)[1] & 0xFFFFFFFF", "self.enumerator(s, j ^ which)[0] & 0xFFFFFFFF", _ENUM)
g("the values are laid one way only", "RUNS = ((2, 0, 0), (2, 1, 0), (0, 0, 0), (0, 1, 0), (2, 0, 1), (0, 1, 1))",
  "RUNS = ((2, 0, 0), (2, 0, 0), (0, 0, 0), (0, 0, 0), (2, 0, 1), (0, 0, 1))", _MADE + " or " + _SAME + " or " + _EACH)
g("only the bound declarations are run", "RUNS = ((2, 0, 0), (2, 1, 0), (0, 0, 0), (0, 1, 0), (2, 0, 1), (0, 1, 1))",
  "RUNS = ((2, 0, 0), (2, 1, 0), (2, 0, 1))", _SAME)
g("which value a function picks is no matter", "if len(settings) != 1 or picks not in ({(0, 0), (1, 0)}, {(0, 0), (1, 1)}):",
  "if len(settings) != 1:", _RDX)
g("rdx never picks", "return next(iter(settings)), (1, 1) in picks", "return next(iter(settings)), False", _RDX)
g("two values may be read", "        if len(p.read) != 1:\n            return None\n        place, = p.read", "        place = min(p.read)", _SAME)
g("a run that ends in an error says something", "        except EmuError:\n            return None\n", "        except EmuError:\n            pass\n", _SAME)
g("a leaf's caller is not asked", "if pe.function_of(f) is None:\n            for site", "if False:\n            for site", _LEAF)
g("a function's caller is asked", "if pe.function_of(f) is None:\n            for site", "if True:\n            for site", _LEAF)
g("a leaf may be of any length", "if i >= 0 and at - starts[i] < LEAF else None", "if i >= 0 else None", "leaf_is_short")
g("two types that may be loaded are no one's", "        for k in ks:\n", "        for k in ks if len(ks) == 1 else ():\n", _TWO)
g("the first type that may be loaded is asked alone", "        for k in ks:\n", "        for k in ks[:1]:\n", "asked_of_each or loads_the_declarations")
g("two answers are the first", "if len(answers) == 1:\n            out += answers", "if answers:\n            out += answers[:1]", _TWO)
g("a bool's place is eight bytes", 'at * 32 if s.get("type") == "bool" else at)', "at)", _MADE)
g("the descriptors are in the settings' order", "by_hash = sorted(range(len(hashes)), key=lambda i: hashes[i])", "by_hash = list(range(len(hashes)))", _MADE)
g("every setting has one value", 'many = 1 if s.get("count", 1) == 1 else 2', "many = 1", _MADE)
g("a getter of one value is the setting's", '"element_getters" if g.element else "getters"', '"getters"', _FILE)
g("a bool is returned four bytes wide", '"bool": ("rax", 1)', '"bool": ("rax", 4)', _FILE)
g("a float is followed in rax", '"float": ("xmm0", 4)', '"float": ("rax", 4)', _FILE)
g("cdq is zero", 'self.reg["rdx"] = _mask(4) if self.reg["rax"] >> 31 & 1 else 0', 'self.reg["rdx"] = 0', "signed_division", EM)
g("idiv rounds down", "q = abs(v) // abs(by) * (1 if (v < 0) == (by < 0) else -1) if by else 1 << 31", "q = v // by if by else 1 << 31", "signed_division", EM)
g("idiv never faults", "if not -(1 << 31) <= q < 1 << 31:", "if False:", "division_that_faults", EM)
g("bt drops the zero flag", '{"z": self.flags["z"], "c": bool(self.get(insn, ops[0]) >> n & 1)', '{"z": None, "c": bool(self.get(insn, ops[0]) >> n & 1)',
  "signed_division", EM)

# the walk
_FOLLOW, _KEPT, _CONST, _DEFAULT, _CALL, _PLAIN, _EIGHT = (
    "followed_to_where", "kept_across", "are_no_other_value", "or_its_default", "handed_to_a_call", "prove_no_width", "eight_bytes")
n("half an address is the setting", "return size == width or size < width == 4", "return size <= width", _FOLLOW, OW)
n("a bool stored in four bytes is the setting", "return size == width or size < width == 4", "return size == width or size < width == 4 or width == 1", _FOLLOW, OW)
n("an int's low byte is something else", "return size == width or size < width == 4", "return size == width", _FOLLOW, OW)
n("the frame loses a setting", '''or \\
                        m in MOVES | COPIES and self._setting(insn, ops[1], op.size, vals) is not None''', "", _KEPT, OW)
n("a register's copy loses a setting", "            if v is not None:\n                return v\n            if src.type == X86_OP_MEM and src.mem.base == X86_REG_RIP",
  "            if src.type == X86_OP_MEM and src.mem.base == X86_REG_RIP", _KEPT, OW)
n("an address in the image is something else", "if v is not None and v[0] in (NUM, CONST, IMAGE):\n            return None",
  "if v is not None and v[0] in (NUM, CONST):\n            return None", _CONST, OW)
n("a number the game may change is a constant", "if at is not None and not at.writable else None", "if at is not None else None", _CONST, OW)
n("no section can be written", "return bool(self.flags & IMAGE_SCN_MEM_WRITE)", "return False", _CONST, PE)
n("a number of the image is something else", "if at is not None and not at.writable else None", "if False else None", _CONST, OW)
n("and m, 0 is something else", '''or m == "and" and src.imm == 0
''', "\n", _CONST, OW)
n("or m, -1 is something else", 'or m == "or" and not ~src.imm & (1 << 8 * ops[0].size) - 1', "", _CONST, OW)
n("a count is a constant", "if src is None or src.type != X86_OP_REG or m not in MOVES | COPIES and ROWS.match(m) is None:\n            return SET",
  "if src is None or src.type != X86_OP_REG or m not in MOVES | COPIES and ROWS.match(m) is None:\n            return None", _CONST, OW)
n("a default hides the setting", "if isinstance(one[0], tuple) and one[0][0] == SETTING and other[0] in (NUM, CONST, IMAGE):", "if False:", _DEFAULT, OW)
n("another setting is a default", "if isinstance(one[0], tuple) and one[0][0] == SETTING and other[0] in (NUM, CONST, IMAGE):",
  "if isinstance(one[0], tuple) and one[0][0] == SETTING:", _DEFAULT, OW)
n("a float parameter is not known", '((GIVEN, 4 + i), (), 0, 4, NONE) for i in range(4)', '((GIVEN, 4 + i), (), 0, 4, NONE) for i in range(0)', _CALL, OW)
n("a callee is told nothing", "tell = tuple(told(vals.get(r)) for r in", "tell = tuple(None for r in", _CALL, OW)
n("a function between forgets its caller's", "says = tuple((tell[v[1]] if tell else None) if", "says = tuple(None if", _CALL, OW)
n("a parameter no caller explains is told by its number", 'if v is not None and fits(v[2], size) else SET', "if v is not None and fits(v[2], size) else use", _CALL, OW)
n("one caller speaks for all", "under | tested(guards, b), says if any(says) else ())", "under | tested(guards, b), ())", _CALL, OW)

# what fields.py makes of them
n("a setting of any width is an address", 'return plain(use) if not use.startswith(STORED) else "address" if use != STORED and width == 8 else None',
  'return plain(use) if not use.startswith(STORED) else "address" if use != STORED else None', _PLAIN, FI)
n("anything stored in eight bytes is an address", '"address" if use != STORED and width == 8 else None', '"address" if width == 8 else None', _EIGHT, FI)
n("a setting of eight bytes proves nothing", '"address" if use != STORED and width == 8 else None', "None", _EIGHT, FI)
n("what else is stored is told everywhere", "return u != STORED or any(off < hi and lo < off + w for lo, hi in set_)", "return True", _PLAIN, FI)
n("what else is stored is told at the setting's start alone", "return u != STORED or any(off < hi and lo < off + w for lo, hi in set_)",
  "return u != STORED or any(off == lo for lo, hi in set_)", _PLAIN, FI)

# the rule
_DECL, _FILLED, _TYPE, _WHICH, _SAID, _BASE, _OTHER = (
    "settings_of_one_kind", "field_one_setting", "name_and_the_type", "which_fields_take", "what_is_said", "name_a_base_has", "another_rule_names")
n("a name of two kinds has the first", "if out.setdefault(k, row) != row:", "if out.setdefault(k, row) is None:", _DECL)
n("a group's bound is a setting", '                if "type" in s:\n', "                if True:\n", _DECL)
n("two names fill a field", "or len(names) > 1 or", "or", _FILLED)
n("two widths fill a field", "or len(widths) > 1 or", "or", _FILLED)
n("two types fill a field", 'or len({r["type"] for r in rows}) > 1:', ":", _FILLED)
n("a setting no one declares fills a field", "or None in rows \\\n                or", "or", _FILLED)
n("what else is stored is no matter", 'if any(e[off]["else"] for e in each.values()) or', "if", _FILLED)
n("what else is stored in one build is no matter", 'if any(e[off]["else"] for e in each.values()) or', 'if all(e[off]["else"] for e in each.values()) or', _FILLED)
n("what is stored over a part of it is no matter", "any(lo < off + w and off < hi for lo, hi in other)", "any(lo == off for lo, hi in other)", _FILLED)
n("one build is enough", "set.intersection(*(set(e) for e in each.values()))", "set(next(iter(each.values())))", _FILLED)
n("the type of record is the first's", 'and all(r.get(x) == rows[0][x] for r in rows)}', "}", _FILLED)
n("the field's kind is no matter", 'if row["kind"] not in kinds or', "if", _TYPE)
n("a wider field takes the name", 'w != f["width"] or', "", _TYPE)
n("an int's enum is not its type", 'if number and "enum" in f and w == width:', 'if f["type"] == "enum" and w == width:', _TYPE)
n("a byte has an enum's type", 'if number and "enum" in f and w == width:', 'if number and "enum" in f:', _TYPE)
n("a narrow int is signed", 'if row["signed"] is False or w < width and row["signed"] is None else "int"', 'if row["signed"] is False else "int"', _TYPE)
n("a bool may be a number", '"bool": ("b", "uint8", 1, frozenset({"flag", None}))', '"bool": ("b", "uint8", 1, frozenset({"flag", "integer", None}))', _TYPE)
n("a text is any address", '"string": ("sz", "text", 8, POINTER)', '"string": ("p", "ptr", 8, POINTER)', _TYPE)
n("an enum needs no name", '        if target is None:\n            raise ValueError(f"which enum? {text!r}")\n', "", "enum_and_text", FA)
n("two fields take one name", 'if times[f["name"].lower()] == 1 and', "if", _WHICH)
n("Value is a name", 'and f["name"] != VALUE else None', "else None", _WHICH)
n("a name taken is given again", 'if got.get("member") and got["member"][1] not in names:', 'if got.get("member"):', _WHICH + " or " + _BASE, FI)
n("the field does not say what fills it", 'return typ, f"{prefix}{off:04X}", f"{evidence(row)}; {setnames.said(got)}"', 'return typ, f"{prefix}{off:04X}", evidence(row)', _WHICH, FI)
n("a child is named before its base", "key=lambda kv: (len(line(kv[0])), kv[0])", "key=lambda kv: kv[0]", _BASE, FI)
n("a base's field may share the name", "given.get(c, set()) | names(c) for c in line(cls)", "names(c) for c in line(cls)", _BASE, FI)
n("a base's member may share the name", "given.get(c, set()) | names(c) for c in line(cls)", "given.get(c, set()) for c in line(cls)", _BASE, FI)
n("GOG is said first", 'sorted(f["at"].items(), reverse=True)', 'sorted(f["at"].items())', _SAID)
n("two settings are one", "f\"the setting{'s' if len(one) > 1 else ''} ", 'f"the setting ', _SAID)
n("an unnamed field is a control", 'm.source != "fields" and m.size == f["width"]', 'm.size == f["width"]', _OTHER)
n("a member of another width is a control", 'm.source != "fields" and m.size == f["width"]', 'm.source != "fields"', _OTHER)
MUTANTS.append(("settings: a header lacks its enums", EC, "if any(m.type.startswith(\"enum:\") for m in members) else []", "if False else []",
                ["tests/test_setnames.py", "-k", "names_in_the_headers"], True, None))
MUTANTS.append(("settings: the headers name no field by its setting", FI, 'if got.get("member") and got["member"][1] not in names:', "if False:",
                ["tests/test_setnames.py", "-k", "names_in_the_headers"], True, None))

# the file
MUTANTS.append(("schemas: a getter's address must agree", SC, 'OWN = ("at", "settings_at", "function", "getters", "element_getters")',
                'OWN = ("at", "settings_at", "function")', ["tests/test_schemas.py", "-k", "must_declare_the_same"], False, None))
MUTANTS.append(("schemas: a list's getters are not counted", SC, 'GETTERS = ("getters", "element_getters")', 'GETTERS = ("getters",)',
                ["tests/test_schemas.py", "-k", "must_declare_the_same"], False, None))
