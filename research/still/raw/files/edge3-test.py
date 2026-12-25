#!/usr/bin/env python3
"""Is edge3.py right?  Pretend bare raw photos of known blur, made by the project's own close-up camera (../../nearer/close.py with the
red= and blue= of ../../nearer/verify/harsh.py).  SIMULATED.

    python3 edge3-test.py FOLDER [numbers of trials] [again] > results/edge3-test.txt

In front of the pretend camera, in place of a code: tilted grey squares on a fine screen without stripes (stripes would shift the colours).  The
photo is a smaller sensor, 1600 x 1200, with the same angles as the real one, so the blur grows towards the corners as in the full photo.
"""
import os, sys, json
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'nearer', 'verify')]
import edge3, harsh
XT = np.array([[1.00, .25, .03], [.13, 1.00, .28], [.02, .22, 1.00]])          # ../../../chart/pretend.py: what each colour of photosite sees
XT /= XT.sum(1, keepdims=True)
folder = sys.argv[1]
os.makedirs(folder, exist_ok=True)
W, H = 1600, 1200
SHARE = W / 4032


def squares(m, colour=False, seed=0):
    """Tilted squares, a cell being 1/m of a photosite.  colour: grey at half of the edges, brown, green and blue-ish at the others."""
    h, w = int(H / m * 1.25), int(W / m * 1.25)
    v = np.full((h, w, 3), 225, np.uint8)
    Y, X = np.mgrid[0:h, 0:w]
    s, rng = int(130 / m), np.random.default_rng(seed)
    for i in range(h // s + 1):
        for j in range(w // s + 1):
            a = np.deg2rad(4 + 7 * ((i * 7 + j * 3) % 12))
            sl = np.s_[i * s:(i + 1) * s, j * s:(j + 1) * s]
            y, x = Y[sl] - (i + .5) * s, X[sl] - (j + .5) * s
            u, q = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)
            col = np.array([120, 120, 120]) if not colour or rng.random() < .5 else rng.integers(60, 170, 3)
            v[sl][(np.abs(u) < .3 * s) & (np.abs(q) < .3 * s)] = col
    return v


def photo(seed, colour=False, **more):
    m = .5
    D = harsh.load(seed)
    make = D['make']
    old = make.real_screen
    make.real_screen = lambda code, per, sub, uneven, rng, rescale: old(code, 2, 1, uneven, rng, 1.0)          # two samples to a cell and no stripes
    s = dict(cell=.2, sub=1, rescale=1.0, lcd=(0, 0, 0), glass=0.)
    a = dict(D['USUAL'], **D['CAMERAS']['wide'])
    a.update(f=1586 * SHARE, m=m, wide=W, high=H, raw=True, tiltx=1.0, tilty=-1.0, uneven=0., white=.6, noise=.02)
    a.update(more)
    try:
        dn, cfa, lens, B = D['camera'](squares(m, colour, seed), s, a, np.random.default_rng(seed), np.random.default_rng(seed))
    finally:
        make.real_screen = old
    P = D['pretend']
    return ((dn.astype(np.float32) - P.BLACK) / (P.WHITE - P.BLACK)), cfa.astype(np.int8), B, a


def rings(e, B, a, cell_blur=0.):
    x, y = np.array([r['x'] for r in e]), np.array([r['y'] for r in e])
    ix, iy = np.clip(np.round(x + (W - 1) / 2), 0, W - 1).astype(int), np.clip(np.round(y + (H - 1) / 2), 0, H - 1).astype(int)
    # close.py draws the blur on the screen's side.  Where a raw photo's bend squeezes the screen together, towards the corners, the blur is squeezed with it.
    r2 = (x * x + y * y) / (np.hypot(W, H) / 2) ** 2
    b = B[iy, ix] / np.sqrt((1 + 3 * a['barrel'] * r2) * (1 + a['barrel'] * r2))
    sig = np.array([r['sig'] for r in e])
    bl = np.sqrt(np.maximum(0, sig ** 2 - 1 / 12))
    sh, out, rad = np.array([r['shift'] for r in e]), np.array([r['out'] for r in e]), np.array([r['r'] for r in e])
    for n, lo, hi in (('middle', 0, .3), ('between', .3, .6), ('corner', .6, 1.05)):
        k = (rad >= lo) & (rad < hi)
        if k.sum() < 8:
            print(f'    {n:<8} {k.sum()} edges only'); continue
        t = b[k]
        line = f'    {n:<8} {k.sum():4d} edges   lens blur of green light {np.median(t):.2f}   '
        for p, name, w in ((0, 'red', a['red']), (1, 'green', 1), (2, 'blue', a['blue'])):
            seen = t * np.sqrt(XT[p] @ np.array([a['red'], 1, a['blue']]) ** 2)      # a green photosite sees some red and blue light too
            err = bl[k, p] - np.hypot(seen, cell_blur)
            line += f'{name} {np.median(bl[k, p]):.2f}, should be {np.median(np.hypot(seen, cell_blur)):.2f} (off by {np.median(err):+.2f}, two in three within {np.percentile(np.abs(err - np.median(err)), 68):.2f})   '
        print(line)
    far = np.abs(out) > .5                                    # the way out from the middle: how much bigger or smaller red and blue land
    k = far & (rad > .2)
    if k.sum() > 20:
        half = np.hypot(W, H) / 2
        g = [np.sum(sh[k, j] * rad[k] * out[k]) / np.sum((rad[k] * out[k]) ** 2) / half for j in (0, 1)]
        print(f'    colours out of place: red lands {g[0] * 1e4:+.1f} and blue {g[1] * 1e4:+.1f} parts in ten thousand further out than green (put in: {a["fringe"] * 1e4:+.1f} and {-a["fringe"] * 1e4:+.1f})')


def main():
    print('SIMULATED.  Bare raw photos of known blur through edge3.py.  In every line: the middle value of the edges found.  "should be": what the photosites of that colour')
    print('ought to show, as a green photosite sees some red and blue light too; and the drawing itself adds a blur of 0.14.')
    trials = [(1, {}, 'the "likely" close-up lens'), (2, dict(red=1.2, blue=1.4), 'red 1.2 and blue 1.4 times softer'), (3, dict(mid=.5, side=.9, red=1.2, blue=1.6), 'sharper'),
              (4, dict(mid=1.2, side=2.0, red=1.2, blue=1.4), 'the "careful" close-up lens, colours softer'), (5, dict(mid=.8, side=1.2, noise=.04), 'twice the noise'),
              (6, dict(mid=.8, side=1.2, red=1.2, blue=1.4, disc=0.), 'the blur a bell curve in place of a disc'), (7, dict(mid=.8, side=1.2, red=1.2, blue=1.4, colour=True), 'coloured things'),
              (8, dict(mid=.5, side=.5, red=1., blue=1., fringe=.0008), 'very sharp, colours twice as far out of place'), (9, dict(mid=.8, side=1.2, red=.9, blue=1.1, noise=.01), 'red sharper than green, half the noise'),
              (10, dict(f=2797 * SHARE, mid=.8, side=1.4, red=1.2, blue=1.2, barrel=-.045, fall=6.4, noise=.015), 'the main camera as we would set it, likely'),
              (11, dict(f=2797 * SHARE, mid=1.2, side=1.8, red=1.4, blue=1.4, barrel=-.045, fall=6.4, noise=.02), 'the main camera, careful')]
    if len(sys.argv) > 2:
        trials = [t for t in trials if str(t[0]) in sys.argv[2:]] or trials
    for seed, more, name in trials:
        kept = os.path.join(folder, f'{seed}.npz')
        if os.path.exists(kept):                                      # the same pretend photo again, for a change in edge3.py
            z = np.load(kept)
            v, c, B, a = z['v'], z['c'], z['B'], json.loads(str(z['a']))
        else:
            v, c, B, a = photo(seed, **more)
            np.savez(kept, v=v, c=c, B=B, a=json.dumps(a))
        old = os.path.join(folder, f'{seed}.json')
        if 'again' in sys.argv and os.path.exists(old):                # only print again
            e = json.load(open(old))
        else:
            e = edge3.measure(v, c, step=20, most=1500, top=.95)
            json.dump(e, open(old, 'w'))
        print(f'{seed}. {name}: mid={a["mid"]} side={a["side"]} red={a["red"]} blue={a["blue"]} noise={a["noise"]} disc={a["disc"]:.0f}')
        rings(e, B, a, cell_blur=.5 / 12 ** .5)
        sys.stdout.flush()


if __name__ == '__main__':
    main()
