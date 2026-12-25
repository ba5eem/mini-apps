#!/usr/bin/env python3
"""COMPUTED: how many bits a cell could carry in red, green and blue together, for a perfect reader, from a blur and a noise that were measured.

    python3 bits.py results/fir.jsonl results/local.jsonl > results/bits.txt

The code: square cells w camera pixels wide.  In each, red, green and blue are drawn on their own, evenly between .02 and 1 of white in light, so each has a spread of .283 and they do not
go together.  The camera: brightness Y and the colour differences R - Y and B - Y each pass with their own H(f), the same in all directions; noise is added that is not like the code, with the
strength measured at each fineness and with the correlation measured between the three.  All detail of a cell's square is used, also what is folded over from beyond the cells' own limit.
      bits = w^2 x integral over the cells' waves of log2 det(1 + sum over the folds of S^.5 H N^-1 H S^.5)
S = spread^2 w^2 sinc^2 sinc^2.  This is Shannon's sum for signals of Gaussian spread.  Evenly spread levels carry up to .25 bit a colour less, a real reader and a real error code less again.
What it leaves out: whatever the camera does that depends on the picture (filling in colours wrongly, smearing more where it is flat), clipping, bends, glare.  The noise is that of places of
middling detail and middling light, moire included.
A payload of 100,128 bytes in 375 x 375 cells is 5.70 bits a cell, before any error correction.
"""
import json, sys
import numpy as np
import lib as L
FB = np.array([.02, .03, .04, .05, .06, .08, .10, .12, .14, .16, .18, .20, .22, .25, .28, .30])
SPREAD = .98 / np.sqrt(12)
CS = L.TO.astype(float) @ L.TO.T.astype(float) * SPREAD ** 2
ROOT = np.linalg.cholesky(CS)


def bits(w, H, n, corr, grid=24, folds=2):
    """H(f) -> 3 responses; n: 3 x len(FB) noise strengths; corr: 3 x len(FB) correlations (Y RY, Y BY, RY BY)."""
    a = (np.arange(grid) + .5) / grid / w / 2
    total = np.zeros((grid, grid, 3, 3))
    for i in range(-folds, folds + 1):
        for j in range(-folds, folds + 1):
            y, x = np.meshgrid(a + i / w, a + j / w, indexing='ij')
            f = np.hypot(y, x)
            s = (w * np.sinc(w * y) * np.sinc(w * x)) ** 2
            h = np.stack([np.interp(f, np.linspace(0, 1, 1001), g(np.linspace(0, 1, 1001))) for g in H], -1)
            m = np.stack([np.interp(f, FB, q) for q in n], -1)
            r = np.stack([np.interp(f, FB, q) for q in corr], -1)
            N = np.empty(f.shape + (3, 3))
            for p in range(3):
                N[..., p, p] = m[..., p] ** 2
            for (p, q), c in zip(((0, 1), (0, 2), (1, 2)), np.moveaxis(r, -1, 0)):
                N[..., p, q] = N[..., q, p] = .98 * c * m[..., p] * m[..., q]
            N += 1e-8 * np.eye(3)
            G = h[..., :, None] * ROOT
            total += s[..., None, None] * np.swapaxes(G, -1, -2) @ np.linalg.solve(N, G)
    return float(np.linalg.slogdet(np.eye(3) + total)[1].mean() / np.log(2))


gauss = lambda s: (lambda f: np.exp(-2 * (np.pi * s * f) ** 2))
CELLS = (6, 5, 4.4, 4)


def curve(sigma):
    return gauss(sigma)


if __name__ == '__main__':
    F = {}
    for l in open(sys.argv[1]):
        q = json.loads(l); F[q['name']] = q
    G = {}
    for l in open(sys.argv[2]):
        q = json.loads(l); G[q['name']] = q
    print(__doc__.split('\n\n')[2])
    print()
    med = {}
    for st in ('dcid', 'uhdm'):
        N = [n for n in F if n.startswith(st) and n in G and F[n]['middling'] >= 3]
        rows = []
        for n in N:
            f, g = F[n], G[n]
            no = [f[k]['noise'] for k in ('Y', 'RY', 'BY')]
            co = [f['together'][k] for k in ('Y RY', 'Y BY', 'RY BY')]
            for add in (0, .5):
                sg = [np.sqrt(g[k]['sigma'] ** 2 + add) for k in ('Y', 'RY', 'BY')]
                rows.append((n, add, *[bits(w, [gauss(s) for s in sg], no, co) for w in CELLS]))
            print(f"{n:<24} sigma {g['Y']['sigma']:.2f} {g['RY']['sigma']:.2f} {g['BY']['sigma']:.2f}   bits a cell at 6, 5, 4.4, 4 pixels: " + ' '.join(f'{v:5.2f}' for v in rows[-2][2:]) + '   if the shown file was softened by its makers: ' + ' '.join(f'{v:5.2f}' for v in rows[-1][2:]))
        for add in (0, .5):
            v = np.array([r[2:] for r in rows if r[1] == add])
            if len(v):
                print(f"{st}, {len(v)} photos, {'as measured' if not add else 'shown file softened'}: middle (a tenth below, a tenth above) " + '  '.join(f'{w}: {np.median(c):.2f} ({np.percentile(c, 10):.2f}-{np.percentile(c, 90):.2f})' for w, c in zip(CELLS, v.T)))
        if N:
            med[st] = ([np.median([F[n][k]['noise'] for n in N], 0) for k in ('Y', 'RY', 'BY')], [np.median([F[n]['together'][k] for n in N], 0) for k in ('Y RY', 'Y BY', 'RY BY')])
    print('\nThe same sum for other blurs, to set beside the pretend cameras.  Noise: the middle of the photos of each set.  Both colour differences get the same sigma.')
    for st, (no, co) in med.items():
        for what, k in ((f'{st}, its noise', 1), (f'{st}, half its noise', .5)):
            print(what)
            for y in (.7, 1., 1.3, 1.6):
                print(f'   brightness {y:.1f} | ' + ' | '.join(f'colour {c:.1f}: ' + ' '.join(f"{bits(w, [gauss(y), gauss(c), gauss(c)], [k * q for q in no], co):5.2f}" for w in CELLS) for c in (1., 1.5, 2., 2.6, 3.2)))
