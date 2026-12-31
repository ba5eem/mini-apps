"""Reads a still code (cellcode.py) from a photo.  It is given the file and nothing else.

    python3 read.py photo.heic [out.bin]        .heic .jpg .png, or a raw .dng (Bayer)
    python3 read.py 1.heic 2.heic [out.bin]     several photos of the same code, read together

Nothing here knows how the photo was made: not where the picture is, how the phone was held, the lens, the blur,
the phone's contrast curve, nor which size of code it is.  Steps:

  1 open      ordinary photos: undo the sRGB curve.  Raw: fill in the missing colours.
  2 frame     the biggest dark four-sided patch that does not touch the photo's edge; its four sides, walked closely,
              give a flat picture seen at an angle through a lens that bends lines.  Good to about half a cell.
  3 which     the known cells of every size of code, tried in all four ways up: the one that fits is it.
  4 places    learn how the photo makes a cell's level (a straight-line fit from the photo round each cell), and look
              at what is left over at cells whose level is known.  If the reader looks slightly to one side, the
              leftover goes with the slope of the fit there; so the slip can be solved for, all over the picture, as
              a smooth surface for each camera colour.  First with the known cells, then with the reader's own
              guesses at all the cells.
  5 contrast  a phone bends the brightness of a photo.  The bend is found as the curve that makes the photo agree
              best with the levels the reader has guessed.
  6 region    learn the fit again for each part of the picture by itself, so blur, brightness and colour may change
              across it.  A cell is never judged by a fit that was learnt from that same cell.
  7 bytes     soft guesses at every bit, the error-correcting code, and the SHA-256 that says whether it is right.
              If the code does not hold, pixels.py goes back to the single pixels of all the photos and judges every cell
              with all the others in view, in rounds with the code (rounds.py).
              With OLD=1 the readers of ../focus and ../coding have a try if that does not get there.

This is ../read.py with another step 7, and another way to put several photos together.
"""
import hashlib, os, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path[1:1] = [os.path.join(HERE, '..', 'focus')]                # talk.py and field.py are there
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
from scipy.special import logsumexp
import cellcode
from cellcode import SIDE, Layout, decode_srgb, gray

CLIP = 12.0


# ------------------------------------------------------------------------------------------------ 1 open

def fill_in(raw):
    """Raw numbers (RGGB) -> three full colours, the plain way."""
    out = np.empty(raw.shape + (3,), np.float32)
    rb, g = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], np.float32), np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32)
    for c, k in ((0, rb), (1, g), (2, rb)):
        m = np.zeros(raw.shape, np.float32)
        if c == 0: m[0::2, 0::2] = 1
        if c == 1: m[0::2, 1::2] = m[1::2, 0::2] = 1
        if c == 2: m[1::2, 1::2] = 1
        out[:, :, c] = ndi.convolve(raw * m, k, mode='mirror') / ndi.convolve(m, k, mode='mirror')
    return out


def open_photo(path):
    """-> (H, W, 3) float32 light, whether it is an ordinary (processed) photo, and of a raw one what each photosite saw and in
    which colour."""
    if path.lower().endswith('.dng'):
        try:
            import rawpy                                             # opens what phones write: packed, turned, or with the colours filled in
            with rawpy.imread(path) as raw:
                img = raw.postprocess(gamma=(1, 1), no_auto_bright=True, adjust_maximum_thr=0.0, output_bps=16, use_camera_wb=False, use_auto_wb=False,
                                      user_wb=[1, 1, 1, 1], output_color=rawpy.ColorSpace.raw, demosaic_algorithm=rawpy.DemosaicAlgorithm.LINEAR, user_flip=0)
                sites = None
                if raw.raw_type == rawpy.RawType.Flat and raw.raw_image_visible.shape == img.shape[:2]:
                    colours = raw.raw_colors_visible
                    black = np.array(raw.black_level_per_channel, np.float32)[colours]
                    sites = (raw.raw_image_visible - black) / (raw.white_level - black.mean()), np.where(colours == 3, 1, colours).astype(np.uint8)
            return img.astype(np.float32) / 65535, False, sites
        except ImportError:
            pass                                                     # the plain way: an uncompressed RGGB file, as pretend.py writes
        import tifffile
        with tifffile.TiffFile(path) as t:
            page = t.pages[0]
            raw = page.asarray().astype(np.float32)
            tag = lambda n, d: float(np.ravel(page.tags[n].value)[0]) if n in page.tags else d
            black, white = tag(50714, 0.0), tag(50717, 4095.0)
        raw = (raw - black) / (white - black)
        i, j = np.indices(raw.shape) % 2
        return fill_in(raw), False, (raw, i + j)
    from PIL import Image
    if path.lower().endswith(('.heic', '.heif')):
        import pillow_heif
        pillow_heif.register_heif_opener()
    return (np.asarray(Image.open(path).convert('RGB')) / np.float32(255)), True, None


