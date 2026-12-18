// Quantum Dojo: the glue between the game and the rules in stations.js and duel.js.
// Uses only the stable Script API (@minecraft/server 1.11.0, @minecraft/server-ui 1.2.0), so it needs no
// experimental toggles and runs in Minecraft Bedrock and in Minecraft Education.

import { world, system, BlockPermutation, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { say } from "./text.js";
import { Station, STATION_IDS, quiz } from "./stations.js";
import { Duel, SIDES } from "./duel.js";
import { layout, key, IDS, STATES, LANTERN_HEIGHT } from "./layout.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("./layout.js").Area} Area */
/** @typedef {import("@minecraft/server").BlockSignComponent} BlockSignComponent */
/** @typedef {import("@minecraft/server").EntityInventoryComponent} EntityInventoryComponent */
/** @typedef {import("./layout.js").LanternSpec} LanternSpec */

const P = "qd:"; // dynamic property prefix
const BLOCKS_PER_TICK = 300;

/** @type {Vector3 | undefined} */
let origin;
/** @type {Area[]} */
let areas = [];
/** @type {Map<string, import("./layout.js").ButtonSpec>} */
const buttons = new Map();
/** @type {Map<string, Station>} */
const stations = new Map(STATION_IDS.map((id) => [id, new Station(id)]));
let duel = new Duel(true);
/** @type {Record<string, string | null>} player ids per side */
let fighters = { blue: null, red: null };
/** areas being built and those built in this session */
const building = new Set();
const fresh = new Set();
/** players with a form on screen */
const busy = new Set();

const overworld = () => world.getDimension("overworld");
const now = () => system.currentTick / 20;

// ---------------------------------------------------------------- language and per-player progress

/** @param {Player} p */
const lang = (p) => String(p.getDynamicProperty(P + "lang") ?? "en");
/** @param {Player} p @param {string} k @param {...(string|number)} a */
const t = (p, k, ...a) => say(lang(p), k, ...a);
/** @param {Player} p @param {string} name */
const list = (p, name) => String(p.getDynamicProperty(P + name) ?? "").split(",").filter(Boolean);
/** @param {Player} p @param {string} name @param {string} id */
const addTo = (p, name, id) => {
  const l = list(p, name);
  if (!l.includes(id)) p.setDynamicProperty(P + name, [...l, id].join(","));
};

// ---------------------------------------------------------------- forms

/** @param {number} ticks */
const wait = (ticks) => new Promise((resolve) => system.runTimeout(() => resolve(undefined), ticks));

/**
 * Shows a form, waiting while the player is busy (for example still loading into the world).
 * @param {Player} p @param {ActionFormData} form
 * @returns {Promise<number | undefined>} the chosen button
 */
async function show(p, form) {
  busy.add(p.id);
  try {
    for (let i = 0; i < 60; i++) {
      const r = await form.show(p);
      if (r.canceled && String(r.cancelationReason) === "UserBusy") {
        await wait(10);
        continue;
      }
      return r.canceled ? undefined : r.selection;
    }
  } finally {
    busy.delete(p.id);
  }
  return undefined;
}

/** @param {Player} p @param {string} title @param {string} body */
async function story(p, title, body) {
  await show(p, new ActionFormData().title(title).body(body).button(t(p, "ok")));
}

/** @param {Player} p */
async function chooseLanguage(p) {
  const form = new ActionFormData()
    .title("Quantum Dojo")
    .body("Choose your language.\nWähle deine Sprache.")
    .button("English")
    .button("Deutsch");
  const sel = await show(p, form);
  p.setDynamicProperty(P + "lang", sel === 1 ? "de" : "en");
}

/** @param {Player} p @param {string} id */
async function askQuiz(p, id) {
  const qz = quiz(id);
  const order = [0, 1, 2].sort(() => Math.random() - 0.5);
  for (;;) {
    const form = new ActionFormData().title(t(p, "quiz.title")).body(t(p, qz.q));
    for (const i of order) form.button(t(p, qz.answers[i]));
    const sel = await show(p, form);
    if (sel === undefined) return;
    if (order[sel] === 0) {
      addTo(p, "passed", id);
      p.sendMessage("§a" + t(p, "quiz.right"));
      p.playSound("random.levelup");
      return;
    }
    p.sendMessage("§e" + t(p, "quiz.wrong"));
  }
}

// ---------------------------------------------------------------- building

/** @type {Map<string, BlockPermutation | null>} */
const perms = new Map();

/** @param {string} kind */
function perm(kind) {
  if (perms.has(kind)) return perms.get(kind);
  /** @type {BlockPermutation | null} */
  let found = null;
  const states = /** @type {Record<string, any>} */ (STATES)[kind];
  for (const id of /** @type {Record<string, string[]>} */ (IDS)[kind] ?? []) {
    for (const s of states ? [states, undefined] : [undefined]) {
      try {
        found = BlockPermutation.resolve(id, s);
        break;
      } catch {
        // not known to this game version: try the next one
      }
    }
    if (found) break;
  }
  perms.set(kind, found);
  return found;
}

/** @param {Dimension} d @param {Vector3} pos @param {string} kind */
function place(d, pos, kind) {
  const b = d.getBlock(pos);
  const pm = perm(kind);
  if (b && pm) b.setPermutation(pm);
}

/** @param {Area} a */
function loaded(a) {
  const d = overworld();
  const [lo, hi] = a.box;
  for (const x of [lo.x, hi.x]) for (const z of [lo.z, hi.z]) {
    try {
      if (!d.getBlock({ x, y: lo.y, z })) return false;
    } catch {
      return false;
    }
  }
  return true;
}

/** The work of building one area, a few hundred blocks per tick. @param {Area} a */
function* buildSteps(a) {
  const d = overworld();
  const [lo, hi] = a.box;
  const air = perm("air");
  for (let x = lo.x; x <= hi.x; x++) {
    for (let z = lo.z; z <= hi.z; z++) {
      for (let y = lo.y + 1; y <= hi.y; y++) {
        const b = d.getBlock({ x, y, z });
        if (b && air && b.typeId !== "minecraft:air") b.setPermutation(air);
        yield;
      }
    }
  }
  for (const b of a.blocks) {
    place(d, b.pos, b.kind);
    yield;
  }
  for (const s of a.signs) {
    place(d, s.pos, "sign");
    const sign = /** @type {BlockSignComponent | undefined} */ (d.getBlock(s.pos)?.getComponent("minecraft:sign"));
    if (sign) sign.setText(s.text);
    yield;
  }
}

/** @param {Area} a */
function startBuild(a) {
  if (building.has(a.id) || !loaded(a)) return;
  building.add(a.id);
  const steps = buildSteps(a);
  const job = system.runInterval(() => {
    try {
      for (let i = 0; i < BLOCKS_PER_TICK; i++) {
        if (steps.next().done) {
          system.clearRun(job);
          world.setDynamicProperty(P + "built:" + a.id, true);
          building.delete(a.id);
          fresh.add(a.id);
          renderArea(a);
          return;
        }
      }
    } catch (e) {
      // the area went out of loaded chunks: try again when a player is near
      system.clearRun(job);
      building.delete(a.id);
      console.warn(`Quantum Dojo: building ${a.id} stopped: ${e}`);
    }
  }, 1);
}

// ---------------------------------------------------------------- drawing lanterns

/** @param {number} p */
const pct = (p) => `${Math.round(p * 100)}%`;

/** @param {LanternSpec} l @param {{ p1: number, twist: number, label: string }} st */
function drawLantern(l, st) {
  const d = overworld();
  const red = st.p1 < 0 ? -1 : Math.round(st.p1 * LANTERN_HEIGHT);
  for (let i = 0; i < LANTERN_HEIGHT; i++) {
    const kind = red < 0 ? "hidden" : i >= LANTERN_HEIGHT - red ? "red" : "blue";
    place(d, { x: l.base.x, y: l.base.y + i, z: l.base.z }, kind);
  }
  const sign = d.getBlock(l.sign);
  if (!sign || !sign.typeId.includes("sign")) place(d, l.sign, "sign");
  const comp = /** @type {BlockSignComponent | undefined} */ (d.getBlock(l.sign)?.getComponent("minecraft:sign"));
  if (!comp) return;
  if (st.p1 < 0) {
    comp.setText(`${st.label}\n? ? ?`);
    return;
  }
  const tw = st.twist > 0 ? "+" : st.twist < 0 ? "-" : "none/keiner";
  comp.setText(`${st.label}\nBlue/Blau ${pct(1 - st.p1)}\nRed/Rot ${pct(st.p1)}\ntwist/Dreh: ${tw}`);
}

/** @param {Area} a */
function renderArea(a) {
  if (!world.getDynamicProperty(P + "built:" + a.id)) return;
  for (const l of a.lanterns) {
    try {
      if (a.id === "dojo") {
        const r = duel.reg[l.side ?? "blue"];
        drawLantern(l, { p1: r.p1(l.index), twist: r.phaseSign(l.index), label: "AB"[l.index] });
      } else {
        const st = stations.get(a.id);
        if (st) drawLantern(l, st.lanterns()[l.index]);
      }
    } catch {
      // not loaded right now; drawn again when a player comes near
    }
  }
}

/** @param {string} id */
const areaById = (id) => areas.find((a) => a.id === id);

// ---------------------------------------------------------------- the helpers: Lumi, Sensei Ket, Count Decoherence

/** @param {string} tag */
function npc(tag) {
  try {
    return overworld().getEntities({ tags: [tag] })[0];
  } catch {
    return undefined;
  }
}

/**
 * @param {string} tag @param {string[]} types @param {Vector3} pos @param {string} name
 */
function ensureNpc(tag, types, pos, name) {
  let e = npc(tag);
  if (e) return e;
  for (const type of types) {
    try {
      e = overworld().spawnEntity(type, pos);
      e.addTag(tag);
      e.nameTag = name;
      return e;
    } catch {
      // try the next entity type
    }
  }
  return undefined;
}

let lumiBusy = false;

/** Lumi flies from one place to another, leaving sparkles. @param {Vector3} from @param {Vector3} to */
async function lumiFly(from, to) {
  lumiBusy = true;
  const steps = 30;
  for (let i = 0; i <= steps; i++) {
    const f = i / steps;
    const pos = { x: from.x + (to.x - from.x) * f, y: from.y + Math.sin(Math.PI * f) * 4, z: from.z + (to.z - from.z) * f };
    try {
      npc("qd_lumi")?.teleport(pos);
      overworld().spawnParticle("minecraft:villager_happy", pos);
    } catch {
      // Lumi or the place is not loaded: the bits still arrive
    }
    await wait(2);
  }
  lumiBusy = false;
}

function tendHelpers() {
  if (!origin) return;
  const players = world.getAllPlayers();
  const gate = areaById("gate");
  if (gate && world.getDynamicProperty(P + "built:gate")) {
    const lumi = ensureNpc("qd_lumi", ["minecraft:allay"], gate.spots.lumi, "Lumi");
    // Lumi flies along with the nearest player
    if (lumi && !lumiBusy && players.length) {
      const l = lumi.location;
      let best = players[0], bd = Infinity;
      for (const p of players) {
        const dd = (p.location.x - l.x) ** 2 + (p.location.z - l.z) ** 2;
        if (dd < bd) { bd = dd; best = p; }
      }
      if (bd > 25) {
        const pl = best.location;
        try { lumi.teleport({ x: pl.x - 1.5, y: pl.y + 2, z: pl.z - 1.5 }); } catch { /* not loaded */ }
      }
    }
  }
  const dojo = areaById("dojo");
  if (dojo && world.getDynamicProperty(P + "built:dojo")) {
    for (const [tag, spot, nameKey] of /** @type {[string, Vector3, string][]} */ ([
      ["qd_sensei", dojo.spots.sensei, "Sensei Ket"],
      ["qd_count", dojo.spots.count, "Count Decoherence"],
    ])) {
      const e = ensureNpc(tag, ["minecraft:villager_v2", "minecraft:villager"], spot, nameKey);
      if (!e) continue;
      const l = e.location;
      if ((l.x - spot.x - 0.5) ** 2 + (l.z - spot.z - 0.5) ** 2 > 2) {
        try { e.teleport({ x: spot.x + 0.5, y: spot.y, z: spot.z + 0.5 }); } catch { /* not loaded */ }
      }
    }
  }
}

// ---------------------------------------------------------------- stations

/** @param {Player} p @param {number} b */
const colour = (p, b) => t(p, b ? "sign.red" : "sign.blue");

/**
 * @param {Player} p @param {string} id @param {import("./stations.js").Event[]} events
 */
async function stationEvents(p, id, events) {
  const st = stations.get(id);
  const a = areaById(id);
  if (!st || !a) return;
  renderArea(a);
  for (const e of events) {
    if (e.sound) p.playSound(e.sound);
    if (e.measured && id !== "tele") {
      const m = e.measured;
      p.onScreenDisplay.setActionBar(m.length === 1 ? t(p, "look.one", colour(p, m[0])) : t(p, "look.two", colour(p, m[0]), colour(p, m[1])));
    }
    if (e.say) p.sendMessage((e.goal ? "§a" : "§f") + t(p, e.say, ...(e.args ?? [])));
    if (e.goal) {
      try { overworld().spawnParticle("minecraft:totem_particle", { x: a.cx, y: (origin?.y ?? 0) + 4, z: (origin?.z ?? 0) + 4 }); } catch { /* ignore */ }
    }
    if (e.fly) {
      await lumiFly(a.spots.alice, a.spots.bob);
      const ev = st.arrived();
      renderArea(a);
      for (const x of ev) if (x.say) p.sendMessage("§b" + t(p, x.say, ...(x.args ?? [])));
    }
  }
  if (events.some((e) => e.goal)) {
    await wait(30);
    if (!list(p, "passed").includes(id)) await askQuiz(p, id);
  }
}

// ---------------------------------------------------------------- the duel

/** @param {string} side */
const fighter = (side) => world.getAllPlayers().find((p) => p.id === fighters[side]);

/** @param {Player} p @param {string} side */
function sideName(p, side) {
  if (side === "red" && duel.solo) return t(p, "count.name");
  return fighter(side)?.name ?? t(p, side === "blue" ? "duel.blue" : "duel.red");
}

/** @param {import("./duel.js").DuelEvent[]} events */
function duelEvents(events) {
  const dojo = areaById("dojo");
  if (dojo) renderArea(dojo);
  const watchers = SIDES.map(fighter).filter((p) => p !== undefined);
  for (const e of events) {
    for (const p of /** @type {Player[]} */ (watchers)) {
      if (e.side && fighters[e.side] !== p.id && e.say !== "duel.countMove") continue;
      if (e.sound) p.playSound(e.sound);
      if (!e.say) continue;
      const args = (e.args ?? []).map((x) => {
        const s = String(x);
        if (s.startsWith("task.")) return t(p, s);
        if (s === "blue" || s === "red") return sideName(p, s);
        if (e.say === "duel.countMove") return t(p, "move." + s);
        return x;
      });
      const text = t(p, e.say, ...args);
      if (e.task) p.onScreenDisplay.setTitle(" ", { subtitle: t(p, "task." + e.task), fadeInDuration: 5, stayDuration: 80, fadeOutDuration: 10 });
      p.sendMessage((e.over ? "§6" : e.roundOver ? "§a" : "§f") + text);
    }
    if (e.over && e.winner) {
      if (e.winner === "red" && duel.solo) {
        const p = fighter("blue");
        if (p) p.sendMessage("§e" + t(p, "duel.lost"));
      } else {
        const p = fighter(e.winner);
        if (p) awardBelt(p);
      }
    }
  }
}

/** @param {Player} p */
function awardBelt(p) {
  if (list(p, "passed").length < STATION_IDS.length) {
    p.sendMessage("§e" + t(p, "dojo.needStations"));
    return;
  }
  p.setDynamicProperty(P + "belt", "yellow");
  p.onScreenDisplay.setTitle("§e" + t(p, "belt.won"), { subtitle: t(p, "belt.body"), fadeInDuration: 10, stayDuration: 120, fadeOutDuration: 20 });
  p.sendMessage("§e" + t(p, "belt.body"));
  p.playSound("random.totem");
  try {
    const item = new ItemStack("minecraft:yellow_wool", 1);
    item.nameTag = "§e" + t(p, "belt.item");
    item.setLore([t(p, "belt.lore")]);
    const inv = /** @type {EntityInventoryComponent | undefined} */ (p.getComponent("minecraft:inventory"));
    inv?.container?.addItem(item);
  } catch {
    // the title and message still say it
  }
  try { overworld().spawnParticle("minecraft:totem_particle", p.location); } catch { /* ignore */ }
}

/** @param {Player} p */
function startDuel(p) {
  if (duel.running) {
    p.sendMessage(t(p, "duel.busy"));
    return;
  }
  const dojo = areaById("dojo");
  if (!dojo || !origin) return;
  // a friend standing on the red side fights on red; otherwise the Count does
  const rx1 = dojo.cx + 3, rx2 = dojo.cx + 11;
  const friend = world.getAllPlayers().find((q) => q.id !== p.id && q.location.x >= rx1 && q.location.x <= rx2 + 1
    && q.location.z >= (origin?.z ?? 0) - 3 && q.location.z <= (origin?.z ?? 0) + 8);
  duel = new Duel(!friend);
  fighters = { blue: p.id, red: friend ? friend.id : null };
  for (const q of [p, friend]) {
    if (!q) continue;
    q.sendMessage("§6" + t(q, "duel.started", sideName(q, "blue"), sideName(q, "red")));
  }
  duelEvents(duel.start(now()));
}

// ---------------------------------------------------------------- events

world.afterEvents.buttonPush.subscribe((ev) => {
  const p = ev.source;
  if (!p || p.typeId !== "minecraft:player") return;
  const player = /** @type {Player} */ (/** @type {unknown} */ (p));
  const b = buttons.get(key(ev.block.location));
  if (!b) return;
  if (b.area === "dojo") {
    if (b.action === "START") return startDuel(player);
    const side = b.side ?? "blue";
    if (side === "red" && duel.solo && duel.running) {
      player.sendMessage(t(player, "count.side"));
      return;
    }
    if (duel.running && fighters[side] !== player.id) return;
    duelEvents(duel.press(side, b.action, now()));
    return;
  }
  const st = stations.get(b.area);
  if (st) void stationEvents(player, b.area, st.press(b.action));
});

world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  const p = ev.player;
  if (!origin) {
    const l = p.location;
    origin = { x: Math.floor(l.x), y: Math.floor(l.y), z: Math.floor(l.z) };
    world.setDynamicProperty(P + "origin", origin);
    setup();
  }
  void welcome(p);
});

