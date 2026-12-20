// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// The QNative functions in C# (.NET 8 and newer): the same functions, with the same arguments and results, as the
// Excel add-in, the PostgreSQL extension and JavaScript, on libqarm's shared library (built with QARM_QNATIVE=ON;
// the NuGet package QNative has it for Windows, Linux and macOS).
//
//   using QNative;
//   var counts = Quantum.Counts("h 0; cx 0 1", 1000);                 // {"00": 507, "11": 493}
//   var h2 = Quantum.Vqe("II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312",
//                        "ry 0 p0; x 1; cx 0 1");                     // Energy -1.137306
//   var best = Quantum.Qaoa(costRows);                                 // the bits with the lowest cost
//
// Circuits, Hamiltonians and costs are written as on https://docs.qnative.site/functions/language.html. The backend
// is the last argument of each function: exact (the default), simulator, or ibm and qdmi (a quantum computer, set
// up in the config.json that QARM_CONFIG names). libqarm runs one call at a time; the calls here take turns.
#nullable enable
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Runtime.InteropServices;

namespace QNative
{
    /// <summary>A call that could not run: the reason, as the Excel add-in and the SQL extension give it.</summary>
    public class QNativeException : Exception { public QNativeException(string m) : base(m) { } }

    /// <summary>What QAOA found: the bits (bit 0 last), their cost, their share of the shots, the shots' mean cost.</summary>
    public sealed record QaoaResult(string Bits, double Cost, double Share, double Mean)
    {
        /// <summary>The numbers of the bits that are 1 (bit 0 is the last character of Bits).</summary>
        public int[] Ones => Enumerable.Range(0, Bits.Length).Where(i => Bits[Bits.Length - 1 - i] == '1').ToArray();
        /// <summary>The items whose bits are 1, for a cost whose bit i is items[i].</summary>
        public T[] Chosen<T>(IReadOnlyList<T> items) => Ones.Where(i => i < items.Count).Select(i => items[i]).ToArray();
    }

    /// <summary>How often a logical qubit in a code still came out wrong (QEC), and the standard error of that rate.</summary>
    public sealed record QecResult(double Rate, double StandardError);

    /// <summary>The lowest energy VQE found, and the parameters that give it.</summary>
    public sealed record VqeResult(double Energy, double[] Parameters);

    /// <summary>A molecule on qubits (Quantum.Molecule): its Hamiltonian for Vqe, Energy and Evolve (in Hartree, the
    /// nuclear repulsion included), the active electrons and orbitals, and the Hartree-Fock energy to compare with.</summary>
    public sealed record Molecule(string Hamiltonian, int Electrons, int Orbitals, int Qubits, int Terms, double HartreeFockEnergy,
                                  double NuclearRepulsion, string Mapping, int Multiplicity)
    {
        /// <summary>The UCCSD ansatz for this molecule: Quantum.Vqe(m.Hamiltonian, m.Uccsd()).</summary>
        public string Uccsd(string? excitations = null) => Quantum.Uccsd(Electrons, Orbitals, Mapping, Multiplicity, excitations);
    }

    /// <summary>The QNative functions.</summary>
    public static partial class Quantum
    {
        // ---------------------------------------------------------------- the functions, typed
        /// <summary>QNATIVE: the version, the backend and the config file in use.</summary>
        public static string Info(string? backend = null) => (string)One(Call("QNATIVE", backend))!;

        /// <summary>QRAND: random numbers from 0 to 1 from measured qubits.</summary>
        public static double[] Random(int count = 1, string? backend = null) =>
            Column(Call("QRAND", count, 1, backend)).Select(ToDouble).ToArray();

        /// <summary>QCOUNTS: runs a circuit shots times; each outcome (qubit 0 last) and how often it came.</summary>
        public static SortedDictionary<string, long> Counts(string circuit, int shots = 1000, string? backend = null)
        {
            var r = Call("QCOUNTS", circuit, shots, backend);
            var d = new SortedDictionary<string, long>(StringComparer.Ordinal);
            for (int i = 0; i < r.GetLength(0); i++)
                if (r[i, 0] is { } o && !(o is string s && s.Length == 0)) d[Text(o)] = (long)ToDouble(r[i, 1]);
            return d;
        }

        /// <summary>QCOUNTS with the outcomes asked for: a count for each, in their order (0 if it never came).</summary>
        public static long[] Counts(string circuit, IReadOnlyList<string> outcomes, int shots = 1000, string? backend = null)
        {
            var asked = new object?[outcomes.Count, 1];
            for (int i = 0; i < outcomes.Count; i++) asked[i, 0] = outcomes[i];
            return Column(Call("QCOUNTS", circuit, shots, backend, asked)).Select(v => (long)ToDouble(v)).ToArray();
        }

