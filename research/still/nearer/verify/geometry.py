#!/usr/bin/env python3
"""The geometry and the light of a close-up, worked out again from scratch, without close.py, tips.py or light.py.  COMPUTED.

    python3 geometry.py        prints geometry.txt

Everything starts from the lens in millimetres, not from close.py's focal length in pixels.
"""
import numpy as np
F, PITCH, N = 2.22, .0014, 2.2                                             # mm, mm, f-number: iPhone 14 Pro to 16, ultra-wide
LONG35 = 34.615                                                            # the long side of a 4:3 picture as big across as 35 mm film
rad, deg = np.radians, np.degrees
print(__doc__.split('\n')[0], '\n')
f_a, f_b = F / PITCH, 13 / LONG35 * 4032
f_c = 14 / LONG35 * 4032
print(f'1. Focal length in pixels of a 12 MP photo: 2.22 mm / 1.4 um = {f_a:.0f}; from "13 mm" {f_b:.0f}; from "14 mm" {f_c:.0f}.  close.py has 1586.')
print(f'   120 degrees corner to corner in a straightened photo of 4032 x 3024 would be f = {2520 / np.tan(rad(60)):.0f}.')
print('\n2. How the code is seen.  "corner" is the angle there; "room" the page left above and below it (cells) if it is dead centre.')
for name, cell in (('exact Mac', 2 * 25.4 / 224), ('usual Mac', 2 * 25.4 / 224 * 2560 / 2940), ('exact MacBook Pro', 2 * 25.4 / 254), ('iPad', 2 * 25.4 / 264), ('iPhone', 3 * 25.4 / 460)):
    for m in (6.6, 5.9, 5.2, 4.6):
        for f in (1586,):
            d = cell * f / m
            c = deg(np.arctan(cell * 375 / 2 ** .5 / d))
            print(f'   {name:18s} cell {cell:.4f} mm, m {m}: lens {d:5.1f} mm away, code {cell * 375:5.1f} mm wide, corner {c:4.1f}, side {deg(np.arctan(cell * 187.5 / d)):4.1f}, room {(3024 / m - 375) / 2:5.1f}')
print('\n3. Light in the code\'s corner against its middle (m 5.9, whole photo).  Screen: cos^p; lens: cos^2.2 (close.py) or cos^4 (a plain lens).')
c = np.arctan(375 / 2 ** .5 * 5.9 / 1586)
for what, p in (('LCD, cos^5 as in close.py', 5), ('LCD, cos^5.5 (55% lost at 30 degrees)', 5.5), ('LCD, cos^7 (62% lost at 30: the worst iPad)', np.log(.38) / np.log(np.cos(rad(30)))), ('LCD, cos^4.4 (47% lost at 30: the best iPad)', np.log(.53) / np.log(np.cos(rad(30)))), ('OLED, cos^2', 2)):
    print(f'   {what:46s} screen {np.cos(c) ** p:.3f}   with the lens {np.cos(c) ** (p + 2.2):.3f}   with a plain lens {np.cos(c) ** (p + 4):.3f}')
print('   Noise there, as a share of white THERE, for 1.3% in the middle: ' + ', '.join(f'light {x}: {1.3 / x ** .5:.1f}%' for x in (.3, .1, .087, .05)))
print('\n4. Electrons and noise at white, 60% of the light meter\'s full scale or not.  400 nits, f/2.2, focused at 55 mm.')
lux = np.pi * 400 * .9 / (4 * N * N) / (1 + F / 55) ** 2
el = lambda t, um: lux * t / 300 / 3.61e-19 * 1e-12 * .25 * um * um           # 1 lux s = 1/300 J per square metre; 3.61e-19 J a photon at 550 nm; a quarter kept
for um in (1.4, .7):
    print(f'   photosite {um} um: ' + '   '.join(f'1/{round(1 / t)} s {el(t, um):6.0f} e, {100 / el(t, um) ** .5:.1f}%' for t in (1 / 120, 1 / 60, 1 / 40, 1 / 30)))
print('   A 1.4 um photosite holds about 6,000 to 10,000 electrons (usual figures).  If white may fill 60% of that, the least noise one short photo can have is '
      + ', '.join(f'{100 / (.6 * w) ** .5:.1f}% ({w})' for w in (6000, 8000, 10000)) + '.')
print('   close.py uses 1.4 um for CROP48 too, whose photosites are 0.7 um: with nits= its noise there is half of what it should be.')
print('\n5. How far off the plane of focus before the spot of light is one pixel in sigma (radius/2), 12 MP:')
for d in (47, 55, 65):
    a = F / N
    z = 1 / (1 / d - 2 * 2 / (a * 1586))                                     # sigma = a/2 f |1/z - 1/d| / 2 = 1
    print(f'   {d} mm: {z - d:.1f} mm further or {d - 1 / (1 / d + 4 / (a * 1586)):.1f} mm nearer')
