#!/usr/bin/env python3
"""How much must a photo carry before a code comes out, if nothing is learnt on the way?  SIMULATED with made-up hints, no photo.

    python3 threshold.py p100 c100

Every coded bit gets a hint of the same strength on average (Gaussian, right as often as it says).  From weak to strong in small steps: does the code come out in 400 passes?
A perfect code would come out as soon as the hints carry its rate, 0.6677 of a bit each.
"""
import os, sys
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(v, '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H, '..', 'final'), os.path.join(H, '..', 'coding'), os.path.join(H, '..', '..', 'wave')]
import cellcode, chaincode                                       # noqa: E402

X = np.random.default_rng(1).normal(size=200000)
share = lambda s: 1 - np.logaddexp(0, -(s * s / 2 + s * X)).mean() / np.log(2)


def size(want):
    lo, hi = .01, 12.
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if share(m) < want else (lo, m)
    return lo


for name in sys.argv[1:]:
    lay = cellcode.layout(name)
    code = lay.code
    noise = np.random.default_rng(3).normal(size=code.n)
    for want in ([float(x) for x in os.environ["WANT"].split(",")] if "WANT" in os.environ else (.670, .675, .680, .685, .690, .695, .700, .705, .710, .715, .720, .725, .730)):
        s = size(want)
        llr = (s * s / 2 + s * noise).astype(np.float32)          # the code word of all noughts
        if lay.start:
            dec, n = chaincode.Decoder(code), 0
            while n < 400:
                dec.run(llr, 10, np.ones(lay.L + 2, bool))
                n += 10
                wrong = float((llr + dec.add < 0).mean())
                if wrong < 1e-6:
                    break
        else:
            import read
            dec, n = read.Correct(code), 0
            while n < 400:
                bits, good, add = dec.run(llr, 10)
                n += 10
                wrong = float(np.mean(bits))
                if wrong < 1e-6:
                    break
        print(f'{name} rate {lay.rate}: hints carry {want:.3f}: {"comes out" if wrong < 1e-6 else "does not"} ({n} passes, {wrong:.4f} wrong)', flush=True)
        if wrong < 1e-6:
            break
