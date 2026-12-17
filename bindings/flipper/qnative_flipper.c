/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Flipper Zero (docs/site/runtimes/flipper.md): a circuit of up to 12 qubits and 32 columns on the
 * screen, its gates placed with the buttons, run on the Flipper itself (qflip_sim.c).
 *
 *   the menu      My circuit (the one being edited, empty at first) and the examples: up, down, OK; Back: leave.
 *   the circuit   4 qubits and 8 columns of it at a time; the screen follows the cursor. Arrows: the cell; OK: the
 *                 cell's next gate (none, H, X, Y, Z, S, T, a control dot); hold OK: run; Back: the menu. The line
 *                 below is the column as a QNative statement.
 *   the result    the outcomes with their exact probabilities, the likeliest first; OK: 100 runs, measured with the
 *                 Flipper's random number generator; up, down: more outcomes; hold OK: the circuit on IBM Quantum;
 *                 Back: the circuit.
 *   IBM Quantum   what to run on an IBM quantum computer through the WiFi board (qnative_ibm.c): My circuit, or an
 *                 algorithm on 5 to 100 qubits; then the job's progress and its result.
 *
 * Each run also writes the circuit as the text of QCOUNTS to the SD card (apps_data/qnative/circuit.txt), to run
 * it on a quantum computer from a QNative that reaches one: the Flipper app itself has no network. */
#include <furi.h>
#include <furi_hal_random.h>
#include <gui/gui.h>
#include <input/input.h>
#include <storage/storage.h>

#include "qflip_sim.h"
#include "qnative_ibm.h"

#define SHOTS 100
#define LIST 100 /* the most outcomes the result's screen lists: every outcome of SHOTS runs has a line */
#define SAVE_DIR EXT_PATH("apps_data/qnative")
#define SAVE_FILE SAVE_DIR "/circuit.txt"
#define ROWS 5      /* outcomes on the result's screen */
#define SEEN_Q 4    /* qubits on the circuit's screen */
#define SEEN_C 8    /* columns on it */
#define WIRE_Y(row) (6 + 12 * (row))
#define COL_X(c) (25 + 13 * (c))
#define MENU_ROWS 5
#define MENU_ITEMS (2 + QF_EXAMPLES) /* My circuit, On IBM Quantum, the examples */
#define MENU_IBM 1
#define SPARE (16 * 1024) /* memory left to the Flipper beside the state */

typedef struct {
    FuriMessageQueue *events;
    FuriMutex *mutex;
    qf_circuit circuit;
    int col, qubit;           /* the cursor */
    int col0, qubit0;         /* the first column and qubit on the screen */
    bool menu;                /* the menu's screen */
    int item, first;          /* its chosen line, and the first one shown */
    bool result;              /* the result's screen */
    bool measured;            /* it shows SHOTS runs, not the exact probabilities */
    bool refused;             /* no memory for the state: the result's screen says so */
    int n;                    /* the qubits of the circuit that ran */
    qf_amp *state;            /* its state, while the result's screen is shown */
    uint16_t outcome[LIST];   /* the outcomes listed, the likeliest first */
    uint32_t value[LIST];     /* each in millionths, or its count */
    int outcomes, top;
    bool choosing;            /* the screen that chooses what runs on IBM */
    bool sent;                /* the screen of the job on IBM */
    int what, size, runs, row; /* the choice: of WHAT, SIZES and RUNS, and its row on the screen */
    QIbm *ibm;
} App;

/* what runs on IBM: My circuit, or an algorithm of the board on so many qubits */
static const char *const WHAT[] = {"My circuit", "GHZ state", "Bernstein-Vazirani", "Random bits"};
static const char *const WHAT_NAME[] = {"", "ghz", "bv", "random"};
static const int SIZES[] = {5, 10, 20, 50, 100};
static const int RUNS[] = {100, 500, 1000};

/* puts an outcome into the list, kept in the order of the values; the least one falls out of a full list */
static void list_add(App *app, int outcome, uint32_t value)
{
    int at = app->outcomes;
    if (at == LIST) {
        if (app->value[LIST - 1] >= value) return;
        at = LIST - 1;
    } else app->outcomes++;
    for (; at > 0 && app->value[at - 1] < value; at--) {
        app->outcome[at] = app->outcome[at - 1];
        app->value[at] = app->value[at - 1];
    }
    app->outcome[at] = (uint16_t)outcome;
    app->value[at] = value;
}

