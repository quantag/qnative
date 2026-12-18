import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { layout, key, IDS } from "../behavior_pack/scripts/layout.js";
import { TEXT } from "../behavior_pack/scripts/text.js";
import { STATION_IDS } from "../behavior_pack/scripts/stations.js";

const o = { x: 100, y: 64, z: -20 };
const areas = layout(o);

test("nothing is placed twice on one block", () => {
  const seen = new Map();
  for (const a of areas) {
    for (const b of a.blocks) {
      const k = key(b.pos);
      assert.ok(!seen.has(k), `${k}: ${seen.get(k)} and ${a.id}/${b.kind}`);
      seen.set(k, `${a.id}/${b.kind}`);
    }
  }
  for (const a of areas) for (const s of a.signs) assert.ok(!seen.has(key(s.pos)), `sign on ${key(s.pos)} (${seen.get(key(s.pos))})`);
  for (const a of areas) for (const l of a.lanterns) {
    for (let i = 0; i < 8; i++) assert.ok(!seen.has(key({ ...l.base, y: l.base.y + i })), `lantern ${a.id} ${l.index}`);
    assert.ok(!seen.has(key(l.sign)));
  }
});

test("every button sits on a pedestal and has a sign; every block is inside its area", () => {
  for (const a of areas) {
    const kinds = new Map(a.blocks.map((b) => [key(b.pos), b.kind]));
    for (const b of a.buttons) {
      assert.equal(kinds.get(key(b.pos)), "button");
      assert.equal(kinds.get(key({ ...b.pos, y: b.pos.y - 1 })), "pedestal");
      assert.ok(a.signs.some((s) => s.pos.x === b.pos.x && s.pos.z === b.pos.z + 1));
    }
    const [lo, hi] = a.box;
    for (const b of a.blocks) {
      assert.ok(b.pos.x >= lo.x && b.pos.x <= hi.x && b.pos.z >= lo.z && b.pos.z <= hi.z && b.pos.y >= lo.y && b.pos.y <= hi.y, `${a.id} ${key(b.pos)}`);
      assert.ok(IDS[b.kind], `unknown kind ${b.kind}`);
    }
  }
});

test("areas don't overlap, so building one never breaks another", () => {
  for (let i = 0; i < areas.length; i++) for (let j = i + 1; j < areas.length; j++) {
    const [a, b] = [areas[i], areas[j]];
    const apart = a.box[1].x < b.box[0].x || b.box[1].x < a.box[0].x || a.box[1].z < b.box[0].z || b.box[1].z < a.box[0].z;
    assert.ok(apart, `${a.id} and ${b.id}`);
  }
});

test("the road runs without a gap from the gate to the dojo", () => {
  const floor = new Set();
  for (const a of areas) for (const b of a.blocks) if (b.pos.y === o.y - 1) floor.add(`${b.pos.x},${b.pos.z}`);
  const dojo = areas.find((a) => a.id === "dojo");
  for (let x = o.x; x <= dojo.cx; x++) assert.ok(floor.has(`${x},${o.z}`), `gap at x=${x}`);
});

test("all stations and the dojo are there, and their signs fit", () => {
  for (const id of [...STATION_IDS, "gate", "dojo"]) assert.ok(areas.some((a) => a.id === id), id);
  for (const a of areas) for (const s of a.signs) {
    const lines = s.text.split("\n");
    assert.ok(lines.length <= 4, s.text);
    for (const l of lines) assert.ok(l.length <= 18, `sign line too long: ${l}`);
  }
});

test("English and German have the same keys, and every key the scripts use exists", () => {
  const en = Object.keys(TEXT.en).sort(), de = Object.keys(TEXT.de).sort();
  assert.deepEqual(de, en);
  const dir = new URL("../behavior_pack/scripts/", import.meta.url);
  const used = new Set();
  for (const f of readdirSync(dir)) {
    const src = readFileSync(new URL(f, dir), "utf8");
    for (const m of src.matchAll(/(?:say|t)\((?:p|player|q|lang\(p\)), "([a-zA-Z]+\.[a-zA-Z0-9]+)"/g)) used.add(m[1]);
    for (const m of src.matchAll(/say: "([a-zA-Z]+\.[a-zA-Z0-9]+)"/g)) used.add(m[1]);
    for (const m of src.matchAll(/this\.goal\("([a-zA-Z]+\.[a-zA-Z0-9]+)"/g)) used.add(m[1]);
  }
  assert.ok(used.size > 30, `found ${used.size} keys`);
  for (const k of used) assert.ok(k in TEXT.en, `missing text ${k}`);
  for (const id of STATION_IDS) for (const s of ["title", "body", "goal", "q", "a1", "a2", "a3"]) assert.ok(`${id}.${s}` in TEXT.en, `${id}.${s}`);
});
