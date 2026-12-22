/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QISA 2.0, draft: a text (include/qisa2.h, docs/qisa2_draft.md) executed on a state vector, in one header of plain
 * C99. Every entry becomes the two letters R(P, t) and M(P) or an action equal to its expansion: the vocabulary of
 * section 4, words of the text with their powers and inverses, controls, oracles by table in their three forms,
 * conditions in their three forms, parameters.
 *
 *   qisa2_letters_run    QRUN: shots runs of the text at one row of parameters; the classical bits of each run
 *   qisa2_letters_mean   QMEAN: the mean of the observable in word h, exact
 *
 * Both return 1, or 2 with *why set: the text is refused. Up to QISA2_LETTERS_QUBITS qubits. */
#ifndef QISA2_LETTERS_H
#define QISA2_LETTERS_H
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "qisa2.h"

#define QISA2_LETTERS_QUBITS 20
#define QL_PI 3.14159265358979323846

typedef struct {
    const qisa_text *t;
    uint32_t row;
    long N;
    double *re, *im;
    uint64_t bits, *seed;
    const char *why;                     /* the first refusal */
    long work;                           /* letters and expansions left before the text counts as too long */
} ql_state;
typedef struct { qisa_entry *e; long n, cap; } ql_list;

static int ql_fail(ql_state *s, const char *why) { if (!s->why) s->why = why; return -1; }
static int ql_pop(uint64_t v) { int n = 0; for (; v; v &= v - 1) n++; return n; }
static int ql_qubits(uint64_t m, int *q) { int n = 0; for (int i = 0; i < 64; i++) if (m >> i & 1) q[n++] = i; return n; }
static uint64_t ql_pext(uint64_t v, const int *q, int n) { uint64_t r = 0; for (int j = 0; j < n; j++) r |= (v >> q[j] & 1) << j; return r; }
static uint64_t ql_pdep(uint64_t v, const int *q, int n) { uint64_t r = 0; for (int j = 0; j < n; j++) r |= (v >> j & 1) << q[j]; return r; }
static double ql_uniform(uint64_t *seed)                                       /* splitmix64 */
{
    uint64_t z = (*seed += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return (double)((z ^ (z >> 31)) >> 11) / 9007199254740992.0;
}

/* ---------------------------------------------------------------- the letters */
/* (P psi)_i = w * sign(j) * psi_j with j = i ^ x, w = i^|x & z|, sign(j) = (-1)^|j & z| */
static void ql_w(uint64_t x, uint64_t z, double *wr, double *wi)
{
    static const double r[4] = {1, 0, -1, 0}, i[4] = {0, 1, 0, -1};
    *wr = r[ql_pop(x & z) & 3]; *wi = i[ql_pop(x & z) & 3];
}

/* R(P, t) = cos t - i sin t P, where the qubits of the mask c are 1 */
static void ql_rot(ql_state *s, uint64_t x, uint64_t z, double t, uint64_t c)
{
    double co = cos(t), si = sin(t), wr, wi;
    ql_w(x, z, &wr, &wi);
    for (long i = 0; i < s->N; i++) {
        long j = i ^ (long)x;
        if (((uint64_t)i & c) != c || j < i) continue;
        double si_i = ql_pop((uint64_t)i & z) & 1 ? -1 : 1, si_j = ql_pop((uint64_t)j & z) & 1 ? -1 : 1;
        double ar = s->re[i], ai = s->im[i], br = s->re[j], bi = s->im[j];
        /* (P psi)_i = w sign(j) psi_j, (P psi)_j = w sign(i) psi_i; times -i sin t */
        double pir = si_j * (wr * br - wi * bi), pii = si_j * (wr * bi + wi * br);
        double pjr = si_i * (wr * ar - wi * ai), pji = si_i * (wr * ai + wi * ar);
        if (j == i) { s->re[i] = co * ar + si * pii; s->im[i] = co * ai - si * pir; continue; }
        s->re[i] = co * ar + si * pii; s->im[i] = co * ai - si * pir;
        s->re[j] = co * br + si * pji; s->im[j] = co * bi - si * pjr;
    }
}

/* M(P): 0 for the eigenvalue +1, with probability (1 + <P>) / 2; the state is projected */
static int ql_measure(ql_state *s, uint64_t x, uint64_t z)
{
    double wr, wi, mean = 0, norm = 0;
    ql_w(x, z, &wr, &wi);
    for (long i = 0; i < s->N; i++) {
        long j = i ^ (long)x;
        double sg = ql_pop((uint64_t)j & z) & 1 ? -1 : 1;
        double pr = sg * (wr * s->re[j] - wi * s->im[j]), pi = sg * (wr * s->im[j] + wi * s->re[j]);
        mean += s->re[i] * pr + s->im[i] * pi;
    }
    int b = ql_uniform(s->seed) < (1 + mean) / 2 ? 0 : 1;
    double sign = b ? -1 : 1;
    for (long i = 0; i < s->N; i++) {
        long j = i ^ (long)x;
        if (j < i) continue;
        double si_i = ql_pop((uint64_t)i & z) & 1 ? -1 : 1, si_j = ql_pop((uint64_t)j & z) & 1 ? -1 : 1;
        double ar = s->re[i], ai = s->im[i], br = s->re[j], bi = s->im[j];
        double pir = si_j * (wr * br - wi * bi), pii = si_j * (wr * bi + wi * br);
        double pjr = si_i * (wr * ar - wi * ai), pji = si_i * (wr * ai + wi * ar);
        s->re[i] = (ar + sign * pir) / 2; s->im[i] = (ai + sign * pii) / 2;
        if (j != i) { s->re[j] = (br + sign * pjr) / 2; s->im[j] = (bi + sign * pji) / 2; }
    }
    for (long i = 0; i < s->N; i++) norm += s->re[i] * s->re[i] + s->im[i] * s->im[i];
    norm = norm > 0 ? 1 / sqrt(norm) : 0;
    for (long i = 0; i < s->N; i++) { s->re[i] *= norm; s->im[i] *= norm; }
    return b;
}

static void ql_reset(ql_state *s, int q)
{
    if (!ql_measure(s, 0, 1ULL << q)) return;
    for (long i = 0; i < s->N; i++)                                            /* it read 1: X */
        if (!(i >> q & 1)) {
            long j = i | 1L << q;
            s->re[i] = s->re[j]; s->im[i] = s->im[j]; s->re[j] = s->im[j] = 0;
        }
}

/* ---------------------------------------------------------------- the oracle, by its table */
static int ql_oracle(ql_state *s, const qisa_entry *e, uint64_t c, int inv)
{
    const qisa_text *t = s->t;
    int in[64], out[64], form = e->flags & QISA_FORM;
    if (e->n >= t->oracles) return ql_fail(s, "an oracle outside the text");
    const qisa_oracle *o = &t->o[e->n];
    const uint64_t *f = (const uint64_t *)o->f;
    int ni = ql_qubits(e->x, in), no = ql_qubits(e->z, out);
    if (o->lift != QISA_LIFT_TABLE || !f) return ql_fail(s, "this runtime takes an oracle by its table");
    if (ni != (int)o->in_bits || (e->x & e->z) || ((e->x | e->z) & c)) return ql_fail(s, "the registers of an oracle");
    if ((form == QISA_BIT && no != (int)o->out_bits) || (form == QISA_ANGLE && no != 1) || !form) return ql_fail(s, "the form of an oracle");
    double sign = inv ? -1 : 1;
    for (long i = 0; i < s->N; i++) {
        if (((uint64_t)i & c) != c) continue;
        uint64_t v = f[ql_pext((uint64_t)i, in, ni)];
        if (form == QISA_PHASE) {                                              /* e^(-i t f(x)) */
            double a = -sign * e->t * (double)v, co = cos(a), si = sin(a), r = s->re[i], m = s->im[i];
            s->re[i] = co * r - si * m; s->im[i] = co * m + si * r;
        } else if (form == QISA_BIT) {                                         /* |x, y> -> |x, y xor f(x)> */
            long j = i ^ (long)ql_pdep(v, out, no);
            if (j > i) { double r = s->re[i], m = s->im[i]; s->re[i] = s->re[j]; s->im[i] = s->im[j]; s->re[j] = r; s->im[j] = m; }
        } else if (!(i >> out[0] & 1)) {                                       /* exp(-i t f(x) Y / 2) on the qubit of z */
            long j = i | 1L << out[0];
            double a = sign * e->t * (double)v / 2, co = cos(a), si = sin(a);
            double ar = s->re[i], ai = s->im[i], br = s->re[j], bi = s->im[j];
            s->re[i] = co * ar - si * br; s->im[i] = co * ai - si * bi;
            s->re[j] = si * ar + co * br; s->im[j] = si * ai + co * bi;
        }
    }
    return 0;
}

/* ---------------------------------------------------------------- the vocabulary, as entries (section 4) */
static void ql_push(ql_list *l, qisa_entry e)
{
    if (l->n == l->cap) { l->cap = l->cap ? 2 * l->cap : 32; l->e = (qisa_entry *)realloc(l->e, sizeof *l->e * (size_t)l->cap); }
    l->e[l->n++] = e;
}
static void ql_r(ql_list *l, uint64_t x, uint64_t z, double t) { ql_push(l, (qisa_entry){QISA_R, 0, 0, 0, 0, t, x, z}); }
static void ql_std(ql_list *l, int n, int flags, int c, int p, double t, uint64_t x, uint64_t z)
{
    ql_push(l, (qisa_entry){QISA_W, (uint8_t)(QISA_STD | flags), (uint16_t)n, (uint16_t)c, (uint16_t)p, t, x, z});
}
static void ql_call(ql_list *l, int word, int flags, int c, double power)
{
    ql_push(l, (qisa_entry){QISA_W, (uint8_t)flags, (uint16_t)word, (uint16_t)c, 0, power, 0, 0});
}

/* a word of plain R entries: a Hamiltonian */
static int ql_plain(const qisa_word *h)
{
    for (uint32_t j = 0; j < h->entries; j++) if (h->e[j].kind != QISA_R || h->e[j].flags) return 0;
    return 1;
}

/* LCU: PREP, SELECT, PREP inverse of the word h on the ancillas of the mask anc */
static int ql_lcu(ql_state *s, ql_list *l, const qisa_word *h, uint64_t anc)
{
    int qa[64], a = 1, L = (int)h->entries, na = ql_qubits(anc, qa);
    double lam = 0, w[256] = {0}, ang[256];
    while ((1 << a) < L) a++;
    if (L < 1 || L > 256 || !ql_plain(h) || na != a) return ql_fail(s, "LCU: a word of 1 to 256 plain R entries and its ancillas");
    for (int k = 0; k < L; k++) { lam += fabs(h->e[k].t); if ((h->e[k].x | h->e[k].z) & anc) return ql_fail(s, "LCU: the ancillas stand outside the strings"); }
    if (lam == 0) return ql_fail(s, "LCU: a word with a weight");
    for (int k = 0; k < L; k++) w[k] = fabs(h->e[k].t) / lam;
    long first = l->n;
    for (int b = a - 1; b >= 0; b--) {                                         /* PREP */
        int m = a - 1 - b, M = 1 << m;
        for (int v = 0; v < M; v++) {
            double p0 = 0, p1 = 0;
            for (int k = 0; k < 1 << a; k++) if (k >> (b + 1) == v) { if (k >> b & 1) p1 += w[k]; else p0 += w[k]; }
            ang[v] = p0 + p1 > 0 ? 2 * atan2(sqrt(p1), sqrt(p0)) : 0;
        }
        for (int hh = 1; hh < M; hh *= 2)                                       /* the Walsh coefficients of the angles */
            for (int v = 0; v < M; v += 2 * hh)
                for (int j = v; j < v + hh; j++) { double p = ang[j], q = ang[j + hh]; ang[j] = p + q; ang[j + hh] = p - q; }
        for (int S = 0; S < M; S++) {
            uint64_t zs = 0, y = 1ULL << qa[b];
            for (int j = 0; j < m; j++) if (S >> j & 1) zs |= 1ULL << qa[b + 1 + j];
            if (fabs(ang[S] / M) > 1e-15) ql_r(l, y, zs | y, ang[S] / M / 2);
        }
    }
    long prep = l->n - first;
    for (int k = 0; k < L; k++) {                                              /* SELECT */
        const qisa_entry *e = &h->e[k];
        double sg = e->t < 0 ? -1 : 1;
        for (int S = 0; S < 1 << a; S++) {
            double g = (ql_pop((uint64_t)(S & k)) & 1 ? -1 : 1) * QL_PI / (double)(1 << (a + 1));
            uint64_t zs = ql_pdep((uint64_t)S, qa, a);
            if (!(e->x | e->z)) { if (sg < 0) ql_r(l, 0, zs, 2 * g); }
            else { ql_r(l, 0, zs, g); ql_r(l, e->x, e->z | zs, -sg * g); }
        }
    }
    for (long j = prep - 1; j >= 0; j--) ql_r(l, l->e[first + j].x, l->e[first + j].z, -l->e[first + j].t);
    return 0;
}

/* the expansion of the vocabulary word e, a word of index wi calling it; *extra: more controls (MCX) */
static int ql_vocabulary(ql_state *s, const qisa_entry *e, uint32_t wi, ql_list *l, uint64_t *extra)
{
    const qisa_text *t = s->t;
    int q[64], k = ql_qubits(e->x, q);
    double a;
    *extra = 0;
    switch (e->n) {
    case QISA_X: case QISA_Y: case QISA_Z:
        for (int j = 0; j < k; j++) {
            uint64_t b = 1ULL << q[j];
            ql_r(l, 0, 0, -QL_PI / 2); ql_r(l, e->n != QISA_Z ? b : 0, e->n != QISA_X ? b : 0, QL_PI / 2);
        }
        return 0;
    case QISA_H:
        for (int j = 0; j < k; j++) { uint64_t b = 1ULL << q[j]; ql_r(l, 0, 0, -QL_PI / 2); ql_r(l, 0, b, QL_PI / 2); ql_r(l, b, b, QL_PI / 4); }
        return 0;
    case QISA_S: case QISA_T: case QISA_P:
        a = e->n == QISA_S ? QL_PI / 4 : e->n == QISA_T ? QL_PI / 8 : e->t / 2;
        for (int j = 0; j < k; j++) { ql_r(l, 0, 0, -a); ql_r(l, 0, 1ULL << q[j], a); }
        return 0;
    case QISA_SX:
        for (int j = 0; j < k; j++) { ql_r(l, 0, 0, -QL_PI / 4); ql_r(l, 1ULL << q[j], 0, QL_PI / 4); }
        return 0;
    case QISA_SWAP:
        if (k != 2) return ql_fail(s, "SWAP takes two qubits");
        ql_r(l, 0, 0, -QL_PI / 4); ql_r(l, e->x, 0, QL_PI / 4); ql_r(l, e->x, e->x, QL_PI / 4); ql_r(l, 0, e->x, QL_PI / 4);
        return 0;
    case QISA_MCX:
        if (k != 1 || (e->x & e->z)) return ql_fail(s, "MCX takes one target and its controls");
        ql_std(l, QISA_X, 0, 0, 0, 0, e->x, 0);
        *extra = e->z;
        return 0;
    case QISA_SPREAD:
        for (int j = 0; j < k; j++) ql_r(l, 1ULL << q[j], 1ULL << q[j], QL_PI / 4);
        return 0;
    case QISA_REFLECT: case QISA_EVOLVE: case QISA_QPE: case QISA_LCU:
        if (e->p <= wi || e->p >= t->words) return ql_fail(s, "a word calls words with a larger index");
        if (e->n == QISA_REFLECT) {
            ql_call(l, e->p, QISA_INV, 0, 1); ql_std(l, QISA_ZERO_MARK, 0, 0, 0, 0, e->x, 0); ql_call(l, e->p, 0, 0, 1);
        } else if (e->n == QISA_QPE) {
            if (k > 30) return ql_fail(s, "QPE: a phase register of up to 30 qubits");
            ql_std(l, QISA_SPREAD, 0, 0, 0, 0, e->x, 0);
            for (int j = 0; j < k; j++) ql_call(l, e->p, QISA_CTRL, q[j], (double)(1L << j));
            ql_std(l, QISA_IQFT, 0, 0, 0, 0, e->x, 0);
        } else if (e->n == QISA_EVOLVE) {
            const qisa_word *h = &t->w[e->p];
            long steps = (long)e->z, L = (long)h->entries;
            if (steps < 1 || steps > 1000000 || L < 1 || !ql_plain(h)) return ql_fail(s, "EVOLVE takes a word of plain R entries and a number of steps");
            double d = e->t / (double)steps;
            for (long st = 0; st < steps; st++) {
                for (long j = 0; j < L - 1; j++) ql_r(l, h->e[j].x, h->e[j].z, h->e[j].t * d / 2);
                ql_r(l, h->e[L - 1].x, h->e[L - 1].z, h->e[L - 1].t * d);
                for (long j = L - 2; j >= 0; j--) ql_r(l, h->e[j].x, h->e[j].z, h->e[j].t * d / 2);
            }
        } else return ql_lcu(s, l, &t->w[e->p], e->x);
        return 0;
    case QISA_QFT:
        for (int hi = k - 1; hi >= 0; hi--) {
            ql_std(l, QISA_H, 0, 0, 0, 0, 1ULL << q[hi], 0);
            for (int lo = hi - 1; lo >= 0; lo--) ql_std(l, QISA_P, QISA_CTRL, q[lo], 0, QL_PI / (double)(1L << (hi - lo)), 1ULL << q[hi], 0);
        }
        for (int j = 0; j < k / 2; j++) ql_std(l, QISA_SWAP, 0, 0, 0, 0, 1ULL << q[j] | 1ULL << q[k - 1 - j], 0);
        return 0;
    case QISA_IQFT:
        ql_std(l, QISA_QFT, QISA_INV, 0, 0, 0, e->x, 0);
        return 0;
    default: return ql_fail(s, "a word outside the vocabulary");
    }
}

/* ---------------------------------------------------------------- turning text: R, O, W under controls, inverted */
static int ql_turn(ql_state *s, const qisa_entry *e, long n, uint32_t wi, uint64_t c, int inv, int depth)
{
    const qisa_text *t = s->t;
    uint64_t all = (1ULL << t->qubits) - 1;
    if (depth > 64) return ql_fail(s, "words nested more than 64 deep");
    for (long i = 0; i < n; i++) {
        const qisa_entry *x = &e[inv ? n - 1 - i : i];
        uint64_t cc = c;
        int xinv = inv != !!(x->flags & QISA_INV);
        if (--s->work < 0) return ql_fail(s, "the text is longer than this runtime takes");
        if (x->flags & QISA_CTRL) {
            if (x->c >= t->qubits || c >> x->c & 1) return ql_fail(s, "a control");
            cc |= 1ULL << x->c;
        }
        if (x->kind == QISA_R) {
            double a = x->t;
            if (x->flags & QISA_PARAM) {
                if (!t->theta || x->p >= t->params) return ql_fail(s, "a parameter outside the row");
                a *= t->theta[(size_t)s->row * t->params + x->p];
            }
            if (((x->x | x->z) & ~all) || ((x->x | x->z) & cc)) return ql_fail(s, "a Pauli string outside the register, or on its control");
            ql_rot(s, x->x, x->z, inv ? -a : a, cc);
        } else if (x->kind == QISA_O) {
            if (ql_oracle(s, x, cc, xinv)) return -1;
        } else if (x->kind == QISA_W && x->flags & QISA_STD) {
            if ((x->x & ~all) || (x->x & cc)) return ql_fail(s, "the register of a word");
            if (x->n == QISA_ZERO_MARK || x->n == QISA_MCZ) {                 /* the sign of |0..0>, of |1..1>: equal to */
                uint64_t want = x->n == QISA_MCZ ? x->x : 0;                    /* their letters over every subset */
                for (long b = 0; b < s->N; b++)
                    if (((uint64_t)b & cc) == cc && ((uint64_t)b & x->x) == want) { s->re[b] = -s->re[b]; s->im[b] = -s->im[b]; }
                continue;
            }
            ql_list l = {0};
            uint64_t extra = 0;
            int rc = ql_vocabulary(s, x, wi, &l, &extra);
            if (!rc && (extra & (cc | ~all))) rc = ql_fail(s, "the controls of MCX");
            if (!rc) rc = ql_turn(s, l.e, l.n, wi, cc | extra, xinv, depth + 1);
            free(l.e);
            if (rc) return -1;
        } else if (x->kind == QISA_W) {
            if (x->n <= wi || x->n >= t->words || x->t < 1 || x->t > 2147483648.0 || x->t != floor(x->t))
                return ql_fail(s, "a call of a word: a larger index, a whole power");
            for (long r = 0; r < (long)x->t; r++)
                if (ql_turn(s, t->w[x->n].e, (long)t->w[x->n].entries, x->n, cc, xinv, depth + 1)) return -1;
        } else return ql_fail(s, "M and IF stand in the main text");
    }
    return 0;
}

/* ---------------------------------------------------------------- the main text: turning text and asking */
static int ql_asks(const qisa_entry *e)
{
    return e->kind == QISA_M || e->kind == QISA_IF || (e->kind == QISA_W && e->flags & QISA_STD && e->n >= QISA_READ);
}

static int ql_main(ql_state *s, const qisa_entry *e, long n)
{
    const qisa_text *t = s->t;
    uint64_t all = (1ULL << t->qubits) - 1;
    int q[64];
    for (long i = 0; i < n; i++) {
        const qisa_entry *x = &e[i];
        if (x->kind == QISA_M) {
            if (x->flags || x->n >= t->clbits || ((x->x | x->z) & ~all)) return ql_fail(s, "an M entry");
            s->bits = (s->bits & ~(1ULL << x->n)) | (uint64_t)ql_measure(s, x->x, x->z) << x->n;
        } else if (x->kind == QISA_IF) {
            int form = x->flags & QISA_FORM, k = ql_qubits(x->x, q), ok;
            if (i + 1 + x->n > n) return ql_fail(s, "the body of a condition");
            if (form == QISA_EQ) ok = (s->bits & x->x) == (x->z & x->x);
            else if (form == QISA_PARITY) ok = (ql_pop(s->bits & x->x) & 1) == (int)(x->z & 1);
            else if (form == QISA_RULE) {
                if (x->p >= t->oracles || t->o[x->p].lift != QISA_LIFT_TABLE || (int)t->o[x->p].in_bits != k) return ql_fail(s, "the rule of a condition: an oracle by its table");
                ok = ((const uint64_t *)t->o[x->p].f)[ql_pext(s->bits, q, k)] == 1;
            } else return ql_fail(s, "the form of a condition");
            if (ok != !!(x->flags & QISA_NOT) && ql_main(s, x + 1, x->n)) return -1;
            i += x->n;
        } else if (x->kind == QISA_W && x->flags & QISA_STD && x->n >= QISA_READ) {
            int k = ql_qubits(x->x, q);
            if (x->flags != QISA_STD || (x->x & ~all)) return ql_fail(s, "READ and RESET stand plain in the main text");
            if (x->n == QISA_READ) {
                if (x->p + (uint32_t)k > t->clbits) return ql_fail(s, "READ: the classical bits");
                for (int j = 0; j < k; j++) s->bits = (s->bits & ~(1ULL << (x->p + j))) | (uint64_t)ql_measure(s, 0, 1ULL << q[j]) << (x->p + j);
            } else if (x->n == QISA_RESET) for (int j = 0; j < k; j++) ql_reset(s, q[j]);
            else return ql_fail(s, "a word outside the vocabulary");
        } else if (ql_turn(s, x, 1, 0, 0, 0, 0)) return -1;
    }
    return 0;
}

static int ql_open(ql_state *s, const qisa_text *t, uint32_t row, uint64_t *seed, const char **why)
{
    memset(s, 0, sizeof *s);
    s->t = t; s->row = row; s->seed = seed; s->work = 50000000L;
    if (!t || !t->w || t->words < 1 || t->qubits < 1 || t->qubits > QISA2_LETTERS_QUBITS || t->clbits > 64 || t->mask_words > 1) {
        *why = "the shape of the text: 1 to 20 qubits, up to 64 classical bits";
        return 0;
    }
    if (row >= (t->points ? t->points : 1)) { *why = "the row of parameters"; return 0; }
    s->N = 1L << t->qubits;
    s->re = (double *)calloc((size_t)s->N, sizeof *s->re);
    s->im = (double *)calloc((size_t)s->N, sizeof *s->im);
    if (!s->re || !s->im) { free(s->re); free(s->im); *why = "no memory"; return 0; }
    s->re[0] = 1;
    return 1;
}

/* QRUN. The text up to its first ask is one state, which every run starts from */
static int qisa2_letters_run(const qisa_text *t, uint32_t row, int shots, uint64_t *out, uint64_t *seed, const char **why)
{
    ql_state s;
    int rc = 2;
    *why = NULL;
    if (shots < 1 || !out) { *why = "the shots"; return 2; }
    if (!ql_open(&s, t, row, seed, why)) return 2;
    const qisa_entry *e = t->w[0].e;
    long n = (long)t->w[0].entries, k = 0;
    while (k < n && !ql_asks(&e[k])) k++;
    double *re = (double *)malloc(sizeof *re * (size_t)s.N), *im = (double *)malloc(sizeof *im * (size_t)s.N);
    if (re && im && !ql_turn(&s, e, k, 0, 0, 0, 0)) {
        memcpy(re, s.re, sizeof *re * (size_t)s.N); memcpy(im, s.im, sizeof *im * (size_t)s.N);
        rc = 1;
        for (int sh = 0; sh < shots && rc == 1; sh++) {
            memcpy(s.re, re, sizeof *re * (size_t)s.N); memcpy(s.im, im, sizeof *im * (size_t)s.N);
            s.bits = 0;
            if (ql_main(&s, e + k, n - k)) rc = 2;
            out[sh] = s.bits;
        }
    }
    if (rc == 2) *why = s.why ? s.why : "no memory";
    free(re); free(im); free(s.re); free(s.im);
    return rc;
}

/* QMEAN: sum of c_j <P_j> over the entries R(P_j, c_j) of word h, in the state of the text before its closing READ */
static int qisa2_letters_mean(const qisa_text *t, uint32_t row, uint32_t h, double *mean, const char **why)
{
    ql_state s;
    uint64_t seed = 0;
    int rc = 2;
    *why = NULL;
    if (!ql_open(&s, t, row, &seed, why)) return 2;
    long n = (long)t->w[0].entries;
    while (n > 0 && t->w[0].e[n - 1].kind == QISA_W && t->w[0].e[n - 1].flags == QISA_STD && t->w[0].e[n - 1].n == QISA_READ) n--;
    if (h < 1 || h >= t->words || !ql_plain(&t->w[h])) ql_fail(&s, "the observable: a word of plain R entries");
    else if (!ql_turn(&s, t->w[0].e, n, 0, 0, 0, 0)) {
        double sum = 0;
        for (uint32_t j = 0; j < t->w[h].entries; j++) {
            const qisa_entry *e = &t->w[h].e[j];
            double wr, wi, v = 0;
            if ((e->x | e->z) >> t->qubits) { ql_fail(&s, "the observable: a string outside the register"); break; }
            ql_w(e->x, e->z, &wr, &wi);
            for (long i = 0; i < s.N; i++) {
                long k = i ^ (long)e->x;
                double sg = ql_pop((uint64_t)k & e->z) & 1 ? -1 : 1;
                v += s.re[i] * sg * (wr * s.re[k] - wi * s.im[k]) + s.im[i] * sg * (wr * s.im[k] + wi * s.re[k]);
            }
            sum += e->t * v;
        }
        if (!s.why) { *mean = sum; rc = 1; }
    }
    if (rc == 2) *why = s.why;
    free(s.re); free(s.im);
    return rc;
}
#endif