        /// <summary>QENERGY: the energy of a Hamiltonian in the state an ansatz prepares with the parameters.</summary>
        public static double Energy(string hamiltonian, string ansatz, double[]? parameters = null, int? shots = null,
                                    string? backend = null) =>
            ToDouble(One(Call("QENERGY", hamiltonian, ansatz, parameters is { Length: > 0 } ? parameters : null, shots, backend)));

        /// <summary>QENERGY for each row of parameters: one energy for each.</summary>
        public static double[] Energies(string hamiltonian, string ansatz, double[][] parameters, int? shots = null,
                                        string? backend = null) =>
            Column(Call("QENERGY", hamiltonian, ansatz, parameters, shots, backend)).Select(ToDouble).ToArray();

        /// <summary>QVQE: the lowest energy of a Hamiltonian over the ansatz's parameters, and those parameters.</summary>
        public static VqeResult Vqe(string hamiltonian, string ansatz, double[]? start = null, string? backend = null,
                                    int? iterations = null)
        {
            var r = Call("QVQE", hamiltonian, ansatz, start is { Length: > 0 } ? start : null, backend, iterations);
            var row = Row(r, 0);
            return new VqeResult(ToDouble(row[0]), row.Skip(1).Where(v => v is double).Select(ToDouble).ToArray());
        }

        /// <summary>QEVOLVE: the observable's value at each time, evolving from a basis state (bits, qubit 0 last).</summary>
        public static double[] Evolve(string hamiltonian, string observable, double[] times, string? initial = null,
                                      double? accuracy = null, string? backend = null)
        {
            var r = Call("QEVOLVE", hamiltonian, observable, times, initial, accuracy, backend);
            return Row(r, 0).Take(times.Length).Select(ToDouble).ToArray();
        }

        /// <summary>QAOA: the bits x0, x1, ... that make a cost smallest. A row (i, j, w) adds w when bits i and j
        /// are both 1; a row (i, i, w) adds w when bit i is 1.</summary>
        public static QaoaResult Qaoa(IEnumerable<(int i, int j, double w)> cost, int? layers = null, int? shots = null,
                                      string? backend = null, int? iterations = null)
        {
            var rows = cost.ToList();
            var g = new object?[rows.Count, 3];
            for (int k = 0; k < rows.Count; k++) { g[k, 0] = rows[k].i; g[k, 1] = rows[k].j; g[k, 2] = rows[k].w; }
            return QaoaOf(Call("QAOA", g, layers, shots, backend, iterations));
        }

        /// <summary>QAOA with the cost as text: "0 1 2; 0 -1; 1 -1", or Pauli strings of I and Z with coefficients.</summary>
        public static QaoaResult Qaoa(string cost, int? layers = null, int? shots = null, string? backend = null,
                                      int? iterations = null) =>
            QaoaOf(Call("QAOA", cost, layers, shots, backend, iterations));

        /// <summary>QEC: keeps a logical qubit in a code ("repetition", distance 2 to 12, or "surface", distance 3) for
        /// rounds of stabilizer measurements on the simulator with noise (a physical error rate such as 0.01), corrects it
        /// by matching, and gives how often it still came out wrong.</summary>
        public static QecResult Qec(string code, int distance, double noise = 0.01, int? rounds = null, int? shots = null)
        {
            var row = Row(Call("QEC", code, distance, rounds, noise, shots), 0);
            return new QecResult(ToDouble(row[0]), ToDouble(row[1]));
        }

        /// <summary>QEC with the noise as text: "p2=0.01 readout=0.02".</summary>
        public static QecResult Qec(string code, int distance, string noise, int? rounds = null, int? shots = null)
        {
            var row = Row(Call("QEC", code, distance, rounds, noise, shots), 0);
            return new QecResult(ToDouble(row[0]), ToDouble(row[1]));
        }

        /// <summary>A Hamiltonian from its terms (a Pauli string, qubit 0 last, and its coefficient), as the functions take it.</summary>
        public static string Hamiltonian(IEnumerable<(string pauli, double coefficient)> terms) =>
            string.Join("; ", terms.Select(t => $"{t.pauli} {t.coefficient.ToString("R", CultureInfo.InvariantCulture)}"));

