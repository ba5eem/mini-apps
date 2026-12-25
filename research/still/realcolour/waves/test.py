#!/usr/bin/env python3
"""Tries waves.py on made-up photos whose answer is known.  SIMULATED.

    python3 -I test.py folder shown.jpg [case ...]        prints what was put in and what waves.py finds

A shown picture of the sets is taken at the screen's own pixels (every 2 photo pixels; "shrink" above 1 makes it finer
than it was) and drawn again at 2.03 photo pixels to a screen pixel, a little turned, the way the makers drew theirs
(straight lines between pixels).  From it two files are made.
  "shown":  bent a little (a smooth wobble), saved as the sets' makers saved theirs (JPEG 95, colour at half size).
  "photo":  red and blue moved beside green, colours mixed 3 x 3, brightness and colour differences blurred by known and
            different amounts, a tone curve, noise on brightness and on colour, saved the same way.
"""
import importlib.util, io, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('waves', os.path.join(HERE, 'waves.py'))
V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
J = V.J

MIX = np.array([[.80, .18, .02], [.06, .84, .08], [.01, .12, .80]])
BASE = dict(sy=.9, sr=2.0, sb=2.0, shrink=1.0, colour=1.0, beside=.67, wobble=.15, noise=.010, cnoise=.008, curve=1, mix=1, sub=2, q=95, turn=.01, moire=0, numbers=0, most_h=1700, most_w=2300)
CASES = {
    'plain': dict(beside=0, wobble=0, noise=.001, cnoise=.001, curve=0, mix=0, sub=0, q=98, turn=0),
    'same': dict(sr=.9, sb=.9), 'usual': {}, 'wide': dict(sr=3.0, sb=3.2), 'narrow': dict(sr=1.4, sb=1.6), 'soft': dict(sy=1.4, sr=2.4, sb=2.8),
    'noisy': dict(noise=.03, cnoise=.02), 'wobbly': dict(wobble=.5), 'finer': dict(shrink=1.5), 'finer-same': dict(shrink=1.5, sr=.9, sb=.9),
    'no-curve': dict(curve=0), 'no-beside': dict(beside=0), 'no-mix': dict(mix=0), 'no-half': dict(sub=0, q=98), 'no-noise': dict(noise=0, cnoise=0),      # to see which flaw does the harm
    'numbers': dict(numbers=1), 'numbers-narrow': dict(numbers=1, sr=1.4, sb=1.6), 'numbers-wide': dict(numbers=1, sr=3.0, sb=3.0),
    'moire': dict(moire=.03), 'finer-wide': dict(shrink=1.5, sr=3.0, sb=3.0), 'halfway': dict(sr=1.4, sb=1.4, sy=.7),
}


def encode(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055)


def save(v, sub, q):
    b = io.BytesIO()
    Image.fromarray(np.uint8(np.round(255 * encode(v)))).save(b, 'JPEG', quality=q, subsampling=sub)
    b.seek(0)
    return b


def sample(im, yy, xx):
    return np.stack([ndi.map_coordinates(im[..., c], [yy, xx], order=3, mode='mirror') for c in range(3)], -1).astype(np.float32)


