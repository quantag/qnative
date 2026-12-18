/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for F Prime: the settings the library is built with (packaging/build_fprime.py). Every .c file of the
 * library includes it first. A project that uses the built library does not see this file.
 * The library is for flight software on Linux: it computes on the computer it runs on, opens no connection and loads
 * no other library. The most qubits of the simulator is set when the program runs (qnative_max_qubits; the
 * component's parameter MAX_QUBITS): the state vector of n qubits takes 2^n * 16 bytes from malloc. */
#ifndef QNATIVE_CONFIG_H
#define QNATIVE_CONFIG_H

#ifndef QARM_MAX_QUBITS
#define QARM_MAX_QUBITS 16           /* the most qubits until qnative_max_qubits sets another: 1 MB */
#endif

#define QARM_RUNTIME                 /* libqarm as a library */
#define QARM_NO_CURL                 /* no HTTP client: no ibm backend on board */
#define QARM_NO_DL                   /* no libraries loaded at run time: no qdmi, no qrmi backend */
#define QN_NO_CHEM                   /* QMOLECULE and QUCCSD (tables for chemistry) are left out, as on microcontrollers */
#define QN_HOST "F Prime"            /* the name QNATIVE() shows */
#define QN_CHECK_MAIN qnative_check  /* qnative_check.c: the check of every function (the command SELF_CHECK) */
#define QN_GHZ_MOST                  /* the check's GHZ state: on the most qubits the program set */

#ifdef __GNUC__
#pragma GCC diagnostic ignored "-Wunused-function"
#endif

#endif
