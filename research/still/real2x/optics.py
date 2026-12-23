#!/usr/bin/env python3
"""The blur an iPhone's main camera should have, worked out from its specifications.  COMPUTED, nothing measured,
except the lens, which is fitted to one published measurement.

    python3 optics.py > optics.txt

Four parts, each written as the contrast it leaves (its MTF) at the finest detail a code has: one light and one dark
cell, 2m camera pixels.  They are multiplied, and the product is turned into the sigma of the Gaussian that would leave
the same contrast there.
  diffraction   the spreading of light in a hole this wide, at 0.53 micrometres (green)
  photosite     light is gathered over the whole width of a photosite.  At 1x four photosites work as one.
  lens          a Gaussian, 0.63 micrometres on the sensor in the middle, 1.45 near the edge.  From a measurement
                of one iPhone 14 Pro (see lens()).
  filling in    each photosite sees one colour, and the rest is worked out from its neighbours: taken as a Gaussian of
                0.35 pixel for ordinary photos, none for raw.  At 2x the sensor's colours lie in blocks of four, so
                more has to be worked out: 0.35 to 0.8 is tried.
"""
import numpy as np

# name, focal length mm, f-number, photosite micrometres at 1x (12 MP), 35 mm figure, has a 48 MP sensor.  From the
# files' own EXIF; the photosite is focal length x 34.6 / 35 mm figure / 4032, which agrees with the published sizes.
PHONES = [('XR, XS, 11', 4.25, 1.8, 26, False), ('12, 12 mini, 12 Pro', 4.2, 1.6, 26, False), ('12 Pro Max, 13, 14', 5.1, 1.6, 26, False),
          ('13 Pro', 5.7, 1.5, 26, False), ('14 Pro', 6.86, 1.78, 24, True), ('15 Pro, 16 Pro, 17 Pro', 6.765, 1.78, 24, True), ('15, 16, 17, Air', 5.96, 1.6, 26, True)]
GREEN = 0.53e-3                                              # mm


def diffraction(f, N):
    x = np.clip(f * GREEN * N, 0, 1)
    return 2 / np.pi * (np.arccos(x) - x * np.sqrt(1 - x * x))


def gauss(f, s):
    return np.exp(-2 * np.pi ** 2 * s ** 2 * f ** 2)


def sigma(mtf, f):
    return np.sqrt(-np.log(mtf) / (2 * np.pi ** 2)) / f


def lens():
    """Lens blur, sigma in mm, from the published chart of one iPhone 14 Pro (f/1.78, 48 MP ProRAW, 140 lines/mm):
    contrast 0.68 in the middle, about 0.50 halfway out, 0.35 near the edge.  Light spreading and a photosite of
    1.22 micrometres are divided out.  ProRAW is sharpened by an unknown amount, so the true lens is softer."""
    f = 140.0
    rest = diffraction(f, 1.78) * np.sinc(f * 1.22e-3)
    return {k: float(sigma(min(v / rest, .999), f)) for k, v in (('middle', .68), ('halfway', .50), ('edge', .35))}


if __name__ == '__main__':
    L = lens()
    print(__doc__.split('\n\n')[0].replace('\n', ' '), '\n')
    print('Lens fitted to one iPhone 14 Pro, sigma in micrometres:', {k: round(v * 1000, 2) for k, v in L.items()}, '\n')
    print('Worked example, iPhone 15 Pro at 1x, a cell 3.3 camera pixels wide, middle of the picture:')
    p = 6.765 * 34.615 / 24 / 4032; f = 0.5 / 3.3 / p
    for n, v in (('diffraction', diffraction(f, 1.78)), ('photosite', np.sinc(f * p)), ('lens', gauss(f, L['middle'])), ('filling in', gauss(f, .35 * p))):
        print(f'   {n:12s} leaves {v:.3f} of the contrast at {f:.0f} lines/mm: sigma {sigma(v, f) / p:.2f} pixels')
    print('\nSigma in camera pixels. "raw": diffraction, photosite and lens. "ordinary": with the filling in too.  Before any sharpening.')
    print('pretend.py keeps the photosite apart, so "as --blur" is the raw one without it.\n')
    print(f"{'iPhone':24s} {'where':8s} | 1x: um  raw  ordinary as --blur | 2x: um  raw  ordinary     as --blur | 2x / 1x: raw  as --blur  ordinary")
    for name, F, N, eq, quad in PHONES:
        for where in ('middle', 'halfway', 'edge'):
            row = {}
            for z in (1, 2):
                p = F * 34.615 / eq / 4032 / (z if quad else 1)      # an old phone's 2x only enlarges the picture
                f = 0.5 / (3.3 * (z if quad else 1)) / p
                raw = diffraction(f, N) * np.sinc(f * p) * gauss(f, L[where])
                fill = [gauss(f, s * p) for s in ((.35, .35) if z == 1 else (.35, .8))]
                row[z] = (p * 1000, sigma(raw, f) / p, [sigma(raw * q, f) / p for q in fill], sigma(raw / np.sinc(f * p), f) / p)
            a, b = row[1], row[2]
            left = f"{name if where == 'middle' else '':24s} {where:8s} |    {a[0]:.2f} {a[1]:.2f}  {a[2][0]:.2f}     {a[3]:.2f}      |"
            print(left + (f"    {b[0]:.2f} {b[1]:.2f}  {b[2][0]:.2f} to {b[2][1]:.2f} {b[3]:.2f}      |          {b[1] / a[1]:.2f} {b[3] / a[3]:.2f}       {b[2][0] / a[2][0]:.2f} to {b[2][1] / a[2][0]:.2f}" if quad else '    (enlarged 1x: twice as soft)'))
