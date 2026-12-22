/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QISA 2.0, draft: the packets of a C program (qisa2.h, docs/qisa2_draft.md). Each function is one packet, V = 3,
 * behind the branch a plain CPU takes over it: there the function returns 0 and the program goes its own way.
 * AArch64, x86-64 and RV64, GCC or Clang; the registers and the branch are those of include/qarm.h. */
#ifndef QISA2_PACKET_H
#define QISA2_PACKET_H
#include "qarm.h"
#include "qisa2.h"

#ifdef QARM_PACKET
/* 1: a QISA 2.0 runtime executes the packets; features: its QISA_F_ bits. 0: a plain CPU, or a 1.x runtime */
static inline int qisa_avail(unsigned *features)
{
    register long x0 __asm__(QARM_X0) = 0;
    register long x1 __asm__(QARM_X1) = 0;
    register long x2 __asm__(QARM_X2) = 0;
    __asm__ volatile(QARM_PACKET(0x03010000) : "+r"(x0), "+r"(x1), "+r"(x2) : : "memory");
    if (features) *features = x0 == 1 && x1 == QISA_VERSION ? (unsigned)x2 : 0;
    return x0 == 1 && x1 == QISA_VERSION;
}

/* QRUN: out[s] = the classical bits of run s. 1 executed, 2 refused, 0 not executed */
static inline int qisa_run(const qisa_text *t, unsigned row, unsigned shots, uint64_t *out)
{
    register long x0 __asm__(QARM_X0) = 0;
    register const qisa_text *x1 __asm__(QARM_X1) = t;
    register long x2 __asm__(QARM_X2) = row;
    register long x3 __asm__(QARM_X3) = shots;
    register uint64_t *x4 __asm__(QARM_X4) = out;
    __asm__ volatile(QARM_PACKET(0x03030000) : "+r"(x0) : "r"(x1), "r"(x2), "r"(x3), "r"(x4) : "memory");
    return (int)x0;
}

/* QMEAN: the mean of the observable in word h of the text, in the state the text prepares. err: its standard
 * error, 0 where the backend computes it exactly. grad: NULL, or room for t->params doubles, the gradient
 * d mean / d theta[row][p] (a runtime with QISA_F_GRAD). 1 executed, 2 refused, 0 not executed */
static inline int qisa_mean_grad(const qisa_text *t, unsigned row, unsigned h, unsigned shots, double *mean, double *err,
                                 double *grad)
{
    register long x0 __asm__(QARM_X0) = 0;
    register const qisa_text *x1 __asm__(QARM_X1) = t;
    register long x2 __asm__(QARM_X2) = row;
    register long x3 __asm__(QARM_X3) = h;
    register long x4 __asm__(QARM_X4) = shots;
    register double *x5 __asm__(QARM_X5) = grad;
    register double d0 __asm__(QARM_D0) = 0, d1 __asm__(QARM_D1) = 0;
    __asm__ volatile(QARM_PACKET(0x03040000) : "+r"(x0), "+" QARM_FP(d0), "+" QARM_FP(d1)
                     : "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5) : "memory");
    if (x0 == 1) { *mean = d0; if (err) *err = d1; }
    return (int)x0;
}
static inline int qisa_mean(const qisa_text *t, unsigned row, unsigned h, unsigned shots, double *mean, double *err)
{
    return qisa_mean_grad(t, row, h, shots, mean, err, (double *)0);
}

/* QCOST: the text as the runtime would run it now: entries, gates, two-qubit gates, qubits. 1, 2 refused, 0 */
static inline int qisa_cost_of(const qisa_text *t, unsigned row, qisa_cost *cost)
{
    register long x0 __asm__(QARM_X0) = 0;
    register const qisa_text *x1 __asm__(QARM_X1) = t;
    register long x2 __asm__(QARM_X2) = row;
    register qisa_cost *x3 __asm__(QARM_X3) = cost;
    __asm__ volatile(QARM_PACKET(0x03050000) : "+r"(x0) : "r"(x1), "r"(x2), "r"(x3) : "memory");
    return (int)x0;
}

/* QSUBMIT: the instruction of the request (a 2.0 opcode with its registers in r->x, r->d) goes to the runtime;
 * QPOLL: r->state 1 once it is done; QWAIT: until it is done. Then r->x[0] is its status and r->x, r->d its
 * results. 1 executed, 2 refused, 0 not executed */
static inline int qisa__request(qarm_request *r, int which)
{
    register long x0 __asm__(QARM_X0) = 0;
    register qarm_request *x1 __asm__(QARM_X1) = r;
    if (which == 0) __asm__ volatile(QARM_PACKET(0x03060000) : "+r"(x0) : "r"(x1) : "memory");
    else if (which == 1) __asm__ volatile(QARM_PACKET(0x03070000) : "+r"(x0) : "r"(x1) : "memory");
    else __asm__ volatile(QARM_PACKET(0x03080000) : "+r"(x0) : "r"(x1) : "memory");
    return (int)x0;
}
static inline int qisa_submit(qarm_request *r) { return qisa__request(r, 0); }
static inline int qisa_poll(qarm_request *r) { return qisa__request(r, 1); }
static inline int qisa_wait(qarm_request *r) { return qisa__request(r, 2); }

/* the task search: an x with f(x) != 0. 1 found (the caller checks f(x)), 2 none, 0 not executed */
static inline int qisa_search(int (*f)(int), unsigned bits, int *x)
{
    register long x0 __asm__(QARM_X0) = 0;
    register int (*x1)(int) __asm__(QARM_X1) = f;
    register long x2 __asm__(QARM_X2) = bits;
    register long x3 __asm__(QARM_X3) = 0;
    __asm__ volatile(QARM_PACKET(0x03100000) : "+r"(x0), "+r"(x3) : "r"(x1), "r"(x2) : "memory");
    if (x0 == 1) *x = (int)x3;
    return (int)x0;
}
#else
static inline int qisa_avail(unsigned *features) { if (features) *features = 0; return 0; }
static inline int qisa_run(const qisa_text *t, unsigned row, unsigned shots, uint64_t *out) { (void)t; (void)row; (void)shots; (void)out; return 0; }
static inline int qisa_mean(const qisa_text *t, unsigned row, unsigned h, unsigned shots, double *mean, double *err) { (void)t; (void)row; (void)h; (void)shots; (void)mean; (void)err; return 0; }
static inline int qisa_submit(qarm_request *r) { (void)r; return 0; }
static inline int qisa_poll(qarm_request *r) { (void)r; return 0; }
static inline int qisa_wait(qarm_request *r) { (void)r; return 0; }
static inline int qisa_cost_of(const qisa_text *t, unsigned row, qisa_cost *cost) { (void)t; (void)row; (void)cost; return 0; }
static inline int qisa_search(int (*f)(int), unsigned bits, int *x) { (void)f; (void)bits; (void)x; return 0; }
#endif
#endif
