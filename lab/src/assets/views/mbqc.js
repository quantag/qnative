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
  const L = core.L;
  const w = widget(box, L('The circuit as a measurement pattern on a graph state', 'Схема як шаблон вимірювань на графовому стані', 'Der Schaltkreis als Messmuster auf einem Graphzustand', 'Le circuit comme motif de mesures sur un état de graphe', 'El circuito como patrón de mediciones sobre un estado de grafo', 'الدارة نمطَ قياسات على حالة رسم بياني'), [L('Draw', 'Намалювати', 'Zeichnen', 'Dessiner', 'Dibujar', 'ارسم')]);
  w.btns[0].classList.add('primary');
  let pat = null, meshes = [], shown = 0;
  function step(k) {
    shown = k;
    meshes.forEach((m, i) => { m.material.opacity = 1; m.scale.setScalar(1); m.material.emissive && m.material.emissive.setHex(0); });
    for (let s = 0; s < k; s++) meshes[pat.order[s]].material.opacity = 0.22;
    const M = pat.order.length;
    if (k === 0) w.at.textContent = L(`0 of ${M} measured`, `виміряно 0 з ${M}`, `0 von ${M} gemessen`, `0 sur ${M} mesurés`, `0 de ${M} medidos`, `قِيس 0 من ${M}`);
    else {
      const v = pat.nodes[pat.order[k - 1]];
      meshes[v.id].material.opacity = 1;
      meshes[v.id].material.emissive.setHex(0x666666);
      const a = core.angleText(v.angle);
      w.at.textContent = L(`${k} of ${M} measured: qubit ${v.q} of the circuit, at angle ${a}`, `виміряно ${k} з ${M}: кубіт ${v.q} схеми, під кутом ${a}`, `${k} von ${M} gemessen: Qubit ${v.q} des Schaltkreises, unter dem Winkel ${a}`, `${k} sur ${M} mesurés : qubit ${v.q} du circuit, à l’angle ${a}`, `${k} de ${M} medidos: cúbit ${v.q} del circuito, con ángulo ${a}`, `قِيس ${k} من ${M}: الكيوبت ${v.q} من الدارة، بزاوية ${a}`);
    }
    if (k === M && k) w.at.textContent += L('. The state is now on the outputs (green)', '. Стан тепер на виходах (зелені)', '. Der Zustand liegt jetzt auf den Ausgängen (grün)', '. L’état est maintenant sur les sorties (vertes)', '. El estado está ahora en las salidas (verdes)', '. الحالة الآن على المخرجات (الخضراء)');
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
      const fid = got ? core.fidelity(want, got).toFixed(6) : '';
      const check = got ? L(`Checked in your browser: with every result 0 the pattern leaves exactly the circuit's state on the outputs (fidelity ${fid}).`,
        `Перевірено у вашому браузері: коли всі результати 0, шаблон лишає на виходах саме стан схеми (точність ${fid}).`,
        `In Ihrem Browser geprüft: Mit allen Ergebnissen 0 hinterlässt das Muster genau den Zustand des Schaltkreises auf den Ausgängen (Treue ${fid}).`,
        `Vérifié dans votre navigateur : avec tous les résultats à 0, le motif laisse exactement l’état du circuit sur les sorties (fidélité ${fid}).`,
        `Comprobado en su navegador: con todos los resultados 0, el patrón deja exactamente el estado del circuito en las salidas (fidelidad ${fid}).`,
        `تُحقِّق منه في متصفحك: حين تكون كل النتائج 0 يترك النمط حالة الدارة بالضبط على المخرجات (الدقة ${fid}).`)
        : L('The pattern is too large to check in the browser (more than 20 qubits alive at once).', 'Шаблон завеликий для перевірки в браузері (понад 20 живих кубітів одночасно).',
          'Das Muster ist zu groß, um es im Browser zu prüfen (mehr als 20 Qubits gleichzeitig aktiv).', 'Le motif est trop grand pour être vérifié dans le navigateur (plus de 20 qubits vivants à la fois).',
          'El patrón es demasiado grande para comprobarlo en el navegador (más de 20 cúbits vivos a la vez).', 'النمط أكبر من أن يُتحقَّق منه في المتصفح (أكثر من 20 كيوبتًا حيًا في آن).');
      const N = pat.nodes.length, n = pat.n, M = pat.order.length, wires = pat.edges.length - cz, pauli = M - other;
      const drag = L('Drag to turn, scroll to zoom; Play shows the order of the measurements.', 'Перетягніть, щоб повернути, прокрутіть, щоб наблизити; «Відтворити» показує порядок вимірювань.',
        'Ziehen zum Drehen, Scrollen zum Zoomen; Abspielen zeigt die Reihenfolge der Messungen.', 'Faites glisser pour tourner, défilez pour zoomer ; Lecture montre l’ordre des mesures.',
        'Arrastre para girar, desplace para acercar; Reproducir muestra el orden de las mediciones.', 'اسحب للتدوير، ومرّر للتكبير؛ وزر التشغيل يُظهر ترتيب القياسات.');
      w.info.textContent = L(
        `A graph state of ${N} qubits: ${many(n, 'input', 'inputs')} (grey), ${M} measured, ${many(n, 'output', 'outputs')} (green); ` +
        `${many(wires, 'edge carries', 'edges carry')} the qubits upwards, ${many(cz, 'edge', 'edges')} (violet) between qubits make the entanglement. ` +
        `${many(pauli, 'measurement is', 'measurements are')} Pauli (blue: the angle is a multiple of π/2): they need no earlier results and can all be made at once. ` +
        (other ? `${many(other, 'measurement is', 'measurements are')} at other angles (orange): the sign of each depends on earlier results. ` : 'None needs earlier results. '),
        `Графовий стан, кубітів: ${N}. Входи: ${n} (сірі), виміряних: ${M}, виходи: ${n} (зелені). Ребер, що несуть кубіти вгору: ${wires}; ребер між кубітами, що створюють сплутаність (фіолетові): ${cz}. ` +
        `Вимірювань Паулі (сині: кут кратний π/2): ${pauli}; їм не потрібні попередні результати, і їх можна зробити всі одразу. ` +
        (other ? `Вимірювань під іншими кутами (помаранчеві): ${other}; знак кожного залежить від попередніх результатів. ` : 'Жодне не потребує попередніх результатів. '),
        `Ein Graphzustand aus ${N} Qubits: Eingänge ${n} (grau), gemessen ${M}, Ausgänge ${n} (grün). Kanten, die die Qubits nach oben tragen: ${wires}; Kanten zwischen Qubits, die die Verschränkung erzeugen (violett): ${cz}. ` +
        `Pauli-Messungen (blau: der Winkel ist ein Vielfaches von π/2): ${pauli}; sie brauchen keine früheren Ergebnisse und können alle zugleich erfolgen. ` +
        (other ? `Messungen unter anderen Winkeln (orange): ${other}; das Vorzeichen jeder hängt von früheren Ergebnissen ab. ` : 'Keine braucht frühere Ergebnisse. '),
        `Un état de graphe de ${N} qubits : entrées ${n} (gris), mesurés ${M}, sorties ${n} (vert). Arêtes qui portent les qubits vers le haut : ${wires} ; arêtes entre qubits qui créent l’intrication (violet) : ${cz}. ` +
        `Mesures de Pauli (bleu : l’angle est un multiple de π/2) : ${pauli} ; elles n’ont besoin d’aucun résultat antérieur et peuvent toutes être faites à la fois. ` +
        (other ? `Mesures à d’autres angles (orange) : ${other} ; le signe de chacune dépend de résultats antérieurs. ` : 'Aucune n’a besoin de résultats antérieurs. '),
        `Un estado de grafo de ${N} cúbits: entradas ${n} (gris), medidos ${M}, salidas ${n} (verde). Aristas que llevan los cúbits hacia arriba: ${wires}; aristas entre cúbits que crean el entrelazamiento (violeta): ${cz}. ` +
        `Mediciones de Pauli (azul: el ángulo es múltiplo de π/2): ${pauli}; no necesitan resultados anteriores y pueden hacerse todas a la vez. ` +
        (other ? `Mediciones con otros ángulos (naranja): ${other}; el signo de cada una depende de resultados anteriores. ` : 'Ninguna necesita resultados anteriores. '),
        `حالة رسم بياني من ${N} كيوبتًا: المدخلات ${n} (رمادية)، والمقيسة ${M}، والمخرجات ${n} (خضراء). الحواف التي تحمل الكيوبتات إلى الأعلى: ${wires}؛ والحواف بين الكيوبتات التي تصنع التشابك (بنفسجية): ${cz}. ` +
        `قياسات باولي (زرقاء: الزاوية مضاعف لـ π/2): ${pauli}؛ لا تحتاج إلى نتائج سابقة ويمكن إجراؤها كلها معًا. ` +
        (other ? `القياسات بزوايا أخرى (برتقالية): ${other}؛ إشارة كل منها تتوقف على نتائج سابقة. ` : 'لا يحتاج أي منها إلى نتائج سابقة. ')) + `${check} ${drag}`;
    } catch (e) { w.err.textContent = e.message; }
  }
  w.btns[0].addEventListener('click', render);
  w.ta.addEventListener('change', render);
  render();
});
