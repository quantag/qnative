// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH

//! The QNative functions in Rust: the same functions, with the same arguments and results, as the Excel add-in, the
//! PostgreSQL extension, C# and Java, on libqarm (the crate has it for Windows x64, Linux x64 and ARM64, and macOS).
//!
//! ```no_run
//! let counts = qnative::counts("h 0; cx 0 1", 1000)?;                      // {"00": 507, "11": 493}
//! let h2 = qnative::vqe("II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312",
//!                       "ry 0 p0; x 1; cx 0 1")?;                         // h2.energy: -1.137306
//! let best = qnative::qaoa(&[(0, 1, 2.0), (0, 0, -1.0), (1, 1, -1.0)])?;    // best.bits: the lowest cost
//! # Ok::<(), qnative::Error>(())
//! ```
//!
//! Circuits, Hamiltonians and costs are written as on <https://docs.qnative.site/functions/language.html>. The
//! backend is an option of each function (`Options::backend`): exact (the default), simulator, or ibm and qdmi (a
//! quantum computer, set up in the config.json that QARM_CONFIG names). libqarm runs one call at a time; calls from
//! several threads take turns.
//!
//! The program carries libqarm for its target: at the first call it is copied to a folder of its own in the temporary
//! directory (`qnative-<version>-<system>-...`, kept for the next run) and loaded from there. The environment variable
//! `QNATIVE_LIBRARY` names another library file to load instead.

use std::collections::BTreeMap;
use std::ffi::{CStr, CString};
use std::fmt;
use std::os::raw::{c_char, c_int, c_void};
use std::sync::Mutex;

mod embedded {
    include!(concat!(env!("OUT_DIR"), "/embedded.rs"));
}

// ------------------------------------------------------------------------------------------------ results and errors

/// A call that could not run: the reason, as the Excel add-in and the SQL extension give it.
#[derive(Debug, Clone, PartialEq)]
pub struct Error(pub String);

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for Error {}

/// A call's result, or why it could not run.
pub type Result<T> = std::result::Result<T, Error>;

/// A cell of a result, as the core gives it.
#[derive(Debug, Clone, PartialEq)]
pub enum Cell {
    /// An empty cell.
    Empty,
    /// A number.
    Num(f64),
    /// Text.
    Text(String),
    /// An error, as Excel's #VALUE! or #NUM!: "a value that cannot be used", or "no memory".
    Error(String),
}

impl Cell {
    /// The number, or an error saying why there is none.
    pub fn num(&self) -> Result<f64> {
        match self {
            Cell::Num(x) => Ok(*x),
            Cell::Error(e) => Err(Error(e.clone())),
            Cell::Empty => Ok(f64::NAN),
            Cell::Text(t) => t.trim().parse().map_err(|_| Error(format!("not a number: {t}"))),
        }
    }

    /// The text (a number as it is written: 1001, 0.5), or "" for an empty cell.
    pub fn text(&self) -> String {
        match self {
            Cell::Text(t) => t.clone(),
            Cell::Num(x) => number(*x),
            Cell::Empty => String::new(),
            Cell::Error(e) => format!("#ERROR({e})"),
        }
    }
}

/// The lowest energy VQE found, and the parameters that give it.
#[derive(Debug, Clone, PartialEq)]
pub struct Vqe {
    /// The lowest energy found.
    pub energy: f64,
    /// The ansatz's parameters p0, p1, ... that give it.
    pub parameters: Vec<f64>,
}

/// What QAOA found: the bits (bit 0 last), their cost, their share of the shots, and the shots' mean cost.
#[derive(Debug, Clone, PartialEq)]
pub struct Qaoa {
    /// The bits with the lowest cost found, bit 0 the last character ("1001": bits 0 and 3).
    pub bits: String,
    /// Their cost.
    pub cost: f64,
    /// Their share of the shots, from 0 to 1.
    pub share: f64,
    /// The mean cost of all the shots.
    pub mean: f64,
}

impl Qaoa {
    /// The numbers of the bits that are 1, from bit 0 up.
    pub fn ones(&self) -> Vec<usize> {
        self.bits.bytes().rev().enumerate().filter(|(_, b)| *b == b'1').map(|(i, _)| i).collect()
    }

    /// The items whose bits are 1, for a cost whose bit i is items[i].
    pub fn chosen<'a, T>(&self, items: &'a [T]) -> Vec<&'a T> {
        self.ones().into_iter().filter(|&i| i < items.len()).map(|i| &items[i]).collect()
    }
}

