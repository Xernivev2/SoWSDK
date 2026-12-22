# SPDX-License-Identifier: MIT
"""Mutants for what the uses of a field prove, and what the headers make of it (roadmap 3.13: sdkgen/fields.py;
tests/test_fields.py; the walk that finds the uses: objwalk.py)."""

FD = "sdkgen/fields.py"
MUTANTS = []


def m(name, old, new, expr, path=FD, regen=False, test="tests/test_fields.py"):
    MUTANTS.append((f"fields: {name}", path, old, new, [test, "-k", expr], regen, None))


# the width
_W = "width_the_uses_prove"
m("an address is as wide as its moves", '    if any(KINDS.get(u) == "pointer" for u, _w in uses):\n        return 8\n', "", _W)
m("a move of eight bytes is a field", 'if u in ("load", "store") and w <= 4}', 'if u in ("load", "store")}', _W)
m("a move beside a wider one is a field", '        real = real if all(w <= 4 for u, w in uses if u in ("load", "store")) else set()\n', "", _W)
m("a clear of any width is a field", "if u in SET and w == 1}", "if u in SET}", _W)
m("a clear of one byte is none", "real = moves or {w for u, w in uses if u in SET and w == 1}", "real = moves", _W)
m("a move wider than what uses the value is nothing", "if len(real) == 1 and max(moves, default=0) <= max(real) else None", "if len(real) == 1 else None",
  "byte_of_a_wider")
_B = "byte_of_a_wider"
m("a mask of a part is a field", '        if {u for u, w in uses if w == n and u not in WEAK} <= {"bits"}', "        if {u for u, w in uses if w == n and u not in WEAK} <= set()", _B)
m("a zero test of a part is a field", '| ({"zero"} if n == 1 < widest else set()):', "| set():", "width_the_uses_prove or byte_of_a_wider")
m("a zero test of one byte is always a part's", '({"zero"} if n == 1 < widest else set())', '{"zero"}', "width_the_uses_prove or byte_of_a_wider")
m("a byte set is a wider field's", '({"zero"} if n == 1 < widest else set())', '({"zero", "truth", "one"} if n == 1 < widest else set())', _B)
m("a byte only masked is used at one", 'elif names - WEAK == {"bits"} and', "elif False and", _B)
m("a mask of one byte proves it", "if n < widest or n == 1]:", "if n < widest]:", _B)
_P = "set_in_parts"
m("a place set in parts is one field", "    if not real and any(u in (\"constant\", \"ones\") and w < max(moves, default=0) for u, w in uses):\n        return None ",
  "    if False:\n        return None ", _P)
m("a place cleared in parts is several fields", 'any(u in ("constant", "ones") and w <', "any(u in SET and w <", _P)
m("two flags set at once are one field", 'any(u in ("constant", "ones") and w <', 'any(u == "constant" and w <', _P)
m("an unaligned access is a field's", '(shown(u, w) if u == "array" or off % w == 0 else "block", w)', "(shown(u, w), w)", "unaligned")

