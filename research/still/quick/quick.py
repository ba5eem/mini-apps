"""The slow functions of the reader once more in C, put in the place of the old ones by name.  Used by read.py.

put_in() looks for each function in the modules that are loaded, wherever a class has it, and puts the quick one there.  So whatever is built on those modules and classes is quicker too,
as long as it calls the functions by their names.  If there is no compiler here, or it cannot make these files, nothing is replaced and all goes the old way.
Every quick function gives way to the old one when it is asked for something it does not know (other weights, other places).  And if somebody has changed the old one since,
the quick one no longer does the same: known.json has a mark of the text of each, and one that is not as it was stays in its place, and is named.  After a look at what has changed,
MARKS=write python3 read.py adds the marks they have now.

KEEP=folder in the environment keeps the compiled files there for the next time.
THREADS=4 in the environment shares the work out; without it there is one.
QUICK="-learn -times" leaves some out, by the names in DONE."""
import copy, ctypes, hashlib, inspect, json, os, shutil, subprocess, sys, tempfile, weakref
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = 'photo.c', 'fits.c', 'cells.c', 'code.c'
SIDE, NET, NF, NC = 375, 15, 13, 6
N = SIDE * SIDE
c_int, c_long, c_float, c_double, c_void = ctypes.c_int, ctypes.c_long, ctypes.c_float, ctypes.c_double, ctypes.c_void_p


# ------------------------------------------------------------------------------------------------ C

class Map(ctypes.Structure):
    _fields_ = [('H', c_double * 9), ('k1', c_double), ('cx', c_double), ('cy', c_double), ('half', c_double), ('coef', c_void), ('net', c_void), ('r', c_void), ('out', c_void),
                ('a', c_double), ('b', c_double), ('x', c_double), ('y', c_double), ('last', c_double), ('order', c_long), ('terms', c_long), ('nr', c_long)]


class Class(ctypes.Structure):
    _fields_ = [('n', c_long), ('C', c_int), ('V', c_int), ('across', c_int), ('flat', c_int), ('home', c_void), ('seat', c_void), ('u', c_void), ('v', c_void), ('Y', c_void),
                ('s', c_double), ('down', c_double), ('over', c_double), ('T', c_void), ('S', c_void), ('fT', c_void), ('ku', c_void), ('kv', c_void), ('W', c_void), ('rest', c_void)]


class Real(ctypes.Structure):
    _fields_ = [('mean', c_void), ('rest', c_void), ('slope', c_void), ('X', c_void), ('fd', c_void), ('fa', c_void), ('L', c_int), ('off', c_int)]


class Planes(ctypes.Structure):
    _fields_ = [('mean', c_void), ('rest', c_void), ('slope', c_void), ('fd', c_void), ('fa', c_void), ('X', c_void), ('L', c_int), ('off', c_int), ('H', c_int), ('S', c_int)]


def compiled(names=FILES, more=()):
    """The C files as functions, or None.  Made afresh by every reader, in a folder only it can write to."""
    own, kept = tempfile.mkdtemp(), None
    files = [os.path.join(HERE, n) for n in names]
    if os.environ.get('KEEP'):                                       # whoever names a folder answers for what lies in it
        texts = [open(f, 'rb').read() for f in [*files, os.path.join(HERE, 'sixteen.h')]]
        kept = os.path.join(os.environ['KEEP'], f'quick-{hashlib.sha256(b"".join(texts) + open("/proc/cpuinfo", "rb").read(2000)[:400] if os.path.exists("/proc/cpuinfo") else b"").hexdigest()[:20]}.so')
    try:
        if not kept or not os.path.exists(kept):
            for this in ['-march=native'], ['-mcpu=native'], []:     # some compilers for ARM know only the second, some neither
                done = subprocess.run(['cc', '-O3', *this, '-ffast-math', '-fopenmp-simd', '-shared', '-fPIC', *files, '-o', own + '/quick.so', *more, '-lm', '-lpthread'], capture_output=True)
                if not done.returncode:
                    break
            done.check_returncode()
            if kept:
                shutil.copy(own + '/quick.so', kept + f'.{os.getpid()}')
                os.replace(kept + f'.{os.getpid()}', kept)
        lib = ctypes.CDLL(kept or own + '/quick.so')
    except (OSError, subprocess.CalledProcessError):
        return None
    finally:
        shutil.rmtree(own, ignore_errors=True)
    from scipy.linalg import cython_blas                             # numpy's and scipy's own library for the products of big matrices
    ctypes.pythonapi.PyCapsule_GetPointer.restype, ctypes.pythonapi.PyCapsule_GetPointer.argtypes = c_void, [ctypes.py_object, ctypes.c_char_p]
    ctypes.pythonapi.PyCapsule_GetName.restype, ctypes.pythonapi.PyCapsule_GetName.argtypes = ctypes.c_char_p, [ctypes.py_object]
    at = [ctypes.pythonapi.PyCapsule_GetPointer(q, ctypes.pythonapi.PyCapsule_GetName(q)) for q in (cython_blas.__pyx_capi__[n] for n in ('ssyrk', 'sgemm'))]
    lib.blas(c_void(at[0]), c_void(at[1]))
    lib.middles.restype = c_int
    lib.passes.restype = c_int
    lib.hints.restype = c_double
    lib.threads(HANDS)
    return lib


HANDS = max(1, min(16, int(os.environ.get('THREADS', 1))))
LIB = None if os.environ.get('NO_FAST') else compiled()


def at(a):
    """Where the numbers of an array lie; an array not in one piece is a mistake here.  The array lives as long as what is given back."""
    if a is None:
        return None
    assert a.flags.c_contiguous
    p = c_void(a.ctypes.data)
    p.keep = a
    return p


L, D = c_long, c_double
f32 = lambda a: np.ascontiguousarray(a, np.float32)
f64 = lambda a: np.ascontiguousarray(a, np.float64)
i32 = lambda a: np.ascontiguousarray(a, np.int32)


# ------------------------------------------------------------------------------------------------ places

def mapped(pl):
    """A map of the places as C knows it, or None.  What it points at lives as long as it does."""
    places, lens = sys.modules['places'], sys.modules.get('lens')
    if type(pl) not in (places.Places, sys.modules['frame'].Places) or not hasattr(pl, 'coef'):
        return None
    m = Map()
    m.H[:] = np.asarray(pl.Hinv, float).ravel()
    m.cx, m.cy, m.half = pl.centre[0], pl.centre[1], pl.half
    m.keep = [f64(pl.coef)]
    m.coef, m.order, m.terms = m.keep[0].ctypes.data, pl.order, m.keep[0].shape[2]
    if getattr(pl, 'net', None) is not None:
        m.keep.append(f64(pl.net))
        m.net = m.keep[-1].ctypes.data
    if lens is not None and isinstance(pl.k1, lens.Lens):
        k = pl.k1
        m.keep += [f64(k.r), f64(k.out)]
        m.r, m.out, m.nr = m.keep[-2].ctypes.data, m.keep[-1].ctypes.data, len(k.r)
        m.a, m.b, m.x, m.y, m.last = k.a, k.b, k.x, k.y, k.last
    elif isinstance(pl.k1, (float, int, np.floating)):
        m.k1 = float(pl.k1)
    else:
        return None
    return m


def places_call(old):
    def __call__(self, u, v, p):
        u = np.asarray(u, float)
        m = mapped(self)
        if m is None or u.size < 16:
            return old(self, u, v, p)
        U, V = f64(u.ravel()), f64(np.broadcast_to(v, u.shape).ravel())
        x, y = np.empty(U.size), np.empty(U.size)
        LIB.where(ctypes.byref(m), c_int(p), L(U.size), at(U), at(V), at(x), at(y))
        return x.reshape(u.shape), y.reshape(u.shape)
    return __call__


def places_coarse(old):
    def coarse(self, u, v):
        u = np.asarray(u, float)
        m = mapped(self)
        if m is None or u.size < 16:
            return old(self, u, v)
        U, V = f64(u.ravel()), f64(np.broadcast_to(v, u.shape).ravel())
        x, y = np.empty(U.size), np.empty(U.size)
        LIB.coarse(ctypes.byref(m), L(U.size), at(U), at(V), at(x), at(y))
        return x.reshape(u.shape), y.reshape(u.shape)
    return coarse


