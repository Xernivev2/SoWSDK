// SPDX-License-Identifier: MIT
// A program examples/lua_mod takes for the game (tests/test_lua_bridge.py): it has a build's header, a window, and the made-up Lua of
// made_lua.hpp, and does what the game does, one step at a time.
//
//   stand_in_lua <lua_mod.dll> <the mod's folder> <TimeDateStamp> <SizeOfImage> <the options' offset> <the manager's> <the state's>
//
// All numbers are hexadecimal. It prints what the log gained at each step; 0 where it came to the end.

#include "made_lua.hpp"

#include <filesystem>
#include <fstream>
#include <functional>
#include <iterator>
#include <thread>
#include <utility>

#pragma comment(lib, "user32.lib")

namespace lua = sow::lua;

static std::filesystem::path g_At;
static std::size_t g_nSeen = 0;
constexpr UINT kOwn = WM_APP + 1;       // a message of the game's own to its thread
static int g_nOwn = 0, g_nMods = 0;

static std::string Log() {
    std::ifstream File(g_At / "lua_mod.log", std::ios::binary);
    std::string s{std::istreambuf_iterator<char>(File), {}};
    std::erase(s, '\r');
    return s;
}

// Lets the window's thread take its messages until the log has a text it had not, or for a while where none is awaited.
static void Until(const char* pStep, const char* pText, int nMost = 20000) {
    static const UINT nMods = RegisterWindowMessageW(L"SoWSDK.GameThread");
    const ULONGLONG nEnd = GetTickCount64() + static_cast<ULONGLONG>(nMost);
    std::string s;
    do {
        for (MSG Message; PeekMessageW(&Message, nullptr, 0, 0, PM_REMOVE);) {
            g_nOwn += Message.message == kOwn && Message.hwnd == nullptr;
            g_nMods += Message.message == nMods && Message.hwnd == nullptr;
            DispatchMessageW(&Message);
        }
        Sleep(2);
        s = Log();
    } while (GetTickCount64() < nEnd && (pText == nullptr || s.find(pText, g_nSeen) == std::string::npos));
    std::printf("== %s\n%s", pStep, s.substr(g_nSeen).c_str());
    g_nSeen = s.size();
    if (pText != nullptr && s.find(pText) == std::string::npos) {
        std::printf("the mod never said \"%s\"\n", pText);
        std::fflush(stdout);
        std::exit(3);
    }
}

static void Save(const char* pText) {
    static int s_nTimes = 0;
    const std::filesystem::path File = g_At / "lua_mod.lua";
    std::ofstream(File, std::ios::binary) << pText;
    std::filesystem::last_write_time(File, std::filesystem::file_time_type::clock::now() + std::chrono::seconds(++s_nTimes));       // two saves within one tick of the clock
}

