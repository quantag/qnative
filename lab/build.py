#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Builds QNative Lab (lab.qnative.site) from lab/src into lab/site. Standard library only.

    python3 lab/build.py
    cd lab/site && python3 -m http.server 8000

Lab is the interactive page for experiments: the algorithm catalog, the 3D and VR views and the games. It shares its
engine with QNative Learn: the simulator (learn.js), the games (games.js), the 3D view (q3d) and libqarm in wasm are
taken from learn/src/assets at build time, so there is one copy of each in the repository.

A page is lab/src/pages/<name>.html: a first line `title: ...`, a second line `lead: ...`, then HTML.
{{catalog}} in a page is replaced by the algorithm cards, {{presets}} by the circuits of the catalog for a 3D view
(links ?c=<id> to the same page).
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "src", HERE / "site"
LEARN = HERE.parent / "learn" / "src" / "assets"
SITE_URL = "https://lab.qnative.site"
LEARN_URL = "https://learn.qnative.site"
sys.path.insert(0, str(HERE.parent / "edu"))
from langmenu import langmenu  # noqa: E402  (the language menu shared with edu and learn)

# Translations: lab/src/<lang>/pages (every page), lab/src/<lang>/template.html and lab/src/<lang>/catalog.json
# (families, levels, and the name and note of every algorithm). They are built into lab/site/<lang>/.
TRANSLATIONS = tuple(t for t in ("uk", "de", "fr", "es", "ar") if (SRC / t / "pages").is_dir())
LIVE_LANGS = ("en",) + TRANSLATIONS
LANG = "en"

# top menu: (page, label); a page belongs to the section of the first entry its name starts with
SECTIONS = [("algorithms", "Algorithms"), ("3d", "3D & VR"), ("play", "Games")]
PAGES = ["index", "algorithms", "3d", "mbqc", "geometry", "play", "game-teleport", "game-die", "game-chsh", "ibm", "privacy"]
SECTION_OF = {"mbqc": "3d", "geometry": "3d", "game-teleport": "play", "game-die": "play", "game-chsh": "play"}

# the words the build writes itself: (en, uk, de, fr, es, ar)
WORDS = {
    "Algorithms": ("Algorithms", "Алгоритми", "Algorithmen", "Algorithmes", "Algoritmos", "الخوارزميات"),
    "3D & VR": ("3D & VR", "3D і VR", "3D & VR", "3D et VR", "3D y RV", "ثلاثي الأبعاد والواقع الافتراضي"),
    "Games": ("Games", "Ігри", "Spiele", "Jeux", "Juegos", "الألعاب"),
    "Structural code": ("Structural code: S R U I M C V T P", "Структурний код: S R U I M C V T P",
                        "Strukturcode: S R U I M C V T P", "Code structurel : S R U I M C V T P",
                        "Código estructural: S R U I M C V T P", "الرمز البنيوي: S R U I M C V T P"),
    "Run it here": ("Run it here", "Запустіть тут", "Hier ausführen", "Exécuter ici", "Ejecutar aquí", "شغّلها هنا"),
    "In 3D": ("In 3D", "У 3D", "In 3D", "En 3D", "En 3D", "ثلاثي الأبعاد"),
    "on the chip": ("on the chip", "на чипі", "auf dem Chip", "sur la puce", "en el chip", "على الشريحة"),
    "as MBQC": ("as MBQC", "як MBQC", "als MBQC", "en MBQC", "como MBQC", "بصيغة MBQC"),
    "the state": ("the state", "стан", "der Zustand", "l’état", "el estado", "الحالة"),
    "Play the game": ("Play the game", "Грати", "Zum Spiel", "Jouer", "Jugar", "العب اللعبة"),
    "Read in Learn": ("Read in Learn", "Читати в Learn", "In Learn lesen", "Lire dans Learn", "Leer en Learn", "اقرأ في Learn"),
}


def w(key):
    return WORDS[key][LIVE_ORDER.index(LANG)]


LIVE_ORDER = ("en", "uk", "de", "fr", "es", "ar")


