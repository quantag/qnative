-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Quantag IT Solutions GmbH
--
-- QNative for PostgreSQL, from 1.4 to 1.5: qresult, the result of a job on a quantum computer by its ticket. With
-- "run": "ticket" in qnative.config (or the backend 'ibm ticket') qcounts on ibm does not wait for its job: it returns
-- one row, the ticket. CREATE EXTENSION runs it after the earlier scripts; in a database that has 1.4:
-- ALTER EXTENSION qnative UPDATE;
\echo Use "CREATE EXTENSION qnative" or "ALTER EXTENSION qnative UPDATE" to load this file. \quit

CREATE FUNCTION qresult(ticket text, outcomes text[] DEFAULT NULL, again text DEFAULT NULL)
RETURNS TABLE(outcome text, count bigint)
AS 'MODULE_PATHNAME', 'qresult' LANGUAGE C VOLATILE COST 10000 ROWS 16;
COMMENT ON FUNCTION qresult(text, text[], text) IS
'The result of a job on a quantum computer, by its ticket: each outcome and how often it came, as qcounts gives it '
'(with outcomes, a row for each of those). While the job is not done, one row: queued or running, with no count. A '
'ticket is the one row of qcounts on ibm when qnative.config has "run": "ticket", or the backend is ''ibm ticket''. again is not read: it is the core''s argument for hosts that call a function again '
'only when an argument changes.';
