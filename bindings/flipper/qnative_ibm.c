/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Flipper Zero: a circuit on an IBM quantum computer through the WiFi Developer Board (qnative_ibm.h). */
#include "qnative_ibm.h"

#include <expansion/expansion.h>
#include <furi.h>
#include <furi_hal_serial.h>
#include <furi_hal_serial_control.h>
#include <storage/storage.h>

#define SETTINGS_DIR EXT_PATH("apps_data/qnative")
#define SETTINGS_FILE SETTINGS_DIR "/ibm.txt"
#define TEMPLATE "wifi=\npassword=\nkey=\ncrn=\ndevice=ibm_fez\n"
#define SETTINGS_MAX 1500
#define QUBITS_MAX 129
#define OUTCOMES 20
#define NOTES 4
#define PER_ROW 20       /* an outcome's bits on one row of the screen */
#define ROWS 5           /* rows of text below the title */
#define SILENCE_MS 6000  /* the board answers a request at once: longer than this, it is not there */

typedef struct {
    char bits[QUBITS_MAX + 1];
    uint16_t count;
} Outcome;

struct QIbm {
    Expansion *expansion;
    FuriHalSerialHandle *serial;
    FuriStreamBuffer *rx;
    char line[QUBITS_MAX + 40];
    size_t line_len;
    bool waiting, done, heard; /* a request is out; its answer ended; the board sent anything at all */
    uint32_t started;
    char status[48], error[120], job[40], device[32], note[NOTES][40];
    int notes, qubits, shots, twoq;
    Outcome *outcome;
    int outcomes, top;
    uint16_t *run;             /* every run's outcome, for a game (qibm_send_runs) */
    int runs, run_max;
    bool connected;            /* IBM took the key */
};

QIbm *qibm_alloc(void)
{
    QIbm *ibm = malloc(sizeof(QIbm));
    memset(ibm, 0, sizeof *ibm);
    return ibm;
}

static void on_rx(FuriHalSerialHandle *handle, FuriHalSerialRxEvent event, void *context)
{
    QIbm *ibm = context;
    if (event & FuriHalSerialRxEventData) {
        uint8_t byte = furi_hal_serial_async_rx(handle);
        furi_stream_buffer_send(ibm->rx, &byte, 1, 0);
    }
}

static void serial_close(QIbm *ibm)
{
    if (ibm->serial) {
        furi_hal_serial_async_rx_stop(ibm->serial);
        furi_hal_serial_deinit(ibm->serial);
        furi_hal_serial_control_release(ibm->serial);
        ibm->serial = NULL;
    }
    if (ibm->expansion) {
        expansion_enable(ibm->expansion);
        furi_record_close(RECORD_EXPANSION);
        ibm->expansion = NULL;
    }
    if (ibm->rx) furi_stream_buffer_free(ibm->rx);
    ibm->rx = NULL;
}

static bool serial_open(QIbm *ibm)
{
    ibm->expansion = furi_record_open(RECORD_EXPANSION);
    expansion_disable(ibm->expansion); /* the pins are the board's, not an expansion module's */
    ibm->serial = furi_hal_serial_control_acquire(FuriHalSerialIdUsart);
    if (!ibm->serial) {
        serial_close(ibm);
        return false;
    }
    ibm->rx = furi_stream_buffer_alloc(2048, 1);
    furi_hal_serial_init(ibm->serial, 115200);
    furi_hal_serial_async_rx_start(ibm->serial, on_rx, ibm, false);
    return true;
}

static void tx(QIbm *ibm, const char *text)
{
    furi_hal_serial_tx(ibm->serial, (const uint8_t *)text, strlen(text));
}

void qibm_free(QIbm *ibm)
{
    serial_close(ibm);
    if (ibm->outcome) free(ibm->outcome);
    if (ibm->run) free(ibm->run);
    free(ibm);
}

