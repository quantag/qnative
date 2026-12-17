// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Random numbers from measured qubits: dice, pi, and the price of an option by Monte Carlo.
// qnative::random(n) gives n numbers from 0 to 1. The results vary from run to run, as random numbers should.
use std::f64::consts::PI;

pub fn run() -> Result<(), qnative::Error> {
    println!("-- three dice");
    let dice: Vec<String> = qnative::random(3)?.iter().map(|r| (1 + (6.0 * r) as u32).to_string()).collect();
    println!("{}", dice.join(" "));
    // 6 1 5

    // ---- pi: random points in a square; the share inside a quarter circle is pi/4.
    println!("-- pi");
    let u = qnative::random(4096)?; // 2048 points (x, y)
    let inside = u.chunks(2).filter(|p| p[0] * p[0] + p[1] * p[1] <= 1.0).count();
    println!("pi is about {:.2}", 4.0 * inside as f64 / 2048.0);
    // pi is about 3.14   (give or take 0.04 with 2048 points)

    // ---- A European call option: the right to buy a share at the strike price on the expiry date. Its price is the
    // mean payoff max(S - strike, 0) over the possible prices S at expiry, discounted. Monte Carlo draws many prices;
    // the random numbers behind them come from qubits, made normal by Box-Muller.
    println!("-- an option's price");
    let (spot, strike, volatility, rate, years): (f64, f64, f64, f64, f64) = (100.0, 105.0, 0.25, 0.03, 0.5);
    let r = qnative::random(4096)?; // at most 4096 in one call
    let payoffs: Vec<f64> = r
        .chunks(2)
        .map(|p| {
            let z = (-2.0 * (p[0] + 1e-12_f64).ln()).sqrt() * (2.0 * PI * p[1]).cos();
            let s = spot * ((rate - volatility * volatility / 2.0) * years + volatility * years.sqrt() * z).exp();
            (-rate * years).exp() * (s - strike).max(0.0)
        })
        .collect();
    let n = payoffs.len() as f64;
    let price = payoffs.iter().sum::<f64>() / n;
    let error = (payoffs.iter().map(|p| (p - price) * (p - price)).sum::<f64>() / (n - 1.0) / n).sqrt();
    println!("{} paths: {price:.2} +- {error:.2}; Black-Scholes: {:.2}", payoffs.len(),
             black_scholes(spot, strike, volatility, rate, years));
    // 2048 paths: 5.48 +- 0.23; Black-Scholes: 5.58
    Ok(())
}

// The exact price of the option, to compare with.
fn black_scholes(s: f64, k: f64, v: f64, r: f64, t: f64) -> f64 {
    let d1 = ((s / k).ln() + (r + v * v / 2.0) * t) / (v * t.sqrt());
    let d2 = d1 - v * t.sqrt();
    s * normal(d1) - k * (-r * t).exp() * normal(d2)
}

fn normal(x: f64) -> f64 {
    0.5 * (1.0 + erf(x / 2f64.sqrt()))
}

fn erf(x: f64) -> f64 {
    // Abramowitz and Stegun 7.1.26: enough for two decimals
    let t = 1.0 / (1.0 + 0.3275911 * x.abs());
    let y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * (-x * x).exp();
    x.signum() * y
}