        /// <summary>QMOLECULE: a molecule's Hamiltonian on qubits from its geometry (a Hartree-Fock calculation in the
        /// basis set, then fermions to qubits), for Vqe, Energy and Evolve. atoms: each atom's element (H to Ar) and its
        /// x, y, z in Angstrom (in Bohr with bohr: true). basis: sto-3g (the default) or 6-31g. mapping: jordan-wigner
        /// (the default), parity (two qubits fewer) or bravyi-kitaev. electrons and orbitals: the active space (all;
        /// two qubits for each orbital); frozenCore: the atoms' inner shells stay out of it.</summary>
        public static Molecule Molecule(IEnumerable<(string element, double x, double y, double z)> atoms, string? basis = null,
                                        int charge = 0, int? multiplicity = null, int? electrons = null, int? orbitals = null,
                                        string? mapping = null, bool bohr = false, bool frozenCore = false)
        {
            var rows = atoms.ToList();
            var g = new object?[rows.Count, 4];
            for (int k = 0; k < rows.Count; k++) { g[k, 0] = rows[k].element; g[k, 1] = rows[k].x; g[k, 2] = rows[k].y; g[k, 3] = rows[k].z; }
            return MoleculeOf(g, basis, charge, multiplicity, electrons, orbitals, mapping, bohr, frozenCore);
        }

        /// <summary>QMOLECULE with the geometry as text: "O 0 0 0.117; H 0 0.757 -0.469; H 0 -0.757 -0.469".</summary>
        public static Molecule Molecule(string geometry, string? basis = null, int charge = 0, int? multiplicity = null,
                                        int? electrons = null, int? orbitals = null, string? mapping = null, bool bohr = false,
                                        bool frozenCore = false) =>
            MoleculeOf(geometry, basis, charge, multiplicity, electrons, orbitals, mapping, bohr, frozenCore);

        static Molecule MoleculeOf(object geometry, string? basis, int charge, int? multiplicity, int? electrons, int? orbitals,
                                   string? mapping, bool bohr, bool frozenCore)
        {
            string options = string.Join(" ", new[] { basis, mapping, bohr ? "bohr" : null, frozenCore ? "frozen-core" : null }
                                              .Where(w => !string.IsNullOrEmpty(w)));
            var h = Call("QMOLECULE", geometry, options.Length > 0 ? options : null, charge, multiplicity, electrons, orbitals);
            var info = Call("QMOLECULE", geometry, (options + " info").Trim(), charge, multiplicity, electrons, orbitals);
            var facts = new Dictionary<string, double>();
            for (int i = 0; i < info.GetLength(0); i++) facts[Text(info[i, 0]!)] = ToDouble(info[i, 1]);
            var terms = new List<(string, double)>();
            for (int i = 0; i < h.GetLength(0); i++) terms.Add((Text(h[i, 0]!), ToDouble(h[i, 1])));
            int ne = (int)facts["active electrons"];
            return new Molecule(Hamiltonian(terms), ne, (int)facts["active orbitals"], (int)facts["qubits"], terms.Count,
                                facts["Hartree-Fock energy"], facts["nuclear repulsion"], mapping ?? "jordan-wigner",
                                multiplicity ?? 1 + (((int)facts["electrons"]) & 1));
        }

        /// <summary>QUCCSD: the UCCSD ansatz for a molecule's active electrons and orbitals, for Vqe and Energy: the
        /// Hartree-Fock state, then each single and double excitation with a parameter. The mapping is the
        /// Hamiltonian's. excitations: "sd" (the default), "s" or "d".</summary>
        public static string Uccsd(int electrons, int orbitals, string? mapping = null, int? multiplicity = null,
                                   string? excitations = null) =>
            string.Join("; ", Column(Call("QUCCSD", electrons, orbitals, mapping, multiplicity, excitations)).Select(v => Text(v!)));

        static QaoaResult QaoaOf(object?[,] r)
        {
            var row = Row(r, 0);
            return new QaoaResult(Text(row[0]!), ToDouble(row[1]), ToDouble(row[2]), ToDouble(row[3]));
        }

