// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Two textbook algorithms, for the curious: Grover's search over a list, and Shor's algorithm breaking a tiny RSA key.
// Here the quantum program is written out: a circuit as text (see https://docs.qnative.site/functions/language.html).
// "h 0-3" puts qubits 0 to 3 into superposition, "iqft 0-7" is the inverse quantum Fourier transform, and an
// "oracle" or "phase" line holds the ordinary function of the algorithm, given as a table of its values.
use std::collections::BTreeMap;

pub fn run() -> Result<(), qnative::Error> {
    grover()?;
    break_rsa()
}

/// Runs a circuit with an oracle table (a row for each input x, a column for each oracle line): each outcome and how
/// often it came. qnative::call passes QCOUNTS' fifth argument, the oracle.
fn counts_with_oracle(circuit: &str, oracle: Vec<Vec<f64>>, shots: u32) -> Result<BTreeMap<String, u64>, qnative::Error> {
    let r = qnative::call("QCOUNTS", &[circuit.into(), shots.into(), qnative::Arg::None, qnative::Arg::None, oracle.into()])?;
    let mut counts = BTreeMap::new();
    for row in r {
        let outcome = row[0].text();
        if !outcome.is_empty() {
            counts.insert(outcome, row[1].num()? as u64);
        }
    }
    Ok(counts)
}

// ---- Grover: 16 spices, one of them wanted. Asking "is it this one?" item by item takes 8 questions on average;
// Grover's algorithm asks about all of them at once and needs 3 rounds, about (pi / 4) sqrt(16).
// A round marks the wanted item ("phase 0-3", column 1 of the table) and reflects about the mean
// ("h 0-3; phase 0-3 2; h 0-3", where column 2 marks every x but 0).
fn grover() -> Result<(), qnative::Error> {
    println!("-- Grover's search");
    let spices = ["anise", "basil", "cardamom", "cinnamon", "clove", "cumin", "dill", "fennel", "ginger", "mace",
                  "nutmeg", "paprika", "pepper", "saffron", "thyme", "vanilla"];
    let table: Vec<Vec<f64>> = (0..16)
        .map(|x| vec![if spices[x] == "saffron" { 1.0 } else { 0.0 }, if x != 0 { 1.0 } else { 0.0 }])
        .collect();
    let search = |rounds: usize| format!("h 0-3{}", "; phase 0-3; h 0-3; phase 0-3 2; h 0-3".repeat(rounds));

    // the chance of measuring saffron after each number of rounds: it rises, then falls
    for rounds in 0..=5 {
        let c = counts_with_oracle(&search(rounds), table.clone(), 1000)?;
        let found = *c.get("1101").unwrap_or(&0) as f64 / 1000.0;
        let theory = ((2 * rounds + 1) as f64 * 0.25f64.asin()).sin().powi(2);
        println!("{rounds} rounds: found {found:.2}, theory {theory:.2}");
    }
    // (the found shares vary a little from run to run)
    // 0 rounds: found 0.06, theory 0.06
    // 1 rounds: found 0.46, theory 0.47
    // 2 rounds: found 0.91, theory 0.91
    // 3 rounds: found 0.96, theory 0.96
    // 4 rounds: found 0.58, theory 0.58
    // 5 rounds: found 0.13, theory 0.13

    let one = counts_with_oracle(&search(3), table, 1)?.into_keys().next().unwrap(); // one measurement after 3 rounds
    println!("measured {one}: {}", spices[usize::from_str_radix(&one, 2).unwrap()]);
    // measured 1101: saffron   (4 times in 100 it is another spice: run it again)
    Ok(())
}

fn gcd(a: u64, b: u64) -> u64 {
    if b == 0 { a } else { gcd(b, a % b) }
}

fn mod_pow(mut base: u64, mut exp: u64, m: u64) -> u64 {
    let mut r = 1;
    base %= m;
    while exp > 0 {
        if exp & 1 == 1 {
            r = r * base % m;
        }
        base = base * base % m;
        exp >>= 1;
    }
    r
}

// ---- Break a tiny RSA key. Alice publishes n = 4369 and e = 5, and locks the letters of "QNTM" with them:
// locked = byte^e mod n. Unlocking needs n's two secret primes. Shor's algorithm finds the period r of a^x mod n: the
// circuit puts every x from 0 to 255 into 8 qubits at once, writes a^x mod n into 13 more qubits (the oracle), and the
// Fourier transform turns the repetition into peaks at multiples of 256 / r.
fn break_rsa() -> Result<(), qnative::Error> {
    println!("-- breaking a tiny RSA key");
    let (n, e, a): (u64, u64, u64) = (4369, 5, 15);
    let locked = [3464u64, 3729, 3399, 790];

    let powers: Vec<Vec<f64>> = (0..256).map(|x| vec![mod_pow(a, x, n) as f64]).collect(); // the oracle: a^x mod n

    let mut r = 1;
    for outcome in counts_with_oracle("h 0-7; oracle 0-7 8-20; iqft 0-7", powers, 20)?.keys() {
        let y = u64::from_str_radix(&outcome[outcome.len() - 8..], 2).unwrap(); // qubits 0-7: the last 8 bits
        if y > 0 {
            r = r.max(256 / gcd(y, 256));
        }
    }
    let half = mod_pow(a, r / 2, n);
    let (p, q) = (gcd(half - 1, n), gcd(half + 1, n));
    println!("period {r}: n = {p} x {q}");
    // period 32: n = 17 x 257

    // With the primes, the private key d is the inverse of e modulo (p - 1)(q - 1), and byte = locked^d mod n.
    let phi = (p - 1) * (q - 1);
    let d = (1..phi).find(|k| k * e % phi == 1).unwrap();
    let message: String = locked.iter().map(|&c| mod_pow(c, d, n) as u8 as char).collect();
    println!("private key d = {d}, the message: {message}");
    // private key d = 3277, the message: QNTM
    Ok(())
}
