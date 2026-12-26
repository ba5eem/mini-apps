#!/usr/bin/env python3
"""A second, separately written measure of edge sharpness, to check ../edges.py and ../../real2x/edges.py.

    python3 -I ownedge.py photo.dng|photo.jpg [...]
    python3 ownedge.py --test folder           pretend raw and HEIC photos of rectangles, known blur (SIMULATED)

The classic slanted-edge way: find a small square (41 pixels) with one straight edge, bin its pixels by distance from
the edge in quarter pixels, take the slope of that curve, and its Fourier transform.  Nothing is fitted to a Gaussian.
Said for each photo: the sigma of the Gaussian that would leave as much contrast at 0.15 cycles a pixel, which is the
finest detail of a code at 3.3 pixels to a cell, and the photosite's own width taken off, so it counts like --blur.
Raw photos: green photosites as they are.  Others: the green channel, sRGB curve undone, sharpening NOT taken out.
Quoted as sharpest tenth / quarter / half of the edges, over the whole photo and for the middle and the corners.
"""
import os, sys
import numpy as np
from scipy import ndimage as ndi
R = 20


def load(p):
    if p.lower().endswith('.dng'):
        import rawpy
        with rawpy.imread(p) as r:
            if r.raw_image.ndim == 3:
                return r.raw_image_visible[:, :, 1].astype(np.float32) / r.white_level, None
            v = (r.raw_image_visible.astype(np.float32) - r.black_level_per_channel[0]) / (r.white_level - r.black_level_per_channel[0])
            c = r.raw_colors_visible
            return v, (c == 1) | (c == 3)
    from PIL import Image
    if p.lower().endswith(('.heic', '.heif')):
        import pillow_heif
        pillow_heif.register_heif_opener()
    v = np.asarray(Image.open(p).convert('RGB'))[:, :, 1].astype(np.float32) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32), None


def edges(v, ok, most=1500):
    H, W = v.shape
    f = v if ok is None else ndi.convolve(np.where(ok, v, 0), np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32) / 8)
    gx, gy = ndi.gaussian_filter(f, 1.5, order=(0, 1)), ndi.gaussian_filter(f, 1.5, order=(1, 0))
    m = np.hypot(gx, gy); B = 32; h, w = H // B, W // B
    t = m[:h * B, :w * B].reshape(h, B, w, B).swapaxes(1, 2).reshape(h, w, -1); k = t.argmax(-1); s = t.max(-1)
    out = []
    Y, X = np.mgrid[-R:R + 1, -R:R + 1]
    for i in np.argsort(-s.ravel())[:most]:
        r, c = divmod(i, w); y, x = r * B + k[r, c] // B, c * B + k[r, c] % B
        if not (R + 2 < y < H - R - 3 and R + 2 < x < W - R - 3): continue
        cut = np.s_[y - R:y + R + 1, x - R:x + R + 1]
        a, b, g = gx[cut], gy[cut], m[cut]
        th = .5 * np.arctan2(2 * (a * b).sum(), (a * a - b * b).sum()); q = np.hypot((a * a - b * b).sum(), 2 * (a * b).sum()) / (g * g).sum()
        deg = np.degrees(th) % 90
        if q < .95 or min(deg, 90 - deg) < 2 or abs(deg - 45) < 2: continue
        n, u = X * np.cos(th) + Y * np.sin(th), -X * np.sin(th) + Y * np.cos(th)
        # where the edge crosses, for each stretch along it: the middle of the slope; then a line, and a bend must be small
        e = np.round(u / 6).astype(int); pts = [(j * 6, (g * g * n)[(e == j) & (abs(n) < 6)].sum() / (g * g)[(e == j) & (abs(n) < 6)].sum()) for j in range(-2, 3)]
        pts = np.array(pts); z = np.polyfit(pts[:, 0], pts[:, 1], 1)
        if np.abs(np.polyval(z, pts[:, 0]) - pts[:, 1]).max() > .15 or abs(z[1]) > 4: continue
        d = (n - np.polyval(z, u)) / np.hypot(1, z[0]); use = (abs(u) < 14) & (abs(d) < 10)
        if ok is not None: use &= ok[cut]
        val = v[cut][use]; b4 = np.round(d[use] * 4).astype(int) + 40
        cnt = np.bincount(b4, minlength=81); esf = np.bincount(b4, val, minlength=81) / np.maximum(cnt, 1)
        if (cnt[4:77] < 2).any(): continue
        esf = esf[4:77]
        if esf[-1] < esf[0]: esf = esf[::-1]
        lo, hi = esf[:12].mean(), esf[-12:].mean(); step = hi - lo
        if step < .05 or hi > .9 or step < .25 * hi or max(esf[:12].std(), esf[-12:].std()) > .06 * step: continue
        noise = np.sqrt(np.mean((val - np.interp(d[use], (np.arange(73) - 36) / 4, esf if (np.bincount(b4, val, minlength=81) / np.maximum(cnt, 1))[4] <= (np.bincount(b4, val, minlength=81) / np.maximum(cnt, 1))[76] else esf[::-1])) ** 2)) / step
        if noise > .08: continue
        lsf = np.diff(esf); at = (np.arange(72) - 35.5) / 4; win = np.clip((9 - abs(at)) / 3, 0, 1); lsf = lsf * win
        M = lambda F: abs((lsf * np.exp(-2j * np.pi * F * at)).sum()) / lsf.sum() / np.sinc(F / 4) ** 1     # quarter-pixel steps blur a little themselves
        m15 = M(.15)
        if not .005 < m15 < 1.6: continue
        s2 = -np.log(min(m15, 1)) / (2 * np.pi ** 2 * .0225)
        out.append((np.hypot(y - H / 2, x - W / 2) / np.hypot(H / 2, W / 2), np.sqrt(max(0, s2 - 1 / 12)), m15, max(esf.max() - hi, lo - esf.min()) / step))
    return np.array(out)


