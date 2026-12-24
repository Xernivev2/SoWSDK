// SPDX-License-Identifier: MIT
// Every function of sow/lua.hpp, over the made-up Lua of made_lua.hpp (tests/test_lua_bridge.py).
//
//   lua_bridge <TimeDateStamp> <SizeOfImage> <the options' offset> <the manager's> <the state's>
//
// All numbers are hexadecimal. It prints a line for each check that does not hold, and returns how many there are.

#include "made_lua.hpp"

#include "sow/classes/NPC.hpp"

namespace lua = sow::lua;
using lua::EType;

static int g_nBad = 0, g_nChecks = 0;
#define CHECK(...) do { ++g_nChecks; if (!(__VA_ARGS__)) { ++g_nBad; std::printf("line %d: %s\n", __LINE__, #__VA_ARGS__); } } while (0)

static int s_nArgs = 0;
static sow::int32 Twice(lua::State* L) {
    s_nArgs = lua::Count(L);
    lua::Push(L, 2 * lua::ToNumber(L, 1, -1.0f));
    lua::Push(L, "second");
    return 2;
}
static sow::int32 Fails(lua::State*) { throw made::Failure{made::MakeText("it fails")}; }
static const void* s_pSelf = nullptr;
static sow::int32 Self(lua::State* L) {
    s_pSelf = lua::TypeOf(L, 1) == EType::Object ? static_cast<const void*>(lua::ToObject(L, 1)) : lua::At(L, 1)->m_pObject;
    s_nArgs = lua::Count(L);
    lua::Push(L, lua::ToText(L, 2));
    return 1;
}
constexpr lua::Entry kFirst[] = {{"Twice", &Twice}, {"Fails", &Fails}};
constexpr lua::Entry kMore[] = {{"Self", &Self}};

