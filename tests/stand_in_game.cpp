// SPDX-License-Identifier: MIT
// A program a mod takes for the game (tests/test_example.py): its PE header says it is a build the SDK knows, and what a mod
// reads of the game lies where that build has it. It holds nothing of the game: the database is made up by
// tests/made_records.py, the player here. It has a window, whose thread takes its messages as a game's does.
//
//   stand_in_game <mod.dll> <its log> <TimeDateStamp> <SizeOfImage> <RVA of the database's global> <RVA of System::GetPlayer>
//                 <RVA of CPlayerObj's record> <RVA of GameBase's> <a made-up database> <where it lies> <where to write it after>
//                 <RVA of the global that leads to the captains, or 0 for a game without any>
//
// All numbers are hexadecimal. It loads the mod first and gives it what the game would later have, one thing at a time,
// waiting each time for what the mod says of the last. 0 where it said all of it. It prints where the mod had the player put, and from which thread.

#include <windows.h>

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iterator>
#include <string>

#pragma comment(lib, "user32.lib")

static unsigned char g_aImage[0x7400000];         // the program reaches as far as the largest build does

static unsigned char* g_pBase = nullptr;
static const DWORD g_nThread = GetCurrentThreadId();        // the one that will have the window

template <class T>
static void Put(unsigned char* p, T Value) { std::memcpy(p, &Value, sizeof(T)); }

// The place at an RVA, checked to lie in what nothing else of this program uses.
static unsigned char* At(const char* pRva) {
    unsigned char* p = g_pBase + std::strtoull(pRva, nullptr, 16);
    if (p < g_aImage || p + 0x40 > g_aImage + sizeof(g_aImage)) {
        std::printf("%s lies outside the made-up image\n", pRva);
        std::exit(2);
    }
    return p;
}

static std::string Read(const char* pFile, std::ios::openmode nHow = std::ios::in) {
    std::ifstream File(pFile, nHow);
    return std::string(std::istreambuf_iterator<char>(File), {});
}

// Lets the window's thread, this one, take its messages for a while.
static void Wait(int nMilliseconds) {
    for (const ULONGLONG nEnd = GetTickCount64() + static_cast<ULONGLONG>(nMilliseconds); GetTickCount64() < nEnd; Sleep(5)) {
        for (MSG Message; PeekMessageW(&Message, nullptr, 0, 0, PM_REMOVE);) {
            DispatchMessageW(&Message);
        }
    }
}

// What the player's class has in slot 0x6E.
static void TeleportToPoint(unsigned char* pPlayer, float x, float y, float z) {
    std::printf("put at %g %g %g by %s thread\n", x, y, z, g_nThread == GetCurrentThreadId() ? "the game's" : "another");
    const float afPos[3] = {x, y, z};
    std::memcpy(pPlayer + 0xAC, afPos, sizeof(afPos));
}

// Waits until the mod's log holds a line, and says whether it held it already.
static bool Said(const char* pLog, const char* pLine) {
    for (int i = 0; i < 600; ++i, Wait(50)) {
        if (Read(pLog).find(pLine) != std::string::npos) {
            return i == 0;
        }
    }
    std::printf("the mod never said \"%s\"\n%s", pLine, Read(pLog).c_str());
    std::exit(3);
}

