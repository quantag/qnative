"""Builds the Quantum Dojo downloads for Minecraft Java Edition (standard library only).

    python3 minecraft/java/build.py [--out DIR]

writes into DIR (default minecraft/dist):
  QuantumDojo-Java-datapack.zip  the data pack alone: put it into a world's datapacks folder (or drop it on
                                 "Data Packs" when creating a world); the dojo is built where the first player stands
  QuantumDojo-Java-world.zip     a ready superflat world in Adventure mode with the data pack inside: unzip it into
                                 the "saves" folder of Minecraft Java

The world's level.dat is written in the format of Java 1.21.5 (data version 4325); newer versions upgrade it when
they open the world, as they do with any older world.
"""
import argparse
import gzip
import io
import struct
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen  # noqa: E402

NAME = "Quantum Dojo"
FOLDER = "QuantumDojo"
DATA_VERSION = 4325          # Java 1.21.5
VERSION_NAME = "1.21.5"
FIXED_TIME = (2026, 12, 1, 0, 0, 0)   # same bytes on every build

# ---------------------------------------------------------------- big-endian NBT, as Java's level.dat uses

END, BYTE, SHORT, INT, LONG, FLOAT, DOUBLE, BYTE_ARRAY, STRING, LIST, COMPOUND = range(11)


def _str(s):
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _payload(tag, v):
    if tag == BYTE:
        return struct.pack(">b", v)
    if tag == SHORT:
        return struct.pack(">h", v)
    if tag == INT:
        return struct.pack(">i", v)
    if tag == LONG:
        return struct.pack(">q", v)
    if tag == FLOAT:
        return struct.pack(">f", v)
    if tag == DOUBLE:
        return struct.pack(">d", v)
    if tag == STRING:
        return _str(v)
    if tag == LIST:
        item, items = v
        return struct.pack(">bi", item if items else END, len(items)) + b"".join(_payload(item, x) for x in items)
    if tag == COMPOUND:
        out = b""
        for k, (t, x) in v.items():
            out += struct.pack(">b", t) + _str(k) + _payload(t, x)
        return out + b"\x00"
    raise ValueError(tag)


def nbt_file(root):
    """A named root compound (empty name), gzip-compressed with a fixed timestamp."""
    raw = struct.pack(">b", COMPOUND) + _str("") + _payload(COMPOUND, root)
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as f:
        f.write(raw)
    return buf.getvalue()


def C(**kw):
    return (COMPOUND, kw)


def S(s):
    return (STRING, s)


def B(v):
    return (BYTE, v)


def I(v):
    return (INT, v)


