# SPDX-License-Identifier: MIT
"""Mutants for the game's Lua from C++ (roadmap 3.22): sow/lua.hpp and the example that runs a script (tests/test_lua_bridge.py), the definitions a script's
editor reads (tests/test_luameta.py), how two builds' lua.json are compared (tests/test_gamelua.py)."""

EL, LM, LD, SA, GL, AD = (f"sdkgen/{n}.py" for n in ("emit_lua", "luameta", "luadoc", "scriptapi", "gamelua", "addresses"))
MOD, GT = "examples/lua_mod/lua_mod.cpp", "examples/common/game_thread.hpp"
TB, TM, TG, TA = "tests/test_lua_bridge.py", "tests/test_luameta.py", "tests/test_gamelua.py", "tests/test_addresses.py"
MUTANTS = []


def m(label, path, old, new, select, tests=TB):
    MUTANTS.append((f"Lua bridge: {label}", path, old, new, [tests, "-k", select], False, None))


# -- whether there is a header (emit_lua.py)
D = "builds_that_disagree"
m("builds that disagree have a header", EL, 'or any(luadoc.compare(docs[0], d)["differ"] for d in docs[1:])', "", D)
m("a build without a lua.json has a header", EL, "    if not docs or not all(docs) or", "    if", D)
m("a function no build has is there", EL, ' or any(set(NEEDS) - set(d["api"]) for d in docs)', "", D)
m("another type table is as good", EL, "if any(names.get(t) not in said for t, said in TAGS.items()) or", "if", D)
m("another stack is as good", EL, ' or c["lua_helpers"]["lua_state"] != {"top": "0x48", "slot_size": 16}', "", D)

# -- the header (its text in emit_lua.py)
B = "test_the_bridge"


def h(label, old, new, select=B):
    m(label, EL, old, new, select)


