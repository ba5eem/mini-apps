#!/usr/bin/env python3
"""Tests softness.py on pretend photos of known blur (SIMULATION ONLY), and says what to take off.

A made-up picture with detail of every size (cloudy noise, small strokes like print) is shrunk to the pretend
screen's pixels, shown on it and photographed by ../../chart/pretend.py.  softness.py then measures the photo without being told the blur.

    python3 calibrate.py folder-for-the-photos results/calibrate-1.2.txt 1.2 dng,heic
    python3 calibrate.py folder-for-the-photos results/calibrate-2.03.txt 2.03 heic,dng
    python3 calibrate.py folder-for-the-photos results/calibrate-sharpen.txt 2.03 heic:0.6,heic:1.2,heic:2 0.5,0.7,1.0

p is camera pixels to one pixel of the screen.  "raw" is a .dng; "heic" is an ordinary photo (contrast 0.8).
"""
import os, sys
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'chart'))
sys.path.insert(0, HERE)
import pretend as P
import softness as S
import grid as G


def content(h, w, seed=5):
    rng = np.random.default_rng(seed)
    v = np.zeros((h, w, 3), np.float32)
    for s, a in ((0, .10), (1, .16), (2, .22), (5, .3), (15, .4), (50, .5)):
        n = rng.normal(0, 1, (h, w, 3)).astype(np.float32)
        n = .7 * n[:, :, :1] + .3 * n
        n = ndi.gaussian_filter(n, (s, s, 0)) if s else n
        v += a * n / n.std()
    v = 0.5 + 0.16 * v
    for _ in range(h * w // 900):                                  # small dark and light strokes, like print
        y, x, dark = rng.integers(0, h - 20), rng.integers(0, w - 20), rng.random() < .6
        a, b = (rng.integers(1, 4), rng.integers(4, 18))
        if rng.random() < .5: a, b = b, a
        v[y:y + a, x:x + b] = .08 if dark else .95
    return (np.clip(v, 0, 1) * 255).astype(np.uint8)


def laid(rgb, a, k):
    """The picture (k pixels to one of the screen's) laid over the photo with the pretend camera's own geometry,
    but a few pixels off, by bilinear blending, as the published sets do it."""
    SW, SH = a.sensor
    H, W = rgb.shape[0] / k, rgb.shape[1] / k
    f = 2900.0 * SW / 4032
    rot, tx, ty = np.deg2rad(a.rotate), np.deg2rad(a.tilt[0]), np.deg2rad(a.tilt[1])
    Rz = np.array([[np.cos(rot), -np.sin(rot), 0], [np.sin(rot), np.cos(rot), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]])
    Ry = np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]])
    R = Ry @ Rx @ Rz
    P0 = np.array([a.shift[0], a.shift[1], f / a.m])
    ys, xs = np.mgrid[0:SH, 0:SW].astype(np.float64)
    xp, yp = xs - (SW - 1) / 2 + 3.3, ys - (SH - 1) / 2 - 2.6      # laid a few pixels wrong, and straight lines straight
    d = np.stack([xp, yp, np.full_like(xp, f)], -1)
    X = d * ((P0 @ R[:, 2]) / (d @ R[:, 2]))[..., None] - P0
    u, v = X @ R[:, 0] + W / 2, X @ R[:, 1] + H / 2
    img = P.decode(rgb.astype(np.float32)) @ np.array([.21, .72, .07], np.float32)
    return ndi.map_coordinates(img.astype(np.float32), [v * k - .5, u * k - .5], order=1, cval=1.0).astype(np.float32)


def grid(name):
    r = G.look(name) if not name.endswith('.dng') else []
    if len(r) < 3:
        return ' | -'
    f = np.median(r[:, 1])
    return f' | {np.median(r[:, 2]):.3f} {np.median(r[:, 3]):.3f} {G.bound(np.median(r[:, 2]), f):.2f}  (pitch {1 / f:.2f})'


if __name__ == '__main__':
    folder, out, ps, kinds = sys.argv[1:5]
    os.makedirs(folder, exist_ok=True)
    log = open(out, 'w')
    say = lambda s: (print(s, flush=True), log.write(s + '\n'), log.flush())
    say('SIMULATED.  Pretend photos of known blur, measured by softness.py without being told.')
    say('The last number before the first bar is what is left of the blur once the screen is taken off (see softness.py: off_the_screen).')
    say('photo                    p  blur  total: middle  corner | with sharpening allowed: sigma, sharpening | H at .10 .15 .20 .25 .30  | screen grid: strength across, down, sigma at most')
    for p in map(float, ps.split(',')):
        k = 3 if p > 3 else 2 if p > 1.5 else 1                    # the picture has more pixels than the screen shows
        full = content(int(1512 / p * 1.02) * k, int(2016 / p * 1.02) * k)
        rgb = full.reshape(full.shape[0] // k, k, full.shape[1] // k, k, 3).mean((1, 3)).round().astype(np.uint8)
        for kind in kinds.split(','):
            kind, sharpen = (kind.split(':') + ['0.6'])[:2]        # heic:1.5 is an ordinary photo sharpened by 1.5
            for blur in map(float, sys.argv[5].split(',')) if len(sys.argv) > 5 else (0.7, 1.0, 1.5, 2.5, 3.5):
                name = os.path.join(folder, f'p{p}-b{blur}-s{sharpen}.{kind}')
                a = P.arguments().parse_args([name, '--sub', '1', '--ss', '3' if p < 1.5 else '6', '--m', str(p), '--blur', str(blur), '--sensor', '2016', '1512', '--contrast', '0.8', '--bend', '-0.006', '--sharpen', sharpen])
                if not os.path.exists(name):
                    P.pretend(a, rgb)
                good = S.measure(name, laid(full, a, k), step=160)
                z, m, c = S.zone(good, 0, 1.01), S.zone(good, 0, .4), S.zone(good, .65, 1.01)
                if not z:
                    say(f'{kind:<20} {p:5} {blur:5}  no tile usable'); continue
                h = [np.interp(q, S.MID, z['H']) for q in (.1, .15, .2, .25, .3)]
                say(f"{kind + ' sharpened ' + sharpen if kind != 'dng' else kind:<20} {p:5} {blur:5}  {m['sigma'] if m else -1:6.2f} {c['sigma'] if c else -1:6.2f}  ({z['tiles']} tiles, {z['spread'][0]:.2f}-{z['spread'][1]:.2f}) screen off {S.off_the_screen(z['sigma'], p, 2 if k > 1 else 1):.2f} | {z['sigma_with_sharpening']:.2f} {z['sharpening']:.1f} | " + ' '.join(f'{v:.2f}' for v in h) + grid(name))