# ------------------------------------------------------------------------------------------------ 2 frame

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

    def turned(self, k):
        """The same places for a picture that is k quarter turns round."""
        new = Places(self.Hinv, self.k1, self.centre, self.half)
        c = np.array([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]], float)
        new.Hinv = self.Hinv @ homography(c, np.roll(c, -k, 0))
        return new


def find_frames(img):
    """Step 2.  Every four-sided dark patch that could be the picture, biggest first (the edge of a laptop's screen
    can be one too): Places, camera pixels to a cell, and how well the sides fit (cells)."""
    H, W = img.shape[:2]
    lum = img.mean(-1)
    step = max(1, min(H, W) // 750)                       # look for it in a small copy
    small = ndi.uniform_filter(lum, 2 * step + 1)[::step, ::step]
    found = []
    for share in (0.75, 0.65, 0.85, 0.55):
        sm = ndi.gaussian_filter(small, 2.5)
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
            if area and 0.9 < part.sum() / area < 1.12 and not any(np.abs(Q - P * step).max() < 0.03 * np.sqrt(area) * step for _, Q in found):
                found.append((area, P * step))
    return [f for f in (sides(lum, P) for _, P in sorted(found, key=lambda t: -t[0])[:6]) if f]


def sides(lum, corners):
    H, W = lum.shape
    a, b = corners[1] - corners[0], corners[2] - corners[1]
    if a[0] * b[1] - a[1] * b[0] < 0:
        corners = corners[::-1]
    m0 = np.mean([np.linalg.norm(corners[(i + 1) % 4] - corners[i]) for i in range(4)]) / SIDE
    soft = ndi.gaussian_filter(lum, 1.0)
    s = np.arange(5 * m0, -5 * m0, -0.25)
    pts, side = [], []
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        along = (b - a) / np.linalg.norm(b - a)
        out = np.array([along[1], -along[0]])
        for t in np.linspace(0.03, 0.97, 200):
            p = a + t * (b - a)
            line = ndi.map_coordinates(soft, [p[1] + s * out[1], p[0] + s * out[0]], order=1, mode='nearest')
            white, dark = np.median(line[:max(4, int(4 * m0))]), line.min()
            level = (white + dark) / 2                      # halfway between the page beside it and the black ring
            below = np.flatnonzero(line < level)
            if white < 1.3 * dark or not len(below) or below[0] == 0:
                continue
            i = below[0]
            pts.append(p + (s[i - 1] + (s[i] - s[i - 1]) * (line[i - 1] - level) / (line[i - 1] - line[i])) * out)
            side.append(k)
    pts, side = np.array(pts), np.array(side)
    if len(set(side.tolist())) < 4:
        return None
    centre, half = ((W - 1) / 2, (H - 1) / 2), np.hypot(W, H) / 2

    def straight(x, y, k1):
        xc, yc = x - centre[0], y - centre[1]
        q = 1 + k1 * (xc * xc + yc * yc) / half ** 2
        return xc * q / 1000, yc * q / 1000
    want = np.array([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]], float)
    H0 = homography(np.stack(straight(corners[:, 0], corners[:, 1], 0.0), -1), want)
    H0 = H0 / H0[2, 2]

    def miss(q):
        M = np.append(q[:8], 1.0).reshape(3, 3)
        xs, ys = straight(pts[:, 0], pts[:, 1], q[8])
        w = np.stack([xs, ys, np.ones_like(xs)], -1) @ M.T
        u, v = w[:, 0] / w[:, 2], w[:, 1] / w[:, 2]
        return np.where(side == 0, v, np.where(side == 1, u - SIDE, np.where(side == 2, v - SIDE, u)))
    fit = least_squares(miss, np.append(H0.ravel()[:8], 0.0), x_scale=np.append(np.abs(H0.ravel()[:8]) + 1e-3, 0.01), loss='soft_l1', f_scale=0.3)
    pl = Places(np.linalg.inv(np.append(fit.x[:8], 1.0).reshape(3, 3)), fit.x[8], centre, half)
    x, y = pl.coarse(np.array([SIDE / 2 - 20, SIDE / 2 + 20]), np.array([SIDE / 2] * 2))
    return pl, float(np.hypot(x[1] - x[0], y[1] - y[0]) / 40), float(np.median(np.abs(miss(fit.x))) * 1.48)


