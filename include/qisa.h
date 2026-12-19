/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * qisa.h: QISA intrinsics for C, in the manner of <arm_neon.h> or <immintrin.h> (docs/site/qarm/intrinsics.md).
 *
 * Each __qisa_* below is always inlined: the compiler places the QISA instruction (a 32-byte packet, docs/qarm_isa.md
 * section 2) directly in the machine code of the function that uses it, with its operands in the registers the ISA
 * names. There is no call to a library. A plain CPU jumps over the packet; a QISA runtime executes it.
 *
 * Two levels:
 *
 *   1. One intrinsic per instruction, raw like _mm_* or vaddq_*: it returns the status W0 of docs/qarm_isa.md
 *      section 3 and does nothing else, no classical path and no check of the answer.
 *        QISA_NOT_EXECUTED (0)  a plain CPU, or a runtime that declined
 *        QISA_DONE (1)          executed, the outputs are valid
 *        QISA_NEGATIVE (2)      the instruction's negative result (none found), or refused
 *        QISA_SIMULATED (3)     __qisa_qrand only: the bytes came from a simulator
 *      __qisa_qavail(&features) __qisa_qcaps(&caps) __qisa_qrand(buf, n)
 *      __qisa_qcirc(&circuit, shots, out) __qisa_qdcirc(&dcircuit, shots, out)
 *      __qisa_qsearch(f, bits, &x) __qisa_qmin(cost, bits, &x, &cost_x) __qisa_qcount(f, bits, &m, &eps)
 *      __qisa_qampest(g, bits, k, &mu, &eps) __qisa_qperiod(f, bits, &r) __qisa_qsimon(f, bits, &s)
 *      __qisa_qbv(f, bits, &s) __qisa_qcollision(f, bits, &x, &y)
 *
 *   2. Gates in C. A kernel is a block in which gate intrinsics write the circuit, in order, into a table on the
 *      stack; __qisa_run is the one QISA instruction that executes it: QCIRC when the kernel only has gates (every
 *      qubit measured at the end, bit q of a shot = qubit q), QDCIRC when it measures, resets or conditions (a shot
 *      = the classical bits).
 *
 *        uint64_t shots[1000];
 *        QISA_KERNEL(2) {
 *            __qisa_h(0);
 *            __qisa_cx(0, 1);
 *            st = __qisa_run(1000, shots);
 *        }
 *
 *      __qisa_x y z h s sdg t tdg sx (q)   __qisa_rx ry rz (q, angle)   __qisa_cx cz swap (a, b)
 *      __qisa_ccx(a, b, t)   __qisa_rzz(a, b, angle) __qisa_cp(a, b, angle) __qisa_crz(a, b, angle) (QISA 1.6)
 *      __qisa_barrier()      __qisa_measure(q, c) __qisa_reset(q)
 *      QISA_IF_BIT(c, v) { gates }   QISA_IF(lo, n, v) { gates }: gates applied when the classical bits equal v
 *      __qisa_run(shots, out)        the status as above, or QISA_E_* (< 0) for a kernel that is not well formed
 *                                    (above 64 qubits a kernel measures with __qisa_measure: QDCIRC's Wide profile)
 *      __qisa_table()                the kernel's table, a const qarm_dcircuit * (for qarm_drun, a file, a test)
 *
 *      Errors found while compiling: a constant qubit or classical bit over 255, and a two-qubit gate on one
 *      constant qubit twice (GCC: with optimization, as qarm-cc compiles; clang: always); with GCC also a qubit
 *      the compiler can prove is outside the kernel. -DQISA_NO_COMPILE_CHECKS turns them off. At run time a kernel
 *      remembers its first error (a qubit outside the kernel, a full table) and __qisa_run returns it unexecuted.
 *
 *      qisa_run(shots, out): __qisa_run with the classical path of include/qarm.h, when qarm.h is included before
 *      this header: on a plain CPU the kernel is simulated (qarm_run, qarm_drun). Returns as those: 1 on the
 *      coprocessor, 0 simulated here, -1 refused.
 *
 * Builds:
 *   AArch64, x86-64, RV64 with GCC or clang  the packets (qarm-cc; run under qarm-run, or natively: not executed)
 *   -DQARM_RUNTIME (qarm-cc --native)      no emulator: QCIRC, QDCIRC, QRAND, QCAPS go to libqarm, linked in; the
 *                                          oracle instructions report QISA_NOT_EXECUTED, as in include/qarm.h
 *   any other compiler or CPU              every intrinsic returns QISA_NOT_EXECUTED; kernels still build tables */
#ifndef QISA_H_INCLUDED
#define QISA_H_INCLUDED
#include <stdint.h>
#include "qarm_isa.h"

enum { QISA_NOT_EXECUTED = 0, QISA_DONE = 1, QISA_NEGATIVE = 2, QISA_SIMULATED = 3 };
enum { QISA_E_QUBIT = -1, QISA_E_CLBIT = -2, QISA_E_SAME = -3, QISA_E_FULL = -4, QISA_E_NESTED_IF = -5,
       QISA_E_SIZE = -6 };

#if defined(__GNUC__) || defined(__clang__)
#define QISA__INLINE static inline __attribute__((always_inline, unused))
#else
#define QISA__INLINE static inline
#endif

/* ---------------------------------------------------------------- the packet */
#if defined(QARM_RUNTIME)
#define QISA_HAVE_PACKETS 0
#include "qarm_rt.h"
#elif (defined(__aarch64__) || defined(__x86_64__) || (defined(__riscv) && __riscv_xlen == 64 && defined(__riscv_float_abi_double))) \
    && (defined(__GNUC__) || defined(__clang__))
#define QISA_HAVE_PACKETS 1
#if defined(__aarch64__)
#define QISA__PACKET(op) \
    ".inst 0x14000008\n\t"            /* B .+32: a plain CPU continues after the packet */ \
    ".inst 0x4d524151\n\t"            /* "QARM" */ \
    ".inst " #op "\n\t"               /* format 2, the opcode */ \
    ".inst 0\n\t.inst 0\n\t.inst 0\n\t.inst 0\n\t.inst 0\n\t"
#define QISA__X0 "x0"
#define QISA__X1 "x1"
#define QISA__X2 "x2"
#define QISA__X3 "x3"
#define QISA__X4 "x4"
#define QISA__D0 "d0"
#define QISA__D1 "d1"
#define QISA__FP "w"
#elif defined(__riscv)                   /* RV64 (QISA 1.7): J .+32 */
#define QISA__PACKET(op) \
    ".balign 4\n\t" \
    ".4byte 0x0200006f\n\t" \
    ".4byte 0x4d524151\n\t" \
    ".4byte " #op "\n\t" \
    ".4byte 0, 0, 0, 0, 0\n\t"
#define QISA__X0 "a0"
#define QISA__X1 "a1"
#define QISA__X2 "a2"
#define QISA__X3 "a3"
#define QISA__X4 "a4"
#define QISA__D0 "fa0"
#define QISA__D1 "fa1"
#define QISA__FP "f"
#else
#define QISA__PACKET(op) \
    ".byte 0xeb, 0x1e, 0, 0\n\t"       /* JMP .+32 */ \
    ".long 0x4d524151\n\t" \
    ".long " #op "\n\t" \
    ".long 0, 0, 0, 0, 0\n\t"
#define QISA__X0 "rax"
#define QISA__X1 "rdi"
#define QISA__X2 "rsi"
#define QISA__X3 "rdx"
#define QISA__X4 "rcx"
#define QISA__D0 "xmm0"
#define QISA__D1 "xmm1"
#define QISA__FP "x"
#endif
#else
#define QISA_HAVE_PACKETS 0
#endif

/* ---------------------------------------------------------------- 1. one intrinsic per instruction */
#if QISA_HAVE_PACKETS
/* an instruction whose inputs are X1, X2 (and X3) and whose outputs are W0 (and W3, W4) */
#define QISA__IN2(op, a, b) do { \
        register int64_t qisa__x0 __asm__(QISA__X0) = 0; \
        register int64_t qisa__x1 __asm__(QISA__X1) = (int64_t)(intptr_t)(a); \
        register int64_t qisa__x2 __asm__(QISA__X2) = (int64_t)(intptr_t)(b); \
        __asm__ volatile(QISA__PACKET(op) : "+r"(qisa__x0) : "r"(qisa__x1), "r"(qisa__x2) : "memory"); \
        qisa__st = (int)qisa__x0; \
    } while (0)
