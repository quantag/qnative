/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Lab: <page>.html?c=<algorithm> shows that algorithm's circuit from the catalog in the page's 3D view
   (the chip, the MBQC pattern or the state's geometry). Runs before learn.js, which loads the chip view only after
   the page has loaded; the MBQC and geometry views (assets/views) are loaded here, also after the page. */
(function () {
  'use strict';
  var VIEWS = { '.q3d-widget': null, '.mbqc-widget': 'mbqc', '.gx-widget': 'geometry', '.game-duo': 'duo' };
  var cat = window.LAB_CATALOG || {}, id = new URLSearchParams(location.search).get('c'), a = id && cat[id];
  Object.keys(VIEWS).forEach(function (sel) {
    var box = document.querySelector(sel);
    if (!box) return;
    if (a && a.circuit && sel !== '.game-duo') {
      box.dataset.circuit = a.circuit;
      box.dataset.title = a.name + ': ' + (box.dataset.what || 'the circuit in 3D');
    }
    if (VIEWS[sel]) window.addEventListener('load', function () {
      var sc = document.createElement('script'); sc.type = 'module'; sc.src = 'assets/views/' + VIEWS[sel] + '.js';
      document.body.appendChild(sc);
    });
  });
  document.querySelectorAll('.presets a').forEach(function (l) {
    if (l.dataset.c === (a ? id : 'bell')) l.classList.add('on');
  });
})();
