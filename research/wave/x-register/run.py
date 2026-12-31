"""Trials of reg.py: how well the reader finds the cells, and what that costs in bytes.  SIMULATION ONLY.

    python3 run.py cost                 what the marks take, in coded bits (computed)          -> results/cost.txt
    python3 run.py acc                  the reader's places against the truth, many photos     -> results/accuracy.txt
    python3 run.py size 4.0 1.5         the biggest code that comes back whole, found against true places
    python3 run.py sizes                the table from the size runs                           -> results/size.txt
    python3 run.py one 4.0 1.5 0.8      one photo, everything printed
"""
import glob, hashlib, json, os, sys, time
import numpy as np
import reg
from reg import sim, wave, N, G, F        # own.py can change these three; see own.set_marks
sys.path.insert(0, os.path.join(reg.HERE, '..'))
import trial, ldpc

RES = os.path.join(reg.HERE, 'results')
GEOS = {
    'usual': dict(),                                                                        # pretend.py's own: turned 1.5, tipped 4 and -3
    'square on': dict(rotate=0.0, tilt=(0.0, 0.0), shift=(0.0, 0.0), bend=0.0, fringe=0.0, corners=0.0),
    'harder': dict(rotate=4.0, tilt=(8.0, -6.0), shift=(60.0, -40.0), bend=-0.06, fringe=0.0012, corners=0.5),
    'off centre': dict(rotate=-2.5, tilt=(-5.0, 7.0), shift=(250.0, 120.0), bend=-0.03),
    'no fringes': dict(fringe=0.0),
    'warped': dict(warp=0.3),                                                               # usual, and a smooth warp of 0.3 cells rms each way
    'warped more': dict(warp=1.0),
    'sideways': dict(rotate=91.5),
    'upside down': dict(rotate=178.5),
}


def make(table, rate, seed, marks=True):
    plan = reg.RegPlan(N, table, marks=marks)
    nbytes = int(plan.nbits * rate / 8) - 32
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    pic, _ = wave.encode(data, plan, sim.LO, sim.HI, 2.5, G)
    return plan, data, reg.framed(pic)


def shoot(pic, cam, blur, seed, noise=0.02, uneven=0.02):
    raw, masks, origin = reg.photo(pic, cam, blur, noise, np.random.default_rng(seed + 100), uneven)
    return sim.demosaic(raw, masks), origin


def carried(plan, data, facts):
    body = np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8))
    coded = ldpc.Code(len(body), plan.nbits).encode(body)
    llr = facts['llr'] * (1 - 2.0 * coded)
    return float(1 - np.mean(np.log2(1 + np.exp(-np.clip(llr, -50, 50)))))


def read(plan, data, rgb, origin, m_est, where, flat=True):
    out, facts = wave.decode(reg.cells_by(rgb, origin, m_est, where, flat), plan, len(data))
    return out == data, carried(plan, data, facts)


def summary(err):
    return dict(rms=float(np.sqrt(np.mean([e['rms'] ** 2 for e in err]))), worst=max(e['worst'] for e in err),
                raw_rms=float(np.sqrt(np.mean([e['raw_rms'] ** 2 for e in err]))), raw_worst=max(e['raw_worst'] for e in err))


