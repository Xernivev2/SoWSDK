# SPDX-License-Identifier: MIT
"""Mutants for the objects the engine's functions make and the smart pointers they lie in (roadmap 3.20: tests/test_births.py, tests/test_engine.py,
tests/test_enginedoc.py)."""

MUTANTS = []


def _of(path, tests, about):
    def m(label, old, new, select):
        MUTANTS.append((f"{about}: {label}", f"sdkgen/{path}.py", old, new, [f"tests/{tests}.py", "-k", select], False, None))
    return m


# -- smart pointers (objwalk.py)
m = _of("objwalk", "test_births", "smart pointers")
F, IN, W = "a_smart_pointers_functions", "an_object_in_a_smart_pointer", "no_walk_waits"
m("calls are followed for ever", "        if depth < 1:\n            return {}\n        w = self.still", "        if depth < -2:\n            return {}\n        w = self.still", F)
m("a walk asks what others move of walks like itself", "        w = self.still.walk(fn)\n", "        w = self.walk(fn)\n", W)
m("a long function is one", "    most = SHORT\n", "", W)
m("a function as long as the longest is none", "            if n > (self.most or BUDGET):", "            if n >= (self.most or BUDGET):", W)
m("calls say nothing", "self.moves(t, depth - 1) if any(own(v) for v in given) else {}", "{}", F)
m("a place further on is where it points", "                if own(given[i]):\n", "                if given[i] is not None and given[i][0] in range(4):\n", F)
m("what no one knows is nothing", "left.setdefault(given[i][0], set()).add(None if given[j] is None else ", "left.setdefault(given[i][0], set()) if given[j] is None else left.setdefault(given[i][0], set()).add(", F)
m("a call's is itself always", "step(given[j], 0, 8)[:4] if there else given[j][:4]", "given[j][:4]", F)
m("one of two values is what it is", "for i, those in left.items() if len(those) == 1 and (v", "for i, those in left.items() if (v", F)
m("its frame is a parameter", "                and v[0] in range(len(PARAMS)) and v[0] != i and", "                and v[0] != i and", F)
m("its own is another's", " and v[0] != i and v[1:4] in", " and v[1:4] in", F)
m("any place of another is it", " and v[1:4] in (((), 0, 8), ((0,), 0, 8))}", "}", F)
m("what lies there is itself", "        return {i: (v[0], bool(v[1])) for i, those", "        return {i: (v[0], False) for i, those", F)
m("0 is a value", " and op.access & CS_AC_WRITE and not self._zeroes(insn, m, ops, what):\n                    rec.left", " and op.access & CS_AC_WRITE:\n                    rec.left", F)
m("a read is a store", "v[0] in range(len(PARAMS)) and op.access & CS_AC_WRITE and not self._zeroes(insn, m, ops, what):\n                    rec.left",
  "v[0] in range(len(PARAMS)) and not self._zeroes(insn, m, ops, what):\n                    rec.left", F)
m("a field further on is what it points to", "                if place[1] == (0,) and v[0] in range(len(PARAMS)) and op.access", "                if v[0] in range(len(PARAMS)) and op.access", F)
m("a store of what no one knows is none", "set()).add(what[:4] if what is not None else None)", "set()).update({what[:4]} if what is not None else ())", F)
m("a call moves nothing", "        return self._moved_on(t, vals, guards, rec)\n", "        return {}\n", IN)
m("only one made here is held", "            if frame[i] and of_object(it):\n", "            if frame[i] and made_here(it):\n", IN)
m("one left in an object is not stored", "            elif made_here(it) and of_object(to):\n", "            elif False:\n", IN)
m("what lies in the frame is not looked at", "            to, it = given[i], there[j] if deref else given[j]\n", "            to, it = given[i], given[j]\n", IN)
m("the address it returns is lost", '        return {**out, "rax": given[0]} if frame[0] and self.still.itself(t) else out\n', "        return out\n", IN)
m("whatever it returns is the address", " if frame[0] and self.still.itself(t) else out\n", " if frame[0] else out\n", IN)

