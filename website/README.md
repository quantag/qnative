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
Cloudflare Pages). The contact form posts to `/api/contact`, served by the small Node.js service in
[`../contact-server/`](../contact-server/README.md), which appends each message to a CSV file on the server.
