#!/usr/bin/env python3
"""How big a page pixel is on ordinary screens, how many camera pixels it gets, and how big each flaw of such a screen is.  COMPUTED from the published numbers in
sources.txt and from the guesses named here.  Nothing is measured, and no photo, real or pretend, is made.

    python3 sizes.py > sizes.txt
"""
import numpy as np
SCREENS = [  # name, diagonal in inches, real pixels across and down, real pixels to a page pixel
    ('monitor 21.5 1080p, 100%', 21.5, 1920, 1080, 1), ('monitor 23.8 1080p, 100%', 23.8, 1920, 1080, 1), ('monitor 27 1080p, 100%', 27, 1920, 1080, 1), ('monitor 27 1440p, 100%', 27, 2560, 1440, 1),
    ('monitor 31.5 1440p, 100%', 31.5, 2560, 1440, 1), ('monitor 27 4K, 150%', 27, 3840, 2160, 1.5), ('monitor 27 4K, 200% or Mac 1920', 27, 3840, 2160, 2), ('monitor 31.5 4K, 100%', 31.5, 3840, 2160, 1),
    ('monitor 31.5 4K, 150%', 31.5, 3840, 2160, 1.5), ('monitor 31.5 4K, 200%', 31.5, 3840, 2160, 2), ('laptop 15.6 1080p, 125%', 15.6, 1920, 1080, 1.25), ('laptop 14 1080p, 100%', 14, 1920, 1080, 1),
    ('TV 32 1080p, 100%', 31.5, 1920, 1080, 1), ('TV 43 1080p, 100%', 42.5, 1920, 1080, 1), ('TV 43 1080p, 150%', 42.5, 1920, 1080, 1.5), ('TV 43 4K, 200% or own browser', 42.5, 3840, 2160, 2), ('TV 43 4K, 300%', 42.5, 3840, 2160, 3),
    ('TV 55 4K, 200% or own browser', 54.6, 3840, 2160, 2), ('TV 65 4K, 200% or own browser', 64.5, 3840, 2160, 2)]
F24, F26 = 2797, 3028                                   # focal length in pixels of the 12-megapixel photo: 24 and 26 mm of a 34.6 mm wide picture, times 4032
MOST = 3024 * .85 / 375                                 # camera pixels to a cell when the code fills 85% of the photo's short side


def m(cell, f, d):
    return min(MOST, f * cell / d), max(d, f * cell / MOST)


print(__doc__.split('\n\n')[0], '\n')
print(f'1. A code of 375 page pixels.  At the nearest focus, or from where the code fills 85% of the photo\'s short side ({MOST:.1f} camera pixels to a cell), whichever is farther.')
print(f"{'':34s}{'real pixel':>11s}{'page pixel':>11s}{'code':>8s} | {'26 mm lens from 15 cm':>28s} | {'24 mm lens from 20 cm':>28s} | {'24 mm lens from 25 cm':>28s}")
for n, inch, w, h, r in SCREENS:
    real = inch * 25.4 / np.hypot(w, h)
    cell = real * r
    out = []
    for f, d in ((F26, 150), (F24, 200), (F24, 250)):
        c, at = m(cell, f, d)
        out.append(f'{c:.1f} px, {at / 10:.0f} cm, corner {np.degrees(np.arctan(187.5 * 2 ** .5 * cell / at)):.0f} deg')
    print(f"{n:34s}{real:8.4f} mm{cell:8.4f} mm{375 * cell:5.0f} mm | " + ' | '.join(f'{o:>28s}' for o in out) + ('' if r == int(r) else '   NOT WHOLE: some cells wider than others, or smoothed'))

print('\n2. How the light falls aslant, as a power n of the cosine, worked back from the published figures')
for what, deg, left in (('RTINGS, VA monitor, "75% of its lightness" at 30 deg', 30, ((75 + 16) / 116) ** 3), ('RTINGS, IPS monitor, the same at 45 deg', 45, ((75 + 16) / 116) ** 3), ('DisplayMate, IPS TV, 68% lost at 45 deg', 45, .32),
                        ('DisplayMate, VA TV, 65% lost at 45 deg', 45, .35), ('Badano, medical IPS, white, sideways at 30 deg', 30, 668 / 821), ('Badano, medical IPS, white, diagonal at 30 deg', 30, 634 / 812), ('Badano, medical IPS, white, diagonal at 45 deg', 45, 379 / 812),
                        ('Tom\'s Hardware, VA, 30% lost at 45 deg', 45, .7), ('Tom\'s Hardware, VA, 50% lost at 45 deg', 45, .5)):
    print(f'   {what:55s} {left:.2f} left: n = {np.log(left) / np.log(np.cos(np.radians(deg))):.1f}')
