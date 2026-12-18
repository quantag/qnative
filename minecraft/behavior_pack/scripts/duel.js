// The duel in the dojo: the exam for the Yellow Belt.
//
// Two sides, BLUE and RED, each with two lanterns (A and B) and the same buttons. Sensei Ket gives a task; the first
// side that reaches it and presses DONE wins the round. A wrong DONE locks that side for 3 seconds. Three rounds win.
// Alone, the player takes BLUE and Count Decoherence plays RED: he casts the right spells at his own pace and
// sometimes makes a mistake, so a quick player who knows the spells beats him.

import { Register } from "./sim.js";

export const SIDES = ["blue", "red"];

/** Buttons of each side: [action, English sign text, German sign text]. @type {[string, string, string][]} */
export const DUEL_BUTTONS = [
  ["HA", "H on A", "H auf A"],
  ["XA", "X on A", "X auf A"],
  ["ZA", "Z on A", "Z auf A"],
  ["XB", "X on B", "X auf B"],
  ["LINK", "LINK", "VERBIND"],
  ["RESET", "RESET", "NEU"],
  ["DONE", "DONE", "FERTIG"],
];

const EPS = 1e-6;

/**
 * Tasks: `check` looks at a side's lanterns, `solution` is what the Count casts.
 * @type {{ id: string, check: (r: Register, usedXA: boolean) => boolean, solution: string[] }[]}
 */
export const TASKS = [
  { id: "red", check: (r) => r.prob(1) > 1 - EPS, solution: ["XA"] },
  { id: "half", check: (r) => Math.abs(r.prob(0) - 0.5) < 0.01 && Math.abs(r.prob(1) - 0.5) < 0.01, solution: ["HA"] },
  { id: "redNoX", check: (r, usedXA) => !usedXA && r.prob(1) > 1 - EPS, solution: ["HA", "ZA", "HA"] },
  {
    id: "same",
    check: (r) => r.prob(0) + r.prob(3) > 1 - EPS && Math.abs(r.prob(0) - 0.5) < 0.01,
    solution: ["HA", "LINK"],
  },
  {
    id: "diff",
    check: (r) => r.prob(1) + r.prob(2) > 1 - EPS && Math.abs(r.prob(1) - 0.5) < 0.01,
    solution: ["HA", "LINK", "XB"],
  },
  { id: "bothRed", check: (r) => r.prob(3) > 1 - EPS, solution: ["XA", "XB"] },
  {
    id: "halfTwist",
    check: (r) => r.p1(1) < EPS && Math.abs(r.p1(0) - 0.5) < 0.01 && r.phaseSign(0) === -1,
    solution: ["HA", "ZA"],
  },
];

/** Wrong spells the Count may cast by mistake. */
const SLIPS = ["XA", "ZA", "XB", "HA"];

/**
 * @typedef {{ say: string, args?: (string|number)[], side?: string, sound?: string, task?: string,
 *             winner?: string, countMove?: string, roundOver?: boolean, over?: boolean }} DuelEvent
 */

export class Duel {
  /**
   * @param {boolean} solo true: the Count plays RED
   * @param {() => number} [rand]
   */
  constructor(solo, rand = Math.random) {
    this.solo = solo;
    this.rand = rand;
    /** @type {Record<string, Register>} */
    this.reg = { blue: new Register(2), red: new Register(2) };
    /** @type {Record<string, boolean>} */
    this.usedXA = { blue: false, red: false };
    /** @type {Record<string, number>} */
    this.lockedUntil = { blue: 0, red: 0 };
    /** @type {Record<string, number>} */
    this.score = { blue: 0, red: 0 };
    this.round = 0;
    this.running = false;
    this.over = false;
    /** @type {typeof TASKS[number] | null} */
    this.task = null;
    this.order = shuffle(TASKS.slice(), rand);
    /** the Count's plan for this round: [time, action] */
    /** @type {[number, string][]} */
    this.plan = [];
  }

  /**
   * Starts the duel and its first round.
   * @param {number} now seconds
   * @returns {DuelEvent[]}
   */
  start(now) {
    this.running = true;
    return this.nextRound(now);
  }

