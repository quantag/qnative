/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QuantGames: the games' rules, circuits, simulator and radio packets (qgames.h). */
#include "qgames.h"
#include <string.h>

/* ---- the quantum die ---- */

/* the qubits of the die's bit j (value 1, 2, 4) */
static const uint8_t DIE[3] = {6, 3, 2}, PAIR[3] = {7, 4, 1}, BOB[3] = {8, 5, 0};

/* The die: ry puts qubit 2 at 1 with the probability 2/3; a Hadamard gate on qubit 3 controlled by it (ry, cz, ry)
 * and x on qubit 2 leave 00, 01, 10, 11 with the high bit 0 (2/3) and 00 with the high bit 1 (1/3) on them, and h
 * on qubit 6 makes the low bit either: 0 to 5, each 1/6. Then the entangled pairs (h, cx), and Alice's
 * measurement of each die qubit with its pair qubit in the Bell basis (cx, h). */
const char *qg_dice_circuit(void)
{
    return "ry 2 1.9106332; ry 3 -0.7853982; cz 2 3; ry 3 0.7853982; x 2; h 6; "
           "h 1; cx 1 0; h 4; cx 4 5; h 7; cx 7 8; "
           "cx 2 1; h 2; cx 3 4; h 3; cx 6 7; h 6";
}

static unsigned pick(unsigned run, const uint8_t *q)
{
    return (run >> q[0] & 1) | (run >> q[1] & 1) << 1 | (run >> q[2] & 1) << 2;
}

unsigned qg_dice_alice(unsigned run)
{
    return pick(run, PAIR) | pick(run, DIE) << 3;
}

unsigned qg_dice_raw(unsigned run)
{
    return pick(run, BOB);
}

int qg_dice_face(unsigned raw, unsigned alice)
{
    unsigned v = (raw ^ alice) & 7;
    return v < 6 ? (int)v + 1 : 0;
}

void qg_bits3(unsigned v, char out[4])
{
    out[0] = v & 4 ? '1' : '0', out[1] = v & 2 ? '1' : '0', out[2] = v & 1 ? '1' : '0', out[3] = 0;
}

/* ---- the simulator ---- */

/* the sine and cosine of an angle within a few turns: their series, after the angle is brought within pi */
static void sine_cosine(float a, float *s, float *c)
{
    const float pi = 3.14159265f;
    while (a > pi) a -= 2 * pi;
    while (a < -pi) a += 2 * pi;
    float h = a / 4, h2 = h * h; /* a quarter of the angle, where the series is exact to single precision */
    float sn = h * (1 - h2 / 6 * (1 - h2 / 20 * (1 - h2 / 42)));
    float cs = 1 - h2 / 2 * (1 - h2 / 12 * (1 - h2 / 30 * (1 - h2 / 56)));
    for (int i = 0; i < 2; i++) { /* doubled twice */
        float s2 = 2 * sn * cs, c2 = cs * cs - sn * sn;
        sn = s2, cs = c2;
    }
    *s = sn, *c = cs;
}

/* a real 2 x 2 matrix on qubit q, on the amplitudes whose bits `controls` are all 1 */
static void apply(qg_amp *s, int n, int q, unsigned controls, float m00, float m01, float m10, float m11)
{
    unsigned bit = 1u << q;
    for (unsigned i = 0; i < 1u << n; i++) {
        if (i & bit || (i & controls) != controls) continue;
        qg_amp a = s[i], b = s[i | bit];
        s[i].re = m00 * a.re + m01 * b.re, s[i].im = m00 * a.im + m01 * b.im;
        s[i | bit].re = m10 * a.re + m11 * b.re, s[i | bit].im = m10 * a.im + m11 * b.im;
    }
}

/* a number such as -0.7853982 at *p, which moves past it: 1 when there is one */
static int number(const char **p, float *out)
{
    const char *s = *p;
    float v = 0, scale = 1;
    int neg = *s == '-', digits = 0;
    if (neg) s++;
    for (; *s >= '0' && *s <= '9'; s++, digits++) v = v * 10 + (float)(*s - '0');
    if (*s == '.')
        for (s++; *s >= '0' && *s <= '9'; s++, digits++) v += (float)(*s - '0') * (scale /= 10);
    *p = s;
    *out = neg ? -v : v;
    return digits > 0;
}

static const char *spaces(const char *s)
{
    while (*s == ' ' || *s == '\n') s++;
    return s;
}

static int qubit(const char **p, int *q)
{
    const char *s = spaces(*p);
    if (*s < '0' || *s > '9') return 0;
    for (*q = 0; *s >= '0' && *s <= '9'; s++) *q = *q < 100 ? *q * 10 + (*s - '0') : *q;
    *p = s;
    return *q < QG_SIM_QUBITS;
}