static void fail(QIbm *ibm, const char *why)
{
    snprintf(ibm->error, sizeof ibm->error, "%s", why);
    ibm->waiting = false;
    ibm->done = true;
}

/* the settings' file as the board's lines (W P K I D C), sent; false with the reason on the screen */
static bool send_settings(QIbm *ibm)
{
    static const struct {
        const char *name;
        char letter;
        bool needed;
    } KEY[] = {{"wifi", 'W', true}, {"password", 'P', false}, {"key", 'K', true}, {"crn", 'I', true},
               {"device", 'D', true}, {"chain", 'C', false}};
    char *text = malloc(SETTINGS_MAX + 1);
    size_t len = 0;
    bool found = false;
    Storage *storage = furi_record_open(RECORD_STORAGE);
    File *file = storage_file_alloc(storage);
    if (storage_file_open(file, SETTINGS_FILE, FSAM_READ, FSOM_OPEN_EXISTING)) {
        len = storage_file_read(file, text, SETTINGS_MAX);
        found = true;
    } else { /* a file to fill in */
        storage_file_close(file);
        storage_simply_mkdir(storage, SETTINGS_DIR);
        if (storage_file_open(file, SETTINGS_FILE, FSAM_WRITE, FSOM_CREATE_NEW)) storage_file_write(file, TEMPLATE, strlen(TEMPLATE));
    }
    storage_file_close(file);
    storage_file_free(file);
    furi_record_close(RECORD_STORAGE);
    text[len] = 0;

    unsigned have = 0;
    for (char *p = text; found && *p;) {
        char *end = p + strcspn(p, "\r\n"), *next = end + strspn(end, "\r\n"), *eq;
        *end = 0;
        if ((eq = strchr(p, '=')) && eq[1]) {
            *eq = 0;
            for (size_t k = 0; k < COUNT_OF(KEY); k++)
                if (!strcmp(p, KEY[k].name)) {
                    char head[3] = {KEY[k].letter, ' ', 0};
                    tx(ibm, head), tx(ibm, eq + 1), tx(ibm, "\n");
                    have |= 1u << k;
                    if (KEY[k].letter == 'D') snprintf(ibm->device, sizeof ibm->device, "%s", eq + 1);
                }
        }
        p = next;
    }
    free(text);
    for (size_t k = 0; k < COUNT_OF(KEY); k++)
        if (KEY[k].needed && !(have >> k & 1)) {
            char why[120];
            snprintf(why, sizeof why, "Fill in %s= in SD Card/ apps_data/qnative/ibm.txt", KEY[k].name);
            fail(ibm, found ? why : "Fill in SD Card/apps_data/ qnative/ibm.txt: wifi, password, key, crn, device");
            return false;
        }
    return true;
}

/* a new request: the screen cleared */
static void reset(QIbm *ibm)
{
    serial_close(ibm);
    if (!ibm->outcome) ibm->outcome = malloc(sizeof(Outcome) * OUTCOMES);
    ibm->line_len = 0;
    ibm->done = ibm->heard = ibm->connected = false;
    ibm->runs = 0;
    ibm->waiting = true;
    ibm->error[0] = ibm->job[0] = 0;
    ibm->notes = ibm->outcomes = ibm->top = ibm->qubits = 0;
    snprintf(ibm->status, sizeof ibm->status, "Asking the WiFi board");
    ibm->started = furi_get_tick();
}

/* the UART opened and the settings sent; false with the reason on the screen */
static bool begin(QIbm *ibm)
{
    if (!serial_open(ibm)) {
        fail(ibm, "The Flipper's UART is in use: close what uses it");
        return false;
    }
    if (!send_settings(ibm)) {
        serial_close(ibm);
        return false;
    }
    return true;
}

