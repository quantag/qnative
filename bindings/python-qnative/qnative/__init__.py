# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""QNative for Python: quantum functions with nothing else to install.

    import qnative
    qnative.counts("h 0; cx 0 1", 1000)                      # {'00': 507, '11': 493}
    h2 = qnative.molecule("H 0 0 0; H 0 0 0.735")
    qnative.vqe(h2.hamiltonian, h2.uccsd()).energy           # -1.137306 (Hartree)
    qnative.qaoa([(0, 1, 2), (0, 0, -1), (1, 1, -1)]).bits   # the bits with the lowest cost

They are the functions of QNative's Excel add-in, PostgreSQL extension, C#, Java, Rust and Go packages, with the same
arguments and results. Circuits, Hamiltonians and costs are written as on
https://docs.qnative.site/functions/language.html. Each function takes backend=: "exact" (the default) and
"simulator" run on this computer; "ibm", "dwave" and "qdmi" send the work to a quantum computer, set up in the
config.json that the environment variable QARM_CONFIG names. A call that cannot run raises QNativeError with the
reason. Calls from several threads take turns.

qnative.libqarm is the layer below: circuits as gate lists, dynamic circuits, VQE with gradients, oracles."""
from collections import namedtuple

from ._core import FUNCTIONS, QNativeError, call, library_file, runtime
from ._version import __version__

__all__ = ["search", "minimum", "count", "period", "mean", "collision", "simon", "bv", "counts", "counts_of", "energy", "energies", "vqe", "evolve", "qaoa", "anneal", "qec", "molecule", "uccsd",
           "random", "info", "call", "hamiltonian", "runtime", "library_file", "QNativeError", "Molecule",
           "VQEResult", "CostResult", "QECResult", "FUNCTIONS", "__version__"]

VQEResult = namedtuple("VQEResult", "energy parameters")
VQEResult.__doc__ = "The lowest energy VQE found, and the parameters p0, p1, ... that give it."
QECResult = namedtuple("QECResult", "rate standard_error")
QECResult.__doc__ = "How often a logical qubit still came out wrong after correction, and that rate's standard error."


class CostResult(namedtuple("CostResult", "bits cost share mean")):
    """What qaoa and anneal found: the bits with the lowest cost (bit 0 is the last character: "1001" is bits 0 and
    3), their cost, their share of the shots (0 to 1), and the mean cost of all the shots."""
    __slots__ = ()

    @property
    def ones(self):
        """The numbers of the bits that are 1, from bit 0 up."""
        return [i for i, b in enumerate(reversed(self.bits)) if b == "1"]

    def chosen(self, items):
        """The items whose bits are 1, for a cost whose bit i is items[i]."""
        items = list(items)
        return [items[i] for i in self.ones if i < len(items)]


class Molecule(namedtuple("Molecule", "hamiltonian electrons orbitals qubits terms hartree_fock nuclear_repulsion "
                                      "mapping multiplicity")):
    """A molecule on qubits (qnative.molecule): its Hamiltonian for vqe, energy and evolve (in Hartree, the nuclear
    repulsion included), the active electrons and orbitals, and the Hartree-Fock energy to compare with."""
    __slots__ = ()

    def uccsd(self, excitations=None):
        """The UCCSD ansatz for this molecule: qnative.vqe(m.hamiltonian, m.uccsd())."""
        return uccsd(self.electrons, self.orbitals, mapping=self.mapping, multiplicity=self.multiplicity,
                     excitations=excitations)


def _number(x):
    x = float(x)
    return str(int(x)) if x == int(x) and abs(x) < 1e15 else repr(x)


def _float(c, what):
    if isinstance(c, float):
        return c
    if c is None:
        return float("nan")
    try:
        return float(c)
    except ValueError:
        raise QNativeError(f"{what}: not a number: {c}") from None


def _text(c):
    return "" if c is None else _number(c) if isinstance(c, float) else c


def _column(r, what):
    return [_float(row[0] if row else None, what) for row in r]


def info(backend=None):
    """QNATIVE: the version, the backend and the config file in use; with backend, what that backend is and whether
    it can run."""
    r = call("QNATIVE", backend)
    return _text(r[0][0]) if r and r[0] else ""


def random(count=1, backend=None):
    """QRAND: count random numbers from 0 to 1 from measured qubits (at most 4096 in one call)."""
    return _column(call("QRAND", count, 1, backend), "QRAND")


def _f(f):
    return f if isinstance(f, str) else [[v] for v in f]


def search(f, bits=None):
    """QSEARCH: Grover's search, an x with f(x) true. f is a formula in x, such as "x = 5" (then bits: x from 0 to
    2^bits - 1), or the values f(0), f(1), ... The answer is checked on f."""
    return int(_float(call("QSEARCH", _f(f), bits)[0][0], "QSEARCH"))


def minimum(f, bits=None):
    """QMIN: the x with the least f(x), and f(x) (Durr-Hoyer). f as for search, such as "(x - 11)^2"."""
    r = call("QMIN", _f(f), bits)[0]
    return int(_float(r[0], "QMIN")), _float(r[1], "QMIN")


def count(f, bits=None):
    """QCOUNT: quantum counting, about how many x have f(x) true, and the error bound."""
    r = call("QCOUNT", _f(f), bits)[0]
    return int(_float(r[0], "QCOUNT")), _float(r[1], "QCOUNT")


def period(f, bits=None):
    """QPERIOD: the least r with f(x + r) = f(x) (the quantum part of Shor's algorithm), such as "7^x mod 15"."""
    return int(_float(call("QPERIOD", _f(f), bits)[0][0], "QPERIOD"))


def mean(g, bits=None, k=None):
    """QAMPEST: the mean of g(x) over all x by amplitude estimation, and its error bound, such as "x mod 10"."""
    r = call("QAMPEST", _f(g), bits, k)[0]
    return _float(r[0], "QAMPEST"), _float(r[1], "QAMPEST")


def collision(f, bits=None):
    """QCOLLISION: two different x with the same f(x) (Brassard-Hoyer-Tapp), such as "x*x mod 17"."""
    r = call("QCOLLISION", _f(f), bits)[0]
    return int(_float(r[0], "QCOLLISION")), int(_float(r[1], "QCOLLISION"))


def simon(f, bits=None):
    """QSIMON: the hidden shift s with f(x) = f(x xor s) for every x (Simon), such as "min(x, x xor 6)"."""
    return int(_float(call("QSIMON", _f(f), bits)[0][0], "QSIMON"))


def bv(f, bits=None):
    """QBV: the hidden string s with f(x) = s.x mod 2 (Bernstein-Vazirani), such as "popcount(x & 5) mod 2"."""
    return int(_float(call("QBV", _f(f), bits)[0][0], "QBV"))


def counts(circuit, shots=None, backend=None, oracle=None):
    """QCOUNTS: runs a circuit shots times (1000): a dict of each outcome (qubit 0 last) and how often it came.
    oracle: the table f(0), f(1), ... of the circuit's oracle and phase lines."""
    r = call("QCOUNTS", circuit, shots, backend, None, oracle)
    return {_text(row[0]): int(_float(row[1], "QCOUNTS")) for row in r if len(row) >= 2 and _text(row[0])}


def counts_of(circuit, outcomes, shots=None, backend=None, oracle=None):
    """QCOUNTS with the outcomes asked for: a count for each, in their order (0 if it never came)."""
    r = call("QCOUNTS", circuit, shots, backend, [[o] for o in outcomes], oracle)
    return [int(x) for x in _column(r, "QCOUNTS")]


def energy(hamiltonian, ansatz, parameters=None, shots=None, backend=None):
    """QENERGY: the exact energy of a Hamiltonian in the state an ansatz prepares with the parameters; with shots,
    estimated from that many measurements on the backend."""
    p = list(parameters) if parameters is not None else None
    r = call("QENERGY", hamiltonian, ansatz, p or None, shots, backend)
    return _float(r[0][0] if r and r[0] else None, "QENERGY")


def energies(hamiltonian, ansatz, parameters, shots=None, backend=None):
    """QENERGY for each row of parameters: a list with one energy for each."""
    return _column(call("QENERGY", hamiltonian, ansatz, [list(p) for p in parameters], shots, backend), "QENERGY")


def vqe(hamiltonian, ansatz, start=None, backend=None, iterations=None):
    """QVQE: the lowest energy of a Hamiltonian over the ansatz's parameters, and those parameters."""
    s = list(start) if start is not None else None
    r = call("QVQE", hamiltonian, ansatz, s or None, backend, iterations)
    if not r or not r[0]:
        raise QNativeError("QVQE: no result")
    return VQEResult(_float(r[0][0], "QVQE"), [c for c in r[0][1:] if isinstance(c, float)])


def evolve(hamiltonian, observable, times, initial=None, accuracy=None, backend=None):
    """QEVOLVE: the observable's value at each time, from |0...0> (or the basis state initial: bits, qubit 0 last)."""
    times = list(times)
    r = call("QEVOLVE", hamiltonian, observable, times, initial, accuracy, backend)
    if not r:
        raise QNativeError("QEVOLVE: no result")
    return [_float(c, "QEVOLVE") for c in r[0][:len(times)]]


def _cost(cost):
    return cost if isinstance(cost, str) else [list(t) for t in cost]


def _cost_result(r, what):
    if not r or len(r[0]) < 4:
        raise QNativeError(f"{what}: no result")
    return CostResult(_text(r[0][0]), *(_float(c, what) for c in r[0][1:4]))


def qaoa(cost, layers=None, shots=None, backend=None, iterations=None):
    """QAOA: the bits x0, x1, ... that make a cost smallest. The cost is rows (i, j, w): w is added when bits i and j
    are both 1 (with i == j: when bit i is 1); or text, "0 1 2; 0 -1; 1 -1"."""
    return _cost_result(call("QAOA", _cost(cost), layers, shots, backend, iterations), "QAOA")


def anneal(cost, reads=None, backend=None):
    """QANNEAL: qaoa's cost by annealing: simulated on this computer, or on a D-Wave annealer with backend="dwave"."""
    return _cost_result(call("QANNEAL", _cost(cost), reads, backend), "QANNEAL")


def qec(code, distance, noise, rounds=None, shots=None):
    """QEC: keeps a logical qubit in a code ("repetition", distance 2 to 12, or "surface", distance 3) for rounds of
    stabilizer measurements (the default: the distance) on the simulator with noise (a physical error rate such as
    0.01, or "p2=0.01 readout=0.02"), corrects it, and gives how often it still came out wrong."""
    r = call("QEC", code, distance, rounds, noise if isinstance(noise, str) else _number(noise), shots)
    if not r or len(r[0]) < 2:
        raise QNativeError("QEC: no result")
    return QECResult(_float(r[0][0], "QEC"), _float(r[0][1], "QEC"))


def molecule(atoms, basis=None, mapping=None, charge=None, multiplicity=None, active=None, bohr=False,
             frozen_core=False):
    """QMOLECULE: a molecule's Hamiltonian on qubits from its atoms, for vqe, energy and evolve. atoms: rows
    (element, x, y, z) in Angstrom, or text "H 0 0 0; H 0 0 0.735". basis: "sto-3g" (the default) or "6-31g";
    mapping: "jordan-wigner" (the default), "parity" or "bravyi-kitaev"; active: (electrons, orbitals), the default
    is all; bohr: the coordinates are in Bohr; frozen_core: the atoms' inner shells stay out of the active space."""
    geometry = atoms if isinstance(atoms, str) else [list(a) for a in atoms]
    words = [w for w in (basis, mapping) if w]
    if bohr:
        words.append("bohr")
    if frozen_core:
        words.append("frozen-core")
    electrons, orbitals = active if active else (None, None)

    def ask(words):
        return call("QMOLECULE", geometry, " ".join(words) or None, charge, multiplicity, electrons, orbitals)

    h = ask(words)
    facts = {_text(row[0]): row[1] for row in ask(words + ["info"]) if len(row) >= 2}

    def fact(name):
        if name not in facts:
            raise QNativeError(f"QMOLECULE: no {name}")
        return _float(facts[name], "QMOLECULE")

    terms = [f"{_text(row[0])} {_float(row[1], 'QMOLECULE')!r}" for row in h]
    return Molecule(hamiltonian="; ".join(terms), terms=len(terms), electrons=int(fact("active electrons")),
                    orbitals=int(fact("active orbitals")), qubits=int(fact("qubits")),
                    hartree_fock=fact("Hartree-Fock energy"), nuclear_repulsion=fact("nuclear repulsion"),
                    mapping=mapping or "jordan-wigner",
                    multiplicity=multiplicity if multiplicity is not None else 1 + int(fact("electrons")) % 2)


def uccsd(electrons, orbitals, mapping=None, multiplicity=None, excitations=None):
    """QUCCSD: the UCCSD ansatz for a molecule's active electrons and orbitals, for vqe and energy. mapping: the
    Hamiltonian's; excitations: "sd" (the default), "s" or "d"."""
    r = call("QUCCSD", electrons, orbitals, mapping, multiplicity, excitations)
    return "; ".join(_text(row[0]) for row in r if row)


def hamiltonian(terms):
    """A Hamiltonian from its terms (Pauli string, coefficient), as the functions take it: "ZZ -1; XI 0.5"."""
    return "; ".join(f"{p} {_number(c)}" for p, c in terms)
