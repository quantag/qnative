/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * libqarm: the native Q-ARM runtime, in C. A program built with -DQARM_RUNTIME and linked with libqarm runs at
 * full speed on its own CPU; the VQE calls of include/qarm.h come here (docs/qarm_v2.md, section 7).
 *
 * Backends, from the config file named by QARM_CONFIG (config.json's format; without QARM_CONFIG none is read, so
 * no run spends QPU time unless asked); QARM_BACKEND overrides its "backend":
 *   exact       the default: a state vector, synchronous, standard error 0
 *   simulator   the same state vector, measured: shots sampled in each measurement basis
 *   ibm         IBM Quantum's REST API (libcurl): the circuits are transpiled here to the device's gates and
 *               qubits, sent as OpenQASM 3 in one Sampler job per batch, and read back asynchronously
 * Reports go to stderr ("[qarm: ...]"; QARM_QUIET=1: none). This header is included by qarm.h; include that. */
#ifndef QARM_RT_H
#define QARM_RT_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

/* libqarm as a shared library (qarm.dll, libqarm.so, libqarm.dylib; include/qarm_lib.h): the functions below are its
 * interface, the tables of qarm_isa.h its data. QARM_BUILD_DLL: building it; QARM_DLL: a program that uses it. */
#ifndef QARM_API
#if defined(_WIN32) && defined(QARM_BUILD_DLL)
#define QARM_API __declspec(dllexport)
#elif defined(_WIN32) && defined(QARM_DLL)
#define QARM_API __declspec(dllimport)
#elif defined(QARM_BUILD_DLL) && (defined(__GNUC__) || defined(__clang__))
#define QARM_API __attribute__((visibility("default")))
#else
#define QARM_API
#endif
#endif
#define QARM_LIB_VERSION_MAJOR 1
#define QARM_LIB_VERSION_MINOR 0
#define QARM_LIB_VERSION_PATCH 0
#define QARM_LIB_VERSION (QARM_LIB_VERSION_MAJOR << 16 | QARM_LIB_VERSION_MINOR << 8 | QARM_LIB_VERSION_PATCH)

typedef struct qarm_rt qarm_rt;          /* a loaded problem: a Hamiltonian, an ansatz, a backend */
typedef struct qarm_job qarm_job;        /* a batch of energies, possibly still on the QPU */

QARM_API int qarm_rt_load(const qarm_hamiltonian *h, const qarm_ansatz *a, qarm_rt **out);  /* 1 measured, 0 exact, -1 refused */
QARM_API int qarm_rt_expect_n(qarm_rt *r, const double *thetas, int k, int shots, double *e, double *err);  /* 1, or -1 */
QARM_API qarm_job *qarm_rt_submit(qarm_rt *r, const double *thetas, int k, int shots);       /* NULL: failed (stderr) */
QARM_API int qarm_rt_poll(qarm_job *j);                                                     /* 1 done, 0 not yet, -1 failed */
QARM_API int qarm_rt_wait(qarm_job *j, double *e, double *err);                             /* frees j: 1, or -1 */
QARM_API int qarm_rt_grad(qarm_rt *r, const double *theta, int shots, double *e, double *grad);      /* 1, or -1 */
QARM_API int qarm_rt_vsample(qarm_rt *r, const double *theta, int shots, uint64_t *samples);    /* 1, or -1 */
QARM_API int qarm_rt_session(int open);
QARM_API void qarm_rt_free(qarm_rt *r);
QARM_API const char *qarm_rt_where(const qarm_rt *r);                                       /* "ibm: ibm_aachen", ... */

/* QCIRC, QRAND, QCAPS on the backend of the configuration */
QARM_API int qarm_rt_circuit(const qarm_circuit *c, int shots, uint64_t *samples);  /* 1 (on ibm or simulated), -1 refused */
/* QCIRC with more than 64 qubits, on a device (ibm, iqm, qbraid, qdmi, qrmi): (qubits + 63) / 64 words per shot in samples, bit q
 * of a shot in its word q / 64. Up to QARM_RT_MAX_QUBITS qubits (a gate's qubit is a byte) and the device's. On
 * exact and simulator it takes the same circuits as qarm_rt_circuit, one word per shot. */
