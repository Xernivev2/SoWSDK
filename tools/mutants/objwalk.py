# SPDX-License-Identifier: MIT
"""Mutants for the walk of what a function does with an object, and of the classes it can be (roadmap 3.13:
sdkgen/objwalk.py, sdkgen/objclass.py; tests/test_objwalk.py)."""

OW, OC = "sdkgen/objwalk.py", "sdkgen/objclass.py"
MUTANTS = []


def m(name, old, new, expr, path=OW):
    MUTANTS.append((f"objwalk: {name}", path, old, new, ["tests/test_objwalk.py", "-k", expr], False, None))


# what an instruction makes of the place it reaches
_I = "makes_of_the_place"
m("movsd says a double", 'DOUBLE = frozenset({"addsd"', 'DOUBLE = frozenset({"movsd", "addsd"', _I)
m("movss says nothing", 'SINGLE = frozenset({"movss", ', "SINGLE = frozenset({", _I)
m("comisd reads what capstone says", "8 if m in DOUBLE else op.size, at)", "op.size, at)", _I)
m("cmpltss says nothing", "if m in SINGLE and op.size == 4 or kind and kind.group(1) == \"ss\":", "if m in SINGLE and op.size == 4:", _I)
m("cmpltsd says nothing", "if m in DOUBLE or kind and kind.group(1) == \"sd\":", "if m in DOUBLE:", _I)
m("cmpltps says nothing", '(m in PACKED or kind and kind.group(1) == "ps") and', "m in PACKED and", _I)
m("addps says one float", 'and op.size == 16:\n            return "floats"', 'and op.size == 16:\n            return "float"', _I)
m("a mask of every bit is a mask", 'return "zero" if imm is not None and imm & ones == ones else "bits"', 'return "bits"', _I)
m("a call through a place says nothing", 'if m in ("call", "jmp"):\n            return "pointer"\n', 'if m in ("call", "jmp"):\n            return "load"\n', _I)
m("two integers converted at once are one", 'return "block" if m.startswith("cvtdq") else "signed"', 'return "signed"', _I)
m("a widened move says no sign", '        if m in SIGNED:\n            return "signed"\n        if m in UNSIGNED:', "        if m in UNSIGNED:", _I)
m("neg in memory is a move", '        if m == "neg":\n            return "integer"\n', "", _I)
m("a locked instruction is another", '.removeprefix("lock ")', "", _I)
m("a prefetch reads its place", "[bwdq]$|prefetch", "[bwdq]$", _I)
m("memory at a loaded value says nothing", '            rec.use(v, guards, "pointer", 8, at)\n', "", _I)

_S = "what_a_store_says"
m("or m, -1 is a mask", 'if m == "or" and imm is not None and imm & ones == ones:', "if False:", _S)
m("and m, 0 is a mask", "(imm == 0 or by[:3] == (NUM, (), 0))", "by[:3] == (NUM, (), 0)", _S)
m("a stored 1 is any constant", 'return ("one" if size == 1 else "ones") if not other else "constant" if size == 1', 'return "constant" if size == 1', _S)
m("a stored 0 is any constant", '    if not any(each):\n        return "clear"\n', "", _S)
m("a wider constant sets one flag", '("one" if size == 1 else "ones") if not other', '"one" if not other', _S)
m("0x202 may set two flags", "for i, b in enumerate(each) if b > 1)", "for i, b in enumerate(each) if b > 2)", _S)
m("a constant does not say which bytes it sets to numbers", 'else f"constant@{other}"', 'else "constant"', _S)
m("or m, -1 is any constant", "return constant(imm, op.size)           #", 'return "constant"           #', _S)
m("a constant in a register is a value", "if written and held[0] == NUM:", "if False:", _S)
m("a register's constant is as wide as it was", "return constant(held[2], op.size)", "return constant(held[2], 4)", _S)
m("a setcc's register is a value", "            return (TRUTH, NONE), (), 0, 1, NONE\n", "            return None\n", _S)
m("a setcc is a store", '        if m.startswith("set"):\n            return "truth"\n', "", _S)
m("an indexed access is a field's", '"array" if op.mem.index or row else', '"array" if row else', _S)
m("a string instruction reaches one field", '"array" if op.mem.index or row else', '"array" if op.mem.index else', _S)
m("an xmm store of 16 bytes is a value's", 'if name.startswith(("xmm", "ymm")) and op.size >= 8 and m not in STORES:', "if False:", _S)
m("pextrd reads its memory", "or m in STORES\n", "\n", _S)
m("a byte flipped is a number", 'size == 1 and (m == "not" or m in', "size == 1 and (m in", _S)
m("a byte xor 1 is a number", '(imm is None or m == "xor" and imm == 1)', "imm is None", _S)
m("a byte combined with a value is a number", '(imm is None or m == "xor" and imm == 1)', '(m == "xor" and imm == 1)', _S)
m("any mask of a byte may be a flag's", '(imm is None or m == "xor" and imm == 1)', "True", _S)

