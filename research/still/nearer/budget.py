#!/usr/bin/env python3
"""From how far, and for how long, to photograph a still code: how much a close-up photo can tell about each cell.  COMPUTED.

    python3 budget.py          prints budget.txt

For every part of the code: the light it sends (a screen seen slanted, the lens's own dark corners), the noise that light leaves (close.py),
and how much of the finest pattern gets through the screen's own pixels, the hand's smear, the lens and the photosites.  From those, the
most bits a cell's red, green and blue could tell together if the levels were spread like a bell curve (Shannon's sum over all patterns), as a share of the
9 bits that three colours of 8 levels hold.  p100 needs 0.67 of them and f 0.70, and a real reader needs some to spare.
Left out: what saving as an ordinary photo costs, tilt, the sensor's colour pattern, and that 8 levels are not a bell curve.  So the numbers are too good; what
they are for is to compare one distance or time with another.
"""
import sys
import numpy as np
from scipy.special import j1
import close, pretend
n = 24
F = (np.arange(n) + .5) / n * .5                                            # cycles a cell, both ways, 0 to 1/2
FY, FX = np.meshgrid(F, F, indexing='ij')
R = np.hypot(FX, FY)
XT = np.array(pretend.XT)


def carried(screen, cam, m, nits=400, time=1 / 120, speed=5, parts=7, photos=1):
    s, a = close.SCREENS[screen], dict(close.USUAL, **close.CAMERAS[cam])
    o = (np.arange(parts) + .5) / parts * 187.5                              # a quarter of the code stands for all
    noise = close.noise_of(nits, time, a['stop'], a['site'] / (2 if a['quad'] else 1))
    kinds = np.sinc(FX) * np.sinc(FY)
    if s['rescale'] != 1:
        kinds = kinds * np.sinc(FX / 2) ** 2 * np.sinc(FY / 2) ** 2 * np.sinc(FX / 1.7414) * np.sinc(FY / 1.7414)
    smear = speed * time / s['cell']
    kinds = kinds * np.sinc(smear * FX / np.sqrt(2)) * np.sinc(smear * FY / np.sqrt(2)) * np.exp(-2 * np.pi ** 2 * R ** 2 / 12 / m ** 2)
    out = []
    for y in o:
        for x in o:
            off = np.arctan(np.hypot(x, y) * m / a['f'])
            b = np.sqrt(a['mid'] ** 2 + (a['side'] ** 2 - a['mid'] ** 2) * min((off / np.deg2rad(35)) ** a['grow'], 4))
            q = 2 * np.pi * R / m * 2 * b
            H = kinds * 2 * j1(q) / q
            light = np.cos(off) ** np.array(s['lcd']) * np.cos(off) ** a['fall']
            A = XT * light * .92 * np.sqrt(63 / 588)                       # what each kind of photosite sees of each colour's spread
            seen = (XT * light * .49).sum(1)
            var = (np.array(pretend.NOISE_GAIN) ** 2) * ((.2 * noise) ** 2 + .96 * noise ** 2 * seen) / (np.array([.25, .5, .25]) * m * m) / photos
            G = (A / var[:, None]).T @ A
            w = np.linalg.eigvalsh(G)
            out.append(np.minimum(.5 * np.log2(1 + w[None, None] * (H ** 2)[..., None]).sum(-1).mean(), 9) / 9)
    return float(np.mean(out)), float(np.min(out))


def main():
    print(__doc__)
    print('Each number: the share for the whole code, and in brackets for its worst part.\n')
    for screen in ('usual', 'exact'):
        for cam in ('wide_careful', 'wide'):
            print(f'{screen} Mac, camera {cam}, 400 nits, a hand moving 5 mm a second.   Time open:   1/250          1/120          1/60           1/30           1/15')
            for m in (6.6, 6.0, 5.4, 4.6, 3.8, 3.0):
                mm = 1586 / m * close.SCREENS[screen]['cell']
                print(f'   m {m}, {mm:3.0f} mm away' + ' ' * 55 + '   '.join('{:.2f} ({:.2f})'.format(*carried(screen, cam, m, time=t)) for t in (1 / 250, 1 / 120, 1 / 60, 1 / 30, 1 / 15)))
    print('\nusual Mac, camera wide_careful, m 6.0, 1/120 s, one thing changed at a time:')
    for name, k in (('as above', {}), ('200 nits', dict(nits=200)), ('120 nits', dict(nits=120)), ('hand 2 mm/s', dict(speed=2)), ('hand 10 mm/s', dict(speed=10)), ('three photos', dict(photos=3)),
                    ('120 nits, 1/60 s', dict(nits=120, time=1 / 60)), ('hand 10 mm/s, 1/250 s', dict(speed=10, time=1 / 250)), ('hand 10 mm/s, 1/60 s', dict(speed=10, time=1 / 60)), ('hand 10 mm/s, 1/30 s', dict(speed=10, time=1 / 30)),
                    ('hand 5 mm/s, 1/30 s', dict(time=1 / 30)), ('120 nits, 1/30 s', dict(nits=120, time=1 / 30))):
        print('   {:24s}{:.2f} ({:.2f})'.format(name, *carried('usual', 'wide_careful', 6.0, **k)))


if __name__ == '__main__':
    main()
