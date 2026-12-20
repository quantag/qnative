#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Writes QNative-demo.xlsx, the demo workbook of the Excel add-in (qnative.xll): random numbers, a circuit with a
chart of its outcomes, the hydrogen molecule's energy curve and its minimum by VQE, molecules from their atoms
(water's energy, and hydrogen's energy as its bond is stretched), a spin chain's dynamics, and a portfolio.

    python3 bindings/excel/make_demo.py [OUTPUT.xlsx]

Every result is a formula on the add-in's functions; yellow cells are inputs. tests/test_excel_xll.py runs each
formula of the workbook through the add-in, with the workbook's own cells as arguments. Needs openpyxl."""
import math
import os
import sys

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference, ScatterChart, Series
from openpyxl.chart.legend import Legend
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.formula import ArrayFormula

FONT = "Arial"
TITLE = Font(name=FONT, size=14, bold=True)
TEXT = Font(name=FONT, size=10)
BOLD = Font(name=FONT, size=10, bold=True)
NOTE = Font(name=FONT, size=10, italic=True, color="595959")
INPUT = Font(name=FONT, size=10, color="0000FF")
INPUT_FILL = PatternFill("solid", start_color="FFF2CC")
HEAD_FILL = PatternFill("solid", start_color="D9E1F2")
BACKENDS = '"exact,simulator,ibm,qdmi"'

# H2 at 0.735 Angstrom, STO-3G, parity mapping with two qubits removed by symmetry: examples/qarm/h2_vqe.c
H2 = [("II", -1.052373245772859), ("IZ", 0.39793742484318045), ("ZI", -0.39793742484318045),
      ("ZZ", -0.01128010425623538), ("XX", 0.18093119978423156), ("II", 0.7199689944489797)]
H2_EXACT = -1.137306                              # the lowest eigenvalue of that Hamiltonian

# Water for the sheet Atoms: its atoms (Angstrom), the active space, the Pauli terms of that Hamiltonian, and its lowest
# energy (PySCF's CASCI energy for 4 electrons in 4 orbitals)
WATER = (("O", 0, 0, 0.1173), ("H", 0, 0.7572, -0.4692), ("H", 0, -0.7572, -0.4692))
# The Ising ring of the sheet Lattice, and its lowest energy (exact diagonalization)
LATTICE_PARAMETERS = (("J", 1), ("h", 1))
LATTICE_SITES = 6
LATTICE_EXACT = -7.7274066
ATOM_ROWS = 8                                    # rows for atoms on the sheet; the empty ones are skipped
WATER_ACTIVE, WATER_TERMS, WATER_EXACT = (4, 4), 105, -74.970454
H2_DISTANCES = (0.4, 0.5, 0.6, 0.735, 0.9, 1.1, 1.4, 1.8, 2.3, 3.0)

# Six assets: the expected yearly return, the volatility, and the correlations. A portfolio of PICK of them has the
# cost RISK x'Cx - r'x + PENALTY (sum x - PICK)^2, which is small for a high return, a low risk and PICK assets.
ASSETS = (("Bonds", 0.03, 0.04), ("Gold", 0.05, 0.15), ("Tech", 0.12, 0.25), ("Energy", 0.08, 0.20),
          ("Banks", 0.07, 0.18), ("Retail", 0.06, 0.14))
CORRELATION = ((1.0, 0.1, -0.1, 0.0, 0.1, 0.0), (0.1, 1.0, 0.0, 0.2, -0.1, 0.0), (-0.1, 0.0, 1.0, 0.3, 0.5, 0.4),
               (0.0, 0.2, 0.3, 1.0, 0.4, 0.2), (0.1, -0.1, 0.5, 0.4, 1.0, 0.5), (0.0, 0.0, 0.4, 0.2, 0.5, 1.0))
PICK, RISK, PENALTY = 3, 2.0, 1.0


QEC_RATES = (0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2)
QEC_SHOTS = 10000


def portfolio_rows():
    """The cost as rows (i, j, w): w x_i x_j, and for i = j: w x_i. The constant PENALTY PICK^2 is left out."""
    n = len(ASSETS)
    cov = [[CORRELATION[i][j] * ASSETS[i][2] * ASSETS[j][2] for j in range(n)] for i in range(n)]
    rows = [(i, i, round(RISK * cov[i][i] - ASSETS[i][1] + PENALTY * (1 - 2 * PICK), 6)) for i in range(n)]
    rows += [(i, j, round(2 * RISK * cov[i][j] + 2 * PENALTY, 6)) for i in range(n) for j in range(i + 1, n)]
    return rows


def put(ws, ref, value, font=TEXT, fill=None, fmt=None, wrap=False):
    c = ws[ref]
    c.value = value
    c.font = font
    if fill:
        c.fill = fill
    if fmt:
        c.number_format = fmt
    if wrap:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    return c


