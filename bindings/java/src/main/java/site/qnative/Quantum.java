// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
package site.qnative;

import java.lang.reflect.Array;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.List;
import java.util.Locale;
import java.util.SortedMap;
import java.util.TreeMap;

/**
 * The QNative functions in Java (8 and newer): the same functions, with the same arguments and results, as the
 * Excel add-in, the PostgreSQL extension, C# and JavaScript, on libqarm (the jar has it for Windows, Linux and
 * macOS).
 *
 * <pre>
 *   import site.qnative.Quantum;
 *   Quantum.counts("h 0; cx 0 1", 1000);                       // {00=507, 11=493}
 *   Quantum.vqe("II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312",
 *               "ry 0 p0; x 1; cx 0 1").energy();             // -1.137306
 *   Quantum.qaoa(new double[][] {{0, 1, 2}, {0, 0, -1}, {1, 1, -1}}).bits();   // the bits with the lowest cost
 * </pre>
 *
 * Circuits, Hamiltonians and costs are written as on https://docs.qnative.site/functions/language.html. The backend
 * is the last argument of each function: exact (the default, also when it is null), simulator, or ibm and qdmi (a
 * quantum computer, set up in the config.json that QARM_CONFIG names). An optional argument that is null is left
 * out. libqarm runs one call at a time; the calls here take turns.
 */
public final class Quantum {
    private Quantum() {
    }

    /** The QNative functions, in the core's order. */
    public static final List<String> FUNCTIONS = java.util.Collections.unmodifiableList(
            Arrays.asList("QNATIVE", "QRAND", "QCOUNTS", "QENERGY", "QVQE", "QEVOLVE", "QAOA", "QMOLECULE", "QUCCSD", "QEC", "QANNEAL", "QRESULT", "QLATTICE", "QSEARCH", "QMIN", "QCOUNT", "QPERIOD", "QAMPEST", "QCOLLISION", "QSIMON", "QBV"));

    // ---------------------------------------------------------------- the functions, typed

    /** QNATIVE: the version, the backend and the config file in use. */
    public static String info() {
        return info(null);
    }

    /** QNATIVE for a backend: what it is, and whether it can run. */
    public static String info(String backend) {
        return (String) one(call("QNATIVE", backend));
    }

    /** QRAND: count random numbers from 0 to 1 from measured qubits. */
    public static double[] random(int count) {
        return random(count, null);
    }

    public static double[] random(int count, String backend) {
        return doubles(column(call("QRAND", count, 1, backend)));
    }

    /** QCOUNTS: runs a circuit 1000 times; each outcome (qubit 0 last) and how often it came. */
    public static SortedMap<String, Long> counts(String circuit) {
        return counts(circuit, 1000, null);
    }

    /** QCOUNTS: runs a circuit shots times; each outcome (qubit 0 last) and how often it came. */
    public static SortedMap<String, Long> counts(String circuit, int shots) {
        return counts(circuit, shots, null);
    }

    public static SortedMap<String, Long> counts(String circuit, int shots, String backend) {
        Object[][] r = call("QCOUNTS", circuit, shots, backend);
        SortedMap<String, Long> m = new TreeMap<String, Long>();
        for (Object[] row : r) {
            if (row.length < 2 || row[0] == null || "".equals(row[0])) continue;
            m.put(text(row[0]), (long) toDouble(row[1]));
        }
        return m;
    }

    /** QCOUNTS with the outcomes asked for: a count for each, in their order (0 if it never came). */
    public static long[] counts(String circuit, List<String> outcomes, int shots) {
        return counts(circuit, outcomes, shots, null);
    }

    public static long[] counts(String circuit, List<String> outcomes, int shots, String backend) {
        Object[][] asked = new Object[outcomes.size()][];
        for (int i = 0; i < asked.length; i++) asked[i] = new Object[] {outcomes.get(i)};
        double[] d = doubles(column(call("QCOUNTS", circuit, shots, backend, asked)));
        long[] r = new long[d.length];
        for (int i = 0; i < d.length; i++) r[i] = (long) d[i];
        return r;
    }

