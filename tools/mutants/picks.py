# SPDX-License-Identifier: MIT
"""Mutants for the values small functions pick from a saved object (roadmap 3.16 step 2): sdkgen/picks.py and what emulate.py
learned for it (tests/test_picks.py), flags, enums and named questions (tests/test_savefile.py), and their C++ (tests/test_emit_saved.py)."""

PK, EM, SF, SA, ES = "sdkgen/picks.py", "sdkgen/emulate.py", "sdkgen/savefile.py", "sdkgen/saved.py", "sdkgen/emit_saved.py"
_PICKS, _RULES, _WRITTEN, _DATA = ([f"tests/test_{n}.py", "-k"] for n in ("picks", "savefile", "emit_saved", "saved"))

MUTANTS = [(f"picks: {label}", PK, old, new, [*_PICKS, select], False, None) for label, old, new, select in [
    ("one that answers for no bit is a truth", "        if answer(0) != 0 or answer(every) != 1:", "        if answer(every) != 1:", "place_s_truth"),
    ("two bits are a truth", "        if len(said) == 8 * size:", "        if len(said) > 1:", "test_a_bit or place_s_truth"),
    ("a bit is not asked beside the others", " and answer(every ^ 1 << said[0]) == 0 else None", " else None", "test_a_bit"),
    ("one that writes the object picks", "            if p is None or p.changed() or len(p.read) != 1:", "            if p is None or len(p.read) != 1:", "picks_no_place"),
    ("one that works a value out picks it", "Pick(off, size, None, \"single\" if single else \"value\") if single or whole else self._bit(fn, k, off, size)",
     "Pick(off, size, None, \"single\" if single else \"value\")", "picks_no_place"),
    ("a float comes back in rax", '"single" if single else "value"', '"value"', "a_place_s_value"),
    ("a number that is not known is 0", "((k,) if k is not None else (0, 1, OTHER))", "(k or 0,)", "the_number_chooses or test_a_bit"),
    ("a bit is turned, not put", "                    return None                         # it is so already", "                    pass                                # it is so already", "bit_that_is_put"),
    ("two bits are put", "            elif len(bits) != 1 or", "            elif not bits or", "bit_that_is_put"),
    ("a bit is put by one value", "((0, 1), (0xFF, 0), (0, 0), (0xFF, 1))", "((0, 1), (0, 0), (0xFF, 1))", "bit_that_is_put"),
    ("two values name an enum", "if len(values) > 2 and all(", "if len(values) > 1 and all(", "enum_s_names"),
    ("the first of two enums is named", "            self.named[fn] = fit[0] if len(fit) == 1 else None", "            self.named[fn] = fit[0] if fit else None", "enum_s_names"),
    ("one name shows an enum", "all(name(v) == n for n, v in values)]", "any(name(v) == n for n, v in values)]", "enum_s_names"),
]] + [(f"emulator: {label}", EM, old, new, [*_PICKS, "set_cleared_or_turned"], False, None) for label, old, new in [
    ("bts turns a bit", 'a | 1 << n if m == "bts"', 'a ^ 1 << n if m == "bts"'),
    ("btr turns a bit", 'a & ~(1 << n) & mask if m == "btr"', 'a ^ 1 << n if m == "btr"'),
    ("btc sets a bit", "else a ^ 1 << n)", "else a | 1 << n)"),
    ("bit 32 is above the rest", "n, a = self.get(insn, ops[1]) % (8 * size),", "n, a = self.get(insn, ops[1]),"),
]] + [(f"save file: {label}", SF, old, new, [*_RULES, select], False, None) for label, old, new, select in [
    ("a function's float is lost", 'm in ("mov", "movzx", "movaps") else None', 'm in ("mov", "movzx") else None', "returns_is_the_place"),
    ("any place is a float", '(pick.how == "single" if kind == FLOAT', '(True if kind == FLOAT', "returns_is_the_place"),
    ("any place's low byte is a bool", 'pick.how == "truth" or pick[1:] == (1, None, "value")', "True", "returns_is_the_place"),
    ("a truth is a number", 'if kind == BOOL else pick.how == "value"):', "if kind == BOOL else True):", "returns_is_the_place"),
    ("a bit is a number", 'if pick is not None and pick.how == "bit" and kind == BOOL:', 'if pick is not None and pick.how == "bit":', "returns_is_the_place"),
    ("a bit the code reads is a number", "            if kind == BOOL:\n                self._flag(", "            if True:\n                self._flag(", "bits_a_function_picks"),
    ("a bit moved down is any mask's", "is_a(v, BITS) and ops[1].imm == 1:", "is_a(v, BITS):", "bits_a_function_picks"),
    ("an address's bits are flags", 'if m == "shr" and of_object(v) and not v[2] and', 'if m == "shr" and of_object(v) and', "bits_a_function_picks"),
    ("a number loaded is put in a bit", 'value[0][1].startswith(f"{SAVED} {BOOL} ")', 'value[0][1].startswith(f"{SAVED} ")', "bits_a_function_picks"),
    ("a flag is only saved", '''                if bit is not None:
                    self._flag(''', '''                if False:
                    self._flag(''', "bits_a_function_picks"),
    ("what is loaded is saved", 'bit.bit, f"{SET} ", guards, rec, at)', 'bit.bit, "", guards, rec, at)', "bits_a_function_picks"),
    ("a value's name is no one's", "elif kind == TEXT and of[1] and", "elif False and", "its_enum_s_name"),
    ("two bytes hold an enum", " and of[3] == WIDTH[ENUM] and", " and", "its_enum_s_name"),
    ("no one is asked", "        rec.asked[kind, name].add((t, of[:3], k))\n", "", "asks_of_an_object"),
]] + [(f"saved: {label}", SA, old, new, [*_RULES, select], False, None) for label, old, new, select in [
    ("what is loaded has any name", "            names = {**by[True], **by[False]}           #", "            names = by[False] or by[True]           #", "one_name_and_a_name_one_bit"),
    ("a name has two bits", " if m != n and {**x[True], **x[False]}.keys() & names.keys()]", " if False]", "one_name_and_a_name_one_bit"),
    ("a flag is always saved", '"saved": bool(by[False]), "loaded"', '"saved": True, "loaded"', "bits_a_function_picks"),
    ("two names show an enum", "if n > 2 and n == max(same.values())", "if n > 1 and n == max(same.values())", "enum_that_names"),
    ("the one with fewer names is as good", "if n > 2 and n == max(same.values()) and", "if n > 2 and", "enum_that_names"),
    ("a bit may be none of the enum's", ' and {b["bit"] for b in bits} <= {*self.enums[e].values()}]', "]", "enum_that_names"),
    ("a name may be another bit's", 'if all(values.get(b["name"], b["bit"]) == b["bit"] for b in bits)}', "}", "enum_that_names"),
    ("the first of two enums is taken", "        enum = most[0] if len(most) == 1 else None", "        enum = most[0] if most else None", "enum_that_names"),
    ("the enum's name is always the saved one", 'enum is not None and b["name"] not in self.enums[enum]', "False", "enum_that_names"),
    ("a field in the flags is passed over", 'if any(r["at"] < x["at"] < r["at"] + r["width"] or ', "if any(", "field_in_one_place"),
    ("a field around the flags is passed over", ' or x["at"] < r["at"] < x["at"] + x.get("width", 0) for x in out)', " for x in out)", "field_in_one_place"),
    ("a number in the flags' place says nothing", "            if path in self.flags[k]:\n                self.refused", "            if False:\n                self.refused", "field_in_one_place"),
    ("a question is anyone's", "in answers if of == (0, (), 0) and number is None}", "in answers if number is None}", "asks_of_an_object"),
    ("a question by a number is the object's", "in answers if of == (0, (), 0) and number is None}", "in answers if of == (0, (), 0)}", "asks_of_an_object"),
    ("one of two functions is asked", "for (name, kind), ts in sorted(asked.items()) if len(ts) == 1 for t in ts]", "for (name, kind), ts in sorted(asked.items()) for t in sorted(ts)[:1]]", "asks_of_an_object"),
]] + [(f"saved.hpp: {label}", ES, old, new, [*_WRITTEN, select], False, None) for label, old, new, select in [
    ("flags are called as the enum", 'return f["enum"][1:] if f["enum"] else None', 'return f["enum"]', "test_flags"),
    ("bits no enum names are told by no one", '''        if not f["enum"]:
            return said + ": "''', '''        if not f["enum"]:
            return said
            return said + ": "''', "test_flags"),
    ("another name of a flag is not told", 'for b in f["bits"] if b["other"]]', "for b in []]", "test_flags"),
    ("flags without an enum have functions", '''after += flag_functions(f, called) if f["enum"] else []''', '''after += flag_functions({**f, "enum": f["enum"] or "int32"}, called)''', "test_flags"),
    ("flags are eight bytes wide", 'return f.get("room") or f["width"] if f["is"] in ("value", "flags", "used") else', 'return 8 if f["is"] == "flags" else f["width"] if f["is"] in ("value", "used") else', "test_flags"),
    ("an enum's value is a number", '        return r["enum"], "e"', '        return "uint32", "n"', "value_of_an_enum"),
    ("a question is not told", 'for b, t in a[\'function\'].items())}, given the object" for a in o["asks"]]', 'for b, t in a[\'function\'].items())}, given the object" for a in []]', "save_code_asks"),
]] + [(f"saved.hpp: {label}", ES, old, new, [*_WRITTEN, "mod_walks_the_lists"], True, None) for label, old, new in [
    ("a flag is the bit above", "({called} >> static_cast<int32>(eFlag) & 1) != 0", "({called} >> static_cast<int32>(eFlag) & 2) != 0"),
    ("a flag is any bit from there on", "({called} >> static_cast<int32>(eFlag) & 1) != 0", "({called} >> static_cast<int32>(eFlag)) != 0"),
    ("a flag set clears the others", "(bOn ? {called} | nBit :", "(bOn ? nBit :"),
    ("a flag cleared stays", ": {called} & ~nBit);", ": {called});"),
]] + [
    ("saved: one build's question is both's", SA, "or any(w != ways[0] for w in ways) or any(a != asks[0] for a in asks):", "or any(w != ways[0] for w in ways):",
     [*_WRITTEN, "save_code_asks"], False, None),
    ("saved: a flag is no named value", SA, ', "flags": len(f.get("bits", ()))}', "}", [*_DATA, "save_the_same_objects"], False, None),
]
