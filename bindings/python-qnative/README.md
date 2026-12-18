# qnative for Python

Quantum functions for Python, with nothing else to install: solve yes/no optimization problems with QAOA, find the
lowest energy of a molecule from its atoms, evolve a quantum system in time, and run quantum circuits. They are the
functions of QNative's Excel add-in, PostgreSQL extension, C#, Java, Rust and Go packages, with the same arguments
and results, on libqarm: an exact simulator of a quantum computer on this computer, or IBM Quantum hardware.

```
pip install qnative
```

```python
import qnative

qnative.counts("h 0; cx 0 1", 1000)            # {'00': 507, '11': 493}: a Bell pair, measured 1000 times

# four projects with values 5, 4, 3, 6, and the team can do exactly two: which two?
projects = ["Website", "App", "Training", "Shop"]
value = [5, 4, 3, 6]
cost = [(i, i, -value[i] - 30) for i in range(4)]                        # a project earns its value
cost += [(i, j, 20) for i in range(4) for j in range(i + 1, 4)]          # with -30 above: "exactly two"
qnative.qaoa(cost).chosen(projects)            # ['Website', 'Shop']

# a molecule needs only its atoms
water = qnative.molecule("O 0 0 0.1173; H 0 0.7572 -0.4692; H 0 -0.7572 -0.4692", active=(4, 4))   # 8 qubits
qnative.vqe(water.hamiltonian, water.uccsd()).energy      # -74.970454 Ha; water.hartree_fock: -74.963023
```

| Python | QNative function | returns |
| --- | --- | --- |
| `qaoa(cost)` | `QAOA` | the bits with the lowest cost: `bits`, `cost`, `share`, `mean`, `ones`, `chosen(items)` |
| `anneal(cost)` | `QANNEAL` | the same, by annealing |
| `molecule(atoms)` | `QMOLECULE` | a molecule from its atoms: `hamiltonian`, `hartree_fock`, the active space, `uccsd()` |
| `uccsd(electrons, orbitals)` | `QUCCSD` | the UCCSD ansatz for a molecule |
| `vqe(hamiltonian, ansatz)` | `QVQE` | the lowest `energy` and its `parameters` |
| `energy(hamiltonian, ansatz, parameters)` | `QENERGY` | the energy of the state the ansatz prepares |
| `energies(hamiltonian, ansatz, rows)` | `QENERGY` | an energy for each row of parameters |
| `evolve(hamiltonian, observable, times)` | `QEVOLVE` | the observable at each time |
| `qec(code, distance, noise)` | `QEC` | `rate` and `standard_error`: how often a logical qubit still came out wrong |
| `random(count)` | `QRAND` | numbers from 0 to 1 from measured qubits |
| `counts(circuit, shots)` | `QCOUNTS` | each outcome and its count (a dict) |
| `counts_of(circuit, outcomes, shots)` | `QCOUNTS` | a count for each outcome asked for |
| `info()` | `QNATIVE` | the version and the backend |
| `call(name, *args)` | any | the rows of cells, as Excel and SQL get them |

The optional arguments are keywords: `qnative.counts(circuit, 500, backend="simulator")`,
`qnative.qaoa(cost, layers=3, shots=2000)`, `qnative.molecule(atoms, mapping="parity", basis="6-31g")`. The backends
`exact` (the default) and `simulator` run on this computer; `ibm`, `dwave` and `qdmi` send the work to a quantum
computer, set up in a `config.json` that the environment variable `QARM_CONFIG` names. A call that cannot run raises
`qnative.QNativeError` with the reason. Calls from several threads take turns.

`qnative.libqarm` is the layer below: circuits as gate lists, dynamic circuits with mid-circuit measurements, VQE
with gradients, and oracles.

The package has no dependencies: no NumPy, no Qiskit. It is Python code (any Python from 3.8) with libqarm for its
system: Windows x64, Linux x64 and ARM64 (glibc), and macOS (Apple Silicon and Intel). On Linux and macOS the `ibm`
and `dwave` backends use the system's libcurl (`apt install libcurl4`), which most systems have; everything else
runs without it. The environment variable `QNATIVE_LIBRARY` names another library file to load instead.

Documentation: https://docs.qnative.site/runtimes/python.html. QNative is licensed under the QNative License (the
file `LICENSE`): free for personal use, teaching, non-commercial research and a 90-day evaluation by companies. The
Python code of this package is under the Apache License 2.0.