def make(path, seed=0, **k):
    k = dict(BASE, **k)
    rng = np.random.default_rng(seed)
    im = J.light(path, True)
    if k['colour'] != 1:                                                      # more colour contrast than the picture had
        y = (im @ V.YW.astype(np.float32))[..., None]; im = np.clip(y + k['colour'] * (im - y), 0, 1)
    pitch, fine = 2.03, 2.0 * k['shrink']                                     # photo pixels to a screen pixel; picture pixels to a screen pixel
    n = [int((q - 24) / fine) for q in im.shape[:2]]
    if k['shrink'] > 1.05:
        im = np.stack([ndi.gaussian_filter(im[..., c], .6 * k['shrink'] - .5) for c in range(3)], -1)
    a, b = np.mgrid[0:n[0], 0:n[1]].astype(np.float32)
    S = sample(im, a * fine + 11.7, b * fine + 11.3)                          # one number for each screen pixel and colour
    del im
    H, W = [min(int((q - 30) * pitch), top) for q, top in zip(n, (k['most_h'], k['most_w']))]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    S = np.stack([ndi.map_coordinates(S[..., c], [(yy + k['turn'] * xx) / pitch + 3, (xx - k['turn'] * yy) / pitch + 3 + k['turn'] * H / pitch], order=1, mode='mirror') for c in range(3)], -1).astype(np.float32)
    wob = [ndi.gaussian_filter(rng.normal(size=(H, W)).astype(np.float32), 90) for _ in range(2)]
    wob = [k['wobble'] * w / w.std() for w in wob]
    shown = sample(S, yy + wob[0] + 3.3, xx + wob[1] - 2.6) if k['wobble'] else S
    M = MIX if k['mix'] else np.eye(3)
    b = k['beside']
    Q = np.stack([S[..., 0] if not b else ndi.shift(S[..., 0], (0, b), order=3, mode='mirror'), S[..., 1],
                  S[..., 2] if not b else ndi.shift(S[..., 2], (0, -b), order=3, mode='mirror')], -1)
    O = (Q @ (V.OPP @ M).T.astype(np.float32))
    N = k['numbers']                                                          # 1: the phone smooths colour in its numbers (Cb, Cr), after the tone curve, as phones do; 0: in light
    O = np.stack([ndi.gaussian_filter(O[..., c], s) for c, s in enumerate((k['sy'],) * 3 if N else (k['sy'], k['sr'], k['sb']))], -1)
    e = rng.normal(size=O.shape).astype(np.float32)
    O += np.stack([k['noise'] * e[..., 0]] + [k['cnoise'] * 1.0 * ndi.gaussian_filter(e[..., c], .8) / .35 for c in (1, 2)], -1)
    if k['moire']:                                                            # slanted coloured stripes that come and go, not in the shown picture
        O[..., 1] += k['moire'] * np.cos(2 * np.pi * (.05 * xx + .03 * yy + 6 * np.sin(yy / 300)))
        O[..., 2] += k['moire'] * np.sin(2 * np.pi * (.04 * xx - .05 * yy + 5 * np.sin(xx / 280)))
    P = O @ V.UNOPP.T.astype(np.float32)
    if k['curve']:                                                            # darker shadows, a soft shoulder
        P = np.clip(P, 0, None); P = P ** 1.15 * (1.35 - .35 * P)
    if N:
        P = encode(P); y = P @ np.array([.299, .587, .114], np.float32)
        P = np.stack([y + ndi.gaussian_filter(P[..., 0] - y, np.sqrt(k['sr'] ** 2 - k['sy'] ** 2)), 0 * y, y + ndi.gaussian_filter(P[..., 2] - y, np.sqrt(k['sb'] ** 2 - k['sy'] ** 2))], -1)
        P[..., 1] = (y - .299 * P[..., 0] - .114 * P[..., 2]) / .587
        P = np.clip(P, 0, 1); P = np.where(P <= .04045, P / 12.92, ((P + .055) / 1.055) ** 2.4).astype(np.float32)
    f = V.MID                                                                 # what waves.py should find: 1 at the coarsest, like there
    G = np.stack([V.OPP @ np.linalg.inv(M) @ V.UNOPP @ np.diag([V.gauss(q, s) for s in (k['sy'], k['sr'], k['sb'])]) @ V.OPP @ M @ V.UNOPP for q in f])
    G = np.stack([np.linalg.solve(G[:2].mean(0), h) for h in G])
    return save(P, k["sub"], k["q"]), save(shown, k["sub"], k["q"]), G


if __name__ == '__main__':
    folder, path, cases = sys.argv[1], sys.argv[2], sys.argv[3:] or list(CASES)
    show = lambda G, k: ' '.join(f'{np.interp(q, V.MID, G[:, k, k]):.2f}' for q in (.05, .1, .15, .2, .25, .3))
    for name in cases:
        a, b, G = make(path, **CASES[name])
        r = V.measure(J.light(a), J.light(b, True), planes=J.planes(a) if CASES[name].get('sub', 2) == 2 else None)
        if 'data' not in r:
            print(name, 'too few tiles', r); continue
        q = V.summary(r, n_boot=12); F = np.array(q['G'])
        t = {n: V.sigma(G[:, k, k], V.TOP[k])[0] for k, n in enumerate(('Y', 'RY', 'BY'))}
        print(f"{name:<17} tiles {q['tiles']:2d}  put in: Y {t['Y']:.2f} R-Y {t['RY']:.2f} B-Y {t['BY']:.2f}   found: Y {q['sigma']['Y']:.2f} R-Y {q['sigma']['RY']:.2f} (+-{q['sigma_err']['RY']:.2f}) B-Y {q['sigma']['BY']:.2f} (+-{q['sigma_err']['BY']:.2f})"
              f"   red beside {np.round(q['red_beside'], 2)} blue {np.round(q['blue_beside'], 2)}")
        for k, n in enumerate(('Y  ', 'R-Y', 'B-Y')):
            print(f'     {n} at .05 .1 .15 .2 .25 .3   put in {show(G, k)}   found {show(F, k)}')
        if q['steps']:
            for n, k in (('Cb', 2), ('Cr', 1)):
                z = q['steps'][n]
                print(f"     {n}  at {' '.join(f'{v:.3f}' for v in V.ST.CENTRE)}   put in {' '.join(f'{np.interp(v, V.MID, G[:, k, k]):.3f}' for v in V.ST.CENTRE)}   found {' '.join(f'{v:.3f}' for v in z['h'])}   sigma {z['sigma']:.2f} (+-{z['sigma_err']:.2f})")
        rm = lambda c, lo, hi: np.sqrt(sum(np.array(q['N'])[i, c, c] * np.pi * (V.EDGES[i + 1] ** 2 - V.EDGES[i] ** 2) for i in range(V.NR) if lo <= V.MID[i] < hi))
        print('     not explained, rms, .024-.05 .05-.10 .10-.20 .20-.32:  ' + '   '.join(n + ' ' + ' '.join(f'{100 * rm(k, lo, hi):.2f}%' for lo, hi in ((.024, .05), (.05, .10), (.10, .20), (.20, .32))) for k, n in enumerate(('Y', 'R-Y', 'B-Y'))), flush=True)