#define QISA__ORACLE1(op, f, bits, out) do { \
        register int64_t qisa__x0 __asm__(QISA__X0) = 0; \
        register int64_t qisa__x1 __asm__(QISA__X1) = (int64_t)(intptr_t)(f); \
        register int64_t qisa__x2 __asm__(QISA__X2) = (bits); \
        register int64_t qisa__x3 __asm__(QISA__X3) = 0; \
        __asm__ volatile(QISA__PACKET(op) : "+r"(qisa__x0), "+r"(qisa__x3) : "r"(qisa__x1), "r"(qisa__x2) : "memory"); \
        qisa__st = (int)qisa__x0; \
        if (qisa__st == QISA_DONE && (out)) *(out) = (int)qisa__x3; \
    } while (0)
#define QISA__ORACLE2(op, f, bits, o1, o2) do { \
        register int64_t qisa__x0 __asm__(QISA__X0) = 0; \
        register int64_t qisa__x1 __asm__(QISA__X1) = (int64_t)(intptr_t)(f); \
        register int64_t qisa__x2 __asm__(QISA__X2) = (bits); \
        register int64_t qisa__x3 __asm__(QISA__X3) = 0; \
        register int64_t qisa__x4 __asm__(QISA__X4) = 0; \
        __asm__ volatile(QISA__PACKET(op) : "+r"(qisa__x0), "+r"(qisa__x3), "+r"(qisa__x4) : "r"(qisa__x1), "r"(qisa__x2) \
                         : "memory"); \
        qisa__st = (int)qisa__x0; \
        if (qisa__st == QISA_DONE) { if (o1) *(o1) = (int)qisa__x3; if (o2) *(o2) = (int)qisa__x4; } \
    } while (0)
