#!/usr/bin/env python3
"""COMPUTED: how many bits a cell could carry in red, green and blue together, for a perfect reader, from a blur and a noise that were measured.

    python3 bits.py results > results/bits.txt
    python3 bits.py results -sim > results/bits-made-up.txt      the same two sums on the made-up photos, whose camera has no growing noise at all

The code: square cells w camera pixels wide.  In each, red, green and blue are drawn on their own, evenly between .02 and 1 of white in light.  The camera: brightness Y and the colour
differences R - Y and B - Y each pass as their own Gaussian, the same in all directions; noise that is not like the code is added, with the strength measured at each fineness and with the
correlation measured between the three.  All detail of a cell's square is used, also what is folded over from beyond the cells' own limit.
      bits = mean over the cells' own waves of 1/2 log2 det(1 + sum over the folds of S^.5 H N^-1 H S^.5),   S = spread^2 w^2 sinc^2 sinc^2
This is Shannon's sum for signals of Gaussian spread.  Evenly spread levels carry up to .25 bit a colour less, a real reader and a real error code less again.

Two sums.  "light": all of it in light, as asked.  "coded": the cells' values and the camera's blur and noise on coded values (the sRGB curve put back on), where the phone smears its
colours; the noise there is that of the coded photo.  Coded is the more honest one for colour.

Two kinds of noise.  "even": what is left in places of middling detail, the same whatever the picture.  A code is no middling place: its detail is ten times stronger, and what the
straight filter leaves over grows with the detail (colours filled in wrongly, colour dropped from fine strokes, sharpening held back, and also what is left of the misfit between the set's
two pictures, which is no fault of the camera).  "growing": over a photo's tiles, leftover^2 = even^2 + g1 (shown Y)^2 + g2 (shown R - Y)^2 + g3 (shown B - Y)^2 is fitted at .05, .1, .16 and
.2 cycles, none of them below 0, and the code's own detail is put in.  Growing is the harsher sum, even the kinder.  Growing is mostly the fault of the measuring: made-up photos with a plain blur and
plain noise lose half and more of their bits to it too (results/bits-made-up.txt).  So it is no floor for the phone; only what the real photos lose beyond the made-up ones could be the phone's.

"colour noise as before the saving": the sets were saved once more with the colour at half size, which takes half and more of the colour noise beyond .15 cycles (noise-check.txt); here it is
put back.

What both leave out: clipping, bends, glare.  The photos were chosen for their moire: 1x, one screen pixel to two camera pixels.  A close-up has less moire.
A payload of 100,128 bytes in 375 x 375 cells is 5.70 bits a cell, before any error correction.
"""
import json, sys
import numpy as np
from scipy.optimize import nnls
import lib as L
FB = np.array([.02, .03, .04, .05, .06, .08, .10, .12, .14, .16, .18, .20, .22, .25, .28, .30])
u = np.linspace(.02, 1, 20001)
SPREAD = dict(light=float(u.std()), coded=float(L.number(u).std()))
CELLS = (6, 5, 4.4, 4)


