/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QISA 2.0, draft: a text from a file, executed by qisa2_letters.h on this computer.
 *
 *   cc -O2 -I../../include qisa2_run.c -o qisa2_run -lm
 *   qisa2_run run TEXT.bin SHOTS [ROW]     the classical bits of each run, a line each, in hexadecimal
 *   qisa2_run mean TEXT.bin WORD [ROW]     the mean of the observable in the word
 *
 * TEXT.bin is what write_binary of runtime/qisa2/qisa2.py writes, little-endian: the 32-bit words "QIS2", qubits,
 * clbits, words, oracles, params, points; for each word its number of entries and the entries; for each oracle
 * in_bits, out_bits and its 2^in_bits values of 64 bits; then points rows of params doubles. The seed of the runs
 * is the setting QARM_SEED. Exit code 2: the text is refused, with the reason on standard output. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "qisa2_letters.h"

static void need(int ok) { if (!ok) { fprintf(stderr, "the text file is cut short, or holds an oracle as a circuit\n"); exit(1); } }

static void load(const char *path, qisa_text *t)
{
    FILE *f = fopen(path, "rb");
    uint32_t head[7];
    if (!f) { fprintf(stderr, "cannot read %s\n", path); exit(1); }
    need(fread(head, 4, 7, f) == 7 && head[0] == 0x32534951u && head[3] >= 1 && head[3] <= 4096 && head[4] <= 256);
    *t = (qisa_text){head[1], head[2], head[3], head[4], head[5], head[6], 1, 0, NULL, NULL, NULL, NULL};
    qisa_word *w = calloc(t->words, sizeof *w);
    qisa_oracle *o = calloc(t->oracles + 1, sizeof *o);
    for (uint32_t i = 0; i < t->words; i++) {
        need(fread(&w[i].entries, 4, 1, f) == 1 && w[i].entries <= 1u << 22);
        qisa_entry *e = malloc(sizeof *e * (w[i].entries + 1));
        need(fread(e, sizeof *e, w[i].entries, f) == w[i].entries);
        w[i].e = e;
    }
    for (uint32_t i = 0; i < t->oracles; i++) {
        uint32_t bits[2];
        need(fread(bits, 4, 2, f) == 2 && bits[0] >= 1 && bits[0] <= 24);
        uint64_t *v = malloc(sizeof *v << bits[0]);
        need(fread(v, 8, (size_t)1 << bits[0], f) == (size_t)1 << bits[0]);
        o[i] = (qisa_oracle){v, bits[0], bits[1], QISA_LIFT_TABLE, 0};
    }
    size_t n = (size_t)t->params * t->points;
    double *theta = malloc(sizeof *theta * (n + 1));
    need(fread(theta, 8, n, f) == n);
    fclose(f);
    t->w = w; t->o = o; t->theta = theta;
}

int main(int argc, char **argv)
{
    qisa_text t;
    const char *why = NULL;
    if (argc < 4 || (strcmp(argv[1], "run") && strcmp(argv[1], "mean"))) {
        fprintf(stderr, "usage: qisa2_run run TEXT.bin SHOTS [ROW] | mean TEXT.bin WORD [ROW]\n");
        return 1;
    }
    load(argv[2], &t);
    uint32_t row = argc > 4 ? (uint32_t)atoi(argv[4]) : 0;
    if (!strcmp(argv[1], "mean")) {
        double mean = 0;
        if (qisa2_letters_mean(&t, row, (uint32_t)atoi(argv[3]), &mean, &why) != 1) { printf("refused: %s\n", why); return 2; }
        printf("%.15g\n", mean);
        return 0;
    }
    int shots = atoi(argv[3]);
    uint64_t seed = getenv("QARM_SEED") ? strtoull(getenv("QARM_SEED"), NULL, 10) : 20261222u;
    uint64_t *out = malloc(sizeof *out * (size_t)(shots > 0 ? shots : 1));
    if (qisa2_letters_run(&t, row, shots, out, &seed, &why) != 1) { printf("refused: %s\n", why); return 2; }
    for (int s = 0; s < shots; s++) printf("%llx\n", (unsigned long long)out[s]);
    return 0;
}
