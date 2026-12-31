"""Is pixels.c the same as what pixels.py does in numpy when there is no compiler?  Random numbers through both.  python3 same.py"""
import os, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pixels as p

fast, rng = p.FAST, np.random.default_rng(1)
if not fast:
    sys.exit('no compiler here')
n = 400000
home = p.AT[rng.integers(0, p.N, n)].astype(np.int32)
h = (rng.normal(size=(n, 75)) * np.exp(-0.5 * ((np.arange(75) // 3 % 5 - 2) ** 2 + (np.arange(75) // 15 - 2) ** 2))).astype(np.float32)
w, y = rng.uniform(50, 500, n).astype(np.float32), rng.normal(size=n).astype(np.float32)
m, pi, cells = rng.normal(size=(p.NW, 3)).astype(np.float32), rng.uniform(5, 50, (p.NW, 3)).astype(np.float32), p.AT[rng.integers(0, p.N, 20000)]
got = []
for p.FAST in (fast, None):
    G, z = np.zeros((p.NW, 3, p.GW), np.float32), np.zeros((p.NW, 3), np.float32)
    took = []
    for step in ('gather', 'times', 'window'):
        t = time.time()
        if step == 'gather':
            p.gather(home, h, w, y, G, z)
        elif step == 'times':
            q = p.times(G, m)
        else:
            s = p.window(cells, G, pi)
        took.append(time.time() - t)
    got.append((G, z, q, s))
    print('pixels.c' if p.FAST else 'numpy   ', ' '.join(f'{a} {b:.2f} s' for a, b in zip(('gather', 'times', 'window'), took)))
for name, a, b in zip(('gather G', 'gather z', 'times', 'window'), *got):
    off = np.abs(a - b).max() / np.abs(b).max()
    print(f'{name}: furthest apart {off:.1e} of the biggest', 'ok' if off < 1e-3 else 'NOT THE SAME')
