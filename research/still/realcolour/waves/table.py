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
FOUND, PUT = np.array([0, 1.14, 9.14]), np.array([0, .90, 8.90])
F = np.array([.02, .03, .05, .07, .10, .125, .15, .175, .20, .25, .30])
STEP = np.clip(np.round(ST.BASE * .1), 1, 255).reshape(64)
g = V.gauss


def true_sigma(s):
    return float(np.interp(s, FOUND, PUT))


def colour(q, name):
    """G for one colour difference: the Gaussian through the bands (height taken as 1), sigma put right by the tests."""
    return true_sigma(q['steps'][name]['sigma'])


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


def ceiling(q, w, sharp_colour=False, growing=False, no_colour=False):
    a, b = (q['sigma']['Y'],) * 2 if sharp_colour else (colour(q, 'Cr'), colour(q, 'Cb'))
    G = lambda f: np.stack([bright(q, f), bright(q, f) if sharp_colour else g(f, a), bright(q, f) if sharp_colour else g(f, b)], -1) * ([1, 1e-6, 1e-6] if no_colour else [1, 1, 1])
    N = noise(q)
    if growing:
        k = grows(q)
        code = K.S[0, 0] * w * w * np.sinc(w * V.MID / 2 ** .5) ** 4                                      # the code's own brightness detail, taken on the slant
        for c in range(3):
            N[:, c, c] += k[:, c] * code * np.array(q['G'])[:, 0, 0] ** 2
    return K.bits(w, G, noise_at(N))[0]


def rms(N, lo, hi):
    f = np.linspace(lo, hi, 40)
    return [float(np.sqrt(np.trapezoid(np.exp(np.interp(f, V.MID, np.log(np.maximum(N[:, c, c], 1e-14)))) * 2 * np.pi * f, f))) for c in range(3)]


mid = lambda v, d=2: f'{np.median(v):.{d}f} ({np.percentile(v, 10):.{d}f} to {np.percentile(v, 90):.{d}f})'
if __name__ == '__main__':
    for path in sys.argv[1:]:
        every = [json.loads(l) for l in open(path)]
        Q = [q for q in every if q.get('tiles', 0) >= 12 and q.get('steps')]
        print('=' * 60); print(path.split('/')[-1], f'{len(Q)} photos used of {len(every)}', '' if len(Q) == len(every) else ' left out: ' + ', '.join(q['photo'] for q in every if q not in Q))
        print("sigma in camera pixels.  Y: brightness.  Cr (red minus brightness), Cb (blue minus brightness): the photo's own colour numbers, put right by the tests.  extra: what colour is smoothed more than brightness")
        print(f"{'photo':<34} tiles |    Y    Cr    Cb | extra Cr  Cb | in light R-Y  B-Y | strong tiles Cr Cb  weak Cr Cb | not explained, % of white, .05-.10: Y R-Y B-Y  .10-.20: Y R-Y B-Y | bits a cell at 6  5  4.4  4 px")
        rows = []
        for q in Q:
            y, r, b = q['sigma']['Y'], colour(q, 'Cr'), colour(q, 'Cb')
            t = [true_sigma(q['steps'][n]['thirds'][w]['sigma']) for w in ('strong', 'weak') for n in ('Cr', 'Cb')]
            N = noise(q); n1, n2 = rms(N, .05, .10), rms(N, .10, .20)
            c = [ceiling(q, w) for w in (6, 5, 4.4, 4)]
            row = [y, r, b, max(0, r * r - y * y) ** .5, max(0, b * b - y * y) ** .5, q['sigma']['RY'], q['sigma']['BY']] + t + [100 * v for v in n1 + n2] + c
            rows.append(row)
            print(f"{q['photo']:<34} {q['tiles']:4d}  | {y:4.2f}  {r:4.2f}  {b:4.2f} |  {row[3]:4.2f}  {row[4]:4.2f} |    {row[5]:4.2f}  {row[6]:4.2f}    |     {t[0]:4.2f} {t[1]:4.2f}    {t[2]:4.2f} {t[3]:4.2f}     |" +
                  '   ' + ' '.join(f'{v:.2f}' for v in row[11:14]) + '    ' + ' '.join(f'{v:.2f}' for v in row[14:17]) + '  | ' + ' '.join(f'{v:5.1f}' for v in c))
        R = np.array(rows)
        print('middle (a tenth below, a tenth above)')
        for k, n in enumerate(('sigma Y', 'sigma Cr', 'sigma Cb', 'extra Cr', 'extra Cb', 'in light, R-Y', 'in light, B-Y', 'strong third Cr', 'strong third Cb', 'weak third Cr', 'weak third Cb', 'noise .05-.10 Y', '  R-Y', '  B-Y', 'noise .10-.20 Y', '  R-Y', '  B-Y')):
            print(f'  {n:<18} {mid(R[:, k])}')
        print('share that comes through, middle over photos (coarsest = 1), at', ' '.join(f'{f:.3f}' for f in F))
        print('  Y          ', ' '.join(f'{np.median([bright(q, f) for q in Q]):.3f}' for f in F))
        for n in ('Cr', 'Cb'):
            print(f'  {n} (fit)   ', ' '.join(f'{np.median([g(f, colour(q, n)) for q in Q]):.3f}' for f in F))
        print('  bands, as found, at     ', ' '.join(f'{f:.3f}' for f in ST.CENTRE))
        for n in ('Cr', 'Cb'):
            H = np.array([np.array(q['steps'][n]['h']) / q['steps'][n]['height'] for q in Q])
            print(f'    {n}, height taken out  ', ' '.join(f'{v:.3f}' for v in np.median(H, 0)))
        print('not explained, power for each (cycle a pixel)^2 as an amplitude, % of white x pixel, at', ' '.join(f'{f:.3f}' for f in F))
        NN = np.array([noise(q) for q in Q])
        for c, n in enumerate(('Y', 'R-Y', 'B-Y')):
            print(f'  {n:<4}', ' '.join(f'{100 * np.median([np.sqrt(np.exp(np.interp(f, V.MID, np.log(N[:, c, c])))) for N in NN]):.2f}' for f in F))
        print('share of the brightness detail that comes out as something else, in the third of the tiles with the most detail (power), .05-.10 and .10-.20:')
        GR = np.array([grows(q) for q in Q]); a, b = (V.MID > .05) & (V.MID < .10), (V.MID > .10) & (V.MID < .20)
        for c, n in enumerate(('Y', 'R-Y', 'B-Y')):
            print(f'  {n:<4} {mid(GR[:, a, c].mean(1), 3)}   {mid(GR[:, b, c].mean(1), 3)}')
        print('COMPUTED ceiling, bits a cell, red green and blue together           cells of 6            5            4.4            4 camera pixels')
        for n, kw in (('as measured', {}), ('if colour were as sharp as brightness', dict(sharp_colour=True)), ('brightness alone', dict(no_colour=True)), ('as measured, faults growing with the detail', dict(growing=True))):
            print(f'  {n:<45}', '   '.join(mid([ceiling(q, w, **kw) for q in Q], 1) for w in (6, 5, 4.4, 4)))
