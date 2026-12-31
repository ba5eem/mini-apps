"""Where the code lies in a photo, whatever the lens did to it.  The step that read.py adds; it can be used alone.  EXPERIMENT, tried on pretend photos only.

    python3 find.py photo [photo ...]

../final/frame.py draws straight lines between four corners and looks a few cells to either side of them.  That says beforehand how far a side may bow.  This does not:

  levels    the photo is cut at one brightness after another, in a small copy.  At some of them the black ring round the code, or all of the code, is one dark patch with white all round it.
            No level is singled out, so it doesn't matter how much of the photo is white, and how dark the room is.  As in frame.py it is also done with the darkening of two lenses taken out.
  outline   the rim of such a patch, all the way round, split at its four corners.  However the sides bow, this is them.
  bent      a flat picture seen at an angle, through a lens that bends by r^2 and r^4 round a middle of its own, laid through the rim.  A patch that is something else doesn't fit.
  walk      along the four sides of that, three times: the edge of the ring to a tenth of a camera pixel or so, and the whole fitted again.

-> the same as find_frames() in frame.py: Places, camera pixels to a cell, how well the sides fit (cells); the best fit first.
"""
import os, sys
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
if __name__ == '__main__':
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'final'))
import frame                                                           # ../final/frame.py
from cellcode import SIDE
from lens import Lens, flatly

LEVELS = 24                                                            # how many brightnesses are tried, evenly spaced as factors
SOFT = 2.5, 1.2                                                        # smoothing of the small copy, in its pixels: on a phone's screen only 7 cells of white lie round the code
HOLD = .5, 1.5, .03, .03                                               # how big the bend's two numbers may be, and how far off (of half the photo's diagonal) its middle, before it needs a reason
WANT = np.array([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]], float)


def coarse(self, u, v, plain=frame.Places.coarse):
    """frame.Places' own, but for a Lens."""
    if not isinstance(self.k1, Lens):
        return plain(self, u, v)
    x, y = flatly(self.Hinv, u, v)
    x, y = self.k1.bent(x * 1000, y * 1000)
    return x + self.centre[0], y + self.centre[1]


def back(self, x, y, plain=frame.Places.back):
    if not isinstance(self.k1, Lens):
        return plain(self, x, y)
    x, y = self.k1.straight(x - self.centre[0], y - self.centre[1])
    return flatly(np.linalg.inv(self.Hinv), x / 1000, y / 1000)


frame.Places.coarse, frame.Places.back = coarse, back


def fit(pts, side, q, centre, half, loose, free=True):
    """The flat picture and the bend that lay the points on its four sides.  q: where to start: 8 numbers of the view, 2 of the bend, 2 of its middle (in thousands of pixels).
    loose: from how many cells off a point counts for less.  -> the same numbers, and how many cells off each point is."""
    x, y = (pts[:, 0] - centre[0]) / 1000, (pts[:, 1] - centre[1]) / 1000
    h = half / 1000

    def miss(q):
        dx, dy = x - q[10], y - q[11]
        r2 = (dx * dx + dy * dy) / h ** 2
        g = 1 + q[8] * r2 + q[9] * r2 * r2
        X, Y = q[10] + dx * g, q[11] + dy * g
        w = q[6] * X + q[7] * Y + 1
        u, v = (q[0] * X + q[1] * Y + q[2]) / w, (q[3] * X + q[4] * Y + q[5]) / w
        return np.where(side == 0, v, np.where(side == 1, u - SIDE, np.where(side == 2, v - SIDE, u)))
    hold = 1 / np.array([HOLD[0], HOLD[1], HOLD[2] * h, HOLD[3] * h])
    n = 12 if free else 10
    size = np.concatenate([np.abs(q[:8]) + 1e-3, [.03, .05, .02, .02]])
    whole = lambda p: np.concatenate([p, q[n:]])

    def all_(p):
        p = whole(p)
        return np.concatenate([miss(p), hold * p[8:]])
    try:
        found = least_squares(all_, q[:n], x_scale=size[:n], loss='soft_l1', f_scale=loose, max_nfev=60)
    except (ValueError, np.linalg.LinAlgError):
        return None
    q = whole(found.x)
    return (q, miss(q)) if np.isfinite(q).all() else None


def start(P, centre):
    """The view that puts four corners of the photo on those of the picture, no bend."""
    M = frame.homography((P - centre) / 1000, WANT)
    return np.concatenate([(M / M[2, 2]).ravel()[:8], np.zeros(4)])


