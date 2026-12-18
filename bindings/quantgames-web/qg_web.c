/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QuantGames in a web page (index.html): two devices side by side, Alice's and Bob's, each a whole game
 * (../flipper/qg_play.c) drawn by ../flipper/qg_draw.c. The circuits run on the games' simulator, in this page; the
 * "radio" hands one device's bytes to the other. Built as WebAssembly with no C library (build.py). */
#include <gui/canvas.h>
#include <string.h>

#include "qg_draw.h"

#define EXPORT(name) __attribute__((export_name(#name)))

static qg_game game[2];
static Canvas screen[2];
static uint32_t seed = 2463534242u;
static int blocked; /* Alice's bits do not reach Bob */

static uint32_t random32(void *ctx)
{
    (void)ctx;
    seed ^= seed << 13, seed ^= seed >> 17, seed ^= seed << 5; /* xorshift, seeded by the page */
    return seed;
}

/* one device's frame reaches the other, unless it is Alice's bits and they are blocked */
static void radio(void *ctx, const uint8_t *bytes, size_t len)
{
    int from = (int)(size_t)ctx;
    if (blocked && len > 2 && bytes[2] == QG_BITS) return;
    qg_game_radio(&game[!from], bytes, len);
}

EXPORT(qg_web_init) void qg_web_init(uint32_t s)
{
    if (s) seed = s;
    for (int i = 0; i < 2; i++) {
        qg_host host = {radio, 0, 0, random32, (void *)(size_t)i};
        qg_game_init(&game[i], &host);
        game[i].item = i; /* the left device is Alice's, the right one Bob's */
        qg_game_key(&game[i], QG_OK);
    }
}

EXPORT(qg_web_key) int qg_web_key(int device, int key)
{
    return qg_game_key(&game[device & 1], key);
}

EXPORT(qg_web_tick) void qg_web_tick(void)
{
    qg_game_tick(&game[0]);
    qg_game_tick(&game[1]);
}

EXPORT(qg_web_block) void qg_web_block(int on)
{
    blocked = on;
}

/* a device's screen: QG_W * QG_H bytes, 1 for a lit point */
EXPORT(qg_web_screen) const uint8_t *qg_web_screen(int device)
{
    Canvas *c = &screen[device & 1];
    canvas_clear(c);
    qg_draw(c, &game[device & 1]);
    return c->point;
}

/* for the page's captions: the screen of a device (qg_play.h), and Bob's face (-1: none yet, 0: no face) */
EXPORT(qg_web_state) int qg_web_state(int device)
{
    return game[device & 1].screen;
}

/* ---- the C library's functions the games call ---- */

void *memcpy(void *to, const void *from, size_t n)
{
    unsigned char *t = to;
    const unsigned char *f = from;
    while (n--) *t++ = *f++;
    return to;
}

void *memmove(void *to, const void *from, size_t n)
{
    unsigned char *t = to;
    const unsigned char *f = from;
    if (t < f) while (n--) *t++ = *f++;
    else while (n--) t[n] = f[n];
    return to;
}

void *memset(void *to, int byte, size_t n)
{
    unsigned char *t = to;
    while (n--) *t++ = (unsigned char)byte;
    return to;
}

size_t strlen(const char *s)
{
    size_t n = 0;
    while (s[n]) n++;
    return n;
}

int strcmp(const char *a, const char *b)
{
    while (*a && *a == *b) a++, b++;
    return (unsigned char)*a - (unsigned char)*b;
}
