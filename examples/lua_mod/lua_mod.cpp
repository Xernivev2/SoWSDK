// SPDX-License-Identifier: MIT
// A mod in Lua: a DLL that runs lua_mod.lua, the file beside it, in the game's own Lua, and runs it again each time you
// save the file. No C++ is needed to change what it does.
//
// The script has the game's 130 script classes and what lua/library/ lists besides, and a table of this mod's:
//
//   Mod.Log(...)             writes a line to lua_mod.log, beside the DLL: texts, numbers, objects, records;
//   Mod.List("Quest/Quests") writes the names of all records of a category of the database there;
//   Mod.Update               if the script puts a function here, it is called ten times a second.
//
// Everything of the game's happens on the game's own thread (examples/common/game_thread.hpp).

#include "sow/sow.hpp"
#include "sow/lua.hpp"

#include "../common/game_thread.hpp"

#include <filesystem>
#include <format>
#include <fstream>
#include <iterator>
#include <string>
#include <system_error>

namespace {

namespace lua = sow::lua;

HMODULE       g_hThis = nullptr;
std::ofstream g_Log;                    // the game's thread's, once the mod's own has opened it

std::filesystem::path Beside(const wchar_t* pName) {
    std::wstring sPath(32768, L'\0');
    sPath.resize(GetModuleFileNameW(g_hThis, sPath.data(), static_cast<DWORD>(sPath.size())));
    return std::filesystem::path(sPath).replace_filename(pName);
}

// ---------------------------------------------------------------------------------------- what the mod adds to the game's Lua

sow::int32 Log(lua::State* L) {
    for (sow::int32 i = 1; i <= lua::Count(L); ++i) {
        g_Log << (i > 1 ? " " : "");
        if (const char* pText = lua::ToText(L, i)) {
            g_Log << pText;
        } else if (lua::TypeOf(L, i) == lua::EType::Number) {
            g_Log << std::format("{}", lua::ToNumber(L, i));
        } else if (lua::TypeOf(L, i) == lua::EType::Boolean) {
            g_Log << (lua::ToBool(L, i) ? "true" : "false");
        } else if (const char* pClass = sow::ClassName(lua::ToObject(L, i))) {
            g_Log << pClass;
        } else if (const sow::db::Record* pRecord = lua::ToRecord(L, i)) {
            g_Log << (pRecord->RecordName() != nullptr ? pRecord->RecordName() : "a record");
        } else {
            g_Log << (lua::TypeOf(L, i) == lua::EType::Nil ? "nil" : lua::TypeOf(L, i) == lua::EType::Object ? "None" : "?");
        }
    }
    g_Log << std::endl;
    return 0;                           // how many results the script gets
}

sow::int32 List(lua::State* L) {
    const char* pName = lua::ToText(L, 1);
    const sow::db::Database* pDatabase = sow::db::Get();
    const sow::db::Category* pCategory = pName != nullptr && pDatabase != nullptr ? pDatabase->Find(pName) : nullptr;
    for (sow::uint32 i = 0; pCategory != nullptr && i < pCategory->m_nRecords; ++i) {
        const char* pRecord = pCategory->m_pRecords[i].RecordName();
        g_Log << "  " << (pRecord != nullptr ? pRecord : "?") << "\n";
    }
    g_Log << (pName != nullptr ? pName : "?") << ": " << (pCategory != nullptr ? pCategory->m_nRecords : 0) << " records" << std::endl;
    lua::Push(L, pCategory != nullptr ? pCategory->m_nRecords : 0);
    return 1;
}

constexpr lua::Entry kFunctions[] = {{"Log", &Log}, {"List", &List}};

// ------------------------------------------------------------------------------------------------------- on the game's thread

void Report(const char* pWhat, const char* pError) { g_Log << pWhat << ": " << pError << std::endl; }

// Gives this Lua what the mod adds to it. Mod.Step calls the script's Mod.Update, where it has one.
bool Prepare(lua::State* L) {
    char aError[256];
    lua::Register(L, "Mod", kFunctions);
    const bool bDone = lua::Run(L, "function Mod.Step() if Mod.Update then Mod.Update() end end", "lua_mod", aError, sizeof(aError));
    if (!bDone) {
        Report("this Lua takes no mod", aError);
    }
    return bDone;
}

// Runs the file, where it was saved since the last time.
void Script(lua::State* L, bool bNewState) {
    static const std::filesystem::path s_File = Beside(L"lua_mod.lua");
    static std::filesystem::file_time_type s_nSaved;
    std::error_code Error;
    const auto nSaved = std::filesystem::last_write_time(s_File, Error);
    if (Error || (nSaved == s_nSaved && !bNewState)) {
        return;                         // there is none, or an editor has taken it away for a moment as it saves it
    }
    std::ifstream File(s_File, std::ios::binary);
    if (!File) {
        return;                         // still being written: the next time
    }
    std::string sText{std::istreambuf_iterator<char>(File), {}};
    s_nSaved = nSaved;
    if (sText.starts_with("\xEF\xBB\xBF")) {
        sText.erase(0, 3);              // a mark some editors write first, which Lua does not know
    }
    char aError[512];
    lua::Run(L, "Mod.Update = nil");
    if (lua::Run(L, sText.c_str(), "lua_mod.lua", aError, sizeof(aError))) {
        g_Log << "lua_mod.lua ran" << std::endl;
    } else {
        Report("lua_mod.lua failed", aError);
    }
}

void Work() {
    static lua::State* s_pState = nullptr;
    static bool s_bReady = false;
    lua::State* L = lua::Get();
    if (L == nullptr) {
        return;                         // the game has not made its Lua yet
    }
    const bool bNewState = L != s_pState;
    if (bNewState) {
        s_pState = L;
        s_bReady = Prepare(L);
    }
    if (!s_bReady) {
        return;
    }
    Script(L, bNewState);
    if (!lua::CallLibrary(L, 0, "Mod", "Step")) {
        const char* pWhy = lua::ToText(L, -1);
        Report("Mod.Update failed, and is not called again", pWhy != nullptr ? pWhy : "?");
        lua::Pop(L, 1);
        lua::Run(L, "Mod.Update = nil");
    }
}

// ----------------------------------------------------------------------------------------------------------- the mod's thread

DWORD WINAPI Run(void*) {
    g_Log.open(Beside(L"lua_mod.log"));
    if (!sow::Init(GetModuleHandleW(nullptr))) {
        g_Log << "a build of the game the SDK does not know" << std::endl;
        return 0;
    }
    g_Log << "build: " << sow::BuildName() << std::endl;
    for (GameThread Game(&Work);; Sleep(100)) {
        Game.Ask();
    }
}

}  // namespace

BOOL APIENTRY DllMain(HMODULE hThis, DWORD nReason, void*) {
    if (nReason == DLL_PROCESS_ATTACH) {
        g_hThis = hThis;
        DisableThreadLibraryCalls(hThis);
        if (HANDLE hThread = CreateThread(nullptr, 0, Run, nullptr, 0, nullptr)) {
            CloseHandle(hThread);
        }
    }
    return TRUE;
}
