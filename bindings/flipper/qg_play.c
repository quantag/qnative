/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QuantGames: how a game goes (qg_play.h). */
#include "qg_play.h"
#include <string.h>

static void copy(char *to, size_t len, const char *from)
{
    size_t n = strlen(from);
    if (n >= len) n = len - 1;
    memcpy(to, from, n);
    to[n] = 0;
}

static void show(qg_game *g, int screen)
{
    g->screen = screen;
    g->tick = 0;
}

void qg_game_init(qg_game *g, const qg_host *host)
{
    memset(g, 0, sizeof *g);
    g->host = *host;
    g->simulator = !host->run;
    qg_bob_start(&g->bob);
}

static void send(qg_game *g, const qg_packet *p)
{
    uint8_t frame[QG_FRAME];
    size_t n = qg_frame(p, frame);
    if (g->host.radio) g->host.radio(g->host.ctx, frame, n);
}

/* Alice's dice of this job and the current one, and Bob's qubits of every run: without her bits they tell nothing */
static void announce(qg_game *g)
{
    qg_hello h;
    qg_packet p;
    uint8_t raw[QG_RUNS_MAX];
    memset(&h, 0, sizeof h);
    h.session = g->session, h.simulator = (uint8_t)g->simulator, h.runs = (uint8_t)g->runs, h.run = (uint8_t)g->run;
    copy(h.device, sizeof h.device, g->device);
    copy(h.job, sizeof h.job, g->job);
    qg_hello_packet(&h, &p);
    send(g, &p);
    for (int i = 0; i < g->runs; i++) raw[i] = (uint8_t)qg_dice_raw(g->outcome[i]);
    for (int first = 0; first < g->runs; first += QG_RAW_RUNS) {
        qg_raw_packet(g->session, first, g->runs - first < QG_RAW_RUNS ? g->runs - first : QG_RAW_RUNS, raw, &p);
        send(g, &p);
    }
}

static void measured(qg_game *g)
{
    show(g, QG_A_VANISH);
    announce(g);
}

void qg_game_runs(qg_game *g, const uint16_t *outcome, int count)
{
    if (g->screen != QG_A_WAIT) return;
    if (count > QG_RUNS_MAX) count = QG_RUNS_MAX;
    if (count < 1) {
        qg_game_failed(g, "The quantum computer gave no runs");
        return;
    }
    memcpy(g->outcome, outcome, sizeof *outcome * (size_t)count);
    g->runs = count, g->run = 0;
    g->session = (uint16_t)(g->host.random(g->host.ctx) >> 8);
    measured(g);
}

void qg_game_failed(qg_game *g, const char *why)
{
    copy(g->error, sizeof g->error, why);
    show(g, QG_ERROR);
}

void qg_game_connected(qg_game *g, const char *device)
{
    g->connected = 1;
    copy(g->device, sizeof g->device, device);
}

void qg_game_state(qg_game *g, const char *state)
{
    copy(g->state, sizeof g->state, state);
}

void qg_game_job(qg_game *g, const char *job)
{
    copy(g->job, sizeof g->job, job);
}

/* Alice presses OK on a spinning die */
static void teleport(qg_game *g)
{
    if (g->run < g->runs) { /* a die of the job that ran */
        measured(g);
        return;
    }
    g->runs = g->run = 0;
    g->state[0] = g->job[0] = 0;
    show(g, QG_A_WAIT);
    if (g->simulator) {
        g->device[0] = 0;
        g->connected = 0;
    } else g->host.run(g->host.ctx, qg_dice_circuit(), QG_RUNS_MAX);
}

static void simulate(qg_game *g)
{
    uint16_t outcome[QG_RUNS_MAX];
    int n = qg_sim(qg_dice_circuit(), g->amp);
    for (int i = 0; i < QG_RUNS_MAX; i++)
        outcome[i] = (uint16_t)qg_sample(g->amp, n, (float)(g->host.random(g->host.ctx) >> 8) / 16777216.0f);
    qg_game_runs(g, outcome, QG_RUNS_MAX);
}

int qg_game_radio_on(const qg_game *g)
{
    return g->screen != QG_MENU && g->screen != QG_ERROR;
}

static void leave(qg_game *g)
{
    if (g->screen == QG_A_WAIT && !g->simulator && g->host.stop) g->host.stop(g->host.ctx);
    g->runs = g->run = 0;
    show(g, QG_MENU);
}

int qg_game_key(qg_game *g, int key)
{
    switch (g->screen) {
    case QG_MENU:
        if (key == QG_BACK) return 0;
        if (key == QG_UP) g->item = (g->item + 2) % 3;
        if (key == QG_DOWN) g->item = (g->item + 1) % 3;
        if ((key == QG_OK || key == QG_LEFT || key == QG_RIGHT) && g->item == 2 && g->host.run) g->simulator = !g->simulator;
        else if (key == QG_OK && g->item == 0) show(g, QG_A_SPIN);
        else if (key == QG_OK && g->item == 1) {
            qg_bob_start(&g->bob);
            memset(&g->parser, 0, sizeof g->parser);
            memset(g->tally, 0, sizeof g->tally);
            g->thrown = 0;
            show(g, QG_B_LISTEN);
        }
        break;
    case QG_A_SPIN:
        if (key == QG_OK) teleport(g);
        break;
    case QG_A_SENT:
        if (key == QG_OK) g->run++, show(g, QG_A_SPIN);
        break;
    case QG_ERROR:
        if (key == QG_OK) key = QG_BACK;
        break;
    }
    if (key == QG_BACK) leave(g);
    return 1;
}

void qg_game_tick(qg_game *g)
{
    qg_packet p;
    g->tick++;
    switch (g->screen) {
    case QG_A_WAIT:
        if (g->simulator && g->tick >= QG_T_SIM) simulate(g);
        break;
    case QG_A_VANISH:
        if (g->tick >= QG_T_VANISH) {
            show(g, QG_A_FLY);
            announce(g); /* once more: Bob may have missed the first */
        }
        break;
    case QG_A_FLY:
        if (g->tick == QG_T_FLY - 8 || g->tick == QG_T_FLY - 2) { /* her bits, said twice */
            qg_bits_packet(g->session, g->run, qg_dice_alice(g->outcome[g->run]), &p);
            send(g, &p);
        }
        if (g->tick >= QG_T_FLY) show(g, QG_A_SENT);
        break;
    case QG_B_ARRIVE:
        if (g->tick >= QG_T_ARRIVE) show(g, QG_B_FACE);
        break;
    }
}

void qg_game_radio(qg_game *g, const uint8_t *bytes, size_t len)
{
    qg_packet p;
    if (g->screen < QG_B_LISTEN || g->screen > QG_B_FACE) return;
    for (size_t i = 0; i < len; i++)
        for (int more = qg_parse(&g->parser, bytes[i], &p); more; more = qg_parse_more(&g->parser, &p)) {
            int what = qg_bob_packet(&g->bob, &p);
            if (what == QG_NEW_DIE) show(g, QG_B_NOISE);
            else if (what == QG_THROWN) {
                int face = qg_bob_face(&g->bob);
                g->tally[face > 0 ? face : 0]++;
                g->thrown++;
                show(g, QG_B_ARRIVE);
            }
        }
}
