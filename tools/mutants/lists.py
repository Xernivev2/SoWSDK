# SPDX-License-Identifier: MIT
"""Mutants for the declarations of the lists the engine's objects grow (roadmap 3.18, step 3: tests/test_lists.py and the modules it changed)."""

LS, RT, RF, PD, CT, EM, AR = ("sdkgen/lists.py", "sdkgen/recordtypes.py", "sdkgen/references.py", "sdkgen/pointed.py", "sdkgen/catalog.py",
                              "sdkgen/emit_cpp.py", "sdkgen/arrays.py")
MUTANTS = []


def m(label, old, new, select, path=LS, tests="tests/test_lists.py"):
    MUTANTS.append((f"lists declared: {label}", path, old, new, [tests, "-k", select], False, None))


# -- what an element is
_E = "takes_the_place or element_of or four_floats or derives_from or list_in_an or references_in or shared_view or records_a_list or which_pointers or a_header"
m("any element is a pointer", "for at, found in lists.items() if found.size == 8 and at in of}", "for at, found in lists.items() if at in of}", _E)
m("the lists behind pointers have the names", "key=lambda kv: (\"+\" in kv[0][0], kv[0])):", "key=lambda kv: (\"+\" not in kv[0][0], kv[0])):", _E)
m("only the first list of a type says what it holds", "next((of[a] for a in ats if a in of), None)", "of.get(ats[0])", _E)
m("each list has a struct of its own", "        nested = len(ats) == 1\n", "        nested = True\n", _E)
m("a struct behind a pointer has no name in C++", """        first = re.sub(r"\\+0x(\\w+)", lambda x: f"Unk{int(x[1], 16):04X}", cls) """, "        first = cls ", _E)
m("what lies past an element is its", " if 0 <= x and x + r[\"width\"] <= found.size})", " if 0 <= x})", _E)
m("what lies before an element is its", " if 0 <= x and x + r[\"width\"] <= found.size})", " if x + r[\"width\"] <= found.size})", _E)
m("a pointer in an element leads nowhere", "            if m.type == \"ptr\" and (c := found.leads.get(m.offset)) is not None:\n", "            if False:\n", _E)
m("a number leads to an object", "            if m.type == \"ptr\" and (c := found.leads", "            if (c := found.leads", _E)
m("what an element moves whole past its end is said", "{x: s for x, s in o[\"moved\"].items() if 0 <= x < found.size})", "dict(o[\"moved\"]))", _E)
m("references in elements are not known", "    here.update({(_scope(t), x): by for t in made for x, by in lists[t].references.items()})\n", "", _E)
m("a list freed where it lies is handed on", "(\"code frees it where it lies\", found.here)", "(\"code frees it where it lies\", set())", _E)
m("one build's code frees it on every build", "set(found.shown) - found.here)", "set(found.shown))", _E)
_VW = "references_in_views"
m("references behind pointers are not known", "        if mine:\n", "        if False:\n", _VW)
m("one behind a pointer is a class's", 'here = {at: by for at, by in refs.items() if "+" not in at[0]}', "here = dict(refs)", _VW)
m("one is of every view", "if of == v.get(\"object\") and off >=", "if off >=", _VW)
m("one of the class a view derives from is the view's", ' and off >= (v.get("from") or 0)}', "}", _VW)
m("a view's own views are not looked at", '            scopes[name] = v["fields"], v.setdefault("views", {})\n', '            scopes[name] = v["fields"], {}\n', _VW)
m("a view with none is changed", "        if mine:\n", "        if True:\n", _VW)
m("a view stays a class", "    for s in scopes:\n        del members[s], views[s]\n", "", _VW + " or " + "references_in_elements")
m("what is shown somewhere else is not known", "references.declare(members, views, shared, here, leads)", "references.declare(members, views, shared, here)", _VW)
m("a nested view is called by its short name", """(f"{cls}::{v['name']}", v) for cls, mine""", """(v["name"], v) for cls, mine""", _VW)
m("a view several share is declared where each names it", '\n                                               if not v.get("shared")]\n', "]\n", _VW)
m("references in elements are told as the classes'", "    return [x for x in told if x[0] != \"[\"], refused\n", "    return told, refused\n", _E)
m("the elements stay among the classes", "    for s in scopes:\n        del members[s], views[s]\n", "", _E)
m("a type is declared once a list", "        if t not in self.known:\n", "        if True:\n", _E)
m("a list in an element is not declared", "            self.put(e.name, e.members, e.views, e.object, end=e.size)\n", "", _E)
m("a list may reach past its element", "            self.put(e.name, e.members, e.views, e.object, end=e.size)\n", "            self.put(e.name, e.members, e.views, e.object)\n", _E)
m("an element of one field is a struct", "        if one is not None and one.size == e.size and not one.count:\n", "        if False:\n", _E)
m("an element of one field and more is that field", "        if one is not None and one.size == e.size and not one.count:\n", "        if one is not None and not one.count:\n", _E)
m("an element of an array is one of its elements", "        if one is not None and one.size == e.size and not one.count:\n", "        if one is not None and one.size == e.size:\n", _E)
m("an element nothing is known of is a struct", "        if not e.members:\n            return", "        if False:\n            return", _E)
m("an element of no known length is a byte", "return \"void\" if not e.size else f\"uint", "return \"uint8\" if not e.size else f\"uint", _E)
m("an element of three bytes is a number", " if e.size in (1, 2, 4, 8) else f\"Bytes<0x{e.size:X}>\"", " if e.size <= 8 else f\"Bytes<0x{e.size:X}>\"", _E)
m("a shared element is declared in no header", "        self.shared.append({**v, \"pointers\": []})\n", "", _E)
# -- a list in a class
m("a base's lists are declared again", "            if off < since:\n                continue\n", "", _E)
m("a member that lies across a list is part of it", "bad = [m for m in within if m.offset < off or m.end > off + SIZE or not", "bad = [m for m in within if not", "lies_across")
m("a member that is only told is part of a list", " or not m.published or references._named(m)]", " or references._named(m)]", "lies_across")
m("a named member is part of a list", " or not m.published or references._named(m)]", " or not m.published]", "lies_across")
m("what the first pointed to stays declared", "            for k in [k for k in views if off <= k < off + SIZE]:\n                del views[k]\n", "", _E)
m("an element's struct is not declared", "            if view is not None:\n                views[off] = view\n", "", _E)
m("a list's records are not read", "if holds == f\"db::{recordtypes.ANY}*\" and found.read and all(found.read.values()):", "if False:", _E)
m("records on one build alone say the type", "found.read and all(found.read.values()):", "found.read and any(found.read.values()):", _E)
m("the length no one knows is not said", "why = \"\" if found.size else \"; nothing shows how long an element is\"", "why = \"\"", _E)
m("the parts stay beside the list", "have[:] = sorted([x for x in have if x not in within] + [m], key=lambda x: x.offset)", "have[:] = sorted(have + [m], key=lambda x: x.offset)", _E)
m("a shared element names no list", "                    v[\"pointers\"].append(f\"{scope}::{m.name}\")\n", "                    pass\n", _E)
m("the lists behind pointers are not declared", "    for scope, v in beside(views, shared):\n", "    for scope, v in ():\n", _E)
m("a view's lists begin where its base's do", "v.get(\"object\"), v.get(\"from\") or 0)", "v.get(\"object\"))", _E)
m("a shared view names no element", "    for v in shared:\n        split", "    for v in ():\n        split", _E)
m("a pointer in an element is the element", "(name if at.endswith(\".\") else \"\")", "\"\"", _E)
m("nothing is said of what is known", "    known = [x for x in declared if not re.search(", "    known = [x for x in declared if re.search(", "the_report")
# -- what other modules do with them
m("a type's records are one list's", "        if at in listed and by[\"type\"]:\n", "        if False:\n", "a_lists_records", RT, "tests/test_recordtypes.py")
m("an element of no type has one", "        if at in listed and by[\"type\"]:\n", "        if at in listed:\n", "a_lists_records or no_type", RT, "tests/test_recordtypes.py")
m("a list's records are not declared", "names = sorted({n for t in [*(m.cpp_type for m in members), *types] for n in re.findall(r\"\\bdb::(\\w+)\", t)})", "names = sorted({m.type.partition(\":\")[2] for m in members if m.type.startswith(\"record:\")})",
  "structs or declares or header", RT, "tests/test_recordtypes.py")