#define QISA__RUN(op, table, shots, out) do { \
        register int64_t qisa__x0 __asm__(QISA__X0) = 0; \
        register const void *qisa__x1 __asm__(QISA__X1) = (table); \
        register int64_t qisa__x2 __asm__(QISA__X2) = (shots); \
        register uint64_t *qisa__x3 __asm__(QISA__X3) = (out); \
        __asm__ volatile(QISA__PACKET(op) : "+r"(qisa__x0) : "r"(qisa__x1), "r"(qisa__x2), "r"(qisa__x3) : "memory"); \
        qisa__st = (int)qisa__x0; \
    } while (0)
#endif

/* QAVAIL 0x10: 1 under a runtime, and its feature bits (QARM_F_*) */
QISA__INLINE int __qisa_qavail(uint32_t *features)
{
#if QISA_HAVE_PACKETS
    register int64_t x0 __asm__(QISA__X0) = 0;
    register int64_t x1 __asm__(QISA__X1) = 0;
    __asm__ volatile(QISA__PACKET(0x02100000) : "+r"(x0), "+r"(x1) : : "memory");
    if (features) *features = x0 == QISA_DONE ? (uint32_t)(x1 ? x1 : QARM_F_SEARCH) : 0;
    return (int)x0;
#elif defined(QARM_RUNTIME)
    if (features) *features = QARM_F_CIRC | QARM_F_RAND | QARM_F_CAPS | QARM_F_DCIRC;
    return QISA_DONE;
#else
    if (features) *features = 0;
    return QISA_NOT_EXECUTED;
#endif
}

