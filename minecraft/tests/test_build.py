"""Checks the files players download: python3 -m unittest discover -s minecraft/tests -p 'test_*.py'"""
import io
import json
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tools"))
import build  # noqa: E402


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        sys.argv = ["build.py", "--out", str(out)]
        build.main()
        cls.pack = zipfile.ZipFile(out / "QuantumDojo.mcpack")
        cls.world = zipfile.ZipFile(out / "QuantumDojo.mcworld")

    @classmethod
    def tearDownClass(cls):
        cls.pack.close()
        cls.world.close()
        cls.tmp.cleanup()

    def test_pack_has_manifest_and_scripts_at_root(self):
        names = set(self.pack.namelist())
        for n in ("manifest.json", "pack_icon.png", "scripts/main.js", "scripts/sim.js"):
            self.assertIn(n, names)
        m = json.loads(self.pack.read("manifest.json"))
        script = [x for x in m["modules"] if x["type"] == "script"][0]
        self.assertIn(script["entry"], names)
        deps = {d.get("module_name"): d.get("version") for d in m["dependencies"]}
        self.assertEqual(deps, {"@minecraft/server": "1.11.0", "@minecraft/server-ui": "1.2.0"})
        uuids = [m["header"]["uuid"]] + [x["uuid"] for x in m["modules"]]
        self.assertEqual(len(set(uuids)), len(uuids))

    def test_every_import_is_in_the_pack(self):
        names = set(self.pack.namelist())
        for n in names:
            if not n.endswith(".js"):
                continue
            src = self.pack.read(n).decode()
            for target in re.findall(r'from "(\./[^"]+)"', src):
                self.assertIn("scripts/" + target[2:], names, f"{n} imports {target}")
            for target in re.findall(r'from "([^."][^"]*)"', src):
                self.assertIn(target, ("@minecraft/server", "@minecraft/server-ui"), n)

    def test_world_switches_the_pack_on(self):
        names = set(self.world.namelist())
        for n in ("level.dat", "levelname.txt", "world_icon.jpeg", "world_behavior_packs.json",
                  "behavior_packs/QuantumDojo/manifest.json", "behavior_packs/QuantumDojo/scripts/main.js"):
            self.assertIn(n, names)
        on = json.loads(self.world.read("world_behavior_packs.json"))
        m = json.loads(self.world.read("behavior_packs/QuantumDojo/manifest.json"))
        self.assertEqual(on, [{"pack_id": m["header"]["uuid"], "version": m["header"]["version"]}])

    def test_level_dat_reads_back(self):
        version, root = build.read_level_dat(self.world.read("level.dat"))
        self.assertEqual(version, 10)
        self.assertEqual(root["LevelName"], "Quantum Dojo")
        self.assertEqual(root["Generator"], 2)   # flat
        self.assertEqual(root["GameType"], 2)    # adventure: buttons work, blocks can't be broken
        self.assertEqual(root["Difficulty"], 0)  # peaceful
        self.assertEqual(root["lastOpenedWithVersion"], [1, 21, 0, 0, 0])
        layers = json.loads(root["FlatWorldLayers"])
        self.assertEqual(layers["block_layers"][-1]["block_name"], "minecraft:grass_block")

    def test_build_is_reproducible(self):
        self.assertEqual(build.mcworld(), build.mcworld())
        self.assertEqual(build.mcpack(), build.mcpack())


if __name__ == "__main__":
    unittest.main()