int main(int nArgs, char** a) {
    if (nArgs != 6) {
        return 1000;
    }
    const auto Hex = [&](int i) { return std::strtoull(a[i], nullptr, 16); };
    CHECK(lua::Get() == nullptr);                                       // no build yet
    made::Header(static_cast<unsigned long>(Hex(1)), static_cast<unsigned long>(Hex(2)));
    CHECK(sow::Init(GetModuleHandleW(nullptr)));
    made::Lay(Hex(3));
    CHECK(lua::Get() == nullptr);                                       // the game has not begun
    made::Lead(nullptr, Hex(4), Hex(5), false);
    CHECK(lua::Get() == nullptr);                                       // it has, and what keeps its Lua is not there
    made::Lead(nullptr, Hex(4), Hex(5));
    CHECK(lua::Get() == nullptr);                                       // that is, and has no Lua
    lua::State* L = made::NewState();
    made::Lead(L, Hex(4), Hex(5));
    CHECK(lua::Get() == L);

    // values, there and back
    lua::Push(L, "below");                                              // the running function has a value of its own already
    CHECK(lua::Push(L, true) && lua::Push(L, 7) && lua::Push(L, 2.5) && lua::Push(L, "text") && lua::PushNil(L) && lua::Push(L, static_cast<const char*>(nullptr))
          && lua::Push(L, false) && lua::Push(L, 16777216u) && lua::Count(L) == 9);
    CHECK(lua::TypeOf(L, 2) == EType::Boolean && lua::TypeOf(L, 3) == EType::Number && lua::TypeOf(L, 5) == EType::String && lua::TypeOf(L, 6) == EType::Nil
          && lua::TypeOf(L, 7) == EType::Nil && lua::TypeOf(L, -2) == EType::Boolean && lua::TypeOf(L, 10) == EType::None);
    CHECK(lua::ToBool(L, 2) && !lua::ToBool(L, -2) && lua::ToBool(L, 3) && !lua::ToBool(L, 6) && !lua::ToBool(L, 99));
    CHECK(lua::ToNumber(L, 3) == 7 && lua::ToNumber(L, 4) == 2.5f && lua::ToNumber(L, -1) == 16777216.0f && lua::ToNumber(L, 5) == 0 && lua::ToNumber(L, 5, 9) == 9 && lua::ToNumber(L, 99, 9) == 9);
    CHECK(!std::strcmp(lua::ToText(L, 5), "text") && !std::strcmp(lua::ToText(L, 1), "below") && lua::ToText(L, 3) == nullptr && lua::ToText(L, 99) == nullptr);
    CHECK(lua::At(L, 1) == L->m_pBase && lua::At(L, -1) == L->m_pTop - 1 && lua::At(L, 9) == L->m_pTop - 1 && lua::At(L, -9) == L->m_pBase);
    CHECK(lua::At(L, 0) == nullptr && lua::At(L, 10) == nullptr && lua::At(L, -10) == nullptr);
    CHECK(lua::ToObject(L, 5) == nullptr && lua::ToObject(L, 3) == nullptr && lua::ToRecord(L, 5) == nullptr && lua::ToRecord(L, 3) == nullptr && lua::Count(L) == 9);
    lua::Pop(L, 8);
    CHECK(lua::Count(L) == 1);
    lua::Pop(L, 5);                                                     // no more than there is
    CHECK(lua::Count(L) == 0);
    lua::Push(L, "below");

    // texts that run, that do not compile, that fail
    char aError[64] = "old";
    CHECK(lua::Run(L, "", "mod", aError, sizeof(aError)) && aError[0] == '\0' && lua::Count(L) == 1 && made::g_bOptions);
    CHECK(!lua::Run(L, "?", "a mod", aError, sizeof(aError)) && !std::strcmp(aError, "a mod:1: no Lua") && lua::Count(L) == 1);
    CHECK(!lua::Run(L, "\nerror it stops", "a mod", aError, sizeof(aError)) && !std::strcmp(aError, "a mod:2: it stops") && lua::Count(L) == 1);
    CHECK(!lua::Run(L, "error", "a mod", aError, sizeof(aError)) && !std::strcmp(aError, "an error that is no text") && lua::Count(L) == 1);
    std::memset(aError, '#', sizeof(aError));
    CHECK(!lua::Run(L, "error it stops", "a mod", aError, 8) && !std::strcmp(aError, "a mod:1") && aError[8] == '#');
    CHECK(!lua::Run(L, "error it stops") && !lua::Run(L, "error it stops", "a mod", aError, 0) && aError[8] == '#');

    // C++ functions, by their library
    lua::Register(L, "Mine", kFirst);
    lua::Register(L, "Mine", kMore);
    CHECK(lua::Count(L) == 1 && lua::PushGlobal(L, "Mine") && lua::TypeOf(L, -1) == EType::Table);
    const void* pMine = lua::At(L, -1)->m_pObject;
    lua::Pop(L, 1);
    CHECK(lua::PushGlobal(L, "nothing") && lua::TypeOf(L, -1) == EType::Nil);
    lua::Pop(L, 1);
    CHECK(lua::CallLibrary(L, 1, "Mine", "Self", "hello") && lua::Count(L) == 2 && !std::strcmp(lua::ToText(L, -1), "hello") && s_pSelf == pMine && s_nArgs == 2);
    CHECK(!std::strcmp(lua::ToText(L, 1), "below"));
    lua::Pop(L, 1);
    CHECK(lua::CallLibrary(L, 0, "Mine", "Self", "hello", 1, true) && lua::Count(L) == 1 && s_nArgs == 4);
    CHECK(lua::CallLibrary(L, 2, "Mine", "Twice") && lua::Count(L) == 3 && lua::ToNumber(L, -2) == -2 && !std::strcmp(lua::ToText(L, -1), "second"));
    lua::Pop(L, 2);
    CHECK(lua::CallLibrary(L, -1, "Mine", "Twice") && lua::Count(L) == 3);
    lua::Pop(L, 2);
    CHECK(!lua::CallLibrary(L, 1, "Mine", "Fails", 1) && lua::Count(L) == 2 && !std::strcmp(lua::ToText(L, -1), "it fails"));
    lua::Pop(L, 1);
    CHECK(!lua::CallLibrary(L, 1, "Mine", "NoSuch") && lua::Count(L) == 2 && lua::TypeOf(L, -1) == EType::String);
    lua::Pop(L, 1);
    CHECK(!lua::CallLibrary(L, 1, "NoSuch", "Twice", 1) && lua::Count(L) == 2 && std::strstr(lua::ToText(L, -1), "no such script class") != nullptr);
    lua::Pop(L, 1);
    CHECK(lua::Push(L, &Twice, "mine") && lua::TypeOf(L, -1) == EType::CFunction && lua::Push(L, 21) && lua::Call(L, 1, 1) && lua::ToNumber(L, -1) == 42 && lua::Count(L) == 2);
    lua::Pop(L, 1);

    // objects
    alignas(16) static unsigned char s_aNpc[0x4000];
    auto* pNpc = reinterpret_cast<sow::NPC*>(s_aNpc);
    CHECK(lua::Push(L, pNpc) && made::g_sCalledFor.empty() && lua::TypeOf(L, -1) == EType::Object && lua::ToObject(L, -1) == pNpc && lua::Count(L) == 2);
    static_cast<made::Userdata*>(L->m_pTop[-1].m_pObject)->pHandle = s_aNpc;        // a userdata of Lua's own: a file
    CHECK(lua::ToObject(L, -1) == nullptr && lua::Count(L) == 2);
    lua::Pop(L, 1);
    CHECK(lua::Push(L, static_cast<sow::NPC*>(nullptr)) && made::g_sCalledFor == "GameBase" && lua::ToObject(L, -1) == nullptr);
    lua::Pop(L, 1);
    lua::Register(L, "NPC", kMore);
    CHECK(lua::CallMethod(L, 1, "NPC", pNpc, "Self", "to it") && s_pSelf == pNpc && s_nArgs == 2 && !std::strcmp(lua::ToText(L, -1), "to it") && lua::Count(L) == 2);
    lua::Pop(L, 1);
    CHECK(!lua::CallMethod(L, 1, "NPC", nullptr, "Self") && std::strstr(lua::ToText(L, -1), "no object") != nullptr && lua::Count(L) == 2);
    lua::Pop(L, 1);

    // records: two categories have one of the same name
    alignas(8) static unsigned char s_aDatabase[sizeof(sow::db::Database)], s_aCategories[2 * sizeof(sow::db::Category)], s_aRecords[2 * sizeof(sow::db::Record)];
    auto* pDatabase = reinterpret_cast<sow::db::Database*>(s_aDatabase);
    auto* pCategories = reinterpret_cast<sow::db::Category*>(s_aCategories);
    auto* pRecords = reinterpret_cast<sow::db::Record*>(s_aRecords);
    pDatabase->m_nCategories = 2;
    pDatabase->m_pCategories = pCategories;
    for (int i = 0; i < 2; ++i) {
        pCategories[i].m_pName = i == 0 ? "Quest/Quests" : "Combat/Buffs";
        pCategories[i].m_nHash = sow::db::HashName(pCategories[i].m_pName);
        pCategories[i].m_nRecords = 1;
        pCategories[i].m_pRecords = pRecords + i;
        pRecords[i].m_nHash = sow::db::HashName("One");
        pRecords[i].m_pCategory = pCategories + i;
    }
    CHECK(lua::Push(L, pRecords + 1) && lua::ToRecord(L, -1) == nullptr);           // the game has not loaded its database
    made::Put(static_cast<unsigned char*>(sow::Address(sow::ids::Global::GameDatabase)), pDatabase);
    CHECK(lua::ToRecord(L, -1) == pRecords + 1 && lua::Push(L, pRecords) && lua::ToRecord(L, -1) == pRecords && lua::ToRecord(L, -2) == pRecords + 1 && lua::Count(L) == 3);
    CHECK(lua::Push(L, static_cast<sow::db::Record*>(nullptr)) && lua::ToRecord(L, -1) == nullptr && lua::Count(L) == 4);
    CHECK(lua::PushGlobal(L, "Mine") && lua::ToRecord(L, -1) == nullptr && lua::Count(L) == 5);       // a table that is none: Lua's own error stays inside
    lua::Pop(L, 4);

    // a full stack
    int n = 0;
    while (lua::Push(L, 1)) {
        ++n;
    }
    CHECK(L->m_pTop == L->m_pEnd && !lua::Room(L, 1) && lua::Room(L, 0) && lua::Count(L) == n + 1);
    CHECK(!lua::Push(L, "x") && !lua::Push(L, true) && !lua::PushNil(L) && !lua::Push(L, pNpc) && !lua::Push(L, pRecords) && !lua::Push(L, &Twice) && !lua::PushGlobal(L, "Mine"));
    CHECK(!lua::CallLibrary(L, 1, "Mine", "Twice", 1) && !lua::CallMethod(L, 1, "NPC", pNpc, "Self") && lua::Count(L) == n + 1);
    lua::Pop(L, 4);                                                     // room for the table, not for the call
    CHECK(!lua::CallLibrary(L, 1, "Mine", "Twice", 1) && std::strstr(lua::ToText(L, -1), "the stack is full") != nullptr && lua::Count(L) == n - 2);
    L->m_pTop = L->m_pBase;
    CHECK(lua::Push(L, pNpc) && lua::Push(L, pRecords));
    while (lua::Push(L, 1)) {
    }
    CHECK(lua::ToObject(L, 1) == nullptr && lua::ToRecord(L, 2) == nullptr);        // they need some too
    CHECK(made::g_bWhole && made::Whole(L));                            // nothing was ever written past a stack's end
    std::printf("%d checks\n", g_nChecks);
    return g_nBad;
}
