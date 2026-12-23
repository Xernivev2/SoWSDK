# SPDX-License-Identifier: MIT
"""Mutants for how many bytes a text in an object has (roadmap 3.17: tests/test_rooms.py, tests/test_savedwork.py, tests/test_emit_saved.py)."""

RO, SW, ES = "sdkgen/rooms.py", "sdkgen/savedwork.py", "sdkgen/emit_saved.py"
_HANDS, _SHOWS = ["tests/test_rooms.py", "-k", "hands_the_room_on"], ["tests/test_rooms.py", "-k", "shows_a_room"]
_WORK, _WRITTEN = ["tests/test_savedwork.py", "-k"], ["tests/test_emit_saved.py", "-k"]

MUTANTS = [(f"rooms: {label}", RO, old, new, test, False, None) for label, old, new, test in [
    ("a text copied from is copied to", "return room if text == THERE and isinstance(room, int)", "return room if isinstance(room, int)", _HANDS),
    ("a text has no room at all", " and room > 0 else None", " else None", _HANDS),
    ("any function's second parameter is a room", "slot_of(insn, at)), (0, 0))", "slot_of(insn, at)), (0, 1))", _SHOWS),
    ("a jump out hands nothing on", 'if m == "call" or m == "jmp" and (ops[0].type != X86_OP_IMM or not code[0].address <= ops[0].imm < end):', 'if m == "call":', _SHOWS),
    ("one that calls itself is asked again", "            self.known[fn, handed] = None               # one that calls itself says nothing more\n", "", _SHOWS),
    ("one of two ways' rooms is the room", "regs = other if regs is None else {r: v for r, v in regs.items() if other.get(r) == v}", "regs = other if regs is None else regs", _SHOWS),
    ("what a way left before is what comes here", '            elif m == "ret":\n                regs = None\n', '            elif m == "ret":\n                pass\n', _SHOWS),
    ("the first of two rooms is the room", "return said.pop() if len(said) == 1 else None", "return min(said) if said else None", _SHOWS),
    ("a call leaves the text where it was", 'regs = {r: v for r, v in regs.items() if r in KEPT} if m == "call" else None', 'regs = regs if m == "call" else None', _SHOWS),
    ("a call takes the text away", 'regs = {r: v for r, v in regs.items() if r in KEPT} if m == "call" else None', 'regs = {} if m == "call" else None', _SHOWS),
    ("half of its address is the text", "what = what if ops[0].size == 8 or ops[0].size == 4 and what != THERE else None", "pass", _SHOWS),
    ("what is written over is the text still", "**{r: v for r, v in regs.items() if r != to}, **(", "**regs, **(", _SHOWS),
    ("a compare writes its first register", ' and m not in ("cmp", "test"):', ":", _SHOWS),
    ("a loop is read once", "                if ops[0].imm <= at:\n                    return None\n", "", _SHOWS),
    ("a function may be long", " and f[1] - fn <= SHORT:", ":", _SHOWS),
]] + [(f"savedwork: {label}", SW, old, new, [*_WORK, select], False, None) for label, old, new, select in [
    ("a jump tells no room", "            self._roomy(insn, t, vals, rec)\n            value = ", "            value = ", "room_of_a_text"),
    ("the runtime is told no room", "self.rooms(t, handed) if t is not None else self.rooms.copied(insn, insn.address - self.base, handed)", "self.rooms(t, handed) if t is not None else None", "room_of_a_text"),
    ("a text has two rooms", "for at, said in sorted(work.rooms().items()) if len(said) == 1 for n", "for at, said in sorted(work.rooms().items()) for n", "room_of_a_text"),
    ("the builds may show two rooms", '("sizes", ("size",)), ("rooms", ("size",)),', '("sizes", ("size",)), ("rooms", ()),', "builds_show_counts or two_builds or arrays"),
]] + [(f"saved.hpp: {label}", ES, old, new, [*_WRITTEN, select], False, None) for label, old, new, select in [
    ("a text saved has no known room", """                f["room"] = self.rooms.get(f"{key}+0x{f['at']:x}")\n""", """                f["room"] = None\n""", "room_a_call_shows"),
    ("a text of known room reaches the next name", 'if _in_place(f) and f.get("room") is None:', "if _in_place(f):", "room_a_call_shows"),
    ("a text of no known room is one letter", '        if _in_place(f) and f.get("room") is None:\n            return after - f["at"] if after is not None else 1\n', "", "gaps_are_filled"),
    ("a text's room is one letter", 'return f.get("room") or f["width"]', 'return f["width"]', "room_a_call_shows"),
    ("a room not known is not said of a text saved", "{'' if f.get('room') else f'; {UNTOLD}'}", "", "values_by_kind"),
    ("a text in an array's element has no room", '("links", "behind", "lists", "grown", "rooms", "references", "heads"):', '("links", "behind", "lists", "grown", "references", "heads"):', "room_a_call_shows"),
]]
