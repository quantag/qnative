# QNative examples in C#

Quantum computing from C#, with the NuGet package [QNative](https://www.nuget.org/packages/QNative): one console
project, a file for each subject. The page [Quantum in C#](https://docs.qnative.site/csharp/) walks through them.

```
dotnet run                    all of them
dotnet run -- optimization    Optimization.cs: projects, seating, a portfolio, a knapsack, two vans (QAOA)
dotnet run -- random          Random.cs: dice, pi, an option's price from quantum random numbers
dotnet run -- molecules       Molecules.cs: the hydrogen molecule (VQE), spins in a field
dotnet run -- algorithms      Algorithms.cs: Grover's search over a list, breaking a tiny RSA key (Shor)
```

`Cost.cs` turns wishes about yes/no choices ("exactly two", "never both", "if this, then that") into the cost
rows that `Quantum.Qaoa` takes, and tries every choice to check an answer on small problems.

Needs the .NET 8 SDK or newer, on Windows x64, Linux x64 or ARM64, or macOS. Everything runs on this computer, on an
exact simulator of a small quantum computer. The comment after each example shows what it prints.
`tests/test_csharp_examples.py` runs them and checks that they do.
