#!/usr/bin/env python3
"""Why the sharp middle crop of a 48-megapixel phone shows colour stripes, and at which distances and blurs.  COMPUTED.

    python3 stripes.py          prints stripes.txt

A computer's or tablet's screen has red, green and blue stripes, each a third of a screen pixel wide, so its red alone is a comb with the period of
the screen's pixels.  On a sensor with its colours in blocks of 2 x 2 the red photosites come in a pattern that repeats every 4.  Where the
comb's period is near 4 photosites, too, the red is seen brighter and darker in slow waves, the blue in other ones.  Filling in the missing
colours cannot undo that: the red photosites did not see what lies between them.  Only green, which repeats in another way, escapes.
"swing": how much the red swings, top to bottom, as a share of its mean, if the photosites took it as points in a row; wave: over how many cells.
"""
import numpy as np


def swing(P, blur, every):
    """P: the screen pixel's width in camera pixels -> (swing, the wave's length in camera pixels), the worst of the comb's first three tones."""
    worst = (0.0, np.inf)
    for k in (1, 2, 3):
        f = k / P
        off = abs(f - np.round(f * every) / every)
        size = 2 * np.sinc(k / 3) * np.exp(-2 * np.pi ** 2 * (blur ** 2 + 1 / 12) * f * f)      # the photosite's own width is the 1/12
        if round(f * every) and 2 * size > worst[0]:
            worst = (2 * abs(size), 1 / off if off else np.inf)
    return worst


print(__doc__.split('\n')[0])
print('\nscreen      cell of m camera pixels: swing of the red (length of its waves in cells) at a blur of 0.7, 0.8 (the least a perfect f/2.2 lens leaves), 1.0, 1.2, 1.5')
for name, pixels, ms, every in (('exact Mac, tablet; 48 MP middle', 2, (5, 6, 6.6, 7.2, 8, 9), 4), ('usual Mac; 48 MP middle', 1.7414, (5, 6, 6.6, 7.2, 8, 9), 4),
                                ('exact Mac, tablet; plain 2 x 2 pattern', 2, (4, 4.6, 5.4, 6.6), 2), ('usual Mac; plain 2 x 2 pattern', 1.7414, (4, 4.6, 5.4, 6.6), 2)):
    print(name)
    for m in ms:
        print(f'   m {m:3.1f}   ' + '   '.join('{:4.0%} ({:3.0f})'.format(a, w / m) for a, w in (swing(m / pixels, b, every) for b in (.7, .8, 1.0, 1.2, 1.5))))
