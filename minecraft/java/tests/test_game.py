"""Plays the Java data pack on a model of the game (mcsim.py) and checks its commands against Minecraft's command
tree (commands.py).

    python3 -m unittest discover -s minecraft/java/tests -p 'test_*.py' -v

The command check downloads Mojang's command tree for each version from misode/mcmeta once (into java/.cache);
without network it is skipped, the rest runs offline.
"""
import os
import random
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import gen  # noqa: E402
import mcsim  # noqa: E402

FILES, PK = gen.pack_files()
BUTTONS = {bid: (x, z) for bid, x, z, _ in PK.buttons}
Y = -60  # the player stands at y=-60 in a superflat world


class Game:
    """A world with the pack, built around a player at the origin, language English unless told otherwise."""

    def __init__(self, seed=1, lang="en", players=("Alex",)):
        self.w = mcsim.World(FILES, seed=seed)
        # the first player spawns a little in the air, as can happen: the dojo still stands on the ground
        self.players = [self.w.add_player(n, (0.5, Y + 2.3, 0.5 + 3 * i)) for i, n in enumerate(players)]
        self.p = self.players[0]
        self.w.tick(85)
        assert self.w.score("#state") == 2, "the dojo was not built"
        self.o = next(e for e in self.w.entities if "qd_o" in e.tags).pos
        for q in self.players:
            if lang:
                self.press("gate_en" if lang == "en" else "gate_de", q)

    def pos(self, bid):
        x, z = BUTTONS[bid]
        return (int(self.o[0]) + x, int(self.o[1]) + 1, int(self.o[2]) + z)

    def press(self, bid, who=None, wait=2):
        who = who or self.p
        while not self.w.press(who, self.pos(bid)):
            self.w.tick(1)
        self.w.tick(wait)

    def release(self):
        self.w.tick(mcsim.BUTTON_TICKS + 1)

    def said(self, who=None):
        return "\n".join((who or self.p).told)

    def column(self, x, z):
        """Lantern colours from the bottom: 'r', 'b', 'g' (hidden), then the cap: 'L' light or 'T' twist."""
        out = ""
        for k in range(gen.COLUMN + 1):
            b = self.w.blocks.get((int(self.o[0]) + x, int(self.o[1]) + k, int(self.o[2]) + z), "")
            out += {"minecraft:red_concrete": "r", "minecraft:light_blue_concrete": "b",
                    "minecraft:gray_concrete": "g", "minecraft:sea_lantern": "L",
                    "minecraft:purple_concrete": "T"}.get(b, "?")
        return out

    def s(self, name):
        return self.w.score(name)

    def lantern(self, reg, i):
        q, x, z, label, hide = PK.lanterns[reg][i]
        return self.column(x, z)


class CommandTreeTest(unittest.TestCase):
    """Every line must parse in each checked version of Minecraft Java, or the game refuses the function."""

    def test_every_command_parses_in_every_version(self):
        import commands
        for v in gen.CHECKED_VERSIONS:
            try:
                bad = commands.check_files(FILES, v)
            except OSError as e:
                if os.environ.get("CI"):
                    raise
                self.skipTest(f"no network for the command tree of {v}: {e}")
            self.assertEqual(bad[:5], [], f"Minecraft {v}")

    def test_the_checker_catches_mistakes(self):
        import commands
        try:
            g = commands.Game("26.4")
        except OSError as e:
            if os.environ.get("CI"):
                raise
            self.skipTest(str(e))
        for wrong in ["scoreboard players frob #a qd 1",
                      "setblock ~ ~ ~ minecraft:stone_button[powerd=true]",
                      "setblock ~ ~ ~ minecraft:no_such_block",
                      "function qdojo:Upper",
                      "gamerule doDaylightCycle false",
                      "execute as @e[type=minecraft:nope] run say hi",
                      "data merge entity @e {CustomName:\"x\"}",
                      "tp @s ~ ~",
                      "op Alex"]:
            self.assertIsNotNone(g.check(wrong), wrong)
        for right in ["setblock ~1 ~ ~2 minecraft:stone_button[face=floor,facing=north]",
                      "execute if score #a qd matches 1.. run function qdojo:x",
                      "gamerule advance_time false"]:
            self.assertIsNone(g.check(right), right)

    def test_sounds_and_ids_exist(self):
        import commands
        import re
        try:
            g = commands.Game("1.21.5")
        except OSError as e:
            if os.environ.get("CI"):
                raise
            self.skipTest(str(e))
        for text in FILES.values():
            for s in re.findall(r"playsound minecraft:([a-z0-9_.]+)", text):
                self.assertIn(s, g.reg["sound_event"], s)


