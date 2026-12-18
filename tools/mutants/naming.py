# SPDX-License-Identifier: MIT
"""Mutants for more member-naming rules (roadmap 3.6): accessors through a leaf method
(sdkgen/bindings.py's leaf_access, sdkgen/derive.py's accessor_members; tests/test_bindings.py,
tests/test_derive.py)."""

BI = "tests/test_bindings.py"
DE = "tests/test_derive.py"

MUTANTS = [
    ("naming: the binding reader records no leaf", "sdkgen/bindings.py",
     "        b.leaf = {c: got for c in set(b.calls) if (got := self.leaf_access(c)) is not None}",
     "        b.leaf = {}",
     [BI, "-k", "getter_through_a_leaf"], False, "steam-1.21"),
    ("naming: a call that is no leaf leaves a field an accessor's", "sdkgen/derive.py",
     '        if any(leaf.get(c, "")[2:] != next(iter(b["fields"])) for c in b["calls"]):', "        if False:",
     [DE, "-k", "through_a_leaf"], False, None),
    ("naming: an accessor makes no call at all", "sdkgen/derive.py",
     '        if b["vslots"] or b["paths"] or len(b["fields"]) != 1:',
     '        if b["vslots"] or b["calls"] or b["paths"] or len(b["fields"]) != 1:',
     [DE, "-k", "through_a_leaf"], False, None),
    ("naming: any compare is a flag's truth", "sdkgen/bindings.py",
     "                if not (ops[0].type == X86_OP_MEM and ops[0].size == 1 and (ops[1].type == X86_OP_IMM and",
     "                if not (ops[0].type == X86_OP_MEM and ops[0].size == 1 and (True or ops[1].type == X86_OP_IMM and",
     [BI, "-k", "leaf_method"], False, None),
    ("naming: a wider field's truth is a flag", "sdkgen/bindings.py",
     "                if not (ops[0].type == X86_OP_MEM and ops[0].size == 1 and (ops[1].type == X86_OP_IMM and",
     "                if not (ops[0].type == X86_OP_MEM and (ops[1].type == X86_OP_IMM and",
     [BI, "-k", "leaf_method"], False, None),
    ("naming: sete reads as setne", "sdkgen/bindings.py",
     '                elif m == "setne" and compared and _norm(insn.reg_name(ops[0].reg)) == "rax":',
     '                elif m in ("setne", "sete") and compared and _norm(insn.reg_name(ops[0].reg)) == "rax":',
     [BI, "-k", "leaf_method"], False, None),
    ("naming: another object's field is this one's", "sdkgen/bindings.py",
     '            if access is not None or len(mems) != 1 or len(ops) != 2 or not mem.base or mem.index \\\n'
     '                    or _norm(insn.reg_name(mem.base)) != "rcx":',
     '            if access is not None or len(mems) != 1 or len(ops) != 2 or not mem.base or mem.index:',
     [BI, "-k", "leaf_method"], False, None),
    ("naming: any register stored is the argument", "sdkgen/bindings.py",
     '                        or _norm(insn.reg_name(ops[1].reg)) not in ("rdx", "xmm1"):',
     "                        or False:",
     [BI, "-k", "leaf_method"], False, None),
    ("naming: a compare with no setne after it is a value", "sdkgen/bindings.py",
     "        return None if compared else access", "        return access",
     [BI, "-k", "leaf_method"], False, None),
    ("naming: a field read into any register is the result", "sdkgen/bindings.py",
     '                    and _norm(insn.reg_name(ops[0].reg)) in ("rax", "xmm0"):',
     "                    and True:",
     [BI, "-k", "leaf_method"], False, None),
    ("naming: a branch or another instruction is a leaf's", "sdkgen/bindings.py",
     "                else:\n                    return None\n                continue\n            mem = mems[0].mem",
     "                else:\n                    pass\n                continue\n            mem = mems[0].mem",
     [BI, "-k", "leaf_method"], False, None),
]
