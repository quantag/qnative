// A small stand-in for @minecraft/server: enough of the world for main.js to build the dojo and play it.
// Only blocks inside "loaded" chunks exist; ids not in KNOWN fail to resolve, like an old game version.

export const KNOWN = new Set([
  "minecraft:air", "minecraft:quartz_block", "minecraft:smooth_stone", "minecraft:stone", "minecraft:polished_andesite",
  "minecraft:stone_button", "minecraft:standing_sign", "minecraft:light_blue_wool", "minecraft:blue_wool",
  "minecraft:red_wool", "minecraft:gray_wool", "minecraft:sea_lantern", "minecraft:blue_ice", "minecraft:oak_planks",
  "minecraft:white_wool", "minecraft:gold_block", "minecraft:grass_block",
]);
export const ENTITIES = new Set(["minecraft:allay", "minecraft:villager_v2"]);

export class BlockPermutation {
  constructor(id, states) { this.type = { id }; this.states = states ?? {}; }
  static resolve(id, states) {
    if (!KNOWN.has(id)) throw new Error(`unknown block ${id}`);
    return new BlockPermutation(id, states);
  }
}

class Sign {
  constructor() { this.text = ""; }
  setText(t) { this.text = typeof t === "string" ? t : JSON.stringify(t); }
}

class Block {
  constructor(dim, pos) { this.dim = dim; this.location = pos; this.typeId = "minecraft:air"; this.permutation = null; this.sign = null; }
  setPermutation(p) {
    this.typeId = p.type.id;
    this.permutation = p;
    this.sign = this.typeId.includes("sign") ? (this.sign ?? new Sign()) : null;
    this.dim.sets++;
  }
  getComponent(name) { return name === "minecraft:sign" ? this.sign ?? undefined : undefined; }
}

class Entity {
  constructor(type, pos) { this.typeId = type; this.location = { ...pos }; this.tags = new Set(); this.nameTag = ""; this.id = "e" + Math.random(); }
  addTag(t) { this.tags.add(t); return true; }
  teleport(pos) { this.location = { ...pos }; }
}

class Dimension {
  constructor() { this.blocks = new Map(); this.entities = []; this.particles = 0; this.commands = []; this.sets = 0; this.loadedX = [-1e9, 1e9]; }
  key(p) { return `${Math.floor(p.x)},${Math.floor(p.y)},${Math.floor(p.z)}`; }
  getBlock(p) {
    if (p.x < this.loadedX[0] || p.x > this.loadedX[1]) return undefined;
    const k = this.key(p);
    let b = this.blocks.get(k);
    if (!b) {
      b = new Block(this, { x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) });
      if (p.y < 0) { b.typeId = "minecraft:grass_block"; }
      this.blocks.set(k, b);
    }
    return b;
  }
  typeAt(x, y, z) { return this.blocks.get(`${x},${y},${z}`)?.typeId ?? (y < 0 ? "minecraft:grass_block" : "minecraft:air"); }
  spawnEntity(type, pos) {
    if (!ENTITIES.has(type)) throw new Error(`unknown entity ${type}`);
    const e = new Entity(type, pos);
    this.entities.push(e);
    return e;
  }
  getEntities(q) { return this.entities.filter((e) => (q?.tags ?? []).every((t) => e.tags.has(t))); }
  spawnParticle() { this.particles++; }
  runCommandAsync(c) { this.commands.push(c); return Promise.resolve({ successCount: 1 }); }
}

class Signal {
  constructor() { this.fns = []; }
  subscribe(f) { this.fns.push(f); return f; }
  fire(ev) { for (const f of this.fns) f(ev); }
}

class Props {
  constructor() { this.props = new Map(); }
  getDynamicProperty(k) { return this.props.get(k); }
  setDynamicProperty(k, v) { if (v === undefined) this.props.delete(k); else this.props.set(k, v); }
}

export class Player extends Props {
  constructor(name, pos) {
    super();
    this.typeId = "minecraft:player";
    this.id = "p-" + name;
    this.name = name;
    this.location = { ...pos };
    this.messages = [];
    this.sounds = [];
    this.titles = [];
    this.items = [];
    this.answers = []; // what this player picks in forms, in order
    this.forms = [];
    const self = this;
    this.onScreenDisplay = {
      setActionBar(t) { self.messages.push("[bar] " + t); },
      setTitle(t, o) { self.titles.push([t, o?.subtitle]); },
    };
  }
  sendMessage(m) { this.messages.push(m); }
  playSound(s) { this.sounds.push(s); }
  getComponent(n) {
    const self = this;
    return n === "minecraft:inventory" ? { container: { addItem(i) { self.items.push(i); } } } : undefined;
  }
}

class World extends Props {
  constructor() {
    super();
    this.dim = new Dimension();
    this.players = [];
    this.afterEvents = { buttonPush: new Signal(), playerSpawn: new Signal() };
  }
  getDimension() { return this.dim; }
  getAllPlayers() { return this.players.slice(); }
}

export const world = new World();

class System {
  constructor() { this.currentTick = 0; this.jobs = new Map(); this.next = 1; }
  runInterval(f, every = 1) { const id = this.next++; this.jobs.set(id, { f, every, at: this.currentTick + every }); return id; }
  runTimeout(f, after = 1) { const id = this.next++; this.jobs.set(id, { f, at: this.currentTick + after, once: true }); return id; }
  run(f) { return this.runTimeout(f, 1); }
  clearRun(id) { this.jobs.delete(id); }
  /** Advances the game by n ticks, running what is due. */
  async advance(n) {
    for (let i = 0; i < n; i++) {
      this.currentTick++;
      for (const [id, j] of [...this.jobs]) {
        if (j.at > this.currentTick || !this.jobs.has(id)) continue;
        if (j.once) this.jobs.delete(id);
        else j.at += j.every;
        j.f();
      }
      await new Promise((r) => setImmediate(r));
    }
  }
}

export const system = new System();

export class ItemStack {
  constructor(type, amount = 1) { this.typeId = type; this.amount = amount; this.nameTag = undefined; this.lore = []; }
  setLore(l) { this.lore = l; }
}
