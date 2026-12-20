/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Excel: an XLL add-in (qnative.xll) whose worksheet functions run on libqarm, the QISA runtime, linked
 * into the add-in. One file, no macros, nothing else to install.
 *
 *   =QNATIVE([backend])                                            what is loaded, and what a backend is
 *   =QRAND([rows], [columns], [backend])                           random numbers in [0, 1) (QRAND)
 *   =QCOUNTS(circuit, [shots], [backend], [outcomes], [oracle])    a circuit measured: outcome, count (QCIRC)
 *   =QENERGY(hamiltonian, ansatz, parameters, [shots], [backend])  <psi(theta)|H|psi(theta)> (QEXPECTN)
 *   =QVQE(hamiltonian, ansatz, [start], [backend], [iterations])   the lowest energy and its parameters
 *   =QEVOLVE(hamiltonian, observable, times, [initial], [accuracy], [backend])     <O(t)> under H (QEVOLVE)
 *   =QAOA(cost, [layers], [shots], [backend], [iterations])        the bits with a small cost (a QUBO)
 *   =QEC(code, distance, [rounds], [noise], [shots], [backend])    error correction: the logical error rate
 *   =QANNEAL(cost, [reads], [backend])                             QAOA's cost by annealing; "dwave": D-Wave
 *   =QLATTICE(model, lattice, [parameters], [options])             a lattice model's Hamiltonian (Ising, Hubbard, ...)
 *   =QSEARCH(f, [bits])                                            Grover's search: an x with f(x) true ("x = 5")
 *   =QMIN(f, [bits]), =QCOUNT(f, [bits]), =QPERIOD(f, [bits])      the least f(x); how many x; the period of f
 *   =QAMPEST(g, [bits], [k]), =QCOLLISION(f, [bits])               the mean of g(x); two x with the same f(x)
 *   =QSIMON(f, [bits]), =QBV(f, [bits])                            Simon's hidden shift; Bernstein-Vazirani's string
 *
 * This file is the Excel adapter of the QNative functions (qkernel/core/qnative_core.c has the functions
 * themselves, the same for every host): it turns Excel's values into the core's, a result into a value or an array
 * for the cells, a failed call into the text "#QNATIVE! ...", and registers the functions with Excel. A range
 * arrives as a grid with one statement in each row; README.md has the details.
 *
 * The backend is an argument, "exact" when it is left out: a workbook sends nothing to a quantum computer unless a
 * cell says "ibm" or "qdmi" (their settings: config.json beside the add-in, or the one QARM_CONFIG names). The
 * functions are not volatile: Excel calls them again only when their inputs change.
 *
 * The functions are asynchronous (Excel 2010 and later: registered as ">...X"): a call goes to a thread of the
 * add-in, which runs the calls one after another, and Excel stays responsive while a job waits in a QPU's queue; the
 * cell shows #GETTING_DATA until xlAsyncReturn gives its result. A result from a quantum computer is kept for the
 * rest of the session: the same call again (a recalculation) gives it without sending a new job. With config.json's
 * "run": "ticket" (or the backend "ibm ticket") QCOUNTS on ibm does not wait: its cell holds the job's ticket, a text
 * that the workbook saves, and QRESULT(ticket) gives the result once the job is done, also after Excel was closed. config.json is
 * read again when it changes (its time or size), before the next call; that also forgets the results kept.
 *
 * Excel's C API is declared in excel_capi.h. Windows, 64-bit Excel; elsewhere this file is built only to test it
 * against a stand-in for Excel (mock_excel.c, tests/test_excel_xll.py). */
#if defined(_WIN32)
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef _CRT_SECURE_NO_WARNINGS
#define _CRT_SECURE_NO_WARNINGS
#endif
#include <windows.h>
#else
#ifndef _GNU_SOURCE
#define _GNU_SOURCE                              /* dladdr */
#endif
#include <dlfcn.h>
#include <pthread.h>
#include <sys/stat.h>
#endif
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "excel_capi.h"
#include "qnative_core.h"