class PackTest(unittest.TestCase):
    def test_pack_mcmeta_covers_the_checked_versions(self):
        import json
        m = json.loads(FILES["pack.mcmeta"])["pack"]
        self.assertEqual((m["min_format"], m["max_format"]), (gen.MIN_FORMAT, gen.MAX_FORMAT))
        self.assertEqual(m["supported_formats"], [gen.MIN_FORMAT, gen.MAX_FORMAT])
        self.assertEqual(m["pack_format"], gen.MIN_FORMAT)

    def test_function_names_are_lower_case(self):
        for p in FILES:
            self.assertEqual(p, p.lower(), p)

    def test_texts_come_from_the_bedrock_world_in_both_languages(self):
        t = gen.load_texts()
        self.assertEqual(set(t["en"]), set(t["de"]))
        self.assertGreater(len(t["en"]), 90)
        self.assertEqual(t["de"]["count.name"], "Graf Dekohärenz")

    def test_no_two_things_share_a_block(self):
        g = Game()
        spots = []
        for bid, (x, z) in BUTTONS.items():
            spots += [(x, 1, z), (x, 1, z + (1 if z >= 0 else -1))]
        for reg, items in PK.lanterns.items():
            for q, x, z, label, hide in items:
                spots += [(x, k, z) for k in range(gen.COLUMN + 1)]
        self.assertEqual(len(spots), len(set(spots)))
        # every button has a floating label above the block behind it
        labels = {(round(e.pos[0] - g.o[0] - 0.5), round(e.pos[2] - g.o[2] - 0.5))
                  for e in g.w.entities if "qd_label" in e.tags}
        for bid, (x, z) in BUTTONS.items():
            self.assertIn((x, z + (1 if z >= 0 else -1)), labels, bid)
        # every button really stands on a pedestal
        for bid in BUTTONS:
            p = g.pos(bid)
            self.assertIn("stone_button", g.w.blocks[p])
            self.assertEqual(g.w.blocks[(p[0], p[1] - 1, p[2])], gen.BLOCK["pedestal"])


