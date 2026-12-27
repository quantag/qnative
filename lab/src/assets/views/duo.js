/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Lab: teleportation for two players, each on their own device. Alice makes a session key and gives it to Bob;
   after each teleportation she says her two bits to him. The page keeps its state in the address (#a=KEY or #k=KEY),
   nothing is stored or sent. How the key stands in for the Bell pairs: duo-core.js. */
import * as duo from './duo-core.js';
const L = duo.L;

const Q = window.QNativeLearn, el = Q.el;
const button = (text, cls) => { const b = el('button', cls || '', text); b.type = 'button'; return b; };
const CORR = [[L("Nothing", "Нічого", "Nichts", "Rien", "Nada", "لا شيء"), 0, 0], ['X', 1, 0], ['Z', 0, 1], [L("X then Z", "X, потім Z", "X, dann Z", "X puis Z", "X y luego Z", "X ثم Z"), 1, 1]];

function sphere(size) {
  const c = el('canvas'); c.style.width = c.style.height = size + 'px'; c.setAttribute('role', 'img');
  const g = Q.canvas2d(c, size, size);
  return {
    canvas: c,
    draw(vectors, label) {
      const R = size * 0.38, cx = size / 2, cy = size / 2, fg = Q.css('--fg-muted');
      c.setAttribute('aria-label', label || L("Bloch sphere", "Сфера Блоха", "Bloch-Kugel", "Sphère de Bloch", "Esfera de Bloch", "كرة بلوخ"));
      g.clearRect(0, 0, size, size);
      g.strokeStyle = fg; g.lineWidth = 1;
      g.beginPath(); g.arc(cx, cy, R, 0, 2 * Math.PI); g.stroke();
      g.setLineDash([3, 4]); g.beginPath(); g.ellipse(cx, cy, R, R * 0.3, 0, 0, 2 * Math.PI); g.stroke(); g.setLineDash([]);
      g.fillStyle = fg; g.font = '12px JetBrains Mono, monospace'; g.textAlign = 'center';
      g.fillText('|0⟩', cx, cy - R - 6); g.fillText('|1⟩', cx, cy + R + 16); g.fillText('|+⟩', cx - R * 0.45 - 14, cy + R * 0.27 + 14);
      vectors.forEach((v) => {
        const x = v.r[1] * R - v.r[0] * R * 0.45, y = -v.r[2] * R + v.r[0] * R * 0.27;
        g.strokeStyle = g.fillStyle = v.color; g.lineWidth = v.width || 2.5;
        if (v.dash) g.setLineDash([5, 4]);
        g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + x, cy + y); g.stroke(); g.setLineDash([]);
        g.beginPath(); g.arc(cx + x, cy + y, 4.5, 0, 2 * Math.PI); g.fill();
      });
    }
  };
}
function tabs(box, names) {
  const row = el('div', 'row'), panes = names.map(() => el('div', 'game__pane'));
  names.forEach((t, k) => {
    const b = button(t, k ? '' : 'primary'); row.appendChild(b); panes[k].hidden = !!k;
    b.addEventListener('click', () => {
      [...row.children].forEach((x) => x.classList.toggle('primary', x === b));
      panes.forEach((p, i) => { p.hidden = i !== k; });
    });
  });
  box.appendChild(row); panes.forEach((p) => box.appendChild(p));
  return panes;
}
function hashArgs() { return Object.fromEntries(new URLSearchParams(location.hash.slice(1))); }
function setHash(args) { history.replaceState(null, '', '#' + new URLSearchParams(args).toString()); }
const say = (html) => { const p = el('p', 'duo__say'); p.innerHTML = html; return p; };
const numberInput = (v) => { const i = el('input'); i.type = 'number'; i.min = 1; i.max = 9999; i.value = v; i.className = 'duo__n'; return i; };

