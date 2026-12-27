/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Lab: teleportation for two players on two devices, with no server. No DOM here (tested in lab/tests).

   Teleportation needs two resources: a Bell pair shared in advance, and two classical bits per qubit sent after
   Alice's measurement. A static web page has no channel between two browsers, so:
   - the session key stands in for the Bell pairs: Alice makes it, Bob gets it before the game, and alone it says
     nothing about any state;
   - the two bits travel the way they must in the real protocol, by an ordinary channel: Alice says them to Bob.
   Her bits are uniformly random whatever she sends (as in the protocol: each pair with probability 1/4), so the bits
   alone say nothing either; with the key, Bob's page puts his qubit in Alice's state up to the known Pauli error, and
   the circuit of the protocol is run on the simulator. A page without a server can only carry what the players say,
   so a state is one of four (|0>, |1>, |+>, |->): two bits per qubit, the protocol's own cost. */

const ALPH = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';           // Crockford base 32: no I, L, O, U
/* the page's language (<html lang>), English outside a browser; L(en, uk, de, fr, es, ar) picks the text */
const LANG = (typeof document !== 'undefined' && document.documentElement.lang) || 'en';
export function L(en, uk, de, fr, es, ar) { const v = { uk, de, fr, es, ar }[LANG]; return v === undefined ? en : v; }
export const KEY_LEN = 8;                                    // 40 bits

export function newKey(random = (n) => crypto.getRandomValues(new Uint8Array(n))) {
  return Array.from(random(KEY_LEN), (b) => ALPH[b & 31]).join('');
}
export function parseKey(text) {
  const k = String(text || '').toUpperCase().replace(/[\s-]/g, '').replace(/O/g, '0').replace(/[IL]/g, '1');
  if (k.length !== KEY_LEN || [...k].some((c) => !ALPH.includes(c))) throw new Error(L('A key is ' + KEY_LEN + ' letters and digits, like K7QX-4M2P', 'Ключ — це ' + KEY_LEN + ' літер і цифр, наприклад K7QX-4M2P', 'Ein Schlüssel hat ' + KEY_LEN + ' Buchstaben und Ziffern, etwa K7QX-4M2P', 'Une clé a ' + KEY_LEN + ' lettres et chiffres, par exemple K7QX-4M2P', 'Una clave tiene ' + KEY_LEN + ' letras y cifras, por ejemplo K7QX-4M2P', 'المفتاح ' + KEY_LEN + ' أحرف وأرقام، مثل K7QX-4M2P'));
  return k;
}
export function formatKey(k) { return k.slice(0, 4) + '-' + k.slice(4); }

function fmix(h) {                                           // murmur3 finaliser
  h ^= h >>> 16; h = Math.imul(h, 0x85ebca6b); h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35); h ^= h >>> 16; return h >>> 0;
}
/* bit i of the shared randomness of message n: what the Bell pairs of that message decide */
export function pad(key, n, i) {
  let h = 0x2545f491;
  for (const c of key) h = fmix(h ^ (ALPH.indexOf(c) + 0x9e3779b9));
  h = fmix(h ^ Math.imul(n + 1, 0x27d4eb2f));
  h = fmix(h ^ Math.imul(i + 1, 0x165667b1));
  return h & 1;
}

export const STATES = [
  { name: '|0⟩', theta: 0, phi: 0 }, { name: '|1⟩', theta: Math.PI, phi: 0 },
  { name: '|+⟩', theta: Math.PI / 2, phi: 0 }, { name: '|−⟩', theta: Math.PI / 2, phi: Math.PI },
];

/* a state: Alice's two bits [bit of qubit 0, bit of qubit 1] for state s in message n */
export function sendState(key, n, s) { return [(s >> 1) ^ pad(key, n, 0), (s & 1) ^ pad(key, n, 1)]; }
export function stateFrom(key, n, m0, m1) { return ((m0 ^ pad(key, n, 0)) << 1) | (m1 ^ pad(key, n, 1)); }

