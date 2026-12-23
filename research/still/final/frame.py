"""Where the code lies in the photo, from any distance.  The second step of read.py; it can be used alone to help the person who holds the phone.

    python3 frame.py photo [photo ...]      says of each photo whether the whole code is in it, and if not at which edge it is cut off

  patches      four-sided dark patches on a bright page, in a small copy of the photo.  From very near the page is several times darker at the
               photo's sides than in the middle (the screen is seen slanted, and the lens darkens its corners), so the search is made in the
               photo as it is, and with the shape of such a darkening taken out, for each of two lenses (TRIES).
  sides        walks along the four sides and finds the edge of the black ring at 240 places on each: a flat picture seen at an angle through a
               lens that bends lines.  A raw photo of an ultra-wide camera bends them by more than five cells, so the sides are walked
               three times, each time along the bent sides found before.
  Places       the answer: where in the photo each place on the picture lies.  Good to about half a cell; read.py makes it finer.
  where        for the live picture: is the whole code in view?  A code with a corner outside the photo cannot be read.

Taken from ../nearer/front.py, which had the same for the older readers.
"""
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
from cellcode import SIDE, decode_srgb


# How the dark patch is looked for: the focal length of the lens whose darkening is taken out, against the photo's long side (0: none; as at 24 mm;
# as at 13 mm), and how much the small copy is smoothed.  Less smoothing comes last: on a phone's screen only 7 page pixels of white lie between
# the code and the black round the screen.
TRIES = (0, 2.5), (2797 / 4032, 2.5), (1586 / 4032, 2.5), (0, 1.2)


def homography(src, dst):
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    return np.linalg.svd(np.array(A))[2][-1].reshape(3, 3)


def terms(a, b, order):
    return np.stack([a ** i * b ** j for i in range(order + 1) for j in range(order + 1 - i)], -1)


class Places:
    """Where in the photo each camera colour sees each place on the picture.  Picture places are in cells from its top
    left corner (u across, v down)."""

    def __init__(self, Hinv, k1, centre, half, order=0):
        self.Hinv, self.k1, self.centre, self.half = Hinv, k1, centre, half
        self.set(order)

    def set(self, order, coef=None):
        """Go to surfaces of a higher order, keeping what is known of the lower ones."""
        n = terms(np.zeros(1), np.zeros(1), order).shape[-1]
        new = np.zeros((3, 2, n))
        if hasattr(self, 'coef'):
            old = [(i, j) for i in range(self.order + 1) for j in range(self.order + 1 - i)]
            now = [(i, j) for i in range(order + 1) for j in range(order + 1 - i)]
            for a, t in enumerate(old):
                if t in now:
                    new[:, :, now.index(t)] = self.coef[:, :, a]
        self.order, self.coef = order, new

    def coarse(self, u, v):
        q = np.stack([u, v, np.ones_like(u)], -1) @ self.Hinv.T
        xu, yu = q[..., 0] / q[..., 2] * 1000, q[..., 1] / q[..., 2] * 1000
        x, y = xu, yu
        for _ in range(6):
            s = 1 + self.k1 * (x * x + y * y) / self.half ** 2
            x, y = xu / s, yu / s
        return x + self.centre[0], y + self.centre[1]

    def __call__(self, u, v, p):
        t = terms((u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2), self.order)
        return self.coarse(u + t @ self.coef[p, 0], v + t @ self.coef[p, 1])

    def back(self, x, y):
        """Places in the photo -> on the picture, by the frame alone."""
        x, y = x - self.centre[0], y - self.centre[1]
        k = (1 + self.k1 * (x * x + y * y) / self.half ** 2) / 1000
        q = np.stack([x * k, y * k, np.ones_like(x)], -1) @ np.linalg.inv(self.Hinv).T
        return q[..., 0] / q[..., 2], q[..., 1] / q[..., 2]

    def turned(self, k):
        """The same places for a picture that is k quarter turns round."""
        new = Places(self.Hinv, self.k1, self.centre, self.half)
        c = np.array([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]], float)
        new.Hinv = self.Hinv @ homography(c, np.roll(c, -k, 0))
        return new


def middles(mask):
    i, j = np.nonzero(mask)
    return j + 0.5, i + 0.5


