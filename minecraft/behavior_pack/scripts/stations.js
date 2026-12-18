// What happens at each station when a button is pressed. No game objects here: a press returns a list of
// events, and main.js turns them into messages, sounds and blocks. This keeps the rules testable in Node.

import { Register } from "./sim.js";

/**
 * @typedef {{ say?: string, args?: (string|number)[], goal?: boolean, measured?: number[], fly?: boolean,
 *             sound?: string }} Event
 */

/** Button labels: [action, English sign text, German sign text]. @type {Record<string, [string, string, string][]>} */
export const BUTTONS = {
  flip: [["X", "X", "X"], ["RESET", "RESET", "NEU"]],
  super: [["H", "H", "H"], ["LOOK", "LOOK", "SCHAU"], ["RESET", "RESET", "NEU"]],
  wave: [["H", "H", "H"], ["Z", "Z", "Z"], ["RESET", "RESET", "NEU"]],
  twins: [["H", "H on A", "H auf A"], ["LINK", "LINK", "VERBIND"], ["LOOK", "LOOK", "SCHAU"], ["RESET", "RESET", "NEU"]],
  teleA: [["SECRET", "SECRET", "GEHEIM"], ["TWINS", "TWINS", "ZWILLINGE"], ["SPELL", "SPELL", "ZAUBER"], ["LOOK", "LOOK", "SCHAU"]],
  teleB: [["Z", "Z", "Z"], ["X", "X", "X"], ["CHECK", "CHECK", "PRUEF"]],
};

/** The order of the stations along the road; `quiz` names the question keys in text.js. */
export const STATION_IDS = ["flip", "super", "wave", "twins", "tele"];

const EPS = 1e-6;

export class Station {
  /**
   * @param {string} id one of STATION_IDS
   * @param {() => number} [rand]
   */
  constructor(id, rand = Math.random) {
    this.id = id;
    this.rand = rand;
    this.reg = new Register(id === "twins" ? 2 : id === "tele" ? 3 : 1);
    this.count = [0, 0];     // super: how often the Count saw blue / red
    this.looks = 0;          // twins: agreeing looks at real twins
    this.done = false;       // goal reached in this session
    // teleportation
    this.phase = "idle";     // idle, secret, twins, spell, flying, bits
    this.bits = [0, 0];
    this.secret = null;      // Register(1) with the secret state
  }

  /**
   * The lanterns to draw: per lantern, its chance of red, its twist and a label.
   * @returns {{ p1: number, twist: number, label: string }[]}
   */
  lanterns() {
    const r = this.reg;
    if (this.id === "tele") {
      const hide = this.phase === "secret" || this.phase === "twins" || this.phase === "spell";
      return [
        { p1: hide ? -1 : r.p1(0), twist: 0, label: "M" },
        { p1: r.p1(1), twist: 0, label: "A" },
        { p1: r.p1(2), twist: 0, label: "B" },
      ];
    }
    const out = [];
    for (let q = 0; q < r.n; q++) out.push({ p1: r.p1(q), twist: r.phaseSign(q), label: r.n > 1 ? "AB"[q] : "" });
    return out;
  }

  /**
   * @param {string} action
   * @returns {Event[]}
   */
  press(action) {
    switch (this.id) {
      case "flip": return this.pressFlip(action);
      case "super": return this.pressSuper(action);
      case "wave": return this.pressWave(action);
      case "twins": return this.pressTwins(action);
      case "tele": return this.pressTele(action);
    }
    return [];
  }

  /** @param {string} a */
  pressFlip(a) {
    if (a === "RESET") { this.reg.reset(); return []; }
    if (a !== "X") return [];
    this.reg.x(0);
    return this.reg.p1(0) > 1 - EPS ? this.goal("flip.goal") : [{ sound: "random.click" }];
  }

  /** @param {string} a */
  pressSuper(a) {
    const r = this.reg;
    if (a === "RESET") { r.reset(); this.count = [0, 0]; return []; }
    if (a === "H") { r.h(0); return [{ sound: "random.orb" }]; }
    if (a !== "LOOK") return [];
    const p = r.p1(0);
    if (Math.abs(p - 0.5) > 0.01) return [{ say: "super.notHalf" }];
    const out = r.measure(0, this.rand);
    this.count[out]++;
    /** @type {Event[]} */
    const ev = [{ measured: [out], sound: "random.pop" }];
    if (this.count[0] + this.count[1] === 6) ev.push(...this.goal("super.goal", [this.count[0], this.count[1]]));
    return ev;
  }

