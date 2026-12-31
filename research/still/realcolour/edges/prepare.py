#!/usr/bin/env python3
"""Step 1.  Lays the shown picture on the photo, tile by tile, undoes the photo's colour mix and tone curve, and keeps the tiles outside the repository for steps 2 and 3.

    python3 -I prepare.py FOLDER-OF-PHOTOS FOLDER-FOR-TILES name [name ...]      name_photo.jpg and name_shown.jpg must be in the first folder

Three kinds of tiles of 256 x 256 are taken, none nearer than 192 to another of its kind:
  colour    the 24 with the most colour detail (R - Y and B - Y, .04 to .2 cycles a pixel) in the shown picture
  edges     the 12 with the most edges where colour changes and brightness hardly does
  middling  12 drawn at random (seed: the photo's name) of those with brightness detail of .5 to 4% of white and a mean brightness of 5 to 70%
A tile is kept if the two agree in brightness: correlation over .75 at .02 to .08 cycles and over .25 at .08 to .18.
"""
import os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
import lib as L


def pure(shown, S, step=128):
    """How much of each tile is an edge between two colours of nearly the same brightness."""
    q = shown @ L.TO.T
    g = [np.hypot(ndi.gaussian_filter1d(ndi.gaussian_filter1d(q[..., k], 1, axis=0), 1, axis=1, order=1), ndi.gaussian_filter1d(ndi.gaussian_filter1d(q[..., k], 1, axis=1), 1, axis=0, order=1)) for k in range(3)]
    c = np.maximum(g[1], g[2])
    m = ((c > .012) & (g[0] < .25 * c)).astype(np.float32)
    s = np.pad(m.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    a, b = S[:, 0].astype(int), S[:, 1].astype(int)
    return s[a + L.T, b + L.T] - s[a, b + L.T] - s[a + L.T, b] + s[a, b]


def prepare(photo, shown, name, sizes=(24, 12, 12)):
    S = L.spots(shown)
    colour = np.hypot(S[:, 3], S[:, 4])
    e = pure(shown, S)
    e = np.where(e > 60, e, -np.inf)
    r = np.random.default_rng(int.from_bytes(name.encode()[-8:], 'little'))
    ok = (S[:, 2] > .005) & (S[:, 2] < .04) & (S[:, 5] > .05) & (S[:, 5] < .7)
    m = np.where(ok, r.random(len(S)), -np.inf)
    kinds, got = {}, {}
    for kind, by, n in zip(('colour', 'edges', 'middling'), (colour, e, m), sizes):
        for i in L.pick(S, by, n):
            kinds.setdefault(i, set()).add(kind)
    for i in kinds:
        t = L.tile(photo, shown, int(S[i, 0]), int(S[i, 1]))
        if t is not None and t[2][0] > .75 and t[2][1] > .25:
            got[i] = t
    if len(got) < 6:
        return None
    mix = L.Mix(list(got.values()))
    H, W = photo.shape[:2]
    keep = list(got)
    return dict(P=np.stack([mix.use(got[i][0]) for i in keep]).astype(np.float16), X=np.stack([got[i][1] for i in keep]).astype(np.float16), at=S[keep][:, :2], detail=S[keep][:, 2:],
                kinds=np.array(['+'.join(sorted(kinds[i])) for i in keep]), agree=np.array([got[i][2] for i in keep]), ripple=np.array([got[i][3] for i in keep]), size=np.array([H, W]),
                M=mix.M, o=mix.o, curve=np.stack([mix.at, mix.to]), left=mix.left, tried=len(kinds))


if __name__ == '__main__':
    a, b = sys.argv[1:3]
    for n in sys.argv[3:]:
        o = f'{b}/{n}.npz'
        if os.path.exists(o):
            continue
        t0 = time.time()
        r = prepare(*[L.light(f'{a}/{n}_{t}.jpg') for t in ('photo', 'shown')], n)
        if r is None:
            print(f'{n}: too few tiles agree', flush=True)
            continue
        np.savez(o, **r)
        M = r['M'] / np.abs(r['M']).max()
        print(f"{n}: {len(r['at'])} of {r['tried']} tiles, agreement {np.median(r['agree'], 0).round(2).tolist()}, small shifts used in {(r['ripple'] > 0).sum()}, mix left {r['left']:.3f}, M {M.round(2).tolist()}, {time.time() - t0:.0f} s", flush=True)