class SimulatorTest(unittest.TestCase):
    """The integer simulator against exact amplitudes, for random spells."""

    def exact(self, n, ops):
        s = 2 ** -0.5
        a = [0.0] * (1 << n)
        a[0] = 1.0
        for op, q in ops:
            if op == "h":
                b = 1 << q
                for i in range(len(a)):
                    if not i & b:
                        x, y = a[i], a[i | b]
                        a[i], a[i | b] = s * (x + y), s * (x - y)
            elif op == "x":
                b = 1 << q
                for i in range(len(a)):
                    if not i & b:
                        a[i], a[i | b] = a[i | b], a[i]
            elif op == "z":
                for i in range(len(a)):
                    if i & (1 << q):
                        a[i] = -a[i]
            elif op == "cx":
                c, t = q
                for i in range(len(a)):
                    if i & (1 << c) and not i & (1 << t):
                        a[i], a[i | (1 << t)] = a[i | (1 << t)], a[i]
        return a

    def test_random_circuits_match(self):
        rng = random.Random(7)
        w = mcsim.World(FILES)
        ctx = mcsim.Ctx(None, (0, 0, 0))
        for reg, n in (("wave", 1), ("blue", 2), ("tele", 3)):
            for trial in range(60):
                w.call(f"qdojo:r/{reg}/reset", ctx)
                ops = []
                for _ in range(rng.randint(1, 40)):
                    k = rng.choice(["h", "x", "z", "cx"] if n > 1 else ["h", "x", "z"])
                    if k == "cx":
                        c, t = rng.sample(range(n), 2)
                        ops.append(("cx", (c, t)))
                        w.call(f"qdojo:r/{reg}/cx{c}{t}", ctx)
                    else:
                        q = rng.randrange(n)
                        ops.append((k, q))
                        w.call(f"qdojo:r/{reg}/{k}{q}", ctx)
                w.call(f"qdojo:r/{reg}/probs", ctx)
                a = self.exact(n, ops)
                for i in range(1 << n):
                    self.assertAlmostEqual(w.score(f"#{reg}.b{i}"), 1000 * a[i] ** 2, delta=3, msg=(reg, ops))
                for q in range(n):
                    p1 = sum(a[i] ** 2 for i in range(1 << n) if i & (1 << q))
                    self.assertAlmostEqual(w.score(f"#{reg}.p{q}"), 1000 * p1, delta=4)
                # the sum of squares stays in range, so nothing overflows
                w.call(f"qdojo:r/{reg}/total", ctx)
                self.assertTrue(gen.T_LOW <= w.score("#T") <= gen.T_HIGH, w.score("#T"))

    def test_measurement_is_fair_and_collapses(self):
        w = mcsim.World(FILES, seed=11)
        ctx = mcsim.Ctx(None, (0, 0, 0))
        ones = 0
        for _ in range(2000):
            w.call("qdojo:r/super/reset", ctx)
            w.call("qdojo:r/super/h0", ctx)
            w.call("qdojo:r/super/m0", ctx)
            m = w.score("#m")
            ones += m
            w.call("qdojo:r/super/probs", ctx)
            self.assertEqual(w.score("#super.p0"), 1000 * m)
        self.assertTrue(900 < ones < 1100, ones)

    def test_bell_pair_always_agrees(self):
        w = mcsim.World(FILES, seed=5)
        ctx = mcsim.Ctx(None, (0, 0, 0))
        seen = set()
        for _ in range(200):
            w.call("qdojo:r/twins/reset", ctx)
            w.call("qdojo:r/twins/h0", ctx)
            w.call("qdojo:r/twins/cx01", ctx)
            w.call("qdojo:r/twins/m0", ctx)
            a = w.score("#m")
            w.call("qdojo:r/twins/m1", ctx)
            b = w.score("#m")
            self.assertEqual(a, b)
            seen.add(a)
        self.assertEqual(seen, {0, 1})

    def test_twist_shows_minus_phase(self):
        w = mcsim.World(FILES)
        ctx = mcsim.Ctx(None, (0, 0, 0))
        for ops, twist in ((["h0"], 0), (["h0", "z0"], 1), (["x0", "h0"], 1), (["h0", "z0", "h0"], 0)):
            w.call("qdojo:r/wave/reset", ctx)
            for o in ops:
                w.call(f"qdojo:r/wave/{o}", ctx)
            w.call("qdojo:r/wave/probs", ctx)
            self.assertEqual(w.score("#wave.w0"), twist, ops)


