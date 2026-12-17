// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Two textbook algorithms, for the curious: Grover's search over a list, and Shor's algorithm breaking a tiny RSA key.
// Here the quantum program is written out: a circuit as text (see https://docs.qnative.site/functions/language.html).
// "h 0-3" puts qubits 0 to 3 into superposition, "iqft 0-7" is the inverse quantum Fourier transform, and an
// "oracle" or "phase" line holds the ordinary function of the algorithm, given as a table of its values.
package qnative.examples;

import java.math.BigInteger;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import site.qnative.Quantum;

public final class Algorithms {
    private Algorithms() {
    }

    public static void run() {
        grover();
        breakRsa();
    }

    /**
     * Runs a circuit with an oracle table (a row for each input x, a column for each oracle line): each outcome and
     * how often it came. Quantum.call passes QCOUNTS' fifth argument, the oracle.
     */
    static Map<String, Long> countsWithOracle(String circuit, double[][] oracle, int shots) {
        Object[][] r = Quantum.call("QCOUNTS", circuit, shots, null, null, oracle);
        Map<String, Long> counts = new LinkedHashMap<>();
        for (Object[] row : r)
            if (row[0] instanceof String outcome && !outcome.isEmpty()) counts.put(outcome, ((Double) row[1]).longValue());
        return counts;
    }

    // ---- Grover: 16 spices, one of them wanted. Asking "is it this one?" item by item takes 8 questions on average;
    // Grover's algorithm asks about all of them at once and needs 3 rounds, about (pi / 4) sqrt(16).
    // A round marks the wanted item ("phase 0-3", column 1 of the table) and reflects about the mean
    // ("h 0-3; phase 0-3 2; h 0-3", where column 2 marks every x but 0).
    static void grover() {
        System.out.println("-- Grover's search");
        List<String> spices = List.of("anise", "basil", "cardamom", "cinnamon", "clove", "cumin", "dill", "fennel",
                "ginger", "mace", "nutmeg", "paprika", "pepper", "saffron", "thyme", "vanilla");
        double[][] table = new double[16][];
        for (int x = 0; x < 16; x++) table[x] = new double[] {spices.get(x).equals("saffron") ? 1 : 0, x != 0 ? 1 : 0};

        // the chance of measuring saffron after each number of rounds: it rises, then falls
        for (int rounds = 0; rounds <= 5; rounds++) {
            Map<String, Long> c = countsWithOracle(search(rounds), table, 1000);
            double found = c.getOrDefault("1101", 0L) / 1000.0;
            double theory = Math.pow(Math.sin((2 * rounds + 1) * Math.asin(0.25)), 2);
            System.out.println(String.format(Locale.ROOT, "%d rounds: found %.2f, theory %.2f", rounds, found, theory));
        }
        // (the found shares vary a little from run to run)
        // 0 rounds: found 0.06, theory 0.06
        // 1 rounds: found 0.46, theory 0.47
        // 2 rounds: found 0.91, theory 0.91
        // 3 rounds: found 0.96, theory 0.96
        // 4 rounds: found 0.58, theory 0.58
        // 5 rounds: found 0.13, theory 0.13

        String one = countsWithOracle(search(3), table, 1).keySet().iterator().next();   // one measurement after 3 rounds
        System.out.println("measured " + one + ": " + spices.get(Integer.parseInt(one, 2)));
        // measured 1101: saffron   (4 times in 100 it is another spice: run it again)
    }

    static String search(int rounds) {
        return "h 0-3" + "; phase 0-3; h 0-3; phase 0-3 2; h 0-3".repeat(rounds);
    }

    // ---- Break a tiny RSA key. Alice publishes n = 4369 and e = 5, and locks the letters of "QNTM" with them:
    // locked = byte^e mod n. Unlocking needs n's two secret primes. Shor's algorithm finds the period r of a^x mod n:
    // the circuit puts every x from 0 to 255 into 8 qubits at once, writes a^x mod n into 13 more qubits (the
    // oracle), and the Fourier transform turns the repetition into peaks at multiples of 256 / r.
    static void breakRsa() {
        System.out.println("-- breaking a tiny RSA key");
        BigInteger n = BigInteger.valueOf(4369), e = BigInteger.valueOf(5), a = BigInteger.valueOf(15);
        long[] locked = {3464, 3729, 3399, 790};

        double[][] powers = new double[256][];                  // the oracle: a^x mod n for x = 0 .. 255
        for (int x = 0; x < 256; x++) powers[x] = new double[] {a.modPow(BigInteger.valueOf(x), n).doubleValue()};

        int r = 1;
        for (String outcome : countsWithOracle("h 0-7; oracle 0-7 8-20; iqft 0-7", powers, 20).keySet()) {
            int y = Integer.parseInt(outcome.substring(outcome.length() - 8), 2);   // qubits 0-7: the last 8 bits
            if (y > 0) r = Math.max(r, 256 / BigInteger.valueOf(y).gcd(BigInteger.valueOf(256)).intValue());
        }
        BigInteger half = a.modPow(BigInteger.valueOf(r / 2), n);
        BigInteger p = half.subtract(BigInteger.ONE).gcd(n), q = half.add(BigInteger.ONE).gcd(n);
        System.out.println("period " + r + ": n = " + p + " x " + q);
        // period 32: n = 17 x 257

        // With the primes, the private key d is the inverse of e modulo (p - 1)(q - 1), and byte = locked^d mod n.
        BigInteger d = e.modInverse(p.subtract(BigInteger.ONE).multiply(q.subtract(BigInteger.ONE)));
        StringBuilder message = new StringBuilder();
        for (long c : locked) message.append((char) BigInteger.valueOf(c).modPow(d, n).intValue());
        System.out.println("private key d = " + d + ", the message: " + message);
        // private key d = 3277, the message: QNTM
    }
}
