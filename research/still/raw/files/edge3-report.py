#!/usr/bin/env python3
"""python3 edge3-report.py edges.jsonl[,more.jsonl] picked.json > results/edges.txt        What edge3.py measured, camera by camera, by the distance from the middle.

blur        root(width^2 - 1/12), in photosites, as in close.py.  edge3.py reads an evenly lit disc 6 to 15 parts in a hundred too soft, a bell curve right (results/fit-test.txt); nothing is taken off for that here.
sharpest    the tenth of a hundred edges, counted from the sharpest: the lens, focus and hand cannot be worse than this there, as nothing in front of a lens makes an edge sharper than the lens can
typical     the middle edge of all: holds soft things, wrong focus and shake as well
worst       the ninetieth of a hundred
colour      "red x" = red blur / green blur on the
            sharpest third of the edges, which is close.py's red=, as near as a photo can tell (in brackets: the middle half of the photos, all their edges).  Both colours are measured
            on the same edge, so a soft thing counts for both
"""
import json, sys
import numpy as np
cam = {f: k for k, v in json.load(open(sys.argv[2])).items() for f in v}
W, H = 4032, 3024
RING = [(0, .2), (.2, .4), (.4, .6), (.6, .75), (.75, 1.01)]
by, seen = {}, set()
for l in (l for f in sys.argv[1].split(',') for l in open(f)):
    d = json.loads(l)
    if d['file'] in seen:
        continue
    seen.add(d['file'])
    by.setdefault(cam.get(d['file'], d.get('camera', d['file'])), []).append(d)
print('MEASURED on bare raw photos of rooms and streets drawn at random.  Blur in photosites, photosite\'s own width taken out.')
for k, ds in by.items():
    e = [dict(q, f=i) for i, d in enumerate(ds) for q in d['edges']]
    half = np.hypot(*ds[0]['shape']) / 2
    print(f'\n{k}: {len(ds)} photos, {sum(len(d["edges"]) > 0 for d in ds)} with clean edges, {len(e)} edges')
    if len(e) < 30:
        continue
    r, f = np.array([q['r'] for q in e]), np.array([q['f'] for q in e])
    v = np.array([q['sig'] for q in e]) ** 2
    b = np.sqrt(np.maximum(0, v - 1 / 12))
    sh, a, x, y = np.array([q['shift'] for q in e]), np.array([q['angle'] for q in e]), np.array([q['x'] for q in e]), np.array([q['y'] for q in e])
    print('   from the middle     sharpest (red, green, blue)   typical (red, green, blue)    worst (green)   red x        blue x       edges, photos')
    for lo, hi in RING:
        m = (r >= lo) & (r < hi)
        if m.sum() < 20:
            print(f'   {lo:.2f} to {min(1, hi):.2f}   {m.sum()} edges'); continue
        q = b[m]
        s = np.median(q[:, 1])
        t = q[q[:, 1] <= np.percentile(q[:, 1], 33)]
        rat = [np.median(np.sqrt(np.maximum(0, t[:, j] ** 2)) / np.maximum(t[:, 1], .2)) for j in (0, 2)]
        per = [[np.median(b[m & (f == i)][:, j] / np.maximum(b[m & (f == i)][:, 1], .2)) for i in np.unique(f[m]) if (m & (f == i)).sum() >= 5] for j in (0, 2)]          # photo by photo: how much it moves
        sp = [np.percentile(z, [25, 75]) if len(z) > 3 else (np.nan, np.nan) for z in per]
        P = lambda p: ', '.join('%.2f' % z for z in np.percentile(q, p, axis=0))
        print(f'   {lo:.2f} to {min(1, hi):.2f}        {P(10):<30}{P(50):<30}{np.percentile(q[:, 1], 90):.2f}            {rat[0]:.2f} ({sp[0][0]:.2f}-{sp[0][1]:.2f})  {rat[1]:.2f} ({sp[1][0]:.2f}-{sp[1][1]:.2f})  {m.sum()}, {len(np.unique(f[m]))}')
    print('   photo by photo: the sharpest tenth of each photo with 8 or more edges in the ring, green.  Best photo, middle photo, worst photo (how many)')
    for lo, hi in RING:
        m = (r >= lo) & (r < hi)
        z = [np.percentile(b[m & (f == i), 1], 10) for i in np.unique(f[m]) if (m & (f == i)).sum() >= 8]
        if z:
            print(f'   {lo:.2f} to {min(1, hi):.2f}        {min(z):.2f}, {np.median(z):.2f}, {max(z):.2f}  ({len(z)})')
    nx, ny = np.cos(a), np.sin(a)
    for j, name in ((0, 'red'), (1, 'blue')):
        A = np.stack([(x * nx + y * ny) / half, (x * nx + y * ny) * r ** 2 / half, nx, ny, np.ones_like(nx)], 1)
        k2 = (np.abs(sh[:, j]) < 1.5) & (b[:, 1] < 2)
        for _ in range(5):
            c = np.linalg.lstsq(A[k2], sh[k2, j], rcond=None)[0]
            res = sh[:, j] - A @ c
            k2 = (np.abs(res) < 4 * np.median(np.abs(res[k2])) + 1e-3) & (b[:, 1] < 2)
        rng = np.random.default_rng(0)
        F = np.unique(f)
        boot = []
        for _ in range(200):                                                          # photos drawn again: how sure
            idx = np.concatenate([np.nonzero((f == i) & k2)[0] for i in rng.choice(F, len(F))])
            g = np.linalg.lstsq(A[idx], sh[idx, j], rcond=None)[0]
            boot.append([g[0] * z + g[1] * z ** 3 for z in (.3, .6, .9)])
        at = lambda z: c[0] * z + c[1] * z ** 3
        print(f'   {name} lands against green, outwards, in photosites: ' + ', '.join(f'{at(z):+.2f} (+-{s:.2f}) at {z}' for z, s in zip((.3, .6, .9), np.std(boot, 0))) + f'; everywhere the same: right {c[2]:+.3f}, down {c[3]:+.3f}; one edge differs by {1.48 * np.median(np.abs(res[k2])):.2f}')
