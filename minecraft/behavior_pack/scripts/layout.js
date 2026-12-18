// Where everything stands. The world is built from these lists, relative to an origin: the block where the first
// player stood. The road runs east (+x); the player walks on it and faces south (+z), towards the buttons and the
// lanterns. Pure data, so the tests can check that no two things share a block.

import { BUTTONS, STATION_IDS } from "./stations.js";
import { DUEL_BUTTONS } from "./duel.js";

/** Block ids, each with fallbacks for older or newer game versions; the first one the game knows is used. */
export const IDS = {
  air: ["minecraft:air"],
  floor: ["minecraft:quartz_block", "minecraft:smooth_stone"],
  road: ["minecraft:smooth_stone", "minecraft:stone"],
  pedestal: ["minecraft:polished_andesite", "minecraft:stone"],
  button: ["minecraft:stone_button"],
  sign: ["minecraft:standing_sign", "minecraft:oak_standing_sign"],
  blue: ["minecraft:light_blue_wool", "minecraft:blue_wool"],
  red: ["minecraft:red_wool"],
  hidden: ["minecraft:gray_wool"],
  cap: ["minecraft:sea_lantern", "minecraft:glowstone"],
  river: ["minecraft:blue_ice", "minecraft:packed_ice"],
  bridge: ["minecraft:oak_planks", "minecraft:planks"],
  sideBlue: ["minecraft:blue_wool", "minecraft:light_blue_wool"],
  sideRed: ["minecraft:red_wool"],
  mat: ["minecraft:white_wool"],
  gold: ["minecraft:gold_block"],
};

/** Block states: a button lying on top of a block, a sign standing on the ground and facing north. */
export const STATES = {
  button: { facing_direction: 1 },
  sign: { ground_sign_direction: 8 },
};

export const LANTERN_HEIGHT = 8;

/** x offset of each area from the origin. @type {Record<string, number>} */
export const AREA_X = { gate: 0, flip: 14, super: 30, wave: 46, twins: 62, tele: 78, dojo: 116 };
export const BOB_DX = 14; // Bob's tower, east of Alice's

/**
 * @typedef {{ x: number, y: number, z: number }} Pos
 * @typedef {{ pos: Pos, kind: string }} BlockSpec
 * @typedef {{ pos: Pos, area: string, action: string, side?: string }} ButtonSpec
 * @typedef {{ pos: Pos, text: string }} SignSpec
 * @typedef {{ base: Pos, sign: Pos, area: string, index: number, side?: string }} LanternSpec
 * @typedef {{ id: string, cx: number, box: [Pos, Pos], blocks: BlockSpec[], buttons: ButtonSpec[],
 *             signs: SignSpec[], lanterns: LanternSpec[], spots: Record<string, Pos> }} Area
 */

/**
 * @param {Pos} o the origin: the block the first player stood in
 * @returns {Area[]}
 */
