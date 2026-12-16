# SPDX-License-Identifier: MIT
"""Mutation check: break each rule once in a throwaway copy; its tests must fail.

A test that passes on broken code guards nothing. Each mutant below disables
or inverts one rule; the listed tests must fail against it. A mutant ends in
one of four outcomes, read from pytest's exit code and its JUnit counts:

- killed: tests failed (exit code 1). The rule is guarded.
- SURVIVED: the tests ran and passed. Nothing guards the rule.
- not run: every selected test skipped. Accepted only for a mutant whose
  `needs` names the build its tests read, on a machine without that exe (CI).
  Anywhere else it fails: a skip must never read as a kill or a pass.
- ERROR: pytest did not run the tests (collection error, nothing selected),
  or the headers could not be regenerated. A broken run proves nothing.

A mutant that names `needs` but is killed without that exe fails as well: its
tests no longer need the exe, and the stale mark would hide a later skip.

    python tools/mutation_check.py

Run it after changing a rule. When a rule's code changes, update its anchor
here (the script refuses an anchor that does not match exactly once). The
anchors into this file itself span a line break, written \\n in MUTANTS, so
the text of MUTANTS cannot match them a second time.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from typing import Dict, Optional, Set, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sdkgen.builds import find_exe  # noqa: E402

STEAM = "steam-1.21"
RT = "tests/test_returns.py"

# (label, file, exact text, replacement, test arguments, regenerate headers first,
#  build whose exe the tests read or None)
MUTANTS = [
    ("ABI register rule (forget rcx at calls)", "sdkgen/vtables.py",
     'this.discard("rax")\n                    lea.pop("rax", None)',
     'for r in ("rax", "rcx", "rdx", "r8", "r9", "r10", "r11"):\n'
     '                        this.discard(r)\n'
     '                        lea.pop(r, None)',
     ["tests/test_vtables.py"], False, STEAM),
    ("virtual names shifted by one", "sdkgen/emit_cpp.py",
     'virtual void Unk_{i:03X}();{tail}', 'virtual void Unk_{i + 1:03X}();{tail}',
     ["tests/test_emit_compile.py", "-k", "slot"], True, None),
    ("unknown slots carry no marker", "sdkgen/emit_cpp.py",
     'f"    SOW_UNKNOWN_SLOT virtual void Unk_', 'f"    virtual void Unk_',
     ["tests/test_emit_compile.py", "-k", "unknown_slot"], True, None),
    # CCharacter's 0x61 / 0x62 (TutorialGameplayShow / Hide): the four fixed
    # probes of test_virtual_slot_lands_where_the_table_says never look there.
    ("two named slots swapped", "sdkgen/emit_cpp.py",
     "v = vnames.get(i)", "v = vnames.get({0x61: 0x62, 0x62: 0x61}.get(i, i))",
     ["tests/test_emit_compile.py", "-k", "every_named_slot"], True, None),
    ("self = first cast instead of last", "sdkgen/bindings.py",
     "at, t = max(casts)", "at, t = min(casts)",
     ["tests/test_bindings.py"], False, STEAM),
    ("accessor rule ignores argument/result counts", "sdkgen/derive.py",
     'if (b["lua_args"], b["lua_results"]) != want:', 'if False:',
     ["tests/test_derive.py"], False, None),
    ("proofs never checked", "sdkgen/facts.py",
     '    errs = []\n    for p in m.get("proof") or []:',
     '    errs = []\n    for p in []:',
     ["tests/test_facts.py"], False, None),
    ("a name may repeat along an inheritance line", "sdkgen/derive.py",
     "if any(name in used[x] for x in line):", "if False:",
     ["tests/test_derive.py"], False, None),
    ("returns not compared with the declared result count", "sdkgen/catalog.py",
     'if rets != {b["lua_results"]}:', "if False:",
     ["tests/test_bindings.py"], False, STEAM),
    ("skip check: a skip the list does not name passes", "tools/check_skips.py",
     'out.append(f"skipped, but not listed: {node}: {reason}")', "pass",
     ["tests/test_ci_tools.py", "-k", "skips"], False, None),
    ("skip check: a listed skip for another reason passes", "tools/check_skips.py",
     "elif build not in reason:", "elif False:",
     ["tests/test_ci_tools.py", "-k", "skips"], False, None),
    ("skip check: a listed test may skip with its exe here", "tools/check_skips.py",
     "elif build in available:", "elif False:",
     ["tests/test_ci_tools.py", "-k", "skips"], False, None),
    ("skip check: a listed test that runs without its exe passes", "tools/check_skips.py",
     "elif build is not None and build not in available:", "elif False:",
     ["tests/test_ci_tools.py", "-k", "skips"], False, None),
    ("skip check: a listed test that never ran passes", "tools/check_skips.py",
     "for node in sorted(set(listed) - set(outcomes)):", "for node in []:",
     ["tests/test_ci_tools.py", "-k", "skips"], False, None),
    ("mutation check: a pytest error counts as a kill", "tools/mutation_check.py",
     'if rc == 1:\n        return "killed"', 'if rc != 0:\n        return "killed"',
     ["tests/test_ci_tools.py", "-k", "mutation"], False, None),
    ("mutation check: an all-skipped run passes without a missing exe", "tools/mutation_check.py",
     'if outcome == "not run":\n        if missing:', 'if outcome == "not run":\n        if True:',
     ["tests/test_ci_tools.py", "-k", "mutation"], False, None),
    ("Lua helpers: float and int32 conversions swapped", "sdkgen/luahelpers.py",
     'if kind == "float":\n        return "float", "xmm0"', 'if kind == "float":\n        return "int32", "eax"',
     ["tests/test_luahelpers.py", "-k", "c_type"], False, None),
    ("Lua helpers: type names read without the +1 offset", "sdkgen/luahelpers.py",
     "i = r8[1] + off", "i = r8[1]",
     ["tests/test_luahelpers.py", "-k", "fetcher"], False, STEAM),
    ("Lua helpers: Steam and GOG paired by helper address", "sdkgen/luahelpers.py",
     'sb = [neutral(hb.get(t)) for t in kb[key]["lua_fetches"]]',
     'sb = [neutral(hb.get(t)) for t in ka[key]["lua_fetches"]]',
     ["tests/test_luahelpers.py", "-k", "compare"], False, None),
    ("Lua helpers: the stack-cookie check clobbers the return value", "sdkgen/luahelpers.py",
     "if self.cookie_check(fn):\n            return True", "if False:\n            return True",
     ["tests/test_luahelpers.py", "-k", "string_fetcher"], False, STEAM),
    ("Lua helpers: a store counted once per path, not once per instruction", "sdkgen/luahelpers.py",
     "w.calls, w.tops, w.tags, w.values = first(w.calls), first(w.tops), first(w.tags), first(w.values)",
     "pass",
     ["tests/test_luahelpers.py", "-k", "lua_remove"], False, STEAM),
    ("readers: a bnd-prefixed branch or return is not one", "sdkgen/vtables.py",
     'for p in ("bnd ", "notrack "):', "for p in ():",
     ["tests/test_bindings.py", "tests/test_vtables.py", "-k", "prefix"], False, STEAM),
    ("Lua helpers: a helper that fetches its own arguments is not a shared body", "sdkgen/luahelpers.py",
     "if fetches and not deltas and not w.tags:", "if False:",
     ["tests/test_luahelpers.py", "-k", "shared"], False, STEAM),
    ("stack effects: a conditional jump's target is not followed", "sdkgen/luastack.py",
     't = self._target(insn) if (m == "call" or m.startswith("j")) else None',
     't = self._target(insn) if m in ("call", "jmp") else None',
     ["tests/test_luastack.py", "-k", "raise_a"], False, None),
    ("stack effects: the API premise covers every call in an entry", "sdkgen/luastack.py",
     'if api_body and lreg == "rdx" and rcx is not None and rcx[0] == "frame":', "if api_body:",
     ["tests/test_luastack.py", "-k", "own_pushes"], False, None),
    ("stack effects: the API premise is dropped", "sdkgen/luastack.py",
     'if api_body and lreg == "rdx" and rcx is not None and rcx[0] == "frame":', "if False:",
     ["tests/test_luastack.py", "-k", "table_access"], False, None),
    ("stack effects: frame addresses are not tracked", "sdkgen/luastack.py",
     'val = ("frame", mbase[1] + mop.mem.disp)   # an address in a frame on the stack', "val = None",
     ["tests/test_luastack.py", "-k", "table_access"], False, None),
    ("stack effects: a thunk's target is not tested for an API entry", "sdkgen/luastack.py",
     "out = self.effect(t, lreg, depth - 1, api_body or self.is_api(t), own_guards)",
     "out = self.effect(t, lreg, depth - 1, api_body, own_guards)",
     ["tests/test_luastack.py", "-k", "thunk"], False, None),
    ("stack effects: a store to the top read as relative", "sdkgen/luastack.py",
     "return v[1], rsp                       # absolute: the offset the value was read at",
     "return (d + v[1] if d is not None else None), rsp",
     ["tests/test_luastack.py", "-k", "absolute"], False, None),
    ("stack effects: the handler control never reports a mismatch", "sdkgen/luastack.py",
     "if e != frozenset({want}):", "if False:",
     ["tests/test_luastack.py", "-k", "control"], False, None),
    ("stack effects: raises asked with the caller's remaining depth", "sdkgen/luastack.py",
     "if t is not None and self.raises(t):    # a property of t alone: always a full budget",
     "if t is not None and self.raises(t, depth - 1):",
     ["tests/test_luastack.py", "-k", "little_depth"], False, None),
    ("Lua helpers: a helper that never returns is not one that raises", "sdkgen/luahelpers.py",
     'if self.stack.raises(fn):\n            return {"kind": "raises"}',
     'if False:\n            return {"kind": "raises"}',
     ["tests/test_luahelpers.py", "-k", "argerror"], False, STEAM),
    ("Lua helpers: a fetch through calls is not recognized", "sdkgen/luahelpers.py",
     "if self.stack.effect(fn) == frozenset({-1}):", "if False:",
     ["tests/test_luahelpers.py", "-k", "struct_fetch"], False, STEAM),
    ("stack effects: guard constructors are not recognized", "sdkgen/luastack.py",
     "self._ctor[fn] = got_l and got_target", "self._ctor[fn] = False",
     ["tests/test_luastack.py", "-k", "guard"], False, None),
    ("stack effects: guard destructors are not recognized", "sdkgen/luastack.py",
     "self._dtor[fn] = status and top_write", "self._dtor[fn] = False",
     ["tests/test_luastack.py", "-k", "guard"], False, None),
    ("stack effects: a guard's destructor sets nothing", "sdkgen/luastack.py",
     "d = match[0] if match else None", "d = None",
     ["tests/test_luastack.py", "-k", "guard_sets"], False, None),
    ("stack effects: an unknown call under a guard loses the whole effect", "sdkgen/luastack.py",
     "                        if not guards:\n                            return None\n"
     "                        moves = frozenset({0})",
     "                        if True:\n                            return None\n"
     "                        moves = frozenset({0})",
     ["tests/test_luastack.py", "-k", "guard_sets"], False, None),
    ("stack effects: the control applies the handler's own guard", "sdkgen/luastack.py",
     'e = se.effect(int(b["handler"], 16), own_guards=False)',
     'e = se.effect(int(b["handler"], 16), own_guards=True)',
     ["tests/test_luastack.py", "-k", "own_guard"], False, None),
    ("stack effects: every indirect jmp may be a switch", "sdkgen/luastack.py",
     "if tail and t is None and not self._pointer_jump(insn, st):", "if tail and t is None:",
     ["tests/test_luastack.py", "-k", "pointer_jump"], False, None),
    ("stack effects: an indexed jmp is taken for a tail call", "sdkgen/luastack.py",
     'return o.mem.index == 0 and o.mem.base != 0 and _norm(insn.reg_name(o.mem.base)) != "rip"',
     "return o.mem.base != 0",
     ["tests/test_luastack.py", "-k", "pointer_jump"], False, None),
    ("stack effects: the stack-cookie check is followed", "sdkgen/luastack.py",
     "if t is not None and self.hr.cookie_check(t):\n            return frozenset({0})",
     "if False:\n            return frozenset({0})",
     ["tests/test_luastack.py", "-k", "cookie"], False, None),
    ("stack effects: the GC hook is followed", "sdkgen/luastack.py",
     "            return frozenset({0})                         # PREMISE: the GC hook",
     "            return None",
     ["tests/test_luastack.py", "-k", "gc_hook"], False, None),
    ("stack effects: the search stops short of saturating", "sdkgen/luastack.py",
     "DEPTH = 14                   # where the search saturates", "DEPTH = 6                    # where the search saturates",
     ["tests/test_luastack.py", "-k", "effects_measured"], False, STEAM),
    ("Lua helpers: a push through calls is not recognized", "sdkgen/luahelpers.py",
     "if self.stack.effect(fn) == frozenset({1}):", "if False:",
     ["tests/test_luahelpers.py", "-k", "pushes_through"], False, STEAM),
    # docs/lua-internals.md is held to the exe: a wrong address, offset or hash parameter fails
    ("internals doc: a function at a wrong address", "docs/lua-internals.md",
     "| `lua_gettable` | 0x40894C | 0x43547C |", "| `lua_gettable` | 0x40895C | 0x43547C |",
     ["tests/test_lua_internals.py", "-k", "function_table and steam"], False, STEAM),
    ("internals doc: a Lua state offset is wrong", "docs/lua-internals.md",
     "| +0x94 | C call depth |", "| +0x98 | C call depth |",
     ["tests/test_lua_internals.py", "-k", "lua_state and steam"], False, STEAM),
    ("internals doc: the string hash's length cap is wrong", "docs/lua-internals.md",
     "only the first 31 bytes are hashed", "only the first 32 bytes are hashed",
     ["tests/test_lua_internals.py", "-k", "test_string_hash and steam"], False, STEAM),
    # what a fetch through calls accepts and a push through calls pushes (sdkgen/luaforms.py)
    ("Lua forms: a predicate may return any value", "sdkgen/luaforms.py",
     "            if v not in (0, 1):", "            if v is None:",
     ["tests/test_luaforms.py", "-k", "returning_the_tag"], False, None),
    ("Lua forms: a type gate does not narrow", "sdkgen/luaforms.py",
     "yes, no = cons & pending, cons - pending", "yes, no = cons, cons",
     ["tests/test_luaforms.py", "-k", "gate_keeps"], False, None),
    ("Lua forms: a path through a raiser is kept", "sdkgen/luaforms.py",
     "                if t is not None and se.raises(t):", "                if False:",
     ["tests/test_luaforms.py", "-k", "gate_keeps"], False, None),
    ("Lua forms: a gate in a callee is not followed", "sdkgen/luaforms.py",
     "sub = accepts(hr, t, on, depth - 1, active) if depth > 0 else None", "sub = None",
     ["tests/test_luaforms.py", "-k", "struct_fetch_accepts"], False, STEAM),
    ("Lua forms: a store to address 0 is no fault", "sdkgen/luaforms.py",
     "    return (len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].mem.base == 0",
     "    return False and (len(ops) == 2 and ops[0].type == X86_OP_MEM and ops[0].mem.base == 0",
     ["tests/test_luaforms.py", "-k", "push_forms"], False, STEAM),
    ("Lua helpers: a slot built on the stack is not seen", "sdkgen/luahelpers.py",
     "                st[key] = v[1]", "                st.pop(key, None)",
     ["tests/test_luaforms.py", "-k", "slot_built_on_the_stack"], False, None),
    ("Lua forms: the object push is not recognized", "sdkgen/luaforms.py",
     "    getter = next((t for _s, t, _tl, a in calls", "    return None\n    getter = next((t for _s, t, _tl, a in calls",
     ["tests/test_luaforms.py", "-k", "push_forms"], False, STEAM),
    ("Lua forms: the record push is not recognized", "sdkgen/luaforms.py",
     "    (_s0, b, _t0, a0), (_s1, p, _t1, a1) = calls", "    return None",
     ["tests/test_luaforms.py", "-k", "push_forms"], False, STEAM),
    ("Lua forms: the list push is not recognized", "sdkgen/luaforms.py",
     "    _s, g, _tail, a = calls[0]", "    return None",
     ["tests/test_luaforms.py", "-k", "push_forms"], False, STEAM),
    ("Lua forms: the format push is not recognized", "sdkgen/luaforms.py",
     "    fa = inner[0][3]", "    return None",
     ["tests/test_luaforms.py", "-k", "push_forms"], False, STEAM),
    ("build comparison: a helper's newer fields are not compared", "sdkgen/luahelpers.py",
     "    return tuple(sorted((k, _frozen(v)) for k, v in entry.items() if k not in BUILD_SPECIFIC))",
     "    return (entry[\"kind\"], entry.get(\"tag\"), entry.get(\"lua_type\"), entry.get(\"c_type\"),\n"
     "            entry.get(\"register\"), entry.get(\"class\"), tuple(entry.get(\"slots\") or ()))",
     ["tests/test_luaforms.py", "-k", "comparison"], False, None),
    ("emulator: an unsigned compare sets no carry", "sdkgen/emulate.py",
     "                c = a < b", "                c = False",
     ["tests/test_luaforms.py", "-k", "predicate_is_run"], False, None),
    ('argument flow: the first pop takes the bottom argument', 'sdkgen/argflow.py',
     'x = stk[-1]\n                    st["_stk"] = stk[:-1]',
     'x = stk[0]\n                    st["_stk"] = stk[1:]',
     ['tests/test_argflow.py', "-k", 'floats_go_by_position'], False, STEAM),
    ('argument flow: xmm0 is dropped at every call', 'sdkgen/argflow.py',
     'writes_xmm0 = t is None or not self.keeps_xmm0(t)',
     'writes_xmm0 = True',
     ['tests/test_argflow.py', "-k", 'xmm0_survives'], False, STEAM),
    ('argument flow: a register counts as read when its position twin is', 'sdkgen/argflow.py',
     'if any(n in g for g in known):',
     'if any(n in g or {"rcx": "xmm0", "xmm0": "rcx", "rdx": "xmm1", "xmm1": "rdx", "r8": "xmm2", "xmm2": "r8", "r9": "xmm3", "xmm3": "r9"}.get(n) in g for g in known):',
     ['tests/test_argflow.py', "-k", 'registers_are_read_by_name'], False, STEAM),
    ('argument flow: a frame area passed by address carries nothing', 'sdkgen/argflow.py',
     'elif v and v[0] == "addr":\n',
     'elif False:\n',
     ['tests/test_argflow.py', "-k", 'passed_by_reference'], False, STEAM),
    ('argument flow: the table-access premise is not applied', 'sdkgen/argflow.py',
     'elif eff is None and lr == "rdx" and st.get("rcx") and st["rcx"][0] == "addr":',
     'elif False:',
     ['tests/test_argflow.py', "-k", 'premise_sites'], False, STEAM),
    ('argument flow: a path goes on after a call that does not return', 'sdkgen/argflow.py',
     'if t is not None and self.ends(t):\n                        break',
     'if False:\n                        break',
     ['tests/test_argflow.py', "-k", 'type_check_flag'], False, STEAM),
    ('stack effects: a store to the null page does not end a path', 'sdkgen/luastack.py',
     ' or null_store(insn)',
     '',
     ['tests/test_argflow.py', "-k", 'null_page'], False, None),
    ('block reader: blocks cut at 200 instructions', 'sdkgen/vtables.py',
     'BLOCK_CAP = 4096',
     'BLOCK_CAP = 200',
     ['tests/test_argflow.py', "-k", 'longest_block'], False, STEAM),
    ('argument flow: no branch chooses an argument', 'sdkgen/argflow.py',
     '        if len(tested) != 1 and (tested or len(results) != 1):\n            return False',
     '        if tested or len(results) != 1:\n            return False',
     ['tests/test_argflow.py', "-k", 'branch_chooses'], False, None),
    ('argument flow: a zero test of a chosen value learns nothing', 'sdkgen/argflow.py',
     '                        if phi and m in ("je", "jne"):',
     '                        if False:',
     ['tests/test_argflow.py', "-k", 'type_check_flag'], False, STEAM),
    ('argument flow: a search never finds its key', 'sdkgen/argflow.py',
     '                            s2["_found"] = key',
     '                            pass',
     ['tests/test_argflow.py', "-k", 'search_hands_on'], False, STEAM),
    ('argument flow: arithmetic loses the argument', 'sdkgen/argflow.py',
     '        if len(ops) != 2 or ops[0].type != X86_OP_REG or m not in KEEP_OPS:\n            return False',
     '        if True:\n            return False',
     ['tests/test_argflow.py', "-k", 'arithmetic_keeps'], False, STEAM),
    ('argument flow: a setcc after a test carries nothing', 'sdkgen/argflow.py',
     '        if m.startswith("set") and len(ops) == 1 and ops[0].type == X86_OP_REG:',
     '        if False:',
     ['tests/test_argflow.py', "-k", 'set_after_a_test'], False, STEAM),
    ("argument flow: an argument's object names no table owner", 'sdkgen/argvalues.py',
     '        if is_arg(v):\n            return ("arg", v[1])',
     '        if False:\n            return ("arg", v[1])',
     ['tests/test_argflow.py', "-k", 'inlined_fetch'], False, STEAM),
    ("argument flow: only a direct call's result carries its argument", 'sdkgen/argflow.py',
     '            if result is None and len(derived) == 1 and target is not None \\',
     '            if result is None and len(derived) == 1 and t is not None \\',
     ['tests/test_argflow.py', "-k", 'inlined_fetch'], False, STEAM),
    ('argument flow: paths that fall into a jump target never meet the others', 'sdkgen/argflow.py',
     '                if a != start and a in joins:',
     '                if False:',
     ['tests/test_argflow.py', "-k", 'what_a_branch_chose'], False, STEAM),
    ('argument flow: a store into a new Lua slot is no result', 'sdkgen/argflow.py',
     '        elif bv and bv[0] == "topv" and bv[1] + ops[0].mem.disp >= 0:',
     '        elif False:',
     ['tests/test_argflow.py', "-k", 'what_a_branch_chose'], False, STEAM),
    ('argument flow: a tag read tests nothing', 'sdkgen/argflow.py',
     '                        st[d] = ("tagof", k)                 # its tag: a test of it tests the argument',
     '                        st.pop(d, None)',
     ['tests/test_argflow.py', "-k", 'type_check_flag or every_argument_is_accounted_for'], False, STEAM),
    ("argument flow: a field of an argument's object is not followed", 'sdkgen/argflow.py',
     '                        st[d] = ("af", bv[1], src.mem.disp)  # a field of the argument\'s object',
     '                        st.pop(d, None)',
     ['tests/test_argflow.py', "-k", 'type_check_flag'], False, STEAM),
    ('argument flow: a compare is recorded as a store', 'sdkgen/argflow.py',
     'if not (m in MOVES and len(ops) == 2',
     'if not (len(ops) == 2',
     ['tests/test_argflow.py', "-k", 'compare_is_no_store'], False, STEAM),
    ("argument flow: a condition's sides swapped", 'sdkgen/argcallees.py',
     '"taken": sorted(taken - other), "not_taken": sorted(other - taken)',
     '"taken": sorted(other - taken), "not_taken": sorted(taken - other)',
     ['tests/test_argflow.py', "-k", 'condition_selects'], False, STEAM),
    ("argument flow: a call through self's table given the Lua state is not read", 'sdkgen/argflow.py',
     '            got = self.moved(stk, self.table_effect(b, insn, st, lr, depth))',
     '            got = None',
     ['tests/test_argflow.py', "-k", 'a_call_given_the_lua_state'], False, None),
    ('argument flow: a callee luastack cannot measure is not walked', 'sdkgen/argflow.py',
     '                got = self.descend(b, t, st, stk, depth)',
     '                got = None',
     ['tests/test_argflow.py', "-k", 'every_argument_is_accounted_for'], False, STEAM),
    ("argument flow: a return's stack is not measured", 'sdkgen/argflow.py',
     '        moved = None if None in finals else sorted({len(f) - nargs for f in finals})',
     '        moved = None',
     ['tests/test_argflow.py', "-k", 'deliberate_crash'], False, STEAM),
    ("argument flow: a global's path stops after four loads", 'sdkgen/argflow.py',
     'MAX_PATH = 6',
     'MAX_PATH = 4',
     ['tests/test_argflow.py', "-k", 'array_of_objects'], False, STEAM),
    ('argument flow: no call runs again', 'sdkgen/argflow.py',
     'self.fg.in_loop(a))',
     'False)',
     ['tests/test_argflow.py', "-k", 'array_of_objects'], False, STEAM),
    ("argument flow: a resolved global's slot is not read", 'sdkgen/argflow.py',
     '            elif target and target[0] == "table" and target[3] is not None:',
     '            elif False:',
     ['tests/test_argflow.py', "-k", 'singleton'], False, STEAM),
    ('globals: an object a constructor builds is not recognized', 'sdkgen/globalobj.py',
     '            elif v and v[0] == "ret" and v[2] and v[2][0] == "ret":',
     '            elif False:',
     ['tests/test_argflow.py', "-k", 'singleton'], False, STEAM),
    ('globals: cold code with no .pdata row is not confirmed', 'sdkgen/globalobj.py',
     '        sources = self._jump_sources(disp_at - JUMP_WINDOW, disp_at)',
     '        sources = []',
     ['tests/test_argflow.py', "-k", 'singleton'], False, STEAM),
    ('globals: a store reached by two paths takes the last', 'sdkgen/globalobj.py',
     'out[a] = st if a not in out else {k: v for k, v in out[a].items() if st.get(k) == v}',
     'out[a] = st',
     ['tests/test_argflow.py', "-k", 'store_stores'], False, None),
    ('control flow: a jump into a part of the same function is a tail call', 'sdkgen/flowgraph.py',
     'return t not in self.entries or (primary is not None and self.primary(t) == primary)',
     'return t not in self.entries',
     ['tests/test_argflow.py', "-k", 'successors_follow'], False, None),
    ('control flow: a block cut for length ends its path', 'sdkgen/flowgraph.py',
     'return [nxt]                                  # a block cut for length',
     'return []',
     ['tests/test_argflow.py', "-k", 'cut_for_length'], False, None),
    ('arguments: calls over the bound are not reported', 'sdkgen/arguments.py',
     'if len({p["arg"] for p in f["params"]} - {r["self_arg"]}) > limit:',
     'if False:',
     ['tests/test_argflow.py', "-k", 'the_controls'], False, None),
    ("arguments: a return's stack is not compared", 'sdkgen/arguments.py',
     'if r["moved"] != [r["lua_results"] - r["lua_args"]]:',
     'if False:',
     ['tests/test_argflow.py', "-k", 'the_controls'], False, None),
    ('bindings: argument counts read only from r8 and r9', 'sdkgen/bindings.py',
     'if y.type == X86_OP_IMM:\n                        imm[dst] = y.imm',
     'if y.type == X86_OP_IMM and dst in ("r8", "r9"):\n                        imm[dst] = y.imm',
     ['tests/test_bindings.py', "-k", 'counts_reach_r8d'], False, STEAM),
    ('argument flow: lua_remove takes the top whatever its index', 'sdkgen/argflow.py',
     'x = lst.pop(i - 1 if i > 0 else i)',
     'x = lst.pop()',
     ['tests/test_argflow.py', "-k", 'singleton'], False, STEAM),
    ('argument flow: a jump on exact flags takes both branches', 'sdkgen/argflow.py',
     '                    taken = self.decide(m, st)',
     '                    taken = None',
     ['tests/test_argflow.py', "-k", 'type_check_flag or premise_sites'], False, STEAM),
    ('argument flow: values measured from the top stay when it moves', 'sdkgen/argflow.py',
     '            self.rebase(st, delta)',
     '            pass',
     ['tests/test_argflow.py', "-k", 'premise_sites'], False, STEAM),
    ('argument flow: an inlined lua_remove is not seen', 'sdkgen/argflow.py',
     'st["_rm"] = int(d // 0x10) + 1',
     'pass',
     ['tests/test_argflow.py', "-k", 'every_argument_is_accounted_for'], False, STEAM),
    ('argument flow: a call through an import given the Lua state moves the stack', 'sdkgen/argcallees.py',
     'if on and c is None and self.import_call(site):\n                continue',
     'if False:\n                continue',
     ['tests/test_argflow.py', "-k", 'a_call_given_the_lua_state'], False, None),
    ('globals: a reference no decoding confirms is ignored', 'sdkgen/globalobj.py',
     '        if unconfirmed:',
     '        if False:',
     ['tests/test_argflow.py', "-k", 'cannot_be_said'], False, None),
    ('globals: a lea of the global counts as a load', 'sdkgen/globalobj.py',
     '            if m == "lea":',
     '            if False:',
     ['tests/test_argflow.py', "-k", 'cannot_be_said'], False, None),
    ('globals: its address stored as data is ignored', 'sdkgen/globalobj.py',
     '        if self.pe.data.find(struct.pack("<Q", self.base + g)) >= 0:',
     '        if False:',
     ['tests/test_argflow.py', "-k", 'cannot_be_said'], False, None),
    ('globals: any store says what it stores', 'sdkgen/globalobj.py',
     '            if m != "mov" or ops[0].size != 8 or ops[1].type not in (X86_OP_REG, X86_OP_IMM):',
     '            if False:',
     ['tests/test_argflow.py', "-k", 'cannot_be_said'], False, None),
    ('globals: no constructor is enough', 'sdkgen/globalobj.py',
     '        if len(ctors) != 1:',
     '        if len(ctors) > 1:',
     ['tests/test_argflow.py', "-k", 'cannot_be_said'], False, None),
    ('globals: a constructor that stores no table is enough', 'sdkgen/globalobj.py',
     '        if vt is None or sec is None or sec.executable:',
     '        if False:',
     ['tests/test_argflow.py', "-k", 'cannot_be_said'], False, None),
    ('globals: a store of an unnamed value is passed over', 'sdkgen/globalobj.py',
     'stores a value the walk cannot name"\n                return out',
     'stores a value the walk cannot name"\n                continue',
     ['tests/test_argflow.py', "-k", 'cannot_be_said'], False, None),
    ('globals: the int3 padding before a function is not used', 'sdkgen/globalobj.py',
     '        start = self._after_padding(disp_at)',
     '        start = None',
     ['tests/test_argflow.py', "-k", 'cannot_be_said'], False, None),
    # roadmap 1.4: return flow (tests/test_returns.py)
    ("return flow: a call's result is never read narrower", "sdkgen/argvalues.py",
     '    return ("ret", v[1], v[2], v[3], min(v[4], size))', '    return v',
     [RT, "-k", "widths_and_conversions"], False, None),
    ("return flow: movzx / movsx widen without a record", "sdkgen/argvalues.py",
     'ext = {"movzx": "zext", "movsx": "sext", "movsxd": "sext"}.get(m) if src_size < dst_size else None',
     'ext = None',
     [RT, "-k", "through_registers or member_read"], False, None),
    ("return flow: a call leaves nothing in rax", "sdkgen/argflow.py",
     '            st["rax"] = ("ret", returned, "rax", (), 8)\n', '            pass\n',
     [RT, "-k", "get_health"], False, STEAM),
    ("return flow: a call leaves nothing in xmm0", "sdkgen/argflow.py",
     '                st["xmm0"] = ("ret", returned, "xmm0", (), 16)', '                pass',
     [RT, "-k", "constants_tags"], False, STEAM),
    ("return flow: a register move reads the whole result", "sdkgen/argflow.py",
     'st[d] = widened(v, m, src.size, dst.size)   # mov cl, al reads one byte of it', 'st[d] = v',
     [RT, "-k", "through_registers"], False, None),
    ("return flow: a result stored in the frame is forgotten", "sdkgen/argflow.py",
     '                elif is_ret(v):\n                    st[k] = narrow(v, dst.size)',
     '                elif False:\n                    st[k] = narrow(v, dst.size)',
     [RT, "-k", "through_registers"], False, None),
    ("return flow: a result read back from the frame is forgotten", "sdkgen/argflow.py",
     'st[d] = widened(v, m, src.size, dst.size)   # movzx ecx, byte [rsp + 0x20] reads one', 'st.pop(d, None)',
     [RT, "-k", "through_registers"], False, None),
    ("return flow: a conversion of a result is not recorded", "sdkgen/argflow.py",
     '                    elif is_ret(v):\n                        st[d] = converted(narrow(v, reads), CONV[m])',
     '                    elif is_ret(v):\n                        st[d] = v',
     [RT, "-k", "converted_tested_and_masked"], False, None),
    ("return flow: a constant converted is lost", "sdkgen/argflow.py",
     'st[d] = v                               # 0 converted is 0.0: the constant stays', 'st.pop(d, None)',
     [RT, "-k", "constants_and_computed"], False, None),
    ("return flow: setcc after a test of a result is not a bool of it", "sdkgen/argflow.py",
     '                v, w = st["_cret"]\n                st[d] = converted(narrow(v, w), m)',
     '                v, w = st["_cret"]\n                st.pop(d, None)',
     [RT, "-k", "converted_tested_and_masked"], False, None),
    ("return flow: a test of a result is not followed", "sdkgen/argflow.py",
     'st["_cret"] = (rets[0][0], min(sz for _r, sz in rets))', 'pass',
     [RT, "-k", "converted_tested_and_masked"], False, None),
    ("return flow: the null select loses the object", "sdkgen/argflow.py",
     '        elif is_ret(x):\n            st[d] = converted(x, "or null")',
     '        elif False:\n            st[d] = converted(x, "or null")',
     [RT, "-k", "converted_tested_and_masked"], False, None),
    ("return flow: arithmetic on a result is not recorded", "sdkgen/argflow.py",
     '        if is_ret(v):\n            st[d] = converted(narrow(v, ops[0].size), what)\n            return True',
     '        if is_ret(v):\n            return False',
     [RT, "-k", "converted_tested_and_masked"], False, None),
    ("return flow: a member read is no value", "sdkgen/argflow.py",
     '                if field is not None:\n                    # read into',
     '                if False:\n                    # read into',
     [RT, "-k", "member_read"], False, None),
    ("return flow: a member's width in memory is not recorded", "sdkgen/argflow.py",
     'res.ret_uses[(field, st[d][2])].add(("read", src.size, ()))', 'pass',
     [RT, "-k", "strings_lists_and_members"], False, STEAM),
    ("return flow: a value computed from results is forgotten", "sdkgen/argflow.py",
     '                st[name] = ("computed", sources)', '                st.pop(name, None)',
     [RT, "-k", "constants_and_computed"], False, None),
    ("return flow: a zeroing idiom is no constant", "sdkgen/argflow.py",
     'st[d] = ("imm", 0)                  # xor eax, eax; xorps xmm0, xmm0: zero', 'st.pop(d, None)',
     [RT, "-k", "constants_and_computed"], False, None),
    ("return flow: how a result is used is not recorded", "sdkgen/argflow.py",
     'res.ret_uses[(v[1], v[2])].add((how, narrow(v, reg_size(insn.reg_name(x)))[4], v[3]))', 'pass',
     [RT, "-k", "tested_result"], False, STEAM),
    ("return flow: a result handed to a call is not recorded", "sdkgen/argflow.py",
     'res.ret_uses[(v[1], v[2])].add((("passed", target, i % 4 + 1), v[4], v[3]))', 'pass',
     [RT, "-k", "slot_returns"], False, STEAM),
    ("return flow: paths holding other results are not walked", "sdkgen/argflow.py",
     'if held in walked[key] or len(walked[key]) >= MAX_ARRIVALS:', 'if True:',
     [RT, "-k", "get_health or constants_tags"], False, STEAM),
    ("return flow: a constant a test of a result chose is not joined", "sdkgen/argflow.py",
     'if len(tested) != 1 and (tested or len(results) != 1):', 'if len(tested) != 1:',
     [RT, "-k", "test_of_a_call_chose"], False, None),
    ("return flow: an inline push records no tag or value", "sdkgen/argflow.py",
     'self.pushed(dict({"by": "inline"}, **(slot or {})) if j == k - 1',
     'self.pushed(dict({"by": "inline"}) if j == k - 1',
     [RT, "-k", "inlined_push"], False, None),
    ("return flow: a tag stored from a register is not read", "sdkgen/argflow.py",
     'c = v[1] if v and v[0] == "imm" else None', 'c = None',
     [RT, "-k", "inlined_push"], False, None),
    ("return flow: and dword [top], 0 is no nil", "sdkgen/argflow.py",
     'if bv[1] + ops[0].mem.disp == 0 and src.type == X86_OP_IMM and src.imm == 0 and ops[0].size == 4:',
     'if False:',
     [RT, "-k", "inlined_push"], False, None),
    ("return flow: an inline push's value is not read", "sdkgen/argflow.py",
     'slot["value"] = narrow(v, ops[0].size) if is_ret(v) else v', 'slot["value"] = None',
     [RT, "-k", "inlined_push"], False, None),
    ("return flow: a push helper's value register is not read", "sdkgen/argflow.py",
     '"value": narrow(v, h.get("register_width") or reg_size(reg)) if is_ret(v) else v,', '"value": None,',
     [RT, "-k", "slot_returns"], False, STEAM),
    ("return flow: an object push names no class", "sdkgen/argflow.py",
     'out["class"] = self.r.pe.cstr(name[1], 64)', 'pass',
     [RT, "-k", "cast_pushes"], False, STEAM),
    ("return flow: a body's pushes are not read inside it", "sdkgen/argflow.py",
     'inside = self.pushes_inside(b, t, st, stk, depth, eff[0]) if kd != "push" or not (',
     'inside = None if kd != "push" or not (',
     [RT, "-k", "singletons"], False, STEAM),
    ("return flow: a push helper with a known tag is read inside", "sdkgen/argflow.py",
     'h.get("register") or h.get("tag") is not None or h.get("tags")) else None',
     'h.get("register")) else None',
     [RT, "-k", "strings_lists_and_members"], False, STEAM),
    ("return flow: a table read is no push", "sdkgen/argflow.py",
     'st["_stk"] = stk[:-1] + (self.pushed({"by": "table read", "key": self.records(stk[-1])}),)', 'pass',
     [RT, "-k", "cast_pushes"], False, STEAM),
    ("return flow: paths that push differently lose the slot", "sdkgen/argflow.py",
     'out.append(self.pushed({"by": "paths", "alternatives": alts}))', 'return None',
     [RT, "-k", "push_differently"], False, None),
    ("return flow: a stack shorter than the results still gives them", "sdkgen/argflow.py",
     'if len(f) < count:', 'if False:',
     [RT, "-k", "push_differently"], False, None),
    ("helpers: a thunk is not followed", "sdkgen/argcallees.py",
     'j = self.se.thunk(t)', 'j = None',
     [RT, "-k", "thunk_and_a_wrapper"], False, None),
    ("helpers: a wrapper's register moves are not mapped", "sdkgen/argcallees.py",
     "into = {moves.get(r, r): r for r in INT}", "into = {r: r for r in INT}",
     [RT, "-k", "thunk_and_a_wrapper"], False, None),
    ("clobbers: a call keeps every register", "sdkgen/argflow.py",
     'for reg in VOLATILE if t is None else self.clobbers(t):', 'for reg in ():',
     [RT, "-k", "a_register_a_call_changes"], False, STEAM),
    ("clobbers: a callee's own writes are not seen", "sdkgen/argcallees.py",
     'written = written | {x for x in (_norm(insn.reg_name(r)) for r in wr) if x in VOLATILE}', 'pass',
     [RT, "-k", "what_a_call_may_change"], False, None),
    ("clobbers: what cannot be read changes every register", "sdkgen/argcallees.py",
     'self.clobbers(t, depth - 1) if depth > 0 else frozenset())',
     'self.clobbers(t, depth - 1) if depth > 0 else VOLATILE)',
     [RT, "-k", "what_a_call_may_change"], False, None),
    ("clobbers: a pushed register is not restored", "sdkgen/argcallees.py",
     'got = frozenset(out - saved)', 'got = frozenset(out)',
     [RT, "-k", "what_a_call_may_change"], False, None),
    ("clobbers: a call through a pointer changes nothing", "sdkgen/argcallees.py",
     'written = written | (VOLATILE if t is None else', 'written = written | (frozenset() if t is None else',
     [RT, "-k", "what_a_call_may_change"], False, None),
    ("clobbers: a path through a call that raises counts", "sdkgen/argcallees.py",
     'break                           # the call does not return: nor does this path', 'pass',
     [RT, "-k", "what_a_call_may_change"], False, None),
    ("c types: a transform before the conversion still proves", "sdkgen/returns.py",
     '        if c not in KEEPING:\n            return False', '        if False:\n            return False',
     [RT, "-k", "c_types or each_use"], False, None),
    ("c types: every use proves, transformed or not", "sdkgen/returns.py",
     'proving = [x for x in evidence if proves(tuple(x[2]))]', 'proving = list(evidence)',
     [RT, "-k", "c_types"], False, None),
    ("c types: a conversion from 4 bytes proves no int32", "sdkgen/returns.py",
     'return f"int{width * 8}"', 'return None',
     [RT, "-k", "c_types"], False, None),
    ("c types: a narrow integer has no sign", "sdkgen/returns.py",
     'return ("uint" if ext == {"zext"} else "int") + str(width * 8)', 'return None',
     [RT, "-k", "c_types"], False, None),
    ("c types: a byte pushed as a number is a bool", "sdkgen/returns.py",
     '    if "i2f" in conv:\n        if width in (4, 8):', '    if "i2f" in conv and width != 1:\n        if width in (4, 8):',
     [RT, "-k", "c_types"], False, None),
    ("c types: a boolean push proves no bool", "sdkgen/returns.py",
     'if width == 1 and (tested or any(p.get("lua_type") == "boolean" for p in pushes)):',
     'if width == 1 and tested:',
     [RT, "-k", "c_types"], False, None),
    ("c types: xmm0 four bytes wide is no float", "sdkgen/returns.py",
     'if {"f2d", "f2i"} & conv or width == 4:', 'if {"f2d", "f2i"} & conv:',
     [RT, "-k", "c_types"], False, None),
    ("c types: xmm eight bytes wide is no double", "sdkgen/returns.py",
     'if {"d2f", "d2i"} & conv or width == 8:', 'if {"d2f", "d2i"} & conv:',
     [RT, "-k", "c_types"], False, None),
    ("c types: an object push proves nothing", "sdkgen/returns.py",
     'return next(p.get("c_type") for p in pushes if p.get("form") == "object")', 'return None',
     [RT, "-k", "c_types"], False, None),
    ("c types: a record or list push proves nothing", "sdkgen/returns.py",
     'if forms & {"record", "list"}:', 'if False:',
     [RT, "-k", "c_types"], False, None),
    ("c types: a string push proves nothing", "sdkgen/returns.py",
     'if "format" in forms or any(p.get("lua_type") == "string" for p in pushes):', 'if False:',
     [RT, "-k", "c_types"], False, None),
    ("c types: a member's width is its narrowest use", "sdkgen/returns.py",
     'width = read if read is not None else min(widths) if widths else None',
     'width = min(widths) if widths else None',
     [RT, "-k", "each_use or gathered"], False, None),
    ("returns: a member's width in memory is dropped", "sdkgen/returns.py",
     '                e["read"].add(width)\n            else:', '                pass\n            else:',
     [RT, "-k", "gathered"], False, None),
    ("returns: a result that carries an argument is not the call's", "sdkgen/returns.py",
     'v = ("ret", v[5][-1], "rax", v[3], v[4])', 'pass',
     [RT, "-k", "gathered"], False, None),
    ("returns: a push's tag names no Lua type", "sdkgen/returns.py",
     '"lua_type": rec.get("lua_type") or (names.get(tag) if tag is not None else None),',
     '"lua_type": rec.get("lua_type"),',
     [RT, "-k", "gathered"], False, None),
    ("results control: a result read from a table counts as typed", "sdkgen/returns.py",
     'if pushes and all(p.get("lua_type") or p.get("by") == "argument" for p in pushes):', 'if pushes:',
     [RT, "-k", "results_control"], False, None),
    ("returns: the builds' results are not compared", "sdkgen/returns.py",
     '    return (row.get("results") is None, tuple(res), tuple(sorted(rets, key=repr)))', '    return ()',
     [RT, "-k", "compare_results"], False, None),
    ("returns: a helper's address must agree between builds", "sdkgen/returns.py",
     'by = "helper" if isinstance(by, str) and by.startswith("0x") else by', 'pass',
     [RT, "-k", "compare_results"], False, None),
    ("return flow: a width narrows after a conversion", "sdkgen/argvalues.py",
     'if not size or any(c in CONV.values() or c.startswith("set") for c in v[3]):', 'if not size:',
     [RT, "-k", "widths_and_conversions"], False, None),
    ("return flow: a use after setcc records the bool's width", "sdkgen/argflow.py",
     'res.ret_uses[(v[1], v[2])].add((how, narrow(v, reg_size(insn.reg_name(x)))[4], v[3]))',
     'res.ret_uses[(v[1], v[2])].add((how, min(v[4], reg_size(insn.reg_name(x))), v[3]))',
     [RT, "-k", "keeps_the_results_width"], False, None),
    ("return flow: setcc on decided flags is not a constant", "sdkgen/argflow.py",
     'if taken is not None and prev and prev[0] == "imm" and not prev[1] & ~0xFF:', 'if False:',
     [RT, "-k", "constants_and_computed"], False, None),
    ("return flow: setcc's constant ignores the register's upper bytes", "sdkgen/argflow.py",
     'if taken is not None and prev and prev[0] == "imm" and not prev[1] & ~0xFF:', 'if taken is not None:',
     [RT, "-k", "constants_and_computed"], False, None),
    ("return flow: a computed value is lost in a conversion", "sdkgen/argflow.py",
     'elif v and v[0] in ("imm", "computed"):', 'elif v and v[0] == "imm":',
     [RT, "-k", "constants_and_computed"], False, None),
    ("return flow: a float beside a derived result is dropped", "sdkgen/argflow.py",
     'if writes_xmm0 and (result is None or (t is not None and result[0] != "xmm0")):',
     'if writes_xmm0 and result is None:',
     [RT, "-k", "float_function"], False, STEAM),
    ("return flow: a member compared with zero is no value", "sdkgen/argflow.py",
     'if not rets and m == "cmp" and len(ops) == 2 and ops[0].type == X86_OP_MEM and',
     'if False and m == "cmp" and len(ops) == 2 and ops[0].type == X86_OP_MEM and',
     [RT, "-k", "member_read"], False, None),
    ("return flow: and dword [top + 8], 0 stores no value", "sdkgen/argflow.py",
     'elif src.type == X86_OP_IMM and src.imm == 0:  # and dword [top + 8], 0: the value is 0', 'elif False:',
     [RT, "-k", "inlined_push"], False, None),
    ("return flow: a conversion reads the whole result", "sdkgen/argflow.py",
     'st[d] = converted(narrow(v, reads), CONV[m])', 'st[d] = converted(v, CONV[m])',
     [RT, "-k", "converted_tested_and_masked"], False, None),
    ("return flow: a computed integer converted keeps the move's width", "sdkgen/argflow.py",
     'reads if derived else dst.size', 'dst.size',
     [RT, "-k", "converted_tested_and_masked"], False, None),
    ("results control: a nil push is not valued", "sdkgen/returns.py",
     'p.get("value") and p["value"]["from"] != "unknown" or p.get("lua_type") == "nil"',
     'p.get("value") and p["value"]["from"] != "unknown"',
     [RT, "-k", "results_control"], False, None),
]


def classify(rc: int, counts: Dict[str, int]) -> str:
    """killed, survived, not run or error, from pytest's exit code and counts."""
    if rc == 1:
        return "killed"
    if rc == 0 and counts.get("passed", 0) > 0:
        return "survived"
    if rc == 0 and counts.get("skipped", 0) > 0:
        return "not run"
    return "error"


