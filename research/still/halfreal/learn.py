#!/usr/bin/env python3
"""Learns the camera's kernels from a photo and the shown picture laid on it, free of any formula, and says what is left over.

A kernel here is a table: how much of the shown Y, R - Y and B - Y at each place round a pixel goes into the photo's Y, R - Y and B - Y there.  It is built of tents (straight-line bumps) that stand
on KNOTS each way: one pixel apart near the middle, wider farther out.  So it may have any shape that these can make: 15 x 15 tents, three colours in, three out.
"""
import importlib.util, os, sys
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lay as L
KNOTS = np.array([-12, -8, -5.5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5.5, 8, 12.])
R = 14
_x = np.arange(-R, R + 1)
TENT = np.stack([np.interp(_x, KNOTS, np.eye(len(KNOTS))[k], left=0, right=0) for k in range(len(KNOTS))], 1)          # (2 R + 1, tents)
TENT /= TENT.sum(0)
TENT = TENT.astype(np.float32)
N = len(KNOTS)
TO = np.array([L.W3, np.array([1, 0, 0]) - L.W3, np.array([0, 0, 1]) - L.W3], np.float32)                               # R G B -> Y, R - Y, B - Y


def theirs(name, *path):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, '..', *path))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def mixed(P, X, step=12, sigma=6):
    """The photo's own curve and mix of colours (../realcolour/edges/lib.py, Mix), from the whole picture."""
    E = theirs('edges_lib', 'realcolour', 'edges', 'lib.py')
    m = 24
    return E.Mix([(P[m:-m, m:-m], X[m:-m, m:-m])], sigma=sigma, step=step)


def features(X, at, chunk):
    """X: (H, W, 3) shown, already in Y, R - Y, B - Y.  at: flat numbers of pixels.  -> (n, 3 N N)"""
    H, W = X.shape[:2]
    y, x = at // W, at % W
    r = np.arange(-R, R + 1)
    q = X[(y[:, None] + r)[:, :, None], (x[:, None] + r)[:, None]]                  # n, 2R+1, 2R+1, 3
    q = np.einsum('nyxc,yi->nixc', q, TENT, optimize=True)
    return np.einsum('nixc,xj->ncij', q, TENT, optimize=True).reshape(len(at), -1)


def lesson(X, P, at, w=None, chunk=8000):
    """The sums for least squares, for pixels at.  w: a weight for every pixel of the picture, or None."""
    k = 3 * N * N + 1
    G, T, S = np.zeros((k, k)), np.zeros((k, P.shape[-1])), 0.
    Q = P.reshape(-1, P.shape[-1])
    for s in range(0, len(at), chunk):
        a = at[s:s + chunk]
        F, q = np.c_[features(X, a, chunk), np.ones(len(a), np.float32)], Q[a]
        if w is not None:
            v = w[a][:, None].astype(np.float32)
            F, q = F * v, q * v
        G += (F.T @ F).astype(np.float64); T += (F.T @ q).astype(np.float64); S += (q.astype(np.float64) ** 2).sum(0)
    return G, T, S, len(at)


def solve(l, hold=3e-5):
    """hold: every tent is held this much (share of the mean strength of the brightness tents) towards nothing; it keeps weak colour inputs from running wild."""
    G, T = l[0], l[1]
    d = np.trace(G[:N * N, :N * N]) / (N * N) * hold
    return np.linalg.solve(G + d * np.diag(np.r_[np.ones(len(G) - 1), 0]), T)


def table(K):
    """The solution as kernels (out, in, 2R+1, 2R+1): a delta of the shown picture spreads like the kernel turned round; here K[o, c, dy, dx] is the weight of the shown pixel at +dy, +dx."""
    k = K[:-1].T.reshape(K.shape[1], 3, N, N)
    return np.einsum('ocij,yi,xj->ocyx', k, TENT, TENT, optimize=True)


def through(X, K):
    """The whole picture through a kernel -> (H, W, outs)."""
    from scipy.signal import oaconvolve
    k = table(K)[:, :, ::-1, ::-1].astype(np.float32)
    out = np.stack([sum(oaconvolve(X[..., c], k[o, c], mode='same') for c in range(3)) + K[-1, o] for o in range(k.shape[0])], -1)
    return out.astype(np.float32)


def wave(k, f, way=None):
    """How much of a wave of f cycles a pixel comes through kernel k (2R+1, 2R+1): the size, the mean over all directions (or in one way: 0 across, 90 down)."""
    r = np.arange(-(k.shape[-1] // 2), k.shape[-1] // 2 + 1)
    ways = np.radians(np.arange(0, 180, 15) if way is None else [way])
    v = [abs((k * np.exp(-2j * np.pi * f * (r * np.cos(a) + r[:, None] * np.sin(a)))).sum()) for a in ways]
    return float(np.mean(v))


def sigma(k, fs=np.arange(.02, .2501, .01)):
    """The bell curve whose waves come through most alike: sigma, and its height."""
    v = np.array([wave(k, f) for f in fs])
    best = min((((v - (h := (v * (e := np.exp(-2 * (np.pi * s * fs) ** 2))).sum() / (e * e).sum()) * e) ** 2).sum(), s, h) for s in np.arange(.1, 6, .02))
    return best[1], best[2]