def src_dir(lang):
    return SRC if lang == "en" else SRC / lang


def load(name):
    text = (src_dir(LANG) / "pages" / f"{name}.html").read_text(encoding="utf-8")
    title, lead, body = text.split("\n", 2)
    assert title.startswith("title:") and lead.startswith("lead:"), name
    return title[6:].strip(), lead[5:].strip(), body


def catalog_cards(cat):
    out = []
    for fam, ftitle in cat["families"].items():
        algos = [a for a in cat["algorithms"] if a["family"] == fam]
        if not algos:
            continue
        out.append(f'<h2 id="family-{fam}">{html.escape(ftitle)}</h2>\n<div class="algos">')
        for a in algos:
            e = {k: html.escape(str(v)) for k, v in a.items()}
            level = html.escape(cat["levels"][a["level"]])
            parts = [f'<article class="algo" id="{e["id"]}" data-level="{e["level"]}" data-family="{e["family"]}">',
                     f'<h3>{e["name"]}</h3>',
                     f'<p class="algo__level algo__level--{e["level"]}">{level}'
                     + (f': <code>{e["qisa"]}</code>' if a["qisa"] else "") + "</p>"]
            if a["code"]:
                parts.append(f'<p class="algo__code" title="{w("Structural code")}">{e["code"]}</p>')
            parts.append(f'<p class="algo__note">{e["note"]}</p>')
            if a["circuit"]:
                parts.append(f'<div class="qsim" data-circuit="{e["circuit"]}" data-title="{w("Run it here")}"></div>')
            links = []
            if a["circuit"]:
                sep = "، " if LANG == "ar" else ", "
                links.append(f'{w("In 3D")}: <a href="3d.html?c={e["id"]}">{w("on the chip")}</a>{sep}'
                             f'<a href="mbqc.html?c={e["id"]}">{w("as MBQC")}</a>{sep}'
                             f'<a href="geometry.html?c={e["id"]}">{w("the state")}</a>')
            if a["game"]:
                links.append(f'<a href="{e["game"]}.html">{w("Play the game")}</a>')
            if a["learn"]:
                links.append(f'<a href="{learn_url()}/{e["learn"]}.html">{w("Read in Learn")}</a>')
            if links:
                parts.append('<p class="algo__links">' + " · ".join(links) + "</p>")
            parts.append("</article>")
            out.append("\n".join(parts))
        out.append("</div>")
    return "\n".join(out)


def presets(cat):
    items = [f'<a href="?c={html.escape(a["id"])}" data-c="{html.escape(a["id"])}">{html.escape(a["name"])}</a>'
             for a in cat["algorithms"] if a["circuit"]]
    return '<p class="presets">' + "".join(items) + "</p>"


def learn_url():
    return LEARN_URL if LANG == "en" else f"{LEARN_URL}/{LANG}"


def translate_catalog(cat, lang):
    """the catalog with the families, levels and every algorithm's name and note in lang"""
    if lang == "en":
        return cat
    tr = json.loads((SRC / lang / "catalog.json").read_text(encoding="utf-8"))
    assert set(tr["families"]) == set(cat["families"]) and set(tr["levels"]) == set(cat["levels"]), lang
    missing = [a["id"] for a in cat["algorithms"] if a["id"] not in tr["algorithms"]]
    assert not missing, f"lab/src/{lang}/catalog.json has no translation of {missing}"
    algos = [dict(a, **{k: tr["algorithms"][a["id"]][k] for k in ("name", "note")}) for a in cat["algorithms"]]
    return {"families": tr["families"], "levels": tr["levels"], "algorithms": algos}


def langswitch(name):
    """the language menu: the same page in every language the site has"""
    page = "" if name == "index" else f"{name}.html"
    rel = "" if LANG == "en" else "../"
    hrefs = {code: (page or "./") if code == LANG else rel + ("" if code == "en" else f"{code}/") + page for code in LIVE_LANGS}
    hrefs = {c: (h or "./") for c, h in hrefs.items()}
    return langmenu(LANG, hrefs, LIVE_LANGS)


