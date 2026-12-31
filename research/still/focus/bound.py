"""One kept photo: what field.py's guesses would carry if its model were learnt from the true levels, and if every neighbour of
a cell were known too.  No real reader has either.  This says how much of the loss is in learning, and how much is left.
S=folder python3 bound.py NAME [rounds]"""
import os, pickle, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '..')]
import read, talk, field
name, rounds = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3
rd = pickle.load(open(f'{os.environ["S"]}/R_{name}.pkl', 'rb'))
lay, sg, t0 = rd.lay, 1 - 2.0 * rd.coded, time.time()
code = lambda cells: np.concatenate([x[lay.data.ravel()].ravel() for x in cells])[lay.perm] * (1 - 2.0 * lay.scramble)
info = lambda cells: round(float(1 - np.mean(np.logaddexp(0, -code(cells) * sg)) / np.log(2)), 4)
sym = lay.symbols(rd.coded)
true = np.stack([lay.level[c][sym[:, :, c]] for c in range(3)], -1).reshape(-1, 3)
on = (~lay.frame).ravel()
true[~on] = 0
u, v = read.middles(np.ones((field.SIDE, field.SIDE), bool))
Z = talk.squeeze(read.around(rd.img, rd.pl, u, v, reach=2.0, K=11), on, 130)
often, far = talk.find_phase(true - talk.two_halves(Z, true, on, 1e-4), Z, on)
f = field.Field(lay, Z, often if far > 3 else None)
f.start(true, np.zeros_like(true))
f.learn()
f.x[on] = 0.5                                                   # the truth is for learning only: judging starts from nothing
got = []
for r in range(rounds):
    f.cavity(), f.mend(), f.check()
    got.append(info(f.out()))
    f.pass_on()
# every neighbour known: hide only the cell's own numbers from itself
keep, f.x = f.round_about, true
f.pi[:], f.tau[:] = 1e4, 1e4 * true
def hide(x, outside):
    y = keep(x, outside)
    if outside == 1e5:
        y[:, f.mid:f.mid + 3] = 8.0 if x is f.pi else 4.0
    return y
f.round_about = hide
f.cavity(), f.mend(), f.check()
print(name, f'repeat {f.phase}: learnt from the truth, round by round {got}; every neighbour known as well {info(f.out())}', f'{time.time() - t0:.0f} s', flush=True)