# -- the objects a function makes (engine.py)
m = _of("engine", "test_engine", "made objects")
K, C, T = "an_object_a_function_of_the_engines_makes", "who_calls_an_object_it_makes", "an_object_a_call_made_is_nowhere_twice"
m("one without functions of its own is one", " or not last_tables(walks.walk, by, slots):\n                continue ", ":\n                continue ", K)
m("each slot's is another kind", "new[f] = next((k for k, p in enumerate(parts) if p.by == by), len(parts))", "new[f] = len(parts)", K)
m("what it holds is the first part's", "p = p._replace(holder=(p.holder[0] + n, p.holder[1])) if p.holder is not None else p._replace(given=e)", "p = p._replace(holder=(0, p.holder[1])) if p.holder is not None else p._replace(given=e)", K)
m("what it holds is no member", "                if p.holder is not None:\n                    members[p.holder] = len(parts)\n", "", K)
m("no slot is said to make it", " if p.holder is not None else p._replace(given=e)", " if p.holder is not None else p", K)
m("one that hands it on makes none", "new = {f: k for f in sorted((at_hand | set(entries.values())) - set(kinds)) if (k := walks.kind(f)) is not None}", "new = {}", K)
m("one that hands it on has it at hand", " for r in w.known.keys() - w.anew} else got", " for r in w.known.keys()} else got", K)
m("a call through a table makes none", "ops, t if t is not None else self.made.get(self._slot(insn, ops, vals, rec)), vals", "ops, t, vals", C)
m("what a call makes is not known", "                rec.known[r] = self.kinds[by[0]]\n", "", C)
m("who calls one that hands it on is not asked", "at_hand = set(users(leads)) | {c for f in (*direct, *kinds) for c in callers(f)}", "at_hand = set(users(leads)) | {c for f in direct for c in callers(f)}", K)
m("a global holds one for ever", "v[3] != 8 or v[0] in w.anew else", "v[3] != 8 else", T)

# -- a class's own functions name themselves (engine.py)
m = _of("engine", "test_engine", "a class's own text")
O, X = "a_classs_own_function_says_its_name", "which_texts_name_a_function"
m("it is not read", r"|C[A-Z]\w+(?:\.|::)[A-Z]\w+\b", r"|C[A-Z]\w+\.[A-Z]\w+\b", X)
m("it names its caller", "for e in [e for _at, f in sites if mine is not None for e in of.get(f, ())]:", "for e in [e for _at, f in sites if mine is not None for g in ({f} if f in of else callers(f)) for e in of.get(g, ())]:", O)
m("it names no table", "            on.setdefault(mine[1], set()).add(e[:2])\n", "", O)
m("it names no slot", "            said.setdefault(mine[2], {}).setdefault(mine[1], set()).add(e)\n", "", O)
m("a table two classes name is the first's", " and alone[next(iter(ats))] == 1}", "}", O)

# -- engine.json (enginedoc.py)
m = _of("enginedoc", "test_enginedoc", "made objects, the data")
D, B = "the_objects_the_functions_make", "the_builds_compared"
m("one is named by the slot's object alone", '            out.append(f"{table_name(out[p.given[0]], p.given[1])}.{p.given[2]:#x}")\n', '            out.append(f"{table_name(out[p.given[0]], p.given[1])}")\n', D)
m("a slot does not say where it leaves one", '            if one.into is not None:\n                out["into"] = PARAMS[one.into]\n', "", D)
m("who calls a function that hands one on is not read", "{c for f in (*known.direct, *known.makers) for c in callers(f)}, known.members", "{c for f in known.direct for c in callers(f)}, known.members", D)
m("builds may differ in what a slot makes", 's.get("makes"), s.get("into")))', 's.get("into")))', B)
m("builds may differ in where it leaves one", 's.get("makes"), s.get("into")))', 's.get("makes")))', B)

# -- the headers (emit_engine.py)
m = _of("emit_engine", "test_enginedoc", "made objects, the headers")
H, W, N = "the_headers_of_what_the_engine_makes", "what_holds_an_object", "what_a_class_is_called"
m("one is called a part", 'kind = "EngineMade_" if "." in table else ', "kind = ", N)
m("one is held by what makes it", r'    m = re.fullmatch(r"(.+)\+(0x[0-9a-f]+)", at)' "\n    return (m[1]", r'    m = re.fullmatch(r"(.+)[+.](0x[0-9a-f]+)", at)' "\n    return (m[1]", W)
m("one is what the engine leads to", '    m = re.fullmatch(r"(.+)\\.(0x[0-9a-f]+)", at)\n    if m:\n', "    m = None\n    if m:\n", W)
m("what one holds is the engine's", "leads to\" if \".\" in at else f\"What the engine's", "leads to\" if False else f\"What the engine's", W)
m("a slot that makes one returns what it did", ' else f"{names[makes]}*" if makes and "into" not in s else s["ret"]', ' else s["ret"]', H)
m("a slot that leaves one returns it", ' if makes and "into" not in s else s["ret"]', ' if makes else s["ret"]', H)
m("it takes any address for one", 'types = [f"{names[makes]}**" if x == s["into"] else t for', "types = [t for", H)
m("the slot does not say it makes one", '    elif makes:\n        said.append(', '    elif False:\n        said.append(', H)
m("the class is not declared before", 'for k in ("gives", "makes") if s.get(k) in names}', 'for k in ("gives",) if s.get(k) in names}', H)
m("what one holds has no member", "by, off in [held_by(x[\"at\"])] if by == o[\"at\"]}", "by, off in [held_by(x[\"at\"])] if by == o[\"at\"] == \"Engine\"}", H)