  /** @param {string} a */
  pressWave(a) {
    const r = this.reg;
    if (a === "RESET") { r.reset(); return []; }
    if (a === "H") r.h(0);
    else if (a === "Z") r.z(0);
    else return [];
    return r.p1(0) > 1 - EPS ? this.goal("wave.goal") : [{ sound: "random.orb" }];
  }

  /** @param {string} a */
  pressTwins(a) {
    const r = this.reg;
    if (a === "RESET") { r.reset(); return []; }
    if (a === "H") { r.h(0); return [{ sound: "random.orb" }]; }
    if (a === "LINK") { r.cx(0, 1); return [{ sound: "random.orb" }]; }
    if (a !== "LOOK") return [];
    const same = r.prob(0) + r.prob(3);
    const twins = same > 1 - EPS && Math.abs(r.prob(0) - 0.5) < 0.01;
    if (!twins) return [{ say: "twins.notTwins" }];
    const m0 = r.measure(0, this.rand);
    const m1 = r.measure(1, this.rand);
    this.looks++;
    /** @type {Event[]} */
    const ev = [{ measured: [m0, m1], sound: "random.pop" }];
    // after a look the twins are plain bits again; make them fresh for the next look
    r.reset();
    if (this.looks === 4) ev.push(...this.goal("twins.goal"));
    return ev;
  }

  /** @param {string} a */
  pressTele(a) {
    const r = this.reg;
    if (a === "SECRET") {
      r.reset();
      this.secret = new Register(1);
      // a state with real amplitudes that is never plain blue or red, nor half-half (X leaves those unchanged),
      // so every wrong fix of Bob's lantern fails the CHECK
      const angles = [Math.PI / 3, (2 * Math.PI) / 3, Math.PI / 4, (3 * Math.PI) / 4];
      const t = angles[Math.floor(this.rand() * angles.length)];
      const flip = this.rand() < 0.5;
      for (const reg of [r, this.secret]) {
        reg.ry(0, t);
        if (flip) reg.z(0);
      }
      this.phase = "secret";
      this.bits = [0, 0];
      return [{ say: "tele.newSecret", sound: "random.orb" }];
    }
    if (a === "TWINS") {
      if (this.phase === "idle") return [{ say: "tele.needSecret" }];
      if (this.phase !== "secret") return [{ say: "tele.twinsDone" }];
      r.h(1);
      r.cx(1, 2);
      this.phase = "twins";
      return [{ say: "tele.twinsDone", sound: "random.orb" }];
    }
    if (a === "SPELL") {
      if (this.phase !== "twins") return [{ say: this.phase === "idle" ? "tele.needSecret" : "tele.needTwins" }];
      r.cx(0, 1);
      r.h(0);
      this.phase = "spell";
      return [{ say: "tele.spellDone", sound: "random.orb" }];
    }
    if (a === "LOOK") {
      if (this.phase !== "spell") {
        return [{ say: this.phase === "idle" ? "tele.needSecret" : this.phase === "secret" ? "tele.needTwins" : "tele.needSpell" }];
      }
      const m = r.measure(0, this.rand);
      const al = r.measure(1, this.rand);
      this.bits = [m, al];
      this.phase = "flying";
      return [{ say: "tele.flying", args: [m, al], measured: [m, al], fly: true }];
    }
    // Bob's buttons
    if (this.phase !== "bits") return [{ say: "tele.waitBits" }];
    if (a === "Z") { r.z(2); return [{ sound: "random.orb" }]; }
    if (a === "X") { r.x(2); return [{ sound: "random.orb" }]; }
    if (a === "CHECK") return this.bobMatches() ? this.goal("tele.goal") : [{ say: "tele.wrong", sound: "note.bass" }];
    return [];
  }

  /** Lumi has landed at Bob's tower. @returns {Event[]} */
  arrived() {
    if (this.phase !== "flying") return [];
    this.phase = "bits";
    return [{ say: "tele.arrived", args: this.bits }];
  }

  /** True when Bob's lantern (qubit 2) holds the secret, up to a global phase. */
  bobMatches() {
    if (!this.secret) return false;
    const b = this.reg.bloch(2), s = this.secret.bloch(0);
    const f = (1 + b[0] * s[0] + b[1] * s[1] + b[2] * s[2]) / 2;
    return f > 0.999;
  }

  /**
   * @param {string} key
   * @param {(string|number)[]} [args]
   * @returns {Event[]}
   */
  goal(key, args = []) {
    this.done = true;
    return [{ say: key, args, goal: true, sound: "random.levelup" }];
  }
}

/**
 * The quiz of a station: question key and answer keys, the first answer is the right one.
 * @param {string} id
 */
export function quiz(id) {
  return { q: `${id}.q`, answers: [`${id}.a1`, `${id}.a2`, `${id}.a3`] };
}