_C = "says_its_branch"
m("a compare in memory says no sign", 'return "zero" if imm == 0 else _order(after, imm is not None)', 'return "zero" if imm == 0 else "equal"', _C)
m("a compare of the value says no sign", "order = _order(after, imm is not None)", 'order = "equal"', _C)
m("an unsigned order against a constant is a sign", 'return "integer" if constant and order == "unsigned" else order', "return order", _C)
m("a value widened with zeros keeps its order's sign", 'return "unsigned" if wider and order != "equal" else order', "return order", _C)
m("a value widened and compared for equality is unsigned", 'return "unsigned" if wider and order != "equal" else order', 'return "unsigned" if wider else order', _C)
m("a test for zero is a mask", '            if got.startswith("condition"):\n                return "zero"\n', "", _C)
m("the branch in the next block is not read", "after = after if after is not None else self._block(at + insn.size) or []", "after = after or []", _C)

# a loaded value followed
_V = "loaded_value_is_followed"
m("a value converted widened with zeros is signed", 'if m in FROM_INT:\n            return "unsigned" if wider else "signed"', 'if m in FROM_INT:\n            return "signed"', _V)
m("a byte converted in an xmm register is signed", "wider = wider or m in FROM_INT and width < 4 ", "wider = wider ", _V)
m("a byte widened with zeros and shifted is signed", '"unsigned" if wider or m in UNSIGNED else "signed"', '"unsigned" if m in UNSIGNED else "signed"', _V)
m("a part of a value is its use", "                    if v[1] and size < v[3]:\n                        continue ", "                    if False:\n                        continue ", _V)
m("a part of a value is followed", "return v if src.size >= v[3] else None", "return v", _V)
m("a new zero is a use", 'if m in ("xor", "sub", "sbb") and len(ops) == 2 and ops[0].type', "if m in () and len(ops) == 2 and ops[0].type", _V)
m("a spill is not read back", 'return vals.get(slot) if slot is not None and src.size == 8 and m == "mov" else None', "return None", _V)
m("a spill written over in part still holds", "k[1] < place[1] + size and place[1] < k[1] + 8", "k[1] == place[1]", _V)
m("the last use of a kind is kept", "have[(kind, width)] = min(at, have.get((kind, width), at))", "have[(kind, width)] = max(at, have.get((kind, width), at))", _V)
m("neg and sbb make a number", 'return "zero" if after and mnemonic(after[0]) == "sbb" else "integer"', 'return "integer"', _V)
m("any neg asks for zero", 'return "zero" if after and mnemonic(after[0]) == "sbb" else "integer"', 'return "zero"', _V)
m("movd is not followed", 'MOVES = frozenset({"mov", "movzx", "movd"})', 'MOVES = frozenset({"mov", "movzx"})', _V)
_X = "register_of_an_address"
m("an index is no use", "[(op.mem.index, True)] if op.type == X86_OP_MEM and op.mem.index and not self._either(insn, op, vals) else []", "[]", _X)
m("either register of two is the index", " and not self._either(insn, op, vals) else []", " else []", _X)
m("either register of two is the address", "            if op.mem.index and op.mem.scale == 1 and v[1]:\n                continue ", "            if False:\n                continue ", _X)
m("no base is known to be an address", "return op.mem.scale == 1 and not (", "return op.mem.scale == 1 or not (", _X)
_Z, _T = "test_finds_zero", "followed_and_handed_on"
m("a register found zero holds its value", "            if zero is not None:\n", "            if False:\n", _Z)
m("the other way is found zero", '(to == self._target(last)) != (m in ("je", "jz"))', '(to == self._target(last)) == (m in ("je", "jz"))', _Z)
m("a low half found zero is the whole", "ops[0].size == 4 and v is not None and v[3] <= 4", "ops[0].size == 4", _Z)
m("a mask with a zero is a mask", "(imm == 0 or by[:3] == (NUM, (), 0))", "imm == 0", _Z)
m("a value the first way found zero is lost", "        elif x[:3] == (NUM, (), 0) and of_object(y):\n            out[k] = y[:4] + (y[4] | (gb - g),)\n", "", f"{_Z} or {_T}")
m("a value the second way found zero is lost", "        elif y[:3] == (NUM, (), 0) and of_object(x):\n            out[k] = x[:4] + (x[4] | (ga - g),)\n", "", f"{_Z} or {_T}")
m("any constant is a null pointer", "elif x[:3] == (NUM, (), 0) and of_object(y):", "elif x[0] == NUM and of_object(y):", _T)