class StationsTest(unittest.TestCase):
    def test_world_is_built_once_with_heroes_and_forceloads_cleanly(self):
        g = Game()
        self.assertEqual(g.o[1], Y)    # on the ground, not where the player floated
        kinds = sorted(e.type for e in g.w.entities if "qd" in e.tags and "qd_label" not in e.tags)
        self.assertEqual(kinds, ["minecraft:allay", "minecraft:villager", "minecraft:villager", "minecraft:villager"])
        self.assertEqual([f[0] for f in g.w.forceloaded], ["add", "remove"])
        self.assertIn("The Quantum Dojo is ready", g.said())
        g.w.tick(100)
        self.assertEqual(len([e for e in g.w.entities if "qd_o" in e.tags]), 1)
        # the welcome line was said once
        self.assertEqual(g.said().count("Press ENGLISH or DEUTSCH"), 1)

    def test_language_switch_and_german_texts(self):
        g = Game(lang="de")
        self.assertIn("Hallo, ich bin Lumi!", g.said())
        self.assertNotIn("Hi, I am Lumi!", g.said())
        names = {e.name for e in g.w.entities if "qd_count" in e.tags}
        self.assertEqual(names, {"Graf Dekohärenz"})

    def test_station_1_x_and_quiz(self):
        g = Game()
        self.assertEqual(g.lantern("flip", 0), "bbbbL")
        g.press("flip_q0")
        self.assertIn("first reach the goal", g.said())
        g.press("flip_X")
        self.assertEqual(g.lantern("flip", 0), "rrrrL")
        self.assertIn("Red! X flips 0 to 1", g.said())
        self.assertIn("A lantern is red (1). You cast X two times", g.said())
        self.assertIn("1) Blue", g.said())
        # QUIZ_ORDER flip = [2, 1, 3]: button 1 is "Blue" (wrong), button 2 is "Red" (right)
        g.release()
        g.press("flip_q0")
        self.assertIn("Not quite", g.said())
        self.assertIsNone(g.w.score(g.p, "qd_flip"))
        g.release()
        g.press("flip_q1")
        self.assertEqual(g.w.score(g.p, "qd_flip"), 1)
        self.assertIn("Right! Station passed.", g.said())

    def test_station_2_six_looks(self):
        g = Game(seed=4)
        g.press("super_LOOK")
        self.assertIn("not in superposition", g.said())
        for k in range(6):
            g.release()
            g.press("super_H")
            # after a red look, H gives the twist: half and half with a minus phase
            self.assertIn(g.lantern("super", 0), ("rrbbL", "rrbbT"))
            g.release()
            g.press("super_LOOK")
            self.assertIn(g.lantern("super", 0), ("rrrrL", "bbbbL"))
        self.assertEqual(g.s("#super.c0") + g.s("#super.c1"), 6)
        self.assertIn(f"The Count saw blue {g.s('#super.c0')} times and red {g.s('#super.c1')} times", g.said())
        right = gen.QUIZ_ORDER["super"].index(1)
        g.press(f"super_q{right}")
        self.assertEqual(g.w.score(g.p, "qd_super"), 1)

    def test_station_3_interference(self):
        g = Game()
        g.press("wave_H")
        self.assertEqual(g.lantern("wave", 0), "rrbbL")
        g.release()
        g.press("wave_H")
        self.assertEqual(g.lantern("wave", 0), "bbbbL")    # H twice: blue again
        self.assertNotIn("H, Z, H", g.said())
        g.release()
        g.press("wave_H")
        g.release()
        g.press("wave_Z")
        self.assertEqual(g.lantern("wave", 0), "rrbbT")    # the twist is shown on top
        g.release()
        g.press("wave_H")
        self.assertEqual(g.lantern("wave", 0), "rrrrL")
        self.assertIn("H, Z, H: the twist turned the waves around", g.said())

    def test_station_4_twins(self):
        g = Game(seed=9)
        g.press("twins_LOOK")
        self.assertIn("not twins yet", g.said())
        outcomes = set()
        for k in range(4):
            g.release()
            g.press("twins_H")
            g.release()
            g.press("twins_LINK")
            self.assertEqual(g.lantern("twins", 0)[:4], "rrbb")
            self.assertEqual(g.lantern("twins", 1)[:4], "rrbb")
            g.release()
            g.press("twins_LOOK")
            a, b = g.lantern("twins", 0), g.lantern("twins", 1)
            self.assertEqual(a, b)
            outcomes.add(a)
        self.assertIn("Always the same colour!", g.said())
        self.assertEqual(g.s("#twins.done"), 1)

    def teleport(self, g, fix=True):
        for b in ("tele_SECRET", "tele_TWINS", "tele_SPELL"):
            g.press(b)
            g.release()
            self.assertEqual(g.lantern("tele", 0)[0], "g")   # the secret stays hidden
        g.press("tele_LOOK")
        self.assertEqual(g.s("#tele.ph"), 4)
        lumi = next(e for e in g.w.entities if "qd_lumi" in e.tags)
        g.w.tick(20)
        mid = lumi.pos[0] - g.o[0]
        self.assertTrue(gen.AREA_X["tele"] < mid < gen.AREA_X["bob"], mid)
        g.w.tick(25)
        self.assertEqual(g.s("#tele.ph"), 5)
        m, a = g.s("#tele.m0"), g.s("#tele.m1")
        self.assertIn(f"Bits at Bob's tower: {m} {a}", g.said())
        if fix:
            if a:
                g.press("bob_X")
                g.release()
            if m:
                g.press("bob_Z")
                g.release()
        g.press("bob_CHECK")
        g.release()
        return m, a

    def test_station_5_teleport_works_for_every_secret_and_every_outcome(self):
        seen = set()
        for seed in range(40):
            g = Game(seed=seed)
            m, a = self.teleport(g)
            seen.add((m, a, g.s("#tele.s0"), g.s("#tele.s1")))
            self.assertIn("Bob's lantern now holds the secret!", g.said(), seed)
        self.assertEqual({(m, a) for m, a, _, _ in seen}, {(0, 0), (0, 1), (1, 0), (1, 1)})
        self.assertGreaterEqual(len({(s0, s1) for _, _, s0, s1 in seen}), 6)

    def test_station_5_wrong_fix_fails(self):
        fails = 0
        for seed in range(30):
            g = Game(seed=seed)
            m, a = self.teleport(g, fix=False)
            if (m, a) != (0, 0):
                self.assertIn("Not yet: Bob's lantern is not the secret", g.said(), seed)
                self.assertNotIn("now holds the secret", g.said())
                fails += 1
        self.assertGreater(fails, 10)
        # a wrong extra spell also fails: Z and X on the right answer
        g = Game(seed=3)
        m, a = self.teleport(g)
        g.press("bob_X")
        g.release()
        g.press("bob_CHECK")
        self.assertIn("Not yet", g.said())

    def test_bob_waits_for_the_bits(self):
        g = Game()
        g.press("bob_CHECK")
        self.assertIn("Bob has no bits yet", g.said())
        g.release()
        g.press("tele_TWINS")
        self.assertIn("First press SECRET", g.said())

    def test_entering_a_station_explains_it_once(self):
        g = Game()
        g.p.pos = [g.o[0] + gen.AREA_X["wave"], g.o[1], g.o[2] + 1]
        g.w.tick(25)
        self.assertEqual(g.said().count("Station 3: Magic waves"), 1)
        g.press("wave_help")
        self.assertEqual(g.said().count("Station 3: Magic waves"), 2)


