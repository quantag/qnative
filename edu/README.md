# QNative Learn (edu.qnative.site)

The learning portal: lessons that start from a circuit the reader has just run (on a Flipper Zero, in Excel, on an
IBM device) and go as deep as the reader wants. Each lesson has three depths: one minute, the mathematics, the
professional level, and ends with how to run the same thing with QNative.

```
edu/
  build.py              builds edu/site from edu/src (Python standard library only)
  src/template.html     the page frame: header, lesson menu, footer
  src/pages/*.html      one lesson each: `title:` line, `lead:` line, then HTML
  src/assets/edu.css    styles, in the palette and fonts of qnative.site
  src/assets/edu.js     a small state-vector simulator and the widgets (circuit runner, Bloch sphere, VQE)
  src/assets/fonts*     Inter and JetBrains Mono, self-hosted
```

## Preview

```bash
python3 edu/build.py
cd edu/site && python3 -m http.server 8000     # http://localhost:8000
```

## Writing a lesson

Add `src/pages/<name>.html` and its name to `NAV` in `build.py`. In the HTML:

- `[[1 0; 0 1]]` is a matrix and `(( a; b ))` a column vector.
- `{{fig:name|caption}}` is the picture `src/figures/name.svg` with a caption. The pictures take their colours from
  the page (classes `ax`, `ln`, `dash`, `acc`, `warm`, `pri`, `box`), so they follow the light and dark themes.
- `<div class="qsim" data-circuit="h 0; cx 0 1"></div>` is a circuit the reader can edit and run; its
  diagram is drawn from the text. Beyond the gates of `QCOUNTS` the page's simulator knows `qft a-b` and
  `iqft a-b`; it does not know `oracle` and `phase`. Circuits are in the
  text language of the QNative functions, so the same line works in `QCOUNTS`.
- `<div class="bloch-widget"></div>` is a Bloch sphere (`data-gates="x h"`, `data-measure="1"`).
- `<div class="vqe-widget" data-hamiltonian="..." data-ansatz="..." data-ground="..."></div>` is a VQE with two
  parameters.

The widgets compute in the reader's browser. Numbers about QNative come from its documentation.

## Deploy

`.github/workflows/deploy-edu.yml` builds the portal on every push to `main` that touches `edu/` and publishes
`edu/site` with GitHub Pages at `edu.qnative.site`. It needs, once: in the repository settings, Pages with the source
"GitHub Actions" and the custom domain `edu.qnative.site`, and the DNS record `edu CNAME quantag.github.io`. All
links are relative, so the site also works below any other address.

The fonts and the logo in `src/assets` are copies of those of the website (branch `website`).

## Excel workbooks

`src/downloads` holds the students' workbooks of the eight modules, and `src/workbooks.json` says which sheet of
which workbook belongs to each lesson; `build.py` adds a "Practice in Excel" box to each lesson and the list on the
start page. The workbooks are written by the QNative sources (`make_course.py`); copy the students' files here
again when they change. The teachers' versions are not published.
