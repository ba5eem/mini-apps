#!/usr/bin/env python3
"""The smear of colour once more, with nothing undone: the numbers just as they stand in the photo's file against those of the shown file.

    python3 -I asis.py FOLDER-OF-PHOTOS FOLDER-OF-TILES results/fir.jsonl [name ...] > results/asis.txt

Why: undoing the phone's tones and colour mix can itself do harm.  In photos of documents the curve is badly known where it is dark, and dark coloured letters came out black.
How: local.py's fit on coded values, tiles and shifts as before, but the photo's tile is taken straight from the file.  The sRGB numbers are split into Y, R - Y and B - Y as they are.  The mix
of the two colour differences into one another stays in; both are smeared alike, so it does not change the sigma.  "size" now also holds the phone's own colour strength.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import lib as L, local as Lo
Lo.CODED = True
NB = Lo.NB
fir = {q['name']: q for q in map(json.loads, open(sys.argv[3]))}
names = sys.argv[4:] or sorted(f[:-4] for f in os.listdir(sys.argv[2]) if f.endswith('.npz'))
print('MEASURED on the numbers of the files as they are.  Sigma (how far it goes when a fifth of the tiles is left out), size.  Not counted: that over .6, or under 3% explained: in brackets')
col = {}
for n in names:
    if not os.path.exists(f'{sys.argv[1]}/{n}_photo.jpg') or n not in fir:
        continue
    z = np.load(f'{sys.argv[2]}/{n}.npz')
    photo = L.light(f'{sys.argv[1]}/{n}_photo.jpg')
    use = [i for i in range(len(z['kinds'])) if 'colour' in z['kinds'][i] or 'edges' in z['kinds'][i]]
    line = f"{n:<30}"
    for k, nm in enumerate(('Y', 'RY', 'BY')):
        S = []
        for i in use:
            y, x = z['at'][i].astype(int)
            S.append(Lo.sums(photo[y:y + L.T, x:x + L.T], z['X'][i], k, fir[n]['Y']['tight'], fir[n][nm]['tight_shift'])[0])
        s0, a0, _ = Lo.gauss(sum(q / q[NB, NB] for q in S))
        g = a0 * np.exp(-2 * (np.pi * s0 * Lo.C) ** 2)
        left = np.array([max(q[NB, NB] - 2 * g @ q[:NB, NB] + g @ q[:NB, :NB] @ g, 1e-3 * q[NB, NB]) for q in S])
        w = np.minimum(1 / left, 20 * np.median(1 / left))
        tot = lambda idx: sum(w[i] * S[i] for i in idx)
        s, a, rest = Lo.gauss(tot(range(len(S))))
        p = np.array([Lo.gauss(tot([i for i in range(len(S)) if i % 5 != q]))[0] for q in range(5)])
        sure = np.sqrt(.8 * ((p - p.mean()) ** 2).sum())
        ok = sure <= .6 and rest < .97 and a > 0
        line += f"| {'brightness' if k == 0 else nm[0] + ' - Y'} " + (f'{s:.2f}' if ok else f'({s:.2f})') + f' ({sure:.2f}) size {a:.2f}  '
        if ok:
            col.setdefault((n[:4], nm), []).append(s)
    print(line, flush=True)
for (st, k), v in sorted(col.items()):
    print(f'{st} {k}: middle {np.median(v):.2f} (a tenth below {np.percentile(v, 10):.2f}, a tenth above {np.percentile(v, 90):.2f}, {len(v)} photos)')