/// A molecule on qubits ([`molecule`]): its Hamiltonian for [`vqe`], [`energy`] and [`evolve`] (in Hartree, the nuclear
/// repulsion included), the active electrons and orbitals, and the Hartree-Fock energy to compare with.
#[derive(Debug, Clone, PartialEq)]
pub struct Molecule {
    /// The Hamiltonian, as the functions take it: "IIII -0.0906; IIIZ 0.1722; ...".
    pub hamiltonian: String,
    /// The electrons of the active space.
    pub electrons: u32,
    /// The orbitals of the active space.
    pub orbitals: u32,
    /// The qubits of the Hamiltonian.
    pub qubits: u32,
    /// The Pauli terms of the Hamiltonian.
    pub terms: usize,
    /// The Hartree-Fock energy, in Hartree: what VQE improves on.
    pub hartree_fock: f64,
    /// The repulsion of the nuclei, in Hartree (it is in the Hamiltonian).
    pub nuclear_repulsion: f64,
    /// jordan-wigner, parity or bravyi-kitaev.
    pub mapping: String,
    /// 1 with no unpaired electrons, 2 with one, ...
    pub multiplicity: u32,
}

impl Molecule {
    /// The UCCSD ansatz for this molecule: `qnative::vqe(&m.hamiltonian, &m.uccsd()?)`.
    pub fn uccsd(&self) -> Result<String> {
        uccsd_with(self.electrons, self.orbitals, &self.mapping, self.multiplicity)
    }
}

/// The optional arguments of [`molecule_with`]; each left out has QMOLECULE's default.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct MoleculeOptions {
    /// The basis set: "sto-3g" (the default) or "6-31g".
    pub basis: Option<String>,
    /// "jordan-wigner" (the default), "parity" (two qubits fewer) or "bravyi-kitaev".
    pub mapping: Option<String>,
    /// The molecule's charge (0).
    pub charge: Option<i32>,
    /// 1 with no unpaired electrons, 2 with one, ... (1, or 2 for an odd number of electrons).
    pub multiplicity: Option<u32>,
    /// The electrons of the active space (all).
    pub electrons: Option<u32>,
    /// The orbitals of the active space (all); two qubits each.
    pub orbitals: Option<u32>,
    /// The coordinates are in Bohr, not Angstrom.
    pub bohr: bool,
    /// The atoms' inner shells stay out of the active space.
    pub frozen_core: bool,
}

impl MoleculeOptions {
    /// The defaults: `MoleculeOptions::new().mapping("parity").active(4, 4)`.
    pub fn new() -> Self {
        Self::default()
    }
    pub fn basis(mut self, b: &str) -> Self {
        self.basis = Some(b.to_string());
        self
    }
    pub fn mapping(mut self, m: &str) -> Self {
        self.mapping = Some(m.to_string());
        self
    }
    pub fn charge(mut self, c: i32) -> Self {
        self.charge = Some(c);
        self
    }
    pub fn multiplicity(mut self, m: u32) -> Self {
        self.multiplicity = Some(m);
        self
    }
    /// The active space: electrons and orbitals.
    pub fn active(mut self, electrons: u32, orbitals: u32) -> Self {
        self.electrons = Some(electrons);
        self.orbitals = Some(orbitals);
        self
    }
    pub fn bohr(mut self) -> Self {
        self.bohr = true;
        self
    }
    pub fn frozen_core(mut self) -> Self {
        self.frozen_core = true;
        self
    }
}

// ------------------------------------------------------------------------------------------------ options

/// The optional arguments of the functions; each left out (None) has the function's default.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Options {
    /// Where to run: "exact" (the default), "simulator", "ibm" or "qdmi".
    pub backend: Option<String>,
    /// Shots: QCOUNTS' and QAOA's measurements; QENERGY estimated from shots instead of exact.
    pub shots: Option<u32>,
    /// QAOA's layers.
    pub layers: Option<u32>,
    /// QVQE's and QAOA's most optimizer steps.
    pub iterations: Option<u32>,
    /// QEVOLVE's accuracy.
    pub accuracy: Option<f64>,
    /// QEVOLVE's initial basis state (bits, qubit 0 last).
    pub initial: Option<String>,
    /// QVQE's start parameters.
    pub start: Option<Vec<f64>>,
}

impl Options {
    /// The defaults: `Options::new().backend("simulator").shots(500)`.
    pub fn new() -> Self {
        Self::default()
    }
    pub fn backend(mut self, b: &str) -> Self {
        self.backend = Some(b.to_string());
        self
    }
    pub fn shots(mut self, n: u32) -> Self {
        self.shots = Some(n);
        self
    }
    pub fn layers(mut self, n: u32) -> Self {
        self.layers = Some(n);
        self
    }
    pub fn iterations(mut self, n: u32) -> Self {
        self.iterations = Some(n);
        self
    }
    pub fn accuracy(mut self, a: f64) -> Self {
        self.accuracy = Some(a);
        self
    }
    pub fn initial(mut self, bits: &str) -> Self {
        self.initial = Some(bits.to_string());
        self
    }
    pub fn start(mut self, p: &[f64]) -> Self {
        self.start = Some(p.to_vec());
        self
    }
}

