"""A lens that bends by r^2 and r^4 round a middle of its own.  Used by find.py; the last two functions only by the trials.  EXPERIMENT."""
import numpy as np

SIDE = 375                                                             # cells along a side of the code


class Lens:
    """Straight place = middle + (place - middle) (1 + a r^2 + b r^4), r = 1 half the photo's diagonal away from the middle of the bend.
    x, y: where that middle is, from Places.centre, in camera pixels.  It stands where ../final/frame.py has its one number k1."""

    def __init__(self, a, b, x, y, half):
        self.a, self.b, self.x, self.y, self.half = float(a), float(b), float(x), float(y), half
        r = np.linspace(0, 1.4, 2801)
        out = r * self.grow(r * r)
        turn = np.flatnonzero(np.diff(out) < .05 * (r[1] - r[0]))      # past here the numbers would fold the picture back over itself: nothing lies there
        n = turn[0] + 1 if len(turn) else len(r)
        n = max(n, 2)
        self.r, self.out = np.append(r[:n], 11.), np.append(out[:n], out[n - 1] + (11 - r[n - 1]) * max(.05, (out[n - 1] - out[n - 2]) / r[1]))
        self.last = r[n - 1]

    def grow(self, r2):
        return 1 + self.a * r2 + self.b * r2 * r2

    def straight(self, x, y):
        x, y = x - self.x, y - self.y
        r = np.sqrt(x * x + y * y) / self.half
        g = np.where(r < self.last, self.grow(r * r), np.interp(r, self.r, self.out) / np.maximum(r, 1e-9))
        return x * g + self.x, y * g + self.y

    def bent(self, x, y):
        x, y = x - self.x, y - self.y
        out = np.sqrt(x * x + y * y) / self.half
        r = np.interp(out, self.out, self.r)                           # there is always an answer, and it never jumps
        q = r * r
        near = r < self.last * .999
        r = np.where(near, r - (r * self.grow(q) - out) / np.where(near, 1 + 3 * self.a * q + 5 * self.b * q * q, 1), r)
        g = r / np.maximum(out, 1e-9)
        g = np.where(out < 1e-6, 1, g)
        return x * g + self.x, y * g + self.y


def flatly(M, x, y):
    w = np.stack([x, y, np.ones_like(x)], -1) @ M.T
    return w[..., 0] / w[..., 2], w[..., 1] / w[..., 2]


def bow_of(lens, m):
    """Cells: the middle of a side against the straight line between its corners, the code straight in the middle of the photo."""
    a = m * SIDE / 2
    x, y = lens.bent(np.array([-a, 0., a]) + lens.x, np.array([-a, -a, -a]) + lens.y)
    return ((y[0] + y[2]) / 2 - y[1]) / m


def lens_for(bow, b, m, half, x=0., y=0.):
    """A bend whose r^4 part is b and that bows the sides by `bow` cells: the r^2 part that does it, by halving.  None if there is none without a fold inside the code's corner."""
    lo, hi = -1.5, 1.5
    for _ in range(40):
        a = (lo + hi) / 2
        lo, hi = (a, hi) if bow_of(Lens(a, b, x, y, half), m) < bow else (lo, a)
    lens = Lens(a, b, x, y, half)
    corner = m * SIDE / 2 * 2 ** .5 / half
    return lens if abs(bow_of(lens, m) - bow) < .05 and lens.last * (1 + a * lens.last ** 2 + b * lens.last ** 4) > 1.1 * corner else None
