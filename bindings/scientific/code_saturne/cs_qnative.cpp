/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Code_Saturne: see cs_qnative.h. The matrix is taken whole as the products A e_j of the unit vectors
 * (any storage Code_Saturne chose), and the system goes to qns_solve. One process: the quantum solver takes the whole
 * system, with at most 32 unknowns. */
#include "base/cs_defs.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>

#include "alge/cs_matrix.h"
#include "alge/cs_sles.h"
#include "base/cs_base.h"
#include "base/cs_log.h"
#include "bft/bft_error.h"
#include "bft/bft_printf.h"

#include "cs_qnative.h"
#include "qnative_scientific.h"

namespace {

struct qnative_context {
    char backend[64];
    int iterations;
    int solves;
};

void setup(void *, const char *, const cs_matrix_t *, int)
{
}

cs_sles_convergence_state_t
solve(void *context, const char *name, const cs_matrix_t *a, int verbosity, double precision, double r_norm,
      int *n_iter, double *residual, const cs_real_t *rhs, cs_real_t *, cs_real_t *vx, size_t, void *)
{
    auto *c = static_cast<qnative_context *>(context);
    const cs_lnum_t n = cs_matrix_get_n_rows(a);
    const cs_lnum_t n_ext = cs_matrix_get_n_columns(a);
    if (cs_glob_n_ranks > 1)
        bft_error(__FILE__, __LINE__, 0, "QNative: %s is solved on %d processes; the quantum solver takes the whole "
                  "system: run the case on one process", name, cs_glob_n_ranks);
    if (cs_matrix_get_diag_block_size(a) != 1)
        bft_error(__FILE__, __LINE__, 0, "QNative: %s has blocks of %d values; the quantum solver takes scalar "
                  "systems", name, (int)cs_matrix_get_diag_block_size(a));
    if (n > QNS_MAX_UNKNOWNS)
        bft_error(__FILE__, __LINE__, 0, "QNative: %s has %d cells; the quantum solver takes up to %d unknowns (5 "
                  "qubits): a mesh of at most %d cells", name, (int)n, QNS_MAX_UNKNOWNS, QNS_MAX_UNKNOWNS);

    std::vector<double> A(n * n), b(rhs, rhs + n), x(n);
    std::vector<cs_real_t> e(n_ext, 0.), col(n_ext, 0.);
    for (cs_lnum_t j = 0; j < n; j++) {                 // A, column by column
        std::fill(e.begin(), e.end(), 0.);
        e[j] = 1.;
        cs_matrix_vector_multiply(a, e.data(), col.data());
        for (cs_lnum_t i = 0; i < n; i++) A[i * n + j] = col[i];
    }
    qns_info info;
    char error[600];
    if (!qns_solve(n, A.data(), b.data(), x.data(), c->backend, c->iterations, &info, error, sizeof error))
        bft_error(__FILE__, __LINE__, 0, "QNative: %s: %s", name, error);
    for (cs_lnum_t i = 0; i < n; i++) vx[i] = x[i];

    // the residual as Code_Saturne's solvers give it: |rhs - A x| / r_norm
    std::vector<cs_real_t> xe(n_ext, 0.), ax(n_ext, 0.);
    std::copy(vx, vx + n, xe.begin());
    cs_matrix_vector_multiply(a, xe.data(), ax.data());
    double r2 = 0;
    for (cs_lnum_t i = 0; i < n; i++) r2 += (rhs[i] - ax[i]) * (rhs[i] - ax[i]);
    *residual = r_norm > 0 ? std::sqrt(r2) / r_norm : std::sqrt(r2);
    *n_iter = 1;
    c->solves++;
    if (verbosity > 0)
        bft_printf("QNative: %s: %d unknowns on %d qubits, %d Pauli terms, %d parameters, %d solve(s), residual %g\n",
                   name, info.unknowns, info.qubits, info.terms, info.parameters, info.solves, *residual);
    return *residual <= precision || r2 == 0 ? CS_SLES_CONVERGED : CS_SLES_MAX_ITERATION;
}

void free_context(void *)
{
}

void log_context(const void *context, cs_log_t log_type)
{
    const auto *c = static_cast<const qnative_context *>(context);
    cs_log_printf(log_type, "  Solver type:                       QNative (VQLS, backend %s)\n"
                  "  Number of solves:                  %d\n", c->backend[0] ? c->backend : "default", c->solves);
}

void destroy(void **context)
{
    delete static_cast<qnative_context *>(*context);
    *context = nullptr;
}

void *copy(const void *context)
{
    return new qnative_context(*static_cast<const qnative_context *>(context));
}

}  // namespace

void
cs_qnative_define(int          f_id,
                  const char  *backend,
                  int          iterations)
{
    static bool named = false;
    if (!named) {
        qns_host("Code_Saturne");
        named = true;
    }
    auto *c = new qnative_context();
    std::snprintf(c->backend, sizeof c->backend, "%s", backend ? backend : "");
    c->iterations = iterations;
    c->solves = 0;
    cs_sles_define(f_id, nullptr, c, "qnative", setup, solve, free_context, log_context, copy, destroy);
}
