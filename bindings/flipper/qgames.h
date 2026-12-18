/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QuantGames: the games' rules, circuits and radio packets, with no device in them
 * (docs/site/runtimes/quantgames.md). The Flipper Zero app (quantgames.c) draws and plays them; any other platform
 * can take this file as it is and draw in its own way. It calls nothing but memcpy, memset and strlen.
 *
 * The quantum die. Three qubits hold a die that has not been thrown: every face 1 to 6 at once, each with the
 * probability 1/6. Alice teleports the three qubits to Bob, one entangled pair and two measured bits for each:
 *
 *   qubit   0      1      2      3      4      5      6      7      8
 *           Bob 4  pair 4 die 4  die 2  pair 2 Bob 2  die 1  pair 1 Bob 1      (the number: the bit's value)
 *
 * The die's qubits count 0 to 5 in binary (face - 1). Each die qubit and its pair qubit are Alice's; she measures
 * them, and her die is gone: the six bits she gets are random and say nothing about a face. Bob's three qubits,
 * measured, are random too. Only Bob's bits with Alice's pair bits flipped in (a Pauli frame: the X correction of
 * teleportation, done on the result) are the face: the die is thrown at Bob. Alice's other three bits are the Z
 * correction, which does not change a measurement of 0 or 1.
 *
 * The qubits are in the order of a line, so on a quantum computer every two-qubit gate is between neighbours. */
#ifndef QGAMES_H
#define QGAMES_H

#include <stddef.h>
#include <stdint.h>

/* ---- the quantum die ---- */

#define QG_DICE_QUBITS 9
#define QG_RUNS_MAX 100 /* the dice of one job: each run of the circuit is one die */

/* the circuit in QNative's circuit language: h, x, cx, cz, and ry with a qubit and an angle in radians */
const char *qg_dice_circuit(void);

/* of one run's outcome (bit k: qubit k): */
unsigned qg_dice_alice(unsigned run); /* Alice's 6 bits: bits 0-2 her pair qubits (X), bits 3-5 her die qubits (Z) */
unsigned qg_dice_raw(unsigned run);   /* Bob's 3 qubits as they were measured */

/* the face Bob gets from his qubits and Alice's bits: 1 to 6, or 0 (a 6 or 7 in binary: on a quantum computer,
 * an error of the device) */
int qg_dice_face(unsigned raw, unsigned alice);

/* the three bits of a value as text, the highest first: "101" */
void qg_bits3(unsigned v, char out[4]);

/* ---- a simulator for the games' circuits (up to QG_SIM_QUBITS qubits: 4 KB of state) ---- */

#define QG_SIM_QUBITS 9

typedef struct {
    float re, im;
} qg_amp;

/* runs a circuit of the language above from every qubit at 0: its qubits (state: 1 << QG_SIM_QUBITS amplitudes,
 * bit k of an index the qubit k), or 0 when the text is not such a circuit */
int qg_sim(const char *text, qg_amp *state);

/* one run's outcome for a random number r from 0 (included) to 1 (not included) */
unsigned qg_sample(const qg_amp *state, int qubits, float r);

/* ---- the radio's packets ----
 *
 * A frame: 'Q' 'G', the type, the payload's length, the payload, and a CRC-16 of all before it. Frames follow each
 * other in a stream of bytes; what is not a whole right frame is skipped. */

#define QG_PAYLOAD 48
#define QG_FRAME (QG_PAYLOAD + 6)

enum { QG_HELLO = 1, QG_RAW = 2, QG_BITS = 3 };

typedef struct {
    uint8_t type, len;
    uint8_t data[QG_PAYLOAD];
} qg_packet;

/* a packet as a frame: its bytes (out: QG_FRAME) */
size_t qg_frame(const qg_packet *p, uint8_t *out);

typedef struct {
    uint8_t buf[QG_FRAME];
    size_t n;
} qg_parser;

/* the next byte of the stream: 1 when a right frame is there (p: its packet). After a 1, qg_parse_more gives the
 * frames that were already there behind it, until it answers 0. */
int qg_parse(qg_parser *parser, uint8_t byte, qg_packet *p);
int qg_parse_more(qg_parser *parser, qg_packet *p);

/* HELLO: Alice's dice of one job, and the one she teleports now */
typedef struct {
    uint16_t session;   /* a random number for each job */
    uint8_t simulator;  /* 1: the circuit ran on Alice's Flipper, not on a quantum computer */
    uint8_t runs, run;  /* the dice, and the current one (from 0) */
    char device[17];    /* such as ibm_fez; "" for the simulator */
    char job[13];       /* the start of the job's id */
} qg_hello;

void qg_hello_packet(const qg_hello *h, qg_packet *p);

/* RAW: Bob's measured qubits of the runs from `first`, `count` of them (up to QG_RAW_RUNS a packet) */
#define QG_RAW_RUNS 80
void qg_raw_packet(uint16_t session, int first, int count, const uint8_t *raw, qg_packet *p);

/* BITS: Alice's 6 bits of one run */
void qg_bits_packet(uint16_t session, int run, unsigned alice, qg_packet *p);

/* ---- Bob's side of the die ---- */

typedef struct {
    qg_hello hello;
    int heard;                  /* a HELLO came */
    uint8_t raw[QG_RUNS_MAX];
    uint8_t known[QG_RUNS_MAX]; /* raw[i] came */
    int alice;                  /* Alice's bits of the current run, or -1 */
} qg_bob;

enum {
    QG_NOTHING,
    QG_NEW_DIE, /* Alice measured a die: Bob's qubits hold it, but without her bits they are noise */
    QG_THROWN   /* her bits came: the face is known */
};

void qg_bob_start(qg_bob *bob);

/* a packet from the radio: what it changed */
int qg_bob_packet(qg_bob *bob, const qg_packet *p);

/* Bob's raw bits of the current die (-1: not here yet), and its face once Alice's bits came (-1 before) */
int qg_bob_raw(const qg_bob *bob);
int qg_bob_face(const qg_bob *bob);

#endif