// ------------------------------------------------------------------------------------------------ arguments

/// An argument of [`call`]: left out, one value, or rows of values.
#[derive(Debug, Clone, PartialEq)]
pub enum Arg {
    /// Left out: the function's default.
    None,
    /// One number.
    Num(f64),
    /// One text.
    Text(String),
    /// Rows of cells (a range in Excel): never "left out", even when empty.
    Grid(Vec<Vec<Cell>>),
}

impl From<f64> for Arg {
    fn from(x: f64) -> Self {
        Arg::Num(x)
    }
}
impl From<i32> for Arg {
    fn from(x: i32) -> Self {
        Arg::Num(x as f64)
    }
}
impl From<u32> for Arg {
    fn from(x: u32) -> Self {
        Arg::Num(x as f64)
    }
}
impl From<&str> for Arg {
    fn from(s: &str) -> Self {
        Arg::Text(s.to_string())
    }
}
impl From<String> for Arg {
    fn from(s: String) -> Self {
        Arg::Text(s)
    }
}
impl<T: Into<Arg>> From<Option<T>> for Arg {
    fn from(x: Option<T>) -> Self {
        x.map_or(Arg::None, Into::into)
    }
}
impl From<&[f64]> for Arg {
    /// One row.
    fn from(v: &[f64]) -> Self {
        Arg::Grid(vec![v.iter().map(|&x| Cell::Num(x)).collect()])
    }
}
impl From<Vec<f64>> for Arg {
    fn from(v: Vec<f64>) -> Self {
        Arg::from(v.as_slice())
    }
}
impl From<&[Vec<f64>]> for Arg {
    /// Rows.
    fn from(v: &[Vec<f64>]) -> Self {
        Arg::Grid(v.iter().map(|r| r.iter().map(|&x| Cell::Num(x)).collect()).collect())
    }
}
impl From<Vec<Vec<f64>>> for Arg {
    fn from(v: Vec<Vec<f64>>) -> Self {
        Arg::from(v.as_slice())
    }
}
impl From<&[&str]> for Arg {
    /// One column (outcomes, for QCOUNTS).
    fn from(v: &[&str]) -> Self {
        Arg::Grid(v.iter().map(|s| vec![Cell::Text(s.to_string())]).collect())
    }
}

// ------------------------------------------------------------------------------------------------ the functions, typed

/// How often a logical qubit in a code still came out wrong (QEC), and the standard error of that rate.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Qec {
    /// The logical error rate: the share of the shots whose logical qubit came out wrong after correction.
    pub rate: f64,
    /// The standard error of the rate.
    pub standard_error: f64,
}

/// The QNative functions, in the core's order.
pub const FUNCTIONS: [&str; 21] = [
    "QNATIVE", "QRAND", "QCOUNTS", "QENERGY", "QVQE", "QEVOLVE", "QAOA", "QMOLECULE", "QUCCSD", "QEC", "QANNEAL", "QRESULT", "QLATTICE",
    "QSEARCH", "QMIN", "QCOUNT", "QPERIOD", "QAMPEST", "QCOLLISION", "QSIMON", "QBV",
];

/// QNATIVE: the version, the backend and the config file in use.
pub fn info() -> Result<String> {
    info_with(&Options::new())
}

/// QNATIVE for a backend: what it is, and whether it can run.
pub fn info_with(o: &Options) -> Result<String> {
    Ok(first(&call("QNATIVE", &[o.backend.clone().into()])?).text())
}

/// QRAND: count random numbers from 0 to 1 from measured qubits (at most 4096 in one call).
pub fn random(count: u32) -> Result<Vec<f64>> {
    random_with(count, &Options::new())
}

pub fn random_with(count: u32, o: &Options) -> Result<Vec<f64>> {
    column(&call("QRAND", &[count.into(), 1.into(), o.backend.clone().into()])?).iter().map(Cell::num).collect()
}

/// QCOUNTS: runs a circuit shots times; each outcome (qubit 0 last) and how often it came.
pub fn counts(circuit: &str, shots: u32) -> Result<BTreeMap<String, u64>> {
    counts_with(circuit, &Options::new().shots(shots))
}

