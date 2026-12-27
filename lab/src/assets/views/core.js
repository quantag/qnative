/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Lab: the computations behind the MBQC and state-geometry views. No DOM and no drawing here, so the same
   code runs in the page and in the tests (lab/tests). Q is window.QNativeLearn: the circuit is read by its parser and
   run by its simulator, so a circuit means the same in Lab as in Learn. Everything runs in the browser. */

const PI = Math.PI;
const EPS = 1e-12;
/* the page's language (<html lang>), English outside a browser; L(en, uk, de, fr, es, ar) picks the text */
const LANG = (typeof document !== 'undefined' && document.documentElement.lang) || 'en';
export function L(en, uk, de, fr, es, ar) { const v = { uk, de, fr, es, ar }[LANG]; return v === undefined ? en : v; }

/* ---------- a circuit as a measurement pattern on a graph state ----------
   Every gate is written with two primitives: J(a) = H·RZ(a) on one qubit and CZ on two. J(a) is one measurement:
   the qubit's current node is entangled with a new node and measured in the XY plane at angle -a; the new node
   carries the state on. CZ is an edge between the current nodes of two qubits. The first nodes are the inputs, the
   last ones the outputs; the order of the measurements is the order of the J's. */

/* the angle of a rotation matrix as the simulator stores it (learn.js rot) */
function angleOf(op) {
  const m = op.m;
  if (op.g === 'rz') return 2 * Math.atan2(-m[0][1], m[0][0]);
  if (op.g === 'rx') return 2 * Math.atan2(-m[1][1], m[0][0]);
  if (op.g === 'ry') return 2 * Math.atan2(m[2][0], m[0][0]);
  if (op.g === 'p') return Math.atan2(m[3][1], m[3][0]);
  return 0;
}

/* the circuit as J and CZ: [{j: qubit, a}, {cz: [a, b]}] (equal to the circuit up to a global phase) */
export function primitives(circuit) {
  const out = [];
  const J = (q, a) => out.push({ j: q, a });
  const H = (q) => J(q, 0);
  const RZ = (q, a) => { J(q, a); J(q, 0); };
  const RX = (q, a) => { J(q, 0); J(q, a); };
  const CZ = (a, b) => out.push({ cz: [a, b] });
  const CX = (c, t) => { H(t); CZ(c, t); H(t); };
  const one = { h: (q) => H(q), x: (q) => RX(q, PI), y: (q) => { RZ(q, PI); RX(q, PI); }, z: (q) => RZ(q, PI),
    s: (q) => RZ(q, PI / 2), sdg: (q) => RZ(q, -PI / 2), t: (q) => RZ(q, PI / 4), tdg: (q) => RZ(q, -PI / 4),
    sx: (q) => RX(q, PI / 2) };
  circuit.ops.forEach((op) => {
    if (op.swap) { const [a, b] = op.swap; CX(a, b); CX(b, a); CX(a, b); return; }
    const t = op.t, c = op.c;
    if (!c.length) {
      if (one[op.g]) one[op.g](t);
      else if (op.g === 'rz') RZ(t, angleOf(op));
      else if (op.g === 'rx') RX(t, angleOf(op));
      else if (op.g === 'ry') { const a = angleOf(op); RZ(t, -PI / 2); RX(t, a); RZ(t, PI / 2); }
      else throw new Error('"' + op.g + L('" has no measurement pattern here', '" тут не має шаблону вимірювань', '" hat hier kein Messmuster', '" n’a pas ici de motif de mesures', '" no tiene aquí un patrón de mediciones', '" ليس له هنا نمط قياسات'));
    } else if (c.length === 1 && op.g === 'z') CZ(c[0], t);
    else if (c.length === 1 && op.g === 'x') CX(c[0], t);
    else if (c.length === 1 && op.g === 'p') {                  // controlled phase (inside qft)
      const f = angleOf(op);
      RZ(t, f / 2); CX(c[0], t); RZ(t, -f / 2); CX(c[0], t); RZ(c[0], f / 2);
    } else if (c.length === 2 && op.g === 'x') {               // Toffoli with 6 CX and T gates
      const [a, b] = c;
      H(t); CX(b, t); RZ(t, -PI / 4); CX(a, t); RZ(t, PI / 4); CX(b, t); RZ(t, -PI / 4); CX(a, t);
      RZ(b, PI / 4); RZ(t, PI / 4); H(t); CX(a, b); RZ(a, PI / 4); RZ(b, -PI / 4); CX(a, b);
    } else throw new Error(L('a controlled "', 'керований "', 'ein kontrolliertes "', 'un "', 'un "', 'البوابة "') + op.g + L('" has no measurement pattern here', '" тут не має шаблону вимірювань', '" hat hier kein Messmuster', '" contrôlé n’a pas ici de motif de mesures', '" controlado no tiene aquí un patrón de mediciones', '" المتحكَّم بها ليس لها هنا نمط قياسات'));
  });
  return out;
}

