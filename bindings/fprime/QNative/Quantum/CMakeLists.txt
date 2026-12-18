# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# QNative.Quantum: quantum circuits computed on board by the QNative library (lib/<system>/libqnative.a, built,
# without sources). The library is picked by the processor the project is built for; QNATIVE_LIBRARY names another
# (-DQNATIVE_LIBRARY=/path/to/libqnative.a).
set(QNATIVE_ROOT "${CMAKE_CURRENT_LIST_DIR}/..")
if(NOT QNATIVE_LIBRARY)
    if(NOT CMAKE_SYSTEM_NAME STREQUAL "Linux")
        message(FATAL_ERROR "QNative for F Prime has libraries for Linux (x86-64 and AArch64), not for ${CMAKE_SYSTEM_NAME}")
    endif()
    if(CMAKE_SYSTEM_PROCESSOR MATCHES "^(x86_64|amd64|AMD64)$")
        set(QNATIVE_LIBRARY "${QNATIVE_ROOT}/lib/linux-x86_64/libqnative.a")
    elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "^(aarch64|arm64)$")
        set(QNATIVE_LIBRARY "${QNATIVE_ROOT}/lib/linux-aarch64/libqnative.a")
    else()
        message(FATAL_ERROR "QNative for F Prime has no library for the processor ${CMAKE_SYSTEM_PROCESSOR}")
    endif()
endif()
if(NOT EXISTS "${QNATIVE_LIBRARY}")
    message(FATAL_ERROR "QNative for F Prime: ${QNATIVE_LIBRARY} is not there")
endif()

if(NOT TARGET qnative)
    add_library(qnative STATIC IMPORTED GLOBAL)
    set_target_properties(qnative PROPERTIES
        IMPORTED_LOCATION "${QNATIVE_LIBRARY}"
        INTERFACE_INCLUDE_DIRECTORIES "${QNATIVE_ROOT}/include"
        INTERFACE_LINK_LIBRARIES "m")
endif()

register_fprime_module(
    AUTOCODER_INPUTS
        "${CMAKE_CURRENT_LIST_DIR}/Quantum.fpp"
    SOURCES
        "${CMAKE_CURRENT_LIST_DIR}/Quantum.cpp"
    DEPENDS
        qnative
)