    /** QENERGY: the exact energy of a Hamiltonian in the state an ansatz prepares with the parameters. */
    public static double energy(String hamiltonian, String ansatz, double... parameters) {
        return energy(hamiltonian, ansatz, parameters, null, null);
    }

    /** QENERGY, estimated from shots (null: exact) on a backend (null: exact). */
    public static double energy(String hamiltonian, String ansatz, double[] parameters, Integer shots, String backend) {
        Object p = parameters != null && parameters.length > 0 ? parameters : null;
        return toDouble(one(call("QENERGY", hamiltonian, ansatz, p, shots, backend)));
    }

    /** QENERGY for each row of parameters: one energy for each. */
    public static double[] energies(String hamiltonian, String ansatz, double[][] parameters) {
        return energies(hamiltonian, ansatz, parameters, null, null);
    }

    public static double[] energies(String hamiltonian, String ansatz, double[][] parameters, Integer shots,
                                    String backend) {
        return doubles(column(call("QENERGY", hamiltonian, ansatz, parameters, shots, backend)));
    }

    /** QVQE: the lowest energy of a Hamiltonian over the ansatz's parameters, and those parameters. */
    public static VqeResult vqe(String hamiltonian, String ansatz) {
        return vqe(hamiltonian, ansatz, null, null, null);
    }

    /** QVQE from start parameters (null: zeros), on a backend, with at most iterations steps (null: the default). */
    public static VqeResult vqe(String hamiltonian, String ansatz, double[] start, String backend, Integer iterations) {
        Object s = start != null && start.length > 0 ? start : null;
        Object[] row = call("QVQE", hamiltonian, ansatz, s, backend, iterations)[0];
        List<Double> p = new ArrayList<Double>();
        for (int i = 1; i < row.length; i++) if (row[i] instanceof Double) p.add((Double) row[i]);
        double[] ps = new double[p.size()];
        for (int i = 0; i < ps.length; i++) ps[i] = p.get(i);
        return new VqeResult(toDouble(row[0]), ps);
    }

    /** QEVOLVE: the observable's value at each time, from |0...0&gt;. */
    public static double[] evolve(String hamiltonian, String observable, double[] times) {
        return evolve(hamiltonian, observable, times, null, null, null);
    }

    /** QEVOLVE from a basis state (bits, qubit 0 last; null: zeros), to an accuracy (null: the default). */
    public static double[] evolve(String hamiltonian, String observable, double[] times, String initial,
                                  Double accuracy, String backend) {
        Object[] row = call("QEVOLVE", hamiltonian, observable, times, initial, accuracy, backend)[0];
        return doubles(Arrays.copyOf(row, Math.min(row.length, times.length)));
    }

    /**
     * QAOA: the bits x0, x1, ... that make a cost smallest. A row {i, j, w} adds w when bits i and j are both 1; a
     * row {i, i, w} adds w when bit i is 1.
     */
    public static QaoaResult qaoa(double[][] cost) {
        return qaoa((Object) cost, null, null, null, null);
    }

    /** QAOA with layers, shots, a backend and at most iterations steps (each null: the default). */
    public static QaoaResult qaoa(double[][] cost, Integer layers, Integer shots, String backend, Integer iterations) {
        return qaoa((Object) cost, layers, shots, backend, iterations);
    }

    /** QAOA with the cost as rows {i, j, w} in a list (or any collection): the rows a program builds one by one. */
    public static QaoaResult qaoa(Collection<double[]> cost) {
        return qaoa(cost.toArray(new double[0][]), null, null, null, null);
    }

    public static QaoaResult qaoa(Collection<double[]> cost, Integer layers, Integer shots, String backend,
                                  Integer iterations) {
        return qaoa(cost.toArray(new double[0][]), layers, shots, backend, iterations);
    }

    /** QAOA with the cost as text: "0 1 2; 0 -1; 1 -1", or Pauli strings of I and Z with coefficients. */
    public static QaoaResult qaoa(String cost) {
        return qaoa((Object) cost, null, null, null, null);
    }