/* QCAPS 0x31: the coprocessor's 64 bytes */
QISA__INLINE int __qisa_qcaps(qarm_capabilities *caps)
{
#if QISA_HAVE_PACKETS
    int qisa__st;
    register int64_t x0 __asm__(QISA__X0) = 0;
    register qarm_capabilities *x1 __asm__(QISA__X1) = caps;
    __asm__ volatile(QISA__PACKET(0x02310000) : "+r"(x0) : "r"(x1) : "memory");
    qisa__st = (int)x0;
    return qisa__st;
#elif defined(QARM_RUNTIME)
    return qarm_rt_caps(caps) >= 0 ? QISA_DONE : QISA_NOT_EXECUTED;
#else
    (void)caps;
    return QISA_NOT_EXECUTED;
#endif
}

/* QRAND 0x1C: n random bytes; QISA_DONE: measured on a device, QISA_SIMULATED: from a simulator */
QISA__INLINE int __qisa_qrand(void *buf, int n)
{
#if QISA_HAVE_PACKETS
    int qisa__st;
    QISA__IN2(0x021c0000, buf, n);
    return qisa__st;
#elif defined(QARM_RUNTIME)
    return qarm_rt_rand(buf, n) == 1 ? QISA_DONE : QISA_SIMULATED;
#else
    (void)buf; (void)n;
    return QISA_NOT_EXECUTED;
#endif
}

/* QCIRC 0x30: shots outcomes of a circuit table, every qubit measured at the end (bit q = qubit q) */
QISA__INLINE int __qisa_qcirc(const qarm_circuit *c, int shots, uint64_t *out)
{
#if QISA_HAVE_PACKETS
    int qisa__st;
    QISA__RUN(0x02300000, c, shots, out);
    return qisa__st;
#elif defined(QARM_RUNTIME)
    return qarm_rt_circuit(c, shots, out) >= 0 ? QISA_DONE : QISA_NEGATIVE;
#else
    (void)c; (void)shots; (void)out;
    return QISA_NOT_EXECUTED;
#endif
}

/* QDCIRC 0x29 (1.3): a dynamic circuit; out: each shot's classical bits (qarm_dc_out_words words in all) */
QISA__INLINE int __qisa_qdcirc(const qarm_dcircuit *c, int shots, uint64_t *out)
{
#if QISA_HAVE_PACKETS
    int qisa__st;
    QISA__RUN(0x02290000, c, shots, out);
    return qisa__st;
#elif defined(QARM_RUNTIME)
    return qarm_rt_dcircuit(c, shots, out) >= 0 ? QISA_DONE : QISA_NEGATIVE;
#else
    (void)c; (void)shots; (void)out;
    return QISA_NOT_EXECUTED;
#endif
}

/* The oracle instructions (docs/qarm_isa.md 5.5, 6.2): f is a leaf function int f(int), compiled with optimization
 * (qarm-cc: -O1). Raw: an answer is not checked by calling f; that is the caller's to do (qarm.h's functions do it). */
