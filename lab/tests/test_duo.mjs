// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
// Tests of the two-player teleportation (lab/src/assets/views/duo-core.js):  node lab/tests/test_duo.mjs
import assert from 'node:assert/strict';
import * as duo from '../src/assets/views/duo-core.js';
import { Q } from './learn.mjs';

// keys
const key = duo.newKey();
assert.match(key, /^[0-9A-HJKMNP-TV-Z]{8}$/);
assert.equal(duo.parseKey(duo.formatKey(key).toLowerCase()), key);
assert.equal(duo.parseKey('k7qx-4m2p'), 'K7QX4M2P');
assert.equal(duo.parseKey('O1IL-0000'), '0111' + '0000');
assert.throws(() => duo.parseKey('K7QX-4M2'), /8 letters/);
assert.throws(() => duo.parseKey('K7QX-4M2U'), /8 letters/);
assert.notEqual(duo.newKey(), duo.newKey());

// a state: Bob decodes what Alice sent, with her bits and the same key
const k2 = 'K7QX4M2P', other = 'K7QX4M2Q';
let wrong = 0;
const seen = [0, 1, 2, 3].map(() => [0, 0, 0, 0]);
for (let n = 1; n <= 400; n++) for (let s = 0; s < 4; s++) {
  const [m0, m1] = duo.sendState(k2, n, s);
  assert.equal(duo.stateFrom(k2, n, m0, m1), s);
  if (duo.stateFrom(other, n, m0, m1) !== s) wrong++;
  seen[s][2 * m0 + m1]++;
}
// the bits alone say nothing: for every state each pair of bits comes about 1/4 of the time
seen.forEach((c) => c.forEach((k) => assert.ok(k > 70 && k < 130, 'bits not uniform: ' + c)));
assert.ok(wrong > 1000, 'another key must not decode: ' + wrong);

// the protocol on the simulator: after the correction (X if m1, Z if m0) Bob holds Alice's state; before it he does not always
let differ = 0;
for (let s = 0; s < 4; s++) for (let m0 = 0; m0 < 2; m0++) for (let m1 = 0; m1 < 2; m1++) {
  const want = duo.blochOf(s), r = duo.protocol(Q, s, m0, m1, m1, m0);
  r.after.forEach((v, i) => assert.ok(Math.abs(v - want[i]) < 1e-9, `state ${s} bits ${m0}${m1}: ${r.after}`));
  if (r.before.some((v, i) => Math.abs(v - want[i]) > 1e-6)) differ++;
  for (let x = 0; x < 2; x++) for (let z = 0; z < 2; z++) if (x !== m1 || z !== m0) {
    const bad = duo.protocol(Q, s, m0, m1, x, z).after;
    // a wrong correction leaves a Pauli error; for these four states X or Z alone can leave a state unchanged
    if ((x !== m1 && s >= 2) || (z !== m0 && s < 2)) continue;
    assert.ok(bad.some((v, i) => Math.abs(v - want[i]) > 1e-6), `wrong correction ${x}${z} unnoticed for state ${s}`);
  }
}
assert.ok(differ >= 8, 'before the correction Bob\'s qubit must often differ');

// a word
for (let n = 1; n <= 20; n++) {
  const said = duo.sendWord(k2, n, 'Hi QNat!');
  assert.match(said, /^([0-9A-F]{4} ){7}[0-9A-F]{4}$/);
  const got = duo.receiveWord(k2, n, said);
  assert.equal(got.text, 'Hi QNat!');
  assert.notEqual(got.raw, 'Hi QNat!');
  assert.notEqual(duo.receiveWord(other, n, said).text, 'Hi QNat!');
  assert.notEqual(duo.receiveWord(k2, n + 1, said).text, 'Hi QNat!');
}
assert.equal(duo.receiveWord(k2, 3, duo.sendWord(k2, 3, 'A').toLowerCase()).text, 'A');
assert.throws(() => duo.sendWord(k2, 1, 'too long word'), /Up to/);
assert.throws(() => duo.sendWord(k2, 1, 'Ж'), /Latin/);
assert.throws(() => duo.receiveWord(k2, 1, 'ABC'), /4 hex/);
console.log('ok: keys, states, the protocol on the simulator, words');