int main(int nArgs, char** a) {
    if (nArgs != 8) {
        return 1;
    }
    g_At = a[2];
    const auto Hex = [&](int i) { return std::strtoull(a[i], nullptr, 16); };
    made::Header(static_cast<unsigned long>(Hex(3)), static_cast<unsigned long>(Hex(4)));
    if (!sow::Init(GetModuleHandleW(nullptr))) {
        LoadLibraryA(a[1]);
        Until("no known build", "does not know");
        return 0;
    }
    made::Lay(Hex(5));

    // the class info of an object of a class, and a database with one category
    alignas(16) static unsigned char s_aPlayer[0x4000];
    static unsigned char* s_pRecord = static_cast<unsigned char*>(sow::Address(sow::ids::ClassDef::CPlayerObj));
    made::Put(s_pRecord, static_cast<const char*>("CPlayerObj"));
    made::Put(s_aPlayer + 0x78, &s_pRecord);
    made::g_pObject = reinterpret_cast<sow::BaseClass*>(s_aPlayer);
    alignas(8) static unsigned char s_aDatabase[sizeof(sow::db::Database)], s_aCategory[sizeof(sow::db::Category)], s_aRecords[2 * sizeof(sow::db::Record)];
    auto* pDatabase = reinterpret_cast<sow::db::Database*>(s_aDatabase);
    auto* pCategory = reinterpret_cast<sow::db::Category*>(s_aCategory);
    auto* pRecords = reinterpret_cast<sow::db::Record*>(s_aRecords);
    pDatabase->m_nCategories = 1;
    pDatabase->m_pCategories = pCategory;
    pCategory->m_pName = "Quest/Quests";
    pCategory->m_nHash = sow::db::HashName("Quest/Quests");
    pCategory->m_nRecords = 2;
    pCategory->m_pRecords = pRecords;
    for (int i = 0; i < 2; ++i) {
        pRecords[i].m_nFlags = i == 0 ? sow::db::Record::kNamed : 0;
        pRecords[i].m_pName = i == 0 ? "FirstQuest" : reinterpret_cast<const char*>(1);
        pRecords[i].m_nHash = 100u + i;
        pRecords[i].m_pCategory = pCategory;
    }
    made::g_pRecord = pRecords;
    made::Put(static_cast<unsigned char*>(sow::Address(sow::ids::Global::GameDatabase)), pDatabase);

    WNDCLASSW Class{};
    Class.lpfnWndProc = DefWindowProcW;
    Class.hInstance = GetModuleHandleW(nullptr);
    Class.lpszClassName = L"stand_in_lua";
    RegisterClassW(&Class);
    // seen by Windows, but by no one: it lies outside the screen, and never takes the keyboard
    const auto Window = [&](int nWidth, DWORD nStyle = 0, int nShow = SW_SHOWNOACTIVATE) {
        HWND hWnd = CreateWindowExW(WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | nStyle, Class.lpszClassName, L"", WS_POPUP, -30000, -30000, nWidth, 480, nullptr, nullptr, Class.hInstance, nullptr);
        ShowWindow(hWnd, nShow);
        return hWnd;
    };
    // windows that are not the game's, on a thread that takes no messages: a small one, one that is not shown and an overlay
    std::thread([&] {
        Window(100);
        Window(1000, 0, SW_HIDE);
        Window(1000, WS_EX_LAYERED);
        Sleep(INFINITE);
    }).detach();
    LoadLibraryA(a[1]);
    Until("no window", "build: ");
    Until("no window of the game's", nullptr, 400);
    HWND hFirst = Window(640);
    Until("no Lua", nullptr, 400);
    lua::State* L = made::NewState();
    made::Lead(L, Hex(6), Hex(7));
    Until("no file", nullptr, 400);
    Save("log 1 0.1 16777216 true false nil object none record table hello");
    Until("a file", "lua_mod.lua ran");
    PostThreadMessageW(GetCurrentThreadId(), kOwn, 0, 0);
    Until("not twice", nullptr, 400);
    Save("\xEF\xBB\xBFlist Quest/Quests\nlist Quest/None");
    Until("a list", "lua_mod.lua ran");
    Save("log begins\nerror it stops");
    Until("an error", "it stops");
    Save("?");
    Until("no Lua at all", "no Lua");
    Save("update log tick");
    Until("an update", "tick\ntick\ntick\n");
    Save("log quiet");
    Until("the update is gone", "lua_mod.lua ran");
    Until("and stays away", nullptr, 400);
    Save("update error it breaks");
    Until("an update that fails", "it breaks");
    Until("is not called again", nullptr, 400);
    DestroyWindow(hFirst);
    std::thread([&] {                               // the next one is another thread's, which has the game from here on
        Window(800);
        Save("log another window");
        Until("the game made its window anew", "lua_mod.lua ran");
        lua::State* pOld = std::exchange(L, made::NewState());
        made::Lead(L, Hex(6), Hex(7));
        Until("the game made its Lua anew", "lua_mod.lua ran");
        std::printf("== the stacks\n%d %d\n== the messages\n%d of its own, %d of the mod's\n", lua::Count(pOld), lua::Count(L), g_nOwn, g_nMods);
        std::fflush(stdout);
        TerminateProcess(GetCurrentProcess(), 0);  // the mod's thread runs on
    }).join();
    return 0;
}
