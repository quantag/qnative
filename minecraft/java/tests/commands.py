"""Checks every command of the data pack against Minecraft Java's own command tree.

Mojang's server can dump its command tree (Brigadier) and registries; misode/mcmeta publishes those dumps for every
version on GitHub. For each version in gen.CHECKED_VERSIONS this module downloads (once, into java/.cache) the
command tree, the registries and the block states, then parses each line of each function the way the game does:
literals must match, arguments must have the right shape, block, sound, entity and particle ids must exist, block
states must have those properties and values, and every command must be allowed at the permission level of
functions (2, "gamemasters"). A line that fails here would make Minecraft refuse to load the whole function.

It is a strict checker, not the game: NBT and text components are only checked for balanced brackets and quotes.
"""
import json
import re
import urllib.request
from pathlib import Path

CACHE = Path(__file__).resolve().parent.parent / ".cache"
BASE = "https://raw.githubusercontent.com/misode/mcmeta/{v}-summary/{f}"
LEVELS = {"all": 0, "moderators": 1, "gamemasters": 2, "admins": 3, "owners": 4}


def fetch(version, f):
    path = CACHE / version / f
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(BASE.format(v=version, f=f), timeout=60) as r:
            path.write_bytes(r.read())
    return json.loads(path.read_text())


class Game:
    def __init__(self, version):
        self.version = version
        self.tree = fetch(version, "commands/data.json")
        reg = fetch(version, "registries/data.json")
        self.reg = {k: set(v) for k, v in reg.items()}
        self.blocks = fetch(version, "blocks/data.json")

    # ------------------------------------------------------------ public

    def check(self, line):
        """Returns None if the command parses, else the reason."""
        try:
            rest = self._node(self.tree, line, 0, root=True)
        except BadCommand as e:
            return str(e)
        return rest

    # ------------------------------------------------------------ walking the tree

    def _node(self, node, s, i, root=False):
        """Parses s[i:] below `node`; raises BadCommand or returns None when it ends at an executable node."""
        if i >= len(s):
            if node.get("executable"):
                return None
            raise BadCommand(f"command ends too early at {s[:i]!r}")
        if not root:
            if s[i] != " ":
                raise BadCommand(f"expected a space at {i} in {s!r}")
            i += 1
        children = node.get("children", {})
        errors = []
        word = re.match(r"[^ ]*", s[i:]).group(0)
        if word in children and children[word]["type"] == "literal":
            return self._enter(children[word], s, i + len(word), word)
        for name, child in children.items():
            if child["type"] != "argument":
                continue
            try:
                j = self._arg(argument(child), s, i)
            except BadCommand as e:
                errors.append(f"{name}: {e}")
                continue
            try:
                return self._enter(child, s, j, name)
            except BadCommand as e:
                errors.append(f"{name}: {e}")
        lits = [k for k, c in children.items() if c["type"] == "literal"]
        raise BadCommand(f"{word!r} does not fit at {s[:i]!r} (literals {lits[:12]}; {'; '.join(errors)[:300]})")

    def _enter(self, node, s, j, name):
        perm = node.get("permissions") or {}
        if perm.get("type") == "minecraft:require":
            p = perm.get("permission", {})
            level = p.get("level")
            if level is not None and LEVELS.get(level, 4) > 2:
                raise BadCommand(f"{name} needs permission {level}")
        if "redirect" in node:
            target = self.tree
            for step in node["redirect"]:
                target = target["children"][step]
            if j >= len(s):
                if node.get("executable"):
                    return None
                raise BadCommand(f"command ends too early after {name}")
            return self._node(target, s, j, root=False)
        if node.get("type") == "literal" and not node.get("children") and not node.get("executable") \
                and "redirect" not in node:
            # "execute run": the rest is a whole command
            if j >= len(s) or s[j] != " ":
                raise BadCommand("run needs a command")
            return self._node(self.tree, s, j + 1, root=True)
        return self._node(node, s, j)

    # ------------------------------------------------------------ arguments

    def _arg(self, arg, s, i):
        t = arg["type"].split(":")[-1]
        if t in ("integer", "long"):
            return self._re(s, i, r"-?\d+", t)
        if t in ("float", "double"):
            return self._re(s, i, r"-?\d+(\.\d+)?|-?\.\d+", t)
        if t == "bool":
            return self._re(s, i, r"true|false", t)
        if t == "string":
            if arg.get("kind") == "greedy":
                return len(s)
            return self._token(s, i)
        if t in ("greedy_string", "message"):
            return len(s)
        if t in ("word", "objective", "objective_criteria", "team", "swizzle", "scoreboard_slot",
                 "entity_anchor", "heightmap", "gamemode", "template_mirror", "template_rotation",
                 "team_color", "hex_color", "uuid", "time", "item_slot", "dimension"):
            j = self._token(s, i)
            if t == "entity_anchor" and s[i:j] not in ("eyes", "feet"):
                raise BadCommand("anchor")
            return j
        if t == "operation":
            return self._re(s, i, r"(=|\+=|-=|\*=|/=|%=|<|>|><)(?= |$)", t)
        if t == "int_range":
            return self._re(s, i, r"(-?\d+)?(\.\.)?(-?\d+)?(?= |$)", t, nonempty=True)
        if t in ("entity", "score_holder", "game_profile"):
            return self._selector(arg, s, i, t)
        if t in ("block_pos", "vec3"):
            return self._coords(s, i, 3, t)
        if t in ("column_pos", "vec2", "rotation"):
            return self._coords(s, i, 2, t)
        if t in ("block_state", "block_predicate"):
            return self._block(s, i, predicate=t == "block_predicate")
        if t in ("item_stack", "item_predicate"):
            j = self._re_noend(s, i, r"#?[a-z0-9_.:/-]+")
            item = s[i:j]
            if not item.startswith("#") and item.split(":")[-1] not in self.reg["item"]:
                raise BadCommand(f"no item {item}")
            if j < len(s) and s[j] == "[":
                j = self._balanced(s, j)
            if j < len(s) and s[j] == "{":
                j = self._balanced(s, j)
            return self._end(s, j)
        if t == "particle":
            j = self._re(s, i, r"[a-z0-9_.:/-]+", t)
            if s[i:j].split(":")[-1] not in self.reg["particle_type"]:
                raise BadCommand(f"no particle {s[i:j]}")
            return j
        if t == "function":
            return self._re(s, i, r"#?[a-z0-9_.-]+:[a-z0-9_./-]+", t)
        if t in ("resource_location", "resource", "resource_key", "resource_or_tag", "resource_or_tag_key",
                 "resource_selector", "loot_table", "loot_predicate", "loot_modifier", "dialog"):
            j = self._re(s, i, r"#?[a-z0-9_.-]+(:[a-z0-9_./-]+)?", t)
            reg = arg.get("registry", "")
            if t in ("resource",) and reg:
                rid = s[i:j].split(":")[-1]
                regname = reg.split(":")[-1]
                if regname in self.reg and rid not in self.reg[regname]:
                    raise BadCommand(f"no {regname} {rid}")
            return j
        if t in ("component", "nbt_compound_tag", "nbt_tag", "style"):
            if i < len(s) and s[i] in "{[\"'":
                return self._end(s, self._balanced(s, i))
            return self._token(s, i)
        if t == "nbt_path":
            return self._token(s, i)
        # anything else: one token with balanced brackets
        return self._token(s, i)

    def _re(self, s, i, pattern, what, nonempty=True):
        m = re.compile(pattern).match(s, i)
        if not m or (nonempty and m.end() == i):
            raise BadCommand(f"expected {what} at {s[i:i + 20]!r}")
        return self._end(s, m.end())

    def _end(self, s, j):
        if j < len(s) and s[j] != " ":
            raise BadCommand(f"unexpected {s[j:j + 10]!r}")
        return j

    def _token(self, s, i):
        j = i
        while j < len(s) and s[j] != " ":
            if s[j] in "{[\"'":
                j = self._balanced(s, j)
            else:
                j += 1
        if j == i:
            raise BadCommand("empty argument")
        return j

    def _balanced(self, s, i):
        pairs = {"{": "}", "[": "]"}
        if s[i] in "\"'":
            q = s[i]
            j = i + 1
            while j < len(s) and s[j] != q:
                j += 2 if s[j] == "\\" else 1
            if j >= len(s):
                raise BadCommand("unclosed string")
            return j + 1
        stack = []
        j = i
        while j < len(s):
            c = s[j]
            if c in "\"'":
                j = self._balanced(s, j)
                continue
            if c in pairs:
                stack.append(pairs[c])
            elif c in "}]":
                if not stack or stack.pop() != c:
                    raise BadCommand(f"unbalanced {c} in {s[i:i + 40]!r}")
                if not stack:
                    return j + 1
            j += 1
        raise BadCommand("unclosed bracket")

    def _coords(self, s, i, n, what):
        j = i
        kinds = set()
        for k in range(n):
            if k:
                if j >= len(s) or s[j] != " ":
                    raise BadCommand(f"{what} needs {n} numbers")
                j += 1
            m = re.compile(r"([~^]?)(-?\d+(\.\d+)?|-?\.\d+)?").match(s, j)
            if not m or m.end() == j:
                raise BadCommand(f"bad {what} at {s[j:j + 10]!r}")
            if not m.group(1) and not m.group(2):
                raise BadCommand(f"bad {what}")
            if what in ("block_pos", "column_pos") and not m.group(1) and m.group(3):
                raise BadCommand(f"{what} needs whole numbers")
            kinds.add(m.group(1) == "^")
            j = m.end()
        if len(kinds) > 1:
            raise BadCommand("^ cannot be mixed")
        return self._end(s, j)

    def _selector(self, arg, s, i, t):
        if s.startswith("@", i):
            m = re.compile(r"@[aenprs]").match(s, i)
            if not m:
                raise BadCommand("bad selector")
            j = m.end()
            if j < len(s) and s[j] == "[":
                k = self._balanced(s, j)
                self._selector_args(s[j + 1:k - 1])
                j = k
            sel = s[i:j]
            if arg.get("amount") == "single" or arg.get("single_result") or arg.get("single"):
                if sel[:2] in ("@a", "@e") and "limit=1" not in sel:
                    raise BadCommand(f"{sel} may select more than one entity")
            if arg.get("players_only") and sel[:2] == "@e" and "type=minecraft:player" not in sel:
                raise BadCommand(f"{sel} is not players only")
            return self._end(s, j)
        return self._token(s, i)

    def _selector_args(self, body):
        known = {"type", "tag", "limit", "distance", "sort", "scores", "name", "x", "y", "z", "dx", "dy", "dz",
                 "level", "gamemode", "team", "nbt", "predicate", "x_rotation", "y_rotation", "advancements"}
        depth, cur, parts = 0, "", []
        for c in body:
            if c in "{[":
                depth += 1
            elif c in "}]":
                depth -= 1
            if c == "," and depth == 0:
                parts.append(cur)
                cur = ""
            else:
                cur += c
        if cur:
            parts.append(cur)
        for p in parts:
            k, _, v = p.partition("=")
            if k not in known:
                raise BadCommand(f"unknown selector option {k}")
            if k == "type" and v.lstrip("!").split(":")[-1] not in self.reg["entity_type"]:
                raise BadCommand(f"no entity type {v}")

    def _block(self, s, i, predicate):
        j = self._re_noend(s, i, r"#?[a-z0-9_.-]+(:[a-z0-9_./-]+)?")
        bid = s[i:j]
        name = bid.split(":")[-1]
        if not bid.startswith("#") and name not in self.reg["block"]:
            raise BadCommand(f"no block {bid}")
        if j < len(s) and s[j] == "[":
            k = self._balanced(s, j)
            props = dict(p.split("=", 1) for p in s[j + 1:k - 1].split(",") if p)
            info = self.blocks.get(name)
            if info and not bid.startswith("#"):
                allowed = info[0]
                for p, v in props.items():
                    if p not in allowed or v not in allowed[p]:
                        raise BadCommand(f"{name} has no state {p}={v}")
            j = k
        if j < len(s) and s[j] == "{":
            j = self._balanced(s, j)
        return self._end(s, j)

    def _re_noend(self, s, i, pattern):
        m = re.compile(pattern).match(s, i)
        if not m or m.end() == i:
            raise BadCommand("expected an id")
        return m.end()


def argument(node):
    """The argument of a tree node; older dumps keep it as "parser" plus "properties"."""
    if "argument" in node:
        return node["argument"]
    props = dict(node.get("properties", {}))
    if "type" in props:
        props["kind"] = props.pop("type")
    props["type"] = node["parser"]
    return props


class BadCommand(Exception):
    pass


def check_files(files, version):
    """Lists (file, line, reason) for every command that does not parse in `version`."""
    game = Game(version)
    known_fns = {p[len("data/"):].replace("/function/", ":", 1)[:-len(".mcfunction")]
                 for p in files if p.endswith(".mcfunction")}
    bad = []
    for path, text in files.items():
        if not path.endswith(".mcfunction"):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if not line or line.startswith("#"):
                continue
            why = game.check(line)
            if why:
                bad.append((path, n, why))
                continue
            for ref in re.findall(r"function ([a-z0-9_.-]+:[a-z0-9_./-]+)", line):
                if ref not in known_fns:
                    bad.append((path, n, f"no function {ref}"))
    return bad
