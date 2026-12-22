# SPDX-License-Identifier: MIT
"""Mutants for the names the exe's own diagnostic texts give (roadmap 3.12): sdkgen/diagnostics.py, its
names in sdkgen/derive.py and sdkgen/facts.py, the IDs, the comparison and sdkgen/emit_named.py
(tests/test_diagnostics.py)."""

DT = "tests/test_diagnostics.py"
DG = "sdkgen/diagnostics.py"
DR = "sdkgen/derive.py"
EN = "sdkgen/emit_named.py"
AD = "sdkgen/addresses.py"

WHOLE, CTOR, REFUSE, LAST, SIZE, METHODS = ("whole_strings", "constructors_text_names", "refuses_a_constructors",
                                            "last_table", "size_is_one", "hold_a_name")
PRINT, NOT_PRINT, ONE = "printed_condition_names", "refuses_a_printed", "must_be_one"
SINGLE, NOT_SINGLE = "singletons_messages", "refuses_a_singleton"
QUOTE, PROOF, AGREE, HEADER, IDS, REPORT = ("quoted_name_is", "text_proof", "builds_must_agree", "header_of_the_named",
                                            "ids_of_the_named", "reports_say")


def m(name, old, new, pick, path=DG, needs=None):
    return ("diagnostics: " + name, path, old, new, [DT, "-k", pick], False, needs)


