#!/usr/bin/env python3
"""Close-ups of thin straight trunks from about 10 cm (SapBark-64, iPhone 16 Pro Max, the 0.5x lens cut to 24 mm).  A trunk is round, but a line along it lies flat before the camera, from the middle of the
photo to its edge.  Does the bark's grain get softer along that line, and only in the direction outwards, as a bowl-shaped focus would make it?  MEASURED.

    python3 -I bark.py OUT.jsonl PHOTO [...]        python3 -I bark.py --table OUT.jsonl

The trunk is what is darker than the paper behind it.  Tiles of 128 x 128 that lie wholly on it: how far a tile may be moved, along the photo's long side (trunks run that way) and at right angles to it,
until it is alike only to .4 (its "grain length").  Bark has a direction of its own, so each photo is held against its own middle.  Extra sigma: sqrt(length^2 - middle^2) / 1.914, right for bells.
"""
import hashlib, json, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
T = 128
RINGS = (0, 10, 16, 21, 26, 31, 37)


def lengths(q, w, C):
    P = np.abs(np.fft.fft2((q - q.mean()) * w)) ** 2
    out = []
    for a in (1, 0):                                                                  # moved down, moved sideways
        z = C @ P.sum(a) / P.sum()
        i = np.argmax(z < .4)
        out.append(float(i - 1 + (z[i - 1] - .4) / (z[i - 1] - z[i])) if i else 60.)
    return out, float(np.sqrt(P.mean()) / T)


def measure(path):
    im = Image.open(path); e = im._getexif() or {}
    v = np.asarray(im.convert('RGB')).astype(np.float32) / 255 @ np.array([.25, .6, .15], np.float32)
    H, W = v.shape
    F = float(e.get(41989) or 24) / 34.615 * max(H, W)
    q = v - ndi.gaussian_filter(v, 12)
    w = np.outer(np.hanning(T), np.hanning(T)); f = np.fft.fftfreq(T); C = np.cos(2 * np.pi * np.arange(60)[:, None] * f[None])
    slow = ndi.gaussian_filter(v, 20)
    on = ndi.binary_erosion(slow < .5 * (np.percentile(slow, 80) + np.percentile(slow, 2)), iterations=12)
    along, rows = 1, []
    for y in range(0, H - T + 1, T // 2):
        for x in range(0, W - T + 1, T // 2):
            if not on[y:y + T, x:x + T].all() or abs(y + T / 2 - H / 2) > .5 * abs(x + T / 2 - W / 2) + 300:
                continue
            (ld, ls), st = lengths(q[y:y + T, x:x + T], w, C)
            d = np.degrees(np.arctan(np.hypot(y + T / 2 - H / 2, x + T / 2 - W / 2) / F))
            rows.append([round(float(d), 1), round(ls, 2), round(ld, 2), round(st, 4)])
    return dict(model=e.get(272), focal=float(e.get(37386) or 0), mm35=e.get(41989), size=[W, H], along=along, rows=rows)


def table(path):
    L = [json.loads(l) for l in open(path)]
    print(f'{len(L)} photos: ' + ', '.join(sorted({str((l["model"], round(l["focal"], 2), l["mm35"])) for l in L})))
    print('  degrees | photos | extra sigma outwards, across: median over the photos (half of them lie between) | strength of the grain, share of the middle')
    for a, b in zip(RINGS[:-1], RINGS[1:]):
        ex = []
        for l in L:
            r = np.array(l['rows']).reshape(-1, 4); m, q = r[r[:, 0] < RINGS[1]], r[(r[:, 0] >= a) & (r[:, 0] < b)]
            if len(q) < 3 or len(m) < 3:
                continue
            c, k = np.median(m, 0), np.median(q, 0)
            ex.append([(k[i] ** 2 - c[i] ** 2) / 1.914 ** 2 for i in (1, 2)] + [k[3] / c[3]])
        if len(ex) < 3:
            continue
        ex = np.array(ex); s = np.sign(ex[:, :2]) * np.sqrt(abs(ex[:, :2]))
        p = np.percentile(s, [25, 50, 75], 0)
        print(f'  {a:2d} to {b:2d} | {len(ex):3d} | {p[1, 0]:5.2f} ({p[0, 0]:5.2f} to {p[2, 0]:5.2f})   {p[1, 1]:5.2f} ({p[0, 1]:5.2f} to {p[2, 1]:5.2f}) | {np.median(ex[:, 2]):.2f}')


if __name__ == '__main__':
    if sys.argv[1] == '--table':
        table(sys.argv[2])
    else:
        for p in sys.argv[2:]:
            r = dict(id=hashlib.sha256(open(p, 'rb').read()).hexdigest()[:12], **measure(p))
            open(sys.argv[1], 'a').write(json.dumps(r) + '\n')
