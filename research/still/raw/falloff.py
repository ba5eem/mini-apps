"""How much darker the corners of an unprocessed photo are, and how large our code lands in it.  COMPUTED; no photo is read.

The five numbers of each camera are those that one iPhone 15 Pro writes into its raw files as "still to be done" (FixVignetteRadial),
published by the maker of the app RAWForge (sources.txt, part 4).  The gain they ask for is 1 + k0 r^2 + k1 r^4 + k2 r^6 + k3 r^8 + k4 r^10,
where r is the distance from the middle, 1 at the photo's corner.  Asking for a gain of 4 means that the corner is 4 times too dark.

    python3 -I falloff.py > falloff.txt
"""
import math

K = {'0.5x': [3.3654, 4.7727, 11.3054, -27.3820, 14.3737], '1x': [3.2396, -4.1549, 11.2457, -14.1997, 7.0304], 'tele': [0.2275, 0.1811, 0.4881, -1.4762, 0.8269]}
half = math.hypot(4032, 3024) / 2


def gain(k, r):
    return 1 + sum(c * r ** (2 * (i + 1)) for i, c in enumerate(k))


print('COMPUTED from the numbers one iPhone 15 Pro writes into its raw files.  How many times too dark, by distance from the middle (1 = the corner)')
print('        ' + ''.join(f'{r / 10:7.1f}' for r in range(0, 11)))
for name, k in K.items():
    print(f'{name:8s}' + ''.join(f'{gain(k, r / 10):7.2f}' for r in range(0, 11)))

print('\nThe corner of our code of 375 cells, in the pretend cameras of ../nearer/close.py (its light falls as the cosine to the power 2.2)')
for name, m, f, k in (('0.5x, 6.6 pixels a cell', 6.6, 1586, '0.5x'), ('0.5x, 4.6 pixels a cell', 4.6, 1586, '0.5x'), ('1x from 20 cm, 3.2 pixels a cell', 3.2, 2797, '1x')):
    rad = 187.5 * 2 ** .5 * m
    ours = math.cos(math.atan(rad / f)) ** -2.2
    phone = gain(K[k], rad / half)
    print(f'{name:34s} ours {ours:.2f} times darker than the middle, the phone {phone:.2f}: the noise there is about {math.sqrt(phone / ours):.2f} times what we pretended')

print('\nPixels of the 12-megapixel raw photo to a cell of 0.2268 mm (a laptop that draws the page one to one), and the photosites of each colour in a cell')
for name, eq, d in (('0.5x, 5.5 cm', 13.6, 55), ('0.5x, 7.5 cm', 13.6, 75), ('1x of 26 mm from 12 cm (12 Pro)', 26, 120), ('1x of 26 mm from 15 cm (12 Pro Max, 13 Pro)', 26, 150), ('1x of 24 mm from 20 cm (14 Pro on)', 24, 200)):
    f = eq / math.hypot(36, 24) * half * 2
    m = f * .2268 / d
    side = 375 * m
    print(f'{name:46s} {m:.1f} pixels, the code {side:.0f} of 3024 wide{" (does not fit)" if side > 3024 else ""}, red {m * m / 4:.1f}, green {m * m / 2:.1f}, blue {m * m / 4:.1f}')

print('\nA raw picture kept in memory: 4224 x 3024 numbers of 2 bytes = %.1f MB; six of them %.0f MB, eight %.0f MB' % (4224 * 3024 * 2 / 1e6, 6 * 4224 * 3024 * 2 / 1e6, 8 * 4224 * 3024 * 2 / 1e6))

print('\nRoughly how full the lowest-ISO photo is: light on the sensor x time, against 78 / ISO, the textbook limit.  A screen of 300 nits (and 500)')
for name, stop, iso in (('0.5x, f/2.2, ISO 32', 2.2, 32), ('1x, f/1.78, ISO 55', 1.78, 55)):
    for t in (30, 40, 60, 80, 125):
        full = [math.pi * n * .9 / (4 * stop ** 2) / t / (78 / iso) for n in (300, 500)]
        print(f'{name:22s} 1/{t:<4d} {full[0]:.0%}  ({full[1]:.0%})')