/* the circuit as the text of QCOUNTS, one line, in SAVE_FILE; without an SD card, nothing */
static void save(const qf_circuit *circuit)
{
    char text[QF_COLUMN_TEXT];
    bool some = false;
    Storage *storage = furi_record_open(RECORD_STORAGE);
    storage_simply_mkdir(storage, SAVE_DIR);
    File *file = storage_file_alloc(storage);
    if (storage_file_open(file, SAVE_FILE, FSAM_WRITE, FSOM_CREATE_ALWAYS)) {
        for (int col = 0; col < QF_COLS; col++) {
            qf_column_text(circuit, col, text, sizeof text);
            if (!text[0]) continue;
            if (some) storage_file_write(file, "; ", 2);
            storage_file_write(file, text, strlen(text));
            some = true;
        }
        storage_file_write(file, "\n", 1);
    }
    storage_file_close(file);
    storage_file_free(file);
    furi_record_close(RECORD_STORAGE);
}

static void exact(App *app)
{
    app->outcomes = app->top = 0;
    app->measured = false;
    for (int i = 0; i < 1 << app->n; i++) {
        uint32_t v = (uint32_t)(qf_probability(app->state, i) * 1e6f + 0.5f);
        if (v) list_add(app, i, v);
    }
}

static void run(App *app)
{
    save(&app->circuit);
    app->n = qf_qubits(&app->circuit);
    app->result = true;
    app->outcomes = app->top = 0;
    size_t bytes = sizeof(qf_amp) << app->n;
    app->refused = memmgr_heap_get_max_free_block() < bytes + SPARE;
    if (app->refused) return;
    app->state = malloc(bytes);
    qf_run(&app->circuit, app->n, app->state);
    exact(app);
}

static void measure(App *app)
{
    if (app->refused) return;
    uint16_t seen[SHOTS], count[SHOTS];
    int distinct = 0;
    for (int i = 0; i < SHOTS; i++) {
        int k, o = qf_sample(app->state, app->n, (float)(furi_hal_random_get() >> 8) / 16777216.0f);
        for (k = 0; k < distinct && seen[k] != o; k++) {}
        if (k == distinct) seen[distinct] = (uint16_t)o, count[distinct++] = 0;
        count[k]++;
    }
    app->outcomes = app->top = 0;
    app->measured = true;
    for (int k = 0; k < distinct; k++) list_add(app, seen[k], count[k]);
}

static void leave_result(App *app)
{
    app->result = false;
    if (app->state) free(app->state);
    app->state = NULL;
}

/* a small arrow, 5 wide: its point up, down, left or right of (x, y) */
static void arrow(Canvas *canvas, int x, int y, int dx, int dy)
{
    for (int i = 0; i < 3; i++) {
        if (dy) canvas_draw_line(canvas, x - 2 + i, y - dy * i, x + 2 - i, y - dy * i);
        else canvas_draw_line(canvas, x - dx * i, y - 2 + i, x - dx * i, y + 2 - i);
    }
}

