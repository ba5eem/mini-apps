#!/usr/bin/env python3
"""NOT USED: it calls far too much "left over" (30% of the brightness), because it does not know where the screen's own
pixels lie, and because the shown picture is not known pixel for pixel.  even.py looks at even parts instead.

What a real phone photo of a real screen holds besides the picture that was shown: noise, moire, the phone's own
processing, saving with loss, and whatever a straight-line model of blur and colour cannot explain.

    python3 leftover.py photo.jpg shown.jpg out.npz

The photo and the shown picture come from a published set (../real/fetch.py gets them; they are not kept here).
  1 The shown picture is laid over the photo: tiles are lined up one by one (../real/softness.py), and a smooth surface
    is put through where they landed.  From there each tile is lined up again by itself.
  2 Tile by tile, each colour of the photo is explained as well as possible from the three colours of the shown picture,
    7 x 7 pixels round each place, plus a light that changes slowly over the tile.  That is blur, sharpening and colour
    mixing, whatever they were.
  3 What is left over is divided by the local brightness.  It is saved, with how much it varies.
Tiles darker than a tenth of white are left out: noise counts for more there, and a code has no such large dark areas.
"""
import os, sys
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'real'))
import softness as sf

T, R = 256, 3


def rgb_light(path):
    from PIL import Image
    v = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).astype(np.float32)


def surface(photo, shown):
    """Displacement (down, across) of the shown picture as a smooth function of the place in the photo."""
    H, W = photo.shape
    spl = ndi.spline_filter(shown, order=5, output=np.float32)
    at, d = [], []
    for y0 in np.linspace(40, H - T - 40, 9).astype(int):
        for x0 in np.linspace(40, W - T - 40, 12).astype(int):
            Y, X = photo[y0:y0 + T, x0:x0 + T], shown[y0:y0 + T, x0:x0 + T]
            if X.std() < 0.01 or Y.std() < 0.01:
                continue
            dy, dx, _ = sf.shift_of(Y, X)
            if max(abs(dy), abs(dx)) > 60:
                continue
            p = np.array([-dy, 0, 0, -dx, 0, 0], float)
            for soft, extra in ((4, 0), (2, 0), (1.2, 1.0)):
                p = sf.lie(Y, spl, y0, x0, p, soft, extra)
                if p is None:
                    break
            if p is None or np.abs(p).max() > 90:
                continue
            X = sf.lay(spl, y0, x0, p)
            if X is None or np.corrcoef(ndi.gaussian_filter(X, 2).ravel(), ndi.gaussian_filter(Y, 2).ravel())[0, 1] < 0.97:
                continue
            at.append((y0 + T / 2 - .5, x0 + T / 2 - .5)); d.append((p[0], p[3]))
    at, d = np.array(at), np.array(d)
    norm = lambda y, x: ((y - H / 2) / (H / 2), (x - W / 2) / (H / 2))
    ex = [(i, j) for i in range(6) for j in range(6 - i)]
    terms = lambda y, x: np.stack([norm(y, x)[0] ** i * norm(y, x)[1] ** j for i, j in ex], -1)
    A, on = terms(at[:, 0], at[:, 1]), np.ones(len(at), bool)
    for _ in range(6):
        c = np.linalg.lstsq(A[on], d[on], rcond=None)[0]
        e = np.hypot(*(d - A @ c).T)
        on = e < max(3 * np.median(e[on]), 0.05)
    print(f'  laid over with {on.sum()} of {len(on)} tiles, off by {np.sqrt((e[on] ** 2).mean()):.3f} pixels', flush=True)
    return lambda y, x: terms(y, x) @ c


