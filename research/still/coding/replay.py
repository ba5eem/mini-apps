"""The chained code on a photo kept by ../tries/state.py, at any share of data.  SIMULATION.

    S=folder python3 replay.py NAME RATE[:groups=60][:q=3][:seed=1,1][:tail=.34][:slope=0][:passes=3] [RATE...]

The coded bits in the photo stay what they are; another code is laid over them with a scramble made to fit, so one photo
can try any code of the same number of bits.
"""
import copy, os, pickle, sys, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '..')]
import chaincode, chaintalk                                     # noqa: E402


def lay_chain(lay, slotbits, rate, L, q, seed, tail, slope=0.0):
    """A copy of the layout with a chained code, scrambled so that the picture stays the same."""
    new = copy.copy(lay)
    rng = np.random.default_rng(5)
    new.L = L
    new.chain_cells, new.chain_at = chaincode.pieces(lay.data, L)
    sizes = np.diff(new.chain_at) * sum(lay.b)
    k = int(lay.nbits * rate) // 8 * 8
    code = chaincode.Chain(k, sizes, q=q, seed=seed, tail=tail, slope=slope)
    # the bits' places: group by group
    no = np.full(lay.data.size, -1)
    no[lay.data.ravel()] = np.arange(lay.nd)
    d = no[new.chain_cells]
    slots, at = [], 0
    for b in lay.b:
        slots.append(at + d[:, None] * b + np.arange(b))
        at += lay.nd * b
    new.perm = np.concatenate(slots, 1).ravel()[code.places(sizes, rng)]
    body = rng.integers(0, 2, k).astype(np.uint8)
    word = code.encode(body)
    new.scramble = (word ^ slotbits[new.perm]).astype(np.uint8)
    return new, code, word


if __name__ == '__main__':
    name = sys.argv[1]
    rd = pickle.load(open(f'{os.environ["S"]}/R_{name}.pkl', 'rb'))
    lay = rd.lay
    slotbits = np.empty(lay.nbits, np.uint8)
    slotbits[lay.perm] = rd.coded ^ lay.scramble
    t0 = time.time()
    say = lambda *a: print(f'   {time.time() - t0:4.0f} s', *a, flush=True)
    tk = chaintalk.ChainTalk([rd], lay, rd.last, say)
    for job in sys.argv[2:]:
        rate, *opt = job.split(':')
        opt = dict(a.split('=') for a in opt)
        L, q, passes = int(opt.get('groups', 60)), int(opt.get('q', 3)), int(opt.get('passes', 3))
        seed, tail = [[float(x) for x in opt.get(a, b).split(',')] for a, b in (('seed', '1,1'), ('tail', '.34'))]
        new, code, word = lay_chain(lay, slotbits, float(rate), L, q, seed, tail, float(opt.get('slope', 0)))
        tk.lay = new
        sg = 1 - 2.0 * word

        def info(l, add):
            """What the guesses and the code's hints really carry (the reader can't know): for all bits, then the first groups."""
            a, b = [1 - np.logaddexp(0, -x * sg) / np.log(2) for x in (l, add)]
            n = np.bincount(code.group)
            if 'more' not in opt:
                return f'{a.mean():.3f}'
            return f'{a.mean():.3f}' + ''.join(f"\n        {w}: " + ' '.join(f'{v:.2f}' for v in (np.bincount(code.group, weights=x) / n)[:12]) for w, x in (('guesses', a), ('hints', b)))
        t = time.time()
        bits, good, r = tk.rounds(code, passes=passes, check=info, say=say)
        ok = good and (bits == word).all()
        print(f'{name} {job}: {code.k // 8 - 32} bytes {"READ" if ok else "no"} after {r} rounds, {time.time() - t:.0f} s, {np.mean(bits[:code.k] != word[:code.k]):.4f} of the bits wrong', flush=True)
