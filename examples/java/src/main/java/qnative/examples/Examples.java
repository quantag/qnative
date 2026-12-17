// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// The Java examples of QNative, one file for each subject:
//
//   mvn -q compile exec:java                               all of them
//   mvn -q compile exec:java -Dexec.args=optimization      Optimization.java: projects, seating, a portfolio, a knapsack, two vans (QAOA)
//   mvn -q compile exec:java -Dexec.args=random            RandomNumbers.java: dice, pi, an option's price from quantum random numbers
//   mvn -q compile exec:java -Dexec.args=molecules         Molecules.java: the hydrogen molecule (VQE), spins in a field
//   mvn -q compile exec:java -Dexec.args=algorithms        Algorithms.java: Grover's search over a list, breaking a tiny RSA key (Shor)
//
// Everything runs on this computer, on an exact simulator of a small quantum computer. The comment after an example
// shows what it prints; some numbers vary a little from run to run.
package qnative.examples;

import java.util.LinkedHashMap;
import java.util.Map;
import site.qnative.Quantum;

public class Examples {
    public static void main(String[] args) {
        Map<String, Runnable> examples = new LinkedHashMap<>();
        examples.put("optimization", Optimization::run);
        examples.put("random", RandomNumbers::run);
        examples.put("molecules", Molecules::run);
        examples.put("algorithms", Algorithms::run);

        String asked = args.length > 0 ? args[0].toLowerCase() : null;
        if (asked != null && !examples.containsKey(asked)) {
            System.err.println("no example \"" + args[0] + "\": one of " + String.join(", ", examples.keySet()));
            System.exit(1);
        }
        System.out.println(Quantum.info());
        examples.forEach((name, run) -> {
            if (asked != null && !asked.equals(name)) return;
            System.out.println();
            System.out.println("==== " + name);
            run.run();
        });
    }
}