h("a state is there before the game has begun", "    if (ppGame == nullptr || *ppGame == nullptr) {", "    if (ppGame == nullptr) {")
h("a manager is always there", "return pManager != nullptr ? *", "return true ? *")
h("the state lies where the manager does", "(pManager + @STATE@) : nullptr", "(pManager + 0x10) : nullptr")
h("the values are counted from the stack's end", "static_cast<int32>(L->m_pTop - L->m_pBase); }", "static_cast<int32>(L->m_pEnd - L->m_pBase); }")
h("the last place is never used", "return L->m_pEnd - L->m_pTop >= n; }", "return L->m_pEnd - L->m_pTop > n; }")
h("more is taken off than there is", "L->m_pTop -= n < Count(L) ? n : Count(L); }", "L->m_pTop -= n; }")
h("the values begin at 0", "L->m_pBase + (i - 1) : L->m_pTop + i;", "L->m_pBase + i : L->m_pTop + i;")
h("the value at 0 is there", "return i != 0 && p >= L->m_pBase && p < L->m_pTop ? p : nullptr;", "return p >= L->m_pBase && p <= L->m_pTop ? p : nullptr;")
h("the values below the function are its own", "return i != 0 && p >= L->m_pBase && p < L->m_pTop", "return i != 0 && p < L->m_pTop")
h("a tag is its whole number", "static_cast<EType>(m_nTag & 0xF); }", "static_cast<EType>(m_nTag); }")
h("nil is true", "p->Type() != EType::Nil && (p->Type()", "(p->Type()")
h("a false is true", "(p->Type() != EType::Boolean || p->m_nBool != 0);", "true;")
h("a text is a number", "p != nullptr && p->Type() == EType::Number ? p->m_fNumber : fOtherwise;", "p != nullptr ? p->m_fNumber : fOtherwise;")
h("a number is a text", "p != nullptr && p->Type() == EType::String ? p->m_pString + kCharacters : nullptr;", "p != nullptr ? p->m_pString + kCharacters : nullptr;")
h("a text begins at its object", "inline constexpr std::size_t kCharacters = 0x14;", "inline constexpr std::size_t kCharacters = 0x10;")
h("a file is an object of the game's", "+ 0x20) != Address(ids::Lua::Handle)) {", "+ 0x20) == nullptr) {")
h("any value is an object", "if (p == nullptr || p->Type() != EType::Object || !Room(L, 4)) {", "if (p == nullptr || !Room(L, 4)) {")
h("an object is read with no room", "p->Type() != EType::Object || !Room(L, 4)) {", "p->Type() != EType::Object) {")
h("the object read is the last value", "    *L->m_pTop++ = *p;                                                      //", "    ++L->m_pTop;                                                      //")
h("a true is a number", "    if constexpr (std::is_same_v<T, bool>) {", "    if constexpr (false) {")
h("a null text is a text", "    if (pText == nullptr) {\n        return PushNil(L);\n    }\n", "    if (pText == nullptr) {\n        pText = \"\";\n    }\n")
h("a null object is of any class", 'pObject != nullptr ? "" : "GameBase", pObject);', '"", pObject);')
h("a pushed function has one of its own", "(L, pFunction, 0, pName, 1);", "(L, pFunction, 1, pName, 1);")
h("nil needs no room", "inline bool PushNil(State* L) noexcept {\n    if (!Room(L, 1)) {", "inline bool PushNil(State* L) noexcept {\n    if (false) {")
h("a number needs no room", "bool Push(State* L, T Value) noexcept {\n    if (!Room(L, 1)) {", "bool Push(State* L, T Value) noexcept {\n    if (false) {")
h("a global needs no room", "inline bool PushGlobal(State* L, const char* pName) {\n    if (!Room(L, 4)) {", "inline bool PushGlobal(State* L, const char* pName) {\n    if (false) {")
h("any pointer is true", "bool Push(State* L, T* pOther) = delete;", "bool Push(State*, T*) { return true; }", "does_not_compile")
h("a text is loaded with options of its own", "L, L->m_pGlobal + @OPTIONS@, pText", "L, L->m_pGlobal, pText")
h("a failed load is none", "pText, nSize, pName) == 0;", "pText, nSize, pName) != 2;")
h("a failed call is none", "(L, nArgs, nResults, 0) == 0;", "(L, nArgs, nResults, 0) != 1;")
h("a record's error reaches the mod", "    if (!Call(L, 2, 0)) {\n        Pop(L, 1);\n        return nullptr;\n    }\n", "    if (!Call(L, 2, 0)) {\n        return nullptr;\n    }\n")
h("a record is of the first category", "pDatabase != nullptr ? pDatabase->Find(aKey[1]) : nullptr;", "pDatabase != nullptr ? pDatabase->m_pCategories : nullptr;")
h("the database is always loaded", "pDatabase != nullptr ? pDatabase->Find", "true ? pDatabase->Find")
h("a record is read with no room", "p->Type() != EType::Struct) || !Room(L, 8)) {", "p->Type() != EType::Struct)) {")
h("a text that ran keeps the old error", "    if (pError != nullptr && nRoom != 0) {\n", "    if (pError != nullptr && nRoom != 0 && !bRan) {\n")
h("an error of no room is written", "    if (pError != nullptr && nRoom != 0) {\n", "    if (pError != nullptr) {\n")
h("an error is written past its room", "std::strlen(pWhy) < nRoom ? std::strlen(pWhy) : nRoom - 1;", "std::strlen(pWhy);")
h("an error is always a text", '        pWhy = pWhy != nullptr ? pWhy : "an error that is no text";\n', "")
h("a text's error stays on the stack", "    L->m_pTop = L->m_pBase + nBefore;\n    return bRan;\n", "    return bRan;\n")
h("a class that is not there is called", "    if (TypeOf(L, -1) != EType::Table || !Room(L, static", "    if (!Room(L, static")
h("a call needs no room", "    if (TypeOf(L, -1) != EType::Table || !Room(L, static_cast<int32>(sizeof...(Args)) + 8)) {", "    if (TypeOf(L, -1) != EType::Table) {")
h("a library's function is called on nothing", "        *L->m_pTop++ = *lua::At(L, nTable);\n", "        PushNil(L);\n")
h("a method is called on its class", "    if (pSelf != nullptr) {\n        lua::Push(L, pSelf);", "    if (false) {\n        lua::Push(L, pSelf);")
h("the table stays below the results", "    --L->m_pTop;\n    return bRan;\n", "    return bRan;\n")
h("the stack stays where it was", "    const bool bRan = lua::Call(L, 1 + static_cast<int32>(sizeof...(Args)), nResults);\n    Value* pTable = L->m_pBase + (nTable - 1);  ",
  "    Value* pTable = L->m_pBase + (nTable - 1);\n    const bool bRan = lua::Call(L, 1 + static_cast<int32>(sizeof...(Args)), nResults);  ")
