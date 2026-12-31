"""Part B: the ladder of ../trial.py again, read three ways from the same photos.  SIMULATION ONLY.

The five codes of ../results/ladder.txt (same designs, same bytes, same photos, same random numbers), each photo read by
  was      the reader as it was (../wave.py decode on ../../sim/waves.py cells_seen)
  tones    the same, with steady ripples taken out first (wave_fix.detone)
  mended   tones, and reading between camera pixels with a smooth curve (all of wave_fix.py)

    python3 sharp_ladder.py run A,B 1.0          rungs A and B against every photo of blur 1.0 -> results/ladder_A,B_1.0.json
    python3 sharp_ladder.py run A,B,C,D,E 1.5 3.5      only photos with 3.5 camera pixels a cell
    python3 sharp_ladder.py table                -> results/sharp_ladder.txt
"""
import glob, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import trial, wave, waves
from trial import sim, N, G
import wave_fix

RES = os.path.join(HERE, 'results')
RUNGS = {'A': (3.5, 4.5, 0.75), 'B': (3.5, 3.5, 0.75), 'C': (3.5, 2.5, 0.75), 'D': (3.5, 1.5, 0.75), 'E': (4.0, 1.5, 0.8)}
MS = (3.0, 3.5, 4.0, 4.5)


def three(table, nbytes, m, blur, seed, noise=0.02, uneven=0.02, clip=2.5):
    """One code, one photo (made exactly as ../trial.py trial() makes them), three readers."""
    plan = wave.Plan(N, table)
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    pic, k = wave.encode(data, plan, sim.LO, sim.HI, clip, G)
    rng = np.random.default_rng(seed + 100)
    shown = pic * (1 + rng.normal(0, uneven, pic.shape))
    raw, masks, geo = sim.photo(shown, m, blur, noise, rng)
    rgb = sim.demosaic(raw, masks)
    y = waves.cells_seen(rgb, geo, N, G, m)
    a = wave.decode(y, plan, nbytes)[0] == data
    out, f = wave_fix.decode(y, plan, nbytes)
    b = out == data
    out, f2 = wave_fix.decode(wave_fix.cells_seen(rgb, geo, N, G, m), plan, nbytes)
    c = out == data
    return [bool(a), bool(b), bool(c)], [t[:4] for t in f['tones']]


if __name__ == '__main__':
    os.makedirs(RES, exist_ok=True)
    if sys.argv[1] == 'run':
        names, blur = sys.argv[2].split(','), float(sys.argv[3])
        ms = [float(x) for x in sys.argv[4:]] or MS
        out = []
        for name in names:
            m0, b0, rate = RUNGS[name]
            t = trial.design(m0, b0, back_db=3.0)
            nbytes = int(wave.Plan(N, t).nbits * rate / 8) - 32
            for m in ms:
                t0 = time.time()
                r = [three(t, nbytes, m, blur, s) for s in (1, 2)]
                whole = np.sum([x[0] for x in r], 0).tolist()
                out.append(dict(name=name, made_for=[m0, b0], bytes=nbytes, m=m, blur=blur, whole=whole, tones=[x[1] for x in r]))
                print(f"{name} {nbytes} bytes, photo {m}/{blur}: whole of 2 - was {whole[0]}, tones {whole[1]}, mended {whole[2]};  ripples taken out: "
                      + ', '.join(f"{'RGB'[c]} ({abs(fy):.3f},{fx * (1 if fy >= 0 else -1):+.3f}) {h:.4f}" for c, fy, fx, h in r[0][1]) + f"   {time.time() - t0:.0f} s", flush=True)
        json.dump(out, open(os.path.join(RES, f"ladder_{sys.argv[2]}_{blur}{'_' + '_'.join(sys.argv[4:]) if sys.argv[4:] else ''}.json"), 'w'))
    if sys.argv[1] == 'table':
        rows = []
        for f in sorted(glob.glob(os.path.join(RES, 'ladder_*.json'))):
            rows += json.load(open(f))
        old = {r['name']: r for r in json.load(open(os.path.join(HERE, '..', 'results', 'ladder.json')))}
        word = ['no', 'half', 'yes']
        L = ['The ladder of wave codes (../results/ladder.txt, E25) read again from the same photos by three readers.  SIMULATION ONLY.',
             'Raw Bayer photo, noise 2% in a photosite, screen unevenness 2%, cells drawn exactly, reader told where the cells are.',
             'yes = the bytes came back whole and passed their SHA-256 from both photos; half = from one of the two; no = from neither.',
             '"E25" is what ../results/ladder.txt recorded, "was" is the same reader run again here (they must agree), "tones" has',
             'the steady ripples taken out first, "mended" also reads between camera pixels with a smooth curve.', '']
        for blur in sorted({r['blur'] for r in rows}):
            L += [f"Photos with a blur of {blur}", f"{'code':>4} {'bytes':>7} {'made for':>10} | " + ' | '.join(f"{m:.1f}: {'E25':>4} {'was':>4} {'tones':>5} {'mended':>6}" for m in MS)]
            for name in RUNGS:
                cells = []
                for m in MS:
                    r = [x for x in rows if (x['name'], x['m'], x['blur']) == (name, m, blur)]
                    o = old[name]
                    was = word[o['whole'][[tuple(p) for p in o['photos']].index((m, blur))]] if [m, blur] in o['photos'] else ''
                    cells.append(f"     {was:>4} {word[r[0]['whole'][0]]:>4} {word[r[0]['whole'][1]]:>5} {word[r[0]['whole'][2]]:>6}" if r else f"     {was:>4} {'':>4} {'':>5} {'':>6}")
                o = old[name]
                L.append(f"{name:>4} {o['bytes']:7d} {o['made_for'][0]:5.1f}/{o['made_for'][1]:3.1f}  | " + ' | '.join(cells))
            L.append('')
        L += ['The ripples the mended reader took out of the first photo of each kind (code D; camera colour, ripples a cell down and', 'across, height in light where white is 0.95):']
        for r in rows:
            if r['name'] == 'D':
                L.append(f"   {r['m']}/{r['blur']}: " + (', '.join(f"{'RGB'[c]} ({abs(fy):.3f},{fx * (1 if fy >= 0 else -1):+.3f}) {h:.4f}" for c, fy, fx, h in r['tones'][0]) or 'none'))
        text = '\n'.join(L)
        print(text)
        open(os.path.join(RES, 'sharp_ladder.txt'), 'w').write(text + '\n')
