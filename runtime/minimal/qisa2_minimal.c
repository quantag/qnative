/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * A minimal runtime for the QISA 2.0 draft (docs/qisa2_draft.md), as a QEMU plugin in one file. It executes the
 * packets with format 3 of an ordinary AArch64, x86-64 or RV64 program:
 *
 *   QAVAIL  W0 = 1, W1 = 2, W2 = QISA_F_RUN | QISA_F_MEAN | QISA_F_TABLES
 *   QCAPS   the 64 bytes of qarm_capabilities
 *   QRUN    the text read from the program's memory and executed letter by letter (qisa2_letters.h)
 *   QMEAN   the mean of the observable, exact: D0, and D1 = 0; with X5 set (the gradient) it is refused
 *   any other opcode: W0 stays 0, so the program takes its own path
 *
 * An oracle is taken by its table. It needs include/qisa2.h, include/qarm_isa.h and qisa2_letters.h:
 *   cmake -S runtime/minimal -B build/minimal -DQEMU_PLUGIN_INCLUDE=<dir of qemu-plugin.h> && cmake --build build/minimal
 *   qemu-aarch64 -plugin build/minimal/libqisa2-minimal.so ./program          (or qemu-x86_64, qemu-riscv64) */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <qemu-plugin.h>
#include "qarm_isa.h"
#include "qisa2_letters.h"

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

/* ---------------------------------------------------------------- the registers: X0..X5, D0, D1 */
static struct qemu_plugin_register *reg_x[6], *reg_d[2];
static int x86, rv;

static uint64_t x(int n)
{
    g_autoptr(GByteArray) b = g_byte_array_new();
    uint64_t v = 0;
    if (qemu_plugin_read_register(reg_x[n], b) >= 8) memcpy(&v, b->data, 8);
    return v;
}

static void set_x(int n, uint64_t v)
{
    g_autoptr(GByteArray) b = g_byte_array_new();
    g_byte_array_append(b, (const guint8 *)&v, 8);
    qemu_plugin_write_register(reg_x[n], b);
}

static void set_d(int n, double v)               /* a double in the low 8 bytes of the vector register, the rest 0 */
{
    g_autoptr(GByteArray) b = g_byte_array_new();
    int size = qemu_plugin_read_register(reg_d[n], b);
    if (size < 8) return;
    memset(b->data, 0, (size_t)size);
    memcpy(b->data, &v, 8);
    qemu_plugin_write_register(reg_d[n], b);
}

/* ---------------------------------------------------------------- the program's memory */
static int rd(uint64_t addr, void *out, size_t n)
{
    g_autoptr(GByteArray) b = g_byte_array_new();
    if (!n) return 1;
    if (!qemu_plugin_read_memory_vaddr(addr, b, n) || b->len < n) return 0;
    memcpy(out, b->data, n);
    return 1;
}

static int wr(uint64_t addr, const void *in, size_t n)
{
    GByteArray b = {(guint8 *)in, (guint)n};
    return qemu_plugin_write_memory_vaddr(addr, &b);
}

