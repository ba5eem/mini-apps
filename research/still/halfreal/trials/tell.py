#!/usr/bin/env python3
"""How much do the pixels tell of a cell, if a straight sum of them is all that may be used?  A yardstick for ways to prepare a photo, not a limit.  HALF REAL, computed with the true cells.

    HALFREAL=.. python3 tell.py PHOTO (without .heic; from trial.py) OUT.jsonl WAY [WAY ...]

As ../domain.py, but with fewer places (9 x 9, .45 of a cell apart): learnt on four fifths of the cells, judged on the rest, for each of 3 x 3 parts of the picture; bits of 9 a cell, the three colours together.
WAY    light        the file's numbers turned into light, what the reader does        numbers   the numbers as they are, the cells as numbers too
       undo-K       ../undo.py with the kernel of w (14 Pro 0.5x), m (14 Pro 1x), u (XR and 13 1x)        undo-K-once   the same without putting the kernel back on in light
       undo-K-even  with the noise made even in its place
       undo-K*1.15  the kernel stretched: as if it were so many times as wide
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import photo as P, undo as U                                                          # noqa: E402


def stretched(M, k):
    x = np.linspace(0, 1, len(M)); return np.stack([[np.interp(np.minimum(x * k, 1), x, M[:, a, b]) for b in range(3)] for a in range(3)]).transpose(2, 0, 1)


def seen(n, way, cell, where):
    if way in ('light', 'numbers'):
        return U.light(n).astype(np.float32) if way == 'light' else n
    _, k, *more = way.split('-'); k, wide = (k.split('*') + ['1'])[:2]
    p = U.Phone(stretched(U.means(P.REAL)[k], float(wide)), U.left_over(P.REAL, k), cell, 'even' if 'even' in more else 'phone'); L = p.lighten(n)
    return L if 'once' in more else p.finish(L, where)


def bits(img, g, num, inlight):
    v, u = [a.ravel().astype(float) for a in np.mgrid[0:375, 0:375]]; F = []
    for a in np.arange(-4, 5) * .45:
        for b in np.arange(-4, 5) * .45:
            at = g(u + b, v + a).T
            F.append(np.stack([ndi.map_coordinates(img[..., c], at, order=1, mode='nearest') for c in range(3)], -1).astype(np.float32))
    F = np.concatenate(F, -1); test = np.random.default_rng(5).random(len(F)) < .2; part = (v // 125 * 3 + u // 125).astype(int); Y = U.light(num) if inlight else num; out = []
    for k in range(9):
        tr, te = (part == k) & ~test, (part == k) & test; mx, my = F[tr].mean(0), Y[tr].mean(0); A = (F[tr] - mx).astype(float); G = A.T @ A
        W = np.linalg.solve(G + 1e-5 * np.trace(G) / len(G) * np.eye(len(G)), A.T @ (Y[tr] - my)); e = Y[te] - my - (F[te] - mx) @ W
        out.append([.5 * np.log2(np.linalg.det(np.cov(Y[te].T)) / np.linalg.det(np.cov(e.T)))] + list(.5 * np.log2(Y[te].var(0) / e.var(0))))
    o = np.array(out); return dict(bits=round(float(o[:, 0].mean()), 2), middle=round(float(o[4, 0]), 2), corners=round(float(o[[0, 2, 6, 8], 0].mean()), 2), each=o[:, 1:].mean(0).round(2).tolist())


if __name__ == '__main__':
    import pillow_heif
    pillow_heif.register_heif_opener()
    at, out, *ways = sys.argv[1:]
    s = json.load(open(at + '.facts')); H = P.halfreal(); N = H.load('near', '..', 'zoom', 'check', 'near.py'); m = N.load(s['phone']); m.W, m.H, m.FOCAL = 4032, 3024, s['f']
    D = H.load('domain', 'domain.py'); g, off = D.places(m, s); n = np.asarray(Image.open(at + '.heic').convert('RGB')).astype(np.float32) / 255
    seed, size = os.path.basename(at).split('-')[0], os.path.basename(at).split('-')[4]; book = N.camera.module('cellcode', 'stronger', 'cellcode.py')
    code = book.make(size, open(at + '.truth', 'rb').read()).reshape(-1, 3) / 255.
    from PIL import ImageDraw
    t = np.linspace(0, 375, 40); z = 0 * t; y, x = g(np.r_[t, z + 375, t[::-1], z], np.r_[z, t, z + 375, t[::-1]]).T; im = Image.new('1', n.shape[1::-1]); ImageDraw.Draw(im).polygon(list(zip(x, y)), fill=1); where = np.array(im)
    for w in ways:
        line = dict(photo=os.path.basename(at), way=w, **bits(seen(n, w, s['pixels_a_cell'], where), g, code, w != 'numbers')); print(json.dumps(line), flush=True); open(out, 'a').write(json.dumps(line) + '\n')