def patches(small, step, soft=2.5):
    """The four-sided dark patches of a small grey copy -> [(area, corners)]."""
    found = []
    for share in (0.75, 0.65, 0.85, 0.55):
        sm = ndi.gaussian_filter(small, soft)
        lab, n = ndi.label(sm < share * np.percentile(sm, 97))
        for k, sl in enumerate(ndi.find_objects(lab), 1):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            if min(h, w) < 0.15 * min(sm.shape) or max(h, w) > 1.7 * min(h, w):
                continue
            if sl[0].start == 0 or sl[1].start == 0 or sl[0].stop == sm.shape[0] or sl[1].stop == sm.shape[1]:
                continue
            part = ndi.binary_fill_holes(lab[sl] == k)
            yy, xx = np.nonzero(part)
            yy, xx = yy + sl[0].start, xx + sl[1].start
            pts = []
            for a in np.deg2rad(np.arange(0, 90, 5)):       # the four furthest points of the best-fitting way round
                c, s = np.cos(a), np.sin(a)
                q = [np.argmax(f) for f in (-(c * xx + s * yy) - (-s * xx + c * yy), (c * xx + s * yy) - (-s * xx + c * yy),
                                            (c * xx + s * yy) + (-s * xx + c * yy), -(c * xx + s * yy) + (-s * xx + c * yy))]
                P = np.array([[xx[i], yy[i]] for i in q], float)
                area = 0.5 * abs(sum(P[i, 0] * P[(i + 1) % 4, 1] - P[(i + 1) % 4, 0] * P[i, 1] for i in range(4)))
                pts.append((area, P))
            area, P = max(pts, key=lambda t: t[0])
            if area and 0.9 < part.sum() / area < 1.18:
                found.append((area, P * step))
    return found


def find_frames(img):
    """Everything that could be the picture, the one whose sides fit best first (the edge of a laptop's screen can be one too): Places, camera
    pixels to a cell, and how well the sides fit (cells)."""
    H, W = img.shape[:2]
    lum = img.mean(-1)
    step = max(1, min(H, W) // 750)
    small = ndi.uniform_filter(lum, 2 * step + 1)[::step, ::step]
    yy, xx = np.mgrid[0:small.shape[0], 0:small.shape[1]] * float(step)
    x, y = (xx - W / 2) / max(H, W), (yy - H / 2) / max(H, W)
    good, tried = [], []
    for f, soft in TRIES:
        flat = small if not f else small / page_light(small, x, y, f)
        for area, P in sorted(patches(flat, step, soft), key=lambda t: -t[0])[:8]:
            if any(np.abs(Q - P).max() < 0.01 * np.sqrt(area) for Q in tried):
                continue
            tried.append(P)
            for reach in (5, 12):
                s = sides(lum, P, reach)
                if s and s[2] < .3:
                    good.append(s); break
        if good and min(g[2] for g in good) < .12:
            break
    return sorted(good, key=lambda g: g[2])


def page_light(small, x, y, f):
    """How bright the white page is, or would be, at each place: a surface that falls as a slanted screen and a lens do, laid
    along the top of the photo's brightness (whatever is darker than it counts for little)."""
    A = np.stack([np.ones_like(x), x, y, np.log(1 + (x * x + y * y) / f ** 2)], -1)[::4, ::4].reshape(-1, 4)
    t = np.log(np.maximum(ndi.gaussian_filter(small, 2.5)[::4, ::4].ravel(), 1e-4))
    w = np.ones(len(t))
    for _ in range(40):
        q = np.linalg.solve(A.T @ (A * w[:, None]) + 1e-6 * np.eye(4), A.T @ (w * t))
        w = np.where(t > A @ q, .97, .03)
    return np.exp(q[0] + q[1] * x + q[2] * y + q[3] * np.log(1 + (x * x + y * y) / f ** 2))


def sides(lum, corners, reach):
    """reach: how many cells away from the straight sides the bent ones may be."""
    H, W = lum.shape
    a, b = corners[1] - corners[0], corners[2] - corners[1]
    if a[0] * b[1] - a[1] * b[0] < 0:
        corners = corners[::-1]
    m0 = np.mean([np.linalg.norm(corners[(i + 1) % 4] - corners[i]) for i in range(4)]) / SIDE
    soft = ndi.gaussian_filter(lum, 1.0)
    centre, half = ((W - 1) / 2, (H - 1) / 2), np.hypot(W, H) / 2
    want = np.array([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]], float)

    def straight(x, y, k1):
        xc, yc = x - centre[0], y - centre[1]
        q = 1 + k1 * (xc * xc + yc * yc) / half ** 2
        return xc * q / 1000, yc * q / 1000
    pl = None
    for turn in range(3):
        s = np.arange(reach * m0, -5 * m0, -0.25)
        pts, side = [], []
        for k in range(4):
            a, b = corners[k], corners[(k + 1) % 4]
            for t in np.linspace(0.02, 0.98, 240):
                if pl is None:
                    p, along = a + t * (b - a), b - a
                else:                                                  # along the side as it was found the time before
                    q = want[k] + (t + np.array([-.01, 0, .01]))[:, None] * (want[(k + 1) % 4] - want[k])
                    x, y = pl.coarse(q[:, 0], q[:, 1])
                    p, along = np.array([x[1], y[1]]), np.array([x[2] - x[0], y[2] - y[0]])
                along = along / np.linalg.norm(along)
                out = np.array([along[1], -along[0]])
                line = ndi.map_coordinates(soft, [p[1] + s * out[1], p[0] + s * out[0]], order=1, mode='nearest')
                white, dark = np.median(line[:max(4, int(min(4, reach - 1) * m0))]), line.min()
                level = (white + dark) / 2
                below = np.flatnonzero(line < level)
                if white < 1.3 * dark or not len(below) or below[0] == 0:
                    continue
                i = below[0]
                pts.append(p + (s[i - 1] + (s[i] - s[i - 1]) * (line[i - 1] - level) / (line[i - 1] - line[i])) * out)
                side.append(k)
        pts, side = np.array(pts), np.array(side)
        if np.bincount(side, minlength=4).min() < 120:                 # half of every side has to be there
            return None
        if pl is None:
            H0 = homography(np.stack(straight(corners[:, 0], corners[:, 1], 0.0), -1), want)
            q0 = np.append((H0 / H0[2, 2]).ravel()[:8], 0.0)

        def miss(q):
            M = np.append(q[:8], 1.0).reshape(3, 3)
            xs, ys = straight(pts[:, 0], pts[:, 1], q[8])
            w = np.stack([xs, ys, np.ones_like(xs)], -1) @ M.T
            u, v = w[:, 0] / w[:, 2], w[:, 1] / w[:, 2]
            return np.where(side == 0, v, np.where(side == 1, u - SIDE, np.where(side == 2, v - SIDE, u)))
        fit = least_squares(miss, q0, x_scale=np.append(np.abs(q0[:8]) + 1e-3, 0.01), loss='soft_l1', f_scale=0.3)
        try:
            pl = Places(np.linalg.inv(np.append(fit.x[:8], 1.0).reshape(3, 3)), fit.x[8], centre, half)
        except np.linalg.LinAlgError:
            return None
        q0, reach = fit.x, 4
    x, y = pl.coarse(np.array([SIDE / 2 - 20, SIDE / 2 + 20]), np.array([SIDE / 2] * 2))
    return pl, float(np.hypot(x[1] - x[0], y[1] - y[0]) / 40), float(np.median(np.abs(miss(fit.x))) * 1.48)


