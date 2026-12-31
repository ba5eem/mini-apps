#!/usr/bin/env python3
"""How soft is a photo?  Measures it from the photo's own straight edges.

    python3 -I edges.py photo.heic [more photos ...] [--json out.jsonl] [--centre] [--keep 400]

Finds places where a straight edge runs between two flat areas, a little off the pixel grid, and fits a blurred
step to each one.  From an ordinary photo (.heic .jpg .png) it uses the light of the picture, with the sRGB curve
undone.  From a raw photo with a colour at each photosite it uses the green photosites alone, just where they are,
so nothing has been filled in, sharpened or smoothed.  From a ProRAW file (colours already filled in) it uses green.

For each edge it gives
  width    how fast the edge rises: the distance from a quarter to three quarters of the way up, divided by 1.349.
           For a plain Gaussian blur that is its sigma.  Sharpening makes it smaller.
  sigma    the sigma of the blur if the picture was blurred and then sharpened with an unsharp mask of radius 1.2.
Both are in pixels of the file, the photosite's own width included.  pretend.py keeps that width (a box one pixel
wide, sigma 0.289) apart from its --blur, so for a raw photo  blur = sqrt(sigma^2 - 1/12).

What counts for a photo is its sharpest edges: most edges in the world are soft or out of focus.  So the script
gives the 10th percentile, the 25th and the middle one.  known-blur.py says how good that is on pretend photos.
"""
import argparse, json, os, sys
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
from scipy.special import ndtr

HALF = 12                                   # half the side of the patch round an edge, in pixels
REACH = 9.0                                 # how far from the edge the fit looks
RADIUS = 1.2                                # radius of the sharpening the fit allows for, as in pretend.py


def load(path):
    """-> light (rows, columns) from 0 to about 1, mask of the pixels to use, kind, brightest value that is not burnt out"""
    ext = os.path.splitext(path)[1].lower()
    if ext == '.dng':
        import rawpy
        with rawpy.imread(path) as r:
            if r.raw_type == rawpy.RawType.Flat and r.raw_image_visible is not None and r.raw_image_visible.ndim == 2 and r.num_colors == 3 and r.raw_pattern is not None:
                a = r.raw_image_visible.astype(np.float32)
                black = float(np.mean(r.black_level_per_channel)); white = float(r.white_level)
                col = r.raw_colors_visible
                green = (col == 1) | (col == 3)
                return (a - black) / (white - black), green, 'raw', 0.93
            rgb = r.postprocess(gamma=(1, 1), no_auto_bright=True, output_bps=16, use_camera_wb=True, output_color=rawpy.ColorSpace.raw, user_flip=0)
            g = rgb[:, :, 1].astype(np.float32) / 65535
            top = float(np.percentile(g, 99.5)); g = g / max(top, 1e-3)
            return g, None, 'proraw', 0.95
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    if ext in ('.heic', '.heif'):
        import pillow_heif
        pillow_heif.register_heif_opener()
    v = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return lin @ np.array([.2126, .7152, .0722], np.float32), None, 'processed', 0.95


def filled(light, mask):
    """A smooth full picture to look for edges in: for raw, each gap is filled from its green neighbours."""
    if mask is None:
        return light
    k = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32)
    return ndi.convolve(np.where(mask, light, 0), k, mode='mirror') / ndi.convolve(mask.astype(np.float32), k, mode='mirror')


