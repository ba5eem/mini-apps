#!/usr/bin/env python3
"""The close-up reader ../nearer/read.py for photos that the phone has not straightened quite evenly.

    python3 read.py photo [photo ...] [out.bin]

../nearer/read.py works out where the cells are from the four sides of the code, mends that with the known cells as far as a surface of
order 4 can bend, and then makes its first guesses.  A lens's leftover bend needs order 5 or more.  So the first guesses were made with the
map a third of a cell off in a ring round the middle and a whole cell off in the corners, and the steps after that, which learn from the
guesses, found them in good agreement with the wrong places.  README.md has the measurements.  Here the map is finished with the known
cells alone, before anything is guessed:

  search   the picture is cut into patches, and in each the known cells are looked for up to four cells to every side of where they
           should be.  A smooth surface is laid through what was found, and patches that disagree with the rest count for little.
           Following a slope, as the next two do, only works from less than about half a cell away.
  follow   the old way of following the slope of the picture, but with the known cells alone up to surfaces of order 8.
  net      what is left over is solved for on a net of points over the picture, held smooth, so that it may have any shape.  Done
           again after each of the two rounds of guesses, and pulled by the known cells only, which a wrong place cannot fool.

The search, the orders above 6 and every step of the net are kept only if known cells that had no part in fitting the levels say it is better.
They did help to move the map, so the guard is weak: it has never said no yet (check/gate.py).
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np                                                    # noqa: E402
from scipy import ndimage as ndi                                      # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
_spec = importlib.util.spec_from_file_location('near_read', os.path.join(HERE, '..', 'nearer', 'read.py'))
near = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(near)
base, SIDE = near.base, near.SIDE
NET = 15                                                               # points of the net, each way
FOLDS = 4
TOP = 8                                                                # the highest order of the smooth surfaces


def across_net(u):
    """Where a place on the picture lies on the net.  The outermost points lie outside the picture."""
    return 1 + np.clip(u / SIDE, -.02, 1.02) * (NET - 3)


def hat(u):
    """For each place the weights of the net's points along one side: (n, NET).  Cubic B-splines."""
    t = np.abs(across_net(u)[:, None] - np.arange(NET))
    return np.where(t < 1, 2 / 3 - t * t + t ** 3 / 2, np.where(t < 2, (2 - t) ** 3 / 6, 0))


class Places(base.Places):
    """../focus/read.py's map, and a net on top that all three colours share."""
    net = None

    def __call__(self, u, v, p):
        if self.net is None:
            return super().__call__(u, v, p)
        t = base.terms((u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2), self.order)
        at = [across_net(v), across_net(u)]
        du, dv = (ndi.map_coordinates(n, at, order=3, prefilter=False, mode='constant') for n in self.net)
        return self.coarse(u + t @ self.coef[p, 0] + du, v + t @ self.coef[p, 1] + dv)

    def copy(self):
        new = Places(self.Hinv, self.k1, self.centre, self.half)
        new.order, new.coef = self.order, self.coef.copy()
        new.net = None if self.net is None else self.net.copy()
        return new


base.Places = Places


def find_frames(img):
    """../nearer/front.py's, which throws away four sides that a plain bend does not fit to 0.3 cells.  If that leaves nothing, up to 1.2 will do."""
    found = near.front.find_frames(img)
    if found:
        return found
    real = near.front.sides

    def looser(*a):
        s = real(*a)
        return s and (s[0], s[1], s[2] / 4)
    near.front.sides = looser
    try:
        return [(pl, m, 4 * fit) for pl, m, fit in near.front.find_frames(img)]
    finally:
        near.front.sides = real


def rough():
    """How bent a net is: the sum of the squares of its second differences, as a matrix."""
    D, one = np.diff(np.eye(NET), 2, axis=0), np.eye(NET)
    d = np.diff(one, axis=0)
    return np.kron(D.T @ D, one) + np.kron(one, D.T @ D) + 2 * np.kron(d.T @ d, d.T @ d)


