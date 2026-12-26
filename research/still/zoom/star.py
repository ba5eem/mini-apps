#!/usr/bin/env python3
"""How fine a detail does a real photo still show, in its own pixels?  Read off the star of spokes in the middle of a printed test chart.
MEASURED on photos others published.

    python3 -I star.py OUT.jsonl photo.jpg [photo.jpg ...]

A star of black and white spokes gets finer towards its middle: at the distance r from the middle, N spokes make a wave of
N / (2 pi r) cycles a pixel.  For each ring of pixels round the middle, the wave of N cycles is fitted to the pixels themselves (their
light, sRGB curve undone; nothing is resampled), and its size is compared with its size far out, where the spokes are many pixels wide.
That is how much contrast the whole chain keeps at that fineness: lens, sensor, filling in of colours, the phone's sharpening, saving.
  f50, f10   the fineness, in cycles a pixel of the file, at which half and a tenth of the contrast is left.  0.5 is the most a file can hold
  peak       the most contrast kept at any fineness, over what is kept far out.  Above 1 means the phone sharpened
  x 4032 / FULL  turns both into cycles a pixel of a 12-megapixel photo of the same view (FULL: width of the whole photo, 4032 or 5712)
Only the part of the star that nothing covers is used: the chart has a block printed over one quarter of it.
The middle is found from the spokes' own edges: every edge of a spoke points at it.
White is cut off at the top in several of these photos and black at nothing, so "far out" is a little too low and the numbers
a little too kind.  The same holds for every photo, so they can be compared with each other.
"""
import hashlib, json, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None


def light_of(path):
    v = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return lin @ np.array([.2126, .7152, .0722], np.float32)