/* J(0)·J(0) = H·H = 1: such pairs are dropped (repeatedly), as a compiler of patterns would */
export function simplify(list, n) {
  const keep = list.map(() => true), stack = Array.from({ length: n }, () => []);
  const near = (a) => Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) < 1e-12;
  list.forEach((p, i) => {
    if (p.cz) { stack[p.cz[0]].push(i); stack[p.cz[1]].push(i); return; }
    const s = stack[p.j], top = s[s.length - 1];
    if (near(p.a) && top !== undefined && list[top].j !== undefined && near(list[top].a)) { keep[top] = keep[i] = false; s.pop(); } else s.push(i);
  });
  return list.filter((_, i) => keep[i]);
}

/* text -> {n, nodes, edges, order, outputs}
   node: {id, q, col, kind: 'input' | 'inner', angle (measured at, radians) | null, out, step (place in the order)}
   edge: {a, b, kind: 'wire' | 'cz'} */
export function pattern(text, Q) {
  const circuit = Q.parse(text), n = circuit.n;
  // the inputs of a pattern are |+>: one H on each qubit first makes them |0>, as in the circuit
  const prims = simplify(Array.from({ length: n }, (_, q) => ({ j: q, a: 0 })).concat(primitives(circuit)), n);
  const nodes = [], edges = new Map(), order = [], cur = [];
  const node = (q, col, kind) => { const v = { id: nodes.length, q, col, kind, angle: null, out: false, step: -1 }; nodes.push(v); return v; };
  const edge = (a, b, kind) => {
    const k = Math.min(a, b) + '-' + Math.max(a, b);
    if (edges.has(k)) edges.delete(k); else edges.set(k, { a: Math.min(a, b), b: Math.max(a, b), kind });   // CZ·CZ = 1
  };
  for (let q = 0; q < n; q++) cur.push(node(q, 0, 'input'));
  prims.forEach((p) => {
    if (p.cz) { edge(cur[p.cz[0]].id, cur[p.cz[1]].id, 'cz'); return; }
    const old = cur[p.j], v = node(p.j, old.col + 1, 'inner');
    edge(old.id, v.id, 'wire');
    old.angle = -p.a; old.step = order.length; order.push(old.id);
    cur[p.j] = v;
  });
  cur.forEach((v) => { v.out = true; });
  return { n, nodes, edges: [...edges.values()], order, outputs: cur.map((v) => v.id), primitives: prims.length };
}

/* a measurement angle that is a multiple of pi/2 is a Pauli measurement: it needs no earlier results */
export function isPauli(a) { const k = a / (PI / 2); return Math.abs(k - Math.round(k)) < 1e-9; }

/* The pattern run on a state vector with every measurement result taken as 0 (no corrections needed): the state left
   on the outputs, qubit q of the circuit on output q. Nodes are made only when needed, so few are alive at once.
   null when more than `limit` nodes would be alive at once. */