# an object followed
m("sub moves an address forward", '-by if m in ("dec", "sub") else by, dst.size)', "by, dst.size)", _T)
m("an address inside is not followed", "return self._moved(vals.get(self._reg(insn, src.mem.base)) if src.mem.base and not src.mem.index else None, src.mem.disp, dst.size)",
  "return None", _T)
m("a tail jump hands nothing on", 'elif not (m == "jmp" and self.fg.local(t, prim)):', 'elif m == "call":', _T)
m("a call changes no register", 'elif k in gone or k in ("rax", "xmm0", "rflags"):', 'elif k in ("rax", "xmm0", "rflags"):', _T)
m("a call changes every volatile register", "gone = VOLATILE if t is None else clobbers(self._decoder, self.base, self.fg, self.ends, self._clobbers, t)",
  "gone = VOLATILE", _T)
m("code after a call that never returns runs", "if t is not None and self.ends(t):", "if False:", _T)
m("where paths meet either's value stands", "        if y is None:\n            continue\n", "        if y is None:\n            out[k] = x\n            continue\n", _T)
m("two values that meet are the first", "        if x == y:\n            out[k] = x\n", "        if x == y or not isinstance(k, tuple) and k.startswith(\"r\") and k != \"rsp\":\n            out[k] = x\n", _T)
m("a path falls past a place a jump lands", "if blk and at in lands:", "if False:", _T)
m("blocks are read in the order they are found", "return nodes, done[::-1]", "return nodes, list(nodes)", "finds_zero")
_F = "lies_in_the_frame"
m("a call handed the frame changes none of it", "or any(a <= k[1] and (k[1] < 0 or a >= 0) for a in given)", "", _F)
m("a local's address reaches the home space", "any(a <= k[1] and (k[1] < 0 or a >= 0) for a in given)", "any(a <= k[1] for a in given)", _F)
m("a callee keeps its caller's home space", "k[1] < top[2] + HOME", "k[1] < top[2]", _F)
m("a push stores nothing", 'self._put(vals, slot, vals.get(name) if name else None, 8)', "pass", _F)
m("an indexed store changes one slot", "op.size if not row else -slot[1] if slot[1] < 0 else 1 << 32)", "op.size)", _F)
m("a store of part of a slot is the value", 'whole = m == "mov" and op.size == 8 and ops[1].type == X86_OP_REG', 'whole = m == "mov" and ops[1].type == X86_OP_REG', _F)
m("a long walk is not cut", "        out.cut = not nodes\n", "", "too_long")

