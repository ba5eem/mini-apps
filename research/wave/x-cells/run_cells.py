"""Cell codes through the pretend screen and camera: the biggest that comes back whole.  SIMULATION ONLY.

    python3 run_cells.py one M BLUR     one kind of photo (M camera pixels a cell) -> results/cells_M_BLUR.json
    python3 run_cells.py table          every results/cells_*.json -> results/cells.txt and cells.json

For one kind of photo:
  1. sounding (no error-correcting code, random bits, one photo each): how far the reader should look (1.5, 2.5 or
     3.5 cells each way), then 2, 4, 8 and 16 levels with even steps of light and with steps that widen towards
     white (a power curve of 1.5).  For each colour, keep the levels and steps whose soft guesses carried most.
  2. real codes: every number of levels (the same in each colour) whose sounding came within 5% of the best, and
     one with each colour's own levels.  Each is made and read with two different sets of bytes and noise, at sizes about 3% apart,
     until the biggest that comes back whole both times is found and the next size up is seen to fail.
Photos as in ../trial.py: raw Bayer, noise 2% in a photosite, screen unevenness 2%, cells drawn exactly, reader told
where the cells are.
"""
import json, os, sys, time, glob
import numpy as np
import cells

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, 'results')
SHARES = (1.0, 0.97, 0.94, 0.91, 0.88, 0.85, 0.82, 0.78, 0.74, 0.70, 0.65, 0.6, 0.5, 0.4, 0.3)
START = 3   # 0.91 of what the sounding said the guesses carry


def biggest(M, gamma, reach, m, blur, log):
    s = cells.sound(M, gamma, m, blur, reach=reach)
    lay = cells.Layout(M, gamma)
    tried = {}

    def go(i):
        nbytes = int(s['bytes_in_guesses'] * SHARES[i]) - 32
        if nbytes < 64:
            tried[i] = dict(share=SHARES[i], bytes=nbytes, whole=0, rate=0, passes=[], carried=[])
            return False
        whole, passes, car = 0, [], []
        for seed in (1, 2):
            ok, f = cells.trial(lay, nbytes, m, blur, seed=seed, reach=reach)
            whole += ok
            passes.append(f['passes'])
            car.append(round(f['carried'], 4))
            if not ok:
                break                                  # one failure is enough to know it is not 2 of 2
        tried[i] = dict(share=SHARES[i], bytes=nbytes, rate=8 * (nbytes + 32) / lay.nbits, whole=whole, passes=passes, carried=car)
        log(f"   {M} steps {gamma} reach {reach}: {nbytes} bytes, code is {tried[i]['rate']:.2f} data, whole {whole} of {len(passes)}, passes {passes}")
        return whole == 2

    i = START
    if go(i):
        while i > 0 and go(i - 1):
            i -= 1
        best = i
    else:
        best = None
        while i < len(SHARES) - 1:
            i += 1
            if go(i):
                best = i
                break
    return dict(M=list(M), gamma=list(gamma), reach=reach, sounding=s, coded_bits=lay.nbits, data_cells=lay.nd,
                tried=[tried[k] for k in sorted(tried)], best=(tried[best] if best is not None else None),
                next_up=(tried.get(best - 1) if best else None))


def one(m, blur):
    t0 = time.time()
    lines = []

    def log(x):
        lines.append(x)
        print(x, flush=True)
    log(f"photo: {m} camera pixels a cell, blur {blur}")
    snd = []
    for reach in (1.5, 2.5, 3.5):
        snd.append(cells.sound((4, 4, 4), (1.0,) * 3, m, blur, reach=reach))
        log(f"   sounding, 4 levels, reach {reach}: {snd[-1]['bits_cell']:.3f} bits a cell")
    reach = max(snd, key=lambda s: s['bits_cell'])['reach']
    grid = [s for s in snd if s['reach'] == reach]
    for M, g in ((2, 1.0), (4, 1.5), (8, 1.0), (8, 1.5), (16, 1.0), (16, 1.5)):
        grid.append(cells.sound((M,) * 3, (g,) * 3, m, blur, reach=reach))
        s = grid[-1]
        log(f"   sounding, {M} levels, steps {g}: {s['bits_cell']:.3f} bits a cell  (by colour {[round(x, 2) for x in s['by_bit']]}; level by level {[round(x, 2) for x in s['by_level']]})")
    # Fewer levels make a code that is more data and less checking, which this error-correcting code does better with
    # (found at 3.5 / 1.5: 16 levels promised 2% more than 8 and returned 3% less).  So every number of levels whose
    # sounding came within 5% of the best is tried for real, and a colour's own levels are the fewest within 2% of
    # its best.
    top = max(s['bits_cell'] for s in grid)
    byM = {}
    for s in grid:
        if s['bits_cell'] >= 0.95 * top and (s['M'][0] not in byM or s['bits_cell'] > byM[s['M'][0]]['bits_cell']):
            byM[s['M'][0]] = s
    own = []
    for c in range(3):
        best = max(s['by_bit'][c] for s in grid)
        own.append(min((s for s in grid if s['by_bit'][c] >= 0.98 * best), key=lambda s: (s['M'][c], -s['by_bit'][c])))
    Mo, go_ = tuple(o['M'][c] for c, o in enumerate(own)), tuple(o['gamma'][c] for c, o in enumerate(own))
    out = dict(m=m, blur=blur, soundings=snd + grid[1:], reach=reach, codes=[])
    done = set()
    for M in sorted(byM):
        s = byM[M]
        done.add((tuple(s['M']), tuple(s['gamma'])))
        out['codes'].append(dict(kind='same levels in every colour', **biggest(tuple(s['M']), tuple(s['gamma']), reach, m, blur, log)))
    if (Mo, go_) not in done:
        out['codes'].append(dict(kind="each colour's own levels", **biggest(Mo, go_, reach, m, blur, log)))
    out['seconds'] = time.time() - t0
    out['log'] = lines
    json.dump(out, open(os.path.join(RES, f'cells_{m}_{blur}.json'), 'w'), indent=1)
    log(f"   {out['seconds']:.0f} s")


