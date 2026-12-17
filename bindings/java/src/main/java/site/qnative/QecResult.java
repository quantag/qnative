// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
package site.qnative;

/** How often a logical qubit in a code still came out wrong (QEC), and the standard error of that rate. */
public final class QecResult {
    private final double rate;
    private final double standardError;

    QecResult(double rate, double standardError) {
        this.rate = rate;
        this.standardError = standardError;
    }

    /** The logical error rate: the share of the shots whose logical qubit came out wrong after correction. */
    public double rate() {
        return rate;
    }

    /** The standard error of the rate. */
    public double standardError() {
        return standardError;
    }

    @Override
    public String toString() {
        return "QecResult[rate=" + rate + ", standardError=" + standardError + "]";
    }
}
