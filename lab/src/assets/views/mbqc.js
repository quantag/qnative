/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Lab: a circuit as measurement-based computing (MBQC) in 3D. The circuit becomes a graph state and a list
   of one-qubit measurements (core.js pattern); time runs upwards, the qubits of the circuit stand on a circle.
   Everything is computed in the browser, and the pattern is checked there against the circuit's own state. */
import { THREE, label, rod, widget, player } from './scene.js';
import * as core from './core.js';

const many = (k, one, more) => `${k} ${k === 1 ? one : more}`;
const COLOR = { input: 0x8aa0c8, pauli: 0x4d8dff, other: 0xff9f43, output: 0x3ddc97, wire: 0x55607a, cz: 0xb48cff };

function place(pat) {
  const n = pat.n, r = Math.max(2.6, n * 0.75);
  return pat.nodes.map((v) => {
    const z = v.col * 1.3;
    if (n <= 2) return [(v.q - (n - 1) / 2) * 3.2, 0, z];
    const a = (2 * Math.PI * v.q) / n - Math.PI / 2;
    return [r * Math.cos(a), r * Math.sin(a), z];
  });
}

function draw(st, pat) {
  st.clear();
  const pos = place(pat), meshes = [];
  const ball = new THREE.SphereGeometry(0.32, 20, 14);
  pat.nodes.forEach((v, i) => {
    const kind = v.out ? 'output' : v.kind === 'input' && v.angle === null ? 'input' : core.isPauli(v.angle) ? (v.kind === 'input' ? 'input' : 'pauli') : 'other';
    const m = new THREE.Mesh(ball, new THREE.MeshStandardMaterial({ color: COLOR[kind], roughness: 0.4, metalness: 0.1, transparent: true }));
    m.position.set(...pos[i]);
    st.content.add(m); meshes.push(m);
  });
  const wire = new THREE.MeshStandardMaterial({ color: COLOR.wire, roughness: 0.8 });
  const cz = new THREE.MeshStandardMaterial({ color: COLOR.cz, roughness: 0.5, emissive: 0x2a1650 });
  pat.edges.forEach((e) => st.content.add(rod(pos[e.a], pos[e.b], e.kind === 'cz' ? 0.07 : 0.05, e.kind === 'cz' ? cz : wire)));
  const few = pat.nodes.length <= 160;
  pat.nodes.forEach((v, i) => {
    if (v.angle !== null && (few || !core.isPauli(v.angle)) && Math.abs(v.angle) > 1e-12) {
      const s = label(core.angleText(v.angle), core.isPauli(v.angle) ? '#9fc0ff' : '#ffc285', 0.5);
      s.position.set(pos[i][0] + 0.55, pos[i][1], pos[i][2] + 0.45);
      st.content.add(s);
    }
  });
  for (let q = 0; q < pat.n; q++) {
    const s = label('q' + q, '#cfd6e6', 0.6), p = pos[q];
    s.position.set(p[0] * 1.18, p[1] * 1.18, p[2] - 0.9);
    st.content.add(s);
  }
  st.frame(pat.n <= 2 ? [0.1, -1, 0.35] : [0.35, -1, 0.55]);
  return meshes;
}

document.querySelectorAll('.mbqc-widget').forEach((box) => {
  const w = widget(box, 'The circuit as a measurement pattern on a graph state', ['Draw']);
  w.btns[0].classList.add('primary');
  let pat = null, meshes = [], shown = 0;
  function step(k) {
    shown = k;
    meshes.forEach((m, i) => { m.material.opacity = 1; m.scale.setScalar(1); m.material.emissive && m.material.emissive.setHex(0); });
    for (let s = 0; s < k; s++) meshes[pat.order[s]].material.opacity = 0.22;
    if (k === 0) w.at.textContent = `0 of ${pat.order.length} measured`;
    else {
      const v = pat.nodes[pat.order[k - 1]];
      meshes[v.id].material.opacity = 1;
      meshes[v.id].material.emissive.setHex(0x666666);
      w.at.textContent = `${k} of ${pat.order.length} measured: qubit ${v.q} of the circuit, at angle ${core.angleText(v.angle)}`;
    }
    if (k === pat.order.length && k) w.at.textContent += '. The state is now on the outputs (green)';
  }
  const play = player(w, step, 450);
  w.st.onFrame((t) => {
    if (!pat || !shown) return;
    const m = meshes[pat.order[shown - 1]];
    if (m) m.scale.setScalar(1.25 + 0.25 * Math.sin(t / 160));
  });
  function render() {
    play.stop(); w.err.textContent = '';
    try {
      pat = core.pattern(w.ta.value, w.Q);
      meshes = draw(w.st, pat);
      w.slider.max = pat.order.length; w.slider.value = 0; step(0);
      const cz = pat.edges.filter((e) => e.kind === 'cz').length, other = pat.order.filter((v) => !core.isPauli(pat.nodes[v].angle)).length;
      const got = core.runPattern(pat), want = w.Q.state(w.Q.parse(w.ta.value));
      const check = got ? `Checked in your browser: with every result 0 the pattern leaves exactly the circuit's state on the outputs (fidelity ${core.fidelity(want, got).toFixed(6)}).`
        : 'The pattern is too large to check in the browser (more than 20 qubits alive at once).';
      w.info.textContent = `A graph state of ${pat.nodes.length} qubits: ${many(pat.n, 'input', 'inputs')} (grey), ${pat.order.length} measured, ${many(pat.n, 'output', 'outputs')} (green); ` +
        `${many(pat.edges.length - cz, 'edge carries', 'edges carry')} the qubits upwards, ${many(cz, 'edge', 'edges')} (violet) between qubits make the entanglement. ` +
        `${many(pat.order.length - other, 'measurement is', 'measurements are')} Pauli (blue: the angle is a multiple of π/2): they need no earlier results and can all be made at once. ` +
        (other ? `${many(other, 'measurement is', 'measurements are')} at other angles (orange): the sign of each depends on earlier results. ` : 'None needs earlier results. ') + `${check} ` +
        'Drag to turn, scroll to zoom; Play shows the order of the measurements.';
    } catch (e) { w.err.textContent = e.message; }
  }
  w.btns[0].addEventListener('click', render);
  w.ta.addEventListener('change', render);
  render();
});
