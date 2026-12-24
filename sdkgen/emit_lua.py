# SPDX-License-Identifier: MIT
"""include/sow/lua.hpp (roadmap 3.22): the game's own Lua, for a mod: run a text, call a script function, give scripts a C++ function.

Written where every build's lua.json has the same way from the global to the Lua state and the same functions (`agreed`)."""

from __future__ import annotations

from typing import Dict, Optional

from . import luadoc

NEEDS = ("Load", "Call", "Register", "GetField", "ToText", "PushText", "PushFunction", "PushObject", "PushRecord", "PopObject", "PopRecordKey")
TAGS = {"0": ("nil",), "1": ("boolean",), "2": ("userdata",), "3": ("number",), "4": ("string",), "5": ("table",), "7": ("userdata",),
        "8": ("thread",), "9": ("function",), "10": ("function",), "12": ("struct",)}      # what the header's EType says the exe's own table calls so


def agreed(cats: Dict[str, Dict]) -> Optional[Dict]:
    """The offsets the header takes, where every build has a lua.json, all agree and the Lua's tags are those the header names; None otherwise."""
    docs = [c.get("lua") for _b, c in sorted(cats.items())]
    if not docs or not all(docs) or any(luadoc.compare(docs[0], d)["differ"] for d in docs[1:]) or any(set(NEEDS) - set(d["api"]) for d in docs):
        return None
    for c in cats.values():
        names = c["lua_helpers"]["type_names"]["by_tag"]
        if any(names.get(t) not in said for t, said in TAGS.items()) or c["lua_helpers"]["lua_state"] != {"top": "0x48", "slot_size": 16}:
            return None
    return {"options": docs[0]["options"], "manager": docs[0]["state"]["manager"], "state": docs[0]["state"]["state"],
            "classes": sum(r["alias"] is not None for r in docs[0]["classes"].values()), "functions": len(luadoc.functions(docs[0]))}


def lua_hpp(at: Dict, banner: str) -> str:
    out = banner.rstrip("\n") + TEXT
    for k, v in at.items():
        out = out.replace(f"@{k.upper()}@", f"0x{int(v, 16):X}" if isinstance(v, str) else f"{v:,}")
    return out