_AL = "after_a_loop"
m("a loop's register holds after it what the first pass left", "                            brings.pop(k, None)\n", "                            pass\n", _AL)
m("a loop is read once", "            if not more:\n                return out\n", "            return out\n", _AL)
m("a loop changes what it does not", "                        if v[:4] != y[:4]:\n", "                        if True:\n", f"{_AL} or takes_nothing_away")
m("a register that follows a link is lost after the loop", "(links if of_object(v) and of_object(y) and v[1] != y[1] else changed)", "changed", _AL)
m("an address a loop moves on is what it was", "(links if of_object(v) and of_object(y) and v[1] != y[1] else changed)", "(links if of_object(v) and of_object(y) else changed)", _AL)
m("a loop is the block it ends with", " else changed).setdefault(s, set())\n", " else changed).setdefault(pos, set())\n", _AL)
_CT = "constants_count"
m("a loop constants count may end at its first link", ' | (links.get(h, set()) if "counted" in vals else set()):', ":", _CT)
m("a loop ends at its first link by no compare", '(links.get(h, set()) if "counted" in vals else set())', "links.get(h, set())", f"{_CT} or {_AL}")
m("a constant counted down counts nothing", "(a[0] == NUM or m in", "(m in", _CT)
m("two addresses a constant apart count nothing", '(a[0] == NUM or m in ("cmp", "sub") and not isinstance(a[0], tuple))', "a[0] == NUM", _CT)
m("what the object holds counted down is a constant", 'or m in ("cmp", "sub") and not isinstance(a[0], tuple))', "or not isinstance(a[0], tuple))", _CT)
m("a local counted down counts nothing", "        if any((slot := self._place(insn, op, vals)) is not None and not of_object(vals.get(slot)) for op in ops):\n            return True\n", "", _CT)
m("a compare of the object after one of constants is one", '                vals.pop("counted", None)\n', "                pass\n", _CT)

