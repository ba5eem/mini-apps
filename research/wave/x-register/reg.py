"""Finding a wave code in a photo: marks added to the picture, a camera that does not hold still, and a reader
that is not told where the cells are.  An experiment; SIMULATION ONLY - no real camera is in this.

What is added to the picture (375 cells wide in all, as before):
  a frame     F cells of black all round, against the white page.  The reader finds its outer edge.
  four waves  known, strong, plain waves ("register waves"): one across, one down, two on the diagonals, 8 cells
              from crest to crest (5.7 on the diagonals), the same in red, green and blue.  Each takes SHARE of the
              picture's power.  The data waves nearest each of them (HOLE rings round it) are left empty, so that
              a patch of the photo can be asked "where is this wave's crest here?" without the data answering.

The reader (find()):
  1 coarse    smooth the photo, take what is darker than the page as the picture, walk its four sides for the exact
              place the page stops, and fit to those points a flat picture seen at an angle through a lens that
              bends lines (a homography and one bend term).  Good to a fraction of a cell at best.
  2 fine      read the cells where step 1 says they are.  For each register wave, in each patch of the picture, the
              crests sit a little off where they should: that is the local slip, along that wave.  Four waves give
              the slip both ways.  A smooth surface is fitted to it over the whole picture (a polynomial), for each
              colour of the camera by itself (a lens puts colours in slightly different places), the cells are read
              again from the corrected places, and so on three times.

The camera (photo()) is ../../sim/sim.py's - stripes, blur, colour mixing, one colour a photosite, the same noise -
with the geometry of ../../chart/pretend.py in place of sim.py's fixed turn: the phone is turned, tipped two ways and
off-centre, the lens bends lines, lands each colour at a slightly different size and darkens the corners.
"""
import os, sys
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
import sim, wave

SIDE = 375
F = 2                       # frame, cells
G = 6                       # the margin that repeats the far side, as in ../trial.py
N = SIDE - 2 * (F + G)      # cells each way that carry waves: 359
REG = [(45, 0), (0, 45), (32, 32), (32, -32)]        # the register waves: ripples down and across the N cells
THETA = [0.3, 1.9, 4.1, 5.3]                         # their known phases
HOLE = 5                    # data waves this near a register wave (in ripples) are left empty
SHARE = 0.004               # of the picture's power, to each register wave
CENTRED = True              # put an even box average back in its middle (see Plane); False is how ../trial.py reads
PAGE = 24                   # cells of white page simulated round the picture
SENSOR = (4032, 3024)       # photosites across and down
FOCAL = 2900.0              # photosites, as in pretend.py


# ---------------------------------------------------------------------------------------------- the picture

