"""Finding the cells of a wave code with the code's own waves.  An experiment; SIMULATION ONLY.

reg.py's second step looks at four extra waves through a window, and gets no closer than about 0.1 to 0.2 cells.
This is a better second step.  It needs no extra waves at all.

The idea.  Say the reader already knew the whole picture.  Then a small error in where it looks (a "slip") changes
what it reads in a way it can work out: the slip times how steeply the picture changes at that place.  So the slip
can be fitted, all over the picture at once, as a smooth surface.  The reader does not know the whole picture, but
it knows part of it, and more after each look:

  look 1   the known waves only: one wave in thirteen, which the code carries anyway to learn the camera from
           (and the register waves of reg.py if the picture has them).  The data waves count as noise.
  look 2+  the reader's own guesses at the data as well, each weighted by how sure it is.  Coarse waves are guessed
           right long before the fine ones, and they hold most of the picture's power.  Now nearly the whole
           picture is known, the fit is some tens of times finer, and the next guesses are better.

Each look reads the photo again from the corrected places.  The surface is a polynomial for each colour of the camera
by itself (a lens lands colours in slightly different places); its order goes up as the picture gets better known.
The constant part is left alone: a slip that is the same everywhere is learnt by the wave reader with the rest of
the camera (results/slip.txt, "same everywhere").

The fit is weighted least squares over waves, not cells: what is left over at each wave is divided by how strong the
still-unknown part of that wave is.  That is what lets faint known waves speak in the middle of loud unknown ones.
"""
import numpy as np
import scipy.fft as sf
import reg
from reg import sim, wave, SIDE

LOOKS = [('known', 2), ('known', 4), ('known', 5), ('guess', 5)] + [('guess', 8)] * 9     # what is used, order of the surface
STRIDE = 1.7                 # a look at guesses finds only about a third of the slip that is left, so it goes this much further
STILL = 0.0025               # cells: when a look at the last order moves the places less than this, it stops
OWN_ORDER = 3                # up to this order each camera colour has its own surface; the finer terms are shared by the three
PRIOR = 0.5                  # cells: how big a slip is expected to be, so that a term nothing speaks for stays small


def set_marks(frame, n_margin=6):
    """Choose the width of the black frame in cells (0: none, the picture's own edge against the white page)."""
    reg.F, reg.G = frame, n_margin
    reg.N = SIDE - 2 * (frame + n_margin)


def legendre(N, order):
    """Smooth surfaces over the N x N data cells: products of Legendre polynomials up to the given total order,
    without the constant.  Returns (terms, N, N) and the list of (order down, order across)."""
    x = (np.arange(N) + 0.5) / N * 2 - 1
    P = [np.polynomial.legendre.Legendre.basis(k)(x) * np.sqrt(2 * k + 1) for k in range(order + 1)]     # rms 1
    which = [(i, j) for t in range(1, order + 1) for i in range(t + 1) for j in [t - i]]
    return np.stack([np.outer(P[i], P[j]) for i, j in which]), which


class Places:
    """Where the reader looks: a coarse geometry (reg.Found) plus a Legendre surface for each camera colour."""

    def __init__(self, found, order=9):
        self.coarse, self.order = found, order
        self.which = [(i, j) for t in range(1, order + 1) for i in range(t + 1) for j in [t - i]]
        self.at = {w: k for k, w in enumerate(self.which)}
        self.coef = np.zeros((3, 2, len(self.which)))

    def to_photo(self, u, v, p):
        o = reg.F + reg.G
        x, y = (u - o) / reg.N * 2 - 1, (v - o) / reg.N * 2 - 1
        P = lambda z: [np.polynomial.legendre.Legendre.basis(k)(z) * np.sqrt(2 * k + 1) for k in range(self.order + 1)]
        Px, Py = P(x), P(y)
        du, dv = np.zeros_like(x), np.zeros_like(x)
        for k, (i, j) in enumerate(self.which):
            if self.coef[p, :, k].any():
                t = Py[i] * Px[j]
                du, dv = du + self.coef[p, 0, k] * t, dv + self.coef[p, 1, k] * t
        return self.coarse.to_photo(u + du, v + dv, p)