def cost():
    lines = ['What the marks take from a wave code, in coded bits.  COMPUTED (counted from the plans; no photo).',
             f'The frame is {F} cells of black all round, which leaves {N} cells each way for waves where there were {trial.N}.',
             f'Each of the {len(reg.REG)} register waves empties the data waves within {reg.HOLE} ripples of it and takes {reg.SHARE * 100:.1f}% of the picture\'s power.',
             'Bytes are the coded bits lost times the share of the code that is data in ../results/trial.txt (0.84, 0.80, 0.80).',
             'The power the register waves take is not in this count: results/size.txt has what a real code lost in all.', '',
             f"{'cam px':>6} {'blur':>5} | {'no marks':>9} {'with frame':>10} {'and waves':>10} | {'frame costs':>18} {'waves cost':>18} {'in all':>7}"]
    out = []
    for m, blur, rate in ((4.0, 1.5, 0.84), (3.5, 1.5, 0.80), (3.5, 3.5, 0.80), (3.0, 4.5, 0.75)):
        t = trial.design(m, blur, back_db=3.0)
        a, b, c = wave.Plan(trial.N, t).nbits, wave.Plan(N, t).nbits, reg.RegPlan(N, t).nbits
        fb, wb = int((a - b) * rate / 8), int((b - c) * rate / 8)
        out.append(dict(m=m, blur=blur, rate=rate, bits_plain=a, bits_framed=b, bits_marked=c, frame_bytes=fb, wave_bytes=wb))
        lines.append(f"{m:6.1f} {blur:5.1f} | {a:9d} {b:10d} {c:10d} | {fb:6d} bytes {100 * (a - b) / a:4.1f}% {wb:6d} bytes {100 * (b - c) / a:4.1f}% {100 * (a - c) / a:6.1f}%")
    open(os.path.join(RES, 'cost.txt'), 'w').write('\n'.join(lines) + '\n')
    json.dump(dict(computed=True, rows=out), open(os.path.join(RES, 'cost.json'), 'w'), indent=1)
    print('\n'.join(lines))


def acc():
    """Where the reader puts the cells against the truth: by photo quality, by how the phone was held, by variant."""
    out = []
    lines = ['Where the reader of reg.py puts the cells, against the truth.  SIMULATION ONLY.',
             'Pretend raw Bayer photos (reg.photo: the screen and sensor of sim.py, the geometry of chart/pretend.py), noise 2%,',
             'unevenness 2%.  Errors are in cells, over the 359 x 359 cells that carry data and all three camera colours, after',
             'taking off each colour\'s own constant offset (which the wave reader learns by itself: results/slip.txt, "same',
             'everywhere"); "raw" leaves the offset in.  Two photos each (different bytes and noise); the worse of the two is shown.',
             'How the phone was held:',
             '  usual        turned 1.5 degrees, tipped 4 and -3, 6 and -4 cells off centre, lens bend -0.03, colour fringes 0.0006, corners 35% darker',
             '  square on    no turn, tip, bend, fringes or dark corners',
             '  harder       turned 4, tipped 8 and -6, 60 and -40 cells off centre, bend -0.06, fringes 0.0012, corners 50% darker',
             '  off centre   turned -2.5, tipped -5 and 7, the picture 250 and 120 cells from the middle of the photo',
             'Readers:',
             '  frame only   step 1 alone: the outer edge of the frame, a flat picture and one bend term',
             '  full         step 1, then the register waves, a surface of order 3 for each camera colour, three rounds',
             '  one surface  the same with one surface for all three colours',
             '  order 5      the same as full with surfaces of order 5',
             '  no bend term step 1 without the bend term, then as full', '',
             f"{'cam px':>6} {'blur':>5} {'held':>11} {'reader':>13} | {'rms':>6} {'worst':>6} | {'raw rms':>7} {'raw worst':>9} | scale taken"]
    cases = [(4.0, 1.5, g) for g in ('usual', 'square on', 'harder', 'off centre')] + [(3.5, 1.5, 'usual'), (3.5, 3.5, 'usual'), (3.5, 3.5, 'harder'), (3.0, 4.5, 'usual'), (3.0, 4.5, 'harder')]
    for m, blur, geo in cases:
        t = trial.design(m, blur, back_db=3.0)
        cam = reg.Camera(m, **GEOS[geo])
        rows = {}
        for seed in (1, 2):
            plan, data, pic = make(t, 0.8, seed)
            rgb, origin = shoot(pic, cam, blur, seed)
            f0, m_est, facts = reg.find_frame(rgb, origin)
            variants = {'frame only': f0,
                        'full': reg.find(rgb, origin)[0],
                        'one surface': reg.find(rgb, origin, together=True)[0],
                        'order 5': reg.find(rgb, origin, order=5)[0],
                        'no bend term': reg.find(rgb, origin, bend=False)[0]}
            for name, fnd in variants.items():
                s = summary(reg.error(fnd, cam))
                s['m_est'] = m_est
                rows.setdefault(name, []).append(s)
        for name, ss in rows.items():
            w = {k: max(s[k] for s in ss) for k in ss[0]}
            out.append(dict(m=m, blur=blur, held=geo, reader=name, photos=ss))
            lines.append(f"{m:6.1f} {blur:5.1f} {geo:>11} {name:>13} | {w['rms']:6.3f} {w['worst']:6.3f} | {w['raw_rms']:7.3f} {w['raw_worst']:9.3f} | {ss[0]['m_est']:.3f}")
            print(lines[-1], flush=True)
    open(os.path.join(RES, 'accuracy.txt'), 'w').write('\n'.join(lines) + '\n')
    json.dump(dict(simulation=True, geometries={k: reg.Camera(4.0, **v).facts for k, v in GEOS.items()}, rows=out), open(os.path.join(RES, 'accuracy.json'), 'w'), indent=1)


