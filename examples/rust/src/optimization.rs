// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Optimization with QAOA: which projects to do, how to seat guests, which assets to hold, what to pack, how to load
// two vans. Each is a choice of yes/no bits, and the data is ordinary Rust arrays and Vecs. cost.rs turns wishes into
// cost rows.
use crate::cost::{self, Row};
use std::collections::HashSet;

pub fn run() -> Result<(), qnative::Error> {
    projects()?;
    seating()?;
    portfolio()?;
    knapsack()?;
    vans()
}

// ---- Which projects? Four projects, and the team can do exactly two. Which two are worth the most?
fn projects() -> Result<(), qnative::Error> {
    println!("-- which projects");
    let names = ["Website", "App", "Training", "Shop"];
    let value = [5.0, 4.0, 3.0, 6.0];
    let ids = [0, 1, 2, 3];

    let mut cost: Vec<Row> = ids.iter().flat_map(|&i| cost::each(i, -value[i])).collect(); // a project earns its value
    cost.extend(cost::exactly(2, &ids, 10.0)); // and the team does exactly two
    let best = qnative::qaoa(&cost)?;
    println!("{}  cost {}  -> {}", best.bits, best.cost, join(&best.chosen(&names)));
    // 1001  cost -51  -> Website, Shop

    // Website and Shop need the same people: add a rule, and the answer follows.
    let mut rule = cost.clone();
    rule.extend(cost::not_both(0, 3, 10.0));
    let clash = qnative::qaoa(&rule)?;
    println!("{}  cost {}  -> {}", clash.bits, clash.cost, join(&clash.chosen(&names)));
    // 1010  cost -50  -> App, Shop

    // Is that the best? A small problem can be checked by trying every choice. The cheapest three of the 16:
    for (bits, c) in cost::every_choice(4, &cost).iter().take(3) {
        println!("{bits}  {c}");
    }
    // 1001  -51
    // 1010  -50
    // 0011  -49
    Ok(())
}

// ---- Seating guests: six guests, two tables, and some pairs should not sit together (the larger the number, the
// more so). Seating a pair at different tables "cuts" their edge; the best seating cuts the most weight. For an edge
// (a, b) of weight w the rows (a, b, 2w), (a, a, -w), (b, b, -w) add -w exactly when it is cut.
fn seating() -> Result<(), qnative::Error> {
    println!("-- seating guests");
    let guests = ["Ada", "Bela", "Chen", "Dana", "Emil", "Fay"];
    let rivalries = [(0, 1, 3.0), (0, 2, 3.0), (1, 2, 2.0), (1, 3, 2.0), (2, 4, 3.0), (3, 4, 1.0), (3, 5, 2.0), (4, 5, 2.0)];

    let mut cost: Vec<Row> = Vec::new();
    for &(a, b, s) in &rivalries {
        cost.extend([(a, b, 2.0 * s), (a, a, -s), (b, b, -s)]);
    }
    cost.push((0, 0, 0.5)); // Ada stays at table A: without it each seating has a mirror image
    let at_b: HashSet<usize> = qnative::qaoa(&cost)?.ones().into_iter().collect();
    let table = |b: bool| (0..6).filter(|g| at_b.contains(g) == b).map(|g| guests[g]).collect::<Vec<_>>().join(", ");
    println!("A: {}", table(false));
    println!("B: {}", table(true));
    let cut: f64 = rivalries.iter().filter(|r| at_b.contains(&r.0) != at_b.contains(&r.1)).map(|r| r.2).sum();
    println!("cut {cut} of {}", rivalries.iter().map(|r| r.2).sum::<f64>());
    // A: Ada, Dana, Emil
    // B: Bela, Chen, Fay
    // cut 15 of 18
    Ok(())
}

