"""Checks the Java downloads: python3 -m unittest discover -s minecraft/java/tests -p 'test_*.py'"""
import gzip
import io
import json
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build  # noqa: E402


def read_nbt(data):
    """A reader for big-endian NBT, to check what build.py writes."""
    f = io.BytesIO(gzip.decompress(data))

    def s():
        n = struct.unpack(">H", f.read(2))[0]
        return f.read(n).decode("utf-8")

    def payload(t):
        if t == 1:
            return struct.unpack(">b", f.read(1))[0]
        if t == 2:
            return struct.unpack(">h", f.read(2))[0]
        if t == 3:
            return struct.unpack(">i", f.read(4))[0]
        if t == 4:
            return struct.unpack(">q", f.read(8))[0]
        if t == 5:
            return struct.unpack(">f", f.read(4))[0]
        if t == 8:
            return s()
        if t == 9:
            it, n = struct.unpack(">bi", f.read(5))
            return [payload(it) for _ in range(n)]
        if t == 10:
            out = {}
            while True:
                tt = f.read(1)[0]
                if tt == 0:
                    return out
                k = s()
                out[k] = payload(tt)
        raise ValueError(t)

    assert f.read(1)[0] == 10
    s()
    root = payload(10)
    assert f.read() == b""
    return root


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        sys.argv = ["build.py", "--out", str(out)]
        build.main()
        cls.pack = (out / "QuantumDojo-Java-datapack.zip").read_bytes()
        cls.world = zipfile.ZipFile(out / "QuantumDojo-Java-world.zip")

    @classmethod
    def tearDownClass(cls):
        cls.world.close()
        cls.tmp.cleanup()

    def test_datapack_has_pack_mcmeta_at_root_and_the_tick_tag(self):
        z = zipfile.ZipFile(io.BytesIO(self.pack))
        names = set(z.namelist())
        self.assertIn("pack.mcmeta", names)
        self.assertIn("data/minecraft/tags/function/tick.json", names)
        self.assertIn("data/qdojo/function/tick.mcfunction", names)
        self.assertEqual(json.loads(z.read("data/minecraft/tags/function/load.json"))["values"], ["qdojo:load"])
        self.assertIn("NOT AN OFFICIAL MINECRAFT PRODUCT", z.read("README.txt").decode())

    def test_world_holds_level_dat_and_the_same_pack(self):
        names = self.world.namelist()
        self.assertEqual(sorted(names), ["QuantumDojo/README.txt", "QuantumDojo/datapacks/QuantumDojo.zip",
                                         "QuantumDojo/level.dat"])
        self.assertEqual(self.world.read("QuantumDojo/datapacks/QuantumDojo.zip"), self.pack)

    def test_level_dat_is_a_superflat_adventure_world(self):
        d = read_nbt(self.world.read("QuantumDojo/level.dat"))["Data"]
        self.assertEqual(d["DataVersion"], build.DATA_VERSION)
        self.assertEqual(d["Version"]["Name"], "1.21.5")
        self.assertEqual((d["GameType"], d["Difficulty"], d["allowCommands"]), (2, 0, 1))
        gen_ = d["WorldGenSettings"]["dimensions"]["minecraft:overworld"]["generator"]
        self.assertEqual(gen_["type"], "minecraft:flat")
        self.assertEqual([l["height"] for l in gen_["settings"]["layers"]], [1, 2, 1])
        self.assertEqual(d["SpawnY"], -60)    # on top of the 4 layers from y=-64
        self.assertIn("file/QuantumDojo.zip", d["DataPacks"]["Enabled"])
        self.assertEqual(set(d["WorldGenSettings"]["dimensions"]),
                         {"minecraft:overworld", "minecraft:the_nether", "minecraft:the_end"})

    def test_builds_are_reproducible(self):
        self.assertEqual(build.datapack_zip(), self.pack)
        self.assertEqual(build.level_dat(), build.level_dat())


if __name__ == "__main__":
    unittest.main()