void qibm_send_circuit(QIbm *ibm, const qf_circuit *circuit, int shots)
{
    char text[QF_COLUMN_TEXT];
    bool takes = true, some = false;
    for (int col = 0; col < QF_COLS; col++) {
        takes = qf_column_text(circuit, col, text, sizeof text) && takes;
        some = some || text[0];
    }
    reset(ibm);
    if (!takes || !some) {
        fail(ibm, some ? "A controlled gate here has no QNative statement (c-...): IBM gets cx, cz, ccx" : "The circuit is empty");
        return;
    }
    if (!begin(ibm)) return;
    snprintf(text, sizeof text, "R %d ", shots);
    tx(ibm, text);
    some = false;
    for (int col = 0; col < QF_COLS; col++) {
        qf_column_text(circuit, col, text, sizeof text);
        if (!text[0]) continue;
        if (some) tx(ibm, "; ");
        tx(ibm, text);
        some = true;
    }
    tx(ibm, "\n");
}

void qibm_send_algorithm(QIbm *ibm, const char *name, int n, int shots)
{
    char text[48];
    reset(ibm);
    if (!begin(ibm)) return;
    snprintf(text, sizeof text, "A %d %s %d\n", shots, name, n);
    tx(ibm, text);
}

void qibm_send_runs(QIbm *ibm, const char *text, int shots)
{
    char head[16];
    reset(ibm);
    if (ibm->run) free(ibm->run);
    ibm->run = malloc(sizeof(uint16_t) * (size_t)shots);
    ibm->run_max = shots;
    if (!begin(ibm)) return;
    snprintf(head, sizeof head, "T %d ", shots);
    tx(ibm, head), tx(ibm, text), tx(ibm, "\n");
}

bool qibm_done(const QIbm *ibm)
{
    return ibm->done;
}

bool qibm_connected(const QIbm *ibm)
{
    return ibm->connected;
}

const char *qibm_error(const QIbm *ibm)
{
    return ibm->error;
}

const char *qibm_status(const QIbm *ibm)
{
    return ibm->status;
}

const char *qibm_job(const QIbm *ibm)
{
    return ibm->job;
}

const char *qibm_device(const QIbm *ibm)
{
    return ibm->device;
}

int qibm_runs(const QIbm *ibm, const uint16_t **run)
{
    *run = ibm->run;
    return ibm->runs;
}

void qibm_stop(QIbm *ibm)
{
    if (ibm->serial && ibm->waiting) { /* the board stops waiting; the job goes on at IBM */
        tx(ibm, "X\n");
        furi_hal_serial_tx_wait_complete(ibm->serial);
    }
    serial_close(ibm);
    ibm->waiting = false;
}

/* one line of the board (wifi/main/qfw.h) */
static void on_line(QIbm *ibm, const char *line)
{
    if (!strcmp(line, ".")) {
        ibm->waiting = false;
        ibm->done = true;
        return;
    }
    if (!line[0] || line[1] != ' ') return; /* not the board's: the ESP32's start-up text */
    const char *v = line + 2;
    ibm->heard = true;
    switch (line[0]) {
    case 'S':
        snprintf(ibm->status, sizeof ibm->status, "%s", v);
        if (!strcmp(v, "IBM: connected")) ibm->connected = true;
        break;
    case 'T': { /* runs, each (qubits + 3) / 4 hexadecimal digits */
        int digits = (ibm->qubits + 3) / 4;
        for (size_t at = 0; digits > 0 && digits <= 4 && strlen(v + at) >= (size_t)digits && ibm->runs < ibm->run_max; at += (size_t)digits) {
            unsigned value = 0;
            for (int d = 0; d < digits; d++) {
                char c = v[at + (size_t)d];
                value = value << 4 | (unsigned)(c >= 'a' ? c - 'a' + 10 : c >= 'A' ? c - 'A' + 10 : c - '0');
            }
            ibm->run[ibm->runs++] = (uint16_t)value;
        }
        break;
    }
    case 'E': snprintf(ibm->error, sizeof ibm->error, "%s", v); break;
    case 'J': snprintf(ibm->job, sizeof ibm->job, "%s", v); break;
    case 'N': sscanf(v, "%d %d %d", &ibm->qubits, &ibm->shots, &ibm->twoq); break;
    case 'M':
        if (ibm->notes < NOTES) snprintf(ibm->note[ibm->notes++], sizeof ibm->note[0], "%s", v);
        break;
    case 'O':
        if (ibm->outcomes < OUTCOMES) {
            Outcome *o = &ibm->outcome[ibm->outcomes];
            size_t n = strcspn(v, " ");
            if (n > QUBITS_MAX) n = QUBITS_MAX;
            memcpy(o->bits, v, n);
            o->bits[n] = 0;
            o->count = (uint16_t)atoi(v + n);
            ibm->outcomes++;
        }
        break;
    }
}