def places(q, centre, half):
    M = np.append(q[:8], 1.).reshape(3, 3)
    return frame.Places(np.linalg.inv(M), Lens(q[8], q[9], q[10] * 1000, q[11] * 1000, half), centre, half)


def rim(part):
    """The outermost pixels of a patch without holes -> their places, its four corners in a row, and between which two of them each pixel lies.  None if it is nothing with four sides."""
    yy, xx = np.nonzero(part)
    if len(yy) < 400:
        return None
    ey, ex = np.nonzero(part & ~ndi.binary_erosion(part))              # the patch never touches the edge of its box: it is cut out with room round it
    best = 0,
    for a in np.deg2rad(np.arange(0, 90, 5)):                          # as in frame.py: the four furthest points of the best-fitting way round
        s, d = np.cos(a) * ex + np.sin(a) * ey, -np.sin(a) * ex + np.cos(a) * ey
        P = np.array([[ex[i], ey[i]] for i in (np.argmax(f) for f in (-s - d, s - d, s + d, d - s))], float)
        area = frame.area(P)
        if area > best[0]:
            best = area, P
    if not best[0] or not .75 < len(yy) / best[0] < 1.3:
        return None
    P, mid = best[1], best[1].mean(0)
    if min(np.linalg.norm(P[(i + 1) % 4] - P[i]) for i in range(4)) < .35 * best[0] ** .5:
        return None
    turn = lambda q: np.arctan2(q[:, 1] - mid[1], q[:, 0] - mid[0])
    at, c = turn(np.stack([ex, ey], 1).astype(float)), turn(P)
    o = np.argsort(c)
    P, c = P[o], c[o]
    side = (np.searchsorted(c, at) - 1) % 4                            # clockwise as the photo is seen, as WANT is
    along = (at - c[side]) % (2 * np.pi) / ((c[(side + 1) % 4] - c[side]) % (2 * np.pi) + 1e-9)
    keep = (along > .04) & (along < .96)
    return np.stack([ex, ey], 1)[keep].astype(float), P, side[keep]


def patches(small, step, centre, half):
    """Every dark patch of the small copy, at every level, that a bent view of the code explains -> [(cells off, numbers)]."""
    H, W = small.shape
    yy, xx = np.mgrid[0:H, 0:W] * float(step)
    x, y = (xx - centre[0]) / max(H, W) / step, (yy - centre[1]) / max(H, W) / step
    found, seen = [], []
    for f in (0, *sorted({f for f, _ in frame.TRIES if f}, reverse=True)):
        flat = small if not f else small / frame.page_light(small, x, y, f)
        for soft in SOFT:
            sm = ndi.gaussian_filter(flat, soft)
            top, low = np.percentile(sm, 99.9), max(np.percentile(sm, 1), 1e-6)
            if not top > 0:
                continue
            for level in np.geomspace(.92 * top, max(1.3 * low, .03 * top), LEVELS):
                lab, _ = ndi.label(sm < level)
                for k, sl in enumerate(ndi.find_objects(lab), 1):
                    (a, b), (c, d) = [(s.start, s.stop) for s in sl]
                    if min(b - a, d - c) < .12 * min(H, W) or max(b - a, d - c) > 2 * min(b - a, d - c) or a == 0 or c == 0 or b == H or d == W:
                        continue
                    box = np.s_[a - 1:b + 1, c - 1:d + 1]
                    r = rim(ndi.binary_fill_holes(lab[box] == k))
                    if r is None:
                        continue
                    pts, P, side = r
                    pts, P = (pts + [c - 1, a - 1]) * step, (P + [c - 1, a - 1]) * step
                    size = frame.area(P) ** .5
                    if any(np.abs(Q - P).max() < .004 * size for Q in seen):
                        continue                                       # the same corners, and there the whole rim was explained.  A rim with a bite in it has the same corners too
                    if np.bincount(side, minlength=4).min() < 20:
                        continue
                    some = np.random.default_rng(0).permutation(len(pts))[:600]
                    got = start(P, centre)
                    for loose in (4., .7):
                        got = fit(pts[some], side[some], got, centre, half, loose, free=False)
                        if got is None:
                            break
                        got, off = got
                    if got is None:
                        continue
                    near = [np.abs(off[side[some] == k]) for k in range(4)]
                    miss, few = 1.48 * max(np.median(q) for q in near), min(np.mean(q < 2.5) for q in near)
                    if miss < 1.5:
                        seen.append(P)
                    if few > .35:                                      # a side with a bite in it is good enough to begin with: walk() goes along all of it
                        found.append((miss, got, P))
    return sorted(found, key=lambda t: t[0])


