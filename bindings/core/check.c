/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * A check of libqarm on a device: the QNative functions (qn_call) and the library's own interface (qarm_lib_*),
 * each with the result it must give. It needs no arguments, no files and no network. QN_HOST is the host's name in
 * QNATIVE's text ("Android", "iOS").
 *
 * Android: packaging/build_android.py builds it for every ABI, against the shared library and on its own (static);
 * tests/test_android.py runs it under qemu-user and in Android emulators. On a device:
 *   adb push libqarm.so qnative_check /data/local/tmp/
 *   adb shell "cd /data/local/tmp && chmod 755 qnative_check && LD_LIBRARY_PATH=. ./qnative_check"
 * iOS: packaging/build_ios.py builds it against the package's library, and tests/test_ios.py runs it in the
 * simulator (xcrun simctl spawn).
 * ESP32: bindings/esp32/check runs it as its app_main (QN_CHECK_MAIN), in Espressif's QEMU (tests/test_esp32.py).
 * STM32: bindings/stm32 (qnative_stm32_check) calls it, in QEMU's STM32F405 (tests/test_stm32.py).
 * It prints a line for each check, then PASS; or the check that failed, and exits 1. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "qarm_lib.h"
#include "qnative_core.h"

#ifndef QN_HOST
#define QN_HOST "Android"
#endif
#ifdef QN_GHZ_MOST                     /* a microcontroller: GHZ on the most qubits its program set (qarm_sim.c) */
int qnative_max_qubits(int n);
#define QN_GHZ qnative_max_qubits(0)
#ifndef QN_SHOR
#define QN_SHOR 6
#endif
#endif
#ifndef QN_GHZ
#define QN_GHZ 18                     /* the simulator's GHZ check: 2^QN_GHZ amplitudes (a microcontroller: fewer) */
#endif
#ifndef QN_CHECK_MAIN
#define QN_CHECK_MAIN main            /* ESP32 (bindings/esp32): called from app_main */
#endif
#define H2 "II -1.052373245772859; IZ 0.39793742484318045; ZI -0.39793742484318045; " \
           "ZZ -0.01128010425623538; XX 0.18093119978423156; II 0.7199689944489797"
#define CUT "0 1 2; 1 2 2; 2 3 2; 3 0 2; 0 2 2;  0 -3; 1 -2; 2 -3; 3 -2"

static int failed;

static void check(int ok, const char *what, const char *detail)
{
    printf("%s %s%s%s\n", ok ? "ok  " : "FAIL", what, detail && *detail ? ": " : "", detail ? detail : "");
    if (!ok) failed = 1;
}

/* an argument of one value: a text, or a number */
static qn_cell cells[32];
static qn_arg slots[32];
static int used;
static const qn_arg *text(const char *s)
{
    cells[used] = (qn_cell){QN_TEXT, 0, s};
    slots[used] = (qn_arg){&cells[used], 1, 1, 0};
    return &slots[used++];
}
static const qn_arg *number(double v)
{
    cells[used] = (qn_cell){QN_NUM, v, NULL};
    slots[used] = (qn_arg){&cells[used], 1, 1, 0};
    return &slots[used++];
}
/* a row of numbers */
static const qn_arg *row(const qn_cell *c, int n)
{
    slots[used] = (qn_arg){c, 1, n, 1};
    return &slots[used++];
}

static int call(int f, const qn_arg *a0, const qn_arg *a1, const qn_arg *a2, const qn_arg *a3, const qn_arg *a4,
                const qn_arg *a5, qn_result *r)
{
    const qn_arg *args[QN_MAX_ARGS] = {a0, a1, a2, a3, a4, a5};
    int ok = qn_call(f, args, r);
    used = 0;
    return ok;
}

