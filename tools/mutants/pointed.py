# SPDX-License-Identifier: MIT
"""Mutants for what the classes' pointers point to (roadmap 3.14: sdkgen/pointed.py, sdkgen/inner.py, what the walk in
sdkgen/objwalk.py tells of the values handed on, and the views sdkgen/emit_cpp.py declares; tests/test_pointed.py)."""

PD, IN, OW, FD, EM = "sdkgen/pointed.py", "sdkgen/inner.py", "sdkgen/objwalk.py", "sdkgen/fields.py", "sdkgen/emit_cpp.py"
MUTANTS = []


def m(name, old, new, expr, path=PD, regen=False, test="tests/test_pointed.py"):
    MUTANTS.append((f"pointed: {name}", path, old, new, [test, "-k", expr], regen, None))


# what the walk tells
_H = "value_is_handed_to"
m("a value read is handed to nothing", "                            out.handed.setdefault((mine, v[0]), set()).add((t, i))\n", "                            pass\n", _H, OW)
m("the object handed on is a field's value", "if v is not None and v[0] and not v[1] and v[2] == 8:", "if v is not None and not v[1] and v[2] == 8:", _H, OW)
m("an address moved on is a field's value", "if v is not None and v[0] and not v[1] and v[2] == 8:", "if v is not None and v[0] and v[2] == 8:", "handed_to or in_place", OW)
m("four bytes handed on are a field's value", "if v is not None and v[0] and not v[1] and v[2] == 8:", "if v is not None and v[0] and not v[1]:", _H, OW)
_U = "uses_what_it_is_given"
m("the first use is the last", "whole[root] = max(p[0], whole.get(root, 0))", "whole[root] = min(p[0], whole.get(root, 1 << 20))", _U, OW)
m("an object handed on moved is given whole", "if place and mine == top and b[root] == ((), 0, 8) and p[0] >= 0:", "if place and mine == top and not b[root][0] and p[0] >= 0:", _U, OW)
m("a function that leaves the object uses it", "                    if last < size(top):\n", "                    if True:\n", _U, OW)
m("a function handed another object uses this one", """                if any(mine == top for mine, _off in over) and f != fn:
                    continue                            # called on an object cast down in a way not read
                for root, last in whole.items():
                    if last < size(top):
                        out.whole[f, root, top] = max(last, out.whole.get((f, root, top), 0))
""", """                for root, last in whole.items():
                    if last < size(top):
                        out.whole[f, root, top] = max(last, out.whole.get((f, root, top), 0))
                if any(mine == top for mine, _off in over) and f != fn:
                    continue                            # called on an object cast down in a way not read
""", _U, OW)
_A = "addresses_an_object_holds"
m("an address stored in the object is not told", "                        out.images.setdefault((mine, p), set()).update(addresses)\n", "                        pass\n", _A, OW)
m("an address of the frame is one in the image", "if use == \"address\" and (what := vals[self._reg(insn, ops[1].reg)])[0] == IMAGE:", "if use == \"address\" and (what := vals[self._reg(insn, ops[1].reg)]):", _A, OW)