    public static QaoaResult qaoa(String cost, Integer layers, Integer shots, String backend, Integer iterations) {
        return qaoa((Object) cost, layers, shots, backend, iterations);
    }

    private static QaoaResult qaoa(Object cost, Integer layers, Integer shots, String backend, Integer iterations) {
        Object[] row = call("QAOA", cost, layers, shots, backend, iterations)[0];
        return new QaoaResult(text(row[0]), toDouble(row[1]), toDouble(row[2]), toDouble(row[3]));
    }

    /**
     * QEC: keeps a logical qubit in a code ("repetition", distance 2 to 12, or "surface", distance 3) for as many
     * rounds of stabilizer measurements as its distance, on the simulator with noise of physical error rate p,
     * corrects it by matching, and gives how often it still came out wrong.
     */
    public static QecResult qec(String code, int distance, double p) {
        return qec(code, distance, (Object) p, null, null);
    }

    /** QEC with the noise as text ("p2=0.01 readout=0.02"), rounds and shots (each null: the default). */
    public static QecResult qec(String code, int distance, String noise, Integer rounds, Integer shots) {
        return qec(code, distance, (Object) noise, rounds, shots);
    }

    /** QEC with rounds and shots (each null: the default). */
    public static QecResult qec(String code, int distance, double p, Integer rounds, Integer shots) {
        return qec(code, distance, (Object) p, rounds, shots);
    }

    private static QecResult qec(String code, int distance, Object noise, Integer rounds, Integer shots) {
        Object[] row = call("QEC", code, distance, rounds, noise, shots)[0];
        return new QecResult(toDouble(row[0]), toDouble(row[1]));
    }

