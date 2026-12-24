# SPDX-License-Identifier: MIT
"""Mutants of roadmap 3.21: the database's categories in the game's code (categories.py, and what the walks, the Lua helpers and the argument walk
say of records) and the parameters, results and members that are records (recordparams.py, recordtypes.py)."""

MUTANTS = []
CA, OW, DB, LF, LH = "sdkgen/categories.py", "sdkgen/objwalk.py", "sdkgen/database.py", "sdkgen/luaforms.py", "sdkgen/luahelpers.py"
RP, RT, AF, RE = "sdkgen/recordparams.py", "sdkgen/recordtypes.py", "sdkgen/argflow.py", "sdkgen/returns.py"
ED, EC, ES, MA = "sdkgen/emit_db.py", "sdkgen/emit_cpp.py", "sdkgen/emit_saved.py", "sdkgen/__main__.py"
TC, TP, TT = "tests/test_categories.py", "tests/test_recordparams.py", "tests/test_recordtypes.py"


def m(label, path, old, new, select, test=TC, headers=False, needs=None):
    MUTANTS.append((f"categories: {label}", path, old, new, [test, "-k", select], headers, needs))


# -- what finds a record -------------------------------------------------------------------------------
m("a search may find nothing", CA, "(made.records.get((\"Some/Category\", n), 0) if many else 0):\n", "(made.records.get((\"Some/Category\", n), p.reg[\"rax\"]) if many else 0):\n", "a_search_is_tried")
m("a search of none may read one", CA, " + [(names[1], 0)]:\n            p = made.give(Program(pe, None, insns))\n            p.put_bytes(OUT, struct.pack(\"<I\"", ":\n            p = made.give(Program(pe, None, insns))\n            p.put_bytes(OUT, struct.pack(\"<I\"", "a_search_is_tried")
m("a function that crashes finds one", CA, "    except EmuError:\n        return False\n    return True\n", "    except EmuError:\n        return True\n    return True\n", "a_search_is_tried")
m("a finder may lose a record", DB, "(made.records.get((\"Some/Category\", n), 0) if category else 0):", "(made.records.get((\"Some/Category\", n), 0) if category else 0) and p.reg[\"rax\"]:", "finds_a_record", "tests/test_database.py")
m("a finder is asked of no category", DB, "[(n, at) for n in names] + [(names[1], 0)]:", "[(n, at) for n in names]:", "finds_a_record", "tests/test_database.py")
m("a finder may read the category's hash", DB, "struct.pack(\"<II\", hash_of(n), hash_of(\"Some/Category\"))", "struct.pack(\"<II\", hash_of(n), hash_of(n))", "finds_a_record", "tests/test_database.py")
m("what is handed a record finds none", CA, "for t in sorted(handed) if searches(pe, t)}", "for t in sorted(handed) if False}", "finders_and_what")
m("what hands a category on finds none", CA, "    new, ask = set(finders), into\n", "    new, ask = set(), set()\n", "finders_and_what")
m("what a finder is called by is not asked", CA, "        ask = ask | {c for t in new for c in callers(t)}\n", "", "finders_and_what or give_a_record")
m("a finder returns any category's", CA, "one[:2] if one is not None and of_object(one) and self._records(one) else None", "one[:2] if one is not None and of_object(one) else None", "finders_and_what")
m("what any place holds is a category's", CA, "v[1][-1:] == (FIRST,) and v[2:4] == (0, 8)", "v[2:4] == (0, 8)", "finders_and_what or hands_on")
m("a function that gives a finder's gives none", CA, "        ask = {c for t in got for c in callers(t)}\n    return how, gives\n", "        ask = set()\n    return how, gives\n", "give_a_record")
m("a function that gives two categories' gives the first's", CA, "    return those.pop() if len(those) == 1 else None\n", "    return min(those, key=str) if those else None\n", "give_a_record or every_call_returns")
m("a function that may give null gives none", CA, " - {num(0)[:4]}\n", "\n", "every_call_returns or give_a_record or finders_and_what")

