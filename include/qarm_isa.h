/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * The Q-ARM instruction set, version 1.8 (docs/qarm_isa.md): its constants and data layouts, and nothing else.
 * A runtime, a library or a tool includes this header to speak the ISA; include/qarm.h (the library) includes it.
 * Every value here is normative: the section of the specification is named beside it. C99; LP64, little-endian. */
#ifndef QARM_ISA_H
#define QARM_ISA_H
#include <stdint.h>
#include <string.h>

/* ---------------------------------------------------------------- 10. Versions */
#define QARM_ISA_VERSION_MAJOR 1
#define QARM_ISA_VERSION_MINOR 8
#define QARM_ISA_PACKET_FORMAT 2                 /* the V of word 2 */
#define QARM_ISA_CAPS_VERSION 1                  /* qarm_capabilities.version */

/* ---------------------------------------------------------------- 2. The packet: eight 32-bit words */
#define QARM_ISA_A64_BRANCH 0x14000008u          /* word 0 on AArch64: B .+32 */
#define QARM_ISA_X64_JUMP 0x00001eebu            /* word 0 on x86-64: bytes eb 1e 00 00, JMP .+32 (2.1) */
#define QARM_ISA_RV_JUMP 0x0200006fu             /* word 0 on RV64 (1.7): J .+32, JAL x0 with offset 32 (2.2) */
#define QARM_ISA_MAGIC 0x4d524151u               /* word 1: "QARM" */
#define QARM_ISA_WORD2(op) ((uint32_t)QARM_ISA_PACKET_FORMAT << 24 | (uint32_t)(op) << 16)   /* words 3-7: 0 */

/* ---------------------------------------------------------------- 6. Opcodes */
enum {
    QARM_OPC_QAVAIL = 0x10,                      /* 6.1 */
    QARM_OPC_QSEARCH = 0x11,                     /* 6.2 */
    QARM_OPC_QSUBMIT = 0x12, QARM_OPC_QPOLL = 0x13, QARM_OPC_QWAIT = 0x14,   /* 6.5 */
    QARM_OPC_QMIN = 0x15, QARM_OPC_QCOUNT = 0x16, QARM_OPC_QAMPEST = 0x17, QARM_OPC_QPERIOD = 0x18,
    QARM_OPC_QSIMON = 0x19, QARM_OPC_QBV = 0x1A, QARM_OPC_QCOLLISION = 0x1B,  /* 6.2 */
    QARM_OPC_QRAND = 0x1C,                       /* 6.4 */
    QARM_OPC_QVLOAD = 0x20, QARM_OPC_QEXPECT = 0x21, QARM_OPC_QEXPECTN = 0x22, QARM_OPC_QGRAD = 0x23,
    QARM_OPC_QSESSION = 0x24, QARM_OPC_QVSAMPLE = 0x25, QARM_OPC_QVFREE = 0x26,   /* 6.3 */
    QARM_OPC_QEVOLVE = 0x27,                     /* 6.6 (1.1) */
    QARM_OPC_QLINDBLAD = 0x28,                   /* 6.7 (1.2) */
    QARM_OPC_QDCIRC = 0x29,                      /* 6.8 (1.3) */
    QARM_OPC_QCIRC = 0x30, QARM_OPC_QCAPS = 0x31 /* 6.4, 6.1 */
};

/* ---------------------------------------------------------------- 3. W0: the status */
enum { QARM_ST_NOT_EXECUTED = 0, QARM_ST_DONE = 1, QARM_ST_NEGATIVE = 2, QARM_ST_SIMULATED = 3 };

