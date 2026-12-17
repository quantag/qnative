/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * The check of QNative on an ESP32: every QNative function with the result it must give, then the chip's limits,
 * the time it took and the free memory, in a task with a stack large enough for the QNative calls. */
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "qnative_esp32.h"

static void run(void *arg)
{
    (void)arg;
    qnative_esp32_check();
    vTaskDelete(NULL);
}

void app_main(void)
{
    xTaskCreate(run, "qnative", 48 * 1024, NULL, 5, NULL);
}
