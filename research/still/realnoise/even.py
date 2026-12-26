#!/usr/bin/env python3
"""How rough an even part of a photo of a screen is, at the sizes of detail a code uses.

    python3 even.py photo.jpg shown.jpg [photo shown ...]      real pairs (see ../real/fetch.py)
    python3 even.py --pretend 0.02 0.035 ...                   pretend photos of plain grey, for each noise

Tiles of 128 pixels where the shown picture is even and bright (it varies by under 1.5% of its brightness, by the same measure,
in the second and third band).  Everything else the photo has there is noise, moire, the screen's own pixels and the marks of saving.
Printed: the roughness as a share of the local brightness in bands of detail (cycles a camera pixel), as if noise of that strength
filled every band, so that plain unprocessed noise of 2% would read 2, 2, 2, 2.  A code with 3.3 camera pixels to a cell uses up to
0.15 along the rows and 0.21 across the diagonal.  Middle tile, and the roughest tenth.
"""
import os, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
T, BANDS = 128, ((.03, .08), (.08, .15), (.15, .21), (.21, .30), (.30, .50))
_f = np.fft.fftfreq(T)
FR = np.hypot(_f[:, None], _f[None])
WIN = np.outer(np.hanning(T), np.hanning(T)); WIN /= np.sqrt((WIN ** 2).sum())
y, x = np.mgrid[0:T, 0:T] / T - 0.5
SLOW = np.stack([x ** i * y ** j for i in range(4) for j in range(4 - i)], -1).reshape(T * T, -1)
Q = np.linalg.qr(SLOW)[0]


def rgb_light(path):
    from PIL import Image
    if path.endswith('.heic'):
        import pillow_heif; pillow_heif.register_heif_opener()
    v = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).astype(np.float32)


def bands(t):
    """One tile, one colour: roughness by band, in percent of its brightness."""
    m = t.mean()
    r = t.reshape(-1) / m
    r = (r - Q @ (Q.T @ r)).reshape(T, T)
    P = np.abs(np.fft.fft2(r * WIN)) ** 2
    return [100 * np.sqrt(P[(FR >= a) & (FR < b)].mean()) for a, b in BANDS]


def look(photo, shown, name):
    got = []
    for y0 in range(0, photo.shape[0] - T, T):
        for x0 in range(0, photo.shape[1] - T, T):
            Y = photo[y0:y0 + T, x0:x0 + T]
            if Y[:, :, 1].mean() < 0.12 or (Y > 0.99).mean() > 0.001:
                continue
            if shown is not None:
                a, b = slice(max(0, y0 - 24), y0 + T + 24), slice(max(0, x0 - 24), x0 + T + 24)
                X = shown[a, b, 1]
                if X.mean() < 0.05 or max(bands(shown[y0:y0 + T, x0:x0 + T, 1])[1:3]) > 1.5 or X.std() / X.mean() > 0.15:
                    continue
            got.append([bands(Y[:, :, c]) for c in range(3)])
    got = np.array(got)
    if len(got) < 4:
        return print(f'{name:<24} too few even bright tiles ({len(got)})')
    f = lambda q: ' | '.join(' '.join(f'{v:5.1f}' for v in q[c]) for c in range(3))
    print(f'{name:<24} {len(got):4d} tiles   middle {f(np.median(got, 0))}   roughest tenth of green {" ".join(f"{v:5.1f}" for v in np.percentile(got, 90, 0)[1])}', flush=True)


if __name__ == '__main__':
    print('roughness by band ' + ' '.join(f'{a}-{b}' for a, b in BANDS) + '   for red | green | blue')
    if sys.argv[1] == '--pretend':
        sys.path[:0] = [os.path.join(HERE, '..', '..', 'chart')]
        import pretend
        for noise in sys.argv[2:]:
            for opts in ('--sharpen 0.6 --contrast 0.8 --quality 92', '--sharpen 1.2 --contrast 0.8 --quality 60'):
                with tempfile.TemporaryDirectory() as d:
                    p = d + '/even.heic'
                    a = pretend.arguments().parse_args([p, '--sub', '2', '--m', '3.3', '--blur', '0.8', '--noise', noise] + opts.split())
                    pretend.pretend(a, np.full((375, 375, 3), 200, np.uint8))
                    im = rgb_light(p)
                    look(im[900:2100, 1450:2600], None, f'pretend {noise} ' + ' '.join(opts.split()[1::2]))
    else:
        for p, s in zip(sys.argv[1::2], sys.argv[2::2]):
            look(rgb_light(p), rgb_light(s), os.path.basename(p)[-19:-10])
