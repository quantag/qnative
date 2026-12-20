// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
// Tests of lab/src/assets/views/core.js against the simulator of Learn (learn/src/assets/learn.js):
//   node lab/tests/test_views.mjs
// The measurement pattern of each circuit, run with every result 0, must give the circuit's own state.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import * as core from '../src/assets/views/core.js';

const root = fileURLToPath(new URL('../../', import.meta.url));
const nothing = { querySelector: () => null, querySelectorAll: () => [], addEventListener() {}, documentElement: { dataset: {} } };
const ctx = { document: nothing, window: { addEventListener() {} }, localStorage: { getItem: () => null }, console, Math, Float64Array };
ctx.window.document = nothing;
vm.runInNewContext(readFileSync(root + 'learn/src/assets/learn.js', 'utf8').replace('window.QNativeLearn =', 'globalThis.QNativeLearn = window.QNativeLearn ='), ctx);
const Q = ctx.QNativeLearn;
assert.ok(Q && Q.parse, 'learn.js did not load');

const catalog = JSON.parse(readFileSync(root + 'lab/src/catalog.json', 'utf8'));
const circuits = {
  'h': 'h 0', 'x': 'x 0', 'y': 'y 0', 'z': 'z 0; h 0', 's t': 'h 0; s 0; t 0; h 0', 'sdg tdg sx': 'h 0; sdg 0; tdg 0; sx 0',
  'rx ry rz': 'rx 0 0.3; ry 0 1.1; rz 0 -0.7; ry 0 pi/3', 'bell': 'h 0; cx 0 1', 'ghz': 'h 0; cx 0 1; cx 1 2',
  'cz twice': 'h 0; h 1; cz 0 1; cz 0 1; ry 1 0.4', 'swap': 'ry 0 0.8; rx 1 0.2; swap 0 1', 'ccx': 'h 0; h 1; ccx 0 1 2',
  'ccx 2': 'ry 0 0.7; rx 1 1.9; h 2; t 2; ccx 2 0 1', 'qft': 'x 0; ry 1 0.5; qft 0-2', 'iqft': 'h 0-2; t 1; iqft 0-2',
  'wide': 'h 0-4; cx 0 4; rz 4 0.25; cx 1 3; ry 2 0.9; cz 2 4',
};
catalog.algorithms.forEach((a) => { if (a.circuit) circuits['catalog ' + a.id] = a.circuit; });

let checked = 0;
for (const [name, text] of Object.entries(circuits)) {
  const pat = core.pattern(text, Q), want = Q.state(Q.parse(text));
  assert.equal(pat.outputs.length, pat.n, name);
  assert.equal(pat.order.length + pat.n, pat.nodes.length, name + ': every node but the outputs is measured once');
  pat.nodes.forEach((v) => assert.equal(v.out, v.angle === null, name + ': outputs are not measured'));
  const got = core.runPattern(pat, 22);
  assert.ok(got, name + ': too big to check');
  const f = core.fidelity(want, got);
  assert.ok(Math.abs(f - 1) < 1e-9, `${name}: the pattern gives fidelity ${f}`);
  checked++;
}
// a wrong angle must be caught (the check is not vacuous)
{
  const pat = core.pattern('h 0; t 0; h 0', Q);
  const v = pat.nodes.find((x) => x.angle !== null && !core.isPauli(x.angle));
  v.angle = -v.angle;
  assert.ok(core.fidelity(Q.state(Q.parse('h 0; t 0; h 0')), core.runPattern(pat)) < 0.99, 'a flipped angle went unnoticed');
}
// J(0) J(0) pairs are dropped: h 0; h 0 is the identity, a bare input that is the output
assert.equal(core.pattern('h 0; h 0', Q).nodes.length, 2, 'h h: prep H + H + H leave one J: input and output');
assert.equal(core.pattern('h 0', Q).nodes.length, 1, 'h on |0>: the input |+> is already the answer');

// the state along the circuit
{
  const tr = core.trajectory('h 0; cx 0 1; rz 1 pi/4', Q);
  assert.deepEqual(tr.steps.map((s) => s.label), ['start', 'h 0', 'cx 0 1', 'rz 1 π/4']);
  const last = tr.steps[3], want = Q.state(Q.parse('h 0; cx 0 1; rz 1 pi/4'));
  assert.ok(Math.abs(core.fidelity(last, want) - 1) < 1e-12);
  assert.deepEqual(core.layers(tr), [0, 1, 2, 3]);
  const big = core.trajectory('h 0-7', Q);
  assert.equal(core.layers(big, 64).length, 64);
  const p = core.pca(tr);
  assert.equal(p.points.length, 4);
  assert.ok(p.share.reduce((s, x) => s + x, 0) <= 1 + 1e-9);
  // PCA keeps distances when the states span at most 3 directions
  const d = (u, v) => Math.hypot(...u.map((x, i) => x - v[i]));
  const vec = (s) => [...s.re, ...s.im];
  const flat = core.trajectory('ry 0 0.5; ry 0 0.5; ry 0 0.5', Q), fp = core.pca(flat);
  assert.ok(Math.abs(d(fp.points[0], fp.points[3]) - d(vec(flat.steps[0]), vec(flat.steps[3]))) < 1e-6, 'pca distance');
  assert.throws(() => core.trajectory('h 0; '.repeat(500), Q), /up to/);
}
assert.equal(core.angleText(Math.PI / 4), 'π/4');
assert.equal(core.angleText(-Math.PI / 2), '-π/2');
assert.equal(core.angleText(Math.PI), 'π');
console.log(`ok: ${checked} circuits as measurement patterns, state paths`);
