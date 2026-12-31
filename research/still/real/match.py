#!/usr/bin/env python3
"""Turns what softness.py and grid.py measured into pretend.py's own settings: --blur and --sharpen.

    python3 match.py results/softness-*.jsonl --grid results/grid.txt

For each photo it looks for the blur and sharpening that explain two things at once: how much of the shown
picture's detail came through at each frequency (softness.py), and how strongly the screen's own pixels show
(grid.py; trusted only to within a factor of 1.6, because real stripes are not known exactly).  The formula is the
pretend camera's own (blur, the photosite's width, sharpening), scaled so that it agrees with the pretend HEIC photo
of blur 0.7 and sharpening 0.6 in results/calibrate-sharpen.txt; --test checks it against the other eight there.

The last two columns leave the grid out and take the sharpening as 0.6, which is how the ordinary photos behind the
table in ../README.md were made.  They say how a code reader would find the photo, screen losses not counted.

The screen's part is not known exactly either, so there are two answers: "shrunk" takes it that the shown picture was
averaged down to the screen's pixels, "sharp" that it reached them without loss.  The truth lies between.
"""
import json, re, sys
import numpy as np
HERE = __file__.rsplit('/', 1)[0] if '/' in __file__ else '.'
F = np.array([.05, .07, .09, .11, .13, .15, .17, .19, .21, .23, .25, .27, .29])
MID = np.arange(0.02, 0.451, 0.02)
g = lambda f, s: np.exp(-2 * (np.pi * s * f) ** 2)


def screen(f, p, n):
    """A square screen pixel p camera pixels wide, averaged over all directions, n times over."""
    a = np.linspace(0, np.pi / 2, 19)[:, None]
    return np.mean((np.sinc(p * f * np.cos(a)) * np.sinc(p * f * np.sin(a))) ** n, 0)


def camera(f, b, s):
    return g(f, np.sqrt(b * b + 1 / 12)) * (1 + s * (1 - g(f, 1.2)))


PRETEND = np.interp(F, [.04, .10, .15, .20, .25, .30], [1, .91, .76, .56, .34, .17])      # blur 0.7, sharpening 0.6, p 2.03
FIX = PRETEND / (camera(F, .7, .6) * screen(F, 2.03, 2))


def detail(b, s, p, n):
    h = camera(F, b, s) * screen(F, p, n) * FIX
    return h / h[0]


def grid(b, s, p):
    """Strength of the screen's pixel grid across the stripes, from the pretend photo of blur 0.7 with the nearest pitch
    (results/calibrate-sharpen.txt and results/gridcal-3.8.txt)."""
    known, at = (.042, 2.06) if p < 2.8 else (.488, 3.79)
    return known * camera(np.array([1 / p]), b, s)[0] / camera(np.array([1 / at]), .7, .6)[0]


BS = [(b, s) for b in np.arange(.2, 4.01, .05) for s in np.arange(0, 4.01, .2)]


def match(H, p, strength, n, coh=None):
    h = np.interp(F, MID, H)
    h = h / h[0]
    w = 1 / (.05 + .1 * np.clip((F * p - .5) / .1, 0, None)) ** 2                       # past the screen's own limit, trust little
    best = []
    for b, s in BS:
        e = (w * (h - detail(b, s, p, n)) ** 2).mean() * 4
        if strength:
            e += (np.log(strength / grid(b, s, p)) / np.log(1.6)) ** 2
        best.append((e, b, s))
    return min(best)[1:]


def plain(H, p, n):
    """The blur that fits the detail alone, if the photo was sharpened by 0.6, as all the ordinary pretend photos were."""
    h = np.interp(F, MID, H)
    h = h / h[0]
    w = 1 / (.05 + .1 * np.clip((F * p - .5) / .1, 0, None)) ** 2
    return min(((w * (h - detail(b, .6, p, n)) ** 2).mean(), b) for b in np.arange(.2, 4.01, .05))[1]


