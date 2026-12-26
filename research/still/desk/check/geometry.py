#!/usr/bin/env python3
"""The geometry, the light and the stripes of ../trial.py worked out again from published sizes, and its pretend screen measured.  COMPUTED.

    python3 geometry.py > geometry.txt
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', '..', 'chart')]
import flaws, pretend                                                                     # noqa: E402

print('COMPUTED.  1. A real pixel of a screen, from its diagonal and the number of pixels: mm')
for name, inch, w, h, theirs in (('24 (23.8) inch 1080p', 23.8, 1920, 1080, .2745), ('27 inch 1080p', 27, 1920, 1080, .3113), ('27 inch 1440p', 27, 2560, 1440, .2335), ('32 (31.5) inch 1440p', 31.5, 2560, 1440, .2724), ('43 (42.5) inch 1080p', 42.5, 1920, 1080, .4902), ('15.6 inch 1080p at 125%', 15.6, 1920 / 1.25, 1080 / 1.25, .2248), ('27 inch 4K at 150%', 27, 2560, 1440, .2335)):
    print(f'   {name:26s} {inch * 25.4 / np.hypot(w, h):.4f}   trial.py {theirs}')

print('\n2. Focal length in photo pixels: the true one over the photosite, and from "so many mm" by the diagonal of 4032 x 3024')
for name, f, site, eq, theirs in (('14 Pro', 6.86, 2.44, 24, 2797), ('15 Pro', 6.765, 2.44, 24, 2797), ('13', 5.1, 1.7, 26, 3028), ('15, 16, Air', 5.96, 2.0, 26, 3028)):
    print(f'   {name:12s} {1000 * f / site:.0f}   {eq * 5040 / 43.267:.0f}   trial.py {theirs};  the lens moved out to focus at 20 cm or 15 cm: {1000 * f / site / (1 - f / (200 if "Pro" in name else 150)):.0f}')

print('\n3. Camera pixels to a cell, how far off the axis the corner of the code lies (held straight), and what 1 cm nearer or farther than the focus costs')
for s, cell in (('24 inch', .2745), ('27 inch', .3113)):
    for p, f, near, stop, site in (('14 Pro', 2797, 200, 1.78, 2.44), ('13', 3028, 150, 1.6, 1.7)):
        for z in (near, near * 1.1):
            disc = f * site / 1000 / stop / 2 * f * abs(1 / (z - 10) - 1 / z)
            print(f'   {s} {p:7s} from {z:3.0f} mm: {f * cell / z:.2f} px, corner {np.degrees(np.arctan(187.5 * 2 ** .5 * cell / z)):.1f} degrees, code {375 * f * cell / z:.0f} px of 3024;  1 cm out of focus: a disc of {disc:.2f} px radius, like a blur of {disc / 2:.2f}')

print('\n4. A lens that focuses on a bowl (everything as far from the LENS as the middle of the code) and not on a plane: how far the corner of the code is out of focus')
for s, cell in (('24 inch', .2745), ('27 inch', .3113)):
    for p, f, near, open_ in (('14 Pro', 2797, 210, 3.82), ('13', 3028, 158, 3.19)):
        r = 187.5 * 2 ** .5 * cell
        z = near / np.hypot(1, r / near)
        print(f'   {s} {p:7s} {near - z:5.1f} mm, like a blur of {open_ / 2 * f * abs(1 / near - 1 / z) / 2:.2f} px;  trial.py has none of this (it has a softer lens towards the sides: +{np.sqrt(1.44 + min((np.degrees(np.arctan(r / near)) / 35) ** 2, 4) * 1.8) - 1.2:.2f})')

print('\n5. Noise at white, green photosite: electrons = lux-seconds x electrons a square micrometre a lux second x area')
sys.path.insert(0, os.path.join(HERE, '..', '..', 'nearer'))
for p, stop, site in (('14 Pro', 1.78, 2.44), ('13', 1.6, 1.7), ('12', 1.6, 1.4)):
    lux = np.pi * 200 * .9 / (4 * stop ** 2) / 1.09
    # by hand: 555 nm photon 3.58e-19 J, 683 lm/W at 555 and about 300 lm/W for a white LED screen -> 1 lux s = 1/300 J/m2 = 3.33e-15 J/um2 = 9.3e3 photons, a quarter to a third caught
    print(f'   {p:7s} {lux:.0f} lux on the sensor, {lux * .0083 * 2350 * site ** 2:.0f} electrons in 1/120 s, noise {1 / np.sqrt(lux * .0083 * 2350 * site ** 2):.4f} of white;  by hand {lux * .0083 * 9300 * .27 * site ** 2:.0f}')

print('\n6. The pretend screen of ../flaws.py with all flaws off, one real pixel to a cell, measured: light of a cell against what its number should give, and the middle of its stripes')
rng = np.random.default_rng(5)
code = rng.integers(0, 256, (40, 40, 3)).astype(np.uint8)
F = dict(flaws.NAMES)
fine, margin, ss = flaws.screen(code, 1, 0, rng, F, dict(rotate=0, tiltx=0, tilty=0, shiftx=0, shifty=0, f=2797, m=3.75), rng, pretend)
ss = int(ss)
mine = fine[margin * ss:-margin * ss, margin * ss:-margin * ss].reshape(40, ss, 40, ss, 3)
want = .03 + .92 * np.where(code / 255 <= .04045, code / 255 / 12.92, ((code / 255 + .055) / 1.055) ** 2.4)
print(f'   largest difference {np.abs(mine.mean((1, 3)) - want).max():.1e};  middles across, in cells from the cell\'s own: ' + ', '.join(f'{(mine[..., c].sum((0, 1, 2)) * (np.arange(ss) + .5)).sum() / mine[..., c].sum() / ss - .5:+.3f}' for c in range(3))
      + f';  lit share of a stripe\'s third {8 / 9 * (2 / 12) / (1 / 3):.2f} (2 of 4 samples wide), drawn with {ss} samples')
print('   real stripes are lit over about two thirds of their third; narrower stripes have stronger fine detail, which makes false colours likelier')

print('\n7. Fine detail of the stripes against the sensor.  Red and blue photosites stand 2 pixels apart, so they can follow at most .25 ups and downs a pixel')
for m in (3.6, 3.75, 4.0, 4.3, 5.4, 6.0):
    f1, fold = 1 / m, lambda f: abs((f + .25) % .5 - .25)
    out = []
    for h in (1, 2):
        amp = lambda b: np.exp(-2 * np.pi ** 2 * (b * b + 1 / 12) * (h * f1) ** 2)
        out.append(f'{"stripes" if h == 1 else "twice as fine"}: {h * f1:.3f} a pixel, seen as {fold(h * f1):.3f}, left of it {amp(.7):.3f} with a blur of .7, {amp(1.2):.4f} with 1.2')
    print(f'   {m:.2f} px to a cell;  ' + ';  '.join(out))
