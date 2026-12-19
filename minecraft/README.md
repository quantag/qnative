# Quantum Dojo for Minecraft

A world for **Minecraft Bedrock** and **Minecraft Education** that teaches qubits to children of 10 to 14, in English
and German. It is the Yellow Belt of the QNative course: the Green Belt is [edu.qnative.site](https://edu.qnative.site/).

Lumi the allay leads the player along a road through Bitland, where every lantern is blue (0) or red (1):

| Station | What the player does | What they learn |
|---|---|---|
| 1. The X spell | flips the lantern red | a bit, and X |
| 2. The H spell | casts H and calls Count Decoherence to look, six times | superposition, measurement, chance |
| 3. Magic waves | makes the lantern red for sure with only H and Z | phase and interference |
| 4. Entangled twins | H and LINK, then looks four times | entanglement: each twin is random, both agree |
| 5. The teleport tower | sends a secret lantern to Bob across the river; Lumi flies the two bits | teleportation, and why it is not faster than light |
| The dojo | a duel against Count Decoherence or a friend: five tasks, first to three | the Yellow Belt |

Each station ends with a question from Sensei Ket. The duel counts for the belt once all five are answered. The lanterns
are a small simulator of up to three qubits inside the game (`behavior_pack/scripts/sim.js`), not a quantum computer.

For **Minecraft Java Edition** there is the same dojo as a data pack and a ready world: see [java/](java/README.md).

## Playing it

The files are on [edu.qnative.site](https://edu.qnative.site/#minecraft):

- `QuantumDojo.mcworld`: open it and Minecraft imports a ready flat world in Adventure mode with the add-on switched on.
- `QuantumDojo.mcpack`: the add-on alone. Switch it on in a world's settings under Behavior Packs; the dojo is built
  where the first player stands when they join, along the road to the east.

In Minecraft Education a teacher opens the same files on the class devices (Windows, Mac, iPad, Chromebook). No
experimental toggles are needed: the scripts use only the stable Script API (`@minecraft/server` 1.11.0, game 1.21.0
or newer).

Nothing about the players leaves the game. The world keeps each player's language, the stations passed and the belt.

## Building and testing

```
cd minecraft
npm install            # the Script API type definitions and TypeScript
npm run check          # every call is checked against the stable Script API
npm test               # the simulator, the rules, the layout, and a whole game on a mock of Minecraft
python3 -m unittest discover -s tests -p 'test_*.py'
python3 tools/build.py # dist/QuantumDojo.mcpack and dist/QuantumDojo.mcworld
```

`tools/make_icons.py` draws the icons (needs Pillow); run it only when the picture changes.

| File | |
|---|---|
| `behavior_pack/scripts/main.js` | the game: building the world, buttons, forms, Lumi, Sensei Ket and the Count |
| `behavior_pack/scripts/stations.js` | the rules of the five stations |
| `behavior_pack/scripts/duel.js` | the duel and the Count's play |
| `behavior_pack/scripts/layout.js` | where every block, button, sign and lantern stands |
| `behavior_pack/scripts/text.js` | all texts, English and German |

## Licence and brand

Apache License 2.0, like the rest of this repository. Not an official Minecraft product. Not approved by or
associated with Mojang or Microsoft. The world is free; under the Minecraft EULA it may not be sold.