/* ---------------------------------------------------------------- 4. Feature bits (QAVAIL's W1) */
enum { QARM_F_SEARCH = 1, QARM_F_VQE = 2, QARM_F_MIN = 4, QARM_F_COUNT = 8, QARM_F_PERIOD = 16, QARM_F_SIMON = 32,
       QARM_F_BV = 64, QARM_F_AMPEST = 128, QARM_F_CIRC = 256, QARM_F_RAND = 512, QARM_F_CAPS = 1024,
       QARM_F_VSAMPLE = 2048, QARM_F_ASYNC = 4096, QARM_F_COLLISION = 8192, QARM_F_EVOLVE = 16384 /* 1.1 */,
       QARM_F_LINDBLAD = 32768 /* 1.2 */, QARM_F_DCIRC = 65536 /* 1.3 */,
       QARM_F_PARITY = 131072 /* 1.4: QDCIRC's PARITY */, QARM_F_TABLE = 262144 /* 1.5: ORACLE and PHASE gates */,
       QARM_F_GATES = 524288 /* 1.6: RZZ, CP, CRZ, MCX, MCZ, BARRIER */,
       QARM_F_XCIRC = 1048576 /* 1.6: QDCIRC's parameters and points, blocks (CALL), negated conditions */,
       QARM_F_WIDE = 2097152 /* 1.6: QDCIRC up to 256 qubits and classical bits */,
       QARM_F_ALGO = 4194304 /* 1.8: QPE, QLCU and QWALK in QDCIRC programs */ };
#define QARM_F_ALL_1_0 0x3fffu                   /* every bit of 1.0 */
#define QARM_F_ALL_1_1 0x7fffu                   /* every bit of 1.1 */
#define QARM_F_ALL_1_2 0xffffu                   /* every bit of 1.2 */
#define QARM_F_ALL_1_3 0x1ffffu                  /* every bit of 1.3 */
#define QARM_F_ALL_1_4 0x3ffffu                  /* every bit of 1.4 */
#define QARM_F_ALL_1_5 0x7ffffu                  /* every bit of 1.5 */
#define QARM_F_ALL_1_6 0x3fffffu                 /* every bit of 1.6 and 1.7 */
#define QARM_F_ALL_1_8 0x7fffffu                 /* every bit of 1.8; bits 23-31 are reserved */

/* 8. Profiles */
#define QARM_PROFILE_CORE QARM_F_CAPS
#define QARM_PROFILE_ORACLE (QARM_F_SEARCH | QARM_F_MIN | QARM_F_COUNT | QARM_F_AMPEST | QARM_F_PERIOD | \
                             QARM_F_SIMON | QARM_F_BV | QARM_F_COLLISION)
#define QARM_PROFILE_VARIATIONAL (QARM_F_VQE | QARM_F_VSAMPLE)
#define QARM_PROFILE_CIRCUIT (QARM_F_CIRC | QARM_F_RAND)
#define QARM_PROFILE_ASYNC QARM_F_ASYNC
#define QARM_PROFILE_DYNAMICS QARM_F_EVOLVE        /* 1.1 */
#define QARM_PROFILE_OPEN QARM_F_LINDBLAD          /* 1.2: open-system dynamics */
#define QARM_PROFILE_DYNAMIC QARM_F_DCIRC          /* 1.3: dynamic circuits */
#define QARM_PROFILE_PARITY QARM_F_PARITY          /* 1.4: classical parity inside a shot */
#define QARM_PROFILE_TABLE QARM_F_TABLE            /* 1.5: oracles given by a table of values */
#define QARM_PROFILE_GATES QARM_F_GATES            /* 1.6: two-qubit rotations, multi-controlled gates, barriers */
#define QARM_PROFILE_PROGRAM QARM_F_XCIRC          /* 1.6: parameters, points, blocks, negated conditions */
#define QARM_PROFILE_WIDE QARM_F_WIDE              /* 1.6: up to 256 qubits and classical bits */
#define QARM_PROFILE_ALGORITHMS QARM_F_ALGO       /* 1.8: phase estimation, block encodings, quantum walks */

/* ---------------------------------------------------------------- 5.2 Pauli operators and Hamiltonians */
/* P(x, z) = i^popcount(x & z) X^x Z^z: on qubit q, I X Z Y for (x_q, z_q) = 00 10 01 11; H = constant + sum c P */
typedef struct { uint64_t x, z; double c; } qarm_pauli;                                            /* 24 bytes */
typedef struct { uint32_t qubits, terms; double constant; const qarm_pauli *t; } qarm_hamiltonian;  /* 24 */

