# SPDX-License-Identifier: MIT
"""Mutants for the database in memory and its records as C++ (roadmap 3.15, steps 3 and 4: tests/test_database.py,
tests/test_emit_db.py, tests/test_recordtypes.py, tests/test_getters.py)."""

DB, ED, RT, GE, SU, FI = (f"sdkgen/{n}.py" for n in ("database", "emit_db", "recordtypes", "getters", "startup", "fields"))
MUTANTS = []


def _all(part, file, test, rows):
    """`rows`: (what is broken, the text, its replacement, the tests that must fail)."""
    MUTANTS.extend((f"{part}: {label}", file, old, new, [f"tests/{test}.py", "-k", select], False, None) for label, old, new, select in rows)


_LIST, _TABLE, _BIND, _TRIED = "is_what_its_function_returns", "ends_where_a_row_is_none", "stores_the_types_and_the_states", "what_the_binder_is_tried_on"
_KEEP, _FIND, _MANAGER, _MADE = "kept_where_the_function_stores", "function_that_keeps_the_categories", "the_manager_is_the_object", "made_up_database_is_laid_out"
_SAME, _AFTER, _CASE = "must_hold_the_same", "in_the_memory_the_initializers_left", "compared_without_their_case"
_all("database", DB, "test_database", [
    ("a module's enums need no function", "and pe.is_exec(g)):", "):", _TABLE),
    ("a list may hold anything", "if got is None or not types.issuperset(got):\n            raise", "if got is None:\n            raise", "holds_record_types_only"),
    ("a function that does not end lists nothing", "    except EmuError:\n        return None\n\n\ndef modules", "    except EmuError:\n        return []\n\n\ndef modules", "holds_record_types_only"),
    ("a list lies outside the table", "    if places != [table", "    if len(places) < 1 and places != [table", _TABLE),
    ("a slot is no type's", "            if t in types:\n                out[", "            if True:\n                out[", _LIST),
    ("the count is the slots'", "for i in range(p.load(OUT, 4))]", "for i in range(4)]", _LIST),
    ("a few categories are enough", "if n >= LEAST]", "if n > 0]", _FIND),
    ("two functions keep the categories", "    if len(big) != 1:", "    if not big:", _FIND),
    ("any register's store makes the manager", " and ops[1].type == 1 and ops[1].reg == reg:", " and ops[1].type == 1:", _MANAGER),
    ("two managers", "    if len(found) != 1:\n        raise DatabaseError(f\"{len(found)} objects", "    if not found:\n        raise DatabaseError(f\"{len(found)} objects", _MANAGER),
    ("a category is asked for by any hash", "if self.load(self.reg[\"rdx\"], 4) != self.hash_of(self.asked):", "if False:", "by_the_hash_of_its_name"),
    ("a category never stored is kept", " or len(out) != len(set(p.found.values())):", ":", _KEEP),
    ("the database lies at the manager's start", "self.databases.add(self.reg[\"rcx\"] - MANAGER - 0x1000)", "self.databases.add(0)", _KEEP),
    ("the lookup finds what is not there", "return got == [0] + [made.categories[n]", "return got[1:] == [made.categories[n]", "the_lookup_is_tried"),
    ("the lookup's answer is not looked at", "return got == [0] + [made.categories[n] for n in names[1:]] + [0]", "return True", "the_lookup_is_tried"),
    ("the binder stores no type", "if all(types[n] == p.base + samples[int(n.split(\"/\")[1])][\"at\"] for n in types) and", "if", _BIND),
    ("the binder says nothing of the settings", "                states == [[UNBOUND", "                True or states == [[UNBOUND", _BIND),
    ("the binder sees no record laid out otherwise", "(h, t % 3 + 1 if kind == \"Odd\" and not k else t, n)", "(h, t, n)", _BIND),
    ("two binders", "    if len(found) != 1:\n        raise DatabaseError(f\"{len(found)} functions store", "    if not found:\n        raise DatabaseError(f\"{len(found)} functions store", _BIND),
    ("a type of another module is tried", "if int(t[\"at\"], 16) in of and 2 <=", "if 2 <=", _TRIED),
    ("a long type is tried", "2 <= len(rows) <= 6", "2 <= len(rows)", _TRIED),
    ("a child is tried", " and not t[\"parent\"] and", " and", _TRIED),
    ("a setting the binder passes over is tried", "any(\"group\" in s or s[\"flags\"] & PASSED for s in rows)", "any(\"group\" in s for s in rows)", _TRIED),
    ("a list is one value however long", "1 if s.get(\"count\", 1) == \"any\" else s.get(\"count\", 1))", "1)", _TRIED),
    ("the categories lie in no order", "ordered = sorted(categories, key=lambda c: hash_of(c[0]))", "ordered = list(categories)", _MADE),
    ("the records lie in no order", "rest = sorted(records, key=hash_of)", "rest = sorted(records, key=hash_of, reverse=True)", _MADE),
    ("a made-up record says its settings are sorted", "\"flags\": (1, 2), \"hash\"", "\"flags\": (1, 3), \"hash\"", _MADE),
    ("the hash may differ", "return d[\"hash\"][\"classes\"], [", "return None, [", _SAME),
    ("a module's name may differ", "[(m[\"name\"], m[\"types\"])", "[(0, m[\"types\"])", _SAME),
    ("a module's types may differ", "[(m[\"name\"], m[\"types\"])", "[(m[\"name\"], 0)", _SAME),
    ("a kept category may differ", "sorted(d[\"categories\"]), \\", "0, \\", _SAME),
    ("the database may lie elsewhere in the manager", "int(d[\"database\"], 16) - int(d[\"manager\"], 16)", "0", _SAME),
    ("the report forgets a type in no module", "{len(every - listed_)} types are in none", "0 types are in none", "report_counts_the_modules"),
])
_all("after", SU, "test_database", [
    ("the initializers' memory hides a store", "            if addr + i not in self.mem:\n                left =", "            if True:\n                left =", _AFTER),
    ("the initializers left nothing", "                if left is not None:\n                    got[i] = left", "                pass", _AFTER),
    ("a name's case counts", "self.text(self.reg[r]).lower() for r in", "self.text(self.reg[r]) for r in", _CASE),
    ("names differ one way", "0 if a == b else 1 if a > b else 0xFFFFFFFF", "0 if a == b else 1", _CASE),
    ("the stack has no lowest page", "op.mem.disp == 0x10 and not op.mem.base", "op.mem.disp == 0x18 and not op.mem.base", _CASE),
])
MUTANTS.append(("compare: the databases may differ", "sdkgen/catalog.py", 'out["agree"] = out["agree"] and database.agree(a["database"], b["database"])', "pass",
                ["tests/test_database.py", "-k", "comparison_reports_the_database"], False, None))
