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
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "src", HERE / "site"
LEARN = HERE.parent / "learn" / "src" / "assets"
SITE_URL = "https://lab.qnative.site"
LEARN_URL = "https://learn.qnative.site"

# top menu: (page, label); a page belongs to the section of the first entry its name starts with
SECTIONS = [("algorithms", "Algorithms"), ("3d", "3D & VR"), ("play", "Games")]
PAGES = ["index", "algorithms", "3d", "mbqc", "geometry", "play", "game-teleport", "game-die", "game-chsh", "ibm", "privacy"]
SECTION_OF = {"mbqc": "3d", "geometry": "3d", "game-teleport": "play", "game-die": "play", "game-chsh": "play"}


def load(name):
    text = (SRC / "pages" / f"{name}.html").read_text(encoding="utf-8")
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
                parts.append(f'<p class="algo__code" title="Structural code: S R U I M C V T P">{e["code"]}</p>')
            parts.append(f'<p class="algo__note">{e["note"]}</p>')
            if a["circuit"]:
                parts.append(f'<div class="qsim" data-circuit="{e["circuit"]}" data-title="Run it here"></div>')
            links = []
            if a["circuit"]:
                links.append(f'In 3D: <a href="3d.html?c={e["id"]}">on the chip</a>, <a href="mbqc.html?c={e["id"]}">as MBQC</a>, '
                             f'<a href="geometry.html?c={e["id"]}">the state</a>')
            if a["game"]:
                links.append(f'<a href="{e["game"]}.html">Play the game</a>')
            if a["learn"]:
                links.append(f'<a href="{LEARN_URL}/{e["learn"]}.html">Read in Learn</a>')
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


def build():
    cat = json.loads((SRC / "catalog.json").read_text(encoding="utf-8"))
    ids = [a["id"] for a in cat["algorithms"]]
    assert len(ids) == len(set(ids)), "two algorithms with the same id"
    for a in cat["algorithms"]:
        assert a["family"] in cat["families"] and a["level"] in cat["levels"], a["id"]
        assert not a["game"] or a["game"] in PAGES, f'{a["id"]}: game {a["game"]} is not a page'
        assert not a["learn"] or (LEARN.parent / "pages" / f'{a["learn"]}.html').exists(), \
            f'{a["id"]}: learn/src/pages/{a["learn"]}.html does not exist'
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(LEARN, OUT / "assets")                       # the shared engine, from Learn
    shutil.copytree(SRC / "assets", OUT / "assets", dirs_exist_ok=True)
    (OUT / "assets" / "catalog.js").write_text(
        "window.LAB_CATALOG = " + json.dumps({a["id"]: {"name": a["name"], "circuit": a["circuit"]}
                                              for a in cat["algorithms"]}) + ";\n", encoding="utf-8")
    template = (SRC / "template.html").read_text(encoding="utf-8")
    for name in PAGES:
        title, lead, body = load(name)
        body = body.replace("{{catalog}}", catalog_cards(cat)).replace("{{presets}}", presets(cat))
        for target in re.findall(r'href="([a-z0-9-]+)\.html', body):
            assert target in PAGES, f"{name}: link to {target}.html, which is not in Lab"
        section = SECTION_OF.get(name, name)
        nav = "\n    ".join(f'<a href="{p}.html"' + (' class="on" aria-current="page"' if p == section else "")
                             + f">{html.escape(t)}</a>" for p, t in SECTIONS)
        description = re.sub(r"<[^>]+>", "", lead)
        page = (template.replace("{{title}}", title).replace("{{lead}}", lead)
                .replace("{{description}}", html.escape(description, quote=True))
                .replace("{{url}}", SITE_URL + "/" + ("" if name == "index" else f"{name}.html"))
                .replace("{{nav}}", nav).replace("{{name}}", name).replace("{{body}}", body))
        (OUT / f"{name}.html").write_text(page, encoding="utf-8")
    urls = ["" if p == "index" else f"{p}.html" for p in PAGES if p != "privacy"]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{SITE_URL}/{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (OUT / "CNAME").write_text("lab.qnative.site\n", encoding="utf-8")
    print(f"{len(PAGES)} pages, {len(ids)} algorithms in {OUT}")


if __name__ == "__main__":
    build()