        // ---------------------------------------------------------------- any function, as the core has it
        /// <summary>A QNative function by name (QCOUNTS, QENERGY, ...), with its arguments in its order: null (left
        /// out), a number, a string, a bool, a one-dimensional array (one row), a jagged array or a 2-D array (rows).
        /// The result's cells: double, string, null (empty) or a QNativeErrorCell.</summary>
        public static object?[,] Call(string name, params object?[] args)
        {
            int f = Array.IndexOf(Functions, name.ToUpperInvariant());
            if (f < 0) throw new ArgumentException($"unknown function {name} (one of {string.Join(", ", Functions)})");
            if (args.Length > 6) throw new ArgumentException("at most 6 arguments");
            lock (Gate)
            {
                Init();
                var mem = new List<IntPtr>();
                IntPtr Alloc(int n) { var p = Marshal.AllocHGlobal(Math.Max(8, n)); mem.Add(p); return p; }
                var argv = Alloc(IntPtr.Size * 6);
                for (int i = 0; i < 6; i++) Marshal.WriteIntPtr(argv, i * IntPtr.Size, IntPtr.Zero);
                IntPtr res = Marshal.AllocHGlobal(ResultSize);
                try
                {
                    for (int i = 0; i < args.Length; i++)
                    {
                        if (args[i] is null) continue;                       // left out
                        var (cells, grid) = Cells(args[i]!);
                        int rows = cells.Length, cols = Math.Max(1, cells.Max(r => r.Length));
                        var c = Alloc(CellSize * rows * cols);
                        for (int ri = 0; ri < rows; ri++)
                            for (int ci = 0; ci < cols; ci++)
                                WriteCell(c + CellSize * (ri * cols + ci), ci < cells[ri].Length ? cells[ri][ci] : null, Alloc);
                        var a = Alloc(ArgSize);
                        Marshal.WriteIntPtr(a, 0, c);
                        Marshal.WriteInt32(a, IntPtr.Size, rows);
                        Marshal.WriteInt32(a, IntPtr.Size + 4, cols);
                        Marshal.WriteInt32(a, IntPtr.Size + 8, grid ? 1 : 0);
                        Marshal.WriteIntPtr(argv, i * IntPtr.Size, a);
                    }
                    int ok = Native.qn_call(f, argv, res);
                    try
                    {
                        if (ok == 0)
                        {
                            var why = Marshal.PtrToStringAnsi(res + 8 + IntPtr.Size) ?? "";
                            throw new QNativeException(why.Length > 0 ? why : "out of memory");
                        }
                        int rows = Marshal.ReadInt32(res), cols = Marshal.ReadInt32(res, 4);
                        var cp = Marshal.ReadIntPtr(res, 8);
                        var out_ = new object?[rows, cols];
                        for (int ri = 0; ri < rows; ri++)
                            for (int ci = 0; ci < cols; ci++)
                                out_[ri, ci] = ReadCell(cp + CellSize * (ri * cols + ci));
                        return out_;
                    }
                    finally { Native.qn_free(res); }
                }
                finally
                {
                    Marshal.FreeHGlobal(res);
                    foreach (var p in mem) Marshal.FreeHGlobal(p);
                }
            }
        }

        /// <summary>The QNative functions, in the core's order.</summary>
        public static readonly string[] Functions = { "QNATIVE", "QRAND", "QCOUNTS", "QENERGY", "QVQE", "QEVOLVE", "QAOA", "QMOLECULE", "QUCCSD", "QEC", "QANNEAL", "QRESULT", "QLATTICE", "QSEARCH", "QMIN", "QCOUNT", "QPERIOD", "QAMPEST", "QCOLLISION", "QSIMON", "QBV" };

        // ---------------------------------------------------------------- the core's structures
        // qn_cell { int kind; double num; const char *text; }        kind: 0 none, 1 number, 2 text, 3 error
        // qn_arg  { const qn_cell *c; int rows, cols, grid; }
        // qn_result { int rows, cols; qn_cell *c; char error[592]; }
#if UNITY_5_3_OR_NEWER
        const string Host = "Unity";
#else
        const string Host = "C#";
#endif
        static readonly object Gate = new();
        static bool ready;
        // a cell is 24 bytes on 64-bit systems and on 32-bit ARM (Android armeabi-v7a), where a double is 8-aligned
        const int CellSize = 24;
        static int ArgSize => IntPtr.Size + 12 + (IntPtr.Size == 8 ? 4 : 0);
        static int ResultSize => 8 + IntPtr.Size + 592 + 8;

        static void Init()
        {
            if (ready) return;
#if !UNITY_5_3_OR_NEWER
            Quantag.Qarm.Native.Init();                                     // QARM_LIB, if set, names the library
#endif
            var host = Marshal.StringToHGlobalAnsi(Host);                   // kept for the process's lifetime
            Native.qn_init(host, IntPtr.Zero, IntPtr.Zero);
            ready = true;
        }

