/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * qnative_scientific.h on the QNative functions (qnative_core.h, in libqarm): see the header.
 *
 * The linear solver is VQLS (Bravo-Prieto et al., Quantum 7, 1188 (2023)), in its global form: with b normalized,
 * H = A^T (I - b b^T) A is zero on the solution's direction and positive on every other, so the lowest state of H is
 * x / |x|. The matrix is padded with ones on the diagonal to 2^q rows (the extra unknowns are 0), H is written as
 * Pauli terms (Tr(P H) / 2^q for each Pauli string P), and QVQE minimizes it over a real ansatz: layers of ry on each
 * qubit with a chain of cx between them. Its amplitudes are real, as the solution of a real system is, and they are
 * computed here from the parameters QVQE returns (a state of at most 32 numbers); the length s of x = s psi is the
 * one with the least |s A psi - b|. */
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "qnative_core.h"
#include "qnative_scientific.h"

#define MAXQ 5
#define DIM (1 << MAXQ)
#define EXTRA_LAYERS 4         /* the ansatz's layers on exact: q + 4 (fewer local minima for its exact optimizer) */
#define MEASURED_LAYERS 1      /* on a backend that measures: q + 1 (fewer parameters for SPSA's noisy steps) */
#define TRIES 4                /* VQE runs on exact, from other starts, while the solution is not found */

static char g_host[64] = "C";
static int g_ready;

void qns_host(const char *host)
{
    snprintf(g_host, sizeof g_host, "%s", host && *host ? host : "C");
    g_ready = 0;
}

static void ready(void)
{
    if (!g_ready) {
        qn_init(g_host, NULL, NULL);
        g_ready = 1;
    }
}

static int say(char *error, size_t len, const char *fmt, ...)
{
    if (error && len) {
        va_list ap;
        va_start(ap, fmt);
        vsnprintf(error, len, fmt, ap);
        va_end(ap);
    }
    return 0;
}

static qn_arg one_text(qn_cell *c, const char *text)
{
    qn_arg a = {c, 1, 1, 0};
    c->kind = text ? QN_TEXT : QN_NONE;
    c->num = 0;
    c->text = text;
    return a;
}

static qn_arg one_num(qn_cell *c, double v)
{
    qn_arg a = {c, 1, 1, 0};
    c->kind = QN_NUM;
    c->num = v;
    c->text = NULL;
    return a;
}

/* the backend of a call: its own, else the environment's QNATIVE_BACKEND, else NULL (exact) */
static const char *backend_of(const char *backend)
{
    const char *env = getenv("QNATIVE_BACKEND");
    return backend && *backend ? backend : env && *env ? env : NULL;
}

/* ---------------------------------------------------------------- the state of the ansatz */
static void ry(double *psi, int dim, int q, double t)
{
    double c = cos(t / 2), s = sin(t / 2);
    for (int x = 0; x < dim; x++)
        if (!(x >> q & 1)) {
            int y = x | 1 << q;
            double u = psi[x], v = psi[y];
            psi[x] = c * u - s * v;
            psi[y] = s * u + c * v;
        }
}

static void cx(double *psi, int dim, int c, int t)
{
    for (int x = 0; x < dim; x++)
        if ((x >> c & 1) && !(x >> t & 1)) {
            int y = x | 1 << t;
            double u = psi[x];
            psi[x] = psi[y];
            psi[y] = u;
        }
}

/* the ansatz as text, and its state at parameters p: layers of ry on each qubit, a cx chain between layers */
static int ansatz(int q, int layers, char *text, size_t len)
{
    size_t at = 0;
    int k = 0;
    text[0] = 0;
    for (int l = 0; l < layers; l++) {
        for (int i = 0; i < q; i++, k++)
            at += (size_t)snprintf(text + at, len - at, "%sry %d p%d", at ? "; " : "", i, k);
        if (l < layers - 1)
            for (int i = 0; i + 1 < q; i++)
                at += (size_t)snprintf(text + at, len - at, "; cx %d %d", i, i + 1);
    }
    return k;
}

