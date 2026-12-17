/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for ESP32: the component qnative of an ESP-IDF project. qnative_core.h has the QNative functions (qn_init,
 * qn_call, qn_free); this header has the setting of the chip's memory and two ready calls. Call QNative from a task
 * with a stack of 48 KB. */
#ifndef QNATIVE_ESP32_H
#define QNATIVE_ESP32_H

#include "qnative_core.h"

#ifdef __cplusplus
extern "C" {
#endif

/* The most qubits of the simulator, for the memory malloc reaches: the state vector of n qubits takes 2^n * 16
 * bytes. n from 2 to 24 sets it, before the first circuit; any other n changes nothing. Returns the limit in use.
 * Until it is set: 12 in the chip's internal RAM, and 17 when malloc reaches PSRAM (CONFIG_SPIRAM_USE_MALLOC, 4 MB).
 * A larger circuit is refused with a message. */
int qnative_max_qubits(int n);

/* what QNative runs on, and QAOA computed on the chip: two lines */
void qnative_hello(void);

/* every QNative function with the result it must give, then the chip's limits and the free memory; the last line is
 * "QNATIVE CHECK DONE PASS" (or FAILED). 0 when it passed. */
int qnative_esp32_check(void);

#ifdef __cplusplus
}
#endif
#endif
