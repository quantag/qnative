/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Lab: the geometry of a state as a circuit runs. The state after every gate (core.js trajectory, on the
   simulator of Learn) is shown as amplitudes over the basis states, step by step, or as a path in 3D through the
   three directions in which the state moves most (PCA). Everything is computed in the browser. */
import { THREE, label, rod, widget, player } from './scene.js';
import * as core from './core.js';

const DX = 1.5, DY = 1.1;

function hue(re, im) { return ((Math.atan2(im, re) / (2 * Math.PI)) + 1) % 1; }

function amplitudes(st, tr, rows) {
  st.clear();
  const n = rows.length, top = [];
  const box = new THREE.BoxGeometry(1, 1, 1);
  tr.steps.forEach((s, k) => {
    let best = 0, bp = -1;
    rows.forEach((b, r) => {
      const p = s.re[b] * s.re[b] + s.im[b] * s.im[b];
      if (p > bp) { bp = p; best = r; }
      if (p < 1e-6) return;
      const side = 0.2 + 0.8 * Math.sqrt(p), h = 0.08 + 2.2 * p;
      const m = new THREE.Mesh(box, new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(hue(s.re[b], s.im[b]), 0.75, 0.55), roughness: 0.5 }));
      m.scale.set(side * DX * 0.8, side * DY * 0.8, h);
      m.position.set(k * DX, (r - (n - 1) / 2) * DY, h / 2);
      st.content.add(m);
    });
    top.push([k * DX, (best - (n - 1) / 2) * DY, 0.08 + 2.2 * bp + 0.35]);
  });
  const white = new THREE.MeshBasicMaterial({ color: 0xffffff });
  for (let k = 1; k < top.length; k++) st.content.add(rod(top[k - 1], top[k], 0.045, white));
  if (n <= 32) rows.forEach((b, r) => {
    const s = label('|' + window.QNativeLearn.outcome(b, tr.n) + '⟩', '#cfd6e6', 0.5);
    s.position.set(-2.4 - 0.15 * tr.n, (r - (n - 1) / 2) * DY, 0.2);
    st.content.add(s);
  });
  if (tr.steps.length <= 40) tr.steps.forEach((s, k) => {
    const t = label(s.label, '#8fa0bf', 0.5);
    t.position.set(k * DX, -((n - 1) / 2) * DY - 1.2 - (k % 2) * 0.6, 0);
    st.content.add(t);
  });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry((tr.steps.length) * DX, n * DY), new THREE.MeshBasicMaterial({ color: 0x161d2b }));
  floor.position.set(((tr.steps.length - 1) * DX) / 2, 0, -0.01);
  st.content.add(floor);
  const mark = new THREE.Mesh(new THREE.BoxGeometry(DX * 0.96, n * DY + 0.3, 2.6), new THREE.MeshBasicMaterial({ color: 0x4d8dff, transparent: true, opacity: 0.12, depthWrite: false }));
  st.content.add(mark);
  st.frame([0.1, -1, 0.9]);
  return (k) => { mark.position.set(k * DX, 0, 1.3); };
}

