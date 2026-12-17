// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Two textbook algorithms, for the curious: Grover's search over a list, and Shor's algorithm breaking a tiny RSA key.
// Here the quantum program is written out: a circuit as text (see https://docs.qnative.site/functions/language.html).
// "h 0-3" puts qubits 0 to 3 into superposition, "iqft 0-7" is the inverse quantum Fourier transform, and an
// "oracle" or "phase" line holds the ordinary function of the algorithm, given as a table of its values.
using System.Numerics;
using QNative;

namespace QNativeExamples;

public static class Algorithms
{
    public static void Run()
    {
        Grover();
        BreakRsa();
    }

    /// <summary>Runs a circuit with an oracle table (a row for each input x, a column for each oracle line):
    /// each outcome and how often it came. Quantum.Call passes QCOUNTS' fifth argument, the oracle.</summary>
    static Dictionary<string, long> CountsWithOracle(string circuit, double[][] oracle, int shots)
    {
        var r = Quantum.Call("QCOUNTS", circuit, shots, null, null, oracle);
        var counts = new Dictionary<string, long>();
        for (int k = 0; k < r.GetLength(0); k++)
            if (r[k, 0] is string outcome && outcome.Length > 0) counts[outcome] = (long)(double)r[k, 1]!;
        return counts;
    }

    // ---- Grover: 16 spices, one of them wanted. Asking "is it this one?" item by item takes 8 questions on average;
    // Grover's algorithm asks about all of them at once and needs 3 rounds, about (pi / 4) sqrt(16).
    // A round marks the wanted item ("phase 0-3", column 1 of the table) and reflects about the mean
    // ("h 0-3; phase 0-3 2; h 0-3", where column 2 marks every x but 0).
    static void Grover()
    {
        Console.WriteLine("-- Grover's search");
        string[] spices = { "anise", "basil", "cardamom", "cinnamon", "clove", "cumin", "dill", "fennel",
                            "ginger", "mace", "nutmeg", "paprika", "pepper", "saffron", "thyme", "vanilla" };
        var table = Enumerable.Range(0, 16)
                              .Select(x => new double[] { spices[x] == "saffron" ? 1 : 0, x != 0 ? 1 : 0 })
                              .ToArray();
        string Search(int rounds) =>
            "h 0-3" + string.Concat(Enumerable.Repeat("; phase 0-3; h 0-3; phase 0-3 2; h 0-3", rounds));

        // the chance of measuring saffron after each number of rounds: it rises, then falls
        for (int rounds = 0; rounds <= 5; rounds++)
        {
            var c = CountsWithOracle(Search(rounds), table, 1000);
            double found = c.GetValueOrDefault("1101") / 1000.0;
            double theory = Math.Pow(Math.Sin((2 * rounds + 1) * Math.Asin(0.25)), 2);
            Console.WriteLine($"{rounds} rounds: found {found:0.00}, theory {theory:0.00}");
        }
        // (the found shares vary a little from run to run)
        // 0 rounds: found 0.06, theory 0.06
        // 1 rounds: found 0.46, theory 0.47
        // 2 rounds: found 0.91, theory 0.91
        // 3 rounds: found 0.96, theory 0.96
        // 4 rounds: found 0.58, theory 0.58
        // 5 rounds: found 0.13, theory 0.13

        var one = CountsWithOracle(Search(3), table, 1).Keys.Single();      // one measurement after 3 rounds
        Console.WriteLine($"measured {one}: {spices[Convert.ToInt32(one, 2)]}");
        // measured 1101: saffron   (4 times in 100 it is another spice: run it again)
    }

    // ---- Break a tiny RSA key. Alice publishes n = 4369 and e = 5, and locks the letters of "QNTM" with them:
    // locked = byte^e mod n. Unlocking needs n's two secret primes. Shor's algorithm finds the period r of a^x mod n:
    // the circuit puts every x from 0 to 255 into 8 qubits at once, writes a^x mod n into 13 more qubits (the
    // oracle), and the Fourier transform turns the repetition into peaks at multiples of 256 / r.
    static void BreakRsa()
    {
        Console.WriteLine("-- breaking a tiny RSA key");
        const int n = 4369, e = 5, a = 15;
        int[] locked = { 3464, 3729, 3399, 790 };

        var powers = new double[256][];                       // the oracle: a^x mod n for x = 0 .. 255
        long v = 1;
        for (int x = 0; x < 256; x++) { powers[x] = new double[] { v }; v = v * a % n; }

        var peaks = CountsWithOracle("h 0-7; oracle 0-7 8-20; iqft 0-7", powers, 20).Keys
                        .Select(o => Convert.ToInt32(o[^8..], 2))   // qubits 0-7: the last 8 bits of each outcome
                        .Where(y => y > 0);
        int r = peaks.Max(y => 256 / (int)BigInteger.GreatestCommonDivisor(y, 256));
        int half = (int)BigInteger.ModPow(a, r / 2, n);
        int p = (int)BigInteger.GreatestCommonDivisor(half - 1, n), q = (int)BigInteger.GreatestCommonDivisor(half + 1, n);
        Console.WriteLine($"period {r}: n = {p} x {q}");
        // period 32: n = 17 x 257

        // With the primes, the private key d is the inverse of e modulo (p - 1)(q - 1), and byte = locked^d mod n.
        int phi = (p - 1) * (q - 1);
        int d = Enumerable.Range(1, phi).First(k => (long)k * e % phi == 1);
        var message = new string(locked.Select(c => (char)(int)BigInteger.ModPow(c, d, n)).ToArray());
        Console.WriteLine($"private key d = {d}, the message: {message}");
        // private key d = 3277, the message: QNTM
    }
}