# -- what the walks follow -----------------------------------------------------------------------------
m("a finder's result is not known", OW, "        if t in self.looks.finders:\n", "        if False:\n", "is_stored or give_a_record")
m("a finder finds in whatever it is given", OW, "        return v if self._records(v) else None\n", "        return record_of(\"Quest/Quests\")\n", "give_a_record")
m("a record's category is not kept", OW, "            v = None if v is None else vals.get((FRAME, v[2] + d)) if v[0] == FRAME else self._read(v, d, 8)\n", "            v = None\n", "is_stored or give_a_record")
m("a global of a category holds none", OW, "                if at in self.looks.kept and m == \"mov\" and src.size == 8:\n", "                if False:\n", "is_stored or give_a_record")
m("a part of a category's address is one", OW, "if isinstance(v[0], tuple) and v[0][0] == KEPT and (disp, size) == (LAID[\"first_record\"], 8) else None", "if isinstance(v[0], tuple) and v[0][0] == KEPT and disp == LAID[\"first_record\"] else None", "followed_to_its_records")
m("any place of a category holds its records", OW, "if isinstance(v[0], tuple) and v[0][0] == KEPT and (disp, size) == (LAID[\"first_record\"], 8) else None", "if isinstance(v[0], tuple) and v[0][0] == KEPT and size == 8 else None", "followed_to_its_records")
m("a setting's value is a category's record", OW, " and v[0][0] == SETTING and v[0][1].startswith(\"[\")\n", " and v[0][0] == SETTING\n", "followed_to_its_records")
m("a record picked by a number is lost", OW, "                if self._records(v) and (m == \"add\" or not src.mem.disp):\n", "                if False:\n", "is_stored")
m("only the base is a record", OW, " else (src.mem.base, src.mem.index) if m == \"lea\" and src.mem.index else ():", " else (src.mem.base,) if m == \"lea\" and src.mem.index else ():", "is_stored")
m("only the first of two added is a record", OW, "            for r in (dst.reg, src.reg) if m == \"add\"", "            for r in (dst.reg,) if m == \"add\"", "is_stored")
m("a place in a record picked by a number is one", OW, "                if self._records(v) and (m == \"add\" or not src.mem.disp):\n", "                if self._records(v):\n", "is_stored")
m("a place in a record is one", OW, "            return v if by % RECORD[\"size\"] == 0 and size == 8 else None        # the next one\n", "            return v\n", "is_stored")
m("the next record is none", OW, "            return v if by % RECORD[\"size\"] == 0 and size == 8 else None        # the next one\n", "            return None\n", "is_stored")
m("a category that may be null is lost", OW, "one[0][0] in (SETTING, KEPT) and other[0] in", "one[0][0] in (SETTING,) and other[0] in", "may_be_null")
m("a jump hands nothing on", OW, "                        self._goes_to(t, at, vals, out)\n", "                        if m == \"call\":\n                            self._goes_to(t, at, vals, out)\n", "hands_on")
m("a category handed on is not noted", CA, "            if self._records(v) or v is not None and isinstance(v[0], tuple) and v[0][0] == KEPT:\n", "            if self._records(v):\n", "hands_on or finders_and_what")
m("only the first parameter is noted", CA, "        for i, r in enumerate(PARAMS):\n            v = vals.get(r)\n", "        for i, r in enumerate(PARAMS[:1]):\n            v = vals.get(r)\n", "hands_on")

# -- what the records are read as ----------------------------------------------------------------------
m("a getter's other parameters are records", CA, "                if g in takes:\n", "                if g in takes or True:\n", "read_as")
m("the names of the arguments are the globals'", CA, "                a[\"fetch\"][\"category\"] = of.get(a[\"fetch\"][\"category\"])\n", "                pass\n", "are_named")
m("a category's name's case counts", CA, "category.replace(\"/\", \".\").lower())) is not None", "category.replace(\"/\", \".\"))) is not None", "the_type_a_name_says")
m("one build's getters are enough", CA, "set().union(*each) if each and all(each) else set()", "set().union(*each)", "type_of_a_categorys")
m("a name says more than the getters", CA, "types.lowest(uses | ({name} if name else set()))", "types.lowest({name} if name else uses)", "type_of_a_categorys")
m("getters that say another type are not told", CA, "        elif uses:\n            against.append(", "        elif False:\n            against.append(", "type_of_a_categorys")
m("a category of no known type has one", CA, "of[c][\"type\"] if c in of else None} for c in names}", "of[c][\"type\"] if c in of else \"\"} for c in names}", "type_of_a_categorys")

