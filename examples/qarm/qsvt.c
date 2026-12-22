// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Hamiltonian simulation by quantum singular value transformation (QSVT; Martyn, Rossi, Tan, Chuang, "A Grand
// Unification of Quantum Algorithms", arXiv 2105.02859), written with QISA 1.8's instructions only:
//   - the block encoding of H is QLCU, in a block; U and U^dagger are CALL and QADJOINT of that block;
//   - each projector-controlled phase e^(i phi (2 Pi - I)), Pi = "the ancillas are 0", is X on the ancillas, MCX onto
//     a phase qubit, RZZ(2 phi) between a sign qubit and the phase qubit (phi a parameter), MCX and X back;
//   - QSVT of degree 10 gives cos(H t) and of degree 11 sin(H t) (their real parts, by the sign qubit's LCU over
//     +phi and -phi); QCONTROL on a second qubit combines them into (cos(Ht) - i sin(Ht)) / 2 = e^(-iHt) / 2.
// The phases were computed classically, once (a least-squares fit of the QSP polynomials, error < 1e-6).
// H = 0.3 I + 0.7 X0 - 0.4 X0 Y1 + 0.25 Z0 Z1 - 0.1 Y1 on the system qubits 3, 4; t = 1.5. The program starts the system
// in |00>, keeps the shots where the ancillas, the phase qubit and both LCU qubits read 0 (1 in 4) and prints the
// system's distribution next to |<k| e^(-iHt) |00>|^2.
//
//   cc -O2 -iquote include examples/qarm/qsvt.c -o qsvt -lm && ./qsvt     (qarm.h's state vector)
//   cc -O2 -DQARM_RUNTIME ... -lqarm                                       (libqarm; QARM_BACKEND=ibm for a device)
#include <stdio.h>
#include "qarm.h"

#define DE 10                                    // degree of the cosine
#define DO 11                                    // degree of the sine
static const double phases[DE + 1 + DO + 1] = {
    -0.7458795107823842, 1.8899501430791357, -0.5906579149731268, 0.11902548863925701, 0.21996099599787172,
    0.5033563108393609, 0.37898296304404067, -0.009493516476202448, -0.3697924465615677, 1.950997184861655,
    -0.7214481797594914,                         // cos(2.625 x), x = the eigenvalues of H / lambda
    0.28384489450603034, 0.15812898973016828, 0.2875305361722918, -0.5659040347209641, 0.22247058417298157,
    0.07266386440391272, -0.2223391834595142, -0.20271667577572428, -0.2566263124698035, -0.4051755719895491,
    -0.6849456373089791, 0.258864278830547};    // sin(2.625 x)
static const qarm_pauli terms[] = {{1, 0, 0.7}, {3, 2, -0.4}, {0, 3, 0.25}, {2, 2, -0.1}};
static const qarm_hamiltonian ham[] = {{2, 4, 0.3, terms}};   // lambda = 1.75, so 2.625 = lambda t

enum { ANC = 0, A = 3, SYS = 3, PH = 5, SIGN = 6, PARITY = 7 };
static qarm_gate even[400], odd[400];
static const qarm_gate lcu[] = {QARM_QLCU(ANC, SYS, 0, 0)};

static int phase(qarm_gate *g, int n, int k)                    // e^(i theta_k (2 Pi - I)) with the sign of qubit SIGN
{
    for (int i = 0; i < A; i++) g[n++] = (qarm_gate){QARM_G_X, ANC + i, 0, 0, 0, 0};
    g[n++] = (qarm_gate)QARM_MCX(PH, ANC, (1 << A) - 1, 0);
    g[n++] = (qarm_gate)QARM_PGATE(QARM_G_RZZ, SIGN, PH, k, 2.0, 0);
    g[n++] = (qarm_gate)QARM_MCX(PH, ANC, (1 << A) - 1, 0);
    for (int i = 0; i < A; i++) g[n++] = (qarm_gate){QARM_G_X, ANC + i, 0, 0, 0, 0};
    return n;
}

static int qsvt(qarm_gate *g, int d, int k0)                    // Phi_0 U Phi_1 U^dagger ... U Phi_d, in time order
{
    int n = phase(g, 0, k0 + d);
    for (int j = d; j > 0; j--) {
        g[n++] = (d - j) % 2 == 0 ? (qarm_gate)QARM_CALL(2, 1, 0, 0, 0) : (qarm_gate)QARM_QADJOINT(2, 0);
        n = phase(g, n, k0 + j - 1);
    }
    return n;
}

static uint64_t out[20000];

int main(void)
{
    qarm_block b[3] = {{(uint32_t)qsvt(even, DE, 0), 0, even}, {(uint32_t)qsvt(odd, DO, DE + 1), 0, odd}, {1, 0, lcu}};
    qarm_gate g[] = {{QARM_G_H, SIGN, 0, 0, 0, 0}, {QARM_G_H, PARITY, 0, 0, 0, 0},
                     {QARM_G_X, PARITY, 0, 0, 0, 0}, QARM_QCONTROL(0, PARITY, 0), {QARM_G_X, PARITY, 0, 0, 0, 0},
                     QARM_QCONTROL(1, PARITY, 0),
                     {QARM_G_SDG, PARITY, 0, 0, 0, 0}, {QARM_G_H, PARITY, 0, 0, 0, 0}, {QARM_G_H, SIGN, 0, 0, 0, 0},
                     {QARM_G_MEASURE, 0, 0, 0, 0, 0}, {QARM_G_MEASURE, 1, 1, 0, 0, 0}, {QARM_G_MEASURE, 2, 2, 0, 0, 0},
                     {QARM_G_MEASURE, 3, 3, 0, 0, 0}, {QARM_G_MEASURE, 4, 4, 0, 0, 0}, {QARM_G_MEASURE, 5, 5, 0, 0, 0},
                     {QARM_G_MEASURE, 6, 6, 0, 0, 0}, {QARM_G_MEASURE, 7, 7, 0, 0, 0}};
    qarm_acircuit c = {{8, sizeof g / sizeof g[0], 8, QARM_DC_EXT | QARM_DC_ALGO, g, DE + 1 + DO + 1, 1, phases, 3, 0, b, NULL},
                       1, 0, ham, NULL};
    int shots = 20000;
    long rc = qarm_drun((const qarm_dcircuit *)(const void *)&c, shots, out);
    if (rc < 0) { printf("refused\n"); return 1; }
    long kept = 0, hist[4] = {0, 0, 0, 0};
    for (int s = 0; s < shots; s++)
        if ((out[s] & 0xe7) == 0) { kept++; hist[out[s] >> 3 & 3]++; }
    printf("QSVT of degree %d and %d (%d calls of QLCU), t = 1.5: kept %ld of %d shots (1/4 expected)\n", DE, DO,
           DE + DO, kept, shots);
    for (int k = 0; k < 4; k++)
        printf("system %d%d: %.4f\n", k >> 1 & 1, k & 1, kept ? (double)hist[k] / kept : 0.0);
    return 0;
}