#if QISA_HAVE_PACKETS
QISA__INLINE int __qisa_qsearch(int (*f)(int), int bits, int *x) { int qisa__st; QISA__ORACLE1(0x02110000, f, bits, x); return qisa__st; }
QISA__INLINE int __qisa_qperiod(int (*f)(int), int bits, int *r) { int qisa__st; QISA__ORACLE1(0x02180000, f, bits, r); return qisa__st; }
QISA__INLINE int __qisa_qsimon(int (*f)(int), int bits, int *s) { int qisa__st; QISA__ORACLE1(0x02190000, f, bits, s); return qisa__st; }
QISA__INLINE int __qisa_qbv(int (*f)(int), int bits, int *s) { int qisa__st; QISA__ORACLE1(0x021a0000, f, bits, s); return qisa__st; }
QISA__INLINE int __qisa_qmin(int (*cost)(int), int bits, int *x, int *cost_x)
{
    int qisa__st;
    QISA__ORACLE2(0x02150000, cost, bits, x, cost_x);
    return qisa__st;
}
QISA__INLINE int __qisa_qcollision(int (*f)(int), int bits, int *x, int *y)
{
    int qisa__st;
    QISA__ORACLE2(0x021b0000, f, bits, x, y);
    return qisa__st;
}
/* QCOUNT 0x16: m = an estimate of |{x : f(x) = 1}|, eps its error bound (probability >= 8/pi^2) */
QISA__INLINE int __qisa_qcount(int (*f)(int), int bits, long *m, double *eps)
{
    register int64_t x0 __asm__(QISA__X0) = 0;
    register int64_t x1 __asm__(QISA__X1) = (int64_t)(intptr_t)f;
    register int64_t x2 __asm__(QISA__X2) = bits;
    register int64_t x3 __asm__(QISA__X3) = 0;
    register double d0 __asm__(QISA__D0) = 0;
    __asm__ volatile(QISA__PACKET(0x02160000) : "+r"(x0), "+r"(x3), "+" QISA__FP(d0) : "r"(x1), "r"(x2) : "memory");
    if (x0 == QISA_DONE) { if (m) *m = x3; if (eps) *eps = d0; }
    return (int)x0;
}
/* QAMPEST 0x17: mu = an estimate of the mean of g(x), g(x) in 0 .. 2^k - 1; eps its error bound */
QISA__INLINE int __qisa_qampest(int (*g)(int), int bits, int k, double *mu, double *eps)
{
    register int64_t x0 __asm__(QISA__X0) = 0;
    register int64_t x1 __asm__(QISA__X1) = (int64_t)(intptr_t)g;
    register int64_t x2 __asm__(QISA__X2) = bits;
    register int64_t x3 __asm__(QISA__X3) = k;
    register double d0 __asm__(QISA__D0) = 0, d1 __asm__(QISA__D1) = 0;
    __asm__ volatile(QISA__PACKET(0x02170000) : "+r"(x0), "+" QISA__FP(d0), "+" QISA__FP(d1) : "r"(x1), "r"(x2), "r"(x3)
                     : "memory");
    if (x0 == QISA_DONE) { if (mu) *mu = d0; if (eps) *eps = d1; }
    return (int)x0;
}
#else
QISA__INLINE int __qisa_qsearch(int (*f)(int), int bits, int *x) { (void)f; (void)bits; (void)x; return QISA_NOT_EXECUTED; }
QISA__INLINE int __qisa_qperiod(int (*f)(int), int bits, int *r) { (void)f; (void)bits; (void)r; return QISA_NOT_EXECUTED; }
QISA__INLINE int __qisa_qsimon(int (*f)(int), int bits, int *s) { (void)f; (void)bits; (void)s; return QISA_NOT_EXECUTED; }
QISA__INLINE int __qisa_qbv(int (*f)(int), int bits, int *s) { (void)f; (void)bits; (void)s; return QISA_NOT_EXECUTED; }
QISA__INLINE int __qisa_qmin(int (*cost)(int), int bits, int *x, int *cost_x)
{ (void)cost; (void)bits; (void)x; (void)cost_x; return QISA_NOT_EXECUTED; }
QISA__INLINE int __qisa_qcollision(int (*f)(int), int bits, int *x, int *y)
{ (void)f; (void)bits; (void)x; (void)y; return QISA_NOT_EXECUTED; }
QISA__INLINE int __qisa_qcount(int (*f)(int), int bits, long *m, double *eps)
{ (void)f; (void)bits; (void)m; (void)eps; return QISA_NOT_EXECUTED; }
QISA__INLINE int __qisa_qampest(int (*g)(int), int bits, int k, double *mu, double *eps)
{ (void)g; (void)bits; (void)k; (void)mu; (void)eps; return QISA_NOT_EXECUTED; }
#endif

