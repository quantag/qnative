/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Flipper Zero: a circuit sent to an IBM quantum computer through the WiFi Developer Board with QNative's
 * firmware (bindings/flipper/wifi; the lines of its UART are in wifi/main/qfw.h), and the screen that shows the
 * job's progress and its result. The settings (the WiFi network, the IBM API key, the instance, the device) are the
 * file apps_data/qnative/ibm.txt on the SD card. */
#ifndef QNATIVE_IBM_H
#define QNATIVE_IBM_H

#include <gui/gui.h>
#include <input/input.h>

#include "qflip_sim.h"

typedef struct QIbm QIbm;

QIbm *qibm_alloc(void);
void qibm_free(QIbm *ibm);

/* sends the circuit, or an algorithm of the board (ghz, bv, random) on n qubits, for so many runs, and shows the
 * screen; what cannot be sent is said on the screen */
void qibm_send_circuit(QIbm *ibm, const qf_circuit *circuit, int shots);
void qibm_send_algorithm(QIbm *ibm, const char *name, int n, int shots);

/* reads what the board sent; call it a few times a second while the screen is shown */
void qibm_poll(QIbm *ibm);

void qibm_draw(QIbm *ibm, Canvas *canvas);

/* a button on the screen; false when the screen is left (the waiting stopped, the UART given back) */
bool qibm_key(QIbm *ibm, const InputEvent *event);

#endif
