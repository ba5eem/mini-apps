#!/usr/bin/env python3
"""How sharp are the sharpest straight edges in a photo?  For photos where nobody knows what was in front of the lens.

    python3 -I edges.py photo.dng|photo.heic|photo.jpg [...]

Looks through the photo for places with one straight, strong edge between two even areas, and fits a line and a
Gaussian blur to the pixels there (the same idea as the slanted edge of ISO 12233).  A raw photo is measured on its
green photosites as they are, nothing filled in; any other photo on its green channel with the sRGB curve undone.
Sigma is in the photo's own pixels and holds everything: lens, focus, shake, the photosite's own width and, in a
processed photo, filling in the colours.  In a processed photo sharpening is fitted too, in the form pretend.py uses
(add some of the photo minus its own blur by 1.2 pixels), so sigma is what was there before sharpening.  "over" is how
far the photo overshoots beside the edge, as a share of the step: what sharpening leaves behind.

The edge itself may be soft or out of focus, so only the sharp end of the list says something about the camera.
--test makes edges of known blur first and measures them (computed).
"""
import sys, warnings
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
from scipy.special import ndtr
N = 40


def load(path):
    """(light, which pixels count)"""
    if path.lower().endswith('.dng'):
        import rawpy
        with rawpy.imread(path) as r:
            if r.raw_image.ndim == 3:                                   # ProRAW: colours already filled in, still light
                v = r.raw_image_visible[:, :, 1].astype(np.float32) / r.white_level
                return v, np.ones(v.shape, bool)
            v = (r.raw_image_visible.astype(np.float32) - r.black_level_per_channel[0]) / (r.white_level - r.black_level_per_channel[0])
            c = r.raw_colors_visible
            return v, (c == 1) | (c == 3)
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    if path.lower().endswith(('.heic', '.heif')):
        import pillow_heif
        pillow_heif.register_heif_opener()
    v = np.asarray(Image.open(path).convert('RGB'))[:, :, 1].astype(np.float32) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).astype(np.float32), None


yy, xx = np.mgrid[0:N, 0:N] - (N - 1) / 2


def one(t, ok, sharpened=False):
    """Fits one edge.  Returns (sigma, step, misfit, overshoot, angle, slope beside it, sharpening) or None."""
    s = ndi.gaussian_filter(t, 1.5)
    gy, gx = np.gradient(s)
    J = np.array([[(gx * gx).sum(), (gx * gy).sum()], [(gx * gy).sum(), (gy * gy).sum()]])
    w, V = np.linalg.eigh(J)
    if w[1] <= 0 or w[0] / w[1] > 0.02:
        return None
    th = np.arctan2(V[1, 1], V[0, 1])
    d = xx * np.cos(th) + yy * np.sin(th)
    g = np.hypot(gx, gy) ** 2
    d0 = (g * d).sum() / g.sum()
    if abs(d0) > 6:
        return None
    D = d - d0
    lo, hi = np.median(t[ok & (D < -5) & (D > -11)]), np.median(t[ok & (D > 5) & (D < 11)])
    if abs(hi - lo) < 0.05 or min(hi, lo) < 0 or max(hi, lo) > .93 or abs(hi - lo) < .25 * max(hi, lo):
        return None
    use = ok & (np.abs(D) < 11)
    x, y, v = xx[use], yy[use], t[use]

    def model(q):
        e = x * np.cos(q[0]) + y * np.sin(q[0]) - q[1]
        a = max(.05, abs(q[4]))
        up = ndtr(e / a)
        if sharpened:
            up = (1 + abs(q[7])) * up - abs(q[7]) * ndtr(e / np.sqrt(a * a + 1.44))
        return q[2] + q[3] * up + (q[5] * np.minimum(e, 0) + q[6] * np.maximum(e, 0)) * .01
    q = least_squares(lambda q: model(q) - v, [th, d0, lo, hi - lo, 1.0, 0, 0] + ([.6] if sharpened else []), loss='soft_l1', f_scale=.02).x
    e = x * np.cos(q[0]) + y * np.sin(q[0]) - q[1]
    r = (v - model(q)) / q[3]
    b = np.round(e * 2).astype(int)
    prof = {k: v[b == k].mean() for k in range(-12, 13) if (b == k).sum() > 5}
    n = np.array([(prof[k] - q[2]) / q[3] for k in sorted(prof)])
    ks = np.array(sorted(prof)) / 2
    if not len(n): return None
    flat = max(abs(q[5]), abs(q[6])) * .01 * 10 / abs(q[3])
    side = [n[(ks > a) & (ks <= c)].mean() if ((ks > a) & (ks <= c)).any() else 0 for a, c in ((4.5, 7), (-7, -4.5))]
    over = max(n.max() - max(1, side[0]), min(0, side[1]) - n.min())
    return abs(q[4]), abs(q[3]), float(np.sqrt((r ** 2).mean())), float(over), np.rad2deg(q[0]) % 90, flat, abs(q[7]) if sharpened else 0.