# ------------------------------------------------------------------------------------------------ what to tell the person holding the phone

def where(photo, margin=3):
    """photo: its light, rows x columns (x colours).  -> dict(ok, say, ...).  ok: a four-sided picture with `margin` cells of page
    round it was found.  Otherwise say has the reason: cut off at an edge, or nothing there."""
    lum = photo if photo.ndim == 2 else photo.mean(-1)
    H, W = lum.shape
    step = max(1, min(H, W) // 750)
    small = ndi.uniform_filter(lum, 2 * step + 1)[::step, ::step]
    yy, xx = np.mgrid[0:small.shape[0], 0:small.shape[1]] * float(step)
    x, y = (xx - W / 2) / max(H, W), (yy - H / 2) / max(H, W)
    cut = None
    for f, soft in TRIES:
        flat = small if not f else small / page_light(small, x, y, f)
        whole = [P for a, P in sorted(patches(flat, step, soft), key=lambda t: -t[0]) if a * step * step > .04 * H * W]
        for P in whole[:3]:
            m = np.sqrt(area(P)) / SIDE
            gap = dict(left=P[:, 0].min(), right=W - 1 - P[:, 0].max(), top=P[:, 1].min(), bottom=H - 1 - P[:, 1].max())
            tight = [k for k, g in gap.items() if g < margin * m]
            sizes = [np.linalg.norm(P[(i + 1) % 4] - P[i]) for i in range(4)]
            return dict(ok=not tight, say='too near the edge: ' + ', '.join(tight) if tight else 'the whole code is in the photo', m=round(float(m), 2),
                        room={k: round(float(g / m), 1) for k, g in gap.items()}, sides=round(float(min(sizes) / max(sizes)), 2))
        cut = cut or touching(flat)
    return cut or dict(ok=False, say='no code found')


def area(P):
    return 0.5 * abs(sum(P[i, 0] * P[(i + 1) % 4, 1] - P[(i + 1) % 4, 0] * P[i, 1] for i in range(4)))


def touching(flat):
    """A big dark patch that runs into the photo's edge: which edges."""
    sm = ndi.gaussian_filter(flat, 2.5)
    for share in (0.75, 0.65):
        lab, n = ndi.label(sm < share * np.percentile(sm, 97))
        if not n:
            continue
        k = 1 + int(np.argmax(np.bincount(lab.ravel())[1:]))
        part = lab == k
        if part.mean() < .15:
            continue
        ends = dict(left=part[:, 0], right=part[:, -1], top=part[0], bottom=part[-1])
        over = {e: round(float(p.mean()), 2) for e, p in ends.items() if p.any()}
        if 0 < len(over) < 4:
            return dict(ok=False, say='cut off at the ' + ', '.join(over), share_of_the_edge=over)
    return None


if __name__ == '__main__':
    import read
    for p in sys.argv[1:]:
        v, processed, _ = read.open_photo(p)
        print(p, where(decode_srgb(v) if processed else v))
