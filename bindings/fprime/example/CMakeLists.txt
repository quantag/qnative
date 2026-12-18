# SPDX-License-Identifier: Apache-2.0
####
# QNativeDemo: an F Prime project with one deployment, the standard Linux one with the component QNative.Quantum
# added. F Prime itself is expected in lib/fprime (see ../README.md); QNative comes from the folder above, named in
# settings.ini as a library.
####

cmake_minimum_required(VERSION 3.24.2)
project(QNativeDemo C CXX)

include("${CMAKE_CURRENT_LIST_DIR}/lib/fprime/cmake/FPrime.cmake")
fprime_setup_included_code()

add_fprime_subdirectory("${CMAKE_CURRENT_LIST_DIR}/QNativeDemo")
