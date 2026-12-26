#!/usr/bin/env python3
"""../read.py keeps orders 7 and 8 only if known cells "that had no part in the fit" say so.  Those cells had no part in the fit of the levels, but they did help
to move the map.  What do they say when they had no part in that either?  SIMULATION ONLY.  The truth is used here, to score.

    python3 gate.py SEED SCREEN [name=value ...]        a photo as in trial.py

its own way    the map moved by all the known cells, as ../read.py does it, and what they then say
held back      the map moved by three quarters of the known cells, and what the last quarter says, all four ways round
"""
import os, subprocess, sys, tempfile
import numpy as np
import trial
from scipy import ndimage as ndi
seed, screen, more = sys.argv[1], sys.argv[2], sys.argv[3:]
sys.path[:0] = [os.path.join(trial.HERE, '..')]
with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
    r = subprocess.run([sys.executable, os.path.abspath(trial.__file__), 'photo', seed, screen, f'{d}/p.heic', f'{d}/truth', f'{d}/places.npz'] + more, capture_output=True, text=True)
    assert not r.returncode, r.stderr[-800:]
    places = {k: v for k, v in np.load(f'{d}/places.npz').items()}
    import read
    base = read.base if hasattr(read, 'base') else read
    R = base.Reader(f'{d}/p.heic', log=None)
q = (np.arange(25) + .5) * 15
v, u = (z.ravel() for z in np.meshgrid(q, q, indexing='ij'))
plain = [c for c in type(R).__mro__ if 'settle' in vars(c)][1].settle         # the old way of following the slope


def off():
    x, y = R.pl(u, v, 1)
    s = np.stack([ndi.map_coordinates(places[n], [y / 8, (x - 1) / 8], order=3, mode='nearest') - w for n, w in (('U', u), ('V', v))])
    e = np.hypot(*(s - np.median(s, 1, keepdims=True)))
    return f'map off by {np.sqrt((e ** 2).mean()):.3f}, {e.max():.2f} at worst'


def verdict(a, b):
    g = a - b
    return f'{a.mean():.4f} before, {b.mean():.4f} after ({g.mean() / (g.std() / np.sqrt(len(g))):+.1f} sigma)'


class Stop(Exception):
    pass


def settle(self, lay, T, sure, order, rounds, lam=1e-3):
    self.search(lay)
    plain(self, lay, T, sure, 6, 9, lam)
    print(f'{seed} {screen} {" ".join(more) or "nothing"}\n  order 6: {off()}', flush=True)
    cu, cv, t, part = self.known_cells(lay)
    i, j = (cv - .5).astype(int), (cu - .5).astype(int)
    for n in (7, 8):
        start, a, b = self.pl.copy(), np.empty(len(t)), np.empty(len(t))

        def left(h):
            X, l = base.around(self.img, self.pl, cu, cv), part != h
            return (((t - base.use(base.solve(X[l], t[l], lam=1e-2), X)) / t.std(0)) ** 2).mean(1)[~l]
        for h in range(4):
            some = np.zeros_like(sure)
            some[i[part != h], j[part != h]] = 1
            self.pl = start.copy()
            plain(self, lay, T, some, n - 1, 4, lam)                     # forget what the cells held back had taught
            a[part == h] = left(h)
            plain(self, lay, T, some, n, 4, lam)
            b[part == h] = left(h)
        self.pl = start.copy()
        old = (self.left_over(lay, self.pl) ** 2).mean(1)
        plain(self, lay, T, sure, n, 4, lam)
        print(f'  order {n}: {off()} | its own way: {verdict(old, (self.left_over(lay, self.pl) ** 2).mean(1))} | held back: {verdict(a, b)}', flush=True)
    raise Stop


type(R).settle = settle
try:
    R.look()
except Stop:
    pass
