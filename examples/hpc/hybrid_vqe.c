/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * A hybrid job for a cluster: the classical part runs under MPI, the quantum part goes through libqarm.
 *
 * The problem is VQE for the transverse-field Ising chain, H = -sum Z_i Z_i+1 - g sum X_i at g = 1, with an ansatz
 * of RY rotations and CZ gates. One step of the optimizer needs the energy at 2P + 1 points: the current angles,
 * and each of the P angles moved by +pi/2 and by -pi/2 (the parameter-shift rule gives the gradient from these).
 *
 *   - On the simulator (no config, or QARM_BACKEND=simulator) the points are divided among the MPI ranks: every
 *     rank simulates its share, so the step gets faster with more ranks.
 *   - On a quantum computer (QARM_CONFIG names ibm, qdmi or qrmi) rank 0 sends all the points as one job, and the
 *     other ranks wait: there is one quantum computer, and more ranks do not make it faster.
 *
 *   mpicc -O2 -DQARM_RUNTIME -I$QARM/include/qarm hybrid_vqe.c -o hybrid_vqe \
 *         -L$QARM/lib/qarm -lqarm -Wl,-rpath,$QARM/lib/qarm -lm
 *   mpirun -n 8 ./hybrid_vqe                      12 spins, 2 layers, 40 steps, exact simulation
 *   mpirun -n 8 ./hybrid_vqe 16 3 60              spins, layers, steps
 *   QARM_CONFIG=config.json mpirun -n 2 ./hybrid_vqe 6 1 5 2000     on config.json's device, 2000 shots */
#include <math.h>
#include <mpi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "qarm_lib.h"

#define MAX_SPINS 24
#define MAX_PARAMS 255                             /* an operation names its angle in a byte */

static qarm_pauli terms[2 * MAX_SPINS];
static qarm_op ops[MAX_PARAMS + 2 * MAX_PARAMS];

/* the lowest energy of the chain, exactly: minus the sum of the singular values of the n x n matrix with g on the
 * diagonal and 1 beside it (the chain is free fermions). The singular values are the square roots of the
 * eigenvalues of C^T C, found here by Jacobi rotations. */
static double exact_ground(int n, double g)
{
    static double a[MAX_SPINS][MAX_SPINS];
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            a[i][j] = 0;
            for (int k = 0; k < n; k++) {
                double cki = k == i ? g : k + 1 == i ? 1 : 0, ckj = k == j ? g : k + 1 == j ? 1 : 0;
                a[i][j] += cki * ckj;
            }
        }
    for (int sweep = 0; sweep < 100; sweep++) {
        double off = 0;
        for (int p = 0; p < n; p++)
            for (int q = p + 1; q < n; q++) {
                off += a[p][q] * a[p][q];
                if (fabs(a[p][q]) < 1e-300) continue;
                double th = 0.5 * atan2(2 * a[p][q], a[q][q] - a[p][p]), c = cos(th), s = sin(th);
                for (int k = 0; k < n; k++) { double x = a[k][p], y = a[k][q]; a[k][p] = c * x - s * y; a[k][q] = s * x + c * y; }
                for (int k = 0; k < n; k++) { double x = a[p][k], y = a[q][k]; a[p][k] = c * x - s * y; a[q][k] = s * x + c * y; }
            }
        if (off < 1e-24) break;
    }
    double e = 0;
    for (int i = 0; i < n; i++) e -= sqrt(a[i][i] > 0 ? a[i][i] : 0);
    return e;
}

/* libqarm reports each call on stderr; here a rank keeps quiet and says why only when a call fails */
static void quiet(const char *message, void *user) { (void)message; (void)user; }
static void why(int rank) { fprintf(stderr, "hybrid_vqe, rank %d: %s\n", rank, qarm_lib_last_message()); }

/* point i of a step: 0 is theta itself; 2p + 1 and 2p + 2 are theta with angle p moved by +pi/2 and -pi/2 */
static void point(const double *theta, int params, int i, double *out)
{
    memcpy(out, theta, sizeof *out * (size_t)params);
    if (i > 0) out[(i - 1) / 2] += (i & 1) ? M_PI / 2 : -M_PI / 2;
}

