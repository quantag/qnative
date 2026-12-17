// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Molecules and quantum dynamics: the energy of the hydrogen molecule with the variational quantum eigensolver (VQE),
// its energy curve as the atoms move apart, and spins after a field is switched on.
//
// A Hamiltonian (the energy of a system) is a sum of terms: a string of I, X, Y, Z (one letter for each qubit, the
// last letter is qubit 0) and a coefficient. Quantum.hamiltonian makes the text the functions take from the strings
// and their coefficients.
package qnative.examples;

import java.util.List;
import java.util.Locale;
import site.qnative.Quantum;
import site.qnative.VqeResult;

public final class Molecules {
    private Molecules() {
    }

    // H2 in the smallest basis set (STO-3G): 4 qubits, one for each spin orbital. The coefficients come from the
    // molecule's integrals (PySCF) for 8 distances between the atoms, in Angstrom; energies are in Hartree (Ha).
    // Each distance has two classical answers to compare with: Hartree-Fock and the exact energy in this basis.
    record Bond(double distance, double[] c, double hartreeFock, double exact) {
    }

    static final String[] PAULIS =
        {"IIII", "IIIZ", "IIZI", "IIZZ", "IZII", "IZIZ", "IZZI", "ZIII", "ZIIZ", "ZIZI", "ZZII", "XXXX", "XXYY", "YYXX", "YYYY"};

    static final List<Bond> H2 = List.of(
        new Bond(0.5,   new double[] {0.3798313518, 0.2139353102, -0.3691443152, 0.1345924035, 0.2139353102, 0.1799265098, 0.1768099604, -0.3691443152, 0.1768099604, 0.1862098426, 0.1345924035, 0.0422175569, 0.0422175569, 0.0422175569, 0.0422175569}, -1.042996, -1.055160),
        new Bond(0.6,   new double[] {0.1323661680, 0.1948086774, -0.2992051092, 0.1287656134, 0.1948086774, 0.1753344323, 0.1721982744, -0.2992051092, 0.1721982744, 0.1811265061, 0.1287656134, 0.0434326609, 0.0434326609, 0.0434326609, 0.0434326609}, -1.101128, -1.116286),
        new Bond(0.735, new double[] {-0.0905789861, 0.1721839326, -0.2257534922, 0.1209126326, 0.1721839326, 0.1689275387, 0.1661454326, -0.2257534922, 0.1661454326, 0.1746434307, 0.1209126326, 0.0452327999, 0.0452327999, 0.0452327999, 0.0452327999}, -1.116999, -1.137306),
        new Bond(0.9,   new double[] {-0.2590541222, 0.1490747884, -0.1607124911, 0.1116272340, 0.1490747884, 0.1611381638, 0.1592701575, -0.1607124911, 0.1592701575, 0.1673712595, 0.1116272340, 0.0476429234, 0.0476429234, 0.0476429234, 0.0476429234}, -1.091914, -1.120560),
        new Bond(1.1,   new double[] {-0.3796856953, 0.1265401095, -0.1048557677, 0.1010283003, 0.1265401095, 0.1522929196, 0.1518338569, -0.1048557677, 0.1518338569, 0.1593699693, 0.1010283003, 0.0508055567, 0.0508055567, 0.0508055567, 0.0508055567}, -1.036539, -1.079193),
        new Bond(1.4,   new double[] {-0.4738003160, 0.1005355744, -0.0490323644, 0.0867874988, 0.1005355744, 0.1412046815, 0.1425430211, -0.0490323644, 0.1425430211, 0.1489118970, 0.0867874988, 0.0557555223, 0.0557555223, 0.0557555223, 0.0557555223}, -0.941481, -1.015468),
        new Bond(1.8,   new double[] {-0.5236765964, 0.0760879810, -0.0063218106, 0.0713083212, 0.0760879810, 0.1309272611, 0.1333125696, -0.0063218106, 0.1333125696, 0.1379625522, 0.0713083212, 0.0620042484, 0.0620042484, 0.0620042484, 0.0620042484}, -0.828848, -0.961817),
        new Bond(2.3,   new double[] {-0.5413707094, 0.0574218431, 0.0197178354, 0.0571201179, 0.0574218431, 0.1234014874, 0.1255656314, 0.0197178354, 0.1255656314, 0.1283954147, 0.0571201179, 0.0684455135, 0.0684455135, 0.0684455135, 0.0684455135}, -0.730353, -0.938922));