/* ---------------------------------------------------------------- Excel */
static int excel(int xlfn, LPXLOPER12 result, int count, LPXLOPER12 *args)
{
    static excel12_entry entry;
    if (!entry) {
#ifdef _WIN32
        HMODULE process = GetModuleHandleW(NULL);
        FARPROC p = process ? GetProcAddress(process, EXCEL12_ENTRY_NAME) : NULL;
#else
        void *p = dlsym(RTLD_DEFAULT, EXCEL12_ENTRY_NAME);
#endif
        memcpy(&entry, &p, sizeof entry);
    }
    return entry ? entry(xlfn, count, args, result) : xlretFailed;
}

/* a counted UTF-16 string (malloc) from ASCII text */
static XCHAR *xs(const char *s)
{
    size_t n = strlen(s);
    if (n > 32767) n = 32767;
    XCHAR *x = malloc(sizeof *x * (n + 2));
    if (!x) return NULL;
    x[0] = (XCHAR)n;
    for (size_t i = 0; i < n; i++) x[i + 1] = (unsigned char)s[i] < 128 ? (XCHAR)s[i] : (XCHAR)'?';
    x[n + 1] = 0;
    return x;
}

/* ---------------------------------------------------------------- results: the add-in's memory (xlAutoFree12) */
static LPXLOPER12 r_new(uint32_t type)
{
    LPXLOPER12 r = calloc(1, sizeof *r);
    if (r) r->xltype = type | xlbitDLLFree;
    return r;                                    /* NULL: Excel shows #NUM! */
}

static LPXLOPER12 r_text(const char *s)
{
    LPXLOPER12 r = r_new(xltypeStr);
    if (r && !(r->val.str = xs(s))) { free(r); r = NULL; }
    return r;
}

static LPXLOPER12 r_fail(const char *why)
{
    char msg[640];
    snprintf(msg, sizeof msg, "#QNATIVE! %s", why);
    return r_text(msg);
}

static LPXLOPER12 r_grid(int rows, int cols)     /* every cell the number 0 until set */
{
    LPXLOPER12 r = r_new(xltypeMulti);
    if (!r) return NULL;
    r->val.array.lparray = calloc((size_t)rows * (size_t)cols, sizeof(XLOPER12));
    if (!r->val.array.lparray) { free(r); return NULL; }
    r->val.array.rows = rows;
    r->val.array.columns = cols;
    for (int i = 0; i < rows * cols; i++) r->val.array.lparray[i].xltype = xltypeNum;
    return r;
}

static void g_num(LPXLOPER12 g, int i, double v) { g->val.array.lparray[i].xltype = xltypeNum; g->val.array.lparray[i].val.num = v; }

static void g_text(LPXLOPER12 g, int i, const char *s)
{
    XCHAR *x = xs(s);
    g->val.array.lparray[i].xltype = x ? xltypeStr : xltypeErr;
    if (x) g->val.array.lparray[i].val.str = x;
    else g->val.array.lparray[i].val.err = xlerrNum;
}

static void g_error(LPXLOPER12 g, int i, int err) { g->val.array.lparray[i].xltype = xltypeErr; g->val.array.lparray[i].val.err = err; }

/* a grid, or its one cell as a value when it is 1 x 1 */
static LPXLOPER12 r_shape(LPXLOPER12 g)
{
    if (!g || g->val.array.rows * g->val.array.columns != 1) return g;
    XLOPER12 one = g->val.array.lparray[0];
    free(g->val.array.lparray);
    g->val = one.val;
    g->xltype = one.xltype | xlbitDLLFree;
    return g;
}

XLL_EXPORT void XLL_CALL xlAutoFree12(LPXLOPER12 p)
{
    if (!p) return;
    if (XLTYPE(p) == xltypeMulti && p->val.array.lparray) {
        size_t n = (size_t)p->val.array.rows * (size_t)p->val.array.columns;
        for (size_t i = 0; i < n; i++)
            if (XLTYPE(&p->val.array.lparray[i]) == xltypeStr) free(p->val.array.lparray[i].val.str);
        free(p->val.array.lparray);
    } else if (XLTYPE(p) == xltypeStr)
        free(p->val.str);
    free(p);
}

