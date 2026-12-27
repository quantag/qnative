# qnative.site

The main website of QNative: a static page in the layout and palette of
[quantum.quantag-it.com](https://quantum.quantag-it.com/). It links to the documentation, the playground,
the releases and GitHub. No framework and no build step.

```
website/
  index.html            the page
  assets/css/style.css  styles (navy theme by default, light theme behind the toggle)
  assets/js/main.js     sliders, theme toggle, mobile menu, contact form
  assets/images/        logo, hero images, the platform diagram (navy variant of docs/images/platform.svg)
  favicon.svg robots.txt sitemap.xml
```

## Links

`assets/js/main.js` starts with two constants:

```js
var DOCS_URL = 'https://docs.qnative.site/';
var GITHUB_URL = 'https://github.com/quantag/qnative-releases';
```

Every link marked `data-docs="page.html"` or `data-github="path"` in `index.html` is built from them, so moving the
documentation (it is now `https://docs.qnative.site/`) or the code (to `quantag/qnative`) is a change of one
line. The `href` values in `index.html` are the same URLs, so the page also works without JavaScript.

## Preview

```bash
cd website && python3 -m http.server 8000     # http://localhost:8000
```

## Deploy

Copy the contents of `website/` to the web root of `qnative.site` (any static host: nginx, Apache, GitHub Pages,
Cloudflare Pages). The contact form needs no server: it opens the visitor's email app with a prepared email to
`info@quantag-it.com` (`CONTACT_EMAIL` in `assets/js/main.js`).

## Ukrainian version

`website/uk/` holds the Ukrainian pages (`https://qnative.site/uk/`). They are generated from the English pages:

```bash
python3 i18n/build.py             # rebuild website/uk/ and website/de/ after changing an English page
python3 i18n/build.py --check     # fails if a translated page is out of date
```

The Ukrainian and German texts are in `i18n/uk.py` and `i18n/de.py` as (English, translated) pairs. When an English
sentence changes, the build stops and prints the sentence, so you update its pair in both files. Every page has a
language menu with flags in the header (`i18n/langmenu.py`, inline SVG) and
`hreflang` links; `assets/js/main.js` and `assets/js/consent.js` pick their texts from `<html lang>`.
Cyrillic subsets of Inter and JetBrains Mono are in `assets/fonts/`.