static void state(int q, int layers, const double *p, double *psi)
{
    int dim = 1 << q, k = 0;
    memset(psi, 0, sizeof(double) * (size_t)dim);
    psi[0] = 1;
    for (int l = 0; l < layers; l++) {
        for (int i = 0; i < q; i++) ry(psi, dim, i, p[k++]);
        if (l < layers - 1)
            for (int i = 0; i + 1 < q; i++) cx(psi, dim, i, i + 1);
    }
}

/* ---------------------------------------------------------------- the solver */
static int popcount(unsigned x)
{
    int n = 0;
    for (; x; x &= x - 1) n++;
    return n;
}

static int vqls(int n, const double *a, const double *b, double *x, const char *backend, int iterations,
                qns_info *info, char *error, size_t len)
{
    static double A[DIM][DIM], H[DIM][DIM];
    static char names[DIM * DIM][MAXQ + 1];
    static qn_cell cells[DIM * DIM * 2];
    char text[4096];
    double bb[DIM], nb = 0, scale = 0, best_res = HUGE_VAL, best_cost = 0;
    double xbest[DIM];
    int q = 1, dim, terms = 0, k = 0, layers;
    if (n < 1 || n > QNS_MAX_UNKNOWNS)
        return say(error, len, "qns_solve: %d unknowns: from 1 to %d", n, QNS_MAX_UNKNOWNS);
    if (!a || !b || !x) return say(error, len, "qns_solve: a, b and x are needed");
    if (iterations < 0 || iterations > 100000) return say(error, len, "qns_solve: iterations from 0 to 100000");
    backend = backend_of(backend);
    while ((1 << q) < n) q++;
    dim = 1 << q;
    for (int i = 0; i < n; i++) {
        if (!isfinite(b[i])) return say(error, len, "qns_solve: b(%d) is not a number", i + 1);
        nb += b[i] * b[i];
        for (int j = 0; j < n; j++)
            if (!isfinite(a[(size_t)i * n + j]))
                return say(error, len, "qns_solve: A(%d, %d) is not a number", i + 1, j + 1);
    }
    nb = sqrt(nb);
    if (nb == 0) {                                   /* b = 0: x = 0 */
        memset(x, 0, sizeof(double) * (size_t)n);
        if (info) *info = (qns_info){n, q, 0, 0, 0, 0, 0};
        return 1;
    }
    /* A padded, b normalized, scale: the largest row sum of |A| (|A| <= scale) */
    for (int i = 0; i < dim; i++) {
        double row = 0;
        bb[i] = i < n ? b[i] / nb : 0;
        for (int j = 0; j < dim; j++) {
            A[i][j] = i < n && j < n ? a[(size_t)i * n + j] : i == j;
            row += fabs(A[i][j]);
        }
        if (row > scale) scale = row;
    }
    /* H = A^T (I - b b^T) A / scale^2 */
    {
        double Ab[DIM], AtA, s2 = scale * scale;
        for (int j = 0; j < dim; j++) {
            Ab[j] = 0;
            for (int i = 0; i < dim; i++) Ab[j] += A[i][j] * bb[i];          /* (A^T b)_j */
        }
        for (int i = 0; i < dim; i++)
            for (int j = 0; j < dim; j++) {
                AtA = 0;
                for (int r = 0; r < dim; r++) AtA += A[r][i] * A[r][j];
                H[i][j] = (AtA - Ab[i] * Ab[j]) / s2;
            }
    }
    /* Pauli terms: P|y> = i^nY (-1)^|y & z| |y ^ m> (m: X or Y, z: Z or Y), Tr(P H) = sum_y i^nY (-1)^|y & z| H[y][y ^ m].
     * H is real and symmetric: a string with an odd number of Y has no part in it. */
    for (int m = 0; m < dim; m++)
        for (int z = 0; z < dim; z++) {
            int ny = popcount((unsigned)(m & z));
            double tr = 0;
            if (ny & 1) continue;
            for (int y = 0; y < dim; y++)
                tr += (popcount((unsigned)(y & z)) & 1 ? -1 : 1) * H[y][y ^ m];
            tr *= ny % 4 ? -1 : 1;                                             /* i^nY, nY even */
            tr /= dim;
            if (fabs(tr) < 1e-14) continue;
            for (int i = 0; i < q; i++) {                                      /* the last character is qubit 0 */
                int xm = m >> i & 1, zm = z >> i & 1;
                names[terms][q - 1 - i] = xm && zm ? 'Y' : xm ? 'X' : zm ? 'Z' : 'I';
            }
            names[terms][q] = 0;
            cells[2 * terms] = (qn_cell){QN_TEXT, 0, names[terms]};
            cells[2 * terms + 1] = (qn_cell){QN_NUM, tr, NULL};
            terms++;
        }
    if (!terms) {                                    /* H = 0: A x is parallel to b for every x, as for n = 1 */
        cells[0] = (qn_cell){QN_TEXT, 0, "I"};
        cells[1] = (qn_cell){QN_NUM, 0, NULL};
        names[0][0] = 'I';
        for (int i = 1; i < q; i++) names[0][i] = 'I';
        names[0][q] = 0;
        cells[0].text = names[0];
        terms = 1;
    }
    layers = q + (backend && strcmp(backend, "exact") != 0 ? MEASURED_LAYERS : EXTRA_LAYERS);
    k = ansatz(q, layers, text, sizeof text);
    ready();
    {
        int remote = backend && strcmp(backend, "exact") != 0;
        int tries = remote ? 1 : TRIES;                  /* on exact a VQE that stops in a local minimum starts again */
        for (int t = 0; t < tries; t++) {
            qn_arg ham = {cells, terms, 2, 1}, an, st, be, it;
            qn_cell ca, cb, ci, cs[MAXQ * (MAXQ + EXTRA_LAYERS)];
            const qn_arg *args[5];
            qn_result r;
            double p[MAXQ * (MAXQ + EXTRA_LAYERS)], psi[DIM], Ap[DIM], num = 0, den = 0, res = 0, s;
            an = one_text(&ca, text);
            args[0] = &ham;
            args[1] = &an;
            args[2] = NULL;
            if (t > 0) {                                                       /* another start, the same each run */
                unsigned seed = 12345u * (unsigned)t;
                for (int i = 0; i < k; i++) {
                    seed = seed * 1103515245u + 12345u;
                    cs[i] = (qn_cell){QN_NUM, ((seed >> 8) % 20001) / 10000.0 - 1.0, NULL};
                }
                st = (qn_arg){cs, 1, k, 1};
                args[2] = &st;
            }
            be = one_text(&cb, backend);
            args[3] = &be;
            it = iterations ? one_num(&ci, iterations) : one_text(&ci, NULL);
            args[4] = &it;
            if (!qn_call(QN_F_VQE, args, &r)) {
                say(error, len, "%s", r.error[0] ? r.error : "out of memory");
                qn_free(&r);
                return 0;
            }
            if (r.rows < 1 || r.cols != k + 1 || r.c[0].kind != QN_NUM) {
                qn_free(&r);
                return say(error, len, "qns_solve: QVQE returned %d x %d cells", r.rows, r.cols);
            }
            for (int i = 0; i < k; i++) p[i] = r.c[1 + i].num;
            best_cost = t == 0 || r.c[0].num < best_cost ? r.c[0].num : best_cost;
            qn_free(&r);
            state(q, layers, p, psi);
            for (int i = 0; i < dim; i++) {
                Ap[i] = 0;
                for (int j = 0; j < dim; j++) Ap[i] += A[i][j] * psi[j];
                num += Ap[i] * bb[i] * nb;
                den += Ap[i] * Ap[i];
            }
            s = den > 0 ? num / den : 0;
            for (int i = 0; i < dim; i++) {
                double d = s * Ap[i] - (i < n ? b[i] : 0);
                res += d * d;
            }
            res = sqrt(res) / nb;
            if (res < best_res) {
                best_res = res;
                for (int i = 0; i < n; i++) xbest[i] = s * psi[i];
            }
            if (best_res < 1e-6) break;
        }
    }
    memcpy(x, xbest, sizeof(double) * (size_t)n);
    if (info) *info = (qns_info){n, q, terms, k, 1, best_cost, best_res};
    return 1;
}