void qibm_poll(QIbm *ibm)
{
    uint8_t byte;
    while (ibm->rx && furi_stream_buffer_receive(ibm->rx, &byte, 1, 0) == 1) {
        if (byte == '\r') continue;
        if (byte == '\n') {
            ibm->line[ibm->line_len] = 0;
            ibm->line_len = 0;
            on_line(ibm, ibm->line);
        } else if (ibm->line_len + 1 < sizeof ibm->line) ibm->line[ibm->line_len++] = (char)byte;
    }
    if (ibm->waiting && !ibm->heard && furi_get_tick() - ibm->started > furi_ms_to_ticks(SILENCE_MS))
        fail(ibm, "No answer from the WiFi board. Is it plugged in, with QNative's latest firmware?");
    if (ibm->done && ibm->serial) serial_close(ibm);
}

/* a text over rows of the screen, broken at spaces; the rows it took */
static int wrapped(Canvas *canvas, int y, const char *text)
{
    char row[40];
    int rows = 0;
    while (*text) {
        size_t n = 0, fit = 0;
        for (;;) { /* as many words as fit */
            size_t next = n + strcspn(text + n, " ");
            if (next >= sizeof row) break;
            memcpy(row, text, next);
            row[next] = 0;
            if (canvas_string_width(canvas, row) > 127 && fit) break;
            fit = next;
            if (!text[next]) break;
            n = next + 1;
        }
        if (!fit) fit = strlen(text) < sizeof row - 1 ? strlen(text) : sizeof row - 1;
        memcpy(row, text, fit);
        row[fit] = 0;
        canvas_draw_str(canvas, 0, y + 10 * rows++, row);
        text += fit;
        while (*text == ' ') text++;
    }
    return rows;
}

/* the rows an outcome takes: one, or a row of its count and rows of PER_ROW bits */
static int rows_of(const QIbm *ibm)
{
    return ibm->qubits <= 18 ? 1 : 1 + (ibm->qubits + PER_ROW - 1) / PER_ROW;
}

static int all_rows(const QIbm *ibm)
{
    return ibm->notes + ibm->outcomes * rows_of(ibm) + (ibm->job[0] ? 1 : 0); /* the job's id last */
}

