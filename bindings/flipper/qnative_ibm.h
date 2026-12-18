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

/* for a game (quantgames.c), which draws its own screens: sends a circuit in QNative's language of up to 16 qubits
 * for so many runs, and keeps every run's outcome (bit k: qubit k) in the order IBM gave them. While it waits, call
 * qibm_poll; then ask what came. */
void qibm_send_runs(QIbm *ibm, const char *text, int shots);
bool qibm_done(const QIbm *ibm);        /* the answer ended: the runs, or an error */
bool qibm_connected(const QIbm *ibm);   /* IBM Quantum took the key: the board talks to it */
const char *qibm_error(const QIbm *ibm);  /* "" when there is none */
const char *qibm_status(const QIbm *ibm); /* what the board says it is doing */
const char *qibm_job(const QIbm *ibm);
const char *qibm_device(const QIbm *ibm);
int qibm_runs(const QIbm *ibm, const uint16_t **run);
void qibm_stop(QIbm *ibm);              /* stops waiting; the job goes on at IBM */

/* reads what the board sent; call it a few times a second while the screen is shown */
void qibm_poll(QIbm *ibm);

void qibm_draw(QIbm *ibm, Canvas *canvas);

/* a button on the screen; false when the screen is left (the waiting stopped, the UART given back) */
bool qibm_key(QIbm *ibm, const InputEvent *event);

#endif
