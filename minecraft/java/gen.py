"""Generates the Quantum Dojo data pack for Minecraft Java Edition (standard library only).

Minecraft Java has no scripts, so the whole game is written in commands: a data pack of .mcfunction files that the
game runs every tick. This file writes those functions. The same five stations, quizzes and duel as the Bedrock
world (../behavior_pack), the same texts (read from ../behavior_pack/scripts/text.js), simpler heroes: Lumi the
allay follows the player and flies the two bits at the teleport tower; Sensei Ket and Count Decoherence stand still.

The lanterns are a small state-vector simulator in scoreboard integers. Each amplitude is an integer around 10000;
H adds and subtracts, X and LINK swap, Z negates, and after every step all amplitudes are halved or doubled so that
their squares add up to between 0.5 and 2 times 10^8. Only ratios matter (chances are computed as a share of that
sum), so no square roots are needed and every Clifford step (X, Z, H, LINK) is exact.

Every position is relative to an origin: a marker entity summoned where the first player stood. The road runs east
(+x); players walk on it at z=0 and face south (+z), towards the buttons (z=2) and the lanterns (z=6).
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEXT_JS = HERE.parent / "behavior_pack" / "scripts" / "text.js"
NS = "qdojo"

# Formats of the game versions this pack is written and checked for: 71 is Java 1.21.5 (text components in SNBT),
# 129 is Java 26.4. The command checks in tests/ run against the command tree of every version in CHECKED_VERSIONS.
MIN_FORMAT = 71
MAX_FORMAT = 129
CHECKED_VERSIONS = ["1.21.5", "1.21.8", "1.21.10", "1.21.11", "26.1", "26.2", "26.3", "26.4"]

S = 10000                # amplitude of a plain lantern
T_HIGH = 200_000_000     # renormalise when the sum of squares leaves [T_LOW, T_HIGH]
T_LOW = 50_000_000
COLUMN = 4               # lantern column height
LOCK_TICKS = 60          # a wrong DONE in the duel locks a side for 3 seconds

# ---------------------------------------------------------------- texts


def load_texts():
    """Reads TEXT from text.js: {"en": {key: str}, "de": {...}}."""
    src = TEXT_JS.read_text(encoding="utf-8")
    out = {}
    starts = [(m.start(), m.group(1)) for m in re.finditer(r"^  (en|de): \{$", src, re.M)]
    for i, (pos, lang) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else src.index("\n};", pos)
        block = src[pos:end]
        table = {}
        for m in re.finditer(r'"([\w.]+)":\s*((?:"(?:[^"\\]|\\.)*"\s*\+?\s*)+),', block):
            table[m.group(1)] = "".join(json.loads(s) for s in re.findall(r'"(?:[^"\\]|\\.)*"', m.group(2)))
        out[lang] = table
    return out


# Texts only the Java world needs (no forms: questions are answered with buttons 1, 2, 3).
JAVA_TEXT = {
    "en": {
        "j.hello": "Welcome to the Quantum Dojo! Press ENGLISH or DEUTSCH at the gate.",
        "j.lang": "Language: English.",
        "j.answer": "Answer with the buttons 1, 2 and 3 of this station.",
        "j.quizFirst": "Sensei Ket: first reach the goal of this station, then I ask my question.",
        "j.passedAll": "You passed all five stations. Go to the dojo at the end of the road!",
        "j.built": "The Quantum Dojo is ready. Follow the road to the east.",
        "j.needBlue": "Stand on the BLUE side of the dojo and press START.",
        "j.lumiOff": "Lumi is flying. Wait for the bits!",
    },
    "de": {
        "j.hello": "Willkommen im Quanten-Dojo! Drück ENGLISH oder DEUTSCH am Tor.",
        "j.lang": "Sprache: Deutsch.",
        "j.answer": "Antworte mit den Knöpfen 1, 2 und 3 dieser Station.",
        "j.quizFirst": "Sensei Ket: Erreiche zuerst das Ziel dieser Station, dann stelle ich meine Frage.",
        "j.passedAll": "Du hast alle fünf Stationen bestanden. Geh zum Dojo am Ende des Weges!",
        "j.built": "Das Quanten-Dojo ist fertig. Folge dem Weg nach Osten.",
        "j.needBlue": "Stell dich auf die BLAUE Seite des Dojos und drück START.",
        "j.lumiOff": "Lumi fliegt gerade. Warte auf die Bits!",
    },
}

# ---------------------------------------------------------------- the place

STATIONS = ["flip", "super", "wave", "twins", "tele"]
AREA_X = {"gate": 0, "flip": 14, "super": 34, "wave": 54, "twins": 74, "tele": 94, "bob": 122, "dojo": 160}
RIVER = (106, 111)
ROAD_END = 182

# station buttons: (action, sign lines)
BUTTONS = {
    "flip": [("X", ["X"]), ("RESET", ["RESET", "NEU"])],
    "super": [("H", ["H"]), ("LOOK", ["LOOK", "SCHAU"]), ("RESET", ["RESET", "NEU"])],
    "wave": [("H", ["H"]), ("Z", ["Z"]), ("RESET", ["RESET", "NEU"])],
    "twins": [("H", ["H on A", "H auf A"]), ("LINK", ["LINK", "VERBIND"]), ("LOOK", ["LOOK", "SCHAU"]),
              ("RESET", ["RESET", "NEU"])],
    "tele": [("SECRET", ["SECRET", "GEHEIM"]), ("TWINS", ["TWINS", "ZWILLINGE"]), ("SPELL", ["SPELL", "ZAUBER"]),
             ("LOOK", ["LOOK", "SCHAU"])],
    "bob": [("Z", ["Z"]), ("X", ["X"]), ("CHECK", ["CHECK", "PRUEF"])],
}
# which quiz answer (a1 is the right one) stands on buttons 1, 2, 3 of each station
QUIZ_ORDER = {"flip": [2, 1, 3], "super": [1, 3, 2], "wave": [3, 2, 1], "twins": [2, 3, 1], "tele": [1, 2, 3]}
QUIZ_AREA = {"flip": "flip", "super": "super", "wave": "wave", "twins": "twins", "tele": "bob"}

DUEL_BUTTONS = [("HA", ["H on A", "H auf A"]), ("XA", ["X on A", "X auf A"]), ("ZA", ["Z on A", "Z auf A"]),
                ("XB", ["X on B", "X auf B"]), ("LINK", ["LINK", "VERBIND"]), ("RESET", ["RESET", "NEU"]),
                ("DONE", ["DONE", "FERTIG"])]
SIDE_X = {"blue": 144, "red": 164}          # first button of each rig
SIDE_CENTER = {"blue": 150, "red": 170}
START_X = 160

# duel tasks: id, the Count's solution
TASKS = [("red", ["XA"]), ("half", ["HA"]), ("redNoX", ["HA", "ZA", "HA"]), ("same", ["HA", "LINK"]),
         ("diff", ["HA", "LINK", "XB"]), ("bothRed", ["XA", "XB"]), ("halfTwist", ["HA", "ZA"])]
SLIPS = ["XA", "ZA", "XB", "HA"]

# secret lanterns for the teleport: (cos, sin) of half the angle, times S; never plain 0, 1 or half-half
SECRETS = [(8660, 5000), (5000, 8660), (9239, 3827), (3827, 9239)]

BLOCK = {
    "floor": "minecraft:quartz_block", "road": "minecraft:smooth_stone", "pedestal": "minecraft:polished_andesite",
    "blue": "minecraft:light_blue_concrete", "red": "minecraft:red_concrete", "hidden": "minecraft:gray_concrete",
    "cap": "minecraft:sea_lantern", "twist": "minecraft:purple_concrete", "river": "minecraft:blue_ice",
    "bridge": "minecraft:oak_planks", "sideBlue": "minecraft:blue_wool", "sideRed": "minecraft:red_wool",
    "mat": "minecraft:white_wool", "gold": "minecraft:gold_block",
}
BUTTON_BLOCK = "minecraft:stone_button"
SOUND = {"click": "minecraft:ui.button.click", "orb": "minecraft:entity.experience_orb.pickup",
         "pop": "minecraft:entity.item.pickup", "levelup": "minecraft:entity.player.levelup",
         "bass": "minecraft:block.note_block.bass", "chime": "minecraft:block.amethyst_block.chime"}


class Pack:
    def __init__(self):
        self.fns = {}
        self.texts = load_texts()
        for lang in ("en", "de"):
            self.texts[lang].update(JAVA_TEXT[lang])
        self.buttons = []     # (id, x, z, handler function)
        self.lanterns = {}    # register -> [(qubit, x, z)]
        self.told = set()

    # ------------------------------------------------------------ plumbing

    def fn(self, name, lines):
        assert name not in self.fns, name
        self.fns[name] = [l for l in lines if l]
        return f"{NS}:{name}"

    def ref(self, name):
        return f"{NS}:{name}"

    # ------------------------------------------------------------ texts

    def _component(self, lang, key, args):
        s = self.texts[lang].get(key, self.texts["en"].get(key))
        assert s is not None, key
        lines = []
        for li, line in enumerate(s.split("\n")):
            if not line:
                continue
            parts = []
            pos = 0
            for m in re.finditer(r"\{(\d+)\}", line):
                if m.start() > pos:
                    parts.append({"text": line[pos:m.start()]})
                parts.append(self._arg(lang, args[int(m.group(1))]))
                pos = m.end()
            if pos < len(line):
                parts.append({"text": line[pos:]})
            lines.append(parts)
        return lines

    def _arg(self, lang, a):
        kind = a[0]
        if kind == "k":
            return {"text": self.texts[lang][a[1]]}
        if kind == "s":
            return {"score": {"name": a[1], "objective": a[2]}}
        if kind == "sel":
            return {"selector": a[1]}
        return {"text": str(a[1])}

    def tell(self, key, args=(), variant="", style=None):
        """Function name that tells @s the text `key` in @s's language."""
        name = f"t/{key.replace('.', '/')}" + (f"/{variant}" if variant else "") + \
            (f"_{style.get('color', 'x')}" if style else "")
        if name in self.told:
            return self.ref(name)
        self.told.add(name)
        lines = []
        for lang, cond in (("de", "if"), ("en", "unless")):
            for parts in self._component(lang, key, args):
                comp = [""] + parts if len(parts) > 1 else parts[0]
                if style and isinstance(comp, dict):
                    comp = dict(comp, **style)
                elif style:
                    comp = [dict({"text": ""}, **style)] + parts
                lines.append(f"execute {cond} score @s qd_lang matches 1 run tellraw @s {snbt(comp)}")
        self.fn(name, lines)
        return self.ref(name)

    def near(self, area, fn, r=18):
        """Runs fn as every player near an area (from the origin)."""
        return f"execute positioned ~{AREA_X[area]} ~ ~2 as @a[distance=..{r}] run function {fn}"

    def sound(self, area, s):
        return f"execute positioned ~{AREA_X[area]} ~ ~2 run playsound {SOUND[s]} master @a[distance=..18] ~ ~ ~"

    # ------------------------------------------------------------ the simulator

    def register(self, p, n):
        """Functions for a register of n qubits whose amplitudes are fake players #p.a0 ... in objective qd."""
        N = 1 << n
        a = [f"#{p}.a{i} qd" for i in range(N)]
        sp = lambda x, v: f"scoreboard players set {x} {v}"
        op = lambda x, o, y: f"scoreboard players operation {x} {o} {y}"
        self.fn(f"r/{p}/reset", [sp(a[0], S)] + [sp(x, 0) for x in a[1:]] + [sp(f"#{p}.T qd", S * S)])
        total = [sp("#T qd", 0)]
        for x in a:
            total += [op("#sq qd", "=", x), op("#sq qd", "*=", x), op("#T qd", "+=", "#sq qd")]
        total.append(op(f"#{p}.T qd", "=", "#T qd"))
        self.fn(f"r/{p}/total", total)
        self.fn(f"r/{p}/norm", [
            f"function {NS}:r/{p}/total",
            f"execute if score #T qd matches {T_HIGH + 1}.. run function {NS}:r/{p}/halve",
            f"execute if score #T qd matches 1..{T_LOW - 1} run function {NS}:r/{p}/double",
        ])
        self.fn(f"r/{p}/halve", [op(x, "/=", "#2 qd") for x in a] + [f"function {NS}:r/{p}/norm"])
        self.fn(f"r/{p}/double", [op(x, "*=", "#2 qd") for x in a] + [f"function {NS}:r/{p}/norm"])
        for q in range(n):
            b = 1 << q
            pairs = [(i, i | b) for i in range(N) if not i & b]
            self.fn(f"r/{p}/x{q}", [op(a[i], "><", a[j]) for i, j in pairs])
            self.fn(f"r/{p}/z{q}", [op(a[j], "*=", "#-1 qd") for _, j in pairs])
            h = []
            for i, j in pairs:
                h += [op("#t qd", "=", a[i]), op(a[i], "+=", a[j]), op("#t qd", "-=", a[j]), op(a[j], "=", "#t qd")]
            self.fn(f"r/{p}/h{q}", h + [f"function {NS}:r/{p}/norm"])
            # measure qubit q: #m qd gets 0 or 1, the register collapses
            m = [f"function {NS}:r/{p}/total", sp("#s qd", 0)]
            for i in range(N):
                if i & b:
                    m += [op("#sq qd", "=", a[i]), op("#sq qd", "*=", a[i]), op("#s qd", "+=", "#sq qd")]
            m += ["execute store result score #r qd run random value 0..1000000000",
                  op("#r qd", "%=", "#T qd"),
                  sp("#m qd", 0),
                  "execute if score #r qd < #s qd run scoreboard players set #m qd 1"]
            for i in range(N):
                keep = 1 if i & b else 0
                m.append(f"execute unless score #m qd matches {keep} run {sp(a[i], 0)}")
            m.append(f"function {NS}:r/{p}/norm")
            self.fn(f"r/{p}/m{q}", m)
            # chance of red of qubit q in per mille: #{p}.p{q}
        for c in range(n):
            for t in range(n):
                if c == t:
                    continue
                cb, tb = 1 << c, 1 << t
                self.fn(f"r/{p}/cx{c}{t}", [op(a[i], "><", a[i | tb]) for i in range(N) if i & cb and not i & tb])
        # chances: #p.b<i> per basis state and #p.p<q> per qubit, in per mille; #p.w<q> twist of qubit q
        pr = [f"function {NS}:r/{p}/total", op("#Tk qd", "=", "#T qd"), op("#Tk qd", "/=", "#1000 qd")]
        for i in range(N):
            pr += [op(f"#{p}.b{i} qd", "=", a[i]), op(f"#{p}.b{i} qd", "*=", a[i]), op(f"#{p}.b{i} qd", "/=", "#Tk qd")]
        for q in range(n):
            b = 1 << q
            pr.append(sp(f"#{p}.p{q} qd", 0))
            for i in range(N):
                if i & b:
                    pr.append(op(f"#{p}.p{q} qd", "+=", f"#{p}.b{i} qd"))
            if n <= 2:
                # twist: sign of sum a_i a_(i|b); shown when below -T/20 (a clear minus phase on a product state)
                pr.append(sp("#d qd", 0))
                for i in range(N):
                    if not i & b:
                        pr += [op("#t qd", "=", a[i]), op("#t qd", "*=", a[i | b]), op("#d qd", "+=", "#t qd")]
                pr += [op("#lim qd", "=", "#T qd"), op("#lim qd", "/=", "#-20 qd"), sp(f"#{p}.w{q} qd", 0),
                       f"execute if score #d qd < #lim qd run {sp(f'#{p}.w{q} qd', 1)}"]
        self.fn(f"r/{p}/probs", pr)

    def lantern(self, reg, q, x, z, label, hide=None):
        """A column of COLUMN blocks: red from the bottom by the chance of 1, blue above; a light or twist on top."""
        self.lanterns.setdefault(reg, []).append((q, x, z, label, hide))

    def draw_fns(self):
        for reg, items in self.lanterns.items():
            lines = [f"function {NS}:r/{reg}/probs"]
            for q, x, z, label, hide in items:
                lines += [f"scoreboard players operation #c qd = #{reg}.p{q} qd",
                          "scoreboard players operation #c qd *= #4 qd",
                          "scoreboard players add #c qd 500",
                          "scoreboard players operation #c qd /= #1000 qd"]
                guard = f"if score {hide} matches 0 " if hide else ""
                for k in range(COLUMN):
                    lines.append(f"execute {guard}if score #c qd matches {k + 1}.. run setblock ~{x} ~{k} ~{z} {BLOCK['red']}")
                    lines.append(f"execute {guard}if score #c qd matches ..{k} run setblock ~{x} ~{k} ~{z} {BLOCK['blue']}")
                    if hide:
                        lines.append(f"execute unless score {hide} matches 0 run setblock ~{x} ~{k} ~{z} {BLOCK['hidden']}")
                tw = f"#{reg}.w{q} qd"
                if reg != "tele":
                    lines.append(f"execute {guard}if score {tw} matches 1 run setblock ~{x} ~{COLUMN} ~{z} {BLOCK['twist']}")
                    lines.append(f"execute {guard}unless score {tw} matches 1 run setblock ~{x} ~{COLUMN} ~{z} {BLOCK['cap']}")
                else:
                    lines.append(f"setblock ~{x} ~{COLUMN} ~{z} {BLOCK['cap']}")
            self.fn(f"r/{reg}/draw", lines)

    # ------------------------------------------------------------ buttons

    def button(self, bid, x, sign, handler_lines, z=2):
        self.buttons.append((bid, x, z, sign))
        self.fn(f"b/{bid}", handler_lines)


