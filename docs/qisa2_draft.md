# QISA 2.0, draft: an instruction set derived from MR(O)

**Status:** draft, 2026-12-22. The layouts, numbers and names of this document may change until QISA 2.0 is
released. QISA 1.8.1 (`docs/qarm_isa.md`) is the released instruction set. Quantag IT Solutions GmbH. The
specification is under Apache-2.0.

**With it:**
- `include/qisa2.h`: the constants and layouts, normative and self-contained (C99);
- `include/qisa2_packet.h`: the packets of a C program, one function for each instruction;
- `include/qisa2_rt.h`: the interface of a library that runs texts;
- `runtime/qisa2`: the reference runtime in Python, which executes a text letter by letter;
- `bindings/python/libqisa2.py`: a text from Python on a library that runs texts;
- `runtime/qisa2/mro.py`: MR(O) to QISA 2.0, a program in the text form of MR(O) compiled into one text;
- `runtime/minimal`: a minimal runtime in C. `qisa2_letters.h` executes a text on a state vector, `qisa2_run.c`
  runs a text file on this computer, and `qisa2_minimal.c` is a QEMU plugin that executes QAVAIL, QCAPS, QRUN and
  QMEAN in an ordinary AArch64, x86-64 or RV64 program.

MR(O) (https://mrolang.org) is the idea: a language of quantum programs with two letters and one seal.
QISA 2.0 is its machine form: the binary tables an ordinary program hands to a quantum coprocessor, and the
instructions that run them.

## 1. The letters

Every quantum program in QISA 2.0 is a sequence of two letters.

- **R(P, t)** = exp(-i t P): a turn by the angle t about the Pauli string P.
- **M(P)**: the measurement of the Pauli string P. Its answer is one classical bit, 0 for the eigenvalue +1
  and 1 for the eigenvalue -1.

A Pauli string on up to 64 qubits is two masks, x and z: P(x, z) = i^|x & z| X^x Z^z. Qubit q carries X when
bit q stands in x alone, Z when it stands in z alone, Y when it stands in both. R(I, t), with both masks
empty, is the pure phase e^(-i t): it keeps every word exact under a control.

The seal **O** = lift(f) is a classical function of the program taken into the quantum text: a rule that the
CPU owns and the QPU applies (section 5).

## 2. The text

A program hands the runtime one structure, the text:

```c
typedef struct {
    uint32_t qubits, clbits, words, oracles, params, points, mask_words, reserved;
    const qisa_word   *w;        /* w[0] is the main text                        */
    const qisa_oracle *o;
    const double      *theta;    /* points rows of params doubles                */
    const uint64_t    *masks;    /* with mask_words > 1                          */
} qisa_text;                                                                      /* 64 bytes */

typedef struct { uint32_t entries, reserved; const qisa_entry *e; } qisa_word;    /* 16 bytes */
typedef struct { const void *f; uint32_t in_bits, out_bits, lift, reserved; } qisa_oracle;   /* 24 bytes */
```

A text has `qubits` qubits, all starting in |0>, and `clbits` classical bits, all starting at 0. It holds
`words` words; word 0 is the main text, the one the runtime executes. `mask_words` is 1 in this draft: a
register of up to 64 qubits.

Every word is a table of entries of one size:

```c
typedef struct {
    uint8_t  kind;    /* QISA_R ... QISA_IF                                                    */
    uint8_t  flags;
    uint16_t n;       /* M: classical bit. O: oracle. W: word. IF: entries in the body         */
    uint16_t c;       /* the control qubit, with QISA_CTRL                                     */
    uint16_t p;       /* the parameter, with QISA_PARAM; W: a word argument; READ: first bit   */
    double   t;       /* R: the angle. O, W: a number argument (a local word: its power)       */
    uint64_t x, z;    /* R, M: the Pauli string. O, W: registers. IF: bits and values          */
} qisa_entry;                                                                      /* 32 bytes */
```

## 3. The five kinds of entry

| kind | number | meaning |
|---|---|---|
| `QISA_R` | 1 | the letter R(P(x, z), t). With `QISA_PARAM` the angle is t · theta[row][p] |
| `QISA_M` | 2 | the letter M(P(x, z)); its answer goes to classical bit n |
| `QISA_O` | 3 | oracle n of the text applied in one of three forms (section 5) |
| `QISA_W` | 4 | a word: with `QISA_STD` word n of the vocabulary (section 4), otherwise word n of the text, t times |
| `QISA_IF` | 5 | a condition on classical bits; the next n entries are its body |

Flags:

| flag | value | on | meaning |
|---|---|---|---|
| `QISA_CTRL` | 0x01 | R, O, W | the entry acts where qubit c is 1 |
| `QISA_INV` | 0x02 | O, W | the inverse |
| `QISA_PARAM` | 0x04 | R | the angle is t · theta[row][p] |
| `QISA_NOT` | 0x08 | IF | the condition negated |
| `QISA_STD` | 0x40 | W | n is a word of the vocabulary |
| form | 0x10, 0x20, 0x30 | O, IF | the form of the oracle or of the condition |

**Control.** A control is exact, phase included: ctrl(c, R(P, t)) = R(P, t/2) R(Z_c P, -t/2), and the control
of a word is the control of each of its letters. Controls nest: an entry under k controls expands k times.

**Words of the text.** A word other than word 0 is turning text: R, O and W entries. A word calls words with a
larger index, so every text is finite. A call with power r repeats the word r times, 1 ≤ r ≤ 2^31. The
inverse of a word is its entries in reverse order, each inverted.

**Asking.** M, IF, READ and RESET stand in the main text.

**The condition.** `QISA_IF` reads classical bits and, where the condition holds, the runtime executes the
next n entries. Three forms:

| form | value | holds when |
|---|---|---|
| `QISA_EQ` | 0x10 | the classical bits of mask x equal the bits of z |
| `QISA_PARITY` | 0x20 | the parity of the classical bits of mask x equals bit 0 of z |
| `QISA_RULE` | 0x30 | oracle p, called on the CPU with the bits of mask x as its argument, returns 1 |

## 4. The vocabulary

A word of the vocabulary has a number and a normative expansion into letters. A runtime is free to run the
word any way that gives the same action; the expansion is its meaning. The register of a word is the mask x;
its qubits are taken in rising order.

| n | word | arguments | expansion, in time order |
|---|---|---|---|
| 1 | X | x: qubits | for each qubit q: R(I, -π/2) R(X_q, π/2) |
| 2 | Y | x | R(I, -π/2) R(Y_q, π/2) |
| 3 | Z | x | R(I, -π/2) R(Z_q, π/2) |
| 4 | H | x | R(I, -π/2) R(Z_q, π/2) R(Y_q, π/4) |
| 5 | S | x | R(I, -π/4) R(Z_q, π/4) |
| 6 | T | x | R(I, -π/8) R(Z_q, π/8) |
| 7 | SX | x | R(I, -π/4) R(X_q, π/4) |
| 8 | P | x, t: the phase | R(I, -t/2) R(Z_q, t/2): |1> gains e^(i t) |
| 9 | SWAP | x: two qubits a, b | R(I, -π/4) R(X_a X_b, π/4) R(Y_a Y_b, π/4) R(Z_a Z_b, π/4) |
| 10 | MCX | x: the target, z: the controls | X on the target under every qubit of z as a control |
| 11 | MCZ | x: k qubits | R(Z_S, (-1)^\|S\| π/2^k) over every subset S of x, the empty one included |
| 12 | SPREAD | x | R(Y_q, π/4) for each qubit: \|0> becomes (\|0> + \|1>)/√2 |
| 13 | ZERO_MARK | x: k qubits | R(Z_S, π/2^k) over every subset S of x, the empty one included: exactly I - 2\|0..0><0..0\| |
| 14 | REFLECT | x, p: a word A | A⁻¹, ZERO_MARK on x, A: the reflection about the state A\|0> |
| 15 | QFT | x: k qubits | \|a> becomes Σ_b e^(2πi ab/2^k) \|b> / √2^k, the value of the register read with its lowest qubit as bit 0: for a = k-1 down to 0, H on qubit a, then P(π/2^(a-b)) on qubit a under qubit b for b = a-1 down to 0; then SWAP of qubits a and k-1-a |
| 16 | IQFT | x | the inverse of QFT |
| 17 | EVOLVE | p: a word h, t: the time, z: the number of steps s | exp(-i t H) by s symmetric steps: with d = t/s and the terms R(P_j, c_j) of h, one step is R(P_1, c_1 d/2) … R(P_{L-1}, c_{L-1} d/2) R(P_L, c_L d) R(P_{L-1}, c_{L-1} d/2) … R(P_1, c_1 d/2) |
| 18 | QPE | x: the phase register, p: a word U | SPREAD on x; word p to the power 2^j under qubit j of x, for each j; IQFT on x |
| 19 | LCU | x: the ancillas, p: a word h | the block encoding of H = Σ c_k P_k (below) |
| 32 | READ | x: qubits, p: the first classical bit | M(Z_q) of the qubits of x in rising order into the classical bits p, p+1, … |
| 33 | RESET | x | each qubit of x returns to \|0> |

**A Hamiltonian is a word.** The word h of EVOLVE, LCU and QMEAN is a word of plain R entries: the entry
R(P_j, c_j) stands for the term c_j P_j, and an entry R(I, c) for the constant c.

**LCU.** For H = Σ c_k P_k with L terms and λ = Σ |c_k|, the word is U = PREP⁻¹ · SELECT · PREP on
a = max(1, ⌈log2 L⌉) ancilla qubits, which stand outside the strings of h. Term k answers to the ancilla
value k, bit i of k on the i-th qubit of x. <0|U|0> on the ancillas equals H/λ, and U·U = I.

- PREP: for the ancilla bit l from a-1 down to 0, and for each value v of the higher bits, a turn of bit l
  by RY(2·atan2(√p1, √p0)), where p0 and p1 are the sums of |c_k|/λ over the terms with those higher bits and
  bit l equal to 0 and to 1. As letters: R(Z_S Y_l, w_S/2) over the subsets S of the higher bits, w the Walsh
  coefficients of the angles.
- SELECT: sign(c_k) P_k where the ancillas hold k. As letters, for each term k and each subset S of the
  ancillas: R(Z_S, g) and R(Z_S P_k, -s_k g), with g = (-1)^|S ∧ k| π/2^(a+1) and s_k the sign of c_k.

## 5. The oracle

An oracle of the text is a classical function f of `in_bits` bits with `out_bits` bits of value.

| lift | value | f points to |
|---|---|---|
| `QISA_LIFT_CODE` | 1 | the function in the program, `int f(int)`: the runtime lifts it from the machine code |
| `QISA_LIFT_TABLE` | 2 | its values: 2^in_bits words of 64 bits |

An O entry applies oracle n with its input on the qubits of mask x, in rising order. Three forms:

| form | value | action |
|---|---|---|
| `QISA_PHASE` | 0x10 | \|x> becomes e^(-i t f(x)) \|x>. With t = π and a function of one bit of value this is the mark: the sign (-1)^f(x) |
| `QISA_BIT` | 0x20 | \|x, y> becomes \|x, y ⊕ f(x)>, y on the qubits of mask z |
| `QISA_ANGLE` | 0x30 | the qubit of z turns by exp(-i t f(x) Y / 2) |

The work qubits a lifted function needs belong to the runtime: they stand above the qubits of the text, start
at 0 and return to 0. A runtime that hands a lifted function on gives it as a `qisa_code`: a reversible
circuit of X, CX, CCX and Z on qubit numbers of its own (`include/qisa2.h`).

## 6. Parameters

`theta` holds `points` rows of `params` numbers. An instruction names a row; an R entry with `QISA_PARAM`
takes its angle as t · theta[row][p]. One text therefore serves every point of a variational loop.

## 7. The instructions

An instruction is a packet in the program's code: the eight 32-bit words of QISA 1.x behind the same branch,
so a plain CPU steps over it and the program takes its own path. Word 2 of a 2.0 packet is
`3 << 24 | opcode << 16`: the packet format is 3, where 1.x packets carry 2. The operand registers X0..X5,
D0, D1 are those of 1.x on AArch64, x86-64 and RV64.

The status in W0 after the packet: 0, the CPU's own path (a plain CPU, a 1.x runtime, or a runtime that
declines); 1, executed; 2, refused, or the defined negative result of a task.

