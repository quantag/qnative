// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
package site.qnative;

import java.util.ArrayList;
import java.util.List;

/** What QAOA found: the bits (bit 0 last), their cost, their share of the shots, and the shots' mean cost. */
public final class QaoaResult {
    private final String bits;
    private final double cost, share, mean;

    QaoaResult(String bits, double cost, double share, double mean) {
        this.bits = bits;
        this.cost = cost;
        this.share = share;
        this.mean = mean;
    }

    /** The bits with the lowest cost found, bit 0 the last character ("1001": bits 0 and 3). */
    public String bits() {
        return bits;
    }

    /** Their cost. */
    public double cost() {
        return cost;
    }

    /** Their share of the shots, from 0 to 1. */
    public double share() {
        return share;
    }

    /** The mean cost of all the shots. */
    public double mean() {
        return mean;
    }

    /** The numbers of the bits that are 1, from bit 0 up. */
    public int[] ones() {
        int n = 0;
        for (int i = 0; i < bits.length(); i++) if (bits.charAt(i) == '1') n++;
        int[] r = new int[n];
        for (int i = 0, k = 0; i < bits.length(); i++) if (bits.charAt(bits.length() - 1 - i) == '1') r[k++] = i;
        return r;
    }

    /** The items whose bits are 1, for a cost whose bit i is items.get(i). */
    public <T> List<T> chosen(List<T> items) {
        List<T> r = new ArrayList<T>();
        for (int i : ones()) if (i < items.size()) r.add(items.get(i));
        return r;
    }

    @Override
    public String toString() {
        return "QaoaResult[bits=" + bits + ", cost=" + cost + ", share=" + share + ", mean=" + mean + "]";
    }
}