h("a function is called on no object", "    if (pObject == nullptr) {\n        Push(L,", "    if (false) {\n        Push(L,")
h("a library stays on the stack", "(L, pLibrary, aAll);\n    L->m_pTop = L->m_pBase + nBefore;\n", "(L, pLibrary, aAll);\n    static_cast<void>(nBefore);\n")
h("a library's functions have no end", "    Entry aAll[N + 1] = {};\n    for (std::size_t i = 0; i < N; ++i) {\n", "    Entry aAll[N + 1] = {};\n    aAll[N] = aEntries[0];\n    for (std::size_t i = 0; i < N; ++i) {\n")

# -- the example mod (lua_mod.cpp) and the game's thread (game_thread.hpp)
R, U = "each_time_it_is_saved", "scripts_update"
m("a number is written as C++ writes it", MOD, '            g_Log << std::format("{}", lua::ToNumber(L, i));\n', "            g_Log << lua::ToNumber(L, i);\n", R)
m("None is nil", MOD, 'lua::TypeOf(L, i) == lua::EType::Object ? "None" : "?"', '"?"', R)
m("a record has a name", MOD, 'g_Log << "  " << (pRecord != nullptr ? pRecord : "?") << "\\n";', 'g_Log << "  " << (pRecord != nullptr ? pRecord : "") << "\\n";', R)
m("a list has no result", MOD, "    lua::Push(L, pCategory != nullptr ? pCategory->m_nRecords : 0);\n    return 1;\n", "    return 0;\n", R)
m("a script that fails is silent", MOD, '        Report("lua_mod.lua failed", aError);\n', "", R)
m("a file runs each time", MOD, "    s_nSaved = nSaved;\n", "", R)
m("an editor's mark is Lua", MOD, "        sText.erase(0, 3); ", "        sText.erase(0, 0); ", R)
m("the update outlives its script", MOD, '    char aError[512];\n    lua::Run(L, "Mod.Update = nil");\n', "    char aError[512];\n", U)
m("an update that fails is called again", MOD, '        lua::Pop(L, 1);\n        lua::Run(L, "Mod.Update = nil");\n', "        lua::Pop(L, 1);\n", U)
m("an update's error stays on the stack", MOD, '        lua::Pop(L, 1);\n        lua::Run(L, "Mod.Update = nil");\n', '        lua::Run(L, "Mod.Update = nil");\n', R)
m("a new Lua of the game's is the old one", MOD, "    const bool bNewState = L != s_pState;\n", "    const bool bNewState = s_pState == nullptr;\n", U)
m("a new Lua knows the script", MOD, "    Script(L, bNewState);\n", "    Script(L, false);\n", U)
m("a mod runs in any program", MOD, "    if (!sow::Init(GetModuleHandleW(nullptr))) {\n", "    if (!sow::Init(GetModuleHandleW(nullptr)) && false) {\n", "no_known_build")
m("any message is the mod's", GT, "Message.hwnd == nullptr && Message.message == s_nMessage", "Message.hwnd == nullptr", R)
m("the game sees the mod's message", GT, "            Message.message = WM_NULL;          // the game need not see it\n", "", R)
m("the work is asked for once", GT, "            s_bAsked = false;\n        }\n        return CallNextHookEx", "        }\n        return CallNextHookEx", U)
m("a window that is gone is there", GT, "        if (!IsWindow(m_hWnd) && !Enter()) {\n", "        if (m_hWnd == nullptr && !Enter()) {\n", U)
m("a window that is not seen is the game's", GT, "IsWindowVisible(hWnd) && ", "", R)
m("an overlay is the game's window", GT, " && (GetWindowLongPtrW(hWnd, GWL_EXSTYLE) & WS_EX_LAYERED) == 0\n", "\n", R)
m("any window is large enough", GT, "        LONG nArea = 320 * 200 - 1; ", "        LONG nArea = -1; ", R)

