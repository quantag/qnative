/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Flipper Zero: the simulator of the app's circuit (qflip_sim.h). */
#include "qflip_sim.h"
#include <stdio.h>
#include <string.h>

#define R2 0.70710678f /* 1 / sqrt(2) */

typedef qf_amp amp;

/* the 2 x 2 matrices of the gates, rows first */
static const amp MATRIX[QF_GATES][4] = {
    [QF_H] = {{R2, 0}, {R2, 0}, {R2, 0}, {-R2, 0}},
    [QF_X] = {{0, 0}, {1, 0}, {1, 0}, {0, 0}},
    [QF_Y] = {{0, 0}, {0, -1}, {0, 1}, {0, 0}},
    [QF_Z] = {{1, 0}, {0, 0}, {0, 0}, {-1, 0}},
    [QF_S] = {{1, 0}, {0, 0}, {0, 0}, {0, 1}},
    [QF_T] = {{1, 0}, {0, 0}, {0, 0}, {R2, R2}},
};
static const char *const LETTER[QF_GATES] = {"", "H", "X", "Y", "Z", "S", "T", "*"};
static const char *const NAME[QF_GATES] = {"", "h", "x", "y", "z", "s", "t", ""};

/* each example: its columns, a letter for each qubit from q0 (. none, * a control dot) */
static const struct {
    const char *name, *columns;
} EXAMPLE[QF_EXAMPLES] = {
    {"Bell pair", "H... *X.."},
    {"GHZ state", "H... *X.. .*X. ..*X"},
    {"Random number", "HHHH"},
    /* f(x) = x0 xor x1, a balanced function, on q2; q0 and q1 both 1 say "balanced" after one call of f */
    {"Deutsch-Jozsa", "..X. HHH. *.X. .*X. HHH."},
    /* the secret 101 in f(x) = s.x on q3: q0 to q2 give it after one call of f */
    {"Bernstein-Vazirani", "...X HHHH *..X ..*X HHHH"},
    /* the marked item 11 of 4: found by one step */
    {"Grover search", "HH.. *Z.. HH.. ZZ.. *Z.. HH.."},
    /* the 1 of q0 arrives on q2; the corrections are controlled gates, not measurements */
    {"Teleportation", "XH.. .*X. *X.. H... .*X. *.Z."},
    /* of a pattern with period 2 (q0 its highest bit): the answers 0 and 4 */
    {"Fourier transform", "HH.. H... S*.. T.*. .H.. .S*. ..H."},
};

const char *qf_example_name(int i)
{
    return i >= 0 && i < QF_EXAMPLES ? EXAMPLE[i].name : "";
}

void qf_example(int i, qf_circuit *c)
{
    memset(c, 0, sizeof *c);
    if (i < 0 || i >= QF_EXAMPLES) return;
    int col = 0, q = 0;
    for (const char *p = EXAMPLE[i].columns; *p && col < QF_COLS; p++) {
        if (*p == ' ') {
            col++, q = 0;
            continue;
        }
        for (int g = QF_H; g < QF_GATES && q < QF_QUBITS; g++)
            if (LETTER[g][0] == *p) c->cell[col][q] = (uint8_t)g;
        q++;
    }
}

const char *qf_letter(int gate)
{
    return gate >= 0 && gate < QF_GATES ? LETTER[gate] : "";
}

unsigned qf_controls(const qf_circuit *c, int col)
{
    unsigned m = 0;
    for (int q = 0; q < QF_QUBITS; q++)
        if (c->cell[col][q] == QF_CTRL) m |= 1u << q;
    return m;
}

static amp mul(amp a, amp b)
{
    return (amp){a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re};
}

int qf_qubits(const qf_circuit *c)
{
    int n = 1;
    for (int col = 0; col < QF_COLS; col++)
        for (int q = n; q < QF_QUBITS; q++)
            if (c->cell[col][q]) n = q + 1;
    return n;
}

/* the gate on qubit t of n, where every qubit of controls is 1 */
static void apply(amp *s, int n, int gate, int t, unsigned controls)
{
    const amp *u = MATRIX[gate];
    unsigned bit = 1u << t, states = 1u << n;
    for (unsigned i = 0; i < states; i++) {
        if ((i & bit) || (i & controls) != controls) continue;
        amp a = s[i], b = s[i | bit], x = mul(u[0], a), y = mul(u[1], b);
        s[i] = (amp){x.re + y.re, x.im + y.im};
        x = mul(u[2], a), y = mul(u[3], b);
        s[i | bit] = (amp){x.re + y.re, x.im + y.im};
    }
}

void qf_run(const qf_circuit *c, int n, qf_amp *s)
{
    memset(s, 0, sizeof *s << n);
    s[0].re = 1;
    for (int col = 0; col < QF_COLS; col++) {
        unsigned controls = qf_controls(c, col);
        for (int q = 0; q < n; q++) {
            int g = c->cell[col][q];
            if (g > QF_NONE && g < QF_CTRL) apply(s, n, g, q, controls);
        }
    }
}

float qf_probability(const qf_amp *s, int i)
{
    return s[i].re * s[i].re + s[i].im * s[i].im;
}

void qf_outcome(int i, int n, char *out)
{
    for (int q = 0; q < n; q++) out[n - 1 - q] = (i >> q) & 1 ? '1' : '0';
    out[n] = 0;
}

int qf_sample(const qf_amp *s, int n, float r)
{
    int most = 0;
    float top = 0;
    for (int i = 0; i < 1 << n; i++) {
        float p = qf_probability(s, i);
        if (p <= 0) continue;
        if (p > top) top = p, most = i;
        if (r < p) return i;
        r -= p;
    }
    return most; /* r beyond the sum by its rounding: the likeliest outcome */
}

/* adds a statement to out ("; " between two); 0 when it does not fit */
static int add(char *out, size_t len, const char *text)
{
    size_t at = strlen(out);
    int n = snprintf(out + at, len - at, "%s%s", at ? "; " : "", text);
    return n >= 0 && (size_t)n < len - at;
}

int qf_column_text(const qf_circuit *c, int col, char *out, size_t len)
{
    unsigned controls = qf_controls(c, col);
    int n = 0, ok = 1;
    char list[3 * QF_QUBITS + 1] = "", one[3 * QF_QUBITS + 8];
    for (int q = 0; q < QF_QUBITS; q++)
        if (controls >> q & 1) n++, snprintf(list + strlen(list), sizeof list - strlen(list), "%d ", q);
    if (len) out[0] = 0;
    for (int q = 0; q < QF_QUBITS; q++) {
        int g = c->cell[col][q];
        if (g <= QF_NONE || g >= QF_CTRL) continue;
        if (!n) snprintf(one, sizeof one, "%s %d", NAME[g], q);
        else if (n == 1 && (g == QF_X || g == QF_Z)) snprintf(one, sizeof one, "c%s %s%d", NAME[g], list, q);
        else if (n == 2 && g == QF_X) snprintf(one, sizeof one, "ccx %s%d", list, q);
        else snprintf(one, sizeof one, "c-%s %s%d", NAME[g], list, q), ok = 0;
        if (!add(out, len, one)) return 0;
    }
    return ok;
}

int qf_circuit_text(const qf_circuit *c, char *out, size_t len)
{
    char col[QF_COLUMN_TEXT];
    int ok = 1;
    if (len) out[0] = 0;
    for (int i = 0; i < QF_COLS; i++) {
        ok &= qf_column_text(c, i, col, sizeof col);
        if (col[0] && !add(out, len, col)) return 0;
    }
    return ok;
}