/* ---------------------------------------------------------------- Excel's values, and the core's */
/* an argument of Excel as the core's: the cells of a range, or one value. *keep: its memory (free) */
static int arg_in(const XLOPER12 *x, qn_arg *a, void **keep)
{
    const XLOPER12 *c = x;
    int rows = 1, cols = 1, multi = x && XLTYPE(x) == xltypeMulti;
    *keep = NULL;
    memset(a, 0, sizeof *a);
    if (!x) return 1;                            /* left out */
    if (multi) { c = x->val.array.lparray; rows = x->val.array.rows; cols = x->val.array.columns; }
    size_t n = (size_t)rows * (size_t)cols, chars = 0;
    for (size_t i = 0; i < n; i++)
        if (XLTYPE(&c[i]) == xltypeStr) chars += (c[i].val.str ? (size_t)c[i].val.str[0] : 0) + 1;
    qn_cell *cells = malloc(sizeof *cells * (n ? n : 1) + chars);
    if (!cells) return 0;
    char *text = (char *)(cells + (n ? n : 1));
    for (size_t i = 0; i < n; i++) {
        qn_cell *o = &cells[i];
        o->num = 0;
        o->text = NULL;
        switch (XLTYPE(&c[i])) {
        case xltypeStr: {
            size_t len = c[i].val.str ? (size_t)c[i].val.str[0] : 0;
            for (size_t k = 0; k < len; k++) text[k] = c[i].val.str[k + 1] < 128 ? (char)c[i].val.str[k + 1] : '?';
            text[len] = 0;
            o->kind = QN_TEXT;
            o->text = text;
            text += len + 1;
            break;
        }
        case xltypeNum: o->kind = QN_NUM; o->num = c[i].val.num; break;
        case xltypeInt: o->kind = QN_NUM; o->num = c[i].val.w; break;
        case xltypeBool: o->kind = QN_NUM; o->num = c[i].val.xbool ? 1 : 0; break;
        case xltypeMissing: case xltypeNil: o->kind = QN_NONE; break;
        default: o->kind = QN_ERROR;
        }
    }
    *keep = cells;
    *a = (qn_arg){cells, rows, cols, multi};
    return 1;
}

/* a result of the core for Excel: an array for the cells, or a value when it is 1 x 1 */
static LPXLOPER12 result_out(const qn_result *r)
{
    LPXLOPER12 out = r_grid(r->rows, r->cols);
    for (int i = 0; out && i < r->rows * r->cols; i++)
        switch (r->c[i].kind) {
        case QN_NUM: g_num(out, i, r->c[i].num); break;
        case QN_TEXT: g_text(out, i, r->c[i].text); break;
        case QN_ERROR: g_error(out, i, r->c[i].num ? xlerrNum : xlerrValue); break;
        default: g_text(out, i, "");
        }
    return r_shape(out);
}

/* ---------------------------------------------------------------- the runtime */
#ifdef _WIN32
/* Excel calls a function at each keystroke in its Function Arguments and Replace dialogs (windows of the class
 * bosa_sdm_XL...): no jobs go to a quantum computer from there */
static BOOL CALLBACK dialog_window(HWND w, LPARAM found)
{
    char cls[32];
    if (GetClassNameA(w, cls, sizeof cls) && !strncmp(cls, "bosa_sdm_XL", 11)) { *(int *)found = 1; return FALSE; }
    return TRUE;
}
static int in_dialog(void)
{
    int found = 0;
    EnumThreadWindows(GetCurrentThreadId(), dialog_window, (LPARAM)&found);
    return found;
}
#else
static int in_dialog(void) { return 0; }
#endif


