/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Lab: 3d.html?c=<algorithm> shows that algorithm's circuit from the catalog in the 3D view.
   Runs before learn.js, which loads the 3D view only after the page has loaded. */
(function () {
  'use strict';
  var box = document.querySelector('.q3d-widget'), cat = window.LAB_CATALOG || {};
  if (!box) return;
  var id = new URLSearchParams(location.search).get('c'), a = id && cat[id];
  if (a && a.circuit) {
    box.dataset.circuit = a.circuit;
    box.dataset.title = a.name + ': the circuit in 3D, before and after compiling';
  }
  document.querySelectorAll('.presets a').forEach(function (l) {
    if (l.dataset.c === (a ? id : 'bell')) l.classList.add('on');
  });
})();
