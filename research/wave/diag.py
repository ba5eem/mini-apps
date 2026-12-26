"""Where a wave code loses: for one photo, how much the soft guesses really carry, ring by ring.  SIMULATION ONLY."""
import sys, hashlib
import numpy as np
import trial, wave, ldpc
from trial import sim, N, G

def look(m, blur, back, clip=2.5, uneven=0.02, noise=0.02, rate=0.6, seed=1):
    t = trial.design(m, blur, back_db=back, clip=clip)
    plan = wave.Plan(N, t)
    nbytes = int(plan.nbits * rate / 8) - 32
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    body = np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8))
    coded = ldpc.Code(len(body), plan.nbits).encode(body)
    scr = np.random.default_rng(plan.scramble_seed).integers(0, 2, plan.nbits).astype(np.uint8)
    X = plan.place(coded ^ scr)
    pic, k = wave.encode(data, plan, sim.LO, sim.HI, clip, G)
    y = trial.photograph(pic, m, blur, noise, uneven, seed + 100)
    out, f = wave.decode(y, plan, nbytes)
    llr = f['llr'] * (1 - 2.0 * coded)                      # > 0 where the guess leans the right way
    carried = 1 - np.mean(np.log2(1 + np.exp(-np.clip(llr, -50, 50))))
    print(f"m {m} blur {blur} back {back} clip {clip}: coded bits {plan.nbits}, each carries {carried:.3f} of a bit -> {plan.nbits * carried / 8000:.1f} KB in the soft guesses; decoded: {out == data}")
    Z, nv = f['Z'], f['nv']
    for b in range(1, wave.MAXB + 1):
        sel = plan.bits == b
        if sel.any():
            err = np.abs(Z[sel] - X[sel]) ** 2
            print(f"   waves with {b} bits each way: {int(sel.sum()):6d}   signal over noise really {10 * np.log10(1 / err.mean()):5.1f} dB, the reader thought {10 * np.log10(1 / nv[sel].mean()):5.1f} dB")

if __name__ == '__main__':
    a = [float(x) for x in sys.argv[1:]]
    look(*a)
