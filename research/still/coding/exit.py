"""How much the reader's neighbour-cancelling fit (talk.py) gains from what the error-correcting code tells it.  SIMULATION.

    S=folder python3 exit.py NAME [NAME ...]        NAME: a photo kept by ../tries/state.py, S/R_NAME.pkl

The code's help is made up here: hints about every coded bit that are right as often as they should be and carry a chosen
share of the bit ("told", 0 to 1).  The fit runs once with them, from the first guesses.  "got" is the share of the bits its guesses then
carry by themselves, the hints not counted.  If the code could be shaped to follow the fit exactly, the share of data it
could hold is the area under "got" from told 0 to told 1.  A code that cannot use the rounds at all holds at most "got"
at told 0.

    python3 exit.py twice NAME ...                  the first version, kept to show the mistake: the fit runs three times with
the same hints.  From the second time on, a cell's own hint comes back to it through its neighbours' guesses and is counted
again, so "got" is too good (results/exit-counted-twice.jsonl).
"""
import json, os, pickle, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '..'), os.path.join(H, '..', '..', 'wave')]
import talk                                             # noqa: E402


def info(l, sg):
    return 1 - np.mean(np.logaddexp(0, -l * sg)) / np.log(2)


def spread(want):
    """The spread s of hints N(s^2/2, s^2) that carry `want` of a bit."""
    if want <= 0:
        return 0.0
    x = np.random.default_rng(0).normal(size=20000)
    lo, hi = 0.0, 40.0
    for _ in range(40):
        s = (lo + hi) / 2
        if 1 - np.mean(np.logaddexp(0, -(s * s / 2 + s * x))) / np.log(2) < want:
            lo = s
        else:
            hi = s
    return hi


def by_bit(k, l, sg):
    """The share carried by each bit of each colour, the biggest step first."""
    lay = k.lay
    x, s = np.empty(lay.nbits), np.empty(lay.nbits)
    x[lay.perm], s[lay.perm] = l * (1 - 2.0 * lay.scramble), sg * (1 - 2.0 * lay.scramble)
    out, at = [], 0
    for b in lay.b:
        q = slice(at, at + lay.nd * b)
        a, t = x[q].reshape(-1, b), s[q].reshape(-1, b)
        out.append([round(float(info(a[:, i], t[:, i])), 3) for i in range(b)])
        at += lay.nd * b
    return out


def curve(name, told=(0, .3, .6, .8, .9, .96, 1), times=1):
    rd = pickle.load(open(f'{os.environ["S"]}/R_{name}.pkl', 'rb'))
    lay, sg = rd.lay, 1 - 2.0 * rd.coded
    t0 = time.time()
    k = talk.Talk([rd], lay, rd.last, lambda s: print('   ', s, flush=True))
    out = dict(name=name, rung=lay.name, M=lay.M, rate=lay.rate, first=round(float(info(k.to_code(k.first), sg)), 4), told=[], got=[], bits=[])
    cells, rng = k.first, np.random.default_rng(3)
    print(name, 'levels', lay.M, 'first guesses', out['first'], by_bit(k, k.to_code(k.first), sg), f'{time.time() - t0:.0f} s', flush=True)
    for a in told:
        s = spread(a) if a < 1 else 0
        hint = sg * (s * s / 2 + s * rng.normal(size=lay.nbits)) if a < 1 else sg * 12.0
        cells = k.first if times == 1 else cells
        for _ in range(times):
            cells = k.again([x + y for x, y in zip(cells, k.from_code(hint.astype(np.float32)))])
        l = k.to_code(cells)
        out['told'].append(a), out['got'].append(round(float(info(l, sg)), 4)), out['bits'].append(by_bit(k, l, sg))
        print(f'   told {a:.2f}  got {out["got"][-1]:.4f}  {out["bits"][-1]}  {time.time() - t0:.0f} s', flush=True)
    out['area'] = round(float(np.trapezoid(out['got'], out['told'])), 4)
    bits = lay.nbits
    print(f'   area {out["area"]}: {int(bits * out["area"] / 8) - 32} bytes at most this way; at told 0 {int(bits * out["got"][0] / 8) - 32}; the size now {lay.nbytes}', flush=True)
    return out


if __name__ == '__main__':
    twice = sys.argv[1] == 'twice'
    for n in sys.argv[1 + twice:]:
        with open(os.path.join(H, 'results', 'exit-counted-twice.jsonl' if twice else 'exit.jsonl'), 'a') as f:
            f.write(json.dumps(curve(n, times=3 if twice else 1)) + '\n')