int qg_sim(const char *text, qg_amp *state)
{
    const float r = 0.70710678f;
    int n = 0;
    for (int pass = 0; pass < 2; pass++) { /* the qubits first, then the gates */
        if (pass) {
            memset(state, 0, sizeof *state << n);
            state[0].re = 1;
        }
        for (const char *s = spaces(text); *s; s = spaces(s)) {
            char name[4] = "";
            float angle = 0, sn, cs;
            int k = 0, q[2] = {0, 0}, two;
            for (; *s >= 'a' && *s <= 'z'; s++)
                if (k < 3) name[k++] = *s;
            if (strcmp(name, "ry") && strcmp(name, "h") && strcmp(name, "x") && strcmp(name, "cx") && strcmp(name, "cz")) return 0;
            two = name[0] == 'c';
            if (!qubit(&s, &q[0]) || (two && (!qubit(&s, &q[1]) || q[0] == q[1]))) return 0;
            s = spaces(s);
            if (name[0] == 'r' && !number(&s, &angle)) return 0; /* ry: the qubit, then the angle */
            s = spaces(s);
            if (*s == ';') s++;
            else if (*s) return 0;
            for (int i = 0; i <= two; i++)
                if (q[i] + 1 > n) n = q[i] + 1;
            if (!pass) continue;
            if (name[0] == 'h') apply(state, n, q[0], 0, r, r, r, -r);
            else if (name[0] == 'x') apply(state, n, q[0], 0, 0, 1, 1, 0);
            else if (name[0] == 'r') {
                sine_cosine(angle / 2, &sn, &cs);
                apply(state, n, q[0], 0, cs, -sn, sn, cs);
            } else if (name[1] == 'x') apply(state, n, q[1], 1u << q[0], 0, 1, 1, 0);
            else apply(state, n, q[1], 1u << q[0], 1, 0, 0, -1);
        }
        if (!n) return 0;
    }
    return n;
}

unsigned qg_sample(const qg_amp *state, int n, float r)
{
    unsigned last = 0;
    for (unsigned i = 0; i < 1u << n; i++) {
        float p = state[i].re * state[i].re + state[i].im * state[i].im;
        if (p <= 0) continue;
        last = i;
        if (r < p) return i;
        r -= p;
    }
    return last; /* the rounding of the sum left a little of r */
}

/* ---- the radio's packets ---- */

static uint16_t crc16(const uint8_t *data, size_t len)
{
    uint16_t crc = 0xffff; /* CRC-16/CCITT-FALSE */
    for (size_t i = 0; i < len; i++) {
        crc ^= (uint16_t)(data[i] << 8);
        for (int b = 0; b < 8; b++) crc = (uint16_t)(crc & 0x8000 ? crc << 1 ^ 0x1021 : crc << 1);
    }
    return crc;
}

size_t qg_frame(const qg_packet *p, uint8_t *out)
{
    size_t len = p->len <= QG_PAYLOAD ? p->len : QG_PAYLOAD;
    out[0] = 'Q', out[1] = 'G', out[2] = p->type, out[3] = (uint8_t)len;
    memcpy(out + 4, p->data, len);
    uint16_t crc = crc16(out, len + 4);
    out[len + 4] = (uint8_t)(crc >> 8), out[len + 5] = (uint8_t)crc;
    return len + 6;
}

int qg_parse_more(qg_parser *ps, qg_packet *p)
{
    for (;;) { /* the bytes kept are the start of a frame, or are dropped up to the next that may be one */
        size_t n = ps->n, drop = 0;
        if (!n) return 0;
        if (ps->buf[0] != 'Q' || (n > 1 && ps->buf[1] != 'G') || (n > 3 && ps->buf[3] > QG_PAYLOAD)) drop = 1;
        else if (n > 3 && n >= (size_t)ps->buf[3] + 6) {
            size_t len = (size_t)ps->buf[3] + 6;
            uint16_t crc = crc16(ps->buf, len - 2);
            if (ps->buf[len - 2] == (uint8_t)(crc >> 8) && ps->buf[len - 1] == (uint8_t)crc) {
                p->type = ps->buf[2], p->len = ps->buf[3];
                memcpy(p->data, ps->buf + 4, p->len);
                memmove(ps->buf, ps->buf + len, n - len); /* what follows may be the next frame */
                ps->n = n - len;
                return 1;
            }
            drop = 1;
        }
        if (!drop) return 0;
        while (drop < n && ps->buf[drop] != 'Q') drop++;
        memmove(ps->buf, ps->buf + drop, n - drop);
        ps->n = n - drop;
    }
}