# ------------------------------------------------------------------------------------------------ looking at cells

REACH, K = 1.5, 9
SOFTEN = float(os.environ.get('SOFTEN', 0.8))
OLD = int(os.environ.get('OLD', 1))                              # 0: leave the older readers out


def around(img, pl, u, v, reach=REACH, K=K, slope=None):
    """The photo on a K x K grid of places round each cell middle (u, v), for the three colours: (n, 3 K K).
    slope: also give how that changes when every place moves by a little across and down."""
    o = np.linspace(-reach, reach, K)
    dy, dx = np.meshgrid(o, o, indexing='ij')
    dy, dx = dy.ravel(), dx.ravel()
    res = []
    for eu, ev in ([(0, 0)] if slope is None else [(slope, 0), (-slope, 0), (0, slope), (0, -slope)]):
        out = np.empty((len(u), 3, K * K), np.float32)
        for p in range(3):
            x0, y0 = pl(u, v, p)
            xu, yu = pl(u + 0.5, v, p)
            xv, yv = pl(u, v + 0.5, p)
            ax, ay, bx, by = 2 * (xu - x0), 2 * (yu - y0), 2 * (xv - x0), 2 * (yv - y0)
            X = x0[:, None] + ax[:, None] * (dx + eu) + bx[:, None] * (dy + ev)
            Y = y0[:, None] + ay[:, None] * (dx + eu) + by[:, None] * (dy + ev)
            out[:, p] = ndi.map_coordinates(img[:, :, p], [Y, X], order=1, mode='nearest')
        res.append(out)
    if slope is None:
        return res[0].reshape(len(u), -1)
    return (res[0] - res[1]) / (2 * slope), (res[2] - res[3]) / (2 * slope)


def solve(X, T, weight=None, lam=1e-3, prior=None):
    """Straight-line fit X -> T with a constant.  Returns (W, mean of X, mean of T)."""
    w = np.ones(len(X)) if weight is None else weight
    mx, mt = np.average(X, 0, w), np.average(T, 0, w)
    A = (X - mx) * np.sqrt(w)[:, None]
    B = (T - mt) * np.sqrt(w)[:, None]
    G = (A.T @ A).astype(np.float64)
    G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
    return np.linalg.solve(G, (A.T @ B).astype(np.float64)), mx, mt


def use(f, X):
    return (X - f[1]) @ f[0].astype(np.float32) + f[2]


def middles(mask):
    i, j = np.nonzero(mask)
    return j + 0.5, i + 0.5


