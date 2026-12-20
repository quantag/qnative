// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH

// Package qnative is the QNative functions in Go: the same functions, with the same arguments and results, as the
// Excel add-in, the PostgreSQL extension, C#, Java and Rust, on libqarm (the module has it for Windows x64, Linux x64
// and ARM64, and macOS).
//
//	counts, err := qnative.Counts("h 0; cx 0 1", 1000)          // map[00:507 11:493]
//	h2, err := qnative.VQE("II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312",
//		"ry 0 p0; x 1; cx 0 1")                                  // h2.Energy: -1.137306
//	best, err := qnative.QAOA([]qnative.Term{{0, 1, 2}, {0, 0, -1}, {1, 1, -1}}) // best.Bits: the lowest cost
//
// Circuits, Hamiltonians and costs are written as on https://docs.qnative.site/functions/language.html. The backend
// is an option of each function (Backend): exact (the default), simulator, or ibm and qdmi (a quantum computer, set up
// in the config.json that QARM_CONFIG names). libqarm runs one call at a time; calls from several goroutines take
// turns.
//
// A program carries libqarm for its system, with no cgo and no C compiler: at the first call it is copied to a folder
// of its own in the temporary directory (qnative-<version>-<system>-...; kept for the next run) and loaded from there.
// The environment variable QNATIVE_LIBRARY names another library file to load instead.
package qnative

import (
	"fmt"
	"sort"
	"strconv"
	"strings"
)

// Functions is the QNative functions, in the core's order.
var Functions = []string{"QNATIVE", "QRAND", "QCOUNTS", "QENERGY", "QVQE", "QEVOLVE", "QAOA", "QMOLECULE", "QUCCSD",
	"QEC", "QANNEAL", "QRESULT", "QLATTICE", "QSEARCH", "QMIN", "QCOUNT", "QPERIOD", "QAMPEST", "QCOLLISION", "QSIMON", "QBV"}

// ------------------------------------------------------------------------------------------------ results and errors

// Error is a call that could not run: the reason, as the Excel add-in and the SQL extension give it.
type Error struct{ Reason string }

func (e *Error) Error() string { return e.Reason }

func errorf(format string, a ...any) error { return &Error{fmt.Sprintf(format, a...)} }

// Kind is what a Cell holds.
type Kind int

const (
	Empty  Kind = iota // an empty cell
	Number             // a number
	Text               // text
	Bad                // an error, as Excel's #VALUE! or #NUM!
)

// Cell is a cell of a result (or of an argument), as the core gives it.
type Cell struct {
	Kind Kind
	Num  float64
	Text string // the text; for Bad, why: "a value that cannot be used" or "no memory"
}

// Num1 is a cell with a number; Text1 one with text.
func Num1(x float64) Cell { return Cell{Kind: Number, Num: x} }

// Text1 is a cell with text.
func Text1(s string) Cell { return Cell{Kind: Text, Text: s} }

// Float is the number, or an error saying why there is none (an empty cell is NaN).
func (c Cell) Float() (float64, error) {
	switch c.Kind {
	case Number:
		return c.Num, nil
	case Bad:
		return 0, &Error{c.Text}
	case Text:
		x, err := strconv.ParseFloat(strings.TrimSpace(c.Text), 64)
		if err != nil {
			return 0, errorf("not a number: %s", c.Text)
		}
		return x, nil
	}
	return nan(), nil
}

// String is the text (a number as it is written: 1001, 0.5), or "" for an empty cell.
func (c Cell) String() string {
	switch c.Kind {
	case Text:
		return c.Text
	case Number:
		return number(c.Num)
	case Bad:
		return "#ERROR(" + c.Text + ")"
	}
	return ""
}

// VQEResult is the lowest energy VQE found, and the parameters p0, p1, ... that give it.
type VQEResult struct {
	Energy     float64
	Parameters []float64
}

// Term is a row of a QAOA cost: W is added when bits I and J are both 1; with I == J, when bit I is 1.
type Term struct {
	I, J int
	W    float64
}

// QAOAResult is what QAOA found: the bits with the lowest cost (bit 0 the last character: "1001" is bits 0 and 3),
// their cost, their share of the shots (0 to 1), and the mean cost of all the shots.
type QAOAResult struct {
	Bits  string
	Cost  float64
	Share float64
	Mean  float64
}

