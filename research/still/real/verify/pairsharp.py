#!/usr/bin/env python3
"""What the phone's sharpening and noise do to ../../real2x/pair.py's answer.  SIMULATED pairs.

    python3 pairsharp.py picture.jpg [picture.jpg ...] > pairsharp.txt

pair.py compares a photo at 1x with one at 2x from the same place and says how much softer the second is.  Its own test
pairs were neither sharpened nor made noisier at 2x.  A phone sharpens each photo in that photo's own pixels, so at the
same detail of the scene the 1x photo is lifted more than the 2x one.  Here both photos of a pair come from one picture
with known blur, each sharpened in its own pixels the way ../../../chart/pretend.py does it (radius 1.2), with more
noise at 2x.  The first lines work the same thing out on paper, with no picture.
"""
import os, sys
import numpy as np
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'real2x'))
import pair as Q
g = lambda f, s: np.exp(-2 * (np.pi * s * f) ** 2)
lift = lambda f, s: 1 + s * (1 - g(f, 1.2))
ratio_of = lambda K, s1: 2 * np.sqrt(max(0, 1 + K / s1 ** 2))

if __name__ == '__main__':
    F = Q.F; u = (F >= .05) & (F <= .2)
    fit = lambda r: -np.polyfit(F[u] ** 2, np.log(r[u]), 1)[0] / (2 * np.pi ** 2)
    print('COMPUTED.  What pair.py would call the ratio of blurs (2x to 1x, own pixels) when both photos were sharpened alike in their own pixels.')
    print('sharpening   true ratio 1.0   1.25   1.5   1.75   2.0      (blur at 1x 0.7, scale 2.0)')
    for s in (0, .3, .6, 1.2, 2):
        print(f'   {s:<10}' + '   '.join(f'{ratio_of(fit(g(F, .7 * t / 2) * lift(F / 2, s) / (g(F, .7) * lift(F, s))), .7):.2f}' for t in (1, 1.25, 1.5, 1.75, 2)))
    print('\nCOMPUTED the other way: what the true ratio is, if pair.py found K = -0.02, -0.05, -0.11, -0.12 as it did on the four readings of the real photos')
    for s1 in (.5, .7, .9):
        for s in (0, .3, .6, 1.2):
            add = fit(lift(F / 2.12, s) / lift(F, s))
            v = [ratio_of(K - add, s1) if 1 + (K - add) / s1 ** 2 > 0 else float('nan') for K in (-.02, -.05, -.11, -.12)]
            print(f'   blur at 1x {s1}, sharpening {s}: ' + ' '.join('below 0' if v_ != v_ else f'{v_:.2f}' for v_ in v))
    print('\nSIMULATED pairs, 1x and 2x from the same place (2.1 times finer pixels), each sharpened in its own pixels', flush=True)
    for path in sys.argv[1:]:
        a = Q.load(path); H, W = (min(2600, q) for q in a.shape); y0, x0 = (a.shape[0] - H) // 2, (a.shape[1] - W) // 2; a = a[y0:y0 + H, x0:x0 + W]
        rng = np.random.default_rng(1); sc = 2.1; M = np.eye(2) * sc; n = (int(H / sc) - 8, int(W / sc) - 8)
        shp = lambda v, s: v + s * (v - nd.gaussian_filter(v, 1.2)) if s else v
        for s1, s2, s, n1, n2 in ((.7, 1.4, 0, .004, .004), (.7, 1.4, .6, .004, .008), (.7, 1.4, 1.2, .004, .008), (.7, 1.0, .6, .004, .008), (.7, 1.0, 1.2, .004, .008), (.7, 1.4, .6, .012, .024)):
            A = shp(nd.affine_transform(nd.gaussian_filter(a, s1 * sc), M, [5.2, 9.7], n, order=5) + rng.normal(0, n1, n).astype(np.float32), s)
            B = shp(nd.gaussian_filter(a, s2) + rng.normal(0, n2, a.shape).astype(np.float32), s)
            q = Q.compare(A, B, .6)
            if not q or 'all' not in q: print('  nothing', q); continue
            f = lambda K: ratio_of(K, s1) * sc / 2
            print(f"  {os.path.basename(path)[:28]}  blur {s1} and {s2}: true ratio {s2 / s1:.2f} | sharpening {s}, noise {n1} and {n2} | pair.py says {f(q['all']['K']):.2f} (sharpest {f(q['sharpest']['K']):.2f}, from shared detail {f(q['sharpest']['K_shared']):.2f}), contrast at 0.15: {q['all']['ratio'][8]:.2f}, agree {q['all']['agree'][8]:.2f}", flush=True)
