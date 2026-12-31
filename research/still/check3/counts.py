"""Checks sums that the reports state: byte counts of every size, and how much of the finest detail each kind of blur leaves.  COMPUTED."""
import os, sys
import numpy as np
from scipy.special import j1
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'coding'))
import cellcode                                                 # noqa: E402
print('COMPUTED.  375 x 375 =', 375 * 375, 'cells.  bytes = coded bits x rate / 8, less 32 bytes of SHA-256; the length of what is inside is not counted anywhere.')
for r in cellcode.RUNGS:
    lay = cellcode.layout(r)
    code = lay.code
    assert lay.nbits == lay.nd * sum(lay.b) == code.n and code.k == 8 * (lay.nbytes + 32)
    print(f'{r:<5} frame {int(lay.frame.sum())}, known {int(lay.known.sum())}, data {lay.nd} cells x {sum(lay.b)} bits = {code.n} coded bits, of which {code.k} data and {code.n - code.k} sums: {lay.nbytes} bytes, true rate {code.k / code.n:.4f}')
print('share of a pattern of one cell light, one dark, along a row, that a blur leaves (Gaussian, and a disc of radius twice the sigma):')
for m, s in ((3.3, 1.0), (3.3, 1.5), (3.3, 2.0), (3.3, 2.5), (6.6, 2.0), (6.6, 3.5), (6.6, 5.0), (2.9, 1.0), (6.0, 1.5)):
    f = 1 / (2 * m)
    q = 2 * np.pi * f * 2 * s
    print(f'  {m} camera pixels a cell, blur {s}: {np.exp(-2 * (np.pi * s * f) ** 2):.3f} and {2 * j1(q) / q:+.3f}')
