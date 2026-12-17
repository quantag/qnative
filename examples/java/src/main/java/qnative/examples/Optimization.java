// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Optimization with QAOA: which projects to do, how to seat guests, which assets to hold, what to pack, how to load
// two vans. Each is a choice of yes/no bits, and the data is ordinary Java arrays and lists. Cost.java turns wishes
// into cost rows.
package qnative.examples;

import static qnative.examples.Cost.num;
import static qnative.examples.Cost.row;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import site.qnative.QaoaResult;
import site.qnative.Quantum;

public final class Optimization {
    private Optimization() {
    }

    public static void run() {
        projects();
        seating();
        portfolio();
        knapsack();
        vans();
    }

    static Set<Integer> ones(QaoaResult r) {
        return Arrays.stream(r.ones()).boxed().collect(Collectors.toSet());
    }

    // ---- Which projects? Four projects, and the team can do exactly two. Which two are worth the most?
    static void projects() {
        System.out.println("-- which projects");
        List<String> names = List.of("Website", "App", "Training", "Shop");
        double[] value = {5, 4, 3, 6};
        int[] ids = {0, 1, 2, 3};

        List<double[]> cost = new ArrayList<>();
        for (int i : ids) cost.addAll(Cost.each(i, -value[i]));         // a project earns its value
        cost.addAll(Cost.exactly(2, ids, 10));                            // and the team does exactly two
        QaoaResult best = Quantum.qaoa(cost);
        System.out.println(best.bits() + "  cost " + num(best.cost()) + "  -> " + String.join(", ", best.chosen(names)));
        // 1001  cost -51  -> Website, Shop

        // Website and Shop need the same people: add a rule, and the answer follows.
        List<double[]> rule = new ArrayList<>(cost);
        rule.addAll(Cost.notBoth(0, 3, 10));
        QaoaResult clash = Quantum.qaoa(rule);
        System.out.println(clash.bits() + "  cost " + num(clash.cost()) + "  -> " + String.join(", ", clash.chosen(names)));
        // 1010  cost -50  -> App, Shop

        // Is that the best? A small problem can be checked by trying every choice. The cheapest three of the 16:
        for (Cost.Choice c : Cost.everyChoice(4, cost).subList(0, 3)) System.out.println(c.bits() + "  " + num(c.cost()));
        // 1001  -51
        // 1010  -50
        // 0011  -49
    }

    // ---- Seating guests: six guests, two tables, and some pairs should not sit together (the larger the number,
    // the more so). Seating a pair at different tables "cuts" their edge; the best seating cuts the most weight.
    // For an edge (a, b) of weight w the rows {a, b, 2w}, {a, a, -w}, {b, b, -w} add -w exactly when it is cut.
    record Rivalry(int a, int b, double strength) {
    }

    static void seating() {
        System.out.println("-- seating guests");
        String[] guests = {"Ada", "Bela", "Chen", "Dana", "Emil", "Fay"};
        List<Rivalry> rivalries = List.of(new Rivalry(0, 1, 3), new Rivalry(0, 2, 3), new Rivalry(1, 2, 2),
                new Rivalry(1, 3, 2), new Rivalry(2, 4, 3), new Rivalry(3, 4, 1), new Rivalry(3, 5, 2), new Rivalry(4, 5, 2));

        List<double[]> cost = new ArrayList<>();
        for (Rivalry r : rivalries) {
            cost.add(row(r.a(), r.b(), 2 * r.strength()));
            cost.add(row(r.a(), r.a(), -r.strength()));
            cost.add(row(r.b(), r.b(), -r.strength()));
        }
        cost.add(row(0, 0, 0.5));                    // Ada stays at table A: without it each seating has a mirror image
        Set<Integer> atB = ones(Quantum.qaoa(cost));
        System.out.println("A: " + IntStream.range(0, 6).filter(g -> !atB.contains(g)).mapToObj(g -> guests[g]).collect(Collectors.joining(", ")));
        System.out.println("B: " + IntStream.range(0, 6).filter(atB::contains).mapToObj(g -> guests[g]).collect(Collectors.joining(", ")));
        double cut = rivalries.stream().filter(r -> atB.contains(r.a()) != atB.contains(r.b())).mapToDouble(Rivalry::strength).sum();
        System.out.println("cut " + num(cut) + " of " + num(rivalries.stream().mapToDouble(Rivalry::strength).sum()));
        // A: Ada, Dana, Emil
        // B: Bela, Chen, Fay
        // cut 15 of 18
    }

