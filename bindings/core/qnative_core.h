/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * The QNative functions, for any host: QNATIVE, QRAND, QCOUNTS, QENERGY, QVQE, QEVOLVE, QAOA on libqarm, the QISA
 * runtime.
 * A host (Excel: bindings/excel, PostgreSQL: bindings/postgres) is an adapter: it turns its own values into qn_arg,
 * calls qn_call, and turns the qn_result into what it returns. The names, the arguments and their order, the
 * defaults, the limits and the messages are the same in every host, because they are here.
 *
 *   QNATIVE([backend])                                             what is loaded, and what a backend is
 *   QRAND([rows], [columns], [backend])                            random numbers in [0, 1)
 *   QCOUNTS(circuit, [shots], [backend], [outcomes], [oracle])     a circuit measured: outcome, count
 *   QENERGY(hamiltonian, ansatz, parameters, [shots], [backend])   <psi(theta)|H|psi(theta)>
 *   QVQE(hamiltonian, ansatz, [start], [backend], [iterations])    the lowest energy and its parameters
 *   QEVOLVE(hamiltonian, observable, times, [initial], [accuracy], [backend])      <O(t)> under H
 *   QAOA(cost, [layers], [shots], [backend], [iterations])         the bits x with a small cost (a QUBO)
 *   QANNEAL(cost, [reads], [backend])                              the same cost, by annealing (D-Wave: "dwave")
 *   QRESULT(ticket, [outcomes], [again])                           the result of a job sent with run "ticket"
 *   QLATTICE(model, lattice, [parameters], [options])              a lattice model's Hamiltonian (Ising, Heisenberg, XY, Hubbard)
 *   QSEARCH(f, [bits])                                             Grover's search: an x with f(x) true
 *   QMIN(f, [bits])                                                the x with the least f(x), and f(x)
 *   QCOUNT(f, [bits])                                              about how many x have f(x) true, and the error bound
 *   QPERIOD(f, [bits])                                             the period of f (the quantum part of Shor's algorithm)
 *   QAMPEST(g, [bits], [k])                                        the mean of g(x) by amplitude estimation, and the bound
 *   QCOLLISION(f, [bits])                                          two x with the same f(x)
 *   QSIMON(f, [bits])                                              the hidden shift s with f(x) = f(x xor s)
 *   QBV(f, [bits])                                                 the hidden string s with f(x) = s.x mod 2
 * f is a formula in x ("x = 5", "7^x mod 15") over x = 0 .. 2^bits - 1, or the values f(0), f(1), ... in a range.
 *
 * A circuit, a Hamiltonian and an ansatz are statements: text ("h 0; cx 0 1; ry 1 pi/2"), or a grid with one
 * statement in each row (gate, qubits, angle; Pauli string, coefficient). The last character of a Pauli string, and
 * of an outcome, is qubit 0. The backend is an argument, "exact" when it is left out: nothing goes to a quantum
 * computer unless a call says "ibm" or "qdmi".
 * config.json's "run" says what a call does while its job is on a quantum computer: "wait" (the default: the call
 * returns with the result) or "ticket": QCOUNTS on ibm returns at once with the job's ticket, a text, and
 * QRESULT(ticket) gives the result when the job is done, also in another process or on another day ("queued" or
 * "running" until then). A call may say it itself: backend "ibm ticket" or "ibm wait". The other functions wait.
 * A circuit may have oracle and phase lines (ISA 1.5, table oracles): "oracle 0-7 8-11" adds f(x) to qubits 8-11, x on
 * qubits 0-7 (0 its lowest bit); "phase 0-4" flips the sign where f(x) = 1. f is QCOUNTS' oracle argument: f(0), f(1),
 * ... in a column, or a row; a line may name another column ("oracle 0-7 8-11 2"). Exact and simulator run them.
 * "h 0-7" is h on each of qubits 0 to 7; "qft 0-7" and "iqft 0-7" are the quantum Fourier transform and its inverse. */