# -- what Lua hands on ---------------------------------------------------------------------------------
LB = "tests/test_luaforms.py"
m("a record fetch takes any buffer", LF, " or a1.get(\"rcx\") != buffer \\\n", " \\\n", "a_record_fetch", LB)
m("a record fetch takes any category", LF, " or a1.get(\"rdx\") != (\"in\", \"rdx\")", "", "a_record_fetch", LB)
m("a record fetch may return another value", LF, " or {r[0] for r in hr.walk(fn).rets} != {(\"ret\", find)}", "", "a_record_fetch", LB)
m("a record fetch reads anything", LF, "a0.get(\"rdx\") != L or ", "", "a_record_fetch", LB)
m("what a record fetch asks need not find one", LF, " or not finds_record(hr.pe, find)", "", "a_record_fetch", LB)
AA = "tests/test_argflow.py"
m("a place behind the global is the category", AF, "if v and v[0] == \"gp\" and v[2:] == ((), 0) else None", "if v and v[0] == \"gp\" else None", "looked_up_in_a_category", AA)
m("any fetch looks in a category", AF, "                            if \"category\" in (self.helper(t) or {}):\n", "                            if True:\n", "looked_up_in_a_category", AA)
m("two categories are one", AF, "        return next(iter(globals_)) if len(globals_) == 1 else None\n", "        return min(globals_, key=str)\n", "looked_up_in_a_category", AA)
m("a list is a record", RE, "        return RECORD if \"list\" not in forms else \"void*\"\n", "        return RECORD\n", "test", "tests/test_returns.py")
m("a record is pushed as any pointer", RE, "        return RECORD if \"list\" not in forms else \"void*\"\n", "        return \"void*\"\n", "test", "tests/test_returns.py")
m("an argument's category is not said", "sdkgen/arguments.py", "**({\"category\": v[\"category\"]} if \"category\" in v else {})}", "}", "the_category_an_argument", AA, needs="steam-1.21")
m("the fetch's category is not asked", LH, "                return {**out, **(luaforms.record_fetch(self, fn) or {})}\n", "                return out\n", "struct_fetch_through", "tests/test_luahelpers.py", needs="steam-1.21")

# -- what a parameter is handed to ---------------------------------------------------------------------
m("a getter takes its record anywhere", RP, "                if not j and (t in takes or t == search):\n", "                if t in takes or t == search:\n", "hands_its_parameters", TP)
m("the search is no getter", RP, "                if not j and (t in takes or t == search):\n", "                if not j and t in takes:\n", "hands_its_parameters", TP)
m("the search is a getter of a type", RP, "by.setdefault(takes.get(t, \"\"), t)", "by.setdefault(takes.get(t, \"?\"), t)", "hands_its_parameters", TP)
m("only the first parameter is read", RP, "        for i in range(len(PARAMS)):\n", "        for i in range(1):\n", "hands_its_parameters", TP)
m("an argument by reference is a record", RP, " or p.get(\"by_reference\"))", ")", "lua_methods_look_up", TP)
m("an argument converted is a record", RP, "not (p.get(\"conv\") or ", "not (", "lua_methods_look_up", TP)
m("what a call makes of a record is one", RP, " or p.get(\"through\")", "", "lua_methods_look_up", TP)
m("anything a Lua method hands on is a record", RP, "fetch and _as_it_came(p):", "fetch:", "lua_methods_look_up", TP)
m("a slot's call says nothing", RP, "if to[\"kind\"] == \"slot\" else None\n", "if False else None\n", "lua_methods_look_up", TP)
m("a category that is not known is left out", RP, "                if \"category\" in fetch and", "                if fetch.get(\"category\") and", "lua_methods_look_up", TP)

