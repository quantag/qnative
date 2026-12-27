/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Learn: the 3D and VR view of a circuit (the Quantag q3d viewer, three.js with WebXR). A circuit of the
   book is shown twice: on a line of qubits as written, and compiled by QNative for the 156 qubits of ibm_fez, on
   the device's heavy-hex lattice. Time runs upwards; with a VR headset the scene can be entered (button "Enter VR").
   Everything is local: three.js, the compiler (libqarm.wasm) and a calibration snapshot of ibm_fez. */
import * as THREE from './three.module.js';
import { OrbitControls } from './OrbitControls.js';
import { VRButton } from './VRButton.js';
import * as gateLib from './gate_lib_default.js';
import { renderQPU } from './render_default.js';

const Q = window.QNativeLearn;
const ROT = { rx: 1, ry: 1, rz: 1 };

/* layers: each gate as early as its qubits allow; t from 1 */
function schedule(gates) {
  const free = {};
  return gates.map((g) => {
    const t = Math.max(0, ...g.qargs.map((q) => free[q] || 0)) + 1;
    g.qargs.forEach((q) => { free[q] = t; });
    return { ...g, t };
  });
}

/* the circuit as written: qubits on a line */
function logical(text) {
  const c = Q.parse(text), gates = [];
  String(text).toLowerCase().split(/[;\n]/).forEach((st) => {
    const w = st.trim().split(/[\s,]+/).filter(Boolean);
    if (!w.length) return;
    const name = w[0] === 'cnot' ? 'cx' : w[0] === 'toffoli' ? 'ccx' : w[0];
    if (['cx', 'cz', 'swap', 'ccx'].includes(name)) gates.push({ name, qargs: w.slice(1).map((x) => Q.qubits(x)[0]) });
    else if (name === 'qft' || name === 'iqft') gates.push({ name, qargs: Q.qubits(w[1]) });
    else Q.qubits(w[1]).forEach((q) => gates.push({ name, qargs: [q] }));
  });
  const nodes = Array.from({ length: c.n }, (_, i) => ({ id: i, x: (i - (c.n - 1) / 2) * 4, y: 0 }));
  const edges = nodes.slice(1).map((n) => ({ source: n.id - 1, target: n.id }));
  return { hardware: { nodes, edges }, circuit: { gates: schedule(gates) }, stats: stats(gates) };
}

/* Heron r2 (156 qubits): rows of 16 qubits, ids 20r .. 20r + 15, joined by 4 qubits 20r + 16 .. 20r + 19 */
function heavyHex(conf) {
  const n = conf.n_qubits, adj = {};
  conf.coupling_map.forEach(([a, b]) => { (adj[a] ||= new Set()).add(b); (adj[b] ||= new Set()).add(a); });
  const pos = {};
  for (let q = 0; q < n; q++) if (q % 20 < 16) pos[q] = [q % 20, Math.floor(q / 20) * 2];
  for (let q = 0; q < n; q++) if (q % 20 >= 16) {
    const up = [...(adj[q] || [])].filter((p) => pos[p] && p < q)[0];
    pos[q] = up !== undefined ? [pos[up][0], pos[up][1] + 1] : [q % 20, Math.floor(q / 20) * 2 + 1];
  }
  const rows = Math.max(...Object.values(pos).map((p) => p[1]));
  const nodes = Object.keys(pos).map((q) => ({ id: +q, x: (pos[q][0] - 7.5) * 3, y: (rows / 2 - pos[q][1]) * 3 }));
  const seen = new Set(), edges = [];
  conf.coupling_map.forEach(([a, b]) => { const k = Math.min(a, b) + '-' + Math.max(a, b); if (!seen.has(k)) { seen.add(k); edges.push({ source: a, target: b }); } });
  return { nodes, edges };
}

