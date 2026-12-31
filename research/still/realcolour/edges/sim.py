#!/usr/bin/env python3
"""Made-up photos whose answer is known, to test steps 1 to 3.  SIMULATED.

    python3 -I sim.py FOLDER-OF-PHOTOS FOLDER-OUT name case [name case ...]

Takes a shown picture (or, for the name "drawn", a picture of coloured boxes of our own) as the light of a screen, blurs brightness and the colour differences each by its own Gaussian, mixes the colours, bends the tones, adds coloured moire and noise,
shifts red against blue, lets the shown picture lie crooked by a few pixels, and saves both as the sets do (JPEG quality 95, colour at half size).

Cases: sY / sRY / sBY, camera pixels; "screen": the picture is first averaged down to screen pixels of 2.04 camera pixels, lit as stripes of red, green and blue, and the shown file is
those pixels warped back between neighbours (bilinear), as the makers of the sets most likely did.
Cases that start with g: the smearing of colour is done on the coded picture (Y'CbCr, as phones do it) and not on light.  Cases that start with x: the picture keeps its full colours, so the
smeared colours run into black and are cut off there; in all others the colours are first made paler (0.55), so that nothing is cut off and the answer is exactly known.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
import lib as L

CASES = {'a': (.9, .9, .9), 'b': (.9, 1.5, 1.5), 'c': (.9, 2.5, 2.5), 'd': (.6, 1.2, 2.0), 'e': (1.3, 1.8, 1.3), 'n': (.9, 2.0, 2.0), 'q': (.9, 2.0, 2.0),
         'sa': (.9, .9, .9), 'sb': (.9, 1.5, 1.5), 'sc': (1.0, 2.5, 2.5), 'f': (0, 0, 0),
         'gb': (.9, 1.5, 1.5), 'gc': (.9, 2.5, 2.5), 'ga': (.9, .9, .9), 'xc': (.9, 2.5, 2.5), 'xg': (.9, 2.5, 2.5)}
MORE = dict(n=dict(moire=.2, noise=.04), q=dict(moire=0, noise=.004), f=dict(moire=0, noise=0, shift=0, bend=0, plain=True))
SIZE = 1800


def save(v, path):
    Image.fromarray(np.uint8(np.round(255 * L.number(v)))).save(path, quality=95, subsampling='4:2:0')


def drawn(seed=1):
    """A picture of our own with plenty of edges: turned boxes and bars of many colours, on the left all of one brightness (.18), on the right greys, in the middle both."""
    r = np.random.default_rng(seed)
    n = 2 * SIZE
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    im = np.full((n, n, 3), .18, np.float32)
    for q in range(1500):
        cy, cx = r.uniform(0, n, 2)
        h, w, a = r.uniform(5, 70), r.uniform(20, 160), r.uniform(0, np.pi)
        R = int(np.hypot(h, w)) + 2
        s = (slice(max(0, int(cy) - R), int(cy) + R), slice(max(0, int(cx) - R), int(cx) + R))
        v, z = (y[s] - cy) * np.cos(a) - (x[s] - cx) * np.sin(a), (y[s] - cy) * np.sin(a) + (x[s] - cx) * np.cos(a)
        m = (np.abs(v) < h) & (np.abs(z) < w)
        side = cx / n
        Y = .18 if side < .4 else r.uniform(.03, .8)
        c = np.array([r.uniform(-.8, .8), r.uniform(-.8, .8)]) * Y if side < .7 else np.zeros(2)
        im[s][m] = np.clip(np.array([Y, *c]) @ L.BACK.T, .005, .95)
    return im.reshape(SIZE, 2, SIZE, 2, 3).mean((1, 3))


def make(shown, case, seed):
    r = np.random.default_rng(seed)
    sg = CASES[case]
    o = dict(dict(moire=.08, noise=.015, shift=.35, bend=2.5, plain=False), **MORE.get(case, {}))
    H, W = shown.shape[:2]
    a, b = (H - min(H, SIZE)) // 2, (W - min(W, SIZE)) // 2
    x = shown[a:a + SIZE, b:b + SIZE]
    H, W = x.shape[:2]
    if case[0] != 'x':
        x = .03 + .9 * ((x @ L.W3)[..., None] * .45 + .55 * x)
    yc = x @ L.TO.T
    if case[0] == 's':
        p, k = 2.04, 4
        n, m = int(H / p), int(W / p)
        # averaged down
        c = np.pad(x.astype(np.float64).cumsum(0).cumsum(1), ((1, 0), (1, 0), (0, 0)))
        def at(i, j):
            return np.stack([ndi.map_coordinates(c[..., q], np.meshgrid(i, j, indexing='ij'), order=1) for q in range(3)], -1)
        i, j = np.arange(n + 1) * p, np.arange(m + 1) * p
        g = at(i, j)
        px = ((g[1:, 1:] - g[:-1, 1:] - g[1:, :-1] + g[:-1, :-1]) / p ** 2).astype(np.float32)
        # what lies in the set's file: the pixels warped between neighbours
        u, v = np.meshgrid((np.arange(H) + .5) / p - .5, (np.arange(W) + .5) / p - .5, indexing='ij')
        file = np.stack([ndi.map_coordinates(px[..., q], [u, v], order=1, mode='nearest') for q in range(3)], -1)
        # what shines: stripes, on a grid k times finer
        out = []
        fi = np.clip(((np.arange(H * k) + .5) / k / p).astype(int), 0, n - 1)
        t = (np.arange(W * k) + .5) / k / p
        fj, st = np.clip(t.astype(int), 0, m - 1), (t % 1 * 3).astype(int)
        # each colour is blurred alone here, so brightness and colour cannot differ in the lens: the lens gives brightness its blur, the rest is done to the colour differences after
        for q in range(3):
            line = px[:, fj, q] * (3 * (st == q))[None]
            line = ndi.gaussian_filter1d(line, sg[0] * k, axis=1).reshape(n, W, k).mean(2)
            up = ndi.gaussian_filter1d(line[fi], sg[0] * k, axis=0).reshape(H, k, W).mean(1)
            out.append(up)
        yc = np.stack(out, -1) @ L.TO.T
        for q in (1, 2):
            e = np.sqrt(max(0, sg[q] ** 2 - sg[0] ** 2))
            yc[..., q] = ndi.gaussian_filter(yc[..., q], e) if e else yc[..., q]
        ph = yc @ L.BACK.T
    elif case in ('ga', 'gb', 'gc', 'xg'):
        file = x
        v = L.number(np.stack([ndi.gaussian_filter(x[..., q], sg[0]) for q in range(3)], -1))
        y = v @ np.array([.299, .587, .114])
        e = np.sqrt(max(0, sg[1] ** 2 - sg[0] ** 2))
        v = np.clip(np.stack([y + (ndi.gaussian_filter(v[..., q] - y, e) if e else v[..., q] - y) for q in range(3)], -1), 0, 1)
        ph = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
    else:
        file = x
        ph = np.stack([ndi.gaussian_filter(yc[..., q], sg[q]) if sg[q] else yc[..., q] for q in range(3)], -1) @ L.BACK.T
        if o['shift']:
            for q, d in ((0, -o['shift']), (2, o['shift'])):
                ph[..., q] = ndi.shift(ph[..., q], (0, d), order=5, mode='nearest')
    if not o['plain']:
        y, z = np.mgrid[0:H, 0:W]
        for q in range(3):                                          # moire: slow coloured waves that ride on the light
            f, t = r.uniform(.004, .03), r.uniform(0, np.pi)
            wob = 40 * ndi.zoom(r.normal(size=(8, 8)), (H / 8, W / 8), order=3)[:H, :W]
            ph[..., q] *= 1 + o['moire'] * 1.4 * np.sin(2 * np.pi * f * (y * np.sin(t) + z * np.cos(t) + wob))
        M = np.array([[.9, .12, .02], [.05, .85, .06], [.02, .13, .95]], np.float32)
        ph = ph @ M.T + .008
        ph += o['noise'] * np.sqrt(np.clip(ph, .02, 1)) * r.normal(size=ph.shape)
        ph += .7 * o['noise'] * np.sqrt(np.clip(ph, .02, 1)) * np.stack([ndi.gaussian_filter(r.normal(size=(H, W)), 1.5) * 5 for _ in range(3)], -1)
        ph = np.clip(ph, 0, None)
        ph = 1.08 * ph ** .85 / (1 + .08 * ph ** 2)                 # the phone's tones
    if o['bend']:                                                    # the shown file lies crooked
        y, z = np.mgrid[0:H, 0:W].astype(np.float64)
        dy, dx = [o['bend'] * ndi.zoom(r.normal(size=(5, 5)), (H / 5, W / 5), order=3)[:H, :W] for _ in range(2)]
        file = np.stack([ndi.map_coordinates(file[..., q], [y + dy, z + dx], order=5, mode='nearest') for q in range(3)], -1)
    return ph, file


if __name__ == '__main__':
    a, b, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    for n, c in zip(rest[::2], rest[1::2]):
        ph, file = make(drawn() if n == 'drawn' else L.light(f'{a}/{n}_shown.jpg'), c, len(n) + sum(map(ord, n + c)))
        save(ph, f'{b}/sim-{c}-{n}_photo.jpg'); save(file, f'{b}/sim-{c}-{n}_shown.jpg')
        print(n, c, CASES[c], ph.shape, flush=True)