for n in (2, 3, 5):
    print(f'   n = {n}: at 20 deg {np.cos(np.radians(20)) ** n:.2f}, at 26 deg {np.cos(np.radians(26)) ** n:.2f}, at 36 deg (26 and a phone tipped by 10) {np.cos(np.radians(36)) ** n:.2f}')

print('\n3. The tone curve aslant.  The number in the file to the power of g straight on, g - x aslant.  How far the middle levels move, as a share of white (a step of p100 is 0.143)')
v = np.linspace(.01, 1, 400)
light = np.arange(1, 8) / 7
for x in (.1, .2, .4, .6):
    print(f'   x = {x}: p100\'s levels 1 to 6 move by ' + ' '.join(f'{y ** ((2.2 - x) / 2.2) - y:.3f}' for y in light[:-1]))
a, b = np.triu_indices(len(v), 1)
for deg, want in ((30, .0425), (60, .1417)):              # the "gamma distortion index": the mean of how much each difference between two levels has changed, as a share of it
    xs = np.linspace(.01, 1.5, 150)
    g = [np.mean(np.abs(1 - ((v[b] ** (2.2 - x) - v[a] ** (2.2 - x)) / (v[b] ** 2.2 - v[a] ** 2.2)))) for x in xs]
    print(f'   a gamma distortion index of {100 * want:.2f} (a plain VA panel at {deg} deg, simulated by its authors) is what x = {xs[int(np.argmin(np.abs(np.array(g) - want)))]:.2f} would give')
print('   DisplayMate, one VA TV: 2.36 straight on, 1.93 at 45 deg, so x = 0.43 there.  If x grows with the angle, 0.25 at 26 deg; if with its square, 0.14')

print('\n4. The matt surface.  Light that leaves a real pixel is bent by a small angle on its way through the surface, `gap` mm of glass above the pixels, and seems to come from beside it')
for haze, sig in ((25, 2.5 / np.sqrt(-2 * np.log(.25))), (44, 2.5 / np.sqrt(-2 * np.log(.44)))):
    for gap in (.7, 1.0):
        s = gap * np.tan(np.radians(sig / 1.5))
        print(f'   haze {haze}% (that share is bent by more than 2.5 deg), one bell curve: {sig:.1f} deg outside, gap {gap} mm: a blur of {s:.3f} mm, {s / .2745:.3f} of a 23.8-inch cell, {s / .4902:.3f} of a 43-inch one')
for part, sig in ((.25, 5), (.5, 8)):
    s = 1.0 * np.tan(np.radians(sig / 1.5)) / .2745
    print(f'   {100 * part:.0f}% of the light bent by {sig} deg and the rest not, gap 1 mm: that part has a blur of {s:.2f} of a 23.8-inch cell; light next to dark keeps {1 - part + part * np.exp(-2 * np.pi ** 2 * s * s * .25):.2f} of its contrast')

