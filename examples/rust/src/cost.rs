// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Wishes about yes/no choices, as cost rows for qnative::qaoa. A choice is bits x0, x1, ... (each 0 or 1); a row
// (i, j, w) adds w to the cost when bits i and j are both 1, and a row (i, i, w) adds w when bit i is 1. QAOA looks
// for the bits with the lowest total. The rows of several wishes are one cost: put them into one Vec.
//
// p is a penalty: the cost of breaking a rule. Make it larger than anything breaking the rule could earn.
#![allow(dead_code)]

pub type Row = (usize, usize, f64);

fn row(i: usize, j: usize, w: f64) -> Row {
    (i.min(j), i.max(j), w)
}

/// Choosing i costs c (or earns -c).
pub fn each(i: usize, c: f64) -> Vec<Row> {
    vec![row(i, i, c)]
}

/// Exactly k of the choices in ids: p (count - k)^2, without its constant.
pub fn exactly(k: usize, ids: &[usize], p: f64) -> Vec<Row> {
    let mut rows: Vec<Row> = ids.iter().map(|&a| row(a, a, p * (1.0 - 2.0 * k as f64))).collect();
    for x in 0..ids.len() {
        for y in x + 1..ids.len() {
            rows.push(row(ids[x], ids[y], 2.0 * p));
        }
    }
    rows
}

/// Never a and b together.
pub fn not_both(a: usize, b: usize, p: f64) -> Vec<Row> {
    vec![row(a, b, p)]
}

/// If a, then b too.
pub fn implies(a: usize, b: usize, p: f64) -> Vec<Row> {
    vec![row(a, a, p), row(a, b, -p)]
}

/// The cost of one choice, given as bits (bit 0 last, as qnative::qaoa gives them).
pub fn of(bits: &str, cost: &[Row]) -> f64 {
    let on = |b: usize| bits.as_bytes()[bits.len() - 1 - b] == b'1';
    cost.iter().filter(|r| on(r.0) && on(r.1)).map(|r| r.2).sum()
}

/// Every choice of n bits with its cost, the cheapest first: to check QAOA's answer on small problems. (It tries
/// 2^n choices; QAOA is meant for problems where that is too many.)
pub fn every_choice(n: usize, cost: &[Row]) -> Vec<(String, f64)> {
    let mut all: Vec<(String, f64)> = (0..1usize << n)
        .map(|x| {
            let bits = format!("{x:0n$b}");
            let c = (of(&bits, cost) * 1e9).round() / 1e9;
            (bits, c)
        })
        .collect();
    all.sort_by(|a, b| a.1.partial_cmp(&b.1).unwrap().then(a.0.cmp(&b.0)));
    all
}