/* libqarm's ISA OpenQASM 3 as gates on device qubits */
function fromQasm(qasm) {
  const gates = [];
  qasm.split(';').forEach((st) => {
    const s = st.trim();
    let m;
    if ((m = /^(rz)\(([^)]*)\)\s+\$(\d+)$/.exec(s))) gates.push({ name: 'rz', qargs: [+m[3]] });
    else if ((m = /^(sx|x)\s+\$(\d+)$/.exec(s))) gates.push({ name: m[1], qargs: [+m[2]] });
    else if ((m = /^cz\s+\$(\d+),\s*\$(\d+)$/.exec(s))) gates.push({ name: 'cz', qargs: [+m[1], +m[2]] });
    else if ((m = /^c\[(\d+)\]\s*=\s*measure\s+\$(\d+)$/.exec(s))) gates.push({ name: 'measure', qargs: [+m[2]], bit: +m[1] });
  });
  return gates;
}

function stats(gates) {
  const s = schedule(gates.filter((g) => g.name !== 'measure'));
  return { gates: s.length, two: s.filter((g) => g.qargs.length > 1).length, depth: s.length ? Math.max(...s.map((g) => g.t)) : 0 };
}

let fez = null, lib = null;
async function compiled(text) {
  fez ||= fetch(new URL('./ibm_fez.json', import.meta.url)).then((r) => r.json());
  lib ||= import(new URL('../qarm/libqarm.js', import.meta.url).href).then((m) => m.Library.load()).then((q) => { q.onMessage(() => {}); return q; });
  const [dev, q] = await Promise.all([fez, lib]);
  const c = window.QNativeIBM && window.QNativeIBM.gatesOf ? window.QNativeIBM.gatesOf(text) : null;
  if (!c) throw new Error('the compiler is not loaded');
  const job = q.ibmJob(c.qubits, c.gates, { shots: 1, device: 'ibm_fez', configuration: dev.configuration, properties: dev.properties });
  const qasm = job.body.params.pubs[0][0], all = fromQasm(qasm);
  const used = new Set(all.flatMap((g) => g.qargs));
  const gates = schedule(all.filter((g) => g.name !== 'measure'));
  const layout = all.filter((g) => g.name === 'measure').map((g) => [g.bit, g.qargs[0]]).sort((a, b) => a[0] - b[0]);
  return { hardware: heavyHex(dev.configuration), circuit: { gates }, stats: stats(all), used, layout, qasm, date: dev.last_update_date };
}

function viewer(box) {
  const wrap = document.createElement('div');
  wrap.className = 'q3d__canvas';
  box.appendChild(wrap);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0d10);
  const camera = new THREE.PerspectiveCamera(55, 2, 0.1, 5000);
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.xr.enabled = true;
  wrap.appendChild(renderer.domElement);
  const vr = VRButton.createButton(renderer);
  vr.classList.add('q3d__vr');
  wrap.appendChild(vr);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  function size() {
    const w = wrap.clientWidth || 600, h = Math.round(Math.min(520, Math.max(320, w * 0.62)));
    renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  new ResizeObserver(size).observe(wrap); size();
  let visible = false;
  new IntersectionObserver((e) => { visible = e[0].isIntersecting; }).observe(wrap);
  renderer.setAnimationLoop(() => {
    if (!visible && !renderer.xr.isPresenting) return;
    controls.update(); renderer.render(scene, camera);
  });
  return {
    show(data, wide) {
      const tscale = wide ? 1.2 : 2.5;
      const d = { ...data, circuit: { gates: data.circuit.gates.map((g) => ({ ...g, t: g.t * tscale })) } };
      renderQPU(d, scene, THREE, gateLib);
      if (data.used) scene.traverse((o) => { if (o.isMesh && o.userData && o.userData.id !== undefined && !data.used.has(o.userData.id)) { o.material = o.material.clone(); o.material.opacity = 0.25; o.material.transparent = true; } });
      const depth = Math.max(1, ...d.circuit.gates.map((g) => g.t));
      const focus = data.hardware.nodes.filter((n) => !data.used || data.used.has(n.id));
      const cx = focus.reduce((s, n) => s + n.x, 0) / focus.length, cy = focus.reduce((s, n) => s + n.y, 0) / focus.length;
      controls.target.set(cx, cy, depth / 2);
      camera.position.set(cx + (wide ? 8 : 0), cy - (wide ? 40 : Math.max(18, data.hardware.nodes.length * 4)), depth / 2 + (wide ? 22 : 14));
      camera.up.set(0, 0, 1);
      controls.update();
    }
  };
}

