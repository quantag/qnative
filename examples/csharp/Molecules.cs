// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Molecules and quantum dynamics: the energy of the hydrogen molecule with the variational quantum eigensolver (VQE),
// its energy curve as the atoms move apart, and spins after a field is switched on.
//
// A Hamiltonian (the energy of a system) is a sum of terms: a string of I, X, Y, Z (one letter for each qubit, the
// last letter is qubit 0) and a coefficient. Here it is a list of (pauli, coefficient) records, and
// Quantum.Hamiltonian makes the text the functions take.
using QNative;

namespace QNativeExamples;

public static class Molecules
{
    // H2 in the smallest basis set (STO-3G): 4 qubits, one for each spin orbital. The coefficients come from the
    // molecule's integrals (PySCF) for 8 distances between the atoms, in Angstrom; energies are in Hartree (Ha).
    // Each distance has two classical answers to compare with: Hartree-Fock and the exact energy in this basis.
    record Bond(double Distance, double[] C, double HartreeFock, double Exact);

    static readonly string[] Paulis =
        { "IIII", "IIIZ", "IIZI", "IIZZ", "IZII", "IZIZ", "IZZI", "ZIII", "ZIIZ", "ZIZI", "ZZII", "XXXX", "XXYY", "YYXX", "YYYY" };

    static readonly Bond[] H2 =
    {
        new(0.5,   new[] { 0.3798313518, 0.2139353102, -0.3691443152, 0.1345924035, 0.2139353102, 0.1799265098, 0.1768099604, -0.3691443152, 0.1768099604, 0.1862098426, 0.1345924035, 0.0422175569, 0.0422175569, 0.0422175569, 0.0422175569 }, -1.042996, -1.055160),
        new(0.6,   new[] { 0.1323661680, 0.1948086774, -0.2992051092, 0.1287656134, 0.1948086774, 0.1753344323, 0.1721982744, -0.2992051092, 0.1721982744, 0.1811265061, 0.1287656134, 0.0434326609, 0.0434326609, 0.0434326609, 0.0434326609 }, -1.101128, -1.116286),
        new(0.735, new[] { -0.0905789861, 0.1721839326, -0.2257534922, 0.1209126326, 0.1721839326, 0.1689275387, 0.1661454326, -0.2257534922, 0.1661454326, 0.1746434307, 0.1209126326, 0.0452327999, 0.0452327999, 0.0452327999, 0.0452327999 }, -1.116999, -1.137306),
        new(0.9,   new[] { -0.2590541222, 0.1490747884, -0.1607124911, 0.1116272340, 0.1490747884, 0.1611381638, 0.1592701575, -0.1607124911, 0.1592701575, 0.1673712595, 0.1116272340, 0.0476429234, 0.0476429234, 0.0476429234, 0.0476429234 }, -1.091914, -1.120560),
        new(1.1,   new[] { -0.3796856953, 0.1265401095, -0.1048557677, 0.1010283003, 0.1265401095, 0.1522929196, 0.1518338569, -0.1048557677, 0.1518338569, 0.1593699693, 0.1010283003, 0.0508055567, 0.0508055567, 0.0508055567, 0.0508055567 }, -1.036539, -1.079193),
        new(1.4,   new[] { -0.4738003160, 0.1005355744, -0.0490323644, 0.0867874988, 0.1005355744, 0.1412046815, 0.1425430211, -0.0490323644, 0.1425430211, 0.1489118970, 0.0867874988, 0.0557555223, 0.0557555223, 0.0557555223, 0.0557555223 }, -0.941481, -1.015468),
        new(1.8,   new[] { -0.5236765964, 0.0760879810, -0.0063218106, 0.0713083212, 0.0760879810, 0.1309272611, 0.1333125696, -0.0063218106, 0.1333125696, 0.1379625522, 0.0713083212, 0.0620042484, 0.0620042484, 0.0620042484, 0.0620042484 }, -0.828848, -0.961817),
        new(2.3,   new[] { -0.5413707094, 0.0574218431, 0.0197178354, 0.0571201179, 0.0574218431, 0.1234014874, 0.1255656314, 0.0197178354, 0.1255656314, 0.1283954147, 0.0571201179, 0.0684455135, 0.0684455135, 0.0684455135, 0.0684455135 }, -0.730353, -0.938922),
    };

    static string Hamiltonian(Bond b) => Quantum.Hamiltonian(Paulis.Zip(b.C));

    // The ansatz: the Hartree-Fock state (one electron of each spin in the lower orbital: "x 0; x 2"), turned by the
    // angle p0 towards the state with both electrons in the upper orbital. That mixture is what Hartree-Fock lacks.
    const string Ansatz = "x 0; x 2; rot XXXY p0";

    public static void Run()
    {
        Console.WriteLine("-- the hydrogen molecule");
        var h2 = H2.Single(b => b.Distance == 0.735);
        var vqe = Quantum.Vqe(Hamiltonian(h2), Ansatz);
        Console.WriteLine($"VQE {vqe.Energy:0.000000} Ha at angle {vqe.Parameters[0]:0.0000}; exact {h2.Exact:0.000000}, Hartree-Fock {h2.HartreeFock:0.000000}");
        // VQE -1.137306 Ha at angle 0.1118; exact -1.137306, Hartree-Fock -1.116999

        // One VQE for each distance. The lowest point is the bond length (0.74 Angstrom in experiment). Far apart,
        // Hartree-Fock is badly wrong and VQE stays exact: the difference is the correlation energy.
        Console.WriteLine("-- its energy curve");
        Console.WriteLine("bond   VQE        exact      correlation");
        var curve = H2.Select(b => (b, e: Quantum.Vqe(Hamiltonian(b), Ansatz).Energy)).ToArray();
        foreach (var (b, e) in curve)
            Console.WriteLine($"{b.Distance,-5}  {e:0.000000}  {b.Exact:0.000000}  {(b.HartreeFock - e) * 1000,5:0.0} mHa  {new string('#', (int)Math.Round((e + 1.15) * 150))}");
        Console.WriteLine($"bond length: {curve.MinBy(t => t.e).b.Distance} Angstrom");
        // bond   VQE        exact      correlation
        // 0.5    -1.055160  -1.055160   12.2 mHa  ##############
        // ...
        // 2.3    -0.938922  -0.938922  208.6 mHa  ################################
        // bond length: 0.735 Angstrom

        // ---- Spins after a field is switched on: a chain of four spins (tiny magnets), all pointing up. Neighbours
        // are coupled (ZZ), and at time 0 a field across them (X) is switched on. Quantum.Evolve gives an observable
        // at each time: here the mean direction of the four.
        Console.WriteLine("-- spins in a field");
        var chain = Quantum.Hamiltonian(new[]
        {
            ("IIZZ", -1.0), ("IZZI", -1.0), ("ZZII", -1.0),                  // the couplings
            ("IIIX", -0.9), ("IIXI", -0.9), ("IXII", -0.9), ("XIII", -0.9),  // the field
        });
        var times = Enumerable.Range(0, 9).Select(k => k * 0.5).ToArray();
        var up = Quantum.Evolve(chain, "IIIZ 0.25; IIZI 0.25; IZII 0.25; ZIII 0.25", times);
        for (int k = 0; k < times.Length; k++)
            Console.WriteLine($"t = {times[k],-3}  {up[k],6:0.000}  {new string('.', Math.Max(0, (int)Math.Round(20 + 20 * up[k])))}*");
        // t = 0     1.000  ........................................*
        // t = 0.5   0.686  ..................................*
        // ...
    }
}
