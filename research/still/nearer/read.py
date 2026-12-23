#!/usr/bin/env python3
"""The reader of ../focus/read.py with three small changes for photos taken from very near.

    python3 read.py photo [photo ...] [out.bin]

1. Finding the picture: from near, the page beside it is several times darker at the photo's sides than in the middle (the screen
   is seen slanted, and the lens darkens its corners), so "dark patch on a bright page" fails.  Here a surface with the shape of that
   darkening is laid along the bright parts of the small copy and taken out first, and all that is then found is tried.
2. The sides may bend by more than five cells (a raw photo from an ultra-wide camera is bent like a barrel).  They are looked
   for up to twelve cells away, then once more close to the bent sides found the first time.
3. The light: the picture's own local average, which is even because the data is scrambled, gives a smooth map of how bright each
   part is.  The photo is divided by it, and again after the phone's tone curve has been worked out.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
FOCUS = os.path.join(HERE, '..', 'focus')
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
sys.path.insert(0, FOCUS)
_spec = importlib.util.spec_from_file_location('read', os.path.join(FOCUS, 'read.py'))
base = importlib.util.module_from_spec(_spec)
sys.modules['read'] = base                                             # talk.py and field.py ask for it by this name
_spec.loader.exec_module(base)
import numpy as np                                                    # noqa: E402
from scipy import ndimage as ndi                                      # noqa: E402
from scipy.interpolate import PchipInterpolator                       # noqa: E402
from scipy.optimize import least_squares                              # noqa: E402
SIDE = base.SIDE


def patches(small, step):
    """As in ../read.py, step 2: the four-sided dark patches of a small grey copy -> [(area, corners)]."""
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
            for a in np.deg2rad(np.arange(0, 90, 5)):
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
    H, W = img.shape[:2]
    lum = img.mean(-1)
    step = max(1, min(H, W) // 750)
    small = ndi.uniform_filter(lum, 2 * step + 1)[::step, ::step]
    yy, xx = np.mgrid[0:small.shape[0], 0:small.shape[1]] * float(step)
    x, y = (xx - W / 2) / max(H, W), (yy - H / 2) / max(H, W)
    good, tried = [], []
    for f in (0, 2797 / 4032, 1586 / 4032):                            # the focal length against the photo's long side: as at 24 mm, as at 13 mm
        flat = small if not f else small / page_light(small, x, y, f)
        for area, P in sorted(patches(flat, step), key=lambda t: -t[0])[:8]:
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
        if len(set(side.tolist())) < 4:
            return None
        if pl is None:
            H0 = base.homography(np.stack(straight(corners[:, 0], corners[:, 1], 0.0), -1), want)
            q0 = np.append((H0 / H0[2, 2]).ravel()[:8], 0.0)

        def miss(q):
            M = np.append(q[:8], 1.0).reshape(3, 3)
            xs, ys = straight(pts[:, 0], pts[:, 1], q[8])
            w = np.stack([xs, ys, np.ones_like(xs)], -1) @ M.T
            u, v = w[:, 0] / w[:, 2], w[:, 1] / w[:, 2]
            return np.where(side == 0, v, np.where(side == 1, u - SIDE, np.where(side == 2, v - SIDE, u)))
        fit = least_squares(miss, q0, x_scale=np.append(np.abs(q0[:8]) + 1e-3, 0.01), loss='soft_l1', f_scale=0.3)
        try:
            pl = base.Places(np.linalg.inv(np.append(fit.x[:8], 1.0).reshape(3, 3)), fit.x[8], centre, half)
        except np.linalg.LinAlgError:
            return None
        q0, reach = fit.x, 4
    x, y = pl.coarse(np.array([SIDE / 2 - 20, SIDE / 2 + 20]), np.array([SIDE / 2] * 2))
    return pl, float(np.hypot(x[1] - x[0], y[1] - y[0]) / 40), float(np.median(np.abs(miss(fit.x))) * 1.48)


class Reader(base.Reader):
    even = None

    def light(self, v):
        x = super().light(v)
        return x if self.even is None else x / self.even

    def which(self, rungs):
        self.even = None
        self.img = self.light(self.v)
        self.pl = self.frame
        self.level_out()
        return super().which(rungs)

    def lightness(self, u, v):
        return np.exp(base.terms((u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2), 6) @ self.glow)

    def level_out(self):
        """Change 3.  self.glow: the logarithm of the light over the picture, smooth; self.even: the same for every camera pixel."""
        self.even = None
        plain = self.light(self.v)
        u, v = base.middles(np.ones((SIDE, SIDE), bool))
        P, glow = 25, []
        keep = (np.minimum(u, v) > 3) & (np.maximum(u, v) < SIDE - 3)
        ku, kv = (u / SIDE * P).astype(int), (v / SIDE * P).astype(int)
        bu, bv = [np.bincount((kv * P + ku)[keep], q[keep], P * P) / np.bincount((kv * P + ku)[keep], minlength=P * P) for q in (u, v)]
        A = base.terms((bu - SIDE / 2) / (SIDE / 2), (bv - SIDE / 2) / (SIDE / 2), 6)
        for p in range(3):
            x, y = self.pl(u, v, p)
            val = ndi.map_coordinates(plain[:, :, p], [y, x], order=1, mode='nearest')
            mean = np.bincount((kv * P + ku)[keep], val[keep], P * P) / np.bincount((kv * P + ku)[keep], minlength=P * P)
            glow.append(np.linalg.solve(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ np.log(np.maximum(mean, 1e-4))))
        self.glow = np.stack(glow, -1)
        self.glow[0] -= self.glow[0].mean() + np.log(1.0)              # the middle about as it was, the colours' own balance left out
        # for every camera pixel: where on the picture it looks, on a coarse grid
        H, W = self.v.shape[:2]
        gy, gx = np.meshgrid(np.linspace(0, H - 1, H // 16), np.linspace(0, W - 1, W // 16), indexing='ij')
        pl = self.pl
        xc, yc = gx - pl.centre[0], gy - pl.centre[1]
        k = 1 + pl.k1 * (xc * xc + yc * yc) / pl.half ** 2
        q = np.stack([xc * k / 1000, yc * k / 1000, np.ones_like(xc)], -1) @ np.linalg.inv(pl.Hinv).T
        gu, gv = np.clip(q[..., 0] / q[..., 2], -6, SIDE + 6), np.clip(q[..., 1] / q[..., 2], -6, SIDE + 6)
        coarse = self.lightness(gu, gv).astype(np.float32)
        yy, xx = np.arange(H) * (coarse.shape[0] - 1) / (H - 1), np.arange(W) * (coarse.shape[1] - 1) / (W - 1)
        self.even = np.empty((H, W, 3), np.float32)
        for p in range(3):                                             # straight lines between the grid's points
            a = np.stack([np.interp(xx, np.arange(coarse.shape[1]), row) for row in coarse[:, :, p]])
            i = np.minimum(yy.astype(int), coarse.shape[0] - 2)
            f = (yy - i)[:, None]
            self.even[:, :, p] = a[i] * (1 - f) + a[i + 1] * f
        spread = self.lightness(*[z.ravel() for z in np.meshgrid(np.linspace(0, SIDE, 9), np.linspace(0, SIDE, 9))])
        self.say(f'light over the picture: the darkest part has {(spread.min(0) / spread.max(0)).round(2).tolist()} of the brightest')
        self.img = self.light(self.v)
        self.X = None

    def bend(self, lay, T, sure):
        """In place of ../read.py's step 5: the curve from the numbers in the file to light, when the light is uneven.
        Sought are a curve and weights of the neighbours' levels so that curve(number) / (light there) = weighted levels, as nearly
        as can be against how much both vary; that is an eigenvector.  The light is mended from the same cells in between."""
        from scipy.linalg import eigh
        inside = np.zeros((SIDE, SIDE), bool)
        inside[8:-8, 8:-8] = True
        pick = np.random.default_rng(3).permutation(np.flatnonzero(inside.ravel()))[:40000]
        i, j = np.unravel_index(pick, (SIDE, SIDE))
        R = 2
        A = np.stack([T[i + a, j + b, c] for a in range(-R, R + 1) for b in range(-R, R + 1) for c in range(3)] + [np.ones(len(i))], -1)
        P = base.terms((j + .5 - SIDE / 2) / (SIDE / 2), (i + .5 - SIDE / 2) / (SIDE / 2), 4)[:, 1:]
        AA = A.T @ A + 1e-2 * np.eye(A.shape[1])
        knots, val, off = np.linspace(0, 1, 18), np.zeros((3, 18)), []
        for p in range(3):
            x, y = self.pl(j + 0.5, i + 0.5, p)
            v = ndi.map_coordinates(self.v[:, :, p], [y, x], order=1)
            now = base.decode_srgb(v) if self.curve is None else np.interp(v, self.curve[0], self.curve[1][p])
            g = self.lightness(j + 0.5, i + 0.5)[:, p]
            lo, hi = np.percentile(v, [0.3, 99.7])
            kn = np.linspace(lo, hi, 12)
            idx = np.clip(np.searchsorted(kn, v) - 1, 0, 10)
            fr = np.clip((v - kn[idx]) / (kn[idx + 1] - kn[idx]), -0.5, 1.5)
            B = np.zeros((len(v), 12))
            B[np.arange(len(v)), idx], B[np.arange(len(v)), idx + 1] = 1 - fr, fr
            size = now.std()
            for _ in range(12):
                D = B / g[:, None]
                AD = A.T @ D
                left = D.T @ D - AD.T @ np.linalg.solve(AA, AD)
                mean = D.mean(0)
                all_ = D.T @ D - len(D) * np.outer(mean, mean)
                S = np.diff(np.eye(12), 2, axis=0)                     # a curve, not a zigzag
                q = eigh(left + 1e-3 * np.trace(all_) / 12 * S.T @ S, all_ + 1e-6 * np.trace(all_) * np.eye(12), subset_by_index=[0, 0])[1][:, 0]
                q = q * np.sign(np.corrcoef(B @ q, now)[0, 1])
                light = D @ q
                fit = A @ np.linalg.solve(AA, A.T @ light)
                rel = np.stack([fit * P[:, k] for k in range(P.shape[1])], -1)
                C = np.concatenate([rel, A], 1)                        # a smooth change of the light that the levels do not explain
                d = np.linalg.solve(C.T @ C + 1e-2 * np.eye(C.shape[1]), C.T @ (light - fit))[:P.shape[1]]
                g = g * np.exp(np.clip(P @ d, -.5, .5))
                if np.abs(P @ d).max() < .003:
                    break
            off.append(float(np.std(light - fit) / np.std(light)))
            q = np.maximum.accumulate(q * size / (B @ q).std())
            up, dn = (q[-1] - q[-2]) / (kn[1] - kn[0]), (q[1] - q[0]) / (kn[1] - kn[0])
            val[p] = np.where(knots < lo, q[0] + (knots - lo) * dn, np.where(knots > hi, q[-1] + (knots - hi) * up, np.interp(knots, kn, q)))
        fine = np.linspace(0, 1, 257)
        self.curve = (fine, np.maximum(np.stack([PchipInterpolator(knots, val[p])(fine) for p in range(3)]), 1e-4))
        self.say(f'tone curve: what the levels do not explain {np.round(off, 3).tolist()} of how much the light varies')
        self.level_out()


base.find_frames, base.Reader = find_frames, Reader
read_several = base.read_several
if __name__ == '__main__':
    out = sys.argv.pop() if len(sys.argv) > 2 and os.path.splitext(sys.argv[-1])[1].lower() not in ('.heic', '.heif', '.jpg', '.jpeg', '.png', '.dng') else None
    data, facts = Reader(sys.argv[1], log=print).read() if len(sys.argv) == 2 else read_several(sys.argv[1:], log=print)
    print(facts)
    if data is None:
        sys.exit('not read')
    print(f'read {len(data)} bytes, SHA-256 matches')
    if out:
        open(out, 'wb').write(data)
