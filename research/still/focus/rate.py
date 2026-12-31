"""A kept photo (state.py) from its last fit to the bytes, with the reader of ../ (old) or of this folder (new): the share
of the coded bits that the guesses carry, round by round, with the code's own error correction.
S=folder python3 rate.py old|new NAME [rounds]"""
import os, pickle, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H, '..')] if sys.argv[1] == 'old' else [H, os.path.join(H, '..')]
if sys.argv[1] == 'old':
    sys.path.remove(H)
import read, talk
which, name, rounds = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 14
rd = pickle.load(open(f'{os.environ["S"]}/R_{name}.pkl', 'rb'))
lay, sg, t0, talking = rd.lay, 1 - 2.0 * rd.coded, time.time(), os.environ.get('LOUD')
info = lambda l: round(float(1 - np.mean(np.logaddexp(0, -l * sg)) / np.log(2)), 4)
say = lambda *a: print(which, name, f'{time.time() - t0:4.0f} s', *a, flush=True)
tk = talk.Talk([rd], lay, rd.last, say if talking else lambda *a: 0)
cells, dec, carried, good = tk.first, read.Correct(lay.code), [info(tk.to_code(tk.first))], False
if talking:
    say(carried)
for r in range(1, rounds + 1):
    bits, good, add = dec.run(tk.to_code(cells), 25)
    if good:
        break
    if which == 'old':
        new = tk.again([a + b for a, b in zip(cells, tk.from_code(add))])
        cells = new if r < 3 else [(a + b) / 2 for a, b in zip(cells, new)]
    else:                                                       # as finish() in read.py does it
        new = tk.next(cells, tk.from_code(add))
        cells = new if r < 3 or tk.field else [(a + b) / 2 for a, b in zip(cells, new)]
    carried.append(info(tk.to_code(cells)))
    if talking:
        say(carried[-1], 'after the code', info(np.clip(add, -30, 30)))
right = good and (bits == rd.coded[:lay.code.k]).all()
say(f'{lay.nbytes} bytes at rate {lay.rate}:', f'READ in round {r}' if right else 'not read', 'plain', info(rd.llr), 'then', carried)
