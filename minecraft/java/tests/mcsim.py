"""A small model of Minecraft Java that runs the data pack's functions, for the tests.

It knows only the commands the pack uses (scoreboard, execute, function, setblock, fill, summon, kill, tag, tp,
data merge entity, tellraw, title, give, playsound, particle, forceload, random) and keeps blocks, entities,
scores and what each player was told. tests/commands.py checks the syntax against the real game; this file checks
what the commands do. It is not Minecraft: no physics, no chunks, buttons are pressed by the test.
"""
import json
import math
import random
import re

BUTTON_TICKS = 20  # a stone button stays powered for 20 ticks
GROUND_Y = -61     # the top block of a superflat world (grass)


def split(s):
    """Splits a command at spaces outside brackets and quotes."""
    out, cur, depth, q = [], "", 0, None
    i = 0
    while i < len(s):
        c = s[i]
        if q:
            cur += c
            if c == "\\":
                cur += s[i + 1]
                i += 1
            elif c == q:
                q = None
        elif c in "\"'":
            q = c
            cur += c
        elif c in "{[":
            depth += 1
            cur += c
        elif c in "}]":
            depth -= 1
            cur += c
        elif c == " " and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += c
        i += 1
    if cur:
        out.append(cur)
    return out


def parse_snbt_text(s):
    """Text components in the pack are JSON (also valid SNBT)."""
    return json.loads(s)


class Entity:
    _n = 0

    def __init__(self, etype, pos, tags=(), name=None):
        Entity._n += 1
        self.id = f"e{Entity._n}"
        self.type = etype
        self.pos = list(pos)
        self.tags = set(tags)
        self.name = name or self.id
        self.told = []      # lines of chat, for players
        self.titles = []
        self.items = []
        self.alive = True

    def __repr__(self):
        return f"<{self.type} {self.name} {self.pos}>"


class Ctx:
    def __init__(self, who, pos):
        self.who = who
        self.pos = list(pos)