/* ---------------------------------------------------------------- the add-in's thread */
#ifdef _WIN32
typedef CRITICAL_SECTION qlock;
typedef CONDITION_VARIABLE qcond;
static void lock_init(qlock *l) { InitializeCriticalSection(l); }
static void lock(qlock *l) { EnterCriticalSection(l); }
static void unlock(qlock *l) { LeaveCriticalSection(l); }
static void cond_init(qcond *c) { InitializeConditionVariable(c); }
static void cond_wait(qcond *c, qlock *l) { SleepConditionVariableCS(c, l, INFINITE); }
static void cond_signal(qcond *c) { WakeConditionVariable(c); }
#else
typedef pthread_mutex_t qlock;
typedef pthread_cond_t qcond;
static void lock_init(qlock *l) { pthread_mutex_init(l, NULL); }
static void lock(qlock *l) { pthread_mutex_lock(l); }
static void unlock(qlock *l) { pthread_mutex_unlock(l); }
static void cond_init(qcond *c) { pthread_cond_init(c, NULL); }
static void cond_wait(qcond *c, qlock *l) { pthread_cond_wait(c, l); }
static void cond_signal(qcond *c) { pthread_cond_signal(c); }
#endif

typedef struct job {                             /* a call of a worksheet function, waiting for the thread */
    struct job *next;
    int f, dialog, ok;                           /* dialog: Excel's Function Arguments dialog was open */
    qn_arg a[QN_MAX_ARGS];
    void *keep[QN_MAX_ARGS];
    XLOPER12 handle;                             /* Excel's handle of the call (xltypeBigData) */
} job;

typedef struct kept {                            /* a result from a quantum computer, for the same call again */
    struct kept *next;
    char *key;
    qn_result r;
} kept;

static qlock q_lock;
static qcond q_cond;
static job *q_head, *q_tail;
static int q_ready, q_running, q_stop;
static kept *g_kept;
static int g_dialog, g_remote;                   /* the call being run: from a dialog; it went to a device */
static char g_beside[1024];                      /* config.json beside the add-in */
static struct { int exists; long long time, size; char path[1024]; } g_seen;   /* config.json as last read */

/* no jobs to a quantum computer from a dialog; and note that a call goes to one */
static int guard(const char *backend, int remote, char *why, size_t len)
{
    if (remote) g_remote = 1;
    if (!remote || !g_dialog) return 1;
    snprintf(why, len, "not sent to %s while this dialog is open: press OK", backend);
    return 0;
}

/* the file's time and size (exists 0: it is not there) */
static void stat_of(const char *path, int *exists, long long *time, long long *size)
{
    *exists = 0; *time = *size = 0;
    if (!path[0]) return;
#ifdef _WIN32
    WIN32_FILE_ATTRIBUTE_DATA d;
    if (!GetFileAttributesExA(path, GetFileExInfoStandard, &d)) return;
    *time = ((long long)d.ftLastWriteTime.dwHighDateTime << 32) | d.ftLastWriteTime.dwLowDateTime;
    *size = ((long long)d.nFileSizeHigh << 32) | d.nFileSizeLow;
#else
    struct stat st;
    if (stat(path, &st)) return;
#if defined(__APPLE__)
    *time = (long long)st.st_mtimespec.tv_sec * 1000000000LL + st.st_mtimespec.tv_nsec;
#else
    *time = (long long)st.st_mtim.tv_sec * 1000000000LL + st.st_mtim.tv_nsec;
#endif
    *size = (long long)st.st_size;
#endif
    *exists = 1;
}

static void forget_kept(void)
{
    while (g_kept) { kept *k = g_kept; g_kept = k->next; qn_free(&k->r); free(k->key); free(k); }
}

/* config.json again when it was created, changed or deleted since it was read: the one QARM_CONFIG names, or the
 * one beside the add-in */
static void config_again(void)
{
    const char *env = getenv("QARM_CONFIG");
    const char *path = env && *env ? env : g_beside;
    int exists;
    long long time, size;
    stat_of(path, &exists, &time, &size);
    if (!strcmp(path, g_seen.path) && exists == g_seen.exists && time == g_seen.time && size == g_seen.size) return;
    int first = !g_seen.path[0];
    snprintf(g_seen.path, sizeof g_seen.path, "%s", path);
    g_seen.exists = exists; g_seen.time = time; g_seen.size = size;
    if (first) return;                           /* as qn_init read it */
    qn_config(exists ? path : "");
    forget_kept();
}

