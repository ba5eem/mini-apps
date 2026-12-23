#!/usr/bin/env python3
"""How soft is a photo of a screen?  Compares it with the picture that was shown.

    python3 -I softness.py photo.jpg shown.jpg [photo.jpg shown.jpg ...] [--json out.jsonl] [--tag words]

The shown picture must already lie roughly over the photo, pixel for pixel, to within about 40 pixels (some
published sets give it that way).  The photo is never resampled: every number is in the photo's own pixels.

What it does, for each 256 x 256 tile of the photo with enough fine detail in it:
  1. Both pictures are turned into light (sRGB undone), green counted most.
  2. The shown picture is moved, turned and stretched (six numbers) until it lies on the photo's tile.
  3. The two are compared wave by wave.  The response at a frequency is how much of the shown picture's detail at
     that frequency is in the photo:  H(f) = sum(photo x conj(shown)) / sum(|shown|^2).  Moire, noise and glare
     are not like the shown picture, so they average out.
  4. A Gaussian blur is fitted to H between 0.03 and 0.30 cycles a pixel.  Its sigma is "total": lens, focus,
     shake, the photosite's own width, filling in the colours, noise reduction, sharpening and the screen's own
     pixels together.  A second fit lets the photo be sharpened too (the way pretend.py does it).

calibrate.py runs the same thing on pretend photos of known blur, which turns "total" into pretend.py's --blur.
"""
import json, sys
import numpy as np
from scipy import ndimage as ndi

T = 256
BINS = np.arange(0.01, 0.4601, 0.02)
MID = (BINS[1:] + BINS[:-1]) / 2
_fy, _fx = np.meshgrid(np.fft.fftfreq(T), np.fft.rfftfreq(T), indexing='ij')
FR = np.hypot(_fx, _fy)
WHICH = np.digitize(FR, BINS) - 1
WIN = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
_yy, _xx = np.mgrid[0:T, 0:T].astype(np.float64)
U, V = (_xx - T / 2 + .5) / (T / 2), (_yy - T / 2 + .5) / (T / 2)


def light(path):
    if path.lower().endswith('.dng'):
        return raw_light(path)
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    if path.lower().endswith(('.heic', '.heif')):
        import pillow_heif
        pillow_heif.register_heif_opener()
    v = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255
    v = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return (v @ np.array([.21, .72, .07], np.float32)).astype(np.float32)


def raw_light(path):
    """A raw photo as light, with the colours filled in the plain way pretend.py does it and nothing sharpened."""
    import rawpy
    with rawpy.imread(path) as r:
        v = r.raw_image_visible.astype(np.float32)
        cfa = r.raw_colors_visible.copy()
        black, wb = np.array(r.black_level_per_channel, np.float32), np.array(r.camera_whitebalance, np.float32)
        white = r.white_level
    if not wb[3]: wb[3] = wb[1]
    if wb[1] <= 0: wb[:] = 1
    v = (v - black[cfa]) / (white - black[cfa]) * (wb / wb[1])[cfa]
    cfa = np.where(cfa == 3, 1, cfa)
    kRB, kG = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], np.float32), np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32)
    out = 0
    for c, k, w in ((0, kRB, .21), (1, kG, .72), (2, kRB, .07)):
        m = (cfa == c).astype(np.float32)
        out = out + w * ndi.convolve(v * m, k, mode='mirror') / ndi.convolve(m, k, mode='mirror')
    return out.astype(np.float32)


