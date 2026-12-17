// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Wishes about yes/no choices, as cost rows for Quantum.Qaoa. A choice is bits x0, x1, ... (each 0 or 1); a row
// (i, j, w) adds w to the cost when bits i and j are both 1, and a row (i, i, w) adds w when bit i is 1. QAOA looks
// for the bits with the lowest total. The rows of several wishes are one cost: put them into one list.
//
// P is a penalty: the cost of breaking a rule. Make it larger than anything breaking the rule could earn.
namespace QNativeExamples;

public static class Cost
{
    /// <summary>Choosing i costs c (or earns -c).</summary>
    public static IEnumerable<(int i, int j, double w)> Each(int i, double c) => new[] { (i, i, c) };

    /// <summary>Exactly k of the choices in ids: P (count - k)^2, without its constant.</summary>
    public static IEnumerable<(int i, int j, double w)> Exactly(int k, IReadOnlyList<int> ids, double p)
    {
        foreach (var a in ids) yield return (a, a, p * (1 - 2 * k));
        for (int x = 0; x < ids.Count; x++)
            for (int y = x + 1; y < ids.Count; y++)
                yield return (Math.Min(ids[x], ids[y]), Math.Max(ids[x], ids[y]), 2 * p);
    }

    /// <summary>Never a and b together.</summary>
    public static IEnumerable<(int i, int j, double w)> NotBoth(int a, int b, double p) =>
        new[] { (Math.Min(a, b), Math.Max(a, b), p) };

    /// <summary>If a, then b too.</summary>
    public static IEnumerable<(int i, int j, double w)> Implies(int a, int b, double p) =>
        new[] { (a, a, p), (Math.Min(a, b), Math.Max(a, b), -p) };

    /// <summary>The cost of one choice, given as bits (bit 0 last, as Quantum.Qaoa gives them).</summary>
    public static double Of(string bits, IEnumerable<(int i, int j, double w)> cost)
    {
        bool On(int b) => bits[bits.Length - 1 - b] == '1';
        return cost.Where(r => On(r.i) && On(r.j)).Sum(r => r.w);
    }

    /// <summary>Every choice of n bits with its cost, the cheapest first: to check QAOA's answer on small problems.
    /// (It tries 2^n choices; QAOA is meant for problems where that is too many.)</summary>
    public static (string bits, double cost)[] EveryChoice(int n, IEnumerable<(int i, int j, double w)> cost)
    {
        var rows = cost.ToList();
        return Enumerable.Range(0, 1 << n)
            .Select(x => Convert.ToString(x, 2).PadLeft(n, '0'))
            .Select(b => (b, Math.Round(Of(b, rows), 9)))
            .OrderBy(t => t.Item2).ThenBy(t => t.b, StringComparer.Ordinal)
            .ToArray();
    }
}