print('\n6. What 14 of 14 can say: with 95% sureness the true share read is above ' + f'{.05 ** (1 / 14):.2f}; 5 of 5: above {.05 ** .2:.2f}; 3 of 3: above {.05 ** (1 / 3):.2f}.  And only for photos like these pretend ones.')
print('\n7. Flicker of an OLED phone: light in 240 or 480 short pulses a second.  How uneven bands can be if the light is on for half the time and wholly off between:')
for hz in (240, 480):
    row = []
    for t in (40, 60, 120, 50, 97, 250):
        ph = np.linspace(0, 1, 400, endpoint=False)[:, None]
        got = ((ph + np.linspace(0, hz / t, 40000)[None]) % 1 < .5).mean(1)
        row.append(f'1/{t} s {100 * (got.max() - got.min()) / got.mean():.0f}%')
    print(f'   {hz} pulses: ' + ', '.join(row))
print('   So 1/40, 1/60 and 1/120 s are safe and a time the phone picks itself is not.  close.py has no flicker.')

print('\n8. How exactly must the phone be held?  Share of 20,000 ways in which the whole code and 3 cells of page are in the photo (12 MP, whole photo).')
print('   The tilt is anywhere up to the figure, not always as much; the code is off the middle by up to so many millimetres each way; turned by up to 5 or 10 degrees.')
rng = np.random.default_rng(5)


def inside(d, cell, tilt, off, turn, n=20000, just=False):
    """The lens at the origin looking along z; the code's centre at distance d along it, moved over by up to `off` mm; the screen turned and tipped."""
    a, b, c = rng.uniform(0, 2 * np.pi, n), rad(tilt) * (1 if just else np.sqrt(rng.uniform(0, 1, n))) * np.ones(n), rad(rng.uniform(-turn, turn, n))
    h, ok = 190.5 * cell, np.ones(n, bool)
    ox, oy = rng.uniform(-off, off, (2, n))
    ax, ay = np.cos(a), np.sin(a)                                          # the axis the screen is tipped about, in the photo's plane
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, y = h * (sx * np.cos(c) - sy * np.sin(c)), h * (sx * np.sin(c) + sy * np.cos(c))
        along, across = x * ax + y * ay, -x * ay + y * ax                  # Rodrigues' rule for a point in the plane
        X, Y, Z = along * ax - across * np.cos(b) * ay + ox, along * ay + across * np.cos(b) * ax + oy, d + across * np.sin(b)
        ok &= (abs(1586 * X / Z) < 2016) & (abs(1586 * Y / Z) < 1512)
    return ok.mean()


print('   usual Mac               tilt up to 10, turn 5:  off 1 mm (as in the count)   5 mm   10 mm  | tilt up to 15, turn 10:  1 mm   5 mm   10 mm')
for d in (47, 50, 53, 56, 60, 65, 70, 75):
    print(f'   lens {d} mm away (m {.1975 * 1586 / d:.1f})      ' + '      '.join(f'{100 * inside(d, .1975, 10, o, 5):4.0f}%' for o in (1, 5, 10)) + '     |      ' + '      '.join(f'{100 * inside(d, .1975, 15, o, 10):4.0f}%' for o in (1, 5, 10)))
print('   In the count the usual Mac was 52 to 55 mm away and the code at most 1 mm off the middle (5 cells); a hand holding a phone wanders about 6 mm in 2 seconds.')
print('   Tipped by exactly 10 degrees, off by up to 1 mm, to set against ../tips.txt: ' + ', '.join(f'{d} mm {100 * inside(d, .1975, 10, 1, 5, just=True):.0f}%' for d in (47.46, 52.2, 56)) + ' (there 46%, 100%, 100%); by 15: ' + ', '.join(f'{d} mm {100 * inside(d, .1975, 15, 1, 5, just=True):.0f}%' for d in (52.2, 56)) + ' (there 65%, 99%).')
print('\n9. The phone against the laptop.  Its close-up lens is 15 to 35 mm from the top edge and the phone about 150 mm long.  Held upright and parallel to the screen it reaches')
print('   115 to 135 mm below the middle of the code.  The picture on a 13-inch MacBook Air is 179 to 189 mm high.  With the code in the middle of it the phone would end 20 to 45 mm')
print('   below the picture, 5 cm in front of the screen, where the keyboard is.  So it has to be held sideways (71 mm: fits) or upside down, or the code shown high up.')
print('\n10. Light the phone throws back: a phone 53 mm away is lit by the page and mirrored by the glass.')
for back, r in (('black', .05), ('light titanium or white', .5)):
    print(f'   {back} back: ' + ', '.join(f'glass that mirrors {g:.0%}: {100 * r * .9 * g / .183:.1f}% of the white in the code\'s corner' for g in (.015, .045)))
print('   close.py has a floor of 3% of the white, which gets darker with it.')
