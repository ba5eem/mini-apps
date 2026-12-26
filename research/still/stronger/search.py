#!/usr/bin/env python3
"""Look for a better mix of light and heavy bits.  COMPUTED: messages taken as Gaussian, as ../coding/design.py; many mixes at once.

    python3 search.py SECONDS [SEED]

The code keeps its shape (a data bit sits in q sums, a parity bit is the running total), so the maker and the reader of p100 can take it.
Only q differs from bit to bit.  What is judged: the least a photo has to carry at the start, for three kinds of photo that differ in how much more the reader sees once the code tells it something:
  flat     nothing more
  half     half as much more as in the kept photo 9001
  full     as much more as in 9001 (../shared/results/curve-9001.txt): 0.051, 0.098, 0.132, 0.138 more when told .25, .5, .75, .9
"""
import sys, time
import numpy as np

RATE = 0.6677
_s = np.linspace(0, 40, 8001)
_x, _w = np.polynomial.hermite_e.hermegauss(120)
_w = _w / _w.sum()
_J = np.array([1 - (_w * np.logaddexp(0, -(s * s / 2 + s * _x))).sum() / np.log(2) for s in _s])
_J = np.maximum.accumulate(np.clip(_J, 0, 1))
_J[0] = 0
_u = np.concatenate([[True], np.diff(_J) > 1e-12])
J2 = lambda v: np.interp(np.sqrt(v), _s, _J)
V = lambda i: np.interp(np.clip(i, 0, 1 - 1e-11), _J[_u], _s[_u]) ** 2
Q = np.array([1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 22, 30, 40], float)
TOLD, MORE = np.array([0, .25, .5, .75, .9, 1]), np.array([0, .051, .098, .132, .138, .142])


def comes_out(share, start, much, rounds=250, inner=6):
    """share (n, len(Q)): how many bits have each q.  start (n,), much (n,).  -> (n,) True or False"""
    n = len(share)
    edges = (share * Q).sum(1)
    es = share * Q / edges[:, None]
    c = edges * RATE / (1 - RATE)                                 # data bits to a sum
    back, bpar, told, alive, done = np.zeros(n), np.zeros(n), np.zeros(n), np.ones(n, bool), np.zeros(n, bool)
    was = np.zeros(n)
    for r in range(rounds):
        ch = V(np.clip(start + much * np.interp(told, TOLD, MORE), 0, 1))
        for _ in range(inner):
            vd = (es * J2(ch[:, None] + (Q - 1) * back[:, None])).sum(1)
            vp = J2(ch + bpar)
            ud, up = V(1 - vd), V(1 - vp)
            back = V(1 - J2((c - 1) * ud + 2 * up))
            bpar = V(1 - J2(c * ud + up))
        told = RATE * (share * J2(Q * back[:, None])).sum(1) + (1 - RATE) * J2(2 * bpar)
        left = (share * (1 - J2(ch[:, None] + Q * back[:, None]))).sum(1)
        done |= left < 1e-5
        if r % 12 == 11:
            alive &= told > was + 1e-3
            was = told.copy()
        if (done | ~alive).all():
            break
    return done


def needs(share, much, steps=9, lo=.5, hi=.8):
    n = len(share)
    lo, hi = np.full(n, lo), np.full(n, hi)
    for _ in range(steps):
        mid = (lo + hi) / 2
        ok = comes_out(share, mid, np.full(n, much))
        lo, hi = np.where(ok, lo, mid), np.where(ok, mid, hi)
    return hi


def show(share):
    return ' '.join(f'{int(q)}:{x:.3f}' for q, x in zip(Q, share) if x > .0005)


if __name__ == '__main__':
    rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    known = np.zeros((3, len(Q)))
    known[0, Q == 3] = 1
    known[1, Q == 3], known[1, Q == 13] = .9, .1                  # as the television standard DVB-S2 has at 2/3
    known[2, Q == 2], known[2, Q == 3], known[2, Q == 22] = .3, .604, .096
    for a, x in zip(known, zip(*[needs(known, m) for m in (0, .5, 1)])):
        print(f'{show(a)}   needs flat {x[0]:.4f} half {x[1]:.4f} full {x[2]:.4f}', flush=True)
    t0, best, score = time.time(), known.copy(), None
    judge = lambda s: np.stack([needs(s, 0), needs(s, .5), needs(s, 1)], 1)
    got = judge(best)
    while time.time() - t0 < float(sys.argv[1]):
        # new mixes: a kept one with a few shares moved
        k = best[rng.integers(0, len(best), 40)].copy()
        for a in k:
            for _ in range(rng.integers(1, 4)):
                i, j = rng.integers(0, len(Q), 2)
                d = min(a[i], rng.exponential(.06))
                a[i] -= d
                a[j] += d
            a[a < .003] = 0
            a /= a.sum()
            if (a * Q).sum() > 7:
                a[:] = known[0]
        new = judge(k)
        best, got = np.concatenate([best, k]), np.concatenate([got, new])
        s = got @ [.25, .35, .4]
        keep = np.argsort(s)[:12]
        best, got = best[keep], got[keep]
        if score is None or s[keep[0]] < score - 1e-5:
            score = s[keep[0]]
            print(f'{time.time() - t0:5.0f} s  {score:.4f}  flat {got[0][0]:.4f} half {got[0][1]:.4f} full {got[0][2]:.4f}   {show(best[0])}   mean {(best[0] * Q).sum():.2f}', flush=True)
