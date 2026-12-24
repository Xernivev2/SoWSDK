# SPDX-License-Identifier: MIT
"""Mutants for the functions the exe's own texts name (roadmap 3.20: tests/test_said.py)."""

MUTANTS = []


def m(label, old, new, select, path="said", tests="test_said"):
    MUTANTS.append((f"named functions: {label}", f"sdkgen/{path}.py", old, new, [f"tests/{tests}.py", "-k", select], False, None))


SAYS, ONE, WHOSE = "the_name_a_text_says", "a_name_is_one_functions", "the_class_must_be_shown"
CALLERS, READ, SCAN = "a_functions_callers", "what_is_read_of_a_named", "the_classes_the_scan_knows"
BOTH, ENGINE, SIGS = "both_builds_must_name", "the_engines_functions_are", "the_builds_signatures_are"
IDS, DECLARED, REPORTS = "the_ids_are_the_confirmed", "a_saved_objects_functions", "the_reports_say_what_is_proven"

# -- the names
m("a name anywhere is the speaker's", 'NAME = re.compile(r"(?:^|\\bin )', 'NAME = re.compile(r"(?:^|\\bin |\\bby )', SAYS)
m("only the first name is read", "for m in NAME.finditer(text)]", "for m in list(NAME.finditer(text))[:1]]", SAYS)
m("a constructor's name is a function's", 'if function.lstrip("~") == cls or function == "operator":', 'if function == "operator":', ONE)
m("a destructor's name is a function's", 'function.lstrip("~") == cls', "function == cls", ONE)
m("an operator has a name", ' or function == "operator":', ":", ONE)
m("a load no flow reaches is passed over", "        if None in fns:\n", "        if fns == {None}:\n", ONE)
m("several functions say one name", "        elif len(fns) != 1:\n", "        elif len(fns) > 9:\n", ONE)
m("a function may say several", "        elif len(says[min(fns)]) != 1:\n", "        elif len(says[min(fns)]) > 9:\n", ONE)

# -- whose they are
m("the outer class is the class", r're.compile(r"\.\?A[UV](\w+)@")', r're.compile(r"\.\?A[UV]\w+@(\w+)@")', WHOSE)
m("RTTI comes before the class list", "return {**of, **named}", "return {**named, **of}", WHOSE)
m("any owner will do", '        if name.partition("::")[0] in of:\n', "        if of:\n", WHOSE)
m("another class's is a lead", "        elif of:\n            refused[name]", "        elif len(of) > 1:\n            refused[name]", WHOSE)
m("another class's is kept", "if n not in others}", "}", READ)
m("whose it is is not said", '"own": n in own', '"own": True', READ)
m("a constructor's text names no table", '{int(r["table"], 16): r["class"] for r in named if r["table"]}', "{}", SCAN, "arguments")
m("the class list names no table", ", **own.named}\n", "}\n", SCAN, "arguments")

# -- their callers
m("a jump is no call", "        if h is not None and h != f and any(", "        if h is None and any(", CALLERS)
m("any byte is a jump", 'any(i.address - d.base == s and mnemonic(i) == "jmp" for blk in (d.flow(h) or {}).values() for i in blk)', "True", CALLERS)
m("a jump comes back", "s, 5, True))", "s, 5, False))", CALLERS)

# -- the builds together
m("one build is enough", "set.intersection(*map(set, rows.values()))", "set.union(*map(set, rows.values())) & set(next(iter(rows.values())))", BOTH)
m("one build may show whose it is", "min(how) if None not in how else None", 'min(how - {None}, default=None)', BOTH)
m("the object of any name", 'return "saved" if object_ == row["name"].partition("::")[0] else None', 'return "saved" if object_ else None', BOTH)
m("a lead has an ID", 'for n, r in those.items() if r["how"] is not None} for b in cats}', "for n, r in those.items()} for b in cats}", BOTH + " or " + IDS)
m("a name another build refuses is one's alone", '{*rows[b], *_of(c)["refused"]}', "{*rows[b]}", BOTH)
m("the engine's functions are named twice", "        if any(mine[b][\"function\"] in _in_tables(c) for b, c in cats.items()):\n            continue\n", "", ENGINE)
m("a nameless slot's function is not said", 'if s.get("name")} if (cat', "} if (cat", ENGINE)
m("the first build's signature is all", "            sig, why = enginedoc.together(sig, other)\n", "            why = enginedoc.together(sig, other)[1]\n", SIGS)
m("what they contradict is not said", "            against += [f\"{name}: {x}\" for x in why]\n", "", SIGS)
m("the comparison agrees whatever it finds", 'out["agree"] and not out["said"]["differ"]', 'out["agree"]', SIGS, "catalog")

# -- the IDs, the headers and the reports
m("a text's name comes before Lua's", "{**named[b], **address_ids(c)}", "{**address_ids(c), **named[b]}", IDS, "addresses")
m("the pairs know no text's names", 'of_builds({"a": a, "b": b}).values()', "address_ids(a), address_ids(b)", IDS, "addresses")
m("a list that is cut short is called", ' and r["status"] in enginedoc.WHOLE:\n', ":\n", DECLARED)
m("a table's method is the object's", 'if r["how"] == "saved" and name', "if r[\"how\"] and name", DECLARED)
m("another object's is its", ' and name.partition("::")[0] == cls and', " and", DECLARED)
m("an unproven parameter is 8 bytes", 't or UNSIGNED.get(w, "uint64")', 't or "uint64"', DECLARED + " or " + REPORTS)
m("the functions stand after the struct", "[*struct[:-1], *calls, struct[-1]]", "[*struct, *calls]", DECLARED, "emit_saved")
m("a list that is cut short looks whole", ' else ["..."]\n', " else []\n", REPORTS)
m("a lead is measured", "{'MEASURED' if r['how'] else 'LEAD'}", "MEASURED", REPORTS)

MUTANTS += [(f"headers: {label}", "sdkgen/__main__.py", old, new, ["tests/test_said.py", "-k", "headers_have_the_named"], True, None) for label, old, new in [
    ("a saved object has none of its functions", ", work, said.together({b: cats[b] for b in first})[0],", ", work, None,"),
    ("the report leaves the named functions out", "                            + said.derived_lines({b: cats[b] for b in first})\n", ""),
]]