def inp(ws, ref, value, fmt=None):
    return put(ws, ref, value, INPUT, INPUT_FILL, fmt)


def head(ws, row, col, names):
    for i, n in enumerate(names):
        put(ws, ws.cell(row=row, column=col + i).coordinate, n, BOLD, HEAD_FILL)


def array(ws, ref, formula, fmt=None):
    """An array formula over ref (it fills the range in every version of Excel)."""
    first = ref.split(":")[0]
    ws[first] = ArrayFormula(ref, formula)
    for row in ws[ref]:
        for c in row:
            c.font = TEXT
            if fmt:
                c.number_format = fmt


def widths(ws, **w):
    for col, width in w.items():
        ws.column_dimensions[col].width = width


def backend_cell(ws, ref="B3"):
    put(ws, "A3", "Backend", BOLD)
    inp(ws, ref, "exact")
    dv = DataValidation(type="list", formula1=BACKENDS, allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(ref)


def finish(chart, title, x, y, width=16, height=8.5):
    chart.title = title
    chart.x_axis.title = x
    chart.y_axis.title = y
    chart.width, chart.height = width, height
    chart.roundedCorners = False
    chart.legend = None
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.x_axis.crosses = "min"                  # the axes at the left and the bottom, not through the curve
    chart.y_axis.crosses = "min"
    for t in (chart.title, chart.x_axis.title, chart.y_axis.title):
        if t is not None:
            t.overlay = False


def build():
    wb = Workbook()

    # ---------------------------------------------------------------- Start
    ws = wb.active
    ws.title = "Start"
    widths(ws, A=24, B=110)
    put(ws, "A1", "QNative for Excel", TITLE)
    put(ws, "A2", "Quantum computing in worksheet cells. The functions run on libqarm, the QISA runtime, inside the "
                  "add-in qnative.xll.", TEXT)
    put(ws, "A4", "Add-in", BOLD)
    put(ws, "B4", "=QNATIVE()")
    put(ws, "B5", "An error in the cell above means that the add-in is not loaded yet.", NOTE)
    put(ws, "A7", "Load the add-in", BOLD)
    put(ws, "B7", "1. Save qnative.xll on this computer. If it was downloaded: right-click it, Properties, tick "
                  "Unblock, OK.")
    put(ws, "B8", "2. In Excel: File > Options > Add-ins > Manage: Excel Add-ins > Go > Browse, and choose qnative.xll.")
    put(ws, "B9", "3. Press Ctrl+Alt+F9 to calculate this workbook.")
    put(ws, "A11", "The sheets", BOLD)
    for i, (name, what) in enumerate((
            ("Search", "QSEARCH, QMIN, QCOUNT, QPERIOD: Grover's search and its relatives on a formula, no gates"),
            ("Random", "QRAND: random numbers; measured on a quantum computer when the backend is one"),
            ("Circuit", "QCOUNTS: a circuit of gates, measured; a chart of the outcomes"),
            ("Molecule", "QENERGY, QVQE: the energy of the hydrogen molecule, and its lowest value"),
            ("Atoms", "QMOLECULE, QUCCSD: a molecule from its atoms' positions (water), and its energy"),
            ("Bond", "the hydrogen molecule's energy as its bond is stretched, each point from its geometry"),
            ("Dynamics", "QEVOLVE: four spins after a field is switched on"),
            ("Lattice", "QLATTICE: a ring of spins (the Ising model) from its couplings, and its ground state"),
            ("Portfolio", "QAOA, QANNEAL: three of six assets, chosen for a high return and a low risk"),
            ("Error correction", "QEC: a logical qubit in a code, against the physical error rate; the threshold"))):
        put(ws, f"A{12 + i}", name)
        put(ws, f"B{12 + i}", what)
    put(ws, "A22", "Cells to edit", BOLD)
    inp(ws, "A23", "an input")
    put(ws, "B23", "Yellow cells with blue text are inputs: change them and the results follow.")
    put(ws, "A25", "Backends", BOLD)
    for i, (name, what) in enumerate((
            ("exact", "exact results, computed on this computer (the default)"),
            ("simulator", "measurements sampled on this computer: results have shot noise"),
            ("ibm", "an IBM quantum computer; needs config.json beside qnative.xll (config.example.json shows it)"),
            ("qdmi", "a device behind QDMI (Munich Quantum Software Stack); needs config.json too"))):
        put(ws, f"A{26 + i}", name)
        put(ws, f"B{26 + i}", what)
    put(ws, "B30", "Nothing is sent to a quantum computer unless a Backend cell says ibm or qdmi, or the Annealer cell "
                   "dwave. Excel waits while "
                   "a job runs.", NOTE)
    put(ws, "A32", "Functions", BOLD)
    for i, f in enumerate(("QNATIVE([backend])", "QRAND([rows], [columns], [backend])",
                           "QCOUNTS(circuit, [shots], [backend], [outcomes], [oracle])",
                           "QENERGY(hamiltonian, ansatz, parameters, [shots], [backend])",
                           "QVQE(hamiltonian, ansatz, [start], [backend], [iterations])",
                           "QEVOLVE(hamiltonian, observable, times, [initial], [accuracy], [backend])",
                           "QAOA(cost, [layers], [shots], [backend], [iterations])",
                           "QMOLECULE(geometry, [options], [charge], [multiplicity], [electrons], [orbitals])",
                           "QUCCSD(electrons, orbitals, [mapping], [multiplicity], [excitations])",
                           "QEC(code, distance, [rounds], [noise], [shots], [backend])",
                           "QANNEAL(cost, [reads], [backend])",
                           "QLATTICE(model, lattice, [parameters], [options])",
                           "QSEARCH(f, [bits])", "QMIN(f, [bits])", "QCOUNT(f, [bits])", "QPERIOD(f, [bits])",
                           "QAMPEST(g, [bits], [k])", "QCOLLISION(f, [bits])", "QSIMON(f, [bits])", "QBV(f, [bits])")):
        put(ws, f"B{32 + i}", f)                     # text: no "=" in front

    # ---------------------------------------------------------------- Search
    ws = wb.create_sheet("Search")
    widths(ws, A=34, B=26, C=14, D=50)
    put(ws, "A1", "Grover's search without gates (QSEARCH)", TITLE)
    put(ws, "A2", "Write what you look for as a formula in x. QSEARCH builds the oracle from it and runs Grover's "
                  "search; QMIN, QCOUNT, QPERIOD, QAMPEST, QCOLLISION, QSIMON and QBV are its relatives. The answer is checked on the formula.", TEXT)
    head(ws, 4, 1, ("", "Formula f(x)", "Bits of x"))
    rows = (("Search: an x with f(x) true", "x = 5", 3, "=QSEARCH(B5,C5)", "QSEARCH"),
            ("Search: a harder condition", "x mod 7 = 3 and x > 20", 8, "=QSEARCH(B6,C6)", "QSEARCH"),
            ("Minimum: the x with the least f(x), and f(x)", "(x - 11)^2 + 4", 5, "=QMIN(B7,C7)", "QMIN"),
            ("Count: how many x, and the error bound", "x mod 3 = 0", 6, "=QCOUNT(B8,C8)", "QCOUNT"),
            ("Period: the r with f(x + r) = f(x)", "7^x mod 15", 8, "=QPERIOD(B9,C9)", "QPERIOD"),
            ("Mean of g(x), and the error bound", "x mod 10", 6, "=QAMPEST(B10,C10)", "QAMPEST"),
            ("Collision: two x with the same f(x)", "x*x mod 17", 5, "=QCOLLISION(B11,C11)", "QCOLLISION"),
            ("Simon: the s with f(x) = f(x xor s)", "min(x, x xor 6)", 4, "=QSIMON(B12,C12)", "QSIMON"),
            ("Bernstein-Vazirani: the s in s.x mod 2", "popcount(x & 5) mod 2", 4, "=QBV(B13,C13)", "QBV"))
    head(ws, 4, 4, ("Answer",))
    for r, (what, f, bits, formula, _) in enumerate(rows):
        put(ws, f"A{5 + r}", what, BOLD)
        inp(ws, f"B{5 + r}", f)
        inp(ws, f"C{5 + r}", bits, "0")
        if formula.startswith(("=QMIN", "=QCOUNT", "=QAMPEST", "=QCOLLISION")):
            array(ws, f"D{5 + r}:E{5 + r}", formula)
        else:
            put(ws, f"D{5 + r}", formula, fmt="0")
    put(ws, "A15", "In a formula: x, whole numbers, + - * / mod ^, = <> < > <= >=, and, or, not, xor, & |, ( ), abs, gcd, "
                   "powmod, popcount, min, max. x runs from 0 to "
                   "2^bits - 1. In place of a formula, a column of the values f(0), f(1), ... works too.", NOTE)
    put(ws, "A16", "Period finding is the quantum part of Shor's algorithm: 7^x mod 15 has the period 4, and 15 = 3 x 5 "
                   "follows from it.", NOTE)

    # ---------------------------------------------------------------- Random
    ws = wb.create_sheet("Random")
    widths(ws, A=24, B=14, C=14, D=14, E=14)
    put(ws, "A1", "Random numbers", TITLE)
    put(ws, "A2", "QRAND gives numbers from 0 to 1. Ctrl+Alt+F9 draws new ones.", TEXT)
    backend_cell(ws)
    put(ws, "A5", "One number", BOLD)
    put(ws, "B5", "=QRAND(1,1,$B$3)", fmt="0.000000")
    put(ws, "A6", "A die (1 to 6)", BOLD)
    put(ws, "B6", "=INT(QRAND(1,1,$B$3)*6)+1", fmt="0")
    put(ws, "A8", "A table of numbers", BOLD)
    array(ws, "B9:E13", "=QRAND(5,4,$B$3)", "0.000000")
    put(ws, "A15", "On exact and simulator these are pseudo-random numbers. With ibm or qdmi each number comes from "
                   "8 bytes measured on qubits in superposition.", NOTE)

    # ---------------------------------------------------------------- Circuit
    ws = wb.create_sheet("Circuit")
    widths(ws, A=24, B=10, C=10, D=4, E=12, F=10, G=10)
    put(ws, "A1", "A circuit: three entangled qubits (a GHZ state)", TITLE)
    put(ws, "A2", "Each row is a gate. h puts qubit 0 in superposition, cx copies it onto the next qubit. Measured, "
                  "the three qubits always agree.", TEXT)
    backend_cell(ws)
    put(ws, "A4", "Shots", BOLD)
    inp(ws, "B4", 1000, "0")
    head(ws, 6, 1, ("Gate", "Qubit", "Qubit"))
    gates = (("h", 0, None), ("cx", 0, 1), ("cx", 1, 2), (None, None, None), (None, None, None))
    for r, g in enumerate(gates):
        for c, v in enumerate(g):
            inp(ws, ws.cell(row=7 + r, column=1 + c).coordinate, v)
    put(ws, "A12", "Add gates in the empty rows.", NOTE)
    head(ws, 6, 5, ("Outcome", "Count", "Share"))
    for i in range(8):
        put(ws, f"E{7 + i}", format(i, "03b"))
        put(ws, f"G{7 + i}", f"=IF(SUM($F$7:$F$14)=0,0,F{7 + i}/SUM($F$7:$F$14))", fmt="0.0%")
    array(ws, "F7:F14", "=QCOUNTS($A$7:$C$11,$B$4,$B$3,$E$7:$E$14)", "0")
    put(ws, "A14", "Gates: x y z h s sdg t tdg sx (a qubit, or a range such as 0-7); rx ry rz (a qubit, an angle such as "
                   "pi/2); cx cz swap (two qubits); ccx (three); qft, iqft (a range); oracle, phase (QCOUNTS' oracle).", NOTE)
    put(ws, "A15", "The last character of an outcome is qubit 0.", NOTE)
    put(ws, "A17", "The same circuit as text", BOLD)
    head(ws, 18, 1, ("Outcome", "Count"))
    array(ws, "A19:B20", '=QCOUNTS("h 0; cx 0 1; cx 1 2",$B$4,$B$3)', "0")
    chart = BarChart()
    chart.type = "col"
    chart.add_data(Reference(ws, min_col=6, min_row=7, max_row=14), titles_from_data=False)
    chart.set_categories(Reference(ws, min_col=5, min_row=7, max_row=14))
    finish(chart, "Outcomes of the circuit", "Outcome", "Count")
    ws.add_chart(chart, "I5")

    # ---------------------------------------------------------------- Molecule
    ws = wb.create_sheet("Molecule")
    widths(ws, A=30, B=22, C=14, D=10, E=10, F=20, G=4, H=14, I=14)
    put(ws, "A1", "The hydrogen molecule's energy (VQE)", TITLE)
    put(ws, "A2", "A circuit with one angle, theta, prepares a state of two qubits; QENERGY gives its energy. The "
                  "lowest energy is the molecule's ground state.", TEXT)
    backend_cell(ws)
    head(ws, 5, 1, ("Pauli term", "Coefficient (Ha)"))
    for r, (p, c) in enumerate(H2):
        inp(ws, f"A{6 + r}", p)
        inp(ws, f"B{6 + r}", c, "0.000000")
    head(ws, 5, 4, ("Gate", "Qubit", "Qubit or parameter"))
    for r, g in enumerate((("ry", 0, "p0"), ("x", 1, None), ("cx", 0, 1))):
        for c, v in enumerate(g):
            inp(ws, ws.cell(row=6 + r, column=4 + c).coordinate, v)
    head(ws, 5, 8, ("theta (rad)", "Energy (Ha)"))
    for i in range(33):
        inp(ws, f"H{6 + i}", round(-math.pi + i * math.pi / 16, 4), "0.0000")
    array(ws, "I6:I38", "=QENERGY($A$6:$B$11,$D$6:$F$8,$H$6:$H$38,,$B$3)", "0.000000")
    head(ws, 13, 2, ("Energy (Ha)", "theta (rad)"))
    put(ws, "A14", "Lowest energy found (QVQE)", BOLD)
    array(ws, "B14:C14", "=QVQE($A$6:$B$11,$D$6:$F$8)", "0.000000")
    put(ws, "A15", "Exact ground state (Ha)", BOLD)
    inp(ws, "B15", H2_EXACT, "0.000000")
    put(ws, "A16", "Difference (mHa)", BOLD)
    put(ws, "B16", "=(B14-B15)*1000", fmt="0.000")
    put(ws, "A18", "The Hamiltonian: H2 at 0.735 Angstrom, STO-3G basis, parity mapping with two qubits removed by "
                   "symmetry; the last II term is the nuclear repulsion.", NOTE)
    put(ws, "A19", "Source of the coefficients and of the exact value: the QNative H2 example (examples/qarm/h2_vqe.c).", NOTE)
    put(ws, "A20", "QVQE runs on the exact backend here. On ibm or qdmi each step of its optimizer is a job, so it "
                   "asks for the number of iterations.", NOTE)
    chart = ScatterChart()
    chart.style = 13
    s = Series(Reference(ws, min_col=9, min_row=6, max_row=38), Reference(ws, min_col=8, min_row=6, max_row=38))
    s.marker.symbol = "none"
    s.smooth = True
    chart.series.append(s)
    finish(chart, "Energy of H2 against theta", "theta (rad)", "Energy (Ha)")
    ws.add_chart(chart, "K5")

    # ---------------------------------------------------------------- Atoms
    ws = wb.create_sheet("Atoms")
    widths(ws, A=30, B=14, C=12, D=12, E=4, F=26, G=16, H=4, I=14, J=18)
    put(ws, "A1", "A molecule from its atoms (QMOLECULE, QUCCSD)", TITLE)
    put(ws, "A2", "The atoms' positions are all that is given. QMOLECULE does the chemistry (a Hartree-Fock calculation) and "
                  "writes the molecule's energy as a Hamiltonian on qubits; QVQE finds its lowest energy with the UCCSD circuit.", TEXT)
    head(ws, 4, 1, ("Atom", "X (Angstrom)", "Y", "Z"))
    for r in range(ATOM_ROWS):
        atom = WATER[r] if r < len(WATER) else (None, None, None, None)
        for c, v in enumerate(atom):
            inp(ws, ws.cell(row=5 + r, column=1 + c).coordinate, v, "0.0000" if c else None)
    last = 4 + ATOM_ROWS
    put(ws, "A14", "Charge", BOLD)
    inp(ws, "B14", 0)
    put(ws, "A15", "Multiplicity (1: all electrons paired)", BOLD)
    inp(ws, "B15", 1)
    put(ws, "A16", "Active electrons", BOLD)
    inp(ws, "B16", WATER_ACTIVE[0])
    put(ws, "A17", "Active orbitals (2 qubits each)", BOLD)
    inp(ws, "B17", WATER_ACTIVE[1])
    molecule = f"$A$5:$D${last},{{}},$B$14,$B$15,$B$16,$B$17"
    head(ws, 4, 6, ("The calculation", "Value"))
    array(ws, "F5:G13", "=QMOLECULE(" + molecule.format('"info"') + ")")
    for r in (11, 12):
        ws[f"G{r}"].number_format = "0.000000"
    put(ws, "A19", "Hartree-Fock energy (Ha)", BOLD)
    put(ws, "B19", "=G12", fmt="0.000000")
    put(ws, "A20", "Energy by VQE with UCCSD (Ha)", BOLD)
    array(ws, "B20:B20", "=QVQE(QMOLECULE(" + molecule.format("") + "),QUCCSD($G$7,$G$8,,$B$15))", "0.000000")
    put(ws, "A21", "Correlation energy (mHa)", BOLD)
    put(ws, "B21", "=(B20-B19)*1000", fmt="0.000")
    put(ws, "A22", "Exact in this active space (Ha)", BOLD)
    inp(ws, "B22", WATER_EXACT, "0.000000")
    put(ws, "A23", "Difference (mHa)", BOLD)
    put(ws, "B23", "=(B20-B22)*1000", fmt="0.000")
    head(ws, 4, 9, ("Pauli term", "Coefficient (Ha)"))
    array(ws, f"I5:J{4 + WATER_TERMS}", "=QMOLECULE(" + molecule.format("") + ")")
    for r in range(5, 5 + WATER_TERMS):
        ws[f"J{r}"].number_format = "0.000000"
    for r, text in enumerate((
            "Water in the STO-3G basis set has 10 electrons in 7 orbitals: 14 qubits. Here 4 electrons in 4 orbitals are "
            "active (8 qubits); the others stay in their Hartree-Fock orbitals.",
            "The exact value is the lowest energy of this Hamiltonian (PySCF's CASCI gives the same number). UCCSD is "
            "exact for two electrons and very close for more.",
            "Columns I and J show the Hamiltonian for this molecule; the energy in B20 is computed from the atoms "
            "themselves. For another molecule the number of terms differs (\"Pauli terms\" in the calculation).",
            "Elements H to Ar. The second argument of QMOLECULE takes words: 6-31g (a larger basis set), parity or "
            "bravyi-kitaev (other mappings to qubits), bohr, frozen-core.")):
        put(ws, f"A{25 + r}", text, NOTE)

    # ---------------------------------------------------------------- Bond
    ws = wb.create_sheet("Bond")
    widths(ws, A=10, B=14, C=10, D=12, E=4, F=16, G=20, H=20, I=18)
    put(ws, "A1", "Stretching the hydrogen molecule", TITLE)
    put(ws, "A2", "Each pair of rows is the molecule at one distance between its atoms. Hartree-Fock, the classical "
                  "method, is close near the bond length and fails as the bond breaks; VQE follows the exact energy.", TEXT)
    head(ws, 4, 1, ("Atom", "X (Angstrom)", "Y", "Z"))
    head(ws, 4, 6, ("Distance (A)", "Hartree-Fock (Ha)", "VQE with UCCSD (Ha)", "Correlation (mHa)"))
    for k, d in enumerate(H2_DISTANCES):
        top = 5 + 2 * k
        for c, v in enumerate(("H", 0, 0, 0)):
            inp(ws, ws.cell(row=top, column=1 + c).coordinate, v)
        for c, v in enumerate(("H", 0, 0, d)):
            inp(ws, ws.cell(row=top + 1, column=1 + c).coordinate, v, "0.000" if c == 3 else None)
        row = 5 + k
        put(ws, f"F{row}", f"=D{top + 1}", fmt="0.000")
        array(ws, f"G{row}:G{row}", f'=INDEX(QMOLECULE($A${top}:$D${top + 1},"info"),8,2)', "0.000000")
        array(ws, f"H{row}:H{row}", f'=QVQE(QMOLECULE($A${top}:$D${top + 1},"parity"),QUCCSD(2,2,"parity"))', "0.000000")
        put(ws, f"I{row}", f"=(H{row}-G{row})*1000", fmt="0.0")
    end = 4 + len(H2_DISTANCES)
    put(ws, f"F{end + 2}", "The distance of a point is the Z of its second atom (column D): change it there.", NOTE)
    put(ws, f"F{end + 3}", "With the parity mapping the hydrogen molecule takes 2 qubits. The lowest point of the VQE "
                           "curve is the bond length, 0.74 Angstrom.", NOTE)
    chart = ScatterChart()
    chart.style = 13
    for col, name in ((7, "Hartree-Fock"), (8, "VQE")):
        s = Series(Reference(ws, min_col=col, min_row=5, max_row=end), Reference(ws, min_col=6, min_row=5, max_row=end), title=name)
        s.marker.symbol = "circle"
        s.marker.size = 5
        chart.series.append(s)
    finish(chart, "Energy of H2 against the distance of its atoms", "Distance (Angstrom)", "Energy (Ha)")
    chart.legend = Legend()
    chart.legend.position = "b"
    chart.legend.overlay = False
    ws.add_chart(chart, f"F{end + 5}")

    # ---------------------------------------------------------------- Dynamics
    ws = wb.create_sheet("Dynamics")
    widths(ws, A=24, B=14, C=4, D=14, E=14, F=4, G=10, H=16)
    put(ws, "A1", "Four spins after a field is switched on (time evolution)", TITLE)
    put(ws, "A2", "The spins start all up (0000). Neighbours are coupled (the ZZ terms); the field (the X terms) "
                  "turns them. QEVOLVE gives the average magnetization at each time.", TEXT)
    backend_cell(ws)
    put(ws, "A4", "Accuracy", BOLD)
    inp(ws, "B4", 0.001, "0.0000")
    head(ws, 6, 1, ("Hamiltonian term", "Coefficient"))
    terms = [("ZZII", -1), ("IZZI", -1), ("IIZZ", -1), ("XIII", -0.8), ("IXII", -0.8), ("IIXI", -0.8), ("IIIX", -0.8)]
    for r, (p, c) in enumerate(terms):
        inp(ws, f"A{7 + r}", p)
        inp(ws, f"B{7 + r}", c, "0.00")
    head(ws, 6, 4, ("Observable", "Coefficient"))
    for r, p in enumerate(("ZIII", "IZII", "IIZI", "IIIZ")):
        inp(ws, f"D{7 + r}", p)
        inp(ws, f"E{7 + r}", 0.25, "0.00")
    head(ws, 6, 7, ("Time", "Magnetization"))
    for i in range(31):
        inp(ws, f"G{7 + i}", round(0.1 * i, 1), "0.0")
    array(ws, "H7:H37", '=QEVOLVE($A$7:$B$13,$D$7:$E$10,$G$7:$G$37,"0000",$B$4,$B$3)', "0.0000")
    put(ws, "A15", "Each value is within the accuracy of the exact one. A Pauli string's last character is spin 0.", NOTE)
    chart = ScatterChart()
    chart.style = 13
    s = Series(Reference(ws, min_col=8, min_row=7, max_row=37), Reference(ws, min_col=7, min_row=7, max_row=37))
    s.marker.symbol = "none"
    s.smooth = True
    chart.series.append(s)
    finish(chart, "Average magnetization against time", "Time", "Magnetization")
    ws.add_chart(chart, "J5")

    # ---------------------------------------------------------------- Lattice
    ws = wb.create_sheet("Lattice")
    widths(ws, A=30, B=14, C=4, D=16, E=14, F=4, G=22, H=12)
    put(ws, "A1", "A ring of spins from its couplings (QLATTICE)", TITLE)
    put(ws, "A2", "The Ising model in a transverse field: neighbours are coupled (J), and a field (h) turns the spins. "
                  "QLATTICE writes the Hamiltonian and a circuit for it; QVQE finds the ground state's energy.", TEXT)
    head(ws, 4, 1, ("Parameter", "Value"))
    for r, (name, value) in enumerate(LATTICE_PARAMETERS):
        inp(ws, f"A{5 + r}", name)
        inp(ws, f"B{5 + r}", value, "0.00")
    put(ws, "A8", "Sites", BOLD)
    inp(ws, "B8", LATTICE_SITES)
    lattice = '"ising",$B$8,$A$5:$B$6'
    put(ws, "A10", "Ground state's energy by VQE", BOLD)
    array(ws, "B10:B10", f'=QVQE(QLATTICE({lattice},"periodic"),QLATTICE({lattice},"periodic ansatz 3"))', "0.000000")
    put(ws, "A11", "Exact", BOLD)
    inp(ws, "B11", LATTICE_EXACT, "0.000000")
    head(ws, 4, 4, ("Pauli term", "Coefficient"))
    array(ws, f"D5:E{5 + 2 * LATTICE_SITES}", f'=QLATTICE({lattice},"periodic")')
    head(ws, 4, 7, ("The model", "Value"))
    array(ws, "G5:H9", f'=QLATTICE({lattice},"periodic info")')
    for r, text in enumerate((
            "Other models: heisenberg, xy, hubbard. Other lattices: \"4x3\" (a rectangle), or a range with a row for each "
            "bond; without the option periodic the ring is an open chain.",
            "With more sites or another field the Hamiltonian has other rows (\"Pauli terms\" in column H): "
            "select a range of that many rows for it. For a longer chain give the circuit more layers (\"ansatz 4\").",
            "The exact value is the lowest energy of this Hamiltonian for a ring of 6 sites with J = 1 and h = 1, "
            "where the chain is between a magnet and a paramagnet.")):
        put(ws, f"A{13 + r}", text, NOTE)

    # ---------------------------------------------------------------- Portfolio
    ws = wb.create_sheet("Portfolio")
    widths(ws, A=12, B=12, C=14, D=4, E=14, F=14, G=14, H=14, I=4, J=12, K=14)
    put(ws, "A1", "Three of six assets (QAOA)", TITLE)
    put(ws, "A2", "Each asset is a bit: 1 when it is in the portfolio. The cost of a choice is low for a high return, a "
                  "low risk and exactly three assets. QAOA looks for the bits with the lowest cost.", TEXT)
    backend_cell(ws)
    head(ws, 5, 1, ("Asset i", "Asset j", "Cost w"))
    rows = portfolio_rows()
    for r, (i, j, w) in enumerate(rows):
        inp(ws, f"A{6 + r}", i)
        inp(ws, f"B{6 + r}", j)
        inp(ws, f"C{6 + r}", w, "0.0000")
    last = 5 + len(rows)
    head(ws, 5, 5, ("Bits", "Cost", "Share of shots", "Mean cost"))
    array(ws, "E6:H6", f"=QAOA($A$6:$C${last},,,$B$3)")
    put(ws, "J3", "Annealer", BOLD)                 # QANNEAL's backend: exact (simulated annealing) or dwave
    inp(ws, "K3", "exact")
    dv = DataValidation(type="list", formula1='"exact,dwave"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("K3")
    array(ws, "E7:H7", f"=QANNEAL($A$6:$C${last},,$K$3)")
    put(ws, "J6", "QAOA (gates)", NOTE)
    put(ws, "J7", "QANNEAL (annealing)", NOTE)
    for r in (6, 7):
        for c, fmt in (("F", "0.0000"), ("G", "0.0%"), ("H", "0.0000")):
            ws[f"{c}{r}"].number_format = fmt
    head(ws, 8, 5, ("Asset", "Return", "Volatility", "In the portfolio"))
    for i, (name, ret, vol) in enumerate(ASSETS):
        put(ws, f"E{9 + i}", f"{i}: {name}")
        put(ws, f"F{9 + i}", ret, fmt="0%")
        put(ws, f"G{9 + i}", vol, fmt="0%")
        put(ws, f"H{9 + i}", f'=IF(MID($E$6,{len(ASSETS) - i},1)="1","yes","")')     # the last bit is asset 0
    put(ws, "E16", "A row (i, i, w) is the cost of holding asset i; a row (i, j, w) is the extra cost of holding both.", NOTE)
    put(ws, "E17", f"Here w(i, i) = {RISK:g} variance - return - {PENALTY * (2 * PICK - 1):g} and w(i, j) = {2 * RISK:g} "
                   f"covariance + {2 * PENALTY:g}: the cost {RISK:g} risk - return + {PENALTY:g} (count - {PICK})^2, without its constant.", NOTE)
    put(ws, "E18", "QAOA is a heuristic: the bits are the best it measured. With these costs they are the best of "
                   "all 64 choices. Change a cost, and the choice follows.", NOTE)
    put(ws, "E19", "On ibm or qdmi the circuit's angles are found on this computer and one job measures the circuit.", NOTE)
    put(ws, "E20", "Row 7 solves the same cost by annealing (QANNEAL): with the Annealer cell (K3) set to dwave, on a "
                   "D-Wave quantum annealer; Share is then the share of its reads.", NOTE)

    # ---------------------------------------------------------------- Error correction
    ws = wb.create_sheet("Error correction")
    widths(ws, A=16, B=13, C=11, D=13, E=11, F=13, G=11, H=4, I=13, J=11)
    put(ws, "A1", "A logical qubit against its errors (QEC)", TITLE)
    put(ws, "A2", "A code keeps one logical qubit in several physical ones and corrects their errors. Each row is a "
                  "physical error rate; each cell, how often the logical qubit still came out wrong.", TEXT)
    put(ws, "A3", "Shots", BOLD)
    inp(ws, "B3", QEC_SHOTS)
    put(ws, "B4", "Repetition code", BOLD)
    put(ws, "I4", "Surface code", BOLD)
    head(ws, 5, 1, ("Error rate p",))
    for col, d in (("B", 3), ("D", 5), ("F", 7)):
        inp(ws, f"{col}5", d)
        put(ws, f"{chr(ord(col) + 1)}5", "±", BOLD)
    inp(ws, "I5", 3)
    put(ws, "J5", "±", BOLD)
    for r, p in enumerate(QEC_RATES):
        row = 6 + r
        inp(ws, f"A{row}", p, "0.000")
        for col in ("B", "D", "F"):
            array(ws, f"{col}{row}:{chr(ord(col) + 1)}{row}", f'=QEC("repetition",{col}$5,,$A{row},$B$3)', "0.0E+00")
        array(ws, f"I{row}:J{row}", f'=QEC("surface",$I$5,,$A{row},$B$3)', "0.0E+00")
    last = 5 + len(QEC_RATES)
    put(ws, f"A{last + 2}", "The distance (3, 5, 7) is the row's header: a larger one corrects more errors at once. "
                            "Below a threshold rate, a larger distance makes the logical qubit better; above it, worse.", NOTE)
    put(ws, f"A{last + 3}", "Each run measures the code's checks for as many rounds as its distance, on the simulator with "
                            "noise p (p for two-qubit gates and readout, p/10 for one-qubit gates), and corrects by matching.", NOTE)
    chart = ScatterChart()
    for col, name in (("B", "repetition, d = 3"), ("D", "repetition, d = 5"), ("F", "repetition, d = 7"), ("I", "surface, d = 3")):
        c = ord(col) - 64
        se = Series(Reference(ws, min_col=c, min_row=6, max_row=last), Reference(ws, min_col=1, min_row=6, max_row=last), title=name)
        se.marker.symbol = "circle"
        chart.series.append(se)
    chart.x_axis.scaling.logBase = 10
    chart.y_axis.scaling.logBase = 10
    finish(chart, "Logical error rate against the physical error rate", "Physical error rate p", "Logical error rate")
    ws.add_chart(chart, "L4")

    wb.calculation.fullCalcOnLoad = True          # Excel calculates everything when it opens the file
    return wb


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "QNative-demo.xlsx")
    build().save(out)
    print(out)
