// Plays the world through the mock game: a player joins, walks the road, passes the stations and wins the belt.
// Run with: node --import ./tests/register.mjs --test tests/
import test from "node:test";
import assert from "node:assert/strict";
import { world, system, Player } from "@minecraft/server";
import { say } from "../behavior_pack/scripts/text.js";
import { layout } from "../behavior_pack/scripts/layout.js";

await import("../behavior_pack/scripts/main.js");

const dim = world.dim;
const right = (id) => (form) => form.buttons.indexOf(say("en", `${id}.a1`));
const area = (o, id) => layout(o).find((a) => a.id === id);

/** @param {Player} p @param {{x:number,y:number,z:number}} pos */
const press = (p, pos) => world.afterEvents.buttonPush.fire({ source: p, block: dim.getBlock(pos), dimension: dim });
const button = (a, action, side) => a.buttons.find((b) => b.action === action && (side === undefined || b.side === side)).pos;
const walk = async (p, a) => { p.location = { x: a.cx + 0.5, y: p.location.y, z: a.box[0].z + 4.5 }; await system.advance(40); };
const column = (l) => Array.from({ length: 8 }, (_, i) => dim.typeAt(l.base.x, l.base.y + i, l.base.z));

const ana = new Player("Ana", { x: 0.5, y: 0, z: 0.5 });
world.players.push(ana);
const o = { x: 0, y: 0, z: 0 };

test("the first player sets the origin, picks a language and hears the story", async () => {
  ana.answers.push(1, 0); // Deutsch, then OK on the story
  world.afterEvents.playerSpawn.fire({ player: ana, initialSpawn: true });
  await system.advance(80);
  assert.deepEqual(world.getDynamicProperty("qd:origin"), o);
  assert.equal(ana.getDynamicProperty("qd:lang"), "de");
  assert.equal(ana.forms[1].title, say("de", "gate.title"));
  assert.ok(dim.commands.includes("gamerule dodaylightcycle false"));
  assert.equal(world.getDynamicProperty("qd:built:gate"), true);
  assert.ok(dim.getEntities({ tags: ["qd_lumi"] }).length === 1, "Lumi is there");
  assert.match(dim.getBlock({ x: 2, y: 1, z: 3 }).sign.text, /QUANTUM DOJO/);
  ana.setDynamicProperty("qd:lang", "en");
});

test("areas far away are not built until a player comes near; unloaded chunks wait", async () => {
  assert.equal(world.getDynamicProperty("qd:built:dojo"), undefined);
  dim.loadedX = [-100, 60];
  ana.location = { x: 62, y: 0, z: 0.5 };
  await system.advance(20);
  assert.equal(world.getDynamicProperty("qd:built:tele"), undefined, "tele is partly outside the loaded chunks");
  dim.loadedX = [-1e9, 1e9];
});

test("station 1: the story, X, the quiz", async () => {
  const a = area(o, "flip");
  ana.answers.push(0); // OK on the story
  await walk(ana, a);
  assert.equal(ana.forms.at(-1).title, say("en", "flip.title"));
  assert.deepEqual(column(a.lanterns[0]), Array(8).fill("minecraft:light_blue_wool"));
  ana.answers.push(right("flip"));
  press(ana, button(a, "X"));
  await system.advance(60);
  assert.deepEqual(column(a.lanterns[0]), Array(8).fill("minecraft:red_wool"));
  assert.ok(ana.messages.includes("§a" + say("en", "quiz.right")));
  assert.match(dim.getBlock(a.lanterns[0].sign).sign.text, /Red\/Rot 100%/);
});

test("stations 2 to 4", async () => {
  const s = area(o, "super");
  ana.answers.push(0);
  await walk(ana, s);
  for (let i = 0; i < 6; i++) { press(ana, button(s, "H")); press(ana, button(s, "LOOK")); }
  ana.answers.push(right("super"));
  await system.advance(60);
  assert.ok(ana.messages.some((m) => m.startsWith("[bar] Count Decoherence peeks")));

  const w = area(o, "wave");
  ana.answers.push(0);
  await walk(ana, w);
  press(ana, button(w, "H"));
  assert.match(dim.getBlock(w.lanterns[0].sign).sign.text, /Blue\/Blau 50%/);
  press(ana, button(w, "Z"));
  assert.match(dim.getBlock(w.lanterns[0].sign).sign.text, /twist\/Dreh: -/);
  ana.answers.push(right("wave"));
  press(ana, button(w, "H"));
  await system.advance(60);

  const t = area(o, "twins");
  ana.answers.push(0);
  await walk(ana, t);
  for (let i = 0; i < 4; i++) { press(ana, button(t, "H")); press(ana, button(t, "LINK")); press(ana, button(t, "LOOK")); }
  ana.answers.push(right("twins"));
  await system.advance(60);
  assert.deepEqual(String(ana.getDynamicProperty("qd:passed")).split(","), ["flip", "super", "wave", "twins"]);
});

test("station 5: Lumi carries the bits to Bob", async () => {
  const a = area(o, "tele");
  ana.answers.push(0);
  await walk(ana, a);
  press(ana, button(a, "SECRET"));
  assert.deepEqual(column(a.lanterns[0]), Array(8).fill("minecraft:gray_wool"), "the secret is hidden");
  press(ana, button(a, "TWINS"));
  press(ana, button(a, "SPELL"));
  press(ana, button(a, "LOOK"));
  await system.advance(100);
  const arrived = ana.messages.find((m) => m.startsWith("§bBits at Bob"));
  assert.ok(arrived, "the bits arrived");
  const [m, al] = arrived.match(/: (\d) (\d)\./).slice(1).map(Number);
  if (m) press(ana, button(a, "Z"));
  if (al) press(ana, button(a, "X"));
  ana.answers.push(right("tele"));
  press(ana, button(a, "CHECK"));
  await system.advance(60);
  assert.equal(String(ana.getDynamicProperty("qd:passed")).split(",").length, 5);
});

test("the dojo: Sensei and the Count stand there, the duel gives the Yellow Belt", async () => {
  const a = area(o, "dojo");
  ana.answers.push(0);
  await walk(ana, a);
  await system.advance(20);
  assert.equal(dim.getEntities({ tags: ["qd_sensei"] }).length, 1);
  assert.equal(dim.getEntities({ tags: ["qd_count"] }).length, 1);
  press(ana, button(a, "START"));
  const { TASKS } = await import("../behavior_pack/scripts/duel.js");
  for (let round = 0; round < 3; round++) {
    const sub = ana.titles.at(-1)[1];
    const task = TASKS.find((x) => say("en", `task.${x.id}`) === sub);
    assert.ok(task, `task shown: ${sub}`);
    for (const act of task.solution) press(ana, button(a, act, "blue"));
    press(ana, button(a, "DONE", "blue"));
    await system.advance(2);
  }
  assert.equal(ana.getDynamicProperty("qd:belt"), "yellow");
  assert.equal(ana.items[0]?.typeId, "minecraft:yellow_wool");
  assert.equal(ana.items[0]?.nameTag, "§e" + say("en", "belt.item"));
});

test("the Count wins if the player does nothing", async () => {
  const a = area(o, "dojo");
  press(ana, button(a, "START"));
  await system.advance(20 * 120);
  assert.ok(ana.messages.includes("§e" + say("en", "duel.lost")));
});
