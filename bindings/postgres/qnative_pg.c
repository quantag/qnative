/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for PostgreSQL: the extension "qnative", whose SQL functions run on libqarm, the QISA runtime, linked into
 * the extension's library. CREATE EXTENSION qnative; then, from any client:
 *
 *   SELECT qnative([backend]);                                              what is loaded, and what a backend is
 *   SELECT qrand([backend]);   SELECT * FROM qrand(n, [backend]);           random numbers in [0, 1)
 *   SELECT * FROM qcounts(circuit, [shots], [backend], [outcomes], [oracle]); a circuit measured: outcome, count
 *   SELECT qenergy(hamiltonian, ansatz, [parameters], [shots], [backend]);  <psi(theta)|H|psi(theta)>
 *   SELECT * FROM qvqe(hamiltonian, ansatz, [start], [backend], [iterations]);       energy, parameters
 *   SELECT * FROM qevolve(hamiltonian, observable, times, [initial], [accuracy], [backend]);     t, value
 *   SELECT * FROM qaoa(cost, [layers], [shots], [backend], [iterations]);    bits, cost, share, mean, ones
 *   SELECT (qaoa(i, j, w)).* FROM a_table;                                   the same, the cost from rows
 *   SELECT * FROM qec(code, distance, [rounds], [noise], [shots], [backend]);  rate, standard_error
 *   SELECT * FROM qanneal(cost, [reads], [backend]);                         as qaoa's, by annealing (dwave: D-Wave)
 *   SELECT * FROM qresult(ticket, [outcomes], [again]);                      the job of a ticket: as qcounts, or its state
 *   SELECT qlattice(model, lattice, [parameters], [options]);                a lattice model's Hamiltonian, as text
 *   SELECT qsearch(f, bits);                                                 Grover's search: an x with f(x) true ('x = 5')
 *   SELECT * FROM qmin(f, bits);  qcount(f, bits);  SELECT qperiod(f, bits); the least f(x); how many x; f's period
 *
 * This file is the PostgreSQL adapter of the QNative functions (qkernel/core/qnative_core.c has the functions
 * themselves, the same for every host, Excel among them): it turns SQL values into the core's, a result into a
 * value or rows, and a failed call into an SQL error with the core's message. A circuit, a Hamiltonian and an
 * ansatz are text ("h 0; cx 0 1", "ZZ 0.5; XI 0.2", "ry 0 p0; x 1; cx 0 1"); lists of numbers are float8[].
 *
 * Settings (postgresql.conf, ALTER SYSTEM, ALTER ROLE ... SET, or SET):
 *   qnative.backend   the backend of a call that names none: exact (the default), simulator, ibm, qdmi; anyone's
 *   qnative.backends  the backends this server allows: 'exact,simulator' by default, so nothing goes to a quantum
 *                     computer until a superuser adds ibm or qdmi
 *   qnative.config    the config.json with the devices and their API keys (a superuser's; a file on the server)
 *
 * The functions run inside the server process of the connection, as any C function does; a call waits for its
 * result, a job on a quantum computer included, and cannot be cancelled while libqarm works. With "run": "ticket" in
 * qnative.config (or the backend 'ibm ticket') qcounts on ibm does not wait: its one row is the job's ticket, a text to
 * keep in a table, and qresult(ticket) gives the result once the job is done, in any session. PostgreSQL 13 or
 * later, on Linux and on Windows (MSVC, with the PostgreSQL of the installer: its headers and postgres.lib).
 * README.md has the details; tests/test_postgres.py runs every function on a real server. */
#include "postgres.h"

#include "access/htup_details.h"
#include "access/tupdesc.h"
#include "catalog/pg_type.h"
#include "fmgr.h"
#include "funcapi.h"
#include "miscadmin.h"
#include "nodes/execnodes.h"
#include "utils/array.h"
#include "utils/builtins.h"
#include "lib/stringinfo.h"
#include "utils/guc.h"
#include "utils/memutils.h"
#include "utils/tuplestore.h"

#include "qnative_core.h"

PG_MODULE_MAGIC;

/* exported by name: the server finds them in the library (on Windows nothing is exported unless it says so) */
PGDLLEXPORT void _PG_init(void);
PGDLLEXPORT Datum qnative(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qrand(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qrand_n(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qcounts(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qenergy(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qvqe(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qevolve(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qaoa(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qaoa_row(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qanneal(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qresult(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qmolecule(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qmolecule_atom(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qmolecule_info(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum quccsd(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qlattice(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qlattice_info(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qec(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qsearch(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qmin(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qcount(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qperiod(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qampest(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qcollision(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qsimon(PG_FUNCTION_ARGS);
PGDLLEXPORT Datum qbv(PG_FUNCTION_ARGS);

/* ---------------------------------------------------------------- settings */
static char *guc_config, *guc_backend, *guc_backends;
static char applied[1024];                       /* the qnative.config the core has */

static int ascii_lower(int ch) { return ch >= 'A' && ch <= 'Z' ? ch + 'a' - 'A' : ch; }

/* the server's say: a backend in qnative.backends */
static int allowed(const char *backend, int remote, char *why, size_t len)
{
    const char *list = guc_backends ? guc_backends : "";
    size_t n = strlen(backend);
    const char *p = list;
    (void)remote;
    while (*p) {
        const char *b;
        size_t k = 0;
        while (*p == ' ' || *p == ',') p++;
        b = p;
        while (*p && *p != ' ' && *p != ',') p++;
        if ((size_t)(p - b) != n) continue;
        while (k < n && ascii_lower((unsigned char)b[k]) == backend[k]) k++;
        if (k == n) return 1;
    }
    snprintf(why, len, "the backend %s is not enabled on this server (qnative.backends = '%s'): a superuser adds it",
             backend, list);
    return 0;
}

void _PG_init(void)
{
    DefineCustomStringVariable("qnative.config", "The config.json of QNative: the devices and their API keys.",
                               "A file on the server. Empty: the one the server's environment names (QARM_CONFIG), or none.",
                               &guc_config, "", PGC_SUSET, 0, NULL, NULL, NULL);
    DefineCustomStringVariable("qnative.backends", "The backends QNative's functions may use on this server.",
                               "A list of exact, simulator, ibm, qdmi. ibm and qdmi are quantum computers.",
                               &guc_backends, "exact,simulator", PGC_SUSET, 0, NULL, NULL, NULL);
    DefineCustomStringVariable("qnative.backend", "The backend of a QNative call that names none.",
                               "exact, simulator, ibm or qdmi.", &guc_backend, "exact", PGC_USERSET, 0, NULL, NULL, NULL);
#if PG_VERSION_NUM >= 150000
    MarkGUCPrefixReserved("qnative");
#else
    EmitWarningsOnPlaceholders("qnative");
#endif
    qn_init("PostgreSQL", NULL, allowed);
}

/* qnative.config, when it has changed, to the core */
static void settle(void)
{
    const char *want = guc_config ? guc_config : "";
    if (strcmp(applied, want) == 0) return;
    if (strlen(want) >= sizeof applied || !qn_config(want))
        ereport(ERROR, (errcode(ERRCODE_INVALID_PARAMETER_VALUE),
                        errmsg("qnative.config: %s", strlen(want) >= sizeof applied ? "too long a path" : qn_config_error())));
    snprintf(applied, sizeof applied, "%s", want);
}

/* ---------------------------------------------------------------- SQL values as the core's */
typedef struct { qn_arg a[QN_MAX_ARGS]; const qn_arg *p[QN_MAX_ARGS]; } call;

static const qn_cell LEFT_OUT = {QN_NONE, 0, NULL};

static void a_none(call *c, int i)
{
    c->a[i] = (qn_arg){&LEFT_OUT, 1, 1, 0};
    c->p[i] = &c->a[i];
}

static void a_cstring(call *c, int i, const char *s)
{
    qn_cell *cell = palloc0(sizeof *cell);
    cell->kind = QN_TEXT;
    cell->text = s;
    c->a[i] = (qn_arg){cell, 1, 1, 0};
    c->p[i] = &c->a[i];
}

static void a_number(call *c, int i, double v)
{
    qn_cell *cell = palloc0(sizeof *cell);
    cell->kind = QN_NUM;
    cell->num = v;
    c->a[i] = (qn_arg){cell, 1, 1, 0};
    c->p[i] = &c->a[i];
}

static void a_text(call *c, int i, FunctionCallInfo fcinfo, int n)
{
    if (PG_ARGISNULL(n)) a_none(c, i);
    else a_cstring(c, i, text_to_cstring(PG_GETARG_TEXT_PP(n)));
}

static void a_int(call *c, int i, FunctionCallInfo fcinfo, int n)
{
    if (PG_ARGISNULL(n)) a_none(c, i);
    else a_number(c, i, PG_GETARG_INT32(n));
}

static void a_float(call *c, int i, FunctionCallInfo fcinfo, int n)
{
    if (PG_ARGISNULL(n)) a_none(c, i);
    else a_number(c, i, PG_GETARG_FLOAT8(n));
}

/* the backend: the argument, or qnative.backend */
static void a_backend(call *c, int i, FunctionCallInfo fcinfo, int n)
{
    if (!PG_ARGISNULL(n)) a_text(c, i, fcinfo, n);
    else if (guc_backend && guc_backend[0]) a_cstring(c, i, pstrdup(guc_backend));
    else a_none(c, i);
}

/* float8[] or text[]: a row for a list, rows and columns for an array of two dimensions; NULL or {}: left out.
 * *elements: the texts of a text[] (NULL where an element is NULL) */
static int a_array(call *c, int i, FunctionCallInfo fcinfo, int n, Oid type, const char *what, char ***elements)
{
    ArrayType *arr;
    Datum *d;
    bool *nulls;
    int count, nd, rows, cols;
    qn_cell *cells;
    if (elements) *elements = NULL;
    if (PG_ARGISNULL(n)) { a_none(c, i); return 0; }
    arr = PG_GETARG_ARRAYTYPE_P(n);
    nd = ARR_NDIM(arr);
    if (nd > 2)
        ereport(ERROR, (errcode(ERRCODE_ARRAY_SUBSCRIPT_ERROR), errmsg("%s: an array of one or two dimensions", what)));
    if (type == FLOAT8OID) deconstruct_array(arr, FLOAT8OID, sizeof(float8), FLOAT8PASSBYVAL, 'd', &d, &nulls, &count);
    else deconstruct_array(arr, TEXTOID, -1, false, 'i', &d, &nulls, &count);
    if (count == 0) { a_none(c, i); return 0; }
    rows = nd == 2 ? ARR_DIMS(arr)[0] : 1;
    cols = nd == 2 ? ARR_DIMS(arr)[1] : count;
    cells = palloc0(sizeof *cells * (size_t)count);
    if (elements) *elements = palloc0(sizeof **elements * (size_t)count);
    for (int k = 0; k < count; k++) {
        if (nulls[k]) continue;                  /* QN_NONE */
        if (type == FLOAT8OID) { cells[k].kind = QN_NUM; cells[k].num = DatumGetFloat8(d[k]); }
        else {
            cells[k].kind = QN_TEXT;
            cells[k].text = TextDatumGetCString(d[k]);
            if (elements) (*elements)[k] = (char *)cells[k].text;
        }
    }
    c->a[i] = (qn_arg){cells, rows, cols, 1};
    c->p[i] = &c->a[i];
    return count;
}

/* the call: the result, or an SQL error with the core's reason */
static void run(int f, call *c, qn_result *r)
{
    settle();
    if (!qn_call(f, c->p, r)) {
        char why[sizeof r->error];
        snprintf(why, sizeof why, "%s", r->error);
        qn_free(r);
        if (!why[0]) ereport(ERROR, (errcode(ERRCODE_OUT_OF_MEMORY), errmsg("out of memory")));
        ereport(ERROR, (errcode(ERRCODE_INVALID_PARAMETER_VALUE), errmsg("%s", why)));
    }
}

/* ---------------------------------------------------------------- rows */
/* the rows of a set-returning function, kept as a whole (a call computes all of them at once). scalar: the type of
 * a function that returns a set of one value (its column: name); InvalidOid: the function's declared columns */
static Tuplestorestate *rows_begin(FunctionCallInfo fcinfo, Oid scalar, const char *name, TupleDesc *desc)
{
    ReturnSetInfo *rs = (ReturnSetInfo *)fcinfo->resultinfo;
    MemoryContext old;
    Tuplestorestate *ts;
    if (rs == NULL || !IsA(rs, ReturnSetInfo) || !(rs->allowedModes & SFRM_Materialize))
        ereport(ERROR, (errcode(ERRCODE_FEATURE_NOT_SUPPORTED),
                        errmsg("this function returns rows: call it where rows are accepted (SELECT * FROM ...)")));
    old = MemoryContextSwitchTo(rs->econtext->ecxt_per_query_memory);
    if (scalar != InvalidOid) {
        *desc = CreateTemplateTupleDesc(1);
        TupleDescInitEntry(*desc, 1, name, scalar, -1, 0);
    } else {
        if (get_call_result_type(fcinfo, NULL, desc) != TYPEFUNC_COMPOSITE) elog(ERROR, "qnative: a function that returns rows");
        *desc = CreateTupleDescCopy(*desc);
    }
    ts = tuplestore_begin_heap(true, false, work_mem);
    rs->returnMode = SFRM_Materialize;
    rs->setResult = ts;
    rs->setDesc = *desc;
    MemoryContextSwitchTo(old);
    return ts;
}

/* ---------------------------------------------------------------- the functions */
PG_FUNCTION_INFO_V1(qnative);
PG_FUNCTION_INFO_V1(qrand);
PG_FUNCTION_INFO_V1(qrand_n);
PG_FUNCTION_INFO_V1(qcounts);
PG_FUNCTION_INFO_V1(qenergy);
PG_FUNCTION_INFO_V1(qvqe);
PG_FUNCTION_INFO_V1(qevolve);
PG_FUNCTION_INFO_V1(qaoa);
PG_FUNCTION_INFO_V1(qaoa_row);
PG_FUNCTION_INFO_V1(qanneal);
PG_FUNCTION_INFO_V1(qresult);
PG_FUNCTION_INFO_V1(qmolecule);
PG_FUNCTION_INFO_V1(qmolecule_info);
PG_FUNCTION_INFO_V1(qmolecule_atom);
PG_FUNCTION_INFO_V1(quccsd);
PG_FUNCTION_INFO_V1(qlattice);
PG_FUNCTION_INFO_V1(qlattice_info);
PG_FUNCTION_INFO_V1(qec);
PG_FUNCTION_INFO_V1(qsearch);
PG_FUNCTION_INFO_V1(qmin);
PG_FUNCTION_INFO_V1(qcount);
PG_FUNCTION_INFO_V1(qperiod);
PG_FUNCTION_INFO_V1(qampest);
PG_FUNCTION_INFO_V1(qcollision);
PG_FUNCTION_INFO_V1(qsimon);
PG_FUNCTION_INFO_V1(qbv);

/* qnative([backend]) -> text */
Datum qnative(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    text *t;
    a_backend(&c, 0, fcinfo, 0);
    run(QN_F_NATIVE, &c, &r);
    t = cstring_to_text(r.c[0].text);
    qn_free(&r);
    PG_RETURN_TEXT_P(t);
}

/* qrand([backend]) -> float8: one number */
Datum qrand(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    double v;
    a_none(&c, 0);
    a_none(&c, 1);
    a_backend(&c, 2, fcinfo, 0);
    run(QN_F_RAND, &c, &r);
    v = r.c[0].num;
    qn_free(&r);
    PG_RETURN_FLOAT8(v);
}

/* qrand(n, [backend]) -> setof float8: n numbers from one call of the backend */
Datum qrand_n(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    Tuplestorestate *ts = rows_begin(fcinfo, FLOAT8OID, "qrand", &desc);
    a_int(&c, 0, fcinfo, 0);
    a_none(&c, 1);
    a_backend(&c, 2, fcinfo, 1);
    run(QN_F_RAND, &c, &r);
    for (int i = 0; i < r.rows * r.cols; i++) {
        Datum v = Float8GetDatum(r.c[i].num);
        bool isnull = false;
        tuplestore_putvalues(ts, desc, &v, &isnull);
    }
    qn_free(&r);
    return (Datum)0;
}

/* the rows of qcounts and qresult from the core's result, which is freed: outcome and count; the outcomes asked for
 * (n of them), each with its count; or one row with a text and no count: a job's ticket (qcounts with run "ticket")
 * or its state (qresult of a job that is not done) */
static void counts_rows(Tuplestorestate *ts, TupleDesc desc, qn_result *r, int n, char **asked, const char *fn)
{
    int note = r->rows == 1 && r->cols == 1 && r->c[0].kind == QN_TEXT && r->c[0].text[0] && !(n == 1 && asked[0] && !asked[0][0]);
    if (note) {
        Datum v[2] = {CStringGetTextDatum(r->c[0].text), (Datum)0};
        bool nulls[2] = {false, true};
        tuplestore_putvalues(ts, desc, v, nulls);
        qn_free(r);
        return;
    }
    if (n)                                       /* the outcomes asked for: each must be bits */
        for (int i = 0; i < n; i++)
            if (r->c[i].kind == QN_ERROR) {
                char bad[80];
                snprintf(bad, sizeof bad, "%s", asked[i] ? asked[i] : "");
                qn_free(r);
                ereport(ERROR, (errcode(ERRCODE_INVALID_PARAMETER_VALUE),
                                errmsg("%s: outcomes: \"%s\" is not an outcome of this circuit (bits such as 011, qubit 0 last)", fn, bad)));
            }
    for (int i = 0; i < (n ? n : r->rows); i++) {
        Datum v[2];
        bool nulls[2] = {false, false};
        if (n) {
            if (!asked[i] || r->c[i].kind != QN_NUM) continue;     /* a NULL or an empty outcome: no row */
            v[0] = CStringGetTextDatum(asked[i]);
            v[1] = Int64GetDatum((int64)r->c[i].num);
        } else {
            v[0] = CStringGetTextDatum(r->c[2 * i].text);
            v[1] = Int64GetDatum((int64)r->c[2 * i + 1].num);
        }
        tuplestore_putvalues(ts, desc, v, nulls);
    }
    qn_free(r);
}

/* qcounts(circuit, [shots], [backend], [outcomes], [oracle]) -> table(outcome text, count bigint); oracle from 1.2 */
Datum qcounts(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    Tuplestorestate *ts = rows_begin(fcinfo, InvalidOid, NULL, &desc);
    char **asked;
    int n;
    a_text(&c, 0, fcinfo, 0);
    a_int(&c, 1, fcinfo, 1);
    a_backend(&c, 2, fcinfo, 2);
    n = a_array(&c, 3, fcinfo, 3, TEXTOID, "outcomes", &asked);
    if (PG_NARGS() > 4) a_array(&c, 4, fcinfo, 4, FLOAT8OID, "oracle", NULL);
    else a_none(&c, 4);                          /* a database still on 1.1: its qcounts has four arguments */
    run(QN_F_COUNTS, &c, &r);
    counts_rows(ts, desc, &r, n, asked, "QCOUNTS");
    return (Datum)0;
}

/* qresult(ticket, [outcomes], [again]) -> table(outcome text, count bigint): the result of the job of a ticket, as qcounts
 * gives it; while the job is not done, one row: queued or running, and no count (1.5) */
Datum qresult(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    Tuplestorestate *ts = rows_begin(fcinfo, InvalidOid, NULL, &desc);
    char **asked;
    int n;
    a_text(&c, 0, fcinfo, 0);
    n = a_array(&c, 1, fcinfo, 1, TEXTOID, "outcomes", &asked);
    a_none(&c, 2);
    run(QN_F_RESULT, &c, &r);
    counts_rows(ts, desc, &r, n, asked, "QRESULT");
    return (Datum)0;
}

/* qenergy(hamiltonian, ansatz, [parameters], [shots], [backend]) -> float8: one energy */
Datum qenergy(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    double e;
    int k;
    a_text(&c, 0, fcinfo, 0);
    a_text(&c, 1, fcinfo, 1);
    a_array(&c, 2, fcinfo, 2, FLOAT8OID, "parameters", NULL);
    a_int(&c, 3, fcinfo, 3);
    a_backend(&c, 4, fcinfo, 4);
    run(QN_F_ENERGY, &c, &r);
    k = r.rows * r.cols;
    e = r.c[0].num;
    qn_free(&r);
    if (k != 1)
        ereport(ERROR, (errcode(ERRCODE_INVALID_PARAMETER_VALUE),
                        errmsg("QENERGY: parameters for %d energies; in SQL a call gives one energy (one set of parameters): call it for each row", k)));
    PG_RETURN_FLOAT8(e);
}

/* qvqe(hamiltonian, ansatz, [start], [backend], [iterations]) -> (energy float8, parameters float8[]) */
Datum qvqe(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    Datum v[2], *theta;
    bool nulls[2] = {false, false};
    int p;
    if (get_call_result_type(fcinfo, NULL, &desc) != TYPEFUNC_COMPOSITE) elog(ERROR, "qvqe: energy and parameters");
    desc = BlessTupleDesc(desc);
    a_text(&c, 0, fcinfo, 0);
    a_text(&c, 1, fcinfo, 1);
    a_array(&c, 2, fcinfo, 2, FLOAT8OID, "start", NULL);
    a_backend(&c, 3, fcinfo, 3);
    a_int(&c, 4, fcinfo, 4);
    run(QN_F_VQE, &c, &r);
    p = r.cols - 1;
    theta = palloc(sizeof *theta * (size_t)(p > 0 ? p : 1));
    for (int i = 0; i < p; i++) theta[i] = Float8GetDatum(r.c[1 + i].num);
    v[0] = Float8GetDatum(r.c[0].num);
    qn_free(&r);
    v[1] = PointerGetDatum(construct_array(theta, p, FLOAT8OID, sizeof(float8), FLOAT8PASSBYVAL, 'd'));
    PG_RETURN_DATUM(HeapTupleGetDatum(heap_form_tuple(desc, v, nulls)));
}

/* qevolve(hamiltonian, observable, times, [initial], [accuracy], [backend]) -> table(t float8, value float8) */
Datum qevolve(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    Tuplestorestate *ts = rows_begin(fcinfo, InvalidOid, NULL, &desc);
    int n;
    a_text(&c, 0, fcinfo, 0);
    a_text(&c, 1, fcinfo, 1);
    n = a_array(&c, 2, fcinfo, 2, FLOAT8OID, "times", NULL);
    a_text(&c, 3, fcinfo, 3);
    a_float(&c, 4, fcinfo, 4);
    a_backend(&c, 5, fcinfo, 5);
    run(QN_F_EVOLVE, &c, &r);
    for (int i = 0; i < n && i < r.rows * r.cols; i++) {
        Datum v[2];
        bool nulls[2] = {false, false};
        v[0] = Float8GetDatum(c.a[2].c[i].num);
        v[1] = Float8GetDatum(r.c[i].num);
        tuplestore_putvalues(ts, desc, v, nulls);
    }
    qn_free(&r);
    return (Datum)0;
}

static Datum best_row(TupleDesc desc, qn_result *r);

/* qaoa(cost, [layers], [shots], [backend], [iterations]) -> (bits text, cost float8, share float8, mean float8,
 * ones int[]): the best x found, as bits (x0 last) and as the list of the variables that are 1. Also the final
 * function of the aggregate qaoa(i, j, w), with the cost alone. */
Datum qaoa(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    int more = PG_NARGS() > 1;
    if (get_call_result_type(fcinfo, NULL, &desc) != TYPEFUNC_COMPOSITE) elog(ERROR, "qaoa: bits, cost, share, mean, ones");
    desc = BlessTupleDesc(desc);
    a_text(&c, 0, fcinfo, 0);
    if (more) a_int(&c, 1, fcinfo, 1); else a_none(&c, 1);
    if (more) a_int(&c, 2, fcinfo, 2); else a_none(&c, 2);
    if (more) a_backend(&c, 3, fcinfo, 3);
    else if (guc_backend && guc_backend[0]) a_cstring(&c, 3, pstrdup(guc_backend));
    else a_none(&c, 3);
    if (more) a_int(&c, 4, fcinfo, 4); else a_none(&c, 4);
    run(QN_F_QAOA, &c, &r);
    PG_RETURN_DATUM(best_row(desc, &r));
}

/* qanneal(cost, [reads], [backend]) -> qaoa_result: the same cost, by annealing (dwave: a D-Wave annealer, when
 * qnative.backends has it; otherwise simulated annealing on the server) */
Datum qanneal(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    if (get_call_result_type(fcinfo, NULL, &desc) != TYPEFUNC_COMPOSITE) elog(ERROR, "qanneal: bits, cost, share, mean, ones");
    desc = BlessTupleDesc(desc);
    a_text(&c, 0, fcinfo, 0);
    a_int(&c, 1, fcinfo, 1);
    a_backend(&c, 2, fcinfo, 2);
    run(QN_F_ANNEAL, &c, &r);
    PG_RETURN_DATUM(best_row(desc, &r));
}

/* QAOA's and QANNEAL's row: the best x as bits and as the variables that are 1, its cost, its share, the mean */
static Datum best_row(TupleDesc desc, qn_result *rp)
{
    qn_result r = *rp;                           /* read, then freed: the caller's r is done with */
    Datum v[5], *ones;
    bool nulls[5] = {false, false, false, false, false};
    char *bits;
    int n, k = 0;
    bits = pstrdup(r.c[0].text);
    v[1] = Float8GetDatum(r.c[1].num);
    v[2] = Float8GetDatum(r.c[2].num);
    v[3] = Float8GetDatum(r.c[3].num);
    qn_free(&r);
    n = (int)strlen(bits);
    ones = palloc(sizeof *ones * (size_t)(n > 0 ? n : 1));
    for (int i = 0; i < n; i++)
        if (bits[n - 1 - i] == '1') ones[k++] = Int32GetDatum(i);
    v[0] = CStringGetTextDatum(bits);
    v[4] = PointerGetDatum(construct_array(ones, k, INT4OID, sizeof(int32), true, 'i'));
    return HeapTupleGetDatum(heap_form_tuple(desc, v, nulls));
}

/* the aggregate's step: a row (i, j, w) added to the cost's text; a row with a NULL is left out */
Datum qaoa_row(PG_FUNCTION_ARGS)
{
    StringInfoData s;
    if (PG_ARGISNULL(1) || PG_ARGISNULL(2) || PG_ARGISNULL(3)) {
        if (PG_ARGISNULL(0)) PG_RETURN_NULL();
        PG_RETURN_DATUM(PG_GETARG_DATUM(0));
    }
    initStringInfo(&s);
    if (!PG_ARGISNULL(0)) appendStringInfoString(&s, text_to_cstring(PG_GETARG_TEXT_PP(0)));
    appendStringInfo(&s, "%d %d %.17g;", PG_GETARG_INT32(1), PG_GETARG_INT32(2), PG_GETARG_FLOAT8(3));
    PG_RETURN_TEXT_P(cstring_to_text_with_len(s.data, s.len));
}

/* the arguments of QMOLECULE: geometry, and with more than one argument the options (with a word more: "info"),
 * charge, multiplicity, electrons, orbitals */
static void molecule_args(call *c, FunctionCallInfo fcinfo, const char *word)
{
    int more = PG_NARGS() > 1;
    a_text(c, 0, fcinfo, 0);
    if (more && !PG_ARGISNULL(1)) {
        char *o = text_to_cstring(PG_GETARG_TEXT_PP(1));
        a_cstring(c, 1, word ? psprintf("%s %s", o, word) : o);
    } else if (word)
        a_cstring(c, 1, word);
    else
        a_none(c, 1);
    for (int i = 2; i < 6; i++)
        if (more) a_int(c, i, fcinfo, i); else a_none(c, i);
}

/* qmolecule(geometry, [options], [charge], [multiplicity], [electrons], [orbitals]) -> text: the molecule's
 * Hamiltonian as qenergy, qvqe and qevolve take it ("IIII -0.09; IIIZ 0.17; ..."). Also the final function of the
 * aggregate qmolecule(atom, x, y, z), with the geometry alone. */
Datum qmolecule(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    StringInfoData s;
    molecule_args(&c, fcinfo, NULL);
    run(QN_F_MOLECULE, &c, &r);
    initStringInfo(&s);
    for (int i = 0; i < r.rows; i++) appendStringInfo(&s, "%s%s %.17g", i ? "; " : "", r.c[2 * i].text, r.c[2 * i + 1].num);
    qn_free(&r);
    PG_RETURN_TEXT_P(cstring_to_text_with_len(s.data, s.len));
}

/* qmolecule_info(geometry, [options], ...) -> table(name text, value float8): the calculation's facts */
Datum qmolecule_info(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    Tuplestorestate *ts = rows_begin(fcinfo, InvalidOid, NULL, &desc);
    molecule_args(&c, fcinfo, "info");
    run(QN_F_MOLECULE, &c, &r);
    for (int i = 0; i < r.rows; i++) {
        Datum v[2];
        bool nulls[2] = {false, false};
        v[0] = CStringGetTextDatum(r.c[2 * i].text);
        v[1] = Float8GetDatum(r.c[2 * i + 1].num);
        tuplestore_putvalues(ts, desc, v, nulls);
    }
    qn_free(&r);
    return (Datum)0;
}

/* the aggregate's step: an atom (element, x, y, z) added to the geometry's text; a row with a NULL is left out */
Datum qmolecule_atom(PG_FUNCTION_ARGS)
{
    StringInfoData s;
    if (PG_ARGISNULL(1) || PG_ARGISNULL(2) || PG_ARGISNULL(3) || PG_ARGISNULL(4)) {
        if (PG_ARGISNULL(0)) PG_RETURN_NULL();
        PG_RETURN_DATUM(PG_GETARG_DATUM(0));
    }
    initStringInfo(&s);
    if (!PG_ARGISNULL(0)) appendStringInfoString(&s, text_to_cstring(PG_GETARG_TEXT_PP(0)));
    appendStringInfo(&s, "%s %.17g %.17g %.17g;", text_to_cstring(PG_GETARG_TEXT_PP(1)), PG_GETARG_FLOAT8(2), PG_GETARG_FLOAT8(3),
                     PG_GETARG_FLOAT8(4));
    PG_RETURN_TEXT_P(cstring_to_text_with_len(s.data, s.len));
}

/* quccsd(electrons, orbitals, [mapping], [multiplicity], [excitations]) -> text: the UCCSD ansatz for qvqe */
Datum quccsd(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    StringInfoData s;
    a_int(&c, 0, fcinfo, 0);
    a_int(&c, 1, fcinfo, 1);
    a_text(&c, 2, fcinfo, 2);
    a_int(&c, 3, fcinfo, 3);
    a_text(&c, 4, fcinfo, 4);
    a_none(&c, 5);
    run(QN_F_UCCSD, &c, &r);
    initStringInfo(&s);
    for (int i = 0; i < r.rows; i++) appendStringInfo(&s, "%s%s", i ? "; " : "", r.c[i].text);
    qn_free(&r);
    PG_RETURN_TEXT_P(cstring_to_text_with_len(s.data, s.len));
}

/* qlattice(model, lattice, [parameters], [options]) -> text: a lattice model's Hamiltonian (or, by its options, an
 * observable) as qenergy, qvqe and qevolve take it ("IIZZ -1; IIIX -1; ..."), or its circuit for qvqe (the option
 * ansatz: "h 0; h 1; rot IIZZ p0 1; ..."). The lattice is text: '8', '4x3', or bonds '0 1; 1 2; 2 0' */
Datum qlattice(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    StringInfoData s;
    for (int i = 0; i < 4; i++) a_text(&c, i, fcinfo, i);
    a_none(&c, 4);
    a_none(&c, 5);
    run(QN_F_LATTICE, &c, &r);
    initStringInfo(&s);
    for (int i = 0; i < r.rows; i++) {
        if (r.cols == 2) appendStringInfo(&s, "%s%s %.17g", i ? "; " : "", r.c[2 * i].text, r.c[2 * i + 1].num);
        else appendStringInfo(&s, "%s%s", i ? "; " : "", r.c[i].text);
    }
    qn_free(&r);
    PG_RETURN_TEXT_P(cstring_to_text_with_len(s.data, s.len));
}

/* qlattice_info(model, lattice, [parameters], [options]) -> table(name text, value float8): the model's facts */
Datum qlattice_info(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    Tuplestorestate *ts = rows_begin(fcinfo, InvalidOid, NULL, &desc);
    char *options = psprintf("%s info", PG_ARGISNULL(3) ? "" : text_to_cstring(PG_GETARG_TEXT_PP(3)));
    for (int i = 0; i < 3; i++) a_text(&c, i, fcinfo, i);
    a_cstring(&c, 3, options);
    a_none(&c, 4);
    a_none(&c, 5);
    run(QN_F_LATTICE, &c, &r);
    for (int i = 0; i < r.rows; i++) {
        Datum v[2];
        bool nulls[2] = {false, false};
        v[0] = CStringGetTextDatum(r.c[2 * i].text);
        v[1] = Float8GetDatum(r.c[2 * i + 1].num);
        tuplestore_putvalues(ts, desc, v, nulls);
    }
    qn_free(&r);
    return (Datum)0;
}

/* qec(code, distance, [rounds], [noise], [shots], [backend]) -> (rate float8, standard_error float8) */
Datum qec(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    Datum v[2];
    bool nulls[2] = {false, false};
    if (get_call_result_type(fcinfo, NULL, &desc) != TYPEFUNC_COMPOSITE) elog(ERROR, "qec: rate, standard_error");
    desc = BlessTupleDesc(desc);
    a_text(&c, 0, fcinfo, 0);
    a_int(&c, 1, fcinfo, 1);
    a_int(&c, 2, fcinfo, 2);
    a_text(&c, 3, fcinfo, 3);
    a_int(&c, 4, fcinfo, 4);
    a_text(&c, 5, fcinfo, 5);                  /* simulator when left out, not qnative.backend */
    run(QN_F_QEC, &c, &r);
    v[0] = Float8GetDatum(r.c[0].num);
    v[1] = Float8GetDatum(r.c[1].num);
    qn_free(&r);
    PG_RETURN_DATUM(HeapTupleGetDatum(heap_form_tuple(desc, v, nulls)));
}

/* qsearch(f, bits), qperiod, qsimon, qbv -> bigint; qmin(f, bits) -> (x bigint, value float8); qcount(f, bits) ->
 * (count bigint, bound float8); qcollision(f, bits) -> (x bigint, y bigint): the oracle instructions on a formula in x */
static void oracle_call(int f, FunctionCallInfo fcinfo, qn_result *r)
{
    call c;
    a_text(&c, 0, fcinfo, 0);
    a_int(&c, 1, fcinfo, 1);
    for (int i = 2; i < QN_MAX_ARGS; i++) a_none(&c, i);
    run(f, &c, r);
}

Datum qsearch(PG_FUNCTION_ARGS)
{
    qn_result r;
    int64 x;
    oracle_call(QN_F_SEARCH, fcinfo, &r);
    x = (int64)r.c[0].num;
    qn_free(&r);
    PG_RETURN_INT64(x);
}

Datum qperiod(PG_FUNCTION_ARGS)
{
    qn_result r;
    int64 x;
    oracle_call(QN_F_PERIOD, fcinfo, &r);
    x = (int64)r.c[0].num;
    qn_free(&r);
    PG_RETURN_INT64(x);
}

Datum qsimon(PG_FUNCTION_ARGS)
{
    qn_result r;
    int64 x;
    oracle_call(QN_F_SIMON, fcinfo, &r);
    x = (int64)r.c[0].num;
    qn_free(&r);
    PG_RETURN_INT64(x);
}

Datum qbv(PG_FUNCTION_ARGS)
{
    qn_result r;
    int64 x;
    oracle_call(QN_F_BV, fcinfo, &r);
    x = (int64)r.c[0].num;
    qn_free(&r);
    PG_RETURN_INT64(x);
}

/* qampest(g, bits, [k]) -> (mean float8, bound float8) */
Datum qampest(PG_FUNCTION_ARGS)
{
    call c;
    qn_result r;
    TupleDesc desc;
    Datum v[2];
    bool nulls[2] = {false, false};
    if (get_call_result_type(fcinfo, NULL, &desc) != TYPEFUNC_COMPOSITE) elog(ERROR, "qampest: mean, bound");
    desc = BlessTupleDesc(desc);
    a_text(&c, 0, fcinfo, 0);
    a_int(&c, 1, fcinfo, 1);
    a_int(&c, 2, fcinfo, 2);
    for (int i = 3; i < QN_MAX_ARGS; i++) a_none(&c, i);
    run(QN_F_AMPEST, &c, &r);
    v[0] = Float8GetDatum(r.c[0].num);
    v[1] = Float8GetDatum(r.c[1].num);
    qn_free(&r);
    PG_RETURN_DATUM(HeapTupleGetDatum(heap_form_tuple(desc, v, nulls)));
}

static Datum oracle_pair(int f, FunctionCallInfo fcinfo)
{
    qn_result r;
    TupleDesc desc;
    Datum v[2];
    bool nulls[2] = {false, false};
    if (get_call_result_type(fcinfo, NULL, &desc) != TYPEFUNC_COMPOSITE) elog(ERROR, "qmin, qcount: a pair");
    desc = BlessTupleDesc(desc);
    oracle_call(f, fcinfo, &r);
    v[0] = Int64GetDatum((int64)r.c[0].num);
    v[1] = f == QN_F_COLLISION ? Int64GetDatum((int64)r.c[1].num) : Float8GetDatum(r.c[1].num);
    qn_free(&r);
    PG_RETURN_DATUM(HeapTupleGetDatum(heap_form_tuple(desc, v, nulls)));
}

Datum qmin(PG_FUNCTION_ARGS) { return oracle_pair(QN_F_MIN, fcinfo); }
Datum qcollision(PG_FUNCTION_ARGS) { return oracle_pair(QN_F_COLLISION, fcinfo); }
Datum qcount(PG_FUNCTION_ARGS) { return oracle_pair(QN_F_COUNT, fcinfo); }
