/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for STM32: two functions to call from a project's main(), after the board is set up and printf goes to a
 * UART (bindings/stm32, docs/site/runtimes/stm32.md).
 *
 *   qnative_hello()        what QNative runs on, and QAOA computed on the chip
 *   qnative_stm32_check()  every QNative function with the result it must give (qnative_check.c), then the chip's
 *                          limits; its last line is "QNATIVE CHECK DONE PASS" (or FAILED). 0 when it passed. */
#include "qnative_config.h"
#include <stdio.h>
#include <string.h>
#include "qnative_stm32.h"

int qnative_check(void);
double qarm_now(void);

/* one argument of one text value */
static qn_arg text(qn_cell *c, const char *s)
{
    *c = (qn_cell){QN_TEXT, 0, s};
    return (qn_arg){c, 1, 1, 0};
}

void qnative_hello(void)
{
    qn_result r;
    qn_init(QN_HOST, NULL, NULL);
    const qn_arg *none[QN_MAX_ARGS] = {0};
    if (qn_call(QN_F_NATIVE, none, &r)) printf("%s\r\n", r.c[0].text);
    qn_free(&r);

    /* the cost: 2 when bits 0 and 1 are both 1, -2 when bit 0 is 1, -1 when bit 1 is 1 */
    qn_cell c;
    qn_arg cost = text(&c, "0 1 2; 0 -2; 1 -1");
    const qn_arg *args[QN_MAX_ARGS] = {&cost};
    if (qn_call(QN_F_QAOA, args, &r)) printf("QAOA: the bits %s, cost %g\r\n", r.c[0].text, r.c[1].num);
    else printf("QAOA: %s\r\n", r.error);
    qn_free(&r);
}

/* QCOUNTS of a GHZ state on n qubits on the simulator: 1 when it runs, 0 when refused; the result or the reason */
static int ghz(int n, char *out, size_t len)
{
    char t[400];
    int at = snprintf(t, sizeof t, "h 0");
    for (int q = 1; q < n; q++) at += snprintf(t + at, sizeof t - at, "; cx %d %d", q - 1, q);
    qn_cell c[3] = {{QN_TEXT, 0, t}, {QN_NUM, 100, NULL}, {QN_TEXT, 0, "simulator"}};
    qn_arg a[3] = {{&c[0], 1, 1, 0}, {&c[1], 1, 1, 0}, {&c[2], 1, 1, 0}};
    const qn_arg *args[QN_MAX_ARGS] = {&a[0], &a[1], &a[2]};
    qn_result r;
    int ok = qn_call(QN_F_COUNTS, args, &r);
    if (ok) snprintf(out, len, "%d outcomes", r.rows);
    else snprintf(out, len, "%s", r.error);
    qn_free(&r);
    return ok;
}

/* the chip's limits: qnative_max_qubits(0) qubits run, one more is refused with a reason; QVQE takes at most
 * QARM_OPT_MAX_PARAMS parameters, one more is refused, not overrun */
static int limits(void)
{
    char why[300], p[16];
    int n = qnative_max_qubits(0), failed = 0;
    int ok = ghz(n, why, sizeof why);
    printf("%s GHZ on %d qubits, the limit: %s\r\n", ok ? "ok  " : "FAIL", n, why);
    failed |= !ok;
    ok = !ghz(n + 1, why, sizeof why) && why[0];
    printf("%s GHZ on %d qubits is refused: %s\r\n", ok ? "ok  " : "FAIL", n + 1, why);
    failed |= !ok;
    snprintf(p, sizeof p, "ry 0 p%d", QARM_OPT_MAX_PARAMS);
    qn_cell c[2] = {{QN_TEXT, 0, "Z 1"}, {QN_TEXT, 0, p}};
    qn_arg a[2] = {{&c[0], 1, 1, 0}, {&c[1], 1, 1, 0}};
    const qn_arg *args[QN_MAX_ARGS] = {&a[0], &a[1]};
    qn_result r;
    char most[32];
    snprintf(most, sizeof most, "at most %d", QARM_OPT_MAX_PARAMS);
    ok = !qn_call(QN_F_VQE, args, &r) && strstr(r.error, most);
    printf("%s QVQE with %d parameters is refused: %s\r\n", ok ? "ok  " : "FAIL", QARM_OPT_MAX_PARAMS + 1, r.error);
    qn_free(&r);
    failed |= !ok;
    return failed;
}

int qnative_stm32_check(void)
{
    double t = qarm_now();
    int failed = qnative_check();
    failed |= limits();
    printf("checked in %.1f s\r\n", qarm_now() - t);
    printf("QNATIVE CHECK DONE %s\r\n", failed ? "FAILED" : "PASS");
    fflush(stdout);
    return failed;
}
