/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QuantGames: the screens (qg_draw.h). Alice's die is on the left of her screen and Bob's on the right of his: with
 * the two devices side by side, her bits leave towards him and reach him from her. */
#include "qg_draw.h"
#include <string.h>

/* the sine of a / 64 of a turn, times 127 */
static int isin(int a)
{
    static const int8_t Q[17] = {0, 12, 25, 37, 49, 60, 71, 81, 90, 98, 106, 112, 117, 122, 125, 126, 127};
    a &= 63;
    int s = a < 32 ? 1 : -1;
    a &= 31;
    return s * Q[a <= 16 ? a : 32 - a];
}

static int icos(int a)
{
    return isin(a + 16);
}

/* a number that looks random, from two that are not */
static unsigned mix(unsigned a, unsigned b)
{
    unsigned h = a * 2654435761u ^ (b + 0x9e3779b9u) * 40503u;
    h ^= h >> 13, h *= 0x5bd1e995u, h ^= h >> 15;
    return h;
}

static void rotated(int cx, int cy, int x, int y, int a, int *px, int *py)
{
    int c = icos(a), s = isin(a), rx = x * c - y * s, ry = x * s + y * c;
    *px = cx + (rx + (rx < 0 ? -63 : 63)) / 127;
    *py = cy + (ry + (ry < 0 ? -63 : 63)) / 127;
}

/* a line of every second point */
static void dotted(Canvas *canvas, int x0, int y0, int x1, int y1)
{
    int dx = x1 - x0, dy = y1 - y0, n = (dx < 0 ? -dx : dx) > (dy < 0 ? -dy : dy) ? (dx < 0 ? -dx : dx) : (dy < 0 ? -dy : dy);
    for (int i = 0; i <= n; i += 2) canvas_draw_dot(canvas, x0 + (n ? dx * i / n : 0), y0 + (n ? dy * i / n : 0));
}

/* the pips of a face on a grid of 3 x 3: bit 3 * row + column */
static const uint16_t PIPS[7] = {0, 0x010, 0x101, 0x111, 0x145, 0x155, 0x16d};

/* a die of half-width h turned by a (of 64): face 1 to 6 (0: no pips), or only its place (outline) */
static void die(Canvas *canvas, int cx, int cy, int h, int a, int face, int outline)
{
    int x[4], y[4];
    for (int k = 0; k < 4; k++) rotated(cx, cy, k == 0 || k == 3 ? -h : h, k < 2 ? -h : h, a, &x[k], &y[k]);
    for (int k = 0; k < 4; k++) {
        if (outline) dotted(canvas, x[k], y[k], x[(k + 1) & 3], y[(k + 1) & 3]);
        else canvas_draw_line(canvas, x[k], y[k], x[(k + 1) & 3], y[(k + 1) & 3]);
    }
    if (outline || face < 1 || face > 6) return;
    int d = h * 5 / 9;
    for (int k = 0; k < 9; k++)
        if (PIPS[face] >> k & 1) {
            int px, py;
            rotated(cx, cy, (k % 3 - 1) * d, (k / 3 - 1) * d, a, &px, &py);
            canvas_draw_box(canvas, px - 1, py - 1, 3, 3);
        }
}

/* the die as dust: at t = 0 its points are the die's, by t = of they have flown apart and are gone */
static void dust(Canvas *canvas, int cx, int cy, int h, int t, int of, unsigned seed)
{
    for (unsigned i = 0; i < 64; i++) {
        unsigned r = mix(i, seed);
        int sx = (int)(r % (unsigned)(2 * h + 1)) - h, sy = (int)((r >> 8) % (unsigned)(2 * h + 1)) - h;
        if ((int)((r >> 16) % (unsigned)of) < t) continue;
        int vx = sx * 3 + (int)((r >> 20) % 7) - 3, vy = sy * 3 + (int)((r >> 24) % 7) - 3;
        canvas_draw_dot(canvas, cx + sx + vx * t / 14, cy + sy + vy * t / 14);
    }
}