def frame_terms(old):
    def terms(a, b, order):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
        A, B = f64(a.ravel()), f64(b.ravel())
        out = np.empty((A.size, (order + 1) * (order + 2) // 2))
        LIB.terms(L(A.size), at(A), at(B), c_int(order), at(out))
        return out.reshape(a.shape + (-1,))
    return terms


# ------------------------------------------------------------------------------------------------ the photo

def planes(img):
    """(rows, columns, 3) -> where the three planes lie, whether they are of 16 bits; or None if they are not in one piece each."""
    if img.dtype not in (np.float16, np.float32) or img.ndim != 3 or img.shape[2] != 3:
        return None
    p = [img[:, :, c] for c in range(3)]
    if not all(q.flags.c_contiguous for q in p):
        return None
    return (c_void * 3)(*[q.ctypes.data for q in p]), c_int(img.dtype == np.float16), L(img.shape[0]), L(img.shape[1])


BEFORE = {}                                                           # what is replaced besides, by name: where, and what was there


def base_around(old):
    lean = sys.modules['lean']
    first = lean.around_                                              # ../final/read.py's; old is ../reader/lean.py's, which asks for it by the name that is taken here
    BEFORE['around_'] = lean, first
    REACH, K_ = sys.modules['read'].REACH, sys.modules['read'].K

    def around(img, pl, u, v, reach=REACH, K=K_, slope=None, chunk=20000):
        m, p = mapped(pl), planes(img)
        if m is None or p is None or K > 16:
            img = img.astype(np.float32) if img.dtype == np.float16 else img                   # scipy knows no numbers of 16 bits
            got = [first(img, pl, u[s:s + chunk], v[s:s + chunk], reach, K, slope) for s in range(0, max(len(u), 1), chunk)]
            return np.concatenate(got) if slope is None else tuple(np.concatenate(g) for g in zip(*got))
        o = np.linspace(-reach, reach, K)
        dy, dx = np.meshgrid(o, o, indexing='ij')
        dx, dy, u, v = f32(dx.ravel()), f32(dy.ravel()), f64(u), f64(v)
        out = [np.empty((len(u), 3 * K * K) if slope is None else (len(u), 3, K * K), np.float32) for _ in range(1 if slope is None else 2)]
        LIB.around(*p, ctypes.byref(m), L(len(u)), at(u), at(v), c_int(K), at(dx), at(dy), c_float(slope or 0), at(out[0]), at(out[1]) if slope is not None else None)
        return out[0] if slope is None else tuple(out)
    lean.around_ = around                                             # what lean.repeat() calls
    return around


def known_see(old):
    def see(self, pl, far, step):
        m, p = mapped(pl), planes(self.img)
        if m is None or p is None:
            keep = self.img
            if keep.dtype == np.float16:
                self.img = keep.astype(np.float32)
            try:
                return old(self, pl, far, step)
            finally:
                self.img = keep
        o = np.arange(-far, far + 1e-6, step)
        out = np.empty((len(o), len(o), len(self.u), 3), np.float32)
        u, v = f64(self.u), f64(self.v)
        LIB.see(*p, ctypes.byref(m), L(len(u)), at(u), at(v), c_int(len(o)), at(o), at(out))
        return out
    return see


def bell(sigma):
    """The weights ndi.gaussian_filter has, from the middle on."""
    r = int(4 * float(sigma) + .5)
    w = np.exp(-.5 / sigma ** 2 * np.arange(-r, r + 1) ** 2)
    return r, f32((w / w.sum())[r:])


class Half:
    """The numbers of a photo in 16 bits, given out as they were (0 to 1).  For raw photos."""

    def __init__(self, a, much):
        self.a, self.much, self.shape = a, much, a.shape

    def __getitem__(self, k):
        return self.a[k] * np.float32(self.much)

    def copy(self):
        return Half(self.a.copy(), self.much)

    def cut(self, y0, y1, x0, x1):
        return Half(self.a[y0:y1, x0:x1].copy(), self.much)


def numbers(rd, cut=None):
    """The numbers a reader holds -> what light() and brightness() in C want: where they lie, their kind, rows, columns, step, a table, times what; or None."""
    lean, a, much, table = sys.modules['lean'], rd.v, 1.0, None
    if isinstance(a, lean.Numbers):
        a, kind = a.a, 0
        if a.dtype != np.uint8:
            return None
        v = np.arange(256) / np.float32(255)
        table = np.stack([np.interp(v, rd.curve[0], rd.curve[1][p]) for p in range(3)]) if rd.curve is not None else np.broadcast_to(sys.modules['cellcode'].decode_srgb(v), (3, 256))
        table = f32(table)
    elif rd.processed or rd.curve is not None:
        return None
    elif isinstance(a, Half):
        a, kind, much = a.a, 2, a.much
    elif isinstance(a, np.ndarray) and a.dtype == np.float32:
        kind = 1
    else:
        return None
    if a.strides[2] != a.itemsize or a.strides[1] != 3 * a.itemsize or a.strides[0] % a.itemsize:
        return None
    if cut is not None:
        a = a[cut]
    return a, kind, a.shape[0], a.shape[1], a.strides[0] // a.itemsize, table, much


def reader_light(old):
    def light(self, cut=np.s_[:, :]):
        """Three planes of 16 bits, seen as (rows, columns, 3)."""
        q, even = numbers(self, cut), self.even
        if q is None or not (even is None or isinstance(even, sys.modules['lean'].Even)):
            return old(self, cut)
        a, kind, H, W, step, table, much = q
        r, soft = bell(self.soften) if self.soften else (0, None)
        out = np.empty((3, H, W), np.float16)
        e = i = f = None
        if even is not None:
            i, f, e = i32(even.i[cut[0]]), f32(even.f[cut[0]].ravel()), f32(even.a[:, cut[1]])
        LIB.light(c_void(a.ctypes.data), c_int(kind), L(H), L(W), L(step), at(table), c_float(much), c_int(r), at(soft), at(e), at(i), at(f), at(out))
        return out.transpose(1, 2, 0)
    return light


def reader_brightness(old):
    def brightness(self):
        q = numbers(self)
        if q is None:
            return old(self)
        a, kind, H, W, step, table, much = q
        out = np.empty((H, W, 1), np.float32)
        LIB.brightness(c_void(a.ctypes.data), c_int(kind), L(H), L(W), L(step), at(table), c_float(much), at(out))
        return out
    return brightness


def spots(plane, x, y):
    """ndi.map_coordinates(plane, [y, x], order=1, mode='nearest')"""
    x, y, out = f64(x), f64(y), np.empty(len(x), np.float32)
    LIB.spots(c_void(plane.ctypes.data), c_int(plane.dtype == np.float16), L(plane.shape[0]), L(plane.shape[1]), L(len(x)), at(x), at(y), at(out))
    return out


def reader_level_out(old):
    lean, one = sys.modules['lean'], sys.modules['one_reader']
    base = sys.modules['read']

    def level_out(self):
        """../reader/read.py's.  The light at every camera pixel is not worked out twice."""
        if numbers(self) is None:
            return old(self)
        self.even = self.img = None
        plain = self.light()
        u, v = base.middles(np.ones((SIDE, SIDE), bool))
        P, glow = 25, []
        keep = (np.minimum(u, v) > 3) & (np.maximum(u, v) < SIDE - 3)
        u, v = u[keep], v[keep]
        block = (v / SIDE * P).astype(int) * P + (u / SIDE * P).astype(int)
        count = np.bincount(block, minlength=P * P)
        mean = lambda q: np.bincount(block, q, P * P) / count
        A = one.terms((mean(u) - SIDE / 2) / (SIDE / 2), (mean(v) - SIDE / 2) / (SIDE / 2), 6)
        for p in range(3):
            t = np.log(np.maximum(mean(spots(plain[:, :, p], *self.pl(u, v, p))), 1e-4))
            glow.append(np.linalg.solve(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ t))
        self.glow = np.stack(glow, -1)
        self.glow[0] -= self.glow[0].mean()
        H, W = self.v.shape[:2]
        ys, xs = np.linspace(0, H - 1, H // 16), np.linspace(0, W - 1, W // 16)
        gu, gv = self.pl.back(*np.meshgrid(xs, ys))
        self.even = lean.Even(self.lightness(np.clip(gu, -6, SIDE + 6), np.clip(gv, -6, SIDE + 6)), (H, W))
        spread = self.lightness(*[z.ravel() for z in np.meshgrid(np.linspace(0, SIDE, 9), np.linspace(0, SIDE, 9))])
        self.say(f'light over the picture: the darkest part has {(spread.min(0) / spread.max(0)).round(2).tolist()} of the brightest')
        i, f, e = i32(self.even.i), f32(self.even.f.ravel()), f32(self.even.a)
        LIB.evened(c_void(plain[:, :, 0].ctypes.data), L(H), L(W), at(e), at(i), at(f))
        self.img, self.X = plain, None
    return level_out


# ------------------------------------------------------------------------------------------------ straight-line fits

def gram(X, T, w=None):
    """-> the means of X and T, each line counting w, and the sums of the products of what is off them."""
    n, m, t = len(X), X.shape[1], T.shape[1]
    X, T, w = f32(X), f32(T), None if w is None else f32(w)
    mx, mt, G, F = np.empty(m), np.empty(t), np.empty((m, m)), np.empty((m, t))
    LIB.gram(L(n), L(m), L(t), at(X), at(T), at(w), at(mx), at(mt), at(G), at(F))
    return mx, mt, G, F


def solved(G, F):
    """np.linalg.solve for a matrix that is its own mirror and has only positive roots."""
    from scipy.linalg import cho_factor, cho_solve
    try:
        return cho_solve(cho_factor(G, lower=True, check_finite=False), F, check_finite=False)
    except np.linalg.LinAlgError:
        return np.linalg.solve(G, F)


def base_solve(old):
    def solve(X, T, weight=None, lam=1e-3, prior=None, chunk=16384):
        if X.dtype != np.float32 or X.ndim != 2 or X.shape[1] < 4:
            return old(X, T, weight, lam)
        mx, mt, G, F = gram(X, T, weight)
        G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
        return solved(G, F), mx, mt
    return solve


def base_use(old):
    def use(f, X, chunk=16384):
        if X.dtype != np.float32 or f[0].shape[1] > 16:
            return old(f, X)
        X, W, mx, mt = f32(X), f32(f[0]), f32(f[1]), f64(f[2])
        out = np.empty((len(X), W.shape[1]))
        LIB.use(L(len(X)), L(W.shape[0]), L(W.shape[1]), at(X), at(W), at(mx), at(mt), at(out))
        return out
    return use


# ------------------------------------------------------------------------------------------------ the error-correcting code

FIRST, HOPELESS = [False], .03                                        # no code can give back what is not there: guesses that carry this much less than its rate are not worth 25 passes


def reader_finish(old):
    def finish(self, *a, **k):
        FIRST[0] = True
        try:
            return old(self, *a, **k)
        finally:
            FIRST[0] = False
    return finish


def code_init(old):
    def __init__(self, *a, **k):
        """The lists of which bit is in which check are of 64 bits: 70 MB for 100 KB.  32 are enough."""
        old(self, *a, **k)
        for name in ('slots', 'chk', 'var'):
            if getattr(self, name, None) is not None:
                setattr(self, name, i32(getattr(self, name)))
    return __init__


def reader_levels(old):
    def levels(self, *a):
        """../final/read.py's; how likely each level is, in 32 bits."""
        x, v, chance = old(self, *a)
        return x, v, [f32(p) for p in chance]
    return levels


def code_run(old):
    def run(self, llr, passes):
        code = self.code
        if type(self).__name__ != 'Correct':
            return old(self, llr, passes)
        if FIRST[0]:                                                    # the code is asked for the first time, only to see whether the pixels are needed at all
            FIRST[0] = False
            if LIB.hints(L(len(llr)), at(f32(llr))) < code.k / code.n - HOPELESS:
                return (np.asarray(llr) < 0)[:code.k].astype(np.uint8), False, None
        back, add, good = f32(self.back), np.empty(code.n, np.float32), c_int(0)
        if back is self.back:
            back = back.copy()
        if not hasattr(code, 'quick'):
            code.quick = i32(np.append(code.starts, len(code.var))), i32(code.var)
        (starts, var), l = code.quick, f32(llr)
        self.passes += LIB.passes(L(code.n), L(len(starts) - 1), at(starts), at(var), at(l), at(back), at(add), c_int(passes), ctypes.byref(good), c_int(HANDS))
        self.back = back
        return (l + add < 0)[:code.k].astype(np.uint8), bool(good.value), add
    return run


# ------------------------------------------------------------------------------------------------ places, from the known cells and from guesses

def tilts(gu, gv, W):
    """How each level answers (cells, levels, colours of the photo, across or down) when a colour of the photo is looked at a little further on.  W (colours, places, levels)."""
    gu, gv, W, out = f32(gu), f32(gv), f32(W.transpose(0, 2, 1)), np.empty((len(gu), 3, 3, 2), np.float32)
    LIB.tilts(L(len(gu)), L(gu.shape[2]), at(gu), at(gv), at(W), at(out))
    return out


def smooth(P, s, res, w):
    """The sums for one smooth surface for each colour and way."""
    n = P.shape[1]
    AA, Ab = np.empty((6 * n, 6 * n)), np.empty(6 * n)
    P, s, res, w = f64(P), f32(s), f64(res), f64(w)
    LIB.smooth(L(len(P)), L(n), at(P), at(s), at(res), at(w), at(AA), at(Ab))
    return AA, Ab


def held_together(AA, n):
    AA[np.diag_indices(6 * n)] += 1 / 0.3 ** 2
    ii = np.arange(n)
    for q in range(2):                                                 # the same for all colours is likelier than each its own
        for p1 in range(3):
            for p2 in range(3):
                AA[(2 * p1 + q) * n + ii, (2 * p2 + q) * n + ii] += ((1.0 if p1 == p2 else 0.0) - 1 / 3) / 0.05 ** 2
    return AA


def reader_settle(old):
    base = sys.modules['read']

    def settle(self, lay, T, sure, order, rounds, lam=1e-3):
        """../final/read.py's step 4."""
        if mapped(self.pl) is None or planes(self.img) is None:
            return old(self, lay, T, sure, order, rounds, lam)
        pick = np.flatnonzero((sure > 0).ravel())
        if len(pick) > 24000:
            pick = np.sort(np.random.default_rng(1).permutation(pick)[:24000])        # in their order on the picture they are quicker to look up
        i, j = np.unravel_index(pick, (SIDE, SIDE))
        u, v, t, w = j + 0.5, i + 0.5, T[i, j], sure[i, j]
        self.pl.set(max(order, self.pl.order))
        g, since = None, 1.0
        P = base.terms((u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2), self.pl.order)
        n = P.shape[1]
        for r in range(rounds):
            X = base.around(self.img, self.pl, u, v)
            f = base.solve(X, t, w, lam)
            res = t - base.use(f, X)
            if since > STILL:                                           # how the photo changes from place to place is the same a hundredth of a cell further on
                g, since = base.around(self.img, self.pl, u, v, slope=0.12), 0.0
            s = tilts(*g, f[0].reshape(3, -1, 3))
            var = np.average(res ** 2, 0, w)
            AA, Ab = smooth(P, s, res, w[:, None] / var)
            d = solved(held_together(AA, n), Ab).reshape(3, 2, n)
            self.pl.coef += d
            e = P @ d.reshape(6, -1).T
            moved = float(np.sqrt(np.mean(np.square(e - e.mean(0)))))
            since += moved
            self.say(f'places, order {self.pl.order}: moved {moved:.4f} cells, left over {np.sqrt(var).round(3).tolist()}')
            if moved < 0.003:
                break
        return moved
    return settle


STILL = 0.                                                            # cells: so far the places may move before the slopes of the photo are looked up again.  .03 saves half a second and loses
                                                                      # a thousandth of the bits, so it is not used


def known_looks(old):
    base = sys.modules['read']

    def looks(self, pl, slopes=False):
        """../reader/places.py's, but the slopes round the known cells are kept while the places have moved by less than STILL."""
        if mapped(pl) is None or planes(self.img) is None:
            return old(self, pl, slopes)
        if self.seen[0] is not pl:
            self.seen = [pl, base.around(self.img, pl, self.u, self.v), None if self.more is None else base.around(self.img, pl, *self.more[:2]), None]
        if slopes and self.seen[3] is None:
            here, kept = np.stack([q for p in range(3) for q in pl(self.u, self.v, p)]), getattr(self, 'kept', None)
            size = np.hypot(*(np.diff(q) for q in pl(np.array([SIDE / 2, SIDE / 2 + 1] * 8), np.full(16, SIDE / 2), 1)))[0]
            if kept is None or kept[0] is not self.img or np.sqrt(np.mean((kept[1] - here) ** 2) * 2) > STILL * size:
                kept = self.kept = self.img, here, base.around(self.img, pl, self.u, self.v, slope=0.12)
            self.seen[3] = kept[2]
        return self.seen[1:]
    return looks


def pooled(parts):
    """The sums of several parts of the lines, each about its own means -> of all of them together."""
    n = sum(p[0] for p in parts)
    mx, mt = (sum(p[0] * p[k] for p in parts) / n for k in (1, 2))
    G = sum(p[3] + p[0] * np.outer(p[1] - mx, p[1] - mx) for p in parts)
    F = sum(p[4] + p[0] * np.outer(p[1] - mx, p[2] - mt) for p in parts)
    return mx, mt, G, F


def known_teach(old):
    def teach(self, X, X2, who):
        """../reader/places.py's.  The fits are made four times over, each without a quarter of the cells: the sums of each quarter are worked out once."""
        outside = np.flatnonzero(~who)
        h = None if not len(outside) else int(self.part[outside[0]])
        if h is not None and not np.array_equal(who, self.part != h):
            return old(self, X, X2, who)
        kept = getattr(self, 'taught', None)
        if kept is None or kept[0] is not X or kept[1] is not X2 or kept[2] is not self.more:
            parts = [((self.part == q).sum(), *gram(X[self.part == q], self.t[self.part == q])) for q in range(int(self.part.max()) + 1)]
            if self.more is not None:
                parts.append((self.more[3].sum(), *gram(X2, self.more[2], self.more[3])))
            kept = self.taught = X, X2, self.more, parts
        mx, mt, G, F = pooled([p for q, p in enumerate(kept[3]) if q != h])
        G[np.diag_indices(len(G))] += (1e-2 if self.more is None else 1e-3) * np.trace(G) / len(G)
        return solved(G, F), mx, mt
    return teach


def known_guesses(old):
    def guesses(self, T, sure):
        old(self, T, sure)
        o = np.lexsort(self.more[:2])
        self.more = tuple(a[o] for a in self.more)
    return guesses


def known_slopes(old):
    base = sys.modules['read']

    def slopes(self, pl, who):
        X, X2, g = self.looks(pl, True)
        f = self.teach(X, X2, who)
        return self.t - base.use(f, X), tilts(*g, f[0].reshape(3, -1, 3))
    return slopes


def known_surface(old):
    def surface(self, res, G, who, order):
        P = sys.modules['frame'].terms(self.a, self.b, order)[who]
        AA, Ab = smooth(P, G[who], res[who], np.broadcast_to(1 / np.mean(res[who] ** 2, 0), (len(P), 3)))
        return solved(held_together(AA, P.shape[1]), Ab).reshape(3, 2, -1)
    return surface


def known_sums(old):
    def sums(self, res, G, who):
        s, r, u, v = f32(G[who].sum(2)), f64(res[who]), f64(self.u[who]), f64(self.v[who])
        w, AA, Ab = f64(1 / np.mean(r ** 2, 0)), np.empty((2 * NET * NET,) * 2), np.empty(2 * NET * NET)
        LIB.net_sums(L(len(u)), at(u), at(v), at(s), at(r), at(w), at(AA), at(Ab))
        return AA, Ab
    return sums


def known_search(old):
    places = sys.modules['places']

    def search(self, pl, who, see, far, step, order, loose, way, blocks=15, wide=17):
        """../reader/places.py's, all patches in one go."""
        o = np.arange(-far, far + 1e-6, step)
        z = (np.arange(blocks) + .5) * SIDE / blocks
        mid = np.stack([np.tile(z, blocks), np.repeat(z, blocks)], 1)
        n, k = len(mid), np.arange(len(mid))
        fit, few, t, u, v, who_ = np.empty((n, len(o), len(o)), np.float32), np.empty(n), f32(self.t), f64(self.u), f64(self.v), np.ascontiguousarray(who, np.uint8)
        LIB.patches(L(n), L(len(u)), c_int(len(o)), at(see), at(t), at(u), at(v), at(who_), at(mid), D(1.5 * wide), at(fit), at(few))
        a, b = np.divmod(fit.reshape(n, -1).argmax(1), len(o))
        e = np.arange(len(o))
        away = np.maximum(abs(e - a[:, None])[:, :, None], abs(e - b[:, None])[:, None]) * step >= min(1.5, far)
        rest = np.where(away, fit, -np.inf).max((1, 2))
        trust = (fit[k, a, b] - np.where(away.any((1, 2)), np.maximum(rest, 0), 0)) * np.sqrt(3 / few)
        moved = np.empty((n, 2))
        for way_, (at_, line) in enumerate(((b, fit[k, a]), (a, fit[k, :, b]))):
            inside = (at_ > 0) & (at_ < len(o) - 1)
            q = np.clip(at_, 1, len(o) - 2)
            l, m, r = line[k, q - 1], line[k, q], line[k, q + 1]
            moved[:, way_] = o[at_] + np.where(inside, np.clip((l - r) / (2 * (l - 2 * m + r) - 1e-9), -.5, .5), 0) * step
        w = np.clip(trust - 1, 0, 3) + 1e-3
        if way == 'net':
            P, hold, soft = places.on_net(*mid.T), (step / 4) ** 2 / loose ** 2 * places.ROUGH + 1e-6 * np.eye(NET * NET), .3
        else:
            P, hold, soft = places.frame.terms((mid[:, 0] - SIDE / 2) / (SIDE / 2), (mid[:, 1] - SIDE / 2) / (SIDE / 2), order), 1e-3, .15
            hold = hold * np.eye(P.shape[1])
        keep = w.copy()
        for _ in range(30):
            c = solved(P.T @ (P * keep[:, None]) + hold, P.T @ (keep[:, None] * moved))
            off = np.hypot(*(moved - P @ c).T)
            keep = w / (1 + (off / soft) ** 2) ** 2
        if who.all():
            self.say(f'search, up to {far} cells, {way}: patches moved by {np.sqrt((moved ** 2).sum(1).mean()):.2f} cells, {(off < .3).mean():.2f} of them agree with the {way if way == "net" else f"surface of order {order}"} to {np.median(off):.3f}')
        return pl.copy(c.T.reshape(2, NET, NET)) if way == 'net' else pl.smooth(c.T, order)
    return search


# ------------------------------------------------------------------------------------------------ the four sides

def frame_patches(old):
    from scipy import ndimage as ndi

    def patches(small, step, soft=2.5):
        """../final/frame.py's.  The furthest point of a patch in some way is the first or the last of a row."""
        found, small = [], f32(small)
        for share in (0.75, 0.65, 0.85, 0.55):
            if share == 0.75:
                sm = softened(small, soft)
                top = np.percentile(sm, 97)
            lab, n = ndi.label(sm < share * top)
            for k, sl in enumerate(ndi.find_objects(lab), 1):
                h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
                if min(h, w) < 0.15 * min(sm.shape) or max(h, w) > 1.7 * min(h, w):
                    continue
                if sl[0].start == 0 or sl[1].start == 0 or sl[0].stop == sm.shape[0] or sl[1].stop == sm.shape[1]:
                    continue
                part = ndi.binary_fill_holes(lab[sl] == k)
                rows = np.flatnonzero(part.any(1))
                yy = np.repeat(rows, 2) + sl[0].start
                xx = np.stack([part[rows].argmax(1), w - 1 - part[rows, ::-1].argmax(1)], 1).ravel() + sl[1].start
                pts = []
                for a in np.deg2rad(np.arange(0, 90, 5)):
                    c, s = np.cos(a), np.sin(a)
                    p, q = c * xx + s * yy, -s * xx + c * yy
                    P = np.array([[xx[i], yy[i]] for i in (np.argmax(-p - q), np.argmax(p - q), np.argmax(p + q), np.argmax(q - p))], float)
                    pts.append((0.5 * abs(sum(P[i, 0] * P[(i + 1) % 4, 1] - P[(i + 1) % 4, 0] * P[i, 1] for i in range(4))), P))
                area, P = max(pts, key=lambda t: t[0])
                if area and 0.9 < part.sum() / area < 1.18:
                    found.append((area, P * step))
        return found
    return patches


def softened(a, sigma):
    """ndi.gaussian_filter for 32-bit numbers"""
    a, (r, w), out = f32(a), bell(sigma), np.empty(a.shape, np.float32)
    LIB.soften(at(a), L(a.shape[0]), L(a.shape[1]), c_int(r), at(w), at(out))
    return out


def frame_sides(old):
    frame = sys.modules['frame']
    from scipy.optimize import least_squares
    last = [None, None]

    def sides(lum, corners, reach):
        """../final/frame.py's, the 240 lines across a side in one go; and the photo is smoothed once."""
        H, W = lum.shape
        a, b = corners[1] - corners[0], corners[2] - corners[1]
        if a[0] * b[1] - a[1] * b[0] < 0:
            corners = corners[::-1]
        m0 = np.mean([np.linalg.norm(corners[(i + 1) % 4] - corners[i]) for i in range(4)]) / SIDE
        if last[0] is None or last[0]() is not lum:
            last[:] = weakref.ref(lum, lambda _: last.__setitem__(1, None)), softened(lum, 1.0)
        soft = last[1]
        centre, half = ((W - 1) / 2, (H - 1) / 2), np.hypot(W, H) / 2
        want = np.array([[0, 0], [SIDE, 0], [SIDE, SIDE], [0, SIDE]], float)

        def straight(x, y, k1):
            xc, yc = x - centre[0], y - centre[1]
            q = 1 + k1 * (xc * xc + yc * yc) / half ** 2
            return xc * q / 1000, yc * q / 1000
        pl, t = None, np.linspace(0.02, 0.98, 240)[:, None]
        for turn in range(3):
            s = np.arange(reach * m0, -5 * m0, -0.25)
            pts, side = [], []
            for k in range(4):
                a, b = corners[k], corners[(k + 1) % 4]
                if pl is None:
                    p, along = a + t * (b - a), np.broadcast_to(b - a, (240, 2))
                else:
                    q = want[k] + (t + np.array([[-.01, 0, .01]]))[:, :, None] * (want[(k + 1) % 4] - want[k])
                    x, y = pl.coarse(q[..., 0], q[..., 1])
                    p, along = np.stack([x[:, 1], y[:, 1]], 1), np.stack([x[:, 2] - x[:, 0], y[:, 2] - y[:, 0]], 1)
                along = along / np.linalg.norm(along, axis=1)[:, None]
                out = np.stack([along[:, 1], -along[:, 0]], 1)
                line = spots(soft, (p[:, :1] + s * out[:, :1]).ravel(), (p[:, 1:] + s * out[:, 1:]).ravel()).reshape(240, len(s)).astype(float)
                white, dark = np.median(line[:, :max(4, int(min(4, reach - 1) * m0))], 1), line.min(1)
                level = (white + dark) / 2
                below = line < level[:, None]
                i = below.argmax(1)
                ok = ~((white < 1.3 * dark) | ~below.any(1) | (i == 0))
                r, i = np.flatnonzero(ok), i[ok]
                l0, l1 = line[r, i - 1], line[r, i]
                pts.append(p[r] + (s[i - 1] + (s[i] - s[i - 1]) * (l0 - level[r]) / (l0 - l1))[:, None] * out[r])
                side.append(np.full(len(r), k))
            pts, side = np.concatenate(pts), np.concatenate(side)
            if np.bincount(side, minlength=4).min() < 120:
                return None
            if pl is None:
                H0 = frame.homography(np.stack(straight(corners[:, 0], corners[:, 1], 0.0), -1), want)
                q0 = np.append((H0 / H0[2, 2]).ravel()[:8], 0.0)

            def miss(q):
                M = np.append(q[:8], 1.0).reshape(3, 3)
                xs, ys = straight(pts[:, 0], pts[:, 1], q[8])
                w = np.stack([xs, ys, np.ones_like(xs)], -1) @ M.T
                u, v = w[:, 0] / w[:, 2], w[:, 1] / w[:, 2]
                return np.where(side == 0, v, np.where(side == 1, u - SIDE, np.where(side == 2, v - SIDE, u)))
            fit = least_squares(miss, q0, x_scale=np.append(np.abs(q0[:8]) + 1e-3, 0.01), loss='soft_l1', f_scale=0.3)
            try:
                pl = frame.Places(np.linalg.inv(np.append(fit.x[:8], 1.0).reshape(3, 3)), fit.x[8], centre, half)
            except np.linalg.LinAlgError:
                return None
            q0, reach = fit.x, 4
        x, y = pl.coarse(np.array([SIDE / 2 - 20, SIDE / 2 + 20]), np.array([SIDE / 2] * 2))
        return pl, float(np.hypot(x[1] - x[0], y[1] - y[0]) / 40), float(np.median(np.abs(miss(fit.x))) * 1.48)
    return sides


# ------------------------------------------------------------------------------------------------ the first guesses

def likely(c, s, scale, at_, each, prior=None, tail=True, level=None, bits=None):
    """chances() of ../final/pixels.py for one colour: how likely each of M levels is, or with bits (M, b) soft guesses at each bit.
    c: the answers, s: how far off they may be, squared.  -> p, the level to be expected, how unsure it is, squared; or the guesses."""
    n, M = len(c), len(at_)
    c, s, a, e, l = f32(c), f32(s), f32(at_), f32(1 / each), f32(.5 * np.log(each))
    prior, level = None if prior is None else f64(prior), None if level is None else f32(level)
    if bits is None:
        p, mu, va, out, b, side = np.empty((n, M), np.float32), np.empty(n), np.empty(n), None, 0, None
    else:
        p = mu = va = None
        side = i32(bits)
        b = side.shape[1]
        out = np.empty((n, b), np.float32)
    LIB.likely(L(n), c_int(M), at(c), at(s), D(scale), at(a), at(e), at(l), c_int(tail), at(prior), at(level), at(p), at(mu), at(va), c_int(b), at(side), at(out))
    return (p, mu, va) if bits is None else out


def sides(b):
    """(levels, b): the bits of each level."""
    G = sys.modules['cellcode'].gray(b)[0]
    return (G[:, None] >> np.arange(b - 1, -1, -1)) & 1


def guess_init(old):
    def __init__(self, lay, c, y_known, sym_known, y_all, rounds=12):
        M = lay.M[c]
        mu = f64([y_known[sym_known == k].mean() for k in range(M)])
        va, y = np.full(M, np.mean((y_known - mu[sym_known]) ** 2)), f32(y_all[::max(1, len(y_all) // 40000)])
        LIB.mixture(L(len(y)), at(y), c_int(M), at(mu), at(va), c_int(rounds))
        self.mu, self.va, self.lay, self.c = mu, va, lay, c
    return __init__


def guess_chance(old):
    def chance(self, y):
        return likely(y, np.ones(len(y)), 1, self.mu, self.va, tail=False, level=self.mu)[0]
    return chance


def reader_answers(old):
    def answers(self, lay, T, sure, blocks=1):
        """../final/read.py's.  The parts of the picture that it learns from overlap, so the sums are worked out once for each piece that belongs to the same parts."""
        if blocks == 1 or blocks % 2 == 0:
            return old(self, lay, T, sure, blocks)
        base = sys.modules['read']
        if self.X is None:
            self.X = base.around(self.img, self.pl, *base.middles(np.ones((SIDE, SIDE), bool)))
        X, t, w = self.X, f32(T.reshape(-1, 3)), sure.ravel()
        i, j = np.divmod(np.arange(N), SIDE)
        part, size = np.random.default_rng(2).integers(0, 2, N), SIDE / blocks
        z = (np.arange(SIDE) + .5) / size + .5                          # part a learns from z between a and a + 2, not from a and a + 2 themselves
        piece, many, whose = 2 * np.floor(z).astype(int) + (z % 1 > 0), 2 * blocks + 3, ((np.arange(SIDE) + .5) / size).astype(int)
        if ((np.arange(SIDE) + .5) % size == 0).any():
            return old(self, lay, T, sure, blocks)
        key = np.where(w > 0, (piece[i] * many + piece[j]) * 2 + part, -1)
        order = np.argsort(key, kind='stable')
        cut = np.searchsorted(key[order], np.arange(2 * many ** 2 + 1))
        sums = {}
        for k in range(2 * many ** 2):
            l = order[cut[k]:cut[k + 1]]
            if len(l):
                sums[k] = w[l].sum(), *gram(X[l], t[l], w[l])
        out = np.zeros((N, 3))
        for a in range(blocks):
            for b in range(blocks):
                mine = (whose[i] == a) & (whose[j] == b)
                for h in (0, 1):
                    mx, mt, G, F = pooled([sums[k] for p in range(2 * a + 1, 2 * a + 4) for q in range(2 * b + 1, 2 * b + 4) for k in [(p * many + q) * 2 + 1 - h] if k in sums])
                    G[np.diag_indices(len(G))] += 3e-4 * np.trace(G) / len(G)
                    q = np.flatnonzero(mine & (part == h))
                    out[q] = base.use((solved(G, F), mx, mt), X[q])
        return out.reshape(SIDE, SIDE, 3)
    return answers


def lean_repeat(old):
    base, glass = sys.modules['read'], sys.modules['glass']

    def repeat(rd, T):
        """../reader/lean.py's."""
        if planes(rd.img) is None:
            return old(rd, T)
        u, v = base.middles(np.ones((SIDE, SIDE), bool))
        on = (np.minimum(glass.I, glass.J) >= 2) & (np.maximum(glass.I, glass.J) < SIDE - 2)
        some = np.flatnonzero(on)[::5]
        X = base.around(rd.img, rd.pl, u[some], v[some], reach=2.0, K=11)
        mx, _, G, _ = gram(X, X[:, :0])
        from scipy.linalg import eigh
        V = f32(eigh(G / (len(X) - 1), subset_by_index=[G.shape[0] - 130, G.shape[0] - 1], check_finite=False)[1])
        del X
        Z, mx = np.empty((N, 130), np.float32), f32(mx)
        for s in range(0, N, 10000):
            Z[s:s + 10000] = (base.around(rd.img, rd.pl, u[s:s + 10000], v[s:s + 10000], 2.0, 11) - mx) @ V
        Z /= f32(np.sqrt(gram(Z, Z[:, :0], on)[2].diagonal() / on.sum()))
        T, part, left = T.reshape(-1, 3), np.random.default_rng(1).integers(0, 2, N), np.zeros((N, 3))
        halves = [gram(Z, T, on & (part == h)) for h in (0, 1)]
        for h in (0, 1):
            zx, zt, G, F = halves[1 - h]
            G[np.diag_indices(len(G))] += 1e-4 * np.trace(G) / len(G)
            q = part == h
            left[q] = T[q] - base.use((solved(G, F), zx, zt), Z[q])
        size, sums = 4096, np.empty((2, 3, 40, SIDE))
        f = np.arange(size // 2 + 1) / size
        LIB.repeats(at(f32(left * on[:, None])), at(Z), c_int(130), c_int(40), at(sums))
        sums = sums.reshape(2, 120, SIDE)
        power = np.abs(np.fft.rfft(sums - sums.mean(2, keepdims=True), size)) ** 2 / (sums.var(2, keepdims=True) * SIDE)
        both = np.minimum(*power.sum(1))
        both[f < 0.02] = 0
        k = int(np.argmax(both))
        return f[k], both[k] / 120
    return repeat


def reader_judge(old):
    base = sys.modules['read']

    def judge(self, lay, Y):
        kn, da = lay.known, lay.data
        llr = np.empty(lay.nbits, np.float32)
        T, sure = np.zeros((SIDE, SIDE, 3)), np.ones((SIDE, SIDE))
        at_, errs = 0, []
        for c, b in enumerate(lay.b):
            y, yk, sym = Y[:, :, c][da], Y[:, :, c][kn], lay.known_sym[:, :, c][kn]
            g = base.Guess(lay, c, yk, sym, y)
            one = np.ones(len(y), np.float32)
            llr[at_:at_ + lay.nd * b] = np.clip(likely(y, one, 1, g.mu, g.va, tail=False, bits=sides(b)), -69, 69).ravel()
            _, mu, var = likely(y, one, 1, g.mu, g.va, tail=False, level=lay.level[c])
            at_ += lay.nd * b
            T[:, :, c][da] = mu
            T[:, :, c][kn] = lay.level[c][sym]
            sure[da] *= np.exp(-var * (lay.M[c] - 1) ** 2 * 2)
            errs.append(float(np.mean(np.argmax(g.chance(yk), 1) != sym)))
        llr = llr[lay.perm] * (1 - 2.0 * lay.scramble)
        return np.clip(llr, -base.CLIP, base.CLIP), T, sure, errs
    return judge


def reader_bend(old):
    base = sys.modules['read']
    from scipy.interpolate import PchipInterpolator
    from scipy.linalg import eigh

    def bend(self, lay, T, sure):
        """../final/read.py's step 5.  The levels of the neighbours are 76 numbers for each of 40,000 cells; the big matrix of the light's slow change is made of them in parts."""
        q = numbers(self)
        if q is None or q[1] != 0:
            return old(self, lay, T, sure)
        inside = np.zeros((SIDE, SIDE), bool)
        inside[8:-8, 8:-8] = True
        pick = np.random.default_rng(3).permutation(np.flatnonzero(inside.ravel()))[:40000]
        i, j = np.unravel_index(pick, (SIDE, SIDE))
        R, K_, n = 2, 12, len(pick)
        near = np.lib.stride_tricks.sliding_window_view(T, (2 * R + 1, 2 * R + 1), (0, 1))[i - R, j - R].transpose(0, 2, 3, 1)
        A = f32(np.concatenate([near.reshape(n, -1), np.ones((n, 1))], 1))
        P = base.terms((j + .5 - SIDE / 2) / (SIDE / 2), (i + .5 - SIDE / 2) / (SIDE / 2), 4)[:, 1:]
        P_ = f32(P)
        AA = (A.T @ A).astype(float) + 1e-2 * np.eye(A.shape[1])
        inv, m = np.linalg.inv(AA), P.shape[1]
        S = np.diff(np.eye(K_), 2, axis=0)
        fine, curves, off = np.linspace(0, 1, 257), [], []
        plane = self.v.a
        light0 = self.lightness(j + 0.5, i + 0.5)
        for p in range(3):
            x, y = self.pl(j + 0.5, i + 0.5, p)
            if not (np.isfinite(x).all() and np.isfinite(y).all()):     # the C would look outside the photo: -ffast-math drops its own line against that
                return old(self, lay, T, sure)
            v = np.empty(n)
            LIB.spots8(c_void(plane.ctypes.data + p), L(plane.shape[0]), L(plane.shape[1]), L(plane.strides[0]), L(n), at(f64(x)), at(f64(y)), at(v))
            now = sys.modules['cellcode'].decode_srgb(v) if self.curve is None else np.interp(v, self.curve[0], self.curve[1][p])
            g = light0[:, p]
            lo, hi = np.percentile(v, [0.3, 99.7])
            kn = np.linspace(lo, hi, K_)
            idx = np.clip(np.searchsorted(kn, v) - 1, 0, K_ - 2)
            fr = np.clip((v - kn[idx]) / (kn[1] - kn[0]), -0.5, 1.5)
            pos, fr_, B_mean = i32(idx), f32(fr), np.bincount(idx, 1 - fr, K_) + np.bincount(idx + 1, fr, K_)
            middle, shown = B_mean / n, now - now.mean()
            pin = middle - now.mean() / now.var() * ((np.bincount(idx, (1 - fr) * shown, K_) + np.bincount(idx + 1, fr * shown, K_)) / n)
            blend = lambda q: q[idx] * (1 - fr) + q[idx + 1] * fr
            a_, m_ = A.shape[1], P.shape[1]
            for _ in range(12):
                g_ = f32(g)
                AD, DD, mean = np.empty((a_, K_)), np.empty((K_, K_)), np.empty(K_)
                LIB.bent_sums(L(n), c_int(K_), c_int(a_), at(pos), at(fr_), at(g_), at(A), at(AD), at(DD), at(mean))
                fits = inv @ AD
                left = DD - AD.T @ fits
                all_ = DD - n * np.outer(mean, mean)
                q = eigh(left + 1e-3 * np.trace(all_) / K_ * S.T @ S + base.PIN * n * np.outer(pin, pin), all_ + 1e-6 * np.trace(all_) * np.eye(K_), subset_by_index=[0, 0])[1][:, 0]
                q = q * np.sign(shown @ blend(q))
                light, fit, CC, right = np.empty(n, np.float32), np.empty(n, np.float32), np.empty((m_ + a_,) * 2), np.empty(m_ + a_)
                LIB.bent_fit(L(n), c_int(a_), c_int(m_), at(pos), at(fr_), at(g_), at(A), at(P_), at(f32(q)), at(f32(fits @ q)), at(light), at(fit), at(CC), at(right))
                res = light - fit
                CC[:m_, :m_] += 1e-2 * np.eye(m_)
                CC[m_:, m_:] = AA
                d = np.linalg.solve(CC, right)[:m_]
                Pd = P @ d
                g = g * np.exp(np.clip(Pd, -.5, .5))
                if np.abs(Pd).max() < .003:
                    break
            off.append(float(np.std(res) / np.std(light)))
            q = np.maximum.accumulate(q * now.std() / blend(q).std())
            up, dn = (q[-1] - q[-2]) / (kn[1] - kn[0]), (q[1] - q[0]) / (kn[1] - kn[0])
            knots = np.linspace(0, 1, 18)
            curves.append(PchipInterpolator(knots, np.where(knots < lo, q[0] + (knots - lo) * dn, np.where(knots > hi, q[-1] + (knots - hi) * up, np.interp(knots, kn, q))))(fine))
        self.curve = fine, np.maximum(np.stack(curves), 1e-4)
        self.say(f'tone curve: what the levels do not explain {np.round(off, 3).tolist()} of how much the light varies')
        self.level_out()
    return bend


# ------------------------------------------------------------------------------------------------ the single pixels

class Slow:
    """slow(u, v) of ../final/pixels.py for every pixel, worked out for those that are asked for: 24 bytes a pixel that need not be held."""

    def __init__(self, u, v):
        self.u, self.v, self.shape, self.dtype = u, v, (len(u), 6), np.dtype(np.float32)

    def __len__(self):
        return len(self.u)

    def __getitem__(self, k):
        rows, more = (k[0], k[1:]) if isinstance(k, tuple) else (k, ())
        a = sys.modules['pixels'].slow(np.atleast_1d(self.u[rows]).astype(float), np.atleast_1d(self.v[rows]).astype(float))
        a = a[0] if np.ndim(self.u[rows]) == 0 else a
        return a[(slice(None),) * (a.ndim - 1) + more] if more else a

    def __array__(self, dtype=None, copy=None):
        return self[:] if dtype is None else self[:].astype(dtype)


class Steps:
    """How far each pixel is off, across (0) or down (1), as steps of the tables: worked out for those that are asked for."""

    def __init__(self, src, p, way):
        self.src, self.u, self.v, self.home, self.way, self.shape, self.dtype = src, p['u'], p['v'], p['home'], way, (len(p['home']), src.V), np.dtype(np.int16)

    def __len__(self):
        return len(self.home)

    def __getitem__(self, k):
        rows, more = (k[0], k[1:]) if isinstance(k, tuple) else (k, ())
        u, v, h = (np.atleast_1d(a[rows]) for a in (self.u, self.v, self.home))
        a = self.src.seat(u, v, h)[1 + self.way]
        a = a[0] if np.ndim(self.home[rows]) == 0 else a
        return a[(slice(None),) * (a.ndim - 1) + more] if more else a

    def __array__(self, dtype=None, copy=None):
        return self[:] if dtype is None else self[:].astype(dtype)


DICE = 3                                                              # ../final/pixels.py's; another number for a fair comparison: which pixels are drawn to learn from is luck
READERS = []                                                          # of which photos there are pixels


def shot_init(old):
    pixels, base = sys.modules['pixels'], sys.modules['read']
    from scipy import ndimage as ndi

    def __init__(self, rd):
        """../final/pixels.py's.  The places of all camera pixels are not held at any time: they are worked out row by row, once to count the pixels of each cell and once to put them there."""
        self.raw = rd.sites is not None
        READERS.append(weakref.ref(rd))
        pl = rd.pl
        H, W = (rd.sites[0] if self.raw else rd.v).shape[:2]
        c = pixels.edges(pl) if hasattr(pixels, 'edges') else np.array([[-1.5, -1.5], [SIDE + 1.5, -1.5], [SIDE + 1.5, SIDE + 1.5], [-1.5, SIDE + 1.5]])
        x, y = pl(c[:, 0], c[:, 1], 1)
        x0, x1, y0, y1 = max(0, int(x.min())) // 2 * 2, min(W, int(x.max()) + 2), max(0, int(y.min())) // 2 * 2, min(H, int(y.max()) + 2)
        self.cut, h, w = np.s_[y0:y1, x0:x1], y1 - y0, x1 - x0
        q = None if self.raw else numbers(rd, self.cut)
        if q is None and not (self.raw and rd.sites[0].dtype == np.float32 and rd.sites[1].dtype == np.uint8) or type(self).back is not pixels.Shot_back:
            return old(self, rd)
        even = i = f = None
        if rd.even is not None:
            even, i, f = f32(rd.even.a[:, x0:x1]), i32(rd.even.i[y0:y1]), f32(rd.even.f[y0:y1].ravel())
        self.parts, self.rng, fold = [], np.random.default_rng(DICE), 1
        if not self.raw:
            mx, my = pl(np.array([SIDE / 2 - 1, SIDE / 2 + 1]), np.full(2, SIDE / 2), 1)
            fold = max(1, int(np.hypot(mx[1] - mx[0], my[1] - my[0]) / 2 / pixels.NEAR))
        at_ = None
        for p in range(3) if self.raw else range(4 if fold < 2 else 1):
            if at_ is None or self.raw:
                at_ = [f64(ndi.spline_filter(np.pad(a, 12, mode='edge'), 3, mode='nearest')) for a in coarse_back(pl, p if self.raw else 1, x0, x1, y0, y1)]
                if not (np.isfinite(at_[0]).all() and np.isfinite(at_[1]).all()):   # the same; the old one leaves such pixels aside
                    return old(self, rd)
            if self.raw:
                s, colour = rd.sites
                site, sstep, col, cstep = c_void(s[y0:, x0:].ctypes.data), s.strides[0] // 4, c_void(colour[y0:, x0:].ctypes.data), colour.strides[0]
                more = None, c_int(0), L(0), None, c_float(1)
            else:
                site, sstep, col, cstep = None, 0, None, 0
                more = c_void(q[0].ctypes.data), c_int(q[1]), L(q[4]), at(q[5]), c_float(q[6])
            known = at(at_[0]), at(at_[1]), L(at_[0].shape[1]), L(h), L(w), c_int(fold), c_int(p), col, L(cstep), site, L(sstep), *more, at(even), at(i), at(f), c_int(pixels.WIDE), c_int(pixels.EDGE)
            many = np.zeros(pixels.NW, np.int64)
            LIB.pixels_of(*known, at(many), None, None, None, None)
            n, C = int(many.sum()), 1 if self.raw else 3
            to = np.cumsum(many) - many
            home, u, v, Y = np.empty(n, np.int32), np.empty(n, np.float32), np.empty(n, np.float32), np.empty((n, C), np.float32)
            LIB.pixels_of(*known, at(to), at(home), at(u), at(v), at(Y))
            self.parts.append(dict(home=home, u=u, v=v, P=Slow(u, v), Y=Y, many=C, var=None, W=None))
    return __init__


def lean_shot(old):
    lean, pixels = sys.modules['lean'], sys.modules['pixels']

    def __init__(self, rd):
        super(lean.Shot, self).__init__(rd)
        for p in self.parts:
            for k in 'uv':
                if p[k].dtype != np.float32:
                    p[k] = p[k].astype(np.float32)
    return __init__


def coarse_back(pl, p, x0, x1, y0, y1, step=8):
    """The first half of Shot.back: places in the photo -> places on the picture, for camera colour p, at every 8th pixel."""
    base = sys.modules['read']
    ys, xs = np.arange(y0 - step, y1 + 2 * step, step), np.arange(x0 - step, x1 + 2 * step, step)
    X, Y = [a.astype(float) for a in np.meshgrid(xs, ys)]
    c = np.array([[20., 20.], [SIDE - 20, 20], [SIDE - 20, SIDE - 20], [20, SIDE - 20]])
    px, py = pl(c[:, 0], c[:, 1], p)
    M = base.homography(np.stack([px, py], 1), c)
    q = np.stack([X, Y, np.ones_like(X)], -1) @ M.T
    u, v = q[..., 0] / q[..., 2], q[..., 1] / q[..., 2]
    for _ in range(8):
        uu, vv = np.clip(u, -6, SIDE + 6), np.clip(v, -6, SIDE + 6)
        fx, fy = pl(uu, vv, p)
        ax, ay = pl(uu + 0.5, vv, p)
        bx, by = pl(uu, vv + 0.5, p)
        ax, ay, bx, by = 2 * (ax - fx), 2 * (ay - fy), 2 * (bx - fx), 2 * (by - fy)
        det = ax * by - ay * bx
        ex, ey = X - fx, Y - fy
        u, v = uu + (by * ex - bx * ey) / det, vv + (ax * ey - ay * ex) / det
    return u, v


def shot_through(old):
    pixels = sys.modules['pixels']

    def through(self, src):
        """Looks at src from now on.  What each pixel sees is worked out when it is asked for."""
        if self.src is not src:
            self.src = src
            for p in self.parts:
                if src.grid is None:
                    p['seat'] = p['home']
                else:
                    p['seat'] = np.concatenate([src.seat(p['u'][s:s + 65536], p['v'][s:s + 65536], p['home'][s:s + 65536])[0] for s in range(0, max(1, len(p['home'])), 65536)])
                p['ku'], p['kv'], p['W'] = Steps(src, p, 0), Steps(src, p, 1), None
    return through


COARSE = []                                                           # the coarse bumps as sums of the fine ones
MOVE = {}


def finely(W):
    """The weights as learn() leaves them -> as C takes them: for each slow term (even, and six more) the numbers by colour of the pixel, bump across, bump down and colour of the cell."""
    pixels = sys.modules['pixels']
    if not COARSE:
        COARSE.append(np.linalg.lstsq(pixels.TF.astype(float), pixels.TC.astype(float), rcond=None)[0])
    M, C, a, b = COARSE[0], W.shape[1], NF * NF * 3, NC * NC * 3
    out = np.zeros((7, C, NF, 48), np.float32)
    out[0, :, :, :3 * NF] = W[:a].reshape(3 * NF, NF, C).transpose(2, 1, 0)
    flat = len(W) == a + 1
    if not flat:
        w = np.einsum('ak,ge,tpkec->tcagp', M, M, W[a:a + 6 * b].reshape(6, 3, NC, NC, C), optimize=True)
        out[1:, :, :, :3 * NF] = w.reshape(6, C, NF, 3 * NF)
    rest = np.zeros((7, C), np.float32)
    rest[:1 if flat else 7] = W[-1:] if flat else W[-7:]
    return out, rest


def classed(shot, p, W=None):
    """One class of pixels as C knows it, or None if somebody else has made the places or weights of the pixels in a way that C does not know."""
    pixels, src = sys.modules['pixels'], shot.src
    if type(shot).weights is not PLAIN.get('weights') or type(src) not in (pixels.Cells, pixels.Screen) or src.V > 15:
        return None
    P, ku = p['P'], p['ku']
    if not (P is None or isinstance(P, Slow) and P.u is p['u'] and P.v is p['v']) or not (isinstance(ku, Steps) and ku.src is src and ku.u is p['u']):
        return None
    if any(p[k].dtype != np.float32 or not p[k].flags.c_contiguous for k in ('u', 'v', 'Y')) or p['Y'].shape[1] != p['many'] or p['many'] not in (1, 3):
        return None
    even = NF * NF * 3 + 1
    if W is not None and len(W) != even and (P is None or len(W) != even + 6 * (NC * NC * 3 + 1)):       # weights that change over the picture in some other way
        return None
    grid, c = src.grid, Class()
    c.n, c.C, c.V, c.across, c.flat = len(p['home']), p['many'], src.V, src.across, P is None
    c.home, c.u, c.v, c.Y = (p[k].ctypes.data for k in ('home', 'u', 'v', 'Y'))
    c.s, c.down, c.over = (1, 0, 0) if grid is None else (grid.s, grid.down, grid.across)
    c.seat = None if grid is None else p['seat'].ctypes.data
    c.T, c.S, c.fT = pixels.TF.ctypes.data, pixels.TC.ctypes.data, pixels.FT.ctypes.data
    if W is not None:
        if p.get('for') is not W:
            p['for'], p['finely'] = W, finely(W)
        c.W, c.rest = (a.ctypes.data for a in p['finely'])
    return c


def cut(c, a, b):
    """The pixels a to b of a class."""
    q = Class()
    ctypes.memmove(ctypes.byref(q), ctypes.byref(c), ctypes.sizeof(q))
    q.keep, q.n = c, b - a
    q.home, q.u, q.v, q.Y, q.seat = c.home + 4 * a, c.u + 4 * a, c.v + 4 * a, c.Y + 4 * a * c.C, c.seat and c.seat + 4 * a
    return q


PLAIN = {}                                                            # the weights() that the quick functions stand for


MORE = 3.                                                             # shot_learn(): so many times the pixels ../trust/judge.py learns from: they are cheap now, and make up for what BLOCKS and BINS lose
BLOCKS, BINS = 12, 8                                                  # shot_learn(): in how many squares each way the picture is cut, for the slow terms, and a cell
FLAT = 20                                                             # and the cell, where there are no slow terms and so only one square


def shot_learn(old):
    def learn(self, X, E, most=80000, lam=1e-6, eager=1.0):
        if any(classed(self, p) is None for p in self.parts):
            return old(self, X, E, most, lam, eager)
        if not COARSE:
            finely(np.zeros((NF * NF * 3 + 1, 1), np.float32))
        X, E = f32(X), f32(E)
        for p in self.parts:
            c, n = classed(self, p), len(p['home'])
            pick = np.sort(self.rng.permutation(n)[:int(most * MORE)])
            if p['var'] is None:
                p['var'] = np.ones((n, p['many']), np.float32)
            w = f32(1 / p['var'][pick].mean(1))
            much = np.zeros_like(w)
            much[::3] = w[::3] * (len(pick) / len(w[::3]))
            fine, M = NF * NF * 3, f64(COARSE[0])
            all_ = fine + 1 if c.flat else fine + 6 * NC * NC * 3 + 7
            G, Y = np.empty((all_, all_)), np.empty((all_, p['many']))
            blocks = 1 if c.flat else BLOCKS
            bins = FLAT if c.flat else max(5, int(np.ceil(BINS / c.s)))
            LIB.lesson(ctypes.byref(c), L(len(pick)), at(pick), at(w), at(much), at(X), at(E), at(M), c_int(blocks), c_int(bins), c_int(all_), at(G), at(Y))
            G[np.diag_indices(all_)] += lam * np.trace(G) / all_
            W = solved(G, Y)
            p['W'] = W if p['W'] is None else p['W'] + eager * (W - p['W'])
    return learn


def looked(self, X, E, many):
    """The first half of noise(): for each class some pixels, what they should show and how far off that is; or None."""
    X, E = f32(X), f32(E)
    for p in self.parts:
        c = classed(self, p, p['W'])
        picked = np.sort(self.rng.permutation(len(p['home']))[:many])
        put, err = np.empty((len(picked), p['many']), np.float32), np.empty((len(picked), p['many']), np.float32)
        LIB.guess(ctypes.byref(c), L(len(picked)), at(picked), at(X), at(E), at(put), at(err))
        yield p, picked, put, p['Y'][picked] - put - err


def lean_noise(old):
    pixels = sys.modules['pixels']

    def noise(self, X, E, many=100000, chunk=15000):
        """../reader/lean.py's."""
        if any(classed(self, p, p['W']) is None for p in self.parts):
            return old(self, X, E, many, chunk)
        off = []
        for p, picked, puts, bad in looked(self, X, E, many):
            p['seen'] = []
            for put, o in zip(puts.T, bad.T.astype(float) ** 2):
                g = put if p['many'] == 1 else p['Y'][picked] @ pixels.LIGHT
                off.append((len(picked) / len(self.parts), np.log(o.mean())))
                o = np.minimum(o, 12 * o.mean())
                b = np.clip(np.searchsorted(np.quantile(g, np.linspace(0, 1, 9)), g) - 1, 0, 7)
                p['seen'].append((np.bincount(b, g, 8) / np.bincount(b, minlength=8), np.maximum(np.bincount(b, o, 8) / np.bincount(b, minlength=8), 0.05 * o.mean())))
        return sum(a * b for a, b in off) / sum(a for a, _ in off) / 2
    return noise


def judge_noise(old):
    pixels, judge = sys.modules['pixels'], sys.modules['judge']

    def noise(self, X, E, many=100000, chunk=15000):
        """../trust/judge.py's."""
        if judge.far(self) or type(self).var is not PLAIN.get('var') or any(classed(self, p, p['W']) is None for p in self.parts):
            return old(self, X, E, many, chunk)
        off, BLOCKS, FEW, OFF = [], judge.BLOCKS, judge.FEW, judge.OFF
        for p, picked, puts, bad in looked(self, X, E, many):
            C = p['many']
            u, v = p['u'][picked], p['v'][picked]
            n = BLOCKS if np.ptp(u) > SIDE / 2 and 'noise' not in OFF else 1
            block = np.clip((v / SIDE * n).astype(int), 0, n - 1) * n + np.clip((u / SIDE * n).astype(int), 0, n - 1)
            count = np.bincount(block, minlength=n * n) + FEW
            p['seen'], p['where'] = [], []
            light = None if C == 1 else p['Y'][picked] @ pixels.LIGHT
            r = np.empty((len(picked), 3)) if C == 3 and 'mix' not in OFF else None
            for c, (put, o) in enumerate(zip(puts.T, bad.T.astype(float) ** 2)):
                off.append((len(picked) / len(self.parts), np.log(o.mean())))
                g = put if C == 1 else light
                b = np.clip(np.searchsorted(np.quantile(g, np.linspace(0, 1, 9)), g) - 1, 0, 7)
                many_b = np.bincount(b, minlength=8)
                mid, f, grid = np.bincount(b, g, 8) / many_b, np.full(8, o.mean()), np.ones((n, n))
                by = np.interp(g, mid, f)
                for _ in range(1 if n == 1 else 4):
                    there = judge.spot(grid, u, v)
                    q = np.minimum(o / there, 12 * by)
                    f = np.maximum(np.bincount(b, q, 8) / many_b, .05 * q.mean())
                    by = np.interp(g, mid, f)
                    if n > 1:
                        q = np.minimum(o / (by * there), 12)
                        grid = grid * ((np.bincount(block, q, n * n) + FEW) / count).reshape(n, n)
                        grid /= grid.mean()
                p['seen'].append((mid, f))
                p['where'].append(grid.astype(np.float32))
                if r is not None:
                    va = by * judge.spot(p['where'][-1], u, v) if n > 1 else by
                    if self.band is not None:
                        va = va * np.exp(judge.bent(u, v) @ self.band[:, c])
                    r[:, c] = np.clip(bad[:, c] / np.sqrt(va), -3.5, 3.5)
            if r is not None:
                R = r.T @ r
                p['mix'] = np.linalg.inv(np.linalg.cholesky(R / np.sqrt(np.outer(np.diag(R), np.diag(R))))).astype(np.float32)
        return sum(a * b for a, b in off) / sum(a for a, _ in off) / 2
    return noise


def judge_spot(old):
    def spot(grid, u, v):
        n = len(grid)
        if n < 2:
            return old(grid, u, v)
        f = lambda x: np.clip(np.asarray(x, float), 0, SIDE) / SIDE * n - .5
        return spots(f32(grid), f(u), f(v)).astype(float)
    return spot


class Kept(ctypes.Structure):
    _fields_ = [('H', c_void), ('own', c_void), ('sum', c_void), ('much', c_float), ('wide', c_int)]


class Sums:
    """The big table G of ../final/pixels.py, what each number of a cell has to do with those of the cells round it: every pair once, in 16 bits (cells.c, pour()): 114 MB, not 218.
    Whoever reads it as an array gets the old one, made for him."""
    SIZE = 41 * 9 * 400

    def __init__(self, old=None):
        self.wide = sys.modules['pixels'].WIDE
        self.room = np.zeros(self.wide * self.SIZE + 32, np.float16)
        self.much, self.own, self.sum = None, np.zeros((self.wide ** 2, 3), np.float32), np.zeros((self.wide ** 2, 3), np.float32)
        self.c = Kept(self.room.ctypes.data + -self.room.ctypes.data % 64, self.own.ctypes.data, self.sum.ctypes.data, 1, self.wide)
        self.shape, self.dtype, self.ndim = (self.wide ** 2, 3, 123), np.dtype(np.float32), 3
        if old is not None:
            self.start(float(max(np.abs(old[:, c, c]).max() for c in range(3))))
            LIB.pour_in(self.given(), at(f32(old)))

    def start(self, most):
        """most: no sum will be bigger.  16 bits hold numbers up to 65504, and those from .00006 on with 11 digits, so there is room for a very careful guess."""
        if self.much is None:
            self.much = self.c.much = 60000 / max(most, 1e-30)

    def given(self):
        return ctypes.byref(self.c)

    def full(self):
        G = np.zeros(self.shape, np.float32)
        LIB.pour_out(self.given(), at(G))
        return G

    def __array__(self, dtype=None, copy=None):
        return self.full()

    def __getitem__(self, k):
        return self.full()[k]

    def __array_function__(self, what, types, args, kw):
        if what is np.zeros_like:
            return Sums()
        return what(*[np.asarray(a) if isinstance(a, Sums) else a for a in args], **kw)

    def __iadd__(self, more):
        more = summed(more)
        self.start(60000 / (more.much or 1))
        LIB.pour_over(more.given(), self.given())
        return self

    def view(self, *_):
        return self


def summed(G):
    return G if isinstance(G, Sums) else Sums(np.asarray(G))


def add_pixels(self, G, z, plain):
    """The pixels of a photo into G and z; those in some rows of cells only, if self.quick_rows says so [(from, to, whether to add them or only to say how far off each is)].  plain: as ../final/ does it, by brightness alone; otherwise with a map of the noise, a band and the colours taken apart."""
    pixels, src = sys.modules['pixels'], self.src
    screen = planes_ = None
    if src.grid is not None and getattr(src, 'planes', None) is not None:
        s = Planes()
        s.keep = [*src.planes, f32(src.X)]
        (s.mean, s.rest, s.slope, s.fd, s.fa, s.X), planes_ = (a.ctypes.data for a in s.keep), ctypes.byref(s)
        s.L, s.off, s.H, s.S = src.L, sys.modules['glass'].PAD - pixels.EDGE, src.planes[0].shape[1], src.planes[0].shape[2]
    elif src.grid is not None:
        s = Real()
        s.keep = [f32(src.mean), f32(src.rest), f32(src.slope), f32(src.X), i32(src.fd), i32(src.fa)]
        s.mean, s.rest, s.slope, s.X, s.fd, s.fa = (a.ctypes.data for a in s.keep)
        s.L, s.off, screen = src.L, sys.modules['glass'].PAD - pixels.EDGE, ctypes.byref(s)
    for k, p in enumerate(self.parts):
        c, C = classed(self, p, p['W']), p['many']
        mid, f = (f32(np.stack([q[e] for q in p['seen']])) for e in (0, 1))
        where = band = mix = None
        if not plain:
            if 'where' in p and len(p['where'][0]) > 1:
                where = f32(np.stack(p['where']))
            if self.band is not None:
                band = f32(self.band if C == 3 else self.band[:, k:k + 1])
            mix = f32(p['mix']) if 'mix' in p else None
        X = f32(src.X)
        if isinstance(G, Sums):
            # the weights h of a pixel make of the cells what it shows, so the sum of h h is about how much the pixels vary by how much the cells do (more than .03);
            # a cell is seen by the pixels of 25.  And room for the other photos and kinds of pixels, and for a bad guess
            least = min(float(f.min()), float(np.min(p['var']))) if where is None else float(f.min() * where.min())
            least *= 1 if band is None else float(np.exp(-np.abs(band).sum(0).max()))
            G.start(100 * 25 * np.bincount(p['home']).max() * C * float(p['Y'][::7].var()) / .03 / max(least, 1e-12))
            sums = None, G.given()
        else:
            sums = at(G), None
        rows = getattr(self, 'quick_rows', None)
        for a, b, add in rows or [(0, SIDE, True)]:
            a, b = (0, len(p['home'])) if rows is None else np.searchsorted(p['home'], [(a + pixels.EDGE) * pixels.WIDE if a > 0 else 0, (b + pixels.EDGE) * pixels.WIDE if b < SIDE else pixels.NW]).tolist()
            if a < b:
                LIB.add_up(ctypes.byref(cut(c, a, b)), screen, planes_, c_int(pixels.WIDE), c_int(0 if where is None else where.shape[1]), at(X), at(mid), at(f), at(where), at(band), at(mix),
                           c_void(p['var'].ctypes.data + 4 * C * a), *(sums if add else (None, None)), at(z))
    self.quick_done = rows


def able(self, G, z):
    yes = quick_enough(self, G, z)
    if not yes:
        unplaned(self.src)
    return yes


def unplaned(src):
    """For whoever wants what the screen shows in the old way after all."""
    if getattr(src, 'planes', None) is not None:
        glass, pixels = sys.modules['glass'], sys.modules['pixels']
        src.mean, src.rest, src.slope, src.fd, src.fa, src.L = glass.draw(src.grid, *src.drawn, pixels.FAST)
        src.mean, src.rest, src.planes = src.mean.reshape(-1, 3), src.rest.reshape(-1, 3), None


def quick_enough(self, G, z):
    return all(isinstance(a, Sums) or a.dtype == np.float32 and a.flags.c_contiguous for a in (G, z)) and not any(classed(self, p, p['W']) is None or p['var'].dtype != np.float32 for p in self.parts)


def screen_show(old):
    glass, pixels = sys.modules['glass'], sys.modules['pixels']

    def show(self, jt):
        """../final/pixels.py's.  What the screen shows is drawn twice, once with the known cells known and once as if they were not: the two differ only close to known cells.
        And if only the patch in the middle is looked at, only that is drawn."""
        plain = all(type(s).weights is PLAIN.get('weights') and type(s).var is PLAIN.get('var') and s.src is self and
                    all(isinstance(p['ku'], Steps) and p['P'] is None or isinstance(p['P'], Slow) for p in s.parts) for s in jt.shots)
        if not plain or self.V > 15 or max(jt.lay.M) > 16:
            self.planes = None
            return old(self, jt)
        g = self.grid
        fd, wd, fa, wa, L_ = g.both()
        H, S = len(fd), (len(fd) + 31) // 16 * 16
        i, j = np.divmod(jt.on, SIDE)
        room = int(np.ceil(5 * g.s)) + 2
        want = [int(x) for a, lo, hi in ((g.down, i.min(), i.max()), (g.across, j.min(), j.max())) for x in
                (max(0, np.floor(lo * g.s + a) - self.a - room), min(H, np.ceil((hi + 1) * g.s + a) - self.a + room))]
        want = want if jt.fixed.mean() > .5 else [0, H, 0, H]           # the photo shows some of the white round the picture too
        size = want[1] - want[0], want[3] - want[2]
        k = np.flatnonzero(jt.known)
        errors = jt.errors()
        errors[k] = 0
        off = np.zeros((glass.C, glass.C, 3), np.float32)
        off[glass.PAD:-glass.PAD, glass.PAD:-glass.PAD] = errors.reshape(SIDE, SIDE, 3)
        dice = f32(jt.rng.normal(size=(*size, 3)))
        sure = np.full((glass.C, glass.C), -1, np.int32)
        sure[k // SIDE + glass.PAD, k % SIDE + glass.PAD] = np.arange(len(k))
        mean, rest, slope = (np.zeros((n * 3, H, S), np.float16) for n in (1, 1, L_ * L_))
        X, E = np.zeros((H * H, 3), np.float32), np.zeros((H * H, 3), np.float32)
        for c, M in enumerate(jt.lay.M):
            num, t = glass.tables(g.rule[1], jt.lay.level[c])
            t = f32(np.append(t, t[-1]))
            LIB.drawn(c_int(c), c_int(M), c_int(H), c_int(L_), c_int(S), at(i32(want)), at(f32(jt.lay.level[c])), at(f32(num)), at(t), at(i32(fd)), at(f32(wd)), at(i32(fa)), at(f32(wa)), at(f32(jt.p[c])),
                      at(sure), c_int(len(k)), at(i32(jt.sym[k, c])), at(off), at(dice), at(X), at(E), at(mean), at(rest), at(slope))
        self.planes, self.L, self.drawn = (mean, rest, slope, i32(fd), i32(fa)), L_, (jt.p, jt.lay)
        self.mean = self.rest = self.slope = None
        self.X = jt.wide(np.stack([p @ l for p, l in zip(jt.p, jt.lay.level)], 1), 1)
        return X, E
    return show


# ---- which screen is it

def near_shares(g, start):
    """shares() of ../final/glass.py -> the first cell that each real pixel touches, its share of that and the seven after it, how many it touches at the most."""
    glass = sys.modules['glass']
    a, H = g.first()
    x = g.middle(np.arange(a, a + H), start) * glass.DRAWN - .5
    k = np.floor(x).astype(int)[:, None] + np.arange(-6, 8)
    w = glass.shape(g.rule[0], np.abs(x[:, None] - k), g.s / glass.DRAWN)
    w[(k < -glass.PAD * glass.DRAWN) | (k >= (SIDE + glass.PAD) * glass.DRAWN)] = 0
    w /= w.sum(1, keepdims=True)
    cell = (k >> 1) + glass.PAD
    lo = cell[:, 0]
    all_ = np.zeros((H, 16))
    np.add.at(all_, (np.repeat(np.arange(H), k.shape[1]), (cell - lo[:, None]).ravel()), w.ravel())
    used = np.abs(all_) > 1e-4
    first, last = used.argmax(1), 15 - used[:, ::-1].argmax(1)
    return lo + first, np.take_along_axis(all_, np.minimum(first[:, None] + np.arange(8), 15), 1), int((last - first).max()) + 1


def grid_both(old):
    glass = sys.modules['glass']

    def both(self):
        if self.rule[0] == 'lanczos' and self.s < 1.05 or glass.DRAWN != 2:              # it would reach further than is looked at here
            return old(self)
        (fd, wd, a), (fa, wa, b) = near_shares(self, self.down), near_shares(self, self.across)
        n = max(a, b)
        if n > 8:
            return old(self)
        return fd.astype(np.int32), np.ascontiguousarray(wd[:, :n], np.float32), fa.astype(np.int32), np.ascontiguousarray(wa[:, :n], np.float32), n
    return both


def look_left(old):
    glass, base = sys.modules['glass'], sys.modules['read']

    def left(self, grid, reach=2):
        """../final/glass.py's.  What the screen would show is worked out only for the real pixels that are looked at."""
        fd, wd, fa, wa, L_ = grid.both()
        s, n = grid.s, len(self.u)
        a, H = grid.first()
        nd, na = np.floor(self.v * s + grid.down).astype(int), np.floor(self.u * s + grid.across).astype(int)
        v, u = grid.middle(nd, grid.down), grid.middle(na, grid.across)
        kept = getattr(self, 'blend', None)
        if kept is None or kept[0] != grid.rule[1]:                     # the cells as what is blended: middle and spread, of the guesses and of those drawn by lot
            both = []
            for P in (self.P, self.lot):
                m = np.empty((glass.C, glass.C, 6), np.float32)
                for c, q in enumerate(P):
                    num = glass.tables(grid.rule[1], self.lay.level[c])[0]
                    m[:, :, c] = q @ num
                    m[:, :, c + 3] = q @ num ** 2 - m[:, :, c] ** 2
                both.append(m)
            kept = self.blend = grid.rule[1], both, f32(glass.tables(grid.rule[1], self.lay.level[0])[1])
        way, k = 2 * reach + 1, (2 * reach + 1) ** 2 * 3
        X, D_ = np.zeros((n, k + 5), np.float32), np.zeros((n, k + 5), np.float32)
        for P, o in zip(kept[1], (X, D_)):
            LIB.plainly(L(n), c_int(reach), c_int(k + 5), c_int(L_), at(i32(nd - a)), at(i32(na - a)), at(i32(fd)), at(f32(wd)), at(i32(fa)), at(f32(wa)), at(P), at(kept[2]), at(o))
        D_[:, :k] -= X[:, :k]
        X[:, k:] = np.stack([u, v, u * u, v * v, u * v], 1) / SIDE ** 2
        X -= X.mean(0, dtype=float).astype(np.float32)
        V, G = (D_.T @ D_).astype(np.float64), (X.T @ X).astype(np.float64)
        A, bad = G + V + 1e-6 * np.trace(G) / len(G) * np.eye(len(G)), 0
        for rd in self.rds:
            Y = base.around(rd.img, rd.pl, u, v, reach=0.3, K=3)[:, [q * 9 + e for q in range(3) for e in (0, 2, 4, 6, 8)]]
            Y -= Y.mean(0, dtype=float).astype(np.float32)
            W = solved(A, (X.T @ Y).astype(np.float64))
            res = Y - X @ W.astype(np.float32)
            bad += 0.5 * np.linalg.slogdet((res.T @ res + W.T @ V @ W) / n)[1] / Y.shape[1]
        return bad / len(self.rds)
    return left


def the_old_way(old, self, G, z, chunk):
    if not isinstance(G, Sums):
        return old(self, G, z, chunk)
    full = np.zeros(G.shape, np.float32)
    old(self, full, z, chunk)
    G += full


def plain_gather(old):
    def gather(self, G, z, chunk=60000):
        if not able(self, G, z):
            return the_old_way(old, self, G, z, chunk)
        add_pixels(self, G, z, True)
    return gather


def judge_add_up(old):
    judge = sys.modules['judge']

    def add_up(self, G, z, chunk):
        if judge.far(self) and self.band is None:
            return old(self, G, z, chunk)
        if type(self).var is not PLAIN.get('var') or not able(self, G, z):
            return the_old_way(old, self, G, z, chunk)
        add_pixels(self, G, z, False)
    return add_up


# ------------------------------------------------------------------------------------------------ judging

def pixels_gather(old):
    pixels = sys.modules['pixels']

    def gather(home, h, w, y, G, z):
        home, h, w, y = i32(home), f32(h), f32(w), f32(y)
        LIB.gather(L(len(home)), c_int(len(h)), at(home), at(h), at(w), at(y), c_int(pixels.WIDE), at(np.asarray(G)), at(z))                 # G: an array, see the_old_way()
    return gather


def pixels_times(old):
    pixels = sys.modules['pixels']

    def times(G, m):
        """Only for whoever judges in his own way: joint_judge() below does without."""
        m, q = f32(m), np.empty((pixels.NW, 3), np.float32)
        LIB.all_times(L(pixels.NW), c_int(pixels.WIDE), at(np.asarray(G)), at(m), at(q), L(0), L(pixels.WIDE))
        return q
    return times


def nearby(R):
    pixels = sys.modules['pixels']

    def f(cells, G, pi):
        cells, s, pi = i32(cells), np.empty((len(cells), 3), np.float32), f32(pi)
        g = summed(G)
        LIB.nearby(g.given(), L(len(cells)), at(cells), c_int(R), at(pi), at(s))
        return s
    return f


def pixels_exact(old):
    quick = nearby(3)
    return lambda cells, G, pi, R=3: quick(cells, G, pi) if R == 3 else old(cells, G, pi, R)


def pixels_window(old):
    return nearby(1)


CLOSE = 1e-2                                                          # joint_judge(): see there


def joint_judge(old):
    pixels = sys.modules['pixels']

    def judge(self, who=None, passes=80, close=None):
        """../final/pixels.py's.  close: how much is left of what is wrong, as a share of how unsure a cell is by itself (.002 there)."""
        G = self.G = summed(self.G)
        fixed, AT = self.fixed, pixels.AT
        pi, tau = self.pi.copy(), self.tau.copy()
        pi[fixed], tau[fixed] = 1e6, 1e6 * self.x[fixed]
        P, T = self.wide(pi, 1e6), self.wide(tau, 1e6)
        free = np.zeros(pixels.NW, np.uint8)
        free[AT] = ~fixed
        m = self.wide(self.x if self.mu is None else self.mu, 1)
        rhs = f32(self.Z + T)
        self.steps = LIB.middles(G.given(), at(P), at(rhs), at(free), at(m), c_int(passes), D(close or CLOSE))
        self.steps = min(self.steps, passes - 1)
        self.mu = m[AT]
        now = self.on if who is None or self.fix is None else self.on[who[self.on]]
        s = np.log(np.maximum(pixels.window(AT[now], G, P), 1e-9).astype(np.float64))
        if who is None or self.fix is None:
            self.raw, self.fix = np.ones((N, 3)), []
            some = self.rng.permutation(len(now))[:500 if self.fixed.mean() < 0.5 else 200]
            true = np.log(pixels.exact(AT[now[some]], G, P))
            for c in range(3):
                A = np.stack([s[some, c], s[some, c] ** 2, np.ones(len(some))], 1)
                self.fix.append(np.linalg.lstsq(A, true[:, c] - s[some, c], rcond=None)[0])
        for c, w in enumerate(self.fix):
            self.raw[now, c] = np.exp(s[:, c] + np.clip((s[:, c] * w[1] + w[0]) * s[:, c] + w[2], -0.2, 3))
        self.c = self.mu + (self.pi * self.mu - self.tau) * self.raw
        self.s = self.raw.copy()
        self.m, self.P = m, P
    return judge


def joint_sums(old):
    pixels = sys.modules['pixels']

    def look(self, eager=1.0, learn=True, most=80000):
        """../final/pixels.py's, with Sums."""
        for rd in [q() for q in READERS]:                               # what the photo looked like is not asked for any more
            known = getattr(rd, 'known', None)
            if rd is not None and rd.img is None and known is not None and getattr(known, 'img', None) is not None:
                known.img, known.seen, known.kept = None, [None] * len(known.seen), None
        most = max(30000, int(most / len(self.shots) ** 0.5))
        X, E = self.src.show(self)
        self.G, self.Z = Sums(), np.zeros((pixels.NW, 3), np.float32)
        self.off = []
        some = getattr(self, 'trying', None) is not None and getattr(self, 'bands', None) is None and SAID[0] is not None
        for s in self.shots:
            if learn:
                s.learn(X, E, most, eager=eager)
            self.off.append(s.noise(X, E))
            s.quick_rows, s.quick_done = [(a, b, True) for a, b in STRIPS] if some else None, None
            s.gather(self.G, self.Z)
            s.quick_rows = None
        some = [s for s in self.shots if s.quick_done]                        # the others have added all they have
        if not some:
            return
        self.hopeless = len(some) == len(self.shots) and hopeless(self)
        if self.hopeless:
            self.steps = -1                                             # none taken: say() asks
        for s in some:
            s.quick_rows = [(a, b, not self.hopeless) for a, b in zip([0] + [q[1] for q in STRIPS], [q[0] for q in STRIPS] + [SIDE])]
            s.gather(self.G, self.Z)
            s.quick_rows = None
    return look


STRIPS = [(25 * k, 25 * k + 25) for k in range(1, 15, 3)]             # a third of the picture: five strips of 25 rows of cells


def hopeless(jt):
    """The weights learnt in the middle are first tried on the whole picture as they are, and only if the known cells carry much less than they did in the middle (.08) are they learnt afresh.
    Whether that is so shows on a third of the picture: nothing of jt is changed."""
    solo, mine, inner = copy.copy(jt), np.zeros(SIDE, bool), np.zeros(SIDE, bool)
    for a, b in STRIPS:
        mine[a:b], inner[a + 3:b - 3] = True, True
    solo.fixed = jt.fixed | ~np.repeat(mine, SIDE)
    solo.on, solo.held = np.flatnonzero(~solo.fixed), jt.held & np.repeat(inner, SIDE)
    for name in 'x', 'v', 'pi', 'tau', 'slope', 'floor', 'scale':
        setattr(solo, name, getattr(jt, name).copy())
    for name in 'p', 'at', 'each':
        setattr(solo, name, [q.copy() for q in getattr(jt, name)])
    solo.rng, solo.fix, solo.trying, solo.hopeless = np.random.default_rng(6), None, None, False
    solo.judge()
    solo.tune()
    solo.pass_on()
    best, (bits, said) = jt.trying, SAID
    now = bits.score(solo.out(), solo.held)
    SAID[:] = bits, said
    if os.environ.get('STATS'):
        print('STATS a third', round(best, 4), round(now, 4), flush=True)
        return False
    return now < best - .2                                              # on a third it is .03 to .08 less than on the whole: the strips have more edges


def joint_together(old):
    pixels = sys.modules['pixels']

    def together(self, most=1500):
        if getattr(self, 'hopeless', False):                            # given up: nothing has been judged, and nobody will ask
            return
        v = np.maximum(self.v, 1e-9).max(1)
        cells = self.on[v[self.on] > np.median(v[self.on]) * 0.5]
        i, j = pixels.I[cells], pixels.J[cells]
        cells = cells[(i > 6) & (j > 6) & (i < SIDE - 7) & (j < SIDE - 7)]
        if len(cells) < 500:
            return
        cells = i32(pixels.AT[self.rng.permutation(cells)[:most]])
        like = np.empty((5, 5, 3, 3))
        P = f32(self.P)
        g = summed(self.G)
        LIB.alike(g.given(), L(len(cells)), at(cells), at(P), at(like))
        self.like = like
    return together


def joint_errors(old):
    from scipy import fft

    def errors(self):
        e = self.rng.normal(size=(SIDE, SIDE, 3))
        if self.like is not None:
            K = np.zeros((SIDE, SIDE, 3, 3))
            for a in range(-2, 3):
                for b in range(-2, 3):
                    K[a % SIDE, b % SIDE] = self.like[a + 2, b + 2]
            S = fft.rfft2(K, axes=(0, 1))                               # the numbers are real: the other half says the same
            S = np.ascontiguousarray((S + S.conj().transpose(0, 1, 3, 2)) / 2)
            f = np.ascontiguousarray(fft.rfft2(e, axes=(0, 1)))
            LIB.rooted(L(f.shape[0] * f.shape[1]), at(S), at(f))
            e = fft.irfft2(f, (SIDE, SIDE), axes=(0, 1))
            e /= e.std((0, 1))
        return e.reshape(-1, 3) * np.sqrt(self.v)
    return errors


def joint_chances(old):
    def chances(self, c, prior=True, tail=True, at=slice(None)):
        p = likely(self.c[at, c], self.s[at, c], self.scale[c], self.at[c], self.each[c], self.prior[c][at] if prior else None, tail, self.lay.level[c])[0]
        return np.log(np.maximum(p, 1e-37))
    return chances


def joint_tune(old):
    """tune() with its last part, the 26 ways to trust the answers, in C."""
    def tune(self):
        k = np.flatnonzero(self.held)
        for c in range(3):
            M, y, t = self.lay.M[c], self.c[k, c], self.truth[k, c]
            s, sym = self.s[k, c], self.sym[k, c]
            w = 1 / s
            slope, at0 = np.linalg.lstsq(np.stack([t, np.ones(len(k))], 1) * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)[0]
            self.slope[c] = slope
            self.at[c] = at0 + slope * self.lay.level[c]
            far = (y - self.at[c][sym]) ** 2
            o = np.minimum(far, 9 * s + 0.01)
            q = o / s
            a, b = np.linalg.lstsq(np.stack([np.ones(len(s)), 1 / s], 1), q, rcond=None)[0]
            if b < 0:
                a, b = q.mean(), 0.0
            if a < 0.5:
                a, b = 0.5, max(0.0, np.mean((q - 0.5) / s) / np.mean(1 / s ** 2))
            self.floor[c] = b
            self.s[:, c] = a * self.s[:, c] + b
            s = self.s[k, c]
            each = np.bincount(sym, np.minimum(far / s, 9), M) / np.bincount(sym, minlength=M)
            each = self.each[c] = 0.7 * each / each.mean() + 0.3
            t = np.geomspace(0.5, 6, 26)
            good, y, s, sym_, a_, e, l = np.empty(26), f32(y), f32(s), i32(sym), f32(self.at[c]), f32(1 / each), f32(.5 * np.log(each))
            LIB.trusted(L(len(k)), c_int(M), at(y), at(s), at(sym_), at(a_), at(e), at(l), c_int(26), at(t), at(good))
            self.scale[c] = t[np.argmax(good)]
    return tune


def joint_pass_on(old):
    def pass_on(self, much=0.7):
        h, o = self.held, self.on
        for c in range(3):
            lev = self.lay.level[c]
            p, mu, va = likely(self.c[:, c], self.s[:, c], self.scale[c], self.at[c], self.each[c], self.prior[c], True, lev)
            P = self.p[c]
            if P.dtype == np.float32 and P.flags.c_contiguous and all(a.dtype == float and a.flags.c_contiguous for a in (self.x, self.v, self.pi, self.tau)):
                on = np.zeros(N, np.uint8)
                on[o] = 1
                LIB.passed(L(N), c_int(p.shape[1]), at(f32(self.c[:, c])), at(f32(self.s[:, c])), D(self.scale[c]), at(p), at(f32(self.at[c] - lev)), at(mu), at(va), at(on),
                           D(np.clip(np.sum((mu[h] - self.truth[h, c]) ** 2) / np.sum(np.maximum(va[h], 1e-7)), 0.5, 1.5)), D(0.02 / lev.var()), D(much),
                           at(P), *(c_void(a.ctypes.data + 8 * c) for a in (self.x, self.v, self.pi, self.tau)))
                continue
            va = np.maximum(va, 1e-7)
            P[o] = p[o]
            self.x[o, c], self.v[o, c] = mu[o], va[o] * np.clip(np.sum((mu[h] - self.truth[h, c]) ** 2) / np.sum(va[h]), 0.5, 1.5)
            s = self.s[:, c] * self.scale[c]
            pi = np.clip(1 / va - 1 / s, 0.02 / lev.var(), 1e4)
            tau = mu * (1 / s + pi) - (self.c[:, c] - p @ f32(self.at[c] - lev)) / s
            self.pi[:, c] += much * (pi - self.pi[:, c])
            self.tau[:, c] += much * (tau - self.tau[:, c])
        self.tell()
    return pass_on


def joint_out(old):
    CLIP = sys.modules['read'].CLIP

    def out(self):
        if getattr(self, 'hopeless', False):                            # so it carries nothing
            return [np.zeros((N, b)) for b in self.lay.b]
        res = []
        for c, b in enumerate(self.lay.b):
            l = likely(self.c[:, c], self.s[:, c], self.scale[c], self.at[c], self.each[c], self.prior[c], True, None, sides(b)).astype(float)
            res.append(np.clip(l - (self.bits[c] if self.bits is not None else 0), -CLIP, CLIP))
        return res
    return out


SURE = .05                                                            # hopeless() and joint_passed(): how much less than that they have to carry by then
PLENTY = .1                                                           # so much more than the code's rate, and it has held in all of 221 old readings of which there are logs
SAID = [None, 0.0]                                                    # whoever counts what the known cells carry, and what he found last


def bits_score(old):
    def score(self, cells, who=None):
        now, FIRST[0] = old(self, cells, who), False
        # What the patch in the middle carries is what the whole picture is measured by: less than .08 below, and the weights are learnt again.  But if that is plenty for the code, why.
        if who is not None and who.sum() < 1000 and getattr(self, 'asked', False):
            now = min(now, self.lay.rate + PLENTY + .08)
        self.asked = True
        SAID[:] = self, now
        return now
    return score


def joint_look(old):
    def look(self, eager=1.0, learn=True, most=80000):
        self.trying, self.hopeless = (SAID[1] if not learn and self.fixed.mean() < .5 else None), False
        return old(self, eager, learn, most)
    return look


def joint_enough(old):
    """judge() and tune(): not any more when it is hopeless."""
    def f(self, *a, **k):
        if not getattr(self, 'hopeless', False):
            return old(self, *a, **k)
    return f


def joint_passed(old):
    def pass_on(self, *a, **k):
        if getattr(self, 'hopeless', False):
            return None
        old(self, *a, **k)
        if getattr(self, 'trying', None) is not None and SAID[0] is not None:
            best = self.trying
            now = SAID[0].score(self.out(), self.held)
            if os.environ.get('STATS'):
                print('STATS trying', round(best, 4), round(now, 4), np.round(self.off, 4).tolist(), flush=True)
            elif self.trying is not None and now < best - .08 - SURE:
                self.hopeless = True
            self.trying = best if os.environ.get('STATS') else None
    return pass_on


def joint_mend(old):
    judge = sys.modules['judge']
    FLAT = judge.FLAT

    def mend(self, k, lam=3e-3):
        """../trust/judge.py's."""
        x, near = f64(self.x), np.empty((N, 15), np.float32)
        LIB.rings(at(x), at(near))
        Fk = np.concatenate([near[k], near[k] * f32(FLAT[k, 3:4]), f32(FLAT[k, 1:6])], 1)
        size = Fk.std(0, dtype=float) + 1e-9
        A0, part, new, gs = Fk / size, np.random.default_rng(4).integers(0, 5, len(k)), np.empty((N, 3)), []
        for c in range(3):
            w, t = 1 / self.s[k, c], self.truth[k, c] - self.c[k, c]
            # the sums of each fifth by itself; what is left out is taken off the whole
            A1 = np.concatenate([A0, t[:, None], np.ones((len(k), 1))], 1)
            each = [(A1[part == h] * w[part == h, None]).T @ A1[part == h] for h in range(5)]
            whole = sum(each)

            def fit(S):
                n = S[-1, -1]
                m = S[:-1, -1] / n
                G = S[:-1, :-1] - n * np.outer(m, m)
                f, G = G[:-1, -1], G[:-1, :-1].copy()
                G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
                g = np.linalg.solve(G, f)
                return g / size, m[-1] - m[:-1] @ g
            gs.append(fit(whole))
        # 30 of the 35 numbers are the same 15 twice, the second time by how far from the middle
        G, slope = np.stack([g for g, _ in gs], 1), f32(FLAT[:, 3:4])
        both = near @ f32(np.concatenate([G[:15], G[15:30]], 1))
        new[:] = self.c + both[:, :3] + both[:, 3:] * slope + FLAT[:, 1:6] @ G[30:] + [a for _, a in gs]
        for c in range(3):
            w, t = 1 / self.s[k, c], self.truth[k, c] - self.c[k, c]
            A1 = np.concatenate([A0, t[:, None], np.ones((len(k), 1))], 1)
            each = [(A1[part == h] * w[part == h, None]).T @ A1[part == h] for h in range(5)]
            whole = sum(each)
            for h in range(5):
                g, at0 = fit(whole - each[h])
                q = part == h
                new[k[q], c] = self.c[k[q], c] + Fk[q] @ g + at0
            A = np.concatenate([FLAT[k], FLAT[k] * (self.truth[k, c:c + 1] - .5)], 1)
            few = np.full(A.shape[1], 30.0)
            few[[0, FLAT.shape[1]]] = .03
            g = np.linalg.solve((A * w[:, None]).T @ A + np.diag(few), (A * w[:, None]).T @ (new[k, c] - self.truth[k, c]))
            at0, slope = FLAT @ g[:FLAT.shape[1]], np.clip(1 + FLAT @ g[FLAT.shape[1]:], .3, 3)
            new[:, c] = (new[:, c] - .5 - at0) / slope + .5
        self.c = new
    return mend


def rounds_carried(old):
    """Only the mean is ever asked for.  So every number that comes back is the mean."""
    def carried(add):
        a = f32(np.ravel(add))
        return np.full(len(a), LIB.hints(L(len(a)), at(a)))
    return carried


# ------------------------------------------------------------------------------------------------ opening

def lean_open(old):
    base = sys.modules['read']

    def open_photo(path):
        """../reader/lean.py's; a raw photo's three filled-in colours stay the whole numbers of 16 bits that they are."""
        if not path.lower().endswith('.dng'):
            return old(path)
        try:
            import rawpy
        except ImportError:
            return old(path)
        with rawpy.imread(path) as raw:
            img = raw.postprocess(gamma=(1, 1), no_auto_bright=True, adjust_maximum_thr=0.0, output_bps=16, use_camera_wb=False, use_auto_wb=False,
                                  user_wb=[1, 1, 1, 1], output_color=rawpy.ColorSpace.raw, demosaic_algorithm=rawpy.DemosaicAlgorithm.LINEAR, user_flip=0)
            sites = None
            if raw.raw_type == rawpy.RawType.Flat and raw.raw_image_visible.shape == img.shape[:2]:
                colours, seen = raw.raw_colors_visible, raw.raw_image_visible
                black, white = np.array(raw.black_level_per_channel, np.float32), raw.white_level
                mean = np.float32((np.bincount(colours.ravel(), minlength=len(black)) * black).sum() / colours.size)
                out = np.empty(seen.shape, np.float32)
                for s in range(0, len(out), 256):
                    out[s:s + 256] = (seen[s:s + 256] - black[colours[s:s + 256]]) / (white - mean)
                sites = out, np.where(colours == 3, 1, colours).astype(np.uint8)
        return Half(img, 1 / 65535), False, sites
    return open_photo


def reader_cut_out(old):
    lean, one = sys.modules['lean'], sys.modules['one_reader']

    def cut_out(self, frame, whole):
        """../reader/read.py's."""
        v, sites = whole
        if not isinstance(v, Half):
            return old(self, frame, whole)
        t = np.linspace(-one.MARGIN, SIDE + one.MARGIN, 40)
        e = np.full(40, -one.MARGIN)
        x, y = frame(np.concatenate([t, t, e, SIDE - e]), np.concatenate([e, SIDE - e, t, t]), 1)
        H, W = v.shape[:2]
        x0, x1, y0, y1 = max(0, int(x.min())) // 2 * 2, min(W, int(x.max()) + 2), max(0, int(y.min())) // 2 * 2, min(H, int(y.max()) + 2)
        self.v = v.cut(y0, y1, x0, x1)
        self.sites = sites and tuple(s[y0:y1, x0:x1].copy() for s in sites)
        self.frame = frame.moved(x0, y0)
    return cut_out


# ------------------------------------------------------------------------------------------------ putting them in

def owner(C, name, module=None):
    """The class that has this function, among those that C is made of; module: the one from this module."""
    for q in C.__mro__:
        if name in q.__dict__ and (module is None or q.__module__ == module):
            return q


DONE = {}                                                             # name -> (where it was put, what was there before)


MARKS = os.path.join(HERE, 'known.json')
CHANGED = []                                                          # those that are not as they were when the quick ones were made


def mark(f):
    """A mark of the text of a function; of its names, if it was made without a file."""
    try:
        return hashlib.sha256(inspect.getsource(f).strip().encode()).hexdigest()[:16]
    except (OSError, TypeError):
        return 'names ' + hashlib.sha256(repr((f.__code__.co_names, f.__code__.co_varnames)).encode()).hexdigest()[:16] if hasattr(f, '__code__') else None


WAYS = {} if os.environ.get('WAYS') else None                          # for test.py: how often a quick function gave way to the old one


def ways(label, old):
    def way(*a, **k):
        WAYS[label] = WAYS.get(label, 0) + 1
        return old(*a, **k)
    return way


def put_in():
    """Puts every quick function in the place of the old one.  -> the names"""
    if LIB is None:
        return []
    marks, new_marks = json.load(open(MARKS)) if os.path.exists(MARKS) else {}, {}
    m = sys.modules
    base, lean, places, frame, pixels, judge, rounds = m['read'], m['lean'], m['places'], m['frame'], m['pixels'], m.get('judge'), None
    if 'rounds' not in m:
        import rounds                                                 # noqa: F401  (../final/)
    rounds = m['rounds']
    AROUND = reader_finish, bits_score, code_init, reader_levels        # these call the old one, whatever it is
    left_out = [w[1:] for w in os.environ.get('QUICK', '').split() if w.startswith('-')]
    R, S, J, K = base.Reader, pixels.Shot, pixels.Joint, places.Known

    def put(where, name, make, label=None):
        if where is None or (label or name) in left_out:
            return
        old = where.__dict__.get(name, getattr(where, name)) if isinstance(where, type) else getattr(where, name)
        is_ = f'{getattr(old, "__module__", "")}.{getattr(old, "__qualname__", name)}'
        now = mark(old)
        new_marks[label or name] = [is_, now]
        if not (label or '').startswith('whole ') and make not in AROUND and marks and os.environ.get('MARKS') != 'write' and now not in [m for _, m in marks.get(label or name, [])]:
            CHANGED.append(f'{label or name} ({is_})')
            return
        DONE[label or name] = where, name, old
        new = make(old if WAYS is None else ways(label or name, old))
        setattr(where, name, new)
        for other in list(m.values()):                                # those who took it by its name when they were loaded
            if getattr(other, name, None) is old and not isinstance(where, type) and getattr(other, '__name__', '') != 'quick':
                setattr(other, name, new)

    def known(label, f):
        """A function that the quick ones stand for without taking its place; None if they do not know it as it is now."""
        is_, now = f'{f.__module__}.{f.__qualname__}', mark(f)
        new_marks[label] = [is_, now]
        if marks and os.environ.get('MARKS') != 'write' and now not in [m for _, m in marks.get(label, [])]:
            CHANGED.append(f'{label} ({is_})')
            return None
        return f

    pixels.Shot_back, PLAIN['weights'] = S.back, known('weights', S.weights)
    if judge is not None:
        PLAIN['var'] = known('var', judge.Shot.var)
    put(lean, 'open_photo', lean_open)
    put(owner(R, 'cut_out', 'one_reader'), 'cut_out', reader_cut_out)
    put(frame, 'terms', frame_terms)
    put(frame, 'patches', frame_patches)
    put(frame, 'sides', frame_sides)
    put(places.Places, '__call__', places_call, 'Places')
    put(owner(places.Places, 'coarse'), 'coarse', places_coarse)
    put(base, 'around', base_around)
    put(base, 'solve', base_solve)
    put(base, 'use', base_use)
    put(owner(R, 'light', 'one_reader'), 'light', reader_light)
    put(owner(R, 'brightness', 'one_reader'), 'brightness', reader_brightness)
    put(owner(R, 'level_out', 'one_reader'), 'level_out', reader_level_out)
    put(owner(R, 'settle', 'read'), 'settle', reader_settle)
    put(owner(R, 'judge', 'read'), 'judge', reader_judge, 'reader.judge')
    put(owner(R, 'bend', 'read'), 'bend', reader_bend)
    put(owner(R, 'answers', 'read'), 'answers', reader_answers)
    put(owner(R, 'finish', 'read'), 'finish', reader_finish)
    put(sys.modules['glass'], 'repeat', lean_repeat)
    put(base.Guess, '__init__', guess_init, 'Guess')
    put(base.Guess, 'chance', guess_chance)
    for name, make in dict(looks=known_looks, teach=known_teach, guesses=known_guesses, see=known_see, slopes=known_slopes, surface=known_surface, sums=known_sums, search=known_search).items():
        put(owner(K, name), name, make)
    first = lambda C, name: next((q for q in reversed(C.__mro__) if name in q.__dict__ and q is not object), None)
    put(first(S, '__init__'), '__init__', shot_init, 'Shot')
    put(owner(S, '__init__', 'lean'), '__init__', lean_shot, 'lean.Shot')
    put(first(S, 'through'), 'through', shot_through)
    put(first(S, 'learn'), 'learn', shot_learn)
    put(first(S, 'gather'), 'gather', plain_gather, 'Shot.gather')
    put(owner(S, 'noise', 'lean'), 'noise', lean_noise)
    if judge is not None:
        put(judge, 'spot', judge_spot)
        put(judge.Shot, 'noise', judge_noise, 'trust.noise')
        put(judge.Shot, 'add_up', judge_add_up)
        put(judge.Joint, 'mend', joint_mend)
    put(pixels.Screen, 'show', screen_show)
    put(sys.modules['glass'].Grid, 'both', grid_both)
    put(sys.modules['glass'].Look, 'left', look_left)
    put(pixels, 'gather', pixels_gather)
    put(pixels, 'times', pixels_times)
    put(pixels, 'exact', pixels_exact)
    put(pixels, 'window', pixels_window)
    for name, make in dict(judge=joint_judge, together=joint_together, errors=joint_errors, chances=joint_chances, tune=joint_tune, pass_on=joint_pass_on, out=joint_out).items():
        put(first(J, name), name, make, 'pixels.judge' if name == 'judge' else None)
    put(J.__mro__[-2], 'look', joint_sums, 'look')
    put(rounds, 'carried', rounds_carried)
    put(rounds.Bits, 'score', bits_score)
    for name, make in dict(look=joint_look, judge=joint_enough, tune=joint_enough, pass_on=joint_passed).items():
        put(J, name, make, 'whole ' + name)
    correct = base.Correct if isinstance(base.Correct, type) else getattr(m.get('decoder'), 'Slow', None)
    put(correct, 'run', code_run, 'Correct.run')
    put(sys.modules['ldpc'].Code, '__init__', code_init, 'Code')
    put(owner(R, 'levels', 'read'), 'levels', reader_levels)
    if os.environ.get('MARKS') == 'write':
        for k, v in new_marks.items():
            if not k.startswith('whole ') and v not in marks.setdefault(k, []):
                marks[k].append(v)
        with open(MARKS, 'w') as f:
            f.write('{' + ',\n'.join(f'{json.dumps(k)}: {json.dumps(v)}' for k, v in marks.items()) + '}\n')
    return list(DONE)
