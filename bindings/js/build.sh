#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# Builds libqarm.wasm, libqarm compiled to WebAssembly (WASI preview 1, a reactor: no main), with wasi-sdk:
#   bindings/js/build.sh                       # downloads wasi-sdk 25 into ~/.cache/qarm the first time
#   WASI_SDK=/opt/wasi-sdk bindings/js/build.sh
#   OUT=/tmp/libqarm.wasm bindings/js/build.sh  # elsewhere (tests/test_js.py compares it with the committed one)
# The module has libqarm and the QNative functions (bindings/core: QCOUNTS, QVQE, ... as in Excel and PostgreSQL),
# with the exact and simulator backends; ibm (HTTPS) and qdmi (drivers) are left out, and so is the engine of the
# QISA 2.0 draft (QARM_NO_QISA2).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
ver=25
if [ -z "${WASI_SDK:-}" ]; then
  arch=$(uname -m); case "$arch" in aarch64|arm64) arch=arm64 ;; *) arch=x86_64 ;; esac
  os=linux; [ "$(uname -s)" = Darwin ] && os=macos
  WASI_SDK="$HOME/.cache/qarm/wasi-sdk-$ver.0-$arch-$os"
  if [ ! -x "$WASI_SDK/bin/clang" ]; then
    mkdir -p "$HOME/.cache/qarm"
    curl -fsSL "https://github.com/WebAssembly/wasi-sdk/releases/download/wasi-sdk-$ver/wasi-sdk-$ver.0-$arch-$os.tar.gz" \
      | tar xz -C "$HOME/.cache/qarm"
  fi
fi
cc="$WASI_SDK/bin/clang --target=wasm32-wasip1 --sysroot=$WASI_SDK/share/wasi-sysroot"
exports=$(grep -oh 'qarm_\(rt\|lib\)_[a-z_]*(' "$root/include/qarm_rt.h" | tr -d '(' | sort -u | sed 's/^/-Wl,--export=/')
$cc -O2 -DQARM_RUNTIME -DQARM_NO_CURL -DQARM_NO_QISA2 -iquote "$root/include" -iquote "$root/qkernel/libqarm/qdmi" \
  -iquote "$root/qkernel/libqarm" -iquote "$root/bindings/core" \
  -mexec-model=reactor -Wl,--export=malloc -Wl,--export=free $exports \
  -Wl,--export=qn_init -Wl,--export=qn_call -Wl,--export=qn_free \
  -Wl,-z,stack-size=1048576 -Wl,--max-memory=4294967296 -Wl,--strip-all \
  "$root"/qkernel/libqarm/qarm_rt.c "$root"/qkernel/libqarm/qarm_sim.c "$root"/qkernel/libqarm/qarm_json.c \
  "$root"/qkernel/libqarm/qarm_ibm.c "$root"/qkernel/libqarm/qarm_qdmi.c "$root"/qkernel/libqarm/qarm_qrmi.c "$root"/qkernel/libqarm/qarm_iqm.c "$root"/qkernel/libqarm/qarm_qbraid.c \
  "$root"/qkernel/libqarm/qarm_target.c \
  "$root"/qkernel/libqarm/qarm_resynth.c "$root"/qkernel/libqarm/qarm_search.c \
  "$root"/qkernel/libqarm/qarm_embed.c "$root"/qkernel/libqarm/qarm_dwave.c "$root"/qkernel/libqarm/qarm_anneal.c "$root"/qkernel/libqarm/qarm_qir.c "$root"/qkernel/libqarm/qarm_debug.c "$root"/qkernel/core/qnative_core.c \
  -o "${OUT:-$here/libqarm.wasm}" -lm
echo "${OUT:-bindings/js/libqarm.wasm}: $(wc -c < "${OUT:-$here/libqarm.wasm}") bytes"
