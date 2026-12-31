#!/usr/bin/env python3
"""Real close-ups measured again, one edge at a time: how soft, and how far the red and blue pictures lie from the green one.  MEASURED.

    python3 -I sides.py photo [photo ...]

The edges are found by ../../real2x/edges.py (its search only).  The rest is done another way than there: each edge is laid out along
one line, red, green and blue apart, the middle of the climb is found, and the softness is read from the slope at the middle against
the height of the step: a Gaussian of the same slope.  Photosite and the phone's sharpening are in it.  "shift" is how much further
from the middle of the photo red (or blue) lies than green, for edges that run across the way to the middle.  Photos are named by the first
12 letters of their SHA-256; none is kept.
"""
import hashlib, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'real2x'))
import numpy as np                                                 # noqa: E402
import edges                                                       # noqa: E402
from facts import facts                                            # noqa: E402
from PIL import Image                                              # noqa: E402


def profile(v, d):
    """Mean over bins a quarter pixel wide -> where the climb is half way, and the sigma of a Gaussian step with its slope there."""
    at = np.arange(-8, 8.01, .25)
    b = np.round((d + 8) / .25).astype(int)
    ok = (b >= 0) & (b < len(at))
    n = np.bincount(b[ok], minlength=len(at))
    p = np.bincount(b[ok], v[ok], len(at)) / np.maximum(n, 1)
    if (n[8:-8] < 3).any():
        return None
    p = np.convolve(np.pad(p, 1, 'edge'), [.25, .5, .25], 'valid')              # adds a sigma of 0.18, taken off below
    lo, hi = np.median(p[2:14]), np.median(p[-14:-2])
    if hi - lo < .04:
        return None
    e = (p - lo) / (hi - lo)
    up = np.flatnonzero((e[20:-20] < .5) & (e[21:-19] >= .5))
    if len(up) != 1:
        return None
    i = up[0] + 20
    where = at[i] + .25 * (.5 - e[i]) / (e[i + 1] - e[i])
    slope = np.polyfit(at[i - 1:i + 3], e[i - 1:i + 3], 1)[0]
    return where, np.sqrt(max(1 / (slope * np.sqrt(2 * np.pi)) ** 2 - .18 ** 2 - .25 ** 2 / 12, 0.01))


rows = []
for path in sys.argv[1:]:
    raw = open(path, 'rb').read()
    f = facts(raw[:4_000_000])
    light, _, _, clip = edges.load(path)
    H, W = light.shape
    im = Image.open(path)
    v = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    rgb = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
    ys, xs, an = edges.candidates(light, 1500, False)
    fpx, k = f['focal35'] / 34.615 * max(W, H), 0
    for y, x, a in zip(ys, xs, an):
        if not edges.one(light, None, y, x, a, clip):
            continue
        h = edges.HALF
        Y, X = np.mgrid[-h:h + 1, -h:h + 1]
        n = np.array([np.cos(a), np.sin(a)])
        out = np.array([x - W / 2, y - H / 2])
        r = np.hypot(*out)
        if n @ out < 0:
            n = -n                                                             # d grows away from the middle of the photo
        d = X * n[0] + Y * n[1]
        cut = rgb[y - h:y + h + 1, x - h:x + h + 1]
        up = np.sign(np.sum((cut[:, :, 1] - cut[:, :, 1].mean()) * d))
        got = [profile(up * cut[:, :, c].ravel(), (d).ravel()) for c in range(3)]
        if got[1] is None:
            continue
        across = n @ out / max(r, 1)
        rows.append([np.degrees(np.arctan(r / fpx)), across, got[1][1]] + [z for c in (0, 2) for z in ((got[c][0] - got[1][0], got[c][1]) if got[c] else (np.nan, np.nan))])
        k += 1
    print(hashlib.sha256(raw).hexdigest()[:12], f['model'], round(f['focal'], 2), 'mm,', f['focal35'], 'mm in film terms, ISO', f.get('iso'), f'{W} x {H}, {k} edges', flush=True)
R = np.array(rows)
print('\nangle from the middle   edges | softness (sigma, px, sharpening and photosite in it): sharpest tenth, half | red against green, blue against green, same edges, half | shift outwards of red, of blue (px; middle one, and a typical size)')
for a, b in ((0, 12), (12, 20), (20, 28), (28, 36), (36, 42)):
    s = R[(R[:, 0] >= a) & (R[:, 0] < b)]
    if len(s) < 6:
        continue
    t = s[np.abs(s[:, 1]) > .5]
    sh = lambda c: (lambda q: f'{np.median(q):+.2f} ({np.median(np.abs(q)):.2f})' if len(q) > 4 else '-')(t[:, c][np.isfinite(t[:, c])] / np.abs(t[:, 1][np.isfinite(t[:, c])]))
    print(f'   {a:2d} to {b:2d} degrees   {len(s):4d}   |   {np.percentile(s[:, 2], 10):.2f}  {np.median(s[:, 2]):.2f}   |   {np.nanmedian(s[:, 4] / s[:, 2]):.2f}  {np.nanmedian(s[:, 6] / s[:, 2]):.2f}   |   {sh(3)}   {sh(5)}')
