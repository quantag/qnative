// A small state-vector simulator for the Quantum Dojo world.
//
// Up to 3 qubits are enough for every station (teleportation uses 3). Amplitudes are kept as pairs of numbers
// [re, im]; basis index bit q is qubit q (qubit 0 is the lowest bit). Nothing here touches the game, so the
// same file runs in Minecraft and in Node for the tests.

const S = Math.SQRT1_2;

export class Register {
  /** @param {number} n number of qubits (1 to 3) */
  constructor(n) {
    if (!(n >= 1 && n <= 3)) throw new RangeError("1 to 3 qubits");
    this.n = n;
    /** @type {number[]} */
    this.re = new Array(1 << n).fill(0);
    /** @type {number[]} */
    this.im = new Array(1 << n).fill(0);
    this.re[0] = 1;
  }

  reset() {
    this.re.fill(0);
    this.im.fill(0);
    this.re[0] = 1;
  }

  /** @returns {Register} */
  clone() {
    const r = new Register(this.n);
    r.re = this.re.slice();
    r.im = this.im.slice();
    return r;
  }

  /**
   * Applies a 2x2 matrix [[a, b], [c, d]] (complex entries as [re, im]) to qubit q.
   * @param {number} q
   * @param {number[][]} m four complex numbers a, b, c, d
   */
  apply1(q, m) {
    this.check(q);
    const [a, b, c, d] = m;
    const bit = 1 << q;
    for (let i = 0; i < this.re.length; i++) {
      if (i & bit) continue;
      const j = i | bit;
      const r0 = this.re[i], i0 = this.im[i], r1 = this.re[j], i1 = this.im[j];
      this.re[i] = a[0] * r0 - a[1] * i0 + b[0] * r1 - b[1] * i1;
      this.im[i] = a[0] * i0 + a[1] * r0 + b[0] * i1 + b[1] * r1;
      this.re[j] = c[0] * r0 - c[1] * i0 + d[0] * r1 - d[1] * i1;
      this.im[j] = c[0] * i0 + c[1] * r0 + d[0] * i1 + d[1] * r1;
    }
  }

  /** @param {number} q */
  x(q) { this.apply1(q, [[0, 0], [1, 0], [1, 0], [0, 0]]); }
  /** @param {number} q */
  z(q) { this.apply1(q, [[1, 0], [0, 0], [0, 0], [-1, 0]]); }
  /** @param {number} q */
  h(q) { this.apply1(q, [[S, 0], [S, 0], [S, 0], [-S, 0]]); }
  /** @param {number} q */
  s(q) { this.apply1(q, [[1, 0], [0, 0], [0, 0], [0, 1]]); }
  /**
   * Rotation about Y by angle t: used to prepare secret messages.
   * @param {number} q @param {number} t
   */
  ry(q, t) {
    const c = Math.cos(t / 2), s = Math.sin(t / 2);
    this.apply1(q, [[c, 0], [-s, 0], [s, 0], [c, 0]]);
  }

  /**
   * Controlled NOT: flips `target` where `control` is 1.
   * @param {number} control @param {number} target
   */
  cx(control, target) {
    this.check(control);
    this.check(target);
    if (control === target) throw new RangeError("control and target must differ");
    const cb = 1 << control, tb = 1 << target;
    for (let i = 0; i < this.re.length; i++) {
      if (!(i & cb) || (i & tb)) continue;
      const j = i | tb;
      [this.re[i], this.re[j]] = [this.re[j], this.re[i]];
      [this.im[i], this.im[j]] = [this.im[j], this.im[i]];
    }
  }

  /** @param {number} i */
  prob(i) { return this.re[i] * this.re[i] + this.im[i] * this.im[i]; }

  /**
   * Probability that qubit q is measured as 1.
   * @param {number} q
   */
  p1(q) {
    this.check(q);
    let p = 0;
    for (let i = 0; i < this.re.length; i++) if (i & (1 << q)) p += this.prob(i);
    return p;
  }

  /**
   * Relative phase of qubit q in a product state: +1, -1, or 0 when it has no clear sign
   * (a definite 0 or 1, an entangled qubit, or a complex phase).
   * @param {number} q
   * @returns {number}
   */
  phaseSign(q) {
    const bit = 1 << q;
    let best = -1, bi = 0;
    for (let i = 0; i < this.re.length; i++) {
      if (i & bit) continue;
      const w = this.prob(i) * this.prob(i | bit);
      if (w > best) { best = w; bi = i; }
    }
    if (best < 1e-6) return 0;
    const j = bi | bit;
    // sign of Re(conj(a0) * a1)
    const dot = this.re[bi] * this.re[j] + this.im[bi] * this.im[j];
    const cross = this.re[bi] * this.im[j] - this.im[bi] * this.re[j];
    if (Math.abs(cross) > 1e-6 * Math.max(1, Math.abs(dot))) return 0;
    return dot > 0 ? 1 : -1;
  }

  /**
   * Measures qubit q and collapses the state.
   * @param {number} q
   * @param {() => number} [rand]
   * @returns {0 | 1}
   */
  measure(q, rand = Math.random) {
    const p = this.p1(q);
    const out = rand() < p ? 1 : 0;
    const bit = 1 << q;
    const keep = out ? p : 1 - p;
    const norm = keep > 0 ? 1 / Math.sqrt(keep) : 0;
    for (let i = 0; i < this.re.length; i++) {
      if (((i & bit) ? 1 : 0) === out) {
        this.re[i] *= norm;
        this.im[i] *= norm;
      } else {
        this.re[i] = 0;
        this.im[i] = 0;
      }
    }
    return out;
  }

  /**
   * |<other|this>|^2, the overlap of two states on the same number of qubits.
   * @param {Register} o
   */
  fidelity(o) {
    let r = 0, im = 0;
    for (let i = 0; i < this.re.length; i++) {
      r += o.re[i] * this.re[i] + o.im[i] * this.im[i];
      im += o.re[i] * this.im[i] - o.im[i] * this.re[i];
    }
    return r * r + im * im;
  }

  /**
   * The reduced state of qubit q as a Bloch vector [x, y, z]; length 1 for a pure single-qubit state.
   * @param {number} q
   * @returns {number[]}
   */
  bloch(q) {
    const bit = 1 << q;
    let x = 0, y = 0, z = 0;
    for (let i = 0; i < this.re.length; i++) {
      if (i & bit) continue;
      const j = i | bit;
      const p0 = this.prob(i), p1 = this.prob(j);
      z += p0 - p1;
      // rho01 = a_i * conj(a_j)
      const re01 = this.re[i] * this.re[j] + this.im[i] * this.im[j];
      const im01 = this.im[i] * this.re[j] - this.re[i] * this.im[j];
      x += 2 * re01;
      y += -2 * im01;
    }
    return [x, y, z];
  }

  /** @param {number} q */
  check(q) {
    if (!(Number.isInteger(q) && q >= 0 && q < this.n)) throw new RangeError(`no qubit ${q}`);
  }
}
