# QNative for Godot

Quantum computing in a Godot game: the QNative functions as the class `QNative`, on a quantum simulator inside the
game, for GDScript. Godot 4.3 or newer, on Windows, macOS, Linux and Android. The same functions, arguments
and results as QNative for Excel, PostgreSQL, .NET, Unity and JavaScript.

```gdscript
var counts := QNative.counts("h 0; cx 0 1", 1000)      # two entangled qubits: {"00": 507, "11": 493}
var r := QNative.random(3)                             # random numbers from measured qubits
var h2 := QNative.vqe("II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312",
                      "ry 0 p0; x 1; cx 0 1")          # {"energy": -1.137306, "parameters": [...]}
```

A call can take a second or more (VQE, QAOA, many qubits). Run it on a worker thread with `QNative.run`; its signal
`done` comes on the main thread:

```gdscript
var counts = await QNative.run(func(): return QNative.counts("h 0; cx 0 1", 1000)).done
```

Install: copy `addons/qnative` into your project. This folder is also a demo project: open it in Godot and press
Play for *Quantum coins*. A call that cannot run returns an empty value, reports it with `push_error`, and
`QNative.last_error()` has the reason.

Documentation: https://docs.qnative.site/runtimes/godot.html. License: LICENSE.md (QNative License).