int qg_parse(qg_parser *ps, uint8_t byte, qg_packet *p)
{
    if (ps->n == QG_FRAME) ps->n = 0; /* cannot be: a whole frame is taken or dropped at once */
    ps->buf[ps->n++] = byte;
    return qg_parse_more(ps, p);
}

#define HELLO_LEN 35

void qg_hello_packet(const qg_hello *h, qg_packet *p)
{
    memset(p, 0, sizeof *p);
    p->type = QG_HELLO, p->len = HELLO_LEN;
    p->data[0] = (uint8_t)(h->session >> 8), p->data[1] = (uint8_t)h->session;
    p->data[2] = 1; /* the game: the die */
    p->data[3] = h->simulator, p->data[4] = h->runs, p->data[5] = h->run;
    memcpy(p->data + 6, h->device, 16);
    memcpy(p->data + 22, h->job, 12);
}

void qg_raw_packet(uint16_t session, int first, int count, const uint8_t *raw, qg_packet *p)
{
    memset(p, 0, sizeof *p);
    if (count > QG_RAW_RUNS) count = QG_RAW_RUNS;
    p->type = QG_RAW, p->len = (uint8_t)(4 + (count + 1) / 2);
    p->data[0] = (uint8_t)(session >> 8), p->data[1] = (uint8_t)session;
    p->data[2] = (uint8_t)first, p->data[3] = (uint8_t)count;
    for (int i = 0; i < count; i++) p->data[4 + i / 2] |= (uint8_t)((raw[first + i] & 7) << (i % 2 * 4));
}

void qg_bits_packet(uint16_t session, int run, unsigned alice, qg_packet *p)
{
    memset(p, 0, sizeof *p);
    p->type = QG_BITS, p->len = 4;
    p->data[0] = (uint8_t)(session >> 8), p->data[1] = (uint8_t)session;
    p->data[2] = (uint8_t)run, p->data[3] = (uint8_t)(alice & 63);
}

/* ---- Bob's side of the die ---- */

void qg_bob_start(qg_bob *bob)
{
    memset(bob, 0, sizeof *bob);
    bob->alice = -1;
}

int qg_bob_packet(qg_bob *bob, const qg_packet *p)
{
    if (p->len < 4) return QG_NOTHING;
    uint16_t session = (uint16_t)(p->data[0] << 8 | p->data[1]);
    if (p->type == QG_HELLO && p->len == HELLO_LEN && p->data[2] == 1) {
        int run = p->data[5], runs = p->data[4];
        if (runs > QG_RUNS_MAX || run >= runs) return QG_NOTHING;
        int same = bob->heard && bob->hello.session == session;
        if (same && bob->hello.run == run) return QG_NOTHING; /* said again */
        if (!same) memset(bob->known, 0, sizeof bob->known);
        bob->heard = 1;
        bob->hello.session = session, bob->hello.simulator = p->data[3] & 1;
        bob->hello.runs = (uint8_t)runs, bob->hello.run = (uint8_t)run;
        memcpy(bob->hello.device, p->data + 6, 16), bob->hello.device[16] = 0;
        memcpy(bob->hello.job, p->data + 22, 12), bob->hello.job[12] = 0;
        bob->alice = -1;
        return QG_NEW_DIE;
    }
    if (!bob->heard || bob->hello.session != session) return QG_NOTHING;
    if (p->type == QG_RAW) {
        int first = p->data[2], count = p->data[3];
        if (first + count > QG_RUNS_MAX || p->len != 4 + (count + 1) / 2) return QG_NOTHING;
        for (int i = 0; i < count; i++) {
            bob->raw[first + i] = p->data[4 + i / 2] >> (i % 2 * 4) & 7;
            bob->known[first + i] = 1;
        }
    } else if (p->type == QG_BITS && p->len == 4) {
        if (p->data[2] != bob->hello.run || bob->alice >= 0 || !bob->known[bob->hello.run]) return QG_NOTHING;
        bob->alice = p->data[3] & 63;
        return QG_THROWN;
    }
    return QG_NOTHING;
}

int qg_bob_raw(const qg_bob *bob)
{
    return bob->heard && bob->known[bob->hello.run] ? bob->raw[bob->hello.run] : -1;
}

int qg_bob_face(const qg_bob *bob)
{
    return qg_bob_raw(bob) >= 0 && bob->alice >= 0 ? qg_dice_face((unsigned)qg_bob_raw(bob), (unsigned)bob->alice) : -1;
}