def candidates(pic, keep, centre):
    """Middles of patches where all the slope points one way, steepest first, at most one to a patch."""
    s = 1.2
    gx, gy = ndi.gaussian_filter(pic, s, order=(0, 1)), ndi.gaussian_filter(pic, s, order=(1, 0))
    w = 2 * HALF + 1
    xx, yy, xy = [ndi.uniform_filter(a, w) for a in (gx * gx, gy * gy, gx * gy)]
    tr = xx + yy
    coherent = np.sqrt((xx - yy) ** 2 + 4 * xy ** 2) / (tr + 1e-12)
    mag = np.hypot(gx, gy)
    H, W = pic.shape
    score = np.where(coherent > 0.94, mag, 0)
    m = HALF + 4
    score[:m] = 0; score[-m:] = 0; score[:, :m] = 0; score[:, -m:] = 0
    if centre:
        y, x = np.ogrid[:H, :W]
        score[np.hypot(y - H / 2, x - W / 2) > 0.5 * min(H, W)] = 0
    # One best place in each block of 24, then take them evenly from the photo's steepest ones.
    B = 24
    hh, ww = H // B, W // B
    t = score[:hh * B, :ww * B].reshape(hh, B, ww, B).transpose(0, 2, 1, 3).reshape(hh, ww, B * B)
    at, best = t.argmax(-1), t.max(-1)
    order = np.argsort(-best.ravel())[:keep]
    order = order[best.ravel()[order] > 0]
    r, c = np.unravel_index(order, (hh, ww))
    a = at[r, c]
    ang = 0.5 * np.arctan2(2 * xy, xx - yy)
    ys, xs = r * B + a // B, c * B + a % B
    return ys, xs, ang[ys, xs]


def curve(p, x, sharpened=True):
    x0, lo, hi, sig, k = p
    u = x - x0
    e = ndtr(u / sig)
    if sharpened:
        e = (1 + k) * e - k * ndtr(u / np.hypot(sig, RADIUS))
    return lo + (hi - lo) * e


def one(light, mask, y, x, ang, clip, noise_ok=0.12):
    """Fits one edge.  None if it is not a clean edge between two flat areas."""
    Y, X = np.mgrid[y - HALF:y + HALF + 1, x - HALF:x + HALF + 1]
    v = light[y - HALF:y + HALF + 1, x - HALF:x + HALF + 1].ravel().astype(np.float64)
    X, Y = (X - x).ravel().astype(float), (Y - y).ravel().astype(float)
    if mask is not None:
        m = mask[y - HALF:y + HALF + 1, x - HALF:x + HALF + 1].ravel()
        v, X, Y = v[m], X[m], Y[m]
    # Keep off the grid's own directions: within 2 degrees of level, upright or 45 the samples pile up.
    deg = np.degrees(ang) % 90
    if min(deg, 90 - deg) < 2.0 or abs(deg - 45) < 2.0:
        return None
    n, b, off = ang, 0.0, 0.0
    lo, hi = np.percentile(v, 5), np.percentile(v, 95)
    if hi - lo < 0.06 or hi > clip or lo < 0.002:
        return None

    def place(q):
        c, s = np.cos(q[0]), np.sin(q[0])
        d, t = X * c + Y * s, -X * s + Y * c
        return d - q[1] - q[2] * t * t, t                                # q[2]: a slight bend

    # Where the edge lies: angle, offset, bend and blur together, all samples at once.
    side = np.sign(np.sum((v - v.mean()) * (X * np.cos(n) + Y * np.sin(n))))
    if side < 0:
        n = n + np.pi

    def miss(q):
        d, _ = place(q)
        w = np.abs(d) < REACH
        return np.where(w, q[3] + (q[4] - q[3]) * ndtr(d / abs(q[5])) - v, 0) / (hi - lo)
    r = least_squares(miss, [n, 0.0, 0.0, lo, hi, 1.0], x_scale=[.01, .3, .002, .05, .05, .3], loss='soft_l1', f_scale=0.05, max_nfev=40)
    q = r.x
    if abs(q[1]) > 3 or abs(q[2]) > 0.02 or not 0.1 < abs(q[5]) < 8:
        return None
    d, t = place(q)
    w = np.abs(d) < REACH
    d, u = d[w], v[w]
    # Both sides flat: the light well away from the edge must not climb, dip or carry a pattern.
    A, Z = u[d < -4.5], u[d > 4.5]
    if len(A) < 25 or len(Z) < 25:
        return None
    step = Z.mean() - A.mean()
    if step < 0.05:
        return None
    if max(A.std(), Z.std()) > noise_ok * step:
        return None
    for s, dd in ((A, d[d < -4.5]), (Z, d[d > 4.5])):
        if abs(np.polyfit(dd, s, 1)[0]) * 4.5 > 0.06 * step:
            return None
    f = lambda p: (curve(p, d) - u) / step
    fits = [least_squares(f, [0, A.mean(), Z.mean(), s0, k0], bounds=([-1, -1, -1, 0.05, -0.2], [1, 2, 2, 8, 6]), max_nfev=60) for s0, k0 in ((max(.3, abs(q[5])), 0.05),)]
    p = min(fits, key=lambda z: z.cost).x
    rms = float(np.sqrt(np.mean(f(p) ** 2)))
    if rms > 0.06:
        return None
    # The middle half of the climb, from the fitted curve: between the two flat levels, not the overshoot.
    xs = np.linspace(-8, 8, 3201)
    e = (curve(p, xs) - p[1]) / (p[2] - p[1])
    up = np.argmax(e > 0.5)
    a = xs[:up][e[:up] < 0.25][-1] if (e[:up] < 0.25).any() else np.nan
    b = xs[up:][e[up:] > 0.75][0] if (e[up:] > 0.75).any() else np.nan
    return dict(y=int(y), x=int(x), angle=round(float(deg), 1), step=round(float(step), 3), width=float((b - a) / 1.349), sigma=float(p[3]), k=float(p[4]),
                over=float(max(e.max() - 1, -e.min())), rms=rms, plain=float(abs(q[5])))