def middle(L):
    """-> (x, y) where the spokes meet.  First by votes: each edge pixel votes for the line it lies on.  Then by least squares."""
    H, W = L.shape
    gx, gy = ndi.gaussian_filter(L, 1.5, order=(0, 1)), ndi.gaussian_filter(L, 1.5, order=(1, 0))
    mag = np.hypot(gx, gy)
    box = np.zeros_like(mag, bool); box[H // 4:3 * H // 4, W // 4:3 * W // 4] = True
    ys, xs = np.nonzero((mag > np.percentile(mag[box], 97)) & box)
    pick = np.random.default_rng(1).choice(len(ys), min(len(ys), 60000), replace=False)
    ys, xs = ys[pick], xs[pick]
    nx, ny = gx[ys, xs] / mag[ys, xs], gy[ys, xs] / mag[ys, xs]            # across the edge; the edge itself runs along (-ny, nx)
    acc = np.zeros((H // 4 + 1, W // 4 + 1), np.float32)
    for t in range(-500, 501, 3):
        if abs(t) < 30:
            continue
        u, v = xs - ny * t, ys + nx * t
        ok = (u >= 0) & (u < W) & (v >= 0) & (v < H)
        np.add.at(acc, ((v[ok] / 4).astype(int), (u[ok] / 4).astype(int)), 1)
    acc = ndi.gaussian_filter(acc, 1.5)
    cy, cx = np.unravel_index(acc.argmax(), acc.shape)
    c = np.array([cx * 4 + 2.0, cy * 4 + 2.0])
    for reach in (6.0, 3.0, 1.5, 1.0, 1.0):                                # edges whose line passes this near the middle so far
        d = np.hypot(xs - c[0], ys - c[1])
        miss = (c[0] - xs) * nx + (c[1] - ys) * ny
        use = (d > 40) & (d < 260) & (np.abs(miss) < reach)
        A = np.stack([nx[use], ny[use]], 1)
        c = np.linalg.lstsq(A, (xs[use] * nx[use] + ys[use] * ny[use]), rcond=None)[0]
    return float(c[0]), float(c[1]), int(use.sum())


def wave(L, c, N, r0, r1, arc=None):
    """Size of the wave of N cycles round c in the ring r0..r1, fitted to the pixels.  arc: (angles in degrees) -> True where the star is free."""
    x0, x1, y0, y1 = int(c[0] - r1 - 2), int(c[0] + r1 + 3), int(c[1] - r1 - 2), int(c[1] + r1 + 3)
    Y, X = np.mgrid[y0:y1, x0:x1]
    r, th = np.hypot(X - c[0], Y - c[1]), np.arctan2(Y - c[1], X - c[0])
    m = (r >= r0) & (r < r1)
    if arc is not None:
        m &= arc(np.degrees(th) % 360)
    if m.sum() < 12:
        return np.nan, 0.0
    v, th = L[y0:y1, x0:x1][m].astype(np.float64), th[m]
    A = np.stack([np.ones_like(th), np.cos(N * th), np.sin(N * th)], 1)
    k, res = np.linalg.lstsq(A, v, rcond=None)[:2]
    return float(np.hypot(k[1], k[2])), float(k[0])


def measure(path):
    L = light_of(path)
    cx, cy, n = middle(L)
    c = (cx, cy)
    # How many spokes: the wave that is biggest on a ring well out.  Then which parts of the star are free, in 24 slices.
    best = max(range(12, 90), key=lambda N: wave(L, c, N, 110, 130)[0])
    N = best
    free = np.zeros(24, bool)
    amp = np.array([wave(L, c, N, 70, 130, lambda a, i=i: (a >= 15 * i) & (a < 15 * i + 15))[0] for i in range(24)])
    good = amp > 0.7 * np.nanmedian(np.sort(amp)[12:])
    for i in range(24):                                                    # a free slice has free neighbours
        free[i] = good[i] and good[i - 1] and good[(i + 1) % 24]
    arc = lambda a: free[(a // 15).astype(int) % 24]
    far = np.median([wave(L, c, N, r, r + 6, arc)[0] for r in range(110, 200, 6) if np.isfinite(wave(L, c, N, r, r + 6, arc)[0])])
    rows = []
    r = 4.0
    while r < 110:
        step = max(1.0, r * 0.06)
        a, mean = wave(L, c, N, r, r + step, arc)
        rm = r + step / 2
        rows.append((N / (2 * np.pi * rm), a / far, rm))
        r += step
    f, s = np.array([q[0] for q in rows]), np.array([q[1] for q in rows])
    order = np.argsort(f); f, s = f[order], s[order]
    ok = f < 0.5

    def falls_to(level):                                                   # the finest wave that still keeps this much, going outwards from the middle
        for i in range(len(f) - 1, 0, -1):
            if f[i] <= 0.5 and s[i] >= level:
                if i + 1 < len(f) and s[i + 1] < level:
                    return float(f[i] + (f[i + 1] - f[i]) * (s[i] - level) / (s[i] - s[i + 1]))
                return float(f[i])
        return None
    at = lambda q: float(np.interp(q, f, s))
    return dict(middle=[round(cx, 2), round(cy, 2)], edge_pixels=n, spokes=N, free_slices=int(free.sum()), far=round(float(far), 4), f50=falls_to(0.5), f10=falls_to(0.1),
                peak=round(float(s[ok].max()), 3), peak_at=round(float(f[ok][s[ok].argmax()]), 3),
                kept={str(q): round(at(q), 3) for q in (.05, .1, .15, .2, .25, .3, .35, .4, .45, .5)}, beyond={str(q): round(at(q), 3) for q in (.55, .6, .7)})


def main():
    out, photos = sys.argv[1], sys.argv[2:]
    for p in photos:
        raw = open(p, 'rb').read()
        im = Image.open(p)
        r = measure(p)
        line = dict(id=hashlib.sha256(raw).hexdigest()[:12], model=im.getexif().get(272), size=list(im.size), **r)
        open(out, 'a').write(json.dumps(line) + '\n')
        print(line['model'], line['size'], 'spokes', r['spokes'], 'free', r['free_slices'], 'f50', r['f50'] and round(r['f50'], 3), 'f10', r['f10'] and round(r['f10'], 3), 'peak', r['peak'], 'at', r['peak_at'], r['kept'], flush=True)


if __name__ == '__main__':
    main()
