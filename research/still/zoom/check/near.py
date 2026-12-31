"""The other two ways to photograph the code, with the pretend camera of camera.py: the close-up from 5 cm (0.5x) and the 1x camera in front of a monitor.  SIMULATION ONLY.

../../worst/ and ../../desk/ counted these two with cameras whose edges between colours are sharper than in published photos (1.25 pixels, ../sources.txt part 8).  Here all three ways get the
same treatment: the same flaws, the same hold, and colour differences smoothed until their edges are as wide as published photos of that size have them.
Both cameras save 12 megapixels and have the ordinary pattern, one photosite to a colour patch (four joined into one count as one).

  close    0.5x from 5 cm: focal length 1586 pixels, f/2.2, 1.4 um, as in ../../nearer/close.py and ../../other-camera/.  The lens is the middle of "careful" of ../../other-camera/: blur 1.15, at 45
           degrees 2.8
  main15   1x from 15 cm: focal length 3000 pixels, f/1.6, 1.7 um (the 13), as in ../../desk/check/.  Blur 1.2, at 24 degrees 1.6: the middle of "hard" there
  colour   1.5 pixels, which makes edges between colours about 2 pixels wide (edges.py): published 12-megapixel photos have 1.4 to 2.1 (the 13 and the 14, few edges)
"""
import numpy as np
import camera
PHONES = dict(close=dict(f=1586, fnumber=2.2, photosite=1.4, near=50), main15=dict(f=3000, fnumber=1.6, photosite=1.7, near=150))
LENS = dict(close=dict(blur=1.15, blur_corner=2.8, colour=1.5, quiet=.6, quiet_colour=1.0, sharp=.5, bowl=0.0), main15=dict(blur=1.2, blur_corner=1.6, colour=1.5, quiet=.6, quiet_colour=1.0, sharp=.5, bowl=.3))
AT = dict(close=1.0, main15=.45)                                             # tangent of the angle where blur_corner holds
camera.PHONES.update(PHONES)
for _k, _v in LENS.items():
    camera.LENSES['near-' + _k] = _v


def ordinary(H, W):
    y, x = np.mgrid[0:H, 0:W]
    return (y % 2 + x % 2).astype(np.int8)


def load(phone):
    m = camera.load()
    m.CORNER, m.blocks, m.remosaic = AT[phone], ordinary, lambda q, cfa: (q, cfa)
    return m


def draw(rng, screen, phone, lens):
    s = camera.draw(rng, screen, phone, lens)
    s['fringe'] /= 2                                                          # the same lens in pixels twice as big
    if phone == 'close':
        s.update(off_x=s['off_x'] / 6, off_y=s['off_y'] / 6, focus_off=s['focus_off'] / 5)       # 5 cells off the middle at most, and 1 mm out of focus, as the lists of the close-up have it
    return s