void qibm_draw(QIbm *ibm, Canvas *canvas)
{
    char text[48];
    canvas_set_font(canvas, FontPrimary);
    const char *title = ibm->done && !ibm->error[0] ? (ibm->device[0] ? ibm->device : "IBM") : "IBM Quantum";
    canvas_draw_str(canvas, 0, 9, title); /* the result: the device it ran on, as proof and for the photo */
    int title_w = canvas_string_width(canvas, title);
    canvas_set_font(canvas, FontSecondary);
    canvas_draw_line(canvas, 0, 11, 127, 11);
    if (ibm->error[0]) {
        int rows = wrapped(canvas, 22, ibm->error);
        if (ibm->job[0] && rows < 4) {
            snprintf(text, sizeof text, "job %.36s", ibm->job);
            canvas_draw_str(canvas, 0, 22 + 10 * rows, text);
        }
        return;
    }
    if (!ibm->done) { /* waiting: what the board says, and for how long */
        uint32_t s = (furi_get_tick() - ibm->started) / furi_ms_to_ticks(1000);
        snprintf(text, sizeof text, "%02lu:%02lu", (unsigned long)(s / 60), (unsigned long)(s % 60));
        canvas_draw_str_aligned(canvas, 127, 9, AlignRight, AlignBottom, text);
        wrapped(canvas, 22, ibm->status);
        if (ibm->device[0]) canvas_draw_str(canvas, 0, 32, ibm->device);
        if (ibm->qubits) {
            snprintf(text, sizeof text, "%d qubits, %d runs, %d cz", ibm->qubits, ibm->shots, ibm->twoq);
            canvas_draw_str(canvas, 0, 42, text);
        }
        if (ibm->job[0]) {
            snprintf(text, sizeof text, "job %.36s", ibm->job);
            canvas_draw_str(canvas, 0, 52, text);
        }
        canvas_draw_str(canvas, 0, 62, "Back: stop waiting");
        return;
    }
    snprintf(text, sizeof text, "%d qubits, %d runs", ibm->qubits, ibm->shots);
    if (title_w + 4 + canvas_string_width(canvas, text) > 128) snprintf(text, sizeof text, "%dq, %d runs", ibm->qubits, ibm->shots);
    if (title_w + 4 + canvas_string_width(canvas, text) > 128) snprintf(text, sizeof text, "%d qubits", ibm->qubits);
    canvas_draw_str_aligned(canvas, 127, 9, AlignRight, AlignBottom, text);
    int row = -ibm->top, per = rows_of(ibm); /* the summary's rows, then the outcomes, from row `top` */
    for (int i = 0; i < ibm->notes; i++, row++)
        if (row >= 0 && row < ROWS) canvas_draw_str(canvas, 0, 21 + 10 * row, ibm->note[i]);
    for (int k = 0; k < ibm->outcomes; k++) {
        const Outcome *o = &ibm->outcome[k];
        if (per == 1) {
            if (row >= 0 && row < ROWS) {
                canvas_draw_str(canvas, 0, 21 + 10 * row, o->bits);
                snprintf(text, sizeof text, "%u", o->count);
                canvas_draw_str_aligned(canvas, 121, 21 + 10 * row, AlignRight, AlignBottom, text);
            }
            row++;
            continue;
        }
        if (row >= 0 && row < ROWS) {
            snprintf(text, sizeof text, "%u run%s:", o->count, o->count == 1 ? "" : "s");
            canvas_draw_str(canvas, 0, 21 + 10 * row, text);
        }
        row++;
        for (size_t at = 0; at < strlen(o->bits); at += PER_ROW, row++) {
            if (row < 0 || row >= ROWS) continue;
            snprintf(text, sizeof text, "%.*s", PER_ROW, o->bits + at);
            canvas_draw_str(canvas, 0, 21 + 10 * row, text);
        }
    }
    if (ibm->job[0] && row >= 0 && row < ROWS) {
        snprintf(text, sizeof text, "job %.36s", ibm->job);
        canvas_draw_str(canvas, 0, 21 + 10 * row, text);
    }
    for (int i = 0; i < 3; i++) { /* more rows above, below: a small arrow */
        if (ibm->top > 0) canvas_draw_line(canvas, 123 + i, 16 - i, 127 - i, 16 - i);
        if (ibm->top + ROWS < all_rows(ibm)) canvas_draw_line(canvas, 123 + i, 59 + i, 127 - i, 59 + i);
    }
}

bool qibm_key(QIbm *ibm, const InputEvent *e)
{
    bool press = e->type == InputTypeShort || e->type == InputTypeRepeat;
    if (e->key == InputKeyBack && e->type == InputTypeShort) {
        qibm_stop(ibm);
        return false;
    }
    if (press && e->key == InputKeyUp && ibm->top > 0) ibm->top--;
    else if (press && e->key == InputKeyDown && ibm->done && ibm->top + ROWS < all_rows(ibm)) ibm->top++;
    return true;
}