/* a call as text, to know it again: the function and every cell of its arguments */
static char *key_of(const job *j)
{
    size_t n = 64;
    int nargs = qn_functions[j->f].nargs;
    for (int i = 0; i < nargs; i++)
        for (int c = 0; j->a[i].c && c < j->a[i].rows * j->a[i].cols; c++)
            n += 40 + (j->a[i].c[c].text ? strlen(j->a[i].c[c].text) : 0);
    char *k = malloc(n), *p = k;
    if (!k) return NULL;
    p += sprintf(p, "%d", j->f);
    if (j->f == QN_F_RESULT) nargs = 2;          /* its last argument only makes Excel call it again */
    for (int i = 0; i < nargs; i++) {
        const qn_arg *a = &j->a[i];
        p += sprintf(p, "|%dx%d%c", a->rows, a->cols, a->grid ? 'g' : 'v');
        for (int c = 0; a->c && c < a->rows * a->cols; c++) {
            const qn_cell *x = &a->c[c];
            if (x->kind == QN_TEXT) p += sprintf(p, ";t%s", x->text);
            else p += sprintf(p, ";%d:%.17g", x->kind, x->num);
        }
    }
    return k;
}

/* a result to Excel for a call's handle, from this thread; the add-in frees it after (Excel copies it) */
static void async_return(XLOPER12 *handle, LPXLOPER12 v)
{
    XLOPER12 num, ret;
    LPXLOPER12 val = v;
    if (!val) { memset(&num, 0, sizeof num); num.xltype = xltypeErr; num.val.err = xlerrNum; val = &num; }
    uint32_t type = val->xltype;
    val->xltype &= ~(uint32_t)xlbitDLLFree;
    LPXLOPER12 args[2] = {handle, val};
    excel(xlAsyncReturn, &ret, 2, args);
    if (v) { v->xltype = type; xlAutoFree12(v); }
}

static void run_job(job *j)
{
    LPXLOPER12 out = NULL;
    const qn_arg *p[QN_MAX_ARGS] = {NULL, NULL, NULL, NULL, NULL, NULL};
    for (int i = 0; i < qn_functions[j->f].nargs; i++) p[i] = &j->a[i];
    config_again();
    char *key = j->ok ? key_of(j) : NULL;
    kept *k = g_kept;
    while (key && k && strcmp(k->key, key)) k = k->next;
    if (k) out = result_out(&k->r);              /* the same call already ran on a quantum computer */
    else if (j->ok) {
        qn_result r;
        g_dialog = j->dialog;
        g_remote = 0;
        int ok = qn_call(j->f, p, &r);
        if (ok) out = result_out(&r);
        else if (r.error[0]) out = r_fail(r.error);
        /* QRESULT's "queued" or "running" is not the job's result: the next call asks the quantum computer again */
        int pending = j->f == QN_F_RESULT && ok && r.rows == 1 && r.cols == 1 && r.c && r.c[0].kind == QN_TEXT;
        kept *n = ok && g_remote && key && !pending ? calloc(1, sizeof *n) : NULL;
        if (n) { n->key = key; n->r = r; n->next = g_kept; g_kept = n; key = NULL; }
        else qn_free(&r);
    }
    free(key);
    async_return(&j->handle, out);
}

#ifdef _WIN32
static DWORD WINAPI worker(LPVOID self)
#else
static void *worker(void *self)
#endif
{
    for (;;) {
        lock(&q_lock);
        while (!q_head && !q_stop) cond_wait(&q_cond, &q_lock);
        job *j = q_head;
        if (j) { q_head = j->next; if (!q_head) q_tail = NULL; }
        else q_running = 0;                      /* stopped, and nothing left to do */
        unlock(&q_lock);
        if (!j) break;
        run_job(j);
        for (int i = 0; i < QN_MAX_ARGS; i++) free(j->keep[i]);
        free(j);
    }
#ifdef _WIN32
    FreeLibraryAndExitThread((HMODULE)self, 0);  /* the add-in stays loaded while the thread runs */
#else
    (void)self;
    return NULL;
#endif
}

