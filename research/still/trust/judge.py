"""How far each pixel and each answer is to be trusted, place by place, and what the known cells say is wrong with the answers.  A part of read.py.

It changes ../reader/lean.py's (and so ../final/pixels.py's) step on single pixels in these places:

  noise   how far off a pixel is went by how bright it should be, one curve for the whole picture.  But seen from 5 cm the corners are darker, the phone and
          the reader brighten them, and their noise with them.  Now it goes by brightness and by place: a map of 12 x 12 for every photo, colour and class
          of pixels.  The hundred thousand pixels that are looked at for it are enough for that.
  band    neighbouring pixels are off together (missing colours filled in, noise reduction, saving with loss).  What counts for a cell is the noise that
          is as coarse as a cell, and there is several times as much of that as the single pixels show.  The held back known cells show how much: their
          answers are off by more than they should be.  That goes back into the noise of the pixels at the next look, as a smooth surface of seven terms.
  mix     the three colours of a pixel are off together too, because the phone mixes them.  That is taken apart before the pixels are added up.
  learn   the weights are learnt from four times as many pixels.
  mend    the weights are learnt from guesses, and come out a little wrong: a neighbour is not quite taken away in the corners, and too much of it in the
          middle.  A straight-line fit from the guesses round a cell to what its answer lacks puts that right, taught by the known cells alone; none helps to answer
          itself.  ../focus/field.py has the same idea with 400 numbers.  Here the 24 neighbours count only by how far off they are, and by how far
          the cell is from the middle: 35 numbers, for which 2,150 cells are plenty.  Then the answers are spread or pulled together, by the seven terms,
          until they are as far apart as the levels are.
  tune    how far the answers are to be trusted, by the same seven terms.
  each    (since the check, check/results.txt part 10) the band belongs to a photo.  A photo from near and one from 20 cm read together are two kinds: the near
          one is judged the new way and the far one the old way.  The band was found from the answers of both together and put into the pixels of the near
          one alone.  But the far photo's own answers are off by more than its pixels let expect too (on pair 4053 by 1.2 to 6 times), and nothing was put
          into its pixels.  So the cells kept finding the answers off, the near photo's band was raised again at every look, and the near photo was counted
          out: on 4053 its own answers were then 2 to 10 times better than its pixels were given credit for.  Three pairs were lost by that.  Now, in a
          set of both kinds, every photo's sums are added up by themselves first, all cells are judged once from them alone, and what the held back known
          cells then find is that photo's own band.  It goes into that photo's pixels, into the old sums too.  A band for the near photo alone, the far one
          left as it is, was tried and is worse than no band (results.txt part 9).  A set of one kind keeps one band for all its photos, as before.

All that is for photos from near, 5.2 camera pixels to a cell or more, and for raw ones.  An ordinary photo from further away is judged as in ../reader/ (but
for its own band, when it is read together with photos of the other kind): its
corners are hardly darker, and on the one that was looked into each of these steps cost a little, mix the most (results.txt, 3541).  The likely reason for mix, not
tested: colour is saved at half the sharpness, so how the colours of a single pixel go together says little about noise as coarse as a cell.

OFF="mend band" in the environment leaves some of them out, to see what each is good for.
"""
import copy, os, sys
import numpy as np
from scipy import ndimage as ndi
import pixels
from cellcode import SIDE

lean = sys.modules['lean']
OFF = os.environ.get('OFF', '').split()
I, J, N = pixels.I, pixels.J, pixels.N
BLOCKS = 12                                                           # the map of the noise, each way
FEW = 20                                                              # a block counts as if so many pixels more had been as noisy as the rest
LEARN = 320000                                                        # pixels to learn the weights from, all classes of a photo together
PLACES = [187 * SIDE + 187, 2 * SIDE + 2, 2 * SIDE + 372, 372 * SIDE + 2, 372 * SIDE + 372]      # the middle and the four corners, for the notes


def bent(u, v):
    """The seven terms by which something may change over the picture: even, a tilt, softer or darker away from the middle, more so one way."""
    a, b = (u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2)
    r2 = a * a + b * b - .67
    return np.stack([np.ones_like(a), a, b, r2, a * a - b * b, a * b, r2 * r2 - .18], -1)


FLAT = bent(J + .5, I + .5)