| opcode | name | operands | results |
|---|---|---|---|
| 0x01 | QAVAIL | | W0 = 1, W1 = 2 (the version), W2 = the feature bits |
| 0x02 | QCAPS | X1 = a `qarm_capabilities` | the 64 bytes filled |
| 0x03 | QRUN | X1 = a text, W2 = the row, W3 = shots, X4 = room for shots words of 64 bits | the classical bits of each run |
| 0x04 | QMEAN | X1 = a text, W2 = the row, W3 = the word of the observable, W4 = shots (0: the backend's own), X5 = 0 or room for `params` doubles | D0 = the mean, D1 = its standard error (0: exact); at X5 the gradient |
| 0x05 | QCOST | X1 = a text, W2 = the row, X3 = a `qisa_cost` | the text as the backend would run it now |
| 0x06 | QSUBMIT | X1 = a request of 80 bytes whose opcode is a 2.0 opcode | the request accepted |
| 0x07 | QPOLL | X1 = the request | W1 = its state, 1 once it is done |
| 0x08 | QWAIT | X1 = the request | returns when it is done |
| 0x10 | QSEARCH | X1 = f, W2 = bits | W3 = an x with f(x) = 1 |
| 0x11 | QMIN | X1 = f, W2 = bits | an x with the least f(x) |
| 0x12 | QCOUNT | X1 = f, W2 = bits | the number of x with f(x) = 1, and its bound |
| 0x13 | QAMPEST | X1 = f, W2 = bits, W3 = value bits | the mean of f, and its bound |
| 0x14 | QPERIOD | X1 = f, W2 = bits | the period of f |
| 0x15 | QSIMON | X1 = f, W2 = bits | the s with f(x) = f(x ⊕ s) |
| 0x16 | QBV | X1 = f, W2 = bits | the s with f(x) = s·x |
| 0x17 | QCOLLISION | X1 = f, W2 = bits | x ≠ y with f(x) = f(y) |
| 0x18 | QEVOLVE | the operands of the 1.x instruction | its results |

**QRUN** executes the main text `shots` times at one row of parameters and gives the classical register of
each run.

**QMEAN** gives the mean of an observable, word h of the text, in the state the text prepares from |0..0>.
The text asks nothing before its close. With room at X5 it also gives the gradient, the derivative of the
mean in each parameter of the row. The rule is the shift rule on the letters: a turn exp(-i a P) whose angle
is a = c · theta contributes c · (mean(a + π/4) - mean(a - π/4)). A parameter that stands in several turns,
in a word called several times or in an inverted word sums its turns; a turn under a control is its two
letters, each with its own shift. A runtime reports the gradient with `QISA_F_GRAD`.

**QCOST** reports a text without running it:

```c
typedef struct { uint32_t entries, gates, two_qubit, tables, qubits, clbits, dynamic, reserved; } qisa_cost;   /* 32 bytes */
```

`entries` counts the text; `gates`, `two_qubit` and `tables` count what the backend would execute; `qubits`
includes the runtime's work qubits; `dynamic` is 1 when the text asks before its close.

**The tasks.** QSEARCH and its companions are the fifth level of MR(O): a task is a dialogue of the CPU and
the QPU, a phrase under a schedule, closed by a check on the CPU, within a budget. The instruction fixes the
guarantee; the schedule is the runtime's. Each quantum step of a task is a text on QRUN. The operands and
results are those of the 1.x instructions of the same names.

Feature bits of QAVAIL:

| bit | value | meaning |
|---|---|---|
| `QISA_F_RUN` | 1 | QRUN |
| `QISA_F_MEAN` | 2 | QMEAN |
| `QISA_F_TASKS` | 4 | the tasks |
| `QISA_F_TABLES` | 8 | oracles by table, in every form |
| `QISA_F_LIFT` | 16 | oracles lifted from the program's machine code |
| `QISA_F_COST` | 32 | QCOST |
| `QISA_F_GRAD` | 64 | QMEAN gives the gradient |

## 8. The kinds of result

Every result has one of the five kinds of QISA 1.8.1 and of MR(O): **sample** (the outcome of asking, QRUN),
**verified** (an answer that passed the check of its task on the CPU), **estimate** (a value with its error:
QMEAN on a measured backend, QCOUNT, QAMPEST), **spent** (W0 = 2 of a search: the budget is used up) and
**classical** (the CPU's own path).

## 9. The program and the CPU binary

A QISA 2.0 program is an ordinary executable. The packets are data a CPU steps over, the texts are constant
tables in its memory, and an oracle with lift by code is one of its own functions. The same file runs on a
plain CPU, under a 1.x runtime and under a 2.0 runtime; QAVAIL tells the program which path it is on.

## 10. The reference runtime

`runtime/qisa2/qisa2.py` executes a text on a state vector and needs numpy alone. Its engine `letters`
expands every word, control, power and oracle into R and M and applies each letter: it is the meaning of a
text. Its engine `fast` gives the same action the way a runtime would and is held to the first to 1e-10,
phase included. `QRUN`, `QMEAN`, `QMEAN_GRAD` and `QCOST` take texts as objects; `write_binary` writes the
tables of section 2.

## 11. The minimal runtime

`runtime/minimal/qisa2_letters.h` is a runtime's core in one header of C99: the two letters on a state vector,
the vocabulary as its expansions, words with powers and inverses, controls, oracles by table in the three forms,
conditions in the three forms. It agrees with the reference runtime to 1e-14 on every word. `qisa2_minimal.c`
puts it behind the packets as a QEMU plugin: it reads the text from the program's memory, executes QRUN and QMEAN,
and leaves every other opcode to the program's own path. A runtime for a device replaces the state vector with
the device and keeps the rest.

## 12. A text from Python

`bindings/python/libqisa2.py` hands a text to a library with the interface of `qisa2_rt.h`, through ctypes.
`Program(library, text)` takes the texts of the reference runtime as they are and gives `run` (QRUN), `mean` and
`grad` (QMEAN), and `cost` (QCOST). An oracle travels as its table, as its circuit, or as a Python function
lifted by its values on up to 24 bits. A refusal arrives as an exception with the library's reason.

## 13. MR(O) to a text

`runtime/qisa2/mro.py` compiles a program in the text form of MR(O) into one text. The correspondence is direct:

| MR(O) | QISA 2.0 |
|---|---|
| `R(P, t)`, `M(P)` | an entry R, an entry M |
| `mix`, `mark`, `had`, `link`, `check`, `parity` | the letters of their expansions |
| `spread`, `read_all`, `zero_mark`, `reflect`, `evolve`, `qft`, `iqft` | SPREAD, READ, ZERO_MARK, REFLECT, EVOLVE, QFT, IQFT |
| `O = lift(f, bits = n)`, `mark(O)`, `O.bit(y)` | an oracle of the text; an entry O in phase form with the angle pi, in bit form |
| `inv(W)`, `ctrl(c, W)`, `W^r` | the flags INV and CTRL, the power of an entry W |
| `word N = W` | a word of the text |
| `for` | unrolled at compile time |
| `if b: W`, `if O(m): W` | an entry IF in the form EQ, in the form RULE |
| `grover`, `qpe`, `amplify` | their expansions in the words above |

Data comes from the host by name: a function for each `lift`, a Hamiltonian as a list of terms for `evolve`,
numbers for angles. A line of a condition that computes on the host, such as `E = energy_of(m)`, is evaluated
on the bits of each run. The H6 program of the language specification compiles as it stands
(`runtime/qisa2/h6.mro`): 21 qubits, 11 classical bits, 5 words, 943 entries. A `task` is a dialogue of the
host and runs there.