int QN_CHECK_MAIN(void)
{
    char line[400], ghz[400], zeros[65], ones[65];
    qn_result r;
    uint32_t v = qarm_lib_version(), isa = qarm_lib_isa();

    failed = 0;                                  /* a host may run the check again (F Prime: the command SELF_CHECK) */
    qn_init(QN_HOST, NULL, NULL);
    snprintf(line, sizeof line, "libqarm %u.%u.%u, QISA %u.%u, %d-bit, backend %s", (unsigned)(v >> 16),
             (unsigned)(v >> 8 & 255), (unsigned)(v & 255), (unsigned)(isa >> 8), (unsigned)(isa & 255),
             (int)(8 * sizeof(void *)), qarm_lib_backend());
    check(v != 0 && isa != 0 && !strcmp(qarm_lib_backend(), "exact"), "the library", line);

    /* QNATIVE: the text names the host and the backend */
    int ok = call(QN_F_NATIVE, NULL, NULL, NULL, NULL, NULL, NULL, &r);
    check(ok && r.c[0].kind == QN_TEXT && strstr(r.c[0].text, "QNative for " QN_HOST) && strstr(r.c[0].text, "backend exact"),
          "QNATIVE", ok ? r.c[0].text : r.error);
    qn_free(&r);

    /* QRAND: 2 x 3 numbers in [0, 1) */
    ok = call(QN_F_RAND, number(2), number(3), NULL, NULL, NULL, NULL, &r) && r.rows == 2 && r.cols == 3;
    for (int i = 0; ok && i < 6; i++) ok = r.c[i].kind == QN_NUM && r.c[i].num >= 0 && r.c[i].num < 1;
    check(ok, "QRAND", "2 x 3 numbers from 0 to 1");
    qn_free(&r);

    /* QCOUNTS: a Bell pair gives 00 and 11 only */
    ok = call(QN_F_COUNTS, text("h 0; cx 0 1"), number(1000), NULL, NULL, NULL, NULL, &r) && r.rows == 2 && r.cols == 2 &&
         !strcmp(r.c[0].text, "00") && !strcmp(r.c[2].text, "11") && r.c[1].num + r.c[3].num == 1000;
    if (ok) snprintf(line, sizeof line, "a Bell pair: 00 %g, 11 %g", r.c[1].num, r.c[3].num);
    check(ok, "QCOUNTS", ok ? line : r.error);
    qn_free(&r);

    /* QCOUNTS on the simulator: GHZ on QN_GHZ qubits, 2^QN_GHZ amplitudes (on every core, with OpenMP) */
    int at = snprintf(ghz, sizeof ghz, "h 0");
    for (int q = 1; q < QN_GHZ; q++) at += snprintf(ghz + at, sizeof ghz - at, "; cx %d %d", q - 1, q);
    memset(zeros, '0', QN_GHZ); zeros[QN_GHZ] = 0;
    memset(ones, '1', QN_GHZ); ones[QN_GHZ] = 0;
    ok = call(QN_F_COUNTS, text(ghz), number(400), text("simulator"), NULL, NULL, NULL, &r) && r.rows == 2 &&
         !strcmp(r.c[0].text, zeros) && !strcmp(r.c[2].text, ones);
    if (ok) snprintf(line, sizeof line, "GHZ on %d qubits: all 0 %g, all 1 %g", QN_GHZ, r.c[1].num, r.c[3].num);
    check(ok, "QCOUNTS on the simulator", ok ? line : r.error);
    qn_free(&r);

    /* QCOUNTS with an oracle (QNative 1.2): Shor's period finding for 15, f(x) = 7^x mod 15 (period 4) for K counting
     * qubits and 4 more; every outcome's counting bits are a multiple of 2^K / 4. K = 8 (12 qubits), and 6 (10
     * qubits) on a microcontroller whose limit is below 12 */
#ifndef QN_SHOR
#if QN_GHZ >= 12
#define QN_SHOR 8
#else
#define QN_SHOR 6
#endif
#endif
    static qn_cell f15[1 << QN_SHOR];
    char shor[64];
    for (int x = 0, p = 1; x < (1 << QN_SHOR); x++, p = p * 7 % 15) f15[x] = (qn_cell){QN_NUM, p, NULL};
    snprintf(shor, sizeof shor, "h 0-%d; oracle 0-%d %d-%d; iqft 0-%d", QN_SHOR - 1, QN_SHOR - 1, QN_SHOR, QN_SHOR + 3,
             QN_SHOR - 1);
    ok = call(QN_F_COUNTS, text(shor), number(500), NULL, NULL, row(f15, 1 << QN_SHOR), NULL, &r) && r.rows > 0 && r.cols == 2;
    for (int i = 0; ok && i < r.rows; i++) ok = (strtol(r.c[2 * i].text, NULL, 2) & ((1 << (QN_SHOR - 2)) - 1)) == 0;
    if (ok) snprintf(line, sizeof line, "Shor for 15: %d outcomes, every one on a peak", r.rows);
    check(ok, "QCOUNTS with an oracle", ok ? line : r.error);
    qn_free(&r);

    /* QENERGY: H2 at its best angle */
    ok = call(QN_F_ENERGY, text(H2), text("ry 0 p0; x 1; cx 0 1"), number(-2.9184), NULL, NULL, NULL, &r) &&
         fabs(r.c[0].num - -1.137306) < 1e-6;
    if (ok) snprintf(line, sizeof line, "H2: %.6f Ha", r.c[0].num);
    check(ok, "QENERGY", ok ? line : r.error);
    qn_free(&r);

    /* QVQE: the lowest energy of a Hamiltonian of two qubits is -sqrt(2) */
    ok = call(QN_F_VQE, text("ZZ 1; XI 0.5; IX 0.5"), text("ry 0 p0; ry 1 p1; cx 0 1"), NULL, NULL, NULL, NULL, &r) &&
         r.rows == 1 && r.cols == 3 && fabs(r.c[0].num - -sqrt(2.0)) < 1e-6;
    if (ok) snprintf(line, sizeof line, "%.6f at (%.4f, %.4f)", r.c[0].num, r.c[1].num, r.c[2].num);
    check(ok, "QVQE", ok ? line : r.error);
    qn_free(&r);

    /* QEVOLVE: under X, <Z(t)> = cos 2t */
    const qn_cell times[3] = {{QN_NUM, 0, NULL}, {QN_NUM, 0.25, NULL}, {QN_NUM, 0.5, NULL}};
    ok = call(QN_F_EVOLVE, text("X 1"), text("Z"), row(times, 3), NULL, NULL, NULL, &r) && r.rows == 1 && r.cols == 3 &&
         fabs(r.c[0].num - 1) < 1e-3 && fabs(r.c[1].num - cos(0.5)) < 1e-3 && fabs(r.c[2].num - cos(1.0)) < 1e-3;
    if (ok) snprintf(line, sizeof line, "<Z> = %.4f, %.4f, %.4f", r.c[0].num, r.c[1].num, r.c[2].num);
    check(ok, "QEVOLVE", ok ? line : r.error);
    qn_free(&r);

    /* QAOA: the largest cut of a graph of 4 vertices and 5 edges has 4 edges */
    ok = call(QN_F_QAOA, text(CUT), NULL, NULL, NULL, NULL, NULL, &r) && r.rows == 1 && r.cols == 4 &&
         (!strcmp(r.c[0].text, "0101") || !strcmp(r.c[0].text, "1010")) && r.c[1].num == -4;
    if (ok) snprintf(line, sizeof line, "the cut %s, cost %g, in %.0f%% of the shots", r.c[0].text, r.c[1].num, 100 * r.c[2].num);
    check(ok, "QAOA", ok ? line : r.error);
    qn_free(&r);

#ifndef QN_NO_CHEM
    /* QMOLECULE, QUCCSD: H2 from its geometry (Hartree-Fock, the parity mapping: 2 qubits), and its energy by VQE */
    {
        qn_result h, u;
        ok = call(QN_F_MOLECULE, text("H 0 0 0; H 0 0 0.735"), text("parity"), NULL, NULL, NULL, NULL, &h) && h.rows == 5 &&
             h.cols == 2 && !strcmp(h.c[8].text, "XX") && fabs(h.c[9].num - 0.18093120) < 1e-7;
        if (ok) snprintf(line, sizeof line, "H2: %d terms on %d qubits, XX %.8f", h.rows, (int)strlen(h.c[0].text), h.c[9].num);
        check(ok, "QMOLECULE", ok ? line : h.error);
        int ok2 = ok && call(QN_F_UCCSD, number(2), number(2), text("parity"), NULL, NULL, NULL, &u);
        if (ok2) {
            slots[0] = (qn_arg){h.c, h.rows, h.cols, 1};
            slots[1] = (qn_arg){u.c, u.rows, u.cols, 1};
            ok2 = call(QN_F_VQE, &slots[0], &slots[1], NULL, NULL, NULL, NULL, &r) && fabs(r.c[0].num + 1.137306) < 1e-5;
            if (ok2) snprintf(line, sizeof line, "H2's energy %.6f Ha with %d parameters", r.c[0].num, r.cols - 1);
            check(ok2, "QUCCSD with QVQE", ok2 ? line : r.error);
            qn_free(&r);
            qn_free(&u);
        } else if (ok)
            check(0, "QUCCSD", u.error);
        qn_free(&h);
    }
#endif

    /* what cannot run says why */
    ok = !call(QN_F_COUNTS, text("hh 0"), NULL, NULL, NULL, NULL, NULL, &r) && strstr(r.error, "unknown gate \"hh\"");
    check(ok, "a wrong circuit is refused", r.error);
    qn_free(&r);
    ok = !call(QN_F_COUNTS, text("h 0"), number(10), text("ibm"), NULL, NULL, NULL, &r) && r.error[0];
    check(ok, "the ibm backend is refused", r.error);
    qn_free(&r);

    puts(failed ? "FAILED" : "PASS");
    return failed;
}
