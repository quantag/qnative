// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// The Rust examples of QNative, one file for each subject:
//
//   cargo run --release                     all of them
//   cargo run --release -- optimization     optimization.rs: projects, seating, a portfolio, a knapsack, two vans (QAOA)
//   cargo run --release -- random           random.rs: dice, pi, an option's price from quantum random numbers
//   cargo run --release -- molecules        molecules.rs: the hydrogen molecule (VQE), spins in a field
//   cargo run --release -- algorithms       algorithms.rs: Grover's search over a list, breaking a tiny RSA key (Shor)
//
// Everything runs on this computer, on an exact simulator of a small quantum computer. The comment after an example
// shows what it prints; some numbers vary a little from run to run.
mod algorithms;
mod cost;
mod molecules;
mod optimization;
mod random;

type Run = fn() -> Result<(), qnative::Error>;

fn main() -> Result<(), qnative::Error> {
    let examples: [(&str, Run); 4] = [
        ("optimization", optimization::run),
        ("random", random::run),
        ("molecules", molecules::run),
        ("algorithms", algorithms::run),
    ];
    let asked = std::env::args().nth(1).map(|a| a.to_lowercase());
    if let Some(a) = &asked {
        if !examples.iter().any(|(n, _)| n == a) {
            let names: Vec<_> = examples.iter().map(|(n, _)| *n).collect();
            eprintln!("no example \"{a}\": one of {}", names.join(", "));
            std::process::exit(1);
        }
    }
    println!("{}", qnative::info()?);
    for (name, run) in examples {
        if asked.as_deref().map_or(true, |a| a == name) {
            println!();
            println!("==== {name}");
            run()?;
        }
    }
    Ok(())
}
