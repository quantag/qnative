# qnative for Go

Quantum functions for Go: solve yes/no optimization problems with QAOA, find the lowest energy of a molecule from
its atoms, evolve a quantum system in time, and run quantum circuits. They are the functions of QNative's Excel
add-in, PostgreSQL extension, C#, Java and Rust packages, with the same arguments and results, on libqarm: an exact
simulator of a quantum computer on this computer, or IBM Quantum hardware.

```
go get github.com/quantag/qnative-go
```

```go
import "github.com/quantag/qnative-go"

// four projects with values 5, 4, 3, 6, and the team can do exactly two: which two?
projects := []string{"Website", "App", "Training", "Shop"}
value := []float64{5, 4, 3, 6}
var cost []qnative.Term
for i := range projects {
	cost = append(cost, qnative.Term{I: i, J: i, W: -value[i] - 30}) // a project earns its value
	for j := i + 1; j < len(projects); j++ {
		cost = append(cost, qnative.Term{I: i, J: j, W: 20}) // with -30 above: "exactly two"
	}
}
best, err := qnative.QAOA(cost)
fmt.Println(qnative.Chosen(best, projects)) // [Website Shop]
```

| Go | QNative function | returns |
| --- | --- | --- |
| `QAOA(cost)`, `QAOAText(cost)` | `QAOA` | the bits with the lowest cost; `Ones()`, `Chosen(result, items)` |
| `NewMolecule(atoms, options...)` | `QMOLECULE` | a molecule from its atoms: `Hamiltonian`, `HartreeFock`, the active space, `UCCSD()` |
| `UCCSD(electrons, orbitals)` | `QUCCSD` | the UCCSD ansatz for a molecule |
| `VQE(hamiltonian, ansatz)` | `QVQE` | the lowest energy and its parameters |
| `Energy(hamiltonian, ansatz, parameters)` | `QENERGY` | the energy of the state the ansatz prepares |
| `Energies(hamiltonian, ansatz, rows)` | `QENERGY` | an energy for each row of parameters |
| `Evolve(hamiltonian, observable, times)` | `QEVOLVE` | the observable at each time |
| `QEC(code, distance, noise)` | `QEC` | how often a logical qubit still comes out wrong |
| `Random(count)` | `QRAND` | numbers from 0 to 1 from measured qubits |
| `Counts(circuit, shots)` | `QCOUNTS` | each outcome and its count |
| `CountsOf(circuit, outcomes, shots)` | `QCOUNTS` | a count for each outcome asked for |
| `Info()` | `QNATIVE` | the version and the backend |
| `Call(name, args...)` | any | the core's cells, as Excel and SQL get them |

Each function takes options at the end: `qnative.Counts(circuit, 500, qnative.Backend("simulator"))`. The backend
`exact` (the default) and `simulator` run on this computer; `ibm` and `qdmi` send the work to a quantum computer, set
up in a `config.json` that the environment variable `QARM_CONFIG` names. A call that cannot run returns a
`*qnative.Error` with the reason. libqarm runs one call at a time; calls from several goroutines take turns.

The module has libqarm for Windows x64, Linux x64 and ARM64, and macOS (Apple Silicon and Intel), and loads it with
no cgo: a program builds with `CGO_ENABLED=0`, needs no C compiler, carries the library for its system and needs
nothing else (on Linux: libcurl and libgomp, which most systems have). The environment variable `QNATIVE_LIBRARY`
names another library to load instead.

Documentation: https://docs.qnative.site/runtimes/go.html. QNative is licensed under the QNative License
(the file `LICENSE`).