#define QARM_RT_MAX_QUBITS 256
QARM_API int qarm_rt_circuit_bits(const qarm_circuit *c, int shots, uint64_t *samples);
/* QCIRC sent to the ibm backend and not waited for (config.json's "run": "ticket"): ticket (160 characters or
 * more) names the job, "ibm job ID on DEVICE, N qubits, S shots". 1 sent, -1 refused.
 * qarm_rt_circuit_fetch asks for the job of a ticket, also from another process or days later (IBM keeps a job's
 * result): 1 done, with *shots shots of *qubits bits in *samples ((qubits + 63) / 64 words each, as
 * qarm_rt_circuit_bits; free() them); 0 not yet, state says where it is ("queued", "running"); -1 failed or refused. */
QARM_API int qarm_rt_circuit_send(const qarm_circuit *c, int shots, char *ticket, size_t len);
QARM_API int qarm_rt_circuit_fetch(const char *ticket, uint64_t **samples, int *shots, int *qubits, char *state, size_t len);
/* For a host that talks to IBM Quantum itself (a web page): the JSON body of a Sampler job (POST /jobs) for c on
 * device, transpiled for it from IBM's JSON of GET /backends/{device}/configuration and /properties. The job's
 * data.c.samples are shots in logical bits, as qarm_rt_circuit's. *twoq: two-qubit gates after transpiling.
 * malloc'd (free() it), or NULL refused. */
QARM_API char *qarm_rt_ibm_job(const qarm_circuit *c, int shots, const char *device, const char *configuration,
                               const char *properties, int *twoq);
/* the same for a QDCIRC: an OpenQASM 3 dynamic circuit, whose data.c.samples are the shots' classical registers */
QARM_API char *qarm_rt_ibm_djob(const qarm_dcircuit *c, int shots, const char *device, const char *configuration,
                                const char *properties, int *twoq);
QARM_API int qarm_rt_dcircuit(const qarm_dcircuit *c, int shots, uint64_t *out);    /* QDCIRC: the same */
/* QCIRC and QDCIRC as QIR (the QIR Alliance's Quantum Intermediate Representation, LLVM IR text): a QCIRC in the
 * Base Profile (the gates, then qubit q measured into result q), a QDCIRC in the Adaptive Profile (clbit k is
 * result k). version 1: QIR 1.0, typed pointers (Azure Quantum's form); 2: QIR 2.0, opaque pointers; 0: the
 * settings' (QARM_QIR_VERSION, config.json's "qir": {"version": ...}; 1 by default). The text goes into buf (len
 * bytes, NUL-terminated, cut short when too small; buf NULL: only measured); returns its whole length, as snprintf,
 * or -1 refused (the reason as a message). Table oracles (ORACLE, PHASE) are refused. With QARM_QIR_DIR (or "qir":
 * {"dir": ...}) set, every QCIRC and QDCIRC the program runs is also written into that folder as a .ll file. */
QARM_API int qarm_rt_circuit_qir(const qarm_circuit *c, int version, char *buf, size_t len);
QARM_API int qarm_rt_dcircuit_qir(const qarm_dcircuit *c, int version, char *buf, size_t len);
QARM_API int qarm_rt_rand(void *buf, int n);                                          /* 1 from ibm's measurements, 0 pseudo */
QARM_API int qarm_rt_caps(qarm_capabilities *caps);
/* QEVOLVE: out[i] = <O(t_i)> within *bound (*err: the standard error on a measured backend or of qDRIFT); *how =
 * method | order << 8, *steps: the plan's. 0 exact, 1 measured, -1 refused (the reason on stderr) */
QARM_API int qarm_rt_evolve(const qarm_evolution *e, double *out, double *bound, double *err, uint32_t *how, uint64_t *steps);
/* QLINDBLAD: as qarm_rt_evolve, for an open system; the exact backend only. 0, or -1 refused */
QARM_API int qarm_rt_lindblad(const qarm_lindblad *l, double *out, double *bound, double *err, uint32_t *how, uint64_t *steps);

