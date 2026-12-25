#!/usr/bin/env python3
"""How many of the real photos are as sharp as the pretend cameras?   python3 share.py edges.jsonl[,more] picked.json > results/share.txt
The pretend photos were read by the same edge3.py (results/edge3-test.txt), so like is held against like."""
import json, sys
import numpy as np
cam = {f: k for k, v in json.load(open(sys.argv[2])).items() for f in v}
seen, by = set(), {}
for f in sys.argv[1].split(','):
    for l in open(f):
        d = json.loads(l)
        if d['file'] not in seen:
            seen.add(d['file']); by.setdefault(cam.get(d['file'], d['file']), []).append(d)
print('MEASURED.  For each photo the sharpest tenth of its edges (8 or more edges needed) in that part of the photo, green / red / blue; then how many photos are at or below the reading')
print('of the pretend camera.  A photo that is above may have been out of focus or shaken, or simply had nothing sharp in it.')
main = [k for k in by if 'iPhone' in k and '9.0' not in k and '.dng' not in k]


def table(name, ks, lo, hi, likely, careful):
    t = []
    for k in ks:
        for d in by[k]:
            b = np.array([np.sqrt(np.maximum(0, np.array(q['sig']) ** 2 - 1 / 12)) for q in d['edges'] if lo <= q['r'] < hi])
            if len(b) >= 8:
                t.append(np.percentile(b, 10, axis=0))
    t = np.array(t)
    print(f'{name}, {lo} to {hi} of the way to the corner: {len(t)} photos.  Green: ' + ', '.join(f'{p}th of 100 {v:.2f}' for p, v in zip((10, 25, 50, 75, 90), np.percentile(t[:, 1], (10, 25, 50, 75, 90)))))
    for n, l in (('likely', likely), ('careful', careful)):
        print(f'      as sharp as "{n}" (reads red {l[0]}, green {l[1]}, blue {l[2]}): red {np.mean(t[:, 0] <= l[0]) * 100:.0f}%, green {np.mean(t[:, 1] <= l[1]) * 100:.0f}%, blue {np.mean(t[:, 2] <= l[2]) * 100:.0f}%, all three {np.mean(np.all(t <= np.array(l), 1)) * 100:.0f}% of the photos')


table('iPhone main cameras (13 Pro, 13, 11, XR)', main, 0, .4, (1.12, 1.03, 1.13), (1.88, 1.59, 1.88))
table('iPhone main cameras (13 Pro, 13, 11, XR)', main, .4, .75, (1.44, 1.32, 1.45), (2.24, 1.89, 2.24))
m = [k for k in by if 'Mate' in k]
table('Huawei Mate 30, 0.5x', m, 0, .3, (1.20, 1.12, 1.35), (1.91, 1.81, 2.19))
table('Huawei Mate 30, 0.5x', m, .3, .6, (1.49, 1.42, 1.73), (2.55, 2.44, 2.92))
table('Huawei Mate 30, 0.5x', m, .6, 1.01, (1.71, 1.61, 1.96), (3.00, 2.89, 3.41))
