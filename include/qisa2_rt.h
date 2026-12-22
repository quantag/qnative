/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QISA 2.0, draft: libqarm's interface for texts (qisa2.h). A program that links the library runs a text on the
 * configured backend (exact, simulator, a device) without a packet. A draft: names and layouts may change. Each
 * function returns -1 on a refusal, with the reason in qarm_lib_last_message(). */
#ifndef QISA2_RT_H
#define QISA2_RT_H
#include "qarm_isa.h"
#include "qarm_rt.h"
#include "qisa2.h"
#ifdef __cplusplus
extern "C" {
#endif

/* QRUN: shots runs of the text at its row of parameters; out[s] = the classical bits of run s. 1 */
QARM_API int qisa_rt_run(const qisa_text *t, uint32_t row, int shots, uint64_t *out);
/* QMEAN: the mean of the observable in word h (a word of plain R entries, R(P, c) for the term c P) in the state
 * the text prepares; shots 0: the backend's own. 1 measured (err: its standard error), 0 exact */
QARM_API int qisa_rt_mean(const qisa_text *t, uint32_t row, uint32_t h, int shots, double *mean, double *err);
/* QMEAN with its gradient: grad[p] = d mean / d theta[row][p] for each of the text's params parameters, by the
 * shift rule, two means for every turn that carries a parameter. grad_err (or NULL): its standard errors on a
 * measured backend. A parameter under a control is refused. The returns of qisa_rt_mean */
QARM_API int qisa_rt_grad(const qisa_text *t, uint32_t row, uint32_t h, int shots, double *mean, double *err, double *grad,
                          double *grad_err);
/* QCOST: the text as the backend would run it now, without a run. 1 */
QARM_API int qisa_rt_cost(const qisa_text *t, uint32_t row, qisa_cost *cost);

#ifdef __cplusplus
}
#endif
#endif