# what code asks of an object
_G = "class_check_guards"
m("a class check guards nothing", 'return "rflags", frozenset({guard}), NONE', "return None", _G)
m("a class check guards the way it fails", 'return "rflags", frozenset({guard}), NONE', 'return "rflags", NONE, frozenset({guard})', _G)
m("a helper's truth guards nothing", '        if isinstance(a[0], tuple) and a[0][0] == TRUTH and by == 0:\n            return "rflags", NONE, a[0][1]\n', "", _G)
m("a helper that returns the object is none", "                        elif of_object(v):\n                            self._helpers[fn] = v[:4] + (held,)\n", "", _G)
m("a helper handed the ClassDef is none", "if path[-2:] == (CLASS_INFO, 0):", "if len(path) == 2 and path[-2:] == (CLASS_INFO, 0) and root == 0 and False:", _G)
m("a guard holds where only one way has it", "    g, out = ga & gb, {}\n", "    g, out = ga | gb, {}\n", _G)
m("a guard holds of any object", "if g[0] != DEF and g[1][0] == root and g[1][1] == path[:len(g[1][1])])", "if g[0] != DEF)", _G)
m("a checked object is not told", "                        rec.asks({guard})\n", "", _G)
m("a helper's checked object is not told", "            rec.asks(held)\n", "", _G)
m("every guard asks an object for its class", "            if g[0] == IS:\n                self.checks", "            if True:\n                self.checks", _G)
_N = "virtual_function_answers"
m("a virtual function's number is not known", "return (SLOT, this[:3], op.mem.disp), (), 0, 4, NONE", "return None", _N)
m("a number compared leads both ways", "return \"rflags\", frozenset({said + (True,)}), frozenset({said + (False,)})", "return \"rflags\", frozenset({said + (True,)}), NONE", _N)
m("a number moved is as it was", "frozenset({by - a[2] & 0xFFFFFFFF})", "frozenset({by & 0xFFFFFFFF})", _N)
m("-1 compared is another number", "frozenset({by - a[2] & 0xFFFFFFFF})", "frozenset({by - a[2]})", _N)
m("one byte of -1 compared is 255", "b[2] if ops[0].size > 1 else (b[2] & 0xFF ^ 0x80) - 0x80", "b[2] if ops[0].size > 1 else b[2] & 0xFF", _N)
m("dec asks for zero", '{"test": 0, "dec": 1, "inc": -1}', '{"test": 0, "dec": 0, "inc": -1}', _N)
m("a switch says nothing", 'if m in ("ja", "jae") and len(succ) > 2:', "if False:", _N)
m("a switch's cases count from zero", "frozenset(i - v[2] & 0xFFFFFFFF for i, t in enumerate(table) if t == to)", "frozenset(i for i, t in enumerate(table) if t == to)", _N)
m("a switch's cases are in order of place", "table = self.fg.order.get(at, [])", "table = sorted(set(self.fg.order.get(at, [])))", _N)
_BE = "guards_what_lies_beside"
m("a field compared guards nothing", 'if of_object(a) and a[1] and by:\n            return "rflags", beside(a), beside(a, False)', 'if False:\n            return "rflags", beside(a), beside(a, False)', _BE)
m("a field compared says nothing where it is not equal", 'return "rflags", beside(a), beside(a, False)', 'return "rflags", beside(a), NONE', "beside_a_field_compared or lies_beside")
m("a tag taken from says nothing where it is not equal", "a[4], frozenset(g[:3] + (False,) for g in a[4] if g[0] == BESIDE)", "a[4], NONE", _BE)
m("a compare with 0 is a tag's", "if of_object(a) and a[1] and by:", "if of_object(a) and a[1]:", _BE)
m("a tag taken from in steps is lost", "return (TAG, v[:2]), (), by, 4, beside(v)", "return None", _BE)
m("a tag taken from in steps is none", "if isinstance(a[0], tuple) and a[0][0] == TAG and by != a[2]:", "if False:", _BE)
m("an order guards nothing", "            if way or len(succ) == 2:\n                return way\n", "            return NONE\n", _BE)
m("either way of an order is the same", "g[:3] + (to == self._target(last),)", "g[:3] + (True,)", _BE)
m("memory behind a value handed on moved says nothing of it", 'if p == () and not place and b[root][0] and ("pointer", 8) in uses:', "if False:", "what_a_callee_does")
_DB = "beside_a_field_compared_is_in_doubt"
m("a use beside a field compared is like any", 'doubt = "?" if in_doubt(p, under | tested(guards, b)) else ""', 'doubt = ""', _DB)
m("a callee knows of no field compared", "mine, under | tested(guards, b), says", "mine, under, says", _DB)
m("a tag is in doubt itself", "0 < abs(t[-1] - p[-1]) <= NEAR", "abs(t[-1] - p[-1]) <= NEAR", _DB)
m("a tag tells the kind of the whole object", "0 < abs(t[-1] - p[-1]) <= NEAR", "0 < abs(t[-1] - p[-1])", _DB)
_U = "guess_at_a_table"
m("a guess at a table guards nothing", 'return "rflags", frozenset({(HOLDS, (x[0], path, 0), entry, y[2])}), NONE', "return None", _U)
m("a guess in memory is not read", "        v = vals.get(self._reg(insn, op.mem.base)) if op.mem.base and not op.mem.index else None\n        return step(", "        v = None\n        return step(", _U)
m("a table's address is an entry's", "and self.pe.is_exec(y[2]) else (x[1][:-1], None)", "and True else (x[1][:-1], 0)", _U)

# a function and all it calls
_H = "done_to_the_object"
m("what is read from the object is handed on as the object", "return path + (moved + p[0],) + p[1:], d, w", "return path, d, w", _H)
m("an inner address's place is the object's", "return path + (moved + place[0],) + place[1:] if", "return path + (place[0],) + place[1:] if", _H)
m("a value read wider is its place's use", 'if width is not None and n != width:', "if False:", _H)
m("only the first parameter is an object", 'given = tuple(v if of_object(v := vals.get(r)) and len(v[1]) <= DEEP else None for r in PARAMS)',
  'given = tuple(v if r == "rcx" and of_object(v := vals.get(r)) and len(v[1]) <= DEEP else None for r in PARAMS)', _H)