static void draw_circuit(Canvas *canvas, App *app)
{
    char text[QF_COLUMN_TEXT];
    canvas_set_font(canvas, FontSecondary);
    for (int row = 0; row < SEEN_Q; row++) {
        snprintf(text, sizeof text, "q%d", app->qubit0 + row);
        canvas_draw_str(canvas, 0, WIRE_Y(row) + 3, text);
        canvas_draw_line(canvas, 17, WIRE_Y(row), 120, WIRE_Y(row));
    }
    for (int c = 0; c < SEEN_C; c++) {
        int x = COL_X(c), col = app->col0 + c, first = -1, last = -1;
        unsigned controls = qf_controls(&app->circuit, col);
        for (int q = 0; q < QF_QUBITS; q++)
            if (app->circuit.cell[col][q]) {
                if (first < 0) first = q;
                last = q;
            }
        if (controls && first != last) { /* the line of the controls, as far as the screen shows it */
            int a = first - app->qubit0, b = last - app->qubit0;
            if (a < SEEN_Q && b >= 0)
                canvas_draw_line(canvas, x, a < 0 ? 0 : WIRE_Y(a), x, b >= SEEN_Q ? WIRE_Y(SEEN_Q - 1) + 6 : WIRE_Y(b));
        }
        for (int row = 0; row < SEEN_Q; row++) {
            int g = app->circuit.cell[col][app->qubit0 + row], y = WIRE_Y(row);
            if (g == QF_CTRL) {
                canvas_draw_disc(canvas, x, y, 2);
            } else if (g == QF_X && controls) { /* the target of cx: a circle with a cross */
                canvas_set_color(canvas, ColorWhite);
                canvas_draw_disc(canvas, x, y, 4);
                canvas_set_color(canvas, ColorBlack);
                canvas_draw_circle(canvas, x, y, 4);
                canvas_draw_line(canvas, x - 4, y, x + 4, y);
                canvas_draw_line(canvas, x, y - 4, x, y + 4);
            } else if (g) {
                canvas_set_color(canvas, ColorWhite);
                canvas_draw_box(canvas, x - 5, y - 5, 11, 11);
                canvas_set_color(canvas, ColorBlack);
                canvas_draw_frame(canvas, x - 5, y - 5, 11, 11);
                canvas_draw_str_aligned(canvas, x + 1, y, AlignCenter, AlignCenter, qf_letter(g));
            }
        }
    }
    canvas_set_color(canvas, ColorXOR); /* the cursor: its cell in the other colour */
    canvas_draw_box(canvas, COL_X(app->col - app->col0) - 6, WIRE_Y(app->qubit - app->qubit0) - 6, 13, 13);
    canvas_set_color(canvas, ColorBlack);
    /* more of the circuit beyond the screen: arrows on the right edge */
    if (app->qubit0 > 0) arrow(canvas, 125, 4, 0, 1);
    if (app->qubit0 + SEEN_Q < QF_QUBITS) arrow(canvas, 125, 46, 0, -1);
    if (app->col0 > 0) arrow(canvas, 124, 19, 1, 0);
    if (app->col0 + SEEN_C < QF_COLS) arrow(canvas, 126, 31, -1, 0);

    qf_column_text(&app->circuit, app->col, text, sizeof text);
    for (size_t n = strlen(text); n > 2 && canvas_string_width(canvas, text) > 70; n--) /* room for the hint */
        text[n - 1] = 0, text[n - 2] = text[n - 3] = '.';
    if (!text[0]) snprintf(text, sizeof text, "column %d", app->col + 1);
    canvas_draw_str(canvas, 0, 62, text);
    canvas_draw_str_aligned(canvas, 127, 62, AlignRight, AlignBottom, "hold OK: run");
}

static void draw_result(Canvas *canvas, App *app)
{
    char text[40], bits[QF_QUBITS + 1];
    canvas_set_font(canvas, FontPrimary);
    canvas_draw_str(canvas, 0, 9, app->refused ? "No memory" : app->measured ? "100 runs" : "Exact");
    canvas_set_font(canvas, FontSecondary);
    canvas_draw_line(canvas, 0, 11, 127, 11);
    if (app->refused) {
        snprintf(text, sizeof text, "%d qubits need %d KB.", app->n, (int)((sizeof(qf_amp) << app->n) / 1024));
        canvas_draw_str(canvas, 0, 24, text);
        canvas_draw_str(canvas, 0, 36, "Close other apps, or");
        canvas_draw_str(canvas, 0, 46, "use fewer qubits.");
        return;
    }
    canvas_draw_str_aligned(canvas, 127, 9, AlignRight, AlignBottom, "OK: measure");
    int left = 4 + 6 * app->n; /* the bar: between the bits and the number, for up to 8 qubits */
    uint32_t full = app->measured ? SHOTS : 1000000;
    for (int row = 0; row < ROWS && app->top + row < app->outcomes; row++) {
        int y = 21 + 10 * row;
        uint32_t v = app->value[app->top + row];
        qf_outcome(app->outcome[app->top + row], app->n, bits);
        canvas_draw_str(canvas, 0, y, bits);
        if (app->n <= 8) {
            canvas_draw_frame(canvas, left, y - 7, 90 - left, 7);
            canvas_draw_box(canvas, left, y - 7, 2 + (uint32_t)(88 - left) * (v / (full / 100)) / 100, 7);
        }
        if (app->measured) snprintf(text, sizeof text, "%lu", (unsigned long)v);
        else if (v >= 9950) snprintf(text, sizeof text, "%lu.%lu%%", (unsigned long)((v + 500) / 10000), (unsigned long)((v + 500) / 1000 % 10));
        else snprintf(text, sizeof text, "0.%02lu%%", (unsigned long)((v + 50) / 100)); /* below 1%: two places */
        canvas_draw_str_aligned(canvas, 127, y, AlignRight, AlignBottom, text);
    }
    if (app->top > 0) arrow(canvas, 95, 16, 0, 1);
    if (app->top + ROWS < app->outcomes) arrow(canvas, 95, 59, 0, -1);
}