    // ---- A portfolio, for each appetite for risk: six assets, hold exactly three. The cost is
    // q x risk - return + P (count - 3)^2, where q says how much risk hurts. One QAOA for each q.
    static void portfolio() {
        System.out.println("-- a portfolio");
        List<String> assets = List.of("Bonds", "Gold", "Bank", "Tech", "Pharma", "Retail");
        double[] ret = {0.03, 0.05, 0.07, 0.12, 0.10, 0.06};
        double[][] cov = {
            {0.002, 0.001, 0.000, -0.002, 0.000, 0.001},
            {0.001, 0.012, -0.004, -0.006, 0.001, 0.000},
            {0.000, -0.004, 0.030, 0.022, 0.008, 0.012},
            {-0.002, -0.006, 0.022, 0.070, 0.010, 0.014},
            {0.000, 0.001, 0.008, 0.010, 0.025, 0.006},
            {0.001, 0.000, 0.012, 0.014, 0.006, 0.020},
        };
        int n = assets.size();
        int[] ids = IntStream.range(0, n).toArray();
        for (double q : new double[] {0.5, 2.5, 8}) {
            List<double[]> cost = new ArrayList<>();
            for (int i = 0; i < n; i++) cost.add(row(i, i, q * cov[i][i] - ret[i]));       // an asset alone: its risk and return
            for (int i = 0; i < n; i++)
                for (int j = i + 1; j < n; j++) cost.add(row(i, j, 2 * q * cov[i][j]));    // two together: their covariance
            cost.addAll(Cost.exactly(3, ids, 1));
            QaoaResult best = Quantum.qaoa(cost);
            int[] hold = best.ones();
            double r = 0, risk = 0;
            for (int i : hold) {
                r += ret[i];
                for (int j : hold) risk += cov[i][j];
            }
            System.out.println(String.format(Locale.ROOT, "q = %-3s  %-20s  return %.2f  risk %.3f", num(q),
                    String.join(", ", best.chosen(assets)), r, risk));
        }
        // q = 0.5  Gold, Tech, Pharma    return 0.27  risk 0.117
        // q = 2.5  Bonds, Gold, Pharma   return 0.18  risk 0.043
        // q = 8    Bonds, Gold, Bank     return 0.15  risk 0.038
    }

    // ---- A knapsack: five items with a value and a weight, and the bag holds 7 kg. "At most 7" becomes "exactly 7"
    // with three more bits that stand for 1, 2 and 4 kg of room left: P (weight + slack - 7)^2.
    record Item(String name, double value, double kg) {
    }

    static void knapsack() {
        System.out.println("-- a knapsack");
        List<Item> items = List.of(new Item("Laptop", 7, 4), new Item("Camera", 5, 3), new Item("Book", 3, 1),
                new Item("Jacket", 4, 3), new Item("Snacks", 3, 2));
        double room = 7;
        List<Item> bits = new ArrayList<>(items);
        for (double kg : new double[] {1, 2, 4}) bits.add(new Item("slack", 0, kg));     // the slack bits
        double p = 1 + items.stream().mapToDouble(Item::value).max().getAsDouble();       // a kilogram too many costs more than any item earns
        List<double[]> cost = new ArrayList<>();
        for (int i = 0; i < bits.size(); i++) {
            Item b = bits.get(i);
            cost.add(row(i, i, p * (b.kg() * b.kg() - 2 * room * b.kg()) - b.value()));
            for (int j = i + 1; j < bits.size(); j++) cost.add(row(i, j, 2 * p * b.kg() * bits.get(j).kg()));
        }
        List<Item> pack = Quantum.qaoa(cost).chosen(items);
        System.out.println(pack.stream().map(Item::name).collect(Collectors.joining(", ")) + ": value "
                + num(pack.stream().mapToDouble(Item::value).sum()) + ", " + num(pack.stream().mapToDouble(Item::kg).sum()) + " kg");
        // Laptop, Book, Snacks: value 13, 7 kg
    }

    // ---- Two vans, equal loads: eight consignments, the loads as equal as they can be. Bit i says that consignment i
    // goes on van B. With s = +1 for van A and -1 for van B the difference of the loads is sum(kg s); its square is
    // the cost (in units of 100 kg, to keep the numbers small).
    record Consignment(String customer, double kg) {
    }

    static void vans() {
        System.out.println("-- two vans");
        List<Consignment> load = List.of(new Consignment("Alder", 400), new Consignment("Birch", 390),
                new Consignment("Cedar", 350), new Consignment("Elm", 270), new Consignment("Fir", 270),
                new Consignment("Larch", 240), new Consignment("Oak", 130), new Consignment("Pine", 110));
        double total = load.stream().mapToDouble(Consignment::kg).sum();
        List<double[]> cost = new ArrayList<>();
        for (int i = 0; i < load.size(); i++) {
            double a = load.get(i).kg();
            cost.add(row(i, i, -4 * a * (total - a) / 1e4));
            for (int j = i + 1; j < load.size(); j++) cost.add(row(i, j, 8 * a * load.get(j).kg() / 1e4));
        }
        cost.add(row(0, 0, 1));                                // Alder goes on van A: no mirror images
        Set<Integer> onB = new HashSet<>(ones(Quantum.qaoa(cost)));
        for (String van : new String[] {"A", "B"}) {
            List<Consignment> mine = new ArrayList<>();
            for (int i = 0; i < load.size(); i++) if (onB.contains(i) == van.equals("B")) mine.add(load.get(i));
            System.out.println(String.format(Locale.ROOT, "van %s: %-26s %s kg", van,
                    mine.stream().map(Consignment::customer).collect(Collectors.joining(", ")),
                    num(mine.stream().mapToDouble(Consignment::kg).sum())));
        }
        // van A: Alder, Elm, Fir, Oak       1070 kg
        // van B: Birch, Cedar, Larch, Pine  1090 kg
    }
}
