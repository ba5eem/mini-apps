"""Reads a still code (cellcode.py) from a photo.  It is given the file and nothing else.

    python3 read.py photo.heic [out.bin]        .heic .jpg .png, or a raw .dng (Bayer)
    python3 read.py 1.heic 2.heic [out.bin]     several photos of the same code, read together

Nothing here knows how the photo was made: not where the picture is, how the phone was held, the lens, the blur,
the phone's contrast curve, nor which size of code it is.  Steps:

  1 open      ordinary photos: undo the sRGB curve.  Raw: fill in the missing colours.
  2 frame     where the picture lies in the photo, good to about half a cell (frame.py).
  3 which     even out the light: from very near the corners get a tenth of the middle's.  Then the known cells of every size of
              code, tried in all four ways up: the one that fits is it.
  4 places    learn how the photo makes a cell's level (a straight-line fit from the photo round each cell), and look
              at what is left over at cells whose level is known.  If the reader looks slightly to one side, the
              leftover goes with the slope of the fit there; so the slip can be solved for, all over the picture, as
              a smooth surface for each camera colour.  First with the known cells, then with the reader's own
              guesses at all the cells.
  5 contrast  a phone bends the brightness of an ordinary photo.  The bend is found as the curve that makes the photo agree
              best with the levels the reader has guessed.
  6 region    learn the fit again for each part of the picture by itself, so blur, brightness and colour may change
              across it.  A cell is never judged by a fit that was learnt from that same cell.
  7 bytes     soft guesses at every bit, the error-correcting code, and the SHA-256 that says whether it is right.
              If the SHA-256 does not match, pixels.py goes back to the single pixels of all the photos and judges every cell
              with all the others in view, in rounds with the code (rounds.py).  If the screen turns out to shrink the
              page, as a Mac at its usual setting does, glass.py puts the screen's real pixels in between.

Photos from very near (an iPhone's close-up camera, 4 to 9 cm) and from 15 to 20 cm go the same way through all of it.
Steps 2, 3 and 5 are from ../nearer/front.py, which was made for the near ones; on the far ones they do as well as the older steps did
(results/one-front.txt).  Steps 4 and 6 are those of ../read.py.
"""
import hashlib, os, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
from scipy.linalg import eigh
from scipy.special import logsumexp
import cellcode
from cellcode import SIDE, decode_srgb, gray
from frame import find_frames, homography, middles, terms, where        # noqa: F401  (homography and middles: for pixels.py and glass.py)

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

# ------------------------------------------------------------------------------------------------ looking at cells