/* ---------- start: choose a side ---------- */
function start(box) {
  box.innerHTML = '';
  box.appendChild(el('div', 'widget__title', L("Teleport with a friend", "Телепортуйте з другом", "Mit einem Freund teleportieren", "Téléportez avec un ami", "Teletransporte con un amigo", "انقل آنيًا مع صديق")));
  box.appendChild(el('p', '', L("Two players, two phones or computers, one call or chat between you. Alice makes a session and tells Bob its key; then she teleports states and words to him and says her two bits for each qubit.", "Двоє гравців, два телефони чи комп’ютери, один дзвінок або чат між вами. Аліса створює сесію і каже Бобу її ключ; потім телепортує йому стани й слова і називає свої два біти для кожного кубіта.", "Zwei Spieler, zwei Handys oder Computer, ein Anruf oder Chat zwischen Ihnen. Alice erstellt eine Sitzung und nennt Bob ihren Schlüssel; dann teleportiert sie ihm Zustände und Wörter und sagt ihre zwei Bits für jedes Qubit an.", "Deux joueurs, deux téléphones ou ordinateurs, un appel ou une discussion entre vous. Alice crée une session et donne sa clé à Bob ; puis elle lui téléporte des états et des mots et lui dit ses deux bits pour chaque qubit.", "Dos jugadores, dos teléfonos u ordenadores, una llamada o un chat entre ustedes. Alice crea una sesión y le dice a Bob su clave; luego le teletransporta estados y palabras y le dice sus dos bits para cada cúbit.", "لاعبان، وهاتفان أو حاسوبان، ومكالمة أو محادثة واحدة بينكما. تنشئ أليس جلسة وتخبر بوب بمفتاحها؛ ثم تنقل إليه آنيًا حالات وكلمات وتقول بتّيها لكل كيوبت.")));
  const row = el('div', 'row'), a = button(L("I am Alice: make a session", "Я Аліса: створити сесію", "Ich bin Alice: Sitzung erstellen", "Je suis Alice : créer une session", "Soy Alice: crear una sesión", "أنا أليس: أنشئ جلسة"), 'primary'), b = button(L("I am Bob: I have a key", "Я Боб: у мене є ключ", "Ich bin Bob: Ich habe einen Schlüssel", "Je suis Bob : j’ai une clé", "Soy Bob: tengo una clave", "أنا بوب: لديّ مفتاح"));
  const key = el('input'); key.placeholder = 'K7QX-4M2P'; key.className = 'duo__key'; key.setAttribute('aria-label', L("Session key", "Ключ сесії", "Sitzungsschlüssel", "Clé de session", "Clave de sesión", "مفتاح الجلسة"));
  const err = el('div', 'err');
  row.appendChild(a); row.appendChild(key); row.appendChild(b);
  box.appendChild(row); box.appendChild(err);
  a.addEventListener('click', () => { setHash({ a: duo.newKey() }); route(box); });
  const asBob = () => {
    try { setHash({ k: duo.parseKey(key.value) }); route(box); } catch (e) { err.textContent = e.message; }
  };
  b.addEventListener('click', asBob);
  key.addEventListener('keydown', (e) => { if (e.key === 'Enter') asBob(); });
}

