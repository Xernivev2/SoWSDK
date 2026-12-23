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
m("lists that share a function are of two types", "    first = one_of(fns.values())\n", "    first = {f: f for mine in fns.values() for f in mine}\n")
m("a loop does not say how long an element is", "        sizes[t] |= {n for u, n in got[\"places\"].get(cls, {}).get(p, ()) if u in (STEPS, COUNTS)}\n", "")
m("the longest element wins", "next(iter(sizes[t])) if len(sizes[t]) == 1 else 0, by, here)", "max(sizes[t], default=0), by, here)")
m("what is reached from the end is no element", "for begins in (out, out[:-1] + (out[-1] - LAST,)):", "for begins in (out,):")
m("each element is another place", "out, off = begins, off % found.size", "out, off = begins, off")
m("elements of no known length are one", "(found := lists.get((cls, begins))) is not None and found.size:", "(found := lists.get((cls, begins))) is not None:")
m("a class below has lists of its own", "        cls = owner(cls, p[0]) if p else cls\n", "")
m("a list's elements stay where they are", "    arrays.move(got, folding(find(got, growers), owner))\n", "")
m("an element holds no arrays", "    arrays.fold(got, owner)                             # an element may hold arrays\n", "")
m("no place says that it is a list", "        got[\"places\"][cls].setdefault(p, {})[LIST, found.size] = (found.by, found.by)\n", "        pass\n")
m("lists behind a pointer have one type with those in classes", "        if len(p) == 1:\n            out[found.type].add((cls, p[0]))\n", "        out[found.type].add((cls, p[0]))\n")
# -- the lists freed in place
_F = "freed_in_place"
for label, old, new in [
    ("a function that asks no list who owns it frees it", "if path and (\"zero\", 1) in those and (\"clear\", 1) in those:", "if path and (\"clear\", 1) in those:"),
    ("a list goes on owning what was freed", "if path and (\"zero\", 1) in those and (\"clear\", 1) in those:", "if path and (\"zero\", 1) in those:"),
    ("the first address may stay", "for off, w in ((FIRST, 8), (LAST, 8), (ROOM, 4)))", "for off, w in ((LAST, 8), (ROOM, 4)))"),
    ("the last address may stay", "for off, w in ((FIRST, 8), (LAST, 8), (ROOM, 4)))", "for off, w in ((FIRST, 8), (ROOM, 4)))"),
    ("the room may stay", "for off, w in ((FIRST, 8), (LAST, 8), (ROOM, 4)))", "for off, w in ((FIRST, 8), (LAST, 8)))"),
    ("the elements need not be handed on", "v is not None and v[:4] == (root, path[:-1] + (at,), 0, 8) for", "v is not None for"),
    ("the end is handed on as the elements are", "v[:4] == (root, path[:-1] + (at,), 0, 8) for", "v[:4] == (root, path[:-1] + (at + LAST,), 0, 8) for"),
    ("the lists one address frees are of several types", "types.update({(cls, p): (at, f, at) for cls,", "types.update({(cls, p): (at + p[0], f, at) for cls,"),
    ("a list freed in place is handed on", "types.update({(cls, p): (at, f, at) for cls,", "types.update({(cls, p): (at, f, None) for cls,"),
    ("a list freed in place is of that type whoever works on it", " for p, uses in ps.items() if (cls, p) not in fns\n", " for p, uses in ps.items()\n"),
    ("a list freed in place is none", "for (u, _w), (f, at) in uses.items() if u == FREES})", "for (u, _w), (f, at) in uses.items() if False})"),
]:
    m(label, old, new, select=_F)