export function runPattern(pat, limit = 20) {
  const adj = pat.nodes.map(() => []);
  pat.edges.forEach((e) => { adj[e.a].push(e.b); adj[e.b].push(e.a); });
  let live = [], re = new Float64Array([1]), im = new Float64Array([0]);
  const alive = new Map(), dead = new Set();
  function make(v) {
    if (alive.has(v)) return true;
    if (live.length >= limit) return false;
    const size = re.length, R = Math.SQRT1_2, nr = new Float64Array(2 * size), ni = new Float64Array(2 * size);
    for (let i = 0; i < size; i++) { nr[i] = nr[i + size] = re[i] * R; ni[i] = ni[i + size] = im[i] * R; }
    re = nr; im = ni;
    const bit = live.length;
    live.push(v); alive.set(v, bit);
    adj[v].forEach((w) => {                                    // CZ with the neighbours that already exist
      if (!alive.has(w)) return;
      const m = (1 << bit) | (1 << alive.get(w));
      for (let i = 0; i < re.length; i++) if ((i & m) === m) { re[i] = -re[i]; im[i] = -im[i]; }
    });
    return true;
  }
  function measure(v, angle) {                                 // project onto (|0> + e^{i angle}|1>)/sqrt2, drop the qubit
    const b = alive.get(v), size = re.length >> 1, c = Math.cos(angle), s = -Math.sin(angle), R = Math.SQRT1_2;
    const nr = new Float64Array(size), ni = new Float64Array(size), low = (1 << b) - 1;
    for (let k = 0; k < size; k++) {
      const i0 = ((k & ~low) << 1) | (k & low), i1 = i0 | (1 << b);
      nr[k] = R * (re[i0] + c * re[i1] - s * im[i1]);
      ni[k] = R * (im[i0] + c * im[i1] + s * re[i1]);
    }
    re = nr; im = ni;
    live.splice(b, 1); alive.delete(v); dead.add(v);
    live.forEach((u, i) => alive.set(u, i));
  }
  for (const v of pat.order) {
    if (!make(v)) return null;
    for (const w of adj[v]) if (!dead.has(w) && !make(w)) return null;
    measure(v, pat.nodes[v].angle);
  }
  for (const v of pat.outputs) if (!make(v)) return null;
  const n = pat.outputs.length, size = 1 << n, or = new Float64Array(size), oi = new Float64Array(size);
  const bits = pat.outputs.map((v) => alive.get(v));
  let norm = 0;
  for (let i = 0; i < re.length; i++) norm += re[i] * re[i] + im[i] * im[i];
  norm = Math.sqrt(norm) || 1;
  for (let i = 0; i < re.length; i++) {
    let k = 0;
    bits.forEach((b, q) => { if (i & (1 << b)) k |= 1 << q; });
    or[k] += re[i] / norm; oi[k] += im[i] / norm;
  }
  return { n, re: or, im: oi };
}

/* |<a|b>|^2 */
export function fidelity(a, b) {
  let r = 0, i = 0;
  for (let k = 0; k < a.re.length; k++) { r += a.re[k] * b.re[k] + a.im[k] * b.im[k]; i += a.re[k] * b.im[k] - a.im[k] * b.re[k]; }
  return r * r + i * i;
}

/* ---------- the state as the circuit runs ---------- */

function fmt(a) {
  const k = a / PI;
  for (const d of [1, 2, 3, 4, 6, 8]) {
    const m = k * d;
    if (Math.abs(m - Math.round(m)) < 1e-9 && Math.round(m) !== 0) {
      const r = Math.round(m), num = r === 1 ? '' : r === -1 ? '-' : r;
      return num + 'π' + (d === 1 ? '' : '/' + d);
    }
  }
  return Math.abs(a) < 1e-12 ? '0' : a.toFixed(3);
}
export { fmt as angleText };

function label(op) {
  if (op.swap) return 'swap ' + op.swap.join(' ');
  const name = op.c.length === 2 ? 'ccx' : op.c.length === 1 ? (op.g === 'p' ? 'cp' : 'c' + op.g) : op.g;
  const ang = ['rx', 'ry', 'rz'].includes(op.g) || op.g === 'p' ? ' ' + fmt(angleOf(op)) : '';
  return name + ' ' + op.c.concat([op.t]).join(' ') + ang;
}