def pass_all(g, who=None):
    who = who or g.p
    for st in gen.STATIONS:
        g.w.scores[(who.id, f"qd_{st}")] = 1


SOLUTIONS = dict(gen.TASKS)


class DuelTest(unittest.TestCase):
    def play_round(self, g, side="blue", who=None):
        task = gen.TASKS[g.s("#duel.task")][0]
        for m in SOLUTIONS[task]:
            g.press(f"{side}_{m}", who, wait=1)
            g.w.tick(mcsim.BUTTON_TICKS)
        g.press(f"{side}_DONE", who, wait=1)
        g.w.tick(mcsim.BUTTON_TICKS)
        return task

    def test_quick_player_beats_the_count_and_gets_the_belt(self):
        g = Game(seed=2)
        pass_all(g)
        g.press("dojo_start")
        self.assertIn("Duel! Alex against Count Decoherence", g.said())
        tasks = []
        while g.s("#duel.on") == 1:
            tasks.append(self.play_round(g))
            self.assertLess(len(tasks), 6)
        self.assertEqual(g.s("#duel.blue"), 3)
        self.assertEqual(len(set(tasks)), len(tasks))    # no task twice
        self.assertIn("Alex wins the duel!", g.said())
        self.assertEqual(g.w.score(g.p, "qd_belt"), 1)
        self.assertTrue(g.p.items and g.p.items[0].startswith("minecraft:yellow_wool[minecraft:custom_name="))
        self.assertIn("YELLOW BELT!", g.p.titles)

    def test_every_task_is_solved_by_its_solution_and_not_by_nothing(self):
        for k, (tid, sol) in enumerate(gen.TASKS):
            g = Game()
            g.press("dojo_start")
            g.w.scores[("#duel.task", "qd")] = k
            g.release()
            g.press("blue_DONE")
            self.assertEqual(g.s("#duel.blue"), 0, tid)
            self.assertEqual(g.s("#blue.lock") > 0, True)
            g.w.tick(gen.LOCK_TICKS + mcsim.BUTTON_TICKS)
            for m in sol:
                g.press(f"blue_{m}")
                g.release()
            g.press("blue_DONE")
            self.assertEqual(g.s("#duel.blue"), 1, tid)

    def test_red_no_x_rejects_x(self):
        g = Game()
        g.press("dojo_start")
        k = [t for t, _ in gen.TASKS].index("redNoX")
        g.w.scores[("#duel.task", "qd")] = k
        g.release()
        g.press("blue_XA")
        g.release()
        g.press("blue_DONE")
        self.assertEqual(g.s("#duel.blue"), 0)

    def test_idle_player_loses_to_the_count(self):
        g = Game(seed=5)
        pass_all(g)
        g.press("dojo_start")
        g.w.tick(20 * 120)
        self.assertEqual(g.s("#duel.on"), 0)
        self.assertEqual(g.s("#duel.red"), 3)
        self.assertIn("Count Decoherence wins this time", g.said())
        self.assertIn("The Count casts", g.said())
        self.assertIsNone(g.w.score(g.p, "qd_belt"))

    def test_the_count_slips_sometimes_but_still_wins_alone(self):
        slips = 0
        for seed in range(12):
            g = Game(seed=seed)
            g.press("dojo_start")
            g.w.tick(20 * 150)
            self.assertEqual(g.s("#duel.red"), 3, seed)
            slips += g.said().count("The Count casts") > 0
        self.assertGreater(slips, 0)

    def test_without_five_stations_the_duel_is_practice(self):
        g = Game(seed=2)
        g.press("dojo_start")
        self.assertIn("Pass all five stations first", g.said())
        while g.s("#duel.on") == 1:
            self.play_round(g)
        self.assertIsNone(g.w.score(g.p, "qd_belt"))

    def test_two_friends(self):
        g = Game(seed=8, players=("Alex", "Sam"))
        alex, sam = g.players
        pass_all(g, sam)
        sam.pos = [g.o[0] + gen.SIDE_CENTER["red"], g.o[1], g.o[2]]
        alex.pos = [g.o[0] + gen.SIDE_CENTER["blue"], g.o[1], g.o[2]]
        g.press("dojo_start", alex)
        sam.pos = [g.o[0] + gen.SIDE_CENTER["red"], g.o[1], g.o[2]]
        self.assertIn("Duel! Alex against Sam", g.said(alex))
        self.assertEqual(g.s("#duel.solo"), 0)
        while g.s("#duel.on") == 1:
            self.play_round(g, "red", sam)
        self.assertEqual(g.s("#duel.red"), 3)
        self.assertIn("Sam wins the duel!", g.said(sam))
        self.assertEqual(g.w.score(sam, "qd_belt"), 1)
        self.assertNotIn("The Count casts", g.said(alex))

    def test_red_rig_is_the_counts_in_a_solo_duel(self):
        g = Game()
        g.press("dojo_start")
        g.release()
        g.press("red_HA")
        self.assertIn("The red side is Count Decoherence's", g.said())


if __name__ == "__main__":
    unittest.main()