MUTANTS.append(("emulator: cdqe leaves the high half", "sdkgen/emulate.py", 'self.reg["rax"] = _signed(self.reg["rax"] & _mask(4), 4) & _mask(8)',
                'self.reg["rax"] = self.reg["rax"]', ["tests/test_getters.py", "-k", "signed_division_and_a_bit"], False, None))
_all("addresses", "sdkgen/addresses.py", "test_addresses", [("the database has no ID", 'if "database" in cat:', "if False:", "the_ids_of_a_build")])

_HONEST = "returns_the_default_of_a_record"
_all("getters", GE, "test_getters", [
    ("a default need not be returned", "if _defaulted(pe, memory, types[g.type], g, values, insns, quiet)]", "]", _HONEST),
    ("a run that fails is no matter", "    except EmuError:\n        return False\n    if kind == \"float\":", "    except EmuError:\n        return True\n    if kind == \"float\":", _HONEST),
    ("a float's default is not compared", "return p.xmm.get(\"xmm0\", [None])[:4] == list(struct.pack(\"<f\", v or 0.0))", "return True", _HONEST),
    ("a text is compared by its address", "return p.text(rax) == p.text(at) if at and rax else at == rax", "return at == rax", _HONEST),
    ("null is an empty text", "return p.text(rax) == p.text(at) if at and rax else at == rax", "return not at or not rax or p.text(rax) == p.text(at)", _HONEST),
    ("an enum's default is 0", "v = enums[s[\"enum\"]].get(v, 0) if \"enum\" in s else 0", "v = 0", _HONEST),
    ("a yes is an int's 0", "& (1 << 8 * size) - 1 == 0", "& 0xFF == 0", _HONEST),
    ("the record says its setting is bound", "p.put_bytes(row + 0x30, struct.pack(\"<I\", UNBOUND))", "p.put_bytes(row + 0x30, struct.pack(\"<I\", BOUND))", _HONEST),
    ("the record holds a setting", "struct.pack(\"<BB6x4Q\", 0, 1, DESCRIPTORS", "struct.pack(\"<BB6x4Q\", 1, 1, DESCRIPTORS", _HONEST),
])
MUTANTS.append(("records: a getter that picks a value reads no type", GE, "for k in (\"getters\", \"element_getters\") for f in s.get(k, [])}",
                "for k in (\"getters\",) for f in s.get(k, [])}", ["tests/test_recordtypes.py", "-k", "which_getters_read"], False, None))