/* ---------------------------------------------------------------- 2. kernels: gates in C */
#ifndef QISA_MAX_GATES
#define QISA_MAX_GATES 256                       /* gates in one kernel: 16 bytes each, on the stack */
#endif
#define QISA_MAX_QUBITS 256                      /* QDCIRC's Wide profile; QCIRC and plain QDCIRC: 64 */

typedef struct {
    qarm_dcircuit c;                             /* qubits, gates, clbits, flags; c.g = g */
    int error;                                   /* the first QISA_E_*, or 0 */
    uint32_t dynamic;                            /* a MEASURE, RESET or condition: QDCIRC, else QCIRC */
    uint32_t cond;                               /* the condition of the gates written now (QISA_IF) */
    qarm_gate g[QISA_MAX_GATES];
} qisa_kernel;

QISA__INLINE qisa_kernel *qisa__open(qisa_kernel *k, int qubits)
{
    k->c.qubits = (uint32_t)qubits;
    k->c.gates = 0;
    k->c.clbits = 0;
    k->c.flags = 0;
    k->c.g = k->g;
    k->error = qubits < 1 || qubits > QISA_MAX_QUBITS ? QISA_E_SIZE : 0;
    k->dynamic = 0;
    k->cond = 0;
    return k;
}

/* compile-time checks: GCC reports a call to an error function that optimization did not remove; clang checks the
 * constant arguments of the call itself (diagnose_if), with or without optimization */
#if defined(__clang__) && defined(__has_attribute)
#if __has_attribute(diagnose_if)
#define QISA__CLANG_CHECKS 1
#endif
#endif
#if !defined(QISA__CLANG_CHECKS) && defined(__GNUC__) && defined(__OPTIMIZE__) && !defined(QISA_NO_COMPILE_CHECKS)
extern void qisa__compile_error_qubit_over_255(void) __attribute__((error("QISA: a qubit or classical bit over 255")));
extern void qisa__compile_error_same_qubit(void) __attribute__((error("QISA: a two-qubit gate on the same qubit twice")));
extern void qisa__compile_error_outside(void) __attribute__((error("QISA: a qubit outside the kernel")));
#define QISA__CHECK_IN(a, q) ((__builtin_constant_p((a) >= (q)) && (a) >= (q)) ? qisa__compile_error_outside() : (void)0)
#define QISA__CHECK1(a) ((__builtin_constant_p(a) && ((a) < 0 || (a) > 255)) ? qisa__compile_error_qubit_over_255() : (void)0)
#define QISA__CHECK2(a, b) (QISA__CHECK1(a), QISA__CHECK1(b), \
                            (__builtin_constant_p((a) == (b)) && (a) == (b)) ? qisa__compile_error_same_qubit() : (void)0)
#else
#define QISA__CHECK1(a) ((void)0)
#define QISA__CHECK2(a, b) ((void)0)
#define QISA__CHECK_IN(a, q) ((void)0)
#endif
#if defined(QISA__CLANG_CHECKS) && !defined(QISA_NO_COMPILE_CHECKS)
#define QISA__Q(a) __attribute__((diagnose_if((a) < 0 || (a) > 255, "QISA: a qubit or classical bit over 255", "error")))
#define QISA__QQ(a, b) QISA__Q(a) QISA__Q(b) \
    __attribute__((diagnose_if((a) == (b), "QISA: a two-qubit gate on the same qubit twice", "error")))
#else
#define QISA__Q(a)
#define QISA__QQ(a, b)
#endif