pub fn counts_with(circuit: &str, o: &Options) -> Result<BTreeMap<String, u64>> {
    let r = call("QCOUNTS", &[circuit.into(), o.shots.into(), o.backend.clone().into()])?;
    let mut m = BTreeMap::new();
    for row in &r {
        if row.len() < 2 || matches!(row[0], Cell::Empty) || row[0].text().is_empty() {
            continue;
        }
        m.insert(row[0].text(), row[1].num()? as u64);
    }
    Ok(m)
}

/// QCOUNTS with the outcomes asked for: a count for each, in their order (0 if it never came).
pub fn counts_of(circuit: &str, outcomes: &[&str], shots: u32) -> Result<Vec<u64>> {
    counts_of_with(circuit, outcomes, &Options::new().shots(shots))
}

pub fn counts_of_with(circuit: &str, outcomes: &[&str], o: &Options) -> Result<Vec<u64>> {
    let r = call("QCOUNTS", &[circuit.into(), o.shots.into(), o.backend.clone().into(), outcomes.into()])?;
    column(&r).iter().map(|c| c.num().map(|x| x as u64)).collect()
}

/// QENERGY: the exact energy of a Hamiltonian in the state an ansatz prepares with the parameters.
pub fn energy(hamiltonian: &str, ansatz: &str, parameters: &[f64]) -> Result<f64> {
    energy_with(hamiltonian, ansatz, parameters, &Options::new())
}

/// QENERGY, estimated from `shots` (if set) on a backend.
pub fn energy_with(hamiltonian: &str, ansatz: &str, parameters: &[f64], o: &Options) -> Result<f64> {
    let p = if parameters.is_empty() { Arg::None } else { parameters.into() };
    first(&call("QENERGY", &[hamiltonian.into(), ansatz.into(), p, o.shots.into(), o.backend.clone().into()])?).num()
}

/// QENERGY for each row of parameters: one energy for each.
pub fn energies(hamiltonian: &str, ansatz: &str, parameters: &[Vec<f64>]) -> Result<Vec<f64>> {
    energies_with(hamiltonian, ansatz, parameters, &Options::new())
}

pub fn energies_with(hamiltonian: &str, ansatz: &str, parameters: &[Vec<f64>], o: &Options) -> Result<Vec<f64>> {
    let r = call("QENERGY", &[hamiltonian.into(), ansatz.into(), parameters.into(), o.shots.into(), o.backend.clone().into()])?;
    column(&r).iter().map(Cell::num).collect()
}

/// QVQE: the lowest energy of a Hamiltonian over the ansatz's parameters, and those parameters.
pub fn vqe(hamiltonian: &str, ansatz: &str) -> Result<Vqe> {
    vqe_with(hamiltonian, ansatz, &Options::new())
}

/// QVQE from `start` parameters (zeros if not set), on a backend, with at most `iterations` steps.
pub fn vqe_with(hamiltonian: &str, ansatz: &str, o: &Options) -> Result<Vqe> {
    let start = match &o.start {
        Some(s) if !s.is_empty() => Arg::from(s.as_slice()),
        _ => Arg::None,
    };
    let r = call("QVQE", &[hamiltonian.into(), ansatz.into(), start, o.backend.clone().into(), o.iterations.into()])?;
    let row = r.first().ok_or_else(|| Error("QVQE: no result".into()))?;
    let parameters = row.iter().skip(1).filter_map(|c| if let Cell::Num(x) = c { Some(*x) } else { None }).collect();
    Ok(Vqe { energy: row[0].num()?, parameters })
}

/// QEVOLVE: the observable's value at each time, from |0...0>.
pub fn evolve(hamiltonian: &str, observable: &str, times: &[f64]) -> Result<Vec<f64>> {
    evolve_with(hamiltonian, observable, times, &Options::new())
}

/// QEVOLVE from the `initial` basis state, to an `accuracy`, on a backend.
pub fn evolve_with(hamiltonian: &str, observable: &str, times: &[f64], o: &Options) -> Result<Vec<f64>> {
    let r = call("QEVOLVE", &[hamiltonian.into(), observable.into(), times.into(), o.initial.clone().into(),
                              o.accuracy.into(), o.backend.clone().into()])?;
    let row = r.first().ok_or_else(|| Error("QEVOLVE: no result".into()))?;
    row.iter().take(times.len()).map(Cell::num).collect()
}

/// QAOA: the bits x0, x1, ... that make a cost smallest. A row (i, j, w) adds w when bits i and j are both 1; a row
/// (i, i, w) adds w when bit i is 1.
pub fn qaoa(cost: &[(usize, usize, f64)]) -> Result<Qaoa> {
    qaoa_with(cost, &Options::new())
}