# the type
_Y = "test_the_type_the_uses_prove"
m("a stored address is no pointer", '"address": "pointer", "float": "float"', '"float": "float"', _Y)
m("eight bytes moved on are an integer", '    if width == 8:  ', "    if False:  ", _Y)
m("four signed bytes of eight are a number", '(u, width) in uses and u == "signed"}', 'u == "signed"}', _Y)
m("two kinds decide", "    if len(kinds) > 1:\n        return None\n", "", _Y)
m("either sign decides", 'if kind == "integer" and len(signs) == 1 else None', 'if kind == "integer" and signs else None', _Y)
_L = "what_a_flag_is"
m("a flag may not be flipped", '{"truth", "one", "zero", "joined"} | WEAK', '{"truth", "one", "zero"} | WEAK', _L)
m("a flag may be compared", '{"truth", "one", "zero", "joined"} | WEAK', '{"truth", "one", "zero", "joined", "equal"} | WEAK', _L)
m("a byte only set to 1 is a flag", '"one" in names and names & {"zero", "clear"})', '"one" in names)', _L)
m("a byte set to 1 and to 0 is no flag", 'names & {"zero", "clear"})', 'names & {"zero"})', _L)
m("a byte set to 1 and asked for 0 is no flag", 'names & {"zero", "clear"})', 'names & {"clear"})', _L)
m("a byte set to what is not known is a flag", '| WEAK - {"store"}:', "| WEAK:", _L)
m("a byte only combined is a flag", '("truth" in names or "one" in names and', '(names - WEAK or "one" in names and', _L)
m("a wider constant over a flag says nothing", 'if out.get(off, {}).get("kind") == "flag":', "if False:", _L)
m("a wider constant sets every byte to a number", 'for base, _at, which in [u.rstrip("?").partition("@")] if base == "constant" for i in which or "0"}', 'for base, _at, which in [u.rstrip("?").partition("@")] if base == "constant" for i in range(_w)}', _L)
m("a wider constant sets its first byte alone", 'for i in which or "0"}', 'for i in "0"}', _L)
m("a constant that begins between fields says nothing", "for off, uses in places.items() for u, _w in uses  ", "for off, uses in places.items() for u, _w in uses if off % _w == 0  ", _L)
m("a constant in doubt sets nothing", 'in [u.rstrip("?").partition("@")]', 'in [u.partition("@")]', _L)
_Q = "in_doubt_proves_nothing"
m("a use in doubt is a use", 'uses, doubt = {(u, w) for u, w in every if u[-1] != "?"}, {(u[:-1], w) for u, w in every if u[-1] == "?"}',
  'uses, doubt = {(u.rstrip("?"), w) for u, w in every}, set()', _Q)
m("a use in doubt speaks against nothing", "            if why:\n                out[off] = {\"why\": why}\n            elif", "            if False:\n                out[off] = {\"why\": why}\n            elif", _Q)
m("a wider use in doubt is no matter", 'if w > row["width"] or w < row["width"] and', 'if w < row["width"] and', _Q)
m("a narrower use in doubt is no matter", 'if w > row["width"] or w < row["width"] and row["kind"] != "pointer" and u != "bits" and (u, w) != ("zero", 1)}', 'if w > row["width"]}', _Q)
m("an address's low half in doubt is another field", 'and row["kind"] != "pointer" and u != "bits"', 'and u != "bits"', _Q)
m("a mask in doubt of a part is another field", 'and u != "bits" and (u, w)', "and (u, w)", _Q)
m("a zero test in doubt of a part is another field", ' and (u, w) != ("zero", 1)}', "}", _Q)
m("a move in doubt is wider", 'real = {(u, w) for u, w in doubt if u not in WEAK and u != "array"}', "real = set(doubt)", _Q)
m("an address counted in doubt is a number", 'and (row["width"] != 8 or KINDS[u] != "integer")}', "}", _Q)
m("a sign in doubt is no matter", "                out[off][\"signed\"] = None\n", "                pass\n", _Q)
m("a place used only in doubt is only moved", "        elif doubt and names <= WEAK", "        elif False and names <= WEAK", _Q)
m("a place moved in doubt too is in doubt", '(not names or any(u not in WEAK and u != "array" for u, _w in doubt))', "True", _Q)
m("a place moved in doubt alone is an array", '(not names or any(u not in WEAK and u != "array" for u, _w in doubt))', 'any(u not in WEAK and u != "array" for u, _w in doubt)', _Q)
_O = "share_a_byte"
m("two fields may share a byte", "if w is not None and off < o < off + w and", "if False and", _O)
m("a place not decided takes from the field in it", "for o in sorted(o for o in out if w is not None and off < o < off + w and \"width\" in out[o]):",
  "for o in sorted(o for o in out if off < o < off + (w or 8) and \"width\" in out[o]):", _O)

