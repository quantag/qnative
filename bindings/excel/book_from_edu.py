#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Takes the lessons of edu.qnative.site into the textbooks in Excel (make_book.py): the text of each lesson as
blocks, and its figures as pictures.

    python3 bindings/excel/book_from_edu.py PATH/TO/qnative/edu

writes bindings/excel/book/lessons.json and bindings/excel/book/figures/<name>.png (the figures need Playwright and
Chromium; without them only the text is written). Run it again when the lessons change.

A lesson's blocks, in order, up to its exercises ("Check yourself", which the books take from course_tasks.py):
  {"t": "h", "text", "level"}         a heading; level is "1 minute", "The math" or "Pro" when the lesson marks it
  {"t": "p", "text"}                  a paragraph; {"t": "li", "text", "n"}: an item of a list, n its number or ""
  {"t": "eq", "text"}                 a displayed equation; {"t": "code", "text"}: lines of code
  {"t": "table", "rows"}              a table: rows of cells, the first row its heading
  {"t": "card", "text"}               a box that sums up
  {"t": "fig", "name", "caption"}     a figure
  {"t": "circuit", "gates", "title"}  a circuit to run, as rows [gate, qubit, qubit or angle, qubit]
  {"t": "vqe", "hamiltonian", "ansatz", "ground"}
