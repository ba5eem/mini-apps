#!/usr/bin/env python3
"""How much is left in a photo when the noise that neighbouring pixels share is reckoned with?  SIMULATION ONLY: it needs the true bytes.

    python3 look.py SNAP.pkl TRUTH [OUT.npz]

1. The reader's own first looks (../final/rounds.py begin, with ../trust/judge.py) from the state snap.py kept.
2. One look with weights and noise learnt from the true levels: the best the reader's sums can do.
3. What the photo shows less what the true cells explain is the noise.  How it goes together, from pixel to pixel and from colour to colour, is worked out as a spectrum.
4. The photo goes through the filter that makes that noise alike and independent from pixel to pixel, and step 2 is done again.
5. For both: what the guesses carry when the error-correcting code has told each bit something already (made up from the truth: 0.25, 0.5, 0.75, 0.9 of a bit).
   This is what happens in the rounds.  The mean over the curve says how much a code made for it could carry.
LIMIT=4 in the environment: as in ../trust/other/read.py.
Every "TRUE" is the share of all the code's bits that the guesses carry, by the truth; then in eight rings from the middle outwards; then red, green, blue.
"""
import importlib.util, os, pickle, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
snap, truth, *more = sys.argv[1:]
sys.argv = ['read.py']


def load(name, path, change=()):
    text = open(os.path.join(HERE, path)).read()
    for a, b in change:
        assert a in text, a
        text = text.replace(a, b)
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, path))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    exec(compile(text, os.path.join(HERE, path), 'exec'), m.__dict__)
    return m


one_reader = load('one_reader', '../reader/read.py')
# how bright a pixel is, is read off the photo as it was, not the filtered one
judge = load('judge', '../trust/judge.py', [("p['Y'][picked, :3] @ pixels.LIGHT", "(p['B'][picked] if 'B' in p else p['Y'][picked, :3] @ pixels.LIGHT)"), ("p['Y'][at, :3] @ pixels.LIGHT", "(p['B'][at] if 'B' in p else p['Y'][at, :3] @ pixels.LIGHT)")])
import cellcode, glass, pixels, rounds                                    # noqa: E402
SIDE = cellcode.SIDE
if os.environ.get('LIMIT'):
    judge.far = lambda shot: not shot.raw and len(shot.parts) > 1 and sum(len(p['home']) for p in shot.parts) ** .5 / (SIDE + 2) < float(os.environ['LIMIT'])
t0 = time.time()
say = lambda *a: print(f'{time.time() - t0:5.0f} s', *a, flush=True)
one = pickle.load(open(snap, 'rb'))
lay = cellcode.layout(one['size'])
bits = lay.coded(open(truth, 'rb').read())
i, j = np.nonzero(lay.data)
ring = np.minimum((np.hypot(i - 187, j - 187) / (187 * 2 ** .5) * 8).astype(int), 7)
where, colour = (np.concatenate([np.repeat(x, b) for x, b in zip(y, lay.b)])[lay.perm] for y in ([ring] * 3, [np.full(lay.nd, c) for c in range(3)]))


def spy(cells):
    l = np.concatenate([x[lay.data.ravel()].ravel() for x in cells])
    l = (l[lay.perm] * (1 - 2.0 * lay.scramble)).astype(np.float32) * (1 - 2.0 * bits)
    got = 1 - np.logaddexp(0, -l) / np.log(2)
    return f'TRUE {got.mean():.4f} | ' + ' '.join(f'{got[where == r].mean():.2f}' for r in range(8)) + ' | ' + ' '.join(f'{got[colour == c].mean():.3f}' for c in range(3))


class Eye:
    pass


shots, eyes = [], []
for s in one['shots']:
    q = pixels.Shot.__new__(pixels.Shot)
    q.raw, q.parts, q.rng = s['raw'], s['parts'], np.random.default_rng(3)
    for p in q.parts:
        p['B'] = p['Y'][:, :3] @ pixels.LIGHT
    shots.append(q)
for e in one['eyes'] or []:
    q = Eye()
    q.img, q.pl = e['img'], e['pl']
    eyes.append(q)
if one['far'] < 1.8:
    rounds.which_screen = lambda *a: pixels.Cells()
else:
    glass.repeat = lambda rd, T: (one['often'], one['far'])
