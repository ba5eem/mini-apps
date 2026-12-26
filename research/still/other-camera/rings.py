"""COMPUTED from a kept state of the reader (../focus/field.py, just before the first round with the error-correcting code): how many bits the
cells carry by their distance from the middle, if they had 2, 4, 8, 16 or 32 levels in place of 8.  See E54 in ../../log.md.

As it was left: it needs a kept state, which is too big for the repository.  info(M, s) is the part that can be used by itself.
"""
import numpy as np
Z = np.random.default_rng(0).normal(size=4000)


def info(M, s):
    """Bits a cell carries with M levels evenly between 0 and 1, all used equally often, seen with a Gaussian error of spread s."""
    lev, tot = np.linspace(0, 1, M), 0
    for l in lev:
        y = l + s * Z
        d = -(y[:, None] - lev) ** 2 / (2 * s * s)
        top = d.max(1)
        own = np.exp(-(y - l) ** 2 / (2 * s * s) - top) / np.exp(d - top[:, None]).sum(1)
        tot += np.log2(M) + np.mean(np.log2(np.maximum(own, 1e-300)))
    return tot / M


if __name__ == '__main__':
    for s in (.04, .055, .075, .1, .14, .2):
        print(f'error {s}:', '  '.join(f'{M} levels {info(M, s):.2f}' for M in (2, 4, 8, 16, 32)))
