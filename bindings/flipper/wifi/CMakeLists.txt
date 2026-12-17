# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# QNative for Flipper Zero, the firmware of the WiFi board: it takes a circuit from the Flipper app over the UART and
# runs it on an IBM quantum computer (docs/site/runtimes/flipper.md).
#   idf.py set-target esp32s2 && idf.py build     the Flipper's WiFi Developer Board
#   idf.py set-target esp32 && idf.py build       an ESP32 board (ESP32-WROOM) on four wires
cmake_minimum_required(VERSION 3.16)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(qnative_flipper_wifi)