/* ---------------------------------------------------------------- 5.3 Ansatz tables */
/* |init>, then the operations in order; RY, RZ: exp(-i a G/2), a Pauli rotation: exp(-i a P), a = scale theta[param] */
enum { QARM_X = 1, QARM_H, QARM_CX, QARM_CZ, QARM_RY, QARM_RZ, QARM_PAULI_ROT };
typedef struct { uint8_t kind, q0, q1, param; uint32_t reserved; double scale; uint64_t x, z; } qarm_op;   /* 32 */
typedef struct { uint32_t qubits, params, ops, reserved; uint64_t init; const qarm_op *op; } qarm_ansatz; /* 32 */

/* ---------------------------------------------------------------- 5.4 Circuit tables */
/* from |0..0>, every qubit measured at the end; CX, CZ: q0 control; CCX: q0, q1 controls, q2 target */
enum { QARM_G_X = 1, QARM_G_Y, QARM_G_Z, QARM_G_H, QARM_G_S, QARM_G_SDG, QARM_G_T, QARM_G_TDG, QARM_G_SX, QARM_G_RX,
       QARM_G_RY, QARM_G_RZ, QARM_G_CX, QARM_G_CZ, QARM_G_SWAP, QARM_G_CCX, QARM_G_LAST = QARM_G_CCX };
typedef struct { uint8_t kind, q0, q1, q2; uint32_t reserved; double angle; } qarm_gate;            /* 16 */
typedef struct { uint32_t qubits, gates; const qarm_gate *g; } qarm_circuit;                         /* 16 */

/* ---------------------------------------------------------------- 5.9 Dynamic circuits (1.3) */
/* from |0..0> and clbits 0, the gates in order; nothing is measured but by MEASURE; the outcome of a shot is the
 * classical register (bit k = clbit k). MEASURE: qubit q0 in the Z basis into clbit q1 (the qubit keeps the state
 * it collapsed to); RESET: qubit q0 to |0>. qarm_gate.reserved is the condition: 0, always; QARM_IF(lo, n, v):
 * when clbits lo .. lo + n - 1, read as an n-bit number (clbit lo the lowest bit), equal v. 1 <= n <= 8.
 * PARITY (1.4, QARM_F_PARITY): clbit q0 = the XOR of the clbits in m << q1, m = angle (an integer, 1 <= m < 2^53),
 * all read before q0 is written; q2 = 0. QARM_PARITY(dst, shift, m, cond) is the gate. */
enum { QARM_G_MEASURE = 17, QARM_G_RESET = 18, QARM_G_PARITY = 19 /* 1.4 */, QARM_G_DLAST = QARM_G_PARITY };
#define QARM_PARITY(dst, shift, m, cond) {QARM_G_PARITY, (uint8_t)(dst), (uint8_t)(shift), 0, (cond), (double)(m)}
#define QARM_PARITY_MAX_MASK 9007199254740991.0  /* 2^53 - 1: every m an exact double */
#define QARM_IF(lo, n, v) (0x80000000u | ((uint32_t)(n) - 1u) << 24 | ((uint32_t)(v) & 0xffu) << 8 | (uint32_t)(lo))
#define QARM_IF_BIT(b, v) QARM_IF(b, 1, v)
#define QARM_IF_NOT(lo, n, v) (QARM_IF(lo, n, v) | 0x40000000u)   /* 1.6: when the bits do NOT equal v (an else) */
#define QARM_COND_LO(c) ((c) & 0xffu)            /* 1.6: up to 255 in a wide table; below 64 otherwise */
#define QARM_COND_N(c) ((((c) >> 24) & 7u) + 1u)
#define QARM_COND_V(c) (((c) >> 8) & 0xffu)
#define QARM_COND_NOT(c) (((c) >> 30) & 1u)     /* 1.6 */
#define QARM_COND_VALID(c) ((c) == 0 || (((c) & 0x38ff0000u) == 0 && ((c) >> 31)))   /* the bits it may set (1.6) */
typedef struct { uint32_t qubits, gates, clbits, flags; const qarm_gate *g; } qarm_dcircuit;   /* 24; flags 5.11 */

