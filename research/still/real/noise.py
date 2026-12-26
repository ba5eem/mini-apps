#!/usr/bin/env python3
"""How noisy is a photo?

    python3 -I noise.py raw photo.dng [...]            the sensor's own noise, from a raw photo's even patches
    python3 -I noise.py even photo.jpg shown.jpg [...]  what lies on even, bright parts of a photo of a screen

raw: takes differences of neighbouring green photosites on one diagonal, patch by patch, keeps the evenest patches at
each brightness, and says the spread of one photosite as a share of a white that fills 0.6 of the sensor's range, which
is how pretend.py counts it (--noise, 0.02 unless told otherwise).  Beside it stands what the phone itself wrote in the
file (NoiseProfile), where it did.

even: in tiles where the shown picture is bright and nearly plain, the power of everything that is not in the shown
picture, between 0.08 and 0.30 cycles a pixel, where a code's cells live.  The middle value over all directions is
taken, so that the screen grid and moire, which are a few sharp waves, count little.  Given as the spread per pixel of
plain noise with that much power, as a share of the local brightness.  It holds noise, noise reduction, sharpening,
saving loss and uneven screen pixels together.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def raw(path):
    import rawpy, tifffile
    with rawpy.imread(path) as r:
        if r.raw_image.ndim == 3:
            return print(f'{os.path.basename(path)}: colours already filled in, not measured')
        v = (r.raw_image_visible.astype(np.float64) - r.black_level_per_channel[0]) / (r.white_level - r.black_level_per_channel[0])
        c = r.raw_colors_visible
    y0, x0 = next((y, x) for y in (0, 1) for x in (0, 1) if c[y, x] == 1)
    g = v[y0::2, x0::2]
    d = (g[1:, 1:] - g[:-1, :-1]) / np.sqrt(2)
    n = 16
    H, W = d.shape[0] // n, d.shape[1] // n
    blocks = d[:H * n, :W * n].reshape(H, n, W, n).swapaxes(1, 2).reshape(-1, n * n)
    means = g[:H * n, :W * n].reshape(H, n, W, n).swapaxes(1, 2).reshape(-1, n * n).mean(1)
    var = blocks.var(1)
    rows = []
    for lo in np.arange(0.02, 0.9, 0.04):
        k = (means >= lo) & (means < lo + .04)
        if k.sum() > 40:
            rows.append((means[k].mean(), np.percentile(var[k], 10) / 0.89, k.sum()))      # the evenest tenth; 0.89: how low a tenth of 256-sample variances of pure noise lie
    rows = np.array(rows)
    S, O = np.polyfit(rows[:, 0], rows[:, 1], 1)
    prof = None
    with tifffile.TiffFile(path) as t:
        def walk(ps):
            nonlocal prof
            for p in ps:
                if 'NoiseProfile' in [x.name for x in p.tags.values()]: prof = [x.value for x in p.tags.values() if x.name == 'NoiseProfile'][0]
                if p.pages: walk(p.pages)
        walk(t.pages)
    at = lambda s, o: np.sqrt(max(0, s * .6 + o)) / .6
    print(f'{os.path.basename(path)}: noise at white {at(S, O) * 100:.2f}% measured' + (f', {at(*prof[:2]) * 100:.2f}% by the file\'s own NoiseProfile' if prof else '') + f'  ({len(rows)} brightness steps)', flush=True)


def even(photo, shown):
    import softness as Z
    Y, X = Z.light(photo), Z.light(shown)
    T = Z.T
    H, W = Y.shape
    out = []
    band = (Z.FR > .08) & (Z.FR < .30)
    for y in range(0, H - T + 1, 128):
        for x in range(0, W - T + 1, 128):
            a, b = X[y:y + T, x:x + T], Y[y:y + T, x:x + T]
            if a.mean() < .30 or a.std() > .04 * a.mean() or b.mean() < .15:
                continue
            yy, xx = np.mgrid[0:T, 0:T] / T - .5
            A = np.stack([np.ones(T * T), yy.ravel(), xx.ravel(), (yy * xx).ravel(), (yy ** 2).ravel(), (xx ** 2).ravel()], 1)
            r = (b.ravel() - A @ np.linalg.lstsq(A, b.ravel(), rcond=None)[0]).reshape(T, T) / b.mean()
            P = np.abs(np.fft.rfft2(r * Z.WIN)) ** 2 / (Z.WIN ** 2).sum()
            out.append((np.sqrt(np.median(P[band]) / np.log(2)), np.sqrt(P[band].mean()), b.mean()))
    n = os.path.basename(photo)
    if len(out) < 2:
        return print(f'{n:<44} no even bright part', flush=True)
    o = np.array(out)
    print(f'{n:<44} {len(o):3d} even bright tiles: noise-like {np.median(o[:, 0]) * 100:.2f}% a pixel, with moire and everything {np.median(o[:, 1]) * 100:.2f}%, brightness {np.median(o[:, 2]):.2f}', flush=True)


if __name__ == '__main__':
    kind, files = sys.argv[1], sys.argv[2:]
    if kind == 'raw':
        for p in files: raw(p)
    else:
        for p, s in zip(files[::2], files[1::2]): even(p, s)
