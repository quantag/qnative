/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QuantGames for Flipper Zero (docs/site/runtimes/quantgames.md): quantum games for two Flippers. This file is the
 * Flipper's shell around the games, which have no Flipper in them: qg_play.c is how a game goes, qg_draw.c its
 * screens, qgames.c its circuit and its radio packets. The shell gives them
 *   the buttons, and 20 ticks a second;
 *   the radio: Sub-GHz at 433.92 MHz, the firmware's two-way worker (the one of its Sub-GHz chat);
 *   the quantum computer: the WiFi board with QNative's firmware (qnative_ibm.c, the settings of the QNative app in
 *   apps_data/qnative/ibm.txt), which runs the game's circuit on IBM Quantum and answers every run. Without the
 *   board, the game's own simulator runs the circuit: "Qubits: simulator" in the menu. */
#include <furi.h>
#include <furi_hal.h>
#include <furi_hal_random.h>
#include <gui/gui.h>
#include <input/input.h>
#include <lib/subghz/devices/cc1101_int/cc1101_int_interconnect.h>
#include <lib/subghz/devices/devices.h>
#include <lib/subghz/subghz_tx_rx_worker.h>

#include "qg_draw.h"
#include "qnative_ibm.h"

#define FREQUENCY 433920000

typedef struct {
    FuriMessageQueue *events;
    FuriMutex *mutex;
    qg_game game;
    QIbm *ibm;
    bool asked;               /* a circuit is with the board */
    SubGhzTxRxWorker *radio;  /* while the game needs the radio */
} App;

static void draw(Canvas *canvas, void *context)
{
    App *app = context;
    furi_mutex_acquire(app->mutex, FuriWaitForever);
    qg_draw(canvas, &app->game);
    furi_mutex_release(app->mutex);
}

static void input(InputEvent *event, void *context)
{
    App *app = context;
    furi_message_queue_put(app->events, event, 0);
}

/* ---- what the games ask of the device ---- */

static void radio_send(void *context, const uint8_t *bytes, size_t len)
{
    App *app = context;
    if (app->radio) subghz_tx_rx_worker_write(app->radio, (uint8_t *)bytes, len);
}

static void run(void *context, const char *circuit, int runs)
{
    App *app = context;
    qibm_send_runs(app->ibm, circuit, runs);
    app->asked = true;
}

static void stop(void *context)
{
    App *app = context;
    qibm_stop(app->ibm);
    app->asked = false;
}

static uint32_t random32(void *context)
{
    UNUSED(context);
    return furi_hal_random_get();
}

/* ---- the radio ---- */

static void radio_off(App *app)
{
    if (!app->radio) return;
    if (subghz_tx_rx_worker_is_running(app->radio)) subghz_tx_rx_worker_stop(app->radio);
    subghz_tx_rx_worker_free(app->radio);
    app->radio = NULL;
    subghz_devices_deinit();
    furi_hal_power_suppress_charge_exit();
}

static void radio_on(App *app)
{
    if (!furi_hal_region_is_frequency_allowed(FREQUENCY)) {
        qg_game_failed(&app->game, "This Flipper's region does not allow sending at 433.92 MHz");
        return;
    }
    subghz_devices_init();
    const SubGhzDevice *device = subghz_devices_get_by_name(SUBGHZ_DEVICE_CC1101_INT_NAME);
    app->radio = subghz_tx_rx_worker_alloc();
    furi_hal_power_suppress_charge_enter(); /* the charger's noise off, as the firmware's Sub-GHz does */
    if (!device || !subghz_tx_rx_worker_start(app->radio, device, FREQUENCY)) {
        radio_off(app);
        qg_game_failed(&app->game, "The Sub-GHz radio did not start. Is another app using it?");
    }
}

static void radio_read(App *app)
{
    uint8_t bytes[64];
    while (app->radio && subghz_tx_rx_worker_available(app->radio)) {
        size_t n = subghz_tx_rx_worker_read(app->radio, bytes, sizeof bytes);
        if (!n) break;
        qg_game_radio(&app->game, bytes, n);
    }
}

/* ---- the quantum computer ---- */

/* what the board said since the last look, told to the game: only what a player needs. The talk of WiFi and HTTPS
 * stays off the screen. */
static void board_read(App *app)
{
    const uint16_t *runs;
    const char *status = qibm_status(app->ibm), *job = qibm_job(app->ibm);
    qibm_poll(app->ibm);
    if (qibm_connected(app->ibm) && !app->game.connected) qg_game_connected(&app->game, qibm_device(app->ibm));
    qg_game_state(&app->game, !strcmp(status, "IBM: queued") ? "in the queue" : !strcmp(status, "IBM: running") ? "running" : "");
    if (job[0] && !app->game.job[0]) qg_game_job(&app->game, job);
    if (!qibm_done(app->ibm)) return;
    app->asked = false;
    if (qibm_error(app->ibm)[0]) qg_game_failed(&app->game, qibm_error(app->ibm));
    else {
        int count = qibm_runs(app->ibm, &runs);
        qg_game_runs(&app->game, runs, count);
    }
}

static int key_of(const InputEvent *e)
{
    bool press = e->type == InputTypeShort || e->type == InputTypeRepeat;
    if (e->type == InputTypeShort && e->key == InputKeyOk) return QG_OK;
    if (e->type == InputTypeShort && e->key == InputKeyBack) return QG_BACK;
    if (press && e->key == InputKeyUp) return QG_UP;
    if (press && e->key == InputKeyDown) return QG_DOWN;
    if (press && e->key == InputKeyLeft) return QG_LEFT;
    if (press && e->key == InputKeyRight) return QG_RIGHT;
    return -1;
}

int32_t quantgames_app(void *p)
{
    UNUSED(p);
    App *app = malloc(sizeof(App));
    memset(app, 0, sizeof *app);
    qg_host host = {radio_send, run, stop, random32, app};
    qg_game_init(&app->game, &host);
    app->ibm = qibm_alloc();
    app->events = furi_message_queue_alloc(8, sizeof(InputEvent));
    app->mutex = furi_mutex_alloc(FuriMutexTypeNormal);

    ViewPort *view = view_port_alloc();
    view_port_draw_callback_set(view, draw, app);
    view_port_input_callback_set(view, input, app);
    Gui *gui = furi_record_open(RECORD_GUI);
    gui_add_view_port(gui, view, GuiLayerFullscreen);

    InputEvent event;
    uint32_t tick = furi_get_tick(), period = furi_ms_to_ticks(1000 / QG_FPS);
    for (bool running = true; running;) {
        uint32_t now = furi_get_tick(), wait = now - tick < period ? period - (now - tick) : 0;
        bool key = furi_message_queue_get(app->events, &event, wait) == FuriStatusOk;
        furi_mutex_acquire(app->mutex, FuriWaitForever);
        if (key && key_of(&event) >= 0) running = qg_game_key(&app->game, key_of(&event));
        if (qg_game_radio_on(&app->game) && !app->radio) radio_on(app);
        if (!qg_game_radio_on(&app->game) && app->radio) radio_off(app);
        radio_read(app);
        if (app->asked) board_read(app);
        for (now = furi_get_tick(); now - tick >= period; tick += period) qg_game_tick(&app->game);
        furi_mutex_release(app->mutex);
        view_port_update(view);
    }

    gui_remove_view_port(gui, view);
    furi_record_close(RECORD_GUI);
    view_port_free(view);
    radio_off(app);
    qibm_free(app->ibm);
    furi_mutex_free(app->mutex);
    furi_message_queue_free(app->events);
    free(app);
    return 0;
}
