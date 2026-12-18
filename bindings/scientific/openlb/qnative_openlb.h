/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for OpenLB (and any C++ program): random numbers measured on qubits, and a porous medium drawn from them.
 *
 *   std::vector<double> r = qnative::random(100);                    // 100 numbers from 0 to 1
 *   std::vector<double> r = qnative::random(100, "ibm");             // measured on IBM Quantum hardware
 *   auto grains = qnative::grains(12, {0.2, 0}, {1.8, 0.5}, 0.03, 0.06);   // 12 circles that do not touch
 *   for (auto& g : grains) geometry.rename(1, 5, circle(g)); // see porous2d.cpp
 *
 * A backend left out (""): the environment variable QNATIVE_BACKEND, else exact. A call that cannot run throws
 * std::runtime_error with the reason.
 * The struct Grain and qnative::solve (the quantum linear solver) are below. */
#pragma once

#include <array>
#include <cmath>
#include <stdexcept>
#include <string>
#include <vector>

#include "qnative_scientific.h"

namespace qnative {

/* count numbers, each at least 0 and less than 1, from measured qubits */
inline std::vector<double> random(int count, const std::string& backend = "")
{
    std::vector<double> out(count > 0 ? count : 0);
    char error[600];
    if (!qns_random(count, out.data(), backend.c_str(), error, sizeof error)) throw std::runtime_error(error);
    return out;
}

/* x from A x = b, A n x n row by row (n up to 32), by the quantum linear solver */
inline std::vector<double> solve(const std::vector<double>& a, const std::vector<double>& b,
                                 const std::string& backend = "", int iterations = 0, qns_info* info = nullptr)
{
    const int n = static_cast<int>(b.size());
    if (a.size() != b.size() * b.size()) throw std::runtime_error("qnative::solve: A must have n * n numbers, n = b.size()");
    std::vector<double> x(b.size());
    char error[600];
    if (!qns_solve(n, a.data(), b.data(), x.data(), backend.c_str(), iterations, info, error, sizeof error))
        throw std::runtime_error(error);
    return x;
}

struct Grain { double x, y, r; };

/* count circles in the box from low to high, radii from rmin to rmax, that neither touch each other nor leave the
 * box, their places and sizes from measured qubits (backend). A place that does not fit is drawn again, up to 200
 * times for each grain: fewer grains come back when the box is too full. */
inline std::vector<Grain> grains(int count, std::array<double, 2> low, std::array<double, 2> high, double rmin,
                                 double rmax, const std::string& backend = "")
{
    std::vector<Grain> out;
    std::vector<double> r;
    std::size_t k = 0;
    auto next = [&]() {                          /* the numbers in batches: on a quantum computer each is a job */
        if (k == r.size()) {
            r = random(3 * count + 30, backend);
            k = 0;
        }
        return r[k++];
    };
    for (int g = 0; g < count; ++g)
        for (int t = 0; t < 200; ++t) {
            Grain c;
            c.r = rmin + (rmax - rmin) * next();
            c.x = low[0] + c.r + (high[0] - low[0] - 2 * c.r) * next();
            c.y = low[1] + c.r + (high[1] - low[1] - 2 * c.r) * next();
            bool free = true;
            for (const Grain& o : out)
                free = free && std::hypot(c.x - o.x, c.y - o.y) > c.r + o.r;
            if (free) {
                out.push_back(c);
                break;
            }
        }
    return out;
}

}  // namespace qnative