TEXT = r"""
#pragma once

#include <cstddef>
#include <cstring>
#include <type_traits>

#include "sow/address.hpp"
#include "sow/classes/GameBase.hpp"
#include "sow/db/record.hpp"

// The game's own Lua (roadmap 3.22). The game runs its scripts in one Lua state, and its compiler is in the exe: a mod can
// hand it a text. @CLASSES@ script classes and @FUNCTIONS@ functions are there for it, and 200 tables of the database's
// records (lua/library/ lists them all). Call sow::Init once, and
// on the game's own thread:
//
//     char aError[512];
//     if (auto* L = sow::lua::Get()) {
//         sow::lua::Run(L, "System:GetPlayer():SetVisible(false)", "my_mod", aError, sizeof(aError));
//     }
//
// or a function by its name, with C++ values:
//
//     if (sow::lua::CallLibrary(L, 1, "System", "GetPlayer")) {
//         sow::GameBase* pPlayer = sow::lua::ToObject(L, -1);
//     }
//     sow::lua::Pop(L, 1);             // the result, or the error's text
//
// WHAT A SCRIPT SHOULD KNOW
//   - Every function takes what it is called on first: call a library with a colon too (System:GetPlayer()).
//   - An object that is not there is GameBase.None, or its own class's None, and never nil.
//   - A number is a float of 4 bytes: whole numbers are exact up to 16,777,216.
//   - A list (WBLinkedList) counts from 0: List:Size(), List:At(0), for i, Object in WBObjectPair(List) do ... end. It is good for one frame.
//   - The shipped game's GameConsole functions take their texts and show them nowhere: give scripts a function of your own (Register).
//
// THE THREAD. A Lua state belongs to one thread. Nothing here takes a lock: call it from the game's own thread, as
// examples/lua_mod does, never from one a mod starts.
//
// NOT YET RUN IN THE GAME: the way to the state is read by running the game's own code on an emulator, and the game's Lua
// itself has been run outside the game, with all of its classes registered.
namespace sow::lua {

// The type of a value, by the number the exe's own table of their names has for it.
enum class EType : uint32 {
    None = 0xFFFFFFFF, Nil = 0, Boolean = 1, LightUserdata = 2, Number = 3, String = 4, Table = 5, Object = 7, Thread = 8,
    LuaFunction = 9, CFunction = 10, UInt64 = 11, Struct = 12
};

// A place of the stack.
struct Value {
    uint32 m_nTag;
    uint32 m_nUnk04;
    union {
        int32       m_nBool;
        float       m_fNumber;
        const char* m_pString;          // the string's object: its characters begin kCharacters bytes on
        void*       m_pObject;
    };

    EType Type() const noexcept { return static_cast<EType>(m_nTag & 0xF); }
};
static_assert(sizeof(Value) == 16 && offsetof(Value, m_pObject) == 8, "Value");

inline constexpr std::size_t kCharacters = 0x14;

struct State {
    State() = delete;
    State(const State&) = delete;
    State& operator=(const State&) = delete;

    uint8  m_aUnk0000[0x10];
    uint8* m_pGlobal;                   // what all the threads of one Lua share
    uint8  m_aUnk0018[0x30];
    Value* m_pTop;                      // the first free place
    Value* m_pBase;                     // the running function's first argument
    Value* m_pEnd;                      // the stack's end: a call makes it longer, a push does not
};
static_assert(offsetof(State, m_pGlobal) == 0x10 && offsetof(State, m_pTop) == 0x48 && offsetof(State, m_pEnd) == 0x58, "State");

// A C++ function scripts can call. Its arguments are 1, 2, ... (what it is called on first, where it is called with a
// colon); it pushes its results and returns how many. It must not let a C++ exception out.
using Function = int32 (*)(State* L);

struct Entry {
    const char* m_pName;
    Function    m_pFunction;
};

namespace detail {

inline constexpr int32 kGlobals = -10002;

template <class F>
F At(uint32 nId) {
    void* p = Address(nId);
    if (p == nullptr) {
        sow::detail::Unavailable(nId);
    }
    return reinterpret_cast<F>(p);
}

}  // namespace detail

// The game's Lua state; null before the game has made it (it does as it starts), and on an unknown build.
inline State* Get() noexcept {
    auto* const* ppGame = static_cast<uint8* const*>(Address(ids::Lua::Game));
    if (ppGame == nullptr || *ppGame == nullptr) {
        return nullptr;
    }
    uint8* pManager = *reinterpret_cast<uint8* const*>(*ppGame + @MANAGER@);
    return pManager != nullptr ? *reinterpret_cast<State* const*>(pManager + @STATE@) : nullptr;
}

// -- the stack ---------------------------------------------------------------------------------------------------------

// How many values the running function has: its arguments, and what it pushed.
inline int32 Count(const State* L) noexcept { return static_cast<int32>(L->m_pTop - L->m_pBase); }

// Whether n more values fit.
inline bool Room(const State* L, int32 n) noexcept { return L->m_pEnd - L->m_pTop >= n; }

inline void Pop(State* L, int32 n) noexcept { L->m_pTop -= n < Count(L) ? n : Count(L); }

// The value at 1, 2, ... from the first, or -1, -2, ... from the last; null where there is none.
inline const Value* At(const State* L, int32 i) noexcept {
    const Value* p = i > 0 ? L->m_pBase + (i - 1) : L->m_pTop + i;
    return i != 0 && p >= L->m_pBase && p < L->m_pTop ? p : nullptr;
}

inline EType TypeOf(const State* L, int32 i) noexcept {
    const Value* p = At(L, i);
    return p != nullptr ? p->Type() : EType::None;
}

// -- values of a script's, for C++ -----------------------------------------------------------------------------------------

// Lua's own rule: everything is true but nil and false.
inline bool ToBool(const State* L, int32 i) noexcept {
    const Value* p = At(L, i);
    return p != nullptr && p->Type() != EType::Nil && (p->Type() != EType::Boolean || p->m_nBool != 0);
}

// The number there, or fOtherwise where it is none (a text that spells a number is none).
inline float ToNumber(const State* L, int32 i, float fOtherwise = 0.0f) noexcept {
    const Value* p = At(L, i);
    return p != nullptr && p->Type() == EType::Number ? p->m_fNumber : fOtherwise;
}

// The text there, or null where it is none. It is Lua's: copy it before the value leaves the stack.
inline const char* ToText(const State* L, int32 i) noexcept {
    const Value* p = At(L, i);
    return p != nullptr && p->Type() == EType::String ? p->m_pString + kCharacters : nullptr;
}

// The object there; null where it is none, is a class's None, or no longer exists.
inline GameBase* ToObject(State* L, int32 i) {
    const Value* p = At(L, i);
    if (p == nullptr || p->Type() != EType::Object || !Room(L, 4)) {
        return nullptr;
    }
    if (*reinterpret_cast<void* const*>(static_cast<const uint8*>(p->m_pObject) + 0x20) != Address(ids::Lua::Handle)) {
        return nullptr;                                                     // a userdata of Lua's own: a file
    }
    *L->m_pTop++ = *p;                                                      // the game's own function takes it off the top
    return detail::At<GameBase* (*)(State*)>(ids::Lua::PopObject)(L);
}

// -- values of C++, for a script: each pushes one, and returns false where the stack is full -----------------------------------

inline bool PushNil(State* L) noexcept {
    if (!Room(L, 1)) {
        return false;
    }
    L->m_pTop->m_nTag = static_cast<uint32>(EType::Nil);
    L->m_pTop++->m_pObject = nullptr;
    return true;
}

// A bool, or a number of any type, as Lua's float.
template <class T, std::enable_if_t<std::is_arithmetic_v<T>, int> = 0>
bool Push(State* L, T Value) noexcept {
    if (!Room(L, 1)) {
        return false;
    }
    if constexpr (std::is_same_v<T, bool>) {
        L->m_pTop->m_nTag = static_cast<uint32>(EType::Boolean);
        L->m_pTop->m_nBool = Value ? 1 : 0;
    } else {
        L->m_pTop->m_nTag = static_cast<uint32>(EType::Number);
        L->m_pTop->m_fNumber = static_cast<float>(Value);
    }
    ++L->m_pTop;
    return true;
}

// A text, which Lua copies; null is nil.
inline bool Push(State* L, const char* pText) {
    if (pText == nullptr) {
        return PushNil(L);
    }
    if (!Room(L, 1)) {
        return false;
    }
    detail::At<void (*)(State*, const char*)>(ids::Lua::PushText)(L, pText);
    return true;
}

// An object of the game's, as the script class nearest to its own; null is GameBase.None.
inline bool Push(State* L, BaseClass* pObject) {
    if (!Room(L, 4)) {
        return false;
    }
    detail::At<int32 (*)(State*, const char*, BaseClass*)>(ids::Lua::PushObject)(L, pObject != nullptr ? "" : "GameBase", pObject);
    return true;
}

// A record of the database.
inline bool Push(State* L, const db::Record* pRecord) {
    if (!Room(L, 4)) {
        return false;
    }
    detail::At<void (*)(State*, const db::Record*)>(ids::Lua::PushRecord)(L, pRecord);
    return true;
}

// A C++ function, for a script to call or to keep. pName is what errors call it, and must stay where it is.
inline bool Push(State* L, Function pFunction, const char* pName = "a C++ function") {
    if (!Room(L, 4)) {
        return false;
    }
    detail::At<void (*)(State*, Function, int32, const char*, int32)>(ids::Lua::PushFunction)(L, pFunction, 0, pName, 1);
    return true;
}

// Any other pointer would become `true`: include the header of its class.
template <class T, std::enable_if_t<!std::is_function_v<T> && !std::is_convertible_v<T*, BaseClass*> && !std::is_convertible_v<T*, const db::Record*> &&
                                        !std::is_convertible_v<T*, const char*>, int> = 0>
bool Push(State* L, T* pOther) = delete;

// -- running it ----------------------------------------------------------------------------------------------------------------

// Pushes what the global of this name holds: nil where there is none.
inline bool PushGlobal(State* L, const char* pName) {
    if (!Room(L, 4)) {
        return false;
    }
    detail::At<void (*)(State*, int32, const char*)>(ids::Lua::GetField)(L, detail::kGlobals, pName);
    return true;
}

// Compiles a text and pushes it as a function, or pushes the error's text and returns false. pName is what errors call it.
inline bool Load(State* L, const char* pText, std::size_t nSize, const char* pName) {
    return detail::At<int32 (*)(State*, void*, const char*, uint64, const char*)>(ids::Lua::Load)(
               L, L->m_pGlobal + @OPTIONS@, pText, nSize, pName) == 0;
}

// Calls the function that lies below its nArgs arguments. They leave the stack; its results take their place, nResults of
// them (-1: as many as it returns). Where it fails, one value does, the error's text, and the answer is false.
inline bool Call(State* L, int32 nArgs, int32 nResults) {
    return detail::At<int32 (*)(State*, int32, int32, int32)>(ids::Lua::Call)(L, nArgs, nResults, 0) == 0;
}

namespace detail {

// Called with a record's reference and the place for its key: the game's own function raises a Lua error where it is no reference.
inline int32 TakeKey(State* L) {
    auto* pKey = static_cast<uint32*>(L->m_pBase[1].m_pObject);
    L->m_pTop = L->m_pBase + 1;
    At<void (*)(uint32*, State*)>(ids::Lua::PopRecordKey)(pKey, L);
    return 0;
}

}  // namespace detail

// The record of the database there; null where it is none, is a class's None, or the game has not loaded its category.
inline db::Record* ToRecord(State* L, int32 i) {
    const Value* p = At(L, i);
    if (p == nullptr || (p->Type() != EType::Table && p->Type() != EType::Struct) || !Room(L, 8)) {
        return nullptr;
    }
    const Value Reference = *p;
    uint32 aKey[2] = {};                                                    // the hashes of its name and of its category's
    Push(L, &detail::TakeKey, "ToRecord");
    *L->m_pTop++ = Reference;
    L->m_pTop->m_nTag = static_cast<uint32>(EType::LightUserdata);
    L->m_pTop++->m_pObject = aKey;
    if (!Call(L, 2, 0)) {
        Pop(L, 1);
        return nullptr;
    }
    const db::Database* pDatabase = db::Get();
    const db::Category* pCategory = pDatabase != nullptr ? pDatabase->Find(aKey[1]) : nullptr;      // None's hashes are 0: no category's
    return pCategory != nullptr ? pCategory->Find(aKey[0]) : nullptr;
}

// Compiles and runs a text, and leaves the stack as it was. pError then has why it failed, cut to nRoom bytes: "" where it ran.
inline bool Run(State* L, const char* pText, const char* pName = "mod", char* pError = nullptr, std::size_t nRoom = 0) {
    const int32 nBefore = Count(L);
    const bool bRan = Load(L, pText, std::strlen(pText), pName) && Call(L, 0, 0);
    if (pError != nullptr && nRoom != 0) {
        const char* pWhy = bRan ? "" : ToText(L, -1);
        pWhy = pWhy != nullptr ? pWhy : "an error that is no text";
        const std::size_t nLength = std::strlen(pWhy) < nRoom ? std::strlen(pWhy) : nRoom - 1;
        std::memcpy(pError, pWhy, nLength);
        pError[nLength] = '\0';
    }
    L->m_pTop = L->m_pBase + nBefore;
    return bRan;
}

namespace detail {

// Calls the function of this name that the table on the top holds, on the table itself or on pSelf. The table leaves the stack.
template <class... Args>
bool CallOf(State* L, int32 nResults, const char* pName, BaseClass* pSelf, Args... Arguments) {
    const int32 nTable = Count(L);
    if (TypeOf(L, -1) != EType::Table || !Room(L, static_cast<int32>(sizeof...(Args)) + 8)) {
        const char* pWhy = TypeOf(L, -1) != EType::Table ? "sow::lua: there is no such script class" : "sow::lua: the stack is full";
        Pop(L, 1);
        lua::Push(L, pWhy);
        return false;
    }
    At<void (*)(State*, int32, const char*)>(ids::Lua::GetField)(L, -1, pName);
    if (pSelf != nullptr) {
        lua::Push(L, pSelf);
    } else {
        *L->m_pTop++ = *lua::At(L, nTable);
    }
    (lua::Push(L, Arguments), ...);
    const bool bRan = lua::Call(L, 1 + static_cast<int32>(sizeof...(Args)), nResults);
    Value* pTable = L->m_pBase + (nTable - 1);                              // the call may have moved the stack
    std::memmove(pTable, pTable + 1, static_cast<std::size_t>(reinterpret_cast<uint8*>(L->m_pTop) - reinterpret_cast<uint8*>(pTable + 1)));
    --L->m_pTop;
    return bRan;
}

}  // namespace detail

// Calls a library's function: CallLibrary(L, 1, "Math", "GetRandomInt", 1, 6). Leaves nResults results, or the error's text
// and false (where not even that fits, nothing: Room).
template <class... Args>
bool CallLibrary(State* L, int32 nResults, const char* pLibrary, const char* pName, Args... Arguments) {
    return PushGlobal(L, pLibrary) && detail::CallOf(L, nResults, pName, nullptr, Arguments...);
}

// Calls a script class's function on an object: CallMethod(L, 1, "NPC", pNpc, "GetFollowers"). The class is the one that has the
// function, or one derived from it.
template <class... Args>
bool CallMethod(State* L, int32 nResults, const char* pClass, BaseClass* pObject, const char* pName, Args... Arguments) {
    if (pObject == nullptr) {
        Push(L, "sow::lua: a function called on no object");
        return false;
    }
    return PushGlobal(L, pClass) && detail::CallOf(L, nResults, pName, pObject, Arguments...);
}

// Gives scripts a library of C++ functions, as a global table (one that is there is added to):
//
//     static const sow::lua::Entry aEntries[] = { { "Log", &Log } };
//     sow::lua::Register(L, "MyMod", aEntries);        // a script: MyMod.Log("hello")
//
// The names and the functions must stay where they are as long as the game runs.
template <std::size_t N>
void Register(State* L, const char* pLibrary, const Entry (&aEntries)[N]) {
    Entry aAll[N + 1] = {};
    for (std::size_t i = 0; i < N; ++i) {
        aAll[i] = aEntries[i];
    }
    const int32 nBefore = Count(L);
    detail::At<void (*)(State*, const char*, const Entry*)>(ids::Lua::Register)(L, pLibrary, aAll);
    L->m_pTop = L->m_pBase + nBefore;
}

}  // namespace sow::lua
"""