/** @param {Player} p */
async function welcome(p) {
  await wait(40);
  if (p.getDynamicProperty(P + "lang") === undefined) await chooseLanguage(p);
  if (!list(p, "seen").includes("gate")) {
    addTo(p, "seen", "gate");
    await story(p, t(p, "gate.title"), t(p, "gate.body"));
    p.sendMessage("§b" + t(p, "gate.walk"));
  }
}

function setup() {
  if (!origin) return;
  areas = layout(origin);
  buttons.clear();
  for (const a of areas) for (const b of a.buttons) buttons.set(key(b.pos), b);
  for (const cmd of ["gamerule dodaylightcycle false", "gamerule domobspawning false", "gamerule doweathercycle false", "time set day"]) {
    overworld().runCommandAsync(cmd).catch(() => undefined);
  }
}

// The main loop: build what players come near, show a station's story the first time a player enters it.
system.runInterval(() => {
  if (!origin) return;
  for (const p of world.getAllPlayers()) {
    const l = p.location;
    for (const a of areas) {
      const near = Math.abs(l.x - a.cx) < 40;
      if (!near) continue;
      if (!world.getDynamicProperty(P + "built:" + a.id)) startBuild(a);
      else if (!fresh.has(a.id) && loaded(a)) {
        fresh.add(a.id);
        renderArea(a);
      }
      const [lo, hi] = a.box;
      const inside = l.x >= lo.x && l.x <= hi.x + 1 && l.z >= lo.z && l.z <= hi.z + 1;
      if (inside && a.id !== "gate" && !busy.has(p.id) && !list(p, "seen").includes(a.id)) {
        addTo(p, "seen", a.id);
        if (a.id === "dojo") void story(p, t(p, "dojo.title"), t(p, "dojo.body", list(p, "passed").length));
        else void story(p, t(p, a.id + ".title"), t(p, a.id + ".body"));
      }
    }
  }
}, 10);

system.runInterval(() => {
  tendHelpers();
  if (duel.running) duelEvents(duel.tick(now()));
}, 10);

// A world that was started before: read the origin back.
system.run(() => {
  const o = world.getDynamicProperty(P + "origin");
  if (o && typeof o === "object") {
    origin = /** @type {Vector3} */ (o);
    setup();
  }
});