static void draw_choice(Canvas *canvas, App *app)
{
    char text[48], value[3][24];
    canvas_set_font(canvas, FontPrimary);
    canvas_draw_str(canvas, 0, 9, "IBM Quantum");
    canvas_set_font(canvas, FontSecondary);
    canvas_draw_line(canvas, 0, 11, 127, 11);
    snprintf(value[0], sizeof value[0], "%s", WHAT[app->what]);
    if (app->what) snprintf(value[1], sizeof value[1], "%d qubits", SIZES[app->size]);
    else {
        int n = qf_qubits(&app->circuit);
        snprintf(value[1], sizeof value[1], "%d qubit%s", n, n == 1 ? "" : "s");
    }
    snprintf(value[2], sizeof value[2], "%d runs", RUNS[app->runs]);
    for (int row = 0; row < 3; row++) {
        int y = 23 + 11 * row;
        bool fixed = row == 1 && !app->what; /* My circuit has its own qubits */
        if (row == app->row) {
            canvas_draw_box(canvas, 0, y - 8, 128, 10);
            canvas_set_color(canvas, ColorWhite);
        }
        snprintf(text, sizeof text, fixed ? "  %s" : "< %s >", value[row]);
        canvas_draw_str_aligned(canvas, 64, y, AlignCenter, AlignBottom, text);
        canvas_set_color(canvas, ColorBlack);
    }
    canvas_draw_str(canvas, 0, 62, "OK: send");
    canvas_draw_str_aligned(canvas, 127, 62, AlignRight, AlignBottom, "needs the WiFi board");
}

static void draw_menu(Canvas *canvas, App *app)
{
    canvas_set_font(canvas, FontPrimary);
    canvas_draw_str(canvas, 0, 9, "QNative");
    canvas_set_font(canvas, FontSecondary);
    canvas_draw_str_aligned(canvas, 127, 9, AlignRight, AlignBottom, "quantum circuits");
    canvas_draw_line(canvas, 0, 11, 127, 11);
    for (int row = 0; row < MENU_ROWS && app->first + row < MENU_ITEMS; row++) {
        int i = app->first + row, y = 22 + 10 * row;
        if (i == app->item) {
            canvas_draw_box(canvas, 0, y - 8, 120, 10);
            canvas_set_color(canvas, ColorWhite);
        }
        canvas_draw_str(canvas, 3, y, !i ? "My circuit" : i == MENU_IBM ? "On IBM Quantum" : qf_example_name(i - 2));
        canvas_set_color(canvas, ColorBlack);
    }
    if (app->first > 0) arrow(canvas, 125, 16, 0, 1);
    if (app->first + MENU_ROWS < MENU_ITEMS) arrow(canvas, 125, 59, 0, -1);
}

static void draw(Canvas *canvas, void *context)
{
    App *app = context;
    furi_mutex_acquire(app->mutex, FuriWaitForever);
    canvas_clear(canvas);
    if (app->sent) qibm_draw(app->ibm, canvas);
    else if (app->choosing) draw_choice(canvas, app);
    else if (app->menu) draw_menu(canvas, app);
    else if (app->result) draw_result(canvas, app);
    else draw_circuit(canvas, app);
    furi_mutex_release(app->mutex);
}

static void input(InputEvent *event, void *context)
{
    App *app = context;
    furi_message_queue_put(app->events, event, FuriWaitForever);
}

/* a button on the menu's screen; false to leave the app */
static bool menu_key(App *app, const InputEvent *e)
{
    bool press = e->type == InputTypeShort || e->type == InputTypeRepeat;
    if (e->key == InputKeyBack && e->type == InputTypeShort) return false;
    if (e->key == InputKeyOk && e->type == InputTypeShort) {
        if (app->item == MENU_IBM) {
            app->choosing = true;
            return true;
        }
        if (app->item) qf_example(app->item - 2, &app->circuit), app->col = app->qubit = app->col0 = app->qubit0 = 0;
        app->menu = false;
    } else if (press && e->key == InputKeyUp) app->item = (app->item + MENU_ITEMS - 1) % MENU_ITEMS;
    else if (press && e->key == InputKeyDown) app->item = (app->item + 1) % MENU_ITEMS;
    if (app->item < app->first) app->first = app->item;
    if (app->item >= app->first + MENU_ROWS) app->first = app->item - MENU_ROWS + 1;
    return true;
}

static void send(App *app)
{
    app->sent = true;
    if (app->what) qibm_send_algorithm(app->ibm, WHAT_NAME[app->what], SIZES[app->size], RUNS[app->runs]);
    else qibm_send_circuit(app->ibm, &app->circuit, RUNS[app->runs]);
}