/* QANNEAL: the low states of an Ising cost, sum h[v] s_v + sum J[k] s_a s_b over the couplings (a, b) =
 * (edges[2k], edges[2k + 1]), s = +1 or -1, n up to 64. reads states into samples: bit v set when s_v = -1 (x_v = 1
 * of a QUBO). device 0: simulated annealing on this computer; 1: the quantum annealer of config.json's "dwave"
 * (D-Wave Leap), the variables placed on its qubits as chains. 0 simulated, 1 from the annealer, -1 refused */
QARM_API int qarm_rt_anneal(int n, const double *h, int ne, const int *edges, const double *J, int reads, int device,
                            uint64_t *samples);

/* QSEARCH: a phase oracle as tools/qarm_oracle.py writes it; Grover simulated on the search register's amplitudes */
typedef struct qarm_oracle qarm_oracle;
QARM_API qarm_oracle *qarm_rt_oracle_parse(const char *text, char *err, size_t errlen);
/* an oracle from its values f(0) .. f(2^bits - 1) (copied): a phase oracle (compute 0: f(x) != 0 is marked) or a compute
 * oracle (compute 1: the values themselves, signed); bits 1 to 24. NULL and the reason in err */
QARM_API qarm_oracle *qarm_rt_oracle_table(const int64_t *values, int bits, int compute, const char *name, char *err,
                                           size_t errlen);
QARM_API void qarm_rt_oracle_free(qarm_oracle *o);
QARM_API const char *qarm_rt_oracle_name(const qarm_oracle *o);
QARM_API int qarm_rt_oracle_qubits(const qarm_oracle *o);
QARM_API int qarm_rt_oracle_gates(const qarm_oracle *o);
QARM_API int qarm_rt_search(const qarm_oracle *o, int *x, char *report, size_t len);          /* 1 x found, 2 none, -1 */
QARM_API int qarm_rt_min(const qarm_oracle *o, int *x, long *value, char *report, size_t len);  /* 1, or -1 (a compute oracle) */
QARM_API int qarm_rt_collision(const qarm_oracle *o, int *x, int *y, char *report, size_t len);  /* compute: 1, 2 none, -1 */
QARM_API int qarm_rt_count(const qarm_oracle *o, long *count, double *bound, char *report, size_t len);       /* 1, or -1 */
QARM_API int qarm_rt_ampest(const qarm_oracle *o, int k, double *mean, double *bound, char *report, size_t len);   /* 1, -1 */
QARM_API int qarm_rt_period(const qarm_oracle *o, int *r, char *report, size_t len);    /* compute oracle: 1 r, 2 none, -1 */
QARM_API int qarm_rt_simon(const qarm_oracle *o, int *s, char *report, size_t len);     /* compute oracle: 1 s, 2 none, -1 */
QARM_API int qarm_rt_bv(const qarm_oracle *o, int *s, char *report, size_t len);        /* phase oracle: 1 s, -1 */

/* ---------------------------------------------------------------- the library itself (1.0) */
QARM_API uint32_t qarm_lib_version(void);      /* QARM_LIB_VERSION of the library: major << 16 | minor << 8 | patch */
QARM_API uint32_t qarm_lib_isa(void);          /* the QISA version it implements: major << 8 | minor */
/* Settings, by the names of the environment variables they stand for (QARM_CONFIG, QARM_BACKEND, QARM_QUIET,
 * QARM_SEED, QCPU_SEED, QARM_SV_CACHE_MB, and those that config.json's "env:NAME" values name): a value set here wins
 * over the environment; NULL drops it, back to the environment. A host whose environment the library cannot see (a
 * DLL with its own C runtime, a language runtime with its own copy) sets them here. QARM_CONFIG and QARM_BACKEND
 * take effect at the next call, and only while no problem is loaded (qarm_rt_load without qarm_rt_free): else -1.
 * 0, or -1 (the reason as a message). */
