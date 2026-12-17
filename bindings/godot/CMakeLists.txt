# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# QNative for Godot: the GDExtension library (src/qnative_godot.cpp, the core ../../qkernel/core/qnative_core.c, libqarm),
# built against godot-cpp. packaging/build_godot.py runs this for each platform and makes the addon.
#
#   cmake -S bindings/godot -B build -DGODOT_CPP=/path/to/godot-cpp -DCMAKE_BUILD_TYPE=Release
#   cmake --build build                    -> build/qnative.<platform>.<arch> (.so, .dll, .dylib)
#
# GODOT_CPP: a checkout of godot-cpp at godot-4.3-stable (the oldest Godot the addon is for; it loads in newer ones).
# QNATIVE_ARCH: the name of the architecture in the file's name (x86_64, arm64, universal); QNATIVE_PLATFORM: linux,
# windows, macos, android.
cmake_minimum_required(VERSION 3.16)
project(qnative_godot C CXX)

set(GODOT_CPP "" CACHE PATH "godot-cpp at godot-4.3-stable")
if(NOT EXISTS "${GODOT_CPP}/CMakeLists.txt")
  message(FATAL_ERROR "-DGODOT_CPP=/path/to/godot-cpp (git clone -b godot-4.3-stable https://github.com/godotengine/godot-cpp)")
endif()
set(QNATIVE_PLATFORM "" CACHE STRING "linux, windows, macos, android")
set(QNATIVE_ARCH "" CACHE STRING "x86_64, arm64, universal")
set(QN_RELEASE "" CACHE STRING "the QNative release (1.15.0), for QNATIVE's text")

set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(QARM_EXAMPLES OFF CACHE BOOL "" FORCE)
set(QARM_SHARED OFF CACHE BOOL "" FORCE)
set(QARM_OPENMP OFF CACHE BOOL "" FORCE)             # nothing for a game to ship beside the library
add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../../qkernel/libqarm libqarm)
add_subdirectory(${GODOT_CPP} godot-cpp)

add_library(qnative_godot SHARED src/qnative_godot.cpp ../../qkernel/core/qnative_core.c)
target_include_directories(qnative_godot PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../core)
target_link_libraries(qnative_godot PRIVATE godot::cpp qarm)
if(QN_RELEASE)
  target_compile_definitions(qnative_godot PRIVATE QN_RELEASE="${QN_RELEASE}")
endif()
set_target_properties(qnative_godot PROPERTIES
  OUTPUT_NAME "qnative.${QNATIVE_PLATFORM}.${QNATIVE_ARCH}"
  C_VISIBILITY_PRESET hidden CXX_VISIBILITY_PRESET hidden VISIBILITY_INLINES_HIDDEN ON)
if(MSVC)
  target_compile_options(qnative_godot PRIVATE /utf-8)
  target_compile_definitions(qnative_godot PRIVATE _CRT_SECURE_NO_WARNINGS)
elseif(NOT APPLE)
  target_link_options(qnative_godot PRIVATE -static-libstdc++ -static-libgcc -Wl,--exclude-libs,ALL -s)
endif()
if(ANDROID)
  target_link_options(qnative_godot PRIVATE -Wl,-z,max-page-size=16384)          # Android 15's 16 KB pages
endif()
