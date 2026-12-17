// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Wishes about yes/no choices, as cost rows for Quantum.qaoa. A choice is bits x0, x1, ... (each 0 or 1); a row
// {i, j, w} adds w to the cost when bits i and j are both 1, and a row {i, i, w} adds w when bit i is 1. QAOA looks
// for the bits with the lowest total. The rows of several wishes are one cost: put them into one list.
//
// p is a penalty: the cost of breaking a rule. Make it larger than anything breaking the rule could earn.
package qnative.examples;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

public final class Cost {
    private Cost() {
    }

    /** A row of a cost: w when bits i and j are both 1 (i == j: when bit i is 1). */
    public static double[] row(int i, int j, double w) {
        return new double[] {Math.min(i, j), Math.max(i, j), w};
    }

    /** Choosing i costs c (or earns -c). */
    public static List<double[]> each(int i, double c) {
        return List.of(row(i, i, c));
    }

    /** Exactly k of the choices in ids: p (count - k)^2, without its constant. */
    public static List<double[]> exactly(int k, int[] ids, double p) {
        List<double[]> rows = new ArrayList<>();
        for (int a : ids) rows.add(row(a, a, p * (1 - 2 * k)));
        for (int x = 0; x < ids.length; x++)
            for (int y = x + 1; y < ids.length; y++) rows.add(row(ids[x], ids[y], 2 * p));
        return rows;
    }

    /** Never a and b together. */
    public static List<double[]> notBoth(int a, int b, double p) {
        return List.of(row(a, b, p));
    }

    /** If a, then b too. */
    public static List<double[]> implies(int a, int b, double p) {
        return List.of(row(a, a, p), row(a, b, -p));
    }

    /** The cost of one choice, given as bits (bit 0 last, as Quantum.qaoa gives them). */
    public static double of(String bits, List<double[]> cost) {
        double sum = 0;
        for (double[] r : cost)
            if (bits.charAt(bits.length() - 1 - (int) r[0]) == '1' && bits.charAt(bits.length() - 1 - (int) r[1]) == '1')
                sum += r[2];
        return sum;
    }

    /** A choice and its cost. */
    public record Choice(String bits, double cost) {
    }

    /**
     * Every choice of n bits with its cost, the cheapest first: to check QAOA's answer on small problems. (It tries
     * 2^n choices; QAOA is meant for problems where that is too many.)
     */
    public static List<Choice> everyChoice(int n, List<double[]> cost) {
        List<Choice> all = new ArrayList<>();
        for (int x = 0; x < 1 << n; x++) {
            String bits = String.format("%" + n + "s", Integer.toBinaryString(x)).replace(' ', '0');
            all.add(new Choice(bits, Math.round(of(bits, cost) * 1e9) / 1e9));
        }
        all.sort(Comparator.comparingDouble(Choice::cost).thenComparing(Choice::bits));
        return all;
    }

    /** A number as people write it: 8, 0.5, -51. */
    public static String num(double d) {
        return d == Math.rint(d) ? Long.toString((long) d) : Double.toString(d);
    }
}