_all("schemas", "sdkgen/schemas.py", "test_schemas", [
    ("an empty text is no default", "or not text and kind in TEXTS) else None", ") else None", "settings_default"),
    ("a text that is no name leaves no trace", "if v is not None or row[\"type\"] in TEXTS and any(s[\"default\"][:8]):", "if v is not None:", "settings_default"),
    ("a null text is an unpublished one", "and any(s[\"default\"][:8]):", ":", "settings_default"),
])

_OWN = "types_of_the_games_own_database"
_FILES, _BECOMES, _NAMES, _REFUSED, _NUMBER, _DEFAULTS = "the_files_and_the_structs", "what_a_setting_becomes", "names_of_functions", "what_is_refused", "written_so_that", "defaults_of_a_number"
_all("records", ED, "test_emit_db", [
    ("a path of two types makes one struct's name", "if of_path[t[\"path\"]] == 1 else", "if True else", _FILES),
    ("two structs of one name", "    if len(set(out.values())) != len(out):\n        raise ValueError(\"two record", "    if False:\n        raise ValueError(\"two record", _REFUSED),
    ("a base lies with its path's others", "\"Base.hpp\" if key(t) in parents else", "", _FILES),
    ("a path of one word makes a header", "if \".\" in t[\"path\"] else \"Types.hpp\"", "if True else \"Types.hpp\"", _FILES),
    ("a child need not repeat its parent", "if [_declared(s) for s in t[\"settings\"][:len(head)]] != [_declared(s) for s in head]:", "if False:", _REFUSED),
    ("a child declares its parent's again", "if parent is not None else set()\n", "if False else set()\n", _BECOMES),
    ("a second setting's case tells it apart", "out.setdefault(s[\"name\"].lower(), s)", "out.setdefault(s[\"name\"], s)", _NAMES),
    ("the last of two settings of a name", "out.setdefault(s[\"name\"].lower(), s)", "out[s[\"name\"].lower()] = s", _NAMES),
    ("a float is written past the largest", "if abs(float(t)) <= most and struct", "if struct", _NUMBER),
    ("an endless float is written", "    if v != v or v in (float(\"inf\"), float(\"-inf\")):\n        raise ValueError(f\"a default of {v}\")\n", "", _NUMBER),
    ("an int is as it is written", "v = ((v or 0) + (1 << 31)) % (1 << 32) - (1 << 31)", "v = v or 0", _DEFAULTS),
    ("the least int is written out", "return \"INT32_MIN\" if v == -1 << 31 else str(v)", "return str(v)", _DEFAULTS),
    ("no text is an empty one", "return text_literal(v) if v is not None else \"nullptr\"", "return text_literal(v or \"\")", _BECOMES),
    ("a value no name of the enum's", "return f\"{e}::{identifier(v)}\" if v in {n for n, _x in enums[s[\"enum\"]][\"values\"]} else", "return f\"{e}::{identifier(v)}\" if isinstance(v, str) else", _DEFAULTS),
    ("a bound of one side is not said", "else [f\"at least {lo:g}\"] if lo is not None \\", "else [] if lo is not None \\", _BECOMES),
    ("an unpublished text is not told", "if s[\"type\"] in TEXTS and \"default\" in s and s[\"default\"] is None:", "if False:", _BECOMES),
    ("an int of an enum is a number", "if kind == \"enum\" or \"enum\" in s and kind == \"int\":", "if kind == \"enum\":", _BECOMES),
    ("an int of an enum is held by its hash", "\"Enum\" if kind == \"enum\" else \"Number\"", "\"Enum\"", _BECOMES),
    ("a link's case counts", "t = self.links.get(s.get(\"to\", \"\").lower(), \"Record\")", "t = self.links.get(s.get(\"to\", \"\"), \"Record\")", _BECOMES),
    ("an unknown link is not told", "said = bounds(s) if not (kind in (\"record\", \"struct\") and s.get(\"to\", \"\").lower() in self.links) else \"\"", "said = bounds(s) if kind not in (\"record\", \"struct\") else \"\"", _BECOMES),
    ("a curve has a count", "            many = False\n        else:", "        else:", _BECOMES),
    ("a count takes another setting's name", "return f\"Get{name}Count\" if f\"{name}Count\" not in self.names else f\"Get{name}Total\"", "return f\"Get{name}Count\"", _NAMES),
    ("a function is declared twice", "if len(held) != len(self.held[t.base]) + len(mine):", "if False:", _REFUSED),
    ("a base's function is hidden", "if len(held) != len(self.held[t.base]) + len(mine):", "if len(set(mine)) != len(mine):", _REFUSED),
    ("a path of two types leads to the last", "if t.row[\"name\"] == p.split(\".\")[-1] or p.lower() not in out:", "if True:", _BECOMES),
    ("a type of another module is in the game's", "for k in next(m[\"types\"] for m in modules if m[\"name\"] == GAME):", "for k in [x for m in modules for x in m[\"types\"]]:", _OWN),
    ("a type's parents are in no module", "            k = parent[k]\n    return out", "            k = None\n    return out", _OWN),
    ("each type of another module says so", "k in absent and t[\"parent\"] not in absent", "k in absent", _OWN),
    ("no type says it is in another module", "if t.left else []", "if False else []", _OWN),
    ("a type held in place is not told", "+ (\", held in place\" if row[\"struct\"] else \"\"),", ",", _FILES),
    ("two headers of one name", "if len({f.lower() for f in list(files) + list(out) + [ALL]}) != len(files) + len(out) + 1:", "if False:", _REFUSED),
])
# what a compiled program must find
_READS, _FINDS, _CANNOT = "reads_and_changes_every_kind", "finds_records_by_name", "what_a_mod_cannot_write"
_ASKED = "    static_assert(T::kInGameDatabase, \"the game's own database holds no records of this type\");\n    "
_all("record.hpp", ED, "test_emit_db", [
    ("a list's length is not looked at", "return p != nullptr && i < p->m_nCount ? m_pValues", "return p != nullptr ? m_pValues", _READS),
    ("a list has one value", "m_pValues + p->m_nFirst + i : nullptr", "m_pValues + p->m_nFirst : nullptr", _READS),
    ("a bool has a place of its own", "nBit = (p->m_nFirst + i) & 31;\n        return m_pValues + ((p->m_nFirst + i) >> 5);", "nBit = 0;\n        return m_pValues + p->m_nFirst + i;", _READS),
    ("64 bools share a place", "nBit = (p->m_nFirst + i) & 31;\n        return m_pValues + ((p->m_nFirst + i) >> 5);",
     "nBit = (p->m_nFirst + i) & 63;\n        return m_pValues + ((p->m_nFirst + i) >> 6);", _READS),
    ("a bool is only ever set", "*p = bValue ? *p | uint64{1} << nBit : *p & ~(uint64{1} << nBit);", "*p = *p | uint64{1} << nBit;", _READS),
    ("a place is written whole", "            std::memcpy(p, &Value, sizeof(T));", "            *p = ~0ull; std::memcpy(p, &Value, sizeof(T));", _READS),
    ("an enum is held as its number", "if (Value.m_nHash == static_cast<uint32>(*p)) {", "if (static_cast<uint32>(Value.m_Value) == static_cast<uint32>(*p)) {", _READS),
    ("an enum is set to its number", "return PutLow(nHash, EKind::Enum, i, Value.m_nHash);", "return PutLow(nHash, EKind::Enum, i, Value.m_Value);", _READS),
    ("a value of no enum is set", "                return PutLow(nHash, EKind::Enum, i, Value.m_nHash);\n            }\n        }\n        return false;",
     "                return PutLow(nHash, EKind::Enum, i, Value.m_nHash);\n            }\n        }\n        return PutLow(nHash, EKind::Enum, i, uint32{0});", _FINDS),
    ("the hashes are the exe's lower case only", "nHash = nHash * 0x397 + (c >= 0x20 && c < 0x7F ? detail::kClass[c - 0x20] : 0);", "nHash = nHash * 0x397 + c;", _FINDS),
    ("a setting of another kind is read", "return Kind(eHeld) == Kind(eKind) ? p : nullptr;", "return p;", _FINDS),
    ("a record in place is no link", "return e == EKind::Struct ? EKind::Record : e;", "return e;", _READS),
    ("a record laid out otherwise is read", "(m_nFlags & kNative) == 0 ? FindSetting(nHash) : nullptr;", "FindSetting(nHash);", _FINDS),
    ("a record in place has a name", "return (m_nFlags & kNamed) != 0 ? m_pName : nullptr;", "return m_pName;", _FINDS),
    ("a type is known by its path", "std::strcmp(p->m_pPath, pPath) == 0 && std::strcmp(p->m_pName, pName) == 0", "std::strcmp(p->m_pPath, pPath) == 0 && pName != nullptr", _FINDS),
    ("a type derives from none", "for (const RecordType* p = this; p != nullptr; p = p->m_pParent) {", "for (const RecordType* p = this; p != nullptr; p = nullptr) {", _FINDS),
    ("a record of an unknown type is known", "return p != nullptr && p->Is(T::kPath, T::kType);", "return p == nullptr || p->Is(T::kPath, T::kType);", _FINDS),
    ("any type's record is found", "        if (Held.m_pType != nullptr && Held.m_pType->Is(T::kPath, T::kType)) {\n            if (Record* p", "        {\n            if (Record* p", _FINDS),
    ("every type's records are called", "        if (Held.m_pType != nullptr && Held.m_pType->Is(T::kPath, T::kType)) {\n            for (uint32 k", "        {\n            for (uint32 k", _FINDS),
    ("the first category is the one", "if (m_pCategories[i].m_nHash == nHash) {", "if (nHash != 0) {", _FINDS),
    ("the first record is the one", "if (m_pRecords[i].m_nHash == nHash) {", "if (nHash != 0) {", _FINDS),
    ("a texture's path lies at its number", "return reinterpret_cast<const char*>(this) + m_aKeys[i].m_Value.m_nOffset;",
     "return reinterpret_cast<const char*>(&m_aKeys[i]) + m_aKeys[i].m_Value.m_nOffset;", _FINDS),
    ("a vector is read where its address is", "        const T* p = Pointer<const T>(nHash, eKind, i);", "        const T* p = reinterpret_cast<const T*>(Place(nHash, eKind, i));", _READS),
    ("a text, a vector or a curve is kept where the mod has it", "        void* pCopy = p != nullptr ? std::malloc(nSize) : nullptr;", "        void* pCopy = p != nullptr ? const_cast<void*>(pFrom) : nullptr;", _READS),
    ("a text's end is not copied", "std::strlen(pValue) + 1);\n    }\n    bool PutCopy", "std::strlen(pValue));\n    }\n    bool PutCopy", _FINDS),
    ("no text is a text", "return pValue != nullptr && PutCopy(", "return PutCopy(", _FINDS),
    ("no curve is a curve", "return p != nullptr && PutCopy(nHash, eKind, 0, p, p->Size());", "return PutCopy(nHash, eKind, 0, p, p->Size());", _FINDS),
    ("a curve has two keys", "sizeof(m_nKeys) + sizeof(Key) * m_nKeys;", "sizeof(m_nKeys) + sizeof(Key) * 2;", _FINDS),
    ("a curve's texts are not copied", "nSize = nEnd > nSize ? nEnd : nSize;", "nSize = nEnd > nSize ? nSize : nSize;", _READS),
    ("a record held in place has its holder's type", "return (m_nFlags & kNamed) != 0 && m_pCategory != nullptr ? m_pCategory->m_pType", "return m_pCategory != nullptr ? m_pCategory->m_pType", _FINDS),
    ("a record of no category has a type", "return (m_nFlags & kNamed) != 0 && m_pCategory != nullptr ? m_pCategory->m_pType", "return (m_nFlags & kNamed) != 0 ? m_pCategory->m_pType", _FINDS),
    ("any type's record may be asked for", _ASKED + "const uint32 nHash", "    const uint32 nHash", _CANNOT),
    ("any type's records may be asked for", _ASKED + "const Database* pDatabase", "    const Database* pDatabase", _CANNOT),
    ("a record may be made", "    Record() = delete;    ", "    Record() = default;    ", _CANNOT),
    ("a record may be copied", "    Record(const Record&) = delete;", "    Record(const Record&) = default;", _CANNOT),
    ("a record may be stored over another", "    Record& operator=(const Record&) = delete;", "    Record& operator=(const Record&) = default;", _CANNOT),
    ("a curve may be copied", "    Curve(const Curve&) = delete;", "    Curve(const Curve&) = default;", _CANNOT),
    ("a curve of textures is made without its texts", "static_assert(N > 0 && !std::is_same_v<T, CurveText>,", "static_assert(N > 0,", _CANNOT),
    ("a macro's name is a function's", "get, put = identifier(f\"Get{name}\"), identifier(f\"Set{name}\")", "get, put = f\"Get{name}\", f\"Set{name}\"", "control_a_function_named_like_a_macro"),
])

