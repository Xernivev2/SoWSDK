# SPDX-License-Identifier: MIT
"""Mutants for the engine's interfaces (roadmap 3.19: tests/test_engine.py), and for the functions that leave a new object where a parameter points
(tests/test_births.py)."""

EN, OW, BI, VT = (f"sdkgen/{n}.py" for n in ("engine", "objwalk", "births", "vtables"))
TE, TB = "tests/test_engine.py", "tests/test_births.py"
MUTANTS = []


def m(label, path, old, new, select, tests=TE):
    MUTANTS.append((f"engine: {label}", path, old, new, [tests, "-k", select], False, None))


# -- a function that leaves a new object where a parameter points
P = "leaves_one_where"
m("a function leaves its caller no object", OW, "        left = self._leaves(fn)\n", "        left = None\n", P, TB)
m("what else is stored there does not matter", OW, " or rows[0][0] in w.mixed:\n", ":\n", P, TB)
m("0 is something else", OW, "                elif place[1] == (0,) and op.access & CS_AC_WRITE and not self._zeroes(insn, m, ops, what):\n", "                elif place[1] == (0,) and op.access & CS_AC_WRITE:\n", P, TB)
m("0 in a half is 0", OW, "        return ops[0].size == 8 and (what is not None", "        return True and (what is not None", P, TB)
m("any number is 0", OW, "m in (\"mov\", \"and\") and ops[1].type == X86_OP_IMM and not ops[1].imm)", "m in (\"mov\", \"and\") and ops[1].type == X86_OP_IMM)", P, TB)
m("one of two objects is the one", OW, "        if len(rows) != 1 or rows[0][1] < len(PARAMS)", "        if not rows or rows[0][1] < len(PARAMS)", P, TB)
m("what its caller hands it is new", OW, "        if len(rows) != 1 or rows[0][1] < len(PARAMS) or", "        if len(rows) != 1 or", P, TB)
m("a place in what a parameter leads to is its start", OW, "            if place == (0,) and root < len(PARAMS):\n                left", "            if root < len(PARAMS):\n                left", P, TB)
m("it is always the first parameter", OW, "[:2], rows[0][0], False)\n", "[:2], 0, False)\n", P, TB)
m("one that leaves an object returns it", OW, "[:2], rows[0][0], False)\n", "[:2], rows[0][0], True)\n", P, TB)
m("one that returns the object it leaves does not", OW, "else left._replace(back=True)\n", "else left\n", P, TB)
m("one that returns another object returns the one it leaves", OW, "        return made if left is None or left[:2] != made[:2] else left", "        return made if left is None else left", P, TB)
m("the frame does not hold it", OW, "                left[FRAME, to[2]] = it\n", "                pass\n", P, TB)
m("an address handed on is lost", OW, "                rec.born.setdefault((to[0], (0,), about(guards | to[4], to[0], ())), set()).add(it[0])\n", "                pass\n", P, TB)
m("what it returns is not where it left it", OW, "else {\"rax\": to} if self.itself(t, maker.into) else {}\n", "else {}\n", P, TB)
m("a member handed on is made here", OW, "to[1:4] == ((), 0, 8)):\n            to = None", "True):\n            to = None", P, TB)
m("the i-th parameter is the first", OW, "return v is not None and v[:4] == (i, (), 0, 8)\n", "return v is not None and v[:4] == (0, (), 0, 8)\n", P, TB)

# -- what a jump through a pointer may take (slotparams.py)
m("a jump that leaves a register unset takes the stack", "sdkgen/slotparams.py", "            stack = stack and (unset is None or unset > 5) ", "            stack = stack ", "takes_no_stack", "tests/test_slotparams.py")

