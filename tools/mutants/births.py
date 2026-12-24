# SPDX-License-Identifier: MIT
"""Mutants for what builds the objects the classes' pointers lead to (roadmap 3.18, step 6: tests/test_births.py)."""

BI, OW, IN, FD, PD, CP = (f"sdkgen/{n}.py" for n in ("births", "objwalk", "inner", "fields", "pointed", "emit_cpp"))
TB, TP = "tests/test_births.py", "tests/test_pointed.py"
MUTANTS = []


def m(label, path, old, new, select, tests=TB):
    MUTANTS.append((f"births: {label}", path, old, new, [tests, "-k", select], False, None))


# -- what is new
m("two functions give memory", BI, "    if len(those) != 1:\n        return frozenset()\n", "    if not those:\n        return frozenset()\n", "gives_memory")
m("what operator new jumps to is not seen", BI, "        those.add(first.operands[0].imm - pe.image_base)\n", "        pass\n", "gives_memory")
m("any call it begins with is a jump", BI, 'mnemonic(first) == "jmp" and first', 'first', "gives_memory")
m("a function makes what it only calls", OW, "        if one is None or not of_object(one) or one[0] < len(PARAMS) or one[1:] != ((), 0, 8):\n            return left\n",
  "        if one is None or not of_object(one) or one[0] < len(PARAMS):\n            return left\n", "function_that_makes_one")
m("one that may return null makes none", OW, " for v, _g in self.walk(fn).returns} - {num(0)[:4]}", " for v, _g in self.walk(fn).returns}", "function_that_makes_one")
m("one that returns either of two makes one", OW, "        one = those.pop() if len(those) == 1 else None\n", "        one = those.pop() if those else None\n", "function_that_makes_one")
m("a function that calls one that makes one makes none", BI, "        found.update(new)\n    return found\n", "        found.update(new)\n        break\n    return found\n",
  "function_that_makes_one")
m("one made by another is as long as the last number", OW, "size, where = maker[:2] if maker is not None else (", "size, where = (None, maker.at) if maker is not None else (", "function_that_makes_one")
m("a constructor's result is no object", OW, "            if self.itself(t):\n                return {\"rax\": this}\n", "", "new_object_is_followed")
m("any function returns its first parameter", OW, "return bool(rets) and all(it(v) for v, _g in rets)", "return bool(rets)", "new_object_is_followed")
m("one that calls itself is walked for ever", OW, "        if fn in self._doing or fn in through or not", "        if fn in through or not", "new_object_is_followed")
_ENDS = "ends_in_a_jump_returns"
m("a jump at a function's end returns nothing", OW, "                        self._ends_in(insn, ops, t, vals, guards, out)\n", "                        pass\n", _ENDS)
m("a jump through memory returns nothing", OW, "if t is not None else ops[0].type == X86_OP_MEM:", "if t is not None else False:", _ENDS)
m("a switch's jump returns", OW, "if t is not None else ops[0].type == X86_OP_MEM:", "if t is not None else True:", _ENDS)
m("a constructor that ends in another's is none", OW, "if value is None and t is not None and own(this) else value", "if False else value", _ENDS)
m("what a jump at the end goes to is not asked", OW, "return v[0][2] == i and self.itself(v[0][1], 0, (*through, fn))", "return v[0][2] == i", _ENDS)
m("the parameter it is handed on as is not asked", OW, "return v[0][2] == i and self.itself(v[0][1], 0, (*through, fn))", "return self.itself(v[0][1], 0, (*through, fn))", _ENDS)
m("two that end in each other are asked for ever", OW, "        if fn in self._doing or fn in through or not", "        if fn in self._doing or not", _ENDS)
m("operator new's own jump makes one of no length", BI, " - set(found) - set(news)) if", " - set(found)) if", _ENDS)
m("a place in a new object is the object", OW, "                if of_object(what) and what[1:4] == ((), 0, 8):\n                    rec.born", "                if of_object(what):\n                    rec.born", "setter_stores")
m("what a caller hands on is nothing new", OW, "made = tuple(fresh[g[0]] if g is not None and g[1:4] == ((), 0, 8) else None for g in given)", "made = ()", "setter_stores")
m("a place handed on is the object", OW, "made = tuple(fresh[g[0]] if g is not None and g[1:4] == ((), 0, 8) else None for g in given)", "made = tuple(fresh[g[0]] if g is not None else None for g in given)",
  "setter_stores")
m("a new object is a parameter", OW, "        return (GIVEN, v[0]) if v[0] < len(PARAMS) else None\n", "        return GIVEN, v[0]\n", "is_no_parameter")

