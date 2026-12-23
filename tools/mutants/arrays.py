# SPDX-License-Identifier: MIT
"""Mutants for the arrays in place in the engine's objects (roadmap 3.18, step 2: tests/test_arrays.py)."""

AR, OW, FD, PD, EM, CT = ("sdkgen/arrays.py", "sdkgen/objwalk.py", "sdkgen/fields.py", "sdkgen/pointed.py", "sdkgen/emit_cpp.py", "sdkgen/catalog.py")
MUTANTS = []


def m(label, old, new, select, path=AR):
    MUTANTS.append((f"arrays: {label}", path, old, new, ["tests/test_arrays.py", "-k", select], False, None))


# -- the walk
_W = "index_is_the_first or built or not_known or no_array or behind_a_pointer or in_doubt"
m("an index leads to an element of its own", "        if first is not None:\n            return {\"rax\": first}\n", "", _W, OW)
m("an array begins where the function is handed it", "first = this[:2] + (this[2] + one.offset, 8, this[4])", "first = this[:2] + (this[2], 8, this[4])", _W, OW)
m("how many an indexer knows is not noted", "            rec.use(step(first, 0, 0), guards, arrays.use(one.count), one.stride, at)\n", "", _W, OW)
m("a number is an address", "if not of_object(this) or this[3] != 8:", "if not of_object(this):", _W, OW)
m("any place is an object's", "if not of_object(this) or this[3] != 8:", "if this is None or this[3] != 8:", _W, OW)
m("any function builds an array", " and n[2] > 0 and self.built(t):", " and n[2] > 0:", _W, OW)
m("an array of none is one", "wide[0] == n[0] == NUM and n[2] > 0 and", "wide[0] == n[0] == NUM and", _W, OW)
m("a length the object holds is one", "if wide and n and wide[0] == n[0] == NUM and", "if wide and n and wide[0] == NUM and", _W, OW)
m("a width the object holds is one", "if wide and n and wide[0] == n[0] == NUM and", "if wide and n and n[0] == NUM and", _W, OW)
m("an element's width is how many there are", "arrays.use(n[2]), wide[2], at)", "arrays.use(wide[2]), n[2], at)", _W, OW)
m("an element's constructor is not followed", "                rec.calls[k] = min(at, rec.calls.get(k, at))\n        return None\n", "        return None\n", _W, OW)
m("a length beside a field compared is in doubt", "                        elif arrays.sized(use) is None and use not in growing.USES:\n", "                        else:\n", _W, OW)
# -- one object
_S = "uses_say or array_in_another"
m("the last element ends the array before it", "return self.at + self.count * self.stride", "return self.at + (self.count - 1) * self.stride", _S)
m("a place past the end is an element's", " if self.at <= off < self.end else off", " if self.at <= off else off", _S)
m("a place before it is an element's", " if self.at <= off < self.end else off", " if off < self.end else off", _S)
m("an array said of two lengths is one", "        if len(sizes) == 1:\n            (n, w), = sizes\n", "        if sizes:\n            n, w = min(sizes)\n", _S)
m("an array in another is refused", "if not (a.at <= b.at and k + b.count * b.stride <= a.at + a.stride):", "if True:", _S)
m("one that lies across elements is in one", " and k + b.count * b.stride <= a.at + a.stride):", "):", _S)
m("one that begins before another is in it", "a.at <= b.at and k", "k", _S)
m("of two that cross the longer is right", "                    bad |= {a, b}\n", "                    bad |= {b}\n", _S)
m("an array in an element is each element's", "r = r._replace(at=within(out, r.at))", "r = r._replace(at=r.at)", _S)
m("an array in an element is said once each", "            if r not in out:\n                out.append(r)\n", "            out.append(r)\n", _S)
m("the shortest is the outermost", "rows.sort(key=lambda r: (r.at - r.end, r.at))", "rows.sort(key=lambda r: (r.end - r.at, r.at))", _S)
m("a place in an element of an element is not followed", "    for r in rows:\n        off = r.first(off)\n    return off\n", "    return next((r.first(off) for r in rows if r.first(off) != off), off)\n", _S)
# -- the classes
_F = "first_element_s or places_of_one_object"
m("an array behind a pointer is none", "for depth in range(1, 1 + max(", "for depth in range(1, 2) or range(max(", _F)
m("each element's pointer leads to arrays of its own", "found[cls, _folded(of, cls, p[:-1])][p[-1]] |= set(uses)", "found[cls, p[:-1]][p[-1]] |= set(uses)", _F)
m("an array is the class's whose functions index it", "return lambda cls, p: _folded(of, owner(cls, p[0]), p) if p else p", "return lambda cls, p: _folded(of, cls, p) if p else p", _F)
m("a place is folded by where the pointer to it lay", "out += (within(of.get((cls, out), ()), off),)", "out += (within(of.get((cls, p[:len(out)]), ()), off),)", _F)
m("another element's uses replace the first's", "            have = out.setdefault(at(cls, p), {})\n", "            have = out[at(cls, p)] = {}\n", _F)
m("a use keeps the last function that has it", "                have[u] = min(where, have.get(u, where))\n        got", "                have[u] = where\n        got", _F)
m("what an element is handed to is lost", 'for name in ("asked", "handed", "given", "images", "through"):', 'for name in ("asked", "given", "images", "through"):', _F)
m("what an element is asked is lost", 'for name in ("asked", "handed", "given", "images", "through"):', 'for name in ("handed", "given", "images", "through"):', _F)
m("the tables of an element replace the first's", "held.setdefault((cls, at(cls, (off,))[0]), set()).update(tables)", "held[cls, at(cls, (off,))[0]] = set(tables)", _F)
m("a table's place in an element is its own", '{(cls, at(cls, (off,))[0]) for cls, off in got["tables"]}', 'got["tables"]', _F)
m("an object's elements are read apart", "        have = out.setdefault(within(rows, off), {})\n", "        have = out.setdefault(off, {})\n", _F)
m("an object's use keeps the last function that has it", "            have[u] = min(where, have.get(u, where))\n    return out\n", "            have[u] = where\n    return out\n", _F)
m("a length is a field's use", " or arrays.sized(use) is not None:", ":", "uses_prove", FD)
# -- every build
_B = "builds_agree_on or builds_that_differ"
m("one build alone is enough", "if all(r in e.get(name, {}) for e in each.values()):", "if any(r in e.get(name, {}) for e in each.values()):", _B)
m("only the first build's differ", "for e in each for n, r in e if not all(", "for e in each[:1] for n, r in e if not all(", _B)
m("an array at one place is one", "if not all((n, r) in x for x in each)", "if not all((n, r.at) in {(k, q.at) for k, q in x} for x in each)", _B)
m("two builds' arrays need not agree", '        out["agree"] = out["agree"] and not out["arrays"]\n', "", _B, CT)
m("only the classes' arrays are compared", 'for k in ("fields", "pointers") for x in arrays.differ(', 'for k in ("fields",) for x in arrays.differ(', _B, CT)
# -- the headers
_D = "element or lies_across or lead_to or array_of_pointers"
m("an element of one field is a struct", "next((m for m in mine if m.size == r.stride and m.count is None), None)", "None", _D)
m("an element's one field fills it", "for m in mine if m.size == r.stride and m.count is None)", "for m in mine if m.count is None)", _D)
m("an element that is an array is that array's", " and m.count is None), None)", "), None)", _D)
m("an element of nothing known is a struct", "elif not mine and r.stride in (1, 2, 4, 8):", "elif False:", _D)
m("an element of something known is a number", "elif not mine and r.stride in (1, 2, 4, 8):", "elif r.stride in (1, 2, 4, 8):", _D)
m("a field across an element's end is in it", " and (m.offset - r.at) % r.stride + m.size <= r.stride and", " and", _D)
m("a comment lies in an array", "if not (m.published and (m", "if not ((m", _D)
m("a name in another element is lost", "(UNNAMED.match(m.name) or m in mine))]", "True)]", _D)
m("a table's name is one", 'UNNAMED = re.compile(r"(m_[A-Za-z]*Unk|m_pTable)', 'UNNAMED = re.compile(r"(m_[A-Za-z]*Unk)', _D)
m("an array across a field is declared", "            continue\n        for off in [off for off in views if r.at + r.stride", "        for off in [off for off in views if r.at + r.stride", _D)
m("the view of another element stays", "            del views[off]\n", "            pass\n", _D)
m("the longest array is declared first", "for r in sorted(rows, key=lambda r: (r.end - r.at, r.at)):", "for r in sorted(rows, key=lambda r: (r.at - r.end, r.at)):", _D)
m("an element's field keeps its place in the object", '"offset": m.offset - at, "name": _within(m.name, at)', '"offset": m.offset, "name": _within(m.name, at)', _D)
m("an element's field keeps its place's name", '"name": _within(m.name, at), "type"', '"name": m.name, "type"', _D)
m("a view in an element keeps its place's name", '{**v, "name": _within(v["name"], at),', '{**v,', _D)
m("a view several share is renamed", 'if v is not None and not v.get("shared"):', "if v is not None:", _D)
m("a reference in an element leads to the old view", '        typ, cpp = (re.sub(rf"\\b{was}\\b", v["name"], x) for x in (typ, cpp))\n', "", _D)
m("the caller's view is changed", 'views[r.at] = {**views[r.at], "member": name}', 'views[r.at]["name"] = "Changed"', _D)
m("an element's views stay the class's", "both = [_moved(m, views.pop(m.offset, None),", "both = [_moved(m, views.get(m.offset),", _D)
m("what is only moved in an element is not told", "for off, text in (moved or {}).items() if r.at <= off < r.at + r.stride}}", "for off, text in ()}}", _D)
m("what is only moved in any element is told", "for off, text in (moved or {}).items() if r.at <= off < r.at + r.stride}}", "for off, text in (moved or {}).items() if r.at <= off < r.end}}", _D)
m("an element is as aligned as nothing", "align=max((m.align for m in mine), default=1)", "align=1", _D)
m("what an element's array holds is not listed", '        out += every_field(v["fields"], v.get("views", {}))\n', '        out += v["fields"]\n', "array_in_an_element")
m("what an element holds is not counted", '            out += in_place(views[m.offset]["fields"], views[m.offset]["views"])\n', "            pass\n", "array_in_an_element")
_L = "lead_to_has_arrays or shared_is_named"
m("what a class holds is its view's", 'if r.at >= v.get("from", 0)}', "}", _L)
m("a shared view has no arrays", '    for v in shared:\n        of_view("", v)\n', "", _L)
m("a view has no arrays", '                of_view(f"{cls}::", v)\n', "                pass\n", _L)
m("a shared view keeps its members' old names", 'sorted(renamed.get(x, x) for x in v["pointers"])', 'sorted(v["pointers"])', _L)
m("a view's members keep their old names", "        refused.extend(bad)\n        renamed.update(now)\n", "        refused.extend(bad)\n", _L)
m("what a class's elements only move is not told", "views.setdefault(cls, {}), rows, moved.get(cls))", "views.setdefault(cls, {}), rows)", _L)
m("a class with no member has no arrays", "for cls, rows in sorted(classes.items()):", "for cls, rows in sorted((c, r) for c, r in classes.items() if members.get(c)):", _L)
m("a view is named after a member in an element", "any(r.at <= x[0][1] < r.end for r in in_place.get(x[0][0], ()))", "False", _L, PD)
_E = "header_declares"
m("an element's struct has no size", '    if (end := _length(v)) is not None and end > cursor:\n', "    if False:\n", _E, EM)
m("an element is a view", '("" if "entry" in v else f" : ', '("" if False else f" : ', _E, EM)
m("an element's size is not checked", 'if (end := _length(v)) is not None else []\n', "if False else []\n", _E, EM)
m("what an element's pointers lead to is not checked", """for line in view_asserts(f"{n}::", v["views"][f.offset])]""", "for line in ()]", _E, EM)
m("an element's view is not declared", 'before, decl = _beside(f, v.get("views", {}), inner)', "before, decl = _beside(f, {}, inner)", _E, EM)
m("what is only moved in an array is the class's", ' or m.count and m.source == "fields"]', "]", _E, EM)
m("an element nothing is known of does not say so", 'if "entry" in v and not v["fields"] and not v["moved"]:', "if False:", _E, EM)
m("an element's enums are not included", "    every = arrays.every_field(members, views)\n", "    every = members\n", _E, EM)