# -- the fifth parameter, on the stack (slotcalls.py)
SC, TC = "sdkgen/slotcalls.py", "tests/test_slotcalls.py"
F, R, A = "that_is_not_written", "written_through_a_register", "parameter_after_a_call"
m("a fifth parameter is never missing", SC, "_stale(held[at]) or none.get(at))", "_stale(held[at]))", F, TC)
m("a fifth parameter not written hides one before it", SC, "_stale(held[at]) or none.get(at))", "none.get(at) or _stale(held[at]))", "leaves_unset", TC)
m("the block read last decides", SC, "                none[at] = min(no, none.get(at, no))\n", "                none[at] = no\n", F, TC)
m("a place written on one way is written", SC, "else self.wrote & other.wrote,\n", "else self.wrote | other.wrote,\n", "leaves_unset or not_written", TC)
m("the fifth parameter lies at the callee's home space", SC, "FIFTH = 0x20 ", "FIFTH = 0x18 ", F, TC)
m("a store reaches its first 8 bytes", SC, "for k in range(off, off + max(size, 1))}", "for k in (off,)}", F, TC)
m("an address taken is no write", SC, '            if m == "lea" or op.access & CS_AC_WRITE:\n', '            if m != "lea" and op.access & CS_AC_WRITE:\n', F, TC)
m("a read is a write", SC, '            if m == "lea" or op.access & CS_AC_WRITE:\n', "            if True:\n", F, TC)
m("a copy of rsp leads nowhere", SC, "            known, off = moved(reg_name(insn, src.reg), 0)\n", "            pass\n", R, TC)
m("half a register is an address", SC, "src.type == X86_OP_REG and ops[0].size == 8:", "src.type == X86_OP_REG:", R, TC)
m("an address made by lea leads nowhere", SC, "            known, off = place(src.mem)\n", "            pass\n", R, TC)
m("a number added does not move it", SC, "src.imm if m == \"add\" else -src.imm\n", "0 if m == \"add\" else -src.imm\n", R, TC)
m("a number taken away does not move it", SC, "src.imm if m == \"add\" else -src.imm\n", "src.imm if m == \"add\" else 0\n", R, TC)
m("a register added is 0", SC, "by = None if m == \"and\" or src.type != X86_OP_IMM else", "by = None if m == \"and\" else 0 if src.type != X86_OP_IMM else", R, TC)
m("rsp aligned is as far as it was", SC, "by = None if m == \"and\" or src", "by = 0 if m == \"and\" else None if src", R, TC)
m("an address added to a number leads nowhere", SC, "moved(reg_name(insn, src.reg) if dst not in self.at and src.type == X86_OP_REG else dst, by)", "moved(dst, by)", R, TC)
m("a place by an index is its first", SC, "None), None if mem.index else mem.disp)", "None), mem.disp)", R, TC)
m("an address in the index is none", SC, "for r in (mem.base, mem.index) if r]", "for r in (mem.base,) if r]", R, TC)
m("a write anywhere is none", SC, "self.wrote = None if off is None or self.wrote is None else", "self.wrote = self.wrote if off is None or self.wrote is None else", R, TC)
m("a push moves nothing", SC, "8 if m == \"pop\" else -8)", "8 if m == \"pop\" else 0)", R, TC)
m("a pop moves nothing", SC, "8 if m == \"pop\" else -8)", "0 if m == \"pop\" else -8)", R, TC)
m("a register written again leads there still", SC, "        self.called(writes)\n", "", R, TC)
m("an address stored in memory is in a register", SC, "if known and dst is not None or", "if known or", R, TC)
m("two addresses in one register are the first", SC, "and self.at[r] == other.at[r] else None for r in", "else None for r in", R, TC)
m("a call changes no address", SC, "                frame.called(changed)\n", "", A, TC)

# -- a table whose destructor is not in slot 0 (vtables.py)
m("a table ends at its own destructor", VT, "        if end == \"next_destructor\" and not self._deleting(slots[0]):\n", "        if False:\n", "destructor_further_on")
m("a table goes on past any destructor", VT, " and not self._deleting(slots[0]):\n", ":\n", "destructor_further_on")