function header(box, role, key, other) {
  box.innerHTML = '';
  box.appendChild(el('div', 'widget__title', role === 'a' ? L("You are Alice", "Ви Аліса", "Sie sind Alice", "Vous êtes Alice", "Usted es Alice", "أنت أليس") : L("You are Bob", "Ви Боб", "Sie sind Bob", "Vous êtes Bob", "Usted es Bob", "أنت بوب")));
  const row = el('div', 'row duo__head');
  row.appendChild(el('span', 'note', L("Session key", "Ключ сесії", "Sitzungsschlüssel", "Clé de session", "Clave de sesión", "مفتاح الجلسة")));
  row.appendChild(el('span', 'big', duo.formatKey(key)));
  if (role === 'a') {
    const link = location.href.split('#')[0] + '#k=' + key, copy = button(L("Copy Bob's link", "Скопіювати посилання для Боба", "Bobs Link kopieren", "Copier le lien de Bob", "Copiar el enlace de Bob", "انسخ رابط بوب"));
    copy.addEventListener('click', async () => {
      try {
        if (navigator.share && matchMedia('(pointer: coarse)').matches) await navigator.share({ title: L("Teleport with me", "Телепортуй зі мною", "Teleportier mit mir", "Téléporte avec moi", "Teletranspórtate conmigo", "انقل آنيًا معي"), url: link });
        else { await navigator.clipboard.writeText(link); copy.textContent = L("Copied", "Скопійовано", "Kopiert", "Copié", "Copiado", "نُسخ"); setTimeout(() => { copy.textContent = L("Copy Bob's link", "Скопіювати посилання для Боба", "Bobs Link kopieren", "Copier le lien de Bob", "Copiar el enlace de Bob", "انسخ رابط بوب"); }, 1500); }
      } catch (e) { prompt(L("Bob's link", "Посилання для Боба", "Bobs Link", "Lien de Bob", "Enlace de Bob", "رابط بوب"), link); }
    });
    row.appendChild(copy);
  }
  const leave = button(L("Leave the session", "Вийти із сесії", "Sitzung verlassen", "Quitter la session", "Salir de la sesión", "غادر الجلسة"));
  leave.addEventListener('click', () => { history.replaceState(null, '', location.pathname + location.search); route(box); });
  row.appendChild(leave);
  box.appendChild(row);
  box.appendChild(el('p', 'note', other));
}