_LINE, _USES, _LOWEST, _NONE, _SHARE = "types_and_their_lines", "what_a_places_uses_show", "takes_the_lowest_type", "what_shows_no_type", "share_what_is_shown"
_DECLARED, _TAKES, _HEADER = "a_field_is_declared_so", "another_rule_names_takes_the_type", "header_declares_the_records"
_ALONE = "where_nothing_else_is_stored"
_SEVERAL, _SEARCH, _BEHIND, _COPY = "place_of_several_types", "games_search_shows", "an_accessor_names_behind", "a_copy_of_several_fields"
_all("record pointers", RT, "test_recordtypes", [
    ("a type has no parents", "return [k] + (self.line(self.parent[k]) if self.parent[k] else [])", "return [k]", _LINE),
    ("types on two lines have a lowest", "return low if low is not None and set(keys) <= set(self.line(low)) else None", "return low", _LINE),
    ("the highest type is taken", "low = max(sorted(keys)", "low = min(sorted(keys)", _LOWEST),
    ("types on several lines share the first's", "if all(k in line for line in lines)), None)", "if True), None)", _SEVERAL),
    ("types on several lines share the highest", "lines = [self.line(k) for k in sorted(keys)]", "lines = [self.line(k)[::-1] for k in sorted(keys)]", _SEVERAL),
    ("any address of a getter is shown", "read[what] = min(at, read.get(what, at), key=lambda x: int(x, 16))", "read[what] = min(at, read.get(what, at))", _USES),
    ("a text's link is a record's", "if setting.get(\"type\") == \"record\" else None", "if setting else None", _USES),
    ("a link's case counts", "types.of_path.get(setting.get(\"to\", \"\").lower())", "types.of_path.get(setting.get(\"to\", \"\"))", _USES),
    ("another store says nothing", "other, more = other or not to, more or not one", "more = more or not one", _USES),
    ("a copy of several fields stores nothing", "if u.startswith(SET) and w > 8]", "if u.startswith(SET) and w > 64]", _COPY),
    ("a move that reads several fields stores in them", "if u.startswith(SET) and w > 8]", "if w > 8]", _COPY),
    ("a copy that begins past the pointer's start says nothing", "lo < off + 8 and off < hi", "lo <= off < hi", _COPY),
    ("a copy that ends where the pointer begins reaches it", "lo < off + 8 and off < hi", "lo < off + 8 and off <= hi", _COPY),
    ("a copy that begins where the pointer ends reaches it", "lo < off + 8 and off < hi", "lo <= off + 8 and off < hi", _COPY),
    ("only a setting's store is another", "        elif how == SET:\n", "        elif how == SET and what:\n", _USES),
    ("a type of a setting's counts whatever else is stored", "each = {b: (s.read, {} if mixed else s.filled)", "each = {b: (s.read, s.filled)", _ALONE),
    ("another store counts on its own build", "each = {b: (s.read, {} if mixed else s.filled) for b, s", "each = {b: (s.read, {} if s.other else s.filled) for b, s", _ALONE),
    ("a store that no setting is beside is refused", "if mixed and all(s.read or s.filled for s in found.values()):", "if mixed:", _ALONE),
    ("what is not typed is not told", "if mixed and all(s.read or s.filled for s in found.values()):", "if False:", _ALONE),
    ("the search may read any place", "int(r[\"offset\"], 16) == RECORD[\"settings\"] and ", "", _SEARCH),
    ("the search may read any width", " and w == 1 and f == search", " and f == search", _SEARCH),
    ("any function is the search", " and w == 1 and f == search", " and w == 1", _SEARCH),
    ("one build is enough for a type", "typed = all(read or filled for", "typed = any(read or filled for", _NONE),
    ("one build is enough for the search", "not all(searched(d.get(name, ()), search[b])", "not any(searched(d.get(name, ()), search[b])", _SEARCH),
    ("only a type shows a record", "if not typed and not only and not all(searched(d.get(name, ()), search[b]) for b, d in docs.items()):", "if not typed and not only:", _SEARCH),
    ("a number leads to a record", "for off, r in fs.items() if r[\"kind\"] == \"pointer\"):", "for off, r in fs.items()):", _NONE),
    ("an object's pointer leads to a record", "if barred & set(those):", "if False:", _NONE),
    ("each pointer stands alone", "group.get(at, (None, (at,)))", "(group.get(at, (None,))[0], (at,))", _SHARE),
    ("one side is both", "both += all(read and filled for", "both += all(read or filled for", _LOWEST),
    ("the first build's place is shown for each", "at = {b: min([*read.values(), *(x for _s, x in filled.values())], key=lambda x: int(x, 16))",
     "at = {b: min([*read.values(), *(x for _s, x in filled.values())])", _SEVERAL),
    ("a setting that shows the type is not named", "\"at\": at, \"setting\": setting}", "\"at\": at, \"setting\": None}", _LOWEST),
    ("a comment is retyped", "m.type in (\"ptr\", f\"record:{ANY}\") and m.published:", "m.type in (\"ptr\", f\"record:{ANY}\"):", _TAKES),
    ("a number is retyped", "if m.offset == off and m.type in (\"ptr\", f\"record:{ANY}\") and", "if m.offset == off and", _TAKES),
    ("a type of another name is not told apart", " if path.rpartition(\".\")[2] == name else f\"{path} ({name}) \"", "", "what_is_said_of_it"),
    ("a record is declared for each member", "names = sorted({n for t in [*(m.cpp_type for m in members), *types] for n in re.findall(r\"\\bdb::(\\w+)\", t)})",
     "names = [n for t in [*(m.cpp_type for m in members), *types] for n in re.findall(r\"\\bdb::(\\w+)\", t)]", _HEADER),
])
_all("record pointers", FI, "test_recordtypes", [
    ("a getter takes its record anywhere", "            if i == 0 and f in records:", "            if f in records:", "handed_to_a_getter"),
    ("the walk says nothing of the getters", "            if i == 0 and f in records:", "            if False:", "handed_to_a_getter"),
    ("the use proves an address", "if use.startswith(READ_AS + \" \") or ", "if ", "proves_nothing_of_the_place"),
    ("a text's pointer is a record's", "if record is not None and typ == \"ptr\":", "if record is not None:", _DECLARED),
    ("the declaration forgets the type", "        typ = f\"record:{record['struct']}\"\n", "", _DECLARED),
    ("a setting is said twice", "if record[\"setting\"] is None or got is None or got[\"settings\"] != [record[\"setting\"]]:", "if True:", _DECLARED),
    ("what another setting shows is not said", "or got[\"settings\"] != [record[\"setting\"]]:", "or False:", _DECLARED),
])
_all("record pointers", "sdkgen/facts.py", "test_recordtypes", [
    ("a record needs no type", "        if target is None:\n            raise ValueError(f\"a record of which type? {text!r}\")\n", "", _DECLARED)])
_all("record pointers", "sdkgen/emit_cpp.py", "test_recordtypes", [
    ("a view's header declares no record", "\"namespace sow {\", \"\", *recordtypes.structs(inside), ", "\"namespace sow {\", \"\", ", _HEADER)])
_all("record pointers", "sdkgen/pointed.py", "test_recordtypes", [
    ("one pointer's view is typed", "            out[name] += named.get(cls, {})", "            out[name] = named.get(cls, {})", _BEHIND)])