m("the walk notes no list freed in place", "            for at, asked in growing.freed(w.uses, w.calls).items():\n", "            for at, asked in ():\n", OW, select=_F)
m("a freed list is a field's use", "USES = frozenset({LIST, STEPS, FREES, COUNTS})", "USES = frozenset({LIST, STEPS, COUNTS})", select=_F)
# -- how many elements there are
_N = "how_many_elements"
for label, old, new in [
    ("any two addresses are a list's ends", "a[1] == b[1][:-1] + (b[1][-1] + growing.LAST,) \\\n", "True \\\n"),
    ("two objects' addresses are one list's", "and a[1] and b[1] and a[0] == b[0] and a[1] ==", "and a[1] and b[1] and a[1] =="),
    ("the address of a place is what lies there", "                and a[2:4] == b[2:4] == (0, 8):\n", "                and a[3] == b[3] == 8:\n"),
    ("half an address is one", "if not ops or ops[0].type != X86_OP_REG or ops[0].size != 8:\n            return {}\n        dst, src", "if not ops or ops[0].type != X86_OP_REG:\n            return {}\n        dst, src"),
    ("only the other register is multiplied", "for v, times in ((a, vals.get(\"rax\")), (vals.get(\"rax\"), a)):", "for v, times in ((a, vals.get(\"rax\")),):"),
    ("only rax is multiplied", "for v, times in ((a, vals.get(\"rax\")), (vals.get(\"rax\"), a)):", "for v, times in ((vals.get(\"rax\"), a),):"),
    ("a number's top bit is no sign", "(src.imm + (1 << 63)) % (1 << 64) - (1 << 63)", "src.imm % (1 << 64)"),
    ("what is added is all there is", "and spans(a)[0] == spans(b)[0] and spans(b)[1] == 0:", "and spans(a)[0] == spans(b)[0]:"),
    ("two lists' distances are added", "and spans(a)[0] == spans(b)[0] and spans(b)[1] == 0:", "and spans(b)[1] == 0:"),
    ("nothing makes up for the sign", "        if m == \"add\" and spans(a)[0] is not None", "        if False and spans(a)[0] is not None"),
    ("an end in memory is not read", "            b = step(v, src.mem.disp, 8)\n        if m == \"sub\"", "            pass\n        if m == \"sub\""),
    ("half of the distance is divided", "if len(ops) == 2 and ops[0].type == X86_OP_REG and ops[0].size == 8 and ops[1].type == X86_OP_IMM else None\n        place, by", "if len(ops) == 2 and ops[0].type == X86_OP_REG and ops[1].type == X86_OP_IMM else None\n        place, by"),
    ("a shift that takes no sign divides", "                    if m == \"sar\":\n", "                    if m in (\"sar\", \"shr\"):\n"),
]:
    m(label, old, new, OW, select=_N)