/* ---------- Alice ---------- */
function alice(box, key) {
  header(box, 'a', key, L("Give Bob this key (say it, or send him the link). Keep the page open: the number of each message counts on.", "Дайте Бобу цей ключ (скажіть його або надішліть посилання). Не закривайте сторінку: номер кожного повідомлення рахується далі.", "Geben Sie Bob diesen Schlüssel (sagen Sie ihn oder senden Sie ihm den Link). Lassen Sie die Seite offen: Die Nummer jeder Nachricht zählt weiter.", "Donnez cette clé à Bob (dites-la, ou envoyez-lui le lien). Gardez la page ouverte : le numéro de chaque message continue de compter.", "Dele esta clave a Bob (dígala, o envíele el enlace). Mantenga la página abierta: el número de cada mensaje sigue contando.", "أعطِ بوب هذا المفتاح (قله، أو أرسل إليه الرابط). أبقِ الصفحة مفتوحة: رقم كل رسالة يستمر في العدّ."));
  const [ps, pw] = tabs(box, [L("Send a state", "Надіслати стан", "Zustand senden", "Envoyer un état", "Enviar un estado", "أرسل حالة"), L("Send a word", "Надіслати слово", "Wort senden", "Envoyer un mot", "Enviar una palabra", "أرسل كلمة")]);
  let n = +(hashArgs().n || 1);
  const next = () => { n++; setHash({ a: key, n }); };

  // a state
  const grid = el('div', 'game__grid'), sp = sphere(220), side = el('div'), choose = el('div', 'row'), out = el('div');
  side.appendChild(el('p', '', L("Pick the state of your qubit. The page runs the protocol: your qubit and your half of the Bell pair go through cx and h, and you measure both.", "Виберіть стан свого кубіта. Сторінка виконує протокол: ваш кубіт і ваша половина пари Белла проходять через cx і h, і ви вимірюєте обидва.", "Wählen Sie den Zustand Ihres Qubits. Die Seite führt das Protokoll aus: Ihr Qubit und Ihre Hälfte des Bell-Paars gehen durch cx und h, und Sie messen beide.", "Choisissez l’état de votre qubit. La page exécute le protocole : votre qubit et votre moitié de la paire de Bell passent par cx et h, et vous mesurez les deux.", "Elija el estado de su cúbit. La página ejecuta el protocolo: su cúbit y su mitad del par de Bell pasan por cx y h, y usted mide ambos.", "اختر حالة كيوبتك. تشغّل الصفحة البروتوكول: يمرّ كيوبتك ونصفك من زوج بِل عبر cx وh، وتقيس الاثنين.")));
  side.appendChild(choose); side.appendChild(out);
  grid.appendChild(sp.canvas); grid.appendChild(side); ps.appendChild(grid);
  sp.draw([], L("Bloch sphere", "Сфера Блоха", "Bloch-Kugel", "Sphère de Bloch", "Esfera de Bloch", "كرة بلوخ"));
  duo.STATES.forEach((s, i) => {
    const b = button(s.name); choose.appendChild(b);
    b.addEventListener('click', () => {
      const [m0, m1] = duo.sendState(key, n, i);
      sp.draw([{ r: duo.blochOf(i), color: Q.css('--accent') }], L("Your state ", "Ваш стан ", "Ihr Zustand ", "Votre état ", "Su estado ", "حالتك ") + s.name);
      out.innerHTML = '';
      out.appendChild(say(L(`Say to Bob: <b>message ${n}</b>, bits <b class="big">${m0} ${m1}</b>`, `Скажіть Бобу: <b>повідомлення ${n}</b>, біти <b class="big">${m0} ${m1}</b>`, `Sagen Sie Bob: <b>Nachricht ${n}</b>, Bits <b class="big">${m0} ${m1}</b>`, `Dites à Bob : <b>message ${n}</b>, bits <b class="big">${m0} ${m1}</b>`, `Diga a Bob: <b>mensaje ${n}</b>, bits <b class="big">${m0} ${m1}</b>`, `قل لبوب: <b>الرسالة ${n}</b>، البتّان <b class="big">${m0} ${m1}</b>`)));
      out.appendChild(el('p', 'note', L(`You sent ${s.name}. Your two bits came out at random: each pair is as likely, whatever the state, so Bob learns nothing from them alone. Your own qubit is gone: measuring it destroyed it. Ask Bob which state he got, then pick the next one.`,
        `Ви надіслали ${s.name}. Ваші два біти випали випадково: кожна пара однаково ймовірна, хоч би який був стан, тож сам по собі Боб із них нічого не дізнається. Вашого кубіта більше немає: вимірювання його знищило. Запитайте Боба, який стан він отримав, тоді виберіть наступний.`,
        `Sie haben ${s.name} gesendet. Ihre zwei Bits kamen zufällig heraus: Jedes Paar ist gleich wahrscheinlich, welcher Zustand auch immer, also erfährt Bob aus ihnen allein nichts. Ihr eigenes Qubit ist weg: Die Messung hat es zerstört. Fragen Sie Bob, welchen Zustand er bekommen hat, und wählen Sie dann den nächsten.`,
        `Vous avez envoyé ${s.name}. Vos deux bits sont sortis au hasard : chaque paire est aussi probable, quel que soit l’état, donc Bob n’apprend rien d’eux seuls. Votre propre qubit a disparu : la mesure l’a détruit. Demandez à Bob quel état il a reçu, puis choisissez le suivant.`,
        `Usted envió ${s.name}. Sus dos bits salieron al azar: cada par es igual de probable, sea cual sea el estado, así que Bob no aprende nada de ellos solos. Su propio cúbit ya no está: medirlo lo destruyó. Pregunte a Bob qué estado recibió y luego elija el siguiente.`,
        `أرسلت ${s.name}. خرج بتّاك عشوائيًا: كل زوج محتمل بالقدر نفسه، مهما كانت الحالة، فلا يتعلم بوب منهما وحدهما شيئًا. وكيوبتك ذهب: القياس دمّره. اسأل بوب أي حالة وصلته، ثم اختر التالية.`)));
      next();
    });
  });

  // a word
  const row = el('div', 'row'), word = el('input'), go = button(L("Teleport", "Телепортувати", "Teleportieren", "Téléporter", "Teletransportar", "انقل آنيًا"), 'primary'), wout = el('div'), werr = el('div', 'err');
  word.maxLength = duo.WORD_MAX; word.placeholder = 'Hello'; word.setAttribute('aria-label', L("Word", "Слово", "Wort", "Mot", "Palabra", "الكلمة"));
  const W = duo.WORD_MAX;
  pw.appendChild(el('p', '', L(`A word of up to ${W} letters, one bit per qubit, 8 qubits a letter. For each qubit you say two bits: 4 hex digits a letter.`, `Слово до ${W} латинських літер, один біт на кубіт, 8 кубітів на літеру. Для кожного кубіта ви кажете два біти: 4 шістнадцяткові цифри на літеру.`, `Ein Wort aus bis zu ${W} lateinischen Buchstaben, ein Bit pro Qubit, 8 Qubits pro Buchstabe. Für jedes Qubit sagen Sie zwei Bits an: 4 Hexziffern pro Buchstabe.`, `Un mot de ${W} lettres latines au plus, un bit par qubit, 8 qubits par lettre. Pour chaque qubit vous dites deux bits : 4 chiffres hexadécimaux par lettre.`, `Una palabra de hasta ${W} letras latinas, un bit por cúbit, 8 cúbits por letra. Por cada cúbit usted dice dos bits: 4 cifras hexadecimales por letra.`, `كلمة من حتى ${W} أحرف لاتينية، بت واحد لكل كيوبت، و8 كيوبتات لكل حرف. ولكل كيوبت تقول بتّين: 4 أرقام سداسية عشرية لكل حرف.`)));
  row.appendChild(word); row.appendChild(go); pw.appendChild(row); pw.appendChild(werr); pw.appendChild(wout);
  const send = () => {
    werr.textContent = ''; wout.innerHTML = '';
    try {
      const said = duo.sendWord(key, n, word.value);
      wout.appendChild(say(L(`Say to Bob: <b>message ${n}</b>: <b class="big">${said}</b>`, `Скажіть Бобу: <b>повідомлення ${n}</b>: <b class="big">${said}</b>`, `Sagen Sie Bob: <b>Nachricht ${n}</b>: <b class="big">${said}</b>`, `Dites à Bob : <b>message ${n}</b> : <b class="big">${said}</b>`, `Diga a Bob: <b>mensaje ${n}</b>: <b class="big">${said}</b>`, `قل لبوب: <b>الرسالة ${n}</b>: <b class="big">${said}</b>`)));
      wout.appendChild(el('p', 'note', L("Each letter costs 8 Bell pairs and 16 bits said: teleportation is no cheaper than the phone for ordinary data. Its point is moving quantum states, which cannot be copied or read out.", "Кожна літера коштує 8 пар Белла і 16 сказаних бітів: для звичайних даних телепортація не дешевша за телефон. Її сенс — переносити квантові стани, які не можна скопіювати чи прочитати.", "Jeder Buchstabe kostet 8 Bell-Paare und 16 angesagte Bits: Für gewöhnliche Daten ist Teleportation nicht billiger als das Telefon. Ihr Sinn ist, Quantenzustände zu bewegen, die man weder kopieren noch auslesen kann.", "Chaque lettre coûte 8 paires de Bell et 16 bits dits : pour des données ordinaires, la téléportation n’est pas moins chère que le téléphone. Son intérêt est de déplacer des états quantiques, qu’on ne peut ni copier ni lire.", "Cada letra cuesta 8 pares de Bell y 16 bits dichos: para datos ordinarios, la teletransportación no es más barata que el teléfono. Su sentido es mover estados cuánticos, que no se pueden copiar ni leer.", "كل حرف يكلّف 8 أزواج بِل و16 بتًا تُقال: النقل الآني ليس أرخص من الهاتف للبيانات العادية. وغايته نقل الحالات الكمومية، التي لا يمكن نسخها ولا قراءتها.")));
      next();
    } catch (e) { werr.textContent = e.message; }
  };
  go.addEventListener('click', send);
  word.addEventListener('keydown', (e) => { if (e.key === 'Enter') send(); });
}

