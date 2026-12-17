#!/usr/bin/env node
// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// QNative for AI agents: an MCP server (Model Context Protocol) whose tools are the QNative functions. An agent
// (Claude, ChatGPT, Cursor, ...) runs quantum circuits, finds molecular energies with VQE, evolves spins in time and
// solves optimization problems with QAOA by calling them. Everything runs here, on libqarm compiled to
// WebAssembly (bindings/js), on an exact simulator: nothing is sent anywhere.
//
//   node server.mjs                 MCP over stdio, for a client that starts the server (Claude Desktop, Claude
//                                   Code, Cursor, ...)
//   node server.mjs --http [PORT]   MCP over HTTP ("streamable HTTP", JSON responses) on 127.0.0.1:PORT (8765),
//                                   path /mcp; --host ADDRESS to listen elsewhere
//
// Node.js 18 or later, and nothing to install: the protocol is implemented here, and libqarm.js, wasi.js and
// libqarm.wasm are found beside this file or in ../js. The tools are the same functions, with the same arguments,
// as the Excel add-in and the PostgreSQL extension (bindings/core). tests/test_mcp.py checks the server.
import { createServer } from "node:http";
import { existsSync, realpathSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createInterface } from "node:readline";

const HERE = dirname(fileURLToPath(import.meta.url));
const LIBDIR = existsSync(join(HERE, "libqarm.js")) ? HERE : join(HERE, "..", "js");
const { Library } = await import(pathToFileURL(join(LIBDIR, "libqarm.js")).href);

export const VERSION = "1.0.0";
const PROTOCOLS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
const MAX_CHECK_BITS = 16;                        // QAOA's answer is checked against every choice up to this size
const MAX_MOLECULE_QUBITS = 12;                   // quantum_molecule runs VQE up to this size (LiH in full; seconds)

// ------------------------------------------------------------------------------------------- the language, briefly
const CIRCUIT = "Gates separated by semicolons, each a name and its qubits (numbered from 0), an angle in radians " +
  "last: 'h 0; cx 0 1; ry 1 pi/2'. Gates: x y z h s sdg t tdg sx (one qubit), rx ry rz (a qubit and an angle), " +
  "cx cz swap (two qubits; cx: control first), ccx (two controls, then the target). 'h 0-7' applies a one-qubit " +
  "gate to each qubit of a range; 'qft 0-7' and 'iqft 0-7' are the quantum Fourier transform of a range (qubit 0 " +
  "its lowest bit) and its inverse. Oracles: 'oracle 0-7 8-11' adds f(x) to qubits 8-11 (XOR), x the number on " +
  "qubits 0-7; 'phase 0-4' multiplies by -1 where f(x) = 1; f's values f(0), f(1), ... are the 'oracle' argument " +
  "(one list, or rows with a column per oracle, named by a last number: 'oracle 0-7 8-11 2'). Every qubit starts " +
  "at 0 and every qubit is measured at the end. Up to 24 qubits.";
const OUTCOME = "An outcome is the measured bits with qubit 0 LAST (as Qiskit writes it): after 'x 0' on 3 qubits " +
  "the outcome is '001'.";
const HAMILTONIAN = "A sum of terms separated by semicolons, each a Pauli string and its coefficient: " +
  "'ZZ -1; XI 0.5; IX 0.5'. One letter (I, X, Y, Z) for each qubit; the LAST letter is qubit 0. All strings of a " +
  "Hamiltonian have the same length. A string of only I is a constant.";
const ANSATZ = "A circuit with parameters p0, p1, ...: 'ry 0 p0; ry 1 p1; cx 0 1'. 'ry q p0 s' and 'rz q p0 s' rotate " +
  "by s * p0 (RY(t) = exp(-i t Y / 2)); 'rot P p0 s' applies exp(-i s p0 P) for a Pauli string P. Gates without " +
  "parameters (x, h, cx, cz) are allowed.";