The boxes "Run it with QNative" are left out: the book runs everything itself."""
import html
import json
import os
import re
import sys
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "book")


SUP = dict(zip("0123456789+-−=()niTt*†", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿⁱᵀᵗ*†"))
SUB = dict(zip("0123456789+-−=()", "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎"))


def script(m):
    """a superscript or subscript in Unicode where every character has one, else ^(...) or _(...)"""
    body, table = m.group(2), SUP if m.group(1) == "\x01" else SUB
    if all(ch in table for ch in body):
        return "".join(table[ch] for ch in body)
    mark = "^" if m.group(1) == "\x01" else "_"
    return mark + (body if len(body) == 1 else "(" + body + ")")


def inline(text):
    """the text of a paragraph: the lesson's matrix and vector shorthands written out"""
    while True:                                    # innermost first: s_i inside a superscript
        new = re.sub(r"([\x01\x03])([^\x01-\x04]*)[\x02\x04]", script, text)
        if new == text:
            break
        text = new
    text = re.sub(r"\[\[(.+?)\]\]", lambda m: "(" + re.sub(r"\s+", " ", m.group(1).strip()) + ")", text, flags=re.S)
    text = re.sub(r"\(\((.+?)\)\)", lambda m: "(" + re.sub(r"\s+", " ", m.group(1).strip()) + ")ᵀ", text, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def gates(circuit):
    """circuit text as rows; a range such as h 0-2 becomes a gate on each qubit"""
    rows = []
    for part in circuit.split(";"):
        w = part.split()
        if not w:
            continue
        if len(w) in (2, 3) and re.fullmatch(r"\d+-\d+", w[1]) and w[0] not in ("qft", "iqft"):
            a, b = map(int, w[1].split("-"))
            rows += [[w[0], q, w[2] if len(w) == 3 else None, None] for q in range(a, b + 1)]
            continue
        row = [w[0]]
        for x in w[1:]:
            row.append(int(x) if re.fullmatch(r"\d+", x) else x)
        rows.append((row + [None] * 4)[:4])
    return rows


class Lesson(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.blocks, self.stack, self.text, self.level, self.skip, self.stop = [], [], None, "", 0, False
        self.counter = []
        self.table, self.row, self.cell, self.pending = None, None, None, []

    def handle_starttag(self, tag, attrs):
        if self.stop:
            return
        a = dict(attrs)
        cls = a.get("class", "")
        if tag in ("sup", "sub") and not self.skip:
            self.handle_data("\x01" if tag == "sup" else "\x03")
            return
        if self.skip:
            if tag == "div":
                self.skip += 1
            return
        if tag == "div" and cls == "run":
            self.skip = 1
            return
        if tag == "div" and cls == "qsim":
            self.blocks.append(dict(t="circuit", gates=gates(a["data-circuit"]), title=a.get("data-title", "")))
            return
        if tag == "div" and cls == "bloch-widget":
            if a.get("data-gates"):
                g = [[x, 0, None, None] for x in a["data-gates"].split()]
            else:
                g = gates(a.get("data-circuit", "h 0"))
            self.blocks.append(dict(t="circuit", gates=g, title=a.get("data-title", "")))
            return
        if tag == "div" and cls == "vqe-widget":
            self.blocks.append(dict(t="vqe", hamiltonian=a["data-hamiltonian"], ansatz=a["data-ansatz"],
                                    ground=a.get("data-ground", "").replace("−", "-")))
            return
        if tag == "table":
            self.table = []
            return
        if self.table is not None:
            if tag == "tr":
                self.row = []
            elif tag in ("td", "th"):
                self.cell = []
            return
        if tag == "pre":
            self.stack.append("code")
            self.text = []
            return
        if tag == "span" and "level" in cls:
            self.level, self.text = "", []
            self.stack.append("level")
            return
        if tag in ("ol", "ul"):
            self.counter.append(0 if tag == "ol" else None)
        if tag in ("h2", "h3", "p", "li") or (tag == "div" and cls in ("eq", "card")):
            kind = {"h2": "h", "h3": "h", "p": "p", "li": "li"}.get(tag, cls)
            self.stack.append(kind)
            self.text = []
            return
        if tag == "br" and self.text is not None:
            self.text.append(" ")

    def handle_endtag(self, tag):
        if tag in ("sup", "sub") and not self.skip and not self.stop:
            self.handle_data("\x02" if tag == "sup" else "\x04")
            return
        if self.stop:
            return
        if self.skip:
            if tag == "div":
                self.skip -= 1
            return
        if self.table is not None:
            if tag in ("td", "th") and self.cell is not None:
                self.row.append(inline("".join(self.cell)))
                self.cell = None
            elif tag == "tr" and self.row is not None:
                self.table.append(self.row)
                self.row = None
            elif tag == "table":
                block, self.table = dict(t="table", rows=self.table), None
                if self.stack:
                    self.pending.append(block)        # after the paragraph or item it sits in
                else:
                    self.blocks.append(block)
            return
        if tag in ("ol", "ul") and self.counter:
            self.counter.pop()
            return
        if not self.stack:
            return
        kind = self.stack[-1]
        if kind == "code" and tag == "pre":
            self.stack.pop()
            code = html.unescape("".join(self.text)).strip("\n")
            self.text = None
            self.blocks.append(dict(t="code", text=code))
            return
        if kind == "level" and tag == "span":
            self.stack.pop()
            self.level = inline("".join(self.text))
            self.text = []
            return
        if (kind == "h" and tag in ("h2", "h3")) or (kind in ("p", "li") and tag in ("p", "li")) or \
                (kind in ("eq", "card") and tag == "div"):
            self.stack.pop()
            text = inline("".join(self.text or []))
            self.text = None
            if kind == "h" and text == "Check yourself":
                self.stop = True
                return
            if not text:
                return
            if kind == "h":
                self.blocks.append(dict(t="h", text=text, level=self.level, sub=tag == "h3"))
                self.level = ""
            elif kind == "li":
                n = ""
                if self.counter and self.counter[-1] is not None:
                    self.counter[-1] += 1
                    n = str(self.counter[-1])
                self.blocks.append(dict(t="li", text=text, n=n))
            else:
                self.blocks.append(dict(t=kind, text=text))
            self.blocks += self.pending
            self.pending = []

    def handle_data(self, data):
        if self.skip or self.stop:
            return
        if self.table is not None:
            if self.cell is not None:
                self.cell.append(data)
        elif self.text is not None:
            self.text.append(data)

    def handle_entityref(self, name):
        self.handle_data(f"&{name};")

    def handle_charref(self, name):
        self.handle_data(f"&#{name};")


def lesson(path):
    text = open(path, encoding="utf-8").read()
    title, lead, body = text.split("\n", 2)
    blocks = []
    # figures sit between blocks: cut the body at them
    parts = re.split(r"\{\{fig:([a-z0-9-]+)\|(.+?)\}\}", body, flags=re.S)
    for i in range(0, len(parts), 3):
        p = Lesson()
        p.feed(parts[i])
        blocks += p.blocks
        if i + 2 < len(parts):
            blocks.append(dict(t="fig", name=parts[i + 1], caption=inline(parts[i + 2])))
        if p.stop:
            break
    return dict(title=title[6:].strip(), lead=inline(re.sub(r"<[^>]+>", "", lead[5:])), blocks=blocks)


def figures(edu, names):
    """each SVG figure as a PNG, drawn by Chromium (Playwright for Node.js) with the course's light theme"""
    import subprocess
    import tempfile
    os.makedirs(os.path.join(OUT, "figures"), exist_ok=True)
    css = open(os.path.join(edu, "src", "assets", "edu.css"), encoding="utf-8").read()
    pages = {}
    for name in sorted(names):
        svg = open(os.path.join(edu, "src", "figures", name + ".svg"), encoding="utf-8").read()
        pages[os.path.join(OUT, "figures", name + ".png")] = (
            f'<html data-theme="light"><head><style>{css}</style></head><body style="margin:0;background:#fff">'
            f'<div style="display:inline-block;padding:8px;background:#fff"><figure class="fig" style="margin:0">{svg}</figure></div></body></html>')
    script = """
const {chromium} = require('playwright');
const pages = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({deviceScaleFactor: 2});
  for (const [out, html] of Object.entries(pages)) {
    await p.setContent(html);
    await p.locator('body > div').screenshot({path: out});
  }
  await b.close();
})();
"""
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "pages.json"), "w", encoding="utf-8").write(json.dumps(pages))
        open(os.path.join(d, "draw.js"), "w").write(script)
        r = subprocess.run(["node", os.path.join(d, "draw.js"), os.path.join(d, "pages.json")],
                           capture_output=True, text=True)
        if r.returncode:
            print("figures not drawn (needs node and playwright):", r.stderr[-300:])


def main():
    edu = sys.argv[1]
    sys.path.insert(0, edu)
    import build                                   # the course's own order of lessons
    lessons = {}
    for _, pages in build.NAV[1:]:
        for page in pages:
            lessons[page] = lesson(os.path.join(edu, "src", "pages", page + ".html"))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "lessons.json"), "w", encoding="utf-8") as f:
        json.dump(lessons, f, ensure_ascii=False, indent=1)
    names = {b["name"] for l in lessons.values() for b in l["blocks"] if b["t"] == "fig"}
    figures(edu, names)
    print(f"{len(lessons)} lessons, {sum(len(l['blocks']) for l in lessons.values())} blocks, {len(names)} figures")


if __name__ == "__main__":
    main()
