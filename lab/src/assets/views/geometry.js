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
  const L = core.L;
  const w = widget(box, L('The state after each gate', 'Стан після кожного гейта', 'Der Zustand nach jedem Gatter', 'L’état après chaque porte', 'El estado después de cada puerta', 'الحالة بعد كل بوابة'),
    [L('Amplitudes', 'Амплітуди', 'Amplituden', 'Amplitudes', 'Amplitudes', 'السعات'), L('Path in 3D', 'Шлях у 3D', 'Pfad in 3D', 'Chemin en 3D', 'Trayectoria en 3D', 'المسار ثلاثي الأبعاد')]);
  let mode = 0, tr = null, mark = () => {}, rows = [];
  const legend = w.Q.el('p', 'note lab3d__legend');
  legend.innerHTML = '<span class="lab3d__phase"></span>' + L(' colour = phase from 0 to 2π (red 0, green 2π/3, blue 4π/3)', ' колір = фаза від 0 до 2π (червоний 0, зелений 2π/3, синій 4π/3)', ' Farbe = Phase von 0 bis 2π (rot 0, grün 2π/3, blau 4π/3)', ' couleur = phase de 0 à 2π (rouge 0, vert 2π/3, bleu 4π/3)', ' color = fase de 0 a 2π (rojo 0, verde 2π/3, azul 4π/3)', ' اللون = الطور من 0 إلى 2π (الأحمر 0، والأخضر 2π/3، والأزرق 4π/3)');
  box.insertBefore(legend, w.err);
  function step(k) {
    mark(k);
    const s = tr.steps[k], amps = [];
    for (let i = 0; i < s.re.length; i++) { const p = s.re[i] * s.re[i] + s.im[i] * s.im[i]; if (p > 1e-9) amps.push([p, i]); }
    amps.sort((a, b) => b[0] - a[0]);
    const list = amps.slice(0, 4).map(([p, i]) => `|${w.Q.outcome(i, tr.n)}⟩ ${Math.sqrt(p).toFixed(3)} ${L('at', 'при', 'bei', 'à', 'a', 'عند')} ${Math.round(((Math.atan2(s.im[i], s.re[i]) * 180) / Math.PI + 360) % 360)}°`);
    const more = amps.length - 4;
    w.at.textContent = (k ? L(`after gate ${k} (${s.label})`, `після гейта ${k} (${s.label})`, `nach Gatter ${k} (${s.label})`, `après la porte ${k} (${s.label})`, `tras la puerta ${k} (${s.label})`, `بعد البوابة ${k} (${s.label})`)
      : L('before the first gate', 'перед першим гейтом', 'vor dem ersten Gatter', 'avant la première porte', 'antes de la primera puerta', 'قبل البوابة الأولى')) + ': ' + list.join(', ')
      + (more > 0 ? L(` and ${more} more`, ` і ще ${more}`, ` und ${more} weitere`, ` et ${more} autres`, ` y ${more} más`, ` و${more} أخرى`) : '');
  }
  const play = player(w, step, 400);
  function render() {
    play.stop(); w.err.textContent = '';
    w.btns.forEach((b, i) => b.classList.toggle('primary', i === mode));
    legend.hidden = mode !== 0;
    try {
      tr = core.trajectory(w.ta.value, w.Q);
      rows = core.layers(tr, 64);
      const size = 1 << tr.n, r = rows.length, some = r < size ? L(` (the ${r} of ${size} that get most probability)`, ` (${r} з ${size}, що мають найбільшу ймовірність)`, ` (die ${r} von ${size} mit der größten Wahrscheinlichkeit)`, ` (les ${r} sur ${size} les plus probables)`, ` (los ${r} de ${size} con más probabilidad)`, ` (الـ ${r} من ${size} الأعلى احتمالًا)`) : '';
      const n = tr.n, g = tr.steps.length - 1, R = 2 * size;
      if (mode === 0) {
        mark = amplitudes(w.st, tr, rows);
        w.info.textContent = L(
          `${n} qubits, ${g} gates. Each column is the state after one gate, each row a basis state${some}; height and size show the probability, colour the phase. The white line follows the most likely basis state. In a basis state the last digit is qubit 0. Drag to turn, scroll to zoom.`,
          `Кубітів: ${n}, гейтів: ${g}. Кожен стовпець — стан після одного гейта, кожен рядок — базисний стан${some}; висота й розмір показують імовірність, колір — фазу. Біла лінія йде за найімовірнішим базисним станом. У базисному стані остання цифра — кубіт 0. Перетягніть, щоб повернути, прокрутіть, щоб наблизити.`,
          `${n} Qubits, ${g} Gatter. Jede Spalte ist der Zustand nach einem Gatter, jede Zeile ein Basiszustand${some}; Höhe und Größe zeigen die Wahrscheinlichkeit, die Farbe die Phase. Die weiße Linie folgt dem wahrscheinlichsten Basiszustand. In einem Basiszustand ist die letzte Ziffer Qubit 0. Ziehen zum Drehen, Scrollen zum Zoomen.`,
          `${n} qubits, ${g} portes. Chaque colonne est l’état après une porte, chaque ligne un état de base${some} ; la hauteur et la taille montrent la probabilité, la couleur la phase. La ligne blanche suit l’état de base le plus probable. Dans un état de base, le dernier chiffre est le qubit 0. Faites glisser pour tourner, défilez pour zoomer.`,
          `${n} cúbits, ${g} puertas. Cada columna es el estado tras una puerta, cada fila un estado de la base${some}; la altura y el tamaño muestran la probabilidad, el color la fase. La línea blanca sigue el estado de la base más probable. En un estado de la base, la última cifra es el cúbit 0. Arrastre para girar, desplace para acercar.`,
          `الكيوبتات: ${n}، والبوابات: ${g}. كل عمود هو الحالة بعد بوابة واحدة، وكل صف حالة أساس${some}؛ الارتفاع والحجم يُظهران الاحتمال، واللون الطور. الخط الأبيض يتبع حالة الأساس الأرجح. وفي حالة الأساس الرقم الأخير هو الكيوبت 0. اسحب للتدوير، ومرّر للتكبير.`);
      } else {
        const pc = core.pca(tr);
        mark = path(w.st, tr, pc);
        const kept = Math.round(100 * pc.share.reduce((a, b) => a + b, 0));
        w.info.textContent = L(
          `Each point is the whole state after one gate (${R} real numbers), placed in 3D along the three directions in which this circuit moves the state most (principal components; they hold ${kept}% of the movement). Close points are close states; a gate that changes nothing leaves the point where it was. Colour runs from blue at the start to red at the end.`,
          `Кожна точка — увесь стан після одного гейта (${R} дійсних чисел), розміщений у 3D уздовж трьох напрямків, у яких ця схема найбільше рухає стан (головні компоненти; на них припадає ${kept}% руху). Близькі точки — близькі стани; гейт, що нічого не змінює, лишає точку на місці. Колір іде від синього на початку до червоного в кінці.`,
          `Jeder Punkt ist der ganze Zustand nach einem Gatter (${R} reelle Zahlen), in 3D entlang der drei Richtungen platziert, in denen dieser Schaltkreis den Zustand am stärksten bewegt (Hauptkomponenten; sie enthalten ${kept}% der Bewegung). Nahe Punkte sind nahe Zustände; ein Gatter, das nichts ändert, lässt den Punkt, wo er war. Die Farbe läuft von Blau am Anfang zu Rot am Ende.`,
          `Chaque point est l’état entier après une porte (${R} nombres réels), placé en 3D selon les trois directions dans lesquelles ce circuit déplace le plus l’état (composantes principales ; elles contiennent ${kept} % du mouvement). Des points proches sont des états proches ; une porte qui ne change rien laisse le point où il était. La couleur va du bleu au début au rouge à la fin.`,
          `Cada punto es el estado entero tras una puerta (${R} números reales), colocado en 3D según las tres direcciones en que este circuito más mueve el estado (componentes principales; contienen el ${kept} % del movimiento). Puntos cercanos son estados cercanos; una puerta que no cambia nada deja el punto donde estaba. El color va del azul al principio al rojo al final.`,
          `كل نقطة هي الحالة كاملة بعد بوابة واحدة (${R} عددًا حقيقيًا)، موضوعة في الفضاء الثلاثي على طول الاتجاهات الثلاثة التي تحرّك فيها هذه الدارة الحالة أكثر من غيرها (المركّبات الرئيسية؛ وتحمل ${kept}% من الحركة). النقاط المتقاربة حالات متقاربة؛ والبوابة التي لا تغيّر شيئًا تترك النقطة حيث كانت. ويمتد اللون من الأزرق في البداية إلى الأحمر في النهاية.`);
      }
      w.slider.max = tr.steps.length - 1; w.slider.value = tr.steps.length - 1; step(tr.steps.length - 1);
    } catch (e) { w.err.textContent = e.message; }
  }
  w.btns.forEach((b, i) => b.addEventListener('click', () => { mode = i; render(); }));
  w.ta.addEventListener('change', render);
  render();
});