REACH, K, SOFTEN = 1.5, 9, 0.8
PIN = 0.1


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
        self.even = None                                        # how bright the light is at every camera pixel, once it is known
        self.img = self.light()
        self.say(f'opened {self.v.shape[1]} x {self.v.shape[0]}, {"ordinary" if self.processed else "raw"} photo')

    def say(self, s):
        if self.log:
            self.log(f'  {time.time() - self.t0:5.1f} s  {s}')

    def light(self, cut=np.s_[:, :]):
        """The numbers in the file -> light, as far as the reader knows the curve, as bright everywhere as in the middle.  cut: only this part."""
        v = self.v[cut]
        x = decode_srgb(v).astype(np.float32) if self.processed else v
        if self.curve is not None:
            x = np.stack([np.interp(v[:, :, p], self.curve[0], self.curve[1][p]) for p in range(3)], -1).astype(np.float32)
        if self.soften:                                         # after the curve, so that it is light that is averaged
            x = np.stack([ndi.gaussian_filter(x[:, :, p], self.soften) for p in range(3)], -1)
        return x if self.even is None else x / self.even[cut]

    def lightness(self, u, v):
        """How bright the light is at places on the picture, against its middle."""
        return np.exp(terms((u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2), 6) @ self.glow)

    def level_out(self):
        """The light, evened out.  The picture's own local average should be the same everywhere, because the data is scrambled; so how it
        changes is the light's doing.  Seen from very near the corners can have a tenth of the middle's light.
        self.glow: the logarithm of the light over the picture, a smooth surface; self.even: the light at every camera pixel."""
        self.even = None
        plain = self.light()
        u, v = middles(np.ones((SIDE, SIDE), bool))
        P, glow = 25, []                                        # in 25 x 25 blocks, without the black rings
        keep = (np.minimum(u, v) > 3) & (np.maximum(u, v) < SIDE - 3)
        block = ((v / SIDE * P).astype(int) * P + (u / SIDE * P).astype(int))[keep]
        mean = lambda q: np.bincount(block, q[keep], P * P) / np.bincount(block, minlength=P * P)
        A = terms((mean(u) - SIDE / 2) / (SIDE / 2), (mean(v) - SIDE / 2) / (SIDE / 2), 6)
        for p in range(3):
            x, y = self.pl(u, v, p)
            t = np.log(np.maximum(mean(ndi.map_coordinates(plain[:, :, p], [y, x], order=1, mode='nearest')), 1e-4))
            glow.append(np.linalg.solve(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ t))
        self.glow = np.stack(glow, -1)
        self.glow[0] -= self.glow[0].mean()                     # the middle stays about as it was, the colours' own balance too
        H, W = self.v.shape[:2]
        ys, xs = np.linspace(0, H - 1, H // 16), np.linspace(0, W - 1, W // 16)          # worked out at every 16th pixel, straight lines between
        gu, gv = self.pl.back(*np.meshgrid(xs, ys))
        coarse = self.lightness(np.clip(gu, -6, SIDE + 6), np.clip(gv, -6, SIDE + 6)).astype(np.float32)
        yy = np.arange(H) * (len(ys) - 1) / (H - 1)
        i = np.minimum(yy.astype(int), len(ys) - 2)
        f = (yy - i)[:, None]
        self.even = np.empty((H, W, 3), np.float32)
        for p in range(3):
            a = np.stack([np.interp(np.arange(W), xs, row) for row in coarse[:, :, p]])
            self.even[:, :, p] = a[i] * (1 - f) + a[i + 1] * f
        spread = self.lightness(*[z.ravel() for z in np.meshgrid(np.linspace(0, SIDE, 9), np.linspace(0, SIDE, 9))])
        self.say(f'light over the picture: the darkest part has {(spread.min(0) / spread.max(0)).round(2).tolist()} of the brightest')
        self.img = self.light()
        self.X = None

    def which(self, rungs):
        """Step 3."""
        self.pl = self.frame
        self.level_out()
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
        """Step 5: the curve from the numbers in the file to light.  Sought are a curve and weights of the neighbours' levels so that
        curve(number) / (light there) = weighted levels, as nearly as can be against how much both vary; that is an eigenvector.  The
        light is mended from the same cells in between.  Under even light nothing says where the curve's zero lies, and then it is held to
        where it was: that is `pin`, too weak to matter under uneven light."""
        inside = np.zeros((SIDE, SIDE), bool)
        inside[8:-8, 8:-8] = True
        pick = np.random.default_rng(3).permutation(np.flatnonzero(inside.ravel()))[:40000]
        i, j = np.unravel_index(pick, (SIDE, SIDE))
        R, K_, n = 2, 12, len(pick)                              # the 5 x 5 cells round a place, 12 knots
        A = np.stack([T[i + a, j + b, c] for a in range(-R, R + 1) for b in range(-R, R + 1) for c in range(3)] + [np.ones(n)], -1)
        P = terms((j + .5 - SIDE / 2) / (SIDE / 2), (i + .5 - SIDE / 2) / (SIDE / 2), 4)[:, 1:]
        AA = A.T @ A + 1e-2 * np.eye(A.shape[1])
        S = np.diff(np.eye(K_), 2, axis=0)                       # a curve, not a zigzag
        fine, curves, off = np.linspace(0, 1, 257), [], []
        for p in range(3):
            x, y = self.pl(j + 0.5, i + 0.5, p)
            v = ndi.map_coordinates(self.v[:, :, p], [y, x], order=1)
            now = decode_srgb(v) if self.curve is None else np.interp(v, self.curve[0], self.curve[1][p])
            g = self.lightness(j + 0.5, i + 0.5)[:, p]
            lo, hi = np.percentile(v, [0.3, 99.7])
            kn = np.linspace(lo, hi, K_)
            idx = np.clip(np.searchsorted(kn, v) - 1, 0, K_ - 2)
            fr = np.clip((v - kn[idx]) / (kn[1] - kn[0]), -0.5, 1.5)
            B = np.zeros((n, K_))
            B[np.arange(n), idx], B[np.arange(n), idx + 1] = 1 - fr, fr
            middle = B.mean(0)
            pin = middle - now.mean() / now.var() * ((B - middle).T @ (now - now.mean()) / n)        # times a curve: 0 if its middle, against its spread, is as it was
            for _ in range(12):
                D = B / g[:, None]
                AD = A.T @ D
                left = D.T @ D - AD.T @ np.linalg.solve(AA, AD)
                mean = D.mean(0)
                all_ = D.T @ D - n * np.outer(mean, mean)
                q = eigh(left + 1e-3 * np.trace(all_) / K_ * S.T @ S + PIN * n * np.outer(pin, pin), all_ + 1e-6 * np.trace(all_) * np.eye(K_), subset_by_index=[0, 0])[1][:, 0]
                q = q * np.sign(np.corrcoef(B @ q, now)[0, 1])
                light = D @ q
                fit = A @ np.linalg.solve(AA, A.T @ light)
                C = np.concatenate([fit[:, None] * P, A], 1)       # a smooth change of the light that the levels do not explain
                d = np.linalg.solve(C.T @ C + 1e-2 * np.eye(C.shape[1]), C.T @ (light - fit))[:P.shape[1]]
                g = g * np.exp(np.clip(P @ d, -.5, .5))
                if np.abs(P @ d).max() < .003:
                    break
            off.append(float(np.std(light - fit) / np.std(light)))
            q = np.maximum.accumulate(q * now.std() / (B @ q).std())
            up, dn = (q[-1] - q[-2]) / (kn[1] - kn[0]), (q[1] - q[0]) / (kn[1] - kn[0])
            knots = np.linspace(0, 1, 18)
            curves.append(PchipInterpolator(knots, np.where(knots < lo, q[0] + (knots - lo) * dn, np.where(knots > hi, q[-1] + (knots - hi) * up, np.interp(knots, kn, q))))(fine))
        self.curve = fine, np.maximum(np.stack(curves), 1e-4)
        self.say(f'tone curve: what the levels do not explain {np.round(off, 3).tolist()} of how much the light varies')
        self.level_out()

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
            return dict(why=where(self.img)['say'])
        q, k, r, frame, m = best
        if frame is not self.frame:                             # not the last one tried: the light has to be evened for this one again
            self.frame = self.pl = frame
            self.level_out()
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
            self.img = self.light()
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

    def finish(self, lay, T, llr, photos):
        """Step 7.  First the plain way; then the pixels.  -> bytes or None, passes, rounds"""
        def whole(bits, good):
            raw = np.packbits(bits).tobytes()                       # some sums may not hold and yet all the bytes be right, so it is always asked
            right = hashlib.sha256(raw[32:]).digest() == raw[:32]
            if right or good is not None:
                self.say(f'error-correcting code: {"holds" if good else "does not hold"}; SHA-256 {"matches" if right else "does not match"}')
            return raw[32:] if right else None
        import rounds
        if lay.start:
            data, passes = rounds.quick(lay, llr, whole)
        else:
            dec = Correct(lay.code)
            data, passes = whole(*dec.run(llr, 25)[:2]), dec.passes
        if data is not None:
            return data, passes, 0
        shots = [r.single() for r in photos]
        self.say(f'pixels: {" and ".join(str(sum(len(p["home"]) for p in s.parts)) for s in shots)} of them')
        way = rounds.chained if lay.start else rounds.plain
        data, p, r = way(lay, shots, *self.levels(lay, T, llr), self.say, whole, [r for r in photos if r.img is not None][:2], T)
        return data, passes + p, r

    shot = None

    def single(self):
        """The photo as single pixels (pixels.py).  What was opened is let go, for it is big."""
        if self.shot is None:
            import pixels
            self.shot = pixels.Shot(self)
            self.v = self.sites = self.even = None
        return self.shot

    def levels(self, lay, T, llr):
        """The expected level of every cell, how unsure that is, as a variance, and how likely each level is, from the soft guesses."""
        x, v, at, da = T.reshape(-1, 3).copy(), np.zeros((SIDE * SIDE, 3)), 0, lay.data.ravel()
        L = np.empty(lay.nbits)
        chance = [np.eye(m)[lay.known_sym[:, :, c].ravel()] for c, m in enumerate(lay.M)]          # right for the known cells
        L[lay.perm] = llr * (1 - 2.0 * lay.scramble)
        for c, b in enumerate(lay.b):
            l = L[at:at + lay.nd * b].reshape(lay.nd, b)
            at += lay.nd * b
            p = 0.5 * l @ (1 - 2.0 * ((gray(b)[0][:, None] >> np.arange(b - 1, -1, -1)) & 1)).T
            p = np.exp(p - logsumexp(p, axis=1, keepdims=True))
            chance[c][da], chance[c][lay.frame.ravel()] = p, np.eye(1, lay.M[c])
            x[da, c] = p @ lay.level[c]
            v[da, c] = p @ lay.level[c] ** 2 - x[da, c] ** 2
        return x, v, chance


def put_together(readers, lay):
    """The answers of several photos in one, weighed by how well each did on the known cells -> the levels taken, soft guesses."""
    Y = np.empty((SIDE, SIDE, 3))
    for c in range(3):
        A = np.stack([r.Y[:, :, c] for r in readers], -1)
        t = lay.level[c][lay.known_sym[:, :, c]][lay.known]
        Y[:, :, c] = use(solve(A[lay.known], t[:, None]), A.reshape(-1, len(readers)))[:, 0].reshape(SIDE, SIDE)
    llr, T, _, _ = readers[0].judge(lay, Y)
    return T, llr


def read_photos(paths, log=None):
    """One photo, or several of the same code, each taken a little differently.  Every photo is looked at by itself; then the
    answers are put together, weighed by how well each photo did on the known cells, and after that all their pixels."""
    start, readers, facts = time.time(), [], []
    for p in paths:
        rd = Reader(p, log)
        f = rd.look()
        facts.append(f)
        if 'why' in f:
            continue
        if len(paths) > 1:
            rd.single()
        if sum(r.img is not None for r in readers) > 1:                # two are enough to make out the screen
            rd.img = None
        readers.append(rd)
    if not readers:
        return None, dict(why='no code in any of the photos', photos=facts)
    lay = max(readers, key=lambda r: sum(o.lay.name == r.lay.name for o in readers)).lay
    readers = [r for r in readers if r.lay.name == lay.name]
    T, llr = put_together(readers, lay) if len(readers) > 1 else (readers[0].last, readers[0].llr)
    data, passes, used = readers[0].finish(lay, T, llr, readers)
    return data, dict(rung=lay.name, passes=passes, rounds=used, photos=facts, used=len(readers), seconds=round(time.time() - start, 1))


if __name__ == '__main__':
    out = sys.argv.pop() if len(sys.argv) > 2 and os.path.splitext(sys.argv[-1])[1].lower() not in ('.heic', '.heif', '.jpg', '.jpeg', '.png', '.dng') else None
    data, facts = read_photos(sys.argv[1:], log=lambda s: print(s, flush=True))
    print(facts)
    if data is None:
        sys.exit('not read')
    print(f'read {len(data)} bytes, SHA-256 matches')
    if out:
        open(out, 'wb').write(data)
