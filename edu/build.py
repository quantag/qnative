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

Translations: edu/src/uk/ and edu/src/de/ hold the same pages in Ukrainian and German (pages, template.html, and
figures for pictures with text). They are built into edu/site/uk/ and edu/site/de/ with the menu titles of NAV_TR;
every page needs its translated file.
"""
import html
import json
import re
import shutil
from pathlib import Path

from langmenu import langmenu
from bidi import ltr_formulas  # noqa: E402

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
# the same sections in Ukrainian and German
NAV_TR = {"uk": ["Курс", "1. Лінійна алгебра", "2. Квантова фізика", "3. Квантовий комп’ютер", "4. Схеми та гейти",
          "5. Приклади схем", "6. Алгоритми", "7. Квантова хімія", "8. Обчислення на основі вимірювань і топологічні"],
          "de": ["Kurs", "1. Lineare Algebra", "2. Quantenphysik", "3. Der Quantencomputer", "4. Schaltkreise und Gatter",
                 "5. Beispielschaltkreise", "6. Algorithmen", "7. Quantenchemie", "8. Messbasiert und topologisch"],
          "fr": ["Cours", "1. Algèbre linéaire", "2. Physique quantique", "3. L’ordinateur quantique", "4. Circuits et portes",
                 "5. Exemples de circuits", "6. Algorithmes", "7. Chimie quantique", "8. Calcul par mesures et topologique"],
          "es": ["Curso", "1. Álgebra lineal", "2. Física cuántica", "3. El ordenador cuántico", "4. Circuitos y puertas",
                 "5. Circuitos de ejemplo", "6. Algoritmos", "7. Química cuántica", "8. Computación basada en medidas y topológica"],
          "ar": ["المقرر", "1. الجبر الخطي", "2. الفيزياء الكمومية", "3. الحاسوب الكمومي", "4. الدارات والبوابات",
                 "5. أمثلة على الدارات", "6. الخوارزميات", "7. الكيمياء الكمومية", "8. الحوسبة القائمة على القياس والطوبولوجية"]}
TRANSLATIONS = tuple(t for t in ("uk", "de", "fr", "es", "ar") if (SRC / t / "pages").is_dir())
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


LANG = "en"   # set by build_lang


def figure(m):
    own = SRC / LANG / "figures" / f"{m.group(1)}.svg"
    svg = (own if LANG != "en" and own.exists() else SRC / "figures" / f"{m.group(1)}.svg").read_text(encoding="utf-8")
    return f'<figure class="fig">{svg}<figcaption>{m.group(2).strip()}</figcaption></figure>'


def load(name):
    text = ((SRC / LANG if LANG != "en" else SRC) / "pages" / f"{name}.html").read_text(encoding="utf-8")
    title, lead, body = text.split("\n", 2)
    assert title.startswith("title:") and lead.startswith("lead:"), name
    body = re.sub(r"\{\{fig:([a-z0-9-]+)\|(.+?)\}\}", figure, body, flags=re.S)
    body = re.sub(r"\[\[(.+?)\]\]", matrix, body, flags=re.S)
    body = re.sub(r"\(\((.+?)\)\)", vector, body, flags=re.S)
    if name in WORKBOOKS:
        body += workbook_box(WORKBOOKS[name])
    body = body.replace("{{workbooks}}", workbook_list())
    if LANG != "en":      # one folder down
        body = re.sub(r'(href|src)="(downloads/|assets/)', r'\1="../\2', body)
    lead = lead[5:].strip()
    if LANG == "ar":      # right to left: formulas in the running text stay left to right
        body, lead = ltr_formulas(body), ltr_formulas(lead)
    return title[6:].strip(), lead, body


def module_title(file):
    n = int(file.split("-")[2])
    if LANG != "en":
        return NAV_TR[LANG][n]
    return next(section for section, _ in NAV if section.startswith(f"{n}. "))


def book(file):
    """the textbook of the module of a workbook"""
    return file.replace("QNative-course-", "QNative-book-")


# the Excel box in each translation: heading, then the paragraph with {sheet}, {book}, {title}, {file}, {tasks}, {addin}
WORKBOOK_TR = {
    "uk": ("Практика в Excel",
           'Цей урок є розділом <b>{sheet}</b> підручника <a href="../downloads/{book}" download>{title} (Excel, англійською)</a>: '
           'той самий текст зі схемами, які запускаються, щойно ви змінюєте їхні гейти, і вправами наприкінці. Робоча книга '
           '<a href="../downloads/{file}" download>{title}: вправи (Excel)</a> містить лише завдання ({tasks}). Кожна відповідь '
           'перевіряється під час введення, а схеми запускає <a href="{addin}">надбудова QNative</a> для Excel.'),
    "de": ("Üben in Excel",
           'Diese Lektion ist das Kapitel <b>{sheet}</b> des Lehrbuchs <a href="../downloads/{book}" download>{title} (Excel, auf Englisch)</a>: '
           'derselbe Text mit Schaltkreisen, die laufen, sobald Sie ihre Gatter ändern, und den Übungen am Ende. Die Arbeitsmappe '
           '<a href="../downloads/{file}" download>{title}: Übungen (Excel)</a> enthält nur die Aufgaben ({tasks}). Jede Antwort wird '
           'bei der Eingabe geprüft, und Schaltkreise laufen mit dem <a href="{addin}">QNative-Add-in</a> für Excel.'),
    "fr": ("S’exercer dans Excel",
           'Cette leçon est le chapitre <b>{sheet}</b> du manuel <a href="../downloads/{book}" download>{title} (Excel, en anglais)</a> : '
           'le même texte, avec des circuits qui s’exécutent dès que vous changez leurs portes, et les exercices à la fin. Le classeur '
           '<a href="../downloads/{file}" download>{title} : exercices (Excel)</a> ne contient que les tâches ({tasks}). Chaque réponse '
           'est vérifiée pendant la saisie, et les circuits s’exécutent avec le <a href="{addin}">complément QNative</a> pour Excel.'),
    "es": ("Practicar en Excel",
           'Esta lección es el capítulo <b>{sheet}</b> del libro de texto <a href="../downloads/{book}" download>{title} (Excel, en inglés)</a>: '
           'el mismo texto, con circuitos que se ejecutan en cuanto cambia sus puertas, y los ejercicios al final. El libro '
           '<a href="../downloads/{file}" download>{title}: ejercicios (Excel)</a> contiene solo las tareas ({tasks}). Cada respuesta '
           'se comprueba al escribirla, y los circuitos se ejecutan con el <a href="{addin}">complemento QNative</a> para Excel.'),
    "ar": ("تدرّب في Excel",
           'هذا الدرس هو الفصل <b>{sheet}</b> من الكتاب المدرسي <a href="../downloads/{book}" download>{title} (Excel، بالإنجليزية)</a>: '
           'النص نفسه، مع دارات تعمل بمجرد تغيير بواباتها، والتمارين في النهاية. ويحتوي المصنف '
           '<a href="../downloads/{file}" download>{title}: تمارين (Excel)</a> على المهام وحدها ({tasks}). تُتحقق كل إجابة '
           'أثناء كتابتها، وتعمل الدارات مع <a href="{addin}">وظيفة QNative الإضافية</a> لبرنامج Excel.'),
}
WORKBOOK_WORDS = {"uk": ("підручник", "вправи"), "de": ("Lehrbuch", "Übungen"), "fr": ("manuel", "exercices"),
                  "es": ("libro de texto", "ejercicios"), "ar": ("الكتاب المدرسي", "التمارين")}


def workbook_box(w):
    if LANG != "en":
        head, text = WORKBOOK_TR[LANG]
        para = text.format(sheet=html.escape(w["sheet"]), book=book(w["file"]), title=html.escape(module_title(w["file"])),
                           file=w["file"], tasks=w["tasks"], addin=ADDIN)
        return f'\n<div class="run"><h3>{head}</h3>\n<p>{para}</p>\n</div>\n'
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
    if LANG != "en":
        words = WORKBOOK_WORDS[LANG]
        items = "".join(f'  <li>{html.escape(module_title(f))}: <a href="../downloads/{book(f)}" download>{words[0]}</a> · '
                        f'<a href="../downloads/{f}" download>{words[1]}</a></li>\n' for f in files)
        return f'<ul class="downloads">\n{items}</ul>'
    items = "".join(f'  <li>{html.escape(module_title(f))}: <a href="downloads/{book(f)}" download>textbook</a> · '
                    f'<a href="downloads/{f}" download>exercises</a></li>\n' for f in files)
    return f'<ul class="downloads">\n{items}</ul>'


LIVE_LANGS = ("en", "uk", "de", "fr", "es", "ar")


def langswitch(path):
    """the language menu in the header: the current flag, opening a list of the languages the site has"""
    rel = "" if LANG == "en" else "../"
    page = path or "index.html"
    hrefs = {code: page if code == LANG else rel + ("" if code == "en" else f"{code}/") + page for code in LIVE_LANGS}
    return langmenu(LANG, hrefs, LIVE_LANGS)


def alternates(name):
    """hreflang links and the language switch of a page that has both languages"""
    path = "" if name == "index" else f"{name}.html"
    links = (f'\n  <link rel="alternate" hreflang="en" href="{SITE_URL}/{path}">'
             + "".join(f'\n  <link rel="alternate" hreflang="{t}" href="{SITE_URL}/{t}/{path}">' for t in LIVE_LANGS if t != "en")
             + f'\n  <link rel="alternate" hreflang="x-default" href="{SITE_URL}/{path}">')
    return links, langswitch(path)


def build():
    global LANG
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "assets", OUT / "assets")
    shutil.copytree(SRC / "downloads", OUT / "downloads")
    order = [p for _, pages in NAV for p in pages]
    for LANG in ("en",) + TRANSLATIONS:
        if LANG != "en" and not (SRC / LANG / "pages").exists():
            continue
        build_lang(order, EXTRA if LANG == "en" else [e for e in EXTRA if not e.endswith("-de")])
    # for search engines: the lessons at the portal's public address, in both languages
    urls = ["" if p == "index" else f"{p}.html" for p in order]
    urls += [f"{t}/" + u for t in LIVE_LANGS if t != "en" for u in urls]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{SITE_URL}/{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")


def build_lang(order, extra):
    out = OUT / LANG if LANG != "en" else OUT
    out.mkdir(exist_ok=True)
    base = SITE_URL + (f"/{LANG}" if LANG != "en" else "")
    template = ((SRC / LANG if LANG != "en" else SRC) / "template.html").read_text(encoding="utf-8")
    pages = {p: load(p) for p in order + extra}
    for i, name in enumerate(order + extra):
        title, lead, body = pages[name]
        nav = []
        for k, (section, names) in enumerate(NAV):
            section = NAV_TR[LANG][k] if LANG != "en" else section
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
                      "description": html.unescape(description), "url": base + "/", "inLanguage": LANG,
                      "isAccessibleForFree": True,
                      "provider": {"@type": "Organization", "name": "Quantag IT Solutions GmbH",
                                   "url": "https://qnative.site/"}}
            jsonld = ('\n  <script type="application/ld+json">'
                      + json.dumps(course, ensure_ascii=False).replace("</", "<\\/") + "</script>")
        page = (template.replace("{{title}}", title).replace("{{lead}}", lead)
                .replace("{{description}}", html.escape(description, quote=True))
                .replace("{{url}}", base + "/" + ("" if name == "index" else f"{name}.html"))
                .replace("{{alternates}}", alternates(name)[0] if name in order or name == "privacy" else "")
                .replace("{{langswitch}}", alternates(name)[1] if name in order or name in ("privacy", "dojo") else "")
                .replace("{{jsonld}}", jsonld)
                .replace("{{nav}}", "\n".join(nav)).replace("{{pager}}", "\n".join(pager))
                .replace("{{name}}", name).replace("{{body}}", body))
        if name.endswith("-de"):
            page = page.replace('<html lang="en">', '<html lang="de">', 1)
        (out / f"{name}.html").write_text(page, encoding="utf-8")
    print(f"{len(order) + len(extra)} pages in {out}")


if __name__ == "__main__":
    build()