int main(int argc, char **argv)
{
    MPI_Init(&argc, &argv);
    int rank, size;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    int n = argc > 1 ? atoi(argv[1]) : 12, layers = argc > 2 ? atoi(argv[2]) : 2;
    int steps = argc > 3 ? atoi(argv[3]) : 40, shots = argc > 4 ? atoi(argv[4]) : 0;
    int params = n * (layers + 1), points = 2 * params + 1;
    if (n < 2 || n > MAX_SPINS || layers < 1 || params > MAX_PARAMS || steps < 1 || shots < 0) {
        if (!rank) fprintf(stderr, "usage: hybrid_vqe [spins 2-%d] [layers] [steps] [shots]; spins x (layers + 1) <= %d\n",
                           MAX_SPINS, MAX_PARAMS);
        MPI_Finalize();
        return 2;
    }

    /* the Hamiltonian and the ansatz: a layer of RY, then CZ on the even and the odd bonds, ..., a last layer of RY */
    const double g = 1.0;
    int nt = 0, no = 0;
    for (int i = 0; i + 1 < n; i++) terms[nt++] = (qarm_pauli){0, 3ULL << i, -1.0};
    for (int i = 0; i < n; i++) terms[nt++] = (qarm_pauli){1ULL << i, 0, -g};
    for (int l = 0; l <= layers; l++) {
        for (int q = 0; q < n; q++) ops[no++] = (qarm_op){QARM_RY, (uint8_t)q, 0, (uint8_t)(l * n + q), 0, 1.0, 0, 0};
        for (int b = 0; l < layers && b < 2; b++)
            for (int q = b; q + 1 < n; q += 2) ops[no++] = (qarm_op){QARM_CZ, (uint8_t)q, (uint8_t)(q + 1), 0, 0, 0, 0, 0};
    }
    const qarm_hamiltonian h = {(uint32_t)n, (uint32_t)nt, 0, terms};
    const qarm_ansatz ansatz = {(uint32_t)n, (uint32_t)params, (uint32_t)no, 0, 0, ops};

    qarm_lib_on_message(quiet, NULL);

    /* rank 0 opens the backend and tells the others whether it is a quantum computer */
    qarm_rt *rt = NULL;
    int device = 0, ok = 1;
    char where[64] = "";
    if (!rank) {
        int measured = qarm_rt_load(&h, &ansatz, &rt);
        ok = measured >= 0;
        if (!ok) why(rank);
        if (ok) {
            snprintf(where, sizeof where, "%s", qarm_rt_where(rt));
            device = measured == 1 && strcmp(where, "simulator") != 0;
        }
    }
    MPI_Bcast(&ok, 1, MPI_INT, 0, MPI_COMM_WORLD);
    MPI_Bcast(&device, 1, MPI_INT, 0, MPI_COMM_WORLD);
    if (ok && rank && !device) {                                        /* a simulator of its own on each rank */
        ok = qarm_rt_load(&h, &ansatz, &rt) >= 0;
        if (!ok) why(rank);
    }
    int all = 0;
    MPI_Allreduce(&ok, &all, 1, MPI_INT, MPI_MIN, MPI_COMM_WORLD);
    if (!all) {
        MPI_Finalize();
        return 3;
    }
    if (device && !shots) shots = 1000;
    if (!rank) {
        printf("Ising chain, %d spins; ansatz of %d layers, %d angles; %d energies in each step\n", n, layers, params, points);
        if (device) printf("backend %s: rank 0 sends each step as one job of %d shots for each circuit; %d rank%s wait%s\n",
                           where, shots, size - 1, size == 2 ? "" : "s", size == 2 ? "s" : "");
        else printf("backend %s: the energies of a step are divided among %d MPI rank%s\n", where, size, size == 1 ? "" : "s");
    }

    double *theta = malloc(sizeof *theta * (size_t)params), *m = calloc((size_t)params, sizeof *m);
    double *v = calloc((size_t)params, sizeof *v), *e = malloc(sizeof *e * (size_t)points);
    double *mine = malloc(sizeof *mine * (size_t)points), *batch = malloc(sizeof *batch * (size_t)points * (size_t)params);
    if (!theta || !m || !v || !e || !mine || !batch) MPI_Abort(MPI_COMM_WORLD, 4);
    for (int p = 0; p < params; p++) theta[p] = 0.3 + 0.05 * (p % 7);       /* the same start on every run */

    double t0 = MPI_Wtime(), quantum = 0, energy = 0;
    int jobs = 0;
    for (int step = 1; step <= steps + 1 && all; step++) {              /* the last pass only measures the energy */
        MPI_Bcast(theta, params, MPI_DOUBLE, 0, MPI_COMM_WORLD);
        int first = step > steps ? 0 : -1, count = 0;                   /* first >= 0: that point alone */
        double tq = MPI_Wtime();
        memset(mine, 0, sizeof *mine * (size_t)points);
        if (device) {                                                   /* one job for the whole step, from rank 0 */
            if (!rank) {
                count = first < 0 ? points : 1;
                for (int i = 0; i < count; i++) point(theta, params, i, batch + (size_t)i * (size_t)params);
                ok = qarm_rt_expect_n(rt, batch, count, shots, mine, NULL) >= 0;
                if (!ok) why(rank);
                jobs++;
            }
        } else {                                                        /* point i belongs to rank i mod size */
            int idx[2 * MAX_PARAMS + 1];
            for (int i = first < 0 ? rank : 0; i < (first < 0 ? points : !rank); i += first < 0 ? size : 1) {
                point(theta, params, i, batch + (size_t)count * (size_t)params);
                idx[count++] = i;
            }
            double *out = malloc(sizeof *out * (size_t)(count ? count : 1));
            if (!out) MPI_Abort(MPI_COMM_WORLD, 4);
            if (count) ok = qarm_rt_expect_n(rt, batch, count, shots, out, NULL) >= 0;
            if (!ok) why(rank);
            for (int i = 0; i < count; i++) mine[idx[i]] = out[i];
            free(out);
        }
        MPI_Allreduce(&ok, &all, 1, MPI_INT, MPI_MIN, MPI_COMM_WORLD);
        MPI_Reduce(mine, e, points, MPI_DOUBLE, MPI_SUM, 0, MPI_COMM_WORLD);
        quantum += MPI_Wtime() - tq;
        if (!all) break;
        if (rank) continue;
        energy = e[0];
        if (step > steps) break;
        if (step == 1 || step % 10 == 0 || step == steps) printf("step %3d: E = %.6f\n", step, energy);
        for (int p = 0; p < params; p++) {                              /* Adam, on rank 0 */
            double grad = (e[2 * p + 1] - e[2 * p + 2]) / 2;
            m[p] = 0.9 * m[p] + 0.1 * grad;
            v[p] = 0.999 * v[p] + 0.001 * grad * grad;
            theta[p] -= 0.1 * (m[p] / (1 - pow(0.9, step))) / (sqrt(v[p] / (1 - pow(0.999, step))) + 1e-8);
        }
    }
    if (!all) {
        MPI_Finalize();
        return 5;
    }
    if (!rank) {
        double exact = exact_ground(n, g), total = MPI_Wtime() - t0;
        printf("E = %.6f after %d steps; the exact ground state is %.6f (difference %.4f, %.2f%%)\n", energy, steps, exact,
               energy - exact, 100 * (energy - exact) / fabs(exact));
        if (device) printf("%d jobs on %s; %.1f s in all, %.1f s of it waiting for the quantum computer\n", jobs, where, total, quantum);
        else printf("%d rank%s: %.2f s in all, %.2f s of it in the energies\n", size, size == 1 ? "" : "s", total, quantum);
    }
    if (rt) qarm_rt_free(rt);
    free(theta); free(m); free(v); free(e); free(mine); free(batch);
    MPI_Finalize();
    return 0;
}
