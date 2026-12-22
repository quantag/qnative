# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""Tasks of MR(O) over the QISA 2.0 reference runtime: a phrase under a schedule,
closed by a check on the CPU, returning a value with its kind.

Kinds: sample, verified, estimate, spent, classical.
"""
import math
import numpy as np
import qisa2 as q
from qisa2 import Entry, Text, Oracle, R, M, O, W, STD, PHASE

PI = math.pi


def _std(n, x=0, z=0, t=0.0, p=0):
    return Entry(W, STD, n, 0, p, t, x, z)


def grover_text(f, n, r):
    """grover(O, r): spread, (mark(O) reflect(spread))^r, read_all."""
    reg = (1 << n) - 1
    main = [Entry(W, 0, 2, 0, 0, 1.0)]
    if r:
        main.append(Entry(W, 0, 1, 0, 0, float(r)))
    main.append(_std(q.READ, reg, p=0))
    step = [Entry(O, PHASE, 0, 0, 0, PI, reg, 0), _std(q.REFLECT, reg, p=2)]
    return Text(n, n, [main, step, [_std(q.SPREAD, reg)]], [Oracle(f, n)])


def sample(n, seed=None):
    reg = (1 << n) - 1
    t = Text(n, n, [[_std(q.SPREAD, reg), _std(q.READ, reg, p=0)]])
    return int(q.QRUN(t, 1, seed)[0, 0]), 'sample'


def search(f, n, seed=None, budget=None):
    """search(O): r random below k, k grows by 6/5 after each miss. Check: f(x) = 1.
    Returns (x, kind, oracle calls on the QPU)."""
    rng = np.random.default_rng(seed)
    root = math.sqrt(1 << n)
    budget = math.ceil(9 * root) if budget is None else budget
    k, calls = 1.0, 0
    while True:
        r = int(rng.integers(0, math.ceil(k)))
        if calls + r > budget:
            return None, 'spent', calls
        x = int(q.QRUN(grover_text(f, n, r), 1, rng.integers(1 << 62))[0, 0])
        calls += r
        if f(x) == 1:
            return x, 'verified', calls
        k = min(k * 6 / 5, root)
        if r == 0 and k == root and calls >= budget:
            return None, 'spent', calls
        if calls >= budget:
            return None, 'spent', calls


def bv(f, n, seed=None):
    """bv(O): spread mark(O), had on each qubit, read_all. Check: f on the n basis inputs."""
    reg = (1 << n) - 1
    t = Text(n, n, [[_std(q.SPREAD, reg), Entry(O, PHASE, 0, 0, 0, PI, reg, 0), _std(q.H, reg),
                     _std(q.READ, reg, p=0)]], [Oracle(f, n)])
    s = int(q.QRUN(t, 1, seed)[0, 0])
    if all(f(1 << i) == (s >> i) & 1 for i in range(n)):
        return s, 'verified'
    return sum(f(1 << i) << i for i in range(n)), 'classical'


def mean(text, h):
    """mean(A, H): the runtime is exact, so the error bar is 0."""
    return [(v, 'estimate', se) for v, se in q.QMEAN(text, h)]
