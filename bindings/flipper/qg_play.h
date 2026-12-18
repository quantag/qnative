/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QuantGames: how a game goes, with no device in it: the screens one after another, what the buttons do, when a
 * circuit runs and when a radio packet leaves. A device's shell gives it the buttons, 20 ticks a second, the bytes
 * of its radio and a place to run a circuit, and draws its state with qg_draw (qg_draw.h). The Flipper Zero's shell
 * is quantgames.c; a web page's is bindings/quantgames-web.
 *
 * The quantum die (qgames.h), on two devices:
 *   Alice   her die spins: all six faces at once. OK: the circuit runs (three entangled pairs; her measurement),
 *           the die on her screen falls apart, and her six bits fly to Bob by radio. OK again: the next die.
 *   Bob     waits; when Alice has measured, his three qubits hold the die, but read alone they are noise; when
 *           her bits come the die appears, tumbles and lands on its face. */
#ifndef QG_PLAY_H
#define QG_PLAY_H

#include "qgames.h"

#define QG_FPS 20

enum { QG_UP, QG_DOWN, QG_LEFT, QG_RIGHT, QG_OK, QG_BACK };

enum {
    QG_MENU,
    QG_A_SPIN,   /* Alice: the die in superposition */
    QG_A_WAIT,   /* the circuit is running */
    QG_A_VANISH, /* she measured: the die falls apart */
    QG_A_FLY,    /* her bits on the radio */
    QG_A_SENT,
    QG_B_LISTEN, /* Bob: nothing from Alice yet */
    QG_B_NOISE,  /* his qubits hold a die he cannot read */
    QG_B_ARRIVE, /* her bits came: the die appears and lands */
    QG_B_FACE,
    QG_ERROR
};

/* how long the timed screens last, in ticks */
#define QG_T_SIM 30
#define QG_T_VANISH 26
#define QG_T_FLY 30
#define QG_T_ARRIVE 44

typedef struct {
    /* sends bytes by radio */
    void (*radio)(void *ctx, const uint8_t *bytes, size_t len);
    /* runs the circuit on a quantum computer, each run answered: then qg_game_runs, or qg_game_failed. NULL: this
     * device has only the simulator */
    void (*run)(void *ctx, const char *circuit, int runs);
    /* stops waiting for it */
    void (*stop)(void *ctx);
    uint32_t (*random)(void *ctx);
    void *ctx;
} qg_host;

typedef struct {
    qg_host host;
    int screen, tick;      /* the screen, and the ticks it has been shown */
    int item;              /* the menu's line */
    int simulator;         /* the circuit runs here, not on a quantum computer */
    int connected;         /* the quantum computer's service answered */
    char device[17], job[13], state[24], error[110];
    /* Alice */
    uint16_t session;
    int runs, run;         /* the dice of the job, and the current one */
    uint16_t outcome[QG_RUNS_MAX];
    /* Bob */
    qg_bob bob;
    qg_parser parser;
    int tally[7];          /* the faces thrown; [0]: no face */
    int thrown;
    qg_amp amp[1 << QG_SIM_QUBITS];
} qg_game;

void qg_game_init(qg_game *g, const qg_host *host);

/* a button; 0 when the game is left */
int qg_game_key(qg_game *g, int key);

/* QG_FPS times a second */
void qg_game_tick(qg_game *g);

/* 1 while the device's radio must be on */
int qg_game_radio_on(const qg_game *g);

/* bytes the radio received */
void qg_game_radio(qg_game *g, const uint8_t *bytes, size_t len);

/* from the place the circuit runs: the service answered (the device's name); the state of the job, in a word or two;
 * the job's id; every run's outcome (bit k: qubit k); or why it failed */
void qg_game_connected(qg_game *g, const char *device);
void qg_game_state(qg_game *g, const char *state);
void qg_game_job(qg_game *g, const char *job);
void qg_game_runs(qg_game *g, const uint16_t *outcome, int count);
void qg_game_failed(qg_game *g, const char *why);

#endif
