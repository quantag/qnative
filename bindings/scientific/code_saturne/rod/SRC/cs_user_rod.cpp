/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Code_Saturne: heat along a rod of 8 x 2 x 2 cells, its ends held at 400 K and 300 K, the fluid at rest.
 * The temperature's linear systems are solved by the quantum linear solver (cs_qnative_define). */
#include "cs_headers.h"

#include "cs_qnative.h"

/* the mesh: 8 x 2 x 2 cells, 0.2 m x 0.05 m x 0.05 m; its faces are in the groups X0, X1, Y0, Y1, Z0, Z1 */
void
cs_user_mesh_cartesian_define(void)
{
  int nxyz[3] = {8, 2, 2};
  cs_real_t xyz[6] = {0., 0., 0., 0.2, 0.05, 0.05};
  cs_mesh_cartesian_define_simple(nullptr, nxyz, xyz);
}

/* one transported scalar, the temperature */
void
cs_user_model(void)
{
  cs_parameters_add_variable("temperature", 1);
}

void
cs_user_parameters(cs_domain_t  *domain)
{
  /* the velocity and the pressure are never solved: the fluid stays at rest */
  cs_velocity_pressure_param_t *vp = cs_get_glob_velocity_pressure_param();
  cs_time_control_init_by_time_step(&(vp->time_control), -1, -1, -1, false, false);

  cs_field_t *t = cs_field_by_name("temperature");
  cs_field_set_key_double(t, cs_field_key_id("diffusivity_ref"), 1e-4);    /* m^2/s, with rho = 1 */
  cs_equation_param_t *eqp = cs_field_get_equation_param(t);
  eqp->verbosity = 1;

  domain->time_step->nt_max = 20;
  cs_get_glob_time_step()->dt_ref = 1.;
}

/* the ends at 400 K (X0) and 300 K (X1), the sides insulated */
void
cs_user_boundary_conditions(cs_domain_t  *domain,
                            int           bc_type[])
{
  const cs_lnum_t n_b_faces = domain->mesh->n_b_faces;
  cs_field_t *t = cs_field_by_name("temperature");
  cs_lnum_t n = 0;
  cs_lnum_t *ids = nullptr;
  CS_MALLOC(ids, n_b_faces, cs_lnum_t);

  for (cs_lnum_t f = 0; f < n_b_faces; f++)
    bc_type[f] = CS_SMOOTHWALL;

  const char *ends[2] = {"X0", "X1"};
  const cs_real_t value[2] = {400., 300.};
  for (int k = 0; k < 2; k++) {
    cs_selector_get_b_face_list(ends[k], &n, ids);
    for (cs_lnum_t i = 0; i < n; i++) {
      t->bc_coeffs->icodcl[ids[i]] = 1;
      t->bc_coeffs->rcodcl1[ids[i]] = value[k];
    }
  }
  CS_FREE(ids);
}

/* the rod starts at 300 K */
void
cs_user_initialization(cs_domain_t  *domain)
{
  cs_field_t *t = cs_field_by_name("temperature");
  for (cs_lnum_t c = 0; c < domain->mesh->n_cells; c++)
    t->val[c] = 300.;
}

/* the temperature's systems go to QNative; the backend: the environment's QNATIVE_BACKEND, else exact */
void
cs_user_linear_solvers(void)
{
  cs_qnative_define(cs_field_by_name("temperature")->id, nullptr, 0);
}
