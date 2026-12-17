# QNative examples in Java

Quantum computing from Java, with the package `site.qnative:qnative` from QNative's Maven repository
(https://docs.qnative.site/maven): one Maven project, a file for each subject. The page
[Quantum in Java](https://docs.qnative.site/java/) walks through them.

```
mvn -q compile exec:java                                all of them
mvn -q compile exec:java -Dexec.args=optimization       Optimization.java: projects, seating, a portfolio, a knapsack, two vans (QAOA)
mvn -q compile exec:java -Dexec.args=random             RandomNumbers.java: dice, pi, an option's price from quantum random numbers
mvn -q compile exec:java -Dexec.args=molecules          Molecules.java: the hydrogen molecule (VQE), spins in a field
mvn -q compile exec:java -Dexec.args=algorithms         Algorithms.java: Grover's search over a list, breaking a tiny RSA key (Shor)
```

`Cost.java` turns wishes about yes/no choices ("exactly two", "never both", "if this, then that") into the cost
rows that `Quantum.qaoa` takes, and tries every choice to check an answer on small problems.

Needs Java 17 or newer and Maven, on Windows x64, Linux x64 or ARM64, or macOS (the package itself works from Java
8). Everything runs on this computer, on an exact simulator of a small quantum computer. The comment after each
example shows what it prints. `tests/test_java_examples.py` runs them and checks that they do.