    /** A Hamiltonian from its terms: Pauli strings (qubit 0 last) and their coefficients, as the functions take it. */
    public static String hamiltonian(String[] paulis, double[] coefficients) {
        if (paulis.length != coefficients.length)
            throw new IllegalArgumentException("as many coefficients as Pauli strings");
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < paulis.length; i++) {
            if (i > 0) b.append("; ");
            b.append(paulis[i]).append(' ').append(number(coefficients[i]));
        }
        return b.toString();
    }

    /**
     * QMOLECULE: a molecule's Hamiltonian on qubits from its geometry (a Hartree-Fock calculation in the STO-3G basis
     * set, then the Jordan-Wigner mapping), for {@link #vqe}, {@link #energy} and {@link #evolve}. atoms: a row for
     * each atom, its element (H to Ar) and its x, y, z in Angstrom: {@code {{"H", 0, 0, 0}, {"H", 0, 0, 0.735}}}.
     */
    public static Molecule molecule(Object[][] atoms) {
        return moleculeOf(atoms, null, null, null, null, null);
    }

    /**
     * QMOLECULE with its options (each null: the default). options, as words: the basis set (sto-3g, 6-31g), the
     * mapping (jordan-wigner, parity: two qubits fewer, bravyi-kitaev), bohr (the lengths), frozen-core. charge: the
     * molecule's (0). multiplicity: 1 with no unpaired electrons, 2 with one, ... electrons and orbitals: the active
     * space (all; two qubits for each orbital).
     */
    public static Molecule molecule(Object[][] atoms, String options, Integer charge, Integer multiplicity,
                                    Integer electrons, Integer orbitals) {
        return moleculeOf(atoms, options, charge, multiplicity, electrons, orbitals);
    }

    /** QMOLECULE with the geometry as text: "O 0 0 0.117; H 0 0.757 -0.469; H 0 -0.757 -0.469". */
    public static Molecule molecule(String geometry) {
        return moleculeOf(geometry, null, null, null, null, null);
    }

    public static Molecule molecule(String geometry, String options, Integer charge, Integer multiplicity,
                                    Integer electrons, Integer orbitals) {
        return moleculeOf(geometry, options, charge, multiplicity, electrons, orbitals);
    }

    private static Molecule moleculeOf(Object geometry, String options, Integer charge, Integer multiplicity,
                                       Integer electrons, Integer orbitals) {
        String o = options == null ? "" : options.trim();
        Object[][] h = call("QMOLECULE", geometry, o.isEmpty() ? null : o, charge, multiplicity, electrons, orbitals);
        Object[][] info = call("QMOLECULE", geometry, (o + " info").trim(), charge, multiplicity, electrons, orbitals);
        java.util.Map<String, Double> facts = new java.util.HashMap<String, Double>();
        for (Object[] row : info) facts.put(text(row[0]), toDouble(row[1]));
        StringBuilder b = new StringBuilder();
        for (Object[] row : h) {
            if (b.length() > 0) b.append("; ");
            b.append(text(row[0])).append(' ').append(Double.toString(toDouble(row[1])));
        }
        String mapping = "jordan-wigner";
        for (String w : o.toLowerCase(Locale.ROOT).split("[\\s,]+")) {
            if (w.equals("parity")) mapping = "parity";
            else if (w.equals("bravyi-kitaev") || w.equals("bk")) mapping = "bravyi-kitaev";
        }
        int all = facts.get("electrons").intValue();
        return new Molecule(b.toString(), facts.get("active electrons").intValue(), facts.get("active orbitals").intValue(),
                facts.get("qubits").intValue(), h.length, facts.get("Hartree-Fock energy"), facts.get("nuclear repulsion"),
                mapping, multiplicity != null ? multiplicity : 1 + (all & 1));
    }

    /**
     * QUCCSD: the UCCSD ansatz for a molecule's active electrons and orbitals, for {@link #vqe} and {@link #energy}:
     * the Hartree-Fock state, then each single and double excitation with a parameter (Jordan-Wigner).
     */
    public static String uccsd(int electrons, int orbitals) {
        return uccsd(electrons, orbitals, null, null, null);
    }

    /** QUCCSD for a mapping (the Hamiltonian's), a multiplicity, and excitations "sd", "s" or "d" (each null: the default). */
    public static String uccsd(int electrons, int orbitals, String mapping, Integer multiplicity, String excitations) {
        StringBuilder b = new StringBuilder();
        for (Object v : column(call("QUCCSD", electrons, orbitals, mapping, multiplicity, excitations))) {
            if (b.length() > 0) b.append("; ");
            b.append(text(v));
        }
        return b.toString();
    }

    /** The version of libqarm and of QISA that the jar's library has: "1.0.0 (QISA 1.8)". */
    public static String runtime() {
        synchronized (GATE) {
            init();
            int[] v = Native.version();
            return (v[0] >> 16) + "." + ((v[0] >> 8) & 0xff) + "." + (v[0] & 0xff) + " (QISA " + (v[1] >> 8) + "."
                    + (v[1] & 0xff) + ")";
        }
    }

    /** This package's version ("1.10.1"). */
    public static String version() {
        return Native.VERSION;
    }

    // ---------------------------------------------------------------- any function, as the core has it

    /**
     * A QNative function by name (QCOUNTS, QENERGY, ...), with its arguments in its order: null (left out), a number,
     * a string, a boolean, an array or a collection (one row), or an array of arrays or a collection of collections
     * (rows). The result's cells: Double, String, null (empty) or an {@link ErrorCell}.
     */
    public static Object[][] call(String name, Object... args) {
        int f = FUNCTIONS.indexOf(name.toUpperCase(Locale.ROOT));
        if (f < 0) throw new IllegalArgumentException("unknown function " + name + " (one of " + FUNCTIONS + ")");
        if (args == null) args = new Object[1];
        if (args.length > 6) throw new IllegalArgumentException("at most 6 arguments");
        Object[] flat = new Object[6];
        for (int i = 0; i < args.length; i++) if (args[i] != null) flat[i] = flatten(args[i]);
        Object[] r;
        synchronized (GATE) {
            init();
            r = Native.call(f, flat);
        }
        int[] shape = (int[]) r[0];
        int[] kinds = (int[]) r[1];
        double[] nums = (double[]) r[2];
        String[] texts = (String[]) r[3];
        Object[][] out = new Object[shape[0]][shape[1]];
        for (int i = 0; i < shape[0]; i++)
            for (int j = 0; j < shape[1]; j++) {
                int k = i * shape[1] + j;
                out[i][j] = kinds[k] == 1 ? (Object) nums[k] : kinds[k] == 2 ? texts[k]
                        : kinds[k] == 3 ? new ErrorCell(nums[k] == 1 ? "no memory" : "a value that cannot be used")
                        : null;
            }
        return out;
    }

    // ---------------------------------------------------------------- to and from the core's cells
    private static final Object GATE = new Object();
    private static boolean ready;

    private static void init() {
        if (ready) return;
        Native.load();
        Native.init("Java");
        ready = true;
    }

    /** {int[] {rows, cols, grid}, int[] kinds, double[] nums, String[] texts} */
    private static Object[] flatten(Object v) {
        List<List<Object>> rows = new ArrayList<List<Object>>();
        boolean grid = true;
        if (v instanceof String || v instanceof Number || v instanceof Boolean || v instanceof Character) {
            rows.add(Arrays.asList(v));
            grid = false;
        } else {
            List<Object> items = items(v);
            boolean nested = !items.isEmpty();
            for (Object x : items) nested &= x != null && !(x instanceof String) && (x.getClass().isArray()
                    || x instanceof Collection);
            if (nested) for (Object x : items) rows.add(items(x));
            else rows.add(items);
        }
        int cols = 1;
        for (List<Object> r : rows) cols = Math.max(cols, r.size());
        int n = rows.size() * cols;
        int[] kinds = new int[n];
        double[] nums = new double[n];
        String[] texts = new String[n];
        for (int i = 0; i < rows.size(); i++)
            for (int j = 0; j < rows.get(i).size(); j++) {
                int k = i * cols + j;
                Object x = rows.get(i).get(j);
                if (x == null || "".equals(x)) continue;
                if (x instanceof String || x instanceof Character) {
                    kinds[k] = 2;
                    texts[k] = x.toString();
                } else if (x instanceof Boolean) {
                    kinds[k] = 1;
                    nums[k] = (Boolean) x ? 1 : 0;
                } else if (x instanceof Number) {
                    kinds[k] = 1;
                    nums[k] = ((Number) x).doubleValue();
                } else {
                    throw new IllegalArgumentException("a cell of type " + x.getClass().getSimpleName()
                            + ": a number, a string or a boolean");
                }
            }
        return new Object[] {new int[] {rows.size(), cols, grid ? 1 : 0}, kinds, nums, texts};
    }

    private static List<Object> items(Object v) {
        List<Object> r = new ArrayList<Object>();
        if (v instanceof Collection) {
            r.addAll((Collection<?>) v);
        } else if (v != null && v.getClass().isArray()) {
            for (int i = 0, n = Array.getLength(v); i < n; i++) r.add(Array.get(v, i));
        } else {
            throw new IllegalArgumentException("an argument of type " + (v == null ? "null" : v.getClass().getSimpleName())
                    + ": a number, a string, a boolean, or an array or collection of them");
        }
        return r;
    }

    private static Object one(Object[][] r) {
        return r.length > 0 && r[0].length > 0 ? r[0][0] : null;
    }

    private static Object[] column(Object[][] r) {
        Object[] c = new Object[r.length];
        for (int i = 0; i < r.length; i++) c[i] = r[i].length > 0 ? r[i][0] : null;
        return c;
    }

    private static double[] doubles(Object[] v) {
        double[] d = new double[v.length];
        for (int i = 0; i < v.length; i++) d[i] = toDouble(v[i]);
        return d;
    }

    private static String number(double d) {
        return d == Math.rint(d) && Math.abs(d) < 1e15 ? Long.toString((long) d) : Double.toString(d);
    }

    private static String text(Object o) {
        return o instanceof Double ? number((Double) o) : String.valueOf(o);
    }

    private static double toDouble(Object v) {
        if (v instanceof Double) return (Double) v;
        if (v instanceof ErrorCell) throw new QNativeException(((ErrorCell) v).why());
        if (v == null) return Double.NaN;
        if (v instanceof Number) return ((Number) v).doubleValue();
        return Double.parseDouble(v.toString());
    }
}