/* ---------------------------------------------------------------- 5.10 Table oracles (1.5) */
/* A classical function f: {0 .. 2^in_bits - 1} -> {0 .. 2^out_bits - 1}, given by its values f[0 .. 2^in_bits - 1].
 * In a QCIRC or QDCIRC table (QARM_F_TABLE), the 8 bytes of a gate's angle hold the address of a qarm_table:
 *   ORACLE: |x>|y> -> |x>|y XOR f(x)>, x on qubits q0 .. q0 + in_bits - 1 (q0 its lowest bit), y on qubits
 *           q1 .. q1 + out_bits - 1; the two registers do not overlap; q2 = 0.
 *   PHASE:  |x> -> (-1)^f(x) |x>, x as for ORACLE; out_bits = 1; q1 = q2 = 0.
 * 1 <= in_bits <= 24, 1 <= out_bits <= 64, every value below 2^out_bits. reserved: 0 in QCIRC, a condition in QDCIRC. */
enum { QARM_G_ORACLE = 20, QARM_G_PHASE = 21 };
typedef struct { uint32_t in_bits, out_bits; const uint64_t *f; } qarm_table;                       /* 16 */
#define QARM_TABLE_MAX_IN 24
static inline qarm_gate qarm_table_gate(int kind, unsigned x, unsigned y, const qarm_table *t)
{
    qarm_gate g = {(uint8_t)kind, (uint8_t)x, (uint8_t)(kind == QARM_G_ORACLE ? y : 0), 0, 0, 0};
    memcpy(&g.angle, &t, sizeof t);              /* the address's bytes; the rest of angle stays 0 */
    return g;
}
static inline const qarm_table *qarm_gate_table(const qarm_gate *g)
{
    const qarm_table *t;
    memcpy(&t, &g->angle, sizeof t);
    return t;
}

/* ---------------------------------------------------------------- 5.11 Gates, parameters, blocks, wide circuits (1.6) */
/* QARM_F_GATES, in QCIRC and QDCIRC tables; exact matrices (a global phase matters under a CALL's control):
 *   RZZ:     exp(-i angle Z(q0) Z(q1) / 2); q2 = 0
 *   CP:      diag(1, 1, 1, e^(i angle)) on q0, q1 (control q0, target q1; symmetric); q2 = 0
 *   CRZ:     RZ(angle) on q1 when q0 is 1; q2 = 0
 *   MCX/MCZ: X/Z on q0 when every qubit in m << q1 is 1, m = angle (an integer, 1 <= m < 2^53); q0 not one of them;
 *            q2 = 0. QARM_MCX(target, shift, m, cond), QARM_MCZ(...)
 *   BARRIER: no operation; nothing is moved, merged or cancelled across it on a device. q0 = q1 = q2 = 0, angle 0 */
enum { QARM_G_RZZ = 22, QARM_G_CP, QARM_G_CRZ, QARM_G_MCX, QARM_G_MCZ, QARM_G_CALL, QARM_G_BARRIER, QARM_G_QPHASE,
       QARM_G_XLAST = QARM_G_QPHASE };
