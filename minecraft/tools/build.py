"""Builds the Quantum Dojo files that players download (standard library only).

    python3 tools/build.py [--out DIR]

writes into DIR (default minecraft/dist):
  QuantumDojo.mcpack   the behavior pack alone: add it to any world (Bedrock or Education)
  QuantumDojo.mcworld  a ready flat world in Adventure mode with the pack switched on

The scripts need no experimental toggles: they use only the stable Script API.
"""
import argparse
import io
import json
import struct
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
PACK = HERE / "behavior_pack"
NAME = "Quantum Dojo"

# ---------------------------------------------------------------- little-endian NBT, as Bedrock's level.dat uses

BYTE, SHORT, INT, LONG, STRING, LIST, COMPOUND = 1, 2, 3, 4, 8, 9, 10


def _name(s):
    b = s.encode("utf-8")
    return struct.pack("<H", len(b)) + b


def _payload(tag, value):
    if tag == BYTE:
        return struct.pack("<b", value)
    if tag == SHORT:
        return struct.pack("<h", value)
    if tag == INT:
        return struct.pack("<i", value)
    if tag == LONG:
        return struct.pack("<q", value)
    if tag == STRING:
        return _name(value)
    if tag == LIST:
        item_tag, items = value
        return struct.pack("<bi", item_tag, len(items)) + b"".join(_payload(item_tag, v) for v in items)
    if tag == COMPOUND:
        out = b""
        for key, (t, v) in value.items():
            out += struct.pack("<b", t) + _name(key) + _payload(t, v)
        return out + b"\x00"
    raise ValueError(tag)


def level_dat():
    """A flat world in Adventure mode, peaceful, always day. Anything missing the game fills with its defaults."""
    layers = {
        "biome_id": 1,
        "block_layers": [
            {"block_name": "minecraft:bedrock", "count": 1},
            {"block_name": "minecraft:dirt", "count": 2},
            {"block_name": "minecraft:grass_block", "count": 1},
        ],
        "encoding_version": 6,
        "structure_options": None,
        "world_type": "Overworld",
    }
    version = (LIST, (INT, [1, 21, 0, 0, 0]))
    root = {
        "LevelName": (STRING, NAME),
        "Generator": (INT, 2),
        "FlatWorldLayers": (STRING, json.dumps(layers, separators=(",", ":"))),
        "GameType": (INT, 2),
        "ForceGameType": (BYTE, 0),
        "Difficulty": (INT, 0),
        "RandomSeed": (LONG, 20261218),
        "SpawnX": (INT, 0),
        "SpawnY": (INT, 32767),
        "SpawnZ": (INT, 0),
        "StorageVersion": (INT, 10),
        "lastOpenedWithVersion": version,
        "MinimumCompatibleClientVersion": version,
        "commandsEnabled": (BYTE, 0),
        "cheatsEnabled": (BYTE, 0),
        "dodaylightcycle": (BYTE, 0),
        "domobspawning": (BYTE, 0),
        "doweathercycle": (BYTE, 0),
        "keepinventory": (BYTE, 1),
        "showcoordinates": (BYTE, 1),
        "spawnradius": (INT, 0),
        "Time": (LONG, 6000),
        "texturePacksRequired": (BYTE, 0),
    }
    body = _payload(COMPOUND, root)
    nbt = struct.pack("<b", COMPOUND) + _name("") + body
    return struct.pack("<ii", 10, len(nbt)) + nbt


def read_level_dat(data):
    """Reads level.dat back (used by the tests)."""
    version, length = struct.unpack_from("<ii", data, 0)
    assert length == len(data) - 8, "length field"
    pos = 8

    def name():
        nonlocal pos
        (n,) = struct.unpack_from("<H", data, pos)
        pos += 2
        s = data[pos:pos + n].decode("utf-8")
        pos += n
        return s

    def payload(tag):
        nonlocal pos
        fmt = {BYTE: "<b", SHORT: "<h", INT: "<i", LONG: "<q"}.get(tag)
        if fmt:
            (v,) = struct.unpack_from(fmt, data, pos)
            pos += struct.calcsize(fmt)
            return v
        if tag == STRING:
            return name()
        if tag == LIST:
            item, count = struct.unpack_from("<bi", data, pos)
            pos += 5
            return [payload(item) for _ in range(count)]
        if tag == COMPOUND:
            out = {}
            while True:
                (t,) = struct.unpack_from("<b", data, pos)
                pos += 1
                if t == 0:
                    return out
                k = name()
                out[k] = payload(t)
        raise ValueError(tag)

    (t,) = struct.unpack_from("<b", data, pos)
    pos += 1
    assert t == COMPOUND
    name()
    root = payload(COMPOUND)
    assert pos == len(data), "trailing bytes"
    return version, root


# ---------------------------------------------------------------- packages


def pack_files():
    """(path inside the pack, bytes) for every file of the behavior pack."""
    files = []
    for p in sorted(PACK.rglob("*")):
        if p.is_file():
            files.append((p.relative_to(PACK).as_posix(), p.read_bytes()))
    return files


def _zip(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries:
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 18, 0, 0, 0))  # same bytes on every build
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    return buf.getvalue()


def mcpack():
    return _zip(pack_files())


def mcworld():
    manifest = json.loads((PACK / "manifest.json").read_text())
    header = manifest["header"]
    entries = [
        ("level.dat", level_dat()),
        ("levelname.txt", NAME.encode()),
        ("world_icon.jpeg", (HERE / "tools" / "world_icon.jpeg").read_bytes()),
        ("world_behavior_packs.json", json.dumps([{"pack_id": header["uuid"], "version": header["version"]}], indent=2).encode()),
    ]
    entries += [(f"behavior_packs/QuantumDojo/{n}", d) for n, d in pack_files()]
    return _zip(entries)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(HERE / "dist"))
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "QuantumDojo.mcpack").write_bytes(mcpack())
    (out / "QuantumDojo.mcworld").write_bytes(mcworld())
    for f in ("QuantumDojo.mcpack", "QuantumDojo.mcworld"):
        print(f"{out / f}  {(out / f).stat().st_size} bytes")


if __name__ == "__main__":
    main()