/* ---------- Bob ---------- */
function bob(box, key) {
  header(box, 'b', key, L("Alice tells you the number of each message and her bits. Your half of each Bell pair is on this page; without her bits it is noise.", "Аліса каже вам номер кожного повідомлення і свої біти. Ваша половина кожної пари Белла — на цій сторінці; без її бітів це шум.", "Alice sagt Ihnen die Nummer jeder Nachricht und ihre Bits. Ihre Hälfte jedes Bell-Paars ist auf dieser Seite; ohne ihre Bits ist sie Rauschen.", "Alice vous dit le numéro de chaque message et ses bits. Votre moitié de chaque paire de Bell est sur cette page ; sans ses bits, c’est du bruit.", "Alice le dice el número de cada mensaje y sus bits. Su mitad de cada par de Bell está en esta página; sin sus bits, es ruido.", "تخبرك أليس برقم كل رسالة وببتّيها. نصفك من كل زوج بِل على هذه الصفحة؛ ومن دون بتّيها هو ضجيج."));
  const [ps, pw] = tabs(box, [L("Receive a state", "Отримати стан", "Zustand empfangen", "Recevoir un état", "Recibir un estado", "استقبل حالة"), L("Receive a word", "Отримати слово", "Wort empfangen", "Recevoir un mot", "Recibir una palabra", "استقبل كلمة")]);
  let score = 0, played = 0;

  // a state
  const form = el('div', 'row'), n = numberInput(1), bits = [0, 0].map(() => button('0')), get = button(L("Receive", "Отримати", "Empfangen", "Recevoir", "Recibir", "استقبل"), 'primary');
  bits.forEach((b) => b.addEventListener('click', () => { b.textContent = b.textContent === '0' ? '1' : '0'; }));
  form.appendChild(el('span', '', L("Message", "Повідомлення", "Nachricht", "Message", "Mensaje", "الرسالة"))); form.appendChild(n);
  form.appendChild(el('span', '', L("Alice's bits", "Біти Аліси", "Alices Bits", "Bits d’Alice", "Bits de Alice", "بتّا أليس"))); bits.forEach((b) => form.appendChild(b)); form.appendChild(get);
  ps.appendChild(form);
  const grid = el('div', 'game__grid'), sp = sphere(220), side = el('div'), choose = el('div', 'row'), verdict = el('p'), tally = el('p', 'note');
  side.appendChild(el('p', '', L("The orange arrow is your qubit now. Pick the correction that Alice's bits call for.", "Помаранчева стрілка — ваш кубіт зараз. Виберіть корекцію, якої вимагають біти Аліси.", "Der orange Pfeil ist jetzt Ihr Qubit. Wählen Sie die Korrektur, die Alices Bits verlangen.", "La flèche orange est votre qubit maintenant. Choisissez la correction que demandent les bits d’Alice.", "La flecha naranja es ahora su cúbit. Elija la corrección que piden los bits de Alice.", "السهم البرتقالي هو كيوبتك الآن. اختر التصحيح الذي يتطلبه بتّا أليس.")));
  side.appendChild(choose); side.appendChild(verdict); side.appendChild(tally);
  grid.appendChild(sp.canvas); grid.appendChild(side); ps.appendChild(grid);
  grid.hidden = true;
  let cur = null;
  CORR.forEach(([name, x, z]) => {
    const b = button(name); choose.appendChild(b);
    b.addEventListener('click', () => {
      if (!cur || cur.done) return;
      cur.done = true; played++;
      const r = duo.protocol(Q, cur.s, cur.m0, cur.m1, x, z), ok = x === cur.m1 && z === cur.m0;
      if (ok) score++;
      [...choose.children].forEach((c) => { c.disabled = true; });
      sp.draw([{ r: r.after, color: Q.css('--warm'), width: 4 }], L("Your qubit after the correction", "Ваш кубіт після корекції", "Ihr Qubit nach der Korrektur", "Votre qubit après la correction", "Su cúbit tras la corrección", "كيوبتك بعد التصحيح"));
      const near = duo.STATES.map((s, i) => [r.after.reduce((a, v, k) => a + v * duo.blochOf(i)[k], 0), s.name]).sort((p, q) => q[0] - p[0])[0][1];
      const m0 = cur.m0, m1 = cur.m1, rule = CORR[m1 + 2 * m0][0];
      verdict.innerHTML = (ok ? '<b style="color:#3CC47C">' + L('Right correction.', 'Правильна корекція.', 'Richtige Korrektur.', 'Bonne correction.', 'Corrección correcta.', 'تصحيح صحيح.') + '</b> '
        : '<b style="color:#EE443F">' + L('Not the correction her bits call for.', 'Не та корекція, якої вимагають її біти.', 'Nicht die Korrektur, die ihre Bits verlangen.', 'Ce n’est pas la correction que demandent ses bits.', 'No es la corrección que piden sus bits.', 'ليس التصحيح الذي يتطلبه بتّاها.') + '</b> ') +
        L(`Your qubit is now ${near}. Ask Alice which state she sent. The rule: X if her second bit is 1, then Z if her first bit is 1; for bits ${m0} ${m1} that is ${rule}.`,
          `Ваш кубіт тепер ${near}. Запитайте Алісу, який стан вона надіслала. Правило: X, якщо її другий біт 1, потім Z, якщо її перший біт 1; для бітів ${m0} ${m1} це ${rule}.`,
          `Ihr Qubit ist jetzt ${near}. Fragen Sie Alice, welchen Zustand sie gesendet hat. Die Regel: X, wenn ihr zweites Bit 1 ist, dann Z, wenn ihr erstes Bit 1 ist; für die Bits ${m0} ${m1} ist das ${rule}.`,
          `Votre qubit est maintenant ${near}. Demandez à Alice quel état elle a envoyé. La règle : X si son deuxième bit vaut 1, puis Z si son premier bit vaut 1 ; pour les bits ${m0} ${m1}, c’est ${rule}.`,
          `Su cúbit es ahora ${near}. Pregunte a Alice qué estado envió. La regla: X si su segundo bit es 1, luego Z si su primer bit es 1; para los bits ${m0} ${m1}, eso es ${rule}.`,
          `كيوبتك الآن ${near}. اسأل أليس أي حالة أرسلت. القاعدة: X إذا كان بتّها الثاني 1، ثم Z إذا كان بتّها الأول 1؛ وللبتّين ${m0} ${m1} هذا ${rule}.`);
      tally.textContent = L(`Score: ${score} of ${played}.`, `Рахунок: ${score} з ${played}.`, `Punkte: ${score} von ${played}.`, `Score : ${score} sur ${played}.`, `Puntuación: ${score} de ${played}.`, `النقاط: ${score} من ${played}.`);
      n.value = wn.value = +n.value + 1; bits.forEach((b) => { b.textContent = '0'; });
    });
  });
  get.addEventListener('click', () => {
    const k = +n.value, m0 = +bits[0].textContent, m1 = +bits[1].textContent, s = duo.stateFrom(key, k, m0, m1);
    cur = { s, m0, m1, done: false };
    grid.hidden = false; verdict.textContent = '';
    [...choose.children].forEach((c) => { c.disabled = false; });
    sp.draw([{ r: duo.protocol(Q, s, m0, m1, 0, 0).before, color: Q.css('--warm'), dash: true }], L("Your qubit before the correction", "Ваш кубіт до корекції", "Ihr Qubit vor der Korrektur", "Votre qubit avant la correction", "Su cúbit antes de la corrección", "كيوبتك قبل التصحيح"));
  });

  // a word
  const wrow = el('div', 'row'), wn = numberInput(1), said = el('input'), go = button(L("Receive", "Отримати", "Empfangen", "Recevoir", "Recibir", "استقبل"), 'primary'), wout = el('div'), werr = el('div', 'err');
  said.placeholder = '3F2A 1B07'; said.className = 'duo__hex'; said.setAttribute('aria-label', L("Alice's bits in hex", "Біти Аліси в шістнадцятковому вигляді", "Alices Bits in Hex", "Bits d’Alice en hexadécimal", "Bits de Alice en hexadecimal", "بتّات أليس بالسداسي عشري"));
  wrow.appendChild(el('span', '', L("Message", "Повідомлення", "Nachricht", "Message", "Mensaje", "الرسالة"))); wrow.appendChild(wn); wrow.appendChild(said); wrow.appendChild(go);
  pw.appendChild(wrow); pw.appendChild(werr); pw.appendChild(wout);
  const receive = () => {
    werr.textContent = ''; wout.innerHTML = '';
    try {
      const r = duo.receiveWord(key, +wn.value, said.value);
      const t = el('table', 'data');
      [[L("Your qubits measured as they are", "Ваші кубіти, виміряні як є", "Ihre Qubits, so gemessen, wie sie sind", "Vos qubits mesurés tels quels", "Sus cúbits medidos tal cual", "كيوبتاتك مقيسة كما هي"), r.raw], [L("Corrected with Alice's bits", "Виправлені бітами Аліси", "Mit Alices Bits korrigiert", "Corrigés avec les bits d’Alice", "Corregidos con los bits de Alice", "مصحّحة ببتّات أليس"), r.text]].forEach(([h, v]) => {
        const tr = el('tr'); tr.appendChild(el('th', '', h)); tr.appendChild(el('td', 'big', v)); t.appendChild(tr);
      });
      wout.appendChild(t);
      wout.appendChild(el('p', 'note', L("Measured without her bits your qubits give random letters: they alone carry nothing, which is why teleportation never sends anything faster than light. A wrong number or a wrong key gives noise too.", "Виміряні без її бітів, ваші кубіти дають випадкові літери: самі по собі вони нічого не несуть, тому телепортація ніколи не передає нічого швидше за світло. Неправильний номер або неправильний ключ теж дають шум.", "Ohne ihre Bits gemessen, geben Ihre Qubits zufällige Buchstaben: Allein tragen sie nichts, weshalb Teleportation nie etwas schneller als das Licht sendet. Eine falsche Nummer oder ein falscher Schlüssel gibt ebenfalls Rauschen.", "Mesurés sans ses bits, vos qubits donnent des lettres au hasard : seuls, ils ne portent rien, et c’est pourquoi la téléportation n’envoie jamais rien plus vite que la lumière. Un mauvais numéro ou une mauvaise clé donne aussi du bruit.", "Medidos sin sus bits, sus cúbits dan letras al azar: solos no llevan nada, y por eso la teletransportación nunca envía nada más rápido que la luz. Un número o una clave equivocados también dan ruido.", "إذا قِيست كيوبتاتك من دون بتّاتها أعطت أحرفًا عشوائية: وحدها لا تحمل شيئًا، ولهذا لا يرسل النقل الآني أي شيء أسرع من الضوء. والرقم الخاطئ أو المفتاح الخاطئ يعطي ضجيجًا أيضًا.")));
      n.value = wn.value = +wn.value + 1;
    } catch (e) { werr.textContent = e.message; }
  };
  go.addEventListener('click', receive);
  said.addEventListener('keydown', (e) => { if (e.key === 'Enter') receive(); });
}

function route(box) {
  const h = hashArgs();
  try {
    if (h.a) return alice(box, duo.parseKey(h.a));
    if (h.k) return bob(box, duo.parseKey(h.k));
  } catch (e) { /* a broken key in the address: start again */ }
  start(box);
}

document.querySelectorAll('.game-duo').forEach((box) => {
  box.classList.add('widget');
  route(box);
  window.addEventListener('hashchange', () => route(box));
});