/* text -> {n, steps: [{label, re, im}]}: the state before the first gate and after each gate */
export function trajectory(text, Q, maxSteps = 400) {
  const c = Q.parse(text), size = 1 << c.n;
  if (c.ops.length + 1 > maxSteps) throw new Error(L('This view follows up to ' + (maxSteps - 1) + ' gates; the circuit has ' + c.ops.length, 'Цей вигляд показує до ' + (maxSteps - 1) + ' гейтів; у схемі їх ' + c.ops.length, 'Diese Ansicht folgt bis zu ' + (maxSteps - 1) + ' Gattern; der Schaltkreis hat ' + c.ops.length, 'Cette vue suit au plus ' + (maxSteps - 1) + ' portes ; le circuit en a ' + c.ops.length, 'Esta vista sigue hasta ' + (maxSteps - 1) + ' puertas; el circuito tiene ' + c.ops.length, 'يتتبع هذا العرض حتى ' + (maxSteps - 1) + ' بوابة؛ وفي الدارة ' + c.ops.length));
  const re = new Float64Array(size), im = new Float64Array(size);
  re[0] = 1;
  const steps = [{ label: L('start', 'початок', 'Start', 'début', 'inicio', 'البداية'), re: re.slice(), im: im.slice() }];
  c.ops.forEach((op) => { Q.apply(re, im, op); steps.push({ label: label(op), re: re.slice(), im: im.slice() }); });
  return { n: c.n, steps };
}

/* the basis states to draw: all of them up to `max`, else the `max` that reach the largest probability */
export function layers(tr, max = 64) {
  const size = 1 << tr.n, peak = new Float64Array(size);
  tr.steps.forEach((s) => { for (let i = 0; i < size; i++) peak[i] = Math.max(peak[i], s.re[i] * s.re[i] + s.im[i] * s.im[i]); });
  const all = [...Array(size).keys()];
  if (size <= max) return all;
  return all.sort((a, b) => peak[b] - peak[a]).slice(0, max).sort((a, b) => a - b);
}

/* PCA of the states (as real vectors re ++ im): the 3 directions in which the state moves most.
   {points: [[x, y, z]], share: [fraction of the movement along each]} */
export function pca(tr, dims = 3) {
  const m = tr.steps.length, size = tr.steps[0].re.length;
  const X = tr.steps.map((s) => { const v = new Float64Array(2 * size); v.set(s.re, 0); v.set(s.im, size); return v; });
  const mean = new Float64Array(2 * size);
  X.forEach((v) => v.forEach((x, i) => { mean[i] += x / m; }));
  X.forEach((v) => v.forEach((x, i) => { v[i] = x - mean[i]; }));
  const G = Array.from({ length: m }, () => new Float64Array(m));          // Gram matrix of the centred states
  for (let a = 0; a < m; a++) for (let b = a; b < m; b++) {
    let d = 0; const u = X[a], w = X[b];
    for (let i = 0; i < u.length; i++) d += u[i] * w[i];
    G[a][b] = G[b][a] = d;
  }
  let total = 0;
  for (let a = 0; a < m; a++) total += G[a][a];
  const points = Array.from({ length: m }, () => [0, 0, 0]), share = [];
  for (let k = 0; k < dims; k++) {                                         // power iteration with deflation
    let v = new Float64Array(m).map((_, i) => Math.sin(i * 1.7 + k + 1)), lam = 0;
    for (let it = 0; it < 300; it++) {
      const w = new Float64Array(m);
      for (let a = 0; a < m; a++) { let s = 0; for (let b = 0; b < m; b++) s += G[a][b] * v[b]; w[a] = s; }
      const norm = Math.hypot(...w);
      if (norm < EPS) { lam = 0; break; }
      lam = norm; v = w.map((x) => x / norm);
    }
    share.push(total > EPS ? lam / total : 0);
    if (lam < EPS) break;
    const scale = Math.sqrt(lam);
    for (let a = 0; a < m; a++) points[a][k] = v[a] * scale;
    for (let a = 0; a < m; a++) for (let b = 0; b < m; b++) G[a][b] -= lam * v[a] * v[b];
  }
  return { points, share };
}