def shifted(each, y0, x0, p):
    """The shown picture where parameters p put it (sf.lay's rule), R pixels wider all round than the tile."""
    H, W = each[0].shape
    t = np.arange(-R, T + R, dtype=float)
    y, x = np.meshgrid(t, t, indexing='ij')
    u, v = (x - T / 2 + .5) / (T / 2), (y - T / 2 + .5) / (T / 2)
    yy, xx = y0 + y + p[0] + p[1] * u + p[2] * v, x0 + x + p[3] + p[4] * u + p[5] * v
    a, b, c, d = int(yy.min()) - 12, int(yy.max()) + 13, int(xx.min()) - 12, int(xx.max()) + 13
    if a < 0 or c < 0 or b > H or d > W:
        return None
    return np.stack([ndi.map_coordinates(s[a:b, c:d], [yy - a, xx - c], order=5, prefilter=False, mode='nearest') for s in each], -1).astype(np.float32)


def leftover(photo, shown):
    L = np.array([.21, .72, .07], np.float32)
    H, W, _ = photo.shape
    move = surface(photo @ L, shown @ L)
    spl = ndi.spline_filter(shown @ L, order=5, output=np.float32)
    each = [ndi.spline_filter(shown[:, :, c], order=5, output=np.float32) for c in range(3)]
    num, den = np.zeros_like(photo), np.zeros((H, W), np.float32) + 1e-6
    win = np.outer(np.hanning(T + 2)[1:-1], np.hanning(T + 2)[1:-1]).astype(np.float32)
    used, explained = 0, []
    for y0 in range(R, H - T - R, T // 2):
        for x0 in range(R, W - T - R, T // 2):
            Y = photo[y0:y0 + T, x0:x0 + T]
            mean = ndi.gaussian_filter(Y, (12, 12, 0))
            if np.median(mean @ L) < 0.10:
                continue
            p0 = move(np.array([y0 + T / 2 - .5]), np.array([x0 + T / 2 - .5]))[0]
            p = np.array([p0[0], 0, 0, p0[1], 0, 0])
            for soft in (3, 1.5, 0.7):                      # each tile lined up by itself: the surface is only the start
                q = sf.lie(Y @ L, spl, y0, x0, p, soft)
                p = q if q is not None and np.hypot(q[0] - p0[0], q[3] - p0[1]) < 6 and np.abs(q[[1, 2, 4, 5]]).max() < 6 else p
            laid = shifted(each, y0, x0, p)
            if laid is None:
                continue
            P = np.lib.stride_tricks.sliding_window_view(laid, (2 * R + 1, 2 * R + 1), (0, 1)).reshape(T * T, -1)
            slow = np.stack([sf.U ** i * sf.V ** j for i in range(4) for j in range(4 - i)], -1).reshape(T * T, -1)
            A = np.concatenate([P, slow, slow[:, 1:6] * P.reshape(T * T, 3, -1).mean((1, 2))[:, None]], 1).astype(np.float64)
            G = A.T @ A
            G[np.diag_indices(len(G))] += 1e-6 * np.trace(G) / len(G)
            fit = (A @ np.linalg.solve(G, A.T @ Y.reshape(-1, 3))).reshape(T, T, 3)
            r = (Y - fit) / np.maximum(mean, 0.05)
            num[y0:y0 + T, x0:x0 + T] += (r * win[:, :, None]).astype(np.float32)
            den[y0:y0 + T, x0:x0 + T] += win
            used += 1
            explained.append(1 - ((Y - fit) ** 2).sum() / ((Y - Y.mean((0, 1))) ** 2).sum())
    out = num / den[:, :, None]
    print(f'  {used} tiles used; the shown picture explains {np.median(explained):.3f} of the photo in the middle tile', flush=True)
    return out, den > 0.02


if __name__ == '__main__':
    photo, shown = rgb_light(sys.argv[1]), rgb_light(sys.argv[2])
    r, ok = leftover(photo, shown)
    b = r[ok]
    print(f'  {os.path.basename(sys.argv[1])}: left over, as a share of the local brightness: {(100 * b.std(0)).round(2).tolist()} % (red, green, blue) over {100 * ok.mean():.0f}% of the photo')
    np.savez(sys.argv[3], r=(np.clip(r, -1, 1) * 32000).astype(np.int16), ok=ok)
