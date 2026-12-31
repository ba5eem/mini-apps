"""Part B, step 1: why does a wave code fail in a very sharp photo?  SIMULATION ONLY.

One code (designed for `m0` camera pixels a cell and blur `b0`, as the ladder of ../trial.py does) is photographed
at other blurs, and for each photo this prints what the soft guesses really carry and, for the waves of each
loading, the signal over noise the reader really had beside what it thought it had.

    python3 sharp_diag.py 3.5 1.5 0.75   3.5 1.0   3.5 1.5
"""
import sys, os, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import trial, wave, ldpc
from trial import sim, N, G


def made(m0, b0, rate, seed=1, clip=2.5):
    t = trial.design(m0, b0, back_db=3.0)
    plan = wave.Plan(N, t)
    nbytes = int(plan.nbits * rate / 8) - 32
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    body = np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8))
    coded = ldpc.Code(len(body), plan.nbits).encode(body)
    scr = np.random.default_rng(plan.scramble_seed).integers(0, 2, plan.nbits).astype(np.uint8)
    X = plan.place(coded ^ scr)
    pic, k = wave.encode(data, plan, sim.LO, sim.HI, clip, G)
    return plan, nbytes, data, coded, X, pic


def report(plan, nbytes, data, coded, X, y, label, decoder=wave.decode):
    out, f = decoder(y, plan, nbytes)
    llr = f['llr'] * (1 - 2.0 * coded)
    carried = 1 - np.mean(np.log2(1 + np.exp(-np.clip(llr, -50, 50))))
    wrong_sure = int(((llr < -8)).sum())
    lines = [f"{label}: coded bits {plan.nbits}, code is {8 * (nbytes + 32) / plan.nbits:.2f} data, each soft guess carries {carried:.3f} of a bit; "
             f"{wrong_sure} bits wrong and very sure; came back whole: {out == data}"]
    Z, nv = f['Z'], f['nv']
    for b in range(1, wave.MAXB + 1):
        sel = plan.bits == b
        if sel.any():
            err = np.abs(Z[sel] - X[sel]) ** 2
            lines.append(f"   waves with {b} bits each way: {int(sel.sum()):6d}   signal over noise really {10 * np.log10(1 / err.mean()):5.1f} dB, the reader thought {10 * np.log10(1 / nv[sel].mean()):5.1f} dB")
    return '\n'.join(lines), out == data


if __name__ == '__main__':
    a = [float(x) for x in sys.argv[1:]]
    stuff = made(a[0], a[1], a[2])
    for m, blur in zip(a[3::2], a[4::2]):
        y = trial.photograph(stuff[5], m, blur, 0.02, 0.02, 101)
        print(report(*stuff[:5], y, f"made for {a[0]}/{a[1]}, photo {m}/{blur}")[0], flush=True)
