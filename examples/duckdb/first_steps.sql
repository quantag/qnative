-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Quantag IT Solutions GmbH
--
-- QNative for DuckDB: first steps. Qubits, superposition, entanglement, quantum random numbers, a molecule and an
-- optimization, each as a query. Start DuckDB so that it loads the extension (duckdb -unsigned), then:
--
--   LOAD '/path/to/qnative.duckdb_extension';
--   .read first_steps.sql
--
-- or paste one example at a time. The comment after a query shows its result. Everything here runs on this
-- computer's own processor (the backend "exact"). Nothing is sent anywhere.


-- ## Is the extension there?
SELECT qnative();
--  QNative for DuckDB 1.5 (libqarm 1.0.0, QISA 1.5); backend exact: exact results on this computer; config: none
--  (yours will differ)


-- ## One qubit, measured
-- A circuit is text: one gate after another, with semicolons between them. Every qubit starts at 0, and all of
-- them are measured at the end. qcounts runs the circuit 1000 times and gives a row for each outcome.
-- "x 0" flips qubit 0, so it is always measured as 1.
FROM qcounts('x 0');
--  outcome | count
--        1 |  1000


-- ## Superposition
-- "h 0" (a Hadamard gate) puts the qubit halfway between 0 and 1: each measurement gives one of them, at random.
FROM qcounts('h 0') ORDER BY outcome;
--  outcome | count
--        0 |   476
--        1 |   524
--  (the numbers vary a little from run to run)


-- ## Interference
-- A second Hadamard does not make it "more random": the two ways to reach 1 cancel, and the qubit is back at 0.
FROM qcounts('h 0; h 0');
--  outcome | count
--        0 |  1000


-- ## Entanglement
-- A Bell pair: the two qubits are measured the same, always, though each alone is random. The optional arguments
-- of a function that gives rows have names: shots, backend, outcomes.
FROM qcounts('h 0; cx 0 1', shots := 2000, outcomes := ['00', '01', '10', '11']);
--  outcome | count
--       00 |  1013
--       01 |     0
--       10 |     0
--       11 |   987
--  (the numbers vary a little from run to run)


-- ## A circuit that a query writes
-- A circuit is text, so SQL builds it: a GHZ state of 6 qubits, one cx for each row of range().
SET VARIABLE ghz = (SELECT 'h 0; ' || string_agg('cx ' || (i - 1) || ' ' || i, '; ' ORDER BY i) FROM range(1, 6) t(i));
SELECT getvariable('ghz') AS circuit;
--  h 0; cx 0 1; cx 1 2; cx 2 3; cx 3 4; cx 4 5
FROM qcounts(getvariable('ghz')) ORDER BY outcome;
--  outcome | count
--   000000 |   492
--   111111 |   508
--  (the numbers vary a little from run to run)


-- ## Quantum random numbers
-- qrand() is a number from 0 to 1 for each row: dice, and a random sample of the rows of a table.
SELECT 1 + floor(6 * qrand())::INTEGER AS die FROM range(5);
--  (yours will differ)
CREATE OR REPLACE TABLE guests AS SELECT 'guest ' || i AS name FROM range(1, 101) t(i);
SELECT name FROM guests ORDER BY qrand() LIMIT 3;
--  (yours will differ)
-- qrand(n) gives n numbers as rows from one call.
SELECT round(avg(qrand), 2) AS mean FROM qrand(1000);
--  0.5


-- ## An energy, and the lowest one (VQE)
-- A Hamiltonian is text too: Pauli strings with their coefficients. This one is the hydrogen molecule on two
-- qubits. qenergy gives its energy in the state a circuit prepares; "p0" is the circuit's parameter.
CREATE OR REPLACE TABLE h2 AS FROM (VALUES ('II', -1.052373245772859), ('IZ', 0.39793742484318045), ('ZI', -0.39793742484318045),
    ('ZZ', -0.01128010425623538), ('XX', 0.18093119978423156), ('II', 0.7199689944489797)) t(pauli, coeff);