# -- the rules of a parameter and a result ---------------------------------------------------------------
m("one build alone shows a record", RP, "        if not all(any(read[b]) or asked[b] for b in at):\n", "        if not any(any(read[b]) or asked[b] for b in at):\n", "read_as_a_record", TP)
m("one build alone shows the type", RP, "        if all(needs.values()):\n", "        if any(needs.values()):\n", "read_as_a_record", TP)
m("several lines have no type", RP, "        return self.types.lowest(keys) or self.types.shared(keys)\n", "        return self.types.lowest(keys)\n", "read_as_a_record", TP)
m("one line has its highest type", RP, "        return self.types.lowest(keys) or self.types.shared(keys)\n", "        return self.types.shared(keys)\n", "read_as_a_record", TP)
m("the search says a type", RP, "for by in read[b] for t, g in by.items() if t} for b in at}", "for by in read[b] for t, g in by.items()} for b in at}", "read_as_a_record", TP)
m("any getter's address is shown", RP, "min(by.values(), key=lambda g: int(g, 16))", "min(by.values())", "read_as_a_record", TP)
m("a category not known is left out", RP, "        if those and None not in kinds:\n", "        kinds.discard(None)\n        if kinds:\n", "that_lua_looks_up", TP)
m("several categories have the lowest type", RP, "            return Shown(self.types.shared(kinds), \"Lua looks it up", "            return Shown(self.types.lowest(kinds), \"Lua looks it up", "that_lua_looks_up", TP)
m("what Lua looks up says more than the code", RP, "        if all(needs.values()):\n", "        if all(needs.values()) and not those:\n", "that_lua_looks_up", TP)
m("the result of one is every one's", RP, "        if not those or None in those:\n", "        those.discard(None)\n        if not those:\n", "what_a_function_returns", TP)
m("a result has the lowest type", RP, "None if None in kinds else self.types.shared(kinds)", "None if None in kinds else self.types.lowest(kinds) or \"Combat.Base/Base\"", "what_a_function_returns", TP)
m("a result of no known type has the others'", RP, "None if None in kinds else self.types.shared(kinds)", "self.types.shared(kinds - {None})", "what_a_function_returns", TP)
m("a parameter with a type loses it", RP, "self.parameter(at, calls, i) if t in UNTYPED else None", "self.parameter(at, calls, i)", "takes_the_types", TP)
m("eight bytes are no record", RP, "UNTYPED = (\"db::Record*\", \"void*\", \"uint64\")", "UNTYPED = (\"db::Record*\", \"void*\")", "takes_the_types", TP)
m("the name keeps the old prefix", RP, "t, n = new, prefix(new) + n[len(prefix(t)):]", "t, n = new, n", "takes_the_types", TP)
m("a function without an object has one", RP, "enumerate(sig[\"params\"], first):", "enumerate(sig[\"params\"], 1):", "takes_the_types", TP)
m("a result that is a number is a record", RP, "        if ret in UNTYPED[:2]:\n", "        if ret:\n", "takes_the_types", TP)
m("the member returned says nothing", RP, "Shown(member[\"type\"], member[\"how\"]) if member is not None else self.result(at)", "self.result(at)", "takes_the_types or functions_of_a_class", TP)
m("an open list's comment is as it was", RP, "                reads[i - first:i - first + 1] = [(x, new, k) for x, _t, k in reads[i - first:i - first + 1]]\n", "", "takes_the_types", TP)
_GETS = "what_a_getter_returns"
m("what a method returns is another's", RP, "first, held.get(f[\"name\"]))", "first, min(held.values(), default=None, key=str))", "functions_of_a_class", TP)
m("a getter returns the first member on its way", RP, "        for off in path:\n            cls, name = on\n", "        for off in path[:1]:\n            cls, name = on\n", _GETS, TP)
m("a base's member is no member", RP, "at = (owner(cls, off) if cls else name, off)", "at = (cls if cls else name, off)", _GETS, TP)
m("what one pointer alone shows is not known", RP, "            if at not in held and cls and name:\n", "            if False:\n", _GETS, TP)
m("an object of no class has no members", RP, "leads.get(at, (None, None))", "(leads.get(at, (None, None))[0], None)", _GETS, TP)
m("a pointer nothing is known behind leads on", RP, "leads.get(at, (None, None))", "leads.get(at, on)", _GETS, TP)
m("one build's function is enough", RP, "there = {b: [by[f[\"name\"]]] for b, by in at.items() if f[\"name\"] in by}", "there = {b: [by[f[\"name\"]]] for b, by in list(at.items())[:1] if f[\"name\"] in by}", "functions_of_a_class", TP)
m("the declarations judged together are apart", RP, "for c, i in (k, *same) for f in", "for c, i in (k,) for f in", "functions_of_a_slot", TP)
m("the Lua methods of a slot say nothing", RP, "{b: [(e, k[1]) for e in g.get(\"evidence\") or ()] for b in classes}", "{b: [] for b in classes}", "functions_of_a_slot", TP)

