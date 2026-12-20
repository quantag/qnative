/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for DuckDB: the extension "qnative", whose SQL functions run on libqarm, the QISA runtime, linked into
 * the extension's file. LOAD 'qnative.duckdb_extension'; then:
 *
 *   SELECT qnative([backend]);                                              what is loaded, and what a backend is
 *   SELECT qrand([backend]);   FROM qrand(n, [backend := ]);                random numbers in [0, 1)
 *   FROM qcounts(circuit, [shots := ], [backend := ], [outcomes := ], [oracle := ]);   outcome, count
 *   SELECT qenergy(hamiltonian, ansatz, [parameters], [shots], [backend]);  <psi(theta)|H|psi(theta)>
 *   SELECT qvqe(hamiltonian, ansatz, [start], [backend], [iterations]);     {energy, parameters}
 *   FROM qresult(ticket, [outcomes := ]);                                   the job of a ticket: as qcounts, or its state
 *   FROM qevolve(hamiltonian, observable, times, [initial := ], [accuracy := ], [backend := ]);     t, value
 *   SELECT qaoa(cost, [layers], [shots], [backend], [iterations]);          {bits, cost, share, mean, ones}
 *   SELECT qaoa_agg(i, j, w) FROM a_table;                                  the same, the cost from rows
 *   SELECT qanneal(cost, [reads], [backend]);                               as qaoa's, by annealing (dwave: D-Wave)
 *   SELECT qmolecule(geometry, [options], [charge], [multiplicity], [electrons], [orbitals]);   a Hamiltonian
 *   SELECT qmolecule_agg(atom, x, y, z) FROM atoms;                         the same, the atoms from rows
 *   FROM qmolecule_info(geometry, [options := ], ...);                      name, value
 *   SELECT quccsd(electrons, orbitals, [mapping], [multiplicity], [excitations]);   the UCCSD ansatz
 *   SELECT qlattice(model, lattice, [parameters], [options]);               a lattice model's Hamiltonian (or ansatz)
 *   FROM qlattice_info(model, lattice, [parameters := ], [options := ]);    name, value
 *   SELECT qec(code, distance, [rounds], [noise], [shots], [backend]);      {rate, standard_error}
 *   SELECT qnative_backend([backend]);   SELECT qnative_config([path]);     the settings
 *
 * This file is the DuckDB adapter of the QNative functions (qkernel/core/qnative_core.c has the functions
 * themselves, the same for every host, Excel and PostgreSQL among them): it turns SQL values into the core's, a
 * result into a value or rows, and a failed call into an SQL error with the core's message.
 *
 * What DuckDB decides:
 * - A function that gives one value, or one row of values (a STRUCT), is a scalar function: it runs for each row of
 *   a query. Its optional arguments are given in order, and NULL takes the default (DuckDB's scalar functions have
 *   no arguments by name). A function that gives rows is a table function: its optional arguments are given by
 *   name (shots := 100), and its arguments are constants.
 * - A scalar function and an aggregate cannot share a name, so the aggregates are qaoa_agg and qmolecule_agg.
 * - DuckDB runs a query on many threads and the core keeps state, so one call of the core runs at a time.
 * - The settings are the process's: qnative_backend (the backend of a call that names none) and qnative_config
 *   (the config.json with the devices and their API keys; the environment's QARM_CONFIG otherwise).
 *
 * Built against the stable C extension API of DuckDB 1.2 (duckdb_capi/duckdb_extension.h), so one file serves
 * DuckDB 1.2 and every later version. README.md has the details; tests/test_duckdb.py runs every function. */
#include "duckdb_extension.h"

#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "qnative_core.h"

#ifdef _WIN32
#include <windows.h>
static SRWLOCK core_lock = SRWLOCK_INIT;
static void lock(void) { AcquireSRWLockExclusive(&core_lock); }
static void unlock(void) { ReleaseSRWLockExclusive(&core_lock); }
#else
#include <pthread.h>
static pthread_mutex_t core_lock = PTHREAD_MUTEX_INITIALIZER;
static void lock(void) { pthread_mutex_lock(&core_lock); }
static void unlock(void) { pthread_mutex_unlock(&core_lock); }
#endif

DUCKDB_EXTENSION_EXTERN

/* ---------------------------------------------------------------- settings (under the lock) */
static char g_backend[32];                       /* the backend of a call that names none; "": the core's (exact) */

/* ---------------------------------------------------------------- SQL values as the core's */
/* a call's arguments and what they point to; everything allocated for it is freed by call_end */
typedef struct {
    qn_arg a[QN_MAX_ARGS];
    const qn_arg *p[QN_MAX_ARGS];
    void *mem[4 * QN_MAX_ARGS];
    int nmem;
    int oom;
} call;

static const qn_cell LEFT_OUT = {QN_NONE, 0, NULL};

static void call_begin(call *c)
{
    memset(c, 0, sizeof *c);
    for (int i = 0; i < QN_MAX_ARGS; i++) {
        c->a[i] = (qn_arg){&LEFT_OUT, 1, 1, 0};
        c->p[i] = &c->a[i];
    }
}

static void *call_alloc(call *c, size_t n)
{
    void *m = c->nmem < (int)(sizeof c->mem / sizeof c->mem[0]) ? calloc(1, n ? n : 1) : NULL;
    if (!m) { c->oom = 1; return NULL; }
    c->mem[c->nmem++] = m;
    return m;
}

static void call_end(call *c)
{
    for (int i = 0; i < c->nmem; i++) free(c->mem[i]);
    c->nmem = 0;
}

static void a_number(call *c, int i, double v)
{
    qn_cell *cell = call_alloc(c, sizeof *cell);
    if (!cell) return;
    cell->kind = QN_NUM;
    cell->num = v;
    c->a[i] = (qn_arg){cell, 1, 1, 0};
}

/* a text of n bytes (not ended by 0), copied */
static char *a_text(call *c, int i, const char *s, size_t n)
{
    qn_cell *cell = call_alloc(c, sizeof *cell);
    char *copy = call_alloc(c, n + 1);
    if (!cell || !copy) return NULL;
    memcpy(copy, s, n);
    cell->kind = QN_TEXT;
    cell->text = copy;
    c->a[i] = (qn_arg){cell, 1, 1, 0};
    return copy;
}

/* the backend of a call that names none: qnative_backend's */
static void a_default_backend(call *c, int i)
{
    if (g_backend[0]) a_text(c, i, g_backend, strlen(g_backend));
}

/* the call: 1 and the result, or 0 and the reason in why */
static int run(int f, call *c, qn_result *r, char *why, size_t len)
{
    if (c->oom) { snprintf(why, len, "out of memory"); return 0; }
    if (!qn_call(f, c->p, r)) {
        snprintf(why, len, "%s", r->error[0] ? r->error : "out of memory");
        qn_free(r);
        return 0;
    }
    return 1;
}

/* ---------------------------------------------------------------- a row's values in a chunk */
static int is_null(duckdb_vector v, idx_t row)
{
    uint64_t *validity = duckdb_vector_get_validity(v);
    return validity && !duckdb_validity_row_is_valid(validity, row);
}

/* the SQL arguments of a scalar function, as the letters of its spec:
 *   t text   i integer (BIGINT)   d number (DOUBLE)   D numbers (DOUBLE[])   b text, the backend: qnative_backend's
 *   when it is left out */
static void a_from_chunk(call *c, int i, char type, duckdb_vector v, idx_t row)
{
    if (is_null(v, row)) {
        if (type == 'b') a_default_backend(c, i);
        return;
    }
    switch (type) {
    case 't':
    case 'b': {
        duckdb_string_t *s = &((duckdb_string_t *)duckdb_vector_get_data(v))[row];
        a_text(c, i, duckdb_string_t_data(s), duckdb_string_t_length(*s));
        break;
    }
    case 'i': a_number(c, i, (double)((int64_t *)duckdb_vector_get_data(v))[row]); break;
    case 'd': a_number(c, i, ((double *)duckdb_vector_get_data(v))[row]); break;
    case 'D': {
        duckdb_list_entry e = ((duckdb_list_entry *)duckdb_vector_get_data(v))[row];
        duckdb_vector child = duckdb_list_vector_get_child(v);
        double *d = (double *)duckdb_vector_get_data(child);
        qn_cell *cells;
        if (e.length == 0) break;                /* []: left out, as NULL */
        cells = call_alloc(c, sizeof *cells * (size_t)e.length);
        if (!cells) break;
        for (idx_t k = 0; k < e.length; k++) {
            if (is_null(child, e.offset + k)) continue;          /* QN_NONE */
            cells[k].kind = QN_NUM;
            cells[k].num = d[e.offset + k];
        }
        c->a[i] = (qn_arg){cells, 1, (int)e.length, 1};
        break;
    }
    }
}

/* ---------------------------------------------------------------- results into vectors */
static void set_null(duckdb_vector v, idx_t row)
{
    duckdb_vector_ensure_validity_writable(v);
    duckdb_validity_set_row_invalid(duckdb_vector_get_validity(v), row);
}

static void put_double(duckdb_vector v, idx_t row, double x) { ((double *)duckdb_vector_get_data(v))[row] = x; }

/* a list of n elements at row: where its elements go in the child vector, or -1 (no memory) */
static int64_t put_list(duckdb_vector v, idx_t row, idx_t n)
{
    idx_t at = duckdb_list_vector_get_size(v);
    if (duckdb_list_vector_reserve(v, at + n) != DuckDBSuccess || duckdb_list_vector_set_size(v, at + n) != DuckDBSuccess)
        return -1;
    ((duckdb_list_entry *)duckdb_vector_get_data(v))[row] = (duckdb_list_entry){at, n};
    return (int64_t)at;
}

/* what a scalar function, or an aggregate, returns */
enum { R_TEXT, R_NUMBER, R_ENERGY, R_VQE, R_BEST, R_HAMILTONIAN, R_STATEMENTS, R_QEC, R_MIN, R_COUNT, R_MEAN, R_XY };

/* a growing text */
typedef struct { char *s; size_t len, cap; } text_buf;

static int buf_add(text_buf *b, const char *fmt, ...)
{
    char one[512];
    va_list ap;
    int n;
    va_start(ap, fmt);
    n = vsnprintf(one, sizeof one, fmt, ap);
    va_end(ap);
    if (n < 0 || n >= (int)sizeof one) return 0;
    if (b->len + (size_t)n + 1 > b->cap) {
        size_t cap = b->cap ? b->cap * 2 : 256;
        char *s;
        while (cap < b->len + (size_t)n + 1) cap *= 2;
        s = realloc(b->s, cap);
        if (!s) return 0;
        b->s = s;
        b->cap = cap;
    }
    memcpy(b->s + b->len, one, (size_t)n + 1);
    b->len += (size_t)n;
    return 1;
}

/* the result r of a function that returns `ret`, into row `row` of out: 1, or 0 and why. r is freed. */
static int put_result(int ret, qn_result *r, duckdb_vector out, idx_t row, char *why, size_t len)
{
    int ok = 1;
    switch (ret) {
    case R_TEXT:
        duckdb_vector_assign_string_element(out, row, r->c[0].text ? r->c[0].text : "");
        break;
    case R_NUMBER:
        put_double(out, row, r->c[0].num);
        break;
    case R_ENERGY:
        if (r->rows * r->cols != 1) {
            snprintf(why, len, "QENERGY: parameters for %d energies; in SQL a call gives one energy (one set of "
                     "parameters): call it for each row", r->rows * r->cols);
            ok = 0;
        } else
            put_double(out, row, r->c[0].num);
        break;
    case R_VQE: {                                /* {energy, parameters} */
        duckdb_vector list = duckdb_struct_vector_get_child(out, 1);
        int p = r->cols - 1;
        int64_t at = put_list(list, row, (idx_t)(p > 0 ? p : 0));
        if (at < 0) { snprintf(why, len, "out of memory"); ok = 0; break; }
        put_double(duckdb_struct_vector_get_child(out, 0), row, r->c[0].num);
        for (int i = 0; i < p; i++) put_double(duckdb_list_vector_get_child(list), (idx_t)at + (idx_t)i, r->c[1 + i].num);
        break;
    }
    case R_BEST: {                               /* {bits, cost, share, mean, ones}: x0 is the last character */
        const char *bits = r->c[0].text ? r->c[0].text : "";
        duckdb_vector list = duckdb_struct_vector_get_child(out, 4);
        int n = (int)strlen(bits), k = 0;
        int64_t at;
        for (int i = 0; i < n; i++) k += bits[i] == '1';
        at = put_list(list, row, (idx_t)k);
        if (at < 0) { snprintf(why, len, "out of memory"); ok = 0; break; }
        duckdb_vector_assign_string_element(duckdb_struct_vector_get_child(out, 0), row, bits);
        for (int i = 1; i <= 3; i++) put_double(duckdb_struct_vector_get_child(out, (idx_t)i), row, r->c[i].num);
        k = 0;
        for (int i = 0; i < n; i++)
            if (bits[n - 1 - i] == '1') ((int32_t *)duckdb_vector_get_data(duckdb_list_vector_get_child(list)))[at + k++] = i;
        break;
    }
    case R_HAMILTONIAN:                          /* "IIII -0.09; IIIZ 0.17; ...", as qvqe takes it */
    case R_STATEMENTS: {                         /* "x 0; x 1; ..." (QLATTICE's ansatz: one column) */
        text_buf b = {0};
        for (int i = 0; ok && i < r->rows; i++)
            ok = ret == R_HAMILTONIAN && r->cols == 2 ? buf_add(&b, "%s%s %.17g", i ? "; " : "", r->c[2 * i].text, r->c[2 * i + 1].num)
                                      : buf_add(&b, "%s%s", i ? "; " : "", r->c[i].text);
        if (ok) duckdb_vector_assign_string_element_len(out, row, b.s ? b.s : "", b.len);
        else snprintf(why, len, "out of memory");
        free(b.s);
        break;
    }
    case R_QEC:                                  /* {rate, standard_error} */
    case R_MIN:                                  /* {x, value} */
    case R_COUNT:                                /* {count, bound} */
    case R_MEAN:                                 /* {mean, bound} */
    case R_XY:                                   /* {x, y} */
        put_double(duckdb_struct_vector_get_child(out, 0), row, r->c[0].num);
        put_double(duckdb_struct_vector_get_child(out, 1), row, r->c[1].num);
        break;
    }
    qn_free(r);
    return ok;
}

/* ---------------------------------------------------------------- the scalar functions */
typedef struct {
    int f;                                       /* the core's function */
    const char *name;
    const char *args;                            /* the SQL arguments, a letter each (a_from_chunk) */
    int required;                                /* the first of them cannot be left out of a call */
    int ret;
    int is_volatile;                             /* a call gives another result each time: measurements, a random start */
    int first;                                   /* the core's argument of the first SQL argument */
    int backend;                                 /* the core's backend argument, for qnative_backend's default; -1: none */
} scalar_spec;

static const scalar_spec SCALARS[] = {
    {QN_F_NATIVE, "qnative", "b", 0, R_TEXT, 1, 0, 0},
    {QN_F_RAND, "qrand", "b", 0, R_NUMBER, 1, 2, 2},
    {QN_F_ENERGY, "qenergy", "ttDib", 2, R_ENERGY, 1, 0, 4},
    {QN_F_VQE, "qvqe", "ttDbi", 2, R_VQE, 1, 0, 3},
    {QN_F_QAOA, "qaoa", "tiibi", 1, R_BEST, 1, 0, 3},
    {QN_F_ANNEAL, "qanneal", "tib", 1, R_BEST, 1, 0, 2},
    {QN_F_MOLECULE, "qmolecule", "ttiiii", 1, R_HAMILTONIAN, 0, 0, -1},
    {QN_F_UCCSD, "quccsd", "iitit", 2, R_STATEMENTS, 0, 0, -1},
    {QN_F_QEC, "qec", "tiitit", 2, R_QEC, 1, 0, -1},       /* the simulator when left out, not qnative_backend's */
    {QN_F_LATTICE, "qlattice", "tttt", 2, R_HAMILTONIAN, 0, 0, -1},
    {QN_F_SEARCH, "qsearch", "ti", 1, R_NUMBER, 1, 0, -1},
    {QN_F_MIN, "qmin", "ti", 1, R_MIN, 1, 0, -1},
    {QN_F_COUNT, "qcount", "ti", 1, R_COUNT, 1, 0, -1},
    {QN_F_PERIOD, "qperiod", "ti", 1, R_NUMBER, 1, 0, -1},
    {QN_F_AMPEST, "qampest", "tii", 1, R_MEAN, 1, 0, -1},
    {QN_F_COLLISION, "qcollision", "ti", 1, R_XY, 1, 0, -1},
    {QN_F_SIMON, "qsimon", "ti", 1, R_NUMBER, 1, 0, -1},
    {QN_F_BV, "qbv", "ti", 1, R_NUMBER, 1, 0, -1},
};

static void scalar_run(duckdb_function_info info, duckdb_data_chunk input, duckdb_vector output)
{
    const scalar_spec *s = (const scalar_spec *)duckdb_scalar_function_get_extra_info(info);
    idx_t rows = duckdb_data_chunk_get_size(input), cols = duckdb_data_chunk_get_column_count(input);
    for (idx_t row = 0; row < rows; row++) {
        call c;
        qn_result r;
        char why[sizeof r.error + 64];
        int ok;
        call_begin(&c);
        lock();
        if (s->backend >= 0) a_default_backend(&c, s->backend);
        for (idx_t i = 0; i < cols; i++)
            a_from_chunk(&c, s->first + (int)i, s->args[i], duckdb_data_chunk_get_vector(input, i), row);
        ok = run(s->f, &c, &r, why, sizeof why) && put_result(s->ret, &r, output, row, why, sizeof why);
        unlock();
        call_end(&c);
        if (!ok) {
            duckdb_scalar_function_set_error(info, why);
            return;
        }
    }
}

static duckdb_logical_type type_of(char letter)
{
    if (letter == 'D') {
        duckdb_logical_type d = duckdb_create_logical_type(DUCKDB_TYPE_DOUBLE), list = duckdb_create_list_type(d);
        duckdb_destroy_logical_type(&d);
        return list;
    }
    return duckdb_create_logical_type(letter == 'i' ? DUCKDB_TYPE_BIGINT : letter == 'd' ? DUCKDB_TYPE_DOUBLE : DUCKDB_TYPE_VARCHAR);
}

static duckdb_logical_type struct_of(int n, const char **names, duckdb_logical_type *types)
{
    duckdb_logical_type s = duckdb_create_struct_type(types, names, (idx_t)n);
    for (int i = 0; i < n; i++) duckdb_destroy_logical_type(&types[i]);
    return s;
}

static duckdb_logical_type list_of(duckdb_type element)
{
    duckdb_logical_type e = duckdb_create_logical_type(element), list = duckdb_create_list_type(e);
    duckdb_destroy_logical_type(&e);
    return list;
}

static duckdb_logical_type return_type(int ret)
{
    switch (ret) {
    case R_NUMBER:
    case R_ENERGY: return duckdb_create_logical_type(DUCKDB_TYPE_DOUBLE);
    case R_VQE: {
        const char *names[] = {"energy", "parameters"};
        duckdb_logical_type types[] = {duckdb_create_logical_type(DUCKDB_TYPE_DOUBLE), list_of(DUCKDB_TYPE_DOUBLE)};
        return struct_of(2, names, types);
    }
    case R_BEST: {
        const char *names[] = {"bits", "cost", "share", "mean", "ones"};
        duckdb_logical_type types[] = {duckdb_create_logical_type(DUCKDB_TYPE_VARCHAR), duckdb_create_logical_type(DUCKDB_TYPE_DOUBLE),
                                       duckdb_create_logical_type(DUCKDB_TYPE_DOUBLE), duckdb_create_logical_type(DUCKDB_TYPE_DOUBLE),
                                       list_of(DUCKDB_TYPE_INTEGER)};
        return struct_of(5, names, types);
    }
    case R_MIN:
    case R_COUNT:
    case R_MEAN:
    case R_XY:
    case R_QEC: {
        const char *names[] = {ret == R_MIN || ret == R_XY ? "x" : ret == R_COUNT ? "count" : ret == R_MEAN ? "mean" : "rate",
                               ret == R_MIN ? "value" : ret == R_XY ? "y" : ret == R_COUNT || ret == R_MEAN ? "bound" : "standard_error"};
        duckdb_logical_type types[] = {duckdb_create_logical_type(DUCKDB_TYPE_DOUBLE), duckdb_create_logical_type(DUCKDB_TYPE_DOUBLE)};
        return struct_of(2, names, types);
    }
    default: return duckdb_create_logical_type(DUCKDB_TYPE_VARCHAR);
    }
}

/* a scalar function of n arguments (letters), for a set */
static duckdb_scalar_function scalar_new(const char *name, const char *letters, int n, duckdb_logical_type ret,
                                         duckdb_scalar_function_t fn, void *extra, int is_volatile)
{
    duckdb_scalar_function f = duckdb_create_scalar_function();
    duckdb_scalar_function_set_name(f, name);
    for (int i = 0; i < n; i++) {
        duckdb_logical_type t = type_of(letters[i]);
        duckdb_scalar_function_add_parameter(f, t);
        duckdb_destroy_logical_type(&t);
    }
    duckdb_scalar_function_set_return_type(f, ret);
    duckdb_scalar_function_set_special_handling(f);              /* NULL: the argument's default, not a NULL result */
    if (is_volatile) duckdb_scalar_function_set_volatile(f);
    if (extra) duckdb_scalar_function_set_extra_info(f, extra, NULL);
    duckdb_scalar_function_set_function(f, fn);
    return f;
}

/* a name with a function for each count of arguments from `required` to all of them */
static int scalar_register(duckdb_connection con, const char *name, const char *letters, int required, duckdb_logical_type ret,
                           duckdb_scalar_function_t fn, void *extra, int is_volatile)
{
    duckdb_scalar_function_set set = duckdb_create_scalar_function_set(name);
    int ok = 1;
    for (int n = required; ok && n <= (int)strlen(letters); n++) {
        duckdb_scalar_function f = scalar_new(name, letters, n, ret, fn, extra, is_volatile);
        ok = duckdb_add_scalar_function_to_set(set, f) == DuckDBSuccess;
        duckdb_destroy_scalar_function(&f);
    }
    ok = ok && duckdb_register_scalar_function_set(con, set) == DuckDBSuccess;
    duckdb_destroy_scalar_function_set(&set);
    duckdb_destroy_logical_type(&ret);
    return ok;
}

/* qnative_backend([backend]) -> text: the backend of a call that names none, from now on, for the whole process;
 * without an argument, or NULL: the one in use. qnative_config([path]) -> text: the config.json, the same way */
static void setting_run(duckdb_function_info info, duckdb_data_chunk input, duckdb_vector output)
{
    int config = duckdb_scalar_function_get_extra_info(info) != NULL;
    idx_t rows = duckdb_data_chunk_get_size(input), cols = duckdb_data_chunk_get_column_count(input);
    for (idx_t row = 0; row < rows; row++) {
        char value[1024], why[1200] = "";
        int given = 0;
        if (cols && !is_null(duckdb_data_chunk_get_vector(input, 0), row)) {
            duckdb_string_t *s = &((duckdb_string_t *)duckdb_vector_get_data(duckdb_data_chunk_get_vector(input, 0)))[row];
            size_t n = duckdb_string_t_length(*s);
            if (n >= (config ? sizeof value : sizeof g_backend)) {
                duckdb_scalar_function_set_error(info, config ? "qnative_config: too long a path" : "qnative_backend: not a backend");
                return;
            }
            memcpy(value, duckdb_string_t_data(s), n);
            value[n] = 0;
            given = 1;
        }
        lock();
        if (given && config) {
            FILE *file = value[0] ? fopen(value, "rb") : NULL;
            if (file) fclose(file);
            if (value[0] && !file) snprintf(why, sizeof why, "qnative_config: no file \"%s\" that can be read", value);
            else if (!qn_config(value)) snprintf(why, sizeof why, "qnative_config: %s", qn_config_error());
        } else if (given) {
            /* the core knows the backends: QNATIVE(backend) fails for a name that is none */
            call c;
            qn_result r;
            char reason[sizeof r.error + 64];
            for (char *p = value; *p; p++) if (*p >= 'A' && *p <= 'Z') *p += 'a' - 'A';
            call_begin(&c);
            if (value[0]) a_text(&c, 0, value, strlen(value));
            if (run(QN_F_NATIVE, &c, &r, reason, sizeof reason)) {
                qn_free(&r);
                snprintf(g_backend, sizeof g_backend, "%s", value);
            } else
                snprintf(why, sizeof why, "qnative_backend: %s", reason);
            call_end(&c);
        }
        snprintf(value, sizeof value, "%s", config ? qn_config_path() : g_backend[0] ? g_backend : "exact");
        unlock();
        if (why[0]) {
            duckdb_scalar_function_set_error(info, why);
            return;
        }
        duckdb_vector_assign_string_element(output, row, value);
    }
}

/* ---------------------------------------------------------------- the aggregates */
/* qaoa_agg(i, j, w): each row is a term of the cost; qmolecule_agg(atom, x, y, z): each row is an atom. The state
 * is the text the function of the same name takes, a statement for each row; a row with a NULL is left out. */
typedef struct { int f; const char *name; const char *args; int ret; int backend; } aggregate_spec;

static const aggregate_spec AGGREGATES[] = {
    {QN_F_QAOA, "qaoa_agg", "iid", R_BEST, 3},
    {QN_F_MOLECULE, "qmolecule_agg", "tddd", R_HAMILTONIAN, -1},
};

static idx_t agg_size(duckdb_function_info info) { (void)info; return sizeof(text_buf); }

static void agg_init(duckdb_function_info info, duckdb_aggregate_state state)
{
    (void)info;
    memset(state, 0, sizeof(text_buf));
}

static void agg_destroy(duckdb_aggregate_state *states, idx_t count)
{
    for (idx_t i = 0; i < count; i++) {
        text_buf *b = (text_buf *)states[i];
        free(b->s);
        memset(b, 0, sizeof *b);
    }
}

static void agg_update(duckdb_function_info info, duckdb_data_chunk input, duckdb_aggregate_state *states)
{
    const aggregate_spec *s = (const aggregate_spec *)duckdb_aggregate_function_get_extra_info(info);
    idx_t rows = duckdb_data_chunk_get_size(input);
    duckdb_vector v[4];
    int n = (int)strlen(s->args);
    for (int i = 0; i < n; i++) v[i] = duckdb_data_chunk_get_vector(input, (idx_t)i);
    for (idx_t row = 0; row < rows; row++) {
        text_buf *b = (text_buf *)states[row];
        int ok, null = 0;
        for (int i = 0; i < n; i++) null |= is_null(v[i], row);
        if (null) continue;
        if (s->f == QN_F_QAOA)
            ok = buf_add(b, "%lld %lld %.17g;", (long long)((int64_t *)duckdb_vector_get_data(v[0]))[row],
                         (long long)((int64_t *)duckdb_vector_get_data(v[1]))[row], ((double *)duckdb_vector_get_data(v[2]))[row]);
        else {
            duckdb_string_t *atom = &((duckdb_string_t *)duckdb_vector_get_data(v[0]))[row];
            ok = buf_add(b, "%.*s %.17g %.17g %.17g;", (int)(duckdb_string_t_length(*atom) > 8 ? 8 : duckdb_string_t_length(*atom)),
                         duckdb_string_t_data(atom), ((double *)duckdb_vector_get_data(v[1]))[row],
                         ((double *)duckdb_vector_get_data(v[2]))[row], ((double *)duckdb_vector_get_data(v[3]))[row]);
        }
        if (!ok) {
            duckdb_aggregate_function_set_error(info, "out of memory");
            return;
        }
    }
}

static void agg_combine(duckdb_function_info info, duckdb_aggregate_state *source, duckdb_aggregate_state *target, idx_t count)
{
    for (idx_t i = 0; i < count; i++) {
        text_buf *from = (text_buf *)source[i], *to = (text_buf *)target[i];
        if (!from->len) continue;
        if (!to->s) {                            /* the target takes the source's text */
            *to = *from;
            memset(from, 0, sizeof *from);
            continue;
        }
        if (to->len + from->len + 1 > to->cap) {
            char *s = realloc(to->s, to->len + from->len + 1);
            if (!s) {
                duckdb_aggregate_function_set_error(info, "out of memory");
                return;
            }
            to->s = s;
            to->cap = to->len + from->len + 1;
        }
        memcpy(to->s + to->len, from->s, from->len + 1);
        to->len += from->len;
    }
}

static void agg_finalize(duckdb_function_info info, duckdb_aggregate_state *source, duckdb_vector result, idx_t count, idx_t offset)
{
    const aggregate_spec *s = (const aggregate_spec *)duckdb_aggregate_function_get_extra_info(info);
    for (idx_t i = 0; i < count; i++) {
        text_buf *b = (text_buf *)source[i];
        call c;
        qn_result r;
        char why[sizeof r.error + 64];
        int ok;
        if (!b->len) {                           /* no rows: NULL, and a STRUCT's fields with it */
            set_null(result, offset + i);
            if (s->ret == R_BEST)
                for (idx_t k = 0; k < 5; k++) set_null(duckdb_struct_vector_get_child(result, k), offset + i);
            continue;
        }
        call_begin(&c);
        lock();
        a_text(&c, 0, b->s, b->len);
        if (s->backend >= 0) a_default_backend(&c, s->backend);
        ok = run(s->f, &c, &r, why, sizeof why) && put_result(s->ret, &r, result, offset + i, why, sizeof why);
        unlock();
        call_end(&c);
        if (!ok) {
            duckdb_aggregate_function_set_error(info, why);
            return;
        }
    }
}

static int aggregate_register(duckdb_connection con, const aggregate_spec *s)
{
    duckdb_aggregate_function f = duckdb_create_aggregate_function();
    duckdb_logical_type ret = return_type(s->ret);
    int ok;
    duckdb_aggregate_function_set_name(f, s->name);
    for (const char *l = s->args; *l; l++) {
        duckdb_logical_type t = type_of(*l);
        duckdb_aggregate_function_add_parameter(f, t);
        duckdb_destroy_logical_type(&t);
    }
    duckdb_aggregate_function_set_return_type(f, ret);
    duckdb_aggregate_function_set_functions(f, agg_size, agg_init, agg_update, agg_combine, agg_finalize);
    duckdb_aggregate_function_set_destructor(f, agg_destroy);
    duckdb_aggregate_function_set_special_handling(f);           /* rows with a NULL come too, and are left out here */
    duckdb_aggregate_function_set_extra_info(f, (void *)s, NULL);
    ok = duckdb_register_aggregate_function(con, f) == DuckDBSuccess;
    duckdb_destroy_aggregate_function(&f);
    duckdb_destroy_logical_type(&ret);
    return ok;
}

/* ---------------------------------------------------------------- the table functions */
/* A table function's rows are computed once, when the query starts, and given out in chunks. Its arguments are
 * read when the query is bound: the first of them in order, the rest by name. */
enum { T_RAND, T_COUNTS, T_EVOLVE, T_INFO, T_RESULT, T_LATTICE_INFO };

typedef struct {
    int which;
    call c;
    int asked;                                   /* qcounts: the outcomes asked for; qevolve: the times */
    char **outcome;                              /* qcounts: their texts (NULL where an element is NULL) */
} table_bind;

typedef struct { qn_result r; int has, at, rows, note; } table_rows;

static void bind_free(void *p)
{
    table_bind *b = (table_bind *)p;
    call_end(&b->c);
    free(b->outcome);
    free(b);
}

static void rows_free(void *p)
{
    table_rows *t = (table_rows *)p;
    if (t->has) qn_free(&t->r);
    free(t);
}

/* a value of a query (v is destroyed): text, an integer or a number as the core's argument i; NULL: left out */
static void a_from_value(call *c, int i, char type, duckdb_value v)
{
    if (v && !duckdb_is_null_value(v)) {
        if (type == 't' || type == 'b') {
            char *s = duckdb_get_varchar(v);
            if (s) a_text(c, i, s, strlen(s)); else c->oom = 1;
            duckdb_free(s);
        } else
            a_number(c, i, type == 'i' ? (double)duckdb_get_int64(v) : duckdb_get_double(v));
    } else if (type == 'b')
        a_default_backend(c, i);
    if (v) duckdb_destroy_value(&v);
}

/* a list of a query (v is destroyed) as the core's argument i: a row of numbers or of texts; a list of lists of
 * numbers: rows and columns. NULL or []: left out. 0, and why, when it is not such a list. texts: the texts. */
static int a_from_list(call *c, int i, duckdb_value v, const char *what, int numbers, char ***texts, int *count, char *why, size_t len)
{
    idx_t n, cols = 0, rows = 1;
    qn_cell *cells = NULL;
    int ok = 1, nested;
    if (!v) return 1;
    if (duckdb_is_null_value(v) || duckdb_get_type_id(duckdb_get_value_type(v)) != DUCKDB_TYPE_LIST) {
        ok = duckdb_is_null_value(v);
        if (!ok) snprintf(why, len, "%s: a list, such as [0, 1, 1, 0]", what);
        duckdb_destroy_value(&v);
        return ok;
    }
    n = duckdb_get_list_size(v);
    if (n == 0) { duckdb_destroy_value(&v); return 1; }
    {
        duckdb_value first = duckdb_get_list_child(v, 0);
        nested = numbers && !duckdb_is_null_value(first) && duckdb_get_type_id(duckdb_get_value_type(first)) == DUCKDB_TYPE_LIST;
        if (nested) { rows = n; cols = duckdb_get_list_size(first); } else cols = n;
        duckdb_destroy_value(&first);
    }
    if (cols == 0 || rows * cols > 1u << 24) {
        snprintf(why, len, "%s: a list of numbers, or a list of rows of the same length", what);
        duckdb_destroy_value(&v);
        return 0;
    }
    cells = call_alloc(c, sizeof *cells * (size_t)(rows * cols));
    if (texts) *texts = calloc((size_t)n, sizeof **texts);
    if (!cells || (texts && !*texts)) { c->oom = 1; duckdb_destroy_value(&v); return 1; }
    for (idx_t r = 0; ok && r < rows; r++) {
        duckdb_value row = nested ? duckdb_get_list_child(v, r) : NULL;
        if (nested && (duckdb_is_null_value(row) || duckdb_get_list_size(row) != cols)) {
            snprintf(why, len, "%s: a list of rows of the same length", what);
            ok = 0;
        }
        for (idx_t k = 0; ok && k < cols; k++) {
            duckdb_value e = duckdb_get_list_child(nested ? row : v, k);
            qn_cell *cell = &cells[r * cols + k];
            if (!duckdb_is_null_value(e)) {      /* NULL: QN_NONE */
                if (numbers) {
                    cell->kind = QN_NUM;
                    cell->num = duckdb_get_double(e);
                } else {
                    char *s = duckdb_get_varchar(e), *copy = s ? call_alloc(c, strlen(s) + 1) : NULL;
                    if (copy) {
                        strcpy(copy, s);
                        cell->kind = QN_TEXT;
                        cell->text = copy;
                        if (texts) (*texts)[k] = copy;
                    } else
                        c->oom = 1;
                    duckdb_free(s);
                }
            }
            duckdb_destroy_value(&e);
        }
        if (row) duckdb_destroy_value(&row);
    }
    if (ok) {
        c->a[i] = (qn_arg){cells, (int)rows, (int)cols, 1};
        if (count) *count = (int)n;
    }
    duckdb_destroy_value(&v);
    return ok;
}

static void column(duckdb_bind_info info, const char *name, duckdb_type type)
{
    duckdb_logical_type t = duckdb_create_logical_type(type);
    duckdb_bind_add_result_column(info, name, t);
    duckdb_destroy_logical_type(&t);
}

static void table_bind_fn(duckdb_bind_info info)
{
    int which = (int)(intptr_t)duckdb_bind_get_extra_info(info) - 1;
    table_bind *b = calloc(1, sizeof *b);
    char why[256] = "";
    int ok = 1;
    if (!b) { duckdb_bind_set_error(info, "out of memory"); return; }
    b->which = which;
    call_begin(&b->c);
    lock();                                      /* qnative_backend's default is read */
    switch (which) {
    case T_RAND:                                 /* qrand(n, [backend := ]) -> qrand */
        a_from_value(&b->c, 0, 'i', duckdb_bind_get_parameter(info, 0));
        a_from_value(&b->c, 2, 'b', duckdb_bind_get_named_parameter(info, "backend"));
        column(info, "qrand", DUCKDB_TYPE_DOUBLE);
        break;
    case T_COUNTS:                               /* qcounts(circuit, [shots, backend, outcomes, oracle := ]) -> outcome, count */
        a_from_value(&b->c, 0, 't', duckdb_bind_get_parameter(info, 0));
        a_from_value(&b->c, 1, 'i', duckdb_bind_get_named_parameter(info, "shots"));
        a_from_value(&b->c, 2, 'b', duckdb_bind_get_named_parameter(info, "backend"));
        ok = a_from_list(&b->c, 3, duckdb_bind_get_named_parameter(info, "outcomes"), "outcomes", 0, &b->outcome, &b->asked, why, sizeof why)
             && a_from_list(&b->c, 4, duckdb_bind_get_named_parameter(info, "oracle"), "oracle", 1, NULL, NULL, why, sizeof why);
        column(info, "outcome", DUCKDB_TYPE_VARCHAR);
        column(info, "count", DUCKDB_TYPE_BIGINT);
        break;
    case T_LATTICE_INFO: {                       /* qlattice_info(model, lattice, [parameters, options := ]) -> name, value */
        duckdb_value o = duckdb_bind_get_named_parameter(info, "options");
        char *options = o && !duckdb_is_null_value(o) ? duckdb_get_varchar(o) : NULL;
        char word[600];
        snprintf(word, sizeof word, "%.590s info", options ? options : "");
        duckdb_free(options);
        if (o) duckdb_destroy_value(&o);
        a_from_value(&b->c, 0, 't', duckdb_bind_get_parameter(info, 0));
        a_from_value(&b->c, 1, 't', duckdb_bind_get_parameter(info, 1));
        a_from_value(&b->c, 2, 't', duckdb_bind_get_named_parameter(info, "parameters"));
        a_text(&b->c, 3, word, strlen(word));
        column(info, "name", DUCKDB_TYPE_VARCHAR);
        column(info, "value", DUCKDB_TYPE_DOUBLE);
        break;
    }
    case T_RESULT:                               /* qresult(ticket, [outcomes := ]) -> outcome, count */
        a_from_value(&b->c, 0, 't', duckdb_bind_get_parameter(info, 0));
        ok = a_from_list(&b->c, 1, duckdb_bind_get_named_parameter(info, "outcomes"), "outcomes", 0, &b->outcome, &b->asked, why, sizeof why);
        column(info, "outcome", DUCKDB_TYPE_VARCHAR);
        column(info, "count", DUCKDB_TYPE_BIGINT);
        break;
    case T_EVOLVE:                               /* qevolve(hamiltonian, observable, times, [initial, accuracy, backend := ]) -> t, value */
        a_from_value(&b->c, 0, 't', duckdb_bind_get_parameter(info, 0));
        a_from_value(&b->c, 1, 't', duckdb_bind_get_parameter(info, 1));
        ok = a_from_list(&b->c, 2, duckdb_bind_get_parameter(info, 2), "times", 1, NULL, &b->asked, why, sizeof why);
        if (ok && b->c.a[2].rows != 1) { snprintf(why, sizeof why, "times: a list of numbers"); ok = 0; }
        a_from_value(&b->c, 3, 't', duckdb_bind_get_named_parameter(info, "initial"));
        a_from_value(&b->c, 4, 'd', duckdb_bind_get_named_parameter(info, "accuracy"));
        a_from_value(&b->c, 5, 'b', duckdb_bind_get_named_parameter(info, "backend"));
        column(info, "t", DUCKDB_TYPE_DOUBLE);
        column(info, "value", DUCKDB_TYPE_DOUBLE);
        break;
    case T_INFO: {                               /* qmolecule_info(geometry, [options, charge, ... := ]) -> name, value */
        static const char *const named[] = {"charge", "multiplicity", "electrons", "orbitals"};
        duckdb_value o = duckdb_bind_get_named_parameter(info, "options");
        char *options = o && !duckdb_is_null_value(o) ? duckdb_get_varchar(o) : NULL;
        char word[600];
        snprintf(word, sizeof word, "%.590s info", options ? options : "");
        duckdb_free(options);
        if (o) duckdb_destroy_value(&o);
        a_from_value(&b->c, 0, 't', duckdb_bind_get_parameter(info, 0));
        a_text(&b->c, 1, word, strlen(word));
        for (int i = 0; i < 4; i++) a_from_value(&b->c, 2 + i, 'i', duckdb_bind_get_named_parameter(info, named[i]));
        column(info, "name", DUCKDB_TYPE_VARCHAR);
        column(info, "value", DUCKDB_TYPE_DOUBLE);
        break;
    }
    }
    unlock();
    duckdb_bind_set_bind_data(info, b, bind_free);
    if (!ok) duckdb_bind_set_error(info, why);
}

/* the call, when the query starts */
static void table_init_fn(duckdb_init_info info)
{
    table_bind *b = (table_bind *)duckdb_init_get_bind_data(info);
    table_rows *t = calloc(1, sizeof *t);
    char why[sizeof t->r.error + 160];
    static const int F[] = {QN_F_RAND, QN_F_COUNTS, QN_F_EVOLVE, QN_F_MOLECULE, QN_F_RESULT, QN_F_LATTICE};
    int ok;
    if (!t) { duckdb_init_set_error(info, "out of memory"); return; }
    duckdb_init_set_init_data(info, t, rows_free);
    duckdb_init_set_max_threads(info, 1);
    lock();
    ok = run(F[b->which], &b->c, &t->r, why, sizeof why);
    unlock();
    if (!ok) { duckdb_init_set_error(info, why); return; }
    t->has = 1;
    switch (b->which) {
    case T_RAND: t->rows = t->r.rows * t->r.cols; break;
    case T_COUNTS:
    case T_RESULT:
        /* one text and no count: a job's ticket (qcounts with run "ticket"), or its state (qresult of a job that is
         * not done) */
        t->note = t->r.rows == 1 && t->r.cols == 1 && t->r.c[0].kind == QN_TEXT && t->r.c[0].text[0] &&
                  !(b->asked == 1 && b->outcome[0] && !b->outcome[0][0]);
        if (t->note) { t->rows = 1; break; }
        t->rows = b->asked ? b->asked : t->r.rows;
        for (int i = 0; i < b->asked; i++)       /* the outcomes asked for: each must be bits */
            if (t->r.c[i].kind == QN_ERROR) {
                snprintf(why, sizeof why, "%s: outcomes: \"%.60s\" is not an outcome of this circuit (bits such as 011, qubit 0 last)",
                         b->which == T_RESULT ? "QRESULT" : "QCOUNTS", b->outcome[i] ? b->outcome[i] : "");
                duckdb_init_set_error(info, why);
                return;
            }
        break;
    case T_EVOLVE: t->rows = b->asked < t->r.rows * t->r.cols ? b->asked : t->r.rows * t->r.cols; break;
    case T_INFO:
    case T_LATTICE_INFO: t->rows = t->r.rows; break;
    }
}

static void table_fn(duckdb_function_info info, duckdb_data_chunk output)
{
    table_bind *b = (table_bind *)duckdb_function_get_bind_data(info);
    table_rows *t = (table_rows *)duckdb_function_get_init_data(info);
    duckdb_vector v0 = duckdb_data_chunk_get_vector(output, 0), v1 = b->which == T_RAND ? NULL : duckdb_data_chunk_get_vector(output, 1);
    idx_t max = duckdb_vector_size(), n = 0;
    for (; t->at < t->rows && n < max; t->at++) {
        int i = t->at;
        switch (b->which) {
        case T_RAND: put_double(v0, n, t->r.c[i].num); break;
        case T_COUNTS:
        case T_RESULT:
            if (t->note) {
                duckdb_vector_assign_string_element(v0, n, t->r.c[0].text);
                set_null(v1, n);
            } else if (b->asked) {
                if (!b->outcome[i] || t->r.c[i].kind != QN_NUM) continue;      /* a NULL or an empty outcome: no row */
                duckdb_vector_assign_string_element(v0, n, b->outcome[i]);
                ((int64_t *)duckdb_vector_get_data(v1))[n] = (int64_t)t->r.c[i].num;
            } else {
                duckdb_vector_assign_string_element(v0, n, t->r.c[2 * i].text);
                ((int64_t *)duckdb_vector_get_data(v1))[n] = (int64_t)t->r.c[2 * i + 1].num;
            }
            break;
        case T_EVOLVE:
            put_double(v0, n, b->c.a[2].c[i].num);
            put_double(v1, n, t->r.c[i].num);
            break;
        case T_INFO:
        case T_LATTICE_INFO:
            duckdb_vector_assign_string_element(v0, n, t->r.c[2 * i].text);
            put_double(v1, n, t->r.c[2 * i + 1].num);
            break;
        }
        n++;
    }
    duckdb_data_chunk_set_size(output, n);
}

/* a table function: its arguments in order (letters; L: a list of numbers), then those by name ("name:letter,...";
 * S: a list of texts, A: any list) */
static int table_register(duckdb_connection con, const char *name, int which, const char *letters, const char *named)
{
    duckdb_table_function f = duckdb_create_table_function();
    int ok;
    duckdb_table_function_set_name(f, name);
    for (const char *l = letters; *l; l++) {
        duckdb_logical_type t = type_of(*l == 'L' ? 'D' : *l);
        duckdb_table_function_add_parameter(f, t);
        duckdb_destroy_logical_type(&t);
    }
    while (*named) {
        char key[32];
        const char *colon = strchr(named, ':');
        duckdb_logical_type t;
        snprintf(key, sizeof key, "%.*s", (int)(colon - named), named);
        t = colon[1] == 'S' ? list_of(DUCKDB_TYPE_VARCHAR) : colon[1] == 'A' ? duckdb_create_logical_type(DUCKDB_TYPE_ANY) : type_of(colon[1]);
        duckdb_table_function_add_named_parameter(f, key, t);
        duckdb_destroy_logical_type(&t);
        named = colon[2] ? colon + 3 : colon + 2;
    }
    duckdb_table_function_set_extra_info(f, (void *)(intptr_t)(which + 1), NULL);
    duckdb_table_function_set_bind(f, table_bind_fn);
    duckdb_table_function_set_init(f, table_init_fn);
    duckdb_table_function_set_function(f, table_fn);
    ok = duckdb_register_table_function(con, f) == DuckDBSuccess;
    duckdb_destroy_table_function(&f);
    return ok;
}

/* ---------------------------------------------------------------- the extension */
DUCKDB_EXTENSION_ENTRYPOINT(duckdb_connection con, duckdb_extension_info info, struct duckdb_extension_access *access)
{
    int ok = 1;
    lock();
    qn_init("DuckDB", NULL, NULL);
    unlock();
    for (size_t i = 0; ok && i < sizeof SCALARS / sizeof SCALARS[0]; i++) {
        const scalar_spec *s = &SCALARS[i];
        ok = scalar_register(con, s->name, s->args, s->required, return_type(s->ret), scalar_run, (void *)s, s->is_volatile);
    }
    ok = ok && scalar_register(con, "qnative_backend", "t", 0, duckdb_create_logical_type(DUCKDB_TYPE_VARCHAR), setting_run, NULL, 1);
    ok = ok && scalar_register(con, "qnative_config", "t", 0, duckdb_create_logical_type(DUCKDB_TYPE_VARCHAR), setting_run, (void *)"config", 1);
    for (size_t i = 0; ok && i < sizeof AGGREGATES / sizeof AGGREGATES[0]; i++) ok = aggregate_register(con, &AGGREGATES[i]);
    ok = ok && table_register(con, "qrand", T_RAND, "i", "backend:t");
    ok = ok && table_register(con, "qcounts", T_COUNTS, "t", "shots:i,backend:t,outcomes:S,oracle:A");
    ok = ok && table_register(con, "qresult", T_RESULT, "t", "outcomes:S");
    ok = ok && table_register(con, "qevolve", T_EVOLVE, "ttL", "initial:t,accuracy:d,backend:t");
    ok = ok && table_register(con, "qlattice_info", T_LATTICE_INFO, "tt", "parameters:t,options:t");
    ok = ok && table_register(con, "qmolecule_info", T_INFO, "t", "options:t,charge:i,multiplicity:i,electrons:i,orbitals:i");
    if (!ok) access->set_error(info, "QNative: a function could not be registered (is another extension named qnative loaded?)");
    return ok;
}
