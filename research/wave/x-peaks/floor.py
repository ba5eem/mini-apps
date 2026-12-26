"""What sets the floor: how far above the noise the waves of a wave code come out, with one thing after another
switched off.  SIMULATION ONLY (pretend screen and camera of cam.py); the "KB" column is COMPUTED from the
simulated figures.

For each photo the code is the one E24 designed for it (3 dB of safety), carrying random bytes.  The steps that
were sent are known here, so the noise on every wave can be measured directly: signal over noise = 1 / the mean
squared distance between the reader's guess at a step and the step.

    python3 floor.py           -> results/floor.txt, floor.json     (about 4 minutes)
"""
import sys, json, os
import numpy as np
import rig, wave2, cam
from rig import N

ROWS = [
    # name, switches of the picture and camera, switches of the reader
    ('everything on (the reader of E24)', {}, {}),
    ('no clipping at black and white', dict(peak='none'), {}),
    ('no screen unevenness', dict(uneven=0), {}),
    ('no sensor noise', dict(noise=0), {}),
    ('no Bayer pattern (nothing to fill in)', dict(bayer=False), {}),
    ('photo sampled 3 times a cell, no box', dict(how='fine'), {}),
    ('reader knows the camera exactly (9 cells)', {}, dict(genie=True)),
    ('... and with a pattern 13 cells across', {}, dict(genie=True, taps=6)),
    ('noise learnt for the 3 colours together', {}, dict(fullcov=True)),
    ('no clipping, no unevenness', dict(peak='none', uneven=0), {}),
    ('no clipping, no unevenness, no sensor noise', dict(peak='none', uneven=0, noise=0), {}),
    ('only unevenness left', dict(peak='none', noise=0), {}),
    ('only clipping left', dict(uneven=0, noise=0), {}),
    ('only sensor noise left', dict(peak='none', uneven=0), {}),
    ('all three off, no Bayer, sampled finely, known', dict(peak='none', uneven=0, noise=0, bayer=False, how='fine'), dict(genie=True, taps=6)),
    ('everything on, best reader here', dict(how='fine'), dict(genie=True, taps=6, fullcov=True)),
]


def measure(plan, Y, X, genie=False, taps=4, fullcov=False):
    """Signal over noise really seen on the data waves: overall, on the coarsest waves, by bits, and the bytes a
    perfect code could carry on these waves at that signal over noise (computed)."""
    if genie:
        H, R = wave2.learn(plan, Y, X * plan.amp, plan.used.any(-1) & plan.half, taps, fullcov)
    else:
        H, R = wave2.learn(plan, Y, plan.pilot_sym, plan.pilot, taps, fullcov)
    Z, nv = wave2.estimate(plan, Y, H, R)
    err = np.abs(Z - X) ** 2
    data = plan.bits > 0
    db = lambda sel: float(10 * np.log10(1 / err[sel].mean())) if sel.any() else None
    ring = np.minimum((plan.fr * 64).astype(int), 63)
    bits = 0.0
    for c in range(3):
        d = data[:, :, c]
        tot, cnt = np.bincount(ring[d], err[:, :, c][d], 64), np.bincount(ring[d], None, 64)
        ok = cnt > 0
        bits += float(np.sum(cnt[ok] * np.log2(1 + cnt[ok] / tot[ok])))
    top = plan.bits == plan.bits.max()
    return dict(all=db(data), coarse=db(data & (plan.fr < 0.1)[:, :, None]), mid=db(data & ((plan.fr >= 0.2) & (plan.fr < 0.3))[:, :, None]),
                top=db(top), top_bits=int(plan.bits.max()), thought_top=float(10 * np.log10(1 / nv[top].mean())),
                by_colour=[db(data & (np.arange(3) == c)[None, None, :]) for c in range(3)], kb=bits / 8000)


if __name__ == '__main__':
    out, lines = [], []
    say = lambda s: (lines.append(s), print(s, flush=True))
    say('What sets the floor of a wave code.  SIMULATION ONLY; the KB column is COMPUTED from the simulated figures.')
    say('The code is the one E24 designed for each photo (3 dB of safety, clip 2.5).  dB = signal over noise really seen on the')
    say('data waves (1 / mean squared error of the reader\'s guess at each step).  "coarse": waves under 0.1 ripples a cell;')
    say('"0.2-0.3": waves of that fineness; "top": the waves given the most bits; "all": every data wave.  KB: what a perfect')
    say('code could carry on the same waves at the signal over noise seen, ring by ring (sum of log2(1 + S/N) / 8000).')
    say('One photo each (seed 1).  Switched-off things are impossible in life; they are here to find the cause.')
    for m, blur in rig.CASES:
        plan = rig.e24_plan(m, blur)
        data, coded = rig.some_bytes(plan, 0.6, 1)
        scr_free = wave2.Plan.place(plan, coded)
        say('')
        say(f"{m} camera pixels a cell, blur {blur}: {int((plan.bits > 0).sum())} data waves, {plan.nbits} coded bits, most bits on a wave {int(plan.bits.max())} each way")
        say(f"  {'':48} {'coarse':>6} {'0.2-0.3':>7} {'top':>6} {'all':>6} | {'red':>5} {'green':>5} {'blue':>5} | {'KB':>6}")
        for name, skw, rkw in ROWS:
            Y, info = rig.shoot(plan, coded, m, blur, 1, **skw)
            r = measure(plan, Y, scr_free, **rkw)
            r.update(case=[m, blur], name=name, picture=info)
            out.append(r)
            f = lambda x: f"{x:6.1f}" if x is not None else '     -'
            say(f"  {name:48} {f(r['coarse'])} {f(r['mid']):>7} {f(r['top'])} {f(r['all'])} | {r['by_colour'][0]:5.1f} {r['by_colour'][1]:5.1f} {r['by_colour'][2]:5.1f} | {r['kb']:6.1f}")
    open(os.path.join(rig.RES, 'floor.txt'), 'w').write('\n'.join(lines) + '\n')
    json.dump(out, open(os.path.join(rig.RES, 'floor.json'), 'w'), indent=1)
