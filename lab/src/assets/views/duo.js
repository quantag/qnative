/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Lab: teleportation for two players, each on their own device. Alice makes a session key and gives it to Bob;
   after each teleportation she says her two bits to him. The page keeps its state in the address (#a=KEY or #k=KEY),
   nothing is stored or sent. How the key stands in for the Bell pairs: duo-core.js. */
import * as duo from './duo-core.js';

const Q = window.QNativeLearn, el = Q.el;
const button = (text, cls) => { const b = el('button', cls || '', text); b.type = 'button'; return b; };
const CORR = [['Nothing', 0, 0], ['X', 1, 0], ['Z', 0, 1], ['X then Z', 1, 1]];

function sphere(size) {
  const c = el('canvas'); c.style.width = c.style.height = size + 'px'; c.setAttribute('role', 'img');
  const g = Q.canvas2d(c, size, size);
  return {
    canvas: c,
    draw(vectors, label) {
      const R = size * 0.38, cx = size / 2, cy = size / 2, fg = Q.css('--fg-muted');
      c.setAttribute('aria-label', label || 'Bloch sphere');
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
  box.appendChild(el('div', 'widget__title', 'Teleport with a friend'));
  box.appendChild(el('p', '', 'Two players, two phones or computers, one call or chat between you. Alice makes a session and tells Bob its key; then she teleports states and words to him and says her two bits for each qubit.'));
  const row = el('div', 'row'), a = button('I am Alice: make a session', 'primary'), b = button('I am Bob: I have a key');
  const key = el('input'); key.placeholder = 'K7QX-4M2P'; key.className = 'duo__key'; key.setAttribute('aria-label', 'Session key');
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
  box.appendChild(el('div', 'widget__title', role === 'a' ? 'You are Alice' : 'You are Bob'));
  const row = el('div', 'row duo__head');
  row.appendChild(el('span', 'note', 'Session key'));
  row.appendChild(el('span', 'big', duo.formatKey(key)));
  if (role === 'a') {
    const link = location.href.split('#')[0] + '#k=' + key, copy = button('Copy Bob\'s link');
    copy.addEventListener('click', async () => {
      try {
        if (navigator.share && matchMedia('(pointer: coarse)').matches) await navigator.share({ title: 'Teleport with me', url: link });
        else { await navigator.clipboard.writeText(link); copy.textContent = 'Copied'; setTimeout(() => { copy.textContent = 'Copy Bob\'s link'; }, 1500); }
      } catch (e) { prompt('Bob\'s link', link); }
    });
    row.appendChild(copy);
  }
  const leave = button('Leave the session');
  leave.addEventListener('click', () => { history.replaceState(null, '', location.pathname + location.search); route(box); });
  row.appendChild(leave);
  box.appendChild(row);
  box.appendChild(el('p', 'note', other));
}

/* ---------- Alice ---------- */
function alice(box, key) {
  header(box, 'a', key, 'Give Bob this key (say it, or send him the link). Keep the page open: the number of each message counts on.');
  const [ps, pw] = tabs(box, ['Send a state', 'Send a word']);
  let n = +(hashArgs().n || 1);
  const next = () => { n++; setHash({ a: key, n }); };

  // a state
  const grid = el('div', 'game__grid'), sp = sphere(220), side = el('div'), choose = el('div', 'row'), out = el('div');
  side.appendChild(el('p', '', 'Pick the state of your qubit. The page runs the protocol: your qubit and your half of the Bell pair go through cx and h, and you measure both.'));
  side.appendChild(choose); side.appendChild(out);
  grid.appendChild(sp.canvas); grid.appendChild(side); ps.appendChild(grid);
  sp.draw([], 'Bloch sphere');
  duo.STATES.forEach((s, i) => {
    const b = button(s.name); choose.appendChild(b);
    b.addEventListener('click', () => {
      const [m0, m1] = duo.sendState(key, n, i);
      sp.draw([{ r: duo.blochOf(i), color: Q.css('--accent') }], 'Your state ' + s.name);
      out.innerHTML = '';
      out.appendChild(say(`Say to Bob: <b>message ${n}</b>, bits <b class="big">${m0} ${m1}</b>`));
      out.appendChild(el('p', 'note', `You sent ${s.name}. Your two bits came out at random: each pair is as likely, whatever the state, so Bob learns nothing from them alone. ` +
        'Your own qubit is gone: measuring it destroyed it. Ask Bob which state he got, then pick the next one.'));
      next();
    });
  });

  // a word
  const row = el('div', 'row'), word = el('input'), go = button('Teleport', 'primary'), wout = el('div'), werr = el('div', 'err');
  word.maxLength = duo.WORD_MAX; word.placeholder = 'Hello'; word.setAttribute('aria-label', 'Word');
  pw.appendChild(el('p', '', `A word of up to ${duo.WORD_MAX} letters, one bit per qubit, 8 qubits a letter. For each qubit you say two bits: 4 hex digits a letter.`));
  row.appendChild(word); row.appendChild(go); pw.appendChild(row); pw.appendChild(werr); pw.appendChild(wout);
  const send = () => {
    werr.textContent = ''; wout.innerHTML = '';
    try {
      const said = duo.sendWord(key, n, word.value);
      wout.appendChild(say(`Say to Bob: <b>message ${n}</b>: <b class="big">${said}</b>`));
      wout.appendChild(el('p', 'note', 'Each letter costs 8 Bell pairs and 16 bits said: teleportation is no cheaper than the phone for ordinary data. Its point is moving quantum states, which cannot be copied or read out.'));
      next();
    } catch (e) { werr.textContent = e.message; }
  };
  go.addEventListener('click', send);
  word.addEventListener('keydown', (e) => { if (e.key === 'Enter') send(); });
}

/* ---------- Bob ---------- */
function bob(box, key) {
  header(box, 'b', key, 'Alice tells you the number of each message and her bits. Your half of each Bell pair is on this page; without her bits it is noise.');
  const [ps, pw] = tabs(box, ['Receive a state', 'Receive a word']);
  let score = 0, played = 0;

  // a state
  const form = el('div', 'row'), n = numberInput(1), bits = [0, 0].map(() => button('0')), get = button('Receive', 'primary');
  bits.forEach((b) => b.addEventListener('click', () => { b.textContent = b.textContent === '0' ? '1' : '0'; }));
  form.appendChild(el('span', '', 'Message')); form.appendChild(n);
  form.appendChild(el('span', '', 'Alice\'s bits')); bits.forEach((b) => form.appendChild(b)); form.appendChild(get);
  ps.appendChild(form);
  const grid = el('div', 'game__grid'), sp = sphere(220), side = el('div'), choose = el('div', 'row'), verdict = el('p'), tally = el('p', 'note');
  side.appendChild(el('p', '', 'The orange arrow is your qubit now. Pick the correction that Alice\'s bits call for.'));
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
      sp.draw([{ r: r.after, color: Q.css('--warm'), width: 4 }], 'Your qubit after the correction');
      const near = duo.STATES.map((s, i) => [r.after.reduce((a, v, k) => a + v * duo.blochOf(i)[k], 0), s.name]).sort((p, q) => q[0] - p[0])[0][1];
      verdict.innerHTML = (ok ? '<b style="color:#3CC47C">Right correction.</b> ' : '<b style="color:#EE443F">Not the correction her bits call for.</b> ') +
        `Your qubit is now ${near}. Ask Alice which state she sent. ` +
        `The rule: X if her second bit is 1, then Z if her first bit is 1; for bits ${cur.m0} ${cur.m1} that is ${CORR[cur.m1 + 2 * cur.m0][0]}.`;
      tally.textContent = `Score: ${score} of ${played}.`;
      n.value = wn.value = +n.value + 1; bits.forEach((b) => { b.textContent = '0'; });
    });
  });
  get.addEventListener('click', () => {
    const k = +n.value, m0 = +bits[0].textContent, m1 = +bits[1].textContent, s = duo.stateFrom(key, k, m0, m1);
    cur = { s, m0, m1, done: false };
    grid.hidden = false; verdict.textContent = '';
    [...choose.children].forEach((c) => { c.disabled = false; });
    sp.draw([{ r: duo.protocol(Q, s, m0, m1, 0, 0).before, color: Q.css('--warm'), dash: true }], 'Your qubit before the correction');
  });

  // a word
  const wrow = el('div', 'row'), wn = numberInput(1), said = el('input'), go = button('Receive', 'primary'), wout = el('div'), werr = el('div', 'err');
  said.placeholder = '3F2A 1B07'; said.className = 'duo__hex'; said.setAttribute('aria-label', 'Alice\'s bits in hex');
  wrow.appendChild(el('span', '', 'Message')); wrow.appendChild(wn); wrow.appendChild(said); wrow.appendChild(go);
  pw.appendChild(wrow); pw.appendChild(werr); pw.appendChild(wout);
  const receive = () => {
    werr.textContent = ''; wout.innerHTML = '';
    try {
      const r = duo.receiveWord(key, +wn.value, said.value);
      const t = el('table', 'data');
      [['Your qubits measured as they are', r.raw], ['Corrected with Alice\'s bits', r.text]].forEach(([h, v]) => {
        const tr = el('tr'); tr.appendChild(el('th', '', h)); tr.appendChild(el('td', 'big', v)); t.appendChild(tr);
      });
      wout.appendChild(t);
      wout.appendChild(el('p', 'note', 'Measured without her bits your qubits give random letters: they alone carry nothing, which is why teleportation never sends anything faster than light. A wrong number or a wrong key gives noise too.'));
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
