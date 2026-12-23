# SPDX-License-Identifier: MIT
"""Mutants for the lists the engine's objects grow (roadmap 3.18, step 3: tests/test_growing.py)."""

GR, OW, FD, PD, CT = "sdkgen/growing.py", "sdkgen/objwalk.py", "sdkgen/fields.py", "sdkgen/pointed.py", "sdkgen/catalog.py"
MADE = "not committed and not control and not headers and not goes_over_one and not exe"
MUTANTS = []


def m(label, old, new, path=GR, tests="tests/test_growing.py", select=MADE):
    MUTANTS.append((f"lists that grow: {label}", path, old, new, [tests, "-k", select], False, None))


# -- which functions work on one
m("a call that is not handed the elements counts", "if to is None or self.reg.get(\"rcx\") != ELEMENTS or mnemonic(insn)", "if to is None or mnemonic(insn)")
m("a jump inside the function is a call", " or mnemonic(insn) == \"jmp\" and (self.pe.function_of(to) or (0,))[0] != to:", ":")
m("a call that is handed the elements is followed", "        self.with_.append(self.reg.get(\"rdx\"))\n        self.reg[\"rax\"] = 0\n        return None\n",
  "        self.with_.append(self.reg.get(\"rdx\"))\n        return to\n")
m("what a call is handed beside the elements says nothing", "self.with_.append(self.reg.get(\"rdx\"))", "self.with_.append(None)")
m("a count left in the caller's part of the frame says nothing", "        return parts, len(p.with_), {*p.with_} | {int", "        return parts, len(p.with_), {*p.with_} or {int")
m("a list that frees nothing of its own is freed", "if self._run(fn, 0, 9, 1)[1] > calls:", "if self._run(fn, 0, 9, 1)[1] >= calls:")
m("what is always freed is what the list owns", "if self._run(fn, 0, 9, 1)[1] > calls:", "if self._run(fn, 0, 9, 1)[1]:")
m("one count says how long an element is", "if all(n in self._run(fn, n * s, 9, 0)[2] for n in (3, 5))), 0)", "), 0)")
m("an element of any length is one", "        if wide and wide <= MOST and all(", "        if wide and all(")
m("one run says that a function adds", "for n, room in ((0, 1), (1, 2), (5, 6))) \\\n", "for n, room in ((0, 1),)) \\\n")
m("it adds where there is no room", " \\\n                and not any(self._run(fn, n * wide, n, 0)[0] == (ELEMENTS, ELEMENTS + (n + 1) * wide, n, 0) for n in (1, 5)):", ":")
m("the room and the owner may change", "all(self._run(fn, n * wide, room, 0)[0] == (ELEMENTS, ELEMENTS + (n + 1) * wide, room, 0) for", "all((self._run(fn, n * wide, room, 0)[0] or (0, 0))[:2] == (ELEMENTS, ELEMENTS + (n + 1) * wide) for")
# -- one build
m("a function handed the place beside another works on it", "if i == 0 and growers(f) is not None}:", "if growers(f) is not None}:")
m("any function works on a list", "if i == 0 and growers(f) is not None}:", "if i == 0}:")
m("lists that share a function are of two types", "            a, b = sorted((of(min(mine)), of(f)))\n            first[b] = a\n    sizes", "            of(f)\n    sizes")
m("a loop does not say how long an element is", "        sizes[of(min(mine))] |= {n for u, n in got[\"places\"].get(cls, {}).get(p, ()) if u == STEPS}\n", "")
m("the longest element wins", "next(iter(sizes[t])) if len(sizes[t]) == 1 else 0, min(mine))", "max(sizes[t], default=0), min(mine))")
m("what is reached from the end is no element", "for begins in (out, out[:-1] + (out[-1] - LAST,)):", "for begins in (out,):")
m("each element is another place", "out, off = begins, off % found.size", "out, off = begins, off")
m("elements of no known length are one", "(found := lists.get((cls, begins))) is not None and found.size:", "(found := lists.get((cls, begins))) is not None:")
m("a class below has lists of its own", "        cls = owner(cls, p[0]) if p else cls\n", "")
m("a list's elements stay where they are", "    arrays.move(got, folding(find(got, growers), owner))\n", "")
m("an element holds no arrays", "    arrays.fold(got, owner)                             # an element may hold arrays\n", "")
m("no place says that it is a list", "        got[\"places\"][cls].setdefault(p, {})[LIST, found.size] = (found.by, found.by)\n", "        pass\n")
m("lists behind a pointer have one type with those in classes", "        if len(p) == 1:\n            out[found.type].add((cls, p[0]))\n", "        out[found.type].add((cls, p[0]))\n")
# -- a copy of an element
m("a copy may begin past the first byte", "        if off < 0 or off - end >= max(width, 1) or off + width > size:\n", "        if off < 0 or end and off - end >= max(width, 1) or off + width > size:\n")
m("a copy may leave a field out", " or off - end >= max(width, 1) or off + width > size:", " or off + width > size:")
m("a copy may go on past the element", " or off - end >= max(width, 1) or off + width > size:", " or off - end >= max(width, 1):")
m("a copy may begin before the element", "        if off < 0 or off - end", "        if off - end")
m("a copy may end before the element does", "    return all(copied.values()) and size - end < 8\n", "    return all(copied.values())\n")
m("a copy may store something else", "    return all(copied.values()) and size - end < 8\n", "    return size - end < 8\n")
m("a copy of an element is another value", "                if found is None or not found.size or not whole(got[\"walks\"][int(u[len(COPY):], 16)].copied, found.size):\n", "                if True:\n")
m("a copy of any object is none", "                if found is None or not found.size or not whole(", "                if found is not None and not whole(")
m("a copy of a part is one of the whole", " or not found.size or not whole(got[\"walks\"][int(u[len(COPY):], 16)].copied, found.size):", " or not found.size:")
m("the last to store something is named", "uses[k] = min(where, uses.get(k, where))", "uses[k] = where")
_C = "function_that_copies"
m("a function that stores something else copies", "rec.copied[k] = rec.copied.get(k, True) and (what is None or same)", "rec.copied[k] = True", OW, select=_C)
m("a constant is no copy's", "rec.copied[k] = rec.copied.get(k, True) and (what is None or same)", "rec.copied[k] = rec.copied.get(k, True) and same", OW, select=_C)
m("any place of the other object is the same", "(vals.get(self._reg(insn, src.reg)) or ())[:4] == (1, place[1], 0, op.size)", "(vals.get(self._reg(insn, src.reg)) or ())[:1] == (1,)", OW, select=_C)
m("the same place of the object itself is another's", "(vals.get(self._reg(insn, src.reg)) or ())[:4] == (1, place[1], 0, op.size)", "(vals.get(self._reg(insn, src.reg)) or ())[1:4] == (place[1], 0, op.size)", OW, select=_C)
m("a part of a field is the field", "(vals.get(self._reg(insn, src.reg)) or ())[:4] == (1, place[1], 0, op.size)", "(vals.get(self._reg(insn, src.reg)) or ())[:3] == (1, place[1], 0)", OW, select=_C)
m("a store into the other object counts", "                    if v[:2] == (0, ()):\n", "                    if v[1] == ():\n", OW, select=_C)
m("every store of any function is a copy", "copies = bool(place) and root == 0 and all(w.copied.values())", "copies = bool(place) and root == 0", OW, select=_C)
# -- the walk
m("a pointer that a loop moves on says nothing", "                rec.use(v[:2] + (0, 8, v[4]), guards, growing.STEPS, abs(now[2] - v[2]), at)\n", "                pass\n", OW)
m("a loop that goes back moves by less than nothing", "abs(now[2] - v[2])", "now[2] - v[2]", OW)
m("an address in the object that a loop moves is a list", "if of_object(v) and v[1] and of_object(now) and v[:2] == now[:2]", "if of_object(v) and of_object(now) and v[:2] == now[:2]", OW)
m("the next pointer of a chain is a step", "v[:2] == now[:2] and v[3] == now[3] == 8", "v[3] == now[3] == 8", OW)
m("a pointer that stays moves", " and v[2] != now[2]:\n                rec.use(v[:2]", ":\n                rec.use(v[:2]", OW)
m("nothing is kept of who is handed an address", "                            out.given.setdefault((mine, v[0] + (v[1],)), set()).add((t, i))\n", "                            pass\n", OW)
m("the object itself is a place in it", "                        elif v is not None and v[1] and v[2] == 8:\n", "                        elif v is not None and v[2] == 8:\n", OW)
m("an element's length is a width", "return [w for u, w in uses if u not in USES] or [1]", "return [w for _u, w in uses]")
m("a pointer near the end reaches past it", "p[0] + min(growing.widths(uses)) > size(mine))}", "p[0] + min(n for _u, n in uses) > size(mine))}", OW)
m("a list's uses are a field's", "if use.startswith(READ_AS + \" \") or use in growing.USES or arrays.sized(use) is not None:", "if use.startswith(READ_AS + \" \") or arrays.sized(use) is not None:", FD)
# -- what the elements hold
_R = "elements_hold or found_through or records_of_a_list"
m("the end of a list is another place", "        return x % f.size if f.size else x\n", "        return x\n", select=_R)
m("a list's elements lead nowhere", "                leads[f.type][within(f, p[1])].setdefault(c, set()).update(how)\n", "                pass\n", select=_R)
m("the class that has the function has the list", "(f := found.get((owner(cls, p[0]), p[0]))) is not None:\n            tables", "(f := found.get((cls, p[0]))) is not None:\n            tables", select=_R)
m("a list lies where its path begins", "    at = {k: to for k in got[\"lists\"] if (to := where(*k)) is not None}\n", "    at = {k: (k[0], k[1][0]) for k in got[\"lists\"] if where(*k) is not None}\n", select=_R)
m("any table in an element is a reference's", "for x, ts in sorted(tables[f.type].items()) if of_refs & ts}", "for x, ts in sorted(tables[f.type].items())}", select=_R)
m("a pointer leads to the first class shown", "if (c := nearest(by)) is not None},", "if (c := min(by)) is not None},", select=_R)
m("the records of an object are a list's", ".get((off, 0), {}) if f.size == 8 else {}", ".get((off, 0), {})", select=_R)
m("every use of an element is a record", "for (u, _w), (_f, ea) in sorted(own.items()) if u.startswith(READ)}})", "for (u, _w), (_f, ea) in sorted(own.items())}})", select=_R)
# -- both builds
_B = "builds_say or builds_do_not or builds_compared"
m("a list on one build is one", "every = set.intersection(*(set(e) for e in each.values())) if each else set()", "every = set().union(*(set(e) for e in each.values())) if each else set()", select=_B)
m("one build's list alone is not told", "    differ = [f\"{n}+{off:#x}: a list on one build only\" for n, off in set().union(*each.values()) - every]\n", "    differ = []\n", select=_B)
m("a type one build shows is two", "            a, b = sorted((of(one.setdefault(e[at][\"type\"], at)), of(at)))\n            first[b] = a\n", "            of(at)\n", select=_B)
m("elements of two lengths are one", "        if len(sizes) > 1:\n", "        if False:\n", select=_B)
m("a length no build shows is one", "sizes = {e[at][\"size\"] for e in each.values() for at in ats} - {0}", "sizes = {e[at][\"size\"] for e in each.values() for at in ats}", select=_B)
m("what one build says of a pointer is so", "said = {x: c for x, c in leads[0].items() if all(o.get(x) == c for o in leads)}", "said = leads[0]", select=_B)
m("a reference on one build is one", "if len(by) == len(each)},", "},", select=_B)
m("records are read alike of all lists of a type", "found._replace(read={b: e[at][\"read\"] for b, e in each.items()})", "found._replace(read={b: e[ats[0]][\"read\"] for b, e in each.items()})", select=_B)
m("a reference on one build alone is no disagreement", "                if any(x not in r[\"references\"] for r in here)]\n", "                if False]\n", select=_B)
