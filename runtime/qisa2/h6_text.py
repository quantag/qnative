# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
"""The H6 ground-state program of the MR(O) concept as one QISA 2.0 text, run on the reference runtime.

    python3 runtime/qisa2/h6_text.py [GROUND.npy]

21 qubits, 933 entries; about five minutes and 3 GB. GROUND.npy (optional): the exact ground state of the
Hamiltonian on the 12 system qubits, for the share of the ground state among the accepted runs."""
import json, math, os, sys, time
import numpy as np
import qisa2 as q
from qisa2 import Entry, Text, Oracle, R, M, O, W, STD, PHASE
PI = math.pi
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'h6_hamiltonian.json'))); cI, Lam = d['meta']['cI'], d['meta']['Lam']
tau, K, CUT = PI / Lam, 9, -2.5
SYS, PH, EVEN = 0x000FFF, 0x1FF000, 0x000555

def energy_of(m):
    s = m if m < (1 << (K - 1)) else m - (1 << K)
    return cI - 2 * Lam * s / (1 << K)
def below_cut(m):
    return 1 if energy_of(m) < CUT else 0
def std(n, x=0, z=0, t=0.0, p=0):
    return Entry(W, STD, n, 0, p, t, x, z)

h = [Entry(R, 0, 0, 0, 0, c, x, z) for x, z, c in d['terms']]             # H - cI: one R(P_j, c_j) per term
U = [std(q.EVOLVE, p=4, t=tau, z=1)]                                      # evolve(h, tau, 1)
A = [Entry(R, 0, 0, 0, 0, PI / 2, 1 << i, 0) for i in range(6)] + [std(q.QPE, PH, p=3)]
G = [Entry(O, PHASE, 0, 0, 0, PI, PH, 0), std(q.REFLECT, SYS | PH, p=2)]
def text(r):
    main = [Entry(W, 0, 2, 0, 0, 1.0)] + ([Entry(W, 0, 1, 0, 0, float(r))] if r else []) + [
        std(q.READ, PH, p=0), Entry(M, 0, 9, 0, 0, 0.0, 0, SYS), Entry(M, 0, 10, 0, 0, 0.0, 0, EVEN)]
    return Text(21, 11, [main, G, A, U, h], [Oracle(below_cut, K)])

if __name__ == '__main__':
    t1 = text(1)
    print('entries', t1.entries(), 'bytes', t1.table_bytes(), [len(w) for w in t1.words], flush=True)
    t0 = time.time(); cost = q.QCOST(t1); print('QCOST', cost, '(%.0f s)' % (time.time() - t0), flush=True)
    V0 = np.load(sys.argv[1]) if len(sys.argv) > 1 else None; E0 = d['meta']['EFCI']
    good = np.array([below_cut(m) for m in range(1 << K)], bool)
    cache, out = {}, {}
    for r in (0, 1, 2):
        t0 = time.time()
        tx = text(r)
        psi = q.state(tx, cache=cache).reshape(1 << K, 4096)
        pg = float((np.abs(psi[good]) ** 2).sum())
        fid = float((np.abs(psi[good] @ V0) ** 2).sum() / pg) if V0 is not None else float('nan')
        dist = q.distribution(tx, cache=cache)
        acc = {v: p for v, p in dist.items() if below_cut(v & 0x1FF) and (v >> 9) & 1 == 0 and (v >> 10) & 1 == 1}
        pacc = sum(acc.values())
        mbest = max(acc, key=acc.get) & 0x1FF
        emean = sum(energy_of(v & 0x1FF) * p for v, p in acc.items()) / pacc
        out[r] = dict(Pgood=pg, F=fid, Paccept=pacc, m_best=mbest, E_best=energy_of(mbest), E_mean=emean)
        print('r=%d  P(readout below the cut)=%.4f  ground-state share of those=%.4f  P(check accepts)=%.4f  '
              'most likely readout m=%d -> E=%.4f Ha, mean E=%.4f Ha (exact %.4f)  (%.0f s)'
              % (r, pg, fid, pacc, mbest, energy_of(mbest), emean, E0, time.time() - t0), flush=True)
    shots = q.QRUN(text(1), 20, seed=1, cache=cache)[0]
    rows = [(int(v) & 0x1FF, (int(v) >> 9) & 1, (int(v) >> 10) & 1) for v in shots]
    ok = [(m, energy_of(m)) for m, n, up in rows if below_cut(m) and n == 0 and up == 1]
    print('task ground, 20 runs: %d verified' % len(ok), 'first: m=%d E=%.4f verified' % ok[0] if ok else 'spent')
    json.dump(dict(E0=E0, tau=tau, bin=2 * Lam / (1 << K), res=out, cost=cost, entries=t1.entries(), bytes=t1.table_bytes(),
                   verified_of_20=len(ok)), open('h6_result.json', 'w'), indent=1)
