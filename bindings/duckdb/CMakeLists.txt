# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# QNative for DuckDB: the extension "qnative" (SQL functions QRAND, QCOUNTS, QENERGY, QVQE, QEVOLVE, QAOA, ...) with
# libqarm linked into its library: the DuckDB adapter (qnative_duckdb.c) of the QNative functions
# (../../qkernel/core/qnative_core.c).
#   cmake -S bindings/duckdb -B build/duckdb -DCMAKE_BUILD_TYPE=Release && cmake --build build/duckdb
# builds the library (qnative.so, qnative.dylib, qnative.dll). DuckDB loads it once it has DuckDB's footer, which
# packaging/build_duckdb.py appends (qnative.duckdb_extension); that script does the whole build.
# Nothing of DuckDB is needed to build: the two headers of its C extension API are in duckdb_capi (DuckDB 1.2, the
# first stable one, so that the library serves DuckDB 1.2 and every later version). Linux, macOS, and Windows with
# Visual Studio.
cmake_minimum_required(VERSION 3.16)
project(qnative_duckdb C)

set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_C_VISIBILITY_PRESET hidden)                # only the extension's entry point is seen from outside
set(QARM_EXAMPLES OFF CACHE BOOL "" FORCE)
set(QARM_SHARED OFF CACHE BOOL "" FORCE)
set(QARM_OPENMP OFF CACHE BOOL "" FORCE)             # the host has its own threads, and may have its own OpenMP
add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../../qkernel/libqarm libqarm)

add_library(qnative_duckdb MODULE qnative_duckdb.c ../../qkernel/core/qnative_core.c)
target_include_directories(qnative_duckdb PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../core)
target_include_directories(qnative_duckdb SYSTEM PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/duckdb_capi)
target_compile_definitions(qnative_duckdb PRIVATE DUCKDB_EXTENSION_NAME=qnative
                           DUCKDB_EXTENSION_API_VERSION_MAJOR=1 DUCKDB_EXTENSION_API_VERSION_MINOR=2 DUCKDB_EXTENSION_API_VERSION_PATCH=0)
if(QN_RELEASE)
  target_compile_definitions(qnative_duckdb PRIVATE "QN_RELEASE=\"${QN_RELEASE}\"")
endif()
set_target_properties(qnative_duckdb PROPERTIES OUTPUT_NAME qnative PREFIX "" C_STANDARD 11)
target_link_libraries(qnative_duckdb PRIVATE qarm)
if(MSVC)
  target_compile_definitions(qnative_duckdb PRIVATE _CRT_SECURE_NO_WARNINGS)
elseif(APPLE)
  set_target_properties(qnative_duckdb PROPERTIES SUFFIX ".dylib")
else()
  find_package(Threads REQUIRED)
  target_link_libraries(qnative_duckdb PRIVATE Threads::Threads)
  target_link_options(qnative_duckdb PRIVATE -Wl,--no-undefined)   # a function the stable API has not is an error here
endif()