def find(path, step=20):
    v, ok = load(path)
    return find_in(v, ok, step, not path.lower().endswith('.dng'))


def find_in(v, ok, step=20, sharpened=False):
    H, W = v.shape
    ok = np.ones(v.shape, bool) if ok is None else ok
    f = np.where(ok, v, 0)
    if not ok.all():                                                   # only to look for edges; the fit uses the photosites
        k = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32)
        f = ndi.convolve(f, k) / ndi.convolve(ok.astype(np.float32), k)
    s = ndi.gaussian_filter(f, 1.5)
    g = np.hypot(ndi.sobel(s, 0), ndi.sobel(s, 1)) / 8
    out = []
    for y in range(0, H - N, step):
        for x in range(0, W - N, step):
            c = g[y + 12:y + N - 12, x + 12:x + N - 12]
            if c.max() < 0.012:
                continue
            t, o = f[y:y + N, x:x + N], ok[y:y + N, x:x + N]
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                r = one(t, o, sharpened)
            if r and r[0] < 5 and r[2] < .05 and r[5] < .35 and 1.5 < r[4] < 88.5 and abs(r[4] - 45) > 1:
                rad = np.hypot(y + N / 2 - H / 2, x + N / 2 - W / 2) / (np.hypot(H, W) / 2)
                out.append((*r[:6], rad, y, x, r[6]))
    return np.array(out)


def tell(name, r):
    line = f'{name:<34}'
    if len(r) < 5:
        print(line + f' {len(r)} edges only', flush=True); return
    for n, a, b in (('middle', 0, .4), ('between', .4, .7), ('corner', .7, 1.1)):
        z = r[(r[:, 6] >= a) & (r[:, 6] < b)]
        line += f' {n}: ' + (f'sharpest tenth {np.percentile(z[:, 0], 10):.2f}, quarter {np.percentile(z[:, 0], 25):.2f}, half {np.median(z[:, 0]):.2f} ({len(z)})' if len(z) > 4 else '-')
    z = r[r[:, 0] <= np.percentile(r[:, 0], 25)]
    print(line + f' | overshoot {np.median(z[:, 3]) * 100:.0f}%, sharpening {np.median(z[:, 9]):.1f}', flush=True)


def test():
    print('COMPUTED: made-up edges (photosites one pixel wide, 1% noise), blur put in and total sigma measured, which should be sqrt(blur^2 + 1/12)')
    rng = np.random.default_rng(1)
    for blur in (0.5, 0.7, 1.0, 1.5, 2.5, 3.5):
        s = np.hypot(blur, 12 ** -.5)
        v = np.full((800, 800), .2, np.float32)
        Y, X = np.mgrid[0:800, 0:800]
        for i in range(8):
            for j in range(8):
                a = np.deg2rad(5 + 10 * i + 1.3 * j)
                y, x = Y[i * 100:i * 100 + 100, j * 100:j * 100 + 100] - i * 100 - 50, X[i * 100:i * 100 + 100, j * 100:j * 100 + 100] - j * 100 - 50
                v[i * 100:i * 100 + 100, j * 100:j * 100 + 100] = .2 + .4 * ndtr((x * np.cos(a) + y * np.sin(a)) / s)
        v += rng.normal(0, .006, v.shape)
        cfa = (Y + X) % 2 == 1
        for name, o in (('green photosites', cfa), ('every pixel', None)):
            r = find_in(v.astype(np.float32), o)
            print(f'  blur {blur}  should be {s:.2f}  {name}: {np.median(r[:, 0]):.2f} ({np.percentile(r[:, 0], 10):.2f}-{np.percentile(r[:, 0], 90):.2f}, {len(r)} edges)', flush=True)


if __name__ == '__main__':
    if '--test' in sys.argv:
        test()
    for p in [a for a in sys.argv[1:] if a != '--test']:
        tell(p.split('/')[-1], find(p))
