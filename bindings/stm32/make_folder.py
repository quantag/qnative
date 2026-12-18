# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""QNative for STM32: one folder of C sources to copy into a project (STM32CubeIDE, Keil, IAR, a Makefile).

It holds libqarm and the QNative functions (the same C as every other QNative), the check of every function and
qnative_hello(), with the settings for a microcontroller in qnative_config.h: each .c file includes it first, so the
project needs no defines and no include paths of its own. qdmi/ holds the QDMI headers that qarm_qdmi.c includes
(their own includes made relative, so the folder needs no include path).

    python3 bindings/stm32/make_folder.py [OUT]       OUT/qnative (default: build/stm32)

tests/test_stm32.py builds a firmware from this folder and runs it in QEMU. docs/site/runtimes/stm32.md says how to
add it to a project."""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "bindings", "stm32")
LIB = os.path.join(ROOT, "qkernel", "libqarm")
SOURCES = [os.path.join(LIB, f) for f in ("qarm_rt.c", "qarm_sim.c", "qarm_json.c", "qarm_ibm.c", "qarm_qdmi.c",
                                          "qarm_qrmi.c", "qarm_iqm.c", "qarm_qbraid.c", "qarm_target.c", "qarm_resynth.c", "qarm_search.c", "qarm_embed.c", "qarm_dwave.c", "qarm_anneal.c", "qarm_qir.c")] + \
          [os.path.join(ROOT, "qkernel", "core", "qnative_core.c")]
HEADERS = [os.path.join(ROOT, "include", h) for h in ("qarm.h", "qarm_isa.h", "qarm_rt.h", "qarm_sv.h", "qarm_opt.h",
                                                      "qarm_lib.h")] + \
          [os.path.join(LIB, h) for h in ("qarm_internal.h", "qarm_json.h")] + \
          [os.path.join(ROOT, "bindings", "core", "qnative_core.h"), os.path.join(HERE, "qnative_config.h"),
           os.path.join(HERE, "qnative_stm32.h")]
FIRST = '#include "qnative_config.h"   /* QNative for STM32: the settings of the library, before anything else */\n'


def make(out):
    """OUT/qnative, made afresh; its path."""
    d = os.path.join(out, "qnative")
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, "qdmi"))
    for src in SOURCES:
        with open(src, encoding="utf-8") as f:
            text = f.read()
        with open(os.path.join(d, os.path.basename(src)), "w", encoding="utf-8", newline="\n") as f:
            f.write(FIRST + text)
    with open(os.path.join(ROOT, "bindings", "core", "check.c"), encoding="utf-8") as f:
        check = f.read()
    with open(os.path.join(d, "qnative_check.c"), "w", encoding="utf-8", newline="\n") as f:
        f.write(FIRST + check)
    shutil.copy(os.path.join(HERE, "qnative_stm32.c"), d)
    for h in HEADERS:
        shutil.copy(h, d)
    qdmi = os.path.join(LIB, "qdmi", "qdmi")
    for h in sorted(os.listdir(qdmi)):
        with open(os.path.join(qdmi, h), encoding="utf-8") as f:
            text = re.sub(r'#include "qdmi/([\w.]+)"', r'#include "\1"', f.read())
        with open(os.path.join(d, "qdmi", h), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    shutil.copy(os.path.join(LIB, "qdmi", "LICENSE"), os.path.join(d, "qdmi", "LICENSE"))
    return d


if __name__ == "__main__":
    print(make(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "stm32")))