QARM_API int qarm_lib_set(const char *name, const char *value);
QARM_API const char *qarm_lib_get(const char *name);       /* the value in effect, or NULL */
/* config.json's "run" (QARM_RUN): "wait" (the default) or "ticket" */
QARM_API const char *qarm_lib_run(void);
QARM_API const char *qarm_lib_backend(void);   /* "exact", "simulator", "ibm" or "qdmi": the backend of the settings */
/* the simulator's noise (QARM_NOISE, or config.json's "simulator": {"noise": ...}): "p1 0.001, p2 0.01, readout 0.01",
 * or "none", also on every other backend; when the setting is refused, why: "noise \"0.7\": ..." */
QARM_API const char *qarm_lib_noise(void);
/* Reports ("QCIRC: 5 qubits, ...", refusals with their reasons) go to stderr as "[qarm: ...]"; with a function, to
 * it instead (without the brackets), QARM_QUIET aside; NULL: stderr again. The library is not thread-safe: call it
 * from one thread at a time. */
typedef void (*qarm_lib_message_fn)(const char *message, void *user);
QARM_API void qarm_lib_on_message(qarm_lib_message_fn fn, void *user);
QARM_API const char *qarm_lib_last_message(void);           /* the last report ("" before any) */

/* ---------------------------------------------------------------- the debugger's side
 * For gdb, lldb and IDEs (qarm-debug and its commands qstate, qstep, ...), and for a debugger without scripts, by
 * hand: call qarm_lib_debug_step(1), then print qarm_lib_debug_text(0, 0). A session walks one circuit on a state
 * vector of its own, a gate at a time: the ideal state, whatever the backend. Up to 24 qubits.
 * The library calls qarm_lib_debug_break before every run of a circuit (QCIRC, QDCIRC, and a VQE problem's ansatz
 * at its first parameters): a breakpoint there stops the program at each run, and with no session open the
 * functions below open one on that run's circuit, which ends when the run does. */
enum { QARM_DEBUG_CIRCUIT, QARM_DEBUG_DCIRCUIT, QARM_DEBUG_ANSATZ };       /* a qarm_circuit, qarm_dcircuit, qarm_ansatz */
enum { QARM_DEBUG_STATE, QARM_DEBUG_PROBABILITIES, QARM_DEBUG_QUBITS, QARM_DEBUG_GATES, QARM_DEBUG_WHERE,
       QARM_DEBUG_LAST, QARM_DEBUG_ERROR, QARM_DEBUG_QASM };
QARM_API void qarm_lib_debug_break(void);
/* a session on a table of the program (copied; an ORACLE or PHASE gate's values stay the program's); theta: an
 * ansatz's parameters. 0, or -1 (why: qarm_lib_debug_text(QARM_DEBUG_ERROR, 0)) */
QARM_API int qarm_lib_debug_open(int kind, const void *table, const double *theta);
QARM_API void qarm_lib_debug_close(void);
/* apply the next n gates, or go back -n; to before gate `gate`. The gates applied so far, or -1 (no circuit) */
QARM_API long qarm_lib_debug_step(long n);
QARM_API long qarm_lib_debug_goto(long gate);
/* what to show, as text that ends in a new line (valid until the next call): the amplitudes (the limit largest;
 * 0: 16), the probabilities as bars, each qubit alone (P(1), its Bloch vector, entangled or not), the gates with
 * the next one marked (0: all; else limit around it), one line on where the session is, what the last step did
 * (a measurement's outcome, a condition that did not hold), the last error; and the circuit as OpenQASM 2.0, for an
 * IDE that simulates it itself: registers q and c0, c1, ... of one bit each, every line ending in "// gate N", a
 * first comment line with the addresses of the program's table and gates, a comment for a gate with no statement */
QARM_API const char *qarm_lib_debug_text(int what, long limit);
/* the amplitudes themselves, 2^qubits of each, and the classical bits of a dynamic circuit: the qubits, or -1 */
QARM_API int qarm_lib_debug_state(const double **re, const double **im, uint64_t *clbits);
/* the random numbers of a dynamic circuit's measurements: the same seed, the same outcomes; another, another
 * trajectory (the session replays to where it is) */
QARM_API void qarm_lib_debug_seed(uint64_t seed);

#ifdef __cplusplus
}
#endif
#endif