/* waves of a radio around a point, moving outwards */
static void waves(Canvas *canvas, int cx, int cy, int tick, int towards_right)
{
    for (int k = 0; k < 3; k++) {
        int r = 4 + (tick + k * 5) % 15;
        for (int a = -7; a <= 7; a += 1) {
            int x = r * icos(a) / 127, y = r * isin(a) / 127;
            if ((a + tick) & 1) canvas_draw_dot(canvas, cx + (towards_right ? x : -x), cy + y);
        }
    }
}

static void number(char *out, int v)
{
    char rev[12];
    int n = 0, k = 0;
    if (v < 0) v = 0;
    do rev[n++] = (char)('0' + v % 10);
    while ((v /= 10));
    while (n) out[k++] = rev[--n];
    out[k] = 0;
}

static void join(char *out, size_t len, const char *a, const char *b)
{
    size_t n = strlen(out);
    for (const char *s = a; s; s = s == a ? b : NULL)
        for (size_t i = 0; s[i] && n + 1 < len; i++) out[n++] = s[i];
    out[n] = 0;
}

/* Alice's six bits: the three of her die qubits, then the three of her pair qubits */
static void alice_bits(unsigned alice, char *out)
{
    qg_bits3(alice >> 3, out);
    out[3] = ' ';
    qg_bits3(alice, out + 4);
}

static void header(Canvas *canvas, const char *title, const char *right)
{
    canvas_set_font(canvas, FontPrimary);
    canvas_draw_str(canvas, 0, 9, title);
    canvas_set_font(canvas, FontSecondary);
    canvas_draw_str_aligned(canvas, 127, 9, AlignRight, AlignBottom, right);
    canvas_draw_line(canvas, 0, 11, 127, 11);
}

/* where the circuit runs, for the top right corner */
static const char *where(const qg_game *g)
{
    if (g->screen >= QG_B_LISTEN && g->screen <= QG_B_FACE)
        return !g->bob.heard ? "" : g->bob.hello.simulator ? "Simulator" : g->bob.hello.device;
    return g->simulator ? "Simulator" : g->connected ? "Connected to IBM" : "IBM Quantum";
}

#define AX 28 /* Alice's die */
#define BX 100 /* Bob's */
#define DY 36
#define DH 12
#define TEXT_A 52 /* Alice's text, right of her die */

static void menu(Canvas *canvas, const qg_game *g)
{
    static const char *const ITEM[2] = {"Quantum die: Alice", "Quantum die: Bob"};
    header(canvas, "QuantGames", "");
    for (int i = 0; i < 3; i++) {
        const char *text = i < 2 ? ITEM[i] : g->simulator ? "Qubits: simulator" : "Qubits: IBM Quantum";
        if (i == g->item) canvas_draw_str(canvas, 0, 23 + 11 * i, ">");
        canvas_draw_str(canvas, 8, 23 + 11 * i, text);
    }
    die(canvas, 118, 54, 6, 0, 0, 1);
    canvas_draw_str(canvas, 0, 62, "Two devices, one die");
}