/// QAOA with `layers`, `shots`, a backend and at most `iterations` steps.
pub fn qaoa_with(cost: &[(usize, usize, f64)], o: &Options) -> Result<Qaoa> {
    let rows: Vec<Vec<f64>> = cost.iter().map(|&(i, j, w)| vec![i as f64, j as f64, w]).collect();
    qaoa_of(Arg::from(rows), o)
}

/// QAOA with the cost as text: "0 1 2; 0 -1; 1 -1", or Pauli strings of I and Z with coefficients.
pub fn qaoa_text(cost: &str) -> Result<Qaoa> {
    qaoa_text_with(cost, &Options::new())
}

pub fn qaoa_text_with(cost: &str, o: &Options) -> Result<Qaoa> {
    qaoa_of(cost.into(), o)
}

/// QEC: keeps a logical qubit in a code ("repetition", distance 2 to 12, or "surface", distance 3) for as many rounds of
/// stabilizer measurements as its distance, on the simulator with noise of physical error rate `p`, corrects it by
/// matching, and gives how often it still came out wrong.
pub fn qec(code: &str, distance: u32, p: f64) -> Result<Qec> {
    qec_with(code, distance, &p.to_string(), None, None)
}

/// QEC with the noise as text ("0.01", or "p2=0.01 readout=0.02"), and rounds and shots (None: the default).
pub fn qec_with(code: &str, distance: u32, noise: &str, rounds: Option<u32>, shots: Option<u32>) -> Result<Qec> {
    let r = call("QEC", &[code.into(), distance.into(), rounds.into(), noise.into(), shots.into()])?;
    let row = r.first().ok_or_else(|| Error("QEC: no result".into()))?;
    Ok(Qec { rate: row[0].num()?, standard_error: row[1].num()? })
}

fn qaoa_of(cost: Arg, o: &Options) -> Result<Qaoa> {
    let r = call("QAOA", &[cost, o.layers.into(), o.shots.into(), o.backend.clone().into(), o.iterations.into()])?;
    let row = r.first().ok_or_else(|| Error("QAOA: no result".into()))?;
    Ok(Qaoa { bits: row[0].text(), cost: row[1].num()?, share: row[2].num()?, mean: row[3].num()? })
}

/// QMOLECULE: a molecule's Hamiltonian on qubits from its geometry (a Hartree-Fock calculation in the STO-3G basis set,
/// then the Jordan-Wigner mapping), for [`vqe`], [`energy`] and [`evolve`]. atoms: each atom's element (H to Ar) and
/// its x, y, z in Angstrom: `&[("H", 0.0, 0.0, 0.0), ("H", 0.0, 0.0, 0.735)]`.
pub fn molecule(atoms: &[(&str, f64, f64, f64)]) -> Result<Molecule> {
    molecule_with(atoms, &MoleculeOptions::new())
}

/// QMOLECULE with its options: the basis set, the mapping, the charge, the multiplicity, an active space.
pub fn molecule_with(atoms: &[(&str, f64, f64, f64)], o: &MoleculeOptions) -> Result<Molecule> {
    let geometry = Arg::Grid(
        atoms.iter().map(|&(e, x, y, z)| vec![Cell::Text(e.to_string()), Cell::Num(x), Cell::Num(y), Cell::Num(z)]).collect(),
    );
    let mut words: Vec<&str> = Vec::new();
    words.extend(o.basis.as_deref());
    words.extend(o.mapping.as_deref());
    if o.bohr {
        words.push("bohr");
    }
    if o.frozen_core {
        words.push("frozen-core");
    }
    let args = |options: String| -> [Arg; 6] {
        [geometry.clone(), if options.is_empty() { Arg::None } else { options.into() }, o.charge.into(),
         o.multiplicity.into(), o.electrons.into(), o.orbitals.into()]
    };
    let h = call("QMOLECULE", &args(words.join(" ")))?;
    words.push("info");
    let info = call("QMOLECULE", &args(words.join(" ")))?;
    let fact = |name: &str| -> Result<f64> {
        info.iter().find(|r| r[0].text() == name).map_or(Err(Error(format!("QMOLECULE: no {name}"))), |r| r[1].num())
    };
    let terms: Vec<String> = h.iter().map(|r| Ok(format!("{} {}", r[0].text(), r[1].num()?))).collect::<Result<_>>()?;
    Ok(Molecule {
        terms: terms.len(),
        hamiltonian: terms.join("; "),
        electrons: fact("active electrons")? as u32,
        orbitals: fact("active orbitals")? as u32,
        qubits: fact("qubits")? as u32,
        hartree_fock: fact("Hartree-Fock energy")?,
        nuclear_repulsion: fact("nuclear repulsion")?,
        mapping: o.mapping.clone().unwrap_or_else(|| "jordan-wigner".to_string()),
        multiplicity: o.multiplicity.unwrap_or(1 + (fact("electrons")? as u32 & 1)),
    })
}

