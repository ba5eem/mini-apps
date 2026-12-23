#!/usr/bin/env python3
"""How many camera pixels a cell can have: how near each iPhone's main camera focuses, and how big a code 375 page
pixels wide is on each screen.  COMPUTED from specifications and from focus distances that others have published.

    python3 reach.py > reach.txt

camera pixels to a cell  m = cell / photosite x focal / (distance - focal)     (distance counted from the lens)
At 1x the photosite is the 12-megapixel one.  At 2x it is half as wide on the phones that have a 48-megapixel sensor;
on the older ones 2x only enlarges the picture, so nothing is gained and it isn't listed.
"""
# phone, focal mm, 35 mm figure, 48 MP sensor, nearest focus mm, where that figure is from, trust
PHONES = [
    ('12 Pro', 4.2, 26, False, 120, "Apple, WWDC21 talk 10047", 'high'),
    ('12 Pro Max', 5.1, 26, False, 150, "Apple, WWDC21 talk 10047", 'high'),
    ('13 Pro', 5.7, 26, False, 150, "read from the phone by the makers of Halide", 'high'),
    ('14 Pro', 6.86, 24, True, 200, "read from the phone by the makers of Halide", 'high'),
    ('15 Pro', 6.765, 24, True, 200, "read from the phone by the Halide app, posted by a user", 'high'),
    ('16 Pro', 6.765, 24, True, 167, "one reviewer's ruler, how is not said", 'low'),
    ('17 Pro Max', 6.765, 24, True, 150, "one forum user's ruler", 'low'),
    ('Air', 5.96, 26, True, 100, "the same forum user's ruler", 'low'),
]
SCREENS = [  # name, real pixels to an inch, real pixels to a page pixel, source of the first
    ('MacBook Air 13, exact setting', 224, 2.0), ('MacBook Air 13, usual setting', 224, 2560 / 1470), ('MacBook Pro 14, 1512 wide', 254, 2.0), ('iPad', 264, 2.0), ('iPhone', 460, 3.0)]


def m(cell, focal, eq, zoom, d):
    pitch = focal * 34.615 / eq / 4032 / zoom          # mm; 34.615 is the long side of a 4:3 picture with 35 mm film's diagonal
    return cell / pitch * focal / (d - focal)


if __name__ == '__main__':
    print(__doc__.split('\n\n')[0], '\n')
    for name, ppi, r in SCREENS:
        w = 375 * r * 25.4 / ppi
        print(f'{name:32s} {ppi} pixels to the inch, {r:.3f} to a page pixel: a code of 375 is {w:.1f} mm wide, a cell {w / 375:.4f} mm')
    print('A 14-inch MacBook Pro set to look 1,512 page pixels wide draws a page exactly: 3,024 real pixels across, two to one.')
    print('\nCamera pixels to a cell at the nearest focus.  * : the code would be wider than 90% of the short side of the photo (3,024 pixels), so back away to m = 7.3.\n')
    print(f"{'phone':11s} {'zoom':4s} {'nearest':>8s} | " + ' | '.join(f'{s[0][:28]:>28s}' for s in SCREENS) + ' | figure from (trust)')
    for p, f, eq, quad, d, src, trust in PHONES:
        for z in ((1, 2) if quad else (1,)):
            cells = []
            for _, ppi, r in SCREENS:
                v = m(r * 25.4 / ppi, f, eq, z, d); cells.append(f"{v:27.1f}{'*' if v * 375 > .9 * 3024 else ' '}")
            print(f"{p if z == 1 else '':11s} {z}x   {d / 10 if z == 1 else 0:6.1f} cm | ".replace('   0.0 cm', '         ') + ' | '.join(cells) + (f' | {src} ({trust})' if z == 1 else ' |'))
    print('\nThe distance that gives the m of the tables in ../README.md, by a 24 mm main camera (14 Pro to 17 Pro) and a 26 mm one (15, 16, 17, Air), in cm:')
    for name, ppi, r in SCREENS:
        cell = r * 25.4 / ppi
        want = {'MacBook Air 13, exact setting': (3.3, 6.6), 'MacBook Air 13, usual setting': (2.9, 6.0), 'MacBook Pro 14, 1512 wide': (3.3, 6.6)}.get(name, (None, 5.0) if name == 'iPhone' else (3.0, 6.0))
        out = []
        for z, t in zip((1, 2), want):
            if t:
                for f, eq in ((6.765, 24), (5.96, 26)):
                    pitch = f * 34.615 / eq / 4032 / z; out.append(f'{eq} mm {z}x m {t}: {(cell / pitch * f / t + f) / 10:.1f}')
        print(f'   {name:32s}', '; '.join(out))