    static String hamiltonian(Bond b) {
        return Quantum.hamiltonian(PAULIS, b.c());
    }

    // The ansatz: the Hartree-Fock state (one electron of each spin in the lower orbital: "x 0; x 2"), turned by the
    // angle p0 towards the state with both electrons in the upper orbital. That mixture is what Hartree-Fock lacks.
    static final String ANSATZ = "x 0; x 2; rot XXXY p0";

    public static void run() {
        System.out.println("-- the hydrogen molecule");
        Bond h2 = H2.get(2);                                   // 0.735 Angstrom
        VqeResult vqe = Quantum.vqe(hamiltonian(h2), ANSATZ);
        System.out.println(String.format(Locale.ROOT, "VQE %.6f Ha at angle %.4f; exact %.6f, Hartree-Fock %.6f",
                vqe.energy(), vqe.parameters()[0], h2.exact(), h2.hartreeFock()));
        // VQE -1.137306 Ha at angle 0.1118; exact -1.137306, Hartree-Fock -1.116999

        // One VQE for each distance. The lowest point is the bond length (0.74 Angstrom in experiment). Far apart,
        // Hartree-Fock is badly wrong and VQE stays exact: the difference is the correlation energy.
        System.out.println("-- its energy curve");
        System.out.println("bond   VQE        exact      correlation");
        Bond lowest = null;
        double min = Double.MAX_VALUE;
        for (Bond b : H2) {
            double e = Quantum.vqe(hamiltonian(b), ANSATZ).energy();
            System.out.println(String.format(Locale.ROOT, "%-5s  %.6f  %.6f  %5.1f mHa  %s", Cost.num(b.distance()), e,
                    b.exact(), (b.hartreeFock() - e) * 1000, "#".repeat((int) Math.round((e + 1.15) * 150))));
            if (e < min) {
                min = e;
                lowest = b;
            }
        }
        System.out.println("bond length: " + lowest.distance() + " Angstrom");
        // bond   VQE        exact      correlation
        // 0.5    -1.055160  -1.055160   12.2 mHa  ##############
        // ...
        // 2.3    -0.938922  -0.938922  208.6 mHa  ################################
        // bond length: 0.735 Angstrom

        // ---- Spins after a field is switched on: a chain of four spins (tiny magnets), all pointing up. Neighbours
        // are coupled (ZZ), and at time 0 a field across them (X) is switched on. Quantum.evolve gives an observable
        // at each time: here the mean direction of the four.
        System.out.println("-- spins in a field");
        String chain = Quantum.hamiltonian(
            new String[] {"IIZZ", "IZZI", "ZZII", "IIIX", "IIXI", "IXII", "XIII"},     // the couplings, then the field
            new double[] {-1, -1, -1, -0.9, -0.9, -0.9, -0.9});
        double[] times = new double[9];
        for (int k = 0; k < times.length; k++) times[k] = k * 0.5;
        double[] up = Quantum.evolve(chain, "IIIZ 0.25; IIZI 0.25; IZII 0.25; ZIII 0.25", times);
        for (int k = 0; k < times.length; k++)
            System.out.println(String.format(Locale.ROOT, "t = %-3s  %6.3f  %s*", Cost.num(times[k]), up[k],
                    ".".repeat(Math.max(0, (int) Math.round(20 + 20 * up[k])))));
        // t = 0     1.000  ........................................*
        // t = 0.5   0.686  ..................................*
        // ...
    }
}