# -- what the engine is made of
m("a part is not opened", EN, "                todo.append(((k, p[0]), one.where[0]))\n", "                pass\n", "made_of")
m("a kind met before is opened again", EN, "        if by in kinds:\n            continue\n", "        if len(out) > 9:\n            break\n", "met_before")
m("the base's table is the class's", EN, "    out.update({off: min(tables) for off, tables in own.items() if len(tables) == 1})\n", "    out = {**{off: min(tables) for off, tables in own.items() if len(tables) == 1}, **out}\n", "made_of")
m("two roots' parts are one's", EN, "                p = p._replace(holder=(p.holder[0] + n, p.holder[1]))\n", "                pass\n", "two_roots")

# -- what a global holds
m("any new object is the global's", EN, "    return found.pop() if len(found) == 1 else None\n\n\ndef globals_of", "    return found.pop() if found else None\n\n\ndef globals_of", "root_is_one")
m("what a caller hands on is new", EN, "        if not of_object(v) or v[0] < len(PARAMS) or v[1:4] != ((), 0, 8):\n            return None\n", "        if not of_object(v) or v[0] < len(PARAMS) or v[1:4] != ((), 0, 8):\n            continue\n", "root_is_one")
m("0 is another object", EN, "            if v is None or v[:3] != num(0)[:3]:\n                out.append((f, v))\n", "            if True:\n                out.append((f, v))\n", "root_is_one")
m("a store the walk does not reach is 0", EN, "            if v is None or v[:3] != num(0)[:3]:\n                out", "            if v is not None and v[:3] != num(0)[:3]:\n                out", "root_is_one")
m("a reference not decoded does not matter", EN, "    return None if unconfirmed else out\n", "    return out\n", "root_is_one")
m("an address taken does not matter", EN, "        if m == \"lea\":\n            return None\n", "        if m == \"lea\":\n            continue\n", "root_is_one")
m("a number stored is 0", EN, "ops[1].type == X86_OP_IMM and not ops[1].imm\n            v = num(0)", "ops[1].type == X86_OP_IMM\n            v = num(0)", "root_is_one")
m("one store of a global is all", EN, "{})[at] = v\n", "{})[at] = next(iter(rec.puts.get(at + insn.size + ops[0].mem.disp, {}).values()), v)\n", "globals_that_lead")
m("a global leads to one of two objects", EN, "        if len(found) == 1 and None not in found:\n", "        if None not in found:\n", "globals_that_lead")
m("a global that takes something else leads to an object", EN, "        if len(found) == 1 and None not in found:\n", "        found -= {None}\n        if len(found) == 1:\n", "globals_that_lead")
m("only constructors fill globals", EN, "        more = globals_of(go, walks, parts, members, leads, at_hand)\n", "        more = globals_of(go, walks, parts, members, leads)\n", "globals_that_lead")
m("a constructor of two parts fills it for the last", EN, "for k, p in enumerate(parts) if many[p.by] == 1}\n", "for k, p in enumerate(parts)}\n", "constructor_of_two")
m("a second base is the object", EN, "    return None if to is None else (to, v[2])\n", "    return None if to is None else (to, 0)\n", "globals_that_lead")