# -- the members of the game's classes that hold one (enginedoc.py, engineptrs.py)
m = _of("enginedoc", "test_engineptrs", "engine members")
M = "which_members_hold"
m("what lies behind a pointer is a member", "for f, at in those} if len(p) == 1 else {None}", "for f, at in those}", M)
m("one of two kinds is the first's", "        if len(of) == 1 and None not in of:\n            out[cls", "        if None not in of:\n            out[cls", M)
m("one of no known kind is one", "        if len(of) == 1 and None not in of:\n            out[cls", "        if len(of) == 1:\n            out[cls", M)
m = _of("enginedoc", "test_enginedoc", "engine members")
T = "what_the_games_classes_do"
m("the calls through them are not read", "            calls[n, p[1]] = calls.get((n, p[1]), set()) | those\n", "            pass\n", T)
m("the calls the engine's code makes are lost", "calls[n, p[1]] = calls.get((n, p[1]), set()) | those", "calls[n, p[1]] = those", T)
m("a call further on is one", "        if len(p) == 2 and (n := members", "        if len(p) > 1 and (n := members", T)
m("the data does not say them", '            "members": {f"{cls}+{off:#x}": path[k] for (cls, off), k in sorted(members.items())},\n', '            "members": {},\n', T)
m = _of("engine", "test_engine", "engine members")
m("any object is a known one", "        return next((k for r, k in w.known.items() if w.news[r - len(PARAMS)][1] == at), None)\n", "        return next(iter(w.known.values()), None)\n", "which_object_a_function_met")
m = _of("fields", "test_births", "engine members")
m("the classes' code is read without the engine", "    walks = meets(fresh(births.makers(", "    walks = (lambda w: (meets(w), w)[1])(fresh(births.makers(", "a_classs_members")
m = _of("engineptrs", "test_engineptrs", "engine members")
B, D = "what_every_build_shows", "the_type_of_each"
m("one build is enough", "        if all(d.get(at) == to for d in rest):\n", "        if True:\n", B)
m("one of two kinds behind pointers", "        if len(to) == 1 and None not in to and", "        if None not in to and", "what_lies_behind")
m("one of no kind behind pointers", "        if len(to) == 1 and None not in to and", "        if len(to) == 1 and", "what_lies_behind")
m("one of a class behind pointers", " and None not in to and o[\"is\"] is None:\n", " and None not in to:\n", "what_lies_behind")
m("a number is made a pointer", 'if m.offset == off and m.type == "ptr"), None)', "if m.offset == off), None)", D)
m("an object without a class is one", "        if m is None or to not in names:\n", "        if m is None:\n", D)
m("its view is kept", 'f"engine::{names[to]}*", None\n', 'f"engine::{names[to]}*", m.points_to\n', D)
m("a part is made at each call", 'made = "makes at each call" if "." in to else "has"', 'made = "makes at each call"', D)
m("a class is declared for every member", '    names = sorted({n for m in members for n in re.findall(r"\\bengine::(\\w+)", m.cpp_type)})\n', '    names = sorted([n for m in members for n in re.findall(r"\\bengine::(\\w+)", m.cpp_type)])\n', "the_declarations_a_header_needs")

# -- the headers' use of them (sdkgen/__main__.py)
MUTANTS += [(f"headers: {label}", "sdkgen/__main__.py", old, new, ["tests/test_engineptrs.py", "-k", "headers_say_so"], True, None) for label, old, new in [
    ("no member leads to an object of the engine's", "to_engine = {at: to for at, to in engineptrs.held(engines).items() if at not in leads}", "to_engine = {}"),
    ("the engine's object behind a pointer is another's", " and n not in engineptrs.behind(objects, to_engine)}", "}"),
    ("the members have no type of the engine's", "in_engine, not_engine = engineptrs.declare(", "in_engine, not_engine = (lambda *a: ([], []))("),
    ("the report leaves them out", " + engineptrs.report(in_engine)", ""),
]]
