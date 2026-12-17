# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# The smallest QNative program for an ESP32:
#   idf.py set-target esp32 && idf.py -p PORT flash monitor          (or esp32s3, esp32c3)
cmake_minimum_required(VERSION 3.16)
set(EXTRA_COMPONENT_DIRS ${CMAKE_CURRENT_LIST_DIR}/../components)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(qnative_hello)
