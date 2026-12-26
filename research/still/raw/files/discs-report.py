#!/usr/bin/env python3
"""python3 discs-report.py discs.jsonl > results/discs.txt      What discs.py measured, by the distance from the middle of the photo."""
import json, sys
import numpy as np
half = np.hypot(3024, 4032) / 2
rows = {}
for l in open(sys.argv[1]):
    d = json.loads(l)
    rows.setdefault(d['step'], []).extend(d['edges'])
f35 = 4.2                                                          # the lens looks as wide as a 26 mm one: 3024 x 4032 at f = 26 / 43.3 x 5040 = 3026 photosites
RING = [(0, .15), (.15, .3), (.3, .45), (.45, .6), (.6, .75), (.75, 1.01)]
DROP = ' '.join(f'{a:.2f}-{b:.2f}' for a, b in RING)
print('MEASURED on bare raw photos of a screen by an iPhone 12 Pro, main camera, f/1.6.  Middle value of the edges in each ring; blur in photosites, the photosite\'s own width taken out,')
print('the monitor\'s own coarse pixels left in.  Rings: distance from the middle of the photo as a share of the way to its corner.  Each cell: green blur | red / green | blue / green  (edges)')
print('focus step ' + ''.join(f'{a:.2f} to {min(b, 1):.2f}'.center(29) for a, b in RING))
for s in sorted(rows):
    e = rows[s]
    r = np.array([x['r'] for x in e]); sig = np.array([x['sig'] for x in e]); b = np.sqrt(np.maximum(0, sig ** 2 - 1 / 12))
    line = f'{s:>10} '
    for lo, hi in RING:
        k = (r >= lo) & (r < hi)
        line += (f'{np.median(b[k, 1]):.2f} | {np.median(b[k, 0] / b[k, 1]):.2f} | {np.median(b[k, 2] / b[k, 1]):.2f}  ({k.sum()})' if k.sum() >= 8 else f'({k.sum()})').center(29)
    print(line)
print()
print('Along and across.  Blur of edges that run round the middle (across the way out) and of edges that point to it, green')
for s in sorted(rows):
    e = rows[s]
    r = np.array([x['r'] for x in e]); o = np.abs([x['out'] for x in e]); b = np.sqrt(np.maximum(0, np.array([x['sig'] for x in e]) ** 2 - 1 / 12))
    print(f'{s:>10} ' + ''.join((f'{np.median(b[(r >= lo) & (r < hi) & (o > .8), 1]):.2f} , {np.median(b[(r >= lo) & (r < hi) & (o < .6), 1]):.2f}' if min(((r >= lo) & (r < hi) & (o > .8)).sum(), ((r >= lo) & (r < hi) & (o < .6)).sum()) > 4 else '-').center(29) for lo, hi in RING))
print()
print('Where red and blue land against green.  Fitted to all edges of a step at once: a growth with the distance from the middle (parts in ten thousand of it, + = further out; ')
print('and photosites at the corner of the photo), and one fixed step to the right and down (the monitor\'s red and blue stripes stand beside its green ones)')
for s in sorted(rows):
    e = rows[s]
    a, x, y, sh = (np.array([q[k] for q in e]) for k in ('angle', 'x', 'y', 'shift'))
    nx, ny = np.cos(a), np.sin(a)
    for j, name in ((0, 'red'), (1, 'blue')):
        A = np.stack([x * nx + y * ny, nx, ny, np.ones_like(nx)], 1)
        k = np.abs(sh[:, j]) < 1.5
        for _ in range(4):
            q = np.linalg.lstsq(A[k], sh[k, j], rcond=None)[0]
            res = sh[:, j] - A @ q
            k = np.abs(res) < 4 * np.median(np.abs(res[k])) + 1e-3
        print(f'{s:>10} {name:<5} {q[0] * 1e4:+6.2f} parts, {q[0] * half:+.2f} photosites at the corner; right {q[1]:+.2f}, down {q[2]:+.2f}, bright edge {q[3]:+.3f}; what is left {1.48 * np.median(np.abs(res[k])):.3f}')
print()
print('Best focus, COMPUTED from the table: width^2 = least + k x (step - best step)^2 through steps 10 to 13, ring by ring.  "least" is root(least), the blur between the steps, and holds')
print('the softness of the picture ON the monitor, about 1.2 to 1.3 photosites, the same for all colours (see grid.txt: the lens itself is at about 0.4 in the middle, so of the 1.3 there nearly all is the picture on the monitor).')
print('ring             ' + ''.join(c.center(42) for c in ('red', 'green', 'blue')))
for lo, hi in RING:
    line = f'{lo:.2f} to {min(hi, 1):.2f}  '
    for p in range(3):
        S, V = [], []
        for s in (10, 11, 12, 13):
            e = [x for x in rows.get(s, []) if lo <= x['r'] < hi]
            if len(e) >= 8:
                S.append(s); V.append(np.median([x['sig'][p] ** 2 - 1 / 12 for x in e]))
        if len(S) == 4:
            a, b, c = np.polyfit(S, V, 2)
            line += f'best step {-b / 2 / a:.2f}, least {np.sqrt(max(0, c - b * b / 4 / a)):.2f}, k {a:.1f}'.center(42)
    print(line)
print('one focus step makes a blur of root(k), about 1.6.  Red and blue have their best focus about 0.1 of a step beside green\'s: that adds a blur of only 0.2 to them where green is sharp.')
