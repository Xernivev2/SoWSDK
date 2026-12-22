# SPDX-License-Identifier: MIT
"""Mutants for what each function of the classes' tables reads of its parameters (roadmap 3.11 step
2: sdkgen/slotparams.py, read by sdkgen/arguments.py; tests/test_slotparams.py)."""

SPF = "sdkgen/slotparams.py"
SP = "tests/test_slotparams.py"


def _k(expr):
    return [SP, "-k", expr]


MUTANTS = [
    # report F 8.5
    ("slotparams: home slots are written through rsp alone, not a copy of it", SPF,
     '''        return self.rsp if r == "rsp" else self.frames.get(r)''',
     '''        return self.rsp if r == "rsp" else None''',
     _k("copy_of_rsp"), False, None),
    ("slotparams: a read is definite where some path has not written the register", SPF,
     '''            if r not in b.wu:
                b.definite(r, at, None, r in b.kept)''',
     '''            if r not in b.wi:
                b.definite(r, at, None, r in b.kept)''',
     _k("every_path_writes"), False, None),
    ("slotparams: a direct call keeps every register on the definite side", SPF,
     '''        changed = VOLATILE if mw is None else (mw | RESULT)''',
     '''        changed = RESULT''',
     _k("callee_keeps"), False, None),
    ("slotparams: the definite side drops what a callee is seen to write, not what it may", SPF,
     '''        mw = self.may_write(t) if t is not None and slot is None else None''',
     '''        mw = self.seen_writes(t) if t is not None and slot is None else None''',
     _k("callee_keeps"), False, None),
    ("slotparams: movss's destination is read", SPF,
     '''            reads.discard(d)                            # its upper lanes kept: no part of a float''',
     '''            pass                                        # its upper lanes kept: no part of a float''',
     _k("reads_nothing"), False, None),
    ("slotparams: a call through this's table is resolved over every class's table", SPF,
     '''[(s, ([(c, s["slot"])], unknown)) for s in rec.get("this_calls", [])]''',
     '''[(s, ([(x["name"], s["slot"]) for x in classes], unknown)) for s in rec.get("this_calls", [])]''',
     [SP, "-k", "resolved_per_class"], False, None),
    ("slotparams: a callee cut at the depth reads nothing", SPF,
     '''            if need and (sub is None or sub.possible is None):
                rec.possible |= entry_m
                if stack:
                    rec.possible.add(ANY_STACK)
            elif need:''',
     '''            if need and (sub is None or sub.possible is None):
                pass
            elif need:''',
     _k("past_the_depth"), False, None),
    ("slotparams: callees are walked six calls down", SPF,
     '''DEPTH = 24                        # calls walked down for what a callee reads''',
     '''DEPTH = 6                         # calls walked down for what a callee reads''',
     [SP, "-k", "slot_params_of_the_steam_exe"], False, "steam-1.21"),
    # what an instruction reads
    ("slotparams: a zeroing idiom reads its register", SPF,
     '''            reads.discard(d)                            # xor edx, edx: zero, whatever edx held''',
     '''            pass                                        # xor edx, edx: zero, whatever edx held''',
     _k("reads_nothing"), False, None),
    ("slotparams: a three-operand zeroing idiom reads its register", SPF,
     '''            reads.discard(reg_name(insn, ops[1].reg))''',
     '''            pass''',
     _k("reads_nothing"), False, None),
    ("slotparams: or r, -1 reads its register", SPF,
     '''            reads.discard(d)                            # every bit set''',
     '''            pass                                        # every bit set''',
     _k("reads_nothing"), False, None),
    ("slotparams: and r, 0 reads its register", SPF,
     '''        elif m == "and" and len(ops) == 2 and ops[1].type == X86_OP_IMM and ops[1].imm == 0:
            reads.discard(d)''',
     '''        elif m == "and" and len(ops) == 2 and ops[1].type == X86_OP_IMM and ops[1].imm == 0:
            pass''',
     _k("reads_nothing"), False, None),
    ("slotparams: movhps keeps nothing of its destination", SPF,
     '''            low.add(d)                                  # its low 64 bits kept: a double's value''',
     '''            pass                                        # its low 64 bits kept: a double's value''',
     _k("reads_nothing"), False, None),
    ("slotparams: cmov reads its source alone", SPF,
     '''            reads.add(d)                                # kept where the condition fails''',
     '''            pass                                        # kept where the condition fails''',
     _k("cmov"), False, None),
    ("slotparams: a compare does not read its memory operand", SPF,
     '''    if m in READ_ONLY:
        return 2, False''',
     '''    if m in READ_ONLY:
        return 0, False''',
     _k("memory_operands"), False, None),
    ("slotparams: arithmetic does not read its memory operand", SPF,
     '''    if m in RMW:
        return 2, True''',
     '''    if m in RMW:
        return 0, True''',
     _k("memory_operands"), False, None),
    ("slotparams: a move reads its memory destination", SPF,
     '''    if m == "pop" or m.startswith(("mov", "vmov", "set", "stos")):
        return 0, True''',
     '''    if m == "pop" or m.startswith(("mov", "vmov", "set", "stos")):
        return 2, True''',
     _k("memory_operands"), False, None),
    ("slotparams: an instruction of no known kind surely reads its memory destination", SPF,
     '''    return 1, True


def positions''',
     '''    return 2, True


def positions''',
     _k("memory_operands"), False, None),
    ("slotparams: a stack position is read only at its start", SPF,
     '''    return [f"s{5 + (o - STACK) // 8}" for o in range(lo - (lo - STACK) % 8, hi + 1, 8)]''',
     '''    return [f"s{5 + (e - STACK) // 8}"] if e >= STACK and (e - STACK) % 8 == 0 else []''',
     _k("tail_jump"), False, None),
    ("slotparams: a call's memory operand is not read", SPF,
     '''                if t is None:
                    self._memory(insn, m, ops, at, b)   # call [rsp + 0x50]: a pointer in a stack position''',
     '''                if False:
                    self._memory(insn, m, ops, at, b)   # call [rsp + 0x50]: a pointer in a stack position''',
     _k("memory_operands"), False, None),
    ("slotparams: push [mem] does not read it", SPF,
     '''                if r is None:
                    self._memory(insn, m, ops, at, b)   # push [mem] reads it, pop [mem] writes it''',
     '''                if False:
                    self._memory(insn, m, ops, at, b)   # push [mem] reads it, pop [mem] writes it''',
     _k("memory_operands"), False, None),
    # home slots and the frame
    ("slotparams: saving a register in its home slot reads it", SPF,
     '''        if spilled is not None:
            reads.discard(spilled)''',
     '''        if False:
            reads.discard(spilled)''',
     _k("copy_of_rsp"), False, None),
    ("slotparams: a home slot read back reads no register", SPF,
     '''                        if how == 2 and (o, r) in b.homes_i:
                            b.definite(r, at)           # its home slot read back''',
     '''                        if False:
                            b.definite(r, at)           # its home slot read back''',
     _k("copy_of_rsp"), False, None),
    ("slotparams: va_start hands no saved register on", SPF,
     '''        self.rec.possible.update(r for o, r in self.homes_u if o >= floor)''',
     '''        pass''',
     _k("copy_of_rsp"), False, None),
    ("slotparams: an address in the parameter area reaches no stack position", SPF,
     '''        if e >= STACK or any(o == floor for o, _r in self.homes_u):
            self.rec.possible.add(ANY_STACK)''',
     '''        if False:
            self.rec.possible.add(ANY_STACK)''',
     _k("parameter_area or copy_of_rsp"), False, None),
    ("slotparams: a local in a home slot reaches every stack position", SPF,
     '''        if e >= STACK or any(o == floor for o, _r in self.homes_u):''',
     '''        if True:''',
     _k("parameter_area"), False, None),
    ("slotparams: a frame register built by lea is no frame", SPF,
     '''                facts = (False, False, set(), None if fo is None else fo + src.mem.disp)''',
     '''                facts = (False, False, set(), None)''',
     _k("copy_of_rsp"), False, None),
    ("slotparams: a read through a lost rsp is no stack position's", SPF,
     '''                if base_reg == "rsp" and not op.mem.index:   # rsp lost: any position's''',
     '''                if False:   # rsp lost: any position's''',
     _k("frame_and_a_probe"), False, None),
    ("slotparams: leave loses rsp", SPF,
     '''        if m == "leave":                                # mov rsp, rbp; pop rbp''',
     '''        if False:                                       # mov rsp, rbp; pop rbp''',
     _k("frame_and_a_probe"), False, None),
    ("slotparams: sub rsp, rax loses rsp", SPF,
     '''                b.rax if ops[1].type == X86_OP_REG and reg_name(insn, ops[1].reg) == "rax" else None''',
     '''                None''',
     _k("frame_and_a_probe"), False, None),
    ("slotparams: a call loses rax's constant", SPF,
     '''        if mw is None or "rax" in mw:
            b.rax = None''',
     '''        if True:
            b.rax = None''',
     _k("frame_and_a_probe"), False, None),
    # calls, jumps and their callees
    ("slotparams: a call through a pointer writes nothing on the definite side", SPF,
     '''        mw = self.may_write(t) if t is not None and slot is None else None''',
     '''        mw = self.may_write(t) if t is not None and slot is None else frozenset()''',
     _k("pointer_and_pushes"), False, None),
    ("slotparams: a call through a pointer reads nothing", SPF,
     '''            rec.pointer |= entry_m
            rec.possible |= entry_m''',
     '''            rec.pointer |= entry_m''',
     _k("pointer_and_pushes"), False, None),
    ("slotparams: a tail jump through a pointer reads no stack position", SPF,
     '''            rec.possible |= entry_m
            if stack:
                rec.possible.add(ANY_STACK)
        else:''',
     '''            rec.possible |= entry_m
        else:''',
     _k("pointer_and_pushes"), False, None),
    ("slotparams: a push reads nothing", SPF,
     '''                    b.rec.possible.add(r)               # saved: read only where it is restored''',
     '''                    pass                                # saved: read only where it is restored''',
     _k("pointer_and_pushes"), False, None),
    ("slotparams: a pop writes no parameter register", SPF,
     '''                    if r in PARAMS:
                        b.wu.add(r)
                        b.wi.add(r)
                    b.drop({r})''',
     '''                    b.drop({r})''',
     _k("pointer_and_pushes"), False, None),
    ("slotparams: a cut callee leaves the walk whole", SPF,
     '''            if need and (sub is None or sub.truncated or sub.cut is not None):
                rec.truncated = True''',
     '''            if False:
                rec.truncated = True''',
     _k("past_the_depth"), False, None),
    ("slotparams: a callee's definite reads are not passed on", SPF,
     '''                    if name in entry_d:
                        b.definite(name, at, t, k or name in b.kept)''',
     '''                    if False:
                        b.definite(name, at, t, k or name in b.kept)''',
     _k("past_the_depth"), False, None),
    ("slotparams: a callee's read is passed on where the register is its entry value on some path", SPF,
     '''                    if name in entry_d:
                        b.definite(name, at, t, k or name in b.kept)''',
     '''                    if name in entry_m:
                        b.definite(name, at, t, k or name in b.kept)''',
     _k("entry_value"), False, None),
    ("slotparams: a call passes the stack positions on", SPF,
     '''                    elif tail and b.rsp == 0 and name.startswith("s") and name not in b.wu \\''',
     '''                    elif name.startswith("s") and name not in b.wu \\''',
     _k("tail_jump"), False, None),
    ("slotparams: a callee read whole possibly reads every register", SPF,
     '''                rec.possible |= handed & entry_m''',
     '''                rec.possible |= entry_m''',
     _k("tail_jump"), False, None),
    ("slotparams: a callee's calls through its own table hand nothing on", SPF,
     '''list(sub.this_calls.items()) + list(sub.object_calls.items())''', '''list(sub.object_calls.items())''',
     [SP, "-k", "entry_value"], False, None),
    ("slotparams: a call on a known object is a pointer's", SPF,
     '''        elif t is None and known is None and at in self.known:''', '''        elif False:''',
     [SP, "-k", "test_a_call_on_another_object"], False, None),
    ("slotparams: a callee's call on a known object is its caller's own read", SPF,
     '''                    if a in self.known:''', '''                    if False:''',
     [SP, "-k", "callees_call"], False, None),
    ("slotparams: a register written before a callee's call is passed on to it", SPF,
     '''"possible": c["possible"] & entry_m,''', '''"possible": set(c["possible"]),''',
     [SP, "-k", "callees_call"], False, None),
    ("slotparams: a register one path wrote is surely passed on to a callee's call", SPF,
     '''on = {"definite": c["definite"] & entry_d,''', '''on = {"definite": set(c["definite"]),''',
     [SP, "-k", "callees_call"], False, None),
    ("slotparams: a register kept to a callee's call rests on nothing", SPF,
     '''"kept": (c["kept"] | b.kept) & entry_d,''', '''"kept": set(c["kept"]),''',
     [SP, "-k", "callees_call"], False, None),
    ("slotparams: a call hands its stack to its callee's tail jump", SPF,
     '''if stack and "stack_wu" in c else {})}''', '''if "stack_wu" in c else {})}''',
     [SP, "-k", "callees_call"], False, None),
    ("slotparams: a call may read what it itself shows it does not take", SPF,
     '''            entry_d, entry_m = entry_d & can, entry_m & can''', '''            pass''',
     [SP, "-k", "shows_it_does_not_take"], False, None),
    ("slotparams: a position given in one register may be in the other", SPF,
     ''' and by.get(POSITION[r], r) == r)''', ''')''',
     [SP, "-k", "shows_it_does_not_take"], False, None),
    ("slotparams: a callee's tail jump through its own table hands no stack position on", SPF,
     '''                    handed |= c["possible"] | ({ANY_STACK} if "stack_wu" in c else set())''',
     '''                    handed |= c["possible"]''',
     _k("entry_value"), False, None),
    ("slotparams: the possible side keeps every register across a direct call", SPF,
     '''        b.wi |= (self.seen_writes(t) if t is not None and slot is None else VOLATILE) & PARAMS''',
     '''        b.wi |= (RESULT if t is not None and slot is None else VOLATILE) & PARAMS''',
     _k("callee_keeps"), False, None),
    ("slotparams: the possible side drops every register at a direct call", SPF,
     '''        b.wi |= (self.seen_writes(t) if t is not None and slot is None else VOLATILE) & PARAMS''',
     '''        b.wi |= VOLATILE & PARAMS''',
     _k("callee_keeps"), False, None),
    ("slotparams: the possible side keeps every register across a call through this's table", SPF,
     '''        b.wi |= (self.seen_writes(t) if t is not None and slot is None else VOLATILE) & PARAMS''',
     '''        b.wi |= (self.seen_writes(t) if t is not None and slot is None else RESULT) & PARAMS''',
     _k("resolved_per_class"), False, None),
    ("slotparams: kept is never set", SPF,
     '''        b.kept |= entry_d - changed''',
     '''        pass''',
     _k("callee_keeps"), False, None),
    ("slotparams: kept holds where one path crossed a call", SPF,
     '''UNION = (True, False, False, False, True, False, False, False, False)''',
     '''UNION = (True, False, True, False, True, False, False, False, False)''',
     _k("callee_keeps"), False, None),
    ("slotparams: a copy of this is not this", SPF,
     '''                facts = (s in b.this, s in b.vt, {k for r, k in b.slotp if r == s}, b.frame_of(s))''',
     '''                facts = (False, s in b.vt, {k for r, k in b.slotp if r == s}, b.frame_of(s))''',
     _k("resolved_per_class"), False, None),
    # paths
    ("slotparams: a path falling into a jump target goes on in its block", SPF,
     '''            if at != pos and at in joins:
                return [((at, b.rsp), b.state())]''',
     '''            if False:
                return [((at, b.rsp), b.state())]''',
     _k("every_path_writes"), False, None),
    ("slotparams: a switch's cases are no places paths meet", SPF,
     '''                    if m in ("ja", "jae"):
                        out.update(self.fg.cases(blk))''',
     '''                    if False:
                        out.update(self.fg.cases(blk))''',
     _k("switch"), False, None),
    ("slotparams: a switch's jump is a call through a pointer", SPF,
     '''                if m == "jmp" and t is None and pos in self._dispatch:
                    return []                           # a switch: its cases are walked from its bound check''',
     '''                if False:
                    return []                           # a switch: its cases are walked from its bound check''',
     _k("switch"), False, None),
    ("slotparams: a switch's jump writes every register", SPF,
     '''                    if m == "jmp" and t is None and pos in self._dispatch:
                        break                           # a switch: its cases are followed''',
     '''                    if False:
                        break                           # a switch: its cases are followed''',
     _k("switch"), False, None),
    ("slotparams: no switch's jump is marked", SPF,
     '''        if mnemonic(last) in ("ja", "jae") and self.fg.cases(blk):''',
     '''        if False:''',
     _k("switch"), False, None),
    ("slotparams: __fastfail goes on", SPF,
     '''    return m in ("ret", "int3", "ud2", "hlt") or (m == "int" and insn.op_str == "0x29") or null_store(insn)''',
     '''    return m in ("ret", "int3", "ud2", "hlt") or null_store(insn)''',
     _k("paths_that_end"), False, None),
    ("slotparams: a store to the null page goes on", SPF,
     '''    return m in ("ret", "int3", "ud2", "hlt") or (m == "int" and insn.op_str == "0x29") or null_store(insn)''',
     '''    return m in ("ret", "int3", "ud2", "hlt") or (m == "int" and insn.op_str == "0x29")''',
     _k("paths_that_end"), False, None),
    # cut walks and the order of the walks
    ("slotparams: a walk past its budget goes on", SPF,
     '''            if n > BUDGET:
                return _cut(out, f"longer than {BUDGET} instructions")''',
     '''            if False:
                return _cut(out, f"longer than {BUDGET} instructions")''',
     _k("cut_short"), False, None),
    ("slotparams: code that cannot be read is read as nothing", SPF,
     '''            if not blk:
                return _cut(out, f"no code at {pos:#x}")''',
     '''            if not blk:
                continue''',
     _k("cut_short"), False, None),
    ("slotparams: a jump target search cut short leaves the walk whole", SPF,
     '''        if joins is None:
            return _cut(out, f"more than {MAX_BLOCKS} blocks")''',
     '''        if joins is None:
            joins = frozenset()''',
     _k("cut_short"), False, None),
    ("slotparams: a cut walk is read as possibly reading nothing", SPF,
     '''    out.possible, out.cut = None, why''',
     '''    out.possible, out.cut = set(), why''',
     _k("cut_short"), False, None),
    ("slotparams: a walk at any depth answers for every depth", SPF,
     '''            if d == depth or (d <= depth and not got.truncated and got.cut is None):''',
     '''            if True:''',
     _k("order_of_the_walks"), False, None),
    ("slotparams: what a callee may write at any depth answers for every depth", SPF,
     '''            if d == depth or (got is not None and d <= depth):''',
     '''            if True:''',
     _k("order_of_the_walks"), False, None),
    ("slotparams: the last read met is the evidence", SPF,
     '''    return min(old, new, key=lambda e: (e[2], e[0], -1 if e[1] is None else e[1]))''',
     '''    return new''',
     _k("evidence_kept"), False, None),
    ("slotparams: the lowest address is the evidence, kept or not", SPF,
     '''    return min(old, new, key=lambda e: (e[2], e[0], -1 if e[1] is None else e[1]))''',
     '''    return min(old, new, key=lambda e: (e[0], e[2], -1 if e[1] is None else e[1]))''',
     _k("evidence_kept"), False, None),
    # per holder class (resolve)
    ("slotparams: a slot the table does not have reads nothing", SPF,
     '''                if not entries and shown == unknown:    # no such slot: a call through a pointer''',
     '''                if not entries and shown == unknown:
                    continue''',
     [SP, "-k", "resolved_per_class"], False, None),
    ("slotparams: a call through this's table passes every register its slot reads", SPF,
     '''                    add = may & set(site["possible"])''', '''                    add = set(may)''',
     [SP, "-k", "resolved_per_class"], False, None),
    ("slotparams: a call through this's table passes a register it does not hold surely", SPF,
     '''                    if name in PARAMS and name in site["definite"]:''',
     '''                    if name in PARAMS:''',
     _k("resolved_per_class"), False, None),
    ("slotparams: a site's kept registers do not make the read kept", SPF,
     '''                        kept = kept or name in site["kept"]''',
     '''                        kept = kept''',
     _k("resolved_per_class"), False, None),
    ("slotparams: a tail jump through this's table passes no stack position", SPF,
     '''                    elif not (name not in PARAMS and stack and ANY_STACK not in site["stack_written"]
                              and name not in site["stack_written"]):''',
     '''                    elif True:''',
     _k("resolved_per_class"), False, None),
    ("slotparams: one pass over the classes' slots", SPF,
     '''    changed = True
    while changed:
        changed = False''',
     '''    changed = True
    for _pass in range(1):
        changed = False''',
     _k("resolved_per_class"), False, None),
    ("slotparams: a slot function not read whole reads nothing", SPF,
     '''            reads = EVERY if node["possible"] is None else node["possible"]''', '''            reads = node["possible"] or set()''',
     [SP, "-k", "carries_what_is_not_known"], False, None),
    ("slotparams: a truncated slot function is no matter", SPF,
     '''                if cut and not node["truncated"]:''', '''                if False:''',
     [SP, "-k", "carries_what_is_not_known"], False, None),
    ("slotparams: a call on another object is a pointer's in the end", SPF,
     '''targets.get(s["at"], ([], unknown))''', '''([], unknown)''',
     [SP, "-k", "reaches_its_classes"], False, None),
    ("slotparams: a whole list bounds nothing", SPF,
     '''                reads = slot.sure if slot.whole else within(reads, slot.may)''', '''                reads = within(reads, slot.may)''',
     [SP, "-k", "reaches_its_classes"], False, None),
    ("slotparams: what a slot's calls leave unset bounds nothing", SPF,
     '''                reads = slot.sure if slot.whole else within(reads, slot.may)''',
     '''                reads = slot.sure if slot.whole else reads''',
     [SP, "-k", "reaches_its_classes"], False, None),
    ("slotparams: a parameter known of a slot is not read through it", SPF,
     '''                sure.update(dict.fromkeys(slot.sure, False))''', '''                pass''',
     [SP, "-k", "reaches_its_classes"], False, None),
    ("slotparams: a cut function of a whole list leaves its caller cut", SPF,
     '''cut or (node["truncated"] and not (slot is not None and slot.whole))''', '''cut or node["truncated"]''',
     [SP, "-k", "reaches_its_classes"], False, None),
    ("slotparams: the calls of an unnamed object show nothing it takes", SPF,
     '''        sure = dict.fromkeys(shown.sure, False)''', '''        sure = {}''',
     [SP, "-k", "reaches_its_classes"], False, None),
    ("slotparams: the calls of an unnamed object show nothing it leaves", SPF,
     '''        return sure, within(may, shown.may), cut''', '''        return sure, may, cut''',
     [SP, "-k", "passes_the_stack"], False, None),
    ("slotparams: a stack position is within none a slot can take", SPF,
     '''if n in may or n not in PARAMS and ANY_STACK in may}''', '''if n in may}''',
     [SP, "-k", "passes_the_stack"], False, None),
    # the builds (compare)
    ("slotparams: the builds need not read the same definitely", SPF,
     '''        elif set(x["definite"]) != set(y["definite"]):''',
     '''        elif False:''',
     _k("must_agree"), False, None),
    ("slotparams: the builds' possible reads compared", SPF,
     '''        elif set(x["definite"]) != set(y["definite"]):''',
     '''        elif set(x["definite"]) != set(y["definite"]) or x["possible"] != y["possible"]:''',
     _k("must_agree"), False, None),
    ("arguments: the builds' slot_params are not compared", "sdkgen/arguments.py",
     '''        return slotparams.compare(pa, a["classes"], pb, b["classes"])''',
     '''        return []''',
     _k("comparison_holds"), False, None),
    ("arguments: slot_params need no classes to compare", "sdkgen/arguments.py",
     '''        if pa is None or pb is None or "classes" not in a or "classes" not in b:''',
     '''        if pa is None or pb is None:''',
     _k("comparison_holds"), False, None),
    ("catalog: the builds agree whatever their slot_params", "sdkgen/catalog.py",
     '''                and ra.get("properties_agree", True) and ra.get("slot_params_agree", True)''',
     '''                and ra.get("properties_agree", True)''',
     _k("catalog_comparison_holds"), False, None),
    ("catalog: the report does not say which class slots differ", "sdkgen/catalog.py",
     '''                  + "".join(f"; {d}" for d in ra.get("slot_params_differ", [])[:8]) + " |"]''',
     '''                  + " |"]''',
     _k("catalog_comparison_holds"), False, None),
    ("slotparams: a class one build lacks is no matter", SPF,
     '''        if x is None or y is None:
            out.append(f"{where}: in one build only")''',
     '''        if x is None or y is None:
            continue''',
     _k("must_agree"), False, None),
]
