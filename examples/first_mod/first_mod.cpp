// SPDX-License-Identifier: MIT
// A first mod: a DLL that reads the running game through the SDK, and changes one number in its database.
//
// Any loader that loads a plain DLL into the game will do. DllMain only starts a thread, which writes what it finds to
// first_mod.log, beside the DLL:
//
//   1. which build of the game this is (sow::Init);
//   2. once the game has loaded its database, how much it holds, and the player's movement records;
//   3. the player's position and health, once there is a player;
//   4. the captains of the Nemesis System, with their level, their tribe and whom they serve.
//
// It changes the game only where a file first_mod.txt lies beside the DLL: the number in it (0.5 to 3) becomes the
// BaseSpeedMultiplier of the player's movement records. That changes what the game has loaded, not its files: it is gone
// the next time the game starts.

#include "sow/sow.hpp"
#include "sow/db/Client.hpp"
#include "sow/db/Faction.hpp"

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <string_view>
#include <utility>

namespace {

HMODULE g_hThis = nullptr;

std::filesystem::path Beside(const wchar_t* pName) {
    std::wstring sPath(32768, L'\0');
    sPath.resize(GetModuleFileNameW(g_hThis, sPath.data(), static_cast<DWORD>(sPath.size())));
    return std::filesystem::path(sPath).replace_filename(pName);
}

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

template <class F>
bool WaitFor(F Ready) {
    for (int i = 0; i < 20 * 60; ++i) {          // twenty minutes: a player reads the menus first
        if (Ready()) {
            return true;
        }
        Sleep(1000);
    }
    return false;
}

void Database(std::ofstream& Log) {
    sow::uint32 nRecords = 0, nTyped = 0;
    const sow::db::Database* pDatabase = sow::db::Get();
    for (sow::uint32 i = 0; i < pDatabase->m_nCategories; ++i) {
        nRecords += pDatabase->m_pCategories[i].m_nRecords;
        nTyped += pDatabase->m_pCategories[i].m_pType != nullptr ? pDatabase->m_pCategories[i].m_nRecords : 0;
    }
    Log << "database: " << pDatabase->m_nCategories << " categories, " << nRecords << " records, " << nTyped << " of a known type\n";

    float fSpeed = 0.0f;
    std::ifstream(Beside(L"first_mod.txt")) >> fSpeed;
    sow::db::ForEach<sow::db::Client_PlayerMovement>([&](sow::db::Client_PlayerMovement& Movement) {
        const char* pName = Movement.RecordName();
        Log << "player movement " << (pName != nullptr ? pName : "?") << ": speed " << Movement.GetBaseSpeedMultiplier()
            << ", fall damage from " << Movement.GetFallDamageMinHeight() << " to " << Movement.GetFallDamageMaxHeight();
        if (fSpeed >= 0.5f && fSpeed <= 3.0f) {
            Log << (Movement.SetBaseSpeedMultiplier(fSpeed) ? "; speed set to " : "; it has no speed to set to ") << fSpeed;
        }
        Log << std::endl;
    });
}

void Player(std::ofstream& Log) {
    // The game's own function, called from this thread: enough for a look, but a mod that does more should run on
    // the game's thread, from a function of the game it hooks. The player is asked for each time: a pointer kept
    // while a level loads leads to nothing.
    if (!WaitFor([] { return sow::script::System::GetPlayer() != nullptr; })) {
        Log << "no player" << std::endl;
        return;
    }
    for (int i = 0; i < 10; ++i, Sleep(1000)) {
        const sow::BaseClass* pObject = sow::script::System::GetPlayer();
        const auto* pPlayer = sow::Cast<sow::CPlayerObj>(pObject);          // null where it is no player, or none
        if (pPlayer == nullptr) {
            const char* pName = sow::ClassName(pObject);
            Log << "no player now, but " << (pName != nullptr ? pName : "nothing") << std::endl;
            continue;
        }
        Log << "player at " << pPlayer->m_vPos.x << ", " << pPlayer->m_vPos.y << ", " << pPlayer->m_vPos.z;
        if (const auto* pCombat = pPlayer->m_pCombat) {
            Log << ", health " << pCombat->m_fHealth << " of " << pCombat->m_fHealthMax;
        }
        Log << std::endl;
    }
}

// A captain's name lies in the object, in a place it may fill to the last byte.
std::string_view NameOf(const sow::saved::FactionMember* pMember) {
    return {pMember->m_szName, strnlen(pMember->m_szName, sizeof(pMember->m_szName))};
}

void Captains(std::ofstream& Log) {
    // Everyone the game remembers and saves lies in one of its pools. As with the player, this is a look from outside: the
    // game changes these lists as it runs.
    const sow::saved::FactionMgr* pMgr = sow::saved::GetFactionMgr();
    if (pMgr == nullptr) {
        Log << "no captains" << std::endl;
        return;
    }
    sow::uint32 nCaptains = 0;
    for (const auto& Pool : pMgr->m_aFactionPool) {
        for (const sow::saved::FactionMember* pMember : Pool.m_FactionPool.m_aFactionMember) {
            if (pMember == nullptr) {
                continue;
            }
            ++nCaptains;
            const char* pTribe = pMember->m_pTribe != nullptr ? pMember->m_pTribe->RecordName() : nullptr;
            Log << "captain " << NameOf(pMember) << ": level " << pMember->m_nXPLevel << ", tribe " << (pTribe != nullptr ? pTribe : "none");
            if (const sow::saved::FactionMember* pBoss = sow::saved::GetBoss(pMember)) {     // found as the game itself finds one
                Log << ", serves " << NameOf(pBoss);
            }
            Log << (pMember->HasFlag(sow::EFactionMemberFlags::IsDead) ? ", dead" : "")
                << (pMember->HasFlag(sow::EFactionMemberFlags::PlayerFollower) ? ", the player's" : "") << std::endl;
        }
    }
    Log << "captains: " << nCaptains << " in " << pMgr->m_aFactionPool.size() << " pools" << std::endl;
}

DWORD WINAPI Run(void*) {
    std::ofstream Log(Beside(L"first_mod.log"));
    if (!sow::Init(GetModuleHandleW(nullptr))) {
        Log << "a build of the game the SDK does not know" << std::endl;
        return 0;
    }
    Log << "build: " << sow::BuildName() << std::endl;
    if (WaitFor(Loaded)) {
        Database(Log);
        Player(Log);
        Captains(Log);
    }
    Log << "done" << std::endl;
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