def read_grid(path):
    out = {}
    for l in open(path):
        m = re.match(r'(\S+)\s+\d+ tiles, pitch ([\d.]+).*?across ([\d.]+) .*?down ([\d.]+)', l)
        if m: out[m[1]] = tuple(map(float, m.groups()[1:]))
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--test' in a:
        print('SIMULATED photos (results/calibrate-sharpen.txt): what was put in, and what this finds')
        for l in open(HERE + '/results/calibrate-sharpen.txt'):
            m = re.match(r'heic sharpened (\S+)\s+([\d.]+)\s+([\d.]+) .*\| ([\d. ]+) \| (?:([\d.]+)|-)', l)
            if m:
                s, p, b = map(float, m.groups()[:3])
                H = np.interp(MID, [.04, .1, .15, .2, .25, .3], [1] + list(map(float, m[4].split())))
                r = match(H, p, float(m[5]) if m[5] else None, 2)
                print(f'  put in: blur {b} sharpening {s}   found: blur {r[0]:.2f} sharpening {r[1]:.1f}' + ('' if m[5] else '   (no grid seen)'))
        sys.exit()
    G = read_grid(a[a.index('--grid') + 1])
    files = [f for f in a if f.endswith('.jsonl')]
    print('MEASURED from published photos of screens.  Blur and sharpening as pretend.py counts them.')
    print('test_iphone_*: DCID set, iPhone 14 Pro, main camera at 1x, cut out of a 4032 x 3024 photo (not resized), saved again as JPG.')
    print('pair_*: UHDM set, iPhone XR or iPhone 13 (the files do not say which), main camera, whole 4032 x 3024 photo, saved again as JPG.')
    print('None carries EXIF.  pitch: camera pixels to a screen pixel.  grid: strength of the screen pixels, share of the brightness.')
    print('total: sigma of everything together, screen included, camera pixels.  nan or -: too few tiles there.')
    print(f"{'photo':<38} pitch  grid | total, middle  corner | shrunk: blur, sharpening | sharp: blur, sharpening | middle alone, corner alone (shrunk) | detail only, sharpening 0.6: shrunk, sharp")
    allr = {}
    for f in files:
        for l in open(f):
            r = json.loads(l)
            z = r['zones']
            if not z['all'] or r['photo'] not in G: 
                print(f"{r['photo']:<38} not used: " + ('no tile where the two pictures agree' if not z['all'] else 'no screen grid, so the pitch is not known')); continue
            p, across, down = G[r['photo']]
            k = (z['all']['H'], p, across)
            one, two = match(*k, 2), match(*k, 1)
            m = match(z['middle']['H'], p, across, 2) if z['middle'] and z['middle']['tiles'] > 4 else None
            c = match(z['corner']['H'], p, across, 2) if z['corner'] and z['corner']['tiles'] > 4 else None
            print(f"{r['photo'].replace('train_train_', '').replace('_moire.jpg', '').replace('_m.jpg', ''):<38} {p:.2f}  {across:.3f} | {z['middle']['sigma'] if z['middle'] else float('nan'):5.2f} {z['corner']['sigma'] if z['corner'] else float('nan'):5.2f} | {one[0]:.2f} {one[1]:.1f} | {two[0]:.2f} {two[1]:.1f} | " +
                  (f'{m[0]:.2f}' if m else '-') + ' ' + (f'{c[0]:.2f}' if c else '-') + f" | {plain(z['all']['H'], p, 2):.2f} {plain(z['all']['H'], p, 1):.2f}")
            allr.setdefault(r['tag'], []).append((p, one[0], one[1], two[0], two[1], m[0] if m else np.nan, c[0] if c else np.nan, z['middle']['sigma'] if z['middle'] else np.nan, z['corner']['sigma'] if z['corner'] else np.nan, plain(z['all']['H'], p, 2), plain(z['all']['H'], p, 1)))
    for t, v in allr.items():
        v = np.array(v)
        q = lambda x: f'{np.nanmedian(x):.2f} ({np.nanpercentile(x, 10):.2f}-{np.nanpercentile(x, 90):.2f})'
        for n, k in (('pitch under 3', v[:, 0] < 3), ('pitch over 3', v[:, 0] >= 3)):
            if k.sum() > 1:
                w = v[k]
                print(f'{t}, {n}, {k.sum()} photos, median (a tenth below, a tenth above): blur if shrunk {q(w[:, 1])}, sharpening {q(w[:, 2])}; if sharp {q(w[:, 3])}, {q(w[:, 4])}; middle {q(w[:, 5])}, corner {q(w[:, 6])}; total middle {q(w[:, 7])}, total corner {q(w[:, 8])}; detail only with sharpening 0.6: shrunk {q(w[:, 9])}, sharp {q(w[:, 10])}')
