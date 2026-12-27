/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Learn: a small state-vector simulator and the widgets of the lessons. It reads circuits in the text
   language of the QNative functions (h 0; cx 0 1; ry 1 pi/2), so a circuit copied from a lesson runs in QCOUNTS.
   Everything runs in the page: nothing is sent anywhere. */
(function () {
  'use strict';
  /* the language menu closes on a click elsewhere */
  document.addEventListener('click', function (e) {
    document.querySelectorAll('details.langmenu[open]').forEach(function (d) { if (!d.contains(e.target)) d.removeAttribute('open'); });
  });
  /* Translated pages (under /uk/, /de/, /fr/, /es/, /ar/) have <html lang="uk|de|fr|es|ar">; L(en, uk, de, fr, es, ar) picks the text */
  var LANG = document.documentElement.lang || 'en', UK = LANG === 'uk', ROOT = LANG !== 'en' ? '../' : '';
  function L(en, uk, de, fr, es, ar) { var v = {uk: uk, de: de, fr: fr, es: es, ar: ar}[LANG]; return v === undefined ? en : v; }

  /* ---------- theme ---------- */
  var themeBtn = document.querySelector('.top__theme');
  if (themeBtn) themeBtn.addEventListener('click', function () {
    var light = document.documentElement.dataset.theme !== 'light';
    if (light) document.documentElement.dataset.theme = 'light'; else delete document.documentElement.dataset.theme;
    try { localStorage.setItem('qnative-theme', light ? 'light' : 'dark'); } catch (e) {}
    document.dispatchEvent(new Event('edu-theme'));
  });
  var current = document.querySelector('.side a.current'), side = document.querySelector('.side');
  if (current && side && side.scrollHeight > side.clientHeight) side.scrollTop = current.offsetTop - side.offsetTop - side.clientHeight / 2;
  function css(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }

  /* ---------- simulator ---------- */
  var R = Math.SQRT1_2;
  var FIXED = {                      // [a, b, c, d] of the matrix (a b; c d), each [re, im]
    x: [[0, 0], [1, 0], [1, 0], [0, 0]], y: [[0, 0], [0, -1], [0, 1], [0, 0]], z: [[1, 0], [0, 0], [0, 0], [-1, 0]],
    h: [[R, 0], [R, 0], [R, 0], [-R, 0]], s: [[1, 0], [0, 0], [0, 0], [0, 1]], sdg: [[1, 0], [0, 0], [0, 0], [0, -1]],
    t: [[1, 0], [0, 0], [0, 0], [R, R]], tdg: [[1, 0], [0, 0], [0, 0], [R, -R]],
    sx: [[0.5, 0.5], [0.5, -0.5], [0.5, -0.5], [0.5, 0.5]]
  };
  function rot(axis, a) {
    var c = Math.cos(a / 2), s = Math.sin(a / 2);
    if (axis === 'rx') return [[c, 0], [0, -s], [0, -s], [c, 0]];
    if (axis === 'ry') return [[c, 0], [-s, 0], [s, 0], [c, 0]];
    return [[c, -s], [0, 0], [0, 0], [c, s]];
  }
  function number(word, params) {
    var p = /^[a-z_]+\[?(\d+)\]?$/.exec(word);
    if (p && word.indexOf('pi') !== 0) {
      if (!params || params[+p[1]] === undefined) throw new Error('"' + word + L('" is a parameter: this circuit takes numbers', '" — це параметр, а ця схема приймає числа', '" ist ein Parameter: Dieser Schaltkreis nimmt Zahlen', '" est un paramètre : ce circuit prend des nombres', '" es un parámetro: este circuito recibe números', '" معامل: هذه الدارة تأخذ أعدادًا'));
      return params[+p[1]];
    }
    var m = /^([+-]?)(?:(\d*\.?\d+(?:e[+-]?\d+)?)\*?)?(pi)?(?:\/(\d*\.?\d+))?$/.exec(word);
    if (!m || (!m[2] && !m[3])) throw new Error('"' + word + L('" is not a number', '" не є числом', '" ist keine Zahl', '" n’est pas un nombre', '" no es un número', '" ليس عددًا'));
    var v = (m[2] ? parseFloat(m[2]) : 1) * (m[3] ? Math.PI : 1) / (m[4] ? parseFloat(m[4]) : 1);
    return m[1] === '-' ? -v : v;
  }
  function qubits(word) {             // "3", "q3" or a range "0-2"
    var m = /^[a-z]*(\d+)(?:-[a-z]*(\d+))?$/.exec(word);
    if (!m) throw new Error('"' + word + L('" is not a qubit', '" не є кубітом', '" ist kein Qubit', '" n’est pas un qubit', '" no es un cúbit', '" ليس كيوبتًا'));
    var a = +m[1], b = m[2] === undefined ? a : +m[2], out = [];
    for (var q = Math.min(a, b); q <= Math.max(a, b); q++) out.push(q);
    return out;
  }
  function one(word) {
    var q = qubits(word);
    if (q.length !== 1) throw new Error('"' + word + L('": one qubit is expected here', '": тут потрібен один кубіт', '": Hier wird ein Qubit erwartet', '" : un qubit est attendu ici', '": aquí se espera un cúbit', '": يُنتظر هنا كيوبت واحد'));
    return q[0];
  }
  /* text -> {n, ops}; an op is {m, t, c: [controls]} or {swap: [a, b]} */
  function parse(text, params) {
    var ops = [], n = 0;
    String(text).toLowerCase().split(/[;\n]/).forEach(function (st) {
      var w = st.trim().split(/[\s,]+/).filter(Boolean);
      if (!w.length || /^(gate|op|operation)$/.test(w[0])) return;
      var g = w[0] === 'cnot' ? 'cx' : w[0] === 'toffoli' ? 'ccx' : w[0];
      function need(k) { if (w.length !== k + 1) throw new Error('"' + st.trim() + '": ' + g + L(' takes ' + k + ' operand' + (k > 1 ? 's' : ''), ' приймає операндів: ' + k, ' nimmt ' + k + ' Operanden', ' prend ' + k + ' opérande' + (k > 1 ? 's' : ''), ' recibe ' + k + ' operando' + (k > 1 ? 's' : ''), ' يأخذ ' + k + ' من المعاملات')); }
      var touched = [];
      if (FIXED[g]) { need(1); qubits(w[1]).forEach(function (q) { ops.push({ m: FIXED[g], t: q, c: [], g: g }); touched.push(q); }); }
      else if (g === 'rx' || g === 'ry' || g === 'rz') {
        need(2); var m = rot(g, number(w[2], params));
        qubits(w[1]).forEach(function (q) { ops.push({ m: m, t: q, c: [], g: g }); touched.push(q); });
      }
      else if (g === 'cx' || g === 'cz') { need(2); touched = [one(w[1]), one(w[2])]; ops.push({ m: FIXED[g[1]], t: touched[1], c: [touched[0]], g: g[1] }); }
      else if (g === 'ccx') { need(3); touched = [one(w[1]), one(w[2]), one(w[3])]; ops.push({ m: FIXED.x, t: touched[2], c: [touched[0], touched[1]], g: 'x' }); }
      else if (g === 'swap') { need(2); touched = [one(w[1]), one(w[2])]; ops.push({ swap: touched }); }
      else if (g === 'qft' || g === 'iqft') {             // qubit 0 of the range is the lowest bit of the number
        need(1); touched = qubits(w[1]); var list = [], nq = touched.length, j, k;
        for (j = nq - 1; j >= 0; j--) {
          list.push({ m: FIXED.h, t: touched[j], c: [], g: 'h' });
          for (k = j - 1; k >= 0; k--) list.push({ m: [[1, 0], [0, 0], [0, 0], [Math.cos(Math.PI / (1 << (j - k))), Math.sin(Math.PI / (1 << (j - k)))]], t: touched[k], c: [touched[j]], g: 'p' });
        }
        for (j = 0; j < nq >> 1; j++) list.push({ swap: [touched[j], touched[nq - 1 - j]] });
        if (g === 'iqft') list = list.reverse().map(function (o) { return o.swap ? o : { m: [o.m[0], o.m[1], o.m[2], [o.m[3][0], -o.m[3][1]]], t: o.t, c: o.c, g: o.g }; });
        list.forEach(function (o) { ops.push(o); });
      }
      else throw new Error('"' + w[0] + L('" is not a gate this page knows', '" — гейт, якого ця сторінка не знає', '" ist kein Gatter, das diese Seite kennt', '" n’est pas une porte connue de cette page', '" no es una puerta que esta página conozca', '" ليست بوابة تعرفها هذه الصفحة'));
      touched.forEach(function (q, i) { if (touched.indexOf(q) !== i) throw new Error('"' + st.trim() + L('": the same qubit twice', '": той самий кубіт двічі', '": zweimal dasselbe Qubit', '" : deux fois le même qubit', '": el mismo cúbit dos veces', '": الكيوبت نفسه مرتين')); n = Math.max(n, q + 1); });
    });
    if (!n) throw new Error(L('The circuit is empty', 'Схема порожня', 'Der Schaltkreis ist leer', 'Le circuit est vide', 'El circuito está vacío', 'الدارة فارغة'));
    if (n > 10) throw new Error(L('This page runs up to 10 qubits; the QNative playground runs 24', 'Ця сторінка запускає до 10 кубітів; пісочниця QNative — до 24', 'Diese Seite führt bis zu 10 Qubits aus; der QNative-Playground bis zu 24', 'Cette page exécute jusqu’à 10 qubits ; le playground QNative jusqu’à 24', 'Esta página ejecuta hasta 10 cúbits; el playground de QNative, hasta 24', 'تشغّل هذه الصفحة حتى 10 كيوبتات، وملعب QNative حتى 24'));
    return { n: n, ops: ops };
  }
  function apply(re, im, op) {
    var size = re.length, i, j;
    if (op.swap) {
      var a = 1 << op.swap[0], b = 1 << op.swap[1];
      for (i = 0; i < size; i++) if ((i & a) && !(i & b)) {
        j = i ^ a ^ b; var tr = re[i], ti = im[i]; re[i] = re[j]; im[i] = im[j]; re[j] = tr; im[j] = ti;
      }
      return;
    }
    var bit = 1 << op.t, mask = 0, m = op.m;
    op.c.forEach(function (q) { mask |= 1 << q; });
    for (i = 0; i < size; i++) {
      if ((i & bit) || (i & mask) !== mask) continue;
      j = i | bit;
      var ar = re[i], ai = im[i], br = re[j], bi = im[j];
      re[i] = m[0][0] * ar - m[0][1] * ai + m[1][0] * br - m[1][1] * bi;
      im[i] = m[0][0] * ai + m[0][1] * ar + m[1][0] * bi + m[1][1] * br;
      re[j] = m[2][0] * ar - m[2][1] * ai + m[3][0] * br - m[3][1] * bi;
      im[j] = m[2][0] * ai + m[2][1] * ar + m[3][0] * bi + m[3][1] * br;
    }
  }
  function state(circuit) {
    var size = 1 << circuit.n, re = new Float64Array(size), im = new Float64Array(size);
    re[0] = 1;
    circuit.ops.forEach(function (op) { apply(re, im, op); });
    return { n: circuit.n, re: re, im: im };
  }
  function outcome(i, n) { var s = i.toString(2); while (s.length < n) s = '0' + s; return s; }   // qubit 0 last
  function sample(probs, shots) {
    var counts = new Array(probs.length).fill(0), cum = [], t = 0;
    probs.forEach(function (p) { t += p; cum.push(t); });
    for (var k = 0; k < shots; k++) {
      var r = Math.random() * t, lo = 0, hi = cum.length - 1;
      while (lo < hi) { var mid = (lo + hi) >> 1; if (cum[mid] > r) hi = mid; else lo = mid + 1; }
      counts[lo]++;
    }
    return counts;
  }
  /* <psi| P |psi> for a Pauli string such as "XI": its last letter acts on qubit 0 */
  function expectation(st, pauli) {
    var re = Float64Array.from(st.re), im = Float64Array.from(st.im), n = st.n;
    if (pauli.length !== n) throw new Error('"' + pauli + L('" needs ' + n + ' letters', '" потребує літер: ' + n, '" braucht ' + n + ' Buchstaben', '" demande ' + n + ' lettres', '" necesita ' + n + ' letras', '" يحتاج ' + n + ' أحرف'));
    for (var k = 0; k < n; k++) {
      var p = pauli[n - 1 - k].toLowerCase();
      if (p !== 'i') apply(re, im, { m: FIXED[p], t: k, c: [] });
    }
    var e = 0;
    for (var i = 0; i < re.length; i++) e += st.re[i] * re[i] + st.im[i] * im[i];
    return e;
  }

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
  function canvas2d(c, w, h) {
    var dpr = window.devicePixelRatio || 1; c.width = w * dpr; c.height = h * dpr;
    var g = c.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); return g;
  }

  /* ---------- a circuit as a picture ---------- */
  var NS = 'http://www.w3.org/2000/svg';
  function sv(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function diagram(circuit) {
    var n = circuit.n, last = new Array(n).fill(-1), placed = [], cols = 0;
    circuit.ops.forEach(function (op) {
      var qs = op.swap ? op.swap.slice() : [op.t].concat(op.c), lo = Math.min.apply(null, qs), hi = Math.max.apply(null, qs), col = 0, q;
      for (q = lo; q <= hi; q++) col = Math.max(col, last[q] + 1);
      for (q = lo; q <= hi; q++) last[q] = col;
      placed.push({ op: op, col: col, lo: lo, hi: hi }); cols = Math.max(cols, col + 1);
    });
    var X0 = 44, DX = 38, Y0 = 22, DY = 36, W = X0 + cols * DX + 44, H = Y0 * 2 + (n - 1) * DY;
    var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, width: W, height: H, 'class': 'circ', role: 'img', 'aria-label': L('Circuit diagram', 'Діаграма схеми', 'Schaltkreisdiagramm', 'Schéma du circuit', 'Diagrama del circuito', 'مخطط الدارة') });
    function y(q) { return Y0 + q * DY; }
    for (var q = 0; q < n; q++) {
      svg.appendChild(sv('text', { x: 4, y: y(q) + 4, 'class': 'circ__q' }, 'q' + q));
      svg.appendChild(sv('line', { x1: 30, y1: y(q), x2: W - 34, y2: y(q), 'class': 'circ__w' }));
      svg.appendChild(sv('rect', { x: W - 34, y: y(q) - 11, width: 24, height: 22, rx: 3, 'class': 'circ__m' }));
      svg.appendChild(sv('path', { d: 'M' + (W - 29) + ' ' + (y(q) + 6) + ' a7 7 0 0 1 14 0 M' + (W - 22) + ' ' + (y(q) + 6) + ' l5 -11', 'class': 'circ__mi' }));
    }
    placed.forEach(function (pl) {
      var op = pl.op, x = X0 + pl.col * DX + DX / 2;
      if (pl.hi > pl.lo) svg.appendChild(sv('line', { x1: x, y1: y(pl.lo), x2: x, y2: y(pl.hi), 'class': 'circ__c' }));
      if (op.swap) { op.swap.forEach(function (q) { svg.appendChild(sv('path', { d: 'M' + (x - 6) + ' ' + (y(q) - 6) + ' l12 12 m-12 0 l12 -12', 'class': 'circ__c' })); }); return; }
      op.c.forEach(function (q) { svg.appendChild(sv('circle', { cx: x, cy: y(q), r: 4.5, 'class': 'circ__dot' })); });
      if (op.c.length && op.g === 'p') { svg.appendChild(sv('circle', { cx: x, cy: y(op.t), r: 4.5, 'class': 'circ__dot' })); return; }
      if (op.c.length && op.g === 'z') svg.appendChild(sv('circle', { cx: x, cy: y(op.t), r: 4.5, 'class': 'circ__dot' }));
      else if (op.c.length && op.g === 'x') {
        svg.appendChild(sv('circle', { cx: x, cy: y(op.t), r: 10, 'class': 'circ__plus' }));
        svg.appendChild(sv('path', { d: 'M' + (x - 10) + ' ' + y(op.t) + ' h20 M' + x + ' ' + (y(op.t) - 10) + ' v20', 'class': 'circ__c' }));
      } else {
        var name = op.g === 'sdg' ? 'S†' : op.g === 'tdg' ? 'T†' : op.g === 'sx' ? '√X' : op.g.charAt(0).toUpperCase() + op.g.slice(1);
        svg.appendChild(sv('rect', { x: x - 14, y: y(op.t) - 14, width: 28, height: 28, rx: 4, 'class': 'circ__g' }));
        svg.appendChild(sv('text', { x: x, y: y(op.t) + 4.5, 'class': 'circ__t' }, name));
      }
    });
    return svg;
  }

  /* ---------- widget: run a circuit ---------- */
  document.querySelectorAll('.qsim').forEach(function (box) {
    var shotsDefault = +(box.dataset.shots || 1000);
    box.classList.add('widget');
    box.appendChild(el('div', 'widget__title', box.dataset.title || L('Run it here', 'Запустіть тут', 'Hier ausführen', 'Exécuter ici', 'Ejecutar aquí', 'شغّلها هنا')));
    var ta = el('textarea'); ta.rows = Math.max(2, (box.dataset.circuit || '').split(/[;\n]/).length);
    ta.spellcheck = false; ta.value = (box.dataset.circuit || '').split(/;\s*/).join('\n'); ta.setAttribute('aria-label', L('Circuit', 'Схема', 'Schaltkreis', 'Circuit', 'Circuito', 'الدارة'));
    var row = el('div', 'row'), run = el('button', 'primary', L('Run', 'Запустити', 'Ausführen', 'Exécuter', 'Ejecutar', 'تشغيل')), lab = el('label', '', L('Shots ', 'Пострілів ', 'Shots ', 'Shots ', 'Disparos ', 'اللقطات ')), shots = el('input');
    shots.type = 'number'; shots.min = 1; shots.max = 100000; shots.value = shotsDefault; lab.appendChild(shots);
    var note = el('span', 'note'), out = el('div', 'bars'), err = el('div', 'err'), pic = el('div', 'circ-wrap');
    row.appendChild(run); row.appendChild(lab); row.appendChild(note);
    box.appendChild(ta); box.appendChild(pic); box.appendChild(row); box.appendChild(err); box.appendChild(out);
    function go() {
      err.textContent = ''; out.textContent = '';
      try {
        var circuit = parse(ta.value), st = state(circuit), n = Math.max(1, Math.min(100000, +shots.value || shotsDefault));
        pic.textContent = ''; pic.appendChild(diagram(circuit));
        var probs = Array.from(st.re, function (r, i) { return r * r + st.im[i] * st.im[i]; });
        var counts = sample(probs, n), shown = 0;
        probs.forEach(function (p, i) {
          if (p < 1e-9 && !counts[i]) return;
          if (++shown > 32) return;
          var bar = el('div', 'bar'), track = el('div', 'bar__track'), fill = el('div', 'bar__fill'), ex = el('div', 'bar__exact');
          fill.style.width = (100 * counts[i] / n) + '%'; ex.style.left = 'calc(' + (100 * p) + '% - 1px)';
          track.appendChild(fill); track.appendChild(ex);
          bar.appendChild(el('span', '', outcome(i, st.n))); bar.appendChild(track);
          bar.appendChild(el('span', '', counts[i] + '  (' + (100 * p).toFixed(1) + '%)'));
          out.appendChild(bar);
        });
        note.innerHTML = '<span class="badge badge--sim">' + L('Simulator', 'Симулятор', 'Simulator', 'Simulateur', 'Simulador', 'المحاكي') + '</span> '; note.appendChild(document.createTextNode(L('Bars: measured counts. Thin line and percent: the exact probability.', 'Стовпці: виміряні частоти. Тонка лінія і відсоток: точна ймовірність.', 'Balken: gemessene Häufigkeiten. Dünne Linie und Prozent: die exakte Wahrscheinlichkeit.', 'Barres : comptages mesurés. Trait fin et pourcentage : la probabilité exacte.', 'Barras: recuentos medidos. Línea fina y porcentaje: la probabilidad exacta.', 'الأعمدة: الأعداد المقيسة. الخط الرفيع والنسبة المئوية: الاحتمال الدقيق.') + (shown > 32 ? L(' The first 32 outcomes are shown.', ' Показано перші 32 результати.', ' Die ersten 32 Ergebnisse werden gezeigt.', ' Les 32 premiers résultats sont affichés.', ' Se muestran los primeros 32 resultados.', ' تُعرض أول 32 نتيجة.') : '')));
      } catch (e) { err.textContent = e.message; }
    }
    run.addEventListener('click', go);
    go();
  });

  /* ---------- widget: the Bloch sphere ---------- */
  document.querySelectorAll('.bloch-widget').forEach(function (box) {
    box.classList.add('widget');
    box.appendChild(el('div', 'widget__title', box.dataset.title || L('Try it', 'Спробуйте', 'Probiere es aus', 'Essayez', 'Pruébelo', 'جرّبها')));
    var grid = el('div', 'bloch'), c = el('canvas'), side = el('div');
    c.setAttribute('role', 'img'); c.setAttribute('aria-label', L('Bloch sphere with the state of the qubit', 'Сфера Блоха зі станом кубіта', 'Bloch-Kugel mit dem Zustand des Qubits', 'Sphère de Bloch avec l’état du qubit', 'Esfera de Bloch con el estado del cúbit', 'كرة بلوخ مع حالة الكيوبت'));
    grid.appendChild(c); grid.appendChild(side); box.appendChild(grid);
    var a = [1, 0], b = [0, 0];                         // the state a|0> + b|1>
    var az = -0.6, elv = 0.32, tally = [0, 0];
    var gates = (box.dataset.gates || 'x y z h s t').split(/\s+/);
    var rowG = el('div', 'row');
    gates.forEach(function (g) {
      var bt = el('button', '', g.toUpperCase());
      bt.addEventListener('click', function () {
        var m = FIXED[g], ar = a[0], ai = a[1], br = b[0], bi = b[1];
        a = [m[0][0] * ar - m[0][1] * ai + m[1][0] * br - m[1][1] * bi, m[0][0] * ai + m[0][1] * ar + m[1][0] * bi + m[1][1] * br];
        b = [m[2][0] * ar - m[2][1] * ai + m[3][0] * br - m[3][1] * bi, m[2][0] * ai + m[2][1] * ar + m[3][0] * bi + m[3][1] * br];
        sync(); draw();
      });
      rowG.appendChild(bt);
    });
    var reset = el('button', '', L('Reset to |0⟩', 'Скинути до |0⟩', 'Zurück auf |0⟩', 'Revenir à |0⟩', 'Volver a |0⟩', 'العودة إلى |0⟩'));
    reset.addEventListener('click', function () { a = [1, 0]; b = [0, 0]; tally = [0, 0]; sync(); draw(); });
    rowG.appendChild(reset);
    side.appendChild(rowG);
    function slider(name, max) {
      var row = el('div', 'row'), lab = el('label', '', name + ' '), s = el('input'), v = el('span', 'math');
      s.type = 'range'; s.min = 0; s.max = max; s.step = 1; lab.appendChild(s); row.appendChild(lab); row.appendChild(v); side.appendChild(row);
      s.addEventListener('input', function () {
        var th = +sT.s.value * Math.PI / 180, ph = +sP.s.value * Math.PI / 180;
        a = [Math.cos(th / 2), 0]; b = [Math.sin(th / 2) * Math.cos(ph), Math.sin(th / 2) * Math.sin(ph)];
        draw();
      });
      return { s: s, v: v };
    }
    var sT = slider('θ', 180), sP = slider('φ', 359);
    var read = el('div', 'readout'); side.appendChild(read);
    var mrow, mnote;
    if (box.dataset.measure) {
      mrow = el('div', 'row'); var mb = el('button', 'primary', L('Measure', 'Виміряти', 'Messen', 'Mesurer', 'Medir', 'قِس')); mnote = el('span', 'note');
      mb.addEventListener('click', function () {
        var p0 = a[0] * a[0] + a[1] * a[1], r = Math.random() < p0 ? 0 : 1;
        tally[r]++; a = r ? [0, 0] : [1, 0]; b = r ? [1, 0] : [0, 0];
        mnote.textContent = L('Result ' + r + '. The qubit is now |' + r + '⟩. So far: ' + tally[0] + ' zeros, ' + tally[1] + ' ones.', 'Результат ' + r + '. Тепер кубіт у стані |' + r + '⟩. Поки що: нулів ' + tally[0] + ', одиниць ' + tally[1] + '.', 'Ergebnis ' + r + '. Das Qubit ist jetzt |' + r + '⟩. Bisher: ' + tally[0] + '-mal 0, ' + tally[1] + '-mal 1.', 'Résultat ' + r + '. Le qubit est maintenant |' + r + '⟩. Jusqu’ici : ' + tally[0] + ' fois 0, ' + tally[1] + ' fois 1.', 'Resultado ' + r + '. El cúbit ahora es |' + r + '⟩. Hasta ahora: ' + tally[0] + ' ceros, ' + tally[1] + ' unos.', 'النتيجة ' + r + '. الكيوبت الآن |' + r + '⟩. حتى الآن: ' + tally[0] + ' أصفار، ' + tally[1] + ' آحاد.');
        sync(); draw();
      });
      mrow.appendChild(mb); mrow.appendChild(mnote); side.appendChild(mrow);
    }
    function angles() {
      var p0 = a[0] * a[0] + a[1] * a[1], th = 2 * Math.acos(Math.min(1, Math.sqrt(p0)));
      var ph = Math.atan2(b[1], b[0]) - Math.atan2(a[1], a[0]);
      if (p0 < 1e-12 || p0 > 1 - 1e-12) ph = 0;
      ph = ((ph % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
      if (ph > 2 * Math.PI - 1e-9) ph = 0;
      return [th, ph];
    }
    function sync() { var t = angles(); sT.s.value = Math.round(t[0] * 180 / Math.PI); sP.s.value = Math.round(t[1] * 180 / Math.PI) % 360; }
    function fmt(x) { return (Math.abs(x) < 5e-4 ? 0 : x).toFixed(3); }
    function cx(re, im) {
      if (Math.abs(im) < 5e-4) return fmt(re);
      if (Math.abs(re) < 5e-4) return fmt(im) + 'i';
      return fmt(re) + (im < 0 ? ' − ' : ' + ') + fmt(Math.abs(im)) + 'i';
    }
    function draw() {
      var t = angles(), th = t[0], ph = t[1], W = 300, g = canvas2d(c, W, W), cxp = W / 2, cyp = W / 2, rad = 112;
      var fg = css('--fg'), mut = css('--fg-muted'), acc = css('--accent'), line = css('--card-border');
      function proj(x, y, z) {
        var X = -x * Math.sin(az) + y * Math.cos(az), d = x * Math.cos(az) + y * Math.sin(az);
        return [cxp + rad * X, cyp - rad * (z * Math.cos(elv) - d * Math.sin(elv)), d * Math.cos(elv) + z * Math.sin(elv)];
      }
      function path(fn, front) {
        g.beginPath(); var pen = false;
        for (var k = 0; k <= 120; k++) {
          var p = proj.apply(null, fn(k * Math.PI / 60));
          if ((p[2] >= 0) === front) { if (pen) g.lineTo(p[0], p[1]); else g.moveTo(p[0], p[1]); pen = true; } else pen = false;
        }
        g.stroke();
      }
      g.clearRect(0, 0, W, W);
      g.lineWidth = 1; g.strokeStyle = mut; g.beginPath(); g.arc(cxp, cyp, rad, 0, 2 * Math.PI); g.stroke();
      [function (u) { return [Math.cos(u), Math.sin(u), 0]; }, function (u) { return [Math.cos(u), 0, Math.sin(u)]; },
       function (u) { return [0, Math.cos(u), Math.sin(u)]; }].forEach(function (fn) {
        g.strokeStyle = line; g.setLineDash([3, 4]); path(fn, false); g.setLineDash([]); g.strokeStyle = mut; g.globalAlpha = .55; path(fn, true); g.globalAlpha = 1;
      });
      g.font = '13px JetBrains Mono, monospace'; g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
      [[0, 0, 1, '|0⟩'], [0, 0, -1, '|1⟩'], [1, 0, 0, 'x'], [0, 1, 0, 'y']].forEach(function (ax) {
        var p0 = proj(-ax[0], -ax[1], -ax[2]), p1 = proj(ax[0], ax[1], ax[2]);
        if (ax[3] !== '|1⟩') { g.strokeStyle = line; g.beginPath(); g.moveTo(p0[0], p0[1]); g.lineTo(p1[0], p1[1]); g.stroke(); }
        var lp = proj(ax[0] * 1.17, ax[1] * 1.17, ax[2] * 1.17); g.fillText(ax[3], lp[0], lp[1]);
      });
      var v = [Math.sin(th) * Math.cos(ph), Math.sin(th) * Math.sin(ph), Math.cos(th)], tip = proj(v[0], v[1], v[2]);
      var foot = proj(v[0], v[1], 0);
      g.strokeStyle = acc; g.globalAlpha = .45; g.setLineDash([2, 3]); g.beginPath(); g.moveTo(tip[0], tip[1]); g.lineTo(foot[0], foot[1]); g.lineTo(cxp, cyp); g.stroke();
      g.setLineDash([]); g.globalAlpha = 1; g.lineWidth = 3; g.beginPath(); g.moveTo(cxp, cyp); g.lineTo(tip[0], tip[1]); g.stroke();
      g.fillStyle = acc; g.beginPath(); g.arc(tip[0], tip[1], 6, 0, 2 * Math.PI); g.fill();
      sT.v.textContent = Math.round(th * 180 / Math.PI) + '°'; sP.v.textContent = Math.round(ph * 180 / Math.PI) % 360 + '°';
      var gp = Math.atan2(a[1], a[0]), p0v = a[0] * a[0] + a[1] * a[1];             // show with a real, non-negative α
      if (p0v < 1e-12) gp = Math.atan2(b[1], b[0]);
      var co = Math.cos(-gp), si = Math.sin(-gp);
      read.innerHTML = '';
      [['α = ' + cx(a[0] * co - a[1] * si, a[0] * si + a[1] * co)], ['β = ' + cx(b[0] * co - b[1] * si, b[0] * si + b[1] * co)],
       ['P(0) = |α|² = ' + fmt(p0v)], ['P(1) = |β|² = ' + fmt(1 - p0v)]].forEach(function (l) { read.appendChild(el('div', '', l[0])); });
    }
    var drag = null;
    c.addEventListener('pointerdown', function (e) { drag = [e.clientX, e.clientY]; c.setPointerCapture(e.pointerId); });
    c.addEventListener('pointermove', function (e) {
      if (!drag) return;
      az -= (e.clientX - drag[0]) * 0.01; elv = Math.max(-1.2, Math.min(1.2, elv + (e.clientY - drag[1]) * 0.01));
      drag = [e.clientX, e.clientY]; draw();
    });
    c.addEventListener('pointerup', function () { drag = null; });
    document.addEventListener('edu-theme', draw);
    if (box.dataset.theta) { var th0 = +box.dataset.theta * Math.PI / 180, ph0 = +(box.dataset.phi || 0) * Math.PI / 180;
      a = [Math.cos(th0 / 2), 0]; b = [Math.sin(th0 / 2) * Math.cos(ph0), Math.sin(th0 / 2) * Math.sin(ph0)]; }
    sync(); draw();
  });

  /* ---------- widget: a VQE you steer by hand ---------- */
  document.querySelectorAll('.vqe-widget').forEach(function (box) {
    box.classList.add('widget');
    box.appendChild(el('div', 'widget__title', L('Find the lowest energy', 'Знайдіть найнижчу енергію', 'Finde die niedrigste Energie', 'Trouvez l’énergie la plus basse', 'Encuentre la energía más baja', 'اعثر على أدنى طاقة')));
    var terms = box.dataset.hamiltonian.split(';').map(function (t) { var w = t.trim().split(/\s+/); return [w[0], parseFloat(w[1])]; });
    var ansatz = box.dataset.ansatz, p = [0.4, 0.4], trail = [], timer = null, steps = 0;
    function energy(q) {
      var st = state(parse(ansatz, q)), e = 0;
      terms.forEach(function (t) { e += t[1] * expectation(st, t[0]); });
      return e;
    }
    var grid = el('div', 'vqe'), c = el('canvas'), side = el('div'); grid.appendChild(c); grid.appendChild(side); box.appendChild(grid);
    c.setAttribute('role', 'img'); c.setAttribute('aria-label', L('Map of the energy over the two parameters', 'Карта енергії за двома параметрами', 'Karte der Energie über den beiden Parametern', 'Carte de l’énergie selon les deux paramètres', 'Mapa de la energía sobre los dos parámetros', 'خريطة الطاقة على المعاملين'));
    var N = 52, W = 260, map = [], lo = Infinity, hi = -Infinity, i, j;
    function at(k) { return -Math.PI + (k + 0.5) * 2 * Math.PI / N; }
    for (j = 0; j < N; j++) for (i = 0; i < N; i++) { var e = energy([at(i), at(j)]); map.push(e); lo = Math.min(lo, e); hi = Math.max(hi, e); }
    var big = el('div', 'big'), info = el('div', 'note'), sl = [];
    side.appendChild(big); side.appendChild(info);
    [0, 1].forEach(function (k) {
      var row = el('div', 'row'), lab = el('label', '', 'p' + k + ' '), s = el('input'), v = el('span', 'math');
      s.type = 'range'; s.min = -314; s.max = 314; s.step = 1; lab.appendChild(s); row.appendChild(lab); row.appendChild(v); side.appendChild(row);
      s.addEventListener('input', function () { stop(); p[k] = +s.value / 100; trail = []; steps = 0; draw(); });
      sl.push({ s: s, v: v });
    });
    var row = el('div', 'row'), opt = el('button', 'primary', L('Let the optimizer walk', 'Запустити оптимізатор', 'Optimierer laufen lassen', 'Laisser marcher l’optimiseur', 'Dejar que el optimizador avance', 'دع المُحسِّن يمشي')), rnd = el('button', '', L('Random start', 'Випадковий старт', 'Zufälliger Start', 'Départ aléatoire', 'Inicio aleatorio', 'بداية عشوائية'));
    row.appendChild(opt); row.appendChild(rnd); side.appendChild(row);
    side.appendChild(el('div', 'note', L('The map shows the energy for every pair of parameters: the brighter, the lower. Click the map to start anywhere.', 'Карта показує енергію для кожної пари параметрів: що яскравіше, то нижча. Клацніть по карті, щоб почати з будь-якої точки.', 'Die Karte zeigt die Energie für jedes Parameterpaar: je heller, desto niedriger. Klicke auf die Karte, um irgendwo zu starten.', 'La carte montre l’énergie pour chaque paire de paramètres : plus c’est clair, plus elle est basse. Cliquez sur la carte pour partir de n’importe où.', 'El mapa muestra la energía para cada par de parámetros: cuanto más claro, más baja. Haga clic en el mapa para empezar en cualquier punto.', 'تُظهر الخريطة الطاقة لكل زوج من المعاملات: كلما كان اللون أفتح كانت أدنى. انقر على الخريطة لتبدأ من أي مكان.')));
    function stop() { if (timer) { clearInterval(timer); timer = null; } }
    function step() {
      // parameter shift: the exact gradient from two more energies for each parameter
      var gr = [0, 1].map(function (k) { var u = p.slice(), d = p.slice(); u[k] += Math.PI / 2; d[k] -= Math.PI / 2; return (energy(u) - energy(d)) / 2; });
      trail.push(p.slice()); p = [p[0] - 0.25 * gr[0], p[1] - 0.25 * gr[1]]; steps++;
      if (Math.hypot(gr[0], gr[1]) < 1e-4 || steps > 300) stop();
      draw();
    }
    opt.addEventListener('click', function () { stop(); trail = []; steps = 0; timer = setInterval(step, 70); });
    rnd.addEventListener('click', function () { stop(); p = [(Math.random() * 2 - 1) * 3, (Math.random() * 2 - 1) * 3]; trail = []; steps = 0; draw(); });
    c.addEventListener('click', function (ev) {
      var r = c.getBoundingClientRect(); stop(); trail = []; steps = 0;
      p = [-Math.PI + (ev.clientX - r.left) / r.width * 2 * Math.PI, Math.PI - (ev.clientY - r.top) / r.height * 2 * Math.PI]; draw();
    });
    function wrap(x) { return ((x + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI; }
    function xy(q) { return [(wrap(q[0]) + Math.PI) / (2 * Math.PI) * W, (Math.PI - wrap(q[1])) / (2 * Math.PI) * W]; }
    function draw() {
      var g = canvas2d(c, W, W), cell = W / N;
      for (j = 0; j < N; j++) for (i = 0; i < N; i++) {
        var t = (hi - map[j * N + i]) / (hi - lo);                       // 1 at the lowest energy
        g.fillStyle = 'hsl(' + (232 - 48 * t) + ',' + (60 + 20 * t) + '%,' + (14 + 56 * t * t) + '%)';
        g.fillRect(i * cell, W - (j + 1) * cell, cell + 0.6, cell + 0.6);
      }
      g.strokeStyle = '#fff'; g.lineWidth = 1.5; g.beginPath();
      trail.concat([p]).forEach(function (q, k, all) {
        var a = xy(q);
        if (k && Math.abs(a[0] - xy(all[k - 1])[0]) < W / 2 && Math.abs(a[1] - xy(all[k - 1])[1]) < W / 2) g.lineTo(a[0], a[1]); else g.moveTo(a[0], a[1]);
      });
      g.stroke();
      var m = xy(p); g.fillStyle = '#F5B84B'; g.strokeStyle = '#161D50'; g.lineWidth = 2; g.beginPath(); g.arc(m[0], m[1], 6, 0, 2 * Math.PI); g.fill(); g.stroke();
      var e = energy(p);
      big.textContent = 'E = ' + e.toFixed(6);
      info.textContent = L('The lowest energy of this Hamiltonian is ', 'Найнижча енергія цього гамільтоніана: ', 'Die niedrigste Energie dieses Hamiltonoperators ist ', 'L’énergie la plus basse de ce hamiltonien est ', 'La energía más baja de este hamiltoniano es ', 'أدنى طاقة لهذا الهاميلتوني هي ') + box.dataset.ground + (steps ? L('. Optimizer steps: ', '. Кроків оптимізатора: ', '. Schritte des Optimierers: ', '. Pas de l’optimiseur : ', '. Pasos del optimizador: ', '. خطوات المُحسِّن: ') + steps : '') + '.';
      sl.forEach(function (s, k) { s.s.value = Math.round(wrap(p[k]) * 100); s.v.textContent = wrap(p[k]).toFixed(2); });
    }
    draw();
  });

  /* ---------- widget: black-body spectrum ---------- */
  document.querySelectorAll('.planck-widget').forEach(function (box) {
    box.classList.add('widget');
    box.appendChild(el('div', 'widget__title', box.dataset.title || L('Black-body spectrum', 'Спектр абсолютно чорного тіла', 'Spektrum der Hohlraumstrahlung', 'Spectre du corps noir', 'Espectro del cuerpo negro', 'طيف الجسم الأسود')));
    var c = el('canvas'), W = 640, H = 300; c.style.width = '100%'; c.style.maxWidth = W + 'px'; c.style.height = 'auto'; c.style.aspectRatio = W + '/' + H;
    c.setAttribute('role', 'img');
    var row = el('div', 'row'), lab = el('label', '', L('Temperature ', 'Температура ', 'Temperatur ', 'Température ', 'Temperatura ', 'درجة الحرارة ')), s = el('input'), val = el('span', 'readout'), info = el('p', 'note');
    s.type = 'range'; s.min = 1000; s.max = 8000; s.step = 100; s.value = box.dataset.t || 5800; lab.appendChild(s); row.appendChild(lab); row.appendChild(val);
    box.appendChild(c); box.appendChild(row); box.appendChild(info);
    var h = 6.62607015e-34, k = 1.380649e-23, cl = 2.99792458e8, NU = 1.5e15, g = Q2d(c, W, H);
    function Q2d(cv, w, hh) { return canvas2d(cv, w, hh); }
    function planck(nu, T) { return 2 * h * nu * nu * nu / (cl * cl) / Math.expm1(h * nu / (k * T)); }
    function rj(nu, T) { return 2 * nu * nu * k * T / (cl * cl); }
    function draw() {
      var T = +s.value, x0 = 50, y0 = H - 34, pw = W - x0 - 16, ph = H - 50;
      var peak = 2.821439 * k * T / h, ymax = planck(peak, T) * 1.3;
      g.clearRect(0, 0, W, H); g.font = '12px Inter, sans-serif'; g.fillStyle = css('--fg-muted'); g.strokeStyle = css('--fg-muted'); g.lineWidth = 1;
      g.beginPath(); g.moveTo(x0, y0 - ph); g.lineTo(x0, y0); g.lineTo(x0 + pw, y0); g.stroke();
      /* the visible band, 400 to 790 THz */
      var grad = g.createLinearGradient(x0 + pw * 4e14 / NU, 0, x0 + pw * 7.9e14 / NU, 0);
      ['#ff0000', '#ff8800', '#ffff00', '#00ff00', '#0088ff', '#8800ff'].forEach(function (col, i) { grad.addColorStop(i / 5, col); });
      g.globalAlpha = 0.18; g.fillStyle = grad; g.fillRect(x0 + pw * 4e14 / NU, y0 - ph, pw * 3.9e14 / NU, ph); g.globalAlpha = 1;
      g.fillStyle = css('--fg-muted');
      for (var t = 0; t <= 15; t += 3) { var x = x0 + pw * t * 1e14 / NU; g.fillText(t === 0 ? '0' : (t * 100) + L(' THz', ' ТГц', ' THz', ' THz', ' THz', ' تيراهرتز'), x - 14, y0 + 16); }
      g.save(); g.translate(14, y0 - ph / 2); g.rotate(-Math.PI / 2); g.fillText(L('energy per frequency', 'енергія на частоту', 'Energie pro Frequenz', 'énergie par fréquence', 'energía por frecuencia', 'الطاقة لكل تردد'), -55, 0); g.restore();
      function curve(f, color, dash) {
        g.strokeStyle = color; g.lineWidth = 2.5; g.setLineDash(dash || []); g.beginPath();
        for (var i = 1; i <= 400; i++) {
          var nu = NU * i / 400, y = y0 - ph * f(nu, T) / ymax;
          if (y < y0 - ph) { g.lineTo(x0 + pw * i / 400, y0 - ph); break; }
          if (i === 1) g.moveTo(x0 + pw * i / 400, y); else g.lineTo(x0 + pw * i / 400, y);
        }
        g.stroke(); g.setLineDash([]);
      }
      curve(rj, css('--warm'), [6, 5]); curve(planck, css('--accent'));
      var px = x0 + pw * peak / NU; g.fillStyle = css('--accent'); g.beginPath(); g.arc(px, y0 - ph * planck(peak, T) / ymax, 4, 0, 2 * Math.PI); g.fill();
      g.fillStyle = css('--accent'); g.fillText(L('Planck', 'Планк', 'Planck', 'Planck', 'Planck', 'بلانك'), x0 + pw - 140, y0 - ph + 14);
      g.fillStyle = css('--warm'); g.fillText(L('classical (Rayleigh–Jeans)', 'класична (Релей — Джинс)', 'klassisch (Rayleigh-Jeans)', 'classique (Rayleigh-Jeans)', 'clásica (Rayleigh-Jeans)', 'كلاسيكي (رايلي-جينز)'), x0 + pw - 140, y0 - ph + 30);
      c.setAttribute('aria-label', L('Spectrum of a black body at ', 'Спектр абсолютно чорного тіла при ', 'Spektrum eines schwarzen Körpers bei ', 'Spectre d’un corps noir à ', 'Espectro de un cuerpo negro a ', 'طيف جسم أسود عند ') + T + ' K');
      val.textContent = T + ' K';
      info.textContent = L('Peak at ' + (peak / 1e12).toFixed(0) + ' THz (Wien: the peak frequency is proportional to the temperature). ' +
        'The Sun\'s surface is about 5800 K; a stove plate glowing red about 1000 K. The vertical scale follows the peak; the classical curve has no peak and no end.',
        'Пік на ' + (peak / 1e12).toFixed(0) + ' ТГц (Він: частота піку пропорційна температурі). ' +
        'Поверхня Сонця має близько 5800 K, конфорка, що світиться червоним, близько 1000 K. Вертикальна шкала йде за піком; класична крива не має ні піку, ні кінця.', 'Maximum bei ' + (peak / 1e12).toFixed(0) + ' THz (Wien: Die Frequenz des Maximums ist proportional zur Temperatur). ' + 'Die Sonnenoberfläche hat etwa 5800 K, eine rot glühende Herdplatte etwa 1000 K. Die senkrechte Skala folgt dem Maximum; die klassische Kurve hat kein Maximum und kein Ende.', 'Maximum à ' + (peak / 1e12).toFixed(0) + ' THz (Wien : la fréquence du maximum est proportionnelle à la température). ' + 'La surface du Soleil est à environ 5800 K ; une plaque de cuisson rougeoyante à environ 1000 K. L’échelle verticale suit le maximum ; la courbe classique n’a ni maximum ni fin.', 'Máximo en ' + (peak / 1e12).toFixed(0) + ' THz (Wien: la frecuencia del máximo es proporcional a la temperatura). ' + 'La superficie del Sol está a unos 5800 K; una placa de cocina al rojo, a unos 1000 K. La escala vertical sigue al máximo; la curva clásica no tiene máximo ni fin.', 'القمة عند ' + (peak / 1e12).toFixed(0) + ' تيراهرتز (فين: تردد القمة يتناسب مع درجة الحرارة). ' + 'سطح الشمس نحو 5800 كلفن، وصفيحة موقد متوهجة بالأحمر نحو 1000 كلفن. المقياس العمودي يتبع القمة، أما المنحنى الكلاسيكي فلا قمة له ولا نهاية.');
    }
    s.addEventListener('input', draw); document.addEventListener('edu-theme', draw); draw();
  });

  /* ---------- the 3D and VR view (loaded only where a page has one) ---------- */
  if (document.querySelector('.q3d-widget')) {
    var sc = document.createElement('script'); sc.type = 'module'; sc.src = ROOT + 'assets/q3d/q3d.js?v=3';
    window.addEventListener('load', function () { document.body.appendChild(sc); });
  }

  /* ---------- questions and the score ---------- */
  /* <div class="quiz" data-id="x" data-answer="1"><p>question</p><ol><li>..</li></ol><p class="quiz__why">..</p></div>
     or data-type="number" data-answer="6.63e-34" data-tol="0.02" (relative). Answers are kept in localStorage. */
  var KEY = 'learn-answers';
  function answers() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
  function remember(id, ok) {
    var a = answers();
    if (ok === null) delete a[id]; else a[id] = ok ? 1 : 0;
    try { localStorage.setItem(KEY, JSON.stringify(a)); } catch (e) {}
    document.dispatchEvent(new Event('learn-score'));
  }
  document.querySelectorAll('.quiz').forEach(function (box, k) {
    var id = box.dataset.id, why = box.querySelector('.quiz__why'), list = box.querySelector('ol, ul');
    var head = el('div', 'quiz__head', L('Question ', 'Запитання ', 'Frage ', 'Question ', 'Pregunta ', 'السؤال ') + (k + 1)), verdict = el('div', 'quiz__verdict'), again = el('button', 'quiz__again', L('Try again', 'Спробувати ще', 'Noch einmal', 'Réessayer', 'Intentar de nuevo', 'حاول مجددًا'));
    box.insertBefore(head, box.firstChild);
    if (why) why.hidden = true;
    var choices = [], input, check;
    if (box.dataset.type === 'number') {
      var row = el('div', 'row'); input = el('input'); input.type = 'text'; input.inputMode = 'decimal'; input.setAttribute('aria-label', L('Your answer', 'Ваша відповідь', 'Deine Antwort', 'Votre réponse', 'Su respuesta', 'إجابتك'));
      check = el('button', 'primary', L('Check', 'Перевірити', 'Prüfen', 'Vérifier', 'Comprobar', 'تحقّق')); row.appendChild(input); row.appendChild(check);
      if (box.dataset.unit) row.appendChild(el('span', 'note', box.dataset.unit));
      box.insertBefore(row, why); input.addEventListener('keydown', function (e) { if (e.key === 'Enter') check.click(); });
    } else if (list) {
      list.classList.add('quiz__choices');
      Array.prototype.forEach.call(list.children, function (li, i) {
        var b = el('button', 'quiz__choice'); b.type = 'button';
        while (li.firstChild) b.appendChild(li.firstChild);
        li.appendChild(b); choices.push(b);
        b.addEventListener('click', function () { show(i === +box.dataset.answer, i, true); });
      });
    }
    box.insertBefore(verdict, why); box.appendChild(again); again.hidden = true;
    function value(t) {
      t = String(t).trim().replace(',', '.').replace(/\s+/g, '').replace(/[x×·]10\^?([+-−]?\d+)/, 'e$1').replace('−', '-');
      return /^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i.test(t) ? parseFloat(t) : NaN;
    }
    if (check) check.addEventListener('click', function () {
      var v = value(input.value), want = parseFloat(box.dataset.answer), tol = parseFloat(box.dataset.tol || '0.01');
      if (isNaN(v)) { verdict.className = 'quiz__verdict err'; verdict.textContent = L('Write a number, such as 0.25 or 6.6e-34.', 'Напишіть число, наприклад 0.25 або 6.6e-34.', 'Schreibe eine Zahl, etwa 0,25 oder 6.6e-34.', 'Écrivez un nombre, par exemple 0,25 ou 6.6e-34.', 'Escriba un número, como 0,25 o 6.6e-34.', 'اكتب عددًا، مثل 0.25 أو 6.6e-34.'); return; }
      show(Math.abs(v - want) <= Math.abs(want) * tol + 1e-300, -1, true);
    });
    function show(ok, picked, save) {
      box.classList.add('quiz--done'); box.classList.toggle('quiz--ok', ok); box.classList.toggle('quiz--no', !ok);
      choices.forEach(function (b, i) {
        b.disabled = true;
        b.classList.toggle('is-right', i === +box.dataset.answer);
        b.classList.toggle('is-wrong', i === picked && !ok);
      });
      if (input) { input.disabled = true; check.disabled = true; }
      verdict.className = 'quiz__verdict ' + (ok ? 'ok' : 'no');
      verdict.textContent = ok ? L('Correct.', 'Правильно.', 'Richtig.', 'Correct.', 'Correcto.', 'صحيح.') : (input ? L('Not quite. The answer is ', 'Не зовсім. Відповідь: ', 'Nicht ganz. Die Antwort ist ', 'Pas tout à fait. La réponse est ', 'No del todo. La respuesta es ', 'ليس تمامًا. الإجابة هي ') + box.dataset.answer + (box.dataset.unit ? ' ' + box.dataset.unit : '') + '.' : L('Not quite.', 'Не зовсім.', 'Nicht ganz.', 'Pas tout à fait.', 'No del todo.', 'ليس تمامًا.'));
      if (why) why.hidden = false;
      again.hidden = false;
      if (save) remember(id, ok);
    }
    again.addEventListener('click', function () {
      box.classList.remove('quiz--done', 'quiz--ok', 'quiz--no'); verdict.textContent = ''; verdict.className = 'quiz__verdict';
      choices.forEach(function (b) { b.disabled = false; b.classList.remove('is-right', 'is-wrong'); });
      if (input) { input.disabled = false; check.disabled = false; input.value = ''; }
      if (why) why.hidden = true; again.hidden = true; remember(id, null);
    });
    var a = answers();
    if (id in a) show(!!a[id], -1, false);
  });

  function tally(ids) {
    var a = answers(), done = 0, right = 0;
    ids.forEach(function (id) { if (id in a) { done++; right += a[id]; } });
    return { done: done, right: right, total: ids.length };
  }
  var Q = window.LEARN_QUIZZES || {}, M = window.LEARN_MODULES || [];
  function moduleIds(pages) { var ids = []; pages.forEach(function (p) { ids = ids.concat(Q[p] || []); }); return ids; }
  function paint() {
    document.querySelectorAll('.score[data-page]').forEach(function (box) {
      var t = tally(Q[box.dataset.page] || []);
      box.textContent = L('Your score on this page: ', 'Ваш результат на цій сторінці: ', 'Deine Punktzahl auf dieser Seite: ', 'Votre score sur cette page : ', 'Su puntuación en esta página: ', 'نتيجتك في هذه الصفحة: ') + t.right + L(' of ', ' з ', ' von ', ' sur ', ' de ', ' من ') + t.total + (t.done < t.total ? L(' (' + (t.total - t.done) + ' not answered yet)', ' (ще без відповіді: ' + (t.total - t.done) + ')', ' (' + (t.total - t.done) + ' noch nicht beantwortet)', ' (' + (t.total - t.done) + ' sans réponse pour l’instant)', ' (' + (t.total - t.done) + ' aún sin responder)', ' (' + (t.total - t.done) + ' لم تُجب عنها بعد)') : '');
    });
    document.querySelectorAll('.side a[data-page]').forEach(function (a) {
      var ids = Q[a.dataset.page]; if (!ids) return;
      var t = tally(ids); a.classList.toggle('is-complete', t.done === t.total && t.right === t.total);
    });
    document.querySelectorAll('.module[data-module]').forEach(function (box) {
      var m = M.filter(function (x) { return x[0] === +box.dataset.module; })[0], out = box.querySelector('[data-score]');
      if (!m || !out) return;
      var t = tally(moduleIds(m[2]));
      out.textContent = t.total ? L('Score ', 'Результат ', 'Punkte ', 'Score ', 'Puntos ', 'النقاط ') + t.right + ' / ' + t.total : '';
    });
    var table = document.querySelector('#progress-table');
    if (table) {
      table.textContent = ''; var all = { right: 0, total: 0, done: 0 };
      M.forEach(function (m) {
        var t = tally(moduleIds(m[2])); if (!t.total) return;
        all.right += t.right; all.total += t.total; all.done += t.done;
        var tr = el('tr'); tr.appendChild(el('td', '', m[0] + '. ' + m[1]));
        var td = el('td'), track = el('div', 'bar__track'), fill = el('div', 'bar__fill');
        fill.style.width = (100 * t.right / t.total) + '%'; track.appendChild(fill); td.appendChild(track); tr.appendChild(td);
        tr.appendChild(el('td', '', t.right + ' / ' + t.total)); table.appendChild(tr);
      });
      var inModules = {}; M.forEach(function (m) { m[2].forEach(function (p) { inModules[p] = 1; }); });
      var rest = Object.keys(Q).filter(function (p) { return !inModules[p]; }), t = tally(moduleIds(rest));
      if (t.total) {
        all.right += t.right; all.total += t.total; all.done += t.done;
        var tr = el('tr'); tr.appendChild(el('td', '', L('Games', 'Ігри', 'Spiele', 'Jeux', 'Juegos', 'الألعاب')));
        var td = el('td'), track = el('div', 'bar__track'), fill = el('div', 'bar__fill');
        fill.style.width = (100 * t.right / t.total) + '%'; track.appendChild(fill); td.appendChild(track); tr.appendChild(td);
        tr.appendChild(el('td', '', t.right + ' / ' + t.total)); table.appendChild(tr);
      }
      var sum = document.querySelector('#progress-total');
      if (sum) sum.textContent = all.total ? L(all.right + ' correct of ' + all.total + ' questions; ' + all.done + ' answered.', 'Правильно ' + all.right + ' з ' + all.total + ' запитань; відповідей: ' + all.done + '.', all.right + ' richtig von ' + all.total + ' Fragen; ' + all.done + ' beantwortet.', all.right + ' justes sur ' + all.total + ' questions ; ' + all.done + ' avec réponse.', all.right + ' correctas de ' + all.total + ' preguntas; ' + all.done + ' respondidas.', all.right + ' صحيحة من ' + all.total + ' سؤالًا؛ ' + all.done + ' أُجيب عنها.') : L('No questions yet.', 'Запитань ще немає.', 'Noch keine Fragen.', 'Pas encore de questions.', 'Aún no hay preguntas.', 'لا أسئلة بعد.');
    }
  }
  document.addEventListener('learn-score', paint);
  paint();
  var reset = document.querySelector('#progress-reset');
  if (reset) reset.addEventListener('click', function () {
    if (!confirm(L('Delete your answers to all questions on this device?', 'Видалити ваші відповіді на всі запитання на цьому пристрої?', 'Deine Antworten auf alle Fragen auf diesem Gerät löschen?', 'Effacer vos réponses à toutes les questions sur cet appareil ?', '¿Borrar sus respuestas a todas las preguntas en este dispositivo?', 'هل تحذف إجاباتك عن كل الأسئلة على هذا الجهاز؟'))) return;
    try { localStorage.removeItem(KEY); } catch (e) {}
    location.reload();
  });

  window.QNativeLearn = { number: number, qubits: qubits, parse: parse, state: state, expectation: expectation, apply: apply, gates: FIXED, rot: rot,
    sample: sample, outcome: outcome, diagram: diagram, el: el, canvas2d: canvas2d, css: css };
})();

// BASIQ programs live in the page (iframes of basiq/?embed): each tells its height
window.addEventListener('message', function (e) {
  if (e.origin !== location.origin || !e.data || typeof e.data.basiqHeight !== 'number') return;
  document.querySelectorAll('.baq-live iframe').forEach(function (f) {
    if (f.contentWindow === e.source) f.style.height = Math.ceil(e.data.basiqHeight) + 2 + 'px';
  });
});