/* On exact and simulator, while |A x - b| > 1e-10 |b|, up to 6 times, A d = b - A x is solved the same way and x += d
 * when that makes the residual smaller (iterative refinement: each solve gains the digits that the optimizer's stop
 * left out). On a quantum computer each solve is many jobs: one solve. */
int qns_solve(int n, const double *a, const double *b, double *x, const char *backend, int iterations,
              qns_info *info, char *error, size_t len)
{
    qns_info first, more;
    double r[QNS_MAX_UNKNOWNS], d[QNS_MAX_UNKNOWNS], nb = 0, res = 0;
    int remote;
    backend = backend_of(backend);
    remote = backend && strcmp(backend, "exact") != 0 && strcmp(backend, "simulator") != 0;
    if (!vqls(n, a, b, x, backend, iterations, &first, error, len)) return 0;
    for (int i = 0; i < n; i++) nb += b[i] * b[i];
    nb = sqrt(nb);
    for (int step = 0; nb > 0 && !remote && step < 6 && first.residual > 1e-10; step++) {
        for (int i = 0; i < n; i++) {
            r[i] = b[i];
            for (int j = 0; j < n; j++) r[i] -= a[(size_t)i * n + j] * x[j];
        }
        if (!vqls(n, a, r, d, backend, iterations, &more, error, len)) return 0;
        first.solves++;
        res = 0;
        for (int i = 0; i < n; i++) {
            double e = -b[i];
            for (int j = 0; j < n; j++) e += a[(size_t)i * n + j] * (x[j] + d[j]);
            res += e * e;
        }
        res = sqrt(res) / nb;
        if (res >= first.residual) continue;               /* a solve that does not help is left out */
        for (int i = 0; i < n; i++) x[i] += d[i];
        first.residual = res;
    }
    if (info) *info = first;
    return 1;
}