/// QUCCSD: the UCCSD ansatz for a molecule's active electrons and orbitals, for [`vqe`] and [`energy`]: the
/// Hartree-Fock state, then each single and double excitation with a parameter (Jordan-Wigner, no unpaired electrons
/// but one of an odd number).
pub fn uccsd(electrons: u32, orbitals: u32) -> Result<String> {
    let r = call("QUCCSD", &[electrons.into(), orbitals.into()])?;
    Ok(column(&r).iter().map(Cell::text).collect::<Vec<_>>().join("; "))
}

/// QUCCSD for a mapping (the Hamiltonian's) and a multiplicity.
pub fn uccsd_with(electrons: u32, orbitals: u32, mapping: &str, multiplicity: u32) -> Result<String> {
    let r = call("QUCCSD", &[electrons.into(), orbitals.into(), mapping.into(), multiplicity.into()])?;
    Ok(column(&r).iter().map(Cell::text).collect::<Vec<_>>().join("; "))
}

/// A Hamiltonian from its terms (a Pauli string, qubit 0 last, and its coefficient), as the functions take it.
pub fn hamiltonian(terms: &[(&str, f64)]) -> String {
    terms.iter().map(|(p, c)| format!("{p} {}", number(*c))).collect::<Vec<_>>().join("; ")
}

/// The version of libqarm and of QISA that the program carries: "1.0.0 (QISA 1.8)".
pub fn runtime() -> Result<String> {
    let lib = library()?;
    let _g = GATE.lock().unwrap_or_else(|e| e.into_inner());
    let (v, i) = unsafe { ((lib.version)(), (lib.isa)()) };
    Ok(format!("{}.{}.{} (QISA {}.{})", v >> 16, (v >> 8) & 255, v & 255, i >> 8, i & 255))
}

/// This crate's version.
pub fn version() -> &'static str {
    env!("CARGO_PKG_VERSION")
}

// ------------------------------------------------------------------------------------------------ any function

/// A QNative function by name (QCOUNTS, QENERGY, ...), with its arguments in its order (at most 6; `Arg::None`: left
/// out): its result's rows of cells, as Excel and SQL get them.
pub fn call(name: &str, args: &[Arg]) -> Result<Vec<Vec<Cell>>> {
    let upper = name.to_ascii_uppercase();
    let f = FUNCTIONS
        .iter()
        .position(|&n| n == upper)
        .ok_or_else(|| Error(format!("unknown function {name} (one of {})", FUNCTIONS.join(", "))))?;
    if args.len() > 6 {
        return Err(Error("at most 6 arguments".into()));
    }
    let lib = library()?;

    // the arguments as the core's structures; everything they point to lives until the call returns
    let mut texts: Vec<CString> = Vec::new();
    let mut cells: Vec<Vec<QnCell>> = Vec::new();
    let mut shapes: Vec<(c_int, c_int, c_int)> = Vec::new();
    for a in args {
        let (rows, grid): (Vec<Vec<Cell>>, bool) = match a {
            Arg::None => {
                cells.push(Vec::new());
                shapes.push((0, 0, -1));
                continue;
            }
            Arg::Num(x) => (vec![vec![Cell::Num(*x)]], false),
            Arg::Text(t) => (vec![vec![Cell::Text(t.clone())]], false),
            Arg::Grid(g) => (g.clone(), true),
        };
        let ncols = rows.iter().map(Vec::len).max().unwrap_or(0).max(1);
        let mut c = Vec::with_capacity(rows.len() * ncols);
        for r in &rows {
            for k in 0..ncols {
                let cell = r.get(k).cloned().unwrap_or(Cell::Empty);
                c.push(match cell {
                    Cell::Num(x) => QnCell { kind: 1, num: x, text: std::ptr::null() },
                    Cell::Text(t) if !t.is_empty() => {
                        let s = CString::new(t.replace('\0', "?")).unwrap();
                        let p = s.as_ptr();
                        texts.push(s);
                        QnCell { kind: 2, num: 0.0, text: p }
                    }
                    _ => QnCell { kind: 0, num: 0.0, text: std::ptr::null() },
                });
            }
        }
        shapes.push((rows.len() as c_int, ncols as c_int, grid as c_int));
        cells.push(c);
    }
    let qargs: Vec<QnArg> = cells
        .iter()
        .zip(&shapes)
        .map(|(c, &(rows, cols, grid))| QnArg { c: c.as_ptr(), rows, cols, grid })
        .collect();
    let mut argv: [*const QnArg; 6] = [std::ptr::null(); 6];
    for (k, a) in qargs.iter().enumerate() {
        if shapes[k].2 >= 0 {
            argv[k] = a;
        }
    }

    let _g = GATE.lock().unwrap_or_else(|e| e.into_inner());
    let mut res = QnResult { rows: 0, cols: 0, c: std::ptr::null_mut(), error: [0; 592] };
    let ok = unsafe { (lib.call)(f as c_int, argv.as_ptr(), &mut res) };
    let out = if ok == 0 {
        let why = unsafe { CStr::from_ptr(res.error.as_ptr()) }.to_string_lossy().into_owned();
        Err(Error(if why.is_empty() { "out of memory".into() } else { why }))
    } else {
        let (rows, cols) = (res.rows.max(0) as usize, res.cols.max(0) as usize);
        let mut out = Vec::with_capacity(rows);
        for i in 0..rows {
            let mut row = Vec::with_capacity(cols);
            for j in 0..cols {
                let c = unsafe { &*res.c.add(i * cols + j) };
                row.push(match c.kind {
                    1 => Cell::Num(c.num),
                    2 if !c.text.is_null() => Cell::Text(unsafe { CStr::from_ptr(c.text) }.to_string_lossy().into_owned()),
                    3 => Cell::Error(if c.num == 1.0 { "no memory" } else { "a value that cannot be used" }.into()),
                    _ => Cell::Empty,
                });
            }
            out.push(row);
        }
        Ok(out)
    };
    unsafe { (lib.free)(&mut res) };
    out
}