m("a product is as wide as a shift", "    if not by:\n        return 1 << shift\n", "    if True:\n        return 1 << shift\n", select="number_divides_by")
m("any number divides", "return n if n and (1 << 64 + shift) // n + 1 == by else None", "return n or None", select="number_divides_by")
m("what counts the elements does not say how long one is", "if u in (STEPS, COUNTS)}", "if u == STEPS}", select="counts_them_says")
m("a loop does not say it", "if u in (STEPS, COUNTS)}", "if u == COUNTS}", select="loop_says")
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
m("a list lies where its path begins", "            each[to].append(f)\n    found = at_places(each)", "            each[k[0], k[1][0]].append(f)\n    found = at_places(each)", select=_R)
m("any table in an element is a reference's", "for x, ts in sorted(tables[f.type].items()) if of_refs & ts}", "for x, ts in sorted(tables[f.type].items())}", select=_R)
m("a pointer leads to the first class shown", "if (c := nearest(by)) is not None},", "if (c := min(by)) is not None},", select=_R)
m("the records of an object are a list's", ".get((off, 0), {}) if f.size == 8 else {}", ".get((off, 0), {})", select=_R)
m("every use of an element is a record", "for (u, _w), (_f, ea) in sorted(own.items()) if u.startswith(READ)}})", "for (u, _w), (_f, ea) in sorted(own.items())}})", select=_R)
# -- both builds
_B = "builds_say or builds_do_not or builds_compared"
m("a list on one build is one", "every = set.intersection(*(set(e) for e in each.values())) if each else set()", "every = set().union(*(set(e) for e in each.values())) if each else set()", select=_B)
m("one build's list alone is not told", "    differ = [f\"{n}+{off:#x}: a list on one build only\" for n, off in set().union(*each.values()) - every]\n", "    differ = []\n", select=_B)
m("a type one build shows is two", "    first = one_of(alike.values())\n", "    first = {at: at for at in every}\n", select=_B)
m("a type of one build is that of the other's name", "            alike[b, e[at][\"type\"]].append(at)\n", "            alike[\"\", e[at][\"type\"]].append(at)\n", select=_B)
m("elements of two lengths are one", "        if len(sizes) > 1:\n", "        if False:\n", select=_B)
m("a length no build shows is one", "sizes = {e[at][\"size\"] for e in each.values() for at in ats} - {0}", "sizes = {e[at][\"size\"] for e in each.values() for at in ats}", select=_B)
m("what one build says of a pointer is so", "said = {x: c for x, c in leads[0].items() if all(o.get(x) == c for o in leads)}", "said = leads[0]", select=_B)
m("a reference on one build is one", "if len(by) == len(each)},", "},", select=_B)
m("records are read alike of all lists of a type", "read={b: e[at][\"read\"] for b, e in each.items()}", "read={b: e[ats[0]][\"read\"] for b, e in each.items()}", select=_B)
m("the functions of one list of a type show every one", "e[at].get(\"in_place\", e[at][\"type\"]) for b", "e[ats[0]].get(\"in_place\", e[ats[0]][\"type\"]) for b", select="say_together")
m("one freed in place is shown by a function", "e[at].get(\"in_place\", e[at][\"type\"]) for b", "e[at][\"type\"] for b", select="say_together")
m("no build frees one in place", "here=frozenset(b for b, e in each.items() if \"in_place\" in e[at])", "here=frozenset()", select="say_together")
m("one freed in place is told as any other", "**({\"in_place\": f\"{f.here:#x}\"} if f.here is not None else {}), ", "", select="records_of_a_list")
_L = "every_path_says"
m("the last path to a list says all", "        best = min(those, key=lambda f: (f.here is not None, f))\n", "        best = those[-1]\n", select=_L)
m("a list one path frees in place is freed so", "min(those, key=lambda f: (f.here is not None, f))", "min(those, key=lambda f: (f.here is None, f))", select=_L)
m("a type whose lists are freed in place comes first", "one_of(((f.here is not None, f.type) for f in those)", "one_of(((f.here is None, f.type) for f in those)", select=_L)
m("one path says how long an element is", "size=next(iter(sizes[t])) if len(sizes[t]) == 1 else 0)", "size=best.size)", select=_L)
m("the longest path wins", "size=next(iter(sizes[t])) if len(sizes[t]) == 1 else 0)", "size=max(sizes[t], default=0))", select=_L)
m("a path that does not say how long says none", "|= {f.size} - {0}\n", "|= {f.size}\n", select=_L)
m("what is added to a list is of its own path's type", "tables[types.get(t, t)][x] |= ts", "tables[t][x] |= ts", select=_L)
m("each path's list has a type of its own", "best._replace(type=t[1],", "best._replace(type=best.type,", select=_L)
m("what is one with one of two is not one with the other", "            first[b] = a\n    return {x: of(x)", "            first[x] = of(those[0])\n    return {x: of(x)", select="one_with_what")
m("the last is the first", "a, b = sorted((of(those[0]), of(x)))", "b, a = sorted((of(those[0]), of(x)))", select="one_with_what")
m("a reference on one build alone is no disagreement", "                if any(x not in r[\"references\"] for r in here)]\n", "                if False]\n", select=_B)
# -- what is added to one
_A = "adds_a_reference"
m("an element holds nothing past its first bytes", "for x in range(0, wide - references.SIZE + 1, 8):", "for x in range(0, 1, 8):", select=_A)
m("a reference at the end of an element is none", "for x in range(0, wide - references.SIZE + 1, 8):", "for x in range(0, wide - references.SIZE, 8):", select=_A)
m("the element that was there is the one added", "at = ELEMENTS + wide + x ", "at = ELEMENTS + x ", select=_A)
m("a reference's first link may lead elsewhere", "if after == before == at + references.LINK and", "if before == at + references.LINK and", select=_A)
m("a reference's second link may lead elsewhere", "if after == before == at + references.LINK and", "if after == at + references.LINK and", select=_A)
m("a reference need not have its own address", " and itself == at and (t :=", " and (t :=", select=_A)
m("a reference needs no table", "(t := self.pe.va_to_rva(table)) is not None:", "(t := self.pe.va_to_rva(table)) != 0:", select=_A)
m("what a function makes is not kept", "            self.made[fn] = out\n", "            self.made[fn] = {}\n", select=_A)
_M = "references_made_in or references_that_adding"
m("what a function handed the list beside another adds is the list's", "for f, i in got[\"given\"].get((cls, p), ()) if not i for made", "for f, _i in got[\"given\"].get((cls, p), ()) for made", select=_M)
m("two tables of one place are the last's", ".setdefault(x, set()).add(t)\n", "[x] = {t}\n", select=_M)
m("what is added to a list is not its elements'", "            tables[types.get(t, t)][x] |= ts\n    out = []", "            pass\n    out = []", select=_M)
m("a list keeps no other table of its elements", "            tables[types.get(t, t)][x] |= ts\n    out = []", "            tables[types.get(t, t)][x] = ts\n    out = []", select=_M)
m("no table is known by what is added", "    return frozenset(t for by in got.get(\"makes\", {}).values() for ts in by.values() for t in ts)\n", "    return frozenset()\n", select=_M)
# -- the lists of the saved objects
SW, ES, SV = "sdkgen/savedwork.py", "sdkgen/emit_saved.py", "tests/test_savedwork.py"
_G, _E = "list_the_game_grows or step_in_an_element or list_that_grows or grows_where or freed_where_it_lies", "list_that_grows or list_found_that_grows or first_element_s"
for label, old, new in [
    ("a function handed the place beside another works on it", "if not j and given and (wide := self.walks.growers(fn)) is not None:", "if given and (wide := self.walks.growers(fn)) is not None:"),
    ("a list freed where it lies is not seen to grow", "if (growing.FREES, 0) in uses else ():", "if False else ():"),
    ("a list whose elements are counted grows", "if (growing.FREES, 0) in uses else ():", "if any(u in growing.USES for u, _n in uses) else ():"),
    ("what frees a list where it lies says how wide an element is", ".setdefault(fn, 0)\n        return out", ".setdefault(fn, 8)\n        return out"),
    ("a list freed where it lies grows in no other function", "                    out[at.object, at.path + (at.moved,)].setdefault(fn, 0)\n",
     "                    out[at.object, at.path + (at.moved,)] = {fn: 0}\n"),
    ("any function works on a list", "if not j and given and (wide := self.walks.growers(fn)) is not None:", "if not j and given and (wide := self.walks.growers(fn) or 0) is not None:"),
    ("a list that is only added to is none", "            if wide := set(fns.values()) - {0}:\n", "            if False:\n"),
    ("an element of no known length has none", "if wide := set(fns.values()) - {0}:", "if wide := set(fns.values()):"),
    ("a step in an element is its length", "steps[k] = wide | {n for n in steps[k] if any(w % n for w in wide)}", "steps[k] = wide | steps[k]"),
    ("a loop's step says nothing beside what is added", "steps[k] = wide | {n for n in steps[k] if any(w % n for w in wide)}", "steps[k] = wide"),
    ("a list ends where another function says", "                ends[k].add((\"range\", LIST // 2))\n", "                ends[k] = {(\"range\", LIST // 2)}\n"),
    ("a list is shown by what does not say how long an element is", "by[k] = min(fn for fn, n in fns.items() if n)", "by[k] = min(fns)"),
    ("what walks a list shows it before what adds to it", "by[k] = min(fn for fn, n in fns.items() if n)", "by.setdefault(k, min(fn for fn, n in fns.items() if n))"),
    ("the reference that is added is not seen", "**{at: fn for at, fn, _table in self.makes()}, **self.own(ITSELF)}", "**self.own(ITSELF)}"),
    ("the table of what is added is not kept", "            out[at][table] = fn\n", "            out[at] = {}\n"),
    ("what is added lies in the list", "return [((name, path + (x,)), fn, table)", "return [((name, path[:-1] + (path[-1] + x,)), fn, table)"),
    ("the shortest element is told", "\"size\": max(fns.values()), \"by\"", "\"size\": min(fns.values()), \"by\""),
    ("a list grows where every build shows it", "for at in sorted(set().union(*rows.values()))]\n    out[\"one\"] += [f\"grown", "for at in sorted(set.intersection(*map(set, rows.values())))]\n    out[\"one\"] += [f\"grown"),
    ("a list that one build shows to grow is not told", "    out[\"one\"] += [f\"grown {r['at']}\" for r in out[\"grown\"] if len(r[\"by\"]) < len(docs)]\n", ""),
]:
    m(f"savedwork: {label}", old, new, SW, SV, _G)
