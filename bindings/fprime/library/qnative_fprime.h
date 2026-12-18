/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for F Prime: what the component QNative.Quantum calls in libqnative.a. qnative_core.h has the QNative
 * functions (qn_init, qn_call, qn_free). The library is not thread-safe: the component calls it from its own
 * thread only. */
#ifndef QNATIVE_FPRIME_H
#define QNATIVE_FPRIME_H

#include "qnative_core.h"

#ifdef __cplusplus
extern "C" {
#endif

/* The most qubits of the simulator: the state vector of n qubits takes 2^n * 16 bytes from malloc. n from 2 to 24
 * sets it; any other n changes nothing. Returns the limit in use: 16 (1 MB) until it is set. A larger circuit is
 * refused with a message. */
int qnative_max_qubits(int n);

/* Every QNative function with the result it must give, a line for each on stdout. 0 when all passed. It starts from
 * the backend exact: qarm_lib_set("QARM_BACKEND", "exact") before it, when circuits ran on the simulator. */
int qnative_check(void);
int qarm_lib_set(const char *name, const char *value);     /* 0, or -1 */

/* The library's reports ("QCIRC: 5 qubits, ..."; refusals with their reasons) go to stderr as "[qarm: ...]"; with a
 * function, to it instead. */
typedef void (*qarm_lib_message_fn)(const char *message, void *user);
void qarm_lib_on_message(qarm_lib_message_fn fn, void *user);

#ifdef __cplusplus
}
#endif
#endif
