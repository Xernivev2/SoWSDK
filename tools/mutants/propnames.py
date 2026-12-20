# SPDX-License-Identifier: MIT
"""Mutants for the members named by the property their class's reader fills them with (roadmap 3.6:
sdkgen/propnames.py, read by sdkgen/arguments.py, named by sdkgen/derive.py, proofs checked by
sdkgen/facts.py; tests/test_propnames.py)."""

PN = "tests/test_propnames.py"
FIELDS = [PN, "-k", "fields_properties_name"]
EXE = [PN, "-k", "steam_exe"]

MUTANTS = [
    # the walk (PropertyPaths)
    ("propnames: a call's frame is given up before its key is read", "sdkgen/propnames.py",
     '''                self._pending = (here, self._property_call(t, st, here))   # before the frame is given up''',
     '''                super()._observe(insn, st, primary)
                self._pending = (here, self._property_call(t, st, here))   # before the frame is given up''',
     [PN, "-k", "frame_slot_holds or fields_properties_name"], False, None),
    ("propnames: arithmetic keeps a property's value", "sdkgen/propnames.py",
     '''            if m in COPIES and src.type == X86_OP_REG:
                v = st.get(_norm(insn.reg_name(src.reg)))
                if v is not None and v[0] == "attr":''',
     '''            if m in COPIES + ("mulss", "addss", "add", "imul") and src.type == X86_OP_REG:
                v = st.get(_norm(insn.reg_name(src.reg)))
                if v is not None and v[0] == "attr":''',
     FIELDS, False, None),
    ("propnames: a value made from a property is nothing", "sdkgen/propnames.py",
     '''            if made and not zero and not made <= names_in(v):''',
     '''            if False:''',
     FIELDS, False, None),
    ("propnames: sete's truth is the bool", "sdkgen/propnames.py",
     '''        elif m == "setne":
            f = st.get("_flags")''',
     '''        elif m.startswith("set"):
            f = st.get("_flags")''',
     [PN, "-k", "fields_properties_name"], False, None),
    ("propnames: a getter's result is in rax and xmm0 alike", "sdkgen/propnames.py",
     '''        v = ("attr", k, s[2], rcx, here)
        return (None, v, []) if s[2] == "float" else (v, None, [])''',
     '''        v = ("attr", k, s[2], rcx, here)
        return (v, v, [])''',
     FIELDS, False, None),
    ("propnames: a key maker's frame buffer holds no key", "sdkgen/propnames.py",
     '''                return rcx, None, [(("frame", rcx[1]), ("key", name))]    # a key in a frame buffer''',
     '''                return rcx, None, []    # a key in a frame buffer''',
     FIELDS, False, None),
    ("propnames: a record's store is held to its lookup, not to its string's getter", "sdkgen/propnames.py",
     '''                return ("attr", rcx[1], "record", rcx[3], rcx[4]), None, []''',
     '''                return ("attr", rcx[1], "record", rcx[3], here), None, []''',
     FIELDS, False, None),
    ("propnames: a small function calling a getter is no getter", "sdkgen/propnames.py",
     '''        if t not in self.getters and not self.small_getter(t):''',
     '''        if t not in self.getters:''',
     EXE, False, "steam-1.21"),
    ("propnames: a reader's walk is cut short as retpaths' is", "sdkgen/propnames.py",
     '''    BLOCKS = READER_BLOCKS''',
     '''    BLOCKS = 400''',
     EXE, False, "steam-1.21"),
    ("propnames: a creation's calls through this's table hand nothing on", "sdkgen/propnames.py",
     '''            todo += sorted(pp.create_slots(int(slots[i], 16)))''',
     '''            todo += []''',
     [PN, "-k", "creation_hands"], False, None),
    # the rule (read_properties)
    ("propnames: any record is the object's own", "sdkgen/propnames.py",
     '''            if v[3] not in own:''',
     '''            if False:''',
     FIELDS, False, None),
    ("propnames: [rdx + 0x198] is the object's record in any function", "sdkgen/propnames.py",
     '''            own = {("load", ("this",), RECORD, "i64"), ("load", OCS, CREATE_RECORD, "i64")}''',
     '''            own = {("load", ("this",), RECORD, "i64"), ("load", OCS, CREATE_RECORD, "i64"),
                   ("load", ("arg", "rdx"), CREATE_RECORD, "i64")}''',
     [PN, "-k", "fields_properties_name or creation_hands"], False, None),
    ("propnames: a store a branch may skip counts", "sdkgen/propnames.py",
     '''            elif not pp.postdominates(fn, at, v[4]):''',
     '''            elif False:''',
     FIELDS, False, None),
    ("propnames: another store over the field is no matter", "sdkgen/propnames.py",
     '''            elif others and (fn != f or pp.reaches(f, at, later)
                             or not all(pp.postdominates(f, v[4], q) for q in later)):''',
     '''            elif False:''',
     FIELDS, False, None),
    ("propnames: another store on a path the getter is not on is no matter", "sdkgen/propnames.py",
     '''            elif others and (fn != f or pp.reaches(f, at, later)
                             or not all(pp.postdominates(f, v[4], q) for q in later)):''',
     '''            elif others and (fn != f or pp.reaches(f, at, later)):''',
     FIELDS, False, None),
    ("propnames: an initial value before the getter is another store", "sdkgen/propnames.py",
     '''            elif others and (fn != f or pp.reaches(f, at, later)
                             or not all(pp.postdominates(f, v[4], q) for q in later)):''',
     '''            elif others:''',
     FIELDS, False, None),
    ("propnames: one property may name several fields", "sdkgen/propnames.py",
     '''        if len(by_key[(c, k)]) != 1:''',
     '''        if len(by_key[(c, k)]) < 1:''',
     FIELDS, False, None),
    ("propnames: a value made from a property beside it is no matter", "sdkgen/propnames.py",
     '''        others = sorted({n for o, w, ns in made[c] if o < off + width and off < o + w for n in ns})''',
     '''        others = []''',
     FIELDS, False, None),
    ("propnames: a method of the class may name a base's field", "sdkgen/propnames.py",
     '''        if all(s[5] != c for s in stores):''',
     '''        if False:''',
     FIELDS, False, None),
    # the machinery (Machinery), read from the exe
    ("propnames: the hash may write memory (the inlined copies are hashes)", "sdkgen/propnames.py",
     '''            if m in ("call", "jmp", "int3", "ud2") or (parts and "[" in parts[0] and m not in ("cmp", "test")):''',
     '''            if m in ("call", "jmp", "int3", "ud2"):''',
     [PN, "-k", "hash_is_found"], False, None),
    ("propnames: the hash need not read its string at [rcx]", "sdkgen/propnames.py",
     '''            reads = reads or "byte ptr [rcx]" in op''',
     '''            reads = True''',
     [PN, "-k", "hash_is_found"], False, None),
    ("propnames: the hash need not be called", "sdkgen/propnames.py",
     '''                return imuls == 1 and reads and bool(self.sites(t))''',
     '''                return imuls == 1 and reads''',
     [PN, "-k", "hash_is_found"], False, None),
    ("propnames: the hash may multiply twice", "sdkgen/propnames.py",
     '''                return imuls == 1 and reads and bool(self.sites(t))''',
     '''                return imuls >= 1 and reads and bool(self.sites(t))''',
     [PN, "-k", "hash_is_found"], False, None),
    ("propnames: a key maker drops every volatile register at the hash", "sdkgen/propnames.py",
     '''                for r in self._hash_writes:''',
     '''                for r in ("rax", "rcx", "rdx", "r8", "r9", "r10", "r11"):''',
     EXE, False, "steam-1.21"),
    ("propnames: a core's type is not the one its check compares with", "sdkgen/propnames.py",
     '''                        t = TYPES.get(int(parts[1], 0))''',
     '''                        t = "int"''',
     EXE, False, "steam-1.21"),
    ("propnames: every caller of the hash is a record lookup", "sdkgen/propnames.py",
     '''            elif self._is_lookup(lo, site, row[1]):''',
     '''            else:''',
     EXE, False, "steam-1.21"),
    # the names (sdkgen/derive.py) and their proofs (sdkgen/facts.py)
    ("derive: a property renames a field another rule names", "sdkgen/derive.py",
     '''        proof = f"prop:{r['class']}.{r['property']}"
        have = proposals.get(key)''',
     '''        proof = f"prop:{r['class']}.{r['property']}"
        have = None''',
     [PN, "-k", "never_renames"], False, None),
    ("derive: an agreeing name gets no property's proof", "sdkgen/derive.py",
     '''            if have["types"] == {r["ctype"]}:
                have["proof"].add(proof)''',
     '''            if have["types"] == {r["ctype"]}:
                pass''',
     [PN, "-k", "never_renames"], False, None),
    ("derive: a property's name may be one its class's line has", "sdkgen/derive.py",
     '''        clash = sorted((x, o) for x in line for o in subjects[x].get(subject, ()) if (x, o) != (c, off))''',
     '''        clash = []''',
     [PN, "-k", "never_renames"], False, None),
    ("propnames: a property's prefix is not its type's", "sdkgen/propnames.py",
     '''    return f"m_{PREFIX[row['type']]}{row['property']}"''',
     '''    return f"m_n{row['property']}"''',
     [PN, "-k", "no_other_rule_names"], False, None),
    ("facts: a prop proof is read as a Lua binding", "sdkgen/facts.py",
     '''        lua = pm.group("kind") == "lua"''',
     '''        lua = True''',
     [PN, "-k", "prop_proof"], False, None),
]