def bits(w, H, n, corr, spread, grow=None, grid=16, folds=2):
    """H: three functions of f; n: 3 x len(FB) noise strengths; corr: 3 x len(FB) correlations (Y RY, Y BY, RY BY); grow: 4 fineness x 3 x 3, see growth()."""
    own = np.diag(L.TO.astype(float) @ L.TO.T.astype(float)) * spread ** 2
    ROOT = np.linalg.cholesky(L.TO.astype(float) @ L.TO.T.astype(float) * spread ** 2)
    a = (np.arange(grid) + .5) / grid / w / 2
    total = np.zeros((grid, grid, 3, 3))
    for i in range(-folds, folds + 1):
        for j in range(-folds, folds + 1):
            y, x = np.meshgrid(a + i / w, a + j / w, indexing='ij')
            f = np.hypot(y, x)
            s = (w * np.sinc(w * y) * np.sinc(w * x)) ** 2
            h = np.stack([g(f) for g in H], -1)
            m = np.stack([np.interp(f, FB, q) for q in n], -1)
            r = np.stack([np.interp(f, FB, q) for q in corr], -1)
            if grow is not None:
                e = np.stack([sum(np.interp(f, AT, grow[:, p, q]) * own[q] * s for q in range(3)) for p in range(3)], -1)
                m = np.sqrt(m ** 2 + e)
            N = np.empty(f.shape + (3, 3))
            for p in range(3):
                N[..., p, p] = m[..., p] ** 2 * 1.02
            for (p, q), c in zip(((0, 1), (0, 2), (1, 2)), np.moveaxis(r, -1, 0)):
                N[..., p, q] = N[..., q, p] = .95 * c * m[..., p] * m[..., q]
            N += 1e-8 * np.eye(3)
            G = h[..., :, None] * ROOT
            total += s[..., None, None] * np.swapaxes(G, -1, -2) @ np.linalg.solve(N, G)
    return float(np.linalg.slogdet(np.eye(3) + total)[1].mean() / np.log(2) / 2)


AT = np.array([.05, .10, .16, .20])


def growth(tiles):
    """by_tile of fir.py -> how much of the shown strength squared turns up as leftover: fineness x (leftover of Y RY BY) x (shown Y RY BY)."""
    s, l = [np.array([t[k] for t in tiles]) ** 2 for k in ('shown', 'left')]          # tiles x 3 x 4
    out = np.zeros((4, 3, 3))
    for f in range(4):
        for p in range(3):
            y = l[:, p, f]
            A = np.c_[np.full(len(y), np.median(y)), s[:, :, f]]
            w = 1 / y                                                                  # each tile's miss counted as a share of itself
            out[f, p] = nnls(A * w[:, None], y * w)[0][1:]
    return out


TAKEN = np.interp(FB, [.05, .10, .16, .20, .25], [1, .79, .52, .44, .35])                # noise-check.txt: how much of the colour noise the saving leaves


def whole(noise):
    """The colour noise as it was before the sets' last saving took its fine part."""
    return [np.array(noise[0]), np.array(noise[1]) / TAKEN, np.array(noise[2]) / TAKEN]


gauss = lambda s: (lambda f: np.exp(-2 * (np.pi * s * f) ** 2))
C3 = ('Y', 'RY', 'BY')
fine = lambda q: q['sure'] is not None and q['sure'] <= .6 and .5 < q['gain'] < 1.6 and q['left'] < .97


def read(p):
    return {q['name']: q for q in map(json.loads, open(p))}


