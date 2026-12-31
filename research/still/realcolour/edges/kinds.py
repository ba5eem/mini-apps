#!/usr/bin/env python3
"""Does the phone keep less colour where brightness changes much?  From the sums local.py left beside the tiles (coded values).

    python3 kinds.py FOLDER-OF-SUMS > results/kinds.txt

Tiles are sorted by the brightness detail of the shown picture between .04 and .2 cycles a pixel (share of white, root mean square, light).  In each group of a photo's tiles one figure is
fitted: how much of the shown colour detail is there, as a share of what a Gaussian smear of 3 pixels would leave (1: just that; .3: most of the colour is gone beyond the smear).  Second
figure: the sigma, fitted on that group alone.  A photo has a vote in a group if it has 3 tiles in it and the figure is known to better than .25 (leaving out a third of the tiles).
Then the same with the tiles sorted by the shown detail of the colour difference itself.  A code's own colour detail is far above the highest group.
"""
import glob, os, sys
import numpy as np
from local import C, NB, gauss
GROUPS = {'brightness': [(0, .01), (.01, .02), (.02, .04), (.04, .08), (.08, .5)], 'its own colour': [(0, .005), (.005, .01), (.01, .02), (.02, .04), (.04, .5)]}
smear = np.exp(-2 * (np.pi * 3.0 * C) ** 2)


def size(M):
    return smear @ M[:NB, NB] / (smear @ M[:NB, :NB] @ smear)


for kind, GR in GROUPS.items():
    by = (lambda k: 0) if kind == 'brightness' else (lambda k: k)
    print(f'\nTiles sorted by {kind} detail')
    out = {}
    for p in sorted(glob.glob(f'{sys.argv[1]}/*-coded.npz')):
        n = os.path.basename(p)[:-10]
        z = np.load(p)
        line = f'{n:<22}'
        for k, nm in ((1, 'R - Y'), (2, 'B - Y')):
            S = z['S'][k]
            left = np.array([max(q[NB, NB] - (smear @ q[:NB, NB]) ** 2 / (smear @ q[:NB, :NB] @ smear), 1e-3 * q[NB, NB]) for q in S])
            w = np.minimum(1 / left, 20 / np.median(left))
            for g, (a, b) in enumerate(GR):
                i = np.nonzero((z['detail'][:, by(k)] >= a) & (z['detail'][:, by(k)] < b))[0]
                if len(i) < 3:
                    line += '     - '
                    continue
                M = (S[i] * w[i, None, None]).sum(0)
                v = size(M)
                parts = [size((S[j] * w[j, None, None]).sum(0)) for j in ([q for m, q in enumerate(i) if m % 3 != r] for r in range(3))]
                sure = np.sqrt(2 / 3 * np.var(parts) * 3)
                line += f' {v:5.2f}{" " if sure < .25 else "?"}'
                if sure < .25:
                    out.setdefault((n[:4], nm, g), []).append((v, gauss(M)[0]))
            line += ' |'
        print(line)
    print('\nMiddle of the photos (a tenth below to a tenth above, photos): share of the colour kept, and sigma')
    for (st, nm, g), v in sorted(out.items()):
        v = np.array(v)
        print(f'  {st} {nm} {kind} detail {100 * GR[g][0]:.3g} to {100 * GR[g][1]:.3g}%: ' + ', '.join(f'{np.median(q):.2f} ({np.percentile(q, 10):.2f} to {np.percentile(q, 90):.2f})' for q in v.T) + f', {len(v)}')

print('\nOne photo\'s own tiles, those with more of the colour\'s own detail against those with less (cut at 2%, 4 tiles or more on each side): sigma where weak, sigma where strong')
both = {}
for p in sorted(glob.glob(f'{sys.argv[1]}/*-coded.npz')):
    n = os.path.basename(p)[:-10]
    z = np.load(p)
    line = f'{n:<32}'
    for k, nm in ((1, 'R - Y'), (2, 'B - Y')):
        S = z['S'][k]
        left = np.array([max(q[NB, NB] - (smear @ q[:NB, NB]) ** 2 / (smear @ q[:NB, :NB] @ smear), 1e-3 * q[NB, NB]) for q in S])
        w = np.minimum(1 / left, 20 / np.median(left))
        strong = z['detail'][:, k] >= .02
        if min(strong.sum(), (~strong).sum()) < 4:
            line += f'  {nm}: -' + ' ' * 21
            continue
        a, b = [gauss((S[i] * w[i, None, None]).sum(0))[0] for i in (~strong, strong)]
        line += f'  {nm}: weak {a:.2f} strong {b:.2f}  '
        both.setdefault((n[:4], nm), []).append((a, b))
    print(line)
for (st, nm), v in sorted(both.items()):
    v = np.array(v)
    d = v[:, 1] - v[:, 0]
    print(f'  {st} {nm}: {len(v)} photos, middle weak {np.median(v[:, 0]):.2f}, strong {np.median(v[:, 1]):.2f}, strong less weak {np.median(d):.2f} ({np.percentile(d, 10):.2f} to {np.percentile(d, 90):.2f}), sharper where strong in {(d < 0).sum()}')
