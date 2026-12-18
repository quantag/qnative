/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for OpenLB: a channel with a porous section of grains whose places and sizes are numbers measured on
 * qubits (qnative::grains), a lattice Boltzmann flow through it, and its permeability from Darcy's law.
 *
 *   ./porous2d                  the numbers from the exact backend (a simulator on this computer), or the one
 *                               that the environment variable QNATIVE_BACKEND names
 *   ./porous2d ibm              measured on IBM Quantum hardware (QARM_CONFIG names the config.json)
 *
 * Writes tmp/vtkData (ParaView) and prints the grains, the mean velocity and the pressure drop. */
#include <olb.h>

#include <cstdio>

#include "qnative_openlb.h"

using namespace olb;
using namespace olb::descriptors;
using namespace olb::names;

using T = FLOATING_POINT_TYPE;
using DESCRIPTOR = D2Q9<>;
using MyCase = Case<NavierStokes, Lattice<T, DESCRIPTOR>>;

namespace {

const T length = 2.0, height = 0.5;            // the channel, m
const T poreStart = 0.5, poreEnd = 1.5;        // the porous section
const T dx = 0.01;                             // lattice spacing, m
const T uMax = 0.02;                           // inflow, m/s
const T viscosity = 1e-3;                      // m^2/s: Re = uMax height / viscosity = 10
const T physTime = 100.;                       // s: long enough for the flow to settle
const int grainCount = 14;

std::vector<qnative::Grain> grains;

Mesh<T, 2> createMesh()
{
    IndicatorCuboid2D<T> box(Vector<T, 2>{length, height + dx}, Vector<T, 2>{0, 0});
    Mesh<T, 2> mesh(box, dx, singleton::mpi().getSize());
    mesh.setOverlap(3);
    return mesh;
}

void prepareGeometry(MyCase& c)
{
    auto& geometry = c.getGeometry();
    geometry.rename(0, 2);
    geometry.rename(2, 1, {1, 1});
    IndicatorCuboid2D<T> inflow(Vector<T, 2>{2 * dx, height + dx}, Vector<T, 2>{-dx, 0});
    geometry.rename(2, 3, 1, inflow);
    IndicatorCuboid2D<T> outflow(Vector<T, 2>{2 * dx, height + dx}, Vector<T, 2>{length - dx, 0});
    geometry.rename(2, 4, 1, outflow);
    for (const auto& g : grains) {
        std::shared_ptr<IndicatorF2D<T>> circle =
            std::make_shared<IndicatorCircle2D<T>>(Vector<T, 2>{g.x, g.y + dx / 2}, g.r);
        geometry.rename(1, 5, circle);
    }
    geometry.clean();
    geometry.checkForErrors();
}

void prepareLattice(MyCase& c)
{
    auto& lattice = c.getLattice(NavierStokes{});
    auto& geometry = c.getGeometry();
    lattice.setUnitConverter<UnitConverterFromResolutionAndRelaxationTime<T, DESCRIPTOR>>(
        int(height / dx), T(0.6), height, uMax, viscosity, T(1));
    dynamics::set<BGKdynamics>(lattice, geometry.getMaterialIndicator({1}));
    boundary::set<boundary::BounceBack>(lattice, geometry, 2);
    boundary::set<boundary::BounceBack>(lattice, geometry, 5);
    boundary::set<boundary::InterpolatedVelocity>(lattice, geometry, 3);
    boundary::set<boundary::InterpolatedPressure>(lattice, geometry, 4);
    lattice.setParameter<descriptors::OMEGA>(lattice.getUnitConverter().getLatticeRelaxationFrequency());
    lattice.initialize();
}

T pressureAt(SuperLatticePhysPressure2D<T, DESCRIPTOR>& p, T x)
{
    AnalyticalFfromSuperF2D<T> at(p, true);
    T sum = 0;
    int n = 0;
    for (T y = 2 * dx; y < height - dx; y += dx, ++n) {
        T v, point[2] = {x, y};
        at(&v, point);
        sum += v;
    }
    return sum / n;
}

}  // namespace

int main(int argc, char* argv[])
{
    initialize(&argc, &argv);
    OstreamManager out(std::cout, "porous2d");
    singleton::directories().setOutputDir("./tmp/");
    const std::string backend = argc > 1 ? argv[1] : "";           // "": QNATIVE_BACKEND, else exact

    grains = qnative::grains(grainCount, {poreStart, 0.02}, {poreEnd, height - 0.02}, 0.03, 0.07, backend);
    out << qns_version() << std::endl;
    out << grains.size() << " grains from numbers measured on qubits:" << std::endl;
    T solid = 0;
    for (const auto& g : grains) {
        out << "  x " << g.x << "  y " << g.y << "  r " << g.r << std::endl;
        solid += M_PI * g.r * g.r;
    }
    const T porosity = 1 - solid / ((poreEnd - poreStart) * height);

    MyCase::ParametersD parameters;
    Mesh<T, 2> mesh = createMesh();
    MyCase c(parameters, mesh);
    prepareGeometry(c);
    prepareLattice(c);

    auto& lattice = c.getLattice(NavierStokes{});
    auto& geometry = c.getGeometry();
    const auto& converter = lattice.getUnitConverter();
    const std::size_t steps = converter.getLatticeTime(physTime);
    const std::size_t ramp = steps / 4;
    SuperLatticePhysVelocity2D<T, DESCRIPTOR> velocity(lattice, converter);
    SuperLatticePhysPressure2D<T, DESCRIPTOR> pressure(lattice, converter);
    SuperVTMwriter2D<T> vtm("porous2d");
    vtm.addFunctor(velocity);
    vtm.addFunctor(pressure);
    vtm.createMasterFile();

    for (std::size_t iT = 0; iT <= steps; ++iT) {
        if (iT <= ramp && iT % 50 == 0) {           // the inflow rises smoothly to uMax
            T frac{};
            PolynomialStartScale<T, std::size_t>(ramp, T(1))(&frac, &iT);
            Poiseuille2D<T> profile(geometry, 3, uMax * frac, dx / 2);
            momenta::setVelocity(lattice, geometry.getMaterialIndicator(3), profile);
            lattice.setProcessingContext<Array<momenta::FixedVelocityMomentumGeneric::VELOCITY>>(
                ProcessingContext::Simulation);
        }
        lattice.collideAndStream();
        if (iT % (steps / 4) == 0) {
            lattice.setProcessingContext(ProcessingContext::Evaluation);
            lattice.getStatistics().print(iT, converter.getPhysTime(iT));
            vtm.write(iT);
        }
    }

    lattice.setProcessingContext(ProcessingContext::Evaluation);
    const T drop = pressureAt(pressure, poreStart - 0.1) - pressureAt(pressure, poreEnd + 0.1);
    const T mean = 2. / 3. * uMax;                  // the mean of the parabolic inflow
    // Darcy: k = mu U L / dp, mu = rho nu
    const T permeability = viscosity * mean * (poreEnd - poreStart + 0.2) / drop;
    out << "porosity " << porosity << ", pressure drop " << drop << " Pa, permeability " << permeability << " m^2"
        << std::endl;
    return 0;
}
