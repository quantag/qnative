// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Optimization with QAOA: which projects to do, how to seat guests, which assets to hold, what to pack, how to load
// two vans. Each is a choice of yes/no bits, and the data is ordinary C# lists. Cost.cs turns wishes into cost rows.
using QNative;

namespace QNativeExamples;

public static class Optimization
{
    public static void Run()
    {
        Projects();
        Seating();
        Portfolio();
        Knapsack();
        Vans();
    }

    // ---- Which projects? Four projects, and the team can do exactly two. Which two are worth the most?
    static void Projects()
    {
        Console.WriteLine("-- which projects");
        string[] names = { "Website", "App", "Training", "Shop" };
        double[] value = { 5, 4, 3, 6 };
        var ids = Enumerable.Range(0, names.Length).ToArray();

        var cost = ids.SelectMany(i => Cost.Each(i, -value[i]))        // a project earns its value
                      .Concat(Cost.Exactly(2, ids, 10))                 // and the team does exactly two
                      .ToList();
        var best = Quantum.Qaoa(cost);
        Console.WriteLine($"{best.Bits}  cost {best.Cost}  -> {string.Join(", ", best.Chosen(names))}");
        // 1001  cost -51  -> Website, Shop

        // Website and Shop need the same people: add a rule, and the answer follows.
        var clash = Quantum.Qaoa(cost.Concat(Cost.NotBoth(0, 3, 10)));
        Console.WriteLine($"{clash.Bits}  cost {clash.Cost}  -> {string.Join(", ", clash.Chosen(names))}");
        // 1010  cost -50  -> App, Shop

        // Is that the best? A small problem can be checked by trying every choice. The cheapest three of the 16:
        foreach (var (bits, c) in Cost.EveryChoice(4, cost).Take(3)) Console.WriteLine($"{bits}  {c}");
        // 1001  -51
        // 1010  -50
        // 0011  -49
    }

    // ---- Seating guests: six guests, two tables, and some pairs should not sit together (the larger the number,
    // the more so). Seating a pair at different tables "cuts" their edge; the best seating cuts the most weight.
    // For an edge (a, b) of weight w the rows (a, b, 2w), (a, a, -w), (b, b, -w) add -w exactly when it is cut.
    static void Seating()
    {
        Console.WriteLine("-- seating guests");
        string[] guests = { "Ada", "Bela", "Chen", "Dana", "Emil", "Fay" };
        var rivalries = new (int a, int b, double strength)[]
            { (0, 1, 3), (0, 2, 3), (1, 2, 2), (1, 3, 2), (2, 4, 3), (3, 4, 1), (3, 5, 2), (4, 5, 2) };

        var cost = rivalries.SelectMany(r => new[] { (r.a, r.b, 2 * r.strength), (r.a, r.a, -r.strength), (r.b, r.b, -r.strength) })
                            .Append((0, 0, 0.5))          // Ada stays at table A: without it each seating has a mirror image
                            .ToList();
        var best = Quantum.Qaoa(cost);
        var atB = best.Ones.ToHashSet();
        Console.WriteLine("A: " + string.Join(", ", guests.Where((_, g) => !atB.Contains(g))));
        Console.WriteLine("B: " + string.Join(", ", guests.Where((_, g) => atB.Contains(g))));
        double cut = rivalries.Where(r => atB.Contains(r.a) != atB.Contains(r.b)).Sum(r => r.strength);
        Console.WriteLine($"cut {cut} of {rivalries.Sum(r => r.strength)}");
        // A: Ada, Dana, Emil
        // B: Bela, Chen, Fay
        // cut 15 of 18
    }

