# SPDX-License-Identifier: MIT
"""Mutants for the engine's data and headers (roadmap 3.19: tests/test_enginedoc.py)."""

ED, EE, AD = "sdkgen/enginedoc.py", "sdkgen/emit_engine.py", "sdkgen/addresses.py"
MUTANTS = []


def m(label, path, old, new, select):
    MUTANTS.append((f"engine data: {label}", path, old, new, ["tests/test_enginedoc.py", "-k", select], False, None))


# -- the root
R = "most_called or first_whose"
m("a jump through a global is no call", ED, r"\xFF[\x10\x20\x50\x60\x90\xA0]", r"\xFF[\x10\x50\x90]", R)
m("the first in the image is the most called", ED, "sorted(n.items(), key=lambda x: (-x[1], x[0]))", "sorted(n.items())", R)
m("the least called first", ED, "key=lambda x: (-x[1], x[0])", "key=lambda x: (x[1], x[0])", R)
m("a call's place is not counted", ED, "n[s.rva + m.start() + 7 + ", "n[s.rva + 7 + ", R)
m("data is searched too", ED, "        if s.executable and s.raw_size:\n", "        if s.raw_size:\n", R)
m("the engine makes one object", ED, "FEW = 2  ", "FEW = 1  ", R)
m("an object with no table is one", ED, " and bool(p.tables) for p in", " for p in", R)
m("an object within another is the engine's", ED, "p.holder is not None and p.holder[0] == 0 and", "p.holder is not None and", R)

# -- what is said of an object and a function
O = "objects_and_what or each_function or names_destructors"
m("a second table is the object's first", ED, "    return f\"{path}/{off:#x}\" if off else path\n", "    return path\n", O)
m("a place within a part is the engine's", ED, "f\"{out[p.holder[0]]}+{p.holder[1]:#x}\"", "f\"Engine+{p.holder[1]:#x}\"", "objects_and_what or within_a_part")
m("what a slot gives is not said", ED, "        if e in known.answers:\n", "        if False:\n", O)
m("a name is not said", ED, "        if e in functions:\n", "        if False:\n", O)
m("a destructor is a function", ED, "        if int(f, 16) in destructors:\n", "        if False:\n", O)
m("every call of the table is the slot's", ED, "sum(sites[\"sites\"][at][\"slot\"] == i for at", "sum(True for at", O)
m("an untyped parameter is 8 bytes wide", ED, "w if (w := WIDTH.get(as_, 8)) < 8 or x", "8 if x", O)
m("one no code uses is 8 bytes wide", ED, "w if (w := WIDTH.get(as_, 8)) < 8 or x in widths else None]", "WIDTH.get(as_, 8)]", O)
m("one of a type is 8 bytes wide", ED, "slotproof.SIZES.get(t, 8) if t else w if", "8 if t else w if", O)
m("the stack's are used by none", ED, "slotproof.with_stack(data[\"slot_returns\"], data[\"slot_params\"][\"functions\"])", "slotproof.with_stack(data[\"slot_returns\"], {})", O)
m("a name a jump leads to is no slot's", ED, "(*reader.sites.get(f, ()), *jumps.between(f, f))", "reader.sites.get(f, ())", O)
m("a caller that is none counts", ED, " if f\"{f:#x}\" in fg.calls_from(p, walks.ends)}", "}", "no_caller")
m("a call past the table's end is fine", ED, "                past.append(at)\n", "                pass\n", O)
m("the last slot is past the table's end", ED, "if site[\"slot\"] >= len(fs):", "if site[\"slot\"] >= len(fs) - 1:", O + " or control_of")
m("any register left unset is the stack", ED, "elif site.get(\"stale\", 0) >= 5 and", "elif site.get(\"stale\", 0) and", "control_of")
m("a read that may be is one", ED, ".get(\"definite\", {})):\n", ".get(\"possible\", {})):\n", "control_of")

# -- both builds
J = "as_both_builds or joined_slot"
m("the first build decides", ED, "    for p in sorted({*mine, *theirs}):\n", "    for p in sorted(mine):\n", J)
m("a list whole on one build is not", ED, "for s, those in ((a, mine), (b, theirs)) if s[\"status\"] in WHOLE]", "for s, those in ((a, mine),) if s[\"status\"] in WHOLE]", J)
m("a list ends where one build surely reads on", ED, "bool(ends) and max(ends) >= max((*mine, *theirs), default=1) and", "bool(ends) and", J)
m("an xmm register without a type is declared", ED, "and not any(x.startswith(\"xmm\") and t is None for x, t, _w in params) \\\n", "\\\n", J)
m("a position in two kinds of register is declared", ED, "        and not apart\n", "\n", J)
m("two types are the first's", ED, "x[1] != y[1]:\n            against.append(f\"position {p} is {x[1]} or {y[1]}\")\n            t = None\n", "x[1] != y[1]:\n            against.append(f\"position {p} is {x[1]} or {y[1]}\")\n", J)
m("a type narrower than what is read stands", ED, "(z[2] or 0) > slotproof.SIZES.get(t, 8) for z", "False for z", J)
m("the narrower read is the width", ED, "max((z[2] for z in (x, y) if z[2])", "min((z[2] for z in (x, y) if z[2])", J)
m("one no code uses is as wide as any", ED, "(z[2] or 0) > slotproof.SIZES", "(z[2] or 8) > slotproof.SIZES", J)
m("one of two returns stands", ED, "        ret = {\"ret\": None, \"ret_proof\": \"the builds prove different types\"}\n", "", J)
m("what one build returns is lost", ED, "    ret = a if a[\"ret\"] is not None else b\n", "    ret = a\n", J)
m("a list whose end one build shows is proven by the other's", ED, "    proof = a if a[\"status\"] in WHOLE or b[\"status\"] not in WHOLE else b\n", "    proof = a\n", J)
m("the calls are the first build's", ED, "max(a[\"calls\"], b[\"calls\"])", "a[\"calls\"]", J)

