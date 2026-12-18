#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""QNative for SU2: an inflow with fluctuations made of numbers measured on qubits.

SU2 runs the channel of channel.cfg through its Python wrapper (pysu2). At each time step the velocity at each node
of the inlet x_minus is the parabolic profile of a mean speed of 1 m/s, times 1 + a (2r - 1), where r is a number from
0 to 1 measured on qubits (qnative.random) and a the amplitude (0.1). All the numbers are drawn before the run: on a
quantum computer that is one job for each 4096 numbers.

    pip install qnative
    python3 channel.py                          the numbers from the exact backend (a simulator on this computer), or
                                                from the one QNATIVE_BACKEND names
    python3 channel.py --backend ibm            measured on IBM Quantum hardware (QARM_CONFIG names config.json)
    mpirun -n 2 python3 channel.py              SU2 on 2 processes (rank 0 draws the numbers and sends them)

Needs SU2 built with its Python wrapper (meson ... -Denable-pywrapper=true), and pysu2 on PYTHONPATH."""
import argparse
import os
import sys

import pysu2
import qnative


def numbers(count, backend):
    """count numbers from measured qubits, 4096 in each call"""
    out = []
    while len(out) < count:
        out += qnative.random(min(4096, count - len(out)), backend=backend)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="channel.cfg")
    ap.add_argument("--backend", default=os.environ.get("QNATIVE_BACKEND") or None,
                    help="exact, simulator, ibm or qdmi (left out: QNATIVE_BACKEND, else exact)")
    ap.add_argument("--amplitude", type=float, default=0.1, help="the fluctuation, a share of the local speed")
    a = ap.parse_args()

    try:
        from mpi4py import MPI
        comm = MPI.COMM_WORLD
        rank = comm.Get_rank()
    except ImportError:                     # SU2 built without MPI
        comm, rank = 0, 0

    driver = pysu2.CSinglezoneDriver(a.config, 1, comm)
    markers = driver.GetMarkerIndices()
    inlet = markers.get("x_minus", -1)       # -1: the inlet is not on this process
    steps = driver.GetNumberTimeIter()
    nodes = driver.GetNumberMarkerNodes(inlet) if inlet >= 0 else 0
    height = 1.0

    # every process needs its own nodes' numbers; rank 0 draws for all of them
    counts = comm.allgather(nodes) if comm else [nodes]
    if rank == 0:
        drawn = numbers(sum(counts) * steps, a.backend)
        print(qnative.info(a.backend))
        print(f"{len(drawn)} numbers measured on qubits for {sum(counts)} inlet nodes and {steps} time steps")
    else:
        drawn = None
    if comm:
        drawn = comm.bcast(drawn, root=0)
    first = sum(counts[:rank]) * steps
    mine = drawn[first:first + nodes * steps]

    for t in range(steps):
        if inlet >= 0:
            coords = driver.MarkerCoordinates(inlet)
            for i in range(nodes):
                y = coords(i, 1)
                base = 6.0 * y * (height - y) / height ** 2              # parabolic, mean 1 m/s
                r = mine[t * nodes + i]
                driver.SetMarkerCustomInletFlowVar1(inlet, i, base * (1 + a.amplitude * (2 * r - 1)))
        driver.BoundaryConditionsUpdate()
        driver.Preprocess(t)
        driver.Run()
        driver.Postprocess()
        driver.Update()
        stop = driver.Monitor(t)
        driver.Output(t)
        if stop:
            break
    driver.Finalize()
    return 0


if __name__ == "__main__":
    sys.exit(main())
