"""Independent check of the 100 KB proposal's capacity claims.  SIMULATION ONLY - not a measurement.

A screen is drawn as real pixels made of three vertical stripes (red, green, blue), photographed through a
blurring lens onto a 12 MP Bayer sensor (one colour per photosite), with colour cross-talk and noise.  A simple
receiver that knows where every cell is (optionally with an alignment error it does not know about) trains a
linear equaliser on known cells, then we measure how many bits per cell the rest of the cells really carry
(mutual information of the equaliser output, the number a good soft-decision error-correcting code can approach).

Nothing here models: Apple's photo processing, glare, flicker bands, lens distortion, focus that changes across
the code, or a hand that moves.  Those are why a real photo has the last word.
"""
import sys, json, itertools
import numpy as np
from scipy import ndimage as ndi
from scipy.special import logsumexp

SS = 9                      # samples per screen pixel per axis when drawing the screen
LO, HI = 0.03, 0.95         # darkest and brightest a screen pixel gets, in linear light (black glow + glare)
# What each colour of camera photosite sees of the screen's red, green and blue (rows: camera R, G, B), raw sensor,
# before any colour correction.  Deliberately more mixing than the proposal's matrix.
XT = np.array([[1.00, .25, .03], [.13, 1.00, .28], [.02, .22, 1.00]])
XT = XT / XT.sum(1, keepdims=True)
NOISE_GAIN = np.array([1.6, 1.0, 1.5])   # red and blue photosites are noisier once white is balanced


def screen(levels):
    """levels (N,N,3) linear light per screen pixel -> fine picture (N*SS, N*SS, 3) with stripe sub-pixels."""
    N = levels.shape[0]
    mask = np.zeros((SS, SS, 3), np.float32)
    for k in range(3):
        mask[0:8, 3 * k:3 * k + 2, k] = 1          # each stripe lights 2/3 of its third, 8/9 of the height
    mask /= mask[:, :, 0].mean()
    return np.kron(levels.astype(np.float32), np.ones((SS, SS, 1), np.float32)) * np.tile(mask, (N, N, 1))


def photo(levels, m, blur, noise, rng, theta=1.7, off=(0.31, 0.17)):
    """A raw Bayer photo of the screen.  m: camera pixels per screen pixel.  blur: lens/defocus/shake blur,
    sigma in camera pixels.  noise: sigma of a green photosite looking at white (white = 1)."""
    N = levels.shape[0]
    fine = screen(levels)
    sig = np.sqrt(blur ** 2 + 1 / 12.0) * SS / m    # lens blur plus the photosite's own width
    for c in range(3):
        fine[:, :, c] = ndi.gaussian_filter(fine[:, :, c], sig, mode='nearest')
    W = int(np.ceil(N * m * 1.06)) + 8
    W += W % 2
    geo = dict(m=m, th=np.deg2rad(theta), c0=(W - 1) / 2.0, N=N, off=off)
    ii, jj = np.mgrid[0:W, 0:W].astype(np.float64)
    x, y = (jj - geo['c0']) / m, (ii - geo['c0']) / m
    u = np.cos(geo['th']) * x - np.sin(geo['th']) * y + N / 2.0 + off[0]
    v = np.sin(geo['th']) * x + np.cos(geo['th']) * y + N / 2.0 + off[1]
    at = np.stack([v * SS - 0.5, u * SS - 0.5])
    seen = np.stack([ndi.map_coordinates(fine[:, :, c], at, order=1, mode='nearest') for c in range(3)], -1) @ XT.T
    masks = np.zeros((W, W, 3), bool)
    masks[0::2, 0::2, 0] = masks[0::2, 1::2, 1] = masks[1::2, 0::2, 1] = masks[1::2, 1::2, 2] = True
    raw = (seen * masks).sum(-1)
    gain = (NOISE_GAIN[None, None, :] * masks).sum(-1)
    sd = gain * np.sqrt((0.2 * noise) ** 2 + (noise ** 2 - (0.2 * noise) ** 2) * np.clip(raw, 0, None))
    raw = raw + rng.normal(0, 1, raw.shape) * sd
    return raw, masks, geo


