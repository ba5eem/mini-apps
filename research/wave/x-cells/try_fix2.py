"""Readers side by side on the photos that failed.  SIMULATION ONLY.   python3 try_fix2.py D 3.5 1.0 1 2 ...

"data bits wrong" is counted against what was sent, whether or not the reader accepted the result.  A line with 0
wrong and "accepted False" is a photo that was read perfectly and thrown away: wave.py asks for every parity sum to
hold before it looks at the SHA-256, and a bad guess at a parity bit alone is enough to break one."""
import sys, numpy as np
import sharp_diag as sd, sharp_ladder as sl, wave_fix2, trial, wave, waves
from trial import sim, N, G
name, m, blur = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
for seed in [int(s) for s in sys.argv[4:]]:
    plan, nbytes, data, coded, X, pic = sd.made(*sl.RUNGS[name], seed=seed)
    rng = np.random.default_rng(seed + 100)
    raw, masks, geo = sim.photo(pic * (1 + rng.normal(0, .02, pic.shape)), m, blur, .02, rng)
    y = waves.cells_seen(sim.demosaic(raw, masks), geo, N, G, m)
    for label, kw in (('was', dict(tones=False, loud=False)), ('loud only', dict(tones=False)), ('ripples only', dict(loud=False)), ('both', {})):
        out, f = wave_fix2.decode(y, plan, nbytes, geo=geo, **kw)
        llr = f['llr'] * (1 - 2.0 * coded)
        left = int(np.unpackbits(np.frombuffer(f['raw'][32:], np.uint8) ^ np.frombuffer(data, np.uint8)).sum())
        k = 8 * (nbytes + 32)
        print(f"{name} {m}/{blur} seed {seed} {label:>12}: accepted {out == data}, data bits wrong {left}, passes {f['passes']}, carried {1 - np.mean(np.log2(1 + np.exp(-llr))):.4f}, wrong and very sure {int((llr[:k] < -8).sum())} data {int((llr[k:] < -8).sum())} parity, ripples {len(f['tones'])}, loud {f['loud']}", flush=True)
