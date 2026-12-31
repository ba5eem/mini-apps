#!/usr/bin/env python3
"""Puts what was measured into one small file of numbers, kernels.json, that halfreal.py uses.

    python3 -I build.py FOLDER-OF-REAL OUT.json [c_ p_ ...]        FOLDER holds NAME-k.npz from measure.py; other cameras than the three real ones may be asked for (pretend: c_, p_, pu_)

For each camera (w_: 14 Pro at 0.5x, m_: 14 Pro at 1x, u_: XR and 13 at 1x), everything on the numbers of the file, as Y, R - Y, B - Y:
  mid      how much of each of the shown three comes through into each of the photo's three, at 0, 1/32 ... 1/2 cycles a pixel, within 700 pixels of the middle (least squares over all tiles; direction ignored)
  sides    how much softer brightness gets outwards and across: angle off the axis, tiles, the two sigmas on top of the innermost ring's (pixels of the photo; negative: sharper), height against it
  still    what is left over where nothing is shown: its strength at each fineness (mean square a cycle^2, 3 x 3)
  grows    how much more is left over at each fineness for each unit of detail in the shown picture (its mean square between .03 and .21 cycles a pixel): from brightness, and from the two colours together
  ramps    how light the photo is (as light, white = 1) where a grey is shown: the middle photo, and those a quarter of the way from both ends.  mix: how the three colours run into each other
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.optimize import nnls
from measure import NF1, NF2
from rings import split, gather
W2 = (np.hanning(128) ** 2).sum() ** 2
FOCAL = dict(w_=1586., m_=3000., u_=3000., c_=1586., c_i=1586., p_=3000., pu_=3000.)


def radial(S):
    """(17, 17, 21) by outwards and across -> (17, 21) by fineness"""
    o, a = np.meshgrid(np.arange(NF2), np.arange(NF2), indexing='ij')
    j = np.round(np.hypot(o, a)).astype(int); ok = j < NF2
    return np.stack([np.bincount(j[ok], S[ok, p].real, NF2) + 1j * np.bincount(j[ok], S[ok, p].imag, NF2) for p in range(21)], -1)


def extra(H, R, A, o, a):
    """How much softer than R is H, outwards and across?  H = height x R x bell; sigmas may come out negative, which says sharper.  (Fitting a bell to H itself fails for small differences: a sharpened
    photo's curve is no bell.)"""
    from scipy.optimize import least_squares
    q = (np.hypot(o, a) < .3) & (np.hypot(o, a) > .02); w = np.sqrt(A[q]); w = w / w.max(); f = lambda e: np.exp(np.clip(-2 * np.pi ** 2 * (e[1] * o[q] ** 2 + e[2] * a[q] ** 2), -30, 3))
    e = least_squares(lambda e: w * (H[q] - e[0] * R[q] * f(e)), (1., .1, .1), bounds=((.1, -2, -2), (4, 60, 60))).x
    return [float(np.sign(v) * np.sqrt(abs(v))) for v in e[1:]] + [float(e[0])]


def one(folder, pre):
    T, names = gather(folder, [pre])
    if T is None:
        return None
    H, _, _ = split(radial(T['ring'][:3].sum(0)))
    mid = np.real(H)
    # sides: against the innermost ring that has enough tiles
    o, a = np.meshgrid(np.arange(NF2) / 32, np.arange(NF2) / 32, indexing='ij')
    sides, R = [], None
    for r in range(len(T['nring'])):
        if T['nring'][r] < 12:
            continue
        h, _, A = split(T['ring'][r])
        R = np.real(h[..., 0, 0]) if R is None else R
        sides.append([float(np.degrees(np.arctan(T['far'][r] / T['nring'][r] / FOCAL[pre]))), float(T['nring'][r])] + extra(np.real(h[..., 0, 0]), R, A[..., 0], o, a))
    # what is left over, against how strong the picture is
    f = np.arange(NF1) / (NF1 - 1) / 2
    ring = np.maximum(np.arange(NF1) * 2 * np.pi * 2, 1)                              # so many places of the transform in a ring, roughly
    zs = [np.load(f'{folder}/{k}-k.npz') for k in names]
    S, n = [np.concatenate([np.concatenate([z['kind'].sum(1), z['colour']]) for z in zs]), np.concatenate([np.r_[z['nkind'].sum(1), z['ncolour']] for z in zs])]
    keep = n >= 8                                                                     # a point: the tiles of one photo that are about as busy (or as coloured)
    S = S[keep].astype(complex); n = n[keep]
    _, N, A = split(S)
    N, A = np.real(np.einsum('nfcc->nfc', N)) * 2 / n[:, None, None] / W2 / 128 ** 2, A * 2 / n[:, None, None] / W2 / 128 ** 2          # mean squares that lie in each ring
    X = np.stack([np.ones(len(n)), A[:, 2:14, 0].sum(1), A[:, 2:14, 1:].sum((1, 2))], 1)
    still, gy, gc = np.zeros((NF1, 3)), np.zeros((NF1, 3)), np.zeros((NF1, 3))
    for i in range(NF1):
        s = slice(max(0, i - 2), i + 3)                                               # five rings together
        for c in range(3):
            y = N[:, s, c].sum(1); m = np.full(len(y), np.median(y)); k = np.sqrt(n)
            for _ in range(40):                                                       # judged by the share by which a point is missed; far-off points count less, so that no single photo makes the law
                e = np.log(np.maximum(y, 1e-14) / m); w = np.sqrt(np.minimum(k, 10) / (1 + np.abs(e) / .3)) / m
                q = nnls(X * w[:, None], y * w)[0]; m = .5 * m + .5 * np.maximum(X @ q, 1e-12)
            still[i, c], gy[i, c], gc[i, c] = q / (min(NF1, i + 3) - max(0, i - 2))
    cross = np.real(split(S.sum(0))[1])
    d = np.sqrt(np.einsum('fcc->fc', cross)); cross = cross / (d[:, :, None] * d[:, None] + 1e-30)
    L = np.linspace(0, 1, 33) ** 2.2                                                  # shown greys, as light
    ramps, mixes = [], []
    for z in zs:                                                                      # curve^-1(photo) = M shown + o, turned round: what the photo has (as light) where grey L is shown
        to, at = z['to'], z['at']
        v = L[:, None] * z['M'].sum(1)[None] + z['o'][None]
        lo, hi = np.clip((to[1] - to[0]) / (at[1] - at[0]), .2, 3), np.clip((to[-1] - to[-2]) / (at[-1] - at[-2]), .3, 6)
        p = np.interp(v, to, at); p = np.where(v < to[0], at[0] + (v - to[0]) / lo, np.where(v > to[-1], at[-1] + (v - to[-1]) / hi, p))
        ramps.append(p.mean(1)); mixes.append(z['M'] / z['M'].sum(1, keepdims=True))
    return dict(pairs=len(names), tiles=float(T['nring'].sum()), mid=mid.round(4).tolist(), sides=np.round(sides, 4).tolist(), still=still.tolist(), grows_y=gy.round(5).tolist(), grows_c=gc.round(5).tolist(),
                cross=cross.round(3).tolist(), shown=L.round(5).tolist(), ramps=np.clip(np.percentile(ramps, [25, 50, 75], 0), 0, None).round(4).tolist(), mix=np.median(mixes, 0).round(4).tolist())


if __name__ == '__main__':
    out = {k: one(sys.argv[1], k) for k in (sys.argv[3:] or ('w_', 'm_', 'u_'))}
    json.dump({k: v for k, v in out.items() if v}, open(sys.argv[2], 'w'))
    f = np.arange(NF1) / 64
    for k, v in out.items():
        if not v:
            continue
        print(f"\n{k}: {v['pairs']} pairs, {v['tiles']:.0f} tiles")
        m = np.array(v['mid'])
        print('  through, at 1/32 cycles steps: Y ', m[:13, 0, 0].round(2)); print('     R-Y', m[:13, 1, 1].round(2)); print('     B-Y', m[:13, 2, 2].round(2)); print('     Y into R-Y', m[:13, 1, 0].round(2), 'into B-Y', m[:13, 2, 0].round(2))
        print('  sides: degrees, tiles, extra outwards, across, height:', '; '.join(' '.join(f'{x:.2f}' for x in q) for q in v['sides']))
        print('  still, % of white in .08 to .16:', (100 * np.sqrt(np.array(v['still'])[5:11].sum(0))).round(2), ' share of the detail shown that comes on top, all finenesses: of brightness', np.array(v['grows_y'])[2:].sum(0).round(4), 'of colour', np.array(v['grows_c'])[2:].sum(0).round(4))
        print('  photo light where .05 .2 .5 .8 1 of white is shown:', np.interp([.05, .2, .5, .8, 1], v['shown'], v['ramps'][1]).round(3), 'mix', v['mix'])