/* the text at addr, copied with its words, tables and parameters; every block is in mem, freed by the caller */
static int text_from(uint64_t addr, qisa_text *t, GPtrArray *mem)
{
    struct { uint32_t qubits, clbits, words, oracles, params, points, mask_words, reserved; uint64_t w, o, theta, masks; } g;
    if (!rd(addr, &g, sizeof g) || g.words < 1 || g.words > 4096 || g.oracles > 256 || (uint64_t)g.params * g.points > 1u << 20) return 0;
    qisa_word *w = g_new0(qisa_word, g.words);
    qisa_oracle *o = g_new0(qisa_oracle, g.oracles + 1);
    double *theta = g_new0(double, (size_t)g.params * g.points + 1);
    g_ptr_array_add(mem, w); g_ptr_array_add(mem, o); g_ptr_array_add(mem, theta);
    uint64_t entries = 0;
    for (uint32_t i = 0; i < g.words; i++) {
        struct { uint32_t entries, reserved; uint64_t e; } gw;
        if (!rd(g.w + sizeof gw * i, &gw, sizeof gw) || (entries += gw.entries) > 1u << 20) return 0;
        qisa_entry *e = g_new0(qisa_entry, gw.entries + 1);
        g_ptr_array_add(mem, e);
        if (!rd(gw.e, e, sizeof *e * gw.entries)) return 0;
        w[i].entries = gw.entries; w[i].e = e;
    }
    for (uint32_t i = 0; i < g.oracles; i++) {
        struct { uint64_t f; uint32_t in_bits, out_bits, lift, reserved; } go;
        if (!rd(g.o + sizeof go * i, &go, sizeof go)) return 0;
        o[i].in_bits = go.in_bits; o[i].out_bits = go.out_bits; o[i].lift = go.lift;
        if (go.lift != QISA_LIFT_TABLE || go.in_bits < 1 || go.in_bits > QISA2_LETTERS_QUBITS) continue;   /* f stays NULL: refused when used */
        uint64_t *f = g_new(uint64_t, (size_t)1 << go.in_bits);
        g_ptr_array_add(mem, f);
        if (!rd(go.f, f, sizeof *f << go.in_bits)) return 0;
        o[i].f = f;
    }
    if (!rd(g.theta, theta, sizeof *theta * (size_t)g.params * g.points)) return 0;
    *t = (qisa_text){g.qubits, g.clbits, g.words, g.oracles, g.params, g.points, g.mask_words, 0, w, o, theta, NULL};
    return 1;
}

/* ---------------------------------------------------------------- the instructions */
static uint64_t seed = 0x9E3779B97F4A7C15ULL;
#define MAX_SHOTS (1 << 20)

static void refused(const char *what, const char *why) { fprintf(stderr, "[qisa2-minimal: %s refused: %s]\n", what, why ? why : "unreadable memory"); }

static int qrun(void)                            /* X1 = the text, W2 = the row, W3 = shots, X4 = the results */
{
    uint32_t shots = (uint32_t)x(3);
    qisa_text t;
    const char *why = NULL;
    if (shots < 1 || shots > MAX_SHOTS) { refused("QRUN", "the shots"); return 2; }
    GPtrArray *mem = g_ptr_array_new_with_free_func(g_free);
    uint64_t *out = g_new0(uint64_t, shots);
    int rc = text_from(x(1), &t, mem) ? qisa2_letters_run(&t, (uint32_t)x(2), (int)shots, out, &seed, &why) : 2;
    if (rc == 1 && !wr(x(4), out, sizeof *out * shots)) rc = 2;
    if (rc != 1) refused("QRUN", why);
    g_free(out);
    g_ptr_array_free(mem, TRUE);
    return rc;
}

static int qmean(void)                           /* X1 = the text, W2 = the row, W3 = the word of the observable */
{
    qisa_text t;
    const char *why = NULL;
    double mean = 0;
    if (x(5)) { refused("QMEAN", "this runtime gives the mean alone"); return 2; }
    GPtrArray *mem = g_ptr_array_new_with_free_func(g_free);
    int rc = text_from(x(1), &t, mem) ? qisa2_letters_mean(&t, (uint32_t)x(2), (uint32_t)x(3), &mean, &why) : 2;
    if (rc == 1) { set_d(0, mean); set_d(1, 0); }
    else refused("QMEAN", why);
    g_ptr_array_free(mem, TRUE);
    return rc;
}

static int qcaps(void)                           /* X1 = qarm_capabilities * */
{
    qarm_capabilities c = {QISA_VERSION, QISA_F_RUN | QISA_F_MEAN | QISA_F_TABLES, QISA2_LETTERS_QUBITS, 0, ""};
    snprintf(c.backend, sizeof c.backend, "qisa2-minimal: a %d-qubit state vector", QISA2_LETTERS_QUBITS);
    return wr(x(1), &c, sizeof c) ? 1 : 2;
}