def judge(outcome: str, needs: Optional[str], available: Set[str]) -> Tuple[bool, str]:
    """(acceptable, why) for one mutant's outcome."""
    missing = needs is not None and needs not in available
    if outcome == "killed":
        if missing:
            return False, f"killed without {needs}: its tests no longer need that exe, so drop the mark"
        return True, ""
    if outcome == "not run":
        if missing:
            return True, f"needs {needs}, which is not here"
        return False, ("every test skipped although " + (f"{needs} is here" if needs else
                                                          "the mutant needs no exe"))
    if outcome == "survived":
        why = "the tests ran and passed"
        if missing:
            why += f"; the ones that need {needs} skipped, so select only those"
        return False, why
    return False, "pytest did not run the tests"


def junit_counts(path: str) -> Dict[str, int]:
    """tests, failures, errors, skipped and passed from a JUnit XML file (zeros if absent).

    The file is the one this script's own pytest run just wrote to its temporary
    folder, never outside input.
    """
    keys = ("tests", "failures", "errors", "skipped")
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return {k: 0 for k in keys + ("passed",)}
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    c = {k: sum(int(s.get(k, 0)) for s in suites) for k in keys}
    c["passed"] = max(0, c["tests"] - c["failures"] - c["errors"] - c["skipped"])
    return c


