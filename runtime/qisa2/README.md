# QISA 2.0 draft: the reference runtime

A runtime for the QISA 2.0 draft ([`docs/qisa2_draft.md`](../../docs/qisa2_draft.md)) in Python. It needs
numpy alone. It executes a text (entries R, M, O, W, IF and the standard vocabulary) on a state vector.

| File | Contents |
|---|---|
| `qisa2.py` | Entries, the text, validation, the vocabulary, two engines, `QAVAIL`, `QCAPS`, `QRUN`, `QMEAN`, `QMEAN_GRAD`, `QCOST`, `write_binary` |
| `tasks.py` | Tasks of MR(O) over `QRUN`: `sample`, `search`, `bv`, `mean` |
| `h6_text.py` | The H6 ground-state program of the MR(O) concept as one text of five words, and its run |
| `mro.py` | MR(O) to QISA 2.0: a program in the text form of MR(O) compiled into one text, and its run |
| `h6.mro`, `h6_data.py` | The same H6 program in the text form of MR(O), and its data from the host |
| `h6_hamiltonian.json` | The 918 Pauli terms of H6 (a chain of six atoms 2.5 Å apart, STO-3G, Jordan-Wigner) |

## A first text

```python
import qisa2 as q
from qisa2 import Entry, Text, W, STD, CTRL

ghz = Text(3, 3, [[
    Entry(W, STD, q.H, x=1),                    # H on qubit 0
    Entry(W, STD | CTRL, q.X, c=0, x=6),        # X on qubits 1 and 2 where qubit 0 is 1
    Entry(W, STD, q.READ, x=7, p=0),            # read the three qubits into bits 0..2
]])
print(q.QRUN(ghz, shots=10, seed=1)[0])         # 0 and 7
```

## A program in MR(O)

```python
import mro
p = mro.compile("""
    qubits x 4
    O = lift(f, bits = 4)
    r = grover(O, 3)
    if O(r): found = 1
""", {"f": lambda v: int(v == 11)})
print(p.run(shots=5, seed=1))                   # {'r': 11, 'found': 1}, ...
print(p.text.entries(), "entries")
```

`mro.compile` takes the text form of the language specification at mrolang.org: letters R and M with crowns
by symbols, targets or sites, the syllables and words of the vocabulary, `inv`, `ctrl`, powers, `for`, `if`,
named words, Seals lifted from functions of the host, and phrases `grover`, `qpe`, `amplify`. A letter stays a
letter and a word of the vocabulary becomes the vocabulary word of QISA 2.0 with the same expansion.
`python3 mro.py h6.mro --data h6_data.py` compiles the H6 program: 21 qubits, 5 words, 943 entries.

## Two engines

`letters` is the meaning: every word, control, power and oracle expands into the letters R(P, t) and M(P),
and each letter acts on the state. `fast` gives the same action the way a runtime would: an oracle from its
table, `ZERO_MARK`, `MCZ` and `MCX` as sign flips and exchanges, a local word on up to 12 qubits as a matrix
with its powers. The two agree to 1e-10, phase included.

## The H6 text

`python3 h6_text.py` runs the ground-state program of a chain of six hydrogen atoms: phase estimation of
exp(-i tau H), an oracle that marks the energies below a cut, and one round of amplification. 21 qubits,
933 entries; about five minutes and 3 GB.

## Limits of this version

`QMEAN` is exact. A function is lifted by its values, up to 24 bits. `QCOST` counts the normative form,
where `ZERO_MARK` on n qubits is 2^n letters. The runtime takes texts as objects; the packet level of the
draft belongs to a runtime that executes programs.
