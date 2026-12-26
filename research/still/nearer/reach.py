#!/usr/bin/env python3
"""What each camera of each iPhone gives a cell of a still code when it goes as near as it can.  COMPUTED from specifications.

    python3 reach.py > reach.txt

For each camera and screen: the distance, camera pixels to a cell (m), how steeply the middle of a side and a corner of the
code are seen, the blur that diffraction alone leaves (sigma, camera pixels), how far the code may lie out of the plane of
focus before that alone blurs by one camera pixel, and how dark the corners come out beside the middle.

    m = cell / distance x focal / photosite        (a flat picture, square on, through a lens whose bend has been undone)
The code may fill 90% of the short side of the photo, so "nearest" is held back by that as well as by the focus.
"""
import numpy as np
LONG = 34.615                                       # mm: the long side of a 4:3 picture with 35 mm film's diagonal
# name, phones, focal mm, f-number, photosite um, long and short side of the photo in photosites, nearest focus mm, 35 mm figure, trust in the nearest focus
CAMERAS = [
    ('close-up 13 Pro', 1.57, 1.8, 1.0, 4032, 3024, 20, 13, 'the phone\'s own report (WebKit bug 260327)'),
    ('close-up 14 Pro, 15 Pro, 16', 2.22, 2.2, 1.4, 4032, 3024, 20, 13, 'Apple says 2 cm'),
    ('close-up 16 Pro, 17, 17 Pro, 18 Pro, 48 MP', 2.22, 2.2, 0.7, 8064, 6048, 20, 13, 'Apple says 2 cm'),
    ('   the same, middle of it, as its 1x (24 mm)', 2.22, 2.2, 0.7, 4032, 3024, 20, 24, 'as above'),
    ('main 13 Pro', 5.7, 1.5, 1.9, 4032, 3024, 150, 26, 'the phone\'s own report'),
    ('main 14 Pro, 15 Pro', 6.8, 1.78, 2.44, 4032, 3024, 200, 24, 'the phone\'s own report'),
    ('main 17 Pro', 6.765, 1.78, 2.44, 4032, 3024, 150, 24, 'a user\'s ruler'),
    ('main Air', 5.96, 1.6, 2.0, 4032, 3024, 100, 26, 'the same user\'s ruler'),
    ('tele 3x, 13 Pro to 15 Pro', 9.0, 2.8, 1.0, 4032, 3024, 600, 77, 'Apple, WWDC21, says 60 cm for the 12 Pro Max kind; not checked for these'),
    ('tele 5x, 15 Pro Max, 16 Pro', 15.66, 2.8, 1.12, 4032, 3024, 1300, 120, 'commonly said to be about 1.3 m; not checked'),
    ('tele 4x, 17 Pro, 18 Pro, 48 MP', 16.0, 2.8, 0.7, 8064, 6048, 1000, 100, 'a guess: a reviewer says only a little nearer than the 5x'),
    ('front 14 to 16 (autofocus)', 2.69, 1.9, 1.0, 4032, 3024, 200, 23, 'a guess: nothing published was found'),
]
SCREENS = [('exact Mac', 224, 2.0), ('usual Mac', 224, 2560 / 1470), ('iPad', 264, 2.0), ('iPhone', 460, 3.0)]
LCD, OLED = 5.0, 2.0                                # light falls as cos to this power: see sources.txt


def look(cam, screen, corner=None):
    name, f, N, um, long_, short, near, eq, _ = cam
    fpx = eq / LONG * long_                         # focal length in photosites of the straightened photo
    cell = screen[2] * 25.4 / screen[1]
    d = max(near, cell * fpx * 375 / (0.9 * short))
    if corner:
        d = max(d, cell * 375 / 2 * 2 ** .5 / np.tan(np.radians(corner)))
    m = cell / d * fpx
    side, cor = [np.degrees(np.arctan(cell * 375 / 2 * k / d)) for k in (1, 2 ** .5)]
    # diffraction: a Gaussian with the same loss of contrast at the finest detail of a cell pattern, 0.5 cycles a cell
    lam, nu = 0.00055, 0.5 / m / (um / 1000)        # mm; cycles a mm on the sensor
    x = min(nu * lam * N * (1 + f / d), 0.999)
    mtf = 2 / np.pi * (np.arccos(x) - x * np.sqrt(1 - x * x))
    diff = np.sqrt(-np.log(mtf) / (2 * np.pi ** 2)) / (nu * um / 1000)
    # out of focus by z: a disc of radius (opening / 2) x (focal in photosites) x z / d^2; its sigma is half its radius
    z1 = 2 * d * d / (f / N / 2 * fpx)
    dark = np.cos(np.radians(cor)) ** ((LCD if 'Mac' in screen[0] or screen[0] == 'iPad' else OLED) + (2.2 if eq < 20 or 'middle' in name else 4))
    return d, m, side, cor, diff, z1, dark


if __name__ == '__main__':
    print(__doc__.split('\n\n')[0]); print()
    print('"far"  the corners seen at 38 degrees at most.  Only for cameras that see wider than that.')
    print(f"{'':46s}{'screen':10s} {'distance':>8s} {'m':>5s}  {'side':>5s} {'corner':>6s} | {'diffraction':>11s} | {'1 pixel of blur at':>18s} | corner's light, middle = 1")
    for cam in CAMERAS:
        print(f"{cam[0]}   ({cam[1]} mm f/{cam[2]}, {cam[3]} um, {cam[4]} x {cam[5]}; nearest {cam[6] / 10:g} cm: {cam[8]})")
        for s in SCREENS:
            for corner in ((None, 38) if look(cam, s)[3] > 40 else (None,)):
                d, m, side, cor, diff, z1, dark = look(cam, s, corner)
                print(f"{'   far' if corner else '':46s}{s[0]:10s} {d / 10:6.1f} cm {m:5.1f}  {side:4.0f}° {cor:5.0f}° | {diff:8.2f} px | {z1:9.1f} mm off  | {dark:.2f}")
