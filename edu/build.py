#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Builds the learning portal (edu.qnative.site) from edu/src into edu/site. Standard library only.

    python3 edu/build.py            # writes edu/site
    cd edu/site && python3 -m http.server 8000

A page is edu/src/pages/<name>.html: a first line `title: ...`, a second line `lead: ...`, then HTML.
In the HTML, [[1 0; 0 1]] is a matrix, (( a; b )) a column vector, and {{fig:name|caption}} the picture
edu/src/figures/name.svg with its caption.
Every link is relative, so the site works at edu.qnative.site/ and in a folder such as qnative.site/edu/.
"""
import html
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "src", HERE / "site"
SITE_URL = "https://edu.qnative.site"   # where the portal is published

# (section, [pages]) in reading order
NAV = [
    ("Course", ["index"]),
    ("1. Linear algebra", ["complex-numbers", "vectors", "matrices", "eigenvalues", "tensor-product"]),
    ("2. Quantum physics", ["experiments", "superposition", "measurement", "evolution", "no-cloning"]),
    ("3. The quantum computer", ["qubit", "bloch-sphere", "quantum-computer", "hardware", "noise"]),
    ("4. Circuits and gates", ["gates", "entanglement", "multi-qubit-gates", "compiling"]),
    ("5. Example circuits", ["bell", "ghz", "teleportation", "superdense-coding", "random-numbers"]),
    ("6. Algorithms", ["deutsch-jozsa", "bernstein-vazirani", "grover", "fourier", "shor", "vqe", "qaoa"]),
    ("7. Quantum chemistry", ["molecular-hamiltonian", "hartree-fock", "fermion-mappings", "uccsd", "active-space", "molecules"]),
    ("8. Measurement-based and topological", ["stabilizers", "mbqc", "surface-code", "topological-qubits"]),
]
# pages outside the course: in no menu and no pager, linked from the footer
EXTRA = ["privacy", "dojo", "dojo-de"]
# the Excel workbook of each lesson: src/workbooks.json, {page: {file, sheet, tasks}}; the files in src/downloads
WORKBOOKS = json.loads((SRC / "workbooks.json").read_text(encoding="utf-8"))
ADDIN = "https://docs.qnative.site/runtimes/excel.html"


def cells(text, sep):
    return [c.strip() for c in text.split(sep)]


def matrix(m):
    rows = [r.split() for r in cells(m.group(1), ";")]
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="mx"><tbody>{body}</tbody></table>'


def vector(m):
    body = "".join(f"<tr><td>{c}</td></tr>" for c in cells(m.group(1), ";"))
    return f'<table class="mx"><tbody>{body}</tbody></table>'


def figure(m):
    svg = (SRC / "figures" / f"{m.group(1)}.svg").read_text(encoding="utf-8")
    return f'<figure class="fig">{svg}<figcaption>{m.group(2).strip()}</figcaption></figure>'


def load(name):
    text = (SRC / "pages" / f"{name}.html").read_text(encoding="utf-8")
    title, lead, body = text.split("\n", 2)
    assert title.startswith("title:") and lead.startswith("lead:"), name
    body = re.sub(r"\{\{fig:([a-z0-9-]+)\|(.+?)\}\}", figure, body, flags=re.S)
    body = re.sub(r"\[\[(.+?)\]\]", matrix, body, flags=re.S)
    body = re.sub(r"\(\((.+?)\)\)", vector, body, flags=re.S)
    if name in WORKBOOKS:
        body += workbook_box(WORKBOOKS[name])
    body = body.replace("{{workbooks}}", workbook_list())
    return title[6:].strip(), lead[5:].strip(), body


def module_title(file):
    n = int(file.split("-")[2])
    return next(section for section, _ in NAV if section.startswith(f"{n}. "))


def book(file):
    """the textbook of the module of a workbook"""
    return file.replace("QNative-course-", "QNative-book-")


def workbook_box(w):
    tasks = f"{w['tasks']} task" + ("s" if w["tasks"] != 1 else "")
    title = html.escape(module_title(w["file"]))
    return (f'\n<div class="run"><h3>Practice in Excel</h3>\n'
            f'<p>This lesson is the chapter <b>{html.escape(w["sheet"])}</b> of the textbook '
            f'<a href="downloads/{book(w["file"])}" download>{title} (Excel)</a>: the same text, with circuits that '
            f'run as you change their gates and the exercises at the end. The workbook '
            f'<a href="downloads/{w["file"]}" download>{title}: exercises (Excel)</a> has the {tasks} alone. '
            f'Each answer is checked as you type it, and circuits run with the <a href="{ADDIN}">QNative add-in</a> '
            f'for Excel.</p>\n</div>\n')


def workbook_list():
    files = sorted({w["file"] for w in WORKBOOKS.values()}, key=lambda f: int(f.split("-")[2]))
    items = "".join(f'  <li>{html.escape(module_title(f))}: <a href="downloads/{book(f)}" download>textbook</a> · '
                    f'<a href="downloads/{f}" download>exercises</a></li>\n' for f in files)
    return f'<ul class="downloads">\n{items}</ul>'


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "assets", OUT / "assets")
    shutil.copytree(SRC / "downloads", OUT / "downloads")

    template = (SRC / "template.html").read_text(encoding="utf-8")
    order = [p for _, pages in NAV for p in pages]
    pages = {p: load(p) for p in order + EXTRA}
    for i, name in enumerate(order + EXTRA):
        title, lead, body = pages[name]
        nav = []
        for section, names in NAV:
            nav.append(f'<p class="side__title">{html.escape(section)}</p><ul>')
            for n in names:
                cur = ' class="current" aria-current="page"' if n == name else ""
                nav.append(f'<li><a{cur} href="{n}.html">{pages[n][0]}</a></li>')
            nav.append("</ul>")
        pager = []
        if 0 < i < len(order):
            pager.append(f'<a class="pager__prev" href="{order[i-1]}.html">&larr; {pages[order[i-1]][0]}</a>')
        if i + 1 < len(order):
            pager.append(f'<a class="pager__next" href="{order[i+1]}.html">{pages[order[i+1]][0]} &rarr;</a>')
        description = re.sub(r"<[^>]+>", "", lead)
        jsonld = ""
        if name == "index":      # the course as a record a search engine reads
            course = {"@context": "https://schema.org", "@type": "Course", "name": re.sub(r"<[^>]+>", "", title),
                      "description": html.unescape(description), "url": SITE_URL + "/", "inLanguage": "en",
                      "isAccessibleForFree": True,
                      "provider": {"@type": "Organization", "name": "Quantag IT Solutions GmbH",
                                   "url": "https://qnative.site/"}}
            jsonld = ('\n  <script type="application/ld+json">'
                      + json.dumps(course, ensure_ascii=False).replace("</", "<\\/") + "</script>")
        page = (template.replace("{{title}}", title).replace("{{lead}}", lead)
                .replace("{{description}}", html.escape(description, quote=True))
                .replace("{{url}}", SITE_URL + "/" + ("" if name == "index" else f"{name}.html"))
                .replace("{{jsonld}}", jsonld)
                .replace("{{nav}}", "\n".join(nav)).replace("{{pager}}", "\n".join(pager))
                .replace("{{name}}", name).replace("{{body}}", body))
        if name.endswith("-de"):
            page = page.replace('<html lang="en">', '<html lang="de">', 1)
        (OUT / f"{name}.html").write_text(page, encoding="utf-8")
    # for search engines: the lessons at the portal's public address
    urls = ["" if p == "index" else f"{p}.html" for p in order]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{SITE_URL}/{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    print(f"{len(order) + len(EXTRA)} pages in {OUT}")


if __name__ == "__main__":
    build()