const COST = "Bits x0, x1, ... (each 0 or 1); a cost to make as small as possible. As rows [i, j, w]: w is added when " +
  "bits i and j are both 1; a row [i, i, w] adds w when bit i is 1 (a QUBO). Rows that name the same bits add up. " +
  "Rules become penalties P, larger than anything breaking the rule could gain: 'never i and j together' is " +
  "[i, j, P]; 'if i then j' is [i, i, P] and [i, j, -P]; 'exactly k of a group' is [i, i, P(1 - 2k)] for each i of " +
  "the group and [i, j, 2P] for each pair in it. Up to 20 bits.";

const GUIDE = `# QNative: quantum computing for agents

The tools run quantum programs on an exact simulator of a quantum computer, on this computer. Use them to show or
explain quantum effects, to compute what a quantum algorithm gives, to find ground-state energies of small
molecules or spin models, and to solve small yes/no optimization problems with QAOA.

## Circuits (quantum_circuit)
${CIRCUIT}
${OUTCOME}

Examples: a Bell pair 'h 0; cx 0 1' gives 00 and 11, half each. Three-qubit GHZ: 'h 0; cx 0 1; cx 1 2'.
Grover on 2 qubits, marking 11: 'h 0; h 1; cz 0 1; h 0; h 1; x 0; x 1; cz 0 1; x 0; x 1; h 0; h 1' gives 11 always.
The same with oracles: 'h 0-1; phase 0-1 2; h 0-1; phase 0-1; h 0-1' with oracle [[0, 0], [1, 0], [1, 0], [1, 1]]
(column 1, 0 1 1 1, reflects about the start; column 2 marks x = 3) gives 11 always.
Shor's period finding for 15: 'h 0-7; oracle 0-7 8-11; iqft 0-7' with oracle [7^x mod 15 for x = 0 .. 255]: the
low 8 bits of every outcome are 0, 64, 128 or 192 (multiples of 256/r, so the period r is 4, and 15 = 3 x 5).

## Hamiltonians (quantum_energy, quantum_vqe, quantum_evolve)
${HAMILTONIAN}

The hydrogen molecule at its bond length, on 2 qubits:
'II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312', with the ansatz 'ry 0 p0; x 1; cx 0 1':
its lowest energy is -1.137306 Hartree, the exact value in this basis.

## Molecules (quantum_molecule)
Give the atoms and their positions in Angstrom; the tool does the chemistry (Hartree-Fock in STO-3G or 6-31G, H to
Ar) and VQE with the UCCSD ansatz. Water, [['O', 0, 0, 0.1173], ['H', 0, 0.7572, -0.4692], ['H', 0, -0.7572, -0.4692]],
is 14 qubits in full; with active_electrons 4 and active_orbitals 4 it is 8 qubits and its energy is -74.970454
Hartree (Hartree-Fock: -74.963023). To draw a dissociation curve, call it for each distance. The result compares
with Hartree-Fock: the difference is the correlation energy, what quantum computers are meant to capture.

## Ansätze
${ANSATZ}

## Optimization (quantum_optimize)
${COST}

Example: four projects with values 5, 4, 3, 6, choose exactly two (P = 10, k = 2): the rows
[i, i, -value_i - 30] for each project and [i, j, 20] for each pair. The answer is projects 0 and 3.
Pass 'names' to get the chosen items by name. Up to ${MAX_CHECK_BITS} bits the tool also tries every choice and says
whether QAOA found the best one.

## What to tell the user
These are simulations of small quantum computers, exact up to the sampling of shots. Problems of this size are
solved faster by ordinary computers; the value is in seeing how a question becomes a quantum program. The same
programs run on real quantum hardware (IBM Quantum) with QNative's Excel add-in, PostgreSQL extension or libqarm:
https://docs.qnative.site/
`;

// ------------------------------------------------------------------------------------------------- the tools
// the oracle argument as the core reads it: a list is one table (a row), rows are a column per oracle
const oracleOf = (o) => (o == null || !o.length ? undefined : Array.isArray(o[0]) ? o : [o]);
const num = { type: "number" };
const int = (min, max, d) => ({ type: "integer", minimum: min, maximum: max, ...(d ? { description: d } : {}) });
const str = (d) => ({ type: "string", description: d });
const numbers = (d) => ({ type: "array", items: num, description: d });

