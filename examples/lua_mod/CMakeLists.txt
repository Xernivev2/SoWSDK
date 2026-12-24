# SPDX-License-Identifier: MIT
# A mod in Lua with SoWSDK. Visual Studio opens this folder as it is; on a command line:
#   cmake -S examples/lua_mod -B build -A x64
#   cmake --build build --config Release
cmake_minimum_required(VERSION 3.21)
project(lua_mod LANGUAGES CXX)

if(NOT MSVC OR NOT CMAKE_SIZEOF_VOID_P EQUAL 8)
    message(FATAL_ERROR "the game is a 64-bit MSVC program: its headers need the same (-A x64)")
endif()

add_library(lua_mod SHARED lua_mod.cpp)
target_include_directories(lua_mod PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/../../include")
target_compile_features(lua_mod PRIVATE cxx_std_20)
target_compile_options(lua_mod PRIVATE /W4 /WX /permissive- /utf-8)
# the C++ runtime inside the DLL: it then needs no installed one
set_property(TARGET lua_mod PROPERTY MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