_BY_TYPE = "nothing_names_is_called_by_its_type"
m("a parameter nothing names keeps its number", RP, "    return [(t, own.get(n, n)) for t, n in params], [(own", "    return params, [(own", _BY_TYPE, TP)
m("its comment keeps the number", RP, "[(own.get(n, n), got) for n, got in said]", "said", _BY_TYPE, TP)
m("two parameters have one name", RP, "own.items() if taken[new] == 1}", "own.items()}", _BY_TYPE, TP)
m("a name another has is taken", RP, "collections.Counter([*own.values(), *(n for _t, n in params)])", "collections.Counter(own.values())", _BY_TYPE, TP)
m("a parameter Lua names is called by its type", RP, "if got.type and re.fullmatch(r\"pArg\\d+\", n)}", "if got.type and n != \"result\"}", _BY_TYPE, TP)
m("any name with a number in it is none", RP, "re.fullmatch(r\"pArg\\d+\", n)", "re.search(r\"Arg\\d+$\", n)", _BY_TYPE, TP)

# -- what a method keeps of what Lua hands it ----------------------------------------------------------
_HANDED, _HANDS, FI = "function_is_handed_is_stored or its_method_is_handed", "what_lua_hands", "sdkgen/fields.py"
m("what a function is handed is not told", OW, "        first = (fn, given, cls, NONE, tell, ())\n", "        first = (fn, given, cls, NONE, (), ())\n", _HANDED)
m("a class's method is told nothing", FI, ", tell=tells.get(f, ()))", ")", "its_method_is_handed")
m("every function is told what one is", FI, ", tell=tells.get(f, ()))", ", tell=min(tells.values(), default=(), key=str))", "its_method_is_handed")
m("two methods' two categories are the first's", RP, "if len(those := params.get(i, ())) == 1 and None not in those else None", "if (those := params.get(i, ())) and None not in those else None", _HANDS, TP)
m("a category not known is one", RP, " == 1 and None not in those else None", " == 1 else None", _HANDS, TP)
m("a slot's call reaches no function", RP, "implementations(line, own[to], slot) if own[to] in line else ():", "():", _HANDS, TP)
m("a category's name is not known", RP, "of.get(c, c if c in held else None)", "of.get(c)", _HANDS, TP)

# -- the members ---------------------------------------------------------------------------------------
_KEEPS, _HOLDS = "keeps_a_record", "holds_a_record"
m("another object's field is its own", RP, "        if f[\"target\"][\"kind\"] == \"field\" and f[\"target\"][\"owner\"] == \"self\":\n", "        if f[\"target\"][\"kind\"] == \"field\":\n", _KEEPS, TP)
m("a part of a record is one", RP, " and _as_it_came(p) and p[\"width\"] == 8:\n", " and _as_it_came(p):\n", _KEEPS, TP)
m("a record converted is one", RP, " and _as_it_came(p) and p[\"width\"] == 8:\n", " and p[\"width\"] == 8:\n", _KEEPS, TP)
m("any argument stored is a record", RP, "                if p[\"arg\"] in looked and", "                if", _KEEPS, TP)
m("what a member leads to is its own", RP, "            if int(k) in looked and len(path[\"offsets\"]) == 1:\n", "            if int(k) in looked:\n", _KEEPS, TP)
m("any argument the method stores is a record", RP, "            if int(k) in looked and len(path[\"offsets\"]) == 1:\n                out.setdefault(int(path[\"offsets\"][0], 16), []).append(looked[int(k)] or \"\")\n",
  "            if len(path[\"offsets\"]) == 1:\n                out.setdefault(int(path[\"offsets\"][0], 16), []).append(looked.get(int(k)) or \"\")\n", _KEEPS, TP)
