# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""The tasks of the course workbooks (make_course.py): for each module of edu.qnative.site, a sheet for each lesson.

A task is a dict: kind, text (what the student reads), answer (the teacher's), note (the teacher's explanation).
Kinds:
  number       one number; tol is the tolerance (0: exact); run: an experiment of the add-in beside it
  cells        numbers in a grid of cells: answer is a list of rows; a text such as "=1/SQRT(2)" is a formula
  product      a matrix the student computes with a formula from the cells of the task before
  text_answer  a word or a bit string; wrong is a wrong one
  choice       one of options; or, with states, yes or no for each state of a table of amplitudes
  open         free text, checked by the teacher
  experiment   a formula of the add-in with fixed arguments, nothing to check
  addin        the student's cells as arguments of a formula of the add-in, its result checked against expect
  circuit      a circuit in cells, run by QCOUNTS for each of checks: the gates pre before it and post after it,
               and want: the share of each outcome (x in an outcome is either bit). gates: the gates allowed.
In a circuit, a row is (gate, qubit, qubit or angle, qubit); outcomes are written with qubit 0 last."""

R2 = "=1/SQRT(2)"
M2 = "=-1/SQRT(2)"
YESNO = ("yes", "no")
# the one-qubit Hamiltonian of H2 at 0.735 Å from lesson 7.3 (the 4-qubit one reduced by symmetry)
H2 = "I -0.32112415; Z 0.79587485; X 0.1809312"
OUTS2 = ("00", "01", "10", "11")


def c(answer, wrong, checks, text, note, **kw):
    return dict(kind="circuit", answer=answer, wrong=wrong, checks=checks, text=text, note=note, **kw)


def num(text, answer, note, tol=0, **kw):
    return dict(kind="number", text=text, answer=answer, note=note, tol=tol, **kw)


def pick(text, options, answer, note):
    return dict(kind="choice", text=text, options=options, answer=answer, note=note)


def word(text, answer, wrong, note):
    return dict(kind="text_answer", text=text, answer=answer, wrong=wrong, note=note)


def grid(text, answer, note, **kw):
    return dict(kind="cells", text=text, answer=answer, note=note, **kw)


def run(fn, *args, shape=(1, 1), heads=()):
    return dict(call=(fn, list(args)), shape=shape, heads=heads)


def counts(circuit, backend="exact"):
    """an experiment: the counts of the four outcomes of a 2-qubit circuit"""
    return run("QCOUNTS", circuit, 1000, backend, shape=(4, 1), heads=OUTS2)


M1 = [
    ("1.1 Complex numbers", "complex-numbers", "Complex numbers", [
        num("Compute (2 + i)(2 − i). In Excel: =IMPRODUCT(\"2+i\",\"2-i\").", 5,
            "A number times its conjugate is |z|², here 2² + 1² = 5."),
        grid("What are the size and the phase (in radians) of 1 + i? Excel has IMABS and IMARGUMENT.",
             [["=SQRT(2)", "=PI()/4"]], "1 + i = √2 e^(iπ/4).", heads=("size", "phase")),
        num("An amplitude is (1 + i)/2. What is the probability of that outcome?", 0.5,
            "|z|² = (1² + 1²)/4 = 1/2.", tol=0.001),
        word("What is (e^(iπ/4))²? Write it as a number such as 1, -1, i or -i.", "i", "1",
             "e^(iπ/2) = i. This is why two T gates make an S gate."),
    ]),
    ("1.2 Vectors", "vectors", "Vectors and Dirac notation", [
        pick("Is (3/5)|0⟩ + (4i/5)|1⟩ normalized?", YESNO, "yes", "(3/5)² + |4i/5|² = 9/25 + 16/25 = 1."),
        grid("Normalize |0⟩ + 2|1⟩: give its two amplitudes.", [["=1/SQRT(5)", "=2/SQRT(5)"]],
             "The squared length is 1 + 4 = 5, so divide by √5.", heads=("amplitude of |0⟩", "of |1⟩")),
        num("Compute ⟨ψ|φ⟩ for |ψ⟩ = (|0⟩ + i|1⟩)/√2 and |φ⟩ = (|0⟩ − i|1⟩)/√2.", 0,
            "(1 + (−i)(−i))/2 = (1 − 1)/2 = 0: they are orthogonal. Do not forget to conjugate the bra.", tol=0.001),
        c([("x", 0), ("h", 0)], [("h", 0)],
          [dict(want={"0": 0.5, "1": 0.5}), dict(post=[("h", 0)], want={"1": 1})],
          "Prepare |−⟩ = (|0⟩ − |1⟩)/√2 on qubit 0. The check measures it as it is, and after one more h.",
          "H|1⟩ = |−⟩. Measured directly, |+⟩ and |−⟩ look the same; one more H tells them apart.", qubits=1),
    ]),
    ("1.3 Matrices", "matrices", "Matrices as transformations", [
        grid("Compute H|1⟩ for H = 1/√2 (1 1; 1 −1): the two amplitudes, top to bottom.", [[R2], [M2]],
             "The second column of H: (1, −1)/√2 = |−⟩.", label="H|1⟩"),
        grid("Write the matrix Z = (1 0; 0 −1) times X = (0 1; 1 0), that is ZX.", [[0, 1], [-1, 0]],
             "ZX = (0 1; −1 0). It is iY: X then Z gives Y up to a phase.", label="ZX"),
        dict(kind="product", label="(ZX)(ZX)", formula="=MMULT({m},{m})", answer=[[-1, 0], [0, -1]],
             text="Multiply your ZX by itself: select the yellow cells, type =MMULT(range, range) with the cells of "
                  "ZX in both places, and press Ctrl+Shift+Enter.",
             note="(ZX)² = −I: a global phase of −1, so applying ZX twice does nothing you can measure."),
        pick("A circuit applies S and then H. Which product describes it?", ("HS", "SH"), "HS",
             "The matrix next to the state acts first: H(S|ψ⟩)."),
    ]),
    ("1.4 Eigenvalues", "eigenvalues", "Eigenvalues, Hermitian and unitary matrices", [
        grid("Find the eigenvalues of Y = (0 −i; i 0).", [[1, -1]], "det(Y − λI) = λ² − 1 = 0.",
             heads=("larger", "smaller"), fmt="0"),
        pick("Is S = (1 0; 0 i) Hermitian?", YESNO, "no", "S† has −i where S has i; its eigenvalues 1 and i are "
                                                          "not both real."),
        grid("What is ⟨X⟩ in the state |0⟩, and in the state |+⟩?", [[0, 1]],
             "⟨0|X|0⟩ = 0: +1 and −1 equally often. ⟨+|X|+⟩ = 1: always +1.", heads=("in |0⟩", "in |+⟩"), fmt="0.00"),
        pick("Can the matrix (1 1; 0 1) be a quantum gate?", YESNO, "no",
             "It is not unitary: it sends |1⟩ to (1, 1), of length √2."),
    ]),
    ("1.5 Tensor product", "tensor-product", "The tensor product", [
        grid("Write |+⟩ ⊗ |0⟩ as a column of four amplitudes, for 00, 01, 10, 11 from top to bottom (the left "
             "factor is the left bit).", [[R2], [0], [R2], [0]], "(1, 0, 1, 0)/√2 = (|00⟩ + |10⟩)/√2.",
             label="|+⟩ ⊗ |0⟩"),
        num("How many amplitudes describe 20 qubits?", 1048576, "2²⁰ = 1,048,576."),
        dict(kind="choice", options=YESNO, answer=["no", "yes", "yes"],
             text="Is the state entangled? A product state has a00·a11 = a01·a10.",
             states=[("(|00⟩ + |01⟩ + |10⟩ + |11⟩)/2", [0.5, 0.5, 0.5, 0.5]),
                     ("(|01⟩ − |10⟩)/√2", [0, R2, M2, 0]),
                     ("(|00⟩ + |11⟩)/√2", [R2, 0, 0, R2])],
             note="The first is |+⟩ ⊗ |+⟩. The other two are Bell states."),
    ]),
]

M2_ = [
    ("2.1 Experiments", "experiments", "Three experiments", [
        grid("Two paths lead to a point on the screen with amplitudes 1/2 and −1/2. What is the probability of "
             "arriving there with one path open, and with both?", [[0.25, 0]],
             "One path: |1/2|² = 1/4. Both: |1/2 − 1/2|² = 0, a dark stripe.", heads=("one path", "both")),
        pick("An atom came out up from a vertical magnet, then left from a sideways one. What does a third, "
             "vertical magnet show?", ("always up", "always down", "up or down, half each"), "up or down, half each",
             "The sideways measurement erased the up/down information."),
        num("Three polarizers: the first and last crossed, the middle one turned to 0°, parallel to the first. "
            "What share of the light passes all three?", 0,
            "None: the middle one changes nothing, and the last is still crossed.", tol=0.001),
    ]),
    ("2.2 Superposition", "superposition", "States and superposition", [
        pick("Are |+⟩ and −|+⟩ different states?", YESNO, "no", "They differ by a global phase, which no "
                                                                  "measurement sees."),
        pick("Are (|0⟩ + i|1⟩)/√2 and (|0⟩ − i|1⟩)/√2 different states?", YESNO, "yes",
             "The relative phase differs, and their inner product is 0."),
        c([("h", 0), ("s", 0)], [("h", 0)],
          [dict(want={"0": 0.5, "1": 0.5}), dict(post=[("sdg", 0), ("h", 0)], want={"0": 1})],
          "Prepare (|0⟩ + i|1⟩)/√2. The check measures it directly, and after sdg and h, which turn exactly this "
          "state into |0⟩.", "H then S: S puts the phase i on |1⟩.", qubits=1),
    ]),
    ("2.3 Measurement", "measurement", "Measurement", [
        c([("ry", 0, "pi/3")], [("ry", 0, "pi/2")], [dict(want={"0": 0.75, "1": 0.25})],
          "With one ry gate, prepare a qubit that gives 1 a quarter of the time.",
          "ry(θ)|0⟩ = cos(θ/2)|0⟩ + sin(θ/2)|1⟩; sin²(θ/2) = 1/4 gives θ = π/3.", qubits=1, gates=("ry",)),
        num("The state (√3|0⟩ + |1⟩)/2 is measured 1000 times. How many 1s do you expect?", 250,
            "Probability 1/4, so about 250; each run of 1000 gives a slightly different number.", tol=1),
        pick("A measurement gave 1. The same qubit is measured again at once. What comes out?",
             ("1 again", "0 or 1, half each"), "1 again", "The measurement left the qubit in |1⟩."),
    ]),
    ("2.4 Evolution", "evolution", "Evolution and the Hamiltonian", [
        dict(kind="addin", inputs=[dict(label="time t", answer=1.5708, wrong=1)],
             call=("QEVOLVE", ["X 1", "Z", ("in", 0)]), expect=-1, tol=0.001, result="⟨Z⟩ at t",
             text="A qubit starts in |0⟩ and evolves with the Hamiltonian H = X. QEVOLVE gives ⟨Z⟩ at the time you "
                  "type. Find the first time t > 0 at which the qubit is in |1⟩, so that ⟨Z⟩ = −1.",
             note="⟨Z⟩ = cos 2t, so t = π/2 ≈ 1.5708. =PI()/2 in the cell works as well."),
        num("A qubit with H = (ω/2) Z starts in |0⟩. What is the probability of reading 1 at any later time?", 0,
            "|0⟩ is an eigenstate of H and only gets a phase.", tol=0.001),
        num("The same qubit with ω = 2 starts in |+⟩. At what time is it in |−⟩ for the first time?", 1.5708,
            "The relative phase is ωt; it reaches π at t = π/ω = π/2.", tol=0.001),
    ]),
    ("2.5 No cloning", "no-cloning", "No cloning, and uncertainty", [
        c([("cx", 0, 1)], [("x", 1)],
          [dict(want={"00": 1}), dict(pre=[("x", 0)], want={"11": 1})],
          "Qubit 0 is either 0 or 1. Copy its value onto qubit 1, which starts at 0.",
          "cx 0 1 copies basis states. The run below shows that it does not copy |+⟩.", qubits=2),
        dict(kind="experiment", call=("QCOUNTS", ["h 0; cx 0 1; h 0; h 1", 1000, "exact", [["00"], ["01"], ["10"],
                                                                                         ["11"]]]),
             shape=(4, 1), heads=OUTS2,
             text="Now give the copier |+⟩ and read both qubits along x. Two copies of |+⟩ would always give 00.",
             note="It gives 00 and 11: the result is a Bell pair, not two copies of |+⟩."),
        grid("A qubit is in |+⟩. What are the spreads ΔX and ΔZ?", [[0, 1]],
             "X always gives +1, so ΔX = 0. Z gives ±1 equally often: ΔZ = 1, the largest possible.",
             heads=("ΔX", "ΔZ"), fmt="0.00"),
    ]),
]

M3 = [
    ("3.1 The qubit", "qubit", "The qubit", [
        num("A qubit cos(θ/2)|0⟩ + sin(θ/2)|1⟩ gives 0 three quarters of the time. What is the amplitude of |0⟩?",
            0.8660, "√(3/4) = 0.8660.", tol=0.001),
        c([("h", 0), ("s", 0), ("s", 0), ("h", 0)], [("h", 0), ("s", 0), ("h", 0)], [dict(want={"1": 1})],
          "Turn |0⟩ into |1⟩ using only h and s.", "S·S = Z and H Z H = X.", qubits=1, gates=("h", "s")),
    ]),
    ("3.2 Bloch sphere", "bloch-sphere", "The Bloch sphere", [
        grid("Give the Bloch vector (x, y, z) of (|0⟩ + i|1⟩)/√2.", [[0, 1, 0]], "It points along +y.",
             heads=("x", "y", "z"), fmt="0.00"),
        num("A state with polar angle θ gives 1 with probability sin²(θ/2). Which θ (in radians) gives 1/4?",
            1.0472, "θ = π/3 ≈ 1.0472: 60° from the north pole.", tol=0.001),
        c([("h", 0), ("sdg", 0)], [("h", 0), ("s", 0)],
          [dict(want={"0": 0.5, "1": 0.5}), dict(post=[("s", 0), ("h", 0)], want={"0": 1})],
          "Bring |0⟩ to the point (0, −1, 0) of the sphere, the state (|0⟩ − i|1⟩)/√2.",
          "H brings the arrow to +x; sdg turns it a quarter round about z to −y.", qubits=1),
    ]),
    ("3.3 A quantum computer", "quantum-computer", "What makes a quantum computer", [
        pick("A device has excellent qubits, but any two of them can only be measured together, never singly. "
             "Which requirement fails?", ("scalable qubits", "initialization", "long coherence", "universal gates",
                                          "measuring single qubits"), "measuring single qubits",
             "The fifth of DiVincenzo's criteria."),
        num("A gate takes 50 ns and the state survives 100 µs. Roughly how many gates fit in a row?", 2000,
            "100 µs / 50 ns = 2000; fewer in practice, because errors build up first.", tol=1),
    ]),
    ("3.4 Types", "hardware", "Types of quantum computers", [
        grid("Platform A: gates of 100 ns, coherence 0.2 ms. Platform B: gates of 100 µs, coherence 10 s. How many "
             "gates fit into each one's coherence time?", [[2000, 100000]],
             "A: 0.2 ms / 100 ns = 2,000. B: 10 s / 100 µs = 100,000. A finishes its gates far sooner.",
             heads=("A", "B"), fmt="0", tol=1),
        pick("Can a D-Wave annealer run Grover's algorithm?", YESNO, "no",
             "It has no gates; it relaxes towards a low-energy state of a programmed problem."),
    ]),
    ("3.5 Noise", "noise", "Noise and error correction", [
        num("Each gate fails with probability 0.005. What is the chance that 200 gates run without a failure?",
            0.3670, "0.995²⁰⁰ ≈ e⁻¹ ≈ 0.367. Excel: =0.995^200.", tol=0.002),
        c([("cx", 0, 1), ("cx", 0, 2)], [("cx", 0, 2)],
          [dict(pre=[("ry", 0, "pi/3")], want={"000": 0.75, "111": 0.25}), dict(pre=[("x", 0)], want={"111": 1})],
          "Encode qubit 0 into the bit-flip code: α|0⟩ + β|1⟩ becomes α|000⟩ + β|111⟩ on qubits 0, 1, 2. The check "
          "gives qubit 0 the states ry(π/3)|0⟩ and |1⟩ first.",
          "Two CX copy the basis value. This is not cloning: the result is entangled, not three copies.", qubits=3,
          gates=("cx",)),
        dict(kind="experiment", call=("QCOUNTS", ["h 0; cx 0 1", 1000, "simulator 0.01", [["00"], ["01"], ["10"],
                                                                                          ["11"]]]),
             shape=(4, 1), heads=OUTS2,
             text="A Bell pair on the simulator with the errors of a device (simulator 0.01). Which outcomes appear "
                  "that an ideal Bell pair never gives?",
             note="A few 01 and 10: the errors. Their share grows with the error rate."),
        pick("In the bit-flip code, X errors hit two of the three qubits. What does the correction do?",
             ("corrects them", "makes a logical error"), "makes a logical error",
             "The majority is now wrong and the correction flips the third qubit too."),
    ]),
]

M5 = [
    ("5.1 Bell pairs", "bell", "A Bell pair", [
        c([("h", 0), ("cx", 0, 1), ("z", 0)], [("h", 0), ("cx", 0, 1)],
          [dict(want={"00": 0.5, "11": 0.5}), dict(post=[("h", 0), ("h", 1)], want={"01": 0.5, "10": 0.5})],
          "Build (|00⟩ − |11⟩)/√2. The check measures it directly, and along x, where the minus sign shows.",
          "Z after the Bell pair gives the minus sign. Along x, Φ⁻ gives 01 and 10, Φ⁺ gives 00 and 11.",
          qubits=2),
        c([("x", 0), ("h", 0), ("cx", 0, 1), ("x", 1)], [("h", 0), ("cx", 0, 1), ("x", 1)],
          [dict(want={"01": 0.5, "10": 0.5}), dict(post=[("h", 0), ("h", 1)], want={"01": 0.5, "10": 0.5})],
          "Build the singlet (|01⟩ − |10⟩)/√2: the qubits disagree along z and along x.",
          "The singlet disagrees along every axis. A global sign does not matter.", qubits=2),
    ]),
    ("5.2 GHZ", "ghz", "GHZ states", [
        c([("h", 0), ("cx", 0, 1), ("cx", 1, 2)], [("h", 0), ("cx", 0, 1)],
          [dict(want={"000": 0.5, "111": 0.5}),
           dict(post=[("h", 0), ("h", 1), ("h", 2)], want={"000": 0.25, "011": 0.25, "101": 0.25, "110": 0.25})],
          "Build the GHZ state (|000⟩ + |111⟩)/√2 on three qubits. Along x it gives only an even number of 1s.",
          "A chain of CX; cx 0 2 in place of cx 1 2 works too.", qubits=3),
        num("How many CX gates does a GHZ state of 10 qubits need?", 9, "n − 1, in a chain or in a tree."),
        num("Each CX has a fidelity of 0.99 and each readout 0.98. Estimate the share of right outcomes of GHZ on "
            "10 qubits.", 0.7475, "0.99⁹ · 0.98¹⁰ ≈ 0.91 · 0.82 ≈ 0.75.", tol=0.01),
        word("One qubit of a 3-qubit GHZ state gave 1. What do the other two give? (two bits)", "11", "00",
             "|11⟩: a product state. The entanglement is gone."),
    ]),
    ("5.3 Teleportation", "teleportation", "Teleportation", [
        c([("h", 1), ("cx", 1, 2), ("cx", 0, 1), ("h", 0), ("cx", 1, 2), ("cz", 0, 2)],
          [("h", 1), ("cx", 1, 2), ("cx", 0, 1), ("h", 0)],
          [dict(pre=[("ry", 0, 1.2)], post=[("ry", 2, -1.2)], want={"0xx": 1}),
           dict(pre=[("ry", 0, 2.5)], post=[("ry", 2, -2.5)], want={"0xx": 1})],
          "Teleport qubit 0 to qubit 2: make a Bell pair of qubits 1 and 2, Alice's measurement basis on 0 and 1, "
          "and Bob's corrections as cx 1 2 and cz 0 2. The check gives qubit 0 a state and undoes it on qubit 2, "
          "which must then read 0.",
          "With the corrections as controlled gates, the measurement can come at the end (deferred measurement).",
          qubits=3),
        grid("How many classical bits and how many Bell pairs does it take to teleport one qubit?", [[2, 1]],
             "Two bits and one pair, which is used up.", heads=("bits", "Bell pairs"), fmt="0", tol=0),
    ]),
    ("5.4 Superdense coding", "superdense-coding", "Superdense coding", [
        c([("cx", 0, 1), ("h", 0)], [("h", 0), ("cx", 0, 1)],
          [dict(pre=[("h", 0), ("cx", 0, 1)], want={"00": 1}),
           dict(pre=[("h", 0), ("cx", 0, 1), ("z", 0)], want={"01": 1}),
           dict(pre=[("h", 0), ("cx", 0, 1), ("x", 0)], want={"10": 1}),
           dict(pre=[("h", 0), ("cx", 0, 1), ("x", 0), ("z", 0)], want={"11": 1})],
          "Alice and Bob share a Bell pair; Alice encodes two bits with nothing, z, x or x z on qubit 0. Write "
          "Bob's decoding, so that the four messages read 00, 01, 10 and 11.",
          "Bob runs the Bell circuit backwards: cx 0 1, then h 0.", qubits=2),
        pick("Which Bell state does h 0; cx 0 1; z 0 prepare?",
             ("(|00⟩ + |11⟩)/√2", "(|00⟩ − |11⟩)/√2", "(|01⟩ + |10⟩)/√2", "(|01⟩ − |10⟩)/√2"), "(|00⟩ − |11⟩)/√2",
             "Z changes the sign of the part where qubit 0 is 1."),
        num("Without a shared pair, how many bits can one qubit carry?", 1, "One: Holevo's bound."),
    ]),
    ("5.5 Random numbers", "random-numbers", "Random numbers", [
        c([("h", 0), ("h", 1)], [("h", 0)], [dict(want={o: 0.25 for o in OUTS2})],
          "Make a fair four-sided die: two qubits whose four outcomes are equally likely.",
          "H on each qubit.", qubits=2),
        num("How many qubits give a uniformly random number from 0 to 255?", 8, "2⁸ = 256."),
        num("A device gives 1 with probability 0.48. Von Neumann's method keeps the pairs 01 and 10. What share of "
            "the pairs gives a bit?", 0.4992, "2 · 0.52 · 0.48 = 0.4992; the bit is exactly fair.", tol=0.002),
        dict(kind="experiment", call=("QRAND", [5, 1]), shape=(5, 1),
             text="Five random numbers from measured qubits. Recalculate (F9) to get new ones.",
             note="On the exact simulator they come from a pseudo-random generator; on a device from measurements."),
    ]),
]

M6 = [
    ("6.1 Deutsch-Jozsa", "deutsch-jozsa", "The Deutsch-Jozsa algorithm", [
        num("For n = 10 input bits, how many classical questions guarantee the answer?", 513, "2⁹ + 1 = 513."),
        c([("h", 0), ("h", 1), ("z", 0), ("z", 1), ("h", 0), ("h", 1)], [("h", 0), ("h", 1), ("h", 0), ("h", 1)],
          [dict(want={"11": 1})],
          "The function f(x) = x₀ XOR x₁ on two bits has the phase oracle z 0; z 1. Write the whole Deutsch-Jozsa "
          "circuit with this oracle in the middle. A balanced function never gives 00.",
          "H on all, the oracle, H on all: 11, not 00, so f is balanced.", qubits=2),
        word("What is the phase oracle of f(x) = x₁? Write the gate and its qubit.", "z 1", "z 0",
             "Z on qubit 1 flips the sign exactly where that bit is 1."),
    ]),
    ("6.2 Bernstein-Vazirani", "bernstein-vazirani", "The Bernstein-Vazirani algorithm", [
        c([("x", 3), ("h", 0), ("h", 1), ("h", 2), ("h", 3), ("cx", 0, 3), ("cx", 2, 3), ("h", 0), ("h", 1),
           ("h", 2)],
          [("h", 0), ("h", 1), ("h", 2), ("h", 3), ("cx", 0, 3), ("cx", 2, 3), ("h", 0), ("h", 1), ("h", 2)],
          [dict(want={"x101": 1})],
          "Find the secret s = 101 in one run: inputs on qubits 0, 1, 2, the helper on qubit 3 in |−⟩, the oracle "
          "cx from each input where s has a 1 to the helper. Qubits 2, 1, 0 must read 101.",
          "Without x 3 the helper is |+⟩ and nothing is kicked back.", qubits=4),
        num("How many two-qubit gates does the circuit need for a secret of 20 bits with 7 ones?", 7,
            "One CX for each 1 of s, before routing."),
    ]),
    ("6.3 Grover", "grover", "Grover's search", [
        c([("h", 0), ("h", 1), ("x", 0), ("cz", 0, 1), ("x", 0), ("h", 0), ("h", 1), ("x", 0), ("x", 1),
           ("cz", 0, 1), ("x", 0), ("x", 1), ("h", 0), ("h", 1)],
          [("h", 0), ("h", 1), ("x", 0), ("cz", 0, 1), ("x", 0)], [dict(want={"10": 1})],
          "Search two qubits for the marked outcome 10 (qubit 1 is 1, qubit 0 is 0): H on both, an oracle that "
          "flips the sign of |10⟩ (x 0; cz 0 1; x 0), and one diffusion step.",
          "For four items one Grover step finds the marked one with certainty.", qubits=2),
        num("About how many Grover steps does a search of 1024 items with one marked item need?", 25,
            "π/4 · √1024 ≈ 25.", tol=1),
    ]),
    ("6.4 Fourier", "fourier", "The Fourier transform and phase estimation", [
        grid("What does the QFT do to |00⟩ on two qubits? Give the four amplitudes, for 00, 01, 10, 11.",
             [[0.5, 0.5, 0.5, 0.5]], "All phases are 1: the equal superposition, the same as H on each qubit.",
             heads=OUTS2, fmt="0.00"),
        word("Phase estimation of U = S (phase 1/4) with three counting qubits: what do they read (qubit 2 "
             "first)?", "010", "001", "2 out of 8 = 1/4."),
        num("A state on 8 qubits (N = 256) has period 16. How many different outcomes can the QFT give?", 16,
            "The multiples of 256/16 = 16: 0, 16, ..., 240."),
        dict(kind="experiment", call=("QCOUNTS", ["h 0-2; s 0; z 1; iqft 0-2", 1000, "exact"]), shape=(1, 2),
             text="Phase estimation of S, run with QCOUNTS: the counting qubits after the inverse QFT.",
             note="Always 010: the phase 1/4 is exactly 2/8."),
    ]),
    ("6.5 Shor", "shor", "Shor's algorithm", [
        num("What is the period r of 2ᵏ modulo 15? Excel: =MOD(2^k,15) for k = 1, 2, 3, ...", 4,
            "2, 4, 8, 16 = 1 mod 15: r = 4."),
        grid("Use r to factor 15: gcd(2^(r/2) − 1, 15) and gcd(2^(r/2) + 1, 15). Excel has GCD.", [[3, 5]],
             "2² = 4: gcd(3, 15) = 3 and gcd(5, 15) = 5.", heads=("first", "second"), fmt="0", tol=0),
        pick("Does Shor's algorithm break AES?", YESNO, "no",
             "AES has no hidden period. Only Grover's quadratic speed-up applies."),
    ]),
    ("6.6 VQE", "vqe", "VQE: the lowest energy", [
        num(f"The Hamiltonian of H₂ on one qubit is {H2}. What is the energy of |1⟩, the Hartree-Fock state? "
            "(⟨1|Z|1⟩ = −1, ⟨1|X|1⟩ = 0.)", -1.1170, "−0.3211 − 0.7959 = −1.1170 Ha.", tol=0.001,
            run=run("QENERGY", H2, "ry 0 p0", 3.14159265)),
        dict(kind="addin", inputs=[dict(label="ansatz", answer="ry 0 p0", wrong="rz 0 p0")],
             call=("QVQE", [H2, ("in", 0)]), index=True, expect=-1.137306, tol=0.001, at_most=True,
             result="energy",
             text=f"Write an ansatz with a parameter p0 for the Hamiltonian {H2}. QVQE finds the lowest energy it "
                  "reaches. It must reach the exact −1.137306 Ha.",
             note="ry 0 p0 reaches every real state of one qubit. rz alone keeps |0⟩ and reaches only +0.4748."),
    ]),
    ("6.7 QAOA", "qaoa", "QAOA", [
        num("What is the largest cut of a triangle?", 2, "With two colours two of the three nodes share one."),
        grid("QAOA with 3 layers on a graph with 10 edges: how many angles, and how many CX gates (2 per edge "
             "per layer)?", [[6, 60]], "Two angles per layer; 2 · 10 · 3 = 60 CX before routing.",
             heads=("angles", "CX"), fmt="0", tol=0),
        pick("Why can QAOA's answer be read from single measurements?",
             ("the cost has only Z terms", "the circuit is short"), "the cost has only Z terms",
             "Each measured bit string is a candidate whose cost is computed classically."),
    ]),
]

M7 = [
    ("7.1 Hamiltonian", "molecular-hamiltonian", "The molecular Hamiltonian", [
        num("Convert chemical accuracy, 1.6 mHa, to electronvolts (1 Ha = 27.211 eV).", 0.0435,
            "0.0016 × 27.211 ≈ 0.0435 eV.", tol=0.001),
        num("How many qubits represent the electrons of a molecule with 20 spatial orbitals?", 40,
            "Two spin orbitals per spatial orbital."),
        pick("What does the Born-Oppenheimer approximation fix?",
             ("the positions of the nuclei", "the positions of the electrons"), "the positions of the nuclei",
             "The electrons' problem remains, once for each geometry."),
    ]),
    ("7.2 Hartree-Fock", "hartree-fock", "Orbitals and Hartree-Fock", [
        grid("Water has 10 electrons and 7 spatial orbitals in STO-3G. How many spatial orbitals are occupied in "
             "Hartree-Fock, and how many spin orbitals are there?", [[5, 14]],
             "5 doubly occupied; 14 spin orbitals.", heads=("occupied", "spin orbitals"), fmt="0", tol=0),
        num("Going from STO-3G (7 functions) to 6-31G (13 functions) for water: how many qubits?", 26,
            "Two per basis function."),
        pick("Can the Hartree-Fock energy be below the exact energy in the same basis?", YESNO, "no",
             "It is the energy of one state; none lies below the lowest eigenvalue."),
    ]),
    ("7.3 Mappings", "fermion-mappings", "From electrons to qubits", [
        word("Jordan-Wigner on 4 qubits: write the basis state with electrons in spin orbitals 0 and 2 (qubit 0 "
             "last).", "0101", "1010", "Qubits 0 and 2 are 1: 0101."),
        num("How many Z gates are in the Jordan-Wigner string of a_p for p = 9?", 9, "On the qubits 0 to 8."),
        num(f"Using the one-qubit Hamiltonian of H₂, {H2}, what is the energy of |0⟩?", 0.4748,
            "−0.3211 + 0.7959 = +0.4748 Ha: both electrons in the upper orbital.", tol=0.001,
            run=run("QENERGY", H2, "ry 0 p0", 0)),
    ]),
    ("7.4 UCCSD", "uccsd", "The UCCSD ansatz", [
        c([("x", 0), ("x", 2)], [("x", 0), ("x", 1)], [dict(post=[("z", 3)], want={"0101": 1})],
          "Prepare the Hartree-Fock state of H₂ on 4 qubits (Jordan-Wigner, spin orbitals 0 and 2 occupied). The check "
          "adds z 3, which does nothing to |0⟩, so that all four qubits are read.",
          "x 0; x 2.", qubits=4, gates=("x",)),
        num("A Pauli rotation acts on 4 qubits. How many CX gates does its standard circuit need?", 6,
            "A ladder of 3 before the rz and 3 after."),
    ]),
    ("7.5 Active spaces", "active-space", "Active spaces", [
        num("How many qubits does an active space of 6 electrons in 6 orbitals need?", 12, "2 × 6."),
        pick("For which is a small active space a good approximation?",
             ("breaking the triple bond of N₂", "the attraction between two argon atoms"),
             "breaking the triple bond of N₂",
             "Bond breaking is static correlation among a few electrons; the argon attraction is dynamic."),
    ]),
    ("7.6 Molecules", "molecules", "H₂, LiH and H₂O step by step", [
        num("Hartree-Fock gives −1.116999 Ha for H₂ and VQE −1.137306 Ha. What is the correlation energy in "
            "kcal/mol (1 Ha = 627.5 kcal/mol)?", 12.74, "0.020307 × 627.5 ≈ 12.7 kcal/mol.", tol=0.1),
        pick("Why is UCCSD exact for H₂ but not for water?",
             ("H₂ has no triple excitations", "water has too many qubits"), "H₂ has no triple excitations",
             "With two electrons there are only single and double excitations."),
        num("LiH with frozen core: how many qubits fewer than with all 12 spin orbitals?", 2,
            "The lithium 1s orbital is frozen: two spin orbitals."),
    ]),
]

M8 = [
    ("8.1 Stabilizers", "stabilizers", "Stabilizers", [
        c([("h", 0), ("cx", 0, 1), ("x", 1)], [("x", 0), ("h", 0), ("cx", 0, 1), ("x", 1)],
          [dict(want={"01": 0.5, "10": 0.5}), dict(post=[("h", 0), ("h", 1)], want={"00": 0.5, "11": 0.5})],
          "Prepare the state stabilized by XX and −ZZ: along z the bits differ, along x they agree.",
          "(|01⟩ + |10⟩)/√2. The singlet has XX = −1 and fails the x check.", qubits=2),
        pick("Does a Z error on qubit 1 change the syndrome of the bit-flip code?", YESNO, "no",
             "Z commutes with both checks ZZ."),
        num("A code has 17 qubits, 9 of them data qubits, and 8 stabilizers. How many logical qubits?", 1,
            "9 − 8 = 1; the other 8 qubits measure the checks."),
    ]),
    ("8.2 MBQC", "mbqc", "Cluster states and measurement-based computing", [
        c([("h", 0), ("h", 1), ("h", 2), ("cz", 0, 1), ("cz", 1, 2)], [("h", 0), ("h", 1), ("h", 2), ("cz", 0, 1)],
          [dict(post=[("h", 1)], want={"000": 0.25, "011": 0.25, "101": 0.25, "110": 0.25}),
           dict(post=[("h", 0)], want={"x00": 0.5, "x11": 0.5})],
          "Build the cluster state of a line of three qubits. The check measures its stabilizers Z X Z and X Z: the "
          "product of each must be +1.", "H on all, then CZ between neighbours.", qubits=3, gates=("h", "cz")),
        num("How many CZ gates does a cluster state on a grid of 3 rows and 5 columns need?", 22,
            "4 in each of 3 rows and 2 in each of 5 columns."),
        word("Write the stabilizer of the middle qubit of a line of three (three letters).", "ZXZ", "XZX",
             "X on the qubit, Z on each neighbour."),
    ]),
    ("8.3 Surface code", "surface-code", "The surface code", [
        num("How many physical qubits does a surface code patch of distance 7 use?", 97, "2 · 49 − 1 = 97."),
        dict(kind="experiment", call=("QEC", ["repetition", 3, None, 0.01]), shape=(1, 2),
             text="The logical error rate of a repetition code of distance 3 at a physical error rate of 1%, and its "
                  "standard error.", note="About 0.004."),
        dict(kind="experiment", call=("QEC", ["repetition", 5, None, 0.01]), shape=(1, 2),
             text="The same at distance 5.", note="About 0.0003: ten times better."),
        pick("At a physical error rate of 1%, is the larger code better?", YESNO, "yes",
             "Below the threshold more distance helps."),
        dict(kind="experiment", call=("QEC", ["repetition", 5, None, 0.1]), shape=(1, 2),
             text="Distance 5 at 10%. Compare with distance 3 by changing the 5 in the formula.",
             note="About 0.19 against 0.17 at distance 3: above the threshold."),
        pick("At 10%, is the larger code better?", YESNO, "no",
             "Above the threshold more qubits bring more errors than the code removes."),
    ]),
    ("8.4 Topological qubits", "topological-qubits", "Anyons and topological qubits", [
        pick("Is braiding Majorana zero modes enough for universal quantum computing?", YESNO, "no",
             "It gives Clifford gates; a non-Clifford gate (magic states) has to be added."),
        pick("What makes a gate done by braiding robust?", ("only the topology of the braid counts",
                                                            "the particles are heavy"),
             "only the topology of the braid counts", "Small errors in the paths do not change the braid."),
        dict(kind="open", text="Why are anyons possible in two dimensions and not in three? (The teacher checks.)",
             answer="In 3D a loop of one particle around another can be shrunk to nothing; in a plane it cannot.",
             note="So in 3D two exchanges equal doing nothing, which leaves only bosons and fermions."),
    ]),
]

M4 = [
    ("4.1 Gates", "gates", "Gates and matrices", [
        grid("Write the matrix of the X gate. X swaps |0⟩ and |1⟩.", [[0, 1], [1, 0]],
             "X|0⟩ = |1⟩ is its first column, X|1⟩ = |0⟩ its second.", label="Your matrix"),
        grid("Write the matrix of the Hadamard gate H. You can type =1/SQRT(2) into a cell.", [[R2, R2], [R2, M2]],
             "H = 1/√2 (1 1; 1 −1): H|0⟩ = |+⟩, H|1⟩ = |−⟩.", label="Your matrix"),
        dict(kind="product", label="H·H", formula="=MMULT({m},{m})", answer=[[1, 0], [0, 1]],
             text="Multiply your H by itself: select the yellow cells, type =MMULT(range, range) with the cells of "
                  "your H in both places, and press Ctrl+Shift+Enter. What gate is H·H?",
             note="H·H = I: in the second row 1/2 − 1/2 = 0. The two ways to |1⟩ cancel. This is interference."),
        num("The circuit x 0; h 0 is measured. What is the probability of the outcome 1?", 0.5,
            "H|1⟩ = (|0⟩ − |1⟩)/√2: both outcomes have probability 1/2. The minus sign is invisible here.",
            tol=0.01, run=run("QCOUNTS", "x 0; h 0", 1000, "exact", "1")),
        c([("h", 0), ("z", 0), ("h", 0)], [("h", 0), ("z", 0)],
          [dict(want={"1": 1}), dict(pre=[("x", 0)], want={"0": 1})],
          "Build a circuit that acts as X, using only h and z. It must turn 0 into 1 and 1 into 0.",
          "H Z H = X: H turns a z rotation into an x rotation.", qubits=1, gates=("h", "z")),
    ]),
    ("4.2 Entanglement", "entanglement", "Two qubits and entanglement", [
        c([("h", 0), ("cx", 0, 1)], [("h", 0), ("h", 1)], [dict(want={"00": 0.5, "01": 0, "10": 0, "11": 0.5})],
          "Build the Bell state (|00⟩ + |11⟩)/√2: the outcomes 00 and 11, each about half of the time, and never "
          "01 or 10.", "H makes qubit 0 a fair coin, CX copies its value onto qubit 1.", qubits=2),
        c([("h", 0), ("cx", 0, 1), ("x", 1)], [("h", 0), ("cx", 0, 1)],
          [dict(want={"00": 0, "01": 0.5, "10": 0.5, "11": 0})],
          "Build (|01⟩ + |10⟩)/√2: the two qubits always disagree.",
          "The Bell pair with an X on one qubit. x 0 at the start works as well.", qubits=2),
        dict(kind="choice", options=YESNO, answer=["no", "yes", "yes"],
             text="Is the state entangled? The table gives its amplitudes of 00, 01, 10 and 11. A product state has "
                  "a00·a11 = a01·a10.",
             states=[("(|00⟩ + |01⟩)/√2", [R2, R2, 0, 0]), ("(|00⟩ + |01⟩ + |10⟩ − |11⟩)/2", [0.5, 0.5, 0.5, -0.5]),
                     ("(|01⟩ − |10⟩)/√2", [0, R2, M2, 0])],
             note="The first is |0⟩ ⊗ |+⟩. The second is what cz gives on |+⟩|+⟩: a00·a11 = −¼ but a01·a10 = ¼. The "
                  "third is the singlet."),
        num("The Bell pair is measured along x: h 0; cx 0 1; h 0; h 1. What is the probability of the outcome 01?",
            0, "The Bell pair agrees along x as well. Two coins prepared as both 0 or both 1 would not.", tol=0.01,
            run=run("QCOUNTS", "h 0; cx 0 1; h 0; h 1", 1000, "exact", "01")),
    ]),
    ("4.3 Many qubits", "multi-qubit-gates", "Gates on many qubits and universal sets", [
        c([("h", 1), ("cz", 0, 1), ("h", 1)], [("cz", 0, 1)],
          [dict(want={"00": 1}), dict(pre=[("x", 0)], want={"11": 1}), dict(pre=[("x", 1)], want={"10": 1}),
           dict(pre=[("x", 0), ("x", 1)], want={"01": 1})],
          "Build cx 0 1 (control qubit 0, target qubit 1) from h and cz only. The check tries all four inputs.",
          "H on the target turns CZ into CX.", qubits=2, gates=("h", "cz")),
        c([("cx", 0, 1), ("cx", 1, 0), ("cx", 0, 1)], [("cx", 0, 1), ("cx", 1, 0)],
          [dict(want={"00": 1}), dict(pre=[("x", 0)], want={"10": 1}), dict(pre=[("x", 1)], want={"01": 1}),
           dict(pre=[("x", 0), ("x", 1)], want={"11": 1})],
          "Build a SWAP of qubits 0 and 1 from at most three cx gates.",
          "Three CX with the control alternating. On a device with CZ: three CZ with H around each.", qubits=2,
          gates=("cx",), most=3),
        c([("x", 0), ("x", 1), ("ccx", 0, 1, 2), ("x", 2), ("x", 0), ("x", 1)], [("ccx", 0, 1, 2)],
          [dict(want={"000": 1}), dict(pre=[("x", 0)], want={"101": 1}), dict(pre=[("x", 1)], want={"110": 1}),
           dict(pre=[("x", 0), ("x", 1)], want={"111": 1})],
          "Build OR: qubit 2 ends as (qubit 0 OR qubit 1), and qubits 0 and 1 keep their values. Use only x and ccx "
          "(Toffoli); qubit 2 starts at 0.",
          "De Morgan: a OR b = NOT(NOT a AND NOT b). Undo the X on qubits 0 and 1 at the end.", qubits=3,
          gates=("x", "ccx")),
        pick("Is the gate set {H, S, CX} universal?", YESNO, "no",
             "It makes only Clifford circuits, which a laptop simulates fast. Adding T makes it universal."),
    ]),
    ("4.4 To a device", "compiling", "From a circuit to a device", [
        c([("rz", 0, "pi/2"), ("sx", 0), ("rz", 0, "pi/2")], [("rz", 0, "pi/2"), ("sx", 0)],
          [dict(post=[("h", 0)], want={"0": 1}), dict(pre=[("x", 0)], post=[("h", 0)], want={"1": 1}),
           dict(pre=[("h", 0)], want={"0": 1})],
          "IBM's devices run rz, sx and x. Write H with these gates (an angle such as pi/2 goes into the third "
          "column). The check tries H on |0⟩, |1⟩ and |+⟩.",
          "H = rz(π/2) · sx · rz(π/2), up to a global phase. Checking |+⟩ as well catches circuits that get |0⟩ and "
          "|1⟩ right but the phase between them wrong.", qubits=1, gates=("rz", "sx", "x")),
        num("Qubits on a line 0-1-2-3 can do cx only between neighbours. You need cx 0 3. How many SWAPs are needed "
            "at least?", 2, "Two SWAPs bring the two states next to each other."),
        num("How many two-qubit gates is that in all, counting cx 0 3 itself and three cx for each SWAP?", 7,
            "2 × 3 + 1 = 7. Two-qubit gates are the expensive ones."),
        dict(kind="open", text="Two compiled versions of a circuit: A has 40 two-qubit gates and depth 60, B has 55 "
                               "and depth 30. Which is better, and why? (The teacher checks this answer.)",
             answer="It depends on the device: if gate errors dominate, A; if qubits lose coherence fast, B.",
             note="In practice one estimates both, or runs both."),
    ]),
]

MODULES = {
    1: dict(slug="linear-algebra", title="Linear algebra", sheets=M1),
    2: dict(slug="quantum-physics", title="Quantum physics", sheets=M2_),
    3: dict(slug="quantum-computer", title="The quantum computer", sheets=M3),
    4: dict(slug="circuits", title="Circuits and gates", sheets=M4),
    5: dict(slug="example-circuits", title="Example circuits", sheets=M5),
    6: dict(slug="algorithms", title="Algorithms", sheets=M6),
    7: dict(slug="chemistry", title="Quantum chemistry", sheets=M7),
    8: dict(slug="mbqc-topological", title="Measurement-based and topological", sheets=M8),
}
