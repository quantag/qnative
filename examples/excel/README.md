# Excel: use-case and algorithm workbooks

`QNative-usecases.xlsx` answers six business questions with the `QAOA` function of the Excel add-in
([bindings/excel](../../bindings/excel/README.md)):

| sheet | the question | bits |
| --- | --- | --- |
| Portfolio | finance: which three of eight assets to hold, from two years of monthly returns | 8 |
| Route | logistics: the shortest round from a depot through four stops | 16 |
| Loading | logistics: ten consignments on two vans, the loads as equal as they can be | 10 |
| Depots | supply chain: which depot sites to open, so that every customer area has one, at the lowest cost | 8 |
| Timetable | planning: ten courses on two days, so that few people have two courses on one day | 10 |
| Power | energy: which units to run to meet the demand at the lowest cost | 10 |
| Recipes | how wishes become rows of a cost table, for a problem of your own | |

Each sheet has its data in yellow cells, the cost table (bit i, bit j, cost w) that ordinary formulas compute from
the data, the `QAOA` formula on that table, the decision its bits mean, and every choice with its cost to check
`QAOA` against. The data are samples, invented for the workbook.

To use it: load `qnative.xll` in 64-bit Excel on Windows
([how](https://docs.qnative.site/runtimes/excel.html)), open the workbook and press Ctrl+Alt+F9. Without
the add-in the cells of `QAOA` show `#NAME?`.

The sheets show how a question becomes a cost that a quantum computer can work on. Problems of this size are
solved faster, and with certainty, by trying every choice, as the sheets themselves do for the check.

`bindings/excel/make_usecases.py` writes the workbook, and `tests/test_excel_usecases.py` checks it.

## The chemistry workbook

`QNative-chemistry.xlsx` is for chemists, with the functions `QMOLECULE`, `QUCCSD`, `QVQE` and `QENERGY`:

| sheet | what it has |
| --- | --- |
| Molecule | a molecule from its atoms (water as written): Hartree-Fock, the energy by VQE with UCCSD, and the number of electrons, the spin and the dipole moment of both states |
| Curve | lithium hydride at ten distances: Hartree-Fock, VQE and PySCF's CASCI energy, as a chart |
| FCIDUMP | a molecule that another program computed, in a basis set of its choice: the FCIDUMP file pasted into a column (water in cc-pVDZ from PySCF as written), its energy by VQE |

Every result is next to PySCF's number for the sheet as written. Everything is computed on this computer, exactly;
no cell names a device. Molecules of this size are solved by classical programs in less than a second: the workbook
shows the method, not a quantum advantage.

`bindings/excel/make_chemistry.py` writes the workbook, and `tests/test_excel_chemistry.py` checks it: every
formula of the add-in with the workbook's cells against PySCF's numbers, and the ordinary formulas with LibreOffice.

## The hardware workbook

`QNative-ibm-hardware.xlsx` is a run on an IBM quantum computer to publish, with the jobs' numbers in the workbook:

| sheet | what it has |
| --- | --- |
| GHZ | a ladder of GHZ states on 5, 10, 20, 50 and 100 qubits: the share of shots with all qubits equal and the X parity, each rung a job switched on by its own Backend cell |
| Ising | a chain of 64 spins after a quench, one `QEVOLVE` formula of four Trotter steps (`"steps 4 shots 2000"`, readout correction), next to the exact curve, the steps without noise and the exact chain of 16 spins |
| Jobs | `=QNATIVE("jobs")`: when each job was sent, its number and device; cells for the day, the plan and the quantum time used |
| GHZ raw, GHZ circuits, Ising data | every outcome with its count, the gates, the Hamiltonian and the steps |

As written it sends nothing: the device runs are `off` until their Backend cell says `ibm`. All of it is 11 jobs,
estimated at half a minute of quantum time (IBM's free Open Plan has 10 minutes in 28 days). Results on `exact` are
computed on this computer; only those with the backend `ibm` are measured on hardware. The circuits can be simulated
on a laptop: they show that the path from a cell to a device works and how noise grows, not a quantum advantage.

`bindings/excel/make_hardware.py` writes the workbook, and `tests/test_excel_hardware.py` checks it: every formula
through the add-in against a mock of IBM's API, and the ordinary formulas with LibreOffice.

## The algorithm workbooks

`algorithms/` holds six workbooks to learn quantum algorithms by running them, a lesson sheet per algorithm:

| workbook | sheets |
| --- | --- |
| `QNative-fundamental-algorithms.xlsx` | QFT, phase estimation, Shor, breaking a tiny RSA key, Deutsch-Jozsa, Bernstein-Vazirani, Simon, Grover, amplitude amplification, amplitude estimation, quantum walk |
| `QNative-optimization-algorithms.xlsx` | QAOA, VQE, variational algorithms, annealing, adiabatic computing, minimum finding, interior-point methods, SDP, applications |
| `QNative-quantum-machine-learning.xlsx` | kernel estimation, QSVM, QKNN, clustering, VQC, QNN, QGAN, Boltzmann machine, QPCA, linear regression |
| `QNative-numerical-algorithms.xlsx` | HHL, quantum linear solvers, QSP, QSVT, quantum Monte Carlo, mean estimation, quantum counting, arithmetic, differential equations |
| `QNative-simulation-and-chemistry.xlsx` | VQE for H2, Trotter-Suzuki, qubitization, QITE, quantum Metropolis, ADAPT-VQE, qEOM, quantum Krylov |
| `QNative-finance.xlsx` | option pricing by IQAE, Monte Carlo integration, portfolio optimization, VaR and CVaR, Bayesian inference |

Each sheet explains what the algorithm is for and the idea in plain words, has inputs in yellow cells and
results in green ones next to the classical answer, things to try, and the circuit at the right, built by
ordinary formulas and run by the add-in. The Start sheet of each workbook lists the lessons and an order to read
them.

`bindings/excel/make_algorithms.py` writes the workbooks (`bindings/excel/algorithms/` has a module for each),
and `tests/test_excel_algorithms.py` checks them: each add-in formula against a model of the circuit, and every
ordinary formula with LibreOffice. The H2 Hamiltonians of the chemistry workbook come from PySCF
(`bindings/excel/algorithms/make_molecules.py` writes `molecules.json`).
