# QNative Lab (lab.qnative.site)

The interactive page for experiments with quantum computing: the algorithm catalog (how algorithms are classified and
how they are written with QISA), the 3D and VR views of circuits on a chip, and the games. Everything runs in the
browser; there are no accounts.

Lab shares its engine with QNative Learn (folder `learn`): `build.py` copies `learn/src/assets` (simulator, games, 3D
view, libqarm in wasm, IBM Quantum connection, fonts) into the site, then `lab/src/assets` on top. Change the engine
there, not here.

```
lab/
  build.py              builds lab/site from lab/src (Python standard library only); PAGES and SECTIONS are the menu
  src/catalog.json      the algorithms: family, structural code, QISA command and level, circuit, Learn chapter, game
  src/template.html     the page frame
  src/pages/*.html      `title:` line, `lead:` line, then HTML; {{catalog}} = the algorithm cards, {{presets}} = the
                        circuits for the 3D view (3d.html?c=<id>)
  src/assets/lab.css    layout on top of learn.css
  src/assets/lab.js     picks the circuit of 3d.html?c=<id>
```

The game pages were made from Learn's (`learn/src/pages/game-*.html`), without the questions and with links to Learn.

## Preview

```bash
python3 lab/build.py
cd lab/site && python3 -m http.server 8000     # http://localhost:8000
```

## Publishing

GitHub Pages serves one domain per repository and quantag/qnative already serves edu.qnative.site, so lab.qnative.site
is published from a small public repository (as learn.qnative.site is from quantag/qnative-learn) that clones this
repository, runs `python3 lab/build.py` and uploads `lab/site`. DNS: `lab CNAME quantag.github.io.`
