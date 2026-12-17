/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Flipper Zero: the circuit of the app and its simulator (docs/site/runtimes/stm32.md#flipper-zero).
 *
 * A Flipper app is loaded into RAM, where about 100 KB are free, so libqarm (127 KB of code for a Cortex-M4F) does
 * not fit. This is a state vector simulator of its own for the app's circuits: up to 12 qubits (a state of 32 KB),
 * single precision (the chip's floating-point unit), no library calls. It has no Flipper in it, so
 * tests/test_flipper.py runs it on any computer and compares it with QCOUNTS of libqarm.
 *
 * The circuit is a grid: QF_COLS columns of QF_QUBITS cells. A column's gates act at the same time. A column with
 * control dots makes every other gate of the column controlled by all of them: a dot and X are cx, two dots and X
 * are ccx, a dot and Z are cz. As in QNative's circuits, a circuit has as many qubits as its highest used one needs. */
#ifndef QFLIP_SIM_H
#define QFLIP_SIM_H

#include <stddef.h>
#include <stdint.h>

#define QF_QUBITS 12
#define QF_COLS 32

enum { QF_NONE, QF_H, QF_X, QF_Y, QF_Z, QF_S, QF_T, QF_CTRL, QF_GATES };

typedef struct {
    uint8_t cell[QF_COLS][QF_QUBITS];
} qf_circuit;

typedef struct {
    float re, im;
} qf_amp;

/* the examples: algorithms within 4 qubits and 8 columns */
#define QF_EXAMPLES 8
const char *qf_example_name(int i);

/* the circuit of example i (0 to QF_EXAMPLES - 1); an empty one for any other i */
void qf_example(int i, qf_circuit *c);

/* the letter of a gate on the screen ("" for none, "*" for a control) */
const char *qf_letter(int gate);

/* the control dots of a column as bits (bit q: qubit q) */
unsigned qf_controls(const qf_circuit *c, int col);

/* the circuit's qubits: one more than the highest qubit with a gate or a dot, and at least 1 */
int qf_qubits(const qf_circuit *c);

/* runs the circuit on n qubits (qf_qubits) from every qubit at 0: the state, 1 << n amplitudes (bit q of an index:
 * qubit q) */
void qf_run(const qf_circuit *c, int n, qf_amp *state);

/* the probability of outcome i */
float qf_probability(const qf_amp *state, int i);

/* an outcome as QNative writes it: n bits, qubit 0 last */
void qf_outcome(int i, int n, char *out);

/* one run's outcome for a random number r from 0 (included) to 1 (not included) */
int qf_sample(const qf_amp *state, int n, float r);

/* a column as QNative statements ("cx 0 1", "h 0; h 1"), "" for an empty one. 1 when QCOUNTS takes the text; 0 for
 * a controlled gate QNative's circuits have no statement for (a controlled H, three controls), written "c-h 0 1".
 * QF_COLUMN_TEXT bytes hold any column. */
#define QF_COLUMN_TEXT 200
int qf_column_text(const qf_circuit *c, int col, char *out, size_t len);

/* the whole circuit as the text of QCOUNTS; 1 when QCOUNTS takes it */
int qf_circuit_text(const qf_circuit *c, char *out, size_t len);

#endif
