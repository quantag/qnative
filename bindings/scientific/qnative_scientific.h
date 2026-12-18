/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for scientific codes (OpenFOAM, SU2, Code_Saturne, Elmer, OpenLB, Nek5000 and any program in C, C++ or
 * Fortran): two calls.
 *
 *   qns_solve      a small linear system A x = b solved by a quantum algorithm: the variational quantum linear
 *                  solver (VQLS). The unknowns become the amplitudes of up to 5 qubits (32 unknowns), and QVQE finds
 *                  the state whose amplitudes are the solution's direction; its length is then fitted to b.
 *   qns_random     numbers from 0 to 1 made of measured qubits (QRAND).
 *
 * The backend is "exact", "simulator", "ibm" or "qdmi", as in every QNative function. A call that names none (NULL
 * or "") takes the environment variable QNATIVE_BACKEND, and "exact" when that is not set. "exact" and
 * "simulator" run on this computer; "ibm" and "qdmi" send jobs to a quantum computer named in the config.json of the
 * environment variable QARM_CONFIG. The functions are not thread-safe: call them from one thread (in MPI, from each
 * rank on its own, or from rank 0 alone). */
#ifndef QNATIVE_SCIENTIFIC_H
#define QNATIVE_SCIENTIFIC_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define QNS_MAX_UNKNOWNS 32

/* what a solve did */
typedef struct {
    int unknowns;           /* n */
    int qubits;             /* the qubits of the state: n padded to a power of two */
    int terms;              /* Pauli terms of the cost Hamiltonian */
    int parameters;         /* rotations of the ansatz */
    int solves;             /* quantum solves: more than 1 when the result was refined (see qns_solve) */
    double cost;            /* the cost at the end: 0 when the state is the solution's direction */
    double residual;        /* |A x - b| / |b|, computed on this computer */
} qns_info;

/* x from A x = b, n unknowns (1 to 32). a: n * n numbers, row by row (a[i * n + j] is A(i, j)); a real matrix that
 * is not singular. On "exact" and "simulator" x is refined: while |A x - b| > 1e-10 |b|, up to 6 times, A d = b - A x
 * is solved again by the quantum solver, and x += d when that makes the residual smaller.
 * backend: see above. iterations: the optimizer's steps, 0 for QVQE's default (it is needed on "ibm" and
 * "qdmi", where each step is a job). info may be NULL. Returns 1, or 0 with the reason in error (len bytes, may be
 * NULL). */
int qns_solve(int n, const double *a, const double *b, double *x, const char *backend, int iterations,
              qns_info *info, char *error, size_t len);

/* the same, A given as compressed sparse rows: row_start[0..n] (row i is row_start[i] to row_start[i + 1] - 1),
 * column[k] and value[k]; base 0 or 1 (Fortran's) for both arrays. Repeated entries are added. */
int qns_solve_csr(int n, const int *row_start, const int *column, const double *value, int base, const double *b,
                  double *x, const char *backend, int iterations, qns_info *info, char *error, size_t len);

/* count numbers, each at least 0 and less than 1, into out. Returns 1, or 0 with the reason */
int qns_random(int count, double *out, const char *backend, char *error, size_t len);

/* "QNative 1.19.0 for <host>, backend exact": what is loaded. host names the program in that text, once, before
 * the first call (NULL: "C") */
const char *qns_version(void);
void qns_host(const char *host);

#ifdef __cplusplus
}
#endif
#endif
