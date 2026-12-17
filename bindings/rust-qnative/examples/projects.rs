// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// cargo run --example projects: four projects, and the team can do exactly two. Which two are worth the most?
fn main() -> Result<(), qnative::Error> {
    println!("{}", qnative::info()?);
    let projects = ["Website", "App", "Training", "Shop"];
    let value = [5.0, 4.0, 3.0, 6.0];
    let mut cost = Vec::new();
    for i in 0..4 {
        cost.push((i, i, -value[i] - 30.0)); // a project earns its value
        for j in i + 1..4 {
            cost.push((i, j, 20.0)); // with -30 above: "exactly two"
        }
    }
    let best = qnative::qaoa(&cost)?;
    println!("{}  cost {}  -> {:?}", best.bits, best.cost, best.chosen(&projects));
    // 1001  cost -51  -> ["Website", "Shop"]
    println!("{:?}", qnative::counts("h 0; cx 0 1", 1000)?);
    Ok(())
}