# -- the sample and the committed header
m("a sample calls what is not there", "examples/lua_mod/lua_mod.lua", "local Player = System:GetPlayer()", "local Player = System:GetPlayers()", "sample_calls")

# -- the definitions (luameta.py)
A, G, C, N, V, F = "function_takes", "function_gives", "record_that_is_given", "nothing_is_known", "builds_that_differ", "test_the_files"


def d(label, old, new, select):
    m(label, LM, old, new, select, TM)


d("a class's prefix is part of an argument's name", "(DB(?=[A-Z])|C(?=[A-Z][a-z]))", "(DB(?=[A-Z]))", "names_of_arguments")
d("any C is a prefix", "C(?=[A-Z][a-z])", "C(?=[A-Z])", "names_of_arguments or function_takes")
d("two arguments have one name", 'f"{n}{seen[n]}" if count[n] > 1 else n', "n", "names_of_arguments")
d("a record of any category has the first's table", 'return "|".join(self.tables.get(category, ())) or RECORD', 'return (self.tables.get(category) or [RECORD])[0]', A)
d("a class the game does not register is a type", "c_type.endswith(\"*\") and c_type[:-1] in self.classes:", "c_type.endswith(\"*\"):", A)
d("a call's parameter says nothing of the argument", "            kind = self.of_c(shown.pop()) if len(shown) == 1 else \"any\"\n", "            pass\n", A)
d("a float that is dropped is not used", ' and kind != "number"            #', "            #", A)
d("an argument that is dropped is used", 'a["status"] == "discarded" and', "False and", A)
d("nothing is called with a colon", 'args[0][1]["status"] in HERE', 'args[0][1]["status"] == "self"', A)
d("a member is its own class's alone", '            cls = self.classes[cls]["base"]\n', '            cls = ""\n', C)
d("any object's member is self's", '        while at.get("owner") == "self" and', "        while", C)
d("a null record is a record", '            if value.get("from") == "constant":\n                return "none"\n', '            if value.get("from") == "constant":\n                return RECORD\n', C)
d("a function's records are any", 'self.of_c("db::Record*", said[1:-1]) if', 'self.of_c("db::Record*") if', C)
d("a function's records are of no struct", ' if said.startswith("[") else self.records(said)', "", C)
d("a list is an object", '        if p.get("form") == "list":\n            return LIST\n', "", G)
d("a whole number is any", '"integer" if (value.get("conv") or ("",))[-1] == "i2f" else', "", G)
d("a constant is any number", '"whole" if isinstance(value.get("value"), int) else "number"', '"number"', G)
d("a constant beside a number says something", '(set() if kinds & {"integer", "number"} else {"integer"})', '{"integer"}', G)
d("None is another class", "        if len(kinds) == 2 and named and", "        if False and", G)
d("what is not known is left out", '        if None in kinds or not kinds:\n            return "any"\n', "        kinds -= {None}\n", G)
d("two classes are the wider one", 'sorted(named if named and named <= set(self.classes) else kinds))', "sorted(kinds))", G)
d("one with no row takes nothing", 'return ["---What it takes and gives is not known.", "---@param ... any", "---@return any", f"function {cls}:{member}(...) end"]', 'return [f"function {cls}:{member}() end"]', N)
d("a handler has one name", '        same = self.by_handler.get(self.classes[cls]["functions"][member], name)\n', "        same = name\n", N)
d("the others are not looked up", ', **d["lua"].get("others", {})}', "}", N)
d("a function whose count is not known takes nothing", "        if row is None or row.get(\"lua_args\") is None and not row[\"args\"]:\n", "        if row is None:\n", N)
d("builds that differ are refused nothing", "        if any(s is None or", "        if False and any(s is None or", V)
d("the first build decides", 'a if all(s[1][n] == a for s in said) else ("any", False)', "a", V)
d("the first build's results decide", 'r if all(s[2][n] == r for s in said) else "any"', "r", V)
d("a library has a None", "        out += [] if library else [f\"---@field None", "        out += [f\"---@field None", F)
d("a class has no base", '(f" : {row[\'base\']}" if row["base"] else "")', '""', F)
d("a record's struct is not named", '(f" (C++: sow::db::{cpp})" if cpp else "")', '""', F)

