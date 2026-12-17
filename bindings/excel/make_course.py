#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Writes the course workbooks of the course at edu.qnative.site: one for each module, for students and teachers.

    python3 bindings/excel/make_course.py [FOLDER]

  examples/excel/course/QNative-course-<n>-<name>.xlsx           for students: tasks with empty yellow cells
  examples/excel/course/teacher/QNative-course-<n>-<name>-teacher.xlsx   for teachers: the same tasks solved, with notes

A sheet for each lesson of the module, a Start sheet with the score. Each task has yellow cells for the answer and a
Check cell that turns green when the answer is right. A circuit is checked by what it does: the workbook runs it with
QCOUNTS, after the gates that prepare each input it needs and before the gates that read it out, and compares the
outcomes, so every correct circuit passes, not only the one in the teacher's file. Without the add-in, or with a
circuit QCOUNTS cannot run, a check says "error: see the counts". The tasks are in course_tasks.py.

tests/test_excel_course.py runs every formula of the add-in through it and lets LibreOffice calculate the rest:
every check of the teacher's files says correct, every check of a wrong answer says not yet. Needs openpyxl."""
import itertools
import os
import sys

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.formula import ArrayFormula

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from course_tasks import MODULES  # noqa: E402

FONT = "Arial"
TITLE = Font(name=FONT, size=15, bold=True, color="161D50")
HEAD = Font(name=FONT, size=11, bold=True, color="161D50")
TEXT = Font(name=FONT, size=10)
BOLD = Font(name=FONT, size=10, bold=True)
NOTE = Font(name=FONT, size=9, italic=True, color="595959")
LINK = Font(name=FONT, size=10, color="0563C1", underline="single")
INPUT = Font(name=FONT, size=10, color="0000FF")
TEACH = Font(name=FONT, size=10, italic=True, color="7F3F00")
INPUT_FILL = PatternFill("solid", start_color="FFF2CC")
HEAD_FILL = PatternFill("solid", start_color="D9E1F2")
TEACH_FILL = PatternFill("solid", start_color="FCE4D6")
GREEN = PatternFill("solid", start_color="C6EFCE")
RED = PatternFill("solid", start_color="FFC7CE")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

EDU = "https://edu.qnative.site/"
SHOTS = 1000
BACKEND = "exact"
OK, NOT, NEED = "✓ correct", "✗ not yet", "error: see the counts"
TOL = 80                       # a share of 1/2 in 1000 shots is 500 ± 16; 80 is five standard deviations
CHECK = "I"                    # the column of the Check cells
ROWS = 6                       # rows for a circuit
COPIES = 11                    # the column (K) of the first copy of a circuit
WIDTHS = (4, 14, 10, 14, 10, 24, 10, 12, 20, 3) + (7, 5, 7, 5, 3) * 4


def name(n):
    return f"QNative-course-{n}-{MODULES[n]['slug']}"


def gates_text(rows):
    return "; ".join(" ".join(str(x) for x in r) for r in rows)


def put(ws, ref, value, font=TEXT, fill=None, wrap=False, border=False, align=None, fmt=None):
    c = ws[ref]
    c.value = value
    c.font = font
    if fill:
        c.fill = fill
    if border:
        c.border = BOX
    if fmt:
        c.number_format = fmt
    if wrap or align:
        c.alignment = Alignment(wrap_text=wrap, vertical="top", horizontal=align)
    return c


def status(cond, empty):
    """The Check cell: empty while the answer is, then correct or not yet"""
    return f'=IF({empty},"",IF({cond},"{OK}","{NOT}"))'


def lit(v):
    """a value as an argument of a formula"""
    if isinstance(v, str):
        return '"' + v + '"'
    if isinstance(v, list):                       # a column of outcomes: an array constant
        return "{" + ";".join(lit(row[0]) for row in v) + "}"
    return "" if v is None else repr(v)


def expand(pattern):
    """the outcomes a pattern such as 0xx stands for: x is either bit"""
    choices = [("0", "1") if ch == "x" else (ch,) for ch in pattern]
    return ["".join(p) for p in itertools.product(*choices)]


