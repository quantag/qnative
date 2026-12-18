#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Writes the textbooks in Excel of the course at edu.qnative.site: one for each module, a chapter for each lesson.

    python3 bindings/excel/make_book.py [FOLDER]

  examples/excel/course/QNative-book-<n>-<name>.xlsx

A living book: each chapter has the lesson's text and figures (taken from edu.qnative.site by book_from_edu.py
into book/), its circuits as gates in cells, and its exercises (the tasks of the course workbooks, course_tasks.py)
with answers checked as they are typed. A circuit is live: its diagram is drawn by formulas from the gate cells, and
a table runs it with QCOUNTS gate by gate, so changing a gate redraws the diagram and recomputes every step. The
Contents sheet links the chapters and keeps the score.

tests/test_excel_book.py runs every formula of the add-in through it and lets LibreOffice calculate the rest.
Needs openpyxl and Pillow (for the figures)."""
import json
import math
import re
import os
import sys

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.drawing.image import Image
from openpyxl.formatting.rule import DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.formula import ArrayFormula

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_course as C  # noqa: E402
import fit  # noqa: E402
from course_tasks import MODULES  # noqa: E402

LESSONS = json.load(open(os.path.join(HERE, "book", "lessons.json"), encoding="utf-8"))
FIGURES = os.path.join(HERE, "book", "figures")

NAVY, ACCENT, VIOLET, INK, MUTED = "161D50", "1FB5C9", "5B5BD6", "1E2235", "5B6178"
SANS, MONO, MATH = "Calibri", "Consolas", "Cambria Math"
BAND = PatternFill("solid", start_color=NAVY)
SOFT = PatternFill("solid", start_color="EEF1FA")
CARD = PatternFill("solid", start_color="E6F7F9")
CODE = PatternFill("solid", start_color="F3F4F8")
DIAGRAM = PatternFill("solid", start_color="F1F1FD")
CHIP = {"1 minute": "1FB5C9", "The math": "5B5BD6", "Pro": "C2410C"}
LINE = Side(style="medium", color=ACCENT)
THIN = Side(style="thin", color="C9CEDD")
FIRST, LAST = "B", "I"         # the text column span
HELP = 60                      # the first hidden column: the diagrams' helper cells
SHOTS = 1000
BAR = 20                       # the length of a bar at all runs
STEP_MAX = 4                   # circuits up to this many qubits get the table of steps; larger ones the final counts
GATES = [
    # gate, its mark in a diagram (three characters), what it does
    ("h", "─H─", "Hadamard: |0⟩ → |+⟩, |1⟩ → |−⟩; superposition and interference"),
    ("x", "─X─", "X: flips 0 and 1"),
    ("y", "─Y─", "Y: flips, with a phase"),
    ("z", "─Z─", "Z: a minus sign on |1⟩"),
    ("s", "─S─", "S: a phase i on |1⟩ (a quarter turn about z)"),
    ("sdg", "─S†", "S†: undoes S"),
    ("t", "─T─", "T: a phase e^(iπ/4) on |1⟩"),
    ("tdg", "─T†", "T†: undoes T"),
    ("sx", "√X─", "√X: half of an X"),
    ("rx", "Rx─", "rotation about x by the angle"),
    ("ry", "Ry─", "rotation about y by the angle: sets the chance of 1"),
    ("rz", "Rz─", "rotation about z by the angle: a phase"),
    ("cx", "─●─", "CX: flips the target where the control is 1"),
    ("cnot", "─●─", "CX: flips the target where the control is 1"),
    ("cz", "─●─", "CZ: a minus sign where both are 1"),
    ("swap", "─×─", "SWAP: exchanges two qubits"),
    ("ccx", "─●─", "Toffoli: flips the target where both controls are 1"),
    ("toffoli", "─●─", "Toffoli: flips the target where both controls are 1"),
    ("qft", "QFT", "the quantum Fourier transform on a range of qubits"),
    ("iqft", "QF†", "the inverse quantum Fourier transform"),
]
MULTI = ("cx", "cnot", "cz", "swap", "ccx", "toffoli")


def font(size=11, bold=False, italic=False, color=INK, name=SANS, underline=None):
    return Font(name=name, size=size, bold=bold, italic=italic, color=color, underline=underline)


class Book:
    def __init__(self, module, variant):
        self.module, self.variant = module, variant
        self.wb = Workbook()
        self.calls, self.checks, self.copies, self.diagrams, self.steps, self.bars = {}, {}, {}, {}, {}, {}

    # ---- writing helpers
    def para(self, ws, text, f=None, fill=None, align="left", height=None, span=(FIRST, LAST), indent=0):
        r = self.r
        ws.merge_cells(f"{span[0]}{r}:{span[1]}{r}")
        c = ws[f"{span[0]}{r}"]
        c.value = text
        if isinstance(text, str) and text.startswith("="):
            c.data_type = "s"                      # a formula shown, not run
        c.font = f or font()
        c.alignment = Alignment(wrap_text=True, vertical="top", horizontal=align, indent=indent)
        if fill:
            for col in range(ord(span[0]) - 64, ord(span[1]) - 63):
                ws.cell(row=r, column=col).fill = fill
        if height:
            ws.row_dimensions[r].height = height
        self.r += 1                                # other heights: fit.fit, from the text
        return c

    def gap(self, h=8):
        self.ws.row_dimensions[self.r].height = h
        self.r += 1

    def bar(self, ws, top, bottom, color):
        """a colored strip in column A beside rows top..bottom: headings, live blocks, the exercises"""
        for r in range(top, bottom + 1):
            ws[f"A{r}"].fill = PatternFill("solid", start_color=color)

    # ---- the parts of a chapter
    def band(self, ws, title, sub):
        for col in range(1, 11):
            for r in (1, 2, 3):
                ws.cell(row=r, column=col).fill = BAND
            ws.cell(row=4, column=col).fill = PatternFill("solid", start_color=ACCENT)
        ws.merge_cells("B1:I1")
        ws["B1"].value = f"QNATIVE  ·  MODULE {self.module}  ·  {MODULES[self.module]['title'].upper()}"
        ws["B1"].font = font(9, True, color=ACCENT)
        ws["B1"].alignment = Alignment(vertical="bottom")
        ws.row_dimensions[1].height = 24
        ws.merge_cells("B2:I2")
        ws["B2"].value = title
        ws["B2"].font = font(24, True, color="FFFFFF")
        ws["B2"].alignment = Alignment(vertical="center")
        ws.row_dimensions[2].height = 42
        ws.merge_cells("B3:I3")
        ws["B3"].value = sub
        ws["B3"].font = font(11.5, italic=True, color="D7DBF0")
        ws["B3"].alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[4].height = 4

    def nav(self, ws, prev, nxt):
        r = 5
        ws.row_dimensions[r].height = 22
        for col in range(1, 11):
            ws.cell(row=r, column=col).fill = SOFT
        for span, text, link, align, bold in (("B{r}:D{r}", f"◀  {prev}" if prev else "", prev, "left", False),
                                              ("E{r}:F{r}", "☰  Contents", "Contents", "center", True),
                                              ("G{r}:I{r}", f"{nxt}  ▶" if nxt else "", nxt, "right", False)):
            ws.merge_cells(span.format(r=r))
            c = ws[span.split(":")[0].format(r=r)]
            if text:
                c.value, c.hyperlink = text, f"#'{link}'!A1"
            c.font = font(10, bold, color=VIOLET)
            c.alignment = Alignment(horizontal=align, vertical="center")

    def heading(self, ws, b):
        self.gap(14 if b.get("sub") else 20)
        if b.get("level"):
            r = self.r
            c = ws[f"B{r}"]
            c.value = b["level"].upper()
            c.font = font(8, True, color="FFFFFF")
            c.fill = PatternFill("solid", start_color=CHIP.get(b["level"], VIOLET))
            c.alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[r].height = 15
            self.r += 1
        self.para(ws, b["text"], font(12.5 if b.get("sub") else 16, True, color=NAVY), height=None)
        if not b.get("sub"):
            self.bar(ws, self.r - 1, self.r - 1, ACCENT)
            for col in range(2, 10):
                ws.cell(row=self.r - 1, column=col).border = Border(bottom=THIN)
        self.gap(4)

    def figure(self, ws, b):
        path = os.path.join(FIGURES, b["name"] + ".png")
        if os.path.exists(path):
            img = Image(path)
            scale = 380 / img.width
            img.width, img.height = int(img.width * scale), int(img.height * scale)
            ws.add_image(img, f"C{self.r}")
            rows = math.ceil(img.height / 20) + 1
            for k in range(rows):
                ws.row_dimensions[self.r + k].height = 15
            self.r += rows
        self.para(ws, b["caption"], font(9.5, italic=True, color=MUTED), span=("C", "H"))

    def table(self, ws, b):
        rows = b["rows"]
        n = max(len(r) for r in rows)
        cols = [L(2 + k) for k in range(min(n, 8))]
        for i, row in enumerate(rows):
            for k, v in enumerate(row[:8]):
                c = ws[f"{cols[k]}{self.r}"]
                c.value = v
                if isinstance(v, str) and v.startswith("="):
                    c.data_type = "s"
                c.font = font(10, i == 0, color=NAVY if i == 0 else INK)
                c.alignment = Alignment(wrap_text=True, vertical="top")
                c.border = Border(bottom=THIN)
                if i == 0:
                    c.fill = SOFT
            self.r += 1

    def block(self, ws, b):
        t = b["t"]
        if t == "h":
            self.heading(ws, b)
        elif t == "p":
            self.para(ws, b["text"])
            self.gap(5)
        elif t == "li":
            self.para(ws, ("•  " if not b["n"] else b["n"] + ".  ") + b["text"], indent=1)
            self.gap(3)
        elif t == "eq":
            self.gap(4)
            self.para(ws, b["text"], font(12.5, color=NAVY, name=MATH), align="center", span=("C", "H"))
            self.gap(8)
        elif t == "code":
            self.para(ws, b["text"], font(10, name=MONO), fill=CODE, span=("C", "H"), indent=1)
            self.gap(6)
        elif t == "card":
            self.gap(4)
            self.para(ws, b["text"], font(11, color=NAVY), fill=CARD, indent=1)
            ws[f"B{self.r - 1}"].border = Border(left=Side(style="thick", color=ACCENT))
            self.gap(8)
        elif t == "fig":
            self.figure(ws, b)
        elif t == "table":
            self.table(ws, b)
        elif t == "circuit":
            self.circuit(ws, b)
        elif t == "vqe":
            self.vqe(ws, b)

    # ---- a live circuit
    def circuit(self, ws, b):
        gates = b["gates"]
        qubits = 1 + max([x for g in gates for x in g[1:] if isinstance(x, int)] +
                         [int(str(g[1]).split("-")[1]) for g in gates if "-" in str(g[1])] + [0])
        self.gap(12)
        start = self.r
        title = b.get("title", "").replace("Run it here: ", "").replace("Run it here", "").strip() or "Run it"
        self.para(ws, "▶  LIVE CIRCUIT   ·   " + title[0].upper() + title[1:], font(11, True, color="FFFFFF"),
                  fill=PatternFill("solid", start_color=VIOLET), height=22)
        ws[f"B{start}"].alignment = Alignment(vertical="center", indent=1)
        self.gap(6)
        top = self.r
        for k, h in enumerate(("gate", "qubit", "qubit / angle", "qubit")):
            c = ws[f"{L(2 + k)}{top}"]
            c.value, c.font, c.fill = h, font(9.5, True, color=NAVY), SOFT
        rows = len(gates) + 2                      # room for two more gates
        # a hidden first row, z on the highest qubit (nothing, on |0⟩), makes every step as wide as the outcomes
        pad = top + 1
        ws[f"B{pad}"], ws[f"C{pad}"] = "z", qubits - 1
        ws.row_dimensions[pad].hidden = True
        first = top + 2
        for i in range(rows):
            g = gates[i] if i < len(gates) else [None] * 4
            for k in range(4):
                c = ws[f"{L(2 + k)}{first + i}"]
                c.value = g[k]
                c.font = font(10, color="0000C0", name=MONO)
                c.fill = C.INPUT_FILL
                c.border = C.BOX
                c.alignment = Alignment(horizontal="center")
            # helpers of the gate row, hidden: gate, many-qubit?, range low, range high, min and max qubit
            h = [L(HELP + k) for k in range(6)]
            r = first + i
            ws[f"{h[0]}{r}"] = f'=LOWER(TRIM(B{r}&""))'
            ws[f"{h[1]}{r}"] = "=OR(" + ",".join(f'{h[0]}{r}="{m}"' for m in MULTI) + ")"
            ws[f"{h[2]}{r}"] = f'=IFERROR(VALUE(LEFT(C{r},FIND("-",C{r})-1)),C{r})'
            ws[f"{h[3]}{r}"] = f'=IFERROR(VALUE(MID(C{r},FIND("-",C{r})+1,9)),C{r})'
            ws[f"{h[4]}{r}"] = f'=MIN(C{r},IF({h[1]}{r},D{r},C{r}),IF(ISNUMBER(E{r}),E{r},C{r}))'
            ws[f"{h[5]}{r}"] = f'=MAX(C{r},IF({h[1]}{r},D{r},C{r}),IF(ISNUMBER(E{r}),E{r},C{r}))'
        last = first + rows - 1
        ws.merge_cells(f"G{top}:I{last}")
        c = ws[f"G{top}"]
        c.value = ("Change the gates in the yellow cells: the gate, its qubit, a second qubit or an angle, a third "
                   "qubit. The diagram and every step below follow at once.\n\nGates: h x y z s t sx rx ry rz cx cz "
                   "swap ccx qft iqft (the Gates sheet says what each does). Qubit 0 is the top line.")
        c.font = font(9.5, italic=True, color=MUTED)
        c.alignment = Alignment(wrap_text=True, vertical="top", indent=1)
        # the diagram, below the gate cells: one line for each qubit, built from hidden marks
        self.r = last + 2
        ws[f"B{self.r}"].value, ws[f"B{self.r}"].font = "DIAGRAM", font(9, True, color=VIOLET)
        dtop = self.r
        grid0 = HELP + 8
        want = []
        for q in range(qubits):
            r = dtop + 1 + q
            marks = []
            for i in range(rows):
                gr = first + i
                h = [f"${L(HELP + k)}${gr}" for k in range(6)]
                g, a, bq, cq = h[0], f"$C${gr}", f"$D${gr}", f"$E${gr}"
                label = f'IFERROR(VLOOKUP({g},Gates!$B$8:$C$40,2,FALSE),"─?─")'
                f = (f'=IF({g}="","",IF(OR({g}="qft",{g}="iqft"),IF(AND({q}>={h[2]},{q}<={h[3]}),{label},"───"),'
                     f'IF(AND(ISNUMBER({a}),{a}={q}),IF({g}="swap","─×─",{label}),'
                     f'IF(AND({h[1]},ISNUMBER({bq}),{bq}={q}),IF(OR({g}="cx",{g}="cnot"),"─⊕─",'
                     f'IF({g}="swap","─×─","─●─")),'
                     f'IF(AND({h[1]},ISNUMBER({cq}),{cq}={q}),"─⊕─",'
                     f'IF(AND({h[1]},{q}>{h[4]},{q}<{h[5]}),"─┼─","───"))))))')
                ws[f"{L(grid0 + i)}{r}"] = f
                marks.append(mark(gates[i] if i < len(gates) else None, q))
            span = f"{L(grid0)}{r}:{L(grid0 + rows - 1)}{r}"
            ws.merge_cells(f"B{r}:I{r}")
            c = ws[f"B{r}"]
            c.value = f'="  q{q}  "&_xlfn.TEXTJOIN("",FALSE,{span})&"──"'
            room = sum(fit.column_pt(ws, L(k)) for k in range(2, 10)) - 6
            c.font = font(min(12, math.floor(2 * room / (fit.MONO * (3 * rows + 8))) / 2), name=MONO, color=NAVY)
            c.alignment = Alignment(vertical="center")
            for col in range(2, 10):
                ws.cell(row=r, column=col).fill = DIAGRAM
            ws.row_dimensions[r].height = 18
            want.append((f"B{r}", f"  q{q}  " + "".join(marks) + "──"))
        self.diagrams.setdefault(ws.title, []).extend(want)
        self.r = dtop + qubits + 2
        # the steps: the circuit up to each gate, run
        given = [list(g) + [None] * (4 - len(g)) for g in gates] + [[None] * 4] * 2
        if qubits <= STEP_MAX:
            outs = [format(k, f"0{qubits}b") for k in range(2 ** qubits)]
            head = self.r
            for col, h in (("B", "STEP"), ("C", "GATE"), ("E", f"AFTER THE GATE: EACH OUTCOME, ITS SHARE AND ITS "
                                                                 f"COUNT IN {SHOTS} RUNS")):
                c = ws[f"{col}{head}"]
                c.value, c.font, c.fill = h, font(9, True, color=VIOLET), SOFT
            for col in "DFGHI":
                ws[f"{col}{head}"].fill = SOFT
            ws.merge_cells(f"C{head}:D{head}")
            ws.merge_cells(f"E{head}:I{head}")
            # hidden: the outcomes, then each step's counts and its pieces of text
            counts = [L(HELP + 8 + k) for k in range(len(outs))]
            parts = [L(HELP + 30 + k) for k in range(len(outs))]
            for k, o in enumerate(outs):
                ws[f"{counts[k]}{head}"].value = o
                ws[f"{counts[k]}{head}"].number_format = "@"
            r = head
            for i in range(rows):
                r = head + 1 + i
                gr = first + i
                ws[f"B{r}"] = f'=IF(B{gr}="","",{i + 1})'
                ws[f"B{r}"].font = font(10, True, color=ACCENT)
                ws[f"B{r}"].alignment = Alignment(horizontal="center", vertical="top")
                ws.merge_cells(f"C{r}:D{r}")
                ws[f"C{r}"] = f'=IF(B{gr}="","",TRIM(B{gr}&" "&C{gr}&" "&D{gr}&" "&E{gr}))'
                ws[f"C{r}"].font = font(10, name=MONO)
                ws[f"C{r}"].alignment = Alignment(vertical="top")
                rng = f"{counts[0]}{r}:{counts[-1]}{r}"
                ws[f"{counts[0]}{r}"] = ArrayFormula(
                    rng, f'=IF(B{gr}="","",QCOUNTS($B${pad}:$E${gr},{SHOTS},"exact",'
                         f'${counts[0]}${head}:${counts[-1]}${head}))')
                for k in range(len(outs)):
                    n = f"{counts[k]}{r}"
                    ws[f"{parts[k]}{r}"] = (f'=IF(N({n})=0,"",{counts[k]}${head}&" "&'
                                            f'REPT("█",ROUND({n}*{BAR}/{SHOTS},0))&" "&{n})')
                ws.merge_cells(f"E{r}:I{r}")
                ws[f"E{r}"] = f'=_xlfn.TEXTJOIN("    ",TRUE,{parts[0]}{r}:{parts[-1]}{r})'
                ws[f"E{r}"].font = font(10, name=MONO, color=NAVY)
                ws[f"E{r}"].alignment = Alignment(wrap_text=True, vertical="top")
                k = len(outcomes(given[:i + 1], qubits)) if i < len(gates) else 2
                chars = k * (qubits + 10) - 4 + BAR
                ws.row_dimensions[r].height = 5 + 13.7 * math.ceil(chars / 70)
                for col in "BCDEFGHI":
                    ws[f"{col}{r}"].border = Border(bottom=THIN)
                if i < len(gates):
                    self.calls.setdefault(ws.title, []).append(
                        (rng, "QCOUNTS", [[["z", qubits - 1, None, None]] + given[:i + 1], SHOTS, "exact", [outs]],
                         False))
                    self.bars.setdefault(ws.title, []).append((f"E{r}", rng, outs))
                else:
                    self.steps.setdefault(ws.title, []).append(rng)        # empty rows: no run
            self.r = r + 2
            self.bar(ws, start, r, VIOLET)
        else:
            head = self.r
            c = ws[f"B{head}"]
            c.value, c.font = f"The whole circuit, run {SHOTS} times: each outcome that came and its count", \
                font(9.5, True, color=NAVY)
            rng = f"C{head + 1}:D{head + 16}"
            ws[f"C{head + 1}"] = ArrayFormula(rng, f'=IFERROR(QCOUNTS($B${first}:$E${last},{SHOTS},"exact"),"")')
            self.calls.setdefault(ws.title, []).append((rng, "QCOUNTS", [given, SHOTS, "exact"], False))
            ws.conditional_formatting.add(f"D{head + 1}:D{head + 16}", DataBarRule(
                start_type="num", start_value=0, end_type="num", end_value=SHOTS, color=ACCENT, showValue=True))
            self.r = head + 18
            self.bar(ws, start, head + 16, VIOLET)

    def vqe(self, ws, b):
        self.gap(12)
        start = self.r
        self.para(ws, "▶  LIVE VQE   ·   the lowest energy of a Hamiltonian", font(11, True, color="FFFFFF"),
                  fill=PatternFill("solid", start_color=VIOLET), height=22)
        ws[f"B{start}"].alignment = Alignment(vertical="center", indent=1)
        self.gap(6)
        r = self.r
        nparams = b["ansatz"].count("p")
        for k, (label, v) in enumerate((("Hamiltonian", b["hamiltonian"]), ("ansatz", b["ansatz"]))):
            ws[f"B{r + k}"].value, ws[f"B{r + k}"].font = label, font(10, True, color=NAVY)
            ws.merge_cells(f"C{r + k}:G{r + k}")
            c = ws[f"C{r + k}"]
            c.value, c.font, c.fill, c.border = v, font(10, name=MONO, color="0000C0"), C.INPUT_FILL, C.BOX
        ws[f"B{r + 2}"].value, ws[f"B{r + 2}"].font = "QVQE", font(10, True, color=NAVY)
        rng = f"C{r + 2}:{L(3 + nparams)}{r + 2}"
        ws[f"C{r + 2}"] = ArrayFormula(rng, f"=QVQE(C{r},C{r + 1})")
        ws[f"C{r + 2}"].font = font(11, True, color=NAVY)
        for k in range(nparams + 1):
            ws.cell(row=r + 2, column=3 + k).number_format = "0.000000" if k == 0 else "0.000"
            ws.cell(row=r + 2, column=3 + k).alignment = Alignment(horizontal="left")
        self.calls.setdefault(ws.title, []).append((rng, "QVQE", [b["hamiltonian"], b["ansatz"]], False))
        self.para_at(ws, r + 3, f"the energy, then the best angles p0, p1, ... The exact lowest energy is "
                                f"{b['ground']}.")
        # the energy as p0 turns, the other angles at 0
        top = r + 5
        for col, h in (("B", "p0"), ("C", "energy")):
            ws[f"{col}{top}"].value, ws[f"{col}{top}"].font, ws[f"{col}{top}"].fill = h, font(9, True, color=VIOLET), SOFT
        n = 25
        params = []
        for k in range(n):
            rr = top + 1 + k
            ws[f"B{rr}"] = f"=2*PI()*{k}/{n - 1}"
            ws[f"B{rr}"].number_format = "0.00"
            for j in range(1, nparams):
                ws[f"{L(HELP + 7 + j)}{rr}"] = 0
            params.append([2 * math.pi * k / (n - 1)] + [0] * (nparams - 1))
        prange = f"B{top + 1}:B{top + n}" if nparams == 1 else None
        if nparams > 1:
            # the angles side by side for QENERGY: p0 in B, the others 0 in the hidden columns
            prange = f"{L(HELP + 7)}{top + 1}:{L(HELP + 7 + nparams - 1)}{top + n}"
            for k in range(n):
                ws[f"{L(HELP + 7)}{top + 1 + k}"] = f"=B{top + 1 + k}"
        erng = f"C{top + 1}:C{top + n}"
        ws[f"C{top + 1}"] = ArrayFormula(erng, f"=QENERGY(C{r},C{r + 1},{prange})")
        for k in range(n):
            ws[f"C{top + 1 + k}"].number_format = "0.0000"
        self.calls.setdefault(ws.title, []).append((erng, "QENERGY", [b["hamiltonian"], b["ansatz"], params], False))
        ch = LineChart()
        ch.title = "Energy as p0 turns"
        ch.y_axis.title = "energy (Ha)"
        ch.x_axis.title = "p0"
        ch.height, ch.width = 7, 13
        ch.legend = None
        ch.x_axis.delete = ch.y_axis.delete = False
        ch.x_axis.tickLblPos = "low"
        ch.x_axis.tickLblSkip = 4
        ch.y_axis.number_format = "0.0"
        ch.y_axis.majorGridlines = None
        ch.add_data(Reference(ws, min_col=3, min_row=top, max_row=top + n), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=2, min_row=top + 1, max_row=top + n))
        ch.series[0].graphicalProperties.line.solidFill = VIOLET
        ch.series[0].graphicalProperties.line.width = 28000
        ws.add_chart(ch, f"E{top}")
        self.r = top + n + 2
        self.bar(ws, start, top + n, VIOLET)

    def para_at(self, ws, r, text):
        ws.merge_cells(f"C{r}:I{r}")
        ws[f"C{r}"].value, ws[f"C{r}"].font = text, font(9.5, italic=True, color=MUTED)

    # ---- the book
    def gates_sheet(self):
        ws = self.wb.create_sheet("Gates")
        ws.sheet_view.showGridLines = False
        for col, w in zip("ABCDE", (3, 12, 9, 80, 3)):
            ws.column_dimensions[col].width = w
        for col in range(1, 6):
            for r in (1, 2):
                ws.cell(row=r, column=col).fill = BAND
            ws.cell(row=3, column=col).fill = PatternFill("solid", start_color=ACCENT)
        ws["B1"].value, ws["B1"].font = "QNATIVE  ·  A LIVING TEXTBOOK", font(9, True, color=ACCENT)
        ws["B1"].alignment = Alignment(vertical="bottom")
        ws.row_dimensions[1].height = 22
        ws["B2"].value, ws["B2"].font = "Gates", font(22, True, color="FFFFFF")
        ws.row_dimensions[2].height = 38
        ws.row_dimensions[3].height = 4
        c = ws["D5"]
        c.value, c.hyperlink, c.font = "☰  Contents", "#'Contents'!A1", font(10, True, color=VIOLET)
        for k, h in enumerate(("GATE", "MARK", "WHAT IT DOES")):
            c = ws.cell(row=7, column=k + 2, value=h)
            c.font, c.fill = font(9, True, color=VIOLET), SOFT
        for i, (g, m, what) in enumerate(GATES, 8):
            ws.cell(row=i, column=2, value=g).font = font(11, True, color=NAVY, name=MONO)
            ws.cell(row=i, column=3, value=m).font = font(11, color=NAVY, name=MONO)
            ws.cell(row=i, column=4, value=what).font = font(11)
            ws.cell(row=i, column=4).alignment = Alignment(wrap_text=True, vertical="top")
            for col in range(2, 5):
                ws.cell(row=i, column=col).border = Border(bottom=THIN)
            ws.row_dimensions[i].height = 18
        fit.fit(ws)
        self.printable(ws, f"A1:E{len(GATES) + 8}")

    def restyle(self, ws, top, bottom):
        """the exercises of the course workbook in the book's fonts and colors"""
        for row in ws.iter_rows(min_row=top, max_row=bottom, max_col=10):
            for c in row:
                f = c.font
                if f is not None and f.name == C.FONT:
                    color = f.color.rgb if f.color is not None and isinstance(f.color.rgb, str) else None
                    color = {"FF0000FF": "2B3A8C", "FF161D50": NAVY}.get(color, color)
                    c.font = Font(name=SANS, size=(f.sz or 10) + 0.5, bold=f.b, italic=f.i, color=color,
                                  underline=f.u)
                rgb = c.fill.fgColor.rgb if c.fill is not None and c.fill.fgColor is not None else None
                if rgb in ("FFD9E1F2", "00D9E1F2"):
                    c.fill = SOFT
                if rgb in ("FFFFF2CC", "00FFF2CC") and c.column < 10:
                    c.alignment = Alignment(horizontal="center", vertical="center")
                if c.column == 9 and c.font is not None and c.font.b:
                    c.alignment = Alignment(horizontal="center", vertical="center")
                if c.column == 2 and isinstance(c.value, str) and re.fullmatch(r"Task \d+", c.value):
                    c.font = font(12, True, color=VIOLET)
                    ws.row_dimensions[c.row].height = 22
                    ws[f"A{c.row}"].value = None
                    for col in range(2, 10):
                        ws.cell(row=c.row, column=col).border = Border(top=THIN)

    def chapter(self, title, page, lesson, tasks, prev, nxt):
        ws = self.wb.create_sheet(title)
        self.ws = ws
        ws.sheet_view.showGridLines = False
        ws.sheet_view.zoomScale = 110
        for i, w in enumerate(C.WIDTHS, 1):
            ws.column_dimensions[L(i)].width = w
        ws.column_dimensions["A"].width = 2
        ws.column_dimensions["J"].width = 2
        for col in range(11, HELP + 60):           # from K: the exercises' copies of circuits, and the helpers
            ws.column_dimensions[L(col)].hidden = True
        les = LESSONS[page]
        self.band(ws, f"{title.split()[0]}   {les['title']}", les["lead"])
        self.nav(ws, prev, nxt)
        self.r = 6
        for b in les["blocks"]:
            self.block(ws, b)
        # exercises
        self.gap(22)
        start = self.r
        self.para(ws, "✎   CHECK YOURSELF", font(14, True, color="FFFFFF"), fill=BAND, height=28)
        ws[f"B{start}"].alignment = Alignment(vertical="center", indent=1)
        self.bar(ws, start, start, NAVY)
        self.para(ws, "Answers go into the yellow cells. The Check cell turns green when an answer is right, and the "
                      "Contents sheet keeps the score.", font(10, italic=True, color=MUTED))
        s = C.Sheet(ws, self.variant)
        s.r = self.r + 1
        for n, task in enumerate(tasks, 1):
            s.task(n, task)
        self.restyle(ws, self.r, s.r)
        ws.conditional_formatting.add(f"{C.CHECK}{self.r}:{C.CHECK}{s.r + 5}",
                                      FormulaRule(formula=[f'LEFT({C.CHECK}{self.r},1)="✓"'], fill=C.GREEN))
        ws.conditional_formatting.add(f"{C.CHECK}{self.r}:{C.CHECK}{s.r + 5}",
                                      FormulaRule(formula=[f'LEFT({C.CHECK}{self.r},1)="✗"'], fill=C.RED))
        ws.merge_cells(f"B{s.r + 1}:I{s.r + 1}")
        c = ws[f"B{s.r + 1}"]
        c.value, c.hyperlink, c.font = f"Read this chapter online:  {C.EDU}{page}.html", f"{C.EDU}{page}.html", \
            font(10, color=VIOLET, underline="single")
        for col in range(1, 11):
            ws.cell(row=s.r + 3, column=col).fill = BAND
        ws.row_dimensions[s.r + 3].height = 6
        self.calls.setdefault(title, []).extend(s.calls)
        self.checks[title] = (self.r, s.r + 5, s.checks)
        self.copies[title] = s.copies
        ws.freeze_panes = "A6"
        fit.fit(ws)
        self.printable(ws, f"A1:J{s.r + 3}")
        return len(s.checks)

    @staticmethod
    def printable(ws, area):
        ws.print_area = area
        ws.page_setup.orientation = "portrait"
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.print_options.horizontalCentered = True
        ws.page_margins.left = ws.page_margins.right = 0.4

    def contents(self, chapters):
        ws = self.wb["Contents"]
        ws.sheet_view.showGridLines = False
        ws.sheet_view.zoomScale = 110
        ws.sheet_properties.tabColor = NAVY
        for col, w in zip("ABCDEFG", (3, 8, 56, 20, 10, 3, 3)):
            ws.column_dimensions[col].width = w
        for r in range(1, 7):
            for col in range(1, 7):
                ws.cell(row=r, column=col).fill = BAND
        for col in range(1, 7):
            ws.cell(row=7, column=col).fill = PatternFill("solid", start_color=ACCENT)
        ws.row_dimensions[1].height = 14
        ws.merge_cells("B2:E2")
        ws["B2"].value = f"QNATIVE  ·  A LIVING TEXTBOOK  ·  MODULE {self.module}"
        ws["B2"].font = font(10, True, color=ACCENT)
        ws.merge_cells("B3:E3")
        ws["B3"].value = MODULES[self.module]["title"]
        ws["B3"].font = font(30, True, color="FFFFFF")
        ws["B3"].alignment = Alignment(vertical="center")
        ws.row_dimensions[3].height = 50
        ws.merge_cells("B4:E4")
        ws["B4"].value = "Read a chapter, change its circuits and watch them run, then check yourself."
        ws["B4"].font = font(12.5, italic=True, color="D7DBF0")
        ws.row_dimensions[4].height = 22
        ws.row_dimensions[5].height = 8
        ws.row_dimensions[6].height = 8
        ws.row_dimensions[7].height = 4
        r = 9
        for col, h, align in (("B", "CHAPTER", "left"), ("D", "PROGRESS", "left"), ("E", "CORRECT", "right")):
            ws[f"{col}{r}"].value, ws[f"{col}{r}"].font = h, font(9, True, color=VIOLET)
            ws[f"{col}{r}"].alignment = Alignment(horizontal=align)
        for i, (title, page, lesson, n) in enumerate(chapters):
            rr = r + 1 + i
            ws.row_dimensions[rr].height = 30
            ws[f"B{rr}"].value = float(title.split()[0])
            ws[f"B{rr}"].number_format = "0.0"
            ws[f"B{rr}"].font = font(15, True, color=ACCENT)
            ws[f"B{rr}"].alignment = Alignment(horizontal="left", vertical="center")
            c = ws[f"C{rr}"]
            c.value, c.hyperlink, c.font = LESSONS[page]["title"], f"#'{title}'!A1", font(13, color=NAVY)
            c.alignment = Alignment(vertical="center")
            top, bottom, _ = self.checks[title]
            got = f"COUNTIF('{title}'!{C.CHECK}{top}:{C.CHECK}{bottom},\"{C.OK}\")"
            ws[f"D{rr}"] = f'=REPT("●",{got})&REPT("○",{n}-{got})'
            ws[f"D{rr}"].font = font(13, color=ACCENT)
            ws[f"E{rr}"] = f'={got}&" / {n}"'
            ws[f"E{rr}"].font = font(12, color=NAVY)
            for col in "DE":
                ws[f"{col}{rr}"].alignment = Alignment(horizontal="right" if col == "E" else "left",
                                                      vertical="center")
            for col in "BCDE":
                ws[f"{col}{rr}"].border = Border(bottom=THIN)
        rr = r + 1 + len(chapters)
        ws.row_dimensions[rr].height = 34
        total = sum(ch[3] for ch in chapters)
        parts = "+".join(f"COUNTIF('{t}'!{C.CHECK}{self.checks[t][0]}:{C.CHECK}{self.checks[t][1]},\"{C.OK}\")"
                         for t, *_ in chapters)
        ws[f"C{rr}"].value, ws[f"C{rr}"].font = "Your score", font(14, True, color=NAVY)
        ws[f"E{rr}"] = f'={parts}&" / {total}"'
        ws[f"E{rr}"].font = font(15, True, color=NAVY)
        for col in "CE":
            ws[f"{col}{rr}"].alignment = Alignment(horizontal="right" if col == "E" else "left", vertical="center")
        self.score = f"E{rr}"
        # how to use it: a card under the chapters
        r = rr + 2
        card = PatternFill("solid", start_color="F5F6FC")
        rows = [("HOW TO USE THIS BOOK", font(9, True, color=VIOLET), None),
                ("1.   Load the QNative add-in for Excel: without it the circuits do not run. It is free.", font(11), None),
                ("2.   Open a chapter: its text explains the idea, its live circuits show it working.", font(11), None),
                ("3.   Change a gate in the yellow cells: the diagram and every step below it follow at once.",
                 font(11), None),
                ("4.   Answer the exercises at the end of each chapter. A green ✓ means right; this page keeps the "
                 "score.", font(11), None),
                ("Outcomes are written with qubit 0 last, as in the course. The Gates sheet lists every gate.",
                 font(10, italic=True, color=MUTED), None)]
        for k, (t, f, _) in enumerate(rows):
            ws.merge_cells(f"B{r + k}:E{r + k}")
            c = ws[f"B{r + k}"]
            c.value, c.font = t, f
            c.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
            for col in range(2, 6):
                ws.cell(row=r + k, column=col).fill = card
            ws.row_dimensions[r + k].height = 22
        ws.row_dimensions[r].height = 26
        r += len(rows)
        ws.merge_cells(f"B{r}:C{r}")
        ws[f"B{r}"] = ('=IFERROR(IF(LEN(QNATIVE())>0,"✓  The QNative add-in is loaded.",""),'
                       '"✗  The QNative add-in is not loaded: get it with the link on the right.")')
        ws[f"B{r}"].font = font(11, True, color=NAVY)
        self.qnative = f"B{r}"
        ws.merge_cells(f"D{r}:E{r}")
        c = ws[f"D{r}"]
        c.value, c.hyperlink, c.font = "Get the QNative add-in", "https://docs.qnative.site/runtimes/excel.html", \
            font(11, True, color=VIOLET, underline="single")
        c.alignment = Alignment(horizontal="right", vertical="center")
        for col in range(2, 6):
            ws.cell(row=r, column=col).fill = card
        ws[f"B{r}"].alignment = Alignment(vertical="center", indent=1)
        ws.row_dimensions[r].height = 28
        ws.merge_cells(f"B{r + 2}:C{r + 2}")
        ws[f"B{r + 2}"].value = "© 2026 Quantag IT Solutions GmbH"
        ws[f"B{r + 2}"].font = font(9, color=MUTED)
        ws.merge_cells(f"D{r + 2}:E{r + 2}")
        c = ws[f"D{r + 2}"]
        c.value, c.hyperlink, c.font = "The course online", C.EDU, font(9, color=VIOLET, underline="single")
        c.alignment = Alignment(horizontal="right")
        fit.fit(ws)
        self.printable(ws, f"A1:F{r + 2}")

    def build(self):
        self.wb.active.title = "Contents"
        sheets = MODULES[self.module]["sheets"]
        titles = [s[0] for s in sheets]
        chapters = []
        for i, (title, page, lesson, tasks) in enumerate(sheets):
            n = self.chapter(title, page, lesson, tasks, titles[i - 1] if i else None,
                             titles[i + 1] if i + 1 < len(titles) else None)
            chapters.append((title, page, lesson, n))
        self.gates_sheet()
        self.contents(chapters)
        return self.wb