const TOOLS = [
  {
    name: "quantum_circuit",
    title: "Run a quantum circuit",
    description: "Runs a quantum circuit many times (shots) and counts each measured outcome. " + CIRCUIT + " " + OUTCOME,
    inputSchema: { type: "object", properties: {
      circuit: str("The gates, e.g. 'h 0; cx 0 1'"),
      shots: int(1, 1000000, "How many times the circuit runs (default 1000)"),
      outcomes: { type: "array", items: { type: "string" }, description: "Optional: the outcomes to report, each with its count (0 if it never came), e.g. ['00', '01', '10', '11']" },
      oracle: { type: "array", items: { anyOf: [{ type: "integer", minimum: 0 }, { type: "array", items: { type: "integer", minimum: 0 } }] },
                description: "Optional, for the circuit's oracle and phase lines: f(0), f(1), ... as a list (one oracle), or as rows with a column for each oracle. 2^n values for n input qubits; each fits in the output qubits (phase: 0 or 1)" } },
      required: ["circuit"], additionalProperties: false },
    outputSchema: { type: "object", properties: {
      counts: { type: "object", additionalProperties: { type: "integer" } }, shots: { type: "integer" }, qubits: { type: "integer" } },
      required: ["counts", "shots"] },
    annotations: { readOnlyHint: true, openWorldHint: false },
    run(q, a) {
      const counts = {};
      if (a.outcomes?.length) {                     // asked for: one count for each, in their order
        const r = q.QCOUNTS(a.circuit, a.shots, undefined, a.outcomes.map((o) => [String(o)]), oracleOf(a.oracle));
        asRows(r).forEach((row, i) => { counts[String(a.outcomes[i])] = row[0]; });
      } else {
        for (const [o, c] of asRows(q.QCOUNTS(a.circuit, a.shots, undefined, undefined, oracleOf(a.oracle))))
          if (o !== null && o !== "") counts[String(o)] = c;
      }
      const qubits = Object.keys(counts)[0]?.length ?? 0;
      const top = Object.entries(counts).sort((x, y) => y[1] - x[1]).slice(0, 8)
        .map(([o, c]) => `${o}: ${c}`).join(", ");
      return [{ counts, shots: a.shots ?? 1000, qubits },
              `${Object.keys(counts).length} outcome(s) in ${a.shots ?? 1000} shots (qubit 0 is the last bit): ${top}`];
    },
  },
  {
    name: "quantum_random",
    title: "Quantum random numbers",
    description: "Random numbers from 0 to 1 made by measuring qubits (on the simulator they are pseudo-random; the same " +
      "call is truly random on quantum hardware with QNative's other runtimes).",
    inputSchema: { type: "object", properties: { count: int(1, 4096, "How many numbers (default 1)") }, additionalProperties: false },
    outputSchema: { type: "object", properties: { numbers: numbers() }, required: ["numbers"] },
    annotations: { readOnlyHint: true, openWorldHint: false },
    run(q, a) {
      const n = a.count ?? 1;
      const r = q.QRAND(n, 1);
      const numbersOut = n === 1 ? [r] : asRows(r).map((row) => row[0]);
      return [{ numbers: numbersOut }, numbersOut.map((x) => x.toFixed(6)).join(", ")];
    },
  },
  {
    name: "quantum_energy",
    title: "Energy of a quantum state",
    description: "The expectation value <psi|H|psi> of a Hamiltonian (or any observable) in the state that an ansatz " +
      "prepares with the given parameters, computed exactly. Hamiltonian: " + HAMILTONIAN + " Ansatz: " + ANSATZ +
      " A circuit without parameters is an ansatz too: the mean of 'ZZ' in 'h 0; cx 0 1' is 1.",
    inputSchema: { type: "object", properties: {
      hamiltonian: str("The Hamiltonian or observable, e.g. 'ZZ -1; XI 0.5'"),
      ansatz: str("The circuit that prepares the state, e.g. 'ry 0 p0; cx 0 1'"),
      parameters: numbers("The values of p0, p1, ... (none for a circuit without parameters)") },
      required: ["hamiltonian", "ansatz"], additionalProperties: false },
    outputSchema: { type: "object", properties: { energy: num }, required: ["energy"] },
    annotations: { readOnlyHint: true, openWorldHint: false },
    run(q, a) {
      const e = q.QENERGY(a.hamiltonian, a.ansatz, a.parameters?.length ? a.parameters : undefined);
      return [{ energy: e }, `energy ${e}`];
    },
  },
  {
    name: "quantum_vqe",
    title: "Lowest energy (VQE)",
    description: "The variational quantum eigensolver: finds the parameters of an ansatz that give the lowest energy " +
      "of a Hamiltonian, and that energy. Use it for the ground state of a small molecule or spin model. Hamiltonian: " +
      HAMILTONIAN + " Ansatz: " + ANSATZ + " Example: H2, 'II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312' " +
      "with 'ry 0 p0; x 1; cx 0 1' gives -1.137306 Hartree.",
    inputSchema: { type: "object", properties: {
      hamiltonian: str("The Hamiltonian, e.g. 'ZZ 1; XI 0.5; IX 0.5'"),
      ansatz: str("The circuit with parameters p0, p1, ..., e.g. 'ry 0 p0; ry 1 p1; cx 0 1'"),
      start: numbers("Optional starting values of the parameters (default all 0)") },
      required: ["hamiltonian", "ansatz"], additionalProperties: false },
    outputSchema: { type: "object", properties: { energy: num, parameters: numbers() }, required: ["energy", "parameters"] },
    annotations: { readOnlyHint: true, openWorldHint: false },
    run(q, a) {
      const r = asRows(q.QVQE(a.hamiltonian, a.ansatz, a.start?.length ? a.start : undefined))[0];
      const out = { energy: r[0], parameters: r.slice(1).filter((x) => typeof x === "number") };
      return [out, `lowest energy ${out.energy} at parameters [${out.parameters.map((x) => x.toFixed(6)).join(", ")}]`];
    },
  },
  {
    name: "quantum_evolve",
    title: "Time evolution",
    description: "Evolves a quantum system in time under a Hamiltonian, from a basis state, and gives an observable's " +
      "mean value at each time, with a guaranteed error bound. Hamiltonian and observable: " + HAMILTONIAN +
      " Example: four spins in a chain with a transverse field, 'IIZZ -1; IZZI -1; ZZII -1; IIIX -0.9; IIXI -0.9; " +
      "IXII -0.9; XIII -0.9', observable 'IIIZ 0.25; IIZI 0.25; IZII 0.25; ZIII 0.25' (the mean magnetization).",
    inputSchema: { type: "object", properties: {
      hamiltonian: str("The Hamiltonian, e.g. 'X 1'"),
      observable: str("What to measure at each time, e.g. 'Z'"),
      times: numbers("The times, e.g. [0, 0.5, 1, 1.5]"),
      initial: str("Optional: the starting basis state as bits, qubit 0 last, e.g. '0101' (default all 0)") },
      required: ["hamiltonian", "observable", "times"], additionalProperties: false },
    outputSchema: { type: "object", properties: { times: numbers(), values: numbers() }, required: ["times", "values"] },
    annotations: { readOnlyHint: true, openWorldHint: false },
    run(q, a) {
      const r = q.QEVOLVE(a.hamiltonian, a.observable, a.times, a.initial);
      const values = Array.isArray(r) ? asRows(r)[0] : [r];
      return [{ times: a.times, values }, a.times.map((t, i) => `t=${t}: ${values[i]}`).join(", ")];
    },
  },
  {
    name: "quantum_optimize",
    title: "Optimize with QAOA",
    description: "Finds the yes/no choice (bits) that makes a cost smallest, with the quantum approximate optimization " +
      "algorithm (QAOA): which items to pick, which assets to hold, how to split a graph. " + COST +
      " Give 'names' to get the chosen items by name. Up to " + MAX_CHECK_BITS + " bits the result says whether QAOA's " +
      "answer is the best of all choices (checked by trying every one).",
    inputSchema: { type: "object", properties: {
      cost: { type: "array", items: { type: "array", items: num, minItems: 3, maxItems: 3 },
              description: "The cost as rows [i, j, w]: w when bits i and j are both 1; [i, i, w]: w when bit i is 1" },
      names: { type: "array", items: { type: "string" }, description: "Optional: a name for each bit, in order (bit 0 first)" },
      layers: int(1, 32, "QAOA layers (default 3)"),
      shots: int(1, 1000000, "Measurements of the trained circuit (default 1000)") },
      required: ["cost"], additionalProperties: false },
    outputSchema: { type: "object", properties: {
      bits: { type: "string" }, chosen: { type: "array", items: { type: ["integer", "string"] } }, cost: num,
      share: num, mean: num, best_possible_cost: num, optimal: { type: "boolean" } },
      required: ["bits", "chosen", "cost"] },
    annotations: { readOnlyHint: true, openWorldHint: false },
    run(q, a) {
      const rows = a.cost.map((r) => r.map(Number));
      for (const [i, j] of rows)
        if (!Number.isInteger(i) || !Number.isInteger(j) || i < 0 || j < 0) throw new Error("cost: i and j are bit numbers: integers from 0");
      const r = asRows(q.QAOA(rows, a.layers, a.shots))[0];
      const bits = String(r[0]);
      const n = bits.length;
      const ones = [...bits].reverse().map((b, i) => (b === "1" ? i : -1)).filter((i) => i >= 0);
      const out = { bits, chosen: a.names ? ones.map((i) => a.names[i] ?? i) : ones, cost: r[1], share: r[2], mean: r[3] };
      const nbits = Math.max(n, ...rows.map(([i, j]) => Math.max(i, j) + 1));
      if (nbits <= MAX_CHECK_BITS) {
        let best = Infinity;
        for (let x = 0; x < 1 << nbits; x++) {
          let c = 0;
          for (const [i, j, w] of rows) if ((x >> i) & 1 && (x >> j) & 1) c += w;
          if (c < best) best = c;
        }
        out.best_possible_cost = best;
        out.optimal = Math.abs(out.cost - best) <= 1e-9 * Math.max(1, Math.abs(best));
      }
      const what = a.names ? out.chosen.join(", ") || "(none)" : `bits ${ones.join(", ") || "(none)"}`;
      const check = out.optimal === undefined ? "" : out.optimal ? "; this is the best of all choices"
        : `; the best possible cost is ${out.best_possible_cost}, so QAOA missed it (try more layers)`;
      return [out, `chosen: ${what} (bits ${bits}, bit 0 last); cost ${out.cost}${check}`];
    },
  },
  {
    name: "quantum_molecule",
    title: "A molecule's energy from its atoms",
    description: "Quantum chemistry from a molecule's geometry: a Hartree-Fock calculation (basis sets STO-3G or 6-31G, " +
      "elements H to Ar), the molecule's Hamiltonian on qubits, and its ground-state energy by VQE with the UCCSD ansatz. " +
      "Atoms are [element, x, y, z] in Angstrom. Energies are in Hartree and include the nuclear repulsion. VQE runs up to " +
      MAX_MOLECULE_QUBITS + " qubits (two for each active orbital; the parity mapping saves two): for a larger molecule " +
      "give an active space, active_electrons in active_orbitals, e.g. 4 and 4 for water; the electrons outside it stay " +
      "in their Hartree-Fock orbitals. Examples: H2 [['H',0,0,0],['H',0,0,0.735]] gives -1.137306; LiH " +
      "[['Li',0,0,0],['H',0,0,1.5949]] gives -7.8824. Set hamiltonian to true to also get the Hamiltonian and the ansatz " +
      "as text, for quantum_energy, quantum_vqe and quantum_evolve.",
    inputSchema: { type: "object", properties: {
      atoms: { type: "array", minItems: 1, maxItems: 64, description: "Each atom: [element, x, y, z], e.g. ['O', 0, 0, 0.1173]",
               items: { type: "array", minItems: 4, maxItems: 4, items: {} } },
      basis: { type: "string", enum: ["sto-3g", "6-31g"], description: "The basis set (default sto-3g)" },
      mapping: { type: "string", enum: ["jordan-wigner", "parity", "bravyi-kitaev"], description: "Fermions to qubits (default jordan-wigner)" },
      charge: int(-20, 20, "The molecule's charge (default 0)"),
      multiplicity: int(1, 20, "2S + 1: 1 with all electrons paired, 2 with one unpaired, ... (default: 1, or 2 for an odd number)"),
      active_electrons: int(1, 64, "Electrons of the active space (default all)"),
      active_orbitals: int(1, 32, "Orbitals of the active space (default all); two qubits each"),
      hamiltonian: { type: "boolean", description: "Also return the Hamiltonian and the UCCSD ansatz as text" } },
      required: ["atoms"], additionalProperties: false },
    outputSchema: { type: "object", properties: {
      qubits: num, pauli_terms: num, electrons: num, orbitals: num, hartree_fock_energy: num, nuclear_repulsion: num,
      energy: num, correlation_energy: num, parameters: num, hamiltonian: { type: "string" }, ansatz: { type: "string" } },
      required: ["qubits", "pauli_terms", "electrons", "orbitals", "hartree_fock_energy", "nuclear_repulsion"] },
    annotations: { readOnlyHint: true, openWorldHint: false },
    run(q, a) {
      const options = [a.basis, a.mapping].filter(Boolean).join(" ");
      const args = [a.charge, a.multiplicity, a.active_electrons, a.active_orbitals];
      const info = Object.fromEntries(asRows(q.QMOLECULE(a.atoms, (options + " info").trim(), ...args)));
      const out = { qubits: info.qubits, pauli_terms: info["Pauli terms"], electrons: info["active electrons"],
                    orbitals: info["active orbitals"], hartree_fock_energy: info["Hartree-Fock energy"],
                    nuclear_repulsion: info["nuclear repulsion"] };
      let text = `${out.electrons} electrons in ${out.orbitals} orbitals: ${out.qubits} qubits, ${out.pauli_terms} Pauli terms; ` +
                 `Hartree-Fock energy ${out.hartree_fock_energy.toFixed(6)} Ha`;
      if (out.qubits > MAX_MOLECULE_QUBITS && !a.hamiltonian) {
        return [out, text + `. VQE runs up to ${MAX_MOLECULE_QUBITS} qubits here: give an active space (active_electrons and ` +
                "active_orbitals), or the parity mapping to save two qubits"];
      }
      const h = asRows(q.QMOLECULE(a.atoms, options || undefined, ...args));
      const multiplicity = a.multiplicity ?? 1 + (info.electrons & 1);
      const ansatz = asRows(q.QUCCSD(out.electrons, out.orbitals, a.mapping, multiplicity));
      if (out.qubits <= MAX_MOLECULE_QUBITS) {
        const v = asRows(q.QVQE(h, ansatz))[0];
        out.energy = v[0];
        out.correlation_energy = v[0] - out.hartree_fock_energy;
        out.parameters = v.length - 1;
        text += `; energy by VQE with UCCSD (${out.parameters} parameters) ${out.energy.toFixed(6)} Ha, ` +
                `${(1000 * out.correlation_energy).toFixed(3)} mHa below Hartree-Fock`;
      }
      if (a.hamiltonian) {
        out.hamiltonian = h.map((r) => `${r[0]} ${r[1]}`).join("; ");
        out.ansatz = ansatz.map((r) => r[0]).join("; ");
      }
      return [out, text];
    },
  },
  {
    name: "quantum_error_correction",
    title: "Quantum error correction",
    description: "Keeps one logical qubit in an error-correcting code (the repetition code, or the distance-3 surface " +
      "code) for rounds of stabilizer measurements on a simulator with noise, corrects it with a matching decoder, and " +
      "gives how often it still came out wrong (the logical error rate). Comparing distances at one error rate shows " +
      "whether a code helps there: below the threshold a larger distance is better. Physical error rate p: two-qubit " +
      "gates and readout fail with p, one-qubit gates with p/10.",
    inputSchema: { type: "object", properties: {
      code: { type: "string", enum: ["repetition", "surface"], description: "The code" },
      distance: int(2, 12, "The code's distance: repetition 2 to 12, surface 3"),
      error_rate: { type: "number", minimum: 0, maximum: 0.5, description: "The physical error rate p (default 0.01)" },
      rounds: int(1, 63, "Rounds of stabilizer measurements (default: the distance)"),
      shots: int(1, 1000000, "Times the experiment is run (default 10000)") },
      required: ["code", "distance"], additionalProperties: false },
    outputSchema: { type: "object", properties: { logical_error_rate: num, standard_error: num, physical_error_rate: num },
      required: ["logical_error_rate", "standard_error"] },
    annotations: { readOnlyHint: true, openWorldHint: false },
    run(q, a) {
      const p = a.error_rate ?? 0.01;
      const r = asRows(q.QEC(a.code, a.distance, a.rounds, p, a.shots))[0];
      const out = { logical_error_rate: r[0], standard_error: r[1], physical_error_rate: p };
      const vs = r[0] < p ? "below" : "not below";
      return [out, `${a.code} code, distance ${a.distance}, physical error rate ${p}: the logical qubit came out wrong ` +
        `in ${(100 * r[0]).toPrecision(3)}% of the shots (± ${(100 * r[1]).toPrecision(2)}%), ${vs} the physical rate`];
    },
  },
  {
    name: "qnative_info",
    title: "About QNative",
    description: "The version of the QNative runtime and what it runs on.",
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
    outputSchema: { type: "object", properties: { info: { type: "string" } }, required: ["info"] },
    annotations: { readOnlyHint: true, openWorldHint: false },
    run(q) {
      const info = `QNative MCP server ${VERSION}; ${q.QNATIVE()}`;
      return [{ info }, info];
    },
  },
];

