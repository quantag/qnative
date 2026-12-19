/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QISA intrinsics (include/qisa.h, docs/qisa_intrinsics.md): quantum instructions written in C as __qisa_*, the way
 * vector instructions are written as NEON or SSE intrinsics. Each one is a QISA instruction inlined in this
 * program's machine code, not a call.
 *
 *   1. QAVAIL: is there a QISA runtime, and what does it execute.
 *   2. A Bell pair as a kernel: __qisa_h, __qisa_cx, then one QCIRC.
 *   3. Teleportation as a kernel: measurements in the middle, corrections under QISA_IF_BIT (QDCIRC).
 *   4. QSEARCH raw: the intrinsic gives the coprocessor's answer; the program checks it itself.
 *   5. QRAND raw: 16 bytes, and where they came from.
 *
 * On a plain CPU every instruction reports "not executed"; qisa_run (qarm.h included first) then simulates the
 * kernels here, so the program prints the same answers.
 *   qarm-cc examples/qarm/intrinsics.c -o intrinsics && qarm-run ./intrinsics     (or ./intrinsics: no runtime) */
#include <math.h>
#include <stdio.h>
#include "qarm.h"
#include "qisa.h"

#define SHOTS 1000
static uint64_t out[SHOTS];

static const char *status(int st)
{
    return st == QISA_DONE ? "executed" : st == QISA_NEGATIVE ? "negative" : st == QISA_SIMULATED ? "simulated"
         : st == QISA_NOT_EXECUTED ? "not executed" : "kernel error";
}

static int secret(int x) { return x == 0x2A5; }                 /* a leaf function: QSEARCH's oracle */

int main(void)
{
    uint32_t features = 0;
    int st = __qisa_qavail(&features);
    printf("QAVAIL: %s, features 0x%x\n", status(st), (unsigned)features);

    /* 2. a Bell pair: every shot reads 00 or 11 */
    int st2 = 0, how = 0;
    QISA_KERNEL(2) {
        __qisa_h(0);
        __qisa_cx(0, 1);
        st2 = __qisa_run(SHOTS, out);
        how = qisa_run(SHOTS, out);
        printf("Bell kernel: %u gates, QCIRC %s\n", (unsigned)__qisa_table()->gates, status(st2));
    }
    int same = 0, ones = 0;
    for (int i = 0; i < SHOTS; i++) { same += out[i] == 0 || out[i] == 3; ones += out[i] == 3; }
    printf("Bell pair (%s): %d of %d shots 00 or 11, %d of them 11\n", how > 0 ? "coprocessor" : "simulated here",
           same, SHOTS, ones);

    /* 3. teleportation of RY(theta)|0> from qubit 0 to qubit 2, undone there: every shot reads 0 on clbit 2 */
    double theta = 1.1;
    QISA_KERNEL(3) {
        __qisa_ry(0, theta);
        __qisa_h(1);
        __qisa_cx(1, 2);
        __qisa_cx(0, 1);
        __qisa_h(0);
        __qisa_measure(0, 0);
        __qisa_measure(1, 1);
        QISA_IF_BIT(1, 1) __qisa_x(2);
        QISA_IF_BIT(0, 1) __qisa_z(2);
        __qisa_ry(2, -theta);
        __qisa_measure(2, 2);
        how = qisa_run(SHOTS, out);
    }
    int back = 0;
    for (int i = 0; i < SHOTS; i++) back += !(out[i] >> 2 & 1);
    printf("teleported (%s): %d of %d shots back to 0\n", how > 0 ? "coprocessor" : how == 0 ? "simulated here"
           : "refused", back, SHOTS);

    /* 4. QSEARCH, raw: the program checks the answer and searches itself when there is none */
    int x = -1;
    st = __qisa_qsearch(secret, 10, &x);
    if (st != QISA_DONE || !secret(x))
        for (x = 0; x < 1024 && !secret(x); x++) {}
    printf("QSEARCH %s: x = 0x%x\n", status(st), (unsigned)x);

    /* 5. QRAND, raw */
    unsigned char r[16];
    st = __qisa_qrand(r, sizeof r);
    printf("QRAND: %s\n", status(st));

    /* a kernel that is not well formed is refused before any instruction: qubit 5 of a 2-qubit kernel. With a
     * constant 5 the compiler would already stop (GCC with optimization): q comes from memory here */
    volatile int q = 5;
    QISA_KERNEL(2) {
        __qisa_h(q);
        printf("qubit outside the kernel: %d\n", __qisa_run(SHOTS, out));
    }
    return 0;
}
