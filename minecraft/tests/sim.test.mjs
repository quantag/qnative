import test from "node:test";
import assert from "node:assert/strict";
import { Register } from "../behavior_pack/scripts/sim.js";

const near = (a, b, e = 1e-9) => assert.ok(Math.abs(a - b) < e, `${a} != ${b}`);

/** A fixed sequence of "random" numbers. */
const seq = (...v) => { let i = 0; return () => v[i++ % v.length]; };

test("X flips, H makes half and half, H H is the identity", () => {
  const r = new Register(1);
  r.x(0); near(r.p1(0), 1);
  r.reset(); r.h(0); near(r.p1(0), 0.5); assert.equal(r.phaseSign(0), 1);
  r.h(0); near(r.p1(0), 0);
});

test("H Z H turns blue into red: interference", () => {
  const r = new Register(1);
  r.h(0); r.z(0); assert.equal(r.phaseSign(0), -1); r.h(0);
  near(r.p1(0), 1);
});

test("measuring collapses and follows the chances", () => {
  const r = new Register(1);
  r.h(0);
  assert.equal(r.measure(0, seq(0.9)), 0);
  near(r.p1(0), 0);
  let red = 0;
  for (let i = 0; i < 4000; i++) { const s = new Register(1); s.h(0); red += s.measure(0); }
  assert.ok(red > 1800 && red < 2200, `red ${red} of 4000`);
});

test("a Bell pair always agrees", () => {
  for (let i = 0; i < 200; i++) {
    const r = new Register(2);
    r.h(0); r.cx(0, 1);
    assert.equal(r.phaseSign(0), 0, "an entangled qubit has no phase of its own");
    assert.equal(r.measure(0), r.measure(1));
  }
});

test("teleportation moves any state for all four outcomes", () => {
  const angles = [0.3, 1.1, 2.0, 2.9];
  for (const t of angles) for (const z of [false, true]) for (const outs of [[0.1, 0.1], [0.1, 0.9], [0.9, 0.1], [0.9, 0.9]]) {
    const r = new Register(3);
    r.ry(0, t); if (z) r.z(0);
    const secret = new Register(1); secret.ry(0, t); if (z) secret.z(0);
    r.h(1); r.cx(1, 2); r.cx(0, 1); r.h(0);
    const m = r.measure(0, seq(outs[0])), a = r.measure(1, seq(outs[1]));
    if (a) r.x(2);
    if (m) r.z(2);
    const b = r.bloch(2), s = secret.bloch(0);
    near((1 + b[0] * s[0] + b[1] * s[1] + b[2] * s[2]) / 2, 1, 1e-9);
  }
});

test("fidelity and bloch agree on simple states", () => {
  const a = new Register(1); a.h(0);
  const b = new Register(1); b.h(0); b.z(0);
  near(a.fidelity(b), 0);
  assert.deepEqual(a.bloch(0).map((v) => Math.round(v)), [1, 0, 0]);
  const c = new Register(1); c.h(0); c.s(0);
  assert.deepEqual(c.bloch(0).map((v) => Math.round(v)), [0, 1, 0]);
  assert.equal(c.phaseSign(0), 0);
});

test("bad qubit numbers are refused", () => {
  assert.throws(() => new Register(4));
  const r = new Register(2);
  assert.throws(() => r.x(2));
  assert.throws(() => r.cx(1, 1));
});