def _patch(path, old, new):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if text.count(old) != 1:
        raise SystemExit(f"anchor not found exactly once in {path}: {old!r}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.replace(old, new))


def _run(cwd, *args):
    p = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True,
                       errors="replace", timeout=1800)
    return p.returncode, p.stdout + p.stderr


WORD = {"killed": "killed", "survived": "SURVIVED", "not run": "not run", "error": "ERROR"}


def main() -> int:
    needed = sorted({m[6] for m in MUTANTS if m[6]})
    available = {b for b in needed if find_exe(b)[0] is not None}
    print("exe here: " + (", ".join(sorted(available)) or "none")
          + (f" (mutants need: {', '.join(needed)})" if needed else ""))
    tally: Dict[str, int] = {}
    failing = 0
    with tempfile.TemporaryDirectory(prefix="sowsdk_mut_") as tmp:
        for i, (label, rel, old, new, tests, regen, needs) in enumerate(MUTANTS):
            d = os.path.join(tmp, f"m{i}")
            shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git"))
            _patch(os.path.join(d, rel), old, new)
            outcome, detail = "error", ""
            if regen:
                rc, out = _run(d, "-m", "sdkgen", "headers")
                if rc != 0:
                    detail = f"regenerating the headers failed ({rc}): {out.strip()[-300:]}"
            if not detail:
                xml = os.path.join(tmp, f"m{i}.xml")
                rc, out = _run(d, "-m", "pytest", "-q", f"--junitxml={xml}", *tests)
                c = junit_counts(xml)
                outcome = classify(rc, c)
                detail = (f"{c['failures'] + c['errors']} failed, {c['passed']} passed, "
                          f"{c['skipped']} skipped")
                if outcome == "error":
                    detail += f" (pytest exit {rc}): {out.strip()[-300:]}"
            ok, why = judge(outcome, needs, available)
            tally[outcome] = tally.get(outcome, 0) + 1
            failing += not ok
            note = f" [{why}]" if ok and why else ("" if ok else f"  <- FAIL: {why}")
            print(f"{WORD[outcome]:8} {label}: {detail}{note}")
    print(f"{len(MUTANTS)} mutants: " + ", ".join(f"{tally.get(k, 0)} {k}" for k in WORD)
          + f"; {failing} failing")
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main())
