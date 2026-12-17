#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Writes examples/excel/QNative-ibm-hardware.xlsx: two experiments to run on an IBM quantum computer from Excel and
to publish with their job numbers.

    python3 bindings/excel/make_hardware.py [OUTPUT.xlsx]

  GHZ     a ladder of GHZ states on 5, 10, 20, 50 and 100 qubits: how often all qubits agree, and the parity
          in the X basis, against the number of qubits. Each rung is a job, switched on by its own Backend cell.
  Ising   a chain of 64 spins after a quench, one QEVOLVE formula of four Trotter steps (readout correction on),
          next to the exact curve for 64 spins, the same four steps without noise, and the exact curve for 16 spins.
  Jobs    =QNATIVE("jobs"): the time, number and device of every job the add-in sent, and what to write down.

Nothing is sent to a quantum computer as the workbook is written: the Backend cells of the device runs say off.
tests/test_excel_hardware.py runs every formula of the add-in through it, with a mock of IBM's API. Needs openpyxl."""
import os
import sys

from openpyxl import Workbook
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.chart.legend import Legend
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as col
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
BACKENDS = '"off,exact,simulator,ibm,qdmi"'

GHZ = (5, 10, 20, 50, 100)                       # the rungs of the ladder
GHZ_LOCAL = 20                                   # the rungs this computer can run (24 qubits at most): exact at first
SHOTS = 1000
RAW = 1024                                       # rows for a rung's outcomes: as many as its shots can give
RAW_ROW = 5                                      # the first of them on the sheet GHZ raw

SPINS, STEPS = 64, 4                             # the chain on the device, and its Trotter steps
SMALL = 16                                       # QEVOLVE's exact chain (it refuses 20 spins and more)
TIMES = tuple(round(0.1 * k, 1) for k in range(1, 11))
ISING_SHOTS = 2000
# The mean of Z over the chain of H = sum X_i X_i+1 + sum Z_i from |00...0>, by free fermions (the Jordan-Wigner
# transformation): exactly, and as the sheet's four Trotter steps without noise. tests/test_excel_hardware.py
# computes both again.
EXACT_64 = (0.961655, 0.858341, 0.720764, 0.587131, 0.489473, 0.443347, 0.444781, 0.475036, 0.510383, 0.532267)
TROTTER_64 = (0.961623, 0.857874, 0.718724, 0.581892, 0.479687, 0.428678, 0.42602, 0.453355, 0.486125, 0.504024)
JOB_ROWS = 40


def ghz_circuit(n, x_basis=False):
    """Rows (gate, qubit, qubit): h on the middle qubit, then cx outwards on both sides, so the depth is n / 2 and
    not n; x_basis: h on every qubit before the measurement."""
    m = n // 2
    rows, a, b = [("h", m, None)], m, m
    while a > 0 or b < n - 1:
        if b < n - 1:
            rows.append(("cx", b, b + 1))
            b += 1
        if a > 0:
            rows.append(("cx", a, a - 1))
            a -= 1
    if x_basis:
        rows.append(("h", f"0-{n - 1}", None))
    return rows


def pauli(n, i, p):
    """p on qubit i, and on the next ones when p has more letters; the last character is qubit 0."""
    return "I" * (n - len(p) - i) + p + "I" * i


def chain(n):
    """H = sum Z_i + sum X_i X_i+1, its terms in the order QEVOLVE's Trotter steps apply them: the fields, the even
    bonds, the odd bonds. Terms that share no spin then run side by side on a device, and the steps join where one
    ends and the next begins: four steps are 16 layers of two-qubit gates, not a staircase along the chain."""
    return ([(pauli(n, i, "Z"), 1) for i in range(n)] + [(pauli(n, i, "XX"), 1) for i in range(0, n - 1, 2)] +
            [(pauli(n, i, "XX"), 1) for i in range(1, n - 1, 2)])


def mean_z(n):
    return [(pauli(n, i, "Z"), 1 / n) for i in range(n)]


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


def head(ws, row, column, names):
    for i, n in enumerate(names):
        put(ws, f"{col(column + i)}{row}", n, BOLD, HEAD_FILL)