export function layout(o) {
  const y0 = o.y, z0 = o.z;
  /** @type {Area[]} */
  const areas = [];

  /** @param {string} id @param {number} x1 @param {number} x2 @param {number} za @param {number} zb */
  const area = (id, x1, x2, za, zb) => {
    /** @type {Area} */
    const a = {
      id, cx: o.x + AREA_X[id],
      box: [{ x: x1, y: y0 - 1, z: za }, { x: x2, y: y0 + LANTERN_HEIGHT + 1, z: zb }],
      blocks: [], buttons: [], signs: [], lanterns: [], spots: {},
    };
    areas.push(a);
    return a;
  };
  /** @param {Area} a @param {string} kind @param {number} x @param {number} y @param {number} z */
  const put = (a, kind, x, y, z) => a.blocks.push({ pos: { x, y, z }, kind });
  /** @param {Area} a @param {string} kind @param {number} x1 @param {number} x2 @param {number} z1 @param {number} z2 */
  const floor = (a, kind, x1, x2, z1, z2) => {
    for (let x = x1; x <= x2; x++) for (let z = z1; z <= z2; z++) put(a, kind, x, y0 - 1, z);
  };
  /** A button on a pedestal, with its label on a sign behind it. */
  /** @param {Area} a @param {number} x @param {string} action @param {string} en @param {string} de @param {string} [side] */
  const button = (a, x, action, en, de, side) => {
    put(a, "pedestal", x, y0, z0 + 2);
    put(a, "button", x, y0 + 1, z0 + 2);
    put(a, "pedestal", x, y0, z0 + 3);
    a.buttons.push({ pos: { x, y: y0 + 1, z: z0 + 2 }, area: a.id, action, side });
    a.signs.push({ pos: { x, y: y0 + 1, z: z0 + 3 }, text: en === de ? en : `${en}\n${de}` });
  };
  /** A lantern: a column of wool with a light on top and a sign in front. */
  /** @param {Area} a @param {number} x @param {number} index @param {string} [side] */
  const lantern = (a, x, index, side) => {
    a.lanterns.push({ base: { x, y: y0, z: z0 + 6 }, sign: { x, y: y0, z: z0 + 5 }, area: a.id, index, side });
    put(a, "cap", x, y0 + LANTERN_HEIGHT, z0 + 6);
  };
  /** @param {Area} a @param {[string, string, string][]} list @param {number} cx @param {number} gap */
  const buttonRow = (a, list, cx, gap) => {
    const x1 = cx - ((list.length - 1) * gap) / 2;
    list.forEach(([action, en, de], i) => button(a, Math.round(x1 + i * gap), action, en, de));
  };

  // The gate: a welcome sign and the start of the road.
  {
    const a = area("gate", o.x - 3, o.x + 6, z0 - 3, z0 + 6);
    floor(a, "floor", o.x - 2, o.x + 5, z0 - 2, z0 + 4);
    put(a, "pedestal", o.x + 2, y0, z0 + 3);
    a.signs.push({ pos: { x: o.x + 2, y: y0 + 1, z: z0 + 3 }, text: "QUANTUM DOJO\nQuanten-Dojo\n-> east / Osten" });
    put(a, "pedestal", o.x + 4, y0, z0 + 3);
    a.signs.push({ pos: { x: o.x + 4, y: y0 + 1, z: z0 + 3 }, text: "Made by Quantag\nqnative.site\nNOT AN OFFICIAL\nMINECRAFT PRODUCT" });
    a.spots.lumi = { x: o.x + 1, y: y0 + 2, z: z0 - 1 };
  }

  // The five stations.
  for (const id of STATION_IDS) {
    const cx = o.x + AREA_X[id];
    if (id === "tele") {
      const bx = cx + BOB_DX;
      const a = area(id, cx - 6, bx + 6, z0 - 3, z0 + 8);
      floor(a, "floor", cx - 5, cx + 5, z0 - 2, z0 + 7);
      floor(a, "floor", bx - 4, bx + 4, z0 - 2, z0 + 7);
      for (let x = cx + 6; x <= bx - 5; x++) {
        for (let z = z0 - 2; z <= z0 + 7; z++) put(a, Math.abs(z - z0) <= 1 ? "bridge" : "river", x, y0 - 1, z);
      }
      buttonRow(a, BUTTONS.teleA, cx, 2);
      lantern(a, cx - 2, 0);
      lantern(a, cx + 2, 1);
      buttonRow(a, BUTTONS.teleB, bx, 2);
      lantern(a, bx, 2);
      a.spots.alice = { x: cx, y: y0 + 3, z: z0 + 4 };
      a.spots.bob = { x: bx, y: y0 + 3, z: z0 + 4 };
      continue;
    }
    const a = area(id, cx - 6, cx + 6, z0 - 3, z0 + 8);
    floor(a, "floor", cx - 5, cx + 5, z0 - 2, z0 + 7);
    buttonRow(a, BUTTONS[id], cx, 2);
    const n = id === "twins" ? 2 : 1;
    for (let i = 0; i < n; i++) lantern(a, cx - (n - 1) * 2 + 4 * i, i);
  }

  // The dojo: two rigs, BLUE in the west and RED in the east, START in the middle.
  {
    const cx = o.x + AREA_X.dojo;
    const a = area("dojo", cx - 13, cx + 13, z0 - 4, z0 + 9);
    for (let x = cx - 12; x <= cx + 12; x++) {
      for (let z = z0 - 3; z <= z0 + 8; z++) {
        const side = z >= z0 + 1 && z <= z0 + 7 && Math.abs(x - cx) >= 3 && Math.abs(x - cx) <= 11;
        if (x === cx && z === z0) put(a, "gold", x, y0 - 1, z);
        else put(a, side ? (x < cx ? "sideBlue" : "sideRed") : "mat", x, y0 - 1, z);
      }
    }
    for (const [side, sx] of /** @type {[string, number][]} */ ([["blue", cx - 7], ["red", cx + 7]])) {
      const x1 = sx - 3;
      DUEL_BUTTONS.forEach(([action, en, de], i) => button(a, x1 + i, action, en, de, side));
      a.buttons.slice(-DUEL_BUTTONS.length).forEach((b) => (b.side = side));
      lantern(a, sx - 2, 0, side);
      lantern(a, sx + 2, 1, side);
    }
    button(a, cx, "START", "START", "START");
    a.spots.sensei = { x: cx, y: y0, z: z0 + 5 };
    a.spots.count = { x: cx + 7, y: y0, z: z0 - 1 };
  }

  // The road from the gate to the dojo, where no area has a floor. Each piece of road belongs to the nearest area,
  // so it is built together with that area (only areas near a player can be built: the rest of the world may not
  // be loaded yet).
  const floored = new Set();
  for (const a of areas) for (const b of a.blocks) if (b.pos.y === y0 - 1) floored.add(`${b.pos.x},${b.pos.z}`);
  const span = areas.map((a) => [a.box[0].x, a.box[1].x]);
  /** @param {number} x @param {number} i */
  const gap = (x, i) => (x < span[i][0] ? span[i][0] - x : x > span[i][1] ? x - span[i][1] : 0);
  for (let x = o.x; x <= o.x + AREA_X.dojo; x++) {
    let bi = 0;
    for (let i = 1; i < areas.length; i++) if (gap(x, i) < gap(x, bi)) bi = i;
    const best = areas[bi];
    for (let z = z0 - 1; z <= z0 + 1; z++) if (!floored.has(`${x},${z}`)) put(best, "road", x, y0 - 1, z);
    best.box[0].x = Math.min(best.box[0].x, x);
    best.box[1].x = Math.max(best.box[1].x, x);
  }

  return areas;
}

/** @param {Pos} p */
export const key = (p) => `${p.x},${p.y},${p.z}`;
