#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Row heights that fit the text, as Excel draws it: Excel keeps a row's height as written and does not grow it for
wrapped text when it opens a file, so a row too low cuts its text.

The widths of the characters come from book/metrics.json: the advance of each character in Carlito and Caladea,
whose metrics are those of Calibri and Cambria, and a fixed width for Consolas. A file and not the fonts, so the
heights are the same on every machine.

    python3 bindings/excel/fit.py --metrics      writes book/metrics.json (needs Pillow and the Carlito, Caladea fonts)
"""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
METRICS = os.path.join(HERE, "book", "metrics.json")
FONTDIR = "/usr/share/fonts/truetype/crosextra"
FACES = {"sans": "Carlito", "serif": "Caladea"}
MONO = 0.55                    # Consolas: every character 0.55 of the size
LINE = 1.364                   # a line of Calibri, in points for each point of its size (11 points: 15)
SAFETY = 1.01                  # a little room for kerning and rounding

_metrics = None


def metrics():
    global _metrics
    if _metrics is None:
        _metrics = json.load(open(METRICS, encoding="utf-8"))
    return _metrics


def family(name):
    name = (name or "Calibri").lower()
    if name in ("consolas", "courier new", "cascadia mono"):
        return "mono"
    if name in ("cambria", "cambria math"):
        return "serif"
    return "sans"


def width_pt(text, name="Calibri", size=11, bold=False, italic=False):
    """the width of a line of text, in points"""
    fam = family(name)
    if fam == "mono":
        return len(text) * MONO * size
    table = metrics()[fam + ("-bold" if bold else "") + ("-italic" if italic else "")]
    avg = table.get("avg", 0.5)
    return SAFETY * size * sum(table.get(ch, avg) for ch in text)


def column_pt(ws, letter):
    """a column's width in points (Excel: characters of 7 pixels and 5 pixels of padding, 0.75 points a pixel)"""
    d = ws.column_dimensions.get(letter)
    if d is not None and d.hidden:
        return 0
    w = d.width if d is not None and d.width else 8.43
    return (math.floor(w * 7 + 5)) * 0.75


def lines(text, name, size, bold, italic, room):
    """how many lines the text takes when wrapped into room points"""
    n = 0
    for para in str(text).split("\n"):
        n += 1
        cur = 0.0
        space = width_pt(" ", name, size, bold, italic)
        for word in re.split(r" +", para):
            w = width_pt(word, name, size, bold, italic)
            if cur and cur + space + w > room:
                n += 1
                cur = w
                while cur > room:                       # a word longer than a line breaks
                    n += 1
                    cur -= room
            else:
                cur = cur + space + w if cur else w
    return n


def spans(ws):
    """the merged ranges: top-left cell -> (the letters of its columns, its rows)"""
    from openpyxl.utils import get_column_letter as L
    out = {}
    for m in ws.merged_cells.ranges:
        out[(m.min_row, m.min_col)] = ([L(c) for c in range(m.min_col, m.max_col + 1)],
                                       list(range(m.min_row, m.max_row + 1)))
    return out


def height(ws, rows):
    return sum(0 if ws.row_dimensions[r].hidden else (ws.row_dimensions[r].height or 15) for r in rows)


def text_cells(ws):
    """(cell, columns) of the cells that hold text to show: values, not formulas"""
    sp = spans(ws)
    for row in ws.iter_rows():
        for c in row:
            v = c.value
            if v is None or not isinstance(v, str) or v == "":
                continue
            if c.data_type == "f" or (v.startswith("=") and c.data_type != "s"):
                continue
            yield c, *sp.get((c.row, c.column), ([c.column_letter], [c.row]))


def need(c, cols, ws):
    """(height the cell needs in points, its width, the room it has)"""
    f = c.font
    size = float(f.sz or 11)
    room = sum(column_pt(ws, x) for x in cols) - 4.5 - 6.75 * float(c.alignment.indent or 0)
    if c.alignment.wrap_text:
        n = lines(c.value, f.name, size, f.b, f.i, room)
    else:
        n = str(c.value).count("\n") + 1
    width = max(width_pt(p, f.name, size, f.b, f.i) for p in str(c.value).split("\n"))
    return n * LINE * size, width, room


def fit(ws):
    """wraps the text of a cell too narrow for it, and grows each row to what its text needs; never shrinks one"""
    from openpyxl.styles import Alignment
    for _, ref, what, *_ in problems(ws):
        if what == "too wide":
            a = ws[ref].alignment
            ws[ref].alignment = Alignment(horizontal=a.horizontal, vertical=a.vertical or "top", wrap_text=True,
                                          indent=a.indent)
    for c, cols, rows in text_cells(ws):
        h, _, _ = need(c, cols, ws)
        have = height(ws, rows)
        shown = [r for r in rows if not ws.row_dimensions[r].hidden]
        if have < h and shown:
            for r in shown:                        # the extra height shared by the rows of the cell
                d = ws.row_dimensions[r]
                d.height = round((d.height or 15) + (h - have) / len(shown) + 0.05, 1)


def problems(ws, overflow=True):
    """the cells whose text does not fit: too low a row, or a line wider than its cell with a neighbour in the way"""
    out = []
    for c, cols, rows in text_cells(ws):
        if ws.row_dimensions[c.row].hidden or ws.column_dimensions[cols[0]].hidden:
            continue
        h, width, room = need(c, cols, ws)
        if height(ws, rows) + 0.3 < h:
            out.append((ws.title, c.coordinate, "row too low", round(height(ws, rows), 1), round(h, 1)))
        if overflow and not c.alignment.wrap_text and width > room:
            nxt = ws.cell(row=c.row, column=c.column + len(cols))
            if nxt.value not in (None, "") or c.alignment.horizontal in ("center", "right"):
                out.append((ws.title, c.coordinate, "too wide", round(room), round(width)))
    return out


def write_metrics():
    from PIL import ImageFont
    chars = set(chr(c) for c in range(32, 127))
    for path in (os.path.join(HERE, "book", "lessons.json"), os.path.join(HERE, "course_tasks.py")):
        chars |= set(open(path, encoding="utf-8").read())
    chars |= set("◀▶▸✎✓✗●○■□─│┼⊕×†√⟨⟩·…—–ψφθπ")
    chars = sorted(ch for ch in chars if ch.isprintable())
    out = {}
    for fam, face in FACES.items():
        for style, suffix in (("", "Regular"), ("-bold", "Bold"), ("-italic", "Italic"),
                              ("-bold-italic", "BoldItalic")):
            f = ImageFont.truetype(os.path.join(FONTDIR, f"{face}-{suffix}.ttf"), 1000)
            table = {ch: round(f.getlength(ch) / 1000, 4) for ch in chars}
            table["avg"] = round(sum(table[ch] for ch in "abcdefghijklmnopqrstuvwxyz") / 26, 4)
            out[fam + style] = table
    with open(METRICS, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    print("wrote", METRICS, len(chars), "characters")


if __name__ == "__main__":
    import sys
    if "--metrics" in sys.argv:
        write_metrics()