MUTANTS = [
    # the texts and their loads
    m("a longer string is a constructor's text", r'(\w+)::\1(?=\0)")', r'(\w+)::\1")', WHOLE),
    m("any X::Y is a constructor's text", r'(\w+)::\1(?=\0)")', r'(\w+)::\w+(?=\0)")', WHOLE),
    m("a load reaches four bytes short", "t = sec.rva + p + 7 +", "t = sec.rva + p + 3 +", WHOLE),
    m("a load no flow reaches is its function's", """                    return f if mnemonic(i) == "lea" else None
        return None""", """                    return f if mnemonic(i) == "lea" else None
        return f""", REFUSE),
    # gates
    m("every branch before a place is a gate", "                if not reached((a, s))]", "                if True]", NOT_PRINT),
    m("a compare before a jump's target sets the branch's flags", "len(b) < len(blocks[branches[a]])",
      "len(b) > len(blocks[branches[a]])", NOT_PRINT),
    m("any branch asks for zero", """        if mnemonic(last) not in ("je", "jne") or""", """        if False or""", NOT_PRINT),
    m("only a compare sets flags", "if writes_flags(blk[k])), None)", 'if mnemonic(blk[k]) in ("cmp", "test")), None)', NOT_PRINT),
    m("a compare with any number is with zero", "                return op.imm == 0", "                return True", NOT_PRINT),
    m("a compare with any register is with zero",
      """return op.type == X86_OP_REG and self._value(f, at, _norm(insn.reg_name(op.reg))) == ("imm", 0)""",
      "return op.type == X86_OP_REG", NOT_PRINT),
    m("a register holding zero is no zero",
      """return op.type == X86_OP_REG and self._value(f, at, _norm(insn.reg_name(op.reg))) == ("imm", 0)""", "return False", PRINT),
    m("a test of two registers asks for zero", "or ops[0].reg != ops[1].reg:", "or False:", NOT_PRINT),
    m("the register's last write need not be the load",
      "where = next((i for i in reversed(blk[:k]) if self._writes(i, reg)), None)",
      "where = next((i for i in reversed(blk[:k]) if self._writes(i, reg) and i.operands[1].type == X86_OP_MEM), None)", NOT_PRINT),
    m("a register loaded before the test is not followed", "        if op.type == X86_OP_REG:                         # a",
      "        if False:                         # a", PRINT),
    m("half of a loaded value is tested for it", """X86_OP_MEM \\
                    or op.size < where.operands[1].size:""", """X86_OP_MEM:""", NOT_SINGLE),
    m("an indexed place is one field", "if op.type != X86_OP_MEM or op.mem.index:", "if op.type != X86_OP_MEM:", NOT_PRINT),
    m("any object's field is this's", """        elif op.mem.base and self._value(f, where.address - self.base, _norm(where.reg_name(op.mem.base))) == ("this", f):""",
      "        elif op.mem.base:", NOT_PRINT),
    m("je goes on where the value is set", """if mnemonic(last) == "je" else nxt)""", """if mnemonic(last) == "jne" else nxt)""", PRINT),
    # classes
    m("the constructor's text may be loaded twice over", "        if len(fns) != 1:\n            return f\"", "        if False:\n            return f\"",
      REFUSE),
    m("an inlined constructor's text is ignored", "        if len(by_fn[f]) != 1:", "        if False:", REFUSE),
    m("a ClassDef class's name is taken again", """if row is not None and row["class"] in taken:""", """if False:""", REFUSE),
    m("a table stored in any object is this's", """            if st.get(b) != ("this", f):""", """            if b not in st:""", REFUSE),
    m("the first table stored counts too", "            if not after & set(stores):", "            if True:", LAST),
    m("one of two last tables is the class's", "        if len(final) != 1 or None in final:", "        if not final or None in final:", LAST),
    m("a half store leaves the table", "            whole = mnemonic(i) == \"mov\" and i.operands[0].size == 8\n",
      "            whole = True\n", LAST),
    m("a value that is no table is none stored", "            stores[a] = v[1] if whole and v and v[0] == \"rip\" else None",
      "            if whole and v and v[0] == \"rip\":\n                stores[a] = v[1]", LAST),
    m("the base is not read", """            if rcx == ("this", f) and g not in got:""", """            if False:""", CTOR),
    m("two sizes are one", "        if len(sizes) != 1:", "        if False:", SIZE),
    m("what callers allocate is not read", "        sizes = allocated | ({dtor", "        sizes = set() | ({dtor", SIZE),
    m("what the destructor frees is not read", """({dtor["frees"]} if dtor else set())""", """set()""", SIZE),
    m("a size nothing gives is let through", "        if not slots or not sizes:", "        if not slots:", SIZE, needs=None),
    m("a method's text is held to nothing", "        for r in self._other_owners(rows, methods):", "        for r in ():", METHODS),
    m("a method inherited by both speaks against its class", "            elif not at and any(", "            if any(", METHODS),
    m("a method in no named table speaks against its class", "            elif not at and any(f in o[\"slots\"] for o in rows) and r not in against:",
      "            elif not at and r not in against:", METHODS),
    m("one table is two classes'", """(("class", "name"), ("table", "table"))""", """(("class", "name"),)""", METHODS),
    # members
    m("another object's member is quoted", r"""(?:(?<![\w.>])|(?<=\bthis->))(m_""", r"""(?:)(m_""", ONE),
    m("this->m_bName is another object's", r"""(?:(?<![\w.>])|(?<=\bthis->))(m_""", r"""(?:(?<![\w.>]))(m_""", ONE),
    m("a text naming two members names the byte", "if len(names) != 1 else \"\"", "if len(names) < 1 else \"\"", ONE),
    m("a field of any width is the byte", "for o, w, null in gates or () if w == 1 and null})", "for o, w, null in gates or () if null})", NOT_PRINT),
    m("a byte that is set is the one quoted", "for o, w, null in gates or () if w == 1 and null})", "for o, w, null in gates or () if w == 1})", NOT_PRINT),
    m("the first of two bytes is the one", "                if len(zero) != 1:", "                if not zero:", NOT_PRINT),
    m("a text loaded early is printed", "                if not self.printed(site):", "                if False:", NOT_PRINT),
    m("a text in any register is an argument", """return reg in ("rcx", "rdx", "r8", "r9")""", "return True", NOT_PRINT),
    m("a text written over is printed", "                elif self._writes(i, reg):", "                elif False:", NOT_PRINT),
    m("a jump on the way ends the print", """                elif m == "jmp" and i.operands[0].type == X86_OP_IMM:
                    pos =""", """                elif m == "jmp" and False:
                    pos =""", NOT_PRINT),
    m("a base's byte is the class's", """if not (by[parent]["size"] if parent else 0) <= off < by[cls]["size"]:""",
      """if not off < by[cls]["size"]:""", NOT_PRINT),
    m("a subclass's byte is the class's", """if not (by[parent]["size"] if parent else 0) <= off < by[cls]["size"]:""",
      """if not (by[parent]["size"] if parent else 0) <= off:""", NOT_PRINT),
    m("one name for two bytes stands", """        for key in (lambda r: (r["class"], r["offset"]), lambda r: (r["class"], r["member"])):""",
      """        for key in ():""", ONE),
    m("the last class holding a function introduces it", "    tops = [n for n in held if all(n in line(m) for m in held)]",
      "    tops = held[-1:]", ONE + " or " + PRINT),
    # singletons
    m("only calls hand a text on", """(mnemonic(i) == "call" or (""", """(mnemonic(i) == "call" or False and (""", SINGLE),
    m("a global found null is set", "if w == 8 and z == null}", "if w == 8}", NOT_SINGLE),
    m("the constructor need not store its this", "        if not self._stores_this(f, g):", "        if False:", NOT_SINGLE),
    m("half of this stored is this", """            mnemonic(i) == "mov" and i.operands[0].size == 8 and i.operands[1].type""",
      """            mnemonic(i) == "mov" and i.operands[1].type""", NOT_SINGLE),
    m("one store of this among others is enough", "        return bool(sites) and all(", "        return bool(sites) and any(", NOT_SINGLE),
    m("two constructors' texts are one", "        if len(sites) != 1 or sites[0][1] is None:", "        if sites[0][1] is None:", NOT_SINGLE),
    m("a getter of another global is no matter", "            if null and g not in null:", "            if False:", SINGLE),
    m("a getter no gate says anything about is read", "            read += bool(null)", "            read += 1", SINGLE),
    m("a singleton without a constructor's text is not told", """            if cls not in refused and cls not in {r["class"] for r in rows}:""",
      """            if False:""", NOT_SINGLE),
    # the names in the SDK
    m("a property's name stands over the source's", """                have["proof"] != have["by"]["props"] and""", """                True and""", QUOTE, DR),
    m("the source's name replaces any accessor's", """have is not None and (have["types"] != {"uint8"} or (""",
      """have is not None and (have["types"] != {"uint8"} or False and (""", QUOTE, DR),
    m("a wider member is the byte quoted", """have is not None and (have["types"] != {"uint8"} or (""", """have is not None and ((""", QUOTE, DR),
    m("the quoted name joins the others", """        p["names"] = {name}\n        p["types"].add("uint8")""",
      """        p["names"].add(name)\n        p["types"].add("uint8")""", QUOTE, DR),
    m("two fields of a line have one name", """                       and any(_subject(n) == _subject(name) for n in p["names"]))
        if clash:""", """                       and any(_subject(n) == _subject(name) for n in p["names"]))
        if False:""", QUOTE, DR),
    m("the evidence does not say so", """    for member, fn in sorted(p["texts"]):""", """    for member, fn in ():""", QUOTE, DR),
    m("a text is no proof", "(?P<kind>lua|prop|text)", "(?P<kind>lua|prop)", PROOF, "sdkgen/facts.py"),
    m("the builds' texts are not compared", """ and ra.get("diagnostics_agree", True)""", "", AGREE, "sdkgen/catalog.py"),
    m("a class's base is not compared", """r["allocated"], r["base"] is not None,""", """r["allocated"], True,""", AGREE),
    m("a method's slot is not compared", """tuple((m["name"], m["slot"]) for m in r["methods"])""", """tuple(m["name"] for m in r["methods"])""", AGREE),
    m("a member's byte is not compared", """sorted((r["class"], r["offset"], r["member"], r["text"]) for r in d["members"])""",
      """sorted((r["class"], r["member"], r["text"]) for r in d["members"])""", AGREE),
    m("the getters are not compared", """r["getters"], r["getters_unread"]) for r in d["singletons"]""", """0) for r in d["singletons"]""", AGREE),
    m("a class one build sizes otherwise is declared", """            if len({(rows[b][n]["size"], len(rows[b][n]["slots"])) for b in rows}) == 1}""",
      """            if True}""", HEADER, EN),
    m("the bytes after the table overrun the size", "[0x{size - 8:X}]", "[0x{size:X}]", HEADER, EN),
    m("a singleton's pointer has no ID in the header", """r, [f"    static constexpr uint32 kGlobalId = ids::Global::{n};    // the address of its pointer"])""",
      """r, [])""", HEADER, EN),
    m("a class counts itself among its base's others", """shared[r["base"]["constructor"]] - 1""", """shared[r["base"]["constructor"]]""", HEADER, EN),
    m("a singleton's global has no ID", """("VTable", r["table"]), ("Global", r.get("global"))):""", """("VTable", r["table"])):""", IDS, AD),
    m("a text's class replaces a ClassDef class's IDs", """    out = named_ids((cat.get("arguments") or {}).get("diagnostics"))
    out.update(class_ids(cat["classes"]))""", """    out = class_ids(cat["classes"])
    out.update(named_ids((cat.get("arguments") or {}).get("diagnostics")))""", IDS, AD),
    m("a singleton's pointer may lie in code", "if pe.section_of(rva) is None or pe.is_exec(rva):", "if pe.section_of(rva) is None:", IDS, AD),
    m("a singleton's pointer may lie outside the image", "if pe.section_of(rva) is None or pe.is_exec(rva):", "if pe.is_exec(rva):", IDS, AD),
    m("the refused texts are not listed", """    return lines + [f"- {t}: {why}" for t, why in sorted(refused.items())]""", "    return lines", REPORT),
    # each exe
    m("the Steam exe's constructors are read as they come", "        if len(by_fn[f]) != 1:", "        if False:", "the_exes_texts and steam", needs="steam-1.21"),
    m("the GOG exe's destructors are not read", """({dtor["frees"]} if dtor else set())""", """set()""", "the_exes_texts and gog", needs="gog-1.21"),
]