    // ---- A portfolio, for each appetite for risk: six assets, hold exactly three. The cost is
    // q x risk - return + P (count - 3)^2, where q says how much risk hurts. One QAOA for each q.
    static void Portfolio()
    {
        Console.WriteLine("-- a portfolio");
        string[] assets = { "Bonds", "Gold", "Bank", "Tech", "Pharma", "Retail" };
        double[] ret = { 0.03, 0.05, 0.07, 0.12, 0.10, 0.06 };
        double[,] cov =
        {
            { 0.002,  0.001,  0.000, -0.002, 0.000, 0.001 },
            { 0.001,  0.012, -0.004, -0.006, 0.001, 0.000 },
            { 0.000, -0.004,  0.030,  0.022, 0.008, 0.012 },
            { -0.002, -0.006, 0.022,  0.070, 0.010, 0.014 },
            { 0.000,  0.001,  0.008,  0.010, 0.025, 0.006 },
            { 0.001,  0.000,  0.012,  0.014, 0.006, 0.020 },
        };
        int n = assets.Length;
        var ids = Enumerable.Range(0, n).ToArray();
        foreach (var q in new[] { 0.5, 2.5, 8 })
        {
            var cost = new List<(int i, int j, double w)>();
            for (int i = 0; i < n; i++) cost.Add((i, i, q * cov[i, i] - ret[i]));        // an asset alone: its risk and return
            for (int i = 0; i < n; i++)
                for (int j = i + 1; j < n; j++) cost.Add((i, j, 2 * q * cov[i, j]));      // two together: their covariance
            cost.AddRange(Cost.Exactly(3, ids, 1));
            var best = Quantum.Qaoa(cost);
            var hold = best.Ones;
            double r = hold.Sum(i => ret[i]);
            double risk = hold.Sum(i => hold.Sum(j => cov[i, j]));
            Console.WriteLine($"q = {q,-3}  {string.Join(", ", best.Chosen(assets)),-20}  return {r:0.00}  risk {risk:0.000}");
        }
        // q = 0.5  Gold, Tech, Pharma    return 0.27  risk 0.117
        // q = 2.5  Bonds, Gold, Pharma   return 0.18  risk 0.043
        // q = 8    Bonds, Gold, Bank     return 0.15  risk 0.038
    }

    // ---- A knapsack: five items with a value and a weight, and the bag holds 7 kg. "At most 7" becomes "exactly 7"
    // with three more bits that stand for 1, 2 and 4 kg of room left: P (weight + slack - 7)^2.
    static void Knapsack()
    {
        Console.WriteLine("-- a knapsack");
        var items = new (string name, double value, double kg)[]
            { ("Laptop", 7, 4), ("Camera", 5, 3), ("Book", 3, 1), ("Jacket", 4, 3), ("Snacks", 3, 2) };
        const double room = 7;
        var bits = items.Select(t => (t.value, t.kg))
                        .Concat(new (double value, double kg)[] { (0, 1), (0, 2), (0, 4) })   // the slack bits
                        .ToArray();
        double p = 1 + items.Max(t => t.value);               // a kilogram too many costs more than any item earns
        var cost = new List<(int i, int j, double w)>();
        for (int i = 0; i < bits.Length; i++) cost.Add((i, i, p * (bits[i].kg * bits[i].kg - 2 * room * bits[i].kg) - bits[i].value));
        for (int i = 0; i < bits.Length; i++)
            for (int j = i + 1; j < bits.Length; j++) cost.Add((i, j, 2 * p * bits[i].kg * bits[j].kg));
        var best = Quantum.Qaoa(cost);
        var pack = best.Ones.Where(i => i < items.Length).Select(i => items[i]).ToArray();
        Console.WriteLine($"{string.Join(", ", pack.Select(t => t.name))}: value {pack.Sum(t => t.value)}, {pack.Sum(t => t.kg)} kg");
        // Laptop, Book, Snacks: value 13, 7 kg
    }

    // ---- Two vans, equal loads: eight consignments, the loads as equal as they can be. Bit i says that consignment i
    // goes on van B. With s = +1 for van A and -1 for van B the difference of the loads is sum(kg s); its square is
    // the cost (in units of 100 kg, to keep the numbers small).
    static void Vans()
    {
        Console.WriteLine("-- two vans");
        var load = new (string customer, double kg)[]
            { ("Alder", 400), ("Birch", 390), ("Cedar", 350), ("Elm", 270), ("Fir", 270), ("Larch", 240), ("Oak", 130), ("Pine", 110) };
        double total = load.Sum(c => c.kg);
        var cost = new List<(int i, int j, double w)>();
        for (int i = 0; i < load.Length; i++)
        {
            cost.Add((i, i, -4 * load[i].kg * (total - load[i].kg) / 1e4));
            for (int j = i + 1; j < load.Length; j++) cost.Add((i, j, 8 * load[i].kg * load[j].kg / 1e4));
        }
        cost.Add((0, 0, 1));                                   // Alder goes on van A: no mirror images
        var onB = Quantum.Qaoa(cost).Ones.ToHashSet();
        foreach (var van in new[] { "A", "B" })
        {
            var mine = load.Where((_, i) => onB.Contains(i) == (van == "B")).ToArray();
            Console.WriteLine($"van {van}: {string.Join(", ", mine.Select(c => c.customer)),-26} {mine.Sum(c => c.kg)} kg");
        }
        // van A: Alder, Elm, Fir, Oak       1070 kg
        // van B: Birch, Cedar, Larch, Pine  1090 kg
    }
}