def tell(name, e, extra=''):
    if len(e) < 8: return print(f'{name:<30} {len(e)} clean edges, too few {extra}', flush=True)
    q = lambda z: '/'.join(f'{np.percentile(z[:, 1], p):.2f}' for p in (10, 25, 50)) + f' ({len(z)})' if len(z) > 7 else '-'
    print(f"{name:<30} all {q(e)}  middle {q(e[e[:, 0] < .4])}  corners {q(e[e[:, 0] > .7])}  contrast left at 0.15: best tenth {np.percentile(e[:, 2], 90):.2f}, half {np.median(e[:, 2]):.2f}  overshoot {np.median(e[:, 3]) * 100:.0f}% {extra}", flush=True)


def test(folder):
    HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../../chart')); import pretend as P
    os.makedirs(folder, exist_ok=True); rng = np.random.default_rng(3); rgb = np.full((260, 360, 3), 128, np.uint8)
    for _ in range(330):
        y, x = rng.integers(0, 240), rng.integers(0, 340); rgb[y:y + rng.integers(8, 40), x:x + rng.integers(8, 40)] = rng.integers(40, 235)
    print('SIMULATED: pretend photos of rectangles, blur as --blur, sharpest tenth/quarter/half')
    for ext, more in (('dng', []), ('heic', ['--contrast', '0.8', '--sharpen', '0.6']), ('heic', ['--contrast', '0.8', '--sharpen', '1.5'])):
        for b in (.5, .8, 1.1, 1.5, 2.2):
            f = os.path.join(folder, f'rect5-{b}{more[-1] if more else ""}.{ext}')
            if not os.path.exists(f): P.pretend(P.arguments().parse_args([f, '--sub', '5', '--ss', '15', '--m', '5', '--blur', str(b), '--sensor', '2016', '1512', '--rotate', '7'] + more), rgb)
            tell(f'{ext} {more[-1] if more else "raw":>4} blur {b}', edges(*load(f)))


if __name__ == '__main__':
    if sys.argv[1] == '--test': test(sys.argv[2])
    else:
        for p in sys.argv[1:]: tell(os.path.basename(p), edges(*load(p)))
