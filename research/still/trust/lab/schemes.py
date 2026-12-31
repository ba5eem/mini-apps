#!/usr/bin/env python3
"""Rings, windows, or a smooth surface: which way of saying how far the answers are to be trusted carries most?  Put to the answers that the unchanged reader has in hand when it
would ask the code (lab.py ... plain, with DUMP=FILE.npz).  Every way is learnt from the known cells that were held back, once more from the true levels of as many
other cells (another draw), and once from the true levels of all cells, which no reader can do.  SIMULATION ONLY.

    python3 schemes.py FILE.npz [size]"""
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy.special import logsumexp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'final'))
import cellcode                                                         # noqa: E402
SIDE = cellcode.SIDE
d, lay = np.load(sys.argv[1], allow_pickle=True), cellcode.layout((sys.argv[2:] or ['p100'])[0])
I, J = np.divmod(np.arange(SIDE * SIDE), SIDE)
c, s, sym, held, data = d['c'].astype(float), d['s'].astype(float), d['sym'], np.flatnonzero(d['held']), np.flatnonzero(lay.data)
at = [np.asarray(d['at'][k], float) for k in range(3)]
T = np.stack([at[k][sym[:, k]] for k in range(3)], -1)                  # where the reader thinks that the answers of each level lie
q = (c - T) ** 2 / s
a, b = (J - 187) / 187.5, (I - 187) / 187.5
r2 = a * a + b * b - .67
SEVEN = np.stack([np.ones_like(a), a, b, r2, a * a - b * b, a * b, r2 * r2 - .18], -1)
ring, tile = np.minimum((np.hypot(a, b) / 2 ** .5 * 8).astype(int), 7), np.minimum(I // 75, 4) * 5 + np.minimum(J // 75, 4)


def surface(q, P, hold=8.0):
    w, K = np.zeros(P.shape[1]), np.r_[0, np.full(P.shape[1] - 1, hold)]
    for _ in range(12):
        m = q * np.exp(-P @ w)
        w += np.clip(np.linalg.solve((P * m[:, None]).T @ P / 2 + np.diag(K + 1e-3), P.T @ (m - 1) / 2 - K * w), -1, 1)
    return w


def fit(way, k, c_):
    e = np.minimum(q[k, c_], 9 * max(1, np.median(q[k, c_]) / .45))
    if way == 'one number':
        return np.full(len(q), e.mean())
    if way == 'seven terms':
        return np.exp(SEVEN @ surface(e, SEVEN[k]))
    where, n = (ring, 8) if way == 'eight rings' else (tile, 25)
    return ((np.bincount(where[k], e, n) + 5 * e.mean()) / (np.bincount(where[k], minlength=n) + 5))[where]


def carried(f):
    out = 0
    for c_ in range(3):
        G = cellcode.gray(lay.b[c_])[0]
        L = -(c[data, c_][:, None] - at[c_]) ** 2 / 2 / (s[data, c_] * f[c_][data])[:, None]
        L = np.logaddexp(L, np.log(.03) + L / 8 - .5 * np.log(8))
        for k in range(lay.b[c_]):
            one = (G >> (lay.b[c_] - 1 - k)) & 1 == 1
            l = logsumexp(L[:, ~one], axis=1) - logsumexp(L[:, one], axis=1)
            out += 1 - np.mean(np.logaddexp(0, -l * (1 - 2 * one[sym[data, c_]]))) / np.log(2)
    return out / sum(lay.b)


print('simulated; share of the bits carried, by a plain bell curve for the errors, without what the code or the neighbours say')
print(f'as the reader has it   {carried([np.ones(len(q))] * 3):.4f}')
g = np.random.default_rng(7)
print('                       known cells held back   others, as many (mean of 5)   all cells')
for way in ('one number', 'eight rings', '5 x 5 windows', 'seven terms'):
    others = [carried([fit(way, g.permutation(data)[:len(held)], c_) for c_ in range(3)]) for _ in range(5)]
    print(f'{way:<22} {carried([fit(way, held, c_) for c_ in range(3)]):.4f}                  {np.mean(others):.4f}                        {carried([fit(way, data, c_) for c_ in range(3)]):.4f}')
