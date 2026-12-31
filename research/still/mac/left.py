"""What a photo of a shrinking screen leaves unexplained under several models of the screen, given the TRUE cells.  Simulated photos only.

    S=folder python3 left.py NAME ...            photos kept by state.py

Each model is a straight-line fit to the photo at five places round a cell, or round a real pixel, in 16,000 places.  The number
is what is left over, as a share of how much the photo varies there (both as spreads).  Fits of cells see 5 x 5 cells, fits of
pixels 5 x 5 pixels, which is less: 2.9 cells across.
"""
import os, pickle, sys
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import read, glass                                                 # noqa: E402
from cellcode import SIDE                                          # noqa: E402


def share(X, Y):
    X, Y = X - X.mean(0), Y - Y.mean(0)
    left = Y - read.use(read.solve(X, Y, lam=1e-7), X)
    return 100 * float(np.sqrt((left ** 2).mean() / (Y ** 2).mean()))


for name in sys.argv[1:]:
    rd = pickle.load(open(f'{os.environ["S"]}/R_{name}.pkl', 'rb'))
    lay = rd.lay
    sym = lay.symbols(rd.coded)
    true = np.stack([lay.level[c][sym[:, :, c]] for c in range(3)], -1)
    P = [np.eye(lay.M[c], dtype=np.float32)[sym[:, :, c].ravel()] for c in range(3)]
    grid = pickle.load(open(f'{os.environ["S"]}/G_{name}.pkl', 'rb')).but(rule=('linear', 'numbers'))
    g = np.random.default_rng(1)
    i, j = g.integers(5, SIDE - 5, (2, 16000))
    five = [q * 9 + k for q in range(3) for k in (0, 2, 4, 6, 8)]
    r = np.arange(-2, 3)
    dy, dx = (x.ravel() for x in np.meshgrid(r, r, indexing='ij'))
    far = np.stack([i, j, i * i, j * j, i * j], 1).astype(np.float32) / SIDE ** 2
    Y = read.around(rd.img, rd.pl, j + 0.5, i + 0.5, reach=0.3, K=3)[:, five]
    X = true[i[:, None] + dy, j[:, None] + dx].reshape(len(i), -1).astype(np.float32)
    wave = lambda k: [f(2 * np.pi * k * (t + 0.5) * grid.s)[:, None].astype(np.float32) for t in (i, j) for f in (np.cos, np.sin)]
    one, two = wave(1), wave(2)
    say = lambda what, x: print(f'{name}: {what:<66} {x:5.1f}%', flush=True)
    say('cells, the same everywhere', share(np.concatenate([X, far], 1), Y))
    say('cells, changing with one wave (as ../focus/field.py)', share(np.concatenate([X, far] + [X * w for w in one] + one, 1), Y))
    say('cells, one wave each way, their products and the second wave', share(np.concatenate([X, far] + [X * w for w in one + two + [a * b for a in one[:2] for b in one[2:]]] + one, 1), Y))
    a = glass.Look(rd, P, lay)
    a.u, a.v = j + 0.5, i + 0.5
    for rule in (('linear', 'light'), ('area', 'numbers'), ('linear', 'numbers')):
        q = grid.but(rule=rule)
        first, _ = q.first()
        nd, na = np.floor(a.v * q.s + q.down).astype(int), np.floor(a.u * q.s + q.across).astype(int)
        y = read.around(rd.img, rd.pl, q.middle(na, q.across), q.middle(nd, q.down), reach=0.3, K=3)[:, five]
        x = glass.plain(q, P, lay)[(nd - first)[:, None] + dy, (na - first)[:, None] + dx].reshape(len(i), -1)
        say(f'real pixels, {" of ".join(rule)}' + (' (what the pretend Mac does)' if rule == ('linear', 'numbers') else ''), share(np.concatenate([x, far], 1), y))