# the objects in place
_P = "read_through_its_table"
m("a table's first function is all of it", "for f in sorted(set(self.slots(table))):", "for f in sorted(set(self.slots(table)))[:1]:", _P, IN)
m("an object of a class not known meets any guard", "return cls if all(g[0] == SAYS and not g[4] for g in guards) else None", "return cls", _P, IN)
m("a guard that says what an object is not hides it", "return cls if all(g[0] == SAYS and not g[4] for g in guards) else None", "return None if guards else cls", _P, IN)
_T = "tables_of_the_objects"
m("a class's own table is an object's in place", "for (c, p), ts in images.items() if len(p) == 1 and p[0] > 0 for t in ts)", "for (c, p), ts in images.items() if len(p) == 1 for t in ts)", _T, IN)
m("a table stored through a pointer is in place", "for (c, p), ts in images.items() if len(p) == 1 and p[0] > 0 for t in ts)", "for (c, p), ts in images.items() if p[0] > 0 for t in ts)", _T, IN)
m("any address stored is a table", "if t in out.get((c, o), ()) or not self.slots(t):", "if t in out.get((c, o), ()):", _T, IN)
m("an object in place holds none", '            work.extend((c, o + p[0], t2) for p, ts in self.read(t)["images"].items() if len(p) == 1 and p[0] > 0 for t2 in ts)\n', "", _T, IN)
m("a variant's storage is one object", " and all(at[a] <= at[b] or at[b] <= at[a] for a, b in itertools.combinations(ts, 2))}", "}", _T, IN)
m("a place of one table alone says it has no bases", "for t in ts if len(ts) > 1 else ():", "for t in ts:", _T, IN)
m("two tables no code ties are one object's", "if self.one_line(ts) and all(", "if all(", _T, IN)
m("a place of two objects' tables holds no table", "        self.tables = set(out)\n        at: Dict", "        self.tables = {k for k in out if self.one_line(out[k])}\n        at: Dict", _T, IN)
_I = "what_ties_two_tables"
m("a function two tables hold ties nothing", "any(x == y for x, y in zip(self.slots(a), self.slots(b))) or b in", "b in", _I, IN)
m("a function two tables hold anywhere ties them", "any(x == y for x, y in zip(self.slots(a), self.slots(b)))", "bool(set(self.slots(a)) & set(self.slots(b)))", _I, IN)
m("a table ties only what stores it", " or b in self.over(a) or a in self.over(b)", " or a in self.over(b)", _I, IN)
m("a table ties only what it stores", " or b in self.over(a) or a in self.over(b)", " or b in self.over(a)", _I, IN)
m("a table its functions store elsewhere ties them", "out = set(self.read(table)[\"images\"].get((0,), ()))", "out = {t for ts in self.read(table)[\"images\"].values() for t in ts}", _I, IN)
m("a second base's entry is not followed", "                    out |= self.reach.read(t, table, lambda _c: ANY).images.get((table, (-given[0][2],)), set())\n", "                    pass\n", _I, IN)
m("each table must be tied to every other", "            found += [u for u in left if tied(t, u)]\n", "            found += [u for u in left if all(tied(f, u) for f in found)]\n", _I, IN)
m("a table only stored at an offset has no functions", 'census.tables[t]["slots"] if t in census.tables else census.slots(t)', 'census.tables[t]["slots"] if t in census.tables else []', "functions_a_table_holds", IN)
_Q = "only_lua_names_uses"
m("a function of a table is known by its Lua name alone", "            if f not in tabled:\n", "            if True:\n", _Q, FD)
m("a class with no base owns the list at its start", "if cls == t and (known.base(t) or p[0] >= CLASS_INFO))", "if cls == t)", _Q, FD)
m("what a method uses is its own class's", "lua.setdefault(f, set()).update(known.owner(t, p[0]) for", "lua.setdefault(f, set()).update(t for", _Q, FD)
_L = "object_in_place_is_the_classs"
m("an object in place lies at the class's start", "return (off + p[0],) + p[1:] if 0 <= off + p[0] <= known.size[cls] - width else None", "return p if 0 <= off + p[0] <= known.size[cls] - width else None", _L, FD)
m("an object in place may lie past its class's end", "return (off + p[0],) + p[1:] if 0 <= off + p[0] <= known.size[cls] - width else None", "return (off + p[0],) + p[1:]", _L, FD)
m("what lies past the class's end is not told", "                    spilled.append((cls, off, p))\n", "                    pass\n", _L, FD)

