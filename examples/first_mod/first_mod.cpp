// SPDX-License-Identifier: MIT
// A first mod: a DLL that reads the running game through the SDK, and calls one of its functions.
//
// Any loader that loads a plain DLL into the game will do. DllMain only starts a thread, which has the game's own thread do
// the work, once a second (examples/common/game_thread.hpp). What it finds goes to first_mod.log, beside the DLL:
//
//   1. which build of the game this is (sow::Init);
//   2. once the game has loaded its database, how much it holds, and the player's movement records;
//   3. the player's position and health, once there is a player;
//   4. the captains of the Nemesis System, with their level, their tribe and whom they serve.
//
// It changes the game only where a file first_mod.txt lies beside the DLL: the number in it (1 to 40) is how many meters it
// throws the player into the air, once.

#include "sow/sow.hpp"
#include "sow/db/Client.hpp"
#include "sow/db/Faction.hpp"

#include "../common/game_thread.hpp"

#include <atomic>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <string>
#include <string_view>
#include <utility>

namespace {

HMODULE           g_hThis = nullptr;
std::ofstream     g_Log;                // the game's thread's, once the mod's own has opened it
std::atomic<bool> g_bDone = false;

std::filesystem::path Beside(const wchar_t* pName) {
    std::wstring sPath(32768, L'\0');
    sPath.resize(GetModuleFileNameW(g_hThis, sPath.data(), static_cast<DWORD>(sPath.size())));
    return std::filesystem::path(sPath).replace_filename(pName);
}

// ---------------------------------------------------------------- on the game's thread, once a second: true once all is said

// Has the game loaded its database? Once it has, it gives each category, one after another, the type of its records: it is
// done where some have one, and no more than a second ago.
bool Loaded() {
    static sow::uint32 s_nBefore = 0;
    sow::uint32 nTyped = 0;
    const sow::db::Database* pDatabase = sow::db::Get();
    for (sow::uint32 i = 0; pDatabase != nullptr && i < pDatabase->m_nCategories; ++i) {
        nTyped += pDatabase->m_pCategories[i].m_pType != nullptr ? 1 : 0;
    }
    return std::exchange(s_nBefore, nTyped) == nTyped && nTyped != 0;
}

bool Database() {
    if (!Loaded()) {
        return false;
    }
    sow::uint32 nRecords = 0, nTyped = 0;
    const sow::db::Database* pDatabase = sow::db::Get();
    for (sow::uint32 i = 0; i < pDatabase->m_nCategories; ++i) {
        nRecords += pDatabase->m_pCategories[i].m_nRecords;
        nTyped += pDatabase->m_pCategories[i].m_pType != nullptr ? pDatabase->m_pCategories[i].m_nRecords : 0;
    }
    g_Log << "database: " << pDatabase->m_nCategories << " categories, " << nRecords << " records, " << nTyped << " of a known type\n";
    // a Set beside each Get changes what the game has loaded: Movement.SetFallDamageMinHeight(2000.0f)
    sow::db::ForEach<sow::db::Client_PlayerMovement>([](const sow::db::Client_PlayerMovement& Movement) {
        const char* pName = Movement.RecordName();
        g_Log << "player movement " << (pName != nullptr ? pName : "?") << ": fall damage from " << Movement.GetFallDamageMinHeight() << " to "
              << Movement.GetFallDamageMaxHeight() << std::endl;
    });
    return true;
}

// Throws the player into the air, where the file says how far. The game's unit is a centimeter, and y points up.
void Throw(sow::CPlayerObj* pPlayer) {
    float fMeters = 0.0f;
    std::ifstream(Beside(L"first_mod.txt")) >> fMeters;
    if (fMeters >= 1.0f && fMeters <= 40.0f) {
        const sow::LTVector vPos = pPlayer->m_vPos;
#pragma warning(suppress : 4996)                // what the function returns is not proven, and not used here
        pPlayer->TeleportToPoint(vPos.x, vPos.y + 100.0f * fMeters, vPos.z);
        g_Log << "thrown " << fMeters << " meters up" << std::endl;
    }
}

// Looks at the player ten times, once there is one. The player is asked for each time: a pointer kept while a level loads
// leads to nothing.
bool Player() {
    static int  s_nLooks = 0;
    static bool s_bThrown = false;
    sow::BaseClass* pObject = sow::script::System::GetPlayer();
    if (pObject == nullptr && s_nLooks == 0) {
        return false;
    }
    if (auto* pPlayer = sow::Cast<sow::CPlayerObj>(pObject)) {              // null where it is no player, or none
        g_Log << "player at " << pPlayer->m_vPos.x << ", " << pPlayer->m_vPos.y << ", " << pPlayer->m_vPos.z;
        if (const auto* pCombat = pPlayer->m_pCombat) {
            g_Log << ", health " << pCombat->m_fHealth << " of " << pCombat->m_fHealthMax;
        }
        g_Log << std::endl;
        if (!std::exchange(s_bThrown, true)) {
            Throw(pPlayer);
        }
    } else {
        const char* pName = sow::ClassName(pObject);
        g_Log << "no player now, but " << (pName != nullptr ? pName : "nothing") << std::endl;
    }
    return ++s_nLooks == 10;
}

// A captain's name lies in the object, in a place it may fill to the last byte. Its letters are Windows-1252's, not UTF-8.
std::string_view NameOf(const sow::saved::FactionMember* pMember) {
    return {pMember->m_szName, strnlen(pMember->m_szName, sizeof(pMember->m_szName))};
}

bool Captains() {
    // Everyone the game remembers and saves lies in one of its pools.
    const sow::saved::FactionMgr* pMgr = sow::saved::GetFactionMgr();
    if (pMgr == nullptr) {
        g_Log << "no captains" << std::endl;
        return true;
    }
    sow::uint32 nCaptains = 0;
    for (const auto& Pool : pMgr->m_aFactionPool) {
        for (const sow::saved::FactionMember* pMember : Pool.m_FactionPool.m_aFactionMember) {
            if (pMember == nullptr) {
                continue;
            }
            ++nCaptains;
            const char* pTribe = pMember->m_pTribe != nullptr ? pMember->m_pTribe->RecordName() : nullptr;
            g_Log << "captain " << NameOf(pMember) << ": level " << pMember->m_nXPLevel << ", tribe " << (pTribe != nullptr ? pTribe : "none");
            if (const sow::saved::FactionMember* pBoss = sow::saved::GetBoss(pMember)) {     // found as the game itself finds one
                g_Log << ", serves " << NameOf(pBoss);
            }
            g_Log << (pMember->HasFlag(sow::EFactionMemberFlags::IsDead) ? ", dead" : "")
                  << (pMember->HasFlag(sow::EFactionMemberFlags::PlayerFollower) ? ", the player's" : "") << std::endl;
        }
    }
    g_Log << "captains: " << nCaptains << " in " << pMgr->m_aFactionPool.size() << " pools" << std::endl;
    return true;
}

void Work() {
    static constexpr bool (*kSteps[])() = {&Database, &Player, &Captains};
    static std::size_t s_nStep = 0;
    if (s_nStep < std::size(kSteps) && kSteps[s_nStep]()) {
        g_bDone = ++s_nStep == std::size(kSteps);
    }
}

// ------------------------------------------------------------------------------------------------------- the mod's own thread

DWORD WINAPI Run(void*) {
    g_Log.open(Beside(L"first_mod.log"));
    if (!sow::Init(GetModuleHandleW(nullptr))) {
        g_Log << "a build of the game the SDK does not know" << std::endl;
        return 0;
    }
    g_Log << "build: " << sow::BuildName() << std::endl;
    for (GameThread Game(&Work); !g_bDone; Sleep(1000)) {
        Game.Ask();
    }
    g_Log << "done" << std::endl;
    return 0;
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
