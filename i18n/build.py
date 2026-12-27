#!/usr/bin/env python3
"""Build the translated pages of qnative.site (website/uk/, de/, fr/, es/, ar/) from the English pages.

    python3 i18n/build.py            # writes website/<lang>/*.html
    python3 i18n/build.py --check    # fails if a translated page is out of date

Each English page is copied with its paths moved one folder up, then every (English, translated) pair from
i18n/<lang>.py is replaced. A pair whose English text is no longer on the page stops the build with
its text, so a change to an English page shows exactly which lines need a new translation.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, '..', 'website')
sys.path.insert(0, HERE)
import ar  # noqa: E402
import de  # noqa: E402
import es  # noqa: E402
import fr  # noqa: E402
from langmenu import langmenu  # noqa: E402
import uk  # noqa: E402

PAGES = {'index.html': '', 'qisa.html': 'qisa.html', 'privacy.html': 'privacy.html', 'legal-notice.html': 'legal-notice.html'}
LANGS = {'uk': (uk, 'uk_UA'), 'de': (de, 'de_DE'), 'fr': (fr, 'fr_FR'), 'es': (es, 'es_ES'), 'ar': (ar, 'ar_AR')}
RTL = {'ar'}


def build(lang, name, path):
    texts, locale = LANGS[lang]
    s = open(os.path.join(SITE, name), encoding='utf-8').read()

    # paths: the translated pages live one folder down
    s = s.replace('<html lang="en">', f'<html lang="{lang}" dir="rtl">' if lang in RTL else f'<html lang="{lang}">')
    s = re.sub(r'(href|src)="(assets/|favicon\.svg)', r'\1="../\2', s)
    s = re.sub(r'href="/(#[^"]*)?"', rf'href="/{lang}/\1"', s)
    s = s.replace('<link rel="canonical" href="https://qnative.site/', f'<link rel="canonical" href="https://qnative.site/{lang}/')
    s = s.replace('<meta property="og:url" content="https://qnative.site/', f'<meta property="og:url" content="https://qnative.site/{lang}/')
    s = s.replace('<meta property="og:type" content="website">', f'<meta property="og:type" content="website">\n  <meta property="og:locale" content="{locale}">')

    # the language menu: rebuilt for this language
    hrefs = {'en': f'/{path}', **{code: f'/{code}/{path}' for code in LANGS}}
    s, n = re.subn(r'<details class="langmenu">.*?</details>', lambda m: langmenu(lang, hrefs), s, count=1, flags=re.S)
    missing = [] if n else ['<details class="langmenu">']

    pairs = texts.PAGES.get(name, []) + texts.COMMON
    for en, tr in pairs:
        if en not in s:
            if (en, tr) in texts.COMMON:
                continue  # common strings need not be on every page
            missing.append(en)
            continue
        s = s.replace(en, tr)
    if missing:
        sys.exit(f'{lang}/{name}: English text not found (update i18n/{lang}.py):\n  ' + '\n  '.join(missing))
    return s


def main():
    check = '--check' in sys.argv
    stale = []
    for lang in LANGS:
        out_dir = os.path.join(SITE, lang)
        os.makedirs(out_dir, exist_ok=True)
        for name, path in PAGES.items():
            html = build(lang, name, path)
            target = os.path.join(out_dir, name)
            old = open(target, encoding='utf-8').read() if os.path.exists(target) else None
            if old != html:
                stale.append(f'{lang}/{name}')
                if not check:
                    open(target, 'w', encoding='utf-8').write(html)
    if check and stale:
        sys.exit('translated pages are out of date, run python3 i18n/build.py: ' + ', '.join(stale))
    print(('up to date' if not stale else 'written: ' + ', '.join(stale)))


if __name__ == '__main__':
    main()