static void alice(Canvas *canvas, const qg_game *g)
{
    char text[40], bits[8];
    int t = g->tick;
    header(canvas, "Alice", where(g));
    alice_bits(g->run < g->runs ? qg_dice_alice(g->outcome[g->run]) : 0, bits);
    switch (g->screen) {
    case QG_A_SPIN:
        die(canvas, AX, DY, DH, t * 3, t / 2 % 6 + 1, 0);
        canvas_draw_str(canvas, TEXT_A, 24, "All six faces");
        canvas_draw_str(canvas, TEXT_A, 34, "at once: a die");
        canvas_draw_str(canvas, TEXT_A, 44, "not thrown yet");
        canvas_draw_str(canvas, 0, 62, "OK: teleport it to Bob");
        break;
    case QG_A_WAIT: /* three entangled pairs grow from Alice towards Bob */
        die(canvas, 20, 33, 10, t * 3, t / 2 % 6 + 1, 0);
        die(canvas, 108, 33, 10, 0, 0, 1);
        for (int k = 0; k < 3; k++) {
            int reach = t * 3 - k * 10;
            for (int x = 36; x <= 92 && x - 36 <= reach; x++)
                canvas_draw_dot(canvas, x, 25 + 8 * k + 2 * isin((x + t * (k + 2)) * 5) / 127);
        }
        text[0] = 0;
        join(text, sizeof text, "Entangling 3 pairs", "");
        canvas_draw_str(canvas, 0, 62, text);
        if (!g->simulator) canvas_draw_str_aligned(canvas, 127, 62, AlignRight, AlignBottom, g->state);
        break;
    case QG_A_VANISH:
        if (t < 5) die(canvas, AX, DY, DH + (t & 1), 0, 0, 0);
        else dust(canvas, AX, DY, DH, t - 5, QG_T_VANISH - 5, g->session + (unsigned)g->run);
        canvas_draw_str(canvas, TEXT_A, 24, "Measured!");
        canvas_draw_str(canvas, TEXT_A, 34, "Her die is gone");
        if (t > 8) {
            text[0] = 0;
            join(text, sizeof text, "bits ", bits);
            canvas_draw_str(canvas, TEXT_A, 46, text);
        }
        break;
    case QG_A_FLY:
        die(canvas, AX, DY, DH, 0, 0, 1);
        for (int i = 0; i < 7; i++) { /* the bits leave to the right, one behind another */
            int x = 44 + t * 5 - i * 9;
            char one[2] = {bits[6 - i], 0};
            if (i != 3 && x >= 44 && x < 112) canvas_draw_str(canvas, x, 34 + isin(x * 4) * 2 / 127, one);
        }
        waves(canvas, 112, 31, t, 1);
        canvas_draw_str(canvas, 0, 62, "6 bits to Bob by radio");
        break;
    default: /* QG_A_SENT */
        die(canvas, AX, DY, DH, 0, 0, 1);
        canvas_draw_str(canvas, TEXT_A, 24, "The die is");
        canvas_draw_str(canvas, TEXT_A, 34, "with Bob now");
        text[0] = 0;
        join(text, sizeof text, "bits ", bits);
        canvas_draw_str(canvas, TEXT_A, 46, text);
        canvas_draw_str(canvas, 0, 62, "OK: next die");
        number(text, g->run + 1);
        number(bits, g->runs);
        join(text, sizeof text, "/", bits);
        canvas_draw_str_aligned(canvas, 127, 62, AlignRight, AlignBottom, text);
    }
}