class Sheet:
    def __init__(self, ws, variant):
        self.ws, self.variant, self.r = ws, variant, 1
        self.calls = []          # (range, function, [arguments], index) of each formula of the add-in, values resolved
        self.checks = []         # the Check cells that the workbook decides
        self.copies = []         # (range, rows): a circuit copied for an input, as the cells must show it

    def answer(self, good, wrong):
        """the value of a yellow cell in this variant"""
        return {"student": None, "teacher": good, "wrong": wrong}[self.variant]

    def text(self, value, font=TEXT, height=None):
        self.ws.merge_cells(f"B{self.r}:{CHECK}{self.r}")
        put(self.ws, f"B{self.r}", value, font, wrap=True)
        if height:
            self.ws.row_dimensions[self.r].height = height
        self.r += 1

    def task(self, n, task):
        ws = self.ws
        put(ws, f"A{self.r}", n, HEAD)
        put(ws, f"B{self.r}", f"Task {n}", HEAD)
        put(ws, f"{CHECK}{self.r}", "Check", BOLD, HEAD_FILL, align="center")
        check = f"{CHECK}{self.r}"
        self.r += 1
        self.text(task["text"], height=14 * (len(task["text"]) // 110 + 1))
        getattr(self, task["kind"])(task, check)
        # the teacher's note; an empty row in the students' version, so both have the same layout
        teacher = self.variant == "teacher"
        self.text("Teacher: " + task["note"] if teacher else None, TEACH,
                  height=14 * (len(task["note"]) // 110 + 1) if teacher else None)
        self.r += 1

    # ---- answers typed into cells

    def cells(self, task, check):
        """numbers in a grid of cells (a matrix, a vector, a pair): each is checked against the answer"""
        ws, top = self.ws, self.r
        grid = task["answer"]
        heads = task.get("heads")
        if heads:
            for j, h in enumerate(heads):
                put(ws, f"{get_column_letter(3 + j)}{top}", h, BOLD, HEAD_FILL, align="center")
            top += 1
        put(ws, f"B{top}", task.get("label", "Your answer"), BOLD)
        refs, wants = [], []
        for i, row in enumerate(grid):
            for j, good in enumerate(row):
                ref = f"{get_column_letter(3 + j)}{top + i}"
                want = good[1:] if isinstance(good, str) else repr(good)
                bad = 7 if isinstance(good, str) or good != 7 else 8
                put(ws, ref, self.answer(good, bad), INPUT, INPUT_FILL, border=True, fmt=task.get("fmt", "0.0000"))
                refs.append(ref)
                wants.append(want)
        tol = task.get("tol", 0.001)
        cond = "AND(" + ",".join(f"ABS({r}-({w}))<={tol}" for r, w in zip(refs, wants)) + ")"
        ws[check] = status(cond, f"COUNT({','.join(refs)})<{len(refs)}")
        self.checks.append(check)
        self.last = f"{refs[0]}:{refs[-1]}"
        self.r = top + len(grid) + 1

    def product(self, task, check):
        """a matrix computed with a formula of the student's from the matrix of the task before"""
        ws, top = self.ws, self.r
        put(ws, f"B{top}", task.get("label", "Result"), BOLD)
        want = task["answer"]
        n = len(want)
        for i in range(n):
            for j in range(n):
                put(ws, f"{'CDEF'[j]}{top + i}", None, INPUT, INPUT_FILL, border=True, fmt="0.0000")
        rng = f"C{top}:{'CDEF'[n - 1]}{top + n - 1}"
        if self.variant != "student":
            m = self.last                                 # the wrong answer: the matrix itself
            ws[f"C{top}"] = ArrayFormula(rng, task["formula"].format(m=m) if self.variant == "teacher" else f"={m}")
        cond = "AND(" + ",".join(f"ABS({'CDEF'[j]}{top + i}-({want[i][j]}))<0.001"
                                 for i in range(n) for j in range(n)) + ")"
        ws[check] = status(cond, f"COUNT({rng})<{n * n}")
        self.checks.append(check)
        self.r = top + n + 1

    def number(self, task, check):
        ws, top = self.ws, self.r
        put(ws, f"B{top}", "Your answer", BOLD)
        good = task["answer"]
        tol = task.get("tol", 0)
        put(ws, f"C{top}", self.answer(good, good + 10 * tol + 1), INPUT, INPUT_FILL, border=True)
        cond = f"ABS(C{top}-({good}))<={task.get('tol', 0)}"
        ws[check] = status(cond, f'C{top}=""')
        self.checks.append(check)
        self.r = top + 1
        if "run" in task:
            self.experiment(task["run"], None)

    def text_answer(self, task, check):
        """a word or a bit string: compared without regard to case and spaces"""
        ws, top = self.ws, self.r
        put(ws, f"B{top}", "Your answer", BOLD)
        good = task["answer"]
        put(ws, f"C{top}", self.answer(good, task["wrong"]), INPUT, INPUT_FILL, border=True, fmt="@")
        ws[check] = status(f'UPPER(SUBSTITUTE(C{top}," ",""))="{good.upper().replace(" ", "")}"', f'C{top}=""')
        self.checks.append(check)
        self.r = top + 1

    def choice(self, task, check):
        ws, top = self.ws, self.r
        dv = DataValidation(type="list", formula1='"' + ",".join(task["options"]) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        states = task.get("states")
        if states:
            for k, h in enumerate(("state", "a00", "a01", "a10", "a11", task.get("ask", "entangled?"))):
                put(ws, f"{'BCDEFG'[k]}{top}", h, BOLD, HEAD_FILL)
            conds, empties = [], []
            for i, (label, amps) in enumerate(states):
                r = top + 1 + i
                put(ws, f"B{r}", label)
                for k, a in enumerate(amps):
                    put(ws, f"{'CDEF'[k]}{r}", a, fmt="0.000")
                good = task["answer"][i]
                put(ws, f"G{r}", self.answer(good, "yes" if good == "no" else "no"), INPUT, INPUT_FILL, border=True)
                dv.add(f"G{r}")
                conds.append(f'(G{r}="yes")=(ABS(C{r}*F{r}-D{r}*E{r})>0.000001)')
                empties.append(f'G{r}=""')
            ws[check] = status("AND(" + ",".join(conds) + ")", "OR(" + ",".join(empties) + ")")
            self.r = top + 1 + len(states)
        else:
            put(ws, f"B{top}", "Your answer", BOLD)
            good = task["answer"]
            wrong = next(o for o in task["options"] if o != good)
            ws.merge_cells(f"C{top}:F{top}")
            put(ws, f"C{top}", self.answer(good, wrong), INPUT, INPUT_FILL, border=True)
            dv.add(f"C{top}")
            put(ws, f"G{top}", "choose from the list", NOTE)
            ws[check] = status(f'C{top}="{good}"', f'C{top}=""')
            self.r = top + 1
        self.checks.append(check)

    def open(self, task, check):
        ws, top = self.ws, self.r
        ws.merge_cells(f"B{top}:H{top + 1}")
        put(ws, f"B{top}", self.answer(task["answer"], None), INPUT, INPUT_FILL, wrap=True, border=True)
        ws.row_dimensions[top].height = 22
        ws.row_dimensions[top + 1].height = 22
        ws[check] = "the teacher checks"
        ws[check].font = NOTE
        self.r = top + 2

    # ---- the add-in

    def experiment(self, task, check):
        """a formula of the add-in with fixed arguments, to run and look at: nothing to check"""
        ws, top = self.ws, self.r
        fn, args = task["call"]
        rows, cols = task.get("shape", (1, 1))
        formula = f"={fn}({','.join(lit(a) for a in args)})"
        put(ws, f"B{top}", "Run it:", BOLD)
        put(ws, f"C{top}", formula[1:], NOTE)
        for i, h in enumerate(task.get("heads", ())):
            put(ws, f"F{top + i}", h, align="right", fmt="@")
        rng = f"G{top}:{get_column_letter(6 + cols)}{top + rows - 1}"
        if (rows, cols) == (1, 1):
            put(ws, f"G{top}", formula, BOLD)
        else:
            ws[f"G{top}"] = ArrayFormula(rng, formula)
            ws[f"G{top}"].font = BOLD
        self.calls.append((rng, fn, list(args), False))
        if check:
            ws[check] = "nothing to check"
            ws[check].font = NOTE
        self.r = top + rows

    def addin(self, task, check):
        """the student's cells as arguments of a formula of the add-in; its result is checked"""
        ws, top = self.ws, self.r
        refs, vals = [], []
        for i, inp in enumerate(task["inputs"]):
            r = top + i
            put(ws, f"B{r}", inp["label"], BOLD)
            ws.merge_cells(f"C{r}:E{r}")
            v = self.answer(inp["answer"], inp["wrong"])
            put(ws, f"C{r}", v, INPUT, INPUT_FILL, border=True, fmt="@" if isinstance(inp["answer"], str) else None)
            refs.append(f"C{r}")
            vals.append(v)
        fn, args = task["call"]
        text = ",".join(refs[a[1]] if isinstance(a, tuple) else lit(a) for a in args)
        resolved = [vals[a[1]] if isinstance(a, tuple) else a for a in args]
        call = f"{fn}({text})"
        if task.get("index"):
            call = f"INDEX({call},1,1)"
        res = f"G{top}"
        empty = "OR(" + ",".join(f'{r}=""' for r in refs) + ")"
        put(ws, f"F{top}", task.get("result", "result"), align="right")
        put(ws, res, f'=IF({empty},"",{call})', BOLD, fmt="0.000000")
        self.calls.append((res, fn, resolved, bool(task.get("index"))))
        want, tol = task["expect"], task.get("tol", 0.001)
        cond = f"{res}<={want}+{tol}" if task.get("at_most") else f"ABS({res}-({want}))<={tol}"
        ws[check] = f'=IF({empty},"",IF(ISERROR({res}),"{NEED}",IF({cond},"{OK}","{NOT}")))'
        self.checks.append(check)
        self.r = top + max(len(refs), 1) + 1

    def circuit(self, task, check):
        """a circuit of the student's, run after each check's input gates and before its readout gates"""
        ws, top = self.ws, self.r
        for k, h in enumerate(("gate", "qubit", "qubit or angle", "qubit")):
            put(ws, f"{'BCDE'[k]}{top}", h, BOLD, HEAD_FILL)
        for k, h in enumerate(("run", "outcome", f"count of {SHOTS}")):
            put(ws, f"{'FGH'[k]}{top}", h, BOLD, HEAD_FILL)
        rows = {"teacher": task["answer"], "wrong": task.get("wrong", [])}.get(self.variant, [])
        checks = task["checks"]
        outs = [[o for p in c["want"] for o in expand(p)] for c in checks]
        height = max(ROWS, len(task["answer"]) + 1)
        first, last = top + 1, top + height
        given = []
        for i in range(height):
            row = list(rows[i]) if i < len(rows) else []
            row += [None] * (4 - len(row))
            given.append(row)
            for k in range(4):
                put(ws, f"{'BCDE'[k]}{first + i}", row[k], INPUT, INPUT_FILL, border=True)
        circ = f"$B${first}:$E${last}"
        empty = f"COUNTA({circ})=0"
        conds, counts = [], []
        allowed = task.get("gates")
        if allowed:
            match = "{" + ",".join(f'"{g}"' for g in allowed) + "}"
            put(ws, f"B{last + 1}", f"Gates allowed: {', '.join(allowed)}"
                + (f"; at most {task['most']} of them" if task.get("most") else ""), NOTE)
            conds.append(f"SUMPRODUCT(($B${first}:$B${last}<>\"\")*ISNA(MATCH($B${first}:$B${last},{match},0)))=0")
            if task.get("most"):
                conds.append(f"COUNTA($B${first}:$B${last})<={task['most']}")
        row, col = first, COPIES
        copied = False
        for c, oc in zip(checks, outs):
            pre, post = c.get("pre", []), c.get("post", [])
            label = (f"after {gates_text(pre)}" if pre else "from 0") + (f", then {gates_text(post)}" if post else "")
            put(ws, f"F{row}", label, NOTE)
            for i, o in enumerate(oc):
                put(ws, f"G{row + i}", o, align="right", fmt="@")
            if pre or post:
                copied = True
                letters = [get_column_letter(col + k) for k in range(4)]
                put(ws, f"{letters[0]}{top}", label, BOLD, HEAD_FILL)
                r, vals = first, []
                for g in pre:
                    for k in range(4):
                        put(ws, f"{letters[k]}{r}", (list(g) + [None] * 3)[k], NOTE)
                    vals.append((list(g) + [None] * 3)[:4])
                    r += 1
                for i in range(height):
                    for k in range(4):
                        src = f"{'BCDE'[k]}{first + i}"
                        put(ws, f"{letters[k]}{r}", f'=IF({src}="","",{src})', NOTE)
                    vals.append(list(given[i]))
                    r += 1
                for g in post:
                    for k in range(4):
                        put(ws, f"{letters[k]}{r}", (list(g) + [None] * 3)[k], NOTE)
                    vals.append((list(g) + [None] * 3)[:4])
                    r += 1
                src = f"{letters[0]}{first}:{letters[3]}{r - 1}"
                self.copies.append((src, vals))
                col += 5
            else:
                src, vals = circ, given
            rng = f"H{row}:H{row + len(oc) - 1}"
            ws[f"H{row}"] = ArrayFormula(rng, f'=IF({empty},"",QCOUNTS({src},{SHOTS},"{BACKEND}",'
                                              f'G{row}:G{row + len(oc) - 1}))')
            ws[f"H{row}"].font = BOLD
            self.calls.append((rng, "QCOUNTS", [vals, SHOTS, BACKEND, [[o] for o in oc]], False))
            k = row
            for p, share in c["want"].items():
                n = len(expand(p))
                total = f"SUM(H{k}:H{k + n - 1})"
                conds.append(f"ABS({total}-{round(share * SHOTS)})<={TOL if 0 < share < 1 else 0}")
                k += n
            counts.append(f"H{row}:H{row + len(oc) - 1}")
            row += len(oc)
        if copied:
            put(ws, f"{get_column_letter(COPIES)}{top - 1}", "the circuit for each run, filled in from the yellow cells",
                NOTE)
        errs = "OR(" + ",".join(f"ISERROR(SUM({c}))" for c in counts) + ")"
        ws[check] = f'=IF({empty},"",IF({errs},"{NEED}",IF(AND({",".join(conds)}),"{OK}","{NOT}")))'
        self.checks.append(check)
        self.r = max(last + (1 if allowed else 0), row - 1) + 1


def start(ws, variant, module, sheets):
    for c, w in zip("ABCDEF", (3, 26, 46, 14, 10, 10)):
        ws.column_dimensions[c].width = w
    put(ws, "B1", f"Module {module}. {MODULES[module]['title']}", TITLE)
    if variant == "teacher":
        put(ws, "B2", "TEACHER'S VERSION: every task solved, with notes. Do not give this file to students.",
            Font(name=FONT, size=11, bold=True, color="C00000"), TEACH_FILL)
    lines = [
        f"Exercises for the lessons of module {module} of the course at edu.qnative.site.",
        "Read a lesson first, then do its sheet. Your answers go into the yellow cells.",
        f"The Check cell of a task says {OK} when the answer is right. Circuits are checked by running them, so any "
        "correct circuit passes.",
        "Circuits: one gate in a row: the gate (h, x, cx, ...), then its qubits, or its qubit and an angle "
        "(rz 0 pi/2).",
        "Outcomes are written with qubit 0 last: 01 means qubit 0 gave 1 and qubit 1 gave 0.",
        "The circuits run with the QNative add-in. Without it the results show #NAME?, and a circuit with a mistake "
        f"shows #VALUE! there; the Check cell then says \"{NEED}\".",
    ]
    for i, line in enumerate(lines):
        ws.merge_cells(f"B{4 + i}:F{4 + i}")
        put(ws, f"B{4 + i}", line, wrap=True)
    put(ws, "B11", "The add-in", BOLD)
    put(ws, "C11", "=QNATIVE()")
    put(ws, "C12", "Get it: https://docs.qnative.site/runtimes/excel.html (Windows, Mac and Excel on the web)", NOTE)
    put(ws, "B14", "Sheet", BOLD, HEAD_FILL)
    put(ws, "C14", "Lesson to read first", BOLD, HEAD_FILL)
    put(ws, "D14", "Correct", BOLD, HEAD_FILL)
    for i, (title, page, lesson, checks) in enumerate(sheets):
        r = 15 + i
        c = put(ws, f"B{r}", title, LINK)
        c.hyperlink = f"#'{title}'!A1"
        c = put(ws, f"C{r}", lesson, LINK)
        c.hyperlink = EDU + page + ".html"
        put(ws, f"D{r}", f'=COUNTIF(\'{title}\'!{CHECK}1:{CHECK}300,"{OK}")&" of {checks}"')
    r = 15 + len(sheets)
    total = sum(s[3] for s in sheets)
    put(ws, f"B{r}", "All", BOLD)
    parts = "+".join(f"COUNTIF('{s[0]}'!{CHECK}1:{CHECK}300,\"{OK}\")" for s in sheets)
    put(ws, f"D{r}", f'={parts}&" of {total}"', BOLD)
    put(ws, f"B{r + 2}", "© 2026 Quantag IT Solutions GmbH", NOTE)


def build(module, variant="student"):
    """variant: student (empty yellow cells), teacher (solved, with notes) or wrong (a wrong answer in every
    task, for the test)"""
    wb = Workbook()
    ws0 = wb.active
    ws0.title = "Start"
    made, sheets = [], []
    for title, page, lesson, tasks in MODULES[module]["sheets"]:
        ws = wb.create_sheet(title)
        for i, w in enumerate(WIDTHS, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        s = Sheet(ws, variant)
        put(ws, "B1", f"{title}. {lesson}", TITLE)
        c = put(ws, "B2", f"Lesson: {EDU}{page}.html", LINK)
        c.hyperlink = f"{EDU}{page}.html"
        c = put(ws, "B3", "Back to Start", LINK)
        c.hyperlink = "#'Start'!A1"
        s.r = 5
        for n, task in enumerate(tasks, 1):
            s.task(n, task)
        ws.conditional_formatting.add(f"{CHECK}1:{CHECK}300",
                                      FormulaRule(formula=[f'LEFT({CHECK}1,1)="✓"'], fill=GREEN))
        ws.conditional_formatting.add(f"{CHECK}1:{CHECK}300",
                                      FormulaRule(formula=[f'LEFT({CHECK}1,1)="✗"'], fill=RED))
        ws.freeze_panes = "A5"
        made.append(s)
        sheets.append((title, page, lesson, len(s.checks)))
    start(ws0, variant, module, sheets)
    titles = [t for t, *_ in MODULES[module]["sheets"]]
    wb.calls = {t: s.calls for t, s in zip(titles, made)}
    wb.checks = {t: s.checks for t, s in zip(titles, made)}
    wb.copies = {t: s.copies for t, s in zip(titles, made)}
    return wb


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "examples", "excel", "course")
    os.makedirs(out, exist_ok=True)
    for module in sorted(MODULES):
        for variant, suffix, folder in (("student", "", out), ("teacher", "-teacher", os.path.join(out, "teacher"))):
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, name(module) + suffix + ".xlsx")
            build(module, variant).save(path)
            print("wrote", path)


if __name__ == "__main__":
    main()
