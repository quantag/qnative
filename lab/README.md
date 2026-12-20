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
  src/assets/lab.js     picks the circuit of <page>.html?c=<id>, loads the views below
  src/assets/views/     the MBQC view (mbqc.js) and the state-geometry view (geometry.js) in three.js; core.js holds
                        the computations (circuit -> measurement pattern, the state after each gate, PCA) without DOM
                        duo.js + duo-core.js: teleportation for two players on two devices, no server (the session key
                        stands in for the Bell pairs, Alice says her bits); see game-teleport.html
  tests/test_views.mjs  node lab/tests/test_views.mjs: every pattern, run with all results 0, gives the circuit's state
  tests/test_duo.mjs    node lab/tests/test_duo.mjs: keys, states and words for two players, the protocol on the simulator
```

The MBQC and geometry views replace the old Quantag labs q3d2 and qgx, which sent the circuit to Quantag servers; here
everything is computed in the browser on the simulator of Learn.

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