static void bob(Canvas *canvas, const qg_game *g)
{
    char text[40], a[4], b[4];
    int t = g->tick, raw = qg_bob_raw(&g->bob), face = qg_bob_face(&g->bob);
    header(canvas, "Bob", where(g));
    switch (g->screen) {
    case QG_B_LISTEN:
        die(canvas, BX, DY, DH, 0, 0, 1);
        waves(canvas, 78, DY, t, 0);
        canvas_draw_str(canvas, 0, 24, "Waiting for");
        canvas_draw_str(canvas, 0, 34, "Alice's die");
        break;
    case QG_B_NOISE: /* the die is in his qubits, and they read as noise */
        die(canvas, BX, DY, DH, 0, (int)(mix((unsigned)t / 2, 7) % 6) + 1, 0);
        for (unsigned i = 0; i < 10; i++) {
            unsigned r = mix(i, (unsigned)t / 2);
            canvas_draw_dot(canvas, BX - DH + 1 + (int)(r % (2 * DH - 1)), DY - DH + 1 + (int)((r >> 8) % (2 * DH - 1)));
        }
        canvas_draw_str(canvas, 0, 24, "The die is here,");
        text[0] = 0;
        if (raw >= 0) qg_bits3((unsigned)raw, a), join(text, sizeof text, "my qubits: ", a);
        canvas_draw_str(canvas, 0, 34, text);
        canvas_draw_str(canvas, 0, 44, "Noise, until");
        canvas_draw_str(canvas, 0, 54, "Alice's bits come");
        break;
    case QG_B_ARRIVE:
        if (t < 16) { /* her bits come in from the left */
            char bits[8];
            alice_bits((unsigned)g->bob.alice, bits);
            for (int i = 0; i < 7; i++) {
                int x = t * 6 - i * 9;
                char one[2] = {bits[6 - i], 0};
                if (i != 3 && x >= 0 && x < BX - DH - 6) canvas_draw_str(canvas, x, 34 + isin(x * 4) * 2 / 127, one);
            }
            die(canvas, BX, DY, DH, 0, (int)(mix((unsigned)t / 2, 7) % 6) + 1, 0);
        } else if (t < 28) dust(canvas, BX, DY, DH, 28 - t, 14, g->bob.hello.session + g->bob.hello.run);
        else { /* it tumbles, slower and slower, onto its face */
            int left = QG_T_ARRIVE - t;
            die(canvas, BX, DY, DH, left * left / 4, face, 0);
        }
        canvas_draw_str(canvas, 0, 62, "Alice's bits came");
        break;
    default: /* QG_B_FACE */
        die(canvas, BX, DY, DH + 1, 0, face, 0);
        if (face <= 0) canvas_draw_str_aligned(canvas, BX, DY, AlignCenter, AlignCenter, "?");
        qg_bits3((unsigned)raw, a), qg_bits3((unsigned)g->bob.alice, b);
        text[0] = 0;
        join(text, sizeof text, a, " xor ");
        join(text, sizeof text, b, "");
        canvas_draw_str(canvas, 0, 24, text);
        qg_bits3((unsigned)(raw ^ g->bob.alice), a);
        text[0] = 0;
        join(text, sizeof text, "= ", a);
        if (face > 0) number(b, face), join(text, sizeof text, ": face ", b);
        else join(text, sizeof text, ": no face", "");
        canvas_draw_str(canvas, 0, 34, text);
        if (face <= 0) canvas_draw_str(canvas, 0, 44, "(a device error)");
        text[0] = 0;
        for (int f = 1; f <= 6; f++) { /* the faces thrown so far */
            number(a, f), number(b, g->tally[f]);
            join(text, sizeof text, a, ":");
            join(text, sizeof text, b, f < 6 ? " " : "");
        }
        canvas_draw_str(canvas, 0, 62, text);
    }
}

void qg_draw(Canvas *canvas, const qg_game *g)
{
    char row[40];
    canvas_set_font(canvas, FontSecondary);
    if (g->screen == QG_MENU) menu(canvas, g);
    else if (g->screen == QG_ERROR) {
        header(canvas, "QuantGames", "");
        const char *text = g->error;
        for (int y = 22; *text && y <= 62; y += 10) { /* broken at spaces */
            size_t fit = 0, n = 0;
            for (;;) {
                size_t next = n;
                while (text[next] && text[next] != ' ') next++;
                if (next >= sizeof row) break;
                memcpy(row, text, next), row[next] = 0;
                if (canvas_string_width(canvas, row) > 127 && fit) break;
                fit = next;
                if (!text[next]) break;
                n = next + 1;
            }
            if (!fit) fit = strlen(text) < sizeof row - 1 ? strlen(text) : sizeof row - 1;
            memcpy(row, text, fit), row[fit] = 0;
            canvas_draw_str(canvas, 0, y, row);
            text += fit;
            while (*text == ' ') text++;
        }
    } else if (g->screen < QG_B_LISTEN) alice(canvas, g);
    else bob(canvas, g);
}
