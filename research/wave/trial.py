"""Wave codes through the pretend screen and camera of ../sim/sim.py: which sizes come back whole.  SIMULATION ONLY.

    python3 trial.py design M BLUR        print the loading for a photo with M camera pixels a cell and that blur
    python3 trial.py run                  the trials -> results/trial.txt, trial.json
"""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sim'))
import sim, waves, wave

HERE = os.path.dirname(os.path.abspath(__file__))
SIDE, G = 375, 6
N = SIDE - 2 * G


def design(m, blur, noise=0.02, uneven=0.02, back_db=3.0, r0=0.8, clip=2.5, n=128):
    """The loading for photos of a given quality: sound the pretend channel with waves of every fineness, see how
    strong each comes out over the noise, and give each ring of fineness the steps that strength can carry, after
    taking `back_db` off for safety and aiming for a code that is about `r0` data."""
    span = sim.HI - sim.LO
    sigma = span / (2 * clip)
    r = waves.run(m, blur, noise, uneven, fc=0.71, clip=clip, N=n, G=G, detail=True)
    H, Rn = r['H'], r['Rn']
    f = np.fft.fftfreq(n)
    fr = np.hypot(*np.meshgrid(f, f, indexing='ij'))
    A = np.einsum('abki,abk,abkj->abij', H.conj(), 1 / Rn, H).real
    bins = np.minimum((fr * wave.Plan.BINS).astype(int), int(0.75 * wave.Plan.BINS))
    nb = int(0.75 * wave.Plan.BINS) + 1
    table = np.zeros((nb, 3), int)
    share = 0.3
    for _ in range(6):
        P = sigma ** 2 * n ** 4 / (share * n * n)                  # power of a shown wave if `share` of them are shown
        M = np.linalg.inv(np.eye(3)[None, None] + P * A)
        e = np.clip(np.einsum('abii->abi', M), 1e-12, 1 - 1e-12)
        sinr = (1 - e) / e * 10 ** (-back_db / 10)
        cap = 0.5 * np.log2(1 + sinr)                              # bits each way
        for c in range(3):
            mean = np.bincount(bins.ravel(), cap[:, :, c].ravel(), nb) / np.maximum(1, np.bincount(bins.ravel(), None, nb))
            table[:, c] = np.clip(np.floor(mean / r0 + 0.5), 0, wave.MAXB)
        table[0] = 0
        shown = (table[bins] > 0)
        share = max(shown.mean(), 1e-3)                            # the picture's power is shared among the shown waves
    return table


def photograph(pic, m, blur, noise, uneven, seed):
    rng = np.random.default_rng(seed)
    shown = pic * (1 + rng.normal(0, uneven, pic.shape)) if uneven else pic
    raw, masks, geo = sim.photo(shown, m, blur, noise, rng)
    return waves.cells_seen(sim.demosaic(raw, masks), geo, N, G, m)


def trial(table, nbytes, m, blur, noise=0.02, uneven=0.02, seed=1, clip=2.5):
    plan = wave.Plan(N, table)
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    pic, k = wave.encode(data, plan, sim.LO, sim.HI, clip, G)
    y = photograph(pic, m, blur, noise, uneven, seed + 100)
    out, facts = wave.decode(y, plan, nbytes)
    return out == data, dict(coded_bits=plan.nbits, rate=k / plan.nbits, passes=facts['passes'])


