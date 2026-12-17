// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Random numbers from measured qubits: dice, pi, and the price of an option by Monte Carlo.
// Quantum.random(n) gives n numbers from 0 to 1. The results vary from run to run, as random numbers should.
package qnative.examples;

import java.util.Arrays;
import java.util.Locale;
import java.util.stream.Collectors;
import site.qnative.Quantum;

public final class RandomNumbers {
    private RandomNumbers() {
    }

    public static void run() {
        System.out.println("-- three dice");
        double[] three = Quantum.random(3);
        System.out.println(Arrays.stream(three).mapToObj(r -> Integer.toString(1 + (int) (6 * r))).collect(Collectors.joining(" ")));
        // 6 1 5

        // ---- pi: random points in a square; the share inside a quarter circle is pi/4.
        System.out.println("-- pi");
        double[] u = Quantum.random(4096);                     // 2048 points (x, y)
        int inside = 0;
        for (int k = 0; k < 2048; k++) if (u[2 * k] * u[2 * k] + u[2 * k + 1] * u[2 * k + 1] <= 1) inside++;
        System.out.println(String.format(Locale.ROOT, "pi is about %.2f", 4.0 * inside / 2048));
        // pi is about 3.14   (give or take 0.04 with 2048 points)

        // ---- A European call option: the right to buy a share at the strike price on the expiry date. Its price is
        // the mean payoff max(S - strike, 0) over the possible prices S at expiry, discounted. Monte Carlo draws many
        // prices; the random numbers behind them come from qubits, made normal by Box-Muller.
        System.out.println("-- an option's price");
        double spot = 100, strike = 105, volatility = 0.25, rate = 0.03, years = 0.5;
        double[] r = Quantum.random(4096);                     // at most 4096 in one call
        double[] payoffs = new double[r.length / 2];
        for (int k = 0; k < payoffs.length; k++) {
            double z = Math.sqrt(-2 * Math.log(r[2 * k] + 1e-12)) * Math.cos(2 * Math.PI * r[2 * k + 1]);
            double s = spot * Math.exp((rate - volatility * volatility / 2) * years + volatility * Math.sqrt(years) * z);
            payoffs[k] = Math.exp(-rate * years) * Math.max(s - strike, 0);
        }
        double price = Arrays.stream(payoffs).average().getAsDouble();
        double error = Math.sqrt(Arrays.stream(payoffs).map(p -> (p - price) * (p - price)).sum() / (payoffs.length - 1) / payoffs.length);
        System.out.println(String.format(Locale.ROOT, "%d paths: %.2f +- %.2f; Black-Scholes: %.2f", payoffs.length, price,
                error, blackScholes(spot, strike, volatility, rate, years)));
        // 2048 paths: 5.48 +- 0.23; Black-Scholes: 5.58
    }

    // The exact price of the option, to compare with.
    static double blackScholes(double s, double k, double v, double r, double t) {
        double d1 = (Math.log(s / k) + (r + v * v / 2) * t) / (v * Math.sqrt(t)), d2 = d1 - v * Math.sqrt(t);
        return s * normal(d1) - k * Math.exp(-r * t) * normal(d2);
    }

    static double normal(double x) {
        return 0.5 * (1 + erf(x / Math.sqrt(2)));
    }

    static double erf(double x) {                // Abramowitz and Stegun 7.1.26: enough for two decimals
        double t = 1 / (1 + 0.3275911 * Math.abs(x));
        double y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
        return Math.signum(x) * y;
    }
}
