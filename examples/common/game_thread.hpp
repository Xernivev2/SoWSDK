// SPDX-License-Identifier: MIT
// Runs a function of a mod's on the thread that has the game's window: the thread the game itself runs on. What changes the
// game, or calls its functions, belongs there: from a thread of the mod's own it would happen in the middle of what the game does.
//
// Nothing of the game is patched. Windows calls a hook (WH_GETMESSAGE) each time that thread takes a message, which it does
// between two frames, and the mod sends it a message of its own.
//
//     GameThread Game(&Work);          // on the mod's thread, once: Work is a plain function
//     Game.Ask();                      // Work runs once, soon
#pragma once

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <atomic>
#include <utility>

class GameThread {
public:
    explicit GameThread(void (*pWork)()) noexcept {
        s_pWork = pWork;
        s_nMessage = RegisterWindowMessageW(L"SoWSDK.GameThread");
    }
    GameThread(const GameThread&) = delete;
    GameThread& operator=(const GameThread&) = delete;
    ~GameThread() { Leave(); }

    // Has the function run once on the game's thread. False where the game has no window yet, or has not come to the last one.
    bool Ask() noexcept {
        if (!IsWindow(m_hWnd) && !Enter()) {
            return false;
        }
        if (s_bAsked.exchange(true)) {
            return false;
        }
        if (PostThreadMessageW(m_nThread, s_nMessage, 0, 0)) {
            return true;
        }
        s_bAsked = false;
        return false;
    }

private:
    struct Best {
        HWND hWnd = nullptr;
        LONG nArea = 320 * 200 - 1;             // a smaller window is no game's
    };

    static BOOL CALLBACK OnWindow(HWND hWnd, LPARAM pBest) noexcept {
        auto& Found = *reinterpret_cast<Best*>(pBest);
        DWORD nProcess = 0;
        RECT Client{};
        GetWindowThreadProcessId(hWnd, &nProcess);
        // the largest window of this process that is seen, but for the overlays that lie over a game
        if (nProcess == GetCurrentProcessId() && IsWindowVisible(hWnd) && (GetWindowLongPtrW(hWnd, GWL_EXSTYLE) & WS_EX_LAYERED) == 0
            && GetClientRect(hWnd, &Client) && Client.right * Client.bottom > Found.nArea) {
            Found = {hWnd, Client.right * Client.bottom};
        }
        return TRUE;
    }

    static LRESULT CALLBACK OnMessage(int nCode, WPARAM nHow, LPARAM pMessage) noexcept {
        auto& Message = *reinterpret_cast<MSG*>(pMessage);
        if (nCode == HC_ACTION && nHow == PM_REMOVE && Message.hwnd == nullptr && Message.message == s_nMessage) {
            Message.message = WM_NULL;          // the game need not see it
            s_pWork();
            s_bAsked = false;
        }
        return CallNextHookEx(nullptr, nCode, nHow, pMessage);
    }

    bool Enter() noexcept {
        Leave();                                // the game makes its window anew when its settings change
        Best Found;
        EnumWindows(OnWindow, reinterpret_cast<LPARAM>(&Found));
        if (Found.hWnd == nullptr) {
            return false;
        }
        m_nThread = GetWindowThreadProcessId(Found.hWnd, nullptr);
        m_hHook = SetWindowsHookExW(WH_GETMESSAGE, OnMessage, nullptr, m_nThread);
        m_hWnd = m_hHook != nullptr ? Found.hWnd : nullptr;
        return m_hHook != nullptr;
    }

    void Leave() noexcept {
        if (m_hHook != nullptr) {
            UnhookWindowsHookEx(std::exchange(m_hHook, nullptr));
            s_bAsked = false;                   // a message on its way finds no hook, and does nothing
        }
        m_hWnd = nullptr;
    }

    HWND  m_hWnd = nullptr;
    HHOOK m_hHook = nullptr;
    DWORD m_nThread = 0;

    static inline void (*s_pWork)() = nullptr;
    static inline UINT s_nMessage = 0;
    static inline std::atomic<bool> s_bAsked = false;
};