#ifndef QNATIVE_CORE_H
#define QNATIVE_CORE_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define QN_VERSION "1.6"
/* QN_RELEASE: the QNative release the host was built for ("1.8.0"), set by the packaging scripts with
 * -DQN_RELEASE=\"1.8.0\"; empty in a build from source. QNATIVE() names it. */
#ifndef QN_RELEASE
#define QN_RELEASE ""
#endif
#define QN_MAX_ARGS 6

/* QN_BUILD_DLL: the functions below are exported from a shared library that has the core in it (libqarm built with
 * -DQARM_QNATIVE=ON: the Android library). Otherwise the core is linked into its host, and nothing is exported */
#ifndef QN_API
#if defined(_WIN32) && defined(QN_BUILD_DLL)
#define QN_API __declspec(dllexport)
#elif defined(QN_BUILD_DLL) && (defined(__GNUC__) || defined(__clang__))
#define QN_API __attribute__((visibility("default")))
#else
#define QN_API
#endif
#endif

/* a value. Text is ASCII (other bytes are read as '?'); an argument's text is the host's, a result's is freed by
 * qn_free. An error among a result's cells: num 0 a value that cannot be used, 1 no memory */
enum { QN_NONE, QN_NUM, QN_TEXT, QN_ERROR };     /* NONE: left out, or an empty cell */
typedef struct { int kind; double num; const char *text; } qn_cell;

/* an argument: rows x cols values, row by row. grid 0: one value (left out when it is QN_NONE); grid 1: a range or an
 * array, which is never "left out". A NULL argument, or one with c NULL, is left out */
typedef struct { const qn_cell *c; int rows, cols, grid; } qn_arg;

/* a result: rows x cols values; after a failed call, error is the reason ("" when memory ran out) */
typedef struct { int rows, cols; qn_cell *c; char error[592]; } qn_result;

/* the functions, in the order of the enum: a host registers them from this table */
enum { QN_F_NATIVE, QN_F_RAND, QN_F_COUNTS, QN_F_ENERGY, QN_F_VQE, QN_F_EVOLVE, QN_F_QAOA, QN_F_MOLECULE, QN_F_UCCSD, QN_F_QEC, QN_F_ANNEAL,
       QN_F_RESULT, QN_F_LATTICE, QN_F_SEARCH, QN_F_MIN, QN_F_COUNT, QN_F_PERIOD,
       QN_F_AMPEST, QN_F_COLLISION, QN_F_SIMON, QN_F_BV };
typedef struct {
    const char *name;                            /* "QCOUNTS" */
    int nargs;
    const char *args;                            /* "circuit,[shots],[backend],[outcomes]" */
    const char *help;
    const char *arg[QN_MAX_ARGS];                /* help for each argument */
} qn_function;
extern const qn_function qn_functions[];
extern const int qn_function_count;

/* a host's say on the backend of a call (remote: ibm or qdmi, a device): 1, or 0 with the reason in why */
typedef int (*qn_guard)(const char *backend, int remote, char *why, size_t len);

/* Once, before the first call. host: the name in QNATIVE's text ("Excel"). config: a config.json to use when the
 * environment's QARM_CONFIG names none and the file exists (NULL: none). guard: NULL, or the host's say. */
QN_API void qn_init(const char *host, const char *config, qn_guard guard);

/* The config.json from now on ("" or NULL: none): 1, or 0 (qn_config_error). qn_config_path: the one in use, "" */
QN_API int qn_config(const char *path);
QN_API const char *qn_config_path(void);
QN_API const char *qn_config_error(void);

/* Calls function f (QN_F_...) with its qn_functions[f].nargs arguments (NULL: left out): 1 and the result, or 0 and
 * out->error. qn_free after either. */
QN_API int qn_call(int f, const qn_arg *const args[], qn_result *out);
QN_API void qn_free(qn_result *r);

#ifdef __cplusplus
}
#endif
#endif