fn first(r: &[Vec<Cell>]) -> Cell {
    r.first().and_then(|row| row.first()).cloned().unwrap_or(Cell::Empty)
}

fn column(r: &[Vec<Cell>]) -> Vec<Cell> {
    r.iter().map(|row| row.first().cloned().unwrap_or(Cell::Empty)).collect()
}

fn number(x: f64) -> String {
    if x == x.trunc() && x.abs() < 1e15 {
        format!("{}", x as i64)
    } else {
        format!("{x}")
    }
}

// ------------------------------------------------------------------------------------------------ libqarm

// qn_cell { int kind; double num; const char *text; }        kind: 0 none, 1 number, 2 text, 3 error
// qn_arg  { const qn_cell *c; int rows, cols, grid; }
// qn_result { int rows, cols; qn_cell *c; char error[592]; }
#[repr(C)]
struct QnCell {
    kind: c_int,
    num: f64,
    text: *const c_char,
}

#[repr(C)]
struct QnArg {
    c: *const QnCell,
    rows: c_int,
    cols: c_int,
    grid: c_int,
}

#[repr(C)]
struct QnResult {
    rows: c_int,
    cols: c_int,
    c: *mut QnCell,
    error: [c_char; 592],
}

struct Library {
    call: unsafe extern "C" fn(c_int, *const *const QnArg, *mut QnResult) -> c_int,
    free: unsafe extern "C" fn(*mut QnResult),
    version: unsafe extern "C" fn() -> u32,
    isa: unsafe extern "C" fn() -> u32,
}

static GATE: Mutex<()> = Mutex::new(());
static LOADED: Mutex<Option<std::result::Result<&'static Library, String>>> = Mutex::new(None);

fn library() -> Result<&'static Library> {
    let mut l = LOADED.lock().unwrap_or_else(|e| e.into_inner());
    if l.is_none() {
        *l = Some(load().map(|lib| &*Box::leak(Box::new(lib))));
    }
    l.as_ref().unwrap().clone().map_err(Error)
}

fn load() -> std::result::Result<Library, String> {
    let path = match std::env::var_os("QNATIVE_LIBRARY").filter(|p| !p.is_empty()) {
        Some(p) => std::path::PathBuf::from(p),
        None => match embedded::LIBRARY {
            Some(bytes) => extract(bytes)?,
            None => {
                return Err(format!(
                    "QNative for Rust has no library for {} (it has linux-x64, linux-arm64, osx-arm64, osx-x64 and \
                     win-x64); set QNATIVE_LIBRARY to a libqarm built with -DQARM_QNATIVE=ON",
                    embedded::SYSTEM
                ))
            }
        },
    };
    let h = os::open(&path)?;
    let sym = |name: &str| os::symbol(h, name).ok_or_else(|| format!("{}: no {name}", path.display()));
    let init: unsafe extern "C" fn(*const c_char, *const c_char, *const c_void) = unsafe { std::mem::transmute(sym("qn_init")?) };
    let lib = unsafe {
        Library {
            call: std::mem::transmute(sym("qn_call")?),
            free: std::mem::transmute(sym("qn_free")?),
            version: std::mem::transmute(sym("qarm_lib_version")?),
            isa: std::mem::transmute(sym("qarm_lib_isa")?),
        }
    };
    static HOST: &[u8] = b"Rust\0";
    unsafe { init(HOST.as_ptr() as *const c_char, std::ptr::null(), std::ptr::null()) };
    Ok(lib)
}

