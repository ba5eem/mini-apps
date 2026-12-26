"""Where every cell of the code lies in the photo, found with the known cells alone, before anything is guessed.  A step of read.py.

  search   the picture is cut into patches.  In each the known cells are looked for up to four cells to every side of where the four sides
           of the code say they are, and then once more up to one cell from there.  What the patches found is put into the map in two ways:
             smooth   through one surface for the whole picture, as a lens bends it.  Patches that disagree with the rest count for little.
             net      straight onto a net of points over the picture, held a little smooth, so that it may have any shape: a ripple.
  follow   if the reader looks slightly to one side, what it gets wrong goes with the slope of the picture there.  So the slip is solved
           for, as smooth surfaces of order 4, 6, 7 and 8.  This only works from less than about half a cell away.
  net      what is left over is followed the same way on the net.  Done again after each round of guesses, and pulled by the known cells
           only, which a wrong place cannot fool.

The guard.  A finer map always fits the cells better that made it.  So a step is judged by known cells that had no part in it: not in moving
the map, and not in learning the levels.  The cells are in four parts.  For each part the step is made once more without it, and that part
says how much is left over.  For the smooth surfaces the whole surface is fitted anew without the part, so that what the part had taught
earlier is forgotten.  The finer map is kept only if the four parts together say that it is better.
"""
import numpy as np
from scipy import ndimage as ndi
import frame
import read as base                                                    # ../final/read.py: read.py here puts it under this name
from cellcode import SIDE

NET = 15                                                               # points of the net, each way
FOLDS = 4
LOOSE = .001, .003, .01, .03, .1, .3
find_plain = frame.find_frames


def across_net(u):
    """Where a place on the picture lies on the net.  The outermost points lie outside the picture."""
    return 1 + np.clip(u / SIDE, -.02, 1.02) * (NET - 3)


def hat(u):
    """For each place the weights of the net's points along one side: (n, NET).  Cubic B-splines."""
    t = np.abs(across_net(u)[:, None] - np.arange(NET))
    return np.where(t < 1, 2 / 3 - t * t + t ** 3 / 2, np.where(t < 2, (2 - t) ** 3 / 6, 0))


def on_net(u, v):
    """The same for places on the picture: (n, NET NET)."""
    return (hat(v)[:, :, None] * hat(u)[:, None, :]).reshape(len(u), -1)


def rough():
    """How bent a net is: the sum of the squares of its second differences, as a matrix."""
    D, one = np.diff(np.eye(NET), 2, axis=0), np.eye(NET)
    d = np.diff(one, axis=0)
    return np.kron(D.T @ D, one) + np.kron(one, D.T @ D) + 2 * np.kron(d.T @ d, d.T @ d)


ROUGH = rough()


class Places(frame.Places):
    """../final/frame.py's map, and a net on top that all three colours share."""
    net = None

    def __call__(self, u, v, p):
        if self.net is None:
            return super().__call__(u, v, p)
        t = frame.terms((u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2), self.order)
        at = [across_net(v), across_net(u)]
        du, dv = (ndi.map_coordinates(n, at, order=3, prefilter=False, mode='constant') for n in self.net)
        return self.coarse(u + t @ self.coef[p, 0] + du, v + t @ self.coef[p, 1] + dv)

    def copy(self, net=None):
        """net: more to lay on the net."""
        new = Places(self.Hinv, self.k1, self.centre, self.half)
        new.order, new.coef = self.order, self.coef.copy()
        new.net = self.net if net is None else net if self.net is None else self.net + net
        return new

    def smooth(self, c, order):
        """The same with a surface more, c: (2, terms of this order)."""
        new = self.copy()
        new.set(max(order, self.order))
        now = [(i, j) for i in range(new.order + 1) for j in range(new.order + 1 - i)]
        for a, k in enumerate((i, j) for i in range(order + 1) for j in range(order + 1 - i)):
            new.coef[:, :, now.index(k)] += c[:, a]
        return new

    def moved(self, x, y):
        """The same for a photo that has been cut out of this one, from x and y on."""
        new = self.copy()
        new.centre = self.centre[0] - x, self.centre[1] - y
        return new


frame.Places = Places


def find_frames(img):
    """../final/frame.py's, which throws away four sides that a plain bend does not fit to 0.3 cells.  If that leaves nothing, up to 1.2 will do."""
    found = find_plain(img)
    if found:
        return found
    real = frame.sides

    def looser(*a):
        s = real(*a)
        return s and (s[0], s[1], s[2] / 4)
    frame.sides = looser
    try:
        return [(pl, m, 4 * fit) for pl, m, fit in find_plain(img)]
    finally:
        frame.sides = real