def mirror(X):
    return np.roll(X[::-1, ::-1], (1, 1), (0, 1))


def guess(plan, Z, nv):
    """The reader's best guess at every wave and how much is left unknown (variance), from its soft estimates.
    A guess that is not sure of its step lies between the steps, near what was read, and so hides part of the slip:
    that is why a look finds only a third of it (STRIDE).  Using only the sure guesses was tried and is worse."""
    n = plan.N
    X, var = np.zeros((n, n, 3), complex), np.where(plan.used, 1.0, 0.0)
    for b in range(1, wave.MAXB + 1):
        sel = np.flatnonzero((plan.bits == b).ravel())
        if not len(sel):
            continue
        lev = np.sort(wave.gray_levels(b))
        z, s = Z.reshape(-1)[sel], nv.reshape(-1)[sel]
        got, left = [], 0
        for part in (z.real, z.imag):
            d = -(part[:, None] - lev) ** 2 / s[:, None]
            w = np.exp(d - d.max(1, keepdims=True))
            w /= w.sum(1, keepdims=True)
            m = w @ lev
            left = left + w @ lev ** 2 - m * m
            got.append(m)
        X.reshape(-1)[sel] = got[0] + 1j * got[1]
        var.reshape(-1)[sel] = left
    return X, var


def known(plan):
    """What the reader knows before it has read anything: the pilots, and the register waves if there are any."""
    X = np.zeros((plan.N, plan.N, 3), complex)
    X[plan.pilot] = plan.pilot_sym[plan.pilot]
    if getattr(plan, 'marks', False):
        for (ky, kx), th in zip(reg.REG, reg.THETA):
            X[ky % plan.N, kx % plan.N, :] = plan.reg_amp * np.exp(1j * th)
    var = np.where(plan.used & ~plan.pilot[:, :, None], 1.0, 0.0)
    return X, var


def fit_slip(Y, H, noise, X, var, order):
    """One look: the slip surface for each camera colour from the part of the picture that is known.
    Returns coefficients (3, 2, terms) - how far the places read were from where they should be - and how sure
    each is (one spread)."""
    N = Y.shape[0]
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f, f, indexing='ij')
    T, which = legendre(N, order)
    T = T.astype(np.float32)
    nt = len(which)
    half = N // 2 + 1
    twice = np.full(half, 2.0)                                       # rfft2 keeps half the waves: count the others too
    twice[0] = 1.0
    if N % 2 == 0:
        twice[-1] = 1.0
    out, sd = np.zeros((3, 2, nt)), np.zeros((3, 2, nt))
    reach = np.hypot(fy, fx) * N
    for i in range(3):
        P = np.einsum('abj,abj->ab', H[:, :, i, :], X)
        P = P + np.conj(mirror(P))
        S = np.einsum('abj,abj->ab', np.abs(H[:, :, i, :]) ** 2, var)
        S = S + mirror(S) + noise[:, :, i]
        S = np.where(reach < 3, S * 1e6, S)                          # the slowest waves hold the lens's dark corners, not the picture
        w = np.sqrt(twice[None, :] / S[:, :half])
        gu = np.fft.ifft2(P * 2j * np.pi * fx).real.astype(np.float32)     # how the picture changes, a cell across and a cell down
        gv = np.fft.ifft2(P * 2j * np.pi * fy).real.astype(np.float32)
        D = np.empty((2 * nt, 2 * N * half), np.float32)
        for k in range(2 * nt):
            d = sf.rfft2(T[k % nt] * (gu if k < nt else gv)) * w
            D[k] = np.concatenate([d.real.ravel(), d.imag.ravel()])
        r = (Y[:, :half, i] - P[:, :half]) * w
        r = np.concatenate([r.real.ravel(), r.imag.ravel()]).astype(np.float32)
        AtA = (D @ D.T).astype(float) + np.eye(2 * nt) / PRIOR ** 2
        C = np.linalg.inv(AtA)
        out[i] = (C @ (D @ r).astype(float)).reshape(2, nt)
        sd[i] = np.sqrt(np.diag(C)).reshape(2, nt)
    return out, sd