m("a class and one below it are two", "        those -= {common[to].get(\"base\") for to in those if to in common}\n", "        pass\n", "a_class_below_it", RF, "tests/test_references.py")
m("a view of any object is of the class", "        those -= {common[to].get(\"base\") for to in those if to in common}\n", "        those -= {\"BaseClass\"} if len(those) > 1 else set()\n", "a_class_below_it", RF, "tests/test_references.py")
m("the one of the class stays so", "target.cpp_type.endswith(\"*\") or\n                                                             common.get(one, {}).get(\"base\") == to):",
  "target.cpp_type.endswith(\"*\")):", "a_class_below_it", RF, "tests/test_references.py")
_P = "what_the_lists_hold"
m("lists of one type lead to several objects", " + growing.one_type(got[\"lists\"]) + ", " + ", _P, PD, "tests/test_pointed.py")
m("a list in an object of a class is the pointer's", " if of is not None and p[1] < known.size[of] else (name, p[1])", " if False else (name, p[1])", _P, PD, "tests/test_pointed.py")
m("a list past a class's end is the class's", " if of is not None and p[1] < known.size[of] else (name, p[1])", " if of is not None else (name, p[1])", _P, PD, "tests/test_pointed.py")
m("a list behind any pointer is told", "        return None if name is None else (known.owner(of, p[1]), p[1])", "        return (cls, p[1]) if name is None else (known.owner(of, p[1]), p[1])", _P, PD, "tests/test_pointed.py")
m("a pointer in an element is handed to no one", "    for f, i in got[\"handed\"].get((at[0], at[1:]), ()):", "    for f, i in got[\"handed\"].get((at[0], at[1:2]), ()):", _P, PD, "tests/test_pointed.py")
m("lists on one build only agree", "\"lists\": growing.differ({\"a\": a[\"lists\"], \"b\": b[\"lists\"]}),", "\"lists\": [],", "pointers_compared", PD, "tests/test_pointed.py")
m("the builds agree on any lists", "for k in (\"differ\", \"objects\", \"references\", \"lists\"))", "for k in (\"differ\", \"objects\", \"references\"))", "pointer_to_another_object", CT, "tests/test_guard_compare.py")
m("no struct lies beside a list", "    return m.type in (\"ptr\", \"entry\", \"list\") or", "    return m.type in (\"ptr\", \"entry\") or", "a_header", EM)
m("a list's parts are told beside it", "if m.type == \"list\" or m.type.startswith(\"ref:\") or m.count and", "if m.type.startswith(\"ref:\") or m.count and", "a_header", EM)
m("a list's element is what members point to", " if \"entry\" not in v else f\"What {len(ps)} lists hold (roadmap 3.18):\"]", "]", "a_header", EM)
m("a shared element's header names no class", "    lines += [f\"class {n};\" for n in sorted({m.points_to for m in inside if m.points_to})]\n", "", "a_header", EM)
m("a shared element's header names no view", "    lines += [f\"struct {n};\" for n in sorted({x[\"name\"] for x in arrays.every_view(v.get(\"views\", {})) if x.get(\"shared\")} - {v[\"name\"]})]\n", "", "a_header", EM)
m("a class includes what its own members lead to alone", "for n in sorted({v[\"name\"] for v in arrays.every_view(views) if v.get(\"shared\")})]", "for n in sorted({v[\"name\"] for v in views.values() if v.get(\"shared\")})]", "a_header", EM)
m("who is handed an element's address is not moved", "    for name in (\"asked\", \"handed\", \"given\", \"images\", \"through\"):", "    for name in (\"asked\", \"handed\", \"images\", \"through\"):", "places_are_the_first", AR, "tests/test_arrays.py")
m("the tables stored in an element are not moved", "    for name in (\"asked\", \"handed\", \"given\", \"images\", \"through\"):", "    for name in (\"asked\", \"handed\", \"given\", \"through\"):", "places_are_the_first", AR, "tests/test_arrays.py")