if __name__ == '__main__':
    if sys.argv[1] == 'design':
        t = design(float(sys.argv[2]), float(sys.argv[3]))
        plan = wave.Plan(N, t)
        print('rings (of 128 to the finest) x red green blue, bits each way:')
        print(t[:70].T)
        print('coded bits', plan.nbits, '=', plan.nbits // 8000, 'KB before the code;', int(plan.pilot.sum()), 'known waves')
    if sys.argv[1] == 'quick':
        m, blur, back = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
        t = design(m, blur, back_db=back)
        plan = wave.Plan(N, t)
        print('back', back, 'coded bits', plan.nbits)
        for rate in [float(x) for x in sys.argv[5:]]:
            nbytes = int(plan.nbits * rate / 8) - 32
            t0 = time.time()
            ok, f = trial(t, nbytes, m, blur)
            print(f"{nbytes:7d} bytes  (code {f['rate']:.2f} data)  came back whole: {ok}  passes {f['passes']}  {time.time() - t0:.0f} s", flush=True)
    if sys.argv[1] == 'run':
        os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
        rates = (0.92, 0.88, 0.84, 0.8, 0.75, 0.7, 0.6, 0.5, 0.4)
        lines = ['Wave codes through the pretend screen and camera of ../sim/sim.py: the biggest that came back whole.  SIMULATION ONLY.',
                 'A raw Bayer photo, noise 2% in a photosite, screen unevenness 2%, cells one screen pixel wide drawn exactly, and the',
                 'reader is told where the cells are.  The picture is 375 cells wide with a margin of 6.  Each code is designed for the',
                 'photo it is tried on ("back" is how many dB of safety the design took off), then made and read with two different',
                 'sets of bytes and noise; "whole" counts those.  Bytes are the data alone; a SHA-256 of 32 bytes rides along.', '',
                 f"{'cam px':>6} {'blur':>5} | {'back':>4} {'coded bits':>10} {'code is data':>12} {'bytes':>7} {'whole':>5} | next size up"]
        out = []
        for m in (3.0, 3.5, 4.0):
            for blur in (1.5, 2.5, 3.5, 4.5):
                best = None
                for back in (3.0, 1.0):
                    t = design(m, blur, back_db=back)
                    plan = wave.Plan(N, t)
                    tried = []
                    for rate in rates:
                        nbytes = int(plan.nbits * rate / 8) - 32
                        oks = [trial(t, nbytes, m, blur, seed=s)[0] for s in (1, 2)]
                        tried.append(dict(rate=rate, bytes=nbytes, whole=int(sum(oks))))
                        if all(oks):
                            break
                    got = tried[-1] if tried[-1]['whole'] == 2 else None
                    rec = dict(m=m, blur=blur, back=back, coded_bits=plan.nbits, tried=tried, table=t.tolist())
                    out.append(rec)
                    up = tried[-2] if len(tried) > 1 else None
                    lines.append(f"{m:6.1f} {blur:5.1f} | {back:4.0f} {plan.nbits:10d} {(got['rate'] if got else 0):12.2f} {(got['bytes'] if got else 0):7d} {(got['whole'] if got else 0):>3}/2 | " + (f"{up['bytes']} bytes: {up['whole']}/2" if up else 'none tried'))
                    print(lines[-1], flush=True)
        open(os.path.join(HERE, 'results', 'trial.txt'), 'w').write('\n'.join(lines) + '\n')
        json.dump(out, open(os.path.join(HERE, 'results', 'trial.json'), 'w'))
    if sys.argv[1] == 'ladder':
        # four codes, each designed once, each then photographed many ways: which photos read which code
        rungs = [('A', 3.5, 4.5, 0.75), ('B', 3.5, 3.5, 0.75), ('C', 3.5, 2.5, 0.75), ('D', 3.5, 1.5, 0.75), ('E', 4.0, 1.5, 0.8)]
        photos = [(m, blur) for m in (3.0, 3.5, 4.0, 4.5) for blur in (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.5)]
        lines = ['A ladder of wave codes, each designed once (for the photo named) and then photographed many ways.  SIMULATION ONLY.',
                 'Raw Bayer photo, noise 2% in a photosite, screen unevenness 2%, cells drawn exactly, reader told where the cells are.',
                 'yes = the bytes came back whole and passed their SHA-256.  Two photos each; "half" = one of the two.', '']
        out = []
        head = f"{'code':>4} {'bytes':>7} {'made for':>14} | " + ' '.join(f"{m:.1f}/{b:.1f}" for m, b in photos)
        lines += ['columns: camera pixels a cell / blur', head]
        for name, m0, b0, rate in rungs:
            t = design(m0, b0, back_db=3.0)
            plan = wave.Plan(N, t)
            nbytes = int(plan.nbits * rate / 8) - 32
            row = []
            for m, blur in photos:
                oks = sum(trial(t, nbytes, m, blur, seed=s)[0] for s in (1, 2))
                row.append(oks)
            out.append(dict(name=name, made_for=[m0, b0], bytes=nbytes, coded_bits=plan.nbits, photos=photos, whole=row))
            lines.append(f"{name:>4} {nbytes:7d} {m0:6.1f} / {b0:3.1f}   | " + ' '.join(f"{['no', 'half', 'yes'][o]:>7}" for o in row))
            print(lines[-1], flush=True)
        open(os.path.join(HERE, 'results', 'ladder.txt'), 'w').write('\n'.join(lines) + '\n')
        json.dump(out, open(os.path.join(HERE, 'results', 'ladder.json'), 'w'))