m("four bytes are an address", "if width != 8 or len(path) + len(p) > DEEP:", "if len(path) + len(p) > DEEP:", _H)
_A = "address_stored_in_a_field"
m("a stored address is a value", '            if written and op.size == 8 and held[0] in (IMAGE, FRAME):\n                return "address"\n', "", _A)
m("a frame address stored is a value", "held[0] in (IMAGE, FRAME)", "held[0] == IMAGE", _A)
m("an object's own address stored is a value", "if written and op.size == 8 and of_object(held) and not held[1]:", "if False:", _A)
m("whatever a parameter was given is an address", 'or b[r] is not None and not b[r][0] else "store"', 'or True else "store"', _A)
m("four bytes of an address are one", "if written and op.size == 8 and of_object(held) and not held[1]:", "if written and of_object(held) and not held[1]:", _A)
_R = "calls_itself"
m("a row's next element is a place", "given = tuple(g if g is None or g[1] or not g[2] else None for g in given)", "pass", _R)
m("a function that calls itself is read once", "                    if t == f: ", "                    if t == f:\n                        continue\n                    if t == f: ", _R)
m("how deep the calls went is not told", "self.deepest = max(self.deepest, n if layer else 0)", "pass", _R)
m("calls are followed one deeper", "for n in range(self.depth):", "for n in range(self.depth + 1):", "how_deep")
_L = "leaves_the_object"
m("a callee that leaves the object is read", "                if any(mine == top for mine, _off in over) and f != fn:\n                    continue ",
  "                if False:\n                    continue ", _L)
m("a place past the end is the class's", "                    if (mine, p[0]) in over:\n                        continue\n", "", _L)
m("a field ending past the object is its own", "p[0] + min(growing.widths(uses)) > size(mine)", "p[0] >= size(mine)", _L)
m("a place before the object is its own", "(p[0] < 0 or p[0] + min", "(p[0] + min", _L)
m("a place below an address handed on is the object's", "                over = below | {", "                over = {", _L)
_HD = "reads_a_blocks_header"
m("what free reads past a block's header is the object's", "p = placed(root, place, there if place else b)", "p = placed(root, place, b)", _HD)
m("a table past a block's header is the object's", "for (root, place, guards), calls in w.through.items():\n                    p = placed(root, place, there)", "for (root, place, guards), calls in w.through.items():\n                    p = placed(root, place, b)", _HD)
m("what free is handed is handed on as the object", "tuple(bound(g, there) for g in given), mine", "tuple(bound(g, b) for g in given), mine", _HD)
m("a value free is handed is no pointer", "p = placed(root, place, there if place else b)", "p = placed(root, place, there)", _HD)

