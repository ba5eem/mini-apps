"""How much a wave code loses when the reader is a little wrong about where the cells are.  SIMULATION ONLY.

The reader of ../wave.py is told exactly where every cell is.  Here it is told slightly wrong, by a known amount:
a smooth slip across the picture (sim.slip_field: a few slow ripples, 0.5 to 2.5 across the picture, each way) of
a stated rms size in cells.  Two more kinds for comparison: the same shift everywhere, and a picture taken to be
slightly too big (a slip that grows steadily from the middle).

For each, on the same photos: how much of a bit each coded bit still carries (the soft guesses against the truth,
as ../diag.py counts it), and the biggest code that comes back whole, twice out of twice, in steps of 2% of the
coded bits.

    python3 slip.py 4.0 1.5        -> results/slip-4.0-1.5.json, row by row (carries on if cut off)
    python3 slip.py table          -> results/slip.txt from the .json files
"""
import glob, hashlib, json, os, sys, time
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
import sim, waves, wave, ldpc, trial
from trial import N, G

KINDS = [('none', 0.0), ('smooth', 0.02), ('smooth', 0.05), ('smooth', 0.1), ('smooth', 0.2), ('smooth', 0.4),
         ('same everywhere', 0.2), ('same everywhere', 0.5), ('too big', 0.05), ('too big', 0.1), ('too big', 0.2)]
RATES = [round(0.92 - 0.02 * i, 2) for i in range(22)] + [0.4, 0.3, 0.2, 0.1]      # 2% apart down to half, then coarser


def slip(kind, rms, seed=5):
    """(du, dv), each (N, N), in cells: how far from the truth the reader looks for each cell."""
    if kind == 'none' or not rms:
        return np.zeros((N, N)), np.zeros((N, N))
    if kind == 'smooth':
        a, b = sim.slip_field(N, rms, np.random.default_rng(seed))
        return a, b
    if kind == 'same everywhere':
        return np.full((N, N), rms), np.full((N, N), rms)
    if kind == 'too big':
        ci, cj = np.mgrid[0:N, 0:N] - (N - 1) / 2.0
        k = rms / np.sqrt((cj ** 2).mean())
        return cj * k, ci * k


def cells_seen(rgb, geo, m, du, dv):
    box = max(1, int(round(m)))
    sm = np.stack([ndi.uniform_filter(rgb[:, :, c], box, mode='nearest') for c in range(3)], -1)
    ci, cj = np.mgrid[0:N, 0:N]
    r, c = sim.to_camera(geo, cj + G + 0.5 + du, ci + G + 0.5 + dv)
    return np.stack([ndi.map_coordinates(sm[:, :, p], np.stack([r, c]), order=1, mode='nearest') for p in range(3)], -1)


class Shot:
    """One code of one size, made and photographed once; read as often as wanted with different slips."""
    def __init__(self, table, rate, m, blur, seed, noise=0.02, uneven=0.02, clip=2.5):
        self.plan = wave.Plan(N, table)
        self.nbytes = int(self.plan.nbits * rate / 8) - 32
        self.data = np.random.default_rng(seed).integers(0, 256, self.nbytes, dtype=np.uint8).tobytes()
        body = np.unpackbits(np.frombuffer(hashlib.sha256(self.data).digest() + self.data, np.uint8))
        self.coded = ldpc.Code(len(body), self.plan.nbits).encode(body)
        pic, _ = wave.encode(self.data, self.plan, sim.LO, sim.HI, clip, G)
        rng = np.random.default_rng(seed + 100)
        raw, masks, self.geo = sim.photo(pic * (1 + rng.normal(0, uneven, pic.shape)), m, blur, noise, rng)
        self.rgb, self.m = sim.demosaic(raw, masks), m

    def read(self, du, dv):
        out, f = wave.decode(cells_seen(self.rgb, self.geo, self.m, du, dv), self.plan, self.nbytes)
        llr = f['llr'] * (1 - 2.0 * self.coded)
        return out == self.data, float(1 - np.mean(np.log2(1 + np.exp(-np.clip(llr, -50, 50)))))