class Reader(near.Reader):
    def settle(self, lay, T, sure, order, rounds, lam=1e-3):
        if order == 2 and self.pl.order < 2:
            self.search(lay)
        moved = super().settle(lay, T, sure, order, rounds, lam)
        if order == 4:
            for more in range(self.pl.order + 1, TOP + 1):
                old = self.pl.copy()
                super().settle(lay, T, sure, more, 4, lam)
                if not self.better(lay, old):
                    break
        if order >= 4:
            self.follow_net(lay, T, sure)
        return moved

    def known_cells(self, lay):
        i, j = np.nonzero(lay.known)
        t = np.stack([lay.level[c][lay.known_sym[:, :, c][i, j]] for c in range(3)], -1)
        part = np.random.default_rng(8).integers(0, FOLDS, len(i))
        return j + .5, i + .5, t, part

    # ---------------------------------------------------------------------------------------- search

    def search(self, lay, far=4.0, step=0.5, blocks=15, wide=17):
        """Look for the known cells patch by patch, up to `far` cells away."""
        old = self.pl.copy()
        u, v, t, _ = self.known_cells(lay)
        for far, step, order in ((far, step, 4), (1.0, .25, 6)):
            o = np.arange(-far, far + 1e-6, step)
            see = np.empty((len(o), len(o), len(u), 3), np.float32)
            for a, dv in enumerate(o):
                for b, du in enumerate(o):
                    for p in range(3):
                        x, y = self.pl(u + du, v + dv, p)
                        see[a, b, :, p] = ndi.map_coordinates(self.img[:, :, p], [y, x], order=1, mode='nearest')
            mid = (np.arange(blocks) + .5) * SIDE / blocks
            at, moved, trust = [], [], []
            for mv in mid:
                for mu in mid:
                    w = np.clip(1 - np.abs(u - mu) / (1.5 * wide), 0, None) * np.clip(1 - np.abs(v - mv) / (1.5 * wide), 0, None)
                    k = np.flatnonzero(w > 0)
                    w = w[k] / w[k].sum()
                    s = see[:, :, k] - np.einsum('abkp,k->abp', see[:, :, k], w)[:, :, None]
                    q = t[k] - w @ t[k]
                    fit = np.einsum('abkp,kp,k->abp', s, q, w) / np.sqrt(np.einsum('abkp,k->abp', s ** 2, w) * (w @ q ** 2) + 1e-12)
                    fit = fit.mean(-1)
                    a, b = np.unravel_index(np.argmax(fit), fit.shape)
                    # how far the best place stands out from all that are not next to it
                    away = np.maximum(abs(np.arange(len(o)) - a)[:, None], abs(np.arange(len(o)) - b)) * step >= min(1.5, far)
                    noise = 1 / np.sqrt(3 / (w ** 2).sum())
                    top = (fit[a, b] - max(fit[away].max(), 0) if away.any() else fit[a, b]) / noise
                    peak = []
                    for z, line in ((b, fit[a]), (a, fit[:, b])):
                        f = 0.0
                        if 0 < z < len(o) - 1:
                            l, m, r = line[z - 1:z + 2]
                            f = np.clip((l - r) / (2 * (l - 2 * m + r) - 1e-9), -.5, .5)
                        peak.append(o[z] + f * step)
                    at.append((mu, mv)); moved.append(peak); trust.append(top)
            at, moved, trust = np.array(at), np.array(moved), np.array(trust)
            P = base.terms((at[:, 0] - SIDE / 2) / (SIDE / 2), (at[:, 1] - SIDE / 2) / (SIDE / 2), order)
            w = np.clip(trust - 1, 0, 3) + 1e-3
            keep = w.copy()
            for _ in range(30):                                          # patches far from what the others say count for little
                c = np.linalg.solve(P.T @ (P * keep[:, None]) + 1e-3 * np.eye(P.shape[1]), P.T @ (keep[:, None] * moved))
                off = np.hypot(*(moved - P @ c).T)
                keep = w / (1 + (off / .15) ** 2) ** 2
            self.pl.set(max(order, self.pl.order))
            self.pl.coef[:, :, :] += self.fill(c.T, order)
            self.say(f'search, up to {far} cells: patches moved by {np.sqrt((moved ** 2).sum(1).mean()):.2f} cells, {(off < .3).mean():.2f} of them agree with a surface of order {order} to {np.median(off):.3f}')
        self.better(lay, old)

    def fill(self, c, order):
        """Coefficients of a surface of this order -> of the map's own order."""
        now = [(i, j) for i in range(self.pl.order + 1) for j in range(self.pl.order + 1 - i)]
        out = np.zeros((2, len(now)))
        for a, k in enumerate((i, j) for i in range(order + 1) for j in range(order + 1 - i)):
            out[:, now.index(k)] = c[:, a]
        return out

    # ---------------------------------------------------------------------------------------- is a map better?

    def fits(self, lay, pl, T=None, sure=None):
        """For each part of the known cells a fit that it did not teach.  The guesses at the other cells teach too, once there are any."""
        u, v, t, part = self.known_cells(lay)
        X, w = base.around(self.img, pl, u, v), np.ones(len(u))
        if T is not None and ((sure > 0) & ~lay.known).any():
            k = np.random.default_rng(5).permutation(np.flatnonzero(((sure > 0) & ~lay.known).ravel()))[:16000]
            i, j = np.unravel_index(k, (SIDE, SIDE))
            X2, t2, w2 = base.around(self.img, pl, j + .5, i + .5), T[i, j], sure[i, j]
            some = [(np.concatenate([X[part != h], X2]), np.concatenate([t[part != h], t2]), np.concatenate([w[part != h], w2])) for h in range(FOLDS)]
            return X, [base.solve(*a, lam=1e-3) for a in some]
        return X, [base.solve(X[part != h], t[part != h], lam=1e-2) for h in range(FOLDS)]

    def left_over(self, lay, pl, T=None, sure=None):
        """What a fit leaves of each known cell that did not teach it: (n, 3), in shares of how much the levels vary."""
        u, v, t, part = self.known_cells(lay)
        X, f = self.fits(lay, pl, T, sure)
        out = np.empty_like(t)
        for h in range(FOLDS):
            out[part == h] = t[part == h] - base.use(f[h], X[part == h])
        return out / t.std(0)

    def better(self, lay, old, T=None, sure=None, sigmas=1.0):
        """Is the map better than `old`?  If not, `old` is put back."""
        a, b = ((self.left_over(lay, pl, T, sure) ** 2).mean(1) for pl in (old, self.pl))
        gain, doubt = (a - b).mean(), (a - b).std() / np.sqrt(len(a)) + 1e-12
        good = gain > sigmas * doubt
        self.say(f'    known cells left over: {a.mean():.4f} before, {b.mean():.4f} now ({gain / doubt:+.1f} sigma): {"kept" if good else "put back"}')
        if not good:
            self.pl = old
        return good

    # ---------------------------------------------------------------------------------------- net

    def follow_net(self, lay, T, sure, rounds=4):
        R = rough()
        for r in range(rounds):
            old = self.pl.copy()
            u, v, t, part = self.known_cells(lay)
            X, fits = self.fits(lay, self.pl, T, sure)
            gu, gv = base.around(self.img, self.pl, u, v, slope=0.12)
            B = (hat(v)[:, :, None] * hat(u)[:, None, :]).reshape(len(u), -1)
            res, G = np.empty_like(t), np.empty((len(u), 3, 2))
            for h in range(FOLDS):
                q, f = part == h, fits[h]
                res[q] = t[q] - base.use(f, X[q])
                W = f[0].astype(np.float32)
                G[q, :, 0], G[q, :, 1] = gu.reshape(len(u), -1)[q] @ W, gv.reshape(len(u), -1)[q] @ W
            var = np.mean(res ** 2, 0)
            AA, Ab = [], []
            for h in range(FOLDS):
                q, a, b = part == h, 0, 0
                for c in range(3):
                    A = np.concatenate([G[q, c, :1] * B[q], G[q, c, 1:] * B[q]], 1)
                    a, b = a + A.T @ A / var[c], b + A.T @ res[q, c] / var[c]
                AA.append(a); Ab.append(b)
            best = (0.0, None)
            for loose in (.001, .003, .01, .03, .1):                       # cells: how much the net may bend from point to point
                K, gain = np.kron(np.eye(2), R) / loose ** 2 + 1e-3 * np.eye(2 * NET * NET), 0
                for h in range(FOLDS):
                    d = np.linalg.solve(sum(AA) - AA[h] + K, sum(Ab) - Ab[h])
                    gain += 2 * d @ Ab[h] - d @ AA[h] @ d                   # how much less the cells left out would leave over
                best = max(best, (gain, loose), key=lambda z: z[0])
            if best[1] is None or best[0] < 4:
                self.say(f'net: nothing to gain ({best[0]:.0f})')
                return
            K = np.kron(np.eye(2), R) / best[1] ** 2 + 1e-3 * np.eye(2 * NET * NET)
            d = np.linalg.solve(sum(AA) + K, sum(Ab)).reshape(2, NET, NET)
            self.pl.net = d if self.pl.net is None else self.pl.net + d
            moved = np.sqrt(((B @ d.reshape(2, -1).T) ** 2).sum(1).mean())
            self.say(f'net, loose {best[1]}: moved {moved:.4f} cells')
            if not self.better(lay, old, T, sure) or moved < .004:
                return


base.Reader, base.find_frames = Reader, find_frames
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
