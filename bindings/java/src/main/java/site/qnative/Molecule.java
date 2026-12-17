// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
package site.qnative;

/**
 * A molecule on qubits ({@link Quantum#molecule}): its Hamiltonian for {@link Quantum#vqe}, {@link Quantum#energy} and
 * {@link Quantum#evolve} (in Hartree, the nuclear repulsion included), the active electrons and orbitals, and the
 * Hartree-Fock energy to compare with.
 */
public final class Molecule {
    private final String hamiltonian, mapping;
    private final int electrons, orbitals, qubits, terms, multiplicity;
    private final double hartreeFockEnergy, nuclearRepulsion;

    Molecule(String hamiltonian, int electrons, int orbitals, int qubits, int terms, double hartreeFockEnergy,
             double nuclearRepulsion, String mapping, int multiplicity) {
        this.hamiltonian = hamiltonian;
        this.electrons = electrons;
        this.orbitals = orbitals;
        this.qubits = qubits;
        this.terms = terms;
        this.hartreeFockEnergy = hartreeFockEnergy;
        this.nuclearRepulsion = nuclearRepulsion;
        this.mapping = mapping;
        this.multiplicity = multiplicity;
    }

    /** The Hamiltonian, as the functions take it: "IIII -0.0906; IIIZ 0.1722; ...". */
    public String hamiltonian() {
        return hamiltonian;
    }

    /** The electrons of the active space. */
    public int electrons() {
        return electrons;
    }

    /** The orbitals of the active space. */
    public int orbitals() {
        return orbitals;
    }

    /** The qubits of the Hamiltonian. */
    public int qubits() {
        return qubits;
    }

    /** The Pauli terms of the Hamiltonian. */
    public int terms() {
        return terms;
    }

    /** The Hartree-Fock energy, in Hartree: what VQE improves on. */
    public double hartreeFockEnergy() {
        return hartreeFockEnergy;
    }

    /** The repulsion of the nuclei, in Hartree (it is in the Hamiltonian). */
    public double nuclearRepulsion() {
        return nuclearRepulsion;
    }

    /** jordan-wigner, parity or bravyi-kitaev. */
    public String mapping() {
        return mapping;
    }

    /** 1 with no unpaired electrons, 2 with one, ... */
    public int multiplicity() {
        return multiplicity;
    }

    /** The UCCSD ansatz for this molecule: {@code Quantum.vqe(m.hamiltonian(), m.uccsd())}. */
    public String uccsd() {
        return Quantum.uccsd(electrons, orbitals, mapping, multiplicity, null);
    }

    @Override
    public String toString() {
        return "Molecule[electrons=" + electrons + ", orbitals=" + orbitals + ", qubits=" + qubits + ", terms=" + terms
                + ", hartreeFockEnergy=" + hartreeFockEnergy + ", mapping=" + mapping + "]";
    }
}
