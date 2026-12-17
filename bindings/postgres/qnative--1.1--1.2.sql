-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Quantag IT Solutions GmbH
--
-- QNative for PostgreSQL, from 1.1 to 1.2: qcounts takes an oracle, the values of the function of a circuit's oracle
-- and phase lines (QISA 1.5, table oracles). CREATE EXTENSION runs it after the earlier scripts; in a database that
-- has 1.1: ALTER EXTENSION qnative UPDATE;
\echo Use "CREATE EXTENSION qnative" or "ALTER EXTENSION qnative UPDATE" to load this file. \quit

DROP FUNCTION qcounts(text, integer, text, text[]);
CREATE FUNCTION qcounts(circuit text, shots integer DEFAULT NULL, backend text DEFAULT NULL, outcomes text[] DEFAULT NULL,
                        oracle double precision[] DEFAULT NULL)
RETURNS TABLE(outcome text, count bigint)
AS 'MODULE_PATHNAME', 'qcounts' LANGUAGE C VOLATILE COST 10000 ROWS 16;
COMMENT ON FUNCTION qcounts(text, integer, text, text[], double precision[]) IS
'Runs a quantum circuit ("h 0; cx 0 1") and measures every qubit: each outcome and how often it came (shots: 1000). '
'With outcomes, a row for each of those, its count 0 when it did not come. oracle: the values f(0), f(1), ... of the '
'function of the circuit''s oracle and phase lines ("h 0-2; oracle 0-2 3-4"), an array; a two-dimensional array has '
'a column for each.';