class RegPlan(wave.Plan):
    """A wave.Plan with the register waves put in and the data waves round them taken out."""

    def __init__(self, n, table, seed=11, marks=True):
        super().__init__(n, table, seed)
        self.marks = marks
        self.plain_bits = self.nbits
        if not marks:
            return
        iy, ix = np.meshgrid(np.arange(n), np.arange(n), indexing='ij')
        hole = np.zeros((n, n), bool)
        for ky, kx in REG:
            for s in (1, -1):                        # a wave and its mirror image are one thing: clear both
                dy, dx = (iy - s * ky + n // 2) % n - n // 2, (ix - s * kx + n // 2) % n - n // 2
                hole |= dy * dy + dx * dx <= HOLE * HOLE
        self.hole = hole
        self.bits[hole] = 0
        self.pilot = self.pilot & ~hole
        self.used[hole] = False
        self.nbits = int(2 * self.bits.sum())
        self.reg_amp = np.sqrt(SHARE * self.used.sum((0, 1)))          # per colour: SHARE of the used waves' power

    def place(self, coded):
        X = super().place(coded)
        if self.marks:
            for (ky, kx), th in zip(REG, THETA):
                X[ky % self.N, kx % self.N, :] = self.reg_amp * np.exp(1j * th)
        return X


def framed(pic):
    """The picture of wave.encode (N + 2G cells) with its black frame: SIDE cells."""
    return np.pad(pic, ((F, F), (F, F), (0, 0)), mode='constant', constant_values=sim.LO)


# ---------------------------------------------------------------------------------------------- the camera

class Camera:
    """Where each photosite looks on the screen, as in ../../chart/pretend.py.  Screen positions are in cells from
    the picture's top left corner (u across, v down); photo positions in photosites of the whole sensor."""

    def __init__(self, m, rotate=1.5, tilt=(4.0, -3.0), shift=(6.0, -4.0), bend=-0.03, fringe=0.0006, corners=0.35, warp=0.0, ripples=(0.5, 1.5)):
        self.warp = None
        self.m, self.bend, self.fringe, self.corners = m, bend, fringe, corners
        self.facts = dict(m=m, rotate=rotate, tilt=list(tilt), shift=list(shift), bend=bend, fringe=fringe, corners=corners, warp=warp)
        SW, SH = SENSOR
        self.cx, self.cy, self.half = (SW - 1) / 2, (SH - 1) / 2, np.hypot(SW, SH) / 2
        rot, tx, ty = np.deg2rad(rotate), np.deg2rad(tilt[0]), np.deg2rad(tilt[1])
        Rz = np.array([[np.cos(rot), -np.sin(rot), 0], [np.sin(rot), np.cos(rot), 0], [0, 0, 1]])
        Rx = np.array([[1, 0, 0], [0, np.cos(tx), -np.sin(tx)], [0, np.sin(tx), np.cos(tx)]])
        Ry = np.array([[np.cos(ty), 0, np.sin(ty)], [0, 1, 0], [-np.sin(ty), 0, np.cos(ty)]])
        R = Ry @ Rx @ Rz
        self.eu, self.ev, self.normal = R[:, 0], R[:, 1], R[:, 2]
        self.P0 = np.array([shift[0], shift[1], FOCAL / m])
        if warp:            # a smooth slip no formula of the reader's describes: a few slow ripples each way, `warp` cells rms each way
            rng = np.random.default_rng(77)
            self.warp = []
            for _ in range(2):
                q = [(rng.normal(), rng.uniform(*ripples), rng.uniform(*ripples), rng.uniform(0, 6.3)) for _ in range(4)]
                g = np.mgrid[0:64, 0:64] / 64
                size = np.std(sum(a * np.sin(2 * np.pi * (b * g[0] + c * g[1]) + d) for a, b, c, d in q))
                self.warp.append([(a / size * warp, b, c, d) for a, b, c, d in q])
        # a straight-line guess at the way back, for to_photo() to start from
        g = np.array([[self.cx + a, self.cy + b] for a in (-600, 0, 600) for b in (-600, 0, 600)], float)
        u, v = self.to_screen(g[:, 0], g[:, 1], 1)
        A = np.c_[u, v, np.ones(len(u))]
        self.back = np.linalg.lstsq(A, g, rcond=None)[0]               # (3, 2)

    def to_screen(self, x, y, p):
        """Photosite (x, y) of colour p (0 red, 1 green, 2 blue) -> the screen position it looks at, and r^2."""
        s = 1 + self.fringe * (p - 1)
        xp, yp = (x - self.cx) * s, (y - self.cy) * s
        r2 = (xp ** 2 + yp ** 2) / self.half ** 2
        d = np.stack([xp * (1 + self.bend * r2), yp * (1 + self.bend * r2), np.full_like(xp, FOCAL)], -1)
        X = d * ((self.P0 @ self.normal) / (d @ self.normal))[..., None] - self.P0
        u, v = X @ self.eu + SIDE / 2, X @ self.ev + SIDE / 2
        if self.warp:
            du, dv = [sum(a * np.sin(2 * np.pi * (b * v + c * u) / SIDE + d) for a, b, c, d in q) for q in self.warp]
            u, v = u + du, v + dv
        return u, v

    def to_photo(self, u, v, p):
        """The way back, for the truth: where on the sensor colour p sees screen position (u, v)."""
        u, v = np.asarray(u, float), np.asarray(v, float)
        x = u * self.back[0, 0] + v * self.back[1, 0] + self.back[2, 0]
        y = u * self.back[0, 1] + v * self.back[1, 1] + self.back[2, 1]
        B = self.back[:2]
        for _ in range(25 if self.warp else 8):
            uu, vv = self.to_screen(x, y, p)
            x, y = x + (u - uu) * B[0, 0] + (v - vv) * B[1, 0], y + (u - uu) * B[0, 1] + (v - vv) * B[1, 1]
        return x, y

    def window(self):
        """The part of the sensor that is simulated: the picture and some page round it.  (x0, y0, wide, high)."""
        e = PAGE - 4
        x, y = self.to_photo(np.array([-e, SIDE + e, -e, SIDE + e]), np.array([-e, -e, SIDE + e, SIDE + e]), 1)
        x0, y0 = int(np.floor(x.min())) // 2 * 2, int(np.floor(y.min())) // 2 * 2
        return x0, y0, (int(np.ceil(x.max())) - x0) // 2 * 2 + 2, (int(np.ceil(y.max())) - y0) // 2 * 2 + 2


def photo(levels, cam, blur, noise, rng, uneven=0.02):
    """A raw Bayer photo of the framed picture `levels` (SIDE, SIDE, 3) on a white page.  Returns the raw numbers
    for a window of the sensor, which colour each photosite is, and the window's place (x0, y0) on the sensor."""
    big = np.pad(levels, ((PAGE, PAGE), (PAGE, PAGE), (0, 0)), mode='constant', constant_values=sim.HI)
    if uneven:
        big = big * (1 + rng.normal(0, uneven, big.shape))
    fine = sim.screen(big)
    sig = np.sqrt(blur ** 2 + 1 / 12.0) * sim.SS / cam.m
    for c in range(3):
        fine[:, :, c] = ndi.gaussian_filter(fine[:, :, c], sig, mode='nearest')
    x0, y0, w, h = cam.window()
    ys, xs = np.mgrid[y0:y0 + h, x0:x0 + w].astype(np.float64)
    masks = np.zeros((h, w, 3), bool)                                  # x0 and y0 are even: RGGB as in sim.py
    masks[0::2, 0::2, 0] = masks[0::2, 1::2, 1] = masks[1::2, 0::2, 1] = masks[1::2, 1::2, 2] = True
    raw = np.zeros((h, w))
    for p in range(3):
        mine = masks[:, :, p]
        u, v = cam.to_screen(xs[mine], ys[mine], p)
        r2 = ((xs[mine] - cam.cx) ** 2 + (ys[mine] - cam.cy) ** 2) / cam.half ** 2
        at = np.stack([(v + PAGE) * sim.SS - 0.5, (u + PAGE) * sim.SS - 0.5])
        val = sum(sim.XT[p, c] * ndi.map_coordinates(fine[:, :, c], at, order=1, mode='nearest') for c in range(3))
        raw[mine] = val * (1 - cam.corners * r2)
    gain = (sim.NOISE_GAIN[None, None, :] * masks).sum(-1)
    sd = gain * np.sqrt((0.2 * noise) ** 2 + (noise ** 2 - (0.2 * noise) ** 2) * np.clip(raw, 0, None))
    return raw + rng.normal(0, 1, raw.shape) * sd, masks, (x0, y0)


def cell_centres(inner=True):
    """Screen positions of the cell centres: the N x N cells that carry data, or with the margin round them."""
    i = np.arange(N) if inner else np.arange(-G, N + G)
    v, u = np.meshgrid(i + F + G + 0.5, i + F + G + 0.5, indexing='ij')
    return u, v


# ---------------------------------------------------------------------------------------------- the reader

def poly_terms(a, b, order):
    return np.stack([a ** i * b ** j for i in range(order + 1) for j in range(order + 1 - i)], -1)


class Found:
    """What the reader believes: where on the sensor each camera colour sees each screen position."""

    def __init__(self, Hinv, k1, centre, half, order):
        self.Hinv, self.k1, self.centre, self.half, self.order = Hinv, k1, centre, half, order
        self.coef = np.zeros((3, 2, poly_terms(np.zeros(1), np.zeros(1), order).shape[-1]))      # colour, (u, v), terms

    def coarse(self, u, v):
        """Screen -> sensor by the flat picture and the bend alone."""
        q = np.stack([u, v, np.ones_like(u)], -1) @ self.Hinv.T
        xu, yu = q[..., 0] / q[..., 2] * 1000, q[..., 1] / q[..., 2] * 1000
        x, y = xu, yu
        for _ in range(6):                                              # undo "straightened = bent * (1 + k1 r^2)"
            s = 1 + self.k1 * (x * x + y * y) / self.half ** 2
            x, y = xu / s, yu / s
        return x + self.centre[0], y + self.centre[1]

    def slip(self, u, v, p):
        t = poly_terms((u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2), self.order)
        return t @ self.coef[p, 0], t @ self.coef[p, 1]

    def to_photo(self, u, v, p):
        du, dv = self.slip(u, v, p)
        return self.coarse(u + du, v + dv)


def straighten(x, y, k1, centre, half):
    xc, yc = x - centre[0], y - centre[1]
    s = 1 + k1 * (xc * xc + yc * yc) / half ** 2
    return xc * s / 1000, yc * s / 1000


def homography(src, dst):
    """The 3 x 3 that takes four points src to dst."""
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    return np.linalg.svd(np.array(A))[2][-1].reshape(3, 3)


def find_frame(rgb, origin, order=3, bend=True):
    """Step 1.  Returns a Found, the camera pixels to a cell it implies, and the edge points it used."""
    lum = rgb.mean(-1)
    sm = ndi.gaussian_filter(lum, 6)
    white = np.percentile(sm, 97)
    lab, n = ndi.label(sm < 0.75 * white)
    if not n:
        return None
    big = 1 + np.argmax(ndi.sum(np.ones_like(lab), lab, np.arange(1, n + 1)))
    yy, xx = np.nonzero(lab == big)
    pick = lambda score: np.array([xx[np.argmax(score)], yy[np.argmax(score)]], float)
    corners = [pick(-xx - yy), pick(xx - yy), pick(xx + yy), pick(-xx + yy)]        # top left, top right, bottom right, bottom left
    m0 = np.mean([np.linalg.norm(corners[(i + 1) % 4] - corners[i]) for i in range(4)]) / SIDE
    soft = ndi.gaussian_filter(lum, 1.0)
    level = 0.75 * white
    s = np.arange(4 * m0, -4 * m0, -0.25)                                # from the page inwards
    pts, side = [], []
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        along = (b - a) / np.linalg.norm(b - a)
        out = np.array([along[1], -along[0]])                            # points away from the picture
        for t in np.linspace(0.04, 0.96, 160):
            p = a + t * (b - a)
            line = ndi.map_coordinates(soft, [p[1] + s * out[1], p[0] + s * out[0]], order=1, mode='nearest')
            below = np.flatnonzero(line < level)
            if not len(below) or below[0] == 0:
                continue
            i = below[0]
            at = s[i - 1] + (s[i] - s[i - 1]) * (line[i - 1] - level) / (line[i - 1] - line[i])
            pts.append(p + at * out)
            side.append(k)
    pts, side = np.array(pts) + np.array(origin), np.array(side)
    centre, half = ((SENSOR[0] - 1) / 2, (SENSOR[1] - 1) / 2), np.hypot(*SENSOR) / 2
    want = np.array([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]], float)
    cs = np.array(corners) + np.array(origin)
    H0 = homography(np.stack(straighten(cs[:, 0], cs[:, 1], 0.0, centre, half), -1), want)
    H0 = H0 / H0[2, 2]

    def miss(q):
        H = np.append(q[:8], 1.0).reshape(3, 3)
        xs, ys = straighten(pts[:, 0], pts[:, 1], q[8] if bend else 0.0, centre, half)
        w = np.stack([xs, ys, np.ones_like(xs)], -1) @ H.T
        u, v = w[:, 0] / w[:, 2], w[:, 1] / w[:, 2]
        return np.where(side == 0, v, np.where(side == 1, u - SIDE, np.where(side == 2, v - SIDE, u)))

    fit = least_squares(miss, np.append(H0.ravel()[:8], 0.0), x_scale=np.append(np.abs(H0.ravel()[:8]) + 1e-3, 0.01), loss='soft_l1', f_scale=0.5)
    H = np.append(fit.x[:8], 1.0).reshape(3, 3)
    found = Found(np.linalg.inv(H), fit.x[8] if bend else 0.0, centre, half, order)
    x, y = found.coarse(np.array([SIDE / 2 - 20, SIDE / 2 + 20]), np.array([SIDE / 2, SIDE / 2]))
    return found, float(np.hypot(x[1] - x[0], y[1] - y[0]) / 40), dict(points=len(pts), edge_rms_cells=float(np.sqrt(np.mean(miss(fit.x) ** 2))))


