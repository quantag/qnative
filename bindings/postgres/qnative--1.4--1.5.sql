-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Quantag IT Solutions GmbH
--
-- QNative for PostgreSQL, from 1.4 to 1.5: qresult, the result of a job on a quantum computer by its ticket, and
-- lattice models. With "run": "ticket" in qnative.config (or the backend 'ibm ticket') qcounts on ibm does not wait
-- for its job: it returns one row, the ticket. qlattice gives the Hamiltonian of the Ising, Heisenberg, XY or Hubbard
-- model on a chain, a rectangle or any list of bonds, an observable of it, or its circuit for qvqe; qlattice_info the
-- model's facts. CREATE EXTENSION runs it after the earlier scripts; in a database that has 1.4:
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

CREATE FUNCTION qlattice(model text, lattice text, parameters text DEFAULT NULL, options text DEFAULT NULL) RETURNS text
AS 'MODULE_PATHNAME', 'qlattice' LANGUAGE C IMMUTABLE COST 10000;
COMMENT ON FUNCTION qlattice(text, text, text, text) IS
'A lattice model''s Hamiltonian for qvqe, qenergy and qevolve. model: ising, heisenberg, xy or hubbard. lattice: the '
'sites of a chain (''8''), lengths (''4x3''), or bonds (''0 1; 1 2; 2 0''). parameters: ''J=1 h=0.5'', or ''t=1 U=4'' for '
'hubbard. options, as words: periodic; triangular; ansatz 2 (the result is then a circuit of 2 layers for qvqe); for '
'hubbard parity or bravyi-kitaev; an observable in place of the Hamiltonian: magnetization, magnetization-x, '
'staggered, correlation, or for hubbard number, sz, double.';

CREATE FUNCTION qlattice_info(model text, lattice text, parameters text DEFAULT NULL, options text DEFAULT NULL)
RETURNS TABLE(name text, value double precision)
AS 'MODULE_PATHNAME', 'qlattice_info' LANGUAGE C IMMUTABLE COST 10000 ROWS 7;
COMMENT ON FUNCTION qlattice_info(text, text, text, text) IS
'The facts of a lattice model of qlattice, a name and a number in each row: sites, bonds, qubits, Pauli terms, ansatz '
'parameters, and for hubbard spin-up electrons and spin-down electrons.';