# -- what is done to one
m("the last function it is handed to builds it", BI, "return size, min(((a, f) for f, a in", "return size, max(((a, f) for f, a in", "new_object_is_followed")
m("a new object's address is any value", OW, 'use = "address" if fresh[r] is not None or b[r]', 'use = "address" if b[r]', "new_objects_address")
m("another module's function builds it", OW, " and t is not None and self._ours(t):", " and t is not None:", "new_object_is_followed")
m("any jump is to another module", OW, 'return first is None or mnemonic(first) != "jmp" or slot_of(first, fn) is None', 'return first is None or mnemonic(first) != "jmp"', "new_object_is_followed")
m("what makes it for a function does nothing to it", BI, " + (self._whole(*by) if by is not None else [])", "", "after_a_function_made_it")
m("the functions of its table are not read", BI, "        if tables and self.inner.one_line(tables):\n", "        if False:\n", "functions_of_its_table")
m("two tables are always one class's", BI, "        if tables and self.inner.one_line(tables):\n", "        if tables:\n", "tables_of_no_one_class")
m("what lies past its end is its", BI, "                if p[0] + min(w or 1 for _u, w in uses) > size:\n", "                if False:\n", "functions_of_its_table")
m("objects of two kinds are one", BI, "if len(kinds) == 1 else None\n    return out\n", "if kinds else None\n    return out\n", "lead_to_one_kind")
m("members of one type lead to the first", BI, "return rows[0] if rows and None not in rows and len({r[:2] for r in rows}) == 1 else None", "return rows[0] if rows else None", "members_of_one_type")
m("who makes it is what it is", BI, "len({r[:2] for r in rows}) == 1", "len(set(rows)) == 1", "members_of_one_type")
m("a step too far is read", BI, "        if len(p) > 1:\n            continue ", "        if False:\n            continue ", "has_what_its_object_has")
m("what lies behind its own pointers is its", BI, "            if len(q) == 1:\n                add(cls, p + q, uses)\n", "            add(cls, p + q, uses)\n", "has_what_its_object_has")
m("the tables stored in it are not told", BI, "KINDS = (\"handed\", \"given\", \"images\", \"asked\")", "KINDS = (\"handed\", \"given\", \"asked\")", "has_what_its_object_has or constructor_does")
m("what reaches past its end is not told", BI, "            beyond[owner(cls, p[0]), p[0]] = sorted(what_[\"past\"])\n", "            pass\n", "has_what_its_object_has")

# -- one constructor, one type
m("a constructor of a part builds the whole", BI, "        return one.size - 8 < max(", "        return 0 < max(", "members_of_one_type")
m("a constructor that leaves 8 bytes builds the whole", BI, "        return one.size - 8 < max(", "        return one.size - 8 <= max(", "members_of_one_type")
m("a function that returns nothing is a constructor", BI, "if one.size is None or one.by is None or not self.reach.walks.itself(one.by):", "if one.size is None or one.by is None:", "members_of_one_type")
m("another table at the start is the same class's", BI, 'same.setdefault((one.by, one.size, frozenset(what_["images"].get((0,), ()))), set())', "same.setdefault((one.by, one.size), set())",
  "members_of_one_type")
m("another length is the same class's", BI, 'same.setdefault((one.by, one.size, frozenset(', "same.setdefault((one.by, frozenset(", "members_of_one_type")
m("one member is of one type", BI, "key=lambda x: min(x[1])) if len(those) > 1]", "key=lambda x: min(x[1]))]", "members_of_one_type")
m("the pointers to one constructor's objects are of several types", PD, ' + got["one_type"])', ")", "pointers_to_one_constructors_objects", TP)
m("what one constructor builds is no class's", FD, '"beyond": beyond, "one_type": one_type}', '"beyond": beyond, "one_type": []}', "a_classs_members")

# -- the classes' members
m("the walk knows no operator new", FD, "Builders(reader.pe), news, makers, looks)", "Builders(reader.pe), frozenset(), makers, looks)", "a_classs_members")
m("the walk knows no function that makes one", FD, "Builders(reader.pe), news, makers, looks)", "Builders(reader.pe), news, looks=looks)", "a_classs_members")
m("an object in place makes none", IN, 'for name in ("handed", "given", "images", "asked", "born"):', 'for name in ("handed", "given", "images", "asked"):', "a_classs_members")
m("what an object in place makes is not its holder's", FD, '(given, "given"), (born, "born")):', '(given, "given")):', "a_classs_members")

# -- how long one is
m("a length is known where members differ", PD, 'new = births.one_kind(got["made"][at] for at in sorted(those) if at in got["made"])',
  'new = next((got["made"][at] for at in sorted(those) if got["made"].get(at)), None)', "how_long_an_object_is", TP)
m("a length nothing says is told", PD, "if new is not None and new.size else {}", "if new is not None else {}", "how_long_an_object_is", TP)
m("one build's length is both's", PD, "if len(sizes) == 1 and None not in sizes else None", "if len(sizes - {None}) == 1 and (sizes := sizes - {None}) else None", "how_long_an_object_is", TP)
m("two builds' lengths may differ", PD, ' or len({o["size"] for o in (x[n], y[n]) if "size" in o}) > 1))}', "))}", "how_long_an_object_is", TP)
m("one build alone tells no length", PD, ' if "size" in o}) > 1))}', '} if False else {x[n].get("size"), y[n].get("size")}) > 1))}', "how_long_an_object_is", TP)
m("a view ends with its last field", CP, 'return v["entry"] if "entry" in v else v["whole"][0] if v.get("whole") else None', 'return v.get("entry")', "as_long_as_its_object", TP)
m("what builds one is not told", CP, "        out.append(f\"{inner}// {_hx(v['whole'][0])} bytes, as built by {arrays.where(v['whole'][1])}\")\n", "        pass\n", "as_long_as_its_object", TP)
m("a view does not know its object's length", PD, '"whole": o["whole"],\n                "below"', '"whole": None,\n                "below"', "as_long_as_its_object", TP)