for label, old, new in [
    ("a list that grows is as long as another", "    return GROWN if f[\"grown\"] else LIST\n", "    return LIST\n"),
    ("every list grows", "    return GROWN if f[\"grown\"] else LIST\n", "    return GROWN\n"),
    ("a list that grows has another's type", "shape = \"DynArray\" if f[\"grown\"] else \"Array\"", "shape = \"Array\""),
    ("a list the save code names does not grow", "                f[\"grown\"] = f\"{key}+0x{f['at']:x}\" in self.grown\n", "                f[\"grown\"] = False\n"),
    ("a list the code finds does not grow", "\"how\": r[\"how\"], \"grown\": place in self.grown,", "\"how\": r[\"how\"], \"grown\": False,"),
    ("a list found is as long as another", "not any(lo < at + _long(f) and at < hi for lo, hi in taken):", "not any(lo < at + LIST and at < hi for lo, hi in taken):"),
    ("an object ends in its last list", "else _long(last) if last[\"is\"] == \"list\" else self.wide(last))", "else LIST if last[\"is\"] == \"list\" else self.wide(last))"),
    ("the room of a list is a field", "            _long(f) if f[\"is\"] == \"list\" else self.wide(f)\n", "            LIST if f[\"is\"] == \"list\" else self.wide(f)\n"),
    ("a list in an array's element does not grow", "(\"links\", \"behind\", \"lists\", \"grown\", \"rooms\",", "(\"links\", \"behind\", \"lists\", \"rooms\","),
]:
    m(f"saved.hpp: {label}", old, new, ES, "tests/test_emit_saved.py", _E)
