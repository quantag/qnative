"""The language menu of the QNative sites: one button with the current flag that opens a list of languages.
The flags are inline SVG, so no picture can be missing or filtered by the page's styles."""

FLAG_SVG = {
    "us": ('<svg class="flag" viewBox="0 0 19 13" width="22" height="15" aria-hidden="true">'
           '<rect width="19" height="13" fill="#fff"/>'
           + "".join(f'<rect y="{y}" width="19" height="1" fill="#B22234"/>' for y in range(0, 13, 2))
           + '<rect width="8" height="7" fill="#3C3B6E"/>'
           + "".join(f'<circle cx="{x}" cy="{y}" r=".45" fill="#fff"/>' for y in (1.4, 3.5, 5.6) for x in (1.3, 3.1, 4.9, 6.7))
           + '</svg>'),
    "ua": ('<svg class="flag" viewBox="0 0 3 2" width="22" height="15" aria-hidden="true">'
           '<rect width="3" height="1" fill="#0057B7"/><rect y="1" width="3" height="1" fill="#FFD700"/></svg>'),
    "de": ('<svg class="flag" viewBox="0 0 5 3" width="22" height="15" aria-hidden="true">'
           '<rect width="5" height="1" fill="#000"/><rect y="1" width="5" height="1" fill="#DD0000"/>'
           '<rect y="2" width="5" height="1" fill="#FFCE00"/></svg>'),
    "fr": ('<svg class="flag" viewBox="0 0 3 2" width="22" height="15" aria-hidden="true">'
           '<rect width="1" height="2" fill="#002654"/><rect x="1" width="1" height="2" fill="#fff"/>'
           '<rect x="2" width="1" height="2" fill="#CE1126"/></svg>'),
    "es": ('<svg class="flag" viewBox="0 0 3 2" width="22" height="15" aria-hidden="true">'
           '<rect width="3" height="2" fill="#AA151B"/><rect y=".5" width="3" height="1" fill="#F1BF00"/></svg>'),
    # Arabic is spoken in many countries, so no national flag: the letter ain on green
    "ar": ('<svg class="flag" viewBox="0 0 3 2" width="22" height="15" aria-hidden="true">'
           '<rect width="3" height="2" fill="#007A3D"/>'
           '<text x="1.5" y="1.55" font-size="1.5" text-anchor="middle" fill="#fff" '
           'font-family="Noto Sans Arabic, Tahoma, sans-serif">ع</text></svg>'),
}
LANGS = (("en", "us", "English"), ("uk", "ua", "Українська"), ("de", "de", "Deutsch"),
         ("fr", "fr", "Français"), ("es", "es", "Español"), ("ar", "ar", "العربية"))
LABEL = {"en": "Language", "uk": "Мова", "de": "Sprache", "fr": "Langue", "es": "Idioma", "ar": "اللغة"}


def langmenu(lang, hrefs, live=("en", "uk", "de", "fr", "es", "ar")):
    """hrefs: {code: link to this page in that language}"""
    cur = next(l for l in LANGS if l[0] == lang)
    items = []
    for code, flag, name in LANGS:
        if code not in live:
            continue
        on = ' class="on" aria-current="true"' if code == lang else ""
        items.append(f'<a{on} href="{hrefs[code]}" hreflang="{code}" lang="{code}">{FLAG_SVG[flag]}<span>{name}</span></a>')
    return (f'<details class="langmenu"><summary title="{LABEL[lang]}: {cur[2]}" aria-label="{LABEL[lang]}: {cur[2]}">'
            f'{FLAG_SVG[cur[1]]}<span class="langmenu__arrow" aria-hidden="true">▾</span></summary>'
            f'<div class="langmenu__list">{"".join(items)}</div></details>')


CSS = """
/* language menu: one flag button that opens the list of languages */
.langmenu { position: relative; display: inline-block; }
.langmenu summary { list-style: none; cursor: pointer; display: inline-flex; align-items: center; gap: 4px; padding: 3px 6px;
  border: 1px solid rgba(127, 127, 127, 0.45); border-radius: 6px; line-height: 0; }
.langmenu summary::-webkit-details-marker { display: none; }
.langmenu .flag { display: block; width: 22px; height: 15px; border-radius: 2px; box-shadow: 0 0 0 1px rgba(127, 127, 127, 0.4); flex: none; }
.langmenu__arrow { font-size: 11px; line-height: 1; opacity: .8; }
.langmenu__list { position: absolute; right: 0; top: calc(100% + 6px); z-index: 50; min-width: 170px; padding: 6px;
  background: #1c2459; border: 1px solid rgba(255, 255, 255, 0.18); border-radius: 8px; box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35); }
.langmenu__list a { display: flex !important; align-items: center; gap: 10px; margin: 0 !important; padding: 7px 10px; border-radius: 6px;
  color: #e6e8f5 !important; font-size: 14px; line-height: 1.2; text-decoration: none; white-space: nowrap; }
.langmenu__list a:hover { background: rgba(255, 255, 255, 0.08); }
.langmenu__list a.on { background: rgba(255, 255, 255, 0.12); font-weight: 600; }
"""

JS = """
  /* the language menu closes on a click elsewhere */
  document.addEventListener('click', function (e) {
    document.querySelectorAll('details.langmenu[open]').forEach(function (d) { if (!d.contains(e.target)) d.removeAttribute('open'); });
  });
"""