function asRows(r) {
  return Array.isArray(r) ? r.map((row) => (Array.isArray(row) ? row : [row])) : [[r]];
}

// ------------------------------------------------------------------------------------------------- the protocol
const RESOURCES = [{ uri: "qnative://guide", name: "guide", title: "How to use the QNative tools",
                     description: "The circuit, Hamiltonian and cost language, with examples", mimeType: "text/markdown" }];

export async function makeServer(options = {}) {
  const q = await Library.load(join(LIBDIR, "libqarm.wasm"),
                               { onMessage: null, host: "MCP", env: options.env || {} });
  const byName = Object.fromEntries(TOOLS.map((t) => [t.name, t]));
  const ok = (id, result) => ({ jsonrpc: "2.0", id, result });
  const fail = (id, code, message) => ({ jsonrpc: "2.0", id, error: { code, message } });

  /** One JSON-RPC message: its response, or null for a notification. */
  return function handle(msg) {
    if (!msg || msg.jsonrpc !== "2.0" || typeof msg.method !== "string")
      return msg && msg.id !== undefined ? fail(msg.id ?? null, -32600, "invalid request") : null;
    const { id, method, params = {} } = msg;
    if (id === undefined) return null;                // notifications: initialized, cancelled, ...
    switch (method) {
      case "initialize":
        return ok(id, {
          protocolVersion: PROTOCOLS.includes(params.protocolVersion) ? params.protocolVersion : PROTOCOLS[0],
          capabilities: { tools: { listChanged: false }, resources: { listChanged: false } },
          serverInfo: { name: "qnative", title: "QNative quantum computing", version: VERSION },
          instructions: "Quantum computing tools on an exact simulator: run circuits, find ground-state energies " +
            "(VQE), also of a molecule from its atoms' positions, evolve spins in time, and solve yes/no optimization " +
            "problems (QAOA). Read the resource " +
            "qnative://guide for the circuit, Hamiltonian and cost language. Qubit 0 is the LAST character of an " +
            "outcome or a Pauli string.",
        });
      case "ping":
        return ok(id, {});
      case "tools/list":
        return ok(id, { tools: TOOLS.map(({ run, ...t }) => t) });
      case "tools/call": {
        const t = byName[params.name];
        if (!t) return fail(id, -32602, `unknown tool: ${params.name}`);
        try {
          const args = params.arguments || {};
          for (const k of t.inputSchema.required || [])
            if (args[k] === undefined || args[k] === null) throw new Error(`${k} is required`);
          const [structured, summary] = t.run(q, args);
          return ok(id, { content: [{ type: "text", text: summary + "\n" + JSON.stringify(structured) }],
                          structuredContent: structured, isError: false });
        } catch (e) {
          const why = e && e.message ? e.message : String(e);
          return ok(id, { content: [{ type: "text", text: `${params.name}: ${why}` }], isError: true });
        }
      }
      case "resources/list":
        return ok(id, { resources: RESOURCES });
      case "resources/templates/list":
        return ok(id, { resourceTemplates: [] });
      case "resources/read":
        if (params.uri !== "qnative://guide") return fail(id, -32002, `resource not found: ${params.uri}`);
        return ok(id, { contents: [{ uri: "qnative://guide", mimeType: "text/markdown", text: GUIDE }] });
      case "prompts/list":
        return ok(id, { prompts: [] });
      default:
        return fail(id, -32601, `method not found: ${method}`);
    }
  };
}