const LANG = document.documentElement.lang || 'en', U = (en, uk, de, fr, es, ar) => { const v = { uk, de, fr, es, ar }[LANG]; return v === undefined ? en : v; };

document.querySelectorAll('.q3d-widget').forEach((box) => {
  box.classList.add('widget');
  const el = Q.el;
  box.appendChild(el('div', 'widget__title', box.dataset.title || U('The circuit in 3D, before and after compiling', 'Схема в 3D до і після компіляції', 'Der Schaltkreis in 3D, vor und nach dem Kompilieren', 'Le circuit en 3D, avant et après compilation', 'El circuito en 3D, antes y después de compilar', 'الدارة ثلاثية الأبعاد، قبل الترجمة وبعدها')));
  const ta = el('textarea'); ta.rows = 3; ta.spellcheck = false; ta.value = (box.dataset.circuit || 'h 0; cx 0 1').split(/;\s*/).join('\n');
  ta.setAttribute('aria-label', U('Circuit', 'Схема', 'Schaltkreis', 'Circuit', 'Circuito', 'الدارة'));
  const row = el('div', 'row'), a = el('button', 'primary', U('As written', 'Як написано', 'Wie geschrieben', 'Tel qu’écrit', 'Tal como está escrito', 'كما كُتبت')), b = el('button', '', U('Compiled for IBM Quantum', 'Скомпільовано для IBM Quantum', 'Für IBM Quantum kompiliert', 'Compilé pour IBM Quantum', 'Compilado para IBM Quantum', 'مترجمة لـ IBM Quantum'));
  a.type = b.type = 'button'; row.appendChild(a); row.appendChild(b);
  const info = el('p', 'note'), err = el('div', 'err');
  box.appendChild(ta); box.appendChild(row);
  const v = viewer(box);
  box.appendChild(err); box.appendChild(info);
  let mode = 'logical';
  async function draw() {
    err.textContent = '';
    a.classList.toggle('primary', mode === 'logical'); b.classList.toggle('primary', mode !== 'logical');
    try {
      if (mode === 'logical') {
        const d = logical(ta.value);
        v.show(d, false);
        info.textContent = U(`As written: ${d.hardware.nodes.length} qubits on a line, ${d.stats.gates} gates (${d.stats.two} on two or more qubits), depth ${d.stats.depth}. Time runs upwards. Drag to turn, scroll to zoom.`,
          `Як написано: кубітів у ряд ${d.hardware.nodes.length}, гейтів ${d.stats.gates} (на двох і більше кубітах ${d.stats.two}), глибина ${d.stats.depth}. Час іде вгору. Тягніть, щоб повернути, прокручуйте, щоб масштабувати.`,
          `Wie geschrieben: ${d.hardware.nodes.length} Qubits auf einer Linie, ${d.stats.gates} Gatter (${d.stats.two} auf zwei oder mehr Qubits), Tiefe ${d.stats.depth}. Die Zeit läuft nach oben. Ziehen zum Drehen, Scrollen zum Zoomen.`, `Tel qu’écrit : ${d.hardware.nodes.length} qubits sur une ligne, ${d.stats.gates} portes (${d.stats.two} sur deux qubits ou plus), profondeur ${d.stats.depth}. Le temps va vers le haut. Faites glisser pour tourner, la molette pour zoomer.`, `Tal como está escrito: ${d.hardware.nodes.length} cúbits en una línea, ${d.stats.gates} puertas (${d.stats.two} sobre dos o más cúbits), profundidad ${d.stats.depth}. El tiempo avanza hacia arriba. Arrastra para girar, usa la rueda para acercar.`, `كما كُتبت: ${d.hardware.nodes.length} كيوبتات على خط، ${d.stats.gates} بوابة (${d.stats.two} على كيوبتين أو أكثر)، العمق ${d.stats.depth}. الزمن يجري إلى الأعلى. اسحب للتدوير، ومرّر للتكبير.`);
      } else {
        info.textContent = U('Compiling for an IBM Heron processor…', 'Компіляція для процесора IBM Heron…', 'Kompiliere für einen IBM-Heron-Prozessor…', 'Compilation pour un processeur IBM Heron…', 'Compilando para un procesador IBM Heron…', 'جارٍ الترجمة لمعالج IBM Heron…');
        const d = await compiled(ta.value);
        v.show(d, true);
        const lay = d.layout.map(([q, p]) => q + '→' + p).join(', '), day = String(d.date || '').slice(0, 10);
        info.textContent = U(`Compiled by QNative for an IBM Heron processor (156 qubits, heavy-hex; the layout and calibration of ibm_fez): ${d.stats.gates} gates in the device's own gates CZ, RZ, SX and X, ` +
            `${d.stats.two} CZ, depth ${d.stats.depth}. Your qubits sit on device qubits ${lay}, ` +
            `chosen for low errors in a calibration snapshot of ${day}; the other qubits are faded.`,
          `Скомпільовано QNative для процесора IBM Heron (156 кубітів, heavy-hex; топологія і калібрування ibm_fez): гейтів ${d.stats.gates} у власних гейтах пристрою CZ, RZ, SX і X, ` +
            `CZ ${d.stats.two}, глибина ${d.stats.depth}. Ваші кубіти стоять на кубітах пристрою ${lay}, ` +
            `вибраних за малими похибками в знімку калібрування від ${day}; інші кубіти бліді.`,
          `Von QNative für einen IBM-Heron-Prozessor kompiliert (156 Qubits, Heavy-Hex; Aufbau und Kalibrierung von ibm_fez): ${d.stats.gates} Gatter in den eigenen Gattern des Geräts CZ, RZ, SX und X, ` +
            `${d.stats.two} CZ, Tiefe ${d.stats.depth}. Deine Qubits sitzen auf den Geräte-Qubits ${lay}, ` +
            `gewählt nach geringen Fehlern in einer Kalibrier-Momentaufnahme vom ${day}; die übrigen Qubits sind blass.`, `Compilé par QNative pour un processeur IBM Heron (156 qubits, heavy-hex ; disposition et étalonnage d’ibm_fez) : ${d.stats.gates} portes parmi les portes propres de l’appareil CZ, RZ, SX et X, ` + `${d.stats.two} CZ, profondeur ${d.stats.depth}. Vos qubits sont placés sur les qubits ${lay} de l’appareil, ` + `choisis pour leurs faibles erreurs dans un instantané d’étalonnage du ${day} ; les autres qubits sont estompés.`, `Compilado por QNative para un procesador IBM Heron (156 cúbits, heavy-hex; disposición y calibración de ibm_fez): ${d.stats.gates} puertas en las puertas propias del dispositivo CZ, RZ, SX y X, ` + `${d.stats.two} CZ, profundidad ${d.stats.depth}. Tus cúbits están en los cúbits ${lay} del dispositivo, ` + `elegidos por sus bajos errores en una instantánea de calibración del ${day}; los demás cúbits aparecen atenuados.`, `ترجمها QNative لمعالج IBM Heron (156 كيوبت، heavy-hex، بتخطيط ومعايرة ibm_fez): ${d.stats.gates} بوابة من بوابات الجهاز الأصلية CZ وRZ وSX وX، ` + `${d.stats.two} CZ، العمق ${d.stats.depth}. تجلس كيوبتاتك على كيوبتات الجهاز ${lay}، ` + `المختارة لقلة أخطائها في لقطة معايرة بتاريخ ${day}، أما الكيوبتات الأخرى فباهتة.`);
      }
    } catch (e) { err.textContent = e.message; }
  }
  a.addEventListener('click', () => { mode = 'logical'; draw(); });
  b.addEventListener('click', () => { mode = 'device'; draw(); });
  ta.addEventListener('change', draw);
  draw();
});
