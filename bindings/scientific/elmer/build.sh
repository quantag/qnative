#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# QNative for Elmer: builds QNative.so with Elmer's compiler wrapper elmerf90 into the folder of the example fin,
# where ElmerSolver finds it. QNATIVE is the folder qnative-scientific; left out, the one this folder is in.
#   ./build.sh && cd fin && ElmerGrid 1 2 fin.grd && ElmerSolver fin.sif
set -e
cd "$(dirname "$0")"
QNATIVE=${QNATIVE:-$(cd .. && pwd)}
elmerf90 -I"$QNATIVE/include" -o fin/QNative.so QNative.F90 "$QNATIVE/src/qnative_scientific.c" \
  -L"$QNATIVE/lib" -lqarm -Wl,-rpath,"$QNATIVE/lib"
