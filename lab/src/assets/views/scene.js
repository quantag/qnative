/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Lab: the 3D scene shared by the MBQC and state-geometry views (three.js from the 3D view, with VR). */
import * as THREE from '../q3d/three.module.js';
import { OrbitControls } from '../q3d/OrbitControls.js';
import { VRButton } from '../q3d/VRButton.js';
import { L } from './core.js';

export { THREE };

export function stage(box) {
  const wrap = document.createElement('div');
  wrap.className = 'q3d__canvas';
  box.appendChild(wrap);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0d10);
  scene.add(new THREE.AmbientLight(0xffffff, 0.75));
  const sun = new THREE.DirectionalLight(0xffffff, 1.1);
  sun.position.set(30, -40, 60);
  scene.add(sun);
  const camera = new THREE.PerspectiveCamera(55, 2, 0.1, 5000);
  camera.up.set(0, 0, 1);
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.xr.enabled = true;
  wrap.appendChild(renderer.domElement);
  const vr = VRButton.createButton(renderer);
  vr.classList.add('q3d__vr');
  wrap.appendChild(vr);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  const content = new THREE.Group();
  scene.add(content);
  function size() {
    const w = wrap.clientWidth || 600, h = Math.round(Math.min(560, Math.max(340, w * 0.62)));
    renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  new ResizeObserver(size).observe(wrap); size();
  let visible = false, tick = null;
  new IntersectionObserver((e) => { visible = e[0].isIntersecting; }).observe(wrap);
  renderer.setAnimationLoop((t) => {
    if (!visible && !renderer.xr.isPresenting) return;
    if (tick) tick(t);
    controls.update(); renderer.render(scene, camera);
  });
  return {
    THREE, scene, camera, controls, content,
    onFrame(f) { tick = f; },
    clear() {
      content.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) { if (o.material.map) o.material.map.dispose(); o.material.dispose(); } });
      content.clear();
    },
    /* look at the box of the content from the front, a little from below, z up */
    frame(from = [0.15, -1, 0.45]) {
      const b = new THREE.Box3().setFromObject(content), c = b.getCenter(new THREE.Vector3()), r = Math.max(3, b.getSize(new THREE.Vector3()).length() * 0.46);
      const d = new THREE.Vector3(...from).normalize().multiplyScalar(r / Math.tan((camera.fov * Math.PI) / 360));
      controls.target.copy(c); camera.position.copy(c).add(d); controls.update();
    }
  };
}

/* a text label that always faces the camera */
export function label(text, color = '#cfd6e6', height = 0.7) {
  const pad = 8, font = '600 44px Inter, sans-serif', c = document.createElement('canvas'), g = c.getContext('2d');
  g.font = font;
  c.width = Math.ceil(g.measureText(text).width) + 2 * pad; c.height = 60;
  g.font = font; g.fillStyle = color; g.textBaseline = 'middle'; g.fillText(text, pad, 31);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  s.scale.set((height * c.width) / c.height, height, 1);
  return s;
}

/* a thin cylinder from a to b */
export function rod(a, b, radius, material) {
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), len = A.distanceTo(B);
  const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, len, 10), material);
  m.position.copy(A).add(B).multiplyScalar(0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
  return m;
}

const PLAY = () => L('▶ Play', '▶ Відтворити', '▶ Abspielen', '▶ Lecture', '▶ Reproducir', '▶ تشغيل');

/* a circuit box with buttons, the scene, a slider, an error line and a note, in the style of the other widgets */
export function widget(box, title, buttons) {
  const Q = window.QNativeLearn, el = Q.el;
  box.classList.add('widget');
  box.appendChild(el('div', 'widget__title', box.dataset.title || title));
  const ta = el('textarea'); ta.rows = 3; ta.spellcheck = false;
  ta.value = (box.dataset.circuit || 'h 0; cx 0 1').split(/;\s*/).join('\n');
  ta.setAttribute('aria-label', L('Circuit', 'Схема', 'Schaltkreis', 'Circuit', 'Circuito', 'الدارة'));
  const row = el('div', 'row');
  const btns = buttons.map((t) => { const b = el('button', '', t); b.type = 'button'; row.appendChild(b); return b; });
  box.appendChild(ta); box.appendChild(row);
  const st = stage(box);
  const ctl = el('div', 'row lab3d__step');
  const play = el('button', '', PLAY()); play.type = 'button';
  const slider = document.createElement('input'); slider.type = 'range'; slider.min = 0; slider.max = 0; slider.value = 0;
  slider.setAttribute('aria-label', L('Step', 'Крок', 'Schritt', 'Étape', 'Paso', 'الخطوة'));
  const at = el('span', 'lab3d__at', '');
  ctl.appendChild(play); ctl.appendChild(slider); ctl.appendChild(at);
  const err = el('div', 'err'), info = el('p', 'note');
  box.appendChild(ctl); box.appendChild(err); box.appendChild(info);
  return { Q, ta, btns, st, play, slider, at, err, info };
}

/* Play runs the slider from where it is to the end */
export function player(w, onStep, ms = 350) {
  let timer = null;
  function stop() { clearInterval(timer); timer = null; w.play.textContent = PLAY(); }
  w.play.addEventListener('click', () => {
    if (timer) { stop(); return; }
    if (+w.slider.value >= +w.slider.max) w.slider.value = 0;
    w.play.textContent = L('❚❚ Pause', '❚❚ Пауза', '❚❚ Pause', '❚❚ Pause', '❚❚ Pausa', '❚❚ إيقاف مؤقت');
    onStep(+w.slider.value);
    timer = setInterval(() => {
      if (+w.slider.value >= +w.slider.max) { stop(); return; }
      w.slider.value = +w.slider.value + 1; onStep(+w.slider.value);
    }, ms);
  });
  w.slider.addEventListener('input', () => { stop(); onStep(+w.slider.value); });
  return { stop };
}