# one member, one type
_O = "which_members_are_one"
m("a base's table is the object's", "min(ts, key=lambda t: (places[t], t))", "max(ts, key=lambda t: (places[t], t))", _O)
m("only what its own table's functions touch is one member", "for u in held[at]))):", "for u in [t]))):", _O)
m("a member past the class's end is one", "for c, o in places if 0 <= o + d < size[c]})", "for c, o in places})", _O)
m("a member is the holder's, not its base's", "{(owner(c, o + d), o + d) for c, o in places", "{(c, o + d) for c, o in places", _O)
m("a member is one with none", "            same[y] = x\n", "            pass\n", _O)
m("another rule's members are apart", "    for those in more:\n        join(sorted(those))\n", "", _O)
m("references of one type lead to objects of their own", "list(references.by_type(refs).values()) + growing.one_type(got[\"lists\"])", "growing.one_type(got[\"lists\"])", "references_of_one_type")
_R = "references_in_what_the_pointers"
m("only what the pointers lead to shows a type's tables", "[*got[\"held\"].values(), *got[\"images\"].values()], inner.slots)", "[*got[\"images\"].values()], inner.slots)", "references_of_one_type")
m("only the classes' own places show a type's tables", "[*got[\"held\"].values(), *got[\"images\"].values()], inner.slots)", "[*got[\"held\"].values()], inner.slots)", _R)
m("what one behind a pointer leads to is not looked at", " + [behind[fn] for fn in sorted({of_type[at] for at in those if at in of_type})]:", ":", _R)
m("one behind a pointer of no known type proves a class", ".items() if fn is not None else ():\n            behind", ".items():\n            behind", _R)
m("one behind a pointer leads where its own address does", "shown((cls, at, off + references.TARGET), got, functions)", "shown((cls, at, off + references.ITSELF), got, functions)", _R)
m("what the classes' own lead to is not said of the others", "    leads.update({fn: objects", "    dict().update({fn: objects", _R)
m("one behind a pointer that shows nothing leads to nothing", "{fn: cls for fn, cls in leads.items() if cls is not None}", "leads", _R)
m("one that a class's own functions show is told twice", ' if r["at"] not in have]\n', "]\n", _R)
m("those behind pointers are not told", "    refs += [r for r in references.behind(", "    _none = [r for r in references.behind(", _R)
m("the references are not told", 'return {"references": refs, "lists"', 'return {"references": [], "lists"', "references_of_one_type")