-- The energy curve: a row for each angle.
SELECT round(theta, 1) AS theta,
       round(qenergy((SELECT string_agg(pauli || ' ' || coeff, '; ') FROM h2), 'ry 0 p0; x 1; cx 0 1', [theta]), 4) AS energy
FROM (SELECT -3.2 + 0.1 * i AS theta FROM range(7) t(i));
--  theta | energy
--   -3.2 | -1.1051
--   -3.1 | -1.1238
--   -3.0 | -1.1346
--   -2.9 | -1.1372
--   -2.8 | -1.1316
--   -2.7 |  -1.118
--   -2.6 | -1.0964
-- qvqe looks for the angle with the lowest energy. It gives one value with two fields; r.* makes columns of them.
SELECT r.* FROM (SELECT qvqe((SELECT string_agg(pauli || ' ' || coeff, '; ') FROM h2), 'ry 0 p0; x 1; cx 0 1') AS r);
--        energy        |      parameters
--  -1.1373060357534008 | [-2.9180556553221355]


-- ## The same molecule from its atoms
-- qmolecule_agg makes the Hamiltonian from a table of atoms (positions in Angstrom), quccsd the circuit for it.
CREATE OR REPLACE TABLE atoms AS FROM (VALUES ('H', 0.0, 0.0, 0.0), ('H', 0.0, 0.0, 0.74)) t(atom, x, y, z);
SELECT round((qvqe(qmolecule_agg(atom, x, y, z), quccsd(2, 2))).energy, 4) AS energy FROM atoms;
--  -1.1373
FROM qmolecule_info('H 0 0 0; H 0 0 0.74');
--                     name |               value
--                electrons |                 2.0
--          basis functions |                 2.0
--         active electrons |                 2.0
--          active orbitals |                 2.0
--                   qubits |                 4.0
--              Pauli terms |                15.0
--        nuclear repulsion |  0.7151043390810812
--      Hartree-Fock energy |  -1.116759307396443
--  Hartree-Fock iterations |                 3.0


-- ## A spin after a field is switched on
-- qevolve follows an observable in time: here Z of one spin that turns around X, cos 2t.
FROM qevolve('X 1', 'Z', [0, 0.25, 0.5, 0.75]);
--     t |               value
--   0.0 |                 1.0
--  0.25 |  0.8775825618903726
--   0.5 |  0.5403023058681397
--  0.75 | 0.07073720166770303


-- ## Optimization from a table (QAOA)
-- Which guests sit at which of two tables, so that people who do not get on are apart? Each row is a pair and how
-- badly they get on: the cost counts the pairs at the same table. qaoa_agg reads the cost from rows: a row
-- (i, j, w) adds w when i and j are both 1, a row (i, i, w) adds w when i is 1.
CREATE OR REPLACE TABLE dislikes AS FROM (VALUES (0, 1, 1.0), (1, 2, 1.0), (2, 3, 1.0), (3, 0, 1.0), (0, 2, 1.0)) t(a, b, how);
SELECT r.bits, r.ones AS at_table_one, -r.cost AS pairs_apart
FROM (SELECT qaoa_agg(i, j, w) AS r FROM (
        SELECT a AS i, b AS j, 2 * how AS w FROM dislikes          -- x_a + x_b - 2 x_a x_b is 1 when they are apart
        UNION ALL SELECT a, a, -how FROM dislikes
        UNION ALL SELECT b, b, -how FROM dislikes));
--  bits | at_table_one | pairs_apart
--  0101 |       [0, 2] |         4.0
--  (0101 or 1010)
-- The same by annealing: qanneal takes the cost as text.
SELECT (qanneal('0 1 2; 1 2 2; 2 3 2; 3 0 2; 0 2 2; 0 -3; 1 -2; 2 -3; 3 -2')).cost;
--  -4.0


-- ## Error correction
-- A logical qubit kept in a repetition code on a noisy simulator: the share of runs in which it still came out
-- wrong, lower at a larger distance.
SELECT distance, round((qec('repetition', distance, NULL, '0.02', 20000)).rate, 4) AS rate FROM (VALUES (3), (5)) t(distance);
--  distance |   rate
--         3 | 0.0118
--         5 | 0.0031
--  (the numbers vary a little from run to run)
