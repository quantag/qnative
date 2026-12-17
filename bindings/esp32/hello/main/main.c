/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * The smallest QNative program for an ESP32: what QNative runs on, then QAOA, which finds the bits with the lowest
 * cost, computed on the chip. */
#include <stdio.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "qnative_core.h"

/* one argument of one text value */
static qn_arg text(qn_cell *c, const char *s)
{
    *c = (qn_cell){QN_TEXT, 0, s};
    return (qn_arg){c, 1, 1, 0};
}

static void quantum(void *arg)
{
    (void)arg;
    qn_result r;
    qn_init("ESP32", NULL, NULL);

    const qn_arg *none[QN_MAX_ARGS] = {0};
    if (qn_call(QN_F_NATIVE, none, &r)) printf("%s\n", r.c[0].text);
    qn_free(&r);

    /* the cost: 2 when bits 0 and 1 are both 1, -2 when bit 0 is 1, -1 when bit 1 is 1 */
    qn_cell c;
    qn_arg cost = text(&c, "0 1 2; 0 -2; 1 -1");
    const qn_arg *args[QN_MAX_ARGS] = {&cost};
    if (qn_call(QN_F_QAOA, args, &r))
        printf("QAOA: the bits %s, cost %g\n", r.c[0].text, r.c[1].num);
    else
        printf("QAOA: %s\n", r.error);
    qn_free(&r);

    vTaskDelete(NULL);
}

void app_main(void)
{
    xTaskCreate(quantum, "quantum", 48 * 1024, NULL, 5, NULL);   /* the QNative calls need a large stack */
}
