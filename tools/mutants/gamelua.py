# SPDX-License-Identifier: MIT
"""Mutants for the readers of the game's Lua (roadmap 3.22): what it registers and what runs it, against the Steam exe or hand-made code
(tests/test_gamelua.py); the names a handler gives its arguments, stored through any register that points into its frame (tests/test_bindings.py)."""

from .paths import STEAM

SA, GL, LD, BI = (f"sdkgen/{n}.py" for n in ("scriptapi", "gamelua", "luadoc", "bindings"))
MUTANTS = []


def m(label, path, old, new, select="games_lua and steam", tests="tests/test_gamelua.py"):
    MUTANTS.append((f"game's Lua: {label}", path, old, new, [tests, "-k", select], False, STEAM if "steam" in select else None))


# -- what the game registers (scriptapi.py)
m("a text is found inside another one", SA, "(?<![\\x20-\\x7E])", "", "text_is_whole")
m("one mark makes a registrar", SA, "sorted(users(pe, MARKS[0]) & users(pe, MARKS[1]))", "sorted(users(pe, MARKS[0]) | users(pe, MARKS[1]) | users(pe, LOOKUP))")
m("the class's registrar is the library's", SA, "    return next(f for f in both if f != library[0]), library[0]\n", "    return library[0], next(f for f in both if f != library[0])\n")
m("a call is followed in a registration", SA, '        self.reg["rax"] = STATE\n        return None\n\n    def _fifth', '        return to\n\n    def _fifth')
m("a call returns nothing", SA, '        self.reg["rax"] = STATE\n        return None\n\n    def _fifth', '        self.reg["rax"] = 0\n        return None\n\n    def _fifth')
m("a jump leaves the registration", SA, "mnemonic(insn) == \"jmp\" and self.home[0] <= to < self.home[1]", "False", "a_registration")
m("an entry that names nothing is one", SA, "            if not text or not fn or not self.pe.is_exec(fn - self.base) or text in out:\n", "            if False:\n", "a_registration")
m("a call returns what it was handed", SA, '        self.reg["rax"] = STATE\n        return None\n\n    def _fifth', '        return None\n\n    def _fifth', "a_registration")
m("a registration is handed no state", SA, "        self.give(STATE, 8, STATE)  ", "        pass  ")
m("a class's functions are its fourth argument", SA, 'self.reg["rsp"] + 0x20, 8)', 'self.reg["rsp"] + 0x18, 8)')
m("a category's global reads as null", SA, "            self.give(self.base + at, 8, self.base + at)\n", "            pass\n")
m("a class's base is its alias", SA, 'row["base"], row["alias"] =', 'row["alias"], row["base"] =')

# -- what the others take and give (luadoc.py)
m("the count of arguments forgets the results", LD, "        b.args = b.results - min(effect)\n", "        b.args = -min(effect)\n")
m("a record's category is not looked up", LD, "    categories.name([r for _n, r in rows], held)\n", "")
m("one whose effect is not known has none", LD, "if effect is None or len(effect) != 1 or len(b.returns)", "if len(effect or [0]) != 1 or len(b.returns)")

# -- what runs Lua (gamelua.py)
m("a thunk is the function", GL, "            return insn.operands[0].imm - self.pe.image_base\n        return fn\n", "            return fn\n        return fn\n")
m("pcall's call takes the error's function", GL, ' and regs.get("r9") == ("imm", 0)))', ' and regs.get("r9") != ("imm", 0)))')
m("a row is one of its own", GL, "        at -= 16\n    return at\n", "        break\n    return at\n")
m("the field of any table is a global", GL, ' and regs.get("rdx") == ("imm", GLOBALS)))', "))")
m("a row's function is its name", GL, '("load", ("in", "r8"), 8) and', '("load", ("in", "r8"), 0) and')
m("the function that registers rows hands nothing on", GL, "        those = {register} | {to for", "        those = {register} or {to for")
m("a userdata's object is its fields", GL, "            return [to for to, regs in calls if (v := regs.get(\"rcx\")) and v[0] == \"ret\" and v[1] in made and",
  "            return [to for to, regs in calls if (v := regs.get(\"rcx\")) and v[0] == \"ret\" and v[1] not in made and")
m("the calls after the maker's are not run", GL, "FOLLOWED = 6 ", "FOLLOWED = 0 ")
m("a skipped call fails", GL, '        self.reg["rax"] = 1\n', '        self.reg["rax"] = 0\n')
m("what null leads to stops the run", GL, "        if addr < NULL_PAGE:\n            return [0] * size\n", "")
m("the maker is run itself", GL, "        if to is not None and to == self.maker:\n", "        if False:\n")
m("the run goes on past the end asked for", GL, "        if to is not None and to == self.stop:\n", "        if False:\n")
m("a place that holds half the value holds it", GL, "== first[i] for i in range(8)))", "== first[i] for i in range(1)))")

# -- a handler's names, stored through another register than rsp (bindings.py)
H, TB = "points_into_the_frame", "tests/test_bindings.py"
m("a push moves no frame", BI, '                frame["rsp"] -= 8\n', "                pass\n", H, TB)
m("room made moves no frame", BI, '                frame["rsp"] -= ops[1].imm\n', "                pass\n", H, TB)
m("a copy of rsp leads nowhere", BI, "                    frame[to] = frame[_norm(insn.reg_name(ops[1].reg))]\n", "                    pass\n", H, TB)
m("an address made of rsp leads nowhere", BI, "                    frame[to] = frame[_norm(insn.reg_name(ops[1].mem.base))] + ops[1].mem.disp\n", "                    pass\n", H, TB)
m("an address made of rsp is rsp", BI, "frame[_norm(insn.reg_name(ops[1].mem.base))] + ops[1].mem.disp\n", "frame[_norm(insn.reg_name(ops[1].mem.base))]\n", H, TB)
m("a register that held an address holds it", BI, "                    frame.pop(to, None)\n", "                    pass\n", H, TB)
m("the first two names lie anywhere", BI, "        pairs = sorted(d for d in slots if d + 8 in slots)\n", "        pairs = sorted(slots) if len(slots) > 1 else []\n        slots.update({pairs[0] + 8: slots[pairs[1]]} if pairs else {})\n", H, TB)
