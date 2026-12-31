#!/usr/bin/env python3
"""One flat known thing photographed from about 13 mm with the 0.5x lens: a five dollar note filling the frame (iPhone 13 Pro Max, published by a review site) and the official picture of that note.
How much softer than the middle is each part of the frame, outwards and across?  MEASURED, one photo.

    python3 -I note.py PHOTO SPECIMEN.png OUT.json

The photo is averaged down 4 to 1 (the official picture has 17 pixels a mm, the photo 125), the official picture laid on it by a smooth map (lay.py), and in tiles of 64 x 64 the photo is explained by the
official picture at each fineness, as in rings.py.  Sigmas are given in pixels of the whole photo.  In the middle the official picture is the softer of the two, so what counts is how the sigma grows.
"""
import json, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.optimize import least_squares
import lay as L
W3 = np.array([.25, .6, .15], np.float32)
F = 14 / 34.615 * 4032 / 4                                                            # focal length, pixels of the small photo (14 mm in the file)
RINGS = (0, 8, 14, 20, 25, 30, 34, 38, 42, 46, 52)
T, NB = 64, 12


class Poly:
    """A map of shifts that is a polynomial of the place: stiffer than lay.py's nets, so that the soft sides, which tell little, are held by the middle."""
    def __init__(s, size, deg):
        s.size, s.deg, s.c = size, deg, np.zeros((2, sum(range(1, deg + 2))))

    def terms(s, y, x):
        y, x = y / s.size[0] * 2 - 1, x / s.size[1] * 2 - 1
        return np.stack([y ** (n - i) * x ** i for n in range(s.deg + 1) for i in range(n + 1)], -1)

    def raise_to(s, deg):
        n = Poly(s.size, deg); n.c[:, :s.c.shape[1]] = s.c
        return n

    def fit(s, at, d, tell, rounds=12, near=1.5):
        B = s.terms(at[:, 0].astype(float), at[:, 1].astype(float)); k = B.shape[1]; w = np.ones(len(at))
        for _ in range(rounds):
            G, T = np.zeros((2 * k, 2 * k)), np.zeros(2 * k)
            for a in (0, 1):
                T[a * k:a * k + k] = B.T @ (w * (tell[:, a, 0] * d[:, 0] + tell[:, a, 1] * d[:, 1]))
                for b in (0, 1):
                    G[a * k:a * k + k, b * k:b * k + k] = B.T @ (B * (w * tell[:, a, b])[:, None])
            c = np.linalg.solve(G + 1e-6 * np.trace(G) / (2 * k) * np.eye(2 * k), T).reshape(2, k)
            e = d - B @ c.T
            q = np.hypot(*e.T)
            w = 1 / (1 + (q / near) ** 2) ** 2
        s.c += c
        return e, w

    def map(s, rows=None, cols=None):
        y = np.arange(s.size[0], dtype=float) if rows is None else np.asarray(rows, float)
        x = np.arange(s.size[1], dtype=float) if cols is None else np.asarray(cols, float)
        t = s.terms(*np.meshgrid(y, x, indexing='ij'))
        return [(t @ c).astype(np.float32) for c in s.c]


