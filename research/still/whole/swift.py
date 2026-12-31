"""What ../weights/finer.py and ../stronger/ brought with them, in C (fine.c, light.c), put under ../joint/ in the way ../quick/quick.py does it for the rest.  Used by read.py.

put_in() first takes in everything of ../quick/quick.py, and then:

  Fine       a class of pixels whose weights change over the picture by fourteen terms and which a map has moved a little.  quick.py knew only six terms and no map, and left such pixels to the old
             functions.  classed() makes one, and quick.py's own noise(), add_up() and show() take it from there.
  learn      the lesson of finer.py: 1656 unknowns, whose sums follow from far fewer (fine.c, lesson_())
  places     where the pixels lie
  lean       what the guesses go wrong by
  keep       a look that may be taken back is held on to without its big table (Again)
  Layers     the messages of z100, 314 sums at a time (light.c), and Slim, its code without the lists of which bit is where

QUICK="-finer.learn" in the environment leaves some of them out, by the names in DONE; without "finer." it is quick.py's that are left out.

Every one gives way to the old one when it meets something that it does not know, or numbers that are none.  And if one of the files whose steps stand here once more has been changed since
(known.json has a mark of each), nothing of this is put in: then the reader is as slow as ../joint/ is, and says so.  After a look at what has changed, MARKS=write writes the marks anew."""
import ctypes, hashlib, json, os, sys, weakref
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.dirname(HERE)
FILES = 'weights/finer.py', 'stronger/read.py', 'stronger/decoder.py', 'stronger/lightcode.py', 'stronger/x100.py', 'quick/quick.py', 'quick/cells.c'
quick = finer = pixels = judge = glass = rounds = LIB = None
Q, TERMS = 14, 15
SEEN = 600000                                                         # places(): so many pixels, as in finer.py
TIMES = 2.                                                            # learn(): so many times the pixels finer.py learns from.  They cost little here, and make up for the blocks and bins
BLOCKS, BINS = 20, 8                                                  # learn(): in how many squares each way the picture is cut, for the terms of place, and a cell, for the bumps
BLOCKS_S, BINS_S = 16, 5                                              # and for a screen, where a pixel sees more, and each block costs more
c_int, c_long = ctypes.c_int, ctypes.c_long


def compiled():
    """All C files of ../quick/ and of this folder as one library, or None."""
    text = b''.join(open(os.path.join(STILL, *f.split('/')), 'rb').read() for f in ('quick/cells.c', 'quick/quick.py'))
    keep = os.environ.get('KEEP')
    if keep:                                                          # quick.py names what it keeps by the files it is given; cells.c comes in through fine.c, so it has to be in the name too
        os.environ['KEEP'] = os.path.join(keep, 'whole-' + hashlib.sha256(text).hexdigest()[:16])
        os.makedirs(os.environ['KEEP'], exist_ok=True)
    try:
        return quick.compiled(('photo.c', 'fits.c', os.path.join(HERE, 'fine.c'), 'code.c', os.path.join(HERE, 'light.c')), MORE)
    finally:
        if keep:
            os.environ['KEEP'] = keep


MORE = ()                                                             # words for the compiler besides, for the test with -fsanitize


class Both:
    """The library.  Where quick.py hands over pixels, they may be of its own kind or of the finer one."""

    def __init__(self, lib):
        self.lib = lib

    def __getattr__(self, name):
        f = getattr(self.lib, name)
        setattr(self, name, f)
        return f

    def guess(self, c, n, at_, X, E, put, err):
        if not isinstance(c._obj, Fine):
            return self.lib.guess(c, n, at_, X, E, put, err)
        assert self.lib.fine_guess(c, n, at_, X, E, put, err, c_int(0))

    def add_up(self, c, screen, planes_, *more):
        if not isinstance(c._obj, Fine):
            return self.lib.add_up(c, screen, planes_, *more)
        assert screen is None and self.lib.fine_add_up(c, planes_, *more)


class Fine(ctypes.Structure):
    pass


def finite(*arrays):
    """Whether all numbers are numbers.  -ffast-math drops every test for that inside the C files, so it is asked here."""
    return all(np.isfinite(a.sum(dtype=np.float64)) or np.isfinite(a).all() for a in arrays)