// ---- A portfolio, for each appetite for risk: six assets, hold exactly three. The cost is
// q x risk - return + P (count - 3)^2, where q says how much risk hurts. One QAOA for each q.
fn portfolio() -> Result<(), qnative::Error> {
    println!("-- a portfolio");
    let assets = ["Bonds", "Gold", "Bank", "Tech", "Pharma", "Retail"];
    let ret = [0.03, 0.05, 0.07, 0.12, 0.10, 0.06];
    let cov = [
        [0.002, 0.001, 0.000, -0.002, 0.000, 0.001],
        [0.001, 0.012, -0.004, -0.006, 0.001, 0.000],
        [0.000, -0.004, 0.030, 0.022, 0.008, 0.012],
        [-0.002, -0.006, 0.022, 0.070, 0.010, 0.014],
        [0.000, 0.001, 0.008, 0.010, 0.025, 0.006],
        [0.001, 0.000, 0.012, 0.014, 0.006, 0.020],
    ];
    let n = assets.len();
    let ids: Vec<usize> = (0..n).collect();
    for q in [0.5, 2.5, 8.0] {
        let mut cost: Vec<Row> = Vec::new();
        for i in 0..n {
            cost.push((i, i, q * cov[i][i] - ret[i])); // an asset alone: its risk and return
            for j in i + 1..n {
                cost.push((i, j, 2.0 * q * cov[i][j])); // two together: their covariance
            }
        }
        cost.extend(cost::exactly(3, &ids, 1.0));
        let best = qnative::qaoa(&cost)?;
        let hold = best.ones();
        let r: f64 = hold.iter().map(|&i| ret[i]).sum();
        let risk: f64 = hold.iter().map(|&i| hold.iter().map(|&j| cov[i][j]).sum::<f64>()).sum();
        println!("q = {:<3}  {:<20}  return {r:.2}  risk {risk:.3}", q, join(&best.chosen(&assets)));
    }
    // q = 0.5  Gold, Tech, Pharma    return 0.27  risk 0.117
    // q = 2.5  Bonds, Gold, Pharma   return 0.18  risk 0.043
    // q = 8    Bonds, Gold, Bank     return 0.15  risk 0.038
    Ok(())
}

// ---- A knapsack: five items with a value and a weight, and the bag holds 7 kg. "At most 7" becomes "exactly 7"
// with three more bits that stand for 1, 2 and 4 kg of room left: P (weight + slack - 7)^2.
fn knapsack() -> Result<(), qnative::Error> {
    println!("-- a knapsack");
    let items = [("Laptop", 7.0, 4.0), ("Camera", 5.0, 3.0), ("Book", 3.0, 1.0), ("Jacket", 4.0, 3.0), ("Snacks", 3.0, 2.0)];
    let room = 7.0;
    let mut bits: Vec<(f64, f64)> = items.iter().map(|&(_, v, kg)| (v, kg)).collect();
    bits.extend([(0.0, 1.0), (0.0, 2.0), (0.0, 4.0)]); // the slack bits
    let p = 1.0 + items.iter().map(|t| t.1).fold(0.0, f64::max); // a kilogram too many costs more than any item earns
    let mut cost: Vec<Row> = Vec::new();
    for i in 0..bits.len() {
        cost.push((i, i, p * (bits[i].1 * bits[i].1 - 2.0 * room * bits[i].1) - bits[i].0));
        for j in i + 1..bits.len() {
            cost.push((i, j, 2.0 * p * bits[i].1 * bits[j].1));
        }
    }
    let pack = qnative::qaoa(&cost)?.chosen(&items).into_iter().copied().collect::<Vec<_>>();
    let names: Vec<_> = pack.iter().map(|t| t.0).collect();
    let value: f64 = pack.iter().map(|t| t.1).sum();
    let kg: f64 = pack.iter().map(|t| t.2).sum();
    println!("{}: value {value}, {kg} kg", names.join(", "));
    // Laptop, Book, Snacks: value 13, 7 kg
    Ok(())
}

// ---- Two vans, equal loads: eight consignments, the loads as equal as they can be. Bit i says that consignment i goes
// on van B. With s = +1 for van A and -1 for van B the difference of the loads is sum(kg s); its square is the cost
// (in units of 100 kg, to keep the numbers small).
fn vans() -> Result<(), qnative::Error> {
    println!("-- two vans");
    let load = [("Alder", 400.0), ("Birch", 390.0), ("Cedar", 350.0), ("Elm", 270.0), ("Fir", 270.0), ("Larch", 240.0),
                ("Oak", 130.0), ("Pine", 110.0)];
    let total: f64 = load.iter().map(|c| c.1).sum();
    let mut cost: Vec<Row> = Vec::new();
    for i in 0..load.len() {
        cost.push((i, i, -4.0 * load[i].1 * (total - load[i].1) / 1e4));
        for j in i + 1..load.len() {
            cost.push((i, j, 8.0 * load[i].1 * load[j].1 / 1e4));
        }
    }
    cost.push((0, 0, 1.0)); // Alder goes on van A: no mirror images
    let on_b: HashSet<usize> = qnative::qaoa(&cost)?.ones().into_iter().collect();
    for van in ["A", "B"] {
        let mine: Vec<_> = (0..load.len()).filter(|i| on_b.contains(i) == (van == "B")).map(|i| load[i]).collect();
        let names: Vec<_> = mine.iter().map(|c| c.0).collect();
        println!("van {van}: {:<26} {} kg", names.join(", "), mine.iter().map(|c| c.1).sum::<f64>());
    }
    // van A: Alder, Elm, Fir, Oak       1070 kg
    // van B: Birch, Cedar, Larch, Pine  1090 kg
    Ok(())
}

fn join(items: &[&&str]) -> String {
    items.iter().map(|s| **s).collect::<Vec<_>>().join(", ")
}