#define QARM_MCX(t, shift, m, cond) {QARM_G_MCX, (uint8_t)(t), (uint8_t)(shift), 0, (cond), (double)(m)}
#define QARM_MCZ(t, shift, m, cond) {QARM_G_MCZ, (uint8_t)(t), (uint8_t)(shift), 0, (cond), (double)(m)}
#define QARM_BARRIER {QARM_G_BARRIER, 0, 0, 0, 0, 0}
/* QARM_F_XCIRC: flags QARM_DC_EXT: the table is a qarm_xcircuit, whose first 24 bytes are a qarm_dcircuit's.
 *   - points rows of params doubles in theta: the circuit runs shots times for each row (one job on a device);
 *   - a parameterized gate: kind | QARM_G_PARAM, kind RX, RY, RZ, RZZ, CP, CRZ or QPHASE: its angle is
 *     angle * theta[k] of the row, k = q2 | bits 16-23 of reserved << 8 (QARM_PGATE builds it, QARM_GATE_PARAM
 *     reads it);
 *   - blocks b[0 .. blocks - 1]: gate tables of unitary gates (no MEASURE, RESET, PARITY or condition), that CALL
 *     applies: CALL(block q0) r = angle times (an integer, 1 <= r <= 2^31), inverted with QARM_CALL_INV in q2
 *     (QADJOINT), controlled by qubit q1 with QARM_CALL_CTRL (QCONTROL; q1 0 otherwise; the block must not use that
 *     qubit). Block i may CALL only blocks above i. QARM_CALL(block, r, mods, control, cond) builds it;
 *     QARM_QCONTROL(block, c, cond) and QARM_QADJOINT(block, cond) are the two modifiers alone;
 *   - QPHASE (kind 29): |x> -> e^(i angle f(x)) |x>, x on qubits q0 .. q0 + in_bits - 1, f the table t[q1] (its
 *     values as unsigned integers); q2 = 0. QARM_QPHASE(x, table, theta, cond) builds it.
 * flags QARM_DC_WIDE (QARM_F_WIDE): 1 to 256 qubits and classical bits; a shot's outcome is (clbits + 63) / 64 words.
 * The outcomes: out[(point * shots + shot) * words + word]. QARM_IF_NOT (QARM_F_XCIRC) in any QDCIRC table. */
#define QARM_G_PARAM 0x80u
enum { QARM_DC_EXT = 1, QARM_DC_WIDE = 2 };
enum { QARM_CALL_INV = 1, QARM_CALL_CTRL = 2 };
#define QARM_PGATE(kind, q0, q1, k, scale, cond) {(uint8_t)((kind) | QARM_G_PARAM), (uint8_t)(q0), (uint8_t)(q1), \
    (uint8_t)((k) & 0xffu), (uint32_t)(cond) | ((uint32_t)(k) >> 8 & 0xffu) << 16, (double)(scale)}
#define QARM_GATE_PARAM(g) ((uint32_t)(g)->q2 | ((g)->reserved >> 8 & 0xff00u))
#define QARM_GATE_COND(g) (((g)->kind & QARM_G_PARAM) ? (g)->reserved & ~0x00ff0000u : (g)->reserved)
#define QARM_CALL(block, r, mods, ctl, cond) {QARM_G_CALL, (uint8_t)(block), (uint8_t)(ctl), (uint8_t)(mods), (cond), \
    (double)(r)}
#define QARM_QCONTROL(block, c, cond) QARM_CALL(block, 1, QARM_CALL_CTRL, c, cond)
#define QARM_QADJOINT(block, cond) QARM_CALL(block, 1, QARM_CALL_INV, 0, cond)
#define QARM_QPHASE(x, table, theta, cond) {QARM_G_QPHASE, (uint8_t)(x), (uint8_t)(table), 0, (cond), (double)(theta)}
typedef struct { uint32_t gates, reserved; const qarm_gate *g; } qarm_block;                          /* 16 */
typedef struct {
    uint32_t qubits, gates, clbits, flags;       /* as qarm_dcircuit; flags has QARM_DC_EXT */
    const qarm_gate *g;
    uint32_t params, points;                     /* theta: points rows of params doubles; 1 <= points <= 4096 */
    const double *theta;
    uint32_t blocks, tables;                     /* blocks <= 256, tables <= 256 */
    const qarm_block *b;
    const qarm_table *t;                         /* QPHASE's functions */
} qarm_xcircuit;                                                                                      /* 64 */
#define QARM_XC_MAX_POINTS 4096
#define QARM_XC_MAX_PARAMS 65536
#define QARM_XC_MAX_REPEAT 2147483648.0          /* 2^31 */
#define QARM_WIDE_MAX 256
/* the words of one shot's outcome, and the outcomes' words, of a QDCIRC table (its flags read first) */
static inline uint32_t qarm_dc_words(const qarm_dcircuit *c)
{
    return (c->flags & QARM_DC_WIDE) ? (c->clbits + 63) / 64 : 1;
}
static inline uint64_t qarm_dc_out_words(const qarm_dcircuit *c, int shots)
{
    uint64_t points = (c->flags & QARM_DC_EXT) ? ((const qarm_xcircuit *)(const void *)c)->points : 1;
    return points * (uint64_t)(shots > 0 ? shots : 0) * qarm_dc_words(c);
}