m("what is pushed as anything is a record", RP, " if p.get(\"form\") == \"record\"):\n", "):\n", _KEEPS, TP)
m("another function's result is the method's", RP, " and x[\"call\"].get(\"function\") == (method or {}).get(\"function\") and len(path) == 1:", " and len(path) == 1:", _KEEPS, TP)
m("a record a member leads to is a member", RP, ".get(\"function\") and len(path) == 1:\n", ".get(\"function\") and path:\n", _KEEPS, TP)
m("a member of any width is a record", RP, "            if m.type in (\"uint64\", \"ptr\") and (found or", "            if (found or", _HOLDS, TP)
m("a method's other members are records", RP, "for p in m.proof if m.offset in keeps.get(p, ())]", "for p in m.proof if keeps.get(p)]", _HOLDS, TP)
m("a text property is a record", RP, " for r in properties if r[\"type\"] == \"record\"}", " for r in properties}", _HOLDS, TP)
m("a property's record is wherever it names", RP, "any(named.get(p) == m.offset for p in m.proof)", "any(p in named for p in m.proof)", _HOLDS, TP)
m("a pointer keeps a number's name", RP, "\"m_p\" + m.name[3:]", "m.name", _HOLDS, TP)
m("where Lua looks is not said", RP, ", which Lua looks up in {' and '.join(where)}.\" if where else recordtypes.ALONE)", ".\" if where else recordtypes.ALONE)", "holds_a_record", TP)
m("a record is one twice", RT, "m.evidence.rstrip().removesuffix(ALONE)", "m.evidence.rstrip()", "another_rule_names_takes_the_type", TT)
m("every type begins with a consonant", RT, "a{'n' if kind[:1] in tuple('AEIO') else ''} {kind}record", "a {kind}record", "what_is_said_of_it", TT)

# -- what is said ----------------------------------------------------------------------------------------
m("a comment names every category", RP, "', '.join(got.categories[:MOST])}\" + (f\" and {len(got.categories) - MOST} more\" if len(got.categories) > MOST else \"\")", "', '.join(got.categories)}\"", "comment_says", TP)
m("a comment names a parameter of no category", RP, "                   for n, got in sig.get(\"records\", ()) if got.categories)", "                   for n, got in sig.get(\"records\", ()))", "comment_says", TP)
m("the builds differ where one names no function", RP, "k[0].startswith(LUA) or all(k[0] in by for by in names)}", "True}", "builds_together", TP)
m("the builds agree on any type", RP, "{(n, i): sorted(t for t in of if t) for n, f", "{(n, i): [\"\" for t in of if t] for n, f", "builds_together", TP)
m("the builds agree on any category", RP, "k): x[\"fetch\"][\"category\"] for r in cat[", "k): \"\" for r in cat[", "builds_together", TP)
m("a class without a table has functions", RP, "        if c[\"vtable\"][\"status\"] == \"resolved\":\n            out.update({f\"{c['name']} slot", "        if True:\n            out.update({f\"{c['name']} slot", "builds_together", TP)
m("the report counts all as typed", RP, "    typed = sum(\"| not known |\" not in x for x in lines)\n", "    typed = len(lines)\n", "the_report", TP)
m("the report hides a contradiction", RP, "(\"; \".join(against) or \"none\")", "\"none\"", "the_report", TP)
m("a header names a struct it does not declare", EC, "recordtypes.structs((), recordparams.types_in(calls))[:-1] + ", "", "header_declares_what", TP)
m("a script's comment says no category", EC, "for b, a in f[\"at\"]) + recordparams.note(f))\n        # an attribute", "for b, a in f[\"at\"]))\n        # an attribute", "header_declares_what", TP)
m("a struct says where no records of its lie", ED, "for of in [self.holds.get(key(row))] if of),", "for of in [self.holds.get(key(row)) or [\"\"]]),", "where_its_records_lie", "tests/test_emit_db.py")
m("a struct says where any of its path lie", ED, "self.holds.get(key(row))", "next((v for k, v in sorted(self.holds.items()) if k.split(\"/\")[0] == row[\"path\"]), None)", "where_its_records_lie", "tests/test_emit_db.py")

