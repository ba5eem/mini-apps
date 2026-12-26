#!/usr/bin/env python3
"""Were the photos behind ../results/match.txt unusually sharp?  Compares them with photos drawn at random.

    python3 sample.py softness-again.jsonl grid-again.txt > sample.txt

The first set took, from each folder, the pictures with the biggest files.  The second is a random draw from the same
two published sets (fixed seeds, 16 from UHDM's iPhone folders, 12 from DCID's), measured with the same softness.py and
grid.py.  Also given: what the detail alone says if the phone sharpened by 0, 0.6, 1.2 or 2, because ../match.py's
"cautious" column stops at 0.6, and how well each fits.
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import match as M


def plain(H, p, n, s):
    h = np.interp(M.F, M.MID, H); h = h / h[0]; w = 1 / (.05 + .1 * np.clip((M.F * p - .5) / .1, 0, None)) ** 2
    return min(((w * (h - M.detail(b, s, p, n)) ** 2).mean(), b) for b in np.arange(.2, 4.01, .05))


q = lambda v: f'{np.nanmedian(v):.2f} ({np.nanpercentile(v, 10):.2f}-{np.nanpercentile(v, 90):.2f})'
sets = [('first set, 14 Pro', '../results/softness-dcid.jsonl', '../results/grid.txt', 'dcid'), ('first set, XR or 13', '../results/softness-uhdm.jsonl', '../results/grid.txt', 'uhdm'),
        ('random, 14 Pro', sys.argv[1], sys.argv[2], 'dcid-random'), ('random, XR or 13', sys.argv[1], sys.argv[2], 'uhdm-random')]
print('MEASURED from published photos of screens, camera pixels.  Median (a tenth below, a tenth above).  Pitch under 3 camera pixels to a screen pixel.')
for name, f, g, tag in sets:
    f, g = [x if x[0] != '.' else os.path.join(HERE, x) for x in (f, g)]
    G = M.read_grid(g); every = [json.loads(l) for l in open(f)]
    R = [r for r in every if (tag in r['tag']) and r['zones']['all']]
    S = [r for r in R if r['photo'] in G and G[r['photo']][0] < 3]
    mid = [r['zones']['middle']['sigma'] for r in S if r['zones']['middle']]; cor = [r['zones']['corner']['sigma'] for r in S if r['zones']['corner']]
    print(f"\n{name}: {len(S)} photos used of {sum(tag in r['tag'] for r in every)}.  Everything together: middle {q(mid)}, corners {q(cor)}")
    c = [np.interp(.15, M.MID, r['zones']['all']['H']) / np.interp(.05, M.MID, r['zones']['all']['H']) for r in S]
    print(f'   contrast left at 0.15 cycles a pixel, against 0.05: {q(c)}')
    for s in (0, .6, 1.2, 2):
        a, b = [[plain(r['zones']['all']['H'], G[r['photo']][0], n, s) for r in S] for n in (2, 1)]
        print(f'   if the phone sharpened by {s}: blur {q([x[1] for x in a])} if the screen drew the picture soft (misfit {np.median([x[0] for x in a]):.2f}), {q([x[1] for x in b])} if sharp (misfit {np.median([x[0] for x in b]):.2f}); over 1.5: {sum(x[1] > 1.5 for x in b)} of {len(b)}')