def look(planes, places, origin, plan):
    """The photo read at the present places: what the wave reader makes of it."""
    u, v = reg.cell_centres()
    y = np.stack([reg.sample(planes[p], places, origin, u, v, p) for p in range(3)], -1)
    y = reg.flatten(y)
    Y = np.fft.fft2(y - y.mean((0, 1)), axes=(0, 1))
    H, noise = wave.learn(plan, Y)
    return y, Y, H, noise


def settle(rgb, origin, found, m_est, plan, looks=LOOKS, log=None):
    """Step 2: from coarse places to good ones, by the looks listed above."""
    planes = reg.read_planes(rgb, m_est)
    places = Places(found)
    for kind, order in looks:
        y, Y, H, noise = look(planes, places, origin, plan)
        X, var = known(plan)
        if kind == 'guess':
            Z, nv = wave.estimate(plan, Y, H, noise)
            Xg, vg = guess(plan, Z, nv)
            data = plan.bits > 0
            X, var = np.where(data, Xg, X), np.where(data, vg, var)
        c, sd = fit_slip(Y, H, noise, X, var, order)
        _, which = legendre(16, order)
        fine = np.array([i + j > OWN_ORDER for i, j in which])
        c[:, :, fine] = ((c / sd ** 2).sum(0) / (1 / sd ** 2).sum(0))[None][:, :, fine]
        if kind == 'guess':
            c = c * STRIDE
        for k, w in enumerate(which):
            places.coef[:, :, places.at[w]] -= c[:, :, k]
        if log is not None:
            log.append(dict(look=kind, order=order, moved=float(np.sqrt((c ** 2).sum((1, 2)).mean())), says_sure_to=float(np.sqrt((sd ** 2).sum((1, 2)).mean())),
                            unknown=float(var[plan.used].mean()), places=places.coef.copy()))
        if order == looks[-1][1] and np.sqrt((c ** 2).sum((1, 2)).mean()) < STILL:
            break
    return places


def right_way_up(planes, found, origin, plan):
    """The four sides of the picture look alike.  Tries the four ways the phone may have been held, and keeps the
    one in which the known waves are there.  Returns the share of their strength that is explained, for each way."""
    import copy
    quarter = np.array([[0, 1, 0], [-1, 0, SIDE], [0, 0, 1.0]])         # (u, v) -> (v, SIDE - u)
    best, seen, turn = None, [], np.eye(3)
    for k in range(4):
        f = copy.copy(found)
        f.Hinv = found.Hinv @ turn
        y, Y, H, noise = look(planes, f, origin, plan)
        P = np.einsum('abij,abj->abi', H, np.where(plan.pilot[:, :, None], plan.pilot_sym, 0))
        seen.append(float((np.abs(P[plan.pilot]) ** 2).sum() / (np.abs(Y[plan.pilot]) ** 2).sum()))
        if best is None or seen[-1] > max(seen[:-1]):
            best = f
        turn = turn @ quarter
    return best, seen


def find(rgb, origin, plan, looks=LOOKS, log=None):
    """The whole reader of positions, from the photo alone.  Returns (Places, scale) or None."""
    got = reg.find_frame(rgb, origin)
    if got is None:
        return None
    found, m_est, facts = got
    found, seen = right_way_up(reg.read_planes(rgb, m_est), found, origin, plan)
    return settle(rgb, origin, found, m_est, plan, looks, log), m_est
