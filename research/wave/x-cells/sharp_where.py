"""Part B, step 2: on which waves does the damage of a very sharp photo sit?  SIMULATION ONLY.

Code D of the ladder (made for 3.5 camera pixels a cell, blur 1.5) in one photo.  For every data wave: the error the
reader really made, over the error it expected.  If the reader is right about its noise that ratio is about 1
everywhere.  Prints the share of all the error held by the worst waves, where the worst sit, and, after the
error-correcting code has given up, how many bits are still wrong.

    python3 sharp_where.py 3.5 1.0 [seed]
"""
import sys
import numpy as np
import sharp_diag as sd
import wave_fix, trial, wave, waves
from trial import sim, N, G

m, blur = float(sys.argv[1]), float(sys.argv[2])
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
plan, nbytes, data, coded, X, pic = sd.made(3.5, 1.5, 0.75, seed=seed)
rng = np.random.default_rng(seed + 100)
shown = pic * (1 + rng.normal(0, .02, pic.shape))
raw, masks, geo = sim.photo(shown, m, blur, .02, rng)
rgb = sim.demosaic(raw, masks)
fy, fx, fr, half, _ = wave.grid(N)
for name, y, dec in (('was', waves.cells_seen(rgb, geo, N, G, m), wave.decode),
                     ('tones', waves.cells_seen(rgb, geo, N, G, m), wave_fix.decode),
                     ('mended', wave_fix.cells_seen(rgb, geo, N, G, m), wave_fix.decode)):
    out, f = dec(y, plan, nbytes)
    llr = f['llr'] * (1 - 2.0 * coded)
    print(f"{name}: whole {out == data}, passes {f['passes']}; carried {1 - np.mean(np.log2(1 + np.exp(-llr))):.4f}; bits guessed wrong {np.mean(llr < 0):.4f}, wrong and very sure {int((llr < -8).sum())}, at the limit {int((llr < -9.99).sum())}")
    for c in range(3):
        sel = np.flatnonzero((plan.bits[:, :, c] > 0).ravel())
        e = np.abs(f['Z'][:, :, c].ravel()[sel] - X[:, :, c].ravel()[sel]) ** 2
        r = e / f['nv'][:, :, c].ravel()[sel]
        o = np.argsort(-r)
        s = np.sort(e)[::-1]
        print(f"  {'RGB'[c]}: {len(sel)} waves, mean error/expected {r.mean():.2f}, waves over 12x expected {int((r > 12).sum())} (chance alone: {len(sel) * np.exp(-12):.1f}); worst 20 waves hold {s[:20].sum() / s.sum():.1%}, worst 1% hold {s[:len(s) // 100].sum() / s.sum():.1%} of the error")
        print('     worst (down, across, times expected): ' + ' '.join(f"({fy.ravel()[sel[k]]:.3f},{fx.ravel()[sel[k]]:+.3f},{r[k]:.0f})" for k in o[:8]))
        # coarse map: mean ratio in boxes of the half plane
        by = np.minimum((np.abs(fy.ravel()[sel]) * 20).astype(int), 9)
        bx = np.minimum(((fx.ravel()[sel] + .5) * 20).astype(int), 19)
        tot = np.bincount(by * 20 + bx, r, 200); cnt = np.bincount(by * 20 + bx, None, 200)
        mp = np.where(cnt > 20, tot / np.maximum(cnt, 1), np.nan).reshape(10, 20)
        if name != 'tones':
            for a in range(10):
                print('      ' + ' '.join('  . ' if np.isnan(v) else f"{v:4.1f}" for v in mp[a]))