QISA__INLINE void qisa__fail(qisa_kernel *k, int e)
{
    if (!k->error) k->error = e;
}
QISA__INLINE void qisa__put(qisa_kernel *k, int kind, int a, int b, int t, double angle)
{
    int n = kind == QARM_G_CCX ? 3 : (kind >= QARM_G_CX && kind <= QARM_G_SWAP) || kind == QARM_G_RZZ ||
                                     kind == QARM_G_CP || kind == QARM_G_CRZ ? 2 : kind == QARM_G_BARRIER ? 0 : 1;
    uint32_t q = k->c.qubits;
    if (n >= 1) QISA__CHECK_IN((uint32_t)a, q);
    if (n >= 2) QISA__CHECK_IN((uint32_t)b, q);
    if (n >= 3) QISA__CHECK_IN((uint32_t)t, q);
    if (k->c.gates >= QISA_MAX_GATES) { qisa__fail(k, QISA_E_FULL); return; }
    if ((n >= 1 && (a < 0 || (uint32_t)a >= q)) || (n >= 2 && (b < 0 || (uint32_t)b >= q)) ||
        (n >= 3 && (t < 0 || (uint32_t)t >= q)))
        qisa__fail(k, QISA_E_QUBIT);
    if ((n >= 2 && a == b) || (n >= 3 && (a == t || b == t))) qisa__fail(k, QISA_E_SAME);
    qarm_gate *g = &k->g[k->c.gates++];
    g->kind = (uint8_t)kind;
    g->q0 = (uint8_t)a;
    g->q1 = (uint8_t)b;
    g->q2 = (uint8_t)t;
    g->reserved = k->cond;
    g->angle = angle;
}
QISA__INLINE void qisa__gate1(qisa_kernel *k, int kind, int q, double angle) QISA__Q(q)
{
    qisa__put(k, kind, q, 0, 0, angle);
}
QISA__INLINE void qisa__gate2(qisa_kernel *k, int kind, int a, int b, double angle) QISA__QQ(a, b)
{
    qisa__put(k, kind, a, b, 0, angle);
}
QISA__INLINE void qisa__gate3(qisa_kernel *k, int a, int b, int t) QISA__QQ(a, b) QISA__QQ(a, t) QISA__QQ(b, t)
{
    qisa__put(k, QARM_G_CCX, a, b, t, 0);
}
QISA__INLINE void qisa__measure(qisa_kernel *k, int q, int c) QISA__Q(q) QISA__Q(c)
{
    if (c < 0 || c >= QISA_MAX_QUBITS) { qisa__fail(k, QISA_E_CLBIT); return; }
    qisa__put(k, QARM_G_MEASURE, q, c, 0, 0);
    if ((uint32_t)c >= k->c.clbits) k->c.clbits = (uint32_t)c + 1;
    k->dynamic = 1;
}
QISA__INLINE void qisa__reset(qisa_kernel *k, int q) QISA__Q(q)
{
    qisa__put(k, QARM_G_RESET, q, 0, 0, 0);
    k->dynamic = 1;
}
QISA__INLINE int qisa__if_open(qisa_kernel *k, int lo, int n, int v)
{
    if (k->cond) qisa__fail(k, QISA_E_NESTED_IF);
    if (lo < 0 || n < 1 || n > 8 || lo + n > QISA_MAX_QUBITS) qisa__fail(k, QISA_E_CLBIT);
    k->cond = QARM_IF(lo, n, v);
    k->dynamic = 1;
    return 1;
}

/* the kernel's table: QISA 1.6's Wide profile above 64 qubits or classical bits */
QISA__INLINE const qarm_dcircuit *qisa__table(qisa_kernel *k)
{
    if (k->c.qubits > 64 || k->c.clbits > 64) k->c.flags |= QARM_DC_WIDE;
    return &k->c;
}
QISA__INLINE int qisa__run(qisa_kernel *k, int shots, uint64_t *out)
{
    if (k->error) return k->error;
    if (!k->dynamic && k->c.qubits > 64) return QISA_E_SIZE;  /* QCIRC holds 64 qubits; above, measure explicitly */
    if (k->dynamic) return __qisa_qdcirc(qisa__table(k), shots, out);
    qarm_circuit c = {k->c.qubits, k->c.gates, k->g};
    return __qisa_qcirc(&c, shots, out);
}

