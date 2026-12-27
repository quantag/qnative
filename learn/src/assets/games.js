/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Learn: the games. They use the simulator of learn.js (window.QNativeLearn) and run in the page. */
(function () {
  'use strict';
  var Q = window.QNativeLearn; if (!Q) return;
  var el = Q.el, G = Q.gates;
  /* Ukrainian pages (under /uk/) have <html lang="uk">; L(en, uk) picks the text */
  var LANG = document.documentElement.lang || 'en';
  function L(en, uk, de, fr, es, ar) { var v = {uk: uk, de: de, fr: fr, es: es, ar: ar}[LANG]; return v === undefined ? en : v; }

  /* ---------- a few qubits with measurement in the middle ---------- */
  function Reg(n) { this.n = n; this.re = new Float64Array(1 << n); this.im = new Float64Array(1 << n); this.re[0] = 1; }
  Reg.prototype.g = function (name, t, c) { Q.apply(this.re, this.im, { m: G[name], t: t, c: c || [] }); return this; };
  Reg.prototype.r = function (axis, t, a) { Q.apply(this.re, this.im, { m: Q.rot(axis, a), t: t, c: [] }); return this; };
  Reg.prototype.measure = function (q) {
    var bit = 1 << q, p1 = 0, i;
    for (i = 0; i < this.re.length; i++) if (i & bit) p1 += this.re[i] * this.re[i] + this.im[i] * this.im[i];
    var m = Math.random() < p1 ? 1 : 0, norm = Math.sqrt(m ? p1 : 1 - p1);
    for (i = 0; i < this.re.length; i++) {
      if (!!(i & bit) !== !!m) { this.re[i] = 0; this.im[i] = 0; } else { this.re[i] /= norm; this.im[i] /= norm; }
    }
    return m;
  };
  /* the Bloch vector of qubit q when the others are in a basis state (after their measurement) */
  Reg.prototype.bloch = function (q) {
    var bit = 1 << q, a = [0, 0], b = [0, 0], i;
    for (i = 0; i < this.re.length; i++) {
      if (this.re[i] === 0 && this.im[i] === 0) continue;
      if (i & bit) b = [this.re[i], this.im[i]]; else a = [this.re[i], this.im[i]];
    }
    return blochOf(a, b);
  };
  function blochOf(a, b) {     // a|0> + b|1>
    var x = 2 * (a[0] * b[0] + a[1] * b[1]), y = 2 * (a[0] * b[1] - a[1] * b[0]);
    var z = a[0] * a[0] + a[1] * a[1] - b[0] * b[0] - b[1] * b[1];
    return [x, y, z];
  }
  function target(theta, phi) { return [Math.sin(theta) * Math.cos(phi), Math.sin(theta) * Math.sin(phi), Math.cos(theta)]; }
  function fidelity(r, n) { return (1 + r[0] * n[0] + r[1] * n[1] + r[2] * n[2]) / 2; }

  /* one teleportation: Alice's qubit 0 in the state (theta, phi), the pair on 1 and 2.
     Returns her two bits and the register before Bob's correction. */
  function teleport(theta, phi) {
    var r = new Reg(3);
    r.r('ry', 0, theta).r('rz', 0, phi);
    r.g('h', 1).g('x', 2, [1]);                 // the Bell pair
    r.g('x', 1, [0]).g('h', 0);                 // Alice's gates
    var m0 = r.measure(0), m1 = r.measure(1);
    return { m0: m0, m1: m1, reg: r };
  }
  function correct(r, x, z) { if (x) r.g('x', 2); if (z) r.g('z', 2); return r; }

  /* ---------- a small Bloch sphere ---------- */
  function sphere(size) {
    var c = el('canvas'); c.style.width = size + 'px'; c.style.height = size + 'px';
    c.setAttribute('role', 'img');
    var g = Q.canvas2d(c, size, size);
    return {
      canvas: c,
      draw: function (vectors, label) {
        var R = size * 0.38, cx = size / 2, cy = size / 2, fg = Q.css('--fg-muted');
        c.setAttribute('aria-label', label || L('Bloch sphere', 'Сфера Блоха', 'Bloch-Kugel', 'Sphère de Bloch', 'Esfera de Bloch', 'كرة بلوخ'));
        g.clearRect(0, 0, size, size);
        g.strokeStyle = fg; g.lineWidth = 1;
        g.beginPath(); g.arc(cx, cy, R, 0, 2 * Math.PI); g.stroke();
        g.setLineDash([3, 4]); g.beginPath(); g.ellipse(cx, cy, R, R * 0.3, 0, 0, 2 * Math.PI); g.stroke(); g.setLineDash([]);
        g.fillStyle = fg; g.font = '12px JetBrains Mono, monospace'; g.textAlign = 'center';
        g.fillText('|0⟩', cx, cy - R - 6); g.fillText('|1⟩', cx, cy + R + 16);
        vectors.forEach(function (v) {
          var x = v.r[1] * R - v.r[0] * R * 0.45, y = -v.r[2] * R + v.r[0] * R * 0.3 * 0.45 * 2;
          g.strokeStyle = v.color; g.fillStyle = v.color; g.lineWidth = v.width || 2.5;
          if (v.dash) g.setLineDash([5, 4]);
          g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + x, cy + y); g.stroke(); g.setLineDash([]);
          g.beginPath(); g.arc(cx + x, cy + y, 4.5, 0, 2 * Math.PI); g.fill();
        });
      }
    };
  }
  function fmt(r) { return '(' + r.map(function (v) { return (Math.abs(v) < 5e-4 ? 0 : v).toFixed(2); }).join(', ') + ')'; }
  function button(text, cls) { var b = el('button', cls || '', text); b.type = 'button'; return b; }

  /* ---------- Teleport ---------- */
  var ACC = function () { return Q.css('--accent'); }, WARM = function () { return Q.css('--warm'); };
  document.querySelectorAll('.game-teleport').forEach(function (box) {
    box.classList.add('widget');
    var tabs = el('div', 'row'), panes = {};
    [['bob', L('Be Bob', 'Будьте Бобом', 'Sei Bob', 'Jouez Bob', 'Sea Bob', 'كن بوب')], ['word', L('Send a word', 'Надіслати слово', 'Ein Wort senden', 'Envoyer un mot', 'Enviar una palabra', 'أرسل كلمة')], ['lock', L('Quantum lock', 'Квантовий замок', 'Quantenschloss', 'Serrure quantique', 'Cerradura cuántica', 'القفل الكمومي')]].forEach(function (t, k) {
      var b = button(t[1], k ? '' : 'primary'); tabs.appendChild(b);
      var pane = el('div', 'game__pane'); pane.hidden = !!k; panes[t[0]] = pane;
      b.addEventListener('click', function () {
        Array.prototype.forEach.call(tabs.children, function (x) { x.classList.toggle('primary', x === b); });
        Object.keys(panes).forEach(function (p) { panes[p].hidden = p !== t[0]; });
      });
    });
    box.appendChild(el('div', 'widget__title', L('Teleport', 'Телепортація', 'Teleport', 'Téléporter', 'Teletransportar', 'انقل آنيًا')));
    box.appendChild(tabs);
    Object.keys(panes).forEach(function (p) { box.appendChild(panes[p]); });
    bob(panes.bob); word(panes.word); lock(panes.lock);
  });


  function bob(pane) {
    var ROUNDS = 10, round = 0, score = 0, cur = null;
    var info = el('p'), grid = el('div', 'game__grid'), sp = sphere(220), side = el('div');
    var bits = el('div', 'big'), choose = el('div', 'row'), verdict = el('p'), next = button(L('Next round', 'Наступний раунд', 'Nächste Runde', 'Manche suivante', 'Siguiente ronda', 'الجولة التالية'), 'primary'), tally = el('p', 'note');
    info.innerHTML = L('Alice holds a qubit in a state she chose (the <b style="color:var(--accent)">blue arrow</b>). She teleports it to you and phones you her two bits. Pick the correction that turns your qubit into hers. ' +
      'Your qubit before the correction is the <b style="color:var(--warm)">orange arrow</b>.',
      'Аліса має кубіт у вибраному нею стані (<b style="color:var(--accent)">синя стрілка</b>). Вона телепортує його вам і повідомляє телефоном свої два біти. Виберіть корекцію, яка перетворить ваш кубіт на її. ' +
      'Ваш кубіт до корекції — <b style="color:var(--warm)">помаранчева стрілка</b>.', 'Alice hält ein Qubit in einem Zustand, den sie gewählt hat (der <b style="color:var(--accent)">blaue Pfeil</b>). Sie teleportiert es zu dir und telefoniert dir ihre zwei Bits durch. Wähle die Korrektur, die dein Qubit in ihres verwandelt. ' + 'Dein Qubit vor der Korrektur ist der <b style="color:var(--warm)">orangefarbene Pfeil</b>.', 'Alice tient un qubit dans un état qu’elle a choisi (la <b style="color:var(--accent)">flèche bleue</b>). Elle vous le téléporte et vous téléphone ses deux bits. Choisissez la correction qui transforme votre qubit en le sien. ' + 'Votre qubit avant la correction est la <b style="color:var(--warm)">flèche orange</b>.', 'Alice tiene un cúbit en un estado que ella eligió (la <b style="color:var(--accent)">flecha azul</b>). Se lo teletransporta a usted y le dicta por teléfono sus dos bits. Elija la corrección que convierte su cúbit en el de ella. ' + 'Su cúbit antes de la corrección es la <b style="color:var(--warm)">flecha naranja</b>.', 'تحمل أليس كيوبتًا في حالة اختارتها (<b style="color:var(--accent)">السهم الأزرق</b>). تنقله إليك آنيًا وتخبرك ببتّيها عبر الهاتف. اختر التصحيح الذي يحوّل كيوبتك إلى كيوبتها. ' + 'كيوبتك قبل التصحيح هو <b style="color:var(--warm)">السهم البرتقالي</b>.');
    [[L('Nothing', 'Нічого', 'Nichts', 'Rien', 'Nada', 'لا شيء'), 0, 0], ['X', 1, 0], ['Z', 0, 1], [L('X then Z', 'X, потім Z', 'X, dann Z', 'X puis Z', 'X y luego Z', 'X ثم Z'), 1, 1]].forEach(function (c) {
      var b = button(c[0]); choose.appendChild(b);
      b.addEventListener('click', function () { pick(c[1], c[2]); });
    });
    side.appendChild(el('div', 'widget__title', L('Alice\'s bits (from qubit 0, from qubit 1)', 'Біти Аліси (з кубіта 0, з кубіта 1)', 'Alices Bits (von Qubit 0, von Qubit 1)', 'Bits d’Alice (du qubit 0, du qubit 1)', 'Bits de Alice (del cúbit 0, del cúbit 1)', 'بتّا أليس (من الكيوبت 0، من الكيوبت 1)')));
    side.appendChild(bits); side.appendChild(choose); side.appendChild(verdict); side.appendChild(next); side.appendChild(tally);
    grid.appendChild(sp.canvas); grid.appendChild(side);
    pane.appendChild(info); pane.appendChild(grid);
    function start() {
      if (round >= ROUNDS) { round = 0; score = 0; }
      var theta = Math.acos(2 * Math.random() - 1), phi = 2 * Math.PI * Math.random();
      cur = teleport(theta, phi); cur.n = target(theta, phi); cur.done = false;
      bits.textContent = cur.m0 + ' ' + cur.m1;
      verdict.textContent = ''; next.hidden = true;
      Array.prototype.forEach.call(choose.children, function (b) { b.disabled = false; });
      sp.draw([{ r: cur.n, color: ACC() }, { r: cur.reg.bloch(2), color: WARM(), dash: true }], L('Alice\'s state and Bob\'s qubit before the correction', 'Стан Аліси і кубіт Боба до корекції', 'Alices Zustand und Bobs Qubit vor der Korrektur', 'État d’Alice et qubit de Bob avant la correction', 'Estado de Alice y cúbit de Bob antes de la corrección', 'حالة أليس وكيوبت بوب قبل التصحيح'));
      tally.textContent = L('Round ', 'Раунд ', 'Runde ', 'Manche ', 'Ronda ', 'الجولة ') + (round + 1) + L(' of ', ' з ', ' von ', ' sur ', ' de ', ' من ') + ROUNDS + L('. Score: ', '. Рахунок: ', '. Punkte: ', '. Score : ', '. Puntos: ', '. النقاط: ') + score + '.';
    }
    function pick(x, z) {
      if (cur.done) return; cur.done = true; round++;
      var r = correct(cur.reg, x, z), b = r.bloch(2), f = fidelity(b, cur.n), ok = f > 0.999;
      if (ok) score++;
      Array.prototype.forEach.call(choose.children, function (b) { b.disabled = true; });
      sp.draw([{ r: cur.n, color: ACC() }, { r: b, color: WARM(), width: 4 }], L('Alice\'s state and Bob\'s qubit after the correction', 'Стан Аліси і кубіт Боба після корекції', 'Alices Zustand und Bobs Qubit nach der Korrektur', 'État d’Alice et qubit de Bob après la correction', 'Estado de Alice y cúbit de Bob después de la corrección', 'حالة أليس وكيوبت بوب بعد التصحيح'));
      verdict.innerHTML = (ok ? '<b style="color:#3CC47C">' + L('Right.', 'Правильно.', 'Richtig.', 'Juste.', 'Correcto.', 'صحيح.') + '</b> ' : '<b style="color:#EE443F">' + L('Wrong.', 'Неправильно.', 'Falsch.', 'Faux.', 'Incorrecto.', 'خطأ.') + '</b> ') +
        L('Fidelity with Alice\'s state: ', 'Точність відносно стану Аліси: ', 'Treue zu Alices Zustand: ', 'Fidélité à l’état d’Alice : ', 'Fidelidad con el estado de Alice: ', 'الدقة مقارنة بحالة أليس: ') + f.toFixed(3) + L('. The right correction for bits ', '. Правильна корекція для бітів ', '. Die richtige Korrektur für die Bits ', '. La bonne correction pour les bits ', '. La corrección correcta para los bits ', '. التصحيح الصحيح للبتّين ') + cur.m0 + ' ' + cur.m1 + L(' is ', ': ', ' ist ', ' est ', ' es ', ' هو ') +
        ([L('Nothing', 'нічого', 'nichts', 'rien', 'nada', 'لا شيء'), 'X', 'Z', L('X then Z', 'X, потім Z', 'X, dann Z', 'X puis Z', 'X y luego Z', 'X ثم Z')][cur.m1 + 2 * cur.m0]) + L(': X if the bit of qubit 1 is 1, then Z if the bit of qubit 0 is 1.', '. X, якщо біт кубіта 1 дорівнює 1, потім Z, якщо біт кубіта 0 дорівнює 1.', ': X, wenn das Bit von Qubit 1 gleich 1 ist, dann Z, wenn das Bit von Qubit 0 gleich 1 ist.', ' : X si le bit du qubit 1 vaut 1, puis Z si le bit du qubit 0 vaut 1.', ': X si el bit del cúbit 1 es 1, luego Z si el bit del cúbit 0 es 1.', ': X إذا كان بت الكيوبت 1 يساوي 1، ثم Z إذا كان بت الكيوبت 0 يساوي 1.');
      tally.textContent = round < ROUNDS ? L('Round ', 'Раунд ', 'Runde ', 'Manche ', 'Ronda ', 'الجولة ') + round + L(' of ', ' з ', ' von ', ' sur ', ' de ', ' من ') + ROUNDS + L('. Score: ', '. Рахунок: ', '. Punkte: ', '. Score : ', '. Puntos: ', '. النقاط: ') + score + '.' : L('Game over: ', 'Гру завершено: ', 'Spiel vorbei: ', 'Partie terminée : ', 'Fin de la partida: ', 'انتهت اللعبة: ') + score + L(' of ', ' з ', ' von ', ' sur ', ' de ', ' من ') + ROUNDS + '.';
      next.textContent = round < ROUNDS ? L('Next round', 'Наступний раунд', 'Nächste Runde', 'Manche suivante', 'Siguiente ronda', 'الجولة التالية') : L('Play again', 'Грати знову', 'Noch einmal spielen', 'Rejouer', 'Jugar otra vez', 'العب مجددًا'); next.hidden = false;
    }
    next.addEventListener('click', start);
    document.addEventListener('edu-theme', function () { if (cur) start(); });
    start();
  }

  function word(pane) {
    var p = el('p'); p.textContent = L('Alice teleports a word to Bob, one bit per qubit: 8 qubits a letter, each with its own Bell pair. Bob receives his qubits and Alice\'s two bits per qubit by phone. Without her bits he reads noise.', 'Аліса телепортує Бобові слово, по біту на кубіт: 8 кубітів на байт, кожен зі своєю парою Белла. Боб отримує свої кубіти і телефоном по два біти Аліси на кожен кубіт. Без її бітів він читає шум. Літери поза латиницею займають кілька байтів.', 'Alice teleportiert ein Wort zu Bob, ein Bit pro Qubit: 8 Qubits pro Buchstabe, jedes mit seinem eigenen Bell-Paar. Bob erhält seine Qubits und Alices zwei Bits pro Qubit per Telefon. Ohne ihre Bits liest er Rauschen.', 'Alice téléporte un mot à Bob, un bit par qubit : 8 qubits par lettre, chacun avec sa propre paire de Bell. Bob reçoit ses qubits et, par téléphone, les deux bits d’Alice pour chaque qubit. Sans ses bits, il lit du bruit.', 'Alice teletransporta una palabra a Bob, un bit por cúbit: 8 cúbits por letra, cada uno con su propio par de Bell. Bob recibe sus cúbits y, por teléfono, los dos bits de Alice por cúbit. Sin sus bits, lee ruido.', 'تنقل أليس كلمة إلى بوب آنيًا، بتًا لكل كيوبت: 8 كيوبتات للحرف، لكل منها زوج بِل خاص. يتلقى بوب كيوبتاته وبتّي أليس لكل كيوبت عبر الهاتف. من دون بتّاتها يقرأ ضجيجًا.');
    var row = el('div', 'row'), input = el('input'), go = button(L('Teleport', 'Телепортувати', 'Teleportieren', 'Téléporter', 'Teletransportar', 'انقل آنيًا'), 'primary'), lab = el('label', '');
    input.type = 'text'; input.maxLength = 12; input.value = 'QUANTUM'; input.setAttribute('aria-label', L('Word', 'Слово', 'Wort', 'Mot', 'Palabra', 'الكلمة'));
    input.style.cssText = 'background:var(--code-bg);color:var(--fg);border:1px solid var(--card-border);border-radius:6px;padding:6px 10px;font:inherit;width:180px';
    var cut = el('input'); cut.type = 'checkbox'; lab.appendChild(cut); lab.appendChild(document.createTextNode(L(' The phone line is cut (Bob gets no bits)', ' Телефонну лінію перерізано (Боб не отримує бітів)', ' Die Telefonleitung ist gekappt (Bob bekommt keine Bits)', ' La ligne téléphonique est coupée (Bob ne reçoit aucun bit)', ' La línea telefónica está cortada (Bob no recibe bits)', ' خط الهاتف مقطوع (لا يتلقى بوب أي بتات)')));
    row.appendChild(input); row.appendChild(go); row.appendChild(lab);
    var out = el('div'), stats = el('p', 'note');
    pane.appendChild(p); pane.appendChild(row); pane.appendChild(out); pane.appendChild(stats);
    function send() {
      var text = input.value || ' ', bytes = Array.from(new TextEncoder().encode(text)).slice(0, 12), got = [], radio = 0, wrong = 0;
      var table = el('table', 'data'), head = el('tr');
      L(['Letter', 'Bits sent', 'Alice\'s phone bits', 'Bob reads', 'Letter'], ['Байт', 'Надіслані біти', 'Біти Аліси телефоном', 'Боб читає', 'Символ'], ['Zeichen', 'Gesendete Bits', 'Alices Telefonbits', 'Bob liest', 'Zeichen'], ['Caractère', 'Bits envoyés', 'Bits d’Alice au téléphone', 'Bob lit', 'Caractère'], ['Carácter', 'Bits enviados', 'Bits de Alice por teléfono', 'Bob lee', 'Carácter'], ['الحرف', 'البتات المرسلة', 'بتات أليس عبر الهاتف', 'ما يقرؤه بوب', 'الحرف']).forEach(function (h) { head.appendChild(el('th', '', h)); });
      table.appendChild(head);
      bytes.forEach(function (byte) {
        var sent = '', phone = [], read = '', value = 0;
        for (var k = 7; k >= 0; k--) {
          var bit = (byte >> k) & 1, t = teleport(bit ? Math.PI : 0, 0);
          if (!cut.checked) correct(t.reg, t.m1, t.m0);
          var m = t.reg.measure(2);
          sent += bit; read += m; value = value * 2 + m; phone.push('' + t.m0 + t.m1); radio += 2; if (m !== bit) wrong++;
        }
        got.push(value);
        var tr = el('tr');
        [String.fromCharCode(byte), sent, phone.join(' '), read, value >= 32 && value < 127 ? String.fromCharCode(value) : '·'].forEach(function (c, i) {
          var td = el('td', '', c); if (i === 2) td.style.fontSize = '12px'; if (i) td.style.fontFamily = 'JetBrains Mono, monospace'; tr.appendChild(td);
        });
        table.appendChild(tr);
      });
      out.textContent = ''; out.appendChild(table);
      stats.textContent = L((cut.checked ? 'Without Alice\'s bits about half of Bob\'s bits are wrong: ' : 'With Alice\'s bits every bit arrives: ') +
        wrong + ' of ' + bytes.length * 8 + ' bits wrong. Phone bits used: ' + (cut.checked ? 0 : radio) + ' for ' + bytes.length * 8 +
        ' bits of message. Teleportation does not beat the phone: it moves quantum states, and two classical bits must travel for each one.',
        (cut.checked ? 'Без бітів Аліси приблизно половина бітів Боба хибні: ' : 'З бітами Аліси доходить кожен біт: ') +
        'хибних ' + wrong + ' з ' + bytes.length * 8 + ' бітів. Використано бітів телефоном: ' + (cut.checked ? 0 : radio) + ' на ' + bytes.length * 8 +
        ' бітів повідомлення. Телепортація не швидша за телефон: вона переносить квантові стани, і для кожного мають пройти два класичні біти.',
        (cut.checked ? 'Ohne Alices Bits ist etwa die Hälfte von Bobs Bits falsch: ' : 'Mit Alices Bits kommt jedes Bit an: ') +
        wrong + ' von ' + bytes.length * 8 + ' Bits falsch. Verbrauchte Telefonbits: ' + (cut.checked ? 0 : radio) + ' für ' + bytes.length * 8 +
        ' Bits Nachricht. Teleportation schlägt das Telefon nicht: Sie bewegt Quantenzustände, und für jeden müssen zwei klassische Bits reisen.', (cut.checked ? 'Sans les bits d’Alice, environ la moitié des bits de Bob sont faux : ' : 'Avec les bits d’Alice, chaque bit arrive : ') + wrong + ' bits faux sur ' + bytes.length * 8 + '. Bits téléphonés : ' + (cut.checked ? 0 : radio) + ' pour ' + bytes.length * 8 + ' bits de message. La téléportation ne bat pas le téléphone : elle déplace des états quantiques, et deux bits classiques doivent voyager pour chacun.', (cut.checked ? 'Sin los bits de Alice, alrededor de la mitad de los bits de Bob son erróneos: ' : 'Con los bits de Alice llega cada bit: ') + wrong + ' de ' + bytes.length * 8 + ' bits erróneos. Bits telefónicos usados: ' + (cut.checked ? 0 : radio) + ' para ' + bytes.length * 8 + ' bits de mensaje. La teletransportación no le gana al teléfono: mueve estados cuánticos, y por cada uno deben viajar dos bits clásicos.', (cut.checked ? 'من دون بتات أليس يكون نحو نصف بتات بوب خاطئًا: ' : 'مع بتات أليس يصل كل بت: ') + wrong + ' من ' + bytes.length * 8 + ' بتًا خاطئة. بتات الهاتف المستخدمة: ' + (cut.checked ? 0 : radio) + ' مقابل ' + bytes.length * 8 + ' بتًا من الرسالة. النقل الآني لا يتفوق على الهاتف: إنه ينقل حالات كمومية، ولكل منها يجب أن يسافر بتّان كلاسيكيان.');
    }
    go.addEventListener('click', send);
    send();
  }

  function lock(pane) {
    var p = el('p');
    p.innerHTML = L('Bob\'s lock opens for one quantum state only. He does not tell you the state; he tells you how close you came. ' +
      'Set the angles of your qubit and teleport it. Bob corrects it, measures 300 copies in each of the X, Y and Z bases, estimates its Bloch vector and opens the lock if the fidelity is above 0.97.',
      'Замок Боба відкривається лише для одного квантового стану. Він не каже вам цей стан, а каже, наскільки близько ви підійшли. ' +
      'Задайте кути свого кубіта й телепортуйте його. Боб виправляє його, вимірює по 300 копій у базисах X, Y і Z, оцінює вектор Блоха і відкриває замок, якщо точність вища за 0.97.', 'Bobs Schloss öffnet sich nur für einen einzigen Quantenzustand. Er verrät dir den Zustand nicht; er sagt dir, wie nah du ihm gekommen bist. ' + 'Stelle die Winkel deines Qubits ein und teleportiere es. Bob korrigiert es, misst je 300 Kopien in der X-, Y- und Z-Basis, schätzt seinen Bloch-Vektor und öffnet das Schloss, wenn die Treue über 0,97 liegt.', 'La serrure de Bob ne s’ouvre que pour un seul état quantique. Il ne vous dit pas lequel ; il vous dit à quel point vous en êtes proche. ' + 'Réglez les angles de votre qubit et téléportez-le. Bob le corrige, mesure 300 copies dans chacune des bases X, Y et Z, estime son vecteur de Bloch et ouvre la serrure si la fidélité dépasse 0,97.', 'La cerradura de Bob solo se abre para un estado cuántico. No le dice cuál; le dice cuánto se ha acercado. ' + 'Ajuste los ángulos de su cúbit y teletranspórtelo. Bob lo corrige, mide 300 copias en cada una de las bases X, Y y Z, estima su vector de Bloch y abre la cerradura si la fidelidad supera 0,97.', 'لا ينفتح قفل بوب إلا لحالة كمومية واحدة. لا يخبرك بها، بل يخبرك بمدى اقترابك منها. ' + 'اضبط زاويتي كيوبتك وانقله آنيًا. يصحّحه بوب، ويقيس 300 نسخة في كل من الأساسات X وY وZ، ويقدّر متجه بلوخ الخاص به، ويفتح القفل إذا تجاوزت الدقة 0.97.');
    var grid = el('div', 'game__grid'), sp = sphere(220), side = el('div'), secret;
    var t = slider(L('θ (from |0⟩)', 'θ (від |0⟩)', 'θ (von |0⟩ aus)', 'θ (depuis |0⟩)', 'θ (desde |0⟩)', 'θ (من |0⟩)'), 0, 180, 90), f = slider(L('φ (around z)', 'φ (навколо z)', 'φ (um z)', 'φ (autour de z)', 'φ (alrededor de z)', 'φ (حول z)'), 0, 359, 0);
    var go = button(L('Teleport to Bob', 'Телепортувати Бобові', 'Zu Bob teleportieren', 'Téléporter vers Bob', 'Teletransportar a Bob', 'انقل إلى بوب'), 'primary'), out = el('p'), tries = 0, reset = button(L('New lock', 'Новий замок', 'Neues Schloss', 'Nouvelle serrure', 'Nueva cerradura', 'قفل جديد'));
    side.appendChild(t.row); side.appendChild(f.row);
    var r2 = el('div', 'row'); r2.appendChild(go); r2.appendChild(reset); side.appendChild(r2); side.appendChild(out);
    grid.appendChild(sp.canvas); grid.appendChild(side);
    pane.appendChild(p); pane.appendChild(grid);
    function slider(name, lo, hi, v) {
      var row = el('div', 'row'), lab = el('label', '', name + ' '), s = el('input'), val = el('span', 'readout');
      s.type = 'range'; s.min = lo; s.max = hi; s.value = v; lab.appendChild(s); row.appendChild(lab); row.appendChild(val);
      function show() { val.textContent = s.value + '°'; draw(); }
      s.addEventListener('input', show); setTimeout(show);
      return { row: row, get: function () { return s.value * Math.PI / 180; } };
    }
    function mine() { return target(t.get(), f.get()); }
    function draw(est) {
      var v = [{ r: mine(), color: ACC() }];
      if (est) v.push({ r: est, color: WARM(), dash: true });
      sp.draw(v, L('Your state', 'Ваш стан', 'Dein Zustand', 'Votre état', 'Su estado', 'حالتك') + (est ? L(' and Bob\'s estimate', ' і оцінка Боба', ' und Bobs Schätzung', ' et l’estimation de Bob', ' y la estimación de Bob', ' وتقدير بوب') : ''));
    }
    function newLock() {
      secret = target(Math.acos(2 * Math.random() - 1), 2 * Math.PI * Math.random()); tries = 0;
      out.textContent = L('A new lock. Tries: 0.', 'Новий замок. Спроб: 0.', 'Ein neues Schloss. Versuche: 0.', 'Une nouvelle serrure. Essais : 0.', 'Una cerradura nueva. Intentos: 0.', 'قفل جديد. المحاولات: 0.'); draw();
    }
    go.addEventListener('click', function () {
      var est = [0, 0, 0], N = 300;
      for (var axis = 0; axis < 3; axis++) {
        var plus = 0;
        for (var k = 0; k < N; k++) {
          var tp = teleport(t.get(), f.get()); correct(tp.reg, tp.m1, tp.m0);
          if (axis === 0) tp.reg.g('h', 2);
          if (axis === 1) { tp.reg.g('sdg', 2); tp.reg.g('h', 2); }
          if (!tp.reg.measure(2)) plus++;
        }
        est[axis] = 2 * plus / N - 1;
      }
      tries++;
      var len = Math.hypot(est[0], est[1], est[2]) || 1, unit = est.map(function (x) { return x / len; });
      var F = fidelity(unit, secret), open = F > 0.97;
      draw(est);
      out.innerHTML = (open ? '<b style="color:#3CC47C">' + L('The lock opens.', 'Замок відкрито.', 'Das Schloss öffnet sich.', 'La serrure s’ouvre.', 'La cerradura se abre.', 'انفتح القفل.') + '</b> ' : '<b>' + L('Still locked.', 'Досі зачинено.', 'Noch verschlossen.', 'Toujours fermée.', 'Sigue cerrada.', 'لا يزال مقفلًا.') + '</b> ') +
        L('Bob\'s estimate of your state: ', 'Оцінка Боба для вашого стану: ', 'Bobs Schätzung deines Zustands: ', 'Estimation de votre état par Bob : ', 'Estimación de Bob de su estado: ', 'تقدير بوب لحالتك: ') + fmt(est) + L('. Fidelity with his key: ', '. Точність відносно його ключа: ', '. Treue zu seinem Schlüssel: ', '. Fidélité à sa clé : ', '. Fidelidad con su llave: ', '. الدقة مقارنة بمفتاحه: ') + F.toFixed(3) + L('. Tries: ', '. Спроб: ', '. Versuche: ', '. Essais : ', '. Intentos: ', '. المحاولات: ') + tries + '.' +
        (open ? '' : L(' Each try costs 900 teleportations: a state cannot be read from one copy.', ' Кожна спроба коштує 900 телепортацій: стан не можна прочитати з однієї копії.', ' Jeder Versuch kostet 900 Teleportationen: Ein Zustand lässt sich nicht aus einer Kopie auslesen.', ' Chaque essai coûte 900 téléportations : un état ne peut pas se lire sur une seule copie.', ' Cada intento cuesta 900 teletransportaciones: un estado no se puede leer de una sola copia.', ' كل محاولة تكلّف 900 عملية نقل آني: لا يمكن قراءة حالة من نسخة واحدة.'));
    });
    reset.addEventListener('click', newLock);
    newLock();
  }

  /* ---------- Quantum die ---------- */
  document.querySelectorAll('.game-die').forEach(function (box) {
    box.classList.add('widget');
    box.appendChild(el('div', 'widget__title', L('Quantum die', 'Квантовий кубик', 'Quantenwürfel', 'Dé quantique', 'Dado cuántico', 'نرد كمومي')));
    var grid = el('div', 'game__grid'), face = el('canvas'), side = el('div'), g = Q.canvas2d(face, 180, 180);
    face.style.width = face.style.height = '180px'; face.setAttribute('role', 'img');
    var roll = button(L('Roll', 'Кинути', 'Würfeln', 'Lancer', 'Tirar', 'ارمِ'), 'primary'), circ = el('div', 'circ-wrap'), out = el('p'), hist = el('div', 'bars'), counts = [0, 0, 0, 0, 0, 0], rolls = 0;
    side.appendChild(roll); side.appendChild(out); side.appendChild(hist);
    grid.appendChild(face); grid.appendChild(side);
    box.appendChild(grid); box.appendChild(el('p', 'note', L('The circuit of one roll: three qubits in superposition, teleported to the other player, who measures them.', 'Схема одного кидка: три кубіти в суперпозиції, телепортовані іншому гравцеві, який їх вимірює.', 'Der Schaltkreis eines Wurfs: drei Qubits in Überlagerung, zum anderen Spieler teleportiert, der sie misst.', 'Le circuit d’un lancer : trois qubits en superposition, téléportés à l’autre joueur, qui les mesure.', 'El circuito de una tirada: tres cúbits en superposición, teletransportados al otro jugador, que los mide.', 'دارة رمية واحدة: ثلاثة كيوبتات في تراكب، تُنقل آنيًا إلى اللاعب الآخر الذي يقيسها.'))); box.appendChild(circ);
    circ.appendChild(Q.diagram(Q.parse('h 0-2; h 3; cx 3 6; h 4; cx 4 7; h 5; cx 5 8; cx 0 3; cx 1 4; cx 2 5; h 0-2; cx 3 6; cx 4 7; cx 5 8; cz 0 6; cz 1 7; cz 2 8')));
    var PIPS = { 1: [[1, 1]], 2: [[0, 0], [2, 2]], 3: [[0, 0], [1, 1], [2, 2]], 4: [[0, 0], [2, 0], [0, 2], [2, 2]], 5: [[0, 0], [2, 0], [1, 1], [0, 2], [2, 2]], 6: [[0, 0], [2, 0], [0, 1], [2, 1], [0, 2], [2, 2]] };
    function drawFace(n, blur) {
      g.clearRect(0, 0, 180, 180);
      g.fillStyle = Q.css('--card-bg') || '#fff'; g.strokeStyle = Q.css('--accent'); g.lineWidth = 3;
      g.beginPath(); g.roundRect ? g.roundRect(20, 20, 140, 140, 20) : g.rect(20, 20, 140, 140); g.fill(); g.stroke();
      if (!n) { g.fillStyle = Q.css('--fg-muted'); g.font = '600 40px Inter, sans-serif'; g.textAlign = 'center'; g.fillText('?', 90, 104); return; }
      g.globalAlpha = blur ? 0.35 : 1; g.fillStyle = Q.css('--fg');
      PIPS[n].forEach(function (p) { g.beginPath(); g.arc(50 + p[0] * 40, 50 + p[1] * 40, 11, 0, 2 * Math.PI); g.fill(); });
      g.globalAlpha = 1;
      face.setAttribute('aria-label', L('Die showing ', 'На кубику ', 'Würfel zeigt ', 'Le dé montre ', 'El dado muestra ', 'النرد يُظهر ') + n);
    }
    function one() {
      /* three qubits in superposition; a result of 6 or 7 is rolled again, so each face has probability 1/6 */
      for (;;) {
        var r = new Reg(3); r.g('h', 0).g('h', 1).g('h', 2);
        var v = r.measure(0) + 2 * r.measure(1) + 4 * r.measure(2);
        if (v < 6) return v + 1;
      }
    }
    function bars() {
      hist.textContent = '';
      counts.forEach(function (c, i) {
        var bar = el('div', 'bar'), track = el('div', 'bar__track'), fill = el('div', 'bar__fill'), ex = el('div', 'bar__exact');
        fill.style.width = rolls ? (100 * c / rolls) + '%' : '0'; ex.style.left = 'calc(' + (100 / 6) + '% - 1px)';
        track.appendChild(fill); track.appendChild(ex); bar.appendChild(el('span', '', String(i + 1))); bar.appendChild(track);
        bar.appendChild(el('span', '', c + (rolls ? '  (' + (100 * c / rolls).toFixed(1) + '%)' : ''))); hist.appendChild(bar);
      });
    }
    roll.addEventListener('click', function () {
      var n = one(), k = 0; roll.disabled = true;
      var spin = setInterval(function () {
        drawFace(1 + Math.floor(Math.random() * 6), true);
        if (++k > 10) { clearInterval(spin); drawFace(n); counts[n - 1]++; rolls++; bars(); roll.disabled = false;
          out.textContent = L('You rolled ' + n + '. Rolls: ' + rolls + '. Each face should come up about 1 time in 6: the thin line.', 'Випало ' + n + '. Кидків: ' + rolls + '. Кожна грань має випадати приблизно 1 раз із 6: тонка лінія.', 'Du hast eine ' + n + ' gewürfelt. Würfe: ' + rolls + '. Jede Seite sollte etwa einmal in 6 Würfen kommen: die dünne Linie.', 'Vous avez fait ' + n + '. Lancers : ' + rolls + '. Chaque face devrait sortir environ 1 fois sur 6 : le trait fin.', 'Ha sacado un ' + n + '. Tiradas: ' + rolls + '. Cada cara debería salir alrededor de 1 vez de cada 6: la línea fina.', 'رميت ' + n + '. الرميات: ' + rolls + '. ينبغي أن يظهر كل وجه نحو مرة من كل 6: الخط الرفيع.'); }
      }, 60);
    });
    drawFace(0); bars();
  });

  /* ---------- CHSH game ---------- */
  document.querySelectorAll('.game-chsh').forEach(function (box) {
    box.classList.add('widget');
    box.appendChild(el('div', 'widget__title', L('The CHSH game', 'Гра CHSH', 'Das CHSH-Spiel', 'Le jeu CHSH', 'El juego CHSH', 'لعبة CHSH')));
    var p = el('p'); p.innerHTML = L('Each round the referee gives Alice a random bit x and Bob a random bit y. Without talking, Alice answers a and Bob answers b. ' +
      'They win if <b>a ⊕ b = x · y</b>: their answers must differ only when both questions were 1.',
      'У кожному раунді суддя дає Алісі випадковий біт x, а Бобові випадковий біт y. Не перемовляючись, Аліса відповідає a, а Боб відповідає b. ' +
      'Вони виграють, якщо <b>a ⊕ b = x · y</b>: їхні відповіді мають різнитися лише тоді, коли обидва запитання дорівнювали 1.', 'In jeder Runde gibt der Schiedsrichter Alice ein zufälliges Bit x und Bob ein zufälliges Bit y. Ohne miteinander zu reden, antwortet Alice a und Bob b. ' + 'Sie gewinnen, wenn <b>a ⊕ b = x · y</b>: Ihre Antworten dürfen sich nur unterscheiden, wenn beide Fragen 1 waren.', 'À chaque manche, l’arbitre donne à Alice un bit aléatoire x et à Bob un bit aléatoire y. Sans se parler, Alice répond a et Bob répond b. ' + 'Ils gagnent si <b>a ⊕ b = x · y</b> : leurs réponses ne doivent différer que si les deux questions valaient 1.', 'En cada ronda, el árbitro da a Alice un bit aleatorio x y a Bob un bit aleatorio y. Sin hablar entre sí, Alice responde a y Bob responde b. ' + 'Ganan si <b>a ⊕ b = x · y</b>: sus respuestas solo deben diferir cuando ambas preguntas fueron 1.', 'في كل جولة يعطي الحَكَم أليس بتًا عشوائيًا x وبوب بتًا عشوائيًا y. دون أن يتحدثا، تجيب أليس بـ a ويجيب بوب بـ b. ' + 'يفوزان إذا كان <b>a ⊕ b = x · y</b>: يجب ألا تختلف إجابتاهما إلا عندما يكون السؤالان كلاهما 1.');
    var row = el('div', 'row'), cl = button(L('Play 1000 rounds: best classical strategy', 'Зіграти 1000 раундів: найкраща класична стратегія', '1000 Runden spielen: beste klassische Strategie', 'Jouer 1000 manches : meilleure stratégie classique', 'Jugar 1000 rondas: mejor estrategia clásica', 'العب 1000 جولة: أفضل استراتيجية كلاسيكية')), qu = button(L('Play 1000 rounds: shared Bell pair', 'Зіграти 1000 раундів: спільна пара Белла', '1000 Runden spielen: gemeinsames Bell-Paar', 'Jouer 1000 manches : paire de Bell partagée', 'Jugar 1000 rondas: par de Bell compartido', 'العب 1000 جولة: زوج بِل مشترك'), 'primary');
    row.appendChild(cl); row.appendChild(qu);
    var out = el('div', 'bars'), note = el('p', 'note'), res = { c: null, q: null };
    box.appendChild(p); box.appendChild(row); box.appendChild(out); box.appendChild(note);
    var A = [0, Math.PI / 2], B = [Math.PI / 4, -Math.PI / 4];          // measurement angles in the x-z plane
    function round(quantum) {
      var x = Math.random() < 0.5 ? 0 : 1, y = Math.random() < 0.5 ? 0 : 1, a, b;
      if (!quantum) { a = 0; b = 0; }                                    // always answer 0: wins 3 of 4 question pairs
      else {
        var r = new Reg(2); r.g('h', 0).g('x', 1, [0]);                 // the Bell pair (|00> + |11>)/sqrt2
        r.r('ry', 0, -A[x]); r.r('ry', 1, -B[y]);                        // measure along the chosen axes
        a = r.measure(0); b = r.measure(1);
      }
      return (a ^ b) === (x & y) ? 1 : 0;
    }
    function play(quantum) {
      var wins = 0; for (var k = 0; k < 1000; k++) wins += round(quantum);
      res[quantum ? 'q' : 'c'] = wins / 1000; show();
    }
    function show() {
      out.textContent = '';
      [[L('Classical', 'Класична', 'Klassisch', 'Classique', 'Clásico', 'كلاسيكي'), res.c, 0.75], [L('Quantum', 'Квантова', 'Quanten', 'Quantique', 'Cuántico', 'كمومي'), res.q, Math.cos(Math.PI / 8) * Math.cos(Math.PI / 8)]].forEach(function (s) {
        var bar = el('div', 'bar'), track = el('div', 'bar__track'), fill = el('div', 'bar__fill'), ex = el('div', 'bar__exact');
        fill.style.width = s[1] === null ? '0' : (100 * s[1]) + '%'; ex.style.left = 'calc(' + (100 * s[2]) + '% - 1px)';
        track.appendChild(fill); track.appendChild(ex); bar.appendChild(el('span', '', s[0])); bar.appendChild(track);
        bar.appendChild(el('span', '', s[1] === null ? L('not played', 'не зіграно', 'nicht gespielt', 'pas joué', 'sin jugar', 'لم تُلعب') : (100 * s[1]).toFixed(1) + L('% won', '% виграно', ' % gewonnen', ' % gagnées', ' % ganadas', '% فوز')));
        out.appendChild(bar);
      });
      note.textContent = L('Thin lines: 75%, the best any classical strategy can do on average, and cos²(π/8) ≈ 85.4%, the quantum limit (Tsirelson\'s bound). With 1000 rounds the result varies by about ±1.3%.', 'Тонкі лінії: 75% — найкраще, що в середньому дає будь-яка класична стратегія, і cos²(π/8) ≈ 85.4% — квантова межа (межа Цирельсона). На 1000 раундах результат коливається приблизно на ±1.3%.', 'Dünne Linien: 75 %, das Beste, was eine klassische Strategie im Mittel schafft, und cos²(π/8) ≈ 85,4 %, die Quantengrenze (Tsirelson-Schranke). Bei 1000 Runden schwankt das Ergebnis um etwa ±1,3 %.', 'Traits fins : 75 %, le mieux qu’une stratégie classique puisse faire en moyenne, et cos²(π/8) ≈ 85,4 %, la limite quantique (borne de Tsirelson). Sur 1000 manches, le résultat varie d’environ ±1,3 %.', 'Líneas finas: 75 %, lo mejor que puede lograr de media cualquier estrategia clásica, y cos²(π/8) ≈ 85,4 %, el límite cuántico (cota de Tsirelson). Con 1000 rondas, el resultado varía en torno a ±1,3 %.', 'الخطوط الرفيعة: 75%، أفضل ما يمكن لأي استراتيجية كلاسيكية تحقيقه في المتوسط، وcos²(π/8) ≈ 85.4%، الحد الكمومي (حد تسيرلسون). مع 1000 جولة يتفاوت الناتج بنحو ±1.3%.');
    }
    cl.addEventListener('click', function () { play(false); });
    qu.addEventListener('click', function () { play(true); });
    show();
  });
})();
