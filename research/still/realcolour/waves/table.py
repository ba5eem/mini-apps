#!/usr/bin/env python3
"""The answers, from what waves.py wrote.

    python3 table.py results/photos-14pro.jsonl results/photos-xr13.jsonl [results/pretend.jsonl] > results/table.txt
"""
import importlib.util, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


V, K = load('waves'), load('ceiling')
ST = V.ST
# what waves.py finds for a colour blur that was put in (sigma, results/test.txt); filled from there
FOUND, PUT = np.array([0, 1.10, 1.64, 2.0, 2.88, 3.42, 9.42]), np.array([0, .90, 1.5, 2.0, 3.0, 3.6, 9.6])
F = np.array([.02, .03, .05, .07, .10, .125, .15, .175, .20, .25, .30])
# what noise() finds on made-up photos beyond the noise that was put in (results/noisetest.txt, c3.0, middle of two pictures, taken apart as squares); amplitude, at F's finenesses
FLOOR_F = np.array([.05, .07, .10, .125, .15, .20])
FLOOR = np.array([[.96, .94, .93, .87, .78, .71], [3.15, 2.52, 1.94, 2.37, 2.55, 2.81], [2.77, 2.19, 1.56, 1.69, 1.79, 1.96]]) / 100
STEP = np.clip(np.round(ST.BASE * .1), 1, 255).reshape(64)
g = V.gauss


def true_sigma(s):
    return float(np.interp(s, FOUND, PUT))


def colour(q, name):
    """G for one colour difference: the Gaussian through the bands (height taken as 1), sigma put right by the tests."""
    return true_sigma(q['steps'][name]['sigma'])


def works(q, name):
    """Is the colour fit to be trusted?  The coarsest colour detail must come through at 0.4 to 1.4 times what the photo's own mix says.  (Made after the results were seen: rule 8.)"""
    return .4 <= q['steps'][name]['height'] <= 1.4


def share(q, name):
    """What comes through of one colour difference at the bands' middles, against the coarsest band: no shape is taken for granted.  The coarsest itself has lost a little: the Gaussian says how much."""
    h = np.array(q['steps'][name]['h'])
    r = h / h[0]
    s = 2.5
    for _ in range(20):
        s = halfway(r * g(ST.CENTRE[0], s))
    return r * g(ST.CENTRE[0], s)


def halfway(r):
    """The Gaussian that is down to a half where r is."""
    f = np.concatenate([[0], ST.CENTRE]); r = np.concatenate([[1], r])
    k = int(np.argmax(r < .5)) if (r < .5).any() else len(r) - 1
    at = f[k - 1] + (r[k - 1] - .5) / (r[k - 1] - r[k]) * (f[k] - f[k - 1])
    return .18739 / at


def through(q, name):
    """The same as a curve for any fineness: straight lines between the bands (in logarithms), nothing below 0.003."""
    r = np.maximum(share(q, name), .003)
    x, y = np.concatenate([[0], ST.CENTRE, [.30, 3]]), np.log(np.concatenate([[1], r, [min(r[-1], .02), .003]]))
    return lambda f: np.exp(np.interp(f, x, y))


def bright(q, f):
    """G_YY: as measured up to .30, then on down like the Gaussian that fits."""
    G = np.array(q['G'])[:, 0, 0]
    s = q['sigma']['Y']
    top = .30
    at = np.interp(f, V.MID, G)
    return np.where(f <= top, at, np.interp(top, V.MID, G) * g(f, s) / g(top, s)).clip(1e-3)


