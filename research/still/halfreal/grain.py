#!/usr/bin/env python3
"""A flat, evenly printed thing close before the lens (a memory card's label): its print has a fine grain that is the same everywhere and has no direction.  How long is the grain outwards and across, by the
angle off the axis?  As in bark.py, but the thing is flat and two halves of it can be held against each other.  MEASURED, from one photo; with check=... half real.

    python3 -I grain.py PHOTO FOCAL OUT.jsonl NAME box=y0,y1,x0,x1 low=.. high=.. [scale=1] [check=OUT,ACROSS]

FOCAL: focal length in pixels of this file.  box: shares of the photo.  low, high: a tile counts if its smooth brightness (numbers of the file, 0 to 1) stays between them.  scale: what the sigmas are multiplied
with, so that they are in pixels of the whole 12-megapixel photo.  check=1.5,0: the innermost tiles are smeared with known bells (pixels of the file; "outwards" is then to the right) and measured again.
Extra sigma against the innermost ring: sqrt(length^2 - middle^2) / 1.914, as in bark.py; right for bells and for grain finer than the smear.
"""
import json, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
T, RING = 160, 3.
LAG = np.arange(40)


def fall(A):
    i = np.argmax(A < .4)
    return float(i - 1 + (A[i - 1] - .4) / (A[i - 1] - A[i])) if i else 40.


def main(path, focal, out, name, box, low, high, scale=1., check=None):
    v = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255 @ np.array([.25, .6, .15], np.float32)
    H, W = v.shape; focal = float(focal); b = [float(q) for q in box.split(',')]; low, high, scale = float(low), float(high), float(scale)
    slow = ndi.gaussian_filter(v, 14); q = v - slow
    w = np.outer(np.hanning(T), np.hanning(T)); fy, fx = np.meshgrid(np.fft.fftfreq(T), np.fft.fftfreq(T), indexing='ij')
    ring = {}
    along = lambda P, g: np.cos(2 * np.pi * LAG[:, None] * g.ravel()[None]) @ P.ravel() / P.sum()
    for y in range(int(b[0] * H), int(b[1] * H) - T + 1, T // 2):
        for x in range(int(b[2] * W), int(b[3] * W) - T + 1, T // 2):
            s = slow[y:y + T, x:x + T]
            if s.min() < low or s.max() > high:
                continue
            dy, dx = y + T / 2 - H / 2, x + T / 2 - W / 2; r = np.hypot(dy, dx); a = np.degrees(np.arctan(r / focal)); u = (dy / r, dx / r)
            P = np.abs(np.fft.fft2(q[y:y + T, x:x + T] * w)) ** 2
            ring.setdefault(int(a // RING), []).append((a, along(P, fy * u[0] + fx * u[1]), along(P, -fy * u[1] + fx * u[0]), np.sqrt(P.sum()) / T / T * 2.6, y, x))
    rows, first = [], None
    ks = [k for k in sorted(ring) if len(ring[k]) >= 6]
    ext = lambda a, c: float(np.sign(a - c) * np.sqrt(abs(a * a - c * c)) / 1.914 * scale)
    for k in ks:
        e = ring[k]; L = [fall(np.mean([t[i] for t in e], 0)) for i in (1, 2)]
        first = first or L
        rows.append([round(float(np.mean([t[0] for t in e])), 1), len(e), round(ext(L[0], first[0]), 2), round(ext(L[1], first[1]), 2), round(float(np.mean([t[3] for t in e])), 4)])
    line = dict(name=name, focal=focal, box=b, scale=scale, middle_grain=[round(l, 2) for l in first], rows=rows)
    print(name, 'grain of the middle', line['middle_grain'], '\n  degrees, tiles, extra sigma outwards, across, strength'); [print('  ', *r) for r in rows]
    if check:
        so, sa = [float(t) for t in check.split(',')]; A = []
        for t in ring[ks[0]]:
            c = ndi.gaussian_filter(v[t[4] - 40:t[4] + T + 40, t[5] - 40:t[5] + T + 40], (sa, so), mode='nearest'); c = (c - ndi.gaussian_filter(c, 14))[40:-40, 40:-40]
            P = np.abs(np.fft.fft2(c * w)) ** 2; A.append((along(P, fx), along(P, fy)))
        L = [fall(np.mean([a[i] for a in A], 0)) for i in (0, 1)]
        line['check'] = dict(put_in=[so * scale, sa * scale], got=[round(ext(L[0], np.mean(first)), 2), round(ext(L[1], np.mean(first)), 2)])
        print('  check (half real):', line['check'])
    open(out, 'a').write(json.dumps(line) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:5], **dict(t.split('=') for t in sys.argv[5:]))
