# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""The data of h6.mro: python3 mro.py h6.mro --data h6_data.py"""
import json
import math
import os

_d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "h6_hamiltonian.json")))
_cI, _lam, _K, _CUT = _d["meta"]["cI"], _d["meta"]["Lam"], 9, -2.5
tau = math.pi / _lam
# H - cI as (coefficient, Pauli string), the first symbol on the first qubit of sys
H = [(c, "".join("IXZY"[(x >> b & 1) | (z >> b & 1) << 1] for b in range(12))) for x, z, c in _d["terms"]]


def energy_of(m):
    s = m if m < (1 << (_K - 1)) else m - (1 << _K)
    return _cI - 2 * _lam * s / (1 << _K)


def below_cut(m):
    return 1 if energy_of(m) < _CUT else 0