def shift_of(a, b):
    """Whole-pixel shift that lays b on a, by phase correlation."""
    A, B = np.fft.rfft2((a - a.mean()) * WIN), np.fft.rfft2((b - b.mean()) * WIN)
    C = A * np.conj(B)
    C /= np.abs(C) + 1e-3 * np.abs(C).max() + 1e-12
    c = np.fft.irfft2(C * np.exp(-2 * (np.pi * 1.5 * FR) ** 2), (T, T))
    k = np.unravel_index(c.argmax(), c.shape)
    dy, dx = [(q + T // 2) % T - T // 2 for q in k]
    return dy, dx, c.max() / (c.std() + 1e-12)


def lay(shown, y0, x0, p):
    """The shown picture (its spline numbers, made once by measure()) sampled where parameters p put the tile's pixels (spline, fifth order)."""
    H, W = shown.shape
    yy = y0 + _yy + p[0] + p[1] * U + p[2] * V
    xx = x0 + _xx + p[3] + p[4] * U + p[5] * V
    a, b, c, d = int(yy.min()) - 12, int(yy.max()) + 13, int(xx.min()) - 12, int(xx.max()) + 13
    if a < 0 or c < 0 or b > H or d > W:
        return None
    return ndi.map_coordinates(shown[a:b, c:d], [yy - a, xx - c], order=5, prefilter=False, mode='nearest').astype(np.float32)


def lie(Y, shown, y0, x0, p, soft, extra=0.0, rounds=12):
    """Improves p until the shown picture lies on the tile, both softened by `soft` first."""
    y = ndi.gaussian_filter(Y, soft)
    for _ in range(rounds):
        X = lay(shown, y0, x0, p)
        if X is None:
            return None
        x = ndi.gaussian_filter(X, np.hypot(soft, extra))
        gy, gx = np.gradient(x)
        J = np.stack([gy, gy * U, gy * V, gx, gx * U, gx * V, x, np.ones_like(x), U * 1., V * 1.], -1)[8:-8, 8:-8].reshape(-1, 10)
        r = y[8:-8, 8:-8].ravel()
        s = np.linalg.lstsq(J.T @ J + 1e-9 * np.eye(10) * np.trace(J.T @ J), J.T @ r, rcond=None)[0]
        g = s[6] if abs(s[6]) > 1e-3 else 1e-3
        step = s[:6] / g
        p = p + np.clip(step, -3, 3)
        if np.abs(step).max() < 2e-3:
            break
    return p


def gauss(f, s):
    return np.exp(-2 * (np.pi * s * f) ** 2)


def fit(Sxy, Sxx, Syy, top=0.30, sharpen=False):
    """The Gaussian (and sharpening) whose response fits best, each frequency trusted as its noise allows."""
    use = (MID > 0.02) & (MID < top) & (Sxx > 0)
    f, sxy, sxx, syy = MID[use], Sxy[use], Sxx[use], Syy[use]
    noise = np.maximum(syy - sxy ** 2 / sxx, 1e-3 * syy)
    w = 1 / (sxx * noise)
    best = None
    for sg in np.arange(0.0, 5.001, 0.02):
        for sh in (np.arange(0, 3.01, 0.1) if sharpen else (0.0,)):
            m = gauss(f, sg) * (1 + sh * (1 - gauss(f, 1.2))) * sxx
            a = (w * m * sxy).sum() / (w * m * m).sum()
            e = (w * (sxy - a * m) ** 2).sum()
            if best is None or e < best[0]:
                best = (e, sg, sh, a)
    return best[1], best[2], best[3]


def off_the_screen(sigma, p, times=2):
    """Takes the screen's own softness off a total.  Each screen pixel is a square p camera pixels wide, which blurs
    like a Gaussian of p / sqrt(12).  Shrinking the picture to those pixels blurs about as much again (times=2), or
    hardly at all if it was done sharply or not at all (times=1)."""
    return float(np.sqrt(max(0.0, sigma ** 2 - times * p * p / 12)))


def tiles(photo, picture, step=192, most=60):
    """Yields what each tile says, for the `most` tiles with the most fine detail in the shown picture."""
    H, W = photo.shape
    half = np.hypot(H, W) / 2
    shown = ndi.spline_filter(picture, order=5, output=np.float32)
    spots = []
    for y0 in range(0, H - T + 1, step):
        for x0 in range(0, W - T + 1, step):
            Y, X = photo[y0:y0 + T, x0:x0 + T], picture[y0:y0 + T, x0:x0 + T]
            if X.std() < 0.01 or Y.std() < 0.01:
                continue
            P = np.abs(np.fft.rfft2((X - X.mean()) * WIN)) ** 2
            spots.append((P[(FR > .10) & (FR < .25)].sum(), y0, x0))
    spots = sorted(spots, reverse=True)[:most]
    for _, y0, x0 in spots:
        Y, X = photo[y0:y0 + T, x0:x0 + T], picture[y0:y0 + T, x0:x0 + T]
        dy, dx, peak = shift_of(Y, X)
        if abs(dy) > 60 or abs(dx) > 60:
            continue
        p = np.array([-dy, 0, 0, -dx, 0, 0], np.float64)
        for soft, extra in ((4, 0), (2, 0), (1.2, 1.0)):
            p = lie(Y, shown, y0, x0, p, soft, extra)
            if p is None or np.abs(p).max() > 90:
                p = None
                break
        if p is None:
            continue
        X = lay(shown, y0, x0, p)
        if X is None:
            continue
        FY, FX = np.fft.rfft2((Y - Y.mean()) * WIN), np.fft.rfft2((X - X.mean()) * WIN)
        n = len(MID)
        ok = (WHICH >= 0) & (WHICH < n)
        sums = lambda q, o=ok: np.bincount(WHICH[o], q[o], n)
        c = np.real(FY * np.conj(FX))
        sxy, sxx, syy = sums(c), sums(np.abs(FX) ** 2), sums(np.abs(FY) ** 2)
        count = np.bincount(WHICH[ok], minlength=n)
        coh = sxy ** 2 / (sxx * syy + 1e-30)
        across, down = ok & (np.abs(_fx) > 2 * np.abs(_fy)), ok & (np.abs(_fy) > 2 * np.abs(_fx))
        yield dict(y=y0 + T // 2, x=x0 + T // 2, r=float(np.hypot(y0 + T / 2 - H / 2, x0 + T / 2 - W / 2) / half), peak=float(peak),
                   sxy=sxy, sxx=sxx, syy=syy, coh=coh, count=count,
                   across=(sums(c, across), sums(np.abs(FX) ** 2, across), sums(np.abs(FY) ** 2, across)),
                   down=(sums(c, down), sums(np.abs(FX) ** 2, down), sums(np.abs(FY) ** 2, down)))


def usable(t):
    """Enough fine detail in both, and the two really are the same picture there."""
    f = (MID > 0.03) & (MID < 0.11)
    g = (MID > 0.11) & (MID < 0.21)
    return t['coh'][f].mean() > 0.80 and t['coh'][g].mean() > 0.20


def measure(photo, shown, step=192):
    H = light(photo) if isinstance(photo, str) else photo
    S = light(shown) if isinstance(shown, str) else shown
    every = list(tiles(H, S, step))
    good = [t for t in every if usable(t)]
    if len(good) < 5:                             # a very soft photo has no fine detail to agree on: ask less of it
        good = [t for t in every if t['coh'][(MID > 0.02) & (MID < 0.07)].mean() > 0.80]
        for t in good:
            t['plain'] = True
    for t in good:
        t['sigma'] = fit(t['sxy'], t['sxx'], t['syy'])[0]
    return good


def zone(good, lo, hi):
    """Tiles whose middle lies between lo and hi of the way from the photo's middle to its corner."""
    z = [t for t in good if lo <= t['r'] < hi]
    if not z:
        return None
    s = np.array([t['sigma'] for t in z])
    # Each tile gets one vote: its spectra are scaled so that the shown detail counts the same.
    k = [1 / t['sxx'][(MID > .03) & (MID < .3)].sum() / max(1e-9, (t['sxy'] / t['sxx'])[(MID > .02) & (MID < .06)].mean()) for t in z]
    k2 = [1 / t['sxx'][(MID > .03) & (MID < .3)].sum() for t in z]
    sxy, sxx, syy = [sum(c * t[q] for c, t in zip(kk, z)) for kk, q in ((k, 'sxy'), (k2, 'sxx'), (k, 'syy'))]
    H = sxy / sxx
    out = dict(tiles=len(z), only_coarse_detail=bool(z[0].get('plain')), sigma=float(np.median(s)), spread=[float(np.percentile(s, 16)), float(np.percentile(s, 84))], H=[round(float(v), 3) for v in H],
               coh=[round(float(v), 3) for v in np.median([t['coh'] for t in z], 0)])
    s2, sh, _ = fit(sxy, sxx, syy, sharpen=True)
    out['sigma_with_sharpening'], out['sharpening'] = float(s2), float(sh)
    for d in ('across', 'down'):
        kk = [1 / max(1e-12, t[d][1].sum()) for t in z]
        out[d] = float(fit(*[sum(c * t[d][i] for c, t in zip(kk, z)) for i in range(3)])[0])
    return out


def report(name, good, out=None, tag=''):
    zones = {n: zone(good, a, b) for n, a, b in (('middle', 0, .35), ('between', .35, .7), ('corner', .7, 1.01), ('all', 0, 1.01))}
    line = f'{name:<44}'
    for n in ('middle', 'between', 'corner'):
        z = zones[n]
        line += f" {n} {z['sigma']:.2f} ({z['spread'][0]:.2f}-{z['spread'][1]:.2f}, {z['tiles']:3d})" if z else f' {n}  -' + ' ' * 17
    a = zones['all']
    if a:
        at = lambda q: float(np.interp(q, MID, a['H']))
        line += f"  H(.1 .15 .2 .25 .3) {at(.1):.2f} {at(.15):.2f} {at(.2):.2f} {at(.25):.2f} {at(.3):.2f}  peak {max(a['H'][1:]):.2f}"
        if a['only_coarse_detail']:
            line += '  (only coarse detail agrees)'
    print(line, flush=True)
    if out:
        open(out, 'a').write(json.dumps(dict(photo=name, tag=tag, zones=zones)) + '\n')
    return zones


if __name__ == '__main__':
    a, out, tag, files = sys.argv[1:], None, '', []
    while a:
        k = a.pop(0)
        if k == '--json': out = a.pop(0)
        elif k == '--tag': tag = a.pop(0)
        else: files.append(k)
    for ph, sh in zip(files[::2], files[1::2]):
        report('/'.join(ph.split('/')[-1:]), measure(ph, sh), out, tag)