# -- what a function returns
m("null is another object", EN, "             for v, _guards in w.returns if v is None or v[:3] != num(0)[:3]}\n", "             for v, _guards in w.returns}\n", "function_of_a_table_returns")
m("one of two objects is returned", EN, "    return found.pop() if len(found) == 1 else None\n\n\nclass Known", "    return found.pop() if found else None\n\n\nclass Known", "function_of_a_table_returns")
m("its own object is news", EN, "    found = {None if v is not None and v[:3] == (0, (), 0) else reached(w, v, members, this)\n", "    found = {reached(w, v, members, this)\n", "function_of_a_table_returns")
m("a base's function counts from the object", EN, "(to := returned(walks.walk(f), members, e[:2])) is not None}\n        plain", "(to := returned(walks.walk(f), members, (e[0], 0))) is not None}\n        plain", "function_of_a_table_returns")
m("a function that hands the engine out is not known", EN, "        return self._object(to, at) if to is not None else super()._answer", "        return self._object(to, at) if to is not None and t is None else super()._answer", "who_calls")
m("those who call it are not read", EN, "        at_hand = set(users(leads)) | {c for f in (*direct, *kinds) for c in callers(f)}\n", "        at_hand = set(users(leads)) | {c for f in kinds for c in callers(f)}\n", "hands_the_engine_out")
m("a function that returns the engine makes one", EN, "        return None if got is not None and got.at in", "        return None if False and got.at in", "no_functions_own")

# -- who calls them
m("what a table's function returns is lost", EN, "            to = self.answers.get(self._slot(insn, ops, vals, rec))\n", "            to = None\n", "who_calls")
m("a call on another object is the table's", EN, "    if len(path) != 2 or this is None or this[:4] != (v[0], (), path[0], 8) or", "    if len(path) != 2 or this is None or", "on_another_object")
m("a slot loaded into a register is not called", EN, "        path = v[1] if of_object(v) and not v[2] and v[3] == 8 else ()\n", "        path = ()\n", "by_a_register")
m("a member of a part is the part", EN, "                if of_object(v) and v[0] in self._rec.known and not v[1]:\n", "                if False:\n", "member_of_the_engine")
m("a walk within another takes its objects", EN, "        finally:\n            self._rec = outer\n", "        finally:\n            pass\n", "ends_within")

# -- names
m("a text names no interface", EN, "            return m[1] or None, m[2]\n", "            return None, m[2]\n", "name_in_a_text or named_by_what")
m("what speaks is a function", EN, "    return (None, m[0]) if m is not None and m[1] in verbs else None\n", "    return (None, m[0]) if m is not None else None\n", "name_in_a_text or speaks")
m("what speaks is none", EN, "    return (None, m[0]) if m is not None and m[1] in verbs else None\n", "    return None\n", "name_in_a_text or speaks")
m("no other text says how a function begins", EN, "named = name_in(text, verbs)", "named = name_in(text)", "speaks")
m("any one word is a name", EN, "WORDS = rb\"(?:[A-Z][a-z0-9]+){2,}\"", "WORDS = rb\"(?:[A-Z][a-z0-9]+){1,}\"", "which_texts")
m("a header is a function", EN, "\\bI[A-Z]\\w+\\.[A-Z]\\w+\\b[\\x20-", "\\bI[A-Z]\\w+\\.\\w+\\b[\\x20-", "which_texts")
m("a name two slots say is the first's", EN, "            if not others and", "            if", "two_slots_say")
m("one of two names is a slot's", EN, " and n not in shared and len(texts[e]) == 1:\n", " and n not in shared:\n", "two_slots_say")
m("a name is one class's alone", EN, "es | (by.get(\"\", set()) if whose else set().union(*by.values()))", "set().union(*by.values())", "each_have_a_function")
m("a text that does not say whose is another's", EN, "es | (by.get(\"\", set()) if whose else set().union(*by.values()))", "es", "each_have_a_function")
m("a slot with the name is said to have none", EN, "if slots.get(e) != n) for n, by", "if True) for n, by", "each_have_a_function")
m("an interface's function is any other's", EN, "setdefault(named[0] or \"\", set())", "setdefault(\"\", set())", "each_have_a_function")
m("a class's function is any other's", EN, "{}).setdefault(mine[1], set())", "{}).setdefault(\"\", set())", "each_have_a_function")
m("an interface of two tables is the first's", EN, "    named = {next(iter(ats)): n for n, ats in on.items() if len(ats) == 1 and alone[next(iter(ats))] == 1}\n", "    named = {min(ats): n for n, ats in on.items() if alone[min(ats)] == 1}\n", "two_slots_say")
m("what a function it calls says is not its", EN, "above = {f} if f is None or f in of else set(callers(f))\n", "above = {f}\n", "named_by_what")
m("what a function many call says is the first's", EN, "above = {f} if f is None or f in of else set(callers(f))\n", "above = {f} if f is None or f in of else set(sorted(callers(f))[:1])\n", "named_by_what")
m("what one of several functions calls says is its", EN, "                if len(above) > 1:\n", "                if False:\n", "named_by_what")
m("the interface what several call names is the table's", EN, "                elif named[0]:\n", "                if named[0]:\n", "named_by_what")
m("a name several functions say is a slot's", EN, " and n not in shared and", " and", "named_by_what")
m("an interface asked of is any the function calls", EN, " and any(at == last for _slot, at, _size, _tail in calls)", "", "could_not_be_initialized")
m("the first call before the branch decides", EN, "for i in reversed(decides) if mnemonic(i)", "for i in decides if mnemonic(i)", "could_not_be_initialized")
m("what no call is may decide", EN, ' for i in reversed(decides) if mnemonic(i) == "call")', " for i in reversed(decides))", "could_not_be_initialized")
m("any branch on the way decides", EN, " if any(i.address - d.base == site for i in blocks.get(to, ()))), ())", "), ())", "could_not_be_initialized")