/* ---------------------------------------------------------------- 5.12 Algorithms (1.8) */
/* QARM_F_ALGO, in QDCIRC programs (flags QARM_DC_EXT). Each is unitary: allowed in blocks, under QCONTROL and
 * QADJOINT, and with a condition in the main table.
 *   QPE (kind 30): phase estimation of block q0 on the b = q2 counting qubits q1 .. q1 + b - 1 (1 <= b <= 31):
 *       H on each, block q0 applied 2^j times controlled by qubit q1 + j, then the inverse QFT, so that an
 *       eigenvector with eigenvalue e^(2 pi i phi) leaves y = phi 2^b in the counting register (bit j on q1 + j).
 *       angle 0. The counting qubits are not the block's. QARM_QPE(block, lo, bits, cond)
 *   QLCU (kind 31; flags QARM_DC_ALGO): the block encoding of H = h[q2] (5.2) by linear combination of unitaries:
 *       PREP^dagger SELECT PREP on a ancillas q0 .. q0 + a - 1 and the system q1 .. q1 + h.qubits - 1, so that
 *       (<0|_anc (x) I) U (|0>_anc (x) I) = H / lambda, lambda = sum |c_k| + |constant|, a = the bits of L - 1
 *       (at least 1), L = terms (+ 1 for a constant term, index terms). angle 0. QARM_QLCU(anc, sys, h, cond)
 *   QWALK (kind 32; flags QARM_DC_ALGO): the continuous-time quantum walk of the graph w[q1] on its vertices
 *       q0 .. q0 + vertices - 1 (vertex v on qubit q0 + v) for time t = angle: H = sum_edges w (X_i X_j + Y_i Y_j) / 2,
 *       by the walk's steps of a product formula of order 1 or 2. q2 = 0; parameterized: t = angle * theta[k].
 *       QARM_QWALK(lo, walk, t, cond)
 * flags QARM_DC_ALGO (4, with QARM_DC_EXT): the table is a qarm_acircuit, whose first 64 bytes are a qarm_xcircuit's. */
enum { QARM_G_QPE = 30, QARM_G_QLCU, QARM_G_QWALK, QARM_G_ALAST = QARM_G_QWALK };
enum { QARM_DC_ALGO = 4 };
#define QARM_QPE(block, lo, bits, cond) {QARM_G_QPE, (uint8_t)(block), (uint8_t)(lo), (uint8_t)(bits), (cond), 0}
#define QARM_QLCU(anc, sys, h, cond) {QARM_G_QLCU, (uint8_t)(anc), (uint8_t)(sys), (uint8_t)(h), (cond), 0}
#define QARM_QWALK(lo, walk, t, cond) {QARM_G_QWALK, (uint8_t)(lo), (uint8_t)(walk), 0, (cond), (double)(t)}
typedef struct { uint32_t i, j; double w; } qarm_edge;                                               /* 16 */
typedef struct {
    uint32_t vertices, edges;                    /* 2 <= vertices <= 256; 1 <= edges <= 65536; i != j < vertices */
    uint32_t steps, order;                       /* 1 <= steps <= 65536; order 1 (Lie-Trotter) or 2 (Strang) */
    const qarm_edge *e;                          /* each weight finite */
} qarm_walk;                                                                                         /* 24 */
typedef struct {
    qarm_xcircuit x;                             /* x.flags has QARM_DC_EXT and QARM_DC_ALGO */
    uint32_t hams, walks;                        /* <= 256 each */
    const qarm_hamiltonian *h;                   /* QLCU's operators: 1 <= terms <= 256, lambda > 0 */
    const qarm_walk *w;                          /* QWALK's graphs */
} qarm_acircuit;                                                                                     /* 88 */
#define QARM_LCU_MAX_TERMS 256
#define QARM_WALK_MAX_EDGES 65536
#define QARM_WALK_MAX_STEPS 65536