def spot(grid, u, v):
    """A map of the picture read off at places, straight lines between."""
    n = len(grid)
    return ndi.map_coordinates(grid, [np.clip(v, 0, SIDE) / SIDE * n - .5, np.clip(u, 0, SIDE) / SIDE * n - .5], order=1, mode='nearest')


def strength(q, P, hold=8.0):
    """q: how far off each answer was, squared, against what was expected -> how many times more than expected it is, as the logarithm of a surface, P @ this: the
    likeliest one if the answers are off by chance.  hold: as if so many answers more had been off as much as the average, everywhere."""
    w, K = np.zeros(P.shape[1]), np.r_[0, np.full(P.shape[1] - 1, hold)]
    w[0] = np.log(max(q.mean(), 1e-3))
    for _ in range(12):
        m = q * np.exp(-P @ w)
        d = np.linalg.solve((P * m[:, None]).T @ P / 2 + np.diag(K + 1e-3), P.T @ (m - 1) / 2 - K * w)
        w += np.clip(d, -1, 1)
        if np.abs(d).max() < 1e-3:
            break
    return w


def far(shot):
    """An ordinary photo with fewer than 5.2 camera pixels to a cell: pixels.py keeps the four places in a 2 x 2 block apart there."""
    return not shot.raw and len(shot.parts) > 1