RATES = [round(0.90 - 0.02 * i, 2) for i in range(36)]


def size(m, blur, geo='usual', start=None):
    """The biggest marked code that comes back whole from two photos out of two: read at the true places, and read
    at the places the reader found.  Sizes are 2% of the coded bits apart."""
    t = trial.design(m, blur, back_db=3.0)
    cam = reg.Camera(m, **GEOS[geo])
    nbits = reg.RegPlan(N, t).nbits
    tried, best = [], dict(true=None, found=None)
    i = RATES.index(start) if start else 0
    while i < len(RATES) and (best['true'] is None or best['found'] is None):
        rec = dict(rate=RATES[i], true=[], found=[], err=[], carried_true=[], carried_found=[])
        for seed in (1, 2):
            plan, data, pic = make(t, RATES[i], seed)
            rgb, origin = shoot(pic, cam, blur, seed)
            fnd, m_est, _ = reg.find(rgb, origin)
            ok_t, c_t = read(plan, data, rgb, origin, m_est, lambda u, v, p: cam.to_photo(u, v, p)) if best['true'] is None else (None, None)
            ok_f, c_f = read(plan, data, rgb, origin, m_est, lambda u, v, p: fnd.to_photo(u, v, p)) if best['found'] is None else (None, None)
            rec['bytes'] = len(data)
            rec['true'].append(ok_t); rec['found'].append(ok_f); rec['carried_true'].append(c_t); rec['carried_found'].append(c_f)
            rec['err'].append(summary(reg.error(fnd, cam)))
        tried.append(rec)
        for k in ('true', 'found'):
            if best[k] is None and all(x is True for x in rec[k]):
                best[k] = dict(rate=rec['rate'], bytes=rec['bytes'])
        print(f"{m} {blur} {geo}: {rec['bytes']:7d} bytes (rate {rec['rate']})  true places {rec['true']}  found places {rec['found']}  "
              f"carried {rec['carried_true']} {rec['carried_found']}  error rms {max(e['rms'] for e in rec['err']):.3f} worst {max(e['worst'] for e in rec['err']):.3f}", flush=True)
        i += 1
    r = dict(simulation=True, m=m, blur=blur, held=geo, coded_bits=nbits, best=best, tried=tried)
    json.dump(r, open(os.path.join(RES, f'size-{m}-{blur}-{geo.replace(" ", "-")}.json'), 'w'), indent=1)
    return r


E24 = {(4.0, 1.5): 101887, (3.5, 1.5): 88761, (3.5, 3.5): 36173, (3.0, 4.5): 18049}     # ../results/trial.txt, 3 dB of safety


