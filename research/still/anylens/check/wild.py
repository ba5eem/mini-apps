"""Bends that find.py was not made for.  Used by find-wild.py (quick photos) and wild-raw.py (whole reads).  SIMULATION ONLY.  Written by the checker; nothing here is taken from ../lens.py.

find.py knows one shape: 1 + a r^2 + b r^4 round one middle, and a flat picture.  These go past that:

  moustache  r^2, r^4 and r^6 with changing signs, so that the bend goes one way, back, and the first way again; its middle up to 60 camera pixels off
  aside      the same, its middle 200 to 450 camera pixels off
  slanted    r^2 and r^4, and the lens sits crooked: the two numbers for that (x y and r^2 + 2 x^2) that a .dng can hold as well
  ripple     r^2 and r^4, and a ripple of 2 to 5 camera pixels, 500 to 1200 pixels long, that has nothing to do with any middle
  rows       r^2 and r^4, and the hand shakes while the rows are read: an S from top to bottom, 3 to 8 camera pixels to each side
  curved     a monitor that is bent round the person, with a radius of 1000 to 1800 mm, code 200 mm wide, taken from 150 mm.  Not a lens at all: two sides bow, two don't
Sizes are given where the code is: R, the distance of its corner from the photo's middle.
"""
import numpy as np

W, H = 4032, 3024


class Wild:
    """straight(photo place) -> where a lens without a bend would have it; bent() the other way, by going back and forth.  Both from the photo's middle, in camera pixels."""

    def __init__(self, R, x0=0., y0=0., c=(0., 0., 0.), slant=(0., 0.), waves=(), rows=(0., 1., 0.), curved=0.):
        self.R, self.x0, self.y0, self.c, self.slant, self.waves, self.rows, self.curved = R, x0, y0, c, slant, waves, rows, curved
        self.a, self.b = c[0], c[1]                                    # only printed by ../find-test.py

    def straight(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        for A, L, way, start, to in self.waves:                         # small, so its own inverse near enough: it IS the definition
            q = A * np.sin(2 * np.pi * (x * np.cos(way) + y * np.sin(way)) / L + start)
            x, y = x + q * np.cos(to), y + q * np.sin(to)
        A, L, start = self.rows
        x, y = x + A * np.sin(2 * np.pi * y / L + start), y + .4 * A * np.cos(2 * np.pi * y / L + start)
        dx, dy = (x - self.x0) / self.R, (y - self.y0) / self.R
        r = np.sqrt(dx * dx + dy * dy)
        q = np.minimum(r, 1.35)                                        # past the code's corner by a third it goes on evenly and does not fold
        g = 1 + self.c[0] * q ** 2 + self.c[1] * q ** 4 + self.c[2] * q ** 6
        s, t = self.slant
        far = np.where(r > 1.35, 1.35 / np.maximum(r, 1e-9), 1)
        ex, ey = dx * far, dy * far
        X = dx * g + (2 * s * ex * ey + t * (q * q + 2 * ex * ex))
        Y = dy * g + (s * (q * q + 2 * ey * ey) + 2 * t * ex * ey)
        if self.curved:                                                # the photo shows what is nearer bigger: place on the straight picture = photo place x (1 - rise / distance)
            k = 1 / (1 + self.curved * np.minimum(np.abs(X), 1.35) ** 2)
            X, Y = X * k, Y * k
        return X * self.R + self.x0, Y * self.R + self.y0

    def bent(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        x, y = u.copy(), v.copy()
        for n in range(200):
            X, Y = self.straight(x, y)
            dx, dy = u - X, v - Y
            x, y = x + .8 * dx, y + .8 * dy
            if max(np.abs(dx).max(), np.abs(dy).max()) < 1e-4:
                return x, y
        return x, y


def folds(lens, reach):
    """Does the bend fold the picture over itself within this distance of the middle?"""
    g = np.linspace(-reach, reach, 81)
    X, Y = np.meshgrid(g, g)
    x, y = lens.straight(X, Y)
    d = g[1] - g[0]
    det = (np.diff(x, axis=1)[:-1] * np.diff(y, axis=0)[:, :-1] - np.diff(x, axis=0)[:, :-1] * np.diff(y, axis=1)[:-1]) / d ** 2
    return det.min() < .35


def bow(lens, half):
    """The four sides' middles against the straight line between their corners, code straight in the middle of the photo, camera pixels; + is outwards."""
    e = np.array([-1., 0, 1]) * half
    out = []
    for u, v, sign in ((e, e * 0 - half, (0, -1)), (e, e * 0 + half, (0, 1)), (e * 0 - half, e, (-1, 0)), (e * 0 + half, e, (1, 0))):
        x, y = lens.bent(u, v)
        out.append(sign[0] * (x[1] - (x[0] + x[2]) / 2) + sign[1] * (y[1] - (y[0] + y[2]) / 2))
    return np.array(out)


def draw(kind, rng, m, most=12.):
    """A bend of this kind by lot, for a code with m camera pixels to a cell, the sides bowed by up to `most` cells or so."""
    half = m * 375 / 2
    R = half * 2 ** .5
    far = lambda a, b: (lambda d, w: (d * np.cos(w), d * np.sin(w)))(rng.uniform(a, b), rng.uniform(0, 2 * np.pi))
    for _ in range(500):
        one = rng.choice([-1, 1])
        size = rng.uniform(.03, .16)
        plain = (one * size * rng.uniform(-.5, 1), one * size * rng.uniform(-1, 1), 0.)
        if kind in ('moustache', 'aside'):
            c = one * size * np.array([rng.uniform(.6, 1.2), -rng.uniform(1.5, 2.6), rng.uniform(.8, 1.6)])
            lens = Wild(R, *far(0, 60) if kind == 'moustache' else far(200, 450), c=tuple(c))
        elif kind == 'slanted':
            lens = Wild(R, *far(0, 60), c=plain, slant=tuple(rng.uniform(.004, .012, 2) * rng.choice([-1, 1], 2)))
        elif kind == 'ripple':
            lens = Wild(R, *far(0, 60), c=plain, waves=[(rng.uniform(1, 2.5), rng.uniform(500, 1200), rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)) for _ in range(2)])
        elif kind == 'rows':
            lens = Wild(R, *far(0, 60), c=plain, rows=(rng.uniform(3, 8), rng.uniform(2000, 5000), rng.uniform(0, 6.28)))
        elif kind == 'curved':
            radius = rng.uniform(1000, 1800)
            lens = Wild(R, c=(rng.uniform(-.01, .01), 0., 0.), curved=(2 ** .5 * 100) ** 2 / (2 * radius) / 150)
        else:
            raise ValueError(kind)
        if not folds(lens, 1.2 * R) and np.abs(bow(lens, half)).max() < most * m:
            return lens
    raise ValueError('no such bend')
