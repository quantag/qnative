-- SPDX-License-Identifier: Apache-2.0
-- Copyright 2026 Quantag IT Solutions GmbH
--
-- QNative for PostgreSQL, from 1.2 to 1.3: molecules and error correction. qmolecule gives a molecule's
-- Hamiltonian from its atoms' positions (as text, and as an aggregate over the rows of a table of atoms),
-- qmolecule_info the facts of that calculation, quccsd the UCCSD ansatz for qvqe; qec, memory experiments of the
-- repetition and surface codes on the simulator with noise. CREATE EXTENSION runs it after the earlier scripts;
-- in a database that has 1.2: ALTER EXTENSION qnative UPDATE;
\echo Use "CREATE EXTENSION qnative" or "ALTER EXTENSION qnative UPDATE" to load this file. \quit

CREATE FUNCTION qmolecule(geometry text, options text DEFAULT NULL, charge integer DEFAULT NULL, multiplicity integer DEFAULT NULL,
                          electrons integer DEFAULT NULL, orbitals integer DEFAULT NULL) RETURNS text
AS 'MODULE_PATHNAME', 'qmolecule' LANGUAGE C IMMUTABLE COST 100000;
COMMENT ON FUNCTION qmolecule(text, text, integer, integer, integer, integer) IS
'A molecule''s Hamiltonian for qvqe, qenergy and qevolve, from its geometry: "O 0 0 0.117; H 0 0.757 -0.469; H 0 -0.757 -0.469" '
'(an element from H to Ar and x, y, z in Angstrom for each atom). A Hartree-Fock calculation, then fermions to qubits; '
'energies in Hartree, the nuclear repulsion included. options, as words: sto-3g (the default) or 6-31g; jordan-wigner '
'(the default), parity or bravyi-kitaev; bohr; frozen-core. electrons and orbitals: the active space (all; two qubits for '
'each orbital).';

CREATE FUNCTION qmolecule_info(geometry text, options text DEFAULT NULL, charge integer DEFAULT NULL, multiplicity integer DEFAULT NULL,
                               electrons integer DEFAULT NULL, orbitals integer DEFAULT NULL)
RETURNS TABLE(name text, value double precision)
AS 'MODULE_PATHNAME', 'qmolecule_info' LANGUAGE C IMMUTABLE COST 100000 ROWS 9;
COMMENT ON FUNCTION qmolecule_info(text, text, integer, integer, integer, integer) IS
'The facts of qmolecule''s calculation, a name and a number in each row: electrons, basis functions, active electrons, '
'active orbitals, qubits, Pauli terms, nuclear repulsion, Hartree-Fock energy, Hartree-Fock iterations.';

CREATE FUNCTION qmolecule_atom(state text, atom text, x double precision, y double precision, z double precision) RETURNS text
AS 'MODULE_PATHNAME', 'qmolecule_atom' LANGUAGE C IMMUTABLE;
CREATE FUNCTION qmolecule_atoms(state text) RETURNS text
AS 'MODULE_PATHNAME', 'qmolecule' LANGUAGE C IMMUTABLE STRICT COST 100000;
CREATE AGGREGATE qmolecule(atom text, x double precision, y double precision, z double precision)
    (SFUNC = qmolecule_atom, STYPE = text, FINALFUNC = qmolecule_atoms);
COMMENT ON AGGREGATE qmolecule(text, double precision, double precision, double precision) IS
'qmolecule over the rows of a query: each row (atom, x, y, z) is an atom of the molecule, in Angstrom (STO-3G, '
'Jordan-Wigner, no charge). With GROUP BY, a molecule for each group; no rows: NULL.';

CREATE FUNCTION quccsd(electrons integer, orbitals integer, mapping text DEFAULT NULL, multiplicity integer DEFAULT NULL,
                       excitations text DEFAULT NULL) RETURNS text
AS 'MODULE_PATHNAME', 'quccsd' LANGUAGE C IMMUTABLE COST 1000;
COMMENT ON FUNCTION quccsd(integer, integer, text, integer, text) IS
'The UCCSD ansatz for qvqe and qenergy, for the active electrons and orbitals of a molecule of qmolecule: the '
'Hartree-Fock state, then each single and double excitation with a parameter. mapping: the Hamiltonian''s '
'(jordan-wigner, parity, bravyi-kitaev). excitations: sd (the default), s or d.';

CREATE FUNCTION qec(code text, distance integer, rounds integer DEFAULT NULL, noise text DEFAULT NULL,
                    shots integer DEFAULT NULL, backend text DEFAULT NULL,
                    OUT rate double precision, OUT standard_error double precision)
AS 'MODULE_PATHNAME', 'qec' LANGUAGE C VOLATILE COST 10000;
COMMENT ON FUNCTION qec(text, integer, integer, text, integer, text) IS
'Error correction: keeps a logical qubit in a code (repetition, distance 2 to 12; surface, distance 3) for rounds of '
'stabilizer measurements (the distance) on the simulator with noise (''0.01'', or ''p2=0.01 readout=0.02''; 0.01), '
'corrects it by matching, and gives how often it still came out wrong: rate and its standard_error (shots: 10000).';
