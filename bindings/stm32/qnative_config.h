/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for STM32: the settings the library is built with (packaging/build_stm32.py). Every .c file of the library
 * includes it first. A project that uses the built library does not see this file: the one setting that depends on
 * the chip, the most qubits of the simulator, is set when the program runs, with qnative_max_qubits (qnative_stm32.h).
 * The state vector of n qubits takes 2^n complex numbers of double precision, 16 bytes each, from malloc. A larger
 * circuit is refused with a message, never cut. */
#ifndef QNATIVE_CONFIG_H
#define QNATIVE_CONFIG_H

#ifndef QARM_MAX_QUBITS
#define QARM_MAX_QUBITS 11           /* the most qubits of the simulator until qnative_max_qubits sets another: 128 KB */
#endif

#define QARM_RUNTIME                 /* libqarm as a library */
#define QARM_BAREMETAL               /* no operating system: the board's clock is qarm_board_seconds() */
#define QARM_NO_CURL                 /* no HTTP client: no ibm backend */
#define QARM_NO_DL                   /* no libraries loaded at run time: no qdmi, no qrmi backend */
#define QARM_OPT_MAX_PARAMS 16       /* QVQE: at most 16 parameters (the optimizers' static arrays) */
#define QARM_SPSA_MAX_BATCH 8
#define QN_QAOA_LAYERS 8             /* QAOA: at most 8 layers */
#define QN_TEXT_MAX 2048             /* the longest text of one argument */
#define QN_STMTS_FIRST 8             /* room for 8 statements at first, more as a text needs it */
#define QN_NO_CHEM                   /* QMOLECULE and QUCCSD (70 KB of tables) are left out, as on ESP32 */
#define QN_HOST "STM32"              /* the name QNATIVE() shows */
#define QN_CHECK_MAIN qnative_check  /* qnative_check.c: the check of every function, called by qnative_stm32_check */
#define QN_GHZ_MOST                  /* the check's GHZ state: on the most qubits the program set */

/* the library prints 32-bit numbers with %u, as on every other computer; on Arm uint32_t is a long of the same size,
 * so GCC's -Wformat (on in -Wall, as an STM32CubeIDE project builds) would warn about what is right: not in these
 * files. Nor the helpers of a header a file does not use. */
#ifdef __GNUC__
#pragma GCC diagnostic ignored "-Wformat"
#pragma GCC diagnostic ignored "-Wformat-truncation"
#pragma GCC diagnostic ignored "-Wunused-function"
#endif

#endif