def outcomes(gates, n):
    """the outcomes a circuit can give (for the height of a row of steps)"""
    import numpy as np
    s = np.zeros(2 ** n, complex)
    s[0] = 1
    r2 = 1 / math.sqrt(2)
    one = {"h": [[r2, r2], [r2, -r2]], "x": [[0, 1], [1, 0]], "y": [[0, -1j], [1j, 0]], "z": [[1, 0], [0, -1]],
           "s": [[1, 0], [0, 1j]], "sdg": [[1, 0], [0, -1j]], "t": [[1, 0], [0, (1 + 1j) * r2]],
           "tdg": [[1, 0], [0, (1 - 1j) * r2]], "sx": [[(1 + 1j) / 2, (1 - 1j) / 2], [(1 - 1j) / 2, (1 + 1j) / 2]]}
    idx = np.arange(2 ** n)
    bit = lambda q: (idx >> q) & 1                                    # noqa: E731
    for g in gates:
        name, a, b, c = (str(g[0]).lower(), *g[1:4])
        if name in ("rx", "ry", "rz"):
            t = float(eval(str(b), {"__builtins__": {}}, {"pi": math.pi})) / 2
            u = {"rx": [[math.cos(t), -1j * math.sin(t)], [-1j * math.sin(t), math.cos(t)]],
                 "ry": [[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]],
                 "rz": [[np.exp(-1j * t), 0], [0, np.exp(1j * t)]]}[name]
            name, one[name] = name, u
        if name in one:
            u, m = one[name], 1 << a
            lo, hi = s[(idx & m) == 0], s[(idx & m) != 0]
            s[(idx & m) == 0], s[(idx & m) != 0] = u[0][0] * lo + u[0][1] * hi, u[1][0] * lo + u[1][1] * hi
        elif name in ("cx", "cnot", "ccx", "toffoli"):
            ctl = bit(a) & (bit(b) if name in ("ccx", "toffoli") else 1)
            tgt = c if name in ("ccx", "toffoli") else b
            s = np.where(ctl == 1, s[idx ^ (1 << tgt)], s)
        elif name == "cz":
            s = np.where(bit(a) & bit(b), -s, s)
        elif name == "swap":
            s = s[np.where(bit(a) != bit(b), idx ^ (1 << a) ^ (1 << b), idx)]
        elif name in ("qft", "iqft"):
            lo, hi = (int(x) for x in str(a).split("-"))
            k = hi - lo + 1
            f = np.exp((2j if name == "qft" else -2j) * np.pi * np.outer(np.arange(2 ** k), np.arange(2 ** k)) / 2 ** k)
            sub = (idx >> lo) & (2 ** k - 1)
            rest = idx & ~((2 ** k - 1) << lo)
            new = np.zeros_like(s)
            for j in range(2 ** n):
                for y in range(2 ** k):
                    new[rest[j] | (y << lo)] += f[y, sub[j]] * s[j] / math.sqrt(2 ** k)
            s = new
    return [k for k in range(2 ** n) if abs(s[k]) ** 2 > 1e-9]