        static (object?[][] cells, bool grid) Cells(object v)
        {
            switch (v)
            {
                case string or bool or sbyte or byte or short or ushort or int or uint or long or ulong or float or double or decimal:
                    return (new[] { new[] { v } }, false);
                case object?[,] g:
                {
                    var rows = new object?[g.GetLength(0)][];
                    for (int r = 0; r < rows.Length; r++) { rows[r] = new object?[g.GetLength(1)]; for (int c = 0; c < rows[r].Length; c++) rows[r][c] = g[r, c]; }
                    return (rows, true);
                }
                case double[,] d:
                {
                    var rows = new object?[d.GetLength(0)][];
                    for (int r = 0; r < rows.Length; r++) { rows[r] = new object?[d.GetLength(1)]; for (int c = 0; c < rows[r].Length; c++) rows[r][c] = d[r, c]; }
                    return (rows, true);
                }
                case System.Collections.IEnumerable e:
                {
                    var items = e.Cast<object?>().ToList();
                    if (items.Count > 0 && items.All(x => x is System.Collections.IEnumerable and not string))
                        return (items.Select(x => ((System.Collections.IEnumerable)x!).Cast<object?>().ToArray()).ToArray(), true);
                    return (new[] { items.ToArray() }, true);                  // a list: one row
                }
                default:
                    throw new ArgumentException($"an argument of type {v.GetType().Name}: a number, a string, a bool or an array of them");
            }
        }

        static void WriteCell(IntPtr c, object? x, Func<int, IntPtr> alloc)
        {
            Marshal.WriteInt32(c, 0, 0);
            Marshal.WriteInt64(c, 8, 0);
            Marshal.WriteIntPtr(c, 16, IntPtr.Zero);
            switch (x)
            {
                case null: return;
                case string s when s.Length == 0: return;
                case string s:
                {
                    var b = System.Text.Encoding.ASCII.GetBytes(s);
                    var t = alloc(b.Length + 1);
                    Marshal.Copy(b, 0, t, b.Length);
                    Marshal.WriteByte(t, b.Length, 0);
                    Marshal.WriteInt32(c, 0, 2);
                    Marshal.WriteIntPtr(c, 16, t);
                    return;
                }
                case bool b: Marshal.WriteInt32(c, 0, 1); Marshal.WriteInt64(c, 8, BitConverter.DoubleToInt64Bits(b ? 1 : 0)); return;
                default:
                    Marshal.WriteInt32(c, 0, 1);
                    Marshal.WriteInt64(c, 8, BitConverter.DoubleToInt64Bits(Convert.ToDouble(x, CultureInfo.InvariantCulture)));
                    return;
            }
        }

        static object? ReadCell(IntPtr c) => Marshal.ReadInt32(c, 0) switch
        {
            1 => BitConverter.Int64BitsToDouble(Marshal.ReadInt64(c, 8)),
            2 => Marshal.PtrToStringAnsi(Marshal.ReadIntPtr(c, 16)),
            3 => new QNativeErrorCell(BitConverter.Int64BitsToDouble(Marshal.ReadInt64(c, 8)) == 1 ? "no memory" : "a value that cannot be used"),
            _ => null,
        };

        static object? One(object?[,] r) => r.Length > 0 ? r[0, 0] : null;
        static object?[] Row(object?[,] r, int i) => Enumerable.Range(0, r.GetLength(1)).Select(c => r[i, c]).ToArray();
        static IEnumerable<object?> Column(object?[,] r) => Enumerable.Range(0, r.GetLength(0)).Select(i => r[i, 0]);
        static string Text(object o) => o is double d ? d.ToString("R", CultureInfo.InvariantCulture) : o.ToString()!;
        static double ToDouble(object? v) => v switch
        {
            double d => d,
            QNativeErrorCell e => throw new QNativeException(e.Why),
            null => double.NaN,
            _ => Convert.ToDouble(v, CultureInfo.InvariantCulture),
        };

        static class Native
        {
#if UNITY_IOS && !UNITY_EDITOR
            const string L = "__Internal";                                  // linked statically into the app
#else
            const string L = "qarm";
#endif
            [DllImport(L)] internal static extern void qn_init(IntPtr host, IntPtr config, IntPtr guard);
            [DllImport(L)] internal static extern int qn_call(int f, IntPtr args, IntPtr result);
            [DllImport(L)] internal static extern void qn_free(IntPtr result);
        }
    }

    /// <summary>A cell of a result that holds an error, as Excel's #VALUE! or #NUM!.</summary>
    public sealed record QNativeErrorCell(string Why);
}