C = "builds_compared"
m("an object's size may differ", ED, "(o[\"at\"], o[\"size\"], [", "(o[\"at\"], [", C)
m("an interface's name may differ", ED, "(t[\"offset\"], t[\"interface\"], len", "(t[\"offset\"], len", C)
m("the globals may differ", ED, "(\"globals\", sorted(led[0].items())), ", "", C)
m("the functions that lead to one may differ", ED, "(\"functions\", sorted(led[1].items())), ", "", C)
m("a name of no one slot may differ", ED, "(\"unsure\", doc[\"unsure\"])]", "(\"unsure\", None)]", C)
m("a slot's name may differ", ED, "(s.get(\"name\"), s.get(\"destructor\", False), s.get(\"gives\"),", "(s.get(\"destructor\", False), s.get(\"gives\"),", C)
m("what a slot gives may differ", ED, "(s.get(\"name\"), s.get(\"destructor\", False), s.get(\"gives\"),", "(s.get(\"name\"), s.get(\"destructor\", False),", C)
m("two signatures that contradict agree", ED, "            differ += [f\"{n} slot {i:#x}: {x}\" for x in against]\n", "", C)

# -- the headers
H = "engines_headers or function_is_declared"
m("a slot that gives an object returns an address", EE, "    ret = f\"{names[gives]}*\" if gives in names else ", "    ret = ", H)
m("a list not whole is declared", EE, "param_names(\"Unk\", types))) if whole else \"\"", "param_names(\"Unk\", types)))", H)
m("a type proven of a list not whole is declared", EE, "virtual {ret if whole and ret else 'void'} {name}", "virtual {ret or 'void'} {name}", H)
m("a named slot is marked as one without a name", EE, "(MARKERS if s.get(\"name\") else UNNAMED)", "UNNAMED", H)
m("a named slot not proven is marked as unknown", EE, "else MARKERS[\"unproven\"] if s.get(\"name\") else \"SOW_UNKNOWN_SLOT \"", "else \"SOW_UNKNOWN_SLOT \"", H)
m("a place in an object is the object", EE, "(\"\" if gives in names else \", a place in it\")", "\"\"", H)
m("what no one slot's name is, is not said", EE, "    said += texts\n", "", "what_the_texts_say")
m("whose else such a name is, is not said", EE, "(f\", as do those of {', '.join(others)}\" if others else \"\")", "\"\"", "what_the_texts_say")
m("a destructor takes no slot", EE, "        if s.get(\"destructor\"):\n            out +=", "        if s.get(\"destructor\"):\n            out += [] and", "keeps_its_place")
m("a destructor is in reach", EE, "out += [\"protected:\", f\"", "out += [\"public:\", f\"", "keeps_its_place")
m("an object held is not declared", EE, "    for off, to in sorted(held.items()):\n", "    for off, to in ():\n", H)
m("what another object holds is its own", EE, "for by, off in [held_by(x[\"at\"])] if by == o[\"at\"]}", "for by, off in [held_by(x[\"at\"])] if (by or \"\").startswith(o[\"at\"])}", "within_a_part")
m("the bytes between are not declared", EE, "        if off > at:\n", "        if False:\n", H)
m("the last bytes are not declared", EE, "    if size > at:\n", "    if False:\n", H)
m("a class used is not declared before", EE, "*(f\"class {n};\" for n in known)", "*()", H)
m("one build's functions are declared", EE, "joined = {k: enginedoc.together(s, theirs[k])[0] for k, s in joined.items()}", "pass", "do_not_agree")
m("builds that differ are declared", EE, "all(not enginedoc.compare(first, d)[\"differ\"] for d in rest)", "True", "do_not_agree")
m("one build is enough", EE, "    if not docs or not all(d and d[\"objects\"] for d in docs.values()):\n", "    docs = {b: d for b, d in docs.items() if d and d[\"objects\"]}\n    if not docs:\n", "do_not_agree")
m("a name for each place in the engine", EE, "    return kind + \"_\".join(f\"{x:03X}\" for x in offs)", "    return kind + f\"{offs[0]:03X}\"", "class_is_called")
m("the interface's name is not used", EE, "    if interface:\n        return interface\n", "", "class_is_called")
m("an old header stays", EE, "            os.remove(checked_output(os.path.join(where, name)))\n", "            pass\n", "no_longer_there")
m("any old file goes", EE, "name.endswith(\".hpp\") and name not in new", "name not in new", "no_longer_there")
m("the engine has no ID", AD, "        out[\"Global:Engine\"] = cat[\"engine\"][\"root\"]\n", "        pass\n", "engines_id")
m("an engine not found has an ID", AD, "    if (cat.get(\"engine\") or {}).get(\"root\"):\n", "    if cat.get(\"engine\"):\n", "engines_id")
