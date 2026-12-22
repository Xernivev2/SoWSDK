# SPDX-License-Identifier: MIT
"""Mutants for the exe's imports (roadmap 3.11 step 6: sdkgen/imports.py, read by sdkgen/slotparams.py;
tests/test_imports.py, tests/test_slotparams.py)."""

IN = "tests/test_imports.py"
SP = "tests/test_slotparams.py"
MUTANTS = []


def m(name, old, new, expr, path="sdkgen/imports.py", test=IN, needs=None):
    MUTANTS.append((f"imports: {name}", path, old, new, [test, "-k", expr], False, needs))


m("the hint is part of the name", "pe.cstr(v + 2, 256)", "pe.cstr(v, 256)", "names_its_import")
m("any text is a name", ' and " " not in name else None', " else None", "names_its_import")
m("a call through any memory names a slot", "op.type != X86_OP_MEM or op.mem.base != X86_REG_RIP or op.mem.index",
  "op.type != X86_OP_MEM", "through_a_slot")
m("the slot is counted from the call's start", "return at + insn.size + op.mem.disp", "return at + op.mem.disp", "through_a_slot")
m("a float goes in an integer register", '(INT if k == "i" else FLOAT)[n]', "INT[n]", "documented_import_reads")
m("only the first four count", "len(kinds) > 4)", "False)", "documented_import_reads")
m("EnterCriticalSection takes two", '"EnterCriticalSection": "i"', '"EnterCriticalSection": "ii"', "call_sites_agree and steam",
  needs="steam-1.21")

SPF = "sdkgen/slotparams.py"
_W = "documented_parameters"
m("a call of one is a pointer's", "known = imports.documented(self.pe, insn, at) if t is None and slot is None else None", "known = None",
  _W, SPF, SP)
m("its parameters are read on some path alone", "for name in known.regs & entry_d:", "for name in known.regs & entry_m:", _W, SPF, SP)
m("nothing is surely read", "                b.definite(name, at, None, name in b.kept)\n            rec.possible |= known.regs",
  "                pass\n            rec.possible |= known.regs", _W, SPF, SP)
m("a register kept across a call is not said to be", "b.definite(name, at, None, name in b.kept)\n            rec.possible |= known.regs",
  "b.definite(name, at, None)\n            rec.possible |= known.regs", _W, SPF, SP)
m("nothing is possibly read", "rec.possible |= known.regs & entry_m", "pass", _W, SPF, SP)
m("a call passes the caller's own stack on", "if stack and known.stack:", "if known.stack:", _W, SPF, SP)
m("every tail jump passes the stack on", "if stack and known.stack:", "if stack:", _W, SPF, SP)