def snbt(v):
    """Text components as SNBT (Java 1.21.5 and newer): JSON objects are valid SNBT when strings need no escapes."""
    s = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    assert "\\" not in s, s
    return s


def label(x, y, z, lines, scale=1.4, color="white"):
    """Floating text that always faces the player (a text_display entity): far easier to read than a sign.
    One entity per line, stacked from the top down; x, y, z is the block whose centre holds the lowest line."""
    out = []
    step = 0.28 * scale
    for i, line in enumerate(reversed(lines)):
        comp = snbt({"text": line, "color": color, "bold": True})
        out.append(
            f"summon minecraft:text_display ~{x + 0.5} ~{y + 0.2 + i * step:.2f} ~{z + 0.5} "
            f"{{text:{comp},billboard:\"center\",background:1426063360,line_width:400,"
            f"transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],"
            f"translation:[0f,0f,0f],scale:[{scale}f,{scale}f,{scale}f]}},Tags:[\"qd\",\"qd_label\"]}}")
    return out


# ---------------------------------------------------------------- the game


def build_pack():
    pk = Pack()
    T = pk.tell
    regs = {"flip": 1, "super": 1, "wave": 1, "twins": 2, "tele": 3, "blue": 2, "red": 2}
    for r, n in regs.items():
        pk.register(r, n)

    # lanterns
    for st in ("flip", "super", "wave"):
        pk.lantern(st, 0, AREA_X[st] - 3, 6, "")
    pk.lantern("twins", 0, AREA_X["twins"] - 5, 6, "A")
    pk.lantern("twins", 1, AREA_X["twins"] - 1, 6, "B")
    pk.lantern("tele", 0, AREA_X["tele"] - 5, 6, "M", hide="#tele.hide qd")
    pk.lantern("tele", 1, AREA_X["tele"] - 1, 6, "A")
    pk.lantern("tele", 2, AREA_X["bob"] - 2, 6, "B")
    for side in ("blue", "red"):
        pk.lantern(side, 0, SIDE_CENTER[side] - 2, 6, "A")
        pk.lantern(side, 1, SIDE_CENTER[side] + 2, 6, "B")
    pk.draw_fns()

    def draw(r):
        return f"function {NS}:r/{r}/draw"

    def call(r, op):
        return f"function {NS}:r/{r}/{op}"

    def goal(st, key, args=()):
        area = QUIZ_AREA[st]
        q = st
        order = QUIZ_ORDER[st]
        quiz_lines = [T(f"{q}.q", style={"color": "gold"})]
        for i, k in enumerate(order):
            # "1) answer"
            pk.texts["en"][f"j.{q}.o{i}"] = f"{i + 1}) " + pk.texts["en"][f"{q}.a{k}"]
            pk.texts["de"][f"j.{q}.o{i}"] = f"{i + 1}) " + pk.texts["de"][f"{q}.a{k}"]
        ask = pk.fn(f"s/{st}/ask", [
            f"function {T('quiz.title', style={'color': 'gold', 'bold': True})}",
            f"function {quiz_lines[0]}",
            *[f"function {T(f'j.{q}.o{i}', style={'color': 'yellow'})}" for i in range(3)],
            f"function {T('j.answer', style={'color': 'gray'})}",
        ])
        return [f"scoreboard players set #{st}.done qd 1",
                pk.near(area, T(key, args, style={"color": "green"})),
                pk.sound(area, "levelup"),
                pk.near(area, ask)]

    # ---------------- station 1: X
    pk.fn("s/flip/after", [draw("flip"),
                           "execute if score #flip.p0 qd matches 999.. run function qdojo:s/flip/goal",
                           "execute unless score #flip.p0 qd matches 999.. run " + pk.sound("flip", "click")])
    pk.fn("s/flip/goal", goal("flip", "flip.goal"))
    pk.fn("s/flip/X", [call("flip", "x0"), "function qdojo:s/flip/after"])
    pk.fn("s/flip/RESET", [call("flip", "reset"), draw("flip")])

    # ---------------- station 2: H and LOOK
    look_one = {o: T("look.one", [("k", "sign.red" if o else "sign.blue")], variant=str(o), style={"color": "aqua"})
                for o in (0, 1)}
    pk.fn("s/super/H", [call("super", "h0"), draw("super"), pk.sound("super", "orb")])
    pk.fn("s/super/LOOK", [
        call("super", "probs"),
        "execute unless score #super.p0 qd matches 490..510 run function " + T("super.notHalf"),
        "execute if score #super.p0 qd matches 490..510 run function qdojo:s/super/look_"])
    pk.fn("s/super/look_", [
        call("super", "m0"),
        "execute if score #m qd matches 0 run scoreboard players add #super.c0 qd 1",
        "execute if score #m qd matches 1 run scoreboard players add #super.c1 qd 1",
        draw("super"),
        "execute if score #m qd matches 0 run " + pk.near("super", look_one[0]),
        "execute if score #m qd matches 1 run " + pk.near("super", look_one[1]),
        pk.sound("super", "pop"),
        "scoreboard players operation #n qd = #super.c0 qd",
        "scoreboard players operation #n qd += #super.c1 qd",
        "execute if score #n qd matches 6 run function qdojo:s/super/goal"])
    pk.fn("s/super/goal", goal("super", "super.goal", [("s", "#super.c0", "qd"), ("s", "#super.c1", "qd")]))
    pk.fn("s/super/RESET", [call("super", "reset"), "scoreboard players set #super.c0 qd 0",
                            "scoreboard players set #super.c1 qd 0", draw("super")])

    # ---------------- station 3: H and Z, red for sure
    pk.fn("s/wave/after", [draw("wave"),
                           "execute if score #wave.p0 qd matches 999.. run function qdojo:s/wave/goal",
                           "execute unless score #wave.p0 qd matches 999.. run " + pk.sound("wave", "orb")])
    pk.fn("s/wave/goal", goal("wave", "wave.goal"))
    pk.fn("s/wave/H", [call("wave", "h0"), "function qdojo:s/wave/after"])
    pk.fn("s/wave/Z", [call("wave", "z0"), "function qdojo:s/wave/after"])
    pk.fn("s/wave/RESET", [call("wave", "reset"), draw("wave")])

    # ---------------- station 4: twins
    look_two = {}
    for m0 in (0, 1):
        for m1 in (0, 1):
            look_two[(m0, m1)] = T("look.two", [("k", "sign.red" if m0 else "sign.blue"),
                                               ("k", "sign.red" if m1 else "sign.blue")],
                                   variant=f"{m0}{m1}", style={"color": "aqua"})
    pk.fn("s/twins/H", [call("twins", "h0"), draw("twins"), pk.sound("twins", "orb")])
    pk.fn("s/twins/LINK", [call("twins", "cx01"), draw("twins"), pk.sound("twins", "orb")])
    pk.fn("s/twins/RESET", [call("twins", "reset"), draw("twins")])
    pk.fn("s/twins/LOOK", [
        call("twins", "probs"),
        "scoreboard players operation #n qd = #twins.b0 qd",
        "scoreboard players operation #n qd += #twins.b3 qd",
        "scoreboard players set #ok qd 0",
        "execute if score #n qd matches 999.. if score #twins.b0 qd matches 490..510 run scoreboard players set #ok qd 1",
        "execute if score #ok qd matches 0 run function " + T("twins.notTwins"),
        "execute if score #ok qd matches 1 run function qdojo:s/twins/look_"])
    pk.fn("s/twins/look_", [
        call("twins", "m0"), "scoreboard players operation #m0 qd = #m qd",
        call("twins", "m1"), "scoreboard players operation #m1 qd = #m qd",
        draw("twins"),
        *[f"execute if score #m0 qd matches {a} if score #m1 qd matches {b} run " + pk.near("twins", look_two[(a, b)])
          for a in (0, 1) for b in (0, 1)],
        pk.sound("twins", "pop"),
        # after a look the twins are plain bits; the next press starts from fresh lanterns
        call("twins", "reset"),
        "scoreboard players add #twins.looks qd 1",
        "execute if score #twins.looks qd matches 4 run function qdojo:s/twins/goal"])
    pk.fn("s/twins/goal", goal("twins", "twins.goal"))

    # ---------------- station 5: teleport (#tele.ph: 0 idle, 1 secret, 2 twins, 3 spell, 4 flying, 5 bits)
    secret = ["scoreboard players set #tele.hide qd 1", call("tele", "reset"),
              "execute store result score #r qd run random value 0..3",
              "execute store result score #f qd run random value 0..1"]
    for k, (c, s) in enumerate(SECRETS):
        secret += [f"execute if score #r qd matches {k} run scoreboard players set #tele.s0 qd {c}",
                   f"execute if score #r qd matches {k} run scoreboard players set #tele.s1 qd {s}"]
    secret += ["execute if score #f qd matches 1 run scoreboard players operation #tele.s1 qd *= #-1 qd",
               # qubit 0 (M) holds the secret: |0> amplitude at index 0, |1> at index 1
               "scoreboard players operation #tele.a0 qd = #tele.s0 qd",
               "scoreboard players operation #tele.a1 qd = #tele.s1 qd",
               call("tele", "norm"),
               "scoreboard players set #tele.ph qd 1", draw("tele"),
               pk.near("tele", T("tele.newSecret", style={"color": "aqua"})), pk.sound("tele", "orb")]
    pk.fn("s/tele/SECRET", secret)
    pk.fn("s/tele/TWINS", [
        "execute if score #tele.ph qd matches 0 run function " + T("tele.needSecret"),
        "execute if score #tele.ph qd matches 2.. run function " + T("tele.twinsDone"),
        "execute if score #tele.ph qd matches 1 run function qdojo:s/tele/twins_"])
    pk.fn("s/tele/twins_", [call("tele", "h1"), call("tele", "cx12"), "scoreboard players set #tele.ph qd 2",
                           draw("tele"), pk.near("tele", T("tele.twinsDone", style={"color": "aqua"})),
                           pk.sound("tele", "orb")])
    pk.fn("s/tele/SPELL", [
        "execute if score #tele.ph qd matches 0 run function " + T("tele.needSecret"),
        "execute if score #tele.ph qd matches 1 run function " + T("tele.needTwins"),
        "execute if score #tele.ph qd matches 3.. run function " + T("tele.spellDone"),
        "execute if score #tele.ph qd matches 2 run function qdojo:s/tele/spell_"])
    pk.fn("s/tele/spell_", [call("tele", "cx01"), call("tele", "h0"), "scoreboard players set #tele.ph qd 3",
                           draw("tele"), pk.near("tele", T("tele.spellDone", style={"color": "aqua"})),
                           pk.sound("tele", "orb")])
    pk.fn("s/tele/LOOK", [
        "execute if score #tele.ph qd matches 0 run function " + T("tele.needSecret"),
        "execute if score #tele.ph qd matches 1 run function " + T("tele.needTwins"),
        "execute if score #tele.ph qd matches 2 run function " + T("tele.needSpell"),
        "execute if score #tele.ph qd matches 4 run function " + T("j.lumiOff"),
        "execute if score #tele.ph qd matches 3 run function qdojo:s/tele/look_"])
    bits = [("s", "#tele.m0", "qd"), ("s", "#tele.m1", "qd")]
    pk.fn("s/tele/look_", [
        call("tele", "m0"), "scoreboard players operation #tele.m0 qd = #m qd",
        call("tele", "m1"), "scoreboard players operation #tele.m1 qd = #m qd",
        "scoreboard players set #tele.hide qd 0",
        "scoreboard players set #tele.ph qd 4", "scoreboard players set #fly qd 0",
        draw("tele"),
        pk.near("tele", T("tele.flying", bits, style={"color": "aqua"}), r=40),
        pk.sound("tele", "pop")])
    # Lumi flies from Alice's tower to Bob's over 40 ticks
    fly = ["scoreboard players add #fly qd 1"]
    ax, bx = AREA_X["tele"] - 3, AREA_X["bob"] - 2
    for t in range(0, 41, 4):
        x = ax + (bx - ax) * t / 40
        y = 3 + 4 * (1 - ((t - 20) / 20) ** 2)
        fly.append(f"execute if score #fly qd matches {t} run tp @e[type=minecraft:allay,tag=qd_lumi] "
                   f"~{x:.1f} ~{y:.1f} ~4")
    fly += ["execute if score #fly qd matches 2.. run particle minecraft:end_rod ~%d ~3 ~4 3 1 0.5 0 3" % ((ax + bx) // 2),
            "execute if score #fly qd matches 41.. run function qdojo:s/tele/arrived"]
    pk.fn("s/tele/fly", fly)
    pk.fn("s/tele/arrived", ["scoreboard players set #tele.ph qd 5",
                             pk.near("bob", T("tele.arrived", bits, style={"color": "aqua"}), r=40),
                             pk.sound("bob", "chime")])

    def bob(action, body):
        pk.fn(f"s/bob/{action}", [
            "execute unless score #tele.ph qd matches 5 run function " + T("tele.waitBits"),
            f"execute if score #tele.ph qd matches 5 run function qdojo:s/bob/{action.lower()}_"])
        pk.fn(f"s/bob/{action.lower()}_", body)

    bob("Z", [call("tele", "z2"), draw("tele"), pk.sound("bob", "orb")])
    bob("X", [call("tele", "x2"), draw("tele"), pk.sound("bob", "orb")])
    # CHECK: Bob's lantern (qubit 2) equals the secret up to a global phase when b0*s1 - b1*s0 is about 0
    chk = ["scoreboard players set #b0 qd 0", "scoreboard players set #b1 qd 0"]
    for i in range(4):
        chk += [f"execute if score #tele.a{i} qd matches ..-1 run scoreboard players operation #b0 qd = #tele.a{i} qd",
                f"execute if score #tele.a{i} qd matches 1.. run scoreboard players operation #b0 qd = #tele.a{i} qd",
                f"execute if score #tele.a{i} qd matches ..-1 run scoreboard players operation #b1 qd = #tele.a{i + 4} qd",
                f"execute if score #tele.a{i} qd matches 1.. run scoreboard players operation #b1 qd = #tele.a{i + 4} qd",
                f"execute if score #tele.a{i + 4} qd matches ..-1 run scoreboard players operation #b0 qd = #tele.a{i} qd",
                f"execute if score #tele.a{i + 4} qd matches 1.. run scoreboard players operation #b0 qd = #tele.a{i} qd",
                f"execute if score #tele.a{i + 4} qd matches ..-1 run scoreboard players operation #b1 qd = #tele.a{i + 4} qd",
                f"execute if score #tele.a{i + 4} qd matches 1.. run scoreboard players operation #b1 qd = #tele.a{i + 4} qd"]
    chk += ["scoreboard players operation #x qd = #b0 qd", "scoreboard players operation #x qd *= #tele.s1 qd",
            "scoreboard players operation #t qd = #b1 qd", "scoreboard players operation #t qd *= #tele.s0 qd",
            "scoreboard players operation #x qd -= #t qd",
            "execute if score #x qd matches -5000000..5000000 run function qdojo:s/tele/goal",
            "execute unless score #x qd matches -5000000..5000000 run function qdojo:s/bob/wrong"]
    bob("CHECK", chk)
    pk.fn("s/bob/wrong", [pk.near("bob", T("tele.wrong", style={"color": "red"})), pk.sound("bob", "bass")])
    pk.fn("s/tele/goal", goal("tele", "tele.goal"))

    # ---------------- quizzes and help
    for st in STATIONS:
        area = QUIZ_AREA[st]
        for i, k in enumerate(QUIZ_ORDER[st]):
            right = k == 1
            pk.fn(f"q/{st}/{i}", [
                f"execute unless score #{st}.done qd matches 1 run function " + T("j.quizFirst"),
                f"execute if score #{st}.done qd matches 1 run function qdojo:q/{st}/{i}_"])
            if right:
                pk.fn(f"q/{st}/{i}_", [f"scoreboard players set @s qd_{st} 1",
                                       "function " + T("quiz.right", style={"color": "green"}),
                                       f"execute at @s run playsound {SOUND['levelup']} master @s ~ ~ ~",
                                       "function qdojo:pass_count",
                                       "execute if score @s qd_pass matches 5 run function " + T("j.passedAll", style={"color": "gold"})])
            else:
                pk.fn(f"q/{st}/{i}_", ["function " + T("quiz.wrong", style={"color": "red"}),
                                       f"execute at @s run playsound {SOUND['bass']} master @s ~ ~ ~"])
    pk.fn("pass_count", ["scoreboard players set @s qd_pass 0"] +
          [f"execute if score @s qd_{st} matches 1 run scoreboard players add @s qd_pass 1" for st in STATIONS])

    # entry messages: title and body of each area, once per player; the ? button repeats them
    intro = {"gate": "gate", "flip": "flip", "super": "super", "wave": "wave", "twins": "twins", "tele": "tele"}
    for area, key in intro.items():
        pk.fn(f"intro/{area}", ["function " + T(f"{key}.title", style={"color": "gold", "bold": True}),
                                "function " + T(f"{key}.body"),
                                *(["function " + T("gate.walk", style={"color": "gray"})] if area == "gate" else [])])
    pk.fn("intro/dojo", ["function qdojo:pass_count",
                         "function " + T("dojo.title", style={"color": "gold", "bold": True}),
                         "function " + T("dojo.body", [("s", "@s", "qd_pass")]),
                         "execute unless score @s qd_pass matches 5 run function " + T("dojo.needStations", style={"color": "gray"})])

    # ---------------- the duel
    for side in ("blue", "red"):
        for action, _ in DUEL_BUTTONS:
            body = {
                "HA": [call(side, "h0")], "XA": [call(side, "x0"), f"scoreboard players set #{side}.usedXA qd 1"],
                "ZA": [call(side, "z0")], "XB": [call(side, "x1")], "LINK": [call(side, "cx01")],
                "RESET": [call(side, "reset"), f"scoreboard players set #{side}.usedXA qd 0"],
            }.get(action)
            if action == "DONE":
                body = [f"function qdojo:d/check/{side}",
                        f"execute if score #ok qd matches 1 run function qdojo:d/win/{side}",
                        f"execute if score #ok qd matches 0 run scoreboard players set #{side}.lock qd {LOCK_TICKS}",
                        f"execute if score #ok qd matches 0 run function qdojo:d/notyet/{side}"]
            else:
                body = body + [draw(side), f"execute positioned ~{SIDE_CENTER[side]} ~ ~2 run playsound "
                                           f"{SOUND['click']} master @a[distance=..12] ~ ~ ~"]
            pk.fn(f"d/{side}/{action}_", body)
            pk.fn(f"d/{side}/{action}", [
                "execute unless score #duel.on qd matches 1 run function " + T("duel.notRunning"),
                f"execute if score #duel.on qd matches 1 if score #{side}.lock qd matches 1.. run function qdojo:d/notyet/{side}",
                f"execute if score #duel.on qd matches 1 unless score #{side}.lock qd matches 1.. run function qdojo:d/{side}/{action}_"])
        pk.fn(f"d/notyet/{side}", [f"execute as @a[tag=qd_{side}] run function " + T("duel.notYet", style={"color": "red"}),
                                   f"execute positioned ~{SIDE_CENTER[side]} ~ ~2 run playsound {SOUND['bass']} master @a[distance=..12] ~ ~ ~"])
        # task check: #ok qd = 1 when the side's lanterns meet the task
        chk = [call(side, "probs"), "scoreboard players set #ok qd 0"]
        b = lambda i: f"#{side}.b{i} qd"
        for k, (tid, _) in enumerate(TASKS):
            cond = {
                "red": [f"if score {b(1)} matches 999.."],
                "half": [f"if score {b(0)} matches 490..510 if score {b(1)} matches 490..510"],
                "redNoX": [f"if score #{side}.usedXA qd matches 0 if score {b(1)} matches 999.."],
                "same": None, "diff": None,
                "bothRed": [f"if score {b(3)} matches 999.."],
                "halfTwist": [f"if score #{side}.p1 qd matches ..1 if score #{side}.p0 qd matches 490..510 "
                              f"if score #{side}.w0 qd matches 1"],
            }[tid]
            if tid in ("same", "diff"):
                i, j = (0, 3) if tid == "same" else (1, 2)
                chk += [f"execute if score #duel.task qd matches {k} run scoreboard players operation #n qd = {b(i)}",
                        f"execute if score #duel.task qd matches {k} run scoreboard players operation #n qd += {b(j)}"]
                cond = [f"if score #n qd matches 999.. if score {b(i)} matches 490..510"]
            chk.append(f"execute if score #duel.task qd matches {k} {cond[0]} run scoreboard players set #ok qd 1")
        pk.fn(f"d/check/{side}", chk)
        # the winner by name: a player, or Count Decoherence in a solo duel
        who = {"blue": [("", ("sel", "@a[tag=qd_blue]"))],
               "red": [("execute if score #duel.solo qd matches 1 run ", ("k", "duel.count")),
                       ("execute if score #duel.solo qd matches 0 run ", ("sel", "@a[tag=qd_red]"))]}[side]
        score = [("s", "#duel.blue", "qd"), ("s", "#duel.red", "qd")]
        win = [f"scoreboard players add #duel.{side} qd 1"]
        for prefix, name in who:
            variant = f"{side}_{name[0]}"
            win.append(prefix + pk.near("dojo", T("duel.roundWon", [name] + score, variant=variant,
                                                  style={"color": "yellow"}), r=24))
        win += [
            f"execute positioned ~{START_X} ~ ~2 run playsound {SOUND['levelup']} master @a[distance=..24] ~ ~ ~",
            f"execute if score #duel.{side} qd matches 3.. run function qdojo:d/over/{side}",
            f"execute unless score #duel.{side} qd matches 3.. run function qdojo:d/round"]
        pk.fn(f"d/win/{side}", win)
        over = ["scoreboard players set #duel.on qd 0"]
        if side == "red":
            over += ["execute if score #duel.solo qd matches 1 run " + pk.near("dojo", T("duel.lost", style={"color": "red"}), r=24),
                     "execute if score #duel.solo qd matches 0 run " + pk.near("dojo", T(
                         "duel.won", [("sel", "@a[tag=qd_red]")], variant="red", style={"color": "gold", "bold": True}), r=24),
                     "execute if score #duel.solo qd matches 0 as @a[tag=qd_red] run function qdojo:d/belt"]
        else:
            over += [pk.near("dojo", T("duel.won", [("sel", "@a[tag=qd_blue]")], variant="blue",
                                       style={"color": "gold", "bold": True}), r=24),
                     "execute as @a[tag=qd_blue] run function qdojo:d/belt"]
        pk.fn(f"d/over/{side}", over)

    belt_items = []
    for lang, cond in (("de", "if"), ("en", "unless")):
        name = snbt({"text": pk.texts[lang]["belt.item"], "color": "yellow", "italic": False})
        lore = snbt({"text": pk.texts[lang]["belt.lore"], "color": "gray"})
        belt_items.append(f"execute {cond} score @s qd_lang matches 1 run give @s minecraft:yellow_wool"
                          f"[minecraft:custom_name={name},minecraft:lore=[{lore}]] 1")
    pk.fn("d/belt", [
        "function qdojo:pass_count",
        "execute if score @s qd_pass matches 5 run function qdojo:d/belt_",
        "execute unless score @s qd_pass matches 5 run function " + T("dojo.needStations", style={"color": "gray"})])
    pk.fn("d/belt_", [
        "scoreboard players set @s qd_belt 1",
        *belt_items,
        "execute if score @s qd_lang matches 1 run title @s title " + snbt({"text": pk.texts["de"]["belt.won"], "color": "yellow"}),
        "execute unless score @s qd_lang matches 1 run title @s title " + snbt({"text": pk.texts["en"]["belt.won"], "color": "yellow"}),
        "function " + T("belt.body", style={"color": "yellow"}),
        "execute at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~"])

    # START: the nearest player on the blue side fights; a player on the red side makes it a duel of friends
    pk.fn("d/START", [
        "execute if score #duel.on qd matches 1 run function " + T("duel.busy"),
        "execute unless score #duel.on qd matches 1 run function qdojo:d/begin"])
    pk.fn("d/begin", [
        "tag @a remove qd_blue", "tag @a remove qd_red",
        f"execute positioned ~{SIDE_CENTER['blue']} ~ ~2 run tag @p[distance=..9] add qd_blue",
        "execute unless entity @a[tag=qd_blue] run tag @s add qd_blue",
        f"execute positioned ~{SIDE_CENTER['red']} ~ ~2 run tag @p[distance=..9,tag=!qd_blue] add qd_red",
        "scoreboard players set #duel.solo qd 1",
        "execute if entity @a[tag=qd_red] run scoreboard players set #duel.solo qd 0",
        "scoreboard players set #duel.on qd 1", "scoreboard players set #duel.round qd 0",
        "scoreboard players set #duel.blue qd 0", "scoreboard players set #duel.red qd 0",
        "execute store result score #duel.first qd run random value 0..6",
        "execute store result score #duel.stride qd run random value 1..6",
        "execute if score #duel.solo qd matches 1 run " + pk.near("dojo", T(
            "duel.started", [("sel", "@a[tag=qd_blue]"), ("k", "duel.count")], variant="solo", style={"color": "gold"}), r=24),
        "execute if score #duel.solo qd matches 0 run " + pk.near("dojo", T(
            "duel.started", [("sel", "@a[tag=qd_blue]"), ("sel", "@a[tag=qd_red]")], variant="friends",
            style={"color": "gold"}), r=24),
        "execute as @a[tag=qd_blue] run function qdojo:pass_count",
        "execute as @a[tag=qd_blue] unless score @s qd_pass matches 5 run function " + T("dojo.needStations", style={"color": "gray"}),
        "function qdojo:d/round"])
    round_fn = [
        "scoreboard players add #duel.round qd 1",
        # task = (first + stride * (round - 1)) mod 7: every task once in 7 rounds, in a random order
        "scoreboard players operation #duel.task qd = #duel.round qd",
        "scoreboard players remove #duel.task qd 1",
        "scoreboard players operation #duel.task qd *= #duel.stride qd",
        "scoreboard players operation #duel.task qd += #duel.first qd",
        "scoreboard players operation #duel.task qd %= #7 qd",
    ]
    for side in ("blue", "red"):
        round_fn += [call(side, "reset"), f"scoreboard players set #{side}.usedXA qd 0",
                     f"scoreboard players set #{side}.lock qd 0", draw(side)]
    for k, (tid, _) in enumerate(TASKS):
        msg = T("duel.round", [("s", "#duel.round", "qd"), ("k", f"task.{tid}")], variant=tid,
                style={"color": "yellow"})
        round_fn.append(f"execute if score #duel.task qd matches {k} run " + pk.near("dojo", msg, r=24))
    round_fn += [f"execute positioned ~{START_X} ~ ~2 run playsound {SOUND['orb']} master @a[distance=..24] ~ ~ ~",
                 "execute if score #duel.solo qd matches 1 run function qdojo:d/count/plan"]
    pk.fn("d/round", round_fn)

    # Count Decoherence: thinks 4 to 7 s, then casts one spell every 2 to 3.5 s; one time in four he slips in a
    # wrong spell, presses DONE (and is locked), RESETs and starts over. Program counter: 0 slip, 1 DONE, 2 RESET,
    # 3.. the solution, then DONE.
    pk.fn("d/count/plan", [
        "scoreboard players set #cnt.fresh qd 1",
        "execute store result score #cnt.wait qd run random value 80..140",
        "scoreboard players set #cnt.pc qd 3",
        "execute store result score #r qd run random value 0..3",
        "execute if score #r qd matches 0 run scoreboard players set #cnt.pc qd 0",
        "execute store result score #cnt.slip qd run random value 0..3"])
    moves = {m: T("duel.countMove", [("k", f"move.{m}")], variant=m, style={"color": "red"}) for m in SLIPS + ["LINK"]}

    def count_move(m):
        return [f"function qdojo:d/red/{m}", pk.near("dojo", moves[m], r=24)] if m in moves else \
            [f"function qdojo:d/red/{m}"]

    for m in SLIPS + ["LINK", "DONE", "RESET"]:
        pk.fn(f"d/count/do/{m}", count_move(m))
    # #cnt.fresh: a move that ended the round made a new plan, which the step must not overwrite
    step = ["scoreboard players set #cnt.fresh qd 0"]
    # one move per step: once a move ends the round (#cnt.fresh = 1), the following lines do nothing
    go = "execute if score #cnt.fresh qd matches 0 "
    for k, m in enumerate(SLIPS):
        step.append(go + f"if score #cnt.pc qd matches 0 if score #cnt.slip qd matches {k} run function qdojo:d/count/do/{m}")
    step += [go + "if score #cnt.pc qd matches 1 run function qdojo:d/count/do/DONE",
             go + "if score #cnt.pc qd matches 2 run function qdojo:d/count/do/RESET"]
    for k, (tid, sol) in enumerate(TASKS):
        for i, m in enumerate(sol + ["DONE"]):
            step.append(go + f"if score #duel.task qd matches {k} if score #cnt.pc qd matches {3 + i} "
                        f"run function qdojo:d/count/do/{m}")
        # past the end of his plan (his DONE failed): start over with RESET
        step.append(go + f"if score #duel.task qd matches {k} if score #cnt.pc qd matches {4 + len(sol)}.. "
                    f"run scoreboard players set #cnt.pc qd 1")
    step.append("execute if score #cnt.fresh qd matches 0 run function qdojo:d/count/next")
    pk.fn("d/count/step", step)
    pk.fn("d/count/next", ["scoreboard players add #cnt.pc qd 1",
                           "execute store result score #cnt.wait qd run random value 40..70",
                           # after his wrong DONE he waits out the lock
                           "execute if score #cnt.pc qd matches 2 run scoreboard players add #cnt.wait qd 24"])
    pk.fn("d/count/tick", ["scoreboard players remove #cnt.wait qd 1",
                           "execute if score #cnt.wait qd matches ..0 run function qdojo:d/count/step"])

    # ---------------- language
    pk.fn("lang/en", ["scoreboard players set @s qd_lang 0", "scoreboard players set @s qd_seen_gate 1", "function " + T("j.lang"), "function qdojo:intro/gate",
                      "execute as @e[type=minecraft:villager,tag=qd_count] run data merge entity @s {CustomName:"
                      + snbt(pk.texts["en"]["count.name"]) + "}"])
    pk.fn("lang/de", ["scoreboard players set @s qd_lang 1", "scoreboard players set @s qd_seen_gate 1", "function " + T("j.lang"), "function qdojo:intro/gate",
                      "execute as @e[type=minecraft:villager,tag=qd_count] run data merge entity @s {CustomName:"
                      + snbt(pk.texts["de"]["count.name"]) + "}"])

    # ---------------- buttons (x relative to the origin, z=2)
    pk.button("gate_en", -1, ["ENGLISH"], ["function qdojo:lang/en"])
    pk.button("gate_de", 1, ["DEUTSCH"], ["function qdojo:lang/de"])
    for st in ("flip", "super", "wave", "twins", "tele", "bob"):
        cx = AREA_X[st]
        for i, (action, sign) in enumerate(BUTTONS[st]):
            pk.button(f"{st}_{action}", cx - 7 + 2 * i, sign, [f"function qdojo:s/{st}/{action}"])
        if st != "bob":
            pk.button(f"{st}_help", cx - 7 + 2 * len(BUTTONS[st]), ["?"], [f"function qdojo:intro/{st}"])
        quiz_st = {v: k for k, v in QUIZ_AREA.items()}.get(st)
        if quiz_st:
            for i in range(3):
                pk.button(f"{st}_q{i}", cx + 4 + 2 * i, [str(i + 1)], [f"function qdojo:q/{quiz_st}/{i}"])
    for side in ("blue", "red"):
        for i, (action, sign) in enumerate(DUEL_BUTTONS):
            if side == "blue":
                lines = [f"function qdojo:d/blue/{action}"]
            else:
                # in a solo duel the red rig is the Count's: a player's press there only gets a hint
                lines = ["execute if score #duel.on qd matches 1 if score #duel.solo qd matches 1 run function "
                         + T("count.side"),
                         f"execute if score #duel.on qd matches 1 unless score #duel.solo qd matches 1 run function "
                         f"qdojo:d/red/{action}",
                         f"execute unless score #duel.on qd matches 1 run function qdojo:d/red/{action}"]
            pk.button(f"{side}_{action}", SIDE_X[side] + 2 * i, sign, lines)
    pk.button("dojo_start", START_X, ["START"], ["function qdojo:d/START"])
    pk.button("dojo_help", START_X, ["?"], ["function qdojo:intro/dojo"], z=-2)

    # ---------------- polling the buttons: a press is a button that is powered now and was not one tick ago
    poll = []
    for bid, x, z, _ in pk.buttons:
        poll += [f"execute store success score #now qd if block ~{x} ~1 ~{z} {BUTTON_BLOCK}[powered=true]",
                 f"execute if score #now qd matches 1 unless score #btn.{bid} qd matches 1 positioned ~{x} ~1 ~{z} "
                 f"as @p[distance=..6] at @e[type=minecraft:marker,tag=qd_o,limit=1] run function qdojo:b/{bid}",
                 f"scoreboard players operation #btn.{bid} qd = #now qd"]
    pk.fn("poll", poll)

    # ---------------- entering an area
    enter = []
    for area in ("gate", "flip", "super", "wave", "twins", "tele", "dojo"):
        pk.fn(f"enter/{area}", [f"scoreboard players set @s qd_seen_{area} 1", f"function qdojo:intro/{area}"])
        cx = AREA_X[area]
        enter.append(f"execute positioned ~{cx} ~ ~2 as @a[distance=..8] unless score @s qd_seen_{area} matches 1 "
                     f"run function qdojo:enter/{area}")
    # the gate speaks only after a language is chosen; the welcome line asks for one
    enter[0] = enter[0].replace("unless score", "if score @s qd_lang matches 0.. unless score")
    pk.fn("enter", enter)

    # ---------------- building the world
    build = build_lines(pk)
    pk.fn("build", build)

    # ---------------- load and tick
    objectives = ["qd", "qd_lang", "qd_pass", "qd_belt"] + [f"qd_{st}" for st in STATIONS] + \
                 [f"qd_seen_{a}" for a in ("gate", "flip", "super", "wave", "twins", "tele", "dojo")]
    pk.fn("load", [f"scoreboard objectives add {o} dummy" for o in objectives] + [
        "scoreboard players set #-1 qd -1", "scoreboard players set #2 qd 2", "scoreboard players set #4 qd 4",
        "scoreboard players set #7 qd 7", "scoreboard players set #1000 qd 1000",
        "scoreboard players set #-20 qd -20",
        "scoreboard players add #state qd 0"])
    pk.fn("tick", [
        "execute as @a unless score @s qd_lang matches -1.. run function qdojo:hello",
        # wait 2 s after the first player appears (the spawn position settles), then stand the dojo on the
        # ground under them: the top of the terrain, whatever height the player is at
        "execute if score #state qd matches 0 if entity @a run scoreboard players add #join qd 1",
        "execute if score #state qd matches 0 if score #join qd matches 40.. as @a[limit=1] at @s align xyz "
        "positioned over world_surface run function qdojo:setup",
        "execute if score #state qd matches 1 as @e[type=minecraft:marker,tag=qd_o,limit=1] at @s run function qdojo:wait",
        "execute if score #state qd matches 2 as @e[type=minecraft:marker,tag=qd_o,limit=1] at @s run function qdojo:tick_at"])
    pk.fn("hello", ["scoreboard players set @s qd_lang -1",
                    "tellraw @s " + snbt({"text": JAVA_TEXT["en"]["j.hello"], "color": "gold"}),
                    "tellraw @s " + snbt({"text": JAVA_TEXT["de"]["j.hello"], "color": "gold"})])
    pk.fn("setup", [
        "kill @e[type=minecraft:marker,tag=qd_o]",
        "summon minecraft:marker ~ ~ ~ {Tags:[\"qd_o\"]}",
        "forceload add ~-16 ~-8 ~190 ~16",
        "scoreboard players set #wait qd 0", "scoreboard players set #state qd 1"])
    pk.fn("wait", ["scoreboard players add #wait qd 1",
                   "execute if score #wait qd matches 40.. run function qdojo:build",
                   "execute if score #wait qd matches 40.. run scoreboard players set #state qd 2"])
    pk.fn("tick_at", [
        "function qdojo:poll",
        "scoreboard players add #clock qd 1",
        "execute if score #clock qd matches 10.. run function qdojo:every10",
        "execute if score #tele.ph qd matches 4 run function qdojo:s/tele/fly",
        "execute if score #duel.on qd matches 1 if score #duel.solo qd matches 1 run function qdojo:d/count/tick",
        "execute if score #blue.lock qd matches 1.. run scoreboard players remove #blue.lock qd 1",
        "execute if score #red.lock qd matches 1.. run scoreboard players remove #red.lock qd 1"])
    pk.fn("every10", [
        "scoreboard players set #clock qd 0",
        "function qdojo:enter",
        # Lumi follows the nearest player unless she is flying the bits
        "execute unless score #tele.ph qd matches 4 as @e[type=minecraft:allay,tag=qd_lumi,limit=1] at @s "
        "unless entity @p[distance=..3] at @p[distance=..64] run tp @s ~1 ~1.5 ~1 facing entity @p eyes"])
    # for teachers: /function qdojo:rebuild builds the dojo again where you stand
    pk.fn("rebuild", ["kill @e[tag=qd]", "kill @e[type=minecraft:marker,tag=qd_o]",
                      "scoreboard players set #state qd 0", "scoreboard players set #join qd 0",
                      "scoreboard players set #duel.on qd 0",
                      "scoreboard players set #tele.ph qd 0"])
    return pk


def gen_column_top():
    return COLUMN + 1


def build_lines(pk):
    """Everything that is placed, relative to the origin; the floor is at y=-1, players stand at y=0."""
    L = []
    x0, x1 = -14, ROAD_END + 2
    # clear the air above the whole place, in slices under the fill limit
    for xs in range(x0, x1 + 1, 30):
        xe = min(xs + 29, x1)
        L.append(f"fill ~{xs} ~ ~-5 ~{xe} ~10 ~11 minecraft:air")
    # the road
    L.append(f"fill ~-4 ~-1 ~-1 ~{ROAD_END} ~-1 ~1 {BLOCK['road']}")
    # station floors
    L.append(f"fill ~-4 ~-1 ~-3 ~5 ~-1 ~5 {BLOCK['floor']}")
    for st in ("flip", "super", "wave", "twins", "tele", "bob"):
        cx = AREA_X[st]
        L.append(f"fill ~{cx - 9} ~-1 ~-3 ~{cx + 10} ~-1 ~8 {BLOCK['floor']}")
    # the river between Alice's and Bob's towers, with a bridge
    L.append(f"fill ~{RIVER[0]} ~-1 ~-5 ~{RIVER[1]} ~-1 ~11 {BLOCK['river']}")
    L.append(f"fill ~{RIVER[0]} ~-1 ~-1 ~{RIVER[1]} ~-1 ~1 {BLOCK['bridge']}")
    # the dojo
    c = START_X
    L.append(f"fill ~{c - 20} ~-1 ~-4 ~{c + 20} ~-1 ~10 {BLOCK['mat']}")
    L.append(f"fill ~{SIDE_X['blue'] - 1} ~-1 ~1 ~{SIDE_X['blue'] + 13} ~-1 ~7 {BLOCK['sideBlue']}")
    L.append(f"fill ~{SIDE_X['red'] - 1} ~-1 ~1 ~{SIDE_X['red'] + 13} ~-1 ~7 {BLOCK['sideRed']}")
    L.append(f"setblock ~{c} ~-1 ~0 {BLOCK['gold']}")
    # buttons on pedestals with a sign behind each
    for bid, x, z, sign in pk.buttons:
        back = z + 1 if z >= 0 else z - 1
        L += [f"setblock ~{x} ~ ~{z} {BLOCK['pedestal']}",
              f"setblock ~{x} ~1 ~{z} {BUTTON_BLOCK}[face=floor,facing=north]",
              f"setblock ~{x} ~ ~{back} {BLOCK['pedestal']}",
              *label(x, 1, back, sign)]
    # lanterns: a label in front; the column is drawn by each register's draw function
    for reg, items in pk.lanterns.items():
        for q, x, z, name, hide in items:
            if name:
                L += label(x, gen_column_top(), z, [name], scale=1.8, color="yellow")
    # titles at the entrance of each area, facing the walker (west)
    titles = {
        "gate": ["QUANTUM DOJO", "Quanten-Dojo", "-> east / Osten"],
        "flip": ["Station 1", "X spell", "X-Zauber"], "super": ["Station 2", "H spell", "H-Zauber"],
        "wave": ["Station 3", "Magic waves", "Zauberwellen"], "twins": ["Station 4", "Entangled twins",
                                                                         "Verschr. Zwillinge"],
        "tele": ["Station 5", "Teleport tower", "Teleport-Turm"], "bob": ["Bob's tower", "Bobs Turm"],
        "dojo": ["THE DOJO", "Yellow Belt", "Gelber Guertel"],
    }
    for area, lines in titles.items():
        x = AREA_X[area] - (9 if area not in ("gate", "dojo") else (4 if area == "gate" else 19))
        L += label(x, 2, -2, lines, scale=2.2, color="gold")
    L.append(f"setblock ~4 ~ ~3 {BLOCK['pedestal']}")
    L += label(4, 1, 3, ["Made by Quantag", "qnative.site", "Not an official", "Minecraft product"], scale=1.0)
    for st in ("flip", "super", "wave", "twins", "tele", "dojo"):
        L += label(AREA_X[st] + (2 if st != 'dojo' else 0), 0, 5,
                   ["blue = 0   red = 1", "blau = 0   rot = 1", "purple top = twist", "lila oben = Dreh"], scale=0.9)
    # heroes
    mob = '{NoAI:1b,Invulnerable:1b,Silent:1b,PersistenceRequired:1b,CustomNameVisible:1b,Rotation:[%sf,0f],' \
          'CustomName:%s,Tags:["qd",%s]}'
    L.append("summon minecraft:allay ~1 ~2 ~-1 " +
             '{NoAI:1b,NoGravity:1b,Invulnerable:1b,PersistenceRequired:1b,CustomNameVisible:1b,'
             'CustomName:"Lumi",Tags:["qd","qd_lumi"]}')
    L.append(f"summon minecraft:villager ~{c} ~ ~8 " + mob % (180, snbt("Sensei Ket"), '"qd_sensei"'))
    L.append(f"summon minecraft:villager ~{SIDE_CENTER['red']} ~ ~-3 " +
             mob % (0, snbt(pk.texts["en"]["count.name"]), '"qd_count"'))
    L.append(f"summon minecraft:villager ~{AREA_X['super'] + 2} ~ ~8 " +
             mob % (180, snbt(pk.texts["en"]["count.name"]), '"qd_count"'))
    # every register starts plain and every lantern is drawn
    for r in ("flip", "super", "wave", "twins", "tele", "blue", "red"):
        L += [f"function {NS}:r/{r}/reset", f"function {NS}:r/{r}/draw"]
    L += ["scoreboard players set #tele.hide qd 0", "scoreboard players set #tele.ph qd 0",
          "scoreboard players set #duel.on qd 0", "scoreboard players set #twins.looks qd 0",
          "scoreboard players set #super.c0 qd 0", "scoreboard players set #super.c1 qd 0"]
    for st in STATIONS:
        L.append(f"scoreboard players set #{st}.done qd 0")
    L.append("forceload remove ~-16 ~-8 ~190 ~16")
    L.append("execute as @a run function " + pk.tell("j.built", style={"color": "green"}))
    return L


def pack_files():
    """{path inside the data pack: text}"""
    pk = build_pack()
    files = {}
    # resource locations are lower case: button actions like "LOOK" become "look" in function names
    low = lambda m: m.group(0).lower()
    for name, lines in pk.fns.items():
        path = f"data/{NS}/function/{name.lower()}.mcfunction"
        assert path not in files, path
        files[path] = "\n".join(re.sub(NS + r":[^ ]+", low, l) for l in lines) + "\n"
    files["data/minecraft/tags/function/load.json"] = json.dumps({"values": [f"{NS}:load"]}, indent=2) + "\n"
    files["data/minecraft/tags/function/tick.json"] = json.dumps({"values": [f"{NS}:tick"]}, indent=2) + "\n"
    files["pack.mcmeta"] = json.dumps({"pack": {
        "description": "Quantum Dojo: qubits for ages 10 to 14 (QNative). Not an official Minecraft product.",
        "pack_format": MIN_FORMAT,
        "supported_formats": [MIN_FORMAT, MAX_FORMAT],
        "min_format": MIN_FORMAT,
        "max_format": MAX_FORMAT,
    }}, indent=2) + "\n"
    return files, pk
