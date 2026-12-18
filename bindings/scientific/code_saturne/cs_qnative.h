/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Code_Saturne: a field's linear systems solved by the quantum linear solver of qnative_scientific.h, for
 * meshes of up to 32 cells. In cs_user_linear_solvers():
 *
 *     cs_qnative_define(cs_field_by_name("temperature")->id, nullptr, 0);         // the backend: $QNATIVE_BACKEND
 *     cs_qnative_define(f_id, "simulator", 200);                                  // or a backend and its steps
 *
 * Copy cs_qnative.h and cs_qnative.cpp into the case's SRC folder. */
#pragma once

#include "base/cs_defs.h"

/* the solver for field f_id; backend NULL for the environment's QNATIVE_BACKEND (else exact), iterations 0 for the
 * optimizer's default (needed on ibm and qdmi, where each step is a job) */
void
cs_qnative_define(int          f_id,
                  const char  *backend,
                  int          iterations);
