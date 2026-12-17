// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Random numbers from measured qubits: dice, pi, and the price of an option by Monte Carlo.
// Quantum.Random(n) gives n numbers from 0 to 1. The results vary from run to run, as random numbers should.
using QNative;

namespace QNativeExamples;

public static class RandomNumbers
{
    public static void Run()
    {
        Console.WriteLine("-- three dice");
        var dice = Quantum.Random(3).Select(r => 1 + (int)(6 * r));
        Console.WriteLine(string.Join(" ", dice));
        // 6 1 5

        // ---- pi: random points in a square; the share inside a quarter circle is pi/4.
        Console.WriteLine("-- pi");
        var u = Quantum.Random(4096);                         // 2048 points (x, y)
        int inside = Enumerable.Range(0, 2048).Count(k => u[2 * k] * u[2 * k] + u[2 * k + 1] * u[2 * k + 1] <= 1);
        Console.WriteLine($"pi is about {4.0 * inside / 2048:0.00}");
        // pi is about 3.14   (give or take 0.04 with 2048 points)

        // ---- A European call option: the right to buy a share at the strike price on the expiry date. Its price is
        // the mean payoff max(S - strike, 0) over the possible prices S at expiry, discounted. Monte Carlo draws many
        // prices; the random numbers behind them come from qubits, made normal by Box-Muller.
        Console.WriteLine("-- an option's price");
        double spot = 100, strike = 105, volatility = 0.25, rate = 0.03, years = 0.5;
        var r = Quantum.Random(4096);                      // at most 4096 in one call
        var payoffs = new double[r.Length / 2];
        for (int k = 0; k < payoffs.Length; k++)
        {
            double z = Math.Sqrt(-2 * Math.Log(r[2 * k] + 1e-12)) * Math.Cos(2 * Math.PI * r[2 * k + 1]);
            double s = spot * Math.Exp((rate - volatility * volatility / 2) * years + volatility * Math.Sqrt(years) * z);
            payoffs[k] = Math.Exp(-rate * years) * Math.Max(s - strike, 0);
        }
        double price = payoffs.Average();
        double error = Math.Sqrt(payoffs.Sum(p => (p - price) * (p - price)) / (payoffs.Length - 1) / payoffs.Length);
        Console.WriteLine($"{payoffs.Length} paths: {price:0.00} +- {error:0.00}; Black-Scholes: {BlackScholes(spot, strike, volatility, rate, years):0.00}");
        // 2048 paths: 5.48 +- 0.23; Black-Scholes: 5.58
    }

    // The exact price of the option, to compare with.
    static double BlackScholes(double s, double k, double v, double r, double t)
    {
        double d1 = (Math.Log(s / k) + (r + v * v / 2) * t) / (v * Math.Sqrt(t)), d2 = d1 - v * Math.Sqrt(t);
        return s * Normal(d1) - k * Math.Exp(-r * t) * Normal(d2);
    }

    static double Normal(double x) => 0.5 * (1 + Erf(x / Math.Sqrt(2)));

    static double Erf(double x)                  // Abramowitz and Stegun 7.1.26: enough for two decimals
    {
        double t = 1 / (1 + 0.3275911 * Math.Abs(x));
        double y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.Exp(-x * x);
        return Math.Sign(x) * y;
    }
}
