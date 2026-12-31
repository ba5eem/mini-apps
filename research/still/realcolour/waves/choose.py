#!/usr/bin/env python3
"""Which shown pictures have fine COLOUR detail?  Looks at the shown pictures only, never at a photo.

    python3 -I choose.py shown.jpg [shown.jpg ...] > results/choose.txt

Tiles of 256 x 256, every 192 pixels.  Linear light (sRGB undone), white = 1.  Y = .25 R + .6 G + .15 B.
"Own" detail of a colour difference: its rms between 0.06 and 0.20 cycles a pixel after the part that follows from Y
at the same fineness has been taken off (so grey detail with a tint does not count).
"""
import sys
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
T = 256
fy, fx = np.meshgrid(np.fft.fftfreq(T), np.fft.fftfreq(T), indexing='ij')
FR = np.hypot(fx, fy)
RING = np.digitize(FR, np.arange(.06, .2001, .02)) - 1
RING[(FR < .06) | (FR >= .20)] = -1
WIN = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
SCALE = 1 / (T * T * (WIN ** 2).sum())                                   # power summed over waves -> variance
Yw = np.array([.25, .6, .15], np.float32)


def light(path):
    v = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).astype(np.float32)


def own(tile):
    y = tile @ Yw
    F = [np.fft.fft2((q - q.mean()) * WIN) for q in (y, tile[..., 0] - y, tile[..., 2] - y)]
    out = [0., 0., 0.]
    for k in range(7):
        m = RING == k
        a = F[0][m]
        p = (np.abs(a) ** 2).sum()
        out[0] += p
        for i in (1, 2):
            b = F[i][m]
            out[i] += (np.abs(b) ** 2).sum() - np.abs((b * a.conj()).sum()) ** 2 / max(p, 1e-12)
    return np.sqrt(np.maximum(out, 0) * SCALE)


def spots(rgb, step=192):
    """-> list of (own R-Y, own B-Y, Y detail, share of clipped pixels, y0, x0)"""
    H, W, _ = rgb.shape
    r = []
    for y0 in range(0, H - T + 1, step):
        for x0 in range(0, W - T + 1, step):
            t = rgb[y0:y0 + T, x0:x0 + T]
            c = float((t.max(-1) > .97).mean())
            o = own(t)
            r.append((o[1], o[2], o[0], c, y0, x0))
    return r


if __name__ == '__main__':
    print('COMPUTED from the shown pictures alone.  Share of white, rms, 0.06 to 0.20 cycles a pixel.')
    print('tiles: all of them; then how many have own R-Y AND own B-Y detail (the geometric middle of both) over .005 .01 .015 .02 .03')
    for f in sys.argv[1:]:
        s = np.array(spots(light(f)))
        g = np.sqrt(s[:, 0] * s[:, 1])
        ok = s[:, 3] < .10
        print(f"{f.split('/')[-1][-24:]:<26} tiles {len(s):4d}  " + ' '.join(f'{int(((g > t) & ok).sum()):4d}' for t in (.005, .01, .015, .02, .03)) +
              f"   median R-Y {np.median(s[:, 0]):.4f} B-Y {np.median(s[:, 1]):.4f} Y {np.median(s[:, 2]):.4f}   20th best {np.sort(np.where(ok, g, 0))[::-1][min(19, len(g) - 1)]:.4f}", flush=True)