// Ones is the numbers of the bits that are 1, from bit 0 up.
func (r QAOAResult) Ones() []int {
	var ones []int
	for i := 0; i < len(r.Bits); i++ {
		if r.Bits[len(r.Bits)-1-i] == '1' {
			ones = append(ones, i)
		}
	}
	return ones
}

// Chosen is the items whose bits are 1, for a cost whose bit i is items[i].
func Chosen[T any](r QAOAResult, items []T) []T {
	var out []T
	for _, i := range r.Ones() {
		if i < len(items) {
			out = append(out, items[i])
		}
	}
	return out
}

// QECResult is how often a logical qubit in a code still came out wrong after correction, and the standard error of
// that rate.
type QECResult struct {
	Rate          float64
	StandardError float64
}

// Atom is an atom of a molecule: its element (H to Ar) and its position, in Angstrom (or Bohr with the option Bohr).
type Atom struct {
	Element string
	X, Y, Z float64
}

// Molecule is a molecule on qubits (NewMolecule): its Hamiltonian for VQE, Energy and Evolve (in Hartree, the nuclear repulsion
// included), the active electrons and orbitals, and the Hartree-Fock energy to compare with.
type Molecule struct {
	Hamiltonian      string  // as the functions take it: "IIII -0.0906; IIIZ 0.1722; ..."
	Electrons        int     // the electrons of the active space
	Orbitals         int     // the orbitals of the active space
	Qubits           int     // the qubits of the Hamiltonian
	Terms            int     // its Pauli terms
	HartreeFock      float64 // the Hartree-Fock energy, in Hartree: what VQE improves on
	NuclearRepulsion float64 // the repulsion of the nuclei, in Hartree (it is in the Hamiltonian)
	Mapping          string  // jordan-wigner, parity or bravyi-kitaev
	Multiplicity     int     // 1 with no unpaired electrons, 2 with one, ...
}

// UCCSD is the UCCSD ansatz for this molecule: qnative.VQE(m.Hamiltonian, ansatz).
func (m Molecule) UCCSD() (string, error) {
	return UCCSD(m.Electrons, m.Orbitals, Mapping(m.Mapping), Multiplicity(m.Multiplicity))
}

// PauliTerm is a term of a Hamiltonian: a Pauli string (qubit 0 last) and its coefficient.
type PauliTerm struct {
	Pauli string
	Coef  float64
}

// ------------------------------------------------------------------------------------------------ options

// Option is an optional argument of a function; each left out has the function's default. An option a function has
// no use for is ignored.
type Option func(*options)

type options struct {
	backend, initial, noise, basis, mapping, excitations *string
	shots, layers, iterations, rounds                    *int
	charge, multiplicity, electrons, orbitals            *int
	accuracy                                             *float64
	start                                                []float64
	bohr, frozenCore                                     bool
}

func gather(opts []Option) *options {
	o := &options{}
	for _, f := range opts {
		if f != nil {
			f(o)
		}
	}
	return o
}

func str(s string) *string { return &s }
func num(n int) *int       { return &n }

// Backend is where to run: "exact" (the default), "simulator" (with noise: "simulator 0.01"), "ibm" or "qdmi".
func Backend(b string) Option { return func(o *options) { o.backend = str(b) } }

// Shots is how many times a circuit is run: Counts' and QAOA's measurements; Energy estimated from shots; QEC's runs.
func Shots(n int) Option { return func(o *options) { o.shots = num(n) } }

// Layers is QAOA's layers.
func Layers(n int) Option { return func(o *options) { o.layers = num(n) } }

// Iterations is the most optimizer steps of VQE and QAOA.
func Iterations(n int) Option { return func(o *options) { o.iterations = num(n) } }

// Accuracy is Evolve's accuracy.
func Accuracy(a float64) Option { return func(o *options) { o.accuracy = &a } }

// Initial is Evolve's initial basis state (bits, qubit 0 last).
func Initial(bits string) Option { return func(o *options) { o.initial = str(bits) } }

// Start is VQE's start parameters.
func Start(p ...float64) Option { return func(o *options) { o.start = append([]float64(nil), p...) } }

// Rounds is QEC's rounds of stabilizer measurements (the default: the code's distance).
func Rounds(n int) Option { return func(o *options) { o.rounds = num(n) } }

// Basis is Molecule's basis set: "sto-3g" (the default) or "6-31g".
func Basis(b string) Option { return func(o *options) { o.basis = str(b) } }