/* ---------------------------------------------------------------- 5.7 Time evolution (1.1) */
/* <init| exp(iHt) O exp(-iHt) |init> for k times t; the method: the runtime's choice, exact, a product formula of
 * order 1, 2, 4 or 6 (Lie-Trotter, Strang, Suzuki), or qDRIFT */
enum { QARM_EV_AUTO = 0, QARM_EV_EXACT, QARM_EV_PRODUCT, QARM_EV_QDRIFT };
typedef struct {
    const qarm_hamiltonian *h;                   /* H, the generator */
    const qarm_hamiltonian *o;                   /* O, the observable; o->qubits == h->qubits */
    const double *t;                             /* the k times */
    uint32_t k, method;                          /* 1 <= k <= 4096; QARM_EV_* */
    uint32_t order, shots;                       /* PRODUCT: 1, 2, 4, 6 or 0 (the runtime's); otherwise 0. shots: per
                                                    time on a measured backend, sequences for qDRIFT; 0: default */
    uint64_t init;                               /* the initial basis state */
    double eps;                                  /* the accuracy asked for (D0 <= eps); 0: 1e-3 */
    uint32_t steps, reserved;                    /* 0: the fewest that meet eps; otherwise exactly these (eps unused) */
} qarm_evolution;                                                                                    /* 64 */

/* ---------------------------------------------------------------- 5.8 Open-system evolution (1.2) */
/* Tr(O rho(t)) for k times t >= 0, rho(0) = |init><init|, under the Lindblad equation with Pauli jump operators:
 *   d rho / dt = -i [H, rho] + sum_k gamma_k (P_k rho P_k - rho)
 * e as for QEVOLVE (method AUTO, EXACT or PRODUCT of order 1 or 2; shots: trajectories when the runtime samples) */
typedef struct {
    qarm_evolution e;
    const qarm_hamiltonian *jumps;               /* the P_k with c = gamma_k >= 0; same qubits; constant 0 */
} qarm_lindblad;                                                                                     /* 72 */

/* ---------------------------------------------------------------- 5.6 Capabilities */
enum { QARM_CAPS_HARDWARE = 1, QARM_CAPS_MEASURED = 2, QARM_CAPS_ASYNC = 4 };
typedef struct { uint32_t version, features, qubits, flags; char backend[48]; } qarm_capabilities;   /* 64 */

/* ---------------------------------------------------------------- 6.5 Asynchronous execution */
typedef struct { uint32_t opcode, state; uint64_t x[6]; double d[2]; uint64_t ticket; } qarm_request;  /* 80 */

/* the layouts' sizes on 64-bit targets (the ISA's): a compile-time check in C99 */
#if UINTPTR_MAX == 0xFFFFFFFFFFFFFFFFu
#define QARM_ISA_SIZE(t, n) typedef char qarm_isa_size_##t[(sizeof(t) == (n)) ? 1 : -1]
QARM_ISA_SIZE(qarm_pauli, 24);
QARM_ISA_SIZE(qarm_hamiltonian, 24);
QARM_ISA_SIZE(qarm_op, 32);
QARM_ISA_SIZE(qarm_ansatz, 32);
QARM_ISA_SIZE(qarm_gate, 16);
QARM_ISA_SIZE(qarm_circuit, 16);
QARM_ISA_SIZE(qarm_dcircuit, 24);
QARM_ISA_SIZE(qarm_table, 16);
QARM_ISA_SIZE(qarm_block, 16);
QARM_ISA_SIZE(qarm_xcircuit, 64);
QARM_ISA_SIZE(qarm_edge, 16);
QARM_ISA_SIZE(qarm_walk, 24);
QARM_ISA_SIZE(qarm_acircuit, 88);
QARM_ISA_SIZE(qarm_capabilities, 64);
QARM_ISA_SIZE(qarm_evolution, 64);
QARM_ISA_SIZE(qarm_lindblad, 72);
QARM_ISA_SIZE(qarm_request, 80);
#undef QARM_ISA_SIZE
#endif

#endif
