// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
package site.qnative;

import java.util.Arrays;

/** The lowest energy VQE found, and the parameters that give it. */
public final class VqeResult {
    private final double energy;
    private final double[] parameters;

    VqeResult(double energy, double[] parameters) {
        this.energy = energy;
        this.parameters = parameters;
    }

    /** The lowest energy found. */
    public double energy() {
        return energy;
    }

    /** The ansatz's parameters p0, p1, ... that give it. */
    public double[] parameters() {
        return parameters.clone();
    }

    @Override
    public String toString() {
        return "VqeResult[energy=" + energy + ", parameters=" + Arrays.toString(parameters) + "]";
    }
}