// Mapping is how Molecule and UCCSD put electrons on qubits: "jordan-wigner" (the default), "parity" (two qubits
// fewer) or "bravyi-kitaev".
func Mapping(m string) Option { return func(o *options) { o.mapping = str(m) } }

// Charge is the molecule's charge (0).
func Charge(c int) Option { return func(o *options) { o.charge = num(c) } }

// Multiplicity is 1 with no unpaired electrons, 2 with one, ... (Molecule's default: 1, or 2 for an odd number of
// electrons).
func Multiplicity(m int) Option { return func(o *options) { o.multiplicity = num(m) } }

// Active is the active space of Molecule: electrons in orbitals (two qubits each); the default is all.
func Active(electrons, orbitals int) Option {
	return func(o *options) { o.electrons, o.orbitals = num(electrons), num(orbitals) }
}

// Bohr says Molecule's coordinates are in Bohr, not Angstrom.
func Bohr() Option { return func(o *options) { o.bohr = true } }

// FrozenCore keeps the atoms' inner shells out of Molecule's active space.
func FrozenCore() Option { return func(o *options) { o.frozenCore = true } }

// Excitations is UCCSD's excitations: "sd" (the default), "s" or "d".
func Excitations(e string) Option { return func(o *options) { o.excitations = str(e) } }

func optStr(s *string) any {
	if s == nil {
		return nil
	}
	return *s
}

func optInt(n *int) any {
	if n == nil {
		return nil
	}
	return *n
}

// ------------------------------------------------------------------------------------------------ the functions

// Info is QNATIVE: the version, the backend and the config file in use; with Backend, what that backend is and
// whether it can run.
func Info(opts ...Option) (string, error) {
	o := gather(opts)
	r, err := Call("QNATIVE", optStr(o.backend))
	return first(r).String(), err
}

// Random is QRAND: count random numbers from 0 to 1 from measured qubits (at most 4096 in one call).
func Random(count int, opts ...Option) ([]float64, error) {
	o := gather(opts)
	r, err := Call("QRAND", count, 1, optStr(o.backend))
	if err != nil {
		return nil, err
	}
	return floats(column(r))
}

// Counts is QCOUNTS: runs a circuit shots times; each outcome (qubit 0 last) and how often it came.
func Counts(circuit string, shots int, opts ...Option) (map[string]int, error) {
	o := gather(opts)
	r, err := Call("QCOUNTS", circuit, shots, optStr(o.backend))
	if err != nil {
		return nil, err
	}
	m := map[string]int{}
	for _, row := range r {
		if len(row) < 2 || row[0].String() == "" {
			continue
		}
		n, err := row[1].Float()
		if err != nil {
			return nil, err
		}
		m[row[0].String()] = int(n)
	}
	return m, nil
}

// CountsOf is QCOUNTS with the outcomes asked for: a count for each, in their order (0 if it never came).
func CountsOf(circuit string, outcomes []string, shots int, opts ...Option) ([]int, error) {
	o := gather(opts)
	r, err := Call("QCOUNTS", circuit, shots, optStr(o.backend), outcomes)
	if err != nil {
		return nil, err
	}
	x, err := floats(column(r))
	out := make([]int, len(x))
	for i, v := range x {
		out[i] = int(v)
	}
	return out, err
}

// Energy is QENERGY: the exact energy of a Hamiltonian in the state an ansatz prepares with the parameters; with
// Shots, estimated from that many measurements on the backend.
func Energy(hamiltonian, ansatz string, parameters []float64, opts ...Option) (float64, error) {
	o := gather(opts)
	var p any
	if len(parameters) > 0 {
		p = parameters
	}
	r, err := Call("QENERGY", hamiltonian, ansatz, p, optInt(o.shots), optStr(o.backend))
	if err != nil {
		return 0, err
	}
	return first(r).Float()
}

// Energies is QENERGY for each row of parameters: one energy for each.
func Energies(hamiltonian, ansatz string, parameters [][]float64, opts ...Option) ([]float64, error) {
	o := gather(opts)
	r, err := Call("QENERGY", hamiltonian, ansatz, parameters, optInt(o.shots), optStr(o.backend))
	if err != nil {
		return nil, err
	}
	return floats(column(r))
}