def finely(W, screen):
    """The weights of finer.py -> as fine.c takes them: (terms, colour of the pixel, bump across, bump down and colour of the cell), for a screen first the colour and then the bump down; and the rest."""
    NF, C = pixels.NF, W.shape[1]
    out = np.zeros((TERMS, C, NF, 48), np.float32)
    if screen:
        out.reshape(TERMS, C, NF, 3, 16)[..., :NF] = W[:-TERMS].reshape(TERMS, NF, 3, NF, C).transpose(0, 4, 3, 2, 1)
    else:
        out[:, :, :, :3 * NF] = W[:-TERMS].reshape(TERMS, NF * 3, NF, C).transpose(0, 3, 2, 1)
    return out, np.ascontiguousarray(W[-TERMS:], np.float32)


def moved_by(shot, p, way, rows=slice(None)):
    """How far finer.py's map has moved some pixels, across (0) or down (1), in steps of the tables."""
    spot = [np.clip(np.atleast_1d(p[k][rows]), 0, pixels.SIDE) / pixels.SIDE * (finer.KNOTS - 1) for k in 'vu']
    return np.round(ndi.map_coordinates(shot.moved[way], spot, order=1, mode='nearest') * pixels.STEPS / 5).astype(np.int64)


def make_classes():
    """Those that stand on classes of quick.py."""
    global Fine, Moved, plain_classed, plain_cut

    class Fine(ctypes.Structure):
        _fields_ = [('c', quick.Class), ('tu', ctypes.c_void_p), ('tv', ctypes.c_void_p)]

    class Moved(quick.Steps):
        """How far each pixel is off, with the map of shifts: for whoever asks for it.  It need not be held."""

        def __init__(self, shot, src, p, way):
            super().__init__(src, p, way)
            self.shot, self.p = weakref.ref(shot), dict(u=p['u'], v=p['v'])

        def __getitem__(self, k):
            shot, rows, more = self.shot(), *((k[0], k[1:]) if isinstance(k, tuple) else (k, ()))
            a = super().__getitem__(rows)
            if shot.moved is not None:
                m = moved_by(shot, self.p, self.way, rows)
                a = np.clip(a + (m[:, None] if a.ndim > 1 else m), 0, pixels.STEPS).astype(np.int16)
            return a[(slice(None),) * (a.ndim - 1) + more] if more else a
    plain_classed, plain_cut = quick.classed, quick.cut


def classed(shot, p, W=None):
    """classed() of quick.py, which knows weights that are the same everywhere; and here those of finer.py."""
    P, src, ku = p['P'], shot.src, p.get('ku')
    if P is None:
        return plain_classed(shot, p, W)
    if type(shot).weights is not quick.PLAIN.get('weights') or type(src) not in (pixels.Cells, pixels.Screen) or not isinstance(P, quick.Slow) or not isinstance(ku, Moved) or ku.src is not src:
        return None
    if any(p[k].dtype != np.float32 or not p[k].flags.c_contiguous for k in ('u', 'v', 'Y')) or P.u is not p['u'] or p['Y'].shape[1] != p['many'] or p['many'] not in (1, 3):
        return None
    grid = src.grid
    if grid is None and src.V != 5 or src.V > 15 or grid is not None and getattr(src, 'planes', None) is None:
        return None
    if W is not None and len(W) != TERMS * (pixels.NF ** 2 * 3 + 1):
        return None
    f = Fine()
    c = f.c
    c.n, c.C, c.V, c.across, c.flat = len(p['home']), p['many'], src.V, src.across, 0
    c.home, c.u, c.v, c.Y = (p[k].ctypes.data for k in ('home', 'u', 'v', 'Y'))
    c.s, c.down, c.over = (1, 0, 0) if grid is None else (grid.s, grid.down, grid.across)
    c.seat = None if grid is None else p['seat'].ctypes.data
    c.T, c.S, c.fT = pixels.TF.ctypes.data, pixels.TC.ctypes.data, pixels.FT.ctypes.data
    if W is not None:
        if p.get('for') is not W or p['screen'] != (grid is not None):
            if not finite(W):
                return None
            p['for'], p['screen'], p['finely'] = W, grid is not None, finely(W, grid is not None)
        c.W, c.rest = (a.ctypes.data for a in p['finely'])
    was = p.get('steps', (None,) * 4)
    if was[0] is not src or was[1] is not shot.moved:
        if shot.moved is not None and not finite(shot.moved):
            return None
        tu, tv = np.empty(c.n, np.int16), np.empty(c.n, np.int16)
        LIB.fine_steps(ctypes.byref(c), c_int(finer.KNOTS), quick.at(None if shot.moved is None else quick.f64(shot.moved)), quick.at(tu), quick.at(tv))
        was = p['steps'] = src, shot.moved, tu, tv
    f.tu, f.tv = was[2].ctypes.data, was[3].ctypes.data
    return f


