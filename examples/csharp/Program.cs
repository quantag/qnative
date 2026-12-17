// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// The C# examples of QNative, one file for each subject:
//
//   dotnet run                    all of them
//   dotnet run -- optimization    Optimization.cs: projects, seating, a portfolio, a knapsack, two vans (QAOA)
//   dotnet run -- random          Random.cs: dice, pi, an option's price from quantum random numbers
//   dotnet run -- molecules       Molecules.cs: the hydrogen molecule (VQE), spins in a field
//   dotnet run -- algorithms      Algorithms.cs: Grover's search over a list, breaking a tiny RSA key (Shor)
//
// Everything runs on this computer, on an exact simulator of a small quantum computer. The comment after an example
// shows what it prints; some numbers vary a little from run to run.
using QNativeExamples;

var examples = new (string name, Action run)[]
{
    ("optimization", Optimization.Run),
    ("random", RandomNumbers.Run),
    ("molecules", Molecules.Run),
    ("algorithms", Algorithms.Run),
};

var asked = args.Length > 0 ? args[0].ToLowerInvariant() : null;
var chosen = examples.Where(e => asked is null || e.name == asked).ToArray();
if (chosen.Length == 0)
{
    Console.Error.WriteLine($"no example \"{args[0]}\": one of {string.Join(", ", examples.Select(e => e.name))}");
    return 1;
}
Console.WriteLine(QNative.Quantum.Info());
foreach (var (name, run) in chosen)
{
    Console.WriteLine();
    Console.WriteLine($"==== {name}");
    run();
}
return 0;