  /** @param {number} now @returns {DuelEvent[]} */
  nextRound(now) {
    this.round++;
    this.task = this.order[(this.round - 1) % this.order.length];
    for (const s of SIDES) {
      this.reg[s].reset();
      this.usedXA[s] = false;
      this.lockedUntil[s] = 0;
    }
    this.plan = this.solo ? this.countPlan(now) : [];
    return [{ say: "duel.round", args: [this.round, `task.${this.task.id}`], task: this.task.id, sound: "random.orb" }];
  }

  /**
   * The Count thinks 4 to 7 seconds, then casts one spell every 2 to 3.5 seconds. One time in four he slips in a
   * wrong spell, notices it later and starts over.
   * @param {number} now
   * @returns {[number, string][]}
   */
  countPlan(now) {
    if (!this.task) return [];
    /** @type {[number, string][]} */
    const plan = [];
    let t = now + 4 + 3 * this.rand();
    const step = () => (t += 2 + 1.5 * this.rand());
    if (this.rand() < 0.25) {
      plan.push([t, SLIPS[Math.floor(this.rand() * SLIPS.length)]]);
      plan.push([step(), "DONE"]);
      t += 3.2 + this.rand(); // a wrong DONE locks him for 3 seconds
      plan.push([t, "RESET"]);
      step();
    }
    for (const a of this.task.solution) {
      plan.push([t, a]);
      step();
    }
    plan.push([t, "DONE"]);
    return plan;
  }

  /**
   * A button press on one side.
   * @param {string} side "blue" or "red"
   * @param {string} action
   * @param {number} now seconds
   * @returns {DuelEvent[]}
   */
  press(side, action, now) {
    if (!this.running || !this.task) return [{ say: "duel.notRunning", side }];
    if (now < this.lockedUntil[side]) return [{ say: "duel.notYet", side, sound: "note.bass" }];
    const r = this.reg[side];
    switch (action) {
      case "HA": r.h(0); break;
      case "XA": r.x(0); this.usedXA[side] = true; break;
      case "ZA": r.z(0); break;
      case "XB": r.x(1); break;
      case "LINK": r.cx(0, 1); break;
      case "RESET": r.reset(); this.usedXA[side] = false; break;
      case "DONE": {
        if (this.task.check(r, this.usedXA[side])) return this.winRound(side, now);
        this.lockedUntil[side] = now + 3;
        return [{ say: "duel.notYet", side, sound: "note.bass" }];
      }
      default: return [];
    }
    return [{ say: "", side, sound: "random.click" }];
  }

  /**
   * Time passes: the Count casts his planned spells.
   * @param {number} now
   * @returns {DuelEvent[]}
   */
  tick(now) {
    if (!this.running || !this.solo) return [];
    /** @type {DuelEvent[]} */
    const ev = [];
    while (this.running && this.plan.length && this.plan[0][0] <= now) {
      const [, a] = /** @type {[number, string]} */ (this.plan.shift());
      const roundBefore = this.round;
      const got = this.press("red", a, now);
      if (a !== "DONE" && a !== "RESET") ev.push({ say: "duel.countMove", args: [a], countMove: a });
      ev.push(...got.filter((e) => e.say !== "" && e.say !== "duel.notYet"));
      if (this.round !== roundBefore || this.over) break;
    }
    return ev;
  }

  /** @param {string} side @param {number} now @returns {DuelEvent[]} */
  winRound(side, now) {
    this.score[side]++;
    /** @type {DuelEvent[]} */
    const ev = [{ say: "duel.roundWon", args: [side, this.score.blue, this.score.red], winner: side, roundOver: true, sound: "random.levelup" }];
    if (this.score[side] >= 3) {
      this.running = false;
      this.over = true;
      this.plan = [];
      ev.push({ say: "duel.won", args: [side], winner: side, over: true });
      return ev;
    }
    ev.push(...this.nextRound(now));
    return ev;
  }
}

/**
 * @template T
 * @param {T[]} a
 * @param {() => number} rand
 * @returns {T[]}
 */
function shuffle(a, rand) {
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