#ifndef _WIN32
static pthread_t g_thread;
#endif

static void start_worker(void)
{
    if (!q_ready) { lock_init(&q_lock); cond_init(&q_cond); q_ready = 1; }
    lock(&q_lock);
    q_stop = 0;
    if (!q_running) {
#ifdef _WIN32
        static char anchor;
        HMODULE self = NULL;
        GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS, (LPCSTR)&anchor, &self);
        HANDLE t = CreateThread(NULL, 0, worker, self, 0, NULL);
        if (t) { CloseHandle(t); q_running = 1; }
        else if (self) FreeLibrary(self);
#else
        if (!pthread_create(&g_thread, NULL, worker, NULL)) q_running = 1;
#endif
    }
    unlock(&q_lock);
}

static void stop_worker(void)
{
    if (!q_ready) return;
    lock(&q_lock);
    q_stop = 1;
    int running = q_running;
    cond_signal(&q_cond);
    unlock(&q_lock);
#ifndef _WIN32
    if (running) pthread_join(g_thread, NULL);
#else
    (void)running;                               /* the thread finishes the calls it has, then lets the add-in go */
#endif
}

static void init(void)
{
    static int done;
    static char anchor;
    char path[900] = "", config[1024] = "";
    if (done) return;
    done = 1;
#ifdef _WIN32                                    /* config.json beside the add-in */
    HMODULE self = NULL;
    if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                           (LPCSTR)&anchor, &self)) {
        DWORD n = GetModuleFileNameA(self, path, (DWORD)sizeof path);
        if (n == 0 || n >= sizeof path) path[0] = 0;
    }
#else
    Dl_info info;
    if (dladdr(&anchor, &info) && info.dli_fname) snprintf(path, sizeof path, "%s", info.dli_fname);
#endif
    char *slash = strrchr(path, '\\');
    char *other = strrchr(path, '/');
    if (other > slash) slash = other;
    if (slash) snprintf(config, sizeof config, "%.*sconfig.json", (int)(slash - path + 1), path);
    snprintf(g_beside, sizeof g_beside, "%s", config);
    qn_init("Excel", config, guard);
    config_again();                              /* the file as qn_init read it */
}

/* ---------------------------------------------------------------- the worksheet functions */
/* a call: its arguments copied, for the add-in's thread, which gives the result to Excel when it has it */
static void submit(int f, LPXLOPER12 handle, LPXLOPER12 x0, LPXLOPER12 x1, LPXLOPER12 x2, LPXLOPER12 x3,
                   LPXLOPER12 x4, LPXLOPER12 x5)
{
    LPXLOPER12 x[QN_MAX_ARGS] = {x0, x1, x2, x3, x4, x5};
    init();
    start_worker();
    job *j = calloc(1, sizeof *j);
    if (!j) { async_return(handle, NULL); return; }
    j->f = f;
    j->handle = *handle;
    j->dialog = in_dialog();                     /* Excel's windows are this thread's, not the add-in thread's */
    j->ok = 1;
    for (int i = 0; j->ok && i < qn_functions[f].nargs; i++) j->ok = arg_in(x[i], &j->a[i], &j->keep[i]);
    lock(&q_lock);
    if (q_tail) q_tail->next = j; else q_head = j;
    q_tail = j;
    cond_signal(&q_cond);
    unlock(&q_lock);
}

