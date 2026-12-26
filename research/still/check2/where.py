"""Where in the picture, and in which colour, does the reader lose bits?  Uses the truth, so this is a study, not a read.  SIMULATED.

    python3 where.py photo.heic truth.bin RUNG

Prints how much of the bits the reader's guesses carry after its first two fits, before the error-correcting code has said
anything: for the known cells (what the reader itself goes by) and for the data cells (what counts), by colour and by place.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cellcode, read, talk
from cellcode import SIDE, gray

photo, truth, rung = sys.argv[1:4]
lay = cellcode.layout(rung)
sym = lay.symbols(lay.coded(open(truth, 'rb').read())).reshape(-1, 3)
rd = read.Reader(photo)
print({k: v for k, v in rd.look().items() if k != 'turns'})
tk = talk.Talk([rd], lay, rd.last, lambda s: print(' ', s))
known, data = lay.known.ravel(), lay.data.ravel()


def carried(cells, on, c):
    b = lay.b[c]
    zero = 1 - 2.0 * ((gray(b)[0][sym[on, c]][:, None] >> np.arange(b - 1, -1, -1)) & 1)
    return 1 - np.logaddexp(0, -(cells[c][on] * zero)) / np.log(2)


for name, cells in (('first fit', tk.judge(tk.Y1)), ('second fit', tk.first)):
    print(f'{name}: carried by the known cells {tk.score(cells):.4f}, by the data cells '
          f'{np.concatenate([carried(cells, data, c).ravel() for c in range(3)]).mean():.4f}; needed a little more than {lay.rate}')
    for c in range(3):
        print(f'  {("red", "green", "blue")[c]:<6} known {carried(cells, known, c).mean():.4f}  data {carried(cells, data, c).mean():.4f}  '
              f'each bit of a level, data: {np.round(carried(cells, data, c).mean(0), 3).tolist()}')
i, j = np.divmod(np.arange(SIDE * SIDE), SIDE)
print('data cells, all colours together, 8 x 8 places over the picture:')
n = 8
total, count = np.zeros(n * n), np.zeros(n * n)
for c in range(3):
    k = carried(tk.first, data, c)
    at = (i[data] * n // SIDE) * n + j[data] * n // SIDE
    total += np.bincount(at, k.sum(1), n * n)
    count += np.bincount(at, minlength=n * n) * k.shape[1]
for row in (total / count).reshape(n, n):
    print('  ' + ' '.join(f'{x:.3f}' for x in row))