def sample(plane, found_or_xy, origin, u, v, p=None):
    x, y = found_or_xy.to_photo(u, v, p) if p is not None else found_or_xy
    off = getattr(plane, 'off', 0.0)
    return ndi.map_coordinates(np.asarray(plane), np.stack([y - origin[1] + off, x - origin[0] + off]), order=1, mode='nearest')


def local_slip(y, step=12, width=30.0):
    """Step 2's measurement.  y: one camera colour read at the cells and margin, (N + 2G, N + 2G).  Returns the
    slip (how far, in cells, the places read were from where they should be) at points `step` cells apart:
    positions (iu, iv) in cells of the data area, slip (du, dv), and a weight."""
    i = np.arange(-G, N + G)
    iy, ix = np.meshgrid(i, i, indexing='ij')
    y = y - y.mean()
    ones = ndi.gaussian_filter(np.ones_like(y), width, mode='constant')
    z = []
    for (ky, kx), th in zip(REG, THETA):
        c = y * np.exp(-1j * (2 * np.pi * (ky * iy + kx * ix) / N + th))
        z.append((ndi.gaussian_filter(c.real, width, mode='constant') + 1j * ndi.gaussian_filter(c.imag, width, mode='constant')) / ones)
    g = np.arange(step // 2, N + 2 * G, step)
    z = np.stack(z, -1)[np.ix_(g, g)]                                   # (ng, ng, 4)
    A = 2 * np.pi / N * np.array([[kx, ky] for ky, kx in REG], float)   # phase = A @ (du, dv)
    w = np.abs(z) ** 2
    ph = np.angle(z)
    AtA = np.einsum('abk,ki,kj->abij', w, A, A)
    Atb = np.einsum('abk,ki,abk->abi', w, A, ph)
    d = np.linalg.solve(AtA, Atb[..., None])[..., 0]
    gv, gu = np.meshgrid(i[g], i[g], indexing='ij')
    return gu + 0.5, gv + 0.5, d[..., 0], d[..., 1], w.sum(-1) * ones[np.ix_(g, g)]


class Plane(np.ndarray):
    """A colour of the photo averaged over a box about a cell wide.  An even box has no middle photosite: ndimage
    books its average half a photosite further down and right than it belongs, and `off` allows for that."""
    off = 0.0


def read_planes(rgb, m_est):
    box = max(1, int(round(m_est)))
    out = []
    for c in range(3):
        p = ndi.uniform_filter(rgb[:, :, c], box, mode='nearest').view(Plane)
        p.off = 0.5 if box % 2 == 0 and CENTRED else 0.0
        out.append(p)
    return out


def find(rgb, origin, order=3, rounds=3, bend=True, together=False, log=None):
    """The whole reader of positions.  rgb: the photo with its colours filled in; origin: where its corner is on the
    sensor (the reader has the whole photo, so it knows).  Returns a Found and what it took the scale to be.
    together=True fits one slip for all three camera colours in place of one each."""
    got = find_frame(rgb, origin, order, bend)
    if got is None:
        return None
    found, m_est, facts = got
    planes = read_planes(rgb, m_est)
    u, v = cell_centres(inner=False)
    for r in range(rounds):
        meas = []
        for p in range(3):
            gu, gv, du, dv, w = local_slip(sample(planes[p], found, origin, u, v, p))
            meas.append((gu, gv, du, dv, w))
        if together:
            meas = [tuple(np.concatenate([q[i].ravel() for q in meas]) for i in range(5))] * 3
        for p in range(3):
            gu, gv, du, dv, w = [q.ravel() for q in meas[p]]
            t = poly_terms((gu + F + G - SIDE / 2) / (SIDE / 2), (gv + F + G - SIDE / 2) / (SIDE / 2), found.order)
            sw = np.sqrt(w / w.max())
            for k, d in enumerate((du, dv)):
                found.coef[p, k] -= np.linalg.lstsq(t * sw[:, None], d * sw, rcond=None)[0]
        if log is not None:
            log.append([float(np.sqrt(np.mean(q[2] ** 2 + q[3] ** 2))) for q in meas])
    facts['m_est'] = m_est
    return found, m_est, facts


def flatten(y):
    """Takes a slow change of brightness across the cells (dark corners) out of each colour."""
    n = y.shape[0]
    a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing='ij')
    t = poly_terms(a, b, 2).reshape(-1, 6)
    out = np.empty_like(y)
    for c in range(3):
        fit = (t @ np.linalg.lstsq(t, y[:, :, c].ravel(), rcond=None)[0]).reshape(n, n)
        out[:, :, c] = y[:, :, c] * fit.mean() / fit
    return out


def cells_by(rgb, origin, m_est, where, flat=True):
    """The N x N cells as the camera saw them, each camera colour read where `where(u, v, p)` says."""
    planes = read_planes(rgb, m_est)
    u, v = cell_centres()
    y = np.stack([sample(planes[p], where(u, v, p), origin, u, v) for p in range(3)], -1)
    return flatten(y) if flat else y


def error(found, cam):
    """The reader's places against the truth, in cells, for the N x N data cells: for each camera colour the mean
    offset (du, dv), and the rms and worst of what is left when that offset is taken off; and the same raw."""
    u, v = cell_centres()
    out = []
    for p in range(3):
        x, y = found.to_photo(u, v, p)
        tx, ty = cam.to_photo(u, v, p)
        ex, ey = (x - tx) / cam.m, (y - ty) / cam.m
        size = np.hypot(ex - ex.mean(), ey - ey.mean())
        raw = np.hypot(ex, ey)
        out.append(dict(mean=[float(ex.mean()), float(ey.mean())], rms=float(np.sqrt((size ** 2).mean())), worst=float(size.max()),
                        raw_rms=float(np.sqrt((raw ** 2).mean())), raw_worst=float(raw.max())))
    return out