def measure(path, keep=400, centre=False):
    light, mask, kind, clip = load(path)
    pic = filled(light, mask)
    ys, xs, an = candidates(pic, keep, centre)
    E = [e for e in (one(light, mask, y, x, a, clip) for y, x, a in zip(ys, xs, an)) if e and np.isfinite(e['width'])]
    H, W = light.shape
    out = dict(photo=os.path.basename(path), kind=kind, size=[W, H], tried=len(ys), edges=len(E))
    if E:
        for name in ('width', 'sigma', 'over', 'plain'):
            a = np.array([e[name] for e in E])
            out[name] = [round(float(q), 3) for q in np.percentile(a, [10, 25, 50])]
    return out, E


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='How soft is a photo?  Measured from its own straight edges.')
    ap.add_argument('photos', nargs='+'); ap.add_argument('--json'); ap.add_argument('--edges'); ap.add_argument('--centre', action='store_true'); ap.add_argument('--keep', type=int, default=400)
    a = ap.parse_args()
    print(f"{'photo':44s} {'kind':9s} {'size':>11s} edges | width 10% 25% 50% | sigma 10% 25% 50% | overshoot 50%")
    for p in a.photos:
        try:
            r, E = measure(p, a.keep, a.centre)
        except Exception as e:
            print(f'{os.path.basename(p)[:44]:44s} failed: {e!r}'[:200], flush=True); continue
        if r['edges']:
            w, s = r['width'], r['sigma']
            print(f"{r['photo'][:44]:44s} {r['kind']:9s} {r['size'][0]:5d}x{r['size'][1]:<5d} {r['edges']:5d} |  {w[0]:5.2f} {w[1]:5.2f} {w[2]:5.2f} |  {s[0]:5.2f} {s[1]:5.2f} {s[2]:5.2f} | {r['over'][2]:.2f}", flush=True)
        else:
            print(f"{r['photo'][:44]:44s} {r['kind']:9s} {r['size'][0]:5d}x{r['size'][1]:<5d}     0 |", flush=True)
        if a.json:
            open(a.json, 'a').write(json.dumps(r) + '\n')
        if a.edges:
            open(a.edges, 'a').write(json.dumps(dict(photo=r['photo'], edges=[{k: (round(v, 3) if isinstance(v, float) else v) for k, v in e.items()} for e in E])) + '\n')
