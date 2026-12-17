# QNative for Unity

Quantum computing in a Unity game: the QNative functions in C#, on a quantum simulator inside the game, on Windows,
macOS, Linux, Android and iOS. The same functions, with the same arguments and results, as QNative for Excel,
PostgreSQL, .NET and JavaScript.

```csharp
using QNative;

var counts = Quantum.Counts("h 0; cx 0 1", 1000);          // two entangled qubits: {"00": 507, "11": 493}
double[] r = Quantum.Random(3);                            // random numbers from measured qubits
var h2 = Quantum.Vqe("II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312",
                     "ry 0 p0; x 1; cx 0 1");              // the hydrogen molecule's lowest energy, -1.137306
```

A call takes from microseconds to a second or more, so in a game call it off the main thread with `Quantum.Run`:

```csharp
async void Start()
{
    var counts = await Quantum.Run(() => Quantum.Counts("h 0; cx 0 1", 1000));
    Debug.Log(string.Join(", ", counts));                  // back on the main thread
}
```

Install: Window > Package Manager > + > Add package from tarball..., and choose `com.quantag.qnative-<version>.tgz`.
The sample *Quantum coins* is under the package in the Package Manager: Samples > Import.

Requirements: Unity 2021.3 or newer; Windows x86-64, macOS (Apple silicon and Intel), Linux x86-64, Android (ARM64,
ARMv7, x86-64) and iOS devices. WebGL is not supported yet.

Documentation: https://docs.qnative.site/runtimes/unity.html. License: LICENSE.md (QNative License).
