#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Writes QNative-chemistry.xlsx, the workbook for chemists of the Excel add-in (qnative.xll): a molecule from its
atoms to its energy by VQE with UCCSD, its dipole moment and spin; lithium hydride's energy curve next to PySCF's;
and a molecule that another program computed, in a basis set of its choice, from that program's FCIDUMP file.

    python3 bindings/excel/make_chemistry.py [OUTPUT.xlsx]

Every result is a formula on the add-in's functions (QMOLECULE, QUCCSD, QVQE, QENERGY); yellow cells are inputs.
Everything is computed on this computer (the backend exact): nothing is sent to a quantum computer. The reference
numbers are PySCF's (RHF, CASCI); tests/test_excel_chemistry.py runs every formula of the add-in with the workbook's
own cells and, with --pyscf, computes the references again. Needs openpyxl."""
import os
import sys

from openpyxl import Workbook
from openpyxl.chart import ScatterChart
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_hardware import BOLD, NOTE, TITLE, array, col, finish, head, inp, put, series  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# The sheet Molecule as it is written: water, 4 electrons in 4 orbitals, STO-3G, the parity mapping (6 qubits).
WATER = (("O", 0, 0, 0.1173), ("H", 0, 0.7572, -0.4692), ("H", 0, -0.7572, -0.4692))
ATOM_ROWS = 8                                    # rows for atoms; the empty ones are skipped
ACTIVE = (4, 4)
PARAMETERS = 26                                  # of QUCCSD(4, 4): the cells of QVQE's row after the energy
WATER_HF, WATER_CASCI = -74.9630231385, -74.9704543855        # PySCF: RHF, CASCI(4, 4)
WATER_DIPOLE_HF, WATER_DIPOLE_CASCI = -0.678787265, -0.653839413    # PySCF, z, atomic units
DEBYE = 2.541746                                 # 1 atomic unit of dipole moment (e a0) in Debye

# The sheet Curve: LiH in STO-3G, the 1s orbital of Li frozen (2 electrons in 5 orbitals, 8 qubits with the parity
# mapping). The distance (Angstrom), PySCF's RHF energy, PySCF's CASCI(2, 5) energy
LIH = ((1.0, -7.767362136, -7.784021320), (1.2, -7.835615826, -7.852161260), (1.4, -7.860538661, -7.878230653),
       (1.5949, -7.862026959, -7.882175991), (1.8, -7.850018697, -7.874280034), (2.1, -7.819770258, -7.853196249),
       (2.5, -7.770873669, -7.823426940), (3.0, -7.710829900, -7.798504223), (3.5, -7.661201602, -7.787761266),
       (4.0, -7.624975630, -7.783931020))

# The sheet FCIDUMP: water in cc-pVDZ, the integrals of 4 electrons in 4 orbitals as PySCF wrote them
# (tests/fcidump/h2o_ccpvdz_cas44.fcidump; tests/test_molecule.py). PySCF's RHF and CASCI(4, 4) energies
FCIDUMP = os.path.join(ROOT, "tests", "fcidump", "h2o_ccpvdz_cas44.fcidump")
FILE_ROWS = 400                                  # rows for the file's lines
FILE_HF, FILE_CASCI = -76.0267720534, -76.0273190219

PYSCF = ("from pyscf import gto, scf, mcscf",
         "from pyscf.tools import fcidump",
         'mol = gto.M(atom="O 0 0 0.1173; H 0 0.7572 -0.4692; H 0 -0.7572 -0.4692", basis="cc-pvdz")',
         "mf = scf.RHF(mol).run()",
         "mc = mcscf.CASCI(mf, 4, 4)                  # 4 orbitals, 4 electrons",
         "h1, e_core = mc.get_h1eff()",
         'fcidump.from_integrals("water.fcidump", h1, mc.get_h2eff(), 4, 4, nuc=e_core)')


def widths(ws, **w):
    for c, width in w.items():
        ws.column_dimensions[c].width = width


def choice(ws, ref, value, values):
    inp(ws, ref, value)
    dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(ref)


def build():
    wb = Workbook()

    # ---------------------------------------------------------------- Start
    ws = wb.active
    ws.title = "Start"
    widths(ws, A=26, B=124)
    put(ws, "A1", "QNative for chemists: a molecule's energy on qubits, in a worksheet", TITLE)
    put(ws, "A2", "From the atoms, or from the integrals of the chemistry program you use, to the energy by VQE with "
                  "UCCSD. No Python and no installation beyond the add-in.")
    put(ws, "A4", "Add-in", BOLD)
    put(ws, "B4", "=QNATIVE()")
    put(ws, "B5", "An error here: qnative.xll is not loaded (File, Options, Add-ins, Excel Add-ins, Browse). Then press "
                  "Ctrl+Alt+F9.", NOTE)
    put(ws, "A7", "The sheets", BOLD)
    for i, (name, what) in enumerate((
            ("Molecule", "your molecule from its atoms: Hartree-Fock, the energy by VQE with UCCSD, the dipole moment, "
                         "the spin and the number of electrons of the state VQE found"),
            ("Curve", "lithium hydride as its bond is stretched: Hartree-Fock, VQE and PySCF's energy at ten distances"),
            ("FCIDUMP", "a molecule that another program computed, in a basis set of its choice: paste the FCIDUMP "
                        "file of PySCF, Molpro, Psi4 or ORCA, and get its energy on qubits"))):
        put(ws, f"A{8 + i}", name)
        put(ws, f"B{8 + i}", what)
    put(ws, "A12", "The functions", BOLD)
    for i, (name, what) in enumerate((
            ("QMOLECULE", "the molecule's Hamiltonian on qubits: integrals, Hartree-Fock (RHF, ROHF), the active space, "
                          "the mapping (Jordan-Wigner, parity, Bravyi-Kitaev); or an observable; or the facts (info)"),
            ("QUCCSD", "the UCCSD ansatz for the active electrons and orbitals: the Hartree-Fock state, then every "
                       "single and double excitation with its parameter"),
            ("QVQE", "the lowest energy of a Hamiltonian over an ansatz' parameters: the energy, then the parameters"),
            ("QENERGY", "the mean of a Hamiltonian or an observable in the ansatz' state at given parameters"))):
        put(ws, f"A{13 + i}", name)
        put(ws, f"B{13 + i}", what)
    put(ws, "A18", "What it is, and is not", BOLD)
    for i, line in enumerate((
            "Everything here is computed on this computer, exactly (the backend exact, a state vector): it is a "
            "simulation of the quantum algorithm. Nothing is sent to a quantum computer.",
            "The same formulas run on a noisy simulator or on a device when a backend is given to QVQE and QENERGY; "
            "the energies then carry the device's noise. See docs.qnative.site, Chemistry.",
            "The numbers are checked against PySCF: Hartree-Fock energies of 24 species and the Hamiltonians' lowest "
            "energies (FCI, CASCI) to 1e-8 Hartree, dipole moments to 1e-6 atomic units. The references on the sheets "
            "are PySCF's.",
            "Limits: built-in basis sets STO-3G and 6-31G, elements H to Ar; any other basis set through an FCIDUMP "
            "file of up to 64 orbitals. The exact backend takes 24 qubits, and QVQE 256 parameters: an active space "
            "of 6 electrons in 6 orbitals is the practical size.",
            "Molecules of this size are solved exactly by classical programs in less than a second. The workbook shows "
            "the method and lets you prepare a calculation for a device; it does not claim a quantum advantage.")):
        put(ws, f"B{18 + i}", line, wrap=True)
        ws.row_dimensions[18 + i].height = 28
    put(ws, "A24", "Units", BOLD)
    put(ws, "B24", "Energies in Hartree, lengths in Angstrom, dipole moments in atomic units (1 e a0 = 2.541746 Debye).")

    # ---------------------------------------------------------------- Molecule
    ws = wb.create_sheet("Molecule")
    widths(ws, A=18, B=12, C=10, D=10, E=3, F=24, G=16, H=3, I=34, J=18, K=18, L=18)
    put(ws, "A1", "A molecule from its atoms", TITLE)
    put(ws, "A2", "Type the atoms and their positions into the yellow cells. The sheet computes the molecule's orbitals "
                  "(Hartree-Fock), writes its energy as a Hamiltonian on qubits, and finds the lowest energy by VQE with "
                  "the UCCSD ansatz.")
    head(ws, 5, 1, ("Atom", "X (Angstrom)", "Y", "Z"))
    for r in range(ATOM_ROWS):
        for c in range(4):
            inp(ws, f"{col(1 + c)}{6 + r}", WATER[r][c] if r < len(WATER) else None, "0.0000" if c else None)
    atoms = f"$A$5:$D${5 + ATOM_ROWS}"
    put(ws, "A15", "Basis set", BOLD)
    choice(ws, "B15", "sto-3g", ("sto-3g", "6-31g"))
    put(ws, "A16", "Mapping", BOLD)
    choice(ws, "B16", "parity", ("jordan-wigner", "parity", "bravyi-kitaev"))
    put(ws, "A17", "Charge", BOLD)
    inp(ws, "B17", 0)
    put(ws, "A18", "Multiplicity", BOLD)
    inp(ws, "B18", 1)
    put(ws, "A19", "Active electrons", BOLD)
    inp(ws, "B19", ACTIVE[0])
    put(ws, "A20", "Active orbitals", BOLD)
    inp(ws, "B20", ACTIVE[1])
    put(ws, "A21", "Options", BOLD)
    put(ws, "B21", '=B15&" "&B16')
    put(ws, "A23", "The active space: the electrons and orbitals around the highest occupied one that are treated on "
                   "qubits, two qubits an orbital. The others stay in their Hartree-Fock orbitals.", NOTE)

    args = "$B$17,$B$18,$B$19,$B$20"
    molecule = lambda word="": f"QMOLECULE({atoms},$B$21{word},{args})"          # noqa: E731
    ansatz = "QUCCSD($B$19,$B$20,$B$16,$B$18)"
    head(ws, 5, 6, ("The calculation", ""))
    array(ws, "F6:G14", "=" + molecule('&" info"'))
    for r in (12, 13):
        ws[f"G{r}"].number_format = "0.000000"

    head(ws, 5, 9, ("Energy", "Hartree"))
    put(ws, "I6", "Hartree-Fock")
    put(ws, "J6", "=G13", fmt="0.000000")
    put(ws, "I7", "VQE with UCCSD")
    put(ws, "J7", "=J10", fmt="0.000000")
    put(ws, "I8", "Correlation energy (mHa)")
    put(ws, "J8", "=(J7-J6)*1000", fmt="0.000")
    put(ws, "I10", "QVQE: the energy, then the parameters", BOLD)
    last = col(10 + PARAMETERS)
    array(ws, f"J10:{last}10", f"=QVQE({molecule()},{ansatz})", "0.000000")
    put(ws, "I11", "all parameters 0: the Hartree-Fock state", BOLD)
    for k in range(PARAMETERS):
        put(ws, f"{col(11 + k)}11", 0)
    best, zero = f"$K$10:${last}$10", f"$K$11:${last}$11"

    head(ws, 13, 9, ("Observable", "Hartree-Fock state", "VQE state", "Expected"))
    for i, (word, name, expected, fmt) in enumerate((
            ("number", "Electrons", "=G6", "0.000000"),
            ("sz", "Spin along z", "=($B$18-1)/2", "0.000000"),
            ("s2", "Total spin squared, S(S+1)", "=($B$18-1)/2*(($B$18-1)/2+1)", "0.000000"),
            ("dipole-x", "Dipole moment, x (atomic units)", None, "0.000000"),
            ("dipole-y", "Dipole moment, y", None, "0.000000"),
            ("dipole-z", "Dipole moment, z", None, "0.000000"))):
        r = 14 + i
        put(ws, f"I{r}", name)
        array(ws, f"J{r}:J{r}", f"=QENERGY({molecule(f'&" {word}"')},{ansatz},{zero})", fmt)
        array(ws, f"K{r}:K{r}", f"=QENERGY({molecule(f'&" {word}"')},{ansatz},{best})", fmt)
        if expected:
            put(ws, f"L{r}", expected, fmt="0.00")
    put(ws, "I20", "Dipole moment (Debye)")
    put(ws, "J20", f"=SQRT(J17^2+J18^2+J19^2)*{DEBYE}", fmt="0.0000")
    put(ws, "K20", f"=SQRT(K17^2+K18^2+K19^2)*{DEBYE}", fmt="0.0000")

    head(ws, 22, 9, ("PySCF, for the sheet as written", "Hartree-Fock (RHF)", "CASCI(4,4)", "VQE - CASCI (mHa)"))
    put(ws, "I23", "Energy (Hartree)")
    put(ws, "J23", WATER_HF, fmt="0.000000")
    put(ws, "K23", WATER_CASCI, fmt="0.000000")
    put(ws, "L23", "=(J7-K23)*1000", fmt="0.000")
    put(ws, "I24", "Dipole moment, z (atomic units)")
    put(ws, "J24", WATER_DIPOLE_HF, fmt="0.000000")
    put(ws, "K24", WATER_DIPOLE_CASCI, fmt="0.000000")
    put(ws, "I26", "UCCSD has single and double excitations only, so for four electrons VQE stays a little above "
                   "CASCI, which has them all: less than a microhartree here.", NOTE)
    put(ws, "I27", f"QVQE's row holds the energy and {PARAMETERS} parameters, as many as QUCCSD(4,4) has. For another "
                   "active space the number differs: select the row from J10 on with as many cells as it needs,", NOTE)
    put(ws, "I28", "press F2 and Ctrl+Shift+Enter, and give the observables' formulas that range. The energy in J10 "
                   "is right for any active space.", NOTE)

    # ---------------------------------------------------------------- Curve
    ws = wb.create_sheet("Curve")
    widths(ws, A=8, B=12, C=8, D=10, E=3, F=14, G=20, H=20, I=20, J=20, K=18)
    put(ws, "A1", "Stretching lithium hydride", TITLE)
    put(ws, "A2", "Each pair of rows is LiH at one distance between its atoms, in STO-3G with lithium's inner shell "
                  "frozen: 2 electrons in 5 orbitals, 8 qubits. Hartree-Fock fails as the bond breaks; VQE follows "
                  "PySCF's exact energy for this active space.")
    head(ws, 4, 1, ("Atom", "X (Angstrom)", "Y", "Z"))
    head(ws, 4, 6, ("Distance (A)", "Hartree-Fock (Ha)", "VQE with UCCSD (Ha)", "PySCF CASCI(2,5) (Ha)", "VQE - PySCF (mHa)",
                    "Correlation (mHa)"))
    for k, (d, _, casci) in enumerate(LIH):
        top = 5 + 2 * k
        for c, v in enumerate(("Li", 0, 0, 0)):
            inp(ws, f"{col(1 + c)}{top}", v)
        for c, v in enumerate(("H", 0, 0, d)):
            inp(ws, f"{col(1 + c)}{top + 1}", v, "0.0000" if c == 3 else None)
        row = 5 + k
        put(ws, f"F{row}", f"=D{top + 1}", fmt="0.0000")
        array(ws, f"G{row}:G{row}", f'=INDEX(QMOLECULE($A${top}:$D${top + 1},"frozen-core info"),8,2)', "0.000000")
        array(ws, f"H{row}:H{row}", f'=INDEX(QVQE(QMOLECULE($A${top}:$D${top + 1},"parity frozen-core"),QUCCSD(2,5,"parity")),1,1)',
              "0.000000")
        put(ws, f"I{row}", casci, fmt="0.000000")
        put(ws, f"J{row}", f"=(H{row}-I{row})*1000", fmt="0.000000")
        put(ws, f"K{row}", f"=(H{row}-G{row})*1000", fmt="0.0")
    end = 4 + len(LIH)
    put(ws, f"F{end + 2}", "The distance of a point is the Z of its second atom (column D): change it there. PySCF's "
                           "column is for the distances as written.", NOTE)
    put(ws, f"F{end + 3}", "For two electrons UCCSD has every excitation there is, so VQE gives the exact energy of the "
                           "active space. The lowest point of the curve is the bond length, 1.6 Angstrom.", NOTE)
    chart = ScatterChart()
    chart.style = 13
    series(chart, ws, 6, 7, 5, end, "Hartree-Fock")
    series(chart, ws, 6, 8, 5, end, "VQE with UCCSD")
    series(chart, ws, 6, 9, 5, end, "PySCF CASCI", line=False)
    finish(chart, "Energy of LiH against the distance of its atoms", "Distance (Angstrom)", "Energy (Ha)")
    ws.add_chart(chart, f"F{end + 5}")

    # ---------------------------------------------------------------- FCIDUMP
    ws = wb.create_sheet("FCIDUMP")
    widths(ws, A=62, B=3, C=26, D=18, E=3, F=34, G=18)
    put(ws, "A1", "A molecule from another program: FCIDUMP", TITLE)
    put(ws, "A2", "Compute the molecule in the chemistry program you use, in the basis set you need, and write its "
                  "integrals as an FCIDUMP file. Paste the file's lines into the yellow column. Here: water in "
                  "cc-pVDZ, 4 electrons in 4 orbitals, from PySCF.")
    head(ws, 5, 1, ("The FCIDUMP file, a line in each cell",))
    with open(FCIDUMP) as f:
        lines = [ln.rstrip() for ln in f if ln.strip()]
    for r in range(FILE_ROWS):
        inp(ws, f"A{6 + r}", lines[r] if r < len(lines) else None)
    file = f"$A$6:$A${5 + FILE_ROWS}"
    head(ws, 5, 3, ("The file's molecule", ""))
    array(ws, "C6:D14", f'=QMOLECULE({file},"parity info")')
    for r in (12, 13):
        ws[f"D{r}"].number_format = "0.000000"
    head(ws, 5, 6, ("Energy", "Hartree"))
    put(ws, "F6", "Of the file's orbitals (Hartree-Fock)")
    put(ws, "G6", "=D13", fmt="0.000000")
    put(ws, "F7", "VQE with UCCSD")
    array(ws, "G7:G7", f'=INDEX(QVQE(QMOLECULE({file},"parity"),QUCCSD($D$8,$D$9,"parity")),1,1)', "0.000000")
    put(ws, "F8", "Correlation energy (mHa)")
    put(ws, "G8", "=(G7-G6)*1000", fmt="0.000")
    head(ws, 10, 6, ("PySCF, for the file as pasted", "Hartree"))
    put(ws, "F11", "Hartree-Fock (RHF, cc-pVDZ)")
    put(ws, "G11", FILE_HF, fmt="0.000000")
    put(ws, "F12", "CASCI(4,4)")
    put(ws, "G12", FILE_CASCI, fmt="0.000000")
    put(ws, "F13", "VQE - CASCI (mHa)")
    put(ws, "G13", "=(G7-G12)*1000", fmt="0.000")
    put(ws, "F15", "The file's constant (the row \"nuclear repulsion\") holds the nuclei's repulsion and the energy of the "
                   "orbitals the file left out.", NOTE)
    put(ws, "F16", "No Hartree-Fock calculation is done here: the orbitals are the file's, the occupied ones first.", NOTE)
    put(ws, "F18", "This file, with PySCF:", BOLD)
    for i, line in enumerate(PYSCF):
        put(ws, f"F{19 + i}", line)
    put(ws, f"F{20 + len(PYSCF)}", "Molpro (FCIDUMP), Psi4 (fcidump), ORCA and others write the same format. A file "
                                   "written with symmetry may need its orbitals in the order of their energies.", NOTE)
    return wb


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "excel", "QNative-chemistry.xlsx")
    build().save(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
