#!/usr/bin/env python3
"""A yardstick to compare two cameras on our picture without a read: how many bits a cell a plain straight filter, one for each ring, would get.  COMPUTED from how the photo goes together with the true picture
(codepair.py, measure.py).  It is NOT a limit: what the reader undoes besides (the Mac's own scaling, the stripes of red, green and blue, the tone curve) counts as noise here, so real readers get much more.

    python3 -I bits.py PIXELS-A-CELL NAME-k.npz [...]

For every ring round the middle: at each wave, how strongly the photo's brightness and two colours follow the shown ones against what is left over; waves that a cell of that size cannot tell apart are added up; then
half the logarithm, as if cells and what is left over were bell-shaped.  Only the order and the shares between cameras mean something.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from rings import split
from measure import NF2
p = float(sys.argv[1])


def ring(S):
    H, N, A = split(S)                                                                # 17 x 17 x 3 x 3, N the same, A the shown strengths
    C = np.zeros(A.shape[:2] + (3, 3), complex)
    C[..., [0, 1, 2], [0, 1, 2]] = A
    N = N + 1e-9 * np.trace(N.reshape(-1, 3, 3).mean(0)).real * np.eye(3)
    r = np.sqrt(np.maximum(A, 0))[..., None] * np.conj(np.swapaxes(H, -1, -2)) @ np.linalg.inv(N) @ H * np.sqrt(np.maximum(A, 0))[..., None, :]
    n = 24; u = (np.arange(n) + .5) / n / 2 / p                                       # waves of the cells, one quarter
    total = np.zeros((n, n, 3, 3), complex)
    for i in range(-3, 4):
        for j in range(-3, 4):
            fo, fa = np.abs(u + i / p), np.abs(u + j / p)
            o, a = np.meshgrid(np.round(fo * 32).astype(int), np.round(fa * 32).astype(int), indexing='ij')
            ok = (o < NF2 - 1) & (a < NF2 - 1)
            total += np.where(ok[..., None, None], r[np.minimum(o, NF2 - 1), np.minimum(a, NF2 - 1)], 0)
    return .5 * np.log2(np.maximum(np.linalg.det(np.eye(3) + total).real, 1)).mean()


for f in sys.argv[2:]:
    z = np.load(f); b = [(ring(z['ring'][k].astype(complex)), z['nring'][k]) for k in range(len(z['nring'])) if z['nring'][k] >= 12]
    print(f"{os.path.basename(f):40s} bits a cell, middle to corner: {' '.join(f'{v:5.2f}' for v, _ in b)} | all {sum(v * n for v, n in b) / sum(n for _, n in b):.2f} of 9")