def demosaic(raw, masks):
    out = np.empty(raw.shape + (3,))
    kRB, kG = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], float), np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], float)
    for c, k in ((0, kRB), (1, kG), (2, kRB)):
        out[:, :, c] = ndi.convolve(raw * masks[:, :, c], k, mode='mirror') / ndi.convolve(masks[:, :, c].astype(float), k, mode='mirror')
    return out


def to_camera(geo, u, v):
    du, dv = u - geo['N'] / 2.0 - geo['off'][0], v - geo['N'] / 2.0 - geo['off'][1]
    x = np.cos(geo['th']) * du + np.sin(geo['th']) * dv
    y = -np.sin(geo['th']) * du + np.cos(geo['th']) * dv
    return y * geo['m'] + geo['c0'], x * geo['m'] + geo['c0']      # row, column


def features(rgb, geo, cu, cv, reach, K, slip=None):
    """For cells centred at screen positions (cu, cv): each colour plane sampled on a KxK grid reaching
    `reach` screen pixels either side.  slip: an alignment error (du, dv) the receiver does not know about."""
    if slip is not None:
        cu, cv = cu + slip[0], cv + slip[1]
    offs = np.linspace(-reach, reach, K)
    cols = []
    for dv in offs:
        for du in offs:
            r, c = to_camera(geo, cu + du, cv + dv)
            for p in range(3):
                cols.append(ndi.map_coordinates(rgb[:, :, p], np.stack([r, c]), order=1, mode='nearest'))
    return np.stack(cols, 1)


def fit(X, T, lam=1e-3):
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = np.c_[(X - mu) / sd, np.ones(len(X))]
    Wt = np.linalg.solve(Z.T @ Z + lam * len(X) * np.eye(Z.shape[1]), Z.T @ T)
    return lambda Xn: np.c_[(Xn - mu) / sd, np.ones(len(Xn))] @ Wt


def info(y_tr, s_tr, y_te, s_te, M):
    """Bits carried per symbol with M levels: mutual information between what was sent and the equaliser output,
    with a bell-curve model of the output for each level fitted on the training cells.  Also the raw error rate."""
    mus = np.array([y_tr[s_tr == k].mean() for k in range(M)])
    var = np.array([y_tr[s_tr == k].var() for k in range(M)]) + 1e-12
    ll = -(y_te[:, None] - mus[None, :]) ** 2 / (2 * var[None, :]) - 0.5 * np.log(var[None, :])
    mi = (np.log(M) + np.mean(ll[np.arange(len(y_te)), s_te] - logsumexp(ll, axis=1))) / np.log(2)
    return max(0.0, mi), float(np.mean(ll.argmax(1) != s_te))


def slip_field(N, rms, rng):
    """A smooth alignment error across the code, in screen pixels, of the given rms."""
    if not rms:
        return None
    g = np.mgrid[0:N, 0:N] / N
    out = []
    for _ in range(2):
        f = sum(rng.normal() * np.sin(2 * np.pi * (rng.uniform(.5, 2.5) * g[0] + rng.uniform(.5, 2.5) * g[1]) + rng.uniform(0, 6.3)) for _ in range(4))
        out.append(f / f.std() * rms)
    return out


def run_rgb(M, cell, m, blur, noise, slip_rms=0.0, N=192, seed=1, K=9, reach=2.0):
    """Each cell (cell x cell screen pixels) shows an independent level of red, green and blue: M = (Mr, Mg, Mb).
    Returns bits per SCREEN PIXEL actually carried, per channel, and raw error rates."""
    rng = np.random.default_rng(seed)
    n = N // cell
    sym = np.stack([rng.integers(0, M[c], (n, n)) for c in range(3)], -1)
    lev = LO + (HI - LO) * sym / (np.array(M) - 1)
    raw, masks, geo = photo(np.kron(lev, np.ones((cell, cell, 1))), m, blur, noise, rng)
    rgb = demosaic(raw, masks)
    ci, cj = np.mgrid[0:n, 0:n]
    keep = (ci >= 3) & (cj >= 3) & (ci < n - 3) & (cj < n - 3)
    cu, cv = (cj[keep] + 0.5) * cell, (ci[keep] + 0.5) * cell
    slip = slip_field(n, slip_rms, rng)
    slip = None if slip is None else (slip[0][keep], slip[1][keep])
    X = features(rgb, geo, cu, cv, reach=reach * cell, K=K, slip=slip)
    S = sym[keep]
    tr = rng.random(len(X)) < 0.4
    out = {'bits': [], 'err': []}
    for c in range(3):
        t = S[:, c] / (M[c] - 1) * 2 - 1
        pred = fit(X[tr], t[tr])
        mi, er = info(pred(X[tr]), S[tr, c], pred(X[~tr]), S[~tr, c], M[c])
        out['bits'].append(mi / cell ** 2)
        out['err'].append(er)
    out['total'] = sum(out['bits'])
    return out


