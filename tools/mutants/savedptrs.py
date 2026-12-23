# SPDX-License-Identifier: MIT
"""Mutants for the classes' pointers to the objects the game saves (roadmap 3.16, step 5: tests/test_savedptrs.py)."""

SP = "sdkgen/savedptrs.py"
_RULES = ["tests/test_savedptrs.py", "-k"]

MUTANTS = [(f"savedptrs: {label}", SP, old, new, [*_RULES, select], False, None) for label, old, new, select in [
    ("a pointer to something else is left out of account", 'leads[at]["to"] if at in leads else None for at in o["pointers"]', 'leads[at]["to"] for at in o["pointers"] if at in leads',
     "where_all_lead_to_it"),
    ("a class's object is a saved one", ' and o["is"] is None', "", "where_all_lead_to_it"),
    ("one object is of two kinds", "if len(to) == 1 and None not in to", "if None not in to", "lead_to_two_kinds"),
    ("a block's header is a place of the object", "                if at < 0:\n                    continue\n", "", "is_done_with_the_object"),
    ("a use is told twice", " if (u[0], u[1]) not in known]", "]", "is_done_with_the_object"),
    ("the object's own uses are lost", '"uses": have["uses"] + [', '"uses": [', "is_done_with_the_object"),
    ("the documents are changed", 'mine[at] = {**have, "uses": have["uses"] + [u for u in r["uses"] if (u[0], u[1]) not in known]}',
     'have["uses"] += [u for u in r["uses"] if (u[0], u[1]) not in known]; mine[at] = have', "is_done_with_the_object"),
    ("the places are in no order", "[rows[at] for at in sorted(rows)]", "[rows[at] for at in rows]", "is_done_with_the_object"),
    ("an object no save code uses is a fault", "mine = places.setdefault(to, {})", "mine = places[to]", "only_the_classes_use"),
    ("any member there is the pointer", 'if m.offset == off and m.type == "ptr"', "if m.offset == off", "not_declared_is_a_fault"),
    ("the first pointer is the one", 'if m.offset == off and m.type == "ptr"', 'if m.type == "ptr"', "not_declared_is_a_fault"),
    ("the evidence speaks of a view", '.replace("the fields of its view", "its fields")', "", "declared_as_one"),
    ("a pointer is still one to nothing", 'm.type, m.cpp_type, m.points_to = f"saved:{r[\'to\']}", f"saved::{r[\'to\']}*", None', "pass", "declared_as_one"),
    ("an object's key is a class's", 'if k["is"] == "class")', "if True)", "key_s_two_places"),
    ("a key's undeclared place stays so", "                have.append(Member(", "                (lambda m: None)(Member(", "key_s_two_places"),
    ("a key's places are the wrong way round", '"number", "p", "a captain\'s faction"', '"record", "p", "a captain\'s faction"', "key_s_two_places"),
    ("a key may lie across a field", "elif (m.offset, m.size) != (off, size) or part", "elif part", "over_something_else"),
    ("a quest's record is a faction's", 'part == "record" and m.type not in ("ptr", "record:Record", typ)', "False", "over_something_else"),
    ("a header does not declare the object", 'for m in members for n in re.findall(r"\\bsaved::(\\w+)", m.cpp_type)', "for m in members for n in ()", "declared_as_one"),
]] + [(f"headers: {label}", "sdkgen/__main__.py", old, new, [*_RULES, select], True, None) for label, old, new, select in [
    ("a view stays of what is saved", "views = {c: {off: v for off, v in vs.items() if (c, off) not in leads} for c, vs in views.items()}", "pass", "headers_say_so"),
    ("what the classes do with a saved object is lost", "savedwork.proven(savedptrs.pooled(sdocs, odocs, same), declared, searches)", "savedwork.proven(sdocs, declared, searches)", "headers_say_so"),
    ("the classes' keys stay unknown", "keyed = savedptrs.give_keys(", "keyed = (lambda *a: [])(", "headers_say_so"),
]]
