# QNative for MATLAB

Quantum functions for MATLAB and GNU Octave: find the lowest energy of a molecule from its atoms, solve yes/no
optimization problems with QAOA, evolve a quantum system in time, and run quantum circuits. They are the functions of
QNative's Excel add-in, PostgreSQL extension, .NET, Java, Rust and Go packages, with the same arguments and results,
on libqarm: a simulator of a quantum computer on this computer, or IBM Quantum hardware.

```matlab
addpath('qnative-matlab');                 % the unpacked zip
qnative.setup();                           % once in a session, before the other functions

[outcomes, n] = qnative.counts('h 0; cx 0 1', 1000)       % two entangled qubits: {'00'; '11'}, [507; 493]

m = qnative.molecule('H 0 0 0; H 0 0 0.735');             % hydrogen, STO-3G: 4 qubits, 15 terms
ansatz = qnative.uccsd(m.electrons, m.orbitals);
[energy, parameters] = qnative.vqe(m.hamiltonian, ansatz) % -1.137306 hartree
```

| MATLAB | QNative function | returns |
| --- | --- | --- |
| `qnative.molecule(geometry, options, charge, multiplicity, electrons, orbitals)` | `QMOLECULE` | a struct: `hamiltonian`, `qubits`, `terms`, `hartreeFockEnergy`, the active space |
| `qnative.uccsd(electrons, orbitals, mapping, multiplicity, excitations)` | `QUCCSD` | the UCCSD ansatz for a molecule |
| `[e, parameters] = qnative.vqe(hamiltonian, ansatz, start, backend, iterations)` | `QVQE` | the lowest energy and its parameters |
| `qnative.energy(hamiltonian, ansatz, parameters, shots, backend)` | `QENERGY` | the energy of the state the ansatz prepares; a column for a matrix of parameters |
| `qnative.evolve(hamiltonian, observable, times, initial, accuracy, backend)` | `QEVOLVE` | the observable at each time, in the shape of `times` |
| `qnative.qaoa(cost, layers, shots, backend, iterations)` | `QAOA` | a struct: `bits`, `x`, `ones`, `cost`, `share`, `mean` |
| `qnative.qec(code, distance, noise, rounds, shots)` | `QEC` | a struct: `rate`, `standardError` |
| `[outcomes, n] = qnative.counts(circuit, shots, backend)` | `QCOUNTS` | each outcome and its count |
| `n = qnative.counts(circuit, shots, backend, asked)` | `QCOUNTS` | a count for each outcome asked for |
| `qnative.random(rows, cols, backend)` | `QRAND` | numbers from 0 to 1 from measured qubits |
| `qnative.info(backend)` | `QNATIVE` | the version and the backend |
| `qnative.call(name, ...)` | any | the core's cells, as Excel and SQL get them |
| `qnative.setup(jar)`, `[package, runtime] = qnative.version()` | | loads the Java package; the versions |

An optional argument is left out with `[]`. `help qnative.vqe` has each function's arguments. A call that cannot run
is an error with the identifier `qnative:error` and the reason. The backends `exact` (the default) and `simulator`
run on this computer; `ibm` and `qdmi` send the work to a quantum computer, set up in a `config.json` that the
environment variable `QARM_CONFIG` names.

The functions are MATLAB code alone: nothing is compiled, and no MEX compiler is needed. They call QNative's Java
package (`qnative-java-<version>.jar` in this folder), which has libqarm for Windows x64, Linux x64 and ARM64, and
macOS. So MATLAB needs its Java: R2020a to R2026a have it; R2026b and newer need an OpenJDK (8 to 21) chosen with
`jenv`; `matlab -nojvm` has none. In MATLAB, `qnative.setup` clears global variables (adding a jar to the Java class
path does), so call it first.

Documentation: https://docs.qnative.site/runtimes/matlab.html. License: LICENSE.md (QNative License).