# the class of an object
_S = "object_is_shown_to_be"
m("a method's any parameter is its class", "known.common(functions[f]) if i == 0 and f in functions else None", "known.common(functions[f]) if f in functions else None", _S)
m("a method shows any class that has it", "known.common(functions[f]) if i == 0", "min(functions[f]) if i == 0", _S)
m("a function given objects of two classes shows one", "if own and len(needs) == 1 and", "if own and", _S)
m("a function handed an object too small for it shows a class", " and f not in got[\"past\"]:", ":", _S)
m("a method only Lua names is its class's whatever it uses", "if cls is not None and cls in got[\"lua\"].get(f, {cls}):", "if cls is not None:", _S)
m("a function that uses a list's place shows BaseClass", "if last >= (known.size[known.base(c)] if known.base(c) else CLASS_INFO)}", "}", _S)
m("BaseClass begins past its ClassDef pointer", "if last >= (known.size[known.base(c)]", "if last > (known.size[known.base(c)]", _S)
m("an object asked for its class is of none", "        out[top.pop()].add((ASKED, 0, 0))\n", "        pass\n", _S)
m("a record of no class is asked for", "if asked and None not in asked and", "asked.discard(None)\n    if asked and", _S)
m("an object asked for classes of two lines is of one", "and len(top := {known.line(c)[-1] for c in asked}) == 1:", "and (top := {known.line(c)[-1] for c in sorted(asked)}):", _S)
_N = "lie_on_one_line"
m("the class above the others is the object's", "low = max(sorted(classes), key=lambda c: len(line(c)), default=None)", "low = min(sorted(classes), key=lambda c: len(line(c)), default=None)", _N)
m("two classes of no one line are the first", "return low if low is not None and set(classes) <= set(line(low)) else None", "return low", _N)
_G = "speaks_against_a_class"
m("another width is no matter", 'if r["width"] != o["width"] or len(kinds) > 1', "if len(kinds) > 1", _G)
m("another kind is no matter", 'or len(kinds) > 1 or {r["signed"]', 'or {r["signed"]', _G)
m("the other sign is no matter", ' or {r["signed"], o["signed"]} >= {True, False}:', ":", _G)
m("a flag used as a number is another field", '{r["kind"], o["kind"]} - {None, "flag"}', '{r["kind"], o["kind"]} - {None}', _G)
m("a kind one alone shows is another", '{r["kind"], o["kind"]} - {None, "flag"}', '{r["kind"], o["kind"]} - {"flag"}', _G)
_W = "test_what_the_pointers_point_to or uses_speak_against"
m("each pointer has a type of its own", "        groups[first.get(at, at)].add(at)\n", "        groups[at].add(at)\n", _W)
m("only the first pointer proves the class", "[shown(at, got, functions) for at in sorted(those)] +", "[shown(min(those), got, functions)] +", _W)
m("a class its fields speak against stands", "            if bad:\n", "            if False:\n", _W)
m("why the proofs show no class is not told", '**({"refused": refused} if refused else {})}', "}", _W)
m("what is done through a pointer is not done to the class", "                        have = also[known.owner(cls, off)].setdefault(off, {})\n", "                        have = {}\n", _W)
m("it is done to the class the pointer names, not the part's", "also[known.owner(cls, off)].setdefault(off, {})", "also[cls].setdefault(off, {})", _W)
m("a table's place leads to an object", "if at[1] and at not in tables:", "if at[1]:", _W)
m("an object's own table is an object", "if at[1] and at not in tables:", "if at not in tables:", _W)
m("what lies past the class's end is the class's", "if 0 <= off and off + max(growing.widths(uses)) <= known.size[cls]:", "if 0 <= off:", _W)
m("what lies before the object is the class's", "if 0 <= off and off + max(growing.widths(uses)) <= known.size[cls]:", "if off + max(growing.widths(uses)) <= known.size[cls]:", _W)
m("a pointer nothing is known of is an object", "        if not places and cls is None and refused is None:\n            continue", "        if False:\n            continue", _W)
m("the class's fields do not hear of the pointers", "        for off, uses in also.get(cls, {}).items():\n", "        for off, uses in ():\n", _W, FD)

# what every build proves
_B = "builds_say_of_an_object"
m("a class one build proves is enough", 'cls = o["is"] if all(x["is"] == o["is"] for x in each.values()) else None', 'cls = o["is"]', _B)
m("another build's pointers do not matter", 'if any(x is None or x["pointers"] != o["pointers"] for x in each.values()):', "if any(x is None for x in each.values()):", _B)
m("the weakest proof is told", "how = min({p[0]", "how = max({p[0]", _B)
m("a build's other proof is told as this one", 'next((f for h, f, _i in x["by"] if h == how), None)', 'next((f for h, f, _i in x["by"]), None)', _B)
_E = "pointers_compared"
m("objects of two classes agree", '(x[n]["pointers"], x[n]["is"]) != (y[n]["pointers"], y[n]["is"])', 'x[n]["pointers"] != y[n]["pointers"]', _E)
m("objects with other pointers agree", '(x[n]["pointers"], x[n]["is"]) != (y[n]["pointers"], y[n]["is"])', 'x[n]["is"] != y[n]["is"]', _E)
m("a class one build alone shows agrees", 'return o["is"] is not None or any(p in', "return any(p in", _E)
m("a pointer led two ways agrees", 'return o["is"] is not None or any(p in q["pointers"] for q in other.values() for p in o["pointers"])', 'return o["is"] is not None', _E)
m("an object one build alone has does not agree", 'return o["is"] is not None or any(p in q["pointers"] for q in other.values() for p in o["pointers"])', "return True", _E)
_P = 'for k in ("differ", "objects", "references", "lists"))'
m("the builds agree whatever the pointers lead to", _P, 'for k in ("differ", "references"))', "another_object", "sdkgen/catalog.py", test="tests/test_guard_compare.py")
m("a field there decided two ways is agreement", _P, 'for k in ("objects", "references"))', "another_object", "sdkgen/catalog.py", test="tests/test_guard_compare.py")
m("a reference on one build alone is agreement", _P, 'for k in ("differ", "objects"))', "another_object", "sdkgen/catalog.py", test="tests/test_guard_compare.py")
m("the builds' references are not compared", 'references.differ({"a": a["references"], "b": b["references"]})', "[]", _E)