def level_dat():
    """A superflat world (bedrock, 2 dirt, grass: players stand at y=-60), Adventure, peaceful, always noon."""
    layers = [C(block=S("minecraft:bedrock"), height=I(1)), C(block=S("minecraft:dirt"), height=I(2)),
              C(block=S("minecraft:grass_block"), height=I(1))]
    flat = C(type=S("minecraft:flat"), settings=C(
        biome=S("minecraft:plains"), features=B(0), lakes=B(0),
        layers=(LIST, (COMPOUND, [x[1] for x in layers])), structure_overrides=(LIST, (STRING, []))))
    noise = lambda settings, source: C(type=S("minecraft:noise"), settings=S(settings), biome_source=source)
    dims = {
        "minecraft:overworld": C(type=S("minecraft:overworld"), generator=flat),
        "minecraft:the_nether": C(type=S("minecraft:the_nether"), generator=noise(
            "minecraft:nether", C(type=S("minecraft:multi_noise"), preset=S("minecraft:nether")))),
        "minecraft:the_end": C(type=S("minecraft:the_end"), generator=noise(
            "minecraft:end", C(type=S("minecraft:the_end")))),
    }
    rules = {"doDaylightCycle": "false", "doWeatherCycle": "false", "doMobSpawning": "false",
             "doInsomnia": "false", "doTraderSpawning": "false", "doPatrolSpawning": "false",
             "keepInventory": "true", "spawnRadius": "0", "announceAdvancements": "false",
             "commandBlockOutput": "false", "sendCommandFeedback": "true", "mobGriefing": "false",
             "doFireTick": "false"}
    data = C(
        DataVersion=I(DATA_VERSION),
        version=I(19133),
        Version=C(Id=I(DATA_VERSION), Name=S(VERSION_NAME), Series=S("main"), Snapshot=B(0)),
        LevelName=S(NAME),
        GameType=I(2),                # Adventure: buttons work, blocks cannot be broken
        Difficulty=B(0),              # Peaceful
        DifficultyLocked=B(0),
        hardcore=B(0),
        allowCommands=B(1),           # teachers can run /function qdojo:rebuild
        initialized=B(1),
        SpawnX=I(0), SpawnY=I(-60), SpawnZ=I(0), SpawnAngle=(FLOAT, -90.0),
        Time=(LONG, 6000), DayTime=(LONG, 6000), LastPlayed=(LONG, 0),
        raining=B(0), rainTime=I(0), thundering=B(0), thunderTime=I(0), clearWeatherTime=I(1_000_000),
        WasModded=B(0),
        ServerBrands=(LIST, (STRING, ["vanilla"])),
        DataPacks=C(Enabled=(LIST, (STRING, ["vanilla", f"file/{FOLDER}.zip"])), Disabled=(LIST, (STRING, []))),
        GameRules=(COMPOUND, {k: S(v) for k, v in rules.items()}),
        WorldGenSettings=C(seed=(LONG, 0), generate_features=B(0), bonus_chest=B(0),
                           dimensions=(COMPOUND, dims)),
    )
    return nbt_file({"Data": data})


def zinfo(name):
    zi = zipfile.ZipInfo(name, FIXED_TIME)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.external_attr = 0o644 << 16
    return zi


def datapack_zip():
    files, _ = gen.pack_files()
    files = dict(files)
    files["README.txt"] = README
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in sorted(files):
            z.writestr(zinfo(name), files[name])
    return buf.getvalue()


def world_zip(pack):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(zinfo(f"{FOLDER}/level.dat"), level_dat())
        z.writestr(zinfo(f"{FOLDER}/datapacks/{FOLDER}.zip"), pack)
        z.writestr(zinfo(f"{FOLDER}/README.txt"), README)
    return buf.getvalue()


README = """Quantum Dojo for Minecraft Java Edition (1.21.5 to 26.4, no mods)
==================================================================

A world that teaches qubits to children of 10 to 14, in English and German. Lumi the allay leads the player
along a road through five stations (the X and H spells, interference, entangled twins, teleportation), each
with a question from Sensei Ket, and a duel against Count Decoherence for the Yellow Belt.
The lanterns are a small simulator of up to three qubits inside the game, not a quantum computer.

Ready world: unzip QuantumDojo-Java-world.zip into the "saves" folder of Minecraft Java
(Windows: %APPDATA%\\.minecraft\\saves, macOS: ~/Library/Application Support/minecraft/saves,
Linux: ~/.minecraft/saves) and open "Quantum Dojo" under Singleplayer.

Data pack only: when creating a world, choose More > Data Packs and drop QuantumDojo-Java-datapack.zip there,
or copy it into the world's "datapacks" folder and run /reload. The dojo is built where the first player stands;
a superflat world works best. Teachers can run /function qdojo:rebuild to build it again where they stand.

Made by Quantag IT Solutions GmbH, https://edu.qnative.site. Apache License 2.0.
NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(HERE.parent / "dist"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pack = datapack_zip()
    (out / "QuantumDojo-Java-datapack.zip").write_bytes(pack)
    (out / "QuantumDojo-Java-world.zip").write_bytes(world_zip(pack))
    for n in ("QuantumDojo-Java-datapack.zip", "QuantumDojo-Java-world.zip"):
        print(f"{out / n}  {(out / n).stat().st_size} bytes")


if __name__ == "__main__":
    main()