/* the block; a pointer qisa__k names the kernel inside it */
#define QISA_KERNEL(qubits) \
    for (qisa_kernel qisa__kernel, *qisa__k = qisa__open(&qisa__kernel, (qubits)); qisa__k; qisa__k = 0)
#define QISA_IF(lo, n, v) \
    for (int qisa__once = qisa__if_open(qisa__k, (lo), (n), (v)); qisa__once; qisa__once = 0, qisa__k->cond = 0)
#define QISA_IF_BIT(c, v) QISA_IF((c), 1, (v))

#define __qisa_x(q) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_X, (q), 0))
#define __qisa_y(q) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_Y, (q), 0))
#define __qisa_z(q) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_Z, (q), 0))
#define __qisa_h(q) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_H, (q), 0))
#define __qisa_s(q) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_S, (q), 0))
#define __qisa_sdg(q) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_SDG, (q), 0))
#define __qisa_t(q) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_T, (q), 0))
#define __qisa_tdg(q) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_TDG, (q), 0))
#define __qisa_sx(q) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_SX, (q), 0))
#define __qisa_rx(q, angle) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_RX, (q), (angle)))
#define __qisa_ry(q, angle) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_RY, (q), (angle)))
#define __qisa_rz(q, angle) (QISA__CHECK1(q), qisa__gate1(qisa__k, QARM_G_RZ, (q), (angle)))
#define __qisa_cx(a, b) (QISA__CHECK2(a, b), qisa__gate2(qisa__k, QARM_G_CX, (a), (b), 0))
#define __qisa_cz(a, b) (QISA__CHECK2(a, b), qisa__gate2(qisa__k, QARM_G_CZ, (a), (b), 0))
#define __qisa_swap(a, b) (QISA__CHECK2(a, b), qisa__gate2(qisa__k, QARM_G_SWAP, (a), (b), 0))
#define __qisa_rzz(a, b, angle) (QISA__CHECK2(a, b), qisa__gate2(qisa__k, QARM_G_RZZ, (a), (b), (angle)))
#define __qisa_cp(a, b, angle) (QISA__CHECK2(a, b), qisa__gate2(qisa__k, QARM_G_CP, (a), (b), (angle)))
#define __qisa_crz(a, b, angle) (QISA__CHECK2(a, b), qisa__gate2(qisa__k, QARM_G_CRZ, (a), (b), (angle)))
#define __qisa_ccx(a, b, t) (QISA__CHECK2(a, b), QISA__CHECK2(a, t), QISA__CHECK2(b, t), qisa__gate3(qisa__k, (a), (b), (t)))
#define __qisa_barrier() qisa__put(qisa__k, QARM_G_BARRIER, 0, 0, 0, 0)
#define __qisa_measure(q, c) (QISA__CHECK1(q), QISA__CHECK1(c), qisa__measure(qisa__k, (q), (c)))
#define __qisa_reset(q) (QISA__CHECK1(q), qisa__reset(qisa__k, (q)))
#define __qisa_run(shots, out) qisa__run(qisa__k, (shots), (out))
#define __qisa_table() qisa__table(qisa__k)

/* with include/qarm.h before this header: the kernel with qarm.h's classical path (1, 0 or -1, as qarm_run) */
#ifdef QARM_H_INCLUDED
QISA__INLINE int qisa__run_lib(qisa_kernel *k, int shots, uint64_t *out)
{
    if (k->error || (!k->dynamic && k->c.qubits > 64)) return -1;
    if (k->dynamic) return qarm_drun(qisa__table(k), shots, out);
    qarm_circuit c = {k->c.qubits, k->c.gates, k->g};
    return qarm_run(&c, shots, out);
}
#define qisa_run(shots, out) qisa__run_lib(qisa__k, (shots), (out))
#endif
#endif