def cut(c, a, b):
    if not isinstance(c, Fine):
        return plain_cut(c, a, b)
    q = Fine()
    q.c, q.keep = plain_cut(c.c, a, b), c
    q.tu, q.tv = c.tu + 2 * a, c.tv + 2 * a
    return q


# ------------------------------------------------------------------------------------------------ learning

def shot_through(old):
    def through(self, src):
        new = self.src is not src
        old(self, src)
        for p in self.parts:
            if new and p['P'] is not None and isinstance(p['ku'], quick.Steps):
                p['ku'], p['kv'] = Moved(self, src, p, 0), Moved(self, src, p, 1)
    return through


def shot_move_to(old):
    def move_to(self, new):
        if not all(isinstance(p['ku'], Moved) for p in self.parts):
            return old(self, new)
        self.moved = new                                              # Moved and classed() look it up
    return move_to


def shot_learn(old):
    def learn(self, X, E, most=80000, lam=1e-6, eager=1.0, chunk=10000):
        """finer.py's.  Every third pixel stands for the made-up errors, not every third row of them."""
        X, E = quick.f32(X), quick.f32(E)
        if self.parts[0]['P'] is None or any(classed(self, p) is None for p in self.parts) or not finite(X, E):
            return old(self, X, E, most, lam, eager, chunk)
        if 'places' not in finer.OFF and all(p['W'] is not None and p['var'] is not None for p in self.parts):
            self.places(X)
        for p in self.parts:
            n, C = len(p['home']), p['many']
            pick = np.sort(self.rng.permutation(n)[:int(most * (finer.MORE if len(self.parts) > 1 else 1) * TIMES)])
            if p['var'] is None:
                p['var'] = np.ones((n, C), np.float32)
            if p['W'] is None:                                        # what is the same everywhere first
                one = finer.OLD.__new__(finer.OLD)
                one.src, one.raw, one.rng, one.parts = self.src, self.raw, np.random.default_rng(3), [dict(p, P=None)]
                finer.pixels_learn(one, X, E, 40000, lam)
                even = one.parts[0]['W'][:finer.EVEN]
            else:
                even = p['W'][:finer.EVEN]
            S, w = np.ascontiguousarray(finer.shapes(even), np.float32), quick.f32(1 / p['var'][pick].mean(1))
            much = np.zeros_like(w)
            much[::3] = w[::3] * (len(pick) / len(w[::3]))
            M, f, screen = S.shape[1], classed(self, p), self.src.grid is not None
            if f is None:                                             # places() has just moved the pixels by numbers that are none
                raise ArithmeticError('the shifts of the finer weights are no numbers')
            all_ = finer.EVEN + TERMS + Q * 3 * M
            G, Y = np.empty((all_, all_)), np.empty((all_, C))
            if not finite(S, w):
                return old(self, X, E, most, lam, eager, chunk)
            LIB.fine_lesson(ctypes.byref(f), c_long(len(pick)), quick.at(pick), quick.at(w), quick.at(much), quick.at(X), quick.at(E), quick.at(S), c_int(M),
                            c_int(BLOCKS_S if screen else BLOCKS), c_int(BINS_S if screen else BINS), c_int(quick.HANDS), quick.at(G), quick.at(Y))
            G[np.diag_indices(all_)] += lam * np.trace(G) / all_
            W = self.spread(quick.solved(G, Y), S)
            if not finite(W):
                raise ArithmeticError('the finer weights are no numbers')
            p['W'] = W if p['W'] is None else p['W'] + eager * (W - p['W'])
    return learn