/// The program's library in qnative-<version>-<system>-<user>-<hash> in the temporary directory: written once, then
/// reused.
fn extract(bytes: &[u8]) -> std::result::Result<std::path::PathBuf, String> {
    let mut hash: u32 = 0x811c9dc5;
    for b in bytes {
        hash = (hash ^ *b as u32).wrapping_mul(0x01000193);
    }
    let user: String = std::env::var("USER")
        .or_else(|_| std::env::var("USERNAME"))
        .unwrap_or_else(|_| "user".into())
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() || "_.-".contains(c) { c } else { '_' })
        .collect();
    let dir = std::env::temp_dir().join(format!("qnative-{}-{}-{user}-{hash:08x}", version(), embedded::SYSTEM));
    let lib = dir.join(embedded::FILE);
    if std::fs::metadata(&lib).map(|m| m.len() == bytes.len() as u64).unwrap_or(false) {
        return Ok(lib);
    }
    let err = |e: std::io::Error| format!("QNative for Rust: cannot copy its library to {}: {e}", dir.display());
    std::fs::create_dir_all(&dir).map_err(err)?;
    // another process may be writing it too: a file of our own, then renamed into place
    let part = dir.join(format!("{}.{}.part", embedded::FILE, std::process::id()));
    std::fs::write(&part, bytes).map_err(err)?;
    if let Err(e) = std::fs::rename(&part, &lib) {
        let _ = std::fs::remove_file(&part);
        if !std::fs::metadata(&lib).map(|m| m.len() == bytes.len() as u64).unwrap_or(false) {
            return Err(err(e));
        }
    }
    Ok(lib)
}

#[cfg(unix)]
mod os {
    use std::ffi::{CStr, CString};
    use std::os::raw::{c_char, c_int, c_void};
    use std::os::unix::ffi::OsStrExt;

    extern "C" {
        fn dlopen(file: *const c_char, mode: c_int) -> *mut c_void;
        fn dlsym(handle: *mut c_void, name: *const c_char) -> *mut c_void;
        fn dlerror() -> *mut c_char;
    }
    const RTLD_NOW: c_int = 2;

    #[derive(Clone, Copy)]
    pub struct Handle(*mut c_void);

    pub fn open(path: &std::path::Path) -> Result<Handle, String> {
        let p = CString::new(path.as_os_str().as_bytes()).map_err(|e| e.to_string())?;
        let h = unsafe { dlopen(p.as_ptr(), RTLD_NOW) };
        if h.is_null() {
            let why = unsafe { dlerror() };
            let why = if why.is_null() { String::new() } else { unsafe { CStr::from_ptr(why) }.to_string_lossy().into_owned() };
            return Err(format!("cannot load {}: {why}", path.display()));
        }
        Ok(Handle(h))
    }

    pub fn symbol(h: Handle, name: &str) -> Option<*mut c_void> {
        let n = CString::new(name).ok()?;
        let p = unsafe { dlsym(h.0, n.as_ptr()) };
        (!p.is_null()).then_some(p)
    }
}

#[cfg(windows)]
mod os {
    use std::ffi::CString;
    use std::os::raw::{c_char, c_void};
    use std::os::windows::ffi::OsStrExt;

    #[link(name = "kernel32")]
    extern "system" {
        fn LoadLibraryExW(name: *const u16, file: *mut c_void, flags: u32) -> *mut c_void;
        fn GetProcAddress(module: *mut c_void, name: *const c_char) -> *mut c_void;
        fn GetLastError() -> u32;
    }
    const LOAD_WITH_ALTERED_SEARCH_PATH: u32 = 0x8;

    #[derive(Clone, Copy)]
    pub struct Handle(*mut c_void);

    pub fn open(path: &std::path::Path) -> Result<Handle, String> {
        let w: Vec<u16> = path.as_os_str().encode_wide().chain(Some(0)).collect();
        let h = unsafe { LoadLibraryExW(w.as_ptr(), std::ptr::null_mut(), LOAD_WITH_ALTERED_SEARCH_PATH) };
        if h.is_null() {
            return Err(format!("cannot load {}: Windows error {}", path.display(), unsafe { GetLastError() }));
        }
        Ok(Handle(h))
    }

    pub fn symbol(h: Handle, name: &str) -> Option<*mut c_void> {
        let n = CString::new(name).ok()?;
        let p = unsafe { GetProcAddress(h.0, n.as_ptr()) };
        (!p.is_null()).then_some(p)
    }
}