class Guess:
    """How the reader's answers sit round each level (fitted on all the cells at once), and soft guesses from them."""

    def __init__(self, lay, c, y_known, sym_known, y_all, rounds=12):
        M = lay.M[c]
        mu = np.array([y_known[sym_known == k].mean() for k in range(M)])
        va = np.full(M, np.mean((y_known - mu[sym_known]) ** 2))
        y = y_all[::max(1, len(y_all) // 40000)]
        for _ in range(rounds):                                             # levels are used equally often, by design
            d = -(y[:, None] - mu) ** 2 / (2 * va) - 0.5 * np.log(va)
            r = np.exp(d - logsumexp(d, axis=1, keepdims=True))
            s = r.sum(0) + 1e-9
            mu = (r * y[:, None]).sum(0) / s
            va = (r * (y[:, None] - mu) ** 2).sum(0) / s
            va = 0.7 * va + 0.3 * va.mean()
        self.mu, self.va, self.lay, self.c = mu, va, lay, c

    def chance(self, y):
        d = -(y[:, None] - self.mu) ** 2 / (2 * self.va) - 0.5 * np.log(self.va)
        return np.exp(d - logsumexp(d, axis=1, keepdims=True))


class Correct:
    """The error-correcting code of ../wave/ldpc.py by the exact rule (its own decoder uses a shortcut that costs about
    1% of the size).  It can be stopped, given better guesses, and go on from where it was."""

    def __init__(self, code):
        self.code, self.back, self.passes = code, np.zeros(len(code.chk), np.float32), 0

    def run(self, llr, passes):
        """llr > 0 means the bit is more likely 0.  -> data bits, whether every check holds, what the code adds."""
        code, back = self.code, self.back
        total = lambda: np.bincount(code.var, weights=back, minlength=code.n).astype(np.float32)
        add, good = total(), False
        for _ in range(passes):
            self.passes += 1
            to = (llr + add)[code.var] - back
            neg = to < 0
            sign = 1 - 2 * ((np.add.reduceat(neg.astype(np.int32), code.starts) & 1)[code.chk] ^ neg).astype(np.float32)
            t = -np.log(np.tanh(np.clip(np.abs(to), 1e-4, 24) / 2))
            rest = np.add.reduceat(t, code.starts)[code.chk] - t
            back = (sign * -np.log(np.tanh(np.clip(rest, 1e-7, 12) / 2))).astype(np.float32)
            add = total()
            bits = llr + add < 0
            good = not (np.add.reduceat(bits[code.var].astype(np.int32), code.starts) & 1).any()
            if good:
                break
        self.back = back
        return (llr + add < 0)[:code.k].astype(np.uint8), good, add


# ------------------------------------------------------------------------------------------------ the reader

class Reader:
    def __init__(self, path, log=None):
        self.t0, self.log = time.time(), log
        self.v, self.processed, self.sites = open_photo(path)   # v: the numbers in the file, 0 to 1
        self.curve = None
        self.soften = 0.0
        self.img = self.light(self.v)
        self.say(f'opened {self.v.shape[1]} x {self.v.shape[0]}, {"ordinary" if self.processed else "raw"} photo')

    def say(self, s):
        if self.log:
            self.log(f'  {time.time() - self.t0:5.1f} s  {s}')

    def light(self, v):
        """The numbers in the file -> light, as far as the reader knows the curve."""
        x = decode_srgb(v).astype(np.float32) if self.processed else v
        if self.curve is not None:
            knots, val = self.curve
            x = np.stack([np.interp(v[:, :, p], knots, val[p]) for p in range(3)], -1).astype(np.float32)
        if self.soften:                                         # after the curve, so that it is light that is averaged
            x = np.stack([ndi.gaussian_filter(x[:, :, p], self.soften) for p in range(3)], -1)
        return x

    def which(self, rungs):
        """Step 3."""
        best = (-1,)
        for k in range(4):
            pl = self.frame.turned(k)
            for r in rungs:
                lay = cellcode.layout(r)
                near = np.zeros((SIDE, SIDE), bool)              # near the sides, where the frame alone places cells well
                near[4:-4, 4:-4] = True
                near[45:-45, 45:-45] = False
                mask = lay.known & near
                u, v = middles(mask)
                X = around(self.img, pl, u, v, reach=1.0, K=3)
                T = np.stack([lay.level[c][lay.known_sym[:, :, c][mask]] for c in range(3)], -1)
                half = np.arange(len(u)) % 2 == 0
                y = use(solve(X[half], T[half], lam=1e-2), X[~half])
                q = np.mean([np.corrcoef(y[:, c], T[~half, c])[0, 1] for c in range(3)])
                if q > best[0]:
                    best = (q, k, r)
        return best

    def settle(self, lay, T, sure, order, rounds, lam=1e-3):
        """Step 4: move the places until what is left over no longer goes with the slope.  T: the level taken for each
        cell (SIDE, SIDE, 3), sure: how far each is to be believed (0 leaves it out)."""
        pick = np.flatnonzero((sure > 0).ravel())
        if len(pick) > 24000:
            pick = np.random.default_rng(1).permutation(pick)[:24000]
        i, j = np.unravel_index(pick, (SIDE, SIDE))
        u, v, t, w = j + 0.5, i + 0.5, T[i, j], sure[i, j]
        self.pl.set(max(order, self.pl.order))
        a, b = (u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2)
        P = terms(a, b, self.pl.order)
        n = P.shape[1]
        for r in range(rounds):
            X = around(self.img, self.pl, u, v)
            f = solve(X, t, w, lam)
            res = t - use(f, X)
            gu, gv = around(self.img, self.pl, u, v, slope=0.12)
            AtA, Atb = np.zeros((6 * n, 6 * n)), np.zeros(6 * n)
            var = np.average(res ** 2, 0, w)
            W = f[0].reshape(3, K * K, 3)
            for c in range(3):
                A = np.concatenate([(g[:, p] @ W[p, :, c])[:, None] * P for p in range(3) for g in (gu, gv)], 1)
                Aw = A * (w / var[c])[:, None]
                AtA += Aw.T @ A
                Atb += Aw.T @ res[:, c]
            AtA[np.diag_indices(6 * n)] += 1 / 0.3 ** 2
            # the same for all colours is likelier than each its own: a colour's own part is held to about 0.1 cell
            for q in range(2):
                for p1 in range(3):
                    for p2 in range(3):
                        k = (1.0 if p1 == p2 else 0.0) - 1 / 3
                        ii = np.arange(n)
                        AtA[(2 * p1 + q) * n + ii, (2 * p2 + q) * n + ii] += k / 0.05 ** 2
            d = np.linalg.solve(AtA, Atb).reshape(3, 2, n)
            self.pl.coef += d
            e = [P @ d[p, q] for p in range(3) for q in range(2)]
            moved = float(np.sqrt(np.mean(np.square([x - x.mean() for x in e]))))
            self.say(f'places, order {self.pl.order}: moved {moved:.4f} cells, left over {np.sqrt(var).round(3).tolist()}')
            if moved < 0.003:
                break
        return moved

    def answers(self, lay, T, sure, blocks=1):
        """Fit and answer for every cell: (SIDE, SIDE, 3).  blocks > 1: a fit for each part of the picture by itself,
        overlapping, each cell answered by a fit that was not learnt from it."""
        if self.X is None:
            u, v = middles(np.ones((SIDE, SIDE), bool))
            self.X = around(self.img, self.pl, u, v)
        X, t, w = self.X, T.reshape(-1, 3), sure.ravel()
        if blocks == 1:
            on = w > 0
            f = solve(X[on], t[on], w[on])
            return use(f, X).reshape(SIDE, SIDE, 3)
        out = np.zeros((SIDE * SIDE, 3))
        i, j = np.divmod(np.arange(SIDE * SIDE), SIDE)
        part = np.random.default_rng(2).integers(0, 2, SIDE * SIDE)
        size = SIDE / blocks
        for bi in range(blocks):
            for bj in range(blocks):
                mi, mj = (bi + 0.5) * size, (bj + 0.5) * size
                near = (np.abs(i + 0.5 - mi) < size) & (np.abs(j + 0.5 - mj) < size)          # twice as wide as it answers for
                mine = (np.abs(i + 0.5 - mi) <= size / 2 + 1e-9) & (np.abs(j + 0.5 - mj) <= size / 2 + 1e-9)
                for h in range(2):
                    l = np.flatnonzero(near & (part != h) & (w > 0))
                    f = solve(X[l], t[l], w[l], lam=3e-4)
                    q = np.flatnonzero(mine & (part == h))
                    out[q] = use(f, X[q])
        return out.reshape(SIDE, SIDE, 3)

    def judge(self, lay, Y):
        """Answers -> soft guesses at each coded bit, the levels taken, and how sure (0 to 1) each cell is."""
        kn, da = lay.known, lay.data
        llr = np.empty(lay.nbits, np.float32)
        T, sure = np.zeros((SIDE, SIDE, 3)), np.ones((SIDE, SIDE))
        at, errs = 0, []
        for c, b in enumerate(lay.b):
            g = Guess(lay, c, Y[:, :, c][kn], lay.known_sym[:, :, c][kn], Y[:, :, c][da])
            r = g.chance(Y[:, :, c][da])
            G = gray(b)[0]
            for q in range(b):
                one = (G >> (b - 1 - q)) & 1 == 1
                llr[at + q:at + lay.nd * b:b] = np.log(r[:, ~one].sum(1) + 1e-30) - np.log(r[:, one].sum(1) + 1e-30)
            at += lay.nd * b
            T[:, :, c][da] = r @ lay.level[c]
            T[:, :, c][kn] = lay.level[c][lay.known_sym[:, :, c][kn]]
            var = np.zeros((SIDE, SIDE))
            var[da] = r @ lay.level[c] ** 2 - (r @ lay.level[c]) ** 2
            sure *= np.exp(-var * (lay.M[c] - 1) ** 2 * 2)
            k_hat = np.argmax(g.chance(Y[:, :, c][kn]), 1)
            errs.append(float(np.mean(k_hat != lay.known_sym[:, :, c][kn])))
        llr = llr[lay.perm] * (1 - 2.0 * lay.scramble)
        return np.clip(llr, -CLIP, CLIP), T, sure, errs

    def bend(self, lay, T, sure):
        """Step 5: the curve from the numbers in the file to light that agrees best with the levels taken."""
        inside = np.zeros((SIDE, SIDE), bool)
        inside[8:-8, 8:-8] = True
        pick = np.random.default_rng(3).permutation(np.flatnonzero(inside.ravel()))[:40000]
        i, j = np.unravel_index(pick, (SIDE, SIDE))
        R = 2
        A = np.stack([T[i + a, j + b, c] for a in range(-R, R + 1) for b in range(-R, R + 1) for c in range(3)], -1)
        pos = terms((j - SIDE / 2) / (SIDE / 2), (i - SIDE / 2) / (SIDE / 2), 2)[:, 1:]
        A = np.concatenate([A, pos], 1).astype(np.float32)
        knots = np.linspace(0, 1, 18)
        val = np.zeros((3, 18))
        for p in range(3):
            x, y = self.pl(j + 0.5, i + 0.5, p)
            v = ndi.map_coordinates(self.v[:, :, p], [y, x], order=1)
            now = decode_srgb(v) if self.curve is None else np.interp(v, self.curve[0], self.curve[1][p])
            lo, hi = np.percentile(v, [0.5, 99.5])
            kn = np.linspace(lo, hi, 10)
            idx = np.clip(np.searchsorted(kn, v) - 1, 0, 8)
            fr = np.clip((v - kn[idx]) / (kn[idx + 1] - kn[idx]), -0.5, 1.5)
            B = np.zeros((len(v), 10), np.float32)
            B[np.arange(len(v)), idx], B[np.arange(len(v)), idx + 1] = 1 - fr, fr
            scale, off = now.std(), now.mean()
            for _ in range(8):
                f = solve(A, now[:, None])
                pred = use(f, A)[:, 0]
                q = np.linalg.solve(B.T @ B + 1e-3 * np.eye(10), B.T @ pred)
                q = np.maximum.accumulate(q)
                now = B @ q
                k = scale / now.std()
                now = (now - now.mean()) * k + off
            q = np.linalg.lstsq(B, now, rcond=None)[0]
            q = np.maximum.accumulate(q)
            up, dn = (q[-1] - q[-2]) / (kn[1] - kn[0]), (q[1] - q[0]) / (kn[1] - kn[0])
            val[p] = np.where(knots < lo, q[0] + (knots - lo) * dn, np.where(knots > hi, q[-1] + (knots - hi) * up, np.interp(knots, kn, q)))
        fine = np.linspace(0, 1, 257)
        from scipy.interpolate import PchipInterpolator
        self.curve = (fine, np.stack([PchipInterpolator(knots, val[p])(fine) for p in range(3)]))
        self.img = self.light(self.v)
        self.X = None

    def read(self, rungs=None, rounds=14):
        facts = self.look(rungs)
        if 'why' in facts:
            return None, facts
        data, passes, used = self.finish(self.lay, self.last, self.llr, rounds)
        facts.update(passes=passes, rounds=used, seconds=round(time.time() - self.t0, 1))
        return data, facts

    def look(self, rungs=None):
        """Steps 2 to 6.  Leaves the answers in self.Y, the levels taken in self.last and the soft guesses in self.llr."""
        rungs = rungs or list(cellcode.RUNGS)
        self.X = None
        best = (-1,)
        for frame, m, fit in find_frames(self.img):
            self.frame = frame
            q, k, r = self.which(rungs)
            self.say(f'frame: {m:.2f} camera pixels to a cell, sides fit to {fit:.3f} cells: code {r}, {k} quarter turns, known cells agree {q:.3f}')
            if q > best[0]:
                best = (q, k, r, frame, m)
            if q > 0.5:
                break
        if best[0] < 0:
            return dict(why='no picture found')
        q, k, r, self.frame, m = best
        facts = dict(m=m, rung=r, turns=k, agree=float(q))
        if q < 0.25:
            return dict(facts, why='the known cells of no code are there')
        lay, self.pl = cellcode.layout(r), self.frame.turned(k)
        self.lay = lay
        # the fits look at 9 places in 3 cells.  In a photo taken close those are several camera pixels apart, and what
        # lies between them would go to waste
        self.soften = SOFTEN * np.sqrt(max(0.0, (REACH * 2 / (K - 1) * m) ** 2 - 1.3 ** 2))
        if self.soften:
            self.say(f'taken close: averaging over {self.soften:.2f} camera pixels')
            self.img = self.light(self.v)
        T0 = np.zeros((SIDE, SIDE, 3))
        for c in range(3):
            T0[:, :, c] = lay.level[c][lay.known_sym[:, :, c]]
        s0 = lay.known.astype(float)
        for order in (2, 3, 4):
            self.settle(lay, T0, s0, order, 3, lam=1e-2)
        Y = self.answers(lay, T0, s0)
        llr, T, sure, errs = self.judge(lay, Y)
        self.say(f'first guesses: known cells wrong {np.round(errs, 3).tolist()}')
        sure[lay.frame] = 0
        inside = 1.0 - lay.frame                # leaving out the cells the reader is unsure of was tried and is a little worse
        for step in range(2):
            if self.processed:
                self.bend(lay, T, sure)
            self.settle(lay, T, sure, 5 + step, 4)
            self.X = None
            self.T = T
            Y = self.answers(lay, T, inside, blocks=1 + 2 * step)
            llr, T, sure, errs = self.judge(lay, Y)
            sure[lay.frame] = 0
            self.say(f'again: known cells wrong {np.round(errs, 3).tolist()}')
        self.llr, self.last, self.Y, self.X = llr, T, Y, None
        return dict(facts, errs=errs)

    def finish(self, lay, T, llr, rounds, photos=None):
        """Step 7.  First the plain way; then, if the code does not hold, the pixels; then the older readers.
        -> bytes or None, passes, rounds"""
        def whole(bits, good):
            raw = np.packbits(bits).tobytes()
            right = good and hashlib.sha256(raw[32:]).digest() == raw[:32]
            self.say(f'error-correcting code: {"holds" if good else "does not hold"}; SHA-256 {"matches" if right else "does not match"}')
            return raw[32:] if right else None
        photos = photos or [self]
        dec = Correct(lay.code)
        bits, good, _ = dec.run(llr, 25)
        data, passes = whole(bits, good), dec.passes
        if data is not None or not rounds:
            return data, passes, 0
        import pixels, rounds as way
        x, v = self.levels(lay, T, llr)
        shots = []
        for r in photos:
            shots.append(pixels.Shot(r))
            if not OLD or len(photos) > 3:                         # the older readers would want them, but many photos fill the memory
                r.v = r.img = r.sites = None
        self.say(f'pixels: {" and ".join(str(sum(len(p["home"]) for p in s.parts)) for s in shots)} of them')
        data, p, r = (way.chained if lay.start else way.plain)(lay, shots, x, v, self.say, whole)
        if data is not None or not OLD or len(photos) > 3:
            return data, passes + p, r
        self.say('once more, the older way')
        return self.older(lay, T, rounds, photos, whole)

    def levels(self, lay, T, llr):
        """The expected level of every cell and how unsure that is, as a variance, from the soft guesses."""
        x, v, at, da = T.reshape(-1, 3).copy(), np.zeros((SIDE * SIDE, 3)), 0, lay.data.ravel()
        L = np.empty(lay.nbits)
        L[lay.perm] = llr * (1 - 2.0 * lay.scramble)
        for c, b in enumerate(lay.b):
            l = L[at:at + lay.nd * b].reshape(lay.nd, b)
            at += lay.nd * b
            p = 0.5 * l @ (1 - 2.0 * ((gray(b)[0][:, None] >> np.arange(b - 1, -1, -1)) & 1)).T
            p = np.exp(p - logsumexp(p, axis=1, keepdims=True))
            x[da, c] = p @ lay.level[c]
            v[da, c] = p @ lay.level[c] ** 2 - x[da, c] ** 2
        return x, v

    def older(self, lay, T, rounds, photos, whole):
        """The rounds of ../focus (and for a chained code those of ../coding)."""
        sys.modules['read'] = sys.modules[__name__]
        if lay.start:
            sys.modules.pop('talk', None)
            sys.path.insert(0, os.path.join(HERE, '..', 'coding'))
            import talk, chaintalk
            sys.path.remove(os.path.join(HERE, '..', 'coding'))
            tk = chaintalk.ChainTalk(photos, lay, T, self.say)
            bits, good, r = tk.rounds(lay.code)
            return whole(bits[:lay.code.k].astype(np.uint8), good), int(tk.work), r
        import talk
        tk, passes, data, r = talk.Talk(photos, lay, T, self.say), 0, None, 0
        for way in ('together', 'one by one'):                      # talk.py's own rounds are kept for when field.py's do not get there
            if way == 'one by one':
                if not tk.field:
                    break
                self.say('once more, judging one by one')
                tk.field, tk.first = None, tk.alone
            cells, dec, last = tk.first, Correct(lay.code), []
            for r in range(1, rounds + 1):
                bits, good, add = dec.run(tk.to_code(cells), 25)
                data = whole(bits, good)
                unsure = float(np.mean(np.abs(tk.to_code(cells) + add) < 3))
                self.say(f'round {r}: {100 * unsure:.1f}% of the bits are still unsure')
                last.append(unsure)
                if data is not None or (r > 5 and min(last[-3:]) > 0.995 * min(last[:-3])):      # done, or getting nowhere
                    break
                new = tk.next(cells, tk.from_code(add))
                cells = new if r < 3 or tk.field else [(a + b) / 2 for a, b in zip(cells, new)]     # or it swings to and fro
            passes += dec.passes
            if data is not None:
                break
        return data, passes, r


def put_together(readers, lay):
    """The answers of several photos in one, weighed by how well each did on the known cells -> the levels taken, soft guesses."""
    Y = np.empty((SIDE, SIDE, 3))
    for c in range(3):
        A = np.stack([r.Y[:, :, c] for r in readers], -1)
        t = lay.level[c][lay.known_sym[:, :, c]][lay.known]
        Y[:, :, c] = use(solve(A[lay.known], t[:, None]), A.reshape(-1, len(readers)))[:, 0].reshape(SIDE, SIDE)
    llr, T, _, _ = readers[0].judge(lay, Y)
    return T, llr


def read_several(paths, log=None, rounds=14):
    """Several photos of the same code, each taken a little differently.  Every photo is looked at by itself; then the
    answers are put together, weighed by how well each photo did on the known cells."""
    readers, facts = [], []
    for p in paths:
        rd = Reader(p, log)
        facts.append(rd.look())
        if 'why' not in facts[-1]:
            readers.append(rd)
    if not readers:
        return None, dict(why='no code in any of the photos', photos=facts)
    lay = max(readers, key=lambda r: sum(o.lay.name == r.lay.name for o in readers)).lay
    readers = [r for r in readers if r.lay.name == lay.name]
    T, llr = put_together(readers, lay)
    data, passes, used = readers[0].finish(lay, T, llr, rounds, readers)
    return data, dict(rung=lay.name, passes=passes, rounds=used, photos=facts, used=len(readers),
                      seconds=round(sum(time.time() - r.t0 for r in readers[:1]), 1))


if __name__ == '__main__':
    out = sys.argv.pop() if len(sys.argv) > 2 and os.path.splitext(sys.argv[-1])[1].lower() not in ('.heic', '.heif', '.jpg', '.jpeg', '.png', '.dng') else None
    data, facts = Reader(sys.argv[1], log=print).read() if len(sys.argv) == 2 else read_several(sys.argv[1:], log=print)
    print(facts)
    if data is None:
        sys.exit('not read')
    print(f'read {len(data)} bytes, SHA-256 matches')
    if out:
        open(out, 'wb').write(data)
