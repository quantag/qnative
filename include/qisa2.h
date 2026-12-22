/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QISA 2.0, draft: the text and its entries. One table format, five kinds of entry, a numbered vocabulary whose
 * words expand into the letters R(P, t) = exp(-i t P) and M(P). The specification is docs/qisa2_draft.md, the
 * reference runtime runtime/qisa2/qisa2.py. A draft: the layouts may change. */
#ifndef QISA2_H
#define QISA2_H
#include <stdint.h>

#define QISA_VERSION 2          /* what QAVAIL answers */
#define QISA_PACKET_FORMAT 3    /* V in word 2 of a packet; 1.x packets carry 2 */

/* The packet: the eight 32-bit words of 1.x behind the same branch over them, with V = 3 in word 2
 * (QISA_PACKET_FORMAT << 24 | opcode << 16). The operand registers X0..X5, D0, D1 and the status in W0 (0 the CPU's
 * own path, 1 executed, 2 refused or the defined negative result) are those of 1.x.
 *   QAVAIL   W0 = 1, W1 = QISA_VERSION, W2 = the QISA_F_ bits
 *   QCAPS    X1 = a qarm_capabilities to fill
 *   QRUN     X1 = a qisa_text, W2 = the row of parameters, W3 = shots, X4 = shots words of 64 bits: the classical
 *            bits of each run
 *   QMEAN    X1 = a qisa_text, W2 = the row, W3 = the word that holds the observable, W4 = shots (0: the backend's
 *            own), X5 = 0, or room for the gradient: D0 = the mean, D1 = its standard error (0: exact), and at X5
 *            params doubles, d mean / d theta[row][p]
 *   QCOST    X1 = a qisa_text, W2 = the row, X3 = a qisa_cost to fill: the text as the backend would run it
 *   QSUBMIT, QPOLL, QWAIT   X1 = a request of 80 bytes (the qarm_request of 1.x) whose opcode is a 2.0 opcode
 *   QEVOLVE  the operands and results of the 1.x instruction
 *   the tasks: the operands and results of their 1.x instructions; each quantum step is a text on QRUN
 * An oracle of a text with lift QISA_LIFT_CODE gives in f the address of the function in the program, int f(int);
 * the runtime lifts it from the machine code. */
enum { QISA_OPC_QAVAIL = 0x01, QISA_OPC_QCAPS, QISA_OPC_QRUN, QISA_OPC_QMEAN, QISA_OPC_QCOST, QISA_OPC_QSUBMIT,
       QISA_OPC_QPOLL, QISA_OPC_QWAIT,
       QISA_OPC_QSEARCH = 0x10, QISA_OPC_QMIN, QISA_OPC_QCOUNT, QISA_OPC_QAMPEST, QISA_OPC_QPERIOD, QISA_OPC_QSIMON,
       QISA_OPC_QBV, QISA_OPC_QCOLLISION, QISA_OPC_QEVOLVE };
enum { QISA_F_RUN = 1, QISA_F_MEAN = 2, QISA_F_TASKS = 4, QISA_F_TABLES = 8 /* oracles by table, in every form */,
       QISA_F_LIFT = 16 /* oracles lifted from the program's machine code */, QISA_F_COST = 32,
       QISA_F_GRAD = 64 /* QMEAN gives the gradient */ };

enum { QISA_R = 1, QISA_M, QISA_O, QISA_W, QISA_IF };                      /* kinds of entry */
#define QISA_CTRL  0x01         /* the entry runs where qubit c is 1 */
#define QISA_INV   0x02         /* W, O: the inverse */
#define QISA_PARAM 0x04         /* R: the angle is t * theta[row][p] */
#define QISA_NOT   0x08         /* IF: negated */
#define QISA_FORM  0x30
#define QISA_PHASE 0x10         /* O: |x> -> e^(-i t f(x)) |x> */
#define QISA_BIT   0x20         /* O: |x, y> -> |x, y xor f(x)> */
#define QISA_ANGLE 0x30         /* O: the qubit of z turns by exp(-i t f(x) Y / 2) */
#define QISA_EQ     0x10        /* IF: the classical bits of mask x equal the bits of z */
#define QISA_PARITY 0x20        /* IF: the parity of the bits of x equals bit 0 of z */
#define QISA_RULE   0x30        /* IF: oracle p, called on the CPU with the bits of x, returns 1 */
#define QISA_STD   0x40         /* W: n is a word of the vocabulary; without it, a local word of the text */

enum { QISA_LIFT_CODE = 1, QISA_LIFT_TABLE };

enum {                          /* the standard vocabulary */
    QISA_X = 1, QISA_Y, QISA_Z, QISA_H, QISA_S, QISA_T, QISA_SX, QISA_P, QISA_SWAP, QISA_MCX, QISA_MCZ,
    QISA_SPREAD, QISA_ZERO_MARK, QISA_REFLECT, QISA_QFT, QISA_IQFT, QISA_EVOLVE, QISA_QPE, QISA_LCU,
    QISA_READ = 32, QISA_RESET
};

typedef struct {
    uint8_t  kind;    /* QISA_R ... QISA_IF                                                    */
    uint8_t  flags;
    uint16_t n;       /* M: classical bit. O: oracle. W: word. IF: entries in the body         */
    uint16_t c;       /* the control qubit, with QISA_CTRL                                     */
    uint16_t p;       /* the parameter, with QISA_PARAM; W: a word argument; READ: first bit   */
    double   t;       /* R: the angle. O, W: a number argument (a local word: its power)       */
    uint64_t x, z;    /* R, M: the Pauli string. O, W: registers. IF: bits and values          */
} qisa_entry;                                                                      /* 32 bytes */

typedef struct { uint32_t entries, reserved; const qisa_entry *e; } qisa_word;
typedef struct { const void *f; uint32_t in_bits, out_bits, lift, reserved; } qisa_oracle;

/* The lift from machine code, as the runtime that lifted it hands it on: f of the oracle points to a qisa_code, the
 * function as a reversible circuit of X, CX, CCX and Z on qubit numbers of its own. Its input is on the qubits
 * first .. first + in_bits - 1; in bit form its value comes on out_first .. out_first + out_bits - 1; every other
 * qubit is work: it starts at 0 and the circuit gives it back at 0. In phase form the Z gates carry the sign
 * (-1)^f(x). The O entry reads as for every oracle, x the input and z the output: the work qubits are the
 * runtime's, above the text's own. */
enum { QISA_CODE_X, QISA_CODE_CX, QISA_CODE_CCX, QISA_CODE_Z };
typedef struct { uint32_t op, a, b, c; } qisa_code_gate;                           /* 16 bytes */
typedef struct { uint32_t qubits, first, out_first, gates; const qisa_code_gate *g; } qisa_code;

typedef struct {
    uint32_t qubits, clbits, words, oracles, params, points, mask_words, reserved;
    const qisa_word   *w;        /* w[0] is the main text                        */
    const qisa_oracle *o;
    const double      *theta;    /* points rows of params doubles                */
    const uint64_t    *masks;    /* with mask_words > 1                          */
} qisa_text;

/* QCOST: the text as this runtime would run it on its backend now, without a run */
typedef struct { uint32_t entries, gates, two_qubit, tables, qubits, clbits, dynamic, reserved; } qisa_cost;      /* 32 bytes */

typedef char qisa_entry_is_32_bytes[sizeof(qisa_entry) == 32 ? 1 : -1];
#endif
