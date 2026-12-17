# QNative examples in Rust

Quantum computing from Rust, with the crate [qnative](https://crates.io/crates/qnative): one Cargo project, a file
for each subject. The page [Quantum in Rust](https://docs.qnative.site/rust/) walks through them.

```
cargo run --release                     all of them
cargo run --release -- optimization     optimization.rs: projects, seating, a portfolio, a knapsack, two vans (QAOA)
cargo run --release -- random           random.rs: dice, pi, an option's price from quantum random numbers
cargo run --release -- molecules        molecules.rs: the hydrogen molecule (VQE), spins in a field
cargo run --release -- algorithms       algorithms.rs: Grover's search over a list, breaking a tiny RSA key (Shor)
```

`cost.rs` turns wishes about yes/no choices ("exactly two", "never both", "if this, then that") into the cost rows
that `qnative::qaoa` takes, and tries every choice to check an answer on small problems.

Needs Rust 1.70 or newer, on Windows x64, Linux x64 or ARM64, or macOS. Everything runs on this computer, on an exact
simulator of a small quantum computer. The comment after each example shows what it prints.
`tests/test_rust_examples.py` runs them and checks that they do.