# -- the pointers -----------------------------------------------------------------------------------------
_ONLY = "where_only_records"
m("one build's records are enough", RT, "        only = not wider and all(s.records and not s.more for s in found.values())\n", "        only = not wider and any(s.records and not s.more for s in found.values())\n", _ONLY, TT)
m("records beside another store are enough", RT, "all(s.records and not s.more for s in found.values())", "all(s.records for s in found.values())", _ONLY, TT)
m("records under a copy of several fields are enough", RT, "        only = not wider and all(", "        only = all(", _ONLY, TT)
m("a record of no known type is another store", RT, "other, more = other or not to, more or not one", "other, more = other or not to, more or not to", "what_a_places_uses_show or " + _ONLY, TT)
m("a category's type is not its records'", RT, "setting.get(\"is\") or types.of_path", "types.of_path", "a_category_leads_to or records_of_a_category", TT)
m("a category is named a setting", RT, "f\"a record of the category {setting[1:-1]} is stored in it\" if setting.startswith(\"[\") else ", "", "records_of_a_category", TT)
m("a record of no type stays one", RT, "m.type in (\"ptr\", f\"record:{ANY}\") and m.published:", "m.type == \"ptr\" and m.published:", "another_rule_names_takes_the_type", TT)
m("the types functions name are not declared", RT, "for t in [*(m.cpp_type for m in members), *types] for n in", "for t in [*(m.cpp_type for m in members)] for n in", "header_declares_the_records", TT)

# -- what a category's name says ---------------------------------------------------------------------------
_SAYS = "the_type_a_name_says"
m("a plural is another word", CA, " else w.removesuffix(\"s\") for w in said)", " else w for w in said)", _SAYS)
m("a word in -ies has no singular", CA, "w[:-3] + \"y\" if w.endswith(\"ies\") else ", "", _SAYS)
m("the plural of initials is two words", CA, "[A-Z]+(?:s(?![a-z])|(?![a-z]))|", "[A-Z]+(?![a-z])|", _SAYS)
m("the words of a path have one case", CA, "said = (w.lower() for w in", "said = (w for w in", _SAYS)
m("a type's own name says nothing", CA, "for said in {words(k.rpartition(\"/\")[0]), words(k)}:", "for said in {words(k.rpartition(\"/\")[0])}:", _SAYS)
m("only a type's own name says something", CA, "for said in {words(k.rpartition(\"/\")[0]), words(k)}:", "for said in {words(k)}:", _SAYS)
m("two words are written by their initials", CA, "if len(said) > 2 else part", "if len(said) > 1 else part", _SAYS)
m("no part is written by its initials", CA, " or self.by.get(words(short(category))) or ()", " or ()", _SAYS)
m("one of two types of the same words is meant", CA, "return next(iter(got)) if len(got) == 1 else None", "return min(got) if got else None", _SAYS)
m("a type's very path says no more than its words", CA, "        if (same := self.of_path.get(category.replace(\"/\", \".\").lower())) is not None:\n            return same\n", "", _SAYS)

# -- the headers ------------------------------------------------------------------------------------------
_IN = "declarations_in_the_headers"
m("a method's parameters are untyped", MA, "        methods, statics = known.functions(methods,", "        _methods, statics = known.functions(methods,", _IN, TP, True)
m("no getter returns a member's record", MA, "recordparams.returned(methods, records, objects, layout.owner_of)), known", "{}), known", _IN, TP, True)
m("a slot's parameters are untyped", MA, "        sigs, unnamed = known.slots(sigs, every_build), known", "        _sigs, unnamed = known.slots(sigs, every_build), known", _IN, TP, True)
m("a saved object's functions are untyped", MA, "known.method if known else dict)", "dict)", _IN, TP, True)
m("a type no declared function names is declared", EC, " if sg[\"status\"] != \"partial\"] + calls\n", "] + calls\n", _IN, TP, True)
m("a method's comment says no category", EC, "    // Lua {_users(f['evidence'])}; \" + \", \".join(f\"{b} {a}\" for b, a in f[\"at\"]) + recordparams.note(f))", "    // Lua {_users(f['evidence'])}; \" + \", \".join(f\"{b} {a}\" for b, a in f[\"at\"]))", _IN, TP, True)
m("a slot's comment says no category", EC, "{recordparams.note(sigs.get(i) or {})}", "", _IN, TP, True)
m("a saved object's function says no category", ES, "{self._where(f['at'])}{note(f)}\"", "{self._where(f['at'])}\"", _IN, TP, True)
