#!/usr/bin/env python3
"""The edges of edges.py, every photo a line.     python3 edge-table.py results "" > results/edge-table.txt      ("-sim" for the made-up photos)

steps: edges in the shown file that are a clean step, and how wide the same edges are in the photo.  Width as the sigma of the Gaussian behind it; 10 to 90 percent is 2.56 times that.
added: root of (photo^2 - shown^2), middle of the photo's edges; below 0: the photo is sharper there than the shown file.  one: the one blur that suits all places (see edges.py), in brackets
the number of places; ? where leaving out a fifth of the tiles moves it by more than .6 or there are fewer than 15.
"""
import json, sys
import numpy as np
R, E = sys.argv[1], sys.argv[2]
root = lambda v: float(np.sign(v) * np.sqrt(abs(v)))
print('SIMULATED' if E else 'MEASURED')
print(__doc__.split('\n\n')[1])
for c in ('', '-coded'):
    D = [json.loads(l) for l in open(f'{R}/edges{E}{c}.jsonl')]
    print(f"\n{'On coded values' if c else 'In light'}")
    print(f"{'photo':<28}" + ''.join(f"| {k + ':  edges  shown photo  added 10-90%   one':<58}" for k in ('brightness', 'R - Y only', 'B - Y only')))
    pool = {}
    for q in sorted(D, key=lambda q: q['name']):
        line = f"{q['name'].replace('sim-', ''):<28}"
        for k in ('Y', 'RY only', 'BY only'):
            v = q[k]
            o, s = v.get('one'), v.get('sure')
            ok = o is not None and s is not None and s <= .6 and v['places'] >= 15
            w = f"{v['used']:6d}  {v['shown']:5.2f} {v['photo']:5.2f}  {root(v['added']):5.2f}  {2.563 * v['photo']:4.1f}" if v['used'] >= 5 else f"{v['used']:6d}      -     -      -     -"
            line += '| ' + f"{'':<11}{w}  " + (f"{o:5.2f}{' ' if ok else '?'} ({v['places']})" if o is not None else '    -') .ljust(14)
            st = q['name'][:4]
            if v['used'] >= 5: pool.setdefault((st, k), []).append((v['shown'], v['photo'], v['added'], v['used']))
            if ok: pool.setdefault((st, k, 'one'), []).append(o)
        print(line)
    if not E:
        for st in ('dcid', 'uhdm'):
            for k in ('Y', 'RY only', 'BY only'):
                v = np.array(pool.get((st, k), [(np.nan,) * 4]))
                o = pool.get((st, k, 'one'), [np.nan])
                print(f"  {st} {'brightness' if k == 'Y' else k}: {len(v)} photos, {int(np.nansum(v[:, 3]))} steps; middle photo: shown {np.median(v[:, 0]):.2f}, photo {np.median(v[:, 1]):.2f} (10 to 90 percent {2.563 * np.median(v[:, 1]):.1f}), added {root(np.median(v[:, 2])):.2f} ({root(np.percentile(v[:, 2], 10)):.2f} to {root(np.percentile(v[:, 2], 90)):.2f});  one blur, {len(o)} photos: {np.median(o):.2f} ({np.percentile(o, 10):.2f} to {np.percentile(o, 90):.2f})")