// VQE is QVQE: the lowest energy of a Hamiltonian over the ansatz's parameters, and those parameters (options: Start,
// Backend, Iterations).
func VQE(hamiltonian, ansatz string, opts ...Option) (VQEResult, error) {
	o := gather(opts)
	var start any
	if len(o.start) > 0 {
		start = o.start
	}
	r, err := Call("QVQE", hamiltonian, ansatz, start, optStr(o.backend), optInt(o.iterations))
	if err != nil {
		return VQEResult{}, err
	}
	if len(r) == 0 || len(r[0]) == 0 {
		return VQEResult{}, errorf("QVQE: no result")
	}
	e, err := r[0][0].Float()
	res := VQEResult{Energy: e, Parameters: []float64{}}
	for _, c := range r[0][1:] {
		if c.Kind == Number {
			res.Parameters = append(res.Parameters, c.Num)
		}
	}
	return res, err
}

// Evolve is QEVOLVE: the observable's value at each time, from |0...0> (options: Initial, Accuracy, Backend).
func Evolve(hamiltonian, observable string, times []float64, opts ...Option) ([]float64, error) {
	o := gather(opts)
	var acc any
	if o.accuracy != nil {
		acc = *o.accuracy
	}
	r, err := Call("QEVOLVE", hamiltonian, observable, times, optStr(o.initial), acc, optStr(o.backend))
	if err != nil {
		return nil, err
	}
	if len(r) == 0 {
		return nil, errorf("QEVOLVE: no result")
	}
	row := r[0]
	if len(row) > len(times) {
		row = row[:len(times)]
	}
	return floats(row)
}

// QAOA finds the bits x0, x1, ... that make a cost smallest (options: Layers, Shots, Backend, Iterations).
func QAOA(cost []Term, opts ...Option) (QAOAResult, error) {
	rows := make([][]float64, len(cost))
	for k, t := range cost {
		rows[k] = []float64{float64(t.I), float64(t.J), t.W}
	}
	return qaoa(rows, opts)
}

// QAOAText is QAOA with the cost as text: "0 1 2; 0 -1; 1 -1", or Pauli strings of I and Z with coefficients.
func QAOAText(cost string, opts ...Option) (QAOAResult, error) { return qaoa(cost, opts) }

func qaoa(cost any, opts []Option) (QAOAResult, error) {
	o := gather(opts)
	r, err := Call("QAOA", cost, optInt(o.layers), optInt(o.shots), optStr(o.backend), optInt(o.iterations))
	if err != nil {
		return QAOAResult{}, err
	}
	if len(r) == 0 || len(r[0]) < 4 {
		return QAOAResult{}, errorf("QAOA: no result")
	}
	x, err := floats(r[0][1:4])
	if err != nil {
		return QAOAResult{}, err
	}
	return QAOAResult{Bits: r[0][0].String(), Cost: x[0], Share: x[1], Mean: x[2]}, nil
}

// QEC keeps a logical qubit in a code ("repetition", distance 2 to 12, or "surface", distance 3) for as many rounds of
// stabilizer measurements as its distance (or Rounds), on the simulator with noise (a physical error rate such as
// "0.01", or "p2=0.01 readout=0.02"), corrects it by matching, and gives how often it still came out wrong (option:
// Shots).
func QEC(code string, distance int, noise string, opts ...Option) (QECResult, error) {
	o := gather(opts)
	r, err := Call("QEC", code, distance, optInt(o.rounds), noise, optInt(o.shots))
	if err != nil {
		return QECResult{}, err
	}
	if len(r) == 0 || len(r[0]) < 2 {
		return QECResult{}, errorf("QEC: no result")
	}
	x, err := floats(r[0][:2])
	if err != nil {
		return QECResult{}, err
	}
	return QECResult{Rate: x[0], StandardError: x[1]}, nil
}

