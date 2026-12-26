"""Three ways to get more out of the neighbour-cancelling fit once the code comes out bit by bit.  SIMULATION.

    S=folder python3 teachers.py NAME ...        photos kept by state.py

  known       taught by the known cells alone, as talk.py does
  finished    taught by 12,000 (or 40,000) cells whose levels are known by now
  own cell    also told what the code says about the other two colours of the same cell
Prints the share of the bits the guesses carry when the code tells nothing, half of a bit, nearly all.
"""
import os, pickle, sys
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chaintalk, replay                                        # noqa: E402
from exit import info, spread                                   # noqa: E402

for name in sys.argv[1:]:
    rd = pickle.load(open(f'{os.environ["S"]}/R_{name}.pkl', 'rb'))
    lay, sg = rd.lay, 1 - 2.0 * rd.coded
    slotbits = np.empty(lay.nbits, np.uint8)
    slotbits[lay.perm] = rd.coded ^ lay.scramble
    tk = chaintalk.ChainTalk([rd], lay, rd.last, lambda *a: None)
    new, code, word = replay.lay_chain(lay, slotbits, 0.6, 40, 3, (1, 1), (.34,))
    tk.lay = new
    sg = 1 - 2.0 * word
    tk.prepare()
    sym = lay.symbols(rd.coded).reshape(-1, 3)
    known, data = np.flatnonzero(tk.known), np.flatnonzero(tk.data)
    rng = np.random.default_rng(3)
    order = rng.permutation(data)
    test = order[:20000]
    print(name, lay.M, lay.every, 'first guesses', round(float(info(tk.to_code(tk.first), sg)), 4), flush=True)
    for told in (0, .5, .95):
        s = spread(told)
        hint = tk.hints((sg * (s * s / 2 + s * rng.normal(size=len(sg)))).astype(np.float32))
        x = tk.levels([a + b for a, b in zip(tk.first, hint)])
        res = []
        for who, own in ((known, False), (order[20000:32000], False), (order[20000:60000], False), (known, True), (order[20000:32000], True), (order[20000:60000], True)):
            tk.OWN = own
            f = chaintalk.Fit(tk, tk.features(x, who), who, sym[who])
            out = f.judge(tk.features(x, test), test)
            got = []
            for c, b in enumerate(lay.b):
                sign = 1 - 2.0 * ((chaintalk.gray(b)[0][sym[test, c]][:, None] >> np.arange(b - 1, -1, -1)) & 1)
                got.append((1 - np.mean(np.logaddexp(0, -out[c] * sign)) / np.log(2)) * b)
            res.append(sum(got) / sum(lay.b))
        print(f'   told {told:.2f}  known {res[0]:.4f}, 12,000 finished {res[1]:.4f}, 40,000 finished {res[2]:.4f} | with its own cell: {res[3]:.4f} {res[4]:.4f} {res[5]:.4f}', flush=True)