static void choice_key(App *app, const InputEvent *e)
{
    bool press = e->type == InputTypeShort || e->type == InputTypeRepeat;
    int step = e->key == InputKeyRight ? 1 : e->key == InputKeyLeft ? -1 : 0;
    if (e->key == InputKeyBack && e->type == InputTypeShort) app->choosing = false;
    else if (e->key == InputKeyOk && e->type == InputTypeShort) send(app);
    else if (press && e->key == InputKeyUp) app->row = (app->row + 2) % 3;
    else if (press && e->key == InputKeyDown) app->row = (app->row + 1) % 3;
    else if (press && step && app->row == 0) app->what = (app->what + (int)COUNT_OF(WHAT) + step) % (int)COUNT_OF(WHAT);
    else if (press && step && app->row == 1) app->size = (app->size + (int)COUNT_OF(SIZES) + step) % (int)COUNT_OF(SIZES);
    else if (press && step && app->row == 2) app->runs = (app->runs + (int)COUNT_OF(RUNS) + step) % (int)COUNT_OF(RUNS);
}

static void circuit_key(App *app, const InputEvent *e)
{
    bool press = e->type == InputTypeShort || e->type == InputTypeRepeat;
    if (e->key == InputKeyBack && e->type == InputTypeShort) app->menu = true, app->item = app->first = 0;
    else if (e->key == InputKeyOk && e->type == InputTypeLong) run(app);
    else if (e->key == InputKeyOk && e->type == InputTypeShort) {
        uint8_t *cell = &app->circuit.cell[app->col][app->qubit];
        *cell = (*cell + 1) % QF_GATES;
    } else if (press && e->key == InputKeyLeft && app->col > 0) app->col--;
    else if (press && e->key == InputKeyRight && app->col < QF_COLS - 1) app->col++;
    else if (press && e->key == InputKeyUp && app->qubit > 0) app->qubit--;
    else if (press && e->key == InputKeyDown && app->qubit < QF_QUBITS - 1) app->qubit++;
    /* the screen follows the cursor */
    if (app->col < app->col0) app->col0 = app->col;
    if (app->col >= app->col0 + SEEN_C) app->col0 = app->col - SEEN_C + 1;
    if (app->qubit < app->qubit0) app->qubit0 = app->qubit;
    if (app->qubit >= app->qubit0 + SEEN_Q) app->qubit0 = app->qubit - SEEN_Q + 1;
}

static void result_key(App *app, const InputEvent *e)
{
    bool press = e->type == InputTypeShort || e->type == InputTypeRepeat;
    if (e->key == InputKeyBack && e->type == InputTypeShort) leave_result(app);
    else if (e->key == InputKeyOk && e->type == InputTypeShort) measure(app);
    else if (e->key == InputKeyOk && e->type == InputTypeLong) app->what = 0, send(app);
    else if (press && e->key == InputKeyUp && app->top > 0) app->top--;
    else if (press && e->key == InputKeyDown && app->top + ROWS < app->outcomes) app->top++;
}

int32_t qnative_app(void *p)
{
    UNUSED(p);
    App *app = malloc(sizeof(App));
    memset(app, 0, sizeof *app);
    app->menu = true;
    app->item = 2; /* the Bell pair: OK shows it */
    app->ibm = qibm_alloc();
    app->events = furi_message_queue_alloc(8, sizeof(InputEvent));
    app->mutex = furi_mutex_alloc(FuriMutexTypeNormal);

    ViewPort *view = view_port_alloc();
    view_port_draw_callback_set(view, draw, app);
    view_port_input_callback_set(view, input, app);
    Gui *gui = furi_record_open(RECORD_GUI);
    gui_add_view_port(gui, view, GuiLayerFullscreen);

    InputEvent event;
    for (bool running = true; running;) {
        /* while a job is on IBM, the board's lines are read and the time shown 4 times a second */
        bool key = furi_message_queue_get(app->events, &event, app->sent ? furi_ms_to_ticks(250) : FuriWaitForever) == FuriStatusOk;
        furi_mutex_acquire(app->mutex, FuriWaitForever);
        if (app->sent) {
            qibm_poll(app->ibm);
            if (key) app->sent = qibm_key(app->ibm, &event);
        } else if (!key) {
        } else if (app->choosing) choice_key(app, &event);
        else if (app->menu) running = menu_key(app, &event);
        else if (app->result) result_key(app, &event);
        else circuit_key(app, &event);
        furi_mutex_release(app->mutex);
        view_port_update(view);
    }

    gui_remove_view_port(gui, view);
    furi_record_close(RECORD_GUI);
    view_port_free(view);
    leave_result(app);
    qibm_free(app->ibm);
    furi_mutex_free(app->mutex);
    furi_message_queue_free(app->events);
    free(app);
    return 0;
}
