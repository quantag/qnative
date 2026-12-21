#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Builds QNative Learn (learn.qnative.site) from learn/src into learn/site. Standard library only.

    python3 learn/build.py            # writes learn/site
    cd learn/site && python3 -m http.server 8000

The book follows the QNative Excel textbooks (QNative-book-1..8), goes further on both ends (from the history of
quantum mechanics to quantum field theory) and adds questions with a score, games and runs on IBM Quantum.

A page is learn/src/pages/<name>.html: a first line `title: ...`, a second line `lead: ...`, then HTML.
In the HTML, [[1 0; 0 1]] is a matrix, (( a; b )) a column vector, {{fig:name|caption}} the picture
learn/src/figures/name.svg, and a <div class="quiz"> block a question (see README.md).
A chapter listed in MODULES whose file does not exist yet is shown in the menu as coming, without a link.
"""
import base64
import html
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "src", HERE / "site"
SITE_URL = "https://learn.qnative.site"
BOOKS = "https://edu.qnative.site/downloads"      # the Excel textbooks, QNative-book-<n>-<slug>.xlsx

# (number, title, Excel textbook or None, [(page, chapter title)]) in reading order
MODULES = [
    (0, "History of quantum mechanics", None, [
        ("h-1900", "Physics in 1900"),
        ("h-planck", "Planck and the quantum of action"),
        ("h-einstein", "Einstein and the light quantum"),
        ("h-bohr", "Bohr's atom"),
        ("h-de-broglie", "Matter waves"),
        ("h-1925", "Matrices and waves: 1925 and 1926"),
        ("h-copenhagen", "Uncertainty, Born's rule and Solvay 1927"),
        ("h-dirac", "Dirac: relativity, spin and antimatter"),
        ("h-epr-bell", "EPR, Bell and the experiments"),
        ("h-computing", "From Feynman to quantum computers"),
    ]),
    (1, "Linear algebra", "QNative-book-1-linear-algebra.xlsx", [
        ("complex-numbers", "Complex numbers"), ("vectors", "Vectors and kets"), ("inner-product", "Inner products and bases"),
        ("matrices", "Matrices and operators"), ("eigenvalues", "Eigenvalues"), ("unitary-hermitian", "Unitary and Hermitian matrices"),
        ("tensor-product", "Tensor products"),
    ]),
    (2, "Quantum physics", "QNative-book-2-quantum-physics.xlsx", [
        ("experiments", "The experiments"), ("postulates", "The postulates"), ("superposition", "Superposition"),
        ("measurement", "Measurement"), ("uncertainty", "Uncertainty"), ("evolution", "Time evolution"),
        ("spin", "Spin"), ("no-cloning", "No-cloning"),
    ]),
    (3, "The quantum computer", "QNative-book-3-quantum-computer.xlsx", [
        ("qubit", "The qubit"), ("bloch-sphere", "The Bloch sphere"), ("quantum-computer", "Types of quantum computers"),
        ("hardware", "Hardware today"), ("noise", "Noise"),
    ]),
    (4, "Circuits and gates", "QNative-book-4-circuits.xlsx", [
        ("gates", "Single-qubit gates"), ("entanglement", "Entanglement"), ("multi-qubit-gates", "Multi-qubit gates"),
        ("universality", "Universal gate sets"), ("compiling", "Compiling for a device"),
    ]),
    (5, "Example circuits", "QNative-book-5-example-circuits.xlsx", [
        ("bell", "Bell states"), ("ghz", "GHZ states"), ("teleportation", "Teleportation"),
        ("superdense-coding", "Superdense coding"), ("random-numbers", "Random numbers"), ("chsh", "The CHSH test"),
    ]),
    (6, "Algorithms", "QNative-book-6-algorithms.xlsx", [
        ("deutsch-jozsa", "Deutsch-Jozsa"), ("bernstein-vazirani", "Bernstein-Vazirani"), ("grover", "Grover search"),
        ("fourier", "The quantum Fourier transform"), ("phase-estimation", "Phase estimation"), ("shor", "Shor's algorithm"),
        ("vqe", "VQE"), ("qaoa", "QAOA"),
    ]),
    (7, "Quantum chemistry", "QNative-book-7-chemistry.xlsx", [
        ("molecular-hamiltonian", "The molecular Hamiltonian"), ("hartree-fock", "Hartree-Fock"),
        ("fermion-mappings", "Fermions on qubits"), ("uccsd", "UCCSD"), ("active-space", "Active spaces"),
        ("molecules", "Molecules step by step"),
    ]),
    (8, "Measurement-based and topological", "QNative-book-8-mbqc-topological.xlsx", [
        ("stabilizers", "Stabilizers"), ("mbqc", "Measurement-based computing"), ("surface-code", "The surface code"),
        ("topological-qubits", "Topological qubits"),
    ]),
    (9, "Quantum information", None, [
        ("density-matrix", "Density matrices"), ("channels", "Quantum channels"), ("entropy", "Entropy and information"),
        ("error-correction", "Error-correcting codes"), ("fault-tolerance", "Fault tolerance"),
    ]),
    (10, "From many particles to quantum fields", None, [
        ("oscillator", "The harmonic oscillator"), ("second-quantization", "Second quantization"),
        ("fock-space", "Fock space"), ("lattice-models", "Lattice models: Ising, Heisenberg, Hubbard"),
        ("free-field", "The free scalar field"), ("lattice-gauge", "Gauge fields on a lattice"),
        ("schwinger", "The Schwinger model on qubits"), ("qft-outlook", "Where quantum field theory goes next"),
    ]),
]
GAMES = [("games", "All games"), ("game-teleport", "Teleport"), ("game-die", "Quantum die"), ("game-chsh", "Beat the classical limit")]
TOOLS = [("progress", "My progress"), ("ibm", "Run on IBM Quantum")]
BASIQ = [("basiq-language", "What BASIQ is"), ("bq-first", "1. Your first program"), ("bq-variables", "2. Variables and questions"),
         ("bq-decisions", "3. Decisions with IF"), ("bq-loops", "4. Loops and chance"), ("bq-qubit", "5. The qubit"),
         ("bq-superposition", "6. Superposition and RUN"), ("bq-angles", "7. Angles and phases"),
         ("bq-entanglement", "8. Entanglement"), ("bq-algorithms", "9. A game and a search"),
         ("bq-teleport", "10. Teleportation"), ("bq-ibm", "11. On a real quantum computer"),
         ("bq-reference", "BASIQ reference")]
EXTRA = ["privacy"]                                  # outside menu and pager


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


def baq(m):
    """<pre class="baq">program</pre>: the program in the BASIQ editor, live in the page (basiq/?embed#p=...)"""
    code = html.unescape(m.group(1)).strip("\n") + "\n"
    key = base64.urlsafe_b64encode(code.encode("utf-8")).decode().rstrip("=")
    height = 150 + 24 * min(code.count("\n"), 24)
    return (f'<div class="baq-live"><iframe src="basiq/?embed#p={key}" title="BASIQ program" loading="lazy" '
            f'style="height:{height}px"></iframe></div>')


def exists(name):
    return (SRC / "pages" / f"{name}.html").exists()


def load(name):
    text = (SRC / "pages" / f"{name}.html").read_text(encoding="utf-8")
    title, lead, body = text.split("\n", 2)
    assert title.startswith("title:") and lead.startswith("lead:"), name
    body = re.sub(r"\{\{fig:([a-z0-9-]+)\|(.+?)\}\}", figure, body, flags=re.S)
    body = re.sub(r"\[\[(.+?)\]\]", matrix, body, flags=re.S)
    body = re.sub(r"\(\((.+?)\)\)", vector, body, flags=re.S)
    body = re.sub(r'<pre class="baq">(.*?)</pre>', baq, body, flags=re.S)
    ids = re.findall(r'<div class="quiz" data-id="([a-z0-9-]+)"', body)
    assert len(ids) == len(set(ids)), f"{name}: two questions with the same data-id"
    assert body.count('class="quiz"') == len(ids), f"{name}: a question without data-id"
    return title[6:].strip(), lead[5:].strip(), body, ids


def links(name, body, known, planned):
    """a link to a chapter not written yet becomes plain text; a link to a page that is not in the book fails the build"""
    def fix(m):
        target = m.group(2)
        if target in known:
            return m.group(0)
        assert target in planned, f"{name}: link to {target}.html, which is not in the book"
        return m.group(3)
    return re.sub(r'<a ([^>]*?)href="([a-z0-9-]+)\.html(?:#[^"]*)?"[^>]*>(.*?)</a>',
                  lambda m: fix(m) if 'href="' + m.group(2) in m.group(0) else m.group(0), body, flags=re.S)


def contents(pages, quizzes):
    """the table of contents on the home page"""
    out = ['<div class="modules">']
    for n, mtitle, book, chapters in MODULES:
        total = sum(len(quizzes.get(p, [])) for p, _ in chapters)
        out.append(f'<section class="module" data-module="{n}" data-total="{total}">'
                   f'<h3><span class="module__n">{n}</span> {html.escape(mtitle)}</h3><ol>')
        for p, ctitle in chapters:
            out.append(f'<li><a href="{p}.html">{html.escape(ctitle)}</a></li>' if p in pages
                       else f'<li class="soon">{html.escape(ctitle)}</li>')
        out.append("</ol>")
        if book:
            out.append(f'<p class="module__book"><a href="{BOOKS}/{book}" download>Excel textbook</a></p>')
        out.append('<p class="module__score" data-score></p></section>')
    out.append("</div>")
    return "\n".join(out)


EDU_PAGES = HERE.parent / "edu" / "src" / "pages"   # the lessons of edu.qnative.site
EDU_URL = "https://edu.qnative.site"


def same_as_edu(name):
    """A chapter still copied word for word from the edu lesson of the same name. Search engines index one of two
    equal pages, so the copy names the lesson as the original until the chapter is rewritten for the book."""
    lesson = EDU_PAGES / f"{name}.html"
    return name != "index" and lesson.exists() and lesson.read_text(encoding="utf-8") == (SRC / "pages" / f"{name}.html").read_text(encoding="utf-8")


def build():
    edu = HERE.parent / "edu" / "src" / "downloads"     # the textbooks are published by edu.qnative.site
    if edu.exists():
        for _, _, book, _ in MODULES:
            assert not book or (edu / book).exists(), f"{book} is not in edu/src/downloads"
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "assets", OUT / "assets")
    shutil.copytree(SRC / "basiq", OUT / "basiq")     # the BASIQ editor, built in quantag/basiq (web/build.py learn)
    editor = OUT / "basiq" / "index.html"             # one address for search engines: chapters embed it as basiq/?embed
    text = editor.read_text(encoding="utf-8")
    if 'rel="canonical"' not in text:
        text = text.replace("</title>\n", f'</title>\n<link rel="canonical" href="{SITE_URL}/basiq/">\n', 1)
        assert 'rel="canonical"' in text, "basiq/index.html: no <title> line to put the canonical link after"
        editor.write_text(text, encoding="utf-8")

    sections = [("Start", [("index", "Welcome")] + TOOLS), ("Games", GAMES), ("BASIQ: program in quantum BASIC", BASIQ)]
    sections += [(f"{n}. {t}", ch) for n, t, _, ch in MODULES]
    module_of = {p: (n, book) for n, _, book, ch in MODULES for p, _ in ch}
    order = [p for _, items in sections for p, _ in items if exists(p)]
    loaded = {p: load(p) for p in order + EXTRA}
    quizzes = {p: loaded[p][3] for p in loaded}
    template = (SRC / "template.html").read_text(encoding="utf-8")
    for i, name in enumerate(order + EXTRA):
        title, lead, body, ids = loaded[name]
        body = body.replace("{{contents}}", contents(loaded, quizzes))
        body = links(name, body, set(loaded), {p for _, items in sections for p, _ in items})
        if name in module_of and module_of[name][1]:
            n, book = module_of[name]
            body += (f'\n<div class="run"><h3>Also in Excel</h3><p>This chapter is in the textbook '
                     f'<a href="{BOOKS}/{book}" download>Module {n} (Excel)</a>, with circuits that run as you change '
                     f'their gates and the exercises checked as you type.</p></div>\n')
        if ids:
            body += f'\n<div class="score" data-page="{name}" data-total="{len(ids)}"></div>\n'
        nav = []
        for section, items in sections:
            nav.append(f'<p class="side__title">{html.escape(section)}</p><ul>')
            for p, t in items:
                if p not in loaded:
                    nav.append(f'<li class="soon" title="Coming soon">{html.escape(t)}</li>')
                    continue
                cur = ' class="current" aria-current="page"' if p == name else ""
                nav.append(f'<li><a{cur} href="{p}.html" data-page="{p}">{html.escape(t)}</a></li>')
            nav.append("</ul>")
        pager = []
        if 0 < i < len(order):
            pager.append(f'<a class="pager__prev" href="{order[i-1]}.html">&larr; {loaded[order[i-1]][0]}</a>')
        if i + 1 < len(order):
            pager.append(f'<a class="pager__next" href="{order[i+1]}.html">{loaded[order[i+1]][0]} &rarr;</a>')
        description = re.sub(r"<[^>]+>", "", lead)
        jsonld = ""
        if name == "index":
            course = {"@context": "https://schema.org", "@type": "Course", "name": "QNative Learn",
                      "description": html.unescape(description), "url": SITE_URL + "/", "inLanguage": "en",
                      "isAccessibleForFree": True,
                      "provider": {"@type": "Organization", "name": "Quantag IT Solutions GmbH",
                                   "url": "https://qnative.site/"}}
            jsonld = ('\n  <script type="application/ld+json">'
                      + json.dumps(course, ensure_ascii=False).replace("</", "<\\/") + "</script>")
        page = (template.replace("{{title}}", title).replace("{{lead}}", lead)
                .replace("{{description}}", html.escape(description, quote=True))
                .replace("{{url}}", f"{EDU_URL}/{name}.html" if same_as_edu(name)
                         else SITE_URL + "/" + ("" if name == "index" else f"{name}.html"))
                .replace("{{jsonld}}", jsonld)
                .replace("{{nav}}", "\n".join(nav)).replace("{{pager}}", "\n".join(pager))
                .replace("{{name}}", name).replace("{{body}}", body))
        (OUT / f"{name}.html").write_text(page, encoding="utf-8")
    # every question of the book, for the progress page: {page: [ids]}
    (OUT / "assets" / "quizzes.js").write_text(
        "window.LEARN_QUIZZES = " + json.dumps({p: q for p, q in quizzes.items() if q}) + ";\n"
        + "window.LEARN_MODULES = " + json.dumps([[n, t, [p for p, _ in ch]] for n, t, _, ch in MODULES]) + ";\n",
        encoding="utf-8")
    urls = ["" if p == "index" else f"{p}.html" for p in order if not same_as_edu(p)] + ["basiq/"]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{SITE_URL}/{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (OUT / "CNAME").write_text("learn.qnative.site\n", encoding="utf-8")
    print(f"{len(order)} pages, {sum(len(q) for q in quizzes.values())} questions in {OUT}")


if __name__ == "__main__":
    build()