def array(ws, ref, formula, fmt=None):
    first = ref.split(":")[0]
    ws[first] = ArrayFormula(ref, formula)
    for row in ws[ref]:
        for c in row:
            c.font = TEXT
            if fmt:
                c.number_format = fmt


def table(ws, row, column, rows, fmt=None):
    """Rows of values from (row, column) down; returns the range."""
    for r, values in enumerate(rows):
        for c, v in enumerate(values):
            if v is not None:
                put(ws, f"{col(column + c)}{row + r}", v, fmt=fmt if isinstance(v, float) else None)
    return f"${col(column)}${row}:${col(column + len(rows[0]) - 1)}${row + len(rows) - 1}"


def backend(ws, ref, value):
    inp(ws, ref, value)
    dv = DataValidation(type="list", formula1=BACKENDS, allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(ref)


def finish(chart, title, x, y, width=17, height=9):
    chart.title = title
    chart.x_axis.title = x
    chart.y_axis.title = y
    chart.width, chart.height = width, height
    chart.roundedCorners = False
    chart.legend = Legend()
    chart.legend.position = "b"
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.x_axis.crosses = "min"
    chart.y_axis.crosses = "min"
    for t in (chart.title, chart.x_axis.title, chart.y_axis.title):
        t.overlay = False


def series(chart, ws, xcol, ycol, r0, r1, title, line=True):
    s = Series(Reference(ws, min_col=ycol, min_row=r0, max_row=r1), Reference(ws, min_col=xcol, min_row=r0, max_row=r1),
               title=title)
    s.marker.symbol = "circle"
    s.marker.size = 6
    if not line:
        s.graphicalProperties.line.noFill = True
    chart.series.append(s)


def lines(ws, row, texts, font=TEXT):
    for i, t in enumerate(texts):
        put(ws, f"A{row + i}", t, font)
    return row + len(texts)


def build():
    wb = Workbook()

    # ---------------------------------------------------------------- Start
    ws = wb.active
    ws.title = "Start"
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 120
    put(ws, "A1", "QNative on IBM Quantum hardware: a run to publish", TITLE)
    put(ws, "A2", "Two experiments sent from worksheet cells to an IBM quantum computer, with the job numbers and "
                  "the raw results kept in the workbook.")
    put(ws, "A4", "Add-in", BOLD)
    put(ws, "B4", "=QNATIVE()")
    put(ws, "A5", "Device", BOLD)
    put(ws, "B5", '=QNATIVE("ibm")')
    put(ws, "B6", "The device of config.json beside qnative.xll; this cell sends no job. An error here: the add-in "
                  "is not loaded, or config.json lacks the IBM key, instance or device.", NOTE)
    put(ws, "A8", "The sheets", BOLD)
    for i, (name, what) in enumerate((
            ("GHZ", f"a ladder of GHZ states on {', '.join(map(str, GHZ))} qubits: how the result falls as the circuit grows"),
            ("Ising", f"a chain of {SPINS} spins after a quench, next to the exact curve"),
            ("Jobs", "the number, time and device of every job, and what to write down before publishing"),
            ("GHZ raw, GHZ circuits, Ising data", "every measured outcome with its count; the gates; the Hamiltonian"))):
        put(ws, f"A{9 + i}", name)
        put(ws, f"B{9 + i}", what)
    put(ws, "A14", "How to run it", BOLD)
    steps = (
        "1. Nothing goes to IBM until a yellow Backend cell says ibm. The device rows start as off; the small rows "
        "start as exact, computed on this computer.",
        "2. On GHZ, set the Backend of the 5-qubit row to ibm and wait for the counts (the cells show #GETTING_DATA "
        "while the job is queued). Then 10, 20, 50 and 100, one at a time. Then the X backend cells the same way.",
        "3. After the first job, read its usage on IBM Quantum Platform (Workloads) and write it on the sheet Jobs: "
        "the estimates below are estimates.",
        "4. On Ising, set Backend to ibm: one job of 12 circuits.",
        "5. On Jobs, select the table of jobs, press F2 and then Ctrl+Shift+Enter: it now lists every job. Fill in "
        "the yellow cells.",
        "6. Save the workbook under a new name. In the copy, turn each sheet's formulas into values (select all, copy, "
        "Paste Special > Values): a workbook of values can be opened anywhere and never sends a job again.")
    for i, t in enumerate(steps):
        put(ws, f"B{15 + i}", t)
    put(ws, "A22", "IBM's free Open Plan", BOLD)
    put(ws, "B22", "The Open Plan gives 10 minutes of quantum time in every 28 days. Estimated use of this workbook "
                   "(about 0.3 ms a shot and a second or two for each job; IBM's own figure for each job is what counts):")
    head(ws, 23, 1, ("Run", "Jobs, circuits and shots, estimated quantum time"))
    budget = (("GHZ, counts", f"{len(GHZ)} jobs, one circuit of {SHOTS} shots each: about 2 s a job, 10 s in all"),
              ("GHZ, X parity", f"{len(GHZ)} jobs, one circuit of {SHOTS} shots each: about 10 s in all"),
              ("Ising", f"1 job: {len(TIMES)} circuits and 2 readout calibrations of {ISING_SHOTS} shots: about 10 s"),
              ("All of it", "about 30 s, a twentieth of the month's 10 minutes; ten times that is still half of it"))
    for i, (a, b) in enumerate(budget):
        put(ws, f"A{24 + i}", a)
        put(ws, f"B{24 + i}", b)
    put(ws, "A29", "What the numbers mean", BOLD)
    notes = (
        "Results on exact are computed on this computer; only results from the backend ibm are measured on quantum "
        "hardware. Say which is which wherever a number is quoted.",
        "These circuits show that the path from a cell to the device works and how noise grows with the size of a "
        "circuit. They can be simulated on a laptop: they show no quantum advantage.",
        "The GHZ population (all qubits 0, or all 1) is not the state's fidelity: with the X parity it shows that the "
        "qubits are entangled and not merely correlated, and a fidelity needs more measurements.",
        "A result from a device is kept while Excel is open: the same formula again gives it without a new job. "
        "Changing config.json forgets the kept results.")
    for i, t in enumerate(notes):
        put(ws, f"B{29 + i}", t)
    put(ws, "A34", "Cells to edit", BOLD)
    inp(ws, "A35", "an input")
    put(ws, "B35", "Yellow cells with blue text are inputs.")

    # ---------------------------------------------------------------- GHZ circuits
    wc = wb.create_sheet("GHZ circuits")
    put(wc, "A1", "The circuits of the GHZ ladder", TITLE)
    put(wc, "A2", "A gate in each row: h on the middle qubit, then cx outwards on both sides (half the depth of a "
                  "chain from one end). For the X parity, h on every qubit comes before the measurement.")
    circuits = {}
    for k, n in enumerate(GHZ):
        for x in (0, 1):
            c0 = 1 + (2 * k + x) * 4
            put(wc, f"{col(c0)}4", f"{n} qubits" + (", X basis" if x else ""), BOLD)
            head(wc, 5, c0, ("Gate", "Qubit", "Qubit"))
            rows = ghz_circuit(n, bool(x))
            circuits[n, x] = "'GHZ circuits'!" + table(wc, 6, c0, rows)

    # ---------------------------------------------------------------- GHZ raw
    wr = wb.create_sheet("GHZ raw")
    put(wr, "A1", "Every measured outcome of the GHZ ladder, with its count", TITLE)
    put(wr, "A2", f"QCOUNTS fills these tables: up to {RAW} different outcomes each (#N/A below the last one). The last "
                  "character of an outcome is qubit 0. Signed count: the count, negative when the outcome has an odd "
                  "number of 1s (for the X parity).")
    raw = {}
    for k, n in enumerate(GHZ):
        row = 6 + k
        for x in (0, 1):
            c0 = 1 + k * 6 + x * 2
            o, c = col(c0), col(c0 + 1)
            put(wr, f"{o}3", f"{n} qubits" + (", X basis" if x else ""), BOLD)
            head(wr, 4, c0, ("Outcome", "Count"))
            first, last = RAW_ROW, RAW_ROW + RAW - 1
            sw = f"GHZ!${'I' if x else 'B'}${row}"
            array(wr, f"{o}{first}:{c}{last}", f'=IF({sw}="off","off",QCOUNTS({circuits[n, x]},GHZ!$C${row},{sw}))')
            raw[n, x] = (f"'GHZ raw'!${o}${first}:${o}${last}", f"'GHZ raw'!${c}${first}:${c}${last}")
        s = col(1 + k * 6 + 4)
        xo, xc = col(1 + k * 6 + 2), col(1 + k * 6 + 3)
        put(wr, f"{s}4", "Signed count", BOLD, HEAD_FILL)
        for r in range(RAW_ROW, RAW_ROW + RAW):
            put(wr, f"{s}{r}", f'=IF(ISNUMBER({xc}{r}),{xc}{r}*(1-2*MOD(LEN({xo}{r})-LEN(SUBSTITUTE({xo}{r},"1","")),2)),0)')
        raw[n, 2] = f"'GHZ raw'!${s}${RAW_ROW}:${s}${RAW_ROW + RAW - 1}"

    # ---------------------------------------------------------------- GHZ
    ws = wb.create_sheet("GHZ", 1)
    for c, w in zip("ABCDEFGHIJKLM", (10, 12, 8, 9, 9, 12, 9, 10, 12, 10, 9, 10, 12)):
        ws.column_dimensions[c].width = w
    put(ws, "A1", "A ladder of GHZ states", TITLE)
    put(ws, "A2", "A GHZ state has all its qubits 0 or all 1, at once. Population: the share of the shots in which "
                  "every qubit agreed. X parity: +1 for a GHZ state, 0 for qubits that merely agree. Both are 1 without "
                  "noise, and fall as the circuit grows.")
    put(ws, "A3", "Each row is one job for the counts and one for the X parity. Set a Backend cell to ibm to send it; "
                  f"off sends nothing. This computer runs the rows up to {GHZ_LOCAL} qubits (exact, simulator).", NOTE)
    head(ws, 5, 1, ("Qubits", "Backend", "Shots", "All 0", "All 1", "Population", "+/-", "Shots read",
                    "X backend", "X parity", "+/-", "Shots read", "2-qubit gates"))
    for k, n in enumerate(GHZ):
        r = 6 + k
        put(ws, f"A{r}", n)
        backend(ws, f"B{r}", "exact" if n <= GHZ_LOCAL else "off")
        inp(ws, f"C{r}", SHOTS, "0")
        zo, zc = raw[n, 0]
        put(ws, f"D{r}", f'=IFERROR(INDEX({zc},MATCH(REPT("0",A{r}),{zo},0)),0)', fmt="0")
        put(ws, f"E{r}", f'=IFERROR(INDEX({zc},MATCH(REPT("1",A{r}),{zo},0)),0)', fmt="0")
        put(ws, f"H{r}", f'=SUMIF({zc},">0")', fmt="0")
        put(ws, f"F{r}", f'=IF(H{r}>0,(D{r}+E{r})/H{r},"")', fmt="0.000")
        put(ws, f"G{r}", f'=IF(H{r}>0,SQRT(F{r}*(1-F{r})/H{r}),"")', fmt="0.000")
        backend(ws, f"I{r}", "exact" if n <= GHZ_LOCAL else "off")
        put(ws, f"L{r}", f'=SUMIF({raw[n, 1][1]},">0")', fmt="0")
        put(ws, f"J{r}", f'=IF(L{r}>0,SUM({raw[n, 2]})/L{r},"")', fmt="0.000")
        put(ws, f"K{r}", f'=IF(L{r}>0,SQRT(MAX(0,1-J{r}^2)/L{r}),"")', fmt="0.000")
        put(ws, f"M{r}", n - 1)
    put(ws, "A12", "Shots read is the sum of the counts on the sheet GHZ raw: it must equal Shots, or the table there "
                   "was too short for the outcomes.", NOTE)
    put(ws, "A13", "The population is not the fidelity of the state, and a result on exact is not a measurement: only "
                   "rows whose backend is ibm (or qdmi) are measured on hardware.", NOTE)
    chart = ScatterChart()
    chart.style = 13
    chart.scatterStyle = "lineMarker"
    series(chart, ws, 1, 6, 6, 5 + len(GHZ), "Population (all 0 or all 1)")
    series(chart, ws, 1, 10, 6, 5 + len(GHZ), "X parity")
    finish(chart, "GHZ states: the result against the number of qubits", "Qubits", "1 without noise")
    chart.y_axis.scaling.min, chart.y_axis.scaling.max = -0.1, 1.05
    ws.add_chart(chart, "A15")

    # ---------------------------------------------------------------- Ising data
    wd = wb.create_sheet("Ising data")
    put(wd, "A1", "The Ising chain: its Hamiltonian and what is measured", TITLE)
    put(wd, "A2", "H = sum X_i X_i+1 + sum Z_i (J = h = 1), from all spins up, |00...0>; measured: the mean of Z over "
                  "the chain. The last character of a Pauli string is qubit 0. The terms are in the order the Trotter steps apply "
                  "them: the fields, the even bonds, the odd bonds.")
    put(wd, "A4", f"Hamiltonian, {SMALL} spins", BOLD)
    head(wd, 5, 1, ("Pauli term", "Coefficient"))
    h_small = "'Ising data'!" + table(wd, 6, 1, chain(SMALL))
    put(wd, "D4", f"Mean of Z, {SMALL} spins", BOLD)
    head(wd, 5, 4, ("Pauli term", "Coefficient"))
    o_small = "'Ising data'!" + table(wd, 6, 4, mean_z(SMALL))
    put(wd, "G4", f"Mean of Z, {SPINS} spins", BOLD)
    head(wd, 5, 7, ("Pauli term", "Coefficient"))
    o_big = "'Ising data'!" + table(wd, 6, 7, mean_z(SPINS))
    put(wd, "J4", f"Hamiltonian, {SPINS} spins", BOLD)
    head(wd, 5, 10, ("Pauli term", "Coefficient"))
    h_big = "'Ising data'!" + table(wd, 6, 10, chain(SPINS))
    for c, w in (("A", 20), ("D", 20), ("G", 68), ("J", 68)):
        wd.column_dimensions[c].width = w

    # ---------------------------------------------------------------- Ising
    ws = wb.create_sheet("Ising", 2)
    for c, w in zip("ABCDEF", (12, 16, 16, 16, 18, 16)):
        ws.column_dimensions[c].width = w
    put(ws, "A1", f"A chain of {SPINS} spins after a quench", TITLE)
    put(ws, "A2", "All spins point up; then they interact with their neighbours (the transverse-field Ising chain, "
                  "J = h = 1). The mean magnetization falls and swings back. This chain can be solved exactly, so "
                  "the device's answer can be checked.")
    put(ws, "A3", "Backend", BOLD)
    backend(ws, "B3", "off")
    put(ws, "C3", f"ibm: one job of {len(TIMES)} circuits and 2 readout calibrations; this computer cannot run "
                  f"{SPINS} spins (exact, simulator: 24 at most).", NOTE)
    put(ws, "A4", "Shots", BOLD)
    inp(ws, "B4", ISING_SHOTS, "0")
    put(ws, "A5", "Trotter steps", BOLD)
    inp(ws, "B5", STEPS, "0")
    put(ws, "C5", "About 570 two-qubit gates on the device, 18 layers deep, with 4 steps; the same "
                  "circuit for every time, with other angles.", NOTE)
    put(ws, "A6", "Accuracy", BOLD)
    put(ws, "B6", '="steps "&B5&" shots "&B4')
    put(ws, "C6", "QEVOLVE's accuracy argument, here the steps set by hand.", NOTE)
    head(ws, 7, 1, ("Time t", f"Exact, {SMALL} spins", f"Exact, {SPINS} spins", f"{STEPS} steps, no noise",
                    f"Measured, {SPINS} spins", "Measured - steps"))
    r0, r1 = 8, 7 + len(TIMES)
    for i, t in enumerate(TIMES):
        r = r0 + i
        put(ws, f"A{r}", t, fmt="0.0")
        put(ws, f"C{r}", EXACT_64[i], fmt="0.000")
        put(ws, f"D{r}", TROTTER_64[i], fmt="0.000")
        put(ws, f"F{r}", f'=IF(ISNUMBER(E{r}),E{r}-D{r},"")', fmt="0.000")
    array(ws, f"E{r0}:E{r1}", f'=IF($B$3="off","off",QEVOLVE({h_big},{o_big},$A${r0}:$A${r1},,$B$6,$B$3))', "0.000")
    array(ws, f"B{r0}:B{r1}", f"=QEVOLVE({h_small},{o_small},$A${r0}:$A${r1})", "0.000")
    row = lines(ws, r1 + 2, (
        f"Exact, {SPINS} spins and {STEPS} steps, no noise: computed for these times and {STEPS} steps when the "
        "workbook was written (free fermions), for J = h = 1; they do not follow the yellow cells.",
        f"Measured, {SPINS} spins: QEVOLVE with the steps set by hand, with readout correction. The gap to the column "
        "of the steps without noise is the device's noise.",
        f"Exact, {SMALL} spins: QEVOLVE on this computer. A shorter chain gives nearly the same curve at these times: "
        "the ends are too far to matter yet.",
        f"Why the steps are set by hand: left to itself QEVOLVE chooses them from a proven error bound, which for "
        f"{SPINS} spins asks for thousands of two-qubit gates, more than today's devices carry.",
        "A result with Backend ibm is measured on quantum hardware; every other column is computed on a classical "
        "computer."), NOTE)
    chart = ScatterChart()
    chart.style = 13
    chart.scatterStyle = "lineMarker"
    series(chart, ws, 1, 3, r0, r1, f"Exact, {SPINS} spins")
    series(chart, ws, 1, 4, r0, r1, f"{STEPS} Trotter steps, no noise")
    series(chart, ws, 1, 5, r0, r1, f"Measured, {SPINS} spins", line=False)
    series(chart, ws, 1, 2, r0, r1, f"Exact, {SMALL} spins")
    finish(chart, "Mean magnetization of the chain after the quench", "Time", "Mean of Z")
    chart.y_axis.scaling.min, chart.y_axis.scaling.max = 0, 1
    ws.add_chart(chart, f"A{row + 1}")

    # ---------------------------------------------------------------- Jobs
    ws = wb.create_sheet("Jobs", 3)
    for c, w in zip("ABCDEF", (22, 28, 14, 12, 70, 18)):
        ws.column_dimensions[c].width = w
    put(ws, "A1", "The jobs sent to the quantum computer", TITLE)
    put(ws, "A2", 'QNATIVE("jobs") lists the jobs the add-in has sent since Excel started, the newest first. To '
                  "bring it up to date, select the table, press F2, then Ctrl+Shift+Enter. It sends nothing.")
    put(ws, "A4", "To write down", BOLD)
    for i, (name, hint) in enumerate((
            ("Date of the run", "the day the jobs ran"),
            ("Device", "as the sheet Start shows it, such as ibm_fez"),
            ("IBM plan and instance", "such as Open Plan; the instance's name, not its key"),
            ("Add-in", "the text of =QNATIVE() on the sheet Start"),
            ("Quantum time used", "the sum of the jobs' usage on IBM Quantum Platform, in seconds"))):
        put(ws, f"A{5 + i}", name)
        inp(ws, f"B{5 + i}", None)
        put(ws, f"C{5 + i}", hint, NOTE)
    head(ws, 11, 1, ("Sent (UTC)", "Job", "Device", "Instruction", "What the job held", "Usage (s), from IBM"))
    array(ws, f"A12:E{11 + JOB_ROWS}", '=QNATIVE("jobs")')
    for r in range(12, 12 + JOB_ROWS):
        inp(ws, f"F{r}", None)
    lines(ws, 13 + JOB_ROWS, (
        "Instruction: QCIRC is a circuit (QCOUNTS: the GHZ rows), QEXPECTN is a batch of energies (QEVOLVE: the Ising "
        "chain). The shots of a job are in what it held.",
        "The same numbers are on IBM Quantum Platform under Workloads, with each job's usage and the device's "
        "calibration at that time.",
        "Excel forgets this list when it closes: turn the workbook into values before that (the sheet Start, step 6)."),
        NOTE)
    return wb


def main():
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "examples", "excel", "QNative-ibm-hardware.xlsx")
    build().save(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
