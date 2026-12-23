# SPDX-License-Identifier: MIT
"""Mutants for arrays in place, what their elements hold, how large objects are and what a kind of reference leads to (roadmap 3.16 step 4:
tests/test_inplace.py, tests/test_savedwork.py, tests/test_emit_saved.py)."""

IP, SW, ES = "sdkgen/inplace.py", "sdkgen/savedwork.py", "sdkgen/emit_saved.py"
_RUN, _RULES, _WRITTEN = ["tests/test_inplace.py", "-k"], ["tests/test_savedwork.py", "-k"], ["tests/test_emit_saved.py", "-k"]

MUTANTS = [(f"inplace: {label}", IP, old, new, [*_RUN, select], False, None) for label, old, new, select in [
    ("an index that stops the game has an element", "return None if any(a < NULL for a in p.mem) else p.reg[\"rax\"] or None", "return p.reg[\"rax\"] or None", "function_that_indexes_an_array"),
    ("null is an element", "p.reg[\"rax\"] or None", "p.reg[\"rax\"]", "function_that_indexes_an_array"),
    ("an array begins where it is handed", "return Indexer(each[0], len(each), stride)", "return Indexer(0, len(each), stride)", "function_that_indexes_an_array"),
    ("one that refuses no index has as many as asked", "            return None                                 # it refuses none", "            pass", "indexes_none"),
    ("steps may differ", " if each == [each[0] + i * stride for i in range(len(each))] else None", "", "indexes_none"),
    ("one element is an array", "        if len(each) < 2 or each[0] < 0 or each[1] <= each[0]:\n            return None\n        stride = each[1] - each[0]",
     "        if not each or each[0] < 0:\n            return None\n        stride = each[1] - each[0] if len(each) > 1 else 8", "indexes_none"),
    ("an array may go backward", "each[0] < 0 or each[1] <= each[0]", "False", "indexes_none"),
    ("one that calls is asked", "            if m in (\"call\", \"int3\") or m == \"jmp\" and insn.operands[0].type != X86_OP_IMM:\n                return False\n", "", "indexes_none"),
    ("one that calls nothing builds", "sorted(p.with_) == [MADE + i * SIZE for i in range(EACH)]", "p.with_ is not None", "builds_an_array"),
    ("one that builds most of them builds all", "sorted(p.with_) == [MADE + i * SIZE for i in range(EACH)]", "len(p.with_) >= EACH - 1", "builds_an_array"),
    ("one that builds from the end builds none", "sorted(p.with_) == [", "p.with_ == [", "builds_an_array"),
]] + [(f"savedwork: {label}", SW, old, new, [*_RULES, select], False, None) for label, old, new, select in [
    # what lies in an array
    ("an element past the first is its own", '                off = path[-1] + (off - path[-1]) % row["stride"]', "                pass", "test_an_array_in_place"),
    ("an array has no end", '0 <= off - path[-1] < row["stride"] * row["count"]:', "0 <= off - path[-1]:", "test_an_array_in_place"),
    ("an array is its first element alone", '0 <= off - path[-1] < row["stride"] * row["count"]:', '0 <= off - path[-1] < row["stride"]:', "test_an_array_in_place"),
    ("an array in another object is this one's", "            if n == name and path[:-1] == left and 0 <=", "            if path[:-1] == left and 0 <=", "array_of_another_object"),
    ("an array in what a path leads to is the object's", "            if n == name and path[:-1] == left and 0 <=", "            if n == name and 0 <=", "array_of_another_object"),
    ("a pointer in another element leads elsewhere", "                off = self.folded(name, left, off)", "                pass", "array_of_another_object"),
    ("a place in another element is its own", "else Place(name, left, self.folded(name, left, moved))", "else Place(name, left, moved)", "array_of_another_object"),
    # which are
    ("no function indexes", "        one = self.indexers(t) if of_object(this) and this[3] == 8 else None", "        one = None", "test_an_array_in_place"),
    ("an array begins at the address handed", "this[:2] + (this[2] + one.offset, 8, this[4])", "this[:2] + (this[2], 8, this[4])", "begins_past_the_address"),
    ("what a jump asks for is no array", "            value = self._indexed(t, vals, rec)         # a tail jump returns what it returns", "            value = None", "test_an_array_in_place"),
    ("an element asked for is not known", "        if first is not None:\n            return {\"rax\": first}\n", "", "test_an_array_in_place"),
    ("whatever is handed a size and a count builds", "self.pe.is_exec(each[2]) and self.builders(t):", "self.pe.is_exec(each[2]):", "compiler_s_function"),
    ("no function builds an array", "self.pe.is_exec(each[2]) and self.builders(t):", "False:", "compiler_s_function"),
    ("what builds an element is handed none", "                rec.calls[k] = min(insn.address - self.base, rec.calls.get(k, insn.address))\n        value = ", "        value = ", "compiler_s_function"),
    ("two lengths are one", "            if len(sizes) == 1 and (name, path) not in self.shapes.arrays", "            if (name, path) not in self.shapes.arrays", "no_array_of_an_object"),
    ("an array may lie over a name", " and not self._named(name, path, hi - lo) and", " and", "no_array_of_an_object"),
    ("a name before an array does not reach it", ' or f is not None and d < self.shapes.size(f)\n\n    def _one_for_all', "\n\n    def _one_for_all", "no_array_of_an_object"),
    ("a name further on in an array is none", 'any(path[-1] <= r["at"] < path[-1] + size for r in rows)', 'any(path[-1] == r["at"] for r in rows)', "no_array_of_an_object"),
    ("an array may lie over an element's edge", "not a <= lo < hi <= a + s for a, s, n in others", "not a <= lo < a + s * n for a, s, n in others", "array_in_an_array"),
    ("no array lies in another's element", "a < hi and not a <= lo < hi <= a + s for a, s, n in others", "a < hi for a, s, n in others", "array_in_an_array"),
    ("the smaller array comes first", "key=lambda x: (-max(n * s for n, s in x[1]), x[0])", "key=lambda x: (max(n * s for n, s in x[1]), x[0])", "array_in_an_array"),
    # what was found before
    ("what was found of another element stays", "            for at in [at for at in known if self.shapes.first(*at) != at]:\n                del known[at], self.why[at]", "            pass", "found_of_another_element"),
    ("what is handed on stays another element's", "            self.given[k] = {(self._first(at), frozenset(self._first(p) for p in doubt)) for at, doubt in given}", "            pass", "found_of_another_element"),
    ("a new array changes no walk", "        return {fn for name, _path in arrays for fn in self.walks.went[name]}", "        return set()", "known_after_the_array"),
    ("who goes through an object is not noted", "            self.went[n].add(self.fn)", "            pass", "known_after_the_array"),
    # sizes
    ("an object is freed as large as its first free says", "for name, by in sorted(said.items()) if len(by) == 1 and", "for name, by in sorted(said.items()) if", "size_an_object_is_freed"),
    ("an object is freed smaller than it is", " and min(by) >= self.shapes.least(name)}", "}", "size_an_object_is_freed"),
    ("what lies in an object is as large as it", "                    if at.known and not at.path and not at.moved:\n                        said[at.object]", "                    if at.known:\n                        said[at.object]", "size_an_object_is_freed"),
    ("every function frees", "        if t == self.free and of_object(this)", "        if of_object(this)", "handed_a_size_that_is_not_freed"),
    ("the classes free in two ways", "    return int(of.pop(), 16) if len(of) == 1 else None", "    return int(of.pop(), 16) if of else None", "function_the_classes_free_with"),
    # tables
    ("a table says nothing of a reference", "            theirs = {a for at in out for a in tables.get(at, ())}", "            theirs = set()", "table_of_references"),
    ("a table of two kinds is the first's", "if len(said.get(a, ())) == 1}", "if a in said}", "table_of_references"),
    ("a reference whose tables say two is the first", "            if to is not None or len(by) == 1:", "            if to is not None or by:", "tables_say_two"),
    # both builds
    ("where a reference leads both must show", 'if "to" in r.get(at, ())}\n            if len(to) > 1:', 'if all("to" in x.get(at, ()) for x in rows.values())}\n            if len(to) > 1:', "references_lead_on_both"),
    ("two builds' classes are the first's", '**({"to": to.pop()} if len(to) == 1 else {}), "by": by})', '**({"to": to.pop()} if to else {}), "by": by})', "references_lead_on_both"),
    ("two builds' classes do not differ", '''                out["differ"].append(f"{kind} {at} {' '.join(sorted(to))}")''', "                pass", "references_lead_on_both"),
    ("an array is as long on one build", '("arrays", ("count", "stride")), ("sizes", ("size",))', '("arrays", ()), ("sizes", ("size",))', "only_what_both_builds_show"),
    ("an object is as large on one build", '("arrays", ("count", "stride")), ("sizes", ("size",))', '("arrays", ("count", "stride")), ("sizes", ())', "only_what_both_builds_show"),
    ("the report has no arrays", '''    lines += [f"- {r['at']}: an array of {r['count']}, 0x{r['stride']:x} bytes each" for r in doc["arrays"]]\n''', "", "test_the_report"),
    ("the report has no sizes", '''    lines += [f"- {r['at']}: 0x{r['size']:x} bytes, freed so by {r['by']}" for r in doc["sizes"]]\n''', "", "test_the_report"),
]] + [(f"saved.hpp: {label}", ES, old, new, [*_WRITTEN, select], False, None) for label, old, new, select in [
    # what lies in an array is its element's
    ("a place in an array is the object's", "            if key == base and start <= off < start + r[\"stride\"]:", "            if False:", "first_element_s or array_in_place"),
    ("a place past the element is in it", "            if key == base and start <= off < start + r[\"stride\"]:", "            if key == base and start <= off:", "first_element_s"),
    ("a list in an array is the object's", 'if m and start <= int(m.group(1), 16) < start + r["stride"]:', "if False:", "first_element_s or array_in_place"),
    ("a list past the element is in it", 'if m and start <= int(m.group(1), 16) < start + r["stride"]:', "if m and start <= int(m.group(1), 16):", "first_element_s"),
    ("what a list in an element holds has the list's place", '- start:x}]{key[len(base) + m.end():]}", off', '- start:x}]", off', "first_element_s"),
    ("another object's name begins so", "if key.startswith(base) else None\n", "\n", "first_element_s"),
    ("an array in an array is the object's", "        arrays = [at if j == i else place(at) for j, at in enumerate(arrays)]\n", "", "first_element_s or array_in_an_array"),
    ("the arrays come as they are listed", 'for i in sorted(range(len(every)), key=lambda i: -every[i]["count"] * every[i]["stride"]):', "for i in range(len(every)):", "first_element_s"),
    ("a class's key lies in an array", '''if k["is"] == "object" else None for k in out["keys"]]''', '''for k in out["keys"]]''', "first_element_s"),
    ("a key in an array is the object's", '''if to is not None else k for k, to in zip(out["keys"], held)]''', '''if False else k for k, to in zip(out["keys"], held)]''', "first_element_s"),
    ("a record in an array is the object's", '{moved(*k): v for k, v in out["records"].items()}', 'out["records"]', "first_element_s"),
    ("the arrays the save code names have no more in them", '''                               [r for o in objects for r in rows_of(o["name"], o["fields"])])''', "                               [])", "save_code_names"),
    ("an array in a list's elements is none", '''    return out + [r for f in fields if f["is"] == "list" for r''', '''    return out + [r for f in fields if False for r''', "save_code_names"),
    ("an array's element is a list's", '''inside = f"{key}{{0x{f['at']:x}}}" if f["is"] == "row" else f"{key}[0x{f['at']:x}]"''', '''inside = f"{key}[0x{f['at']:x}]"''', "save_code_names"),
    # how it is written
    ("an array the code indexes is not written", "        for more in (self._arrayed, self._walked, self._referred):", "        for more in (self._walked, self._referred):", "array_in_place"),
    ("an array lies over a name", '''if within == key and not any(lo < at + r["count"] * r["stride"] and at < hi for lo, hi in taken):''', "if within == key:", "array_in_place"),
    ("an array may reach a name", '''if within == key and not any(lo < at + r["count"] * r["stride"] and at < hi for lo, hi in taken):''', "if within == key and not any(lo <= at < hi for lo, hi in taken):", "array_in_place"),
    ("an array is a list", '''what = f"{f['count']} of them: the code has them indexed or built, as at" if f["is"] == "row" else "a list the code uses,"''', 'what = "a list the code uses,"', "array_in_place"),
    ("an element of an array is no object's", 're.split(r"[\\[{]", key)[0]', 'key.partition("[")[0]', "leads_to_one_like_it"),
    ("a freed size is not written", '''            if self.sizes.setdefault(name, r["size"]) != r["size"]:''', '''            if self.sizes.get(name, r["size"]) != r["size"]:''', "large_as_it_is_freed"),
    ("a list's elements may be larger than they are freed", '''            if self.sizes.setdefault(name, r["size"]) != r["size"]:''', '''            if self.sizes.setdefault(name, r["size"]) is None:''', "large_as_it_is_freed"),
    ("who frees it is not said", '''if name in self.freed else "") if size else "its size is not known"''', '''if False else "") if size else "its size is not known"''', "large_as_it_is_freed"),
    ("a reference's table does not say what it leads to", 'if target in self.behind else self.refs[place].get("to")', "if target in self.behind else None", "kind_of_reference"),
    ("a class only a reference leads to is not declared", '''        return sorted(out | {r["to"] for r in self.refs.values() if "to" in r and r["to"] not in self.objects})''', "        return sorted(out)", "kind_of_reference"),
    ("an object of its own is a class", '''if "to" in r and r["to"] not in self.objects})''', '''if "to" in r})''', "kind_of_reference"),
]]
