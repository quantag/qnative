-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Quantag IT Solutions GmbH
--
-- QNative for PostgreSQL, from 1.5 to 1.6: the oracle instructions of QISA as functions. f is a formula in x, such as
-- 'x = 5', 'x mod 3 = 0' or '7^x mod 15', over x = 0 .. 2^bits - 1: qsearch is Grover's search (an x with f(x) true),
-- qmin finds the x with the least f(x), qcount counts the x with f(x) true, qperiod finds the period of f, qampest
-- estimates the mean of g(x), qcollision finds two x with the same f(x), qsimon Simon's hidden shift and qbv the
-- Bernstein-Vazirani string. No gates:
-- the runtime makes the oracle from f. CREATE EXTENSION runs it after the earlier scripts; in a database that has 1.5:
-- ALTER EXTENSION qnative UPDATE;
\echo Use "CREATE EXTENSION qnative" or "ALTER EXTENSION qnative UPDATE" to load this file. \quit

CREATE FUNCTION qsearch(f text, bits integer) RETURNS bigint
AS 'MODULE_PATHNAME', 'qsearch' LANGUAGE C VOLATILE COST 10000;
COMMENT ON FUNCTION qsearch(text, integer) IS
'Grover''s search: an x from 0 to 2^bits - 1 with f(x) true. f is a formula in x: ''x = 5'', ''x mod 7 = 3 and x > 20''. '
'The answer is checked on f. An error when no x has f(x) true.';

CREATE FUNCTION qmin(f text, bits integer, OUT x bigint, OUT value double precision)
AS 'MODULE_PATHNAME', 'qmin' LANGUAGE C VOLATILE COST 10000;
COMMENT ON FUNCTION qmin(text, integer) IS
'Finds the x from 0 to 2^bits - 1 with the least f(x) (Durr-Hoyer): x and value = f(x). f is a formula in x: ''(x - 11)^2''.';

CREATE FUNCTION qcount(f text, bits integer, OUT count bigint, OUT bound double precision)
AS 'MODULE_PATHNAME', 'qcount' LANGUAGE C VOLATILE COST 10000;
COMMENT ON FUNCTION qcount(text, integer) IS
'Quantum counting: about how many x from 0 to 2^bits - 1 have f(x) true, and the error bound. f: ''x mod 3 = 0''.';

CREATE FUNCTION qperiod(f text, bits integer) RETURNS bigint
AS 'MODULE_PATHNAME', 'qperiod' LANGUAGE C VOLATILE COST 10000;
COMMENT ON FUNCTION qperiod(text, integer) IS
'Period finding, the quantum part of Shor''s algorithm: the least r with f(x + r) = f(x) for x from 0 to 2^bits - 1. '
'f is a formula in x: ''7^x mod 15''.';

CREATE FUNCTION qampest(g text, bits integer, k integer DEFAULT NULL, OUT mean double precision, OUT bound double precision)
AS 'MODULE_PATHNAME', 'qampest' LANGUAGE C VOLATILE COST 10000;
COMMENT ON FUNCTION qampest(text, integer, integer) IS
'Amplitude estimation: the mean of g(x) over x from 0 to 2^bits - 1, and its error bound. g is a formula in x with whole '
'values from 0 up: ''x mod 10''. k: the bits of g''s values (as many as its largest value needs).';

CREATE FUNCTION qcollision(f text, bits integer, OUT x bigint, OUT y bigint)
AS 'MODULE_PATHNAME', 'qcollision' LANGUAGE C VOLATILE COST 10000;
COMMENT ON FUNCTION qcollision(text, integer) IS
'Collision finding (Brassard-Hoyer-Tapp): two different x from 0 to 2^bits - 1 with the same f(x). f: ''x*x mod 17''.';

CREATE FUNCTION qsimon(f text, bits integer) RETURNS bigint
AS 'MODULE_PATHNAME', 'qsimon' LANGUAGE C VOLATILE COST 10000;
COMMENT ON FUNCTION qsimon(text, integer) IS
'Simon''s algorithm: the hidden shift s with f(x) = f(x xor s) for every x from 0 to 2^bits - 1. '
'f: ''min(x, x xor 6)''.';

CREATE FUNCTION qbv(f text, bits integer) RETURNS bigint
AS 'MODULE_PATHNAME', 'qbv' LANGUAGE C VOLATILE COST 10000;
COMMENT ON FUNCTION qbv(text, integer) IS
'Bernstein-Vazirani: the hidden string s with f(x) = s.x mod 2 (+ a constant), in one query. '
'f: ''popcount(x & 5) mod 2''.';