def laid(P, S, base, say):
    f = Poly(P.shape, 1)
    for deg, soft, win, near in ((1, 6., 160, 8.), (1, 4., 128, 5.), (2, 3., 128, 3.), (2, 2.5, 96, 2.), (2, 2., 96, 1.5), (3, 2., 96, 1.), (3, 1.5, 96, .7), (4, 1.5, 96, .7), (4, 1.2, 80, .5), (4, 1.2, 80, .5)):
        f = f.raise_to(deg)
        X = L.put(S, f, 3, base)
        at, d, tell = L.shifts(P, X, win, win // 2, soft, sharper=.8)
        e, w = f.fit(at, d, tell, near=near)
        r = np.hypot(at[:, 0] - P.shape[0] / 2, at[:, 1] - P.shape[1] / 2)
        say(f'degree {deg} softened {soft} windows {len(at)}: left, middle half of the frame {np.median(np.hypot(*e[r < 250].T)):.2f}, outside {np.median(np.hypot(*e[r >= 250].T)) if (r >= 250).any() else -1:.2f} pixels of the small photo')
    return f


def main(photo, shown, out):
    p = L.light(photo) @ W3
    H, W = [q // 4 for q in p.shape]
    P = p[:H * 4, :W * 4].reshape(H, 4, W, 4).mean((1, 3)).astype(np.float32)
    S = L.light(shown) @ W3
    lines = []
    k = 1.8
    base = (k, 50 - k * 492, 327 - k * 1106)                                          # his right eye, by eye, on both
    f = laid(P, S, base, lines.append)
    print('\n'.join(lines))
    X = L.number(np.clip(L.put(S, f, 5, base), 0, 1)); Y = L.number(np.clip(P, 0, 1))
    w = np.outer(np.hanning(T), np.hanning(T))
    fy, fx = np.meshgrid(np.fft.fftfreq(T), np.fft.rfftfreq(T), indexing='ij')
    sums = {}
    for y in range(0, H - T + 1, T // 2):
        for x in range(0, W - T + 1, T // 2):
            a, b = [(q[y:y + T, x:x + T] - q[y:y + T, x:x + T].mean()) * w for q in (X, Y)]
            A, B = np.fft.rfft2(a), np.fft.rfft2(b)
            dy, dx = y + T / 2 - H / 2, x + T / 2 - W / 2
            r = np.hypot(dy, dx); d = np.degrees(np.arctan(r / F)); uy, ux = (dy / r, dx / r) if r > 1 else (0, 1)
            o, c = abs(fy * uy + fx * ux), abs(-fy * ux + fx * uy)
            m = (o < .3) & (c < .3) & (np.hypot(o, c) > .03)
            j = (o[m] / .3 * NB).astype(int) * NB + (c[m] / .3 * NB).astype(int)
            i = int(np.searchsorted(RINGS, d, side='right')) - 1
            g = sums.setdefault(i, [np.zeros(NB * NB) for _ in range(4)] + [0., 0])
            for s, v in enumerate((abs(A) ** 2, np.real(B * np.conj(A)), abs(B) ** 2, np.ones_like(o))):
                g[s] += np.bincount(j, v[m], NB * NB)
            g[4] += d; g[5] += 1
    e = (np.arange(NB) + .5) / NB * .3
    O, C = [q.ravel() for q in np.meshgrid(e, e, indexing='ij')]
    rows = []
    print(' degrees tiles | sigma outwards, across, pixels of the whole photo (height) | alike (coherence) .05 to .12')
    for i in sorted(sums):
        g = sums[i]
        if g[5] < 4:
            continue
        ok = (g[3] > 0) & (np.hypot(O, C) < .26)
        h = g[1] / np.maximum(g[0], 1e-9); wt = np.sqrt(g[0] / g[0][ok].max())
        fun = lambda q: ((q[2] * np.exp(-2 * np.pi ** 2 * (q[0] * abs(q[0]) * O ** 2 + q[1] * abs(q[1]) * C ** 2)) - h) * wt)[ok]
        q = least_squares(fun, [1., 1., .8]).x
        bd = ok & (np.hypot(O, C) > .05) & (np.hypot(O, C) < .12)
        co = (g[1][bd].sum()) ** 2 / (g[0][bd].sum() * g[2][bd].sum())
        rows.append([g[4] / g[5], g[5], 4 * q[0], 4 * q[1], q[2], co])
        print(f'  {rows[-1][0]:5.1f}  {g[5]:4d} | {4 * q[0]:6.2f} {4 * q[1]:6.2f}  ({q[2]:.2f}) | {co:.2f}')
    json.dump(dict(rows=rows, map=[float(v) for v in f.map(np.array([H // 2]), np.array([W // 2]))[0].ravel()]), open(out, 'w'))


if __name__ == '__main__':
    main(*sys.argv[1:4])
