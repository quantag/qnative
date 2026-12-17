-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Quantag IT Solutions GmbH
--
-- QNative for PostgreSQL, from 1.3 to 1.4: qanneal, qaoa's cost by annealing: simulated annealing on the server, or a
-- D-Wave quantum annealer through Leap (backend dwave, once a superuser adds it to qnative.backends). CREATE
-- EXTENSION runs it after the earlier scripts; in a database that has 1.3: ALTER EXTENSION qnative UPDATE;
\echo Use "CREATE EXTENSION qnative" or "ALTER EXTENSION qnative UPDATE" to load this file. \quit

CREATE FUNCTION qanneal(cost text, reads integer DEFAULT NULL, backend text DEFAULT NULL) RETURNS qaoa_result
AS 'MODULE_PATHNAME', 'qanneal' LANGUAGE C VOLATILE COST 100000;
COMMENT ON FUNCTION qanneal(text, integer, text) IS
'Looks for the bits x that make a cost small by annealing: qaoa''s cost (rows "i j w" for w x_i x_j, "i w" for w x_i, '
'or strings of I and Z with at most two Z), reads states (100). exact (the default): simulated annealing on the '
'server; dwave: a D-Wave quantum annealer through Leap ("dwave" in qnative.config).';