jt, bt, cells = rounds.begin(lay, shots, one['x'], one['v'], one['p'], lambda s: None, eyes, one['T'], None)
say('the reader before the code is asked', spy(cells), '| parts', [len(s.parts) for s in shots], 'grid', jt.src.grid)
sym = lay.symbols(bits).reshape(-1, 3)
true = np.stack([lay.level[c][sym[:, c]] for c in range(3)], -1)
true[lay.frame.ravel()] = 0
kept = [a.copy() for a in jt.p], jt.x.copy(), jt.v.copy(), jt.like


def oracle(jt):
    """The true levels to learn from.  What a screen's blending does is worked out at the guesses there are, as the reader does it."""
    src = jt.src
    if src.grid is None:
        src.X = jt.wide(true, 1)
        return src.X, jt.wide(true * 0, 0)
    guess, x, v, jt.p = jt.p, jt.x, jt.v, [np.eye(m)[sym[:, c]] for c, m in enumerate(lay.M)]
    jt.x, jt.v = true, true * 0
    X, _ = plain(jt)                                                       # drawn from the true cells
    jt.p, jt.x, jt.v = guess, x, v
    plain(jt)                                                              # and the slopes at the guesses, for judging
    return X, X * 0


plain = type(jt.src).show.__get__(jt.src)
jt.src.show = oracle


def best(name, looks=1):
    """A fresh start from the reader's guesses, no word from the code, weights and noise from the truth."""
    new = pixels.Joint(lay, shots, kept[1], kept[2], kept[0], jt.src)
    new.like = kept[3]
    for s in shots:
        for p in s.parts:
            p['W'], p['var'] = None, None
    new.look(1.0)                                                           # the first with equal trust in all pixels
    for k in range(looks):
        new.look(1.0)
        for _ in range(3):
            new.judge()
            new.tune()
            new.pass_on()
        new.together()
        say(f'{name}, look {k + 1}', spy(new.out()), new.say())
    return new


def told(share):
    """The size of made-up hints that carry this much of a bit each."""
    x = np.random.default_rng(1).normal(size=200000)
    lo, hi = .01, 12.
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if 1 - np.logaddexp(0, -(m * m / 2 + m * x)).mean() / np.log(2) < share else (lo, m)
    return lo


def curve(new, name):
    bt, rng, got = rounds.Bits(lay), np.random.default_rng(11), []
    for share in (0, .25, .5, .75, .9):
        if share:
            s = told(share)
            add = (1 - 2.0 * bits) * (s * s / 2) + s * rng.normal(size=len(bits))
            new.give(bt.from_code(add.astype(np.float32)))
        for _ in range(4):
            new.pass_on()
            new.judge()
            new.tune()
        l = np.concatenate([x[lay.data.ravel()].ravel() for x in new.out()])
        l = (l[lay.perm] * (1 - 2.0 * lay.scramble)) * (1 - 2.0 * bits)
        got.append(float(1 - np.logaddexp(0, -l).mean() / np.log(2)))
    area = np.trapezoid(got + [got[-1] + (got[-1] - got[-2]) * .1 / .15], [0, .25, .5, .75, .9, 1])
    say(f'{name}: told 0, .25, .5, .75, .9 the guesses carry ' + ' '.join(f'{x:.3f}' for x in got) + f', mean over the curve {area:.3f}')