# which classes
_K = "classes_an_object_can_be"
m("a class check passes every class", 'return self.records.get(guard[2]) in self.defs(name)', "return True", _K, OC)
m("a computed answer meets no guard", "return said is None or (said in guard[3]) == guard[4]", "return (said in guard[3]) == guard[4]", _K, OC)
m("an answer that is not asked for meets", "(said in guard[3]) == guard[4]", "said in guard[3]", _K, OC)
m("a table's entry passes every class", "return guard[2] // 8 < len(t[\"slots\"]) and int(t[\"slots\"][guard[2] // 8], 16) == guard[3]", "return True", _K, OC)
m("a table's address passes every class", 'return int(t["rva"], 16) == guard[3]', "return True", _K, OC)
m("an xor answers nothing", 'return 0 if mnemonic(insn) == "xor"', 'return None if mnemonic(insn) == "xor"', _K, OC)
m("an or with -1 answers nothing", "src.imm & 0xFFFFFFFF == 0xFFFFFFFF:", "False:", _K, OC)
m("-1 in eight bytes is another number", "(src.imm if dst.size > 1 else (src.imm & 0xFF ^ 0x80) - 0x80) & 0xFFFFFFFF", "(src.imm if dst.size > 1 else (src.imm & 0xFF ^ 0x80) - 0x80)", _K, OC)
m("one byte's -1 is 255", "(src.imm if dst.size > 1 else (src.imm & 0xFF ^ 0x80) - 0x80) & 0xFFFFFFFF", "src.imm & 0xFFFFFFFF", _K, OC)
m("a bool answers nothing", 'not in ("al", "eax", "rax")', 'not in ("eax", "rax")', _K, OC)
m("an object is the first class that can be", "self.common(left) if left else None", "left[0] if left else None", _K, OC)
m("a place is the class's own", "return next(n for n in self.line(name) if self.base(n) is None or off >= self.size[self.base(n)])", "return name", _K, OC)
_D = "stands_under_a_guard"
m("a guard no class meets stops nothing", "return cls is not None, cls\n", "return True, cls\n", _D)
m("a guard on another object is not weighed", "                return False, cls\n", "                pass\n", _D)
m("what another object is not stops the code", "elif g[0] != SAYS or g[4]:", "else:", _D)
m("a callee runs on the class above the guard", "k = (t, tuple(bound(g, there) for g in given), mine, ", "k = (t, tuple(bound(g, there) for g in given), top, ", _D)
m("a pointer asked for its class is not told", "                        out.asked.setdefault((top, p), set()).update(records)\n", "                        pass\n", _D)

# whose field
_W, FD = "whose_field", "sdkgen/fields.py"
m("a shared function's object is any holder's", "return next((n for n in lines[0] if all(n in x for x in lines[1:])), None)", "return lines[0][0]", _W, OC)
m("a function of two roots is read to the larger's end", "least = min(known.size[t] for t in tops)", "least = max(known.size[t] for t in tops)", _W, FD)
m("a place is the common class's", "have = places[known.owner(cls, p[0])].setdefault(p, {})", "have = places[cls].setdefault(p, {})", _W, FD)
m("a named method has no object", '            out[int(f["function"], 16)].add(cls)', "            pass", _W, FD)
m("a constructor has no object", '[c.get("ctor_rva"), c.get("dtor_rva")]', '[c.get("dtor_rva")]', _W, FD)
# -- a part of an inlined memcmp
_M = "part_of_a_memcmp"
m("a part of a memcmp in memory is a number", 'return "block" if _alike(insn, m, after) else "integer"', 'return "integer"', _M)
m("a part of a memcmp once loaded is a number", '        if _alike(insn, m, after):\n            return "block"\n', "", _M)
m("fewer bytes asked for 0 are several fields'", "or a.type != X86_OP_REG or a.size != 8 or", "or a.type != X86_OP_REG or", _M)
m("less a constant is several fields' difference", " or a.size != 8 or insn.operands[1].type == X86_OP_IMM:", " or a.size != 8:", _M)
m("an order asks whether two are alike", 'mnemonic(after[0]) in ("jne", "je"):\n        return True', 'mnemonic(after[0]) in ("jne", "je", "jb"):\n        return True', _M)
m("only a branch at once asks whether two are alike", 'return reads is not None and mnemonic(reads) == "test" and', "return False and", _M)
m("a test with another register asks for 0", 'all(op.type == X86_OP_REG and op.reg == a.reg for op in reads.operands)', 'any(op.type == X86_OP_REG and op.reg == a.reg for op in reads.operands)', _M)
m("what reads a part of it first does not count", "if name in {_norm(x.reg_name(r)) for r in x.regs_access()[0]}), None)", 'if mnemonic(x) == "test"), None)', _M)
m("only the whole register is read", "if name in {_norm(x.reg_name(r)) for r in x.regs_access()[0]}), None)", "if a.reg in x.regs_access()[0]), None)", _M)