# the wave code's figures: E24 (../results/trial.txt), and for blur 1.0 this folder's results/wave_sharp.json
WAVE = {(3.0, 1.5): 73448, (3.0, 2.5): 42253, (3.0, 3.5): 27339, (3.5, 1.5): 89072, (3.5, 2.5): 56189, (3.5, 3.5): 36203,
        (4.0, 1.5): 101887, (4.0, 2.5): 69317, (4.0, 3.5): 45644}


def table():
    rows = []
    for f in sorted(glob.glob(os.path.join(RES, 'cells_*_*.json'))):
        rows.append(json.load(open(f)))
    rows.sort(key=lambda r: (r['m'], r['blur']))
    wave = dict(WAVE)
    sharp = os.path.join(RES, 'wave_sharp.json')
    if os.path.exists(sharp):
        for r in json.load(open(sharp)):
            wave[(r['m'], r['blur'])] = (r['before'], r['after'])
    L = ['Cell codes that really decode, beside wave codes, through the same pretend screen and camera.  SIMULATION ONLY.',
         'Raw Bayer photo, noise 2% in a photosite, screen unevenness 2%, cells one screen pixel wide drawn exactly, reader told',
         'where the cells are.  Picture 375 cells wide.  "bytes" is the most that came back whole and passed its SHA-256 with two',
         'different sets of bytes and noise; the next size up (about 3% more) failed at least once.  Each code was designed for the',
         'photo it was tried on.  Levels are for red, green, blue; "steps" 1.0 = even steps of light, 1.5 = wider towards white;',
         '"reach" is how many cells each way the reader looks.  "guesses" is what one sounding photo said the soft guesses carry,',
         'in bytes, before any code: the cell code got "share" of it.  Wave figures: ../results/trial.txt (E24); at blur 1.0,',
         'results/wave_sharp.txt (the reader as it was / the mended reader).', '',
         f"{'cam px':>6} {'blur':>4} | {'kind':<28} {'levels':<12} {'steps':<15} {'reach':>5} {'code is data':>12} {'guesses':>8} {'bytes':>7} {'share':>5} | {'wave code':>15} | cells / waves"]
    summary = []
    for r in rows:
        w = wave.get((r['m'], r['blur']))
        wbest = max(w) if isinstance(w, tuple) else w
        top = max((c['best']['bytes'] if c['best'] else 0) for c in r['codes'])
        for c in r['codes']:
            b = c['best']
            wt = (f"{w[0]:>7}/{w[1]:>7}" if isinstance(w, tuple) else f"{w:>15}") if w else f"{'':>15}"
            L.append(f"{r['m']:6.1f} {r['blur']:4.1f} | {c['kind']:<28} {str(tuple(c['M'])):<12} {str(tuple(c['gamma'])):<15} {c['reach']:5.1f} "
                     + (f"{b['rate']:12.2f} {c['sounding']['bytes_in_guesses']:8d} {b['bytes']:7d} {b['share']:5.2f}" if b else f"{'none came back':>35}")
                     + f" | {wt} | " + (f"{b['bytes'] / wbest:.2f}" if b and wbest else ''))
        summary.append(dict(m=r['m'], blur=r['blur'], cells=top, wave=wbest, wave_before_after=(list(w) if isinstance(w, tuple) else None)))
    L += ['', 'The biggest of each, bytes (simulated):', f"{'cam px':>6} {'blur':>4} | {'cell code':>9} {'wave code':>9} | the bigger"]
    for s in summary:
        L.append(f"{s['m']:6.1f} {s['blur']:4.1f} | {s['cells']:9d} {(s['wave'] or 0):9d} | " + ('' if not s['wave'] else 'cells' if s['cells'] > s['wave'] else 'waves') + (f" by {max(s['cells'], s['wave']) / max(1, min(s['cells'], s['wave'])):.2f}x" if s['wave'] else ''))
    text = '\n'.join(L)
    print(text)
    open(os.path.join(RES, 'cells.txt'), 'w').write(text + '\n')
    json.dump(dict(summary=summary, rows=rows), open(os.path.join(RES, 'cells.json'), 'w'))


if __name__ == '__main__':
    os.makedirs(RES, exist_ok=True)
    if sys.argv[1] == 'one':
        one(float(sys.argv[2]), float(sys.argv[3]))
    if sys.argv[1] == 'table':
        table()
