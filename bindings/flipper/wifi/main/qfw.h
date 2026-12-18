/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Flipper Zero, the WiFi board's side (docs/site/runtimes/flipper.md#on-ibm-quantum-from-the-flipper):
 * a circuit from the Flipper app, compiled for an IBM Heron device and run there as a Sampler job over IBM
 * Quantum's REST API. This file has no ESP32 in it: main.c gives it WiFi's HTTPS and the UART, and
 * tests/test_flipper_wifi.py gives it a computer's, against the stand-in for IBM's API (tests/ibm_mock.py).
 *
 * Not libqarm's compiler: the Flipper's circuits are small or run along a line, so the qubits are a chain of
 * connected qubits of the device, taken as it is (QFW_HERON_CHAIN for the 156-qubit Herons, or the app's
 * "chain"), and a gate between qubits that are not neighbours is brought together with swaps. */
#ifndef QFW_H
#define QFW_H

#include <stddef.h>
#include <stdint.h>

#define QFW_MAX_QUBITS 129            /* the default chain's length */
#define QFW_MAX_SHOTS 1000
#define QFW_LINE 4096                 /* the longest line of the protocol */
#define QFW_RUN_QUBITS 16             /* a T request's circuit: each run's outcome fits 4 hexadecimal digits */
#define QFW_RUN_LINE 144              /* the digits of one T line of the answer */

/* a chain of 129 connected qubits of IBM's 156-qubit Heron devices (ibm_fez, ibm_marrakesh, ibm_kingston,
 * ibm_aachen have one coupling map): each next to the one before */
extern const int QFW_HERON_CHAIN[QFW_MAX_QUBITS];

/* ---- the circuit ---- */

/* the text of a known algorithm on n qubits, in QNative's circuit language (malloc'd), or NULL (err):
 *   ghz     h 0; cx 0 1; cx 1 2; ...            all 0 or all 1
 *   bv      Bernstein-Vazirani: n - 1 qubits of the secret 1011 0111 01... and one more for f
 *   random  h on every qubit */
char *qfw_algorithm(const char *name, int n, char *err, size_t errlen);

/* the secret of bv on n qubits as n - 1 characters, qubit 0 last (as an outcome is written) */
void qfw_bv_secret(int n, char *out);

/* a circuit in QNative's language (x y z h s sdg t tdg sx, rx ry rz with a qubit and an angle in radians such
 * as ry 1 pi/2, cx cnot cz swap, ccx toffoli, ranges such as h 0-3) as
 * an ISA circuit in OpenQASM 3 on the chain's qubits: rz, sx, x and cz, every cz between neighbours of the chain,
 * every qubit measured into c[its number]. The text (malloc'd) and *qubits, or NULL (err). */
char *qfw_compile(const char *text, const int *chain, int chain_len, int *qubits, int *two_qubit_gates, char *err,
                  size_t errlen);

/* ---- IBM Quantum ---- */

/* one HTTPS request: the status and *resp (malloc'd, 0-terminated), or -1 (err). headers: "Name: value\r\n" lines */
typedef int (*qfw_http)(void *ctx, const char *method, const char *url, const char *headers, const char *body,
                        char **resp, char *err, size_t errlen);

typedef struct {
    qfw_http http;
    void (*status)(void *ctx, const char *text);    /* what is going on, for the Flipper's screen */
    void (*sleep_ms)(void *ctx, int ms);
    int (*cancelled)(void *ctx);                    /* 1 to stop waiting for the job */
    void *ctx;
    const char *apikey, *crn, *device;
    const char *iam_url, *api_url;                  /* NULL: IBM's (the API's from the CRN's region) */
} qfw_ibm;

/* runs the ISA circuit as one Sampler job of shots runs and waits for it: samples (malloc'd), shots rows of
 * (qubits + 7) / 8 bytes, bit k of a row the qubit k; the shots, or -1 (err). job: the job's id, as soon as IBM
 * gave one (64 bytes). */
int qfw_ibm_run(const qfw_ibm *ibm, const char *qasm, int qubits, int shots, uint8_t **samples, char *job, char *err,
                size_t errlen);

/* ---- the Flipper's requests (the UART's lines) ----
 *
 * The Flipper sends lines, each a letter, a space and a value:
 *   W name          the WiFi network            P password       its password
 *   K key           the IBM Quantum API key     I crn            the instance's CRN
 *   D device        such as ibm_fez             C 5 6 7 ...      a chain of its connected qubits (optional)
 *   R shots text    run a circuit               A shots name n   run qfw_algorithm(name, n)
 *   T shots text    run a circuit of up to QFW_RUN_QUBITS qubits and answer every run (T lines), for a game
 *   X               stop waiting for the job    ?                is the board there? (S its version, then .)
 * The board answers lines:
 *   S text          what is going on            E text           it failed: why
 *   J id            the job's id                N qubits shots two-qubit-gates
 *   M text          a line of the result's summary (up to 4)
 *   O bits count    an outcome and how often it came, the most frequent first (up to 20)
 *   T digits        runs in IBM's order, each (qubits + 3) / 4 hexadecimal digits, bit k the qubit k; as many
 *                   lines as the runs take
 * "S IBM: connected" is sent once IBM Cloud has taken the API key.
 *   .               the end of an answer */
typedef struct {
    char wifi[64], password[64], apikey[128], crn[256], device[64];
    int chain[QFW_MAX_QUBITS], chain_len;
} qfw_settings;

/* a settings line into s: 1 when it was one (W P K I D C) */
int qfw_setting(qfw_settings *s, const char *line);

/* a run line (R, A or T) with the settings: compiles, runs on IBM, and sends the answer's lines through out. ibm: http,
 * status (not used: the S lines go through out), sleep_ms, cancelled and ctx are taken from it. */
void qfw_run_line(const qfw_settings *s, const qfw_ibm *ibm, const char *line, void (*out)(void *ctx, const char *line),
                  void *ctx);

#endif
