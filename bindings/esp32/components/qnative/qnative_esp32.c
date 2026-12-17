/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for ESP32: two functions to call from a task of a project (qnative_esp32.h).
 *
 *   qnative_hello()        what QNative runs on, and QAOA computed on the chip
 *   qnative_esp32_check()  every QNative function with the result it must give (bindings/core/check.c, the program
 *                          of the Android and iOS checks), then the chip's limits, the time and the free memory;
 *                          its last line is "QNATIVE CHECK DONE PASS" (or FAILED). 0 when it passed. */
#include <stdio.h>
#include <string.h>
#include "esp_heap_caps.h"
#include "esp_timer.h"
#include "qnative_esp32.h"

int qnative_check(void);

/* one argument of one text value */
static qn_arg text(qn_cell *c, const char *s)
{
    *c = (qn_cell){QN_TEXT, 0, s};
    return (qn_arg){c, 1, 1, 0};
}

void qnative_hello(void)
{
    qn_result r;
    qn_init("ESP32", NULL, NULL);
    const qn_arg *none[QN_MAX_ARGS] = {0};
    if (qn_call(QN_F_NATIVE, none, &r)) printf("%s\n", r.c[0].text);
    qn_free(&r);

    /* the cost: 2 when bits 0 and 1 are both 1, -2 when bit 0 is 1, -1 when bit 1 is 1 */
    qn_cell c;
    qn_arg cost = text(&c, "0 1 2; 0 -2; 1 -1");
    const qn_arg *args[QN_MAX_ARGS] = {&cost};
    if (qn_call(QN_F_QAOA, args, &r)) printf("QAOA: the bits %s, cost %g\n", r.c[0].text, r.c[1].num);
    else printf("QAOA: %s\n", r.error);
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

/* the chip's limits: qnative_max_qubits(0) qubits run in its memory, one more is refused with a reason */
static int limits(void)
{
    char why[600];
    int n = qnative_max_qubits(0), failed = 0;
    int ok = ghz(n, why, sizeof why);
    printf("%s GHZ on %d qubits, the limit: %s\n", ok ? "ok  " : "FAIL", n, why);
    failed |= !ok;
    ok = !ghz(n + 1, why, sizeof why) && why[0];
    printf("%s GHZ on %d qubits is refused: %s\n", ok ? "ok  " : "FAIL", n + 1, why);
    failed |= !ok;
    /* QVQE on the chip: up to 32 parameters (the optimizers' static arrays); 33 is refused, not overrun */
    qn_cell c[2] = {{QN_TEXT, 0, "Z 1"}, {QN_TEXT, 0, "ry 0 p32"}};
    qn_arg a[2] = {{&c[0], 1, 1, 0}, {&c[1], 1, 1, 0}};
    const qn_arg *args[QN_MAX_ARGS] = {&a[0], &a[1]};
    qn_result r;
    ok = !qn_call(QN_F_VQE, args, &r) && strstr(r.error, "at most 32");
    printf("%s QVQE with 33 parameters is refused: %s\n", ok ? "ok  " : "FAIL", r.error);
    qn_free(&r);
    failed |= !ok;
    return failed;
}

int qnative_esp32_check(void)
{
    int64_t t = esp_timer_get_time();
    int failed = qnative_check();
    failed |= limits();
    printf("checked in %.1f s; free heap %u bytes, least ever %u\n", (esp_timer_get_time() - t) / 1e6,
           (unsigned)heap_caps_get_free_size(MALLOC_CAP_DEFAULT), (unsigned)heap_caps_get_minimum_free_size(MALLOC_CAP_DEFAULT));
    printf("QNATIVE CHECK DONE %s\n", failed ? "FAILED" : "PASS");
    fflush(stdout);
    return failed;
}
