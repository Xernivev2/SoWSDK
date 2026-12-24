// SPDX-License-Identifier: MIT
// A made-up Lua for the tests of sow/lua.hpp and of examples/lua_mod: this program's PE header says it is a build the SDK knows, and
// at the addresses where that build has its Lua functions lie these. Nothing of the game is in it. They take and leave what the game's take and
// leave (docs/lua-internals.md), and are harder than those in one thing: every call moves the stack.
//
// Its "language" is a line each:
//   log <a> <b> ...          calls Mod.Log with these (a number, true, false, nil, object, none, record, table, or a text)
//   list <text>              calls Mod.List, and Mod.Log with its result
//   error <text>             fails with the text; "error" alone with a value that is no text
//   update <line>            makes the line what Mod.Update does
// and the two texts of Lua that the example mod itself runs. A text that begins with "?" does not compile.
#pragma once

#include <windows.h>

#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <sstream>
#include <string>
#include <vector>

#include "sow/sow.hpp"
#include "sow/lua.hpp"

namespace made {

namespace lua = sow::lua;

inline unsigned char g_aImage[0x7400000];         // the program reaches as far as the largest build does
inline unsigned char* g_pBase = nullptr;

inline unsigned char* At(std::uint64_t nRva) {
    unsigned char* p = g_pBase + nRva;
    if (p < g_aImage || p + 0x40 > g_aImage + sizeof(g_aImage)) {
        std::printf("%llx lies outside the made-up image\n", static_cast<unsigned long long>(nRva));
        std::exit(2);
    }
    return p;
}

template <class T>
void Put(void* p, T Value) { std::memcpy(p, &Value, sizeof(T)); }

// jmp [rip]; the address
inline void Jump(std::uint64_t nRva, void* pTo) {
    unsigned char* p = At(nRva);
    DWORD nOld = 0;
    VirtualProtect(p, 14, PAGE_EXECUTE_READWRITE, &nOld);
    Put<std::uint16_t>(p, 0x25FF);
    Put<std::uint32_t>(p + 2, 0);
    Put(p + 6, pTo);
}

inline void Header(unsigned long nStamp, unsigned long nSize) {
    g_pBase = reinterpret_cast<unsigned char*>(GetModuleHandleW(nullptr));
    auto* p = reinterpret_cast<IMAGE_NT_HEADERS64*>(g_pBase + reinterpret_cast<IMAGE_DOS_HEADER*>(g_pBase)->e_lfanew);
    DWORD nOld = 0;
    VirtualProtect(p, sizeof(*p), PAGE_READWRITE, &nOld);
    p->FileHeader.TimeDateStamp = nStamp;
    p->OptionalHeader.SizeOfImage = nSize;
}

// -- its values ----------------------------------------------------------------------------------------------------------

struct Table {
    std::map<std::string, lua::Value> Fields;
    const sow::db::Record* pRecord = nullptr;     // a reference to a record is a table too
};
struct Userdata {
    unsigned char a[0x20] = {};
    void* pHandle = nullptr;                      // the table of what it holds
    sow::BaseClass* pObject = nullptr;
};
struct Text {                                     // what a function compiled from a text is
    std::string sText, sName;
};
struct Compiled {
    lua::Function pFunction;
    const char* pName;
};
struct Failure {
    lua::Value Why;
};

inline std::map<std::string, lua::Value> g_Globals;
inline std::string g_sCalledFor;                  // the class the last object was pushed as
inline bool g_bOptions = true;                    // Load was always handed the state's own options
inline std::uint64_t g_nOptions = 0;

inline lua::Value Make(lua::EType nType, const void* p) {
    lua::Value v{};
    v.m_nTag = static_cast<sow::uint32>(nType) | 0xA0;       // the game's tags have other bits above the lowest four
    v.m_pObject = const_cast<void*>(p);
    return v;
}
constexpr std::size_t kText = 0x14;                                      // where the game's texts begin in their object (tests/test_lua_internals.py reads it in both exes)
inline lua::Value MakeText(const std::string& s) {
    auto* p = static_cast<char*>(std::calloc(1, kText + s.size() + 1));
    std::memcpy(p + kText, s.c_str(), s.size() + 1);
    return Make(lua::EType::String, p);
}
inline Table* TableOf(const lua::Value& v) { return static_cast<Table*>(v.m_pObject); }

// -- the functions the game's API has ----------------------------------------------------------------------------------------

inline void Push(lua::State* L, const lua::Value& v) {
    if (L->m_pTop >= L->m_pEnd) {
        std::printf("a push past the stack's end\n");
        std::exit(4);
    }
    *L->m_pTop++ = v;
}

inline void PushText(lua::State* L, const char* p) { Push(L, MakeText(p)); }

inline void GetField(lua::State* L, int i, const char* pName) {
    auto& Fields = i == -10002 ? g_Globals : TableOf(i < 0 ? L->m_pTop[i] : L->m_pBase[i - 1])->Fields;
    const auto it = Fields.find(pName);
    Push(L, it != Fields.end() ? it->second : Make(lua::EType::Nil, nullptr));
}

inline void PushFunction(lua::State* L, lua::Function p, int nUp, const char* pName, int nOne) {
    Push(L, nUp == 0 && nOne == 1 ? Make(lua::EType::CFunction, new Compiled{p, pName}) : Make(lua::EType::Nil, nullptr));
}

inline void Register(lua::State* L, const char* pName, const lua::Entry* p) {
    auto& v = g_Globals[pName];
    if (v.Type() != lua::EType::Table) {
        v = Make(lua::EType::Table, new Table);
    }
    for (; p->m_pName != nullptr; ++p) {
        TableOf(v)->Fields[p->m_pName] = Make(lua::EType::CFunction, new Compiled{p->m_pFunction, p->m_pName});
    }
    Push(L, v);
}

inline void PushObject(lua::State* L, const char* pClass, sow::BaseClass* pObject) {
    auto* p = new Userdata;
    p->pHandle = sow::Address(sow::ids::Lua::Handle);
    p->pObject = pObject;
    g_sCalledFor = pClass;
    Push(L, Make(lua::EType::Object, p));
}
inline sow::BaseClass* PopObject(lua::State* L) { return static_cast<Userdata*>((--L->m_pTop)->m_pObject)->pObject; }

inline void PushRecord(lua::State* L, const sow::db::Record* pRecord) {
    auto* p = new Table;
    static sow::uint32 s_aNone[16] = {};          // a null record's reference is a table as well: its hashes are 0
    p->pRecord = pRecord != nullptr ? pRecord : reinterpret_cast<const sow::db::Record*>(s_aNone);
    Push(L, Make(lua::EType::Table, p));
}
inline void PopRecordKey(sow::uint32* pKey, lua::State* L) {
    const lua::Value v = *--L->m_pTop;
    if (v.Type() != lua::EType::Table || TableOf(v)->pRecord == nullptr) {
        throw Failure{MakeText("no record")};
    }
    const sow::db::Record* p = TableOf(v)->pRecord;
    pKey[0] = p->m_nHash;
    pKey[1] = p->m_pCategory != nullptr ? p->m_pCategory->m_nHash : 0;
}

inline int Load(lua::State* L, void* pOptions, const char* pText, std::uint64_t nSize, const char* pName) {
    g_bOptions = g_bOptions && pOptions == L->m_pGlobal + g_nOptions;
    if (nSize != 0 && pText[0] == '?') {
        PushText(L, (std::string(pName) + ":1: no Lua").c_str());
        return 1;
    }
    Push(L, Make(lua::EType::LuaFunction, new Text{std::string(pText, static_cast<std::size_t>(nSize)), pName}));
    return 0;
}

int Call(lua::State* L, int nArgs, int nResults, int nHandler);

// what `log` and `list` hand on
inline sow::BaseClass* g_pObject = nullptr;
inline const sow::db::Record* g_pRecord = nullptr;

inline void PushWord(lua::State* L, const std::string& s) {
    char* pEnd = nullptr;
    const float f = std::strtof(s.c_str(), &pEnd);
    if (*pEnd == '\0' && !s.empty()) {
        lua::Value v = Make(lua::EType::Number, nullptr);
        v.m_fNumber = f;
        Push(L, v);
    } else if (s == "true" || s == "false") {
        lua::Value v = Make(lua::EType::Boolean, nullptr);
        v.m_nBool = s == "true";
        Push(L, v);
    } else if (s == "nil") {
        Push(L, Make(lua::EType::Nil, nullptr));
    } else if (s == "object" || s == "none") {
        PushObject(L, "", s == "object" ? g_pObject : nullptr);
    } else if (s == "record") {
        PushRecord(L, g_pRecord);
    } else if (s == "table") {
        Push(L, Make(lua::EType::Table, new Table));
    } else {
        PushText(L, s.c_str());
    }
}

inline void CallOf(lua::State* L, const char* pName, const std::vector<std::string>& Args, int nResults) {
    GetField(L, -10002, "Mod");
    GetField(L, -1, pName);
    L->m_pTop[-2] = L->m_pTop[-1];
    --L->m_pTop;
    for (const std::string& s : Args) {
        PushWord(L, s);
    }
    if (Call(L, static_cast<int>(Args.size()), nResults, 0) != 0) {
        throw Failure{*--L->m_pTop};
    }
}

inline void RunText(lua::State* L, const Text& What) {
    if (What.sText == "Mod.Update = nil") {
        TableOf(g_Globals.at("Mod"))->Fields.erase("Update");
        return;
    }
    if (What.sText == "function Mod.Step() if Mod.Update then Mod.Update() end end") {
        TableOf(g_Globals.at("Mod"))->Fields["Step"] = Make(lua::EType::LuaFunction, new Text{"step", What.sName});
        return;
    }
    std::istringstream Lines(What.sText);
    int nLine = 0;
    for (std::string sLine; std::getline(Lines, sLine);) {
        ++nLine;
        std::istringstream Words(sLine);
        std::string sFirst;
        Words >> sFirst;
        std::vector<std::string> Args;
        for (std::string s; Words >> s;) {
            Args.push_back(s);
        }
        if (sFirst == "log") {
            CallOf(L, "Log", Args, 0);
        } else if (sFirst == "list") {
            CallOf(L, "List", Args, 1);
            const lua::Value v = *--L->m_pTop;
            GetField(L, -10002, "Mod");
            GetField(L, -1, "Log");
            Push(L, v);
            Call(L, 1, 0, 0);
            --L->m_pTop;
        } else if (sFirst == "update") {
            TableOf(g_Globals.at("Mod"))->Fields["Update"] = Make(lua::EType::LuaFunction, new Text{sLine.substr(7), "Mod.Update"});
        } else if (sFirst == "step") {
            const auto& Fields = TableOf(g_Globals.at("Mod"))->Fields;
            if (const auto it = Fields.find("Update"); it != Fields.end()) {
                Push(L, it->second);
                if (Call(L, 0, 0, 0) != 0) {
                    throw Failure{*--L->m_pTop};
                }
            }
        } else if (sFirst == "error") {
            throw Failure{Args.empty() ? Make(lua::EType::Table, new Table) : MakeText(What.sName + ":" + std::to_string(nLine) + ": " + sLine.substr(6))};
        } else if (!sFirst.empty()) {
            throw Failure{MakeText(What.sName + ":" + std::to_string(nLine) + ": no such word: " + sFirst)};
        }
    }
}

inline std::size_t g_nRoom = 256;                 // how many places a stack has
constexpr std::size_t kBeyond = 8;                // and places past its end, which no one may write

inline lua::Value* NewStack() {
    auto* p = static_cast<lua::Value*>(std::calloc(g_nRoom + kBeyond, sizeof(lua::Value)));
    std::memset(p + g_nRoom, 0xCD, kBeyond * sizeof(lua::Value));
    return p;
}
inline bool Whole(const lua::State* L) {
    const auto* p = reinterpret_cast<const unsigned char*>(L->m_pEnd);
    return std::all_of(p, p + kBeyond * sizeof(lua::Value), [](unsigned char c) { return c == 0xCD; });
}
inline bool g_bWhole = true;                      // each stack was, when its values moved on

inline void Move(lua::State* L) {                 // the same values elsewhere; what a pointer kept to the old ones reads is no value
    g_bWhole = g_bWhole && Whole(L);
    lua::Value* p = NewStack();
    lua::Value* pOld = L->m_pEnd - g_nRoom;
    std::memcpy(p, pOld, g_nRoom * sizeof(lua::Value));
    std::memset(pOld, 0xEE, g_nRoom * sizeof(lua::Value));
    L->m_pTop = p + (L->m_pTop - pOld);
    L->m_pBase = p + (L->m_pBase - pOld);
    L->m_pEnd = p + g_nRoom;
}

inline int Call(lua::State* L, int nArgs, int nResults, int nHandler) {
    Move(L);
    const std::ptrdiff_t nBase = L->m_pBase - (L->m_pEnd - g_nRoom), nFunction = L->m_pTop - nArgs - 1 - (L->m_pEnd - g_nRoom);
    const auto Bottom = [&] { return L->m_pEnd - g_nRoom; };
    const lua::Value Called = Bottom()[nFunction];
    int nGot = 0;
    int nFailed = nHandler != 0;
    L->m_pBase = Bottom() + nFunction + 1;
    try {
        if (Called.Type() == lua::EType::CFunction) {
            nGot = static_cast<Compiled*>(Called.m_pObject)->pFunction(L);
        } else if (Called.Type() == lua::EType::LuaFunction) {
            RunText(L, *static_cast<Text*>(Called.m_pObject));
        } else {
            throw Failure{MakeText("function expected instead of nil")};
        }
        std::vector<lua::Value> Results(L->m_pTop - nGot, L->m_pTop);
        Results.resize(nResults >= 0 ? static_cast<std::size_t>(nResults) : Results.size(), Make(lua::EType::Nil, nullptr));
        L->m_pTop = Bottom() + nFunction;
        for (const lua::Value& v : Results) {
            *L->m_pTop++ = v;
        }
    } catch (const Failure& f) {
        nFailed = 2;
        L->m_pTop = Bottom() + nFunction;
        *L->m_pTop++ = f.Why;
    }
    L->m_pBase = Bottom() + nBase;
    return nFailed;
}

inline lua::State* NewState() {
    auto* L = static_cast<lua::State*>(std::calloc(1, 0x200));
    lua::Value* p = NewStack();
    L->m_pGlobal = static_cast<unsigned char*>(std::calloc(1, 0x1000));
    L->m_pBase = L->m_pTop = p + 1;
    L->m_pEnd = p + g_nRoom;
    g_Globals.clear();
    return L;
}

// Lays the functions where the build has them.
inline void Lay(std::uint64_t nOptions) {
    g_nOptions = nOptions;
    const auto Rva = [](sow::uint32 nId) { return static_cast<std::uint64_t>(static_cast<unsigned char*>(sow::Address(nId)) - g_pBase); };
    Jump(Rva(sow::ids::Lua::Load), reinterpret_cast<void*>(&Load));
    Jump(Rva(sow::ids::Lua::Call), reinterpret_cast<void*>(&Call));
    Jump(Rva(sow::ids::Lua::Register), reinterpret_cast<void*>(&Register));
    Jump(Rva(sow::ids::Lua::GetField), reinterpret_cast<void*>(&GetField));
    Jump(Rva(sow::ids::Lua::PushText), reinterpret_cast<void*>(&PushText));
    Jump(Rva(sow::ids::Lua::PushFunction), reinterpret_cast<void*>(&PushFunction));
    Jump(Rva(sow::ids::Lua::PushObject), reinterpret_cast<void*>(&PushObject));
    Jump(Rva(sow::ids::Lua::PopObject), reinterpret_cast<void*>(&PopObject));
    Jump(Rva(sow::ids::Lua::PushRecord), reinterpret_cast<void*>(&PushRecord));
    Jump(Rva(sow::ids::Lua::PopRecordKey), reinterpret_cast<void*>(&PopRecordKey));
}

// What leads to the state: a global, the manager in its object, the state in the manager. Null takes the state away.
inline void Lead(lua::State* L, std::uint64_t nManager, std::uint64_t nState, bool bManager = true) {
    static unsigned char s_aGame[0x8000], s_aManager[0x100];
    unsigned char* pGame = s_aGame;
    unsigned char* pManager = bManager ? s_aManager : nullptr;
    Put(s_aManager + nState, L);
    Put(s_aGame + nManager, pManager);
    Put(sow::Address(sow::ids::Lua::Game), pGame);
}

}  // namespace made