def shot_places(old):
    def places(self, X, chunk=10000):
        """finer.py's."""
        X, n = quick.f32(X), finer.KNOTS
        cs = [classed(self, p, p['W']) for p in self.parts]
        if any(c is None for c in cs) or not finite(X, *[p['var'] for p in self.parts]):
            return old(self, X, chunk)
        m, reach = n * n, 10
        G, T = np.zeros((2 * m, 2 * m)), np.zeros(2 * m)
        for p, c in zip(self.parts, cs):
            C, at = p['many'], np.sort(self.rng.permutation(len(p['home']))[:max(1, SEEN // len(self.parts))])
            put, D = np.empty((len(at), C), np.float32), np.empty((len(at), 2, C), np.float32)
            assert LIB.fine_guess(ctypes.byref(c), c_long(len(at)), quick.at(at), quick.at(X), None, quick.at(put), quick.at(D), c_int(reach))
            LIB.fine_shifts(c_long(len(at)), c_int(C), c_int(n), quick.at(p['u']), quick.at(p['v']), quick.at(at), quick.at(quick.f32(p['Y'][at] - put)), quick.at(D), quick.at(quick.f32(1 / p['var'][at])),
                            quick.at(G), quick.at(T))
        was = np.zeros((2, n, n)) if self.moved is None else self.moved
        G, T, hold = G / 5, T / 5, 1 / finer.LIKELY_SHIFT ** 2
        G[np.diag_indices(2 * m)] += hold
        d = quick.solved(G, T).reshape(2, n, n)
        new = was + finer.FASTER * d
        self.move_to(np.clip(new - (new.reshape(2, -1) @ finer.SMOOTH).reshape(new.shape), -.1, .1))
    return places


# ------------------------------------------------------------------------------------------------ what the guesses go wrong by

def joint_lean(old):
    SIDE, N = pixels.SIDE, pixels.N

    def lean(self, chunk=20000):
        """finer.py's, with its big sums in C."""
        if self.RINGS != 6 or self.PLACES != Q:
            return old(self, chunk)
        fixed = self.lay.frame.ravel()
        x = (self.x - [l.mean() for l in self.lay.level]).astype(np.float32)
        e = self.errors().astype(np.float32)
        x[fixed | self.told], e[fixed | self.told] = 0, 0
        k = np.flatnonzero(self.held)
        d = self.truth[k] - self.x[k]
        for c in range(3):
            e[:, c] *= np.exp(finer.FLAT @ finer.strength(np.minimum(d[:, c] ** 2 / np.maximum(self.v[k, c], 1e-5), 36), finer.FLAT[k]) / 2)
        who = finer.INNER & ~self.told & ~fixed
        ea = e[who]
        own, said = d.T @ d / len(k), ea.T @ ea / len(ea)
        both = np.clip(own / np.where(said == 0, 1, said), 0, 1.5)
        both[np.diag_indices(3)] = 1
        sd = np.sqrt((ea ** 2).mean(0))
        alone = np.array([l.var() for l in self.lay.level])
        share = np.where(np.eye(3) > 0, .5, sd[:, None] / (sd[:, None] + sd[None]))
        if not finite(x, e, both, share, alone):
            return old(self, chunk)
        x, e, at = np.ascontiguousarray(x), np.ascontiguousarray(e), quick.at
        RX, RE, size = np.empty((N, 18), np.float32), np.empty((N, 18), np.float32), 18 * TERMS
        LIB.lean_rings(at(x), at(RX)), LIB.lean_rings(at(e), at(RE))
        G, T = np.empty((size, size)), np.empty((size, 3))
        LIB.lean_sums(at(x), at(e), at(RX), at(RE), at(np.ascontiguousarray(who, np.uint8)), at(quick.f64(both)), at(quick.f64(alone)), at(quick.f64(share)), at(G), at(T))
        G[np.diag_indices(size)] += np.tile(np.mean(alone) / np.r_[.03, np.array(self.LIKELY)[finer.ORDER[:self.PLACES] - 1]] ** 2, 18)
        out = np.empty((N, 3), np.float32)
        LIB.lean_out(at(RX), at(quick.f32(np.linalg.solve(G, T))), at(out))
        if self.HOLD:
            for c in range(3):
                w, t, A = 1 / np.maximum(self.v[k, c], 1e-4), d[:, c] - out[k, c], np.c_[x[k], np.ones(len(k))]
                w = w * np.minimum(1, 9 / np.maximum(t ** 2 * w, 1e-9))
                g = np.linalg.solve((A * w[:, None]).T @ A + np.diag([self.HOLD] * 3 + [.1 * w.sum()]), (A * w[:, None]).T @ t)
                out[:, c] += (x @ g[:3]).astype(np.float32)
        out[fixed | self.known] = 0
        return out
    return lean


def screen_mended(old):
    """_mended() of finer.py round the show() of quick.py, which keeps what the screen shows as planes."""
    def show(self, jt):
        X, E = old(self, jt)
        if jt.fixed.mean() > .5 or 'lean' in finer.OFF:
            return X, E
        h, PAD, L_ = jt.lean(), glass.PAD, self.L
        e = np.zeros((glass.C, glass.C, 3), np.float32)
        e[PAD:-PAD, PAD:-PAD] = h.reshape(pixels.SIDE, pixels.SIDE, 3)
        if getattr(self, 'planes', None) is None:                     # the old show() has drawn it
            X = X.reshape(self.slope.shape[0], self.slope.shape[1], 3).copy()
            for i in range(L_):
                for j in range(L_):
                    X += self.slope[:, :, i * L_ + j] * e[np.minimum(self.fd + i, glass.C - 1)[:, None], np.minimum(self.fa + j, glass.C - 1)[None]]
            return X.reshape(-1, 3), E
        s = quick.Planes()
        s.mean, s.rest, s.slope, s.fd, s.fa = (a.ctypes.data for a in self.planes)
        s.L, s.H, s.S = L_, self.planes[0].shape[1], self.planes[0].shape[2]
        X = quick.f32(X)
        LIB.lean_screen(ctypes.byref(s), c_int(glass.C), quick.at(e), quick.at(X))
        return X, E
    return show


# ------------------------------------------------------------------------------------------------ less memory

def give_back():
    """glibc keeps what has been freed for later once arrays of many MB have come and gone, and hands it out in pieces: 80 to 100 MB that are never used again.  Told to, it gives it back at once."""
    try:
        libc = ctypes.CDLL(None)
        libc.mallopt(c_int(-3), c_int(2_000_000)), libc.mallopt(c_int(-1), c_int(20_000_000))        # M_MMAP_THRESHOLD, M_TRIM_THRESHOLD
    except (OSError, AttributeError):                                 # another system: it has ways of its own
        pass


class Again:
    """The big table of a look that may be taken back.  keep() of finer.py held on to it, 114 MB for each of up to three looks.  All that it is made of is small, so that is held instead, and the table
    is made once more if it is asked for."""

    def __init__(self, jt):
        self.much, self.srcs = jt.G.much, [(s.src, dict(s.src.__dict__)) for s in jt.shots]

    def made(self, jt):
        G, Z = quick.Sums(), np.zeros((pixels.NW, 3), np.float32)
        G.much = G.c.much = self.much
        for s, (src, was) in zip(jt.shots, self.srcs):
            now = dict(src.__dict__)
            src.__dict__.clear(), src.__dict__.update(was)
            s.gather(G, Z)
            src.__dict__.clear(), src.__dict__.update(now)
        return G, Z


def finer_keep(old):
    """And whoever asks for a state to be kept has done with the one that was kept before it: begin() still holds that while the vote is on, 70 MB."""
    last = [{}, []]

    def keep(jt):
        for a in last:
            a.clear()
        last[:] = whole, shots = old(jt)
        if isinstance(whole.get('G'), quick.Sums):
            whole['G'], whole['Z'] = Again(jt), None
        return whole, shots
    return keep


def again(old):
    def with_table(self, *a, **k):
        if isinstance(self.G, Again):
            self.G, self.Z = self.G.made(self)
        return old(self, *a, **k)
    return with_table


# ------------------------------------------------------------------------------------------------ the code z100

class Places(ctypes.Structure):
    _fields_ = [('groups', c_int), ('Z', c_int), ('step', c_int), ('first', ctypes.c_void_p), ('group', ctypes.c_void_p), ('turn', ctypes.c_void_p)]


class Layers:
    """decoder.py's Fast, for a code whose sums come in sorts.  The passes are as many as ../stronger/read.py's Patient makes."""

    def __init__(self, code, times=2):
        self.code, self.passes, self.times = code, 0, times
        Z, step, sizes = code.Z, code.step, [len(t) for t in code.table]
        first, group = np.concatenate(code.table).astype(np.int64), np.repeat(np.arange(len(sizes)), sizes)
        o = np.argsort(first % step, kind='stable')
        self.group, self.turn = quick.i32(group[o]), quick.i32((first // step)[o])
        self.first = quick.i32(np.searchsorted((first % step)[o], np.arange(step + 1)))
        self.c = Places(len(sizes), Z, step, *(a.ctypes.data for a in (self.first, self.group, self.turn)))
        self.back = np.zeros((len(group) + 2 * step) * Z, np.float32)

    @staticmethod
    def fits(code):
        table = getattr(code, 'table', None)
        if table is None or not 1 < code.Z <= 512 or code.step < 2 or code.step * code.Z != code.m:
            return False
        sort = np.concatenate(table) % code.step
        whose = np.repeat(np.arange(len(table)), [len(t) for t in table])
        return np.bincount(sort).max() <= 22 and len(np.unique(whose * code.step + sort)) == len(sort)          # no two sums of a sort may share a bit

    def run(self, llr, passes, every=5):
        """llr > 0 means the bit is more likely 0.  -> data bits, whether every sum holds, what the code adds."""
        code, c, at = self.code, ctypes.byref(self.c), quick.at
        k, m, Z, step = code.k, code.m, code.Z, code.step
        llr = np.asarray(llr, np.float32)
        if not finite(llr):
            llr = np.nan_to_num(llr, nan=0., posinf=60., neginf=-60.)
        data = np.full(self.c.groups * Z, 1e6, np.float32)            # the last group runs over: bits that both sides know to be 0
        data[:k] = llr[:k]
        sums = np.ascontiguousarray(llr[k:].reshape(Z, step).T)       # the running totals, sort by sort
        data0, sums0 = data[:k].copy(), sums.copy()
        LIB.light_total(c, at(self.back), at(data), at(sums))
        good, left = False, passes * self.times
        while left and not good:
            now = min(left, every)
            LIB.light_run(c, at(data), at(sums), at(self.back), c_int(now))
            left -= now
            self.passes += now
            good = LIB.light_odd(c, at(data), at(sums)) == 0
        return (data[:k] < 0).astype(np.uint8), good, np.concatenate([data[:k] - data0, (sums - sums0).T.ravel()])


class Slim:
    """lightcode.py's Light without its lists, which take 160 MB.  Whoever asks for one of them gets the real one made."""

    def __init__(self, make, k, n, Z, table):
        self.make, self.k, self.n, self.m, self.Z, self.step, self.table, self.real = make, k, n, n - k, Z, (n - k) // Z, table, None

    def __getattr__(self, name):
        if name.startswith('__') or name in ('make', 'real'):
            raise AttributeError(name)
        if self.real is None:
            self.real = self.make()
        return getattr(self.real, name)


TABLE = os.path.join(HERE, 'z100.json')


def table_mark():
    x100 = sys.modules['x100']
    return hashlib.sha256(open(os.path.join(STILL, 'stronger', 'lightcode.py'), 'rb').read() + repr(x100.SIZES[x100.NAME]).encode()).hexdigest()


def kept_table(cellcode):
    """The table of z100, which takes 2 s to draw, is kept in z100.json with a mark of what it was drawn by.  If that has changed, or the file is not there, it is drawn."""
    x100, cls = sys.modules['x100'], cellcode.Layout
    try:
        kept = json.load(open(TABLE))
    except (OSError, ValueError):
        return False
    if kept['mark'] != table_mark():
        return False
    old = cls.__dict__['code']

    def code(self):
        if self.name == x100.NAME and self._code is None:
            def make():
                self._code = None
                return old.fget(self)
            self._code = Slim(make, 8 * (self.nbytes + 32), self.nbits, x100.SIZES[x100.NAME][2], [np.array(t) for t in kept['table']])
        return self._code if self.name == x100.NAME else old.fget(self)
    cls.code = property(code)
    return True


def write_table(cellcode):
    code = cellcode.layout(sys.modules['x100'].NAME).code
    with open(TABLE, 'w') as f:
        json.dump(dict(mark=table_mark(), table=[t.tolist() for t in code.table]), f, separators=(',', ':'))


# ------------------------------------------------------------------------------------------------ putting them in

DONE, CHANGED = {}, []


def marks():
    return {f: hashlib.sha256(open(os.path.join(STILL, *f.split('/')), 'rb').read()).hexdigest()[:16] for f in FILES}


def put_in(quick_, stronger, finer_):
    """-> the names of all functions that are quick now."""
    global quick, finer, pixels, judge, glass, rounds, LIB
    quick, finer = quick_, finer_
    pixels, judge, glass, rounds, base, cellcode = (sys.modules[n] for n in ('pixels', 'judge', 'glass', 'rounds', 'read', 'cellcode'))
    known = os.path.join(HERE, 'known.json')
    if os.environ.get('MARKS') == 'write':
        json.dump(marks(), open(known, 'w'), indent=0)
    was, now = json.load(open(known)) if os.path.exists(known) else {}, marks()
    CHANGED[:] = [f for f in FILES if was.get(f) != now[f]]
    if os.environ.get('NO_FAST'):
        return []
    if CHANGED:                                                       # only what quick.py knows by itself
        quick.LIB = quick.compiled()
        return quick.put_in()
    lib = compiled()
    if lib is None:
        return []
    LIB = quick.LIB = Both(lib)
    give_back()
    out = [w[1:] for w in os.environ.get('QUICK', '').split() if w.startswith('-')]
    make_classes()
    S, J, Screen = finer.Shot, finer.Joint, pixels.Screen
    show = Screen.show                                                # finer.py's, round the old one: quick.py takes the place of that one
    Screen.show = dict(zip(show.__code__.co_freevars, (c.cell_contents for c in show.__closure__)))['old']
    names = quick.put_in()
    if not names:
        Screen.show = show
        return []
    mended = screen_mended(Screen.show)
    if 'show' in quick.DONE and 'finer.lean' not in out:
        Screen.show = mended
    else:
        Screen.show = finer._mended(Screen.show, True)
    quick.PLAIN['weights'] = S.weights                                # which hands weights that are the same everywhere to the old one, and the finer ones are known here
    quick.CHANGED[:] = [c for c in quick.CHANGED if not c.startswith('weights ')]
    finer.pixels_learn = finer._base_learn()                          # quick.py's, for the first idea of the weights
    quick.classed, quick.cut = classed, cut

    def put(where, name, make):
        if 'finer.' + name in out:
            return
        old = where.__dict__[name]
        setattr(where, name, make(old))
        DONE['finer.' + name] = where, name, old
    put(S, 'through', shot_through)
    put(S, 'move_to', shot_move_to)
    put(S, 'learn', shot_learn)
    put(S, 'places', shot_places)
    put(J, 'lean', joint_lean)
    if 'finer.keep' not in out:
        finer.keep = rounds.keep = finer_keep(finer.keep)
        for name in 'judge', 'together':
            setattr(J, name, again(getattr(J, name)))
        DONE['finer.keep'] = finer, 'keep', None
    if 'Layers' not in out:
        kept_table(cellcode)
        plain = base.Correct

        def which(code):
            return Layers(code, stronger.PASSES) if Layers.fits(code) else plain(code)
        DONE['Layers'] = base, 'Correct', plain
        base.Correct = which
    return names + list(DONE)