/* ---------------------------------------------------------------- recognize and execute a packet */
static void packet(unsigned int vcpu, void *udata)
{
    (void)vcpu;
    uint64_t pc = (uint64_t)(uintptr_t)udata;
    uint32_t w[2];
    if (!rd(pc + 4, w, sizeof w) || w[0] != QARM_ISA_MAGIC) return;      /* an ordinary jump */
    if (w[1] >> 24 != QISA_PACKET_FORMAT || (w[1] & 0xFFFF)) return;     /* a 1.x packet, or none: the CPU's path */
    switch (w[1] >> 16 & 0xFF) {
    case QISA_OPC_QAVAIL:
        set_x(0, 1); set_x(1, QISA_VERSION); set_x(2, QISA_F_RUN | QISA_F_MEAN | QISA_F_TABLES);
        break;
    case QISA_OPC_QCAPS: set_x(0, (uint64_t)qcaps()); break;
    case QISA_OPC_QRUN: set_x(0, (uint64_t)qrun()); break;
    case QISA_OPC_QMEAN: set_x(0, (uint64_t)qmean()); break;
    default: break;                              /* W0 stays 0 */
    }
}

static void tb_trans(qemu_plugin_id_t id, struct qemu_plugin_tb *tb)
{
    (void)id;
    for (size_t i = 0; i < qemu_plugin_tb_n_insns(tb); i++) {
        struct qemu_plugin_insn *insn = qemu_plugin_tb_get_insn(tb, i);
        uint32_t word = 0;
        size_t n = qemu_plugin_insn_size(insn);
        int jump = x86 ? n == 2 && qemu_plugin_insn_data(insn, &word, 2) == 2 && word == (QARM_ISA_X64_JUMP & 0xFFFF)
                       : n == 4 && qemu_plugin_insn_data(insn, &word, 4) == 4 && word == (rv ? QARM_ISA_RV_JUMP : QARM_ISA_A64_BRANCH);
        if (jump)                                /* the packet's first instruction: run it before the jump */
            qemu_plugin_register_vcpu_insn_exec_cb(insn, packet, QEMU_PLUGIN_CB_RW_REGS,
                                                   (void *)(uintptr_t)qemu_plugin_insn_vaddr(insn));
    }
}

static void vcpu_init(qemu_plugin_id_t id, unsigned int vcpu)
{
    (void)id; (void)vcpu;
    static const char *a64[8] = {"x0", "x1", "x2", "x3", "x4", "x5", "v0", "v1"},
                      *amd64[8] = {"rax", "rdi", "rsi", "rdx", "rcx", "r8", "xmm0", "xmm1"},
                      *rv64[8] = {"a0", "a1", "a2", "a3", "a4", "a5", "fa0", "fa1"};
    const char **names = x86 ? amd64 : rv ? rv64 : a64;
    g_autoptr(GArray) regs = qemu_plugin_get_registers();
    for (guint i = 0; i < regs->len; i++) {
        qemu_plugin_reg_descriptor *r = &g_array_index(regs, qemu_plugin_reg_descriptor, i);
        for (int k = 0; k < 8; k++)
            if (!strcmp(r->name, names[k])) { if (k < 6) reg_x[k] = r->handle; else reg_d[k - 6] = r->handle; }
        if (!x86 && !rv && !reg_d[0] && !strcmp(r->name, "z0")) reg_d[0] = r->handle;      /* a CPU with SVE */
        if (!x86 && !rv && !reg_d[1] && !strcmp(r->name, "z1")) reg_d[1] = r->handle;
    }
    for (int k = 0; k < 8; k++)
        if (!(k < 6 ? reg_x[k] : reg_d[k - 6])) { fprintf(stderr, "qisa2-minimal: no register %s\n", names[k]); exit(70); }
    if (getenv("QARM_SEED")) seed = strtoull(getenv("QARM_SEED"), NULL, 10);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv)
{
    (void)argc; (void)argv;
    x86 = !strcmp(info->target_name, "x86_64");
    rv = !strcmp(info->target_name, "riscv64");
    if (!x86 && !rv && strcmp(info->target_name, "aarch64")) return -1;
    qemu_plugin_register_vcpu_init_cb(id, vcpu_init);
    qemu_plugin_register_vcpu_tb_trans_cb(id, tb_trans);
    return 0;
}
