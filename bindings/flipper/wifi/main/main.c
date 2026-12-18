/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Flipper Zero, the firmware of the WiFi board (the Flipper's WiFi Developer Board, an ESP32-S2, or an
 * ordinary ESP32 board on four wires): the Flipper app's lines from the
 * UART (qfw.h), WiFi, and HTTPS to IBM Quantum. The circuit's compiler and IBM's API are in qfw.c, which
 * tests/test_flipper_wifi.py runs on a computer; this file is the part that needs the board.
 *
 * The UART runs at 115200 baud. On the ESP32-S2 it is UART0 on GPIO 43 (TX) and 44 (RX), wired by the board to the
 * Flipper's pins 14 and 13, and the log goes to USB. On an ESP32 it is UART2 on GPIO 17 (TX) and 16 (RX), wired by
 * hand to the Flipper's pins 14 and 13, and the log goes to UART0, the board's USB. Nothing is stored on the board: the Flipper sends the WiFi's name and password and the IBM
 * API key with each request. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "driver/uart.h"
#include "esp_crt_bundle.h"
#include "esp_event.h"
#include "esp_http_client.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "qfw.h"

#define VERSION "QNative WiFi 1.1"
#if CONFIG_IDF_TARGET_ESP32S2
#define PORT UART_NUM_0
#define PIN_TX 43
#define PIN_RX 44
#define PORT_NAME "UART0 (GPIO 43, 44)"
#else
#define PORT UART_NUM_2
#define PIN_TX 17
#define PIN_RX 16
#define PORT_NAME "UART2 (TX GPIO 17, RX GPIO 16)"
#endif
#define GOT_IP BIT0
#define LOST BIT1

static const char *TAG = "qnative";
static EventGroupHandle_t wifi_events;
static char joined[64], joined_password[64]; /* the network the board is on */
static char line[QFW_LINE];
static size_t line_len;
static int stop; /* the Flipper sent X */

/* ---- the UART ---- */

static void send_line(void *ctx, const char *text)
{
    (void)ctx;
    uart_write_bytes(PORT, text, strlen(text));
    uart_write_bytes(PORT, "\n", 1);
    ESP_LOGI(TAG, "> %.100s", text);
}

/* the next line from the Flipper within ms (0 when none came): in `line`, without its end */
static int read_line(int ms)
{
    TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(ms);
    for (;;) {
        TickType_t now = xTaskGetTickCount();
        uint8_t c;
        if (uart_read_bytes(PORT, &c, 1, now < end ? end - now : 0) != 1) return 0;
        if (c == '\r') continue;
        if (c == '\n') {
            line[line_len] = 0;
            line_len = 0;
            return 1;
        }
        if (line_len + 1 < sizeof line) line[line_len++] = (char)c;
    }
}

/* ---- WiFi ---- */

static void on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg, (void)data;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        xEventGroupClearBits(wifi_events, GOT_IP);
        xEventGroupSetBits(wifi_events, LOST);
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        xEventGroupSetBits(wifi_events, GOT_IP);
    }
}

/* on the network of the settings: 1, or 0 after an E line */
static int join(const qfw_settings *s)
{
    char text[160];
    if (!s->wifi[0]) {
        send_line(NULL, "E no WiFi network in the settings");
        return 0;
    }
    if ((xEventGroupGetBits(wifi_events) & GOT_IP) && !strcmp(joined, s->wifi) && !strcmp(joined_password, s->password))
        return 1;
    snprintf(text, sizeof text, "S WiFi: joining %.60s", s->wifi);
    send_line(NULL, text);
    wifi_config_t cfg = {0};
    size_t n = strlen(s->wifi), m = strlen(s->password); /* a name of 32 bytes fills the field, with no zero after it */
    memcpy(cfg.sta.ssid, s->wifi, n < sizeof cfg.sta.ssid ? n : sizeof cfg.sta.ssid);
    memcpy(cfg.sta.password, s->password, m < sizeof cfg.sta.password ? m : sizeof cfg.sta.password);
    esp_wifi_disconnect();
    for (int attempt = 0; attempt < 3; attempt++) {
        xEventGroupClearBits(wifi_events, GOT_IP | LOST);
        esp_wifi_set_config(WIFI_IF_STA, &cfg);
        esp_wifi_connect();
        EventBits_t bits = xEventGroupWaitBits(wifi_events, GOT_IP | LOST, pdFALSE, pdFALSE, pdMS_TO_TICKS(15000));
        if (bits & GOT_IP) {
            snprintf(joined, sizeof joined, "%s", s->wifi);
            snprintf(joined_password, sizeof joined_password, "%s", s->password);
            return 1;
        }
    }
    joined[0] = 0;
    snprintf(text, sizeof text, "E WiFi: cannot join %.60s (its name, its password, 2.4 GHz)", s->wifi);
    send_line(NULL, text);
    return 0;
}

/* ---- HTTPS ---- */

typedef struct {
    char *s;
    size_t n, cap;
    int failed;
} answer;