# every build together, the headers
_A = "builds_prove_together"
m("a place one build does not use is declared", "            if all(off in r for r in by.values()):\n", "            if True:\n                by = {b: r for b, r in by.items() if off in r}\n", _A)
m("a place one build does not use says nothing", "for off in sorted(set().union(*by.values()))}", "for off in sorted(set(by[first]).intersection(*by.values()))}", _A)
m("each build decides alone", "{(u, w) for r in by.values() if off in r for u, w, _f, _at in r[off][\"uses\"]}",
  "{(u, w) for r in list(by.values())[:1] if off in r for u, w, _f, _at in r[off][\"uses\"]}", _A)
m("a kind against the other's is agreement", "max(map(len, shown)) > 1 or off not in both.get(cls, {})", "False", _A)
m("two widths agree", 'if x["width"] != y["width"] or max', "if max", _A)
m("a field only one build has inside another is agreement", "or off not in both.get(cls, {}):", "or False:", _A)
m("more of the kind on one build is alike", '                elif (x["kind"], x["signed"]) != (y["kind"], y["signed"]):', "                elif False:", _A)
m("a use of another width is the proof", 'for u, w, _f, at in uses if w == row.get("width", row.get("moved"))}', "for u, w, _f, at in uses}", "no_one_named")
_N = "no_one_named"
m("a field another rule names is declared again", 'if taken(cls, off, off + r["width"]):', "if False:", _N)
m("an integer of no proven sign is signed", 'return ("int" if row["signed"] else "uint")', 'return ("uint" if row["signed"] is False else "int")', _N)
m("a kind not proven is not said so", 'else "kind not proven: ") + said(row)', 'else "") + said(row)', _N)
m("a field only moved is not said so", '"only moved: " if all(', '"kind not proven: " if all(', _N)
m("a field one build only moves is only moved", 'if all(u in WEAK for u, _at in row["uses"].values())', 'if any(u in WEAK for u, _at in row["uses"].values())', _N)
m("a place only moved is no comment", '        elif names <= WEAK | {"array"} and len(moves) == 1:', "        elif False:", "only_moved")
_R = "takes_the_type"
m("a uint64 used as a pointer stays one", 'if m.type == "uint64" and r["kind"] == "pointer":', "if False:", _R)
m("a pointer keeps its number's name", 'm.name = re.sub(r"^m_n(?=[A-Z])", "m_p", m.name)', "pass", _R)
m("an int32 used unsigned stays one", 'elif m.type == "int32" and r["signed"] is False:', "elif False:", _R)
m("a person's fact is retyped", "r is None or not m.derived or", "r is None or", _R)
m("an array is retyped", "or m.count is not None or", "or", _R)
m("a field hides the Lua methods that reach it", "            leads(m.offset, m.end)\n", "", "in_the_headers", "sdkgen/emit_cpp.py", True)
m("a field no one named says no proof", '// +{_hx(m.offset)}  {m.evidence}")\n            leads', '// +{_hx(m.offset)}  derived")\n            leads', "in_the_headers",
  "sdkgen/emit_cpp.py", True)
m("a place only moved stands where no member does", "for off in sorted(moved)\n                     if lo <= off < hi and not", "for off in sorted(moved)\n                     if lo <= off < hi and", "in_the_headers", "sdkgen/emit_cpp.py", True)
m("builds that decide a field two ways agree", 'out["agree"] = out["agree"] and not out["fields"]["differ"]', "pass", "decided_two_ways",
  "sdkgen/catalog.py", test="tests/test_guard_compare.py")
m("a place only moved is left out of the headers", "for off in sorted(moved)\n", "for off in []\n", "in_the_headers", "sdkgen/emit_cpp.py", True)
m("a file's last row ends with a comma", "{',' if r is not rows[-1] else ''}", ",", "data_file")
