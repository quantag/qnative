# qnative

Quantum functions for Rust: run quantum circuits, find the lowest energy of a molecule with VQE, evolve a quantum
system in time, and solve yes/no optimization problems with QAOA. They are the functions of QNative's Excel add-in,
PostgreSQL extension, C# and Java packages, with the same arguments and results, on libqarm: an exact simulator of
a quantum computer on this computer, or IBM Quantum hardware.

```
cargo add qnative
```

```rust
// four projects with values 5, 4, 3, 6, and the team can do exactly two: which two?
let projects = ["Website", "App", "Training", "Shop"];
let value = [5.0, 4.0, 3.0, 6.0];
let mut cost = Vec::new();
for i in 0..4 {
    cost.push((i, i, -value[i] - 30.0));                   // a project earns its value
    for j in i + 1..4 {
        cost.push((i, j, 20.0));                           // with -30 above: "exactly two"
    }
}
let best = qnative::qaoa(&cost)?;
println!("{:?}", best.chosen(&projects));                  // ["Website", "Shop"]

println!("{:?}", qnative::counts("h 0; cx 0 1", 1000)?);   // {"00": 507, "11": 493}
```

| Rust | QNative function | returns |
| --- | --- | --- |
| `counts(circuit, shots)`, `counts_with(circuit, &options)` | `QCOUNTS` | each outcome and its count |
| `counts_of(circuit, outcomes, shots)` | `QCOUNTS` | a count for each outcome asked for |
| `random(count)` | `QRAND` | numbers from 0 to 1 from measured qubits |
| `energy(hamiltonian, ansatz, parameters)` | `QENERGY` | the energy of the state the ansatz prepares |
| `energies(hamiltonian, ansatz, rows)` | `QENERGY` | an energy for each row of parameters |
| `vqe(hamiltonian, ansatz)` | `QVQE` | the lowest energy and its parameters |
| `evolve(hamiltonian, observable, times)` | `QEVOLVE` | the observable at each time |
| `qaoa(cost_rows)`, `qaoa_text(cost)` | `QAOA` | the bits with the lowest cost, `ones()`, `chosen(items)` |
| `molecule(atoms)`, `molecule_with(atoms, &options)` | `QMOLECULE` | a molecule from its atoms: `hamiltonian`, `hartree_fock`, the active space, `uccsd()` |
| `uccsd(electrons, orbitals)` | `QUCCSD` | the UCCSD ansatz for a molecule |
| `info()` | `QNATIVE` | the version and the backend |
| `call(name, args)` | any | the core's cells, as Excel and SQL get them |

Each function has a `_with` form that takes `Options`: `Options::new().backend("simulator").shots(500)`. The backend
`exact` (the default) and `simulator` run on this computer; `ibm` and `qdmi` send the work to a quantum computer, set
up in a `config.json` that the environment variable `QARM_CONFIG` names. A call that cannot run returns
`Err(qnative::Error)` with the reason.

The crate has libqarm for Windows x64, Linux x64 and ARM64, and macOS (Apple Silicon and Intel); a program carries
the one for its target and needs nothing else (on Linux: libcurl and libgomp, which most systems have). The
environment variable `QNATIVE_LIBRARY` names another library to load instead.

Documentation: https://docs.qnative.site/runtimes/rust.html. QNative is licensed under the QNative Evaluation
License (the file `LICENSE`).