def leftover(s, X):
    """What the photo shows less what the true cells explain, as a picture, and how far off each pixel may be."""
    p0 = s.parts[0]
    R, V = np.zeros(p0['shape'] + (3,), np.float32), np.zeros(p0['shape'] + (3,), np.float32)
    reach = np.arange(-(s.src.V // 2), s.src.V // 2 + 1)
    around = (reach[:, None] * s.src.across + reach).ravel()
    for p in s.parts:
        for a in range(0, len(p['home']), 15000):
            at = np.arange(a, min(a + 15000, len(p['home'])))
            H, rest = s.weights(p, at, p['W'])
            x = X[p['seat'][at][:, None] + around].reshape(len(at), -1)
            for c, h in enumerate(H):
                R[p['i'][at], p['j'][at], c] = p['Y'][at, c] - np.einsum('na,na->n', h, x) - rest[:, c]
                V[p['i'][at], p['j'][at], c] = s.var(p, at, c)
    return R, V


def spectrum(R, V, n=32):
    """Mean cross spectrum (n, n, 3, 3) of the noise, each pixel's own size taken off, from windows wholly inside the code."""
    Z = np.where(V > 0, R / np.sqrt(np.maximum(V, 1e-12)), 0)
    Z = np.clip(Z, -5, 5)
    w = np.hanning(n + 2)[1:-1]
    w = np.outer(w, w)[:, :, None]
    S, k = 0, 0
    for a in range(0, Z.shape[0] - n, n // 2):
        for b in range(0, Z.shape[1] - n, n // 2):
            if (V[a:a + n, b:b + n, 0] > 0).all():
                f = np.fft.fft2(Z[a:a + n, b:b + n] * w, axes=(0, 1))
                S = S + f[..., :, None] * f[..., None, :].conj()
                k += 1
    return S / k / (w ** 2).sum(), k


def tell(S, V, px):
    """The spectrum in words: brightness and the two colour differences, by fineness in cycles a cell."""
    n = len(S)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n))) * px
    sd = np.sqrt(np.median(V[V[..., 0] > 0], 0))
    M = np.array([[.25, .6, .15], [.75, -.6, -.15], [-.25, -.6, .85]]) * sd                     # Y, R-Y, B-Y of the noise as it is in the photo
    T = np.einsum('ab,ijbc,dc->ijad', M, S, M).real
    say(f'noise by fineness, {px:.2f} pixels (or blocks) a cell; Y, R-Y, B-Y, each as a share of its own mean')
    for lo, hi in ((0, .15), (.15, .3), (.3, .45), (.45, .6), (.6, .8), (.8, 1.1), (1.1, 1.5), (1.5, 2.2), (2.2, 9)):
        q = (f >= lo) & (f < hi)
        if q.any():
            print(f'        {lo:.2f} to {hi:.2f} cycles a cell: ' + ' '.join(f'{T[q][:, k, k].mean() / T[:, :, k, k].mean():6.2f}' for k in range(3)))


def whitening(S, floor=.02, reach=5):
    """-> taps (2 reach + 1, same, 3, 3) that make noise with this spectrum alike and independent"""
    n = len(S)
    w, U = np.linalg.eigh((S + S.conj().transpose(0, 1, 3, 2)) / 2)
    w = np.maximum(w, floor * w.max(-1).mean())
    F = np.einsum('ijab,ijb,ijcb->ijac', U, w ** -.5, U.conj())
    k = np.fft.fftshift(np.fft.ifft2(F, axes=(0, 1)).real, axes=(0, 1))
    m = n // 2
    k = k[m - reach:m + reach + 1, m - reach:m + reach + 1]
    d = np.hypot(*np.mgrid[-reach:reach + 1, -reach:reach + 1]) / (reach + 1)
    return k * (np.cos(np.minimum(d, 1) * np.pi / 2) ** .5)[:, :, None, None]


def through(s, taps, base):
    """Puts the filtered photo in the place of the photo."""
    out = np.zeros_like(base)
    for a in range(3):
        for b in range(3):
            out[..., a] += ndi.correlate(base[..., b], taps[::-1, ::-1, a, b], mode='nearest')
    for p in s.parts:
        p['Y'] = out[p['i'], p['j']].astype(np.float32)


new = best('weights from the truth')
X, _ = jt.src.show(new)
R_V = [leftover(s, X) for s in shots]
curve(new, 'as it is')
images = [s.parts[0]['image'][..., :3].copy() for s in shots]
for turn in range(2):
    for n, (s, image) in enumerate(zip(shots, images)):
        R, V = leftover(s, X) if turn else R_V[n]
        S, k = spectrum(R, V)
        p = s.parts[0]
        px = float(np.sqrt(sum(len(q['home']) for q in s.parts)) / (SIDE + 2))
        tell(S, V, px)
        if turn == 0:
            taps = whitening(S)
            first = S, V
            through(s, taps, image)
    if turn == 0:
        new = best('the photo filtered so that its noise is alike and independent', 2)
        X, _ = jt.src.show(new)
curve(new, 'filtered')
if more:
    np.savez(more[0], S=first[0], taps=taps)