class Known:
    """The known cells of one photo, and maps made with them."""

    def __init__(self, reader, lay):
        self.rd, self.lay, self.img = reader, lay, reader.img
        i, j = np.nonzero(lay.known)
        self.i, self.j, self.u, self.v = i, j, j + .5, i + .5
        self.t = np.stack([lay.level[c][lay.known_sym[:, :, c][i, j]] for c in range(3)], -1)
        self.part = np.random.default_rng(8).integers(0, FOLDS, len(i))
        self.a, self.b, self.B = (self.u - SIDE / 2) / (SIDE / 2), (self.v - SIDE / 2) / (SIDE / 2), on_net(self.u, self.v)
        self.seen = [None]
        self.more = None                                                # guesses at other cells, once there are any: they teach the levels too

    def say(self, s):
        self.rd.say(s)

    def guesses(self, T, sure):
        k = np.random.default_rng(5).permutation(np.flatnonzero(((sure > 0) & ~self.lay.known).ravel()))[:16000]
        i, j = np.unravel_index(k, (SIDE, SIDE))
        self.more = j + .5, i + .5, T[i, j], sure[i, j]

    # ---------------------------------------------------------------------------------------- is a map better?

    def teach(self, X, X2, who):
        """A fit from the photo round a cell to its levels, taught by these known cells, and by the guesses if there are any."""
        if self.more is None:
            return base.solve(X[who], self.t[who], lam=1e-2)
        t2, w2 = self.more[2:]
        return base.solve(np.concatenate([X[who], X2]), np.concatenate([self.t[who], t2]), np.concatenate([np.ones(who.sum()), w2]), lam=1e-3)

    def looks(self, pl, slopes=False):
        """The photo round the known cells, round the guessed ones, and how it changes round the known ones when all moves a little.  The last ones are kept."""
        if self.seen[0] is not pl:
            self.seen = [pl, base.around(self.img, pl, self.u, self.v), None if self.more is None else base.around(self.img, pl, *self.more[:2]), None]
        if slopes and self.seen[3] is None:
            self.seen[3] = base.around(self.img, pl, self.u, self.v, slope=0.12)
        return self.seen[1:]

    def left_out(self, maps):
        """What each known cell leaves over on the map that it had no part in: maps[h] was made without part h."""
        out = np.empty(len(self.u))
        for h in range(FOLDS):
            q = self.part == h
            X, X2, _ = self.looks(maps[h])
            out[q] = self.size(self.t[q] - base.use(self.teach(X, X2, ~q), X[q]))
        return out

    def size(self, left):
        return ((left / self.t.std(0)) ** 2).mean(1)                    # in shares of how much the levels vary

    def better(self, what, old, new, sigmas=3.0):
        """old, new: what left_out() says."""
        gain, doubt = (old - new).mean(), (old - new).std() / np.sqrt(len(old)) + 1e-12
        self.say(f'    {what}: the cells held back leave over {old.mean():.4f} before, {new.mean():.4f} after ({gain / doubt:+.1f} sigma): {"kept" if gain > sigmas * doubt else "not kept"}')
        return gain > sigmas * doubt

    # ---------------------------------------------------------------------------------------- the whole of it

    def alone(self, pl):
        """The map from the known cells alone, starting from the four sides."""
        start = [pl] * (FOLDS + 1)
        best, left = start, self.left_out(start)
        for way in ('smooth', 'net'):
            maps = start
            for far, step, order, loose in ((4.0, .5, 4, 1.0), (1.0, .25, 6, .5)):
                see = [self.see(pl, far, step) for pl in maps] if maps is not start else [self.see(pl, far, step)] * len(maps)
                maps = [self.search(pl, self.part != h, see[h], far, step, order, loose, way) for h, pl in enumerate(maps)]
            new = self.left_out(maps)
            if self.better(f'search, {way}', left, new):
                best, left = maps, new
        # from here on only the map of all cells is moved.  Where the four others had another net, that is kept in mind
        now = best[-1]
        apart = None if now.net is None else [self.B @ (pl.net - now.net).reshape(2, -1).T for pl in best[:FOLDS]]
        plainer, best = self.plainer(now, 4), now
        for order in (4, 6, 7, 8):
            if order == 4 and plainer is None:                              # what the search found bends more than that
                continue
            tried = self.follow(plainer if order == 4 else now if order == 6 else tried, order)
            new = self.surfaces_without(tried, order, apart)
            if self.better(f'order {order}', left, new):
                best, left = tried, new
        return self.follow_net(best)

    def plainer(self, pl, order):
        """The surface of this order that is nearest to the map's own, if it is near."""
        if pl.order <= order:
            return pl
        t = lambda n: frame.terms(self.a, self.b, n)
        P, more = t(order), t(pl.order)
        c = np.linalg.lstsq(P, np.concatenate(more @ pl.coef.transpose(0, 2, 1), 1), rcond=None)[0]
        new = pl.copy()
        new.set(order)
        new.coef = c.T.reshape(3, 2, -1)
        off = np.sqrt(np.square(more @ pl.coef.transpose(0, 2, 1) - P @ new.coef.transpose(0, 2, 1)).sum(-1).mean())
        self.say(f'a surface of order {order} misses what the search found by {off:.3f} cells')
        return new if off < .15 else None

    def again(self, pl, T, sure):
        """The net once more, now that there are guesses."""
        self.img, self.seen = self.rd.img, [None]
        self.guesses(T, sure)
        new = self.follow_net(pl)
        self.seen = [None]
        return new

    # ---------------------------------------------------------------------------------------- follow

    def slopes(self, pl, who):
        """With levels learnt from these cells: what each known cell leaves over (cells, levels), and how that changes when each colour of the
        photo is looked at a little further across or down (cells, levels, colours, 2)."""
        X, X2, g = self.looks(pl, True)
        f = self.teach(X, X2, who)
        W = f[0].reshape(3, -1, 3)
        return self.t - base.use(f, X), np.stack([np.einsum('npk,pkc->ncp', z, W, optimize=True) for z in g], -1)

    def surface(self, res, G, who, order):
        """The smooth surfaces for each colour of the photo that take away most of it: (3, 2, terms).  As in ../final/read.py's settle()."""
        P = frame.terms(self.a, self.b, order)[who]
        n = P.shape[1]
        AA, Ab, ii = np.zeros((6 * n, 6 * n)), np.zeros(6 * n), np.arange(n)
        for c in range(3):
            A = np.concatenate([G[who, c, p, q][:, None] * P for p in range(3) for q in range(2)], 1)
            var = np.mean(res[who, c] ** 2)
            AA += A.T @ A / var
            Ab += A.T @ res[who, c] / var
        AA[np.diag_indices(6 * n)] += 1 / 0.3 ** 2
        for q in range(2):                                                 # the same for all colours is likelier than each its own
            for p1 in range(3):
                for p2 in range(3):
                    AA[(2 * p1 + q) * n + ii, (2 * p2 + q) * n + ii] += ((1.0 if p1 == p2 else 0.0) - 1 / 3) / 0.05 ** 2
        return np.linalg.solve(AA, Ab).reshape(3, 2, n)

    def follow(self, pl, order, rounds=6):
        pl, all_ = pl.copy(), np.ones(len(self.u), bool)
        pl.set(max(order, pl.order))
        P = frame.terms(self.a, self.b, pl.order)
        for r in range(rounds):
            d = self.surface(*self.slopes(pl, all_), all_, pl.order)
            pl = pl.copy()
            pl.coef += d
            e = P @ d.reshape(6, -1).T
            moved = float(np.sqrt(np.mean((e - e.mean(0)) ** 2)))
            if moved < .003:
                break
        self.say(f'places, order {pl.order}: {r + 1} times, moved {moved:.4f} cells at last')
        return pl

    def surfaces_without(self, pl, order, apart=None):
        """What each part leaves over when the surface is fitted without it."""
        out, P = np.empty(len(self.u)), frame.terms(self.a, self.b, pl.order)
        for h in range(FOLDS):
            q = self.part == h
            res, G = self.slopes(pl, ~q)
            if apart is not None:
                res = res - np.einsum('ncpk,nk->nc', G, apart[h])
            d = self.surface(res, G, ~q, pl.order)
            out[q] = self.size(res[q] - np.einsum('ncpk,pkm,nm->nc', G[q], d, P[q], optimize=True))
        return out

    # ---------------------------------------------------------------------------------------- search

    def see(self, pl, far, step):
        """The photo at the known cells and at places up to `far` cells round them: (down, across, cells, colours)."""
        o = np.arange(-far, far + 1e-6, step)
        out = np.empty((len(o), len(o), len(self.u), 3), np.float32)
        for a, dv in enumerate(o):
            for b, du in enumerate(o):
                for p in range(3):
                    x, y = pl(self.u + du, self.v + dv, p)
                    out[a, b, :, p] = ndi.map_coordinates(self.img[:, :, p], [y, x], order=1, mode='nearest')
        return out

    def search(self, pl, who, see, far, step, order, loose, way, blocks=15, wide=17):
        """How far each patch is off, and a map that puts it right."""
        o, u, v, t = np.arange(-far, far + 1e-6, step), self.u, self.v, self.t
        mid = (np.arange(blocks) + .5) * SIDE / blocks
        at, moved, trust = [], [], []
        for mv in mid:
            for mu in mid:
                w = np.clip(1 - np.abs(u - mu) / (1.5 * wide), 0, None) * np.clip(1 - np.abs(v - mv) / (1.5 * wide), 0, None) * who
                k = np.flatnonzero(w > 0)
                w = (w[k] / w[k].sum()).astype(np.float32)
                s = see[:, :, k]
                s = s - np.einsum('abkp,k->abp', s, w)[:, :, None]
                q = (t[k] - w @ t[k]).astype(np.float32)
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
        w = np.clip(trust - 1, 0, 3) + 1e-3
        if way == 'net':
            P, hold, soft = on_net(*at.T), (step / 4) ** 2 / loose ** 2 * ROUGH + 1e-6 * np.eye(NET * NET), .3      # a patch is good to about a quarter of a step
        else:
            P, hold, soft = frame.terms((at[:, 0] - SIDE / 2) / (SIDE / 2), (at[:, 1] - SIDE / 2) / (SIDE / 2), order), 1e-3, .15
            hold = hold * np.eye(P.shape[1])
        keep = w.copy()
        for _ in range(30):                                                # patches far from what the others say count for little
            c = np.linalg.solve(P.T @ (P * keep[:, None]) + hold, P.T @ (keep[:, None] * moved))
            off = np.hypot(*(moved - P @ c).T)
            keep = w / (1 + (off / soft) ** 2) ** 2
        if who.all():
            self.say(f'search, up to {far} cells, {way}: patches moved by {np.sqrt((moved ** 2).sum(1).mean()):.2f} cells, {(off < .3).mean():.2f} of them agree with the {way if way == "net" else f"surface of order {order}"} to {np.median(off):.3f}')
        return pl.copy(c.T.reshape(2, NET, NET)) if way == 'net' else pl.smooth(c.T, order)

    # ---------------------------------------------------------------------------------------- net

    def follow_net(self, pl, rounds=4):
        for r in range(rounds):
            old, new, gains = np.empty(len(self.u)), np.empty(len(self.u)), np.zeros(len(LOOSE))
            parts = []
            for h in range(FOLDS):
                q = self.part == h
                parts.append((q, *self.slopes(pl, ~q)))
                parts[-1] += self.sums(*parts[-1][1:], ~q)
            for k, loose in enumerate(LOOSE):                               # how loose the net may be the parts decide, each about the net made without it
                for q, res, G, AA, Ab in parts:
                    gains[k] += (self.size(res[q]) - self.size(res[q] - self.shifted(G[q], self.B[q], self.net(AA, Ab, loose)))).sum()
            loose = LOOSE[int(np.argmax(gains))]
            for q, res, G, AA, Ab in parts:
                old[q], new[q] = self.size(res[q]), self.size(res[q] - self.shifted(G[q], self.B[q], self.net(AA, Ab, loose)))
            all_ = np.ones(len(self.u), bool)
            d = self.net(*self.sums(*self.slopes(pl, all_), all_), loose)
            moved = np.sqrt(((self.B @ d.reshape(2, -1).T) ** 2).sum(1).mean())
            if not self.better(f'net, loose {loose}, moved {moved:.4f} cells', old, new):
                break
            pl = pl.copy(d)
            if moved < .004:
                break
        return pl

    def shifted(self, G, B, d):
        """What the net takes away at some cells."""
        return np.einsum('ncpk,nk->nc', G, B @ d.reshape(2, -1).T)

    def sums(self, res, G, who):
        G, B, AA, Ab = G[who].sum(2).astype(np.float32), self.B[who].astype(np.float32), 0, 0
        for c in range(3):                                                  # all colours of the photo move together
            A, var = np.concatenate([G[:, c, :1] * B, G[:, c, 1:] * B], 1), np.mean(res[who, c] ** 2)
            AA, Ab = AA + (A.T @ A).astype(float) / var, Ab + A.T @ res[who, c] / var
        return AA, Ab

    def net(self, AA, Ab, loose):
        """loose, in cells: how much the net may bend from point to point."""
        K = np.kron(np.eye(2), ROUGH) / loose ** 2 + 1e-3 * np.eye(2 * NET * NET)
        return np.linalg.solve(AA + K, Ab).reshape(2, NET, NET)
