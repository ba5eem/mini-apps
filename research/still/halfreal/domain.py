#!/usr/bin/env python3
"""Should a reader look for straight sums in light, or on the numbers of the file?  From a photo of our picture whose cells are known, each cell is worked out from the photo's pixels round it by a straight sum,
learnt on four fifths of the cells and judged on the rest: once with everything in light (what today's reader does), once with everything on the numbers, and mixed.

    python3 domain.py CAMERA CELLS.npy SEED OUT.jsonl [screen=.. name=value ...]          CAMERA: near-close, near-main, or a lens of halfreal.py

HALF REAL (near-...: SIMULATED).  Pixels are taken at 13 x 13 places a third of a cell apart round the cell's true middle; the sums are learnt for each of 3 x 3 parts of the picture.
bits: half the logarithm of how much smaller the error is than the spread of the cells, the three colours together: about what the pixels tell of a cell that way, of 9, before any help from guesses at its neighbours.
"""
import json, os, sys, tempfile
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import halfreal as H                                                                  # noqa: E402


def places(m, s):
    """cell middles -> places in the photo, by a stiff polynomial through the camera's own rays"""
    seat = m.Seat(s); half = m.half_mm(s); c = seat.corners(half)
    x, y = np.arange(max(0, c[:, 0].min() - 20), min(4032, c[:, 0].max() + 20), 24.), np.arange(max(0, c[:, 1].min() - 20), min(3024, c[:, 1].max() + 20), 24.)
    sx, sy = seat.look(x[None], y[:, None])[:2]
    X, Y = np.meshgrid(x, y); q = (np.abs(sx) < 1.06 * half) & (np.abs(sy) < 1.06 * half)
    u, v = (sx / half)[q], (sy / half)[q]; D = 8
    T = lambda u, v: np.stack([u ** i * v ** j for i in range(D) for j in range(D - i)], -1)
    k = np.linalg.lstsq(T(u, v), np.c_[Y[q] - .5, X[q] - .5], rcond=None)[0]
    off = np.abs(T(u, v) @ k - np.c_[Y[q] - .5, X[q] - .5]).max()
    g = lambda u, v: T((u + .5) / 187.5 - 1, (v + .5) / 187.5 - 1) @ k                # u: column, v: row, in cells
    return g, off


def main(which, cells, seed, out, *words):
    import pillow_heif
    pillow_heif.register_heif_opener()
    code = np.load(cells); words = dict(w.split('=') for w in words)
    screen = words.pop('screen', 'desk24' if 'main' in which else 'usual')
    N = H.load('near', '..', 'zoom', 'check', 'near.py')
    phone = 'close' if 'close' in which else 'main15'; m = N.load(phone)
    if which.startswith('near-'):
        rng = np.random.default_rng([int(seed), 77]); s = N.draw(rng, screen, phone, 'near-' + phone); s.update((k, type(s[k])(v)) for k, v in words.items())
        while not N.camera.inside(m, s):
            s['mm'] *= 1.005
        p = N.camera.shoot(m, code, s, rng)[0]
    else:
        p, s = H.photo(code, int(seed), which, screen, **words); m = N.load(phone)
    with tempfile.TemporaryDirectory() as d:
        m.save(p, d + '/p.heic', s['quality']); n = np.asarray(Image.open(d + '/p.heic').convert('RGB')).astype(np.float32) / 255
    m.W, m.H, m.FOCAL = 4032, 3024, s['f']
    g, off = places(m, s)
    v, u = [a.ravel().astype(float) for a in np.mgrid[0:375, 0:375]]
    F = []
    for a in np.arange(-6, 7) / 3:
        for b in np.arange(-6, 7) / 3:
            at = g(u + b, v + a).T
            F.append(np.stack([ndi.map_coordinates(n[..., c], at, order=1, mode='nearest') for c in range(3)], -1).astype(np.float32))
    F = np.concatenate(F, -1); num = code.reshape(-1, 3) / 255.; test = np.random.default_rng(5).random(len(F)) < .2
    part = (v // 125 * 3 + u // 125).astype(int)
    line = dict(camera=which, seed=int(seed), screen=screen, words=words, places_off=round(float(off), 3))
    for name, fx, fy in (('light from light', H.light, H.light), ('numbers from numbers', lambda x: x, lambda x: x), ('light from numbers', lambda x: x, H.light),
                         ('light from both', lambda x: np.concatenate([x, H.light(x)], -1), H.light)):
        X, Y = fx(F).astype(np.float32), fy(num); bits = []
        for k in range(9):
            tr, te = (part == k) & ~test, (part == k) & test
            mx, my = X[tr].mean(0), Y[tr].mean(0); A = (X[tr] - mx).astype(float); G = A.T @ A
            W = np.linalg.solve(G + 1e-4 * np.trace(G) / len(G) * np.eye(len(G)), A.T @ (Y[tr] - my))
            e = Y[te] - my - (X[te] - mx) @ W
            bits.append(.5 * np.log2(np.linalg.det(np.cov(Y[te].T)) / np.linalg.det(np.cov(e.T))))
        line[name] = dict(bits=round(float(np.mean(bits)), 2), middle=round(float(bits[4]), 2), corners=round(float(np.mean([bits[i] for i in (0, 2, 6, 8)])), 2))
    print(json.dumps(line), flush=True); open(out, 'a').write(json.dumps(line) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