# -- an address converted to one of a base (objwalk.py), and the calls the tables' own functions make
B, O = "converted_to_its_bases", "own_functions_make"
m("the carry is no mask", OW, '            return vals.get("carry") if a == b else None\n', "            return None\n", B)
m("any register less the carry is its mask", OW, '            return vals.get("carry") if a == b else None\n', '            return vals.get("carry")\n', B)
m("a mask keeps any address", OW, " and v[3] == 8 and v[:2] == mask[0][1][:2]:", " and v[3] == 8:", B)
m("the mask is always the first", OW, "in ((vals.get(a), vals.get(b)), (vals.get(b), vals.get(a))):", "in ((vals.get(a), vals.get(b)),):", B)
m("the carry lasts", OW, '                vals.pop("carry", None)\n', "", B)
m("half a register is masked whole", OW, "src.type == X86_OP_REG and dst.size == src.size == 8:\n            return self._unless_null", "src.type == X86_OP_REG:\n            return self._unless_null", B)
m("a table's own functions call none", EN, "    for f in {*functions, *held}:\n", "    for f in functions:\n", O)
m("a base's function runs on the object", EN, "                on += [(n, off + path[0])] if len(path) == 1", "                on += [(n, path[0])] if len(path) == 1", O)
m("a member's call is no part's", EN, "members.get((n, off + path[0])) if len(path) == 2 else None", "None", O)
m("a base's member is the object's", EN, "members.get((n, off + path[0])) if len(path) == 2", "members.get((n, path[0])) if len(path) == 2", O)
m("a parameter's call is the object's", EN, " in held.get(f, ()) if root == 0 else ():", " in held.get(f, ()):", O)
m("what a leaf does is no function's", EN, "            f = go.holder(at)\n", "            f = go.fg.primary(at)\n", "globals_that_lead or root_is_one or constructor_of_two")

# -- the function an instruction is part of (globalobj.py)
GO, TA = "sdkgen/globalobj.py", "tests/test_argflow.py"
H = "instruction_is_part_of"
m("a leaf holds no instruction", GO, "        return next((e for entries in self._starts(at) for e in entries if at in self._descent(e)), None)\n", "        return None\n", H, TA)
m("the nearest start holds it", GO, " for e in entries if at in self._descent(e)), None)", " for e in entries), None)", H, TA)
m("a row's instruction may be another's", GO, "        if f is not None:\n            return f\n        return next((e for", "        return next((e for", H, TA)
