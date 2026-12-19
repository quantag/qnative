# Quantum Dojo for Minecraft Java Edition

The Quantum Dojo of [../](../README.md) for **Minecraft Java Edition 1.21.5 to 26.4**, without mods: a data pack
(functions and commands) and a ready superflat world. The same road, five stations, questions and duel for the
Yellow Belt as the Bedrock world, in English and German, with the same texts (read from
`../behavior_pack/scripts/text.js`).

What is simpler than in Bedrock, because Java has no scripts and no forms:

- Questions are answered with buttons **1**, **2** and **3** at each station; texts appear in the chat.
- The language is chosen with the buttons **ENGLISH** and **DEUTSCH** at the gate.
- Lumi the allay follows the nearest player and flies the two bits at the teleport tower; Sensei Ket and Count
  Decoherence stand still. In a solo duel the Count casts his spells on the red side.
- Lanterns are columns of four blocks: red from the bottom by the chance of 1, a purple top for the twist (minus
  phase), grey while the secret lantern is hidden.

The lanterns are a state-vector simulator of up to three qubits in scoreboard integers (see `gen.py`), not a quantum
computer: X, Z, H and LINK are exact, a look picks 0 or 1 with the right chances and collapses the lanterns.

## Files for players

`python3 build.py --out DIR` writes:

| File | |
|---|---|
| `QuantumDojo-Java-world.zip` | unzip into the `saves` folder of Minecraft Java and open "Quantum Dojo" (superflat, Adventure, peaceful, with the data pack) |
| `QuantumDojo-Java-datapack.zip` | the data pack alone: add it when creating a world (More, Data Packs) or copy it into a world's `datapacks` folder and run `/reload`; the dojo is built where the first player stands |

Both are on [edu.qnative.site](https://edu.qnative.site/#minecraft). Teachers can run `/function qdojo:rebuild` to
build the dojo again where they stand.

## How it is checked

```
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 build.py
```

- `tests/commands.py` parses every line of every function against Mojang's own command tree, registries and block
  states of each version in `gen.CHECKED_VERSIONS` (1.21.5, 1.21.8, 1.21.10, 1.21.11, 26.1, 26.2, 26.3, 26.4), as
  published by [misode/mcmeta](https://github.com/misode/mcmeta) (downloaded once into `.cache/`). A line that fails
  there would make Minecraft refuse the whole function.
- `tests/mcsim.py` is a small model of the game that runs the functions; `tests/test_game.py` plays every station,
  the quizzes, the teleport for every secret and outcome, and duels against the Count and between two friends, and
  compares the simulator with exact amplitudes.
- `tests/test_build.py` reads back the zip files and `level.dat`.

Not checked: the world has not been opened in a real Minecraft Java yet (the build machines cannot download the
game). NBT and text components are checked only for balanced brackets. `level.dat` is written in the 1.21.5 format
(data version 4325) and relies on newer versions upgrading it, as they do with any older world.

## Licence and brand

Apache License 2.0, like the rest of this repository. Not an official Minecraft product. Not approved by or
associated with Mojang or Microsoft. The world is free; under the Minecraft EULA it may not be sold.