class World:
    def __init__(self, files, seed=1):
        self.rng = random.Random(seed)
        self.fns = {}
        for path, text in files.items():
            m = re.match(r"data/([^/]+)/function/(.+)\.mcfunction$", path)
            if m:
                self.fns[f"{m.group(1)}:{m.group(2)}"] = [l for l in text.splitlines() if l and not l.startswith("#")]
        tags = {}
        for path, text in files.items():
            m = re.match(r"data/minecraft/tags/function/(\w+)\.json$", path)
            if m:
                tags[m.group(1)] = json.loads(text)["values"]
        self.tick_fns = tags.get("tick", [])
        self.load_fns = tags.get("load", [])
        self.scores = {}
        self.objectives = set()
        self.blocks = {}
        self.entities = []
        self.forceloaded = []
        self.sounds = 0
        self.pressed = {}   # block position -> ticks left
        self.time = 0
        self.commands_run = 0
        for f in self.load_fns:
            self.call(f, Ctx(None, (0, 0, 0)))

    # ------------------------------------------------------------ the test's hands

    def add_player(self, name, pos):
        p = Entity("minecraft:player", pos, name=name)
        self.entities.append(p)
        return p

    def tick(self, n=1):
        for _ in range(n):
            self.time += 1
            for pos in list(self.pressed):
                self.pressed[pos] -= 1
                if self.pressed[pos] <= 0:
                    del self.pressed[pos]
                    self.blocks[pos] = self.blocks[pos].replace("powered=true", "powered=false")
            for f in self.tick_fns:
                self.call(f, Ctx(None, (0, 0, 0)))

    def press(self, player, pos):
        """The player walks to the button at pos and presses it."""
        pos = tuple(pos)
        b = self.blocks.get(pos, "")
        assert "stone_button" in b, f"no button at {pos}: {b!r}"
        player.pos = [pos[0] + 0.5, pos[1] - 1, pos[2] - 1.5]
        if "powered=true" in b:
            return False
        b = b.replace(",powered=false", "").replace("powered=false,", "")
        self.blocks[pos] = b.replace("]", ",powered=true]", 1)
        self.pressed[pos] = BUTTON_TICKS
        return True

    def score(self, holder, obj="qd"):
        if isinstance(holder, Entity):
            holder = holder.id
        return self.scores.get((holder, obj))

    # ------------------------------------------------------------ running functions

    def call(self, name, ctx):
        lines = self.fns.get(name)
        if lines is None:
            raise KeyError(f"no function {name}")
        result = 0
        for line in lines:
            result = self.run(line, ctx)
        return result

    def run(self, line, ctx):
        self.commands_run += 1
        if self.commands_run > 5_000_000:
            raise RuntimeError("too many commands")
        t = split(line)
        cmd = t[0]
        h = getattr(self, "c_" + cmd, None)
        if h is None:
            raise NotImplementedError(line)
        return h(t[1:], ctx, line)

    # ------------------------------------------------------------ coordinates and selectors

    def surface(self, pos):
        """world_surface: one above the highest block of the column; the model's ground is GROUND_Y."""
        x, z = math.floor(pos[0]), math.floor(pos[2])
        ys = [y for (bx, y, bz) in self.blocks if bx == x and bz == z]
        return max([GROUND_Y] + ys) + 1

    def coords(self, t, ctx):
        out = []
        for k, v in enumerate(t[:3]):
            if v.startswith("~"):
                out.append(ctx.pos[k] + (float(v[1:]) if len(v) > 1 else 0.0))
            elif v.startswith("^"):
                raise NotImplementedError("local coordinates")
            else:
                out.append(float(v))
        return out

    def block_at(self, p):
        return tuple(math.floor(c) for c in p)

    def select(self, sel, ctx):
        if not sel.startswith("@"):
            return [e for e in self.entities if e.alive and e.name == sel]
        kind = sel[1]
        opts = []
        if "[" in sel:
            body = sel[sel.index("[") + 1:-1]
            opts = [o.split("=", 1) for o in re.split(r",(?![^\[{]*[\]}])", body) if o]
        if kind == "s":
            pool = [ctx.who] if ctx.who is not None and ctx.who.alive else []
        elif kind in "ap":
            pool = [e for e in self.entities if e.alive and e.type == "minecraft:player"]
        else:
            pool = [e for e in self.entities if e.alive]
        limit = 1 if kind == "p" else None
        for k, v in opts:
            if k == "type":
                neg = v.startswith("!")
                v = v.lstrip("!")
                v = v if ":" in v else "minecraft:" + v
                pool = [e for e in pool if (e.type == v) != neg]
            elif k == "tag":
                neg = v.startswith("!")
                v = v.lstrip("!")
                pool = [e for e in pool if (v in e.tags) != neg]
            elif k == "distance":
                lo, hi = parse_range(v)
                pool = [e for e in pool if lo <= dist(e.pos, ctx.pos) <= hi]
            elif k == "limit":
                limit = int(v)
            else:
                raise NotImplementedError(f"selector option {k}")
        if kind == "p" or limit is not None:
            pool.sort(key=lambda e: dist(e.pos, ctx.pos))
        if limit is not None:
            pool = pool[:limit]
        return pool

    def holder(self, h, ctx):
        if h.startswith("@"):
            return [e.id for e in self.select(h, ctx)]
        return [h]

    # ------------------------------------------------------------ commands

    def c_scoreboard(self, t, ctx, line):
        if t[0] == "objectives":
            assert t[1] == "add"
            self.objectives.add(t[2])
            return 1
        assert t[0] == "players", line
        sub = t[1]
        if sub in ("set", "add", "remove"):
            obj = t[3]
            assert obj in self.objectives, f"no objective {obj}"
            n = 0
            for h in self.holder(t[2], ctx):
                k = (h, obj)
                v = int(t[4])
                if sub == "set":
                    self.scores[k] = v
                elif sub == "add":
                    self.scores[k] = self.scores.get(k, 0) + v
                else:
                    self.scores[k] = self.scores.get(k, 0) - v
                self.scores[k] = wrap(self.scores[k])
                n += 1
            return n
        if sub == "operation":
            ta, oa, op, sb, ob = t[2], t[3], t[4], t[5], t[6]
            assert oa in self.objectives and ob in self.objectives
            for a in self.holder(ta, ctx):
                for b in self.holder(sb, ctx):
                    ka, kb = (a, oa), (b, ob)
                    x = self.scores.get(ka, 0)
                    if kb not in self.scores:
                        raise AssertionError(f"{line}: {b} has no score")
                    y = self.scores[kb]
                    if op == "=":
                        x = y
                    elif op == "+=":
                        x += y
                    elif op == "-=":
                        x -= y
                    elif op == "*=":
                        x *= y
                    elif op == "/=":
                        if y != 0:
                            x = x // y   # Java's Math.floorDiv
                    elif op == "%=":
                        if y != 0:
                            x = x - y * (x // y)  # Math.floorMod
                    elif op == "><":
                        self.scores[kb] = x
                        x = y
                    elif op == "<":
                        x = min(x, y)
                    elif op == ">":
                        x = max(x, y)
                    else:
                        raise NotImplementedError(op)
                    if abs(x) > 2 ** 31 - 1:
                        raise OverflowError(f"{line}: {x} does not fit in a score")
                    self.scores[ka] = x
            return 1
        if sub == "reset":
            for h in self.holder(t[2], ctx):
                self.scores.pop((h, t[3]), None)
            return 1
        raise NotImplementedError(line)

    def c_function(self, t, ctx, line):
        return self.call(t[0], ctx)

    def c_execute(self, t, ctx, line):
        return self._exec(t, [ctx], line)

    def _exec(self, t, ctxs, line):
        i = 0
        store = None
        while i < len(t):
            w = t[i]
            if w == "run":
                rest = " ".join(t[i + 1:])
                total = 0
                for c in ctxs:
                    r = self.run(rest, c)
                    total += 1 if r else 0
                    if store:
                        self._store(store, c, r)
                return total
            if w == "as":
                ctxs = [Ctx(e, c.pos) for c in ctxs for e in self.select(t[i + 1], c)]
                i += 2
            elif w == "at":
                ctxs = [Ctx(c.who, e.pos) for c in ctxs for e in self.select(t[i + 1], c)]
                i += 2
            elif w == "positioned" and t[i + 1] == "over":
                ctxs = [Ctx(c.who, [c.pos[0], self.surface(c.pos), c.pos[2]]) for c in ctxs]
                i += 3
            elif w == "positioned":
                if t[i + 1] == "as":
                    ctxs = [Ctx(c.who, e.pos) for c in ctxs for e in self.select(t[i + 2], c)]
                    i += 3
                else:
                    ctxs = [Ctx(c.who, self.coords(t[i + 1:i + 4], c)) for c in ctxs]
                    i += 4
            elif w == "align":
                assert t[i + 1] == "xyz"
                ctxs = [Ctx(c.who, [math.floor(v) for v in c.pos]) for c in ctxs]
                i += 2
            elif w in ("if", "unless"):
                want = w == "if"
                kind = t[i + 1]
                if kind == "score":
                    if t[i + 4] == "matches":
                        lo, hi = parse_range(t[i + 5])
                        test = lambda c, a=t[i + 2], o=t[i + 3], lo=lo, hi=hi: any(
                            (h, o) in self.scores and lo <= self.scores[(h, o)] <= hi for h in self.holder(a, c))
                        n = 6
                    else:
                        a, o, op, b, ob = t[i + 2:i + 7]

                        def test(c, a=a, o=o, op=op, b=b, ob=ob):
                            for h in self.holder(a, c):
                                for g in self.holder(b, c):
                                    if (h, o) not in self.scores or (g, ob) not in self.scores:
                                        continue
                                    x, y = self.scores[(h, o)], self.scores[(g, ob)]
                                    if {"<": x < y, "<=": x <= y, "=": x == y, ">": x > y, ">=": x >= y}[op]:
                                        return True
                            return False
                        n = 7
                elif kind == "block":
                    def test(c, p=t[i + 2:i + 5], b=t[i + 5]):
                        return block_matches(self.blocks.get(self.block_at(self.coords(p, c)), "minecraft:air"), b)
                    n = 6
                elif kind == "entity":
                    test = lambda c, s=t[i + 2]: bool(self.select(s, c))
                    n = 3
                else:
                    raise NotImplementedError(line)
                kept = [c for c in ctxs if test(c) == want]
                if i + n >= len(t):   # the condition ends the command: its result is the count
                    r = len(kept)
                    if store:
                        for c in ctxs:
                            self._store(store, c, 1 if kept else 0)
                    return r
                ctxs = kept
                i += n
            elif w == "store":
                assert t[i + 2] == "score"
                store = (t[i + 1], t[i + 3], t[i + 4])
                i += 5
            else:
                raise NotImplementedError(f"execute {w}: {line}")
        return len(ctxs)

    def _store(self, store, ctx, r):
        kind, h, obj = store
        v = (1 if r else 0) if kind == "success" else int(r or 0)
        for x in self.holder(h, ctx):
            self.scores[(x, obj)] = v

    def c_random(self, t, ctx, line):
        assert t[0] == "value"
        lo, hi = parse_range(t[1])
        return self.rng.randint(int(lo), int(hi))

    def c_setblock(self, t, ctx, line):
        p = self.block_at(self.coords(t[:3], ctx))
        self.blocks[p] = normal_block(t[3])
        return 1

    def c_fill(self, t, ctx, line):
        a = self.block_at(self.coords(t[:3], ctx))
        b = self.block_at(self.coords(t[3:6], ctx))
        lo = [min(x, y) for x, y in zip(a, b)]
        hi = [max(x, y) for x, y in zip(a, b)]
        vol = (hi[0] - lo[0] + 1) * (hi[1] - lo[1] + 1) * (hi[2] - lo[2] + 1)
        assert vol <= 32768, f"fill of {vol} blocks: {line}"
        blk = normal_block(t[6])
        for x in range(lo[0], hi[0] + 1):
            for y in range(lo[1], hi[1] + 1):
                for z in range(lo[2], hi[2] + 1):
                    if blk == "minecraft:air":
                        self.blocks.pop((x, y, z), None)
                    else:
                        self.blocks[(x, y, z)] = blk
        return vol

    def c_summon(self, t, ctx, line):
        pos = self.coords(t[1:4], ctx) if len(t) > 1 else ctx.pos
        nbt = t[4] if len(t) > 4 else "{}"
        tags = re.search(r"Tags:\[([^\]]*)\]", nbt)
        name = re.search(r'CustomName:"([^"]*)"', nbt)
        e = Entity(t[0], pos, tags=[x.strip('"') for x in tags.group(1).split(",")] if tags else (),
                   name=name.group(1) if name else None)
        self.entities.append(e)
        return 1

    def c_kill(self, t, ctx, line):
        for e in self.select(t[0], ctx):
            e.alive = False
        self.entities = [e for e in self.entities if e.alive]
        return 1

    def c_tag(self, t, ctx, line):
        for e in self.select(t[0], ctx):
            (e.tags.add if t[1] == "add" else e.tags.discard)(t[2])
        return 1

    def c_tp(self, t, ctx, line):
        for e in self.select(t[0], ctx):
            e.pos = self.coords(t[1:4], ctx)
        return 1

    def c_data(self, t, ctx, line):
        assert t[0] == "merge" and t[1] == "entity"
        name = re.search(r'CustomName:"([^"]*)"', t[3])
        for e in self.select(t[2], ctx):
            if name:
                e.name = name.group(1)
        return 1

    def render(self, comp, ctx):
        if isinstance(comp, str):
            return comp
        if isinstance(comp, list):
            return "".join(self.render(c, ctx) for c in comp)
        if "score" in comp:
            hs = self.holder(comp["score"]["name"], ctx)
            v = self.scores.get((hs[0], comp["score"]["objective"])) if hs else None
            assert v is not None, f"no score for {comp}"
            return str(v)
        if "selector" in comp:
            return ", ".join(e.name for e in self.select(comp["selector"], ctx))
        return comp.get("text", "")

    def c_tellraw(self, t, ctx, line):
        comp = parse_snbt_text(" ".join(t[1:]))
        for e in self.select(t[0], ctx):
            e.told.append(self.render(comp, Ctx(e, e.pos)))
        return 1

    def c_title(self, t, ctx, line):
        comp = parse_snbt_text(" ".join(t[2:]))
        for e in self.select(t[0], ctx):
            e.titles.append(self.render(comp, ctx))
        return 1

    def c_give(self, t, ctx, line):
        for e in self.select(t[0], ctx):
            e.items.append(t[1])
        return 1

    def c_playsound(self, t, ctx, line):
        self.sounds += 1
        return 1

    def c_particle(self, t, ctx, line):
        return 1

    def c_forceload(self, t, ctx, line):
        self.forceloaded.append((t[0], self.coords([t[1], "0", t[2]], ctx), self.coords([t[3], "0", t[4]], ctx)))
        return 1


def wrap(v):
    if abs(v) > 2 ** 31 - 1:
        raise OverflowError(v)
    return v


def dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def parse_range(v):
    if ".." in v:
        lo, hi = v.split("..")
        return (float(lo) if lo else -math.inf, float(hi) if hi else math.inf)
    return (float(v), float(v))


def normal_block(b):
    return b if b.startswith("minecraft:") else "minecraft:" + b


def block_matches(stored, want):
    sid = stored.split("[")[0].split("{")[0]
    wid = normal_block(want).split("[")[0]
    if sid != wid:
        return False
    if "[" in want:
        props = want[want.index("[") + 1:want.index("]")].split(",")
        have = stored[stored.index("[") + 1:stored.index("]")].split(",") if "[" in stored else []
        return all(p in have for p in props)
    return True
