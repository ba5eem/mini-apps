"""What is left wrong when the chained reader (../coding) finishes every group and the sums still do not all hold.  SIMULATED photos.

    python3 residue.py FOLDER_WITH_photos/_AND_truth/bytes [size]

Reads the kept photo again with ../coding, then looks with the true bytes (no reader has those) at which bits are wrong, and tries
what a reader could do about it without them: let the error-correcting code go on for longer, or start it afresh from the last guesses.
"""
import os, sys
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H, '..', 'coding'), os.path.join(H, '..', '..', 'wave')]
import chaincode, chaintalk, read                               # noqa: E402
work = sys.argv[1]
photo = [f'{work}/photos/{f}' for f in sorted(os.listdir(work + '/photos'))][0]
rd = read.Reader(photo)
rd.look()
lay, kept = rd.lay, {}
holds = chaincode.Decoder.holds


def note(self, llr):
    kept['llr'] = llr.copy()
    return holds(self, llr)


chaincode.Decoder.holds = note
tk = chaintalk.ChainTalk([rd], lay, rd.last, lambda *a: None)
bits, good, r = tk.rounds(lay.code)
code, want = lay.code, lay.coded(open(work + '/truth/bytes', 'rb').read())


def tell(what, bits, odd):
    wrong = np.flatnonzero(bits != want)
    print(f'{what}: {len(wrong)} of {code.n} coded bits wrong, {int((wrong < code.k).sum())} of them data; {int(odd.sum())} of {code.m} sums odd; '
          f'wrong bits in groups {np.unique(code.group[wrong], return_counts=True)[0].tolist()[:20]}', flush=True)
    return wrong


dec, llr = tk.dec, kept['llr']
print(f'SIMULATED.  {lay.name}, {lay.nbytes} bytes, {r} rounds, sums {"all hold" if good else "do not all hold"}')
wrong = tell('as the reader left it', *holds(dec, llr))
if len(wrong):
    deg = np.bincount(code.var, minlength=code.n)
    print('  what the photo said of the wrong bits (above 0: right side):', np.round(np.sort((llr * (1 - 2.0 * want))[wrong])[:12], 1).tolist(), ' in how many sums:', np.bincount(deg[wrong]).tolist())
    every = np.ones(lay.L + 2, bool)
    for more in (10, 40, 100):
        dec.run(llr, more, every)
        wrong = tell(f'  {more} passes more over everything', *holds(dec, llr))
        if not len(wrong):
            break
    d2 = chaincode.Decoder(code)
    d2.run(llr, 100, every)
    tell('  the code started afresh from the last guesses, 100 passes', *holds(d2, llr))
