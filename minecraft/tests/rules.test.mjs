import test from "node:test";
import assert from "node:assert/strict";
import { Station, STATION_IDS, BUTTONS, quiz } from "../behavior_pack/scripts/stations.js";
import { Duel, TASKS, DUEL_BUTTONS } from "../behavior_pack/scripts/duel.js";
import { Register } from "../behavior_pack/scripts/sim.js";

const goal = (ev) => ev.some((e) => e.goal);
const play = (st, ...actions) => actions.flatMap((a) => st.press(a));

test("station 1: X makes the lantern red", () => {
  const st = new Station("flip");
  assert.ok(goal(st.press("X")));
  assert.ok(!goal(play(st, "RESET")));
});

test("station 2: six looks at a half-half lantern", () => {
  const st = new Station("super");
  assert.equal(st.press("LOOK")[0].say, "super.notHalf");
  let ev = [];
  for (let i = 0; i < 6; i++) ev = play(st, "H", "LOOK");
  assert.ok(goal(ev));
  assert.equal(st.count[0] + st.count[1], 6);
});

test("station 3: red for sure with H and Z only", () => {
  const st = new Station("wave");
  assert.ok(!goal(play(st, "H", "H")));
  assert.equal(st.reg.p1(0) < 1e-9, true);
  assert.ok(goal(play(st, "RESET", "H", "Z", "H")));
  assert.deepEqual(st.press("X"), [], "no X at this station");
});

test("station 4: twins agree four times", () => {
  const st = new Station("twins");
  assert.equal(st.press("LOOK")[0].say, "twins.notTwins");
  let ev = [];
  for (let i = 0; i < 4; i++) {
    ev = play(st, "H", "LINK", "LOOK");
    const m = ev.find((e) => e.measured).measured;
    assert.equal(m[0], m[1]);
  }
  assert.ok(goal(ev));
});

test("station 5: teleportation works with the right fixes and fails with wrong ones", () => {
  for (let i = 0; i < 300; i++) {
    const st = new Station("tele");
    assert.equal(st.press("TWINS")[0].say, "tele.needSecret");
    play(st, "SECRET");
    assert.equal(st.press("SPELL")[0].say, "tele.needTwins");
    assert.equal(st.lanterns()[0].p1, -1, "the secret is hidden");
    play(st, "TWINS", "SPELL");
    const look = st.press("LOOK");
    assert.ok(look[0].fly);
    assert.equal(st.press("CHECK")[0].say, "tele.waitBits", "Bob waits for Lumi");
    st.arrived();
    const [m, a] = st.bits;
    const right = [...(m ? ["Z"] : []), ...(a ? ["X"] : [])];
    if (i % 2) {
      // a wrong fix: one spell too many
      play(st, ...right, "X");
      assert.equal(st.press("CHECK")[0].say, "tele.wrong");
      play(st, "X");
    } else {
      play(st, ...right);
    }
    assert.ok(goal(st.press("CHECK")), `bits ${m}${a}`);
  }
});

test("every station has buttons and a quiz whose answers exist", () => {
  for (const id of STATION_IDS) {
    const q = quiz(id);
    assert.equal(q.answers.length, 3);
  }
  for (const list of Object.values(BUTTONS)) for (const b of list) assert.equal(b.length, 3);
});

test("duel: each task's solution passes its check and nothing else does by accident", () => {
  for (const task of TASKS) {
    const r = new Register(2);
    let usedX = false;
    for (const a of task.solution) {
      if (a === "HA") r.h(0); if (a === "XA") { r.x(0); usedX = true; } if (a === "ZA") r.z(0); if (a === "XB") r.x(1); if (a === "LINK") r.cx(0, 1);
    }
    assert.ok(task.check(r, usedX), task.id);
    assert.ok(!task.check(new Register(2), false), `${task.id} is not already done at the start`);
  }
  assert.ok(TASKS.length >= 5);
  assert.equal(DUEL_BUTTONS.length, 7);
});

test("duel: the Count wins alone, a player who knows the spells beats him", () => {
  // the Count alone
  const d = new Duel(true);
  let t = 0;
  d.start(t);
  while (!d.over && t < 600) { t += 0.5; d.tick(t); }
  assert.ok(d.over);
  assert.equal(d.score.red, 3);

  // a quick player: casts the solution right after each round starts
  const e = new Duel(true);
  t = 0;
  e.start(t);
  while (!e.over && t < 600) {
    const task = e.task;
    for (const a of task.solution) e.press("blue", a, t);
    const ev = e.press("blue", "DONE", t);
    assert.ok(ev.some((x) => x.winner === "blue"), `quick answer to ${task.id}`);
    t += 1;
    e.tick(t);
  }
  assert.equal(e.score.blue, 3);
});

test("duel: a wrong DONE locks the side for 3 seconds", () => {
  const d = new Duel(false);
  d.start(0);
  assert.equal(d.press("blue", "DONE", 1)[0].say, "duel.notYet");
  assert.equal(d.press("blue", "HA", 2)[0].say, "duel.notYet");
  assert.notEqual(d.press("blue", "HA", 4.5)[0].say, "duel.notYet");
  assert.equal(new Duel(false).press("blue", "HA", 0)[0].say, "duel.notRunning");
});
