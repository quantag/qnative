# QNative for C# and .NET

Quantum functions for C#: run quantum circuits, find the lowest energy of a molecule with VQE, evolve a quantum
system in time, and solve yes/no optimization problems with QAOA. They are the functions of QNative's Excel add-in
and PostgreSQL extension, with the same arguments and the same results, on libqarm: an exact simulator of a quantum
computer on this computer, or IBM Quantum hardware.

```
dotnet add package QNative
```

From [nuget.org](https://www.nuget.org/packages/QNative), or from a release's `QNative.<version>.nupkg` in a folder:
`dotnet add package QNative --source /path/to/folder`.

```csharp
using QNative;

// four projects with values 5, 4, 3, 6, and the team can do exactly two: which two?
string[] projects = { "Website", "App", "Training", "Shop" };
double[] value = { 5, 4, 3, 6 };
var cost = new List<(int, int, double)>();
for (int i = 0; i < 4; i++) cost.Add((i, i, -value[i] - 30));    // a project earns its value
for (int i = 0; i < 4; i++)
    for (int j = i + 1; j < 4; j++) cost.Add((i, j, 20));        // with -30 above: "exactly two"
var best = Quantum.Qaoa(cost);
Console.WriteLine(string.Join(", ", best.Chosen(projects)));     // Website, Shop

// three dice, from random numbers measured on qubits
Console.WriteLine(string.Join(" ", Quantum.Random(3).Select(r => 1 + (int)(6 * r))));
```

## The functions

| C# | QNative function | returns |
| --- | --- | --- |
| `Quantum.Counts(circuit, shots, backend)` | `QCOUNTS` | each outcome and its count |
| `Quantum.Counts(circuit, outcomes, shots, backend)` | `QCOUNTS` | a count for each outcome asked for |
| `Quantum.Random(count, backend)` | `QRAND` | numbers from 0 to 1 from measured qubits |
| `Quantum.Energy(hamiltonian, ansatz, parameters, shots, backend)` | `QENERGY` | the energy of the state the ansatz prepares |
| `Quantum.Energies(hamiltonian, ansatz, parameterRows, ...)` | `QENERGY` | an energy for each row of parameters |
| `Quantum.Vqe(hamiltonian, ansatz, start, backend, iterations)` | `QVQE` | the lowest energy and its parameters |
| `Quantum.Evolve(hamiltonian, observable, times, initial, accuracy, backend)` | `QEVOLVE` | the observable at each time |
| `Quantum.Qaoa(costRows, layers, shots, backend, iterations)` | `QAOA` | the bits with the lowest cost, `Ones`, `Chosen(items)` |
| `Quantum.Molecule(atoms, basis, charge, multiplicity, electrons, orbitals, mapping)` | `QMOLECULE` | a molecule from its atoms: `Hamiltonian`, `HartreeFockEnergy`, the active space, `Uccsd()` |
| `Quantum.Uccsd(electrons, orbitals, mapping, multiplicity)` | `QUCCSD` | the UCCSD ansatz for a molecule |
| `Quantum.Info(backend)` | `QNATIVE` | the version and the backend |
| `Quantum.Call(name, args...)` | any | the core's cells, as Excel and SQL get them |

Circuits, Hamiltonians and costs are written as in Excel and SQL:
[the language](https://docs.qnative.site/functions/language.html). `Quantum.Hamiltonian(terms)` makes a
Hamiltonian's text from `(pauli, coefficient)` pairs, for example from the rows of a database table. A call that
cannot run throws `QNativeException` with the reason.

The backend is the last argument of each function: `exact` (the default) and `simulator` run on this computer;
`ibm` and `qdmi` send the work to a quantum computer, set up in a `config.json` that the environment variable
`QARM_CONFIG` names ([configuration](https://docs.qnative.site/reference/configuration.html)).

Under `Quantum` there is also libqarm's lower-level API (`Quantag.Qarm.Runtime`): circuits as gate arrays,
dynamic circuits, VQE with gradients and samples.

## Systems

The package has libqarm for Windows x64, Linux x64 and ARM64, and macOS (Apple Silicon and Intel), for .NET 8 and
newer. On Linux it needs libcurl and libgomp (`apt install libcurl4 libgomp1`; most systems have them). libqarm
runs one call at a time; calls from several threads take turns.

## In this repository

| file | |
| --- | --- |
| `QNative.cs` | the QNative functions (namespace `QNative`) |
| `Qarm.cs` | libqarm's API (namespace `Quantag.Qarm`) |
| `package/QNative.csproj` | the NuGet package; `packaging/build_nuget.py` builds libqarm and packs it |
| `Program.cs`, `Qarm.Demo.csproj` | a demo of `Qarm.cs`: `dotnet run --project bindings/csharp` with `QARM_LIB` naming the library |

`tests/test_csharp.py` builds the package and uses it from a new project, as a user would.

QNative is licensed under the QNative License (the package's `LICENSE`).