def walk(lum, pl, m, reach):
    """The edge of the black ring at up to 240 places on each side, looked for up to `reach` cells to both sides of where pl has it."""
    s = np.arange(reach * m, -reach * m, -.25)
    t = np.linspace(.015, .985, 240)
    pts, side = [], []
    for k in range(4):
        a, b = WANT[k], WANT[(k + 1) % 4]
        q = a + (t[:, None, None] + np.array([-.01, 0, .01])[None, :, None]) * (b - a)
        x, y = pl.coarse(q[..., 0], q[..., 1])
        along = np.stack([x[:, 2] - x[:, 0], y[:, 2] - y[:, 0]], -1)
        along /= np.linalg.norm(along, axis=1, keepdims=True) + 1e-9
        out = np.stack([along[:, 1], -along[:, 0]], -1)
        px, py = x[:, 1:2] + s * out[:, :1], y[:, 1:2] + s * out[:, 1:]
        inside = (px > 0) & (py > 0) & (px < lum.shape[1] - 1) & (py < lum.shape[0] - 1)
        lines = ndi.map_coordinates(lum, [py, px], order=1, mode='nearest')
        for line, ok, X, Y in zip(lines, inside, px, py):
            dark = int(np.argmin(np.where(s < 2.5 * m, line, np.inf)))    # the ring: the darkest place that is not far outside
            if dark < 4 or not ok[:dark + 1].all():
                continue
            white = line[max(0, dark - int(5 * m)):dark].max()           # the brightest within five cells outwards of it
            level = (white + line[dark]) / 2
            if white < 1.3 * line[dark]:
                continue
            i = dark - int(np.argmax(line[dark::-1] >= level))           # from the ring outwards to the first place that is bright
            if line[i] < level or i + 1 >= len(line):
                continue
            z = i + (line[i] - level) / max(line[i] - line[i + 1], 1e-9)
            z = min(max(z, 0), len(s) - 1)
            pts.append((np.interp(z, np.arange(len(s)), X), np.interp(z, np.arange(len(s)), Y)))
            side.append(k)
    return np.array(pts).reshape(-1, 2), np.array(side, int)


def one_cell(at):
    """One cell, from the corners."""
    return np.ptp(at) / SIDE


def size_of(pl):
    x, y = pl.coarse(np.array([SIDE / 2 - 20, SIDE / 2 + 20]), np.array([SIDE / 2] * 2))
    return float(np.hypot(x[1] - x[0], y[1] - y[0]) / 40)


def find(img, most=8, enough=.12, limit=1.2):
    """img: the photo's light, (rows, columns) or with colours."""
    lum = (img if img.ndim == 2 else img.mean(-1)).astype(np.float32)
    H, W = lum.shape
    centre, half = np.array([(W - 1) / 2, (H - 1) / 2]), np.hypot(W, H) / 2
    step = max(1, min(H, W) // 750)
    small = ndi.uniform_filter(lum, 2 * step + 1)[::step, ::step]
    soft, good, good_at, tried = ndi.gaussian_filter(lum, 1.0), [], [], 0
    for miss, q, P in patches(small, step, centre, half):
        if tried >= most:
            break
        at = np.concatenate(places(q, centre, half).coarse(*WANT.T))
        if not np.isfinite(at).all() or any(np.abs(at - o).max() < one_cell(at) for o in good_at):
            continue
        tried += 1
        for reach in (4, 3, 3):
            pl = places(q, centre, half)
            m = size_of(pl)
            pts, side = walk(soft, pl, m, reach) if 1 < m < 60 else (None, np.zeros(0, int))
            if np.bincount(side, minlength=4).min() < 120:             # half of every side has to be there
                q = None
                break
            got = fit(pts, side, q, centre, half, .3)
            if got is None:
                q = None
                break
            q, off = got
        if q is None:
            continue
        pl, off = places(q, centre, half), float(1.48 * np.median(np.abs(off)))
        at = np.concatenate(pl.coarse(*WANT.T))
        if off < limit and not any(np.abs(at - o).max() < one_cell(at) for o in good_at):       # two patches often lead to the same sides
            good.append((pl, size_of(pl), off))
            good_at.append(at)
            if off < enough:
                break
    return sorted(good, key=lambda g: g[2])


if __name__ == '__main__':
    import read
    for p in sys.argv[1:]:
        v, processed, _ = read.open_photo(p)
        for pl, m, off in find(read.decode_srgb(v) if processed else v):
            print(p, f'{m:.2f} camera pixels to a cell, sides fit to {off:.3f} cells, corners', np.round(np.stack(pl.coarse(*WANT.T), 1)).tolist())