XLL_EXPORT void XLL_CALL QNATIVE(LPXLOPER12 backend, LPXLOPER12 handle)
{
    submit(QN_F_NATIVE, handle, backend, NULL, NULL, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QRAND(LPXLOPER12 rows, LPXLOPER12 cols, LPXLOPER12 backend, LPXLOPER12 handle)
{
    submit(QN_F_RAND, handle, rows, cols, backend, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QCOUNTS(LPXLOPER12 circuit, LPXLOPER12 shots, LPXLOPER12 backend, LPXLOPER12 outcomes,
                                       LPXLOPER12 oracle, LPXLOPER12 handle)
{
    submit(QN_F_COUNTS, handle, circuit, shots, backend, outcomes, oracle, NULL);
}

XLL_EXPORT void XLL_CALL QENERGY(LPXLOPER12 hamiltonian, LPXLOPER12 ansatz, LPXLOPER12 parameters, LPXLOPER12 shots,
                                       LPXLOPER12 backend, LPXLOPER12 handle)
{
    submit(QN_F_ENERGY, handle, hamiltonian, ansatz, parameters, shots, backend, NULL);
}

XLL_EXPORT void XLL_CALL QVQE(LPXLOPER12 hamiltonian, LPXLOPER12 ansatz, LPXLOPER12 start, LPXLOPER12 backend,
                                    LPXLOPER12 iterations, LPXLOPER12 handle)
{
    submit(QN_F_VQE, handle, hamiltonian, ansatz, start, backend, iterations, NULL);
}

XLL_EXPORT void XLL_CALL QEVOLVE(LPXLOPER12 hamiltonian, LPXLOPER12 observable, LPXLOPER12 times, LPXLOPER12 initial,
                                       LPXLOPER12 accuracy, LPXLOPER12 backend, LPXLOPER12 handle)
{
    submit(QN_F_EVOLVE, handle, hamiltonian, observable, times, initial, accuracy, backend);
}

XLL_EXPORT void XLL_CALL QAOA(LPXLOPER12 cost, LPXLOPER12 layers, LPXLOPER12 shots, LPXLOPER12 backend, LPXLOPER12 iterations, LPXLOPER12 handle)
{
    submit(QN_F_QAOA, handle, cost, layers, shots, backend, iterations, NULL);
}

XLL_EXPORT void XLL_CALL QMOLECULE(LPXLOPER12 geometry, LPXLOPER12 options, LPXLOPER12 charge, LPXLOPER12 multiplicity,
                                         LPXLOPER12 electrons, LPXLOPER12 orbitals, LPXLOPER12 handle)
{
    submit(QN_F_MOLECULE, handle, geometry, options, charge, multiplicity, electrons, orbitals);
}

XLL_EXPORT void XLL_CALL QUCCSD(LPXLOPER12 electrons, LPXLOPER12 orbitals, LPXLOPER12 mapping, LPXLOPER12 multiplicity,
                                      LPXLOPER12 excitations, LPXLOPER12 handle)
{
    submit(QN_F_UCCSD, handle, electrons, orbitals, mapping, multiplicity, excitations, NULL);
}

XLL_EXPORT void XLL_CALL QEC(LPXLOPER12 code, LPXLOPER12 distance, LPXLOPER12 rounds, LPXLOPER12 noise, LPXLOPER12 shots,
                             LPXLOPER12 backend, LPXLOPER12 handle)
{
    submit(QN_F_QEC, handle, code, distance, rounds, noise, shots, backend);
}

XLL_EXPORT void XLL_CALL QANNEAL(LPXLOPER12 cost, LPXLOPER12 reads, LPXLOPER12 backend, LPXLOPER12 handle)
{
    submit(QN_F_ANNEAL, handle, cost, reads, backend, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QRESULT(LPXLOPER12 ticket, LPXLOPER12 outcomes, LPXLOPER12 again, LPXLOPER12 handle)
{
    submit(QN_F_RESULT, handle, ticket, outcomes, again, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QLATTICE(LPXLOPER12 model, LPXLOPER12 lattice, LPXLOPER12 parameters, LPXLOPER12 options, LPXLOPER12 handle)
{
    submit(QN_F_LATTICE, handle, model, lattice, parameters, options, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QSEARCH(LPXLOPER12 f, LPXLOPER12 bits, LPXLOPER12 handle)
{
    submit(QN_F_SEARCH, handle, f, bits, NULL, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QMIN(LPXLOPER12 f, LPXLOPER12 bits, LPXLOPER12 handle)
{
    submit(QN_F_MIN, handle, f, bits, NULL, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QCOUNT(LPXLOPER12 f, LPXLOPER12 bits, LPXLOPER12 handle)
{
    submit(QN_F_COUNT, handle, f, bits, NULL, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QPERIOD(LPXLOPER12 f, LPXLOPER12 bits, LPXLOPER12 handle)
{
    submit(QN_F_PERIOD, handle, f, bits, NULL, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QAMPEST(LPXLOPER12 g, LPXLOPER12 bits, LPXLOPER12 k, LPXLOPER12 handle)
{
    submit(QN_F_AMPEST, handle, g, bits, k, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QCOLLISION(LPXLOPER12 f, LPXLOPER12 bits, LPXLOPER12 handle)
{
    submit(QN_F_COLLISION, handle, f, bits, NULL, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QSIMON(LPXLOPER12 f, LPXLOPER12 bits, LPXLOPER12 handle)
{
    submit(QN_F_SIMON, handle, f, bits, NULL, NULL, NULL, NULL);
}

XLL_EXPORT void XLL_CALL QBV(LPXLOPER12 f, LPXLOPER12 bits, LPXLOPER12 handle)
{
    submit(QN_F_BV, handle, f, bits, NULL, NULL, NULL, NULL);
}

/* ---------------------------------------------------------------- the add-in */
XLL_EXPORT int XLL_CALL xlAutoOpen(void)
{
    XLOPER12 module, v[16], id;
    LPXLOPER12 a[16], pm = &module;
    init();
    if (excel(xlGetName, &module, 0, NULL) != xlretSuccess) return 1;
    start_worker();
    for (int f = 0; f < qn_function_count; f++) {    /* the core's table: each a function of values (Q), asynchronous */
        const qn_function *fn = &qn_functions[f];
        int nargs = fn->nargs, n = 10 + nargs;
        char types[QN_MAX_ARGS + 3];               /* asynchronous: no return value (>), the arguments, the handle (X) */
        types[0] = '>';
        memset(types + 1, 'Q', (size_t)nargs);
        types[nargs + 1] = 'X';
        types[nargs + 2] = 0;
        const char *text[16] = {NULL, fn->name, types, fn->name, fn->args, NULL, "QNative", NULL, NULL, fn->help};
        for (int i = 0; i < nargs; i++) text[10 + i] = fn->arg[i];
        a[0] = &module;
        for (int i = 1; i < n; i++) {
            memset(&v[i], 0, sizeof v[i]);
            a[i] = &v[i];
            if (i == 5) { v[i].xltype = xltypeNum; v[i].val.num = 1; }        /* a worksheet function */
            else if (!text[i]) v[i].xltype = xltypeMissing;                    /* no shortcut, no help topic */
            else { v[i].xltype = xltypeStr; v[i].val.str = xs(text[i]); if (!v[i].val.str) v[i].xltype = xltypeMissing; }
        }
        excel(xlfRegister, &id, n, a);
        for (int i = 1; i < n; i++)
            if (v[i].xltype == xltypeStr) free(v[i].val.str);
    }
    excel(xlFree, NULL, 1, &pm);
    return 1;
}

XLL_EXPORT int XLL_CALL xlAutoClose(void)
{
    stop_worker();
    return 1;
}

/* the name in Excel's Add-ins dialog, with the release the add-in was built for */
XLL_EXPORT LPXLOPER12 XLL_CALL xlAddInManagerInfo12(LPXLOPER12 action)
{
    static XLOPER12 info;
    static XCHAR name[96];
    char text[80];
    double what = 0;
    if (action && XLTYPE(action) == xltypeNum) what = action->val.num;
    else if (action && XLTYPE(action) == xltypeInt) what = action->val.w;
    if (what == 1) {
        int n = snprintf(text, sizeof text, "QNative%s%s: quantum functions (Quantag)", QN_RELEASE[0] ? " " : "",
                         QN_RELEASE);
        if (n < 0 || n >= (int)sizeof text) n = (int)strlen(text);
        name[0] = (XCHAR)n;
        for (int i = 0; i < n; i++) name[i + 1] = (XCHAR)(unsigned char)text[i];
        info.xltype = xltypeStr;
        info.val.str = name;
    } else {
        info.xltype = xltypeErr;
        info.val.err = xlerrValue;
    }
    return &info;
}