/* a word: each bit of each byte is a qubit in |0> or |1>, two bits from Alice per qubit, 16 per letter, said in hex */
export const WORD_MAX = 8;
export function sendWord(key, n, text) {
  const bytes = [...String(text)].map((c) => c.charCodeAt(0));
  if (!bytes.length) throw new Error(L('Type a word', 'Введіть слово', 'Tippen Sie ein Wort', 'Tapez un mot', 'Escriba una palabra', 'اكتب كلمة'));
  if (bytes.length > WORD_MAX) throw new Error(L('Up to ' + WORD_MAX + ' letters: each one is 16 bits to say', 'До ' + WORD_MAX + ' літер: кожна — це 16 бітів, які треба сказати', 'Höchstens ' + WORD_MAX + ' Buchstaben: jeder sind 16 Bits zum Ansagen', 'Au plus ' + WORD_MAX + ' lettres : chacune fait 16 bits à dire', 'Hasta ' + WORD_MAX + ' letras: cada una son 16 bits que decir', 'حتى ' + WORD_MAX + ' أحرف: كل حرف 16 بتًا تُقال'));
  if (bytes.some((b) => b < 32 || b > 126)) throw new Error(L('Latin letters, digits and signs only', 'Лише латинські літери, цифри та знаки', 'Nur lateinische Buchstaben, Ziffern und Zeichen', 'Lettres latines, chiffres et signes uniquement', 'Solo letras latinas, cifras y signos', 'حروف لاتينية وأرقام ورموز فقط'));
  let bits = '';
  bytes.forEach((byte, k) => {
    for (let j = 7; j >= 0; j--) {
      const q = 8 * k + (7 - j), b = (byte >> j) & 1;
      bits += pad(key, n, 2 * q) + '' + (b ^ pad(key, n, 2 * q + 1));          // m0 (phase, random), m1
    }
  });
  return hex(bits);
}
function hex(bits) {
  let out = '';
  for (let i = 0; i < bits.length; i += 4) out += parseInt(bits.slice(i, i + 4), 2).toString(16).toUpperCase();
  return out.match(/.{1,4}/g).join(' ');
}
/* Bob's side: {raw: what his qubits give measured before any correction, text: after the corrections} */
export function receiveWord(key, n, said) {
  const h = String(said).toUpperCase().replace(/\s/g, '');
  if (!h || /[^0-9A-F]/.test(h) || h.length % 4) throw new Error(L('Alice says 4 hex digits (0-9, A-F) per letter', 'Аліса називає 4 шістнадцяткові цифри (0-9, A-F) на літеру', 'Alice sagt 4 Hexziffern (0-9, A-F) pro Buchstabe', 'Alice dit 4 chiffres hexadécimaux (0-9, A-F) par lettre', 'Alice dice 4 cifras hexadecimales (0-9, A-F) por letra', 'تقول أليس 4 أرقام سداسية عشرية (0-9، A-F) لكل حرف'));
  const bits = [...h].map((c) => parseInt(c, 16).toString(2).padStart(4, '0')).join('');
  let raw = '', text = '';
  for (let k = 0; k < bits.length / 16; k++) {
    let r = 0, t = 0;
    for (let j = 0; j < 8; j++) {
      const q = 8 * k + j, m1 = +bits[16 * k + 2 * j + 1];
      const measured = pad(key, n, 2 * q + 1);   // Bob's qubit is X^m1 |b>, b = m1 ^ pad: measured it gives the pad bit
      r = (r << 1) | measured; t = (t << 1) | (measured ^ m1);
    }
    raw += r >= 32 && r < 127 ? String.fromCharCode(r) : '·';
    text += t >= 32 && t < 127 ? String.fromCharCode(t) : '·';
  }
  return { raw, text };
}

/* The protocol on the simulator Q (window.QNativeLearn): Alice's qubit 0 in state s, the Bell pair on 1 and 2,
   cx 0 1; h 0, her qubits found as m0, m1. Returns Bob's qubit 2 as a Bloch vector, before and after (x, z). */
export function protocol(Q, s, m0, m1, x, z) {
  const re = new Float64Array(8), im = new Float64Array(8), st = STATES[s];
  re[0] = 1;
  const op = (m, t, c = []) => Q.apply(re, im, { m, t, c });
  op(Q.rot('ry', st.theta), 0); op(Q.rot('rz', st.phi), 0);
  op(Q.gates.h, 1); op(Q.gates.x, 2, [1]);
  op(Q.gates.x, 1, [0]); op(Q.gates.h, 0);
  let norm = 0;
  for (let i = 0; i < 8; i++) {
    if ((i & 1) !== m0 || ((i >> 1) & 1) !== m1) { re[i] = 0; im[i] = 0; } else norm += re[i] * re[i] + im[i] * im[i];
  }
  norm = Math.sqrt(norm);
  for (let i = 0; i < 8; i++) { re[i] /= norm; im[i] /= norm; }
  const bloch = () => {
    const base = m0 | (m1 << 1), a = [re[base], im[base]], b = [re[base | 4], im[base | 4]];
    return [2 * (a[0] * b[0] + a[1] * b[1]), 2 * (a[0] * b[1] - a[1] * b[0]), a[0] * a[0] + a[1] * a[1] - b[0] * b[0] - b[1] * b[1]];
  };
  const before = bloch();
  if (x) op(Q.gates.x, 2);
  if (z) op(Q.gates.z, 2);
  return { before, after: bloch() };
}
export function blochOf(s) { const t = STATES[s]; return [Math.sin(t.theta) * Math.cos(t.phi), Math.sin(t.theta) * Math.sin(t.phi), Math.cos(t.theta)]; }