class Shot(lean.Shot):
    band = None                                                         # set by Joint: (terms, colours)
    alone = None                                                        # set by Joint: what is to be asked of this photo's own sums

    def noise(self, X, E, many=100000, chunk=15000):
        if far(self):
            return super().noise(X, E, many, chunk)
        off, V = [], self.src.V
        r = np.arange(-(V // 2), V // 2 + 1)
        around = (r[:, None] * self.src.across + r).ravel()
        for p in self.parts:
            picked, C = np.sort(self.rng.permutation(len(p['home']))[:many]), p['many']
            puts, bad = np.empty((len(picked), C)), np.empty((len(picked), C))
            for s in range(0, len(picked), chunk):
                at = picked[s:s + chunk]
                H, rest = self.weights(p, at, p['W'])
                near = p['seat'][at][:, None] + around
                x, e = (a[near].reshape(len(at), -1) for a in (X, E))
                for c, h in enumerate(H):
                    puts[s:s + chunk, c] = np.einsum('na,na->n', h, x) + rest[:, c]
                    bad[s:s + chunk, c] = p['Y'][at, c] - puts[s:s + chunk, c] - np.einsum('na,na->n', h, e)
            u, v = p['u'][picked], p['v'][picked]
            n = BLOCKS if np.ptp(u) > SIDE / 2 and 'noise' not in OFF else 1                     # not for the small patch in the middle
            block = np.clip((v / SIDE * n).astype(int), 0, n - 1) * n + np.clip((u / SIDE * n).astype(int), 0, n - 1)
            count = np.bincount(block, minlength=n * n) + FEW
            p['seen'], p['where'] = [], []
            for put, o in zip(puts.T, bad.T ** 2):
                off.append((len(picked) / len(self.parts), np.log(o.mean())))
                g = put if C == 1 else p['Y'][picked, :3] @ pixels.LIGHT          # how bright it should be, or is
                b = np.clip(np.searchsorted(np.quantile(g, np.linspace(0, 1, 9)), g) - 1, 0, 7)
                many_b = np.bincount(b, minlength=8)
                mid, f, grid = np.bincount(b, g, 8) / many_b, np.full(8, o.mean()), np.ones((n, n))
                for _ in range(1 if n == 1 else 4):                                          # by brightness with the places given, and the other way round
                    there = spot(grid, u, v)
                    q = np.minimum(o / there, 12 * np.interp(g, mid, f))
                    f = np.maximum(np.bincount(b, q, 8) / many_b, .05 * q.mean())
                    if n > 1:
                        q = np.minimum(o / (np.interp(g, mid, f) * there), 12)
                        grid = grid * ((np.bincount(block, q, n * n) + FEW) / count).reshape(n, n)
                        grid /= grid.mean()
                p['seen'].append((mid, f))
                p['where'].append(grid.astype(np.float32))
            if C == 3 and 'mix' not in OFF:
                r = np.stack([np.clip(bad[:, c] / np.sqrt(self.var(p, picked, c)), -3.5, 3.5) for c in range(3)], 1)
                R = r.T @ r
                p['mix'] = np.linalg.inv(np.linalg.cholesky(R / np.sqrt(np.outer(np.diag(R), np.diag(R))))).astype(np.float32)
        return sum(a * b for a, b in off) / sum(a for a, _ in off) / 2

    def var(self, p, at, c, put=None):
        """How far off each of these pixels may be, squared."""
        va = np.interp(p['Y'][at, :3] @ pixels.LIGHT if put is None else put, *p['seen'][c])
        if 'where' in p and len(p['where'][c]) > 1:                     # a far photo has no map of its noise
            va = va * spot(p['where'][c], p['u'][at], p['v'][at])
        if self.band is not None:
            colour = c if p['many'] == 3 else next(k for k, q in enumerate(self.parts) if q is p)
            va = va * np.exp(bent(p['u'][at], p['v'][at]) @ self.band[:, colour])
        return va

    def gather(self, G, z, chunk=15000):
        if self.alone is None:
            return self.add_up(G, z, chunk)
        own, z_own = np.zeros_like(G), np.zeros_like(z)                 # this photo's sums by themselves first
        self.add_up(own, z_own, chunk)
        self.alone(self, own, z_own)
        G += own
        z += z_own

    def add_up(self, G, z, chunk):
        if far(self) and self.band is None:
            return super().gather(G, z, chunk)
        src = self.src
        for p in self.parts:
            n, C = len(p['home']), p['many']
            for s in range(0, n, chunk):
                at = np.arange(s, min(n, s + chunk))
                home = p['home'][at]
                H, rest = self.weights(p, at, p['W'])
                h, w, y = H if src.grid is None else np.empty((C, len(at), 75), np.float32), np.empty((C, len(at)), np.float32), np.empty((C, len(at)), np.float32)
                for c in range(C):
                    if src.grid is None:
                        less, more, put = 0, 0, np.einsum('na,na->n', H[c], src.X[home[:, None] + pixels.OFFS].reshape(len(at), 75)) if C == 1 else 0
                    else:
                        h[c], put, less, more = src.through(home, p['seat'][at], H[c])
                    va = self.var(p, at, c, put + rest[:, c] if C == 1 else None) + more
                    p['var'][at, c] = va
                    w[c], y[c] = 1 / va, p['Y'][at, c] - rest[:, c] - less
                if 'mix' in p:
                    sd, M, h0, y0 = np.sqrt(w), p['mix'], h, y
                    h, y, w = np.zeros_like(h), np.zeros_like(y), np.ones_like(w)
                    for a in range(3):
                        for b in range(a + 1):
                            h[a] += (M[a, b] * sd[b])[:, None] * h0[b]
                            y[a] += M[a, b] * sd[b] * y0[b]
                pixels.gather(home, h, w, y, G, z)


_far = np.abs(np.arange(-2, 3))
_far = np.sort(np.stack(np.broadcast_arrays(_far[:, None], _far[None]), -1), -1) @ [1, 10]
RINGS = [(_far == f).astype(float)[:, :, None] for f in np.unique(_far) if f]     # the 24 cells round one by how far off they are: five kinds


class Joint(lean.Joint):
    band, used, far = None, None, False
    bands, lacked = None, None                                          # photos of two kinds together: a band for each, and what each still lacks

    def look(self, eager=1.0, learn=True, most=80000):
        kinds = {far(s) for s in self.shots}
        self.far = kinds == {True}
        whole = self.fixed.mean() < .5 and not self.far                 # not only the patch in the middle
        if whole and most == 80000 and 'learn' not in OFF:
            most = max(most, LEARN // len(self.shots[0].parts))
            eager = 1.0                                                 # going further than the weights learnt makes three times as much of their chance errors
        if whole and 'band' not in OFF:
            if len(kinds) == 2:                                         # one band for all would reach the pixels of some photos only, and run away
                self.bands = self.bands or [np.zeros((FLAT.shape[1], 3)) for _ in self.shots]
            elif self.band is None:
                self.band = np.zeros((FLAT.shape[1], 3))
        self.used, self.lacked = self.band, [None] * len(self.shots)
        for i, s in enumerate(self.shots):
            s.band, s.alone = (self.band, None) if self.bands is None else (self.bands[i], self.by_itself)
        super().look(eager, learn, most)
        if self.bands is not None:
            self.bands = [b + f for b, f in zip(self.bands, self.lacked)]         # for the next look
            self.note = ', coarse noise in green, ' + '; '.join(f'photo {i + 1}: {self.times(b)}' for i, b in enumerate(self.bands))

    @staticmethod
    def times(band):
        f = np.exp(FLAT[PLACES] @ band[:, 1])
        return f'{f[0]:.1f} times in the middle, {" ".join(f"{x:.1f}" for x in f[1:])} in the corners'

    def by_itself(self, shot, G, Z):
        """The sums of one photo's pixels alone -> what the held back known cells say its answers lack: its own band grows by that at the next look.
        All cells are judged once from these sums, with what is known of each cell apart from the pixels as it stands.  Nothing of self is changed."""
        solo = copy.copy(self)
        solo.G, solo.Z, solo.fix, solo.rng = G.view(lean.Wide), Z, None, np.random.default_rng(6)
        pixels.Joint.judge(solo)
        k = np.flatnonzero(self.held)
        if 'mend' not in OFF:
            solo.mend(k)
        self.lacked[next(i for i, s in enumerate(self.shots) if s is shot)] = np.stack([solo.lacks(k, c) for c in range(3)], 1)

    def lacks(self, k, c):
        """How many times further off than expected the answers of the known cells k are in colour c: the logarithm of a surface of seven terms."""
        w = 1 / self.s[k, c]
        slope, at0 = np.polyfit(self.truth[k, c], self.c[k, c], 1, w=np.sqrt(w))
        q = (self.c[k, c] - at0 - slope * self.truth[k, c]) ** 2 * w
        return strength(np.minimum(q, 9 * max(1, np.median(q) / .45)), FLAT[k])

    def mend(self, k, lam=3e-3):
        """k: the known cells that were held back.  Puts right what they say is wrong with the answers, self.c."""
        x = self.x.reshape(SIDE, SIDE, 3)
        near = np.concatenate([ndi.correlate(x, r, mode='constant') for r in RINGS], 2).reshape(N, -1)
        F = np.concatenate([near, near * FLAT[:, 3:4], FLAT[:, 1:6]], 1)
        F /= F[k].std(0) + 1e-9
        A0, part, new = F[k], np.random.default_rng(4).integers(0, 5, len(k)), np.empty((N, 3))
        for c in range(3):
            w, t = 1 / self.s[k, c], self.truth[k, c] - self.c[k, c]

            def fit(l):
                m, tm = np.average(A0[l], 0, w[l]), np.average(t[l], 0, w[l])
                A = A0[l] - m
                G = (A * w[l, None]).T @ A
                G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
                g = np.linalg.solve(G, (A * w[l, None]).T @ (t[l] - tm))
                return g, tm - m @ g
            g, at0 = fit(np.arange(len(k)))
            new[:, c] = self.c[:, c] + F @ g + at0
            for h in range(5):                                          # no known cell helps to answer itself
                g, at0 = fit(np.flatnonzero(part != h))
                q = k[part == h]
                new[q, c] = self.c[q, c] + F[q] @ g + at0
            # answers stand too close together in one place, too far apart in another
            A = np.concatenate([FLAT[k], FLAT[k] * (self.truth[k, c:c + 1] - .5)], 1)
            few = np.full(A.shape[1], 30.0)
            few[[0, FLAT.shape[1]]] = .03
            g = np.linalg.solve((A * w[:, None]).T @ A + np.diag(few), (A * w[:, None]).T @ (new[k, c] - self.truth[k, c]))
            at0, slope = FLAT @ g[:FLAT.shape[1]], np.clip(1 + FLAT @ g[FLAT.shape[1]:], .3, 3)
            new[:, c] = (new[:, c] - .5 - at0) / slope + .5
        self.c = new

    def tune(self):
        k = np.flatnonzero(self.held)
        if len(k) > 1000 and not self.far:                              # the patch has too few
            if 'mend' not in OFF:
                self.mend(k)
            if self.used is not None:
                self.band = self.used.copy()
            for c in range(3):
                f = self.lacks(k, c)
                if self.used is not None:
                    self.band[:, c] += f                                # for the next look
                if 'tune' not in OFF:
                    self.s[:, c] *= np.exp(FLAT @ f)
            if self.used is not None:
                self.note = ', coarse noise in green ' + self.times(self.band)
        super().tune()

    note = ''

    def say(self):
        return super().say() + self.note


pixels.Shot, pixels.Joint = Shot, Joint