int main(int nArgs, char** a) {
    if (nArgs != 13) {
        return 1;
    }
    const char* const pLog = a[2];
    g_pBase = reinterpret_cast<unsigned char*>(GetModuleHandleW(nullptr));
    auto* pHeader = reinterpret_cast<IMAGE_NT_HEADERS64*>(g_pBase + reinterpret_cast<IMAGE_DOS_HEADER*>(g_pBase)->e_lfanew);
    DWORD nOld = 0;
    VirtualProtect(pHeader, sizeof(*pHeader), PAGE_READWRITE, &nOld);
    pHeader->FileHeader.TimeDateStamp = std::strtoul(a[3], nullptr, 16);
    pHeader->OptionalHeader.SizeOfImage = std::strtoul(a[4], nullptr, 16);
    if (std::strcmp(a[5], "0") == 0) {            // no build the SDK knows
        LoadLibraryA(a[1]);
        Said(pLog, "does not know");
        return 0;
    }

    // what System::GetPlayer is: mov rax, [s_pPlayer]; ret
    static unsigned char* s_pPlayer = nullptr;
    unsigned char* pCode = At(a[6]);
    VirtualProtect(pCode, 16, PAGE_EXECUTE_READWRITE, &nOld);
    Put<std::uint16_t>(pCode, 0xA148);
    Put(pCode + 2, &s_pPlayer);
    pCode[10] = 0xC3;

    // the records of two classes, and an object of each: +0x78 leads to its class info, which leads to the record
    static unsigned char s_aPlayer[0x4000], s_aOther[0x4000], s_aCombat[0x1000];
    static void* s_apTable[0x100] = {};
    s_apTable[0x6E] = reinterpret_cast<void*>(&TeleportToPoint);
    Put(s_aPlayer, &s_apTable[0]);
    static unsigned char* s_apInfo[2] = {At(a[7]), At(a[8])};
    Put(s_apInfo[0], "CPlayerObj");
    Put(s_apInfo[0] + 8, s_apInfo[1]);
    Put(s_apInfo[1], "GameBase");
    Put(s_aPlayer + 0x78, &s_apInfo[0]);
    Put(s_aOther + 0x78, &s_apInfo[1]);
    const float afPos[3] = {10.5f, 20.25f, -3.0f};
    std::memcpy(s_aPlayer + 0xAC, afPos, sizeof(afPos));
    Put(s_aPlayer + 0x26A8, &s_aCombat[0]);
    Put(s_aCombat + 0x428, 1000.0f);
    Put(s_aCombat + 0x42C, 812.5f);

    // the captains: the global leads to an object that has their manager at +0x6C68, the manager to two pools of 0xC0 bytes;
    // the first has two captains, and a place with none between them. They are of the second of its two factions (0x290 bytes
    // each), whose record is the first bytes of s_aFaction; the second captain, the third in its list, is the first one's boss
    static unsigned char s_aRoot[0x7000], s_aMgr[0x300], s_aPools[2 * 0xC0], s_aCaptains[2][0x600], s_aTribe[0x28], s_aFactions[2 * 0x290], s_aFaction[0x28];
    static unsigned char* s_apCaptains[3] = {s_aCaptains[0], nullptr, s_aCaptains[1]};
    s_aTribe[1] = 2;                              // a record that has a name
    Put(s_aTribe + 0x20, "Machine");
    std::memcpy(s_aCaptains[0] + 0x498, "Ratbag", 7);
    Put(s_aCaptains[0] + 0x4B8, 12);
    Put(s_aCaptains[0] + 0x328, &s_aTribe[0]);
    std::memset(s_aCaptains[1] + 0x498, 'x', 0x20);  // a name as long as its place, with no zero behind it
    Put(s_aCaptains[1] + 0x4B8, 0x01010105);
    Put(s_aCaptains[0] + 0x508, 1ull << 27);         // the player's
    Put(s_aCaptains[1] + 0x508, 1ull << 2 | 1ull << 26 | 1ull << 28);   // dead, and flags the mod does not ask for
    Put(s_aPools + 8 + 0x18, &s_apCaptains[0]);
    Put(s_aPools + 8 + 0x20, &s_apCaptains[3]);
    Put(s_aMgr + 0x68, &s_aPools[0]);
    Put(s_aMgr + 0x70, 2);
    Put(s_aMgr + 0x98, &s_aFactions[0]);
    Put(s_aMgr + 0xA0, 2);
    Put(s_aFactions + 0x290, &s_aFaction[0]);
    Put(s_aFactions + 0x290 + 0x28, &s_aPools[8]);
    Put(s_aCaptains[0] + 0x2C8, &s_aFaction[0]);
    Put(s_aCaptains[0] + 0x2D0, 2);
    Put(s_aCaptains[1] + 0x2C8, &s_aFaction[0]);
    Put(s_aCaptains[1] + 0x2D0, 0xFFFFFFFF);         // serves no one
    Put(s_aRoot + 0x6C68, &s_aMgr[0]);
    if (std::strcmp(a[12], "0") != 0) {
        Put(At(a[12]), &s_aRoot[0]);
    }

    const std::string sMade = Read(a[9], std::ios::binary);
    auto* pWanted = reinterpret_cast<void*>(static_cast<std::uintptr_t>(std::strtoull(a[10], nullptr, 16)));
    auto* pMade = static_cast<char*>(VirtualAlloc(pWanted, sMade.size(), MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE));
    if (pMade != pWanted) {
        return 4;
    }

    // seen by Windows, but by no one: it lies outside the screen, and never takes the keyboard
    WNDCLASSW Class{};
    Class.lpfnWndProc = DefWindowProcW;
    Class.hInstance = GetModuleHandleW(nullptr);
    Class.lpszClassName = L"stand_in_game";
    RegisterClassW(&Class);
    ShowWindow(CreateWindowExW(WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW, Class.lpszClassName, L"", WS_POPUP, -30000, -30000, 640, 480, nullptr, nullptr, Class.hInstance, nullptr),
               SW_SHOWNOACTIVATE);

    if (LoadLibraryA(a[1]) == nullptr) {
        std::printf("the mod does not load: %lu\n", GetLastError());
        return 5;
    }
    Said(pLog, "build: ");
    Wait(1500);                                   // the mod asks once a second: it must find nothing, twice
    static char s_aEmpty[0x100] = {};             // a database that is there, with nothing in it yet
    Put(At(a[5]), &s_aEmpty[0]);
    Wait(1500);
    if (Read(pLog).find("database: ") != std::string::npos) {
        return 6;
    }
    std::memcpy(pMade, sMade.data(), sMade.size());
    Put(At(a[5]), pMade);
    if (Said(pLog, "player movement ")) {
        return 7;
    }
    Wait(1500);
    if (Read(pLog).find("player at ") != std::string::npos || Read(pLog).find("no player") != std::string::npos) {
        return 8;
    }
    s_pPlayer = s_aOther;
    Said(pLog, "no player now, but GameBase");
    s_pPlayer = nullptr;
    Said(pLog, "no player now, but nothing");
    s_pPlayer = s_aPlayer;
    Said(pLog, "player at ");
    Put(s_aPlayer + 0x26A8, nullptr);             // a player with no combat state
    Said(pLog, "-3\n");                           // said without a health after it
    Said(pLog, "done");
    std::ofstream(a[11], std::ios::binary).write(pMade, static_cast<std::streamsize>(sMade.size()));
    return 0;
}