print('\n5. A panel with 64 steps that flips between two of them (FRC).  The error of one real pixel in a photo that catches one frame, root mean square, as a share of white')
code = np.round(255 * np.where(np.arange(8) / 7 <= .0031308, 0, 1.055 * (np.arange(8) / 7) ** (1 / 2.4) - .055)).astype(int)
dec = lambda q: np.where(np.asarray(q) / 255 <= .04045, np.asarray(q) / 255 / 12.92, ((np.asarray(q) / 255 + .055) / 1.055) ** 2.4)
rms = []
for c in code:
    lo = min(c // 4 * 4, 252); f = min((c - lo) / 4, 1)
    e = np.sqrt(f * (1 - f)) * (dec(min(lo + 4, 255)) - dec(lo)); rms.append(e)
print('   p100\'s eight levels are written as', *code, '; errors ' + ' '.join(f'{e:.4f}' for e in rms) + f'; all together {np.sqrt(np.mean(np.square(rms))):.4f}')
print('   A photo open for two frames sees 0.71 of that at the most, for four frames nothing.  1/120 s is half a frame at 60 Hz')

print('\n6. A light that is switched on and off (PWM).  Bands in the photo: the farthest any row is from the mean, as a share of it, for a photo open 1/120 s, and how many rows a band is (3,024 rows in 20 ms, a guess)')
for hz in (120, 180, 200, 240, 300, 420, 1000, 20000):
    k = np.arange(1, 40)
    bands = []
    for duty in (.3, .6):
        t = np.linspace(0, 1, 400)
        y = sum(2 * np.sin(np.pi * n * duty) / (np.pi * n * duty) * np.sinc(n * hz / 120) * np.cos(2 * np.pi * n * t) for n in k)
        bands.append(np.abs(y).max())
    print(f'   {hz:6d} Hz: on for 30% of the time {100 * bands[0]:5.1f}%, for 60% {100 * bands[1]:5.1f}%; a band every {3024 / (hz * .02):.0f} rows')

print('\n7. Colour sent at half or a quarter (4:2:2, 4:2:0).  Random p100 cells: what is left of each colour\'s own differences when the screen gets brightness for every pixel and colour as the mean of 2 x 1 or 2 x 2')
rng = np.random.default_rng(1)
rgb = code[rng.integers(0, 8, (400, 400, 3))] / 255.
M = np.array([[.2126, .7152, .0722], [-.1146, -.3854, .5], [.5, -.4542, -.0458]])
for name, sy, sx in (('4:2:2', 1, 2), ('4:2:0', 2, 2)):
    ycc = rgb @ M.T
    for c in (1, 2):
        q = ycc[:, :, c].reshape(400 // sy, sy, 400 // sx, sx).mean((1, 3))
        ycc[:, :, c] = np.repeat(np.repeat(q, sy, 0), sx, 1)
    back = np.clip(ycc @ np.linalg.inv(M).T, 0, 1)
    err = dec(255 * back) - dec(255 * rgb)
    print(f'   {name}: error of a cell, root mean square, as a share of white: red {err[:, :, 0].std():.3f}, green {err[:, :, 1].std():.3f}, blue {err[:, :, 2].std():.3f} (a step is 0.143)')
grey = np.round(16 + rgb * 219); full = np.clip((grey - 16) / 219, 0, 1)
print(f'   Sent as 16 to 235 and put right again by the screen: error {np.sqrt(np.mean((dec(255 * full) - dec(255 * rgb)) ** 2)):.4f} of white.  Not put right: black at {dec(16):.4f} and white at {dec(235):.3f} of the full light, or, the other way about, everything below 16 and above 235 lost')

print('\n8. The noise of a white page in one green photosite, 1/120 s (../nearer/close.py, noise_of), as a share of white')
import importlib.util, os, sys
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('close', os.path.join(here, '..', 'nearer', 'close.py')); close = importlib.util.module_from_spec(spec); spec.loader.exec_module(close)
for name, stop, site in (('11: f/1.8, 1.4 um', 1.8, 1.4), ('12: f/1.6, 1.4 um', 1.6, 1.4), ('13: f/1.6, 1.7 um', 1.6, 1.7), ('14, 13 Pro: f/1.5, 1.9 um', 1.5, 1.9), ('15, 16, 17, Air: f/1.6, 2.0 um', 1.6, 2.0), ('16e, 17e: f/1.6, 1.4 um', 1.6, 1.4), ('14 Pro to 17 Pro: f/1.78, 2.44 um', 1.78, 2.44)):
    print(f'   {name:36s}' + ', '.join(f'{nits} nits {close.noise_of(nits, 1 / 120, stop, site):.4f}' for nits in (100, 150, 250, 350)))

print('\n9. A sharpness setting that draws edges too strong: number + a x (number - its 1 2 1 blur both ways), then cut to 0..255.  Random p100 cells, one real pixel each')
wide = np.pad(255 * rgb, ((1, 1), (1, 1), (0, 0)), 'edge')
soft = sum(wy * wx * wide[1 + dy:401 + dy, 1 + dx:401 + dx] for dy, wy in ((-1, .25), (0, .5), (1, .25)) for dx, wx in ((-1, .25), (0, .5), (1, .25)))
for a_ in (.1, .3, .6, 1.0):
    s = 255 * rgb + a_ * (255 * rgb - soft)
    print(f'   a = {a_}: error {np.sqrt(np.mean((dec(np.clip(s, 0, 255)) - dec(255 * rgb)) ** 2)):.3f} of white, root mean square, and {100 * np.mean((s < 0) | (s > 255)):.0f}% of the cells\' colours cut off')

print('\n10. A page pixel that is not a whole number of real ones, drawn hard (image-rendering: pixelated: each real pixel shows the cell its middle lies in)')
for r in (1.25, 1.5, 1.75, 2.5):
    cell_of = np.floor((np.arange(int(200 * r)) + .5) / r).astype(int)
    width = np.bincount(cell_of)[:200]
    middle = np.bincount(cell_of, np.arange(len(cell_of)) + .5)[:200] / width / r - np.arange(200) - .5
    print(f'   {r}: cells are {width.min()} or {width.max()} real pixels wide, and their middles lie up to {np.abs(middle - middle.mean()).max():.2f} of a cell from where they should')

print('\n11. A TV that draws a 1080p picture larger, from pixel to pixel in a straight line.  How much of light next to dark is left, at the best and the worst places')
for name, r in (('overscan, 3% larger', 1.03), ('overscan, 5% larger', 1.05), ('1080p on a 4K panel', 2.0)):
    at = (np.arange(int(400 * r)) + .5) / r - .5
    row = np.interp(at, np.arange(400), np.arange(400) % 2)
    amp = [np.ptp(row[i:i + int(np.ceil(2 * r))]) for i in range(4, len(row) - 8)]
    print(f'   {name}: {max(amp):.2f} at the best places, {min(amp):.2f} at the worst')
