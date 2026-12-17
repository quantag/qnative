/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for STM32: include this in main.c and link libqnative.a of your core. It brings the QNative functions
 * (qnative_core.h: qn_init, qn_call, qn_free) and two ready calls for after the board is set up and printf goes to
 * a UART. */
#ifndef QNATIVE_STM32_H
#define QNATIVE_STM32_H

#include "qnative_core.h"

#ifdef __cplusplus
extern "C" {
#endif

/* The most qubits of the simulator, for the RAM the chip leaves to malloc: the state vector of n qubits takes
 * 2^n * 16 bytes. n from 2 to 24 sets it, before the first circuit; any other n changes nothing. Returns the limit
 * in use: 11 (128 KB of heap) until it is set. 512 KB of heap hold 14. A larger circuit is refused with a message. */
int qnative_max_qubits(int n);

/* what QNative runs on, and QAOA computed on the chip: two lines */
void qnative_hello(void);

/* every QNative function with the result it must give, then the chip's limits; the last line is
 * "QNATIVE CHECK DONE PASS" (or FAILED). 0 when it passed. */
int qnative_stm32_check(void);

/* the board's clock in seconds, for the random numbers' seed and the check's time. Without one, QNative counts its
 * calls instead. With the HAL: double qarm_board_seconds(void) { return HAL_GetTick() / 1e3; } */
double qarm_board_seconds(void);

#ifdef __cplusplus
}
#endif
#endif