if __name__ == '__main__':
    R = sys.argv[1]
    print(__doc__.split('\n\n', 2)[2])
    E = sys.argv[2] if len(sys.argv) > 2 else ''
    med = {}
    for c, end in (('light', ''), ('coded', '-coded')):
        F, G = read(f'{R}/fir{E}{end}.jsonl'), read(f'{R}/local{E}{end}.jsonl')
        for st in ('sim-',) if E else ('dcid', 'uhdm'):
            N = [n for n in sorted(F) if n.startswith(st) and n in G]
            usual = [np.median([G[n][k]['sigma'] for n in N if fine(G[n][k])]) for k in C3]
            M = [n for n in N if F[n]['middling'] >= 3]                    # noise needs at least 3 middling tiles
            rows, gr = [], []
            print(f'\n{c}, {st}: bits a cell at 6, 5, 4.4 and 4 pixels a cell.  * the set\'s middle sigma where the photo\'s own could not be counted')
            for n in M:
                own = [fine(G[n][k]) for k in C3]
                sg = [G[n][k]['sigma'] if o else m for k, o, m in zip(C3, own, usual)]
                no = [F[n][k]['noise'] for k in C3]
                co = [F[n]['together'][k] for k in ('Y RY', 'Y BY', 'RY BY')]
                g = growth(F[n]['by_tile'])
                gr.append(g)
                b = [[bits(w, [gauss(np.sqrt(s * s + add)) for s in sg], r, co, SPREAD[c], q) for w in CELLS] for add, r, q in ((0, no, None), (.67, no, None), (0, no, g), (.67, no, g), (.67, whole(no), None))]
                rows.append(b)
                print(f"  {n:<20} sigma " + ' '.join(f"{s:.2f}{' ' if o else '*'}" for s, o in zip(sg, own)) + '  even ' + ' '.join(f'{v:5.2f}' for v in b[0]) + '   growing ' + ' '.join(f'{v:5.2f}' for v in b[2]))
            v = np.array(rows)
            for i, t in enumerate(('even', 'even, .67 px^2 more blur', 'growing', 'growing, .67 px^2 more blur', 'even, .67 px^2 more blur, colour noise as before the saving')):
                print(f'  {st}, {len(M)} photos, {t}: middle (a tenth below to a tenth above)  ' + '   '.join(f'{w}: {np.median(q):.2f} ({np.percentile(q, 10):.2f} to {np.percentile(q, 90):.2f})' for w, q in zip(CELLS, v[:, i].T)))
            g = np.median(gr, 0)
            print(f'  {st}, share of the shown strength that turns up as leftover (root of g), at .05 / .1 / .16 / .2: ' + ';  '.join(f"in {a} from {b}: " + ' '.join(f'{np.sqrt(v):.2f}' for v in g[:, i, j]) for i, a in enumerate(C3) for j, b in enumerate(C3) if np.sqrt(g[:, i, j]).max() > .03))
            med[c, st] = ([np.median([F[n][k]['noise'] for n in M], 0) for k in C3], [np.median([F[n]['together'][k] for n in M], 0) for k in ('Y RY', 'Y BY', 'RY BY')], g)
    if not E:
        print('\nThe pretend cameras, by how sharp ../../zoom/check/edges.txt found their photos of a drawn chart (brightness sigma, colour sigma; its measure is on light).')
        lens = {'"likely", 2x, fine pixels': (.96, 2.48), '"near", close-up, 1x pixels': (1.18, 2.22), '"near", 1x at 15 cm': (1.23, 2.24)}
        for t, (y, s) in lens.items():
            H = [gauss(y), gauss(s), gauss(s)]
            for what in ('with the noise of the real photos, coded, dcid', 'with the noise of the real photos, coded, uhdm', 'with the noise of the light only, 1 percent of white a pixel in each of red, green, blue, in light', 'the same, 2 percent'):
                if 'coded' in what:
                    no, co, _ = med['coded', what[-4:]]
                    sp = SPREAD['coded']
                else:
                    C = L.TO.astype(float) @ L.TO.T.astype(float) * (.01 if '1 percent' in what else .02) ** 2
                    sd = np.sqrt(np.diag(C))
                    no, co, sp = [np.full(len(FB), q) for q in sd], [np.full(len(FB), C[p, q] / sd[p] / sd[q]) for p, q in ((0, 1), (0, 2), (1, 2))], SPREAD['light']
                print(f"  {t:<28} {y:.2f} {s:.2f}  " + ' '.join(f'{bits(w, H, no, co, sp):5.2f}' for w in CELLS) + '   ' + what)
    print('\nThe same sum for other blurs, to set beside the pretend cameras.  Noise: the middle of the photos of a set.  Both colour differences get the same sigma.')
    for (c, st), (no, co, g) in med.items():
        for what, q in (('even', None), ('growing', g)):
            print(f"{c}, {st}, {what}: at 6, 5, 4.4, 4 pixels a cell")
            for y in (.7, 1., 1.3, 1.6):
                print(f'   brightness {y:.1f} | ' + ' | '.join(f'colour {s:.1f}: ' + ' '.join(f"{bits(w, [gauss(y), gauss(s), gauss(s)], no, co, SPREAD[c], q):5.2f}" for w in CELLS) for s in (1., 1.5, 2., 2.6, 3.3)))
