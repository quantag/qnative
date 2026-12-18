# QNative Learn (learn.qnative.site)

An interactive book on quantum mechanics and quantum computing: eleven modules from the history of quantum mechanics
(module 0) to quantum fields on qubits (module 10). Modules 1 to 8 follow the QNative Excel textbooks
(`QNative-book-1..8`, published on edu.qnative.site). Every chapter has live circuits and questions with a score;
there are games (Teleport, Quantum die, CHSH) and a connection to the reader's own IBM Quantum account.

It lives next to the short course at edu.qnative.site (folder `edu`), which stays as it is.

```
learn/
  build.py              builds learn/site from learn/src (Python standard library only); MODULES is the table of contents
  src/template.html     the page frame
  src/pages/*.html      one chapter each: `title:` line, `lead:` line, then HTML
  src/figures/*.svg     pictures, themed by CSS classes
  src/assets/learn.js   simulator, circuit runner, Bloch sphere, VQE, black-body spectrum, questions and score
  src/assets/games.js   Teleport, Quantum die, CHSH game
  src/assets/ibm.js     the reader's IBM Quantum connection and "Run on IBM" (key kept in the browser, sent only to IBM)
  src/assets/q3d/       3D and VR view of circuits (Quantag q3d viewer from quantag/quantum_web, three.js r160 with WebXR, a
                        calibration snapshot of ibm_fez from qiskit-ibm-runtime's FakeFez); loaded only on pages with .q3d-widget
  src/basiq/index.html  the BASIQ editor (quantum BASIC, learn.qnative.site/basiq/): one HTML file with the BASIQ core as
                        wasm, from github.com/quantag/basiq: `python3 web/build.py learn QNATIVE/learn/src/basiq` there;
                        not edited here. Pages show programs live with <pre class="baq">...</pre> (basiq/?embed#p=...)
  src/pages/basiq-language.html, bq-*.html
                        the BASIQ tutorial and reference, made from github.com/quantag/basiq docs/ (the one source):
                        `python3 tools/learn_pages.py QNATIVE/learn/src/pages` there; edit docs/ there, not these pages
  src/assets/qarm/      libqarm.js, wasi.js and libqarm.wasm, copied from cpu-qpu bindings/js: compiles circuits for the device
```

## Preview

```bash
python3 learn/build.py
cd learn/site && python3 -m http.server 8000     # http://localhost:8000
```

## Writing a chapter

Add `src/pages/<name>.html`; its name must be in `MODULES` in `build.py`. A chapter listed in `MODULES` without a file
is shown as coming, and links to it become plain text until it exists. A link to a page outside the book fails the build.

Markup as in edu (`[[1 0; 0 1]]` matrix, `(( a; b ))` vector, `{{fig:name|caption}}`, `<div class="qsim"
data-circuit="h 0; cx 0 1">`), plus questions:

```html
<div class="quiz" data-id="planck-1" data-answer="2">       <!-- index of the right choice, from 0 -->
<p>Question?</p>
<ol><li>…</li><li>…</li><li>…</li></ol>
<p class="quiz__why">Explanation, shown after the answer.</p>
</div>

<div class="quiz" data-id="planck-2" data-type="number" data-answer="3.98e-19" data-tol="0.02" data-unit="J">
<p>Question with a number as answer (relative tolerance data-tol)?</p>
<p class="quiz__why">…</p>
</div>
```

Every `data-id` must be unique in the book: the reader's answers are stored under it in `localStorage`.

## Publishing

GitHub Pages serves one custom domain per repository, and this repository already serves edu.qnative.site, so the
site is published from its own repository with DNS `learn CNAME quantag.github.io.`. `build.py` writes the `CNAME` file.
