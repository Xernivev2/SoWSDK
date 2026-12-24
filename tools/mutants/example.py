# SPDX-License-Identifier: MIT
"""Mutants for what class an object is (roadmap 4.2: tests/test_cast.py) and for the example mod (tests/test_example.py)."""

EC, MOD = "sdkgen/emit_cast.py", "examples/first_mod/first_mod.cpp"
_CAST, _EXAMPLE = ["tests/test_cast.py", "-k"], ["tests/test_example.py", "-k"]
_MATRIX, _CONTROL, _GAME = "asked_of_an_object_of_every_class", "control_what_no_object_can_be", "stand_in_for_the_game"

MUTANTS = [(f"cast: {label}", EC, old, new, [*_CAST, select], regenerate, None) for label, old, new, select, regenerate in [
    ("no class differing is no C++", "std::array<OtherBase, {len(other)}> kOtherBases = {{{{", "OtherBase kOtherBases[] = {{{{", "no_class_need_have_another_base", False),
    ("a class may lose its base", "    if any(base is None for _n, base in other):", "    if False:", "what_is_refused", False),
    ("every class has another base", "if classes[n][\"classdef_parent\"] != classes[n][\"parent\"]]", "if classes[n][\"parent\"]]", "test_the_text", False),
    ("the record's parent is the base", "if (pClass == Address(Row.m_nClass)) {", "if (pClass == nullptr) {", _MATRIX, True),
    ("an object's class is all it is", "p = detail::BaseOf(p)) {", "p = nullptr) {", _MATRIX, True),
    ("every object is a T", "        if (p == Address(detail::kClassDefOf<T>)) {", "        if (p != nullptr) {", _MATRIX, True),
    ("no object has a class", "pObject != nullptr ? pObject->m_pClassInfo : nullptr;", "pObject->m_pClassInfo;", _MATRIX, True),
    ("an object without class info has one", "return pInfo != nullptr ? *static_cast<const ClassDef* const*>(pInfo) : nullptr;", "return *static_cast<const ClassDef* const*>(pInfo);", _MATRIX, True),
    ("no object has a name", "return pClass != nullptr ? pClass->m_ClassName : nullptr;", "return pClass->m_ClassName;", _MATRIX, True),
    ("a cast asks nothing", "T* Cast(BaseClass* pObject) noexcept {\n    return IsA<T>(pObject) ?", "T* Cast(BaseClass* pObject) noexcept {\n    return pObject != nullptr ?", _MATRIX, True),
    ("a cast of what may not change asks nothing", "const T* Cast(const BaseClass* pObject) noexcept {\n    return IsA<T>(pObject) ?", "const T* Cast(const BaseClass* pObject) noexcept {\n    return pObject != nullptr ?", _MATRIX, True),
    ("any type may be asked for", "    static_assert(detail::kClassDefOf<T> != ids::kCount, \"no class of the engine's class list\");\n", "", _CONTROL, True),
    ("a class of another line may be asked for", "    static_assert(std::is_base_of_v<BaseClass, T>, \"a class outside BaseClass's line: its objects are no BaseClass\");\n", "", _CONTROL, True),
]] + [(f"example: {label}", MOD, old, new, [*_EXAMPLE, select], False, None) for label, old, new, select in [
    ("an empty database is loaded", "== nTyped && nTyped != 0;", "== nTyped;", _GAME),
    ("no number is a height", "if (fMeters >= 1.0f && fMeters <= 40.0f) {", "if (fMeters <= 40.0f) {", _GAME),
    ("any number is a height", "if (fMeters >= 1.0f && fMeters <= 40.0f) {", "if (fMeters >= 1.0f) {", _GAME),
    ("a unit is a meter", "vPos.y + 100.0f * fMeters", "vPos.y + fMeters", _GAME),
    ("the player is thrown at every look", "        if (!std::exchange(s_bThrown, true)) {\n", "        if (true) {\n", _GAME),
    ("the mod works on its own thread", "        Game.Ask();\n", "        Work();\n", _GAME),
    ("the work ends with the player", "        g_bDone = ++s_nStep == std::size(kSteps);\n", "        g_bDone = ++s_nStep == 2;\n", _GAME),
    ("one look at the player is enough", "    return ++s_nLooks == 10;\n", "    return ++s_nLooks == 1;\n", _GAME),
    ("whatever the game returns is the player", "sow::Cast<sow::CPlayerObj>(pObject)) {", "static_cast<sow::CPlayerObj*>(pObject)) {", _GAME),
    ("a player always fights", "if (const auto* pCombat = pPlayer->m_pCombat) {", "if (const auto* pCombat = pPlayer->m_pCombat; true) {", _GAME),
    ("a game without captains has some", "    if (pMgr == nullptr) {", "    if (false) {", _GAME),
    ("every place holds a captain", "            if (pMember == nullptr) {", "            if (false) {", _GAME),
    ("every captain has a tribe", "pMember->m_pTribe != nullptr ? pMember->m_pTribe->RecordName() : nullptr;", "pMember->m_pTribe->RecordName();", _GAME),
    ("a name ends with a zero", "    return {pMember->m_szName, strnlen(pMember->m_szName, sizeof(pMember->m_szName))};", "    return pMember->m_szName;", _GAME),
    ("no one serves a captain", "sow::saved::GetBoss(pMember)", "nullptr", _GAME),
    ("any build will do", "    if (!sow::Init(GetModuleHandleW(nullptr))) {", "    if (!sow::Init(GetModuleHandleW(nullptr)) && false) {", "no_known_build"),
]]