static esp_err_t on_http(esp_http_client_event_t *e)
{
    answer *a = e->user_data;
    if (e->event_id != HTTP_EVENT_ON_DATA || a->failed) return ESP_OK;
    if (a->n + (size_t)e->data_len + 1 > a->cap) {
        size_t cap = a->cap ? a->cap * 2 : 4096;
        while (cap < a->n + (size_t)e->data_len + 1) cap *= 2;
        char *s = realloc(a->s, cap);
        if (!s) {
            a->failed = 1;
            return ESP_OK;
        }
        a->s = s, a->cap = cap;
    }
    memcpy(a->s + a->n, e->data, (size_t)e->data_len);
    a->n += (size_t)e->data_len;
    a->s[a->n] = 0;
    return ESP_OK;
}

static int https(void *ctx, const char *method, const char *url, const char *headers, const char *body, char **resp,
                 char *err, size_t errlen)
{
    (void)ctx;
    answer a = {0};
    esp_http_client_config_t cfg = {
        .url = url,
        .event_handler = on_http,
        .user_data = &a,
        .crt_bundle_attach = esp_crt_bundle_attach,
        .timeout_ms = 30000,
        .buffer_size = 4096,
        .buffer_size_tx = 8192, /* the bearer token is a header of a few KB */
    };
    esp_http_client_handle_t client = esp_http_client_init(&cfg);
    if (!client) {
        snprintf(err, errlen, "HTTPS: no memory for the request");
        return -1;
    }
    esp_http_client_set_method(client, !strcmp(method, "POST") ? HTTP_METHOD_POST : HTTP_METHOD_GET);
    char *copy = headers ? strdup(headers) : NULL; /* "Name: value\r\n" lines */
    for (char *h = copy; h && *h;) {
        char *end = strstr(h, "\r\n"), *colon = strchr(h, ':');
        if (end) *end = 0;
        if (colon) {
            *colon++ = 0;
            while (*colon == ' ') colon++;
            esp_http_client_set_header(client, h, colon);
        }
        h = end ? end + 2 : h + strlen(h);
    }
    if (body) esp_http_client_set_post_field(client, body, (int)strlen(body));
    esp_err_t e = esp_http_client_perform(client);
    int status = e == ESP_OK ? esp_http_client_get_status_code(client) : -1;
    if (e != ESP_OK) snprintf(err, errlen, "HTTPS to %.60s: %s", url, esp_err_to_name(e));
    else if (a.failed) snprintf(err, errlen, "HTTPS: no memory for the answer"), status = -1;
    esp_http_client_cleanup(client);
    free(copy);
    if (status < 0) free(a.s), a.s = NULL;
    else if (!a.s) a.s = calloc(1, 1);
    *resp = a.s;
    ESP_LOGI(TAG, "%s %.80s: %d, %u bytes, %u free", method, url, status, (unsigned)a.n, (unsigned)esp_get_free_heap_size());
    return status;
}

/* waits, and listens to the Flipper: X stops the waiting */
static void wait_ms(void *ctx, int ms)
{
    (void)ctx;
    TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(ms);
    while (!stop) {
        TickType_t now = xTaskGetTickCount();
        if (now >= end) break;
        if (read_line((int)((end - now) * portTICK_PERIOD_MS)) && !strcmp(line, "X")) stop = 1;
    }
}

static int stopped(void *ctx)
{
    (void)ctx;
    return stop;
}

void app_main(void)
{
    esp_err_t e = nvs_flash_init();
    if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }
    uart_config_t uart = {.baud_rate = 115200, .data_bits = UART_DATA_8_BITS, .parity = UART_PARITY_DISABLE,
                          .stop_bits = UART_STOP_BITS_1, .flow_ctrl = UART_HW_FLOWCTRL_DISABLE};
    uart_driver_install(PORT, 2 * QFW_LINE, 0, 0, NULL, 0);
    uart_param_config(PORT, &uart);
    uart_set_pin(PORT, PIN_TX, PIN_RX, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);

    wifi_events = xEventGroupCreate();
    esp_netif_init();
    esp_event_loop_create_default();
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    esp_wifi_init(&init);
    esp_event_handler_instance_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_wifi, NULL, NULL);
    esp_event_handler_instance_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_wifi, NULL, NULL);
    esp_wifi_set_storage(WIFI_STORAGE_RAM); /* the password is not kept on the board */
    esp_wifi_set_mode(WIFI_MODE_STA);
    esp_wifi_start();
    ESP_LOGI(TAG, VERSION ": waiting for the Flipper on " PORT_NAME);

    static qfw_settings settings;
    static char request[QFW_LINE];
    qfw_ibm ibm = {.http = https, .sleep_ms = wait_ms, .cancelled = stopped};
    for (;;) {
        if (!read_line(1000)) continue;
        if (!strcmp(line, "?")) { /* is the board there, with this firmware? */
            send_line(NULL, "S " VERSION);
            send_line(NULL, ".");
        } else if (qfw_setting(&settings, line)) {
            continue;
        } else if ((line[0] == 'R' || line[0] == 'A' || line[0] == 'T') && line[1] == ' ') {
            snprintf(request, sizeof request, "%s", line); /* the waiting reads the Flipper's next lines into line */
            stop = 0;
            if (join(&settings)) qfw_run_line(&settings, &ibm, request, send_line, NULL);
            else send_line(NULL, ".");
        }
    }
}