def run(m, blur, back=3.0):
    table = trial.design(m, blur, back_db=back)
    nbits = wave.Plan(N, table).nbits
    shots = {}
    def shot(rate, seed):
        if (rate, seed) not in shots:
            shots[rate, seed] = Shot(table, rate, m, blur, seed)
        return shots[rate, seed]
    path = os.path.join(HERE, 'results', f'slip-{m}-{blur}.json')
    rows = json.load(open(path))['rows'] if os.path.exists(path) else []          # carry on from a run that was cut off
    for kind, rms in KINDS[len(rows):]:
        for old in [k for k in shots if k[0] != 0.8]:
            del shots[old]                                                         # keep memory small
        du, dv = slip(kind, rms)
        real = float(np.sqrt(((du ** 2).mean() + (dv ** 2).mean()) / 2))
        carried = shot(0.8, 1).read(du, dv)[1]
        start = next((i for i, r in enumerate(RATES) if r <= carried * 0.93 + 0.05), len(RATES) - 1)
        best, tried = None, []
        i = start
        while i < len(RATES):
            oks = [bool(shot(RATES[i], s).read(du, dv)[0]) for s in (1, 2)]
            tried.append(dict(rate=RATES[i], bytes=shot(RATES[i], 1).nbytes, whole=sum(oks)))
            if all(oks):
                best = tried[-1]
                break
            i += 1
        if best and i == start and i > 0:           # the first size tried passed: go up until one fails
            j = i - 1
            while j >= 0:
                oks = [bool(shot(RATES[j], s).read(du, dv)[0]) for s in (1, 2)]
                tried.append(dict(rate=RATES[j], bytes=shot(RATES[j], 1).nbytes, whole=sum(oks)))
                if not all(oks):
                    break
                best = tried[-1]
                j -= 1
        rows.append(dict(kind=kind, rms=rms, rms_each_way=real, worst=float(max(np.abs(du).max(), np.abs(dv).max())), carried=carried,
                         bytes=best['bytes'] if best else 0, rate=best['rate'] if best else 0, tried=tried))
        print(f"{m} {blur}  {kind:>16} {rms:4.2f}  carried {carried:.3f}  whole {rows[-1]['bytes']:7d} bytes (rate {rows[-1]['rate']})", flush=True)
        json.dump(dict(m=m, blur=blur, back=back, coded_bits=nbits, rows=rows, simulation=True), open(path, 'w'), indent=1)
    return dict(m=m, blur=blur, back=back, coded_bits=nbits, rows=rows, simulation=True)


def table():
    lines = ['What a wave code loses when its reader is told slightly wrong where the cells are.  SIMULATION ONLY.',
             'The codes and photos of ../results/trial.txt (sim.photo: raw Bayer, noise 2%, unevenness 2%, picture 375 cells wide,',
             'margin 6, designed with 3 dB of safety).  The reader looks for each cell this far from where it is:',
             '  smooth            a few slow ripples across the picture (0.5 to 2.5 of them each way), of the rms size given, in cells',
             '  same everywhere   every cell off by the same amount each way',
             '  too big           the picture taken to be slightly too big: the slip grows steadily from the middle',
             '"carried" is how much of a bit each coded bit still carries in the reader\'s soft guesses (code of 0.80 data, one photo).',
             '"bytes" is the biggest code that came back whole from two photos out of two, sizes 2% of the coded bits apart',
             'down to half and then 10% apart (0 = not even a code of 0.10 data came back);',
             '"kept" is that as a share of the size with no slip.', '']
    for path in sorted(glob.glob(os.path.join(HERE, 'results', 'slip-*.json'))):
        r = json.load(open(path))
        base = r['rows'][0]['bytes']
        lines += [f"{r['m']} camera pixels a cell, blur {r['blur']}  ({r['coded_bits']} coded bits)",
                  f"  {'slip':>16} {'rms':>5} {'worst':>6} | {'carried':>7} {'bytes':>7} {'kept':>5}"]
        for w in r['rows']:
            lines.append(f"  {w['kind']:>16} {w['rms']:5.2f} {w['worst']:6.2f} | {w['carried']:7.3f} {w['bytes']:7d} {100 * w['bytes'] / base:4.0f}%")
        lines.append('')
    open(os.path.join(HERE, 'results', 'slip.txt'), 'w').write('\n'.join(lines))
    print('\n'.join(lines))


if __name__ == '__main__':
    if sys.argv[1] == 'table':
        table()
    else:
        m, blur = float(sys.argv[2 - 1]), float(sys.argv[2])
        t0 = time.time()
        r = run(m, blur)
        json.dump(r, open(os.path.join(HERE, 'results', f'slip-{m}-{blur}.json'), 'w'), indent=1)
        print(f'{time.time() - t0:.0f} s')
