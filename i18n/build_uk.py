#!/usr/bin/env python3
"""Build the Ukrainian pages of qnative.site (website/uk/) from the English pages.

    python3 i18n/build_uk.py            # writes website/uk/*.html
    python3 i18n/build_uk.py --check    # fails if website/uk/ is out of date

Each English page is copied with its paths moved one folder up, then every (English, Ukrainian) pair from
i18n/uk.py is replaced. A pair whose English text is no longer on the page stops the build with its text,
so a change to an English page shows exactly which Ukrainian lines need a new translation.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, '..', 'website')
sys.path.insert(0, HERE)
import uk  # noqa: E402

PAGES = {'index.html': '', 'qisa.html': 'qisa.html', 'privacy.html': 'privacy.html', 'legal-notice.html': 'legal-notice.html'}


def build(name, path):
    s = open(os.path.join(SITE, name), encoding='utf-8').read()

    # paths: the Ukrainian pages live one folder down
    s = s.replace('<html lang="en">', '<html lang="uk">')
    s = re.sub(r'(href|src)="(assets/|favicon\.svg)', r'\1="../\2', s)
    s = re.sub(r'href="/(#[^"]*)?"', r'href="/uk/\1"', s)
    s = s.replace('<link rel="canonical" href="https://qnative.site/', '<link rel="canonical" href="https://qnative.site/uk/')
    s = s.replace('<meta property="og:url" content="https://qnative.site/', '<meta property="og:url" content="https://qnative.site/uk/')
    s = s.replace('<meta property="og:type" content="website">', '<meta property="og:type" content="website">\n  <meta property="og:locale" content="uk_UA">')
    switch_en = f'<a class="lang-switch" href="/uk/{path}" hreflang="uk" lang="uk" title="Українська">УКР</a>'
    switch_uk = f'<a class="lang-switch" href="/{path}" hreflang="en" lang="en" title="English">EN</a>'
    missing = []
    if switch_en not in s:
        missing.append(switch_en)
    s = s.replace(switch_en, switch_uk)

    pairs = uk.PAGES.get(name, []) + uk.COMMON
    for en, ua in pairs:
        if en not in s:
            if (en, ua) in uk.COMMON:
                continue  # common strings need not be on every page
            missing.append(en)
            continue
        s = s.replace(en, ua)
    if missing:
        sys.exit(f'{name}: English text not found (update i18n/uk.py):\n  ' + '\n  '.join(missing))
    return s


def main():
    check = '--check' in sys.argv
    out_dir = os.path.join(SITE, 'uk')
    os.makedirs(out_dir, exist_ok=True)
    stale = []
    for name, path in PAGES.items():
        html = build(name, path)
        target = os.path.join(out_dir, name)
        old = open(target, encoding='utf-8').read() if os.path.exists(target) else None
        if old != html:
            stale.append(name)
            if not check:
                open(target, 'w', encoding='utf-8').write(html)
    if check and stale:
        sys.exit('website/uk is out of date, run python3 i18n/build_uk.py: ' + ', '.join(stale))
    print(('up to date' if not stale else 'written: ' + ', '.join(stale)))


if __name__ == '__main__':
    main()