def mark(g, q):
    """the mark the diagram's formulas give for gate row g on qubit q (for the test)"""
    if not g or not g[0]:
        return ""
    name = str(g[0]).lower()
    label = dict((a, b) for a, b, _ in GATES).get(name, "─?─")
    if name in ("qft", "iqft"):
        lo, hi = (int(x) for x in str(g[1]).split("-"))
        return label if lo <= q <= hi else "───"
    if g[1] == q:
        return "─×─" if name == "swap" else label
    multi = name in MULTI
    qs = [x for x in ([g[1], g[2]] if multi else [g[1]]) + [g[3]] if isinstance(x, int)]
    if multi and g[2] == q:
        return "─⊕─" if name in ("cx", "cnot") else "─×─" if name == "swap" else "─●─"
    if multi and g[3] == q:
        return "─⊕─"
    if multi and min(qs) < q < max(qs):
        return "─┼─"
    return "───"


def name(n):
    return f"QNative-book-{n}-{MODULES[n]['slug']}"


def build(module, variant="student"):
    b = Book(module, variant)
    wb = b.build()
    wb.calls, wb.copies, wb.diagrams, wb.empty_steps, wb.bars = b.calls, b.copies, b.diagrams, b.steps, b.bars
    wb.checks = {t: c[2] for t, c in b.checks.items()}
    wb.score, wb.qnative = b.score, b.qnative
    return wb


def save(wb, path):
    """saves the book, and tells Excel not to flag outcomes such as 01 as numbers stored as text"""
    import zipfile
    wb.save(path)
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.startswith("xl/worksheets/sheet") and item.filename.endswith(".xml"):
                text = data.decode("utf-8")
                tag = '<ignoredErrors><ignoredError sqref="A1:XFD1048576" numberStoredAsText="1"/></ignoredErrors>'
                for before in ("<drawing", "<legacyDrawing", "<tableParts", "<extLst", "</worksheet>"):
                    if before in text:
                        text = text.replace(before, tag + before, 1)
                        break
                data = text.encode("utf-8")
            zout.writestr(item, data)
    os.replace(tmp, path)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(HERE)), "examples",
                                                             "excel", "course")
    os.makedirs(out, exist_ok=True)
    for module in sorted(MODULES):
        path = os.path.join(out, name(module) + ".xlsx")
        save(build(module), path)
        print("wrote", path)


if __name__ == "__main__":
    main()