def run_dual(MY, MC, a, m, blur, noise, slip_rms=0.0, N=192, seed=1, K=9):
    """The proposal's layout: brightness changes every screen pixel (MY levels), colour is shared by each 2x2
    block (MC levels on each of two colour axes, strength a).  Returns bits per screen pixel carried."""
    rng = np.random.default_rng(seed)
    n = N // 2
    sy = rng.integers(0, MY, (N, N))
    sc = rng.integers(0, MC, (n, n, 2))
    Y = (LO + 2 * a) + (HI - LO - 4 * a) * sy / (MY - 1)
    C = np.kron((sc / (MC - 1) * 2 - 1) * a, np.ones((2, 2, 1)))
    lev = np.stack([Y + C[:, :, 0] - C[:, :, 1], Y + C[:, :, 1], Y - C[:, :, 0] - C[:, :, 1]], -1)
    assert lev.min() >= LO - 1e-9 and lev.max() <= HI + 1e-9
    raw, masks, geo = photo(lev, m, blur, noise, rng)
    rgb = demosaic(raw, masks)
    # brightness, per pixel
    pi, pj = np.mgrid[0:N, 0:N]
    keep = (pi >= 4) & (pj >= 4) & (pi < N - 4) & (pj < N - 4)
    slipf = slip_field(N, slip_rms, rng)
    slip = None if slipf is None else (slipf[0][keep], slipf[1][keep])
    X = features(rgb, geo, pj[keep] + 0.5, pi[keep] + 0.5, reach=2.0, K=K, slip=slip)
    tr = rng.random(len(X)) < 0.4
    s = sy[keep]
    pred = fit(X[tr], s[tr] / (MY - 1) * 2 - 1)
    by, ey = info(pred(X[tr]), s[tr], pred(X[~tr]), s[~tr], MY)
    # colour, per 2x2 block
    bi, bj = np.mgrid[0:n, 0:n]
    keepb = (bi >= 2) & (bj >= 2) & (bi < n - 2) & (bj < n - 2)
    slipb = None if slipf is None else (slipf[0][::2, ::2][keepb], slipf[1][::2, ::2][keepb])
    Xb = features(rgb, geo, bj[keepb] * 2 + 1.0, bi[keepb] * 2 + 1.0, reach=3.0, K=K, slip=slipb)
    trb = rng.random(len(Xb)) < 0.4
    bc, ec = [], []
    for k in range(2):
        s = sc[:, :, k][keepb]
        pred = fit(Xb[trb], s[trb] / (MC - 1) * 2 - 1)
        mi, er = info(pred(Xb[trb]), s[trb], pred(Xb[~trb]), s[~trb], MC)
        bc.append(mi); ec.append(er)
    return {'bits_y': by, 'bits_c': bc, 'err_y': ey, 'err_c': ec, 'total': by + sum(bc) / 4,
            'gross': np.log2(MY) + 2 * np.log2(MC) / 4}


def kb(bits_per_px, side, overhead=0.06, code=0.85):
    """Payload in KB for a code `side` screen pixels across: 6% spent on finders, known cells and the header,
    and an error-correcting code that gets 85% of what the channel carries."""
    return side * side * (1 - overhead) * bits_per_px * code / 8 / 1000


if __name__ == '__main__':
    print(json.dumps(run_rgb((2, 2, 2), 1, 3.75, 1.0, 0.012), indent=1))
    print(json.dumps(run_dual(4, 4, 0.1125, 3.75, 1.0, 0.012), indent=1))