int qns_solve_csr(int n, const int *row_start, const int *column, const double *value, int base, const double *b,
                  double *x, const char *backend, int iterations, qns_info *info, char *error, size_t len)
{
    double a[QNS_MAX_UNKNOWNS * QNS_MAX_UNKNOWNS];
    if (n < 1 || n > QNS_MAX_UNKNOWNS)
        return say(error, len, "qns_solve: %d unknowns: from 1 to %d", n, QNS_MAX_UNKNOWNS);
    if (!row_start || !column || !value) return say(error, len, "qns_solve_csr: row_start, column and value are needed");
    if (base != 0 && base != 1) return say(error, len, "qns_solve_csr: base 0 or 1");
    memset(a, 0, sizeof(double) * (size_t)(n * n));
    for (int i = 0; i < n; i++)
        for (int k = row_start[i] - base; k < row_start[i + 1] - base; k++) {
            int j = column[k] - base;
            if (j < 0 || j >= n) return say(error, len, "qns_solve_csr: row %d has column %d", i + base, j + base);
            a[i * n + j] += value[k];
        }
    return qns_solve(n, a, b, x, backend, iterations, info, error, len);
}

/* ---------------------------------------------------------------- random numbers */
int qns_random(int count, double *out, const char *backend, char *error, size_t len)
{
    if (count < 0) return say(error, len, "qns_random: count %d", count);
    if (count && !out) return say(error, len, "qns_random: out is needed");
    ready();
    for (int done = 0; done < count;) {
        int now = count - done < 4096 ? count - done : 4096;
        qn_cell cr, cc, cb;
        qn_arg rows = one_num(&cr, now), cols = one_num(&cc, 1), be = one_text(&cb, backend_of(backend));
        const qn_arg *args[3] = {&rows, &cols, &be};
        qn_result r;
        if (!qn_call(QN_F_RAND, args, &r)) {
            say(error, len, "%s", r.error[0] ? r.error : "out of memory");
            qn_free(&r);
            return 0;
        }
        if (r.rows * r.cols != now) {
            qn_free(&r);
            return say(error, len, "qns_random: QRAND returned %d x %d cells", r.rows, r.cols);
        }
        for (int i = 0; i < now; i++) out[done + i] = r.c[i].num;
        qn_free(&r);
        done += now;
    }
    return 1;
}

const char *qns_version(void)
{
    static char text[1024];
    qn_result r;
    const qn_arg *args[1] = {NULL};
    ready();
    if (qn_call(QN_F_NATIVE, args, &r) && r.rows * r.cols >= 1 && r.c[0].kind == QN_TEXT)
        snprintf(text, sizeof text, "%s", r.c[0].text);
    else
        snprintf(text, sizeof text, "QNative (%s)", r.error);
    qn_free(&r);
    return text;
}
