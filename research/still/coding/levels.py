"""Do evenly spaced levels waste anything?  COMPUTED for one colour of one cell, whose neighbours have been taken out, seen with
plain noise.

    python3 levels.py            the best spacing, for a range of noise -> results/levels.txt
    python3 levels.py whole      what is lost by judging the bits of a level one at a time -> results/levels-whole.txt

A level can't be darker than 0 or brighter than 1, so what counts is the noise against that range.  "even": evenly spaced
levels, each used as often, their bits judged one at a time as the reader does.  "best spacing": the same with the levels
moved to where the bits carry most.  "nothing better": the most any choice of levels and of how often to use them carries.
"""
import os
import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp
H = os.path.dirname(os.path.abspath(__file__))
Z, W = np.polynomial.hermite_e.hermegauss(60)
W = W / W.sum()


def bits(x, s):
    """What the bits of a Gray labelled level carry together; s: noise, one number or one for each level."""
    x, M = np.asarray(x, float), len(x)
    s = np.broadcast_to(s, (M,))
    lab, tot = np.arange(M) ^ (np.arange(M) >> 1), 0
    y = x[:, None] + s[:, None] * Z
    d = -(y[..., None] - x) ** 2 / (2 * s * s) - np.log(s)
    for q in range(int(np.log2(M))):
        one = (lab >> q) & 1 == 1
        l = logsumexp(d[..., ~one], axis=-1) - logsumexp(d[..., one], axis=-1)
        tot += 1 - (W * np.logaddexp(0, -l * (1 - 2.0 * one[:, None]))).sum(1).mean() / np.log(2)
    return tot


def most(s, n=161, rounds=500):
    x, y = np.linspace(0, 1, n), np.linspace(-5 * s, 1 + 5 * s, 600)
    p, T = np.ones(n) / n, np.exp(-(y - np.linspace(0, 1, n)[:, None]) ** 2 / (2 * s * s))
    T /= T.sum(1, keepdims=True)
    for _ in range(rounds):
        q = p @ T
        D = (T * np.log((T + 1e-300) / (q + 1e-300))).sum(1)
        p = p * np.exp(D)
        p /= p.sum()
    return float((p * (T * np.log((T + 1e-300) / (p @ T + 1e-300))).sum(1)).sum() / np.log(2))


def spaced(M, s):
    """Levels from 0 to 1 with the gaps free."""
    def lay(g):
        g = np.exp(g - g.max())
        return np.concatenate([[0], np.cumsum(g) / g.sum()])
    best = minimize(lambda g: -bits(lay(g), s), np.zeros(M - 1), method='Powell', options=dict(maxiter=4000, xtol=1e-3, ftol=1e-7))
    return lay(best.x), -best.fun


def whole(x, s):
    """What an evenly used level carries if it is judged as a whole: what coding each bit by itself, one after the other, or
    going back and forth between the bits of a level, could get at best."""
    y = np.asarray(x)[:, None] + s * Z
    d = -(y[..., None] - x) ** 2 / (2 * s * s)
    return np.log2(len(x)) + ((W * (-(Z ** 2) / 2 - logsumexp(d, axis=-1))).sum(1).mean()) / np.log(2)


def print_whole():
    with open(os.path.join(H, 'results', 'levels-whole.txt'), 'w') as f:
        for line in ['COMPUTED.  Bits one colour of one cell carries: its bits one at a time, and the whole level at once.', 'noise | 4 levels | 8 levels'] + [
                f'{s:.3f} | ' + ' | '.join(f'{bits(x, s):.3f} {whole(x, s):.3f} ({100 * whole(x, s) / bits(x, s) - 100:+.1f}%)' for x in (np.arange(4) / 3, np.arange(8) / 7))
                for s in (.24, .20, .17, .14, .12, .10, .085, .07, .06, .05)]:
            print(line)
            print(line, file=f)


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['whole']:
        print_whole()
        sys.exit()
    with open(os.path.join(H, 'results', 'levels.txt'), 'w') as f:
        def out(*a):
            print(*a, flush=True)
            print(*a, file=f)
        out('COMPUTED.  Bits one colour of one cell carries.\nnoise | even: 2, 4, 8, 16 levels | best spacing: 4 levels, 8 levels | nothing better | gain of the best spacing | the 8 levels')
        for s in (.24, .20, .17, .14, .12, .10, .085, .07, .06, .05, .04):
            even = [bits(np.arange(m) / (m - 1), s) for m in (2, 4, 8, 16)]
            (x4, b4), (x8, b8) = spaced(4, s), spaced(8, s)
            top = most(s)
            out(f'{s:.3f} | ' + ' '.join(f'{e:.3f}' for e in even) + f' | {b4:.3f} {b8:.3f} | {top:.3f} | {100 * (max(b4, b8) / max(even) - 1):4.1f}% | ' + ' '.join(f'{v:.2f}' for v in x8) + ' | 4: ' + ' '.join(f'{v:.2f}' for v in x4))