def alternates(name):
    path = "" if name == "index" else f"{name}.html"
    return (f'\n  <link rel="alternate" hreflang="en" href="{SITE_URL}/{path}">'
            + "".join(f'\n  <link rel="alternate" hreflang="{t}" href="{SITE_URL}/{t}/{path}">' for t in TRANSLATIONS)
            + f'\n  <link rel="alternate" hreflang="x-default" href="{SITE_URL}/{path}">')


def build_lang(lang, cat0):
    global LANG
    LANG = lang
    cat = translate_catalog(cat0, lang)
    out = OUT if lang == "en" else OUT / lang
    out.mkdir(parents=True, exist_ok=True)
    js = "catalog.js" if lang == "en" else f"catalog-{lang}.js"
    (OUT / "assets" / js).write_text(
        "window.LAB_CATALOG = " + json.dumps({a["id"]: {"name": a["name"], "circuit": a["circuit"]}
                                              for a in cat["algorithms"]}, ensure_ascii=False) + ";\n", encoding="utf-8")
    template = (src_dir(lang) / "template.html").read_text(encoding="utf-8")
    for name in PAGES:
        title, lead, body = load(name)
        body = body.replace("{{catalog}}", catalog_cards(cat)).replace("{{presets}}", presets(cat))
        for target in re.findall(r'href="([a-z0-9-]+)\.html', body):
            assert target in PAGES, f"{lang}/{name}: link to {target}.html, which is not in Lab"
        section = SECTION_OF.get(name, name)
        nav = "\n    ".join(f'<a href="{p}.html"' + (' class="on" aria-current="page"' if p == section else "")
                             + f">{html.escape(w(t))}</a>" for p, t in SECTIONS)
        description = re.sub(r"<[^>]+>", "", lead)
        prefix = "" if lang == "en" else f"{lang}/"
        page = (template.replace("{{title}}", title).replace("{{lead}}", lead)
                .replace("{{description}}", html.escape(description, quote=True))
                .replace("{{url}}", SITE_URL + "/" + prefix + ("" if name == "index" else f"{name}.html"))
                .replace("{{alternates}}", alternates(name) if TRANSLATIONS else "")
                .replace("{{langswitch}}", langswitch(name) if TRANSLATIONS else "")
                .replace("{{nav}}", nav).replace("{{name}}", name).replace("{{body}}", body))
        (out / f"{name}.html").write_text(page, encoding="utf-8")
    print(f"{len(PAGES)} pages, {len(cat['algorithms'])} algorithms in {out}")


def build():
    cat = json.loads((SRC / "catalog.json").read_text(encoding="utf-8"))
    ids = [a["id"] for a in cat["algorithms"]]
    assert len(ids) == len(set(ids)), "two algorithms with the same id"
    for a in cat["algorithms"]:
        assert a["family"] in cat["families"] and a["level"] in cat["levels"], a["id"]
        assert not a["game"] or a["game"] in PAGES, f'{a["id"]}: game {a["game"]} is not a page'
        assert not a["learn"] or (LEARN.parent / "pages" / f'{a["learn"]}.html').exists(), \
            f'{a["id"]}: learn/src/pages/{a["learn"]}.html does not exist'
    for lang in TRANSLATIONS:
        missing = [p for p in PAGES if not (SRC / lang / "pages" / f"{p}.html").exists()]
        assert not missing, f"lab/src/{lang}/pages has no {missing}"
        assert (SRC / lang / "template.html").exists(), f"lab/src/{lang}/template.html is missing"
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(LEARN, OUT / "assets")                       # the shared engine, from Learn
    shutil.copytree(SRC / "assets", OUT / "assets", dirs_exist_ok=True)
    for lang in LIVE_LANGS:
        build_lang(lang, cat)
    urls = ["" if p == "index" else f"{p}.html" for p in PAGES if p != "privacy"]
    urls += [f"{t}/" + u for t in TRANSLATIONS for u in urls]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{SITE_URL}/{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (OUT / "CNAME").write_text("lab.qnative.site\n", encoding="utf-8")


if __name__ == "__main__":
    build()
