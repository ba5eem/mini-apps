"""Is pixels.c the same as what pixels.py and glass.py do in numpy when there is no compiler?  Random numbers through both.  python3 same.py"""
import os, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cellcode, glass
import pixels as p

fast, rng = p.FAST, np.random.default_rng(1)
if not fast:
    sys.exit('no compiler here')
n = 200000
home = np.sort(p.AT[rng.integers(0, p.N, n)]).astype(np.int32)
h = (rng.normal(size=(2, n, 75)) * np.exp(-0.5 * ((np.arange(75) // 3 % 5 - 2) ** 2 + (np.arange(75) // 15 - 2) ** 2))).astype(np.float32)
w, y = rng.uniform(50, 500, (2, n)).astype(np.float32), rng.normal(size=(2, n)).astype(np.float32)
m, pi, cells = rng.normal(size=(p.NW, 3)).astype(np.float32), rng.uniform(5, 50, (p.NW, 3)).astype(np.float32), p.AT[rng.integers(0, p.N, 20000)]
lay = cellcode.layout('k100')
P = [rng.dirichlet(np.full(k, .3), p.N) for k in lay.M]
n = 60000
u, v = rng.uniform(-.9, p.SIDE + .9, (2, n))
W = rng.normal(size=(p.NF ** 2 * 3 + 6 * p.NC ** 2 * 3 + 7, 1))
got = []
for p.FAST in (fast, None):
    took, out = [], []

    def step(name, f):
        t = time.time()
        r = f()
        took.append(f'{name} {time.time() - t:.2f} s')
        out.extend((name, a) for a in (r if isinstance(r, tuple) else (r,)))
        return r
    G, z = np.zeros((p.NW, 3, p.GW), np.float32), np.zeros((p.NW, 3), np.float32)
    step('gather', lambda: (p.gather(home, h, w, y, G, z), G, z)[1:])
    step('times', lambda: p.times(G, m))
    step('window', lambda: p.window(cells, G, pi))
    src = p.Screen(glass.Grid(1.7414, .3, .8))
    drawn = step('screen', lambda: glass.draw(src.grid, P, lay, p.FAST)[:3])
    src.mean, src.rest, src.slope, src.fd, src.fa, src.L = glass.draw(src.grid, P, lay, fast)
    src.mean, src.rest, src.X = src.mean.reshape(-1, 3), src.rest.reshape(-1, 3), m
    here = ((np.floor(v).astype(int) + p.EDGE) * p.WIDE + np.floor(u).astype(int) + p.EDGE).astype(np.int32)
    for s, look in (('cells', p.Cells()), ('screen', src)):
        shot = p.Shot.__new__(p.Shot)
        seat, ku, kv = look.seat(u, v, here)
        shot.src, part = look, dict(home=here, seat=seat, ku=ku, kv=kv, P=p.slow(u, v))
        X = m if s == 'cells' else src.mean
        step('bumps of ' + s, lambda: shot.features(part, np.arange(4000), X, 1.0))
        H = step('weights of ' + s, lambda: shot.weights(part, np.arange(n), W))[0]
    step('through', lambda: src.through(here, seat, H[0]))
    got.append(out)
    print('pixels.c' if p.FAST else 'numpy   ', ', '.join(took))
bad = 0
for (name, a), (_, b) in zip(*got):
    off = np.abs(a - b).max() / np.abs(b).max()
    bad += off > 1e-3
    print(f'{name}: furthest apart {off:.1e} of the biggest', 'ok' if off < 1e-3 else 'NOT THE SAME')
sys.exit(bool(bad))