def sizes():
    lines = ['The biggest wave code, with its frame and register waves, that came back whole.  SIMULATION ONLY.',
             'Pretend raw Bayer photos (reg.photo), noise 2%, unevenness 2%, picture 375 cells wide, codes designed with 3 dB of',
             'safety for the photo quality named.  "True places": every camera colour read exactly where the simulation knows',
             'each cell landed.  "Found places": read where reg.find() put them, from the photo alone.  Whole = both of two',
             'photos (different bytes and noise) passed their SHA-256; sizes are 2% of the coded bits apart.  "E24" is the same',
             'design without marks, photographed square on by sim.photo and read at the true places (../results/trial.txt).',
             'Error: the found places against the truth over those photos, in cells, each colour\'s constant offset taken off.', '',
             f"{'cam px':>6} {'blur':>5} {'held':>10} | {'E24':>7} | {'true places':>11} {'found places':>12} {'found/true':>10} | {'error rms':>9} {'worst':>6}"]
    for path in sorted(glob.glob(os.path.join(RES, 'size-*.json'))):
        r = json.load(open(path))
        bt, bf = [(r['best'][k] or dict(bytes=0))['bytes'] for k in ('true', 'found')]
        errs = [e for rec in r['tried'] for e in rec['err']]
        lines.append(f"{r['m']:6.1f} {r['blur']:5.1f} {r['held']:>10} | {E24.get((r['m'], r['blur']), 0):7d} | {bt:11d} {bf:12d} {(100 * bf / bt if bt else 0):9.0f}% | {max(e['rms'] for e in errs):9.3f} {max(e['worst'] for e in errs):6.3f}")
    open(os.path.join(RES, 'size.txt'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def one(m, blur, rate, geo='usual', seed=1):
    t0 = time.time()
    t = trial.design(m, blur, back_db=3.0)
    cam = reg.Camera(m, **GEOS[geo])
    plan, data, pic = make(t, rate, seed)
    print(f'coded bits {plan.nbits} (without marks, same size {plan.plain_bits}); {len(data)} bytes; made in {time.time() - t0:.1f} s')
    t0 = time.time()
    rgb, origin = shoot(pic, cam, blur, seed)
    print(f'photo {rgb.shape} at {origin} in {time.time() - t0:.1f} s')
    t0 = time.time()
    f0, m_est, facts = reg.find_frame(rgb, origin)
    print(f'frame: scale {m_est:.4f}, bend {f0.k1:.4f}, {facts}; {time.time() - t0:.1f} s')
    print('  frame only:', summary(reg.error(f0, cam)))
    log = []
    t0 = time.time()
    fnd, m_est, _ = reg.find(rgb, origin, log=log)
    print(f'  full: {time.time() - t0:.1f} s; slip measured each round, by colour: {np.round(log, 4).tolist()}')
    for e in reg.error(fnd, cam):
        print('   ', {k: np.round(v, 4).tolist() for k, v in e.items()})
    for name, where in (('true places', lambda u, v, p: cam.to_photo(u, v, p)), ('found places', lambda u, v, p: fnd.to_photo(u, v, p)), ('frame only', lambda u, v, p: f0.to_photo(u, v, p))):
        for flat in (True, False):
            t0 = time.time()
            ok, c = read(plan, data, rgb, origin, m_est, where, flat)
            print(f'  {name:>12} flat={flat}: whole {ok}, each coded bit carries {c:.3f}; {time.time() - t0:.1f} s')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'cost':
        cost()
    if a[0] == 'acc':
        acc()
    if a[0] == 'size':
        size(float(a[1]), float(a[2]), a[3] if len(a) > 3 else 'usual', float(a[4]) if len(a) > 4 else None)
    if a[0] == 'sizes':
        sizes()
    if a[0] == 'one':
        one(float(a[1]), float(a[2]), float(a[3]), a[4] if len(a) > 4 else 'usual')