def noise(q):
    """N(f), 3 x 3, in Y, R - Y, B - Y, share of white squared for each (cycle a pixel)^2, before the sets' makers saved the photo again.
    Brightness: from waves.py's rings.  Colour: from steps.py's noise before rounding, brought to light by the rings between .04 and .09, where both work."""
    N = np.array(q['N'])                                                      # rings x 3 x 3
    f = V.MID
    waves = np.array(q['steps']['Cb']['waves'])
    fw = np.hypot(waves // 8, waves % 8) / 32
    out = N.copy()
    for k, name in ((1, 'Cr'), (2, 'Cb')):
        s2 = 4 * np.array(q['steps'][name]['noise_middling']) ** 2
        bins = np.array([.0, .04, .055, .075, .095, .115, .14, .17, .23])
        mid, val = [], []
        for a, b in zip(bins[:-1], bins[1:]):
            m = (fw > a) & (fw <= b)
            if m.any():
                mid.append(fw[m].mean()); val.append(np.median(s2[m]))
        curve = np.exp(np.interp(f, mid, np.log(val)))
        ring = (f > .04) & (f < .09)
        to = np.exp(np.mean(np.log(N[ring, k, k]) - np.log(curve[ring])))
        new = np.where(f < .06, N[:, k, k], to * curve) / np.where(f < .06, 1, ST.smooth_box(f) ** 2)
        r = np.sqrt(new / N[:, k, k])
        out[:, k, :] *= r[:, None]; out[:, :, k] *= r[:, None]
    return out


def noise_at(N):
    L = np.log(np.maximum(np.stack([N[:, k, k] for k in range(3)], -1), 1e-12))
    C = np.stack([n / np.sqrt(np.outer(np.diag(n), np.diag(n))) for n in N])
    def at(f):
        d = np.exp(np.stack([np.interp(f, V.MID, L[:, k]) for k in range(3)], -1) / 2)
        c = np.stack([np.interp(f, V.MID, C[:, i, j]) for i in range(3) for j in range(3)], -1).reshape(f.shape + (3, 3)) * .98 + .02 * np.eye(3)
        return c * d[..., :, None] * d[..., None, :]
    return at


def grows(q):
    """How much of what is not explained goes with the detail itself: in the third of the tiles with the most shown brightness detail, noise / (what came through of the brightness), ring by ring."""
    T = q['each']
    S = np.array([t['S'] for t in T])[:, :, 0]; N = np.array([t['N'] for t in T])
    i = np.argsort(-np.array([t['detail'] for t in T]))[:max(4, len(T) // 3)]
    G2 = np.array(q['G'])[:, 0, 0] ** 2
    return np.median(N[i] / (S[i] * G2)[..., None], 0)                        # rings x 3


def ceiling(q, w, growing=False, no_colour=False, no_floor=False):
    a, b = [through(q, n) for n in ('Cr', 'Cb')]
    G = lambda f: np.stack([bright(q, f), a(f), b(f)], -1) * ([1, 1e-6, 1e-6] if no_colour else [1, 1, 1])
    N = noise(q)
    if no_floor:                                                              # the measure's own floor taken off, but never more than half of the amplitude
        r = np.stack([np.sqrt(np.maximum(1 - np.interp(V.MID, FLOOR_F, FLOOR[c]) ** 2 / N[:, c, c], .25)) for c in range(3)], -1)
        N = N * r[:, :, None] * r[:, None, :]
    if growing:
        k = grows(q)
        code = K.S[0, 0] * w * w * np.sinc(w * V.MID / 2 ** .5) ** 4                                      # the code's own brightness detail, taken on the slant
        for c in range(3):
            N[:, c, c] += k[:, c] * code * np.array(q['G'])[:, 0, 0] ** 2
    return K.bits(w, G, noise_at(N))[0]


def rms(N, lo, hi):
    f = np.linspace(lo, hi, 40)
    return [float(np.sqrt(np.trapezoid(np.exp(np.interp(f, V.MID, np.log(np.maximum(N[:, c, c], 1e-14)))) * 2 * np.pi * f, f))) for c in range(3)]


def mid(v, d=2):
    v = np.array(v, float); v = v[np.isfinite(v)]
    return f'{np.median(v):.{d}f} ({np.percentile(v, 10):.{d}f} to {np.percentile(v, 90):.{d}f})'


if __name__ == '__main__':
    np.seterr(all='ignore')
    todo = []
    for path in sys.argv[1:]:
        every = [json.loads(l) for l in open(path)]
        if 'pretend' in path:
            todo += [(path + ' ' + n, [q for q in every if q['photo'].split()[1] == n]) for n in ('plain', 'colour')]
        else:
            todo.append((path, every))
    for path, every in todo:
        Q = [q for q in every if q.get('tiles', 0) >= 12 and q.get('steps')]
        kind = 'SIMULATED (the pretend camera)' if 'pretend' in path else 'MEASURED'
        print('=' * 60); print(kind, path.split('/')[-1], f'{len(Q)} photos used of {len(every)}')
        print("sigma in camera pixels.  Y: brightness.  Cr (red minus brightness), Cb (blue minus brightness): the photo's own colour numbers, put right by the tests.  x: the colour fit failed (rule 8), left out below.")
        print("half: the Gaussian that is down to a half where the measured curve is.  extra: what colour is smoothed more than brightness.  in light: the plain fit in light, for comparison (weak: see notes.md)")
        print(f"{'photo':<34} tiles |    Y    Cr    Cb | half Cr  Cb | extra Cr  Cb | in light R-Y  B-Y | strong tiles Cr Cb  weak Cr Cb | across Cr Cb  down Cr Cb | not explained, % of white, .05-.10: Y R-Y B-Y  .10-.20: Y R-Y B-Y | bits a cell at 6  5  4.4  4 px")
        rows, good = [], []
        for q in Q:
            y = q['sigma']['Y']; ok = [works(q, n) for n in ('Cr', 'Cb')]
            c_ = [colour(q, n) if o else np.nan for n, o in zip(('Cr', 'Cb'), ok)]
            h_ = [halfway(share(q, n)) if o else np.nan for n, o in zip(('Cr', 'Cb'), ok)]
            t = [true_sigma(q['steps'][n]['thirds'][w]['sigma']) if o else np.nan for w in ('strong', 'weak') for n, o in zip(('Cr', 'Cb'), ok)]
            z = [true_sigma(q['steps'][n]['ways'][w]['sigma']) if o and 'ways' in q['steps'][n] else np.nan for w in ('across', 'down') for n, o in zip(('Cr', 'Cb'), ok)]
            if all(ok):
                good.append(q); N = noise(q); n = [100 * v for v in rms(N, .05, .10) + rms(N, .10, .20)]; c = [ceiling(q, w) for w in (6, 5, 4.4, 4)]
            else:
                n, c = [np.nan] * 6, [np.nan] * 4
            row = [y] + c_ + h_ + [np.sqrt(np.maximum(v * v - y * y, 0)) for v in c_] + [q['sigma']['RY'], q['sigma']['BY']] + t + z + n + c
            rows.append(row)
            w = lambda v, d=2, k=4: '   x' if not np.isfinite(v) else f'{v:{k}.{d}f}'
            print(f"{q['photo']:<34} {q['tiles']:4d}  | {y:4.2f}  {w(row[1])}  {w(row[2])} | {w(row[3])} {w(row[4])}   |  {w(row[5])}  {w(row[6])} |    {row[7]:4.2f}  {row[8]:4.2f}    |     {w(t[0])} {w(t[1])}    {w(t[2])} {w(t[3])}     |  {w(z[0])} {w(z[1])}   {w(z[2])} {w(z[3])}  |" +
                  '   ' + ' '.join(w(v) for v in n[:3]) + '    ' + ' '.join(w(v) for v in n[3:]) + '  | ' + ' '.join(w(v, 1, 5) for v in c))
        R = np.array(rows)
        print('middle of the photos (a tenth below, a tenth above)')
        for k, n in enumerate(('sigma Y', 'sigma Cr', 'sigma Cb', 'half Cr', 'half Cb', 'extra Cr', 'extra Cb', 'in light, R-Y', 'in light, B-Y', 'strong third Cr', 'strong third Cb', 'weak third Cr', 'weak third Cb', 'across Cr', 'across Cb', 'down Cr', 'down Cb',
                               'noise .05-.10 Y', '  R-Y', '  B-Y', 'noise .10-.20 Y', '  R-Y', '  B-Y')):
            if np.isfinite(R[:, k]).any():
                print(f'  {n:<18} {mid(R[:, k])}   {int(np.isfinite(R[:, k]).sum())} photos')
        print('share that comes through, middle over photos (a tenth below, a tenth above)')
        print('  brightness at', '   '.join(f'{f:.3f}: {mid([bright(q, f) for q in Q])}' for f in (.05, .086, .10, .125, .15, .20, .25, .30)))
        for n in ('Cr', 'Cb'):
            H = np.array([share(q, n) for q in Q if works(q, n)])
            print(f'  {n}         at', '   '.join(f'{f:.3f}: {mid(H[:, k])}' for k, f in enumerate(ST.CENTRE)))
        Q = good
        print('not explained, power for each (cycle a pixel)^2 as an amplitude, % of white x pixel, middle over photos, at', ' '.join(f'{f:.3f}' for f in F))
        NN = np.array([noise(q) for q in Q])
        for c, n in enumerate(('Y', 'R-Y', 'B-Y')):
            print(f'  {n:<4}', ' '.join(f'{100 * np.median([np.sqrt(np.exp(np.interp(f, V.MID, np.log(N[:, c, c])))) for N in NN]):.2f}' for f in F))
        print('share of the brightness detail that comes out as something else, in the third of the tiles with the most detail (power), .05-.10 and .10-.20:')
        GR = np.array([grows(q) for q in Q]); a, b = (V.MID > .05) & (V.MID < .10), (V.MID > .10) & (V.MID < .20)
        for c, n in enumerate(('Y', 'R-Y', 'B-Y')):
            print(f'  {n:<4} {mid(GR[:, a, c].mean(1), 3)}   {mid(GR[:, b, c].mean(1), 3)}')
        print('COMPUTED ceiling, bits a cell, red green and blue together              cells of 6            5            4.4            4 camera pixels')
        for n, kw in (('as measured', {}), ("the noise measure's own floor taken off", dict(no_floor=True)), ('faults growing with the detail', dict(growing=True)), ('brightness alone, as measured', dict(no_colour=True))):
            print(f'  {n:<45}', '   '.join(mid([ceiling(q, w, **kw) for q in Q], 1) for w in (6, 5, 4.4, 4)))