# -- the IDs held to the exe (addresses.py)
R = "what_runs_lua"
m("the Lua has no IDs", AD, '    out.update(luadoc.ids(cat["lua"]) if cat.get("lua") else {})\n', "", R, TA)
m("a function of the Lua is a pointer", AD, ' or kind == "Lua" and name not in ("Game", "Handle"):', ":", R, TA)
m("the Lua's pointer is a function", AD, 'name not in ("Game", "Handle"):', 'name != "Handle":', R, TA)
m("a handle's table is a function", AD, 'name not in ("Game", "Handle"):', 'name != "Game":', R, TA)
m("a handle's table is any data", AD, 'elif kind == "VTable" or i == "Lua:Handle":', 'elif kind == "VTable":', R, TA)
m("the Lua's pointer lies anywhere", AD, 'elif kind in ("Global", "Lua", "Saved"):', 'elif kind in ("Global", "Saved"):', R, TA)

# -- two builds, the IDs, the report (luadoc.py, scriptapi.py, gamelua.py, addresses.py)
X, I = "difference_is_named", "address_ids"


def g(label, path, old, new, select):
    m(label, path, old, new, select, TG)


g("the options may differ", LD, '[k for k in ("options",) if a[k] != b[k]] + ', "", X)
g("the way to the state may differ", LD, 'for k in ("manager", "state") if', 'for k in ("manager",) if', X)
g("a function one build lacks is alike", LD, ' \\\n        + sorted(set(a["api"]) ^ set(b["api"]))', "", X)
g("a class's base may differ", LD, '{c: (r["base"], r["alias"], sorted(r["functions"]))', '{c: (r["alias"], sorted(r["functions"]))', X)
g("a class's functions may differ", LD, '{c: (r["base"], r["alias"], sorted(r["functions"]))', '{c: (r["base"], r["alias"])', X)
g("a class one build lacks is alike", LD, "for c in sorted(set(rows[0]) | set(rows[1])) if", "for c in sorted(set(rows[0]) & set(rows[1])) if", X)
g("the records may differ", LD, '{c for c, _n in set(a["records"].items()) ^ set(b["records"].items())} | ', "", X)
g("the global functions may differ", LD, ' | set(a["globals"]) ^ set(b["globals"]))', ")", X)
g("a call no run reached is alike", LD, '    differ += [f"{x} read on no run" for d in (a, b) for x in d["unread"]]\n', "", X)
g("the game's global has no ID", LD, ', "Lua:Game": doc["state"]["global"]', "", I)
g("a function only registered is found", SA, 'sorted(set(game) - set(ours))', "[]", "registered_and_found")
g("a function only found is registered", SA, 'sorted(set(ours) - set(game))', "[]", "registered_and_found")
g("another handler is the same", SA, "if ours[n] != game[n])", "if False)", "registered_and_found")
g("the last helper is the most used", GL, "        for h in helpers:\n", "        for h in reversed(helpers):\n", "most_used")
g("a helper that is missing is any", GL, '        raise GameLuaError(f"no handler has {what}")\n', "        return helpers[0]\n", "most_used")
g("two functions are one", GL, "    if len(those) != 1:\n        raise GameLuaError(f\"{len(those)} functions, not one", "    if not those:\n        raise GameLuaError(f\"{len(those)} functions, not one", "most_used")
