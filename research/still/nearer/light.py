#!/usr/bin/env python3
"""How much light a close-up photo of a screen gets, how much noise that leaves, and how far a hand moves meanwhile.  COMPUTED.

    python3 light.py          prints light.txt.  What the numbers rest on is in sources2.txt
"""
import numpy as np
import close
print(__doc__.split('\n')[0])
print("""
The noise of a white page seen straight on, as a share of it (green photosites; the pretend camera's noise=).
Close-up camera of 14 Pro, 15 Pro, 16 (f/2.2, 1.4 um); 13 Pro (f/1.8, 1.0 um) in brackets.
iso: what makes a white page fill 60% of the sensor's range, if full is 78 / ISO lux seconds.  The 15 Pro's lowest is 32.
screen        time open     1/30          1/60          1/120         1/250""")
for nits in (500, 400, 300, 200, 120):
    row = []
    for t in (1 / 30, 1 / 60, 1 / 120, 1 / 250):
        lux = np.pi * nits * .9 / (4 * 2.2 ** 2) / 1.09
        row.append(f'{close.noise_of(nits, t) * 100:.1f}% ({close.noise_of(nits, t, 1.8, 1.0) * 100:.1f}) iso {.6 * 78 / (lux * t):.0f}')
    print(f'{nits} nits    ' + '  '.join(f'{r:20s}' for r in row))
print("""
How far the picture moves on the sensor while it is open, in camera pixels (a smear of L pixels spreads like a blur of L / 3.5, one way only).
speed in mm a second along the screen, usual Mac
                    from          time open  1/30    1/60    1/120   1/250""")
for name, m in (('close-up, whole code big', 6.6), ('close-up, a little back', 5.4), ('close-up, further back', 4.6), ('main camera, 20 cm', 2.8)):
    for v in (3, 5, 10):
        print(f'{name:26s} m {m}   {v:2d} mm/s   ' + '   '.join(f'{v * t / .1975 * m:5.1f}' for t in (1 / 30, 1 / 60, 1 / 120, 1 / 250)))
print("""
A turn of the phone by 1 degree a second moves the picture by 28 pixels a second here (f 1586): 0.2 pixels in 1/120 s.  Small against the above.""")