# the members and the views
_C = "pointer_to_a_class_is_declared"
m("an object below the class is one of it", "            if not past(o, size):\n", "            if True:\n", _C)
m("a number is a pointer to a class", 'if m.offset == at[1] and m.type == "ptr" and m.published), None)', "if m.offset == at[1] and m.published), None)", _C)
m("a pointer to a class does not say why", '            m.evidence += f"; {why_is(o)}" if m.source == "fields" else f" It points to {why_is(o)}."\n', "", _C)
_K = "names_carried"
m("a name reached through a pointer names nothing", '                m.name, m.type, m.cpp_type, m.proof = f.name, f.type, f.cpp_type, f.proof\n                m.source', "                m.source", _K)
m("a name is given to the class the pointer names", "cls = owner(o[\"is\"], f.offset)", "cls = o[\"is\"]", _K)
m("a member another rule named is renamed", 'if m.source != "fields" or (m.offset, m.size) != (f.offset, f.size) or any(', "if (m.offset, m.size) != (f.offset, f.size) or any(", _K)
m("a field of another width is named", 'if m.source != "fields" or (m.offset, m.size) != (f.offset, f.size) or any(', 'if m.source != "fields" or any(', _K)
m("a name that holds the pointer's is carried", "                if whose and whose in f.name:\n", "                if False:\n", "holds_the_pointers")
m("a pointer with no name of its own holds every name", "if whose and whose in f.name:", "if whose in f.name:", "holds_the_pointers")
m("two members have one name", " or any(x.name == f.name for x in members[cls]):", ":", _K)
m("one name of two types stays a number's", 'if m.source != "fields" and m.name[:3] == "m_n" and m.name[3:] == f.name[3:] and (m.offset', "if False and (m.offset", _K)
m("another name takes the type", 'm.name[:3] == "m_n" and m.name[3:] == f.name[3:] and', 'm.name[:3] == "m_n" and', _K)
_V = "views_of_what_pointers"
m("a view has the known class's fields too", 'return {off: r for off, r in o["fields"].items() if off >= end}', 'return dict(o["fields"])', _V)
m("a view of the table alone is declared", "if not ats or not have and not any(off > 0 for off in rows):", "if not ats or not have and not rows:", _V)
m("a shared view is not named after the pointer its fields are named through", 'key=lambda x: (all(x[0] != h[0] for h in have), "Unk"', 'key=lambda x: ("Unk"', "which_pointer_names")
m("a shared view is not named after a pointer with a name", '"Unk" in x[1].name,', "", "which_pointer_names")
m("a shared view is declared in each class", '        once = len(o["pointers"]) == 1 and obj not in elsewhere\n', "        once = True\n", _V)
m("what something else leads to as well is one member's", ' and obj not in elsewhere\n', "\n", "something_else_leads_to")
m("a view's accessors' names are lost", 'fs += [f for f in v["fields"] if f.offset >= end', 'fs += [f for f in [] if f.offset >= end', _V)
m("what Lua reaches in a shared view is not told", "                touched[k] |= set(users) if k >= end else set()\n", "                pass\n", _V)
m("a field an accessor names is declared twice", 'if any(x.offset < off + r["width"] and off < x.end for x in out):', "if False:", _V)
m("a place only moved is no comment in a view", '"moved": {k: t for k, t in o["moved"].items() if k >= end},', '"moved": {},', _V)
m("every class that shares a view gives it a short name", "\"alias\": mine if a == (cls, off) and have else None}", "\"alias\": mine if have else None}", _V)
m("a view takes a class's name", "        if name in taken:\n            continue\n", "", "no_class_is_named_like")