function path(st, tr, pc) {
  st.clear();
  const ext = Math.max(1e-9, ...pc.points.flat().map(Math.abs)), scale = 8 / ext;
  const P = pc.points.map((p) => p.map((x) => x * scale)), m = P.length;
  const ball = new THREE.SphereGeometry(0.28, 18, 12), balls = [];
  P.forEach((p, k) => {
    const c = new THREE.Color().setHSL(0.6 - 0.55 * (k / Math.max(1, m - 1)), 0.8, 0.58);
    const b = new THREE.Mesh(ball, new THREE.MeshStandardMaterial({ color: c, roughness: 0.4 }));
    b.position.set(...p); st.content.add(b); balls.push(b);
    if (k) st.content.add(rod(P[k - 1], p, 0.05, new THREE.MeshStandardMaterial({ color: c, roughness: 0.6 })));
    if (m <= 30) { const t = label(tr.steps[k].label, '#cfd6e6', 0.7); t.position.set(p[0] + 0.45, p[1], p[2] + 0.45); st.content.add(t); }
  });
  const axis = new THREE.MeshBasicMaterial({ color: 0x3a4459 });
  [[9, 0, 0], [0, 9, 0], [0, 0, 9]].forEach((a, i) => {
    st.content.add(rod(a.map((x) => -x), a, 0.02, axis));
    const t = label(`PC${i + 1} ${Math.round(100 * (pc.share[i] || 0))}%`, '#7d89a3', 0.8);
    t.position.set(a[0] * 1.08, a[1] * 1.08, a[2] * 1.08); st.content.add(t);
  });
  st.frame([0.6, -1, 0.5]);
  return (k) => balls.forEach((b, i) => b.scale.setScalar(i === k ? 1.9 : 1));
}

document.querySelectorAll('.gx-widget').forEach((box) => {
  const w = widget(box, 'The state after each gate', ['Amplitudes', 'Path in 3D']);
  let mode = 0, tr = null, mark = () => {}, rows = [];
  const legend = w.Q.el('p', 'note lab3d__legend');
  legend.innerHTML = '<span class="lab3d__phase"></span> colour = phase from 0 to 2π (red 0, green 2π/3, blue 4π/3)';
  box.insertBefore(legend, w.err);
  function step(k) {
    mark(k);
    const s = tr.steps[k], amps = [];
    for (let i = 0; i < s.re.length; i++) { const p = s.re[i] * s.re[i] + s.im[i] * s.im[i]; if (p > 1e-9) amps.push([p, i]); }
    amps.sort((a, b) => b[0] - a[0]);
    const list = amps.slice(0, 4).map(([p, i]) => `|${w.Q.outcome(i, tr.n)}⟩ ${Math.sqrt(p).toFixed(3)} at ${Math.round(((Math.atan2(s.im[i], s.re[i]) * 180) / Math.PI + 360) % 360)}°`);
    w.at.textContent = (k ? `after gate ${k} (${s.label})` : 'before the first gate') + ': ' + list.join(', ') + (amps.length > 4 ? ` and ${amps.length - 4} more` : '');
  }
  const play = player(w, step, 400);
  function render() {
    play.stop(); w.err.textContent = '';
    w.btns.forEach((b, i) => b.classList.toggle('primary', i === mode));
    legend.hidden = mode !== 0;
    try {
      tr = core.trajectory(w.ta.value, w.Q);
      rows = core.layers(tr, 64);
      const size = 1 << tr.n, some = rows.length < size ? ` (the ${rows.length} of ${size} that get most probability)` : '';
      if (mode === 0) {
        mark = amplitudes(w.st, tr, rows);
        w.info.textContent = `${tr.n} qubits, ${tr.steps.length - 1} gates. Each column is the state after one gate, each row a basis state${some}; ` +
          'height and size show the probability, colour the phase. The white line follows the most likely basis state. In a basis state the last digit is qubit 0. Drag to turn, scroll to zoom.';
      } else {
        const pc = core.pca(tr);
        mark = path(w.st, tr, pc);
        const kept = Math.round(100 * pc.share.reduce((a, b) => a + b, 0));
        w.info.textContent = `Each point is the whole state after one gate (${2 * size} real numbers), placed in 3D along the three directions in which this circuit moves the state most ` +
          `(principal components; they hold ${kept}% of the movement). Close points are close states; a gate that changes nothing leaves the point where it was. Colour runs from blue at the start to red at the end.`;
      }
      w.slider.max = tr.steps.length - 1; w.slider.value = tr.steps.length - 1; step(tr.steps.length - 1);
    } catch (e) { w.err.textContent = e.message; }
  }
  w.btns.forEach((b, i) => b.addEventListener('click', () => { mode = i; render(); }));
  w.ta.addEventListener('change', render);
  render();
});