function reply(handle, body) {
  if (Array.isArray(body)) {
    const out = body.map(handle).filter(Boolean);
    return out.length ? out : null;
  }
  return handle(body);
}

async function stdio() {
  const handle = await makeServer({ env: seedEnv() });
  const rl = createInterface({ input: process.stdin, crlfDelay: Infinity });
  rl.on("line", (line) => {
    if (!line.trim()) return;
    let out;
    try { out = reply(handle, JSON.parse(line)); } catch { out = { jsonrpc: "2.0", id: null, error: { code: -32700, message: "parse error" } }; }
    if (out) process.stdout.write(JSON.stringify(out) + "\n");
  });
  rl.on("close", () => process.exit(0));
}

async function http(port, host) {
  const handle = await makeServer({ env: seedEnv() });
  const server = createServer((req, res) => {
    const send = (code, body, headers = {}) => {
      res.writeHead(code, { "Content-Type": "application/json", ...headers });
      res.end(body === undefined ? "" : JSON.stringify(body));
    };
    const origin = req.headers.origin;            // a web page may not reach a server on this computer
    if (origin && !/^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/.test(origin) && host === "127.0.0.1")
      return send(403, { error: "origin not allowed" });
    if (new URL(req.url, "http://x").pathname !== "/mcp") return send(404, { error: "not found: the endpoint is /mcp" });
    if (req.method === "DELETE") return send(200);
    if (req.method !== "POST") return send(405, { error: "POST JSON-RPC to /mcp" }, { Allow: "POST" });
    let data = "";
    req.on("data", (c) => { data += c; if (data.length > 4e6) req.destroy(); });
    req.on("end", () => {
      let body;
      try { body = JSON.parse(data); } catch { return send(400, { jsonrpc: "2.0", id: null, error: { code: -32700, message: "parse error" } }); }
      const out = reply(handle, body);
      if (!out) return send(202);
      send(200, out);
    });
  });
  server.listen(port, host, () => process.stderr.write(`QNative MCP server on http://${host}:${port}/mcp\n`));
}

function seedEnv() {
  return process.env.QARM_SEED ? { QARM_SEED: process.env.QARM_SEED } : {};
}

function isMain() {                              // run as a program, not imported (paths can go through links)
  try { return !!process.argv[1] && realpathSync(fileURLToPath(import.meta.url)) === realpathSync(process.argv[1]); }
  catch { return false; }
}

if (isMain()) {
  const args = process.argv.slice(2);
  const i = args.indexOf("--http");
  if (i >= 0) {
    const port = Number(args[i + 1]) || 8765;
    const h = args.indexOf("--host");
    http(port, h >= 0 ? args[h + 1] : "127.0.0.1");
  } else {
    stdio();
  }
}
