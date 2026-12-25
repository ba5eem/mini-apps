#!/usr/bin/env python3
"""python3 noise3-report.py noise.jsonl picked.json > results/noise.txt      What noise3.py measured, camera by camera."""
import json, sys
import numpy as np
cam = {f: k for k, v in json.load(open(sys.argv[2])).items() for f in v}
by, seen = {}, set()
for l in open(sys.argv[1]):
    d = json.loads(l)
    if d['file'] in seen:
        continue
    seen.add(d['file'])
    by.setdefault(cam.get(d['file'], d.get('camera', d['file'])), []).append(d)
at = lambda q, x: 100 * np.sqrt(max(0, q['S'] * x + q['O'])) / x
print('MEASURED on bare raw photos.  Spread at one photosite as a share of the light there, at a light that fills 0.6, 0.3, 0.1 and 0.02 of the range: middle value of the photos')
print('(in brackets: the tenth and the ninetieth of a hundred photos).  Only photos whose even squares are truly even: red and green alike less than 0.12.')
for k, ds in by.items():
    use = [d for d in ds if all(c in d for c in ('red', 'green', 'green2', 'blue')) and abs(d['red']['grain']) < .12 and abs(d['blue']['grain']) < .12]
    print(f'\n{k}: {len(use)} of {len(ds)} photos')
    if not use:
        continue
    for c in ('red', 'green', 'green2', 'blue'):
        q = [d[c] for d in use]
        p = lambda f: np.percentile([f(x) for x in q], [50, 10, 90])
        lv = '  '.join('%.2f%% (%.2f to %.2f)' % tuple(p(lambda z: at(z, x))) for x in (.6, .3, .1, .02))
        print(f"   {c:<7} {lv}  S {p(lambda z: z['S'] * 1e4)[0]:.2f}e-4 O {p(lambda z: z['O'] * 1e6)[0]:.2f}e-6 | like its green neighbour {p(lambda z: z['grain'])[0]:+.2f}, like its own kind {p(lambda z: z['next'][0])[0]:+.2f} {p(lambda z: z['next'][1])[0]:+.2f} {p(lambda z: z['next'][2])[0]:+.2f}"
              f" | rows {p(lambda z: z['rows'])[0]:.2f} columns {p(lambda z: z['columns'])[0]:.2f} | cell {p(lambda z: z['cell'])[0]:.2f} ({p(lambda z: z['cell'])[1]:.2f} to {p(lambda z: z['cell'])[2]:.2f})")