// NewMolecule is QMOLECULE: a molecule's Hamiltonian on qubits from its atoms (a Hartree-Fock calculation, by default in
// the STO-3G basis set with the Jordan-Wigner mapping), for VQE, Energy and Evolve. Options: Basis, Mapping, Charge,
// Multiplicity, Active, Bohr, FrozenCore.
func NewMolecule(atoms []Atom, opts ...Option) (Molecule, error) {
	o := gather(opts)
	geometry := make([][]Cell, len(atoms))
	for k, a := range atoms {
		geometry[k] = []Cell{Text1(a.Element), Num1(a.X), Num1(a.Y), Num1(a.Z)}
	}
	var words []string
	for _, w := range []*string{o.basis, o.mapping} {
		if w != nil && *w != "" {
			words = append(words, *w)
		}
	}
	if o.bohr {
		words = append(words, "bohr")
	}
	if o.frozenCore {
		words = append(words, "frozen-core")
	}
	call := func(words []string) ([][]Cell, error) {
		var w any
		if len(words) > 0 {
			w = strings.Join(words, " ")
		}
		return Call("QMOLECULE", geometry, w, optInt(o.charge), optInt(o.multiplicity), optInt(o.electrons),
			optInt(o.orbitals))
	}
	h, err := call(words)
	if err != nil {
		return Molecule{}, err
	}
	info, err := call(append(words, "info"))
	if err != nil {
		return Molecule{}, err
	}
	fact := func(name string) float64 {
		for _, row := range info {
			if len(row) >= 2 && row[0].String() == name {
				if x, e := row[1].Float(); e == nil {
					return x
				}
			}
		}
		if err == nil {
			err = errorf("QMOLECULE: no %s", name)
		}
		return 0
	}
	terms := make([]string, 0, len(h))
	for _, row := range h {
		c, e := row[1].Float()
		if e != nil {
			return Molecule{}, e
		}
		terms = append(terms, row[0].String()+" "+strconv.FormatFloat(c, 'g', -1, 64))
	}
	m := Molecule{
		Hamiltonian:      strings.Join(terms, "; "),
		Terms:            len(terms),
		Electrons:        int(fact("active electrons")),
		Orbitals:         int(fact("active orbitals")),
		Qubits:           int(fact("qubits")),
		HartreeFock:      fact("Hartree-Fock energy"),
		NuclearRepulsion: fact("nuclear repulsion"),
		Mapping:          "jordan-wigner",
		Multiplicity:     1 + int(fact("electrons"))%2,
	}
	if o.mapping != nil && *o.mapping != "" {
		m.Mapping = *o.mapping
	}
	if o.multiplicity != nil {
		m.Multiplicity = *o.multiplicity
	}
	return m, err
}

// UCCSD is QUCCSD: the UCCSD ansatz for a molecule's active electrons and orbitals, for VQE and Energy: the
// Hartree-Fock state, then each single and double excitation with a parameter. Options: Mapping (the Hamiltonian's),
// Multiplicity, Excitations.
func UCCSD(electrons, orbitals int, opts ...Option) (string, error) {
	o := gather(opts)
	r, err := Call("QUCCSD", electrons, orbitals, optStr(o.mapping), optInt(o.multiplicity), optStr(o.excitations))
	if err != nil {
		return "", err
	}
	ops := make([]string, len(r))
	for k, c := range column(r) {
		ops[k] = c.String()
	}
	return strings.Join(ops, "; "), nil
}

// Hamiltonian is a Hamiltonian from its terms, as the functions take it: "ZZ -1; XI 0.5".
func Hamiltonian(terms ...PauliTerm) string {
	parts := make([]string, len(terms))
	for k, t := range terms {
		parts[k] = t.Pauli + " " + number(t.Coef)
	}
	return strings.Join(parts, "; ")
}

// Counted is the outcomes of a Counts result in order (most frequent first, then by outcome).
func Counted(counts map[string]int) []string {
	keys := make([]string, 0, len(counts))
	for k := range counts {
		keys = append(keys, k)
	}
	sort.Slice(keys, func(a, b int) bool {
		if counts[keys[a]] != counts[keys[b]] {
			return counts[keys[a]] > counts[keys[b]]
		}
		return keys[a] < keys[b]
	})
	return keys
}

// ------------------------------------------------------------------------------------------------ helpers

func first(r [][]Cell) Cell {
	if len(r) == 0 || len(r[0]) == 0 {
		return Cell{}
	}
	return r[0][0]
}

func column(r [][]Cell) []Cell {
	out := make([]Cell, len(r))
	for k, row := range r {
		if len(row) > 0 {
			out[k] = row[0]
		}
	}
	return out
}

func floats(cells []Cell) ([]float64, error) {
	out := make([]float64, len(cells))
	for k, c := range cells {
		x, err := c.Float()
		if err != nil {
			return nil, err
		}
		out[k] = x
	}
	return out, nil
}

func number(x float64) string {
	if x == float64(int64(x)) && x < 1e15 && x > -1e15 {
		return strconv.FormatInt(int64(x), 10)
	}
	return strconv.FormatFloat(x, 'g', -1, 64)
}