# the reports
_J = "fields_the_reports_count"
m("the report counts what lies before the address", 'for rs in doc["classes"].values() for r in rs if not r["offset"].startswith("-")]', 'for rs in doc["classes"].values() for r in rs]', _J)
m("derived.md counts what lies before the address", 'for off in o["fields"] if off >= 0)', 'for off in o["fields"])', _J)

# the headers
_X = "test_a_view_in_a_header"
m("a view is padded from its object's start", 'cursor = v.get("from") or 0', "cursor = 0", _X, EM)
m("a place only moved is no comment in a view's struct", '    for off, text in (v.get("moved") or {}).items():\n        notes.setdefault(off, []).append(text)\n', "", _X, EM)
m("what lies before the object is not told", '    if v.get("below"):\n', "    if False:\n", _X, EM)
m("a view of an object below a class does not say so", '    if v.get("base"):\n        out.append(', '    if False:\n        out.append(', _X, EM)
m("a view derives from no class", "{v.get('base') or 'ObjectView'}", "{'ObjectView'}", _X, EM)
m("a field no one named says no proof in a view", '// +{_hx(f.offset)}  {f.evidence}")\n        else:', '// +{_hx(f.offset)}  derived")\n        else:', _X, EM)
_Y = "shared_views_header"
m("a shared view's class is not included", '''f'#include "sow/classes/{v["base"]}.hpp"' if v.get("base") else''', '''f'#include "sow/classes/{v["base"]}.hpp"' if False else''', _Y, EM)
m("a shared view does not say whose it is", '                            + ["  " + ", ".join(ps[i:i + 4]) + ("," if i + 4 < len(ps) else "") for i in range(0, len(ps), 4)], indent="")', '                            , indent="")', _Y, EM)
m("a shared view's offsets are not asserted", 'view_lines(v, "") + view_asserts("", v) +', 'view_lines(v, "") +', _Y, EM)
m("a class does not include the views it shares", '''    lines += [f'#include "sow/views/{n}.hpp"' for n in sorted({v["name"] for v in arrays.every_view(views) if v.get("shared")})]\n''', "", _Y, EM)
m("the class that names a shared view has no short name for it", 'if v and v.get("alias") else [], decl', "if False else [], decl", _Y, EM)
m("a shared view is declared again in the class", '    if v and not v.get("shared"):\n        return view_lines(', "    if v:\n        return view_lines(", _Y, EM)
m("a nested view's class is not included", '''    lines += [f'#include "sow/classes/{n}.hpp"' for n in sorted({v.get("base") for v in views.values()} - line)]\n''', "", "derives_from_is_included", EM)
m("the base's header is included twice", 'for v in views.values()} - line)]', "for v in views.values()} - {None})]", "derives_from_is_included", EM)
_Z = "no_member_needs_is_removed"
m("a stale view's header stays", '(view_dir, {v["name"] for v in shared})):', "):", _Z, EM)
m("a shared view is not written", "        _w(os.path.join(view_dir, f\"{v['name']}.hpp\"), view_header(v))\n", "        pass\n", _Z, EM)
m("the headers type no pointer", "    of_class = pointed.give_classes(objects, members, size)", "    of_class = []", "pointers_in_the_headers", "sdkgen/__main__.py", True)
m("the headers carry no name to a class", "    carried, crefused = pointed.carry_names(objects, members, named_views, layout.owner_of)", "    carried, crefused = [], []", "pointers_in_the_headers", "sdkgen/__main__.py", True)
m("the headers have no shared view", "shared=shared, engine=", "shared=None, engine=", "pointers_in_the_headers", "sdkgen/__main__.py", True)
